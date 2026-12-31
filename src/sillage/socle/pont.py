"""Le pont : l'écran envoie un message, Python répond. Rien d'autre ne passe."""

import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from sillage.socle.journal import Fait, Journal

Reponse = dict[str, Any]


class MessageInvalideError(Exception):
    """L'écran a envoyé un message que le pont ne connaît pas."""


@dataclass(frozen=True)
class Action:
    """Ce qu'un écran peut demander, et le type de chaque valeur attendue."""

    faire: Callable[..., Reponse]
    valeurs: Mapping[str, type]


class Pont:
    """La fenêtre n'expose que « demander ». Une seule demande est traitée à la fois."""

    def __init__(self, actions: Mapping[str, Action], journal: Journal) -> None:
        self._actions = actions
        self._journal = journal
        self._tour = threading.Lock()

    def demander(self, message: object) -> Reponse:
        with self._tour:
            try:
                action, valeurs = self._lire(message)
                return action.faire(**valeurs)
            except Exception as erreur:
                self._journal.noter(Fait.ERREUR_IMPREVUE, erreur=erreur)
                raise

    def _lire(self, message: object) -> tuple[Action, dict[str, Any]]:
        if not isinstance(message, dict) or not isinstance(message.get("action"), str):
            raise MessageInvalideError
        valeurs = {cle: valeur for cle, valeur in message.items() if cle != "action"}
        action = self._actions.get(message["action"])
        if action is None or {cle: type(v) for cle, v in valeurs.items()} != action.valeurs:
            raise MessageInvalideError
        return action, valeurs
