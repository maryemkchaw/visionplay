"""CaptureThread : capture + MediaPipe + post-traitement dans un thread dédié."""
from __future__ import annotations

import threading
import time
from dataclasses import replace
from typing import Callable, Optional

from vision.active_zone import ActiveZone
from vision.camera import Camera
from vision.gestures import PinchDetector
from vision.hand_state import HandState
from vision.hand_tracker import HandTracker
from vision.smoothing import EmaFilter2D

# Callback optionnel pour Metrics : (latence_s, main_detectée)
SampleCallback = Callable[[float, bool], None]


class CaptureThread(threading.Thread):
    """Produit des HandState en pixels écran ; la boucle Pygame appelle latest().

    Pipeline : frame miroir -> landmarks normalisés -> zone active (0-1)
               -> pixels écran -> lissage EMA.

    Le thread possède la caméra et le tracker : il les libère à son arrêt.
    """

    def __init__(
        self,
        camera: Camera,
        tracker: HandTracker,
        zone: ActiveZone,
        screen_w: int,
        screen_h: int,
        pinch_detector: Optional[PinchDetector] = None,
        ema_alpha: float = 0.4,
        on_sample: Optional[SampleCallback] = None,
    ) -> None:
        super().__init__(name="CaptureThread", daemon=True)
        self._camera = camera
        self._tracker = tracker
        self._screen_w = screen_w
        self._screen_h = screen_h
        self._on_sample = on_sample

        # Paramètres modifiables à chaud (Settings / calibration)
        self._cfg_lock = threading.Lock()
        self._zone = zone
        self._pinch = pinch_detector or PinchDetector()
        self._ema_index = EmaFilter2D(ema_alpha)
        self._ema_thumb = EmaFilter2D(ema_alpha)

        # Dernier état publié
        self._lock = threading.Lock()
        self._latest: HandState = HandState.empty()
        self._pending_started = False
        self._pending_released = False
        self._last_seen = time.perf_counter()

        self._stop_event = threading.Event()
        self.error: Optional[BaseException] = None

    # ---------- API pour la boucle principale ----------

    def latest(self) -> HandState:
        """Dernier HandState (thread-safe).

        Les fronts pinch_started / pinch_released sont accumulés depuis le
        dernier appel puis remis à zéro : un événement n'est vu qu'une fois,
        même si l'affichage (60 FPS) est plus rapide ou plus lent que la capture.
        hand_lost_duration est calculé à l'appel, donc il continue de croître
        même si la caméra se bloque.
        """
        with self._lock:
            state = self._latest
            started, released = self._pending_started, self._pending_released
            self._pending_started = False
            self._pending_released = False
            last_seen = self._last_seen

        lost = 0.0 if state.detected else time.perf_counter() - last_seen
        return replace(
            state,
            pinch_started=started,
            pinch_released=released,
            hand_lost_duration=lost,
        )

    def set_zone(self, zone: ActiveZone) -> None:
        with self._cfg_lock:
            self._zone = zone

    def set_pinch_thresholds(self, pinch_on: float, pinch_off: float) -> None:
        with self._cfg_lock:
            self._pinch.set_thresholds(pinch_on, pinch_off)

    def set_smoothing(self, alpha: float) -> None:
        with self._cfg_lock:
            self._ema_index.alpha = alpha
            self._ema_thumb.alpha = alpha

    def stop(self, timeout: float = 2.0) -> None:
        """Arrêt propre : signale puis attend la fin du thread."""
        self._stop_event.set()
        if self.is_alive():
            self.join(timeout)

    # ---------- Thread ----------

    def run(self) -> None:
        try:
            while not self._stop_event.is_set():
                frame = self._camera.read()
                if frame is None:
                    time.sleep(0.01)  # évite une boucle folle si la webcam échoue
                    continue

                t0 = time.perf_counter()
                h, w = frame.shape[:2]
                raw = self._tracker.update(frame, w, h)  # pixels caméra
                state = self._build_state(raw, w, h)
                latency = time.perf_counter() - t0

                now = time.perf_counter()
                with self._lock:
                    self._latest = state
                    self._pending_started |= state.pinch_started
                    self._pending_released |= state.pinch_released
                    if state.detected:
                        self._last_seen = now

                if self._on_sample is not None:
                    self._on_sample(latency, state.detected)
        except BaseException as exc:  # noqa: BLE001 - exposé via self.error
            self.error = exc
        finally:
            self._tracker.close()
            self._camera.release()

    # ---------- Interne ----------

    def _build_state(self, raw: HandState, cam_w: int, cam_h: int) -> HandState:
        with self._cfg_lock:
            if not raw.detected or raw.index_tip is None or raw.thumb_tip is None:
                self._ema_index.reset()
                self._ema_thumb.reset()
                res = self._pinch.update(None)
                return replace(HandState.empty(), pinch_released=res.released)

            res = self._pinch.update(raw.pinch_distance)
            zone = self._zone
            index = self._to_screen(raw.index_tip, cam_w, cam_h, zone, self._ema_index)
            thumb = self._to_screen(raw.thumb_tip, cam_w, cam_h, zone, self._ema_thumb)

        return HandState(
            detected=True,
            index_tip=index,
            thumb_tip=thumb,
            pinch_distance=raw.pinch_distance,
            is_pinching=res.is_pinching,
            pinch_started=res.started,
            pinch_released=res.released,
            handedness=raw.handedness,
        )

    def _to_screen(
        self,
        cam_px: tuple[int, int],
        cam_w: int,
        cam_h: int,
        zone: ActiveZone,
        ema: EmaFilter2D,
    ) -> tuple[int, int]:
        sx, sy = zone.to_screen(
            cam_px[0] / cam_w, cam_px[1] / cam_h, self._screen_w, self._screen_h
        )
        fx, fy = ema.update((sx, sy))
        return round(fx), round(fy)