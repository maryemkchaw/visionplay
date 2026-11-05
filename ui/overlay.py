"""Utilitaires de rendu partagés : polices en cache, texte, voile sombre."""
from __future__ import annotations

from functools import lru_cache
from typing import Optional, Tuple

import pygame

Color = Tuple[int, int, int]


@lru_cache(maxsize=16)
def get_font(size: int) -> pygame.font.Font:
    if not pygame.font.get_init():
        pygame.font.init()
    return pygame.font.Font(None, size)


@lru_cache(maxsize=8)
def _dim_surface(size: Tuple[int, int], alpha: int) -> pygame.Surface:
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill((0, 0, 0, alpha))
    return surf


def draw_dim(screen: pygame.Surface, alpha: int = 150) -> None:
    """Voile sombre semi-transparent sur tout l'écran."""
    screen.blit(_dim_surface(screen.get_size(), alpha), (0, 0))


def draw_text(
    screen: pygame.Surface,
    text: str,
    size: int,
    color: Color = (255, 255, 255),
    center: Optional[Tuple[int, int]] = None,
    topleft: Optional[Tuple[int, int]] = None,
    topright: Optional[Tuple[int, int]] = None,
) -> None:
    surf = get_font(size).render(text, True, color)
    if center is not None:
        rect = surf.get_rect(center=center)
    elif topright is not None:
        rect = surf.get_rect(topright=topright)
    else:
        rect = surf.get_rect(topleft=topleft or (0, 0))
    screen.blit(surf, rect)