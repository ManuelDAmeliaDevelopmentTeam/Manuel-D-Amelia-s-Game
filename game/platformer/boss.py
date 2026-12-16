"""Boss di fine mondo più accessibili e divertenti + Dario Finale multi-fase a Predappio."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from game.platformer.enemy import EnemyProjectile


@dataclass
class WorldBoss:
    name: str
    style: str
    world_id: int
    x: float
    y: float
    arena_left: float
    arena_right: float
    ground_y: float
    hp: int
    max_hp: int
    active: bool = False
    defeated: bool = False
    t: float = 0.0
    attack_cd: float = 2.0
    dash_vx: float = 0.0
    dash_timer: float = 0.0
    hurt_flash: float = 0.0
    attack_anim_timer: float = 0.0
    phase: int = 1

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 54), int(self.y - 122), 108, 122)

    def update(self, dt: float, player_x: float, player_y: float, out_projectiles: list[EnemyProjectile]) -> None:
        if not self.active or self.defeated:
            return
        self.t += dt
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.attack_anim_timer = max(0.0, self.attack_anim_timer - dt)

        ratio = self.hp / max(1, self.max_hp)
        if self.world_id == 14:
            self.phase = 3 if ratio < 0.35 else (2 if ratio < 0.70 else 1)
        else:
            self.phase = 2 if ratio < 0.45 else 1

        if self.dash_timer > 0:
            self.dash_timer -= dt
            self.x += self.dash_vx * dt
            self.x = max(self.arena_left + 70, min(self.arena_right - 70, self.x))
        else:
            amp = (self.arena_right - self.arena_left) * 0.25
            center = (self.arena_left + self.arena_right) * 0.5 + 70
            spd = 0.85 + self.phase * 0.25
            self.x = max(self.arena_left + 80, min(self.arena_right - 70, center + math.sin(self.t * spd) * amp))
            self.y = self.ground_y - abs(math.sin(self.t * (1.8 + self.phase * 0.3))) * 36.0

        self.attack_cd -= dt
        if self.attack_cd <= 0:
            # Slower, much fairer attack cadence!
            self.attack_cd = max(1.55, 2.55 - self.world_id * 0.03 - (self.phase - 1) * 0.25)
            self._perform_attack(player_x, player_y, out_projectiles)

    def _perform_attack(self, px: float, py: float, out_projectiles: list[EnemyProjectile]) -> None:
        self.attack_anim_timer = 0.55
        roll = random.randint(0, 2)
        dir_x = -1.0 if px < self.x else 1.0

        if roll == 0:
            # Gentle 2-3 orb volley with a pink parryable orb
            count = 2 if self.phase == 1 else 3
            base_ang = math.atan2((py - 30) - (self.y - 60), px - self.x)
            for i in range(count):
                ang = base_ang + (i - count // 2) * 0.28
                spd = 175 + self.phase * 25
                out_projectiles.append(
                    EnemyProjectile(
                        x=self.x + dir_x * 40,
                        y=self.y - 60,
                        vx=math.cos(ang) * spd,
                        vy=math.sin(ang) * spd,
                        is_pink=(i == count // 2),
                        life=3.2,
                    )
                )
        elif roll == 1:
            # Gentle lobbed projectiles (pink parryable included)
            for i in range(2):
                out_projectiles.append(
                    EnemyProjectile(
                        x=self.x,
                        y=self.y - 84,
                        vx=dir_x * (145 + i * 75),
                        vy=-380.0,
                        gravity=840.0,
                        is_pink=(i == 0),
                        life=3.6,
                    )
                )
        else:
            # Short gentle charge
            self.dash_timer = 0.45
            self.dash_vx = dir_x * (215 + self.phase * 40)
            self.y = self.ground_y
