"""Ce que l'écran des entreprises demande, et les phrases toutes prêtes qu'il affiche."""

from typing import Any

from sillage.entreprises import cas_usage
from sillage.entreprises.cas_usage import Connue, Enregistree, Entreprises, Refusee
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


def page_liste(noms: list[str]) -> dict[str, Any]:
    if not noms:
        titre, suite = "Entreprises.", "Ta liste est vide."
        sous = "C’est ici que tu ranges celles qui t’intéressent, avant même de candidater."
    else:
        titre, suite = f"{len(noms)} entreprise{'s' if len(noms) > 1 else ''}.", ""
        sous = "Par ordre alphabétique"
    return {"genre": "liste", "titre": titre, "suite": suite, "sous": sous, "noms": noms}
