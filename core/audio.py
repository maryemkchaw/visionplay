"""AudioManager : sons synthétisés (aucun fichier audio requis)."""
from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
import pygame

import config
from core.events import EventBus, Events
from core.settings import Settings

Note = Tuple[float, float, Optional[float]]  # (fréquence Hz, durée s, fréquence finale)

# Une recette = une suite de notes. La clé est le nom d'événement du bus.
RECIPES: Dict[str, List[Note]] = {
    Events.HIT: [(660.0, 0.06, None), (880.0, 0.09, None)],
    Events.MISS: [(220.0, 0.18, 150.0)],
    Events.SELECT: [(520.0, 0.06, None)],
    Events.COUNTDOWN_TICK: [(440.0, 0.10, None)],
    Events.GO: [(660.0, 0.08, None), (990.0, 0.22, None)],
    Events.FINISHED: [(523.0, 0.12, None), (659.0, 0.12, None),
                      (784.0, 0.12, None), (1047.0, 0.28, None)],
}


def synth_tone(
    freq_hz: float,
    duration_s: float,
    sample_rate: int = config.AUDIO_SAMPLE_RATE,
    freq_end_hz: Optional[float] = None,
) -> np.ndarray:
    """Sinusoïde mono float32 dans [-1, 1], avec attaque courte et fondu de fin."""
    if duration_s <= 0.0:
        raise ValueError("duration_s must be positive.")
    n = int(sample_rate * duration_s)
    t = np.arange(n) / sample_rate
    freqs = np.linspace(freq_hz, freq_hz if freq_end_hz is None else freq_end_hz, n)
    phase = 2.0 * np.pi * np.cumsum(freqs) / sample_rate
    attack = np.minimum(1.0, t / 0.005)
    decay = (1.0 - t / duration_s) ** 1.5  # tend vers 0 : pas de « clic » final
    return (np.sin(phase) * attack * decay).astype(np.float32)


def build_samples(notes: List[Note], sample_rate: int) -> np.ndarray:
    return np.concatenate([synth_tone(f, d, sample_rate, fe) for f, d, fe in notes])


class AudioManager:
    """Joue un son par événement du bus. Désactivé proprement sans carte son."""

    def __init__(self, settings: Settings, bus: Optional[EventBus] = None) -> None:
        self._settings = settings
        self._sounds: Dict[str, pygame.mixer.Sound] = {}
        self._available = self._init_mixer()
        if self._available:
            self._build_sounds()
        if bus is not None:
            for name in RECIPES:
                bus.subscribe(name, self._make_handler(name))

    @property
    def available(self) -> bool:
        return self._available

    def play(self, name: str) -> None:
        """Respecte settings.sound_on et settings.volume (lus à chaque appel)."""
        if not self._available or not self._settings.sound_on:
            return
        sound = self._sounds.get(name)
        if sound is None:
            return
        sound.set_volume(self._settings.volume)
        sound.play()

    # ---------- Interne ----------

    def _make_handler(self, name: str) -> Callable[..., None]:
        def handler(**_: object) -> None:
            self.play(name)

        return handler

    @staticmethod
    def _init_mixer() -> bool:
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(config.AUDIO_SAMPLE_RATE, -16, 2, 512)
            init = pygame.mixer.get_init()
            return init is not None and init[1] == -16  # 16 bits signés attendus
        except pygame.error:
            return False

    def _build_sounds(self) -> None:
        freq, _, channels = pygame.mixer.get_init()
        try:
            for name, notes in RECIPES.items():
                pcm = (build_samples(notes, freq) * 32767 * 0.6).astype(np.int16)
                data = pcm if channels == 1 else np.column_stack([pcm] * channels)
                self._sounds[name] = pygame.sndarray.make_sound(np.ascontiguousarray(data))
        except (pygame.error, ValueError):
            self._sounds.clear()
            self._available = False