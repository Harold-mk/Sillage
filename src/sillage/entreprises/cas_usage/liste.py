"""Lister, chercher et filtrer ses entreprises (ENT-03), et celles à compléter (ENT-10)."""

from dataclasses import dataclass, replace
from datetime import date
from typing import Protocol

from sillage.commun.noms import sans_accent
from sillage.commun.pages import PAR_PAGE, Decoupe, decouper
from sillage.entreprises.regles.liste import Criteres, Domaine, Entreprise, correspond


class Liste(Protocol):
    """Là où la liste est rangée."""

    def toutes(self) -> list[Entreprise]: ...

    def domaines(self) -> list[Domaine]: ...


@dataclass(frozen=True)
class Vue:
    """Une page de la liste, et ce qui l'entoure."""

    criteres: Criteres
    entreprises: list[Entreprise]  # celles de cette page
    trouvees: int
    total: int
    decoupe: Decoupe
    a_completer: list[Entreprise]  # les dernières importées d'abord
    archivees: list[Entreprise]
    domaines: list[Domaine]


def lister(liste: Liste, criteres: Criteres, page: int = 1) -> Vue:
    domaines = liste.domaines()
    existants = {domaine.numero for domaine in domaines}
    # Un domaine supprimé pendant qu'il filtrait la liste ne la vide pas pour toujours.
    utiles = tuple(numero for numero in criteres.domaines if numero in existants)
    criteres = replace(criteres, domaines=utiles)
    toutes = _par_nom(liste.toutes())
    actives = [entreprise for entreprise in toutes if entreprise.archivee_le is None]
    trouvees = [entreprise for entreprise in actives if correspond(entreprise, criteres)]
    decoupe = decouper(len(trouvees), page)
    return Vue(
        criteres,
        trouvees[decoupe.debut : decoupe.fin],
        len(trouvees),
        len(actives),
        decoupe,
        sorted((e for e in actives if e.a_completer), key=_importation, reverse=True),
        [entreprise for entreprise in toutes if entreprise.archivee_le is not None],
        domaines,
    )


def page_de(liste: Liste, numero: int) -> Vue:
    """La page, sans aucun filtre, où se trouve cette entreprise."""
    actives = [e.numero for e in _par_nom(liste.toutes()) if e.archivee_le is None]
    return lister(liste, Criteres(), actives.index(numero) // PAR_PAGE + 1)


def _par_nom(entreprises: list[Entreprise]) -> list[Entreprise]:
    return sorted(entreprises, key=lambda e: (sans_accent(e.nom), e.numero))


def _importation(entreprise: Entreprise) -> tuple[date, int]:
    return entreprise.importee_le or date.min, entreprise.numero
