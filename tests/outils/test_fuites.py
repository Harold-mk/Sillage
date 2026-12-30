"""Rien de privé dans un dépôt public. Les fausses données sont écrites en morceaux."""

from pathlib import Path, PurePosixPath

import pytest

import fuites

MAIL_REEL = "prenom.nom" + "@" + "gmail.com"
TELEPHONE_REEL = "06 12 " + "34 56 78"
CLE_REELLE = "sk-" + "ant-api03-abcdefgh12345678"


@pytest.mark.parametrize(
    "nom",
    [
        "docs/analyse.md",
        "specs/socle/spec.md",
        "maquettes/accueil.html",
        "relectures/socle.md",
        "ecrans/Accueil.dc.html",
        "tests/sillage.db",
        "tests/cv.pdf",
        ".env",
        ".env.local",
        "tests/accueil.png",
    ],
)
def test_un_fichier_prive_est_refuse(nom: str) -> None:
    assert fuites.dans_le_nom(PurePosixPath(nom))


@pytest.mark.parametrize(
    "nom",
    [
        "src/sillage/suivi/regles.py",
        "tests/pieges/cv_abime.pdf",
        "src/sillage/socle/icone/sillage.png",
        "README.md",
    ],
)
def test_un_fichier_du_code_est_accepte(nom: str) -> None:
    assert not fuites.dans_le_nom(PurePosixPath(nom))


@pytest.mark.parametrize("texte", [MAIL_REEL, TELEPHONE_REEL, "+33 6 " + "12345678", CLE_REELLE])
def test_une_donnee_reelle_est_refusee_sans_etre_recopiee(texte: str) -> None:
    fautes = fuites.dans_le_texte("exemple.py", f"avant {texte} après", [])
    assert len(fautes) == 1
    assert texte not in fautes[0]


@pytest.mark.parametrize(
    "texte",
    [
        "camille@example.com",
        "contact@rh.example.org",
        "06 39 98 12 34",
        "+33639981234",
        "version 10.4.2, empreinte 3d3c42e5aac5ba805825da76410c181273ba90b1",
        "@pytest.mark.exigence",
    ],
)
def test_une_donnee_fictive_est_acceptee(texte: str) -> None:
    assert not fuites.dans_le_texte("exemple.py", texte, [])


def test_la_liste_privee_interdit_un_vrai_nom(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "specs").mkdir()
    liste = tmp_path / "mots-interdits.txt"
    liste.write_text("# de vrais noms\n\nMartin Réel\n", encoding="utf-8")
    monkeypatch.setenv("SILLAGE_PRIVE", str(tmp_path))
    interdits = fuites.mots_interdits(tmp_path)
    assert fuites.dans_le_texte("exemple.py", "écrit par martin réel", interdits)
    assert not fuites.dans_le_texte("exemple.py", "écrit par Société Exemple", interdits)


@pytest.mark.parametrize(
    ("mail", "neutre"),
    [
        ("noreply" + "@" + "anthropic.com", False),
        ("123+compte@users.noreply.github.com", True),
        ("noreply@github.com", True),
        (MAIL_REEL, False),
    ],
)
def test_l_adresse_d_un_commit(mail: str, neutre: bool) -> None:
    assert fuites.mail_de_commit_neutre(mail) is neutre
