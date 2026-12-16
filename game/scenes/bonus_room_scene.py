"""Stanza Segreta / Bonus Room stile Super Mario: 4 minigiochi visivamente e meccanicamente diversi per la Moneta Stella #3."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any

import pygame

from game.core.fonts import get_font, get_title_font
from game.core.scene import BaseScene
from game.platformer.level import LEVEL_ROWS, TILE_SIZE, CoinObject, LevelData, MovingPlatform
from game.platformer.player import PlatformPlayer, PlayerShot


@dataclass
class BonusTarget:
    x: float
    y: float
    origin_x: float
    origin_y: float
    dx: float
    dy: float
    speed: float
    hit: bool = False
    t: float = 0.0


class BonusRoomScene(BaseScene):
    """Sub-livello segreto con 4 minigiochi diversi stile Mario / Cuphead."""

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.world_id = 1
        self.level_num = 1
        self.hero_id = "manuel_damelia"
        self.minigame_kind = "coin_rush"
        self.portal_idx = 0

        self.level: LevelData | None = None
        self.player: PlatformPlayer | None = None
        self.player_shots: list[PlayerShot] = []
        self.t = 0.0
        self.time_left = 30.0
        self.bonus_coins = 0
        self.star_unlocked = False
        self.star_collected = False
        self.parries_done = 0
        self.target_qblocks: list[tuple[int, int]] = []
        self.targets: list[BonusTarget] = []
        self.pink_orbits: list[tuple[CoinObject, float, float, float, float, float]] = []
        self.sky_col = (14, 20, 46)
        self.fire_spots: list[tuple[float, float]] = []
        self.water_span: tuple[int, int] | None = None
        self.exit_x = 23.0 * TILE_SIZE
        self.exit_y = 11.0 * TILE_SIZE
        self.grace_exit = 0.0
        self._returning = False

        self.font_title = get_title_font(22)
        self.font_lg = get_font(26)
        self.font_md = get_font(20)
        self.font_sm = get_font(16)

    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        payload = payload or {}
        self.world_id = int(payload.get("world_id", 1))
        self.level_num = int(payload.get("level_num", 1))
        self.hero_id = str(payload.get("hero_id", "manuel_damelia"))
        self.minigame_kind = str(payload.get("minigame_kind", "coin_rush"))
        self.portal_idx = int(payload.get("portal_idx", 0))

        self.t = 0.0
        self.time_left = 30.0
        self.bonus_coins = 0
        self.player_shots = []
        self.parries_done = 0
        self.target_qblocks = []
        self.targets = []
        self.pink_orbits = []
        self.fire_spots = []
        self.water_span = None
        self.grace_exit = 0.0
        self._returning = False
        self.engine.vfx.texts.clear()
        self.engine.vfx.particles.clear()

        already_star = self.engine.state.get_level_stars(self.world_id, self.level_num)[2]
        self.star_collected = already_star
        self.star_unlocked = already_star

        cols = 27
        grid = [["" for _ in range(cols)] for _ in range(LEVEL_ROWS)]
        for c in range(cols):
            grid[0][c] = "B"
            grid[13][c] = "G"
            grid[14][c] = "G"
        for r in range(LEVEL_ROWS):
            grid[r][0] = "B"
            grid[r][cols - 1] = "B"

        coins: list[CoinObject] = []
        moving: list[MovingPlatform] = []
        spawn_x = 2.5 * TILE_SIZE
        spawn_y = 13.0 * TILE_SIZE

        if self.minigame_kind == "coin_rush":
            # 1) Laghetto delle Nuvole con traghetti mobili e isolotto centrale
            self.sky_col = (16, 26, 62)
            for c in range(6, 21):
                grid[13][c] = ""
                grid[14][c] = ""
            self.water_span = (6, 21)
            # Isola centrale sicura
            for c in range(11, 16):
                grid[10][c] = "B"
            grid[12][4] = "J"
            grid[12][21] = "J"
            moving.append(MovingPlatform(x=6.0 * TILE_SIZE, y=11.0 * TILE_SIZE, w=108, h=24, dx=130.0, dy=-36.0, speed=1.45))
            moving.append(MovingPlatform(x=16.5 * TILE_SIZE, y=10.5 * TILE_SIZE, w=108, h=24, dx=130.0, dy=36.0, speed=1.45))
            for cx, cy in [(6, 9), (8, 8), (10, 7), (12, 9), (14, 9), (16, 7), (18, 8), (20, 9)]:
                coins.append(CoinObject(cx * TILE_SIZE + 24, cy * TILE_SIZE + 12))
            coins.append(CoinObject(13 * TILE_SIZE + 24, 9 * TILE_SIZE + 4, star_index=2))
            self.engine.audio.play_bgm("explore_quirky")

        elif self.minigame_kind == "block_jackpot":
            # 2) Cripta a gradini con torce animate e 5 blocchi '?'
            self.sky_col = (34, 18, 28)
            for c in range(5, 22):
                grid[12][c] = "G"
            for c in range(8, 19):
                grid[11][c] = "G"
            for c, r in [(4, 9), (8, 8), (13, 7), (18, 8), (21, 9)]:
                grid[r][c] = "Q"
                self.target_qblocks.append((r, c))
            for c in (4, 21):
                self.fire_spots.append((c * TILE_SIZE + 24, 13 * TILE_SIZE))
            for c in (6, 10, 16, 20):
                coins.append(CoinObject(c * TILE_SIZE + 24, 10 * TILE_SIZE + 12))
            coins.append(CoinObject(13 * TILE_SIZE + 24, 10 * TILE_SIZE + 8, star_index=2))
            self.engine.audio.play_bgm("explore_night")

        elif self.minigame_kind == "parry_arena":
            # 3) Arena Rimbalzante Neon con 3 trampolini e Sfere Rosa mobili
            self.sky_col = (28, 12, 46)
            for tc in (5, 13, 21):
                grid[12][tc] = "J"
            for c in range(3, 8):
                grid[8][c] = "P"
            for c in range(19, 24):
                grid[8][c] = "P"
            for c in (4, 6, 9, 17, 20, 22):
                coins.append(CoinObject(c * TILE_SIZE + 24, 7 * TILE_SIZE + 12 if c in (4, 6, 20, 22) else 12 * TILE_SIZE + 12))
            for idx, (bx, by, amp_x, amp_y) in enumerate(
                [(7, 6, 55, 22), (13, 5, 85, 28), (19, 6, 55, 22), (10, 8, 45, 32), (16, 8, 45, 32)]
            ):
                orb = CoinObject(bx * TILE_SIZE, by * TILE_SIZE, is_pink_parry=True)
                coins.append(orb)
                self.pink_orbits.append((orb, bx * TILE_SIZE, by * TILE_SIZE, amp_x, amp_y, idx * 1.1))
            coins.append(CoinObject(13 * TILE_SIZE + 24, 11 * TILE_SIZE + 4, star_index=2))
            self.engine.audio.play_bgm("action")

        else:  # target_gallery
            # 4) Poligono Arcade con 6 bersagli in movimento su bunker e balconate
            self.sky_col = (10, 34, 34)
            for c in range(10, 17):
                grid[11][c] = "G"
                grid[12][c] = "G"
            for c in range(4, 9):
                grid[8][c] = "P"
            for c in range(18, 23):
                grid[8][c] = "P"
            for c in (5, 7, 11, 15, 19, 21):
                ry = 7 if (c < 9 or c > 17) else 10
                coins.append(CoinObject(c * TILE_SIZE + 24, ry * TILE_SIZE + 12))
            for idx, (tx, ty, dx, dy, spd) in enumerate([
                (7, 5, 140, 0, 2.2),
                (13, 4, 190, 0, 2.5),
                (19, 5, 140, 0, 2.2),
                (5, 10, 0, 90, 2.4),
                (21, 10, 0, 90, 2.4),
                (13, 7, 150, 35, 2.8),
            ]):
                self.targets.append(
                    BonusTarget(
                        x=tx * TILE_SIZE,
                        y=ty * TILE_SIZE,
                        origin_x=tx * TILE_SIZE,
                        origin_y=ty * TILE_SIZE,
                        dx=dx,
                        dy=dy,
                        speed=spd,
                        t=idx * 0.9,
                    )
                )
            coins.append(CoinObject(13 * TILE_SIZE + 24, 10 * TILE_SIZE + 8, star_index=2))
            self.engine.audio.play_bgm("action")

        # Tubo Verde di Uscita a destra (cols 23..24, rows 11..12)
        for pr in (11, 12):
            grid[pr][23] = "A"
            grid[pr][24] = "A"
        self.exit_x = 23.0 * TILE_SIZE
        self.exit_y = 11.0 * TILE_SIZE

        self.level = LevelData(
            world_id=self.world_id,
            level_num=self.level_num,
            cols=cols,
            grid=grid,
            spawn_x=spawn_x,
            spawn_y=spawn_y,
            moving_platforms=moving,
            coins=coins,
        )

        char = self.engine.db.characters[self.hero_id]
        self.player = PlatformPlayer(spawn_x, spawn_y, tuple(char.palette["secondary"]))
        self.player.super_cards = float(payload.get("super_cards", 2.0))
        self.engine.audio.play_sfx("clear")

    def _unlock_big_coin(self, msg: str, col: tuple[int, int, int] = (255, 230, 70)) -> None:
        if self.star_unlocked:
            return
        self.star_unlocked = True
        self.time_left = max(self.time_left, 10.0)
        self.engine.audio.play_sfx("clear")
        self.engine.vfx.add_shake(7.0, 0.22)
        self.engine.vfx.spawn_text(640, 175, msg, col, scale=1.3, life=2.0)

    def _return_to_level(self) -> None:
        if self._returning:
            return
        self._returning = True
        self.engine.audio.play_sfx("jump")
        self.engine.save_now()
        self.engine.switch_scene(
            "level",
            {
                "world_id": self.world_id,
                "level_num": self.level_num,
                "hero_id": self.hero_id,
                "resume_from_bonus": True,
                "portal_idx": self.portal_idx,
                "bonus_star_won": self.star_collected,
                "bonus_super": self.player.super_cards if self.player else 2.0,
            },
        )

    def update(self, dt: float) -> None:
        if not self.level or not self.player or self._returning:
            return
        self.t += dt
        snap = self.engine.input.update(dt)

        if snap.pause_pressed:
            self._return_to_level()
            return

        if self.time_left > 0:
            self.time_left = max(0.0, self.time_left - dt)
        else:
            self.grace_exit += dt
            if self.grace_exit >= 1.5:
                self._return_to_level()
                return

        # Aggiorna traghetti mobili (Coin Rush)
        for mp in self.level.moving_platforms:
            dx, dy = mp.update(dt)
            if self.player.on_ground and mp.rect.top - 6 <= self.player.y <= mp.rect.top + 14:
                if mp.rect.left - 14 <= self.player.x <= mp.rect.right + 14:
                    self.player.x += dx
                    self.player.y += dy

        # Aggiorna orbite Parry Rosa e bersagli mobili
        for orb, bx, by, ax, ay, ph in self.pink_orbits:
            if not orb.collected:
                orb.x = bx + math.cos(self.t * 2.2 + ph) * ax
                orb.y = by + math.sin(self.t * 3.0 + ph) * ay
        for tg in self.targets:
            if not tg.hit:
                tg.t += dt * tg.speed
                s = math.sin(tg.t)
                tg.x = tg.origin_x + tg.dx * s
                tg.y = tg.origin_y + tg.dy * s

        prev_parries = sum(1 for c in self.level.coins if c.is_pink_parry and c.collected)
        ev = self.player.update(
            dt,
            snap,
            self.level,
            0.0,
            [],
            [],
            self.player_shots,
            self.engine.audio,
            self.engine.vfx,
        )
        # Se cadi in acqua nel minigioco Coin Rush, respawn sicuro sulla sponda senza danno!
        if ev == "fell":
            self.player.x = self.level.spawn_x
            self.player.y = self.level.spawn_y
            self.player.vx = 0.0
            self.player.vy = 0.0
            self.engine.audio.play_sfx("hurt")

        # Gestione spari su Blocchi '?' e Bersagli mobili
        alive_shots: list[PlayerShot] = []
        for sh in self.player_shots:
            sh.life -= dt
            if sh.life <= 0:
                continue
            sh.x += sh.vx * dt
            sh.y += sh.vy * dt
            hit_tg = False
            for tg in self.targets:
                if not tg.hit and math.hypot(sh.x - tg.x, sh.y - tg.y) < 30:
                    tg.hit = True
                    hit_tg = True
                    self.engine.audio.play_sfx("hit")
                    self.engine.vfx.emit_burst(tg.x, tg.y, (105, 240, 174), count=14, speed=180)
                    break
            if hit_tg:
                continue
            col_c = int(sh.x // TILE_SIZE)
            row_r = int(sh.y // TILE_SIZE)
            if 0 <= row_r < self.level.rows and 0 <= col_c < self.level.cols and self.level.grid[row_r][col_c] == "Q":
                self.level.grid[row_r][col_c] = "U"
                self.engine.audio.play_sfx("coin")
                self.engine.vfx.emit_burst(sh.x, sh.y, (255, 215, 0), count=10, speed=140)
                continue
            if self.level.is_solid(col_c, row_r):
                continue
            alive_shots.append(sh)
        self.player_shots = alive_shots

        # Anche il salto/tocco colpisce i bersagli in target_gallery
        for tg in self.targets:
            if not tg.hit and math.hypot(tg.x - self.player.x, tg.y - (self.player.y - 28)) < 34:
                tg.hit = True
                self.engine.audio.play_sfx("hit")
                self.engine.vfx.emit_burst(tg.x, tg.y, (105, 240, 174), count=14, speed=180)

        # Raccolta Monete Rosse & Monetona Stella #3
        pickup_box = self.player.rect.inflate(44, 44)
        for c in self.level.coins:
            if c.collected:
                continue
            if c.star_index is not None:
                if not self.star_unlocked:
                    continue
                if pickup_box.collidepoint(int(c.x), int(c.y)) or math.hypot(c.x - self.player.x, c.y - (self.player.y - 28)) < 62:
                    c.collected = True
                    self.star_collected = True
                    self.engine.state.collect_star_coin(self.world_id, self.level_num, c.star_index)
                    self.engine.state.coins += 10
                    self.bonus_coins += 10
                    self.engine.audio.play_sfx("clear")
                    self.engine.vfx.emit_burst(c.x, c.y, (255, 230, 70), count=28, speed=240)
                    self.engine.vfx.spawn_text(c.x, c.y - 44, "MONETA STELLA PRESA!!", (255, 230, 80), scale=1.3, life=1.8)
            elif not c.is_pink_parry:
                if math.hypot(c.x - self.player.x, c.y - (self.player.y - 28)) < 44:
                    c.collected = True
                    self.engine.state.coins += 2
                    self.bonus_coins += 2
                    self.engine.audio.play_sfx("coin")
                    self.engine.vfx.emit_burst(c.x, c.y, (255, 80, 80), count=8, speed=120)

        red_coins = [c for c in self.level.coins if (c.star_index is None and not c.is_pink_parry)]
        red_done = all(c.collected for c in red_coins) if red_coins else False

        if self.minigame_kind == "coin_rush" and not self.star_unlocked and red_done:
            self._unlock_big_coin("MONETONA SBLOCCATA SULL'ISOLA!")

        elif self.minigame_kind == "block_jackpot" and not self.star_unlocked:
            hits = sum(1 for r, col_i in self.target_qblocks if self.level.grid[r][col_i] == "U")
            if hits >= len(self.target_qblocks):
                for cx in (7, 10, 16, 19):
                    self.level.coins.append(CoinObject(cx * TILE_SIZE + 24, 10 * TILE_SIZE + 12))
                self._unlock_big_coin("JACKPOT! PRENDI LA MONETONA AL CENTRO!")

        new_parries = sum(1 for c in self.level.coins if c.is_pink_parry and c.collected)
        if new_parries > prev_parries:
            self.parries_done += new_parries - prev_parries
            if self.minigame_kind == "parry_arena":
                for orb, bx, by, ax, ay, ph in self.pink_orbits:
                    if orb.collected and self.parries_done < 3:
                        orb.collected = False

        if self.minigame_kind == "parry_arena" and not self.star_unlocked:
            if self.parries_done >= 3 or red_done:
                self.player.super_cards = 5.0
                self._unlock_big_coin("STELLA LIBERA! PRENDILA AL CENTRO!", (255, 130, 200))

        if self.minigame_kind == "target_gallery" and not self.star_unlocked:
            if self.targets and all(tg.hit for tg in self.targets):
                self._unlock_big_coin("BERSAGLI DISTRUTTI! PRENDI LA MONETONA!")

        near_exit = abs(self.player.x - (self.exit_x + 48)) < 58 and self.player.y >= self.exit_y - 16
        if near_exit and (snap.nav_down or snap.confirm_pressed or snap.move_y > 0.6):
            self._return_to_level()
            return

        self.engine.vfx.update(dt)

    def render(self, surface: pygame.Surface) -> None:
        if not self.level or not self.player:
            return
        surface.fill(self.sky_col)
        for i in range(28):
            sx = (i * 97 + 41) % 1240 + 20
            sy = (i * 53 + 79) % 520 + 60
            tw = 3 if int(self.t * 3 + i) % 3 == 0 else 2
            col_s = (120, 210, 255) if self.minigame_kind == "target_gallery" else (90, 120, 200)
            pygame.draw.rect(surface, col_s, (sx, sy, tw, tw))

        # Acqua animata in Coin Rush
        if self.water_span:
            wc0, wc1 = self.water_span
            wx0 = wc0 * TILE_SIZE
            ww = (wc1 - wc0) * TILE_SIZE
            wy = 13 * TILE_SIZE
            pygame.draw.rect(surface, (24, 148, 224), (wx0, wy + 8, ww, 2 * TILE_SIZE - 8))
            for wave_x in range(0, ww, 16):
                dy_w = int(math.sin(self.t * 4.5 + (wx0 + wave_x) * 0.05) * 3)
                pygame.draw.rect(surface, (145, 236, 255), (wx0 + wave_x, wy + 6 + dy_w, 16, 6))

        tiles = self.engine.assets.world_tiles[self.world_id]
        tile_map = {"B": "brick", "Q": "qblock", "U": "qused", "P": "bridge"}
        for r in range(self.level.rows):
            for c in range(self.level.cols):
                ch = self.level.grid[r][c]
                x, y = c * TILE_SIZE, r * TILE_SIZE
                if ch == "G":
                    above_g = r > 0 and self.level.grid[r - 1][c] == "G"
                    tkey = "ground" if above_g else "ground_top"
                    surface.blit(tiles[tkey], (x, y))
                elif ch == "J":
                    spr = self.engine.assets.trampoline_idle
                    if spr:
                        surface.blit(spr, (x, y))
                elif ch in tile_map and tile_map[ch] in tiles:
                    surface.blit(tiles[tile_map[ch]], (x, y))

        # Fiamme decorative (Block Jackpot)
        fire_frames = self.engine.assets.fire_frames
        if fire_frames and self.fire_spots:
            fspr = fire_frames[int(self.t * 10) % len(fire_frames)]
            for fx, fy in self.fire_spots:
                surface.blit(fspr, (int(fx - 16), int(fy - 64)))

        # Traghetti mobili (Coin Rush)
        mp_frames = self.engine.assets.moving_plat_frames
        if mp_frames:
            mp_spr = mp_frames[int(self.t * 10) % len(mp_frames)]
            for mp in self.level.moving_platforms:
                surface.blit(mp_spr, (int(mp.x), int(mp.y)))

        # Bersagli mobili (Target Gallery)
        for tg in self.targets:
            if not tg.hit:
                ix, iy = int(tg.x), int(tg.y)
                pygame.draw.circle(surface, (255, 255, 255), (ix, iy), 22)
                pygame.draw.circle(surface, (229, 57, 53), (ix, iy), 16)
                pygame.draw.circle(surface, (255, 255, 255), (ix, iy), 9)
                pygame.draw.circle(surface, (229, 57, 53), (ix, iy), 4)

        # Tubo Verde di Uscita
        surface.blit(tiles["warp_pipe_top"], (int(self.exit_x), int(self.exit_y)))
        surface.blit(tiles["warp_pipe_body"], (int(self.exit_x), int(self.exit_y + TILE_SIZE)))

        near_exit = abs(self.player.x - (self.exit_x + 48)) < 68
        bob = int(math.sin(self.t * 6) * 4)
        ex_lbl = self.font_sm.render("[GIU / INVIO] ESCI" if near_exit else "USCITA", True, (105, 240, 174) if near_exit else (200, 220, 240))
        surface.blit(ex_lbl, ex_lbl.get_rect(center=(int(self.exit_x + 48), int(self.exit_y - 22 + bob))))

        # Monete Rosse, Sfere Rosa & Monetona Stella #3
        red_frames = self.engine.assets.red_coin_frames or self.engine.assets.coin_frames
        red_spr = red_frames[int(self.t * 8) % len(red_frames)]
        sc_frames = self.engine.assets.star_coin_frames
        sc_spr = pygame.transform.scale(sc_frames[int(self.t * 8) % len(sc_frames)], (64, 64))
        for c in self.level.coins:
            if c.collected:
                continue
            ix, iy = int(c.x), int(c.y + math.sin(self.t * 5 + c.x) * 4)
            if c.star_index is not None:
                if not self.star_unlocked:
                    locked = sc_spr.copy()
                    locked.set_alpha(85)
                    surface.blit(locked, (ix - 32, iy - 32))
                    pygame.draw.circle(surface, (255, 82, 100), (ix, iy), 38, 3)
                else:
                    pygame.draw.circle(surface, (255, 215, 0), (ix, iy), 38 + int(math.sin(self.t * 8) * 3), 2)
                    surface.blit(sc_spr, (ix - 32, iy - 32))
                    pt = self.font_sm.render("PRENDI!", True, (255, 235, 90))
                    surface.blit(pt, pt.get_rect(center=(ix, iy - 46 + bob)))
            elif c.is_pink_parry:
                pygame.draw.rect(surface, (255, 255, 255), (ix - 13, iy - 13, 26, 26))
                pygame.draw.rect(surface, (255, 105, 180), (ix - 9, iy - 9, 18, 18))
            else:
                surface.blit(red_spr, (ix - red_spr.get_width() // 2, iy - red_spr.get_height() // 2))

        hspr = self.engine.assets.get_hero_sprite(self.hero_id, self.player.pose, self.player.facing_left)
        surface.blit(hspr, (int(self.player.x - 32), int(self.player.y - 64)))

        for sh in self.player_shots:
            pygame.draw.rect(surface, (20, 14, 24), (int(sh.x - 7), int(sh.y - 7), 14, 14))
            pygame.draw.rect(surface, sh.col, (int(sh.x - 5), int(sh.y - 5), 10, 10))

        self.engine.vfx.render(surface, 0.0, 0.0)

        banner = pygame.Surface((1160, 62), pygame.SRCALPHA)
        pygame.draw.rect(banner, (16, 20, 44, 232), banner.get_rect(), border_radius=14)
        pygame.draw.rect(banner, (255, 215, 0), banner.get_rect(), 2, border_radius=14)
        surface.blit(banner, (60, 14))

        red_coins = [c for c in self.level.coins if (c.star_index is None and not c.is_pink_parry)]
        got_red = sum(1 for c in red_coins if c.collected)
        if self.minigame_kind == "coin_rush":
            title = f"LAGHETTO DELLE NUVOLE - MONETE ROSSE ({got_red}/{len(red_coins)})"
            obj = "Monetona sbloccata sull'isolotto! Vai a prenderla!" if self.star_unlocked else "Usa traghetti e trampolini per prendere tutte le Monete Rosse!"
        elif self.minigame_kind == "block_jackpot":
            hits = sum(1 for r, col_i in self.target_qblocks if self.level.grid[r][col_i] == "U")
            title = f"CRIPTA JACKPOT - BLOCCHI '?' ({hits}/5)"
            obj = "Monetona sbloccata al centro! Corri a prenderla!" if self.star_unlocked else "Colpisci o spara ai 5 Blocchi '?' sui gradini!"
        elif self.minigame_kind == "parry_arena":
            title = f"ARENA NEON - MONETE ROSSE ({got_red}/{len(red_coins)}) O PARRY ({min(3, self.parries_done)}/3)"
            obj = "Monetona sbloccata al centro! Corri a prenderla!" if self.star_unlocked else "Rimbalza sui 3 trampolini e fai 3 Parry Rosa (o prendi le Monete Rosse)!"
        else:
            hit_t = sum(1 for tg in self.targets if tg.hit)
            title = f"POLIGONO ARCADE - BERSAGLI ({hit_t}/{len(self.targets)})"
            obj = "Monetona sbloccata sul bunker! Corri a prenderla!" if self.star_unlocked else "Colpisci o spara a tutti i 6 Bersagli mobili!"

        surface.blit(self.font_title.render(title, True, (255, 225, 80)), (84, 18))
        surface.blit(self.font_sm.render(obj, True, (215, 235, 255)), (84, 46))

        tcol = (255, 90, 90) if self.time_left <= 5.0 else (105, 240, 174)
        tm = self.font_lg.render(f"{self.time_left:04.1f}s", True, tcol)
        surface.blit(tm, (1110, 26))
