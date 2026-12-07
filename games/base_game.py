"""BaseGame : états COUNTDOWN / PLAYING / PAUSED / FINISHED, score, chrono, HUD.

Gère globalement (pour tous les jeux) :
- le compte à rebours 3-2-1,
- la pause automatique « Montre ta main » (tous les timers sont gelés),
- la fin de partie,
- les événements sonores (tick, go, fin) via le bus.
Les jeux n'implémentent que handle_playing / update_playing / draw_playing.
"""
from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone
from enum import Enum, auto
from typing import TYPE_CHECKING

import pygame

import config
from core.events import Events
from core.dwell import DwellTimer
from core.results_store import ResultsStore
from core.scene import Scene
from games.difficulty import LEVEL_PASS_RATIO, LEVEL_ROUNDS, PROGRESSION_LEVELS, SESSION_DURATION_SECONDS
from ui.hud import draw_hud
from ui.overlay import draw_dim, draw_text
from storage.scores import ScoreStore
from vision.hand_state import HandState

if TYPE_CHECKING:
    from core.scene_manager import SceneManager
    from core.settings import Settings


class GameState(Enum):
    COUNTDOWN = auto()
    PLAYING = auto()
    PAUSED = auto()
    FINISHED = auto()
    LEVEL_RESULT = auto()


class BaseGame(Scene):
    title: str = "Game"
    game_id: str | None = None
    duration_s: float = SESSION_DURATION_SECONDS

    def __init__(self, settings: "Settings", manager: "SceneManager") -> None:
        super().__init__(settings, manager)
        self.state: GameState = GameState.COUNTDOWN
        self.score: int = 0
        self.time_left: float = self.duration_s
        self._countdown_left: float = config.COUNTDOWN_START * config.COUNTDOWN_STEP_S
        self._last_count: int = 0
        self._resume_state: GameState = GameState.COUNTDOWN
        self._present_time: float = 0.0  # présence continue de la main pendant la pause
        self._hand: HandState = HandState.empty()
        self._home_button = pygame.Rect(config.SCREEN_W-170, config.SCREEN_H-66, 150, 48)
        self._home_dwell = DwellTimer(settings.dwell_time, grace=0.0)
        self._home_hovered = False
        self._session_started = False
        self._result_recorded = False
        self._session_id = uuid.uuid4().hex
        self._results_store = ResultsStore()
        self._score_store = ScoreStore()
        self._score_pulse = 0.0
        self.initial_difficulty = settings.difficulty_level
        self.current_difficulty = settings.difficulty_level
        self.highest_difficulty = settings.difficulty_level
        self.successful_rounds = 0
        self.total_rounds = 0
        self.total_errors = 0
        self.level_rounds_played = 0
        self.level_successes = 0
        self.level_errors = 0
        self.level_passed = False
        self.session_elapsed = 0.0
        self.finish_reason = ""
        self.session_success = False
        self._level_message = ""
        self._level_message_left = 0.0
        self._result_buttons = self._make_result_buttons()
        self._result_dwells = {name: DwellTimer(settings.dwell_time, grace=0.0)
                               for name in self._result_buttons}

    # ---------- Hooks pour les jeux ----------

    def handle_playing(self, hand: HandState) -> None:
        """Appelé uniquement à l'état PLAYING."""

    def update_playing(self, dt: float) -> None:
        """Logique du jeu, appelée uniquement à l'état PLAYING (dt en secondes)."""

    def draw_playing(self, screen: pygame.Surface) -> None:
        """Rendu du monde du jeu (fond déjà effacé)."""

    def on_finished(self) -> None:
        if self.session_success:
            self.bus.emit(Events.WIN, game_id=self.game_id)
        self._record_session(completed=True)

    def on_difficulty_changed(self, level: str) -> None:
        """Subclasses refresh their game-specific settings when a level starts."""

    def on_round_completed(self, success: bool) -> None:
        """Hook for smooth, game-specific difficulty tuning within a level."""

    @property
    def level_round_target(self) -> int:
        return LEVEL_ROUNDS[self.current_difficulty]

    @property
    def level_success_rate(self) -> float:
        return self.level_successes / self.level_rounds_played if self.level_rounds_played else 0.0

    def stage_duration(self, level: str) -> float:
        return self.duration_s

    def on_stage_timeout(self) -> None:
        self.finish_session(False, "Durée maximale de la session atteinte")

    def record_round(self, success: bool) -> None:
        """Record one attempt; each configured level contains several rounds."""
        if self.state is not GameState.PLAYING or self.level_rounds_played >= self.level_round_target:
            return
        self.level_rounds_played += 1
        self.total_rounds += 1
        if success:
            self.level_successes += 1
            self.successful_rounds += 1
        else:
            self.level_errors += 1
            self.total_errors += 1
        self.on_round_completed(success)
        if self.level_rounds_played >= self.level_round_target:
            self._finish_level()

    def _finish_level(self) -> None:
        self.level_passed = self.level_success_rate >= LEVEL_PASS_RATIO
        if self.level_passed:
            if self.current_difficulty == "hard":
                self.finish_session(True, "Niveau difficile réussi")
                return
            self.bus.emit(Events.WIN, game_id=self.game_id)
        self.state = GameState.LEVEL_RESULT
        self._level_message = ("Bravo, niveau validé !" if self.level_passed
                               else "Continue à t’entraîner, tu progresses !")
        for dwell in self._result_dwells.values():
            dwell.reset()

    def continue_after_level(self) -> None:
        """Continue to the next level after a pass, or practice this level again."""
        if self.state not in (GameState.LEVEL_RESULT, GameState.FINISHED):
            return
        if self.state is GameState.FINISHED:
            self.settings.difficulty_level = self.initial_difficulty
            self.manager.selection_game = self.game_id
            self.manager.selection_difficulty = self.initial_difficulty
            self.manager.change("difficulty_select")
            return
        if self.level_passed:
            index = PROGRESSION_LEVELS.index(self.current_difficulty)
            self.current_difficulty = PROGRESSION_LEVELS[index + 1]
            self.highest_difficulty = self.current_difficulty
            self.settings.difficulty_level = self.current_difficulty
        self._start_level_attempt()

    def replay_level(self) -> None:
        if self.state is GameState.FINISHED:
            self.settings.difficulty_level = self.current_difficulty
            self.manager.selection_game = self.game_id
            self.manager.selection_difficulty = self.current_difficulty
            self.manager.change("difficulty_select")
        elif self.state is GameState.LEVEL_RESULT:
            self._start_level_attempt()

    def _start_level_attempt(self) -> None:
        self.level_rounds_played = 0
        self.level_successes = 0
        self.level_errors = 0
        self.level_passed = False
        self.state = GameState.PLAYING
        self.on_difficulty_changed(self.current_difficulty)
        self._level_message = "Nouveau départ, tu peux le faire !"
        self._level_message_left = 2.0

    def _make_result_buttons(self) -> dict[str, pygame.Rect]:
        w = config.SCREEN_W
        y = config.SCREEN_H - 115
        widths = (255, 240, 190)
        gaps = 18
        total = sum(widths) + gaps * 2
        x = (w-total)//2
        buttons = {}
        for name, width in zip(("continue", "retry", "home"), widths):
            buttons[name] = pygame.Rect(x, y, width, 58)
            x += width + gaps
        return buttons

    def finish_session(self, success: bool, reason: str) -> None:
        if self.state is GameState.FINISHED:
            return
        self.session_success = bool(success)
        self.finish_reason = reason
        self.state = GameState.FINISHED
        self.time_left = max(0.0, self.time_left)
        self.bus.emit(Events.FINISHED)
        self.on_finished()

    def on_exit(self) -> None:
        if self._session_started and not self._result_recorded:
            self._record_session(completed=self.state is GameState.FINISHED)
        # Keep the next selection screen on the difficulty the player chose initially.
        self.settings.difficulty_level = self.initial_difficulty

    def result_metrics(self) -> dict[str, object]:
        return {"successful_interactions": self.score}

    # ---------- API pour les jeux ----------

    def add_score(self, points: int = 1) -> None:
        self.score += points

    @property
    def countdown_number(self) -> int:
        return max(1, math.ceil(self._countdown_left / config.COUNTDOWN_STEP_S))

    # ---------- Scene ----------

    def handle_hand(self, hand: HandState) -> None:
        self._hand = hand
        tip = hand.index_tip if hand.detected else None
        self._home_hovered = tip is not None and self._home_button.collidepoint(tip)
        if self.state is GameState.PLAYING:
            if not self._home_hovered:
                before = self.score
                self.handle_playing(hand)
                if self.score > before:
                    self._score_pulse = 0.38

    def update(self, dt: float) -> None:
        if self.state in (GameState.LEVEL_RESULT, GameState.FINISHED):
            self._update_result_actions(dt)
            return
        if self._home_dwell.update(dt, self._home_hovered):
            self.manager.change("menu")
            return
        self._update_pause(dt)

        if self.state is GameState.COUNTDOWN:
            self._countdown_left -= dt
            if self._countdown_left <= 0.0:
                self.state = GameState.PLAYING
                self._session_started = True
                self.bus.emit(Events.GO)
            elif self.countdown_number != self._last_count:
                self._last_count = self.countdown_number
                self.bus.emit(Events.COUNTDOWN_TICK)
        elif self.state is GameState.PLAYING:
            self.time_left -= dt
            self.session_elapsed += dt
            before = self.score
            self.update_playing(dt)
            if self.score > before:
                self._score_pulse = 0.38
            if self.time_left <= 0.0:
                self.time_left = 0.0
                self.on_stage_timeout()
        self._score_pulse = max(0.0, self._score_pulse-dt)
        self._level_message_left = max(0.0, self._level_message_left-dt)

    def draw(self, screen: pygame.Surface) -> None:
        if self.state in (GameState.LEVEL_RESULT, GameState.FINISHED):
            self.draw_results(screen)
            self.draw_result_actions(screen)
            return
        screen.fill(config.BG_COLOR)
        self.draw_playing(screen)
        self._draw_hud(screen)

        w, h = screen.get_size()
        if self.state is GameState.COUNTDOWN:
            draw_dim(screen, 120)
            draw_text(screen, str(self.countdown_number), h // 3, center=(w // 2, h // 2))
        elif self.state is GameState.PAUSED:
            draw_dim(screen, 170)
            draw_text(screen, "Montre ta main", h // 9, (255, 170, 0), center=(w // 2, h // 2))
        elif self._level_message_left > 0 and self.state is GameState.PLAYING:
            draw_text(screen, self._level_message, h // 28, (95, 240, 170), center=(w // 2, h // 5))
        self.draw_home_button(screen)

    def draw_results(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        screen.fill((17, 34, 63))
        panel = pygame.Rect(w//2-round(w*.34), round(h*.10), round(w*.68), round(h*.72))
        pygame.draw.rect(screen, (247, 250, 255), panel, border_radius=28)
        pygame.draw.rect(screen, (89, 158, 209), panel, width=3, border_radius=28)
        final = self.state is GameState.FINISHED
        title = ("Bravo, session réussie !" if self.session_success else "Fin de la session") if final else (
            "Niveau validé !" if self.level_passed else "On continue à s’entraîner !")
        draw_text(screen, title, max(28, h//13), (45, 94, 139), center=(w//2, panel.y+h//11))
        level_total = self.total_rounds if final else self.level_rounds_played
        successes = self.successful_rounds if final else self.level_successes
        errors = self.total_errors if final else self.level_errors
        rate = successes / max(1, level_total)
        rows = (
            f"Niveau : {self.current_difficulty.upper()}  ·  Manches : {level_total}/{level_total if final else self.level_round_target}",
            f"Réussites : {successes}  ·  Erreurs : {errors}  ·  Taux : {rate:.0%}",
            f"Score : {self.score} points  ·  Durée de jeu : {self.session_elapsed:.0f} s",
            f"Manches réussies : {self.successful_rounds}  ·  Niveau atteint : {self.highest_difficulty}",
            self.finish_reason if final else ("Tu as atteint l’objectif !" if self.level_passed
                                               else "Tu peux continuer à jouer pour t’améliorer."),
        )
        for i, row in enumerate(rows):
            draw_text(screen, row, max(17, h//31), (60, 83, 116),
                      center=(w//2, panel.y+h//4+i*h//12))

    def draw_result_actions(self, screen: pygame.Surface) -> None:
        labels = {
            "continue": ("REJOUER LA SESSION" if self.state is GameState.FINISHED else
                         "NIVEAU SUIVANT" if self.level_passed else "CONTINUER"),
            "retry": "REJOUER LE NIVEAU",
            "home": "ACCUEIL",
        }
        colors = {"continue": (54, 174, 132), "retry": (71, 139, 201), "home": (91, 107, 133)}
        for name, rect in self._result_buttons.items():
            pygame.draw.rect(screen, colors[name], rect, border_radius=15)
            draw_text(screen, labels[name], max(14, screen.get_height()//44), (255, 255, 255), center=rect.center)

    def _update_result_actions(self, dt: float) -> None:
        point = self._hand.index_tip if self._hand.detected else None
        for name, rect in self._result_buttons.items():
            if self._result_dwells[name].update(dt, point is not None and rect.collidepoint(point)):
                if name == "continue":
                    self.continue_after_level()
                elif name == "retry":
                    self.replay_level()
                else:
                    self.manager.change("menu")
                return

    def draw_home_button(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        rect = pygame.Rect(w-170, h-66, 150, 48)
        pygame.draw.rect(screen, (241, 248, 255), rect, border_radius=16)
        pygame.draw.rect(screen, (93, 150, 206), rect, width=2, border_radius=16)
        x, y = rect.x+25, rect.centery
        pygame.draw.polygon(screen, (47, 103, 161),
                            [(x-12, y-1), (x, y-13), (x+12, y-1)])
        pygame.draw.rect(screen, (47, 103, 161), (x-8, y-2, 16, 14), border_radius=2)
        draw_text(screen, "Accueil", h//34, (40, 78, 120), center=(rect.centerx+18, rect.centery))
        if self._home_dwell.progress > 0:
            width = round((rect.width-8)*self._home_dwell.progress)
            pygame.draw.rect(screen, (63, 193, 142), (rect.x+4, rect.bottom-5, max(1, width), 3), border_radius=2)

    # ---------- Interne ----------

    def _update_pause(self, dt: float) -> None:
        """Pause si la main est perdue trop longtemps ; reprise après un court délai."""
        hand = self._hand
        if self.state in (GameState.COUNTDOWN, GameState.PLAYING):
            if not hand.detected and hand.hand_lost_duration >= config.HAND_LOST_PAUSE_S:
                self._resume_state = self.state
                self.state = GameState.PAUSED
                self._present_time = 0.0
        elif self.state is GameState.PAUSED:
            if hand.detected:
                self._present_time += dt
                if self._present_time >= config.RESUME_GRACE_S:
                    self.state = self._resume_state
            else:
                self._present_time = 0.0

    def _record_session(self, completed: bool) -> None:
        if self._result_recorded or self.game_id is None or not self._session_started:
            return
        elapsed = max(0.0, self.session_elapsed)
        self._score_store.submit(self.game_id, int(self.score))
        self._results_store.record({
            "session_id": self._session_id,
            "game_id": self.game_id,
            "game_title": self.title,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "score": int(self.score),
            "completed": bool(completed),
            "successful": self.session_success,
            "duration_seconds": round(elapsed, 2),
            "initial_difficulty": self.initial_difficulty,
            "highest_difficulty": self.highest_difficulty,
            "successful_rounds": self.successful_rounds,
            "total_rounds": self.total_rounds,
            "total_errors": self.total_errors,
            "success_rate_percent": round(100*self.successful_rounds/max(1, self.total_rounds), 2),
            "current_difficulty": self.current_difficulty,
            "level_passed": self.level_passed,
            "finish_reason": self.finish_reason,
            "metrics": self.result_metrics(),
        })
        self._result_recorded = True

    def _draw_hud(self, screen: pygame.Surface) -> None:
        pulse = 1.0 + 0.28*max(0.0, self._score_pulse/0.38)
        draw_hud(screen, self.score, self.time_left, score_scale=pulse)
        w, h = screen.get_size()
        round_number = min(self.level_rounds_played+1, self.level_round_target)
        line = (f"NIVEAU {self.current_difficulty.upper()}  ·  MANCHE {round_number}/{self.level_round_target}"
                f"  ·  RÉUSSITES {self.level_successes}  ·  ERREURS {self.level_errors}")
        draw_text(screen, line, max(13, h//50), (221, 239, 255), center=(w//2, h//8))
        track = pygame.Rect(w//4, h//7, w//2, max(6, h//100))
        pygame.draw.rect(screen, (45, 67, 99), track, border_radius=6)
        fill = track.copy()
        fill.width = round(track.width*self.level_rounds_played/self.level_round_target)
        pygame.draw.rect(screen, (83, 213, 161), fill, border_radius=6)
