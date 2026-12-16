"""Caricamento e validazione tipizzata dei file JSON in data/."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from game.paths import get_resource_root


@dataclass(slots=True)
class CharacterData:
    id: str
    name: str
    title: str
    city: str
    faction: str
    voice_pitch: float
    weapon_name: str
    bio: str
    palette: dict[str, list[int]]
    visual_style: dict[str, str]


@dataclass(slots=True)
class WorldData:
    id: int
    name: str
    theme: str
    playable_char: str
    unlock_char: str
    boss_name: str
    boss_style: str
    sky_top: list[int]
    sky_bottom: list[int]
    ground_top: list[int]
    ground_body: list[int]
    accent: list[int]
    map_pos: list[int]
    description: str


@dataclass(slots=True)
class GameDatabase:
    characters: dict[str, CharacterData]
    character_order: list[str]
    worlds: dict[int, WorldData]
    world_order: list[int]
    cutscenes: dict[str, list[dict[str, Any]]]


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_database(data_dir: Path | None = None) -> GameDatabase:
    root = data_dir or (get_resource_root() / "data")

    raw_chars = _read_json(root / "characters.json")["characters"]
    characters: dict[str, CharacterData] = {}
    char_order: list[str] = []
    for item in raw_chars:
        char = CharacterData(**item)
        characters[char.id] = char
        char_order.append(char.id)

    raw_worlds = _read_json(root / "worlds.json")["worlds"]
    worlds: dict[int, WorldData] = {}
    world_order: list[int] = []
    for item in raw_worlds:
        w = WorldData(**item)
        worlds[w.id] = w
        world_order.append(w.id)

    cutscenes = _read_json(root / "dialogues.json")["cutscenes"]

    return GameDatabase(
        characters=characters,
        character_order=char_order,
        worlds=worlds,
        world_order=world_order,
        cutscenes=cutscenes,
    )
