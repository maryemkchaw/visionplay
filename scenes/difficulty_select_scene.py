"""Shared, hand-controlled difficulty selection shown before every game."""
from __future__ import annotations

import pygame

import config
from core.dwell import DwellTimer
from core.scene import Scene
from ui.overlay import draw_text
from vision.hand_state import HandState


LEVELS = (
    ("easy", "FACILE", "Grandes cibles · rythme doux", (75, 190, 137), "★"),
    ("medium", "MOYEN", "Un défi équilibré", (67, 145, 220), "★★"),
    ("hard", "DIFFICILE", "Petites cibles · rapide", (222, 105, 116), "★★★"),
)


class DifficultySelectScene(Scene):
    def __init__(self, settings, manager) -> None:
        super().__init__(settings, manager)
        self.game_id = getattr(manager, "selection_game", "stars")
        self._hand = HandState.empty()
        preferred = getattr(manager, "selection_difficulty", None) or settings.difficulty_level
        self.selected = preferred if preferred in {x[0] for x in LEVELS} else "medium"
        self._cards: dict[str, pygame.Rect] = {}
        self._dwells = {key: DwellTimer(settings.dwell_time, grace=0.0) for key, *_ in LEVELS}
        self._start = pygame.Rect(0, 0, 300, 64)
        self._start_dwell = DwellTimer(settings.dwell_time, grace=0.0)
        self._back = pygame.Rect(28, 24, 150, 48)
        self._back_dwell = DwellTimer(settings.dwell_time, grace=0.0)
        self._layout(config.SCREEN_W, config.SCREEN_H)

    def _layout(self, w: int, h: int) -> None:
        gap = max(18, w // 40)
        card_w = min(320, (w - 100 - 2 * gap) // 3)
        card_h = min(290, round(h * .42))
        left = (w - (3 * card_w + 2 * gap)) // 2
        top = round(h * .30)
        self._cards = {key: pygame.Rect(left + i * (card_w + gap), top, card_w, card_h)
                       for i, (key, *_rest) in enumerate(LEVELS)}
        self._start = pygame.Rect(0, round(h * .79), min(330, w - 60), 62)
        self._start.centerx = w // 2
        self._back = pygame.Rect(28, 24, 150, 48)

    def handle_hand(self, hand: HandState) -> None:
        self._hand = hand

    def update(self, dt: float) -> None:
        point = self._hand.index_tip if self._hand.detected else None
        if self._back_dwell.update(dt, point is not None and self._back.collidepoint(point)):
            self.manager.change("menu")
            return
        for key, rect in self._cards.items():
            if self._dwells[key].update(dt, point is not None and rect.collidepoint(point)):
                self.selected = key
        if self._start_dwell.update(dt, point is not None and self._start.collidepoint(point)):
            self.settings.difficulty_level = self.selected
            self.settings.save()
            self.manager.selection_difficulty = None
            self.manager.change(self.game_id)

    def draw(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        self._layout(w, h)
        screen.fill((15, 29, 56))
        draw_text(screen, "Choisis ton niveau", max(32, h // 12), (248, 251, 255), center=(w // 2, h // 8))
        draw_text(screen, "Tu pourras progresser automatiquement pendant la partie", max(16, h // 36),
                  (183, 202, 229), center=(w // 2, h // 5))
        for key, title, description, color, icon in LEVELS:
            rect = self._cards[key]
            active = self.selected == key
            pygame.draw.rect(screen, (35, 56, 91) if active else (25, 43, 73), rect, border_radius=24)
            pygame.draw.rect(screen, color if active else (63, 83, 116), rect, 4 if active else 2, border_radius=24)
            draw_text(screen, icon, h // 10, color, center=(rect.centerx, rect.y + 72))
            draw_text(screen, title, h // 24, color, center=(rect.centerx, rect.y + 150))
            draw_text(screen, description, max(14, h // 43), (219, 229, 244), center=(rect.centerx, rect.y + 204))
        pygame.draw.rect(screen, (55, 177, 131), self._start, border_radius=18)
        draw_text(screen, "COMMENCER LA PARTIE", max(17, h // 36), (255, 255, 255), center=self._start.center)
        pygame.draw.rect(screen, (40, 62, 96), self._back, border_radius=14)
        draw_text(screen, "RETOUR", max(14, h // 43), (233, 241, 255), center=self._back.center)
        if self._hand.detected and self._hand.index_tip:
            pygame.draw.circle(screen, (80, 226, 160), self._hand.index_tip, 12, 3)
