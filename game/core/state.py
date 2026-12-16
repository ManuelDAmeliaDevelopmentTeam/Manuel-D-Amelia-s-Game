"""Stato campagna 2D: 14 mondi x 10 livelli (140 livelli), 3 Monete Stella per livello, eroi sbloccati."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class GameState:
    current_world: int = 1
    current_level: int = 1
    unlocked_world: int = 1
    unlocked_heroes: list[str] = field(default_factory=lambda: ["manuel_damelia"])
    selected_hero_override: str | None = None
    completed_levels: set[str] = field(default_factory=set)
    star_coins: dict[str, list[bool]] = field(default_factory=dict)
    seen_cutscenes: set[str] = field(default_factory=set)
    coins: int = 0
    deaths: int = 0
    play_time_sec: float = 0.0
    soundboard_uses: int = 0

    def is_level_unlocked(self, world_id: int, level_num: int) -> bool:
        if world_id > self.unlocked_world or level_num < 1 or level_num > 10:
            return False
        if level_num == 1:
            return True
        prev_key = f"{world_id}-{level_num - 1}"
        return prev_key in self.completed_levels

    def get_level_stars(self, world_id: int, level_num: int) -> list[bool]:
        key = f"{world_id}-{level_num}"
        return list(self.star_coins.get(key, [False, False, False]))

    def collect_star_coin(self, world_id: int, level_num: int, idx: int) -> None:
        if not (0 <= idx < 3):
            return
        key = f"{world_id}-{level_num}"
        arr = list(self.star_coins.get(key, [False, False, False]))
        arr[idx] = True
        self.star_coins[key] = arr

    def total_star_coins(self) -> int:
        return sum(sum(1 for b in arr if b) for arr in self.star_coins.values())

    def mark_level_complete(self, world_id: int, level_num: int, unlock_char: str) -> None:
        self.completed_levels.add(f"{world_id}-{level_num}")
        if level_num == 10:
            if world_id < 14:
                self.unlocked_world = max(self.unlocked_world, world_id + 1)
            if unlock_char and unlock_char not in ("fellowship_key", "predappio_inner_key"):
                if unlock_char not in self.unlocked_heroes:
                    self.unlocked_heroes.append(unlock_char)

    def to_dict(self) -> dict[str, Any]:
        return {
            "current_world": self.current_world,
            "current_level": self.current_level,
            "unlocked_world": self.unlocked_world,
            "unlocked_heroes": list(self.unlocked_heroes),
            "selected_hero_override": self.selected_hero_override,
            "completed_levels": sorted(self.completed_levels),
            "star_coins": {k: list(v) for k, v in self.star_coins.items()},
            "seen_cutscenes": sorted(self.seen_cutscenes),
            "coins": self.coins,
            "deaths": self.deaths,
            "play_time_sec": round(self.play_time_sec, 1),
            "soundboard_uses": self.soundboard_uses,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GameState:
        raw_stars = data.get("star_coins", {})
        stars = {str(k): [bool(x) for x in v[:3]] + [False] * max(0, 3 - len(v)) for k, v in raw_stars.items()}
        return cls(
            current_world=int(data.get("current_world", 1)),
            current_level=int(data.get("current_level", 1)),
            unlocked_world=int(data.get("unlocked_world", 1)),
            unlocked_heroes=list(data.get("unlocked_heroes", ["manuel_damelia"])),
            selected_hero_override=data.get("selected_hero_override"),
            completed_levels=set(data.get("completed_levels", [])),
            star_coins=stars,
            seen_cutscenes=set(data.get("seen_cutscenes", [])),
            coins=int(data.get("coins", 0)),
            deaths=int(data.get("deaths", 0)),
            play_time_sec=float(data.get("play_time_sec", 0.0)),
            soundboard_uses=int(data.get("soundboard_uses", 0)),
        )
