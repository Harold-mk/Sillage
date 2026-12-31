"""Le journal : une action, un numéro et un type d'erreur. Jamais un contenu (SEC-03)."""

import logging
from enum import StrEnum
from logging.handlers import RotatingFileHandler
from pathlib import Path

OCTETS_AU_PLUS = 1_000_000
LIGNE = logging.Formatter("%(asctime)s  %(message)s", "%Y-%m-%d %H:%M:%S")


class Fait(StrEnum):
    """Tout ce que le journal sait dire. Un nom ne peut donc pas s'y glisser."""

    OUVERTURE = "ouverture"
    DONNEES_REFUSEES = "données refusées"
    ENTREPRISE_CREEE = "entreprise créée"
    ENTREPRISE_MODIFIEE = "entreprise modifiée"
    ENTREPRISE_SUPPRIMEE = "entreprise supprimée"
    CONTACT_ENREGISTRE = "contact enregistré"
    CONTACT_SUPPRIME = "contact supprimé"
    DOMAINES_MODIFIES = "domaines modifiés"
    FICHIER_IMPORTE = "fichier importé"
    ECRITURE_REFUSEE = "écriture refusée"
    ERREUR_IMPREVUE = "erreur imprévue"


class Journal:
    def __init__(self, fichier: Path) -> None:
        self._sortie = RotatingFileHandler(
            fichier, maxBytes=OCTETS_AU_PLUS, backupCount=1, encoding="utf-8"
        )
        self._sortie.setFormatter(
            logging.Formatter("%(asctime)s  %(message)s", "%Y-%m-%d %H:%M:%S")
        )
        self._journal = logging.Logger("sillage")
        self._journal.addHandler(self._sortie)

    def noter(
        self, fait: Fait, numero: int | None = None, erreur: BaseException | None = None
    ) -> None:
        """Le type de l'erreur suffit : son texte peut citer un nom."""
        details = [f"n° {numero}"] if numero is not None else []
        details += [type(erreur).__name__] if erreur else []
        self._journal.info(", ".join([fait.value, *details]))

    def close(self) -> None:
        self._sortie.close()
