"""Les domaines d'activité : une seule liste, où deux noms ne se ressemblent jamais."""

from collections.abc import Iterable

from sillage.commun.noms import mots
from sillage.commun.phrases import majuscule
from sillage.entreprises.regles.fiche import Refus, limite, trop_long


def nettoyer_domaine(saisie: str) -> str:
    """Sans espace en trop, et avec une majuscule au début."""
    return majuscule(" ".join(saisie.split()))


def deja_pris(nom: str, connus: Iterable[str]) -> str | None:
    """Le domaine déjà connu sous ce nom, aux accents, aux majuscules et à la ponctuation près."""
    return next((connu for connu in connus if mots(connu) == mots(nom)), None)


def nommer(saisie: str, connus: Iterable[str]) -> str:
    """Le domaine déjà connu sous ce nom, ou un nouveau."""
    nom = nettoyer_domaine(saisie)
    return deja_pris(nom, connus) or nom


def refus_du_domaine(nom: str) -> Refus | None:
    if not mots(nom):
        return Refus("Il manque le nom du domaine.")
    if trop_long("domaine", nom):
        return Refus(f"Ce nom est trop long : {limite('domaine')} caractères au plus.")
    return None
