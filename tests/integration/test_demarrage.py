"""Le thème, et l'ouverture quand la base manque ou refuse d'écrire."""

import pytest

from conftest import Essai


@pytest.mark.exemple("socle-04")
def test_la_lune_change_le_theme_et_le_garde(essai: Essai) -> None:
    essai.windows.sombre = True
    assert essai.demander("ouvrir")["theme"] == "sombre"
    assert essai.demander("changer_theme") == {"theme": "clair"}
    essai.fermer()
    assert essai.demander("ouvrir")["theme"] == "clair"


@pytest.mark.exemple("socle-16")
def test_le_theme_change_meme_si_le_pc_refuse_d_ecrire(essai: Essai) -> None:
    assert essai.sillage.base is not None
    essai.sillage.base.execute("PRAGMA query_only = ON")
    assert essai.demander("changer_theme") == {"theme": "sombre"}
    assert essai.demander("ouvrir")["theme"] == "sombre"
