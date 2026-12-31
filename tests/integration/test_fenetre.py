"""La vraie fenêtre : ce qu'elle permet, comment elle revient, et ce qu'elle fait sans page."""

from collections.abc import Callable
from pathlib import Path

import pytest

from conftest import Essai, Fenetre, lancer_seul

Ouvrir = Callable[..., Fenetre]
PAS_OUVERT = (
    "Sillage Sillage n’a pas pu s’ouvrir : problème imprévu. Tes données n’ont pas été modifiées. "
    "Rouvre-le. Si cela recommence, ne supprime rien dans son dossier."
)


@pytest.mark.exemple("socle-04")
def test_sillage_se_rouvre_juste_apres_sa_fermeture(ouvrir: Ouvrir) -> None:
    """WebView2 met une à quatre secondes à s'arrêter : l'ancien Sillage vit encore."""
    ouvrir().ordre("fermer")
    seconde = ouvrir()
    seconde.voir("Ta liste est vide.")
    seconde.ordre("fermer")
    ouvrir().voir("Ta liste est vide.")


@pytest.mark.exemple("socle-21")
def test_un_composant_en_panne_se_dit(ecran_fabrique: Path, essai: Essai, tmp_path: Path) -> None:
    """WebView2 est installé, mais ne démarre pas : la fenêtre n'aurait jamais de page."""
    assert ecran_fabrique.exists()
    essai.enregistrer("Société Exemple")
    essai.fermer()
    avant = essai.fichier.read_bytes()
    vide = tmp_path / "vide"
    vide.mkdir()
    fini = lancer_seul(essai.dossier, WEBVIEW2_BROWSER_EXECUTABLE_FOLDER=str(vide))
    assert fini == (1, [PAS_OUVERT])
    assert essai.fichier.read_bytes() == avant
    journal = (essai.dossier / "journal.txt").read_text(encoding="utf-8")
    assert journal.splitlines()[-1].endswith("erreur imprévue, PageAbsenteError")


@pytest.mark.exemple("socle-21")
def test_une_liste_perdue_au_premier_affichage_se_dit(ecran_fabrique: Path, essai: Essai) -> None:
    assert ecran_fabrique.exists()
    assert lancer_seul(essai.dossier, "--panne-au-depart") == (1, [PAS_OUVERT])
    journal = (essai.dossier / "journal.txt").read_text(encoding="utf-8")
    assert "erreur imprévue, OperationalError" in journal


@pytest.mark.exigence("SEC-02")
def test_la_fenetre_ne_permet_que_le_necessaire(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    assert fenetre.ordre("réglages") == {
        "adresses contrôlées par Microsoft": False,
        "navigation gardée sur le disque": False,
        "fichiers du PC lisibles": False,
    }
    # Les maquettes commencent à 1 120 de large : en dessous, les écrans ne sont pas dessinés.
    assert fenetre.ordre("rétrécir") == [1120, 640]
