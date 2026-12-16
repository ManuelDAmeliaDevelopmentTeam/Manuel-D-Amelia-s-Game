"""Overlay per Cutscene narrative, lettere stile Peach/Sardina e colpi di scena."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable

import pygame

from game.core.fonts import get_font, get_title_font

if TYPE_CHECKING:
    from game.core.engine import GameEngine


class CutsceneOverlay:
    def __init__(self, engine: GameEngine) -> None:
        self.engine = engine
        self.active = False
        self.lines: list[dict[str, Any]] = []
        self.idx = 0
        self.char_prog = 0.0
        self.voice_timer = 0.0
        self._on_done: Callable[[], None] | None = None

        self.font_title = get_title_font(20)
        self.font_name = get_title_font(24)
        self.font_body = get_font(22)
        self.font_hint = get_font(17)

    def start(self, cutscene_id: str, on_done: Callable[[], None] | None = None) -> None:
        lines = self.engine.db.cutscenes.get(cutscene_id, [])
        if not lines:
            if on_done:
                on_done()
            return
        self.lines = list(lines)
        self.idx = 0
        self.char_prog = 0.0
        self.active = True
        self._on_done = on_done

    def advance(self) -> None:
        if not self.active:
            return
        full = self.lines[self.idx]["text"]
        if self.char_prog < len(full):
            self.char_prog = float(len(full))
            return
        self.idx += 1
        if self.idx >= len(self.lines):
            self.active = False
            cb = self._on_done
            self._on_done = None
            if cb:
                cb()
        else:
            self.char_prog = 0.0

    def update(self, dt: float, confirm_pressed: bool) -> None:
        if not self.active:
            return
        if confirm_pressed:
            self.advance()
            return
        text = self.lines[self.idx]["text"]
        if self.char_prog < len(text):
            prev = int(self.char_prog)
            self.char_prog = min(float(len(text)), self.char_prog + dt * 55.0)
            self.voice_timer -= dt
            if int(self.char_prog) > prev and self.voice_timer <= 0:
                char = self.engine.db.characters.get(self.lines[self.idx]["speaker"])
                self.engine.audio.play_voice_bleep(char.voice_pitch if char else 1.0)
                self.voice_timer = 0.06

    def render(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        dim = pygame.Surface((1280, 720), pygame.SRCALPHA)
        dim.fill((6, 8, 18, 150))
        surface.blit(dim, (0, 0))

        line = self.lines[self.idx]
        char = self.engine.db.characters[line["speaker"]]
        portrait = self.engine.assets.get_portrait(line["speaker"])

        box = pygame.Rect(90, 446, 1100, 232)
        pygame.draw.rect(surface, (18, 20, 38), box, border_radius=20)
        pygame.draw.rect(surface, tuple(char.palette["secondary"]), box, 4, border_radius=20)
        surface.blit(portrait, (box.x + 22, box.y + 36))

        tx = box.x + 206
        if "title" in line:
            t_surf = self.font_title.render(line["title"], True, (255, 82, 82) if "DARIO" in line["title"] else (128, 222, 234))
            surface.blit(t_surf, (tx, box.y + 18))

        nm = self.font_name.render(f"{char.name}  ({char.city})", True, tuple(char.palette["secondary"]))
        surface.blit(nm, (tx, box.y + 48))

        visible = line["text"][: int(self.char_prog)]
        words = visible.split(" ")
        rows, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if self.font_body.size(test)[0] <= box.right - tx - 28:
                cur = test
            else:
                rows.append(cur)
                cur = w
        if cur:
            rows.append(cur)
        for i, r in enumerate(rows[:4]):
            surface.blit(self.font_body.render(r, True, (245, 248, 255)), (tx, box.y + 88 + i * 30))

        hint = self.font_hint.render("[INVIO / SPAZIO / Click / Gamepad A] Continua", True, (185, 200, 235))
        surface.blit(hint, (box.right - hint.get_width() - 24, box.bottom - 30))
