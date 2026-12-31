"""Clair ou sombre : comme Windows, jusqu'à ce que l'utilisateur choisisse avec la lune."""

import sqlite3

from sillage.socle.base import ecriture_refusee
from sillage.socle.journal import Fait, Journal


class Apparence:
    def __init__(self, base: sqlite3.Connection | None, en_sombre: bool, journal: Journal) -> None:
        self._base = base
        self._journal = journal
        self.theme = self._choisi() or ("sombre" if en_sombre else "clair")

    def changer(self) -> dict[str, str]:
        """Passe à l'autre thème. Si le PC refuse de le garder, il change quand même."""
        suivant = "clair" if self.theme == "sombre" else "sombre"
        try:
            self._garder(suivant)
        except sqlite3.OperationalError as erreur:
            if not ecriture_refusee(erreur):
                raise
            self._journal.noter(Fait.ECRITURE_REFUSEE, erreur=erreur)
        self.theme = suivant  # après une erreur imprévue, le thème reste celui de l'écran
        return {"theme": self.theme}

    def _choisi(self) -> str | None:
        if self._base is None:
            return None
        ligne = self._base.execute("SELECT valeur FROM reglage WHERE cle = 'theme'").fetchone()
        return ligne[0] if ligne else None

    def _garder(self, theme: str) -> None:
        if self._base is not None:
            self._base.execute(
                "INSERT INTO reglage (cle, valeur) VALUES ('theme', ?)"
                " ON CONFLICT (cle) DO UPDATE SET valeur = excluded.valeur",
                (theme,),
            )
