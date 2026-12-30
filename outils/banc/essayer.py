"""Éprouve les contrôles : une faute à la fois dans un petit projet, chacune doit être repérée.

uv run python outils/banc/essayer.py            toutes les fautes
uv run python outils/banc/essayer.py 3 12       seulement ces numéros
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent.parent
PROJET = RACINE / "outils" / "banc" / "projet"
sys.path.insert(0, str(RACINE / "outils" / "banc"))

from fautes import FAUTES, Faute  # noqa: E402  (le dossier du banc doit d'abord être connu)

IGNORES = shutil.ignore_patterns(
    ".git", ".venv", "node_modules", "__pycache__", ".*_cache", ".coverage", "prive"
)


def preparer(dossier: Path) -> None:
    """Les vrais contrôles du dépôt, appliqués au petit projet du banc."""
    shutil.copytree(RACINE, dossier, ignore=IGNORES, dirs_exist_ok=True)
    for nom in ("src", "tests"):
        shutil.rmtree(dossier / nom)
        shutil.copytree(PROJET / nom, dossier / nom)
    shutil.copytree(PROJET / "ecrans", dossier / "ecrans", dirs_exist_ok=True)
    reglages = dossier / "pyproject.toml"
    texte = reglages.read_text(encoding="utf-8")
    modules = 'containers = ["sillage.suivi", "sillage.candidatures"]'
    ecrire(reglages, re.sub(r"^containers = .*$", modules, texte, flags=re.MULTILINE))
    lier(RACINE / "ecrans" / "node_modules", dossier / "ecrans" / "node_modules")


def lier(source: Path, cible: Path) -> None:
    if sys.platform == "win32":
        commande = ["cmd", "/c", "mklink", "/J", str(cible), str(source)]
        subprocess.run(commande, check=True, capture_output=True)
    else:
        cible.symlink_to(source)


def ecrire(chemin: Path, texte: str) -> None:
    chemin.write_text(texte, encoding="utf-8", newline="\n")


def essayer(numero: int, faute: Faute, place: Path) -> tuple[bool, str]:
    dossier = place / f"{numero:02d}"
    preparer(dossier)
    faute.poser(dossier)
    commande = [sys.executable, "outils/verifier.py"] + ([] if faute.ecran else ["--rapide"])
    absent = str(dossier / "sans-dossier-prive")
    reglages = {"PYTHONPATH": str(dossier / "src"), "PYTHONUTF8": "1", "SILLAGE_PRIVE": absent}
    resultat = subprocess.run(
        commande,
        cwd=dossier,
        env={**os.environ, **reglages},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    echecs = [
        ligne[6:].split(" (")[0].strip()
        for ligne in resultat.stdout.splitlines()
        if ligne.startswith("ÉCHEC")
    ]
    attendu = (resultat.returncode != 0) == faute.a_reperer and (
        not faute.a_reperer or faute.par in " ".join(echecs)
    )
    detail = ", ".join(echecs) or "aucun contrôle"
    if not attendu:
        detail += "\n" + resultat.stdout[-1500:] + resultat.stderr[-3000:]
    return attendu, detail


def principal() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    choix = {int(numero) for numero in sys.argv[1:]}
    fautes = [(i, faute) for i, faute in enumerate(FAUTES) if not choix or i in choix]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place:
        with ThreadPoolExecutor(max(2, (os.cpu_count() or 2) - 1)) as equipe:
            resultats = list(equipe.map(lambda x: essayer(x[0], x[1], Path(place)), fautes))
        for i, _ in fautes:  # délier avant l'effacement, pour ne jamais vider le vrai dossier
            delier(Path(place) / f"{i:02d}" / "ecrans" / "node_modules")
    for (i, faute), (attendu, detail) in zip(fautes, resultats, strict=True):
        print(f"{'OK    ' if attendu else 'ÉCHEC '} {i:02d} {faute.nom} : {detail}")
    reussies = sum(attendu for attendu, _ in resultats)
    print(
        f"{reussies} sur {len(fautes)}, dont {sum(not f.a_reperer for _, f in fautes)} sans faute"
    )
    return 0 if reussies == len(fautes) else 1


def delier(lien: Path) -> None:
    if sys.platform == "win32":
        lien.rmdir()  # retire la jonction, pas ce qu'elle montre
    else:
        lien.unlink()


if __name__ == "__main__":
    sys.exit(principal())
