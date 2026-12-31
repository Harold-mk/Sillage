"""Les phrases que l'écran reçoit toutes prêtes."""

import pytest

from sillage.entreprises import interface


@pytest.mark.exemple("socle-01")
def test_une_liste_vide_invite_a_commencer() -> None:
    page = interface.page_liste([])
    assert (page["titre"], page["suite"]) == ("Entreprises.", "Ta liste est vide.")


@pytest.mark.exemple("socle-12")
def test_le_titre_compte_les_entreprises() -> None:
    assert interface.page_liste(["Société Exemple"])["titre"] == "1 entreprise."
    page = interface.page_liste(["Ateliers Morvane", "Société Exemple"])
    assert (page["titre"], page["suite"]) == ("2 entreprises.", "")
    assert page["sous"] == "Par ordre alphabétique"
