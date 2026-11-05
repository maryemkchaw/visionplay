"""Tests audio : synthèse pure + règles on/off et volume (sans carte son)."""
import os

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")  # avant l'import de pygame

import pytest

from core.audio import AudioManager, synth_tone
from core.events import EventBus, Events
from core.settings import Settings


class _FakeSound:
    def __init__(self) -> None:
        self.played = 0
        self.volume = None

    def set_volume(self, v: float) -> None:
        self.volume = v

    def play(self) -> None:
        self.played += 1


def _audio(settings: Settings):
    bus = EventBus()
    audio = AudioManager(settings, bus)
    fake = _FakeSound()
    audio._available = True          # indépendant de la présence d'une carte son
    audio._sounds[Events.HIT] = fake
    return bus, fake


def test_synth_length_and_range() -> None:
    samples = synth_tone(440.0, 0.1, sample_rate=44100)
    assert len(samples) == 4410
    assert abs(samples).max() <= 1.0


def test_synth_ends_silent() -> None:
    assert abs(synth_tone(440.0, 0.1, freq_end_hz=880.0)[-1]) < 0.01


def test_synth_rejects_bad_duration() -> None:
    with pytest.raises(ValueError):
        synth_tone(440.0, 0.0)


def test_sound_off_plays_nothing() -> None:
    bus, fake = _audio(Settings(sound_on=False))
    bus.emit(Events.HIT, pos=(0, 0))
    assert fake.played == 0


def test_event_plays_sound_with_volume() -> None:
    bus, fake = _audio(Settings(volume=0.5))
    bus.emit(Events.HIT, pos=(0, 0))
    assert fake.played == 1
    assert fake.volume == 0.5