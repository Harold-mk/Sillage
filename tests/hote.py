"""Lance Sillage pour un test, et lui transmet les ordres reçus ligne par ligne.

python tests/hote.py <dossier> [--sombre]     la vraie fenêtre, pilotée par le test
                                 [--sans-explorateur]  aucun dossier ne s'ouvre
                                 [--panne-au-depart]   la liste se perd avant le premier écran
                                 [--fermee-apres 0.2]  la croix, 0,2 s après l'apparition
                                 [--webview2 "..."]    des options de plus pour WebView2
python tests/hote.py <dossier> --en-boucle    sans fenêtre : enregistre jusqu'à être tué
"""

import importlib
import json
import sqlite3
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol, cast

import webview

from sillage import demarrage
from sillage.socle import fenetre as cadre
from sillage.socle.pont import Pont
from sillage.socle.windows import Windows, bureau

SORTIE = sys.stdout
RESEAU = {"socket.connect", "socket.bind", "socket.getaddrinfo", "socket.sendto"}
CONNEXIONS: list[str] = []
FERMER = 0x10  # WM_CLOSE, ce que la croix envoie à la fenêtre


class WindowsDuTest(Windows):
    """Le vrai Windows, sauf ce que le test choisit : le thème, et un explorateur en panne."""

    def dire(self, titre: str, texte: str) -> None:
        repondre(f"{titre}\n{texte}")

    def en_sombre(self) -> bool:
        return "--sombre" in sys.argv

    def ouvrir_dossier(self, dossier: Path) -> None:
        if "--sans-explorateur" in sys.argv:
            raise OSError
        super().ouvrir_dossier(dossier)


class WebView2(Protocol):
    """Le composant d'affichage de Microsoft."""

    CoreWebView2: Any
    CreationProperties: Any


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


def donner_a_webview2(options: str) -> None:
    """Par le code : dans un programme administrateur, WebView2 ignore ses variables."""
    edge = importlib.import_module("webview.platforms.edgechromium")
    normal = edge.WebView2

    def demarrer(vue: WebView2, environnement: object) -> object:
        if options not in vue.CreationProperties.AdditionalBrowserArguments:
            vue.CreationProperties.AdditionalBrowserArguments += f" {options}"
        return cast(object, normal.EnsureCoreWebView2Async(vue, environnement))

    vars(edge)["WebView2"] = type("AvecOptions", (normal,), {"EnsureCoreWebView2Async": demarrer})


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


def lire_webview2(fenetre: webview.Window, lire: Callable[[Any], object]) -> object:
    """WebView2 ne répond qu'au fil de la fenêtre."""
    systeme = importlib.import_module("System")
    vue = vars(fenetre)["native"].browser.webview
    lus: list[object] = []
    vue.Invoke(systeme.Action(lambda: lus.append(lire(vue))))
    return lus[0]


def reglages(vue: WebView2) -> object:
    """Ce que la fenêtre ouverte laisse vraiment faire à sa page."""
    coeur = vue.CoreWebView2
    demarrage = str(vue.CreationProperties.AdditionalBrowserArguments)
    return {
        "adresses contrôlées par Microsoft": bool(coeur.Settings.IsReputationCheckingRequired),
        "navigation gardée sur le disque": not coeur.Profile.IsInPrivateModeEnabled,
        "fichiers du PC lisibles": "allow-file-access" in demarrage,
    }


def programmes(vue: WebView2) -> object:
    """Le numéro de chaque programme que WebView2 a lancé pour cette fenêtre."""
    lances = vue.CoreWebView2.Environment.GetProcessInfos()
    return {str(lance.Kind): int(lance.ProcessId) for lance in lances}


def fermer_apres(fenetre: webview.Window) -> None:
    numero = cadre.poignee(fenetre)
    time.sleep(float(sys.argv[sys.argv.index("--fermee-apres") + 1]))
    bureau.PostMessageW(numero, FERMER, 0, 0)


def piloter(fenetre: webview.Window) -> None:
    while not fenetre.events.loaded.wait(0.1):
        if fenetre.events.closed.is_set():
            return

    def lire(code: str) -> object:
        return fenetre.evaluate_js(code)

    def commander(methode: str, reglages: dict[str, object]) -> object:
        return outil(fenetre, methode, reglages)

    def retrecir() -> dict[str, list[int]]:
        fenetre.resize(300, 200)
        echelle = vars(fenetre)["native"]._scale
        return {
            "demandée": list(fenetre.min_size),
            "obtenue": [fenetre.width, fenetre.height],
            # Windows ramène un minimum trop grand à la taille de l'écran, moins 2.
            "au plus": [int((bureau.GetSystemMetrics(sens) - 2) / echelle) for sens in (0, 1)],
        }

    ordres: dict[str, Callable[..., object]] = {
        "js": lire,
        "outil": commander,
        "réglages": lambda: lire_webview2(fenetre, reglages),
        "programmes": lambda: lire_webview2(fenetre, programmes),
        "réduire": fenetre.minimize,
        "réduite": lambda: int(vars(fenetre)["native"].WindowState.value__) == 1,
        "rétrécir": retrecir,
        "connexions": lambda: CONNEXIONS,
    }
    repondre("prête")
    for ligne in sys.stdin:
        nom, *valeurs = json.loads(ligne)
        if nom == "fermer":
            repondre(None)
            fenetre.destroy()
            return
        repondre(ordres[nom](*valeurs))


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
        if "--webview2" in sys.argv:
            donner_a_webview2(sys.argv[sys.argv.index("--webview2") + 1])
        suite = fermer_apres if "--fermee-apres" in sys.argv else piloter
        sys.exit(demarrage.principal([sys.argv[1]], WindowsDuTest(), quand_ouverte=suite))
