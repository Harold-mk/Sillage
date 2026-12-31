"""Les fautes du banc d'essai, et le contrôle qui doit repérer chacune."""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

type Geste = Callable[[Path], None]

SUIVI = "src/sillage/suivi/"
REGLES = SUIVI + "regles.py"
CAS = SUIVI + "cas_usage.py"
ADAPTATEURS = SUIVI + "adaptateurs.py"
MIGRATIONS = "src/sillage/socle/migrations/"
TESTS = "tests/unitaires/test_dates_de_relance.py"
BOUTON = "ecrans/src/composants/Bouton.tsx"
STYLE = "ecrans/src/composants/Bouton.css"
PROPRES = "Règles propres"
RUFF = "Erreurs courantes"
REL05 = '@pytest.mark.exigence("REL-05")'


@dataclass(frozen=True)
class Faute:
    nom: str
    poser: Geste
    par: str = PROPRES
    ecran: bool = False
    a_reperer: bool = True


def lire(chemin: Path) -> str:
    return chemin.read_text(encoding="utf-8")


def ecrire(chemin: Path, texte: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(texte, encoding="utf-8", newline="\n")


def a_la_fin(nom: str, texte: str) -> Geste:
    return lambda d: ecrire(d / nom, lire(d / nom) + texte)


def importer(nom: str, ligne: str) -> Geste:
    """Ajoute un import juste après la première ligne, celle qui décrit le fichier."""

    def poser(d: Path) -> None:
        premiere, suite = lire(d / nom).split("\n", 1)
        ecrire(d / nom, f"{premiere}\n\n{ligne}\n{suite}")

    return poser


def remplacer(nom: str, avant: str, apres: str) -> Geste:
    def poser(d: Path) -> None:
        texte = lire(d / nom)
        if avant not in texte:
            message = f"{nom} ne contient plus « {avant} »"
            raise ValueError(message)
        ecrire(d / nom, texte.replace(avant, apres, 1))

    return poser


def ajouter(nom: str, texte: str) -> Geste:
    return lambda d: ecrire(d / nom, texte)


def plusieurs(*gestes: Geste) -> Geste:
    def poser(d: Path) -> None:
        for geste in gestes:
            geste(d)

    return poser


def migration_livree_puis_retouchee(d: Path) -> None:
    depart = d / MIGRATIONS / "0001_depart.sql"
    empreinte = hashlib.sha256(depart.read_bytes()).hexdigest()
    ecrire(d / MIGRATIONS / "livrees.json", f'{{"0001_depart.sql": "{empreinte}"}}')
    ecrire(depart, lire(depart) + "\n-- retouche\n")


def fonction(entete: str, *corps: str) -> str:
    lignes = "\n".join(f"    {ligne}" for ligne in ('"""Essai."""', *corps))
    return f"\n\ndef {entete}:\n{lignes}\n"


def ecran(nom: str, code: str, par: str = "Écrans : style") -> Faute:
    return Faute(nom, a_la_fin(BOUTON, f"\nexport const {code};\n"), par, ecran=True)


FAUTES = (
    Faute("TÉMOIN, sans faute", lambda _: None, a_reperer=False),
    Faute("TÉMOIN avec les écrans, sans faute", lambda _: None, ecran=True, a_reperer=False),
    Faute("Une règle métier lit la base", importer(REGLES, "import sqlite3"), "Couches"),
    Faute(
        "Une règle métier importe un adaptateur",
        importer(REGLES, "from sillage.suivi.adaptateurs import RelancesSqlite"),
        "Couches",
    ),
    Faute(
        "Une règle métier lit la date du PC",
        remplacer(
            REGLES,
            "return relances_faites < RELANCES_AU_PLUS",
            "return relances_faites < RELANCES_AU_PLUS and date.today().year > 0",
        ),
        RUFF,
    ),
    Faute(
        "Une règle métier passe par l'horloge du socle",
        importer(REGLES, "from sillage.socle.horloge import aujourd_hui"),
        "Couches",
    ),
    Faute("Un cas d'usage écrit dans la base", importer(CAS, "import sqlite3"), "Couches"),
    Faute(
        "Un cas d'usage importe un adaptateur",
        importer(CAS, "from sillage.suivi.adaptateurs import RelancesSqlite"),
        "Couches",
    ),
    Faute(
        "Un module entre chez un autre sans sa porte",
        plusieurs(
            ajouter("src/sillage/candidatures/regles.py", '"""Règles."""\n\nNOMBRE = 1\n'),
            importer(CAS, "from sillage.candidatures.regles import NOMBRE"),
        ),
    ),
    Faute(
        "Deux modules s'appellent en boucle",
        plusieurs(
            importer(CAS, "from sillage.candidatures.cas_usage import nom_du_type"),
            importer(
                "src/sillage/candidatures/cas_usage.py",
                "from sillage.suivi.cas_usage import planifier_premiere_relance",
            ),
        ),
        "Couches",
    ),
    Faute(
        "Un module lit la table d'un autre",
        a_la_fin(ADAPTATEURS, '\n\nREQUETE = "SELECT nom FROM entreprise"\n'),
    ),
    Faute(
        "Une requête SQL assemblée avec du texte",
        a_la_fin(
            ADAPTATEURS,
            fonction(
                "chercher(base: sqlite3.Connection, nom: str) -> None",
                "base.execute(f\"SELECT id FROM relance WHERE texte = '{nom}'\")",
            ),
        ),
        RUFF,
    ),
    Faute(
        "Une connexion Internet hors de la passerelle",
        importer(ADAPTATEURS, "import urllib.request"),
        RUFF,
    ),
    Faute("Un journal écrit directement", importer(ADAPTATEURS, "import logging"), RUFF),
    Faute(
        "Un affichage oublié",
        a_la_fin(ADAPTATEURS, fonction("montrer(texte: str) -> None", "print(texte)")),
        RUFF,
    ),
    Faute(
        "Une erreur avalée en silence",
        a_la_fin(
            ADAPTATEURS,
            fonction(
                "essayer(base: sqlite3.Connection) -> None",
                "try:",
                "    base.commit()",
                "except Exception:",
                "    pass",
            ),
        ),
        RUFF,
    ),
    Faute(
        "Du code exécuté depuis un texte",
        a_la_fin(ADAPTATEURS, fonction("calculer(texte: str) -> object", "return eval(texte)")),
        RUFF,
    ),
    Faute("Un type oublié", a_la_fin(ADAPTATEURS, fonction("sans_type(x)", "return x")), "Types"),
    Faute(
        "Une règle métier sans test",
        a_la_fin(
            REGLES,
            fonction("en_retard(prevue_le: date, jour: date) -> bool", "return prevue_le < jour"),
        ),
        "Règles métier testées",
    ),
    Faute(
        "Une règle métier fausse, 9 jours au lieu de 10",
        remplacer(REGLES, "delai_ouvre: int = 10", "delai_ouvre: int = 9"),
        "Tests",
    ),
    Faute("Une exigence sans test", remplacer(TESTS, REL05 + "\n", "")),
    Faute(
        "Un exemple de la spec sans test",
        remplacer(TESTS, '@pytest.mark.exemple("suivi-02")\n', ""),
    ),
    Faute("Un test mis de côté", remplacer(TESTS, REL05, "@pytest.mark.skip\n" + REL05), RUFF),
    Faute(
        "Un test qui appelle Internet",
        a_la_fin(
            TESTS,
            "\n\ndef test_internet() -> None:\n"
            "    from http.client import HTTPSConnection  # noqa: TID251\n\n"
            '    HTTPSConnection("example.com").request("GET", "/")\n',
        ),
        "Tests",
    ),
    Faute(
        "Une alerte masquée sans motif",
        remplacer(REGLES, "RELANCES_AU_PLUS = 2", "RELANCES_AU_PLUS = 2  # noqa"),
        RUFF,
    ),
    Faute(
        "Une clé d'accès dans le code",
        a_la_fin(REGLES, '\nREGLAGE = "sk-' + 'ant-api03-abcdefgh12345678"\n'),
    ),
    Faute("Un fichier de clé ajouté au projet", ajouter(".env", "CLE=1\n")),
    Faute("Une base ajoutée au projet", ajouter("tests/ma_base.db", "x")),
    Faute("Un document privé ajouté au projet", ajouter("docs/analyse.md", "# Analyse\n")),
    Faute("Une maquette ajoutée au projet", ajouter("ecrans/src/Accueil.dc.html", "<p></p>\n")),
    Faute("Une photo d'écran ajoutée au projet", ajouter("tests/accueil.png", "x")),
    Faute(
        "Une vraie adresse mail dans un test",
        a_la_fin(TESTS, '\nCONTACT = "prenom.nom' + '@gmail.com"\n'),
    ),
    Faute(
        "Un vrai téléphone dans un test",
        a_la_fin(TESTS, '\nTELEPHONE = "06 12 34' + ' 56 78"\n'),
    ),
    Faute("Une migration livrée puis modifiée", migration_livree_puis_retouchee),
    Faute(
        "Une couleur en dur dans un écran", remplacer(STYLE, "var(--accent)", "#2f55d5"), ecran=True
    ),
    Faute(
        "Une taille en dur dans un écran", remplacer(STYLE, "var(--texte-note)", "17px"), ecran=True
    ),
    ecran("Un écran qui appelle Internet", 'charger = () => fetch("https://example.com")'),
    ecran("Un écran qui garde une donnée", 'garder = () => localStorage.setItem("a", "b")'),
    ecran("Un écran qui calcule une date", "jour = () => new Date()"),
    ecran(
        "Un écran qui arrondit un taux",
        "taux = (a: number, b: number) => Math.round((100 * a) / b)",
    ),
    ecran("Un écran qui calcule un taux", "taux = (a: number, b: number) => (100 * a) / b"),
    ecran(
        "Un écran qui affiche du code venu d'un fichier",
        "Brut = ({ t }: { t: string }) => <p dangerouslySetInnerHTML={{ __html: t }} />",
    ),
    ecran("Un type contourné dans un écran", "brut = (x: any) => x"),
    ecran("Une erreur de type dans un écran", 'nombre: number = "un"', "Écrans : types"),
    Faute(
        "Un module oublié par le contrôle des couches",
        plusieurs(
            ajouter("src/sillage/bilan/__init__.py", '"""Bilan."""\n'),
            ajouter("src/sillage/bilan/regles.py", '"""Règles."""\n\nSEUIL = 20\n'),
        ),
    ),
    Faute(
        "Une règle jamais testée, dans un dossier « regles »",
        plusieurs(
            ajouter("src/sillage/candidatures/regles/__init__.py", '"""Règles."""\n'),
            ajouter(
                "src/sillage/candidatures/regles/seuils.py",
                '"""Seuils."""\n\n\ndef double(nombre: int) -> int:\n'
                '    """REL-05 : le double."""\n    return nombre * 2\n',
            ),
        ),
        "Règles métier testées",
    ),
    Faute("Un fichier rangé hors des couches", ajouter(SUIVI + "divers.py", '"""Divers."""\n')),
    Faute(
        "Un test d'écran mis de côté",
        remplacer("ecrans/src/composants/Bouton.test.tsx", 'test("', 'test.skip("'),
        ecran=True,
    ),
)
