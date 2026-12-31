"""Les fiches, leurs domaines et leurs contacts, rangés dans la base."""

import sqlite3
from collections.abc import Callable, Iterable
from dataclasses import replace
from datetime import date

from sillage.commun.noms import nom_de_recherche
from sillage.entreprises.adaptateurs.ecriture import en_une_fois, lecture_d_ensemble
from sillage.entreprises.cas_usage.fiche import Connue, ContactLu, FicheLue
from sillage.entreprises.cas_usage.importation import Plan
from sillage.entreprises.regles.fiche import Contact, Fiche
from sillage.socle.journal import Fait, Journal

LIRE = """
SELECT nom, taille, type, activite, actualite, technologies, site_web, page_carrieres, source,
       interet, groupe, siren, notes, stagiaires_ecole, a_completer, importee_le, archivee_le
FROM entreprise WHERE id = ?
"""
REMPLIR = """
UPDATE entreprise
SET nom = ?, taille = ?, type = ?, activite = ?, actualite = ?, technologies = ?, site_web = ?,
    page_carrieres = ?, source = ?, interet = ?, groupe = ?, siren = ?, notes = ?,
    stagiaires_ecole = ?, a_completer = ?, importee_le = ?, archivee_le = ?, nom_recherche = ?
WHERE id = ?
"""
DOMAINES = """
SELECT domaine.nom FROM entreprise_domaine JOIN domaine ON domaine.id = domaine_id
WHERE entreprise_id = ? ORDER BY entreprise_domaine.rowid
"""
STAGIAIRES = {None: "", 1: "oui", 0: "non"}


class FichesSqlite:
    def __init__(self, base: sqlite3.Connection, journal: Journal) -> None:
        self._base = base
        self._journal = journal

    def lire(self, numero: int) -> FicheLue:
        ligne = self._base.execute(LIRE, (numero,)).fetchone()
        if ligne is None:
            raise LookupError("cette fiche n'existe pas")
        *textes, stagiaires, a_completer, importee, archivee = ligne
        nom, taille, genre, activite, actualite, technologies, site, page, *fin = [
            texte or "" for texte in textes
        ]
        source, interet, groupe, siren, notes = fin
        return FicheLue(
            numero,
            Fiche(
                nom=nom,
                taille=taille,
                type=genre,
                domaines=tuple(nom for (nom,) in self._base.execute(DOMAINES, (numero,))),
                activite=activite,
                actualite=actualite,
                technologies=technologies,
                site_web=site,
                page_carrieres=page,
                source=source,
                stagiaires=STAGIAIRES[stagiaires],
                interet=interet,
                groupe=groupe,
                siren=siren,
                notes=notes,
            ),
            self._contacts(numero),
            a_completer=bool(a_completer),
            importee_le=date.fromisoformat(importee) if importee else None,
            archivee_le=date.fromisoformat(archivee) if archivee else None,
        )

    def connues(self, recherche: str) -> list[Connue]:
        lignes = self._base.execute(
            "SELECT id, nom, archivee_le IS NOT NULL FROM entreprise"
            " WHERE nom_recherche = ? ORDER BY id",
            (recherche,),
        )
        return [Connue(numero, nom, bool(archivee)) for numero, nom, archivee in lignes]

    def domaines(self) -> list[str]:
        return [nom for (nom,) in self._base.execute("SELECT nom FROM domaine ORDER BY id")]

    def ajouter(self, nouvelle: Fiche, contact: Contact | None) -> int:
        with en_une_fois(self._base, self._journal):
            contacts = (ContactLu(0, contact),) if contact else ()
            numero = self._ranger(FicheLue(0, nouvelle, contacts))
        self._journal.noter(Fait.ENTREPRISE_CREEE, numero=numero)
        return numero

    def modifier(self, lue: FicheLue, contact: Contact | None) -> None:
        with en_une_fois(self._base, self._journal):
            self._remplir(lue)
            if contact:
                self._inserer_contact(lue.numero, contact)
        self._journal.noter(Fait.ENTREPRISE_MODIFIEE, numero=lue.numero)

    def parcourir(self, prevoir: Callable[[], Plan]) -> Plan:
        with lecture_d_ensemble(self._base):
            return prevoir()

    def importer(self, prevoir: Callable[[], Plan]) -> Plan:
        with en_une_fois(self._base, self._journal):
            plan = prevoir()
            for retenue in plan.retenues:
                if retenue.ajouts or not retenue.fiche.numero:
                    self._ranger(retenue.fiche)
        self._journal.noter(Fait.FICHIER_IMPORTE)
        return plan

    def noter(self, numero: int, notes: str) -> None:
        """Sans ligne au journal : une note s'enregistre à chaque touche."""
        with en_une_fois(self._base, self._journal):
            self._base.execute(
                "UPDATE entreprise SET notes = ? WHERE id = ?", (notes or None, numero)
            )

    def supprimer(self, numero: int) -> None:
        """Ses contacts et ses liens avec les domaines partent avec elle."""
        with en_une_fois(self._base, self._journal):
            self._base.execute("DELETE FROM entreprise WHERE id = ?", (numero,))
        self._journal.noter(Fait.ENTREPRISE_SUPPRIMEE, numero=numero)

    def ajouter_contact(self, entreprise: int, contact: Contact) -> int:
        with en_une_fois(self._base, self._journal):
            numero = self._inserer_contact(entreprise, contact)
        self._journal.noter(Fait.CONTACT_ENREGISTRE, numero=numero)
        return entreprise

    def modifier_contact(self, numero: int, contact: Contact) -> int:
        with en_une_fois(self._base, self._journal):
            entreprise = self._changer_contact(numero, contact)
        self._journal.noter(Fait.CONTACT_ENREGISTRE, numero=numero)
        return entreprise

    def supprimer_contact(self, numero: int) -> int:
        with en_une_fois(self._base, self._journal):
            [(entreprise,)] = self._base.execute(
                "DELETE FROM contact WHERE id = ? RETURNING entreprise_id", (numero,)
            ).fetchall()
        self._journal.noter(Fait.CONTACT_SUPPRIME, numero=numero)
        return int(entreprise)

    def _ranger(self, lue: FicheLue) -> int:
        """La fiche entière et ses contacts. Un numéro 0 veut dire qu'ils sont nouveaux."""
        numero: int = (
            lue.numero
            or self._base.execute(
                "INSERT INTO entreprise (nom, nom_recherche) VALUES (?, '') RETURNING id",
                (lue.fiche.nom,),
            ).fetchone()[0]
        )
        self._remplir(replace(lue, numero=numero))
        for lu in lue.contacts:
            if lu.numero:
                self._changer_contact(lu.numero, lu.contact)
            else:
                self._inserer_contact(numero, lu.contact)
        return numero

    def _remplir(self, lue: FicheLue) -> None:
        self._base.execute(
            REMPLIR, (*_de_la_fiche(lue), nom_de_recherche(lue.fiche.nom), lue.numero)
        )
        self._rattacher(lue.numero, lue.fiche.domaines)

    def _rattacher(self, numero: int, domaines: Iterable[str]) -> None:
        """Un domaine nouveau naît avec la première fiche qui le porte."""
        self._base.execute("DELETE FROM entreprise_domaine WHERE entreprise_id = ?", (numero,))
        for nom in domaines:
            self._base.execute("INSERT OR IGNORE INTO domaine (nom) VALUES (?)", (nom,))
            self._base.execute(
                "INSERT INTO entreprise_domaine SELECT ?, id FROM domaine WHERE nom = ?",
                (numero, nom),
            )

    def _inserer_contact(self, entreprise: int, contact: Contact) -> int | None:
        return self._base.execute(
            "INSERT INTO contact (nom, fonction, mail, telephone, entreprise_id)"
            " VALUES (?, ?, ?, ?, ?)",
            (*_du_contact(contact), entreprise),
        ).lastrowid

    def _changer_contact(self, numero: int, contact: Contact) -> int:
        [(entreprise,)] = self._base.execute(
            "UPDATE contact SET nom = ?, fonction = ?, mail = ?, telephone = ? WHERE id = ?"
            " RETURNING entreprise_id",
            (*_du_contact(contact), numero),
        ).fetchall()
        return int(entreprise)

    def _contacts(self, entreprise: int) -> tuple[ContactLu, ...]:
        lignes = self._base.execute(
            "SELECT id, nom, fonction, mail, telephone FROM contact"
            " WHERE entreprise_id = ? ORDER BY id",
            (entreprise,),
        )
        return tuple(
            ContactLu(numero, Contact(*(texte or "" for texte in textes)))
            for numero, *textes in lignes
        )


def _de_la_fiche(lue: FicheLue) -> tuple[str | int | None, ...]:
    """Dans l'ordre de REMPLIR. Un champ vide est absent de la base."""
    fiche = lue.fiche
    textes = (
        fiche.nom,
        fiche.taille,
        fiche.type,
        fiche.activite,
        fiche.actualite,
        fiche.technologies,
        fiche.site_web,
        fiche.page_carrieres,
        fiche.source,
        fiche.interet,
        fiche.groupe,
        fiche.siren,
        fiche.notes,
    )
    stagiaires = {"oui": 1, "non": 0}.get(fiche.stagiaires)
    dates = [jour.isoformat() if jour else None for jour in (lue.importee_le, lue.archivee_le)]
    return (*(texte or None for texte in textes), stagiaires, int(lue.a_completer), *dates)


def _du_contact(contact: Contact) -> tuple[str | None, ...]:
    textes = (contact.nom, contact.fonction, contact.mail, contact.telephone)
    return tuple(texte or None for texte in textes)
