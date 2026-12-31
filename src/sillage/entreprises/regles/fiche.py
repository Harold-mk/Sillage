"""Ce qu'une fiche et un contact peuvent contenir, et ce que Sillage refuse."""

import re
from dataclasses import dataclass, replace
from typing import Any

from sillage.commun.phrases import nombre

TAILLES = ("moins de 10", "10 à 249", "250 à 4 999", "5 000 et plus")
TYPES = (
    "grand groupe",
    "PME",
    "start-up",
    "ESN ou conseil",
    "cabinet de recrutement",
    "secteur public",
    "association",
)
SOURCES = (
    "une offre",
    "liste par secteur",
    "anciens stages de l’école",
    "LinkedIn",
    "site de l’entreprise",
)
TEXTES_LONGS = {"activite", "actualite", "notes"}
SIREN = re.compile(r"[0-9]{9}")
MAIL = re.compile(r"\S+@\S+\.\S+")
# « https:// » peut manquer. Aucun autre début n'est un site, et rien ne peut sortir de l'adresse.
SITE = re.compile(
    r"(?:(https?)://)?((?:[\w-]+\.)+[\w-]{2,}(?::\d+)?(?:[/?#][^\s\"'<>\\^`{|}]*)?)", re.I
)


@dataclass(frozen=True)
class Contact:
    nom: str = ""
    fonction: str = ""
    mail: str = ""
    telephone: str = ""

    @property
    def titre(self) -> str:
        """ENT-01 : un contact sans nom se montre avec son adresse mail."""
        return self.nom or self.mail


@dataclass(frozen=True)
class Fiche:
    """Un champ vide n'est pas encore connu. Seul le nom est obligatoire."""

    nom: str
    taille: str = ""
    type: str = ""
    domaines: tuple[str, ...] = ()
    activite: str = ""
    actualite: str = ""
    technologies: str = ""
    site_web: str = ""
    page_carrieres: str = ""
    source: str = ""
    stagiaires: str = ""  # « oui » ou « non »
    interet: str = ""
    groupe: str = ""
    siren: str = ""
    notes: str = ""


@dataclass(frozen=True)
class Refus:
    """Ce qui ne va pas, et le champ à corriger."""

    message: str
    champ: str = ""


def nettoyer[T: (Fiche, Contact)](saisie: T) -> T:
    """ENT-01 : un texte se garde sans espace au début, à la fin, ni en double."""
    textes: dict[str, Any] = {
        champ: nettoyer_texte(champ, texte)
        for champ, texte in vars(saisie).items()
        if isinstance(texte, str)
    }
    return replace(saisie, **textes)


def nettoyer_texte(champ: str, texte: str) -> str:
    """ENT-01 : une activité ou des notes gardent leurs lignes, un SIREN perd ses espaces."""
    if champ in TEXTES_LONGS:
        return texte.strip()  # leurs retours à la ligne sont voulus
    return ("" if champ == "siren" else " ").join(texte.split())


def refus_de_la_fiche(fiche: Fiche) -> Refus | None:
    """ENT-01 : une entreprise a un nom. Rend la première chose qui ne va pas."""
    if not fiche.nom:
        return Refus("Il manque le nom.")
    if trop_long("nom", fiche.nom):
        return Refus(f"Ce nom est trop long : {limite('nom')} caractères au plus.")
    if fiche.siren and not SIREN.fullmatch(fiche.siren):
        return Refus("Un SIREN a 9 chiffres.", "siren")
    return refus_de_longueur(fiche)


def refus_du_contact(contact: Contact) -> Refus | None:
    """ENT-01 : un contact a au moins un nom ou une adresse mail."""
    if not contact.titre:
        return Refus("Il manque un nom ou une adresse mail.", "nom")
    if contact.mail and not MAIL.fullmatch(contact.mail):
        return Refus("L’adresse mail n’est pas valable.", "mail")
    return refus_de_longueur(contact)


def refus_de_longueur(saisie: Fiche | Contact) -> Refus | None:
    """ENT-01 : un texte trop long se refuse, il ne se coupe pas."""
    for champ, texte in vars(saisie).items():
        if isinstance(texte, str) and trop_long(champ, texte):
            au_plus = nombre(limite(champ))
            return Refus(f"Ce texte est trop long : {au_plus} caractères au plus.", champ)
    return None


def limite(champ: str) -> int:
    """ENT-01 : 5 000 caractères pour l'activité, l'actualité et les notes, 200 ailleurs."""
    return 5000 if champ in TEXTES_LONGS else 200


def trop_long(champ: str, texte: str) -> bool:
    """ENT-01 : la limite elle-même est encore permise."""
    return len(texte) > limite(champ)


def manque(fiche: Fiche) -> list[str]:
    """ENT-10 : ce qu'il faut encore pour retrouver l'entreprise avec les filtres."""
    attendus = (
        ("la taille", fiche.taille),
        ("le type", fiche.type),
        ("le domaine", fiche.domaines),
    )
    return [nom for nom, valeur in attendus if not valeur]


def adresse_de_site(texte: str) -> str | None:
    """ENT-01 : l'adresse à ouvrir d'un clic, ou rien si ce texte n'est pas un site."""
    site = SITE.fullmatch(texte)
    return f"{(site[1] or 'https').lower()}://{site[2]}" if site else None
