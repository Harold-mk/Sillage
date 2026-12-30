"""Les règles propres à Sillage qu'aucun outil du commerce ne vérifie.

Chaque contrôle rend la liste des fautes trouvées, avec le fichier et ce qu'il faut faire.
"""

import ast
import hashlib
import json
import re
import tomllib
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

import fuites

SOCLE = {"commun", "socle", "demarrage"}
COUCHES = {"__init__", "interface", "adaptateurs", "cas_usage", "regles"}
COULEUR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgb|hsl|oklch)a?\(")
TAILLE = re.compile(r"(?<![\w.-])(?!0px|1px|2px)\d+(?:\.\d+)?(?:px|rem|em)\b")
TABLE = re.compile(r"\b(?:FROM|JOIN|INTO|UPDATE|TABLE)\s+([a-z_]+)", re.IGNORECASE)
EXIGENCE = re.compile(r"\b[A-Z]{1,3}-\d{2}\b")
EXEMPLE = re.compile(r"\b[a-z][a-z0-9_]*-(?:\d{2}|I\d{1,2})\b")
ECARTE = re.compile(r"\b(?:it|test|describe)\.(?:skip|only|todo)\b")
IGNORES = {".git", ".venv", "node_modules", "dist", "__pycache__", ".mypy_cache", ".ruff_cache"}
IGNORES |= {".pytest_cache", ".import_linter_cache", ".idea", "banc"}


def fichiers(dossier: Path, *suffixes: str) -> Iterator[Path]:
    """Les fichiers du projet, sans ceux que les outils fabriquent."""
    for chemin in sorted(dossier.rglob("*")):
        connu = not suffixes or chemin.suffix in suffixes
        if chemin.is_file() and connu and not IGNORES & set(chemin.parts):
            yield chemin


def lire(chemin: Path) -> str:
    return chemin.read_text(encoding="utf-8", errors="replace")


def modules_ranges(racine: Path) -> list[str]:
    """Chaque module est déclaré, et tout son code est dans l'une des quatre couches."""
    source = racine / "src" / "sillage"
    contrats = tomllib.loads(lire(racine / "pyproject.toml"))["tool"]["importlinter"]["contracts"]
    declares = {nom for contrat in contrats for nom in contrat.get("containers", [])}
    fautes = []
    for dossier in sorted(source.iterdir()):
        if not dossier.is_dir() or dossier.name in SOCLE | IGNORES:
            continue
        if f"sillage.{dossier.name}" not in declares:
            fautes.append(f"{dossier.name} : module à déclarer dans pyproject.toml (couches)")
        fautes += [
            f"{enfant.relative_to(racine)} : à ranger dans une des quatre couches"
            for enfant in sorted(dossier.iterdir())
            if enfant.stem not in COUCHES | IGNORES
        ]
    return fautes


def modules_par_leur_porte(racine: Path) -> list[str]:
    """Un module n'utilise un autre module que par ses cas d'usage."""
    fautes = []
    source = racine / "src" / "sillage"
    for chemin in fichiers(source, ".py"):
        module = chemin.relative_to(source).parts[0]
        if module in SOCLE or chemin.parent == source:
            continue
        for noeud in ast.walk(ast.parse(lire(chemin))):
            for cible in noms_importes(noeud):
                morceaux = cible.split(".")
                autre = morceaux[1] if morceaux[0] == "sillage" and len(morceaux) > 1 else module
                porte = morceaux[2] if len(morceaux) > 2 else ""
                if autre not in SOCLE | {module} and porte != "cas_usage":
                    fautes.append(f"{chemin.relative_to(racine)} : passer par {autre}.cas_usage")
    return fautes


def noms_importes(noeud: ast.AST) -> list[str]:
    if isinstance(noeud, ast.Import):
        return [alias.name for alias in noeud.names]
    if isinstance(noeud, ast.ImportFrom) and noeud.module:
        return [f"{noeud.module}.{alias.name}" for alias in noeud.names]
    return []


def tables_de_leur_module(racine: Path) -> list[str]:
    """Un module ne lit et n'écrit que ses tables ; le bilan lit tout, sans rien écrire."""
    source = racine / "src" / "sillage"
    proprietaire = {
        table: module
        for module, tables in json.loads(lire(source / "socle" / "tables.json")).items()
        for table in tables
    }
    fautes = []
    for chemin in fichiers(source, ".py", ".sql"):
        module = chemin.relative_to(source).parts[0]
        if module == "socle":
            continue
        for requete in textes_sql(chemin):
            lecture = requete.lstrip().upper().startswith(("SELECT", "WITH"))
            for table in TABLE.findall(requete):
                autre = proprietaire.get(table.lower(), module)
                if autre != module and not (module == "bilan" and lecture):
                    fautes.append(f"{chemin.relative_to(racine)} : « {table} » est à {autre}")
    return fautes


def textes_sql(chemin: Path) -> list[str]:
    if chemin.suffix == ".sql":
        return [lire(chemin)]
    return [
        noeud.value
        for noeud in ast.walk(ast.parse(lire(chemin)))
        if isinstance(noeud, ast.Constant)
        and isinstance(noeud.value, str)
        and re.match(r"\s*(SELECT|INSERT|UPDATE|DELETE|WITH|REPLACE)\b", noeud.value)
    ]


def valeurs_en_dur(racine: Path) -> list[str]:
    """D-27 : couleurs et tailles viennent de la source unique, styles/valeurs.css."""
    fautes = []
    for chemin in fichiers(racine / "ecrans" / "src", ".tsx", ".ts", ".css"):
        if chemin.name == "valeurs.css" or ".test." in chemin.name:
            continue
        for numero, ligne in enumerate(lire(chemin).splitlines(), 1):
            trouve = COULEUR.search(ligne) or TAILLE.search(ligne)
            if trouve:
                fautes.append(f"{chemin.relative_to(racine)}:{numero} : « {trouve[0]} » en dur")
    return fautes


def specs_prouvees(racine: Path) -> list[str]:
    """Chaque exigence et chaque exemple d'une spec validée a au moins un test qui le cite."""
    annoncees = json.loads(lire(racine / "tests" / "specs.json"))
    exigences, exemples = preuves(racine)
    fautes = []
    for module, spec in annoncees.items():
        attendus = [f"{module}-{n:02d}" for n in range(1, spec["exemples"] + 1)]
        attendus += [f"{module}-I{n}" for n in range(1, spec["integration"] + 1)]
        manquants = [numero for numero in spec["exigences"] if numero not in exigences]
        manquants += [numero for numero in attendus if numero not in exemples]
        fautes += [f"spec {module} : {numero} n'a aucun test" for numero in manquants]
    return fautes


def preuves(racine: Path) -> tuple[set[str], set[str]]:
    """Les exigences et les exemples cités par les tests, en Python et dans les écrans."""
    python = [
        ligne
        for chemin in fichiers(racine / "tests", ".py")
        for ligne in lire(chemin).splitlines()
        if ligne.lstrip().startswith("@pytest.mark.")
    ]
    ecrans = [
        ligne
        for chemin in fichiers(racine / "ecrans" / "src", ".ts", ".tsx")
        if ".test." in chemin.name
        for ligne in lire(chemin).splitlines()
        if ligne.lstrip().startswith(("test(", "it("))
    ]
    exigences = {n for ligne in python if "exigence(" in ligne for n in EXIGENCE.findall(ligne)}
    cites = [ligne for ligne in python if "exemple(" in ligne] + ecrans
    return exigences, {numero for ligne in cites for numero in EXEMPLE.findall(ligne)}


def specs_annoncees(racine: Path) -> list[str]:
    """tests/specs.json dit la même chose que les specs validées du dossier privé."""
    prive = fuites.dossier_prive(racine)
    if prive is None:  # sur GitHub, le dossier privé n'existe pas
        return []
    annoncees = json.loads(lire(racine / "tests" / "specs.json"))
    validees = {
        page.parent.name: contenu_de_spec(lire(page))
        for page in sorted((prive / "specs").glob("*/spec.md"))
        if re.search(r"^- État : validée", lire(page), re.MULTILINE)
    }
    return [
        f"tests/specs.json : « {module} » diffère de sa spec validée"
        for module in sorted(annoncees.keys() | validees.keys())
        if annoncees.get(module) != validees.get(module)
    ]


def contenu_de_spec(texte: str) -> dict[str, object]:
    """Les trois lignes d'en-tête qu'une spec validée annonce."""
    champs = dict(re.findall(r"^- (Exigences|Exemples|Intégration) : (.+)$", texte, re.MULTILINE))
    return {
        "exigences": EXIGENCE.findall(champs.get("Exigences", "")),
        "exemples": int(champs.get("Exemples", "0")),
        "integration": int(champs.get("Intégration", "0")),
    }


def migrations_livrees_intactes(racine: Path) -> list[str]:
    """Une migration déjà livrée ne change plus : on en ajoute une autre."""
    dossier = racine / "src" / "sillage" / "socle" / "migrations"
    livrees = json.loads(lire(dossier / "livrees.json"))
    fautes = []
    for nom, empreinte in livrees.items():
        chemin = dossier / nom
        if not chemin.exists() or hashlib.sha256(chemin.read_bytes()).hexdigest() != empreinte:
            fautes.append(f"{nom} a déjà été livrée : écrire une nouvelle migration")
    return fautes


def rien_de_prive(racine: Path) -> list[str]:
    """Ni clé, ni base, ni document, ni vraie adresse : ce dépôt est public."""
    interdits = fuites.mots_interdits(racine)
    fautes = []
    for chemin in fichiers(racine):
        nom = PurePosixPath(chemin.relative_to(racine).as_posix())
        if nom.parts[0] == "prive":  # le dossier privé lui-même, que git ignore
            continue
        fautes += fuites.dans_le_nom(nom) or fuites.dans_le_texte(str(nom), lire(chemin), interdits)
    return fautes


def aucun_test_ecarte(racine: Path) -> list[str]:
    """Côté écrans, aucun test mis de côté ni lancé seul."""
    return [
        f"{chemin.relative_to(racine)} : un test est mis de côté"
        for chemin in fichiers(racine / "ecrans" / "src", ".ts", ".tsx")
        if ECARTE.search(lire(chemin))
    ]


CONTROLES = (
    modules_ranges,
    modules_par_leur_porte,
    tables_de_leur_module,
    valeurs_en_dur,
    specs_prouvees,
    specs_annoncees,
    migrations_livrees_intactes,
    rien_de_prive,
    aucun_test_ecarte,
)


def tous(racine: Path) -> list[str]:
    return [faute for controle in CONTROLES for faute in controle(racine)]
