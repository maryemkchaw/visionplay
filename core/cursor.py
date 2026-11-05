"""Curseur virtuel : dessin du point de visée de l'index."""
from __future__ import annotations

import pygame

from vision.hand_state import HandState

COLOR_IDLE = (80, 255, 120)
COLOR_PINCH = (255, 80, 80)


def draw_cursor(screen: pygame.Surface, hand: HandState) -> None:
    if not hand.detected or hand.index_tip is None:
        return
    color = COLOR_PINCH if hand.is_pinching else COLOR_IDLE
    pygame.draw.circle(screen, color, hand.index_tip, 16)
    pygame.draw.circle(screen, (255, 255, 255), hand.index_tip, 16, 2)