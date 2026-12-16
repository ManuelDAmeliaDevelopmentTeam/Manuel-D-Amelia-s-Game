"""World Map 14 Mondi ridisegnata in HD: isole organiche multi-bioma, sentieri curvi, monumenti e UI arrotondata."""

from __future__ import annotations

import math
from typing import Any

import pygame

from game.core.fonts import get_font, get_title_font
from game.core.scene import BaseScene
from game.ui.cutscene_overlay import CutsceneOverlay
from game.ui.settings_overlay import SettingsOverlay


def _quad_bezier(p0: tuple[int, int], p1: tuple[float, float], p2: tuple[int, int], steps: int = 20) -> list[tuple[int, int]]:
    pts: list[tuple[int, int]] = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        pts.append((int(x), int(y)))
    return pts


def _curve_control(p0: tuple[int, int], p2: tuple[int, int], idx: int) -> tuple[float, float]:
    mx = (p0[0] + p2[0]) * 0.5
    my = (p0[1] + p2[1]) * 0.5
    dx = p2[0] - p0[0]
    dy = p2[1] - p0[1]
    dist = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / dist, dx / dist
    sign = 1.0 if idx % 2 == 0 else -1.0
    offset = min(46.0, dist * 0.24) * sign
    return (mx + nx * offset, my + ny * offset)


class WorldMapScene(BaseScene):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.selected_world = 1
        self.selected_level = 1
        self.t = 0.0
        self.cutscene = CutsceneOverlay(engine)
        self.settings_ui = SettingsOverlay(engine)
        self.world_rects: dict[int, pygame.Rect] = {}
        self.level_rects: list[pygame.Rect] = []
        self.hero_btn_rect = pygame.Rect(880, 608, 220, 88)
        self.save_btn_rect = pygame.Rect(1110, 598, 154, 32)
        self.settings_btn_rect = pygame.Rect(1110, 634, 154, 32)
        self.quit_btn_rect = pygame.Rect(1110, 670, 154, 32)

        self.font_lg = get_title_font(26)
        self.font_md = get_font(20)
        self.font_sm = get_font(16)

        self._map_bg: pygame.Surface = self._build_map_surface()
        self._route_curves: dict[int, list[tuple[int, int]]] = self._build_route_curves()

    def _build_route_curves(self) -> dict[int, list[tuple[int, int]]]:
        curves: dict[int, list[tuple[int, int]]] = {}
        order = self.engine.db.world_order
        for i in range(len(order) - 1):
            w1 = self.engine.db.worlds[order[i]]
            w2 = self.engine.db.worlds[order[i + 1]]
            p0 = (w1.map_pos[0], w1.map_pos[1])
            p2 = (w2.map_pos[0], w2.map_pos[1])
            ctrl = _curve_control(p0, p2, i)
            curves[order[i]] = _quad_bezier(p0, ctrl, p2, steps=22)
        return curves

    def _build_map_surface(self) -> pygame.Surface:
        """Costruisce la mappa base morbida, arrotondata e dettagliata a risoluzione nativa 1280x720."""
        surf = pygame.Surface((1280, 720))

        # 1. Gradiente oceano morbido
        for y in range(0, 720, 4):
            t = y / 720.0
            r = int(20 * (1 - t) + 42 * t)
            g = int(102 * (1 - t) + 162 * t)
            b = int(172 * (1 - t) + 224 * t)
            pygame.draw.rect(surf, (r, g, b), (0, y, 1280, 4))

        # Cerchi di profondità acquatica morbidi
        for cx, cy, rx, ry, col in [
            (220, 430, 170, 120, (52, 168, 226)),
            (630, 390, 220, 150, (50, 164, 222)),
            (1030, 360, 210, 180, (46, 156, 216)),
        ]:
            pygame.draw.ellipse(surf, col, (cx - rx, cy - ry, rx * 2, ry * 2))

        # 2. Lobi organici della terraferma (costa -> spiaggia dorata -> erba)
        lobes = [
            # Regione Ovest: Rieti, Como, Tel Aviv, Roma
            (130, 535, 115, 75),
            (205, 430, 125, 95),
            (325, 325, 130, 95),
            (440, 415, 130, 95),
            # Regione Centro: Ravenna, Messina, Napoli
            (555, 295, 125, 90),
            (660, 425, 135, 95),
            (760, 535, 120, 82),
            (600, 400, 160, 105),
            # Regione Est: Veneto, Tuff, Sicilia, Sardegna
            (855, 385, 125, 95),
            (945, 270, 125, 92),
            (1035, 420, 135, 100),
            (1100, 540, 115, 78),
            # Regione Nord-Est: Roma ITIS -> Predappio
            (1135, 365, 115, 95),
            (1135, 225, 115, 90),
            (1035, 150, 125, 84),
        ]

        # Alone acqua bassa turchese attorno alle coste
        for cx, cy, rx, ry in lobes:
            pygame.draw.ellipse(surf, (112, 218, 238), (cx - rx - 18, cy - ry - 14, (rx + 18) * 2, (ry + 14) * 2))
        # Spiaggia sabbiosa morbida
        for cx, cy, rx, ry in lobes:
            pygame.draw.ellipse(surf, (238, 212, 150), (cx - rx - 7, cy - ry - 6, (rx + 7) * 2, (ry + 6) * 2))
        # Prato smeraldo principale
        for cx, cy, rx, ry in lobes:
            pygame.draw.ellipse(surf, (84, 186, 94), (cx - rx, cy - ry, rx * 2, ry * 2))

        # 3. Zone Bioma arrotondate sopra il prato
        biome_patches = [
            # Lago di Como (Mondo 2)
            ((165, 455, 64, 34), (44, 168, 226)),
            # Quartiere Rosa-Terracotta di Sandy (Mondo 3)
            ((245, 268, 160, 110), (222, 118, 146)),
            # Mosaici dorati Ravenna/Messina (Mondo 5-6)
            ((490, 240, 135, 92), (102, 198, 148)),
            # Altopiano Viola Veneto/Tuff (Mondo 8-9)
            ((810, 225, 200, 185), (108, 92, 154)),
            # Area vulcanica Etna Sicilia (Mondo 10)
            ((960, 355, 145, 110), (146, 86, 72)),
            # Spiaggia Costa Smeralda (Mondo 11)
            ((1028, 495, 140, 82), (242, 220, 158)),
            # Terre oscure di Predappio (Mondo 13-14)
            ((955, 100, 245, 175), (92, 74, 112)),
        ]
        for rect, col in biome_patches:
            pygame.draw.ellipse(surf, col, rect)

        # 4. Colline morbide, alberelli rotondi & monumenti caratteristici dei mondi
        trees = [
            (72, 510), (178, 535), (275, 420), (382, 360), (495, 450),
            (615, 330), (705, 485), (812, 510), (805, 335), (508, 265),
        ]
        for tx, ty in trees:
            pygame.draw.ellipse(surf, (46, 128, 58), (tx - 16, ty - 14, 32, 24))
            pygame.draw.ellipse(surf, (108, 210, 104), (tx - 13, ty - 18, 24, 18))
            pygame.draw.rect(surf, (112, 72, 42), (tx - 3, ty + 4, 6, 8), border_radius=2)

        # Bandiera Arcobaleno a Tel Aviv Rossa (Mondo 3)
        fx, fy = 368, 276
        pygame.draw.rect(surf, (235, 235, 240), (fx, fy, 3, 30))
        for i, rc in enumerate([(229, 57, 53), (255, 167, 38), (255, 235, 59), (76, 175, 80), (66, 165, 245)]):
            pygame.draw.rect(surf, rc, (fx + 3, fy + i * 3, 22, 3))

        # Acquedotto Romano (Mondo 4)
        ax, ay = 472, 386
        pygame.draw.rect(surf, (214, 186, 138), (ax, ay, 48, 22), border_radius=4)
        for ox in (ax + 6, ax + 20, ax + 34):
            pygame.draw.ellipse(surf, (84, 186, 94), (ox, ay + 8, 8, 14))

        # Vulcano Etna con cratere di lava (Mondo 10)
        vx, vy = 1076, 386
        pygame.draw.polygon(surf, (84, 48, 44), [(vx - 28, vy + 24), (vx - 9, vy - 10), (vx + 9, vy - 10), (vx + 28, vy + 24)])
        pygame.draw.ellipse(surf, (255, 120, 32), (vx - 10, vy - 14, 20, 8))

        # Palme Costa Smeralda (Mondo 11)
        for px, py in [(1058, 536), (1148, 538)]:
            pygame.draw.rect(surf, (132, 88, 52), (px, py, 4, 18))
            pygame.draw.ellipse(surf, (56, 172, 82), (px - 10, py - 6, 24, 9))

        # Castello di Predappio maestoso al Mondo 14
        cx, cy = 992, 114
        pygame.draw.rect(surf, (52, 42, 68), (cx - 24, cy + 8, 48, 30), border_radius=4)
        for tx in (cx - 26, cx + 14):
            pygame.draw.rect(surf, (66, 52, 84), (tx, cy - 8, 14, 46), border_radius=3)
            pygame.draw.polygon(surf, (186, 34, 58), [(tx - 2, cy - 8), (tx + 7, cy - 22), (tx + 16, cy - 8)])
        pygame.draw.rect(surf, (255, 205, 80), (cx - 5, cy + 16, 10, 14), border_radius=3)

        return surf

    def on_enter(self, payload: dict[str, Any] | None = None) -> None:
        payload = payload or {}
        self.selected_world = max(1, min(14, payload.get("world_id", self.engine.state.current_world)))
        self.selected_level = max(1, min(10, payload.get("level_num", self.engine.state.current_level)))
        self.settings_ui.active = False
        self.engine.audio.play_bgm("explore")

        if "play_cutscene" in payload:
            self.cutscene.start(payload["play_cutscene"])
        elif "intro_story" not in self.engine.state.seen_cutscenes:
            self.engine.state.seen_cutscenes.add("intro_story")
            self.cutscene.start("intro_story")

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.settings_ui.active:
            self.settings_ui.handle_mouse(event)
            return

        if self.cutscene.active:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.cutscene.advance()
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for wid, r in self.world_rects.items():
                if r.collidepoint(event.pos) and wid <= self.engine.state.unlocked_world:
                    self.selected_world = wid
                    self.selected_level = 1
                    self.engine.audio.play_sfx("coin")
                    return
            for idx, r in enumerate(self.level_rects, start=1):
                if r.collidepoint(event.pos):
                    if self.engine.state.is_level_unlocked(self.selected_world, idx):
                        self.selected_level = idx
                        self._launch_selected()
                    else:
                        self.engine.audio.play_sfx("hurt")
                    return
            if self.hero_btn_rect.collidepoint(event.pos):
                self._cycle_hero_override()
            elif self.save_btn_rect.collidepoint(event.pos):
                self.engine.audio.play_sfx("clear")
                self.engine.save_now()
            elif self.settings_btn_rect.collidepoint(event.pos):
                self.settings_ui.open()
            elif self.quit_btn_rect.collidepoint(event.pos):
                self.engine.save_now()
                self.engine.running = False

    def _step_world(self, delta: int) -> None:
        nxt = max(1, min(self.engine.state.unlocked_world, self.selected_world + delta))
        if nxt != self.selected_world:
            self.selected_world = nxt
            self.selected_level = 1
            self.engine.audio.play_voice_bleep(1.1)

    def _step_level(self, delta: int) -> None:
        nxt = max(1, min(10, self.selected_level + delta))
        if self.engine.state.is_level_unlocked(self.selected_world, nxt):
            self.selected_level = nxt
            self.engine.audio.play_voice_bleep(1.0)

    def _cycle_hero_override(self) -> None:
        heroes = self.engine.state.unlocked_heroes
        if len(heroes) <= 1:
            return
        cur = self.get_active_hero_id()
        if cur in heroes:
            idx = (heroes.index(cur) + 1) % len(heroes)
            self.engine.state.selected_hero_override = heroes[idx]
        else:
            self.engine.state.selected_hero_override = None
        self.engine.audio.play_sfx("coin")

    def get_active_hero_id(self) -> str:
        world = self.engine.db.worlds[self.selected_world]
        if self.engine.state.selected_hero_override in self.engine.state.unlocked_heroes:
            if self.selected_world == 14 and self.selected_level == 10:
                return "ruggio"
            return self.engine.state.selected_hero_override
        return world.playable_char

    def _launch_selected(self) -> None:
        if not self.engine.state.is_level_unlocked(self.selected_world, self.selected_level):
            self.engine.audio.play_sfx("hurt")
            return
        self.engine.state.current_world = self.selected_world
        self.engine.state.current_level = self.selected_level
        self.engine.audio.play_sfx("jump")
        self.engine.switch_scene(
            "level",
            {
                "world_id": self.selected_world,
                "level_num": self.selected_level,
                "hero_id": self.get_active_hero_id(),
            },
        )

    def update(self, dt: float) -> None:
        self.t += dt
        snap = self.engine.input.update(dt)

        if self.settings_ui.active:
            self.settings_ui.update(snap)
            return

        if self.cutscene.active:
            self.cutscene.update(dt, snap.confirm_pressed)
            return

        if snap.nav_right:
            self._step_world(1)
        elif snap.nav_left:
            self._step_world(-1)
        elif snap.nav_up:
            self._step_level(-1)
        elif snap.nav_down:
            self._step_level(1)
        elif snap.tab_pressed:
            self._cycle_hero_override()
        elif snap.save_pressed:
            self.engine.audio.play_sfx("clear")
            self.engine.save_now()
        elif snap.pause_pressed:
            self.settings_ui.open()
        elif snap.cancel_pressed:
            self.engine.save_now()
            self.engine.switch_scene("title")
        elif snap.confirm_pressed:
            self._launch_selected()

    def render(self, surface: pygame.Surface) -> None:
        surface.blit(self._map_bg, (0, 0))

        # Scintille animate nell'oceano
        for i in range(14):
            sx = (i * 173 + 60) % 1200 + 40
            sy = (i * 97 + 120) % 440 + 110
            if int(self.t * 2.5 + i) % 3 == 0:
                pygame.draw.ellipse(surface, (180, 238, 255), (sx, sy, 14, 4))

        # Sentieri curvi morbide tra i 14 mondi (Spline di Bezier!)
        order = self.engine.db.world_order
        for i in range(len(order) - 1):
            wid_from = order[i]
            wid_to = order[i + 1]
            pts = self._route_curves[wid_from]
            unlocked = wid_to <= self.engine.state.unlocked_world
            # Ombra morbida del sentiero
            pygame.draw.lines(surface, (28, 62, 54), False, [(x, y + 3) for x, y in pts], 10 if unlocked else 6)
            if unlocked:
                pygame.draw.lines(surface, (255, 224, 102), False, pts, 6)
                dot_idx = int(self.t * 14 + i * 3) % len(pts)
                pygame.draw.circle(surface, (255, 255, 255), pts[dot_idx], 4)
            else:
                # Tratteggio curvo per sentieri bloccati
                for j in range(0, len(pts) - 1, 2):
                    pygame.draw.line(surface, (148, 162, 184), pts[j], pts[j + 1], 4)

        # Nodi Mondo arrotondati con piedistallo & aureola
        self.world_rects.clear()
        for wid in order:
            w = self.engine.db.worlds[wid]
            wx, wy = w.map_pos
            unlocked = wid <= self.engine.state.unlocked_world
            cleared = f"{wid}-10" in self.engine.state.completed_levels
            sel = wid == self.selected_world
            rad = 24 if sel else 18

            # Ombra morbida sotto il nodo
            pygame.draw.ellipse(surface, (22, 42, 48), (wx - rad - 2, wy + rad - 6, (rad + 2) * 2, 12))

            if sel:
                pulse = 30 + math.sin(self.t * 6) * 4
                halo = pygame.Surface((84, 84), pygame.SRCALPHA)
                pygame.draw.circle(halo, (255, 240, 120, 95), (42, 42), int(pulse))
                pygame.draw.circle(halo, (255, 255, 255, 210), (42, 42), int(pulse), 3)
                surface.blit(halo, (wx - 42, wy - 42))

            fill_col = (255, 215, 0) if cleared else (tuple(w.accent) if unlocked else (78, 86, 108))
            rim_col = (255, 255, 255) if sel else ((255, 245, 180) if cleared else (30, 26, 42))
            pygame.draw.circle(surface, fill_col, (wx, wy), rad)
            pygame.draw.circle(surface, rim_col, (wx, wy), rad, 3)

            # Riflesso lucido stile gemma arrotondata
            pygame.draw.ellipse(surface, (255, 255, 255), (wx - rad // 2, wy - rad + 4, rad, max(4, rad // 3)))

            num_lbl = self.font_sm.render(str(wid), True, (20, 16, 28) if (unlocked or cleared) else (200, 208, 224))
            surface.blit(num_lbl, num_lbl.get_rect(center=(wx, wy + 1)))
            self.world_rects[wid] = pygame.Rect(wx - 26, wy - 26, 52, 52)

        # Personaggio attivo animato sopra il mondo selezionato
        sw = self.engine.db.worlds[self.selected_world]
        hero_id = self.get_active_hero_id()
        pose = ("idle0", "idle1", "idle2")[int(self.t * 4) % 3]
        hspr = self.engine.assets.get_hero_sprite(hero_id, pose, False)
        bob_y = int(math.sin(self.t * 5) * 3)
        hero_y = max(92, sw.map_pos[1] - 78 + bob_y)
        surface.blit(hspr, (sw.map_pos[0] - 32, hero_y))

        # Etichetta arrotondata flottante vicino al mondo selezionato
        short_name = sw.name.split("—")[0].strip()
        lbl_surf = self.font_sm.render(short_name, True, (255, 255, 255))
        pill_w = lbl_surf.get_width() + 20
        px = max(20, min(1260 - pill_w, sw.map_pos[0] - pill_w // 2))
        py = min(550, sw.map_pos[1] + 28)
        pill = pygame.Surface((pill_w, 26), pygame.SRCALPHA)
        pygame.draw.rect(pill, (16, 20, 42, 215), pill.get_rect(), border_radius=13)
        pygame.draw.rect(pill, (255, 215, 0, 210), pill.get_rect(), 2, border_radius=13)
        surface.blit(pill, (px, py))
        surface.blit(lbl_surf, (px + 10, py + 4))

        # Nuvole morbide che scorrono nel cielo
        for idx_c, (base_x, cy, cw, spd) in enumerate([(120, 125, 96, 12), (480, 155, 118, 9), (860, 118, 104, 14)]):
            cx = int((base_x + self.t * spd) % 1420) - 120
            cloud = pygame.Surface((cw, 38), pygame.SRCALPHA)
            pygame.draw.ellipse(cloud, (255, 255, 255, 145), (0, 12, cw, 26))
            pygame.draw.ellipse(cloud, (255, 255, 255, 165), (cw // 5, 2, int(cw * 0.58), 28))
            surface.blit(cloud, (cx, cy))

        # Pannello superiore arrotondato
        top = pygame.Surface((1248, 76), pygame.SRCALPHA)
        pygame.draw.rect(top, (14, 18, 38, 224), top.get_rect(), border_radius=20)
        pygame.draw.rect(top, (255, 215, 0, 220), top.get_rect(), 2, border_radius=20)
        surface.blit(top, (16, 12))
        surface.blit(self.font_lg.render(sw.name, True, (255, 215, 0)), (34, 18))
        surface.blit(self.font_sm.render(sw.description, True, (225, 240, 255)), (34, 54))
        star_lbl = self.font_md.render(f"Stelle: {self.engine.state.total_star_coins()}/420", True, (255, 230, 90))
        surface.blit(star_lbl, (1106, 24))

        # Pannello inferiore livelli (2x5 arrotondato)
        bot = pygame.Surface((848, 122), pygame.SRCALPHA)
        pygame.draw.rect(bot, (14, 18, 38, 232), bot.get_rect(), border_radius=20)
        pygame.draw.rect(bot, (128, 222, 234, 220), bot.get_rect(), 2, border_radius=20)
        surface.blit(bot, (16, 586))

        self.level_rects.clear()
        for lv in range(1, 11):
            row = (lv - 1) // 5
            col_i = (lv - 1) % 5
            r = pygame.Rect(28 + col_i * 165, 595 + row * 52, 158, 46)
            self.level_rects.append(r)
            unlocked = self.engine.state.is_level_unlocked(self.selected_world, lv)
            done = f"{self.selected_world}-{lv}" in self.engine.state.completed_levels
            is_sel = lv == self.selected_level
            bg = (211, 47, 47) if (is_sel and lv == 10) else ((48, 76, 142) if is_sel else (26, 32, 60))
            if not unlocked:
                bg = (22, 24, 36)
            pygame.draw.rect(surface, bg, r, border_radius=13)
            pygame.draw.rect(surface, (255, 215, 0) if is_sel else (95, 112, 156), r, 3 if is_sel else 1, border_radius=13)
            title = "10 BOSS!" if lv == 10 else f"Liv. {lv}"
            status = "FATTO" if done else ("PRONTO" if unlocked else "BLOCC.")
            surface.blit(self.font_md.render(title, True, (255, 255, 255) if unlocked else (130, 135, 150)), (r.x + 10, r.y + 4))
            surface.blit(self.font_sm.render(status, True, (105, 240, 174) if done else ((255, 215, 0) if unlocked else (140, 90, 90))), (r.x + 10, r.y + 25))
            stars = self.engine.state.get_level_stars(self.selected_world, lv)
            for si in range(3):
                sx = r.right - 44 + si * 14
                sy = r.y + 31
                if stars[si]:
                    pygame.draw.circle(surface, (255, 215, 0), (sx, sy), 5)
                    pygame.draw.circle(surface, (255, 255, 230), (sx, sy), 5, 1)
                else:
                    pygame.draw.circle(surface, (36, 40, 62), (sx, sy), 5)
                    pygame.draw.circle(surface, (100, 112, 148), (sx, sy), 5, 1)

        # Scheda Eroe & Azioni arrotondate
        pygame.draw.rect(surface, (16, 22, 46), self.hero_btn_rect, border_radius=16)
        pygame.draw.rect(surface, (255, 215, 0), self.hero_btn_rect, 2, border_radius=16)
        hp = pygame.transform.scale(self.engine.assets.get_portrait(hero_id), (56, 56))
        surface.blit(hp, (self.hero_btn_rect.x + 10, self.hero_btn_rect.y + 12))
        hchar = self.engine.db.characters[hero_id]
        surface.blit(self.font_md.render(hchar.name, True, tuple(hchar.palette["secondary"])), (self.hero_btn_rect.x + 74, self.hero_btn_rect.y + 14))
        surface.blit(self.font_sm.render("[TAB / Y] Eroe", True, (200, 225, 255)), (self.hero_btn_rect.x + 74, self.hero_btn_rect.y + 44))

        pygame.draw.rect(surface, (26, 98, 58), self.save_btn_rect, border_radius=12)
        pygame.draw.rect(surface, (105, 240, 174), self.save_btn_rect, 2, border_radius=12)
        st = self.font_sm.render("[F5 / X] SALVA", True, (255, 255, 255))
        surface.blit(st, st.get_rect(center=self.save_btn_rect.center))

        pygame.draw.rect(surface, (34, 44, 82), self.settings_btn_rect, border_radius=10)
        pygame.draw.rect(surface, (128, 222, 234), self.settings_btn_rect, 2, border_radius=10)
        ot = self.font_sm.render("[ESC/Start] OPZIONI", True, (255, 255, 255))
        surface.blit(ot, ot.get_rect(center=self.settings_btn_rect.center))

        pygame.draw.rect(surface, (132, 34, 46), self.quit_btn_rect, border_radius=10)
        pygame.draw.rect(surface, (255, 118, 128), self.quit_btn_rect, 2, border_radius=10)
        qt = self.font_sm.render("ESCI AL DESKTOP", True, (255, 255, 255))
        surface.blit(qt, qt.get_rect(center=self.quit_btn_rect.center))

        self.engine.vfx.render(surface, 0, 0)
        self.cutscene.render(surface)
        self.settings_ui.render(surface)
