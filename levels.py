# All maps of "Barry's Big Walk" (see DESIGN.md): 32 stages, the two extra 8-4 sections and 4 bonus rooms.
# Columns run left to right, rows 0 (top, just under the HUD) to 12; the normal floor surface is row 11.
ROWS = 13

# object types (same numbers as game.c)
PIGEON, GULL, HEDGE, ROLY, KOI, JELLY, LEAP, SQUIRREL, MAGPIE, BURR, ROCKET, SHOT, BOSS, PLAT, WHEEL, TUBE = range(1, 17)
# themes (palettes in gen_assets.py)
PARK, RIVER, TEMPLE, TEA, HARBOR, SNOW, SEA, STORM, BURROW, WATER, HOUSE = range(11)
# map flags
F_SWIM, F_SWITCH, F_THUNDER = 1, 2, 4
# burrow types
B_ROOM, B_WARP, B_MAP, B_RETRY, B_EXIT = range(5)
LOW, MID, HIGH = 0, 1, 2
RA, RB, RC, RD = 34, 35, 36, 37       # room map ids (32 = 8-4 B, 33 = 8-4 C)

CH = {'S': 'STONE', '?': 'BOXB', 'T': 'BOXT', 'o': 'BONE', 'L': 'LOG', 'U': 'USED', 'N': 'LANTERN', 'F': 'FENCE',
      'X': 'HIDGOLD', 'x': 'HIDDEN'}


class Map:
    def __init__(s, name, theme, w, time=300, check=None, flags=0):
        s.name, s.theme, s.w, s.time, s.check, s.flags = name, theme, w, time, check, flags
        s.g = [['SKY'] * w for _ in range(ROWS)]
        s.objs, s.burrows, s.gates = [], [], []
        s.goal = 255
        house = theme == HOUSE
        s.floor_tile = 'STONE' if house or theme in (BURROW, WATER) else 'G'
        if theme in (PARK, RIVER, TEA, SEA):
            for c in range(3, w - 2, 13):
                s.cloud(c, 1 + (c * 7) % 3)
            for c in range(7, w - 2, 29):
                s.bush(c)
        if theme in (TEMPLE, HARBOR):
            for c in range(5, w, 11):
                s.set(c, 10, 'LANTERN')
        if theme in (SNOW, STORM):
            for c in range(3, w - 2, 9):
                s.cloud(c, 0 + (c * 5) % 2)

    # ---- terrain
    def set(s, c, r, n):
        if 0 <= c < s.w and 0 <= r < ROWS:
            s.g[r][c] = n

    def ground(s, c0, c1, top=11):
        for c in range(c0, c1):
            for r in range(top, ROWS):
                s.set(c, r, s.floor_tile)

    def floor(s):
        s.ground(0, s.w)

    def pit(s, c, n):
        for x in range(c, c + n):
            for r in (11, 12):
                s.set(x, r, 'SKY')

    def water(s, c, n):
        for x in range(c, c + n):
            s.set(x, 11, 'WATERT')
            s.set(x, 12, 'WATER')

    def ember(s, c, n):
        for x in range(c, c + n):
            s.set(x, 11, 'EMBER')
            s.set(x, 12, 'EMBERD')

    def thorn(s, c, n, r=11):
        for x in range(c, c + n):
            s.set(x, r, 'THORN')

    def blk(s, c, r, txt):
        for i, ch in enumerate(txt):
            if ch != ' ':
                s.set(c + i, r, CH[ch])

    def hang(s, c, n, w=1):
        """coral hanging from the surface (rows 0..n-1): no swimming over the top of the stage"""
        for x in range(c, c + w):
            for r in range(n):
                s.set(x, r, 'STONE')

    def deck(s, c, n, r, mat='STONE'):
        for x in range(c, c + n):
            s.set(x, r, mat)

    def log(s, c, n, r=9):
        s.deck(c, n, r, 'LOG')

    def carrots(s, c, n, r):
        for x in range(c, c + n):
            s.set(x, r, 'BONE')

    def arc(s, c, r=7):
        s.set(c, r, 'BONE')
        s.set(c + 1, r - 1, 'BONE')
        s.set(c + 2, r, 'BONE')

    def cloud(s, c, r):
        s.set(c, r, 'CLOUDL')
        s.set(c + 1, r, 'CLOUDR')

    def bush(s, c, r=10):
        s.set(c, r, 'BUSHL')
        s.set(c + 1, r, 'BUSHR')

    def stump(s, c, h, base=10):
        for i in range(h):
            s.set(c, base - i, 'STUMP')
        s.set(c, base - h + 1, 'STUMPT')

    def pillar(s, c, h, w=1, mat='STONE'):
        for x in range(c, c + w):
            for r in range(11 - h, 11):
                s.set(x, r, mat)

    def roof(s, c, w, r):
        """a building or tree top: solid from row r down"""
        for x in range(c, c + w):
            for y in range(r, ROWS):
                s.set(x, y, 'STONE' if y == r else s.floor_tile if s.floor_tile != 'G' else 'DIRT')

    def trunk(s, c, w, r):
        """athletic ledge: a log top on a thin trunk"""
        s.deck(c, w, r, 'LOG')
        # an 8px trunk in the exact middle: one block for odd widths, two half blocks for even ones
        for x, side in ((c + w // 2, ''),) if w % 2 else ((c + w // 2 - 1, 'L'), (c + w // 2, 'R')):
            s.set(x, r, 'LOGJ' + side)
            for y in range(r + 1, ROWS):
                if s.g[y][x] not in SOLID:
                    s.set(x, y, 'POLE' + side)

    def stairs(s, c, n, up=True, mat='STONE'):
        for i in range(n):
            s.pillar(c + i, i + 1 if up else n - i, mat=mat)

    def wall(s, c):
        for r in range(ROWS):
            s.set(c, r, 'STONE')

    def ceiling(s, c0, c1, r=0):
        for c in range(c0, c1):
            s.set(c, r, 'STONE')

    def arrow(s, c, lane, r=None):
        s.set(c, {HIGH: 2, MID: 6, LOW: 9}[lane] if r is None else r, ('ARRD', 'ARRR', 'ARRU')[lane])

    # ---- objects
    def e(s, c, t, r=10, p=0):
        s.objs.append((c, r, t, p))

    def P(s, *cs, r=10):
        for c in cs:
            s.e(c, PIGEON, r)

    def HP(s, *cs, r=10):
        for c in cs:
            s.e(c, PIGEON, r, 1)

    def G(s, *cs, r=5):
        for c in cs:
            s.e(c, GULL, r)

    def H(s, *cs, r=10):
        for c in cs:
            s.e(c, HEDGE, r)

    def R(s, *cs, r=10):
        for c in cs:
            s.e(c, ROLY, r)

    def F(s, *cs, r=5):
        for c in cs:
            s.e(c, KOI, r)

    def J(s, *cs, r=5):
        for c in cs:
            s.e(c, JELLY, r)

    def LF(s, *cs):
        for c in cs:
            s.e(c, LEAP, 12, 0)

    def EP(s, *cs):
        for c in cs:
            s.e(c, LEAP, 12, 1)

    def SQ(s, *cs, r=10):
        for c in cs:
            s.e(c, SQUIRREL, r)

    def M(s, c):
        s.e(c, MAGPIE, 1)

    def BU(s, *cs, r=10):
        for c in cs:
            s.e(c, BURR, r)

    def tube(s, c, h=2, base=10):
        for i in range(h):
            s.set(c, base - i, 'TUBE')
        s.e(c, TUBE, base - h + 1)

    def PH(s, c, r):
        s.e(c, PLAT, r, 0)

    def PV(s, c, r):
        s.e(c, PLAT, r, 1)

    def wheel(s, c, r=8, long=False, ccw=False, fast=False):
        s.set(c, r, 'USED')
        s.e(c, WHEEL, r, int(long) | int(ccw) << 1 | int(fast) << 2)

    def boss(s, c, tier, plug):
        s.flags |= F_SWITCH
        s.e(c, BOSS, 9, tier)
        s.set(plug, 10, 'PLUG')
        for x in range(plug + 1, s.w):
            for r in range(ROWS):
                if x >= plug + 3 or r > 10:
                    s.set(x, r, 'STONE')

    def burrow(s, c, kind, dest, col=0, r=10):
        s.set(c, r, 'BURROW')
        s.burrows.append((c, kind, dest, col))

    def room(s, c, which, back, r=10):
        s.burrow(c, B_ROOM, which, back, r)

    def warp(s, c, world, r=10):
        s.burrow(c, B_WARP, world, 0, r)
        s.set(c, r - 2, 'D%d' % world)

    def gate(s, c, lane):
        s.gates.append((c, lane))

    def house(s, c):
        s.set(c, 9, 'ROOFL')
        s.set(c + 1, 9, 'ROOFR')
        s.set(c, 10, 'WALLL')
        s.set(c + 1, 10, 'WALLR')
        s.goal = c

    def finish(s):
        g = s.g
        for r in range(ROWS):
            for c in range(s.w):
                if g[r][c] == 'G':
                    g[r][c] = 'GRASS' if (r == 0 or g[r - 1][c] not in ('G', 'GRASS', 'DIRT')) else 'DIRT'
        # loop segments: columns G-9..G+10 are an exact copy of G-41..G-22 so the jump back is invisible
        for gc, _ in sorted(s.gates):
            for k in range(20):
                src, dst = gc - 41 + k, gc - 9 + k
                for r in range(ROWS):
                    g[r][dst] = g[r][src]
            s.objs = [o for o in s.objs if not gc - 9 <= o[0] <= gc + 10] + \
                     [(o[0] + 32, o[1], o[2], o[3]) for o in s.objs if gc - 41 <= o[0] <= gc - 22]
        s.objs.sort()
        s.burrows.sort()
        s.gates.sort()
        return s


def house_stage(name, w, time=300):
    L = Map(name, HOUSE, w, time)
    L.floor()
    L.ceiling(0, w)
    return L


# ================================================================ world 1
def l1_1():
    L = Map('MORNING PARK', PARK, 176, 300, 88)
    L.floor()
    L.blk(3, 10, 'FFFF')
    L.blk(12, 7, '?'); L.P(22)
    L.blk(26, 7, 'S?T?S'); L.P(30, 36)
    L.stump(48, 2); L.stump(54, 3); L.stump(60, 3); L.P(51, 57)
    L.room(60, RA, 84, r=8)
    L.arc(67); L.pit(67, 2); L.arc(74); L.pit(74, 3)
    L.blk(98, 7, 'X')
    L.P(104, 107, 110)
    L.blk(114, 7, '?T?')
    L.blk(120, 7, 'SSSSSS'); L.carrots(120, 6, 6)
    L.stairs(136, 4); L.pit(140, 2); L.stairs(142, 4, up=False); L.carrots(140, 2, 5)
    L.stairs(154, 6)
    L.house(166)
    return L


def l1_2():
    L = Map('ROOT BURROW', BURROW, 176, 300, 82)
    L.floor()
    L.ceiling(0, 132, 3); L.ceiling(135, 165, 3)
    L.blk(9, 7, '?????')
    L.pillar(22, 1); L.R(26); L.P(34, 36); L.pillar(39, 1)
    L.pillar(44, 1); L.pillar(50, 2); L.pillar(56, 3); L.P(47); L.R(53)
    L.pit(63, 2); L.arc(63)
    L.blk(76, 7, 'T')
    L.deck(102, 6, 7); L.R(104, r=6); L.carrots(102, 4, 5)
    L.pit(98, 3); L.pit(110, 3)
    L.room(116, RC, 140)
    # climb to the upper route through the gap in the ceiling
    L.log(124, 2, 9); L.log(128, 2, 7); L.log(131, 2, 5)
    L.R(150); L.P(158)
    L.carrots(136, 10, 2)
    L.warp(152, 2, r=2); L.warp(157, 3, r=2); L.warp(162, 4, r=2)
    L.house(166)
    return L


def l1_3():
    L = Map('TREETOP SWING', PARK, 160, 300, 80)
    L.ground(0, 15)
    L.trunk(17, 4, 10); L.trunk(23, 4, 8); L.trunk(29, 7, 9); L.P(33, r=8); L.trunk(38, 4, 9)
    L.PH(46, 9); L.arc(45)
    L.trunk(52, 6, 9)
    L.trunk(60, 3, 10); L.PV(65, 8); L.trunk(69, 5, 7); L.G(68, r=3); L.trunk(75, 3, 9)
    L.ground(80, 95)
    L.trunk(96, 8, 9); L.HP(100, r=8); L.PH(108, 9); L.carrots(106, 6, 4); L.trunk(114, 6, 9); L.HP(117, r=8)
    L.trunk(121, 3, 9); L.PV(126, 8); L.trunk(129, 3, 8); L.G(131, r=3); L.PH(136, 8); L.trunk(142, 3, 9); L.G(143, r=4)
    L.ground(147, 160)
    L.house(151)
    return L


def l1_4():
    L = house_stage('THE BROOM CLOSET', 128)
    L.blk(10, 7, 'T')
    L.ember(20, 2); L.ember(28, 3); L.arc(28)
    L.wheel(46); L.blk(52, 7, 'x')
    L.ember(60, 18); L.deck(59, 20, 9); L.P(66, 74, r=8); L.R(70, r=8)
    L.deck(58, 1, 10)
    L.wheel(86); L.blk(100, 7, 'T'); L.wheel(106, ccw=True)
    L.boss(116, 0, 123)
    return L


# ================================================================ world 2
def l2_1():
    L = Map('RIVERBANK RUN', RIVER, 184, 300, 92)
    L.floor()
    L.blk(12, 7, '?T?')
    L.blk(24, 7, 'T'); L.H(31)
    L.water(40, 3); L.log(41, 1); L.arc(40); L.P(48); L.G(52)
    L.stump(60, 2); L.stump(66, 3); L.stump(74, 2); L.H(63, 70)
    L.room(66, RB, 90, r=8)
    L.blk(78, 7, 'X')
    L.water(108, 3); L.log(111, 2); L.water(113, 3); L.log(116, 2, 9); L.water(118, 2); L.log(120, 2, 7)
    L.water(122, 3); L.log(125, 2); L.water(127, 3); L.log(130, 3); L.water(133, 3)
    L.arc(112); L.G(118, 128, r=3)
    L.HP(142, 148); L.deck(152, 6, 8); L.H(154, r=7); L.blk(160, 7, 'S?S')
    L.stairs(165, 5)
    L.house(174)
    return L


def l2_2():
    L = Map('KOI POND DIVE', WATER, 160, 400, 80, F_SWIM)
    L.floor()
    L.arc(12, 9); L.arc(16, 6)
    L.F(26, r=3); L.F(34, r=6); L.F(42, r=8)
    L.pillar(48, 4, 2); L.pillar(58, 6, 2); L.pillar(66, 4, 2); L.F(52, r=4); L.F(62, r=2); L.J(54, r=6)
    L.blk(76, 7, 'T')
    L.pit(98, 3); L.J(99, r=6); L.pit(110, 3); L.carrots(98, 3, 7); L.F(106, r=4); L.F(116, r=7)
    L.hang(36, 3, 2); L.hang(70, 3, 2); L.hang(122, 4, 20); L.deck(122, 8, 9); L.deck(137, 5, 9); L.carrots(130, 7, 10)
    L.F(125, r=4); L.F(133, r=6); L.F(141, r=5)
    L.pillar(145, 1, 3); L.pillar(148, 2, 12)
    L.set(152, 7, 'ROOFL'); L.set(153, 7, 'ROOFR'); L.set(152, 8, 'WALLL'); L.set(153, 8, 'WALLR'); L.goal = 152
    return L


def l2_3():
    L = Map('SPLASHY BRIDGE', RIVER, 168, 300, 84)
    L.ground(0, 15)
    L.water(15, 61); L.water(93, 63)
    L.log(15, 31); L.LF(28, 38)
    L.log(46, 8); L.log(56, 7); L.log(65, 11); L.LF(52, 64)
    L.ground(76, 93); L.blk(88, 7, 'T')
    L.log(93, 3); L.log(98, 3); L.log(104, 3); L.log(109, 3); L.log(115, 3); L.log(120, 5)
    L.G(104, 114, r=4); L.P(122, r=8)
    L.log(127, 10, 10); L.carrots(128, 8, 9); L.log(139, 9)
    L.LF(142, 146); L.G(144, r=4); L.log(150, 6)
    L.ground(156, 168)
    L.house(159)
    return L


def l2_4():
    L = house_stage('THE PUMP HOUSE', 140)
    L.ember(18, 3); L.EP(19); L.ember(25, 2); L.ember(30, 2)
    L.blk(36, 7, 'T'); L.H(44); L.wheel(52)
    L.ember(60, 3); L.EP(61); L.ember(66, 3); L.ember(72, 3); L.EP(73); L.R(79)
    L.wheel(86); L.wheel(104, long=True); L.blk(96, 7, 'X')
    L.H(114)
    L.boss(128, 1, 135)
    return L


# ================================================================ world 3
def l3_1():
    L = Map('LANTERN STREET', TEMPLE, 192, 400, 96)
    L.floor()
    L.pillar(23, 1); L.SQ(31); L.blk(36, 7, '?T?')
    L.pit(54, 4); L.arc(54)
    L.R(66); L.P(72, 74); L.P(77); L.P(84)
    L.room(88, RC, 136)
    L.H(114); L.deck(118, 5, 8); L.SQ(120, r=7); L.pit(130, 3)
    L.pit(152, 5); L.arc(153, 6); L.blk(162, 7, 'T'); L.SQ(166); L.P(172)
    L.stairs(176, 4)
    L.house(184)
    return L


def l3_2():
    L = Map('MARKET AWNINGS', TEMPLE, 184, 300, 92)
    L.floor()
    L.log(18, 3, 8); L.log(23, 3, 7); L.log(30, 4, 8); L.R(26, 36)
    L.HP(46, 52, 58, 64)
    L.log(44, 3, 8); L.log(49, 22, 6); L.carrots(52, 16, 5)
    L.R(76)
    L.pit(106, 4); L.log(106, 4, 8); L.log(112, 6, 7); L.SQ(115, r=6); L.pit(122, 4); L.HP(128)
    L.pillar(135, 2); L.R(140, 148); L.pillar(154, 2); L.blk(143, 7, '?T?')
    L.pit(160, 3)
    L.stairs(165, 4)
    L.house(174)
    return L


def l3_3():
    L = Map('ROOFTOP ROMP', TEMPLE, 160, 300, 82)
    L.ground(0, 15)
    L.roof(17, 5, 10); L.roof(25, 5, 8); L.roof(33, 4, 7); L.roof(39, 5, 8)
    L.PH(49, 8); L.G(52, r=3)
    L.roof(55, 6, 9); L.roof(64, 13, 9); L.SQ(71, r=8)
    L.ground(79, 97); L.blk(94, 7, 'T')
    L.PV(99, 8); L.roof(103, 7, 7); L.SQ(107, r=6); L.roof(112, 6, 9); L.HP(115, r=8); L.deck(118, 4, 7); L.blk(122, 7, 'X')
    L.ground(119, 123)
    L.PH(129, 8); L.roof(134, 3, 9); L.PH(142, 8); L.G(132, 144, r=3)
    L.ground(148, 160)
    L.house(151)
    return L


def l3_4():
    L = house_stage('OLD BELL HOUSE', 144)
    L.wheel(24, long=True); L.ember(34, 3); L.wheel(35, 6)
    L.H(46); L.ember(52, 5); L.deck(52, 5, 8); L.SQ(54, r=7); L.deck(50, 1, 10)
    L.pillar(68, 1); L.ember(70, 3); L.EP(71); L.pillar(73, 2); L.ember(76, 3); L.EP(77); L.pillar(79, 2)
    L.pillar(82, 1); L.blk(90, 7, 'T')
    L.wheel(100); L.wheel(109, ccw=True); L.wheel(118); L.blk(104, 7, 'xxx')
    L.boss(132, 1, 139)
    return L


# ================================================================ world 4
def l4_1():
    L = Map('TEA TERRACES', TEA, 192, 400, 96)
    L.floor()
    L.blk(22, 7, 'T'); L.M(32)
    L.pillar(52, 1, 4, 'DIRT'); L.pillar(56, 2, 4, 'DIRT'); L.pillar(60, 3, 5, 'DIRT'); L.pillar(65, 2, 4, 'DIRT')
    L.pillar(69, 1, 4, 'DIRT'); L.R(62, r=7)
    L.room(80, RD, 112)
    L.pit(120, 4); L.arc(121); L.M(128); L.P(134, 142)
    L.log(154, 2, 9); L.deck(158, 18, 7); L.R(162, 170); L.carrots(160, 12, 4)
    L.house(184)
    return L


def l4_2():
    L = Map('TEA CELLAR', BURROW, 192, 400, 96)
    L.floor()
    L.ceiling(0, 80, 3); L.ceiling(83, 144, 3); L.ceiling(172, 192, 3)
    L.thorn(24, 2); L.R(31); L.thorn(36, 2); L.H(42)
    L.pit(50, 5); L.PV(52, 8); L.pit(62, 5); L.PV(64, 8)
    L.PV(81, 5); L.deck(81, 2, 11)
    L.HP(86)
    L.blk(104, 7, 'T')
    L.carrots(90, 40, 2); L.warp(140, 5, r=2)
    # the harder secret: a hidden block is the only step up to the warp deck
    L.blk(150, 8, 'x'); L.deck(154, 14, 6)
    L.warp(156, 6, r=5); L.warp(161, 7, r=5); L.warp(166, 8, r=5)
    L.H(116); L.R(158); L.pit(170, 4); L.thorn(163, 2)
    L.HP(134)
    L.house(182)
    return L


def l4_3():
    L = Map('MISTY CANOPY', TEA, 168, 300, 86)
    L.ground(0, 15)
    L.PV(18, 8); L.trunk(22, 5, 7); L.PV(31, 8); L.trunk(35, 6, 9)
    L.trunk(43, 6, 8); L.SQ(46, r=7); L.G(50, r=3); L.PH(54, 8); L.trunk(60, 6, 8)
    L.trunk(69, 2, 9); L.trunk(74, 2, 8); L.trunk(79, 2, 9); L.trunk(83, 2, 9)
    L.ground(86, 101); L.blk(92, 7, 'T')
    L.PV(103, 8); L.trunk(107, 4, 7); L.PV(114, 6); L.trunk(118, 8, 5); L.carrots(119, 6, 2); L.blk(126, 2, 'X')
    L.trunk(128, 4, 9)
    L.PH(137, 8); L.HP(145, r=7); L.trunk(143, 5, 8); L.PH(153, 8); L.G(150, r=3)
    L.ground(158, 168)
    L.house(160)
    return L


def lanes(L, c0, c1, gc):
    """Three-lane loop section, repeating every 32 columns around gate column gc, so every loop offers the same
    ways up and down: floor, a deck on row 8 (hole at offsets 20..23) and a deck on row 4 (hole at 12..15) with a
    step on row 6 under it."""
    for c in range(c0, c1):
        k = (c - gc) % 32
        if not 20 <= k < 24:
            L.set(c, 8, 'LOG')
        if not 12 <= k < 16:
            L.set(c, 4, 'LOG')
        if 13 <= k < 15:
            L.set(c, 6, 'LOG')


def l4_4():
    L = house_stage('THE ECHO HOUSE', 160, 400)
    L.arrow(10, HIGH, 2)
    # segment 1 (gate at column 56: take the HIGH road)
    lanes(L, 14, 67, 56); L.arrow(38, HIGH, 2); L.arrow(44, HIGH, 2); L.EP(40)
    L.gate(56, HIGH)
    L.blk(72, 7, 'T'); L.H(76); L.wheel(83, 8)
    # segment 2 (gate at column 128: take the LOW road)
    lanes(L, 86, 139, 128); L.arrow(109, LOW, 2); L.arrow(115, LOW, 2); L.H(104)
    L.gate(128, LOW)
    L.ember(140, 2)
    L.boss(148, 2, 155)
    return L


# ================================================================ world 5
def l5_1():
    L = Map('FIREWORK PIER', HARBOR, 192, 300, 96)
    L.floor()
    L.blk(18, 7, 'T'); L.tube(32, 1)
    L.tube(42, 2); L.water(50, 3); L.arc(50); L.P(58)
    L.R(66); L.tube(76, 2)
    L.room(86, RA, 112)
    L.water(118, 4); L.HP(126); L.water(132, 4); L.arc(133)
    L.tube(150, 1); L.tube(166, 2); L.blk(156, 7, 'X')
    L.stairs(174, 4)
    L.house(184)
    return L


def l5_2():
    L = Map('CRATE ALLEY', HARBOR, 184, 400, 92)
    L.floor()
    L.pillar(20, 1, 2); L.pillar(26, 2, 2); L.pillar(32, 3, 3); L.SQ(33, r=7); L.pillar(40, 1, 3)
    L.water(52, 11); L.tube(55, 1); L.tube(59, 1); L.set(55, 11, 'TUBE'); L.set(55, 12, 'TUBE'); L.set(59, 11, 'TUBE'); L.set(59, 12, 'TUBE')
    L.objs = [o for o in L.objs if not (o[2] == TUBE and o[0] in (55, 59))]
    L.room(80, RB, 112)
    L.pillar(102, 1, 2); L.deck(106, 10, 7); L.H(110); L.carrots(107, 8, 6); L.pillar(120, 2, 2); L.deck(124, 6, 7); L.R(126, r=6)
    L.blk(138, 7, '?T?'); L.tube(152, 2); L.SQ(158)
    L.water(163, 4); L.arc(164)
    L.house(174)
    return L


def l5_3():
    L = Map('CRANE HOP', HARBOR, 168, 300, 86)
    L.ground(0, 15)
    L.water(15, 71); L.water(101, 57)
    L.PH(20, 9); L.trunk(26, 3, 9); L.PH(34, 9); L.trunk(40, 5, 9)
    L.PH(50, 9); L.tube(58, 2, base=8); L.set(58, 9, 'TUBE'); L.set(58, 10, 'TUBE'); L.trunk(57, 4, 9)
    L.PV(65, 8); L.PV(71, 8); L.PV(77, 8); L.trunk(82, 4, 9)
    L.ground(86, 101); L.blk(94, 7, 'T')
    L.trunk(104, 3, 9); L.LF(109); L.trunk(112, 3, 8); L.G(114, r=3); L.LF(117); L.trunk(120, 3, 9); L.trunk(126, 6, 9)
    L.PV(136, 7); L.trunk(140, 5, 5); L.blk(142, 2, 'X'); L.trunk(149, 4, 9); L.PH(155, 9)
    L.ground(158, 168)
    L.house(160)
    return L


def l5_4():
    L = house_stage('THE BOILER HOUSE', 152)
    L.blk(11, 7, 'T')
    L.wheel(24); L.wheel(30, ccw=True); L.wheel(40, fast=True)
    L.ember(52, 8); L.PH(56, 10); L.EP(53, 59)
    L.deck(74, 20, 7); L.H(80); L.R(90)
    L.wheel(104, long=True); L.wheel(120, long=True, ccw=True); L.blk(111, 7, 'xx')
    L.boss(140, 2, 147)
    return L


# ================================================================ world 6
def l6_1():
    L = Map('SNOWY NIGHT', SNOW, 192, 400, 96)
    L.floor()
    L.M(28); L.tube(44, 1)
    L.pit(54, 3); L.arc(54); L.pit(66, 4); L.arc(67); L.P(62, 74)
    L.room(82, RC, 104)
    L.stairs(118, 3); L.tube(126, 2); L.M(132); L.blk(138, 7, '?T?')
    L.pit(154, 5); L.arc(155, 6); L.blk(170, 7, 'X')
    L.house(184)
    return L


def l6_2():
    L = Map('PINE FOREST', SNOW, 184, 400, 92)
    L.floor()
    L.thorn(22, 2); L.stump(28, 2); L.thorn(33, 2); L.stump(40, 3)
    L.stump(48, 2); L.H(53); L.stump(58, 3); L.SQ(66)
    L.blk(80, 7, 'T')
    L.thorn(104, 24)
    for c in (107, 111, 115, 119, 123):
        L.log(c, 2, 9)
    L.carrots(106, 18, 6)
    L.R(140); L.HP(150); L.blk(145, 8, 'x'); L.log(148, 6, 5); L.carrots(148, 6, 4)
    L.H(160)
    L.house(174)
    return L


def l6_3():
    L = Map('ICICLE LEDGES', SNOW, 168, 300, 86)
    L.ground(0, 15)
    for c, r in ((18, 10), (23, 9), (28, 8), (33, 9), (38, 8), (43, 9)):
        L.trunk(c, 2, r)
    L.trunk(47, 6, 9); L.trunk(57, 3, 9); L.trunk(64, 6, 9); L.G(52, 62, r=4)
    L.PH(77, 9); L.trunk(83, 3, 9)
    L.ground(86, 101); L.blk(94, 7, 'T')
    L.trunk(103, 4, 9); L.tube(111, 1, base=8); L.trunk(110, 3, 9); L.trunk(115, 5, 7); L.HP(117, r=6); L.trunk(123, 4, 8)
    L.trunk(130, 3, 9)
    L.PV(137, 7); L.trunk(141, 4, 5); L.blk(143, 2, 'X'); L.trunk(147, 3, 9); L.PH(154, 9)
    L.ground(158, 168)
    L.house(160)
    return L


def l6_4():
    L = house_stage('THE COLD ATTIC', 160)
    L.thorn(20, 2); L.wheel(28); L.thorn(35, 2)
    L.deck(44, 20, 7); L.BU(50); L.H(58); L.blk(66, 8, 'T')
    L.thorn(72, 22)
    for c in (74, 79, 84, 89):
        L.pillar(c, 1, 3)
        L.set(c, 11, 'STONE'); L.set(c + 1, 11, 'STONE'); L.set(c + 2, 11, 'STONE')
    L.wheel(75, 7, long=True)
    L.ember(100, 3); L.EP(101); L.wheel(110); L.ember(118, 3); L.EP(119); L.wheel(128, ccw=True); L.blk(114, 7, 'xx')
    L.boss(148, 3, 155)
    return L


# ================================================================ world 7
def l7_1():
    L = Map('SANDY SHORE', SEA, 200, 400, 100)
    L.floor()
    L.R(26, 38); L.HP(32, 42)
    L.tube(52, 1); L.pillar(58, 1, 3); L.pillar(61, 2, 3); L.SQ(65, r=7); L.pillar(64, 3, 3)
    L.room(72, RD, 98)
    L.water(80, 4); L.water(90, 5); L.arc(91, 6)
    L.blk(106, 7, 'T')
    L.deck(120, 8, 7); L.H(122, r=6); L.H(130); L.tube(140, 2); L.blk(146, 7, 'X')
    L.HP(160); L.SQ(168); L.water(176, 4); L.arc(177)
    L.house(190)
    return L


def l7_2():
    L = Map('CORAL DEEP', WATER, 176, 400, 88, F_SWIM)
    L.floor()
    L.F(24, r=3); L.F(32, r=6); L.F(40, r=4); L.thorn(28, 4, 10); L.thorn(38, 3, 10)
    L.pillar(48, 5, 2); L.J(54, r=4); L.J(58, r=6); L.pillar(62, 7, 2); L.J(68, r=5); L.pillar(72, 5, 2)
    L.blk(66, 7, 'T')
    L.hang(36, 3, 2); L.hang(80, 4, 2); L.hang(96, 3, 20); L.hang(116, 2, 12); L.deck(96, 16, 8); L.thorn(100, 4, 7); L.thorn(116, 4, 2)
    L.deck(116, 12, 5); L.F(104, r=5); L.F(120, r=3); L.F(126, r=8)
    L.pit(134, 4); L.J(136, r=6); L.pit(146, 5); L.J(148, r=5); L.carrots(140, 4, 9)
    L.pillar(160, 1, 3); L.pillar(163, 2, 13)
    L.set(166, 7, 'ROOFL'); L.set(167, 7, 'ROOFR'); L.set(166, 8, 'WALLL'); L.set(167, 8, 'WALLR'); L.goal = 166
    return L


def l7_3():
    L = Map('LONG PIER', SEA, 184, 300, 92)
    L.ground(0, 15)
    L.water(15, 69); L.water(101, 71)
    L.log(15, 11); L.log(29, 12); L.log(44, 8); L.LF(24, 40)
    L.log(52, 14); L.R(60, r=8); L.LF(56); L.log(68, 8, 10); L.blk(72, 6, 'X'); L.log(78, 6)
    L.ground(84, 101); L.blk(96, 7, 'T')
    L.log(101, 3); L.log(107, 3); L.log(113, 2); L.log(119, 3); L.log(125, 2); L.log(130, 8)
    L.G(110, 122, r=4)
    L.LF(142, 146, 150); L.log(138, 18); L.log(161, 8); L.arc(158, 6); L.log(169, 3)
    L.ground(172, 184)
    L.house(175)
    return L


def l7_4():
    L = house_stage('THE MIRROR HOUSE', 192, 400)
    L.blk(11, 7, 'T')
    lanes(L, 14, 67, 56); L.arrow(38, LOW, 2); L.arrow(44, LOW, 2); L.H(40)
    L.gate(56, LOW)
    L.wheel(70); L.SQ(76)
    lanes(L, 79, 163, 120); L.arrow(101, MID, 2); L.arrow(108, MID, 2); L.EP(100); L.H(106)
    L.gate(120, MID)
    L.arrow(133, HIGH, 2); L.arrow(140, HIGH, 2)
    L.gate(152, HIGH)
    L.ember(165, 3); L.wheel(171, long=True); L.EP(166)
    L.boss(180, 3, 187)
    return L


# ================================================================ world 8
def l8_1():
    L = Map('FIRST RAINDROPS', STORM, 240, 300, 120)
    L.floor()
    L.P(22); L.R(28); L.H(38); L.pit(44, 3); L.arc(44)
    L.SQ(58); L.tube(68, 1); L.pit(76, 4); L.arc(77)
    L.stairs(90, 4); L.pit(94, 5); L.stairs(99, 4, up=False); L.arc(95, 5)
    L.blk(126, 7, 'T')
    L.HP(140, 148); L.blk(154, 7, 'X'); L.tube(164, 1); L.tube(176, 2)
    L.R(186); L.pit(194, 4); L.H(204); L.pit(210, 3); L.pit(218, 4)
    L.stairs(223, 8)
    L.house(232)
    return L


def l8_2():
    L = Map('HOWLING HILL', STORM, 216, 400, 108)
    L.floor()
    L.M(26); L.R(36, 48)
    L.stairs(58, 3); L.tube(66, 2); L.pillar(70, 2, 3); L.tube(80, 2)
    L.room(88, RC, 124)
    L.pillar(94, 1, 3); L.pillar(97, 2, 3); L.R(101)
    L.blk(112, 7, 'T')
    L.pit(132, 5); L.BU(142); L.pit(150, 5); L.BU(160)
    L.M(172); L.tube(186, 2); L.blk(194, 7, 'X')
    L.house(206)
    return L


def l8_3():
    L = Map('AFTER THE FLOOD', PARK, 200, 400, 100)
    L.theme = STORM
    L.floor()
    L.water(18, 4); L.pillar(26, 2); L.SQ(26, r=8); L.water(30, 4); L.pillar(38, 2); L.SQ(38, r=8); L.water(42, 5)
    L.water(52, 28); L.PH(56, 9); L.trunk(62, 3, 9); L.PV(68, 8); L.trunk(72, 3, 9); L.LF(66, 78); L.PH(78, 9)
    L.ground(80, 200)
    L.H(90)
    L.blk(106, 7, 'T')
    L.water(118, 26); L.PH(122, 9); L.trunk(128, 4, 9); L.tube(130, 1, base=8); L.PV(136, 6); L.trunk(139, 5, 5)
    L.blk(141, 2, 'X')
    L.SQ(158); L.H(168); L.water(174, 5); L.arc(175, 6)
    L.cloud(186, 1); L.cloud(190, 3); L.cloud(194, 2)
    L.house(192)
    return L


def l8_4a():
    L = house_stage('THE WAY HOME', 192, 400)
    L.blk(7, 7, 'T')
    L.wheel(20); L.ember(28, 3); L.wheel(36, ccw=True)
    L.wall(47)
    L.burrow(42, B_RETRY, 0, 0); L.burrow(45, B_MAP, 0, 48); L.carrots(45, 1, 8)
    L.H(60); L.SQ(70); L.ember(76, 3); L.EP(77)
    L.wall(95)
    L.burrow(89, B_MAP, 0, 96); L.burrow(91, B_RETRY, 0, 48); L.burrow(93, B_RETRY, 0, 48); L.carrots(89, 1, 8)
    L.wheel(106, long=True); L.thorn(114, 2); L.wheel(122, fast=True); L.thorn(130, 2)
    L.wall(143)
    L.burrow(138, B_MAP, 0, 144); L.burrow(141, B_RETRY, 0, 96); L.carrots(138, 1, 8)
    L.ember(156, 8); L.PH(160, 10); L.blk(170, 7, 'X')
    L.wall(186)
    L.burrow(184, B_MAP, 32, 0)
    return L


def l8_4b():
    L = Map('THE WAY HOME', WATER, 80, 400, None, F_SWIM)
    L.floor()
    L.hang(22, 3, 2); L.hang(56, 3, 2); L.F(18, r=3); L.J(26, r=6); L.pillar(30, 5, 2); L.thorn(34, 4, 10); L.F(38, r=5); L.pillar(44, 6, 2)
    L.J(50, r=4); L.thorn(52, 3, 10); L.F(58, r=7)
    L.burrow(72, B_MAP, 33, 0)
    L.wall(76); L.wall(77); L.wall(78); L.wall(79)
    return L


def l8_4c():
    L = Map('THE WAY HOME', STORM, 64, 400, None, F_THUNDER)
    L.floor()
    L.blk(7, 7, 'T'); L.blk(14, 7, 'T')
    L.ember(19, 3); L.EP(20); L.ember(27, 3); L.EP(28)
    L.e(50, BOSS, 4, 4)
    L.set(51, 10, 'BELL')
    L.house(58)
    return L


def rooms():
    out = []
    for k in range(4):
        L = Map('BONUS', BURROW, 16, 300)
        L.floor()
        L.ceiling(0, 16, 0)
        L.wall(0)
        if k == 0:
            for r in (6, 8, 10):
                L.carrots(4, 8, r)
        elif k == 1:
            for i in range(5):
                L.pillar(4 + i * 2, i, 1) if i else None
                L.carrots(4 + i * 2, 2, 9 - i)
        elif k == 2:
            L.blk(5, 7, 'T'); L.carrots(7, 6, 9); L.carrots(7, 6, 6)
        else:
            L.blk(6, 7, 'X'); L.carrots(4, 8, 9); L.carrots(4, 8, 5)
        L.burrow(13, B_EXIT, 0, 0)
        L.wall(15)
        out.append(L)
    return out


def build():
    stages = [l1_1, l1_2, l1_3, l1_4, l2_1, l2_2, l2_3, l2_4, l3_1, l3_2, l3_3, l3_4, l4_1, l4_2, l4_3, l4_4,
              l5_1, l5_2, l5_3, l5_4, l6_1, l6_2, l6_3, l6_4, l7_1, l7_2, l7_3, l7_4, l8_1, l8_2, l8_3, l8_4a]
    maps = [f() for f in stages] + [l8_4b(), l8_4c()] + rooms()
    return [m.finish() for m in maps]


# ================================================================ validator
SOLID = {'GRASS', 'DIRT', 'STONE', 'BOXB', 'BOXT', 'USED', 'LOG', 'STUMPT', 'STUMP', 'THORN', 'BURROW', 'TUBE',
         'LOGJ', 'LOGJL', 'LOGJR'}
DEADLY = {'EMBER', 'EMBERD', 'THORN'}


def reachable(m, start_col, run, targets):
    """Port of game.c player_update (terrain only) searched breadth first.  Lifts count as one-way ledges over
    their whole travel, enemies and wheels are ignored.  Returns the targets that can NOT be reached."""
    swim = m.flags & F_SWIM
    oneway = set()
    for c, r, t, p in m.objs:
        if t == PLAT:
            if p == 0:
                oneway.update((x, r) for x in range(c - 3, c + 5))
            else:
                oneway.update((x, y) for x in (c, c + 1) for y in range(r - 3, r + 4))
    hidden = {(c, r) for r in range(ROWS) for c in range(m.w) if m.g[r][c] in ('HIDDEN', 'HIDGOLD')}

    def tile(x, y):
        if y < 32 or y >= 240:
            return 'SKY'
        c = x >> 4
        if c >= m.w:
            return 'STONE'
        return m.g[(y >> 4) - 2][c]

    def solid(x, y):
        return tile(x, y) in SOLID

    def step(st, d, b, a, anew, tick):
        px, py, vx, vy, og, used = st
        maxv = 14 if swim else 40 if b else 25
        if d < 0:
            if vx > -maxv:
                vx -= 4 if vx > 0 else 1 if vx > -25 else tick
        elif d > 0:
            if vx < maxv:
                vx += 4 if vx < 0 else 1 if vx < 25 else tick
        elif og:
            vx = max(0, vx - 2) if vx > 0 else min(0, vx + 2)
        if vx > maxv:
            vx -= 1
        if vx < -maxv:
            vx += 1
        if swim:
            if anew:
                vy = -28
                og = 0
            vy = min(16, vy + 1)
        else:
            if anew and og:
                vy = -84 if abs(vx) > 32 else -76
                og = 0
            vy += 3 if vy < 0 and a else 6
            vy = min(64, vy)
        px = max(0, px + vx)
        ux, y = px >> 4, py >> 4
        if ux > m.w * 16 - 24:
            ux = m.w * 16 - 24
            px = ux << 4
            vx = 0
        if vx > 0:
            if solid(ux + 19, y + 3) or solid(ux + 19, y + 15):
                ux = ((ux + 19) & ~15) - 20
                px = ux << 4
                vx = 0
        elif vx < 0:
            if solid(ux + 4, y + 3) or solid(ux + 4, y + 15):
                ux = ((ux + 4) | 15) + 1 - 4
                px = ux << 4
                vx = 0
        py += vy
        floor_y = 32 << 4 if swim else 0
        if py < floor_y:
            py = floor_y
            vy = 0
        y = py >> 4
        if vy >= 0:
            if solid(ux + 6, y + 16) or solid(ux + 17, y + 16):
                y = ((y + 16) & ~15) - 16
                py = y << 4
                vy = 0
                og = 1
            else:
                og = 0
                feet = y + 16
                for x in (ux + 6, ux + 17):
                    if 32 <= feet < 240 and (feet & 15) <= 5 and (x >> 4, (feet >> 4) - 2) in oneway:
                        y = (feet & ~15) - 16
                        py = y << 4
                        vy = 0
                        og = 1
                        break
        else:
            hit = solid(ux + 7, y + 2) or solid(ux + 16, y + 2)
            for x in (ux + 7, ux + 16):
                cell = (x >> 4, ((y + 2) >> 4) - 2)
                if y + 2 >= 32 and cell in hidden and cell not in used:
                    hit = True
                    used = used | {cell}
                    m.g[cell[1]][cell[0]]  # (stays hidden in the map; the search remembers it per state)
            if hit:
                y = (((y + 2) | 15) + 1) - 2
                py = y << 4
                vy = 0
        # a bumped hidden block is solid for the rest of this search path
        if used and vy >= 0:
            for c, r in used:
                top = (r + 2) * 16
                if top <= (py >> 4) + 16 <= top + 5 and ((ux + 6) >> 4 == c or (ux + 17) >> 4 == c):
                    py = (top - 16) << 4
                    vy = 0
                    og = 1
        return (px, py, vx, vy, og, used)

    left = set(targets)

    def look(st, prev_ux):
        px, py = st[0], st[1]
        ux, y = px >> 4, py >> 4
        if y >= 236:
            return False
        for xx, yy in ((ux + 8, y + 12), (ux + 15, y + 12)):
            if tile(xx, yy) in ('EMBER', 'EMBERD'):
                return False
        if st[4] and (tile(ux + 6, y + 16) == 'THORN' or tile(ux + 17, y + 16) == 'THORN'):
            return False
        for gc, lane in m.gates:
            if prev_ux + 12 < gc * 16 <= ux + 12:
                row = ((y + 8) >> 4) - 2
                have = HIGH if row <= 4 else MID if row <= 8 else LOW
                if have != lane:
                    return False
        for t in list(left):
            kind, col = t[0], t[1]
            if kind == 'goal' and st[4] and ux + 12 >= col * 16 + 12:
                left.discard(t)
            elif kind == 'hidden' and (col, t[2]) in st[5]:
                left.discard(t)
            elif kind == 'stand' and st[4] and (ux + 12) >> 4 == col and ((y + 16) >> 4) - 2 == t[2]:
                left.discard(t)
            elif kind == 'touch' and (ux + 4) <= col * 16 + 15 and ux + 19 >= col * 16 and \
                    y <= (t[2] + 2) * 16 + 15 and y + 15 >= (t[2] + 2) * 16:
                left.discard(t)
        return True

    start = ((start_col * 16 + 40) << 4, 192 << 4, 0, 0, 1, frozenset())
    seen = set()
    queue = [start]

    def key(st):
        px, py, vx, vy, og, used = st
        return (px >> 7, py >> 7, (vx + 6) // 12, og, 0 if og else (vy + 8) // 16, used)

    seen.add(key(start))
    qi = 0
    holds = (0, 4, 12, 40)
    while qi < len(queue) and left:
        base = queue[qi]
        qi += 1
        for d in (1, -1, 0):
            for b in ((0, 1) if run else (0,)):
                for hold in holds:
                    st = base
                    left_ground = False
                    for f in range(200):
                        prev = st[0] >> 4
                        st = step(st, d, b, f < hold, f == 0 and hold > 0, f & 1)
                        if not look(st, prev):
                            break
                        if not st[4]:
                            left_ground = True
                        done = (hold == 0 and f >= 7 and st[4]) or (hold and f >= 2 and st[4]) or (left_ground and st[4])
                        if swim and f >= 10:
                            done = True
                        if done:
                            k = key(st)
                            if k not in seen:
                                seen.add(k)
                                queue.append(st)
                            break
                    if not left:
                        return left
    return left


def validate(maps, deep=True, only=None):
    errs = []
    for i, m in enumerate(maps):
        tag = '%d-%d %s' % (i // 4 + 1, i % 4 + 1, m.name) if i < 32 else 'map %d %s' % (i, m.name)
        if m.w > 255 or len(m.name) > 20 or not all(ch.isalnum() or ch == ' ' for ch in m.name):
            errs.append(tag + ': bad width or name')
        starts = [0] + ([m.check] if m.check is not None else [])
        for s in starts:
            if i < 34:
                for c in range(s, s + 6):
                    if m.g[11][c] not in SOLID or m.g[11][c] == 'THORN':
                        errs.append('%s: no floor at start/checkpoint column %d' % (tag, c))
                bad = [o for o in m.objs if s <= o[0] <= s + 11 and o[2] not in (PLAT, TUBE)]
                if bad:
                    errs.append('%s: object near start/checkpoint %d: %s' % (tag, s, bad))
        for c, kind, dest, back in m.burrows:              # a safe place to pop out of a bonus room
            if kind != B_ROOM:
                continue
            if any(m.g[11][x] not in SOLID or m.g[11][x] == 'THORN' for x in range(back, back + 6)) or                any(m.g[r][x] in SOLID for x in range(back + 1, back + 5) for r in (9, 10)):
                errs.append('%s: room return %d is not clear floor' % (tag, back))
            if any(back <= o[0] <= back + 7 and o[2] not in (PLAT, TUBE) for o in m.objs):
                errs.append('%s: enemy next to room return %d' % (tag, back))
        for r in range(ROWS):                               # loop clues must point at the next gate's lane
            for c in range(m.w):
                if m.gates and m.g[r][c] in ('ARRD', 'ARRR', 'ARRU'):
                    nxt = [lane for gc, lane in m.gates if gc > c]
                    if not nxt or ('ARRD', 'ARRR', 'ARRU')[nxt[0]] != m.g[r][c]:
                        errs.append('%s: misleading arrow at column %d' % (tag, c))
        for c in range(0, m.w):
            n = [o for o in m.objs if c <= o[0] < c + 16]
            if len(n) > 4 and not m.gates:
                errs.append('%s: %d objects in window at %d' % (tag, len(n), c))
                break
        if not deep or (only and i not in only):
            continue
        targets = []
        if m.goal != 255:
            targets.append(('goal', m.goal))
        for r in range(ROWS):
            for c in range(m.w):
                if m.g[r][c] in ('PLUG', 'BELL'):
                    targets.append(('touch', c, r))
                if m.g[r][c] == 'BURROW':
                    targets.append(('stand', c, r))
                if m.g[r][c] == 'HIDGOLD' and i < 34:
                    targets.append(('hidden', c, r))
        run = i >= 8 and i < 34
        # 8-4 A: each chamber is searched from its own start
        if i == 31:
            groups = [(0, [t for t in targets if t[1] < 47]), (48, [t for t in targets if 48 <= t[1] < 95]),
                      (96, [t for t in targets if 96 <= t[1] < 143]), (144, [t for t in targets if t[1] >= 144])]
        else:
            groups = [(s, targets if s == 0 else [t for t in targets if t[1] > s + 4 and t[0] != 'stand'])
                      for s in starts]
        for s, tg in groups:
            miss = reachable(m, s, run, tg)
            if miss:
                errs.append('%s: from column %d (%s) cannot reach %s' % (tag, s, 'run' if run else 'walk', sorted(miss)))
        for c, kind, dest, back in m.burrows:
            if kind == B_ROOM:
                miss = reachable(m, back, run, [('goal', m.goal)])
                if miss:
                    errs.append('%s: room return %d cannot finish' % (tag, back))
    return errs


if __name__ == '__main__':
    import sys
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    errs = validate(build(), deep='fast' not in sys.argv, only=only)
    print('\n'.join(errs) or 'all maps OK')
