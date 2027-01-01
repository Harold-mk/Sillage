"""Les phrases de l'import, dans tous les cas que la spec ne chiffre pas."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

import pytest
import webview

from conftest import FauxWindows
from sillage.entreprises.cas_usage.fiche import PC_REFUSE, Connue, ContactLu, FicheLue
from sillage.entreprises.cas_usage.importation import MORCEAU, Ecartee, Plan, Rejet, Retenue
from sillage.entreprises.interface import apercu
from sillage.entreprises.interface.importation import Fichiers, PontDeLImport
from sillage.entreprises.regles.fiche import Contact, Fiche
from sillage.entreprises.regles.tableau import Ligne, Tableau
from sillage.socle import fenetre
from sillage.socle.windows import Windows

JOUR = date(2027, 1, 12)
SANS_NOM = "Il manque le nom."
DOUBLE = "Deux fiches portent ce nom. Complète la bonne à la main."
PREMIERES = {"ecartees": 1, "connues": 1, "nouvelles": 1}


def ecartee(*lignes: int, nom: str = "") -> Ecartee:
    return Ecartee(nom, lignes, DOUBLE if nom else SANS_NOM, "")


def retenue(numero: int = 0, *ajouts: str, a_completer: bool = False, **champs: Any) -> Retenue:  # noqa: ANN401
    fiche = FicheLue(numero, Fiche("Société Exemple", **champs), a_completer=a_completer)
    return Retenue((2,), fiche, ajouts, ())


COMPLETE, INCOMPLETE = retenue(), retenue(a_completer=True)
INCHANGEE, CHANGEE = retenue(7), retenue(7, "le site web")


def montrer(
    ecartees: Sequence[Ecartee] = (),
    connues: Sequence[Retenue] = (),
    nouvelles: Sequence[Retenue] = (),
    autres: tuple[str, ...] = (),
    fait: bool = False,
) -> dict[str, Any]:
    plan = Plan(tuple(ecartees), tuple(connues), tuple(nouvelles))
    combien = len(plan.retenues) + sum(len(vue.lignes) for vue in ecartees)
    tableau = Tableau((Ligne(2, Fiche(""), Contact()),) * combien, autres)
    rendre = apercu.page_faite if fait else apercu.page
    return rendre("a.csv", tableau, plan, PREMIERES)


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-40")
@pytest.mark.parametrize(
    ("connues", "nouvelles", "texte"),
    [
        ([], [COMPLETE], "1 nouvelle."),
        ([], [INCOMPLETE], "1 nouvelle, à compléter plus tard."),
        ([], [COMPLETE, INCOMPLETE], "2 nouvelles, dont 1 à compléter plus tard."),
        (
            [CHANGEE],
            [COMPLETE, COMPLETE],
            "2 nouvelles et 1 déjà connue. Ce que tu as noté n’est jamais écrasé.",
        ),
        (
            [CHANGEE, INCHANGEE],
            [INCOMPLETE],
            "1 nouvelle, à compléter plus tard, et 2 déjà connues."
            " Ce que tu as noté n’est jamais écrasé.",
        ),
        ([CHANGEE], [], "1 déjà connue. Ce que tu as noté n’est jamais écrasé."),
        (
            [retenue(7, "le site web", a_completer=True)],
            [COMPLETE, INCOMPLETE],
            "2 nouvelles, dont 1 à compléter plus tard, et 1 déjà connue."
            " Ce que tu as noté n’est jamais écrasé.",
        ),
    ],
)
def test_pret_a_importer(connues: list[Retenue], nouvelles: list[Retenue], texte: str) -> None:
    page = montrer(connues=connues, nouvelles=nouvelles)
    assert page["bloc"]["texte"] == texte
    assert [bouton["cle"] for bouton in page["bloc"]["boutons"]] == ["importer", "changer"]


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-53")
def test_chaque_ligne_laissee_de_cote_compte() -> None:
    page = montrer([ecartee(8, 9, nom="Société Exemple"), ecartee(12)], nouvelles=[COMPLETE])
    assert page["suite"] == "1 ligne sur 4."


@pytest.mark.exigence("ENT-07")
@pytest.mark.exemple("entreprises-42")
@pytest.mark.parametrize(
    ("ecartees", "connues", "texte"),
    [
        ([], [INCHANGEE], "Cette entreprise est dans ta liste."),
        (
            [ecartee(8)],
            [INCHANGEE] * 9,
            "Ces 9 entreprises sont dans ta liste. Il reste la ligne 8, sans nom.",
        ),
        (
            [ecartee(8), ecartee(12, nom="Société Exemple")],
            [INCHANGEE] * 2,
            "Ces 2 entreprises sont dans ta liste. Il reste les lignes 8 et 12, laissées de côté.",
        ),
        (
            [],
            [INCHANGEE, replace(INCHANGEE, fiche=replace(INCHANGEE.fiche, archivee_le=JOUR))],
            "Ces 2 entreprises sont dans Sillage.",
        ),
    ],
)
def test_rien_de_nouveau(ecartees: list[Ecartee], connues: list[Retenue], texte: str) -> None:
    page = montrer(ecartees, connues)
    assert (page["suite"], page["bloc"]["phrase"]) == ("Rien de nouveau.", "Tout est déjà là")
    assert page["bloc"]["texte"] == texte
    assert [bouton["cle"] for bouton in page["bloc"]["boutons"]] == ["voir", "changer"]


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-53")
def test_rien_a_importer() -> None:
    page = montrer([ecartee(2)])
    assert (page["suite"], page["bloc"]["phrase"]) == ("Rien à importer.", "Rien à importer")
    assert [bouton["cle"] for bouton in page["bloc"]["boutons"]] == ["changer"]


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-41")
@pytest.mark.parametrize(
    ("ecartees", "nouvelles", "phrase", "texte"),
    [
        ([], [COMPLETE], "1 entreprise importée", "Tout ton fichier est dans Sillage."),
        (
            [ecartee(8)],
            [COMPLETE, INCOMPLETE, INCOMPLETE],
            "3 entreprises importées",
            "Dont 2 à compléter : elles t’attendent en haut de ta liste. La ligne 8 n’a pas de "
            "nom. Corrige-la et importe de nouveau, rien ne sera en double.",
        ),
        (
            [ecartee(8), ecartee(9)],
            [INCOMPLETE],
            "1 entreprise importée",
            "À compléter : elle t’attend en haut de ta liste. Les lignes 8 et 9 n’ont pas de "
            "nom. Corrige-les et importe de nouveau, rien ne sera en double.",
        ),
        (
            [ecartee(8, nom="Société Exemple")],
            [COMPLETE],
            "1 entreprise importée",
            "La ligne 8 est laissée de côté. Corrige-la et importe de nouveau, rien ne sera en "
            "double.",
        ),
        (
            [ecartee(8, 9, nom="Société Exemple")],
            [COMPLETE],
            "1 entreprise importée",
            "Les lignes 8 et 9 sont laissées de côté. Corrige-les et importe de nouveau, rien ne "
            "sera en double.",
        ),
    ],
)
def test_c_est_fait(
    ecartees: list[Ecartee], nouvelles: list[Retenue], phrase: str, texte: str
) -> None:
    page = montrer(ecartees, nouvelles=nouvelles, fait=True)
    assert (page["bloc"]["phrase"], page["bloc"]["texte"]) == (phrase, texte)


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-40")
@pytest.mark.parametrize(
    ("vue", "quoi"),
    [
        (retenue(type="PME", domaines=("Énergie", "BTP")), "PME, énergie, BTP"),
        (retenue(domaines=("Énergie",)), "Énergie"),
        (retenue(0, "le site web", "les notes", site_web="x.example"), "Le site web et les notes"),
        (retenue(), "Nom seul"),
    ],
)
def test_ce_que_dit_une_nouvelle(vue: Retenue, quoi: str) -> None:
    [groupe] = montrer(nouvelles=[vue])["groupes"]
    assert groupe["lignes"][0]["quoi"] == quoi


@pytest.mark.exigence("ENT-06")
@pytest.mark.exemple("entreprises-45")
def test_mille_lignes_au_meme_nom_restent_lisibles() -> None:
    contacts = tuple(ContactLu(0, Contact(f"Contact {rang}")) for rang in range(100))
    une = retenue()
    vue = Retenue(
        tuple(range(2, 102)),
        replace(une.fiche, contacts=contacts),
        (),
        tuple(f"Remarque {rang}" for rang in range(1200)),
    )
    [groupe] = montrer(nouvelles=[vue])["groupes"]
    [ligne] = groupe["lignes"]
    assert ligne["ligne"] == "Lignes 2, 3, 4 et 97 autres"
    assert ligne["quoi"].startswith("Contacts : Contact 0, Contact 1, ")
    assert ligne["quoi"].endswith("Contact 19 et 80 autres")
    assert (len(ligne["plus"]), ligne["plus"][-1]) == (21, "1\u202f180 autres")
    juste = replace(vue, remarques=vue.remarques[:21])
    [groupe] = montrer(nouvelles=[juste])["groupes"]
    assert groupe["lignes"][0]["plus"][-1] == "Remarque 20", "jamais « 1 autres »"


@pytest.mark.exemple("entreprises-50")
def test_les_colonnes_laissees_de_cote() -> None:
    sous = montrer(nouvelles=[COMPLETE], autres=("ville", "a" * 50))["sous"]
    assert sous.endswith(f"enregistré. Colonnes laissées de côté : ville et {'a' * 40}….")


@pytest.mark.exigence("ENT-04")
@pytest.mark.exemple("entreprises-64")
@pytest.mark.parametrize(
    ("panne", "reponse"),
    [
        (OSError("disque plein"), {"etat": "refusee", "message": PC_REFUSE}),
        (None, {"etat": "enregistree", "note": "Modèle enregistré : modele-entreprises.csv"}),
    ],
)
def test_enregistrer_le_modele(panne: OSError | None, reponse: dict[str, str]) -> None:
    def ecrire(_: Path) -> None:
        if panne:
            raise panne

    windows = FauxWindows()
    interdit: Any = None  # ni base, ni lecture : le modèle n'en a pas besoin
    pont = PontDeLImport(interdit, Fichiers(interdit, ecrire), windows, lambda: JOUR)
    assert pont.enregistrer_modele() == {"etat": "annulee"}
    windows.a_enregistrer = Path("Documents")
    assert pont.enregistrer_modele() == reponse
    assert pont.choisir_fichier() == pont.recommencer(), "renoncer à choisir ne change rien"
    assert pont.importer()["page"]["etape"] == "choix", "rien à importer sans aperçu"


class Lecture:
    """Une lecture dont le test décide la fin."""

    octets = 10

    def __init__(self, rendu: Tableau | None = None) -> None:
        self.rendu: Tableau | Rejet | None = rendu
        self.abandons = 0

    def abandonner(self) -> None:
        self.abandons += 1


class Rangement:
    """À la place de la base : le premier import ajoute tout, le suivant ne trouve rien."""

    def __init__(self) -> None:
        self.plans = [Plan((), (), (COMPLETE,)), Plan((), (INCHANGEE,), ())]

    def __getattr__(self, geste: str) -> Any:  # noqa: ANN401
        raise AssertionError(f"ce test n'a pas à appeler « {geste} »")

    def parcourir(self, _: object) -> Any:  # noqa: ANN401
        return self.plans[0]

    def importer(self, _: object) -> Plan:
        return self.plans.pop(0)


class ListeVide(Rangement):
    """Une base sans aucune entreprise : l'aperçu se prépare vraiment."""

    def parcourir(self, lire: Callable[[], object]) -> Any:  # type: ignore[override]  # noqa: ANN401
        return lire()

    def connues(self, _: str) -> list[Connue]:
        return []

    def domaines(self) -> list[str]:
        return []


def pont_de(lecture: Lecture, rangement: Rangement | None = None) -> PontDeLImport:
    windows = FauxWindows()
    windows.a_ouvrir = Path("a.csv")
    interdit: Any = None
    rangement = rangement or Rangement()
    return PontDeLImport(rangement, Fichiers(lambda _: lecture, interdit), windows, lambda: JOUR)


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-41")
def test_importer_deux_fois_de_suite_garde_le_resultat() -> None:
    pont = pont_de(Lecture(Tableau((Ligne(2, COMPLETE.fiche.fiche, Contact()),))))
    pont.choisir_fichier()
    assert pont.suivre_lecture()["page"]["etape"] == "apercu"
    fait = pont.importer()
    assert fait["page"]["bloc"]["phrase"] == "1 entreprise importée"
    assert pont.importer() == fait, "un second clic, parti trop tôt, ne cache pas le résultat"


def etapes(pont: PontDeLImport) -> list[str]:
    """Ce que l'écran reçoit, demande après demande, jusqu'à ce que l'attente finisse."""
    vues = [pont.choisir_fichier()["page"]["etape"]]
    while vues[-1] == "lecture":
        vues.append(pont.suivre_lecture()["page"]["etape"])
    return vues


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-61")
def test_un_gros_apercu_se_prepare_par_morceaux() -> None:
    """Entre deux morceaux, « Arrêter la lecture » et tout le reste ont une réponse."""
    noms = [f"Société Exemple {numero}" for numero in range(2 * MORCEAU)]
    lignes = tuple(Ligne(rang, Fiche(nom), Contact()) for rang, nom in enumerate(noms, 2))
    lecture = Lecture(Tableau(lignes))
    pont = pont_de(lecture, ListeVide())
    assert etapes(pont) == ["lecture"] * 5 + ["apercu"]
    assert lecture.abandons == 1, "le temps ne compte plus une fois l'aperçu affiché"
    assert pont.suivre_lecture()["page"]["groupes"][0]["nombre"].startswith("4\u202f000")

    pont = pont_de(lecture, ListeVide())
    pont.choisir_fichier()
    pont.suivre_lecture()
    assert pont.recommencer()["page"]["etape"] == "choix"
    assert pont.suivre_lecture()["page"]["etape"] == "choix", "l'aperçu commencé est oublié"


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-61")
def test_le_temps_de_l_apercu_compte_aussi() -> None:
    lignes = tuple(Ligne(rang, Fiche(f"{rang}"), Contact()) for rang in range(2, 2 * MORCEAU))
    lecture = Lecture(Tableau(lignes))
    pont = pont_de(lecture, ListeVide())
    pont.choisir_fichier()
    assert pont.suivre_lecture()["page"]["etape"] == "lecture"
    lecture.rendu = Rejet.TROP_LONG
    page = pont.suivre_lecture()["page"]
    assert (page["etape"], page["refus"]) == (
        "choix",
        "Sillage a arrêté la lecture au bout de 20 secondes. "
        "Partage ton fichier en deux, puis réessaie.",
    )


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-55")
def test_renoncer_arrete_la_lecture() -> None:
    lecture = Lecture()
    pont = pont_de(lecture)
    assert pont.choisir_fichier()["page"]["etape"] == "lecture"
    assert pont.recommencer()["page"]["etape"] == "choix"
    assert lecture.abandons == 1


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-55")
def test_un_autre_fichier_arrete_la_lecture_d_avant() -> None:
    lectures = [Lecture(), Lecture()]
    suite = iter(lectures)
    windows = FauxWindows()
    windows.a_ouvrir = Path("a.csv")
    interdit: Any = None
    fichiers = Fichiers(lambda _: next(suite), interdit)
    pont = PontDeLImport(Rangement(), fichiers, windows, lambda: JOUR)
    pont.choisir_fichier()
    assert pont.choisir_fichier()["page"]["etape"] == "lecture"
    assert [lecture.abandons for lecture in lectures] == [1, 0]


class FenetreDeWindows:
    """Une fenêtre où l'utilisateur choisit toujours la même chose."""

    def __init__(self, choix: object) -> None:
        self.choix = choix
        self.demandes: list[tuple[object, str]] = []

    def create_file_dialog(
        self, genre: object, save_filename: str, file_types: Iterator[str]
    ) -> object:
        assert file_types
        self.demandes.append((genre, save_filename))
        return self.choix


@pytest.mark.exemple("entreprises-39")
@pytest.mark.parametrize("choix", [("C:/Exemple/a.csv",), "C:/Exemple/a.csv", None])
def test_choisir_un_fichier_dans_windows(choix: object, monkeypatch: pytest.MonkeyPatch) -> None:
    ouverte = FenetreDeWindows(choix)
    monkeypatch.setattr(webview, "windows", [ouverte])
    attendu = Path("C:/Exemple/a.csv") if choix else None
    assert Windows().choisir_fichier() == attendu
    assert Windows().choisir_ou_enregistrer("modele.csv") == attendu
    genres = webview.FileDialog
    assert ouverte.demandes == [(genres.OPEN, ""), (genres.SAVE, "modele.csv")]


@pytest.mark.exemple("entreprises-I8")
def test_un_depot_ne_sert_qu_une_fois(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(fenetre, "DEPOSES", [Path("a.csv"), Path("b.csv")])
    assert Windows().fichier_depose() == Path("a.csv")
    assert Windows().fichier_depose() is None
