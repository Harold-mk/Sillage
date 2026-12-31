"""Ajouter, consulter, modifier, archiver et supprimer une fiche et ses contacts (ENT-01)."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date
from typing import Protocol

from sillage.commun.noms import nom_de_recherche
from sillage.entreprises.regles import domaines, fiche
from sillage.entreprises.regles.fiche import Contact, Fiche

PC_REFUSE = "Pas enregistré : ton PC refuse l’écriture. Vérifie l’espace libre, puis réessaie."


class EcritureRefuseeError(Exception):
    """Le PC a refusé d'écrire : rien n'est enregistré."""


@dataclass(frozen=True)
class ContactLu:
    numero: int
    contact: Contact


@dataclass(frozen=True)
class FicheLue:
    """Une fiche telle qu'elle est enregistrée."""

    numero: int
    fiche: Fiche
    contacts: tuple[ContactLu, ...] = ()
    a_completer: bool = False
    importee_le: date | None = None
    archivee_le: date | None = None


@dataclass(frozen=True)
class Connue:
    """Une entreprise déjà enregistrée sous ce nom."""

    numero: int
    nom: str
    archivee: bool = False


@dataclass(frozen=True)
class Enregistree:
    numero: int
    rappel_parti: bool = False


@dataclass(frozen=True)
class Refusee:
    message: str
    champ: str = ""


class Fiches(Protocol):
    """Là où les fiches sont rangées. Chaque écriture se fait en entier, ou pas du tout."""

    def lire(self, numero: int) -> FicheLue: ...

    def connues(self, recherche: str) -> list[Connue]: ...

    def domaines(self) -> list[str]: ...

    def ajouter(self, nouvelle: Fiche, contact: Contact | None) -> int: ...

    def modifier(self, lue: FicheLue, contact: Contact | None) -> None: ...

    def noter(self, numero: int, notes: str) -> None: ...

    def supprimer(self, numero: int) -> None: ...

    def ajouter_contact(self, entreprise: int, contact: Contact) -> int: ...

    def modifier_contact(self, numero: int, contact: Contact) -> int: ...

    def supprimer_contact(self, numero: int) -> int: ...


def deja_connue(fiches: Fiches, saisie: str) -> Connue | None:
    """SPO-02 : l'entreprise que cette saisie désigne déjà, la liste d'abord, puis les archives."""
    trouvees = fiches.connues(nom_de_recherche(saisie))
    return min(trouvees, key=lambda connue: connue.archivee, default=None)


def connue_en_renommant(fiches: Fiches, numero: int, saisie: str) -> Connue | None:
    """Une fiche qui garde son nom, ou le corrige à peine, reste la même : aucune alerte."""
    if nom_de_recherche(saisie) == nom_de_recherche(fiches.lire(numero).fiche.nom):
        return None
    return deja_connue(fiches, saisie)


def enregistrer(
    fiches: Fiches, saisie: Fiche, contact: Contact, autre: bool
) -> Enregistree | Connue | Refusee:
    """« autre » : l'utilisateur a vu l'alerte, et confirme que c'est une autre entreprise."""
    propre, personne, refus = _preparer(fiches, saisie, contact)
    if refus:
        return refus
    connue = None if autre else deja_connue(fiches, propre.nom)
    if connue:
        return connue
    return ecrire(lambda: Enregistree(fiches.ajouter(propre, personne)))


def modifier(
    fiches: Fiches, numero: int, saisie: Fiche, contact: Contact, autre: bool
) -> Enregistree | Connue | Refusee:
    """ENT-10 : le rappel « à compléter » part dès que rien ne manque, et ne revient jamais."""
    propre, personne, refus = _preparer(fiches, saisie, contact)
    if refus:
        return refus
    connue = None if autre else connue_en_renommant(fiches, numero, propre.nom)
    if connue:
        return connue
    avant = fiches.lire(numero)
    rappel = avant.a_completer and bool(fiche.manque(propre))
    apres = replace(avant, fiche=replace(propre, notes=avant.fiche.notes), a_completer=rappel)

    def garder() -> Enregistree:
        fiches.modifier(apres, personne)
        return Enregistree(numero, rappel_parti=avant.a_completer and not rappel)

    return ecrire(garder)


def changer(
    fiches: Fiches, numero: int, changement: Callable[[FicheLue], FicheLue]
) -> Enregistree | Refusee:
    """Change une seule chose dans une fiche : l'archiver, la remettre, ou masquer son rappel."""

    def garder() -> Enregistree:
        fiches.modifier(changement(fiches.lire(numero)), None)
        return Enregistree(numero)

    return ecrire(garder)


def noter(fiches: Fiches, numero: int, notes: str) -> Enregistree | Refusee:
    """Les notes s'enregistrent pendant la frappe : elles restent telles qu'elles sont écrites."""
    refus = fiche.refus_de_longueur(Fiche("", notes=notes))
    if refus:
        return Refusee(refus.message)

    def garder() -> Enregistree:
        fiches.noter(numero, notes)
        return Enregistree(numero)

    return ecrire(garder)


def enregistrer_contact(
    contact: Contact, ranger: Callable[[Contact], int]
) -> Enregistree | Refusee:
    """« ranger » ajoute ce contact, ou remplace un contact déjà là."""
    propre = fiche.nettoyer(contact)
    refus = fiche.refus_du_contact(propre)
    if refus:
        return Refusee(refus.message)
    return ecrire(lambda: Enregistree(ranger(propre)))


def ecrire[T](geste: Callable[[], T]) -> T | Refusee:
    try:
        return geste()
    except EcritureRefuseeError:
        return Refusee(PC_REFUSE)


def _preparer(
    fiches: Fiches, saisie: Fiche, contact: Contact
) -> tuple[Fiche, Contact | None, Refusee | None]:
    """La fiche et le contact prêts à enregistrer, ou la première chose qui ne va pas."""
    connus = fiches.domaines()
    noms = dict.fromkeys(domaines.nommer(nom, connus) for nom in saisie.domaines)
    propre = replace(fiche.nettoyer(saisie), domaines=tuple(noms))
    personne = fiche.nettoyer(contact)
    refus = fiche.refus_de_la_fiche(propre)
    if refus:
        return propre, None, Refusee(refus.message, refus.champ)
    if personne == Contact():
        return propre, None, None
    refus = fiche.refus_du_contact(personne)
    faute = Refusee(refus.message, f"contact_{refus.champ}") if refus else None
    return propre, personne, faute
