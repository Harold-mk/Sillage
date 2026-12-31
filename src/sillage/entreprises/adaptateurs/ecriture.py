"""Un enregistrement : tout est écrit, ou rien ne change."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from sillage.entreprises.cas_usage.fiche import EcritureRefuseeError
from sillage.socle.base import ecriture_refusee
from sillage.socle.journal import Fait, Journal


@contextmanager
def en_une_fois(base: sqlite3.Connection, journal: Journal) -> Iterator[None]:
    """À la sortie, tout est sur le disque. Une erreur, même imprévue, annule tout."""
    try:
        base.execute("BEGIN IMMEDIATE")
        yield
        base.execute("COMMIT")
    except BaseException as erreur:
        if base.in_transaction:  # SQLite annule parfois de lui-même, disque plein par exemple
            base.execute("ROLLBACK")
        if isinstance(erreur, sqlite3.OperationalError) and ecriture_refusee(erreur):
            journal.noter(Fait.ECRITURE_REFUSEE, erreur=erreur)
            raise EcritureRefuseeError from erreur
        raise


@contextmanager
def lecture_d_ensemble(base: sqlite3.Connection) -> Iterator[None]:
    """Beaucoup de questions à la suite : la base ne se rouvre pas à chacune."""
    base.execute("BEGIN")
    try:
        yield
    finally:
        base.execute("ROLLBACK")  # rien n'a été écrit
