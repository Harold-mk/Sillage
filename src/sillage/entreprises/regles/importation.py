"""Ce qu'un fichier apporte à une fiche : il la complète, et ne remplace jamais rien (ENT-07)."""

from collections.abc import Sequence
from dataclasses import dataclass, replace

from sillage.commun.noms import mots
from sillage.commun.phrases import abreger, enumerer, minuscule
from sillage.entreprises.regles.fiche import Contact, Fiche

type Cle = tuple[str, str]  # « mail » ou « nom », et ce qui se compare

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


def cles_du_contact(contact: Contact) -> list[Cle]:
    """ENT-07 : un contact déjà connu se retrouve à son adresse d'abord, puis à son nom."""
    textes = (("mail", contact.mail), ("nom", contact.nom))
    return [(champ, _cle(champ, texte)) for champ, texte in textes if texte]


@dataclass(frozen=True)
class Place:
    """Le contact que complète une ligne du fichier. Les premiers rangs sont les contacts connus."""

    rang: int
    nom_d_un_autre: bool = False  # un autre contact porte déjà le nom que dit la ligne


def placer(connus: Sequence[Contact], dits: Sequence[Contact]) -> list[Place]:
    """ENT-07 : toutes les lignes se lisent avant de choisir. Un second import fait donc pareil."""
    reperes = _Reperes(connus)
    cles = [cles_du_contact(dit) for dit in dits]
    for cles_du_dit in cles:
        reperes.apprendre(cles_du_dit)
    return [reperes.place(cles_du_dit) for cles_du_dit in cles]


class _Reperes:
    """ENT-07 : une adresse ou un nom ne mène jamais qu'à un seul contact."""

    def __init__(self, connus: Sequence[Contact]) -> None:
        self._connus = len(connus)
        self._contacts = [dict(cles_du_contact(connu)) for connu in connus]
        self._rangs: dict[Cle, int] = {}
        for rang, contact in enumerate(self._contacts):
            for cle in contact.items():
                self._rangs.setdefault(cle, rang)  # entre deux homonymes, le premier

    def apprendre(self, cles: Sequence[Cle]) -> None:
        """ENT-07 : un contact inconnu s'ajoute, un connu gagne l'adresse ou le nom qui manque."""
        rangs = self._trouver(cles)
        if len(set(rangs)) == 2:
            self._reunir(*rangs)
            return
        if not rangs:
            rangs = [len(self._contacts)]
            self._contacts.append({})
        for champ, texte in cles:
            if champ not in self._contacts[rangs[0]] and (champ, texte) not in self._rangs:
                self._contacts[rangs[0]][champ] = texte
                self._rangs[champ, texte] = rangs[0]

    def place(self, cles: Sequence[Cle]) -> Place:
        """ENT-07 : l'adresse d'abord, puis le nom."""
        rangs = self._trouver(cles)
        return Place(rangs[0], nom_d_un_autre=rangs[-1] != rangs[0])

    def _trouver(self, cles: Sequence[Cle]) -> list[int]:
        return [self._rangs[cle] for cle in cles if cle in self._rangs]

    def _reunir(self, par_adresse: int, par_nom: int) -> None:
        """ENT-07 : une ligne a l'adresse de l'un et le nom de l'autre, c'est la même personne.

        Sauf si l'un des deux dit déjà autre chose, ou s'ils sont tous les deux dans la fiche.
        """
        garde, parti = sorted((par_adresse, par_nom))
        contraires = "nom" in self._contacts[par_adresse] or "mail" in self._contacts[par_nom]
        if contraires or parti < self._connus:
            return
        self._contacts[garde] |= self._contacts[parti]
        self._rangs |= dict.fromkeys(self._contacts[parti].items(), garde)


def deux_contacts(dit: Contact, qui: str) -> str:
    """ENT-07 : ce que l'aperçu dit d'une ligne qui confond deux contacts déjà notés."""
    noms = f"« {_citer(dit.mail)} » et « {_citer(dit.nom)} »"
    return f"Garde {noms} comme deux contacts, {qui} n’en fait qu’un."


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
