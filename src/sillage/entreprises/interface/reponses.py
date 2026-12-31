"""Ce que Python répond à un enregistrement, réussi ou non."""

from typing import Any

from sillage.entreprises.cas_usage.fiche import Connue, Refusee

Reponse = dict[str, Any]


def refus(refusee: Refusee) -> Reponse:
    """Le champ à corriger, sauf pour le nom : son message suffit."""
    champ = {"champ": refusee.champ} if refusee.champ else {}
    return {"etat": "refusee", "message": refusee.message, **champ}


def alerte(connue: Connue | None) -> Reponse:
    if connue is None:
        return {"connue": None}
    return {"connue": connue.nom, **({"archivee": True} if connue.archivee else {})}


def enregistree(page: Reponse, note: str = "") -> Reponse:
    return {"etat": "enregistree", "page": page, "note": note}
