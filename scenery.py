# Per-world background scenery, so the outdoor worlds do not all look like 1-1.  Visual only: it is applied after the
# maps are built, writes only into empty sky cells, and the one new ground tile (SAND) is solid like GRASS.
# Pixel values: 0 sky, 1-3 colours of the tile's background palette (see THEME_PALS).
from PIL import Image, ImageDraw
import levels as LV

PIECES = {}   # name -> (list of metatile names as rows, palette, solid)
MT = {}       # metatile name -> (rows, palette, solid)


def piece(name, w, h, pal, paint, solid=0):
    im = Image.new('L', (w * 16, h * 16), 0)
    paint(ImageDraw.Draw(im))
    grid = []
    for j in range(h):
        grid.append([])
        for i in range(w):
            n = '%s%d%d' % (name, j, i)
            MT[n] = ([''.join('.123'[im.getpixel((i * 16 + x, j * 16 + y))] for x in range(16)) for y in range(16)], pal, solid)
            grid[j].append(n)
    PIECES[name] = grid


def reeds(d):
    for x, top in ((2, 5), (7, 1), (12, 7)):
        d.line([(x, top), (x, 15)], fill=3)
        d.rectangle([x - 1, top + 1, x + 1, top + 5], fill=2, outline=1)


def hill(d):                       # distant tea terrace
    d.pieslice([0, 2, 31, 30], 180, 360, fill=3, outline=1)


def tea(d):
    for x in (0, 8, 16, 24):
        d.ellipse([x, 8, x + 7, 17], fill=3, outline=1)


def palm(d):
    d.line([(17, 12), (15, 22), (16, 31)], fill=2, width=3)
    for end in ((1, 14), (3, 4), (15, 0), (28, 3), (31, 13)):
        d.line([(17, 11), ((17 + end[0]) // 2, (11 + end[1]) // 2 - 3), end], fill=3, width=3)


def pine(d):
    d.rectangle([7, 27, 8, 31], fill=3)
    for top, bot in ((1, 11), (8, 19), (16, 27)):
        d.polygon([(7, top), (8, top), (15, bot), (0, bot)], fill=3, outline=1)


def deadtree(d):
    d.line([(8, 31), (8, 4)], fill=2, width=2)
    for a, b in (((8, 20), (2, 14)), ((8, 12), (14, 6)), ((8, 7), (4, 3))):
        d.line([a, b], fill=2, width=2)


def pagoda(d):
    for y in (0, 8, 16, 24):           # four identical eaves: few unique tiles
        d.polygon([(2, y + 4), (8, y), (23, y), (29, y + 4)], fill=2)
        d.rectangle([8, y + 5, 23, y + 7], fill=3)


def moon(d):
    d.ellipse([1, 1, 14, 14], fill=2)
    d.ellipse([6, -1, 18, 11], fill=0)


def sun(d):                        # half set
    d.pieslice([2, 1, 29, 28], 180, 360, fill=3)
    d.line([(0, 11), (31, 11)], fill=0)


def boat(d):
    d.line([(15, 0), (15, 10)], fill=2)
    d.polygon([(13, 0), (13, 9), (4, 9)], fill=3)
    d.polygon([(1, 11), (30, 11), (25, 15), (6, 15)], fill=2)


def star(d):
    d.line([(4, 1), (4, 7)], fill=2)
    d.line([(1, 4), (7, 4)], fill=2)
    d.point([(12, 12)], fill=2)


def rain(d):
    for x, y in ((6, 0), (14, 8)):
        d.line([(x, y), (x - 3, y + 6)], fill=3)


def sand(d):
    d.rectangle([0, 0, 15, 15], fill=2)
    d.rectangle([0, 0, 15, 4], fill=3)
    for x, y in ((1, 5), (2, 5), (9, 5), (10, 5), (5, 10), (13, 13)):
        d.point([(x, y)], fill=3)


piece('REEDS', 1, 1, 0, reeds)
piece('HILL', 2, 1, 0, hill)
piece('TEA', 2, 1, 0, tea)
piece('PALM', 2, 2, 3, palm)
piece('PINE', 1, 2, 1, pine)
piece('DEAD', 1, 2, 0, deadtree)
piece('PAGODA', 2, 2, 3, pagoda)
piece('MOON', 1, 1, 1, moon)
piece('SUN', 2, 1, 2, sun)
piece('BOAT', 2, 1, 3, boat)
piece('STAR', 1, 1, 1, star)
piece('RAIN', 1, 1, 1, rain)
piece('SAND', 1, 1, 0, sand, 1)

# theme -> (replace the park clouds/bushes?, ground scenery [(piece, first column, step)], sky scenery [(piece, col, step, row)])
LOOKS = {
    LV.RIVER:  (('BUSH',), [('REEDS', 5, 9)], []),
    LV.TEA:    (('BUSH',), [('HILL', 14, 23), ('TEA', 6, 11)], []),
    LV.SEA:    (('BUSH',), [('PALM', 6, 13)], [('SUN', 11, 200, 1)]),
    LV.SNOW:   (('CLOUD',), [('PINE', 6, 11), ('PINE', 9, 23)], [('STAR', 2, 7, 0), ('STAR', 5, 11, 3), ('MOON', 11, 64, 1)]),
    LV.STORM:  (('BUSH',), [('DEAD', 7, 13)], [('RAIN', 1, 5, 3), ('RAIN', 3, 7, 5), ('RAIN', 6, 9, 7)]),
    LV.TEMPLE: ((), [('PAGODA', 13, 27)], [('STAR', 3, 9, 1), ('STAR', 7, 13, 3), ('MOON', 9, 80, 1)]),
    LV.HARBOR: ((), [('BOAT', 8, 19)], [('SUN', 10, 72, 2)]),
}


def put(m, grid, c, r):
    cells = [(c + i, r + j, n) for j, row in enumerate(grid) for i, n in enumerate(row)]
    if c + len(grid[0]) <= m.w and all(m.g[y][x] == 'SKY' for x, y, n in cells):
        for x, y, n in cells:
            m.g[y][x] = n
        return True
    return False


def ground_props(m):
    """remove bushes, fences and street lanterns left hanging over pits, water or open sky"""
    floor = LV.SOLID | {'SAND00'}
    held = lambda r, c: 0 <= c < m.w and r + 1 < len(m.g) and m.g[r + 1][c] in floor
    for r, row in enumerate(m.g):
        for c, n in enumerate(row):
            if n == 'BUSHL' and not (held(r, c) and held(r, c + 1)):
                row[c] = 'SKY'
                if c + 1 < m.w and row[c + 1] == 'BUSHR':
                    row[c + 1] = 'SKY'
            elif (n == 'FENCE' or n == 'LANTERN' and r == 10) and not held(r, c):
                row[c] = 'SKY'


def dress(maps):
    for m in maps:
        ground_props(m)
        if m.theme not in LOOKS:
            continue
        drop, ground, sky = LOOKS[m.theme]
        for row in m.g:
            for c, n in enumerate(row):
                if n.startswith(drop):
                    row[c] = 'SKY'
                elif n == 'GRASS' and m.theme == LV.SEA:
                    row[c] = 'SAND00'
        for name, c0, step in ground:
            grid = PIECES[name]
            for c in range(c0, m.w - len(grid[0]), step):
                # only on a stretch of real floor, never over pits or water
                if all(m.g[11][x] in ('GRASS', 'DIRT', 'STONE', 'SAND00') for x in range(c, c + len(grid[0]))):
                    put(m, grid, c, 11 - len(grid))
        for name, c0, step, r in sky:
            for c in range(c0, m.w, step):
                put(m, PIECES[name], c, r)
