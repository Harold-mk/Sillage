"""Les phrases que l'écran reçoit toutes prêtes."""

import pytest

from sillage.entreprises import interface
from sillage.entreprises.cas_usage import Entreprise


@pytest.mark.exemple("socle-01")
def test_une_liste_vide_invite_a_commencer() -> None:
    page = interface.page_liste([])
    assert (page["titre"], page["suite"]) == ("Entreprises.", "Ta liste est vide.")


@pytest.mark.exemple("socle-12")
def test_le_titre_compte_les_entreprises() -> None:
    assert interface.page_liste([Entreprise(1, "Société Exemple")])["titre"] == "1 entreprise."
    deux = [Entreprise(2, "Ateliers Morvane"), Entreprise(1, "Société Exemple")]
    page = interface.page_liste(deux)
    assert (page["titre"], page["suite"]) == ("2 entreprises.", "")
    assert page["sous"] == "Par ordre alphabétique"
    assert (page["noms"], page["numeros"]) == (["Ateliers Morvane", "Société Exemple"], [2, 1])
