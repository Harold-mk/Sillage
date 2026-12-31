"""Prépare Sillage sur ce PC, à lancer après chaque nouvelle version à essayer :

uv run python outils/preparer.py

Fabrique les écrans, puis pose « Sillage (essai) » sur le bureau. Ce raccourci ouvre des données
fictives, rangées dans dist/essai : les vraies données ne sont jamais ouvertes (D-33).
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
ESSAI = RACINE / "dist" / "essai"
POWERSHELL = shutil.which("powershell") or "powershell"
NPM = shutil.which("npm") or "npm"
POSER = (
    "$ErrorActionPreference = 'Stop';"
    "$r = (New-Object -ComObject WScript.Shell).CreateShortcut($env:RACCOURCI);"
    "$r.TargetPath = $env:PROGRAMME; $r.Arguments = $env:DEMANDE;"
    "$r.WorkingDirectory = $env:DOSSIER; $r.IconLocation = $env:ICONE; $r.Save()"
)
BUREAU = (
    "[Console]::OutputEncoding = [Text.Encoding]::UTF8; [Environment]::GetFolderPath('Desktop')"
)


def poser_le_raccourci(dossier: Path) -> Path:
    raccourci = dossier / "Sillage (essai).lnk"
    valeurs = {
        "RACCOURCI": raccourci,
        "PROGRAMME": RACINE / ".venv" / "Scripts" / "pythonw.exe",
        "DEMANDE": f'-m sillage.demarrage "{ESSAI}"',
        "DOSSIER": RACINE,
        "ICONE": RACINE / "src" / "sillage" / "socle" / "icone" / "sillage.ico",
    }
    demander_a_windows(POSER, {nom: str(valeur) for nom, valeur in valeurs.items()})
    return raccourci


def demander_a_windows(commande: str, valeurs: dict[str, str]) -> str:
    return subprocess.run(
        [POWERSHELL, "-NoProfile", "-Command", commande],
        env={**os.environ, **valeurs},
        capture_output=True,
        encoding="utf-8",
        check=True,
    ).stdout.strip()


def principal() -> int:
    subprocess.run([NPM, "run", "build"], cwd=RACINE / "ecrans", check=True, capture_output=True)
    raccourci = poser_le_raccourci(Path(demander_a_windows(BUREAU, {})))
    print(f"Prêt : double-clique sur « {raccourci.stem} », sur ton bureau.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
