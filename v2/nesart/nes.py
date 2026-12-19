# NES picture model used by every mockup in art_review: a background of 8x8 tiles with one 4-colour palette per
# 16x16 area (colour 0 = the shared backdrop), plus OAM sprites (8x8, 3 colours + transparent, 4 sprite palettes).
# Mockups are BUILT in this model (so they are NES-legal by construction) and then verified independently by
# check.py from the saved PNG + JSON.
import json, os
from PIL import Image

# 2C02 palette, the same table as gen_assets.py
NESPAL = [
0x7C7C7C,0x0000FC,0x0000BC,0x4428BC,0x940084,0xA80020,0xA81000,0x881400,0x503000,0x007800,0x006800,0x005800,0x004058,0x000000,0x000000,0x000000,
0xBCBCBC,0x0078F8,0x0058F8,0x6844FC,0xD800CC,0xE40058,0xF83800,0xE45C10,0xAC7C00,0x00B800,0x00A800,0x00A844,0x008888,0x000000,0x000000,0x000000,
0xF8F8F8,0x3CBCFC,0x6888FC,0x9878F8,0xF878F8,0xF85898,0xF87858,0xFCA044,0xF8B800,0xB8F818,0x58D854,0x58F898,0x00E8D8,0x787878,0x000000,0x000000,
0xFCFCFC,0xA4E4FC,0xB8B8F8,0xD8B8F8,0xF8B8F8,0xF8A4C0,0xF0D0B0,0xFCE0A8,0xF8D878,0xD8F878,0xB8F8B8,0xB8F8D8,0x00FCFC,0xF8D8F8,0x000000,0x000000]
FORBIDDEN = {0x0D}          # "blacker than black": never used


def rgb(i):
    c = NESPAL[i]
    return ((c >> 16) & 255, (c >> 8) & 255, c & 255)


def canon(i):
    """the black entries all show the same colour; 0x0F is the canonical black"""
    return 0x0F if NESPAL[i] == 0 else i


# ------------------------------------------------------------------ pixel grids (lists of rows of ints 0..3)
CMAP = {'.': 0, ' ': 0, '0': 0, '1': 1, '2': 2, '3': 3}


def parse(txt, w=None, h=None):
    rows = [l.strip() for l in txt.strip('\n').split('\n')]
    rows = [r for r in rows if r]
    g = [[CMAP[c] for c in r] for r in rows]
    if w is not None:
        assert all(len(r) == w for r in g), ('width', [len(r) for r in g])
    if h is not None:
        assert len(g) == h, ('height', len(g))
    return g


def blank(w, h):
    return [[0] * w for _ in range(h)]


def hflip(g):
    return [list(reversed(r)) for r in g]


def vflip(g):
    return [list(r) for r in reversed(g)]


def tiles_of(g):
    """split a grid into 8x8 tiles, row-major: list of 64-tuples"""
    h, w = len(g), len(g[0])
    out = []
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            out.append(tuple(g[ty + y][tx + x] for y in range(8) for x in range(8)))
    return out


def tile_h(t):
    return tuple(t[y * 8 + 7 - x] for y in range(8) for x in range(8))


def tile_v(t):
    return tuple(t[(7 - y) * 8 + x] for y in range(8) for x in range(8))


def tile_canon_sprite(t):
    """sprites can be flipped by hardware: one CHR tile serves all four orientations"""
    return min(t, tile_h(t), tile_v(t), tile_h(tile_v(t)))


def blit(dst, src, x, y, transparent=True):
    for j, row in enumerate(src):
        for i, v in enumerate(row):
            if 0 <= y + j < len(dst) and 0 <= x + i < len(dst[0]) and (v or not transparent):
                dst[y + j][x + i] = v


# ------------------------------------------------------------------ a screen (or a strip) in NES form
class Screen:
    def __init__(self, w_tiles=32, h_tiles=30, backdrop=0x21):
        self.wt, self.ht = w_tiles, h_tiles
        self.tile = [[(0,) * 64 for _ in range(w_tiles)] for _ in range(h_tiles)]
        self.attr = [[0] * (w_tiles // 2) for _ in range(h_tiles // 2)]
        self.bgp = [[backdrop, 0x0F, 0x30, 0x10] for _ in range(4)]
        self.spp = [[backdrop, 0x0F, 0x30, 0x10] for _ in range(4)]
        self.oam = []          # dicts: x, y, t (64-tuple), p, h, v
        self.meta = {}

    def set_backdrop(self, c):
        for p in self.bgp + self.spp:
            p[0] = c

    def set_bg_pals(self, pals):
        for i, p in enumerate(pals):
            self.bgp[i] = [self.bgp[i][0]] + list(p)

    def set_sp_pals(self, pals):
        for i, p in enumerate(pals):
            self.spp[i] = [self.spp[i][0]] + list(p)

    def put_meta(self, mx, my, tiles4, pal):
        """a 16x16 metatile at metatile coords; tiles4 = 4 patterns tl,tr,bl,br"""
        tx, ty = mx * 2, my * 2
        if not (0 <= mx < self.wt // 2 and 0 <= my < self.ht // 2):
            return
        self.tile[ty][tx], self.tile[ty][tx + 1], self.tile[ty + 1][tx], self.tile[ty + 1][tx + 1] = tiles4
        self.attr[my][mx] = pal

    def put_tile(self, tx, ty, t):
        if 0 <= tx < self.wt and 0 <= ty < self.ht:
            self.tile[ty][tx] = t

    def set_attr(self, mx, my, pal):
        if 0 <= mx < self.wt // 2 and 0 <= my < self.ht // 2:
            self.attr[my][mx] = pal

    def spr(self, x, y, t, p, h=False, v=False):
        if -7 <= x < self.wt * 8 and -7 <= y < self.ht * 8:
            self.oam.append(dict(x=x, y=y, t=t, p=p, h=h, v=v))

    def metasprite(self, x, y, g, p, h=False, v=False, skip_empty=True):
        """grid g (w,h multiples of 8) drawn as 8x8 sprites with hardware flips"""
        if h:
            g = hflip(g)
        if v:
            g = vflip(g)
        wt, ht = len(g[0]) // 8, len(g) // 8
        ts = tiles_of(g)
        for j in range(ht):
            for i in range(wt):
                t = ts[j * wt + i]
                if skip_empty and not any(t):
                    continue
                # store the un-flipped CHR pattern + flip bits, like real OAM
                base = t
                if h:
                    base = tile_h(base)
                if v:
                    base = tile_v(base)
                self.spr(x + i * 8, y + j * 8, base, p, h, v)

    # ---- rendering
    def render_bg(self):
        im = Image.new('RGB', (self.wt * 8, self.ht * 8), rgb(self.bgp[0][0]))
        px = im.load()
        for ty in range(self.ht):
            for tx in range(self.wt):
                t = self.tile[ty][tx]
                pal = self.bgp[self.attr[ty // 2][tx // 2]]
                for k, v in enumerate(t):
                    if v:
                        px[tx * 8 + k % 8, ty * 8 + k // 8] = rgb(pal[v])
        return im

    def render(self, bg=None):
        im = (bg or self.render_bg()).copy()
        px = im.load()
        W, H = im.size
        for o in reversed(self.oam):                 # OAM 0 is in front: draw it last
            t = o['t']
            if o['h']:
                t = tile_h(t)
            if o['v']:
                t = tile_v(t)
            pal = self.spp[o['p']]
            for k, v in enumerate(t):
                if v:
                    x, y = o['x'] + k % 8, o['y'] + k // 8
                    if 0 <= x < W and 0 <= y < H:
                        px[x, y] = rgb(pal[v])
        return im

    def save(self, folder, name, scale=1, extra=None):
        os.makedirs(folder, exist_ok=True)
        bg = self.render_bg()
        bg.save(os.path.join(folder, name + '_bg.png'))
        full = self.render(bg)
        full.save(os.path.join(folder, name + '.png'))
        if scale > 1:
            full.resize((full.width * scale, full.height * scale), Image.NEAREST).save(os.path.join(folder, name + '_x%d.png' % scale))
        d = dict(bg_pals=self.bgp, sp_pals=self.spp,
                 oam=[dict(x=o['x'], y=o['y'], p=o['p'], h=o['h'], v=o['v'], t=''.join(str(v) for v in o['t'])) for o in self.oam],
                 meta=self.meta)
        if extra:
            d.update(extra)
        json.dump(d, open(os.path.join(folder, name + '.json'), 'w'))
        return full


def grid_image(g, pal, scale=1, bgc=None):
    """an index grid as an RGB image with a 4-entry palette (0 = pal[0] or bgc)"""
    h, w = len(g), len(g[0])
    im = Image.new('RGB', (w, h), rgb(pal[0]) if bgc is None else bgc)
    px = im.load()
    for y in range(h):
        for x in range(w):
            if g[y][x]:
                px[x, y] = rgb(pal[g[y][x]])
    if scale > 1:
        im = im.resize((w * scale, h * scale), Image.NEAREST)
    return im
