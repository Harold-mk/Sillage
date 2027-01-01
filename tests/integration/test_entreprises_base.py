"""Ranger des fiches et des contacts, avec la vraie base."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from sillage.entreprises.adaptateurs.fiches import FichesSqlite
from sillage.entreprises.adaptateurs.liste import ListeSqlite
from sillage.entreprises.cas_usage import fiche as gestes
from sillage.entreprises.cas_usage.domaines import Changements
from sillage.entreprises.cas_usage.fiche import Connue, Enregistree, Refusee
from sillage.entreprises.cas_usage.importation import Plan, Prevision, importer
from sillage.entreprises.regles.fiche import Contact, Fiche
from sillage.entreprises.regles.liste import Domaine, Entreprise
from sillage.entreprises.regles.tableau import Ligne
from sillage.socle import base
from sillage.socle.journal import Journal

EXEMPLE = Fiche("Société Exemple")
COMPLETE = Fiche(
    nom="Énergies Lauréane",
    taille="10 à 249",
    type="PME",
    domaines=("Énergie", "Banque"),
    activite="Leur activité.",
    actualite="Leur actualité.",
    technologies="SQL, Python",
    site_web="laureane.example",
    page_carrieres="laureane.example/emplois",
    source="LinkedIn",
    stagiaires="non",
    interet="Équipe données",
    groupe="Groupe Exemple",
    siren="000000000",
    notes="Une note.",
)
PERSONNE = Contact()
SACHA = Contact("Sacha Témoin", "Recrutement", "sacha@example.com", "06 39 98 00 01")


@pytest.fixture
def connexion(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    with closing(base.ouvrir(tmp_path / "sillage.db")) as connexion:
        yield connexion


@pytest.fixture
def journal(tmp_path: Path) -> Iterator[Journal]:
    with closing(Journal(tmp_path / "journal.txt")) as journal:
        yield journal


@pytest.fixture
def fiches(connexion: sqlite3.Connection, journal: Journal) -> FichesSqlite:
    return FichesSqlite(connexion, journal)


@pytest.fixture
def liste(connexion: sqlite3.Connection, journal: Journal) -> ListeSqlite:
    return ListeSqlite(connexion, journal)


def ajouter(fiches: FichesSqlite, fiche: Fiche, contact: Contact = PERSONNE) -> int:
    rendu = gestes.enregistrer(fiches, fiche, contact, autre=True)
    assert isinstance(rendu, Enregistree)
    return rendu.numero


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-01")
@pytest.mark.parametrize("stagiaires", ["oui", "non", ""])
def test_une_fiche_se_relit_comme_elle_a_ete_ecrite(fiches: FichesSqlite, stagiaires: str) -> None:
    fiche = replace(COMPLETE, stagiaires=stagiaires)
    lue = fiches.lire(ajouter(fiches, fiche, SACHA))
    assert lue.fiche == fiche
    assert [lu.contact for lu in lue.contacts] == [SACHA]
    assert (lue.a_completer, lue.importee_le, lue.archivee_le) == (False, None, None)


@pytest.mark.exemple("entreprises-20")
@pytest.mark.exemple("entreprises-34")
def test_les_dates_et_le_rappel_se_relisent(fiches: FichesSqlite) -> None:
    numero = ajouter(fiches, EXEMPLE)
    jour = date(2027, 1, 12)
    gestes.changer(
        fiches,
        numero,
        lambda lue: replace(lue, a_completer=True, importee_le=jour, archivee_le=jour),
    )
    lue = fiches.lire(numero)
    assert (lue.a_completer, lue.importee_le, lue.archivee_le) == (True, jour, jour)
    assert fiches.connues("societe exemple") == [Connue(numero, "Société Exemple", archivee=True)]


@pytest.mark.exemple("socle-08")
@pytest.mark.exemple("entreprises-05")
def test_l_alerte_montre_le_nom_deja_enregistre(fiches: FichesSqlite) -> None:
    assert gestes.deja_connue(fiches, "  ") is None
    archivee = ajouter(fiches, EXEMPLE)
    gestes.changer(fiches, archivee, lambda lue: replace(lue, archivee_le=date(2027, 1, 12)))
    connue = Connue(archivee, "Société Exemple", archivee=True)
    saisie = Fiche("societe exemple")
    assert gestes.enregistrer(fiches, saisie, PERSONNE, autre=False) == connue
    ici = ajouter(fiches, saisie)
    assert gestes.deja_connue(fiches, "SOCIETE EXEMPLE") == Connue(ici, "societe exemple")


@pytest.mark.exemple("entreprises-08")
@pytest.mark.exemple("entreprises-09")
def test_renommer(fiches: FichesSqlite) -> None:
    un, deux = ajouter(fiches, EXEMPLE), ajouter(fiches, Fiche("Ateliers Morvane"))
    connue = Connue(un, "Société Exemple")
    assert gestes.modifier(fiches, deux, EXEMPLE, PERSONNE, autre=False) == connue
    corrige = Fiche("ateliers morvane SAS")
    assert gestes.modifier(fiches, deux, corrige, PERSONNE, autre=False) == Enregistree(deux)
    assert gestes.modifier(fiches, deux, EXEMPLE, PERSONNE, autre=True) == Enregistree(deux)
    # Deux fiches du même nom : modifier l'une sans la renommer n'alerte plus.
    changee = replace(EXEMPLE, type="PME")
    assert gestes.modifier(fiches, deux, changee, PERSONNE, autre=False) == Enregistree(deux)


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-36")
def test_modifier_garde_les_notes_et_fait_partir_le_rappel(fiches: FichesSqlite) -> None:
    numero = ajouter(fiches, EXEMPLE)
    gestes.noter(fiches, numero, " Une note. ")
    gestes.changer(fiches, numero, lambda lue: replace(lue, a_completer=True))
    a_moitie = replace(COMPLETE, notes="", domaines=())
    assert gestes.modifier(fiches, numero, a_moitie, PERSONNE, autre=False) == Enregistree(numero)
    assert fiches.lire(numero).a_completer
    complete = replace(COMPLETE, notes="")
    rendu = gestes.modifier(fiches, numero, complete, SACHA, autre=False)
    assert rendu == Enregistree(numero, rappel_parti=True)
    lue = fiches.lire(numero)
    assert (lue.fiche.notes, lue.a_completer, len(lue.contacts)) == (" Une note. ", False, 1)


@pytest.mark.exemple("entreprises-11")
def test_un_domaine_nouveau_ne_se_double_pas(fiches: FichesSqlite) -> None:
    avant = fiches.domaines()
    saisie = replace(EXEMPLE, domaines=("cybersécurité", "Cybersecurite", "energie"))
    assert fiches.lire(ajouter(fiches, saisie)).fiche.domaines[-1] == "Énergie"
    assert fiches.domaines()[: len(avant)] == avant


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-17")
@pytest.mark.exemple("entreprises-22")
def test_modifier_et_supprimer_un_contact(
    fiches: FichesSqlite, connexion: sqlite3.Connection
) -> None:
    numero = ajouter(fiches, EXEMPLE, SACHA)
    [sacha] = fiches.lire(numero).contacts
    noa = Contact("Noa Modèle")
    assert fiches.modifier_contact(sacha.numero, noa) == numero
    assert fiches.ajouter_contact(numero, SACHA) == numero
    assert [lu.contact for lu in fiches.lire(numero).contacts] == [noa, SACHA]
    assert fiches.supprimer_contact(sacha.numero) == numero
    assert [lu.contact for lu in fiches.lire(numero).contacts] == [SACHA]
    fiches.supprimer(numero)
    assert connexion.execute("SELECT count(*) FROM contact").fetchone() == (0,)


@pytest.mark.exigence("SEC-03")
def test_le_journal_note_chaque_geste_et_aucun_nom(
    fiches: FichesSqlite, liste: ListeSqlite, tmp_path: Path
) -> None:
    numero = ajouter(fiches, EXEMPLE, SACHA)
    [sacha] = fiches.lire(numero).contacts
    gestes.modifier(fiches, numero, replace(EXEMPLE, type="PME"), PERSONNE, autre=False)
    fiches.ajouter_contact(numero, Contact("Noa Modèle"))
    noa = fiches.lire(numero).contacts[-1]
    fiches.modifier_contact(sacha.numero, replace(SACHA, fonction="Accueil"))
    fiches.supprimer_contact(sacha.numero)
    liste.changer_les_domaines(Changements({}, [], "Mer"))
    fiches.supprimer(numero)
    lignes = (tmp_path / "journal.txt").read_text(encoding="utf-8").splitlines()
    assert [ligne.split("  ", 1)[1] for ligne in lignes] == [
        f"entreprise créée, n° {numero}",
        f"entreprise modifiée, n° {numero}",
        f"contact enregistré, n° {noa.numero}",
        f"contact enregistré, n° {sacha.numero}",
        f"contact supprimé, n° {sacha.numero}",
        "domaines modifiés",
        f"entreprise supprimée, n° {numero}",
    ]


@pytest.mark.exemple("entreprises-65")
def test_un_refus_du_pc_annule_tout(fiches: FichesSqlite, connexion: sqlite3.Connection) -> None:
    pages = connexion.execute("PRAGMA page_count").fetchone()[0]
    connexion.execute(f"PRAGMA max_page_count = {pages}")
    longue = replace(COMPLETE, domaines=("Domaine nouveau",), activite="a" * 5000)
    refus = Refusee(gestes.PC_REFUSE)
    rendus = [gestes.enregistrer(fiches, longue, SACHA, autre=True) for _ in range(9)]
    assert rendus[-1] == refus
    assert not connexion.in_transaction
    reussies = sum(isinstance(rendu, Enregistree) for rendu in rendus)
    comptees = connexion.execute(
        "SELECT (SELECT count(*) FROM entreprise), (SELECT count(*) FROM contact)"
    ).fetchone()
    assert comptees == (reussies, reussies)


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-41")
@pytest.mark.exemple("entreprises-42")
def test_un_import_se_range_comme_il_a_ete_prevu(
    fiches: FichesSqlite, connexion: sqlite3.Connection, tmp_path: Path
) -> None:
    connue = ajouter(fiches, EXEMPLE, replace(SACHA, telephone=""))
    noa, jour = Contact("Noa Modèle"), date(2027, 1, 12)
    nouvelle = replace(COMPLETE, domaines=("Énergie", "Mer"))
    lignes = [
        Ligne(2, replace(EXEMPLE, type="PME"), SACHA),
        Ligne(3, EXEMPLE, noa),
        Ligne(4, nouvelle, noa),
        Ligne(5, Fiche("Ateliers Morvane"), PERSONNE),
    ]
    prevu = Prevision(fiches, lignes, jour).avancer()
    assert fiches.connues("ateliers morvane") == [], "un aperçu n'enregistre rien"
    assert importer(fiches, lignes, jour) == prevu
    lue = fiches.lire(connue)
    assert (lue.fiche.type, [lu.contact for lu in lue.contacts]) == ("PME", [SACHA, noa])
    assert (lue.importee_le, lue.a_completer) == (None, False)
    rangees = [fiches.lire(fiches.connues(nom)[0].numero) for nom in ("energies laureane",)]
    [morvane] = fiches.connues("ateliers morvane")
    rangees.append(fiches.lire(morvane.numero))
    assert [lue.fiche for lue in rangees] == [nouvelle, Fiche("Ateliers Morvane")]
    assert [(lue.importee_le, lue.a_completer) for lue in rangees] == [(jour, False), (jour, True)]
    ecrites = connexion.total_changes
    encore = importer(fiches, lignes, jour)
    assert isinstance(encore, Plan)
    assert connexion.total_changes == ecrites, "un second import n'écrit rien"
    assert (encore.nouvelles, {retenue.ajouts for retenue in encore.connues}) == ((), {()})
    journal = (tmp_path / "journal.txt").read_text(encoding="utf-8")
    assert journal.count("fichier importé") == 2
    assert "Morvane" not in journal


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-63")
def test_un_import_refuse_par_le_pc_ne_laisse_rien(
    fiches: FichesSqlite, connexion: sqlite3.Connection
) -> None:
    pages = connexion.execute("PRAGMA page_count").fetchone()[0]
    connexion.execute(f"PRAGMA max_page_count = {pages + 5}")
    lignes = [Ligne(rang, Fiche(f"Atelier {rang}", notes="a" * 900), SACHA) for rang in range(99)]
    assert importer(fiches, lignes, date(2027, 1, 12)) == Refusee(gestes.PC_REFUSE)
    comptees = "SELECT (SELECT count(*) FROM entreprise), (SELECT count(*) FROM contact)"
    assert connexion.execute(comptees).fetchone() == (0, 0)


def test_un_nom_piege_reste_du_texte(fiches: FichesSqlite) -> None:
    piege = Fiche("Exemple'); DROP TABLE entreprise; --")
    assert fiches.lire(ajouter(fiches, piege)).fiche == piege


def test_un_defaut_de_sillage_n_est_pas_un_refus_du_pc(
    fiches: FichesSqlite, connexion: sqlite3.Connection
) -> None:
    connexion.execute("ALTER TABLE contact RENAME TO ailleurs")
    with pytest.raises(sqlite3.OperationalError, match="contact"):
        gestes.enregistrer(fiches, EXEMPLE, SACHA, autre=False)
    assert fiches.connues("societe exemple") == [], "la fiche sans son contact ne reste pas"


def test_une_fiche_disparue_ne_s_invente_pas(fiches: FichesSqlite) -> None:
    with pytest.raises(LookupError):
        fiches.lire(1)


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-23")
def test_la_liste_montre_l_essentiel_de_chaque_fiche(
    fiches: FichesSqlite, liste: ListeSqlite
) -> None:
    complete = ajouter(fiches, COMPLETE, Contact(mail="contact@example.com"))
    fiches.ajouter_contact(complete, SACHA)
    archivee = ajouter(fiches, EXEMPLE)
    jour = date(2027, 1, 12)
    gestes.changer(
        fiches,
        archivee,
        lambda lue: replace(lue, a_completer=True, importee_le=jour, archivee_le=jour),
    )
    numeros = {domaine.nom: domaine.numero for domaine in liste.domaines()}
    domaines = tuple(Domaine(numeros[nom], nom) for nom in ("Énergie", "Banque"))
    assert liste.toutes() == [
        Entreprise(
            complete,
            "Énergies Lauréane",
            "10 à 249",
            "PME",
            "LinkedIn",
            domaines,
            "contact@example.com",
        ),
        Entreprise(
            archivee, "Société Exemple", a_completer=True, importee_le=jour, archivee_le=jour
        ),
    ]


@pytest.mark.exemple("entreprises-31")
@pytest.mark.exemple("entreprises-32")
def test_deux_domaines_echangent_leurs_noms(fiches: FichesSqlite, liste: ListeSqlite) -> None:
    numero = ajouter(fiches, replace(EXEMPLE, domaines=("Banque",)))
    avant = {domaine.nom: domaine for domaine in liste.domaines()}
    assert (avant["Banque"].fiches, avant["Médias"].fiches) == (1, 0)
    banque, sante, medias = (avant[nom].numero for nom in ("Banque", "Santé", "Médias"))
    liste.changer_les_domaines(Changements({banque: "Santé", sante: "Banque"}, [medias], "Mer"))
    apres = {domaine.numero: domaine.nom for domaine in liste.domaines()}
    assert (apres[banque], apres[sante], medias in apres) == ("Santé", "Banque", False)
    assert "Mer" in apres.values()
    assert fiches.lire(numero).fiche.domaines == ("Santé",)


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-66")
def test_une_note_trop_longue_se_refuse(fiches: FichesSqlite) -> None:
    numero = ajouter(fiches, EXEMPLE)
    assert gestes.noter(fiches, numero, "a" * 5000) == Enregistree(numero)
    refus = Refusee("Ce texte est trop long : 5\u202f000 caractères au plus.")
    assert gestes.noter(fiches, numero, "b" * 5001) == refus
    assert fiches.lire(numero).fiche.notes == "a" * 5000
