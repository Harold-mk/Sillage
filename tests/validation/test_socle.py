"""Les 22 exemples de la spec du Socle, dans le même ordre."""

import os
import signal
import sqlite3
import subprocess
import sys
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import pytest
import webview

from conftest import Essai, FauxWindows, Fenetre, confirmees, en_boucle
from sillage import demarrage
from sillage.socle import base as socle_base

Ouvrir = Callable[..., Fenetre]
MORVANE, LAUREANE, EXEMPLE = "Ateliers Morvane", "Énergies Lauréane", "Société Exemple"


# ---------- Ouvrir Sillage ----------
@pytest.mark.exemple("socle-01")
def test_premier_lancement(ouvrir: Ouvrir) -> None:
    ouvrir().voir("Entreprises. Ta liste est vide.")


@pytest.mark.exemple("socle-02")
def test_deuxieme_lancement_ramene_la_fenetre(ouvrir: Ouvrir, tmp_path: Path) -> None:
    fenetre = ouvrir()
    fenetre.ordre("réduire")
    fenetre.attendre(lambda: fenetre.ordre("réduite"), "la fenêtre réduite")
    second = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "sillage.demarrage", str(tmp_path / "essai")],
        timeout=20,
        check=False,
    )
    assert second.returncode == 0
    fenetre.attendre(lambda: not fenetre.ordre("réduite"), "la fenêtre revenue devant")


@pytest.mark.exemple("socle-03")
def test_windows_en_sombre(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir("--sombre")
    fenetre.voir("Ta liste est vide.")
    assert fenetre.theme() == "sombre"


@pytest.mark.exemple("socle-04")
def test_le_theme_choisi_est_garde(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")
    assert fenetre.theme() == "clair"
    fenetre.cliquer("Passer en sombre")
    fenetre.attendre(lambda: fenetre.theme() == "sombre", "le thème sombre")
    fenetre.fermer()
    seconde = ouvrir()
    seconde.voir("Ta liste est vide.")
    assert seconde.theme() == "sombre"


# ---------- Enregistrer une entreprise ----------
@pytest.mark.exemple("socle-05")
def test_une_entreprise_rejoint_la_liste(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Nouvelle entreprise. Qui est-ce ?")
    fenetre.taper(MORVANE)
    fenetre.touche("Enter")
    fenetre.voir("1 entreprise.")
    fenetre.voir("Ateliers Morvane rejoint ta liste.")


@pytest.mark.exemple("socle-06")
@pytest.mark.parametrize("nom", ["", "   "])
def test_il_manque_le_nom(essai: Essai, nom: str) -> None:
    assert essai.enregistrer(nom) == {"etat": "refusee", "message": "Il manque le nom."}
    assert essai.noms() == []


@pytest.mark.exemple("socle-07")
def test_les_espaces_en_trop_partent(essai: Essai) -> None:
    essai.enregistrer("   Société   Exemple  ")
    assert essai.noms() == [EXEMPLE]


@pytest.mark.exemple("socle-08")
def test_deja_dans_la_liste(essai: Essai) -> None:
    essai.enregistrer(EXEMPLE)
    saisie = "societe exemple SAS"
    assert essai.demander("verifier_nom", nom=saisie) == {"connue": EXEMPLE}
    assert essai.enregistrer(saisie) == {"etat": "connue", "connue": EXEMPLE}
    assert essai.noms() == [EXEMPLE]
    assert essai.enregistrer(saisie, autre=True)["etat"] == "enregistree"
    assert len(essai.noms()) == 2


@pytest.mark.exemple("socle-08")
def test_l_alerte_propose_c_en_est_une_autre(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.enregistrer(EXEMPLE)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.voir("1 entreprise.")
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("societe exemple SAS")
    fenetre.voir("Déjà dans ta liste Société Exemple")
    fenetre.cliquer("C’en est une autre")
    fenetre.voir("Le nom suffit")
    fenetre.cliquer("Enregistrer")
    fenetre.voir("2 entreprises.")


@pytest.mark.exemple("socle-08")
def test_l_alerte_revient_si_le_nom_change(ouvrir: Ouvrir, essai: Essai) -> None:
    for nom in (EXEMPLE, MORVANE):
        essai.enregistrer(nom)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper(EXEMPLE)
    fenetre.voir("Déjà dans ta liste Société Exemple")
    fenetre.cliquer("C’en est une autre")
    fenetre.voir("Le nom suffit")
    fenetre.ordre("js", "document.querySelector('main form input').select()")
    fenetre.taper("ateliers morvane SAS")
    fenetre.touche("Enter")
    fenetre.voir("Déjà dans ta liste Ateliers Morvane")
    fenetre.fermer()
    assert essai.noms() == [MORVANE, EXEMPLE]


@pytest.mark.exemple("socle-09")
def test_un_nom_proche_n_alerte_pas(essai: Essai) -> None:
    essai.enregistrer(EXEMPLE)
    assert essai.demander("verifier_nom", nom="Société Exemplaire") == {"connue": None}
    assert essai.enregistrer("Société Exemplaire")["etat"] == "enregistree"


@pytest.mark.exemple("socle-10")
def test_echap_revient_a_la_liste(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper(MORVANE)
    fenetre.touche("Escape")
    fenetre.voir("Entreprises. Ta liste est vide.")


@pytest.mark.exemple("socle-11")
def test_un_nom_trop_long(essai: Essai) -> None:
    message = "Ce nom est trop long : 200 caractères au plus."
    assert essai.enregistrer("a" * 201) == {"etat": "refusee", "message": message}
    assert essai.enregistrer("a" * 200)["etat"] == "enregistree"


# ---------- Retrouver la liste ----------
@pytest.mark.exemple("socle-12")
def test_la_liste_survit_a_la_fermeture(essai: Essai) -> None:
    for nom in (MORVANE, LAUREANE, EXEMPLE):
        essai.enregistrer(nom)
    essai.fermer()
    page = essai.demander("ouvrir")["page"]
    assert page["titre"] == "3 entreprises."
    assert sorted(page["noms"]) == sorted([MORVANE, LAUREANE, EXEMPLE])


@pytest.mark.exemple("socle-13")
def test_l_ordre_ignore_les_accents(essai: Essai) -> None:
    for nom in (LAUREANE, EXEMPLE, MORVANE):
        essai.enregistrer(nom)
    assert essai.noms() == [MORVANE, LAUREANE, EXEMPLE]


# ---------- Quand quelque chose ne va pas ----------
@pytest.mark.exemple("socle-14")
@pytest.mark.parametrize("debut", [0, 5000], ids=["tout le fichier", "une page au milieu"])
def test_un_fichier_abime_reste_intact(essai: Essai, debut: int) -> None:
    for numero in range(200):
        essai.enregistrer(f"{EXEMPLE} {numero}")
    essai.fermer()
    contenu = bytearray(essai.fichier.read_bytes())
    contenu[debut : debut + 6000] = b"abime " * 1000
    essai.fichier.write_bytes(contenu)

    page = essai.demander("ouvrir")["page"]
    assert page["genre"] == "erreur"
    assert page["titre"] == "Sillage ne peut pas lire tes données."
    assert page["sous"] == "Rien n’a été modifié."
    assert page["bouton"] == "Ouvrir le dossier"
    essai.demander("ouvrir_dossier")
    assert essai.windows.dossiers_ouverts == [essai.dossier]
    essai.fermer()
    assert essai.fichier.read_bytes() == contenu


@pytest.mark.exemple("socle-15")
def test_des_donnees_plus_recentes(essai: Essai) -> None:
    essai.enregistrer(EXEMPLE)
    essai.fermer()
    with closing(sqlite3.connect(essai.fichier)) as base:
        base.execute("PRAGMA user_version = 99")
    avant = essai.fichier.read_bytes()

    page = essai.demander("ouvrir")["page"]
    assert page["genre"] == "erreur"
    assert page["titre"] == "Tes données viennent d’une version plus récente de Sillage."
    assert page["phrase"] == "Ouvre la dernière version"
    assert page["bouton"] is None
    essai.fermer()
    assert essai.fichier.read_bytes() == avant


REFUS = "Pas enregistré : ton PC refuse l’écriture. Vérifie l’espace libre, puis réessaie."


@pytest.mark.exemple("socle-16")
def test_un_disque_plein(essai: Essai) -> None:
    essai.enregistrer(EXEMPLE)
    assert essai.sillage.base is not None
    pages = essai.sillage.base.execute("PRAGMA page_count").fetchone()[0]
    essai.sillage.base.execute(f"PRAGMA max_page_count = {pages}")
    reponses = [essai.enregistrer(f"{numero:03d}" + "a" * 190) for numero in range(100)]
    ecrites = [reponse for reponse in reponses if reponse["etat"] == "enregistree"]
    assert reponses[-1] == {"etat": "refusee", "message": REFUS}
    assert len(essai.noms()) == 1 + len(ecrites)


@pytest.mark.exemple("socle-16")
def test_le_nom_reste_a_l_ecran_si_l_ecriture_est_refusee(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.enregistrer(EXEMPLE)
    essai.fermer()
    essai.fichier.chmod(0o400)
    try:
        fenetre = ouvrir()
        fenetre.voir("1 entreprise.")
        fenetre.cliquer("Ajouter une entreprise")
        fenetre.voir("Qui est-ce ?")
        fenetre.taper(MORVANE)
        fenetre.touche("Enter")
        fenetre.voir(REFUS)
        assert fenetre.lire("document.querySelector('main form input').value", str) == MORVANE
        fenetre.fermer()
    finally:
        essai.fichier.chmod(0o600)


@pytest.mark.exigence("SAU-04")
@pytest.mark.exemple("socle-17")
def test_un_arret_brutal_ne_perd_rien_de_confirme(essai: Essai) -> None:
    with en_boucle(essai.dossier) as programme:
        annoncee = next(confirmees(programme))
        programme.kill()
    assert annoncee in essai.noms()


@pytest.mark.exemple("socle-18")
def test_webview2_absent(tmp_path: Path) -> None:
    windows = FauxWindows(webview2=False)
    assert demarrage.principal([str(tmp_path / "essai")], windows) == 1
    assert "WebView2" in windows.messages[0]
    assert "https://go.microsoft.com/fwlink/p/?LinkId=2124703" in windows.messages[0]


# ---------- Les erreurs imprévues ----------
IMPREVU = "Ça n’a pas marché : problème imprévu. Réessaie. Si cela recommence, rouvre Sillage."
CREATION_REFUSEE = (
    "Sillage n’a pas pu créer ton fichier de données : ton PC refuse l’écriture. "
    "Vérifie l’espace libre, puis rouvre Sillage."
)
PAS_OUVERT = (
    "Sillage n’a pas pu s’ouvrir : problème imprévu. Tes données n’ont pas été modifiées. "
    "Rouvre-le. Si cela recommence, ne supprime rien dans son dossier."
)
AFFICHAGE_ARRETE = (
    "L’affichage de Sillage s’est arrêté. Ce que tu avais enregistré est gardé. Rouvre Sillage."
)


def renommer(fichier: Path, table: str, nouveau: str) -> None:
    """Une panne que Sillage ne prévoit pas : une table change de nom sous ses pieds."""
    with closing(sqlite3.connect(fichier, autocommit=True)) as base:
        base.execute(f"ALTER TABLE {table} RENAME TO {nouveau}")


def lancer(dossier: Path) -> tuple[int, list[str]]:
    """Le code de fin et les messages de Windows. Une fenêtre ouverte à tort se referme."""

    def refermer(fenetre: webview.Window) -> None:
        fenetre.events.loaded.wait(15)
        fenetre.destroy()

    windows = FauxWindows()
    code = demarrage.principal([str(dossier)], windows, quand_ouverte=refermer)
    return code, [" ".join(message.split()) for message in windows.messages]


@pytest.mark.exemple("socle-19")
def test_un_enregistrement_echoue_sans_raison_prevue(ouvrir: Ouvrir, essai: Essai) -> None:
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper(MORVANE)
    renommer(essai.fichier, "entreprise", "ailleurs")
    fenetre.touche("Enter")
    fenetre.voir(IMPREVU)
    assert fenetre.lire("document.querySelector('main form input').value", str) == MORVANE
    renommer(essai.fichier, "ailleurs", "entreprise")
    fenetre.touche("Enter")
    fenetre.voir("Ateliers Morvane rejoint ta liste.")
    assert IMPREVU not in fenetre.texte()


@pytest.mark.exemple("socle-19")
def test_le_theme_ne_change_pas_sans_raison_prevue(ouvrir: Ouvrir, essai: Essai) -> None:
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")
    renommer(essai.fichier, "reglage", "ailleurs")
    fenetre.cliquer("Passer en sombre")
    fenetre.voir(IMPREVU)
    assert fenetre.theme() == "clair"
    fenetre.cliquer("Fermer")
    fenetre.attendre(lambda: IMPREVU not in fenetre.texte(), "la note fermée")


@pytest.mark.exemple("socle-19")
def test_le_dossier_ne_s_ouvre_pas(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.dossier.mkdir()
    essai.fichier.write_bytes(b"abime " * 1000)
    fenetre = ouvrir("--sans-explorateur")
    fenetre.voir("Sillage ne peut pas lire tes données.")
    fenetre.cliquer("Ouvrir le dossier")
    fenetre.voir(IMPREVU)


@pytest.mark.exemple("socle-20")
@pytest.mark.parametrize("cause", ["disque plein", "dossier protégé"])
def test_le_pc_refuse_de_creer_les_donnees(
    essai: Essai, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cause: str
) -> None:
    obstacle = essai.dossier / "sillage.db.nouveau"
    if cause == "disque plein":
        depart = socle_base.MIGRATIONS[0].read_text(encoding="utf-8")
        trop_petite = tmp_path / "001.sql"
        trop_petite.write_text(f"PRAGMA max_page_count = 1;\n{depart}", encoding="utf-8")
        monkeypatch.setattr(socle_base, "MIGRATIONS", [trop_petite])
    else:
        obstacle.mkdir(parents=True)

    assert lancer(essai.dossier) == (1, [f"Sillage {CREATION_REFUSEE}"])
    assert not essai.fichier.exists()

    monkeypatch.undo()
    if cause == "dossier protégé":
        obstacle.rmdir()
    assert essai.noms() == []


@pytest.mark.exemple("socle-21")
@pytest.mark.parametrize("table", ["reglage", "entreprise"])
def test_sillage_ne_peut_pas_s_ouvrir(essai: Essai, table: str) -> None:
    essai.enregistrer(EXEMPLE)
    essai.fermer()
    renommer(essai.fichier, table, "ailleurs")
    avant = essai.fichier.read_bytes()

    assert lancer(essai.dossier) == (1, [f"Sillage {PAS_OUVERT}"])
    assert essai.fichier.read_bytes() == avant
    journal = (essai.dossier / "journal.txt").read_text(encoding="utf-8")
    assert journal.splitlines()[-1].endswith("erreur imprévue, OperationalError")


@pytest.mark.exemple("socle-22")
@pytest.mark.parametrize("programme", ["Browser", "Renderer"], ids=["tout WebView2", "la page"])
def test_l_affichage_s_arrete(ouvrir: Ouvrir, essai: Essai, programme: str) -> None:
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper(MORVANE)
    fenetre.touche("Enter")
    fenetre.voir("1 entreprise.")
    numeros = fenetre.ordre("programmes")
    assert isinstance(numeros, dict)
    os.kill(numeros[programme], signal.SIGTERM)
    assert fenetre.fin_seule() == (1, f"Sillage {AFFICHAGE_ARRETE}")
    assert essai.noms() == [MORVANE]
    journal = (essai.dossier / "journal.txt").read_text(encoding="utf-8")
    assert "erreur imprévue, AffichageArreteError" in journal
