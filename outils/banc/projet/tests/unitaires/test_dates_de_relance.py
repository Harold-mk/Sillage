"""Les exemples des dates de relance, dans le même ordre."""

from datetime import date

import pytest

from sillage.suivi.regles import (
    date_premiere_relance,
    date_seconde_relance,
    peut_encore_relancer,
)


@pytest.mark.exigence("SPO-05")
@pytest.mark.exemple("suivi-01")
def test_premiere_relance_dix_jours_ouvres_apres_l_envoi() -> None:
    assert date_premiere_relance(date(2027, 1, 5)) == date(2027, 1, 19)


@pytest.mark.exigence("REL-08")
@pytest.mark.exemple("suivi-02")
@pytest.mark.parametrize(
    ("premiere_faite_le", "attendue"),
    [
        (date(2027, 1, 16), date(2027, 1, 25)),  # samedi, donc lundi
        (date(2027, 3, 22), date(2027, 3, 30)),  # lundi de Pâques, donc mardi
    ],
)
def test_seconde_relance_un_jour_ouvre(premiere_faite_le: date, attendue: date) -> None:
    assert date_seconde_relance(premiere_faite_le) == attendue


@pytest.mark.exigence("REL-05")
@pytest.mark.exemple("suivi-03")
def test_jamais_de_troisieme_relance() -> None:
    assert peut_encore_relancer(1)
    assert not peut_encore_relancer(2)
