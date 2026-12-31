"""Ce que l'écran demande, et les phrases toutes prêtes qu'il affiche."""

from sillage.entreprises.cas_usage.fiche import Fiches
from sillage.entreprises.interface.fiche import PontDeLaFiche
from sillage.entreprises.interface.liste import PontDeLaListe
from sillage.entreprises.interface.saisie import PontDeLaSaisie
from sillage.socle.horloge import Horloge
from sillage.socle.pont import Action
from sillage.socle.windows import Windows


def actions(
    fiches: Fiches, liste: PontDeLaListe, windows: Windows, aujourd_hui: Horloge
) -> dict[str, Action]:
    """Tout ce que les écrans du module peuvent demander."""
    return {
        **liste.actions(),
        **PontDeLaFiche(fiches, windows, aujourd_hui).actions(),
        **PontDeLaSaisie(fiches, liste, aujourd_hui).actions(),
    }
