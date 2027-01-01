"""La page de l'import : choisir un fichier, attendre sa lecture, tout voir, puis accepter."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from sillage.commun.phrases import poids
from sillage.entreprises.cas_usage.fiche import PC_REFUSE, Refusee
from sillage.entreprises.cas_usage.importation import (
    Plan,
    Prevision,
    Rangement,
    Rejet,
    importer,
)
from sillage.entreprises.interface import apercu
from sillage.entreprises.interface.reponses import Reponse, refus
from sillage.entreprises.regles.tableau import Tableau
from sillage.socle.horloge import Horloge
from sillage.socle.pont import Action
from sillage.socle.windows import Windows

MODELE = "modele-entreprises.csv"
REFUS = {
    Rejet.CLASSEUR: "Le fichier « {} » est un classeur Excel. "
    "Dans Excel, choisis « Enregistrer sous », puis « CSV UTF-8 ».",
    Rejet.TROP_GROS: "Le fichier « {} » dépasse 10 Mo. "
    "Partage-le en deux, puis importe chaque partie.",
    Rejet.SANS_NOM: "Le fichier « {} » n’a pas de colonne « Nom ». "
    "Pars du modèle, ou écris « Nom » en haut de la bonne colonne.",
    Rejet.VIDE: "Le fichier « {} » ne contient aucune entreprise.",
    Rejet.ILLISIBLE: "Le fichier « {} » n’est pas un CSV lisible. Pars du modèle.",
    Rejet.TROP_LONG: "Sillage a arrêté la lecture au bout de 20 secondes. "
    "Partage ton fichier en deux, puis réessaie.",
    Rejet.INACCESSIBLE: "Sillage ne peut pas lire « {} ». "
    "S’il est ouvert dans Excel, ferme-le, puis réessaie.",
}
AUCUNE_PAGE_TOURNEE = {"ecartees": 1, "connues": 1, "nouvelles": 1}


class Lecture(Protocol):
    """La lecture d'un fichier, ailleurs, et le temps qui reste pour montrer son aperçu."""

    octets: int

    @property
    def rendu(self) -> Tableau | Rejet | None:
        """Vide tant que la lecture n'est pas finie. Devient un rejet si le temps est passé."""

    def abandonner(self) -> None: ...


@dataclass(frozen=True)
class Fichiers:
    """Ce que l'import fait des fichiers : lire celui de l'utilisateur, écrire le modèle."""

    lire: Callable[[Path], Lecture]
    ecrire_modele: Callable[[Path], None]


@dataclass(frozen=True)
class Apercu:
    """Ce qui est à l'écran après une lecture. « fait » : l'import est enregistré."""

    tableau: Tableau
    plan: Plan
    fait: bool = False


class PontDeLImport:
    """Un seul import à la fois. Rien n'est gardé quand on quitte la page."""

    def __init__(
        self, rangement: Rangement, fichiers: Fichiers, windows: Windows, aujourd_hui: Horloge
    ) -> None:
        self._rangement = rangement
        self._fichiers = fichiers
        self._windows = windows
        self._aujourd_hui = aujourd_hui
        self._lecture: Lecture | None = None
        self._prevision: Prevision | None = None
        self._apercu: Apercu | None = None
        self._nom = ""
        self._refus = ""

    def recommencer(self) -> Reponse:
        """Une lecture en cours s'arrête, un aperçu s'oublie."""
        self._arreter_la_lecture()
        self._apercu = None
        self._refus = ""
        return self._page()

    def _arreter_la_lecture(self) -> None:
        if self._lecture:
            self._lecture.abandonner()
        self._lecture = self._prevision = None

    def choisir_fichier(self) -> Reponse:
        return self._lire(self._windows.choisir_fichier())

    def lire_fichier_depose(self) -> Reponse:
        return self._lire(self._windows.fichier_depose())

    def suivre_lecture(self) -> Reponse:
        """L'écran le demande jusqu'à l'aperçu. Chaque demande en prépare un morceau."""
        rendu = self._lecture.rendu if self._lecture else None
        if isinstance(rendu, Rejet):
            self._arreter_la_lecture()
            self._refus = REFUS[rendu].format(self._nom)
        elif rendu:
            self._prevision = self._prevision or Prevision(
                self._rangement, rendu.lignes, self._aujourd_hui()
            )
            plan = self._prevision.avancer()
            if plan:
                self._arreter_la_lecture()
                self._apercu = Apercu(rendu, plan)
        return self._page()

    def tourner_apercu(self, ecartees: int, connues: int, nouvelles: int) -> Reponse:
        return self._page({"ecartees": ecartees, "connues": connues, "nouvelles": nouvelles})

    def importer(self) -> Reponse:
        """Le plan se refait : la liste a pu changer depuis l'aperçu."""
        if self._apercu and not self._apercu.fait:
            tableau = self._apercu.tableau
            rendu = importer(self._rangement, tableau.lignes, self._aujourd_hui())
            if isinstance(rendu, Refusee):
                self._refus = rendu.message
            else:
                self._refus = ""
                self._apercu = Apercu(tableau, rendu, fait=True)
        return self._page()

    def enregistrer_modele(self) -> Reponse:
        """ENT-04 : l'utilisateur choisit où. Un modèle ouvert dans Excel n'est pas abîmé."""
        fichier = self._windows.choisir_ou_enregistrer(MODELE)
        if fichier is None:
            return {"etat": "annulee"}
        try:
            self._fichiers.ecrire_modele(fichier)
        except PermissionError:
            message = f"Pas enregistré : « {fichier.name} » est sans doute ouvert dans Excel. "
            return refus(Refusee(f"{message}Ferme-le, puis réessaie."))
        except OSError:
            return refus(Refusee(PC_REFUSE))
        return {"etat": "enregistree", "note": f"Modèle enregistré : {fichier.name}"}

    def actions(self) -> dict[str, Action]:
        return {
            "ouvrir_import": Action(self.recommencer, {}),
            "choisir_fichier": Action(self.choisir_fichier, {}),
            "lire_fichier_depose": Action(self.lire_fichier_depose, {}),
            "suivre_lecture": Action(self.suivre_lecture, {}),
            "abandonner_import": Action(self.recommencer, {}),
            "tourner_apercu": Action(self.tourner_apercu, dict.fromkeys(AUCUNE_PAGE_TOURNEE, int)),
            "importer": Action(self.importer, {}),
            "enregistrer_modele": Action(self.enregistrer_modele, {}),
        }

    def _lire(self, fichier: Path | None) -> Reponse:
        """Sans fichier, l'utilisateur a renoncé : rien ne change."""
        if fichier:
            self.recommencer()
            self._nom = fichier.name
            self._lecture = self._fichiers.lire(fichier)
        return self._page()

    def _page(self, tournees: dict[str, int] | None = None) -> Reponse:
        commun = {"genre": "import", "titre": "Importer.", "refus": self._refus, "groupes": []}
        if self._apercu:
            vu, pages = self._apercu, tournees or AUCUNE_PAGE_TOURNEE
            montrer = apercu.page_faite if vu.fait else apercu.page
            etat = montrer(self._nom, vu.tableau, vu.plan, pages)
        elif self._lecture:
            etat = _en_lecture(self._nom, self._lecture.octets)
        else:
            etat = _au_choix(self._refus)
        return {"page": commun | etat}


def _au_choix(refus: str) -> Reponse:
    return {
        "etape": "choix",
        "suite": "Ce fichier ne passe pas." if refus else "Choisis ton fichier.",
        "sous": "Un fichier CSV, de 10 Mo au plus. Tu vois tout avant d’enregistrer.",
        "bloc": {
            "haut": "Pas encore de fichier ?",
            "phrase": "Pars du modèle",
            "texte": "Un tableau vide à ouvrir dans Excel. "
            "Tu peux aussi le donner à une IA pour qu’elle le remplisse.",
            "boutons": [{"cle": "modele", "texte": "Télécharger le modèle"}],
        },
    }


def _en_lecture(nom: str, octets: int) -> Reponse:
    return {
        "etape": "lecture",
        "suite": "Lecture en cours.",
        "sous": f"{nom}, {poids(octets)}",
        "attente": {
            "phrase": f"Sillage lit « {nom} ».",
            "texte": "Quelques secondes, 20 au plus. Rien n’est enregistré.",
        },
        "bloc": {
            "haut": "Ensuite",
            "phrase": "Tu vérifies tout",
            "texte": "Sillage te montre les entreprises nouvelles, déjà connues "
            "et laissées de côté. Tu décides après.",
            "boutons": [{"cle": "changer", "texte": "Arrêter la lecture"}],
        },
    }
