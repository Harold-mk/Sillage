"""Chercher et filtrer ses entreprises."""

from dataclasses import dataclass
from datetime import date

from sillage.commun.noms import mots, nom_de_recherche


@dataclass(frozen=True)
class Domaine:
    numero: int
    nom: str
    fiches: int = 0  # archivées comprises


@dataclass(frozen=True)
class Entreprise:
    """Ce que la liste montre d'une fiche."""

    numero: int
    nom: str
    taille: str = ""
    type: str = ""
    source: str = ""
    domaines: tuple[Domaine, ...] = ()
    contact: str = ""
    a_completer: bool = False
    importee_le: date | None = None
    archivee_le: date | None = None


@dataclass(frozen=True)
class Criteres:
    """Un groupe vide ne filtre rien. Un domaine est désigné par son numéro."""

    recherche: str = ""
    tailles: tuple[str, ...] = ()
    types: tuple[str, ...] = ()
    domaines: tuple[int, ...] = ()
    sources: tuple[str, ...] = ()
    a_completer: bool = False


def filtre(criteres: Criteres) -> bool:
    """ENT-03 : vrai si la recherche ou un filtre peut cacher une partie de la liste."""
    return criteres != Criteres(recherche=criteres.recherche) or bool(criteres.recherche.strip())


def correspond(entreprise: Entreprise, criteres: Criteres) -> bool:
    """ENT-03 : dans un groupe, un choix suffit. D'un groupe à l'autre, tous comptent."""
    domaines = {domaine.numero for domaine in entreprise.domaines}
    return (
        contient(entreprise.nom, criteres.recherche)
        and (not criteres.tailles or entreprise.taille in criteres.tailles)
        and (not criteres.types or entreprise.type in criteres.types)
        and (not criteres.domaines or not domaines.isdisjoint(criteres.domaines))
        and (not criteres.sources or entreprise.source in criteres.sources)
        and (not criteres.a_completer or entreprise.a_completer)
    )


def contient(nom: str, recherche: str) -> bool:
    """ENT-03 : on cherche dans le nom, sans tenir compte des accents ni de la ponctuation."""
    cherche = " ".join(mots(recherche)) or recherche.strip()
    return cherche in " ".join(mots(nom)) or cherche in nom_de_recherche(nom)
