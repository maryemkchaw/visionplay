"""Carte couleur-forme du jeu 3."""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from ui.overlay import draw_text


@dataclass
class ColorCard:
    color_name: str
    shape: str
    color: tuple[int, int, int]
    rect: pygame.Rect
    entrance: float = 0.0

    def contains_normalized(self, point: tuple[float, float], screen_size: tuple[int, int]) -> bool:
        w, h = screen_size
        x, y = point
        return self.rect.left / w <= x <= self.rect.right / w and self.rect.top / h <= y <= self.rect.bottom / h

    def draw(self, screen: pygame.Surface, index: int, selected: bool = False,
             progress: float = 0.0, wrong: bool = False) -> None:
        w, h = screen.get_size()
        rect = self.rect.copy()
        lift = round((1.0 - min(1.0, self.entrance)) * 28)
        rect.y += lift
        # Ombre, carte et bordure de contraste.
        shadow = rect.move(0, 9)
        pygame.draw.rect(screen, (7, 14, 34), shadow, border_radius=24)
        pygame.draw.rect(screen, (250, 252, 255), rect, border_radius=24)
        border_color = (255, 191, 68) if selected else (218, 228, 244)
        pygame.draw.rect(screen, border_color, rect, width=4 if selected else 2, border_radius=24)

        cx, cy = rect.centerx, rect.y + round(rect.height * 0.40)
        radius = round(min(rect.width, rect.height) * 0.17)
        _draw_shape(screen, self.shape, (cx, cy), radius, self.color)
        label_color = (29, 41, 65)
        draw_text(screen, self.color_name.upper(), max(21, h // 32), label_color,
                  center=(cx, rect.y + round(rect.height * 0.73)))
        draw_text(screen, self.shape.upper(), max(14, h // 47), (91, 104, 128),
                  center=(cx, rect.y + round(rect.height * 0.86)))

        if selected and progress > 0:
            ring_center = (rect.right - 28, rect.top + 28)
            pygame.draw.circle(screen, (222, 231, 243), ring_center, 16, 4)
            pygame.draw.arc(screen, (34, 177, 119),
                            pygame.Rect(ring_center[0]-16, ring_center[1]-16, 32, 32),
                            -math.pi/2, -math.pi/2 + 2*math.pi*min(1.0, progress), 5)
        if wrong:
            pygame.draw.rect(screen, (245, 151, 151), rect, width=4, border_radius=24)


def _draw_shape(screen: pygame.Surface, shape: str, center: tuple[int, int],
                radius: int, color: tuple[int, int, int]) -> None:
    x, y = center
    if shape == "cercle":
        pygame.draw.circle(screen, color, center, radius)
    elif shape == "carré":
        r = pygame.Rect(x-radius, y-radius, radius*2, radius*2)
        pygame.draw.rect(screen, color, r, border_radius=7)
    elif shape == "triangle":
        pygame.draw.polygon(screen, color, [(x, y-radius), (x-radius, y+radius), (x+radius, y+radius)])
    else:
        points = []
        for i in range(10):
            angle = -math.pi/2 + i*math.pi/5
            r = radius if i % 2 == 0 else radius*0.46
            points.append((round(x+math.cos(angle)*r), round(y+math.sin(angle)*r)))
        pygame.draw.polygon(screen, color, points)
