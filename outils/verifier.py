"""Toutes les vérifications de Sillage, en une commande : uv run python outils/verifier.py

--rapide : sans les écrans ni les bibliothèques, pour la fin de chaque réponse de Claude Code.
"""

import os
import stat
import subprocess
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import controles  # noqa: E402  (le dossier outils doit d'abord être connu)

NPX = "npx.cmd" if sys.platform == "win32" else "npx"
NPM = "npm.cmd" if sys.platform == "win32" else "npm"
ECRANS = RACINE / "ecrans"

Etape = tuple[str, list[str], Path]
RAPIDES: list[Etape] = [
    ("Erreurs courantes et sécurité", ["ruff", "check", "."], RACINE),
    ("Mise en forme", ["ruff", "format", "--check", "."], RACINE),
    ("Types", ["mypy"], RACINE),
    ("Couches", ["lint-imports"], RACINE),
    ("Tests", [sys.executable, "outils/tests_en_parts.py"], RACINE),
]
REGLES: Etape = (
    "Règles métier testées en entier",
    ["coverage", "report", "--include=*/regles*,*/regles/*,*/commun/*", "--fail-under=100"],
    RACINE,
)
COMPLETES: list[Etape] = [
    ("Écrans : style et interdits", [NPX, "biome", "ci", "."], ECRANS),
    ("Écrans : types", [NPX, "tsc", "--noEmit"], ECRANS),
    ("Écrans : tests", [NPX, "vitest", "run", "--passWithNoTests"], ECRANS),
    ("Bibliothèques Python sans faille connue", ["pip-audit", "--skip-editable"], RACINE),
    ("Bibliothèques des écrans sans faille connue", [NPM, "audit", "--audit-level=low"], ECRANS),
]


def executer(commande: list[str], dossier: Path) -> subprocess.CompletedProcess[str]:
    """Lance un outil. Sa sortie est lue en UTF-8, même sous Windows."""
    return subprocess.run(
        commande,
        cwd=dossier,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONUTF8": "1"},
        check=False,
    )


def lancer(nom: str, commande: list[str], dossier: Path) -> bool:
    debut = time.monotonic()
    resultat = executer(commande, dossier)
    reussi = resultat.returncode == 0
    print(f"{'OK    ' if reussi else 'ÉCHEC '} {nom} ({time.monotonic() - debut:.1f} s)")
    if not reussi:
        print(resultat.stdout[-3000:], resultat.stderr[-1500:], file=sys.stderr)
    return reussi


def controles_modifies() -> list[str]:
    """Les fichiers de contrôle qui diffèrent de la version acceptée : à dire dans le résumé."""
    surveilles = [
        "outils",
        ".claude",
        ".github",
        "pyproject.toml",
        "ecrans/biome.json",
        "ecrans/regles",
    ]
    surveilles += [".githooks", "tests/specs.json"]
    commande = ["git", "diff", "--name-only", "origin/main...HEAD", "--", *surveilles]
    resultat = executer(commande, RACINE)
    return resultat.stdout.split() if resultat.returncode == 0 else []


def regles_ecrites() -> bool:
    """Au tout début, aucune règle métier n'existe : il n'y a rien à mesurer."""
    source = RACINE / "src" / "sillage"
    calculs = [f for f in (source / "commun").glob("*.py") if f.name != "__init__.py"]
    return bool(calculs or list(source.glob("*/regles*")))


def poser_le_crochet() -> None:
    """Git relit chaque envoi avec ce crochet. Non exécutable, il serait ignoré sans bruit."""
    if not (RACINE / ".git").exists():
        return
    crochet = RACINE / ".githooks" / "pre-push"
    if not crochet.exists():  # il reste sur le PC du responsable, hors du dépôt public
        print("À SIGNALER  .githooks/pre-push est absent : les envois ne sont pas relus")
        return
    crochet.chmod(crochet.stat().st_mode | stat.S_IXUSR)
    executer(["git", "config", "core.hooksPath", ".githooks"], RACINE)


def principal() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    poser_le_crochet()
    fautes = controles.tous(RACINE)
    print(f"{'ÉCHEC ' if fautes else 'OK    '} Règles propres à Sillage")
    for faute in fautes:
        print(f"  {faute}", file=sys.stderr)
    etapes = RAPIDES + ([REGLES] if regles_ecrites() else [])
    if "--rapide" not in sys.argv:
        etapes += COMPLETES
    reussites = [lancer(*etape) for etape in etapes]
    for fichier in controles_modifies():
        print(f"À SIGNALER  contrôle modifié : {fichier}")
    return 0 if all(reussites) and not fautes else 1


if __name__ == "__main__":
    sys.exit(principal())
