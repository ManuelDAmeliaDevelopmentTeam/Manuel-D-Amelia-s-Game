"""Generatore 100% Pixel Art 16x16 (Nearest-Neighbor): eroi, ritratti, nemici originali, tile e sfondi."""

from __future__ import annotations

import math

import pygame

from game.data_loader import CharacterData, GameDatabase, WorldData
from game.paths import get_override_root, get_resource_root


def _c(rgb: list[int]) -> tuple[int, int, int]:
    return (int(rgb[0]), int(rgb[1]), int(rgb[2]))


def _draw_pixel_grid(grid: list[str], cmap: dict[str, tuple[int, int, int] | None], scale: int) -> pygame.Surface:
    """Disegna una matrice esatta 16x16 (o NxN) e la scala con nearest-neighbor puro."""
    h = len(grid)
    w = len(grid[0])
    base = pygame.Surface((w, h), pygame.SRCALPHA)
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            col = cmap.get(ch)
            if col is not None:
                base.set_at((x, y), (*col, 255))
    return pygame.transform.scale(base, (w * scale, h * scale))


# 16x16 Pixel Art Templates for Heroes (2 walk/idle poses)
HERO_16_BASE = [
    "....OOOOOOOO....",
    "...OHHHHHHHHO...",
    "..OHHHHHHHHHHO..",
    "..OHSSSSSSSSHO..",
    "..OSSWKSWKSWSO..",
    "..OSSSSSSSSSSO..",
    "...OSSSSSSSSO...",
    "....OPPPPPPO....",
    "...OPPPPPPPPO...",
    "..OSPPPPPPPPSO..",
    "..OSOPPPPPPOSO..",
    "...O.OPPPPO.O...",
    ".....OLLLLOO....",
    "....OLOLOLOO....",
    "....OBAOOBO.....",
    "....OOOOOOO.....",
]

HERO_16_STEP = [
    "....OOOOOOOO....",
    "...OHHHHHHHHO...",
    "..OHHHHHHHHHHO..",
    "..OHSSSSSSSSHO..",
    "..OSSWKSWKSWSO..",
    "..OSSSSSSSSSSO..",
    "...OSSSSSSSSO...",
    "....OPPPPPPO....",
    "...OPPPPPPPPO...",
    "..OSPPPPPPPPSO..",
    "..OSOPPPPPPOSO..",
    "...O.OPPPPO.O...",
    ".....OLLLLOO....",
    "...OOLO..OLOO...",
    "...OBAO..OBAO...",
    "...OOOO..OOOO...",
]

GARFIELD_16_BASE = [
    "..OO........OO..",
    ".OPPO......OPPO.",
    ".OPPPPOOOOPPPPO.",
    ".OPPPPPPPPPPPPO.",
    ".OPPWKPPPWKPPPO.",
    ".OPPPCCCCCCPPPO.",
    "..OPCCCCCCCCPO..",
    "...OAAAAAAAAO...",
    "..OPPPPPPPPPPO..",
    ".OOPPPPPPPPPPO..",
    ".OP.OPPPPPPPPO..",
    ".O..OPPPPPPPPO..",
    "....OPPP..PPPO..",
    "....OCCO..OCCO..",
    "....OBBO..OBBO..",
    "....OOOO..OOOO..",
]

GARFIELD_16_STEP = [
    "..OO........OO..",
    ".OPPO......OPPO.",
    ".OPPPPOOOOPPPPO.",
    ".OPPPPPPPPPPPPO.",
    ".OPPWKPPPWKPPPO.",
    ".OPPPCCCCCCPPPO.",
    "..OPCCCCCCCCPO..",
    "...OAAAAAAAAO...",
    "..OPPPPPPPPPPO..",
    ".OOPPPPPPPPPPO..",
    ".OP.OPPPPPPPPO..",
    ".O..OPPPPPPPPO..",
    "....OPPP..PPPO..",
    "...OCCO....OCCO.",
    "...OBBO....OBBO.",
    "...OOOO....OOOO.",
]

MASKED_16_BASE = [
    "....OOOOOOOO....",
    "...OPPPPPPPPO...",
    "..OPKKKKKKKKPO..",
    "..OPKAACAAAKPO..",
    "..OPKCAAAAAKPO..",
    "..OPKKKKKKKKPO..",
    "...OPPPPPPPPO...",
    "....OPPPPPPO....",
    "...OPPACAPPPO...",
    "..OPPPACAPPPPO..",
    "..O.OPPPPPPO.O..",
    "....OPPPPPPO....",
    "....OLLLLLLO....",
    "....OLO..OLO....",
    "....OAA..OAA....",
    "....OOOO.OOOO...",
]

PORTRAIT_16_HUMAN = [
    "BBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBB",
    "BB...OOOOOO...BB",
    "BB..OHHHHHHO..BB",
    "BB.OHHHHHHHHO.BB",
    "BB.OHSSSSSSHO.BB",
    "BB.OSSWKKSWSO.BB",
    "BB.OSSSSSSSSO.BB",
    "BB.OSSSAAASSO.BB",
    "BB..OSSSSSSO..BB",
    "BB...OOOOOO...BB",
    "BB..OPPPPPPO..BB",
    "BB.OPPPCCPPPO.BB",
    "BB.OPPPPPPPPO.BB",
    "BBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBB",
]

PORTRAIT_16_GARFIELD = [
    "BBBBBBBBBBBBBBBB",
    "BBOOBBBBBBBBOOBB",
    "BOPPOBBBBBBOPPOB",
    "BOPPPPOOOOPPPPOB",
    "BOPPPPPPPPPPPPOB",
    "BOPPWKPPPPWKPPPO",
    "BOPPPCCCCCCPPPOB",
    "BBOPCCCCCCCCPOBB",
    "BBOOOOOOOOOOOOBB",
    "BBORRRRRRRRRROBB",
    "BBOGGGGGGGGGGOOB",
    "BBOBBBCCCCBBBOBB",
    "BBOPPPPPPPPPPOBB",
    "BBOPPPPPPPPPPOBB",
    "BBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBB",
]

PORTRAIT_16_MASKED = [
    "BBBBBBBBBBBBBBBB",
    "BBB.OOOOOOOO.BBB",
    "BB.OPPPPPPPPO.BB",
    "BB.OPKKKKKKPO.BB",
    "BB.OPKCAACAKP.BB",
    "BB.OPKCKKKCKP.BB",
    "BB.OPKCAAACAP.BB",
    "BB.OPKKKKKKPO.BB",
    "BB..OPPPPPPO..BB",
    "BB..OPPPPPPO..BB",
    "BB.OPPCACCAPPOBB",
    "BB.OPPCACCAPPOBB",
    "BB.OPPPPPPPPPOBB",
    "BB.OPPPPPPPPPOBB",
    "BBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBBB",
]


class AssetManager:
    """Genera tutti gli asset in Pixel Art 16x16 autentica."""

    def __init__(self, db: GameDatabase) -> None:
        self.db = db
        self.portraits: dict[str, pygame.Surface] = {}
        self.hero_sprites: dict[tuple[str, str, bool], pygame.Surface] = {}
        self.enemy_sprites: dict[tuple[str, int, bool], pygame.Surface] = {}
        self.world_bgs: dict[int, pygame.Surface] = {}
        self.world_tiles: dict[int, dict[str, pygame.Surface]] = {}
        self.boss_sprites: dict[str, pygame.Surface] = {}
        self.boss_anims: dict[str, dict[str, list[pygame.Surface]]] = {}
        self.boss_projectile: pygame.Surface | None = None
        self.coin_frames: list[pygame.Surface] = []
        self.red_coin_frames: list[pygame.Surface] = []
        self.world_fruit_frames: dict[int, list[pygame.Surface]] = {}
        self.star_coin_frames: list[pygame.Surface] = []
        self.star_powerup_frames: list[pygame.Surface] = []
        self.fruit_frames: list[pygame.Surface] = []
        self.checkpoint_frames: list[pygame.Surface] = []
        self.goal_sprite: pygame.Surface | None = None
        self.moving_plat_frames: list[pygame.Surface] = []
        self.grey_plat_frames: list[pygame.Surface] = []
        self.trampoline_idle: pygame.Surface | None = None
        self.trampoline_jump_frames: list[pygame.Surface] = []
        self.saw_frames: list[pygame.Surface] = []
        self.fire_frames: list[pygame.Surface] = []
        self.secret_portal_frames: list[pygame.Surface] = []
        self.crate_decor: pygame.Surface | None = None
        self._pa_terrain: pygame.Surface | None = None
        self._enemy_sheets: dict[str, pygame.Surface] = {}
        self._build_all()

    def _build_all(self) -> None:
        override_portraits = get_override_root() / "portraits"
        for cid, char in self.db.characters.items():
            ov = override_portraits / f"{cid}.png"
            if ov.exists():
                surf = pygame.image.load(str(ov)).convert_alpha()
                self.portraits[cid] = pygame.transform.scale(surf, (160, 160))
            else:
                self.portraits[cid] = self._generate_portrait_16(char)

            for pose in ("idle0", "idle1", "idle2", "run0", "run1", "run2", "run3", "jump0", "jump1"):
                r = self._generate_hero_16(char, pose)
                l = pygame.transform.flip(r, True, False)
                self.hero_sprites[(cid, pose, False)] = r
                self.hero_sprites[(cid, pose, True)] = l

        self._load_tiny_enemies()
        for kind in ("ping_slime", "ban_drone", "ban_core", "wall_crawler", "troll_turret"):
            for f in range(4):
                r = self._generate_enemy_16(kind, f, variant=0)
                l = pygame.transform.flip(r, True, False)
                self.enemy_sprites[(kind, f, False)] = r
                self.enemy_sprites[(kind, f, True)] = l
                for var in range(4):
                    rv = self._generate_enemy_16(kind, f, variant=var)
                    lv = pygame.transform.flip(rv, True, False)
                    self.enemy_sprites[(kind, f, False, var)] = rv
                    self.enemy_sprites[(kind, f, True, var)] = lv

        self._load_boss_packs()

        for i in range(4):
            self.star_coin_frames.append(self._generate_star_coin_16(i))
            self.star_powerup_frames.append(self._generate_star_powerup_16(i))
            self.red_coin_frames.append(self._generate_coin_16(i, red=True))

        pa_root = get_resource_root() / "assets" / "pixel_adventure"
        terrain_path = pa_root / "Terrain (16x16).png"
        if terrain_path.exists():
            self._pa_terrain = self._load_img(terrain_path)
            self._load_pa_items(pa_root)
        else:
            for i in range(4):
                self.coin_frames.append(self._generate_coin_16(i))

        for wid, world in self.db.worlds.items():
            self.world_bgs[wid] = self._generate_pixel_bg(world, pa_root)
            self.world_tiles[wid] = self._generate_tiles_16(world, pa_root)
            self.boss_sprites[world.boss_style] = self._generate_boss_32(world)

        if not self.coin_frames:
            for i in range(4):
                self.coin_frames.append(self._generate_coin_16(i))

    def get_portrait(self, char_id: str) -> pygame.Surface:
        return self.portraits[char_id]

    def get_hero_sprite(self, char_id: str, pose: str, facing_left: bool) -> pygame.Surface:
        return self.hero_sprites[(char_id, pose, facing_left)]

    def get_enemy_sprite(self, kind: str, frame: int, facing_left: bool, world_id: int = 1) -> pygame.Surface:
        key_w = (kind, frame % 4, facing_left, (world_id - 1) % 4)
        if key_w in self.enemy_sprites:
            return self.enemy_sprites[key_w]
        return self.enemy_sprites[(kind, frame % 4, facing_left)]

    def get_boss_sprite(
        self,
        style: str,
        world_id: int,
        anim_t: float,
        hurt_flash: float,
        facing_left: bool,
        is_attacking: bool = False,
    ) -> pygame.Surface:
        if style == "dario_final":
            spr = self.boss_sprites[style]
            # Animate hover/bob for Dario Finale
            bob = int(math.sin(anim_t * 6.0) * 4)
            canvas = pygame.Surface(spr.get_size(), pygame.SRCALPHA)
            canvas.blit(spr, (0, max(-4, bob)))
            return pygame.transform.flip(canvas, True, False) if not facing_left else canvas
        pack = "mushroom_monarch" if world_id <= 7 else "flying_demon"
        if pack in self.boss_anims:
            anims = self.boss_anims[pack]
            if hurt_flash > 0 and "hurt" in anims:
                state = "hurt"
            elif is_attacking and "attack" in anims:
                state = "attack"
            else:
                state = "idle"
            frames = anims.get(state) or anims["idle"]
            spr = frames[int(anim_t * 10) % len(frames)]
            if pack == "flying_demon":
                return pygame.transform.flip(spr, True, False) if not facing_left else spr
            return pygame.transform.flip(spr, True, False) if facing_left else spr
        return self.boss_sprites[style]

    def _load_tiny_enemies(self) -> None:
        enemies_dir = get_resource_root() / "assets" / "enemies"
        if not enemies_dir.exists():
            return
        for name in ("Toad_16x16.png", "Beholder_16x16.png", "Spider_16x16.png", "Imp_16x16.png", "Necromancer_16x16.png", "Ghost_16x16.png"):
            p = enemies_dir / name
            if p.exists():
                self._enemy_sheets[name] = self._load_img(p)

    def _load_boss_packs(self) -> None:
        bosses_dir = get_resource_root() / "assets" / "bosses"
        # 1. Mushroom Monarch (48x48 frames -> 144x144)
        mm_dir = bosses_dir / "mushroom_monarch"
        if mm_dir.exists():
            mm_anims: dict[str, list[pygame.Surface]] = {}
            for state, fname in [("idle", "mushroom_monarch_idle.png"), ("attack", "mushroom_monarch_attack.png"), ("hurt", "mushroom_monarch_hurt.png")]:
                p = mm_dir / fname
                if p.exists():
                    sh = self._load_img(p)
                    n = max(1, sh.get_width() // 48)
                    mm_anims[state] = [
                        pygame.transform.scale(sh.subsurface(pygame.Rect(i * 48, 0, 48, 48)).copy(), (144, 144))
                        for i in range(n)
                    ]
            if mm_anims:
                self.boss_anims["mushroom_monarch"] = mm_anims

        # 2. Flying Demon (81x71 frames -> 162x142)
        fd_dir = bosses_dir / "flying_demon"
        if fd_dir.exists():
            fd_anims: dict[str, list[pygame.Surface]] = {}
            for state, fname in [("idle", "FLYING.png"), ("attack", "ATTACK.png"), ("hurt", "HURT.png")]:
                p = fd_dir / fname
                if p.exists():
                    sh = self._load_img(p)
                    n = max(1, sh.get_width() // 81)
                    h = sh.get_height()
                    fd_anims[state] = [
                        pygame.transform.scale(sh.subsurface(pygame.Rect(i * 81, 0, 81, h)).copy(), (162, 142))
                        for i in range(n)
                    ]
            if fd_anims:
                self.boss_anims["flying_demon"] = fd_anims
            proj_p = fd_dir / "projectile.png"
            if proj_p.exists():
                self.boss_projectile = pygame.transform.scale(self._load_img(proj_p), (36, 24))

    def _char_cmap(self, char: CharacterData) -> dict[str, tuple[int, int, int] | None]:
        pal = char.palette
        return {
            ".": None,
            "O": (20, 14, 24),
            "K": (18, 16, 26),
            "W": (255, 255, 255),
            "P": _c(pal["primary"]),
            "C": _c(pal["secondary"]),
            "A": _c(pal["accent"]),
            "S": _c(pal["skin"]),
            "H": _c(pal["hair"]),
            "L": (42, 46, 72),
            "B": _c(pal["secondary"]),
            "R": (229, 57, 53),
            "G": (76, 175, 80),
        }

    def _generate_portrait_16(self, char: CharacterData) -> pygame.Surface:
        mode = char.visual_style.get("avatar_mode", "human")
        cmap = self._char_cmap(char)
        cmap["B"] = (28, 30, 54)
        if mode == "garfield":
            grid = PORTRAIT_16_GARFIELD
            cmap["P"] = (255, 148, 20)
            cmap["C"] = (255, 224, 155)
        elif mode == "masked_hoodie":
            grid = PORTRAIT_16_MASKED
        else:
            grid = [list(r) for r in PORTRAIT_16_HUMAN]
            hw = char.visual_style.get("headwear", "none")
            if hw == "tuff_sunglasses":
                grid[6] = list("BB.OSSKKKKKSSO.B")
            elif hw == "gold_crown":
                grid[2] = list("BB..OC.OC.OCO.BB")
            elif hw in ("yt_headphones", "rgb_headset"):
                grid[4] = list("BBAOHHHHHHHHOABB")
                grid[5] = list("BBAOHSSSSSSHOABB")
            elif hw == "anime_ribbon":
                grid[3] = list("BBAPOHHHHHHOAPBB")
            grid = ["".join(r) for r in grid]

        surf = _draw_pixel_grid(grid, cmap, scale=10)  # 16x16 -> 160x160 crisp pixel art!
        pygame.draw.rect(surf, _c(char.palette["secondary"]), (0, 0, 160, 160), 6)
        pygame.draw.rect(surf, (16, 12, 22), (0, 0, 160, 160), 2)
        return surf

    def _generate_hero_16(self, char: CharacterData, pose: str) -> pygame.Surface:
        mode = char.visual_style.get("avatar_mode", "human")
        cmap = self._char_cmap(char)
        step = pose in ("run0", "run2", "jump0")
        bob_y = 0
        if pose in ("idle1", "run1", "run3"):
            bob_y = 2
        elif pose == "jump0":
            bob_y = -2

        if mode == "garfield":
            grid = [list(r) for r in (GARFIELD_16_STEP if step else GARFIELD_16_BASE)]
            if pose == "idle2":
                grid[4] = list(".OPPPKPPPWKPPPO.")
            cmap["P"] = (255, 148, 20)
            cmap["C"] = (255, 224, 155)
            cmap["B"] = (255, 180, 70)
            grid = ["".join(r) for r in grid]
        elif mode == "masked_hoodie":
            grid = [list(r) for r in MASKED_16_BASE]
            if pose in ("run0", "run2"):
                grid[13] = list("...OOLO..OLOO...")
                grid[14] = list("...OAAO..OAAO...")
            elif pose == "idle2":
                grid[3] = list("..OPKCCCAAACKPO.")
            grid = ["".join(r) for r in grid]
        else:
            src = HERO_16_STEP if step else HERO_16_BASE
            grid = [list(r) for r in src]
            hw = char.visual_style.get("headwear", "none")
            btype = char.visual_style.get("body_type", "standard")
            if hw == "tuff_sunglasses":
                grid[4] = list("..OSSKKKKKSSSO..")
            elif pose == "idle2":
                # Blink animation frame!
                grid[4] = list("..OSSKKSKKSWSO..")
            if hw == "gold_crown":
                grid[0] = list("...OC.OC.OCO....")
            elif hw in ("yt_headphones", "rgb_headset"):
                grid[2] = list(".AOHHHHHHHHHHOA.")
            elif hw == "anime_ribbon":
                grid[1] = list("..AOHHHHHHHHOA..")
            if btype == "super_muscular":
                grid[8] = list("..OSPPPPPPPPSO..")
                grid[9] = list(".OSSPPPPPPPPSSO.")
            if pose == "run2":
                grid[10] = list("..OOPPPPPPPPOO..")
            elif pose == "jump0":
                grid[9] = list(".OSOPPPPPPPPOSO.")
            grid = ["".join(r) for r in grid]

        base = _draw_pixel_grid(grid, cmap, scale=4)  # 16x16 -> 64x64 crisp pixel art!
        if bob_y != 0:
            shifted = pygame.Surface(base.get_size(), pygame.SRCALPHA)
            shifted.blit(base, (0, bob_y))
            base = shifted

        feat = char.visual_style.get("special_feature", "")
        if feat == "floating_fish_princess":
            fish = ["..CC..", "OPPPPO", "OPWKPO", "OPPPPO", "..OO.."]
            fc = {".": None, "O": (20, 14, 24), "P": (255, 105, 180), "C": (255, 215, 0), "W": (255, 255, 255), "K": (20, 14, 24)}
            fsurf = _draw_pixel_grid(fish, fc, scale=3)
            fy = 2 if pose in ("idle0", "run0", "run2") else 6
            base.blit(fsurf, (2, fy))
        elif char.visual_style.get("prop") == "marvel_shield":
            sh = ["..OOO..", ".ORRRO.", "ORWBWRO", ".ORRRO.", "..OOO.."]
            sc = {".": None, "O": (20, 14, 24), "R": (220, 40, 40), "W": (255, 255, 255), "B": (30, 120, 220)}
            base.blit(_draw_pixel_grid(sh, sc, scale=3), (42, 28 + bob_y))
        return base

    def _generate_enemy_16(self, kind: str, frame: int, variant: int = 0) -> pygame.Surface:
        """Usa gli sprite reali 16x16 da Tiny Enemies Vol1 (con fallback procedurale)."""
        sheet_map = {
            "ping_slime": ("Toad_16x16.png", 1, 4),
            "ban_drone": ("Beholder_16x16.png", 1, 4),
            "wall_crawler": ("Spider_16x16.png", 1, 4),
            "troll_turret": ("Imp_16x16.png", 0, 8),
        }
        if kind in sheet_map and sheet_map[kind][0] in self._enemy_sheets:
            sname, dir_row, col_base = sheet_map[kind]
            sheet = self._enemy_sheets[sname]
            max_variants = max(1, (sheet.get_height() - 16) // 64)
            v = variant % max_variants
            y = 16 + (dir_row + v * 4) * 16
            x = (col_base + (frame % 4)) * 16
            if x + 16 <= sheet.get_width() and y + 16 <= sheet.get_height():
                cell = sheet.subsurface(pygame.Rect(x, y, 16, 16)).copy()
                return pygame.transform.scale(cell, (48, 48))

        ink = (20, 14, 24)
        if kind == "ping_slime":
            # Lag/Ping Slime digitale verde/ciano rimbalzante
            grid = [
                "................",
                "................",
                "....OOOOOOOO....",
                "..OOGGGGGGGGOO..",
                ".OGGGGGGGGGGGGO.",
                ".OGGWWGGGGWWGGO.",
                ".OGGWKGGGGWKGGO.",
                ".OGGGGGGGGGGGGO.",
                ".OGGGCCCCCCGGGO.",
                ".OGGGGGGGGGGGGO.",
                ".OGGCCGGGGCCGGO.",
                "..OOGGGGGGGGOO..",
                "....OOOOOOOO....",
                "................",
                "................",
                "................",
            ] if frame == 0 else [
                "................",
                "................",
                "................",
                "................",
                "...OOOOOOOOOO...",
                ".OOGGGGGGGGGGOO.",
                "OGGGGGGGGGGGGGGO",
                "OGGWWGGGGGGWWGGO",
                "OGGWKGGGGGGWKGGO",
                "OGGGGGGGGGGGGGGO",
                "OGGCCCCCCCCCCGGO",
                "OGGGGGGGGGGGGGGO",
                ".OOOOOOOOOOOOOO.",
                "................",
                "................",
                "................",
            ]
            cmap = {".": None, "O": ink, "G": (56, 220, 110), "C": (0, 229, 255), "W": (255, 255, 255), "K": ink}
        elif kind == "ban_drone":
            # Drone Moderatore Shadowban viola con scudo rotante
            grid = [
                "....OOOOOOOO....",
                "..OOPPPPPPPPOO..",
                ".OPPPPPPPPPPPPO.",
                ".OPPPCCCCCCPPPO.",
                "OOPPCWWWWWWCPPOO",
                "OCCPCWWKKWWCPCCO",
                "OOPPCWWWWWWCPPOO",
                ".OPPPCCCCCCPPPO.",
                ".OPPPPPPPPPPPPO.",
                "..OOPPPPPPPPOO..",
                "....OOOOOOOO....",
                "....O......O....",
                "...OO......OO...",
                "................",
                "................",
                "................",
            ]
            cmap = {".": None, "O": ink, "P": (126, 87, 194), "C": (255, 48, 92) if frame == 0 else (0, 229, 255), "W": (255, 255, 255), "K": ink}
        elif kind == "ban_core":
            # Nucleo senza scudo del Ban-Drone (lanciabile!)
            grid = [
                "................",
                "................",
                "....OOOOOOOO....",
                "..OOPPPPPPPPOO..",
                ".OPPPPPPPPPPPPO.",
                ".OPPCWWKKWWCPPO.",
                ".OPPCWWKKWWCPPO.",
                ".OPPPPPPPPPPPPO.",
                "..OOPPPPPPPPOO..",
                "....OOOOOOOO....",
                "................",
                "................",
                "................",
                "................",
                "................",
                "................",
            ]
            cmap = {".": None, "O": ink, "P": (255, 48, 92), "C": (255, 215, 0), "W": (255, 255, 255), "K": ink}
        elif kind == "troll_turret":
            # Torretta Flame-Troll che esce dai condotti server
            grid = [
                "....OO....OO....",
                "...ORRO..ORRO...",
                "..ORRRROORRRRO..",
                ".ORRRRRRRRRRRRO.",
                ".ORRWWKRRKWWROO.",
                ".ORRRRRRRRRRRRO.",
                "..ORROCCCCORRO..",
                "...ORRRRRRRRO...",
                "....ORRRRRRO....",
                "....OCCCCCCCO...",
                "....OCCCCCCCO...",
                "....OCCCCCCCO...",
                "....OCCCCCCCO...",
                "....OCCCCCCCO...",
                "....OCCCCCCCO...",
                "....OOOOOOOOO...",
            ]
            cmap = {".": None, "O": ink, "R": (255, 87, 34), "C": (255, 193, 7) if frame == 0 else (255, 110, 64), "W": (255, 255, 255), "K": ink}
        elif kind == "spam_knight":
            # Cavaliere Spam-Bot che lancia bombe '@'
            grid = [
                "....OOOOOOOO....",
                "...OCCCCCCCCO...",
                "..OCCRRRRRRCCO..",
                "..OCRRWWKKWRCO..",
                "..OCRRRRRRRRCO..",
                "...OCCCCCCCCO...",
                "..OOPPPPPPPPOO..",
                ".OPPPPPPPPPPPPO.",
                ".OP.OPPPPPPO.PO.",
                ".O..OPPPPPPO..O.",
                "....OPPPPPPO....",
                "....OCC..CCO....",
                "....OCC..CCO....",
                "...OCCC..CCCO...",
                "...OOOO..OOOO...",
                "................",
            ]
            cmap = {".": None, "O": ink, "C": (176, 190, 197), "R": (229, 57, 53), "P": (55, 71, 79), "W": (255, 255, 255), "K": ink}
        else:
            # hype_fairy: Wisp Glitch Rosa alato (spara sfere rosa parabili)
            wing = "WW............WW" if frame == 0 else "................"
            grid = [
                "................",
                wing,
                "WW..OOOOOOOO..WW",
                "WW.OPPPPPPPPO.WW",
                "...OPPCCCCPPO...",
                "..OPPCWWWWCPPO..",
                "..OPPCWKKWCPPO..",
                "..OPPCWWWWCPPO..",
                "...OPPCCCCPPO...",
                "....OPPPPPPO....",
                ".....OOOOOO.....",
                "......OCCO......",
                ".......OO.......",
                "................",
                "................",
                "................",
            ]
            cmap = {".": None, "O": ink, "P": (255, 64, 160), "C": (255, 180, 225), "W": (255, 255, 255), "K": ink}

        return _draw_pixel_grid(grid, cmap, scale=3)  # 16x16 -> 48x48 pixel art!

    def _load_img(self, path) -> pygame.Surface:
        surf = pygame.image.load(str(path))
        return surf.convert_alpha() if pygame.display.get_surface() is not None else surf

    def _slice_16(self, col: int, row: int, scale: int = 3) -> pygame.Surface:
        assert self._pa_terrain is not None
        sub = self._pa_terrain.subsurface(pygame.Rect(col * 16, row * 16, 16, 16)).copy()
        return pygame.transform.scale(sub, (16 * scale, 16 * scale))

    def _load_pa_items(self, pa_root) -> None:
        # Animated Fruit collectibles per world (8 Pixel Adventure fruits)
        fruit_names = ["Apple", "Melon", "Strawberry", "Orange", "Kiwi", "Pineapple", "Bananas", "Cherries"]
        loaded_fruits: list[list[pygame.Surface]] = []
        for fn in fruit_names:
            fpath = pa_root / "Items" / "Fruits" / f"{fn}.png"
            if fpath.exists():
                sheet = self._load_img(fpath)
                n = max(1, sheet.get_width() // 32)
                frames = [
                    pygame.transform.scale(sheet.subsurface(pygame.Rect(i * 32, 0, 32, 32)).copy(), (38, 38))
                    for i in range(n)
                ]
                loaded_fruits.append(frames)
                if fn == "Cherries":
                    self.coin_frames = frames
        if not self.coin_frames and loaded_fruits:
            self.coin_frames = loaded_fruits[0]
        if loaded_fruits:
            for wid in range(1, 15):
                self.world_fruit_frames[wid] = loaded_fruits[(wid - 1) % len(loaded_fruits)]

        cp_path = pa_root / "Items" / "Checkpoints" / "Checkpoint" / "Checkpoint (Flag Idle)(64x64).png"
        if cp_path.exists():
            sheet = self._load_img(cp_path)
            n = sheet.get_width() // 64
            self.checkpoint_frames = [
                pygame.transform.scale(sheet.subsurface(pygame.Rect(i * 64, 0, 64, 64)).copy(), (76, 76))
                for i in range(n)
            ]

        portal_path = pa_root / "Items" / "Checkpoints" / "Start" / "Start (Moving) (64x64).png"
        if portal_path.exists():
            sheet = self._load_img(portal_path)
            n = max(1, sheet.get_width() // 64)
            self.secret_portal_frames = [
                pygame.transform.scale(sheet.subsurface(pygame.Rect(i * 64, 0, 64, 64)).copy(), (76, 76))
                for i in range(n)
            ]

        goal_path = pa_root / "Items" / "Checkpoints" / "End" / "End (Idle).png"
        if goal_path.exists():
            self.goal_sprite = pygame.transform.scale(self._load_img(goal_path), (76, 76))

        plat_path = pa_root / "Traps" / "Platforms" / "Brown On (32x8).png"
        if plat_path.exists():
            sheet = self._load_img(plat_path)
            n = max(1, sheet.get_width() // 32)
            self.moving_plat_frames = [
                pygame.transform.scale(sheet.subsurface(pygame.Rect(i * 32, 0, 32, 8)).copy(), (108, 24))
                for i in range(n)
            ]

        gplat_path = pa_root / "Traps" / "Platforms" / "Grey On (32x8).png"
        if gplat_path.exists():
            sheet = self._load_img(gplat_path)
            n = max(1, sheet.get_width() // 32)
            self.grey_plat_frames = [
                pygame.transform.scale(sheet.subsurface(pygame.Rect(i * 32, 0, 32, 8)).copy(), (108, 24))
                for i in range(n)
            ]

        tr_idle = pa_root / "Traps" / "Trampoline" / "Idle.png"
        if tr_idle.exists():
            self.trampoline_idle = pygame.transform.scale(self._load_img(tr_idle), (48, 48))
        tr_jump = pa_root / "Traps" / "Trampoline" / "Jump (28x28).png"
        if tr_jump.exists():
            sheet = self._load_img(tr_jump)
            n = max(1, sheet.get_width() // 28)
            self.trampoline_jump_frames = [
                pygame.transform.scale(sheet.subsurface(pygame.Rect(i * 28, 0, 28, 28)).copy(), (48, 48))
                for i in range(n)
            ]

        saw_path = pa_root / "Traps" / "Saw" / "On (38x38).png"
        if saw_path.exists():
            sheet = self._load_img(saw_path)
            n = max(1, sheet.get_width() // 38)
            self.saw_frames = [
                pygame.transform.scale(sheet.subsurface(pygame.Rect(i * 38, 0, 38, 38)).copy(), (48, 48))
                for i in range(n)
            ]

        fire_path = pa_root / "Traps" / "Fire" / "On (16x32).png"
        if fire_path.exists():
            sheet = self._load_img(fire_path)
            n = max(1, sheet.get_width() // 16)
            self.fire_frames = [
                pygame.transform.scale(sheet.subsurface(pygame.Rect(i * 16, 0, 16, 32)).copy(), (32, 64))
                for i in range(n)
            ]

        box3_path = pa_root / "Items" / "Boxes" / "Box3" / "Idle.png"
        if box3_path.exists():
            self.crate_decor = pygame.transform.scale(self._load_img(box3_path), (44, 40))

    def _generate_star_powerup_16(self, frame: int) -> pygame.Surface:
        """Stellina Invincibilità stile Super Mario (16x16 -> 48x48, 4 frame arcobaleno)."""
        ink = (20, 14, 24)
        palettes = [
            ((255, 224, 48), (255, 255, 200)),
            ((80, 240, 255), (225, 255, 255)),
            ((255, 110, 220), (255, 225, 250)),
            ((120, 255, 130), (235, 255, 235)),
        ]
        fill, hi = palettes[frame % len(palettes)]
        grid = [
            ".......OO.......",
            "......OYYO......",
            "......OWYO......",
            ".....OWYYYO.....",
            ".OOOOOYYYYOOOOO.",
            "OYYYYYYYYYYYYYYO",
            ".OYYYOYYYYOYYYO.",
            "..OYYOYYYYOYYO..",
            "...OYYYYYYYYO...",
            "...OYYYYYYYYO..",
            "..OYYYYYYYYYYO..",
            "..OYYYYOOYYYYO..",
            ".OYYYYO..OYYYYO.",
            ".OYYOO....OOYYO.",
            ".OOO........OOO.",
            "................",
        ]
        # Pad row 9 to 16 chars
        grid[9] = "...OYYYYYYYYO..."
        return _draw_pixel_grid(grid, {".": None, "O": ink, "Y": fill, "W": hi}, scale=3)

    def _generate_star_coin_16(self, frame: int) -> pygame.Surface:
        """Moneta Stella collezionabile 16x16 animata (4 frame rotazione)."""
        if frame in (0, 2):
            grid = [
                "....OOOOOOOO....",
                "..OOYYYYYYYYOO..",
                ".OYYWWWWYYYYYYO.",
                ".OYYWYYYOYYYYYO.",
                "OYYYYYYOOOYYYYYO",
                "OYYYYOOOOOOOYYYO",
                "OYYYYYOOOOOYYYYO",
                "OYYYYYOOOOOYYYYO",
                "OYYYYOOYOYOOYYYO",
                "OYYYYOOYYYOOYYYO",
                ".OYYYYYYYYYYYYO.",
                ".OYYYYYYYYYYYYO.",
                "..OOYYYYYYYYOO..",
                "....OOOOOOOO....",
                "................",
                "................",
            ]
        else:
            grid = [
                ".....OOOOOO.....",
                "....OYYYYYYO....",
                "...OYWYYYYYYO...",
                "...OYYYOYYYYO...",
                "...OYYYOOYYYO...",
                "...OYYOOOOYYO...",
                "...OYYYOOYYYO...",
                "...OYYYOOYYYO...",
                "...OYYOYOYYYO...",
                "...OYYYYYYYYO...",
                "....OYYYYYYO....",
                ".....OOOOOO.....",
                "................",
                "................",
                "................",
                "................",
            ]
        return _draw_pixel_grid(grid, {".": None, "O": (20, 14, 24), "Y": (255, 215, 0), "W": (255, 252, 200)}, scale=3)

    def _generate_tiles_16(self, world: WorldData, pa_root=None) -> dict[str, pygame.Surface]:
        """Usa i tile 16x16 reali di Pixel Adventure 1 scalati 3x -> 48x48 nearest-neighbor."""
        top = _c(world.ground_top)
        body = _c(world.ground_body)
        dark = (max(10, body[0] - 28), max(10, body[1] - 28), max(10, body[2] - 28))
        acc = _c(world.accent)
        ink = (20, 14, 22)

        tiles: dict[str, pygame.Surface] = {}
        if self._pa_terrain is not None:
            theme = world.theme
            if theme in ("rieti_hills", "fabeeo_napoli"):
                tiles["ground_top_l"] = self._slice_16(6, 0)
                tiles["ground_top"] = self._slice_16(7, 0)
                tiles["ground_top_r"] = self._slice_16(8, 0)
                tiles["ground"] = self._slice_16(7, 1)
                tiles["brick"] = self._slice_16(12, 1)
                tiles["bridge"] = self._slice_16(18, 1)
                tiles["pillar"] = self._slice_16(15, 1)
            elif theme in ("sandy_utopia", "leo_rome"):
                tiles["ground_top_l"] = self._slice_16(6, 8)
                tiles["ground_top"] = self._slice_16(7, 8)
                tiles["ground_top_r"] = self._slice_16(8, 8)
                tiles["ground"] = self._slice_16(7, 9)
                tiles["brick"] = self._slice_16(18, 5) if theme == "sandy_utopia" else self._slice_16(12, 9)
                tiles["bridge"] = self._slice_16(18, 0)
                tiles["pillar"] = self._slice_16(15, 9)
            elif theme in ("nova_messina", "ruggio_itis", "karl_sicilia", "jacopo_sardegna"):
                tiles["ground_top_l"] = self._slice_16(6, 4)
                tiles["ground_top"] = self._slice_16(7, 4)
                tiles["ground_top_r"] = self._slice_16(8, 4)
                tiles["ground"] = self._slice_16(7, 5)
                tiles["brick"] = self._slice_16(17, 9) if theme in ("nova_messina", "jacopo_sardegna") else self._slice_16(12, 9)
                tiles["bridge"] = self._slice_16(18, 0) if theme != "ruggio_itis" else self._slice_16(18, 2)
                tiles["pillar"] = self._slice_16(20, 9)
            elif theme in ("nadir_ravenna", "como_lake", "lolluz_veneto"):
                tiles["ground_top_l"] = self._slice_16(0, 8)
                tiles["ground_top"] = self._slice_16(1, 8)
                tiles["ground_top_r"] = self._slice_16(2, 8)
                tiles["ground"] = self._slice_16(1, 8)
                tiles["brick"] = self._slice_16(17, 9) if theme == "nadir_ravenna" else self._slice_16(12, 5)
                tiles["bridge"] = self._slice_16(18, 0) if theme == "nadir_ravenna" else self._slice_16(18, 2)
                tiles["pillar"] = self._slice_16(15, 5)
            elif theme in ("shoy_tuff", "predappio_walls"):
                tiles["ground_top_l"] = self._slice_16(0, 0)
                tiles["ground_top"] = self._slice_16(1, 0)
                tiles["ground_top_r"] = self._slice_16(2, 0)
                tiles["ground"] = self._slice_16(1, 0)
                tiles["brick"] = self._slice_16(12, 5)
                tiles["bridge"] = self._slice_16(18, 2)
                tiles["pillar"] = self._slice_16(15, 5)
            else:
                # Predappio Castle (Wood + Red Brick & Crimson Moss)
                tiles["ground_top_l"] = self._slice_16(0, 4)
                tiles["ground_top"] = self._slice_16(1, 4)
                tiles["ground_top_r"] = self._slice_16(2, 4)
                tiles["ground"] = self._slice_16(18, 5)
                tiles["brick"] = self._slice_16(18, 5)
                tiles["bridge"] = self._slice_16(18, 1)
                tiles["pillar"] = self._slice_16(15, 1)

            box1 = pa_root / "Items" / "Boxes" / "Box1" / "Idle.png" if pa_root else None
            box2 = pa_root / "Items" / "Boxes" / "Box2" / "Idle.png" if pa_root else None
            if box1 and box1.exists():
                tiles["qblock"] = pygame.transform.scale(self._load_img(box1), (48, 48))
            if box2 and box2.exists():
                tiles["qused"] = pygame.transform.scale(self._load_img(box2), (48, 48))
            sp_path = pa_root / "Traps" / "Spikes" / "Idle.png" if pa_root else None
            if sp_path and sp_path.exists():
                tiles["spike"] = pygame.transform.scale(self._load_img(sp_path), (48, 48))
        else:
            g_grid = [
                "TTTTTTTTTTTTTTTT", "TTTTTTTTTTTTTTTT", "TTTTDDDDDDDDTTTT", "OOOOOOOOOOOOOOOO",
                "BBBBBBBBBBBBBBBB", "BBDBBBBBBBBDBBBB", "BBBBBBBBBBBBBBBB", "BBBBBBBDBBBBBBBB",
                "BBBBBBBBBBBBBBBB", "BBBDBBBBBBBBBDBB", "BBBBBBBBBBBBBBBB", "BBBBBBBBDBBBBBBB",
                "BBBBBBBBBBBBBBBB", "BBDBBBBBBBBBBBBB", "BBBBBBBBBBDBBBBB", "BBBBBBBBBBBBBBBB",
            ]
            tiles["ground"] = _draw_pixel_grid(g_grid, {"T": top, "D": dark, "O": ink, "B": body}, scale=3)
            tiles["ground_top"] = tiles["ground"]
            tiles["ground_top_l"] = tiles["ground"]
            tiles["ground_top_r"] = tiles["ground"]
            tiles["brick"] = tiles["ground"]
            tiles["bridge"] = tiles["ground"]
            tiles["pillar"] = tiles["ground"]

        if "qblock" not in tiles:
            q_grid = [
                "OOOOOOOOOOOOOOOO", "OYYYYYYYYYYYYYYO", "OYOYYYYYYYYYYOYO", "OYYYYOOOOOOYYYYO",
                "OYYYOOYYYYOOYYYO", "OYYYOOYYYYOOYYYO", "OYYYYYYYYYOOYYYO", "OYYYYYYYOOOYYYYO",
                "OYYYYYYYOOYYYYYO", "OYYYYYYYOOYYYYYO", "OYYYYYYYYYYYYYYO", "OYYYYYYYOOYYYYYO",
                "OYYYYYYYOOYYYYYO", "OYOYYYYYYYYYYOYO", "OYYYYYYYYYYYYYYO", "OOOOOOOOOOOOOOOO",
            ]
            tiles["qblock"] = _draw_pixel_grid(q_grid, {"O": ink, "Y": (255, 200, 20)}, scale=3)
        if "qused" not in tiles:
            qu_grid = ["OOOOOOOOOOOOOOOO"] + ["OLLLLLLLLLLLLLLO"] * 14 + ["OOOOOOOOOOOOOOOO"]
            tiles["qused"] = _draw_pixel_grid(qu_grid, {"O": (88, 72, 62), "L": (122, 104, 88)}, scale=3)

        # Blocco '!' stile Super Mario (rilascia monete o Stellina al 5%)
        e_grid = [
            "OOOOOOOOOOOOOOOO",
            "OYYYYYYYYYYYYYYO",
            "OYOYYYYOOYYYYOYO",
            "OYYYYYOOOOYYYYYO",
            "OYYYYYOOOOYYYYYO",
            "OYYYYYOOOOYYYYYO",
            "OYYYYYOOOOYYYYYO",
            "OYYYYYYOOYYYYYYO",
            "OYYYYYYOOYYYYYYO",
            "OYYYYYYYYYYYYYYO",
            "OYYYYYYOOYYYYYYO",
            "OYYYYYYOOYYYYYYO",
            "OYYYYYYYYYYYYYYO",
            "OYOYYYYYYYYYYOYO",
            "OYYYYYYYYYYYYYYO",
            "OOOOOOOOOOOOOOOO",
        ]
        tiles["eblock"] = _draw_pixel_grid(e_grid, {"O": ink, "Y": (255, 196, 36)}, scale=3)
        eu_grid = ["OOOOOOOOOOOOOOOO"] + ["OLLLLLLLLLLLLLLO"] * 14 + ["OOOOOOOOOOOOOOOO"]
        tiles["eused"] = _draw_pixel_grid(eu_grid, {"O": (70, 56, 48), "L": (108, 92, 78)}, scale=3)
        if "spike" not in tiles:
            s_grid = [
                "................", "................", ".......OO.......", "..OO...OO...OO..",
                "..OO..OWWO..OO..", ".OWWO.OWWO.OWWO.", ".OWWO.OWWO.OWWO.", "OWWWWOOWWOOWWWWO",
                "OWWWWOOWWOOWWWWO", "OWWWWWWWWWWWWWWO", "OWWWWWWWWWWWWWWO", "OWWWWWWWWWWWWWWO",
                "OOOOOOOOOOOOOOOO", "................", "................", "................",
            ]
            tiles["spike"] = _draw_pixel_grid(s_grid, {".": None, "O": ink, "W": (220, 232, 248)}, scale=3)

        # Server Vent / Tech Tube (16x16 -> 96x48)
        t_top = [
            "OOOOOOOOOOOOOOOO", "OCCCCCCCCCCCCCCO", "OCWWWWCCCCCCCAAO", "OCCCCCCCCCCCCCCO",
            "OCCCCCCCCCCCCCCO", "OOOOOOOOOOOOOOOO", ".OPPPPPPPPPPPPO.", ".OPWWPPPPPPPAO..",
            ".OPPPPPPPPPPPPO.", ".OPPPPPPPPPPPPO.", ".OPPPPPPPPPPPPO.", ".OPPPPPPPPPPPPO.",
            ".OPPPPPPPPPPPPO.", ".OPPPPPPPPPPPPO.", ".OPPPPPPPPPPPPO.", ".OPPPPPPPPPPPPO.",
        ]
        t_body = [".OPPPPPPPPPPPPO.", ".OPWWPPPPPPPAO.."] * 8
        pt_surf = _draw_pixel_grid(t_top, {".": None, "O": ink, "C": acc, "P": (64, 76, 102), "W": (220, 245, 255), "A": (255, 82, 82)}, scale=3)
        pb_surf = _draw_pixel_grid(t_body, {".": None, "O": ink, "P": (64, 76, 102), "W": (220, 245, 255), "A": (255, 82, 82)}, scale=3)
        tiles["pipe_top"] = pygame.transform.scale(pt_surf, (96, 48))
        tiles["pipe_body"] = pygame.transform.scale(pb_surf, (96, 48))

        # Authentic Super Mario Emerald/Gold Warp Pipe for Bonus Room Portals!
        wp_top_surf = _draw_pixel_grid(
            t_top,
            {".": None, "O": ink, "C": (76, 210, 96), "P": (46, 160, 68), "W": (200, 255, 200), "A": (255, 215, 0)},
            scale=3,
        )
        wp_body_surf = _draw_pixel_grid(
            t_body,
            {".": None, "O": ink, "P": (42, 152, 64), "W": (190, 255, 190), "A": (255, 215, 0)},
            scale=3,
        )
        tiles["warp_pipe_top"] = pygame.transform.scale(wp_top_surf, (96, 48))
        tiles["warp_pipe_body"] = pygame.transform.scale(wp_body_surf, (96, 48))
        return tiles

    def _generate_coin_16(self, frame: int, red: bool = False) -> pygame.Surface:
        if frame in (0, 2):
            grid = [
                "....OOOOOOOO....",
                "..OOYYYYYYYYOO..",
                ".OYYWWWWYYYYYYO.",
                ".OYWWYYYYYYYYYO.",
                "OYWYYYYOOYYYYYYO",
                "OYWYYYYOOYYYYYYO",
                "OYYYYYYOOYYYYYYO",
                "OYYYYYYOOYYYYYYO",
                "OYYYYYYOOYYYYYYO",
                "OYYYYYYOOYYYYYYO",
                "OYYYYYYOOYYYYYYO",
                ".OYYYYYOOYYYYYO.",
                ".OYYYYYYYYYYYYO.",
                "..OOYYYYYYYYOO..",
                "....OOOOOOOO....",
                "................",
            ]
        else:
            grid = [
                "......OOOO......",
                ".....OYYYYO.....",
                "....OYWYYYYO....",
                "....OYWYYYYO....",
                "....OYYOOYYO....",
                "....OYYOOYYO....",
                "....OYYOOYYO....",
                "....OYYOOYYO....",
                "....OYYOOYYO....",
                "....OYYOOYYO....",
                "....OYYOOYYO....",
                "....OYYYYYYO....",
                ".....OYYYYO.....",
                "......OOOO......",
                "................",
                "................",
            ]
        pal = (
            {".": None, "O": (20, 14, 24), "Y": (239, 44, 44), "W": (255, 190, 190)}
            if red
            else {".": None, "O": (20, 14, 24), "Y": (255, 215, 0), "W": (255, 250, 190)}
        )
        return _draw_pixel_grid(grid, pal, scale=2)

    def _generate_pixel_bg(self, world: WorldData, pa_root=None) -> pygame.Surface:
        """Sfondo parallax pixel art usando i pattern Background di Pixel Adventure 1 + landmark 16-bit."""
        PW, PH = 320, 180
        low = pygame.Surface((PW, PH))
        bg_map = {
            "rieti_hills": "Blue.png",
            "como_lake": "Purple.png",
            "sandy_utopia": "Pink.png",
            "leo_rome": "Blue.png",
            "nadir_ravenna": "Green.png",
            "nova_messina": "Yellow.png",
            "fabeeo_napoli": "Green.png",
            "lolluz_veneto": "Purple.png",
            "shoy_tuff": "Gray.png",
            "karl_sicilia": "Brown.png",
            "jacopo_sardegna": "Blue.png",
            "ruggio_itis": "Yellow.png",
            "predappio_walls": "Gray.png",
            "predappio_castle": "Brown.png",
        }
        bg_file = pa_root / "Background" / bg_map.get(world.theme, "Blue.png") if pa_root else None
        if bg_file and bg_file.exists():
            tile64 = pygame.transform.scale(self._load_img(bg_file), (32, 32))
            for bx in range(0, PW, 32):
                for by in range(0, PH, 32):
                    low.blit(tile64, (bx, by))
            tint = pygame.Surface((PW, PH), pygame.SRCALPHA)
            tint.fill((*tuple(world.sky_top), 55))
            low.blit(tint, (0, 0))
        else:
            top, bot = tuple(world.sky_top), tuple(world.sky_bottom)
            for y in range(0, PH, 4):
                t = y / PH
                col = (
                    int(top[0] * (1 - t) + bot[0] * t),
                    int(top[1] * (1 - t) + bot[1] * t),
                    int(top[2] * (1 - t) + bot[2] * t),
                )
                pygame.draw.rect(low, col, (0, y, PW, 4))

        top = tuple(world.sky_top)
        theme = world.theme
        acc = tuple(world.accent)
        if "predappio" not in theme and "tuff" not in theme:
            for cx, cy in [(45, 28), (135, 20), (240, 32)]:
                pygame.draw.rect(low, (255, 255, 255), (cx, cy, 32, 10))
                pygame.draw.rect(low, (255, 255, 255), (cx + 6, cy - 5, 20, 6))

        hcol = (max(15, world.ground_body[0] // 2 + 20), max(15, world.ground_body[1] // 2 + 20), max(15, world.ground_body[2] // 2 + 30))
        for hx in range(-10, 340, 64):
            pygame.draw.ellipse(low, hcol, (hx, 110, 84, 80))

        if theme == "sandy_utopia":
            cols = [(229, 57, 53), (255, 152, 0), (255, 235, 59), (76, 175, 80), (33, 150, 243), (156, 39, 176)]
            for i, col in enumerate(cols):
                pygame.draw.rect(low, col, (0, 6 + i * 2, PW, 2))
            sx, sy, sr = 245, 52, 14
            pygame.draw.polygon(low, (255, 235, 59), [(sx, sy - sr), (sx - sr, sy + sr // 2), (sx + sr, sy + sr // 2)], 1)
            pygame.draw.polygon(low, (255, 235, 59), [(sx, sy + sr), (sx - sr, sy - sr // 2), (sx + sr, sy - sr // 2)], 1)
            pygame.draw.rect(low, (183, 28, 28), (60, 80, 3, 55))
            pygame.draw.polygon(low, (229, 57, 53), [(63, 81), (92, 88), (63, 96)])
        elif theme in ("leo_rome", "ruggio_itis"):
            pygame.draw.rect(low, (195, 152, 108), (185, 82, 84, 52))
            for ax in range(192, 260, 16):
                pygame.draw.rect(low, top, (ax, 92, 8, 14))
                pygame.draw.rect(low, top, (ax, 112, 8, 16))
        elif theme in ("predappio_walls", "predappio_castle"):
            pygame.draw.circle(low, (255, 195, 205), (240, 38), 14)
            for tx, th in [(45, 66), (115, 52), (220, 70), (270, 56)]:
                pygame.draw.rect(low, (28, 20, 38), (tx, 130 - th, 28, th + 30))
                pygame.draw.polygon(low, (136, 14, 42), [(tx - 3, 130 - th), (tx + 14, 112 - th), (tx + 31, 130 - th)])
                pygame.draw.rect(low, (255, 48, 72), (tx + 10, 140 - th, 8, 11))
        elif theme == "karl_sicilia":
            pygame.draw.polygon(low, (62, 28, 28), [(180, 140), (235, 72), (260, 72), (310, 140)])
            pygame.draw.rect(low, (255, 110, 40), (235, 72, 25, 8))
        elif theme == "nadir_ravenna":
            for mx in range(30, 300, 45):
                pygame.draw.rect(low, acc, (mx, 90, 12, 12), 1)
        elif theme == "como_lake":
            for px in (55, 145, 245):
                pygame.draw.polygon(low, (48, 36, 98), [(px, 125), (px + 32, 62), (px + 64, 125)])
            pygame.draw.rect(low, (0, 175, 220), (0, 138, PW, 42))
        elif theme == "nova_messina":
            pygame.draw.rect(low, (255, 235, 200), (242, 68, 12, 66))
            pygame.draw.rect(low, (255, 193, 7), (240, 62, 16, 8))
            pygame.draw.line(low, (255, 220, 120), (40, 118), (240, 88), 2)
        elif theme == "fabeeo_napoli":
            for vx in (70, 190, 260):
                pygame.draw.rect(low, (56, 142, 60), (vx, 96, 28, 28))
                pygame.draw.rect(low, (121, 85, 72), (vx + 6, 114, 16, 22))
        elif theme in ("shoy_tuff", "lolluz_veneto"):
            for bx, bh in [(28, 72), (72, 92), (126, 64), (192, 98), (252, 76)]:
                pygame.draw.rect(low, (28, 34, 52), (bx, 144 - bh, 34, bh))
                for wy in range(148 - bh, 136, 10):
                    pygame.draw.rect(low, acc, (bx + 6, wy, 5, 5))
                    pygame.draw.rect(low, acc, (bx + 20, wy, 5, 5))
        elif theme == "jacopo_sardegna":
            pygame.draw.circle(low, (255, 235, 120), (265, 36), 12)
            pygame.draw.rect(low, (0, 188, 212), (0, 132, PW, 48))

        return pygame.transform.scale(low, (1280, 720))

    def _generate_boss_32(self, world: WorldData) -> pygame.Surface:
        """Boss pixel art 16x16/24x24 scalato nearest-neighbor a 128x128!"""
        ink = (20, 14, 24)
        pri = _c(world.ground_top)
        acc = _c(world.accent)
        if world.boss_style == "dario_final":
            grid = [
                "....OOOOOOOO....",
                "...OHHHHHHHHO...",
                "..OHSSSSSSSSHO..",
                "..OSGGGGGGGGSO..",
                "..OSGKKGGKKGSO..",
                "..OSSSSSSSSSSO..",
                "...OSSAAAASSO...",
                ".CCOPPPPPPPPOCC.",
                "CCOOPPPPPPPPOOCC",
                ".O..OPPPPPPO..O.",
                "....OPPPPPPO....",
                "....OPPPPPPO....",
                "....OLLLLLLO....",
                "....OLO..OLO....",
                "...OCCO..OCCO...",
                "...OOOO..OOOO...",
            ]
            cmap = {".": None, "O": ink, "H": (52, 36, 26), "S": (240, 198, 168), "G": (0, 230, 118), "K": ink, "A": (255, 82, 82), "C": (255, 193, 7), "P": (46, 125, 50), "L": (34, 42, 48)}
        elif world.boss_style == "shadow_knight":
            grid = [
                "....OOOOOOOO....",
                "...OPPPPPPPPO...",
                "..OPKKKKKKKKPO..",
                "..OPKRKKKKRKPO..",
                "..OPKKKKKKKKPO..",
                "...OPPPPPPPPO...",
                "..OOPPPPPPPPOO..",
                ".OPPPPPPPPPPPPO.",
                ".OPPPPPPPPPPPPO.",
                ".OPPPPPPPPPPPPO.",
                "..OPPPPPPPPPPO..",
                "...OPPPPPPPPO...",
                "....OPP..PPO....",
                "....OPP..PPO....",
                "...OOPP..PPOO...",
                "...OOOO..OOOO...",
            ]
            cmap = {".": None, "O": ink, "P": (42, 26, 58), "K": (18, 12, 26), "R": (255, 48, 72)}
        else:
            grid = [
                "...OOOOOOOOOO...",
                "..OPPPPPPPPPPO..",
                ".OPPPPPPPPPPPPO.",
                ".OPWWKPPPPKWWPO.",
                ".OPWWKPPPPKWWPO.",
                ".OPPPPPPPPPPPPO.",
                ".OPPCCCCCCCCPPO.",
                ".OPCWKWWWWKWCPO.",
                ".OPCCCCCCCCCCPO.",
                ".OPPPPPPPPPPPPO.",
                "..OPPPPPPPPPPO..",
                "...OPPPPPPPPO...",
                "..OPP..OO..PPO..",
                "..OPP......PPO..",
                ".OOOO......OOOO.",
                "................",
            ]
            cmap = {".": None, "O": ink, "P": pri, "C": acc, "W": (255, 255, 255), "K": ink}

        return _draw_pixel_grid(grid, cmap, scale=8)  # 16x16 -> 128x128 pixel art!
