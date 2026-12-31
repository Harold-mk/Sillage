"""Lance tous les tests en plusieurs parts à la fois : les mêmes tests, en moins de temps.

Chaque part mesure le code qu'elle exécute. Les mesures sont ensuite réunies dans « .coverage ».
"""

import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
AU_PLUS = 8
PAR_PART_AU_MOINS = 20  # en dessous, ouvrir un programme de plus coûte plus qu'il ne rapporte


def principal() -> int:
    collecte = executer(["pytest", "--collect-only"])
    tests = [ligne for ligne in collecte.stdout.splitlines() if "::" in ligne]
    annonces = re.search(r"^(\d+) tests? collected", collecte.stdout, re.MULTILINE)
    if collecte.returncode or not annonces or int(annonces[1]) != len(tests):
        print("Les tests ne se laissent pas compter :", collecte.stdout, collecte.stderr)
        return 1
    parts = min(AU_PLUS, max(1, coeurs() // 2), max(1, len(tests) // PAR_PART_AU_MOINS + 1))
    partages = partager(tests, parts)
    print(f"{len(tests)} tests, {len(partages)} à la fois")
    with tempfile.TemporaryDirectory() as dossier:
        with ThreadPoolExecutor(parts) as equipe:
            rendus = list(
                equipe.map(lambda part: lancer(Path(dossier), *part), enumerate(partages))
            )
        mesures = str(RACINE / ".coverage")
        reunies = executer(["coverage", "combine", dossier], COVERAGE_FILE=mesures)
    rates = [rendu.stdout + rendu.stderr for rendu in [*rendus, reunies] if rendu.returncode]
    print(*rates, sep="\n")
    noms = [ligne for rate in rates for ligne in rate.splitlines() if ligne.startswith("FAILED")]
    print(*noms, sep="\n")  # à la fin, la seule partie que « verifier.py » montre à coup sûr
    return 1 if rates else 0


def partager(tests: list[str], parts: int) -> list[list[str]]:
    """Un test sur N dans chaque part, car les plus longs se suivent dans le même fichier."""
    return [part for rang in range(parts) if (part := tests[rang::parts])]


def lancer(dossier: Path, rang: int, tests: list[str]) -> subprocess.CompletedProcess[str]:
    """Les noms passent par un fichier : une commande de Windows a une longueur limitée."""
    liste = dossier / f"part-{rang}.txt"
    liste.write_text("\n".join(tests), encoding="utf-8")
    # Sans la mémoire de pytest, que les parts écriraient toutes en même temps.
    options = ["--cov=sillage", "--cov-report=", "-p", "no:cacheprovider", f"@{liste}"]
    return executer(["pytest", *options], COVERAGE_FILE=str(dossier / f".coverage.{rang}"))


def executer(commande: list[str], **reglages: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        commande,
        cwd=RACINE,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONUTF8": "1", **reglages},
        check=False,
    )


def coeurs() -> int:
    return os.cpu_count() or 1


if __name__ == "__main__":
    sys.exit(principal())
