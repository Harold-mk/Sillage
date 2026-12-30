"""Lancé par Claude Code quand il croit avoir fini : le renvoie au travail si un contrôle échoue.

Il ne le fait qu'une fois de suite. Le contrôle qui bloque vraiment est celui de GitHub.
"""

import json
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def sortie(*commande: str) -> str:
    resultat = subprocess.run(
        commande, cwd=RACINE, capture_output=True, encoding="utf-8", check=False
    )
    return resultat.stdout.strip()


def rien_a_verifier() -> bool:
    modifie = sortie("git", "status", "--porcelain")
    en_avance = sortie("git", "log", "--oneline", "origin/main..HEAD")
    return not modifie and not en_avance


def principal() -> int:
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    if json.load(sys.stdin).get("stop_hook_active") or rien_a_verifier():
        return 0
    commande = [sys.executable, str(RACINE / "outils" / "verifier.py"), "--rapide"]
    resultat = subprocess.run(
        commande, cwd=RACINE, capture_output=True, encoding="utf-8", check=False
    )
    if resultat.returncode == 0:
        return 0
    print("Ce n'est pas fini, un contrôle échoue :", file=sys.stderr)
    print(resultat.stdout[-2000:], resultat.stderr[-6000:], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(principal())
