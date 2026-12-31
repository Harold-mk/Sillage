"""La fenêtre de Sillage, tenue par pywebview : une seule page, sans serveur ni connexion."""

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Protocol, cast

import webview

from sillage.socle.pont import Pont, Reponse

PAGE = Path(__file__).resolve().parents[3] / "ecrans" / "dist" / "index.html"
ICONE = Path(__file__).parent / "icone" / "sillage.ico"
FOND = {"clair": "#ebece9", "sombre": "#191a17"}  # le temps que la page s'affiche


class PageAbsenteError(Exception):
    """La page n'a rien pu afficher : la fenêtre s'est fermée seule."""


class Porte:
    """Ce que la page peut appeler. Tant qu'elle n'a rien affiché, un échec ferme la fenêtre."""

    def __init__(self, pont: Pont, abandonner: Callable[[], None]) -> None:
        self._pont = pont
        self._abandonner = abandonner
        self._affichee = False

    def demander(self, message: object) -> Reponse:
        try:
            reponse = self._pont.demander(message)
        except Exception:
            if not self._affichee:
                self._abandonner()
            raise
        self._affichee = True
        return reponse


class Demarrage(Protocol):
    """Ce que WebView2 dit de son démarrage."""

    IsSuccess: bool


def ouvrir(
    pont: Pont, theme: str, dossier: Path, quand_ouverte: Callable[[webview.Window], None]
) -> None:
    """Rend la main quand la fenêtre se ferme. Une fenêtre sans page se ferme seule (exemple 21)."""
    perdue = threading.Event()

    def abandonner() -> None:
        perdue.set()
        fenetre.destroy()

    def brancher() -> None:
        vue = vars(fenetre)["native"].browser.webview

        def regler(_: object, demarrage: Demarrage) -> None:
            if demarrage.IsSuccess:
                # Sillage n'ouvre aucune adresse : Microsoft n'a rien à contrôler (SEC-02).
                vue.CoreWebView2.Settings.IsReputationCheckingRequired = False
            else:
                # Fermer attend que la fenêtre soit montrée, et c'est ce fil-ci qui la montre.
                threading.Thread(target=abandonner).start()

        vue.CoreWebView2InitializationCompleted += regler
        vue.EnsureCoreWebView2Async(None)  # un échec déjà annoncé se redit ; sinon, sans effet

    webview.settings["ALLOW_FILE_URLS"] = False
    creee = webview.create_window(
        "Sillage",
        html=PAGE.read_text(encoding="utf-8"),
        js_api=Porte(pont, abandonner),
        width=1440,
        height=900,
        min_size=(1120, 640),
        background_color=FOND[theme],
        text_select=True,
    )
    fenetre = cast(webview.Window, creee)
    fenetre.events.before_show += brancher
    webview.start(
        quand_ouverte,
        (fenetre,),
        gui="edgechromium",
        private_mode=True,
        storage_path=str(dossier / "fenetre"),
        icon=str(ICONE),
    )
    if perdue.is_set():
        raise PageAbsenteError


def poignee(fenetre: webview.Window) -> int:
    """Le numéro que Windows donne à cette fenêtre, une fois qu'elle est affichée."""
    fenetre.events.shown.wait()
    return int(vars(fenetre)["native"].Handle.ToInt64())
