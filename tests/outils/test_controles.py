"""Une spec validée, sa liste publique et ses tests disent la même chose."""

import json
from pathlib import Path

import pytest

import controles

MAIL_REEL = "prenom.nom" + "@" + "gmail.com"

SPEC = """# Socle
- État : validée le 31 décembre 2026
- Exigences : SAU-04, QUA-01
- Exemples : 2
- Intégration : 1
"""
LISTE = {"socle": {"exigences": ["SAU-04", "QUA-01"], "exemples": 2, "integration": 1}}
TESTS = """
@pytest.mark.exigence("SAU-04")
@pytest.mark.exemple("socle-01")
def test_a(): ...
@pytest.mark.exigence("QUA-01")
@pytest.mark.exemple("socle-I1")
def test_b(): ...
"""
TEST_ECRAN = 'test("socle-02 : un nom vide est refusé", () => {});\n'


@pytest.fixture
def projet(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    ecrire(tmp_path / "tests" / "specs.json", json.dumps(LISTE))
    ecrire(tmp_path / "tests" / "integration" / "test_socle.py", TESTS)
    ecrire(tmp_path / "ecrans" / "src" / "Entreprises.test.tsx", TEST_ECRAN)
    ecrire(tmp_path / "prive" / "specs" / "socle" / "spec.md", SPEC)
    monkeypatch.delenv("SILLAGE_PRIVE", raising=False)
    return tmp_path


def ecrire(chemin: Path, texte: str) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(texte, encoding="utf-8")


def test_tout_est_prouve(projet: Path) -> None:
    assert controles.specs_prouvees(projet) == []
    assert controles.specs_annoncees(projet) == []


def test_un_exemple_sans_test_est_signale(projet: Path) -> None:
    ecrire(projet / "ecrans" / "src" / "Entreprises.test.tsx", 'test("autre", () => {});\n')
    assert controles.specs_prouvees(projet) == ["spec socle : socle-02 n'a aucun test"]


def test_un_numero_dans_un_commentaire_ne_prouve_rien(projet: Path) -> None:
    ecrire(projet / "ecrans" / "src" / "Entreprises.test.tsx", "// socle-02 : à faire\n")
    assert controles.specs_prouvees(projet) == ["spec socle : socle-02 n'a aucun test"]


def test_une_integration_sans_test_est_signalee(projet: Path) -> None:
    sans = TESTS.replace('@pytest.mark.exemple("socle-I1")\n', "")
    ecrire(projet / "tests" / "integration" / "test_socle.py", sans)
    assert controles.specs_prouvees(projet) == ["spec socle : socle-I1 n'a aucun test"]


@pytest.mark.parametrize("liste", [{}, {"socle": {**LISTE["socle"], "exemples": 1}}])
def test_la_liste_publique_ne_peut_pas_etre_raccourcie(
    projet: Path, liste: dict[str, object]
) -> None:
    ecrire(projet / "tests" / "specs.json", json.dumps(liste))
    assert len(controles.specs_annoncees(projet)) == 1


def test_une_spec_non_validee_ne_s_annonce_pas(projet: Path) -> None:
    attente = SPEC.replace("validée le 31 décembre 2026", "à valider")
    ecrire(projet / "prive" / "specs" / "socle" / "spec.md", attente)
    assert len(controles.specs_annoncees(projet)) == 1


def test_sans_dossier_prive_la_liste_publique_suffit(
    projet: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SILLAGE_PRIVE", str(projet / "absent"))
    assert controles.specs_annoncees(projet) == []


def test_les_reglages_de_pycharm_ne_sont_pas_du_code(projet: Path) -> None:
    """PyCharm réécrit .idea seul et git l'ignore : seul un envoi forcé le relit."""
    ecrire(projet / ".idea" / "workspace.xml", MAIL_REEL)
    assert controles.rien_de_prive(projet) == []
    ecrire(projet / "outils" / "exemple.py", MAIL_REEL)
    assert len(controles.rien_de_prive(projet)) == 1
