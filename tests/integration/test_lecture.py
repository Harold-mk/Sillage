"""La lecture d'un fichier par un programme à part, avec de vrais fichiers."""

import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from conftest import Essai, lecteurs
from sillage.entreprises.adaptateurs import lecture
from sillage.entreprises.adaptateurs.lecture import LectureEnCours, lire
from sillage.entreprises.cas_usage.importation import Rejet
from sillage.entreprises.regles.tableau import Tableau
from sillage.socle.journal import Journal


@pytest.fixture
def journal(tmp_path: Path) -> Iterator[Journal]:
    ouvert = Journal(tmp_path / "journal.txt")
    yield ouvert
    ouvert.close()


def attendre(en_cours: LectureEnCours) -> Tableau | Rejet:
    fin = time.monotonic() + 30
    while en_cours.rendu is None:
        assert time.monotonic() < fin, "la lecture ne finit jamais"
        time.sleep(0.01)
    return en_cours.rendu


def sans_fin(dossier: Path) -> Path:
    fichier = dossier / "sans-fin.csv"
    fichier.write_bytes(b"Nom\n" + b"".join(b"%d\n" % numero for numero in range(1_200_000)))
    return fichier


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-48")
def test_le_programme_a_part_rend_la_meme_chose(tmp_path: Path, journal: Journal) -> None:
    fichier = tmp_path / "Mon fichier (1) été.csv"
    texte = (
        "Nom;Domaine;Contact;Ville;Taille\r\n"
        "Société Exemple;énergie, santé;Sacha Témoin;Lyon;grande\r\n"
        ";;;Lyon;\r\n"
    )
    fichier.write_bytes(texte.encode("cp1252"))
    rendu = attendre(LectureEnCours(fichier, journal))
    assert isinstance(rendu, Tableau)
    assert rendu == lire(fichier)
    assert (rendu.lignes[0].fiche.domaines, rendu.autres) == (("énergie", "santé"), ("ville",))
    assert [ligne.numero for ligne in rendu.lignes] == [2, 3]


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-40")
@pytest.mark.parametrize(
    ("texte", "numeros"),
    [
        ("Nom\r\nA\r\n\r\n;;\r\nB\r\n", [2, 5]),  # une ligne vide ne compte pas, mais se numérote
        ('Nom;Notes\r\nA;"une note\r\nsur deux"\r\nB;\r\n', [2, 3]),
        ("\r\nNom\r\nA", [3]),
        ('"Nom","Type"\r\n"A","PME"', [2]),
        ("Nom\r\nA, B et C", [2]),
    ],
    ids=["lignes vides", "case sur deux lignes", "titres plus bas", "guillemets", "virgule"],
)
def test_le_numero_est_celui_d_excel(tmp_path: Path, texte: str, numeros: list[int]) -> None:
    fichier = tmp_path / "a.csv"
    fichier.write_bytes(texte.encode())
    rendu = lire(fichier)
    assert isinstance(rendu, Tableau)
    assert [ligne.numero for ligne in rendu.lignes] == numeros
    assert rendu.autres == ()


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-60")
@pytest.mark.parametrize(
    ("contenu", "rejet"),
    [
        (b"\xd0\xcf\x11\xe0" + bytes(50), Rejet.CLASSEUR),
        ("Nom\r\nA".encode("utf-16"), Rejet.ILLISIBLE),
        (b"Nom\r\n\x81", Rejet.ILLISIBLE),
        (b'Nom;Notes\r\nA;"jamais ferm', Rejet.ILLISIBLE),
        (b"Ville\r\nLyon", Rejet.SANS_NOM),
        (b"\r\n;;\r\n", Rejet.VIDE),
    ],
    ids=["ancien classeur", "UTF-16", "octet inconnu", "guillemet", "sans nom", "rien"],
)
def test_un_fichier_entier_se_refuse(tmp_path: Path, contenu: bytes, rejet: Rejet) -> None:
    fichier = tmp_path / "a.csv"
    fichier.write_bytes(contenu)
    assert lire(fichier) == rejet
    assert lire(tmp_path) == Rejet.INACCESSIBLE, "un dossier ne se lit pas"


@pytest.mark.exigence("ENT-05")
@pytest.mark.exemple("entreprises-68")
@pytest.mark.parametrize(
    ("contenu", "rendu"),
    [
        (b"\xef\xbb\xbfsep=;\r\nNom;Type\r\nA;PME", ["A"]),
        (b"SEP=,\nNom,Type\nA,PME\nB,", ["A", "B"]),
        (b"Nom\r\nsep=;\r\n", ["sep="]),
        (b"sep=;", Rejet.VIDE),
        (b"sep=;\r\nType\r\nPME", Rejet.SANS_NOM),
    ],
)
def test_la_ligne_du_separateur(tmp_path: Path, contenu: bytes, rendu: list[str] | Rejet) -> None:
    """Seule la première ligne est écrite pour Excel. Plus bas, c'est un nom comme un autre."""
    fichier = tmp_path / "a.csv"
    fichier.write_bytes(contenu)
    lu = lire(fichier)
    assert ([ligne.fiche.nom for ligne in lu.lignes] if isinstance(lu, Tableau) else lu) == rendu


@pytest.mark.exemple("entreprises-57")
def test_dix_mo_tout_juste_passent(tmp_path: Path) -> None:
    fichier = tmp_path / "a.csv"
    fichier.write_bytes(b"Nom;Notes\r\nA;".ljust(lecture.OCTETS_AU_PLUS, b"a"))
    rendu = lire(fichier)
    assert isinstance(rendu, Tableau)
    assert rendu.lignes[0].remarques == ("Notes trop longues : laissées vides.",)


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-55")
def test_arreter_une_lecture_arrete_son_programme(
    tmp_path: Path, journal: Journal, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(lecture, "SECONDES", 300.0)  # chercher un programme peut être long
    fichier = sans_fin(tmp_path)
    en_cours = LectureEnCours(fichier, journal)
    assert lecteurs(fichier)
    en_cours.abandonner()
    assert not lecteurs(fichier)
    assert "erreur" not in (tmp_path / "journal.txt").read_text(encoding="utf-8")


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-61")
def test_sillage_repond_pendant_tout_l_import(
    essai: Essai, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Chaque demande attend la précédente : aucune ne prend l'essentiel du temps.

    Rien ne se compte en secondes : un PC chargé ralentit tout, sans que Sillage se fige.
    """
    monkeypatch.setattr(lecture, "SECONDES", 300.0)
    fichier = tmp_path / "a.csv"
    fichier.write_bytes(b"Nom\n" + b"".join(b"%d\n" % numero for numero in range(30_000)))
    essai.windows.a_ouvrir = fichier
    page = essai.demander("choisir_fichier")["page"]
    durees = []
    while page["etape"] == "lecture":
        time.sleep(0.02)
        debut = time.perf_counter()
        page = essai.demander("suivre_lecture")["page"]
        durees.append(time.perf_counter() - debut)
    assert page["etape"] == "apercu", page["refus"]
    assert max(durees) < sum(durees) / 4


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-61")
def test_le_temps_compte_jusqu_a_l_apercu(
    tmp_path: Path, journal: Journal, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(lecture, "SECONDES", 4.0)
    fichier = tmp_path / "a.csv"
    fichier.write_bytes(b"Nom\r\nA")
    finie, oubliee = (LectureEnCours(fichier, journal) for _ in range(2))
    assert isinstance(attendre(finie), Tableau)
    assert isinstance(attendre(oubliee), Tableau)
    finie.abandonner()
    fin = time.monotonic() + 10
    while oubliee.rendu != Rejet.TROP_LONG:
        assert time.monotonic() < fin, "le temps ne compte plus une fois le fichier lu"
        time.sleep(0.05)
    assert isinstance(finie.rendu, Tableau)


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-61")
def test_la_lecture_s_arrete_avec_sillage(tmp_path: Path) -> None:
    """Même tué, Sillage ne laisse aucun programme derrière lui."""
    fichier = sans_fin(tmp_path)
    code = (
        "import sys, time; from pathlib import Path;"
        "from sillage.entreprises.adaptateurs.lecture import LectureEnCours;"
        "from sillage.socle.journal import Journal;"
        "LectureEnCours(Path(sys.argv[1]), Journal(Path(sys.argv[2])));"
        "print('parti', flush=True); time.sleep(60)"
    )
    commande = [sys.executable, "-c", code, str(fichier), str(tmp_path / "journal.txt")]
    with subprocess.Popen(commande, stdout=subprocess.PIPE) as sillage:  # noqa: S603
        assert sillage.stdout is not None
        assert sillage.stdout.readline().strip() == b"parti"
        sillage.kill()
    fin = time.monotonic() + 8
    while lecteurs(fichier):
        assert time.monotonic() < fin, "la lecture continue sans Sillage"


@pytest.mark.exemple("entreprises-60")
def test_un_programme_qui_ne_repond_pas(
    tmp_path: Path, journal: Journal, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "executable", str(Path(sys.executable).with_name("pythonw.exe")))
    fichier = tmp_path / "a.csv"
    fichier.write_bytes(b"Nom\r\nA")
    assert isinstance(attendre(LectureEnCours(fichier, journal)), Tableau), (
        "le raccourci de Sillage"
    )
    monkeypatch.setattr(sys, "executable", "C:/Windows/System32/whoami.exe")
    assert attendre(LectureEnCours(fichier, journal)) == Rejet.ILLISIBLE
    assert "LectureError" in (tmp_path / "journal.txt").read_text(encoding="utf-8")


@pytest.mark.exigence("SEC-04")
@pytest.mark.exemple("entreprises-I4")
def test_la_lecture_est_isolee_et_sans_fenetre(
    tmp_path: Path, journal: Journal, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Un « csv.py » posé à côté du fichier ne s'exécute pas, et aucune fenêtre noire ne s'ouvre."""
    (tmp_path / "csv.py").write_text("raise SystemExit", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    reglages: list[int] = []

    class Surveille(subprocess.Popen[bytes]):
        def __init__(self, commande: list[str], creationflags: int = 0, **autres: Any) -> None:  # noqa: ANN401
            reglages.append(creationflags)
            super().__init__(commande, creationflags=creationflags, **autres)

    monkeypatch.setattr(subprocess, "Popen", Surveille)
    fichier = tmp_path / "a.csv"
    fichier.write_bytes(b"Nom\r\nA")
    assert isinstance(attendre(LectureEnCours(fichier, journal)), Tableau)
    assert reglages == [subprocess.CREATE_NO_WINDOW]
