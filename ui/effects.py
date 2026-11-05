"""Effets visuels : particules, pulse d'échelle, cercle de progression."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Optional, Tuple

import pygame

import config
from core.events import EventBus, Events
from core.settings import Settings

Color = Tuple[int, int, int]
Pos = Tuple[int, int]


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    size: float
    color: Color


class ParticleSystem:
    """update(dt) = logique pure ; draw(screen) = rendu pur."""

    def __init__(
        self,
        settings: Settings,
        bus: Optional[EventBus] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        self._settings = settings
        self._rng = rng or random.Random()
        self._particles: List[Particle] = []
        if bus is not None:
            bus.subscribe(Events.HIT, self._on_hit)

    @property
    def count(self) -> int:
        return len(self._particles)

    def burst(self, pos: Pos, color: Color = config.PARTICLE_DEFAULT_COLOR,
              count: Optional[int] = None) -> None:
        n = config.PARTICLE_COUNT if count is None else count
        if self._settings.calm_mode:
            n = int(n * config.CALM_EFFECT_FACTOR)
        n = min(n, config.PARTICLE_MAX - len(self._particles))
        for _ in range(max(0, n)):
            angle = self._rng.uniform(0.0, 2.0 * math.pi)
            speed = self._rng.uniform(*config.PARTICLE_SPEED)
            life = self._rng.uniform(*config.PARTICLE_LIFE)
            self._particles.append(Particle(
                x=float(pos[0]), y=float(pos[1]),
                vx=math.cos(angle) * speed, vy=math.sin(angle) * speed,
                life=life, max_life=life,
                size=self._rng.uniform(*config.PARTICLE_SIZE), color=color,
            ))

    def update(self, dt: float) -> None:
        for p in self._particles:
            p.life -= dt
            p.vy += config.PARTICLE_GRAVITY * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
        self._particles = [p for p in self._particles if p.life > 0.0]

    def draw(self, screen: pygame.Surface) -> None:
        for p in self._particles:
            radius = max(1, round(p.size * p.life / p.max_life))
            pygame.draw.circle(screen, p.color, (int(p.x), int(p.y)), radius)

    def _on_hit(self, pos: Pos, color: Color = config.PARTICLE_DEFAULT_COLOR, **_: object) -> None:
        self.burst(pos, color)


class Pulse:
    """Effet d'échelle bref (1.0 -> 1+amplitude -> 1.0) à utiliser dans les entités.

    Usage : pulse.trigger(settings.calm_mode) à l'impact, pulse.update(dt) dans
    update(), puis rayon * pulse.scale dans draw().
    """

    def __init__(self, duration: float = config.PULSE_DURATION,
                 amplitude: float = config.PULSE_AMPLITUDE) -> None:
        self._duration = duration
        self._base_amplitude = amplitude
        self._amplitude = amplitude
        self._t = duration  # inactif au départ

    def trigger(self, calm: bool = False) -> None:
        self._amplitude = self._base_amplitude * (config.CALM_EFFECT_FACTOR if calm else 1.0)
        self._t = 0.0

    def update(self, dt: float) -> None:
        if self._t < self._duration:
            self._t += dt

    @property
    def scale(self) -> float:
        if self._t >= self._duration:
            return 1.0
        return 1.0 + self._amplitude * math.sin(math.pi * self._t / self._duration)


def draw_progress_ring(
    screen: pygame.Surface,
    center: Pos,
    radius: int,
    progress: float,
    color: Color = (80, 255, 120),
    width: int = 6,
) -> None:
    """Cercle de progression du dwell (arc qui se remplit dans le sens horaire)."""
    if progress <= 0.0:
        return
    pygame.draw.circle(screen, (70, 70, 90), center, radius, max(1, width // 2))
    steps = max(2, int(64 * min(1.0, progress)))
    start = -math.pi / 2
    sweep = 2.0 * math.pi * min(1.0, progress)
    points = [
        (center[0] + radius * math.cos(start + sweep * i / steps),
         center[1] + radius * math.sin(start + sweep * i / steps))
        for i in range(steps + 1)
    ]
    pygame.draw.lines(screen, color, False, points, width)