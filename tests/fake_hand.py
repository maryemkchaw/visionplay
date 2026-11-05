"""Faux HandState pour les tests (sans caméra)."""
from __future__ import annotations

from typing import Any

from vision.hand_state import HandState


def make_hand(detected: bool = True, lost: float = 0.0, **overrides: Any) -> HandState:
    """Main détectée au centre par défaut ; detected=False + lost=durée de perte."""
    if not detected:
        return HandState(detected=False, hand_lost_duration=lost, **overrides)
    fields: dict = dict(index_tip=(640, 360), thumb_tip=(600, 380), pinch_distance=0.5)
    fields.update(overrides)
    return HandState(detected=True, **fields)