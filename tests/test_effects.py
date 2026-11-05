"""Tests des particules et du Pulse (sans fenêtre Pygame)."""
import random

import pytest

import config
from core.events import EventBus, Events
from core.settings import Settings
from ui.effects import ParticleSystem, Pulse


def _system(calm: bool = False, bus=None) -> ParticleSystem:
    return ParticleSystem(Settings(calm_mode=calm), bus, random.Random(0))


def test_hit_event_spawns_particles() -> None:
    bus = EventBus()
    system = _system(bus=bus)
    bus.emit(Events.HIT, pos=(100, 100), color=(255, 0, 0))
    assert system.count == config.PARTICLE_COUNT


def test_particles_expire() -> None:
    system = _system()
    system.burst((0, 0))
    system.update(2.0)  # plus long que la durée de vie maximale
    assert system.count == 0


def test_calm_mode_reduces_particles() -> None:
    normal, calm = _system(False), _system(True)
    normal.burst((0, 0))
    calm.burst((0, 0))
    assert 0 <= calm.count < normal.count


def test_particle_cap() -> None:
    system = _system()
    for _ in range(100):
        system.burst((0, 0))
    assert system.count <= config.PARTICLE_MAX


def test_pulse_curve() -> None:
    p = Pulse(duration=0.2, amplitude=0.3)
    assert p.scale == 1.0
    p.trigger()
    p.update(0.1)                    # milieu : maximum
    assert p.scale == pytest.approx(1.3)
    p.update(0.1)                    # fin : retour à 1.0
    assert p.scale == 1.0


def test_pulse_calm_is_smaller() -> None:
    normal, calm = Pulse(0.2, 0.3), Pulse(0.2, 0.3)
    normal.trigger()
    calm.trigger(calm=True)
    normal.update(0.1)
    calm.update(0.1)
    assert 1.0 < calm.scale < normal.scale