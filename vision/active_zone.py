"""Zone active : sous-rectangle de l'image caméra mappé sur tout l'écran."""
from __future__ import annotations

from dataclasses import dataclass


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


@dataclass(frozen=True)
class ActiveZone:
    """Rectangle en coordonnées normalisées (0..1) de l'image caméra miroir."""

    x0: float = 0.15
    y0: float = 0.15
    x1: float = 0.85
    y1: float = 0.85

    def __post_init__(self) -> None:
        if not (0.0 <= self.x0 < self.x1 <= 1.0 and 0.0 <= self.y0 < self.y1 <= 1.0):
            raise ValueError("Invalid active zone: need 0 <= x0 < x1 <= 1 (same for y).")

    @classmethod
    def from_tuple(cls, zone: tuple[float, float, float, float]) -> "ActiveZone":
        return cls(*zone)

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (self.x0, self.y0, self.x1, self.y1)

    def remap(self, x: float, y: float) -> tuple[float, float]:
        """x' = clamp((x - x0) / (x1 - x0), 0, 1), idem pour y."""
        return (
            _clamp01((x - self.x0) / (self.x1 - self.x0)),
            _clamp01((y - self.y0) / (self.y1 - self.y0)),
        )

    def to_screen(
        self, x: float, y: float, screen_w: int, screen_h: int
    ) -> tuple[float, float]:
        """Point normalisé caméra -> pixels écran (via la zone active)."""
        u, v = self.remap(x, y)
        return u * screen_w, v * screen_h