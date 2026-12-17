"""Impostazioni utente persistenti (volume musica, volume SFX, fullscreen, screen shake, FPS)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from game.paths import get_save_dir

SETTINGS_FILENAME = "settings.json"


@dataclass
class GameSettings:
    music_volume: float = 0.5  # 0.0 .. 1.0
    sfx_volume: float = 0.7    # 0.0 .. 1.0
    fullscreen: bool = False
    screen_shake: bool = True
    show_fps: bool = False
    speedrun: bool = False

    def clamp(self) -> None:
        self.music_volume = round(max(0.0, min(1.0, float(self.music_volume))), 2)
        self.sfx_volume = round(max(0.0, min(1.0, float(self.sfx_volume))), 2)


def get_settings_path() -> Path:
    return get_save_dir() / SETTINGS_FILENAME


def load_settings() -> GameSettings:
    path = get_settings_path()
    if not path.exists():
        return GameSettings()
    try:
        with path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        s = GameSettings(
            music_volume=float(raw.get("music_volume", 0.5)),
            sfx_volume=float(raw.get("sfx_volume", 0.7)),
            fullscreen=bool(raw.get("fullscreen", False)),
            screen_shake=bool(raw.get("screen_shake", True)),
            show_fps=bool(raw.get("show_fps", False)),
            speedrun=bool(raw.get("speedrun", False)),
        )
        s.clamp()
        return s
    except Exception:
        return GameSettings()


def save_settings(settings: GameSettings) -> Path:
    settings.clamp()
    path = get_settings_path()
    with path.open("w", encoding="utf-8") as fh:
        json.dump(asdict(settings), fh, indent=2, ensure_ascii=False)
    return path
