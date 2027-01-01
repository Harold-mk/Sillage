"""Les nombres, les listes et les dates écrits en français."""

from datetime import date

import pytest

from sillage.commun import phrases

AUJOURD_HUI = date(2027, 1, 12)


@pytest.mark.exemple("entreprises-54")
@pytest.mark.parametrize(
    ("valeur", "texte"),
    [(0, "0 ligne"), (1, "1 ligne"), (2, "2 lignes"), (1500, "1\u202f500 lignes")],
)
def test_compter(valeur: int, texte: str) -> None:
    assert phrases.compter(valeur, "ligne") == texte


@pytest.mark.exemple("entreprises-34")
@pytest.mark.parametrize(
    ("elements", "texte"),
    [
        ([], ""),
        (["le type"], "le type"),
        (["le type", "le domaine"], "le type et le domaine"),
        (["la taille", "le type", "le domaine"], "la taille, le type et le domaine"),
    ],
)
def test_enumerer(elements: list[str], texte: str) -> None:
    assert phrases.enumerer(elements) == texte


@pytest.mark.exemple("entreprises-40")
@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("Énergie", "énergie"),
        ("Énergie Verte", "énergie Verte"),
        ("E-commerce", "e-commerce"),
        ("PME", "PME"),
        ("IA", "IA"),
        ("BTP", "BTP"),
        ("ESN ou conseil", "ESN ou conseil"),
        ("SaaS", "SaaS"),
        ("IoT", "IoT"),
        ("R&D", "R&D"),
        ("B2B", "B2B"),
        ("", ""),
    ],
)
def test_une_minuscule_sauf_pour_un_sigle(texte: str, attendu: str) -> None:
    assert phrases.minuscule(texte) == attendu


@pytest.mark.exemple("entreprises-45")
def test_un_petit_nombre_s_ecrit_en_lettres() -> None:
    assert [phrases.en_lettres(valeur) for valeur in (2, 9, 10)] == ["deux", "neuf", "10"]


@pytest.mark.exemple("entreprises-55")
@pytest.mark.parametrize(
    ("octets", "texte"),
    [(0, "0 Ko"), (12, "1 Ko"), (214 * 1024, "214 Ko"), (1024 * 1024 * 3 // 2, "1,5 Mo")],
)
def test_le_poids_d_un_fichier(octets: int, texte: str) -> None:
    assert phrases.poids(octets) == texte


@pytest.mark.exemple("entreprises-46")
def test_un_texte_trop_long_s_abrege() -> None:
    assert phrases.abreger("Banque", 6) == "Banque"
    assert phrases.abreger("Banque et assurance", 7) == "Banque…"


@pytest.mark.exemple("entreprises-11")
def test_une_majuscule_au_debut_seulement() -> None:
    assert phrases.majuscule("énergie Verte") == "Énergie Verte"


@pytest.mark.exemple("entreprises-34")
@pytest.mark.parametrize(
    ("jour", "court", "long"),
    [
        (date(2027, 1, 12), "12 janv.", "12 janvier"),
        (date(2027, 5, 1), "1er mai", "1er mai"),
        (date(2026, 12, 31), "31 déc. 2026", "31 décembre 2026"),
    ],
)
def test_une_date(jour: date, court: str, long: str) -> None:
    assert phrases.jour_court(jour, AUJOURD_HUI) == court
    assert phrases.jour_long(jour, AUJOURD_HUI) == long
