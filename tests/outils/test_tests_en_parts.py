"""Lancer les tests en parts : tous passent, un échec se voit, aucun n'est oublié."""

from pathlib import Path

import pytest

import tests_en_parts

BON = "def test_{0}():\n    assert True\n"


@pytest.fixture
def projet(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Un projet minuscule, partagé en trois malgré son peu de tests."""
    (tmp_path / "pytest.ini").write_text("[pytest]\naddopts = -q\n", encoding="utf-8")
    (tmp_path / "test_a.py").write_text("".join(map(BON.format, "abcde")), encoding="utf-8")
    monkeypatch.setattr(tests_en_parts, "RACINE", tmp_path)
    monkeypatch.setattr(tests_en_parts, "PAR_PART_AU_MOINS", 2)
    monkeypatch.setattr(tests_en_parts, "coeurs", lambda: 6)
    # Ce test tourne lui-même dans une part : ses mesures ne vont pas dans celles de la part.
    monkeypatch.setenv("COVERAGE_FILE", str(tmp_path / "part" / ".coverage.7"))
    return tmp_path


@pytest.mark.parametrize("combien", [0, 1, 2, 7, 530])
@pytest.mark.parametrize("parts", [1, 3, 8])
def test_chaque_test_est_dans_une_seule_part(combien: int, parts: int) -> None:
    tests = [f"test_{rang}" for rang in range(combien)]
    partages = tests_en_parts.partager(tests, parts)
    assert sorted(test for part in partages for test in part) == sorted(tests)
    assert all(partages), "une part vide lancerait toute la suite"
    assert len(partages) == min(parts, combien)


def test_tout_passe(projet: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert tests_en_parts.principal() == 0
    assert "5 tests, 3 à la fois" in capsys.readouterr().out
    assert (projet / ".coverage").exists(), "les mesures des parts sont réunies"


def test_un_seul_echec_suffit(projet: Path, capsys: pytest.CaptureFixture[str]) -> None:
    faux = "def test_faux():\n    assert 1 == 2\n"
    (projet / "test_b.py").write_text(faux, encoding="utf-8")
    assert tests_en_parts.principal() == 1
    assert "FAILED test_b.py::test_faux" in capsys.readouterr().out


def test_un_fichier_illisible_arrete_tout(projet: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (projet / "test_b.py").write_text("import absent_de_ce_pc\n", encoding="utf-8")
    assert tests_en_parts.principal() == 1
    assert "absent_de_ce_pc" in capsys.readouterr().out


def test_sans_aucun_test_c_est_un_echec(projet: Path) -> None:
    (projet / "test_a.py").unlink()
    assert tests_en_parts.principal() == 1
