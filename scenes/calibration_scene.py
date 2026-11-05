"""CalibrationScene : 3 cycles ouvert/pincé -> seuils pinch_on / pinch_off."""
from __future__ import annotations

import statistics
from enum import Enum, auto
from typing import TYPE_CHECKING, Callable, List, Optional

import pygame

import config
from core.scene import Scene
from ui.overlay import draw_text
from vision.gestures import thresholds_from_calibration
from vision.hand_state import HandState

if TYPE_CHECKING:
    from core.scene_manager import SceneManager
    from core.settings import Settings

CalibrationCallback = Callable[[float, float], None]


class CalibPhase(Enum):
    OPEN = auto()    # pouce et index écartés
    CLOSE = auto()   # pouce et index collés
    DONE = auto()


class CalibrationScene(Scene):
    def __init__(
        self,
        settings: "Settings",
        manager: "SceneManager",
        on_calibrated: Optional[CalibrationCallback] = None,
    ) -> None:
        super().__init__(settings, manager)
        self._on_calibrated = on_calibrated
        self._hand: HandState = HandState.empty()
        self._reset_all()
        self._done_timer = 0.0
        self._menu_requested = False

    # ---------- Lecture seule (tests / UI) ----------

    @property
    def phase(self) -> CalibPhase:
        return self._phase

    @property
    def round_index(self) -> int:
        return self._round

    @property
    def message(self) -> str:
        return self._message

    # ---------- Scene ----------

    def handle_hand(self, hand: HandState) -> None:
        self._hand = hand

    def update(self, dt: float) -> None:
        if self._phase is CalibPhase.DONE:
            if not self._menu_requested:
                self._done_timer += dt
            if self._done_timer >= config.CALIB_DONE_S and not self._menu_requested:
                self.manager.change("menu")
                self._menu_requested = True
            return

        d = self._hand.pinch_distance if self._hand.detected else None
        if d is None:
            self._reset_hold()
            self._message = "Montre ta main"
            return
        if self._message == "Montre ta main":
            self._message = ""
        if not self._is_plausible(d):
            self._reset_hold()
            return

        self._message = ""
        self._samples.append(d)
        self._hold += dt
        if max(self._samples) - min(self._samples) > config.CALIB_STABLE_TOL:
            self._samples = [d]  # main en mouvement : on repart de zéro
            self._hold = 0.0
        elif self._hold >= config.CALIB_HOLD_S:
            self._record(statistics.median(self._samples))

    def draw(self, screen: pygame.Surface) -> None:
        w, h = screen.get_size()
        screen.fill(config.BG_COLOR)
        draw_text(screen, "Calibration", h // 10, center=(w // 2, h // 8))

        if self._phase is CalibPhase.DONE:
            draw_text(screen, "C'est prêt !", h // 8, (120, 255, 140), center=(w // 2, h // 2))
            return

        if self._phase is CalibPhase.OPEN:
            title, hint = "Ouvre ta main", "Écarte bien le pouce et l'index"
        else:
            title, hint = "Pince !", "Touche ton pouce avec ton index"
        draw_text(screen, title, h // 6, (255, 220, 80), center=(w // 2, h // 2 - h // 10))
        draw_text(screen, hint, h // 16, (200, 200, 200), center=(w // 2, h // 2 + h // 20))

        # Barre de maintien
        bar_w, bar_h = w // 3, h // 30
        x, y = (w - bar_w) // 2, h // 2 + h // 6
        pygame.draw.rect(screen, (60, 60, 80), (x, y, bar_w, bar_h), border_radius=bar_h // 2)
        fill = int(bar_w * min(1.0, self._hold / config.CALIB_HOLD_S))
        if fill > 0:
            pygame.draw.rect(screen, (80, 255, 120), (x, y, fill, bar_h), border_radius=bar_h // 2)

        # Cycles terminés
        draw_text(screen, f"Cycle {min(self._round + 1, config.CALIB_ROUNDS)} / {config.CALIB_ROUNDS}",
                  h // 18, (180, 180, 180), center=(w // 2, h - h // 5))
        if self._message:
            draw_text(screen, self._message, h // 16, (255, 170, 0), center=(w // 2, h - h // 10))

    # ---------- Interne ----------

    def _is_plausible(self, d: float) -> bool:
        """Garde-fous : empêche d'enregistrer la mauvaise position."""
        if self._phase is CalibPhase.OPEN:
            return d >= config.CALIB_OPEN_MIN
        return d <= self._opens[-1] * config.CALIB_CLOSE_RATIO

    def _record(self, value: float) -> None:
        self._reset_hold()
        if self._phase is CalibPhase.OPEN:
            self._opens.append(value)
            self._phase = CalibPhase.CLOSE
            return
        self._closes.append(value)
        self._round += 1
        if self._round < config.CALIB_ROUNDS:
            self._phase = CalibPhase.OPEN
        else:
            self._finish()

    def _finish(self) -> None:
        d_max = statistics.mean(self._opens)
        d_min = statistics.mean(self._closes)
        if d_max - d_min < config.CALIB_MIN_SPAN:
            self._reset_all()
            self._message = "Écart trop petit, on recommence"
            return
        pinch_on, pinch_off = thresholds_from_calibration(d_min, d_max)
        self.settings.apply_calibration(pinch_on, pinch_off)  # sauvegarde profile.json
        if self._on_calibrated is not None:
            self._on_calibrated(pinch_on, pinch_off)
        self._phase = CalibPhase.DONE
        self._done_timer = 0.0
        self._menu_requested = False

    def _reset_hold(self) -> None:
        self._samples: List[float] = []
        self._hold = 0.0

    def _reset_all(self) -> None:
        self._phase = CalibPhase.OPEN
        self._round = 0
        self._opens: List[float] = []
        self._closes: List[float] = []
        self._message = ""
        self._reset_hold()