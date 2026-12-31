"""L'aperçu d'un import : chaque ligne du fichier, et ce qu'elle devient."""

from collections.abc import Callable, Sequence
from functools import partial

from sillage.commun.pages import decouper
from sillage.commun.phrases import abreger, compter, enumerer, majuscule, minuscule, nombre
from sillage.entreprises.cas_usage.importation import Ecartee, Plan, Retenue
from sillage.entreprises.interface.liste import pages
from sillage.entreprises.interface.reponses import Reponse
from sillage.entreprises.regles.tableau import Tableau

AU_PLUS, LIGNES_AU_PLUS = 20, 3  # au-delà, « et 12 autres »
COLONNE = 40  # caractères au plus
IMPORTER = {"cle": "importer", "texte": "Importer"}
VOIR = {"cle": "voir", "texte": "Voir mes entreprises"}
CHANGER = {"cle": "changer", "texte": "Changer de fichier"}
ENCORE = {"cle": "changer", "texte": "Importer encore"}


def page(nom: str, tableau: Tableau, plan: Plan, tournees: dict[str, int]) -> Reponse:
    """ENT-06 : ce que l'import ferait. Rien n'est encore enregistré."""
    total = len(tableau.lignes)
    sous = f"{nom}, {compter(total, 'ligne')}. Rien n’est encore enregistré."
    return {
        "etape": "apercu",
        "sous": sous + _colonnes_de_cote(tableau.autres),
        **_annonce(plan, _bonnes(tableau, plan), total),
        "groupes": _groupes(plan, tournees, "prete"),
    }


def page_faite(nom: str, tableau: Tableau, plan: Plan, tournees: dict[str, int]) -> Reponse:
    """Ce qui vient d'être importé reste à l'écran."""
    combien = len(plan.retenues)
    bonnes = _bonnes(tableau, plan)
    lignes = compter(len(tableau.lignes), "ligne")
    return {
        "etape": "fait",
        "suite": "C’est fait.",
        "sous": f"{nom}, {lignes}. {compter(bonnes, 'enregistrée')}.",
        "bloc": {
            "haut": "C’est enregistré",
            "phrase": f"{compter(combien, 'entreprise')} importée{_s(combien)}",
            "texte": _ce_qui_reste_a_faire(plan),
            "boutons": [VOIR, ENCORE],
        },
        "groupes": _groupes(plan, tournees, "faite"),
    }


def _annonce(plan: Plan, bonnes: int, total: int) -> Reponse:
    """Le titre, et le bloc qui propose d'importer, s'il y a de quoi."""
    combien = len(plan.retenues)
    if not combien:
        texte = "Aucune ligne de ce fichier ne peut rejoindre ta liste."
        bloc = {"haut": "Rien à enregistrer", "phrase": "Rien à importer", "texte": texte}
        return {"suite": "Rien à importer.", "bloc": bloc | {"boutons": [CHANGER]}}
    if not plan.nouvelles and not any(retenue.ajouts for retenue in plan.connues):
        ou = "Sillage" if any(vue.fiche.archivee_le for vue in plan.connues) else "ta liste"
        qui = f"Ces {nombre(combien)} entreprises sont" if combien > 1 else "Cette entreprise est"
        bloc = {
            "haut": "Rien à enregistrer",
            "phrase": "Tout est déjà là",
            "texte": f"{qui} dans {ou}.{_ce_qui_reste(plan.ecartees)}",
        }
        return {"suite": "Rien de nouveau.", "bloc": bloc | {"boutons": [VOIR, CHANGER]}}
    bloc = {
        "haut": "Prêt à importer",
        "phrase": compter(combien, "entreprise"),
        "texte": _ce_qui_s_ajoute(plan),
    }
    return {
        "suite": f"{compter(bonnes, 'ligne')} sur {nombre(total)}.",
        "bloc": bloc | {"boutons": [IMPORTER, CHANGER]},
    }


def _ce_qui_s_ajoute(plan: Plan) -> str:
    """« 6 nouvelles, dont 2 à compléter plus tard, et 3 déjà connues. »"""
    nouvelles, connues = len(plan.nouvelles), len(plan.connues)
    reste = _a_completer(plan)
    dont = f"dont {nombre(reste)} " if reste < nouvelles else ""
    parties = []
    if nouvelles:
        suite = f", {dont}à compléter plus tard" if reste else ""
        lien = "," if reste and connues else ""
        parties.append(f"{compter(nouvelles, 'nouvelle')}{suite}{lien}")
    if connues:
        parties.append(f"{nombre(connues)} déjà connue{_s(connues)}")
    garde = " Ce que tu as noté n’est jamais écrasé." if connues else ""
    return f"{' et '.join(parties)}.{garde}"


def _ce_qui_reste_a_faire(plan: Plan) -> str:
    phrases = []
    reste = _a_completer(plan)
    if reste:
        dont = f"Dont {nombre(reste)} à compléter" if reste < len(plan.retenues) else "À compléter"
        attendent = "elles t’attendent" if reste > 1 else "elle t’attend"
        phrases.append(f"{dont} : {attendent} en haut de ta liste.")
    if plan.ecartees:
        lignes, pluriel = _lignes_de_cote(plan.ecartees)
        faute = "n’ont pas de nom" if pluriel else "n’a pas de nom"
        if not _sans_nom(plan.ecartees):
            faute = "sont laissées de côté" if pluriel else "est laissée de côté"
        corrige = "Corrige-les" if pluriel else "Corrige-la"
        phrases.append(f"{majuscule(lignes)} {faute}.")
        phrases.append(f"{corrige} et importe de nouveau, rien ne sera en double.")
    return " ".join(phrases) or "Tout ton fichier est dans Sillage."


def _ce_qui_reste(ecartees: Sequence[Ecartee]) -> str:
    if not ecartees:
        return ""
    lignes, pluriel = _lignes_de_cote(ecartees)
    faute = "sans nom" if _sans_nom(ecartees) else f"laissée{'s' if pluriel else ''} de côté"
    return f" Il reste {lignes}, {faute}."


def _groupes(plan: Plan, tournees: dict[str, int], etat: str) -> list[Reponse]:
    """Un groupe vide ne s'affiche pas."""
    ecartees, connues, nouvelles = map(_s, map(len, (plan.ecartees, plan.connues, plan.nouvelles)))
    return [
        *_groupe("ecartees", f"Laissée{ecartees} de côté", plan.ecartees, _ecartee, tournees),
        *_groupe(
            "connues", f"Déjà connue{connues}", plan.connues, partial(_connue, etat), tournees
        ),
        *_groupe(
            "nouvelles", f"Nouvelle{nouvelles}", plan.nouvelles, partial(_nouvelle, etat), tournees
        ),
    ]


def _groupe[T](
    cle: str,
    titre: str,
    vues: Sequence[T],
    rendre: Callable[[T], Reponse],
    tournees: dict[str, int],
) -> list[Reponse]:
    """Dix lignes, puis les pages, comme dans la liste."""
    if not vues:
        return []
    decoupe = decouper(len(vues), tournees[cle])
    return [
        {
            "cle": cle,
            "titre": titre,
            "nombre": nombre(len(vues)),
            "lignes": [rendre(vue) for vue in vues[decoupe.debut : decoupe.fin]],
            "pages": pages(decoupe, len(vues)),
        }
    ]


def _ecartee(vue: Ecartee) -> Reponse:
    reste = [f"Le reste de la ligne : {vue.reste}."] if vue.reste else []
    return _ligne(vue.nom or "Sans nom", vue.raison, reste, vue.lignes, "ecartee")


def _connue(etat: str, vue: Retenue) -> Reponse:
    quoi = f"Ajoute {enumerer(_quelques(vue.ajouts))}" if vue.ajouts else "Rien de nouveau"
    rendue = _ligne(vue.fiche.fiche.nom, quoi, vue.remarques, vue.lignes, etat)
    return rendue | {"rien": not vue.ajouts}


def _nouvelle(etat: str, vue: Retenue) -> Reponse:
    fiche = vue.fiche.fiche
    contacts = [lu.contact.titre for lu in vue.fiche.contacts]
    essentiel = [nom for nom in (fiche.type, *map(minuscule, fiche.domaines)) if nom]
    phrases = [
        majuscule(", ".join(essentiel)),
        f"Contact{_s(len(contacts))} : {enumerer(_quelques(contacts))}" if contacts else "",
    ]
    quoi = ". ".join(filter(None, phrases)) or majuscule(enumerer(vue.ajouts)) or "Nom seul"
    return _ligne(fiche.nom, quoi, vue.remarques, vue.lignes, etat)


def _ligne(nom: str, quoi: str, plus: Sequence[str], lignes: Sequence[int], etat: str) -> Reponse:
    return {
        "nom": nom,
        "quoi": quoi,
        "plus": _quelques(plus),
        "ligne": _numeros(lignes),
        "etat": etat,
        "rien": False,
    }


def _bonnes(tableau: Tableau, plan: Plan) -> int:
    return len(tableau.lignes) - sum(len(ecartee.lignes) for ecartee in plan.ecartees)


def _a_completer(plan: Plan) -> int:
    return sum(retenue.fiche.a_completer for retenue in plan.nouvelles)


def _sans_nom(ecartees: Sequence[Ecartee]) -> bool:
    return not any(ecartee.nom for ecartee in ecartees)


def _lignes_de_cote(ecartees: Sequence[Ecartee]) -> tuple[str, bool]:
    """« la ligne 8 », ou « les lignes 8 et 12 »."""
    numeros = [numero for ecartee in ecartees for numero in ecartee.lignes]
    pluriel = len(numeros) > 1
    return f"{'les' if pluriel else 'la'} {minuscule(_numeros(numeros))}", pluriel


def _numeros(lignes: Sequence[int]) -> str:
    """« Ligne 8 », « Lignes 6 et 9 », « Lignes 2, 3, 4 et 12 autres »."""
    cites = enumerer(_quelques([str(numero) for numero in lignes], LIGNES_AU_PLUS))
    return f"Ligne{_s(len(lignes))} {cites}"


def _colonnes_de_cote(autres: Sequence[str]) -> str:
    if not autres:
        return ""
    noms = enumerer(_quelques([abreger(nom, COLONNE) for nom in autres]))
    s = _s(len(autres))
    return f" Colonne{s} laissée{s} de côté : {noms}."


def _quelques(elements: Sequence[str], au_plus: int = AU_PLUS) -> list[str]:
    """Un fichier peut réunir mille lignes sous un même nom : le début suffit."""
    if len(elements) <= au_plus + 1:
        return list(elements)
    return [*elements[:au_plus], f"{nombre(len(elements) - au_plus)} autres"]


def _s(combien: int) -> str:
    return "s" if combien > 1 else ""
