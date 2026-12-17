"""Modello dati per un livello 2D a tile (stile Super Mario + Cuphead)."""

from __future__ import annotations

from dataclasses import dataclass, field

TILE_SIZE = 48
LEVEL_ROWS = 15  # 15 * 48 = 720px altezza fissa 2D


@dataclass
class MovingPlatform:
    x: float
    y: float
    w: float
    h: float
    dx: float
    dy: float
    speed: float
    origin_x: float = 0.0
    origin_y: float = 0.0
    t: float = 0.0

    def __post_init__(self) -> None:
        self.origin_x = self.x
        self.origin_y = self.y

    def update(self, dt: float) -> tuple[float, float]:
        prev_x, prev_y = self.x, self.y
        self.t += dt * self.speed
        import math

        s = (math.sin(self.t) + 1.0) * 0.5
        self.x = self.origin_x + self.dx * s
        self.y = self.origin_y + self.dy * s
        return self.x - prev_x, self.y - prev_y

    @property
    def rect(self):
        import pygame

        return pygame.Rect(int(self.x), int(self.y), int(self.w), int(self.h))


@dataclass
class PipeObject:
    x: float
    top_y: float
    height_tiles: int
    has_piranha: bool = False


@dataclass
class CoinObject:
    x: float
    y: float
    collected: bool = False
    is_pink_parry: bool = False
    star_index: int | None = None  # 0, 1, 2 per le 3 Monete Stella collezionabili del livello


@dataclass
class SecretZone:
    x: float
    y: float
    w: float
    h: float
    revealed: bool = False


@dataclass
class WarpPortal:
    """Tubo/Portale stile Super Mario che porta in una schermata separata con un minigioco!"""

    x: float
    top_y: float
    height_tiles: int = 2
    style: str = "warp_pipe"  # "warp_pipe" (verde Super Mario) o "portal" (varco dimensionale)
    minigame_kind: str = "coin_rush"  # "coin_rush", "block_jackpot", "parry_arena"
    reward_star_index: int = 2
    completed: bool = False


@dataclass
class SawHazard:
    x: float
    y: float
    dx: float = 0.0
    dy: float = 0.0
    speed: float = 2.0
    origin_x: float = 0.0
    origin_y: float = 0.0
    t: float = 0.0

    def __post_init__(self) -> None:
        self.origin_x = self.x
        self.origin_y = self.y

    def update(self, dt: float) -> None:
        import math

        self.t += dt * self.speed
        s = (math.sin(self.t) + 1.0) * 0.5
        self.x = self.origin_x + self.dx * s
        self.y = self.origin_y + self.dy * s


@dataclass
class EnemySpawn:
    kind: str
    x: float
    y: float


@dataclass
class StarPowerup:
    x: float
    y: float
    vx: float = 145.0
    vy: float = -340.0
    collected: bool = False
    life: float = 18.0


@dataclass
class LevelData:
    world_id: int
    level_num: int
    cols: int
    rows: int = LEVEL_ROWS
    # grid[r][c]: "" (air), "G" (ground), "B" (brick), "P" (one-way bridge), "J" (trampoline),
    # "F" (fake brick), "D" (decorative pillar), "Q" (qblock), "U" (qused), "E" (! block), "X" (used !), "S" (spike), "A" (pipe solid)
    grid: list[list[str]] = field(default_factory=list)
    spawn_x: float = 120.0
    spawn_y: float = 480.0
    checkpoint_x: float = 1200.0
    checkpoint_y: float = 480.0
    checkpoints: list[tuple[float, float]] = field(default_factory=list)
    goal_x: float = 2400.0
    goal_y: float = 528.0
    has_boss: bool = False
    boss_arena_x: float = 2000.0
    pipes: list[PipeObject] = field(default_factory=list)
    moving_platforms: list[MovingPlatform] = field(default_factory=list)
    coins: list[CoinObject] = field(default_factory=list)
    enemy_spawns: list[EnemySpawn] = field(default_factory=list)
    decorations: list[tuple[str, float, float]] = field(default_factory=list)
    secrets: list[SecretZone] = field(default_factory=list)
    portals: list[WarpPortal] = field(default_factory=list)
    saws: list[SawHazard] = field(default_factory=list)
    water_zones: list[tuple[int, int, str]] = field(default_factory=list)

    @property
    def pixel_width(self) -> int:
        return self.cols * TILE_SIZE

    def is_one_way(self, col: int, row: int) -> bool:
        if 0 <= col < self.cols and 0 <= row < self.rows:
            return self.grid[row][col] == "P"
        return False

    def is_solid(self, col: int, row: int) -> bool:
        if col < 0 or col >= self.cols:
            return True
        if row < 0:
            return False
        if row >= self.rows:
            return False
        return self.grid[row][col] in ("G", "B", "Q", "U", "E", "X", "A")
