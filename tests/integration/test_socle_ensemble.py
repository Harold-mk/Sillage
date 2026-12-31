"""La spec d'intégration du Socle : l'ensemble, sous Windows, avec la vraie base."""

import re
from collections.abc import Callable
from pathlib import Path

import pytest

from conftest import Essai, Fenetre, confirmees, en_boucle
from ecran import ENTOURE, controler_l_ecran

Ouvrir = Callable[..., Fenetre]
HOTE_APPELE = re.compile(r'"url":"(?:https?|wss?)://([^/":]+)')
MICROSOFT = re.compile(r"(^|\.)(microsoft\.com|skype\.com|msedge\.net|bing\.com|windows\.com)$")


def ajouter_au_clavier(fenetre: Fenetre, nom: str) -> None:
    fenetre.aller_a("Ajouter une entreprise")
    fenetre.touche("Enter")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper(nom)
    fenetre.touche("Enter")
    fenetre.voir(f"{nom} rejoint ta liste.")


@pytest.mark.exigence("QUA-06")
@pytest.mark.exemple("socle-I1")
def test_enregistrer_puis_retrouver(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")
    ajouter_au_clavier(fenetre, "Société Exemple")
    fenetre.fermer()
    seconde = ouvrir()
    seconde.voir("1 entreprise.")
    seconde.voir("Société Exemple")


@pytest.mark.exigence("SAU-04")
@pytest.mark.exemple("socle-I2")
def test_vingt_arrets_brutaux(essai: Essai) -> None:
    annoncees: list[str] = []
    for tour in range(20):
        with en_boucle(essai.dossier) as programme:
            annoncees += confirmees(programme, combien=1 + tour % 7)
            programme.kill()
            annoncees += confirmees(programme)
        manquantes = set(annoncees) - set(essai.noms())
        essai.fermer()
        assert not manquantes, f"perdues au tour {tour}"


@pytest.mark.exigence("SEC-02")
@pytest.mark.exemple("socle-I3")
def test_sans_internet(ouvrir: Ouvrir, tmp_path: Path) -> None:
    """Internet est coupé, et le composant d'affichage note chaque adresse demandée."""
    reseau = tmp_path / "reseau.json"
    coupe = f'--proxy-server=127.0.0.1:9 --log-net-log="{reseau}"'
    fenetre = ouvrir("--webview2", coupe)
    fenetre.voir("Ta liste est vide.")
    ajouter_au_clavier(fenetre, "Société Exemple")
    assert fenetre.ordre("connexions") == []
    # Une image demandée par l'écran est refusée avant de partir.
    fenetre.ordre("js", "void (new Image().src = 'http://ecran.example.com/')")
    # Preuve que l'écoute marche : une adresse ouverte exprès par le test est bien notée.
    fenetre.outil("Page.navigate", url="http://temoin.example.com/")
    fenetre.fermer()

    assert reseau.exists(), "WebView2 n'a pas reçu les options du test"
    appeles = set(HOTE_APPELE.findall(reseau.read_text(encoding="utf-8", errors="replace")))
    assert "temoin.example.com" in appeles
    assert {hote for hote in appeles if not MICROSOFT.search(hote)} == {"temoin.example.com"}


@pytest.mark.exigence("SEC-03")
@pytest.mark.exemple("socle-I4")
def test_le_journal_ne_contient_aucun_nom(essai: Essai) -> None:
    essai.enregistrer("MotTémoin")
    essai.enregistrer("MotTémoin")
    essai.enregistrer("MotTémoin" * 30)
    essai.fermer()
    journal = (essai.dossier / "journal.txt").read_text(encoding="utf-8")
    assert "entreprise créée, n° 1" in journal
    assert "témoin" not in journal.lower()


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("socle-I5")
def test_tout_au_clavier(ouvrir: Ouvrir) -> None:
    # À 125 %, Windows arrondit un trait de 2 px à 1,6 : la mesure se fait toujours à 100 %.
    fenetre = ouvrir("--webview2", "--force-device-scale-factor=1")
    fenetre.voir("Ta liste est vide.")
    for nom in ("Passer en sombre", "Ajouter une entreprise"):
        fenetre.aller_a(nom)
        assert fenetre.lire(ENTOURE, bool), f"« {nom} » ne se voit pas quand il est actif"
    fenetre.touche("Enter")
    fenetre.voir("Qui est-ce ?")
    assert fenetre.lire(ENTOURE, bool), "le champ du nom ne se voit pas quand il est actif"
    fenetre.taper("Société Exemple")
    fenetre.aller_a("Enregistrer")
    assert fenetre.lire(ENTOURE, bool), "« Enregistrer » ne se voit pas quand il est actif"
    fenetre.touche("Enter")
    fenetre.voir("Société Exemple rejoint ta liste.")
    fenetre.aller_a("Passer en sombre")
    fenetre.touche(" ")
    fenetre.attendre(lambda: fenetre.theme() == "sombre", "le thème sombre")


@pytest.mark.exigence("QUA-02")
@pytest.mark.exigence("QUA-03")
@pytest.mark.exemple("socle-I6")
@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_chaque_ecran_se_lit(ouvrir: Ouvrir, theme: str) -> None:
    fenetre = ouvrir(*(["--sombre"] if theme == "sombre" else []))
    fenetre.outil(
        "Emulation.setEmulatedMedia",
        features=[{"name": "prefers-reduced-motion", "value": "reduce"}],
    )
    fenetre.voir("Ta liste est vide.")
    controler_l_ecran(fenetre, "liste vide")
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    controler_l_ecran(fenetre, "saisie")
    fenetre.touche("Enter")
    fenetre.voir("Il manque le nom.")
    controler_l_ecran(fenetre, "refus")
    fenetre.taper("Société Exemple")
    fenetre.touche("Enter")
    fenetre.voir("Société Exemple rejoint ta liste.")
    controler_l_ecran(fenetre, "liste remplie")
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("societe exemple")
    fenetre.voir("Déjà dans ta liste")
    fenetre.voir("Tu la connais déjà.")  # QUA-03 : l'alerte se lit, sans la couleur
    controler_l_ecran(fenetre, "doublon")


@pytest.mark.exemple("socle-I7")
def test_les_vraies_donnees_ne_sont_jamais_ouvertes(ouvrir: Ouvrir, tmp_path: Path) -> None:
    local = tmp_path / "local"
    local.mkdir()
    fenetre = ouvrir(LOCALAPPDATA=str(local))
    fenetre.voir("Ta liste est vide.")
    ajouter_au_clavier(fenetre, "Société Exemple")
    fenetre.fermer()
    assert (tmp_path / "essai" / "sillage.db").exists()
    assert not [chemin for chemin in local.rglob("*") if "sillage" in chemin.name.lower()]
