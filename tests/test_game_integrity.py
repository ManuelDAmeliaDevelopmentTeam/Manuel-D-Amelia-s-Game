"""Suite di test automatici per la versione 2D Pixel Art (14 Mondi x 10 Livelli = 140 Livelli)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from game.core.engine import GameEngine
from game.core.save_system import get_save_path, load_game, save_game
from game.core.settings import GameSettings, load_settings, save_settings
from game.core.state import GameState
from game.data_loader import load_database
from game.platformer.level_generator import build_level

EXPECTED_CHARACTERS = {
    "manuel_damelia",
    "manueltrack",
    "sandy",
    "leo",
    "nadir",
    "nova",
    "fabeeo",
    "lolluz",
    "shoy",
    "karl",
    "jacopo",
    "ruggio",
    "sardina",
    "dario",
}

ORIGINAL_ENEMY_KINDS = {"ping_slime", "ban_drone", "wall_crawler", "troll_turret"}


class TestGame2DIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.db = load_database()
        cls.engine = GameEngine(headless=True)

    def test_14_characters_and_no_forbidden_ruggio_detail(self) -> None:
        self.assertEqual(set(self.db.characters.keys()), EXPECTED_CHARACTERS)
        data_dir = Path(__file__).resolve().parent.parent / "data"
        forbidden = ("sovrappeso", "grasso", "obeso", "ciccione", "dimagrito")
        for jf in data_dir.glob("*.json"):
            txt = jf.read_text(encoding="utf-8").lower()
            for word in forbidden:
                self.assertNotIn(word, txt, f"Parola vietata '{word}' in {jf.name}")

    def test_14_worlds_140_levels_secrets_stars_and_animations(self) -> None:
        self.assertEqual(len(self.db.worlds), 14)
        for wid in range(1, 15):
            w = self.db.worlds[wid]
            self.assertIn(w.playable_char, self.db.characters)
            if 2 <= wid <= 12:
                prev_unlock = self.db.worlds[wid - 1].unlock_char
                self.assertEqual(w.playable_char, prev_unlock, f"Mondo {wid} deve usare {prev_unlock}")

            for lv_num in range(1, 11):
                lvl = build_level(wid, lv_num)
                self.assertEqual(lvl.has_boss, lv_num == 10)
                self.assertGreaterEqual(lvl.cols, 96, f"Livello {wid}-{lv_num} troppo corto")
                for es in lvl.enemy_spawns:
                    self.assertIn(es.kind, ORIGINAL_ENEMY_KINDS)
                self.assertTrue(lvl.is_solid(int(lvl.spawn_x // 48), 13))
                self.assertTrue(lvl.is_solid(int(lvl.goal_x // 48), 13))

                # 3 Monete Stella [0, 1] nel livello + [2] nella Bonus Room segreta
                lvl_stars = {c.star_index for c in lvl.coins if c.star_index is not None}
                portal_stars = {p.reward_star_index for p in lvl.portals}
                self.assertEqual(sorted(lvl_stars | portal_stars), [0, 1, 2], f"Livello {wid}-{lv_num} deve avere 3 Monete Stella")

                # Almeno 1 Portale / Tunnel Segreto stile Super Mario verso schermata minigioco
                self.assertGreaterEqual(len(lvl.portals), 1, f"Livello {wid}-{lv_num} senza portale/tunnel segreto")
                self.assertIn(lvl.portals[0].style, ("warp_pipe", "portal"))
                self.assertIn(lvl.portals[0].minigame_kind, ("coin_rush", "block_jackpot", "parry_arena", "target_gallery"))

        # Verifica che TUTTI i 140 livelli (14 mondi x 10 livelli) abbiano layout e griglie diverse!
        all_signatures = set()
        for wid in range(1, 15):
            for lv_num in range(1, 11):
                lvl = build_level(wid, lv_num)
                sig = (lvl.cols, tuple(tuple(row) for row in lvl.grid), tuple((s.dx, s.dy) for s in lvl.saws))
                all_signatures.add(sig)
        self.assertEqual(len(all_signatures), 140, "Tutti e 140 i livelli devono avere geometria distinta")
        self.assertTrue(any(build_level(1, 2).grid[r][c] == "J" for r in range(15) for c in range(build_level(1, 2).cols)))
        self.assertGreaterEqual(len(build_level(1, 7).saws), 1)
        self.assertGreaterEqual(len(build_level(10, 4).water_zones), 1)

        from game.platformer.enemy import PixelEnemy

        turret = PixelEnemy("troll_turret", 400.0, 480.0)
        turret.y = turret.base_y + 48.0
        self.assertTrue(turret.hidden_in_tube)
        self.assertEqual(turret.rect.height, 0)
        turret.y = turret.base_y
        self.assertFalse(turret.hidden_in_tube)
        self.assertGreater(turret.rect.height, 20)

        # Verifica 4 tipi di mostri stile Super Mario, blocchi '!' e Stellina Invincibilità
        from game.core.input_manager import InputSnapshot
        from game.platformer.level import TILE_SIZE, LevelData
        from game.platformer.player import PlatformPlayer

        pl = PlatformPlayer(100.0, 400.0, (255, 255, 255))
        self.assertEqual(pl.max_hp, 3)
        self.assertEqual(pl.hp, 3)

        # 1. ping_slime: 1 salto sopra -> sconfitto subito
        ps = PixelEnemy("ping_slime", 400.0, 480.0)
        self.assertEqual(ps.stomp(), "killed")
        self.assertFalse(ps.alive)

        # 2. ban_drone -> ban_core (tartaruga): schiacci e lanci il guscio
        bd = PixelEnemy("ban_drone", 400.0, 480.0)
        self.assertEqual(bd.stomp(), "shelled")
        self.assertEqual(bd.kind, "ban_core")
        self.assertFalse(bd.core_moving)
        bd.kick(1.0)
        self.assertTrue(bd.core_moving)
        self.assertGreater(bd.vx, 300.0)

        # 3. wall_crawler: gira a 360 gradi attorno a una piattaforma restando attaccato al soffitto
        crawl_lvl = LevelData(world_id=1, level_num=1, cols=20, rows=15)
        crawl_lvl.grid = [["" for _ in range(20)] for _ in range(15)]
        for cc in range(6, 10):
            crawl_lvl.grid[8][cc] = "B"
        wc = PixelEnemy("wall_crawler", 7 * TILE_SIZE + 24, 8 * TILE_SIZE, facing_left=False)
        angles_seen = set()
        for _ in range(280):
            wc.update(1 / 60, crawl_lvl, 100.0, [])
            angles_seen.add(wc.angle_deg)
        self.assertIn(0.0, angles_seen)
        self.assertIn(180.0, angles_seen)  # Ha camminato a testa in giù sul soffitto!
        self.assertTrue(90.0 in angles_seen or 270.0 in angles_seen)

        # 4. Blocco '!' ("E") -> "X" nelle pianure (con terreno "G" sotto) e Stellina invincibilità
        lvl_e = build_level(1, 2)
        eblock_coords = [(r, c) for r in range(15) for c in range(lvl_e.cols) if lvl_e.grid[r][c] == "E"]
        self.assertGreaterEqual(len(eblock_coords), 1)
        for er, ec in eblock_coords:
            self.assertEqual(lvl_e.grid[er + 3][ec], "G")
        e_lvl = LevelData(world_id=1, level_num=1, cols=10, rows=15)
        e_lvl.grid = [["" for _ in range(10)] for _ in range(15)]
        e_lvl.grid[6][4] = "E"
        pl_e = PlatformPlayer(4 * TILE_SIZE + 24, 7 * TILE_SIZE + pl.h - 2, (255, 255, 255))
        pl_e.vy = -300.0
        ev_e = pl_e._resolve_y(e_lvl, pl_e.y + 10, self.engine.audio, self.engine.vfx)
        self.assertEqual(ev_e, "eblock_hit")
        self.assertEqual(e_lvl.grid[6][4], "X")

        pl_e.star_timer = 10.0
        self.assertFalse(pl_e.take_damage(self.engine.audio, self.engine.vfx))
        self.assertEqual(pl_e.hp, 3)
        pl_e.y = e_lvl.rows * TILE_SIZE + 120
        self.assertEqual(
            pl_e.update(1 / 60, InputSnapshot(), e_lvl, 0.0, [], [], [], self.engine.audio, self.engine.vfx),
            "fell",
        )
        self.assertGreaterEqual(len(self.engine.assets.star_powerup_frames), 4)
        self.assertGreaterEqual(len(build_level(1, 2).enemy_spawns), 10)

        # Verifica che tutti gli sprite animati esistano con le dimensioni corrette
        poses = ("idle0", "idle1", "idle2", "run0", "run1", "run2", "run3", "jump0", "jump1")
        for cid in EXPECTED_CHARACTERS:
            self.assertEqual(self.engine.assets.get_portrait(cid).get_size(), (160, 160))
            for pose in poses:
                self.assertEqual(self.engine.assets.get_hero_sprite(cid, pose, False).get_size(), (64, 64))
        for ek in ORIGINAL_ENEMY_KINDS:
            for fr in range(4):
                self.assertEqual(self.engine.assets.get_enemy_sprite(ek, fr, False).get_size(), (48, 48))
        self.assertGreaterEqual(len(self.engine.assets.star_coin_frames), 4)
        self.assertGreaterEqual(len(self.engine.assets.red_coin_frames), 4)
        self.assertGreaterEqual(len(self.engine.assets.coin_frames), 4)
        self.assertGreaterEqual(len(self.engine.assets.moving_plat_frames), 4)
        atk_spr = self.engine.assets.get_boss_sprite("mushroom_monarch", 1, 0.2, 0.0, True, is_attacking=True)
        self.assertGreater(atk_spr.get_width(), 48)
        # World 14 must end with Ruggio saving Sardina from Dario!
        self.assertEqual(self.db.worlds[14].playable_char, "ruggio")
        self.assertEqual(self.db.worlds[14].unlock_char, "sardina")
        self.assertEqual(self.db.worlds[14].boss_style, "dario_final")

    def test_dario_twist_not_spoiled_early(self) -> None:
        for wid in range(1, 14):
            w = self.db.worlds[wid]
            self.assertNotIn("dario", w.boss_name.lower())
            self.assertNotIn("dario", w.description.lower())
        self.assertNotIn("dario", self.db.worlds[14].boss_name.lower())

        for key, lines in self.db.cutscenes.items():
            if key in ("intro_story", "world_clear_12", "dario_reveal_pre_boss", "ending_rescue"):
                continue
            for l in lines:
                self.assertNotIn("dario", l["text"].lower())

    def test_state_progression_and_hero_unlocks(self) -> None:
        st = GameState()
        self.assertTrue(st.is_level_unlocked(1, 1))
        self.assertFalse(st.is_level_unlocked(1, 2))
        st.mark_level_complete(1, 1, "manueltrack")
        self.assertTrue(st.is_level_unlocked(1, 2))
        for lv in range(2, 11):
            st.mark_level_complete(1, lv, "manueltrack")
        self.assertEqual(st.unlocked_world, 2)
        self.assertIn("manueltrack", st.unlocked_heroes)
        st.collect_star_coin(1, 1, 0)
        st.collect_star_coin(1, 1, 2)
        self.assertEqual(st.get_level_stars(1, 1), [True, False, True])
        self.assertEqual(st.total_star_coins(), 2)
        restored = GameState.from_dict(st.to_dict())
        self.assertEqual(restored.unlocked_world, 2)
        self.assertIn("manueltrack", restored.unlocked_heroes)
        self.assertEqual(restored.get_level_stars(1, 1), [True, False, True])
        self.assertEqual(restored.total_star_coins(), 2)

    def test_all_scenes_and_featured_worlds_render_headless(self) -> None:
        for scene, payload in [
            ("title", None),
            ("world_map", {"world_id": 3, "level_num": 1}),
            ("level", {"world_id": 1, "level_num": 1}),
            ("level", {"world_id": 3, "level_num": 2}),   # Sandy's Gay & Communist Israel
            ("level", {"world_id": 12, "level_num": 10}), # Ruggio ITIS Boss
            ("level", {"world_id": 14, "level_num": 10}), # Predappio Castle Final Boss
            ("bonus_room", {"world_id": 1, "level_num": 1, "minigame_kind": "coin_rush"}),
            ("bonus_room", {"world_id": 3, "level_num": 2, "minigame_kind": "block_jackpot"}),
            ("bonus_room", {"world_id": 10, "level_num": 3, "minigame_kind": "parry_arena"}),
            ("bonus_room", {"world_id": 6, "level_num": 4, "minigame_kind": "target_gallery"}),
            ("intro", {"replay": True}),
            ("ending", None),
        ]:
            self.engine.switch_scene(scene, payload, instant=True)
            self.engine.current_scene.update(0.016)
            self.engine.render_frame()

    def test_settings_and_gamepad_ui_navigation(self) -> None:
        import pygame

        # Verifica impostazioni audio/video persistenti
        s = GameSettings(music_volume=0.3, sfx_volume=0.8, fullscreen=False, screen_shake=False, show_fps=True, speedrun=True)
        save_settings(s)
        loaded = load_settings()
        self.assertEqual(loaded.music_volume, 0.3)
        self.assertEqual(loaded.sfx_volume, 0.8)
        self.assertFalse(loaded.screen_shake)
        self.assertTrue(loaded.show_fps)
        self.assertTrue(loaded.speedrun)

        self.engine.settings.speedrun = True
        self.engine.switch_scene("level", {"world_id": 1, "level_num": 1}, instant=True)
        self.engine.state.play_time_sec = 75.42
        self.engine.render_frame()
        self.engine.settings.speedrun = False

        # Ripristina default puliti
        save_settings(GameSettings())

        # Verifica salvataggio manuale su disco (ripristina stato precedente dopo il test)
        save_p = get_save_path()
        prev_save = save_p.read_bytes() if save_p.exists() else None
        try:
            st = GameState(current_world=4, current_level=2, coins=33)
            save_game(st)
            st_loaded = load_game()
            self.assertEqual(st_loaded.current_world, 4)
            self.assertEqual(st_loaded.coins, 33)
        finally:
            if prev_save is not None:
                save_p.write_bytes(prev_save)
            elif save_p.exists():
                save_p.unlink()

        # Simula navigazione completa Gamepad su Settings & Pause menu
        self.engine.settings.music_volume = 0.5
        self.engine.apply_settings()
        self.engine.switch_scene("title", instant=True)
        title = self.engine.current_scene
        title.settings_ui.open()
        self.assertTrue(title.settings_ui.active)
        self.engine.input.handle_event(pygame.event.Event(pygame.JOYHATMOTION, {"joy": 0, "hat": 0, "value": (-1, 0)}))
        title.update(0.016)
        self.assertAlmostEqual(self.engine.settings.music_volume, 0.4, places=2)
        self.engine.input.handle_event(pygame.event.Event(pygame.JOYBUTTONDOWN, {"joy": 0, "button": 1}))
        title.update(0.016)
        self.assertFalse(title.settings_ui.active)

        # Simula Gamepad LB soundboard e Start pausa in LevelScene
        self.engine.switch_scene("level", {"world_id": 1, "level_num": 1}, instant=True)
        lvl = self.engine.current_scene
        self.engine.input.handle_event(pygame.event.Event(pygame.JOYBUTTONDOWN, {"joy": 0, "button": 4}))
        lvl.update(0.016)
        self.assertGreaterEqual(self.engine.state.soundboard_uses, 1)
        self.engine.input.handle_event(pygame.event.Event(pygame.JOYBUTTONDOWN, {"joy": 0, "button": 7}))
        lvl.update(0.016)
        self.assertTrue(lvl.paused)
        lvl.render(self.engine.screen)

    def test_trampoline_bounce_and_fonts(self) -> None:
        from game.core.fonts import get_font, get_title_font
        from game.core.input_manager import InputSnapshot
        from game.platformer.level import TILE_SIZE
        from game.platformer.player import PlatformPlayer

        self.assertIsNot(get_title_font(24), get_font(24))

        # Test trampoline off-center bounce without holding jump
        from game.platformer.level import LevelData

        lvl = build_level(1, 2)
        tr_pos = next(((c, r) for r in range(lvl.rows) for c in range(lvl.cols) if lvl.grid[r][c] == "J"), None)
        if tr_pos is None:
            lvl.grid[12][5] = "J"
            tr_pos = (5, 12)
        tc, tr = tr_pos
        p = PlatformPlayer(tc * TILE_SIZE + 8.0, float(tr * TILE_SIZE - 4), (255, 215, 0))
        p.vy = 180.0
        snap = InputSnapshot(jump_held=False)
        shots = []
        p.update(0.016, snap, lvl, 0.0, [], [], shots, self.engine.audio, self.engine.vfx)
        self.assertLess(p.vy, -750.0, "Trampolino deve lanciare anche sui bordi senza tenere premuto salto")
        start_y = p.y
        for _ in range(12):
            p.update(0.016, snap, lvl, 0.0, [], [], shots, self.engine.audio, self.engine.vfx)
        self.assertLess(p.y, start_y - 110.0, "Jump-cut non deve frenare il rimbalzo del trampolino")

    def test_bonus_room_red_coins_unlock_and_easy_big_coin_pickup(self) -> None:
        from game.platformer.level import TILE_SIZE

        self.engine.state = GameState()
        self.engine.switch_scene("bonus_room", {"world_id": 1, "level_num": 1, "minigame_kind": "coin_rush"}, instant=True)
        br = self.engine.current_scene
        self.assertFalse(br.star_unlocked)
        # Walk over big coin while locked -> must stay locked
        br.player.x = 13 * TILE_SIZE + 24
        br.player.y = 13 * TILE_SIZE
        br.update(0.016)
        self.assertFalse(br.star_collected)
        # Collect all Red Coins -> unlocks big coin and extends timer
        for c in br.level.coins:
            if c.star_index is None and not c.is_pink_parry:
                c.collected = True
        br.update(0.016)
        self.assertTrue(br.star_unlocked)
        # Standing/walking on the central island immediately grabs the Big Coin!
        br.player.x = 13 * TILE_SIZE + 24
        br.player.y = 10 * TILE_SIZE
        br.update(0.016)
        self.assertTrue(br.star_collected, "La Monetona deve essere facilissima da prendere una volta sbloccata")
        self.assertTrue(self.engine.state.get_level_stars(1, 1)[2])

    def test_audio_fade_transition_between_tracks(self) -> None:
        from game.core.audio import AudioManager

        am = AudioManager(enabled=False, music_volume=0.8)
        am.enabled = True
        am._current_track_path = "map.ogg"
        # Simula una transizione di traccia senza altoparlante hardware
        am._pending_track_path = "world1.ogg"
        am._fade_state = "out"
        am._fade_timer = 0.0
        self.assertLess(am._effective_music_volume(), 0.81)
        am.update(0.21)
        self.assertAlmostEqual(am._effective_music_volume(), 0.4, places=1)
        # In target_gallery minigioco i 6 bersagli devono poter sbloccare la Monetona!
        self.engine.state = GameState()
        self.engine.switch_scene("bonus_room", {"world_id": 2, "level_num": 4, "minigame_kind": "target_gallery"}, instant=True)
        tg_scene = self.engine.current_scene
        self.assertEqual(len(tg_scene.targets), 6)
        for tg in tg_scene.targets:
            tg.hit = True
        tg_scene.update(0.016)
        self.assertTrue(tg_scene.star_unlocked)

    def _run_intro(self, replay: bool) -> object:
        self.engine._pending_switch = None
        self.engine.state = GameState()
        self.engine.switch_scene("intro", {"replay": replay}, instant=True)
        sc = self.engine.current_scene
        guard = 0
        while not sc.finished and guard < 5000:
            sc.update(0.2)
            sc.render(self.engine.screen)
            guard += 1
        self.assertTrue(sc.finished, "Il video introduttivo deve terminare da solo")
        return sc

    def test_intro_cinematic_structure_and_flow(self) -> None:
        import json

        data_path = Path(__file__).resolve().parent.parent / "data" / "intro_cinematic.json"
        script = json.loads(data_path.read_text(encoding="utf-8"))

        # Call iniziale: partecipano tutti e 14; Sardina fa la battuta su Ruggio e Dario è 'teso' subito dopo
        speakers1 = {ln["speaker"] for ln in script["call1"]}
        self.assertEqual(speakers1, EXPECTED_CHARACTERS)
        idx_joke = next(i for i, ln in enumerate(script["call1"]) if ln["speaker"] == "sardina" and "Ruggio" in ln["text"])
        self.assertEqual(script["call1"][idx_joke + 1]["speaker"], "ruggio")
        self.assertEqual(script["call1"][idx_joke + 1].get("mark"), "dario_tense")
        self.assertIn("avvicinarmi a lei", script["dario_thought"])

        # Il rapitore è mascherato: mai nominato nelle didascalie/urla del rapimento
        abd = script["abduction"]
        blob = " ".join([c[2] for c in abd["captions"]] + [s[2] for s in abd["shouts"]]).lower()
        self.assertNotIn("dario", blob)
        self.assertIn("mascherata", blob)

        # Litigio: Dario e Sardina assenti; ognuno sceglie la fazione coerente con characters.json
        speakers2 = {ln["speaker"] for ln in script["call2"] if "speaker" in ln}
        self.assertNotIn("dario", speakers2)
        self.assertNotIn("sardina", speakers2)
        for ln in script["call2"]:
            if ln.get("side"):
                faction = self.db.characters[ln["speaker"]].faction
                self.assertEqual(ln["side"], "bounty" if faction == "bounty" else "manuel", ln["speaker"])
        sides = {ln["side"] for ln in script["call2"] if ln.get("side")}
        self.assertEqual(sides, {"bounty", "manuel"})
        leavers = {ln["leave"] for ln in script["call2"] if ln.get("leave")}
        self.assertEqual(leavers, EXPECTED_CHARACTERS - {"manuel_damelia", "dario", "sardina"})
        self.assertTrue(all(ln["speaker"] == "manuel_damelia" for ln in script["outro"]))

        # Riproduzione completa: fasi nell'ordine giusto e ritorno alla mappa (nuova campagna) o al titolo (replay)
        sc = self._run_intro(replay=False)
        self.assertEqual(sc.visited, ["call1", "thought", "abduct", "call2", "outro", "card"])
        self.assertIn("intro_story", self.engine.state.seen_cutscenes)
        self.assertEqual(self.engine._pending_switch[0], "world_map")

        sc = self._run_intro(replay=True)
        self.assertEqual(self.engine._pending_switch[0], "title")

        # Salto con ESC/Start
        self.engine._pending_switch = None
        self.engine.switch_scene("intro", {"replay": False}, instant=True)
        sc = self.engine.current_scene
        import pygame

        self.engine.input.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))
        sc.update(0.016)
        self.assertTrue(sc.finished)

        # 'Nuova campagna' parte sempre dal video
        self.engine._pending_switch = None
        self.engine.switch_scene("title", instant=True)
        self.engine.new_game()
        self.assertEqual(self.engine._pending_switch[0], "intro")
        self.engine._pending_switch = None
        self.engine.switch_scene("title", instant=True)

    def test_outro_cinematic_structure_and_flow(self) -> None:
        import json

        data_path = Path(__file__).resolve().parent.parent / "data" / "outro_cinematic.json"
        script = json.loads(data_path.read_text(encoding="utf-8"))

        speakers = {ln["speaker"] for ln in script["call_reunion"]}
        self.assertEqual(speakers, EXPECTED_CHARACTERS)
        self.assertIn("MANUEL! BASTA GIOCARE, ADESSO ANDIAMO AL SUPERMERCATO", script["sabwilly_line"])
        self.assertTrue(script["manuel_scream"].startswith("NOOOO"))

        # Titolo deve permettere di guardare sia l'intro che il finale
        self.engine._pending_switch = None
        self.engine.switch_scene("title", instant=True)
        actions = [a for a, _ in self.engine.current_scene.menu_items]
        self.assertIn("intro", actions)
        self.assertIn("outro_video", actions)

        for replay, expected_next in ((False, "ending"), (True, "title")):
            self.engine._pending_switch = None
            self.engine.switch_scene("outro_video", {"replay": replay}, instant=True)
            sc = self.engine.current_scene
            guard = 0
            while not sc.finished and guard < 4000:
                sc.update(0.2)
                sc.render(self.engine.screen)
                guard += 1
            self.assertTrue(sc.finished)
            self.assertEqual(sc.visited, ["call_reunion", "sabwilly_enter", "manuel_scream", "teaser_card"])
            self.assertEqual(self.engine._pending_switch[0], expected_next)

    def test_world_clear_recruitment_mini_cutscene(self) -> None:
        from game.scenes import room_art
        from game.scenes.world_clear_scene import load_unlock_scenes

        data = load_unlock_scenes()
        self.assertEqual(set(data.keys()), {str(i) for i in range(1, 14)})
        rooms_seen = set()
        for wid_s, sd in data.items():
            wid = int(wid_s)
            self.assertIn(sd["room"], room_art.ROOMS)
            rooms_seen.add(sd["room"])
            self.assertIn(sd["hero"], self.db.characters)
            self.assertIn(sd["ally"], self.db.characters)
            self.assertGreaterEqual(len(sd["lines"]), 7)
            for ln in sd["lines"]:
                self.assertIn(ln["speaker"], self.db.characters)
                low = ln["text"].lower()
                self.assertNotIn("dario", low)
                self.assertNotIn("sovrappeso", low)
        self.assertEqual(len(rooms_seen), 13)
        # ogni camera unica = personaggio da sbloccare (mondi 1..11) con le sue stanze caratteristiche
        for wid in range(1, 12):
            self.assertEqual(data[str(wid)]["room"], self.db.worlds[wid].unlock_char)
            self.assertEqual(data[str(wid)]["ally"], self.db.worlds[wid].unlock_char)

        for wid in range(1, 14):
            self.engine._pending_switch = None
            self.engine.switch_scene("world_clear", {"world_id": wid, "next_world": wid + 1}, instant=True)
            sc = self.engine.current_scene
            stages_seen = []
            guard = 0
            while self.engine._pending_switch is None and guard < 3000:
                if not stages_seen or stages_seen[-1] != sc.stage:
                    stages_seen.append(sc.stage)
                sc.update(0.1)
                sc.render(self.engine.screen)
                guard += 1
            expected = ["title", "knock", "enter", "talk", "depart"] if sc.has_door else ["title", "enter", "talk", "depart"]
            self.assertEqual(stages_seen, expected, f"world {wid}")
            self.assertEqual(self.engine._pending_switch[0], "world_map")
            self.assertEqual(self.engine._pending_switch[1]["world_id"], wid + 1)
            self.assertEqual(self.engine.current_scene.line_idx, len(sc.lines))


if __name__ == "__main__":
    unittest.main()
