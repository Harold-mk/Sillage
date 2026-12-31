"""La spec d'intégration d'Entreprises : l'ensemble, sous Windows, avec de vrais fichiers."""

import random
import sqlite3
import subprocess
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

import pytest

from conftest import HOTE, Essai, Fenetre
from ecran import ENTOURE, controler_l_ecran
from sillage.socle import base as socle_base

Ouvrir = Callable[..., Fenetre]
COLONNES = (
    "Nom;Groupe;SIREN;Site web;Taille;Type;Domaine;Technologies;Contact;Fonction du contact;"
    "Mail du contact;Téléphone du contact;Source;Intérêt;Page carrières;"
    "Stagiaires de l’école;Activité;Actualité;Notes"
)
LIGNES = 1500


def ligne(numero: int) -> str:
    """Une ligne fictive, avec ses 19 cases remplies."""
    return (
        f"Société Exemple {numero};Groupe Exemple;000000000;exemple-{numero}.example;10 à 249;PME;"
        f"énergie, santé;Python;Contact {numero};Recrutement;contact{numero}@example.com;"
        "06 39 98 00 01;LinkedIn;Équipe données;exemple.example/emplois;oui;"
        f"Activité {numero};Actualité {numero};Note {numero}"
    )


@pytest.fixture
def gros(tmp_path: Path) -> Path:
    """Le fichier de 1 500 lignes de la spec."""
    fichier = tmp_path / "entreprises.csv"
    texte = "\r\n".join([COLONNES, *map(ligne, range(LIGNES))])
    fichier.write_text(texte, encoding="utf-8-sig", newline="")
    return fichier


def contenu(fichier: Path) -> list[str]:
    """Toute la base, ligne par ligne."""
    with closing(sqlite3.connect(fichier)) as base:
        return list(base.iterdump())


def importer_a_l_ecran(fenetre: Fenetre, fichier: Path) -> None:
    fenetre.ordre("choisira", "ouvrir", str(fichier))
    fenetre.cliquer("Importer un fichier")
    fenetre.cliquer("Choisir un fichier")


@pytest.mark.exigence("ENT-05")
@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-I1")
def test_un_gros_fichier_importe_deux_fois(ouvrir: Ouvrir, essai: Essai, gros: Path) -> None:
    fenetre = ouvrir()
    importer_a_l_ecran(fenetre, gros)
    fenetre.voir("1 500 lignes sur 1 500.")
    fenetre.cliquer("Importer")
    fenetre.voir("1 500 entreprises importées")
    premier = contenu(essai.fichier)
    fenetre.cliquer("Voir mes entreprises")
    fenetre.voir("1 500 entreprises.")
    importer_a_l_ecran(fenetre, gros)
    fenetre.voir("Tout est déjà là")
    fenetre.fermer()
    assert contenu(essai.fichier) == premier

    page = essai.demander("commencer_modification", numero=essai.numero("Société Exemple 1499"))
    saisie = page["page"]["saisie"]
    assert saisie["domaines"] == ["Énergie", "Santé"]
    vides = [champ for champ, valeur in saisie.items() if not valeur and "contact" not in champ]
    assert vides == []
    [contact] = essai.fiche("Société Exemple 1499")["contacts"]
    assert (contact["nom"], contact["mail"]) == ("Contact 1499", "contact1499@example.com")


def base_du_socle(fichier: Path) -> None:
    """Une base comme le Socle l'a livrée, avec trois entreprises."""
    fichier.parent.mkdir(parents=True)
    with closing(sqlite3.connect(fichier, autocommit=True)) as base:
        base.executescript(socle_base.MIGRATIONS[0].read_text(encoding="utf-8"))
        for nom, recherche in (
            ("Ateliers Morvane", "ateliers morvane"),
            ("Cœur-Exemple", "cœur-exemple"),
            ("Société Exemple", "societe exemple"),
        ):
            base.execute(
                "INSERT INTO entreprise (nom, nom_recherche) VALUES (?, ?)", (nom, recherche)
            )
        base.execute("PRAGMA user_version = 1")


def verifier_les_trois(essai: Essai) -> None:
    page = essai.lister()
    assert page["noms"] == ["Ateliers Morvane", "Cœur-Exemple", "Société Exemple"]
    assert page["a_completer"] is None
    # Le nom enregistré par le Socle se cherche avec la règle d'aujourd'hui.
    assert essai.demander("verifier_nom", nom="coeur exemple") == {"connue": "Cœur-Exemple"}


@pytest.mark.exigence("ENT-01")
@pytest.mark.exigence("SAU-04")
@pytest.mark.exemple("entreprises-I2")
def test_les_donnees_du_socle_sont_gardees(essai: Essai) -> None:
    base_du_socle(essai.fichier)
    verifier_les_trois(essai)


@pytest.mark.exigence("SAU-04")
@pytest.mark.exemple("entreprises-I2")
def test_un_arret_pendant_le_changement_de_la_base(tmp_path: Path) -> None:
    """Le programme meurt juste avant chaque ordre donné à la base, l'un après l'autre."""

    def arreter(geste: int) -> bool:
        dossier = tmp_path / str(geste)
        base_du_socle(dossier / "sillage.db")
        commande = [sys.executable, str(HOTE), str(dossier), "--arret-au-geste", str(geste)]
        code = subprocess.run(commande, timeout=40, check=False).returncode  # noqa: S603
        assert code in {0, 9}, f"au geste {geste}"
        essai = Essai(dossier)
        try:
            verifier_les_trois(essai)
        finally:
            essai.fermer()
        return code == 9

    with ThreadPoolExecutor(6) as bassin:
        morts = list(bassin.map(arreter, range(1, 49)))
    assert sum(morts) >= 15, "le changement de la base n'a presque pas été interrompu"
    assert not morts[-1], "le dernier essai va jusqu'au bout"


@pytest.mark.exigence("ENT-06")
@pytest.mark.exigence("SAU-04")
@pytest.mark.exemple("entreprises-I3")
def test_vingt_arrets_pendant_l_import(tmp_path: Path, gros: Path) -> None:
    hasard = random.Random(20)  # noqa: S311  (les mêmes instants à chaque fois)

    def arreter(tour: int) -> tuple[str, bool]:
        dossier = tmp_path / str(tour)
        journal = dossier / "sillage.db-journal"  # présent tant que SQLite écrit
        commande = [sys.executable, str(HOTE), str(dossier), "--importer", str(gros)]
        with subprocess.Popen(commande, stdout=subprocess.PIPE) as programme:  # noqa: S603
            assert programme.stdout is not None
            assert programme.stdout.readline().strip() == b'"apercu"'
            # Un tour sur deux attend l'écriture : sur un PC occupé, elle commence plus tard.
            while tour % 2 and not journal.exists() and programme.poll() is None:
                time.sleep(0.001)
            time.sleep(hasard.uniform(0, 0.1 if tour % 2 else 0.25))
            programme.kill()
        en_cours = journal.exists()
        essai = Essai(dossier)
        try:
            return essai.lister()["titre"], en_cours
        finally:
            essai.fermer()

    restes = [arreter(tour) for tour in range(20)]
    assert {titre for titre, _ in restes} <= {"Entreprises.", "1\u202f500 entreprises."}
    assert sum(en_cours for _, en_cours in restes) >= 5, "trop peu d'arrêts pendant l'écriture"


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-I4")
def test_des_fichiers_pieges(ouvrir: Ouvrir, essai: Essai, tmp_path: Path) -> None:
    temoin = tmp_path / "execute.txt"
    pieges = {
        "formule.csv": f"Nom;Notes\nSociété Exemple;=cmd|'/c echo > {temoin}'!A1",
        "code.csv": "Nom;Notes\n<img src=x onerror=\"document.title='piege'\">;x",
        "guillemet.csv": 'Nom;Notes\nAtelier Exemple;"jamais fermé\nAutre Exemple;x',
        "image.csv": "\x89PNG\r\n\x1a\n\x00\x01\x02",
        "trop-gros.csv": "Nom\n".ljust(10 * 1024 * 1024 + 1, "a"),
    }
    attendus = {
        "formule.csv": "1 ligne sur 1.",
        "code.csv": "<img src=x onerror=\"document.title='piege'\">",
        "guillemet.csv": "n’est pas un CSV lisible",
        "image.csv": "n’est pas un CSV lisible",
        "trop-gros.csv": "dépasse 10 Mo",
    }
    fenetre = ouvrir()
    fenetre.cliquer("Importer un fichier")
    for nom, texte in pieges.items():
        fichier = tmp_path / nom
        fichier.write_text(texte, encoding="utf-8" if nom != "trop-gros.csv" else "ascii")
        fenetre.ordre("choisira", "ouvrir", str(fichier))
        fenetre.cliquer("Choisir un fichier")
        fenetre.voir(attendus[nom])
        if "lisible" not in attendus[nom] and "dépasse" not in attendus[nom]:
            fenetre.touche("Escape")
            fenetre.voir("Choisis ton fichier.")
    assert fenetre.lire("document.title", str) == "Sillage"
    assert not temoin.exists()
    fenetre.fermer()
    assert essai.noms() == []


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-I4")
def test_la_fenetre_repond_pendant_une_lecture_sans_fin(ouvrir: Ouvrir, tmp_path: Path) -> None:
    fichier = tmp_path / "entreprises.csv"
    fichier.write_bytes(b"Nom\n" + b"".join(b"%d\n" % numero for numero in range(1_200_000)))
    fenetre = ouvrir("--secondes", "3")
    importer_a_l_ecran(fenetre, fichier)
    fenetre.voir("Importer. Lecture en cours.")
    fenetre.voir("Sillage lit « entreprises.csv ».")
    fenetre.cliquer("Passer en sombre")
    fenetre.attendre(lambda: fenetre.theme() == "sombre", "le thème sombre")
    assert "Lecture en cours." in fenetre.texte(), "le thème a changé pendant la lecture"
    fenetre.voir("Sillage a arrêté la lecture au bout de 20 secondes.")
    fenetre.cliquer("Choisir un fichier")
    fenetre.voir("Lecture en cours.")
    fenetre.cliquer("Arrêter la lecture")
    fenetre.voir("Choisis ton fichier.")


@pytest.mark.exigence("ENT-04")
@pytest.mark.exemple("entreprises-I5")
@pytest.mark.parametrize("codage", ["utf-8-sig", "cp1252"])
def test_le_modele_rempli_s_importe(essai: Essai, tmp_path: Path, codage: str) -> None:
    """Rempli dans Excel, puis enregistré comme Excel le propose. Excel lui-même : à la main."""
    essai.windows.a_enregistrer = tmp_path
    essai.demander("enregistrer_modele")
    modele = tmp_path / "modele-entreprises.csv"
    texte = modele.read_text(encoding="utf-8-sig") + ligne(1) + "\n"
    modele.write_text(texte, encoding=codage, newline="\r\n")
    page = essai.importer(modele)
    assert page["bloc"]["phrase"] == "1 entreprise importée"
    fiche = essai.fiche("Société Exemple 1")
    assert {info["titre"]: info["texte"] for info in fiche["infos"]} == {
        "Taille": "10 à 249 salariés",
        "Type": "PME",
        "Domaine": "Énergie, Santé",
        "Technologies": "Python",
        "Site web": "exemple-1.example",
        "Page carrières": "exemple.example/emplois",
        "Trouvée grâce à": "LinkedIn",
        "Stagiaires de l’école": "Déjà accueillis",
        "Ce qui t’intéresse": "Équipe données",
        "Groupe": "Groupe Exemple",
        "SIREN": "000 000 000",
    }
    assert (fiche["sait"], fiche["notes"]) == (["Activité 1", "Actualité 1"], "Note 1")


@pytest.mark.exigence("ENT-01")
@pytest.mark.exigence("SEC-03")
@pytest.mark.exemple("entreprises-I6")
def test_un_nom_supprime_n_est_plus_nulle_part(essai: Essai, tmp_path: Path) -> None:
    fichier = tmp_path / "temoins.csv"
    fichier.write_text(
        "Nom;Contact;Mail du contact;Notes\n"
        "Zorglub Témoin;Quetzal Témoin;quetzal@example.com;Mirliton\n"
        "Société Exemple;Quidam Témoin;quidam@example.com;",
        encoding="utf-8",
    )
    essai.importer(fichier)
    essai.demander("supprimer", numero=essai.numero("Zorglub Témoin"))
    [contact] = essai.fiche("Société Exemple")["contacts"]
    essai.demander("supprimer_contact", numero=contact["numero"])
    essai.fermer()
    journal = (essai.dossier / "journal.txt").read_bytes().lower()
    for lieu, texte in (("base", essai.fichier.read_bytes().lower()), ("journal", journal)):
        for mot in ("zorglub", "quetzal", "quidam", "mirliton"):
            assert mot.encode() not in texte, f"« {mot} » est encore dans : {lieu}"
    assert "société exemple" not in journal.decode("utf-8")
    assert essai.noms() == ["Société Exemple"]


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-I7")
def test_mille_cinq_cents_entreprises_sans_attendre(
    ouvrir: Ouvrir, essai: Essai, gros: Path
) -> None:
    essai.importer(gros)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.voir("1 500 entreprises.")
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")

    def duree(geste: Callable[[], None], attendu: str) -> float:
        debut = time.perf_counter()
        geste()
        fenetre.voir(attendu)
        return time.perf_counter() - debut

    assert duree(lambda: fenetre.touche("Escape"), "1 à 10 sur 1 500") < 1
    recherche = "Chercher une entreprise"
    assert duree(lambda: fenetre.remplir(recherche, "exemple 14"), "111 entreprises sur") < 1
    fenetre.cliquer("Filtrer")
    fenetre.voir("Modifier la liste")
    assert duree(lambda: fenetre.cliquer("Start-up"), "Aucun résultat.") < 1
    fenetre.ordre("choisira", "ouvrir", str(gros))
    fenetre.cliquer("Importer un fichier")
    fenetre.voir("Choisis ton fichier.")
    assert duree(lambda: fenetre.cliquer("Choisir un fichier"), "Tout est déjà là") < 5


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-I8")
def test_deposer_un_fichier(ouvrir: Ouvrir, tmp_path: Path) -> None:
    fichier = tmp_path / "Mon fichier (1) été.csv"
    fichier.write_text("Nom;Type\nSociété Exemple;PME", encoding="utf-8")
    fenetre = ouvrir()
    fenetre.cliquer("Importer un fichier")
    fenetre.voir("Dépose ton fichier ici")
    cadre = "document.querySelector('.depot').getBoundingClientRect()"
    x, y = fenetre.lire(f"[{cadre}.x + 60, {cadre}.y + 40]", list)
    donnees = {"items": [], "files": [str(fichier)], "dragOperationsMask": 1}
    for genre in ("dragEnter", "dragOver", "drop"):
        fenetre.outil("Input.dispatchDragEvent", type=genre, x=x, y=y, data=donnees)
    fenetre.voir("Importer. 1 ligne sur 1.")
    fenetre.voir("Mon fichier (1) été.csv, 1 ligne.")
    fenetre.voir("Société Exemple PME")


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-I9")
def test_tout_le_module_au_clavier(ouvrir: Ouvrir, essai: Essai, tmp_path: Path) -> None:
    fichier = tmp_path / "a.csv"
    fichier.write_text("Nom;Type\nAteliers Morvane;PME", encoding="utf-8")
    fenetre = ouvrir("--webview2", "--force-device-scale-factor=1")
    fenetre.ordre("choisira", "ouvrir", str(fichier))

    def aller(nom: str, touches: int = 12) -> None:
        fenetre.aller_a(nom, touches)
        assert fenetre.lire(ENTOURE, bool), f"« {nom} » ne se voit pas quand il est actif"

    def activer(nom: str, touches: int = 12) -> None:
        aller(nom, touches)
        fenetre.touche("Enter")

    # Ajouter, avec un choix dans un menu
    activer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("Société Exemple")
    fenetre.touche("Tab")
    fenetre.touche("Tab")
    fenetre.touche("Enter")
    fenetre.voir("Grand groupe")
    fenetre.touche("Escape")
    fenetre.attendre(lambda: "Grand groupe" not in fenetre.texte(), "le menu fermé")
    fenetre.voir("Qui est-ce ?")  # Échap n'a fermé que le menu
    fenetre.touche("Enter")
    activer("Start-up")
    fenetre.voir("Type Start-up")
    activer("Enregistrer")
    fenetre.voir("Société Exemple rejoint ta liste.")

    # Modifier, puis archiver
    activer("Société Exemple")
    fenetre.voir("Contact à trouver")
    activer("Modifier la fiche")
    fenetre.voir("Modifier la fiche.")
    fenetre.taper(" Bis")
    activer("Enregistrer", 20)  # ici, tous les champs de la fiche sont dépliés
    fenetre.voir("Modifications enregistrées.")
    activer("Archiver ou supprimer")
    activer("Archiver")
    fenetre.voir("Société Exemple Bis. Archivée.")
    activer("Entreprises")
    fenetre.voir("1 archivée")

    # Importer, puis filtrer
    activer("Importer un fichier")
    fenetre.voir("Choisis ton fichier.")
    activer("Choisir un fichier")
    fenetre.voir("1 ligne sur 1.")
    activer("Importer")
    fenetre.voir("C’est fait.")
    activer("Voir mes entreprises")
    fenetre.voir("1 entreprise. 1 à compléter.")
    activer("Filtrer")
    activer("Start-up")
    fenetre.voir("Aucun résultat.")
    aller("Tout réafficher", 40)
    fenetre.touche("Enter")
    fenetre.voir("1 entreprise. 1 à compléter.")
    fenetre.fermer()
    assert essai.noms() == ["Ateliers Morvane"]


@pytest.mark.exigence("QUA-02")
@pytest.mark.exigence("QUA-03")
@pytest.mark.exemple("entreprises-I10")
@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_chaque_ecran_du_module_se_lit(
    ouvrir: Ouvrir, essai: Essai, tmp_path: Path, theme: str
) -> None:
    """La structure et les couleurs se comparent aux dessins par des photos, à la livraison."""
    fichier = tmp_path / "a.csv"
    lignes = ["Nom;Taille;Type;Ville", "Banque Sélune;;;", ";;PME;", "Atelier Exemple;grande;PME;"]
    lignes += [f"{'Société Exemple très longue ' * 6}{numero};;;" for numero in range(12)]
    fichier.write_text("\n".join(lignes), encoding="utf-8")
    long = {"nom": "Sacha Témoin", "fonction": "Recrutement", "telephone": "06 39 98 00 01"}
    numero = essai.ajouter(
        "Énergies Lauréane", type="PME", domaines=["Énergie", "Industrie"], site_web="x.example"
    )
    essai.demander("ajouter_contact", entreprise=numero, mail=f"{'s' * 80}@example.com", **long)
    essai.demander("archiver", numero=essai.ajouter("Groupe Ormeraie", type="grand groupe"))
    essai.importer(fichier)
    essai.fermer()

    fenetre = ouvrir(*(["--sombre"] if theme == "sombre" else []))
    fenetre.outil(
        "Emulation.setEmulatedMedia",
        features=[{"name": "prefers-reduced-motion", "value": "reduce"}],
    )
    fenetre.ordre("choisira", "ouvrir", str(fichier))
    fenetre.voir("À compléter")
    fenetre.cliquer("1 archivée")
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("PME")
    fenetre.voir("Tout effacer")
    controler_l_ecran(fenetre, "liste filtrée")
    fenetre.cliquer("Modifier la liste")
    fenetre.voir("Terminé")
    controler_l_ecran(fenetre, "domaines")
    fenetre.cliquer("Tout effacer")
    fenetre.voir("Groupe Ormeraie")
    controler_l_ecran(fenetre, "liste et archives")
    fenetre.cliquer("Compléter")
    fenetre.voir("Il manque")
    fenetre.cliquer("Le reste, si tu le connais")
    fenetre.choisir("Domaine")
    controler_l_ecran(fenetre, "à compléter")
    fenetre.touche("Escape")
    fenetre.remplir("Activité", "Leur activité.")
    fenetre.touche("Escape")
    fenetre.voir("Saisie abandonnée.")
    fenetre.remplir("Chercher une entreprise", "laure")
    fenetre.cliquer("Énergies Lauréane")
    fenetre.voir("À qui écrire")
    controler_l_ecran(fenetre, "fiche")
    fenetre.cliquer("Ajouter un contact")
    fenetre.cliquer("Enregistrer")
    fenetre.voir("Il manque un nom ou une adresse mail.")
    controler_l_ecran(fenetre, "contact refusé")
    fenetre.choisir("Archiver ou supprimer", "Supprimer")
    fenetre.voir("Supprimer définitivement")
    controler_l_ecran(fenetre, "suppression")
    fenetre.cliquer("Entreprises", dans="main")
    fenetre.cliquer("Importer un fichier")
    fenetre.voir("Dépose ton fichier ici")
    controler_l_ecran(fenetre, "choix du fichier")
    fenetre.cliquer("Choisir un fichier")
    fenetre.voir("Colonne laissée de côté : ville.")
    controler_l_ecran(fenetre, "aperçu")
