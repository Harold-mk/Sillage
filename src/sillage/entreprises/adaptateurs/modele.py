"""Le modèle vide, à remplir dans Excel ou à donner à une IA (ENT-04)."""

from pathlib import Path

from sillage.entreprises.regles.tableau import COLONNES


def ecrire_modele(fichier: Path) -> None:
    """Sans la marque « utf-8-sig », Excel abîmerait les accents."""
    titres = ";".join(colonne.en_tete for colonne in COLONNES)
    fichier.write_text(f"{titres}\n", encoding="utf-8-sig", newline="\r\n")
