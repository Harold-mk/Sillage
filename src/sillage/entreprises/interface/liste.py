"""La page de la liste : ses lignes, ses filtres, ses pages, et ce qui reste à compléter."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from sillage.commun.pages import Decoupe, numeros
from sillage.commun.phrases import compter, enumerer, jour_court, majuscule, minuscule, nombre
from sillage.entreprises.cas_usage.domaines import Domaines, modifier_domaines
from sillage.entreprises.cas_usage.fiche import Refusee
from sillage.entreprises.cas_usage.liste import Liste, Vue, lister, page_de
from sillage.entreprises.interface.reponses import Reponse, refus
from sillage.entreprises.regles.fiche import SOURCES, TAILLES, TYPES
from sillage.entreprises.regles.liste import Criteres, Entreprise, filtre
from sillage.socle.horloge import Horloge
from sillage.socle.pont import Action

A_COMPLETER_AU_PLUS = 3  # au-delà, « Voir les 5 »


@dataclass(frozen=True)
class PontDeLaListe:
    """Ce que la page de la liste peut demander."""

    liste: Liste
    rangement: Domaines
    aujourd_hui: Horloge

    def page(self) -> Reponse:
        """Celle de l'ouverture : la première, sans filtre."""
        return self._page(Criteres(), 1)

    def _page(self, criteres: Criteres, page: int) -> Reponse:
        return page_liste(lister(self.liste, criteres, page), self.aujourd_hui())

    def page_avec(self, numero: int) -> Reponse:
        """La page où se trouve cette entreprise, qui vient d'être ajoutée."""
        return page_liste(page_de(self.liste, numero), self.aujourd_hui())

    def lister(
        self,
        recherche: str,
        tailles: list[str],
        types: list[str],
        domaines: list[int],
        sources: list[str],
        a_completer: bool,
        page: int,
    ) -> Reponse:
        groupes = tuple(tailles), tuple(types), tuple(domaines), tuple(sources)
        return {"page": self._page(Criteres(recherche, *groupes, a_completer), page)}

    def modifier_domaines(self, numeros: list[int], noms: list[str], nouveau: str) -> Reponse:
        """Tout d'un coup, sur « Terminé »."""
        gardes = dict(zip(numeros, noms, strict=True))
        rendu = modifier_domaines(self.rangement, gardes, nouveau)
        return refus(rendu) if isinstance(rendu, Refusee) else {"etat": "enregistree"}

    def actions(self) -> dict[str, Action]:
        criteres: dict[str, type] = {
            "recherche": str,
            "tailles": list,
            "types": list,
            "domaines": list,
            "sources": list,
            "a_completer": bool,
            "page": int,
        }
        domaines: dict[str, type] = {"numeros": list, "noms": list, "nouveau": str}
        return {
            "lister": Action(self.lister, criteres),
            "modifier_domaines": Action(self.modifier_domaines, domaines),
        }


def page_liste(vue: Vue, aujourd_hui: date) -> Reponse:
    titre, suite, sous = _titres(vue)
    return {
        "genre": "liste",
        "titre": titre,
        "suite": suite,
        "sous": sous,
        "vide": vue.total == 0,
        "noms": [entreprise.nom for entreprise in vue.entreprises],
        "numeros": [entreprise.numero for entreprise in vue.entreprises],
        "details": [_details(entreprise) for entreprise in vue.entreprises],
        "pages": pages(vue.decoupe, vue.trouvees),
        "filtres": _filtres(vue),
        "actifs": _actifs(vue),
        "voir": _voir(vue.trouvees),
        "a_completer": _a_completer(vue, aujourd_hui),
        "archivees": _archivees(vue, aujourd_hui),
        "domaines": [vars(domaine) for domaine in vue.domaines],
        "criteres": {**vars(vue.criteres), "page": vue.decoupe.courante},
    }


def pages(decoupe: Decoupe, combien: int) -> Reponse | None:
    """« 1 à 10 sur 12 » et les pages à proposer. Rien si tout tient sur une page."""
    if decoupe.derniere == 1:
        return None
    debut, fin, tout = (nombre(n) for n in (decoupe.debut + 1, decoupe.fin, combien))
    return {
        "ici": f"{debut} à {fin} sur {tout}",
        "courante": decoupe.courante,
        "derniere": decoupe.derniere,
        "numeros": numeros(decoupe.courante, decoupe.derniere),
    }


def _titres(vue: Vue) -> tuple[str, str, str]:
    alphabetique = "Par ordre alphabétique"
    if not vue.total:
        sous = "C’est ici que tu ranges celles qui t’intéressent, avant même de candidater."
        return "Entreprises.", "Ta liste est vide.", sous
    if not vue.trouvees:
        return "Aucun résultat.", "", f"Sur {compter(vue.total, 'entreprise')} enregistrées"
    trouvees = compter(vue.trouvees, "entreprise")
    if filtre(vue.criteres):
        return trouvees, f"sur {nombre(vue.total)}.", alphabetique
    reste = len(vue.a_completer)
    return f"{trouvees}.", f"{nombre(reste)} à compléter." if reste else "", alphabetique


def _details(entreprise: Entreprise) -> Reponse:
    genre = majuscule(entreprise.type) or ("À compléter" if entreprise.a_completer else "")
    return {
        "type": genre,
        "domaine": _domaines(entreprise),
        "contact": entreprise.contact,
        "a_completer": entreprise.a_completer,
    }


def _domaines(entreprise: Entreprise) -> str:
    """« Conseil et numérique »."""
    return majuscule(enumerer([minuscule(domaine.nom) for domaine in entreprise.domaines]))


def _filtres(vue: Vue) -> list[Reponse]:
    choisis = vue.criteres
    groupes: list[tuple[str, str, Sequence[tuple[str | int, str]], Sequence[str | int]]] = [
        ("tailles", "Taille", [(t, majuscule(t)) for t in TAILLES], choisis.tailles),
        ("types", "Type", [(t, majuscule(t)) for t in TYPES], choisis.types),
        ("domaines", "Domaine", [(d.numero, d.nom) for d in vue.domaines], choisis.domaines),
        ("sources", "Source", [(s, majuscule(s)) for s in SOURCES], choisis.sources),
    ]
    return [
        {
            "cle": cle,
            "titre": titre,
            "options": [
                {"valeur": valeur, "texte": texte, "choisie": valeur in actuels}
                for valeur, texte in options
            ],
        }
        for cle, titre, options, actuels in groupes
    ]


def _actifs(vue: Vue) -> list[Reponse]:
    """Chaque filtre posé, à retirer d'un clic."""
    a_completer = {"cle": "a_completer", "valeur": "", "texte": "À compléter"}
    return [a_completer] * vue.criteres.a_completer + [
        {"cle": groupe["cle"], "valeur": option["valeur"], "texte": option["texte"]}
        for groupe in _filtres(vue)
        for option in groupe["options"]
        if option["choisie"]
    ]


def _voir(combien: int) -> str:
    if combien > 1:
        return f"Voir les {nombre(combien)}"
    return "Voir l’entreprise" if combien else "Fermer"


def _a_completer(vue: Vue, aujourd_hui: date) -> Reponse | None:
    """ENT-10. Absent pendant une recherche, et quand la liste ne montre déjà que ces fiches."""
    combien = len(vue.a_completer)
    if not combien or vue.criteres.recherche.strip() or vue.criteres.a_completer:
        return None
    return {
        "nombre": compter(combien, "fiche"),
        "toutes": f"Voir les {nombre(combien)}" if combien > A_COMPLETER_AU_PLUS else None,
        "fiches": [
            {
                "numero": entreprise.numero,
                "nom": entreprise.nom,
                "ajout": f"Importée le {jour_court(entreprise.importee_le, aujourd_hui)}"
                if entreprise.importee_le
                else "",
            }
            for entreprise in vue.a_completer[:A_COMPLETER_AU_PLUS]
        ],
    }


def _archivees(vue: Vue, aujourd_hui: date) -> Reponse | None:
    if not vue.archivees or filtre(vue.criteres):
        return None
    return {
        "titre": compter(len(vue.archivees), "archivée"),
        "fiches": [
            {
                "numero": entreprise.numero,
                "nom": entreprise.nom,
                "type": majuscule(entreprise.type),
                "domaine": _domaines(entreprise),
                "le": f"Archivée le {jour_court(entreprise.archivee_le, aujourd_hui)}"
                if entreprise.archivee_le
                else "",
            }
            for entreprise in vue.archivees
        ],
    }
