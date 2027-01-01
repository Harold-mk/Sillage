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


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-18")
@pytest.mark.parametrize("geste", ["Échap", "Annuler", "Entreprises"])
def test_une_note_reste_apres_une_modification_abandonnee(
    ouvrir: Ouvrir, essai: Essai, geste: str
) -> None:
    """La page d'avant se relit : sinon, la frappe suivante effacerait la note."""
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.remplir("Mes notes", "Préfèrent le mail.")
    fenetre.cliquer("Modifier la fiche")
    fenetre.voir("Modifier la fiche.")
    if geste == "Échap":
        fenetre.touche("Escape")
    else:
        fenetre.cliquer(geste, dans="main")
    fenetre.voir("Contact à trouver")
    assert fenetre.valeur("Mes notes") == "Préfèrent le mail."
    fenetre.attendre(lambda: fenetre.lire(ACTIF, str) == "Modifier la fiche", "le clavier rendu")
    fenetre.fermer()
    assert essai.fiche("Société Exemple")["notes"] == "Préfèrent le mail."


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-13")
def test_un_double_clic_n_ajoute_qu_un_contact(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.cliquer("Ajouter un contact")
    fenetre.remplir("Nom", "Sacha Témoin")
    fenetre.cliquer_deux_fois("Enregistrer")
    fenetre.voir("À qui écrire Sacha Témoin")
    fenetre.fermer()
    assert [contact["nom"] for contact in essai.fiche("Société Exemple")["contacts"]] == [
        "Sacha Témoin"
    ]


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-22")
def test_un_double_clic_supprime_sans_faux_message(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter("Société Exemple", contact_nom="Sacha Témoin")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.cliquer("Supprimer")
    fenetre.voir("Supprimer ce contact ?")
    fenetre.cliquer_deux_fois("Supprimer")
    fenetre.voir("Contact à trouver")
    fenetre.voir("Contact supprimé.")
    fenetre.choisir("Archiver ou supprimer", "Supprimer")
    fenetre.voir("Supprimer définitivement la fiche ?")
    fenetre.cliquer_deux_fois("Supprimer")
    fenetre.voir("Supprimée.")
    fenetre.ordre("js", "0")  # la réponse au second clic serait arrivée avant celle-ci
    assert "Ça n’a pas marché" not in fenetre.texte()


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
