"""Les domaines d'activité : une seule liste, où deux noms ne se ressemblent jamais."""

from collections.abc import Iterable

from sillage.commun.noms import mots
from sillage.commun.phrases import majuscule
from sillage.entreprises.regles.fiche import Refus, limite, trop_long


def nettoyer_domaine(saisie: str) -> str:
    """ENT-01 : un domaine s'écrit sans espace en trop, et avec une majuscule au début."""
    return majuscule(" ".join(saisie.split()))


def deja_pris(nom: str, connus: Iterable[str]) -> str | None:
    """ENT-01 : deux domaines qui ne diffèrent que par l'écriture n'en font qu'un."""
    return next((connu for connu in connus if mots(connu) == mots(nom)), None)


def nommer(saisie: str, connus: Iterable[str]) -> str:
    """ENT-01 : un domaine déjà connu garde le nom qu'il a dans la liste."""
    nom = nettoyer_domaine(saisie)
    return deja_pris(nom, connus) or nom


def refus_du_domaine(nom: str) -> Refus | None:
    """ENT-01 : un domaine a un nom, de 200 caractères au plus."""
    if not mots(nom):
        return Refus("Il manque le nom du domaine.")
    if trop_long("domaine", nom):
        return Refus(f"Ce nom est trop long : {limite('domaine')} caractères au plus.")
    return None
