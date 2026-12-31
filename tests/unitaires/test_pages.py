"""Découper une longue liste en pages."""

import pytest

from sillage.commun.pages import Decoupe, decouper, numeros


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-23")
@pytest.mark.parametrize(
    ("combien", "page", "decoupe"),
    [
        (12, 1, Decoupe(1, 2, 0, 10)),
        (12, 2, Decoupe(2, 2, 10, 12)),
        (20, 2, Decoupe(2, 2, 10, 20)),
        (12, 9, Decoupe(2, 2, 10, 12)),
        (12, 0, Decoupe(1, 2, 0, 10)),
        (0, 1, Decoupe(1, 1, 0, 0)),
    ],
)
def test_dix_par_page(combien: int, page: int, decoupe: Decoupe) -> None:
    assert decouper(combien, page) == decoupe


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-54")
@pytest.mark.parametrize(
    ("courante", "derniere", "proposees"),
    [
        (1, 1, [1]),
        (3, 7, [1, 2, 3, 4, 5, 6, 7]),
        (4, 8, [1, 2, 3, 4, 5, None, 8]),
        (5, 8, [1, None, 4, 5, 6, 7, 8]),
        (5, 20, [1, None, 4, 5, 6, None, 20]),
        (17, 20, [1, None, 16, 17, 18, 19, 20]),
    ],
)
def test_les_pages_proposees(courante: int, derniere: int, proposees: list[int | None]) -> None:
    assert numeros(courante, derniere) == proposees
