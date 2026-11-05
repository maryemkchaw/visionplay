"""HandState : contrat entre la vision et les jeux (une seule main)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

Point = Tuple[int, int]


@dataclass
class HandState:
    detected: bool = False
    index_tip: Optional[Point] = None      # landmark 8, pixels écran
    thumb_tip: Optional[Point] = None      # landmark 4, pixels écran
    pinch_distance: Optional[float] = None  # normalisée par la taille de la main
    is_pinching: bool = False
    pinch_started: bool = False            # front montant
    pinch_released: bool = False           # front descendant
    is_pointing: bool = False
    hand_lost_duration: float = 0.0        # secondes sans main détectée
    handedness: str = "Right"

    @classmethod
    def empty(cls) -> "HandState":
        return cls()
