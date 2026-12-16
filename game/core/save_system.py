"""Gestione salvataggio e caricamento locale in JSON."""

from __future__ import annotations

import json
from pathlib import Path

from game.core.state import GameState
from game.paths import get_save_dir

SAVE_FILENAME = "savegame_2d.json"


def get_save_path() -> Path:
    return get_save_dir() / SAVE_FILENAME


def has_save() -> bool:
    return get_save_path().exists()


def save_game(state: GameState) -> Path:
    path = get_save_path()
    with path.open("w", encoding="utf-8") as fh:
        json.dump(state.to_dict(), fh, indent=2, ensure_ascii=False)
    return path


def load_game() -> GameState:
    path = get_save_path()
    if not path.exists():
        return GameState()
    with path.open("r", encoding="utf-8") as fh:
        return GameState.from_dict(json.load(fh))
