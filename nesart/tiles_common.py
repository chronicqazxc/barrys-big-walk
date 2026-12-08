# Proposed background tiles shared by every world: items (box, carrot), the doghouse goal, burrow mound, digits,
# arrows, plug and bell.  Palette roles:  BG0 = world terrain A, BG1 = (black, white, world colour) sky + HUD,
# BG2 = item palette, the SAME in every world (07 dark brown, 27 orange, 2A green), BG3 = world terrain B.
from paint import Canvas, g16, rnd

ITEM_PAL = [0x0F, 0x27, 0x29]   # game: black, orange (box blink entry), green = today's carrot colours


def box():
    return g16("""
    .11111111111111.
    1222222222222221
    1232222222222321
    1222222112222221
    1222212112122221
    1222212222122221
    1221222112221221
    1221221111221221
    1222211111122221
    1222211111122221
    1222221111222221
    1222222222222221
    1232222222222321
    1222222222222221
    1111111111111111
    .11111111111111.""")


def used():
    return g16("""
    .22222222222222.
    2111111111111112
    2121111111111212
    2111111111111112
    2111111111111112
    2111111111111112
    2111111111111112
    2111111111111112
    2111111111111112
    2111111111111112
    2111111111111112
    2111111111111112
    2121111111111212
    2111111111111112
    2222222222222222
    .22222222222222.""")


def carrot():
    return g16("""
    .....3..3.......
    ....313.313.....
    .....3131.......
    ......131.......
    .....11111......
    ....1222221.....
    ....1222221.....
    ....1121221.....
    .....12221......
    .....12211......
    .....12221......
    ......1221......
    ......121.......
    .......1........
    ................
    ................""")


def doghouse(pal_wall):
    """4 metatiles: roof L/R (item palette: orange roof), wall L/R (terrain palette 1 dark 2 mid 3 light)"""
    c = Canvas(32, 32)
    # roof: orange with dark shingle lines and a dark eave
    c.poly([(15, 0), (16, 0), (31, 14), (0, 14)], 2)
    for y in range(3, 14, 3):
        for x in range(32):
            if c.get(x, y) == 2 and (x + y) % 2 == 0:
                c.px(x, y, 1)
    c.line([(0, 14), (15, 0)], 1); c.line([(16, 0), (31, 14)], 1)
    c.rect(0, 14, 31, 15, 1)
    roof = c.metas()[0]
    w = Canvas(32, 16)
    w.rect(2, 0, 29, 15, 2)
    for x in range(2, 30, 4):
        w.line([(x, 0), (x, 15)], 1)
    w.rect(2, 0, 29, 0, 3)
    w.ellipse((10, 3, 21, 14), 1)
    w.rect(10, 9, 21, 15, 1)
    w.rect(13, 1, 18, 2, 3)          # name plate
    w.line([(2, 0), (2, 15)], 1); w.line([(29, 0), (29, 15)], 1)
    wall = w.metas()[0]
    return roof[0], roof[1], wall[0], wall[1]


def burrow_mound():
    """soil mound with a dark hole (terrain palette: 1 dark, 2 mid, 3 light)"""
    c = Canvas(16, 16)
    c.ellipse((0, 3, 15, 22), 2)
    c.ellipse((3, 6, 12, 18), 1)
    for x in range(16):
        for y in range(16):
            if c.get(x, y) == 2 and (x < 5 and y < 9 or rnd(x, y, 5) < 0.12):
                c.px(x, y, 3)
    c.rect(0, 15, 15, 15, 1)
    return c.grid()


def arrow(kind):
    c = Canvas(16, 16)
    c.poly([(8, 1), (14, 8), (10, 8), (10, 14), (6, 14), (6, 8), (2, 8)], 2)
    c.line([(8, 1), (2, 8)], 3)
    g = c.grid()
    if kind == 'D':
        g = g[::-1]
    if kind == 'R':
        g = [[g[15 - x][y] for x in range(16)] for y in range(16)]
    return g


def plug():
    return g16("""
    ................
    .....3....3.....
    .....3....3.....
    .....1....1.....
    ...1111111111...
    ..122222222221..
    ..123333332221..
    ..122222222221..
    ..122211112221..
    ...1222222221...
    ....11222211....
    ......1221......
    ......1221......
    .......121......
    ........1211111.
    .........1222222""")


def bell():
    return g16("""
    .......11.......
    ......1221......
    .....122221.....
    ....12322221....
    ....12322221....
    ...1232222221...
    ...1232222221...
    ...1222222221...
    ..122222222221..
    .12222222222221.
    1111111111111111
    .12222222222221.
    ..111111111111..
    ......1221......
    .......11.......
    ................""")
