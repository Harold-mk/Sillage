"""Découper une longue liste en pages."""

from dataclasses import dataclass

PAR_PAGE = 10
TOUTES_VISIBLES = 7  # au-delà, seules la première, la dernière et les voisines se montrent


@dataclass(frozen=True)
class Decoupe:
    """La page montrée : les éléments de « debut » à « fin », ce dernier exclu."""

    courante: int
    derniere: int
    debut: int
    fin: int


def decouper(combien: int, page: int) -> Decoupe:
    """Une page qui n'existe plus devient la dernière."""
    derniere = max(1, (combien + PAR_PAGE - 1) // PAR_PAGE)
    courante = min(max(1, page), derniere)
    debut = (courante - 1) * PAR_PAGE
    return Decoupe(courante, derniere, debut, min(debut + PAR_PAGE, combien))


def numeros(courante: int, derniere: int) -> list[int | None]:
    """Les pages à proposer. « None » est un trou : « 1 … 4 5 6 … 20 »."""
    if derniere <= TOUTES_VISIBLES:
        return list(range(1, derniere + 1))
    if courante <= 4:
        return [1, 2, 3, 4, 5, None, derniere]
    if courante >= derniere - 3:
        return [1, None, *range(derniere - 4, derniere + 1)]
    return [1, None, courante - 1, courante, courante + 1, None, derniere]
