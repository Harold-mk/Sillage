"""Ce que Sillage demande au vrai Windows."""

import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from sillage.socle import windows
from sillage.socle.windows import SignalDeRetour, Windows


@pytest.mark.exemple("socle-18")
def test_le_composant_d_affichage_est_trouve() -> None:
    assert Windows().webview2_present()


@pytest.mark.exemple("socle-03")
def test_le_theme_de_windows_se_lit() -> None:
    assert Windows().en_sombre() in {True, False}


@pytest.mark.exemple("socle-02")
def test_le_second_lancement_previent_le_premier(tmp_path: Path) -> None:
    premier = SignalDeRetour(tmp_path / "essai")
    prevenu = threading.Event()
    assert not premier.deja_ouvert
    premier.ecouter(prevenu.set)
    second = SignalDeRetour(tmp_path / "ESSAI")  # Windows ignore les majuscules d'un chemin
    assert second.deja_ouvert
    second.prevenir()
    assert prevenu.wait(5)
    ailleurs = SignalDeRetour(tmp_path / "autres donnees")
    assert not ailleurs.deja_ouvert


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
