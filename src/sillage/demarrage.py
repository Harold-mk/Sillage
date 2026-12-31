"""Le démarrage : réunit la base, les modules et la fenêtre. Lancé par le raccourci."""

import sqlite3
import sys
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import webview

from sillage.entreprises import interface
from sillage.entreprises.adaptateurs.fiches import FichesSqlite
from sillage.entreprises.adaptateurs.lecture import LectureEnCours
from sillage.entreprises.adaptateurs.liste import ListeSqlite
from sillage.entreprises.adaptateurs.modele import ecrire_modele
from sillage.entreprises.interface.importation import Fichiers
from sillage.entreprises.interface.liste import PontDeLaListe
from sillage.socle import base, fenetre
from sillage.socle.apparence import Apparence
from sillage.socle.horloge import Horloge, aujourd_hui
from sillage.socle.journal import Fait, Journal
from sillage.socle.pont import Action, Pont
from sillage.socle.windows import SignalDeRetour, Windows, ramener_devant, se_presenter

SANS_WEBVIEW2 = (
    "Il manque WebView2, le composant de Microsoft qui affiche les pages de Sillage.\n"
    "Tes données n’ont pas été touchées.\n\n"
    "Installe-le depuis cette adresse, puis rouvre Sillage :\n"
    "https://go.microsoft.com/fwlink/p/?LinkId=2124703"
)
CREATION_REFUSEE = (
    "Sillage n’a pas pu créer ton fichier de données : ton PC refuse l’écriture.\n\n"
    "Vérifie l’espace libre, puis rouvre Sillage."
)
PAS_OUVERT = (
    "Sillage n’a pas pu s’ouvrir : problème imprévu.\n"
    "Tes données n’ont pas été modifiées.\n\n"
    "Rouvre-le. Si cela recommence, ne supprime rien dans son dossier."
)
AFFICHAGE_ARRETE = (
    "L’affichage de Sillage s’est arrêté.\nCe que tu avais enregistré est gardé.\n\nRouvre Sillage."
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


class ArretError(Exception):
    """Sillage ne peut pas continuer. Son texte est le message que Windows affiche."""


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


def preparer(dossier: Path, windows: Windows, horloge: Horloge = aujourd_hui) -> Sillage:
    """Ouvre les données. Si elles se refusent, il ne reste que l'écran qui l'explique."""
    dossier.mkdir(parents=True, exist_ok=True)
    journal = Journal(dossier / "journal.txt")
    connexion: sqlite3.Connection | None = None
    try:
        connexion, refus = _ouvrir_la_base(dossier / "sillage.db", journal)
        return _assembler(dossier, windows, horloge, connexion, refus, journal)
    except Exception as erreur:
        journal.noter(Fait.ERREUR_IMPREVUE, erreur=erreur)
        if connexion is not None:
            connexion.close()
        journal.close()
        raise


def _assembler(
    dossier: Path,
    windows: Windows,
    horloge: Horloge,
    connexion: sqlite3.Connection | None,
    refus: dict[str, Any],
    journal: Journal,
) -> Sillage:
    """Branche les modules sur le pont."""
    apparence = Apparence(connexion, windows.en_sombre(), journal)

    def ouvrir_dossier() -> dict[str, Any]:
        windows.ouvrir_dossier(dossier)
        return {}

    actions = {
        "changer_theme": Action(apparence.changer, {}),
        "ouvrir_dossier": Action(ouvrir_dossier, {}),
    }
    liste: PontDeLaListe | None = None
    if connexion:
        rangement = ListeSqlite(connexion, journal)
        liste = PontDeLaListe(rangement, rangement, horloge)
        fiches = FichesSqlite(connexion, journal)
        fichiers = Fichiers(lambda fichier: LectureEnCours(fichier, journal), ecrire_modele)
        actions |= interface.actions(fiches, liste, fichiers, windows, horloge)

    def ouvrir() -> dict[str, Any]:
        page = liste.page() if liste else refus
        return {"theme": apparence.theme, "page": page}

    ouvrir()  # une liste illisible se découvre ici, et non devant une fenêtre vide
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
    try:
        _ouvrir_une_seule_fois(Path(arguments[0]), windows, quand_ouverte)
    except ArretError as arret:
        windows.dire("Sillage", str(arret))
        return 1
    return 0


def _ouvrir_une_seule_fois(
    dossier: Path, windows: Windows, quand_ouverte: Callable[[webview.Window], None]
) -> None:
    """La fenêtre déjà ouverte revient devant. Si elle se ferme, une nouvelle prend sa place."""
    signal = SignalDeRetour(dossier)

    def au_depart(ouverte: webview.Window) -> None:
        def revenir() -> bool:
            if ouverte.events.closed.is_set():
                return False
            ramener_devant(fenetre.poignee(ouverte))
            return True

        signal.ecouter(revenir)
        quand_ouverte(ouverte)

    try:
        if not signal.prendre_la_place():
            return
    except TimeoutError as erreur:
        with closing(Journal(dossier / "journal.txt")) as journal:
            journal.noter(Fait.ERREUR_IMPREVUE, erreur=erreur)
        raise ArretError(PAS_OUVERT) from erreur
    se_presenter()
    try:
        _montrer(dossier, windows, au_depart)
    finally:
        signal.rendre_la_place()


def _montrer(dossier: Path, windows: Windows, au_depart: Callable[[webview.Window], None]) -> None:
    """Prépare Sillage, puis tient sa fenêtre jusqu'à sa fermeture."""
    try:
        sillage = preparer(dossier, windows)
    except Exception as erreur:
        refusee = base.creation_refusee(dossier / "sillage.db", erreur)
        raise ArretError(CREATION_REFUSEE if refusee else PAS_OUVERT) from erreur
    try:
        fenetre.ouvrir(sillage.pont, sillage.apparence.theme, dossier, au_depart)
    except Exception as erreur:
        sillage.journal.noter(Fait.ERREUR_IMPREVUE, erreur=erreur)
        arretee = isinstance(erreur, fenetre.AffichageArreteError)
        raise ArretError(AFFICHAGE_ARRETE if arretee else PAS_OUVERT) from erreur
    finally:
        sillage.fermer()


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:], Windows()))
