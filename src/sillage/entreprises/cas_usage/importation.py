"""Importer un fichier d'entreprises : tout prévoir, le montrer, puis l'enregistrer d'un coup."""

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum
from typing import Protocol

from sillage.commun.noms import nom_de_recherche
from sillage.commun.phrases import en_lettres, enumerer, majuscule, minuscule
from sillage.entreprises.cas_usage.fiche import ContactLu, FicheLue, Fiches, Refusee, ecrire
from sillage.entreprises.regles.domaines import nettoyer_domaine
from sillage.entreprises.regles.fiche import Contact, Fiche, manque, refus_de_la_fiche
from sillage.entreprises.regles.importation import (
    AJOUTS,
    Garde,
    cle_du_domaine,
    cles_du_contact,
    completer,
)
from sillage.entreprises.regles.tableau import Ligne


class Rejet(StrEnum):
    """Pourquoi un fichier entier ne passe pas."""

    CLASSEUR = "classeur"
    TROP_GROS = "trop gros"
    SANS_NOM = "sans colonne Nom"
    VIDE = "vide"
    ILLISIBLE = "illisible"
    TROP_LONG = "lecture trop longue"
    INACCESSIBLE = "inaccessible"


@dataclass(frozen=True)
class Ecartee:
    """Une ligne que l'import laisse de côté, et pourquoi."""

    nom: str
    lignes: tuple[int, ...]
    raison: str
    reste: str


@dataclass(frozen=True)
class Retenue:
    """Une entreprise du fichier, telle qu'elle sera enregistrée."""

    lignes: tuple[int, ...]
    fiche: FicheLue  # son numéro est 0 si elle est nouvelle
    ajouts: tuple[str, ...]  # « le site web », « un contact, Robin Exemple »
    remarques: tuple[str, ...]


@dataclass(frozen=True)
class Plan:
    ecartees: tuple[Ecartee, ...]
    connues: tuple[Retenue, ...]  # celles qui changent d'abord
    nouvelles: tuple[Retenue, ...]

    @property
    def retenues(self) -> tuple[Retenue, ...]:
        return self.connues + self.nouvelles


class Rangement(Fiches, Protocol):
    def parcourir(self, prevoir: Callable[[], Plan]) -> Plan:
        """Prévoit sans rien enregistrer."""

    def importer(self, prevoir: Callable[[], Plan]) -> Plan:
        """Prévoit et enregistre d'un seul coup : tout le fichier, ou rien."""


def apercevoir(rangement: Rangement, lignes: Sequence[Ligne], jour: date) -> Plan:
    """ENT-06 : ce que l'import ferait. Rien n'est enregistré."""
    return rangement.parcourir(lambda: prevoir(rangement, lignes, jour))


def importer(rangement: Rangement, lignes: Sequence[Ligne], jour: date) -> Plan | Refusee:
    """ENT-05 : après l'accord de l'utilisateur, prévu de nouveau : sa liste a pu changer."""
    return ecrire(lambda: rangement.importer(lambda: prevoir(rangement, lignes, jour)))


def prevoir(fiches: Fiches, lignes: Sequence[Ligne], jour: date) -> Plan:
    """ENT-07 : une entreprise par nom, déjà connue ou nouvelle."""
    par_nom: dict[str | int, list[Ligne]] = defaultdict(list)
    for ligne in lignes:
        par_nom[nom_de_recherche(ligne.fiche.nom) or ligne.numero].append(ligne)
    ecartees: list[Ecartee] = []
    retenues: list[Retenue] = []
    domaines = {cle_du_domaine(nom): nom for nom in fiches.domaines()}
    for cle, groupe in par_nom.items():
        connues = fiches.connues(str(cle)) if groupe[0].fiche.nom else []
        raison = _raison(groupe[0], len(connues))
        numeros = tuple(ligne.numero for ligne in groupe)
        if raison:
            ecartees.append(Ecartee(groupe[0].fiche.nom, numeros, raison, groupe[0].reste))
            continue
        nouvelle = FicheLue(0, Fiche(groupe[0].fiche.nom), a_completer=True, importee_le=jour)
        depart = fiches.lire(connues[0].numero) if connues else nouvelle
        retenues.append(_Reunion(depart, domaines).avec(groupe))
    connues_ = [retenue for retenue in retenues if retenue.fiche.numero]
    return Plan(
        tuple(ecartees),
        tuple(sorted(connues_, key=lambda retenue: not retenue.ajouts)),
        tuple(retenue for retenue in retenues if not retenue.fiche.numero),
    )


def _raison(ligne: Ligne, connues: int) -> str:
    refus = refus_de_la_fiche(Fiche(ligne.fiche.nom))
    if refus:
        return refus.message
    if connues > 1:
        combien = majuscule(en_lettres(connues))
        return f"{combien} fiches portent ce nom. Complète la bonne à la main."
    return ""


class _Reunion:
    """Une fiche qui se complète, ligne après ligne."""

    def __init__(self, depart: FicheLue, domaines: dict[str, str]) -> None:
        self._depart = depart
        self._fiche = depart.fiche
        self._contacts: list[ContactLu] = []
        self._rangs: dict[tuple[str, str], int] = {}  # où retrouver un contact
        for rang, lu in enumerate(depart.contacts):
            self._ranger(rang, lu)
        self._domaines = domaines  # partagés : un domaine nouveau ne s'annonce qu'une fois
        self._ajouts: list[str] = []
        self._remarques: list[str] = []

    def avec(self, lignes: Sequence[Ligne]) -> Retenue:
        for ligne in lignes:
            qui = f"la ligne {ligne.numero}" if len(lignes) > 1 else "ton fichier"
            self._completer_la_fiche(ligne.fiche, qui)
            if ligne.contact != Contact():
                self._completer_les_contacts(ligne.contact, qui)
            self._remarques += [r for r in ligne.remarques if r not in self._remarques]
        reste = manque(self._fiche)
        fiche = replace(
            self._depart,
            fiche=self._fiche,
            contacts=tuple(self._contacts),
            a_completer=self._depart.a_completer and bool(reste),
        )
        nouvelle = not fiche.numero
        return Retenue(
            tuple(ligne.numero for ligne in lignes),
            fiche,
            tuple(self._ajouts + self._contacts_ajoutes()),
            tuple(
                self._remarques
                + _reunies(len(lignes))
                + (_a_completer(reste, self._remarques) if nouvelle else [])
                + self._archivee()
            ),
        )

    def _completer_la_fiche(self, dite: Fiche, qui: str) -> None:
        dits: dict[str, str] = {}
        for nom in dite.domaines:
            dits.setdefault(cle_du_domaine(nom), nettoyer_domaine(nom))
        noms = tuple(self._domaines.get(cle, nom) for cle, nom in dits.items())
        apport = completer(self._fiche, replace(dite, nom=self._fiche.nom, domaines=noms))
        self._fiche = apport.resultat
        self._ajouts += [AJOUTS[champ] for champ in apport.ajouts]
        self._garder(apport.gardes, qui)
        nouveaux = {cle: nom for cle, nom in dits.items() if cle not in self._domaines}
        if "domaines" in apport.ajouts and nouveaux:
            self._domaines |= nouveaux
            pluriel = "Nouveaux domaines ajoutés" if len(nouveaux) > 1 else "Nouveau domaine ajouté"
            cites = enumerer([minuscule(nom) for nom in nouveaux.values()])
            self._remarques.append(f"{pluriel} : {cites}.")

    def _completer_les_contacts(self, dit: Contact, qui: str) -> None:
        rang = next(
            (self._rangs[cle] for cle in cles_du_contact(dit) if cle in self._rangs),
            len(self._contacts),
        )
        if rang == len(self._contacts):
            self._ranger(rang, ContactLu(0, dit))
            return
        numero, connu = self._contacts[rang].numero, self._contacts[rang].contact
        apport = completer(connu, dit)
        self._ranger(rang, ContactLu(numero, apport.resultat))
        if numero:
            self._ajouts += [f"{AJOUTS[champ]} de {connu.titre}" for champ in apport.ajouts]
        self._garder(apport.gardes, qui)

    def _ranger(self, rang: int, lu: ContactLu) -> None:
        self._contacts[rang : rang + 1] = [lu]
        for cle in cles_du_contact(lu.contact):
            self._rangs.setdefault(cle, rang)

    def _garder(self, gardes: Sequence[Garde], qui: str) -> None:
        self._remarques += [f"Garde « {g.note} », {qui} dit « {g.dit} »." for g in gardes]

    def _contacts_ajoutes(self) -> list[str]:
        nouveaux = [lu.contact.titre for lu in self._contacts if not lu.numero]
        if len(nouveaux) > 1:
            return [f"{en_lettres(len(nouveaux))} contacts"]
        return [f"un contact, {nom}" for nom in nouveaux]

    def _archivee(self) -> list[str]:
        change = self._ajouts or self._contacts_ajoutes()
        if self._depart.archivee_le is None or not change:
            return []
        return ["Archivée : complétée sans revenir dans ta liste."]


def _reunies(lignes: int) -> list[str]:
    if lignes == 1:
        return []
    return [f"{majuscule(en_lettres(lignes))} lignes portent ce nom : Sillage les réunit."]


def _a_completer(reste: Sequence[str], remarques: Sequence[str]) -> list[str]:
    """ENT-10 : ce qui manque, sauf ce qu'une remarque vient déjà de dire."""
    noms = [nom.partition(" ")[2] for nom in reste]
    muets = [nom for nom in noms if not any(r.startswith(f"{majuscule(nom)} «") for r in remarques)]
    return [f"À compléter plus tard : {enumerer(muets)}."] if muets else []
