# Art pack: lays out the 128 KB CHR-ROM and the per-theme metatile tables for gen_assets.py.
#
# CHR-ROM, in 1 KB units (MMC3 banks):
#   BG_UNIT  + 4*b   one 4 KB background set per theme bank b (font and HUD tiles at the same slots in every set)
#   TITLE_UNIT       4 KB background set of the title and ending screens (font, portrait, logo, frame, stars, grass)
#   SPR_UNIT + 4*w   one 4 KB sprite set per world w (tiles 0-127 common: Barry, items, effects; 128-255 that
#                    world's enemies, each kind at a fixed slot range so one set of tile tables serves every world)
#   DATA_UNIT + k    1 KB data blocks read through $2007 while rendering is off: metatile tables (one per theme
#                    bank, 6 arrays x 128 at $7000) and the title / ending nametables
# Map header bytes 60-63 (end of the 24-byte name field): BG set unit, metatile-table unit, sprite-set unit, spare.
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'nesart'))

MTN = 128                     # metatile table stride (ids 0..127 per theme bank)
LOGIC = ['SKY', 'STONE', 'BONE', 'BOXB', 'BOXT', 'USED', 'HIDDEN', 'HIDGOLD', 'BURROW', 'EMBER', 'THORN', 'PLUG', 'BELL']
CELL_LOGIC = set(LOGIC) - {'SKY', 'STONE'}      # cells whose id the game logic tests; they keep a fixed id

MAP_IDS = ['%d-%d' % (i // 4 + 1, i % 4 + 1) for i in range(32)] + ['8-4b', '8-4c', 'room1', 'room2', 'room3', 'room4']
THEME_OF_MAP = {
    '1-1': 'PARK', '1-2': 'BURROW', '1-3': 'CANOPY', '1-4': 'HOUSE1',
    '2-1': 'RIVER', '2-2': 'POND', '2-3': 'RIVER', '2-4': 'HOUSE2',
    '3-1': 'TEMPLE', '3-2': 'TEMPLE', '3-3': 'TEMPLE', '3-4': 'HOUSE3',
    '4-1': 'TEA', '4-2': 'CELLAR', '4-3': 'TEA', '4-4': 'HOUSE4',
    '5-1': 'HARBOR', '5-2': 'HARBOR', '5-3': 'HARBOR', '5-4': 'HOUSE5',
    '6-1': 'SNOW', '6-2': 'SNOW', '6-3': 'SNOW', '6-4': 'HOUSE6',
    '7-1': 'SEA', '7-2': 'CORAL', '7-3': 'SEA', '7-4': 'HOUSE7',
    '8-1': 'STORM', '8-2': 'STORM', '8-3': 'FLOOD', '8-4': 'HOUSE8', '8-4b': 'FLOODED', '8-4c': 'YARD',
    'room1': 'ROOM', 'room2': 'ROOM', 'room3': 'ROOM', 'room4': 'ROOM',
}


def THEMES_BANK(mid):
    import worlds
    key = THEME_OF_MAP[mid]
    return worlds.THEMES[key].get('bank', key)


def world_of(mid):
    return int(mid[0]) if mid[0].isdigit() else 1


class Pack:
    pass


def table_bytes(slots):
    return b''.join(s if s is not None else bytes(16) for s in slots)


def tiles4(g, split):
    return [tuple(tuple(r) for r in t) for t in split(g, 16, 16)]


def build(G, mode='new'):
    """G = gen_assets globals.  mode 'current' keeps today's art (phase 0: new layout only)."""
    P = Pack()
    MAPS, MT, MT_ID, enc, split = G['MAPS'], G['MT'], G['MT_ID'], G['enc'], G['split_tiles']
    grid, Table, FONT_CODES = G['grid'], G['Table'], G['FONT_CODES']
    orig_solid = G['mt_solid']
    P.map_ids = MAP_IDS[:len(MAPS)]

    # ------------------------------------------------------------------ background sets + metatile tables
    banks = {}                         # name -> dict(tiles Table, entries list, index dict)

    def new_bank(name):
        t = Table()
        for code in FONT_CODES:        # font at its ASCII codes, HUD tiles at the same slots as today
            t.slots[code] = G['bg'].slots[code]
        for slot in (G['HUDDOT_TILE'], G['HUDBONE_TILE']):
            t.slots[slot] = G['bg'].slots[slot]
            if slot in t.free:
                t.free.remove(slot)
        b = dict(name=name, tab=t, entries=[], index={}, maps=[])
        banks[name] = b
        return b

    def add_entry(b, tiles, pal, solid, key=None, fixed=None):
        """tiles: 4 pixel grids or ('font', code); returns the metatile id"""
        if tiles[0] == 'font':
            ids = [tiles[1], 0, 0, 0]
        else:
            ids = [b['tab'].add([list(r) for r in t]) for t in tiles]
        k = (tuple(ids), pal, solid)
        if fixed is not None:
            while len(b['entries']) <= fixed:
                b['entries'].append(None)
            b['entries'][fixed] = k
            return fixed
        if k in b['index']:
            return b['index'][k]
        b['entries'].append(k)
        b['index'][k] = len(b['entries']) - 1
        assert len(b['entries']) <= MTN, ('too many metatiles in bank', b['name'])
        return len(b['entries']) - 1

    P.grids, P.pals, P.bank_of_map, P.theme_of_map, P.cycle = [], [], [], [], []
    P.after_storm = None
    if mode == 'current':
        b = new_bank('ALL')
        b['tab'] = G['bg']
        for n in LOGIC:
            add_entry(b, [('font', 0)] if False else _cur_tiles(G, n), G['mt_pal'][MT_ID[n]], orig_solid[MT_ID[n]], fixed=LOGIC.index(n))
        for i, L in enumerate(MAPS):
            g = []
            for r in range(len(L.g)):
                row = []
                for c in range(L.w):
                    n = L.g[r][c]
                    if n in LOGIC and n != 'STONE':
                        row.append(LOGIC.index(n))
                    else:
                        mid = MT_ID[n]
                        row.append(add_entry(b, _cur_tiles(G, n), G['mt_pal'][mid], orig_solid[mid]))
                g.append(row)
            P.grids.append(g); P.pals.append(G['THEME_PALS'][L.theme]); P.bank_of_map.append('ALL')
            P.theme_of_map.append(None)
            b['maps'].append(P.map_ids[i])
    else:
        import worlds, tiles_common as TC
        ts_cache = {}
        carrot = grid(MT['BONE'][0])                      # the carrot keeps today's pixels (E-CARROT rejected)
        for i, L in enumerate(MAPS):
            mid = P.map_ids[i]
            key = THEME_OF_MAP[mid]
            th = worlds.THEMES[key]
            bname = th.get('bank', key)
            b = banks.get(bname) or new_bank(bname)
            b['maps'].append(mid)
            if key not in ts_cache:
                ts_cache[key] = worlds.build_tileset(key)
            ts = ts_cache[key]
            look = lambda n: _ts_get(ts, n)
            if not b['entries']:                              # logic ids first, the same in every bank
                art = {'SKY': ts['SKY'], 'STONE': ts['BLK'] if 'BLK' in ts else ts['SKY'], 'BONE': (carrot, 2),
                       'BOXB': ts['BOX'], 'BOXT': ts['BOX'], 'USED': ts['USED'], 'HIDDEN': ts['SKY'],
                       'HIDGOLD': ts['SKY'], 'BURROW': ts['MOUND'], 'EMBER': ts['EMBER'], 'THORN': ts['THORN'],
                       'PLUG': ts['PLUG'], 'BELL': ts['BELL']}
                present = set()
                for j, LL in enumerate(MAPS):
                    if THEMES_BANK(P.map_ids[j]) == bname:
                        for row in LL.g:
                            present.update(row)
                if present & {'BOXB', 'BOXT', 'HIDDEN', 'HIDGOLD'}:
                    present.add('USED')
                for n in LOGIC:                               # logic art only where the bank needs it
                    gpx, pal = art[n] if (n in present or n == 'SKY') else art['SKY']
                    add_entry(b, tiles4(gpx, split), pal, orig_solid[MT_ID[n]], fixed=LOGIC.index(n))
            dressed = worlds.dress(L, mid, key)
            p3 = set()                                        # pieces drawn with BG palette 3 on this map
            g = []
            for r in range(len(L.g)):
                row = []
                for c in range(L.w):
                    raw = L.g[r][c]
                    solid = orig_solid[MT_ID[raw]]
                    if raw in CELL_LOGIC:
                        row.append(LOGIC.index(raw))
                        continue
                    v = dressed[r][c]
                    if raw == 'SKY' and v == 'SKY':
                        row.append(0)
                        continue
                    if v.startswith('D') and len(v) == 2 and v[1].isdigit():
                        row.append(add_entry(b, ('font', ord(v[1])), 1, solid))
                        continue
                    gpx, pal = look(v)
                    if pal == 3:
                        p3.add(v.split('@')[0])
                    row.append(add_entry(b, tiles4(gpx, split), pal, solid))
                g.append(row)
            P.grids.append(g)
            P.pals.append(pal_block(th, mid))
            # ENG-8 palette cycling: water highlights twinkle (BG3 colour 3 <-> colour 2) only where palette 3
            # holds nothing but water (and thorn glints), so no ground or wall art flickers
            wet = p3 & {'WATER', 'WTOP'}
            P.cycle.append(th['bg3'][1] if wet and p3 <= {'WATER', 'WTOP', 'WEED', 'FARSEA', 'THORN'} else 0)
            if mid == '8-4c':                     # Old Thunder beaten: the yard under a clearing sky
                th2 = dict(th, backdrop=0x21, bg1c3=0x31)
                P.after_storm = pal_block(th2, mid)
            P.bank_of_map.append(bname)
            P.theme_of_map.append(key)
        print('water twinkle on: %s' % ' '.join(m for m, c in zip(P.map_ids, P.cycle) if c))
    # verify: every cell keeps its collision and its logic id
    for i, L in enumerate(MAPS):
        b = banks[P.bank_of_map[i]]
        for r in range(len(L.g)):
            for c in range(L.w):
                raw = L.g[r][c]
                e = b['entries'][P.grids[i][r][c]]
                assert e[2] == orig_solid[MT_ID[raw]], ('solidity changed', P.map_ids[i], r, c, raw)
                if raw in CELL_LOGIC:
                    assert P.grids[i][r][c] == LOGIC.index(raw)
    P.banks = banks
    print('BG sets:', ', '.join('%s %d tiles/%d metatiles' % (n, b['tab'].used(), len(b['entries'])) for n, b in banks.items()))
    return P


def _cur_tiles(G, n):
    """today's metatile n as 4 pixel grids (from the BG table)"""
    i = G['MT_ID'][n]
    if n in G['DIGITS']:
        return ('font', G['mt_tiles'][i][0])
    out = []
    for t in G['mt_tiles'][i]:
        b = G['bg'].slots[t]
        out.append(tuple(tuple(((b[y] >> (7 - x)) & 1) | (((b[y + 8] >> (7 - x)) & 1) << 1) for x in range(8)) for y in range(8)))
    return out


def _ts_get(ts, name):
    if name.startswith('TS|'):
        import skyline
        return ts[name] if name in ts else skyline.compose(ts, name, _ts_get)
    if name not in ts and name.endswith('@0,0'):
        name = name[:-4]
    if name not in ts and name.endswith('2'):
        name = name[:-1]
    return ts[name]


def pal_block(th, mid):
    import tiles_common as TC
    sky = th['backdrop']
    sp2 = th['sp2_map'].get(mid, th['sp2']) if 'sp2_map' in th else th['sp2']
    return ([sky] + list(th['bg0']) + [sky, 0x0F, 0x30, th['bg1c3']] + [sky] + list(TC.ITEM_PAL) + [sky] + list(th['bg3']) +
            [sky, 0x0F, 0x30, 0x07, sky, 0x0F, 0x30, 0x16, sky] + list(sp2) + [sky, 0x0F, 0x17, 0x27])


def layout(P, G, sprite_sets, title_tab, data_blocks):
    """assembles the 128 KB CHR image.  sprite_sets: list of 8 4 KB byte strings (worlds 1-8);
    data_blocks: list of byte strings of at most 1 KB"""
    names = list(P.banks)
    P.bg_unit = {n: 4 * k for k, n in enumerate(names)}
    P.title_unit = 4 * len(names)
    P.spr_unit0 = P.title_unit + 4
    P.data_unit0 = P.spr_unit0 + 4 * len(sprite_sets)
    out = bytearray()
    for n in names:
        out += table_bytes(P.banks[n]['tab'].slots)
    out += table_bytes(title_tab.slots)
    for s in sprite_sets:
        assert len(s) == 4096
        out += s
    for d in data_blocks:
        assert len(d) <= 1024
        out += d + bytes(1024 - len(d))
    assert len(out) <= 128 * 1024, len(out)
    out += bytes(128 * 1024 - len(out))
    return bytes(out)


def mt_block(b):
    """the 6 x 128 metatile table of a bank: tl, tr, bl, br, pal, solid"""
    ent = b['entries'] + [None] * (MTN - len(b['entries']))
    cols = [[], [], [], [], [], []]
    for e in ent:
        if e is None:
            e = ((0, 0, 0, 0), 0, 0)
        (tl, tr, bl, br), pal, solid = e
        for k, v in enumerate((tl, tr, bl, br, pal, solid)):
            cols[k].append(v)
    return bytes(sum(cols, []))


def finish(G, P, mode='new'):
    """sprite sets, title table and data blocks.  Returns (sprite_sets, title_table, data_blocks, defines)"""
    data = []
    P.mt_index = {}
    for k, n in enumerate(P.banks):
        P.mt_index[n] = len(data)
        data.append(mt_block(P.banks[n]))
    if mode in ('current', 'bg'):
        spr = table_bytes(G['sp'].slots)
        sets = [spr] * 8
        title = G['port']
        P.remap = lambda t: t
    else:
        sets, P.remap = sprite_sets(G, P)
        title, nt_t, nt_e, nt_town, P.title_pal, _ = title_screens(G)
        P.nt_title_unit, P.nt_ending_unit = len(data), len(data) + 1
        P.nt_town_unit = len(data) + 2
        data += [nt_t, nt_e, nt_town]
    nunits = 4 * len(P.banks)
    defines = dict(TITLE_UNIT=nunits, SPR_UNIT0=nunits + 4, DATA_UNIT0=nunits + 4 + 4 * len(sets))
    if mode == 'new':
        defines['NT_TITLE_UNIT'] = defines['DATA_UNIT0'] + P.nt_title_unit
        defines['NT_TOWN_UNIT'] = defines['DATA_UNIT0'] + P.nt_town_unit
        defines['NT_ENDING_UNIT'] = defines['DATA_UNIT0'] + P.nt_ending_unit
    P.data_blocks = data
    return sets, title, data, defines


def collision_ref(G, P, path):
    """what the game must see in every cell after the art change: solidity and the logic id (or -1)"""
    import json
    MAPS, MT_ID, solid = G['MAPS'], G['MT_ID'], G['mt_solid']
    out = []
    for L in MAPS:
        out.append(dict(w=L.w, solid=[[solid[MT_ID[n]] for n in row] for row in L.g],
                        logic=[[LOGIC.index(n) if n in CELL_LOGIC else -1 for n in row] for row in L.g]))
    json.dump(out, open(path, 'w'))


# ---------------------------------------------------------------------------------------------- sprites
def _px(G, idx):
    b = G['sp'].slots[idx]
    return tuple(tuple(((b[y] >> (7 - x)) & 1) | (((b[y + 8] >> (7 - x)) & 1) << 1) for x in range(8)) for y in range(8))


def _tiles(g):
    """a pixel grid (multiple of 8) as row-major 8x8 tiles"""
    h, w = len(g), len(g[0])
    return [tuple(tuple(g[ty * 8 + y][tx * 8 + x] for x in range(8)) for y in range(8))
            for ty in range(h // 8) for tx in range(w // 8)]


BLANK = tuple(tuple(0 for _ in range(8)) for _ in range(8))


def sprite_sets(G, P):
    """8 sprite sets (4 KB each): tiles 0-127 common to all worlds, 128-255 the enemies of one world.
    Returns (sets, remap) and fills P.spr (array name -> tile list) and P.spr_defs (define name -> tile)."""
    import sprites as PS
    enc = G['enc']
    # --- common part: everything that is not a redrawn enemy keeps today's pixels
    common = {}                                  # pixels -> new index
    slots = [None] * 128
    slots[0] = BLANK; common[BLANK] = 0
    slots[0x5A] = _px(G, 0x5A); common[slots[0x5A]] = 0x5A          # 'Z' over the napping vacuum
    nxt = [1]

    def cadd(px):
        if px in common:
            return common[px]
        while nxt[0] < 128 and slots[nxt[0]] is not None:
            nxt[0] += 1
        assert nxt[0] < 128, 'common sprite tiles > 128'
        slots[nxt[0]] = px; common[px] = nxt[0]
        return nxt[0]
    keep_old = set()
    for k, v in G['barry_tiles'].items():
        keep_old.update(v)
    keep_old.update(G['barry_band'].values())
    for nm in ('BAL_RED', 'BAL_GOLD', 'RIG_STR', 'BASKET', 'CONF', 'STAR', 'BONE_IT', 'TREAT_IT', 'DUCK_IT', 'BARK',
               'HEDGE1', 'HEDGE2', 'ROLY1', 'ROLY2'):
        keep_old.update(G[nm])
    keep_old.update([G['SPR0_TILE'], G['DUST'], G['BOLT'], G['BUBBLE']])
    old2new = {}
    for o in sorted(keep_old):
        old2new[o] = cadd(_px(G, o))
    P.common_used = sum(1 for s in slots if s is not None)

    # --- enemy groups (redrawn art), each frame a 16x16 (or 32x8 / 32x32 / 8x8) grid
    F = PS.TABLE
    def fr(kind, i):
        return F[kind][i][0]
    groups = {
        'PIGEON': [fr('PIGEON', 0), fr('PIGEON', 1), fr('FLAPPIGEON', 0), fr('FLAPPIGEON', 1), fr('PIGEON', 2)],
        'MOLE': [fr('MOLE', 0), fr('MOLE', 1), fr('BAT', 0), fr('BAT', 1), fr('MOLE', 2)],
        'GULL': [fr('GULL', 0), fr('GULL', 1)],
        'KOI': [fr('KOI', 0), fr('KOI', 1)],
        'JELLY': [fr('JELLY', 0), fr('JELLY', 1)],
        'EMBER': [fr('EMBERPOP', 0), fr('EMBERPOP', 1)],
        'SQUIRREL': [fr('SQUIRREL', 0), fr('SQUIRREL', 1), fr('ACORN', 0)],
        'MAGPIE': [fr('MAGPIE', 0), fr('MAGPIE', 1)],
        'BURR': [fr('BURR', 0), fr('BURR', 1)],
        'ROCKET': [fr('ROCKET', 0)],
        'PLAT': [fr('PLAT', 0)],
        'SPARK': [fr('SPARK', 0)],
        'VACUUM': [fr('VACUUM', i) for i in range(4)],
        'THUNDER': [fr('THUNDER', i) for i in range(3)],
    }
    gtiles = {}                                   # group -> list of unique non-blank tiles
    gframes = {}                                  # group -> frames as lists of tile pixel tuples
    for gname, frames in groups.items():
        u = []
        fl = []
        for g in frames:
            ts = _tiles(g)
            fl.append(ts)
            for t in ts:
                if t != BLANK and t not in u:
                    u.append(t)
        gtiles[gname] = u
        gframes[gname] = fl
    # --- which world needs which group
    need = {w: set() for w in range(1, 9)}
    for i, L in enumerate(G['MAPS']):
        w = world_of(P.map_ids[i])
        burrow = L.theme == G['levels'].BURROW
        for c, r, t, p in L.objs:
            add = {1: ['MOLE' if burrow else 'PIGEON'], 2: ['GULL'], 5: ['KOI'], 6: ['JELLY'], 7: ['EMBER' if p else 'KOI'],
                   8: ['SQUIRREL'], 9: ['MAGPIE', 'BURR'], 10: ['BURR'], 11: ['ROCKET'], 13: ['THUNDER' if p == 4 else 'VACUUM'],
                   14: ['PLAT'], 15: ['SPARK'], 16: ['ROCKET']}.get(t, [])
            need[w].update(add)
    # --- pack: every group gets a fixed range in 128..255; groups of the same world never overlap
    start = {}
    order = sorted(groups, key=lambda g: -len(gtiles[g]))
    for gname in order:
        n = len(gtiles[gname])
        worlds_ = [w for w in need if gname in need[w]]
        if not worlds_:
            continue
        busy = set()
        for w in worlds_:
            for g2 in need[w]:
                if g2 in start:
                    busy.update(range(start[g2], start[g2] + len(gtiles[g2])))
        s = 128
        while any(x in busy for x in range(s, s + n)):
            s += 1
        assert s + n <= 256, ('enemy sprites do not fit', gname, [(w, sorted(need[w])) for w in worlds_])
        start[gname] = s
    # --- the sets
    sets = []
    P.enemy_used = {}
    for w in range(1, 9):
        sl = list(slots) + [None] * 128
        for gname in need[w]:
            for k, t in enumerate(gtiles[gname]):
                sl[start[gname] + k] = t
        P.enemy_used[w] = sum(1 for s in sl[128:] if s is not None)
        sets.append(b''.join(enc([list(r) for r in (s or BLANK)]) for s in sl))

    def idx(gname, t):
        return 0 if t == BLANK else start.get(gname, 0) + gtiles[gname].index(t) if gname in start else 0
    A = {}
    def frame16(gname, k):
        return [idx(gname, t) for t in gframes[gname][k]]
    A['spr_pigeon'] = sum((frame16('PIGEON', k) for k in range(5)), []) + sum((frame16('MOLE', k) for k in range(5)), [])
    A['spr_crow1'], A['spr_crow2'] = frame16('GULL', 0), frame16('GULL', 1)
    A['spr_koi'], A['spr_koi2'] = frame16('KOI', 0), frame16('KOI', 1)
    A['spr_jelly'], A['spr_jelly2'] = frame16('JELLY', 0), frame16('JELLY', 1)
    A['spr_ember'], A['spr_ember2'] = frame16('EMBER', 0), frame16('EMBER', 1)
    A['spr_squirrel'], A['spr_squirrel2'] = frame16('SQUIRREL', 0), frame16('SQUIRREL', 1)
    A['spr_magpie'], A['spr_magpie2'] = frame16('MAGPIE', 0), frame16('MAGPIE', 1)
    A['spr_burr'], A['spr_burr2'] = frame16('BURR', 0), frame16('BURR', 1)
    A['spr_rocket'] = frame16('ROCKET', 0)
    A['spr_plat'] = frame16('PLAT', 0)
    A['spr_boss_v'] = sum((frame16('VACUUM', k) for k in range(4)), [])
    A['spr_boss_c'] = sum((frame16('THUNDER', k) for k in range(3)), [])
    D = {'SPARK_TILE': frame16('SPARK', 0)[0], 'ACORN_TILE': frame16('SQUIRREL', 2)[0]}
    P.spr, P.spr_defs, P.enemy_start = A, D, start
    print('sprite sets: common %d/128, enemies per world %s' % (P.common_used, P.enemy_used))
    return sets, (lambda t: old2new[t])


# ---------------------------------------------------------------------------------------------- title and ending
def _canvas_tiles(c):
    g = c.grid()
    return [[tuple(tuple(g[ty * 8 + y][tx * 8 + x] for x in range(8)) for y in range(8)) for tx in range(c.w // 8)]
            for ty in range(c.h // 8)]


def _title_strip(add, nt, at, shrine):
    """rows 18-29 of the title (below the photo): Imado at night, scrolling past Barry, who runs inside it.  Two
    256 px screens: the Sumida riverside (moon, Skytree, bridge, sakura) and Imado shrine (torii, lantern, beckoning
    cats, shrine hall, pottery kiln).  A line of roofs runs behind both so they read as one town.
    Palette 1: black/white/grey (2 white, 3 grey).  2: dark brown/orange/cream.  3: brown/green/light green."""
    from paint import Canvas
    c = Canvas(256, 80)

    def pal(c0, c1, r0, r1, p):                      # tile columns/rows of one object -> attribute palette
        for r in range(r0 // 2, r1 // 2 + 1):
            for k in range(c0 // 2, c1 // 2 + 1):
                at[9 + r][k] = p

    def roofs(x0, x1):                               # the town far behind: low dark roofs with a few lit windows
        for x in range(x0, x1, 32):
            c.poly([(x, 71), (x + 7, 64), (x + 24, 64), (x + 31, 71)], 1)
            c.rect(x + 2, 72, x + 29, 79, 1)
            c.rect(x + 8, 74, x + 9, 76, 3); c.rect(x + 20, 74, x + 21, 76, 3)
    if not shrine:
        pal(0, 31, 0, 9, 1)
        # moon and stars
        c.ellipse((16, 4, 39, 27), 2); c.ellipse((25, 0, 46, 21), 0)
        for x, y in ((100, 5), (140, 21), (180, 9), (61, 37), (244, 13)):
            c.rect(x, y, x, y, 2)
        # Skytree
        c.rect(71, 0, 72, 15, 2)
        c.rect(66, 16, 77, 20, 2); c.rect(68, 21, 75, 23, 3)
        c.rect(69, 24, 74, 37, 3); c.rect(64, 38, 79, 42, 2); c.rect(67, 43, 76, 46, 3)
        c.poly([(68, 47), (75, 47), (83, 79), (60, 79)], 3)
        for y in range(52, 76, 8):
            c.rect(71, y, 72, y + 3, 2)
        # river: moonlit ripples on both sides of the tower
        for x in range(0, 256, 32):
            if not 48 <= x < 96:
                c.rect(x + 2, 67, x + 11, 67, 3); c.rect(x + 18, 72, x + 25, 72, 2); c.rect(x + 8, 77, x + 17, 77, 3)
        # bridge
        pal(12, 23, 4, 7, 2)
        for x in range(96, 192, 8):
            c.rect(x, 41, x + 1, 47, 2)
        c.rect(96, 39, 191, 40, 3); c.rect(96, 48, 191, 53, 2); c.rect(96, 54, 191, 55, 1)
        for x in range(96, 192, 32):
            c.rect(x, 56, x + 5, 63, 2); c.rect(x + 26, 56, x + 31, 63, 2)
            c.rect(x + 6, 56, x + 25, 57, 1)
        # sakura, in the portrait palette (1 dark brown, 2 grey, 3 pale pink)
        pal(24, 31, 2, 9, 0)
        c.poly([(217, 79), (221, 71), (220, 52), (210, 40), (214, 38), (222, 46), (222, 34), (226, 34), (226, 48),
                (235, 39), (238, 41), (227, 54), (227, 71), (232, 79)], 1)
        for box in ((194, 26, 217, 47), (204, 16, 231, 39), (223, 18, 245, 39), (232, 28, 253, 48),
                    (209, 30, 238, 47)):
            c.ellipse(box, 3)
        for k in range(46):                          # gaps and shade between the blossom clusters
            x, y = 197 + (k * 23) % 53, 20 + (k * 13) % 27
            if c.get(x, y) == 3 and c.get(x + 1, y + 1) == 3:
                c.px(x, y, 2); c.px(x + 1, y + 1, 2)
                if k % 3 == 0:
                    c.px(x + 1, y, 1)
        for x, y in ((199, 52), (207, 61), (196, 70), (213, 55), (240, 53), (249, 62), (236, 68), (203, 76),
                     (244, 75)):                     # falling petals
            c.rect(x, y, x + 1, y, 3); c.px(x + 1, y + 1, 3)
    else:
        pal(0, 31, 0, 9, 2)
        for x, y in ((100, 3), (180, 11), (250, 7)):
            c.rect(x, y, x, y, 3)
        roofs(64, 256)
        # torii gate
        c.poly([(0, 16), (12, 22), (67, 22), (79, 16), (79, 25), (0, 25)], 2)
        c.rect(8, 34, 71, 38, 2)
        c.rect(14, 26, 23, 79, 2); c.rect(56, 26, 65, 79, 2)
        c.rect(14, 26, 17, 79, 3); c.rect(56, 26, 59, 79, 3)
        c.rect(36, 26, 43, 33, 3)
        # stone lantern
        pal(10, 11, 4, 9, 1)
        c.poly([(80, 47), (88, 40), (95, 47)], 3); c.rect(83, 48, 92, 57, 3); c.rect(86, 50, 89, 55, 2)
        c.rect(85, 58, 90, 74, 3); c.rect(81, 75, 94, 79, 3)
        # two big beckoning cats
        for x, side in ((96, 0), (128, 1)):
            c.poly([(x + 3, 46), (x + 5, 32), (x + 14, 41)], 2); c.poly([(x + 18, 41), (x + 26, 32), (x + 28, 46)], 2)
            c.ellipse((x + 3, 35, x + 28, 58), 3)
            c.ellipse((x + 4, 52, x + 27, 79), 3)
            c.rect(x + 9, 44, x + 11, 47, 1); c.rect(x + 20, 44, x + 22, 47, 1)
            c.rect(x + 15, 50, x + 16, 51, 2)
            c.rect(x + 7, 56, x + 24, 58, 2); c.rect(x + 14, 59, x + 17, 62, 2)
            px = x if side == 0 else x + 24
            c.ellipse((px, 40, px + 7, 62), 3); c.rect(px + 2, 43, px + 5, 47, 2)
            c.ellipse((x + 10, 64, x + 21, 77), 2); c.rect(x + 15, 67, x + 16, 74, 1)
        # shrine hall
        c.poly([(160, 44), (176, 32), (208, 32), (223, 44)], 2); c.rect(168, 45, 215, 47, 1)
        c.rect(168, 48, 215, 79, 1)
        for x in (176, 200):
            c.rect(x, 52, x + 7, 79, 3); c.rect(x + 3, 52, x + 4, 79, 1); c.rect(x, 63, x + 7, 63, 1)
        # Imado pottery kiln with its chimney
        c.ellipse((224, 44, 255, 111), 1); c.rect(240, 16, 247, 50, 1); c.rect(238, 14, 249, 17, 2)
        c.ellipse((232, 60, 247, 91), 2); c.ellipse((236, 66, 243, 89), 3)
    for ty, row in enumerate(_canvas_tiles(c)):
        for tx, tile in enumerate(row):
            nt[18 + ty][tx] = add(tile) if any(any(r) for r in tile) else 0


def title_screens(G):
    """the title and ending nametables (1 KB each, with attributes) in the title CHR set.  The photo portrait is
    unchanged; it gets a carved frame (in its own palette), a logo, stars and a strip of grass."""
    from paint import Canvas
    T = G['port']
    F = G['F']
    PW, PH = G['PW'] // 8, G['PH'] // 8
    pmap = G['port_map']

    def add(px):
        return T.add([list(r) for r in px])

    # the scrolling strip has its own 4 KB tile set (font + scenery), switched in at the split line
    ST = G['Table']()
    ST.free.extend(G['FONT_CODES'])

    def add_strip(px):
        return ST.add([list(r) for r in px])

    def screen(top, ending, city=False):
        nt = [[0] * 32 for _ in range(30)]
        at = [[1] * 16 for _ in range(15)]

        def text(row, s, col=None):
            col = (32 - len(s)) // 2 if col is None else col
            for k, ch in enumerate(s):
                nt[row][col + k] = ord(ch) if ch != ' ' else 0
        # portrait + frame (palette 0 wherever a 16x16 area touches them)
        for tr in range(PH):
            for tc in range(PW):
                nt[top + tr][11 + tc] = pmap[tr * PW + tc]
        fr = Canvas(8 * (PW + 2), 8 * (PH + 2))
        W_, H_ = fr.w, fr.h
        fr.rect(0, 0, W_ - 1, H_ - 1, 2)
        fr.rect(0, 0, W_ - 1, 0, 3); fr.rect(0, 0, 0, H_ - 1, 3)            # lit top/left edges
        fr.rect(0, H_ - 1, W_ - 1, H_ - 1, 1); fr.rect(W_ - 1, 0, W_ - 1, H_ - 1, 1)
        fr.rect(5, 5, W_ - 6, 5, 1); fr.rect(5, 5, 5, H_ - 6, 1)               # inner shadow line
        fr.rect(5, H_ - 6, W_ - 6, H_ - 6, 3); fr.rect(W_ - 6, 5, W_ - 6, H_ - 6, 3)
        for k in range(8, W_ - 8, 8):                                         # carved notches
            fr.px(k, 2, 1); fr.px(k, H_ - 3, 3)
        for k in range(8, H_ - 8, 8):
            fr.px(2, k, 1); fr.px(W_ - 3, k, 3)
        for (x, y) in ((2, 2), (W_ - 3, 2), (2, H_ - 3), (W_ - 3, H_ - 3)):
            fr.px(x, y, 3)
        ft = _canvas_tiles(fr)
        for ty in range(PH + 2):
            for tx in range(PW + 2):
                if 1 <= ty <= PH and 1 <= tx <= PW:
                    continue
                nt[top - 1 + ty][10 + tx] = add(ft[ty][tx])
        for my in range(15):
            for mx in range(16):
                if any(10 <= mx * 2 + dx <= 11 + PW and top - 1 <= my * 2 + dy <= top + PH for dx in (0, 1) for dy in (0, 1)):
                    at[my][mx] = 0
        # logo (title) : 2x letters with outline and shadow, 13 px pitch, centred, palette 2
        if not ending:
            s = "BARRY'S BIG WALK"
            lc = Canvas(256, 16)
            widths = [7 if ch == "'" else 6 if ch == ' ' else 13 for ch in s]
            x = (256 - sum(widths)) // 2
            mask = set()
            for ch, wd in zip(s, widths):
                if ch != ' ':
                    for yy, rr in enumerate(F[ch].split()):
                        for xx, bit in enumerate(rr):
                            if bit == '1':
                                for dy in (0, 1):
                                    for dx in (0, 1):
                                        mask.add((x + xx * 2 + dx - (3 if ch == "'" else 0), 1 + yy * 2 + dy))
                x += wd
            for (px, py) in mask:
                lc.px(px + 1, py + 1, 1)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if (px + dx, py + dy) not in mask:
                            lc.px(px + dx, py + dy, 1)
            for (px, py) in mask:
                lc.px(px, py, 3 if py < 8 and (px, py - 1) not in mask or py < 6 else 2)
            lt = _canvas_tiles(lc)
            for ty in range(2):
                for tx in range(32):
                    if any(any(r) for r in lt[ty][tx]):
                        nt[1 + ty][tx] = add(lt[ty][tx])
            for mx in range(16):                      # logo on rows 1-2 (attribute rows 0 and 1)
                at[0][mx] = 2; at[1][mx] = 2
            # rows: logo 1-2 | frame 4-15 | PUSH START 17 | menu 18-19 (src/core_screens.c) | CHEAT ON 20 (src/core_screens.c) |
            # controls 21-22 | starring 24-25 | row 26-27 free for Barry and the carrot | grass 28-29
            # rows 18-29 are the scrolling scene (split in src/core_screens.c); rows 16-17 PUSH START or the menu
            text(16, 'PUSH START')
            _title_strip(add_strip, nt, at, city)
            busy = set(range(0, 4)) | set(range(16, 28))
        else:
            # rows: title 2 | frame 4-15 | 17 | score 19 (src/core_screens.c) | 21 | 23 | 25 | Barry 26-27 | grass 28-29
            text(2, 'BARRY MADE IT HOME!'); text(17, 'GOOD GIRL, BARRY.')
            text(21, 'FOR BARRY, 2011-2026'); text(23, 'THANK YOU FOR PLAYING'); text(25, 'PUSH START')
            busy = set(range(0, 4)) | set(range(16, 28))
        # stars in the black (text palette: white and grey)
        stars = []
        for k in range(3):
            g = [[0] * 8 for _ in range(8)]
            if k == 0:
                g[3][3] = 2
            elif k == 1:
                g[2][4] = 3; g[3][3] = 3; g[3][4] = 2; g[3][5] = 3; g[4][4] = 3
            else:
                g[5][1] = 3
            stars.append(add(g))
        for k in range(48):
            x, y = (k * 13 + 5) % 32, (k * 7 + 3) % 27
            if y in busy or y == 0 or nt[y][x] or at[y // 2][x // 2] != 1:
                continue
            if 9 <= x <= 22 and top - 1 <= y <= top + PH:
                continue
            nt[y][x] = stars[k % 3]
        # grass strip (rows 28-29) with flowers at the edges (row 27), palette 3
        top_ = Canvas(16, 16, 1)
        # the grass body sits in row 28 (y 224-231): many TVs and emulators hide the last 8 lines
        for x in range(16):
            h = 1 + (x * 5 + 3) % 3
            top_.line([(x, 0), (x, h - 1)], 0)
            top_.px(x, h, 3 if x % 3 else 2)
        top_.rect(0, 3, 15, 7, 2)
        for x in range(0, 16, 4):
            top_.px(x + 1, 4, 3); top_.px(x + 3, 6, 3)
        for (x, y) in ((3, 12), (11, 13), (7, 14)):
            top_.px(x, y, 2)
        gt = _canvas_tiles(top_)
        ground = add if ending else add_strip
        for tx in range(32):
            nt[28][tx] = ground(gt[0][tx % 2]); nt[29][tx] = ground(gt[1][tx % 2])
        for mx in range(16):
            at[14][mx] = 3
        for k, x in enumerate((0, 6, 25, 31) if ending else ()):   # clear of Barry (x 12-35) and the carrot (x 224-239)
            g = [[0] * 8 for _ in range(8)]
            for (xx, yy) in ((3, 2), (2, 3), (4, 3), (3, 4)):
                g[yy][xx] = 3 if k % 2 == 0 else 2
            g[3][3] = 1; g[5][3] = g[6][3] = g[7][3] = 1
            nt[27][x] = add(g)
            at[13][x // 2] = 3
        # bytes: 960 tiles + 64 attribute bytes
        out = bytes(v for row in nt for v in row)
        ab = bytearray(64)
        for ay in range(8):
            for ax in range(8):
                v = 0
                for q, (dx, dy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
                    my, mx = ay * 2 + dy, ax * 2 + dx
                    v |= (at[my][mx] if my < 15 else 0) << (q * 2)
                ab[ay * 8 + ax] = v
        return out + bytes(ab)

    title = screen(5, False)
    town = screen(5, False, city=True)
    ending = screen(5, True)
    pal = [0x0F] + list(G['PORT_PAL'][1:4]) + [0x0F, 0x0F, 0x30, 0x10] + [0x0F, 0x07, 0x27, 0x37] + [0x0F, 0x17, 0x1A, 0x2A] + \
          [0x0F, 0x0F, 0x30, 0x07, 0x0F, 0x0F, 0x30, 0x16, 0x0F, 0x0F, 0x00, 0x10, 0x0F, 0x0F, 0x17, 0x27]
    print('title set: %d tiles, strip set: %d tiles' % (T.used(), ST.used()))
    return T, title, ending, town, pal, ST
