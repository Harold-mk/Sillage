"""Chercher, filtrer, compter : ce que la page de la liste affiche."""

from dataclasses import replace
from datetime import date
from typing import Any

import pytest

from sillage.entreprises.cas_usage.domaines import Changements, modifier_domaines
from sillage.entreprises.cas_usage.fiche import Refusee
from sillage.entreprises.cas_usage.liste import lister, page_de
from sillage.entreprises.interface.liste import page_liste
from sillage.entreprises.regles.liste import Criteres, Domaine, Entreprise, contient, filtre

JOUR = date(2027, 1, 12)
ENERGIE, INDUSTRIE = Domaine(5, "Énergie", 3), Domaine(4, "Industrie")
LAUREANE = Entreprise(
    1, "Énergies Lauréane", "10 à 249", "PME", "LinkedIn", (ENERGIE, INDUSTRIE), "Sacha Témoin"
)
CRISTAL = Entreprise(2, "Cristal Énergie", type="start-up", domaines=(ENERGIE,))
ARDELIS = Entreprise(3, "Coopérative Ardelis", a_completer=True, importee_le=JOUR)
ORMERAIE = Entreprise(4, "Groupe Ormeraie", archivee_le=JOUR)


class Rangement:
    """Une liste donnée par le test, à la place de la base."""

    def __init__(self, *entreprises: Entreprise) -> None:
        self.entreprises = list(entreprises)
        self.changements: list[Changements] = []

    def toutes(self) -> list[Entreprise]:
        return self.entreprises

    def domaines(self) -> list[Domaine]:
        return [INDUSTRIE, ENERGIE, Domaine(3, "Santé")]

    def changer_les_domaines(self, changements: Changements) -> None:
        self.changements.append(changements)


def page(*entreprises: Entreprise, criteres: Criteres | None = None) -> dict[str, Any]:
    return page_liste(lister(Rangement(*entreprises), criteres or Criteres()), JOUR)


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-24")
@pytest.mark.parametrize(
    ("recherche", "trouvee"),
    [
        ("", True),
        (" LAURE ", True),
        ("energies l", True),
        ("énergies lauréane sas", False),
        ("lauréane-énergies", False),
        ("!!", False),
    ],
)
def test_chercher_dans_le_nom(recherche: str, trouvee: bool) -> None:
    assert contient("Énergies Lauréane", recherche) is trouvee


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-24")
def test_une_forme_juridique_au_milieu_n_empeche_pas_de_trouver() -> None:
    assert contient("Cristal SAS Énergie", "cristal energie")
    assert contient("Cristal SAS Énergie", "cristal s.a.s.")


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-25")
@pytest.mark.exemple("entreprises-26")
@pytest.mark.parametrize(
    ("criteres", "noms"),
    [
        (Criteres(), ["Coopérative Ardelis", "Cristal Énergie", "Énergies Lauréane"]),
        (Criteres(types=("PME", "start-up")), ["Cristal Énergie", "Énergies Lauréane"]),
        (Criteres(types=("PME",), domaines=(5,)), ["Énergies Lauréane"]),
        (Criteres(types=("start-up",), domaines=(4,)), []),
        (Criteres(domaines=(4, 5)), ["Cristal Énergie", "Énergies Lauréane"]),
        (Criteres(tailles=("10 à 249",)), ["Énergies Lauréane"]),
        (Criteres(sources=("LinkedIn",)), ["Énergies Lauréane"]),
        (Criteres(a_completer=True), ["Coopérative Ardelis"]),
    ],
)
def test_filtrer(criteres: Criteres, noms: list[str]) -> None:
    vue = page(LAUREANE, CRISTAL, ARDELIS, ORMERAIE, criteres=criteres)
    assert vue["noms"] == noms
    assert filtre(criteres) is (len(noms) < 3)


@pytest.mark.exemple("socle-01")
def test_une_liste_vide_invite_a_commencer() -> None:
    vue = page()
    assert (vue["titre"], vue["suite"], vue["vide"]) == ("Entreprises.", "Ta liste est vide.", True)
    assert page(ORMERAIE)["archivees"]["titre"] == "1 archivée"


@pytest.mark.exemple("socle-12")
def test_le_titre_compte_les_entreprises() -> None:
    assert page(LAUREANE)["titre"] == "1 entreprise."
    vue = page(LAUREANE, CRISTAL)
    assert (vue["titre"], vue["suite"], vue["sous"]) == (
        "2 entreprises.",
        "",
        "Par ordre alphabétique",
    )
    assert (vue["noms"], vue["numeros"]) == (["Cristal Énergie", "Énergies Lauréane"], [2, 1])


@pytest.mark.exemple("entreprises-01")
@pytest.mark.exemple("entreprises-34")
def test_ce_que_montre_une_ligne() -> None:
    a_completer, complete = page(LAUREANE, ARDELIS)["details"]
    assert complete == {
        "type": "PME",
        "domaine": "Énergie et industrie",
        "contact": "Sacha Témoin",
        "a_completer": False,
    }
    assert a_completer["type"] == "À compléter"


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-28")
@pytest.mark.parametrize(
    ("recherche", "titre", "suite", "voir"),
    [
        ("e", "3 entreprises", "sur 3.", "Voir les 3"),
        ("laure", "1 entreprise", "sur 3.", "Voir l’entreprise"),
        ("zzz", "Aucun résultat.", "", "Fermer"),
    ],
)
def test_ce_que_dit_une_recherche(recherche: str, titre: str, suite: str, voir: str) -> None:
    vue = page(LAUREANE, CRISTAL, ARDELIS, ORMERAIE, criteres=Criteres(recherche))
    assert (vue["titre"], vue["suite"], vue["voir"]) == (titre, suite, voir)
    assert (vue["a_completer"], vue["archivees"]) == (None, None)


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-24")
def test_des_espaces_ne_cherchent_rien() -> None:
    vue = page(LAUREANE, CRISTAL, criteres=Criteres("  "))
    assert (vue["titre"], vue["suite"]) == ("2 entreprises.", "")


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-34")
def test_une_archivee_n_attend_plus_rien() -> None:
    vue = page(LAUREANE, replace(ORMERAIE, a_completer=True, importee_le=JOUR))
    assert (vue["suite"], vue["a_completer"]) == ("", None)


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-29")
def test_les_filtres_poses_se_retirent_un_par_un() -> None:
    vue = page(LAUREANE, criteres=Criteres(types=("PME",), domaines=(5, 99), a_completer=True))
    assert vue["actifs"] == [
        {"cle": "a_completer", "valeur": "", "texte": "À compléter"},
        {"cle": "types", "valeur": "PME", "texte": "PME"},
        {"cle": "domaines", "valeur": 5, "texte": "Énergie"},
    ]
    assert vue["criteres"]["domaines"] == (5,), "un domaine supprimé ne filtre plus"


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-38")
def test_les_trois_dernieres_importees() -> None:
    jours = [JOUR, date(2027, 1, 8), JOUR, JOUR]
    fiches = [
        Entreprise(numero, f"Société Exemple {numero}", a_completer=True, importee_le=jour)
        for numero, jour in enumerate(jours, 1)
    ]
    bloc = page(*fiches)["a_completer"]
    assert [fiche["numero"] for fiche in bloc["fiches"]] == [4, 3, 1]
    assert (bloc["nombre"], bloc["toutes"]) == ("4 fiches", "Voir les 4")
    assert page(*fiches[:3])["a_completer"]["toutes"] is None


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-23")
def test_apres_un_ajout_la_page_montre_la_nouvelle() -> None:
    fiches = [Entreprise(numero, f"Atelier {numero:02}") for numero in range(1, 13)]
    vue = page_liste(page_de(Rangement(*fiches), 12), JOUR)
    assert vue["pages"] == {
        "ici": "11 à 12 sur 12",
        "courante": 2,
        "derniere": 2,
        "numeros": [1, 2],
    }
    assert vue["noms"] == ["Atelier 11", "Atelier 12"]


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-23")
def test_la_bonne_page_apres_un_ajout() -> None:
    """La dixième est encore sur la première page, et les archivées ne comptent pas."""
    fiches = [Entreprise(numero, f"Atelier {numero:02}") for numero in range(1, 12)]
    archivees = [Entreprise(50 + n, f"Atelier 00 {n}", archivee_le=JOUR) for n in range(3)]
    vues = [
        page_liste(page_de(Rangement(*archivees, *fiches), numero), JOUR) for numero in (1, 10, 11)
    ]
    assert [vue["pages"]["courante"] for vue in vues] == [1, 1, 2]


@pytest.mark.exemple("entreprises-31")
@pytest.mark.exemple("entreprises-32")
@pytest.mark.exemple("entreprises-33")
@pytest.mark.parametrize(
    ("gardes", "nouveau", "rendu"),
    [
        ({4: "Industrie", 5: " énergie  verte", 3: ""}, "", Changements({5: "Énergie verte"}, [])),
        (
            {4: "Énergie", 5: "Industrie", 3: "Santé"},
            "",
            Changements({4: "Énergie", 5: "Industrie"}, []),
        ),
        ({4: "Industrie", 5: "Énergie"}, "sante", Changements({}, [3], "Sante")),
        (
            {4: "Industrie", 3: "Santé"},
            "",
            Refusee("« Énergie » sert à 3 fiches : il ne se supprime pas."),
        ),
        ({4: "sante", 5: "Énergie", 3: "Santé"}, "", Refusee("« Santé » est déjà dans la liste.")),
        (
            {4: "Industrie", 5: "Énergie", 3: "Santé"},
            "sante",
            Refusee("« Santé » est déjà dans la liste."),
        ),
        ({4: "-", 5: "Énergie", 3: "Santé"}, "", Refusee("Il manque le nom du domaine.")),
    ],
)
def test_modifier_les_domaines(
    gardes: dict[int, str], nouveau: str, rendu: Changements | Refusee
) -> None:
    rangement = Rangement()
    assert modifier_domaines(rangement, gardes, nouveau) == rendu
    assert rangement.changements == ([rendu] if isinstance(rendu, Changements) else [])


@pytest.mark.exemple("entreprises-33")
def test_un_domaine_qui_sert_a_une_seule_fiche_reste() -> None:
    class UneSeule(Rangement):
        def domaines(self) -> list[Domaine]:
            return [Domaine(1, "Mer", 1)]

    refus = Refusee("« Mer » sert à 1 fiche : il ne se supprime pas.")
    assert modifier_domaines(UneSeule(), {}, "") == refus
