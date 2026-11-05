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
from enum import Enum, auto
from typing import TYPE_CHECKING

import pygame

import config
from core.events import Events
from core.scene import Scene
from ui.overlay import draw_dim, draw_text
from vision.hand_state import HandState

if TYPE_CHECKING:
    from core.scene_manager import SceneManager
    from core.settings import Settings


class GameState(Enum):
    COUNTDOWN = auto()
    PLAYING = auto()
    PAUSED = auto()
    FINISHED = auto()


class BaseGame(Scene):
    title: str = "Game"
    duration_s: float = config.DEFAULT_GAME_DURATION_S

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

    # ---------- Hooks pour les jeux ----------

    def handle_playing(self, hand: HandState) -> None:
        """Appelé uniquement à l'état PLAYING."""

    def update_playing(self, dt: float) -> None:
        """Logique du jeu, appelée uniquement à l'état PLAYING (dt en secondes)."""

    def draw_playing(self, screen: pygame.Surface) -> None:
        """Rendu du monde du jeu (fond déjà effacé)."""

    def on_finished(self) -> None:
        """Appelé une fois à la fin de la partie."""

    # ---------- API pour les jeux ----------

    def add_score(self, points: int = 1) -> None:
        self.score += points

    @property
    def countdown_number(self) -> int:
        return max(1, math.ceil(self._countdown_left / config.COUNTDOWN_STEP_S))

    # ---------- Scene ----------

    def handle_hand(self, hand: HandState) -> None:
        self._hand = hand
        if self.state is GameState.PLAYING:
            self.handle_playing(hand)

    def update(self, dt: float) -> None:
        self._update_pause(dt)

        if self.state is GameState.COUNTDOWN:
            self._countdown_left -= dt
            if self._countdown_left <= 0.0:
                self.state = GameState.PLAYING
                self.bus.emit(Events.GO)
            elif self.countdown_number != self._last_count:
                self._last_count = self.countdown_number
                self.bus.emit(Events.COUNTDOWN_TICK)
        elif self.state is GameState.PLAYING:
            self.time_left -= dt
            self.update_playing(dt)
            if self.time_left <= 0.0:
                self.time_left = 0.0
                self.state = GameState.FINISHED
                self.bus.emit(Events.FINISHED)
                self.on_finished()

    def draw(self, screen: pygame.Surface) -> None:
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
        elif self.state is GameState.FINISHED:
            draw_dim(screen, 170)
            draw_text(screen, "Terminé !", h // 8, center=(w // 2, h // 2 - h // 12))
            draw_text(screen, f"Score : {self.score}", h // 10, (255, 220, 80),
                      center=(w // 2, h // 2 + h // 12))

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

    def _draw_hud(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        size = h // 14
        margin = w // 64
        draw_text(screen, f"Score : {self.score}", size, topleft=(margin, margin))
        draw_text(screen, f"{math.ceil(self.time_left)} s", size, topright=(w - margin, margin))