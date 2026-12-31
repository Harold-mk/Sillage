"""Le démarrage : réunit la base, les modules et la fenêtre. Lancé par le raccourci."""

import sqlite3
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import webview

from sillage.entreprises import interface
from sillage.entreprises.adaptateurs import EntreprisesSqlite
from sillage.socle import base, fenetre
from sillage.socle.apparence import Apparence
from sillage.socle.journal import Fait, Journal
from sillage.socle.pont import Action, Pont
from sillage.socle.windows import SignalDeRetour, Windows, ramener_devant, se_presenter

SANS_WEBVIEW2 = (
    "Il manque WebView2, le composant de Microsoft qui affiche les pages de Sillage.\n"
    "Tes données n’ont pas été touchées.\n\n"
    "Installe-le depuis cette adresse, puis rouvre Sillage :\n"
    "https://go.microsoft.com/fwlink/p/?LinkId=2124703"
)
ILLISIBLES = {
    "genre": "erreur",
    "titre": "Sillage ne peut pas lire tes données.",
    "sous": "Rien n’a été modifié.",
    "haut": "Ton fichier est intact",
    "phrase": "Regarde dans son dossier",
    "texte": "Garde ce fichier : ne le supprime pas et ne le renomme pas.",
    "bouton": "Ouvrir le dossier",
}
PLUS_RECENTES = {
    "genre": "erreur",
    "titre": "Tes données viennent d’une version plus récente de Sillage.",
    "sous": "",
    "haut": "Rien n’a été modifié",
    "phrase": "Ouvre la dernière version",
    "texte": "Celle-ci est trop ancienne pour lire tes données sans risque.",
    "bouton": None,
}


@dataclass(frozen=True)
class Sillage:
    """L'application sans sa fenêtre : le pont répond à l'écran."""

    pont: Pont
    apparence: Apparence
    base: sqlite3.Connection | None
    journal: Journal

    def fermer(self) -> None:
        if self.base is not None:
            self.base.close()
        self.journal.close()


def preparer(dossier: Path, windows: Windows) -> Sillage:
    """Ouvre les données. Si elles se refusent, il ne reste que l'écran qui l'explique."""
    dossier.mkdir(parents=True, exist_ok=True)
    journal = Journal(dossier / "journal.txt")
    connexion, refus = _ouvrir_la_base(dossier / "sillage.db", journal)
    apparence = Apparence(connexion, windows.en_sombre(), journal)

    def ouvrir_dossier() -> dict[str, Any]:
        windows.ouvrir_dossier(dossier)
        return {}

    actions = {
        "changer_theme": Action(apparence.changer, {}),
        "ouvrir_dossier": Action(ouvrir_dossier, {}),
    }
    entreprises = EntreprisesSqlite(connexion, journal) if connexion else None
    if entreprises:
        actions |= interface.actions(entreprises)

    def ouvrir() -> dict[str, Any]:
        page = interface.page(entreprises) if entreprises else refus
        return {"theme": apparence.theme, "page": page}

    actions["ouvrir"] = Action(ouvrir, {})
    return Sillage(Pont(actions, journal), apparence, connexion, journal)


def _ouvrir_la_base(
    fichier: Path, journal: Journal
) -> tuple[sqlite3.Connection | None, dict[str, Any]]:
    """La base, ou ce que l'écran doit dire si elle se refuse."""
    try:
        connexion = base.ouvrir(fichier)
    except base.DonneesIllisiblesError as erreur:
        journal.noter(Fait.DONNEES_REFUSEES, erreur=erreur)
        return None, ILLISIBLES
    except base.VersionPlusRecenteError as erreur:
        journal.noter(Fait.DONNEES_REFUSEES, erreur=erreur)
        return None, PLUS_RECENTES
    journal.noter(Fait.OUVERTURE)
    return connexion, {}


def principal(
    arguments: list[str],
    windows: Windows,
    quand_ouverte: Callable[[webview.Window], None] = lambda _: None,
) -> int:
    """Ouvre la fenêtre sur le dossier donné, et rend la main quand elle se ferme."""
    if not windows.webview2_present():
        windows.dire("Sillage", SANS_WEBVIEW2)
        return 1
    dossier = Path(arguments[0])
    signal = SignalDeRetour(dossier)
    if signal.deja_ouvert:
        signal.prevenir()
        return 0

    def au_depart(ouverte: webview.Window) -> None:
        signal.ecouter(lambda: ramener_devant(fenetre.poignee(ouverte)))
        quand_ouverte(ouverte)

    se_presenter()
    sillage = preparer(dossier, windows)
    try:
        fenetre.ouvrir(sillage.pont, sillage.apparence.theme, dossier, au_depart)
    finally:
        sillage.fermer()
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:], Windows()))
