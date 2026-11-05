"""Détection de gestes : pincement avec hystérésis et fronts montant/descendant."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

DEFAULT_PINCH_ON = 0.30
DEFAULT_PINCH_OFF = 0.40


@dataclass(frozen=True)
class PinchResult:
    is_pinching: bool
    started: bool   # front montant sur cette mesure
    released: bool  # front descendant sur cette mesure


def thresholds_from_calibration(
    d_min: float,
    d_max: float,
    on_ratio: float = 0.25,
    off_ratio: float = 0.40,
) -> tuple[float, float]:
    """Calibration : pinch_on = d_min + 0.25*(d_max-d_min), pinch_off = d_min + 0.40*(...)."""
    if d_max <= d_min:
        raise ValueError("d_max must be greater than d_min.")
    span = d_max - d_min
    return d_min + on_ratio * span, d_min + off_ratio * span


class PinchDetector:
    """Machine à deux états avec hystérésis.

    - passe à PINCH quand distance <= pinch_on
    - repasse à OPEN quand distance >= pinch_off
    Entre les deux seuils, l'état ne change pas (anti-vibration).
    """

    def __init__(
        self, pinch_on: float = DEFAULT_PINCH_ON, pinch_off: float = DEFAULT_PINCH_OFF
    ) -> None:
        self._on = DEFAULT_PINCH_ON
        self._off = DEFAULT_PINCH_OFF
        self.set_thresholds(pinch_on, pinch_off)
        self._pinching = False

    @property
    def is_pinching(self) -> bool:
        return self._pinching

    def set_thresholds(self, pinch_on: float, pinch_off: float) -> None:
        if not 0.0 < pinch_on < pinch_off:
            raise ValueError("Need 0 < pinch_on < pinch_off.")
        self._on, self._off = pinch_on, pinch_off

    def update(self, distance: Optional[float]) -> PinchResult:
        """distance = None si la main est perdue : le pincement est relâché."""
        if distance is None:
            released = self._pinching
            self._pinching = False
            return PinchResult(False, False, released)

        if not self._pinching and distance <= self._on:
            self._pinching = True
            return PinchResult(True, True, False)
        if self._pinching and distance >= self._off:
            self._pinching = False
            return PinchResult(False, False, True)
        return PinchResult(self._pinching, False, False)

    def reset(self) -> None:
        self._pinching = False