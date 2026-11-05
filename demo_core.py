"""Démo core : Settings + Metrics + CaptureThread (overlay F3, export CSV)."""
from pathlib import Path

import pygame

import config
from core.metrics import Metrics
from core.settings import Settings
from vision.camera import Camera
from vision.capture_thread import CaptureThread
from vision.gestures import PinchDetector
from vision.hand_tracker import HandTracker


def main() -> None:
    settings = Settings.load()
    if not Settings.exists():
        settings.save()  # crée storage/profile.json au premier lancement
    metrics = Metrics()

    pygame.init()
    screen = pygame.display.set_mode((config.SCREEN_W, config.SCREEN_H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 32)

    capture = CaptureThread(
        Camera(config.CAM_INDEX, config.CAM_W, config.CAM_H),
        HandTracker(max_hands=2 if settings.two_hands else 1),
        settings.zone(),
        config.SCREEN_W, config.SCREEN_H,
        PinchDetector(settings.pinch_on, settings.pinch_off),
        on_sample=metrics.on_sample,
    )
    capture.start()

    running = True
    try:
        while running:
            dt = clock.tick(config.FPS) / 1000.0
            metrics.tick(dt)

            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE:
                        running = False
                    elif e.key == pygame.K_F3:
                        metrics.toggle_overlay()

            hand = capture.latest()
            screen.fill((20, 20, 30))
            if hand.detected:
                color = (255, 80, 80) if hand.is_pinching else (80, 255, 120)
                pygame.draw.circle(screen, color, hand.index_tip, 16)
            else:
                msg = font.render("Montre ta main", True, (255, 170, 0))
                screen.blit(msg, (20, 60))

            if metrics.overlay_visible:
                for i, line in enumerate(metrics.overlay_lines()):
                    screen.blit(font.render(line, True, (255, 255, 255)), (20, 100 + 30 * i))
            else:
                screen.blit(font.render("F3 : métriques", True, (120, 120, 120)), (20, 20))

            pygame.display.flip()
            if capture.error:
                raise capture.error
    finally:
        capture.stop()
        metrics.export_csv(Path("metrics.csv"))
        pygame.quit()


if __name__ == "__main__":
    main()