"""Éléments communs d'affichage du score et du temps restant."""
from __future__ import annotations

import math

import pygame

from ui.overlay import draw_text


def draw_hud(screen: pygame.Surface, score: int, time_left: float,
             score_scale: float = 1.0, score_label: str = "Score") -> None:
    """Dessine deux compteurs contrastés, indépendants du fond du jeu."""
    w, h = screen.get_size()
    margin = max(12, w//64)
    size = max(18, round((h//14)*max(0.8, min(1.4, score_scale))))
    score_box = pygame.Rect(margin-8, margin-4, max(190, w//6), h//11)
    time_box = pygame.Rect(w-max(150, w//8)-margin+8, margin-4, max(150, w//8), h//11)
    pygame.draw.rect(screen, (20, 43, 76), score_box, border_radius=15)
    pygame.draw.rect(screen, (20, 43, 76), time_box, border_radius=15)
    draw_text(screen, f"{score_label} : {score}", size, (255, 231, 133), center=score_box.center)
    draw_text(screen, f"{math.ceil(max(0.0, time_left))} s", h//14,
              (255, 255, 255), center=time_box.center)
