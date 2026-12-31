"""La fenêtre de Sillage, tenue par pywebview : une seule page, sans serveur ni connexion."""

from collections.abc import Callable
from pathlib import Path

import webview

from sillage.socle.pont import Pont

PAGE = Path(__file__).resolve().parents[3] / "ecrans" / "dist" / "index.html"
ICONE = Path(__file__).parent / "icone" / "sillage.ico"
FOND = {"clair": "#ebece9", "sombre": "#191a17"}  # le temps que la page s'affiche


def ouvrir(
    pont: Pont, theme: str, dossier: Path, quand_ouverte: Callable[[webview.Window], None]
) -> None:
    """Rend la main quand l'utilisateur ferme la fenêtre."""
    webview.settings["ALLOW_FILE_URLS"] = False
    fenetre = webview.create_window(
        "Sillage",
        html=PAGE.read_text(encoding="utf-8"),
        js_api=pont,
        width=1440,
        height=900,
        min_size=(1120, 640),
        background_color=FOND[theme],
        text_select=True,
    )
    webview.start(
        quand_ouverte,
        (fenetre,),
        gui="edgechromium",
        private_mode=True,
        storage_path=str(dossier / "fenetre"),
        icon=str(ICONE),
    )


def poignee(fenetre: webview.Window) -> int:
    """Le numéro que Windows donne à cette fenêtre, une fois qu'elle est affichée."""
    fenetre.events.shown.wait()
    return int(vars(fenetre)["native"].Handle.ToInt64())
