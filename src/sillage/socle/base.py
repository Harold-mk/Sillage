"""La base SQLite : un seul fichier, qui naît entier et n'est jamais remplacé."""

import sqlite3
from pathlib import Path

MIGRATIONS = sorted((Path(__file__).parent / "migrations").glob("[0-9]*.sql"))
VERSION = len(MIGRATIONS)
REFUS_D_ECRIRE = {
    sqlite3.SQLITE_FULL,
    sqlite3.SQLITE_READONLY,
    sqlite3.SQLITE_IOERR,
    sqlite3.SQLITE_CANTOPEN,
    sqlite3.SQLITE_BUSY,
}


class DonneesIllisiblesError(Exception):
    """Le fichier est là, mais ce n'est pas une base de Sillage en bon état."""


class VersionPlusRecenteError(Exception):
    """Un Sillage plus récent a déjà ouvert ces données."""


def ouvrir(fichier: Path) -> sqlite3.Connection:
    """Ouvre la base, ou la crée si le fichier n'existe pas. Un fichier refusé reste intact."""
    if not fichier.exists():
        _creer(fichier)
    base = _connecter(fichier)
    try:
        base.execute("PRAGMA synchronous = FULL")  # chaque écriture est sur le disque (SAU-04)
        _verifier(base)
    except sqlite3.DatabaseError as erreur:
        base.close()
        raise DonneesIllisiblesError from erreur
    except Exception:
        base.close()
        raise
    return base


def ecriture_refusee(erreur: sqlite3.OperationalError) -> bool:
    """Vrai si le PC refuse d'écrire. Toute autre erreur est un défaut de Sillage."""
    return erreur.sqlite_errorcode & 0xFF in REFUS_D_ECRIRE  # le code principal de SQLite


def creation_refusee(fichier: Path, erreur: Exception) -> bool:
    """Vrai si le PC a refusé de créer les données : le fichier n'a jamais reçu son nom."""
    if fichier.exists():
        return False
    refus_de_sqlite = isinstance(erreur, sqlite3.OperationalError) and ecriture_refusee(erreur)
    return refus_de_sqlite or isinstance(erreur, OSError)


def _connecter(fichier: Path) -> sqlite3.Connection:
    """La fenêtre répond depuis plusieurs fils : le pont les fait passer un par un."""
    return sqlite3.connect(fichier, autocommit=True, check_same_thread=False)


def _creer(fichier: Path) -> None:
    """Prépare la base à côté, puis lui donne son nom : un arrêt ne laisse rien à moitié."""
    brouillon = fichier.with_name(fichier.name + ".nouveau")
    brouillon.unlink(missing_ok=True)
    base = _connecter(brouillon)
    try:
        for migration in MIGRATIONS:
            base.executescript(migration.read_text(encoding="utf-8"))
        base.execute(f"PRAGMA user_version = {VERSION}")
    finally:
        base.close()
    brouillon.rename(fichier)


def _verifier(base: sqlite3.Connection) -> None:
    version = base.execute("PRAGMA user_version").fetchone()[0]
    if version > VERSION:
        raise VersionPlusRecenteError
    etat = base.execute("PRAGMA quick_check(1)").fetchone()[0]
    if version == 0 or etat != "ok":
        raise DonneesIllisiblesError
