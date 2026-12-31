"""Ce que l'écran demande, et les phrases toutes prêtes qu'il affiche."""

from sillage.entreprises.cas_usage.importation import Rangement
from sillage.entreprises.interface.fiche import PontDeLaFiche
from sillage.entreprises.interface.importation import Fichiers, PontDeLImport
from sillage.entreprises.interface.liste import PontDeLaListe
from sillage.entreprises.interface.saisie import PontDeLaSaisie
from sillage.socle.horloge import Horloge
from sillage.socle.pont import Action
from sillage.socle.windows import Windows


def actions(
    fiches: Rangement,
    liste: PontDeLaListe,
    fichiers: Fichiers,
    windows: Windows,
    aujourd_hui: Horloge,
) -> dict[str, Action]:
    """Tout ce que les écrans du module peuvent demander."""
    return {
        **liste.actions(),
        **PontDeLaFiche(fiches, windows, aujourd_hui).actions(),
        **PontDeLaSaisie(fiches, liste, aujourd_hui).actions(),
        **PontDeLImport(fiches, fichiers, windows, aujourd_hui).actions(),
    }
