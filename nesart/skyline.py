# Lantern-street town skyline (worlds 3-1..3-3), planned per map instead of a repeated band.
#   * Never behind a logic cell (carrot, box, hidden box, ember, thorn, plug, bell, burrow): those metatile ids are
#     shared by every cell, so their background must stay plain sky.  Buildings are kept lower than such cells
#     (or the column becomes an alley); an eaten carrot then leaves sky, not a hole in a house.
#   * Other foreground cells (lanterns, awnings, poles, fences) are composited over the skyline in their own
#     palette.  The skyline is mostly black (colour 1 in every TEMPLE palette, bg0 colour 1 is $0F for this);
#     its greys fall back to black and its warm windows to the palette's warm colour in those cells.
#   * Variety: buildings 1-4 columns wide, three roof styles, three heights, alleys, five window layouts,
#     a far row with four top shapes, and up to two pagodas per map.  Nothing repeats on a short period.
# Colour space of the art: 0 sky, 1 black, 2 dark grey (far), 3 light grey (far windows, ridges), 4 warm window.
from paint import Canvas, h32

LOGIC_RAW = ('BONE', 'BOXB', 'BOXT', 'USED', 'HIDDEN', 'HIDGOLD', 'BURROW', 'EMBER', 'EMBERD', 'THORN', 'PLUG',
             'BELL')
GROUND_RAW = ('GRASS', 'DIRT', 'STONE')


def plan(out, norm, W, seed):
    """writes 'TS|far|near|obj' names into out (obj = the foreground cell it sits behind, or '')"""
    H = 13
    # per column: lowest logic row, lowest free row above the ground, foreground objects (row -> name)
    lmax = [-1] * W
    bottom = [12] * W
    objs = [dict() for _ in range(W)]
    for c in range(W):
        for r in range(H):
            n = norm[r][c]
            if n in LOGIC_RAW:
                lmax[c] = max(lmax[c], r)
        r = H - 1                                       # the street: ground connected to the bottom row
        if norm[r][c] in GROUND_RAW:
            while r > 0 and norm[r - 1][c] in GROUND_RAW:
                r -= 1
            bottom[c] = r - 1
        for r in range(H):
            o = out[r][c]
            if o != 'SKY' and norm[r][c] not in LOGIC_RAW and norm[r][c] not in GROUND_RAW:
                objs[c][r] = o
    # landmark pagodas: 2 columns, top at row 3, nothing in the way from row 3 down
    pag = {}
    want = [W // 3, (2 * W) // 3] if W >= 60 else [W // 2]
    for target in want:
        for d in range(0, 24):
            for c0 in (target + d, target - d):
                if not (2 <= c0 < W - 3) or any(c in pag for c in range(c0 - 2, c0 + 4)):
                    continue
                cols = (c0, c0 + 1)
                if all(lmax[c] < 3 and not any(r >= 3 for r in objs[c]) and bottom[c] == bottom[c0] and bottom[c] >= 9 for c in cols):
                    for k, c in enumerate(cols):
                        pag[c] = (k, 3, bottom[c0])
                    break
            else:
                continue
            break
    # near buildings
    near_top = [None] * W
    style = [None] * W            # (roof style, position L/M/R/S, building id)
    c = 0
    bid = 0
    while c < W:
        if c in pag:
            c += 1
            continue
        hsh = h32(c, 5, seed)
        gap = (0, 0, 0, 1, 1, 2)[hsh % 6] if c else 0
        c += gap
        w = 1 + h32(c, 9, seed) % 4
        cols = []
        for k in range(w):
            cc = c + k
            if cc >= W or cc in pag:
                break
            cols.append(cc)
        if not cols:
            c += 1
            continue
        base = (7, 8, 9, 8, 9)[h32(c, 13, seed) % 5]
        top = max([base] + [lmax[cc] + 1 for cc in cols])
        ok = [cc for cc in cols if top <= min(bottom[cc], 10) and top <= bottom[cc]]
        # split at columns that cannot hold the building (alley there)
        run = []
        for cc in cols:
            if cc in ok and (not run or run[-1] == cc - 1):
                run.append(cc)
            elif cc in ok:
                break
            else:
                if run:
                    break
        if run:
            rs = ('g', 'h', 'f', 'g', 'h')[h32(c, 17, seed) % 5]
            for k, cc in enumerate(run):
                pos = 'S' if len(run) == 1 else 'L' if k == 0 else 'R' if k == len(run) - 1 else 'M'
                near_top[cc] = top
                style[cc] = (rs, pos, bid)
            bid += 1
            c = run[-1] + 1
        else:
            c = cols[-1] + 1
    # far row
    far_top = [None] * W
    c = 0
    while c < W:
        w = 1 + h32(c, 21, seed) % 3
        base = (5, 6, 6, 7)[h32(c, 23, seed) % 4]
        shape = h32(c, 29, seed) % 4
        for cc in range(c, min(W, c + w)):
            t = max(base, lmax[cc] + 1)
            if cc in pag:
                t = 99
            if near_top[cc] is not None and t >= near_top[cc]:
                t = 99
            if t > bottom[cc]:
                t = 99
            far_top[cc] = (t, shape) if t < 99 else None
        c += w
    # write cells
    for c in range(W):
        for r in range(H):
            if r > bottom[c] and bottom[c] < 12:
                break
            o = out[r][c]
            if norm[r][c] in LOGIC_RAW or norm[r][c] in GROUND_RAW:
                continue
            if o != 'SKY' and r not in objs[c]:
                continue
            far = ''
            if far_top[c] is not None:
                ft, shape = far_top[c]
                if r == ft:
                    far = 'T%d' % shape
                elif r > ft:
                    far = 'F%d' % (h32(c, r, seed + 3) % 3)
            near = ''
            if c in pag:
                k, pt, pb = pag[c]
                if r >= pt:
                    near = 'G%d.%d.%d' % (pb - pt + 1, r - pt, k)
            elif near_top[c] is not None:
                nt = near_top[c]
                rs, pos, b = style[c]
                if r == nt:
                    near = 'R%s%s' % (rs, pos)
                    if far:
                        far = 'P'                  # plain far behind roofs (fewer tile combinations)
                elif r > nt:
                    bot = r == bottom[c]
                    pat = 'abcda'[h32(b, r, seed + 7) % 5]
                    if bot and h32(b, 3, seed) % 3 == 0 and pos in ('M', 'S'):
                        pat = 'e'
                    near = 'W' + pat
                    far = ''
            if not far and not near:
                continue
            obj = '' if o == 'SKY' else o
            if obj:                                     # fewer combinations behind foreground cells (tile budget)
                if far.startswith('F'):
                    far = 'P'
                if near.startswith('W'):
                    near = 'Wc'
            out[r][c] = 'TS|%s|%s|%s' % (far, near, obj)


# ------------------------------------------------------------------------------------------------ art
def _rim(c):
    """far blocks are black like the near houses but quieter: a dark-grey rim on their top edge only"""
    g = c.grid()
    for x in range(16):
        for y in range(16):
            if g[y][x] == 1:
                if y == 0 or g[y - 1][x] == 0 or (x > 0 and g[y][x - 1] == 0) or (x < 15 and g[y][x + 1] == 0):
                    if y == 0 or g[y - 1][x] == 0:
                        c.px(x, y, 2)
                break
    return c


def _far_top(shape):
    c = Canvas(16, 16)
    if shape == 0:
        c.rect(0, 6, 9, 15, 1); c.rect(10, 9, 15, 15, 1); c.px(3, 11, 2); c.px(12, 13, 2)
    elif shape == 1:
        c.poly([(0, 9), (8, 3), (15, 9), (15, 15), (0, 15)], 1); c.px(7, 10, 2)
    elif shape == 2:
        c.rect(0, 5, 15, 15, 1); c.rect(5, 2, 8, 4, 1); c.px(4, 9, 2); c.px(11, 12, 2)
    else:
        c.rect(0, 9, 6, 15, 1); c.rect(7, 3, 15, 15, 1); c.px(11, 7, 2); c.px(3, 12, 2)
    _rim(c)
    return c.grid()


def _far_fill(k):
    c = Canvas(16, 16, 1)
    for (x, y) in (((4, 3), (11, 10)), ((8, 6), (2, 13)), ((13, 2),))[k] if k < 3 else ():
        c.px(x, y, 2)
    return c.grid()


def _roof(rs, pos):
    c = Canvas(16, 16)
    for x in range(16):
        if rs == 'g':                                   # gabled tiled roof
            top = 5
            if pos in ('L', 'S'):
                top = max(top, 11 - x)
            if pos in ('R', 'S'):
                top = max(top, 11 - (15 - x))
        elif rs == 'h':                                 # hipped roof with upturned eaves
            top = 8
            if pos in ('L', 'S'):
                top = max(top, (9, 10, 10, 9)[x] if x < 4 else 8)
            if pos in ('R', 'S'):
                xx = 15 - x
                top = max(top, (9, 10, 10, 9)[xx] if xx < 4 else 8)
        else:                                           # flat roof with a parapet
            top = 9
        for y in range(top, 16):
            c.px(x, y, 2 if rs != 'f' and y < 12 else 1)   # tiled roof surface in dark grey: the near houses
        c.px(x, top, 3 if rs != 'f' else 2)                # stand out from the black far row
        if rs != 'f' and top + 3 < 12 and x % 3 == 0:
            c.px(x, top + 3, 1)
    if rs == 'h':
        if pos in ('L', 'S'):
            c.px(0, 8, 1)
        if pos in ('R', 'S'):
            c.px(15, 8, 1)
        for x in range(16):
            c.px(x, 13, 3 if x % 2 else 2)              # eave line
    elif rs == 'g':
        for x in range(16):
            if c.get(x, 12):
                c.px(x, 12, 3)
    else:
        if pos in ('M', 'S'):
            c.rect(6, 5, 9, 8, 1); c.px(6, 5, 2); c.px(9, 5, 2)      # a water tank
    return c.grid()


def _wall(pat):
    c = Canvas(16, 16, 1)
    if pat == 'a':
        c.rect(3, 4, 5, 6, 4); c.rect(10, 4, 12, 6, 4)
    elif pat == 'b':
        c.rect(4, 4, 11, 8, 4); c.line([(7, 4), (7, 8)], 1); c.line([(4, 6), (11, 6)], 1)
    elif pat == 'c':
        c.px(7, 8, 4)
    elif pat == 'd':
        c.rect(3, 5, 5, 7, 4)
    elif pat == 'e':
        c.rect(5, 7, 10, 15, 4); c.line([(7, 7), (7, 15)], 1); c.line([(8, 7), (8, 15)], 1)
        c.rect(4, 5, 11, 5, 2)                          # noren (shop curtain rail)
    return c.grid()


def _pagoda(n):
    """2 columns x n rows: spire, then one tier per row, a lit gate at the bottom"""
    c = Canvas(32, 16 * n)
    c.line([(15, 0), (15, 9)], 1); c.line([(16, 0), (16, 9)], 1)
    for y in (3, 6):
        c.rect(14, y, 17, y, 1)
    for t in range(n):
        y0 = 16 * t + 10 if t == 0 else 16 * t
        half = min(15, 6 + 2 * t)
        body = max(3, half - 4)
        # tier roof: a wide band with upturned ends
        c.rect(16 - half, y0 + 2, 15 + half, y0 + 4, 1)
        c.px(16 - half, y0 + 1, 1); c.px(15 + half, y0 + 1, 1)
        c.line([(17 - half, y0 + 2), (14 + half, y0 + 2)], 3)
        # body to the next tier
        yb = 16 * (t + 1) if t + 1 < n else 16 * n
        c.rect(16 - body, y0 + 5, 15 + body, yb - 1, 1)
        if t + 1 < n and t > 0:
            c.px(15, y0 + 9, 4); c.px(16, y0 + 9, 4)
    c.rect(13, 16 * n - 6, 18, 16 * n - 1, 4); c.line([(15, 16 * n - 6), (15, 16 * n - 1)], 1)
    c.line([(16, 16 * n - 6), (16, 16 * n - 1)], 1)
    g = c.grid()
    return g


_PAG = {}


def cell_art(far, near):
    """16x16 grid in the skyline colour space"""
    g = [[0] * 16 for _ in range(16)]
    if far:
        f = _far_top(int(far[1])) if far[0] == 'T' else _far_fill(3 if far == 'P' else int(far[1]))
        g = [r[:] for r in f]
    if near:
        if near[0] == 'R':
            n = _roof(near[1], near[2])
        elif near[0] == 'W':
            n = _wall(near[1])
        else:
            hh, j, k = (int(v) for v in near[1:].split('.'))
            if hh not in _PAG:
                _PAG[hh] = _pagoda(hh)
            P = _PAG[hh]
            n = [P[16 * j + y][16 * k:16 * k + 16] for y in range(16)]
        for y in range(16):
            for x in range(16):
                if n[y][x]:
                    g[y][x] = n[y][x]
    return g


# skyline colour -> palette index, per BG palette (0 = backdrop: only used where the planner could not avoid it)
CMAP = {0: {1: 1, 2: 1, 3: 1, 4: 3}, 1: {1: 1, 2: 1, 3: 3, 4: 3}, 2: {1: 1, 2: 1, 3: 1, 4: 2}, 3: {1: 1, 2: 2, 3: 3, 4: 3}}
LOST = []


def compose(ts, name, get):
    _, far, near, obj = name.split('|', 3)
    sky = cell_art(far, near)
    if obj:
        og, pal = get(ts, obj)
    else:
        og, pal = None, (1 if near.startswith('W') else 3)
    m = CMAP[pal]
    g = [[m[v] if v else 0 for v in row] for row in sky]
    if any(v == 2 for row in sky for v in row) and pal in (0, 2):
        LOST.append(name)                               # far rim / window pixels dropped in this cell
    if og is not None:
        for y in range(16):
            for x in range(16):
                if og[y][x]:
                    g[y][x] = og[y][x]
    ts[name] = (g, pal)
    return ts[name]
