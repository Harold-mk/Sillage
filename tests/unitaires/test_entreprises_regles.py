"""La règle du nom déjà connu, et ce qu'un nom doit respecter."""

import pytest

from sillage.entreprises import regles


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("socle-07")
def test_les_espaces_en_trop_partent() -> None:
    assert regles.nettoyer_nom("   Société   Exemple  ") == "Société Exemple"


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("socle-06")
def test_un_nom_vide_est_refuse() -> None:
    assert regles.refus_du_nom("") == "Il manque le nom."


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("socle-11")
def test_un_nom_a_200_caracteres_au_plus() -> None:
    assert regles.refus_du_nom("a" * 200) is None
    assert regles.refus_du_nom("a" * 201) == "Ce nom est trop long : 200 caractères au plus."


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
    assert regles.nom_de_recherche(saisie) == regles.nom_de_recherche("Société Exemple")


@pytest.mark.exigence("SPO-02")
@pytest.mark.exemple("socle-09")
@pytest.mark.parametrize("saisie", ["Société Exemplaire", "Société Exemple Conseil", "Sasha"])
def test_deux_noms_differents(saisie: str) -> None:
    assert regles.nom_de_recherche(saisie) != regles.nom_de_recherche("Société Exemple")


@pytest.mark.exigence("SPO-02")
def test_un_nom_fait_d_une_forme_juridique_reste_lui_meme() -> None:
    assert regles.nom_de_recherche("SAS") == "sas"


@pytest.mark.exigence("LIS-02")
@pytest.mark.exemple("socle-13")
def test_l_ordre_ignore_les_accents_et_les_majuscules() -> None:
    noms = ["Société Exemple", "Énergies Lauréane", "ateliers Morvane"]
    assert sorted(noms, key=regles.ordre_alphabetique) == list(reversed(noms))
