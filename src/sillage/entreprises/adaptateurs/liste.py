"""La liste des entreprises, lue dans la base."""

import sqlite3

from sillage.entreprises.cas_usage.liste import Entreprise


class ListeSqlite:
    def __init__(self, base: sqlite3.Connection) -> None:
        self._base = base

    def toutes(self) -> list[Entreprise]:
        lignes = self._base.execute("SELECT id, nom FROM entreprise WHERE archivee_le IS NULL")
        return [Entreprise(numero, nom) for numero, nom in lignes]
