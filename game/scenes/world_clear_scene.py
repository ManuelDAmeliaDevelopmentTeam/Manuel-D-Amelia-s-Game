"""Filmato di fine mondo: l'eroe del mondo appena completato bussa alla CAMERA dell'amico da sbloccare,
gli racconta tutto e lo porta con sé nell'avventura.

Struttura (stage): title -> knock -> enter -> talk -> depart -> fade
I dialoghi, le stanze e i testi dei banner sono in data/unlock_scenes.json; il disegno delle camere
(pixel art procedurale con oggetti caratteristici di ogni amico) è in game/scenes/room_art.py.
"""

from __future__ import annotations

import json
import math
from typing import Any

import pygame

from game.core.fonts import get_font, get_title_font
from game.core.scene import BaseScene
from game.paths import get_resource_root
from game.scenes import room_art

W, H = 1280, 720
FEET_Y = 520
SQUAD_FEET_Y = 484
HERO_SCALE = 2.0
SQUAD_SCALE = 1.25
GROUND_BOB = 6
EMOTES = ("!", "?", "heart", "star", "sweat", "dots", "note", "angry")


def _wrap_text(font, text: str, max_w: int) -> list[str]:
    words = text.split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if font.size(trial)[0] <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def load_unlock_scenes() -> dict[str, Any]:
    p = get_resource_root() / "data" / "unlock_scenes.json"
    with open(p, encoding="utf-8") as fh:
        data = json.load(fh)
    return {k: v for k, v in data.items() if not k.startswith("_")}


class WorldClearScene(BaseScene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.scenes_data: dict[str, Any] = load_unlock_scenes()
        self.world_id = 1
        self.next_world = 2
        self.room_key = "manueltrack"
        self.has_door = True
        self.hero_id = "manuel_damelia"
        self.ally_id = "manueltrack"
        self.squad: list[str] = []
        self.title = ""
        self.subtitle = ""
        self.banner = ""
        self.lines: list[dict[str, Any]] = []
        self.line_idx = 0
        self.char_prog = 0.0
        self.auto_hold = 0.0
        self.stage = "title"
        self.stage_t = 0.0
        self.total_t = 0.0
        self.hero_x = 100.0
        self.ally_x = 880.0
        self.hero_target = 520.0
        self.fade = 1.0
        self._knock_played = 0
        self._finishing = False
        self.font_title = get_title_font(28)
        self.font_big = get_title_font(54)
        self.font_sub = get_font(26)
        self.font_speaker = get_font(24)
        self.font_body = get_font(22)
        self.font_hint = get_font(16)
        self._sprite_cache: dict[tuple, pygame.Surface] = {}

    # ------------------------------------------------------------------ setup
    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        payload = payload or {}
        self.world_id = int(payload.get("world_id", 1))
        self.next_world = int(payload.get("next_world", min(14, self.world_id + 1)))
        world = self.engine.db.worlds[self.world_id]
        data = self.scenes_data.get(str(self.world_id))
        if data is None:
            data = {
                "room": "manuel", "hero": world.playable_char, "ally": "manuel_damelia", "title": "UN NUOVO AMICO",
                "subtitle": "", "banner": "NUOVO COMPAGNO!", "lines": [],
            }
        self.room_key = data["room"]
        self.has_door = self.room_key != "predappio_gate"
        self.hero_id = data.get("hero", world.playable_char)
        self.ally_id = data.get("ally", world.unlock_char)
        self.squad = [c for c in data.get("squad", []) if c in self.engine.db.characters]
        self.title = data.get("title", "")
        self.subtitle = data.get("subtitle", "")
        self.banner = data.get("banner", "")
        self.lines = list(data.get("lines", []))
        if not self.lines:
            self.lines = [{"speaker": self.hero_id, "emote": "star", "text": "Eccoci!"}]

        self.line_idx = 0
        self.char_prog = 0.0
        self.auto_hold = 0.0
        self.stage = "title"
        self.stage_t = 0.0
        self.total_t = 0.0
        self.hero_x = 100.0 if self.has_door else -80.0
        self.ally_x = 880.0
        self.hero_target = 520.0
        self.fade = 1.0
        self._knock_played = 0
        self._finishing = False
        self._sprite_cache.clear()
        room_art.build_room(self.room_key)
        self.engine.audio.play_bgm_for_world(self.world_id, 1)

    # ------------------------------------------------------------------ flow
    def _finish(self) -> None:
        if self._finishing:
            return
        self._finishing = True
        self.engine.switch_scene("world_map", {"world_id": self.next_world, "level_num": 1})

    def _squad_positions(self) -> dict[str, tuple[float, float]]:
        pos: dict[str, tuple[float, float]] = {}
        # slot sulla scena che evitano le zone dei due protagonisti (hero ~520, ally ~880)
        slots = [215.0, 285.0, 355.0, 425.0, 640.0, 715.0, 790.0, 1010.0, 1090.0, 1170.0, 1235.0]
        for i, cid in enumerate(self.squad[: len(slots)]):
            pos[cid] = (slots[i], SQUAD_FEET_Y)
        return pos

    def update(self, dt: float) -> None:
        snap = self.engine.input.update(dt)
        self.total_t += dt
        self.stage_t += dt

        if snap.pause_pressed:
            self._finish()
            return

        advance = snap.jump_pressed or snap.confirm_pressed

        if self.stage == "title":
            self.fade = max(0.0, 1.0 - self.stage_t / 0.6) if self.stage_t < 0.6 else 0.0
            if advance and self.stage_t > 0.5 or self.stage_t >= 3.0:
                self.stage = "knock" if self.has_door else "enter"
                self.stage_t = 0.0

        elif self.stage == "knock":
            nk = int(self.stage_t / 0.38)
            if nk > self._knock_played and nk <= 3:
                self._knock_played = nk
                self.engine.audio.play_sfx("stomp")
            if self.stage_t >= 1.6 or (advance and self.stage_t > 0.4):
                self.stage = "enter"
                self.stage_t = 0.0
                self.engine.audio.play_sfx("coin")

        elif self.stage == "enter":
            self.hero_x = min(self.hero_target, self.hero_x + 300.0 * dt)
            if self.hero_x >= self.hero_target or (advance and self.stage_t > 0.5):
                self.hero_x = self.hero_target
                self.stage = "talk"
                self.stage_t = 0.0
                self.char_prog = 0.0
                self.auto_hold = 0.0
                self.engine.audio.play_sfx("menu_move")

        elif self.stage == "talk":
            cur = self.lines[self.line_idx]
            full_len = len(cur["text"])
            if self.char_prog < full_len:
                self.char_prog = min(float(full_len), self.char_prog + 56.0 * dt)
                if advance:
                    self.char_prog = float(full_len)
            else:
                self.auto_hold += dt
                if advance or self.auto_hold >= 5.0:
                    self.line_idx += 1
                    if self.line_idx >= len(self.lines):
                        self.stage = "depart"
                        self.stage_t = 0.0
                        self.engine.audio.play_sfx("clear")
                    else:
                        self.char_prog = 0.0
                        self.auto_hold = 0.0
                        self.engine.audio.play_sfx("menu_move")

        elif self.stage == "depart":
            if self.has_door:
                self.hero_x -= 400.0 * dt
                self.ally_x -= 400.0 * dt
                done = self.hero_x < 120 and self.ally_x < 190
            else:
                self.hero_x = min(640.0, self.hero_x + 130.0 * dt)
                self.ally_x = max(700.0, self.ally_x - 130.0 * dt)
                done = self.stage_t > 2.0
            if self.stage_t > 1.4:
                self.fade = min(1.0, (self.stage_t - 1.4) / 0.7)
            if done or self.stage_t > 3.2 or (advance and self.stage_t > 0.8):
                self._finish()

    # ------------------------------------------------------------------ render helpers
    def _sprite(self, cid: str, pose: str, left: bool, scale: float) -> pygame.Surface:
        key = (cid, pose, left, scale)
        if key not in self._sprite_cache:
            spr = self.engine.assets.get_hero_sprite(cid, pose, left)
            if scale != 1.0:
                spr = pygame.transform.scale(spr, (int(spr.get_width() * scale), int(spr.get_height() * scale)))
            self._sprite_cache[key] = spr
        return self._sprite_cache[key]

    def _draw_char(self, surface, cid, x, feet, scale, pose, left, bob=0.0):
        spr = self._sprite(cid, pose, left, scale)
        # ombra
        sh = pygame.Surface((int(70 * scale), int(14 * scale)), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 90), sh.get_rect())
        surface.blit(sh, (int(x - sh.get_width() / 2), int(feet - sh.get_height() / 2)))
        surface.blit(spr, (int(x - spr.get_width() / 2), int(feet - spr.get_height() - bob)))

    def _draw_emote(self, surface, kind: str, x: float, y: float) -> None:
        bob = math.sin(self.total_t * 6) * 3
        r = pygame.Rect(int(x - 26), int(y - 44 + bob), 52, 42)
        pygame.draw.rect(surface, (255, 255, 255), r, border_radius=12)
        pygame.draw.rect(surface, (20, 14, 24), r, 3, border_radius=12)
        pygame.draw.polygon(surface, (255, 255, 255), [(r.centerx - 7, r.bottom - 2), (r.centerx + 7, r.bottom - 2), (r.centerx, r.bottom + 10)])
        pygame.draw.lines(surface, (20, 14, 24), False, [(r.centerx - 7, r.bottom), (r.centerx, r.bottom + 10), (r.centerx + 7, r.bottom)], 3)
        cx, cy = r.center
        if kind == "heart":
            pygame.draw.circle(surface, (230, 50, 90), (cx - 6, cy - 3), 7)
            pygame.draw.circle(surface, (230, 50, 90), (cx + 6, cy - 3), 7)
            pygame.draw.polygon(surface, (230, 50, 90), [(cx - 13, cy), (cx + 13, cy), (cx, cy + 14)])
        elif kind == "star":
            pygame.draw.polygon(surface, (255, 200, 30), room_art.star_poly(cx, cy + 1, 16))
            pygame.draw.polygon(surface, (20, 14, 24), room_art.star_poly(cx, cy + 1, 16), 2)
        elif kind == "sweat":
            pygame.draw.polygon(surface, (80, 170, 255), [(cx, cy - 14), (cx - 8, cy + 4), (cx + 8, cy + 4)])
            pygame.draw.circle(surface, (80, 170, 255), (cx, cy + 5), 8)
        elif kind == "dots":
            for i in range(3):
                pygame.draw.circle(surface, (20, 14, 24), (cx - 12 + i * 12, cy + 2), 4 if int(self.total_t * 4) % 3 != i else 6)
        elif kind == "note":
            pygame.draw.line(surface, (20, 14, 24), (cx + 4, cy - 12), (cx + 4, cy + 8), 3)
            pygame.draw.line(surface, (20, 14, 24), (cx + 4, cy - 12), (cx + 12, cy - 6), 3)
            pygame.draw.ellipse(surface, (20, 14, 24), (cx - 8, cy + 2, 14, 10))
        elif kind == "angry":
            pygame.draw.line(surface, (210, 40, 40), (cx - 11, cy - 10), (cx - 2, cy - 3), 4)
            pygame.draw.line(surface, (210, 40, 40), (cx + 11, cy - 10), (cx + 2, cy - 3), 4)
            pygame.draw.line(surface, (210, 40, 40), (cx - 8, cy + 8), (cx + 8, cy + 8), 4)
        else:
            col = (230, 50, 50) if kind == "!" else (50, 110, 220)
            ink = (20, 14, 24)
            if kind == "!":
                pygame.draw.rect(surface, ink, (cx - 5, cy - 15, 10, 20))
                pygame.draw.rect(surface, col, (cx - 3, cy - 13, 6, 16))
                pygame.draw.rect(surface, ink, (cx - 5, cy + 8, 10, 8))
                pygame.draw.rect(surface, col, (cx - 3, cy + 10, 6, 4))
            else:
                pygame.draw.arc(surface, ink, (cx - 11, cy - 17, 22, 20), -0.4, math.pi + 0.5, 7)
                pygame.draw.arc(surface, col, (cx - 11, cy - 17, 22, 20), -0.4, math.pi + 0.5, 3)
                pygame.draw.rect(surface, ink, (cx - 3, cy - 3, 8, 8))
                pygame.draw.rect(surface, col, (cx - 1, cy - 1, 4, 4))
                pygame.draw.rect(surface, ink, (cx - 5, cy + 8, 10, 8))
                pygame.draw.rect(surface, col, (cx - 3, cy + 10, 6, 4))

    def _door_progress(self) -> float:
        if not self.has_door:
            return 1.0
        if self.stage == "title":
            return 0.0
        if self.stage == "knock":
            return max(0.0, min(1.0, (self.stage_t - 1.1) / 0.5))
        if self.stage == "enter":
            return 1.0
        if self.stage == "depart":
            return 1.0
        return 1.0

    # ------------------------------------------------------------------ render
    def render(self, surface: pygame.Surface) -> None:
        surface.blit(room_art.build_room(self.room_key), (0, 0))
        room_art.animate_room(surface, self.room_key, self.total_t)
        if self.has_door:
            room_art.door_leaf(surface, self._door_progress())

        speaking_id = None
        if self.stage == "talk":
            speaking_id = self.lines[self.line_idx]["speaker"]

        positions: dict[str, tuple[float, float, float]] = {}
        for cid, (sx, sy) in self._squad_positions().items():
            positions[cid] = (sx, sy, SQUAD_SCALE)
        positions[self.ally_id] = (self.ally_x, FEET_Y, HERO_SCALE)
        positions[self.hero_id] = (self.hero_x, FEET_Y, HERO_SCALE)

        moving = self.stage in ("enter", "depart")
        order = sorted(positions.items(), key=lambda kv: kv[1][1])
        for cid, (px, py, sc) in order:
            is_principal = cid in (self.hero_id, self.ally_id)
            if cid == self.hero_id:
                left = self.stage == "depart" and self.has_door
            elif cid == self.ally_id:
                left = True
            else:
                left = px > 700
            if is_principal and moving:
                pose = ("run0", "run1", "run2", "run3")[int(self.total_t * 12) % 4]
            else:
                pose = ("idle0", "idle1", "idle2")[int((self.total_t + px * 0.01) * 3) % 3]
            if self.stage in ("title", "knock") and cid == self.hero_id:
                continue
            bob = 0.0
            if cid == speaking_id and self.char_prog < len(self.lines[self.line_idx]["text"]):
                bob = abs(math.sin(self.total_t * 14)) * GROUND_BOB
            self._draw_char(surface, cid, px, py, sc, pose, left, bob)

        # emote del personaggio che parla
        if self.stage == "talk" and speaking_id in positions:
            ex, ey, esc = positions[speaking_id]
            emote = self.lines[self.line_idx].get("emote", "")
            if emote:
                self._draw_emote(surface, emote, ex, ey - 64 * esc - 6)

        # TOC TOC
        if self.stage == "knock" and self.stage_t < 1.4:
            n = int(self.stage_t / 0.38)
            if self.stage_t % 0.38 < 0.24 and n < 4:
                shake = int(math.sin(self.total_t * 60) * 3)
                t = get_title_font(40).render("TOC!", True, (255, 235, 90))
                sh = get_title_font(40).render("TOC!", True, (20, 14, 24))
                pos = (room_art.DOOR_RECT.centerx - t.get_width() // 2 + shake, room_art.DOOR_RECT.y - 70 - (n % 2) * 18)
                surface.blit(sh, (pos[0] + 3, pos[1] + 3))
                surface.blit(t, pos)

        # banda titolo
        pygame.draw.rect(surface, (10, 12, 22), (0, 0, W, 62))
        pygame.draw.rect(surface, (255, 215, 0), (0, 60, W, 3))
        header = self.font_title.render(f"MONDO {self.world_id} COMPLETATO!", True, (255, 215, 0))
        surface.blit(header, header.get_rect(center=(W // 2, 31)))
        hint = self.font_hint.render("[SPAZIO / A] Avanti   [ESC / Start] Salta", True, (170, 180, 205))
        surface.blit(hint, (W - hint.get_width() - 16, 22))

        if self.stage == "talk":
            self._render_dialogue(surface)
        elif self.stage == "depart":
            self._render_banner(surface)
        elif self.stage == "title":
            self._render_title_card(surface)

        if self.fade > 0.0:
            ov = pygame.Surface((W, H))
            ov.set_alpha(int(255 * self.fade))
            surface.blit(ov, (0, 0))

    def _render_title_card(self, surface: pygame.Surface) -> None:
        a = 1.0
        if self.stage_t < 0.6:
            a = self.stage_t / 0.6
        elif self.stage_t > 2.4:
            a = max(0.0, (3.0 - self.stage_t) / 0.6)
        dim = pygame.Surface((W, H), pygame.SRCALPHA)
        dim.fill((8, 10, 22, int(190 * a)))
        surface.blit(dim, (0, 0))
        band = pygame.Rect(0, 270, W, 170)
        bs = pygame.Surface(band.size, pygame.SRCALPHA)
        bs.fill((8, 10, 22, int(220 * a)))
        surface.blit(bs, band.topleft)
        t = self.font_big.render(self.title, True, (255, 215, 0))
        t.set_alpha(int(255 * a))
        surface.blit(t, t.get_rect(center=(W // 2, 335)))
        sub = self.font_sub.render(self.subtitle, True, (200, 220, 255))
        sub.set_alpha(int(255 * a))
        surface.blit(sub, sub.get_rect(center=(W // 2, 395)))

    def _render_banner(self, surface: pygame.Surface) -> None:
        a = min(1.0, self.stage_t / 0.4)
        banner = pygame.Rect(200, 90, 880, 78)
        pygame.draw.rect(surface, (18, 24, 44), banner, border_radius=14)
        pygame.draw.rect(surface, (90, 255, 140), banner, 4, border_radius=14)
        msg = self.font_title.render(self.banner, True, (110, 255, 160))
        msg.set_alpha(int(255 * a))
        surface.blit(msg, msg.get_rect(center=banner.center))

    def _render_dialogue(self, surface: pygame.Surface) -> None:
        cur = self.lines[self.line_idx]
        sp_id = cur["speaker"]
        box = pygame.Rect(50, 548, 1180, 158)
        pygame.draw.rect(surface, (14, 16, 32), box, border_radius=16)
        pygame.draw.rect(surface, (255, 215, 0), box, 4, border_radius=16)
        pygame.draw.rect(surface, (255, 255, 255), box.inflate(-14, -14), 1, border_radius=12)

        tx0 = box.x + 32
        chars = self.engine.db.characters
        if sp_id in chars:
            frame = pygame.Rect(box.x + 18, box.y + 18, 122, 122)
            pc = tuple(chars[sp_id].palette.get("primary", [90, 160, 240]))
            pygame.draw.rect(surface, pc, frame, border_radius=10)
            port = pygame.transform.scale(self.engine.assets.get_portrait(sp_id), (114, 114))
            surface.blit(port, (frame.x + 4, frame.y + 4))
            pygame.draw.rect(surface, (20, 14, 24), frame, 3, border_radius=10)
            tx0 = box.x + 164
            name = chars[sp_id].name
        else:
            name = sp_id.title()
            pc = (110, 235, 255)

        tag = self.font_speaker.render(name, True, (20, 14, 24))
        tag_r = pygame.Rect(tx0 - 6, box.y + 10, tag.get_width() + 24, 34)
        pygame.draw.rect(surface, tuple(min(255, c + 40) for c in pc), tag_r, border_radius=10)
        pygame.draw.rect(surface, (20, 14, 24), tag_r, 3, border_radius=10)
        surface.blit(tag, (tag_r.x + 12, tag_r.y + 5))

        shown = cur["text"][: int(self.char_prog)]
        for idx, ln in enumerate(_wrap_text(self.font_body, shown, box.right - tx0 - 36)[:3]):
            surf = self.font_body.render(ln, True, (245, 245, 252))
            surface.blit(surf, (tx0, box.y + 54 + idx * 30))

        cnt = self.font_hint.render(f"{self.line_idx + 1}/{len(self.lines)}", True, (170, 180, 205))
        surface.blit(cnt, (box.right - cnt.get_width() - 20, box.y + 14))
        if self.char_prog >= len(cur["text"]):
            ax, ay = box.right - 34, box.bottom - 26 + int(math.sin(self.total_t * 8) * 3)
            pygame.draw.polygon(surface, (255, 215, 0), [(ax - 9, ay - 6), (ax + 9, ay - 6), (ax, ay + 7)])
