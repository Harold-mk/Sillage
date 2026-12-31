"""La liste dans la vraie fenêtre : la recherche, les pages, les archivées, les deux thèmes."""

from collections.abc import Callable

import pytest

from conftest import Essai, Fenetre
from ecran import controler_l_ecran

Ouvrir = Callable[..., Fenetre]
ACTIF = "document.activeElement.getAttribute('aria-label') || document.activeElement.innerText"


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-23")
def test_les_pages_se_tournent_au_clavier(ouvrir: Ouvrir, essai: Essai) -> None:
    """« Suivante » disparaît à la dernière page : le clavier reste sur le numéro de la page."""
    for numero in range(1, 13):
        essai.ajouter(f"Société Exemple {numero:02}")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.voir("1 à 10 sur 12")
    assert "Précédente" not in fenetre.texte()
    fenetre.aller_a("Suivante", touches=30)
    fenetre.touche("Enter")
    fenetre.voir("11 à 12 sur 12")
    assert "Suivante" not in fenetre.texte()
    assert fenetre.lire(ACTIF, str) == "Page 2 sur 2"


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-24")
def test_la_recherche_suit_la_frappe(ouvrir: Ouvrir, essai: Essai) -> None:
    for nom in ("Société Exemple", "Société Modèle", "Association Exemple"):
        essai.ajouter(nom)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.remplir("Chercher une entreprise", "s")
    for lettre in "ociete m":
        fenetre.taper(lettre)
    fenetre.voir("1 entreprise sur 3.")
    fenetre.voir("Société Modèle")
    assert fenetre.valeur("Chercher une entreprise") == "societe m"
    assert fenetre.lire(ACTIF, str) == "Chercher une entreprise"


@pytest.mark.exemple("entreprises-20")
def test_remettre_depuis_la_liste(ouvrir: Ouvrir, essai: Essai) -> None:
    """La liste reste où elle est, et « Annuler » range de nouveau la fiche."""
    essai.ajouter("Société Exemple")
    essai.demander("archiver", numero=essai.ajouter("Société Modèle"))
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("1 archivée")
    fenetre.voir("Archivée le 12 janv.")
    fenetre.cliquer("Remettre")
    fenetre.voir("2 entreprises.")
    assert "archivée" not in fenetre.texte()
    fenetre.cliquer("Annuler")
    fenetre.voir("1 entreprise.")
    fenetre.fermer()
    assert essai.noms() == ["Société Exemple"]


@pytest.mark.exigence("QUA-02")
@pytest.mark.exigence("QUA-03")
@pytest.mark.exemple("entreprises-23")
@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_la_liste_se_lit(ouvrir: Ouvrir, essai: Essai, theme: str) -> None:
    long = "Anticonstitutionnellement" * 7
    essai.ajouter(long, type="PME", domaines=["Énergie", long], contact_nom=long)
    essai.demander("archiver", numero=essai.ajouter(f"{long} 2", domaines=["Énergie", long]))
    for numero in range(1, 12):
        essai.ajouter(f"Société Exemple {numero}")
    essai.fermer()
    fenetre = ouvrir(*(["--sombre"] if theme == "sombre" else []))
    fenetre.outil(
        "Emulation.setEmulatedMedia",
        features=[{"name": "prefers-reduced-motion", "value": "reduce"}],
    )
    fenetre.cliquer("1 archivée")
    fenetre.voir("Remettre")
    controler_l_ecran(fenetre, "liste")
    fenetre.remplir("Chercher une entreprise", "zzz")
    fenetre.voir("Rien ne correspond à cette recherche.")
    controler_l_ecran(fenetre, "aucun résultat")
