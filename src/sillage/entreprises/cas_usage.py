"""Ce que l'utilisateur peut faire avec sa liste d'entreprises."""

from dataclasses import dataclass
from typing import Protocol

from sillage.commun.noms import nom_de_recherche, sans_accent
from sillage.entreprises.regles.fiche import Fiche, nettoyer, refus_de_la_fiche

PC_REFUSE = "Pas enregistré : ton PC refuse l’écriture. Vérifie l’espace libre, puis réessaie."


class EcritureRefuseeError(Exception):
    """Le PC a refusé d'écrire : rien n'est enregistré."""


@dataclass(frozen=True)
class Entreprise:
    numero: int
    nom: str


class Entreprises(Protocol):
    """Là où la liste est rangée."""

    def toutes(self) -> list[Entreprise]: ...

    def nom_connu(self, recherche: str) -> str | None: ...

    def ajouter(self, nom: str, recherche: str) -> None: ...


@dataclass(frozen=True)
class Enregistree:
    nom: str


@dataclass(frozen=True)
class Connue:
    nom: str


@dataclass(frozen=True)
class Refusee:
    message: str


def lister(entreprises: Entreprises) -> list[Entreprise]:
    return sorted(entreprises.toutes(), key=lambda e: sans_accent(e.nom))


def deja_connue(entreprises: Entreprises, saisie: str) -> str | None:
    """Le nom déjà dans la liste, si la saisie désigne la même entreprise."""
    return entreprises.nom_connu(nom_de_recherche(saisie))


def enregistrer(
    entreprises: Entreprises, saisie: str, autre: bool
) -> Enregistree | Connue | Refusee:
    """« autre » : l'utilisateur a vu l'alerte, et confirme que c'est une autre entreprise."""
    fiche = nettoyer(Fiche(saisie))
    refus = refus_de_la_fiche(fiche)
    if refus:
        return Refusee(refus.message)
    nom = fiche.nom
    connue = None if autre else deja_connue(entreprises, nom)
    if connue:
        return Connue(connue)
    try:
        entreprises.ajouter(nom, nom_de_recherche(nom))
    except EcritureRefuseeError:
        return Refusee(PC_REFUSE)
    return Enregistree(nom)
