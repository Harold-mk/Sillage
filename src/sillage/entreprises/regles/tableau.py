"""Un tableau rempli ailleurs : ses colonnes, et ce que chaque ligne dit d'une entreprise."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from sillage.commun.noms import mots
from sillage.commun.phrases import abreger, minuscule
from sillage.entreprises.regles.fiche import (
    MAIL,
    SIREN,
    SOURCES,
    TAILLES,
    TYPES,
    Contact,
    Fiche,
    nettoyer_texte,
    trop_long,
)

A_COMPLETER = {"taille", "type"}  # ce que Sillage redemandera (ENT-10)
CITATION, RESTE = 60, 200  # caractères au plus
SANS_ZERO = re.compile(r"[1-9][0-9]{8}")
LONG = {"": "long", "e": "longue", "es": "longues"}


@dataclass(frozen=True)
class Colonne:
    champ: str
    titre: str
    valeurs: tuple[str, ...] = ()  # les seules acceptées
    accord: str = ""

    @property
    def en_tete(self) -> str:
        """Le titre du modèle. Entre parenthèses, il aide celui qui remplit (ENT-04)."""
        return f"{self.titre} ({' / '.join(self.valeurs)})" if self.valeurs else self.titre


COLONNES = (
    Colonne("nom", "Nom"),
    Colonne("groupe", "Groupe"),
    Colonne("siren", "SIREN"),
    Colonne("site_web", "Site web"),
    Colonne("taille", "Taille", TAILLES, "e"),
    Colonne("type", "Type", TYPES),
    Colonne("domaines", "Domaine"),
    Colonne("technologies", "Technologies", accord="es"),
    Colonne("contact_nom", "Contact"),
    Colonne("contact_fonction", "Fonction du contact", accord="e"),
    Colonne("contact_mail", "Mail du contact"),
    Colonne("contact_telephone", "Téléphone du contact"),
    Colonne("source", "Source", SOURCES, "e"),
    Colonne("interet", "Intérêt"),
    Colonne("page_carrieres", "Page carrières", accord="e"),
    Colonne("stagiaires", "Stagiaires de l’école", ("oui", "non")),
    Colonne("activite", "Activité", accord="e"),
    Colonne("actualite", "Actualité", accord="e"),
    Colonne("notes", "Notes", accord="es"),
)


@dataclass(frozen=True)
class Ligne:
    """Une ligne comprise. Ce que Sillage a dû laisser vide est dans les remarques."""

    numero: int  # celui qu'Excel affiche
    fiche: Fiche
    contact: Contact
    remarques: tuple[str, ...] = ()
    reste: str = ""  # ce que disait une ligne sans nom


@dataclass(frozen=True)
class Tableau:
    lignes: tuple[Ligne, ...]
    autres: tuple[str, ...] = ()  # les colonnes que Sillage ne connaît pas


def reperer(titres: Sequence[str]) -> tuple[dict[int, Colonne], list[str]]:
    """ENT-05 : les colonnes se reconnaissent à leur titre, dans n'importe quel ordre."""
    attendues = {_cle(colonne.titre): colonne for colonne in COLONNES}
    connues: dict[int, Colonne] = {}
    autres = []
    for rang, titre in enumerate(titres):
        colonne = attendues.pop(_cle(titre.partition("(")[0]), None)
        if colonne:
            connues[rang] = colonne
        elif titre.strip():
            autres.append(minuscule(" ".join(titre.split())))
    return connues, autres


def lire_ligne(numero: int, cases: Sequence[str], colonnes: Mapping[int, Colonne]) -> Ligne:
    """ENT-06 : une case qui ne va pas reste vide et se dit, sans écarter toute la ligne."""
    textes: dict[str, Any] = {}
    domaines: tuple[str, ...] = ()
    remarques = []
    for rang, colonne in colonnes.items():
        case = cases[rang] if rang < len(cases) else ""
        if colonne.champ == "domaines":
            domaines, remarque = _domaines(colonne, case)
        else:
            textes[colonne.champ], remarque = _valeur(colonne, case)
        remarques += [remarque] if remarque else []
    du_contact = {champ: texte for champ, texte in textes.items() if champ.startswith("contact_")}
    contact = Contact(**{champ.removeprefix("contact_"): t for champ, t in du_contact.items()})
    if contact != Contact() and not contact.titre:
        contact = Contact()
        remarques.append("Contact sans nom ni adresse mail : laissé de côté.")
    fiche = Fiche(**{champ: t for champ, t in textes.items() if champ not in du_contact})
    propres = [" ".join(case.split()) for case in cases]
    return Ligne(
        numero,
        replace(fiche, domaines=domaines),
        contact,
        tuple(remarques),
        "" if fiche.nom else abreger(", ".join(case for case in propres if case), RESTE),
    )


def _valeur(colonne: Colonne, case: str) -> tuple[str, str]:
    """ENT-06 : ce que Sillage garde d'une case, et ce qu'il en dit s'il la laisse vide."""
    champ = colonne.champ.removeprefix("contact_")
    texte = nettoyer_texte(champ, case)
    if not texte or colonne.champ == "nom":
        return texte, ""  # un nom refusé écarte toute la ligne : c'est l'aperçu qui le dit
    if trop_long(champ, texte):
        return "", _trop_long(colonne)
    if champ == "telephone" and SANS_ZERO.fullmatch(texte):
        return f"0{texte}", ""  # Excel a pris ce numéro pour un nombre
    compris = _comprendre(colonne, champ, texte)
    return compris, "" if compris else _non_reconnu(colonne, texte)


def _comprendre(colonne: Colonne, champ: str, texte: str) -> str:
    """ENT-06 : une valeur que Sillage ne reconnaît pas reste vide, il ne devine pas."""
    if colonne.valeurs:
        cle = _cle(texte).replace("salaries", "")
        return next((valeur for valeur in colonne.valeurs if _cle(valeur) == cle), "")
    forme = {"siren": SIREN, "mail": MAIL}.get(champ)
    return texte if forme is None or forme.fullmatch(texte) else ""


def _domaines(colonne: Colonne, case: str) -> tuple[tuple[str, ...], str]:
    """ENT-05 : une case peut donner plusieurs domaines, séparés par une virgule."""
    noms = [" ".join(nom.split()) for nom in re.split("[,;]", case)]
    ecrits = [nom for nom in noms if mots(nom)]
    gardes = tuple(nom for nom in ecrits if not trop_long("domaine", nom))
    return gardes, "" if len(gardes) == len(ecrits) else _trop_long(colonne)


def _trop_long(colonne: Colonne) -> str:
    """ENT-06 : « Activité trop longue : laissée vide. »"""
    return f"{colonne.titre} trop {LONG[colonne.accord]} : {_laisse_vide(colonne)}."


def _non_reconnu(colonne: Colonne, texte: str) -> str:
    """ENT-06 : « Taille « grande » non reconnue : à compléter plus tard. »"""
    suite = "à compléter plus tard" if colonne.champ in A_COMPLETER else _laisse_vide(colonne)
    cite = abreger(texte, CITATION)
    return f"{colonne.titre} « {cite} » non reconnu{colonne.accord} : {suite}."


def _laisse_vide(colonne: Colonne) -> str:
    """ENT-06 : « laissé vide », accordé avec le nom de la colonne."""
    return f"laissé{colonne.accord} vide{'s' if colonne.accord == 'es' else ''}"


def _cle(texte: str) -> str:
    """ENT-05 : « Start-up » et « startup », « 5 000 et plus » et « 5000 et plus » se valent."""
    return "".join(mots(texte))
