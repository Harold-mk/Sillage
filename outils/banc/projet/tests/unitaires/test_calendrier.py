"""Le calendrier français."""

from datetime import date

import pytest

from sillage.commun.calendrier import est_ouvre, jours_feries, paques


@pytest.mark.parametrize(
    ("annee", "dimanche"),
    [(2024, date(2024, 3, 31)), (2026, date(2026, 4, 5)), (2027, date(2027, 3, 28))],
)
def test_date_de_paques(annee: int, dimanche: date) -> None:
    assert paques(annee) == dimanche


def test_onze_jours_feries() -> None:
    assert len(jours_feries(2027)) == 11
    assert date(2027, 5, 6) in jours_feries(2027)  # Ascension


@pytest.mark.parametrize(
    ("jour", "ouvre"),
    [(date(2027, 1, 1), False), (date(2027, 1, 2), False), (date(2027, 1, 4), True)],
)
def test_jour_ouvre(jour: date, ouvre: bool) -> None:
    assert est_ouvre(jour) is ouvre
