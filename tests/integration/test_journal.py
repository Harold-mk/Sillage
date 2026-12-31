"""Le journal dit ce qui s'est passé, sans jamais un contenu (SEC-03)."""

import re
from contextlib import closing
from pathlib import Path

import pytest

from sillage.socle.journal import Fait, Journal


@pytest.mark.exigence("SEC-03")
def test_une_action_un_numero_un_type_d_erreur(tmp_path: Path) -> None:
    with closing(Journal(tmp_path / "journal.txt")) as journal:
        journal.noter(Fait.ENTREPRISE_CREEE, numero=12)
        journal.noter(Fait.ERREUR_IMPREVUE, erreur=ValueError("Société Exemple"))
    lignes = (tmp_path / "journal.txt").read_text(encoding="utf-8").splitlines()
    assert re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d  entreprise créée, n° 12", lignes[0])
    assert lignes[1].endswith("  erreur imprévue, ValueError")
