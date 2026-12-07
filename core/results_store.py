"""Historique local des sessions de jeu et agrégats du tableau de bord."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

RESULTS_FILE = Path(__file__).resolve().parent.parent / "storage" / "game_results.json"


class ResultsStore:
    def __init__(self, path: Path = RESULTS_FILE) -> None:
        self.path = Path(path)

    def sessions(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        return data if isinstance(data, list) else []

    def record(self, result: dict[str, Any]) -> None:
        sessions = self.sessions()
        sessions.append(result)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(sessions, stream, ensure_ascii=False, indent=2)
            os.replace(temp_name, self.path)
        except BaseException:
            if os.path.exists(temp_name):
                os.remove(temp_name)
            raise

    def summary(self) -> dict[str, Any]:
        sessions = self.sessions()
        games: dict[str, list[dict[str, Any]]] = {}
        for session in sessions:
            games.setdefault(str(session.get("game_id", "unknown")), []).append(session)
        interactions = sum(
            int(session.get("metrics", {}).get("successful_interactions", session.get("score", 0)))
            for session in sessions
        )
        return {
            "total_score": sum(int(session.get("score", 0)) for session in sessions),
            "games_played": len(sessions),
            "successful_interactions": interactions,
            "completed_sessions": sum(bool(session.get("completed")) for session in sessions),
            "games": games,
        }
