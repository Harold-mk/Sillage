"""Enregistrer et lister des entreprises, avec la vraie base."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest

from sillage.entreprises import cas_usage
from sillage.entreprises.adaptateurs import EntreprisesSqlite
from sillage.socle import base
from sillage.socle.journal import Journal


@pytest.fixture
def connexion(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(base.ouvrir(tmp_path / "sillage.db")) as connexion:
        yield connexion


@pytest.fixture
def liste(connexion: sqlite3.Connection, tmp_path: Path) -> Iterator[EntreprisesSqlite]:
    with closing(Journal(tmp_path / "journal.txt")) as journal:
        yield EntreprisesSqlite(connexion, journal)


@pytest.mark.exemple("socle-08")
def test_l_alerte_montre_le_nom_deja_enregistre(liste: EntreprisesSqlite) -> None:
    exemple = cas_usage.Enregistree("Société Exemple")
    assert cas_usage.enregistrer(liste, " Société  Exemple", autre=False) == exemple
    assert cas_usage.deja_connue(liste, "SOCIETE EXEMPLE") == "Société Exemple"
    connue = cas_usage.Connue("Société Exemple")
    assert cas_usage.enregistrer(liste, "societe exemple", autre=False) == connue


@pytest.mark.exemple("socle-06")
def test_une_saisie_vide_ne_ressemble_a_rien(liste: EntreprisesSqlite) -> None:
    assert cas_usage.deja_connue(liste, "  ") is None


def test_un_nom_piege_reste_du_texte(liste: EntreprisesSqlite) -> None:
    nom = "Exemple'); DROP TABLE entreprise; --"
    cas_usage.enregistrer(liste, nom, autre=False)
    assert cas_usage.lister(liste) == [cas_usage.Entreprise(1, nom)]


def test_un_defaut_de_sillage_n_est_pas_un_refus_du_pc(
    liste: EntreprisesSqlite, connexion: sqlite3.Connection
) -> None:
    connexion.execute("DROP TABLE entreprise")
    with pytest.raises(sqlite3.OperationalError):
        liste.ajouter("Société Exemple", "societe exemple")
