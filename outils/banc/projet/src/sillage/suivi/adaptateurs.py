"""Le suivi dans la base."""

import sqlite3
from datetime import date


class RelancesSqlite:
    """Range les relances dans la table « relance »."""

    def __init__(self, base: sqlite3.Connection) -> None:
        self._base = base

    def enregistrer(self, candidature: int, prevue_le: date) -> None:
        self._base.execute(
            "INSERT INTO relance (candidature_id, origine, prevue_le) VALUES (?, 'envoi', ?)",
            (candidature, prevue_le.isoformat()),
        )
