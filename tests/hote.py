"""Lance Sillage pour un test, et lui transmet les ordres reçus ligne par ligne.

python tests/hote.py <dossier> [--sombre]     la vraie fenêtre, pilotée par le test
                                 [--sans-explorateur]  aucun dossier ne s'ouvre
                                 [--panne-au-depart]   la liste se perd avant le premier écran
python tests/hote.py <dossier> --en-boucle    sans fenêtre : enregistre jusqu'à être tué
"""

import importlib
import json
import sqlite3
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol, cast

import webview

from sillage import demarrage
from sillage.socle import fenetre as cadre
from sillage.socle.pont import Pont
from sillage.socle.windows import Windows

SORTIE = sys.stdout
RESEAU = {"socket.connect", "socket.bind", "socket.getaddrinfo", "socket.sendto"}
CONNEXIONS: list[str] = []


class WindowsDuTest(Windows):
    """Le vrai Windows, sauf ce que le test choisit : le thème, et un explorateur en panne."""

    def en_sombre(self) -> bool:
        return "--sombre" in sys.argv

    def ouvrir_dossier(self, dossier: Path) -> None:
        if "--sans-explorateur" in sys.argv:
            raise OSError
        super().ouvrir_dossier(dossier)


class Tache(Protocol):
    """Une tâche de WebView2, une fois finie."""

    IsFaulted: bool
    Exception: object
    Result: str


def perdre_la_liste(dossier: Path) -> None:
    """La base tombe en panne une fois Sillage prêt, juste avant que sa fenêtre s'ouvre."""
    ouvrir = cadre.ouvrir

    def ouvrir_trop_tard(
        pont: Pont, theme: str, lieu: Path, suite: Callable[[webview.Window], None]
    ) -> None:
        base = sqlite3.connect(dossier / "sillage.db", autocommit=True)
        base.execute("ALTER TABLE entreprise RENAME TO ailleurs")
        base.close()
        ouvrir(pont, theme, lieu, suite)

    vars(cadre)["ouvrir"] = ouvrir_trop_tard


def surveiller(evenement: str, details: tuple[Any, ...]) -> None:
    """Note toute connexion que le programme Python ouvre ou attend."""
    if evenement in RESEAU:
        CONNEXIONS.append(f"{evenement} {details[1:]}")


def repondre(valeur: object) -> None:
    SORTIE.write(json.dumps(valeur) + "\n")
    SORTIE.flush()


def outil(fenetre: webview.Window, methode: str, reglages: dict[str, object]) -> object:
    """Appelle les outils de WebView2 depuis le fil de la fenêtre, puis attend la réponse."""
    systeme = importlib.import_module("System")
    taches = importlib.import_module("System.Threading.Tasks")
    vue = vars(fenetre)["native"].browser.webview
    fini = threading.Event()
    recu: list[object] = []

    def recevoir(tache: Tache) -> None:
        recu.append(str(tache.Exception) if tache.IsFaulted else json.loads(tache.Result or "{}"))
        fini.set()

    def appeler() -> object:
        tache = vue.CoreWebView2.CallDevToolsProtocolMethodAsync(methode, json.dumps(reglages))
        suite = systeme.Action[taches.Task[systeme.String]](recevoir)
        return cast(object, tache.ContinueWith(suite))

    vue.Invoke(systeme.Func[systeme.Object](appeler))
    fini.wait(20)
    return recu[0] if recu else "sans réponse"


def piloter(fenetre: webview.Window) -> None:
    fenetre.events.loaded.wait(30)
    repondre("prête")
    for ligne in sys.stdin:
        nom, *valeurs = json.loads(ligne)
        match nom:
            case "js":
                repondre(fenetre.evaluate_js(valeurs[0]))
            case "outil":
                repondre(outil(fenetre, *valeurs))
            case "réduire":
                fenetre.minimize()
                repondre(None)
            case "réduite":
                repondre(int(vars(fenetre)["native"].WindowState.value__) == 1)
            case "connexions":
                repondre(CONNEXIONS)
            case "fermer":
                repondre(None)
                fenetre.destroy()
                return


def enregistrer_en_boucle(dossier: Path) -> None:
    sillage = demarrage.preparer(dossier, WindowsDuTest())
    depart = len(sillage.pont.demander({"action": "ouvrir"})["page"]["noms"])
    for numero in range(depart, depart + 100_000):
        nom = f"Société Exemple {numero}"
        reponse = sillage.pont.demander({"action": "enregistrer", "nom": nom, "autre": False})
        repondre([nom, reponse["etat"]])


if __name__ == "__main__":
    sys.stdout = sys.stderr
    sys.addaudithook(surveiller)
    if "--en-boucle" in sys.argv:
        enregistrer_en_boucle(Path(sys.argv[1]))
    else:
        if "--panne-au-depart" in sys.argv:
            perdre_la_liste(Path(sys.argv[1]))
        sys.exit(demarrage.principal([sys.argv[1]], WindowsDuTest(), quand_ouverte=piloter))
