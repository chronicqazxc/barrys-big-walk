# Builds CHR (chr.bin), assets.h (levels, metatiles, palettes, music, sfx) and preview PNGs
# for "Barry's Big Walk" NES ROM.  Run with ComfyUI's venv python (needs PIL).
import os, sys, itertools
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, 'build')
os.makedirs(os.path.join(BUILD, 'maps'), exist_ok=True)
PHOTO = r'C:\Users\chronicqazxc\Documents\ComfyUI\lora\barry\work\facecrops\f_16.png'

# ---------------------------------------------------------------- NES palette (2C02, common)
NESPAL = [
0x7C7C7C,0x0000FC,0x0000BC,0x4428BC,0x940084,0xA80020,0xA81000,0x881400,0x503000,0x007800,0x006800,0x005800,0x004058,0x000000,0x000000,0x000000,
0xBCBCBC,0x0078F8,0x0058F8,0x6844FC,0xD800CC,0xE40058,0xF83800,0xE45C10,0xAC7C00,0x00B800,0x00A800,0x00A844,0x008888,0x000000,0x000000,0x000000,
0xF8F8F8,0x3CBCFC,0x6888FC,0x9878F8,0xF878F8,0xF85898,0xF87858,0xFCA044,0xF8B800,0xB8F818,0x58D854,0x58F898,0x00E8D8,0x787878,0x000000,0x000000,
0xFCFCFC,0xA4E4FC,0xB8B8F8,0xD8B8F8,0xF8B8F8,0xF8A4C0,0xF0D0B0,0xFCE0A8,0xF8D878,0xD8F878,0xB8F8B8,0xB8F8D8,0x00FCFC,0xF8D8F8,0x000000,0x000000]
def rgb(i):
    c = NESPAL[i]; return ((c >> 16) & 255, (c >> 8) & 255, c & 255)

# ---------------------------------------------------------------- tile tables
def enc(pix):  # pix: 8 rows of 8 ints 0..3
    p0 = bytearray(8); p1 = bytearray(8)
    for y in range(8):
        for x in range(8):
            v = pix[y][x]
            if v & 1: p0[y] |= 0x80 >> x
            if v & 2: p1[y] |= 0x80 >> x
    return bytes(p0 + p1)

FONT_CODES = list(range(0x21, 0x5B)) + [0x78]
class Table:
    def __init__(self):
        self.slots = [None] * 256
        self.index = {}
        self.slots[0] = enc([[0]*8]*8); self.index[self.slots[0]] = 0
        self.slots[0x20] = self.slots[0]
        self.free = [i for i in range(1, 256) if i != 0x20 and i not in FONT_CODES]
    def put(self, pos, pix):
        b = enc(pix); self.slots[pos] = b; self.index.setdefault(b, pos)
    def add(self, pix):
        b = enc(pix)
        if b in self.index: return self.index[b]
        if not self.free: raise SystemExit('CHR table full')
        i = self.free.pop(0); self.slots[i] = b; self.index[b] = i; return i
    def used(self): return sum(1 for s in self.slots if s is not None)

bg = Table(); sp = Table(); port = Table()   # port = title/ending screens (font + portrait), its own CHR bank

# ---------------------------------------------------------------- font (5x7 + black drop shadow)
F = {
'0':"01110 10001 10011 10101 11001 10001 01110",'1':"00100 01100 00100 00100 00100 00100 01110",
'2':"01110 10001 00001 00010 00100 01000 11111",'3':"11111 00010 00100 00010 00001 10001 01110",
'4':"00010 00110 01010 10010 11111 00010 00010",'5':"11111 10000 11110 00001 00001 10001 01110",
'6':"00110 01000 10000 11110 10001 10001 01110",'7':"11111 00001 00010 00100 01000 01000 01000",
'8':"01110 10001 10001 01110 10001 10001 01110",'9':"01110 10001 10001 01111 00001 00010 01100",
'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
'C':"01110 10001 10000 10000 10000 10001 01110",'D':"11100 10010 10001 10001 10001 10010 11100",
'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
'G':"01110 10001 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
'I':"01110 00100 00100 00100 00100 00100 01110",'J':"00111 00010 00010 00010 00010 10010 01100",
'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 10001 11001 10101 10011 10001 10001",
'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
'Q':"01110 10001 10001 10001 10101 10010 01101",'R':"11110 10001 10001 11110 10100 10010 10001",
'S':"01111 10000 10000 01110 00001 00001 11110",'T':"11111 00100 00100 00100 00100 00100 00100",
'U':"10001 10001 10001 10001 10001 10001 01110",'V':"10001 10001 10001 10001 10001 01010 00100",
'W':"10001 10001 10001 10101 10101 10101 01010",'X':"10001 10001 01010 00100 01010 10001 10001",
'Y':"10001 10001 10001 01010 00100 00100 00100",'Z':"11111 00001 00010 00100 01000 10000 11111",
'-':"00000 00000 00000 11111 00000 00000 00000",'!':"00100 00100 00100 00100 00100 00000 00100",
'.':"00000 00000 00000 00000 00000 01100 01100",':':"00000 01100 01100 00000 01100 01100 00000",
"'":"00100 00100 01000 00000 00000 00000 00000",'x':"00000 00000 10001 01010 00100 01010 10001",
'/':"00001 00010 00010 00100 01000 01000 10000",',':"00000 00000 00000 00000 01100 00100 01000",
'?':"01110 10001 00001 00010 00100 00000 00100",'(':"00010 00100 01000 01000 01000 00100 00010",
')':"01000 00100 00010 00010 00010 00100 01000",'+':"00000 00100 00100 11111 00100 00100 00000",
'=':"00000 00000 11111 00000 11111 00000 00000",'"':"01010 01010 00000 00000 00000 00000 00000",
}
def glyph(ch):
    rows = F[ch].split()
    pix = [[0]*8 for _ in range(8)]
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == '1':
                if y+1 < 8 and x+2 < 8 and pix[y+1][x+2] == 0: pix[y+1][x+2] = 1
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == '1': pix[y][x+1] = 2
    return pix
for ch in F:
    for t in (bg, sp, port): t.put(ord(ch), glyph(ch))
for code in FONT_CODES:            # unused font codes stay blank
    for t in (bg, sp, port):
        if t.slots[code] is None: t.put(code, [[0]*8]*8)
# no text is drawn with sprites: every font slot of the sprite table that has no glyph is free for sprites
for code in FONT_CODES:
    if chr(code) not in F:
        sp.slots[code] = None; sp.free.append(code)

# ---------------------------------------------------------------- helpers
CM = {'.':0, ' ':0, '0':0, '1':1, '2':2, '3':3, 'K':1, 'W':2, 'T':3, 'R':3, 'G':2, 'L':3}
def grid(rows):
    return [[CM[c] for c in r] for r in rows]
def split_tiles(g, w, h):
    out = []
    for ty in range(h // 8):
        for tx in range(w // 8):
            out.append([row[tx*8:tx*8+8] for row in g[ty*8:ty*8+8]])
    return out

# ---------------------------------------------------------------- background metatiles
def rows16(s):
    r = [l for l in s.strip('\n').split('\n')]
    r = [l.strip() for l in r]
    assert len(r) == 16 and all(len(l) == 16 for l in r), (s, [len(l) for l in r])
    return r

MT = {}   # name -> (rows, palette, solid)
MT['SKY'] = (["."*16]*16, 0, 0)
MT['GRASS'] = (rows16("""
3333333333333333
3333333333333333
3333133333333133
3313313313133131
1121131131211212
2222122222221222
2222222222222222
2212222222222122
2222222122222222
2222222222222222
2122222222212222
2222222222222222
2222212222222222
2222222222221222
2212222222222222
2222222222222222"""), 0, 1)
MT['DIRT'] = (rows16("""
2222222222222222
2212222222212222
2222222222222222
2222222122222222
2222222222222212
2122222222222222
2222222222122222
2222212222222222
2222222222222222
2222222222222122
2212222222222222
2222222212222222
2222222222222222
2222122222222222
2222222222212222
2222222222222222"""), 0, 1)
MT['STONE'] = (rows16("""
3333333313333333
3222222213222222
3222222213222222
3222222213222222
3222222213222222
3222222213222222
3222222213222222
1111111111111111
3333133333333333
2222132222222222
2222132222222222
2222132222222222
2222132222222222
2222132222222222
2222132222222222
1111111111111111"""), 3, 1)
BOX = """
1111111111111111
1333333333333331
1322222222222221
1322221221222221
1322221221222221
1321222222221221
1321222222221221
1322221111222221
1322211111122221
1322211111122221
1322211111122221
1322221111222221
1322222222222221
1322222222222221
1222222222222221
1111111111111111"""
MT['BOXB'] = (rows16(BOX), 2, 1)
MT['BOXT'] = (rows16(BOX), 2, 1)
MT['USED'] = (rows16("""
1111111111111111
1222222222222221
1212222222222121
1222222222222221
1222222222222221
1222222222222221
1222222222222221
1222222222222221
1222222222222221
1222222222222221
1222222222222221
1222222222222221
1222222222222221
1212222222222121
1222222222222221
1111111111111111"""), 2, 1)
# carrot pickup (Barry likes carrots); internal name stays BONE. BG pal 0: 1 black, 2 orange 0x17, 3 green 0x29
MT['BONE'] = (rows16("""
.....3.3.3......
......333.......
.......3........
.....11111......
....1222221.....
....1222221.....
....1122221.....
.....12221......
.....12221......
.....12221......
......121.......
......121.......
.......1........
................
................
................"""), 0, 0)
MT['CLOUDL'] = (rows16("""
................
................
......1111......
.....122221.....
...11222222111..
..1222222222221.
.12222222222222.
.12222222222222.
122222222222222.
122222222222222.
122222222222222.
123222222222222.
.12332222222233.
..113333333333..
....111111111111
................"""), 1, 0)
MT['CLOUDR'] = (rows16("""
................
................
................
...1111.........
..122221........
11222222111.....
2222222222221...
22222222222221..
222222222222221.
222222222222221.
222222222222221.
222222222222231.
222222222223331.
3333333333331...
1111111111111...
................"""), 1, 0)
MT['BUSHL'] = (rows16("""
................
................
................
................
................
................
.......1111.....
.....11333311...
....1333333331..
...133333333331.
..13333333333333
.133333333333333
.133331333333333
1333333333333333
1333333333333333
1333333333333333"""), 0, 0)
MT['BUSHR'] = (rows16("""
................
................
................
................
................
................
.....1111.......
...11333311.....
..1333333331....
.133333333331...
3333333333331...
33333333133331..
333333333333331.
3333333333333331
3333333333333331
3333333333333331"""), 0, 0)
MT['LOG'] = (rows16("""
1111111111111111
2232222322232222
2222222222222222
1111111111111111
................
.1.............1
.1.............1
................
................
................
................
................
................
................
................
................"""), 0, 1)
MT['ROOFL'] = (rows16("""
...............1
..............12
.............122
............1222
...........12222
..........122222
.........1222222
........12222222
.......122222222
......1222222222
.....12222222222
....122222222222
...1222222222222
..12222222222222
.111111111111111
................"""), 2, 0)
MT['ROOFR'] = (rows16("""
1...............
21..............
221.............
2221............
22221...........
222221..........
2222221.........
22222221........
222222221.......
2222222221......
22222222221.....
222222222221....
2222222222221...
22222222222221..
111111111111111.
................"""), 2, 0)
MT['WALLL'] = (rows16("""
..12222222222222
..12222222222222
..11111111111111
..12222222222111
..12222222221111
..11111111111111
..12222222211111
..12222222211111
..11111111111111
..12222222211111
..12222222211111
..11111111111111
..12222222211111
..12222222211111
..11111111111111
..12222222211111"""), 0, 0)
MT['WALLR'] = (rows16("""
2222222222222...
2222222222222...
1111111111111...
1112222222221...
1111222222221...
1111111111111...
1111122222221...
1111122222221...
1111111111111...
1111122222221...
1111122222221...
1111111111111...
1111122222221...
1111122222221...
1111111111111...
1111122222221..."""), 0, 0)
MT['WATERT'] = (rows16("""
................
................
................
................
..33......33....
.3223....3223...
3222233332222333
2222222222222222
2222222222222222
2222221122222222
2222222222222222
2222222222222112
2222222222222222
2211222222222222
2222222222222222
2222222222222222"""), 3, 0)
MT['WATER'] = (rows16("""
2222222222222222
2222222211222222
2222222222222222
2222222222222222
2112222222222222
2222222222222222
2222222222222222
2222222222221122
2222222222222222
2222222222222222
2222211222222222
2222222222222222
2222222222222222
2222222222222222
2112222222211222
2222222222222222"""), 3, 0)
MT['STUMPT'] = (rows16("""
.11111111111111.
1333333333333331
1322222222222231
1323333333333231
1323222222223231
1323233333323231
1323222222223231
1323333333333231
1322222222222231
1333333333333331
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212."""), 0, 1)
MT['STUMP'] = (rows16("""
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212.
.12121212121212."""), 0, 1)
MT['FENCE'] = (rows16("""
................
................
................
................
..1.......1.....
.121.....121....
.121.....121....
1222111112221111
1222222222222222
1222111112221111
.121.....121....
.121.....121....
1222111112221111
1222222222222222
1222111112221111
.121.....121...."""), 0, 0)
MT['LANTERN'] = (rows16("""
.......11.......
......1111......
....11111111....
...1222222221...
..122332222221..
..123322222221..
..111111111111..
..122222222221..
..122222222221..
..111111111111..
..122222222221..
..122222222221..
...1222222221...
....11111111....
.......11.......
.......11......."""), 2, 0)
MT['HUDDOT'] = None  # tile only

def art(fn):
    return [''.join(str(fn(x, y)) for x in range(16)) for y in range(16)]
MT['EMBER'] = (art(lambda x, y: 0 if y < 3 and (x + y * 3) % 7 else 3 if (x * 5 + y * 3) % 11 < 3 else 2 if y > 2 else 3), 2, 0)
MT['THORN'] = (art(lambda x, y: (3 if x % 4 in (1, 2) and y >= 6 - 3 * (x % 4 == 1) else 0) if y < 8 else 2 if (x + y) % 5 else 1), 2, 1)
MT['BURROW'] = (rows16("""
0000000000000000
0000011111100000
0001133333311000
0013332222333100
0132221111222310
1322111111112231
1321111111111231
1321111111111231
1332211111122331
1333322222233331
1323333333333231
1333332333333331
1233333333323331
1333323333333321
1333333323333331
1111111111111111"""), 0, 1)
MT['TUBE'] = (rows16("""
1111111111111111
1233333333333321
1111111111111111
0123332222333210
0123322332233210
0123223333223210
0123233223323210
0123232222323210
0123233223323210
0123223333223210
0123322332233210
0123332222333210
1111111111111111
1233333333333321
1233333333333321
1111111111111111"""), 2, 1)
MT['PLUG'] = (rows16("""
0000000000000000
0000030000300000
0000030000300000
0000030000300000
0001111111111000
0013333333333100
0013333333333100
0013322222233100
0013322222233100
0001333333331000
0000133333310000
0000001221000000
0000000122100000
0000000012210000
0000000001221111
0000000000122222"""), 2, 0)
MT['BELL'] = (rows16("""
0000000110000000
0000001331000000
0000013333100000
0000133233310000
0001332333331000
0001323333331000
0001323333331000
0001333333331000
0013333333333100
0133333333333310
1111111111111111
1222222222222221
1111111111111111
0000001331000000
0000001331000000
0000000110000000"""), 2, 0)
MT['HIDDEN'] = (["." * 16] * 16, 0, 0)
MT['HIDGOLD'] = (["." * 16] * 16, 0, 0)
def arrow_rows(kind):
    def f(x, y):
        if kind == 'R': x, y = y, 15 - x
        if kind == 'D': y = 15 - y
        d = abs(x * 2 - 15)
        if 2 <= y <= 8: return 2 if d <= (y - 2) * 2 + 1 else 0
        if 9 <= y <= 13: return 2 if d <= 5 else 0
        return 0
    return art(f)
MT['ARRU'] = (arrow_rows('U'), 1, 0)
MT['ARRD'] = (arrow_rows('D'), 1, 0)
MT['ARRR'] = (arrow_rows('R'), 1, 0)
DIGITS = ['D%d' % n for n in range(2, 9)]
for n in DIGITS: MT[n] = None

MT_ORDER = ['SKY','GRASS','DIRT','STONE','BOXB','BOXT','USED','BONE','CLOUDL','CLOUDR','BUSHL','BUSHR',
            'LOG','ROOFL','ROOFR','WALLL','WALLR','WATERT','WATER','STUMPT','STUMP','FENCE','LANTERN']
MT_ID = {n: i for i, n in enumerate(MT_ORDER)}
mt_tiles = []   # list of (tl,tr,bl,br)
mt_pal = []; mt_solid = []
MT_ORDER += ['EMBER','THORN','BURROW','TUBE','PLUG','BELL','HIDDEN','HIDGOLD','ARRU','ARRD','ARRR'] + DIGITS
MT_ID = {n: i for i, n in enumerate(MT_ORDER)}
for n in MT_ORDER:
    if n in DIGITS:                 # world number above a warp mound: one font tile, white (BG palette 1)
        mt_tiles.append([ord(n[1]), 0, 0, 0]); mt_pal.append(1); mt_solid.append(0); continue
    rows, pal, solid = MT[n]
    t = split_tiles(grid(rows), 16, 16)
    mt_tiles.append([bg.add(x) for x in t]); mt_pal.append(pal); mt_solid.append(solid)

hud_dot = [[0]*8 for _ in range(8)]; hud_dot[0][0] = 1; hud_dot[0][1] = 1
HUDDOT_TILE = bg.add(hud_dot)
# carrot icon for HUD (8x8, pal0: black/orange/green; game.c sets its attribute to pal 0)
hud_bone = grid(["..3.3...","...3....",".12221..",".12221..","..121...","..121...","...1....","........"])
HUDBONE_TILE = bg.add(hud_bone)
# blank-but-opaque? not needed

# ---------------------------------------------------------------- sprites
# Barry 24x16 facing right.  SP0: K=black W=white T=dark brown (0x07).  Tile (1,1) uses SP1 (R=red collar).
def frame(rows):
    assert len(rows) == 16 and all(len(r) == 24 for r in rows), [len(r) for r in rows]
    return rows

# Frames live in barry_sprite.json (edit with: python sprite_editor.py -> http://127.0.0.1:8767/)
import json
_SPR = json.load(open(os.path.join(HERE, 'barry_sprite.json'), encoding='utf-8'))['frames']
FRAME_KEYS = ('idle', 'run1', 'run2', 'jump', 'bark', 'hurt')  # index = frame number f in game.c
BARRY = {k: frame(_SPR[k]) for k in FRAME_KEYS}
# bandana power-up: an 8x8 overlay sprite (palette SP1: black/white/red) drawn on top of Barry at band_pos
_SPRJ = json.load(open(os.path.join(HERE, 'barry_sprite.json'), encoding='utf-8'))
_BAND = _SPRJ['band']; BAND_X, BAND_Y = _SPRJ.get('band_pos', [8, 8])
assert 0 <= BAND_X <= 16 and 0 <= BAND_Y <= 8, ('band_pos', BAND_X, BAND_Y)
for _k, _t in _BAND.items():
    assert len(_t) == 8 and all(len(r) == 8 and set(r) <= set('.KWR') for r in _t), ('band', _k)
# left-facing frames are stored as seen (facing left); missing ones default to a mirror of the right frame
def _mirror(rows): return [r[::-1] for r in rows]
for _k in FRAME_KEYS:
    BARRY[_k + '_left'] = frame(_SPR[_k + '_left']) if _k + '_left' in _SPR else _mirror(BARRY[_k])
barry_tiles = {}; barry_band = {}
for name, rows in BARRY.items():
    tiles = split_tiles(grid(rows), 24, 16)
    barry_tiles[name] = [sp.add(t) for t in tiles]
    barry_band[name] = sp.add(grid(_BAND[name]))
    # sanity: tile 4 (col1,row1) must not contain brown (T) since it uses SP1
    for y in range(8, 16):
        for x in range(8, 16):
            assert rows[y][x] != 'T', (name, x, y)
    # other tiles must not contain R
    for y in range(16):
        for x in range(24):
            if rows[y][x] == 'R': assert 8 <= x < 16 and 8 <= y < 16, (name, x, y)

def spr16(s, w=16, h=16):
    r = [l.strip() for l in s.strip('\n').split('\n')]
    assert len(r) == h and all(len(l) == w for l in r), [len(l) for l in r]
    return [sp.add(t) for t in split_tiles(grid(r), w, h)]

# walking pigeon (ground enemy; replaces the robot vacuum). SP2: 1 black, 2 dark grey, 3 light grey. Faces left.
VAC1 = spr16("""
................
................
................
...1111.........
..133331........
..131331........
11333331........
..122221........
..1222221111....
..123333322211..
..13333222222211
...1333222221111
....13333321....
.....111111.....
......1..1......
.....11.11......""")
VAC2 = spr16("""
................
................
................
................
...1111.........
..133331........
..131331........
11333331........
..1222221111....
..123333322211..
..13333222222211
...1333222221111
....13333321....
.....111111.....
.....1...1......
....11..11......""")
VACSQ = spr16("""
................
................
................
................
................
................
................
................
................
................
................
...111..........
.113331111111...
1133322222222211
.11111111111111.
................""")
# pigeon (flyer; replaces the crow). SP2: 1 black, 2 dark grey, 3 light grey. Faces left.
CROW1 = spr16("""
................
.........111....
........13321...
.......133221...
..111..13321....
.12221.1331.....
1121221333111111
.122233333333221
..1223333333221.
...11333333311..
.....1111111....
......1..1......
................
................
................
................""")
CROW2 = spr16("""
................
................
................
................
..111...........
.12221..........
1121221111111111
.122233333333221
..1223332223221.
...113332221111.
.....1332221....
......13321.....
.......1331.....
........11......
................
................""")
HEDGE1 = spr16("""
................
................
................
.......1.1.1....
.....1.121212...
....11212121211.
...1222222222221
..12222222222221
.132122222222221
1333322222222221
1313332222222221
1333332222222221
.1133333333331..
..1331....1331..
...11......11...
................""")
HEDGE2 = spr16("""
................
................
................
.......1.1.1....
.....1.121212...
....11212121211.
...1222222222221
..12222222222221
.132122222222221
1333322222222221
1313332222222221
1333332222222221
.1133333333331..
...1331..1331...
....11....11....
................""")
# carrot popping out of a box. SP3: 1 black (leaves/outline), 2 orange 0x17, 3 light orange 0x27 (no green in sprite palettes)
BONE_IT = spr16("""
.....1.1.1......
......111.......
.......1........
.....11111......
....1333321.....
....1333321.....
....1133321.....
.....13321......
.....13321......
.....13321......
......121.......
......121.......
.......1........
................
................
................""")
TREAT_IT = spr16("""
1111111111111111
1333333333333331
.13332333323331.
..133333333331..
...1333233331...
....13333331....
.....133331.....
......1111......""", 16, 8)
# squeaky rubber duck power-up (2nd box after the bandana: gives the bark wave; Barry's bandana turns purple).
# Faces right (h-flipped in game.c when sliding left). SP3: 1 black, 2 orange 0x17 (beak), 3 light orange 0x27 (body).
DUCK_IT = spr16("""
................
................
................
................
................
........111.....
.......13331....
.......133131...
.......1333322..
..11...133331...
..131.13333331..
..1333333333331.
..1333111133331.
..1333333133331.
...13333333331..
....111111111...""")
BARK = spr16("""
..2.............
...2....2.......
...22....2......
....2....22.....
....22....2.....
....22....22....
....22....22....
....22....22....
....22....22....
....22....2.....
....2....22.....
...22....2......
...2....2.......
..2.............
................
................""")

# ---- balloon rescue rig (sprites).  Balloons: red = SP1 (white shine), gold = SP3 (orange shade).
BAL_RED = spr16("""
.....111111.....
...1133333311...
..132223333331..
.12223333333331.
.12233333333331.
1223333333333331
1233333333333331
1333333333333331
1333333333333331
1333333333333331
.13333333333331.
.13333333333331.
..133333333331..
...1133333311...
.....113311.....
.......11.......""")
BAL_GOLD = spr16("""
.....111111.....
...1133333311...
..130003333331..
.10003333333331.
.10033333333331.
1003333333333331
1033333333333321
1333333333333321
1333333333333221
1333333333332221
.13333333322221.
.13333333222221.
..133333222221..
...1122222211...
.....112211.....
.......11.......""")
# strings: 24x24 box from the bottom of the balloons (rig y-16) to the basket rim (rig y+8)
_sg = [['.'] * 24 for _ in range(24)]
for (x0, x1) in ((4, 1), (12, 12), (20, 22)):
    for yy in range(24):
        _sg[yy][int(round(x0 + (x1 - x0) * yy / 23))] = '1'
_srows = [''.join(r) for r in _sg]
RIG_STR = []
for _t in split_tiles(grid(_srows), 24, 24):
    RIG_STR.append(sp.add(_t) if any(any(v for v in r) for r in _t) else 0)
BASKET = spr16("""
111111111111111111111111
133333333333333333333331
122322322322322322322321
.1233233233233233233231.
.1322322322322322322321.
.1233233233233233233231.
..12222222222222222221..
...111111111111111111...""", 24, 8)
CONF = spr16("""
................
................
...33.....3.....
...32....32.....
...32...23......
................
................
................""", 16, 8)
# dizzy star circling over Barry's head after a hit (SP3: 2 orange, 3 light orange / gold during the rescue)
STAR = spr16("""
...3....
...3....
.33233..
..323...
.3...3..
........
........
........""", 8, 8)
SPR0 = [[0]*8 for _ in range(8)]; SPR0[0][0] = 1; SPR0[0][1] = 1
SPR0_TILE = sp.add(SPR0)

# ---- enemies and gimmicks of worlds 1-8.  SP2: 1 black 2 dark grey 3 light grey.  SP3: 1 black 2 orange 3 light orange
def art8(txt): return spr16(txt, 8, 8)[0]
ROLY1 = spr16("""
................
................
................
................
................
......11111.....
....113232311...
...13323232331..
..1332323232321.
.11132323232321.
1313232323232321
1333232323232321
.111111111111111
..1.1..1.1..1...
..1.1..1.1..1...
................""")
ROLY2 = spr16("""
................
................
................
................
.....111111.....
...1133223311...
..133223322331..
..132233223321..
.13223322332231.
.12233223322331.
.12332233223321.
.13322332233221.
..133223322331..
..132233223321..
...1133223311...
.....111111.....""")
KOI = spr16("""
................
................
................
.....1111.......
...11333311...11
..1333223331.131
.13133322233132.
1333333332223320
.1333222333223..
..1333222333132.
...11333311..131
.....1111.....11
......11........
................
................
................""".replace('0', '.'))
JELLY = spr16("""
................
.....111111.....
...1133333311...
..133333333331..
.13322333322331.
.13321333321331.
.13333333333331.
1333333333333331
1111111111111111
..2..2....2..2..
..2..2....2..2..
...2..2..2..2...
...2..2..2..2...
..2..2....2..2..
................
................""")
EMBERB = spr16("""
................
.......1........
......131.......
......1331......
.....13331..1...
....133231.131..
...13322331331..
..133222333331..
..132223332231..
.13322233222331.
.13222222222331.
.13222222222231.
..132222222231..
...1332222331...
....11333311....
......1111......""")
SQUIRREL = spr16("""
................
..........1111..
.........133331.
..1.....1332233.
.131....13223331
.1331...13223331
.13131..13223331
133333111322331.
13333331132231..
.113333313223...
...13233313321..
...13223331331..
...1322333111...
....133223331...
....13113311....
...111.1111.....""")
MAGPIE = spr16("""
................
...111..........
..13131.........
11333331....11..
..122221111221..
...1223333221...
....12222221....
......1..1......
.....111111.....
....13333331....
...1323333231...
...1323333231...
...1323333231...
....13333331....
.....111111.....
................""")
BURR = spr16("""
................
................
................
................
.......1........
...1..121..1....
....1122211.....
...112222221....
.1122322232211..
...123222232....
..11222222221...
.1.122222221.1..
....1122211.....
...1..121..1....
.......1........
......1.1.......""")
ROCKET = spr16("""
................
................
................
................
................
....11111111....
..11333333331.22
.133322333331223
.133322333331223
..11333333331.22
....11111111....
................
................
................
................
................""")
PLAT = [art8("""
.1111111
13333333
13232323
13333333
12222222
.1111111
........
........"""), art8("""
11111111
33333333
23232323
33333333
22222222
11111111
........
........""")]
SPARK = art8("""
...3....
.3.3.3..
..323...
3322233.
..323...
.3.3.3..
...3....
........""")
ACORN = art8("""
........
...1....
..222...
.22222..
.13331..
.13331..
..131...
...1....""")
DUST = art8("""
........
..222...
.23332..
2333332.
2332332.
.23332..
..222...
........""")
BOLT = art8("""
....33..
...33...
..33....
.33333..
...33...
..33....
.33.....
.3......""")
BUBBLE = art8("""
..222...
.23..2..
.2...2..
.2...2..
..222...
........
........
........""")
def half32(fn):
    """a mirror-symmetric 32x32 boss: only the left 16x32 half is stored (2 x 4 tiles)"""
    rows = [''.join(str(fn(x, y)) for x in range(16)) for y in range(32)]
    return [sp.add(t) for t in split_tiles(grid(rows), 16, 32)]
def vac(x, y):                      # The Big Vacuum: handle, motor head with two angry eyes, wide nozzle
    if y < 6: return 1 if (x in (10, 15) and y > 0) or (y == 1 and x > 10) else 0
    if y < 24:
        edge = 16 - min(12, 5 + (y - 6))
        if x < edge: return 0
        if x == edge or y == 6: return 1
        if 12 <= y <= 15 and 8 <= x <= 11: return 1 if (x >= 10 and y >= 13) else 3
        if y == 11 and 7 <= x <= 12 and y - 11 == 0: return 1
        if 19 <= y <= 20 and x >= 10: return 1
        return 2
    if y < 30:
        if x < 1: return 0
        return 1 if y in (24, 29) or x == 1 else 3 if y == 25 else 2
    return 1 if 3 <= x <= 7 else 0
def cloudb(x, y):                   # Old Thunder: a dark cloud with a scowl
    def inside(x, y):
        return any((x - cx) ** 2 + (y - cy) ** 2 <= r * r for cx, cy, r in ((15, 12, 10), (7, 17, 7), (15, 18, 9)))
    if not inside(x, y):
        return 3 if 27 <= y <= 31 and x in (8 - (y - 27) // 2, 14 - (y - 27) // 2) else 0
    if not (inside(x - 1, y) and inside(x, y - 1) and inside(x, y + 1)): return 1
    if 13 <= y <= 17 and 8 <= x <= 12: return 1 if (x >= 10 and y >= 14) else 3
    if y == 11 + (x - 7) // 2 and 7 <= x <= 13: return 1
    if y == 22 and x >= 11: return 1
    return 2
BOSSV = half32(vac)
BOSSC = half32(cloudb)

# ---------------------------------------------------------------- portrait from Barry's photo
img = Image.open(PHOTO).convert('RGB')
w, h = img.size
side = min(w, h)
img = img.crop(((w - side)//2 + 4, 0, (w - side)//2 + side - 4, side - 8))
PW, PH = 80, 80
small = img.resize((PW, PH), Image.LANCZOS)
cands = [0x00, 0x10, 0x2D, 0x07, 0x17, 0x27, 0x37, 0x08, 0x18, 0x28, 0x38, 0x36, 0x26, 0x30]
px = list(small.getdata())
def err(c, p):
    return (c[0]-p[0])**2*3 + (c[1]-p[1])**2*4 + (c[2]-p[2])**2*2
best = None
for combo in itertools.combinations(cands, 3):
    pal = [rgb(0x0F)] + [rgb(c) for c in combo]
    e = sum(min(err(c, p) for c in pal) for p in px[::3])
    if best is None or e < best[0]: best = (e, combo)
PORT_PAL = [0x0F] + list(best[1])
# order: dark -> light by luminance
PORT_PAL = [0x0F] + sorted(best[1], key=lambda c: sum(rgb(c)))
pal_rgb = [rgb(c) for c in PORT_PAL]
# Floyd-Steinberg dither
buf = [[list(map(float, small.getpixel((x, y)))) for x in range(PW)] for y in range(PH)]
idx = [[0]*PW for _ in range(PH)]
for y in range(PH):
    for x in range(PW):
        o = buf[y][x]
        k = min(range(4), key=lambda i: err(pal_rgb[i], o))
        idx[y][x] = k
        e = [o[j] - pal_rgb[k][j] for j in range(3)]
        for dx, dy, f in ((1, 0, 7/16), (-1, 1, 3/16), (0, 1, 5/16), (1, 1, 1/16)):
            xx, yy = x+dx, y+dy
            if 0 <= xx < PW and 0 <= yy < PH:
                for j in range(3): buf[yy][xx][j] += e[j] * f * 0.75
port_map = []
for ty in range(PH // 8):
    for tx in range(PW // 8):
        t = [row[tx*8:tx*8+8] for row in idx[ty*8:ty*8+8]]
        port_map.append(port.add(t))
pv = Image.new('RGB', (PW, PH))
for y in range(PH):
    for x in range(PW): pv.putpixel((x, y), pal_rgb[idx[y][x]])
pv.resize((PW*4, PH*4), Image.NEAREST).save(os.path.join(BUILD, 'portrait_preview.png'))

# ---------------------------------------------------------------- levels (levels.py)
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import levels
ROWS = levels.ROWS
MAPS = levels.build()
_errs = levels.validate(MAPS, deep=False)
if _errs: raise SystemExit('\n'.join(_errs))

# ---------------------------------------------------------------- palettes
def pal_block(sky, bg0, bg2, bg3):
    return [sky] + bg0 + [sky, 0x0F, 0x30, 0x10] + [sky] + bg2 + [sky] + bg3 + \
           [sky, 0x0F, 0x30, 0x07,   sky, 0x0F, 0x30, 0x16,   sky, 0x0F, 0x00, 0x10,   sky, 0x0F, 0x17, 0x27]
BOX = [0x0F, 0x27, 0x37]
THEME_PALS = [                                      # order = levels.PARK .. levels.HOUSE
    pal_block(0x21, [0x0F, 0x17, 0x29], BOX, [0x0F, 0x00, 0x10]),          # park
    pal_block(0x22, [0x0F, 0x17, 0x29], BOX, [0x0F, 0x11, 0x21]),          # river
    pal_block(0x03, [0x0F, 0x07, 0x1A], [0x0F, 0x16, 0x27], [0x0F, 0x06, 0x16]),   # temple night
    pal_block(0x31, [0x0F, 0x18, 0x1A], BOX, [0x0F, 0x08, 0x18]),          # tea hill
    pal_block(0x25, [0x0F, 0x07, 0x19], [0x0F, 0x27, 0x38], [0x0F, 0x02, 0x12]),   # harbor dusk
    pal_block(0x02, [0x0F, 0x10, 0x30], BOX, [0x0F, 0x11, 0x21]),          # snow night
    pal_block(0x21, [0x0F, 0x18, 0x28], BOX, [0x0F, 0x1C, 0x2C]),          # seaside
    pal_block(0x00, [0x0F, 0x07, 0x18], BOX, [0x0F, 0x2D, 0x10]),          # storm
    pal_block(0x0F, [0x08, 0x07, 0x17], BOX, [0x0F, 0x08, 0x18]),          # burrow
    pal_block(0x12, [0x0F, 0x1B, 0x2B], BOX, [0x0F, 0x01, 0x11]),          # underwater
    pal_block(0x0F, [0x07, 0x17, 0x27], [0x07, 0x16, 0x27], [0x0F, 0x00, 0x10]),   # house
]
TITLE_PAL = [PORT_PAL[0], PORT_PAL[1], PORT_PAL[2], PORT_PAL[3],  0x0F, 0x0F, 0x30, 0x10,  0x0F, 0x0F, 0x27, 0x37,  0x0F, 0x0F, 0x16, 0x30,
             0x0F, PORT_PAL[1], PORT_PAL[2], PORT_PAL[3],  0x0F, 0x0F, 0x30, 0x16,  0x0F, 0x0F, 0x00, 0x10,  0x0F, 0x0F, 0x17, 0x27]
CARD_PAL = [0x0F, 0x0F, 0x30, 0x10] * 4 + [0x0F, 0x0F, 0x30, 0x07,  0x0F, 0x0F, 0x30, 0x16,  0x0F, 0x0F, 0x00, 0x10,  0x0F, 0x0F, 0x17, 0x27]

# ---------------------------------------------------------------- music
CPU = 1789773
def midi(n):  # 'C4' style
    names = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
    s = n[0]; i = 1; acc = 0
    if n[1] in '#b': acc = 1 if n[1] == '#' else -1; i = 2
    return 12 * (int(n[i:]) + 1) + names[s] + acc
def freq(m): return 440.0 * 2 ** ((m - 69) / 12)
def song(seq, tri=False, loop=True):
    out = []
    for item in seq:
        n, d = item
        if n == 'R':
            out += [d, 0x00, 0x80]
        else:
            f = freq(midi(n))
            p = round(CPU / ((32 if tri else 16) * f) - 1)
            assert p < 0x800, n
            out += [d, p & 0xFF, p >> 8]
    out.append(0xFF if loop else 0x00)
    return out
E = 9  # frames per eighth note (~200 bpm, pop-punk tempo)
def eighths(notes, d=E):
    seq = []
    for n in notes.split():
        if n.endswith('_q'): seq.append((n[:-2], d*2))
        else: seq.append((n, d))
    return seq
MEL = eighths("""
E5 E5 G5 E5 D5 C5 D5 E5   D5 D5 G5 D5 B4 G4 B4 D5   C5 C5 E5 C5 A4 C5 E5 A5   A4 C5 F5 E5 D5 C5 A4 G4
E5 G5 C6 G5 E5 G5 E5 C5   D5 G5 B5 G5 D5 G5 B4 D5   E5_q E5 D5 C5_q A4 C5     F5 E5 D5 C5 D5_q G4 R
""")
def bass_bar(root, oct_root):
    return [(root, E)] * 6 + [(oct_root, E), (root, E)]
BASS = []
for _ in range(2):
    BASS += bass_bar('C3', 'C4') + bass_bar('G2', 'G3') + bass_bar('A2', 'A3') + bass_bar('F2', 'F3')
CLEAR_MEL = eighths("C5 E5 G5 C6_q R G5 C6_q R R", 7) + [('E6', 40)]
CLEAR_BASS = eighths("C3 C3 C3 C3_q R G2 C3_q R R", 7) + [('C3', 40)]
DEATH_MEL = eighths("B4 F5 R F5 F5 E5 D5 C5_q E4 R E4 C4_q", 8)
DEATH_BASS = [('R', 8)]
TITLE_MEL = MEL
SONGS = {
 'mus_main_p': song(MEL), 'mus_main_t': song(BASS, tri=True),
 'mus_clear_p': song(CLEAR_MEL, loop=False), 'mus_clear_t': song(CLEAR_BASS, tri=True, loop=False),
 'mus_death_p': song(DEATH_MEL, loop=False), 'mus_death_t': song(DEATH_BASS, tri=True, loop=False),
 'mus_rescue_p': song(eighths("G4 C5 E5 G5 E5 C5 A4 D5 F5 A5 F5 D5 B4 D5 G5 B5 D6 B5 C6_q R E6 C6_q G6_q", 7), loop=False),
 'mus_rescue_t': song(eighths("C3_q C3_q F2_q F2_q G2_q G2_q C3_q R C3_q R C3_q", 7), tri=True, loop=False),
}
# SFX: pulse1 frames (vol, lo, hi) end 0xFF ; noise frames (vol, period) end 0xFF
def pper(m): return round(CPU / (16 * freq(m)) - 1)
def pulse_frames(lst):
    out = []
    for m, v in lst:
        p = pper(m) if isinstance(m, (int, float)) else pper(midi(m))
        out += [v, p & 0xFF, p >> 8]
    return out + [0xFF]
SFX_P = {
 'jump':  pulse_frames([(60 + i * 1.6, 10 - i // 2) for i in range(10)]),
 'bone':  pulse_frames([('B5', 10)] * 3 + [('E6', 10 - i) for i in range(9)]),
 'stomp': pulse_frames([(55 - i * 2, 12 - i) for i in range(8)]),
 'bump':  pulse_frames([('C3', 10)] * 3 + [('A2', 6)] * 3),
 # small-dog 'arf!': quick rise then fall (old low bark: D3 E3 F3 E3 D3 C3 A2 G2)
 'bark':  pulse_frames([('G4', 11), ('C5', 15), ('D5', 15), ('C5', 13), ('A4', 11), ('G4', 9), ('E4', 7), ('D4', 5), ('C4', 3)]),
 'power': pulse_frames([(n, 10) for n in ('C5','C5','E5','E5','G5','G5','C6','C6','E6','E6','G6','G6','C7','C7','C7')]),
 'hurt':  pulse_frames([(72 - i * 2, 10) for i in range(12)]),
 'oneup': pulse_frames([(n, 9) for n in ('E6','E6','E6','G6','G6','G6','E7','E7','E7','C7','C7','D7','D7','G7','G7','G7')]),
 'tick':  pulse_frames([('A6', 6), ('A6', 3)]),
 'pause': pulse_frames([('E6', 8)] * 4 + [('C6', 8)] * 4 + [('E6', 8)] * 4),
 'pop':   pulse_frames([(84 - i * 3, 12 - i) for i in range(6)]),
 # hit: small-dog 'ki-yi!' yelp, two short high cries
 'yelp':  pulse_frames([('C6', 13), ('F6', 15), ('A6', 15), ('G6', 12), ('E6', 9), ('E6', 0), ('E6', 0),
                        ('D6', 12), ('G6', 13), ('F6', 10), ('D6', 7), ('B5', 4)]),
 # falling into a pit: a long sliding 'aaah' downwards
 'fall':  pulse_frames([(86 - i * 0.8, 11 - i // 4) for i in range(26)]),
 # cheat code accepted: fast sparkly arpeggio run up, then a held high chord tone
 'cheat': pulse_frames([(n, 12) for n in ('G5','B5','D6','G6','A5','C#6','E6','A6','B5','D#6','F#6','B6') for _ in range(3)]
                       + [('B6', 13 - i // 3) for i in range(24)]),
}
SFX_N = {
 'stomp': [10, 0x0C, 8, 0x0D, 5, 0x0E, 0xFF],
 'bark':  [13, 0x03, 9, 0x04, 5, 0x05, 0xFF],   # raspy attack (old: 12,0x04 10,0x05 6,0x06)
 'bump':  [8, 0x0D, 4, 0x0E, 0xFF],
 'pop':   [12, 0x02, 6, 0x03, 0xFF],
}
SFX_ORDER = ['jump','bone','stomp','bump','bark','power','hurt','oneup','tick','pause','pop','yelp','fall','cheat']

# ---------------------------------------------------------------- emit chr.bin
def table_bytes(t):
    return b''.join(s if s is not None else bytes(16) for s in t.slots)
chr_bin = table_bytes(bg) + table_bytes(sp) + table_bytes(port) + bytes(4096)
assert len(chr_bin) == 16384
open(os.path.join(BUILD, 'chr.bin'), 'wb').write(chr_bin)

# ---------------------------------------------------------------- emit assets.h
H = []
def arr(name, data, typ='unsigned char'):
    H.append('const %s %s[%d] = {%s};' % (typ, name, len(data), ','.join(str(x) for x in data)))
H.append('/* generated by gen_assets.py - do not edit */')
for i, n in enumerate(MT_ORDER): H.append('#define MT_%s %d' % (n, i))
H.append('#define MT_COUNT %d' % len(MT_ORDER))
arr('mt_tl', [t[0] for t in mt_tiles]); arr('mt_tr', [t[1] for t in mt_tiles])
arr('mt_bl', [t[2] for t in mt_tiles]); arr('mt_br', [t[3] for t in mt_tiles])
arr('mt_pal', mt_pal); arr('mt_solid', mt_solid)
H.append('#define HUDDOT_TILE %d' % HUDDOT_TILE)
H.append('#define HUDBONE_TILE %d' % HUDBONE_TILE)
H.append('#define SPR0_TILE %d' % SPR0_TILE)
arr('spr_bal_r', BAL_RED); arr('spr_bal_g', BAL_GOLD)
arr('rig_str', RIG_STR); arr('spr_basket', BASKET); arr('spr_conf', CONF)
H.append('#define STAR_TILE %d' % STAR[0])
for k in FRAME_KEYS + tuple(x + '_left' for x in FRAME_KEYS):
    arr('barry_%s' % k, barry_tiles[k])
arr('barry_band', [barry_band[k] for k in FRAME_KEYS])
arr('barry_band_l', [barry_band[k + '_left'] for k in FRAME_KEYS])
H.append('#define BAND_X %d' % BAND_X); H.append('#define BAND_XL %d' % (16 - BAND_X)); H.append('#define BAND_Y %d' % BAND_Y)
for nm, t in (('vac1', VAC1), ('vac2', VAC2), ('vacsq', VACSQ), ('crow1', CROW1), ('crow2', CROW2),
              ('hedge1', HEDGE1), ('hedge2', HEDGE2), ('bone_it', BONE_IT), ('treat_it', TREAT_IT), ('duck_it', DUCK_IT),
              ('bark_spr', BARK), ('roly1', ROLY1), ('roly2', ROLY2), ('koi', KOI), ('jelly', JELLY), ('ember', EMBERB),
              ('squirrel', SQUIRREL), ('magpie', MAGPIE), ('burr', BURR), ('rocket', ROCKET), ('plat', PLAT),
              ('boss_v', BOSSV), ('boss_c', BOSSC)):
    arr('spr_' + nm, t)
for nm, t in (('SPARK', SPARK), ('ACORN', ACORN), ('DUST', DUST), ('BOLT', BOLT), ('BUBBLE', BUBBLE)):
    H.append('#define %s_TILE %d' % (nm, t))
# map blobs: 256-byte aligned in the 96 KB of data banks; game.c copies one to work RAM at $6000
blob = bytearray(); m_page = []; m_pages = []
for L in MAPS:
    d = [L.w, L.theme, L.time // 10, L.flags, L.goal, 255 if L.check is None else L.check, len(L.burrows), len(L.gates)]
    d += THEME_PALS[L.theme]                               # 32 palette bytes at 8
    d += list(L.name.encode().ljust(24, b'\0'))            # stage name at 40
    for b in L.burrows: d += list(b)
    for g in L.gates: d += list(g)
    for c, r, t, par in L.objs: d += [c, r, t, par]
    d.append(255)
    d += [len(d) & 0xFF, len(d) >> 8]          # placeholder, replaced below by the map offset
    off = len(d)
    d[-2], d[-1] = off & 0xFF, off >> 8
    for r in range(ROWS): d += [MT_ID[n] for n in L.g[r]]
    assert len(d) <= 0x1000, (L.name, len(d))
    pages = (len(d) + 255) // 256
    m_page.append(len(blob) // 256); m_pages.append(pages)
    blob += bytes(d) + bytes(pages * 256 - len(d))
assert len(blob) <= 96 * 1024, len(blob)
print('map data', len(blob), 'bytes of', 96 * 1024)
open(os.path.join(BUILD, 'maps.bin'), 'wb').write(blob + bytes(96 * 1024 - len(blob)))
arr('map_page', m_page, 'unsigned int'); arr('map_pages', m_pages)
arr('park_pal', THEME_PALS[0])
arr('title_pal', TITLE_PAL); arr('card_pal', CARD_PAL)
arr('portrait', port_map)
H.append('#define PORT_W %d' % (PW // 8)); H.append('#define PORT_H %d' % (PH // 8))
for k, v in SONGS.items(): arr(k, v)
for i, k in enumerate(SFX_ORDER):
    H.append('#define SFX_%s %d' % (k.upper(), i))
    arr('sfxp_%s' % k, SFX_P[k])
    if k in SFX_N: arr('sfxn_%s' % k, SFX_N[k])
H.append('const unsigned char* const sfx_ptab[] = {%s};' % ','.join('sfxp_' + k for k in SFX_ORDER))
H.append('const unsigned char* const sfx_ntab[] = {%s};' % ','.join(('sfxn_' + k) if k in SFX_N else '0' for k in SFX_ORDER))
open(os.path.join(BUILD, 'assets.h'), 'w').write('\n'.join(H) + '\n')

# ---------------------------------------------------------------- previews
def draw_tiles(tab, idxs, cols, pal):
    rows = (len(idxs) + cols - 1) // cols
    im = Image.new('RGB', (cols * 8, rows * 8), rgb(pal[0]))
    for n, ti in enumerate(idxs):
        b = tab.slots[ti]
        for y in range(8):
            for x in range(8):
                v = ((b[y] >> (7 - x)) & 1) | (((b[y + 8] >> (7 - x)) & 1) << 1)
                if v: im.putpixel(((n % cols) * 8 + x, (n // cols) * 8 + y), rgb(pal[v]))
    return im
sheet = Image.new('RGB', (5 * 28 + 8, 40), rgb(0x21))
for i, k in enumerate(FRAME_KEYS + tuple(x + '_left' for x in FRAME_KEYS)):
    t = barry_tiles[k][:]
    im = draw_tiles(sp, t, 3, [0x21, 0x0F, 0x30, 0x07])
    col = draw_tiles(sp, [t[4]], 1, [0x21, 0x0F, 0x30, 0x16])
    im.paste(col, (8, 8))
    sheet.paste(im, (2 + (i % 5) * 28, 2 + (i // 5) * 20))
sheet.resize((sheet.width * 6, sheet.height * 6), Image.NEAREST).save(os.path.join(BUILD, 'barry_preview.png'))
en = Image.new('RGB', (6 * 20, 20), rgb(0x21))
for i, (t, pal) in enumerate(((VAC1, [0x21,0x0F,0x00,0x10]), (CROW1, [0x21,0x0F,0x00,0x10]), (CROW2, [0x21,0x0F,0x00,0x10]),
                             (HEDGE1, [0x21,0x0F,0x17,0x27]), (BARK, [0x21,0x0F,0x30,0x16]), (VACSQ, [0x21,0x0F,0x00,0x10]))):
    en.paste(draw_tiles(sp, t, 2, pal), (2 + i * 20, 2))
for i, t in enumerate((CROW1, CROW2)):
    en.paste(draw_tiles(sp, t, 2, [0x21, 0x0F, 0x00, 0x10]), (22 + i * 20, 2))
en.resize((en.width * 5, en.height * 5), Image.NEAREST).save(os.path.join(BUILD, 'enemy_preview.png'))
# level maps preview
COL = {1: (255, 0, 255), 2: (0, 0, 0), 3: (160, 80, 0), 4: (255, 128, 0), 5: (255, 200, 0), 6: (200, 200, 255), 7: (255, 255, 0),
       8: (140, 70, 20), 9: (255, 255, 255), 10: (90, 90, 90), 11: (255, 0, 0), 13: (0, 255, 255), 14: (0, 255, 0), 15: (255, 80, 80), 16: (0, 128, 0)}
for i, L in enumerate(MAPS):
    pal = THEME_PALS[L.theme]
    im = Image.new('RGB', (L.w * 16, ROWS * 16), rgb(pal[0]))
    tiles = {}
    for r in range(ROWS):
        for c in range(L.w):
            mid = MT_ID[L.g[r][c]]
            if mid not in tiles:
                p = pal[mt_pal[mid] * 4: mt_pal[mid] * 4 + 4]
                tiles[mid] = draw_tiles(bg, mt_tiles[mid], 2, p)
            im.paste(tiles[mid], (c * 16, r * 16))
    for c, r, t, par in L.objs:
        for dx in range(4, 12):
            for dy in range(4, 12): im.putpixel((c*16+dx, r*16+dy), COL[t])
    name = '%d-%d' % (i // 4 + 1, i % 4 + 1) if i < 32 else {32: '8-4b', 33: '8-4c'}.get(i, 'room%d' % (i - 33))
    im.save(os.path.join(BUILD, 'maps', name + '.png'))
print('BG tiles used', bg.used(), 'SP tiles used', sp.used(), 'title tiles', port.used(), 'portrait pal', [hex(c) for c in PORT_PAL])
