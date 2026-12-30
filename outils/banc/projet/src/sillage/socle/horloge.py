"""Le seul endroit qui lit l'heure du PC."""

from datetime import date, datetime


def aujourd_hui() -> date:
    return datetime.now().astimezone().date()
