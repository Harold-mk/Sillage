"""L'import à l'écran : ce que le clavier, la souris et une panne y font."""

import os
import signal
from collections.abc import Callable
from pathlib import Path

import pytest

from conftest import Essai, Fenetre, lecteurs
from ecran import controler_l_ecran

Ouvrir = Callable[..., Fenetre]
ACTIF = "document.activeElement.id"


def ecrire(dossier: Path, nom: str, *lignes: str) -> Path:
    fichier = dossier / nom
    fichier.write_text("\n".join(lignes), encoding="utf-8")
    return fichier


def lire(fenetre: Fenetre, fichier: Path) -> None:
    fenetre.ordre("choisira", "ouvrir", str(fichier))
    fenetre.cliquer("Choisir un fichier")


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-58")
def test_un_refus_puis_un_bon_fichier(ouvrir: Ouvrir, essai: Essai, tmp_path: Path) -> None:
    essai.ajouter("Ateliers Morvane")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.remplir("Chercher une entreprise", "zzz")
    fenetre.voir("Aucun résultat.")
    fenetre.cliquer("Importer un fichier")
    fenetre.voir("Choisis ton fichier.")
    assert fenetre.lire(ACTIF, str) == "choisir"
    lire(fenetre, ecrire(tmp_path, f"{'long ' * 30}.csv", "Ville", "Lyon"))
    fenetre.voir("Ce fichier ne passe pas.")
    fenetre.voir("n’a pas de colonne « Nom ».")
    controler_l_ecran(fenetre, "fichier refusé")
    lire(fenetre, ecrire(tmp_path, "bon.csv", "Nom", "Société Exemple"))
    fenetre.voir("1 ligne sur 1.")
    assert fenetre.lire(ACTIF, str) == "agir", "« Importer » est prêt sous le clavier"
    fenetre.touche("Enter")
    fenetre.voir("1 entreprise importée")
    controler_l_ecran(fenetre, "import fait")
    fenetre.touche("Enter")
    fenetre.voir("2 entreprises. 1 à compléter.")  # sans la recherche d'avant


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-41")
def test_un_double_clic_sur_importer_montre_le_resultat(ouvrir: Ouvrir, tmp_path: Path) -> None:
    """« Voir mes entreprises » prend la place d'« Importer » : le second clic ne l'active pas."""
    fenetre = ouvrir()
    fenetre.cliquer("Importer un fichier")
    lire(fenetre, ecrire(tmp_path, "a.csv", "Nom", "Société Exemple"))
    fenetre.voir("1 ligne sur 1.")
    cadre = "document.getElementById('agir').getBoundingClientRect()"
    x, y = fenetre.lire(f"[{cadre}.x + 20, {cadre}.y + 20]", list)
    for clic in (1, 2):
        for genre in ("mousePressed", "mouseReleased"):
            fenetre.outil(
                "Input.dispatchMouseEvent", type=genre, x=x, y=y, button="left", clickCount=clic
            )
        fenetre.voir("1 entreprise importée")
    fenetre.cliquer("Importer encore")  # la liste, si elle s'ouvrait, passerait avant
    fenetre.voir("Choisis ton fichier.")


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-55")
def test_echap_revient_d_un_pas(ouvrir: Ouvrir, tmp_path: Path) -> None:
    fenetre = ouvrir()
    fenetre.cliquer("Importer un fichier")
    lire(fenetre, ecrire(tmp_path, "a.csv", "Nom", "Société Exemple"))
    fenetre.voir("1 ligne sur 1.")
    fenetre.touche("Escape")
    fenetre.voir("Choisis ton fichier.")
    fenetre.attendre(lambda: fenetre.lire(ACTIF, str) == "choisir", "le clavier sur le choix")
    fenetre.touche("Escape")
    fenetre.voir("Ta liste est vide.")
    assert fenetre.lire(ACTIF, str) == "importer"


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-I4")
def test_quitter_la_page_arrete_la_lecture(ouvrir: Ouvrir, tmp_path: Path) -> None:
    """La lecture est figée : elle ne finit ni seule, ni parce que le PC est lent."""
    fenetre = ouvrir("--lecture-figee")
    fenetre.cliquer("Importer un fichier")
    fichier = ecrire(tmp_path, "a.csv", "Nom", "Société Exemple")
    lire(fenetre, fichier)
    fenetre.voir("Lecture en cours.")
    controler_l_ecran(fenetre, "lecture")
    assert lecteurs(fichier)
    fenetre.cliquer("Entreprises", dans="main")
    fenetre.voir("Ta liste est vide.")
    restes = lecteurs(fichier)
    for numero in restes.split():  # un programme figé resterait là pour toujours
        os.kill(int(numero), signal.SIGTERM)
    assert not restes
    fenetre.cliquer("Importer un fichier")
    fenetre.voir("Choisis ton fichier.")


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-I8")
def test_un_fichier_lache_a_cote(ouvrir: Ouvrir, tmp_path: Path) -> None:
    """Sans cette retenue, la fenêtre montrerait le fichier à la place de Sillage."""
    fichier = ecrire(tmp_path, "a.csv", "Nom", "Société Exemple")
    donnees = {"items": [], "files": [str(fichier)], "dragOperationsMask": 1}
    fenetre = ouvrir()
    fenetre.voir("Ta liste est vide.")
    fenetre.ordre(
        "js",
        "window.addEventListener('dragover', (e) =>"
        " { window.vu = `${e.defaultPrevented} ${e.dataTransfer.dropEffect}`; }); 0",
    )

    def survoler(x: float, y: float) -> str:
        for genre in ("dragEnter", "dragOver", "dragCancel"):
            fenetre.outil("Input.dispatchDragEvent", type=genre, x=x, y=y, data=donnees)
        return fenetre.lire("window.vu", str)

    assert survoler(40, 500) == "true none", "la page refuse le fichier"
    fenetre.cliquer("Importer un fichier")
    fenetre.voir("Dépose ton fichier ici")
    assert survoler(40, 500) == "true none"
    cadre = "document.querySelector('.depot').getBoundingClientRect()"
    x, y = fenetre.lire(f"[{cadre}.x + 60, {cadre}.y + 40]", list)
    assert survoler(x, y) == "true copy", "la zone prévue l'accepte"


@pytest.mark.exemple("entreprises-63")
def test_le_refus_du_pc_se_dit_dans_le_bloc(ouvrir: Ouvrir, essai: Essai, tmp_path: Path) -> None:
    essai.ajouter("Ateliers Morvane")
    essai.fermer()
    essai.fichier.chmod(0o400)
    try:
        fenetre = ouvrir()
        fenetre.cliquer("Importer un fichier")
        lire(fenetre, ecrire(tmp_path, "a.csv", "Nom", "Société Exemple"))
        fenetre.cliquer("Importer")
        fenetre.voir(
            "Prêt à importer 1 entreprise 1 nouvelle, à compléter plus tard. Pas enregistré"
        )
        fenetre.voir("1 ligne sur 1.")
        fenetre.fermer()
    finally:
        essai.fichier.chmod(0o600)


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-54")
def test_chaque_groupe_a_ses_pages(ouvrir: Ouvrir, essai: Essai, tmp_path: Path) -> None:
    connues = [f"Société Exemple {numero}" for numero in range(12)]
    for nom in connues:
        essai.ajouter(nom)
    essai.fermer()
    nouvelles = [f"Atelier {numero}" for numero in range(25)]
    fenetre = ouvrir()
    fenetre.cliquer("Importer un fichier")
    lire(fenetre, ecrire(tmp_path, "a.csv", "Nom", *connues, *nouvelles))
    fenetre.voir("1 à 10 sur 12")
    fenetre.cliquer("Suivante", dans="[aria-labelledby=groupe-nouvelles]")
    fenetre.voir("11 à 20 sur 25")
    fenetre.cliquer("Suivante", dans="[aria-labelledby=groupe-connues]")
    fenetre.voir("11 à 12 sur 12")
    fenetre.voir("11 à 20 sur 25")
    fenetre.cliquer("Importer")
    fenetre.voir("37 entreprises importées")
    fenetre.voir("1 à 10 sur 12")


@pytest.mark.exigence("ENT-04")
@pytest.mark.exemple("entreprises-39")
@pytest.mark.exemple("entreprises-64")
def test_enregistrer_le_modele(ouvrir: Ouvrir, tmp_path: Path) -> None:
    fenetre = ouvrir()
    fenetre.cliquer("Importer un fichier")
    fenetre.cliquer("Télécharger le modèle")  # puis l'utilisateur renonce
    fenetre.ordre("choisira", "enregistrer", str(tmp_path))
    fenetre.cliquer("Télécharger le modèle")
    fenetre.voir("Modèle enregistré : modele-entreprises.csv")
    modele = tmp_path / "modele-entreprises.csv"
    assert modele.exists()
    modele.chmod(0o400)
    fenetre.cliquer("Télécharger le modèle")
    fenetre.voir("est sans doute ouvert dans Excel. Ferme-le, puis réessaie.")
    modele.chmod(0o600)


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-40")
def test_un_double_clic_n_ouvre_qu_une_fenetre_de_windows(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    fenetre.cliquer("Importer un fichier")
    fenetre.voir("Choisis ton fichier.")
    fenetre.ordre(
        "js",
        """(() => {
          const api = window.pywebview.api, demander = api.demander;
          window.choix = 0;
          api.demander = (message) => {
            window.choix += message.action === "choisir_fichier";
            return demander(message);
          };
        })()""",
    )
    cadre = "document.getElementById('choisir').getBoundingClientRect()"
    x, y = fenetre.lire(f"[{cadre}.x + 20, {cadre}.y + 20]", list)
    for clic in (1, 2):
        for genre in ("mousePressed", "mouseReleased"):
            fenetre.outil(
                "Input.dispatchMouseEvent", type=genre, x=x, y=y, button="left", clickCount=clic
            )
    fenetre.cliquer("Télécharger le modèle")  # les demandes d'avant ont eu leur réponse
    assert fenetre.lire("window.choix", int) == 1


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-I8")
def test_lacher_a_cote_ne_fait_rien(ouvrir: Ouvrir, tmp_path: Path) -> None:
    fichier = ecrire(tmp_path, "a.csv", "Nom", "Société Exemple")
    donnees = {"items": [], "files": [str(fichier)], "dragOperationsMask": 1}
    fenetre = ouvrir()
    fenetre.cliquer("Importer un fichier")
    fenetre.voir("Dépose ton fichier ici")
    fenetre.ordre(
        "js",
        "window.lache = ''; window.addEventListener('drop', (e) =>"
        " { window.lache = `retenu : ${e.defaultPrevented}`; }); 0",
    )
    for genre in ("dragEnter", "dragOver"):
        fenetre.outil("Input.dispatchDragEvent", type=genre, x=40, y=500, data=donnees)
    fenetre.ordre(
        "js",
        "document.body.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true,"
        " dataTransfer: (() => { const d = new DataTransfer();"
        " d.items.add(new File(['Nom'], 'a.csv')); return d; })() })); 0",
    )
    assert fenetre.lire("window.lache", str) == "retenu : true"
    fenetre.voir("Importer. Choisis ton fichier.")
