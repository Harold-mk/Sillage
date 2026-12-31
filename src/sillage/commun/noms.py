"""Comparer des noms écrits à la main : deux façons d'écrire, une seule entreprise."""

import re
import unicodedata

FORMES_JURIDIQUES = {"sa", "sas", "sasu", "sarl", "eurl", "snc", "scop"}
LIGATURES = str.maketrans({"œ": "oe", "æ": "ae"})
SIGLE = re.compile(r"\b(?:\w\.){2,}")  # « S.A.S. » est un seul mot
PONCTUATION = re.compile(r"[\s.,;:!?'’\"«»()\-‐‑–—]+")


def sans_accent(texte: str) -> str:
    """LIS-02 : les accents et les majuscules ne changent ni la place ni le sens d'un nom."""
    lettres = unicodedata.normalize("NFKD", texte.casefold().translate(LIGATURES))
    return "".join(lettre for lettre in lettres if not unicodedata.combining(lettre))


def mots(texte: str) -> list[str]:
    """Les mots d'un texte, sans accent, majuscule ni ponctuation."""
    simple = SIGLE.sub(lambda sigle: sigle[0].replace(".", ""), sans_accent(texte))
    return [mot for mot in PONCTUATION.split(simple) if mot]


def nom_de_recherche(nom: str) -> str:
    """SPO-02 : le même pour deux noms qui ne diffèrent que par leur écriture ou leur forme."""
    tous = mots(nom) or [nom.strip()]  # un nom fait de ponctuation reste lui-même
    sans_forme = [mot for mot in tous if mot not in FORMES_JURIDIQUES]
    return " ".join(sans_forme or tous)  # une entreprise nommée « SAS » garde son nom
