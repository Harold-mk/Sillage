"""Ce que l'écran demande, et les phrases toutes prêtes qu'il affiche."""

from sillage.entreprises.cas_usage.fiche import Fiches
from sillage.entreprises.cas_usage.liste import Liste
from sillage.entreprises.interface import liste
from sillage.entreprises.interface.fiche import PontDeLaFiche
from sillage.entreprises.interface.reponses import Reponse
from sillage.entreprises.interface.saisie import PontDeLaSaisie
from sillage.socle.horloge import Horloge
from sillage.socle.pont import Action
from sillage.socle.windows import Windows


def actions(
    fiches: Fiches, entreprises: Liste, windows: Windows, aujourd_hui: Horloge
) -> dict[str, Action]:
    """Tout ce que les écrans du module peuvent demander."""
    return {
        **PontDeLaFiche(fiches, windows, aujourd_hui).actions(),
        **PontDeLaSaisie(fiches, entreprises, aujourd_hui).actions(),
    }


def page(entreprises: Liste) -> Reponse:
    """La page affichée à l'ouverture de Sillage."""
    return liste.page(entreprises)
