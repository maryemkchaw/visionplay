"""App : boucle principale unique (Pygame) + câblage vision/scènes/effets."""
from __future__ import annotations

from pathlib import Path

import pygame

import config
from core.audio import AudioManager
from core.cursor import draw_cursor
from core.events import EventBus
from core.metrics import Metrics
from core.scene_manager import SceneManager
from core.settings import Settings
from games.colors_game import ColorsGame
from games.demo_game import DemoGame
from scenes.calibration_scene import CalibrationScene
from scenes.difficulty_select_scene import DifficultySelectScene
from scenes.menu_scene import MenuScene
from ui.effects import ParticleSystem
from ui.overlay import draw_text
from vision.camera import Camera
from vision.capture_thread import CaptureThread
from vision.gestures import PinchDetector
from vision.hand_tracker import HandTracker

METRICS_CSV = Path("metrics.csv")


class App:
    def __init__(self) -> None:
        pygame.mixer.pre_init(config.AUDIO_SAMPLE_RATE, -16, 2, 512)  # avant init()
        pygame.init()
        self.settings = Settings.load()
        if not Settings.exists():
            self.settings.save()
        self.metrics = Metrics()

        self.screen = pygame.display.set_mode((config.SCREEN_W, config.SCREEN_H))
        pygame.display.set_caption("VisionPlay")
        self.clock = pygame.time.Clock()

        # Services partagés : le bus relie les jeux au son et aux effets
        self.bus = EventBus()
        self.audio = AudioManager(self.settings, self.bus)
        self.effects = ParticleSystem(self.settings, self.bus)

        self.capture = CaptureThread(
            Camera(config.CAM_INDEX, config.CAM_W, config.CAM_H),
            HandTracker(max_hands=2 if self.settings.two_hands else 1),
            self.settings.zone(),
            config.SCREEN_W,
            config.SCREEN_H,
            PinchDetector(self.settings.pinch_on, self.settings.pinch_off),
            on_sample=self.metrics.on_sample,
        )

        self.manager = SceneManager(self.bus)
        self.manager.register("menu", lambda: MenuScene(self.settings, self.manager))
        self.manager.register("demo", lambda: DemoGame(self.settings, self.manager))
        self.manager.register("colors", lambda: ColorsGame(self.settings, self.manager))
        self.manager.register("difficulty_select", lambda: DifficultySelectScene(self.settings, self.manager))
        self.manager.register(
            "calibration",
            lambda: CalibrationScene(self.settings, self.manager, self._apply_calibration),
        )
        self.manager.change("menu" if self.settings.calibrated else "calibration")
        self.manager.apply_pending()

        self._running = True

    # ---------- Boucle principale ----------

    def run(self) -> None:
        self.capture.start()
        try:
            while self._running:
                raw_dt = self.clock.tick(config.FPS) / 1000.0
                dt = min(raw_dt, config.MAX_DT)
                self.metrics.tick(raw_dt)

                self._handle_events()
                hand = self.capture.latest()

                self.manager.handle_hand(hand)
                self.manager.update(dt)
                self.effects.update(dt)
                self.manager.apply_pending()

                self.manager.draw(self.screen)
                self.effects.draw(self.screen)
                draw_cursor(self.screen, hand)
                self._draw_debug()
                pygame.display.flip()

                if self.capture.error:
                    raise self.capture.error
        finally:
            self.capture.stop()
            self.metrics.export_csv(METRICS_CSV)
            pygame.quit()

    # ---------- Callbacks ----------

    def _apply_calibration(self, pinch_on: float, pinch_off: float) -> None:
        self.capture.set_pinch_thresholds(pinch_on, pinch_off)

    # ---------- Interne ----------

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.manager.current_name == "menu":
                        self._running = False
                    else:
                        self.manager.change("menu")
                elif event.key == pygame.K_F3:
                    self.metrics.toggle_overlay()
                elif event.key == pygame.K_c and self.manager.current_name == "menu":
                    self.manager.change("calibration")

    def _draw_debug(self) -> None:
        if not self.metrics.overlay_visible:
            return
        h = self.screen.get_height()
        y = h - h // 6
        for line in self.metrics.overlay_lines():
            draw_text(self.screen, line, h // 30, (200, 255, 200), topleft=(10, y))
            y += h // 28