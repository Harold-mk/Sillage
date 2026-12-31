"""Ce qu'un import ajouterait, avant que rien ne soit enregistré."""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from typing import Any

import pytest

from sillage.commun.noms import nom_de_recherche
from sillage.entreprises.cas_usage.fiche import Connue, ContactLu, FicheLue
from sillage.entreprises.cas_usage.importation import Plan, Retenue, prevoir
from sillage.entreprises.regles.fiche import Contact, Fiche
from sillage.entreprises.regles.importation import Garde, cles_du_contact, completer
from sillage.entreprises.regles.tableau import Ligne

JOUR = date(2027, 1, 12)
PERSONNE = Contact()
SACHA = Contact("Sacha Témoin", "", "sacha@example.com")
DEPART = Fiche("Société Exemple", taille="10 à 249", type="start-up", domaines=("Énergie",))


class Rangement:
    """Des fiches données par le test, à la place de la base. Rien ne s'y écrit."""

    def __init__(self, *fiches: FicheLue) -> None:
        self.fiches = {lue.numero: lue for lue in fiches}

    def __getattr__(self, geste: str) -> Any:  # noqa: ANN401
        raise AssertionError(f"prévoir n'a pas à appeler « {geste} »")

    def lire(self, numero: int) -> FicheLue:
        return self.fiches[numero]

    def connues(self, recherche: str) -> list[Connue]:
        return [
            Connue(lue.numero, lue.fiche.nom)
            for lue in self.fiches.values()
            if nom_de_recherche(lue.fiche.nom) == recherche
        ]

    def domaines(self) -> list[str]:
        return ["Énergie", "Banque"]


def ligne(numero: int, nom: str, contact: Contact = PERSONNE, **textes: Any) -> Ligne:  # noqa: ANN401
    return Ligne(numero, Fiche(nom, **textes), contact)


def plan(lignes: Sequence[Ligne], *fiches: FicheLue) -> Plan:
    return prevoir(Rangement(*fiches), lignes, JOUR)


def seule(lignes: Sequence[Ligne], *fiches: FicheLue) -> Retenue:
    [retenue] = plan(lignes, *fiches).retenues
    return retenue


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-43")
def test_completer_ne_remplace_jamais() -> None:
    dit = Fiche("Société Exemple", taille="10 à 249", type="PME", site_web="exemple.example")
    apport = completer(DEPART, dit)
    assert apport.resultat == replace(DEPART, site_web="exemple.example")
    assert (apport.ajouts, apport.gardes) == (("site_web",), (Garde("start-up", "PME"),))


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-42")
@pytest.mark.parametrize(
    ("champ", "note", "dit", "pareil"),
    [
        ("groupe", "Groupe Kervadec", "groupe  KERVADEC", True),
        ("notes", "Une note.", "Une autre note.", False),
        ("site_web", "Exemple.example", "exemple.example", True),
        ("site_web", "mon-exemple.example", "monexemple.example", False),
        ("domaines", ("Énergie", "Banque"), ("Banque",), True),
        ("domaines", ("Énergie",), ("Énergie", "Banque"), False),
    ],
)
def test_une_difference_se_dit(
    champ: str, note: str | tuple[str, ...], dit: str | tuple[str, ...], pareil: bool
) -> None:
    connu, apport = (Fiche("Société Exemple", **{champ: v}) for v in (note, dit))  # type: ignore[arg-type]
    rendu = completer(connu, apport)
    assert rendu.resultat == connu
    assert (rendu.gardes == ()) is pareil


@pytest.mark.exemple("entreprises-40")
def test_ce_que_l_apercu_cite_reste_court() -> None:
    long = completer(replace(DEPART, notes="a" * 99), replace(DEPART, notes="Une\nnote"))
    assert long.gardes == (Garde(f"{'a' * 60}…", "Une note"),)
    dit = replace(DEPART, domaines=("Énergie", "Banque"))
    assert completer(DEPART, dit).gardes == (Garde("énergie", "énergie et banque"),)


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-44")
def test_un_contact_se_reconnait_a_son_adresse_puis_a_son_nom() -> None:
    assert cles_du_contact(SACHA) == [("mail", "sacha@example.com"), ("nom", "sacha temoin")]
    assert cles_du_contact(Contact("--")) == [("nom", "--")]
    un, deux = Contact(mail="a.b@example.com"), Contact(mail="ab@example.com")
    assert cles_du_contact(un) != cles_du_contact(deux), "un point change une adresse"


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-44")
@pytest.mark.parametrize(
    ("dit", "attendu", "ajouts", "remarques"),
    [
        (
            Contact("S. Témoin", "", "SACHA@example.com", "0639980001"),
            replace(SACHA, telephone="0639980001"),
            ("le téléphone de Sacha Témoin",),
            ("Garde « Sacha Témoin », ton fichier dit « S. Témoin ».",),
        ),
        (
            Contact("sacha temoin", "Recrutement"),
            replace(SACHA, fonction="Recrutement"),
            ("la fonction de Sacha Témoin",),
            (),
        ),
        (SACHA, SACHA, (), ()),
    ],
    ids=["par son adresse", "par son nom", "rien de nouveau"],
)
def test_un_contact_connu_se_complete(
    dit: Contact, attendu: Contact, ajouts: tuple[str, ...], remarques: tuple[str, ...]
) -> None:
    connue = FicheLue(7, DEPART, (ContactLu(3, SACHA),))
    retenue = seule([ligne(2, "SOCIETE EXEMPLE SAS", dit)], connue)
    assert retenue.fiche == replace(connue, contacts=(ContactLu(3, attendu),))
    assert (retenue.ajouts, retenue.remarques) == (ajouts, remarques)


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-44")
def test_entre_deux_homonymes_le_premier_se_complete() -> None:
    contacts = (ContactLu(3, SACHA), ContactLu(4, replace(SACHA, mail="autre@example.com")))
    retenue = seule(
        [ligne(2, DEPART.nom, Contact("Sacha Témoin", "Recrutement"))],
        FicheLue(7, DEPART, contacts),
    )
    complete = ContactLu(3, replace(SACHA, fonction="Recrutement"))
    assert retenue.fiche.contacts == (complete, contacts[1])


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-45")
def test_deux_lignes_reunies() -> None:
    noa = Contact("Noa Modèle")
    lignes = [
        ligne(6, "Groupe Kervadec", SACHA, type="PME"),
        ligne(7, "Atelier Cormeray"),
        ligne(9, "groupe kervadec SAS", noa, type="association", taille="10 à 249"),
        ligne(12, "Groupe Kervadec", replace(SACHA, mail="", telephone="0639980001")),
    ]
    kervadec, cormeray = plan(lignes).nouvelles
    assert (kervadec.lignes, cormeray.lignes) == ((6, 9, 12), (7,))
    assert kervadec.fiche.fiche == Fiche("Groupe Kervadec", taille="10 à 249", type="PME")
    contacts = [lu.contact for lu in kervadec.fiche.contacts]
    assert contacts == [replace(SACHA, telephone="0639980001"), noa]
    assert kervadec.remarques == (
        "Garde « PME », la ligne 9 dit « association ».",
        "Trois lignes portent ce nom : Sillage les réunit.",
        "À compléter plus tard : domaine.",
    )


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-45")
def test_deux_lignes_reunies_ne_repetent_pas_leur_remarque() -> None:
    faute = "Taille « grande » non reconnue : à compléter plus tard."
    lignes = [replace(ligne(numero, "Groupe Kervadec"), remarques=(faute,)) for numero in (6, 9)]
    assert seule(lignes).remarques == (
        faute,
        "Deux lignes portent ce nom : Sillage les réunit.",
        "À compléter plus tard : type et domaine.",
    )


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-40")
def test_deux_contacts_de_plus() -> None:
    lignes = [ligne(2, DEPART.nom, SACHA), ligne(3, DEPART.nom, Contact("Noa Modèle"))]
    retenue = seule(lignes, FicheLue(7, DEPART))
    assert retenue.ajouts == ("deux contacts",)
    assert [lu.numero for lu in retenue.fiche.contacts] == [0, 0]


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-40")
def test_une_nouvelle_est_a_completer_s_il_lui_manque_un_champ() -> None:
    complete = ligne(2, "Atelier Cormeray", taille="10 à 249", type="PME", domaines=("banque",))
    un, deux, trois = plan(
        [
            complete,
            ligne(3, "Banque Sélune"),
            replace(ligne(4, "Nova Tessère"), remarques=("Taille « grande » non reconnue : …",)),
        ]
    ).nouvelles
    assert [retenue.fiche.a_completer for retenue in (un, deux, trois)] == [False, True, True]
    assert un.fiche.importee_le == JOUR
    assert (un.remarques, un.fiche.fiche.domaines) == ((), ("Banque",))
    assert deux.remarques == ("À compléter plus tard : taille, type et domaine.",)
    assert trois.remarques[1:] == ("À compléter plus tard : type et domaine.",)


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-36")
@pytest.mark.parametrize("rappel", [True, False])
def test_l_import_ne_fait_que_retirer_un_rappel(rappel: bool) -> None:
    incomplete = FicheLue(7, replace(DEPART, taille="", domaines=()), a_completer=rappel)
    lignes = [ligne(2, DEPART.nom, taille="10 à 249")]
    assert seule(lignes, incomplete).fiche.a_completer is rappel
    lignes.append(ligne(3, DEPART.nom, domaines=("banque",)))
    retenue = seule(lignes, incomplete)
    assert (retenue.fiche.a_completer, retenue.fiche.importee_le) == (False, None)


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-47")
def test_un_domaine_nouveau_ne_s_annonce_qu_une_fois() -> None:
    lignes = [
        ligne(2, DEPART.nom, domaines=("cybersécurité",)),  # refusé : la fiche a déjà les siens
        ligne(3, "Nova Tessère", domaines=("cybersécurité", "Cybersecurite", "mer", "banque")),
        ligne(4, "Banque Sélune", domaines=("CYBERSECURITE",)),
    ]
    prevu = plan(lignes, FicheLue(7, DEPART))
    assert prevu.connues[0].remarques == ("Garde « énergie », ton fichier dit « cybersécurité ».",)
    nova, selune = prevu.nouvelles
    assert nova.fiche.fiche.domaines == ("Cybersécurité", "Mer", "Banque")
    assert nova.remarques[0] == "Nouveaux domaines ajoutés : cybersécurité et mer."
    assert selune.fiche.fiche.domaines == ("Cybersécurité",)
    assert selune.remarques == ("À compléter plus tard : taille et type.",)


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-53")
@pytest.mark.exemple("entreprises-66")
def test_les_lignes_laissees_de_cote() -> None:
    lignes = [
        replace(ligne(2, ""), reste="PME"),
        ligne(3, "Société Exemple", site_web="exemple.example"),
        ligne(4, "a" * 201),
        ligne(5, ""),
    ]
    prevu = plan(lignes, FicheLue(7, DEPART), FicheLue(8, DEPART))
    assert prevu.retenues == ()
    assert [(vue.lignes, vue.raison, vue.reste) for vue in prevu.ecartees] == [
        ((2,), "Il manque le nom.", "PME"),
        ((3,), "Deux fiches portent ce nom. Complète la bonne à la main.", ""),
        ((4,), "Ce nom est trop long : 200 caractères au plus.", ""),
        ((5,), "Il manque le nom.", ""),
    ]


@pytest.mark.exemple("entreprises-54")
def test_les_connues_qui_changent_passent_devant() -> None:
    autre = FicheLue(8, Fiche("Halden Énergie"))
    lignes = [ligne(2, DEPART.nom), ligne(3, "Halden Énergie", type="PME")]
    prevu = plan(lignes, FicheLue(7, DEPART), autre)
    assert [retenue.fiche.numero for retenue in prevu.connues] == [8, 7]


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-52")
def test_une_archivee_reste_archivee() -> None:
    archivee = FicheLue(7, DEPART, archivee_le=JOUR)
    retenue = seule([ligne(2, DEPART.nom, SACHA)], archivee)
    assert retenue.fiche.archivee_le == JOUR
    assert retenue.remarques == ("Archivée : complétée sans revenir dans ta liste.",)
    assert seule([ligne(2, DEPART.nom)], archivee).remarques == ()
