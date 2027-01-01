"""Ce qu'une fiche, un contact et un domaine peuvent contenir."""

import pytest

from sillage.entreprises.regles import domaines, fiche
from sillage.entreprises.regles.fiche import Contact, Fiche, Refus


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("socle-07")
def test_les_espaces_en_trop_partent() -> None:
    saisie = Fiche("   Société   Exemple  ", siren=" 000 000 000 ", activite=" Une\n\nligne ")
    assert fiche.nettoyer(saisie) == Fiche(
        "Société Exemple", siren="000000000", activite="Une\n\nligne"
    )
    assert fiche.nettoyer(Contact(mail=" sacha@example.com ")) == Contact(mail="sacha@example.com")


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("socle-06")
def test_un_nom_vide_est_refuse() -> None:
    assert fiche.refus_de_la_fiche(Fiche("")) == Refus("Il manque le nom.")


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("socle-11")
def test_un_nom_a_200_caracteres_au_plus() -> None:
    assert fiche.refus_de_la_fiche(Fiche("a" * 200)) is None
    refus = Refus("Ce nom est trop long : 200 caractères au plus.")
    assert fiche.refus_de_la_fiche(Fiche("a" * 201)) == refus


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-12")
@pytest.mark.parametrize("siren", ["123", "00000000", "0000000000", "00000000a", "٠٠٠٠٠٠٠٠٠"])
def test_un_siren_a_neuf_chiffres(siren: str) -> None:
    refus = Refus("Un SIREN a 9 chiffres.", "siren")
    assert fiche.refus_de_la_fiche(Fiche("Société Exemple", siren=siren)) == refus
    assert fiche.refus_de_la_fiche(Fiche("Société Exemple", siren="000000000")) is None


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-13")
def test_une_adresse_mail_tient_lieu_de_nom() -> None:
    assert Contact("Sacha Témoin", mail="sacha@example.com").titre == "Sacha Témoin"
    assert Contact(mail="contact@example.com").titre == "contact@example.com"


@pytest.mark.exigence("ENT-01")
@pytest.mark.exemple("entreprises-14")
@pytest.mark.exemple("entreprises-15")
@pytest.mark.exemple("entreprises-66")
@pytest.mark.parametrize(
    ("contact", "refus"),
    [
        (Contact("Sacha Témoin"), None),
        (Contact(mail="contact@example.com"), None),
        (
            Contact(telephone="06 39 98 00 01"),
            Refus("Il manque un nom ou une adresse mail.", "nom"),
        ),
        (Contact(mail="alix"), Refus("L’adresse mail n’est pas valable.", "mail")),
        (Contact(mail="alix@example"), Refus("L’adresse mail n’est pas valable.", "mail")),
        (
            Contact("Alix Exemple", mail="a lix@example.com"),
            Refus("L’adresse mail n’est pas valable.", "mail"),
        ),
        (
            Contact(mail="alix@example.com sacha"),
            Refus("L’adresse mail n’est pas valable.", "mail"),
        ),
        (
            Contact("Alix Exemple", fonction="a" * 201),
            Refus("Ce texte est trop long : 200 caractères au plus.", "fonction"),
        ),
    ],
)
def test_ce_qu_un_contact_doit_avoir(contact: Contact, refus: Refus | None) -> None:
    assert fiche.refus_du_contact(contact) == refus


@pytest.mark.exemple("entreprises-66")
def test_un_texte_long_a_5000_caracteres_au_plus() -> None:
    assert fiche.refus_de_la_fiche(Fiche("Société Exemple", activite="a" * 5000)) is None
    refus = Refus("Ce texte est trop long : 5\u202f000 caractères au plus.", "activite")
    assert fiche.refus_de_la_fiche(Fiche("Société Exemple", activite="a" * 5001)) == refus


@pytest.mark.exigence("ENT-10")
@pytest.mark.exemple("entreprises-35")
@pytest.mark.exemple("entreprises-36")
def test_ce_qui_manque_encore() -> None:
    assert fiche.manque(Fiche("Ardelis")) == ["la taille", "le type", "le domaine"]
    assert fiche.manque(Fiche("Ardelis", taille="10 à 249", type="PME")) == ["le domaine"]
    complete = Fiche("Ardelis", taille="10 à 249", type="PME", domaines=("Industrie",))
    assert fiche.manque(complete) == []


@pytest.mark.exemple("entreprises-19")
@pytest.mark.parametrize(
    ("texte", "adresse"),
    [
        ("laureane.example", "https://laureane.example"),
        ("www.laureane.example/emplois?page=1", "https://www.laureane.example/emplois?page=1"),
        ("http://laureane.example", "http://laureane.example"),
        ("HTTPS://laureane.example:8080/", "https://laureane.example:8080/"),
        ("file:///C:/", None),
        ("file://serveur.example", None),
        ("javascript:alert(1)", None),
        (r"\\serveur.example\partage", None),
        ("C:/Windows/notepad.exe", None),
        ("laureane.example --option", None),
        ('laureane.example/"&calc', None),
        ("contact@example.com", None),
        ("bientôt", None),
        ("", None),
    ],
)
def test_seule_une_adresse_de_site_s_ouvre(texte: str, adresse: str | None) -> None:
    assert fiche.adresse_de_site(texte) == adresse


CONNUS = ["Santé", "Énergie"]


@pytest.mark.exemple("entreprises-11")
@pytest.mark.exemple("entreprises-33")
@pytest.mark.parametrize(
    ("saisie", "nom"),
    [
        ("sante", "Santé"),
        (" ENERGIE ", "Énergie"),
        ("cybersécurité", "Cybersécurité"),
        ("énergie  verte", "Énergie verte"),
    ],
)
def test_un_domaine_deja_la_ne_se_double_pas(saisie: str, nom: str) -> None:
    assert domaines.nommer(saisie, CONNUS) == nom


@pytest.mark.exemple("entreprises-11")
def test_un_domaine_a_un_nom() -> None:
    assert domaines.refus_du_domaine("Énergie") is None
    assert domaines.refus_du_domaine(" - ") == Refus("Il manque le nom du domaine.")
    trop_long = Refus("Ce nom est trop long : 200 caractères au plus.")
    assert domaines.refus_du_domaine("a" * 201) == trop_long
