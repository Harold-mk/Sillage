"""Ce dépôt est public : ce qu'aucun fichier ni aucun message de commit ne doit contenir."""

import os
import re
from pathlib import Path, PurePosixPath

DOSSIERS_PRIVES = {"docs", "specs", "maquettes", "relectures", "prive"}
DONNEES = {".db", ".sqlite", ".sqlite3", ".docx", ".xlsx", ".pdf", ".env", ".pem", ".key"}
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
CLE = re.compile(r"sk-ant-[\w-]{8,}")
MAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-zA-Z]{2,}")
MAIL_FICTIF = re.compile(r"@(?:[\w-]+\.)*example\.(?:com|org|net)$")
MAIL_DE_COMMIT = re.compile(r"@users\.noreply\.github\.com$|^noreply@github\.com$")
TELEPHONE = re.compile(r"(?<![\w.])(?:\+33[ .]?|0)[1-9](?:[ .]?\d{2}){4}(?![\w.])")
TELEPHONE_FICTIF = re.compile(r"(?:\+33|0)63998\d{4}")


def dossier_prive(racine: Path) -> Path | None:
    """Le dossier privé, là où Claude Code travaille. GitHub ne l'a pas."""
    choisi = os.environ.get("SILLAGE_PRIVE")
    places = [Path(choisi)] if choisi else [racine / "prive"]
    return next((place for place in places if (place / "specs").is_dir()), None)


def mots_interdits(racine: Path) -> list[re.Pattern[str]]:
    """Les vrais noms à ne jamais écrire ici. La liste elle-même reste dans le dossier privé."""
    prive = dossier_prive(racine)
    liste = prive / "mots-interdits.txt" if prive else None
    if liste is None or not liste.exists():
        return []
    lignes = (ligne.strip() for ligne in liste.read_text(encoding="utf-8").splitlines())
    return [
        re.compile(ligne, re.IGNORECASE) for ligne in lignes if ligne and not ligne.startswith("#")
    ]


def dans_le_nom(nom: PurePosixPath) -> list[str]:
    """Ce que le nom et la place d'un fichier suffisent à refuser."""
    if nom.parts[0] in DOSSIERS_PRIVES or nom.name.endswith(".dc.html"):
        return [f"{nom} : sa place est dans le dossier privé"]
    if "pieges" in nom.parts:
        return []
    if nom.suffix.lower() in DONNEES or nom.name.startswith(".env"):
        return [f"{nom} : ce fichier n'a rien à faire dans le code"]
    if nom.suffix.lower() in IMAGES and "icone" not in nom.parts:
        return [f"{nom} : une image d'écran reste dans le dossier privé"]
    return []


def dans_le_texte(nom: str, texte: str, interdits: list[re.Pattern[str]]) -> list[str]:
    """Clé, adresse, téléphone ou vrai nom. Le message ne recopie jamais ce qui est trouvé."""
    fautes = []
    if CLE.search(texte):
        fautes.append(f"{nom} : une clé d'accès est écrite en clair")
    if not all(mail_neutre(mail) for mail in MAIL.findall(texte)):
        fautes.append(f"{nom} : une adresse mail n'est pas en @example.com")
    if any(not telephone_fictif(numero) for numero in TELEPHONE.findall(texte)):
        fautes.append(f"{nom} : un téléphone n'est pas en 06 39 98 xx xx")
    if any(interdit.search(texte) for interdit in interdits):
        fautes.append(f"{nom} : un mot de la liste privée est écrit en clair")
    return fautes


def telephone_fictif(numero: str) -> bool:
    return bool(TELEPHONE_FICTIF.fullmatch(re.sub(r"[ .]", "", numero)))


def mail_neutre(mail: str) -> bool:
    return bool(MAIL_FICTIF.search(mail)) or mail_de_commit_neutre(mail)


def mail_de_commit_neutre(mail: str) -> bool:
    return bool(MAIL_DE_COMMIT.search(mail))
