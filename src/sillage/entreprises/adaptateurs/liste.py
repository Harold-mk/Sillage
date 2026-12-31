"""La liste des entreprises et celle des domaines, dans la base."""

import sqlite3
from collections import defaultdict
from datetime import date

from sillage.entreprises.adaptateurs.ecriture import en_une_fois
from sillage.entreprises.cas_usage.domaines import Changements
from sillage.entreprises.regles.liste import Domaine, Entreprise
from sillage.socle.journal import Fait, Journal

TOUTES = """
SELECT id, nom, taille, type, source,
       (SELECT coalesce(contact.nom, contact.mail) FROM contact
        WHERE entreprise_id = entreprise.id ORDER BY contact.id LIMIT 1),
       a_completer, importee_le, archivee_le
FROM entreprise
"""


class ListeSqlite:
    def __init__(self, base: sqlite3.Connection, journal: Journal) -> None:
        self._base = base
        self._journal = journal

    def toutes(self) -> list[Entreprise]:
        domaines: dict[int, list[Domaine]] = defaultdict(list)
        for entreprise, numero, nom in self._base.execute(
            "SELECT entreprise_id, domaine.id, domaine.nom FROM entreprise_domaine"
            " JOIN domaine ON domaine.id = domaine_id ORDER BY entreprise_domaine.rowid"
        ):
            domaines[entreprise].append(Domaine(numero, nom))
        return [
            Entreprise(
                numero,
                nom,
                taille or "",
                genre or "",
                source or "",
                tuple(domaines[numero]),
                contact or "",
                bool(a_completer),
                date.fromisoformat(importee) if importee else None,
                date.fromisoformat(archivee) if archivee else None,
            )
            for (
                numero,
                nom,
                taille,
                genre,
                source,
                contact,
                a_completer,
                importee,
                archivee,
            ) in self._base.execute(TOUTES)
        ]

    def domaines(self) -> list[Domaine]:
        lignes = self._base.execute(
            "SELECT id, nom, count(domaine_id) FROM domaine"
            " LEFT JOIN entreprise_domaine ON domaine_id = id GROUP BY id ORDER BY id"
        )
        return [Domaine(numero, nom, fiches) for numero, nom, fiches in lignes]

    def changer_les_domaines(self, changements: Changements) -> None:
        with en_une_fois(self._base, self._journal):
            for numero in changements.supprimes:
                self._base.execute("DELETE FROM domaine WHERE id = ?", (numero,))
            # Deux domaines peuvent échanger leurs noms : ils passent d'abord par un nom à part.
            for numero in changements.renommes:
                self._base.execute(
                    "UPDATE domaine SET nom = ? WHERE id = ?", (f"/{numero}", numero)
                )
            for numero, nom in changements.renommes.items():
                self._base.execute("UPDATE domaine SET nom = ? WHERE id = ?", (nom, numero))
            if changements.nouveau:
                self._base.execute("INSERT INTO domaine (nom) VALUES (?)", (changements.nouveau,))
        self._journal.noter(Fait.DOMAINES_MODIFIES)
