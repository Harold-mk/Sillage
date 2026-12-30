"""Ce que l'utilisateur peut demander au suivi."""

from datetime import date
from typing import Protocol

from sillage.suivi.regles import date_premiere_relance


class Relances(Protocol):
    """Ce dont le suivi a besoin pour garder une relance, sans savoir comment."""

    def enregistrer(self, candidature: int, prevue_le: date) -> None: ...


def planifier_premiere_relance(relances: Relances, candidature: int, envoyee_le: date) -> date:
    """Calcule la date, puis la fait enregistrer."""
    prevue_le = date_premiere_relance(envoyee_le)
    relances.enregistrer(candidature, prevue_le)
    return prevue_le
