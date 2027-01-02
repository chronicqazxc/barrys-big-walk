# Art of the new game (style A, "bright and simple", approved in the 1-1 art review).
# Each map is painted as one picture in NES colour numbers, with the same drawing code as art_review/make.py,
# then cut into 16x16 metatiles.  Cells the game logic changes (boxes, carrots, bell) have fixed art.
import os, json
from PIL import Image, ImageDraw
import artpack
import manifest
from artpack import MTN

HERE = os.path.dirname(os.path.abspath(__file__))
K = 0x0F
SKY_DAY, SKY_DARK = 0x21, 0x0F
# background palettes (engine order): 0 soil, brick-box and carrot; 1 HUD, clouds and stone; 2 green; 3 red
BG = [(0x07, 0x17, 0x27), (K, 0x30, 0x10), (0x07, 0x1A, 0x29), (K, 0x16, 0x30)]
SPR = [(K, 0x30, 0x07), (K, 0x30, 0x16), (K, 0x00, 0x10), (K, 0x17, 0x27)]

# One background bank (256 tiles + up to 128 metatiles) and one palette set per theme; a map picks its theme in
# data/maps.json.  The meaning of the four background palettes is fixed by the engine, whatever their colours:
# 0 soil, brick and carrot (also the HUD carrot icon), 1 HUD text, clouds and stone, 2 green, 3 red (box, bumped block).
THEMES = {
    'park': dict(sky=SKY_DAY, bg=BG),
    'room': dict(sky=SKY_DARK, bg=BG),
}
LOGIC = ['SKY', 'STONE', 'BONE', 'BOXB', 'BOXT', 'USED', 'HIDDEN', 'HIDGOLD', 'MULTI', 'BALLB', 'BELL', 'BRICK', 'GAP']
CELL_LOGIC = set(LOGIC) - {'SKY', 'STONE'}
SOLID = {'GRASS', 'BRICK', 'STONE', 'PIPE', 'BOXB', 'BOXT', 'MULTI', 'BALLB', 'USED', 'GAP'}
MAP_IDS = manifest.IDS


def rgb(G, c):
    return G['rgb'](c)


# ------------------------------------------------------------------ painting
class Canvas:
    def __init__(s, w, sky):
        s.w = w
        s.im = Image.new('L', (w, 240), sky)
        s.d = ImageDraw.Draw(s.im)

    def rect(s, box, c): s.d.rectangle(box, fill=c)
    def line(s, xy, c, w=1): s.d.line(xy, fill=c, width=w)
    def poly(s, pts, c): s.d.polygon(pts, fill=c)
    def oval(s, box, c): s.d.ellipse(box, fill=c)
    def dot(s, x, y, c): s.d.point((x, y), fill=c)

    def blob(s, shapes, fill, edge, t=1):
        m = Image.new('1', s.im.size, 0)
        md = ImageDraw.Draw(m)
        for kind, box in shapes:
            getattr(md, kind)(box, fill=1)
        box = m.getbbox()
        mp, px = m.load(), s.im.load()
        for y in range(box[1], box[3]):
            for x in range(box[0], box[2]):
                if not mp[x, y]:
                    continue
                e = any(0 <= x + a < s.w and 0 <= y + b < 240 and not mp[x + a, y + b]
                        for a, b in ((t, 0), (-t, 0), (0, t), (0, -t)))
                px[x, y] = edge if e else fill


# ------------------------------------------------------------------ editable pictures (data/parts.json)
# Every scenery piece, block, item and tile is a pixel picture in data/parts.json (edit it with editor.py).
# Letters are NES colours (see "palette" in the file); '.' is transparent.
DATA = os.path.join(HERE, 'data')


def _load_parts():
    d = json.load(open(os.path.join(DATA, 'parts.json'), encoding='utf-8'))
    pal = d['palette']
    return {n: [[pal.get(ch) for ch in row] for row in rows] for n, rows in d['parts'].items()}


PARTS = _load_parts()


def paste(c, name, x, y):
    """draw part `name` with its top left corner at canvas pixel (x, y); transparent pixels keep the picture below"""
    px = c.im.load()
    for j, row in enumerate(PARTS[name]):
        for i, v in enumerate(row):
            if v is not None and 0 <= x + i < c.w and 0 <= y + j < 240:
                px[x + i, y + j] = v


def paint(L, sky):
    """the whole map as one picture (screen coordinates: map row r is at y = 32 + 16 r)"""
    c = Canvas(L.w * 16, sky)
    outdoor = L.w > 16
    for name, x, y in L.scenery:
        paste(c, name, x, y)
    for r, row in enumerate(L.g):
        y = 32 + r * 16
        for col, n in enumerate(row):
            x = col * 16
            if n == 'BRICK':
                paste(c, 'brick', x, y)
            elif n == 'STONE':
                paste(c, 'stone', x, y)
            elif n == 'GRASS' and r == 11:
                paste(c, 'grass', x, 208)
    for col, h in L.mailboxes:
        paste(c, 'mailbox_h%d' % h, col * 16, 208 - h * 16)
    if outdoor:                     # a pit is a clean break in the ground: sky right through, dark edges on both sides
        row = L.g[11]
        for col, n in enumerate(row):
            if n != 'SKY':
                continue
            x = col * 16
            for left, near in ((True, col - 1), (False, col + 1)):
                if 0 <= near < L.w and row[near] == 'GRASS':
                    bx = lambda a, b: (x + a, x + b) if left else (x + 15 - b, x + 15 - a)
                    for (x0, x1), y0, y1, ink in ((bx(0, 1), 208, 239, 0x07), (bx(0, 3), 208, 213, 0x29)):
                        c.rect((x0, y0, x1, y1), ink)
    return c


def quantize(px, box, sky, bg=BG):
    """pick the background palette for one 16x16 area; returns (palette, 16 rows of 0..3, changed pixels)"""
    x0, y0 = box
    pts = [px[x0 + i, y0 + j] for j in range(16) for i in range(16)]
    best = None
    for p, pal in enumerate(bg):
        allowed = (sky,) + pal
        m = {}
        for col in set(pts):
            m[col] = min(range(4), key=lambda k: sum((a - b) ** 2 for a, b in zip(RGB(col), RGB(allowed[k]))))
        err = sum(sum((a - b) ** 2 for a, b in zip(RGB(col), RGB(allowed[m[col]]))) for col in pts)
        if best is None or err < best[0]:
            best = (err, p, [[m[pts[j * 16 + i]] for i in range(16)] for j in range(16)],
                    sum(1 for col in pts if RGB(col) != RGB(allowed[m[col]])))
    return best[1], best[2], best[3]


RGB = None


def tiles4(g):
    return [[row[x:x + 8] for row in g[y:y + 8]] for y in (0, 8) for x in (0, 8)]


def logic_art(name, sky):
    """fixed art of a cell the game tests or changes: (palette, 16x16 grid)"""
    c = Canvas(16, sky)
    pal = 0
    if name in ('BOXB', 'BOXT', 'BALLB'):
        paste(c, 'paw_box', 0, 32)
    elif name == 'USED':
        paste(c, 'used_box', 0, 32)
    elif name == 'BONE':
        paste(c, 'carrot', 0, 32)
    elif name in ('MULTI', 'BRICK', 'STONE'):
        paste(c, 'brick', 0, 32)
    elif name == 'BELL':
        paste(c, 'bell', 0, 32)
    elif name in ('SKY', 'HIDDEN', 'HIDGOLD', 'GAP'):
        return 1, [[0] * 16 for _ in range(16)]
    p, g, _ = quantize(c.im.load(), (0, 32), sky)
    return p, g


def new_bank(G, name, theme):
    """an empty theme bank: the font letters that are printed and the HUD icons sit at the same slots in all of them"""
    tab = G['Table']()
    used = {ord(ch) for ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!-x'}   # the rest of the font is never printed
    for code in G['FONT_CODES']:
        if code in used:
            tab.slots[code] = G['bg'].slots[code]
        else:
            tab.free.append(code)
    for slot in (G['HUDDOT_TILE'], G['HUDBONE_TILE']):
        tab.slots[slot] = G['bg'].slots[slot]
        if slot in tab.free:
            tab.free.remove(slot)
    bank = dict(name=name, tab=tab, entries=[], index={}, maps=[])
    for n in LOGIC:
        # the fixed cells are drawn against the day sky in every theme: that colour is the see-through one (index 0,
        # which shows the theme's own sky)
        pal, grid = logic_art(n, SKY_DAY)
        i = add_metatile(bank, pal, grid, 1 if n in SOLID or n == 'STONE' else 0, fixed=True)
        if n == 'SKY':
            bank['index'][bank['entries'][i]] = i
    return bank


def add_metatile(bank, pal, grid, solid, fixed=False):
    ids = tuple(bank['tab'].add(t) for t in tiles4(grid))
    key = (ids, pal, solid)
    if not fixed and key in bank['index']:
        return bank['index'][key]
    bank['entries'].append(key)
    assert len(bank['entries']) <= MTN, ('too many metatiles', bank['name'])
    n = len(bank['entries']) - 1
    if not fixed:                      # a cell the logic never changes may share a fixed entry only if it is SKY
        bank['index'][key] = n
    return n


def build(G, mode='new'):
    global RGB
    RGB = G['rgb']
    MAPS = G['MAPS']
    banks = {name: new_bank(G, name, THEMES[name]) for name in manifest.THEMES}
    P = artpack.Pack()
    P.map_ids, P.grids, P.pals, P.bank_of_map, P.cycle = list(MAP_IDS), [], [], [], []
    P.after_storm = None
    total = 0
    for L, mid, info in zip(MAPS, MAP_IDS, manifest.MAPS):
        bank = banks[info['theme']]
        bank['maps'].append(mid)
        sky, bg = THEMES[info['theme']]['sky'], THEMES[info['theme']]['bg']
        c = paint(L, sky)
        px = c.im.load()
        view = Image.new('RGB', (L.w * 16, 208))
        vp = view.load()
        g = []
        for r in range(13):
            row = []
            for col in range(L.w):
                raw = L.g[r][col]
                if raw in CELL_LOGIC:
                    n = LOGIC.index(raw)
                    ids, pal, _ = bank['entries'][n]
                    _, grid = logic_art(raw, sky)
                else:
                    pal, grid, ch = quantize(px, (col * 16, 32 + r * 16), sky, bg)
                    total += ch
                    n = add_metatile(bank, pal, grid, 1 if raw in SOLID else 0)
                row.append(n)
                for j in range(16):
                    for i in range(16):
                        v = grid[j][i]
                        vp[col * 16 + i, r * 16 + j] = RGB(sky if v == 0 else bg[pal][v - 1])
            g.append(row)
        view.save(os.path.join(G['BUILD'], 'level_%s.png' % mid))
        P.grids.append(g)
        P.pals.append([x for p in bg for x in (sky,) + p] + [x for p in SPR for x in (sky,) + p])
        P.bank_of_map.append(info['theme'])
        P.cycle.append(0)
    P.banks = banks
    for L, grid, name in zip(MAPS, P.grids, P.bank_of_map):      # collision must be exactly what the level says
        for r in range(13):
            for col in range(L.w):
                assert banks[name]['entries'][grid[r][col]][2] == (1 if L.g[r][col] in SOLID else 0), (r, col, L.g[r][col])
    for name, b in banks.items():
        print('art %s: %d/256 tiles, %d/%d metatiles' % (name, b['tab'].used(), len(b['entries']), MTN))
    print('art: %d pixels changed to fit the palettes' % total)
    return P


# ------------------------------------------------------------------ sprites (data/sprites.json)
# letters per group, see "groups" in the file; the game's colour index of each letter is "index"
SPRITES = json.load(open(os.path.join(DATA, 'sprites.json'), encoding='utf-8'))
def sprite_palettes():
    """which of the 4 sprite palettes (SPR) each creature is drawn with: {group: 0..3}"""
    return {n: g['palette'] for n, g in SPRITES['groups'].items()}


PIGEON1, PIGEON2, FLY1, FLY2, FLAT, HEDGE1, HEDGE2, HEDGE_BALL, MOLE1, TOMATO, CARROT_SPR = (
    '\n'.join(SPRITES['sprites'][n]['rows']) for n in (
        'pigeon_walk1', 'pigeon_walk2', 'pigeon_fly1', 'pigeon_fly2', 'pigeon_flat', 'hedgehog_walk1', 'hedgehog_walk2',
        'hedgehog_ball', 'mole', 'tomato', 'carrot'))


def grid16(txt, col):
    rows = txt.split()
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    return [[col.get(ch, 0) for ch in r] for r in rows]


def sprite_sets(G, P):
    enc, split = G['enc'], G['split_tiles']
    slots = [None] * 256
    blank = ((0,) * 8,) * 8

    def px(i):
        b = G['sp'].slots[i]
        return tuple(tuple(((b[y] >> (7 - x)) & 1) | (((b[y + 8] >> (7 - x)) & 1) << 1) for x in range(8)) for y in range(8))
    slots[0] = blank
    seen = {blank: 0}

    def add(t):
        t = tuple(tuple(r) for r in t)
        if t not in seen:
            i = next(i for i in range(1, 256) if slots[i] is None and i != 0x5A)
            slots[i] = t
            seen[t] = i
        return seen[t]
    keep = set()
    for v in G['barry_tiles'].values():
        keep.update(v)
    keep.update(G['barry_band'].values())
    for nm in ('BAL_RED', 'BAL_GOLD', 'RIG_STR', 'BASKET', 'CONF', 'STAR', 'TREAT_IT', 'DUCK_IT', 'BARK'):
        keep.update(G[nm])
    keep.update([G['SPR0_TILE'], G['DUST']])
    old2new = {o: add(px(o)) for o in sorted(keep)}

    def frame(txt, col):
        return [add(t) for t in split(grid16(txt, col), 16, 16)]
    def bits(art):
        """the pigeon's extra layer: one tile for the beak (top left), one for the feet (bottom, columns 4..11)"""
        rows = art.split()
        beak = [[3 if rows[y][x] == 'y' else 0 for x in range(8)] for y in range(8)]
        feet = [[2 if rows[y][x] == 'f' else 0 for x in range(4, 12)] for y in range(8, 16)]
        return [add(beak), add(feet)]

    def shine(txt):
        assert 'h' not in ''.join(txt.split()[8:]), "shine pixels ('h') must be in the top 8 rows"                       # white glints ('h'): their own sprite layer drawn over the creature with SP1's white
        return [add(t) for t in split([[2 if ch == 'h' else 0 for ch in r] for r in txt.split()], 16, 16)]

    def block(draw, col):
        c = Canvas(16, SKY_DAY)
        draw(c, 0, 32)
        px_ = c.im.load()
        def to_idx(v):                     # a colour the sprite has no slot for goes to the nearest one it has
            if v in col:
                return col[v]
            return col[min(col, key=lambda k: sum((a - b) ** 2 for a, b in zip(RGB(v), RGB(k))))]
        return [add(t) for t in split([[to_idx(px_[x, 32 + y]) for x in range(16)] for y in range(16)], 16, 16)]
    gi = {n: g['index'] for n, g in SPRITES['groups'].items()}
    bird, hog = gi['bird'], gi['hog']
    A = {
        'spr_pigeon': frame(PIGEON1, bird) + frame(PIGEON2, bird) + frame(FLY1, bird) + frame(FLY2, bird) + frame(FLAT, bird),
        'spr_pbit': [t for art in (PIGEON1, PIGEON2, FLY1, FLY2) for t in bits(art)],
        'spr_roly1': frame(HEDGE1, hog) + frame(HEDGE2, hog),
        'spr_roly2': frame(HEDGE_BALL, hog),
        'spr_roly1s': shine(HEDGE1) + shine(HEDGE2), 'spr_roly2s': shine(HEDGE_BALL), 'spr_moles': shine(MOLE1), 'spr_bone_its': shine(CARROT_SPR),
        'spr_mole': frame(MOLE1, gi['mole']),
        'spr_bone_it': frame(CARROT_SPR, gi['carrot']),
        'spr_tomato': frame(TOMATO, gi['tomato']),
        'spr_bk_brick': block(lambda c, x, y: paste(c, 'brick', x, y), {0x0F: 1, 0x30: 2, 0x16: 3}),     # a bumped block hops as a sprite
        'spr_bk_used': block(lambda c, x, y: paste(c, 'used_box', x, y), {0x07: 1, 0x17: 2, 0x27: 3}),
        # with the purple bandana SP1's red is taken: brick body in SP3, mortar holes showing a white SP0 block behind
        'spr_bk_brick2': block(lambda c, x, y: paste(c, 'brick', x, y), {0x0F: 1, 0x30: 0, 0x16: 2}),
        'spr_bk_white': [add([[2] * 8 for _ in range(8)])] * 4,
    }
    import family                                   # the woman and the man who hug Barry
    for name, (g, w, h) in family.sets().items():
        A[name] = [add(t) for t in split(g, w, h)]
    P.spr = A
    print('sprite tiles: %d/256' % sum(1 for s in slots if s is not None))
    data = b''.join(enc([list(r) for r in (s or blank)]) for s in slots)
    return [data], (lambda t: old2new[t])


def finish(G, P):
    """sprite set, title table and data blocks.  Returns (sprite_sets, title_table, data_blocks, defines)"""
    data = [artpack.mt_block(b) for b in P.banks.values()]      # one 1 KB metatile table per theme bank
    P.mt_index = {n: k for k, n in enumerate(P.banks)}
    sets, P.remap = sprite_sets(G, P)
    title, nt_title, _, nt_town, P.title_pal, strip = artpack.title_screens(G)
    screens = len(data)                                         # data block of the title screen; the town follows
    data += [nt_title, nt_town]
    data += [b''] * (-len(data) % 4)                            # pad: a 4 KB background set starts on an even unit
    strip_at = len(data)
    chars = artpack.table_bytes(strip.slots)
    data += [chars[k:k + 1024] for k in range(0, 4096, 1024)]
    nunits = 4 * len(P.banks)                                   # the layout artpack.layout writes: theme banks, title
    defines = dict(TITLE_UNIT=nunits, SPR_UNIT0=nunits + 4, DATA_UNIT0=nunits + 4 + 4 * len(sets))
    defines['NT_TITLE_UNIT'] = defines['DATA_UNIT0'] + screens
    defines['NT_TOWN_UNIT'] = defines['DATA_UNIT0'] + screens + 1
    defines['STRIP_UNIT'] = defines['DATA_UNIT0'] + strip_at
    return sets, title, data, defines
