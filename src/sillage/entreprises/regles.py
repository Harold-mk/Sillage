"""Ce qu'est un nom d'entreprise, et quand deux noms désignent la même."""

import unicodedata

CARACTERES_AU_PLUS = 200
FORMES_JURIDIQUES = {"sa", "sas", "sasu", "sarl"}


def nettoyer_nom(saisie: str) -> str:
    """ENT-01 : un nom se garde sans espace au début, à la fin, ni en double."""
    return " ".join(saisie.split())


def refus_du_nom(nom: str) -> str | None:
    """ENT-01 : une entreprise a un nom, de 200 caractères au plus. Rend ce qui ne va pas."""
    if not nom:
        return "Il manque le nom."
    if len(nom) > CARACTERES_AU_PLUS:
        return f"Ce nom est trop long : {CARACTERES_AU_PLUS} caractères au plus."
    return None


def nom_de_recherche(nom: str) -> str:
    """SPO-02 : deux noms sont identiques sans accent, majuscule, espace ni forme juridique."""
    mots = ordre_alphabetique(nom).split()
    sans_forme = [mot for mot in mots if mot not in FORMES_JURIDIQUES]
    return " ".join(sans_forme or mots)  # une entreprise nommée « SAS » garde son nom


def ordre_alphabetique(nom: str) -> str:
    """LIS-02 : les accents et les majuscules ne changent pas la place d'un nom."""
    lettres = unicodedata.normalize("NFKD", nom.casefold())
    return "".join(lettre for lettre in lettres if not unicodedata.combining(lettre))
