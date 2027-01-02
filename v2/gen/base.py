# shared: NES colours, the three tile tables (bg, sp, port), grid/tile helpers
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the v2 folder
BUILD = os.path.join(HERE, 'build')
os.makedirs(os.path.join(BUILD, 'maps'), exist_ok=True)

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

def spr16(s, w=16, h=16):
    r = [l.strip() for l in s.strip('\n').split('\n')]
    assert len(r) == h and all(len(l) == w for l in r), [len(l) for l in r]
    return [sp.add(t) for t in split_tiles(grid(r), w, h)]
