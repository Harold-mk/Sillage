"""Modifier la liste des domaines proposés dans les filtres et les fiches."""

from dataclasses import dataclass
from typing import Protocol

from sillage.commun.phrases import compter
from sillage.entreprises.cas_usage.fiche import Refusee, ecrire
from sillage.entreprises.regles.domaines import deja_pris, nettoyer_domaine, refus_du_domaine
from sillage.entreprises.regles.liste import Domaine


@dataclass(frozen=True)
class Changements:
    renommes: dict[int, str]
    supprimes: list[int]
    nouveau: str = ""


class Domaines(Protocol):
    def domaines(self) -> list[Domaine]: ...

    def changer_les_domaines(self, changements: Changements) -> None: ...


def modifier_domaines(
    rangement: Domaines, gardes: dict[int, str], nouveau: str
) -> Changements | Refusee:
    """« gardes » donne le nom voulu de chaque domaine : un domaine absent est à supprimer."""
    avant = rangement.domaines()
    supprimes = [domaine for domaine in avant if domaine.numero not in gardes]
    utilise = next((domaine for domaine in supprimes if domaine.fiches), None)
    if utilise:
        fiches = compter(utilise.fiches, "fiche")
        return Refusee(f"« {utilise.nom} » sert à {fiches} : il ne se supprime pas.")
    renommes = {
        domaine.numero: nom
        for domaine in avant
        # Un nom effacé garde l'ancien.
        if (nom := nettoyer_domaine(gardes.get(domaine.numero, ""))) and nom != domaine.nom
    }
    restent = {d.numero: d.nom for d in avant if d not in supprimes} | renommes
    changements = Changements(
        renommes, [domaine.numero for domaine in supprimes], nettoyer_domaine(nouveau)
    )
    refus = _refus(changements, restent)
    if refus:
        return refus

    def garder() -> Changements:
        rangement.changer_les_domaines(changements)
        return changements

    return ecrire(garder)


def _refus(changements: Changements, restent: dict[int, str]) -> Refusee | None:
    """La première chose qui ne va pas : rien n'est alors changé."""
    demandes = [(numero, nom) for numero, nom in changements.renommes.items()]
    if changements.nouveau:
        demandes.append((0, changements.nouveau))
    for numero, nom in demandes:
        faute = refus_du_domaine(nom)
        if faute:
            return Refusee(faute.message)
        pris = deja_pris(nom, [autre for cle, autre in restent.items() if cle != numero])
        if pris:
            return Refusee(f"« {pris} » est déjà dans la liste.")
    return None
