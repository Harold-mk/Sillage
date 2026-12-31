"""Les domaines d'activité : une seule liste, où deux noms ne se ressemblent jamais."""

from collections.abc import Iterable

from sillage.commun.noms import mots
from sillage.commun.phrases import majuscule
from sillage.entreprises.regles.fiche import Refus, limite, trop_long


def meme_domaine(un: str, autre: str) -> bool:
    return mots(un) == mots(autre)


def nommer(saisie: str, connus: Iterable[str]) -> str:
    """Le domaine déjà connu sous ce nom, ou un nouveau, avec une majuscule au début."""
    nom = " ".join(saisie.split())
    return next((connu for connu in connus if meme_domaine(connu, nom)), majuscule(nom))


def refus_du_domaine(nom: str) -> Refus | None:
    if not mots(nom):
        return Refus("Il manque le nom du domaine.")
    if trop_long("domaine", nom):
        return Refus(f"Ce nom est trop long : {limite('domaine')} caractères au plus.")
    return None
