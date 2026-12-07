"""Settings : source unique de vérité (réglages + calibration), persistés en JSON."""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

from vision.active_zone import ActiveZone

PROFILE_PATH = Path(__file__).resolve().parent.parent / "storage" / "profile.json"

DEFAULT_ZONE = (0.15, 0.15, 0.85, 0.85)


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


@dataclass
class Settings:
    # Accessibilité / difficulté (multiplicateurs appliqués par DifficultyManager)
    object_scale: float = 1.0      # taille des objets
    speed_factor: float = 1.0      # vitesse des objets
    sound_on: bool = True
    volume: float = 0.7            # 0.0 à 1.0
    calm_mode: bool = False        # moins d'effets visuels
    dwell_time: float = 1.2        # secondes de maintien pour sélectionner
    difficulty_level: str = "medium"  # facile, moyen, difficile ; progresse après une victoire

    # Vision
    two_hands: bool = False
    dominant_hand: str = "Right"   # "Left" ou "Right"
    pinch_on: float = 0.30
    pinch_off: float = 0.40
    active_zone: tuple[float, float, float, float] = DEFAULT_ZONE

    # Vrai une fois la calibration faite (permet de la sauter au démarrage)
    calibrated: bool = False

    # ---------- Validation ----------

    def validate(self) -> "Settings":
        """Ramène chaque valeur dans une plage sûre (JSON édité à la main, etc.)."""
        self.object_scale = _clamp(float(self.object_scale), 0.5, 2.0)
        self.speed_factor = _clamp(float(self.speed_factor), 0.5, 2.0)
        self.dwell_time = _clamp(float(self.dwell_time), 0.5, 3.0)
        self.volume = _clamp(float(self.volume), 0.0, 1.0)
        if self.difficulty_level not in ("easy", "medium", "hard"):
            self.difficulty_level = "medium"
        self.sound_on = bool(self.sound_on)
        self.calm_mode = bool(self.calm_mode)
        self.two_hands = bool(self.two_hands)
        self.calibrated = bool(self.calibrated)

        if self.dominant_hand not in ("Left", "Right"):
            self.dominant_hand = "Right"

        self.pinch_on = float(self.pinch_on)
        self.pinch_off = float(self.pinch_off)
        if not 0.0 < self.pinch_on < self.pinch_off:
            defaults = Settings()
            self.pinch_on, self.pinch_off = defaults.pinch_on, defaults.pinch_off

        try:
            self.active_zone = ActiveZone.from_tuple(tuple(self.active_zone)).as_tuple()
        except (TypeError, ValueError):
            self.active_zone = DEFAULT_ZONE
        return self

    # ---------- Accès pratiques ----------

    def zone(self) -> ActiveZone:
        return ActiveZone.from_tuple(self.active_zone)

    # ---------- Persistance ----------

    @staticmethod
    def exists(path: Path = PROFILE_PATH) -> bool:
        return path.is_file()

    @classmethod
    def load(cls, path: Path = PROFILE_PATH) -> "Settings":
        """Charge le profil ; fichier absent ou corrompu -> valeurs par défaut."""
        try:
            data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()
        if not isinstance(data, dict):
            return cls()
        known = {f.name for f in fields(cls)}
        kwargs = {k: v for k, v in data.items() if k in known}  # ignore clés inconnues
        if "active_zone" in kwargs:
            try:
                kwargs["active_zone"] = tuple(kwargs["active_zone"])
            except TypeError:
                del kwargs["active_zone"]  # valeur illisible -> zone par défaut
        try:
            return cls(**kwargs).validate()
        except (TypeError, ValueError):
            return cls()

    def save(self, path: Path = PROFILE_PATH) -> None:
        """Écriture atomique : un plantage en cours d'écriture ne corrompt pas le profil."""
        self.validate()
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(asdict(self), f, indent=2)
            os.replace(tmp, path)
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise

    def apply_calibration(self, pinch_on: float, pinch_off: float) -> None:
        """Appelé par la CalibrationScene avec les seuils issus de thresholds_from_calibration()."""
        self.pinch_on, self.pinch_off = pinch_on, pinch_off
        self.calibrated = True
        self.save()
