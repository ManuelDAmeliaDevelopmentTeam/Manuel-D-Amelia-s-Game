"""GameEngine centrale: finestra HD 1280x720, loop 60 FPS, InputManager (KB+Mouse+Gamepad) e scene manager."""

from __future__ import annotations

from typing import Any

import pygame

from game.core.assets import AssetManager
from game.core.audio import AudioManager
from game.core.fonts import get_font
from game.core.input_manager import InputManager
from game.core.particles import VFXManager
from game.core.save_system import load_game, save_game
from game.core.scene import BaseScene
from game.core.settings import GameSettings, load_settings, save_settings
from game.core.state import GameState
from game.data_loader import GameDatabase, load_database

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60


class GameEngine:
    def __init__(self, headless: bool = False) -> None:
        self.headless = headless
        if not pygame.get_init():
            pygame.init()

        flags = pygame.SCALED | pygame.RESIZABLE
        self.settings: GameSettings = load_settings()
        if headless:
            if pygame.display.get_surface() is None:
                try:
                    self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
                except pygame.error:
                    self.screen = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            else:
                self.screen = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        else:
            pygame.display.set_caption("Manuel D'Amelia: Salva Sardina a Predappio (2D Pixel Art)")
            if self.settings.fullscreen:
                flags = pygame.SCALED | pygame.FULLSCREEN
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)

        self.clock = pygame.time.Clock()
        self.db: GameDatabase = load_database()
        self.state: GameState = GameState()
        self.audio = AudioManager(
            enabled=not headless,
            music_volume=self.settings.music_volume,
            sfx_volume=self.settings.sfx_volume,
        )
        self.assets = AssetManager(self.db)
        self.vfx = VFXManager()
        self.input = InputManager()

        self.running = True
        self.debug_mode = self.settings.show_fps
        self.apply_settings()
        self.scenes: dict[str, BaseScene] = {}
        self.current_scene: BaseScene | None = None
        self.current_scene_name: str = ""
        self._fade_alpha: float = 0.0
        self._fade_dir: int = 0
        self._pending_switch: tuple[str, dict[str, Any] | None] | None = None

        self._font_debug = get_font(14)
        self._register_scenes()

    def _register_scenes(self) -> None:
        from game.scenes.bonus_room_scene import BonusRoomScene
        from game.scenes.ending_scene import EndingScene
        from game.scenes.intro_scene import IntroScene
        from game.scenes.level_scene import LevelScene
        from game.scenes.outro_scene import OutroScene
        from game.scenes.title_scene import TitleScene
        from game.scenes.world_clear_scene import WorldClearScene
        from game.scenes.world_map_scene import WorldMapScene

        self.scenes = {
            "title": TitleScene(self),
            "intro": IntroScene(self),
            "outro_video": OutroScene(self),
            "world_clear": WorldClearScene(self),
            "world_map": WorldMapScene(self),
            "level": LevelScene(self),
            "bonus_room": BonusRoomScene(self),
            "ending": EndingScene(self),
        }

    def switch_scene(self, scene_name: str, payload: dict[str, Any] | None = None, instant: bool = False) -> None:
        if scene_name not in self.scenes:
            raise KeyError(f"Scena sconosciuta: {scene_name}")
        if not instant and self._pending_switch is not None:
            return
        if instant or self.current_scene is None:
            self._pending_switch = None
            self._apply_switch(scene_name, payload)
            self._fade_dir = 0
            self._fade_alpha = 0.0
        else:
            self._pending_switch = (scene_name, payload)
            self._fade_dir = 1
            self._fade_alpha = 0.0

    def _apply_switch(self, scene_name: str, payload: dict[str, Any] | None) -> None:
        if self.current_scene:
            self.current_scene.on_exit()
        self.input.clear_triggers()
        self.current_scene_name = scene_name
        self.current_scene = self.scenes[scene_name]
        self.current_scene.on_enter(payload)
        self._fade_dir = -1
        self._fade_alpha = 255.0

    def new_game(self) -> None:
        self.state = GameState()
        # Ogni nuova campagna parte dal video introduttivo (Discord -> rapimento -> faida), poi mappa dei mondi.
        self.switch_scene("intro", {"replay": False})

    def continue_game(self) -> None:
        self.state = load_game()
        self.switch_scene("world_map", {"world_id": self.state.current_world, "level_num": self.state.current_level})

    def apply_settings(self, toggle_display: bool = False) -> None:
        self.audio.set_music_volume(self.settings.music_volume)
        self.audio.set_sfx_volume(self.settings.sfx_volume)
        self.vfx.shake_enabled = self.settings.screen_shake
        self.debug_mode = self.settings.show_fps
        if toggle_display and not self.headless:
            flags = (pygame.SCALED | pygame.FULLSCREEN) if self.settings.fullscreen else (pygame.SCALED | pygame.RESIZABLE)
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)

    def save_settings_now(self) -> None:
        save_settings(self.settings)

    def save_now(self) -> None:
        save_game(self.state)
        self.vfx.spawn_text(SCREEN_WIDTH / 2, 95, "Partita Salvata!", (105, 240, 174), scale=1.15)

    def run(self, initial_scene: str = "title", initial_payload: dict[str, Any] | None = None) -> None:
        self.switch_scene(initial_scene, initial_payload, instant=True)
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    break
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F3:
                        self.debug_mode = not self.debug_mode
                    elif event.key == pygame.K_m:
                        on = self.audio.toggle_music()
                        self.vfx.spawn_text(SCREEN_WIDTH / 2, 80, f"Musica: {'ON' if on else 'OFF'}", (0, 229, 255))
                    elif event.key == pygame.K_q and (event.mod & pygame.KMOD_CTRL):
                        self.save_now()
                        self.running = False
                        break
                self.input.handle_event(event)
                if self.current_scene and self._fade_dir != 1:
                    self.current_scene.handle_event(event)

            if self._fade_dir == 1:
                self._fade_alpha = min(255.0, self._fade_alpha + dt * 780.0)
                if self._fade_alpha >= 255.0 and self._pending_switch:
                    name, payload = self._pending_switch
                    self._pending_switch = None
                    self._apply_switch(name, payload)
            elif self._fade_dir == -1:
                self._fade_alpha = max(0.0, self._fade_alpha - dt * 780.0)
                if self._fade_alpha <= 0.0:
                    self._fade_dir = 0

            if self.current_scene:
                self.current_scene.update(dt)
            self.audio.update(dt)
            self.vfx.update(dt)

            self.render_frame()
            if not self.headless:
                pygame.display.flip()

        pygame.quit()

    def render_frame(self) -> None:
        if self.current_scene:
            self.current_scene.render(self.screen)

        if self._fade_alpha > 1.0:
            fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            fade.fill((8, 10, 20))
            fade.set_alpha(int(self._fade_alpha))
            self.screen.blit(fade, (0, 0))

        if self.settings.speedrun and self.current_scene_name in ("level", "bonus_room", "world_map"):
            self._render_speedrun_timer()

        if self.debug_mode:
            self._render_debug_overlay()

    def _render_speedrun_timer(self) -> None:
        total = max(0.0, float(self.state.play_time_sec))
        hrs = int(total // 3600)
        mins = int((total % 3600) // 60)
        secs = int(total % 60)
        cs = int((total * 100) % 100)
        time_str = f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}" if hrs > 0 else f"{mins:02d}:{secs:02d}.{cs:02d}"

        box = pygame.Surface((196, 46), pygame.SRCALPHA)
        pygame.draw.rect(box, (14, 16, 32, 220), box.get_rect(), border_radius=10)
        pygame.draw.rect(box, (0, 229, 255, 230), box.get_rect(), 2, border_radius=10)
        self.screen.blit(box, (SCREEN_WIDTH - 212, 64))

        from game.core.fonts import get_font

        lbl = get_font(12).render("SPEEDRUN", True, (0, 229, 255))
        tm = get_font(22).render(time_str, True, (255, 235, 110))
        self.screen.blit(lbl, (SCREEN_WIDTH - 200, 68))
        self.screen.blit(tm, (SCREEN_WIDTH - 200, 82))

    def _render_debug_overlay(self) -> None:
        lines = [
            f"FPS: {self.clock.get_fps():.1f} | Scene: {self.current_scene_name} | Gamepads: {len(self.input.joysticks)}",
            f"World: {self.state.current_world}/14 Lv {self.state.current_level}/10 | Unlocked: W{self.state.unlocked_world}",
            f"Levels Done: {len(self.state.completed_levels)}/140 | Star Coins: {self.state.total_star_coins()}/420 | Coins: {self.state.coins}",
        ]
        box = pygame.Surface((650, 68), pygame.SRCALPHA)
        box.fill((0, 0, 0, 185))
        self.screen.blit(box, (12, 76))
        for i, txt in enumerate(lines):
            self.screen.blit(self._font_debug.render(txt, True, (120, 255, 160)), (20, 82 + i * 19))
