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
