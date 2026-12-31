"""La page d'une fiche : ses informations, ses contacts, ses notes."""

from dataclasses import dataclass, fields, replace
from typing import Any

from sillage.commun.phrases import compter, enumerer, majuscule, minuscule
from sillage.entreprises.cas_usage import fiche as gestes
from sillage.entreprises.cas_usage.fiche import ContactLu, Enregistree, FicheLue, Fiches, Refusee
from sillage.entreprises.interface.reponses import Reponse, enregistree, refus
from sillage.entreprises.regles.fiche import Contact, Fiche, adresse_de_site
from sillage.socle.horloge import Horloge
from sillage.socle.pont import Action
from sillage.socle.windows import Windows

CONTACT: dict[str, type] = {champ.name: str for champ in fields(Contact)}
STAGIAIRES = {"oui": "Déjà accueillis", "non": "Pas encore"}


@dataclass(frozen=True)
class PontDeLaFiche:
    """Ce que la page d'une fiche peut demander."""

    fiches: Fiches
    windows: Windows
    aujourd_hui: Horloge

    def ouvrir_fiche(self, numero: int) -> Reponse:
        return {"page": page(self.fiches.lire(numero))}

    def ouvrir_fiche_connue(self, nom: str) -> Reponse:
        """Depuis l'alerte « Déjà dans ta liste »."""
        connue = gestes.deja_connue(self.fiches, nom)
        if connue is None:
            raise LookupError("aucune fiche ne porte ce nom")
        return self.ouvrir_fiche(connue.numero)

    def _repondre(self, rendu: Enregistree | Refusee, note: str = "") -> Reponse:
        if isinstance(rendu, Refusee):
            return refus(rendu)
        return enregistree(page(self.fiches.lire(rendu.numero)), note)

    def archiver(self, numero: int) -> Reponse:
        le_jour = self.aujourd_hui()
        rendu = gestes.changer(self.fiches, numero, lambda lue: replace(lue, archivee_le=le_jour))
        return self._repondre(rendu, "Archivée.")

    def remettre(self, numero: int) -> Reponse:
        rendu = gestes.changer(self.fiches, numero, lambda lue: replace(lue, archivee_le=None))
        return self._repondre(
            rendu, f"{self.fiches.lire(numero).fiche.nom} est de retour dans ta liste."
        )

    def supprimer(self, numero: int) -> Reponse:
        nom = self.fiches.lire(numero).fiche.nom
        rendu = gestes.ecrire(lambda: self.fiches.supprimer(numero))
        return refus(rendu) if isinstance(rendu, Refusee) else enregistree(page_supprimee(nom))

    def noter(self, numero: int, notes: str) -> Reponse:
        rendu = gestes.noter(self.fiches, numero, notes)
        return refus(rendu) if isinstance(rendu, Refusee) else {"etat": "enregistree"}

    def ajouter_contact(self, entreprise: int, **champs: str) -> Reponse:
        def ranger(contact: Contact) -> int:
            return self.fiches.ajouter_contact(entreprise, contact)

        return self._repondre(gestes.enregistrer_contact(Contact(**champs), ranger))

    def modifier_contact(self, numero: int, **champs: str) -> Reponse:
        def ranger(contact: Contact) -> int:
            return self.fiches.modifier_contact(numero, contact)

        return self._repondre(gestes.enregistrer_contact(Contact(**champs), ranger))

    def supprimer_contact(self, numero: int) -> Reponse:
        rendu = gestes.ecrire(lambda: Enregistree(self.fiches.supprimer_contact(numero)))
        return self._repondre(rendu, "Contact supprimé.")

    def copier_adresse(self, numero: int, contact: int) -> Reponse:
        adresses = {lu.numero: lu.contact.mail for lu in self.fiches.lire(numero).contacts}
        self.windows.copier(adresses[contact])
        return {}

    def ouvrir_site(self, numero: int, champ: str) -> Reponse:
        """L'écran dit quel champ, jamais quelle adresse : seul un site enregistré s'ouvre."""
        fiche = self.fiches.lire(numero).fiche
        sites = {"site_web": fiche.site_web, "page_carrieres": fiche.page_carrieres}
        adresse = adresse_de_site(sites[champ])
        if adresse:
            self.windows.ouvrir_site(adresse)
        return {"ouverte": adresse is not None}

    def actions(self) -> dict[str, Action]:
        numero: dict[str, type] = {"numero": int}
        return {
            "ouvrir_fiche": Action(self.ouvrir_fiche, numero),
            "ouvrir_fiche_connue": Action(self.ouvrir_fiche_connue, {"nom": str}),
            "archiver": Action(self.archiver, numero),
            "remettre": Action(self.remettre, numero),
            "supprimer": Action(self.supprimer, numero),
            "noter": Action(self.noter, {**numero, "notes": str}),
            "ajouter_contact": Action(self.ajouter_contact, {"entreprise": int, **CONTACT}),
            "modifier_contact": Action(self.modifier_contact, {**numero, **CONTACT}),
            "supprimer_contact": Action(self.supprimer_contact, numero),
            "copier_adresse": Action(self.copier_adresse, {**numero, "contact": int}),
            "ouvrir_site": Action(self.ouvrir_site, {**numero, "champ": str}),
        }


def page(lue: FicheLue) -> Reponse:
    contacts = compter(len(lue.contacts), "contact")
    avec = f" et {contacts}" if lue.contacts else ""
    return {
        "genre": "fiche",
        "numero": lue.numero,
        "titre": f"{lue.fiche.nom}.",
        "suite": "Archivée." if lue.archivee_le else "À compléter." if lue.a_completer else "",
        "sous": en_bref(lue.fiche),
        "archivee": lue.archivee_le is not None,
        "sait": [texte for texte in (lue.fiche.activite, lue.fiche.actualite) if texte],
        "infos": infos(lue.fiche),
        "contacts": [_contact(contact) for contact in lue.contacts],
        "notes": lue.fiche.notes,
        "suppression": f"Supprimer définitivement la fiche{avec} ?",
    }


def page_supprimee(nom: str) -> Reponse:
    return {
        "genre": "supprimee",
        "titre": f"{nom}.",
        "suite": "Supprimée.",
        "sous": "Sa fiche et ses contacts n’existent plus dans Sillage.",
    }


def en_bref(fiche: Fiche) -> str:
    """« PME, énergie et industrie »."""
    domaines = enumerer([minuscule(domaine) for domaine in fiche.domaines])
    connus = [texte for texte in (majuscule(fiche.type), domaines) if texte]
    return ", ".join(connus) or "Fiche à remplir quand tu voudras."


def infos(fiche: Fiche) -> list[Reponse]:
    """Un champ vide ne s'affiche pas."""
    siren = " ".join(fiche.siren[debut : debut + 3] for debut in (0, 3, 6))
    lignes: list[tuple[str, str, str]] = [
        ("Taille", taille_affichee(fiche.taille), ""),
        ("Type", majuscule(fiche.type), ""),
        ("Domaine", ", ".join(fiche.domaines), ""),
        ("Technologies", fiche.technologies, ""),
        ("Site web", fiche.site_web, "site_web"),
        ("Page carrières", fiche.page_carrieres, "page_carrieres"),
        ("Trouvée grâce à", majuscule(fiche.source), ""),
        ("Stagiaires de l’école", STAGIAIRES.get(fiche.stagiaires, ""), ""),
        ("Ce qui t’intéresse", fiche.interet, ""),
        ("Groupe", fiche.groupe, ""),
        ("SIREN", siren.strip(), ""),
    ]
    return [
        {"titre": titre, "texte": texte, "site": site if adresse_de_site(texte) else ""}
        for titre, texte, site in lignes
        if texte
    ]


def taille_affichee(taille: str) -> str:
    """« Moins de 10 salariés », « 5 000 salariés et plus »."""
    if not taille:
        return ""
    if taille.endswith(" et plus"):
        return f"{taille.removesuffix(' et plus')} salariés et plus"
    return f"{majuscule(taille)} salariés"


def _contact(lu: ContactLu) -> dict[str, Any]:
    return {"numero": lu.numero, "titre": lu.contact.titre, **vars(lu.contact)}
