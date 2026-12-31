"""Ce que Sillage demande au vrai Windows."""

import subprocess
import sys
import threading
import time
import winreg
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest

from sillage.socle import windows
from sillage.socle.windows import SignalDeRetour, Windows

COPIE = Path(__file__).parent.parent / "copie.py"
DESINSTALLE = "0.0.0.0"  # noqa: S104  (un numéro de version, pas une adresse)


@pytest.fixture
def second_lancement() -> Iterator[ThreadPoolExecutor]:
    """Windows donne la place à un fil : un autre fil se comporte comme un autre programme."""
    with ThreadPoolExecutor(1) as autre_fil:
        yield autre_fil


@pytest.mark.exemple("socle-18")
def test_le_composant_d_affichage_est_trouve() -> None:
    assert Windows().webview2_present()


@pytest.mark.exemple("socle-18")
@pytest.mark.parametrize(
    ("versions", "present"),
    [
        ((None, None), False),
        ((DESINSTALLE, None), False),
        (("", DESINSTALLE), False),
        (("131.0.2903.70", None), True),
        ((None, "131.0.2903.70"), True),
    ],
)
def test_un_composant_desinstalle_est_absent(
    monkeypatch: pytest.MonkeyPatch, versions: tuple[str | None, str | None], present: bool
) -> None:
    lues = iter(versions)
    monkeypatch.setattr(windows, "_valeur", lambda *_: next(lues))
    assert Windows().webview2_present() is present


@pytest.mark.exemple("socle-03")
@pytest.mark.parametrize(("clair", "sombre"), [(0, True), (1, False), (None, False)])
def test_le_theme_de_windows_se_comprend(
    monkeypatch: pytest.MonkeyPatch, clair: int | None, sombre: bool
) -> None:
    """Windows dit si le thème est clair, et rien du tout si personne n'a jamais choisi."""
    monkeypatch.setattr(windows, "_valeur", lambda *_: clair)
    assert Windows().en_sombre() is sombre


@pytest.mark.exemple("socle-03")
def test_le_theme_du_vrai_windows_se_lit() -> None:
    lieu = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, lieu) as cle:
        noms = [winreg.EnumValue(cle, rang) for rang in range(winreg.QueryInfoKey(cle)[1])]
    clair = {nom: valeur for nom, valeur, _ in noms}.get("AppsUseLightTheme", 1)
    assert Windows().en_sombre() is (clair == 0)


@pytest.mark.exemple("socle-02")
@pytest.mark.parametrize("reduite", [True, False])
def test_la_fenetre_passe_devant_les_autres(monkeypatch: pytest.MonkeyPatch, reduite: bool) -> None:
    """Windows seul décide de l'ordre des fenêtres : le test vérifie ce que Sillage lui demande."""
    demandes: list[tuple[str, int]] = []
    faux = SimpleNamespace(
        IsIconic=lambda _: reduite,
        ShowWindow=lambda poignee, taille: demandes.append((f"taille {taille}", poignee)),
        SetForegroundWindow=lambda poignee: demandes.append(("devant", poignee)),
    )
    monkeypatch.setattr(windows, "bureau", faux)
    windows.ramener_devant(42)
    assert demandes == [("taille 9", 42)] * reduite + [("devant", 42)]


@pytest.mark.exemple("socle-02")
def test_le_second_lancement_laisse_la_fenetre_passer_devant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, second_lancement: ThreadPoolExecutor
) -> None:
    """Sans cet accord, Windows ferait seulement clignoter Sillage dans la barre des tâches."""
    accords: list[int] = []
    faux = SimpleNamespace(AllowSetForegroundWindow=accords.append)
    monkeypatch.setattr(windows, "bureau", faux)
    premier = SignalDeRetour(tmp_path / "essai")
    assert premier.prendre_la_place()
    accords_au_retour: list[int] = []

    def revenir() -> bool:
        accords_au_retour.extend(accords)
        return True

    premier.ecouter(revenir)
    second = SignalDeRetour(tmp_path / "essai")
    assert not second_lancement.submit(second.prendre_la_place).result(5)
    assert accords_au_retour == [windows.TOUS_LES_PROGRAMMES]


@pytest.mark.exemple("socle-02")
def test_le_second_lancement_previent_le_premier(
    tmp_path: Path, second_lancement: ThreadPoolExecutor
) -> None:
    premier = SignalDeRetour(tmp_path / "essai")
    prevenu = threading.Event()

    def revenir() -> bool:
        prevenu.set()
        return True

    assert premier.prendre_la_place()
    premier.ecouter(revenir)
    second = SignalDeRetour(tmp_path / "ESSAI")  # Windows ignore les majuscules d'un chemin
    assert not second_lancement.submit(second.prendre_la_place).result(5)
    assert prevenu.is_set()
    ailleurs = SignalDeRetour(tmp_path / "autres donnees")
    assert second_lancement.submit(ailleurs.prendre_la_place).result(5)


@pytest.mark.exemple("socle-02")
def test_une_fenetre_qui_se_ferme_laisse_sa_place(
    tmp_path: Path, second_lancement: ThreadPoolExecutor
) -> None:
    premier = SignalDeRetour(tmp_path / "essai")
    demandes = threading.Semaphore(0)

    def deja_fermee() -> bool:
        demandes.release()
        return False

    assert premier.prendre_la_place()
    premier.ecouter(deja_fermee)
    second = second_lancement.submit(SignalDeRetour(tmp_path / "essai").prendre_la_place)
    assert demandes.acquire(timeout=5)
    assert demandes.acquire(timeout=5), "une demande perdue doit se refaire"
    assert not second.done()
    premier.rendre_la_place()
    assert second.result(5)


@pytest.mark.exemple("socle-02")
def test_une_ancienne_reponse_ne_trompe_pas_le_lancement_suivant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, second_lancement: ThreadPoolExecutor
) -> None:
    """Une fenêtre lente reçoit deux demandes : sa seconde réponse n'attend plus personne."""
    monkeypatch.setattr(windows, "ATTENTE", 50)
    premier = SignalDeRetour(tmp_path / "essai")
    retours = threading.Semaphore(0)
    fermee = threading.Event()

    def revenir_lentement() -> bool:
        time.sleep(0.3)
        retours.release()
        return not fermee.is_set()

    assert premier.prendre_la_place()
    premier.ecouter(revenir_lentement)
    second = SignalDeRetour(tmp_path / "essai")
    assert not second_lancement.submit(second.prendre_la_place).result(5)
    assert retours.acquire(timeout=5)
    assert retours.acquire(timeout=5), "la fenêtre devait recevoir deux demandes"
    time.sleep(0.2)  # le temps que la seconde réponse parte
    fermee.set()
    troisieme = second_lancement.submit(SignalDeRetour(tmp_path / "essai").prendre_la_place)
    assert retours.acquire(timeout=5)
    premier.rendre_la_place()
    assert troisieme.result(5), "la fenêtre est fermée : ce lancement doit en ouvrir une"


@pytest.mark.exemple("socle-17")
def test_un_sillage_tue_laisse_sa_place(
    tmp_path: Path, second_lancement: ThreadPoolExecutor
) -> None:
    mort = SignalDeRetour(tmp_path / "essai")
    fil = threading.Thread(target=mort.prendre_la_place)  # finit sans rendre la place
    fil.start()
    fil.join()
    suivant = SignalDeRetour(tmp_path / "essai")
    assert second_lancement.submit(suivant.prendre_la_place).result(5)


@pytest.mark.exemple("socle-19")
@pytest.mark.parametrize(("code", "ouvert"), [(2, False), (32, False), (33, True)])
def test_un_dossier_qui_ne_s_ouvre_pas_est_une_erreur(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: int, ouvert: bool
) -> None:
    """Windows ne lève rien : il rend 32 ou moins."""
    faux = SimpleNamespace(ShellExecuteW=lambda *_: code)
    monkeypatch.setattr(windows, "explorateur", faux)
    if ouvert:
        Windows().ouvrir_dossier(tmp_path)
    else:
        with pytest.raises(OSError, match="dossier"):
            Windows().ouvrir_dossier(tmp_path)


@pytest.mark.exemple("entreprises-16")
def test_un_texte_copie_se_colle_ailleurs() -> None:
    commande = [sys.executable, "-X", "utf8", str(COPIE), "noa@example.com, été"]
    rendu = subprocess.run(commande, capture_output=True, encoding="utf-8", timeout=30, check=False)  # noqa: S603
    assert (rendu.stdout, rendu.stderr) == ("noa@example.com, été", "")


@pytest.mark.exemple("entreprises-16")
def test_un_presse_papiers_occupe_se_dit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(windows, "bureau", SimpleNamespace(OpenClipboard=lambda _: 0))
    monkeypatch.setattr(windows, "ENTRE_DEUX", 0)
    with pytest.raises(OSError, match="presse-papiers"):
        Windows().copier("noa@example.com")


@pytest.mark.exemple("entreprises-19")
@pytest.mark.parametrize("rendu", [42, 31])
def test_le_site_s_ouvre_dans_le_navigateur_habituel(
    monkeypatch: pytest.MonkeyPatch, rendu: int
) -> None:
    """Le test vérifie ce que Sillage demande à Windows, sans ouvrir de vraie page."""
    demandes: list[tuple[str, str]] = []

    def lancer(_: object, verbe: str, quoi: str, *__: object) -> int:
        demandes.append((verbe, quoi))
        return rendu

    monkeypatch.setattr(windows, "explorateur", SimpleNamespace(ShellExecuteW=lancer))
    if rendu == 42:
        Windows().ouvrir_site("https://laureane.example")
    else:
        with pytest.raises(OSError, match="code 31"):
            Windows().ouvrir_site("https://laureane.example")
    assert demandes == [("open", "https://laureane.example")]
