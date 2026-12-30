"""Les jours ouvrés en France : ni week-end, ni jour férié."""

from datetime import date, timedelta


def paques(annee: int) -> date:
    """Le dimanche de Pâques, par la méthode de Butcher et Meeus."""
    a, b, c = annee % 19, annee // 100, annee % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * e + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    mois, jour = divmod(h + m - 7 * n + 114, 31)
    return date(annee, mois, jour + 1)


def jours_feries(annee: int) -> frozenset[date]:
    """Les onze jours fériés de la France métropolitaine."""
    fixes = [(1, 1), (5, 1), (5, 8), (7, 14), (8, 15), (11, 1), (11, 11), (12, 25)]
    dimanche = paques(annee)
    mobiles = [dimanche + timedelta(days=ecart) for ecart in (1, 39, 50)]
    return frozenset([date(annee, mois, jour) for mois, jour in fixes] + mobiles)


def est_ouvre(jour: date) -> bool:
    """Vrai du lundi au vendredi, sauf un jour férié."""
    return jour.weekday() < 5 and jour not in jours_feries(jour.year)


def ouvre_a_partir_de(jour: date) -> date:
    """Le jour lui-même s'il est ouvré, sinon le premier jour ouvré qui suit."""
    while not est_ouvre(jour):
        jour += timedelta(days=1)
    return jour


def ajouter_jours_ouvres(depart: date, nombre: int) -> date:
    """La date située « nombre » jours ouvrés après le départ, départ non compté."""
    jour = depart
    for _ in range(nombre):
        jour = ouvre_a_partir_de(jour + timedelta(days=1))
    return jour
