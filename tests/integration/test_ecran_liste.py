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
    fenetre.cliquer("Filtrer")
    fenetre.cliquer(long)
    fenetre.voir("1 entreprise sur 12.")
    controler_l_ecran(fenetre, "filtres")
    fenetre.cliquer("Modifier la liste")
    fenetre.remplir("Nouveau domaine", "énergie")
    fenetre.cliquer("Terminé")
    fenetre.voir("« Énergie » est déjà dans la liste.")
    controler_l_ecran(fenetre, "domaines à modifier")
    fenetre.remplir("Chercher une entreprise", "zzz")
    fenetre.voir("Rien ne correspond à cette recherche.")
    controler_l_ecran(fenetre, "aucun résultat")


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-26")
def test_les_filtres_au_clavier(ouvrir: Ouvrir, essai: Essai) -> None:
    """Deux choix faits très vite comptent tous les deux, et chacun se retire."""
    for nom, genre in (("Société Exemple", "PME"), ("Société Modèle", "start-up")):
        essai.ajouter(nom, type=genre)
    essai.ajouter("Association Exemple", type="association")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.aller_a("Filtrer")
    fenetre.touche("Enter")
    fenetre.aller_a("PME")
    for touche in (" ", "Tab", " "):
        fenetre.touche(touche)
    fenetre.voir("2 entreprises sur 3.")
    fenetre.aller_a("Voir les 2", touches=40)
    fenetre.touche("Enter")
    fenetre.attendre(lambda: fenetre.lire(ACTIF, str) == "Filtrer", "le panneau fermé")
    assert "Cabinet de recrutement" not in fenetre.texte()
    fenetre.cliquer("Retirer le filtre PME")
    fenetre.voir("1 entreprise sur 3.")
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("Tout effacer")
    fenetre.voir("3 entreprises.")


@pytest.mark.exemple("entreprises-32")
@pytest.mark.exemple("entreprises-33")
def test_modifier_la_liste_des_domaines(ouvrir: Ouvrir, essai: Essai) -> None:
    """Un refus s'explique et garde ce qui est écrit ; Échap ne change rien."""
    essai.ajouter("Société Exemple", domaines=["Banque"])
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("Médias")
    fenetre.voir("Aucun résultat.")
    fenetre.cliquer("Modifier la liste")
    fenetre.voir("Terminé")
    assert not fenetre.ordre("js", "document.querySelector('[aria-label*=\"domaine Banque\"]')")
    fenetre.cliquer("Supprimer le domaine Médias")
    fenetre.remplir("Nouveau domaine", "sante")
    fenetre.touche("Enter")
    fenetre.voir("« Santé » est déjà dans la liste.")
    assert fenetre.valeur("Nouveau domaine") == "sante"
    fenetre.touche("Escape")
    fenetre.voir("Modifier la liste")
    fenetre.voir("Médias")
    fenetre.cliquer("Modifier la liste")
    fenetre.cliquer("Supprimer le domaine Médias")
    fenetre.remplir("Nouveau domaine", "cybersécurité")
    fenetre.touche("Enter")
    fenetre.voir("1 entreprise.")  # le filtre part avec le domaine supprimé
    fenetre.voir("Cybersécurité")
    assert "Médias" not in fenetre.texte()
    fenetre.fermer()
    assert "Cybersécurité" in essai.domaines()
