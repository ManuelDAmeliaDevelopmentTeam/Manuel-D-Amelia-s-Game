"""Generatore procedurale a 140 livelli TUTTI DIVERSI (14 Biomi x 10 Livelli): altimetria continua, 17 moduli parametrici e 4 minigiochi segreti."""

from __future__ import annotations

import random

from game.platformer.level import (
    LEVEL_ROWS,
    TILE_SIZE,
    CoinObject,
    EnemySpawn,
    LevelData,
    MovingPlatform,
    PipeObject,
    SawHazard,
    SecretZone,
    WarpPortal,
)

BIOME_SPECS: dict[int, dict] = {
    1: {"liquid": "water", "base_enemies": ["ping_slime", "ban_drone"], "roof_bias": 0.15, "saw_bias": 0.2},
    2: {"liquid": "water", "base_enemies": ["ping_slime", "wall_crawler"], "roof_bias": 0.10, "saw_bias": 0.25},
    3: {"liquid": "void", "base_enemies": ["ban_drone", "wall_crawler"], "roof_bias": 0.10, "saw_bias": 0.35},
    4: {"liquid": "water", "base_enemies": ["ping_slime", "ban_drone", "wall_crawler"], "roof_bias": 0.20, "saw_bias": 0.25},
    5: {"liquid": "void", "base_enemies": ["ban_drone", "wall_crawler"], "roof_bias": 0.25, "saw_bias": 0.45},
    6: {"liquid": "water", "base_enemies": ["ban_drone", "ping_slime"], "roof_bias": 0.10, "saw_bias": 0.30},
    7: {"liquid": "water", "base_enemies": ["ping_slime", "wall_crawler"], "roof_bias": 0.20, "saw_bias": 0.45},
    8: {"liquid": "void", "base_enemies": ["wall_crawler", "ban_drone"], "roof_bias": 0.55, "saw_bias": 0.55},
    9: {"liquid": "void", "base_enemies": ["ping_slime", "ban_drone", "wall_crawler"], "roof_bias": 0.25, "saw_bias": 0.55},
    10: {"liquid": "lava", "base_enemies": ["ban_drone", "wall_crawler"], "roof_bias": 0.15, "saw_bias": 0.65},
    11: {"liquid": "water", "base_enemies": ["ping_slime", "wall_crawler"], "roof_bias": 0.10, "saw_bias": 0.30},
    12: {"liquid": "void", "base_enemies": ["ping_slime", "ban_drone", "wall_crawler"], "roof_bias": 0.20, "saw_bias": 0.60},
    13: {"liquid": "lava", "base_enemies": ["ban_drone", "wall_crawler"], "roof_bias": 0.70, "saw_bias": 0.75},
    14: {"liquid": "lava", "base_enemies": ["ping_slime", "ban_drone", "wall_crawler"], "roof_bias": 0.80, "saw_bias": 0.85},
}

# Ogni livello (1..10) enfatizza un mix diverso di meccaniche, parametrizzato dal RNG per essere sempre unico
ARCHETYPE_POOLS: dict[int, list[str]] = {
    1: ["terraced_hills", "scenic_bridge", "pipe_garden", "crate_terrace", "sunken_basin", "floating_steps"],
    2: ["trampoline_park", "bounce_stairs", "sky_piers", "double_deck", "terraced_hills", "parry_skyline"],
    3: ["underground_cavern", "spike_trench", "pillar_hall", "turret_bunker", "sunken_basin", "underground_cavern"],
    4: ["chasm_islands", "chasm_ferries", "zig_zag_bridges", "parry_skyline", "floating_steps", "scenic_bridge"],
    5: ["pipe_garden", "pipe_gauntlet", "turret_bunker", "double_deck", "zig_zag_bridges", "sunken_basin"],
    6: ["double_deck", "elevator_shaft", "sky_staircase", "pillar_hall", "bounce_stairs", "floating_steps"],
    7: ["saw_catwalk", "spike_trench", "chasm_ferries", "double_deck", "turret_bunker", "zig_zag_bridges"],
    8: ["parry_skyline", "trampoline_park", "chasm_islands", "bounce_stairs", "sky_staircase", "elevator_shaft"],
    9: ["fortress_keep", "saw_catwalk", "pillar_hall", "pipe_gauntlet", "turret_bunker", "sky_staircase"],
    10: ["trampoline_park", "saw_catwalk", "fortress_keep", "parry_skyline", "chasm_ferries", "bounce_stairs"],
}

ALL_MODULES = [
    "terraced_hills",
    "scenic_bridge",
    "trampoline_park",
    "pipe_garden",
    "pipe_gauntlet",
    "underground_cavern",
    "spike_trench",
    "chasm_islands",
    "chasm_ferries",
    "double_deck",
    "elevator_shaft",
    "saw_catwalk",
    "parry_skyline",
    "pillar_hall",
    "fortress_keep",
    "zig_zag_bridges",
    "bounce_stairs",
]

MINIGAME_KINDS = ("coin_rush", "block_jackpot", "parry_arena", "target_gallery")


def _fill_ground(grid: list[list[str]], c0: int, c1: int, top_row: int) -> None:
    cols = len(grid[0])
    top_row = max(8, min(13, top_row))
    for c in range(max(0, c0), min(cols, c1)):
        for r in range(0, top_row):
            if grid[r][c] == "G":
                grid[r][c] = ""
        for r in range(top_row, LEVEL_ROWS):
            grid[r][c] = "G"


def _carve_pit(grid: list[list[str]], water_zones: list[tuple[int, int, str]], c0: int, c1: int, liquid: str) -> None:
    cols = len(grid[0])
    a, b = max(0, c0), min(cols, c1)
    for c in range(a, b):
        for r in range(8, LEVEL_ROWS):
            if grid[r][c] == "G":
                grid[r][c] = ""
    if b > a and liquid in ("water", "lava"):
        water_zones.append((a, b, liquid))


def _add_bridge(grid: list[list[str]], c0: int, c1: int, row: int) -> None:
    cols = len(grid[0])
    if not (1 <= row <= 13):
        return
    for c in range(max(0, c0), min(cols, c1)):
        if grid[row][c] == "":
            grid[row][c] = "P"


def _add_pillar(grid: list[list[str]], col: int, top_r: int, bot_r: int) -> None:
    cols = len(grid[0])
    if not (0 <= col < cols):
        return
    for r in range(max(0, top_r), min(LEVEL_ROWS, bot_r)):
        if grid[r][col] == "":
            grid[r][col] = "D"


def _spawn_fruit_arc(coins: list[CoinObject], c0: int, count: int, base_row: int, step_x: float = 1.0) -> None:
    for i in range(count):
        arch = (i * (count - 1 - i)) * 0.22
        cx = (c0 + i * step_x) * TILE_SIZE + 24
        cy = (base_row - arch) * TILE_SIZE + 24
        coins.append(CoinObject(cx, cy))


def build_level(world_id: int, level_num: int) -> LevelData:
    """Genera un livello unico (1..14 x 1..10) con architettura sempre diversa e 4 minigiochi segreti."""
    rng = random.Random(world_id * 10007 + level_num * 313 + world_id * level_num * 17)
    is_boss_level = level_num == 10
    spec = BIOME_SPECS.get(world_id, BIOME_SPECS[1])
    liquid = spec["liquid"]
    enemy_pool = spec["base_enemies"]

    if is_boss_level:
        cols = 112 + ((world_id % 3) * 4)
    else:
        cols = max(96, 98 + (level_num - 1) * 4 + rng.randint(-2, 7))

    grid = [["" for _ in range(cols)] for _ in range(LEVEL_ROWS)]
    base_g = 13 if level_num % 2 == 1 else rng.choice([12, 13])
    _fill_ground(grid, 0, cols, base_g)

    coins: list[CoinObject] = []
    pipes: list[PipeObject] = []
    moving: list[MovingPlatform] = []
    enemies: list[EnemySpawn] = []
    decorations: list[tuple[str, float, float]] = []
    secrets: list[SecretZone] = []
    portals: list[WarpPortal] = []
    saws: list[SawHazard] = []
    water_zones: list[tuple[int, int, str]] = []

    gauntlet_end = (cols - 42) if is_boss_level else (cols - 7)
    star_placed: set[int] = set()

    # Mix specifico per livello + extra variati, mescolati con seed unico di (world_id, level_num)
    focus = list(ARCHETYPE_POOLS.get(level_num, ALL_MODULES[:6]))
    extras = rng.sample([m for m in ALL_MODULES if m not in focus], k=min(4, len(ALL_MODULES) - len(focus)))
    pool = focus + extras
    rng.shuffle(pool)

    decorations.append(("crate", 4 * TILE_SIZE + 24, base_g * TILE_SIZE))

    # Tetti / archi rocciosi variabili (non sempre identici!)
    if level_num == 3 or rng.random() < spec["roof_bias"]:
        roof_start = rng.randint(8, 15)
        roof_step = rng.randint(10, 16)
        for rc in range(roof_start, gauntlet_end - 6):
            if (rc // roof_step) % 2 == 0 or level_num == 3:
                grid[0][rc] = "B"
                if rng.random() < 0.35:
                    grid[1][rc] = "B"
                if level_num == 3 and rc % 7 == 0:
                    grid[2][rc] = "B"

    portal_frac = rng.uniform(0.28, 0.72)
    portal_col = max(22, min(gauntlet_end - 12, int(gauntlet_end * portal_frac)))
    portal_built = False

    c = 8
    cur_g = base_g
    prev_chunk = ""
    chunk_cursor = 0
    while c < gauntlet_end - 11:
        if not portal_built and c >= portal_col and c + 10 < gauntlet_end:
            portal_built = True
            mg_kind = MINIGAME_KINDS[(world_id * 3 + level_num + rng.randint(0, 1)) % len(MINIGAME_KINDS)]
            p_style = "warp_pipe" if (world_id + level_num) % 2 == 0 else "portal"
            p_floor = rng.choice([11, 12, 13])
            _fill_ground(grid, c, c + 10, p_floor)
            if abs(p_floor - cur_g) > 1:
                _fill_ground(grid, c - 1, c + 1, min(cur_g, p_floor) + 1)
            cur_g = p_floor
            _add_pillar(grid, c + 1, max(4, p_floor - 4), p_floor)
            _add_pillar(grid, c + 8, max(4, p_floor - 4), p_floor)
            _spawn_fruit_arc(coins, c + 3, 3, max(3, p_floor - 4))

            pc = c + 4
            wp = WarpPortal(
                x=pc * TILE_SIZE,
                top_y=(p_floor - 2) * TILE_SIZE,
                height_tiles=2,
                style=p_style,
                minigame_kind=mg_kind,
                reward_star_index=2,
            )
            if p_style == "warp_pipe":
                for pr in range(p_floor - 2, p_floor):
                    grid[pr][pc] = "A"
                    grid[pr][pc + 1] = "A"
            portals.append(wp)
            secrets.append(SecretZone(x=wp.x - 12, y=wp.top_y - 36, w=120, h=132))
            c += 10
            continue

        # Scegli modulo diverso dal precedente
        cand = pool[chunk_cursor % len(pool)]
        chunk_cursor += 1
        if cand == prev_chunk:
            cand = pool[(chunk_cursor + rng.randint(1, 3)) % len(pool)]
        prev_chunk = cand

        ek1 = rng.choice(enemy_pool)
        ek2 = rng.choice(enemy_pool)

        if cand == "terraced_hills" and c + 15 < gauntlet_end:
            elev = rng.choice([10, 11, 12])
            w_span = rng.randint(9, 13)
            _fill_ground(grid, c, c + w_span + 2, cur_g)
            _fill_ground(grid, c + 2, c + w_span, elev)
            b_row = max(4, elev - 3)
            if rng.random() < 0.25:
                _add_bridge(grid, c + 4, c + 7, b_row)
                grid[b_row][c + 5] = "Q"
            if 0 not in star_placed and rng.random() < 0.7:
                coins.append(CoinObject((c + w_span // 2) * TILE_SIZE + 24, (b_row - 1) * TILE_SIZE, star_index=0))
                star_placed.add(0)
            _spawn_fruit_arc(coins, c + 3, rng.randint(4, 6), elev - 1)
            enemies.append(EnemySpawn(ek1, (c + 5) * TILE_SIZE + 24, elev * TILE_SIZE))
            enemies.append(EnemySpawn(ek2, (c + w_span - 2) * TILE_SIZE, elev * TILE_SIZE))
            decorations.append(("crate", (c + 2) * TILE_SIZE + 24, elev * TILE_SIZE))
            cur_g = elev
            c += w_span + 2

        elif cand == "scenic_bridge" and c + 14 < gauntlet_end:
            pit_w = rng.randint(6, 9)
            _carve_pit(grid, water_zones, c + 2, c + 2 + pit_w, liquid)
            br_r = rng.choice([10, 11, 12])
            _add_bridge(grid, c + 2, c + 2 + pit_w, br_r)
            _add_pillar(grid, c + 3, br_r, 15)
            _add_pillar(grid, c + pit_w, br_r, 15)
            hi_r = br_r - rng.randint(3, 4)
            _add_bridge(grid, c + 4, c + pit_w, hi_r)
            grid[hi_r][c + 2 + pit_w // 2] = "Q"
            if 1 not in star_placed and c > gauntlet_end // 2:
                coins.append(CoinObject((c + 2 + pit_w // 2) * TILE_SIZE + 24, (hi_r - 2) * TILE_SIZE, star_index=1))
                star_placed.add(1)
            else:
                coins.append(CoinObject((c + 2 + pit_w // 2) * TILE_SIZE + 24, (br_r - 2) * TILE_SIZE, is_pink_parry=True))
            _spawn_fruit_arc(coins, c + 3, max(3, pit_w - 2), br_r - 1)
            enemies.append(EnemySpawn("ban_drone", (c + 2 + pit_w // 2) * TILE_SIZE, br_r * TILE_SIZE))
            cur_g = 13
            _fill_ground(grid, c + 2 + pit_w, c + 4 + pit_w, cur_g)
            c += pit_w + 4

        elif cand == "trampoline_park" and c + 14 < gauntlet_end:
            t_col = c + rng.randint(2, 4)
            ledge_g = rng.choice([10, 11])
            _fill_ground(grid, c, c + 6, cur_g)
            _fill_ground(grid, c + 6, c + 13, ledge_g)
            grid[cur_g - 1][t_col] = "J"
            sky_r = rng.choice([5, 6])
            has_sky = rng.random() < 0.35
            if has_sky:
                _add_bridge(grid, c + 5, c + 9, sky_r)
            if rng.random() < 0.45:
                grid[ledge_g - 1][c + 9] = "J"
            if 0 not in star_placed:
                star_r = (sky_r - 2) if has_sky else (ledge_g - 3)
                coins.append(CoinObject((c + 7) * TILE_SIZE + 24, star_r * TILE_SIZE, star_index=0))
                star_placed.add(0)
            _spawn_fruit_arc(coins, c + 4, rng.randint(4, 6), ledge_g - 2)
            enemies.append(EnemySpawn(ek2, (c + 8) * TILE_SIZE + 24, ledge_g * TILE_SIZE))
            cur_g = ledge_g
            c += 13

        elif cand == "bounce_stairs" and c + 14 < gauntlet_end:
            _fill_ground(grid, c, c + 5, 13)
            _carve_pit(grid, water_zones, c + 5, c + 12, liquid)
            grid[12][c + 3] = "J"
            _add_bridge(grid, c + 6, c + 9, 8)
            _add_bridge(grid, c + 9, c + 12, 6)
            grid[6][c + 10] = "Q"
            _spawn_fruit_arc(coins, c + 5, 5, 5)
            enemies.append(EnemySpawn("ban_drone", (c + 8) * TILE_SIZE, 7 * TILE_SIZE))
            cur_g = 12
            _fill_ground(grid, c + 12, c + 14, cur_g)
            c += 14

        elif cand == "pipe_garden" and c + 13 < gauntlet_end:
            g_here = rng.choice([12, 13])
            _fill_ground(grid, c, c + 13, g_here)
            offsets = rng.sample([1, 4, 7, 10], k=3)
            for pc_off in sorted(offsets):
                ht = rng.randint(2, 4)
                pc = c + pc_off
                top_r = g_here - ht
                pipes.append(PipeObject(pc * TILE_SIZE, top_r * TILE_SIZE, ht, has_piranha=True))
                for pr in range(top_r, g_here):
                    grid[pr][pc] = "A"
                    grid[pr][pc + 1] = "A"
                if rng.random() < 0.7:
                    enemies.append(EnemySpawn("troll_turret", (pc + 1) * TILE_SIZE, top_r * TILE_SIZE))
                coins.append(CoinObject((pc + 1) * TILE_SIZE, (top_r - 2) * TILE_SIZE))
            cur_g = g_here
            c += 13

        elif cand == "pipe_gauntlet" and c + 15 < gauntlet_end:
            _fill_ground(grid, c, c + 4, 13)
            _carve_pit(grid, water_zones, c + 4, c + 12, liquid)
            for off, ht in [(1, rng.randint(2, 3)), (5, rng.randint(3, 5)), (9, rng.randint(3, 4)), (12, 2)]:
                pc = c + off
                base_r = 14 if 4 <= off <= 11 else 13
                for pr in range(13 - ht, base_r):
                    grid[pr][pc] = "A"
                    grid[pr][pc + 1] = "A"
                pipes.append(PipeObject(pc * TILE_SIZE, (13 - ht) * TILE_SIZE, ht + (base_r - 13), has_piranha=True))
                enemies.append(EnemySpawn("troll_turret", (pc + 1) * TILE_SIZE, (13 - ht) * TILE_SIZE))
            _add_bridge(grid, c + 5, c + 10, rng.choice([5, 6]))
            if 1 not in star_placed:
                coins.append(CoinObject((c + 7) * TILE_SIZE, 4 * TILE_SIZE, star_index=1))
                star_placed.add(1)
            cur_g = 13
            _fill_ground(grid, c + 12, c + 15, cur_g)
            c += 15

        elif cand == "underground_cavern" and c + 15 < gauntlet_end:
            for cc in range(c, c + 15):
                grid[0][cc] = "B"
                grid[1][cc] = "B"
                if (cc + rng.randint(0, 2)) % 3 == 0:
                    grid[2][cc] = "B"
            floor_c = rng.choice([12, 13])
            _fill_ground(grid, c + 2, c + 13, floor_c)
            _add_pillar(grid, c + 2, 2, floor_c)
            _add_pillar(grid, c + 12, 2, floor_c)
            if rng.random() < 0.35:
                _add_bridge(grid, c + 5, c + 9, floor_c - 4)
                grid[floor_c - 4][c + 6] = "Q"
            grid[floor_c - 1][c + rng.randint(7, 9)] = "S"
            enemies.append(EnemySpawn(ek1, (c + 5) * TILE_SIZE, floor_c * TILE_SIZE))
            _spawn_fruit_arc(coins, c + 5, 4, floor_c - 3)
            if 0 not in star_placed:
                coins.append(CoinObject((c + 9) * TILE_SIZE, (floor_c - 4) * TILE_SIZE, star_index=0))
                star_placed.add(0)
            cur_g = floor_c
            c += 15

        elif cand == "spike_trench" and c + 14 < gauntlet_end:
            g_t = rng.choice([12, 13])
            _fill_ground(grid, c, c + 14, g_t)
            for sc in range(c + 4, c + 10, rng.choice([1, 2])):
                grid[g_t - 1][sc] = "S"
            br_t = g_t - 4
            _add_bridge(grid, c + 3, c + 11, br_t)
            grid[br_t][c + 6] = "Q"
            decorations.append(("fire", (c + 3) * TILE_SIZE + 16, g_t * TILE_SIZE))
            decorations.append(("fire", (c + 10) * TILE_SIZE + 16, g_t * TILE_SIZE))
            if rng.random() < spec["saw_bias"]:
                saws.append(SawHazard(x=(c + 5) * TILE_SIZE, y=(br_t + 1) * TILE_SIZE, dx=130.0, dy=0.0, speed=2.0 + rng.uniform(0.0, 0.8)))
            enemies.append(EnemySpawn(ek2, (c + 7) * TILE_SIZE, br_t * TILE_SIZE))
            cur_g = g_t
            c += 14

        elif cand == "chasm_islands" and c + 16 < gauntlet_end:
            _carve_pit(grid, water_zones, c + 2, c + 14, liquid)
            isl_rows = [rng.randint(9, 11), rng.randint(6, 8), rng.randint(9, 11)]
            for idx_i, (isl_c, isl_r) in enumerate([(c + 3, isl_rows[0]), (c + 7, isl_rows[1]), (c + 11, isl_rows[2])]):
                for k in range(3):
                    grid[isl_r][isl_c + k] = "Q" if (k == 1 and idx_i == 1) else "B"
                coins.append(CoinObject((isl_c + 1) * TILE_SIZE + 24, (isl_r - 2) * TILE_SIZE))
            coins.append(CoinObject((c + 6) * TILE_SIZE, (isl_rows[1] - 1) * TILE_SIZE, is_pink_parry=True))
            if 1 not in star_placed:
                coins.append(CoinObject((c + 8) * TILE_SIZE + 24, (isl_rows[1] - 3) * TILE_SIZE, star_index=1))
                star_placed.add(1)
            enemies.append(EnemySpawn("wall_crawler", (c + 12) * TILE_SIZE + 24, isl_rows[2] * TILE_SIZE))
            cur_g = 13
            _fill_ground(grid, c + 14, c + 16, cur_g)
            c += 16

        elif cand == "chasm_ferries" and c + 15 < gauntlet_end:
            _carve_pit(grid, water_zones, c + 2, c + 13, liquid)
            y1 = rng.choice([10, 11]) * TILE_SIZE + 6
            y2 = rng.choice([8, 9]) * TILE_SIZE + 10
            moving.append(MovingPlatform(x=(c + 2) * TILE_SIZE, y=y1, w=108, h=24, dx=rng.uniform(110, 150), dy=0.0, speed=rng.uniform(1.3, 1.8)))
            moving.append(MovingPlatform(x=(c + 7) * TILE_SIZE, y=y2, w=108, h=24, dx=rng.uniform(95, 135), dy=rng.uniform(-42, 42), speed=rng.uniform(1.4, 1.9)))
            coins.append(CoinObject((c + 6) * TILE_SIZE, 8 * TILE_SIZE, is_pink_parry=True))
            _spawn_fruit_arc(coins, c + 4, 4, 8)
            if 0 not in star_placed:
                coins.append(CoinObject((c + 9) * TILE_SIZE, 6 * TILE_SIZE, star_index=0))
                star_placed.add(0)
            cur_g = 13
            _fill_ground(grid, c + 13, c + 15, cur_g)
            c += 15

        elif cand == "double_deck" and c + 15 < gauntlet_end:
            low_r = rng.choice([12, 13])
            hi_r = rng.choice([6, 7])
            _fill_ground(grid, c + 1, c + 14, low_r)
            grid[low_r - 1][c + 2] = "J"
            has_deck = rng.random() < 0.45
            if has_deck:
                _add_bridge(grid, c + 6, c + 10, hi_r)
                _add_pillar(grid, c + 6, hi_r, low_r)
                _add_pillar(grid, c + 10, hi_r, low_r)
                grid[hi_r][c + 8] = "Q"
                enemies.append(EnemySpawn(ek2, (c + 8) * TILE_SIZE, hi_r * TILE_SIZE))
            _spawn_fruit_arc(coins, c + 5, 5, (hi_r - 1) if has_deck else (low_r - 2))
            coins.append(CoinObject((c + 8) * TILE_SIZE + 24, (low_r - 2) * TILE_SIZE))
            enemies.append(EnemySpawn(ek1, (c + 7) * TILE_SIZE, low_r * TILE_SIZE))
            if 1 not in star_placed:
                coins.append(CoinObject((c + 9) * TILE_SIZE, (hi_r - 2) * TILE_SIZE if has_deck else (low_r - 3) * TILE_SIZE, star_index=1))
                star_placed.add(1)
            cur_g = low_r
            c += 15

        elif cand == "elevator_shaft" and c + 13 < gauntlet_end:
            _carve_pit(grid, water_zones, c + 2, c + 9, liquid)
            moving.append(MovingPlatform(x=(c + 3) * TILE_SIZE + 12, y=10.5 * TILE_SIZE, w=108, h=24, dx=0.0, dy=-rng.uniform(140, 190), speed=rng.uniform(1.4, 1.9)))
            top_deck = rng.choice([5, 6, 7])
            _add_bridge(grid, c + 7, c + 11, top_deck)
            exit_g = rng.choice([10, 11])
            _fill_ground(grid, c + 9, c + 13, exit_g)
            grid[top_deck][c + 9] = "Q"
            coins.append(CoinObject((c + 4) * TILE_SIZE + 16, 7 * TILE_SIZE))
            coins.append(CoinObject((c + 4) * TILE_SIZE + 16, 5 * TILE_SIZE))
            cur_g = exit_g
            c += 13

        elif cand == "saw_catwalk" and c + 15 < gauntlet_end:
            _carve_pit(grid, water_zones, c + 3, c + 12, liquid)
            low_cat = rng.choice([10, 11])
            hi_cat = low_cat - 4
            _add_bridge(grid, c + 3, c + 12, low_cat)
            _add_bridge(grid, c + 5, c + 10, hi_cat)
            saws.append(SawHazard(x=(c + 4) * TILE_SIZE, y=low_cat * TILE_SIZE, dx=rng.uniform(130, 180), dy=0.0, speed=rng.uniform(1.8, 2.5)))
            saws.append(SawHazard(x=(c + 7) * TILE_SIZE, y=hi_cat * TILE_SIZE, dx=0.0, dy=rng.uniform(90, 130), speed=rng.uniform(2.0, 2.6)))
            if 1 not in star_placed:
                coins.append(CoinObject((c + 8) * TILE_SIZE, (hi_cat - 2) * TILE_SIZE, star_index=1))
                star_placed.add(1)
            _spawn_fruit_arc(coins, c + 5, 4, low_cat - 2)
            cur_g = 12
            _fill_ground(grid, c + 12, c + 15, cur_g)
            c += 15

        elif cand == "parry_skyline" and c + 15 < gauntlet_end:
            _carve_pit(grid, water_zones, c + 2, c + 13, liquid)
            grid[12][c + 1] = "J"
            rows_p = [rng.randint(8, 10), rng.randint(6, 8), rng.randint(8, 10)]
            for idx_p, off in enumerate((4, 7, 10)):
                coins.append(CoinObject((c + off) * TILE_SIZE + 24, rows_p[idx_p] * TILE_SIZE, is_pink_parry=True))
            _add_bridge(grid, c + 6, c + 9, 10)
            if 0 not in star_placed:
                coins.append(CoinObject((c + 7) * TILE_SIZE + 24, 5 * TILE_SIZE, star_index=0))
                star_placed.add(0)
            enemies.append(EnemySpawn("ban_drone", (c + 7) * TILE_SIZE + 24, 10 * TILE_SIZE))
            cur_g = 13
            _fill_ground(grid, c + 13, c + 15, cur_g)
            c += 15

        elif cand == "pillar_hall" and c + 14 < gauntlet_end:
            fl_r = rng.choice([11, 12])
            _fill_ground(grid, c + 2, c + 12, fl_r)
            for pc in (c + 3, c + 7, c + 11):
                _add_pillar(grid, pc, 4, fl_r)
            if rng.random() < 0.30:
                _add_bridge(grid, c + 6, c + 9, rng.choice([7, 8]))
            decorations.append(("fire", (c + 5) * TILE_SIZE + 16, fl_r * TILE_SIZE))
            decorations.append(("fire", (c + 9) * TILE_SIZE + 16, fl_r * TILE_SIZE))
            enemies.append(EnemySpawn("ping_slime", (c + 6) * TILE_SIZE, fl_r * TILE_SIZE))
            coins.append(CoinObject((c + 7) * TILE_SIZE + 24, (fl_r - 2) * TILE_SIZE))
            cur_g = fl_r
            c += 14

        elif cand == "fortress_keep" and c + 15 < gauntlet_end:
            base_step = rng.choice([12, 13])
            for step in range(3):
                _fill_ground(grid, c + 2 + step * 2, c + 4 + step * 2, base_step - step)
            br_k = base_step - 5
            for bc in range(c + 7, c + 12):
                grid[br_k][bc] = "B"
            grid[br_k][c + 9] = "Q"
            decorations.append(("fire", (c + 2) * TILE_SIZE + 16, base_step * TILE_SIZE))
            if rng.random() < spec["saw_bias"]:
                saws.append(SawHazard(x=(c + 9) * TILE_SIZE, y=(br_k + 2) * TILE_SIZE, dx=110.0, dy=0.0, speed=2.3))
            enemies.append(EnemySpawn("wall_crawler", (c + 8) * TILE_SIZE + 24, br_k * TILE_SIZE))
            enemies.append(EnemySpawn(ek2, (c + 11) * TILE_SIZE, base_step * TILE_SIZE))
            cur_g = base_step
            c += 15

        else:  # pianura con poche piattaforme aeree e combattimento a terra
            span = min(13, gauntlet_end - c - 1)
            if rng.random() < 0.28:
                r1 = rng.choice([8, 9])
                for bc in range(c + 4, min(c + 7, gauntlet_end - 1)):
                    grid[r1][bc] = "B"
                grid[r1][c + 5] = "Q"
            decorations.append(("crate", (c + 2) * TILE_SIZE + 24, cur_g * TILE_SIZE))
            _spawn_fruit_arc(coins, c + 2, max(3, span - 5), cur_g - 2)
            enemies.append(EnemySpawn(ek1, (c + span // 2) * TILE_SIZE, cur_g * TILE_SIZE))
            c += span + 1

    # Guarantee 1 Warp Portal even on short edge cases
    if not portal_built:
        pc = max(14, gauntlet_end - 10)
        _fill_ground(grid, pc - 2, pc + 4, 13)
        mg_kind = MINIGAME_KINDS[(world_id * 3 + level_num) % len(MINIGAME_KINDS)]
        for pr in (11, 12):
            grid[pr][pc] = "A"
            grid[pr][pc + 1] = "A"
        wp = WarpPortal(x=pc * TILE_SIZE, top_y=11 * TILE_SIZE, height_tiles=2, style="warp_pipe", minigame_kind=mg_kind, reward_star_index=2)
        portals.append(wp)
        secrets.append(SecretZone(x=wp.x - 12, y=wp.top_y - 36, w=120, h=132))

    # Rinforzo densità nemici: pattuglie extra su terreno/ponti e sentinelle aeree sui crepacci
    occupied_cols = {int(e.x // TILE_SIZE) for e in enemies}
    portal_cols = {int(p.x // TILE_SIZE) for p in portals}
    extra_step = 5 if (world_id >= 2 or level_num >= 2) else 6
    for ec in range(12, gauntlet_end - 5, extra_step):
        if any(abs(ec - oc) <= 2 for oc in occupied_cols) or any(abs(ec - pc) <= 3 for pc in portal_cols):
            continue
        placed_col = False
        for rr in range(5, 14):
            if grid[rr][ec] in ("G", "B", "P") and grid[rr - 1][ec] == "" and grid[rr - 2][ec] == "":
                if grid[rr][ec] == "B":
                    ek_extra = rng.choice(["wall_crawler", "ping_slime", "ban_drone"])
                else:
                    ek_extra = rng.choice(["ping_slime", "ban_drone"])
                enemies.append(EnemySpawn(ek_extra, ec * TILE_SIZE + 24, rr * TILE_SIZE))
                occupied_cols.add(ec)
                placed_col = True
                break
        if not placed_col and grid[13][ec] == "" and rng.random() < 0.35:
            # Crea un blocco volante con un wall_crawler sopra che gira a 360 gradi!
            plat_r = rng.choice([8, 9])
            if ec + 2 < gauntlet_end - 2 and grid[plat_r][ec] == "" and grid[plat_r][ec + 1] == "":
                grid[plat_r][ec] = "B"
                grid[plat_r][ec + 1] = "B"
                enemies.append(EnemySpawn("wall_crawler", ec * TILE_SIZE + 24, plat_r * TILE_SIZE))
                occupied_cols.add(ec)

    # Posiziona blocchi '!' ("E") SOLO nelle pianure solide a portata facile di testata (ground_r - 3)
    plain_candidates: list[tuple[int, int]] = []
    for pc_e in range(8, gauntlet_end - 4):
        if any(abs(pc_e - pcol) <= 2 for pcol in portal_cols):
            continue
        for gr in (11, 12, 13):
            if (
                grid[gr][pc_e - 1] == "G"
                and grid[gr][pc_e] == "G"
                and grid[gr][pc_e + 1] == "G"
                and all(grid[rr][pc_e] == "" for rr in range(max(0, gr - 4), gr))
            ):
                plain_candidates.append((pc_e, gr))
                break
    placed_eblocks: list[int] = []
    rng.shuffle(plain_candidates)
    for pc_e, gr in plain_candidates:
        if any(abs(pc_e - prev_c) < 10 for prev_c in placed_eblocks):
            continue
        grid[gr - 3][pc_e] = "E"
        placed_eblocks.append(pc_e)
        if len(placed_eblocks) >= 3:
            break
    if not placed_eblocks:
        # Fallback garantito nella pianura iniziale (colonna 7..9)
        grid[10][8] = "E"

    # Guarantee Star Coins 0 & 1 exist in main level (Star Coin 2 = Bonus Minigame Room!)
    for sidx, fx in ((0, rng.randint(18, 28) * TILE_SIZE), (1, max(30, gauntlet_end - rng.randint(10, 18)) * TILE_SIZE)):
        if sidx not in star_placed:
            coins.append(CoinObject(fx, 8 * TILE_SIZE, star_index=sidx))
            star_placed.add(sidx)

    # Checkpoints su terreno solido riga 13
    cp_cols = (
        [gauntlet_end - 2]
        if is_boss_level
        else ([gauntlet_end // 2] if level_num == 1 else [gauntlet_end // 3, (gauntlet_end * 2) // 3])
    )
    checkpoints: list[tuple[float, float]] = []
    for cpc in cp_cols:
        _fill_ground(grid, cpc - 2, cpc + 3, 13)
        for clear_r in range(9, 13):
            if grid[clear_r][cpc] in ("S", "A", "B"):
                grid[clear_r][cpc] = ""
        checkpoints.append((cpc * TILE_SIZE + 24, 13.0 * TILE_SIZE))

    # Piattaforme sicure Spawn & Goal
    _fill_ground(grid, 0, 8, base_g)
    _fill_ground(grid, 0, 5, 13)
    _fill_ground(grid, cols - 7, cols, 13)
    for r in range(8, 13):
        grid[r][2] = ""
        grid[r][cols - 4] = ""

    # Boss Arena personalizzata per ogni mondo (balconate diverse per mondo!)
    boss_arena_x = float(gauntlet_end + 2) * TILE_SIZE
    if is_boss_level:
        boss_start = gauntlet_end + 2
        _fill_ground(grid, boss_start, cols, 13)
        for ac in range(boss_start, cols):
            for r in range(5, 13):
                if grid[r][ac] != "P":
                    grid[r][ac] = ""
        b_left = boss_start + 5 + (world_id % 3)
        b_right = cols - 14 - (world_id % 3)
        _add_bridge(grid, b_left, b_left + 5, 9 - (world_id % 2))
        _add_bridge(grid, b_right, b_right + 5, 9 - ((world_id + 1) % 2))
        _add_bridge(grid, (boss_start + cols) // 2 - 2, (boss_start + cols) // 2 + 3, 6)
        grid[12][boss_start + 2] = "J"
        grid[12][cols - 9] = "J"
        coins.append(CoinObject(((boss_start + cols) // 2) * TILE_SIZE, 5 * TILE_SIZE, is_pink_parry=True))
        if world_id >= 10:
            decorations.append(("fire", (boss_start + 1) * TILE_SIZE, 13 * TILE_SIZE))
            decorations.append(("fire", (cols - 8) * TILE_SIZE, 13 * TILE_SIZE))

    return LevelData(
        world_id=world_id,
        level_num=level_num,
        cols=cols,
        grid=grid,
        spawn_x=96.0,
        spawn_y=13.0 * TILE_SIZE,
        checkpoint_x=checkpoints[0][0],
        checkpoint_y=checkpoints[0][1],
        checkpoints=checkpoints,
        goal_x=(cols - 4) * TILE_SIZE,
        goal_y=13.0 * TILE_SIZE,
        has_boss=is_boss_level,
        boss_arena_x=boss_arena_x,
        pipes=pipes,
        moving_platforms=moving,
        coins=coins,
        enemy_spawns=enemies,
        decorations=decorations,
        secrets=secrets,
        portals=portals,
        saws=saws,
        water_zones=water_zones,
    )
