# Proposed worlds: palettes, tilesets and the dresser.
#   BG0 terrain A   BG1 (0F 30 c3) sky pieces + HUD text   BG2 items (07 27 2A, every world)   BG3 terrain B
#   SP0 Barry (0F 30 07)  SP1 collar/bandana (0F 30 16)  SP2 world enemy colour (per map)  SP3 items (0F 17 27)
from paint import Canvas, h32, rnd, g16
import tiles_world as TW
import tiles_common as TC

# ------------------------------------------------------------------ palettes per world/look
THEMES = {
    'PARK':    dict(backdrop=0x21, bg0=[0x08, 0x18, 0x38], bg1c3=0x31, bg3=[0x08, 0x1A, 0x29], sp2=[0x0F, 0x00, 0x32], bank='PARK',
                    title='Morning park'),
    'CANOPY':  dict(backdrop=0x21, bg0=[0x08, 0x18, 0x38], bg1c3=0x31, bg3=[0x08, 0x1A, 0x29], sp2=[0x0F, 0x00, 0x32], bank='CANOPY',
                    title='Treetops (park bank)'),
    'RIVER':   dict(backdrop=0x22, bg0=[0x07, 0x1B, 0x2B], bg1c3=0x31, bg3=[0x02, 0x11, 0x30], sp2=[0x0F, 0x00, 0x31], bank='RIVER',
                    title='Riverbank, midday'),
    'POND':    dict(backdrop=0x0C, bg0=[0x08, 0x18, 0x38], bg1c3=0x1C, bg3=[0x0B, 0x1A, 0x29], sp2=[0x0F, 0x14, 0x34], bank='WATER',
                    title='Koi pond, under water'),
    'TEMPLE':  dict(backdrop=0x03, bg0=[0x0F, 0x16, 0x27], bg1c3=0x38, bg3=[0x0F, 0x00, 0x10], sp2=[0x0F, 0x00, 0x10], bank='TEMPLE',
                    title='Lantern street at night'),
    'TEA':     dict(backdrop=0x35, bg0=[0x07, 0x18, 0x38], bg1c3=0x34, bg3=[0x0B, 0x1A, 0x2A], sp2=[0x0F, 0x07, 0x37], bank='TEA',
                    title='Tea terraces at sunrise'),
    'HARBOR':  dict(backdrop=0x26, bg0=[0x0F, 0x07, 0x18], bg1c3=0x03, bg3=[0x02, 0x13, 0x36], sp2=[0x0F, 0x00, 0x10], bank='HARBOR',
                    title='Harbor at dusk'),
    'SNOW':    dict(backdrop=0x02, bg0=[0x0C, 0x31, 0x30], bg1c3=0x12, bg3=[0x0B, 0x1B, 0x30], sp2=[0x0F, 0x00, 0x10], bank='SNOW',
                    title='Snowy night'),
    'SEA':     dict(backdrop=0x31, bg0=[0x07, 0x27, 0x37], bg1c3=0x1A, bg3=[0x0C, 0x1C, 0x2C], sp2=[0x0F, 0x00, 0x10], bank='SEA',
                    title='Seaside'),
    'CORAL':   dict(backdrop=0x12, bg0=[0x0C, 0x1C, 0x37], bg1c3=0x11, bg3=[0x06, 0x15, 0x35], sp2=[0x0F, 0x14, 0x34], bank='WATER',
                    title='Coral deep'),
    'STORM':   dict(backdrop=0x00, bg0=[0x0F, 0x07, 0x17], bg1c3=0x10, bg3=[0x0F, 0x0A, 0x1A], sp2=[0x0F, 0x03, 0x23], bank='STORM',
                    title='The storm'),
    'FLOOD':   dict(backdrop=0x10, bg0=[0x0F, 0x07, 0x17], bg1c3=0x31, bg3=[0x0C, 0x1C, 0x2C], sp2=[0x0F, 0x03, 0x23], bank='STORM',
                    title='After the flood'),
    'YARD':    dict(backdrop=0x00, bg0=[0x0F, 0x07, 0x17], bg1c3=0x10, bg3=[0x0F, 0x0A, 0x1A], sp2=[0x0F, 0x03, 0x23], bank='STORM',
                    title='Storm yard (Old Thunder)'),
    'BURROW':  dict(backdrop=0x0F, bg0=[0x08, 0x18, 0x37], bg1c3=0x08, bg3=[0x0C, 0x1C, 0x2C], sp2=[0x0F, 0x00, 0x35], bank='BURROW',
                    title='Root burrow'),
    'CELLAR':  dict(backdrop=0x0F, bg0=[0x07, 0x17, 0x27], bg1c3=0x08, bg3=[0x0B, 0x1A, 0x2A], sp2=[0x0F, 0x00, 0x35], bank='BURROW',
                    title='Tea cellar'),
    'ROOM':    dict(backdrop=0x0F, bg0=[0x08, 0x18, 0x38], bg1c3=0x07, bg3=[0x07, 0x28, 0x38], sp2=[0x0F, 0x00, 0x35], bank='BURROW',
                    title='Bonus room'),
    'FLOODED': dict(backdrop=0x0C, bg0=[0x0F, 0x00, 0x10], bg1c3=0x1C, bg3=[0x0B, 0x1A, 0x29], sp2=[0x0F, 0x14, 0x34], bank='WATER',
                    title='Flooded cellar'),
}
# the eight houses share one tileset; each has its own wall colour (backdrop), wood, wall pattern and boss colour
HOUSES = {
    'HOUSE1': (0x08, [0x07, 0x17, 0x27], 0x18, [0x0F, 0x00, 0x10], [0x0F, 0x00, 0x32], 'The Broom Closet: wood panels, brooms, buckets'),
    'HOUSE2': (0x0C, [0x07, 0x17, 0x27], 0x1C, [0x0F, 0x0C, 0x2C], [0x0F, 0x1C, 0x2C], 'The Pump House: teal tiles, pipes, valves'),
    'HOUSE3': (0x07, [0x0F, 0x16, 0x27], 0x17, [0x0F, 0x08, 0x18], [0x0F, 0x06, 0x26], 'Old Bell House: red lacquer, gold bells'),
    'HOUSE4': (0x03, [0x07, 0x17, 0x27], 0x13, [0x0F, 0x03, 0x33], [0x0F, 0x13, 0x33], 'The Echo House: paper screens, lattices'),
    'HOUSE5': (0x07, [0x0F, 0x17, 0x28], 0x17, [0x0F, 0x00, 0x10], [0x0F, 0x18, 0x38], 'The Boiler House: riveted iron, furnace glow'),
    'HOUSE6': (0x02, [0x07, 0x17, 0x27], 0x12, [0x0F, 0x01, 0x21], [0x0F, 0x11, 0x31], 'The Cold Attic: rafters, frost, moonlit window'),
    'HOUSE7': (0x04, [0x07, 0x17, 0x27], 0x14, [0x0F, 0x04, 0x24], [0x0F, 0x14, 0x34], 'The Mirror House: violet walls, framed mirrors'),
    'HOUSE8': (0x0F, [0x07, 0x17, 0x27], 0x00, [0x0F, 0x00, 0x10], [0x0F, 0x03, 0x23], 'The Way Home: dark hall, storm at the windows'),
}
for k, (bd, wood, c3, stone, sp2, title) in HOUSES.items():
    THEMES[k] = dict(backdrop=bd, bg0=wood, bg1c3=c3, bg3=stone, sp2=sp2, bank='HOUSE', title=title)

# which palette each terrain role uses, per tileset family
FAMILY = {'PARK': 'outdoor', 'CANOPY': 'outdoor', 'RIVER': 'outdoor', 'TEMPLE': 'outdoor', 'TEA': 'outdoor',
          'HARBOR': 'outdoor', 'SNOW': 'outdoor', 'SEA': 'outdoor', 'STORM': 'outdoor', 'FLOOD': 'outdoor',
          'YARD': 'outdoor', 'BURROW': 'under', 'CELLAR': 'under', 'ROOM': 'under', 'POND': 'water', 'CORAL': 'water',
          'FLOODED': 'water'}
for k in HOUSES:
    FAMILY[k] = 'house'


# ------------------------------------------------------------------ tilesets
def rim(c, body=3, light=2):
    g = c.grid()
    for y in range(c.h):
        for x in range(c.w):
            if g[y][x] == body and (y == 0 or g[y - 1][x] == 0):
                c.px(x, y, light)
    return c


def taper(c, margin=10, fill_frac=0.6):
    """clear the art near the left/right edges above a slope, so blocks of a band end softly"""
    W, H = c.w, c.h
    for x in range(W):
        d = min(x, W - 1 - x)
        if d >= margin:
            continue
        ymin = int(H * (fill_frac + (1 - fill_frac) * (1 - d / margin) * 0.0) + (H * (1 - fill_frac)) * (1 - d / margin) * 0.0)
        top = int(H * 0.35 + (H * fill_frac - H * 0.35) * (1 - d / margin))
        for y in range(top):
            c.px(x, y, 0)
        if c.get(x, top) and top < H:
            pass
    return c


def put_piece(ts, name, canvas, pal):
    for j, row in enumerate(canvas.metas()):
        for i, g in enumerate(row):
            ts['%s@%d,%d' % (name, j, i)] = (g, pal)
    return (len(canvas.metas()[0]), len(canvas.metas()))


def edge_variants(ts, base, g, pal, light=3, dark=1, top=False):
    """left/right/both cliff edges of a ground tile: the left edge gets a lit rim, the right a dark rim"""
    def mk(left, right):
        c = [list(r) for r in g]
        for y in range(16):
            if left:
                xs = [x for x in range(16) if c[y][x]]
                if xs:
                    x0 = xs[0]
                    if top and y < 6:
                        pass
                    c[y][0] = 0 if y < 2 and top else c[y][0]
                    if c[y][0]:
                        c[y][0] = dark if not top or y > 9 else light
                        c[y][1] = light if c[y][1] else 0
            if right:
                if c[y][15]:
                    c[y][15] = dark
                    if c[y][14]:
                        c[y][14] = dark if y % 3 == 0 else c[y][14]
        if top and left:
            for y in range(0, 4):
                c[y][0] = 0
        if top and right:
            for y in range(0, 4):
                c[y][15] = 0
        return c
    ts[base + '_L'] = (mk(True, False), pal)
    ts[base + '_R'] = (mk(False, True), pal)
    ts[base + '_1'] = (mk(True, True), pal)


def build_tileset(key):
    fam = FAMILY[key]
    ts = {}
    ts['SKY'] = ([[0] * 16 for _ in range(16)], 0)
    ts['BOX'] = (TC.box(), 2)
    ts['USED'] = (TC.used(), 2)
    ts['CARROT'] = (TC.carrot(), 2)
    rl, rr, wl, wr = TC.doghouse(0)
    ts['GOAL_RL'] = (rl, 2); ts['GOAL_RR'] = (rr, 2); ts['GOAL_WL'] = (wl, 0); ts['GOAL_WR'] = (wr, 0)
    ts['MOUND'] = (TC.burrow_mound(), 0)
    ts['TUBE'] = (TW.tube(), 2)
    ts['ARRU'] = (TC.arrow('U'), 1); ts['ARRD'] = (TC.arrow('D'), 1); ts['ARRR'] = (TC.arrow('R'), 1)
    ts['PLUG'] = (TC.plug(), 1)
    ts['BELL'] = (TW.remap(TC.bell(), {2: 3, 3: 2}), 1)
    ts['EMBER'] = (TW.embers(True), 0)
    ts['EMBERD'] = (TW.embers(False), 0)
    ts['THORN'] = (TW.thorns(), 3)
    ts['FENCE'] = (TW.fence_piece(), 0)
    if fam == 'outdoor':
        outdoor(ts, key)
    elif fam == 'under':
        underground(ts, key)
    elif fam == 'water':
        underwater(ts, key)
    else:
        house(ts, key)
    return ts


def ledges(ts, pal, moss=False, style='plank'):
    for k in ('L', 'M', 'R', '1'):
        g = TW.plank_ledge(k, moss)
        if style == 'awning':
            c = Canvas(16, 16)
            c.rect(0, 0, 15, 6, 2)
            for x in range(0, 16, 4):
                c.rect(x, 0, x + 1, 6, 3)
            c.rect(0, 0, 15, 0, 1)
            for x in range(16):
                c.px(x, 7, 2 if (x // 2) % 2 == 0 else 0)
                c.px(x, 8, 1 if (x // 2) % 2 == 0 else 0)
            if k in ('L', '1'):
                c.rect(0, 0, 0, 7, 1)
            if k in ('R', '1'):
                c.rect(15, 0, 15, 7, 1)
            g = c.grid()
        if style == 'beam':
            c = Canvas(16, 16)
            c.rect(0, 0, 15, 7, 2); c.rect(0, 0, 15, 0, 3); c.rect(0, 7, 15, 7, 1)
            for x in (0, 8):
                c.px(x + 3, 3, 1); c.px(x + 4, 3, 3)
            if k in ('L', '1'):
                c.rect(0, 0, 0, 7, 3)
            if k in ('R', '1'):
                c.rect(15, 0, 15, 7, 1)
            g = c.grid()
        ts['LEDGE_' + k] = (g, pal)
    tr = {p: TW.trunk(p) for p in ('C', 'L', 'R')}
    ts['TRUNK_C'] = (tr['C'], pal); ts['TRUNK_L'] = (tr['L'], pal); ts['TRUNK_R'] = (tr['R'], pal)
    for j, p in (('J', 'C'), ('JL', 'L'), ('JR', 'R')):
        g = [list(r) for r in ts['LEDGE_M'][0]]
        for y in range(9, 16):
            g[y] = list(tr[p][y])
        ts['LEDGE_' + j] = (g, pal)


def outdoor(ts, key):
    th = THEMES[key]
    # ground: top surface + fill, with edges
    if key in ('PARK', 'CANOPY'):
        tops = [TW.grass_top(0), TW.grass_top(3)]; topp = 3
        fills = [TW.soil(1), TW.soil(2)]; fillp = 0
        blk = TW.block('stone'); blkp = 0
    elif key == 'RIVER':
        tops = [TW.grass_top(1), TW.grass_top(4)]; topp = 0
        fills = [TW.remap(TW.soil(3), {2: 1, 1: 2}), TW.remap(TW.soil(5), {2: 1, 1: 2})]; fillp = 0
        blk = TW.block('stone'); blkp = 3
    elif key == 'TEMPLE':
        tops = [TW.cobble(0, True), TW.cobble(1, True)]; topp = 3
        fills = [TW.cobble(2), TW.cobble(3)]; fillp = 3
        blk = TW.block('stone'); blkp = 3
    elif key == 'TEA':
        tops = [TW.grass_top(2), TW.grass_top(5)]; topp = 3
        fills = [TW.soil(4), TW.soil(6)]; fillp = 0
        blk = TW.block('sandstone'); blkp = 0
    elif key == 'HARBOR':
        c = Canvas(16, 16, 2)                     # boardwalk: long boards, nail heads, a lit top edge
        c.rect(0, 0, 15, 0, 3); c.rect(0, 4, 15, 4, 1); c.rect(0, 5, 15, 5, 3); c.rect(0, 9, 15, 9, 1)
        c.rect(0, 10, 15, 10, 3); c.rect(0, 15, 15, 15, 1); c.rect(9, 1, 9, 3, 1); c.rect(3, 11, 3, 14, 1)
        c.px(2, 2, 1); c.px(12, 7, 1); c.px(6, 12, 1)
        tops = [c.grid()]
        c2 = Canvas(16, 16, 1)                    # pier under the boards: dark with posts
        c2.rect(2, 0, 5, 15, 2); c2.line([(2, 0), (2, 15)], 3); c2.rect(10, 0, 13, 15, 2); c2.line([(10, 0), (10, 15)], 3)
        c2.line([(5, 2), (10, 8)], 2); c2.line([(5, 8), (10, 14)], 2)
        fills = [c2.grid()]; topp = fillp = 0
        blk = TW.block('crate'); blkp = 0
    elif key == 'SNOW':
        tops = [TW.snow_top(0), TW.snow_top(3)]; topp = 0
        fills = [TW.remap(TW.soil(1, dark_top=0, style='snow'), {2: 1, 1: 2}), TW.remap(TW.soil(2, dark_top=0, style='snow'), {2: 1, 1: 2})]; fillp = 0
        blk = TW.block('ice'); blkp = 0
    elif key == 'SEA':
        tops = [TW.sand_top(0), TW.sand_top(2)]; topp = 0
        fills = [TW.soil(1, dark_top=0, style='sand'), TW.soil(4, dark_top=0, style='sand')]; fillp = 0
        blk = TW.block('stone'); blkp = 3
    else:   # STORM, FLOOD, YARD
        tops = [TW.grass_top(6), TW.grass_top(1)]; topp = 3
        fills = [TW.soil(7), TW.soil(8)]; fillp = 0
        blk = TW.block('stone'); blkp = 0
    for i, g in enumerate(tops):
        ts['TOP' + ('' if i == 0 else '2')] = (g, topp)
    for i, g in enumerate(fills):
        ts['FILL' + ('' if i == 0 else '2')] = (g, fillp)
    edge_variants(ts, 'TOP', tops[0], topp, top=True)
    edge_variants(ts, 'FILL', fills[0], fillp)
    ts['BLK'] = (blk, blkp)
    # building roofs + walls (temple roofs, harbor sheds)
    rc = Canvas(16, 16)
    rc.rect(0, 2, 15, 15, 2)
    for x in range(0, 16, 4):
        rc.ellipse((x, 2, x + 4, 7), 3)
        rc.line([(x, 6), (x, 15)], 1)
    rc.rect(0, 0, 15, 1, 1); rc.rect(0, 13, 15, 15, 1); rc.rect(0, 0, 15, 0, 3)
    ts['ROOF'] = (rc.grid(), 3 if key == 'TEMPLE' else blkp)
    wc = Canvas(16, 16, 2)
    wc.rect(0, 0, 15, 2, 1)
    wc.rect(3, 5, 12, 12, 1); wc.rect(4, 6, 11, 11, 3); wc.line([(7, 6), (7, 11)], 1); wc.line([(4, 8), (11, 8)], 1)
    wc.line([(0, 0), (0, 15)], 1)
    ts['HWALL'] = (wc.grid(), 0)
    wp = Canvas(16, 16, 2)
    wp.line([(0, 0), (0, 15)], 1); wp.line([(0, 15), (15, 15)], 1); wp.line([(8, 0), (8, 15)], 3)
    ts['HWALL2'] = (wp.grid(), 0)
    # ledges / trunks / stumps
    style = 'awning' if key == 'TEMPLE' else 'plank'
    lp = 0
    ledges(ts, lp, moss=key in ('RIVER', 'CANOPY'), style=style)
    if key in ('RIVER', 'SNOW'):   # dark logs with a mossy (river) or snowy (snow) top: these palettes have no brown
        for k in list(ts):
            if k.startswith(('LEDGE_', 'TRUNK_')):
                ts[k] = (TW.remap(ts[k][0], {2: 1, 1: 2}), ts[k][1])
    ts['STUMPT'] = (TW.stump(True), 0)
    ts['STUMP'] = (TW.stump(False), 0)
    # water
    ts['WTOP'] = (TW.water(True), 3)
    ts['WATER'] = (TW.water(False), 3)
    # lanterns: paper lantern on a post (temple: red wood palette, harbor: item palette)
    lc = Canvas(16, 16)
    lc.ellipse((3, 1, 12, 12), 2); lc.ellipse((5, 3, 9, 8), 3)
    lc.rect(4, 0, 11, 1, 1); lc.rect(4, 12, 11, 13, 1)
    for y in (4, 7, 10):
        lc.line([(4, y), (11, y)], 1)
    lc.rect(7, 14, 8, 15, 1)
    ts['LANTERN'] = (lc.grid(), 0 if key == 'TEMPLE' else 2)
    sky(ts, key)


def underground(ts, key):
    # packed earth (BG0) with roots; luminous mushrooms / crystals (BG3)
    f = Canvas(16, 16, 2)
    for (x, y) in ((2, 3), (9, 1), (12, 9), (5, 12), (14, 14)):
        f.ellipse((x - 2, y - 1, x + 2, y + 1), 3 if (x + y) % 3 == 0 else 1)
    f.line([(0, 7), (4, 6), (9, 8), (15, 6)], 1)
    ts['FLOORF'] = (f.grid(), 0)
    t = Canvas(16, 16, 2)
    t.rect(0, 0, 15, 2, 3)
    for x in range(16):
        if (x * 5) % 7 < 2:
            t.px(x, 0, 0)
        t.px(x, 3, 1 if x % 3 else 3)
    for (x, y) in ((3, 8), (11, 11), (7, 14)):
        t.ellipse((x - 2, y - 1, x + 2, y + 1), 1)
    ts['FLOOR'] = (t.grid(), 0)
    c = Canvas(16, 16, 2)
    c.rect(0, 13, 15, 15, 1)
    for x in (2, 7, 12):
        c.line([(x, 12), (x + 1, 15)], 1)
    c.rect(0, 0, 15, 0, 3)
    ts['CEIL'] = (c.grid(), 0)
    ts['CEILB'] = (c.grid(), 0)
    root = Canvas(16, 16)
    for x0 in (3, 11):
        root.line([(x0, 0), (x0 - 1, 5), (x0 + 1, 9), (x0, 12)], 2)
        root.px(x0 + 1, 3, 1)
    ts['ROOTS'] = (root.grid(), 0)
    ts['BLK'] = (TW.block('stone'), 0)
    ts['WALL'] = (TW.bricks(4), 0)
    ledges(ts, 0)
    ts['STUMPT'] = (TW.stump(True), 0); ts['STUMP'] = (TW.stump(False), 0)
    ts['LANTERN'] = (ts['SKY'][0], 0)
    ts['WTOP'] = (TW.water(True), 3); ts['WATER'] = (TW.water(False), 3)
    # glowing mushrooms (BG3) and back-wall specks (BG1 c3, dark on black)
    m = Canvas(16, 16)
    m.ellipse((1, 6, 9, 12), 3); m.rect(1, 9, 9, 10, 2); m.rect(4, 10, 5, 15, 2)
    m.ellipse((10, 10, 15, 14), 2); m.rect(12, 13, 12, 15, 2); m.px(3, 7, 2); m.px(6, 8, 2)
    ts['SHROOM'] = (m.grid(), 3)
    for i in range(4):
        w = Canvas(16, 16)
        for k in range(3):
            x, y = h32(i, k, 9) % 15, h32(k, i, 9) % 15
            w.px(x, y, 3); w.px(x + 1, y, 3)
            if k == 0:
                w.line([(x, y), (x + 3, y + 2)], 3)
        ts['BACK%d' % i] = (w.grid(), 1)
    cr = Canvas(16, 16)
    cr.poly([(6, 15), (8, 3), (10, 15)], 2); cr.poly([(2, 15), (3, 8), (6, 15)], 3); cr.poly([(10, 15), (13, 6), (14, 15)], 3)
    cr.line([(8, 4), (8, 14)], 3)
    ts['CRYSTAL'] = (cr.grid(), 3)


def underwater(ts, key):
    # rock / bed (BG0), weeds or coral (BG3), light shafts + bubbles (BG1 c3)
    rock = Canvas(16, 16, 1)
    for (x0, y0, x1, y1) in ((-3, -2, 9, 8), (8, -3, 19, 6), (-2, 7, 7, 17), (6, 5, 17, 17)):
        rock.ellipse((x0, y0, x1, y1), 2)
        rock.ellipse((x0 + 2, y0 + 1, x0 + (x1 - x0) // 2, y0 + (y1 - y0) // 3 + 1), 3)
    for (x0, y0) in ((0, 0), (16, 0), (0, 16), (16, 16)):
        pass
    ts['BLK'] = (rock.grid(), 0)
    ts['FLOORF'] = (rock.grid(), 0)
    sand = Canvas(16, 16, 2)
    for x in range(16):
        top = 1 + (h32(x // 4, 1) % 2)
        sand.rect(x, 0, x, top - 1, 0)
        sand.px(x, top, 3)
    for (x, y) in ((4, 8), (11, 6), (8, 12), (2, 13)):
        sand.px(x, y, 1); sand.px(x + 1, y, 3)
    ts['FLOOR'] = (sand.grid(), 0)
    ts['CEIL'] = (TW.remap(rock.grid(), {}), 0)
    ts['WALL'] = (rock.grid(), 0)
    weed = Canvas(16, 16)
    if key == 'CORAL':
        for x0, h in ((3, 12), (9, 15), (13, 9)):
            weed.line([(x0, 15), (x0, 15 - h)], 2, w=2)
            for k in range(0, h, 4):
                weed.line([(x0, 15 - k), (x0 - 2, 13 - k)], 3)
                weed.line([(x0 + 1, 15 - k), (x0 + 3, 12 - k)], 2)
        pal_w = 3
    else:
        for x0, h in ((2, 14), (7, 10), (12, 15)):
            for y in range(16 - h, 16):
                xx = x0 + (1 if (y // 3) % 2 else 0)
                weed.px(xx, y, 2); weed.px(xx + 1, y, 3 if y % 3 else 1)
        pal_w = 3
    ts['WEED'] = (weed.grid(), pal_w)
    for i in range(3):
        s = Canvas(16, 16)
        for k in range(16):
            x = (k + i * 5) % 16
            if (k // 2) % 2 == 0:
                s.px(x, k, 3)
        ts['SHAFT%d' % i] = (s.grid(), 1)
    b = Canvas(16, 16)
    b.ellipse((3, 3, 7, 7), 0, outline=3); b.ellipse((10, 9, 12, 11), 0, outline=3); b.px(4, 4, 2)
    ts['BUBBLES'] = (b.grid(), 1)
    ledges(ts, 0)
    ts['STUMPT'] = (TW.stump(True), 0); ts['STUMP'] = (TW.stump(False), 0)
    ts['LANTERN'] = (ts['SKY'][0], 0)
    ts['WTOP'] = (TW.water(True), 3); ts['WATER'] = (TW.water(False), 3)
    # coral/urchin thorns
    u = Canvas(16, 16)
    u.ellipse((2, 7, 13, 18), 1)
    for a in range(0, 360, 30):
        import math
        u.line([(8, 12), (8 + 7 * math.cos(math.radians(a)), 12 - 9 * math.sin(math.radians(a)))], 1)
    u.ellipse((5, 9, 10, 14), 2); u.px(6, 10, 3)
    ts['THORN'] = (u.grid(), 3)


def house(ts, key):
    # floorboards (BG0 wood), stone/iron (BG3), wall pattern (BG1 c3, sparse on the backdrop)
    fl = Canvas(16, 16, 2)
    fl.rect(0, 0, 15, 0, 3); fl.rect(0, 5, 15, 5, 1); fl.rect(0, 6, 15, 6, 3); fl.rect(0, 10, 15, 10, 1)
    fl.rect(0, 11, 15, 11, 3); fl.rect(0, 15, 15, 15, 1)
    fl.rect(11, 1, 11, 4, 1); fl.rect(4, 12, 4, 14, 1); fl.px(2, 2, 1); fl.px(13, 8, 1)
    ts['FLOOR'] = (fl.grid(), 0)
    ff = Canvas(16, 16, 1)
    ff.rect(0, 0, 15, 4, 2); ff.rect(0, 0, 15, 0, 3); ff.rect(0, 10, 15, 14, 2); ff.rect(0, 10, 15, 10, 3)
    ff.rect(6, 1, 6, 4, 1); ff.rect(13, 11, 13, 14, 1)
    ts['FLOORF'] = (ff.grid(), 0)
    ce = Canvas(16, 16, 2)
    ce.rect(0, 0, 15, 11, 2); ce.rect(0, 10, 15, 11, 3); ce.rect(0, 12, 15, 13, 1); ce.rect(0, 14, 15, 15, 0)
    ce.line([(0, 4), (15, 4)], 1)
    for x in (3, 11):
        ce.px(x, 7, 1)
    ts['CEIL'] = (ce.grid(), 0)
    ts['BLK'] = (TW.block('stone'), 3)
    ts['WALL'] = (TW.bricks(4), 3)
    sh = Canvas(16, 16)
    sh.rect(0, 0, 15, 6, 2); sh.rect(0, 0, 15, 0, 3); sh.rect(0, 6, 15, 6, 1)
    sh.line([(2, 7), (6, 11)], 1); sh.line([(3, 7), (3, 8)], 1)
    ts['SHELF'] = (sh.grid(), 0)
    wn = Canvas(16, 16, 1)                     # wainscot: a dado rail over dark panels (lower wall, wood palette)
    wn.rect(0, 0, 15, 1, 3); wn.rect(0, 2, 15, 2, 2); wn.rect(0, 3, 15, 3, 0)
    wn.rect(2, 6, 13, 14, 2); wn.rect(3, 7, 13, 14, 1); wn.line([(2, 6), (13, 6)], 3)
    ts['WAINS'] = (wn.grid(), 0)
    ledges(ts, 0, style='beam')
    ts['STUMPT'] = (TW.stump(True), 0); ts['STUMP'] = (TW.stump(False), 0)
    ts['LANTERN'] = (ts['SKY'][0], 0)
    ts['WTOP'] = (TW.water(True), 3); ts['WATER'] = (TW.water(False), 3)
    # wall motifs (each house has its own; all are in BG1 colour 3 and sparse so carrot holes stay invisible)
    motifs = {}
    m1 = Canvas(16, 16); m1.line([(0, 0), (0, 15)], 3); m1.line([(8, 0), (8, 15)], 3); m1.px(4, 6, 3); m1.px(12, 11, 3)
    motifs['HOUSE1'] = m1
    m2 = Canvas(16, 16); m2.line([(0, 0), (15, 0)], 3); m2.line([(0, 0), (0, 15)], 3); m2.line([(0, 8), (15, 8)], 3); m2.line([(8, 0), (8, 8)], 3)
    motifs['HOUSE2'] = m2
    m3 = Canvas(16, 16); m3.poly([(8, 3), (12, 8), (8, 13), (4, 8)], 0, outline=3); m3.px(8, 8, 3)
    motifs['HOUSE3'] = m3
    m4 = Canvas(16, 16); m4.rect(0, 0, 15, 15, 0); m4.line([(0, 0), (15, 0)], 3); m4.line([(0, 0), (0, 15)], 3); m4.line([(0, 5), (15, 5)], 3); m4.line([(0, 10), (15, 10)], 3); m4.line([(5, 0), (5, 15)], 3); m4.line([(10, 0), (10, 15)], 3)
    motifs['HOUSE4'] = m4
    m5 = Canvas(16, 16); m5.line([(0, 0), (15, 0)], 3); m5.line([(0, 8), (15, 8)], 3); m5.px(2, 2, 3); m5.px(13, 2, 3); m5.px(2, 10, 3); m5.px(13, 10, 3)
    motifs['HOUSE5'] = m5
    m6 = Canvas(16, 16); m6.line([(0, 15), (15, 0)], 3); m6.line([(4, 15), (15, 4)], 3); m6.px(3, 3, 3)
    motifs['HOUSE6'] = m6
    m7 = Canvas(16, 16); m7.ellipse((5, 4, 10, 11), 0, outline=3); m7.px(7, 6, 3)
    motifs['HOUSE7'] = m7
    m8 = Canvas(16, 16); m8.line([(0, 0), (0, 15)], 3); m8.px(8, 8, 3)
    motifs['HOUSE8'] = m8
    for k, mc in motifs.items():
        ts['MOTIF_' + k] = (mc.grid(), 1)
    # props: window (moon/storm outside), picture frame, broom, pipe, bell, mirror
    win = Canvas(32, 32)
    win.rect(2, 2, 29, 29, 1); win.rect(4, 4, 27, 27, 0); win.rect(4, 4, 27, 27, 3)
    win.line([(15, 4), (15, 27)], 1); win.line([(4, 15), (27, 15)], 1)
    win.ellipse((7, 6, 13, 12), 2)
    win.rect(0, 28, 31, 30, 1)
    put_piece(ts, 'WINDOW', win, 1)
    fr = Canvas(16, 32)
    fr.rect(1, 2, 14, 21, 2); fr.rect(3, 4, 12, 19, 1); fr.ellipse((5, 6, 10, 12), 3); fr.ellipse((4, 12, 11, 19), 3)
    fr.line([(8, 0), (4, 2)], 2); fr.line([(8, 0), (12, 2)], 2)
    put_piece(ts, 'FRAME', fr, 0)
    pipe = Canvas(16, 32)
    pipe.rect(5, 0, 10, 31, 2); pipe.line([(5, 0), (5, 31)], 1); pipe.line([(6, 0), (6, 31)], 3); pipe.line([(10, 0), (10, 31)], 1)
    for y in (6, 22):
        pipe.rect(3, y, 12, y + 3, 2); pipe.line([(3, y), (12, y)], 3); pipe.line([(3, y + 3), (12, y + 3)], 1)
    pipe.ellipse((2, 12, 13, 19), 1); pipe.ellipse((4, 13, 11, 18), 3); pipe.line([(7, 15), (10, 14)], 1)
    put_piece(ts, 'PIPE', pipe, 3)
    broom = Canvas(16, 32)
    broom.line([(9, 0), (7, 20)], 1, w=2); broom.line([(9, 0), (7, 20)], 2)
    broom.poly([(3, 31), (5, 20), (10, 20), (13, 31)], 2); broom.line([(5, 21), (10, 21)], 1)
    for x in (5, 7, 9, 11):
        broom.line([(x, 23), (x - 1 if x < 8 else x + 1, 31)], 3)
    put_piece(ts, 'BROOM', broom, 0)
    mir = Canvas(16, 32)
    mir.ellipse((1, 1, 14, 30), 2); mir.ellipse((3, 3, 12, 28), 1); mir.line([(5, 8), (9, 4)], 3); mir.line([(5, 12), (10, 7)], 3)
    put_piece(ts, 'MIRROR', mir, 3)
    bl = Canvas(16, 32)
    bl.line([(8, 0), (8, 10)], 1)
    bl.ellipse((3, 10, 12, 24), 2); bl.rect(2, 20, 13, 24, 2); bl.line([(4, 13), (5, 21)], 3); bl.rect(7, 25, 8, 27, 1)
    bl.rect(2, 23, 13, 24, 1)
    put_piece(ts, 'SMALLBELL', bl, 0)
    # more furniture so the rooms look lived in: a wall clock, a hanging lamp, a shelf with jars and a book row
    ck = Canvas(16, 32)
    ck.rect(3, 0, 12, 23, 1); ck.rect(4, 1, 11, 22, 2); ck.ellipse((4, 2, 11, 9), 3); ck.ellipse((5, 3, 10, 8), 0)
    ck.ellipse((5, 3, 10, 8), 3); ck.line([(7, 4), (7, 6)], 1); ck.line([(7, 6), (9, 6)], 1)
    ck.rect(6, 11, 9, 19, 1); ck.line([(7, 12), (8, 17)], 3); ck.ellipse((6, 16, 9, 19), 3)
    ck.rect(2, 23, 13, 24, 1); ck.line([(4, 1), (11, 1)], 3)
    put_piece(ts, 'CLOCK', ck, 0)
    lp = Canvas(16, 32)
    lp.line([(7, 0), (7, 14)], 1); lp.line([(8, 0), (8, 14)], 1)
    lp.poly([(2, 22), (5, 14), (10, 14), (13, 22)], 2); lp.line([(2, 22), (13, 22)], 1); lp.line([(5, 14), (10, 14)], 1)
    lp.line([(4, 21), (6, 15)], 3); lp.ellipse((6, 21, 9, 25), 3)
    put_piece(ts, 'LAMPH', lp, 0)
    sj = Canvas(32, 16)
    sj.rect(0, 11, 31, 12, 2); sj.line([(0, 11), (31, 11)], 3); sj.line([(0, 13), (31, 13)], 1)
    sj.line([(3, 13), (3, 15)], 1); sj.line([(28, 13), (28, 15)], 1)
    for (x0, h, k) in ((2, 6, 0), (6, 8, 1), (10, 5, 0)):
        sj.rect(x0, 11 - h, x0 + 2, 10, 1 if k else 2); sj.px(x0 + 1, 11 - h, 3)
    sj.ellipse((15, 4, 21, 10), 1); sj.ellipse((16, 5, 20, 9), 2); sj.rect(17, 2, 19, 4, 1); sj.px(17, 6, 3)
    sj.ellipse((23, 6, 29, 10), 1); sj.rect(24, 4, 28, 6, 1); sj.px(25, 7, 3)
    put_piece(ts, 'SHELFJ', sj, 0)


# ------------------------------------------------------------------ sky / background pieces per world
def sky(ts, key):
    if key in ('PARK', 'CANOPY', 'RIVER', 'TEA', 'SEA', 'FLOOD'):
        put_piece(ts, 'CLOUD', TW.cloud_piece(3, 2), 1)
        put_piece(ts, 'CLOUDS', TW.cloud_piece(2, 1), 1)
    if key in ('PARK', 'CANOPY'):
        put_piece(ts, 'HILLS', rim(taper(TW.hills_band(8, 3, 1), 14)), 1)
        put_piece(ts, 'TREE', TW.tree_piece('round'), 3)
        put_piece(ts, 'BUSH', TW.bush_piece(), 3)
        put_piece(ts, 'LAMP', TW.lamp_piece(), 0)
        put_piece(ts, 'BENCH', TW.bench_piece(), 0)
        if key == 'CANOPY':
            can = Canvas(64, 96)
            for (x, y, r) in ((8, 24, 12), (27, 13, 14), (46, 22, 12), (61, 14, 11), (-3, 14, 11), (67, 24, 12),
                              (18, 34, 9), (38, 36, 10), (56, 38, 9), (2, 38, 8)):
                can.ellipse((x - r, y - r, x + r, y + r), 3)
            can.rect(0, 30, 63, 95, 3)
            g = can.grid()
            for y in range(96):
                for x in range(64):
                    if g[y][x] == 3 and (y == 0 or g[y - 1][x] == 0):
                        can.px(x, y, 2)
                        if x + 1 < 64 and g[y][x + 1] == 3:
                            can.px(x + 1, y, 2)
            for (x, y) in ((12, 50), (40, 58), (24, 70), (54, 80), (6, 86), (34, 90)):
                can.ellipse((x - 4, y - 2, x + 4, y + 2), 2)
                can.ellipse((x - 3, y - 1, x + 3, y + 3), 3)
            put_piece(ts, 'FARCANOPY', can, 1)
    if key == 'RIVER':
        tl = Canvas(128, 48)
        for (x, y, r) in ((6, 22, 9), (18, 16, 11), (32, 22, 8), (44, 12, 12), (58, 20, 9), (70, 24, 7), (84, 14, 12),
                          (98, 20, 10), (112, 16, 11), (124, 22, 9), (-4, 16, 10), (132, 18, 10)):
            tl.ellipse((x - r, y - r, x + r, y + r + 2), 3)
        tl.rect(0, 26, 127, 47, 3)
        g = tl.grid()
        for y in range(48):
            for x in range(128):
                if g[y][x] == 3 and (y == 0 or g[y - 1][x] == 0):
                    tl.px(x, y, 2)
        for x0 in (20, 64, 100):          # a far wooden footbridge and two willows' drooping strands
            tl.line([(x0, 30), (x0 + 3, 44)], 2)
        tl.rect(52, 34, 80, 35, 2); tl.line([(54, 36), (54, 44)], 2); tl.line([(78, 36), (78, 44)], 2)
        put_piece(ts, 'TREELINE', rim(taper(tl, 12)), 1)
        rd = Canvas(16, 16)
        for x, top in ((2, 3), (6, 0), (10, 5), (13, 2)):
            rd.line([(x, top + 3), (x, 15)], 1)
            rd.rect(x - 1, top, x + 1, top + 4, 2); rd.px(x - 1, top, 3)
        put_piece(ts, 'REEDS', rd, 0)
        put_piece(ts, 'BUSH', TW.bush_piece(), 0)
    if key == 'TEMPLE':
        sil = town_skyline()
        put_piece(ts, 'TOWN', sil, 3)
        put_piece(ts, 'MOON', TW.moon_piece(False), 1)
        for i in range(4):
            ts['STARS%d' % i] = (TW.stars_tile(i * 7 + 1), 1)
        put_piece(ts, 'PAGODA', pagoda(), 0)
    if key == 'TEA':
        put_piece(ts, 'MOUNT', taper(mountains(), 8), 1)
        rows_ = Canvas(64, 32)
        for k, y in enumerate((4, 12, 20)):
            for x in range(-8, 72, 10):
                xx = x + (5 if k % 2 else 0)
                rows_.ellipse((xx, y, xx + 9, y + 8), 2)
            for x in range(64):
                rows_.px(x, y + 8, 1)
        g = rows_.grid()
        for y in range(32):
            for x in range(64):
                if g[y][x] == 2 and (x * 3 + y) % 9 == 0:
                    rows_.px(x, y, 3)
        put_piece(ts, 'TEAROWS', rows_, 3)
        put_piece(ts, 'BUSH', TW.bush_piece(), 3)
        put_piece(ts, 'LAMP', stone_lantern(), 0)
    if key == 'HARBOR':
        put_piece(ts, 'DOCKS', harbor_skyline(), 1)
        put_piece(ts, 'SUN', sunset(), 1)
        put_piece(ts, 'BOLLARD', bollard(), 0)
    if key == 'SNOW':
        put_piece(ts, 'MOUNT', taper(mountains(snow=True), 8), 1)
        put_piece(ts, 'PINE', TW.tree_piece('pine'), 3)
        put_piece(ts, 'MOON', TW.moon_piece(True), 1)
        for i in range(4):
            ts['STARS%d' % i] = (TW.stars_tile(i * 5 + 2), 1)
        put_piece(ts, 'LAMP', TW.lamp_piece(), 0)
    if key == 'SEA':
        put_piece(ts, 'PALM', palm(), 1)
        sea = Canvas(64, 32)
        sea.rect(0, 12, 63, 31, 3)
        for y, step, off in ((14, 9, 0), (18, 13, 5), (23, 7, 2), (28, 11, 6)):
            for x in range(off, 64, step):
                sea.line([(x, y), (x + 2, y)], 2)
        sea.line([(0, 12), (63, 12)], 2)
        sea.ellipse((40, 4, 52, 12), 2); sea.rect(36, 10, 58, 12, 2)     # a far island
        put_piece(ts, 'FARSEA', sea, 3)
        put_piece(ts, 'SHELL', shells(), 0)
        put_piece(ts, 'SUN', sun_disc(), 2)
    if key in ('STORM', 'YARD', 'FLOOD'):
        put_piece(ts, 'DEADTREE', deadtree(), 0)
        put_piece(ts, 'STORMCLOUD', storm_cloud(), 1)
        for i in range(3):
            r = Canvas(16, 16)
            for k in range(2):
                x, y = h32(i, k, 4) % 12 + 3, h32(k, i, 4) % 8
                r.line([(x, y), (x - 2, y + 6)], 3)
            ts['RAIN%d' % i] = (r.grid(), 1)
        put_piece(ts, 'HILLS', taper(TW.hills_band(8, 3, 3, rim=False), 14), 1)
        put_piece(ts, 'HOME', far_home(), 1)


def pagoda():
    c = Canvas(32, 48)
    c.rect(13, 0, 18, 6, 1)
    for k, y in enumerate((6, 18, 30)):
        half = 10 + k * 3
        c.poly([(16 - half - 3, y + 8), (16 - half + 2, y + 3), (16 + half - 2, y + 3), (16 + half + 3, y + 8)], 1)
        c.line([(16 - half - 3, y + 8), (16 + half + 3, y + 8)], 3)
        c.rect(16 - half + 4, y + 9, 16 + half - 4, y + 12 + (6 if k == 2 else 0), 2)
        for x in range(16 - half + 6, 16 + half - 4, 4):
            c.rect(x, y + 10, x + 1, y + 12, 3)
    c.rect(4, 47, 27, 47, 1)
    return c


def mountains(snow=False):
    c = Canvas(64, 48)
    for (px, py, w) in ((14, 4, 30), (44, 14, 26), (64, 8, 22), (-2, 16, 20)):
        c.poly([(px - w, 47), (px, py), (px + w, 47)], 3)
        cap = 8
        c.poly([(px - cap * w // 30, py + cap), (px, py), (px + cap * w // 30, py + cap)], 2)
        if snow:
            for x in range(px - 3, px + 4, 2):
                c.px(x, py + cap + 1, 2)
    return c


def stone_lantern():
    c = Canvas(16, 48)
    c.poly([(2, 18), (8, 12), (14, 18)], 2); c.line([(2, 18), (14, 18)], 1); c.line([(8, 12), (14, 18)], 1)
    c.rect(4, 19, 11, 26, 2); c.rect(6, 21, 9, 24, 3); c.rect(4, 26, 11, 27, 1)
    c.rect(6, 28, 9, 43, 2); c.line([(9, 28), (9, 43)], 1); c.rect(3, 44, 12, 47, 2); c.line([(3, 47), (12, 47)], 1)
    c.px(8, 11, 1)
    return c


def town_skyline():
    """lantern street town, 64x48, tiles seamlessly, BG palette 3 (black / dark grey / light grey, the cobble
    palette): a far row of plain dark-grey blocks with a few light windows, in front of it three black houses
    with tiled roofs (dark-grey ridge line) and light 2x2 windows in a regular grid.  Depth comes from the two
    values; no outlines, no backdrop-coloured cuts."""
    W, H = 64, 48
    g = [[0] * W for _ in range(H)]

    def put(x, y, v):
        if 0 <= y < H:
            g[y][x % W] = v
    far = [(0, 9, 14), (9, 8, 9), (17, 10, 16), (27, 7, 11), (34, 10, 15), (44, 8, 8), (52, 12, 13)]
    for (x0, w, top) in far:
        for x in range(x0, x0 + w):
            for y in range(top, H):
                put(x, y, 2)
        if w >= 9:                                      # a low gable on the wider far blocks
            for d in range(3):
                for x in range(x0 + 1 + d, x0 + w - 1 - d):
                    put(x, top - 1 - d, 2)
        for wy in range(top + 3, 24, 5):                # a few lit windows, never touching
            for wx in range(x0 + 2, x0 + w - 1, 3):
                if h32(wx, wy, 11) % 5 == 0:
                    put(wx, wy, 3)
    near = [(1, 18, 25), (23, 16, 29), (43, 19, 23)]
    for (x0, w, top) in near:
        for d in range(6):                              # roof: short ridge, eaves 2 px wider than the walls
            for x in range(x0 + 1 - (d * 3) // 5, x0 + w - 1 + (d * 3) // 5):
                put(x, top + d, 1)
        for x in range(x0 + 2, x0 + w - 2):
            put(x, top, 2)                              # ridge catches a little light
        for y in range(top + 6, H):
            for x in range(x0, x0 + w):
                put(x, y, 1)
        for wy in range(top + 9, H - 2, 7):              # 2x2 windows in a regular grid
            for wx in range(x0 + 3, x0 + w - 3, 5):
                if h32(wx, wy, 4) % 3:
                    for dx in (0, 1):
                        for dy in (0, 1):
                            put(wx + dx, wy + dy, 3)
    c = Canvas(W, H)
    for y in range(H):
        for x in range(W):
            if g[y][x]:
                c.px(x, y, g[y][x])
    return c


def harbor_skyline():
    """far town in colour 3 (hazy purple), near crane / warehouse / ship in black with white lights: two depths"""
    c = Canvas(128, 48)
    for (x0, w, top) in ((0, 10, 26), (9, 8, 20), (16, 12, 28), (27, 6, 18), (32, 14, 24), (45, 9, 30), (53, 7, 22),
                         (59, 12, 27), (70, 8, 19), (77, 13, 25), (89, 9, 29), (97, 7, 21), (103, 12, 26), (114, 14, 23)):
        c.rect(x0, top, x0 + w, 47, 3)
        if w > 8 and top % 2 == 0:
            c.poly([(x0, top), (x0 + w // 2, top - 4), (x0 + w, top)], 3)
        for wy in range(top + 3, 46, 5):
            for wx in range(x0 + 2, x0 + w - 1, 3):
                if h32(wx, wy, 9) % 5 == 0:
                    c.px(wx, wy, 2)
    # near: one big crane
    c.rect(10, 4, 12, 47, 1); c.rect(0, 4, 46, 6, 1); c.line([(11, 4), (4, 0)], 1); c.line([(11, 4), (34, 0)], 1)
    for y in range(8, 46, 5):
        c.line([(10, y), (12, y + 4)], 3)
    c.line([(36, 7), (36, 20)], 1); c.rect(33, 20, 39, 24, 1); c.px(45, 4, 2); c.px(0, 4, 2)
    # near: warehouse with lit windows and a lit roof edge
    c.rect(44, 30, 80, 47, 1); c.poly([(44, 30), (53, 23), (62, 30)], 1); c.poly([(62, 30), (71, 23), (80, 30)], 1)
    c.line([(44, 30), (53, 23), (62, 30), (71, 23), (80, 30)], 2)
    for x in range(47, 78, 5):
        c.rect(x, 35, x + 1, 37, 2)
    # near: a ship with a funnel and portholes
    c.poly([(86, 37), (127, 37), (122, 47), (90, 47)], 1); c.rect(96, 29, 116, 37, 1); c.rect(104, 21, 108, 29, 1)
    c.line([(86, 37), (127, 37)], 2); c.rect(104, 24, 108, 24, 2)
    for x in range(99, 115, 4):
        c.px(x, 32, 2)
    c.rect(14, 38, 40, 47, 1); c.rect(20, 32, 26, 38, 1); c.line([(14, 38), (40, 38)], 2)
    return c


def sunset():
    c = Canvas(32, 16)
    c.pieslice = None
    from PIL import ImageDraw
    c.d.pieslice((2, 2, 29, 29), 180, 360, fill=2)
    for y in (9, 12):
        c.line([(0, y), (31, y)], 0)
    return c


def sun_disc():
    c = Canvas(32, 32)
    c.ellipse((4, 4, 27, 27), 2)
    for y in (16, 20, 23):
        c.line([(0, y), (31, y)], 0)
    return c


def bollard():
    c = Canvas(16, 16)
    c.rect(4, 6, 11, 15, 2); c.line([(4, 6), (4, 15)], 3); c.line([(11, 6), (11, 15)], 1)
    c.rect(3, 4, 12, 6, 2); c.line([(3, 4), (12, 4)], 3); c.line([(3, 7), (12, 7)], 1)
    c.line([(0, 11), (4, 9)], 1); c.line([(11, 9), (15, 12)], 1)
    return c


def palm():
    c = Canvas(32, 48)
    for k, y in enumerate(range(14, 48, 4)):
        x = 15 + (k // 3)
        c.rect(x, y, x + 3, y + 3, 1)
        c.px(x + 1, y + 1, 2)
    for (dx, dy) in ((-15, 6), (-12, -2), (-2, -8), (9, -6), (15, 3), (12, 10), (-10, 12)):
        pts = [(17, 13), (17 + dx // 2, 13 + dy // 2 - 3), (17 + dx, 13 + dy)]
        c.line(pts, 3, w=3)
        c.line(pts, 1)
    c.ellipse((13, 11, 21, 17), 1)
    c.px(15, 13, 2)
    return c


def shells():
    c = Canvas(16, 16)
    c.pieslice = None
    c.d.pieslice((2, 8, 9, 15), 180, 360, fill=3)
    for x in (3, 5, 7):
        c.line([(5, 15), (x, 9)], 2)
    c.ellipse((11, 12, 14, 14), 2)
    return c


def deadtree():
    c = Canvas(32, 48)
    c.line([(16, 47), (15, 10)], 1, w=3)
    for a, b in (((15, 30), (5, 20)), ((15, 22), (26, 10)), ((15, 14), (9, 4)), ((22, 14), (28, 12)), ((8, 23), (3, 22))):
        c.line([a, b], 1, w=2)
    c.line([(16, 47), (15, 12)], 2)
    return c


def storm_cloud():
    c = Canvas(48, 16)
    for (x, y, r) in ((8, 8, 8), (20, 5, 9), (34, 7, 9), (44, 10, 6)):
        c.ellipse((x - r, y - r, x + r, y + r), 1)
    g = c.grid()
    for y in range(16):
        for x in range(48):
            if g[y][x] == 1 and y < 4:
                c.px(x, y, 3)
    return c


def far_home():
    """the house on the hill: Barry's home, visible far away in world 8 (a lit window)"""
    c = Canvas(32, 32)
    c.poly([(2, 14), (16, 2), (30, 14)], 1)
    c.rect(5, 14, 27, 31, 1)
    c.rect(19, 18, 23, 23, 3); c.rect(9, 18, 13, 23, 3)
    c.rect(22, 4, 25, 10, 1)
    return c


# ------------------------------------------------------------------ the dresser
def dress(m, mid, key):
    fam = FAMILY[key]
    W = m.w
    raw = m.g
    norm = [[None] * W for _ in range(13)]
    for r in range(13):
        for c in range(W):
            n = raw[r][c]
            if n == 'SAND00':
                n = 'GRASS'
            elif n.startswith(('REEDS', 'HILL', 'TEA0', 'PALM', 'PINE', 'DEAD', 'PAGODA', 'MOON', 'SUN', 'BOAT',
                               'STAR', 'RAIN', 'CLOUD', 'BUSH')):
                n = 'SKY'
            norm[r][c] = n
    solid = lambda r, c: (c < 0 or c >= W) and r >= 11 or 0 <= c < W and 0 <= r < 13 and norm[r][c] in (
        'GRASS', 'DIRT', 'STONE', 'BOXB', 'BOXT', 'USED', 'LOG', 'STUMPT', 'STUMP', 'THORN', 'BURROW', 'TUBE', 'LOGJ',
        'LOGJL', 'LOGJR', 'EMBER', 'EMBERD', 'WATERT', 'WATER')
    ground = lambda r, c: (c < 0 or c >= W) or norm[r][c] in ('GRASS', 'DIRT', 'STONE')
    out = [['SKY'] * W for _ in range(13)]
    plug_col = None
    for r in range(13):
        for c in range(W):
            if norm[r][c] == 'PLUG':
                plug_col = c
    for r in range(13):
        for c in range(W):
            n = norm[r][c]
            alt = '2' if h32(c, r, 7) % 3 == 0 else ''
            if n in ('GRASS', 'DIRT'):
                above = r > 0 and solid(r - 1, c) and norm[r - 1][c] not in ('BOXB', 'BOXT', 'USED')
                if key == 'TEMPLE' and n == 'DIRT' and any(norm[rr][c] == 'STONE' for rr in range(r)) and                         all(norm[rr][c] in ('DIRT', 'STONE') for rr in range(next(k for k in range(r) if norm[k][c] == 'STONE'), r)):
                    out[r][c] = 'HWALL' if (r + c) % 2 == 0 else 'HWALL2'
                    continue
                base = 'FILL' if above else 'TOP'
                l, rr = ground(r, c - 1), ground(r, c + 1)
                suf = '' if l and rr else '_L' if rr else '_R' if l else '_1'
                out[r][c] = base + (suf if suf else alt)
            elif n == 'STONE':
                out[r][c] = stone_ctx(norm, r, c, W, fam, key, plug_col)
            elif n in ('LOG', 'LOGJ', 'LOGJL', 'LOGJR'):
                l = c > 0 and norm[r][c - 1] in ('LOG', 'LOGJ', 'LOGJL', 'LOGJR')
                rr = c + 1 < W and norm[r][c + 1] in ('LOG', 'LOGJ', 'LOGJL', 'LOGJR')
                if n == 'LOG':
                    out[r][c] = 'LEDGE_' + ('M' if l and rr else 'R' if l else 'L' if rr else '1')
                else:
                    out[r][c] = {'LOGJ': 'LEDGE_J', 'LOGJL': 'LEDGE_JL', 'LOGJR': 'LEDGE_JR'}[n]
            elif n in ('POLE', 'POLEL', 'POLER'):
                out[r][c] = {'POLE': 'TRUNK_C', 'POLEL': 'TRUNK_L', 'POLER': 'TRUNK_R'}[n]
            elif n in ('BOXB', 'BOXT'):
                out[r][c] = 'BOX'
            elif n == 'BONE':
                out[r][c] = 'CARROT'
            elif n == 'WATERT':
                out[r][c] = 'WTOP'
            elif n == 'BURROW':
                out[r][c] = 'MOUND'
            elif n in ('ROOFL', 'ROOFR', 'WALLL', 'WALLR'):
                out[r][c] = {'ROOFL': 'GOAL_RL', 'ROOFR': 'GOAL_RR', 'WALLL': 'GOAL_WL', 'WALLR': 'GOAL_WR'}[n]
            elif n in ('HIDDEN', 'HIDGOLD', 'SKY'):
                out[r][c] = 'SKY'
            else:
                out[r][c] = n          # USED, STUMP(T), WATER, EMBER(D), THORN, TUBE, PLUG, BELL, ARR*, D*, FENCE, LANTERN
    background(out, norm, m, mid, key, fam)
    return out


def stone_ctx(norm, r, c, W, fam, key, plug_col):
    st = lambda rr, cc: 0 <= rr < 13 and 0 <= cc < W and norm[rr][cc] == 'STONE'
    sky_above = r == 0 or norm[r - 1][c] in ('SKY', 'HIDDEN', 'HIDGOLD', 'BONE') or norm[r - 1][c].startswith(('CLOUD', 'STAR', 'MOON', 'RAIN'))
    full_col = all(st(rr, c) for rr in range(13))
    if fam == 'outdoor':
        if key == 'TEMPLE' and r + 1 < 13 and norm[r + 1][c] == 'DIRT':
            return 'ROOF'
        return 'BLK'
    if full_col or (plug_col is not None and c >= plug_col + 3):
        return 'WALL' if fam != 'water' else 'BLK'
    if fam in ('house',) and r == 0:
        return 'CEIL'
    if fam == 'under' and r <= 3 and not st(r + 1, c) and (r == 0 or not st(r - 1, c) or r == 3):
        return 'CEIL'
    if fam == 'water' and r <= 4 and not st(r + 1, c):
        return 'CEIL'
    if r >= 11 and all(st(rr, c) for rr in range(r, 13)):
        return 'FLOOR' if sky_above or not st(r - 1, c) else 'FLOORF'
    if fam == 'house' and sky_above and not st(r + 1, c):
        return 'SHELF'
    if fam == 'under' and sky_above:
        return 'FLOOR' if st(r + 1, c) else 'BLK'
    if fam == 'water' and sky_above:
        return 'FLOOR'
    return 'BLK'


def background(out, norm, m, mid, key, fam):
    W = m.w
    item_cols = set()
    for r in range(13):
        for c in range(W):
            if norm[r][c] in ('BONE', 'BOXB', 'BOXT', 'USED', 'HIDDEN', 'HIDGOLD'):
                item_cols.add(c)
    ts_names = None

    def free(c0, r0, w, h, avoid_items=True):
        for j in range(h):
            for i in range(w):
                r, c = r0 + j, c0 + i
                if not (0 <= r < 13 and 0 <= c < W) or out[r][c] != 'SKY':
                    return False
                if avoid_items and c in item_cols:
                    return False
        return True

    def place(name, c0, r0, w, h, avoid_items=True):
        if free(c0, r0, w, h, avoid_items):
            for j in range(h):
                for i in range(w):
                    out[r0 + j][c0 + i] = '%s@%d,%d' % (name, j, i)
            return True
        return False

    def on_ground(c0, w):
        """row of the cell above a flat ground run under c0..c0+w-1, or None"""
        rows = set()
        for c in range(c0, c0 + w):
            if not (0 <= c < W):
                return None
            rr = None
            for r in range(1, 13):
                if out[r][c].startswith(('TOP', 'FLOOR')) and out[r - 1][c] == 'SKY':
                    rr = r - 1
                    break
            rows.add(rr)
        if len(rows) == 1 and None not in rows:
            return rows.pop()
        return None

    def ground_pieces(name, w, h, c0, step, jitter=0):
        c = c0
        while c < W - w:
            gr = on_ground(c, w)
            if gr is not None and gr - h + 1 >= 1:
                place(name, c, gr - h + 1, w, h)
            c += step + (h32(c, 3, len(name)) % (jitter + 1) if jitter else 0)

    def band(name, w, h, r0, period=None, avoid=True, fill=None):
        """far scenery band, placed in whole blocks of w columns (the art tapers to its fill at the block edges)
        and only where no item (carrot/box) sits in the block's rows: an eaten carrot would leave a backdrop-
        coloured hole, and a carrot drawn over the band shows a backdrop square around it.  Below the band the
        last art row continues down to row 12 so pits show distant land."""
        period = period or w
        for c0 in range(0, W, period):
            cols = [c for c in range(c0, min(c0 + w, W))]
            if avoid and any(norm[r][c] in ('BONE', 'BOXB', 'BOXT', 'USED', 'HIDDEN', 'HIDGOLD')
                             for c in cols for r in range(r0, 13)):
                continue
            for c in cols:
                i = c - c0
                for j in range(h):
                    r = r0 + j
                    if out[r][c] == 'SKY':
                        out[r][c] = '%s@%d,%d' % (name, j, i)
                for r in range(r0 + h, 13):
                    if out[r][c] == 'SKY':
                        out[r][c] = '%s@%d,%d' % (name, h - 1, i) if fill is None else fill

    def sky_pieces(name, w, h, c0, step, rows_):
        k = 0
        for c in range(c0, W, step):
            place(name, c, rows_[k % len(rows_)], w, h)
            k += 1

    def scatter(names, rows_, density, seed=1):
        for r in rows_:
            for c in range(W):
                if out[r][c] == 'SKY' and h32(c, r, seed) % 100 < density:
                    out[r][c] = names[h32(c, r, seed + 1) % len(names)]

    if key in ('PARK', 'CANOPY'):
        if key == 'PARK':
            band('HILLS', 8, 3, 7, 13)
            ground_pieces('TREE', 2, 3, 9, 13, 2)
            ground_pieces('LAMP', 1, 3, 21, 26)
            ground_pieces('BENCH', 2, 1, 36, 47)
            ground_pieces('BUSH', 2, 1, 4, 11, 5)
        else:
            band('FARCANOPY', 4, 6, 7, 4, avoid=False)
        sky_pieces('CLOUD', 3, 2, 3, 17, [1, 2, 0])
        sky_pieces('CLOUDS', 2, 1, 11, 17, [4, 1, 3])
    elif key == 'RIVER':
        band('TREELINE', 8, 3, 7, 12)
        ground_pieces('REEDS', 1, 1, 3, 5, 3)
        ground_pieces('BUSH', 2, 1, 11, 9, 4)
        sky_pieces('CLOUD', 3, 2, 5, 23, [1, 0])
        sky_pieces('CLOUDS', 2, 1, 15, 23, [2])
    elif key == 'TEMPLE':
        import skyline                                # planned per map: see skyline.py
        skyline.plan(out, norm, W, sum(map(ord, mid)))
        sky_pieces('MOON', 2, 2, 10, 70, [1])         # moon and stars only in open sky
        scatter(['STARS0', 'STARS1', 'STARS2', 'STARS3'], range(0, 6), 18)
    elif key == 'TEA':
        band('MOUNT', 4, 3, 6, 4)
        band('TEAROWS', 4, 2, 9, 4)
        ground_pieces('LAMP', 1, 3, 17, 37)
        ground_pieces('BUSH', 2, 1, 6, 13, 4)
        sky_pieces('CLOUDS', 2, 1, 5, 17, [1, 3, 2])
    elif key == 'HARBOR':
        band('DOCKS', 8, 3, 7, 11)
        ground_pieces('BOLLARD', 1, 1, 7, 9, 3)
        sky_pieces('SUN', 2, 1, 9, 80, [6])
    elif key == 'SNOW':
        band('MOUNT', 4, 3, 7, 7)
        ground_pieces('PINE', 2, 3, 4, 7, 4)
        ground_pieces('LAMP', 1, 3, 29, 41)
        sky_pieces('MOON', 2, 2, 11, 64, [1])
        scatter(['STARS0', 'STARS1', 'STARS2', 'STARS3'], range(0, 6), 16)
    elif key == 'SEA':
        band('FARSEA', 4, 2, 8, 4)
        ground_pieces('PALM', 2, 3, 3, 9, 4)
        ground_pieces('SHELL', 1, 1, 3, 11, 5)
        sky_pieces('CLOUD', 3, 2, 9, 29, [1, 0])
        sky_pieces('SUN', 2, 2, 20, 90, [1])
    elif key in ('STORM', 'YARD', 'FLOOD'):
        band('HILLS', 8, 3, 7, 12)
        ground_pieces('DEADTREE', 2, 3, 7, 11, 4)
        if key == 'FLOOD':
            sky_pieces('CLOUD', 3, 2, 5, 23, [1, 0])
        else:
            sky_pieces('STORMCLOUD', 3, 1, 2, 13, [0, 1, 2])
            scatter(['RAIN0', 'RAIN1', 'RAIN2'], range(2, 8), 22)
        place('HOME', W - 14, 7, 2, 2) if key in ('FLOOD', 'YARD') else None
    elif fam == 'under':
        for r in range(13):
            for c in range(W):
                if out[r][c] == 'SKY' and r > 0 and out[r - 1][c] in ('CEIL',):
                    out[r][c] = 'ROOTS'
        ground_pieces('SHROOM', 1, 1, 5, 7, 4) if False else None
        c = 3
        while c < W:
            gr = on_ground(c, 1)
            if gr is not None:
                place('SHROOM' if h32(c, 1) % 3 else 'CRYSTAL', c, gr, 1, 1)
            c += 6 + h32(c, 2) % 5
        scatter(['BACK0', 'BACK1', 'BACK2', 'BACK3'], range(0, 13), 14)
    elif fam == 'water':
        c = 2
        while c < W:
            gr = on_ground(c, 1)
            if gr is not None:
                place('WEED', c, gr, 1, 1)
                if h32(c, 5) % 2:
                    place('WEED', c, gr - 1, 1, 1)
            c += 3 + h32(c, 2) % 4
        scatter(['SHAFT0', 'SHAFT1', 'SHAFT2'], range(0, 4), 30)
        scatter(['BUBBLES'], range(4, 10), 5, seed=3)
    elif fam == 'house':
        motif = 'MOTIF_' + key
        props = {'HOUSE1': ['BROOM', 'FRAME', 'SHELFJ', 'CLOCK'], 'HOUSE2': ['PIPE', 'SHELFJ', 'CLOCK'],
                 'HOUSE3': ['SMALLBELL', 'FRAME', 'CLOCK', 'SHELFJ'], 'HOUSE4': ['FRAME', 'SHELFJ', 'CLOCK'],
                 'HOUSE5': ['PIPE', 'CLOCK', 'PIPE', 'SHELFJ'], 'HOUSE6': ['FRAME', 'SHELFJ', 'CLOCK'],
                 'HOUSE7': ['MIRROR', 'CLOCK', 'MIRROR', 'SHELFJ'], 'HOUSE8': ['FRAME', 'CLOCK', 'SHELFJ']}[key]
        for c in range(3, W - 1, 12):                 # hanging lamps under the ceiling
            for r in range(0, 9):
                if out[r][c] != 'SKY' and r + 1 < 13 and out[r + 1][c] == 'SKY':
                    place('LAMPH', c, r + 1, 1, 2)
                    break
        c = 5
        k = 0
        while c < W - 2:
            if k % 3 == 0:
                place('WINDOW', c, 3, 2, 2)
            else:
                nm = props[k % len(props)]
                gr = on_ground(c, 1)
                if nm in ('BROOM',) and gr is not None:
                    place(nm, c, gr - 1, 1, 2)
                elif nm == 'SHELFJ':
                    place(nm, c, 5, 2, 1)
                else:
                    place(nm, c, 4, 1, 2)
            c += 7 + h32(c, 4) % 4
            k += 1
        for c in range(W):                      # wainscot along the floor, not in item columns
            if c in item_cols:
                continue
            for r in range(2, 13):
                if out[r][c].startswith('FLOOR') and out[r - 1][c] == 'SKY':
                    out[r - 1][c] = 'WAINS'
        for r in range(1, 13):
            for c in range(W):
                if out[r][c] == 'SKY' and (r + c) % 2 == 0:
                    out[r][c] = motif
