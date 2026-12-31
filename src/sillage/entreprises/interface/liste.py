"""La page de la liste."""

from typing import Any

from sillage.commun.phrases import compter
from sillage.entreprises.cas_usage.liste import Entreprise, Liste, lister


def page(liste: Liste) -> dict[str, Any]:
    return page_liste(lister(liste))


def page_liste(entreprises: list[Entreprise]) -> dict[str, Any]:
    if not entreprises:
        titre, suite = "Entreprises.", "Ta liste est vide."
        sous = "C’est ici que tu ranges celles qui t’intéressent, avant même de candidater."
    else:
        titre, suite = f"{compter(len(entreprises), 'entreprise')}.", ""
        sous = "Par ordre alphabétique"
    return {
        "genre": "liste",
        "titre": titre,
        "suite": suite,
        "sous": sous,
        "noms": [entreprise.nom for entreprise in entreprises],
        "numeros": [entreprise.numero for entreprise in entreprises],
    }
