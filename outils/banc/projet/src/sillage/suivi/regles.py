"""Quand relancer ? Exigences SPO-05, REL-05 et REL-08."""

from datetime import date, timedelta

from sillage.commun.calendrier import ajouter_jours_ouvres, ouvre_a_partir_de

RELANCES_AU_PLUS = 2


def date_premiere_relance(envoyee_le: date, delai_ouvre: int = 10) -> date:
    """SPO-05 : dix jours ouvrés après l'envoi, sauf autre délai choisi pour la campagne."""
    return ajouter_jours_ouvres(envoyee_le, delai_ouvre)


def date_seconde_relance(premiere_faite_le: date) -> date:
    """REL-05 et REL-08 : sept jours plus tard, déplacée si ce jour n'est pas ouvré."""
    return ouvre_a_partir_de(premiere_faite_le + timedelta(days=7))


def peut_encore_relancer(relances_faites: int) -> bool:
    """REL-05 : jamais de troisième relance."""
    return relances_faites < RELANCES_AU_PLUS
