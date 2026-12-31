"""La fenêtre de Sillage, tenue par pywebview : une seule page, sans serveur ni connexion."""

import threading
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Protocol, cast

import webview

from sillage.socle.pont import Pont, Reponse

PAGE = Path(__file__).resolve().parents[3] / "ecrans" / "dist" / "index.html"
ICONE = Path(__file__).parent / "icone" / "sillage.ico"
FOND = {"clair": "#ebece9", "sombre": "#191a17"}  # le temps que la page s'affiche
CSV = ("Fichier CSV (*.csv)", "Tous les fichiers (*.*)")
DEPOT = '"FilesDropped"'  # le mot que pywebview réserve à un dépôt
DEPOSES: list[Path] = []  # les fichiers lâchés sur la page, tant que personne ne les demande
PROGRAMMES_VITAUX = {"BrowserProcessExited", "RenderProcessExited"}  # WebView2 relance les autres


class PageAbsenteError(Exception):
    """La page n'a rien pu afficher : la fenêtre s'est fermée seule."""


class AffichageArreteError(Exception):
    """WebView2 s'est arrêté devant l'utilisateur : la fenêtre s'est fermée seule."""


class Porte:
    """Ce que la page peut appeler. Tant qu'elle n'a rien affiché, un échec ferme la fenêtre."""

    def __init__(
        self, pont: Pont, affichee: threading.Event, abandonner: Callable[[], None]
    ) -> None:
        self._pont = pont
        self._affichee = affichee
        self._abandonner = abandonner

    def demander(self, message: object) -> Reponse:
        try:
            reponse = self._pont.demander(message)
        except Exception:
            if not self._affichee.is_set():
                self._abandonner()
            raise
        self._affichee.set()
        return reponse


class Demarrage(Protocol):
    """Ce que WebView2 dit de son démarrage."""

    IsSuccess: bool


class Depose(Protocol):
    """Un fichier lâché sur la page. Elle ne connaît que son nom, WebView2 connaît son chemin."""

    Path: str


class Message(Protocol):
    """Un message de la page, avec les fichiers qu'elle confie."""

    WebMessageAsJson: str
    AdditionalObjects: Iterable[Depose] | None


class Arret(Protocol):
    """Le programme de WebView2 qui vient de s'arrêter."""

    ProcessFailedKind: object


def ouvrir(
    pont: Pont, theme: str, dossier: Path, quand_ouverte: Callable[[webview.Window], None]
) -> None:
    """Rend la main quand la fenêtre se ferme. Sans page, elle se ferme seule (exemples 21, 22)."""
    affichee, perdue = threading.Event(), threading.Event()

    def abandonner() -> None:
        if fenetre.events.closing.is_set():
            return  # elle se ferme déjà : WebView2, interrompu, n'est pas en panne
        perdue.set()
        fenetre.destroy()

    webview.settings["ALLOW_FILE_URLS"] = False
    creee = webview.create_window(
        "Sillage",
        html=PAGE.read_text(encoding="utf-8"),
        js_api=Porte(pont, affichee, abandonner),
        width=1440,
        height=900,
        min_size=(1120, 640),
        background_color=FOND[theme],
        text_select=True,
    )
    fenetre = cast(webview.Window, creee)
    fenetre.events.before_show += lambda: _surveiller(fenetre, abandonner)
    webview.start(
        quand_ouverte,
        (fenetre,),
        gui="edgechromium",
        private_mode=True,
        storage_path=str(dossier / "fenetre"),
        icon=str(ICONE),
    )
    if perdue.is_set():
        raise AffichageArreteError if affichee.is_set() else PageAbsenteError


def _surveiller(fenetre: webview.Window, abandonner: Callable[[], None]) -> None:
    """Règle WebView2 dès qu'il est prêt. S'il ne démarre pas, ou s'arrête, la fenêtre se ferme."""
    vue = vars(fenetre)["native"].browser.webview

    def abandonner_a_part() -> None:
        """Fermer attend que la fenêtre soit montrée, et c'est le fil présent qui la montre."""
        threading.Thread(target=abandonner).start()

    def regler(_: object, demarrage: Demarrage) -> None:
        if demarrage.IsSuccess:
            # Sillage n'ouvre aucune adresse : Microsoft n'a rien à contrôler (SEC-02).
            vue.CoreWebView2.Settings.IsReputationCheckingRequired = False
            vue.CoreWebView2.ProcessFailed += constater
            vue.CoreWebView2.WebMessageReceived += recevoir
        else:
            abandonner_a_part()

    def recevoir(_: object, message: Message) -> None:
        if message.WebMessageAsJson == DEPOT:
            DEPOSES[:] = [Path(depose.Path) for depose in message.AdditionalObjects or ()]

    def constater(_: object, arret: Arret) -> None:
        if str(arret.ProcessFailedKind) in PROGRAMMES_VITAUX:
            abandonner_a_part()

    vue.CoreWebView2InitializationCompleted += regler
    vue.EnsureCoreWebView2Async(None)  # un échec déjà annoncé se redit ; sinon, sans effet


def poignee(fenetre: webview.Window) -> int:
    """Le numéro que Windows donne à cette fenêtre, une fois qu'elle est affichée."""
    fenetre.events.shown.wait()
    return int(vars(fenetre)["native"].Handle.ToInt64())


def demander_un_fichier(genre: webview.FileDialog, nom: str = "") -> Path | None:
    """La fenêtre habituelle de Windows, pour ouvrir un fichier ou choisir où l'enregistrer."""
    choisis = webview.windows[0].create_file_dialog(genre, save_filename=nom, file_types=CSV)
    return Path(choisis if isinstance(choisis, str) else choisis[0]) if choisis else None


def fichier_depose() -> Path | None:
    """Un seul fichier s'importe à la fois : le premier des fichiers lâchés ensemble."""
    deposes = DEPOSES.copy()
    DEPOSES.clear()
    return deposes[0] if deposes else None
