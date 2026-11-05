"""Jeu de démo jetable : valide BaseGame, EventBus, particules et Pulse."""
from __future__ import annotations

import math

import pygame

import config
from core.events import Events
from games.base_game import BaseGame
from ui.effects import Pulse
from vision.hand_state import HandState


class DemoGame(BaseGame):
    title = "Démo"
    duration_s = 15.0
    BALL_RADIUS = 40
    BALL_COLOR = (80, 160, 255)

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._x = 200.0
        self._dir = 1.0
        self._pulse = Pulse()

    @property
    def _radius(self) -> float:
        return self.BALL_RADIUS * self.settings.object_scale

    def _ball_pos(self) -> tuple[float, float]:
        return self._x, config.SCREEN_H / 2

    def handle_playing(self, hand: HandState) -> None:
        if not hand.pinch_started or hand.index_tip is None:
            return
        bx, by = self._ball_pos()
        if math.hypot(hand.index_tip[0] - bx, hand.index_tip[1] - by) <= self._radius:
            self.add_score(1)
            self._pulse.trigger(self.settings.calm_mode)
            self.bus.emit(Events.HIT, pos=(int(bx), int(by)), color=self.BALL_COLOR)
        else:
            self.bus.emit(Events.MISS)

    def update_playing(self, dt: float) -> None:
        self._pulse.update(dt)
        self._x += self._dir * 400.0 * self.settings.speed_factor * dt
        if self._x < 50 or self._x > 1230:
            self._dir = -self._dir
            self._x = max(50.0, min(1230.0, self._x))

    def draw_playing(self, screen: pygame.Surface) -> None:
        bx, by = self._ball_pos()
        pygame.draw.circle(screen, self.BALL_COLOR, (int(bx), int(by)),
                           int(self._radius * self._pulse.scale))