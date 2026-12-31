"""Lister ses entreprises (ENT-03)."""

from dataclasses import dataclass
from typing import Protocol

from sillage.commun.noms import sans_accent


@dataclass(frozen=True)
class Entreprise:
    numero: int
    nom: str


class Liste(Protocol):
    """Là où la liste est rangée."""

    def toutes(self) -> list[Entreprise]: ...


def lister(liste: Liste) -> list[Entreprise]:
    return sorted(liste.toutes(), key=lambda entreprise: sans_accent(entreprise.nom))
