"""Menu provisoire : un bouton à sélectionner par dwell (valide DwellTimer)."""
from __future__ import annotations

import pygame

import config
from core.dwell import DwellTimer
from core.events import Events
from core.scene import Scene
from ui.effects import draw_progress_ring
from ui.overlay import draw_text
from vision.hand_state import HandState


class MenuScene(Scene):
    def __init__(self, settings, manager) -> None:
        super().__init__(settings, manager)
        self._hand: HandState = HandState.empty()
        self._button = pygame.Rect(0, 0, config.SCREEN_W // 4, config.SCREEN_H // 7)
        self._button.center = (config.SCREEN_W // 2, int(config.SCREEN_H * 0.65))
        self._dwell = DwellTimer(settings.dwell_time)

    def handle_hand(self, hand: HandState) -> None:
        self._hand = hand

    def update(self, dt: float) -> None:
        tip = self._hand.index_tip if self._hand.detected else None
        over = tip is not None and self._button.collidepoint(tip)
        if self._dwell.update(dt, over):
            self.bus.emit(Events.SELECT)
            self.manager.change("colors")

    def draw(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        screen.fill(config.BG_COLOR)
        draw_text(screen, "VisionPlay (menu provisoire)", h // 10, center=(w // 2, h // 3))

        progress = self._dwell.progress
        shade = int(70 + 100 * progress)
        pygame.draw.rect(screen, (40, shade, 90), self._button, border_radius=h // 40)
        draw_text(screen, "Jouer", h // 12, center=self._button.center)
        draw_text(screen, "Maintiens ton index sur le bouton  |  C : calibrer  |  Échap : quitter",
                  h // 30, (160, 160, 160), center=(w // 2, h - h // 12))

        tip = self._hand.index_tip
        if self._hand.detected and tip is not None:
            draw_progress_ring(screen, tip, config.DWELL_RING_RADIUS, progress)