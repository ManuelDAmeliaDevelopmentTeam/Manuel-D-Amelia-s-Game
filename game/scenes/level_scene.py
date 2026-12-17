"""Scena Gameplay 2D Platformer + Menu Pausa & Salvataggio 100% controllabile da Gamepad/KB/Mouse."""

from __future__ import annotations

import math
import random
from typing import Any

import pygame

from game.core.fonts import get_font, get_title_font
from game.core.scene import BaseScene
from game.platformer.boss import WorldBoss
from game.platformer.enemy import EnemyProjectile, PixelEnemy
from game.platformer.level import TILE_SIZE, LevelData, StarPowerup
from game.platformer.level_generator import build_level
from game.platformer.player import PlatformPlayer, PlayerShot
from game.ui.cutscene_overlay import CutsceneOverlay
from game.ui.hud import LevelHUD
from game.ui.settings_overlay import SettingsOverlay

PAUSE_ITEMS = [
    ("resume", "RIPRENDI PARTITA"),
    ("save", "SALVA PARTITA"),
    ("settings", "IMPOSTAZIONI"),
    ("restart", "RICOMINCIA LIVELLO"),
    ("map", "TORNA ALLA MAPPA"),
    ("quit", "ESCI AL DESKTOP"),
]


class LevelScene(BaseScene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.world_id = 1
        self.level_num = 1
        self.hero_id = "manuel_damelia"
        self.level: LevelData = build_level(1, 1)
        self.player = PlatformPlayer(96.0, 624.0, (66, 200, 255))
        self.enemies: list[PixelEnemy] = []
        self.player_shots: list[PlayerShot] = []
        self.enemy_shots: list[EnemyProjectile] = []
        self.boss: WorldBoss | None = None

        self.cam_x = 0.0
        self.t = 0.0
        self.checkpoint_reached = False
        self.activated_checkpoints: set[int] = set()
        self.trampoline_timers: dict[tuple[int, int], float] = {}
        self.portal_cooldown = 0.0
        self.paused = False
        self.pause_selected = 0
        self.pause_rects: list[pygame.Rect] = []
        self._completed = False
        self._dario_revealed = False

        self.hud = LevelHUD(engine)
        self.cutscene = CutsceneOverlay(engine)
        self.settings_ui = SettingsOverlay(engine)
        self.font_lg = get_title_font(32)
        self.font_btn = get_font(22)
        self.font_sm = get_font(16)

    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        payload = payload or {}
        req_world = int(payload.get("world_id", self.engine.state.current_world))
        req_level = int(payload.get("level_num", self.engine.state.current_level))

        if (
            payload.get("resume_from_bonus")
            and self.level.world_id == req_world
            and self.level.level_num == req_level
        ):
            self.world_id = req_world
            self.level_num = req_level
            p_idx = int(payload.get("portal_idx", 0))
            if 0 <= p_idx < len(self.level.portals):
                portal = self.level.portals[p_idx]
                if payload.get("bonus_star_won"):
                    portal.completed = True
                self.player.x = portal.x + 48
                self.player.y = portal.top_y - 2
            self.player.vx = 0.0
            self.player.vy = -120.0
            self.player.invuln = 1.2
            self.player.super_cards = float(payload.get("bonus_super", self.player.super_cards))
            self.portal_cooldown = 0.65
            self.paused = False
            self.cam_x = max(0.0, min(self.level.pixel_width - 1280, self.player.x - 420))
            self.engine.audio.play_bgm_for_world(self.world_id, self.level_num)
            return

        self.world_id = req_world
        self.level_num = req_level
        world = self.engine.db.worlds[self.world_id]
        self.hero_id = payload.get("hero_id", world.playable_char)
        char = self.engine.db.characters[self.hero_id]

        self.level = build_level(self.world_id, self.level_num)
        self.player = PlatformPlayer(self.level.spawn_x, self.level.spawn_y, tuple(char.palette["shot"]))
        self.enemies = [PixelEnemy(es.kind, es.x, es.y) for es in self.level.enemy_spawns]
        self.star_powerups: list[StarPowerup] = []
        self.player_shots.clear()
        self.enemy_shots.clear()
        self.checkpoint_reached = False
        self.activated_checkpoints.clear()
        self.trampoline_timers.clear()
        self.portal_cooldown = 0.0
        self.paused = False
        self.pause_selected = 0
        self.settings_ui.active = False
        self._completed = False
        self._dario_revealed = False
        self.cam_x = 0.0

        self.engine.audio.play_bgm_for_world(self.world_id, self.level_num)
        if not self.level.has_boss:
            self.boss = None
        else:
            boss_hp = 260 if self.world_id == 14 else (90 + self.world_id * 14)
            self.boss = WorldBoss(
                name=world.boss_name,
                style=world.boss_style,
                world_id=self.world_id,
                x=self.level.goal_x - 120,
                y=13.0 * TILE_SIZE,
                arena_left=self.level.boss_arena_x,
                arena_right=self.level.pixel_width - 80,
                ground_y=13.0 * TILE_SIZE,
                hp=boss_hp,
                max_hp=boss_hp,
            )

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.settings_ui.active:
            self.settings_ui.handle_mouse(event)
            return

        if self.cutscene.active:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.cutscene.advance()
            return

        if self.paused:
            if event.type == pygame.MOUSEMOTION:
                for idx, r in enumerate(self.pause_rects):
                    if r.collidepoint(event.pos):
                        self.pause_selected = idx
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for idx, r in enumerate(self.pause_rects):
                    if r.collidepoint(event.pos):
                        self._activate_pause_item(PAUSE_ITEMS[idx][0])
                        return

    def _activate_pause_item(self, action: str) -> None:
        self.engine.audio.play_sfx("coin")
        if action == "resume":
            self.paused = False
        elif action == "save":
            self.engine.state.current_world = self.world_id
            self.engine.state.current_level = self.level_num
            self.engine.audio.play_sfx("clear")
            self.engine.save_now()
        elif action == "settings":
            self.settings_ui.open()
        elif action == "restart":
            self.on_enter({"world_id": self.world_id, "level_num": self.level_num, "hero_id": self.hero_id})
        elif action == "map":
            self.paused = False
            self.engine.save_now()
            self.engine.switch_scene("world_map", {"world_id": self.world_id, "level_num": self.level_num})
        elif action == "quit":
            self.engine.save_now()
            self.engine.running = False

    def update(self, dt: float) -> None:
        self.t += dt
        snap = self.engine.input.update(dt)

        if self.settings_ui.active:
            self.settings_ui.update(snap)
            return

        if self.cutscene.active:
            self.cutscene.update(dt, snap.confirm_pressed)
            return

        if self.paused:
            if snap.pause_pressed or snap.cancel_pressed:
                self.paused = False
            elif snap.nav_down:
                self.pause_selected = (self.pause_selected + 1) % len(PAUSE_ITEMS)
                self.engine.audio.play_voice_bleep(1.1)
            elif snap.nav_up:
                self.pause_selected = (self.pause_selected - 1) % len(PAUSE_ITEMS)
                self.engine.audio.play_voice_bleep(0.95)
            elif snap.confirm_pressed:
                self._activate_pause_item(PAUSE_ITEMS[self.pause_selected][0])
            return

        if snap.pause_pressed:
            self.paused = True
            self.pause_selected = 0
            return
        if self._completed:
            return

        self.engine.state.play_time_sec += dt

        # Quick save (F5) or Soundboard (1-4 / Gamepad LB)
        if snap.save_pressed and not snap.shoot_held:
            self.engine.save_now()

        if snap.soundboard_slot:
            sb_map = {1: ("airhorn", "AIRHORN!!"), 2: ("vine_boom", "VINE BOOM!!"), 3: ("bruh", "BRUH!!"), 4: ("big_yahu", "BIG YAHU!!")}
            sid, txt = sb_map[snap.soundboard_slot]
            self.engine.audio.play_sfx(sid)
            self.engine.state.soundboard_uses += 1
            self.engine.vfx.spawn_text(self.player.x, self.player.y - 78, txt, (255, 215, 0), scale=1.15)
            self.engine.vfx.add_shake(4.0, 0.12)

        for mp in self.level.moving_platforms:
            dx, dy = mp.update(dt)
            if self.player.on_ground and mp.rect.top - 6 <= self.player.y <= mp.rect.top + 14:
                if mp.rect.left - 14 <= self.player.x <= mp.rect.right + 14:
                    self.player.x += dx
                    self.player.y += dy

        ev = self.player.update(
            dt,
            snap,
            self.level,
            self.cam_x,
            self.enemies,
            self.enemy_shots,
            self.player_shots,
            self.engine.audio,
            self.engine.vfx,
        )
        if self.player.bounced_tile is not None:
            self.trampoline_timers[self.player.bounced_tile] = 0.35
        for tk in list(self.trampoline_timers.keys()):
            self.trampoline_timers[tk] -= dt
            if self.trampoline_timers[tk] <= 0:
                del self.trampoline_timers[tk]

        if ev == "qblock_hit":
            self.engine.state.coins += 1
        elif ev == "eblock_hit":
            bc, br = self.player.hit_eblock_pos or (
                int(self.player.x // TILE_SIZE),
                max(0, int((self.player.y - self.player.h) // TILE_SIZE)),
            )
            bx = bc * TILE_SIZE + 24
            by = br * TILE_SIZE
            if random.random() < 0.05:
                self.star_powerups.append(StarPowerup(x=bx, y=by - 6, vx=145.0, vy=-360.0))
                self.engine.audio.play_sfx("super")
                self.engine.vfx.emit_burst(bx, by, (255, 230, 60), count=22, speed=220)
                self.engine.vfx.spawn_text(bx, by - 24, "STELLINA!!", (255, 240, 80), scale=1.15)
            else:
                self.engine.state.coins += 3
                self.engine.vfx.emit_burst(bx, by, (255, 215, 0), count=14, speed=160)
                self.engine.vfx.spawn_text(bx, by - 16, "+3 MONETE!", (255, 215, 0))
        elif ev == "fell" or self.player.hp <= 0:
            self._respawn()
            return

        # Spinning Sawblade Hazards
        for saw in self.level.saws:
            saw.update(dt)
            if math.hypot(saw.x - self.player.x, saw.y - (self.player.y - 28)) < 34:
                self.player.take_damage(self.engine.audio, self.engine.vfx)

        # Enter Super Mario Warp Pipe / Portal into separate Bonus Minigame Room!
        self.portal_cooldown = max(0.0, self.portal_cooldown - dt)
        if self.portal_cooldown <= 0:
            for p_idx, portal in enumerate(self.level.portals):
                px_center = portal.x + 48
                near_pipe = abs(self.player.x - px_center) < 52 and abs(self.player.y - portal.top_y) < 34
                near_door = portal.style == "portal" and abs(self.player.x - px_center) < 50 and abs((self.player.y - 28) - (portal.top_y + 42)) < 56
                want_enter = snap.nav_down or snap.move_y > 0.65 or (portal.style == "portal" and snap.confirm_pressed)
                if (near_pipe or near_door) and want_enter:
                    self.engine.audio.play_sfx("jump")
                    self.engine.switch_scene(
                        "bonus_room",
                        {
                            "world_id": self.world_id,
                            "level_num": self.level_num,
                            "hero_id": self.hero_id,
                            "minigame_kind": portal.minigame_kind,
                            "portal_idx": p_idx,
                            "super_cards": self.player.super_cards,
                        },
                    )
                    return

        for cp_idx, (cpx_val, cpy_val) in enumerate(self.level.checkpoints or [(self.level.checkpoint_x, self.level.checkpoint_y)]):
            if cp_idx not in self.activated_checkpoints and self.player.x >= cpx_val:
                self.activated_checkpoints.add(cp_idx)
                self.checkpoint_reached = True
                self.player.spawn_x = cpx_val
                self.player.spawn_y = cpy_val
                self.player.hp = self.player.max_hp
                self.engine.audio.play_sfx("clear")
                self.engine.save_now()
                self.engine.vfx.spawn_text(cpx_val, cpy_val - 70, "CHECKPOINT!", (105, 240, 174), scale=1.15)

        for sec in self.level.secrets:
            if not sec.revealed and self.player.rect.colliderect(pygame.Rect(int(sec.x), int(sec.y), int(sec.w), int(sec.h))):
                sec.revealed = True
                if not self.level.portals:
                    self.engine.audio.play_sfx("clear")
                    self.engine.vfx.emit_burst(self.player.x, self.player.y - 32, (105, 240, 174), count=26, speed=200)
                    self.engine.vfx.spawn_text(self.player.x, self.player.y - 104, "PASSAGGIO SEGRETO!!", (105, 240, 174), scale=1.3, life=1.8)

        for c in self.level.coins:
            if not c.collected and math.hypot(c.x - self.player.x, c.y - (self.player.y - 28)) < 36:
                c.collected = True
                if c.star_index is not None:
                    self.engine.state.collect_star_coin(self.world_id, self.level_num, c.star_index)
                    self.engine.state.coins += 5
                    self.engine.audio.play_sfx("clear")
                    self.engine.vfx.emit_burst(c.x, c.y, (255, 230, 70), count=24, speed=220)
                    self.engine.vfx.spawn_text(c.x, c.y - 34, f"MONETA STELLA {c.star_index + 1}/3!", (255, 230, 80), scale=1.25, life=1.4)
                elif c.is_pink_parry:
                    self.player.super_cards = min(5.0, self.player.super_cards + 0.5)
                    self.engine.audio.play_sfx("parry")
                    self.engine.vfx.emit_burst(c.x, c.y, (255, 105, 180), count=8, speed=110)
                else:
                    self.engine.state.coins += 1
                    self.engine.audio.play_sfx("coin")
                    self.engine.vfx.emit_burst(c.x, c.y, (255, 215, 0), count=8, speed=110)

        if self.boss and not self.boss.active and not self.boss.defeated and self.player.x >= self.level.boss_arena_x + 40:
            self.boss.active = True
            if self.world_id == 14 and not self._dario_revealed:
                self._dario_revealed = True
                self.cutscene.start("dario_reveal_pre_boss")
                return

        if self.boss:
            self.boss.update(dt, self.player.x, self.player.y, self.enemy_shots)
            if self.boss.active and not self.boss.defeated and self.player.rect.colliderect(self.boss.rect):
                if self.player.vy > 0 and self.player.y - 16 <= self.boss.rect.top + 26:
                    self.boss.hp -= 8
                    self.boss.hurt_flash = 0.16
                    self.player.vy = -520.0
                    self.player.double_jump_avail = True
                    self.engine.audio.play_sfx("stomp")
                    self.engine.vfx.spawn_text(self.boss.x, self.boss.y - 135, "-8 STOMP!", (255, 215, 0))
                    if self.boss.hp <= 0:
                        self.boss.defeated = True
                        self.enemy_shots.clear()
                        self.engine.audio.play_sfx("clear")
                        self.engine.vfx.add_shake(12.0, 0.4)
                        self.engine.vfx.spawn_text(self.boss.x, self.boss.y - 140, "KNOCKOUT!!", (255, 215, 0), scale=1.5, life=2.0)
                else:
                    self.player.take_damage(self.engine.audio, self.engine.vfx)

        for en in self.enemies:
            if not en.alive:
                continue
            en.update(dt, self.level, self.player.x, self.enemy_shots)
            if not en.alive:
                continue
            if en.hidden_in_tube:
                continue
            if en.kind == "ban_core" and en.core_moving:
                for other in self.enemies:
                    if other is not en and other.alive and en.rect.colliderect(other.rect):
                        other.alive = False
                        self.engine.audio.play_sfx("stomp")
                        self.engine.vfx.emit_burst(other.x, other.y - 20, (255, 215, 0), count=14, speed=180)
                        self.engine.vfx.spawn_text(other.x, other.y - 44, "STRIKE!", (255, 220, 80))
            if self.player.rect.colliderect(en.rect):
                if self.player.star_timer > 0:
                    en.alive = False
                    self.engine.audio.play_sfx("stomp")
                    self.engine.vfx.emit_burst(en.x, en.y - 20, (255, 235, 70), count=18, speed=210)
                    self.engine.vfx.spawn_text(en.x, en.y - 44, "STAR KO!", (255, 240, 90))
                elif self.player.vy > 0 and self.player.y - 16 <= en.rect.top + 18:
                    kick_dir = 1.0 if self.player.x <= en.x else -1.0
                    res = en.stomp(kick_dir)
                    if res == "hurt_player":
                        self.player.take_damage(self.engine.audio, self.engine.vfx)
                    else:
                        self.player.vy = -480.0
                        self.player.double_jump_avail = True
                        self.player.super_cards = min(5.0, self.player.super_cards + 0.35)
                        self.engine.audio.play_sfx("stomp")
                        self.engine.vfx.emit_burst(en.x, en.y - 20, (255, 255, 255), count=12, speed=150)
                else:
                    if en.kind == "ban_core" and not en.core_moving:
                        en.kick(1.0 if self.player.x < en.x else -1.0)
                        self.engine.audio.play_sfx("stomp")
                    else:
                        self.player.take_damage(self.engine.audio, self.engine.vfx)

        # Update Star Powerups (bouncing Mario Starman!)
        alive_stars: list[StarPowerup] = []
        for sp in self.star_powerups:
            if sp.collected:
                continue
            sp.life -= dt
            if sp.life <= 0 or sp.y > self.level.rows * TILE_SIZE + 80:
                continue
            sp.vy = min(700.0, sp.vy + 960.0 * dt)
            nx = sp.x + sp.vx * dt
            col_ahead = int((nx + (18 if sp.vx > 0 else -18)) // TILE_SIZE)
            row_mid = int((sp.y - 18) // TILE_SIZE)
            if self.level.is_solid(col_ahead, row_mid) or nx < 24 or nx > self.level.pixel_width - 24:
                sp.vx = -sp.vx
            else:
                sp.x = nx
            ny = sp.y + sp.vy * dt
            if sp.vy >= 0 and self.level.is_solid(int(sp.x // TILE_SIZE), int(ny // TILE_SIZE)):
                sp.y = float(int(ny // TILE_SIZE) * TILE_SIZE)
                sp.vy = -440.0
            else:
                sp.y = ny
            if math.hypot(sp.x - self.player.x, sp.y - (self.player.y - 28)) < 38:
                sp.collected = True
                self.player.star_timer = 12.0
                self.engine.audio.play_sfx("super")
                self.engine.vfx.emit_burst(sp.x, sp.y, (255, 235, 60), count=28, speed=260)
                self.engine.vfx.spawn_text(self.player.x, self.player.y - 76, "STELLA INVINCIBILE!", (255, 240, 80), scale=1.25, life=1.8)
                continue
            alive_stars.append(sp)
        self.star_powerups = alive_stars

        alive_shots: list[PlayerShot] = []
        for sh in self.player_shots:
            sh.life -= dt
            if sh.life <= 0:
                continue
            sh.x += sh.vx * dt
            sh.y += sh.vy * dt
            hit_any = False
            s_rect = pygame.Rect(int(sh.x - 10), int(sh.y - 10), 20, 20)
            for en in self.enemies:
                if en.alive and not en.hidden_in_tube and s_rect.colliderect(en.rect):
                    en.hp -= sh.damage
                    en.hurt_flash = 0.14
                    self.engine.audio.play_sfx("hit")
                    self.engine.vfx.emit_burst(sh.x, sh.y, sh.col, count=8, speed=130)
                    if en.hp <= 0:
                        en.alive = False
                        self.player.super_cards = min(5.0, self.player.super_cards + 0.25)
                    if not sh.is_super:
                        hit_any = True
                        break
            if not hit_any and self.boss and self.boss.active and not self.boss.defeated:
                if s_rect.colliderect(self.boss.rect):
                    self.boss.hp -= sh.damage
                    self.boss.hurt_flash = 0.10
                    self.player.super_cards = min(5.0, self.player.super_cards + 0.15)
                    self.engine.audio.play_sfx("hit")
                    self.engine.vfx.emit_burst(sh.x, sh.y, sh.col, count=10, speed=160)
                    if self.boss.hp <= 0:
                        self.boss.defeated = True
                        self.enemy_shots.clear()
                        self.engine.audio.play_sfx("clear")
                        self.engine.vfx.add_shake(14.0, 0.45)
                        self.engine.vfx.emit_burst(self.boss.x, self.boss.y - 60, (255, 215, 0), count=50, speed=340)
                        self.engine.vfx.spawn_text(self.boss.x, self.boss.y - 140, "KNOCKOUT!!", (255, 215, 0), scale=1.6, life=2.0)
                    if not sh.is_super:
                        hit_any = True
            if not hit_any:
                alive_shots.append(sh)
        self.player_shots = alive_shots

        alive_ep: list[EnemyProjectile] = []
        for ep in self.enemy_shots:
            ep.life -= dt
            if ep.life <= 0:
                continue
            ep.vy += ep.gravity * dt
            ep.x += ep.vx * dt
            ep.y += ep.vy * dt
            if math.hypot(ep.x - self.player.x, ep.y - (self.player.y - 28)) < 24:
                self.player.take_damage(self.engine.audio, self.engine.vfx)
                continue
            alive_ep.append(ep)
        self.enemy_shots = alive_ep

        if abs(self.player.x - self.level.goal_x) < 42 and abs(self.player.y - self.level.goal_y) < 120:
            if not self.boss or self.boss.defeated:
                self._complete_level()
                return

        min_cam = self.level.boss_arena_x if (self.boss and self.boss.active and not self.boss.defeated) else 0.0
        target_cam = max(min_cam, min(self.level.pixel_width - 1280, self.player.x - 420))
        self.cam_x += (target_cam - self.cam_x) * min(1.0, dt * 8.0)

    def _respawn(self) -> None:
        self.engine.state.deaths += 1
        self.engine.audio.play_sfx("hurt")
        self.player.x = self.player.spawn_x
        self.player.y = self.player.spawn_y
        self.player.vx = 0.0
        self.player.vy = 0.0
        self.player.hp = self.player.max_hp
        self.player.invuln = 1.6
        self.player.star_timer = 0.0
        self.enemy_shots.clear()
        if self.boss and self.boss.active and not self.boss.defeated:
            self.boss.hp = self.boss.max_hp
            self.boss.active = False

    def _complete_level(self) -> None:
        if self._completed:
            return
        self._completed = True
        world = self.engine.db.worlds[self.world_id]
        self.engine.state.mark_level_complete(self.world_id, self.level_num, world.unlock_char)
        self.engine.save_now()
        self.engine.audio.play_sfx("clear")

        if self.level_num == 10:
            if self.world_id == 14:
                self.cutscene.start("ending_rescue", on_done=lambda: self.engine.switch_scene("outro_video", {"replay": False}))
                return
            cs_id = f"world_clear_{self.world_id}"
            next_w = min(14, self.world_id + 1)
            self.engine.state.selected_hero_override = None
            self.engine.switch_scene("world_map", {"world_id": next_w, "level_num": 1, "play_cutscene": cs_id})
        else:
            self.engine.switch_scene("world_map", {"world_id": self.world_id, "level_num": self.level_num + 1})

    def render(self, surface: pygame.Surface) -> None:
        sx, sy = self.engine.vfx.get_shake_offset()
        cx = self.cam_x + sx

        bg = self.engine.assets.world_bgs[self.world_id]
        bg_shift = int((cx * 0.25) % 1280)
        surface.blit(bg, (-bg_shift, sy))
        surface.blit(bg, (1280 - bg_shift, sy))

        tiles = self.engine.assets.world_tiles[self.world_id]
        start_c = max(0, int(cx // TILE_SIZE) - 1)
        end_c = min(self.level.cols, start_c + 29)
        # Decorative pillars / arches ("D") drawn behind foreground interactive elements
        pillar_spr = tiles.get("pillar", tiles["brick"])
        for r in range(self.level.rows):
            for c in range(start_c, end_c):
                if self.level.grid[r][c] == "D":
                    surface.blit(pillar_spr, (int(c * TILE_SIZE - cx), int(r * TILE_SIZE + sy)))

        # Animated Water / Lava Pools in chasm pits
        for wc0, wc1, liq in self.level.water_zones:
            if wc1 < start_c or wc0 > end_c:
                continue
            wx0 = int(wc0 * TILE_SIZE - cx)
            ww = int((wc1 - wc0) * TILE_SIZE)
            wy = int(13 * TILE_SIZE + sy)
            base_col = (24, 148, 224) if liq == "water" else (218, 46, 18)
            crest_col = (145, 236, 255) if liq == "water" else (255, 198, 48)
            pygame.draw.rect(surface, base_col, (wx0, wy + 8, ww, 2 * TILE_SIZE - 8))
            for wave_x in range(0, ww, 16):
                dy_w = int(math.sin(self.t * 4.5 + (wx0 + wave_x) * 0.05) * 3)
                pygame.draw.rect(surface, crest_col, (wx0 + wave_x, wy + 6 + dy_w, 16, 6))

        tile_map = {"B": "brick", "Q": "qblock", "U": "qused", "E": "eblock", "X": "eused", "S": "spike", "P": "bridge"}
        any_secret_revealed = any(sec.revealed for sec in self.level.secrets)
        fake_brick_revealed = None
        if any_secret_revealed:
            fake_brick_revealed = tiles["brick"].copy()
            fake_brick_revealed.set_alpha(95)
        for r in range(self.level.rows):
            for c in range(start_c, end_c):
                ch = self.level.grid[r][c]
                if ch == "G":
                    above_g = r > 0 and self.level.grid[r - 1][c] == "G"
                    if above_g:
                        tkey = "ground"
                    else:
                        left_g = c > 0 and self.level.grid[r][c - 1] == "G"
                        right_g = c + 1 < self.level.cols and self.level.grid[r][c + 1] == "G"
                        if not left_g and "ground_top_l" in tiles:
                            tkey = "ground_top_l"
                        elif not right_g and "ground_top_r" in tiles:
                            tkey = "ground_top_r"
                        else:
                            tkey = "ground_top"
                    surface.blit(tiles[tkey], (int(c * TILE_SIZE - cx), int(r * TILE_SIZE + sy)))
                elif ch == "J":
                    tt = self.trampoline_timers.get((c, r), 0.0)
                    t_frames = self.engine.assets.trampoline_jump_frames
                    if tt > 0 and t_frames:
                        spr = t_frames[int((0.35 - tt) * 20) % len(t_frames)]
                    else:
                        spr = self.engine.assets.trampoline_idle or tiles["qblock"]
                    surface.blit(spr, (int(c * TILE_SIZE - cx), int(r * TILE_SIZE + sy)))
                elif ch == "F":
                    spr = fake_brick_revealed if fake_brick_revealed is not None else tiles["brick"]
                    surface.blit(spr, (int(c * TILE_SIZE - cx), int(r * TILE_SIZE + sy)))
                elif ch in tile_map and tile_map[ch] in tiles:
                    surface.blit(tiles[tile_map[ch]], (int(c * TILE_SIZE - cx), int(r * TILE_SIZE + sy)))

        # Decorative crates & animated fire torches
        crate_spr = self.engine.assets.crate_decor
        fire_frames = self.engine.assets.fire_frames
        fire_spr = fire_frames[int(self.t * 10) % len(fire_frames)] if fire_frames else None
        for dkind, dx, dy in self.level.decorations:
            if dkind == "crate" and crate_spr:
                surface.blit(crate_spr, (int(dx - cx - 22), int(dy - 40 + sy)))
            elif dkind == "fire" and fire_spr:
                surface.blit(fire_spr, (int(dx - cx - 16), int(dy - 64 + sy)))

        # Tube turret monsters MUST be drawn behind/clipped inside the server tubes!
        eframe = int(self.t * 8) % 4
        for en in self.enemies:
            if not en.alive or en.kind != "troll_turret":
                continue
            visible_h = int(en.base_y - (en.y - 48))
            if visible_h > 0:
                espr = self.engine.assets.get_enemy_sprite(en.kind, eframe, en.facing_left, world_id=self.world_id)
                crop_h = min(48, visible_h)
                sub = espr.subsurface(pygame.Rect(0, 0, 48, crop_h))
                surface.blit(sub, (int(en.x - cx - 24), int(en.y - 48 + sy)))

        for p in self.level.pipes:
            px = int(p.x - cx)
            if -120 < px < 1380:
                surface.blit(tiles["pipe_top"], (px, int(p.top_y + sy)))
                for k in range(1, p.height_tiles):
                    surface.blit(tiles["pipe_body"], (px, int(p.top_y + k * TILE_SIZE + sy)))

        # Super Mario Secret Warp Pipes & Portals -> Bonus Minigame Room!
        sp_frames = self.engine.assets.secret_portal_frames
        for portal in self.level.portals:
            px = int(portal.x - cx)
            if -140 < px < 1400:
                if portal.style == "warp_pipe":
                    surface.blit(tiles["warp_pipe_top"], (px, int(portal.top_y + sy)))
                    for k in range(1, portal.height_tiles):
                        surface.blit(tiles["warp_pipe_body"], (px, int(portal.top_y + k * TILE_SIZE + sy)))
                else:
                    glow_r = 44 + int(math.sin(self.t * 6) * 5)
                    pygame.draw.circle(surface, (80, 255, 210), (px + 48, int(portal.top_y + 48 + sy)), glow_r, 4)
                    pygame.draw.circle(surface, (255, 215, 0), (px + 48, int(portal.top_y + 48 + sy)), max(12, glow_r - 12), 3)
                    if sp_frames:
                        ps = sp_frames[int(self.t * 14) % len(sp_frames)]
                        surface.blit(ps, (px + 10, int(portal.top_y + 12 + sy)))

                near_p = abs(self.player.x - (portal.x + 48)) < 96
                star_done = self.engine.state.get_level_stars(self.world_id, self.level_num)[portal.reward_star_index]
                if star_done:
                    badge = "MINIGIOCO ★ OK"
                    bcol = (255, 215, 0)
                elif portal.style == "warp_pipe":
                    badge = "[↓ / GIÙ] TUNNEL SEGRETO!" if near_p else "TUNNEL SEGRETO ↓"
                    bcol = (105, 240, 174)
                else:
                    badge = "[↓ / INVIO] PORTALE SEGRETO!" if near_p else "PORTALE SEGRETO"
                    bcol = (128, 222, 234)
                bob_y = int(math.sin(self.t * 6) * 4)
                ptxt = self.font_sm.render(badge, True, bcol)
                surface.blit(ptxt, ptxt.get_rect(center=(px + 48, int(portal.top_y - 20 + sy + bob_y))))

        # Spinning Sawblade Hazards
        saw_frames = self.engine.assets.saw_frames
        if saw_frames:
            sspr = saw_frames[int(self.t * 18) % len(saw_frames)]
            for saw in self.level.saws:
                surface.blit(sspr, (int(saw.x - cx - 24), int(saw.y - 24 + sy)))

        use_grey = self.world_id in (5, 8, 9, 12, 13, 14)
        mp_frames = self.engine.assets.grey_plat_frames if (use_grey and self.engine.assets.grey_plat_frames) else self.engine.assets.moving_plat_frames
        mp_spr = mp_frames[int(self.t * 10) % len(mp_frames)] if mp_frames else None
        for mp in self.level.moving_platforms:
            r = pygame.Rect(int(mp.x - cx), int(mp.y + sy), int(mp.w), int(mp.h))
            if mp_spr:
                surface.blit(mp_spr, (r.x, r.y))
            else:
                pygame.draw.rect(surface, (255, 193, 7), r)
                pygame.draw.rect(surface, (20, 16, 22), r, 3)

        cp_frames = self.engine.assets.checkpoint_frames
        for cp_idx, (cp_wx, cp_wy) in enumerate(self.level.checkpoints or [(self.level.checkpoint_x, self.level.checkpoint_y)]):
            cpx, cpy = int(cp_wx - cx), int(cp_wy + sy)
            active_cp = cp_idx in self.activated_checkpoints
            if cp_frames:
                cf = cp_frames[int(self.t * 10) % len(cp_frames)] if active_cp else cp_frames[0]
                surface.blit(cf, (cpx - 38, cpy - 76))
            else:
                pygame.draw.line(surface, (230, 235, 245), (cpx, cpy), (cpx, cpy - 72), 4)
                fcol = (105, 240, 174) if active_cp else (160, 170, 190)
                pygame.draw.polygon(surface, fcol, [(cpx, cpy - 72), (cpx + 34, cpy - 58), (cpx, cpy - 44)])

        gx, gy = int(self.level.goal_x - cx), int(self.level.goal_y + sy)
        flag_ready = (not self.boss) or self.boss.defeated
        if self.engine.assets.goal_sprite and flag_ready:
            surface.blit(self.engine.assets.goal_sprite, (gx - 38, gy - 76))
        else:
            pygame.draw.rect(surface, (240, 240, 250), (gx - 3, gy - 140, 6, 140))
            pygame.draw.polygon(surface, (255, 215, 0) if flag_ready else (120, 120, 140), [(gx + 3, gy - 134), (gx + 46, gy - 116), (gx + 3, gy - 98)])

        c_frames = self.engine.assets.world_fruit_frames.get(self.world_id, self.engine.assets.coin_frames)
        coin_spr = c_frames[int(self.t * 14) % len(c_frames)]
        sc_frames = self.engine.assets.star_coin_frames
        sc_spr = sc_frames[int(self.t * 8) % len(sc_frames)]
        saved_stars = self.engine.state.get_level_stars(self.world_id, self.level_num)
        for c in self.level.coins:
            if not c.collected:
                ix, iy = int(c.x - cx), int(c.y + sy + math.sin(self.t * 5 + c.x) * 4)
                if c.star_index is not None:
                    spr = sc_spr
                    if 0 <= c.star_index < len(saved_stars) and saved_stars[c.star_index]:
                        spr = sc_spr.copy()
                        spr.set_alpha(150)
                    surface.blit(spr, (ix - spr.get_width() // 2, iy - spr.get_height() // 2))
                elif c.is_pink_parry:
                    pygame.draw.rect(surface, (255, 255, 255), (ix - 12, iy - 12, 24, 24))
                    pygame.draw.rect(surface, (255, 105, 180), (ix - 9, iy - 9, 18, 18))
                else:
                    surface.blit(coin_spr, (ix - coin_spr.get_width() // 2, iy - coin_spr.get_height() // 2))

        for en in self.enemies:
            if not en.alive or en.kind == "troll_turret":
                continue
            espr = self.engine.assets.get_enemy_sprite(en.kind, eframe, en.facing_left, world_id=self.world_id)
            if en.kind == "wall_crawler" and en.angle_deg != 0.0:
                espr = pygame.transform.rotate(espr, en.angle_deg)
                er = espr.get_rect(center=(int(en.rect.centerx - cx), int(en.rect.centery + sy)))
                surface.blit(espr, er.topleft)
            else:
                surface.blit(espr, (int(en.x - cx - 24), int(en.y - 48 + sy)))

        for sp in self.star_powerups:
            if not sp.collected and self.engine.assets.star_powerup_frames:
                sf = self.engine.assets.star_powerup_frames[int(self.t * 12) % len(self.engine.assets.star_powerup_frames)]
                surface.blit(sf, (int(sp.x - cx - 24), int(sp.y - 42 + sy)))

        if self.world_id == 14 and self.boss:
            cage_x, cage_y = int(self.level.goal_x - cx), int(13 * TILE_SIZE - 96 + sy)
            sard_spr = self.engine.assets.get_hero_sprite("sardina", "idle0", True)
            surface.blit(sard_spr, (cage_x - 32, cage_y + 24))
            if not self.boss.defeated:
                pygame.draw.rect(surface, (220, 230, 245), (cage_x - 36, cage_y, 72, 92), 4)
                for bx in range(cage_x - 24, cage_x + 32, 16):
                    pygame.draw.line(surface, (200, 215, 230), (bx, cage_y), (bx, cage_y + 92), 4)

        if self.boss and not self.boss.defeated:
            world = self.engine.db.worlds[self.world_id]
            style = "shadow_knight" if (self.world_id == 14 and not self._dario_revealed) else world.boss_style
            facing_left = self.player.x < self.boss.x
            bspr = self.engine.assets.get_boss_sprite(
                style, self.world_id, self.t, self.boss.hurt_flash, facing_left,
                is_attacking=self.boss.attack_anim_timer > 0,
            )
            surface.blit(bspr, (int(self.boss.x - cx - bspr.get_width() // 2), int(self.boss.y - bspr.get_height() + 8 + sy)))

        if self.player.star_timer > 0 or self.player.invuln <= 0 or int(self.t * 20) % 2 == 0:
            if self.player.star_timer > 0:
                rainbow = [
                    (255, 224, 60),
                    (80, 240, 255),
                    (255, 110, 220),
                    (120, 255, 130),
                ][int(self.t * 16) % 4]
                aura = pygame.Surface((76, 86), pygame.SRCALPHA)
                pygame.draw.ellipse(aura, (*rainbow, 95), (4, 4, 68, 78))
                surface.blit(aura, (int(self.player.x - cx - 38), int(self.player.y - 76 + sy)))
            hspr = self.engine.assets.get_hero_sprite(self.hero_id, self.player.pose, self.player.facing_left)
            surface.blit(hspr, (int(self.player.x - cx - 32), int(self.player.y - 64 + sy)))

        for sh in self.player_shots:
            sz = 18 if sh.is_super else 10
            pygame.draw.rect(surface, (20, 14, 24), (int(sh.x - cx - sz // 2 - 2), int(sh.y + sy - sz // 2 - 2), sz + 4, sz + 4))
            pygame.draw.rect(surface, sh.col, (int(sh.x - cx - sz // 2), int(sh.y + sy - sz // 2), sz, sz))

        bproj = self.engine.assets.boss_projectile
        for ep in self.enemy_shots:
            if not ep.is_pink and bproj is not None:
                img = pygame.transform.flip(bproj, True, False) if ep.vx > 0 else bproj
                surface.blit(img, (int(ep.x - cx - img.get_width() // 2), int(ep.y + sy - img.get_height() // 2)))
            else:
                col = (255, 105, 180) if ep.is_pink else (255, 64, 48)
                pygame.draw.rect(surface, (255, 255, 255), (int(ep.x - cx - 8), int(ep.y + sy - 8), 16, 16))
                pygame.draw.rect(surface, col, (int(ep.x - cx - 5), int(ep.y + sy - 5), 10, 10))

        self.engine.vfx.render(surface, cx, -sy)
        self.hud.render(
            surface,
            self.player,
            self.hero_id,
            self.engine.db.worlds[self.world_id].name,
            self.level_num,
            self.boss,
            star_states=self.engine.state.get_level_stars(self.world_id, self.level_num),
            world_id=self.world_id,
        )
        if self.player.star_timer > 0:
            star_col = [(255, 224, 60), (80, 240, 255), (255, 110, 220), (120, 255, 130)][int(self.t * 14) % 4]
            badge = pygame.Rect(520, 12, 240, 34)
            pygame.draw.rect(surface, (20, 14, 34), badge, border_radius=10)
            pygame.draw.rect(surface, star_col, badge, 2, border_radius=10)
            st_txt = get_font(18, bold=True).render(f"STELLA INVINCIBILE {self.player.star_timer:.1f}s", True, star_col)
            surface.blit(st_txt, st_txt.get_rect(center=badge.center))
        self.cutscene.render(surface)

        if self.paused:
            self._render_pause(surface)
        self.settings_ui.render(surface)

    def _render_pause(self, surface: pygame.Surface) -> None:
        ov = pygame.Surface((1280, 720), pygame.SRCALPHA)
        ov.fill((8, 10, 22, 210))
        surface.blit(ov, (0, 0))
        card = pygame.Rect(370, 110, 540, 500)
        pygame.draw.rect(surface, (20, 24, 46), card, border_radius=18)
        pygame.draw.rect(surface, (255, 215, 0), card, 3, border_radius=18)

        t = self.font_lg.render("PAUSA", True, (255, 215, 0))
        surface.blit(t, t.get_rect(center=(640, 148)))

        self.pause_rects.clear()
        for idx, (action, label) in enumerate(PAUSE_ITEMS):
            r = pygame.Rect(450, 186 + idx * 54, 380, 44)
            self.pause_rects.append(r)
            sel = idx == self.pause_selected
            is_quit = action == "quit"
            bg = (146, 36, 48) if (sel and is_quit) else ((44, 64, 122) if sel else ((68, 24, 34) if is_quit else (28, 32, 56)))
            pygame.draw.rect(surface, bg, r, border_radius=12)
            pygame.draw.rect(surface, (255, 215, 0) if sel else (84, 96, 140), r, 3 if sel else 1, border_radius=12)
            bt = self.font_btn.render(label, True, (255, 255, 255))
            surface.blit(bt, bt.get_rect(center=r.center))

        hint = self.font_sm.render("D-Pad/Stick/Frecce + [A/Invio] Conferma | [B/Start/ESC] Riprendi", True, (185, 205, 240))
        surface.blit(hint, hint.get_rect(center=(640, 586)))
