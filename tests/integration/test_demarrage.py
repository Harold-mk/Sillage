"""Le thème, et l'ouverture quand la base manque ou refuse d'écrire."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest

from conftest import Essai, FauxWindows
from sillage import demarrage
from sillage.socle import fenetre, windows
from sillage.socle.windows import SignalDeRetour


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


@pytest.mark.exemple("socle-21")
def test_un_sillage_qui_ne_repond_plus_se_dit(
    essai: Essai, monkeypatch: pytest.MonkeyPatch
) -> None:
    essai.enregistrer("Société Exemple")
    monkeypatch.setattr(windows, "DEMANDES", 1)
    with ThreadPoolExecutor(1) as autre_programme:
        fige = SignalDeRetour(essai.dossier)
        assert autre_programme.submit(fige.prendre_la_place).result(5)
        assert demarrage.principal([str(essai.dossier)], essai.windows) == 1
    assert "problème imprévu" in essai.windows.messages[0]
    journal = (essai.dossier / "journal.txt").read_text(encoding="utf-8")
    assert journal.splitlines()[-1].endswith("erreur imprévue, TimeoutError")


def derniere_ligne(essai: Essai) -> str:
    return (essai.dossier / "journal.txt").read_text(encoding="utf-8").splitlines()[-1]


@pytest.mark.exigence("SEC-03")
@pytest.mark.exemple("socle-14")
def test_l_ecran_des_donnees_abimees_dit_de_garder_le_fichier(essai: Essai) -> None:
    essai.dossier.mkdir()
    essai.fichier.write_bytes(b"abime " * 1000)
    assert essai.demander("ouvrir")["page"] == {
        "genre": "erreur",
        "titre": "Sillage ne peut pas lire tes données.",
        "sous": "Rien n’a été modifié.",
        "haut": "Ton fichier est intact",
        "phrase": "Regarde dans son dossier",
        "texte": "Garde ce fichier : ne le supprime pas et ne le renomme pas.",
        "bouton": "Ouvrir le dossier",
    }
    assert derniere_ligne(essai).endswith("  données refusées, DonneesIllisiblesError")


@pytest.mark.exigence("SEC-03")
@pytest.mark.exemple("socle-15")
def test_l_ecran_d_une_version_plus_recente(essai: Essai) -> None:
    assert essai.noms() == []
    essai.fermer()
    with closing(sqlite3.connect(essai.fichier)) as base:
        base.execute("PRAGMA user_version = 99")
    assert essai.demander("ouvrir")["page"] == {
        "genre": "erreur",
        "titre": "Tes données viennent d’une version plus récente de Sillage.",
        "sous": "",
        "haut": "Rien n’a été modifié",
        "phrase": "Ouvre la dernière version",
        "texte": "Celle-ci est trop ancienne pour lire tes données sans risque.",
        "bouton": None,
    }
    assert derniere_ligne(essai).endswith("  données refusées, VersionPlusRecenteError")


@pytest.mark.exigence("SEC-03")
@pytest.mark.exemple("socle-16")
@pytest.mark.parametrize("geste", ["enregistrer", "changer le thème"])
def test_un_refus_d_ecrire_se_note(essai: Essai, geste: str) -> None:
    assert essai.sillage.base is not None
    essai.sillage.base.execute("PRAGMA query_only = ON")
    if geste == "enregistrer":
        assert essai.enregistrer("Société Exemple")["etat"] == "refusee"
    else:
        essai.demander("changer_theme")
    assert derniere_ligne(essai).endswith("  écriture refusée, OperationalError")


@pytest.mark.exemple("socle-21")
def test_un_message_ouvert_ne_bloque_pas_le_lancement_suivant(tmp_path: Path) -> None:
    (tmp_path / "occupe").write_text("un fichier, pas un dossier")
    dossier = tmp_path / "occupe" / "essai"
    libres: list[bool] = []

    class WindowsLent(FauxWindows):
        """Le message reste à l'écran pendant que l'utilisateur relance Sillage."""

        def dire(self, titre: str, texte: str) -> None:
            super().dire(titre, texte)
            with ThreadPoolExecutor(1) as autre_programme:
                suivant = SignalDeRetour(dossier)
                libres.append(autre_programme.submit(suivant.prendre_la_place).result(40))

    assert demarrage.principal([str(dossier)], WindowsLent()) == 1
    assert libres == [True]
