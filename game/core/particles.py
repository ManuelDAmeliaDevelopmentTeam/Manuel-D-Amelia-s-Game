"""Sistema particellare 2.5D, luci additive dinamiche, testi fluttuanti e camera shake."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    size: float
    color: tuple[int, int, int]
    gravity: float = 0.0
    glow: bool = False


@dataclass
class FloatingText:
    x: float
    y: float
    vy: float
    text: str
    color: tuple[int, int, int]
    life: float
    max_life: float
    scale: float = 1.0


class VFXManager:
    """Gestisce particelle, bagliori additivi, testi popup e screen shake."""

    def __init__(self) -> None:
        self.particles: list[Particle] = []
        self.texts: list[FloatingText] = []
        self.shake_enabled: bool = True
        self.shake_timer: float = 0.0
        self.shake_intensity: float = 0.0
        self._glow_cache: dict[tuple[int, tuple[int, int, int]], pygame.Surface] = {}
        self._font_cache: dict[int, pygame.font.Font] = {}

    def _get_font(self, size: int) -> pygame.font.Font:
        if size not in self._font_cache:
            from game.core.fonts import get_font

            self._font_cache[size] = get_font(max(16, int(size * 1.1)))
        return self._font_cache[size]

    def get_glow_surface(self, radius: int, color: tuple[int, int, int]) -> pygame.Surface:
        r = max(8, (radius // 4) * 4)
        key = (r, color)
        if key in self._glow_cache:
            return self._glow_cache[key]
        import numpy as np

        size = r * 2
        y, x = np.ogrid[:size, :size]
        dist = np.sqrt((x - r) ** 2 + (y - r) ** 2) / float(r)
        falloff = np.clip(1.0 - dist, 0.0, 1.0) ** 2.6 * 0.55
        arr = np.zeros((size, size, 3), dtype=np.uint8)
        arr[:, :, 0] = np.clip(color[0] * falloff, 0, 255).astype(np.uint8)
        arr[:, :, 1] = np.clip(color[1] * falloff, 0, 255).astype(np.uint8)
        arr[:, :, 2] = np.clip(color[2] * falloff, 0, 255).astype(np.uint8)
        surf = pygame.surfarray.make_surface(np.transpose(arr, (1, 0, 2)))
        self._glow_cache[key] = surf
        return surf

    def add_shake(self, intensity: float = 8.0, duration: float = 0.22) -> None:
        if not self.shake_enabled:
            return
        self.shake_intensity = max(self.shake_intensity, intensity)
        self.shake_timer = max(self.shake_timer, duration)

    def get_shake_offset(self) -> tuple[int, int]:
        if self.shake_timer <= 0:
            return (0, 0)
        mag = int(self.shake_intensity * min(1.0, self.shake_timer * 5.0))
        if mag <= 0:
            return (0, 0)
        return (random.randint(-mag, mag), random.randint(-mag, mag))

    def emit_burst(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        count: int = 16,
        speed: float = 180.0,
        size: float = 5.0,
        glow: bool = True,
    ) -> None:
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.35, speed)
            life = random.uniform(0.35, 0.75)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd,
                    life=life,
                    max_life=life,
                    size=random.uniform(size * 0.6, size * 1.4),
                    color=color,
                    glow=glow,
                )
            )

    def emit_ambient(self, x: float, y: float, color: tuple[int, int, int], vy: float = -35.0) -> None:
        self.particles.append(
            Particle(
                x=x,
                y=y,
                vx=random.uniform(-22, 22),
                vy=vy + random.uniform(-12, 12),
                life=random.uniform(1.0, 1.8),
                max_life=1.8,
                size=random.uniform(2.5, 5.0),
                color=color,
                glow=True,
            )
        )

    def spawn_text(
        self,
        x: float,
        y: float,
        text: str,
        color: tuple[int, int, int] = (255, 235, 59),
        scale: float = 1.0,
        life: float = 1.1,
    ) -> None:
        self.texts.append(
            FloatingText(
                x=x,
                y=y,
                vy=-48.0,
                text=text,
                color=color,
                life=life,
                max_life=life,
                scale=scale,
            )
        )

    def update(self, dt: float) -> None:
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer == 0:
                self.shake_intensity = 0.0

        alive_p: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0:
                p.vy += p.gravity * dt
                p.x += p.vx * dt
                p.y += p.vy * dt
                alive_p.append(p)
        self.particles = alive_p

        alive_t: list[FloatingText] = []
        for t in self.texts:
            t.life -= dt
            if t.life > 0:
                t.y += t.vy * dt
                alive_t.append(t)
        self.texts = alive_t

    def render(self, surface: pygame.Surface, cam_x: float = 0.0, cam_y: float = 0.0) -> None:
        for p in self.particles:
            sx = int(p.x - cam_x)
            sy = int(p.y - cam_y)
            if sx < -40 or sx > surface.get_width() + 40 or sy < -40 or sy > surface.get_height() + 40:
                continue
            ratio = max(0.0, p.life / p.max_life)
            rad = max(1, int(p.size * ratio))
            if p.glow:
                g = self.get_glow_surface(rad * 4, p.color)
                surface.blit(g, (sx - g.get_width() // 2, sy - g.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
            pygame.draw.circle(surface, p.color, (sx, sy), rad)

        for t in self.texts:
            sx = int(t.x - cam_x)
            sy = int(t.y - cam_y)
            ratio = min(1.0, t.life / t.max_life * 1.5)
            font = self._get_font(max(16, int(20 * t.scale)))
            shadow = font.render(t.text, True, (10, 10, 20))
            label = font.render(t.text, True, t.color)
            shadow.set_alpha(int(230 * ratio))
            label.set_alpha(int(255 * ratio))
            rect = label.get_rect(center=(sx, sy))
            surface.blit(shadow, (rect.x + 2, rect.y + 2))
            surface.blit(label, rect)
