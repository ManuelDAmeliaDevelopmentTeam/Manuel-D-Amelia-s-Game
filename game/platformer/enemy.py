"""4 tipi di nemici stile Super Mario (Pixel Art 16x16):
1. ping_slime: nemico base facilissimo, basta saltarci sopra una volta per sconfiggerlo.
2. ban_drone / ban_core: stile tartaruga (Koopa), lo schiacci in guscio e lo lanci per travolgere tutti i nemici!
3. wall_crawler: cammina sulle piattaforme e gira a 360 gradi rimanendo attaccato anche ai soffitti.
4. troll_turret: sta nei tubi e lancia fiamme ad arco.
"""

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
    kind: str  # "ping_slime", "ban_drone", "ban_core", "wall_crawler", "troll_turret"
    x: float
    y: float
    vx: float = -110.0
    vy: float = 0.0
    w: float = 40.0
    h: float = 42.0
    hp: int = 1
    facing_left: bool = True
    alive: bool = True
    core_moving: bool = False
    base_y: float = 0.0
    timer: float = 0.0
    hurt_flash: float = 0.0
    # 360-degree surface crawler state (for wall_crawler)
    crawl_tx: int = 1
    crawl_ty: int = 0
    crawl_nx: int = 0
    crawl_ny: int = 1
    angle_deg: float = 0.0
    _crawl_cooldown: float = 0.0

    def __post_init__(self) -> None:
        self.base_y = self.y
        if self.kind == "ping_slime":
            self.hp = 1
            self.vx = -105.0
        elif self.kind == "ban_drone":
            self.hp = 1
            self.vx = -115.0
        elif self.kind == "wall_crawler":
            self.hp = 1
            self.w = 38.0
            self.h = 38.0
            self.vx = 0.0
            self.vy = 0.0
            if self.facing_left:
                self.crawl_tx, self.crawl_ty = -1, 0
            else:
                self.crawl_tx, self.crawl_ty = 1, 0
            self.crawl_nx, self.crawl_ny = 0, 1
            self.angle_deg = 0.0
        elif self.kind == "troll_turret":
            self.hp = 99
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
            # Emerge rapidamente dai tubi e lancia fiamme ad arco!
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

        if self.kind == "wall_crawler":
            self._update_crawler(dt, level)
            return

        if self.kind == "ban_core" and not self.core_moving:
            self.vx = 0.0
        else:
            nx = self.x + self.vx * dt
            col_ahead = int((nx + (self.w / 2 if self.vx > 0 else -self.w / 2)) // TILE_SIZE)
            row_mid = int((self.y - self.h * 0.5) // TILE_SIZE)
            row_below = int((self.y + 4) // TILE_SIZE)

            hit_wall = level.is_solid(col_ahead, row_mid)
            at_ledge = (
                self.kind in ("ping_slime", "ban_drone")
                and self._is_on_ground(level)
                and not level.is_solid(col_ahead, row_below)
            )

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

    def _update_crawler(self, dt: float, level: LevelData) -> None:
        """Gira a 360 gradi attorno a piattaforme, pareti e soffitti."""
        speed = 115.0
        half = self.h * 0.5  # 19.0
        cx = self.x
        cy = self.y - half
        self._crawl_cooldown = max(0.0, self._crawl_cooldown - dt)

        # Se non c'è nessun blocco solido attorno (es. piattaforma distrutta), cade fino al suolo
        cx += self.crawl_tx * speed * dt
        cy += self.crawl_ty * speed * dt

        # Limiti mondo
        cx = max(24.0, min(float(level.pixel_width - 24), cx))

        # 1. Controlla ostacolo davanti (angolo interno -> ruota lungo la parete)
        ahead_col = int((cx + self.crawl_tx * (half + 3)) // TILE_SIZE)
        ahead_row = int((cy + self.crawl_ty * (half + 3)) // TILE_SIZE)
        if self._crawl_cooldown <= 0.0 and level.is_solid(ahead_col, ahead_row):
            old_tx, old_ty = self.crawl_tx, self.crawl_ty
            old_nx, old_ny = self.crawl_nx, self.crawl_ny
            self.crawl_nx, self.crawl_ny = old_tx, old_ty
            self.crawl_tx, self.crawl_ty = -old_nx, -old_ny
            self._snap_to_surface(cx, cy, half)
            self._crawl_cooldown = 0.14
        else:
            # 2. Controlla se il supporto sotto i piedi è finito (angolo esterno -> avvolge il bordo a 360°)
            foot_col = int((cx + self.crawl_nx * (half + 6)) // TILE_SIZE)
            foot_row = int((cy + self.crawl_ny * (half + 6)) // TILE_SIZE)
            if self._crawl_cooldown <= 0.0 and not level.is_solid(foot_col, foot_row):
                # Verifica che dietro ci fosse davvero un blocco da avvolgere
                back_col = int((cx - self.crawl_tx * 12 + self.crawl_nx * (half + 6)) // TILE_SIZE)
                back_row = int((cy - self.crawl_ty * 12 + self.crawl_nx * 0 + self.crawl_ny * (half + 6)) // TILE_SIZE)
                if level.is_solid(back_col, back_row):
                    old_tx, old_ty = self.crawl_tx, self.crawl_ty
                    old_nx, old_ny = self.crawl_nx, self.crawl_ny
                    self.crawl_tx, self.crawl_ty = old_nx, old_ny
                    self.crawl_nx, self.crawl_ny = -old_tx, -old_ty
                    # Aggancia esattamente al nuovo lato del blocco avvolto
                    if self.crawl_nx == -1:
                        cx = float((back_col + 1) * TILE_SIZE) + half
                        cy = float(back_row * TILE_SIZE) + 8.0
                    elif self.crawl_nx == 1:
                        cx = float(back_col * TILE_SIZE) - half
                        cy = float((back_row + 1) * TILE_SIZE) - 8.0
                    elif self.crawl_ny == -1:
                        cx = float((back_col + 1) * TILE_SIZE) - 8.0 if self.crawl_tx < 0 else float(back_col * TILE_SIZE) + 8.0
                        cy = float((back_row + 1) * TILE_SIZE) + half
                    elif self.crawl_ny == 1:
                        cx = float(back_col * TILE_SIZE) + 8.0 if self.crawl_tx > 0 else float((back_col + 1) * TILE_SIZE) - 8.0
                        cy = float(back_row * TILE_SIZE) - half
                    self._crawl_cooldown = 0.08
                else:
                    # In aria senza appiglio: inverti direzione
                    self.crawl_tx = -self.crawl_tx
                    self.crawl_ty = -self.crawl_ty
                    self._crawl_cooldown = 0.14

        # Aggiorna posizione e angolo di rotazione dello sprite
        self.x = cx
        self.y = cy + half
        if self.crawl_nx == 0 and self.crawl_ny == 1:
            self.angle_deg = 0.0
        elif self.crawl_nx == -1 and self.crawl_ny == 0:
            self.angle_deg = 270.0
        elif self.crawl_nx == 0 and self.crawl_ny == -1:
            self.angle_deg = 180.0
        elif self.crawl_nx == 1 and self.crawl_ny == 0:
            self.angle_deg = 90.0
        self.facing_left = self.crawl_tx < 0

    def _snap_to_surface(self, cx: float, cy: float, half: float) -> None:
        if self.crawl_nx == 1:
            col = int((cx + half + 4) // TILE_SIZE)
            self.x = float(col * TILE_SIZE) - half
            self.y = cy + half
        elif self.crawl_nx == -1:
            col = int((cx - half - 4) // TILE_SIZE)
            self.x = float((col + 1) * TILE_SIZE) + half
            self.y = cy + half
        elif self.crawl_ny == 1:
            row = int((cy + half + 4) // TILE_SIZE)
            self.x = cx
            self.y = float(row * TILE_SIZE)
        elif self.crawl_ny == -1:
            row = int((cy - half - 4) // TILE_SIZE)
            self.x = cx
            self.y = float((row + 1) * TILE_SIZE) + self.h

    def _is_on_ground(self, level: LevelData) -> bool:
        row_foot = int((self.y + 2) // TILE_SIZE)
        col_l = int((self.x - self.w * 0.3) // TILE_SIZE)
        col_r = int((self.x + self.w * 0.3) // TILE_SIZE)
        return level.is_solid(col_l, row_foot) or level.is_solid(col_r, row_foot)

    def kick(self, direction: float = 1.0) -> None:
        """Lancia il guscio della tartaruga nella direzione indicata."""
        if self.kind == "ban_core":
            self.core_moving = True
            d = 1.0 if direction >= 0 else -1.0
            self.vx = 480.0 * d
            self.facing_left = d < 0

    def stomp(self, kick_dir: float = 1.0) -> str:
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
            if self.core_moving:
                self.core_moving = False
                self.vx = 0.0
            else:
                self.kick(kick_dir)
            return "kicked"
        self.alive = False
        return "killed"
