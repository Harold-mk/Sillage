"""Écrire un nombre, un pluriel, une liste ou une date dans une phrase française."""

from collections.abc import Sequence
from datetime import date

MOIS = [
    ("janvier", "janv."),
    ("février", "févr."),
    ("mars", "mars"),
    ("avril", "avr."),
    ("mai", "mai"),
    ("juin", "juin"),
    ("juillet", "juil."),
    ("août", "août"),
    ("septembre", "sept."),
    ("octobre", "oct."),
    ("novembre", "nov."),
    ("décembre", "déc."),
]
KILO = 1024
MEGA = KILO * KILO
EN_LETTRES = ("zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf")


def en_lettres(valeur: int) -> str:
    """« deux contacts », puis des chiffres à partir de 10."""
    return EN_LETTRES[valeur] if valeur < len(EN_LETTRES) else nombre(valeur)


def nombre(valeur: int) -> str:
    """« 1 500 », avec une espace qui ne se coupe pas en fin de ligne."""
    return f"{valeur:,}".replace(",", "\u202f")


def poids(octets: int) -> str:
    """« 214 Ko » ou « 1,5 Mo », comptés comme Windows les compte."""
    if octets < MEGA:
        return f"{-(-octets // KILO)} Ko"  # l'explorateur arrondit au-dessus
    return f"{octets / MEGA:.1f} Mo".replace(".", ",")


def compter(valeur: int, nom: str) -> str:
    """« 1 entreprise », « 2 entreprises »."""
    return f"{nombre(valeur)} {nom}{'s' if valeur > 1 else ''}"


def enumerer(elements: Sequence[str]) -> str:
    """« la taille, le type et le domaine »."""
    if len(elements) < 2:
        return "".join(elements)
    return f"{', '.join(elements[:-1])} et {elements[-1]}"


def minuscule(texte: str) -> str:
    """Pour un mot au milieu d'une phrase. « PME » ou « SaaS » ne changent pas."""
    premier = texte.split(" ")[0]
    if any(lettre.isupper() for lettre in premier[1:]):
        return texte
    return texte[:1].lower() + texte[1:]


def majuscule(texte: str) -> str:
    """Pour un mot au début d'une phrase. Le reste ne change pas."""
    return texte[:1].upper() + texte[1:]


def abreger(texte: str, au_plus: int) -> str:
    """Le début d'un texte trop long pour une phrase."""
    return texte if len(texte) <= au_plus else f"{texte[:au_plus].rstrip()}…"


def jour_long(jour: date, aujourd_hui: date) -> str:
    """« 12 janvier », et l'année si ce n'est pas celle d'aujourd'hui."""
    return _jour(jour, MOIS[jour.month - 1][0], aujourd_hui)


def jour_court(jour: date, aujourd_hui: date) -> str:
    """« 12 janv. », et l'année si ce n'est pas celle d'aujourd'hui."""
    return _jour(jour, MOIS[jour.month - 1][1], aujourd_hui)


def _jour(jour: date, mois: str, aujourd_hui: date) -> str:
    """« 1er janvier » : le premier du mois ne s'écrit pas comme les autres."""
    annee = f" {jour.year}" if jour.year != aujourd_hui.year else ""
    return f"{'1er' if jour.day == 1 else jour.day} {mois}{annee}"
