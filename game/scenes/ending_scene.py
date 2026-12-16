"""Gran Finale: Ruggio salva Sardina a Predappio + Celebrazione di tutti i 14 amici."""

from __future__ import annotations

import math
from typing import Any

import pygame

from game.core.fonts import get_font, get_title_font
from game.core.scene import BaseScene


class EndingScene(BaseScene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.t = 0.0
        self.font_lg = get_title_font(38)
        self.font_md = get_font(24)
        self.font_sm = get_font(17)

    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        self.t = 0.0
        self.engine.audio.play_bgm("explore")

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.engine.switch_scene("world_map", {"world_id": 14, "level_num": 10})

    def update(self, dt: float) -> None:
        self.t += dt
        snap = self.engine.input.update(dt)
        if snap.confirm_pressed or snap.cancel_pressed or snap.pause_pressed:
            self.engine.switch_scene("world_map", {"world_id": 14, "level_num": 10})

    def render(self, surface: pygame.Surface) -> None:
        surface.fill((20, 22, 46))
        t1 = self.font_lg.render("RUGGIO HA SALVATO SARDINA A PREDAPPIO!!", True, (255, 215, 0))
        t2 = self.font_md.render(
            "La faida tra il Server di Manuel D'Amelia e Bounty è finita: tutti i 14 amici sono di nuovo uniti!",
            True,
            (240, 245, 255),
        )
        surface.blit(t1, t1.get_rect(center=(640, 56)))
        surface.blit(t2, t2.get_rect(center=(640, 102)))

        # Center highlight: Ruggio & Sardina!
        p_rug = pygame.transform.scale(self.engine.assets.get_portrait("ruggio"), (128, 128))
        p_sard = pygame.transform.scale(self.engine.assets.get_portrait("sardina"), (128, 128))
        surface.blit(p_rug, (496, 134))
        surface.blit(p_sard, (656, 134))

        # All 14 friends cheering below
        for idx, cid in enumerate(self.engine.db.character_order):
            c = self.engine.db.characters[cid]
            col, row = idx % 7, idx // 7
            bob = math.sin(self.t * 4.5 + idx * 0.5) * 5
            x = 94 + col * 162
            y = int(288 + row * 164 + bob)
            p = pygame.transform.scale(self.engine.assets.get_portrait(cid), (112, 112))
            surface.blit(p, (x, y))
            nm = self.font_sm.render(c.name, True, tuple(c.palette["secondary"]))
            surface.blit(nm, nm.get_rect(center=(x + 56, y + 124)))

        mins = int(self.engine.state.play_time_sec // 60)
        secs = int(self.engine.state.play_time_sec % 60)
        stats = self.font_md.render(
            f"Livelli completati: {len(self.engine.state.completed_levels)}/140  |  Stelle: {self.engine.state.total_star_coins()}/420  |  Monete: {self.engine.state.coins}  |  Tempo: {mins:02d}:{secs:02d}  |  [INVIO] Mappa",
            True,
            (105, 240, 174),
        )
        surface.blit(stats, stats.get_rect(center=(640, 672)))
