"""Metrics : FPS d'affichage, latence de capture, taux de détection -> CSV."""
from __future__ import annotations

import csv
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class MetricsSnapshot:
    fps: float
    latency_ms: float          # moyenne glissante
    detection_rate: float      # 0..1, fenêtre glissante
    total_detection_rate: float  # 0..1, depuis le démarrage
    total_samples: int


class Metrics:
    """on_sample() est appelé par le CaptureThread, tick() par la boucle Pygame."""

    def __init__(self, window: int = 120, log_interval: float = 1.0) -> None:
        self._lock = threading.Lock()
        self._latencies: deque[float] = deque(maxlen=window)
        self._detections: deque[bool] = deque(maxlen=window)
        self._total = 0
        self._total_detected = 0

        self._fps = 0.0
        self._log_interval = log_interval
        self._acc = 0.0
        self._rows: list[tuple[float, float, float, float]] = []
        self._start = time.perf_counter()
        self.overlay_visible = False  # basculé par F3

    # ---------- Entrées ----------

    def on_sample(self, latency_s: float, detected: bool) -> None:
        """Callback du CaptureThread (thread de capture)."""
        with self._lock:
            self._latencies.append(latency_s)
            self._detections.append(detected)
            self._total += 1
            self._total_detected += int(detected)

    def tick(self, dt: float) -> None:
        """Appelé une fois par frame d'affichage avec le dt réel."""
        if dt <= 0.0:
            return
        inst = 1.0 / dt
        self._fps = inst if self._fps == 0.0 else 0.9 * self._fps + 0.1 * inst

        self._acc += dt
        if self._acc >= self._log_interval:
            self._acc = 0.0
            snap = self.snapshot()
            elapsed = time.perf_counter() - self._start
            self._rows.append((elapsed, snap.fps, snap.latency_ms, snap.detection_rate))

    def toggle_overlay(self) -> None:
        self.overlay_visible = not self.overlay_visible

    # ---------- Sorties ----------

    def snapshot(self) -> MetricsSnapshot:
        with self._lock:
            n = len(self._latencies)
            latency_ms = (sum(self._latencies) / n * 1000.0) if n else 0.0
            window_rate = (sum(self._detections) / n) if n else 0.0
            total_rate = (self._total_detected / self._total) if self._total else 0.0
            total = self._total
        return MetricsSnapshot(self._fps, latency_ms, window_rate, total_rate, total)

    def overlay_lines(self) -> list[str]:
        """Texte du overlay debug (le dessin est fait par ui/, pas ici)."""
        s = self.snapshot()
        return [
            f"FPS: {s.fps:5.1f}",
            f"Latence capture: {s.latency_ms:5.1f} ms",
            f"Detection: {s.detection_rate * 100:5.1f} %",
        ]

    def export_csv(self, path: Path) -> None:
        """Une ligne par seconde + ligne de résumé finale (pour la section Tests et évaluation)."""
        path.parent.mkdir(parents=True, exist_ok=True)
        snap = self.snapshot()
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["time_s", "fps", "latency_ms", "detection_rate"])
            for t, fps, lat, rate in self._rows:
                writer.writerow([f"{t:.1f}", f"{fps:.1f}", f"{lat:.2f}", f"{rate:.3f}"])
            writer.writerow([])
            writer.writerow(["summary_total_samples", snap.total_samples])
            writer.writerow(["summary_detection_rate", f"{snap.total_detection_rate:.3f}"])
            if self._rows:
                avg_fps = sum(r[1] for r in self._rows) / len(self._rows)
                avg_lat = sum(r[2] for r in self._rows) / len(self._rows)
                writer.writerow(["summary_avg_fps", f"{avg_fps:.1f}"])
                writer.writerow(["summary_avg_latency_ms", f"{avg_lat:.2f}"])