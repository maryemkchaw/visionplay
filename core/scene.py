"""Classe abstraite Scene : interface commune des écrans."""
from __future__ import annotations

from abc import ABC, abstractmethod

from vision.hand_state import HandState


class Scene(ABC):
    @abstractmethod
    def handle_hand(self, hand: HandState) -> None:
        """Reçoit l'état de la main (aucun accès à MediaPipe/OpenCV)."""

    @abstractmethod
    def update(self, dt: float) -> None:
        """Logique uniquement : pas de dessin."""

    @abstractmethod
    def draw(self, screen) -> None:
        """Rendu uniquement : ne modifie pas l'état."""
