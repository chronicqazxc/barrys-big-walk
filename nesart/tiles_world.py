# Proposed per-world background tiles.  Each world style returns a dict  name -> (16x16 grid, palette 0..3).
# Light comes from the upper left everywhere: top/left edges get the light colour, bottom/right the dark one.
# Foreground (solid) art is darker, more saturated and outlined; background art is pale, close to the sky, never
# outlined, so Barry and the enemies always read in front of it.
from paint import Canvas, g16, rnd, h32
import tiles_common as TC


def remap(g, m):
    return [[m.get(v, v) for v in row] for row in g]


# ================================================================== generic terrain painters
def soil(seed=1, dark_top=4, style='soil'):
    """ground fill: 1 dark, 2 mid, 3 light.  Seamless 16x16."""
    c = Canvas(16, 16, 2)
    if style == 'soil':
        pebbles = [(2, 5), (9, 2), (11, 10), (4, 12)]
        for k, (x, y) in enumerate(pebbles):
            x = (x + seed * 5) % 13; y = (y + seed * 3) % 12 + 2
            if k % 2 == 0:
                c.rect(x, y, x + 2, y + 1, 3); c.px(x + 2, y + 1, 1); c.rect(x, y + 2, x + 2, y + 2, 1); c.px(x + 3, y + 1, 1)
            else:
                c.rect(x, y, x + 1, y, 1); c.px(x + 2, y + 1, 1)
        for (x, y) in ((7, 7), (14, 4), (1, 15)):
            c.px((x + seed * 7) % 16, (y + seed) % 16, 1)
    elif style == 'sand':
        c.rect(0, 0, 15, 15, 3)
        for y in range(16):
            for x in range(16):
                if (x + 2 * y + seed) % 9 == 0 and y % 4 == 1:
                    c.px(x, y, 2); c.px((x + 1) % 16, y, 2)
        for (x, y) in ((4, 7), (12, 12)):
            c.px(x, y, 1)
    elif style == 'snow':
        c.rect(0, 0, 15, 15, 2)
        for y in range(16):
            for x in range(16):
                if (x * 3 + y * 5 + seed) % 17 == 0:
                    c.px(x, y, 3)
                if (x * 7 + y * 3 + seed) % 29 == 0:
                    c.px(x, y, 1)
    for y in range(dark_top):
        for x in range(16):
            if y == 0 or (y < 3 and (x + y * 3 + seed) % (y + 2) == 0):
                c.px(x, y, 1)
    return c.grid()


def grass_top(seed=0, tall=True):
    """grass lip: rows 0-3 blades (transparent gaps), 4-9 green body, 10-15 dark soil (colour 1) so it joins the
    soil fill below, which also uses colour 1 as its darkest.  1 dark, 2 green, 3 light green."""
    c = Canvas(16, 16)
    c.rect(0, 4, 15, 15, 2)
    for x in range(16):
        r = h32(x, 0, seed) % 7
        top = (1 if r == 0 else 2 if r in (1, 2) else 3 if r == 3 else 4) if tall else 4
        for y in range(top, 4):
            c.px(x, y, 3 if y == top or x % 2 == 0 else 2)
    for x in range(16):
        c.px(x, 4, 3)
        if x % 3 != 1:
            c.px(x, 5, 3)
        if (x + seed) % 4 == 0:
            c.px(x, 6, 3)
    # darker strokes inside the turf
    for (x, y) in ((2, 7), (7, 8), (12, 7), (5, 6), (10, 8), (14, 8)):
        c.px((x + seed * 5) % 16, y, 1)
    # scalloped underside
    for x in range(16):
        d = (2, 1, 1, 2, 3, 3, 2, 1)[x % 8]
        for y in range(8 + d, 16):
            c.px(x, y, 1)
    for x in range(16):
        if (x + seed) % 5 == 2:
            c.px(x, 11 + (x % 2), 2)      # roots
    return c.grid()


def snow_top(seed=0):
    """snow lip: white cap (3), blue shade (2), dark (1) soil-ice below"""
    c = Canvas(16, 16, 1)
    for x in range(16):
        d = (0, 0, 1, 1, 0, 0, 0, 1)[(x + seed) % 8]
        c.rect(x, 2 + d, x, 9 + (x % 3 == 0), 3)
        c.px(x, 10 + (x % 3 == 0) + (x % 5 == 0), 2)
    c.rect(0, 0, 15, 1, 0)
    for x in range(16):
        d = (0, 0, 1, 1, 0, 0, 0, 1)[(x + seed) % 8]
        for y in range(0, 2 + d):
            c.px(x, y, 0)
    for x in range(1, 16, 4):
        c.px(x, 6, 2); c.px(x + 1, 6, 2)
    for y in range(11, 16):
        for x in range(16):
            if (x * 5 + y * 3 + seed) % 13 == 0:
                c.px(x, y, 2)
    return c.grid()


def sand_top(seed=0):
    c = Canvas(16, 16, 3)
    for x in range(16):
        top = 1 + (h32(x // 3, 2, seed) % 2)
        for y in range(top):
            c.px(x, y, 0)
        c.px(x, top, 2) if x % 5 == 0 else None
    for y in range(4, 16):
        for x in range(16):
            if rnd(x, y, seed + 9) < 0.08:
                c.px(x, y, 2)
    c.px(5, 9, 1); c.px(12, 13, 1)
    return c.grid()


def cobble(seed=0, top=False):
    """paved street / stone floor: 1 mortar, 2 stone, 3 highlight"""
    c = Canvas(16, 16, 1)
    stones = [(0, 0, 7, 4), (8, 0, 15, 4), (-4, 5, 4, 10), (5, 5, 11, 10), (12, 5, 19, 10), (0, 11, 7, 15), (8, 11, 15, 15)]
    for (x0, y0, x1, y1) in stones:
        c.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, 2)
        c.line([(x0 + 1, y0 + 1), (x1 - 1, y0 + 1)], 3)
        c.px(x0 + 1, y0 + 2, 3)
    if top:
        c.rect(0, 0, 15, 0, 3)
    return c.grid()


def bricks(rows_=4, light=3, top_hi=True, seed=0):
    """beveled bricks: 1 mortar/shadow, 2 face, 3 light"""
    c = Canvas(16, 16, 1)
    h = 16 // rows_
    for j in range(rows_):
        off = 0 if j % 2 == 0 else 4
        for k in range(-1, 3):
            x0 = k * 8 + off
            y0 = j * h
            c.rect(x0, y0, x0 + 6, y0 + h - 2, 2)
            c.line([(x0, y0), (x0 + 6, y0)], light)
            c.line([(x0, y0), (x0, y0 + h - 2)], light)
    return c.grid()


def block(style='stone', seed=0):
    """a solid 16x16 block with a strong bevel: 1 shadow, 2 face, 3 light"""
    c = Canvas(16, 16, 2)
    if style == 'stone':
        c.rect(0, 0, 15, 0, 3); c.rect(0, 0, 0, 15, 3); c.rect(1, 1, 14, 1, 3); c.rect(1, 1, 1, 14, 3)
        c.rect(0, 15, 15, 15, 1); c.rect(15, 0, 15, 15, 1); c.rect(2, 14, 15, 14, 1); c.rect(14, 2, 14, 15, 1)
        c.px(6, 6, 1); c.px(7, 6, 1); c.px(6, 5, 3); c.px(10, 9, 1); c.px(9, 9, 3); c.px(5, 11, 1)
    elif style == 'crate':
        c.rect(0, 0, 15, 15, 1)
        c.rect(1, 1, 14, 14, 2)
        for y in (5, 10):
            c.line([(1, y), (14, y)], 1)
        c.line([(2, 13), (13, 2)], 1); c.line([(3, 13), (13, 3)], 3)
        c.rect(1, 1, 14, 1, 3); c.rect(1, 1, 1, 14, 3)
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            c.px(x, y, 1)
    elif style == 'ice':
        c.rect(0, 0, 15, 15, 2)
        c.line([(0, 0), (15, 0)], 3); c.line([(0, 0), (0, 15)], 3)
        c.line([(3, 3), (7, 3)], 3); c.line([(3, 3), (3, 6)], 3)
        c.line([(15, 1), (15, 15)], 1); c.line([(1, 15), (15, 15)], 1)
        c.line([(9, 12), (12, 9)], 3)
    elif style == 'sandstone':
        c.rect(0, 0, 15, 15, 2)
        c.rect(0, 0, 15, 1, 3); c.rect(0, 0, 0, 15, 3)
        c.rect(0, 7, 15, 7, 1); c.rect(0, 8, 15, 8, 3)
        c.rect(15, 0, 15, 15, 1); c.rect(0, 15, 15, 15, 1); c.rect(7, 0, 7, 7, 1); c.rect(3, 8, 3, 15, 1)
    return c.grid()


def plank_ledge(kind='M', moss=False):
    """a wooden ledge on row 0-8 (same height as the game's LOG): 1 dark, 2 wood, 3 light"""
    c = Canvas(16, 16)
    c.rect(0, 0, 15, 8, 2)
    c.rect(0, 0, 15, 1, 3)
    c.rect(0, 8, 15, 8, 1)
    c.line([(0, 5), (15, 5)], 1)
    for x in (3, 11):
        c.px(x, 3, 1); c.px(x + 1, 6, 1)
    if moss:
        for x in range(16):
            if (x * 7) % 5 < 3:
                c.px(x, 0, 1 if False else 3)
    if kind in ('L', '1'):
        c.rect(0, 0, 1, 8, 0); c.px(2, 0, 0); c.px(2, 8, 0)
        c.line([(2, 1), (2, 7)], 1); c.px(3, 1, 3)
        c.ellipse((1, 1, 6, 7), 1); c.ellipse((2, 2, 5, 6), 3); c.px(3, 4, 2); c.px(4, 4, 1)
    if kind in ('R', '1'):
        c.rect(14, 0, 15, 8, 0); c.px(13, 0, 0); c.px(13, 8, 0)
        c.line([(13, 1), (13, 7)], 1)
    return c.grid()


def trunk(part='C'):
    """tree trunk under a ledge: C = 8 px centred, L = right half of the metatile (left of an even ledge pair),
    R = left half.  1 dark, 2 bark, 3 light"""
    c = Canvas(16, 16)
    x0 = {'C': 4, 'L': 12, 'R': 0}[part]
    c.rect(x0, 0, x0 + 7, 15, 2)
    c.line([(x0, 0), (x0, 15)], 1 if part != 'R' else 2)
    c.line([(x0 + 7, 0), (x0 + 7, 15)], 1)
    c.line([(x0 + 1, 0), (x0 + 1, 15)], 3)
    for y in (3, 9, 13):
        c.px(x0 + 4, y, 1); c.px(x0 + 5, y + 1, 1)
    if part == 'L':
        c.line([(15, 0), (15, 15)], 2); c.line([(12, 0), (12, 15)], 1); c.line([(13, 0), (13, 15)], 3)
    if part == 'R':
        c.line([(0, 0), (0, 15)], 2); c.line([(7, 0), (7, 15)], 1)
    return c.grid()


def stump(top):
    c = Canvas(16, 16)
    c.rect(1, 0, 14, 15, 2)
    c.line([(1, 0), (1, 15)], 3); c.line([(14, 0), (14, 15)], 1); c.line([(13, 0), (13, 15)], 1)
    for x in (5, 9):
        c.line([(x, 0 if not top else 6), (x, 15)], 1)
    if top:
        c.rect(0, 0, 15, 15, 0)
        c.rect(1, 4, 14, 15, 2); c.line([(1, 4), (1, 15)], 3); c.line([(14, 4), (14, 15)], 1)
        c.line([(13, 4), (13, 15)], 1); c.line([(5, 8), (5, 15)], 1); c.line([(9, 8), (9, 15)], 1)
        c.ellipse((0, 0, 15, 7), 3, outline=1)
        c.ellipse((4, 2, 11, 5), 2); c.ellipse((6, 3, 9, 4), 3)
    return c.grid()


def water(top, seed=0, foam=True):
    """1 deep, 2 water, 3 highlight/foam"""
    c = Canvas(16, 16, 2)
    if top:
        c.rect(0, 0, 15, 3, 0)
        for x in range(16):
            y = 4 + (1 if (x // 4) % 2 else 0)
            c.rect(x, 0, x, y - 1, 0)
            c.px(x, y, 3 if foam else 2)
        c.line([(2, 7), (6, 7)], 3); c.line([(10, 9), (13, 9)], 3)
    for (x, y, w) in ((1, 11, 4), (9, 13, 3), (5, 2 if not top else 12, 3), (12, 6, 3)):
        c.line([(x, y), (x + w, y)], 1 if not top or y > 8 else 3)
    if not top:
        c.line([(3, 8), (6, 8)], 3)
    return c.grid()


def thorns():
    c = Canvas(16, 16)
    c.rect(0, 9, 15, 15, 1)
    for x0 in (0, 4, 8, 12):
        c.poly([(x0, 10), (x0 + 1, 1), (x0 + 2, 1), (x0 + 3, 10)], 2)
        c.line([(x0 + 1, 2), (x0 + 1, 9)], 3)
    for x in range(16):
        c.px(x, 10, 2 if x % 4 else 1)
        if x % 3 == 0:
            c.px(x, 12, 2)
    return c.grid()


def embers(top):
    """glowing coals: 1 dark, 2 hot, 3 bright"""
    c = Canvas(16, 16, 2)
    if top:
        crest = [4, 3, 2, 2, 3, 4, 5, 5, 4, 3, 2, 3, 4, 5, 5, 4]
        for x in range(16):
            c.rect(x, 0, x, crest[x] - 1, 0)
            c.px(x, crest[x], 3)
            c.px(x, crest[x] + 1, 3 if x % 3 else 2)
        for (x, y) in ((3, 9), (10, 11), (6, 13)):
            c.ellipse((x - 2, y - 1, x + 2, y + 1), 3)
    else:
        for (x, y) in ((4, 4), (11, 8), (5, 12), (13, 14)):
            c.ellipse((x - 3, y - 2, x + 3, y + 2), 1)
            c.px(x - 1, y - 1, 2)
        for (x, y) in ((8, 2), (1, 8), (9, 13)):
            c.px(x, y, 3); c.px(x + 1, y, 3)
    return c.grid()


def tube():
    """firework tube (solid): 1 dark, 2 paper, 3 light, item-like stripes"""
    c = Canvas(16, 16)
    c.rect(2, 0, 13, 15, 2)
    c.line([(2, 0), (2, 15)], 1); c.line([(13, 0), (13, 15)], 1); c.line([(3, 0), (3, 15)], 3)
    for y in (2, 7, 12):
        c.line([(3, y), (12, y + 2)], 1)
    c.rect(1, 0, 14, 1, 1); c.rect(2, 0, 13, 0, 3)
    return c.grid()


# ================================================================== sky / background pieces (no outline, pale)
def cloud_piece(w=3, h=2, seed=0):
    """cloud: 2 = white body, 3 = shade (world colour); returns a Canvas w x h metatiles"""
    c = Canvas(w * 16, h * 16)
    W, H = w * 16, h * 16
    blobs = [(0.18, 0.62, 0.17), (0.40, 0.45, 0.24), (0.66, 0.52, 0.20), (0.84, 0.66, 0.14)]
    for bx, by, r in blobs:
        cx, cy, rr = bx * W, by * H, r * W
        c.ellipse((cx - rr, cy - rr * 0.8, cx + rr, cy + rr * 0.8), 2)
    c.rect(int(W * 0.08), int(H * 0.62), int(W * 0.94), int(H * 0.80), 2)
    g = c.grid()
    for y in range(H):
        for x in range(W):
            if g[y][x] == 2 and (y + 1 >= H or g[y + 1][x] == 0 or y > H * 0.70):
                c.px(x, y, 3)
    return c


def hills_band(w=8, h=2, seed=0, rim=True):
    """far rolling hills with round tree clumps (3 body, 2 lit rim on the upper left); seamless over w metatiles"""
    c = Canvas(w * 16, h * 16)
    W, H = w * 16, h * 16
    hills = [(0.15, 0.42, 0.34), (0.55, 0.30, 0.40), (0.92, 0.48, 0.30), (1.15, 0.42, 0.34), (-0.45, 0.30, 0.40)]
    for (hx, hy, hr) in hills:
        cx, cy, rx = hx * W, hy * H, hr * W
        c.ellipse((cx - rx, cy, cx + rx, cy + rx * 1.4), 3)
    for (tx, ty, tr) in ((0.36, 0.30, 5), (0.42, 0.26, 6), (0.74, 0.36, 5), (0.80, 0.40, 4)):
        cx, cy = tx * W, ty * H
        c.ellipse((cx - tr, cy - tr, cx + tr, cy + tr), 3)
    c.rect(0, int(H * 0.75), W - 1, H - 1, 3)
    if rim:
        g = c.grid()
        for y in range(H):
            for x in range(W):
                if g[y][x] == 3 and (y == 0 or g[y - 1][x] == 0):
                    c.px(x, y, 2)
                    if x > 0 and g[y][x - 1] == 0:
                        c.px(x, y + 1, 2)
    return c


def tree_piece(kind='round'):
    """a mid-ground tree 2 metatiles wide x 3 high: 1 dark, 2 leaf, 3 light (light from the upper left)"""
    c = Canvas(32, 48)
    if kind == 'round':
        c.rect(13, 26, 18, 47, 1)
        c.line([(14, 30), (14, 47)], 2)
        for (x, y, r) in ((16, 14, 13), (8, 20, 8), (24, 20, 8), (16, 24, 10)):
            c.ellipse((x - r, y - r, x + r, y + r), 2)
        g = c.grid()
        for y in range(48):
            for x in range(32):
                if g[y][x] == 2:
                    d = ((x - 10) ** 2 + (y - 8) ** 2) ** 0.5
                    if d < 9 and (x + y) % 3 != 0:
                        c.px(x, y, 3)
                    elif (x - 20) ** 2 + (y - 26) ** 2 < 70 or (x > 22 and y > 18 and (x + y) % 2):
                        c.px(x, y, 1)
        c.outline(1, 0)
        c.rect(13, 34, 18, 47, 1); c.line([(15, 34), (15, 47)], 2)
    elif kind == 'pine':
        c.rect(14, 38, 17, 47, 1)
        for i, (top, bot, half) in enumerate(((0, 16, 8), (8, 28, 12), (18, 40, 15))):
            c.poly([(16, top), (16 + half, bot), (16 - half, bot)], 2)
        g = c.grid()
        for y in range(48):
            for x in range(32):
                if g[y][x] == 2 and x < 16 and (x + y) % 3 == 0:
                    c.px(x, y, 3)
                if g[y][x] == 2 and x > 18 and (x + y) % 2 == 0:
                    c.px(x, y, 1)
    return c


def bush_piece():
    c = Canvas(32, 16)
    for (x, y, r) in ((8, 11, 7), (16, 8, 8), (25, 11, 6)):
        c.ellipse((x - r, y - r, x + r, y + r + 4), 2)
    g = c.grid()
    for y in range(16):
        for x in range(32):
            if g[y][x] == 2:
                if (x - 12) ** 2 + (y - 4) ** 2 < 30 and (x + y) % 2 == 0:
                    c.px(x, y, 3)
                elif y > 11 or (x > 24 and (x + y) % 2):
                    c.px(x, y, 1)
    c.outline(1, 0)
    for x in range(32):
        if c.get(x, 15):
            c.px(x, 15, 1)
    return c


def fence_piece():
    c = Canvas(16, 16)
    for x0 in (1, 9):
        c.poly([(x0, 4), (x0 + 2, 2), (x0 + 4, 4), (x0 + 4, 15), (x0, 15)], 2)
        c.line([(x0, 4), (x0, 15)], 3); c.line([(x0 + 4, 4), (x0 + 4, 15)], 1)
    for y in (6, 11):
        c.rect(0, y, 15, y + 1, 2); c.line([(0, y), (15, y)], 3); c.line([(0, y + 2), (15, y + 2)], 1)
    return c.grid()


def lamp_piece():
    """park lamp post 1 wide x 3 high (terrain palette)"""
    c = Canvas(16, 48)
    c.rect(7, 10, 8, 47, 1)
    c.line([(7, 12), (7, 47)], 2)
    c.rect(5, 44, 10, 47, 1)
    c.poly([(4, 3), (11, 3), (12, 9), (3, 9)], 3)
    c.rect(3, 9, 12, 10, 1); c.rect(5, 1, 10, 2, 1); c.px(7, 0, 1); c.px(8, 0, 1)
    c.line([(4, 3), (3, 9)], 1); c.line([(11, 3), (12, 9)], 1)
    return c


def bench_piece():
    c = Canvas(32, 16)
    c.rect(2, 4, 29, 5, 2); c.line([(2, 4), (29, 4)], 3)
    c.rect(2, 8, 29, 9, 2); c.line([(2, 8), (29, 8)], 3); c.line([(2, 10), (29, 10)], 1)
    for x in (4, 26):
        c.rect(x, 6, x + 1, 15, 1)
    c.rect(4, 6, 5, 7, 1); c.rect(26, 6, 27, 7, 1)
    return c


def stars_tile(seed):
    c = Canvas(16, 16)
    x, y = 2 + h32(seed, 1) % 11, 2 + h32(seed, 2) % 11
    c.px(x, y, 2)
    if seed % 3 == 0:
        c.px(x - 1, y, 3); c.px(x + 1, y, 3); c.px(x, y - 1, 3); c.px(x, y + 1, 3)
    x2, y2 = h32(seed, 3) % 16, h32(seed, 4) % 16
    c.px(x2, y2, 3)
    return c.grid()


def moon_piece(full=True):
    c = Canvas(32, 32)
    c.ellipse((4, 4, 27, 27), 3)
    c.ellipse((6, 5, 25, 24), 2)
    if not full:
        c.ellipse((12, 1, 33, 22), 0)
    for (x, y, r) in ((12, 12, 2), (18, 17, 3), (11, 19, 1)):
        c.ellipse((x - r, y - r, x + r, y + r), 3)
    return c
