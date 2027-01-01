"""Les 66 exemples de la spec Entreprises, dans le même ordre."""

import _winapi
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from conftest import Essai, Fenetre

Ouvrir = Callable[..., Fenetre]
MORVANE, LAUREANE, EXEMPLE = "Ateliers Morvane", "Énergies Lauréane", "Société Exemple"
HALDEN, CRISTAL, ORMERAIE = "Halden Énergie", "Cristal Énergie", "Groupe Ormeraie"
SACHA = {"nom": "Sacha Témoin", "fonction": "", "mail": "sacha@example.com", "telephone": ""}
NOA = {"nom": "Noa Modèle", "fonction": "", "mail": "noa@example.com", "telephone": ""}
REFUS = "Pas enregistré : ton PC refuse l’écriture. Vérifie l’espace libre, puis réessaie."


def infos(fiche: dict[str, Any]) -> dict[str, str]:
    return {info["titre"]: info["texte"] for info in fiche["infos"]}


def fiche_de_laureane(essai: Essai) -> int:
    """« Énergies Lauréane », PME de l'énergie, avec ses deux contacts."""
    numero = essai.ajouter(LAUREANE, type="PME", taille="10 à 249", domaines=["Énergie"])
    for contact in (SACHA, NOA):
        essai.demander("ajouter_contact", entreprise=numero, **contact)
    return numero


def disque_plein(essai: Essai) -> None:
    """La base ne peut plus grossir d'un octet."""
    assert essai.sillage.base is not None
    pages = essai.sillage.base.execute("PRAGMA page_count").fetchone()[0]
    essai.sillage.base.execute(f"PRAGMA max_page_count = {pages}")


# ---------- La fiche et ses contacts ----------
@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-01")
def test_une_fiche_complete_rejoint_la_liste(ouvrir: Ouvrir) -> None:
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper(LAUREANE)
    fenetre.choisir("Taille", "10 à 249 salariés")
    fenetre.choisir("Type", "PME")
    fenetre.choisir("Domaine", "Énergie")
    fenetre.touche("Escape")
    fenetre.remplir("Nom", "Sacha Témoin", dans="section[aria-label='Un contact']")
    fenetre.cliquer("Enregistrer")
    fenetre.voir("Énergies Lauréane rejoint ta liste.")
    fenetre.voir("Énergies Lauréane PME Énergie Sacha Témoin")


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-02")
def test_le_nom_suffit(essai: Essai) -> None:
    essai.ajouter(MORVANE)
    page = essai.lister()
    assert (page["titre"], page["suite"]) == ("1 entreprise.", "")
    assert page["details"][0]["a_completer"] is False
    assert page["a_completer"] is None


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-03")
def test_ouvrir_la_fiche_deja_connue(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter(EXEMPLE)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("societe exemple SAS")
    fenetre.voir("Déjà dans ta liste Société Exemple")
    fenetre.cliquer("Ouvrir sa fiche")
    fenetre.voir("Société Exemple. Fiche à remplir quand tu voudras.")
    fenetre.fermer()
    assert essai.noms() == [EXEMPLE]


@pytest.mark.exemple("entreprises-04")
def test_la_ponctuation_ne_change_pas_un_nom(essai: Essai) -> None:
    essai.ajouter("Cœur-Exemple")
    connue = {"connue": "Cœur-Exemple"}
    assert essai.demander("verifier_nom", nom="coeur exemple S.A.S.") == connue
    assert essai.saisir("coeur exemple S.A.S.")["etat"] == "connue"


@pytest.mark.exemple("entreprises-05")
def test_deja_dans_les_archives(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.demander("archiver", numero=essai.ajouter(ORMERAIE))
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper("groupe ormeraie")
    fenetre.voir("Déjà dans tes archives Groupe Ormeraie")
    fenetre.cliquer("Ouvrir sa fiche")
    fenetre.voir("Groupe Ormeraie. Archivée.")


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-06")
def test_une_fiche_qui_n_a_que_son_nom(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter(MORVANE)
    assert (essai.fiche(MORVANE)["infos"], essai.fiche(MORVANE)["sait"]) == ([], [])
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(MORVANE)
    fenetre.voir("Fiche à remplir quand tu voudras.")
    fenetre.voir("Contact à trouver")
    assert "Site web" not in fenetre.texte()


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-07")
def test_modifier_une_fiche(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter(LAUREANE, type="PME")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(LAUREANE)
    fenetre.cliquer("Modifier la fiche")
    fenetre.voir("Énergies Lauréane. Modifier la fiche.")
    fenetre.choisir("Type", "Start-up")
    fenetre.cliquer("Enregistrer")
    fenetre.voir("Modifications enregistrées.")
    fenetre.voir("Type Start-up")
    fenetre.fermer()
    assert infos(essai.fiche(LAUREANE)) == {"Type": "Start-up"}


@pytest.mark.exemple("entreprises-08")
def test_renommer_comme_une_autre(ouvrir: Ouvrir, essai: Essai) -> None:
    for nom in (EXEMPLE, MORVANE):
        essai.ajouter(nom)
    assert essai.modifier(MORVANE, nom=EXEMPLE) == {"etat": "connue", "connue": EXEMPLE}
    assert essai.noms() == [MORVANE, EXEMPLE]
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(MORVANE)
    fenetre.cliquer("Modifier la fiche")
    fenetre.voir("Modifier la fiche.")
    fenetre.remplir("Nom", EXEMPLE)
    fenetre.voir("Déjà dans ta liste Société Exemple")
    fenetre.cliquer("C’en est une autre")
    fenetre.cliquer("Enregistrer")
    fenetre.voir("Modifications enregistrées.")
    fenetre.fermer()
    assert essai.noms() == [EXEMPLE, EXEMPLE]


@pytest.mark.exemple("entreprises-09")
def test_corriger_le_nom_de_la_meme_fiche(essai: Essai) -> None:
    numero = essai.ajouter("énergies lauréane")
    assert essai.demander("verifier_renommage", numero=numero, nom=LAUREANE) == {"connue": None}
    assert essai.modifier("énergies lauréane", nom=LAUREANE)["etat"] == "enregistree"
    assert essai.noms() == [LAUREANE]


@pytest.mark.exemple("entreprises-10")
def test_une_saisie_abandonnee_se_reprend(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter(EXEMPLE)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Ajouter une entreprise")
    fenetre.voir("Qui est-ce ?")
    fenetre.taper(MORVANE)
    fenetre.choisir("Type", "PME")
    fenetre.remplir("Activité", "Des pièces en bois.")
    fenetre.touche("Escape")
    fenetre.voir("Saisie abandonnée.")
    fenetre.cliquer("Reprendre")
    fenetre.voir("Qui est-ce ?")
    fenetre.voir("Type PME")
    assert fenetre.valeur("Nom") == MORVANE
    assert fenetre.valeur("Activité") == "Des pièces en bois."
    fenetre.cliquer("Entreprises", dans="main")
    fenetre.voir("Saisie abandonnée.")

    fenetre.cliquer(EXEMPLE)
    fenetre.cliquer("Modifier la fiche")
    fenetre.voir("Modifier la fiche.")
    fenetre.remplir("Nom", MORVANE)
    fenetre.cliquer("Annuler")
    fenetre.voir("Saisie abandonnée.")
    fenetre.cliquer("Reprendre")
    fenetre.voir("Modifier la fiche.")
    assert fenetre.valeur("Nom") == MORVANE
    fenetre.fermer()
    assert essai.noms() == [EXEMPLE]


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-11")
def test_un_domaine_nouveau_nait_avec_la_fiche(ouvrir: Ouvrir, essai: Essai) -> None:
    fenetre = ouvrir()
    for sortie in ("abandon", "enregistrement"):
        fenetre.cliquer("Ajouter une entreprise")
        fenetre.voir("Qui est-ce ?")
        fenetre.taper(LAUREANE)
        fenetre.choisir("Domaine")
        fenetre.remplir("Nouveau domaine", "cybersécurité", dans="[role=menu]")
        fenetre.cliquer("Ajouter", dans="[role=menu]")
        fenetre.voir("Domaine Cybersécurité")
        fenetre.touche("Escape")  # ferme le menu
        if sortie == "abandon":
            fenetre.touche("Escape")
            fenetre.voir("Saisie abandonnée.")
            assert "Cybersécurité" not in essai.domaines()
            essai.fermer()
    fenetre.cliquer("Enregistrer")
    fenetre.voir("Énergies Lauréane rejoint ta liste.")
    fenetre.fermer()
    assert "Cybersécurité" in essai.domaines()
    assert infos(essai.fiche(LAUREANE)) == {"Domaine": "Cybersécurité"}


@pytest.mark.exemple("entreprises-12")
def test_un_siren_a_neuf_chiffres(essai: Essai) -> None:
    refus = essai.saisir(EXEMPLE, siren="123")
    assert (refus["etat"], refus["message"]) == ("refusee", "Un SIREN a 9 chiffres.")
    essai.ajouter(EXEMPLE, siren="000 000 000")
    assert infos(essai.fiche(EXEMPLE)) == {"SIREN": "000 000 000"}


@pytest.mark.exemple("entreprises-13")
def test_une_adresse_mail_sert_de_nom(essai: Essai) -> None:
    contact = {"nom": "", "fonction": "", "mail": "contact@example.com", "telephone": ""}
    essai.demander("ajouter_contact", entreprise=essai.ajouter(EXEMPLE), **contact)
    assert essai.fiche(EXEMPLE)["contacts"][0]["titre"] == "contact@example.com"
    assert essai.lister()["details"][0]["contact"] == "contact@example.com"


@pytest.mark.exemple("entreprises-14")
@pytest.mark.exemple("entreprises-15")
@pytest.mark.parametrize(
    ("champ", "valeur", "message"),
    [
        ("telephone", "06 39 98 00 01", "Il manque un nom ou une adresse mail."),
        ("mail", "alix", "L’adresse mail n’est pas valable."),
    ],
    ids=["un téléphone seul", "une adresse fausse"],
)
def test_un_contact_refuse(essai: Essai, champ: str, valeur: str, message: str) -> None:
    entreprise = essai.ajouter(EXEMPLE)
    contact = {**dict.fromkeys(("nom", "fonction", "mail", "telephone"), ""), champ: valeur}
    refus = {"etat": "refusee", "message": message}
    assert essai.demander("ajouter_contact", entreprise=entreprise, **contact) == refus
    assert essai.fiche(EXEMPLE)["contacts"] == []
    assert essai.saisir(MORVANE, **{f"contact_{champ}": valeur})["message"] == message


@pytest.mark.exemple("entreprises-16")
def test_choisir_un_contact_et_copier_son_adresse(ouvrir: Ouvrir, essai: Essai) -> None:
    fiche_de_laureane(essai)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(LAUREANE)
    fenetre.voir("À qui écrire Sacha Témoin")
    fenetre.cliquer("Noa Modèle")
    fenetre.voir("À qui écrire Noa Modèle")
    fenetre.cliquer("Copier l’adresse")
    fenetre.voir("Copiée")
    assert fenetre.ordre("copies") == ["noa@example.com"]


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-17")
def test_supprimer_un_contact(ouvrir: Ouvrir, essai: Essai) -> None:
    fiche_de_laureane(essai)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(LAUREANE)
    fenetre.cliquer("Supprimer")
    fenetre.voir("Supprimer ce contact ? Sacha Témoin")
    fenetre.cliquer("Supprimer")
    fenetre.voir("Contact supprimé.")
    fenetre.voir("À qui écrire Noa Modèle")
    fenetre.fermer()
    assert [contact["titre"] for contact in essai.fiche(LAUREANE)["contacts"]] == ["Noa Modèle"]


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-18")
def test_une_note_se_garde_toute_seule(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter(EXEMPLE)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(EXEMPLE)
    fenetre.remplir("Mes notes", "Préfèrent le mail.")
    fenetre.cliquer("Entreprises", dans="main")
    fenetre.cliquer(EXEMPLE)
    fenetre.voir("Fiche à remplir quand tu voudras.")
    assert fenetre.valeur("Mes notes") == "Préfèrent le mail."
    fenetre.fermer()
    assert essai.fiche(EXEMPLE)["notes"] == "Préfèrent le mail."


@pytest.mark.exemple("entreprises-19")
def test_un_site_s_ouvre_dans_le_navigateur(ouvrir: Ouvrir, essai: Essai) -> None:
    numero = essai.ajouter(LAUREANE, site_web="laureane.example", page_carrieres="file:///C:/")
    ouvre = essai.demander("ouvrir_site", numero=numero, champ="page_carrieres")
    assert (ouvre, essai.windows.sites_ouverts) == ({"ouverte": False}, [])
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(LAUREANE)
    fenetre.cliquer("laureane.example")
    fenetre.attendre(lambda: fenetre.ordre("sites"), "le site ouvert")
    assert fenetre.ordre("sites") == ["https://laureane.example"]
    fenetre.voir("Page carrières file:///C:/")
    liens = "[...document.querySelectorAll('main :is(a, button)')].map((x) => x.innerText)"
    assert "file:///C:/" not in fenetre.lire(liens, list)


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-20")
def test_archiver_une_fiche(ouvrir: Ouvrir, essai: Essai) -> None:
    for nom in (ORMERAIE, EXEMPLE):
        essai.ajouter(nom)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(ORMERAIE)
    fenetre.choisir("Archiver ou supprimer", "Archiver")
    fenetre.voir("Archivée.")
    fenetre.cliquer("Annuler")
    fenetre.voir("Modifier la fiche")
    fenetre.choisir("Archiver ou supprimer", "Archiver")
    fenetre.voir("Remettre dans la liste")
    fenetre.cliquer("Entreprises", dans="main")
    fenetre.voir("1 entreprise.")
    fenetre.voir("1 archivée")
    fenetre.fermer()
    assert essai.noms() == [EXEMPLE]


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-21")
def test_remettre_une_fiche_archivee(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter(EXEMPLE)
    essai.demander("archiver", numero=essai.ajouter(ORMERAIE))
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("1 archivée")
    fenetre.voir("Archivée le 12 janv.")
    fenetre.cliquer("Remettre")
    fenetre.voir("Groupe Ormeraie est de retour dans ta liste.")
    fenetre.voir("2 entreprises.")
    fenetre.cliquer("Annuler")
    fenetre.voir("1 entreprise.")
    fenetre.voir("1 archivée")


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-22")
def test_supprimer_une_fiche(ouvrir: Ouvrir, essai: Essai) -> None:
    fiche_de_laureane(essai)
    essai.fermer()
    question = "Supprimer définitivement la fiche et 2 contacts ?"
    fenetre = ouvrir()
    fenetre.cliquer(LAUREANE)
    fenetre.choisir("Archiver ou supprimer", "Supprimer")
    fenetre.voir(question)
    fenetre.cliquer("Annuler")
    fenetre.attendre(lambda: question not in fenetre.texte(), "la question fermée")
    fenetre.voir("À qui écrire Sacha Témoin")
    fenetre.choisir("Archiver ou supprimer", "Supprimer")
    fenetre.voir(question)
    fenetre.cliquer("Supprimer", dans=".avis")
    fenetre.voir("Énergies Lauréane. Supprimée.")
    fenetre.cliquer("Voir mes entreprises")
    fenetre.voir("Ta liste est vide.")
    fenetre.fermer()
    assert essai.noms() == []


# ---------- La liste, la recherche et les filtres ----------
@pytest.fixture
def douze(essai: Essai) -> Essai:
    """L'exemple commun : 12 entreprises, dont trois de l'énergie et une de l'industrie."""
    pme_energie: dict[str, Any] = {"type": "PME", "domaines": ["Énergie"]}
    essai.saisir(LAUREANE, **pme_energie)
    essai.saisir(HALDEN, **pme_energie)
    essai.saisir(CRISTAL, type="start-up", domaines=["Énergie"])
    essai.saisir(MORVANE, type="PME", domaines=["Industrie"])
    for numero in range(1, 9):
        domaines = ["Numérique"] if numero < 4 else []
        essai.saisir(f"{EXEMPLE} {numero}", type="association", domaines=domaines)
    return essai


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-23")
def test_dix_entreprises_par_page(douze: Essai) -> None:
    premiere, seconde = douze.lister(), douze.lister(page=2)
    assert premiere["titre"] == "12 entreprises."
    assert (len(premiere["noms"]), premiere["pages"]["ici"]) == (10, "1 à 10 sur 12")
    assert premiere["noms"][:4] == [MORVANE, CRISTAL, LAUREANE, HALDEN]
    assert seconde["noms"] == [f"{EXEMPLE} 7", f"{EXEMPLE} 8"]
    assert seconde["pages"]["ici"] == "11 à 12 sur 12"


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-24")
def test_chercher_par_nom(douze: Essai) -> None:
    trouvees = douze.lister(recherche="energie")
    assert (trouvees["titre"], trouvees["suite"]) == ("3 entreprises", "sur 12.")
    assert trouvees["noms"] == [CRISTAL, LAUREANE, HALDEN]
    trouvee = douze.lister(recherche="laure")
    assert (trouvee["titre"], trouvee["suite"]) == ("1 entreprise", "sur 12.")


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-25")
def test_deux_filtres_ensemble(douze: Essai) -> None:
    energie = [douze.domaines()["Énergie"]]
    assert douze.lister(types=["PME"], domaines=energie)["noms"] == [LAUREANE, HALDEN]


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-26")
@pytest.mark.exemple("entreprises-27")
@pytest.mark.parametrize(
    ("recherche", "noms"),
    [("", [CRISTAL, LAUREANE, HALDEN]), ("hal", [HALDEN])],
    ids=["les filtres seuls", "avec la recherche"],
)
def test_un_choix_ou_l_autre(douze: Essai, recherche: str, noms: list[str]) -> None:
    energie = [douze.domaines()["Énergie"]]
    page = douze.lister(recherche=recherche, types=["PME", "start-up"], domaines=energie)
    assert page["noms"] == noms


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-28")
def test_aucun_resultat(ouvrir: Ouvrir, douze: Essai) -> None:
    douze.fermer()
    fenetre = ouvrir()
    fenetre.voir("12 entreprises.")
    fenetre.remplir("Chercher une entreprise", "zzz")
    fenetre.voir("Aucun résultat.")
    fenetre.cliquer("Tout réafficher")
    fenetre.voir("12 entreprises.")
    assert fenetre.valeur("Chercher une entreprise") == ""


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-29")
def test_retrouver_le_meme_filtre_et_la_meme_page(ouvrir: Ouvrir, douze: Essai) -> None:
    for numero in range(9, 14):
        douze.saisir(f"{EXEMPLE} {numero}", type="association")
    douze.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("Association")
    fenetre.voir("13 entreprises sur 17.")
    fenetre.cliquer("Page 2 sur 2")
    fenetre.voir("11 à 13 sur 13")
    fenetre.cliquer(f"{EXEMPLE} 9")
    fenetre.voir("Modifier la fiche")
    fenetre.cliquer("Entreprises", dans="main")
    fenetre.voir("13 entreprises sur 17.")
    fenetre.voir("11 à 13 sur 13")


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-30")
def test_chercher_depuis_une_fiche(ouvrir: Ouvrir, douze: Essai) -> None:
    douze.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(MORVANE)
    fenetre.voir("Modifier la fiche")
    fenetre.remplir("Chercher une entreprise", "laure")
    fenetre.touche("Enter")
    fenetre.voir("1 entreprise sur 12.")
    fenetre.voir(LAUREANE)


@pytest.mark.exigence("ENT-03")
@pytest.mark.exemple("entreprises-31")
def test_renommer_un_domaine(ouvrir: Ouvrir, douze: Essai) -> None:
    douze.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Filtrer")
    fenetre.cliquer("Numérique")
    fenetre.voir("3 entreprises sur 12.")
    fenetre.cliquer("Modifier la liste")
    fenetre.ordre(
        "js",
        "[...document.querySelectorAll('input')].find((x) => x.value === 'Numérique').select()",
    )
    fenetre.taper("Logiciel")
    fenetre.cliquer("Terminé")
    fenetre.voir("3 entreprises sur 12.")
    fenetre.voir("Association Logiciel")
    fenetre.fermer()
    assert "Logiciel" in douze.domaines()
    assert "Numérique" not in douze.domaines()
    for numero in range(1, 4):
        assert infos(douze.fiche(f"{EXEMPLE} {numero}"))["Domaine"] == "Logiciel"


def changer_les_domaines(essai: Essai, **noms: str | None) -> dict[str, Any]:
    """Envoie la liste des domaines modifiée : un nom à la place d'un autre, ou rien."""
    liste = {numero: noms.get(nom, nom) for nom, numero in essai.domaines().items()}
    gardes = {numero: nom for numero, nom in liste.items() if nom is not None}
    return essai.demander(
        "modifier_domaines", numeros=list(gardes), noms=list(gardes.values()), nouveau=""
    )


@pytest.mark.exemple("entreprises-32")
def test_supprimer_un_domaine(douze: Essai) -> None:
    nombres = {domaine["nom"]: domaine["fiches"] for domaine in douze.lister()["domaines"]}
    assert (nombres["Médias"], nombres["Numérique"], nombres["Énergie"]) == (0, 3, 3)
    assert changer_les_domaines(douze, Médias=None)["etat"] == "enregistree"
    assert "Médias" not in douze.domaines()
    assert changer_les_domaines(douze, Numérique=None)["etat"] == "refusee"
    assert "Numérique" in douze.domaines()


@pytest.mark.exemple("entreprises-33")
def test_deux_domaines_ne_portent_pas_le_meme_nom(douze: Essai) -> None:
    avant = douze.domaines()
    refus = changer_les_domaines(douze, Conseil="sante", Médias=None)
    assert refus == {"etat": "refusee", "message": "« Santé » est déjà dans la liste."}
    assert douze.domaines() == avant


# ---------- Les fiches à compléter ----------
def ecrire(fichier: Path, texte: str, codage: str = "utf-8-sig") -> Path:
    """Un fichier comme Excel les enregistre."""
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_bytes(texte.strip("\n").replace("\n", "\r\n").encode(codage))
    return fichier


ARDELIS = "Coopérative Ardelis"


@pytest.fixture
def ardelis(essai: Essai, tmp_path: Path) -> Essai:
    """Le 12 janvier, un fichier contient « Coopérative Ardelis », sans rien d'autre."""
    essai.importer(ecrire(tmp_path / "ardelis.csv", f"Nom\n{ARDELIS}"))
    return essai


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-34")
def test_une_fiche_importee_est_a_completer(ardelis: Essai, ouvrir: Ouvrir) -> None:
    page = ardelis.lister()
    assert (page["titre"], page["suite"]) == ("1 entreprise.", "1 à compléter.")
    ardelis.fermer()
    fenetre = ouvrir()
    fenetre.voir("À compléter 1 fiche Coopérative Ardelis Importée le 12 janv. Compléter")
    fenetre.cliquer("Compléter")
    fenetre.voir("Coopérative Ardelis. À compléter.")
    fenetre.voir("Importée le 12 janvier Il manque la taille, le type et le domaine")
    fenetre.choisir("Taille", "10 à 249 salariés")
    fenetre.voir("Il manque le type et le domaine")


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-35")
@pytest.mark.exemple("entreprises-36")
def test_le_rappel_part_quand_tout_y_est(ardelis: Essai) -> None:
    note = ardelis.modifier(ARDELIS, taille="10 à 249", type="PME")["note"]
    assert note == "Enregistré. Il manque encore le domaine."
    assert ardelis.lister()["suite"] == "1 à compléter."
    note = ardelis.modifier(ARDELIS, domaines=["Industrie"])["note"]
    assert note == "Fiche complète. Le rappel disparaît."
    assert (ardelis.lister()["suite"], ardelis.lister()["a_completer"]) == ("", None)
    ardelis.modifier(ARDELIS, taille="", domaines=[])
    assert ardelis.lister()["suite"] == "", "une fois parti, le rappel ne revient jamais"


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-37")
def test_masquer_le_rappel(ardelis: Essai, ouvrir: Ouvrir, tmp_path: Path) -> None:
    ardelis.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Compléter")
    fenetre.cliquer("Masquer le rappel")
    fenetre.voir("Rappel masqué.")
    fenetre.cliquer("Annuler")
    fenetre.voir("À compléter.")
    fenetre.cliquer("Masquer le rappel")
    fenetre.voir("Rappel masqué.")
    fenetre.fermer()
    assert ardelis.lister()["a_completer"] is None
    page = ardelis.apercu(tmp_path / "ardelis.csv")
    assert page["bloc"]["phrase"] == "Tout est déjà là"
    assert ardelis.lister()["a_completer"] is None


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-67")
def test_masquer_le_rappel_garde_la_saisie(ardelis: Essai, ouvrir: Ouvrir) -> None:
    ardelis.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Compléter")
    fenetre.remplir("Activité", "Leur activité.")
    fenetre.remplir("Nom", "Sacha Témoin", dans="section[aria-label='Un contact']")
    fenetre.cliquer("Masquer le rappel")
    fenetre.voir("Rappel masqué.")
    fenetre.voir("Coopérative Ardelis. Modifier la fiche.")
    fenetre.remplir("Actualité", "Leur actualité.")
    fenetre.cliquer("Annuler")
    fenetre.voir("Coopérative Ardelis. À compléter.")
    fenetre.cliquer("Masquer le rappel")
    fenetre.voir("Rappel masqué.")
    fenetre.cliquer("Enregistrer")
    fenetre.voir("Modifications enregistrées.")
    fenetre.fermer()
    fiche = ardelis.fiche(ARDELIS)
    assert fiche["sait"] == ["Leur activité.", "Leur actualité."]
    assert [contact["nom"] for contact in fiche["contacts"]] == ["Sacha Témoin"]
    assert ardelis.lister()["a_completer"] is None


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-38")
def test_les_trois_dernieres_a_completer(essai: Essai, tmp_path: Path) -> None:
    essai.jour = date(2027, 1, 8)
    essai.importer(ecrire(tmp_path / "a.csv", f"Nom\n{EXEMPLE}\n{ORMERAIE}"))
    essai.jour = date(2027, 1, 12)
    essai.importer(ecrire(tmp_path / "b.csv", f"Nom\n{MORVANE}\n{LAUREANE}\n{ARDELIS}"))
    essai.ajouter(HALDEN)
    bloc = essai.lister()["a_completer"]
    assert (bloc["nombre"], bloc["toutes"]) == ("5 fiches", "Voir les 5")
    assert {fiche["nom"] for fiche in bloc["fiches"]} == {MORVANE, LAUREANE, ARDELIS}
    assert {fiche["ajout"] for fiche in bloc["fiches"]} == {"Importée le 12 janv."}
    page = essai.lister(a_completer=True)
    assert (page["titre"], page["suite"]) == ("5 entreprises", "sur 6.")


# ---------- L'import ----------
MODELE = [
    "Nom",
    "Groupe",
    "SIREN",
    "Site web",
    "Taille (moins de 10 / 10 à 249 / 250 à 4 999 / 5 000 et plus)",
    "Type (grand groupe / PME / start-up / ESN ou conseil / cabinet de recrutement"
    " / secteur public / association)",
    "Domaine",
    "Technologies",
    "Contact",
    "Fonction du contact",
    "Mail du contact",
    "Téléphone du contact",
    "Source (une offre / liste par secteur / anciens stages de l’école / LinkedIn"
    " / site de l’entreprise)",
    "Intérêt",
    "Page carrières",
    "Stagiaires de l’école (oui / non)",
    "Activité",
    "Actualité",
    "Notes",
]
JANVIER = """
Nom;Taille;Type;Domaine;Site web;Contact
Atelier Cormeray;10 à 249;PME;industrie;;Robin Témoin
Banque Sélune;;;;;
Studio Pampelune;;PME;;pampelune.example;
Nova Tessère;moins de 10;start-up;cybersécurité;;
Groupe Kervadec;;;;;Robin Exemple
Hôpital Brévalon;5 000 et plus;secteur public;santé;;Alix Exemple
;;grand groupe;assurance;;
Comptoir Alizéa;grande;PME;commerce;;Nino Modèle
Halden Énergie;;PME;énergie;;
Assurances Fontbrune;5 000 et plus;grand groupe;assurance;;
"""
PAMPELUNE, KERVADEC = "Studio Pampelune", "Groupe Kervadec"


@pytest.fixture
def trois(essai: Essai) -> Essai:
    """Ce que la liste contient avant l'import du fichier commun."""
    essai.ajouter(PAMPELUNE, taille="10 à 249", type="start-up", domaines=["Numérique"])
    essai.ajouter(KERVADEC)
    essai.ajouter(HALDEN, taille="10 à 249", type="PME", domaines=["Énergie"])
    return essai


@pytest.fixture
def janvier(tmp_path: Path) -> Path:
    return ecrire(tmp_path / "entreprises-janvier.csv", JANVIER)


def lignes(page: dict[str, Any], groupe: str) -> list[tuple[str, str, list[str], str]]:
    """Ce que l'aperçu dit de chaque ligne d'un groupe."""
    return [
        (ligne["nom"], ligne["quoi"], ligne["plus"], ligne["ligne"])
        for vu in page["groupes"]
        if vu["cle"] == groupe
        for ligne in vu["lignes"]
    ]


@pytest.mark.exigence("ENT-04")
@pytest.mark.exemple("entreprises-39")
def test_le_modele_a_ses_dix_neuf_colonnes(essai: Essai, tmp_path: Path) -> None:
    essai.windows.a_enregistrer = tmp_path
    reponse = essai.demander("enregistrer_modele")
    note = "Modèle enregistré : modele-entreprises.csv"
    assert reponse == {"etat": "enregistree", "note": note}
    contenu = (tmp_path / "modele-entreprises.csv").read_bytes()
    assert contenu.startswith(b"\xef\xbb\xbf"), "sans cette marque, Excel abîme les accents"
    assert contenu.decode("utf-8-sig") == ";".join(MODELE) + "\r\n"
    assert len(MODELE) == 19


@pytest.mark.exigence("ENT-05")
@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-40")
def test_l_apercu_montre_tout_avant_d_enregistrer(trois: Essai, janvier: Path) -> None:
    page = trois.apercu(janvier)
    assert (page["titre"], page["suite"]) == ("Importer.", "9 lignes sur 10.")
    assert page["sous"] == "entreprises-janvier.csv, 10 lignes. Rien n’est encore enregistré."
    assert page["bloc"]["phrase"] == "9 entreprises"
    assert page["bloc"]["texte"] == (
        "6 nouvelles, dont 2 à compléter plus tard, et 3 déjà connues. "
        "Ce que tu as noté n’est jamais écrasé."
    )
    reste = "Le reste de la ligne : grand groupe, assurance."
    assert lignes(page, "ecartees") == [("Sans nom", "Il manque le nom.", [reste], "Ligne 8")]
    assert lignes(page, "connues") == [
        (
            PAMPELUNE,
            "Ajoute le site web",
            ["Garde « start-up », ton fichier dit « PME »."],
            "Ligne 4",
        ),
        (KERVADEC, "Ajoute un contact, Robin Exemple", [], "Ligne 6"),
        (HALDEN, "Rien de nouveau", [], "Ligne 10"),
    ]
    a_completer = ["À compléter plus tard : taille, type et domaine."]
    inconnue = ["Taille « grande » non reconnue : à compléter plus tard."]
    nouveau = ["Nouveau domaine ajouté : cybersécurité."]
    assert lignes(page, "nouvelles") == [
        ("Atelier Cormeray", "PME, industrie. Contact : Robin Témoin", [], "Ligne 2"),
        ("Banque Sélune", "Nom seul", a_completer, "Ligne 3"),
        ("Nova Tessère", "Start-up, cybersécurité", nouveau, "Ligne 5"),
        ("Hôpital Brévalon", "Secteur public, santé. Contact : Alix Exemple", [], "Ligne 7"),
        ("Comptoir Alizéa", "PME, commerce. Contact : Nino Modèle", inconnue, "Ligne 9"),
        ("Assurances Fontbrune", "Grand groupe, assurance", [], "Ligne 11"),
    ]
    assert trois.noms() == [KERVADEC, HALDEN, PAMPELUNE]


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-41")
def test_importer_apres_l_apercu(ouvrir: Ouvrir, trois: Essai, janvier: Path) -> None:
    trois.fermer()
    fenetre = ouvrir()
    fenetre.voir("3 entreprises.")
    fenetre.ordre("choisira", "ouvrir", str(janvier))
    fenetre.cliquer("Importer un fichier")
    fenetre.voir("Importer. Choisis ton fichier.")
    fenetre.cliquer("Choisir un fichier")
    fenetre.voir("Importer. 9 lignes sur 10.")
    fenetre.voir("Sans nom Il manque le nom.")
    fenetre.voir("Ligne 8")
    fenetre.cliquer("Importer")
    fenetre.voir("Importer. C’est fait.")
    fenetre.voir("9 entreprises importées")
    fenetre.cliquer("Voir mes entreprises")
    fenetre.voir("9 entreprises. 2 à compléter.")


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-42")
def test_importer_deux_fois_ne_change_rien(trois: Essai, janvier: Path) -> None:
    trois.importer(janvier)
    avant = [trois.fiche(nom) for nom in trois.noms()]
    page = trois.apercu(janvier)
    assert page["suite"] == "Rien de nouveau."
    assert page["bloc"]["phrase"] == "Tout est déjà là"
    assert {quoi for _, quoi, _, _ in lignes(page, "connues")} == {"Rien de nouveau"}
    assert [trois.fiche(nom) for nom in trois.noms()] == avant
    assert len(avant) == 9


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-43")
def test_l_import_complete_sans_ecraser(trois: Essai, janvier: Path) -> None:
    trois.importer(janvier)
    fiche = infos(trois.fiche(PAMPELUNE))
    assert (fiche["Site web"], fiche["Type"]) == ("pampelune.example", "Start-up")
    assert (fiche["Taille"], fiche["Domaine"]) == ("10 à 249 salariés", "Numérique")


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-44")
def test_un_contact_deja_connu_par_son_adresse(essai: Essai, tmp_path: Path) -> None:
    essai.demander("ajouter_contact", entreprise=essai.ajouter(EXEMPLE), **SACHA)
    texte = f"""
Nom;Contact;Mail du contact;Téléphone du contact
{EXEMPLE};S. Témoin;SACHA@example.com;06 39 98 00 01
"""
    essai.importer(ecrire(tmp_path / "contacts.csv", texte))
    [contact] = essai.fiche(EXEMPLE)["contacts"]
    assert (contact["nom"], contact["telephone"]) == ("Sacha Témoin", "06 39 98 00 01")


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-45")
def test_deux_lignes_pour_la_meme_entreprise(essai: Essai, tmp_path: Path) -> None:
    texte = f"""
Nom;Contact
Atelier Cormeray;
Banque Sélune;
Nova Tessère;
Comptoir Alizéa;
{KERVADEC};Robin Exemple
Hôpital Brévalon;
Halden Énergie;
groupe kervadec SAS;Alix Exemple
"""
    fichier = ecrire(tmp_path / "doubles.csv", texte)
    page = essai.apercu(fichier)
    [vue] = [ligne for ligne in lignes(page, "nouvelles") if ligne[0] == KERVADEC]
    assert vue[3] == "Lignes 6 et 9"
    assert "Deux lignes portent ce nom : Sillage les réunit." in vue[2]
    assert (page["suite"], page["bloc"]["phrase"]) == ("8 lignes sur 8.", "7 entreprises")
    essai.demander("importer")
    contacts = essai.fiche(KERVADEC)["contacts"]
    assert [contact["titre"] for contact in contacts] == ["Robin Exemple", "Alix Exemple"]
    assert len(essai.noms()) == 7


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-46")
def test_les_valeurs_reconnues_et_les_autres(essai: Essai, tmp_path: Path) -> None:
    texte = f"""
Nom;Taille;Type;Domaine
{EXEMPLE};grande;pme;énergie
{MORVANE};5000 et plus;pme;énergie
"""
    page = essai.apercu(ecrire(tmp_path / "valeurs.csv", texte))
    inconnue = "Taille « grande » non reconnue : à compléter plus tard."
    assert lignes(page, "nouvelles") == [
        (EXEMPLE, "PME, énergie", [inconnue], "Ligne 2"),
        (MORVANE, "PME, énergie", [], "Ligne 3"),
    ]
    essai.demander("importer")
    assert infos(essai.fiche(MORVANE))["Taille"] == "5 000 salariés et plus"
    assert "Taille" not in infos(essai.fiche(EXEMPLE))


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-47")
def test_deux_domaines_dans_une_case(essai: Essai, tmp_path: Path) -> None:
    fichier = ecrire(tmp_path / "d.csv", f"Nom;Domaine\n{EXEMPLE};banque, cybersécurité")
    [vue] = lignes(essai.apercu(fichier), "nouvelles")
    assert "Nouveau domaine ajouté : cybersécurité." in vue[2]
    essai.demander("importer")
    assert infos(essai.fiche(EXEMPLE))["Domaine"] == "Banque, Cybersécurité"


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-48")
def test_les_trois_facons_d_enregistrer_un_csv(trois: Essai, tmp_path: Path) -> None:
    nom = "entreprises-janvier.csv"
    fichiers = [
        ecrire(tmp_path / "utf-8" / nom, JANVIER),
        ecrire(tmp_path / "windows" / nom, JANVIER, codage="cp1252"),
        ecrire(tmp_path / "virgules" / nom, JANVIER.replace(";", ","), codage="utf-8"),
    ]
    premier, *autres = [trois.apercu(fichier) for fichier in fichiers]
    assert premier["suite"] == "9 lignes sur 10."
    assert autres == [premier, premier]


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-49")
def test_une_formule_et_du_code_restent_du_texte(
    ouvrir: Ouvrir, essai: Essai, tmp_path: Path
) -> None:
    texte = f"Nom;Notes;Activité\n{EXEMPLE};=1+1;<b>PME</b>"
    essai.importer(ecrire(tmp_path / "pieges.csv", texte))
    assert (essai.fiche(EXEMPLE)["notes"], essai.fiche(EXEMPLE)["sait"]) == ("=1+1", ["<b>PME</b>"])
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer(EXEMPLE)
    fenetre.voir("<b>PME</b>")
    assert fenetre.valeur("Mes notes") == "=1+1"


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-50")
def test_les_colonnes_se_retrouvent_par_leur_nom(essai: Essai, tmp_path: Path) -> None:
    texte = f"""
Ville;domaine;TYPE (grand groupe / PME);Mail du contact;nom
Lyon;Énergie;PME;contact@example.com;{EXEMPLE}
"""
    page = essai.apercu(ecrire(tmp_path / "ordre.csv", texte))
    assert page["sous"].endswith("Colonne laissée de côté : ville.")
    essai.demander("importer")
    assert infos(essai.fiche(EXEMPLE)) == {"Type": "PME", "Domaine": "Énergie"}
    assert essai.fiche(EXEMPLE)["contacts"][0]["mail"] == "contact@example.com"


@pytest.mark.exemple("entreprises-51")
def test_le_zero_qu_excel_a_retire(essai: Essai, tmp_path: Path) -> None:
    texte = f"Nom;Contact;Téléphone du contact\n{EXEMPLE};Sacha Témoin;639980001"
    essai.importer(ecrire(tmp_path / "zero.csv", texte))
    assert essai.fiche(EXEMPLE)["contacts"][0]["telephone"] == "0639980001"


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-52")
def test_une_archivee_se_complete_sans_revenir(essai: Essai, tmp_path: Path) -> None:
    numero = essai.ajouter(ORMERAIE)
    essai.demander("archiver", numero=numero)
    fichier = ecrire(tmp_path / "a.csv", f"Nom;Site web\n{ORMERAIE};ormeraie.example")
    [vue] = lignes(essai.apercu(fichier), "connues")
    assert vue[1] == "Ajoute le site web"
    assert vue[2] == ["Archivée : complétée sans revenir dans ta liste."]
    essai.demander("importer")
    assert essai.noms() == []
    fiche = essai.demander("ouvrir_fiche", numero=numero)["page"]
    assert (fiche["archivee"], infos(fiche)) == (True, {"Site web": "ormeraie.example"})


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-53")
def test_deux_fiches_du_meme_nom(essai: Essai, tmp_path: Path) -> None:
    for _ in range(2):
        essai.saisir(EXEMPLE, autre=True)
    fichier = ecrire(tmp_path / "a.csv", f"Nom;Site web\n{EXEMPLE};exemple.example\n{MORVANE};")
    page = essai.apercu(fichier)
    raison = "Deux fiches portent ce nom. Complète la bonne à la main."
    assert lignes(page, "ecartees") == [(EXEMPLE, raison, [], "Ligne 2")]
    essai.demander("importer")
    assert essai.noms() == [MORVANE, EXEMPLE, EXEMPLE]
    assert essai.fiche(EXEMPLE)["infos"] == []


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-54")
def test_un_gros_fichier_se_lit_par_dix(essai: Essai, tmp_path: Path) -> None:
    connues = [f"{EXEMPLE} {numero}" for numero in range(20)]
    for nom in connues:
        essai.saisir(nom)
    texte = [f"{nom};{'exemple.example' if nom == connues[-1] else ''}" for nom in connues]
    texte += [f"Atelier {numero};" for numero in range(1480)]
    page = essai.apercu(ecrire(tmp_path / "gros.csv", "\n".join(["Nom;Site web", *texte])))
    assert page["suite"] == "1\u202f500 lignes sur 1\u202f500."
    groupes = {groupe["cle"]: groupe for groupe in page["groupes"]}
    assert [len(groupe["lignes"]) for groupe in groupes.values()] == [10, 10]
    assert groupes["connues"]["lignes"][0]["nom"] == connues[-1], "celle qui change vient d'abord"
    assert groupes["nouvelles"]["pages"]["ici"] == "1 à 10 sur 1\u202f480"
    suite = essai.demander("tourner_apercu", ecartees=1, connues=2, nouvelles=148)["page"]
    ici = {groupe["cle"]: groupe["pages"]["ici"] for groupe in suite["groupes"]}
    assert ici == {
        "connues": "11 à 20 sur 20",
        "nouvelles": "1\u202f471 à 1\u202f480 sur 1\u202f480",
    }


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-55")
def test_abandonner_une_lecture(essai: Essai, janvier: Path) -> None:
    essai.demander("ouvrir_import")
    essai.windows.a_ouvrir = janvier
    page = essai.demander("choisir_fichier")["page"]
    assert (page["etape"], page["suite"]) == ("lecture", "Lecture en cours.")
    assert page["sous"].startswith("entreprises-janvier.csv, ")
    assert essai.demander("abandonner_import")["page"]["etape"] == "choix"
    assert essai.demander("suivre_lecture")["page"]["etape"] == "choix"
    assert essai.noms() == []


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-55")
def test_abandonner_un_apercu(ouvrir: Ouvrir, essai: Essai, janvier: Path) -> None:
    fenetre = ouvrir()
    fenetre.ordre("choisira", "ouvrir", str(janvier))
    fenetre.cliquer("Importer un fichier")
    for sortie in ("Changer de fichier", "Escape"):
        fenetre.cliquer("Choisir un fichier")
        fenetre.voir("9 lignes sur 10.")
        if sortie == "Escape":
            fenetre.touche("Escape")
        else:
            fenetre.cliquer(sortie)
        fenetre.voir("Choisis ton fichier.")
    fenetre.fermer()
    assert essai.noms() == []


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-68")
def test_une_premiere_ligne_ecrite_pour_excel(essai: Essai, tmp_path: Path) -> None:
    texte = f"sep=;\nNom;Type\n{EXEMPLE};PME\n;PME"
    page = essai.apercu(ecrire(tmp_path / "a.csv", texte))
    assert page["suite"] == "1 ligne sur 2."
    assert lignes(page, "nouvelles")[0][3] == "Ligne 2"
    assert lignes(page, "ecartees")[0][3] == "Ligne 3"


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-69")
def test_un_nom_qui_melange_les_majuscules(essai: Essai, tmp_path: Path) -> None:
    texte = f"Nom;Type;Domaine\n{EXEMPLE};PME;SaaS, énergie"
    [vue] = lignes(essai.apercu(ecrire(tmp_path / "a.csv", texte)), "nouvelles")
    assert vue[1] == "PME, SaaS, énergie"
    assert "Nouveau domaine ajouté : SaaS." in vue[2]
    essai.demander("importer")
    assert essai.fiche(EXEMPLE)["sous"] == "PME, SaaS et énergie"
    assert essai.lister()["details"][0]["domaine"] == "SaaS et énergie"


# ---------- Quand quelque chose ne va pas ----------
CLASSEUR = (
    "Le fichier « entreprises.xlsx » est un classeur Excel. "
    "Dans Excel, choisis « Enregistrer sous », puis « CSV UTF-8 »."
)
TROP_GROS = (
    "Le fichier « entreprises.csv » dépasse 10 Mo. Partage-le en deux, puis importe chaque partie."
)
SANS_NOM = (
    "Le fichier « entreprises.csv » n’a pas de colonne « Nom ». "
    "Pars du modèle, ou écris « Nom » en haut de la bonne colonne."
)
VIDE = "Le fichier « entreprises.csv » ne contient aucune entreprise."
ILLISIBLE = "Le fichier « entreprises.csv » n’est pas un CSV lisible. Pars du modèle."
DIX_MO = 10 * 1024 * 1024
IMAGE = b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 8


@pytest.mark.exigence("ENT-06")
@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-56")
@pytest.mark.exemple("entreprises-57")
@pytest.mark.exemple("entreprises-58")
@pytest.mark.exemple("entreprises-59")
@pytest.mark.exemple("entreprises-60")
@pytest.mark.parametrize(
    ("nom", "contenu", "message"),
    [
        pytest.param(
            "entreprises.xlsx",
            b"PK\x03\x04" + bytes(200),
            CLASSEUR,
            id="un classeur",
        ),
        pytest.param(
            "entreprises.csv",
            b"Nom\r\n".ljust(DIX_MO + 1, b"a"),
            TROP_GROS,
            id="un octet de trop",
        ),
        pytest.param(
            "entreprises.csv",
            "Entité;Type\r\nSociété Exemple;PME\r\n".encode(),
            SANS_NOM,
            id="sans colonne Nom",
        ),
        pytest.param(
            "entreprises.csv",
            b"",
            VIDE,
            id="vide",
        ),
        pytest.param(
            "entreprises.csv",
            b"\xef\xbb\xbfNom;Type\r\n;\r\n",
            VIDE,
            id="en-têtes seuls",
        ),
        pytest.param(
            "entreprises.csv",
            IMAGE,
            ILLISIBLE,
            id="une image",
        ),
    ],
)
def test_un_fichier_refuse(
    essai: Essai, tmp_path: Path, janvier: Path, nom: str, contenu: bytes, message: str
) -> None:
    essai.ajouter(EXEMPLE)
    (tmp_path / nom).write_bytes(contenu)
    page = essai.apercu(tmp_path / nom)
    assert (page["etape"], page["suite"]) == ("choix", "Ce fichier ne passe pas.")
    assert page["refus"] == message
    assert essai.noms() == [EXEMPLE]
    assert essai.apercu(janvier)["etape"] == "apercu", "un autre fichier se choisit aussitôt"


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-61")
def test_une_lecture_trop_longue_s_arrete(
    essai: Essai, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sillage.entreprises.adaptateurs.lecture.SECONDES", 0.3)
    fichier = tmp_path / "entreprises.csv"
    fichier.write_bytes(b"Nom\n" + b"".join(b"%d\n" % numero for numero in range(1_200_000)))
    page = essai.apercu(fichier)
    assert page["refus"] == (
        "Sillage a arrêté la lecture au bout de 20 secondes. "
        "Partage ton fichier en deux, puis réessaie."
    )
    assert essai.noms() == []


@contextmanager
def tenu_par_un_autre(fichier: Path, partage: int) -> Iterator[None]:
    """Un autre programme tient ce fichier, et ne laisse aux autres que ce partage."""
    poignee = _winapi.CreateFile(
        str(fichier), _winapi.GENERIC_READ, partage, 0, _winapi.OPEN_EXISTING, 0, 0
    )
    try:
        yield
    finally:
        _winapi.CloseHandle(poignee)


@pytest.mark.exemple("entreprises-62")
@pytest.mark.parametrize("cause", ["disparu", "bloqué"])
def test_un_fichier_qui_ne_s_ouvre_pas(essai: Essai, tmp_path: Path, cause: str) -> None:
    message = (
        "Sillage ne peut pas lire « entreprises.csv ». "
        "S’il est ouvert dans Excel, ferme-le, puis réessaie."
    )
    fichier = tmp_path / "entreprises.csv"
    if cause == "disparu":
        assert essai.apercu(fichier)["refus"] == message
        return
    ecrire(fichier, JANVIER)
    with tenu_par_un_autre(fichier, partage=0):
        assert essai.apercu(fichier)["refus"] == message
    assert essai.apercu(fichier)["etape"] == "apercu"


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-63")
def test_le_disque_plein_pendant_l_import(essai: Essai, tmp_path: Path) -> None:
    essai.ajouter(EXEMPLE)
    noms = [f"Atelier {numero:03d} {'a' * 150}" for numero in range(300)]
    page = essai.apercu(ecrire(tmp_path / "plein.csv", "\n".join(["Nom", *noms])))
    disque_plein(essai)
    apres = essai.demander("importer")["page"]
    assert (apres["etape"], apres["refus"]) == ("apercu", REFUS)
    assert apres["groupes"] == page["groupes"]
    assert essai.noms() == [EXEMPLE], "même pas une partie du fichier"


@pytest.mark.exigence("ENT-04")
@pytest.mark.exemple("entreprises-64")
def test_le_modele_est_ouvert_dans_excel(essai: Essai, tmp_path: Path) -> None:
    essai.windows.a_enregistrer = tmp_path
    modele = tmp_path / "modele-entreprises.csv"
    modele.write_text("l'ancien modèle", encoding="utf-8")
    with tenu_par_un_autre(modele, partage=1):  # 1 : les autres peuvent lire, pas écrire
        reponse = essai.demander("enregistrer_modele")
    assert reponse["message"] == (
        "Pas enregistré : « modele-entreprises.csv » est sans doute ouvert dans Excel. "
        "Ferme-le, puis réessaie."
    )
    assert modele.read_text(encoding="utf-8") == "l'ancien modèle"


@pytest.mark.exemple("entreprises-65")
def test_le_pc_refuse_une_fiche_un_contact_ou_une_note(essai: Essai) -> None:
    numero = essai.ajouter(EXEMPLE)
    assert essai.sillage.base is not None
    essai.sillage.base.execute("PRAGMA query_only = ON")
    refus = {"etat": "refusee", "message": REFUS}
    assert essai.modifier(EXEMPLE, type="PME") == refus
    assert essai.demander("ajouter_contact", entreprise=numero, **SACHA) == refus
    assert essai.demander("noter", numero=numero, notes="Une note") == refus
    assert essai.demander("archiver", numero=numero) == refus
    assert essai.demander("supprimer", numero=numero) == refus


@pytest.mark.exemple("entreprises-65")
def test_ce_qui_etait_ecrit_reste_a_l_ecran(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter(EXEMPLE)
    essai.fermer()
    essai.fichier.chmod(0o400)
    try:
        fenetre = ouvrir()
        fenetre.cliquer(EXEMPLE)
        fenetre.remplir("Mes notes", "Préfèrent le mail.")
        fenetre.voir(REFUS)
        assert fenetre.valeur("Mes notes") == "Préfèrent le mail."
        fenetre.cliquer("Ajouter un contact")
        fenetre.remplir("Nom", "Sacha Témoin")
        fenetre.cliquer("Enregistrer")
        fenetre.voir(f"Nouveau contact {REFUS}")
        assert fenetre.valeur("Nom") == "Sacha Témoin"
        fenetre.fermer()
    finally:
        essai.fichier.chmod(0o600)


@pytest.mark.exemple("entreprises-66")
@pytest.mark.parametrize(
    ("champ", "limite"),
    [("technologies", 200), ("contact_fonction", 200), ("activite", 5000), ("actualite", 5000)],
)
def test_un_texte_trop_long(essai: Essai, champ: str, limite: int) -> None:
    champs = {"contact_nom": "Sacha Témoin", champ: "a" * (limite + 1)}
    nombre = f"{limite:,}".replace(",", "\u202f")
    refus = essai.saisir(EXEMPLE, **champs)
    message = f"Ce texte est trop long : {nombre} caractères au plus."
    assert (refus["etat"], refus["message"]) == ("refusee", message)
    assert essai.saisir(EXEMPLE, **{**champs, champ: "a" * limite})["etat"] == "enregistree"


@pytest.mark.exemple("entreprises-66")
def test_un_texte_trop_long_dans_un_fichier(essai: Essai, tmp_path: Path) -> None:
    texte = f"Nom;Activité;Technologies\n{EXEMPLE};{'a' * 5001};Python"
    [vue] = lignes(essai.apercu(ecrire(tmp_path / "long.csv", texte)), "nouvelles")
    assert "Activité trop longue : laissée vide." in vue[2]
    essai.demander("importer")
    assert essai.fiche(EXEMPLE)["sait"] == []
    assert infos(essai.fiche(EXEMPLE)) == {"Technologies": "Python"}
