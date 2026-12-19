# Small pixel-painting helpers on index canvases (values 0..3).  Everything here is deterministic.
from PIL import Image, ImageDraw


class Canvas:
    def __init__(self, w, h, fill=0):
        self.w, self.h = w, h
        self.im = Image.new('L', (w, h), fill)
        self.d = ImageDraw.Draw(self.im)

    def px(self, x, y, v):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.im.putpixel((x, y), v)

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.im.getpixel((x, y))
        return 0

    def rect(self, x0, y0, x1, y1, v):
        self.d.rectangle((x0, y0, x1, y1), fill=v)

    def line(self, pts, v, w=1):
        self.d.line(pts, fill=v, width=w)

    def ellipse(self, box, v, outline=None):
        self.d.ellipse(box, fill=v, outline=outline)

    def poly(self, pts, v, outline=None):
        self.d.polygon(pts, fill=v, outline=outline)

    def text(self, x, y, rows, mapping=None):
        """stamp a string pattern; '.' leaves the pixel"""
        mp = mapping or {'1': 1, '2': 2, '3': 3, '0': 0}
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in mp:
                    self.px(x + i, y + j, mp[ch])

    def grid(self):
        return [[self.im.getpixel((x, y)) for x in range(self.w)] for y in range(self.h)]

    def replace(self, a, b):
        for y in range(self.h):
            for x in range(self.w):
                if self.im.getpixel((x, y)) == a:
                    self.im.putpixel((x, y), b)

    def outline(self, v, where=0, diag=False):
        """paint v on 'where' pixels that touch a non-'where' pixel (an outline around shapes)"""
        g = self.grid()
        for y in range(self.h):
            for x in range(self.w):
                if g[y][x] != where:
                    continue
                nb = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (-1, -1), (1, -1), (-1, 1)] if diag else [])
                for dx, dy in nb:
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < self.w and 0 <= yy < self.h and g[yy][xx] not in (where, v):
                        self.im.putpixel((x, y), v)
                        break

    def shade_edges(self, inside, light, dark, lx=-1, ly=-1):
        """for pixels of colour 'inside': the edge facing the light (lx,ly) gets 'light', the opposite edge 'dark'"""
        g = self.grid()
        for y in range(self.h):
            for x in range(self.w):
                if g[y][x] != inside:
                    continue
                ax, ay = x + lx, y + ly
                bx, by = x - lx, y - ly
                a_out = not (0 <= ax < self.w and 0 <= ay < self.h) or g[ay][ax] != inside
                b_out = not (0 <= bx < self.w and 0 <= by < self.h) or g[by][bx] != inside
                if a_out and light is not None:
                    self.im.putpixel((x, y), light)
                elif b_out and dark is not None:
                    self.im.putpixel((x, y), dark)

    def metas(self):
        """split into 16x16 metatile grids, row-major list of lists"""
        out = []
        for my in range(0, self.h, 16):
            row = []
            for mx in range(0, self.w, 16):
                row.append([[self.im.getpixel((mx + x, my + y)) for x in range(16)] for y in range(16)])
            out.append(row)
        return out


def h32(x, y, s=0):
    """small deterministic hash"""
    n = (x * 374761393 + y * 668265263 + s * 2246822519) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return n ^ (n >> 16)


def rnd(x, y, s=0):
    return (h32(x, y, s) & 0xFFFF) / 65536.0


def rows(txt):
    r = [l.strip() for l in txt.strip('\n').split('\n')]
    return [l for l in r if l]


def g16(txt):
    r = rows(txt)
    if not (len(r) == 16 and all(len(l) == 16 for l in r)):
        import sys
        print('g16 size fix', [len(l) for l in r], file=sys.stderr)
        r = [(l + '.' * 16)[:16] for l in r][:16] + ['.' * 16] * max(0, 16 - len(r))
    return [[{'.': 0, '0': 0, '1': 1, '2': 2, '3': 3}[c] for c in l] for l in r]
