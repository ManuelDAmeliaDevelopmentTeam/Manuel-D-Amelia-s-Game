"""Loader centralizzato dei font pixel art: Digipixel.ttf per i titoli, PIXELADE.TTF per tutto il resto."""

from __future__ import annotations

import pygame

from game.paths import get_resource_root

# Glifi verificati in Digipixel.ttf (lettere latine e punteggiatura base).
CLEAN_DIGIPIXEL_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz !?.,:-/+()[]'\"")

# Glifi verificati in PIXELADE.TTF (tutte le lettere, cifre 0-9, accenti italiani, simboli principali).
CLEAN_PIXELADE_CHARS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789èéàùòì!?.,:-/+()[]•&|'\"_"
)

# Sostituzioni sicure per rari simboli non presenti in PIXELADE.TTF / Digipixel.ttf
SYMBOL_REPLACEMENTS = {
    "—": "-",
    "€": "EUR",
    "★": "*",
    "↓": "v",
    "→": ">",
}


def _normalize_symbols(text: str, allowed: frozenset[str]) -> str:
    out: list[str] = []
    for ch in text:
        if ch in allowed or ch not in SYMBOL_REPLACEMENTS:
            out.append(ch)
        else:
            out.append(SYMBOL_REPLACEMENTS[ch])
    return "".join(out)


class CompositePixelFont:
    """Wrapper compatibile con pygame.font.Font con fallback per glifi assenti."""

    def __init__(self, primary: pygame.font.Font, fallback: pygame.font.Font, clean_chars: frozenset[str]) -> None:
        self.primary = primary
        self.fallback = fallback
        self.clean_chars = clean_chars

    def _split_runs(self, text: str) -> list[tuple[bool, str]]:
        norm = _normalize_symbols(text, self.clean_chars)
        if not norm:
            return []
        runs: list[tuple[bool, str]] = []
        cur_primary = norm[0] in self.clean_chars
        buf = [norm[0]]
        for ch in norm[1:]:
            is_p = ch in self.clean_chars
            if is_p == cur_primary:
                buf.append(ch)
            else:
                runs.append((cur_primary, "".join(buf)))
                cur_primary = is_p
                buf = [ch]
        runs.append((cur_primary, "".join(buf)))
        return runs

    def get_height(self) -> int:
        return max(self.primary.get_height(), self.fallback.get_height())

    def size(self, text: str) -> tuple[int, int]:
        w = 0
        for is_p, seg in self._split_runs(text):
            f = self.primary if is_p else self.fallback
            w += f.size(seg)[0]
        return (w, self.get_height())

    def render(self, text: str, antialias: bool, color, background=None) -> pygame.Surface:
        if not text:
            return pygame.Surface((1, self.get_height()), pygame.SRCALPHA)
        runs = self._split_runs(text)
        if len(runs) == 1 and runs[0][0]:
            if background is not None:
                return self.primary.render(runs[0][1], False, color, background)
            return self.primary.render(runs[0][1], False, color)

        parts: list[tuple[bool, pygame.Surface]] = []
        total_w = 0
        for is_p, seg in runs:
            f = self.primary if is_p else self.fallback
            surf = f.render(seg, False, color)
            parts.append((is_p, surf))
            total_w += surf.get_width()

        h = self.get_height()
        out = pygame.Surface((max(1, total_w), max(1, h)), pygame.SRCALPHA)
        if background is not None:
            out.fill(background)

        p_asc = self.primary.get_ascent()
        f_asc = self.fallback.get_ascent()
        base_asc = max(p_asc, f_asc)

        x = 0
        for is_p, surf in parts:
            asc = p_asc if is_p else f_asc
            y = max(0, base_asc - asc)
            out.blit(surf, (x, y))
            x += surf.get_width()
        return out


_TITLE_CACHE: dict[int, CompositePixelFont] = {}
_BODY_CACHE: dict[int, CompositePixelFont] = {}


def _load_pixelade(sz: int) -> pygame.font.Font:
    ttf_path = get_resource_root() / "assets" / "fonts" / "PIXELADE.TTF"
    if ttf_path.exists():
        return pygame.font.Font(str(ttf_path), sz)
    return pygame.font.SysFont("consolas", sz, bold=True)


def get_title_font(size: int) -> CompositePixelFont:
    """Font per i titoli: Digipixel.ttf con fallback PIXELADE.TTF."""
    sz = max(10, int(size))
    if sz not in _TITLE_CACHE:
        digi_path = get_resource_root() / "assets" / "fonts" / "Digipixel.ttf"
        fallback = _load_pixelade(max(10, int(sz * 1.05)))
        primary = pygame.font.Font(str(digi_path), sz) if digi_path.exists() else fallback
        _TITLE_CACHE[sz] = CompositePixelFont(primary, fallback, CLEAN_DIGIPIXEL_CHARS)
    return _TITLE_CACHE[sz]


def get_font(size: int) -> CompositePixelFont:
    """Font per tutto il resto dell'interfaccia: PIXELADE.TTF."""
    sz = max(10, int(size))
    if sz not in _BODY_CACHE:
        primary = _load_pixelade(sz)
        sys_fb = pygame.font.SysFont("consolas", max(10, int(sz * 0.85)), bold=True)
        _BODY_CACHE[sz] = CompositePixelFont(primary, sys_fb, CLEAN_PIXELADE_CHARS)
    return _BODY_CACHE[sz]
