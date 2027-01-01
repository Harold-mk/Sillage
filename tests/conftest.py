"""Ce que partagent les tests : Sillage sans sa fenêtre, puis dans sa vraie fenêtre."""

import json
import os
import sqlite3
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from sillage.demarrage import Sillage, preparer
from sillage.socle.windows import Windows

RACINE = Path(__file__).resolve().parent.parent
HOTE = RACINE / "tests" / "hote.py"
JOUR = date(2027, 1, 12)  # la date que Sillage croit être
TOUCHES = {"Tab": 9, "Enter": 13, "Escape": 27, " ": 32, "ArrowDown": 40, "ArrowUp": 38}
SUIVRE_LE_CLAVIER = """(() => {
  if (window.sauts !== undefined) return window.sauts;
  window.sauts = 0;
  let voulu = false;
  const focus = HTMLElement.prototype.focus;
  HTMLElement.prototype.focus = function (...reglages) {
    const avant = voulu;
    voulu = true;
    focus.apply(this, reglages);
    voulu = avant;
  };
  window.addEventListener("keydown", () => { voulu = true; }, true);
  window.addEventListener("keyup", () => { voulu = false; }, true);
  window.addEventListener("focusin", () => { window.sauts += voulu ? 0 : 1; }, true);
  return 0;
})()"""
TEXTES_SAISIS = [
    "nom",
    "taille",
    "type",
    "activite",
    "actualite",
    "technologies",
    "site_web",
    "page_carrieres",
    "source",
    "stagiaires",
    "interet",
    "groupe",
    "siren",
    "contact_nom",
    "contact_fonction",
    "contact_mail",
    "contact_telephone",
]
Champ = str | bool | list[str]
SAISIE_VIDE: dict[str, object] = {**dict.fromkeys(TEXTES_SAISIS, ""), "domaines": []}
SANS_FILTRE: dict[str, object] = {
    "recherche": "",
    **{groupe: [] for groupe in ("tailles", "types", "domaines", "sources")},
    "a_completer": False,
    "page": 1,
}


class FauxWindows(Windows):
    """Un Windows réglé par le test : ni registre, ni explorateur, ni message à l'écran."""

    def __init__(self, sombre: bool = False, webview2: bool = True) -> None:
        self.sombre = sombre
        self.webview2 = webview2
        self.messages: list[str] = []
        self.dossiers_ouverts: list[Path] = []
        self.sites_ouverts: list[str] = []
        self.copies: list[str] = []
        self.a_ouvrir: Path | None = None  # le fichier que l'utilisateur choisira
        self.a_enregistrer: Path | None = None  # l'endroit qu'il choisira

    def en_sombre(self) -> bool:
        return self.sombre

    def webview2_present(self) -> bool:
        return self.webview2

    def dire(self, titre: str, texte: str) -> None:
        self.messages.append(f"{titre}\n{texte}")

    def ouvrir_dossier(self, dossier: Path) -> None:
        self.dossiers_ouverts.append(dossier)

    def ouvrir_site(self, adresse: str) -> None:
        self.sites_ouverts.append(adresse)

    def copier(self, texte: str) -> None:
        self.copies.append(texte)

    def choisir_fichier(self) -> Path | None:
        return self.a_ouvrir

    def choisir_ou_enregistrer(self, nom: str) -> Path | None:
        return self.a_enregistrer / nom if self.a_enregistrer else None


class Essai:
    """Sillage sans fenêtre : le test envoie les mêmes messages que l'écran."""

    def __init__(self, dossier: Path) -> None:
        self.dossier = dossier
        self.fichier = dossier / "sillage.db"
        self.windows = FauxWindows()
        self.jour = JOUR
        self._sillage: Sillage | None = None

    @property
    def sillage(self) -> Sillage:
        if self._sillage is None:
            self._sillage = preparer(self.dossier, self.windows, lambda: self.jour)
        return self._sillage

    def demander(self, action: str, **donnees: object) -> dict[str, Any]:
        return self.sillage.pont.demander({"action": action, **donnees})

    def enregistrer(self, nom: str, autre: bool = False) -> dict[str, Any]:
        return self.saisir(nom, autre=autre)

    def noms(self) -> list[str]:
        """Toute la liste, page après page."""
        page = self.lister()
        noms = list(page["noms"])
        for numero in range(2, (page["pages"] or {"derniere": 1})["derniere"] + 1):
            noms += self.lister(page=numero)["noms"]
        return noms

    def saisir(self, nom: str, **champs: Champ) -> dict[str, Any]:
        """Enregistre une fiche comme le formulaire : les champs non cités sont vides."""
        saisie = {**SAISIE_VIDE, "nom": nom, "autre": False, **champs}
        return self.demander("enregistrer", **saisie)

    def ajouter(self, nom: str, **champs: Champ) -> int:
        """Ajoute une fiche, et rend son numéro."""
        assert self.saisir(nom, **champs)["etat"] == "enregistree"
        return self.numero(nom)

    def modifier(self, ancien: str, **champs: Champ) -> dict[str, Any]:
        """Ouvre le formulaire de cette fiche, change ces champs, et enregistre."""
        numero = self.numero(ancien)
        page = self.demander("commencer_modification", numero=numero)["page"]
        saisie = {**page["saisie"], "autre": False, **champs}
        return self.demander("modifier", numero=numero, **saisie)

    def lister(self, **criteres: object) -> dict[str, Any]:
        page: dict[str, Any] = self.demander("lister", **{**SANS_FILTRE, **criteres})["page"]
        return page

    def numero(self, nom: str) -> int:
        page = self.lister(recherche=nom)
        numero: int = page["numeros"][page["noms"].index(nom)]
        return numero

    def fiche(self, nom: str) -> dict[str, Any]:
        page: dict[str, Any] = self.demander("ouvrir_fiche", numero=self.numero(nom))["page"]
        return page

    def domaines(self) -> dict[str, int]:
        """Les domaines proposés dans les filtres, avec leur numéro."""
        [groupe] = [g for g in self.lister()["filtres"] if g["cle"] == "domaines"]
        return {option["texte"]: option["valeur"] for option in groupe["options"]}

    def apercu(self, fichier: Path) -> dict[str, Any]:
        """Choisit ce fichier, attend la fin de la lecture, et rend la page affichée."""
        self.demander("ouvrir_import")
        self.windows.a_ouvrir = fichier
        page: dict[str, Any] = self.demander("choisir_fichier")["page"]
        fin = time.monotonic() + 40
        while page["etape"] == "lecture":
            assert time.monotonic() < fin, "la lecture ne finit jamais"
            time.sleep(0.02)
            page = self.demander("suivre_lecture")["page"]
        return page

    def importer(self, fichier: Path) -> dict[str, Any]:
        """Lit ce fichier, puis accepte l'aperçu."""
        assert self.apercu(fichier)["etape"] == "apercu"
        page: dict[str, Any] = self.demander("importer")["page"]
        return page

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
            [sys.executable, str(HOTE), str(dossier), "--jour", JOUR.isoformat(), *options],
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

    def lettre(self, lettre: str) -> None:
        """Une vraie touche, avec sa lettre : « taper » écrit sans passer par le clavier."""
        self.outil("Input.dispatchKeyEvent", type="keyDown", key=lettre, text=lettre)
        self.outil("Input.dispatchKeyEvent", type="keyUp", key=lettre)

    def aller_a(self, nom: str, touches: int = 12) -> None:
        """Avance avec Tab jusqu'à l'élément qui porte ce nom, comme au clavier.

        Quand Windows active la fenêtre, le navigateur peut remettre le clavier au début : les
        touches se recomptent alors, une seule fois. Un saut voulu par la page ne se pardonne pas.
        """
        actif = "(e => e.getAttribute('aria-label') || e.innerText || '')(document.activeElement)"
        chemin: list[str] = []
        sauts, limite = self.lire(SUIVRE_LE_CLAVIER, int), touches
        while len(chemin) < limite:
            chemin.append(self.lire(actif, str).strip())
            if chemin[-1] == nom:
                return
            if limite == touches and self.lire("window.sauts", int) > sauts:
                limite += len(chemin)
            self.touche("Tab")
        pytest.fail(f"« {nom} » ne s'atteint pas au clavier. Chemin suivi : {chemin}")

    def cliquer(self, nom: str, dans: str = "body") -> None:
        """Un vrai clic de souris au milieu de l'élément qui porte ce nom."""
        self._cliquer_sur(place(nom, dans), nom)

    def cliquer_deux_fois(self, nom: str, dans: str = "body") -> None:
        """Le double-clic le plus rapide : le second part avant toute réponse au premier."""
        self.attendre(lambda: self.ordre("js", place(nom, dans)), f"« {nom} »")
        self.ordre("js", f"(e => {{ e.click(); e.click(); }})({bouton(nom, dans)}); 0")

    def noter_les_demandes(self) -> None:
        """Garde dans « window.demandes » le nom de chaque demande que la page envoie."""
        self.ordre(
            "js",
            """(() => {
              const api = window.pywebview.api, demander = api.demander;
              window.demandes = [];
              api.demander = (message) => {
                window.demandes.push(message.action);
                return demander(message);
              };
            })()""",
        )

    def demandes(self, action: str) -> int:
        """Combien de fois la page a demandé cette action, depuis « noter_les_demandes »."""
        return self.lire("window.demandes", list).count(action)

    def choisir(self, champ: str, *valeurs: str) -> None:
        """Ouvre le menu de ce champ, puis clique sur chaque valeur."""
        debut = json.dumps(champ)
        menu = premier("[aria-haspopup]", f"x.innerText.trim().startsWith({debut})")
        self._cliquer_sur(milieu(menu), champ)
        for valeur in valeurs:
            self.cliquer(valeur, dans="[role=menu]")

    def remplir(self, champ: str, texte: str, dans: str = "main") -> None:
        """Remplace ce qui est écrit dans le champ qui porte ce nom."""
        self.attendre(lambda: self.ordre("js", f"!!{saisie(champ, dans)}"), f"le champ « {champ} »")
        self.ordre("js", f"(e => {{ e.focus(); e.select(); }})({saisie(champ, dans)})")
        if texte:
            self.taper(texte)
        else:
            self.outil(
                "Input.dispatchKeyEvent",
                type="keyDown",
                key="Delete",
                code="Delete",
                windowsVirtualKeyCode=46,
            )

    def valeur(self, champ: str, dans: str = "main") -> str:
        return self.lire(f"{saisie(champ, dans)}.value", str)

    def _cliquer_sur(self, ou: str, nom: str) -> None:
        self.attendre(lambda: self.ordre("js", ou), f"« {nom} »")
        x, y = self.lire(ou, list)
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


def lecteurs(fichier: Path) -> str:
    """Les programmes de lecture encore en route pour ce fichier."""
    demande = (
        "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\""
        f" | Where-Object CommandLine -like '*{fichier.parent.name}*{fichier.name}*'"
        " | ForEach-Object ProcessId"
    )
    return subprocess.run(  # noqa: S603
        ["powershell", "-NoProfile", "-Command", demande],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def bouton(nom: str, dans: str = "body") -> str:
    """Le code qui donne le bouton ou le lien qui porte ce nom, s'il est à l'écran."""
    condition = f"(x.getAttribute('aria-label') || x.innerText).trim() === {json.dumps(nom)}"
    return premier(f":is({dans}) :is(button, a)", condition)


def place(nom: str, dans: str = "body") -> str:
    """Le code qui donne le milieu d'un bouton ou d'un lien, ou rien s'il n'est pas à l'écran."""
    return milieu(bouton(nom, dans))


def premier(quoi: str, condition: str) -> str:
    """Le premier élément affiché qui convient."""
    return (
        f"[...document.querySelectorAll({json.dumps(quoi)})]"
        f".find((x) => x.getClientRects().length && {condition})"
    )


def milieu(element: str) -> str:
    """Le milieu de cet élément, amené à l'écran s'il en était sorti."""
    return (
        f"(() => {{ const e = {element};"
        " if (!e) return null; let r = e.getBoundingClientRect();"
        " if (r.top < 0 || r.bottom > innerHeight - 90) {"
        " e.scrollIntoView({ block: 'center' }); r = e.getBoundingClientRect(); }"
        " return [r.x + r.width / 2, r.y + r.height / 2]; })()"
    )


def saisie(champ: str, dans: str) -> str:
    """Le champ de texte qui porte ce nom, par son étiquette ou par son nom accessible."""
    nom = json.dumps(champ)
    champs = json.dumps(f":is({dans}) :is(input, textarea)")
    return (
        f"[...document.querySelectorAll({champs})].find((x) =>"
        f" x.getAttribute('aria-label') === {nom}"
        f" || x.closest('label')?.innerText.trim() === {nom})"
    )


def fabriquer(ecrans: Path) -> Path:
    """La page des écrans, fabriquée de nouveau si le code a changé depuis.

    Les tests tournent en plusieurs parts : une seule fabrique, les autres attendent sa page.
    """
    page = ecrans / "dist" / "index.html"
    sources = [*ecrans.glob("*.*"), *(ecrans / "src").rglob("*.*")]
    dernier = max(source.stat().st_mtime for source in sources)
    # Une base vide sert de verrou : Windows le rend, même si la part qui le tient est tuée.
    verrou = ecrans / "node_modules" / ".fabrication"
    with closing(sqlite3.connect(verrou, timeout=120, autocommit=True)) as tour:
        tour.execute("BEGIN EXCLUSIVE")
        if not page.exists() or page.stat().st_mtime <= dernier:
            npm = "npm.cmd" if sys.platform == "win32" else "npm"
            subprocess.run([npm, "run", "build"], cwd=ecrans, check=True, capture_output=True)  # noqa: S603
    return page


@pytest.fixture(scope="session")
def ecran_fabrique() -> Path:
    """L'écran affiché est toujours celui du code présent, jamais une ancienne fabrication."""
    return fabriquer(RACINE / "ecrans")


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
