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


@pytest.mark.exemple("socle-16")
@pytest.mark.parametrize(
    ("code", "refus"),
    [
        (sqlite3.SQLITE_FULL, True),
        (sqlite3.SQLITE_READONLY, True),
        (sqlite3.SQLITE_IOERR, True),
        (sqlite3.SQLITE_IOERR_WRITE, True),  # un cas précis de l'erreur du disque
        (sqlite3.SQLITE_CANTOPEN, True),
        (sqlite3.SQLITE_BUSY, True),
        (sqlite3.SQLITE_ERROR, False),
        (sqlite3.SQLITE_CORRUPT, False),
    ],
)
def test_chaque_refus_du_pc_se_reconnait(code: int, refus: bool) -> None:
    erreur = sqlite3.OperationalError()
    erreur.sqlite_errorcode = code
    assert base.ecriture_refusee(erreur) is refus


@pytest.mark.exigence("SAU-04")
@pytest.mark.exemple("socle-17")
def test_chaque_ecriture_est_forcee_sur_le_disque(tmp_path: Path) -> None:
    with closing(base.ouvrir(tmp_path / "sillage.db")) as connexion:
        assert connexion.execute("PRAGMA synchronous").fetchone() == (2,)  # 2 : FULL


SOCLE = base.MIGRATIONS[0].read_text(encoding="utf-8")


def base_du_socle(fichier: Path, *noms: str) -> None:
    """Une base comme le Socle l'a livrée : version 1."""
    with closing(sqlite3.connect(fichier, autocommit=True)) as ancienne:
        ancienne.executescript(SOCLE)
        for nom in noms:
            ancienne.execute(
                "INSERT INTO entreprise (nom, nom_recherche) VALUES (?, ?)", (nom, nom.lower())
            )
        ancienne.execute("PRAGMA user_version = 1")


@pytest.mark.exigence("SAU-04")
@pytest.mark.exemple("entreprises-I2")
def test_une_base_d_avant_prend_la_forme_d_aujourd_hui(tmp_path: Path) -> None:
    base_du_socle(tmp_path / "sillage.db", "Société Exemple", "Cœur-Exemple SAS")
    with closing(base.ouvrir(tmp_path / "sillage.db")) as connexion:
        lues = connexion.execute(
            "SELECT nom, nom_recherche, a_completer, importee_le, archivee_le FROM entreprise"
        ).fetchall()
        assert lues == [
            ("Société Exemple", "societe exemple", 0, None, None),
            ("Cœur-Exemple SAS", "coeur exemple", 0, None, None),
        ]
        assert connexion.execute("PRAGMA user_version").fetchone() == (base.VERSION,)
        assert connexion.execute("SELECT count(*) FROM domaine").fetchone() == (12,)


@pytest.mark.exigence("SAU-04")
@pytest.mark.exemple("entreprises-I2")
def test_un_changement_qui_echoue_ne_touche_a_rien(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fichier = tmp_path / "sillage.db"
    base_du_socle(fichier, "Société Exemple")
    avant = fichier.read_bytes()
    fautive = tmp_path / "002.sql"
    fautive.write_text("DELETE FROM entreprise; SELECT * FROM table_inconnue;", encoding="utf-8")
    monkeypatch.setattr(base, "MIGRATIONS", [base.MIGRATIONS[0], fautive])
    with pytest.raises(sqlite3.OperationalError, match="table_inconnue"):
        base.ouvrir(fichier)
    assert fichier.read_bytes() == avant


@pytest.mark.exemple("entreprises-I6")
def test_la_base_refuse_les_liens_casses_et_efface_vraiment(tmp_path: Path) -> None:
    with closing(base.ouvrir(tmp_path / "sillage.db")) as connexion:
        assert connexion.execute("PRAGMA foreign_keys").fetchone() == (1,)
        assert connexion.execute("PRAGMA secure_delete").fetchone() == (1,)
