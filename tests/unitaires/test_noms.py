"""Quand deux noms écrits autrement désignent la même chose."""

import pytest

from sillage.commun import noms


@pytest.mark.exigence("SPO-02")
@pytest.mark.exemple("socle-08")
@pytest.mark.parametrize(
    "saisie",
    [
        "societe exemple SAS",
        "SOCIÉTÉ EXEMPLE",
        "Sasu Société Exemple",
        " Société  Exemple SARL",
        "Société Exemple SA",
        " Société   Exemple ",  # pendant la frappe, sans forme juridique à retirer
    ],
)
def test_le_meme_nom_ecrit_autrement(saisie: str) -> None:
    assert noms.nom_de_recherche(saisie) == noms.nom_de_recherche("Société Exemple")


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-04")
@pytest.mark.parametrize(
    "saisie",
    [
        "coeur exemple S.A.S.",
        "Cœur Exemple, S.A.R.L",
        "CŒUR-EXEMPLE EURL",
        "Cœur – Exemple (SNC)",
        "SCOP Coeur Exemple",
    ],
)
def test_la_ponctuation_et_les_formes_juridiques_ne_comptent_pas(saisie: str) -> None:
    assert noms.nom_de_recherche(saisie) == noms.nom_de_recherche("Cœur-Exemple")


@pytest.mark.exemple("entreprises-04")
def test_une_apostrophe_en_vaut_une_autre() -> None:
    assert noms.nom_de_recherche("L’Exemple") == noms.nom_de_recherche("l'exemple")


@pytest.mark.exigence("SPO-02")
@pytest.mark.exemple("socle-09")
@pytest.mark.parametrize(
    "saisie", ["Société Exemplaire", "Société Exemple Conseil", "Sasha", "Société Exemple & Fils"]
)
def test_deux_noms_differents(saisie: str) -> None:
    assert noms.nom_de_recherche(saisie) != noms.nom_de_recherche("Société Exemple")


@pytest.mark.exigence("SPO-02")
@pytest.mark.parametrize(("nom", "recherche"), [("SAS", "sas"), ("S.A.", "sa"), (" !? ", "!?")])
def test_un_nom_ne_devient_jamais_vide(nom: str, recherche: str) -> None:
    assert noms.nom_de_recherche(nom) == recherche


@pytest.mark.exigence("LIS-02")
@pytest.mark.exemple("socle-13")
def test_l_ordre_ignore_les_accents_et_les_majuscules() -> None:
    liste = ["Société Exemple", "Énergies Lauréane", "Cœur Exemple", "ateliers Morvane"]
    assert sorted(liste, key=noms.sans_accent) == list(reversed(liste))
