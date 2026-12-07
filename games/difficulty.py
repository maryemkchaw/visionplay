"""Ajustement adaptatif des facteurs de jeu à partir d'une fenêtre de résultats."""
from __future__ import annotations

from collections import deque
from typing import Deque

from core.settings import Settings

# Règles de progression modifiables sans toucher aux scènes de jeu.
PROGRESSION_LEVELS = ("easy", "medium", "hard")
LEVEL_ROUNDS = {"easy": 5, "medium": 7, "hard": 10}
LEVEL_PASS_RATIO = 0.70
SESSION_DURATION_SECONDS = 300.0


class DifficultyManager:
    """Ajuste graduellement vitesse et taille après chaque fenêtre de parties.

    `success=True` correspond à une réussite (étoile/carte/bulle), False à un
    échec ou une occasion manquée. Les facteurs modifiés restent dans Settings
    et peuvent être sauvegardés par l'appelant si une difficulté persistante est voulue.
    """

    def __init__(self, settings: Settings, window: int = 10,
                 easier_below: float = 0.4, harder_above: float = 0.8,
                 step: float = 0.1) -> None:
        if window < 1:
            raise ValueError("window must be at least 1")
        if not 0.0 <= easier_below < harder_above <= 1.0:
            raise ValueError("thresholds must satisfy 0 <= easier_below < harder_above <= 1")
        if step <= 0:
            raise ValueError("step must be positive")
        self.settings = settings
        self.window = window
        self.easier_below = easier_below
        self.harder_above = harder_above
        self.step = step
        self._results: dict[str, Deque[bool]] = {}
        self._since_adjust: dict[str, int] = {}

    def record(self, success: bool, game_id: str = "default") -> bool:
        """Ajoute un résultat et renvoie True si les facteurs ont été ajustés."""
        if not game_id:
            raise ValueError("game_id must not be empty")
        history = self._results.setdefault(game_id, deque(maxlen=self.window))
        history.append(bool(success))
        self._since_adjust[game_id] = self._since_adjust.get(game_id, 0)+1
        if len(history) < self.window or self._since_adjust[game_id] < self.window:
            return False

        rate = sum(history)/len(history)
        changed = False
        if rate >= self.harder_above:
            new_speed = min(2.0, self.settings.speed_factor+self.step)
            new_size = max(0.5, self.settings.object_scale-self.step/2)
            changed = new_speed != self.settings.speed_factor or new_size != self.settings.object_scale
            self.settings.speed_factor, self.settings.object_scale = new_speed, new_size
        elif rate <= self.easier_below:
            new_speed = max(0.5, self.settings.speed_factor-self.step)
            new_size = min(2.0, self.settings.object_scale+self.step/2)
            changed = new_speed != self.settings.speed_factor or new_size != self.settings.object_scale
            self.settings.speed_factor, self.settings.object_scale = new_speed, new_size
        self._since_adjust[game_id] = 0
        return changed

    def success_rate(self, game_id: str = "default") -> float:
        history = self._results.get(game_id)
        return sum(history)/len(history) if history else 0.0

    def level(self) -> str:
        challenge = self.settings.speed_factor / self.settings.object_scale
        if challenge < 0.75:
            return "easy"
        if challenge > 1.45:
            return "hard"
        return "medium"

    def reset(self, game_id: str | None = None) -> None:
        if game_id is None:
            self._results.clear()
            self._since_adjust.clear()
        else:
            self._results.pop(game_id, None)
            self._since_adjust.pop(game_id, None)
