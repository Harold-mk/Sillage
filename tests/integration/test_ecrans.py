"""Des gestes rapides dans la vraie fenêtre, qui ont déjà trompé l'écran."""

from collections.abc import Callable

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
