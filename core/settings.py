"""Settings : source unique de vérité pour les paramètres."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

PROFILE_PATH = Path("storage/profile.json")


@dataclass
class Settings:
    object_scale: float = 1.0
    speed_factor: float = 1.0
    sound_on: bool = True
    calm_mode: bool = False
    dwell_time: float = 1.2
    two_hands: bool = False
    dominant_hand: str = "Right"
    pinch_on: float = 0.30
    pinch_off: float = 0.40
    active_zone: tuple = (0.15, 0.15, 0.85, 0.85)

    @classmethod
    def load(cls, path: Path = PROFILE_PATH) -> "Settings":
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if "active_zone" in data:
                data["active_zone"] = tuple(data["active_zone"])
            return cls(**data)
        return cls()

    def save(self, path: Path = PROFILE_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
