"""La page de la liste."""

from typing import Any

from sillage.commun.phrases import compter
from sillage.entreprises.cas_usage import fiche as gestes
from sillage.entreprises.cas_usage.fiche import Connue, Enregistree, Fiches, Refusee
from sillage.entreprises.cas_usage.liste import Entreprise, Liste, lister
from sillage.entreprises.regles.fiche import Contact, Fiche
from sillage.socle.pont import Action


def actions(fiches: Fiches, liste: Liste) -> dict[str, Action]:
    def verifier_nom(nom: str) -> dict[str, Any]:
        connue = gestes.deja_connue(fiches, nom)
        return {"connue": connue.nom if connue else None}

    def enregistrer(nom: str, autre: bool) -> dict[str, Any]:
        match gestes.enregistrer(fiches, Fiche(nom), Contact(), autre):
            case Refusee(message):
                return {"etat": "refusee", "message": message}
            case Connue(nom=connue):
                return {"etat": "connue", "connue": connue}
            case Enregistree(numero):
                note = f"{fiches.lire(numero).fiche.nom} rejoint ta liste."
                return {"etat": "enregistree", "page": page(liste), "note": note}

    return {
        "verifier_nom": Action(verifier_nom, {"nom": str}),
        "enregistrer": Action(enregistrer, {"nom": str, "autre": bool}),
    }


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
