"""Fisica 2D stile Super Mario + Cuphead: Coyote time, Stomp, Parry rosa, Dash e Run-'n'-Gun."""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from game.core.input_manager import InputSnapshot
from game.platformer.enemy import EnemyProjectile, PixelEnemy
from game.platformer.level import TILE_SIZE, LevelData, MovingPlatform


@dataclass
class PlayerShot:
    x: float
    y: float
    vx: float
    vy: float
    col: tuple[int, int, int]
    damage: int = 1
    is_super: bool = False
    life: float = 1.2


class PlatformPlayer:
    def __init__(self, x: float, y: float, shot_color: tuple[int, int, int]) -> None:
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.w = 34.0
        self.h = 58.0
        self.shot_color = shot_color

        self.facing_left = False
        self.on_ground = False
        self.coyote_timer = 0.0
        self.jump_buffer = 0.0
        self.double_jump_avail = True

        self.hp = 3
        self.max_hp = 3
        self.super_cards = 2.0  # 0.0 .. 5.0 (3.0 = EX Super!)
        self.invuln = 0.0
        self.star_timer = 0.0
        self.hit_eblock_pos: tuple[int, int] | None = None
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self.shoot_cd = 0.0
        self.anim_t = 0.0
        self.spawn_x = x
        self.spawn_y = y
        self.bounced_tile: tuple[int, int] | None = None
        self.spring_lock_timer = 0.0

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - self.w / 2), int(self.y - self.h), int(self.w), int(self.h))

    @property
    def pose(self) -> str:
        if not self.on_ground:
            return "jump0" if self.vy < 0 else "jump1"
        if abs(self.vx) > 35:
            return ("run0", "run1", "run2", "run3")[int(self.anim_t * 12) % 4]
        return ("idle0", "idle0", "idle1", "idle2")[int(self.anim_t * 3) % 4]

    def update(
        self,
        dt: float,
        snap: InputSnapshot,
        level: LevelData,
        cam_x: float,
        enemies: list[PixelEnemy],
        enemy_shots: list[EnemyProjectile],
        out_shots: list[PlayerShot],
        audio,
        vfx,
    ) -> str | None:
        """Aggiorna fisica del giocatore. Restituisce 'qblock_hit' o 'fell' se necessario."""
        self.anim_t += dt
        self.invuln = max(0.0, self.invuln - dt)
        self.star_timer = max(0.0, self.star_timer - dt)
        self.dash_cd = max(0.0, self.dash_cd - dt)
        self.shoot_cd = max(0.0, self.shoot_cd - dt)
        self.coyote_timer = max(0.0, self.coyote_timer - dt)
        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        self.spring_lock_timer = max(0.0, self.spring_lock_timer - dt)

        if snap.jump_pressed:
            self.jump_buffer = 0.12

        # Dash (cooldown bilanciato per evitare lo spam continuo)
        if snap.dash_pressed and self.dash_cd <= 0:
            self.dash_timer = 0.14
            self.dash_cd = 1.05
            self.invuln = max(self.invuln, 0.12)
            dir_x = -1.0 if self.facing_left else 1.0
            if abs(snap.move_x) > 0.2:
                dir_x = 1.0 if snap.move_x > 0 else -1.0
            self.vx = dir_x * 680.0
            self.vy = 0.0
            audio.play_sfx("dash")
            vfx.emit_burst(self.x, self.y - 26, (255, 255, 255), count=10, speed=140)

        # Horizontal movement
        if self.dash_timer > 0:
            self.dash_timer -= dt
        else:
            speed_mult = 1.32 if self.star_timer > 0 else 1.0
            target_vx = snap.move_x * 320.0 * speed_mult
            accel = 2400.0 if self.on_ground else 1650.0
            if self.vx < target_vx:
                self.vx = min(target_vx, self.vx + accel * dt)
            elif self.vx > target_vx:
                self.vx = max(target_vx, self.vx - accel * dt)
            if abs(snap.move_x) > 0.15:
                self.facing_left = snap.move_x < 0

        # Jump / Cuphead Pink Parry / Double Jump
        if self.jump_buffer > 0:
            if self.coyote_timer > 0:
                self.vy = -610.0
                self.on_ground = False
                self.coyote_timer = 0.0
                self.jump_buffer = 0.0
                audio.play_sfx("jump")
                vfx.emit_burst(self.x, self.y, (235, 235, 245), count=6, speed=90)
            else:
                # Check Cuphead Pink Parry!
                parried = self._try_parry(level, enemy_shots, audio, vfx)
                if parried:
                    self.vy = -590.0
                    self.jump_buffer = 0.0
                    self.double_jump_avail = True
                elif self.double_jump_avail:
                    self.vy = -540.0
                    self.double_jump_avail = False
                    self.jump_buffer = 0.0
                    audio.play_sfx("jump")
                    vfx.emit_burst(self.x, self.y, (180, 230, 255), count=8, speed=110)

        # Variable jump cut (non blocca MAI il lancio dei trampolini!)
        if self.spring_lock_timer <= 0.0 and not snap.jump_held and self.vy < -220.0:
            self.vy *= 0.86

        # Gravity
        if self.dash_timer <= 0:
            self.vy = min(920.0, self.vy + 1520.0 * dt)

        # Shooting (Cuphead Run-'n'-Gun)
        if snap.shoot_held and self.shoot_cd <= 0:
            self._fire(snap, cam_x, out_shots, audio)

        # EX Super Move
        if snap.super_pressed and self.super_cards >= 3.0:
            self.super_cards -= 3.0
            dir_x = -1.0 if self.facing_left else 1.0
            out_shots.append(
                PlayerShot(
                    x=self.x + dir_x * 26,
                    y=self.y - 34,
                    vx=dir_x * 900.0,
                    vy=0.0,
                    col=(255, 215, 0),
                    damage=12,
                    is_super=True,
                    life=1.1,
                )
            )
            audio.play_sfx("super")
            vfx.add_shake(8.0, 0.25)
            vfx.spawn_text(self.x, self.y - 72, "EX SUPER!!", (255, 215, 0), scale=1.2)

        # Move X & tile collision
        self.x += self.vx * dt
        self.x = max(18.0, min(level.pixel_width - 18.0, self.x))
        self._resolve_x(level)

        # Move Y & tile + moving platform collision
        prev_y = self.y
        self.y += self.vy * dt
        self.on_ground = False
        self.bounced_tile = None
        event_out = self._resolve_y(level, prev_y, audio, vfx)
        self._resolve_moving_platforms(level.moving_platforms, dt)

        # Check Trampolines ("J") su tutta la larghezza dei piedi e con blocco cut
        tramp_hit: tuple[int, int] | None = None
        left_tc = max(0, int((self.x - self.w * 0.45) // TILE_SIZE))
        right_tc = min(level.cols - 1, int((self.x + self.w * 0.45) // TILE_SIZE))
        top_tr = max(0, int((self.y - 24) // TILE_SIZE))
        bot_tr = min(level.rows - 1, int((self.y + 4) // TILE_SIZE))
        for tr in range(top_tr, bot_tr + 1):
            for tc in range(left_tc, right_tc + 1):
                if level.grid[tr][tc] == "J":
                    tramp_hit = (tc, tr)
                    break
            if tramp_hit is not None:
                break

        if tramp_hit is not None and self.vy >= -220.0 and self.spring_lock_timer <= 0.04:
            tc, tr = tramp_hit
            self.y = float(tr * TILE_SIZE + 8)
            self.vy = -900.0 if snap.jump_held else -820.0
            self.on_ground = False
            self.coyote_timer = 0.0
            self.jump_buffer = 0.0
            self.double_jump_avail = True
            self.dash_cd = 0.0
            self.spring_lock_timer = 0.28
            self.bounced_tile = (tc, tr)
            audio.play_sfx("jump")
            vfx.emit_burst(self.x, self.y, (255, 215, 0), count=14, speed=180)
            vfx.spawn_text(self.x, self.y - 54, "BOING!", (255, 235, 90), scale=0.95)

        if self.on_ground:
            self.coyote_timer = 0.11
            self.double_jump_avail = True

        # Check spikes
        r_foot = int((self.y - 6) // TILE_SIZE)
        c_mid = int(self.x // TILE_SIZE)
        if 0 <= r_foot < level.rows and 0 <= c_mid < level.cols and level.grid[r_foot][c_mid] == "S":
            self.take_damage(audio, vfx)

        # Fall into pit
        if self.y > level.rows * TILE_SIZE + 80:
            return "fell"
        return event_out

    def _try_parry(self, level: LevelData, enemy_shots: list[EnemyProjectile], audio, vfx) -> bool:
        for s in enemy_shots[:]:
            if s.is_pink and math.hypot(s.x - self.x, s.y - (self.y - 28)) < 62:
                enemy_shots.remove(s)
                self.super_cards = min(5.0, self.super_cards + 1.0)
                self.invuln = max(self.invuln, 0.25)
                audio.play_sfx("parry")
                vfx.emit_burst(s.x, s.y, (255, 105, 180), count=18, speed=220)
                vfx.spawn_text(self.x, self.y - 68, "PARRY! +1 SUPER", (255, 105, 180), scale=1.0)
                return True
        for c in level.coins:
            if not c.collected and c.is_pink_parry and math.hypot(c.x - self.x, c.y - (self.y - 28)) < 62:
                c.collected = True
                self.super_cards = min(5.0, self.super_cards + 1.0)
                audio.play_sfx("parry")
                vfx.emit_burst(c.x, c.y, (255, 105, 180), count=18, speed=220)
                vfx.spawn_text(c.x, c.y - 36, "PARRY!", (255, 105, 180), scale=1.0)
                return True
        return False

    def _fire(self, snap: InputSnapshot, cam_x: float, out_shots: list[PlayerShot], audio) -> None:
        self.shoot_cd = 0.16
        sx = self.x
        sy = self.y - 34
        if snap.mouse_aim_active:
            wx = snap.mouse_pos[0] + cam_x
            wy = snap.mouse_pos[1]
            dx, dy = wx - sx, wy - sy
            d = math.hypot(dx, dy)
            if d > 8:
                self.facing_left = dx < 0
                out_shots.append(PlayerShot(sx, sy, (dx / d) * 760.0, (dy / d) * 760.0, self.shot_color, damage=2))
                audio.play_sfx("shot")
                return
        dir_x = -1.0 if self.facing_left else 1.0
        dir_y = -0.65 if snap.move_y < -0.4 else 0.0
        mag = math.hypot(dir_x, dir_y)
        out_shots.append(PlayerShot(sx + dir_x * 16, sy, (dir_x / mag) * 760.0, (dir_y / mag) * 760.0, self.shot_color, damage=2))
        audio.play_sfx("shot")

    def _resolve_x(self, level: LevelData) -> None:
        top_r = max(0, int((self.y - self.h + 6) // TILE_SIZE))
        bot_r = min(level.rows - 1, int((self.y - 6) // TILE_SIZE))
        if self.vx > 0:
            col = int((self.x + self.w / 2) // TILE_SIZE)
            for r in range(top_r, bot_r + 1):
                if level.is_solid(col, r):
                    self.x = col * TILE_SIZE - self.w / 2 - 0.1
                    self.vx = 0.0
                    break
        elif self.vx < 0:
            col = int((self.x - self.w / 2) // TILE_SIZE)
            for r in range(top_r, bot_r + 1):
                if level.is_solid(col, r):
                    self.x = (col + 1) * TILE_SIZE + self.w / 2 + 0.1
                    self.vx = 0.0
                    break

    def _resolve_y(self, level: LevelData, prev_y: float, audio, vfx) -> str | None:
        left_c = int((self.x - self.w * 0.38) // TILE_SIZE)
        right_c = int((self.x + self.w * 0.38) // TILE_SIZE)
        if self.vy >= 0:
            row = int(self.y // TILE_SIZE)
            for c in range(left_c, right_c + 1):
                if level.is_solid(c, row):
                    self.y = float(row * TILE_SIZE)
                    self.vy = 0.0
                    self.on_ground = True
                    return None
                if level.is_one_way(c, row) and prev_y <= row * TILE_SIZE + 12:
                    self.y = float(row * TILE_SIZE)
                    self.vy = 0.0
                    self.on_ground = True
                    return None
        else:
            row = int((self.y - self.h) // TILE_SIZE)
            for c in range(left_c, right_c + 1):
                if level.is_solid(c, row):
                    self.y = float((row + 1) * TILE_SIZE) + self.h + 0.1
                    self.vy = 0.0
                    if 0 <= row < level.rows and 0 <= c < level.cols and level.grid[row][c] == "E":
                        level.grid[row][c] = "X"
                        self.hit_eblock_pos = (c, row)
                        audio.play_sfx("coin")
                        return "eblock_hit"
                    if 0 <= row < level.rows and 0 <= c < level.cols and level.grid[row][c] == "Q":
                        level.grid[row][c] = "U"
                        audio.play_sfx("coin")
                        self.super_cards = min(5.0, self.super_cards + 0.5)
                        if self.hp < self.max_hp:
                            self.hp += 1
                            vfx.spawn_text(c * TILE_SIZE + 24, row * TILE_SIZE, "+1 CUORE!", (255, 105, 180))
                        else:
                            vfx.spawn_text(c * TILE_SIZE + 24, row * TILE_SIZE, "+MONETA!", (255, 215, 0))
                        return "qblock_hit"
                    return None
        return None

    def _resolve_moving_platforms(self, plats: list[MovingPlatform], dt: float) -> None:
        if self.vy < 0:
            return
        for p in plats:
            pr = p.rect
            if (self.x + self.w * 0.35 > pr.left) and (self.x - self.w * 0.35 < pr.right):
                if pr.top - 4 <= self.y <= pr.top + 18:
                    self.y = float(pr.top)
                    self.vy = 0.0
                    self.on_ground = True

    def take_damage(self, audio, vfx) -> bool:
        if self.star_timer > 0 or self.invuln > 0:
            return False
        self.hp -= 1
        self.invuln = 0.95
        self.vy = -360.0
        audio.play_sfx("hurt")
        vfx.add_shake(8.0, 0.25)
        vfx.spawn_text(self.x, self.y - 66, "OUCH!", (255, 82, 82))
        return True
