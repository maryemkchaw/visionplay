"""Jeu 3 : trouver la carte demandée en gardant l'index stable dessus."""
from __future__ import annotations

import csv
import math
import random
import uuid
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pygame

import config
from core.dwell import DwellTimer
from core.events import Events
from games.base_game import BaseGame, GameState
from games.colors_config import SHAPES, ColorDifficulty, get_difficulty
from entities.color_card import ColorCard
from ui.overlay import draw_text
from vision.hand_state import HandState

RESULTS_PATH = Path(__file__).resolve().parent.parent / "storage" / "color_game_results.csv"
FEEDBACK_SECONDS = 0.95


class ColorsGame(BaseGame):
    title = "Trouve la bonne couleur"
    game_id = "colors"
    duration_s = 300.0
    ENCOURAGEMENTS = ("Super !", "Bravo !", "Bien joué !", "Excellent !")
    RETRIES = ("Presque ! Continue !", "Bien essayé !", "On réessaie !")

    def __init__(self, *args, difficulty: str | None = None, game_config: ColorDifficulty | None = None,
                 rng: random.Random | None = None, results_path: Path = RESULTS_PATH, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._base_difficulty = game_config or get_difficulty(difficulty or self.current_difficulty)
        self.difficulty = self._base_difficulty
        self._rng = rng or random.Random()
        self._results_path = Path(results_path)
        self._session_id = uuid.uuid4().hex
        self._round_number = 1
        self._round_elapsed = 0.0
        self._phase = "answering"
        self._feedback_elapsed = 0.0
        self._feedback_text = ""
        self._feedback_good = False
        self._target_color = ""
        self._target_shape = ""
        self._target_kind = "color"
        self._cards: list[ColorCard] = []
        self._correct_card_index = 0
        self._feedback_index: int | None = None
        self._hover_index: int | None = None
        self._anchor: tuple[float, float] | None = None
        self._dwell = DwellTimer(self.difficulty.dwell_seconds, grace=0.0)
        self._entrance_elapsed = 0.0
        self._wrong_index: int | None = None
        self._wrong_elapsed = 0.0
        self.correct_count = 0
        self.error_count = 0
        self.round_results: list[dict[str, object]] = []
        self._results_saved = False
        self._tune_for_round()
        self._start_round()

    @property
    def round_number(self) -> int:
        return min(self.level_rounds_played + 1, self.level_round_target)

    @property
    def accuracy_percent(self) -> float:
        return 100.0 * self.level_success_rate

    @property
    def average_response_seconds(self) -> float:
        if not self.round_results:
            return 0.0
        return sum(float(r["response_seconds"]) for r in self.round_results) / len(self.round_results)

    @property
    def cursor_color(self):
        if self._phase == "feedback" and self._feedback_good:
            return (56, 220, 130)
        return None

    def handle_playing(self, hand: HandState) -> None:
        if self._phase != "answering":
            return
        if not hand.detected or hand.index_tip is None:
            self._set_hover(None, None)
            return

        w, h = config.SCREEN_W, config.SCREEN_H
        # L'index (landmark 8) est le seul point utilisé : aucun accès au pouce/pincement.
        point = (hand.index_tip[0] / w, hand.index_tip[1] / h)
        index = next((i for i, card in enumerate(self._cards)
                      if card.contains_normalized(point, (w, h))), None)
        if index is None:
            self._set_hover(None, None)
            return

        if self._hover_index != index or self._anchor is None:
            self._set_hover(index, point)
            return

        unit = min(w, h)
        movement = math.hypot((point[0]-self._anchor[0])*w/unit,
                              (point[1]-self._anchor[1])*h/unit)
        if movement > self.difficulty.stability_threshold:
            # Un déplacement trop grand relance le maintien au nouvel emplacement.
            self._set_hover(index, point)

    def update_playing(self, dt: float) -> None:
        self._entrance_elapsed += dt
        for card in self._cards:
            card.entrance = min(1.0, self._entrance_elapsed / (0.46 if self.current_difficulty == "easy" else 0.22 if self.current_difficulty == "hard" else 0.32))

        if self._phase == "feedback":
            self._feedback_elapsed += dt
            self._wrong_elapsed += dt
            feedback_time = {"easy": 1.2, "medium": FEEDBACK_SECONDS, "hard": 0.65}.get(
                self.current_difficulty, FEEDBACK_SECONDS)
            if self._feedback_elapsed >= feedback_time:
                if self.state is GameState.LEVEL_RESULT:
                    self._phase = "results"
                    return
                self._start_round()
            return

        self._round_elapsed += dt
        if self._dwell.update(dt, self._hover_index is not None):
            self._resolve_selection(self._hover_index)

    def draw(self, screen: pygame.Surface) -> None:
        if self.state in (GameState.FINISHED, GameState.LEVEL_RESULT):
            self._draw_results(screen)
            self.draw_result_actions(screen)
        else:
            super().draw(screen)

    def draw_playing(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        screen.fill((239, 246, 255))
        # Bandeau haut ; l'indicateur de manches commun est dessiné par BaseGame.
        pygame.draw.rect(screen, (255, 255, 255), (0, 0, w, 165))
        draw_text(screen, self.title, h//26,
                  (54, 74, 111), topleft=(28, 18))
        draw_text(screen, f"Score : {self.score}", h//24, (32, 132, 95),
                  topright=(w-28, 18))
        if self._target_kind == "color":
            instruction = f"Trouve {self._target_color.upper()}"
        elif self._target_kind == "shape":
            instruction = f"Trouve {self._target_shape.upper()}"
        else:
            instruction = f"Trouve {self._target_shape.upper()} {self._target_color.upper()}"
        draw_text(screen, instruction, h//16, (40, 53, 82), center=(w//2, 140))

        for i, card in enumerate(self._cards):
            selected = self._hover_index == i or (self._phase == "feedback" and
                                                    i == self._feedback_index and self._feedback_good)
            wrong = self._phase == "feedback" and self._wrong_index == i and not self._feedback_good
            if wrong:
                # Petit mouvement horizontal pendant le retour incorrect, sans punition.
                card.rect.x += round(5 * math.sin(self._wrong_elapsed * 42))
            card.draw(screen, i, selected=selected,
                      progress=self._dwell.progress if self._hover_index == i else 0.0,
                      wrong=wrong)
            if wrong:
                card.rect.x -= round(5 * math.sin(self._wrong_elapsed * 42))

        if self._phase == "feedback":
            color = (35, 155, 102) if self._feedback_good else (91, 114, 151)
            draw_text(screen, self._feedback_text, h//23, color,
                      center=(w//2, h-round(h*0.075)))
        elif self._hover_index is not None:
            draw_text(screen, "Garde ton index stable", h//32, (92, 111, 144),
                      center=(w//2, h-round(h*0.07)))

    def on_finished(self) -> None:
        if not self._results_saved and self.round_results:
            self._results_path.parent.mkdir(parents=True, exist_ok=True)
            needs_header = not self._results_path.exists() or self._results_path.stat().st_size == 0
            with self._results_path.open("a", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=(
                    "session_id", "completed_at", "round", "target_color", "target_shape",
                    "selected_color", "selected_shape", "correct", "response_seconds",
                ))
                if needs_header:
                    writer.writeheader()
                completed_at = datetime.now(timezone.utc).isoformat()
                for result in self.round_results:
                    writer.writerow({"session_id": self._session_id, "completed_at": completed_at, **result})
            self._results_saved = True
        super().on_finished()

    def result_metrics(self) -> dict[str, object]:
        return {
            "successful_interactions": self.correct_count,
            "correct_answers": self.correct_count,
            "errors": self.error_count,
            "accuracy_percent": round(100.0*self.successful_rounds/max(1, self.total_rounds), 2),
            "average_response_seconds": round(self.average_response_seconds, 3),
        }

    def on_difficulty_changed(self, level: str) -> None:
        self._base_difficulty = get_difficulty(level)
        self._tune_for_round()
        self._dwell = DwellTimer(self.difficulty.dwell_seconds, grace=0.0)
        self._round_number = 1
        self._start_round()

    def on_round_completed(self, success: bool) -> None:
        self._tune_for_round()

    def _tune_for_round(self) -> None:
        profile = getattr(self, "_base_difficulty", get_difficulty(self.current_difficulty))
        progress = min(1.0, self.level_rounds_played/max(1, self.level_round_target))
        cards = profile.cards_per_round
        if self.current_difficulty == "easy" and progress >= 0.6:
            cards = 4
        self.difficulty = replace(
            profile,
            cards_per_round=cards,
            card_scale=profile.card_scale*(1.0-0.08*progress),
            dwell_seconds=profile.dwell_seconds*(1.0-0.10*progress),
            stability_threshold=profile.stability_threshold*(1.0-0.08*progress),
        )
        if hasattr(self, "_dwell"):
            self._dwell.set_duration(self.difficulty.dwell_seconds)

    def _set_hover(self, index: int | None, point: tuple[float, float] | None) -> None:
        if index != self._hover_index or (index is not None and point is not None and self._anchor is None):
            self._dwell.reset()
            self._anchor = point
        elif index is None:
            self._dwell.reset()
            self._anchor = None
        self._hover_index = index

    def _resolve_selection(self, index: int | None) -> None:
        if index is None or self._phase != "answering":
            return
        card = self._cards[index]
        correct = self._matches_target(card)
        self._feedback_good = correct
        self._feedback_index = index
        self._wrong_index = None if correct else index
        self._wrong_elapsed = 0.0
        self._feedback_elapsed = 0.0
        self._phase = "feedback"
        self._feedback_text = (self._rng.choice(self.ENCOURAGEMENTS) if correct
                               else self._rng.choice(self.RETRIES))
        if correct:
            self.correct_count += 1
            self.add_score(1)
            self.bus.emit(Events.HIT, pos=card.rect.center, color=card.color)
        else:
            self.error_count += 1
            self.bus.emit(Events.MISS)
        self.round_results.append({
            "round": self._round_number,
            "target_color": self._target_color,
            "target_shape": self._target_shape,
            "selected_color": card.color_name,
            "selected_shape": card.shape,
            "correct": correct,
            "response_seconds": round(self._round_elapsed, 3),
        })
        self.record_round(correct)
        self._hover_index = None
        self._anchor = None
        self._dwell.reset()

    def _start_round(self) -> None:
        self._round_number = self.level_rounds_played + 1
        colors = list(self.difficulty.palette)
        self._target_kind = self._rng.choice(("color", "shape", "combination"))
        self._target_color = self._rng.choice(colors) if self._target_kind != "shape" else ""
        self._target_shape = self._rng.choice(SHAPES) if self._target_kind != "color" else ""

        target_pair = (
            self._target_color or self._rng.choice(colors),
            self._target_shape or self._rng.choice(SHAPES),
        )
        all_pairs = [(color, shape) for color in colors for shape in SHAPES]
        remaining_pairs = [pair for pair in all_pairs if pair != target_pair]
        shown = [target_pair, *self._rng.sample(remaining_pairs, self.difficulty.cards_per_round-1)]
        self._rng.shuffle(shown)
        self._cards = self._layout_cards(shown)
        self._correct_card_index = next(
            i for i, card in enumerate(self._cards) if self._matches_target(card)
        )
        self._round_elapsed = 0.0
        self._entrance_elapsed = 0.0
        self._hover_index = None
        self._anchor = None
        self._dwell.reset()
        self._feedback_index = None
        self._phase = "answering"

    def _matches_target(self, card: ColorCard) -> bool:
        if self._target_kind == "color":
            return card.color_name == self._target_color
        if self._target_kind == "shape":
            return card.shape == self._target_shape
        return card.color_name == self._target_color and card.shape == self._target_shape

    def _layout_cards(self, pairs: list[tuple[str, str]]) -> list[ColorCard]:
        w, h = config.SCREEN_W, config.SCREEN_H
        n = len(pairs)
        gap = max(18, round(w*0.025))
        card_w = round(min(w*0.205, h*0.36) * self.difficulty.card_scale)
        card_h = round(min(h*0.43, w*0.27) * self.difficulty.card_scale)
        card_w = min(card_w, (w - gap*(n+1)) // n)
        total = n*card_w + (n-1)*gap
        x0 = (w-total)//2
        y0 = round(h*0.34)
        return [ColorCard(color_name, shape, self.difficulty.palette[color_name],
                          pygame.Rect(x0+i*(card_w+gap), y0, card_w, card_h))
                for i, (color_name, shape) in enumerate(pairs)]

    def _draw_results(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        screen.fill((235, 245, 255))
        panel = pygame.Rect(w//2-w//3, h//2-h//3, 2*w//3, 2*h//3)
        pygame.draw.rect(screen, (255, 255, 255), panel, border_radius=28)
        pygame.draw.rect(screen, (197, 216, 240), panel, width=3, border_radius=28)
        final = self.state is GameState.FINISHED
        title = ("Bravo, session réussie !" if self.session_success else "Session terminée") if final else (
            "Niveau validé !" if self.level_passed else "On continue à s’entraîner !")
        draw_text(screen, title, h//12, (45, 69, 111),
                  center=(w//2, panel.y+h//10))
        rounds = self.total_rounds if final else self.level_rounds_played
        successes = self.successful_rounds if final else self.level_successes
        errors = self.total_errors if final else self.level_errors
        rate = successes/max(1, rounds)
        stats = (
            f"Manches : {rounds} · Réussites : {successes} · Erreurs : {errors}",
            f"Taux de réussite : {rate:.0%} · Réponse moyenne : {self.average_response_seconds:.1f} s",
            f"Score : {self.score} · Durée : {self.session_elapsed:.0f} s",
            f"Niveau atteint : {self.highest_difficulty} · Manches réussies : {self.successful_rounds}",
        )
        for i, line in enumerate(stats):
            draw_text(screen, line, h//23, (52, 82, 125),
                      center=(w//2, panel.y+h//5+i*h//14))
        draw_text(screen, self.finish_reason if final else self._level_message,
                  h//42, (104, 121, 148), center=(w//2, panel.bottom-h//7))
