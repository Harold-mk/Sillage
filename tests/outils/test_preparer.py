"""Le raccourci « Sillage (essai) » ouvre des données à part, jamais les vraies (D-33)."""

import os
import subprocess
from pathlib import Path

import pytest

import preparer

LIRE = (
    "$r = (New-Object -ComObject WScript.Shell).CreateShortcut($env:RACCOURCI);"
    "[Console]::OutputEncoding = [Text.Encoding]::UTF8;"
    "$r.TargetPath; $r.Arguments; $r.IconLocation"
)


@pytest.mark.exemple("socle-01")
@pytest.mark.exemple("socle-I7")
def test_le_raccourci_ouvre_les_donnees_d_essai(tmp_path: Path) -> None:
    raccourci = preparer.poser_le_raccourci(tmp_path)
    assert raccourci == tmp_path / "Sillage (essai).lnk"
    lu = subprocess.run(  # noqa: S603
        [preparer.POWERSHELL, "-NoProfile", "-Command", LIRE],
        env={**os.environ, "RACCOURCI": str(raccourci)},
        capture_output=True,
        encoding="utf-8",
        check=True,
    ).stdout.splitlines()
    essai = preparer.RACINE / "dist" / "essai"
    assert Path(lu[0]) == preparer.RACINE / ".venv" / "Scripts" / "pythonw.exe"
    assert lu[1] == f'-m sillage.demarrage "{essai}"'
    icone = Path(lu[2].rpartition(",")[0])
    assert icone.name == "sillage.ico"
    assert icone.exists()
