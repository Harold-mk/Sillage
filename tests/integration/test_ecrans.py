"""Des gestes rapides dans la vraie fenêtre, qui ont déjà trompé l'écran."""

import sqlite3
from collections.abc import Callable
from contextlib import closing

import pytest

from conftest import Essai, Fenetre
from ecran import ENTOURE

Ouvrir = Callable[..., Fenetre]
ROLE_DE_LA_NOTE = "document.querySelector('.avis').getAttribute('role')"


@pytest.mark.exemple("socle-08")
def test_deux_envois_rapproches_n_enregistrent_qu_une_fois(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.enregistrer("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("Société Exemple")
    fenetre.cliquer("C’en est une autre")
    fenetre.voir("Le nom suffit")
    fenetre.ordre(
        "js", "for (let i = 0; i < 3; i++) document.querySelector('form').requestSubmit()"
    )
    fenetre.voir("Société Exemple rejoint ta liste.")
    fenetre.fermer()
    assert essai.noms() == ["Société Exemple", "Société Exemple"]


@pytest.mark.exemple("socle-19")
def test_une_recherche_qui_echoue_ne_laisse_pas_l_alerte_d_avant(
    ouvrir: Ouvrir, essai: Essai
) -> None:
    essai.enregistrer("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("Société Exemple")
    fenetre.voir("Déjà dans ta liste")
    with closing(sqlite3.connect(essai.fichier, autocommit=True)) as base:
        base.execute("ALTER TABLE entreprise RENAME TO ailleurs")
    fenetre.taper(" Bis")
    fenetre.voir("Le nom suffit")
    assert "problème imprévu" not in fenetre.texte()


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("socle-10")
@pytest.mark.parametrize("sortie", ["Échap", "Entrée"])
def test_de_retour_a_la_liste_le_clavier_reprend_ou_il_etait(ouvrir: Ouvrir, sortie: str) -> None:
    """Le design system : Échap rend l'élément actif à celui de départ."""
    actif = "document.activeElement.innerText || ''"
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")
    assert fenetre.lire(actif, str) != "Ajouter une entreprise", "rien n'est choisi au départ"
    fenetre.aller_a("Ajouter une entreprise")
    fenetre.touche("Enter")
    fenetre.voir("Qui est-ce ?")
    if sortie == "Échap":
        fenetre.touche("Escape")
        fenetre.voir("Ta liste est vide.")
    else:
        fenetre.taper("Société Exemple")
        fenetre.touche("Enter")
        fenetre.voir("1 entreprise.")
    assert fenetre.lire(actif, str) == "Ajouter une entreprise"


@pytest.mark.exemple("socle-08")
def test_une_reponse_en_retard_ne_parle_pas_d_un_autre_nom(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.enregistrer("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.ordre(  # la recherche de ce nom attend que le test la laisse répondre
        "js",
        """(() => {
          const api = window.pywebview.api, demander = api.demander;
          const libre = new Promise((laisser) => { window.laisser = laisser; });
          api.demander = async (message) => {
            const reponse = await demander(message);
            if (message.nom !== "Société Exemple") return reponse;
            await libre;
            setTimeout(() => { window.arrivee = true; }, 100);
            return reponse;
          };
        })()""",
    )
    fenetre.taper("Société Exemple")
    fenetre.taper(" Bis")
    fenetre.ordre("js", "window.laisser()")
    fenetre.attendre(lambda: fenetre.ordre("js", "window.arrivee"), "la réponse en retard")
    assert "Déjà dans ta liste" not in fenetre.texte()


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("socle-08")
def test_apres_c_en_est_une_autre_le_clavier_reprend_dans_le_nom(
    ouvrir: Ouvrir, essai: Essai
) -> None:
    essai.enregistrer("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("Société Exemple")
    fenetre.voir("Déjà dans ta liste")
    fenetre.aller_a("C’en est une autre")
    fenetre.touche("Enter")
    fenetre.voir("Le nom suffit")
    assert fenetre.lire("document.activeElement.tagName", str) == "INPUT"
    fenetre.touche("Enter")
    fenetre.voir("2 entreprises.")


@pytest.mark.exemple("socle-19")
def test_la_note_d_erreur_part_quand_l_essai_suivant_reussit(ouvrir: Ouvrir, essai: Essai) -> None:
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")
    with closing(sqlite3.connect(essai.fichier, autocommit=True)) as base:
        base.execute("ALTER TABLE reglage RENAME TO ailleurs")
        fenetre.cliquer("Passer en sombre")
        fenetre.voir("problème imprévu")
        assert fenetre.lire(ROLE_DE_LA_NOTE, str) == "alert"
        base.execute("ALTER TABLE ailleurs RENAME TO reglage")
    fenetre.cliquer("Passer en sombre")
    fenetre.attendre(lambda: fenetre.theme() == "sombre", "le thème sombre")
    assert "problème imprévu" not in fenetre.texte()


@pytest.mark.exemple("socle-05")
def test_un_lecteur_d_ecran_annonce_la_nouvelle_entreprise(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("Société Exemple")
    fenetre.touche("Enter")
    fenetre.voir("Société Exemple rejoint ta liste.")
    assert fenetre.lire(ROLE_DE_LA_NOTE, str) == "status"


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-01")
def test_un_menu_se_parcourt_au_clavier(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir("--webview2", "--force-device-scale-factor=1")
    actif = "document.activeElement.innerText"
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("Société Exemple")
    fenetre.touche("Tab")
    fenetre.touche("ArrowDown")
    fenetre.voir("Moins de 10 salariés")
    assert fenetre.lire(actif, str) == "Moins de 10 salariés"
    assert fenetre.lire(ENTOURE, bool), "le choix actif ne se voit pas"
    fenetre.touche("ArrowUp")
    assert fenetre.lire(actif, str) == "5 000 salariés et plus", "les flèches font le tour"
    fenetre.touche("Escape")
    fenetre.attendre(lambda: "Moins de" not in fenetre.texte(), "le menu fermé")
    assert fenetre.lire(actif, str).startswith("Taille"), "Échap rend le clavier au champ"
    fenetre.touche("Enter")
    fenetre.touche("Enter")
    fenetre.voir("Taille Moins de 10 salariés")
    assert fenetre.lire(actif, str).startswith("Taille")
    fenetre.touche("Enter")
    fenetre.touche("Enter")
    fenetre.voir("Taille Choisir")  # le même choix une seconde fois l'enlève
    fenetre.touche("Tab")
    fenetre.touche("Enter")
    fenetre.voir("Start-up")
    fenetre.cliquer("Le reste, si tu le connais")
    fenetre.attendre(lambda: "Start-up" not in fenetre.texte(), "le menu fermé par un clic dehors")


@pytest.mark.exemple("entreprises-11")
def test_entree_ajoute_le_domaine_sans_enregistrer_la_fiche(ouvrir: Ouvrir, essai: Essai) -> None:
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("Société Exemple")
    fenetre.choisir("Domaine")
    fenetre.remplir("Nouveau domaine", "énergie", dans="[role=menu]")
    fenetre.touche("Enter")
    fenetre.voir("Domaine Énergie")  # celui qui existe déjà, pas un second
    fenetre.touche("Enter")
    fenetre.voir("Il manque le nom du domaine.")
    fenetre.voir("Qui est-ce ?")
    fenetre.fermer()
    assert essai.noms() == []


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-12")
def test_le_champ_a_corriger_devient_actif(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("Société Exemple")
    fenetre.cliquer("Le reste, si tu le connais")
    fenetre.remplir("SIREN", "12")
    fenetre.cliquer("Le reste, si tu le connais")
    fenetre.cliquer("Enregistrer")
    fenetre.voir("9 chiffres")
    fenetre.attendre(lambda: fenetre.lire("document.activeElement.id", str) == "siren", "le SIREN")
    lie = "document.getElementById(document.activeElement.getAttribute('aria-describedby'))"
    assert "9 chiffres" in fenetre.lire(f"{lie}.innerText", str)
