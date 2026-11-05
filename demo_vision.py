"""Démo : curseur lissé + zone active + flash au pinch_started."""
import pygame

import config
from vision.active_zone import ActiveZone
from vision.camera import Camera
from vision.capture_thread import CaptureThread
from vision.gestures import PinchDetector
from vision.hand_tracker import HandTracker


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((config.SCREEN_W, config.SCREEN_H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 36)

    capture = CaptureThread(
        Camera(config.CAM_INDEX, config.CAM_W, config.CAM_H),
        HandTracker(max_hands=1),
        ActiveZone(),
        config.SCREEN_W,
        config.SCREEN_H,
        PinchDetector(),
    )
    capture.start()

    flash, pinch_count, running = 0.0, 0, True
    try:
        while running:
            dt = clock.tick(config.FPS) / 1000.0
            for e in pygame.event.get():
                if e.type == pygame.QUIT or (
                    e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE
                ):
                    running = False

            hand = capture.latest()
            if hand.pinch_started:
                pinch_count += 1
                flash = 0.25
            flash = max(0.0, flash - dt)

            screen.fill((255, 255, 255) if flash > 0 else (20, 20, 30))
            if hand.detected:
                color = (255, 80, 80) if hand.is_pinching else (80, 255, 120)
                pygame.draw.circle(screen, color, hand.index_tip, 16)
                pygame.draw.circle(screen, (80, 160, 255), hand.thumb_tip, 10)
            else:
                msg = font.render(
                    f"Montre ta main ({hand.hand_lost_duration:.1f}s)", True, (255, 170, 0)
                )
                screen.blit(msg, (20, 60))

            info = font.render(
                f"pinch_started: {pinch_count} | pinching: {hand.is_pinching}",
                True,
                (200, 200, 200),
            )
            screen.blit(info, (20, 20))
            pygame.display.flip()

            if capture.error:
                raise capture.error
    finally:
        capture.stop()
        pygame.quit()


if __name__ == "__main__":
    main()