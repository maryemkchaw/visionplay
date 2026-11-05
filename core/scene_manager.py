"""SceneManager : machine à états des scènes (menu, jeux, ...)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Dict, Optional

from core.events import EventBus
from core.scene import Scene

if TYPE_CHECKING:
    import pygame

    from vision.hand_state import HandState

SceneFactory = Callable[[], Scene]


class SceneManager:
    """Crée une nouvelle instance à chaque changement (rejouer = état propre).

    change() est différé : le changement est appliqué par apply_pending(),
    jamais au milieu d'un update() ou d'un draw().
    Le bus d'événements est partagé avec toutes les scènes via manager.bus.
    """

    def __init__(self, bus: Optional[EventBus] = None) -> None:
        self.bus: EventBus = bus if bus is not None else EventBus()
        self._factories: Dict[str, SceneFactory] = {}
        self._current: Optional[Scene] = None
        self._current_name: str = ""
        self._pending: Optional[str] = None

    def register(self, name: str, factory: SceneFactory) -> None:
        self._factories[name] = factory

    def change(self, name: str) -> None:
        if name not in self._factories:
            raise KeyError(f"Unknown scene: {name!r}")
        self._pending = name

    def apply_pending(self) -> None:
        if self._pending is None:
            return
        name, self._pending = self._pending, None
        if self._current is not None:
            self._current.on_exit()
        self._current = self._factories[name]()
        self._current_name = name
        self._current.on_enter()

    @property
    def current_name(self) -> str:
        return self._current_name

    def handle_hand(self, hand: "HandState") -> None:
        if self._current is not None:
            self._current.handle_hand(hand)

    def update(self, dt: float) -> None:
        if self._current is not None:
            self._current.update(dt)

    def draw(self, screen: "pygame.Surface") -> None:
        if self._current is not None:
            self._current.draw(screen)