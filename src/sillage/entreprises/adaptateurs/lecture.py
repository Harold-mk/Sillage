"""Lire un fichier CSV dans un programme à part, qui ne peut ni figer ni abîmer Sillage (SEC-04).

python -m sillage.entreprises.adaptateurs.lecture <fichier>
"""

import csv
import io
import json
import os
import re
import subprocess
import sys
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from sillage.entreprises.cas_usage.importation import Rejet
from sillage.entreprises.regles.fiche import Contact, Fiche
from sillage.entreprises.regles.tableau import Ligne, Tableau, lire_ligne, reperer
from sillage.socle.journal import Fait, Journal

SECONDES = 20.0
OCTETS_AU_PLUS = 10 * 1024 * 1024
CLASSEURS = (b"PK\x03\x04", b"\xd0\xcf\x11\xe0")  # un classeur se reconnaît à ses premiers octets
CODAGES = ("utf-8-sig", "cp1252")  # les deux façons qu'Excel a d'enregistrer un CSV
PAS_DU_TEXTE = re.compile("[\x00-\x08\x0e-\x1f]")
# Une première ligne « sep=; » ne parle qu'à Excel, qui ne la montre pas et ne la compte pas.
POUR_EXCEL = re.compile(r"\Asep=.(?:\r\n?|\n|\Z)", re.I)


class LectureError(Exception):
    """Le programme de lecture s'est arrêté sans répondre."""


class LectureEnCours:
    """Le fichier est lu ailleurs. Le temps compte jusqu'à « abandonner », aperçu compris."""

    def __init__(self, fichier: Path, journal: Journal) -> None:
        self.octets = fichier.stat().st_size if fichier.exists() else 0
        self._recu: Tableau | Rejet | None = None
        self._journal = journal
        self._trop_long = self._abandonnee = False
        self._programme = subprocess.Popen(  # noqa: S603  (Sillage lui-même, sans interpréteur)
            [sys.executable, "-I", "-m", __spec__.name, str(fichier)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        self._minuterie = threading.Timer(SECONDES, self._couper)
        self._minuterie.daemon = True
        self._minuterie.start()
        self._attente = threading.Thread(target=self._recevoir, daemon=True)
        self._attente.start()

    @property
    def rendu(self) -> Tableau | Rejet | None:
        """Vide tant que la lecture n'est pas finie."""
        return Rejet.TROP_LONG if self._trop_long else self._recu

    def abandonner(self) -> None:
        self._abandonnee = True
        self._minuterie.cancel()
        self._programme.kill()
        self._attente.join()

    def _couper(self) -> None:
        self._trop_long = True
        self._programme.kill()

    def _recevoir(self) -> None:
        with self._programme as programme:
            recu = programme.stdout.read() if programme.stdout else b""
        if not self._trop_long and not self._abandonnee:
            self._recu = self._comprendre(recu)

    def _comprendre(self, recu: bytes) -> Tableau | Rejet:
        try:
            return _deballer(json.loads(recu))
        except ValueError as erreur:
            self._journal.noter(Fait.ERREUR_IMPREVUE, erreur=LectureError(erreur))
            return Rejet.ILLISIBLE


def lire(fichier: Path) -> Tableau | Rejet:
    try:
        with fichier.open("rb") as ouvert:
            contenu = ouvert.read(OCTETS_AU_PLUS + 1)
    except OSError:
        return Rejet.INACCESSIBLE
    if contenu.startswith(CLASSEURS):
        return Rejet.CLASSEUR
    if len(contenu) > OCTETS_AU_PLUS:
        return Rejet.TROP_GROS
    texte = _decoder(contenu)
    if texte is None:
        return Rejet.ILLISIBLE
    csv.field_size_limit(OCTETS_AU_PLUS)
    try:
        return _ranger(POUR_EXCEL.sub("", texte))
    except csv.Error:  # un guillemet jamais fermé, par exemple
        return Rejet.ILLISIBLE


def _decoder(contenu: bytes) -> str | None:
    for codage in CODAGES:
        try:
            texte = contenu.decode(codage)
        except UnicodeDecodeError:
            continue
        return None if PAS_DU_TEXTE.search(texte) else texte
    return None


def _ranger(texte: str) -> Tableau | Rejet:
    # À égalité, le premier : Excel en français sépare les colonnes par des points-virgules.
    separateur = max(";,", key=lambda essaye: _colonnes_connues(texte, essaye))
    lignes = _lignes(texte, separateur)
    _, titres = next(lignes, (0, []))
    if not titres:
        return Rejet.VIDE
    colonnes, autres = reperer(titres)
    if "nom" not in {colonne.champ for colonne in colonnes.values()}:
        return Rejet.SANS_NOM
    lues = tuple(lire_ligne(numero, cases, colonnes) for numero, cases in lignes)
    return Tableau(lues, tuple(autres)) if lues else Rejet.VIDE


def _colonnes_connues(texte: str, separateur: str) -> int:
    try:
        _, titres = next(_lignes(texte, separateur), (0, []))
    except csv.Error:
        return 0
    return len(reperer(titres)[0])


def _lignes(texte: str, separateur: str) -> Iterator[tuple[int, list[str]]]:
    """Les lignes qui disent quelque chose, avec le numéro qu'Excel leur donne."""
    lecteur = csv.reader(io.StringIO(texte, newline=""), delimiter=separateur, strict=True)
    for numero, cases in enumerate(lecteur, 1):
        if any(case.strip() for case in cases):
            yield numero, cases


def _emballer(rendu: Tableau | Rejet) -> dict[str, Any]:
    """Sans les champs vides : un gros fichier en a des millions."""
    if isinstance(rendu, Rejet):
        return {"rejet": rendu.value}
    lignes = [
        (
            ligne.numero,
            {champ: valeur for champ, valeur in vars(ligne.fiche).items() if valeur},
            {champ: valeur for champ, valeur in vars(ligne.contact).items() if valeur},
            ligne.remarques,
            ligne.reste,
        )
        for ligne in rendu.lignes
    ]
    return {"lignes": lignes, "autres": rendu.autres}


def _deballer(recu: dict[str, Any]) -> Tableau | Rejet:
    if "rejet" in recu:
        return Rejet(recu["rejet"])
    lignes = [
        Ligne(numero, _fiche(**fiche), Contact(**contact), tuple(remarques), reste)
        for numero, fiche, contact, remarques, reste in recu["lignes"]
    ]
    return Tableau(tuple(lignes), tuple(recu["autres"]))


def _fiche(nom: str = "", domaines: tuple[str, ...] = (), **textes: str) -> Fiche:
    return Fiche(nom, domaines=tuple(domaines), **textes)


def _finir_avec_sillage() -> None:
    """Cette entrée se ferme quand Sillage s'arrête, même brutalement."""
    os.read(0, 1)
    os._exit(1)


if __name__ == "__main__":
    threading.Thread(target=_finir_avec_sillage, daemon=True).start()
    sys.stdout.write(json.dumps(_emballer(lire(Path(sys.argv[1])))))
