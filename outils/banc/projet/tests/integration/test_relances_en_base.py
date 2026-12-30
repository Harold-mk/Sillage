"""La première relance, de la demande jusqu'à la vraie base."""

import sqlite3
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

import sillage
from sillage.suivi.adaptateurs import RelancesSqlite
from sillage.suivi.cas_usage import planifier_premiere_relance

MIGRATIONS = Path(sillage.__file__).parent / "socle" / "migrations"


@pytest.fixture
def base() -> Iterator[sqlite3.Connection]:
    connexion = sqlite3.connect(":memory:")
    for fichier in sorted(MIGRATIONS.glob("*.sql")):
        connexion.executescript(fichier.read_text(encoding="utf-8"))
    connexion.executescript(
        """
        INSERT INTO entreprise (id, nom, nom_recherche) VALUES (1, 'Société Exemple', 'exemple');
        INSERT INTO campagne (id, nom) VALUES (1, 'Alternance');
        INSERT INTO candidature (id, entreprise_id, campagne_id, type, intitule, source, creee_le)
        VALUES (1, 1, 1, 'spontanée', 'Data', 'APEC', '2027-01-05');
        """
    )
    yield connexion
    connexion.close()


@pytest.mark.exigence("SPO-05")
@pytest.mark.exemple("suivi-I1")
def test_la_relance_prevue_est_enregistree(base: sqlite3.Connection) -> None:
    planifier_premiere_relance(RelancesSqlite(base), candidature=1, envoyee_le=date(2027, 1, 5))
    lignes = base.execute("SELECT prevue_le, etat FROM relance").fetchall()
    assert lignes == [("2027-01-19", "à faire")]
