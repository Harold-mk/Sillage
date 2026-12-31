"""Ce qu'un fichier apporte à une fiche : il la complète, et ne remplace jamais rien (ENT-07)."""

from dataclasses import dataclass, replace

from sillage.commun.noms import mots
from sillage.commun.phrases import abreger, enumerer, minuscule
from sillage.entreprises.regles.fiche import Contact, Fiche

CITATION = 60  # caractères au plus
ADRESSES = {"mail", "site_web", "page_carrieres"}  # un point ou un tiret y change tout
AJOUTS = {
    "groupe": "le groupe",
    "siren": "le SIREN",
    "site_web": "le site web",
    "taille": "la taille",
    "type": "le type",
    "domaines": "le domaine",
    "technologies": "les technologies",
    "source": "la source",
    "interet": "l’intérêt",
    "page_carrieres": "la page carrières",
    "stagiaires": "l’accueil de stagiaires",
    "activite": "l’activité",
    "actualite": "l’actualité",
    "notes": "les notes",
    "nom": "le nom",  # d'un contact connu par son adresse
    "fonction": "la fonction",
    "mail": "l’adresse mail",
    "telephone": "le téléphone",
}


@dataclass(frozen=True)
class Garde:
    """Ce qui est déjà noté, et que le fichier dit autrement."""

    note: str
    dit: str


@dataclass(frozen=True)
class Apport[T]:
    resultat: T
    ajouts: tuple[str, ...]  # les champs qui étaient vides
    gardes: tuple[Garde, ...]


def completer[T: (Fiche, Contact)](connu: T, apport: T) -> Apport[T]:
    """ENT-07 : un champ vide se remplit, un champ rempli ne change jamais."""
    dit = {champ: valeur for champ, valeur in vars(apport).items() if valeur}
    ajouts = {champ: valeur for champ, valeur in dit.items() if not getattr(connu, champ)}
    gardes = [
        Garde(_citer(getattr(connu, champ)), _citer(valeur))
        for champ, valeur in dit.items()
        if champ not in ajouts and not _pareil(champ, getattr(connu, champ), valeur)
    ]
    return Apport(replace(connu, **ajouts), tuple(ajouts), tuple(gardes))


def cles_du_contact(contact: Contact) -> list[tuple[str, str]]:
    """ENT-07 : un contact déjà connu se retrouve à son adresse d'abord, puis à son nom."""
    textes = (("mail", contact.mail), ("nom", contact.nom))
    return [(champ, _cle(champ, texte)) for champ, texte in textes if texte]


def cle_du_domaine(nom: str) -> str:
    """ENT-07 : un domaine écrit autrement est le même domaine."""
    return " ".join(mots(nom))


def _pareil(champ: str, note: str | tuple[str, ...], dit: str | tuple[str, ...]) -> bool:
    """ENT-07 : ce que le fichier écrit autrement, sans rien dire d'autre, ne se signale pas."""
    if isinstance(note, tuple):
        return set(dit) <= set(note)
    return _cle(champ, note) == _cle(champ, str(dit))


def _cle(champ: str, texte: str) -> str:
    """ENT-07 : une adresse se compare exactement, un autre texte sans sa ponctuation."""
    if champ in ADRESSES:
        return texte.casefold()
    entre = "" if champ == "telephone" else " "
    return entre.join(mots(texte)) or texte


def _citer(valeur: str | tuple[str, ...]) -> str:
    """ENT-05 : dans l'aperçu, une valeur longue se cite par son début."""
    texte = valeur if isinstance(valeur, str) else enumerer([minuscule(nom) for nom in valeur])
    return abreger(" ".join(texte.split()), CITATION)
