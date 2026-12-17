"""Schermata Titolo 16x16 Pixel Art con Impostazioni e controllo completo KB/Mouse/Gamepad."""

from __future__ import annotations

from typing import Any

import pygame

from game.core.fonts import get_font, get_title_font
from game.core.save_system import has_save, load_game
from game.core.scene import BaseScene
from game.ui.settings_overlay import SettingsOverlay


class TitleScene(BaseScene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.t = 0.0
        self.selected = 0
        self.menu_items: list[tuple[str, str]] = []
        self.show_crew = False
        self.save_summary = ""
        self.settings_ui = SettingsOverlay(engine)

        self.font_logo = get_title_font(48)
        self.font_sub = get_title_font(22)
        self.font_btn = get_font(24)
        self.font_sm = get_font(17)

    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        self.engine.audio.play_bgm("explore")
        self.menu_items = [("new", "NUOVA CAMPAGNA (14 MONDI)")]
        self.save_summary = ""
        if has_save():
            self.menu_items.append(("continue", "CONTINUA PARTITA"))
            try:
                sv = load_game()
                self.save_summary = (
                    f"Salvataggio: Mondo {sv.current_world} Lv.{sv.current_level} • "
                    f"{len(sv.completed_levels)}/140 completati • "
                    f"Stelle: {sv.total_star_coins()}/420 • {sv.coins} monete"
                )
            except Exception:
                self.save_summary = ""
        self.menu_items.append(("crew", "LA COMPAGNIA (14 AMICI)"))
        self.menu_items.append(("intro", "GUARDA L'INTRO"))
        self.menu_items.append(("outro_video", "GUARDA IL FINALE"))
        self.menu_items.append(("settings", "IMPOSTAZIONI"))
        self.menu_items.append(("quit", "ESCI"))
        self.selected = 0
        self.show_crew = False
        self.settings_ui.active = False

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.settings_ui.active:
            self.settings_ui.handle_mouse(event)
            return

        if self.show_crew:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.show_crew = False
            return

        if event.type == pygame.MOUSEMOTION:
            for idx in range(len(self.menu_items)):
                if self._btn_rect(idx).collidepoint(event.pos):
                    self.selected = idx
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, (action, _) in enumerate(self.menu_items):
                if self._btn_rect(idx).collidepoint(event.pos):
                    self._activate(action)

    def _btn_rect(self, idx: int) -> pygame.Rect:
        return pygame.Rect(440, 310 + idx * 48, 400, 40)

    def _activate(self, action: str) -> None:
        self.engine.audio.play_sfx("coin")
        if action == "new":
            self.engine.new_game()
        elif action == "continue":
            self.engine.continue_game()
        elif action == "crew":
            self.show_crew = True
        elif action == "intro":
            self.engine.switch_scene("intro", {"replay": True})
        elif action == "outro_video":
            self.engine.switch_scene("outro_video", {"replay": True})
        elif action == "settings":
            self.settings_ui.open()
        elif action == "quit":
            self.engine.running = False

    def update(self, dt: float) -> None:
        self.t += dt
        snap = self.engine.input.update(dt)

        if self.settings_ui.active:
            self.settings_ui.update(snap)
            return

        if self.show_crew:
            if snap.cancel_pressed or snap.confirm_pressed or snap.pause_pressed:
                self.show_crew = False
            return

        if snap.nav_down:
            self.selected = (self.selected + 1) % len(self.menu_items)
            self.engine.audio.play_voice_bleep(1.2)
        elif snap.nav_up:
            self.selected = (self.selected - 1) % len(self.menu_items)
            self.engine.audio.play_voice_bleep(1.0)
        elif snap.confirm_pressed:
            self._activate(self.menu_items[self.selected][0])
        elif snap.pause_pressed:
            self.settings_ui.open()

    def render(self, surface: pygame.Surface) -> None:
        low_bg = pygame.Surface((320, 180))
        low_bg.fill((24, 30, 56))
        for i in range(0, 320, 16):
            pygame.draw.rect(low_bg, (32, 42, 76), (i, 0, 8, 180))
        pygame.draw.rect(low_bg, (118, 72, 40), (0, 156, 320, 24))
        pygame.draw.rect(low_bg, (76, 175, 80), (0, 152, 320, 5))
        surface.blit(pygame.transform.scale(low_bg, (1280, 720)), (0, 0))

        runners = [c for c in self.engine.db.character_order if c != "dario"]
        pose = ("run0", "run1", "run2", "run3")[int(self.t * 10) % 4]
        for i, cid in enumerate(runners):
            rx = ((self.t * 110 + i * 105) % 1380) - 50
            spr = self.engine.assets.get_hero_sprite(cid, pose, False)
            surface.blit(spr, (int(rx - 32), 548))

        sh = self.font_logo.render("MANUEL D'AMELIA", True, (18, 12, 24))
        t1 = self.font_logo.render("MANUEL D'AMELIA", True, (255, 215, 0))
        sub = self.font_sub.render("SALVA SARDINA A PREDAPPIO  •  16x16 PIXEL EDITION", True, (255, 138, 180))
        surface.blit(sh, sh.get_rect(center=(644, 78)))
        surface.blit(t1, t1.get_rect(center=(640, 74)))
        surface.blit(sub, sub.get_rect(center=(640, 124)))

        p_man = pygame.transform.scale(self.engine.assets.get_portrait("manuel_damelia"), (112, 112))
        p_sard = pygame.transform.scale(self.engine.assets.get_portrait("sardina"), (112, 112))
        p_rug = pygame.transform.scale(self.engine.assets.get_portrait("ruggio"), (112, 112))
        surface.blit(p_man, (446, 158))
        surface.blit(p_sard, (582, 158))
        surface.blit(p_rug, (718, 158))

        for idx, (_, label) in enumerate(self.menu_items):
            r = self._btn_rect(idx)
            sel = idx == self.selected
            pygame.draw.rect(surface, (211, 47, 47) if sel else (28, 32, 58), r, border_radius=12)
            pygame.draw.rect(surface, (255, 215, 0) if sel else (120, 138, 188), r, 3 if sel else 2, border_radius=12)
            lbl = self.font_btn.render(label, True, (255, 255, 255))
            surface.blit(lbl, lbl.get_rect(center=r.center))

        if self.save_summary:
            svt = self.font_sm.render(self.save_summary, True, (105, 240, 174))
            surface.blit(svt, svt.get_rect(center=(640, 294)))

        pad_status = "Gamepad: CONNESSO!" if self.engine.input.joysticks else "KB / Mouse / Gamepad pronti"
        foot = self.font_sm.render(
            f"{pad_status}   |   Stick/D-Pad: Muovi   |   A / Invio: Conferma   |   Start / ESC: Impostazioni",
            True,
            (245, 248, 255),
        )
        surface.blit(foot, foot.get_rect(center=(640, 668)))

        if self.show_crew:
            self._render_crew(surface)
        self.settings_ui.render(surface)

    def _render_crew(self, surface: pygame.Surface) -> None:
        ov = pygame.Surface((1280, 720), pygame.SRCALPHA)
        ov.fill((10, 12, 26, 244))
        surface.blit(ov, (0, 0))
        h = self.font_sub.render("LA COMPAGNIA DISCORD — Premi B / ESC / Click per tornare", True, (255, 215, 0))
        surface.blit(h, h.get_rect(center=(640, 36)))

        for idx, cid in enumerate(self.engine.db.character_order):
            c = self.engine.db.characters[cid]
            col, row = idx % 7, idx // 7
            x, y = 76 + col * 166, 82 + row * 304
            card = pygame.Rect(x, y, 152, 286)
            pygame.draw.rect(surface, (24, 28, 52), card, border_radius=14)
            pygame.draw.rect(surface, tuple(c.palette["secondary"]), card, 2, border_radius=14)

            p = pygame.transform.scale(self.engine.assets.get_portrait(cid), (112, 112))
            if cid == "dario" and "14-10" not in self.engine.state.completed_levels:
                p = p.copy()
                p.fill((20, 20, 32), special_flags=pygame.BLEND_RGB_MULT)
            surface.blit(p, (x + 20, y + 14))

            name_txt = c.name if cid != "dario" or "14-10" in self.engine.state.completed_levels else "Dario (?)"
            city_txt = c.city if cid != "dario" or "14-10" in self.engine.state.completed_levels else "Scomparso..."
            fac_txt = "Bounty" if c.faction == "bounty" else "Server Manuel"
            surface.blit(self.font_sm.render(name_txt, True, tuple(c.palette["secondary"])), (x + 14, y + 144))
            surface.blit(self.font_sm.render(city_txt, True, (180, 225, 255)), (x + 14, y + 168))
            surface.blit(self.font_sm.render(fac_txt, True, (255, 167, 38) if c.faction == "bounty" else (105, 240, 174)), (x + 14, y + 194))
