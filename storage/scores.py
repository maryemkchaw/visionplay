"""Meilleurs scores par jeu, persistés localement en JSON."""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCORES_PATH = Path(__file__).resolve().parent / "scores.json"


class ScoreStore:
    def __init__(self, path: Path = SCORES_PATH) -> None:
        self.path = Path(path)

    def all_scores(self) -> dict[str, dict[str, Any]]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        if not isinstance(data, dict):
            return {}
        cleaned = {}
        for game, value in data.items():
            if isinstance(value, dict) and isinstance(value.get("score"), (int, float)):
                cleaned[str(game)] = value
            elif isinstance(value, (int, float)):
                # Lit aussi l'ancien format {jeu: score}.
                cleaned[str(game)] = {"score": int(value), "achieved_at": None}
        return cleaned

    def get_best(self, game: str) -> int:
        return int(self.all_scores().get(game, {}).get("score", 0))

    def submit(self, game: str, score: int) -> bool:
        if not game:
            raise ValueError("game must not be empty")
        if score < 0:
            raise ValueError("score must be non-negative")
        scores = self.all_scores()
        current = int(scores.get(game, {}).get("score", 0))
        if score <= current:
            return False
        scores[game] = {"score": int(score), "achieved_at": datetime.now(timezone.utc).isoformat()}
        self._save(scores)
        return True

    def clear(self, game: str | None = None) -> None:
        scores = self.all_scores()
        if game is None:
            scores.clear()
        else:
            scores.pop(game, None)
        self._save(scores)

    def _save(self, scores: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(scores, stream, ensure_ascii=False, indent=2)
            os.replace(temporary, self.path)
        except BaseException:
            if os.path.exists(temporary):
                os.remove(temporary)
            raise
