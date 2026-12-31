"""La base sur un vrai disque : naître entière, et ne jamais remplacer des données illisibles."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from sillage.socle import base


def test_une_base_neuve_nait_entiere(tmp_path: Path) -> None:
    fichier = tmp_path / "sillage.db"
    with closing(base.ouvrir(fichier)) as connexion:
        assert connexion.execute("SELECT count(*) FROM entreprise").fetchone() == (0,)
    assert [chemin.name for chemin in tmp_path.iterdir()] == ["sillage.db"]


def test_une_creation_interrompue_recommence(tmp_path: Path) -> None:
    (tmp_path / "sillage.db.nouveau").write_bytes(b"creation interrompue")
    with closing(base.ouvrir(tmp_path / "sillage.db")) as connexion:
        assert connexion.execute("SELECT count(*) FROM entreprise").fetchone() == (0,)


@pytest.mark.exemple("socle-14")
def test_un_fichier_vide_n_est_pas_une_liste_vide(tmp_path: Path) -> None:
    fichier = tmp_path / "sillage.db"
    fichier.touch()
    with pytest.raises(base.DonneesIllisiblesError):
        base.ouvrir(fichier)
    assert fichier.read_bytes() == b""


@pytest.mark.exemple("socle-16")
def test_seul_un_refus_d_ecrire_se_dit_a_l_utilisateur(tmp_path: Path) -> None:
    with closing(base.ouvrir(tmp_path / "sillage.db")) as connexion:
        with pytest.raises(sqlite3.OperationalError) as faute:
            connexion.execute("SELECT * FROM table_inconnue")
        assert not base.ecriture_refusee(faute.value)
        connexion.execute("PRAGMA query_only = ON")
        with pytest.raises(sqlite3.OperationalError) as refus:
            connexion.execute("DELETE FROM reglage")
        assert base.ecriture_refusee(refus.value)
