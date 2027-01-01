"""La liste dans la vraie fenêtre : la recherche, les pages, les archivées, les deux thèmes."""

import sqlite3
from collections.abc import Callable
from contextlib import closing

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


def etats(fenetre: Fenetre, sans_fin: bool) -> set[str]:
    """« running » ou « paused », pour ce qui bouge sans fin ou pour ce qui arrive."""
    egal = "===" if sans_fin else "!=="
    return set(
        fenetre.lire(
            "document.getAnimations().filter((a) => a.effect.target.closest('.entete')"
            f" && a.effect.getTiming().iterations {egal} Infinity).map((a) => a.playState)",
            list,
        )
    )


def animer(fenetre: Fenetre) -> None:
    """Tout bouge, et la vraie souris du PC ne réveille rien si elle passe sous la fenêtre."""
    fenetre.outil(
        "Emulation.setEmulatedMedia",
        features=[{"name": "prefers-reduced-motion", "value": "no-preference"}],
    )
    fenetre.ordre(
        "js", "window.addEventListener('pointermove', (e) => e.stopPropagation(), true); 0"
    )


@pytest.mark.exigence("QUA-02")
@pytest.mark.exemple("entreprises-24")
@pytest.mark.parametrize("page", ["", "Ajouter une entreprise", "Importer un fichier"])
def test_chaque_dessin_dort_pendant_la_frappe(ouvrir: Ouvrir, page: str) -> None:
    fenetre = ouvrir()
    animer(fenetre)
    fenetre.voir("Ta liste est vide.")
    if page:
        fenetre.cliquer(page)
        fenetre.attendre(lambda: "Ta liste est vide." not in fenetre.texte(), page)
    fenetre.attendre(lambda: etats(fenetre, sans_fin=True) == {"running"}, "les dessins éveillés")
    fenetre.remplir("Chercher une entreprise", "exempl")
    fenetre.lettre("e")
    fenetre.attendre(lambda: etats(fenetre, sans_fin=True) == {"paused"}, "les dessins endormis")


@pytest.mark.exigence("ENT-03")
@pytest.mark.exigence("QUA-02")
@pytest.mark.exemple("entreprises-24")
def test_ce_qui_arrive_pendant_la_frappe_se_voit(ouvrir: Ouvrir, essai: Essai) -> None:
    """La frappe endort les dessins, pas l'apparition du titre ni celle d'un dessin."""
    for nom in ("Société Exemple", "Ateliers Morvane"):
        essai.ajouter(nom)
    essai.fermer()
    fenetre = ouvrir()
    animer(fenetre)

    def apparait(quoi: str) -> None:
        eclat = f"getComputedStyle(document.querySelector('{quoi}')).opacity"
        fenetre.attendre(lambda: fenetre.lire(eclat, str) == "1", f"{quoi}, bien visible")

    fenetre.remplir("Chercher une entreprise", "exempl")
    fenetre.lettre("e")
    fenetre.voir("1 entreprise sur 2.")
    apparait(".titre > span")
    assert etats(fenetre, sans_fin=True) == {"paused"}, "les dessins dorment pendant la frappe"

    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.lettre("a")
    fenetre.touche("Enter")
    fenetre.voir("rejoint ta liste.")
    apparait(".dessin")
    assert "running" not in etats(fenetre, sans_fin=True)
    assert "paused" not in etats(fenetre, sans_fin=False)


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-I9")
def test_echap_ferme_les_filtres_puis_rien_d_autre(ouvrir: Ouvrir, essai: Essai) -> None:
    """Ce qui s'est ouvert en dernier se ferme d'abord, où que soit le clavier."""
    essai.ajouter("Société Exemple", type="PME")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("PME")
    fenetre.voir("1 entreprise sur 1.")
    fenetre.cliquer("Modifier la liste")
    fenetre.cliquer("Supprimer le domaine Médias")  # le clavier n'est plus nulle part
    fenetre.touche("Escape")
    fenetre.voir("Modifier la liste")
    fenetre.voir("Médias")
    assert fenetre.lire(ACTIF, str) == "Modifier la liste"
    fenetre.touche("Escape")
    fenetre.attendre(lambda: "Médias" not in fenetre.texte(), "le panneau fermé")
    assert fenetre.lire(ACTIF, str) == "Filtrer"
    fenetre.voir("1 entreprise sur 1.")  # le filtre, lui, reste posé
    fenetre.touche("Enter")
    fenetre.voir("Médias")
    fenetre.remplir("Chercher une entreprise", "exemple")
    fenetre.touche("Escape")
    fenetre.attendre(lambda: "Médias" not in fenetre.texte(), "le panneau fermé, depuis ailleurs")
    assert fenetre.valeur("Chercher une entreprise") == "exemple"


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-10")
def test_la_liste_d_avant_se_relit(ouvrir: Ouvrir, essai: Essai) -> None:
    """Entre la saisie abandonnée et sa reprise, un domaine a changé de nom."""
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.remplir("Nom", "Ateliers Morvane")
    fenetre.touche("Escape")
    fenetre.voir("Saisie abandonnée.")
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("Modifier la liste")
    fenetre.remplir("Nouveau domaine", "Presse")
    fenetre.cliquer("Terminé")
    fenetre.voir("Modifier la liste")
    fenetre.cliquer("Reprendre")
    fenetre.voir("Qui est-ce ?")
    fenetre.touche("Escape")
    fenetre.cliquer("Filtrer")
    fenetre.voir("Modifier la liste")
    fenetre.voir("Presse")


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


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-33")
def test_un_double_clic_ne_change_les_domaines_qu_une_fois(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("Modifier la liste")
    fenetre.remplir("Nouveau domaine", "cybersécurité")
    fenetre.noter_les_demandes()
    fenetre.cliquer_deux_fois("Terminé")
    fenetre.voir("Modifier la liste")
    fenetre.voir("Cybersécurité")
    assert fenetre.demandes("modifier_domaines") == 1


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-23")
@pytest.mark.exemple("entreprises-30")
def test_un_filtre_ramene_a_la_premiere_page(ouvrir: Ouvrir, essai: Essai) -> None:
    for numero in range(1, 13):
        essai.ajouter(f"Société Exemple {numero:02}", type="PME")
    essai.ajouter("Ateliers Morvane", type="start-up")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Suivante")
    fenetre.voir("11 à 13 sur 13")
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("PME")
    fenetre.voir("1 à 10 sur 12")
    fenetre.cliquer("Société Exemple 01")
    fenetre.voir("Contact à trouver")
    fenetre.remplir("Chercher une entreprise", "morvane")
    fenetre.touche("Enter")
    fenetre.voir("1 entreprise sur 13.")  # une start-up : le filtre « PME » est oublié


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-26")
def test_un_filtre_qui_echoue_ne_reste_pas(ouvrir: Ouvrir, essai: Essai) -> None:
    for nom, genre in (("Société A", "PME"), ("Société B", "start-up"), ("Société C", "")):
        essai.ajouter(nom, type=genre)
    essai.ajouter("Association Exemple", type="association")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("PME")
    fenetre.voir("1 entreprise sur 4.")
    with closing(sqlite3.connect(essai.fichier, autocommit=True)) as base:
        base.execute("ALTER TABLE entreprise RENAME TO ailleurs")
        fenetre.cliquer("Start-up")
        fenetre.voir("problème imprévu")
        base.execute("ALTER TABLE ailleurs RENAME TO entreprise")
    fenetre.voir("1 entreprise sur 4.")
    fenetre.cliquer("Association")
    fenetre.voir("2 entreprises sur 4.")
    retires = "[...document.querySelectorAll('.actifs button')].map((b) => b.innerText.trim())"
    assert fenetre.lire(retires, list) == ["PME", "Association"]


@pytest.mark.exemple("entreprises-20")
def test_les_archivees_restent_ouvertes(ouvrir: Ouvrir, essai: Essai) -> None:
    """Une recherche les cache un moment, et les rend comme elles étaient."""
    essai.ajouter("Société Exemple")
    essai.demander("archiver", numero=essai.ajouter("Groupe Ormeraie"))
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("1 archivée")
    fenetre.voir("Groupe Ormeraie")
    fenetre.remplir("Chercher une entreprise", "exemple")
    fenetre.attendre(lambda: "archivée" not in fenetre.texte(), "les archivées cachées")
    fenetre.remplir("Chercher une entreprise", "")
    fenetre.voir("1 archivée Groupe Ormeraie")
