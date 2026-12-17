"""Pixel art procedurale delle CAMERE degli amici per i filmati di sblocco personaggio.

Ogni stanza ha:
  - un builder statico (disegnato una volta sola su una Surface 1280x720 in cache)
  - un animator dinamico (neon che lampeggia, pesci, vapore del tè, monitor, fiamme, ecc.)

Layout comune (1280x720): fascia titolo 0..62, parete 62..FLOOR_Y, pavimento FLOOR_Y..720.
La porta d'ingresso è a sinistra (DOOR_RECT); la scrivania/postazione è nella zona destra.
"""

from __future__ import annotations

import math

import pygame

from game.core.fonts import get_font, get_title_font

W, H = 1280, 720
WALL_TOP = 62
FLOOR_Y = 440
INK = (20, 14, 24)
DOOR_RECT = pygame.Rect(40, 185, 126, 255)

# ----------------------------------------------------------------------------------------------
# Primitive di disegno
# ----------------------------------------------------------------------------------------------


def box(s, rect, fill, outline=INK, w=3, rad=0):
    r = pygame.Rect(rect)
    if fill is not None:
        pygame.draw.rect(s, fill, r, border_radius=rad)
    if w:
        pygame.draw.rect(s, outline, r, w, border_radius=rad)
    return r


def disc(s, c, r, fill, outline=INK, w=3):
    pygame.draw.circle(s, fill, c, r)
    if w:
        pygame.draw.circle(s, outline, c, r, w)


def ell(s, rect, fill, outline=INK, w=3):
    pygame.draw.ellipse(s, fill, rect)
    if w:
        pygame.draw.ellipse(s, outline, rect, w)


def poly(s, pts, fill, outline=INK, w=3):
    pygame.draw.polygon(s, fill, pts)
    if w:
        pygame.draw.polygon(s, outline, pts, w)


def label(s, txt, center, size, color, title=True, shadow=True):
    f = get_title_font(size) if title else get_font(size)
    img = f.render(txt, True, color)
    r = img.get_rect(center=center)
    if shadow:
        sh = f.render(txt, True, INK)
        s.blit(sh, (r.x + 2, r.y + 2))
    s.blit(img, r)
    return r


def gradient(surf, top, bottom):
    w, h = surf.get_size()
    for y in range(h):
        k = y / max(1, h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3))
        pygame.draw.line(surf, c, (0, y), (w, y))


def neon(s, txt, center, size, color, t=0.0, flicker=0.0):
    """Insegna al neon con alone e (opzionale) sfarfallio."""
    f = get_title_font(size)
    on = 1.0
    if flicker:
        on = 0.45 if math.sin(t * 19.0 + flicker) > 0.82 else 1.0
    base = f.render(txt, True, color)
    glow_col = tuple(int(c * on) for c in color)
    for off in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (-2, 2), (2, -2)):
        g = f.render(txt, True, glow_col)
        g.set_alpha(int(55 * on))
        r = g.get_rect(center=(center[0] + off[0], center[1] + off[1]))
        s.blit(g, r)
    main = f.render(txt, True, (255, 255, 255) if on > 0.9 else glow_col)
    s.blit(main, main.get_rect(center=center))
    tint = base.copy()
    tint.set_alpha(120)
    s.blit(tint, tint.get_rect(center=center))


# ----------------------------------------------------------------------------------------------
# Viste dalla finestra
# ----------------------------------------------------------------------------------------------


def _v_como(v, w, h):
    gradient(v, (60, 40, 110), (250, 150, 90))
    poly(v, [(0, h * .55), (w * .2, h * .28), (w * .4, h * .5), (w * .66, h * .22), (w, h * .5), (w, h), (0, h)], (30, 34, 74), w=0)
    pygame.draw.rect(v, (40, 62, 122), (0, int(h * .62), w, int(h * .38)))
    for i in range(7):
        pygame.draw.line(v, (255, 190, 120), (int(w * .3) + i * 9, int(h * .66) + i * 6), (int(w * .3) + i * 9 + 22, int(h * .66) + i * 6), 2)
    for i in range(9):
        pygame.draw.rect(v, (255, 230, 150), (int(w * .08) + i * int(w * .1), int(h * .58), 3, 3))


def _v_tuscany(v, w, h):
    gradient(v, (110, 180, 250), (240, 240, 210))
    disc(v, (int(w * .78), int(h * .2)), 16, (255, 240, 150), w=0)
    poly(v, [(0, h * .65), (w * .3, h * .5), (w * .6, h * .62), (w, h * .48), (w, h), (0, h)], (120, 170, 80), w=0)
    poly(v, [(0, h * .8), (w * .4, h * .66), (w * .8, h * .78), (w, h * .7), (w, h), (0, h)], (170, 190, 80), w=0)
    for x in (.12, .3, .5, .74, .9):
        ell(v, (int(w * x), int(h * .5), 10, int(h * .38)), (28, 76, 44), w=0)


def _v_roma(v, w, h):
    gradient(v, (120, 190, 250), (255, 220, 170))
    pygame.draw.rect(v, (176, 120, 90), (int(w * .06), int(h * .42), int(w * .6), int(h * .4)))
    for r in range(3):
        for c in range(7):
            ell(v, (int(w * .08) + c * int(w * .085), int(h * .46) + r * int(h * .12), int(w * .05), int(h * .09)), (60, 36, 40), w=0)
    disc(v, (int(w * .82), int(h * .5)), int(w * .12), (222, 200, 150))
    pygame.draw.rect(v, (210, 188, 140), (int(w * .70), int(h * .52), int(w * .24), int(h * .4)))
    pygame.draw.rect(v, (100, 140, 70), (0, int(h * .85), w, int(h * .15)))


def _v_ravenna(v, w, h):
    gradient(v, (150, 200, 250), (250, 235, 200))
    pygame.draw.rect(v, (200, 120, 90), (int(w * .15), int(h * .3), int(w * .22), int(h * .6)))
    poly(v, [(int(w * .12), int(h * .32)), (int(w * .26), int(h * .12)), (int(w * .4), int(h * .32))], (170, 80, 60), w=0)
    pygame.draw.rect(v, (220, 150, 110), (int(w * .5), int(h * .5), int(w * .4), int(h * .4)))
    poly(v, [(int(w * .48), int(h * .5)), (int(w * .7), int(h * .28)), (int(w * .92), int(h * .5))], (180, 90, 70), w=0)
    for i in range(3):
        pygame.draw.rect(v, (50, 36, 40), (int(w * .56) + i * int(w * .11), int(h * .6), 8, 22))
    pygame.draw.rect(v, (90, 140, 70), (0, int(h * .88), w, int(h * .12)))


def _v_messina(v, w, h):
    gradient(v, (110, 190, 250), (230, 245, 255))
    pygame.draw.rect(v, (30, 110, 190), (0, int(h * .55), w, int(h * .45)))
    poly(v, [(0, h * .55), (w * .25, h * .4), (w * .5, h * .5), (w * .8, h * .38), (w, h * .5), (w, h * .56), (0, h * .56)], (80, 110, 100), w=0)
    for i in range(6):
        pygame.draw.line(v, (200, 235, 255), (int(w * .1) + i * 24, int(h * .7) + (i % 2) * 9), (int(w * .1) + i * 24 + 14, int(h * .7) + (i % 2) * 9), 2)
    poly(v, [(int(w * .55), int(h * .64)), (int(w * .82), int(h * .64)), (int(w * .76), int(h * .76)), (int(w * .6), int(h * .76))], (200, 60, 60))
    pygame.draw.rect(v, (255, 255, 255), (int(w * .64), int(h * .5), 14, 14))
    pygame.draw.rect(v, (255, 220, 90), (int(w * .17), int(h * .28), 4, int(h * .15)))


def _v_napoli(v, w, h):
    gradient(v, (80, 160, 250), (255, 220, 190))
    poly(v, [(0, h * .76), (w * .3, h * .5), (w * .52, h * .22), (w * .64, h * .18), (w * .78, h * .5), (w, h * .76), (w, h), (0, h)], (90, 66, 92), w=0)
    disc(v, (int(w * .58), int(h * .14)), 14, (220, 220, 230), w=0)
    disc(v, (int(w * .68), int(h * .08)), 10, (230, 230, 240), w=0)
    pygame.draw.rect(v, (40, 120, 200), (0, int(h * .78), w, int(h * .22)))
    for i in range(5):
        pygame.draw.line(v, (170, 220, 255), (int(w * .08) + i * 30, int(h * .86)), (int(w * .08) + i * 30 + 14, int(h * .86)), 2)


def _v_veneto(v, w, h):
    gradient(v, (255, 190, 130), (255, 240, 200))
    pygame.draw.rect(v, (190, 80, 60), (int(w * .08), int(h * .2), int(w * .14), int(h * .55)))
    poly(v, [(int(w * .06), int(h * .22)), (int(w * .15), int(h * .04)), (int(w * .24), int(h * .22))], (60, 150, 110))
    pygame.draw.rect(v, (200, 130, 100), (int(w * .35), int(h * .5), int(w * .6), int(h * .28)))
    for i in range(5):
        pygame.draw.rect(v, (255, 230, 150), (int(w * .4) + i * int(w * .11), int(h * .58), 10, 14))
    pygame.draw.rect(v, (60, 110, 150), (0, int(h * .78), w, int(h * .22)))
    poly(v, [(int(w * .45), int(h * .86)), (int(w * .7), int(h * .86)), (int(w * .66), int(h * .92)), (int(w * .5), int(h * .92))], (30, 28, 40))


def _v_night_city(v, w, h):
    gradient(v, (10, 10, 40), (60, 20, 90))
    for i in range(14):
        pygame.draw.rect(v, (255, 255, 230), ((i * 37) % w, (i * 53) % int(h * .4), 2, 2))
    disc(v, (int(w * .8), int(h * .18)), 12, (240, 240, 255), w=0)
    for i, bx in enumerate((0.0, .14, .3, .46, .6, .76, .9)):
        bh = int(h * (.35 + .2 * ((i * 7) % 3) / 3))
        bw = int(w * .13)
        pygame.draw.rect(v, (18, 16, 36), (int(w * bx), h - bh, bw, bh))
        for yy in range(h - bh + 6, h - 8, 14):
            for xx in range(int(w * bx) + 4, int(w * bx) + bw - 6, 10):
                if (xx * 7 + yy * 3) % 5 < 2:
                    pygame.draw.rect(v, (255, 220, 120), (xx, yy, 4, 6))


def _v_etna(v, w, h):
    gradient(v, (60, 30, 90), (250, 110, 70))
    poly(v, [(0, h * .85), (w * .3, h * .5), (w * .45, h * .22), (w * .55, h * .22), (w * .7, h * .5), (w, h * .85), (w, h), (0, h)], (60, 40, 54), w=0)
    poly(v, [(w * .47, h * .24), (w * .5, h * .5), (w * .45, h * .8), (w * .55, h * .55), (w * .53, h * .24)], (255, 120, 40), w=0)
    for i in range(6):
        disc(v, (int(w * .5) + i * 3, int(h * .16) - i * 12), 8 + i * 2, (90, 80, 90), w=0)
    pygame.draw.rect(v, (30, 70, 110), (0, int(h * .9), w, int(h * .1)))


def _v_sardegna(v, w, h):
    gradient(v, (120, 210, 255), (230, 250, 255))
    disc(v, (int(w * .8), int(h * .18)), 15, (255, 240, 150), w=0)
    pygame.draw.rect(v, (20, 170, 190), (0, int(h * .55), w, int(h * .45)))
    pygame.draw.rect(v, (130, 220, 230), (0, int(h * .72), w, int(h * .28)))
    poly(v, [(0, h * .6), (w * .15, h * .5), (w * .35, h * .6), (w * .3, h * .66), (0, h * .66)], (150, 120, 90), w=0)
    pygame.draw.rect(v, (130, 108, 86), (int(w * .15), int(h * .4), int(w * .08), int(h * .12)))
    poly(v, [(int(w * .14), int(h * .4)), (int(w * .19), int(h * .32)), (int(w * .24), int(h * .4))], (120, 100, 80), w=0)
    pygame.draw.rect(v, (245, 225, 170), (0, int(h * .9), w, int(h * .1)))


def _v_rieti(v, w, h):
    gradient(v, (130, 200, 250), (240, 245, 210))
    poly(v, [(0, h * .7), (w * .3, h * .45), (w * .6, h * .66), (w, h * .4), (w, h), (0, h)], (110, 160, 90), w=0)
    pygame.draw.rect(v, (200, 160, 120), (int(w * .62), int(h * .25), int(w * .14), int(h * .5)))
    pygame.draw.rect(v, (120, 80, 60), (int(w * .62), int(h * .22), int(w * .14), int(h * .06)))
    disc(v, (int(w * .69), int(h * .4)), 8, (255, 250, 220))
    for i in range(4):
        pygame.draw.rect(v, (220, 170, 140), (int(w * .08) + i * 22, int(h * .62), 18, 24))


_VIEWS = {
    "como": _v_como, "tuscany": _v_tuscany, "roma": _v_roma, "ravenna": _v_ravenna, "messina": _v_messina,
    "napoli": _v_napoli, "veneto": _v_veneto, "night": _v_night_city, "etna": _v_etna, "sardegna": _v_sardegna,
    "rieti": _v_rieti,
}


def window(s, rect, kind, curtain=None, curtain_cover=0.0):
    x, y, w, h = rect
    sub = s.subsurface(pygame.Rect(x + 6, y + 6, w - 12, h - 12))
    _VIEWS[kind](sub, w - 12, h - 12)
    pygame.draw.rect(s, (240, 234, 224), rect, 7)
    pygame.draw.rect(s, INK, rect, 3)
    pygame.draw.line(s, (240, 234, 224), (x + w // 2, y + 4), (x + w // 2, y + h - 4), 6)
    pygame.draw.line(s, (240, 234, 224), (x + 4, y + h // 2), (x + w - 4, y + h // 2), 6)
    box(s, (x - 10, y + h, w + 20, 10), (210, 200, 186))
    if curtain:
        cw = int(w * (.22 + curtain_cover))
        box(s, (x - 8, y - 6, cw, h + 8), curtain, w=3)
        box(s, (x + w - cw + 8, y - 6, cw, h + 8), curtain, w=3)
        for k in range(1, 4):
            pygame.draw.line(s, INK, (x - 8 + k * cw // 4, y - 4), (x - 8 + k * cw // 4, y + h), 1)
            pygame.draw.line(s, INK, (x + w - cw + 8 + k * cw // 4, y - 4), (x + w - cw + 8 + k * cw // 4, y + h), 1)
        pygame.draw.line(s, INK, (x - 16, y - 8), (x + w + 16, y - 8), 5)


# ----------------------------------------------------------------------------------------------
# Struttura stanza base
# ----------------------------------------------------------------------------------------------


def base_room(s, wall, wall2, floor, floor2, trim=(236, 226, 206)):
    s.fill(wall)
    for x in range(0, W, 64):
        pygame.draw.rect(s, wall2, (x, WALL_TOP, 32, FLOOR_Y - WALL_TOP))
    pygame.draw.rect(s, tuple(max(0, c - 22) for c in wall), (0, WALL_TOP, W, 10))
    box(s, (0, FLOOR_Y - 16, W, 16), trim, w=0)
    pygame.draw.line(s, INK, (0, FLOOR_Y - 16), (W, FLOOR_Y - 16), 3)
    pygame.draw.rect(s, floor, (0, FLOOR_Y, W, H - FLOOR_Y))
    y, step, i = FLOOR_Y, 14, 0
    while y < H:
        if i % 2:
            pygame.draw.rect(s, floor2, (0, y, W, step))
        y += step
        step += 3
        i += 1
    cx = W // 2
    for k in range(-14, 15):
        pygame.draw.line(s, tuple(max(0, c - 18) for c in floor), (cx + k * 56, FLOOR_Y), (cx + k * 120, H), 2)
    pygame.draw.line(s, INK, (0, FLOOR_Y), (W, FLOOR_Y), 3)
    # porta d'ingresso
    d = DOOR_RECT
    box(s, (d.x - 10, d.y - 10, d.w + 20, d.h + 10), (210, 196, 170))
    box(s, d, (24, 20, 34))
    pygame.draw.rect(s, (60, 54, 78), (d.x + 8, d.y + 8, d.w - 16, 60))
    label(s, "ESCI", (d.centerx, d.y - 26), 14, (255, 255, 255), title=False, shadow=True)


def door_leaf(s, p, col=(130, 84, 52)):
    """p=0 chiusa, p=1 aperta (anta vista di scorcio)."""
    d = DOOR_RECT
    wleaf = int(d.w * (1.0 - 0.82 * p))
    r = pygame.Rect(d.x, d.y, wleaf, d.h)
    box(s, r, col)
    box(s, (r.x + 8, r.y + 12, max(4, r.w - 16), 90), tuple(max(0, c - 22) for c in col), w=2)
    box(s, (r.x + 8, r.y + 120, max(4, r.w - 16), 110), tuple(max(0, c - 22) for c in col), w=2)
    if p < 0.5:
        disc(s, (r.right - 14, d.y + 135), 6, (255, 220, 90))


def desk(s, x, w, top=(150, 108, 72), body=(112, 78, 52), base=452):
    box(s, (x, 372, w, 14), top)
    box(s, (x + 10, 386, w - 20, base - 386), body)
    for i in range(3):
        bx = x + 24 + i * ((w - 60) // 3)
        box(s, (bx, 398, (w - 60) // 3 - 10, 42), tuple(max(0, c - 18) for c in body), w=2)
        pygame.draw.rect(s, (255, 220, 90), (bx + ((w - 60) // 3 - 10) // 2 - 6, 416, 12, 4))
    return pygame.Rect(x, 372, w, 14)


def monitor_frame(s, x, y, w, h, frame=(34, 36, 48)):
    box(s, (x, y, w, h), frame, rad=4)
    inner = pygame.Rect(x + 6, y + 6, w - 12, h - 12)
    pygame.draw.rect(s, (16, 18, 28), inner)
    box(s, (x + w // 2 - 9, y + h, 18, 14), frame, w=2)
    box(s, (x + w // 2 - 28, y + h + 12, 56, 8), frame, w=2)
    return inner


def shelf(s, x, y, w, col=(136, 96, 64)):
    box(s, (x, y, w, 10), col)
    pygame.draw.polygon(s, col, [(x + 12, y + 10), (x + 30, y + 10), (x + 12, y + 28)])
    pygame.draw.polygon(s, col, [(x + w - 12, y + 10), (x + w - 30, y + 10), (x + w - 12, y + 28)])


def poster(s, rect, bg):
    r = box(s, rect, bg)
    for cx, cy in ((r.x, r.y), (r.right, r.y), (r.x, r.bottom), (r.right, r.bottom)):
        pygame.draw.rect(s, (255, 244, 190), (cx - 6, cy - 4, 12, 8))
    return r


def rug(s, cx, cy, rw, rh, cols):
    for i, c in enumerate(cols):
        k = 1.0 - i / (len(cols) + 0.5)
        ell(s, (cx - int(rw * k), cy - int(rh * k), int(rw * 2 * k), int(rh * 2 * k)), c, w=2 if i == 0 else 0)


def plant(s, x, base=452, h=90):
    box(s, (x - 18, base - 34, 36, 34), (180, 96, 62))
    for ang in (-50, -25, 0, 25, 50):
        ex = x + int(math.sin(math.radians(ang)) * 44)
        ey = base - 34 - int(math.cos(math.radians(ang)) * h * .7)
        pygame.draw.line(s, (40, 130, 70), (x, base - 34), (ex, ey), 6)
        disc(s, (ex, ey), 11, (60, 170, 90))


def lamp(s, x, base=452, shade=(255, 230, 160)):
    pygame.draw.line(s, INK, (x, base), (x, base - 150), 5)
    box(s, (x - 20, base - 6, 40, 8), (70, 60, 70))
    poly(s, [(x - 30, base - 128), (x + 30, base - 128), (x + 18, base - 172), (x - 18, base - 172)], shade)


def bean_bag(s, cx, cy, col):
    ell(s, (cx - 70, cy - 30, 140, 70), col)
    ell(s, (cx - 40, cy - 42, 80, 40), tuple(min(255, c + 30) for c in col), w=2)


def star_poly(cx, cy, r, n=5, inner=0.45, rot=-90):
    pts = []
    for i in range(n * 2):
        rad = r if i % 2 == 0 else r * inner
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
    return pts


def flag(s, rect, kind):
    x, y, w, h = rect
    if kind == "rainbow":
        cols = [(228, 3, 3), (255, 140, 0), (255, 237, 0), (0, 128, 38), (0, 77, 255), (117, 7, 135)]
        for i, c in enumerate(cols):
            pygame.draw.rect(s, c, (x, y + i * h // 6, w, h // 6 + 1))
    elif kind == "redstar":
        pygame.draw.rect(s, (200, 30, 40), rect)
        pygame.draw.polygon(s, (255, 220, 40), star_poly(x + h // 4 + 6, y + h // 4 + 6, h * .2))
    elif kind == "morocco":
        pygame.draw.rect(s, (193, 39, 45), rect)
        pygame.draw.polygon(s, (0, 98, 51), star_poly(x + w // 2, y + h // 2 + 2, h * .3, n=5, inner=0.38), 3)
        pygame.draw.polygon(s, (0, 98, 51), star_poly(x + w // 2, y + h // 2 + 2, h * .22, n=5, inner=0.4), 0)
    elif kind == "sardegna":
        pygame.draw.rect(s, (250, 250, 250), rect)
        pygame.draw.rect(s, (200, 30, 40), (x + w // 2 - 4, y, 8, h))
        pygame.draw.rect(s, (200, 30, 40), (x, y + h // 2 - 4, w, 8))
        for qx, qy in ((x + w // 4, y + h // 4), (x + 3 * w // 4, y + h // 4), (x + w // 4, y + 3 * h // 4), (x + 3 * w // 4, y + 3 * h // 4)):
            disc(s, (qx, qy), 6, (30, 30, 40), w=0)
            pygame.draw.rect(s, (255, 255, 255), (qx - 6, qy - 5, 12, 3))
    elif kind == "sicilia":
        pygame.draw.rect(s, (230, 190, 20), rect)
        poly(s, [(x, y), (x + w, y), (x, y + h)], (200, 30, 40), w=0)
        disc(s, (x + w // 2, y + h // 2), h // 4, (250, 220, 190))
        disc(s, (x + w // 2, y + h // 2), h // 9, (230, 140, 120), w=0)
    elif kind == "napoli":
        pygame.draw.rect(s, (60, 150, 230), rect)
        label(s, "NAPOLI", (x + w // 2, y + h // 2), 22, (255, 255, 255))
    elif kind == "roma":
        pygame.draw.rect(s, (160, 28, 40), (x, y, w // 2, h))
        pygame.draw.rect(s, (250, 190, 20), (x + w // 2, y, w // 2, h))
        label(s, "ROMA", (x + w // 2, y + h // 2), 22, (255, 255, 255))
    pygame.draw.rect(s, INK, rect, 3)
    pygame.draw.line(s, (210, 190, 140), (x - 4, y - 4), (x + w + 4, y - 4), 5)


def garfield(s, cx, cy, sc=1.0):
    """Peluche di Garfield (avatar di Sandy)."""
    r = int(40 * sc)
    for ex in (-1, 1):
        poly(s, [(cx + ex * int(r * .9), cy - int(r * .6)), (cx + ex * int(r * .5), cy - int(r * 1.25)), (cx + ex * int(r * .1), cy - int(r * .9))], (255, 150, 40))
    ell(s, (cx - r, cy - r, r * 2, int(r * 1.7)), (255, 150, 40))
    for sx in (-1, 0, 1):
        pygame.draw.line(s, (170, 70, 20), (cx + sx * int(r * .45), cy - int(r * .85)), (cx + sx * int(r * .45), cy - int(r * .5)), 4)
    for ex in (-1, 1):
        ell(s, (cx + ex * int(r * .42) - int(r * .3), cy - int(r * .3), int(r * .6), int(r * .55)), (255, 255, 255), w=2)
        pygame.draw.rect(s, INK, (cx + ex * int(r * .42) - int(r * .1), cy - int(r * .12), int(r * .2), int(r * .22)))
        pygame.draw.rect(s, (255, 150, 40), (cx + ex * int(r * .42) - int(r * .3), cy - int(r * .3), int(r * .6), int(r * .2)))
        pygame.draw.line(s, INK, (cx + ex * int(r * .42) - int(r * .3), cy - int(r * .1)), (cx + ex * int(r * .42) + int(r * .3), cy - int(r * .1)), 2)
    ell(s, (cx - int(r * .55), cy + int(r * .05), int(r * 1.1), int(r * .55)), (250, 214, 170), w=2)
    poly(s, [(cx - 6, cy + int(r * .1)), (cx + 6, cy + int(r * .1)), (cx, cy + int(r * .25))], (210, 100, 100), w=2)
    pygame.draw.arc(s, INK, (cx - int(r * .4), cy + int(r * .1), int(r * .8), int(r * .4)), math.pi, 2 * math.pi, 2)


def guitar(s, x, y, col, tilt=0.0, sc=1.0):
    ang = math.radians(tilt)
    ux, uy = math.sin(ang), -math.cos(ang)
    neck_len = int(82 * sc)
    nx, ny = x + ux * neck_len, y + uy * neck_len
    pygame.draw.line(s, INK, (x, y), (nx, ny), int(8 * sc) + 4)
    pygame.draw.line(s, (190, 140, 90), (x, y), (nx, ny), int(8 * sc))
    box(s, (int(nx) - 6, int(ny) - 14, 12, 16), (60, 40, 30), w=2)
    ell(s, (int(x - 30 * sc), int(y - 18 * sc), int(60 * sc), int(52 * sc)), col)
    ell(s, (int(x - 20 * sc), int(y + 14 * sc), int(40 * sc), int(40 * sc)), col)
    disc(s, (int(x), int(y + 14 * sc)), int(10 * sc), (30, 20, 20), w=0)


def mic_stand(s, x, base=452, boom=True):
    pygame.draw.line(s, INK, (x, base), (x, base - 140), 5)
    box(s, (x - 24, base - 6, 48, 8), (60, 60, 70), w=2)
    if boom:
        pygame.draw.line(s, INK, (x, base - 140), (x + 50, base - 160), 5)
    disc(s, (x + 56, base - 162), 14, (60, 60, 74))
    disc(s, (x + 56, base - 162), 7, (150, 150, 170), w=0)


def headphones(s, cx, cy, col=(230, 60, 90)):
    pygame.draw.arc(s, INK, (cx - 26, cy - 28, 52, 52), 0.1, math.pi - 0.1, 9)
    pygame.draw.arc(s, col, (cx - 26, cy - 28, 52, 52), 0.1, math.pi - 0.1, 5)
    box(s, (cx - 30, cy - 4, 14, 22), col, rad=4)
    box(s, (cx + 16, cy - 4, 14, 22), col, rad=4)


def pizza(s, cx, cy):
    box(s, (cx - 36, cy - 4, 72, 14), (190, 150, 100), w=2)
    ell(s, (cx - 32, cy - 16, 64, 28), (250, 200, 80), w=2)
    for dx, dy in ((-14, -6), (8, -2), (-2, 6), (16, 6)):
        disc(s, (cx + dx, cy + dy - 4), 5, (200, 40, 40), w=0)


def creeper(s, rect):
    x, y, w, h = rect
    cell = w // 8
    pat = [
        "GGGGGGGG", "GGGGGGGG", "GKKGGKKG", "GKKGGKKG", "GGGKKGGG", "GGKKKKGG", "GGKKKKGG", "GGKGGKGG",
    ]
    for r, row in enumerate(pat):
        for c, ch in enumerate(row):
            col = (70, 170, 70) if ch == "G" else (20, 40, 20)
            if (r + c) % 3 == 0 and ch == "G":
                col = (88, 190, 88)
            pygame.draw.rect(s, col, (x + c * cell, y + r * cell, cell, cell))
    pygame.draw.rect(s, INK, (x, y, cell * 8, cell * 8), 3)


def shield(s, cx, cy, r):
    disc(s, (cx, cy), r, (200, 30, 40))
    disc(s, (cx, cy), int(r * .74), (240, 240, 245))
    disc(s, (cx, cy), int(r * .5), (200, 30, 40))
    disc(s, (cx, cy), int(r * .3), (40, 90, 200))
    pygame.draw.polygon(s, (240, 240, 245), star_poly(cx, cy, r * .27))


def mjolnir(s, x, y, sc=1.0):
    pygame.draw.line(s, INK, (x, y + 4), (x, y + int(70 * sc)), int(9 * sc) + 4)
    pygame.draw.line(s, (140, 90, 50), (x, y + 4), (x, y + int(70 * sc)), int(9 * sc))
    box(s, (x - int(30 * sc), y - int(22 * sc), int(60 * sc), int(30 * sc)), (170, 176, 190), rad=4)
    pygame.draw.line(s, (240, 244, 255), (x - int(24 * sc), y - int(16 * sc)), (x + int(24 * sc), y - int(16 * sc)), 3)


def ironman_helmet(s, cx, cy, sc=1.0):
    r = int(38 * sc)
    ell(s, (cx - r, cy - r, r * 2, int(r * 2.1)), (190, 30, 40))
    poly(s, [(cx - int(r * .75), cy - int(r * .1)), (cx + int(r * .75), cy - int(r * .1)), (cx + int(r * .5), cy + int(r * .75)), (cx - int(r * .5), cy + int(r * .75))], (230, 190, 40))
    for ex in (-1, 1):
        pygame.draw.rect(s, (190, 240, 255), (cx + ex * int(r * .34) - int(r * .2), cy - int(r * .02), int(r * .4), int(r * .16)))
    pygame.draw.line(s, INK, (cx, cy + int(r * .3)), (cx, cy + int(r * .7)), 2)


def dumbbell(s, x, y, sc=1.0):
    pygame.draw.line(s, INK, (x - int(26 * sc), y), (x + int(26 * sc), y), 8)
    for sx in (-1, 1):
        box(s, (x + sx * int(26 * sc) - int(8 * sc), y - int(14 * sc), int(16 * sc), int(28 * sc)), (70, 74, 90), w=2)


def tea_set(s, x, base_y):
    box(s, (x - 22, base_y - 28, 44, 22), (210, 214, 222), rad=6)
    box(s, (x - 12, base_y - 38, 24, 12), (210, 214, 222), rad=4)
    pygame.draw.line(s, INK, (x + 22, base_y - 22), (x + 40, base_y - 16), 4)
    pygame.draw.arc(s, INK, (x - 40, base_y - 28, 22, 22), 1.5, 4.8, 3)
    for dx in (46, 66):
        box(s, (x + dx, base_y - 20, 14, 18), (120, 200, 120), w=2)


def sofa(s, x, y, w, col):
    box(s, (x, y - 68, w, 70), tuple(max(0, c - 28) for c in col), rad=10)
    box(s, (x - 14, y - 36, 30, 76), col, rad=8)
    box(s, (x + w - 16, y - 36, 30, 76), col, rad=8)
    box(s, (x + 14, y - 30, w - 28, 40), col, rad=6)
    for i in range(3):
        pygame.draw.line(s, INK, (x + 14 + i * (w - 28) // 3, y - 30), (x + 14 + i * (w - 28) // 3, y + 10), 2)


# ----------------------------------------------------------------------------------------------
# Builder delle singole stanze
# ----------------------------------------------------------------------------------------------


def _manueltrack(s):
    base_room(s, (28, 40, 68), (34, 48, 80), (54, 44, 70), (46, 36, 60), (60, 70, 100))
    window(s, (230, 110, 200, 170), "como", curtain=(26, 24, 40), curtain_cover=0.18)
    poster(s, (470, 118, 120, 156), (230, 230, 240))
    ell(s, (498, 150, 64, 80), (60, 60, 80))
    label(s, "?", (530, 190), 40, (255, 255, 255))
    label(s, "NO FACE", (530, 258), 14, INK, title=False, shadow=False)
    shelf(s, 470, 332, 160)
    box(s, (484, 296, 44, 36), (30, 30, 40))
    disc(s, (506, 314), 12, (70, 70, 90))
    box(s, (546, 306, 30, 26), (200, 60, 60), w=2)
    label(s, "AIRHORN", (590, 346), 12, (255, 255, 255), title=False)
    desk(s, 700, 440)
    box(s, (760, 346, 270, 28), (36, 36, 50))
    mic_stand(s, 1090, base=372, boom=True)
    headphones(s, 1160, 338)
    pygame.draw.line(s, INK, (1160, 300), (1160, 312), 3)
    box(s, (1190, 150, 54, 120), (36, 36, 50))
    disc(s, (1217, 190), 18, (70, 70, 90))
    disc(s, (1217, 238), 12, (70, 70, 90))
    bean_bag(s, 340, 420, (120, 60, 160))
    plant(s, 650, 452, 70)


def _anim_manueltrack(s, t):
    cols = [(255, 80, 80), (80, 255, 120), (80, 180, 255), (255, 220, 60)]
    for i in range(8):
        for j in range(2):
            on = (int(t * 5) + i * 3 + j * 5) % 7 < 2
            c = cols[(i + j) % 4]
            pygame.draw.rect(s, c if on else tuple(x // 4 for x in c), (770 + i * 31, 350 + j * 11, 26, 9))
    for i in range(64):
        c = (int(127 + 127 * math.sin(t * 2 + i * .15)), int(127 + 127 * math.sin(t * 2 + i * .15 + 2)), int(127 + 127 * math.sin(t * 2 + i * .15 + 4)))
        pygame.draw.rect(s, c, (i * 20, WALL_TOP, 20, 5))
    inner = monitor_frame(s, 880, 250, 150, 96)
    for i in range(18):
        hgt = int(8 + 28 * abs(math.sin(t * 6 + i)))
        pygame.draw.rect(s, (80, 255, 200), (inner.x + 6 + i * 7, inner.centery - hgt // 2, 4, hgt))
    neon(s, "BABY VOICE", (860, 148), 24, (255, 90, 200), t, 1.0)
    pul = int(4 * abs(math.sin(t * 8)))
    disc(s, (1217, 190), 18 + pul // 2, (90, 90, 120))
    disc(s, (1217, 190), 7, (40, 40, 56), w=0)


def _sandy(s):
    base_room(s, (240, 214, 170), (232, 200, 150), (176, 92, 60), (160, 80, 52), (250, 240, 220))
    window(s, (220, 120, 200, 190), "tuscany", curtain=(250, 250, 246), curtain_cover=0.0)
    flag(s, (470, 112, 200, 120), "rainbow")
    flag(s, (700, 112, 110, 72), "redstar")
    poster(s, (840, 108, 120, 150), (255, 190, 90))
    garfield(s, 900, 170, 0.62)
    label(s, "I HATE MONDAYS", (900, 236), 11, INK, title=False, shadow=False)
    shelf(s, 470, 332, 190)
    # menorah (su mensola) con 9 braccia
    box(s, (556, 322, 34, 10), (220, 180, 60), w=2)
    for i in range(9):
        bx = 480 + i * 12
        pygame.draw.rect(s, (230, 190, 70), (bx + 8, 300 if i != 4 else 290, 4, 24))
    pygame.draw.polygon(s, (60, 110, 230), [(640, 290), (654, 314), (626, 314)], 3)
    pygame.draw.polygon(s, (60, 110, 230), [(640, 322), (654, 298), (626, 298)], 3)
    desk(s, 760, 330)
    box(s, (800, 340, 78, 36), (230, 220, 200), w=3)
    box(s, (806, 334, 66, 14), (210, 60, 40), w=0)
    for i in range(3):
        pygame.draw.rect(s, (250, 210, 80) if i % 2 == 0 else (200, 70, 50), (808, 344 + i * 8, 62, 6))
    box(s, (960, 350, 28, 22), (255, 150, 40), w=3, rad=3)
    ell(s, (962, 354, 24, 8), (60, 30, 20), w=0)
    box(s, (910, 304, 70, 44), (40, 44, 60))
    box(s, (910, 304, 70, 44), None)
    # poltrona con Garfield gigante
    box(s, (240, 376, 160, 76), (214, 110, 60), rad=12)
    box(s, (232, 336, 176, 70), (196, 96, 52), rad=14)
    garfield(s, 320, 372, 1.05)
    box(s, (1130, 130, 100, 320), (130, 90, 60))
    for r in range(4):
        pygame.draw.line(s, INK, (1130, 160 + r * 76), (1230, 160 + r * 76), 4)
        for k in range(8):
            c = [(200, 60, 60), (60, 120, 200), (240, 200, 60), (80, 170, 100)][(k + r) % 4]
            pygame.draw.rect(s, c, (1138 + k * 11, 164 + r * 76 - 38 + (k % 3) * 4, 9, 34 - (k % 3) * 4))
    plant(s, 700, 452, 110)
    rug(s, 640, 500, 260, 36, [(228, 3, 3), (255, 140, 0), (255, 237, 0), (0, 128, 38), (0, 77, 255), (117, 7, 135)])


def _anim_sandy(s, t):
    for i in range(9):
        bx = 480 + i * 12
        top = 300 if i != 4 else 290
        fl = int(3 * math.sin(t * 9 + i))
        poly(s, [(bx + 6, top - 10 + fl), (bx + 14, top - 10 + fl), (bx + 10, top - 20 + fl)], (255, 190, 40), w=0)
    inner = monitor_frame(s, 910, 304, 70, 44)
    pygame.draw.rect(s, (255, 180, 80), inner)
    garfield(s, inner.centerx, inner.centery + 6, 0.22)


def _leo(s):
    base_room(s, (52, 78, 128), (60, 90, 144), (150, 110, 74), (138, 98, 64), (220, 214, 224))
    poster(s, (200, 108, 130, 170), (110, 50, 190))
    label(s, "FORTNITE", (265, 146), 14, (255, 235, 90))
    for i in range(6):
        poly(s, [(222 + i * 16, 270), (230 + i * 16, 190), (238 + i * 16, 270)], (250, 190 - i * 10, 40), w=2)
    label(s, "VICTORY ROYALE", (265, 290 - 4), 10, (255, 255, 255), title=False, shadow=False)
    # acquario (mobile + vasca)
    box(s, (440, 380, 310, 72), (110, 74, 52))
    box(s, (440, 200, 310, 180), (160, 220, 255), rad=4)
    pygame.draw.rect(s, (56, 150, 210), (452, 220, 286, 150))
    pygame.draw.rect(s, (230, 205, 150), (452, 352, 286, 18))
    for i in range(5):
        pygame.draw.line(s, (60, 170, 80), (480 + i * 22, 352), (484 + i * 22 + (i % 2) * 6, 310), 4)
    box(s, (640, 316, 40, 36), (160, 130, 200), w=2)
    poly(s, [(640, 316), (660, 292), (680, 316)], (120, 90, 190))
    flag(s, (820, 112, 130, 86), "roma")
    poster(s, (990, 108, 120, 150), (214, 190, 150))
    pygame.draw.rect(s, (176, 120, 90), (1004, 170, 92, 60))
    for r in range(2):
        for c in range(5):
            ell(s, (1008 + c * 18, 176 + r * 24, 12, 18), (60, 36, 40), w=0)
    label(s, "ROMA", (1050, 130), 16, (255, 255, 255))
    desk(s, 770, 380)
    inner = monitor_frame(s, 790, 262, 190, 108)
    pizza(s, 1062, 358)
    box(s, (1100, 340, 14, 30), (210, 50, 50), w=2)
    box(s, (1000, 354, 40, 18), (30, 30, 40), rad=6)
    # peluche Principessa Pesce gigante
    ell(s, (660, 398, 110, 64), (255, 140, 190))
    poly(s, [(768, 430), (800, 404), (800, 456)], (255, 110, 170))
    disc(s, (684, 424), 6, (255, 255, 255), w=1)
    disc(s, (684, 424), 2, INK, w=0)
    poly(s, [(682, 396), (692, 380), (702, 396), (712, 380), (722, 396)], (255, 220, 60), w=2)
    plant(s, 400, 452, 60)


def _anim_leo(s, t):
    for k in range(3):
        fx = 470 + int((t * 50 + k * 90) % 250)
        fy = 280 + int(math.sin(t * 2 + k) * 20)
        col = (255, 140, 190) if k == 0 else (255, 210, 80)
        sz = 1.0 if k == 0 else 0.5
        ell(s, (fx, fy, int(40 * sz), int(22 * sz)), col, w=2)
        poly(s, [(fx + int(40 * sz), fy + int(11 * sz)), (fx + int(56 * sz), fy), (fx + int(56 * sz), fy + int(22 * sz))], col, w=2)
        if k == 0:
            poly(s, [(fx + 4, fy), (fx + 10, fy - 12), (fx + 16, fy), (fx + 22, fy - 12), (fx + 28, fy)], (255, 220, 60), w=2)
    for i in range(5):
        bx = 480 + (i * 52 + int(t * 20)) % 240
        by = 360 - int((t * 40 + i * 30) % 130)
        pygame.draw.circle(s, (220, 245, 255), (bx, by), 4 + i % 2, 2)
    neon(s, "PRINCIPESSA PESCE", (595, 170), 20, (255, 110, 190), t, 3.0)
    inner = monitor_frame(s, 790, 262, 190, 108)
    pygame.draw.rect(s, (100, 170, 240), inner)
    rr = int(26 + 12 * math.sin(t))
    pygame.draw.circle(s, (170, 90, 240), (inner.centerx, inner.centery + 8), rr + 22, 2)
    pygame.draw.circle(s, (255, 255, 255), (inner.centerx, inner.centery + 8), rr, 1)
    pygame.draw.rect(s, (60, 60, 70), (inner.centerx - 6 + int(math.sin(t * 2) * 30), inner.centery, 10, 16))


def _nadir(s):
    base_room(s, (22, 78, 84), (28, 92, 98), (140, 50, 44), (120, 40, 36), (226, 206, 160))
    flag(s, (200, 108, 150, 96), "morocco")
    window(s, (210, 230, 190, 150), "ravenna", curtain=(150, 40, 60), curtain_cover=0.0)
    # mosaico di Ravenna
    box(s, (470, 108, 220, 190), (220, 180, 60))
    poly(s, [(480, 290), (480, 190), (580, 120), (680, 190), (680, 290)], (40, 90, 170), w=0)
    for gy in range(0, 190, 10):
        for gx in range(0, 220, 10):
            c = [(230, 190, 60), (50, 120, 90), (210, 70, 60), (40, 90, 170), (245, 245, 235)][(gx // 10 + gy // 10 * 3) % 5]
            if (gx // 10 + gy // 10) % 2:
                c = tuple(max(0, v - 25) for v in c)
            pygame.draw.rect(s, c, (470 + gx, 108 + gy, 10, 10))
    ell(s, (540, 160, 80, 100), (245, 220, 170))
    ell(s, (560, 176, 12, 12), (30, 30, 40), w=0)
    ell(s, (580, 176, 12, 12), (30, 30, 40), w=0)
    pygame.draw.rect(s, INK, (470, 108, 220, 190), 4)
    label(s, "RAVENNA", (580, 316), 14, (255, 235, 150))
    desk(s, 740, 420, top=(110, 70, 48), body=(80, 50, 36))
    inner1 = monitor_frame(s, 770, 264, 160, 100)
    inner2 = monitor_frame(s, 950, 264, 160, 100)
    tea_set(s, 1140, 372)
    box(s, (780, 360, 80, 12), (50, 52, 70), w=2)
    headphones(s, 1210, 340, col=(90, 200, 180))
    # tappeto da preghiera e cuscini
    rug(s, 520, 520, 150, 34, [(100, 40, 60), (210, 170, 70), (60, 120, 110), (140, 50, 60)])
    bean_bag(s, 330, 424, (210, 140, 50))


def _anim_nadir(s, t):
    # lanterna marocchina appesa
    pygame.draw.line(s, INK, (440, WALL_TOP), (440, 150), 3)
    poly(s, [(425, 150), (455, 150), (462, 200), (418, 200)], (210, 160, 60))
    glow = 160 + int(60 * math.sin(t * 5))
    for i in range(3):
        pygame.draw.circle(s, (glow, glow - 40, 60), (436 + i * 4, 176 + (i % 2) * 6), 5, 0)
    # timeline sui due monitor
    inner1 = monitor_frame(s, 770, 264, 160, 100)
    inner2 = monitor_frame(s, 950, 264, 160, 100)
    pygame.draw.rect(s, (30, 34, 54), inner1)
    pygame.draw.rect(s, (70, 100, 160), (inner1.x + 6, inner1.y + 6, inner1.w - 12, inner1.h - 38))
    for i, c in enumerate([(240, 190, 60), (90, 200, 170), (230, 90, 90)]):
        pygame.draw.rect(s, c, (inner1.x + 6 + i * 36, inner1.bottom - 22, 34 + i * 6, 6))
        pygame.draw.rect(s, tuple(v // 2 for v in c), (inner1.x + 10 + i * 24, inner1.bottom - 12, 28, 5))
    px = inner1.x + 8 + int((t * 30) % (inner1.w - 16))
    pygame.draw.line(s, (255, 255, 255), (px, inner1.y + 6), (px, inner1.bottom - 4), 2)
    pygame.draw.rect(s, (30, 34, 54), inner2)
    for i in range(6):
        pygame.draw.rect(s, [(240, 190, 60), (90, 200, 170), (230, 90, 90)][i % 3], (inner2.x + 6 + (i % 3) * 46, inner2.y + 8 + (i // 3) * 40, 40, 32))
    # vapore del tè
    for i in range(4):
        sx = 1136 + (i % 2) * 8
        sy = 334 - int((t * 40 + i * 20) % 60)
        pygame.draw.circle(s, (240, 240, 250), (sx + int(math.sin(t * 3 + i) * 5), sy), 4 - i // 3, 0)


def _nova(s):
    base_room(s, (60, 46, 56), (70, 54, 64), (110, 76, 54), (98, 66, 46), (210, 190, 160))
    # bottone d'argento 400K incorniciato
    box(s, (220, 108, 150, 110), (230, 230, 240))
    box(s, (232, 120, 126, 86), (210, 214, 226), w=2)
    poly(s, [(272, 136), (272, 190), (320, 163)], (220, 40, 40))
    label(s, "400K", (295, 224 - 8), 14, (255, 215, 90))
    window(s, (210, 250, 190, 160), "messina", curtain=(180, 60, 70), curtain_cover=0.0)
    # rastrelliera chitarre
    cols = [(200, 50, 50), (60, 120, 210), (230, 170, 50), (40, 160, 110), (170, 70, 190)]
    for i, c in enumerate(cols[:4]):
        guitar(s, 480 + i * 72, 270, c, tilt=-6 + i * 4, sc=0.8)
    # gancio vuoto (chitarra da 500 euro spedita)
    pygame.draw.line(s, INK, (780, 130), (780, 150), 4)
    disc(s, (780, 156), 6, (220, 190, 80))
    box(s, (746, 176, 70, 44), (250, 240, 200), w=2)
    label(s, "500 EUR", (781, 192), 11, (200, 40, 40), title=False, shadow=False)
    label(s, "SPEDITA!", (781, 208), 11, INK, title=False, shadow=False)
    # scatolone di spedizione
    box(s, (660, 388, 110, 64), (190, 144, 92))
    pygame.draw.line(s, (130, 90, 56), (660, 410), (770, 410), 4)
    box(s, (690, 418, 50, 28), (250, 246, 230), w=2)
    label(s, "FRAGILE", (715, 432), 10, (220, 40, 40), title=False, shadow=False)
    desk(s, 850, 330)
    mic_stand(s, 900, base=372, boom=True)
    box(s, (990, 346, 70, 26), (36, 36, 50))
    for i in range(4):
        disc(s, (1004 + i * 16, 359), 4, (255, 90 + i * 40, 60), w=0)
    ell(s, (1090, 340, 30, 30), (36, 36, 50))
    box(s, (1150, 330, 90, 120), (30, 30, 40))
    disc(s, (1195, 380), 26, (60, 60, 80))
    disc(s, (1195, 380), 10, (30, 30, 40), w=0)
    for i in range(4):
        disc(s, (1164 + i * 20, 344), 5, (230, 200, 80), w=0)
    guitar(s, 430, 410, (210, 120, 50), tilt=14, sc=0.9)


def _anim_nova(s, t):
    inner = monitor_frame(s, 960, 254, 170, 100)
    pygame.draw.rect(s, (24, 26, 40), inner)
    for i in range(3):
        c = [(240, 80, 80), (90, 180, 240), (240, 190, 80)][i]
        pygame.draw.rect(s, c, (inner.x + 6 + i * 52, inner.y + 8, 48, 34))
        poly(s, [(inner.x + 24 + i * 52, inner.y + 16), (inner.x + 24 + i * 52, inner.y + 34), (inner.x + 38 + i * 52, inner.y + 25)], (255, 255, 255), w=0)
    for i in range(16):
        hgt = int(4 + 18 * abs(math.sin(t * 5 + i * .6)))
        pygame.draw.rect(s, (90, 220, 150), (inner.x + 8 + i * 10, inner.bottom - 8 - hgt, 6, hgt))
    neon(s, "400K", (600, 134), 28, (255, 215, 90), t, 2.0)


def _fabeeo(s):
    base_room(s, (40, 120, 200), (50, 134, 214), (214, 206, 190), (200, 192, 176), (240, 240, 250))
    creeper(s, (200, 108, 128, 128))
    window(s, (210, 260, 190, 150), "napoli", curtain=(250, 250, 250), curtain_cover=0.0)
    # piccone e spada di diamante incrociati
    pygame.draw.line(s, INK, (480, 300), (590, 150), 10)
    pygame.draw.line(s, (140, 90, 50), (480, 300), (590, 150), 6)
    pygame.draw.arc(s, INK, (545, 120, 100, 70), 0.4, 2.7, 12)
    pygame.draw.arc(s, (90, 230, 230), (545, 120, 100, 70), 0.4, 2.7, 7)
    pygame.draw.line(s, INK, (680, 300), (580, 150), 10)
    pygame.draw.line(s, (90, 230, 230), (680, 300), (580, 150), 6)
    flag(s, (790, 120, 160, 100), "napoli")
    # cornicello portafortuna
    pygame.draw.line(s, INK, (1030, WALL_TOP), (1030, 130), 3)
    poly(s, [(1024, 130), (1040, 130), (1048, 168), (1036, 190), (1030, 170)], (220, 40, 50))
    desk(s, 740, 400)
    inner = monitor_frame(s, 770, 262, 200, 108)
    pizza(s, 1060, 354)
    box(s, (1100, 336, 18, 36), (50, 160, 80), w=2)
    headphones(s, 1180, 344, col=(60, 160, 230))
    # blocco d'erba e cassa Minecraft
    box(s, (400, 396, 56, 56), (120, 80, 50))
    pygame.draw.rect(s, (80, 170, 70), (400, 396, 56, 18))
    pygame.draw.rect(s, INK, (400, 396, 56, 56), 3)
    box(s, (468, 404, 80, 48), (150, 100, 56))
    pygame.draw.rect(s, (230, 190, 60), (500, 420, 16, 12))
    pygame.draw.line(s, INK, (468, 420), (548, 420), 3)
    plant(s, 650, 452, 80)


def _anim_fabeeo(s, t):
    neon(s, "BIG YAHU", (1138, 262), 34, (255, 238, 70), t, 4.0)
    inner = monitor_frame(s, 770, 262, 200, 108)
    gradient(s.subsurface(inner), (110, 190, 255), (160, 220, 255))
    pygame.draw.rect(s, (80, 170, 70), (inner.x, inner.bottom - 30, inner.w, 30))
    for i in range(5):
        bx = inner.x + 20 + i * 34
        pygame.draw.rect(s, (120, 80, 50), (bx, inner.bottom - 46 + (i % 2) * 6, 22, 18))
    cx = inner.x + int((t * 40) % (inner.w - 24))
    pygame.draw.rect(s, (70, 170, 70), (cx, inner.bottom - 58, 18, 28))
    pygame.draw.rect(s, (30, 50, 30), (cx + 3, inner.bottom - 54, 4, 4))
    pygame.draw.rect(s, (30, 50, 30), (cx + 11, inner.bottom - 54, 4, 4))
    for i in range(3):
        sy = 290 - int((t * 20 + i * 12) % 30)
        pygame.draw.circle(s, (230, 230, 240), (310 + i * 4, sy), 6 - i, 0)


def _lolluz(s):
    base_room(s, (24, 26, 44), (30, 32, 54), (40, 38, 60), (34, 32, 52), (60, 56, 90))
    # pannelli fonoassorbenti
    for r in range(3):
        for c in range(3):
            hx = 760 + c * 64 + (r % 2) * 32
            hy = 112 + r * 56
            poly(s, [(hx, hy + 24), (hx + 16, hy), (hx + 48, hy), (hx + 64, hy + 24), (hx + 48, hy + 48), (hx + 16, hy + 48)], (60, 56, 92), w=2)
    window(s, (1090, 100, 150, 150), "veneto", curtain=(110, 40, 90), curtain_cover=0.0)
    sofa(s, 260, 450, 300, (240, 190, 50))
    box(s, (330, 384, 56, 30), (180, 60, 90), w=2, rad=5)
    box(s, (470, 394, 60, 30), (60, 150, 190), w=2, rad=5)
    # tavolino con spritz
    box(s, (606, 420, 100, 12), (90, 60, 44))
    pygame.draw.line(s, INK, (614, 432), (614, 452), 5)
    pygame.draw.line(s, INK, (698, 432), (698, 452), 5)
    ell(s, (640, 394, 26, 28), (250, 140, 40), w=2)
    disc(s, (653, 392), 4, (80, 150, 60), w=0)
    desk(s, 760, 440, top=(60, 56, 80), body=(40, 38, 60))
    mic_stand(s, 800, base=372, boom=True)
    # ring light
    pygame.draw.line(s, INK, (930, 372), (930, 224), 6)
    box(s, (900, 372, 60, 8), (60, 60, 70), w=2)
    box(s, (1190, 336, 40, 36), (36, 36, 50))
    disc(s, (1210, 354), 11, (70, 70, 90))


def _anim_lolluz(s, t):
    neon(s, "JUST CHATTING", (560, 150), 34, (255, 100, 190), t, 1.5)
    neon(s, "BONO", (400, 230), 28, (90, 220, 255), t, 5.0)
    disc(s, (930, 190), 66, (255, 255, 255), w=0)
    disc(s, (930, 190), 66, (240, 230, 255), w=6)
    disc(s, (930, 190), 36, (24, 26, 44), w=0)
    for a in range(0, 360, 30):
        px = 930 + int(math.cos(math.radians(a)) * 52)
        py = 190 + int(math.sin(math.radians(a)) * 52)
        pygame.draw.circle(s, (255, 255, 255), (px, py), 5)
    pygame.draw.circle(s, INK, (930, 190), 66, 3)
    disc(s, (930, 190), 12, (36, 36, 50))
    disc(s, (930, 190), 5, (255, 90, 90), w=0)
    inner = monitor_frame(s, 1000, 262, 170, 100)
    pygame.draw.rect(s, (20, 20, 34), inner)
    for i in range(6):
        ly = inner.bottom - 12 - ((i * 14 + int(t * 24)) % (inner.h - 14))
        pygame.draw.rect(s, [(255, 120, 190), (120, 220, 255), (255, 220, 100)][i % 3], (inner.x + 8, ly, 40 + (i * 13) % 80, 5))



def _shoy(s):
    base_room(s, (18, 16, 24), (24, 22, 34), (56, 56, 64), (48, 48, 56), (70, 70, 84))
    # parete graffiti in mattoni
    for r in range(9):
        for c in range(6):
            bx = 250 + c * 36 + (r % 2) * 18
            by = 110 + r * 22
            pygame.draw.rect(s, (82, 40, 40) if (r + c) % 3 else (96, 48, 44), (bx, by, 34, 20))
    label(s, "SHOY", (340, 180), 36, (255, 220, 60))
    pygame.draw.line(s, (60, 220, 240), (270, 240), (410, 220), 6)
    pygame.draw.line(s, (255, 90, 160), (276, 260), (404, 250), 5)
    window(s, (470, 118, 160, 180), "night")
    # skateboard appeso
    poly(s, [(700, 130), (736, 130), (736, 290), (718, 304), (700, 290)], (60, 160, 230))
    pygame.draw.line(s, (255, 255, 255), (718, 150), (718, 270), 4)
    disc(s, (718, 190), 8, (255, 90, 60))
    # sneakers sulla mensola
    shelf(s, 780, 262, 150, col=(80, 80, 96))
    for k, c in enumerate(((220, 40, 40), (240, 240, 250))):
        poly(s, [(796 + k * 66, 262), (856 + k * 66, 262), (860 + k * 66, 242), (826 + k * 66, 236), (796 + k * 66, 242)], c, w=2)
        pygame.draw.line(s, INK, (800 + k * 66, 252), (850 + k * 66, 252), 3)
    # felpa appesa
    pygame.draw.line(s, INK, (960, 110), (960, 130), 4)
    poly(s, [(930, 130), (990, 130), (1006, 220), (986, 226), (986, 330), (934, 330), (934, 226), (914, 220)], (30, 30, 40))
    ell(s, (942, 120, 36, 26), (24, 24, 34))
    pygame.draw.line(s, (200, 200, 210), (952, 138), (952, 170), 2)
    pygame.draw.line(s, (200, 200, 210), (968, 138), (968, 170), 2)
    # catena
    for i in range(7):
        disc(s, (1050 + i * 9, 150 + int(math.sin(i / 6 * math.pi) * 24)), 4, (230, 200, 70), w=1)
    desk(s, 1010, 250, top=(50, 50, 66), body=(34, 34, 48))
    # letto basso e gatto peluche
    box(s, (280, 396, 330, 56), (40, 36, 60))
    box(s, (280, 376, 330, 30), (90, 60, 140), rad=6)
    box(s, (296, 360, 70, 26), (230, 230, 240), rad=6)
    ell(s, (480, 360, 70, 34), (130, 130, 150))
    poly(s, [(490, 368), (494, 348), (504, 364)], (130, 130, 150))
    poly(s, [(522, 368), (526, 348), (536, 364)], (130, 130, 150))
    disc(s, (505, 376), 3, (255, 220, 60), w=0)
    disc(s, (520, 376), 3, (255, 220, 60), w=0)


def _anim_shoy(s, t):
    neon(s, "TUFF", (640, 320), 54, (200, 90, 255), t, 6.0)
    for i in range(64):
        c = (int(127 + 127 * math.sin(t * 2.4 + i * .2)), 40, int(180 + 70 * math.sin(t * 2.4 + i * .2 + 2)))
        pygame.draw.rect(s, c, (i * 20, WALL_TOP, 20, 5))
        pygame.draw.rect(s, c, (i * 20, 100, 20, 3))
    inner = monitor_frame(s, 1050, 262, 170, 100)
    pygame.draw.rect(s, (16, 14, 26), inner)
    for i in range(9):
        c = [(190, 90, 255), (60, 220, 240), (255, 90, 160)][i % 3]
        pygame.draw.rect(s, c, (inner.x + 8 + (i * 17) % 120, inner.y + 10 + ((i * 11 + int(t * 8)) % 70), 24, 5))
    for i in range(10):
        c = (int(127 + 127 * math.sin(t * 3 + i)), int(127 + 127 * math.sin(t * 3 + i + 2)), 255)
        pygame.draw.rect(s, c, (1040 + i * 18, 354, 14, 6))


def _karl(s):
    base_room(s, (26, 40, 92), (32, 50, 108), (124, 88, 60), (112, 78, 52), (214, 206, 190))
    poster(s, (200, 108, 130, 160), (30, 60, 160))
    poly(s, [(240, 232), (265, 148), (290, 232), (276, 232), (265, 188), (254, 232)], (230, 230, 240), w=2)
    pygame.draw.line(s, (230, 230, 240), (248, 214), (282, 214), 4)
    label(s, "AVENGERS", (265, 128), 16, (255, 255, 255))
    window(s, (210, 296, 170, 130), "etna", curtain=(150, 30, 40), curtain_cover=0.0)
    shield(s, 520, 214, 86)
    flag(s, (650, 112, 140, 90), "sicilia")
    # mensola con Mjolnir e casco Iron Man
    shelf(s, 650, 330, 230, col=(120, 80, 54))
    mjolnir(s, 700, 276, 1.0)
    ironman_helmet(s, 820, 290, 0.9)
    # manichino con costume
    pygame.draw.line(s, INK, (1180, 440), (1180, 300), 6)
    box(s, (1140, 240, 80, 70), (40, 80, 200), rad=8)
    pygame.draw.polygon(s, (240, 240, 250), star_poly(1180, 276, 14))
    pygame.draw.rect(s, (200, 30, 40), (1140, 300, 80, 12))
    ell(s, (1156, 190, 48, 56), (200, 30, 40))
    pygame.draw.line(s, (200, 30, 40), (1140, 250), (1114, 320), 10)
    pygame.draw.line(s, (200, 30, 40), (1220, 250), (1240, 320), 10)
    # spada di gommapiuma
    pygame.draw.line(s, INK, (1100, 440), (1118, 290), 10)
    pygame.draw.line(s, (180, 190, 210), (1100, 440), (1118, 290), 6)
    desk(s, 890, 220, top=(120, 80, 54), body=(90, 60, 42))
    # cannoli
    for i in range(3):
        box(s, (912 + i * 22, 352, 18, 20), (220, 160, 80), w=2, rad=3)
        disc(s, (912 + i * 22 + 4, 362), 4, (250, 245, 230), w=0)
    box(s, (900, 370, 76, 5), (240, 240, 245), w=2)
    plant(s, 400, 452, 60)


def _anim_karl(s, t):
    inner = monitor_frame(s, 1000, 262, 90, 100)
    pygame.draw.rect(s, (20, 24, 40), inner)
    disc(s, (inner.centerx, inner.centery), 32, (200, 30, 40), w=0)
    disc(s, (inner.centerx, inner.centery), 22, (240, 240, 245), w=0)
    disc(s, (inner.centerx, inner.centery), 12, (40, 90, 200), w=0)
    ironman_helmet(s, 820, 290, 0.9)
    glow = int(160 + 90 * math.sin(t * 4))
    for ex in (-1, 1):
        pygame.draw.rect(s, (glow, 255, 255), (820 + ex * 12 - 8, 289, 14, 5))
    pygame.draw.line(s, (255, 240, 120), (700, 252 - 8), (700 + int(math.sin(t * 6) * 4), 244), 2)
    for i in range(3):
        px = 300 + int(math.sin(t * 2 + i) * 6)
        py = 410 - int((t * 22 + i * 14) % 44)
        pygame.draw.circle(s, (255, 150 + i * 30, 50), (px + i * 12, py), 3)


def _jacopo(s):
    base_room(s, (40, 120, 150), (46, 134, 166), (232, 222, 200), (216, 204, 180), (246, 244, 236))
    window(s, (220, 112, 200, 170), "sardegna", curtain=(250, 250, 250), curtain_cover=0.0)
    flag(s, (470, 112, 170, 110), "sardegna")
    # poster nuraghe
    poster(s, (680, 110, 100, 130), (246, 210, 140))
    poly(s, [(700, 220), (712, 160), (748, 160), (760, 220)], (130, 104, 80))
    pygame.draw.rect(s, (40, 30, 30), (722, 190, 14, 30))
    label(s, "NURAGHE", (730, 128), 12, INK, title=False, shadow=False)
    # scaffale giochi
    for sy in (310, 390):
        shelf(s, 270, sy, 330)
        for k in range(13):
            c = [(220, 60, 60), (60, 120, 220), (240, 190, 50), (90, 180, 100), (180, 90, 200)][k % 5]
            pygame.draw.rect(s, c, (284 + k * 23, sy - 44 + (k % 3) * 3, 20, 44 - (k % 3) * 3))
            pygame.draw.rect(s, INK, (284 + k * 23, sy - 44 + (k % 3) * 3, 20, 44 - (k % 3) * 3), 1)
    desk(s, 780, 440, top=(220, 210, 190), body=(170, 158, 140))
    # PC con vetro e RGB
    box(s, (1180, 300, 80, 150), (28, 28, 40))
    box(s, (1190, 312, 60, 122), (14, 16, 28), w=2)
    # microfono + controller + seadas
    mic_stand(s, 790, base=372, boom=True)
    box(s, (1050, 354, 60, 18), (36, 36, 50), rad=6)
    disc(s, (1062, 358), 5, (70, 70, 90), w=0)
    box(s, (1120, 352, 70, 22), (240, 240, 245), w=2, rad=4)
    ell(s, (1130, 340, 40, 20), (240, 190, 80), w=2)
    pygame.draw.line(s, (180, 120, 20), (1136, 350), (1164, 346), 3)
    # tappeto sardo + pouf
    rug(s, 480, 510, 180, 32, [(120, 30, 40), (240, 230, 210), (40, 40, 50), (200, 60, 60)])
    bean_bag(s, 360, 426, (230, 90, 70))
    plant(s, 700, 452, 100)


def _anim_jacopo(s, t):
    inner = monitor_frame(s, 830, 260, 130, 100)
    gradient(s.subsurface(inner), (90, 160, 240), (30, 60, 120))
    pygame.draw.rect(s, (30, 130, 60), (inner.x, inner.bottom - 24, inner.w, 24))
    px = inner.x + 10 + int((t * 38) % (inner.w - 30))
    pygame.draw.rect(s, (255, 90, 60), (px, inner.bottom - 44, 16, 22))
    inner2 = monitor_frame(s, 970, 276, 100, 80)
    pygame.draw.rect(s, (24, 24, 36), inner2)
    for i in range(5):
        pygame.draw.rect(s, [(255, 90, 90), (90, 220, 120), (90, 160, 250)][i % 3], (inner2.x + 8, inner2.y + 8 + i * 12, 20 + (i * 17 + int(t * 20)) % 60, 7))
    for i in range(10):
        c = (int(127 + 127 * math.sin(t * 3 + i * .5)), int(127 + 127 * math.sin(t * 3 + i * .5 + 2)), int(127 + 127 * math.sin(t * 3 + i * .5 + 4)))
        pygame.draw.rect(s, c, (1194 + (i % 2) * 28, 318 + (i // 2) * 22, 20, 10))


def _ruggio(s):
    base_room(s, (38, 44, 60), (44, 52, 70), (44, 44, 50), (38, 38, 44), (80, 88, 110))
    window(s, (210, 112, 200, 170), "roma", curtain=None)
    # poster DMAX
    poster(s, (450, 108, 140, 150), (200, 40, 40))
    label(s, "DMAX", (520, 150), 32, (255, 255, 255))
    label(s, "VOCE DA DOPPIATORE", (520, 200), 12, (255, 235, 150), title=False)
    ell(s, (496, 212, 48, 34), (40, 20, 24))
    # poster circuito ITIS
    poster(s, (620, 108, 130, 100), (20, 90, 70))
    for i in range(5):
        pygame.draw.line(s, (240, 220, 100), (632, 124 + i * 16), (700 + (i % 3) * 14, 124 + i * 16), 2)
        pygame.draw.line(s, (240, 220, 100), (700 + (i % 3) * 14, 124 + i * 16), (700 + (i % 3) * 14, 124 + i * 16 + 10), 2)
        disc(s, (700 + (i % 3) * 14, 124 + i * 16 + 10), 3, (255, 90, 90), w=0)
    label(s, "ITIS", (726, 198), 14, (255, 255, 255))
    # poster bandiera umana
    poster(s, (620, 232, 130, 70), (28, 28, 36))
    pygame.draw.line(s, (200, 200, 210), (640, 240), (640, 296), 4)
    pygame.draw.line(s, (240, 190, 140), (640, 256), (710, 256), 6)
    disc(s, (722, 256), 6, (240, 190, 140), w=0)
    label(s, "CALISTHENICS", (700, 288), 12, (255, 255, 255), title=False, shadow=False)
    # mensola con medaglie e kettlebell
    shelf(s, 450, 332, 180, col=(90, 90, 104))
    for i in range(4):
        pygame.draw.line(s, (255, 215, 0), (464 + i * 22, 296), (470 + i * 22, 318), 2)
        disc(s, (470 + i * 22, 322), 7, (255, 215, 0) if i % 2 == 0 else (200, 205, 215))
    disc(s, (600, 318), 12, (50, 50, 60))
    pygame.draw.arc(s, INK, (590, 296, 20, 20), 0, math.pi, 4)
    desk(s, 800, 300, top=(70, 76, 96), body=(50, 56, 76))
    mic_stand(s, 1050, base=372, boom=True)
    # sbarra per trazioni
    pygame.draw.line(s, INK, (1192, WALL_TOP), (1192, 440), 14)
    pygame.draw.line(s, (170, 176, 190), (1192, WALL_TOP), (1192, 440), 8)
    pygame.draw.line(s, INK, (1090, 176), (1270, 176), 14)
    pygame.draw.line(s, (200, 206, 220), (1090, 176), (1270, 176), 8)
    # parallette, bilanciere e pesi
    for px in (360, 440):
        pygame.draw.line(s, INK, (px, 442), (px, 410), 8)
        pygame.draw.line(s, INK, (px, 410), (px + 54, 410), 8)
    pygame.draw.line(s, INK, (360, 410), (494, 410), 8)
    dumbbell(s, 560, 440, 1.1)
    dumbbell(s, 620, 444, 0.9)
    plant(s, 700, 452, 60)


def _anim_ruggio(s, t):
    inner = monitor_frame(s, 830, 238, 170, 128)
    pygame.draw.rect(s, (30, 190, 150), inner)
    cx, cy = inner.centerx, inner.y + 32
    disc(s, (cx, cy), 26, (250, 250, 245))
    for ex in (-1, 1):
        disc(s, (cx + ex * 11, cy - 4), 7, (30, 30, 40), w=0)
    pygame.draw.arc(s, INK, (cx - 12, cy + 2, 24, 14), math.pi, 2 * math.pi, 3)
    label(s, "EDITLINGO", (cx, inner.y + 76), 16, (255, 255, 255))
    pygame.draw.rect(s, (20, 110, 90), (inner.x + 10, inner.bottom - 20, inner.w - 20, 10))
    pygame.draw.rect(s, (255, 230, 80), (inner.x + 10, inner.bottom - 20, int((inner.w - 20) * (0.35 + 0.3 * (math.sin(t) + 1) / 2)), 10))
    # anelli appesi alla sbarra
    sw = int(math.sin(t * 2) * 6)
    for rx in (1130, 1240):
        pygame.draw.line(s, INK, (rx, 182), (rx + sw, 250), 3)
        pygame.draw.circle(s, (235, 235, 240), (rx + sw, 256), 12, 4)
        pygame.draw.circle(s, INK, (rx + sw, 256), 12, 1)


def _manuel(s):
    base_room(s, (96, 160, 230), (104, 170, 238), (92, 156, 96), (84, 146, 88), (250, 244, 224))
    for i in range(14):
        pygame.draw.polygon(s, (255, 235, 120), star_poly(120 + (i * 83) % 1100, 110 + (i * 61) % 230, 9))
    window(s, (230, 120, 200, 170), "rieti", curtain=(250, 140, 150), curtain_cover=0.0)
    # bottone d'argento YouTube
    box(s, (470, 112, 150, 112), (232, 232, 242))
    poly(s, [(530, 134), (530, 196), (584, 165)], (220, 40, 40))
    label(s, "REACTION!", (545, 242), 16, (255, 235, 90))
    poster(s, (680, 116, 110, 100), (255, 240, 130))
    label(s, "BEST", (735, 150), 18, (220, 60, 60))
    label(s, "SERVER!", (735, 180), 18, (60, 90, 200))
    # TV con consolle
    box(s, (820, 300, 200, 70), (60, 44, 36))
    box(s, (824, 150, 190, 130), (28, 30, 40), rad=6)
    # mensola giocattoli
    shelf(s, 470, 332, 190, col=(250, 210, 90))
    for k in range(5):
        box(s, (484 + k * 32, 308, 28, 24), [(230, 60, 60), (240, 200, 40), (60, 150, 220), (70, 180, 100), (180, 90, 200)][k], w=2)
        pygame.draw.rect(s, (255, 255, 255), (490 + k * 32, 303, 6, 6))
        pygame.draw.rect(s, (255, 255, 255), (506 + k * 32, 303, 6, 6))
    # dinosauro di peluche
    ell(s, (1090, 380, 100, 66), (80, 190, 110))
    ell(s, (1160, 346, 52, 46), (80, 190, 110))
    disc(s, (1190, 360), 4, INK, w=0)
    for dx in (1100, 1124, 1148):
        poly(s, [(dx, 382), (dx + 8, 366), (dx + 16, 382)], (240, 180, 60), w=2)
    # letto
    box(s, (250, 396, 260, 56), (110, 80, 56))
    box(s, (250, 366, 260, 48), (60, 100, 220), rad=6)
    for k in range(5):
        pygame.draw.polygon(s, (255, 235, 120), star_poly(280 + k * 48, 392, 9))
    box(s, (262, 350, 70, 28), (250, 250, 255), rad=6)
    plant(s, 600, 452, 80)
    rug(s, 700, 508, 220, 32, [(250, 190, 50), (230, 80, 90), (90, 170, 230)])


def _anim_manuel(s, t):
    inner = pygame.Rect(830, 156, 178, 118)
    pygame.draw.rect(s, (54, 58, 112), inner)
    for r in range(3):
        for c in range(4):
            col = (88, 101, 242) if (r + c) % 2 else (68, 80, 210)
            speak = (int(t * 2) % 12) == (r * 4 + c)
            pygame.draw.rect(s, col, (inner.x + 6 + c * 43, inner.y + 6 + r * 36, 40, 32))
            if speak:
                pygame.draw.rect(s, (35, 200, 100), (inner.x + 6 + c * 43, inner.y + 6 + r * 36, 40, 32), 3)
    label(s, "DISCORD", (inner.centerx, inner.bottom + 12), 12, (255, 255, 255), title=False)


def _predappio_gate(s):
    gradient(s.subsurface(pygame.Rect(0, WALL_TOP, W, FLOOR_Y - WALL_TOP)), (16, 14, 44), (110, 40, 70))
    pygame.draw.rect(s, (34, 30, 40), (0, FLOOR_Y, W, H - FLOOR_Y))
    for i in range(30):
        pygame.draw.rect(s, (255, 255, 230), ((i * 97) % W, WALL_TOP + (i * 41) % 150, 2, 2))
    disc(s, (1100, 140), 36, (240, 236, 220), w=0)
    disc(s, (1086, 130), 6, (210, 206, 190), w=0)
    poly(s, [(0, 360), (200, 290), (380, 340), (560, 280), (760, 340), (980, 290), (1280, 350), (1280, 440), (0, 440)], (30, 24, 46), w=0)
    # castello
    pygame.draw.rect(s, (66, 54, 80), (300, 180, 680, 260))
    for tx in (260, 520, 760, 960):
        pygame.draw.rect(s, (84, 70, 100), (tx, 120, 70, 320))
        poly(s, [(tx - 10, 122), (tx + 35, 60), (tx + 80, 122)], (130, 40, 60))
        pygame.draw.rect(s, (255, 210, 100), (tx + 28, 170, 14, 22))
        pygame.draw.rect(s, INK, (tx, 120, 70, 320), 3)
    for cx in range(300, 980, 34):
        pygame.draw.rect(s, (66, 54, 80), (cx, 166, 22, 18))
    pygame.draw.rect(s, INK, (300, 180, 680, 260), 3)
    # portone
    pygame.draw.rect(s, (24, 18, 30), (560, 270, 160, 170))
    pygame.draw.ellipse(s, (24, 18, 30), (560, 230, 160, 90))
    pygame.draw.rect(s, (90, 60, 40), (568, 280, 144, 160))
    for gx in range(580, 712, 22):
        pygame.draw.line(s, INK, (gx, 280), (gx, 440), 3)
    pygame.draw.line(s, INK, (568, 340), (712, 340), 3)
    pygame.draw.line(s, INK, (568, 400), (712, 400), 3)
    disc(s, (640, 360), 12, (200, 170, 60))
    pygame.draw.rect(s, INK, (560, 270, 160, 170), 4)
    # stendardi rossi
    for bx in (380, 860):
        poly(s, [(bx, 200), (bx + 50, 200), (bx + 50, 300), (bx + 25, 280), (bx, 300)], (150, 30, 50))
    # pavimento acciottolato
    for r in range(0, 280, 22):
        for c in range(0, W, 60):
            pygame.draw.ellipse(s, (58, 54, 70), (c + (r // 22 % 2) * 30, FLOOR_Y + r, 54, 18))
            pygame.draw.ellipse(s, INK, (c + (r // 22 % 2) * 30, FLOOR_Y + r, 54, 18), 1)
    pygame.draw.line(s, INK, (0, FLOOR_Y), (W, FLOOR_Y), 3)


def _anim_predappio_gate(s, t):
    for tx in (500, 780):
        fl = int(4 * math.sin(t * 11 + tx))
        pygame.draw.line(s, INK, (tx, 360), (tx, 440), 6)
        poly(s, [(tx - 10, 360 + fl), (tx + 10, 360 + fl), (tx, 330 + fl)], (255, 150, 40), w=0)
        poly(s, [(tx - 5, 358), (tx + 5, 358), (tx, 342 + fl)], (255, 230, 100), w=0)
    fog = pygame.Surface((W, 90), pygame.SRCALPHA)
    for i in range(7):
        fx = int((t * 26 + i * 220) % (W + 200)) - 100
        pygame.draw.ellipse(fog, (210, 200, 230, 40), (fx, 20 + (i % 3) * 18, 280, 50))
    s.blit(fog, (0, 410))


# chiave -> (builder, animator, door?)
ROOMS = {
    "manueltrack": (_manueltrack, _anim_manueltrack),
    "sandy": (_sandy, _anim_sandy),
    "leo": (_leo, _anim_leo),
    "nadir": (_nadir, _anim_nadir),
    "nova": (_nova, _anim_nova),
    "fabeeo": (_fabeeo, _anim_fabeeo),
    "lolluz": (_lolluz, _anim_lolluz),
    "shoy": (_shoy, _anim_shoy),
    "karl": (_karl, _anim_karl),
    "jacopo": (_jacopo, _anim_jacopo),
    "ruggio": (_ruggio, _anim_ruggio),
    "manuel": (_manuel, _anim_manuel),
    "predappio_gate": (_predappio_gate, _anim_predappio_gate),
}

_CACHE: dict[str, pygame.Surface] = {}


def build_room(key: str) -> pygame.Surface:
    if key not in _CACHE:
        surf = pygame.Surface((W, H))
        ROOMS[key][0](surf)
        _CACHE[key] = surf
    return _CACHE[key]


def animate_room(surface: pygame.Surface, key: str, t: float) -> None:
    ROOMS[key][1](surface, t)
