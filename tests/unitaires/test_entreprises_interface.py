"""Les phrases que l'écran reçoit toutes prêtes."""

from datetime import date

import pytest

from sillage.entreprises.cas_usage.fiche import Connue, ContactLu, Enregistree, FicheLue, Refusee
from sillage.entreprises.cas_usage.liste import Entreprise
from sillage.entreprises.interface import fiche, liste, reponses, saisie
from sillage.entreprises.regles.fiche import Contact, Fiche

JOUR = date(2027, 1, 12)
EXEMPLE = Fiche("Société Exemple")


@pytest.mark.exemple("socle-01")
def test_une_liste_vide_invite_a_commencer() -> None:
    page = liste.page_liste([])
    assert (page["titre"], page["suite"]) == ("Entreprises.", "Ta liste est vide.")


@pytest.mark.exemple("socle-12")
def test_le_titre_compte_les_entreprises() -> None:
    assert liste.page_liste([Entreprise(1, "Société Exemple")])["titre"] == "1 entreprise."
    deux = [Entreprise(2, "Ateliers Morvane"), Entreprise(1, "Société Exemple")]
    page = liste.page_liste(deux)
    assert (page["titre"], page["suite"]) == ("2 entreprises.", "")
    assert page["sous"] == "Par ordre alphabétique"
    assert (page["noms"], page["numeros"]) == (["Ateliers Morvane", "Société Exemple"], [2, 1])


@pytest.mark.exemple("entreprises-06")
def test_une_fiche_sans_rien_n_affiche_aucun_champ_vide() -> None:
    page = fiche.page(FicheLue(1, EXEMPLE))
    assert (page["titre"], page["suite"]) == ("Société Exemple.", "")
    assert page["sous"] == "Fiche à remplir quand tu voudras."
    assert (page["sait"], page["infos"], page["contacts"]) == ([], [], [])


@pytest.mark.exemple("entreprises-01")
def test_une_fiche_complete() -> None:
    complete = Fiche(
        nom="Énergies Lauréane",
        taille="moins de 10",
        type="start-up",
        domaines=("Énergie", "BTP"),
        activite="Leur activité.",
        actualite="Leur actualité.",
        technologies="Python",
        site_web="laureane.example",
        page_carrieres="bientôt",
        source="anciens stages de l’école",
        stagiaires="non",
        interet="Équipe données",
        groupe="Groupe Exemple",
        siren="000000000",
    )
    page = fiche.page(FicheLue(1, complete, archivee_le=JOUR))
    assert (page["suite"], page["sous"]) == ("Archivée.", "Start-up, énergie et BTP")
    assert page["sait"] == ["Leur activité.", "Leur actualité."]
    assert [(info["titre"], info["texte"]) for info in page["infos"]] == [
        ("Taille", "Moins de 10 salariés"),
        ("Type", "Start-up"),
        ("Domaine", "Énergie, BTP"),
        ("Technologies", "Python"),
        ("Site web", "laureane.example"),
        ("Page carrières", "bientôt"),
        ("Trouvée grâce à", "Anciens stages de l’école"),
        ("Stagiaires de l’école", "Pas encore"),
        ("Ce qui t’intéresse", "Équipe données"),
        ("Groupe", "Groupe Exemple"),
        ("SIREN", "000 000 000"),
    ]
    sites = {info["titre"]: info["site"] for info in page["infos"] if info["site"]}
    assert sites == {"Site web": "site_web"}, "« bientôt » n'est pas un site"


@pytest.mark.exemple("entreprises-22")
@pytest.mark.parametrize(
    ("combien", "question"),
    [
        (0, "Supprimer définitivement la fiche ?"),
        (1, "Supprimer définitivement la fiche et 1 contact ?"),
        (2, "Supprimer définitivement la fiche et 2 contacts ?"),
    ],
)
def test_la_question_avant_de_supprimer(combien: int, question: str) -> None:
    contacts = tuple(ContactLu(numero, Contact("Sacha Témoin")) for numero in range(combien))
    assert fiche.page(FicheLue(1, EXEMPLE, contacts))["suppression"] == question


@pytest.mark.exemple("entreprises-07")
def test_les_trois_en_tetes_du_formulaire() -> None:
    nouvelle = saisie.page_saisie(None, ["Énergie"], JOUR)
    assert (nouvelle["suite"], nouvelle["phrase"]) == ("Qui est-ce ?", "Le nom suffit")
    assert (nouvelle["contact"], nouvelle["second"]) == (True, None)
    assert nouvelle["choix"]["domaines"] == [{"valeur": "Énergie", "texte": "Énergie"}]
    tailles = [choix["texte"] for choix in nouvelle["choix"]["taille"]]
    assert tailles[1:] == ["10 à 249 salariés", "250 à 4 999 salariés", "5 000 salariés et plus"]

    modifiee = saisie.page_saisie(FicheLue(1, EXEMPLE), [], JOUR)
    assert (modifiee["titre"], modifiee["suite"]) == ("Société Exemple.", "Modifier la fiche.")
    assert (modifiee["contact"], modifiee["second"]) == (False, "Annuler")

    importee = FicheLue(1, EXEMPLE, a_completer=True, importee_le=JOUR)
    page = saisie.page_saisie(importee, [], JOUR)
    assert (page["suite"], page["haut"]) == ("À compléter.", "Importée le 12 janvier")
    assert page["phrase"] == "Il manque la taille, le type et le domaine"
    assert (page["contact"], page["second"]) == (True, "Masquer le rappel")


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-35")
@pytest.mark.exemple("entreprises-36")
def test_ce_que_dit_un_enregistrement() -> None:
    a_moitie = FicheLue(1, Fiche("Ardelis", taille="10 à 249", type="PME"), a_completer=True)
    note = saisie.note_de_modification(a_moitie, Enregistree(1))
    assert note == "Enregistré. Il manque encore le domaine."
    partie = saisie.note_de_modification(FicheLue(1, EXEMPLE), Enregistree(1, rappel_parti=True))
    assert partie == "Fiche complète. Le rappel disparaît."
    simple = saisie.note_de_modification(FicheLue(1, EXEMPLE), Enregistree(1))
    assert simple == "Modifications enregistrées."
    complete = Fiche("Ardelis", taille="10 à 249", type="PME", domaines=("Industrie",))
    assert saisie.rappel(complete)[0] == "Tout y est"


@pytest.mark.exemple("entreprises-05")
@pytest.mark.exemple("entreprises-12")
def test_un_refus_montre_le_champ_et_une_alerte_les_archives() -> None:
    assert reponses.refus(Refusee("Non.", "siren"))["champ"] == "siren"
    assert reponses.refus(Refusee("Non.")) == {"etat": "refusee", "message": "Non."}
    archivee = reponses.alerte(Connue(1, "Groupe Ormeraie", archivee=True))
    assert archivee == {"connue": "Groupe Ormeraie", "archivee": True}
    assert reponses.alerte(None) == {"connue": None}
