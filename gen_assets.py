# Builds CHR (chr.bin), assets.h (levels, metatiles, palettes, music, sfx) and preview PNGs
# for "Barry's Big Walk" NES ROM.  Run with ComfyUI's venv python (needs PIL).
import os, sys, itertools
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, 'build')
os.makedirs(BUILD, exist_ok=True)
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

bg = Table(); sp = Table()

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
    for t in (bg, sp): t.put(ord(ch), glyph(ch))
for code in FONT_CODES:            # unused font codes stay blank
    for t in (bg, sp):
        if t.slots[code] is None: t.put(code, [[0]*8]*8)
# the sprite table doubles as the title/ending BG table (text only uses glyphs), so blank font codes that no
# text uses are free for sprites.  "'" is kept blank because a string in game.c prints it.
for code in FONT_CODES:
    if chr(code) not in F and chr(code) != "'":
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
.121.....121...."""), 1, 0)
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

MT_ORDER = ['SKY','GRASS','DIRT','STONE','BOXB','BOXT','USED','BONE','CLOUDL','CLOUDR','BUSHL','BUSHR',
            'LOG','ROOFL','ROOFR','WALLL','WALLR','WATERT','WATER','STUMPT','STUMP','FENCE','LANTERN']
MT_ID = {n: i for i, n in enumerate(MT_ORDER)}
mt_tiles = []   # list of (tl,tr,bl,br)
mt_pal = []; mt_solid = []
for n in MT_ORDER:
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
        port_map.append(sp.add(t))
pv = Image.new('RGB', (PW, PH))
for y in range(PH):
    for x in range(PW): pv.putpixel((x, y), pal_rgb[idx[y][x]])
pv.resize((PW*4, PH*4), Image.NEAREST).save(os.path.join(BUILD, 'portrait_preview.png'))

# ---------------------------------------------------------------- levels
ROWS = 13
class Level:
    def __init__(s, w):
        s.w = w; s.g = [['SKY']*w for _ in range(ROWS)]; s.objs = []
    def set(s, c, r, n):
        if 0 <= c < s.w and 0 <= r < ROWS: s.g[r][c] = n
    def ground(s, c0, c1, top=11):
        for c in range(c0, c1):
            for r in range(top, ROWS): s.set(c, r, 'G')
    def pit(s, c0, c1):
        for c in range(c0, c1):
            for r in range(ROWS): s.set(c, r, 'SKY')
    def water(s, c0, c1):
        s.pit(c0, c1)
        for c in range(c0, c1): s.set(c, 11, 'WATERT'); s.set(c, 12, 'WATER')
    def row(s, c, r, txt):
        m = {'S':'STONE','?':'BOXB','T':'BOXT','o':'BONE','L':'LOG','U':'USED','N':'LANTERN','F':'FENCE'}
        for i, ch in enumerate(txt):
            if ch != ' ': s.set(c+i, r, m[ch])
    def cloud(s, c, r): s.set(c, r, 'CLOUDL'); s.set(c+1, r, 'CLOUDR')
    def bush(s, c, r=10): s.set(c, r, 'BUSHL'); s.set(c+1, r, 'BUSHR')
    def stump(s, c, h, base=10):
        for i in range(h): s.set(c, base - i, 'STUMP')
        s.set(c, base - h + 1, 'STUMPT')
    def stairs(s, c, n, up=True, base=10, mat='STONE'):
        for i in range(n):
            hgt = i + 1 if up else n - i
            for k in range(hgt): s.set(c + i, base - k, mat)
    def house(s, c):
        s.set(c, 9, 'ROOFL'); s.set(c+1, 9, 'ROOFR'); s.set(c, 10, 'WALLL'); s.set(c+1, 10, 'WALLR')
        s.goal = c
    def enemy(s, c, r, t): s.objs.append((c, r, t))
    def finish(s):
        g = s.g
        for r in range(ROWS):
            for c in range(s.w):
                if g[r][c] == 'G':
                    g[r][c] = 'GRASS' if (r == 0 or g[r-1][c] not in ('G', 'GRASS', 'DIRT')) else 'DIRT'
        s.objs.sort()
        return s

VAC, CROW, HEDGE = 1, 2, 3

def level1():
    L = Level(176)
    L.ground(0, 176)
    for c in range(2, 176, 13): L.cloud(c, 1 + (c * 7) % 3)
    for c in (6, 30, 58, 92, 118, 146): L.bush(c)
    L.row(3, 10, 'FFFF')
    L.row(12, 7, '?')
    L.row(16, 7, 'S?STS')
    L.row(18, 3, '?')
    L.row(24, 6, 'oooo')
    L.stump(28, 2)
    L.stump(38, 3)
    L.stump(46, 3)
    L.enemy(22, 10, VAC); L.enemy(34, 10, VAC); L.enemy(42, 10, VAC); L.enemy(43, 10, VAC)
    L.row(40, 7, 'ooo')
    L.pit(54, 56)
    L.row(53, 7, 'oooo')
    L.row(60, 7, 'S?S?')
    L.row(64, 3, 'SSSSSSSS')
    L.row(65, 2, 'oooooo')
    L.enemy(66, 2, VAC)
    L.enemy(70, 6, CROW)
    L.pit(72, 75)
    L.row(78, 7, '?')
    L.row(84, 7, 'S?S')
    L.row(85, 3, 'T')
    L.enemy(86, 10, VAC); L.enemy(90, 10, HEDGE)
    L.row(92, 6, 'ooo')
    L.stairs(96, 4)
    L.pit(100, 102)
    L.stairs(102, 4, up=False)
    L.row(99, 4, 'oo')
    L.enemy(108, 10, VAC); L.enemy(110, 10, VAC)
    L.row(110, 7, '?T?')
    L.enemy(116, 10, HEDGE); L.enemy(120, 5, CROW)
    L.pit(124, 132)
    L.row(125, 9, 'LL'); L.row(129, 9, 'LL')
    L.row(125, 5, 'oo'); L.row(129, 5, 'oo')
    L.row(136, 6, 'ooooo')
    L.enemy(138, 10, VAC); L.enemy(142, 10, VAC); L.enemy(144, 4, CROW)
    L.stairs(150, 8)
    L.row(158, 10, 'S')
    for r in range(3, 11): L.set(158, r, 'STONE')
    L.house(166)
    L.check = 88
    L.name = 'PARK'
    return L.finish()

def level2():
    L = Level(176)
    L.ground(0, 176)
    for c in range(4, 176, 11): L.cloud(c, 1 + (c * 5) % 3)
    for c in (8, 44, 82, 120, 150): L.bush(c)
    L.row(12, 7, '?S?')
    L.enemy(18, 10, HEDGE)
    L.water(22, 26)
    L.row(22, 8, 'oooo')
    L.stump(28, 2); L.stump(32, 3)
    L.enemy(30, 10, VAC)
    L.water(34, 40)
    L.row(35, 8, 'LL'); L.row(38, 6, 'L')
    L.row(35, 6, 'oo')
    L.enemy(37, 3, CROW)
    L.row(46, 7, 'S?SS')
    L.row(47, 3, 'T')
    L.enemy(50, 10, HEDGE); L.enemy(54, 10, VAC)
    L.water(58, 66)
    L.row(59, 8, 'LLL'); L.row(63, 6, 'LL')
    L.row(59, 6, 'ooo'); L.row(63, 4, 'oo')
    L.enemy(62, 4, CROW)
    L.stump(68, 2); L.stump(71, 4); L.stump(74, 6)
    L.row(73, 2, 'ooo')
    L.water(75, 79)
    L.stump(79, 6); L.stump(80, 4)
    L.enemy(86, 10, VAC); L.enemy(88, 10, VAC); L.enemy(92, 6, CROW)
    L.row(90, 7, '???')
    L.water(96, 104)
    L.row(97, 9, 'LL'); L.row(100, 7, 'LL'); L.row(103, 9, 'L')
    L.row(100, 5, 'oo')
    L.enemy(108, 10, HEDGE); L.enemy(111, 10, HEDGE)
    L.row(114, 7, 'S?S')
    L.water(118, 121)
    L.enemy(124, 10, VAC); L.enemy(126, 5, CROW); L.enemy(130, 10, HEDGE)
    L.row(128, 6, 'oooo')
    L.water(134, 142)
    L.row(135, 8, 'L'); L.row(137, 6, 'L'); L.row(139, 4, 'L'); L.row(141, 7, 'L')
    L.row(139, 2, 'o')
    L.stairs(148, 6, mat='STUMP')
    for c in range(148, 154): L.set(c, 10 - (c - 148), 'STUMPT')
    L.house(164)
    L.enemy(158, 10, VAC)
    L.check = 82
    L.name = 'RIVERSIDE'
    return L.finish()

def level3():
    L = Level(184)
    L.ground(0, 184)
    for c in range(3, 184, 9): L.set(c, 10, 'LANTERN')
    L.row(10, 7, 'S?S?S')
    L.row(12, 3, 'T')
    L.enemy(16, 10, VAC); L.enemy(20, 10, HEDGE)
    L.stairs(24, 3); L.pit(27, 30); L.stairs(30, 3, up=False)
    L.row(27, 5, 'ooo')
    L.enemy(34, 10, VAC); L.enemy(36, 10, VAC); L.enemy(38, 6, CROW)
    L.row(40, 7, 'SSSSSS'); L.row(42, 3, 'SS'); L.row(40, 6, 'oooooo')
    L.enemy(44, 10, HEDGE)
    L.pit(50, 54)
    L.row(51, 8, 'SS')
    L.enemy(56, 10, VAC); L.enemy(60, 4, CROW); L.enemy(62, 10, HEDGE)
    L.row(58, 7, '?S?S?')
    L.stairs(66, 5)
    L.pit(71, 75)
    L.row(72, 5, 'oo')
    L.stairs(75, 5, up=False)
    L.enemy(80, 10, VAC); L.enemy(83, 10, VAC); L.enemy(86, 10, VAC)
    L.row(84, 7, 'T')
    L.enemy(90, 5, CROW); L.enemy(94, 3, CROW)
    L.pit(98, 106)
    L.row(99, 8, 'SS'); L.row(102, 6, 'SS'); L.row(104, 8, 'S')
    L.row(102, 4, 'oo')
    L.enemy(110, 10, HEDGE); L.enemy(114, 10, HEDGE); L.enemy(116, 10, VAC)
    L.row(112, 7, 'S?S?S')
    L.row(113, 3, 'ooo')
    L.pit(122, 124); L.pit(128, 130); L.pit(134, 136)
    L.enemy(126, 10, VAC); L.enemy(132, 10, VAC); L.enemy(131, 5, CROW)
    L.row(140, 7, '???')
    L.enemy(144, 10, HEDGE); L.enemy(148, 10, VAC); L.enemy(150, 4, CROW)
    L.stairs(156, 8)
    for r in range(3, 11): L.set(164, r, 'STONE')
    L.house(174)
    L.check = 90
    L.name = 'TEMPLE STREET'
    return L.finish()

LEVELS = [level1(), level2(), level3()]

# ---------------------------------------------------------------- palettes
def pal_block(sky, bg3):
    return [sky, 0x0F, 0x17, 0x29,   sky, 0x0F, 0x30, 0x10,   sky, 0x0F, 0x27, 0x37,   sky] + bg3 + \
           [sky, 0x0F, 0x30, 0x07,   sky, 0x0F, 0x30, 0x16,   sky, 0x0F, 0x00, 0x10,   sky, 0x0F, 0x17, 0x27]
LEVEL_PALS = [pal_block(0x21, [0x0F, 0x00, 0x10]),
              pal_block(0x22, [0x0F, 0x11, 0x21]),
              pal_block(0x13, [0x0F, 0x00, 0x10])]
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
chr_bin = table_bytes(bg) + table_bytes(sp)
assert len(chr_bin) == 8192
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
              ('bark_spr', BARK)):
    arr('spr_' + nm, t)
for i, L in enumerate(LEVELS):
    flat = []
    for r in range(ROWS):
        flat += [MT_ID[n] for n in L.g[r]]
    arr('lv%d_map' % i, flat)
    o = []
    for c, r, t in L.objs: o += [c, r, t]
    arr('lv%d_obj' % i, o + [255, 0, 0])
    H.append('#define LV%d_W %d' % (i, L.w))
    H.append('#define LV%d_GOAL %d' % (i, L.goal))
    H.append('#define LV%d_CHECK %d' % (i, L.check))
    H.append('const char lv%d_name[] = "%s";' % (i, L.name))
    arr('lv%d_pal' % i, LEVEL_PALS[i])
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
for i, L in enumerate(LEVELS):
    pal = LEVEL_PALS[i]
    im = Image.new('RGB', (L.w * 16, ROWS * 16), rgb(pal[0]))
    for r in range(ROWS):
        for c in range(L.w):
            mid = MT_ID[L.g[r][c]]
            p = pal[mt_pal[mid] * 4: mt_pal[mid] * 4 + 4]
            im.paste(draw_tiles(bg, mt_tiles[mid], 2, p), (c * 16, r * 16))
    for c, r, t in L.objs:
        for dx in range(4, 12):
            for dy in range(4, 12): im.putpixel((c*16+dx, r*16+dy), (255, 0, 255) if t == 1 else (0, 0, 0) if t == 2 else (160, 80, 0))
    im.save(os.path.join(BUILD, 'level%d_preview.png' % (i + 1)))
print('BG tiles used', bg.used(), 'SP tiles used', sp.used(), 'portrait pal', [hex(c) for c in PORT_PAL])
