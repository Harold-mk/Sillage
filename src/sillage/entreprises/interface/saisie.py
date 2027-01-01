"""Le formulaire d'une fiche, nouvelle, à modifier ou à compléter."""

from collections.abc import Sequence
from dataclasses import dataclass, fields, replace
from datetime import date
from typing import Any

from sillage.commun.phrases import enumerer, jour_long, majuscule
from sillage.entreprises.cas_usage import fiche as gestes
from sillage.entreprises.cas_usage.fiche import Connue, Enregistree, FicheLue, Fiches, Refusee
from sillage.entreprises.interface import fiche as page_fiche
from sillage.entreprises.interface.liste import PontDeLaListe
from sillage.entreprises.interface.reponses import Reponse, alerte, enregistree, refus
from sillage.entreprises.regles.domaines import nommer, refus_du_domaine
from sillage.entreprises.regles.fiche import SOURCES, TAILLES, TYPES, Contact, Fiche, manque
from sillage.socle.horloge import Horloge
from sillage.socle.pont import Action

TEXTES = [champ.name for champ in fields(Fiche) if champ.name not in {"domaines", "notes"}]
CONTACT = [champ.name for champ in fields(Contact)]
SAISIE: dict[str, type] = {
    **dict.fromkeys(TEXTES, str),
    **{f"contact_{champ}": str for champ in CONTACT},
    "domaines": list,
    "autre": bool,
}


@dataclass(frozen=True)
class PontDeLaSaisie:
    """Ce que le formulaire peut demander."""

    fiches: Fiches
    liste: PontDeLaListe
    aujourd_hui: Horloge

    def _page(self, lue: FicheLue | None) -> Reponse:
        return page_saisie(lue, self.fiches.domaines(), self.aujourd_hui())

    def commencer_saisie(self) -> Reponse:
        return {"page": self._page(None)}

    def commencer_modification(self, numero: int) -> Reponse:
        return {"page": self._page(self.fiches.lire(numero))}

    def verifier_nom(self, nom: str) -> Reponse:
        return alerte(gestes.deja_connue(self.fiches, nom))

    def verifier_renommage(self, numero: int, nom: str) -> Reponse:
        return alerte(gestes.connue_en_renommant(self.fiches, numero, nom))

    def verifier_rappel(self, taille: str, type: str, domaines: list[str]) -> Reponse:
        phrase, texte = rappel(Fiche("", taille=taille, type=type, domaines=tuple(domaines)))
        return {"phrase": phrase, "texte": texte}

    def nommer_domaine(self, nom: str, connus: list[str]) -> Reponse:
        faute = refus_du_domaine(nom)
        return {"message": faute.message} if faute else {"nom": nommer(nom, connus)}

    def enregistrer(self, autre: bool, **saisie: object) -> Reponse:
        match gestes.enregistrer(self.fiches, *lire(saisie), autre):
            case Enregistree(numero):
                note = f"{self.fiches.lire(numero).fiche.nom} rejoint ta liste."
                return enregistree(self.liste.page_avec(numero), note)
            case autrement:
                return _pas_enregistree(autrement)

    def modifier(self, numero: int, autre: bool, **saisie: object) -> Reponse:
        match gestes.modifier(self.fiches, numero, *lire(saisie), autre):
            case Enregistree() as rendu:
                lue = self.fiches.lire(numero)
                return enregistree(page_fiche.page(lue), note_de_modification(lue, rendu))
            case autrement:
                return _pas_enregistree(autrement)

    def masquer_rappel(self, numero: int) -> Reponse:
        rendu = gestes.changer(self.fiches, numero, lambda lue: replace(lue, a_completer=False))
        if isinstance(rendu, Refusee):
            return refus(rendu)
        # Le formulaire reste ouvert, avec le contact peut-être commencé. « Annuler » n'y est pas :
        # celui de la note, juste à côté, remet le rappel.
        page = self._page(self.fiches.lire(numero)) | {"contact": True, "second": None}
        return enregistree(page, "Rappel masqué.")

    def remettre_rappel(self, numero: int) -> Reponse:
        rendu = gestes.changer(self.fiches, numero, lambda lue: replace(lue, a_completer=True))
        return (
            refus(rendu)
            if isinstance(rendu, Refusee)
            else enregistree(self._page(self.fiches.lire(numero)))
        )

    def actions(self) -> dict[str, Action]:
        numero: dict[str, type] = {"numero": int}
        return {
            "commencer_saisie": Action(self.commencer_saisie, {}),
            "commencer_modification": Action(self.commencer_modification, numero),
            "verifier_nom": Action(self.verifier_nom, {"nom": str}),
            "verifier_renommage": Action(self.verifier_renommage, {**numero, "nom": str}),
            "verifier_rappel": Action(
                self.verifier_rappel, {"taille": str, "type": str, "domaines": list}
            ),
            "nommer_domaine": Action(self.nommer_domaine, {"nom": str, "connus": list}),
            "enregistrer": Action(self.enregistrer, SAISIE),
            "modifier": Action(self.modifier, {**numero, **SAISIE}),
            "masquer_rappel": Action(self.masquer_rappel, numero),
            "remettre_rappel": Action(self.remettre_rappel, numero),
        }


def lire(saisie: dict[str, Any]) -> tuple[Fiche, Contact]:
    """Ce que l'écran envoie, rangé dans une fiche et un contact."""
    fiche = Fiche(domaines=tuple(saisie["domaines"]), **{champ: saisie[champ] for champ in TEXTES})
    return fiche, Contact(**{champ: saisie[f"contact_{champ}"] for champ in CONTACT})


def page_saisie(lue: FicheLue | None, domaines: list[str], aujourd_hui: date) -> Reponse:
    """Sans fiche, c'est une nouvelle entreprise."""
    fiche = lue.fiche if lue else Fiche("")
    a_completer = lue is not None and lue.a_completer
    return {
        "genre": "saisie",
        "numero": lue.numero if lue else None,
        **_en_tete(lue, aujourd_hui),
        "rappel": a_completer,
        "contact": lue is None or a_completer,
        "saisie": {
            **{champ: getattr(fiche, champ) for champ in TEXTES},
            **{f"contact_{champ}": "" for champ in CONTACT},
            "domaines": list(fiche.domaines),
        },
        "choix": {
            "taille": _choix(TAILLES, [page_fiche.taille_affichee(taille) for taille in TAILLES]),
            "type": _choix(TYPES, [majuscule(genre) for genre in TYPES]),
            "source": _choix(SOURCES, [majuscule(source) for source in SOURCES]),
            "stagiaires": _choix(("oui", "non", ""), ["Oui", "Non", "Je ne sais pas"]),
            "domaines": _choix(domaines, domaines),
        },
    }


def _en_tete(lue: FicheLue | None, aujourd_hui: date) -> Reponse:
    if lue is None:
        return {
            "titre": "Nouvelle entreprise.",
            "suite": "Qui est-ce ?",
            "sous": "Elle rejoint ta liste.",
            "haut": "Nouvelle entreprise",
            "phrase": "Le nom suffit",
            "texte": "Le reste s’ajoute quand tu le connais.",
            "second": None,
        }
    commun = {"titre": f"{lue.fiche.nom}.", "sous": page_fiche.en_bref(lue.fiche)}
    if not lue.a_completer:
        return commun | {
            "suite": "Modifier la fiche.",
            "haut": "Modification",
            "phrase": lue.fiche.nom,
            "texte": "Seul le nom est obligatoire.",
            "second": "Annuler",
        }
    phrase, texte = rappel(lue.fiche)
    le = f" le {jour_long(lue.importee_le, aujourd_hui)}" if lue.importee_le else ""
    return commun | {
        "suite": "À compléter.",
        "haut": f"Importée{le}",
        "phrase": phrase,
        "texte": texte,
        "second": "Masquer le rappel",
    }


def rappel(fiche: Fiche) -> tuple[str, str]:
    """ENT-10 : ce qui manque encore, au fil de la saisie."""
    reste = manque(fiche)
    if reste:
        return (
            f"Il manque {enumerer(reste)}",
            "Ils servent à retrouver l’entreprise avec les filtres.",
        )
    return "Tout y est", "La fiche quitte « À compléter » dès que tu l’enregistres."


def note_de_modification(lue: FicheLue, rendu: Enregistree) -> str:
    if rendu.rappel_parti:
        return "Fiche complète. Le rappel disparaît."
    if lue.a_completer:
        return f"Enregistré. Il manque encore {enumerer(manque(lue.fiche))}."
    return "Modifications enregistrées."


def _choix(valeurs: Sequence[str], textes: Sequence[str]) -> list[Reponse]:
    return [
        {"valeur": valeur, "texte": texte} for valeur, texte in zip(valeurs, textes, strict=True)
    ]


def _pas_enregistree(rendu: Connue | Refusee) -> Reponse:
    if isinstance(rendu, Refusee):
        return refus(rendu)
    return {"etat": "connue", **alerte(rendu)}
