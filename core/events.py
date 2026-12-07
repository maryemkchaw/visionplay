"""EventBus : découple la logique des jeux du son et des effets visuels."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable, DefaultDict, List

Handler = Callable[..., None]  # un handler accepte toujours **payload


class Events:
    """Noms d'événements (les mêmes chaînes servent de clés pour les sons)."""

    HIT = "hit"                          # pos=(x, y), color=(r, g, b)
    MISS = "miss"
    SELECT = "select"
    COUNTDOWN_TICK = "countdown_tick"
    GO = "go"
    FINISHED = "finished"
    WIN = "win"


class EventBus:
    def __init__(self) -> None:
        self._subs: DefaultDict[str, List[Handler]] = defaultdict(list)

    def subscribe(self, event: str, handler: Handler) -> None:
        self._subs[event].append(handler)

    def unsubscribe(self, event: str, handler: Handler) -> None:
        if handler in self._subs.get(event, []):
            self._subs[event].remove(handler)

    def emit(self, event: str, **payload: Any) -> None:
        # Copie de la liste : un handler peut se désabonner pendant l'émission
        for handler in list(self._subs.get(event, ())):
            handler(**payload)
