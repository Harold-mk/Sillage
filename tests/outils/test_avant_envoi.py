"""Chaque commit est relu avant d'être public, même si son contenu a été effacé depuis."""

import subprocess
from pathlib import Path

import pytest

import avant_envoi

MAIL_REEL = "prenom.nom" + "@" + "gmail.com"
NEUTRE = "123+compte@users.noreply.github.com"


@pytest.fixture
def depot(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    enregistrer(tmp_path, "README.md", "Bonjour")
    return tmp_path


def git(depot: Path, *arguments: str, mail: str = NEUTRE) -> str:
    reglages = ["-c", f"user.email={mail}", "-c", "user.name=Essai", "-c", "commit.gpgsign=false"]
    commande = ["git", *reglages, *arguments]
    return subprocess.run(  # noqa: S603
        commande, cwd=depot, capture_output=True, check=True, encoding="utf-8"
    ).stdout.strip()


def enregistrer(depot: Path, nom: str, texte: str, mail: str = NEUTRE, message: str = "x") -> str:
    fichier = depot / nom
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(texte, encoding="utf-8")
    git(depot, "add", "-A")
    git(depot, "commit", "-q", "-m", message, mail=mail)
    return git(depot, "rev-parse", "HEAD")


def test_un_commit_propre_passe(depot: Path) -> None:
    assert avant_envoi.fautes_du_commit(git(depot, "rev-parse", "HEAD"), depot) == []


def test_une_adresse_effacee_ensuite_est_encore_vue(depot: Path) -> None:
    fautif = enregistrer(depot, "exemple.py", f"CONTACT = '{MAIL_REEL}'")
    corrige = enregistrer(depot, "exemple.py", "CONTACT = ''")
    commits = avant_envoi.commits_envoyes([f"refs/heads/main {corrige} refs/heads/main 0"], depot)
    assert fautif in commits
    assert avant_envoi.fautes_du_commit(fautif, depot)


def test_la_vraie_adresse_de_l_auteur_est_refusee(depot: Path) -> None:
    fautif = enregistrer(depot, "exemple.py", "x = 1", mail=MAIL_REEL)
    assert "auteur" in avant_envoi.fautes_du_commit(fautif, depot)[0]


def test_un_message_de_commit_est_relu(depot: Path) -> None:
    fautif = enregistrer(depot, "exemple.py", "x = 1", message=f"Pour {MAIL_REEL}")
    assert "message" in avant_envoi.fautes_du_commit(fautif, depot)[0]


@pytest.mark.parametrize(
    "ligne",
    [
        "Co-Authored-By: Claude <noreply@example.com>",
        "co-authored-by: Quelqu'un <quelqu.un@example.com>",
        "Claude-Session: https://claude.ai/code/session_x",
        "Generated with [Claude Code](https://claude.com/claude-code)",
    ],
)
def test_un_seul_auteur_par_commit(depot: Path, ligne: str) -> None:
    fautif = enregistrer(depot, "exemple.py", "x = 1", message=f"Relances\n\n{ligne}")
    assert "auteur" in avant_envoi.fautes_du_commit(fautif, depot)[0]


def test_l_adresse_d_un_assistant_est_refusee(depot: Path) -> None:
    fautif = enregistrer(depot, "exemple.py", "x = 1", mail="noreply" + "@" + "anthropic.com")
    assert "auteur" in avant_envoi.fautes_du_commit(fautif, depot)[0]


def test_un_dossier_prive_est_refuse_avec_ses_accents(depot: Path) -> None:
    fautif = enregistrer(depot, "docs/procédé.md", "Le besoin")
    assert "procédé" in avant_envoi.fautes_du_commit(fautif, depot)[0]


def test_un_reglage_de_pycharm_envoye_de_force_est_relu(depot: Path) -> None:
    fautif = enregistrer(depot, ".idea/workspace.xml", MAIL_REEL)
    assert "workspace.xml" in avant_envoi.fautes_du_commit(fautif, depot)[0]


def test_effacer_une_branche_n_envoie_rien(depot: Path) -> None:
    assert avant_envoi.commits_envoyes([f"(delete) {'0' * 40} refs/heads/x abc"], depot) == []
