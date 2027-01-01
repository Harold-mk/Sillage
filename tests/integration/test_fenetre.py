"""La vraie fenêtre : ce qu'elle permet, comment elle revient, et ce qu'elle fait sans page."""

import os
import signal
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


@pytest.mark.exemple("socle-21")
@pytest.mark.parametrize("secondes", ["0", "0.1", "0.2"])
def test_une_fenetre_fermee_aussitot_ouverte_n_est_pas_une_panne(
    ecran_fabrique: Path, essai: Essai, secondes: str
) -> None:
    """WebView2, fermé avant d'être prêt, annonce un échec : rien n'a pourtant raté."""
    assert ecran_fabrique.exists()
    assert lancer_seul(essai.dossier, "--fermee-apres", secondes) == (0, [])
    journal = (essai.dossier / "journal.txt").read_text(encoding="utf-8")
    assert "erreur" not in journal


@pytest.mark.exemple("socle-22")
def test_un_programme_que_webview2_relance_ne_ferme_rien(ouvrir: Ouvrir) -> None:
    """Celui de la carte graphique peut s'arrêter : WebView2 le remplace seul."""
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")

    def carte_graphique() -> int | None:
        numeros = fenetre.ordre("programmes")
        assert isinstance(numeros, dict)
        return numeros.get("Gpu")

    arrete = carte_graphique()
    assert arrete is not None
    os.kill(arrete, signal.SIGTERM)
    fenetre.attendre(lambda: carte_graphique() not in {None, arrete}, "le programme relancé")
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.fermer()


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-I9")
@pytest.mark.parametrize("qui", ["le navigateur", "Sillage"])
def test_le_clavier_qui_repart_du_debut(ouvrir: Ouvrir, qui: str) -> None:
    """Quand Windows active la fenêtre, le navigateur peut remettre le clavier plus haut.

    L'essai recompte alors ses touches. Un saut voulu par la page reste une faute de Sillage.
    """
    geste = {
        "le navigateur": "document.getElementById('recherche').closest('label').click()",
        "Sillage": "document.getElementById('recherche').focus()",
    }[qui]
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")
    fenetre.ordre(
        "js",
        "document.getElementById('importer').addEventListener('keyup',"
        f" () => {geste}, {{ once: true }}); 0",
    )
    touches = 6
    if qui == "le navigateur":
        fenetre.aller_a("Ajouter une entreprise", touches)
    else:
        with pytest.raises(pytest.fail.Exception, match="ne s'atteint pas au clavier"):
            fenetre.aller_a("Ajouter une entreprise", touches)


@pytest.mark.exigence("SEC-02")
def test_la_fenetre_ne_permet_que_le_necessaire(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    assert fenetre.ordre("réglages") == {
        "adresses contrôlées par Microsoft": False,
        "navigation gardée sur le disque": False,
        "fichiers du PC lisibles": False,
    }
    # Les maquettes commencent à 1 120 de large : en dessous, les écrans ne sont pas dessinés.
    tailles = fenetre.ordre("rétrécir")
    assert isinstance(tailles, dict)
    assert tailles["demandée"] == [1120, 640]
    # L'écran des machines de GitHub n'a que 1 024 de large : Windows accorde alors moins.
    assert tailles["obtenue"] == [
        min(pair) for pair in zip([1120, 640], tailles["au plus"], strict=True)
    ]
