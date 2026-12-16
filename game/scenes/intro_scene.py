"""Video introduttivo (prima di ogni nuova campagna): call Discord -> pensiero di Dario -> rapimento -> litigio Bounty vs Manuel.

Il copione sta in data/intro_cinematic.json (vedi il campo "_doc"). Fasi:
    call1   -> call Discord con tutti e 14, chiacchiere normali, battuta di Sardina su Ruggio
    thought -> primo piano su Dario, nuvoletta del pensiero
    abduct  -> scena notturna: un rapitore MASCHERATO porta Sardina al Castello di Predappio
    call2   -> la call senza Sardina/Dario: tutti litigano su quale sia il miglior server, poi se ne vanno
    outro   -> resta solo Manuel D'Amelia e decide di riunire la compagnia
    card    -> titolo finale e passaggio alla mappa dei mondi
"""

from __future__ import annotations

import json
import math
import random
from typing import Any

import pygame

from game.core.assets import _draw_pixel_grid
from game.core.fonts import get_font, get_title_font
from game.core.scene import BaseScene
from game.paths import get_resource_root

W, H = 1280, 720
TILE_W, TILE_H, GAP = 232, 150, 16
GRID_X0, GRID_Y0 = 28, 80
GROUND_Y = 560
CASTLE_X = 2620
ABDUCT_LEN = 16.4
CARD_LEN = 4.2

DISCORD_BG = (30, 31, 34)
DISCORD_TILE = (43, 45, 49)
SPEAK_GREEN = (35, 165, 89)
COL_MANUEL = (255, 213, 79)
COL_BOUNTY = (255, 112, 67)

# Rapitore MASCHERATO (volutamente irriconoscibile): cappuccio viola scuro, maschera bianca, sciarpa rossa.
KIDNAPPER_GRID = [
    "....OOOOOOOO....",
    "...OPPPPPPPPO...",
    "..OPPPPPPPPPPO..",
    "..OPPWWWWWWPPO..",
    "..OPWKKWWKKWPO..",
    "..OPWWWWWWWWPO..",
    "..OPPWWKKWWPPO..",
    "...OPPWWWWPPO...",
    "..OORRRRRRRROO..",
    ".OPPPRRRRRRPPPO.",
    ".OPPPPPPPPPPPPO.",
    ".OPPPPPPPPPPPPO.",
    "..OPPPPOOPPPPO..",
    "..OPPPO..OPPPO..",
    "..OPPO....OPPO..",
    "..OOOO....OOOO..",
]
KIDNAPPER_CMAP = {
    ".": None,
    "O": (14, 10, 20),
    "P": (46, 28, 66),
    "W": (240, 240, 245),
    "K": (14, 10, 20),
    "R": (200, 30, 50),
}


def _wrap(font, text: str, max_w: int) -> list[str]:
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


class IntroScene(BaseScene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.script: dict[str, Any] = {}
        self.stage = "call1"
        self.stage_t = 0.0
        self.lines: list[dict[str, Any]] = []
        self.line_idx = 0
        self.char_prog = 0.0
        self.hold = 0.0
        self.voice_t = 0.0
        self.replay = False
        self.finished = False
        self.fade_in = 0.0
        self.vs_t = 0.0
        self.solo = False
        self.tiles: dict[str, dict[str, Any]] = {}
        self.order: list[str] = []
        self.portraits: dict[str, pygame.Surface] = {}
        self.portraits_grey: dict[str, pygame.Surface] = {}
        self.visited: list[str] = []
        self.thought_prog = 0.0
        self.thought_hold = 0.0
        self._abd_flags: set[str] = set()
        self._dust_t = 0.0
        self._rng = random.Random(11)
        self.night = pygame.Surface((W, H), pygame.SRCALPHA)
        self.night.fill((8, 12, 42, 150))
        self.kidnapper = pygame.transform.scale(_draw_pixel_grid(KIDNAPPER_GRID, KIDNAPPER_CMAP, scale=1), (64, 64))
        self.kidnapper_l = pygame.transform.flip(self.kidnapper, True, False)

        self.f_name = get_font(22)
        self.f_text = get_font(28)
        self.f_small = get_font(17)
        self.f_title = get_title_font(30)
        self.f_big = get_title_font(64)
        self.f_huge = get_title_font(110)
        self.f_excl = get_font(72)

    # ------------------------------------------------------------------ setup
    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        payload = payload or {}
        self.replay = bool(payload.get("replay", False))
        path = get_resource_root() / "data" / "intro_cinematic.json"
        self.script = json.loads(path.read_text(encoding="utf-8"))

        db = self.engine.db
        self.order = list(db.character_order)
        for cid in self.order:
            por = self.engine.assets.get_portrait(cid)
            self.portraits[cid] = pygame.transform.scale(por, (96, 96))
            grey = self.portraits[cid].copy()
            grey.fill((85, 85, 95), special_flags=pygame.BLEND_RGB_MULT)
            self.portraits_grey[cid] = grey
        self.tiles = {
            cid: {"alive": 1.0, "present": True, "side": None, "tense": False, "missing": False, "afk": False}
            for cid in self.order
        }
        self.finished = False
        self.solo = False
        self.vs_t = 0.0
        self.visited = []
        self._abd_flags = set()
        self.thought_prog = 0.0
        self.thought_hold = 0.0
        self.engine.vfx.texts.clear()
        self.engine.vfx.particles.clear()
        self._begin_stage("call1")

    def _begin_stage(self, stage: str) -> None:
        self.stage = stage
        self.stage_t = 0.0
        self.fade_in = 0.55
        self.visited.append(stage)
        audio = self.engine.audio
        if stage == "call1":
            audio.play_bgm("explore_chill")
            self.lines = self.script["call1"]
            self._start_line(0)
        elif stage == "thought":
            audio.play_bgm("explore_night")
            self.thought_prog = 0.0
            self.thought_hold = 0.0
        elif stage == "abduct":
            audio.play_bgm("action_hard")
            self._abd_flags = set()
            self._dust_t = 0.0
        elif stage == "call2":
            audio.play_bgm("explore_quirky")
            self.tiles["sardina"]["missing"] = True
            self.tiles["dario"]["afk"] = True
            self.tiles["dario"]["tense"] = False
            self.lines = self.script["call2"]
            self._start_line(0)
        elif stage == "outro":
            audio.play_bgm("explore_chill")
            self.lines = self.script["outro"]
            self._start_line(0)
        elif stage == "card":
            audio.play_bgm("explore")

    def _start_line(self, idx: int) -> None:
        self.line_idx = idx
        self.char_prog = 0.0
        self.hold = 0.0
        self.voice_t = 0.0
        if idx >= len(self.lines):
            self._stage_done()
            return
        ln = self.lines[idx]
        if ln.get("sfx"):
            self.engine.audio.play_sfx(ln["sfx"])
        if "system" in ln:
            leave = ln.get("leave")
            if leave and leave in self.tiles:
                self.tiles[leave]["present"] = False
            return
        sp = ln.get("speaker")
        if ln.get("side") and sp in self.tiles:
            self.tiles[sp]["side"] = ln["side"]
            self.engine.audio.play_sfx("coin")
        if ln.get("mark") == "dario_tense":
            self.tiles["dario"]["tense"] = True
        if ln.get("event") == "vs":
            self.vs_t = 2.8
            self.engine.vfx.add_shake(7.0, 0.5)
        if ln.get("event") == "solo":
            self.solo = True

    def _stage_done(self) -> None:
        nxt = {"call1": "thought", "thought": "abduct", "abduct": "call2", "call2": "outro", "outro": "card"}
        if self.stage == "card":
            self._finish()
        else:
            self._begin_stage(nxt[self.stage])

    def _finish(self) -> None:
        if self.finished:
            return
        self.finished = True
        if self.replay:
            self.engine.switch_scene("title")
            return
        self.engine.state.seen_cutscenes.add("intro_story")  # il video sostituisce il vecchio prologo testuale
        self.engine.switch_scene("world_map", {"world_id": 1, "level_num": 1})

    # ----------------------------------------------------------------- update
    def update(self, dt: float) -> None:
        if self.finished:
            return
        self.stage_t += dt
        self.fade_in = max(0.0, self.fade_in - dt)
        self.vs_t = max(0.0, self.vs_t - dt)
        snap = self.engine.input.update(dt)

        if snap.pause_pressed or snap.cancel_pressed:
            self._finish()
            return

        for st in self.tiles.values():
            target = 1.0 if st["present"] else 0.0
            st["alive"] += max(-dt * 2.8, min(dt * 2.8, target - st["alive"]))

        if self.stage in ("call1", "call2", "outro"):
            self._update_lines(dt, snap.confirm_pressed)
        elif self.stage == "thought":
            text = self.script["dario_thought"]
            if self.thought_prog < len(text):
                self.thought_prog = min(len(text), self.thought_prog + dt * 26)
                self._bleep(dt, "dario")
                if snap.confirm_pressed:
                    self.thought_prog = len(text)
            else:
                self.thought_hold += dt
                if snap.confirm_pressed or self.thought_hold > 2.6:
                    self._stage_done()
        elif self.stage == "abduct":
            self._update_abduction(dt)
            if self.stage_t >= ABDUCT_LEN:
                self._stage_done()
        elif self.stage == "card":
            if snap.confirm_pressed or self.stage_t >= CARD_LEN:
                self._finish()

    def _bleep(self, dt: float, cid: str) -> None:
        self.voice_t -= dt
        if self.voice_t <= 0.0:
            self.voice_t = 0.07
            ch = self.engine.db.characters.get(cid)
            self.engine.audio.play_voice_bleep(ch.voice_pitch if ch else 1.0)

    def _update_lines(self, dt: float, confirm: bool) -> None:
        if self.line_idx >= len(self.lines):
            return
        ln = self.lines[self.line_idx]
        if "system" in ln:
            self.hold += dt
            if self.hold >= 0.55 or confirm:
                self._start_line(self.line_idx + 1)
            return
        text = ln["text"]
        if self.char_prog < len(text):
            self.char_prog = min(len(text), self.char_prog + dt * 44)
            self._bleep(dt, ln["speaker"])
            if confirm:
                self.char_prog = len(text)
        else:
            self.hold += dt
            if confirm or self.hold >= 1.0 + len(text) * 0.008:
                self._start_line(self.line_idx + 1)

    # ------------------------------------------------------- abduction timeline
    @staticmethod
    def _sardina_x(t: float) -> float:
        return 300.0 + 90.0 * min(t, 4.2)

    def _abduction_state(self, t: float) -> dict[str, Any]:
        """Posizioni (coordinate mondo) di Sardina e rapitore in funzione del tempo della scena."""
        grab_x = self._sardina_x(5.0)
        end_run = 5.8 + (CASTLE_X - 40 - grab_x) / 320.0
        sx = self._sardina_x(t)
        kx: float | None = None
        if t < 3.5:
            pass  # il rapitore non si vede ancora
        elif t < 5.0:
            kx = sx - 520.0 + (t - 3.5) / 1.5 * 490.0  # si avvicina da dietro
        elif t < 5.8:
            kx = grab_x - 30.0 + (t - 5.0) * 4.0  # la afferra
            sx = grab_x + 6.0 + math.sin(t * 40) * 3.0
        elif t < end_run:
            kx = sx = grab_x + (t - 5.8) * 320.0  # corsa verso il castello
        else:
            kx = sx = CASTLE_X - 40 + (t - end_run) * 90.0  # entra dal portone
        return {
            "sx": sx,
            "kx": kx,
            "carry": t >= 5.8,
            "inside": t >= end_run + 0.55,
            "gate_open": t < end_run + 0.9,
            "end_run": end_run,
        }

    def _cam_x(self, t: float, st: dict[str, Any]) -> float:
        ref = st["kx"] if (st["carry"] and st["kx"] is not None) else st["sx"]
        return max(0.0, min(CASTLE_X - 640.0, ref - 420.0))

    def _update_abduction(self, dt: float) -> None:
        t = self.stage_t
        st = self._abduction_state(t)
        fl = self._abd_flags
        audio = self.engine.audio
        if t >= 4.1 and "notice" not in fl:
            fl.add("notice")
            audio.play_sfx("hit")
        if t >= 5.0 and "grab" not in fl:
            fl.add("grab")
            audio.play_sfx("vine_boom")
            self.engine.vfx.add_shake(9.0, 0.4)
            self.engine.vfx.emit_burst(st["sx"], GROUND_Y - 34, (255, 255, 255), count=24, speed=220)
        if t >= 5.1 and "shout" not in fl:
            fl.add("shout")
            audio.play_sfx("hurt")
        end_run = st["end_run"]
        if t >= end_run + 0.9 and "slam" not in fl:
            fl.add("slam")
            audio.play_sfx("stomp")
            self.engine.vfx.add_shake(12.0, 0.55)
        if t >= end_run + 1.9 and "flash" not in fl:
            fl.add("flash")
            audio.play_sfx("super")
        # polvere durante la corsa
        if st["carry"] and not st["inside"]:
            self._dust_t -= dt
            if self._dust_t <= 0.0:
                self._dust_t = 0.09
                self.engine.vfx.emit_burst(st["kx"] - 24, GROUND_Y - 4, (205, 205, 220), count=3, speed=70)

    # ----------------------------------------------------------------- render
    def render(self, surface: pygame.Surface) -> None:
        if self.stage in ("call1", "call2", "outro"):
            self._render_call(surface)
            self._render_subtitle(surface)
        elif self.stage == "thought":
            self._render_call(surface, dim=True)
            self._render_thought(surface)
        elif self.stage == "abduct":
            self._render_abduction(surface)
        else:
            self._render_card(surface)

        if self.fade_in > 0.0:
            veil = pygame.Surface((W, H))
            veil.set_alpha(int(255 * min(1.0, self.fade_in / 0.55)))
            surface.blit(veil, (0, 0))

        hint = self.f_small.render("[INVIO / Click / A] Avanza     [ESC / Start] Salta il video", True, (170, 175, 190))
        surface.blit(hint, (W - hint.get_width() - 22, H - 26))

    # --- chiamata Discord ---------------------------------------------------
    def _tile_rect(self, idx: int) -> pygame.Rect:
        row, col = divmod(idx, 5)
        in_row = 5 if row < 2 else max(1, len(self.order) - 10)
        x0 = GRID_X0 + int((5 - in_row) * (TILE_W + GAP) / 2)
        return pygame.Rect(x0 + col * (TILE_W + GAP), GRID_Y0 + row * (TILE_H + GAP), TILE_W, TILE_H)

    def _current_speaker(self) -> str | None:
        if self.stage not in ("call1", "call2", "outro") or self.line_idx >= len(self.lines):
            return None
        return self.lines[self.line_idx].get("speaker")

    def _draw_tile(self, surface: pygame.Surface, cid: str, rect: pygame.Rect, speaking: bool, big: bool = False) -> None:
        st = self.tiles[cid]
        char = self.engine.db.characters[cid]
        sec = tuple(char.palette["secondary"])
        local = pygame.Surface(rect.size, pygame.SRCALPHA)
        r = local.get_rect()
        pygame.draw.rect(local, DISCORD_TILE, r, border_radius=12)
        dark = (sec[0] // 6 + 18, sec[1] // 6 + 18, sec[2] // 6 + 20)
        pygame.draw.circle(local, dark, (r.centerx, int(r.h * 0.43)), int(r.h * (0.36 if not big else 0.4)))

        grey = st["missing"] or st["afk"]
        if big:
            por = pygame.transform.scale(self.engine.assets.get_portrait(cid), (200, 200))
        else:
            por = self.portraits_grey[cid] if grey else self.portraits[cid]
        local.blit(por, por.get_rect(center=(r.centerx, int(r.h * 0.43))))

        name = char.name
        nt = self.f_name.render(name, True, (255, 255, 255))
        pill = pygame.Rect(8, r.h - 34, nt.get_width() + 18, 26)
        pygame.draw.rect(local, (0, 0, 0, 165), pill, border_radius=8)
        local.blit(nt, (pill.x + 9, pill.y + 1))

        if st["missing"]:
            q = self.f_title.render("?", True, (230, 90, 90))
            local.blit(q, q.get_rect(center=(r.centerx, int(r.h * 0.43))))
            tag = self.f_small.render("NON RISPONDE", True, (255, 255, 255))
            tr = tag.get_rect(topright=(r.w - 8, 8))
            pygame.draw.rect(local, (150, 40, 50), tr.inflate(12, 6), border_radius=6)
            local.blit(tag, tr)
        elif st["afk"]:
            tag = self.f_small.render("AFK", True, (255, 255, 255))
            tr = tag.get_rect(topright=(r.w - 8, 8))
            pygame.draw.rect(local, (88, 92, 104), tr.inflate(12, 6), border_radius=6)
            local.blit(tag, tr)
        elif st["side"]:
            col = COL_MANUEL if st["side"] == "manuel" else COL_BOUNTY
            label = "TEAM MANUEL" if st["side"] == "manuel" else "TEAM BOUNTY"
            tag = self.f_small.render(label, True, (20, 16, 24))
            tr = tag.get_rect(topright=(r.w - 8, 8))
            pygame.draw.rect(local, col, tr.inflate(12, 6), border_radius=6)
            local.blit(tag, tr)
            pygame.draw.rect(local, col, r, 3, border_radius=12)

        if st["tense"] and cid == "dario":
            pulse = 2 + int(abs(math.sin(self.stage_t * 6)) * 3)
            pygame.draw.rect(local, (220, 40, 50), r, pulse, border_radius=12)
        if speaking:
            w = 4 + int(abs(math.sin(self.stage_t * 9)) * 2)
            pygame.draw.rect(local, SPEAK_GREEN, r, w, border_radius=12)

        local.set_alpha(int(255 * max(0.0, min(1.0, st["alive"]))))
        surface.blit(local, rect.topleft)

    def _render_call(self, surface: pygame.Surface, dim: bool = False) -> None:
        surface.fill(DISCORD_BG)
        pygame.draw.rect(surface, (24, 25, 28), (0, 0, W, 62))
        pygame.draw.circle(surface, SPEAK_GREEN, (34, 31), 8)
        title = self.f_name.render(self.script.get("call_title", "# call-vocale"), True, (225, 228, 235))
        surface.blit(title, (54, 18))
        present = sum(1 for cid, s in self.tiles.items() if s["present"] and not s["missing"] and not s["afk"])
        if self.solo:
            present = 1
        cnt = self.f_name.render(f"{present} in chiamata", True, (150, 155, 168))
        surface.blit(cnt, (W - cnt.get_width() - 26, 18))

        speaker = self._current_speaker()
        jx = jy = 0
        if self.vs_t > 1.4:
            jx, jy = self._rng.randint(-4, 4), self._rng.randint(-3, 3)

        if self.solo:
            msg = self.f_small.render("La stanza vocale si è svuotata...", True, (150, 155, 168))
            surface.blit(msg, msg.get_rect(center=(W // 2, 118)))
            self._draw_tile(surface, "manuel_damelia", pygame.Rect(420, 150, 440, 330), speaker == "manuel_damelia", big=True)
        else:
            for idx, cid in enumerate(self.order):
                rc = self._tile_rect(idx).move(jx, jy)
                if self.tiles[cid]["alive"] <= 0.01:
                    pygame.draw.rect(surface, (36, 38, 42), rc, 2, border_radius=12)
                    continue
                self._draw_tile(surface, cid, rc, speaker == cid)

        if self.vs_t > 0.0:
            a = min(1.0, self.vs_t / 0.5, (2.8 - self.vs_t) / 0.25 + 0.0)
            band = pygame.Surface((W, 190), pygame.SRCALPHA)
            band.fill((0, 0, 0, int(215 * max(0.0, min(1.0, a)))))
            surface.blit(band, (0, 200))
            left = self.f_big.render("SERVER DI MANUEL", True, COL_MANUEL)
            right = self.f_big.render("BOUNTY", True, COL_BOUNTY)
            vs = self.f_huge.render("VS", True, (240, 50, 60))
            scale = 1.0 + abs(math.sin(self.stage_t * 10)) * 0.08
            vs = pygame.transform.scale(vs, (int(vs.get_width() * scale), int(vs.get_height() * scale)))
            surface.blit(left, left.get_rect(midright=(W // 2 - 90, 295)))
            surface.blit(right, right.get_rect(midleft=(W // 2 + 90, 295)))
            surface.blit(vs, vs.get_rect(center=(W // 2, 295)))

        if dim:
            veil = pygame.Surface((W, H), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 200))
            surface.blit(veil, (0, 0))

    def _render_subtitle(self, surface: pygame.Surface) -> None:
        if self.line_idx >= len(self.lines):
            return
        ln = self.lines[self.line_idx]
        box = pygame.Surface((1224, 110), pygame.SRCALPHA)
        pygame.draw.rect(box, (16, 17, 20, 235), box.get_rect(), border_radius=14)
        if "system" in ln:
            pygame.draw.rect(box, (120, 124, 136), box.get_rect(), 2, border_radius=14)
            surface.blit(box, (28, 574))
            t = self.f_text.render("\u2192 " + ln["system"], True, (255, 140, 130))
            surface.blit(t, t.get_rect(center=(W // 2, 630)))
            return
        char = self.engine.db.characters[ln["speaker"]]
        col = tuple(char.palette["secondary"])
        pygame.draw.rect(box, col, box.get_rect(), 3, border_radius=14)
        surface.blit(box, (28, 574))
        nm = self.f_name.render(char.name, True, col)
        surface.blit(nm, (52, 584))
        shown = ln["text"][: int(self.char_prog)]
        for i, row in enumerate(_wrap(self.f_text, shown, 1150)[:2]):
            surface.blit(self.f_text.render(row, True, (240, 242, 248)), (52, 614 + i * 32))

    # --- pensiero di Dario ----------------------------------------------------
    def _render_thought(self, surface: pygame.Surface) -> None:
        pulse = abs(math.sin(self.stage_t * 3.2))
        red = pygame.Surface((W, H), pygame.SRCALPHA)
        red.fill((90, 0, 12, int(40 + pulse * 55)))
        surface.blit(red, (0, 0))

        cx, cy = 360, 470
        aura = pygame.Surface((420, 420), pygame.SRCALPHA)
        pygame.draw.circle(aura, (220, 40, 50, int(60 + pulse * 60)), (210, 210), 190)
        surface.blit(aura, aura.get_rect(center=(cx, cy)))
        por = pygame.transform.scale(self.engine.assets.get_portrait("dario"), (240, 240))
        surface.blit(por, por.get_rect(center=(cx, cy)))
        frame = pygame.Rect(0, 0, 252, 252)
        frame.center = (cx, cy)
        pygame.draw.rect(surface, (220, 40, 50), frame, 4)
        nm = self.f_name.render("Dario", True, (255, 255, 255))
        surface.blit(nm, nm.get_rect(center=(cx, cy + 148)))

        # nuvoletta del pensiero + puntini
        for i, (px, py, pr) in enumerate([(500, 370, 9), (545, 330, 14), (600, 285, 20)]):
            pygame.draw.circle(surface, (245, 245, 250), (px, py), pr)
            pygame.draw.circle(surface, (20, 14, 24), (px, py), pr, 3)
        bubble = pygame.Rect(560, 80, 660, 200)
        for dx, dy, rw, rh in [(0, 30, 260, 130), (190, 0, 280, 130), (380, 30, 280, 130), (120, 80, 420, 120), (0, 60, 200, 110), (460, 60, 200, 110)]:
            pygame.draw.ellipse(surface, (20, 14, 24), pygame.Rect(bubble.x + dx - 4, bubble.y + dy - 4, rw + 8, rh + 8))
        for dx, dy, rw, rh in [(0, 30, 260, 130), (190, 0, 280, 130), (380, 30, 280, 130), (120, 80, 420, 120), (0, 60, 200, 110), (460, 60, 200, 110)]:
            pygame.draw.ellipse(surface, (248, 248, 252), pygame.Rect(bubble.x + dx, bubble.y + dy, rw, rh))
        shown = self.script["dario_thought"][: int(self.thought_prog)]
        for i, row in enumerate(_wrap(self.f_text, shown, 520)[:4]):
            surface.blit(self.f_text.render(row, True, (40, 24, 48)), (bubble.x + 70, bubble.y + 40 + i * 34))

    # --- rapimento -----------------------------------------------------------
    def _draw_castle(self, surface: pygame.Surface, gx: int, gate_open: bool) -> None:
        stone, dark, light = (62, 50, 78), (38, 30, 52), (92, 76, 110)
        red = (170, 28, 48)
        gy = GROUND_Y

        def battlements(x: int, y: int, w: int) -> None:
            for bx in range(x, x + w, 24):
                pygame.draw.rect(surface, stone, (bx, y - 16, 14, 16))
                pygame.draw.rect(surface, dark, (bx, y - 16, 14, 16), 2)

        def block(x: int, y: int, w: int, h: int) -> None:
            pygame.draw.rect(surface, stone, (x, y, w, h))
            for ly in range(y + 32, y + h, 32):
                pygame.draw.line(surface, dark, (x, ly), (x + w, ly), 3)
            pygame.draw.rect(surface, light, (x, y, 6, h))
            pygame.draw.rect(surface, dark, (x, y, w, h), 4)

        block(gx - 176, gy - 300, 352, 300)
        battlements(gx - 176, gy - 300, 352)
        for tx, th in ((gx - 290, 430), (gx + 186, 430)):
            block(tx, gy - th, 104, th)
            battlements(tx, gy - th, 104)
        block(gx - 56, gy - 440, 112, 440)
        pygame.draw.polygon(surface, red, [(gx - 72, gy - 440), (gx, gy - 560), (gx + 72, gy - 440)])
        pygame.draw.polygon(surface, dark, [(gx - 72, gy - 440), (gx, gy - 560), (gx + 72, gy - 440)], 4)
        wave = int(math.sin(self.stage_t * 5) * 6)
        for fx in (gx - 238, gx + 238):
            pygame.draw.rect(surface, (24, 18, 30), (fx - 3, gy - 520, 6, 90))
            pygame.draw.polygon(surface, red, [(fx + 3, gy - 520), (fx + 52 + wave, gy - 504), (fx + 3, gy - 486)])
        for wx, wy in ((gx - 262, gy - 360), (gx + 214, gy - 360), (gx - 22, gy - 380), (gx - 120, gy - 230), (gx + 84, gy - 230)):
            glow = (255, 205 + int(abs(math.sin(self.stage_t * 4 + wx)) * 40), 90)
            pygame.draw.rect(surface, (20, 14, 24), (wx - 4, wy - 4, 36, 52))
            pygame.draw.rect(surface, glow, (wx, wy, 28, 44))
        # portone
        gate = pygame.Rect(gx - 56, gy - 128, 112, 128)
        pygame.draw.rect(surface, (12, 8, 18) if gate_open else (96, 60, 36), gate)
        if not gate_open:
            for px in range(gate.x + 14, gate.right, 28):
                pygame.draw.line(surface, (60, 36, 22), (px, gate.y), (px, gate.bottom), 4)
            pygame.draw.circle(surface, (255, 215, 0), (gate.right - 16, gate.centery), 6)
        pygame.draw.rect(surface, (20, 14, 24), gate, 4)
        sign = self.f_small.render("PREDAPPIO", True, (255, 215, 0))
        surface.blit(sign, sign.get_rect(center=(gx, gy - 148)))

    def _render_abduction(self, surface: pygame.Surface) -> None:
        t = self.stage_t
        st = self._abduction_state(t)
        cam = self._cam_x(t, st)
        sx_off, sy_off = self.engine.vfx.get_shake_offset()

        bg = self.engine.assets.world_bgs[13]
        shift = int((cam * 0.25) % W)
        surface.blit(bg, (-shift, 0))
        surface.blit(bg, (W - shift, 0))
        surface.blit(self.night, (0, 0))
        for i in range(34):
            x = (i * 131 + 57) % W
            y = (i * 71 + 23) % 330
            if int(t * 3 + i) % 4:
                pygame.draw.rect(surface, (230, 236, 255), (x, y, 3, 3))
        tiles = self.engine.assets.world_tiles[13]
        off = int(cam) % 48
        for c in range(-1, 28):
            x = c * 48 - off + sx_off
            surface.blit(tiles["ground_top"], (x, GROUND_Y + sy_off))
            surface.blit(tiles["ground"], (x, GROUND_Y + 48 + sy_off))
            surface.blit(tiles["ground"], (x, GROUND_Y + 96 + sy_off))

        for lx in range(300, CASTLE_X, 560):
            px = int(lx - cam) + sx_off
            pygame.draw.rect(surface, (40, 40, 54), (px - 4, GROUND_Y - 170, 8, 170))
            pygame.draw.rect(surface, (40, 40, 54), (px - 4, GROUND_Y - 170, 36, 8))
            flick = 200 + int(abs(math.sin(t * 7 + lx)) * 40)
            pygame.draw.rect(surface, (255, flick, 120), (px + 20, GROUND_Y - 162, 18, 14))
            halo = pygame.Surface((160, 160), pygame.SRCALPHA)
            pygame.draw.circle(halo, (255, 220, 120, 34), (80, 80), 78)
            surface.blit(halo, (px + 29 - 80, GROUND_Y - 154 - 80))

        self._draw_castle(surface, int(CASTLE_X - cam) + sx_off, st["gate_open"])

        # Sardina + rapitore
        run_t = int(t * 12) % 4
        if st["kx"] is None or (not st["carry"] and t < 5.0):
            sx = int(st["sx"] - cam)
            if t < 4.2:
                pose, left = f"run{run_t}", False
            else:
                pose, left = "idle0", True
            spr = self.engine.assets.get_hero_sprite("sardina", pose, left)
            surface.blit(spr, (sx - 32 + sx_off, GROUND_Y - 64 + sy_off))
            if 4.1 <= t < 5.0:
                ex = self.f_excl.render("!", True, (255, 60, 70))
                surface.blit(ex, ex.get_rect(center=(sx, GROUND_Y - 96 - int(abs(math.sin(t * 14)) * 8))))
            if st["kx"] is not None:
                kx = int(st["kx"] - cam)
                bob = int(abs(math.sin(t * 16)) * 6)
                surface.blit(self.kidnapper, (kx - 32 + sx_off, GROUND_Y - 64 - bob + sy_off))
        elif not st["carry"]:
            # presa: i due si scuotono
            sx = int(st["sx"] - cam)
            spr = self.engine.assets.get_hero_sprite("sardina", "jump0", True)
            surface.blit(spr, (sx - 32 + sx_off, GROUND_Y - 64 + sy_off))
            kx = int(st["kx"] - cam)
            surface.blit(self.kidnapper, (kx - 32 + sx_off, GROUND_Y - 64 + sy_off))
        else:
            kx = int(st["kx"] - cam)
            if not st["inside"]:
                bob = int(abs(math.sin(t * 18)) * 8)
                surface.blit(self.kidnapper, (kx - 32 + sx_off, GROUND_Y - 64 - bob + sy_off))
                spr = self.engine.assets.get_hero_sprite("sardina", "jump0", False)
                ang = 78 + math.sin(t * 20) * 14
                rot = pygame.transform.rotate(spr, ang)
                surface.blit(rot, rot.get_rect(center=(kx - 6 + sx_off, GROUND_Y - 64 - bob + sy_off)))

        self.engine.vfx.render(surface, cam, 0)

        for start, end, text in self.script["abduction"]["shouts"]:
            if start <= t < end and not st["inside"]:
                self._bubble(surface, text, int(st["sx"] - cam), GROUND_Y - 150 - (30 if t > 5.8 else 0))

        flash_t = t - (st["end_run"] + 1.9)
        if 0.0 <= flash_t < 0.5:
            fl = pygame.Surface((W, H))
            fl.fill((255, 255, 255))
            fl.set_alpha(int(255 * (1.0 - flash_t / 0.5)))
            surface.blit(fl, (0, 0))

        # barre cinematografiche + didascalie
        pygame.draw.rect(surface, (0, 0, 0), (0, 0, W, 72))
        pygame.draw.rect(surface, (0, 0, 0), (0, H - 84, W, 84))
        for start, end, text in self.script["abduction"]["captions"]:
            if start <= t < end:
                cap = self.f_title.render(text, True, (255, 225, 90))
                surface.blit(cap, cap.get_rect(center=(W // 2, H - 52)))

        title_t = t - (st["end_run"] + 2.3)
        if title_t > 0.0:
            a = min(1.0, title_t / 0.8)
            veil = pygame.Surface((W, H))
            veil.set_alpha(int(210 * a))
            surface.blit(veil, (0, 0))
            card = self.f_big.render(self.script["abduction"]["card"], True, (255, 215, 0))
            card.set_alpha(int(255 * a))
            surface.blit(card, card.get_rect(center=(W // 2, H // 2 - 10)))

    def _bubble(self, surface: pygame.Surface, text: str, cx: int, cy: int) -> None:
        t = self.f_name.render(text, True, (30, 20, 36))
        r = t.get_rect(center=(cx, cy)).inflate(34, 22)
        pygame.draw.rect(surface, (20, 14, 24), r.inflate(6, 6), border_radius=12)
        pygame.draw.rect(surface, (250, 250, 255), r, border_radius=10)
        pygame.draw.polygon(surface, (250, 250, 255), [(cx - 10, r.bottom - 2), (cx + 10, r.bottom - 2), (cx, r.bottom + 18)])
        surface.blit(t, t.get_rect(center=r.center))

    # --- titolo finale ---------------------------------------------------------
    def _render_card(self, surface: pygame.Surface) -> None:
        surface.fill((8, 10, 22))
        a = min(1.0, self.stage_t / 0.9)
        card = self.script["card"]
        for i in range(36):
            x = (i * 97 + 31) % W
            y = (i * 59 + 17) % H
            if int(self.stage_t * 2 + i) % 3:
                pygame.draw.rect(surface, (110, 130, 190), (x, y, 3, 3))
        t1 = self.f_big.render(card["title"], True, (255, 215, 0))
        t1.set_alpha(int(255 * a))
        surface.blit(t1, t1.get_rect(center=(W // 2, H // 2 - 36)))
        t2 = self.f_title.render(card["subtitle"], True, (255, 138, 180))
        t2.set_alpha(int(255 * min(1.0, max(0.0, (self.stage_t - 0.6) / 0.8))))
        surface.blit(t2, t2.get_rect(center=(W // 2, H // 2 + 44)))
        runners = [c for c in self.order if c not in ("dario", "sardina")]
        for i, cid in enumerate(runners):
            rx = ((self.stage_t * 120 + i * 108) % (W + 120)) - 60
            spr = self.engine.assets.get_hero_sprite(cid, f"run{int(self.stage_t * 10 + i) % 4}", False)
            surface.blit(spr, (int(rx) - 32, 590))
