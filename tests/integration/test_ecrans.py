"""Des gestes rapides dans la vraie fenêtre, qui ont déjà trompé l'écran."""

import sqlite3
from collections.abc import Callable
from contextlib import closing

import pytest

from conftest import Essai, Fenetre

Ouvrir = Callable[..., Fenetre]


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
