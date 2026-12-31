"""La page d'une fiche dans la vraie fenêtre : le clavier, l'ordre des notes, les deux thèmes."""

from collections.abc import Callable

import pytest

from conftest import Essai, Fenetre
from ecran import ENTOURE, controler_l_ecran

Ouvrir = Callable[..., Fenetre]
ACTIF = "document.activeElement.innerText || document.activeElement.getAttribute('aria-label')"


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-22")
def test_la_question_ne_supprime_rien_par_erreur(ouvrir: Ouvrir, essai: Essai) -> None:
    """Deux fois Entrée sur « Supprimer » : la seconde tombe sur « Annuler »."""
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir("--webview2", "--force-device-scale-factor=1")
    fenetre.cliquer("Société Exemple")
    fenetre.voir("Contact à trouver")
    fenetre.aller_a("Archiver ou supprimer")
    fenetre.touche("Enter")
    fenetre.touche("ArrowUp")
    fenetre.touche("Enter")
    fenetre.voir("Supprimer définitivement la fiche ?")
    assert fenetre.lire(ACTIF, str) == "Annuler"
    assert fenetre.lire(ENTOURE, bool)
    fenetre.touche("Escape")
    fenetre.attendre(lambda: "définitivement" not in fenetre.texte(), "la question fermée")
    assert fenetre.lire(ACTIF, str) == "Archiver ou supprimer"
    fenetre.fermer()
    assert essai.noms() == ["Société Exemple"]


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-13")
def test_un_contact_s_ajoute_au_clavier(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter("Société Exemple", contact_nom="Noa Modèle")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.voir("À qui écrire Noa Modèle")
    fenetre.aller_a("Ajouter un contact")
    fenetre.touche("Enter")
    fenetre.voir("Nouveau contact")
    assert fenetre.lire(ACTIF, str) == "Nom"
    fenetre.touche("Escape")
    fenetre.voir("À qui écrire Noa Modèle")
    fenetre.aller_a("Ajouter un contact")
    fenetre.touche("Enter")
    fenetre.taper("Sacha Témoin")
    fenetre.touche("Enter")
    fenetre.voir("À qui écrire Sacha Témoin")  # celui qui vient d'être ajouté, pas le premier
    fenetre.attendre(lambda: fenetre.lire(ACTIF, str) == "Modifier", "le clavier sur « Modifier »")


@pytest.mark.exemple("entreprises-18")
def test_la_derniere_frappe_est_la_derniere_gardee(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.remplir("Mes notes", "Une")
    for lettre in " note écrite vite, puis la fiche se ferme.":
        fenetre.taper(lettre)
    fenetre.cliquer("Entreprises", dans="main")
    fenetre.cliquer("Société Exemple")
    fenetre.voir("Contact à trouver")
    note = "Une note écrite vite, puis la fiche se ferme."
    assert fenetre.valeur("Mes notes") == note
    fenetre.fermer()
    assert essai.fiche("Société Exemple")["notes"] == note


@pytest.mark.exigence("QUA-02")
@pytest.mark.exigence("QUA-03")
@pytest.mark.exemple("entreprises-06")
@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_la_fiche_se_lit(ouvrir: Ouvrir, essai: Essai, theme: str) -> None:
    long = "Anticonstitutionnellement" * 7
    essai.ajouter(
        "Société Exemple",
        activite=long,
        site_web="societe.example",
        domaines=["Énergie", long],
        contact_nom=long,
        contact_mail=f"{'a' * 150}@example.com",
        contact_fonction=long,
    )
    essai.fermer()
    fenetre = ouvrir(*(["--sombre"] if theme == "sombre" else []))
    fenetre.outil(
        "Emulation.setEmulatedMedia",
        features=[{"name": "prefers-reduced-motion", "value": "reduce"}],
    )
    fenetre.cliquer("Société Exemple")
    fenetre.voir("À qui écrire")
    controler_l_ecran(fenetre, "fiche")
    fenetre.choisir("Archiver ou supprimer")
    controler_l_ecran(fenetre, "menu de la fiche")
    fenetre.touche("Escape")
    fenetre.cliquer("Supprimer")
    controler_l_ecran(fenetre, "supprimer un contact")
    fenetre.cliquer("Annuler")
    fenetre.cliquer("Ajouter un contact")
    fenetre.cliquer("Enregistrer")
    fenetre.voir("Il manque un nom ou une adresse mail.")
    controler_l_ecran(fenetre, "nouveau contact")
    fenetre.touche("Escape")
    fenetre.cliquer("Modifier la fiche")
    fenetre.voir("Modifier la fiche.")
    controler_l_ecran(fenetre, "modification")
    fenetre.choisir("Domaine")
    controler_l_ecran(fenetre, "menu des domaines")
