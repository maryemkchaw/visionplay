"""Configuration des niveaux du jeu des couleurs."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ColorDifficulty:
    cards_per_round: int
    card_scale: float
    dwell_seconds: float
    stability_threshold: float  # distance normalisée par la hauteur d'écran
    palette: dict[str, tuple[int, int, int]]


SHAPES = ("cercle", "carré", "triangle", "étoile")

DIFFICULTIES = {
    "easy": ColorDifficulty(3, 1.12, 0.70, 0.025, {
        "Rouge": (225, 55, 65), "Bleu": (40, 115, 235),
        "Vert": (35, 170, 95), "Jaune": (245, 195, 35),
    }),
    "medium": ColorDifficulty(4, 1.0, 0.52, 0.018, {
        "Rouge": (218, 62, 76), "Bleu": (55, 118, 214),
        "Vert": (56, 158, 102), "Jaune": (225, 178, 55),
    }),
    "hard": ColorDifficulty(4, 0.88, 0.38, 0.012, {
        "Rouge": (190, 72, 84), "Bleu": (80, 113, 173),
        "Vert": (86, 142, 106), "Jaune": (194, 161, 82),
    }),
}


def get_difficulty(name: str) -> ColorDifficulty:
    """Retourne une difficulté connue, avec medium comme valeur par défaut."""
    return DIFFICULTIES.get(name.lower(), DIFFICULTIES["medium"])
