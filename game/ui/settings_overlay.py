"""Menu Impostazioni condiviso (Volume Musica, Volume SFX, Fullscreen, Shake, FPS) per KB/Mouse/Gamepad."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from game.core.fonts import get_font, get_title_font

if TYPE_CHECKING:
    from game.core.engine import GameEngine


class SettingsOverlay:
    def __init__(self, engine: GameEngine) -> None:
        self.engine = engine
        self.active = False
        self.selected = 0
        self.row_rects: list[pygame.Rect] = []
        self.font_title = get_title_font(32)
        self.font_row = get_font(24)
        self.font_sm = get_font(17)

    def open(self) -> None:
        self.active = True
        self.selected = 0

    def close(self) -> None:
        self.active = False
        self.engine.save_settings_now()

    def handle_mouse(self, event: pygame.event.Event) -> bool:
        if not self.active:
            return False
        if event.type == pygame.MOUSEMOTION:
            for idx, r in enumerate(self.row_rects):
                if r.collidepoint(event.pos):
                    self.selected = idx
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, r in enumerate(self.row_rects):
                if r.collidepoint(event.pos):
                    self.selected = idx
                    if idx in (0, 1):
                        # Click left half decreases, right half increases
                        delta = -1 if event.pos[0] < (r.centerx + 90) else 1
                        self._adjust(delta)
                    else:
                        self._confirm()
                    return True
        return False

    def update(self, snap) -> None:
        if not self.active:
            return
        if snap.nav_up:
            self.selected = (self.selected - 1) % 8
            self.engine.audio.play_voice_bleep(1.1)
        elif snap.nav_down:
            self.selected = (self.selected + 1) % 8
            self.engine.audio.play_voice_bleep(0.95)
        elif snap.nav_left:
            self._adjust(-1)
        elif snap.nav_right:
            self._adjust(1)
        elif snap.confirm_pressed:
            self._confirm()
        elif snap.cancel_pressed or snap.pause_pressed:
            self.engine.audio.play_sfx("coin")
            self.close()

    def _adjust(self, delta: int) -> None:
        s = self.engine.settings
        if self.selected == 0:
            s.music_volume = round(max(0.0, min(1.0, s.music_volume + delta * 0.1)), 2)
            self.engine.apply_settings()
        elif self.selected == 1:
            s.sfx_volume = round(max(0.0, min(1.0, s.sfx_volume + delta * 0.1)), 2)
            self.engine.apply_settings()
            self.engine.audio.play_sfx("coin")
        elif self.selected == 2:
            s.fullscreen = not s.fullscreen
            self.engine.apply_settings(toggle_display=True)
            self.engine.audio.play_sfx("coin")
        elif self.selected == 3:
            s.screen_shake = not s.screen_shake
            self.engine.apply_settings()
            self.engine.audio.play_sfx("coin")
        elif self.selected == 4:
            s.show_fps = not s.show_fps
            self.engine.apply_settings()
            self.engine.audio.play_sfx("coin")
        elif self.selected == 5:
            s.speedrun = not s.speedrun
            self.engine.apply_settings()
            self.engine.audio.play_sfx("coin")

    def _confirm(self) -> None:
        if self.selected in (2, 3, 4, 5):
            self._adjust(1)
        elif self.selected == 6:
            self.engine.audio.play_sfx("clear")
            self.close()
        elif self.selected == 7:
            self.close()
            self.engine.save_now()
            self.engine.running = False

    def render(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        ov = pygame.Surface((1280, 720), pygame.SRCALPHA)
        ov.fill((8, 10, 22, 232))
        surface.blit(ov, (0, 0))

        card = pygame.Rect(250, 44, 780, 632)
        pygame.draw.rect(surface, (20, 24, 46), card, border_radius=18)
        pygame.draw.rect(surface, (255, 215, 0), card, 3, border_radius=18)

        t = self.font_title.render("IMPOSTAZIONI", True, (255, 215, 0))
        surface.blit(t, t.get_rect(center=(640, 86)))

        s = self.engine.settings
        rows = [
            ("Volume Musica", f"{int(s.music_volume * 100)}%", s.music_volume),
            ("Volume Effetti (SFX)", f"{int(s.sfx_volume * 100)}%", s.sfx_volume),
            ("Modalita Schermo", "SCHERMO INTERO" if s.fullscreen else "FINESTRA", None),
            ("Vibrazione Schermo", "ON" if s.screen_shake else "OFF", None),
            ("Mostra FPS / Debug", "ON" if s.show_fps else "OFF", None),
            ("Speedrun (Cronometro)", "ON" if s.speedrun else "OFF", None),
            ("SALVA E TORNA INDIETRO", "", None),
            ("ESCI AL DESKTOP", "", None),
        ]

        self.row_rects.clear()
        for idx, (label, val, slider) in enumerate(rows):
            r = pygame.Rect(298, 122 + idx * 56, 684, 46)
            self.row_rects.append(r)
            sel = idx == self.selected
            bg = (146, 36, 48) if (sel and idx == 7) else ((44, 64, 122) if sel else ((64, 24, 34) if idx == 7 else (28, 32, 56)))
            bd = (255, 215, 0) if sel else (84, 96, 140)
            pygame.draw.rect(surface, bg, r, border_radius=12)
            pygame.draw.rect(surface, bd, r, 3 if sel else 1, border_radius=12)

            if idx in (6, 7):
                col_t = (105, 240, 174) if idx == 6 else (255, 210, 215)
                lbl_s = self.font_row.render(label, True, col_t)
                surface.blit(lbl_s, lbl_s.get_rect(center=r.center))
                continue

            surface.blit(self.font_row.render(label, True, (245, 248, 255)), (r.x + 22, r.y + 10))
            if slider is not None:
                bar = pygame.Rect(r.right - 250, r.y + 16, 160, 18)
                pygame.draw.rect(surface, (18, 20, 36), bar, border_radius=6)
                pygame.draw.rect(surface, (0, 229, 255), (bar.x, bar.y, int(bar.w * slider), bar.h), border_radius=6)
                pygame.draw.rect(surface, (255, 255, 255), bar, 1, border_radius=6)
                vt = self.font_row.render(val, True, (255, 215, 0))
                surface.blit(vt, (r.right - 78, r.y + 10))
            else:
                vt = self.font_row.render(f"<  {val}  >", True, (255, 215, 0))
                surface.blit(vt, (r.right - vt.get_width() - 24, r.y + 10))

        hint = self.font_sm.render(
            "D-Pad/Stick/Frecce: Muovi e Regola   |   A / Invio / Click: Conferma   |   B / ESC: Salva & Esci",
            True,
            (185, 205, 240),
        )
        surface.blit(hint, hint.get_rect(center=(640, 590)))
