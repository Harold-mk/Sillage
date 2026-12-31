"""Le pont : la seule porte entre l'écran et Python, qui vérifie chaque message."""

import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from sillage.socle.journal import Journal
from sillage.socle.pont import Action, MessageInvalideError, Pont


@pytest.fixture
def journal(tmp_path: Path) -> Journal:
    return Journal(tmp_path / "journal.txt")


def doubler(nom: str) -> dict[str, object]:
    return {"nom": nom * 2}


def test_un_message_conforme_est_transmis(journal: Journal) -> None:
    pont = Pont({"doubler": Action(doubler, {"nom": str})}, journal)
    assert pont.demander({"action": "doubler", "nom": "ab"}) == {"nom": "abab"}
    journal.close()


@pytest.mark.parametrize(
    "message",
    [
        "doubler",
        {},
        {"action": "inconnue"},
        {"action": ["doubler"], "nom": "ab"},
        {"action": "doubler"},
        {"action": "doubler", "nom": 3},
        {"action": "doubler", "nom": "ab", "surprise": 1},
    ],
)
def test_un_message_mal_forme_est_refuse(journal: Journal, message: object) -> None:
    pont = Pont({"doubler": Action(doubler, {"nom": str})}, journal)
    with pytest.raises(MessageInvalideError):
        pont.demander(message)
    journal.close()


@pytest.mark.exigence("SEC-03")
def test_une_erreur_imprevue_est_notee_puis_transmise(journal: Journal, tmp_path: Path) -> None:
    def rater() -> dict[str, object]:
        raise ZeroDivisionError("Société Exemple")

    pont = Pont({"rater": Action(rater, {})}, journal)
    with pytest.raises(ZeroDivisionError):
        pont.demander({"action": "rater"})
    journal.close()
    assert "ZeroDivisionError" in (tmp_path / "journal.txt").read_text(encoding="utf-8")


def test_deux_demandes_passent_l_une_apres_l_autre(journal: Journal) -> None:
    """La base n'a qu'une connexion : deux demandes ensemble pourraient mélanger leurs écritures."""
    ensemble = threading.Barrier(2)

    def croiser() -> dict[str, object]:
        try:
            ensemble.wait(0.3)
        except threading.BrokenBarrierError:
            return {"croisees": False}
        return {"croisees": True}

    pont = Pont({"croiser": Action(croiser, {})}, journal)
    with ThreadPoolExecutor(2) as fils:
        reponses = list(fils.map(pont.demander, [{"action": "croiser"}] * 2))
    journal.close()
    assert reponses == [{"croisees": False}] * 2
