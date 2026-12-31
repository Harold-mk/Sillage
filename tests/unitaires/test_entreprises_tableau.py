"""Ce qu'une ligne d'un fichier importé dit d'une entreprise."""

import pytest

from sillage.entreprises.regles.fiche import Contact, Fiche
from sillage.entreprises.regles.tableau import COLONNES, Colonne, Ligne, lire_ligne, reperer


def lire(**cases: str) -> Ligne:
    """La ligne 2 d'un fichier qui a ces colonnes, dans cet ordre."""
    colonnes = {colonne.champ: colonne for colonne in COLONNES}
    presentes = {rang: colonnes[champ] for rang, champ in enumerate(cases)}
    return lire_ligne(2, list(cases.values()), presentes)


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-50")
def test_les_colonnes_se_reconnaissent_a_leur_titre() -> None:
    titres = ["Ville", " nom ", "TYPE (grand groupe / PME)", "stagiaires de l'ecole", "Nom", ""]
    colonnes, autres = reperer(titres)
    assert {rang: colonne.champ for rang, colonne in colonnes.items()} == {
        1: "nom",
        2: "type",
        3: "stagiaires",
    }
    assert autres == ["ville", "nom"], "une colonne en double se dit, une colonne vide non"


@pytest.mark.exigence("ENT-04")
@pytest.mark.exemple("entreprises-39")
def test_le_modele_dit_les_valeurs_acceptees() -> None:
    assert Colonne("nom", "Nom").en_tete == "Nom"
    avec = Colonne("stagiaires", "Stagiaires de l’école", ("oui", "non"))
    assert avec.en_tete == "Stagiaires de l’école (oui / non)"
    colonnes, autres = reperer([colonne.en_tete for colonne in COLONNES])
    assert (list(colonnes.values()), autres) == (list(COLONNES), []), "le modèle se relit"


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-46")
@pytest.mark.parametrize(
    ("champ", "ecrit", "compris"),
    [
        ("taille", "5000 et plus", "5 000 et plus"),
        ("taille", "10 a 249 salariés", "10 à 249"),
        ("type", "pme", "PME"),
        ("type", "Startup", "start-up"),
        ("source", "linkedin", "LinkedIn"),
        ("source", "Anciens stages de l'école", "anciens stages de l’école"),
        ("stagiaires", "Oui", "oui"),
        ("siren", "000 000 000", "000000000"),
        ("site_web", " laureane.example ", "laureane.example"),
        ("notes", " Une note\nsur deux lignes ", "Une note\nsur deux lignes"),
    ],
)
def test_une_valeur_comprise(champ: str, ecrit: str, compris: str) -> None:
    ligne = lire(nom="Société Exemple", **{champ: ecrit})
    assert (getattr(ligne.fiche, champ), ligne.remarques) == (compris, ())


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-46")
@pytest.mark.exemple("entreprises-66")
@pytest.mark.parametrize(
    ("champ", "ecrit", "remarque"),
    [
        ("taille", "grande", "Taille « grande » non reconnue : à compléter plus tard."),
        ("type", "club", "Type « club » non reconnu : à compléter plus tard."),
        ("source", "Salon", "Source « Salon » non reconnue : laissée vide."),
        ("siren", "123", "SIREN « 123 » non reconnu : laissé vide."),
        ("contact_mail", "alix", "Mail du contact « alix » non reconnu : laissé vide."),
        ("activite", "a" * 5001, "Activité trop longue : laissée vide."),
        ("technologies", "a" * 201, "Technologies trop longues : laissées vides."),
        ("groupe", "a" * 201, "Groupe trop long : laissé vide."),
        ("domaines", f"énergie, {'a' * 201}", "Domaine trop long : laissé vide."),
        ("taille", "a" * 80, f"Taille « {'a' * 60}… » non reconnue : à compléter plus tard."),
    ],
)
def test_une_valeur_laissee_de_cote_se_dit(champ: str, ecrit: str, remarque: str) -> None:
    ligne = lire(nom="Société Exemple", contact_nom="Sacha Témoin", **{champ: ecrit})
    domaines = ("énergie",) if champ == "domaines" else ()
    assert ligne.fiche == Fiche("Société Exemple", domaines=domaines)
    assert ligne.contact == Contact("Sacha Témoin")
    assert ligne.remarques == (remarque,)


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-47")
def test_plusieurs_domaines_dans_une_case() -> None:
    ligne = lire(nom="Société Exemple", domaines=" banque,  cyber sécurité ;-;")
    assert ligne.fiche.domaines == ("banque", "cyber sécurité")


@pytest.mark.exemple("entreprises-51")
@pytest.mark.parametrize(
    ("ecrit", "compris"),
    [
        ("639980001", "0639980001"),
        ("06 39 98 00 01", "06 39 98 00 01"),
        ("+33 6 39 98 00 01", "+33 6 39 98 00 01"),
        ("3980", "3980"),
    ],
)
def test_le_zero_qu_excel_retire(ecrit: str, compris: str) -> None:
    ligne = lire(nom="Société Exemple", contact_nom="Sacha Témoin", contact_telephone=ecrit)
    assert ligne.contact.telephone == compris


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-40")
def test_une_ligne_sans_nom_garde_ce_qu_elle_disait() -> None:
    colonnes = {0: COLONNES[0], 1: COLONNES[5]}
    ligne = lire_ligne(8, ["", " grand  groupe ", "assurance"], colonnes)
    assert (ligne.numero, ligne.fiche.nom, ligne.reste) == (8, "", "grand groupe, assurance")
    assert lire_ligne(3, ["", "a" * 300], colonnes).reste == f"{'a' * 200}…"


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-14")
def test_un_telephone_seul_ne_fait_pas_un_contact() -> None:
    ligne = lire(nom="Société Exemple", contact_telephone="06 39 98 00 01")
    assert ligne.contact == Contact()
    assert ligne.remarques == ("Contact sans nom ni adresse mail : laissé de côté.",)


def test_une_ligne_plus_courte_que_les_titres() -> None:
    colonnes = {0: COLONNES[0], 3: COLONNES[5]}
    assert lire_ligne(2, ["Société Exemple"], colonnes).fiche == Fiche("Société Exemple")
