"""Lissage EMA (exponential moving average) pour points 2D."""
from __future__ import annotations

from typing import Optional

Point = tuple[float, float]


class EmaFilter2D:
    """Lisse un point 2D : v = v + alpha * (new - v). alpha proche de 1 = réactif."""

    def __init__(self, alpha: float = 0.4) -> None:
        self._alpha = 0.4
        self.alpha = alpha
        self._value: Optional[Point] = None

    @property
    def alpha(self) -> float:
        return self._alpha

    @alpha.setter
    def alpha(self, value: float) -> None:
        if not 0.0 < value <= 1.0:
            raise ValueError("alpha must be in (0, 1].")
        self._alpha = value

    def update(self, point: Point) -> Point:
        if self._value is None:
            self._value = point  # première mesure : pas de traînée depuis (0, 0)
        else:
            vx, vy = self._value
            self._value = (
                vx + self._alpha * (point[0] - vx),
                vy + self._alpha * (point[1] - vy),
            )
        return self._value

    def reset(self) -> None:
        """À appeler quand la main disparaît (évite un glissement au retour)."""
        self._value = None