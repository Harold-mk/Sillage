"""Les fiches importées à compléter : la liste, le rappel au fil de la saisie, et « Annuler »."""

import sqlite3
from collections.abc import Callable

import pytest

from conftest import JOUR, Essai, Fenetre
from ecran import controler_l_ecran

Ouvrir = Callable[..., Fenetre]
ACTIF = "document.activeElement.id"
CONTACT = "section[aria-label='Un contact']"


def importees(essai: Essai, *noms: str) -> None:
    """Des fiches comme l'import les range : le nom seul, et le rappel."""
    numeros = [essai.ajouter(nom) for nom in noms]
    essai.fermer()
    with sqlite3.connect(essai.fichier) as base:
        for numero in numeros:
            base.execute(
                "UPDATE entreprise SET a_completer = 1, importee_le = ? WHERE id = ?",
                (JOUR.isoformat(), numero),
            )
    base.close()


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-38")
def test_voir_toutes_celles_a_completer(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter("Association Exemple", type="association")
    importees(essai, *[f"Société Exemple {numero}" for numero in range(1, 6)])
    fenetre = ouvrir()
    fenetre.voir("À compléter 5 fiches Voir les 5")
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("Association")
    fenetre.voir("1 entreprise sur 6.")
    fenetre.cliquer("Voir les 5")
    fenetre.voir("5 entreprises sur 6.")
    assert "5 fiches" not in fenetre.texte()
    fenetre.cliquer("Retirer le filtre À compléter")
    fenetre.voir("6 entreprises. 5 à compléter.")


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-34")
@pytest.mark.exemple("entreprises-37")
def test_masquer_puis_annuler_rend_la_saisie(ouvrir: Ouvrir, essai: Essai) -> None:
    importees(essai, "Société Exemple")
    fenetre = ouvrir()
    fenetre.cliquer("Compléter", dans=".tableau")
    fenetre.voir("Il manque la taille, le type et le domaine")
    fenetre.choisir("Type", "PME")
    fenetre.voir("Il manque la taille et le domaine")
    fenetre.remplir("Activité", "Une activité écrite avant de masquer.")
    fenetre.cliquer("Masquer le rappel")
    fenetre.voir("Rappel masqué.")
    assert "À compléter" not in fenetre.texte()
    fenetre.cliquer("Annuler")
    fenetre.voir("Il manque la taille et le domaine")
    assert fenetre.valeur("Activité") == "Une activité écrite avant de masquer."
    fenetre.touche("Escape")
    fenetre.voir("1 à compléter.")
    assert str(fenetre.lire(ACTIF, str)).startswith("completer-")
    fenetre.fermer()
    assert essai.fiche("Société Exemple")["infos"] == []
    assert essai.lister()["a_completer"]["nombre"] == "1 fiche", "le rappel est revenu"


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-67")
def test_le_rappel_masque_ne_cache_rien_d_autre(ouvrir: Ouvrir, essai: Essai) -> None:
    """Le contact écrit reste là, le bloc ne réclame plus rien, et la saisie se reprend."""
    importees(essai, "Société Exemple")
    fenetre = ouvrir()
    fenetre.cliquer("Compléter", dans=".tableau")
    fenetre.remplir("Nom", "Sacha Témoin", dans=CONTACT)
    fenetre.noter_les_demandes()
    fenetre.cliquer_deux_fois("Masquer le rappel")
    fenetre.voir("Rappel masqué.")
    assert fenetre.demandes("masquer_rappel") == 1
    assert fenetre.valeur("Nom", dans=CONTACT) == "Sacha Témoin"
    assert "Il manque" not in fenetre.texte()
    fenetre.cliquer("Annuler")
    fenetre.voir("Il manque la taille, le type et le domaine")
    assert "Rappel masqué." not in fenetre.texte()
    fenetre.cliquer("Masquer le rappel")
    fenetre.voir("Rappel masqué.")
    fenetre.touche("Escape")
    fenetre.voir("Saisie abandonnée.")
    fenetre.cliquer("Reprendre")
    fenetre.voir("Modifier la fiche.")
    assert fenetre.valeur("Nom", dans=CONTACT) == "Sacha Témoin"


@pytest.mark.exigence("QUA-02")
@pytest.mark.exigence("QUA-03")
@pytest.mark.exemple("entreprises-34")
@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_les_fiches_a_completer_se_lisent(ouvrir: Ouvrir, essai: Essai, theme: str) -> None:
    importees(essai, *[f"{'Anticonstitutionnellement' * 7} {numero}" for numero in range(4)])
    fenetre = ouvrir(*(["--sombre"] if theme == "sombre" else []))
    fenetre.outil(
        "Emulation.setEmulatedMedia",
        features=[{"name": "prefers-reduced-motion", "value": "reduce"}],
    )
    fenetre.voir("Voir les 4")
    controler_l_ecran(fenetre, "à compléter")
    fenetre.cliquer("Compléter")
    fenetre.voir("Il manque la taille, le type et le domaine")
    controler_l_ecran(fenetre, "formulaire à compléter")


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-65")
def test_le_refus_du_pc_garde_le_rappel(ouvrir: Ouvrir, essai: Essai) -> None:
    importees(essai, "Société Exemple")
    essai.fichier.chmod(0o400)
    try:
        fenetre = ouvrir()
        fenetre.cliquer("Compléter", dans=".tableau")
        fenetre.voir("Il manque la taille, le type et le domaine")
        fenetre.cliquer("Masquer le rappel")
        fenetre.voir("Pas enregistré : ton PC refuse l’écriture.")
        fenetre.voir("Il manque la taille, le type et le domaine")
        fenetre.fermer()
    finally:
        essai.fichier.chmod(0o600)
