"""Le thème, et l'ouverture quand la base manque ou refuse d'écrire."""

import sqlite3
from pathlib import Path

import pytest

from conftest import Essai, FauxWindows
from sillage import demarrage
from sillage.socle import fenetre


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


@pytest.mark.exemple("socle-19")
def test_un_theme_qui_echoue_reste_celui_de_l_ecran(essai: Essai) -> None:
    assert essai.sillage.base is not None
    essai.sillage.base.execute("ALTER TABLE reglage RENAME TO ailleurs")
    with pytest.raises(sqlite3.OperationalError):
        essai.demander("changer_theme")
    assert essai.demander("ouvrir")["theme"] == "clair"
    essai.sillage.base.execute("ALTER TABLE ailleurs RENAME TO reglage")
    assert essai.demander("changer_theme") == {"theme": "sombre"}


@pytest.mark.exemple("socle-20")
def test_le_dossier_lui_meme_est_refuse(tmp_path: Path) -> None:
    (tmp_path / "occupe").write_text("un fichier, pas un dossier")
    windows = FauxWindows()
    assert demarrage.principal([str(tmp_path / "occupe" / "essai")], windows) == 1
    assert "créer ton fichier de données" in windows.messages[0]


@pytest.mark.exemple("socle-21")
def test_un_ecran_absent_se_dit(essai: Essai, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(fenetre, "PAGE", essai.dossier / "absente.html")
    assert demarrage.principal([str(essai.dossier)], essai.windows) == 1
    assert "problème imprévu" in essai.windows.messages[0]
    journal = (essai.dossier / "journal.txt").read_text(encoding="utf-8")
    assert journal.splitlines()[-1].endswith("erreur imprévue, FileNotFoundError")


@pytest.mark.exemple("socle-21")
def test_des_donnees_deja_la_ne_sont_pas_a_creer(essai: Essai) -> None:
    essai.enregistrer("Société Exemple")
    essai.fermer()
    avant = essai.fichier.read_bytes()
    journal = essai.dossier / "journal.txt"
    journal.unlink()
    journal.mkdir()  # le PC refuse alors d'ouvrir le journal
    assert demarrage.principal([str(essai.dossier)], essai.windows) == 1
    assert "problème imprévu" in essai.windows.messages[0]
    assert essai.fichier.read_bytes() == avant
