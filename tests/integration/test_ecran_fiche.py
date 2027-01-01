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
@pytest.mark.exemple("entreprises-16")
def test_un_clic_juste_apres_la_reponse_n_ajoute_rien(ouvrir: Ouvrir, essai: Essai) -> None:
    """Le contact est enregistré, mais le formulaire n'a pas encore quitté l'écran."""
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.cliquer("Ajouter un contact")
    fenetre.remplir("Nom", "Noa Modèle")
    fenetre.ordre(
        "js",
        """(() => {
          const api = window.pywebview.api, demander = api.demander;
          api.demander = (message) => {
            const reponse = demander(message);
            if (message.action === "ajouter_contact" && window.encore === undefined)
              reponse.then(async () => {
                for (let tour = 0; tour < 30; tour++) await undefined;
                const envoyer = document.querySelector(".bloc form button[type=submit]");
                window.encore = envoyer !== null;
                envoyer?.click();
              });
            return reponse;
          };
        })()""",
    )
    fenetre.cliquer("Enregistrer")
    fenetre.voir("À qui écrire Noa Modèle")
    assert fenetre.lire("window.encore", bool), "le formulaire était encore là"
    fenetre.fermer()
    assert [contact["nom"] for contact in essai.fiche("Société Exemple")["contacts"]] == [
        "Noa Modèle"
    ]


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-20")
def test_un_double_clic_n_archive_qu_une_fois(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.voir("Contact à trouver")
    fenetre.noter_les_demandes()
    fenetre.choisir("Archiver ou supprimer")
    fenetre.cliquer_deux_fois("Archiver", dans="[role=menu]")
    fenetre.voir("Archivée")
    assert fenetre.demandes("archiver") == 1


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-I9")
@pytest.mark.parametrize(
    ("bouton", "titre"),
    [
        ("Ajouter un contact", "Nouveau contact"),
        ("Modifier", "Modifier ce contact"),
        ("Supprimer", "Supprimer ce contact ?"),
    ],
)
def test_echap_ferme_un_contact_ou_que_soit_le_clavier(
    ouvrir: Ouvrir, essai: Essai, bouton: str, titre: str
) -> None:
    essai.ajouter("Société Exemple", contact_nom="Sacha Témoin")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.cliquer(bouton)
    fenetre.voir(titre)
    fenetre.ordre("js", "document.activeElement.blur()")  # comme un clic dans le vide
    fenetre.touche("Escape")
    fenetre.attendre(lambda: titre not in fenetre.texte(), f"« {titre} » fermé")
    fenetre.voir("À qui écrire Sacha Témoin")


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-22")
def test_echap_ferme_d_abord_la_question(ouvrir: Ouvrir, essai: Essai) -> None:
    """Ce qui s'est ouvert en dernier se ferme d'abord : la saisie du contact attend."""
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.cliquer("Ajouter un contact")
    fenetre.remplir("Nom", "Sacha Témoin")
    fenetre.choisir("Archiver ou supprimer", "Supprimer")
    fenetre.voir("Supprimer définitivement la fiche ?")
    fenetre.touche("Escape")
    fenetre.attendre(lambda: "définitivement" not in fenetre.texte(), "la question fermée")
    assert fenetre.valeur("Nom") == "Sacha Témoin"
    fenetre.touche("Escape")
    fenetre.voir("Contact à trouver")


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


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-16")
@pytest.mark.exemple("entreprises-17")
def test_modifier_et_supprimer_le_contact_choisi(ouvrir: Ouvrir, essai: Essai) -> None:
    """Pas le premier de la fiche, et sans en ajouter un autre."""
    numero = essai.ajouter("Société Exemple", contact_nom="Sacha Témoin")
    vide = dict.fromkeys(("fonction", "mail", "telephone"), "")
    for nom in ("Noa Modèle", "Alix Exemple"):
        essai.demander("ajouter_contact", entreprise=numero, nom=nom, **vide)
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.cliquer("Noa Modèle")
    fenetre.voir("À qui écrire Noa Modèle")
    fenetre.cliquer("Modifier")
    fenetre.voir("Modifier ce contact")
    assert fenetre.valeur("Nom") == "Noa Modèle"
    fenetre.remplir("Fonction", "Recrutement")
    fenetre.cliquer("Enregistrer")
    fenetre.voir("À qui écrire Noa Modèle Recrutement")
    fenetre.cliquer("Alix Exemple")
    fenetre.voir("À qui écrire Alix Exemple")
    fenetre.cliquer("Supprimer")
    fenetre.voir("Supprimer ce contact ? Alix Exemple")
    fenetre.cliquer("Supprimer")
    fenetre.voir("Contact supprimé.")
    fenetre.fermer()
    contacts = essai.fiche("Société Exemple")["contacts"]
    assert [(contact["nom"], contact["fonction"]) for contact in contacts] == [
        ("Sacha Témoin", ""),
        ("Noa Modèle", "Recrutement"),
    ]


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-65")
def test_le_refus_du_pc_se_dit_partout(ouvrir: Ouvrir, essai: Essai) -> None:
    refus = "Pas enregistré : ton PC refuse l’écriture."
    essai.ajouter("Société Exemple")
    essai.fermer()
    essai.fichier.chmod(0o400)
    try:
        fenetre = ouvrir()
        fenetre.cliquer("Société Exemple")
        fenetre.choisir("Archiver ou supprimer", "Archiver")
        fenetre.voir(refus)
        fenetre.cliquer("Fermer")
        fenetre.choisir("Archiver ou supprimer", "Supprimer")
        fenetre.cliquer("Supprimer", dans=".avis")
        fenetre.voir(refus)
        fenetre.voir("Société Exemple. Fiche à remplir")
        fenetre.fermer()
    finally:
        essai.fichier.chmod(0o600)


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-20")
def test_une_fiche_archivee_ne_s_archive_plus(ouvrir: Ouvrir, essai: Essai) -> None:
    essai.demander("archiver", numero=essai.ajouter("Société Exemple"))
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("1 archivée")
    fenetre.cliquer("Société Exemple")
    fenetre.voir("Remettre dans la liste")
    fenetre.choisir("Archiver ou supprimer")
    fenetre.voir("Archiver ou supprimer Supprimer")


@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("entreprises-20")
@pytest.mark.parametrize("sortie", ["un clic dans le vide", "Tab"])
def test_un_menu_quitte_se_ferme(ouvrir: Ouvrir, essai: Essai, sortie: str) -> None:
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.choisir("Archiver ou supprimer")
    menu = "document.querySelector('[role=menu]') !== null"
    fenetre.attendre(lambda: fenetre.lire(menu, bool), "le menu ouvert")
    if sortie == "Tab":
        fenetre.touche("Tab")
        fenetre.touche("Tab")
    else:
        titre = "document.querySelector('h1').getBoundingClientRect()"
        x, y = fenetre.lire(f"[{titre}.x + 4, {titre}.y + 4]", list)
        for genre in ("mousePressed", "mouseReleased"):
            fenetre.outil(
                "Input.dispatchMouseEvent", type=genre, x=x, y=y, button="left", clickCount=1
            )
    fenetre.attendre(lambda: not fenetre.lire(menu, bool), "le menu fermé")


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-18")
def test_une_demande_attend_celle_d_avant(ouvrir: Ouvrir, essai: Essai) -> None:
    """La première note part en retard : la seconde ne passe pas devant."""
    essai.ajouter("Société Exemple")
    essai.fermer()
    fenetre = ouvrir()
    fenetre.cliquer("Société Exemple")
    fenetre.voir("Contact à trouver")
    fenetre.ordre(
        "js",
        """(() => {
          const api = window.pywebview.api, demander = api.demander;
          window.gardees = 0;
          api.demander = async (message) => {
            if (message.notes === "Une") await new Promise((fini) => setTimeout(fini, 400));
            const reponse = await demander(message);
            window.gardees += message.action === "noter";
            return reponse;
          };
        })()""",
    )
    fenetre.remplir("Mes notes", "Une")
    fenetre.taper(" note")
    fenetre.cliquer("Entreprises", dans="main")
    fenetre.voir("1 entreprise.")
    fenetre.attendre(lambda: fenetre.lire("window.gardees", int) == 2, "les deux notes gardées")
    fenetre.fermer()
    assert essai.fiche("Société Exemple")["notes"] == "Une note"
