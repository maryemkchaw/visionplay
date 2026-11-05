"""Scene : interface commune de toutes les scènes (menu, jeux, paramètres...)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pygame

    from core.events import EventBus
    from core.scene_manager import SceneManager
    from core.settings import Settings
    from vision.hand_state import HandState


class Scene(ABC):
    def __init__(self, settings: "Settings", manager: "SceneManager") -> None:
        self.settings = settings
        self.manager = manager

    @property
    def bus(self) -> "EventBus":
        """Bus d'événements partagé (son, particules...)."""
        return self.manager.bus

    def on_enter(self) -> None:
        """Appelé une fois quand la scène devient active."""

    def on_exit(self) -> None:
        """Appelé une fois quand la scène est quittée."""

    @abstractmethod
    def handle_hand(self, hand: "HandState") -> None:
        """Reçoit l'état de la main (aucune dépendance à MediaPipe/OpenCV)."""

    @abstractmethod
    def update(self, dt: float) -> None:
        """Logique pure : pas de dessin, pas de Pygame."""

    @abstractmethod
    def draw(self, screen: "pygame.Surface") -> None:
        """Rendu pur : ne modifie pas l'état de la scène."""