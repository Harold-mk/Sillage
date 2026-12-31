"""Importer un fichier d'entreprises (ENT-05 à ENT-07)."""

from enum import StrEnum


class Rejet(StrEnum):
    """Pourquoi un fichier entier ne passe pas."""

    CLASSEUR = "classeur"
    TROP_GROS = "trop gros"
    SANS_NOM = "sans colonne Nom"
    VIDE = "vide"
    ILLISIBLE = "illisible"
    TROP_LONG = "lecture trop longue"
    INACCESSIBLE = "inaccessible"
