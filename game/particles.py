"""Sistema de partículas 1-bit, hitstop e micro screen shake."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Tuple

from game.settings import COLOR_FG


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    size: int
    life: float
    max_life: float
    gravity: float = 220.0


class ParticleSystem:
    """Gerencia partículas quadradas monocromáticas, hitstop e screen shake."""

    def __init__(self, seed: int | None = None) -> None:
        self.particles: List[Particle] = []
        self._rng = random.Random(seed)
        self.hitstop_timer: float = 0.0
        self.shake_timer: float = 0.0
        self.shake_duration: float = 0.0
        self.shake_amp: float = 0.0
        self.flash_timer: float = 0.0
        self.flash_duration: float = 0.0

    def clear(self) -> None:
        self.particles.clear()
        self.hitstop_timer = 0.0
        self.shake_timer = 0.0
        self.shake_duration = 0.0
        self.shake_amp = 0.0
        self.flash_timer = 0.0
        self.flash_duration = 0.0

    def trigger_hitstop(self, duration: float) -> None:
        self.hitstop_timer = max(self.hitstop_timer, duration)

    def trigger_flash(self, duration: float = 0.09) -> None:
        self.flash_duration = duration
        self.flash_timer = max(self.flash_timer, duration)

    def trigger_shake(self, amplitude: float, duration: float) -> None:
        if amplitude >= self.shake_amp or self.shake_timer <= 0.0:
            self.shake_amp = amplitude
            self.shake_duration = duration
            self.shake_timer = duration

    def consume_hitstop(self, dt: float) -> bool:
        """Retorna True se o jogo estiver em hitstop (congelando simulação neste frame)."""
        if self.hitstop_timer > 0.0:
            self.hitstop_timer = max(0.0, self.hitstop_timer - dt)
            return True
        return False

    def get_shake_offset(self) -> Tuple[int, int]:
        if self.shake_timer <= 0.0 or self.shake_duration <= 0.0:
            return (0, 0)
        decay = self.shake_timer / self.shake_duration
        amp = self.shake_amp * decay
        ox = int(round(self._rng.uniform(-amp, amp)))
        oy = int(round(self._rng.uniform(-amp, amp)))
        return (ox, oy)

    def emit_run_step(self, x: float, y: float, dir_x: int) -> None:
        vx = dir_x * self._rng.uniform(14.0, 32.0)
        vy = self._rng.uniform(-28.0, -10.0)
        life = self._rng.uniform(0.14, 0.22)
        self.particles.append(Particle(x, y, vx, vy, 2, life, life, gravity=120.0))

    def emit_dust(self, x: float, y: float, count: int = 5) -> None:
        for i in range(count):
            side = -1.0 if i % 2 == 0 else 1.0
            vx = side * self._rng.uniform(20.0, 68.0)
            vy = self._rng.uniform(-55.0, -15.0)
            size = 2 if self._rng.random() < 0.7 else 3
            life = self._rng.uniform(0.16, 0.28)
            self.particles.append(Particle(x + side * 2.0, y - 1.0, vx, vy, size, life, life, gravity=180.0))

    def emit_burst(self, x: float, y: float, count: int = 10, speed: float = 95.0) -> None:
        for _ in range(count):
            angle = self._rng.uniform(0.0, math.tau)
            mag = self._rng.uniform(speed * 0.35, speed)
            vx = math.cos(angle) * mag
            vy = math.sin(angle) * mag - 25.0
            size = 2 if self._rng.random() < 0.55 else 3
            life = self._rng.uniform(0.22, 0.42)
            self.particles.append(Particle(x, y, vx, vy, size, life, life, gravity=260.0))

    def emit_spark(self, x: float, y: float, count: int = 6) -> None:
        for _ in range(count):
            angle = self._rng.uniform(-math.pi * 0.9, -math.pi * 0.1)
            mag = self._rng.uniform(55.0, 125.0)
            vx = math.cos(angle) * mag
            vy = math.sin(angle) * mag
            life = self._rng.uniform(0.14, 0.25)
            self.particles.append(Particle(x, y, vx, vy, 2, life, life, gravity=300.0))

    def emit_chest_glint(self, x: float, y: float) -> None:
        vx = self._rng.uniform(-8.0, 8.0)
        vy = self._rng.uniform(-24.0, -14.0)
        life = self._rng.uniform(0.35, 0.55)
        self.particles.append(Particle(x + self._rng.uniform(-5.0, 5.0), y, vx, vy, 2, life, life, gravity=-10.0))

    def emit_victory_fountain(self, x: float, y: float, count: int = 28) -> None:
        for _ in range(count):
            angle = self._rng.uniform(-math.pi * 0.88, -math.pi * 0.12)
            mag = self._rng.uniform(65.0, 185.0)
            vx = math.cos(angle) * mag
            vy = math.sin(angle) * mag
            size = 2 if self._rng.random() < 0.5 else 3
            life = self._rng.uniform(0.45, 0.95)
            self.particles.append(Particle(x, y, vx, vy, size, life, life, gravity=210.0))

    def update(self, dt: float) -> None:
        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        if self.flash_timer > 0.0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

        alive: List[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0.0:
                p.vy += p.gravity * dt
                p.x += p.vx * dt
                p.y += p.vy * dt
                alive.append(p)
        self.particles = alive

    def draw(self, surface, offset_x: int = 0, offset_y: int = 0) -> None:
        import pygame

        for p in self.particles:
            # Encolhe para 1 px no final da vida para efeito 1-bit elegante
            ratio = p.life / p.max_life if p.max_life > 0 else 0.0
            sz = p.size if ratio > 0.35 else max(1, p.size - 1)
            rect = pygame.Rect(
                int(round(p.x - sz * 0.5)) + offset_x,
                int(round(p.y - sz * 0.5)) + offset_y,
                sz,
                sz,
            )
            pygame.draw.rect(surface, COLOR_FG, rect)

