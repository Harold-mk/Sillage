"""La liste des entreprises, rangée dans la base."""

import sqlite3

from sillage.entreprises.cas_usage import EcritureRefuseeError, Entreprise
from sillage.socle.base import ecriture_refusee
from sillage.socle.journal import Fait, Journal


class EntreprisesSqlite:
    def __init__(self, base: sqlite3.Connection, journal: Journal) -> None:
        self._base = base
        self._journal = journal

    def toutes(self) -> list[Entreprise]:
        return [
            Entreprise(*ligne) for ligne in self._base.execute("SELECT id, nom FROM entreprise")
        ]

    def nom_connu(self, recherche: str) -> str | None:
        ligne = self._base.execute(
            "SELECT nom FROM entreprise WHERE nom_recherche = ? ORDER BY id", (recherche,)
        ).fetchone()
        return ligne[0] if ligne else None

    def ajouter(self, nom: str, recherche: str) -> None:
        """Rend la main une fois l'entreprise sur le disque."""
        try:
            ligne = self._base.execute(
                "INSERT INTO entreprise (nom, nom_recherche) VALUES (?, ?)", (nom, recherche)
            )
        except sqlite3.OperationalError as erreur:
            if not ecriture_refusee(erreur):
                raise
            self._journal.noter(Fait.ECRITURE_REFUSEE, erreur=erreur)
            raise EcritureRefuseeError from erreur
        self._journal.noter(Fait.ENTREPRISE_CREEE, numero=ligne.lastrowid)
