"""Des gestes rapides dans la vraie fenêtre, qui ont déjà trompé l'écran."""

import sqlite3
from collections.abc import Callable
from contextlib import closing

import pytest

from conftest import Essai, Fenetre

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
    fenetre.voir("rejoint ta liste.")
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
    fenetre.voir("rejoint ta liste.")
    assert fenetre.lire(ROLE_DE_LA_NOTE, str) == "status"
