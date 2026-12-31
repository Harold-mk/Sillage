"""L'horloge : le seul endroit qui demande la date à Windows. Les tests en donnent une autre."""

from collections.abc import Callable
from datetime import date

Horloge = Callable[[], date]


def aujourd_hui() -> date:
    return date.today()  # noqa: DTZ011  (le jour du PC, celui que l'utilisateur vit)
