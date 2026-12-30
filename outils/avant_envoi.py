"""Relit les commits qui partent vers GitHub, avant qu'ils soient publics.

Lancé par git à chaque envoi (.githooks/pre-push), et par GitHub avec --branche. Un fichier ajouté
puis effacé reste lisible dans l'historique : chaque commit est donc relu, pas seulement le dernier.
"""

import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "outils"))

import fuites  # noqa: E402  (le dossier outils doit d'abord être connu)

AUCUN = "0" * 40
SIGNATURE = re.compile(r"co-authored-by:|claude-session:|generated with \[?claude", re.IGNORECASE)


def git(*arguments: str, dossier: Path = RACINE) -> str:
    resultat = subprocess.run(["git", *arguments], cwd=dossier, capture_output=True, check=True)
    return resultat.stdout.decode("utf-8", errors="replace")


def commits_envoyes(lignes: list[str], dossier: Path) -> list[str]:
    """Les commits que GitHub n'a pas encore, d'après ce que git annonce avant un envoi."""
    commits: list[str] = []
    for ligne in lignes:
        depart = ligne.split()[1]
        if depart != AUCUN:
            commits += git("rev-list", depart, "--not", "--remotes", dossier=dossier).split()
    return list(dict.fromkeys(commits))


def fautes_du_commit(commit: str, dossier: Path) -> list[str]:
    court = commit[:8]
    interdits = fuites.mots_interdits(dossier)
    mails = git("show", "-s", "--format=%ae%n%ce", commit, dossier=dossier).split()
    message = git("show", "-s", "--format=%B", commit, dossier=dossier)
    fautes = []
    if not all(fuites.mail_de_commit_neutre(mail) for mail in mails):
        fautes.append(f"{court} : l'auteur doit avoir une adresse @users.noreply.github.com")
    if SIGNATURE.search(message):
        fautes.append(f"{court} : un seul auteur par commit, sans co-auteur ni signature d'outil")
    fautes += fuites.dans_le_texte(f"{court}, message", message, interdits)
    options = ["--root", "-r", "-m", "-z", "--no-commit-id", "--name-only", "--diff-filter=d"]
    noms = git("diff-tree", *options, commit, dossier=dossier).split("\0")
    for nom in sorted({nom for nom in noms if nom}):
        texte = git("show", f"{commit}:{nom}", dossier=dossier)
        fautes += [f"{court}, {faute}" for faute in fuites.dans_le_nom(PurePosixPath(nom))]
        fautes += fuites.dans_le_texte(f"{court}, {nom}", texte, interdits)
    return fautes


def principal() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    if "--branche" in sys.argv:
        commits = git("rev-list", "HEAD", "--not", "origin/main").split() or [
            git("rev-parse", "HEAD").strip()
        ]
    else:
        commits = commits_envoyes(sys.stdin.read().splitlines(), RACINE)
    fautes = [faute for commit in commits for faute in fautes_du_commit(commit, RACINE)]
    for faute in fautes:
        print(faute, file=sys.stderr)
    if fautes:
        print("Rien n'est parti : ce dépôt est public. Corriger, puis renvoyer.", file=sys.stderr)
        return 1
    print(f"{len(commits)} commit(s) relus, rien de privé")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
