"""La base SQLite : un seul fichier, qui naît entier et n'est jamais remplacé."""

import sqlite3
from pathlib import Path

from sillage.commun.noms import nom_de_recherche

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
        _mettre_a_jour(base, _verifier(base))
    except Exception:
        base.close()  # un changement de forme commencé est annulé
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
    base = sqlite3.connect(fichier, autocommit=True, check_same_thread=False)
    base.create_function("nom_de_recherche", 1, nom_de_recherche, deterministic=True)
    return base


def _creer(fichier: Path) -> None:
    """Prépare la base à côté, puis lui donne son nom : un arrêt ne laisse rien à moitié."""
    brouillon = fichier.with_name(fichier.name + ".nouveau")
    brouillon.unlink(missing_ok=True)
    base = _connecter(brouillon)
    try:
        _mettre_a_jour(base, 0)
    finally:
        base.close()
    brouillon.rename(fichier)


def _mettre_a_jour(base: sqlite3.Connection, version: int) -> None:
    """Donne à la base la forme d'aujourd'hui en une seule écriture : tout change, ou rien."""
    if version == VERSION:
        return
    etapes = [migration.read_text(encoding="utf-8") for migration in MIGRATIONS[version:]]
    fin = f"PRAGMA user_version = {VERSION}; COMMIT;"
    base.executescript("\n".join(["BEGIN IMMEDIATE;", *etapes, fin]))


def _verifier(base: sqlite3.Connection) -> int:
    """La version de la base, si elle est en bon état. Règle aussi la façon d'écrire."""
    try:
        base.execute("PRAGMA synchronous = FULL")  # chaque écriture est sur le disque (SAU-04)
        base.execute("PRAGMA secure_delete = ON")  # un contenu supprimé est vraiment effacé
        base.execute("PRAGMA foreign_keys = ON")
        version: int = base.execute("PRAGMA user_version").fetchone()[0]
        if version > VERSION:
            raise VersionPlusRecenteError
        etat = base.execute("PRAGMA quick_check(1)").fetchone()[0]
    except sqlite3.DatabaseError as erreur:
        raise DonneesIllisiblesError from erreur
    if version == 0 or etat != "ok":
        raise DonneesIllisiblesError
    return version
