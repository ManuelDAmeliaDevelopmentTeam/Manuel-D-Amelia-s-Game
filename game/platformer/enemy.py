"""Nemici originali pixel art 16x16 (Ping Slime, Ban Drone, Troll Turret, Spam Knight, Hype Fairy)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from game.platformer.level import TILE_SIZE, LevelData


@dataclass
class EnemyProjectile:
    x: float
    y: float
    vx: float
    vy: float
    gravity: float = 0.0
    is_pink: bool = False
    life: float = 4.0


@dataclass
class PixelEnemy:
    kind: str  # "ping_slime", "ban_drone", "ban_core", "troll_turret", "spam_knight", "hype_fairy"
    x: float
    y: float
    vx: float = -80.0
    vy: float = 0.0
    w: float = 40.0
    h: float = 42.0
    hp: int = 2
    facing_left: bool = True
    alive: bool = True
    core_moving: bool = False
    base_y: float = 0.0
    timer: float = 0.0
    hurt_flash: float = 0.0

    def __post_init__(self) -> None:
        self.base_y = self.y
        if self.kind == "ping_slime":
            self.hp = 6
            self.vx = -165.0
        elif self.kind == "ban_drone":
            self.hp = 8
            self.vx = -185.0
        elif self.kind == "spam_knight":
            self.hp = 12
            self.vx = -140.0
        elif self.kind in ("troll_turret", "hype_fairy"):
            self.hp = 7
            self.vx = 0.0

    @property
    def hidden_in_tube(self) -> bool:
        return self.kind == "troll_turret" and self.y >= self.base_y + 38.0

    @property
    def rect(self) -> pygame.Rect:
        if self.kind == "troll_turret":
            visible_h = max(0.0, self.base_y - (self.y - self.h))
            if visible_h <= 4.0:
                return pygame.Rect(0, 0, 0, 0)
            return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), int(self.w), int(min(self.h, visible_h)))
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), int(self.w), int(self.h))

    def update(self, dt: float, level: LevelData, player_x: float, out_projectiles: list[EnemyProjectile]) -> None:
        if not self.alive:
            return
        self.timer += dt
        self.hurt_flash = max(0.0, self.hurt_flash - dt)

        if self.kind == "troll_turret":
            # Emerge rapidamente e spara 2 proiettili ad arco quando è fuori!
            cycle = (math.sin(self.timer * 2.5) + 1.0) * 0.5
            if cycle < 0.12 and abs(player_x - self.x) < 44:
                self.y = self.base_y + 48.0
            else:
                self.y = self.base_y + 48.0 * (1.0 - cycle)
            if cycle > 0.65 and abs(player_x - self.x) < 560:
                if not hasattr(self, "_last_turret_shot") or (self.timer - self._last_turret_shot) > 1.15:
                    self._last_turret_shot = self.timer
                    dir_x = -1.0 if player_x < self.x else 1.0
                    out_projectiles.append(
                        EnemyProjectile(x=self.x, y=self.y - 28, vx=dir_x * 210.0, vy=-220.0, gravity=480.0, is_pink=False)
                    )
                    out_projectiles.append(
                        EnemyProjectile(x=self.x, y=self.y - 28, vx=dir_x * 305.0, vy=-170.0, gravity=480.0, is_pink=False)
                    )
            return

        if self.kind == "hype_fairy":
            self.y = self.base_y + math.sin(self.timer * 3.2) * 30.0
            if abs(player_x - self.x) < 560 and abs(player_x - self.x) > 90:
                self.x += (65.0 if player_x > self.x else -65.0) * dt
            if self.timer > 0.45 and abs(player_x - self.x) < 680:
                if not hasattr(self, "_last_shot") or (self.timer - self._last_shot) > 1.2:
                    self._last_shot = self.timer
                    dir_x = -1.0 if player_x < self.x else 1.0
                    out_projectiles.append(
                        EnemyProjectile(x=self.x + dir_x * 20, y=self.y - 22, vx=dir_x * 290.0, vy=-75.0, is_pink=False)
                    )
                    out_projectiles.append(
                        EnemyProjectile(x=self.x + dir_x * 20, y=self.y - 22, vx=dir_x * 280.0, vy=0.0, is_pink=False)
                    )
                    out_projectiles.append(
                        EnemyProjectile(x=self.x + dir_x * 20, y=self.y - 22, vx=dir_x * 235.0, vy=75.0, is_pink=True)
                    )
            return

        if self.kind == "ping_slime":
            if abs(player_x - self.x) < 480:
                dir_x = -1.0 if player_x < self.x else 1.0
                self.vx = dir_x * 165.0
                self.facing_left = dir_x < 0
            if self._is_on_ground(level):
                if not hasattr(self, "_last_hop") or (self.timer - self._last_hop) > 0.9:
                    self._last_hop = self.timer
                    self.vy = -460.0

        if self.kind == "ban_drone" and abs(player_x - self.x) < 560:
            if not hasattr(self, "_last_drone_shot") or (self.timer - self._last_drone_shot) > 1.5:
                self._last_drone_shot = self.timer
                dir_x = -1.0 if player_x < self.x else 1.0
                out_projectiles.append(
                    EnemyProjectile(x=self.x + dir_x * 18, y=self.y - 24, vx=dir_x * 310.0, vy=0.0, is_pink=False)
                )

        if self.kind == "spam_knight" and abs(player_x - self.x) < 640:
            self.facing_left = player_x < self.x
            if not hasattr(self, "_last_throw") or (self.timer - self._last_throw) > 1.1:
                self._last_throw = self.timer
                dir_x = -1.0 if self.facing_left else 1.0
                for b_vx, b_vy in ((200.0, -450.0), (285.0, -370.0), (365.0, -290.0)):
                    out_projectiles.append(
                        EnemyProjectile(x=self.x, y=self.y - 34, vx=dir_x * b_vx, vy=b_vy, gravity=920.0, is_pink=False)
                    )

        if self.kind == "ban_core" and not self.core_moving:
            self.vx = 0.0
        else:
            nx = self.x + self.vx * dt
            col_ahead = int((nx + (self.w / 2 if self.vx > 0 else -self.w / 2)) // TILE_SIZE)
            row_mid = int((self.y - self.h * 0.5) // TILE_SIZE)
            row_below = int((self.y + 4) // TILE_SIZE)

            hit_wall = level.is_solid(col_ahead, row_mid)
            at_ledge = self.kind in ("ping_slime", "ban_drone", "spam_knight") and self._is_on_ground(level) and not level.is_solid(col_ahead, row_below)

            if hit_wall or at_ledge or nx < 24 or nx > level.pixel_width - 24:
                self.vx = -self.vx
                self.facing_left = self.vx < 0
            else:
                self.x = nx

        self.vy = min(850.0, self.vy + 1450.0 * dt)
        ny = self.y + self.vy * dt
        col_l = int((self.x - self.w * 0.35) // TILE_SIZE)
        col_r = int((self.x + self.w * 0.35) // TILE_SIZE)
        if self.vy >= 0:
            row_foot = int(ny // TILE_SIZE)
            if level.is_solid(col_l, row_foot) or level.is_solid(col_r, row_foot):
                self.y = float(row_foot * TILE_SIZE)
                self.vy = 0.0
            else:
                self.y = ny
        else:
            self.y = ny

        if self.y > level.rows * TILE_SIZE + 120:
            self.alive = False

    def _is_on_ground(self, level: LevelData) -> bool:
        row_foot = int((self.y + 2) // TILE_SIZE)
        col_l = int((self.x - self.w * 0.3) // TILE_SIZE)
        col_r = int((self.x + self.w * 0.3) // TILE_SIZE)
        return level.is_solid(col_l, row_foot) or level.is_solid(col_r, row_foot)

    def stomp(self) -> str:
        if self.kind == "troll_turret":
            return "hurt_player"
        if self.kind == "ban_drone":
            self.kind = "ban_core"
            self.core_moving = False
            self.vx = 0.0
            self.h = 30.0
            self.hp = 99
            return "shelled"
        if self.kind == "ban_core":
            self.core_moving = not self.core_moving
            self.vx = 360.0 if self.core_moving else 0.0
            return "kicked"
        if self.kind == "spam_knight":
            self.hp -= 2
            self.hurt_flash = 0.16
            if self.hp <= 0:
                self.alive = False
                return "killed"
            return "damaged"
        self.alive = False
        return "killed"
