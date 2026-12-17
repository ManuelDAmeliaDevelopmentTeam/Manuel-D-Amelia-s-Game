"""Video finale nello stile dell'intro: tutti riuniti su Discord -> entra Sabwilly -> urlo di Manuel -> teaser del 2° gioco."""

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

DISCORD_BG = (30, 31, 34)
DISCORD_TILE = (43, 45, 49)
SPEAK_GREEN = (35, 165, 89)

# Sprite pixel art 16x16 della mamma Sabwilly
SABWILLY_GRID = [
    "....OOOOOOOO....",
    "...OHHHHHHHHO...",
    "..OHHHHHHHHHHO..",
    "..OHSSSSSSSSHO..",
    "..OSSWKSWKSWSO..",
    "..OSSSSSSSSSSO..",
    "...OSSAAAASSO...",
    "....OPPPPPPO....",
    "...OPPPPPPPPO...",
    "..OSPPPPPPPPSO..",
    "..OSOPPPPPPOSO..",
    "...O.OPPPPO.O...",
    ".....OLLLLOO....",
    "....OLOOOOOLO...",
    "....OBA..OBAO...",
    "....OOOO.OOOO...",
]
SABWILLY_CMAP = {
    ".": None,
    "O": (20, 14, 24),
    "H": (124, 68, 42),
    "S": (248, 210, 180),
    "W": (255, 255, 255),
    "K": (20, 14, 24),
    "A": (229, 57, 53),
    "P": (186, 48, 112),
    "L": (46, 62, 110),
    "B": (40, 28, 22),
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


class OutroScene(BaseScene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.script: dict[str, Any] = {}
        self.stage = "call_reunion"
        self.stage_t = 0.0
        self.lines: list[dict[str, Any]] = []
        self.line_idx = 0
        self.char_prog = 0.0
        self.hold = 0.0
        self.voice_t = 0.0
        self.replay = False
        self.finished = False
        self.fade_in = 0.0
        self.order: list[str] = []
        self.portraits: dict[str, pygame.Surface] = {}
        self.visited: list[str] = []
        self.manuel_alpha = 255
        self._rng = random.Random(27)
        self.sabwilly_spr = _draw_pixel_grid(SABWILLY_GRID, SABWILLY_CMAP, scale=11)

        self.f_name = get_font(22)
        self.f_text = get_font(28)
        self.f_small = get_font(17)
        self.f_title = get_title_font(30)
        self.f_big = get_title_font(56)

    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        payload = payload or {}
        self.replay = bool(payload.get("replay", False))
        path = get_resource_root() / "data" / "outro_cinematic.json"
        self.script = json.loads(path.read_text(encoding="utf-8"))

        self.order = list(self.engine.db.character_order)
        for cid in self.order:
            self.portraits[cid] = pygame.transform.scale(self.engine.assets.get_portrait(cid), (96, 96))

        self.finished = False
        self.visited = []
        self.manuel_alpha = 255
        self.engine.vfx.texts.clear()
        self.engine.vfx.particles.clear()
        self._begin_stage("call_reunion")

    def _begin_stage(self, stage: str) -> None:
        self.stage = stage
        self.stage_t = 0.0
        self.fade_in = 0.45
        self.visited.append(stage)
        audio = self.engine.audio

        if stage == "call_reunion":
            audio.play_bgm("explore")
            self.lines = self.script["call_reunion"]
            self._start_line(0)
        elif stage == "sabwilly_enter":
            audio.play_bgm("action_hard")
            audio.play_sfx("vine_boom")
            self.engine.vfx.add_shake(10.0, 0.5)
            self.char_prog = 0.0
            self.hold = 0.0
        elif stage == "manuel_scream":
            audio.play_sfx("super")
            self.engine.vfx.add_shake(14.0, 1.4)
            self.char_prog = 0.0
            self.hold = 0.0
            self.manuel_alpha = 255
        elif stage == "teaser_card":
            audio.play_bgm("explore_night")
            audio.play_sfx("clear")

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

    def _stage_done(self) -> None:
        nxt = {
            "call_reunion": "sabwilly_enter",
            "sabwilly_enter": "manuel_scream",
            "manuel_scream": "teaser_card",
        }
        if self.stage == "teaser_card":
            self._finish()
        else:
            self._begin_stage(nxt[self.stage])

    def _finish(self) -> None:
        if self.finished:
            return
        self.finished = True
        if self.replay:
            self.engine.switch_scene("title")
        else:
            self.engine.switch_scene("ending")

    def update(self, dt: float) -> None:
        if self.finished:
            return
        self.stage_t += dt
        self.fade_in = max(0.0, self.fade_in - dt)
        snap = self.engine.input.update(dt)

        if snap.pause_pressed or snap.cancel_pressed:
            self._finish()
            return

        if self.stage == "call_reunion":
            if self.line_idx < len(self.lines):
                ln = self.lines[self.line_idx]
                text = ln["text"]
                if self.char_prog < len(text):
                    self.char_prog = min(len(text), self.char_prog + dt * 44)
                    self._bleep(dt, ln["speaker"])
                    if snap.confirm_pressed:
                        self.char_prog = len(text)
                else:
                    self.hold += dt
                    if snap.confirm_pressed or self.hold >= 0.9 + len(text) * 0.008:
                        self._start_line(self.line_idx + 1)

        elif self.stage == "sabwilly_enter":
            txt = self.script["sabwilly_line"]
            if self.char_prog < len(txt):
                self.char_prog = min(len(txt), self.char_prog + dt * 36)
                self._bleep(dt, "sardina", pitch=1.35)
                if snap.confirm_pressed:
                    self.char_prog = len(txt)
            else:
                self.hold += dt
                if snap.confirm_pressed or self.hold >= 2.2:
                    self._stage_done()

        elif self.stage == "manuel_scream":
            txt = self.script["manuel_scream"]
            if self.char_prog < len(txt):
                self.char_prog = min(len(txt), self.char_prog + dt * 24)
                self._bleep(dt, "manuel_damelia", pitch=1.45)
                if snap.confirm_pressed:
                    self.char_prog = len(txt)
            else:
                self.hold += dt
                self.manuel_alpha = max(0, int(255 * (1.0 - self.hold / 1.4)))
                if snap.confirm_pressed or self.hold >= 1.8:
                    self._stage_done()

        elif self.stage == "teaser_card":
            if snap.confirm_pressed or self.stage_t >= 4.5:
                self._finish()

    def _bleep(self, dt: float, cid: str, pitch: float | None = None) -> None:
        self.voice_t -= dt
        if self.voice_t <= 0.0:
            self.voice_t = 0.065
            ch = self.engine.db.characters.get(cid)
            self.engine.audio.play_voice_bleep(pitch if pitch is not None else (ch.voice_pitch if ch else 1.0))

    def _tile_rect(self, idx: int) -> pygame.Rect:
        row, col = divmod(idx, 5)
        in_row = 5 if row < 2 else max(1, len(self.order) - 10)
        x0 = GRID_X0 + int((5 - in_row) * (TILE_W + GAP) / 2)
        return pygame.Rect(x0 + col * (TILE_W + GAP), GRID_Y0 + row * (TILE_H + GAP), TILE_W, TILE_H)

    def render(self, surface: pygame.Surface) -> None:
        if self.stage == "call_reunion":
            self._render_call(surface)
        elif self.stage == "sabwilly_enter":
            self._render_call(surface, dim=True)
            self._render_sabwilly(surface)
        elif self.stage == "manuel_scream":
            self._render_manuel_scream(surface)
        else:
            self._render_teaser(surface)

        if self.fade_in > 0.0:
            veil = pygame.Surface((W, H))
            veil.set_alpha(int(255 * min(1.0, self.fade_in / 0.45)))
            surface.blit(veil, (0, 0))

        hint = self.f_small.render("[INVIO / Click / A] Avanza     [ESC / Start] Salta", True, (170, 175, 190))
        surface.blit(hint, (W - hint.get_width() - 22, H - 26))

    def _render_call(self, surface: pygame.Surface, dim: bool = False) -> None:
        surface.fill(DISCORD_BG)
        pygame.draw.rect(surface, (24, 25, 28), (0, 0, W, 62))
        pygame.draw.circle(surface, SPEAK_GREEN, (34, 31), 8)
        surface.blit(self.f_name.render(self.script.get("call_title", "# call-vocale"), True, (225, 228, 235)), (54, 18))
        cnt = self.f_name.render("14 in chiamata", True, (150, 155, 168))
        surface.blit(cnt, (W - cnt.get_width() - 26, 18))

        speaker = self.lines[self.line_idx]["speaker"] if (self.stage == "call_reunion" and self.line_idx < len(self.lines)) else None
        for idx, cid in enumerate(self.order):
            rect = self._tile_rect(idx)
            char = self.engine.db.characters[cid]
            sec = tuple(char.palette["secondary"])
            pygame.draw.rect(surface, DISCORD_TILE, rect, border_radius=12)
            dark = (sec[0] // 6 + 18, sec[1] // 6 + 18, sec[2] // 6 + 20)
            pygame.draw.circle(surface, dark, (rect.centerx, int(rect.y + rect.h * 0.43)), int(rect.h * 0.36))
            surface.blit(self.portraits[cid], self.portraits[cid].get_rect(center=(rect.centerx, int(rect.y + rect.h * 0.43))))
            nt = self.f_name.render(char.name, True, (255, 255, 255))
            pill = pygame.Rect(rect.x + 8, rect.bottom - 34, nt.get_width() + 18, 26)
            pygame.draw.rect(surface, (0, 0, 0, 180), pill, border_radius=8)
            surface.blit(nt, (pill.x + 9, pill.y + 1))
            if speaker == cid:
                pygame.draw.rect(surface, SPEAK_GREEN, rect, 4, border_radius=12)

        if self.stage == "call_reunion" and self.line_idx < len(self.lines):
            ln = self.lines[self.line_idx]
            char = self.engine.db.characters[ln["speaker"]]
            col = tuple(char.palette["secondary"])
            box = pygame.Surface((1224, 110), pygame.SRCALPHA)
            pygame.draw.rect(box, (16, 17, 20, 235), box.get_rect(), border_radius=14)
            pygame.draw.rect(box, col, box.get_rect(), 3, border_radius=14)
            surface.blit(box, (28, 574))
            surface.blit(self.f_name.render(char.name, True, col), (52, 584))
            shown = ln["text"][: int(self.char_prog)]
            for i, row in enumerate(_wrap(self.f_text, shown, 1150)[:2]):
                surface.blit(self.f_text.render(row, True, (240, 242, 248)), (52, 614 + i * 32))

        if dim:
            veil = pygame.Surface((W, H), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 195))
            surface.blit(veil, (0, 0))

    def _render_sabwilly(self, surface: pygame.Surface) -> None:
        sx, sy = self.engine.vfx.get_shake_offset()
        # Porta della camera che si spalanca + Sabwilly
        door = pygame.Rect(140 + sx, 130 + sy, 230, 410)
        pygame.draw.rect(surface, (28, 20, 34), door, border_radius=10)
        pygame.draw.rect(surface, (255, 82, 82), door, 4, border_radius=10)
        surface.blit(self.sabwilly_spr, (168 + sx, 225 + sy))
        tag = self.f_title.render("SABWILLY (Mamma di Manuel)", True, (255, 138, 180))
        surface.blit(tag, (130 + sx, 558 + sy))

        # Fumetto urlo
        bubble = pygame.Rect(420 + sx, 160 + sy, 780, 210)
        pygame.draw.rect(surface, (20, 14, 24), bubble.inflate(8, 8), border_radius=24)
        pygame.draw.rect(surface, (255, 248, 250), bubble, border_radius=22)
        pygame.draw.rect(surface, (229, 57, 53), bubble, 4, border_radius=22)
        shown = self.script["sabwilly_line"][: int(self.char_prog)]
        for i, row in enumerate(_wrap(self.f_title, shown, 710)[:4]):
            surface.blit(self.f_title.render(row, True, (198, 24, 38)), (bubble.x + 34, bubble.y + 34 + i * 42))

    def _render_manuel_scream(self, surface: pygame.Surface) -> None:
        surface.fill((22, 14, 28))
        jx = self._rng.randint(-6, 6) if self.hold < 1.2 else 0
        jy = self._rng.randint(-5, 5) if self.hold < 1.2 else 0

        # Tile di Manuel in chiamata che scompare!
        tile = pygame.Surface((320, 260), pygame.SRCALPHA)
        pygame.draw.rect(tile, DISCORD_TILE, tile.get_rect(), border_radius=18)
        pygame.draw.rect(tile, (255, 82, 82), tile.get_rect(), 4, border_radius=18)
        por = pygame.transform.scale(self.engine.assets.get_portrait("manuel_damelia"), (160, 160))
        tile.blit(por, por.get_rect(center=(160, 112)))
        nm = self.f_name.render("Manuel D'Amelia", True, (255, 215, 79))
        tile.blit(nm, nm.get_rect(center=(160, 224)))
        tile.set_alpha(self.manuel_alpha)
        surface.blit(tile, (480 + jx, 120 + jy))

        shown = self.script["manuel_scream"][: int(self.char_prog)]
        sc_txt = self.f_big.render(shown, True, (255, 215, 0))
        surface.blit(sc_txt, sc_txt.get_rect(center=(W // 2 + jx, 470 + jy)))

        if self.manuel_alpha < 140:
            left_msg = self.f_text.render("-> Manuel D'Amelia ha lasciato la chiamata (direzione Supermercato!)", True, (255, 130, 130))
            surface.blit(left_msg, left_msg.get_rect(center=(W // 2, 565)))

    def _render_teaser(self, surface: pygame.Surface) -> None:
        surface.fill((8, 10, 22))
        a = min(1.0, self.stage_t / 0.8)
        ts = self.script["teaser"]
        t1 = self.f_big.render(ts["title"], True, (255, 215, 0))
        t1.set_alpha(int(255 * a))
        surface.blit(t1, t1.get_rect(center=(W // 2, H // 2 - 42)))

        t2 = self.f_title.render(ts["subtitle"], True, (255, 138, 180))
        t2.set_alpha(int(255 * min(1.0, max(0.0, (self.stage_t - 0.7) / 0.8))))
        surface.blit(t2, t2.get_rect(center=(W // 2, H // 2 + 42)))
