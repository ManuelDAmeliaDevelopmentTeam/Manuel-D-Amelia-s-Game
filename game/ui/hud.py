"""HUD stile Cuphead / Super Mario: Carte HP, Carte Super, Monete, Barra Boss e Soundboard."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from game.core.fonts import get_font, get_title_font

if TYPE_CHECKING:
    from game.core.engine import GameEngine
    from game.platformer.boss import WorldBoss
    from game.platformer.player import PlatformPlayer


class LevelHUD:
    def __init__(self, engine: GameEngine) -> None:
        self.engine = engine
        self.font_lg = get_title_font(22)
        self.font_md = get_font(18)
        self.font_sm = get_font(15)

    def render(
        self,
        surface: pygame.Surface,
        player: PlatformPlayer,
        hero_id: str,
        world_name: str,
        level_num: int,
        boss: WorldBoss | None,
        star_states: list[bool] | None = None,
        world_id: int = 1,
    ) -> None:
        char = self.engine.db.characters[hero_id]
        portrait = pygame.transform.scale(self.engine.assets.get_portrait(hero_id), (58, 58))

        # Bottom-left Cuphead-style Hero + HP + Super Cards panel
        panel = pygame.Surface((330, 82), pygame.SRCALPHA)
        pygame.draw.rect(panel, (16, 18, 34, 220), panel.get_rect(), border_radius=14)
        pygame.draw.rect(panel, (*tuple(char.palette["secondary"]), 240), panel.get_rect(), 2, border_radius=14)
        surface.blit(panel, (16, 622))
        surface.blit(portrait, (26, 634))

        nm = self.font_md.render(char.name, True, tuple(char.palette["secondary"]))
        surface.blit(nm, (94, 628))

        # Cuphead-style HP Hearts/Cards
        for i in range(player.max_hp):
            hx = 94 + i * 28
            hy = 653
            col = (255, 64, 96) if i < player.hp else (48, 52, 74)
            pygame.draw.rect(surface, col, (hx, hy, 22, 18), border_radius=5)
            pygame.draw.rect(surface, (255, 255, 255), (hx, hy, 22, 18), 2, border_radius=5)

        # 5 Super Cards (3 needed for EX Super [Q/L/Y])
        full_cards = int(player.super_cards)
        for i in range(5):
            cx = 94 + i * 24
            cy = 678
            col = (255, 215, 0) if i < full_cards else (46, 52, 82)
            pygame.draw.rect(surface, col, (cx, cy, 18, 18), border_radius=4)
            pygame.draw.rect(surface, (255, 255, 255), (cx, cy, 18, 18), 1, border_radius=4)
        if player.super_cards >= 3.0:
            sup = self.font_sm.render("SUPER PRONTA [Q/Y]!", True, (255, 215, 0))
            surface.blit(sup, (220, 678))

        # Top-left World / Level & Coins + 3 Star Coins
        top_box = pygame.Surface((716, 56), pygame.SRCALPHA)
        pygame.draw.rect(top_box, (16, 18, 34, 210), top_box.get_rect(), border_radius=12)
        pygame.draw.rect(top_box, (255, 215, 0, 200), top_box.get_rect(), 2, border_radius=12)
        surface.blit(top_box, (16, 14))

        wtxt = self.font_md.render(f"{world_name}  •  Livello {level_num}/10", True, (255, 235, 120))
        ctxt = self.font_sm.render(
            f"Monete: {self.engine.state.coins}   |   Stelle: {self.engine.state.total_star_coins()}/420   |   [ESC] Pausa",
            True,
            (225, 240, 255),
        )
        surface.blit(wtxt, (28, 18))
        surface.blit(ctxt, (28, 43))

        stars = star_states or [False, False, False]
        sc_icon = pygame.transform.scale(self.engine.assets.star_coin_frames[0], (24, 24))
        for si in range(3):
            sx = 626 + si * 30
            sy = 30
            if si < len(stars) and stars[si]:
                surface.blit(sc_icon, (sx, sy))
            else:
                pygame.draw.circle(surface, (42, 46, 72), (sx + 12, sy + 12), 10)
                pygame.draw.circle(surface, (115, 125, 165), (sx + 12, sy + 12), 10, 2)

        # Top-right Controls + Soundboard Reminder (visibile solo nei primi 5 livelli!)
        show_controls_hint = world_id == 1 and level_num <= 5 and len(self.engine.state.completed_levels) < 5
        if show_controls_hint:
            sb_box = pygame.Surface((520, 42), pygame.SRCALPHA)
            pygame.draw.rect(sb_box, (16, 18, 34, 195), sb_box.get_rect(), border_radius=10)
            surface.blit(sb_box, (1280 - 536, 14))
            hint = self.font_sm.render("Spara: J/Click/X | Dash: Shift/B | Parry: A/Spazio | Soundboard: 1-4/LB", True, (195, 220, 255))
            surface.blit(hint, (1280 - 524, 24))

        # Boss HP Bar if active!
        if boss and boss.active and not boss.defeated:
            bar_w = 880
            bx = 374
            by = 656
            pygame.draw.rect(surface, (20, 14, 30), (bx - 4, by - 4, bar_w + 8, 34), border_radius=10)
            ratio = max(0.0, boss.hp / max(1, boss.max_hp))
            pygame.draw.rect(surface, (229, 57, 53), (bx, by, int(bar_w * ratio), 26), border_radius=8)
            pygame.draw.rect(surface, (255, 215, 0), (bx, by, bar_w, 26), 2, border_radius=8)
            bname = boss.name if boss.world_id != 14 else f"DARIO IL RAPITORE (Fase {boss.phase}/3)"
            bt = self.font_md.render(f"{bname}  —  {max(0, boss.hp)}/{boss.max_hp}", True, (255, 255, 255))
            surface.blit(bt, bt.get_rect(center=(bx + bar_w // 2, by + 13)))
