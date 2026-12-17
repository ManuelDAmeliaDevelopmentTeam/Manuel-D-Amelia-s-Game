"""Piccolo filmato di fine mondo: il personaggio del mondo corrente raggiunge la postazione
del personaggio da sbloccare, gli racconta tutto e lo porta con sé nell'avventura.
"""

from __future__ import annotations

import math
from typing import Any

import pygame

from game.core.fonts import get_font, get_title_font
from game.core.scene import BaseScene
from game.platformer.level import TILE_SIZE

W, H = 1280, 720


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


class WorldClearScene(BaseScene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.world_id = 1
        self.next_world = 2
        self.cur_char = "manuel_damelia"
        self.unlock_char = "manueltrack"
        self.stage = "approach"  # approach -> talk -> depart
        self.stage_t = 0.0
        self.total_t = 0.0
        self.hero_x = 140.0
        self.target_x = 880.0
        self.ally_x = 920.0
        self.ground_y = 540.0
        self.lines: list[dict[str, str]] = []
        self.line_idx = 0
        self.char_prog = 0.0
        self.auto_hold = 0.0
        self.font_title = get_title_font(28)
        self.font_speaker = get_font(22)
        self.font_body = get_font(21)
        self.font_hint = get_font(16)

    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        payload = payload or {}
        self.world_id = int(payload.get("world_id", 1))
        self.next_world = int(payload.get("next_world", min(14, self.world_id + 1)))
        world = self.engine.db.worlds[self.world_id]
        self.cur_char = world.playable_char
        self.unlock_char = world.unlock_char

        self.stage = "approach"
        self.stage_t = 0.0
        self.total_t = 0.0
        self.hero_x = 140.0
        self.target_x = 760.0
        self.ally_x = 920.0
        self.line_idx = 0
        self.char_prog = 0.0
        self.auto_hold = 0.0

        cur_name = self.engine.db.characters[self.cur_char].name
        ally_name = self.engine.db.characters[self.unlock_char].name
        if self.world_id >= 12:
            recap = (
                f"Ehi squadra! Siamo ormai alle porte di Predappio: un rapitore mascherato tiene "
                f"prigioniera Sardina dopo la faida tra i server. Avanti, tutti insieme!"
            )
        else:
            recap = (
                f"Ehi {ally_name}! Un rapitore mascherato ha rapito Sardina dopo la faida tra il "
                f"mio server e il Bounty! Sto riunendo tutto il gruppo: vieni con me nell'avventura!"
            )

        self.lines = [{"speaker": self.cur_char, "speaker_name": cur_name, "text": recap}]
        cs_lines = self.engine.db.cutscenes.get(f"world_clear_{self.world_id}", [])
        for item in cs_lines:
            sp_id = item.get("speaker", self.unlock_char)
            sp_name = self.engine.db.characters[sp_id].name if sp_id in self.engine.db.characters else sp_id.title()
            self.lines.append({"speaker": sp_id, "speaker_name": sp_name, "text": item.get("text", "")})

        self.engine.audio.play_bgm_for_world(self.world_id, 1)

    def _finish(self) -> None:
        self.engine.switch_scene("world_map", {"world_id": self.next_world, "level_num": 1})

    def update(self, dt: float) -> None:
        snap = self.engine.input.update(dt)
        self.total_t += dt
        self.stage_t += dt

        if snap.pause_pressed:
            self._finish()
            return

        advance = snap.jump_pressed or snap.confirm_pressed

        if self.stage == "approach":
            self.hero_x = min(self.target_x, self.hero_x + 360.0 * dt)
            if advance or self.hero_x >= self.target_x:
                self.hero_x = self.target_x
                self.stage = "talk"
                self.stage_t = 0.0
                self.char_prog = 0.0
                self.auto_hold = 0.0
                self.engine.audio.play_sfx("coin")

        elif self.stage == "talk":
            cur_line = self.lines[self.line_idx]
            full_len = len(cur_line["text"])
            if self.char_prog < full_len:
                self.char_prog = min(float(full_len), self.char_prog + 52.0 * dt)
                if advance:
                    self.char_prog = float(full_len)
            else:
                self.auto_hold += dt
                if advance or self.auto_hold >= 4.2:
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
            self.hero_x += 340.0 * dt
            self.ally_x += 340.0 * dt
            if advance or self.stage_t >= 1.65:
                self._finish()

    def _draw_station(self, surface: pygame.Surface, sx: int, sy: int) -> None:
        """Disegna la postazione pixel-art del personaggio da sbloccare."""
        # Scrivania / base postazione
        pygame.draw.rect(surface, (42, 30, 26), (sx - 18, sy - 44, 128, 44), border_radius=4)
        pygame.draw.rect(surface, (112, 74, 48), (sx - 14, sy - 40, 120, 12))
        pygame.draw.rect(surface, (20, 14, 24), (sx - 18, sy - 44, 128, 44), 3, border_radius=4)

        # Monitor / setup personalizzato
        accent = tuple(self.engine.db.characters[self.unlock_char].palette.get("accent", [0, 229, 255]))
        pygame.draw.rect(surface, (20, 14, 24), (sx + 10, sy - 86, 62, 42), border_radius=4)
        pygame.draw.rect(surface, accent, (sx + 15, sy - 81, 52, 30), border_radius=2)
        pygame.draw.rect(surface, (255, 255, 255), (sx + 20, sy - 76, 18, 6))
        pygame.draw.rect(surface, (40, 44, 58), (sx + 36, sy - 46, 10, 6))

        # Dettaglio unico per postazione
        if self.unlock_char == "manueltrack":
            # Soundboard RGB
            for i in range(4):
                col = [(255, 80, 80), (80, 255, 120), (80, 180, 255), (255, 220, 60)][i]
                pygame.draw.rect(surface, col, (sx + 76 + i * 7, sy - 50, 5, 8))
        elif self.unlock_char == "nova":
            # Chitarra da 500€ appoggiata
            pygame.draw.line(surface, (210, 130, 50), (sx + 96, sy - 88), (sx + 84, sy - 40), 5)
            pygame.draw.circle(surface, (220, 80, 40), (sx + 84, sy - 38), 11)
        elif self.unlock_char == "leo":
            # Acquario Principessa Pesce
            pygame.draw.rect(surface, (80, 210, 255), (sx + 76, sy - 72, 26, 24))
            pygame.draw.circle(surface, (255, 130, 180), (sx + 89, sy - 60), 5)
        elif self.unlock_char == "sandy":
            # Bandierina / poster Garfield arancione
            pygame.draw.rect(surface, (255, 150, 40), (sx + 80, sy - 76, 22, 24))
            pygame.draw.rect(surface, (20, 14, 24), (sx + 80, sy - 76, 22, 24), 2)
        elif self.unlock_char == "karl":
            # Scudo LARP Marvel
            pygame.draw.circle(surface, (210, 40, 50), (sx + 92, sy - 60), 14)
            pygame.draw.circle(surface, (240, 240, 255), (sx + 92, sy - 60), 9)
            pygame.draw.circle(surface, (40, 90, 220), (sx + 92, sy - 60), 5)
        elif self.unlock_char == "ruggio":
            # Sbarra Calisthenics + Microfono DMAX
            pygame.draw.line(surface, (220, 225, 235), (sx + 84, sy - 92), (sx + 84, sy - 44), 4)
            pygame.draw.circle(surface, (255, 215, 0), (sx + 84, sy - 94), 6)

        # Cartello postazione
        lbl = self.font_hint.render(f"Postazione di {self.engine.db.characters[self.unlock_char].name}", True, (255, 235, 140))
        surface.blit(lbl, (sx - 18, sy + 14))

    def render(self, surface: pygame.Surface) -> None:
        bg = self.engine.assets.world_bgs[self.world_id]
        surface.blit(bg, (0, 0))

        # Terreno pixel-art della pianura
        tiles = self.engine.assets.world_tiles[self.world_id]
        g_tile = tiles["ground_top"]
        for c in range(0, W // TILE_SIZE + 2):
            surface.blit(g_tile, (c * TILE_SIZE, int(self.ground_y)))
            for rr in range(1, 5):
                surface.blit(tiles["ground"], (c * TILE_SIZE, int(self.ground_y + rr * TILE_SIZE)))

        # Postazione del personaggio da sbloccare
        self._draw_station(surface, 955, int(self.ground_y))

        # Personaggio corrente (arriva da sinistra, poi parte a destra)
        if self.stage in ("approach", "depart"):
            pose = ("run0", "run1", "run2", "run3")[int(self.total_t * 12) % 4]
        else:
            pose = ("idle0", "idle1", "idle2")[int(self.total_t * 4) % 3]
        hero_spr = self.engine.assets.get_hero_sprite(self.cur_char, pose, False)
        surface.blit(hero_spr, (int(self.hero_x - 32), int(self.ground_y - 64)))

        # Personaggio da sbloccare alla sua postazione (poi parte insieme!)
        if self.stage == "depart":
            ally_pose = ("run0", "run1", "run2", "run3")[int(self.total_t * 12) % 4]
            ally_left = False
        else:
            ally_pose = ("idle0", "idle1", "idle2")[int(self.total_t * 4) % 3]
            ally_left = True
        ally_spr = self.engine.assets.get_hero_sprite(self.unlock_char, ally_pose, ally_left)
        surface.blit(ally_spr, (int(self.ally_x - 32), int(self.ground_y - 64)))

        # Bande cinematografiche sopra e sotto
        pygame.draw.rect(surface, (10, 12, 22), (0, 0, W, 62))
        pygame.draw.rect(surface, (255, 215, 0), (0, 60, W, 3))
        header = self.font_title.render(f"MONDO {self.world_id} COMPLETATO!", True, (255, 215, 0))
        surface.blit(header, header.get_rect(center=(W // 2, 31)))

        if self.stage == "talk":
            cur_line = self.lines[self.line_idx]
            sp_id = cur_line["speaker"]
            box = pygame.Rect(80, 78, W - 160, 165)
            pygame.draw.rect(surface, (18, 20, 38), box, border_radius=14)
            pygame.draw.rect(surface, (255, 215, 0), box, 3, border_radius=14)

            if sp_id in self.engine.db.characters:
                port = pygame.transform.scale(self.engine.assets.get_portrait(sp_id), (120, 120))
                surface.blit(port, (box.x + 18, box.y + 22))
                tx0 = box.x + 156
            else:
                tx0 = box.x + 28

            sp_lbl = self.font_speaker.render(cur_line["speaker_name"], True, (110, 235, 255))
            surface.blit(sp_lbl, (tx0, box.y + 18))

            shown = cur_line["text"][: int(self.char_prog)]
            for idx, ln in enumerate(_wrap_text(self.font_body, shown, box.right - tx0 - 24)[:3]):
                surf = self.font_body.render(ln, True, (245, 245, 252))
                surface.blit(surf, (tx0, box.y + 52 + idx * 30))

            hint = self.font_hint.render("[SPAZIO / A / Click] Continua   |   [ESC / Start] Salta", True, (175, 185, 210))
            surface.blit(hint, (box.right - hint.get_width() - 18, box.bottom - 28))

        elif self.stage == "depart":
            banner = pygame.Rect(270, 96, 740, 68)
            pygame.draw.rect(surface, (18, 24, 44), banner, border_radius=14)
            pygame.draw.rect(surface, (90, 255, 140), banner, 3, border_radius=14)
            ally_name = self.engine.db.characters[self.unlock_char].name
            msg = self.font_title.render(f"{ally_name.upper()} SI UNISCE ALL'AVVENTURA!", True, (110, 255, 160))
            surface.blit(msg, msg.get_rect(center=banner.center))
