"""Ce que l'écran des entreprises demande, et les phrases toutes prêtes qu'il affiche."""

from typing import Any

from sillage.entreprises import cas_usage
from sillage.entreprises.cas_usage import Connue, Enregistree, Entreprise, Entreprises, Refusee
from sillage.socle.pont import Action


def actions(entreprises: Entreprises) -> dict[str, Action]:
    def verifier_nom(nom: str) -> dict[str, Any]:
        return {"connue": cas_usage.deja_connue(entreprises, nom)}

    def enregistrer(nom: str, autre: bool) -> dict[str, Any]:
        match cas_usage.enregistrer(entreprises, nom, autre):
            case Refusee(message):
                return {"etat": "refusee", "message": message}
            case Connue(connue):
                return {"etat": "connue", "connue": connue}
            case Enregistree(nouvelle):
                note = f"{nouvelle} rejoint ta liste."
                return {"etat": "enregistree", "page": page(entreprises), "note": note}

    return {
        "verifier_nom": Action(verifier_nom, {"nom": str}),
        "enregistrer": Action(enregistrer, {"nom": str, "autre": bool}),
    }


def page(entreprises: Entreprises) -> dict[str, Any]:
    return page_liste(cas_usage.lister(entreprises))


def page_liste(liste: list[Entreprise]) -> dict[str, Any]:
    if not liste:
        titre, suite = "Entreprises.", "Ta liste est vide."
        sous = "C’est ici que tu ranges celles qui t’intéressent, avant même de candidater."
    else:
        titre, suite = f"{len(liste)} entreprise{'s' if len(liste) > 1 else ''}.", ""
        sous = "Par ordre alphabétique"
    return {
        "genre": "liste",
        "titre": titre,
        "suite": suite,
        "sous": sous,
        "noms": [entreprise.nom for entreprise in liste],
        "numeros": [entreprise.numero for entreprise in liste],
    }
