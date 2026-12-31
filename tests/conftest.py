"""Ce que partagent les tests : Sillage sans sa fenêtre, puis dans sa vraie fenêtre."""

import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from sillage.demarrage import Sillage, preparer
from sillage.socle.windows import Windows

RACINE = Path(__file__).resolve().parent.parent
HOTE = RACINE / "tests" / "hote.py"
TOUCHES = {"Tab": 9, "Enter": 13, "Escape": 27, " ": 32}


class FauxWindows(Windows):
    """Un Windows réglé par le test : ni registre, ni explorateur, ni message à l'écran."""

    def __init__(self, sombre: bool = False, webview2: bool = True) -> None:
        self.sombre = sombre
        self.webview2 = webview2
        self.messages: list[str] = []
        self.dossiers_ouverts: list[Path] = []

    def en_sombre(self) -> bool:
        return self.sombre

    def webview2_present(self) -> bool:
        return self.webview2

    def dire(self, titre: str, texte: str) -> None:
        self.messages.append(f"{titre}\n{texte}")

    def ouvrir_dossier(self, dossier: Path) -> None:
        self.dossiers_ouverts.append(dossier)


class Essai:
    """Sillage sans fenêtre : le test envoie les mêmes messages que l'écran."""

    def __init__(self, dossier: Path) -> None:
        self.dossier = dossier
        self.fichier = dossier / "sillage.db"
        self.windows = FauxWindows()
        self._sillage: Sillage | None = None

    @property
    def sillage(self) -> Sillage:
        if self._sillage is None:
            self._sillage = preparer(self.dossier, self.windows)
        return self._sillage

    def demander(self, action: str, **donnees: object) -> dict[str, Any]:
        return self.sillage.pont.demander({"action": action, **donnees})

    def enregistrer(self, nom: str, autre: bool = False) -> dict[str, Any]:
        return self.demander("enregistrer", nom=nom, autre=autre)

    def noms(self) -> list[str]:
        return list(self.demander("ouvrir")["page"]["noms"])

    def fermer(self) -> None:
        if self._sillage is not None:
            self._sillage.fermer()
            self._sillage = None


@pytest.fixture
def essai(tmp_path: Path) -> Iterator[Essai]:
    sillage = Essai(tmp_path / "essai")
    yield sillage
    sillage.fermer()


@contextmanager
def en_boucle(dossier: Path) -> Iterator[subprocess.Popen[str]]:
    """Un Sillage qui enregistre sans arrêt, et que le test tue quand il veut."""
    commande = [sys.executable, str(HOTE), str(dossier), "--en-boucle"]
    with subprocess.Popen(commande, stdout=subprocess.PIPE, encoding="utf-8") as programme:  # noqa: S603
        try:
            yield programme
        finally:
            programme.kill()


def confirmees(programme: subprocess.Popen[str], combien: int | None = None) -> Iterator[str]:
    """Les noms dont l'enregistrement a été annoncé, jusqu'à la fin du programme si besoin."""
    assert programme.stdout is not None
    lues = 0
    while combien is None or lues < combien:
        ligne = programme.stdout.readline()
        if not ligne.endswith("\n"):  # le programme est mort au milieu de son message
            assert combien is None, "le programme s'est arrêté tout seul"
            return
        nom, etat = json.loads(ligne)
        assert etat == "enregistree"
        lues += 1
        yield nom


class Fenetre:
    """La vraie fenêtre de Sillage, pilotée par de vraies touches."""

    def __init__(self, dossier: Path, *options: str, **variables: str) -> None:
        self._processus = subprocess.Popen(  # noqa: S603
            [sys.executable, str(HOTE), str(dossier), *options],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1", **variables},
        )
        self._garde = threading.Timer(120, self._processus.kill)  # jamais de test sans fin
        self._garde.start()
        assert self._recevoir() == "prête"
        # Le test ne dépend pas de la fenêtre que l'utilisateur regarde pendant ce temps.
        self.outil("Emulation.setFocusEmulationEnabled", enabled=True)

    def _recevoir(self) -> object:
        assert self._processus.stdout is not None
        ligne = self._processus.stdout.readline()
        assert ligne, "la fenêtre s'est arrêtée"
        recu: object = json.loads(ligne)
        return recu

    def ordre(self, nom: str, *valeurs: object) -> object:
        assert self._processus.stdin is not None
        self._processus.stdin.write(json.dumps([nom, *valeurs]) + "\n")
        self._processus.stdin.flush()
        return self._recevoir()

    def lire[T](self, code: str, genre: type[T]) -> T:
        """La valeur d'une expression, lue dans la page."""
        valeur = self.ordre("js", code)
        assert isinstance(valeur, genre), f"{code} donne {valeur!r}"
        return valeur

    def outil(self, methode: str, **reglages: object) -> object:
        """Une commande des outils de WebView2 : touche, clic, photo, taille de l'écran."""
        return self.ordre("outil", methode, reglages)

    def texte(self) -> str:
        return " ".join(self.lire("document.body.innerText", str).split())

    def attendre(self, vrai: Callable[[], object], quoi: str) -> None:
        fin = time.monotonic() + 15
        while not vrai():
            assert time.monotonic() < fin, f"jamais vu : {quoi}. À l'écran : {self.texte()}"
            time.sleep(0.05)

    def voir(self, texte: str) -> None:
        self.attendre(lambda: texte in self.texte(), texte)

    def theme(self) -> str:
        return self.lire("document.querySelector('.page').dataset.theme", str)

    def taper(self, texte: str) -> None:
        self.outil("Input.insertText", text=texte)

    def touche(self, nom: str) -> None:
        texte = {"Enter": "\r", " ": " "}.get(nom, "")
        commun: dict[str, object] = {
            "key": nom,
            "code": "Space" if nom == " " else nom,
            "windowsVirtualKeyCode": TOUCHES[nom],
        }
        appui = {"type": "keyDown", "text": texte} if texte else {"type": "rawKeyDown"}
        self.outil("Input.dispatchKeyEvent", **commun, **appui)
        self.outil("Input.dispatchKeyEvent", **commun, type="keyUp")

    def aller_a(self, nom: str) -> None:
        """Avance avec Tab jusqu'à l'élément qui porte ce nom, comme au clavier."""
        actif = "(e => e.getAttribute('aria-label') || e.innerText || '')(document.activeElement)"
        for _ in range(12):
            if self.lire(actif, str).strip() == nom:
                return
            self.touche("Tab")
        pytest.fail(f"« {nom} » ne s'atteint pas au clavier")

    def cliquer(self, nom: str) -> None:
        """Un vrai clic de souris au milieu de l'élément qui porte ce nom."""
        self.attendre(lambda: self.ordre("js", place(nom)), f"« {nom} »")
        x, y = self.lire(place(nom), list)
        for genre in ("mousePressed", "mouseReleased"):
            self.outil(
                "Input.dispatchMouseEvent", type=genre, x=x, y=y, button="left", clickCount=1
            )

    def fermer(self) -> None:
        """Ferme la fenêtre comme le ferait la croix."""
        self.ordre("fermer")
        assert self._processus.wait(timeout=20) == 0
        self.ranger()

    def fin_seule(self) -> tuple[int, str]:
        """Attend que la fenêtre se ferme d'elle-même : son code, et le message de Windows."""
        message = " ".join(str(self._recevoir()).split())
        assert self._processus.stdin is not None
        self._processus.stdin.close()
        return self._processus.wait(timeout=20), message

    def ranger(self) -> None:
        self._garde.cancel()
        self._processus.kill()
        self._processus.communicate()


def lancer_seul(dossier: Path, *options: str, **variables: str) -> tuple[int, list[str]]:
    """Lance Sillage sans rien lui demander : son code de fin, et les messages de Windows."""
    fini = subprocess.run(  # noqa: S603
        [sys.executable, str(HOTE), str(dossier), *options],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1", **variables},
        timeout=40,
        check=False,
    )
    lignes = [str(json.loads(ligne)) for ligne in fini.stdout.splitlines()]
    return fini.returncode, [" ".join(ligne.split()) for ligne in lignes if ligne != "prête"]


def place(nom: str) -> str:
    """Le code qui donne le milieu d'un bouton ou d'un lien, ou rien s'il n'est pas à l'écran."""
    return (
        "(() => { const e = [...document.querySelectorAll('button, a')].find((x) =>"
        f" (x.getAttribute('aria-label') || x.innerText).trim() === {json.dumps(nom)});"
        " if (!e) return null; const r = e.getBoundingClientRect();"
        " return [r.x + r.width / 2, r.y + r.height / 2]; })()"
    )


@pytest.fixture(scope="session")
def ecran_fabrique() -> Path:
    """L'écran affiché est toujours celui du code présent, jamais une ancienne fabrication."""
    ecrans = RACINE / "ecrans"
    page = ecrans / "dist" / "index.html"
    sources = [*ecrans.glob("*.*"), *(ecrans / "src").rglob("*.*")]
    dernier = max(source.stat().st_mtime for source in sources)
    if not page.exists() or page.stat().st_mtime <= dernier:
        npm = "npm.cmd" if sys.platform == "win32" else "npm"
        subprocess.run([npm, "run", "build"], cwd=ecrans, check=True, capture_output=True)  # noqa: S603
    return page


@pytest.fixture
def ouvrir(ecran_fabrique: Path, tmp_path: Path) -> Iterator[Callable[..., Fenetre]]:
    """Ouvre la vraie fenêtre, sur le dossier du test."""
    assert ecran_fabrique.exists()
    ouvertes: list[Fenetre] = []

    def ouvrir_une(*options: str, **variables: str) -> Fenetre:
        fenetre = Fenetre(tmp_path / "essai", *options, **variables)
        ouvertes.append(fenetre)
        return fenetre

    yield ouvrir_une
    for fenetre in ouvertes:
        fenetre.ranger()
