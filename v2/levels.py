# Maps of the new game: stage 1-1 "Morning Park" (Figma layout v3) and its secret room.
# Columns run left to right, rows 0 (top, just under the HUD) to 12; the floor surface is row 11.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import manifest
ROWS = 13

# object types (same numbers as src/enemy_state.c)
PIGEON, GULL, ROLY, MOLE = range(1, 5)
PLAT = TUBE = WHEEL = 99            # not used by this game; kept for the reachability search below
PARK, BURROW = 0, 8
F_SWIM = 1
B_ROOM, B_EXIT = 0, 4
HIGH, MID, LOW = 2, 1, 0

CH = {'S': 'BRICK', '?': 'BOXB', 'T': 'BOXT', 'M': 'MULTI', 'B': 'BALLB', 'X': 'HIDGOLD', 'o': 'BONE'}


class Map:
    def __init__(s, name, theme, w, time=300, check=None):
        s.name, s.theme, s.w, s.time, s.check, s.flags = name, theme, w, time, check, 0
        s.g = [['SKY'] * w for _ in range(ROWS)]
        s.objs, s.burrows, s.gates, s.mailboxes = [], [], [], []
        s.goal = 255
        s.scenery = []

    def set(s, c, r, n):
        if 0 <= c < s.w and 0 <= r < ROWS:
            s.g[r][c] = n

    def floor(s, mat):
        for c in range(s.w):
            for r in (11, 12):
                s.set(c, r, mat)

    def pit(s, c, n):
        for x in range(c, c + n):
            for r in (11, 12):
                s.set(x, r, 'SKY')

    def blk(s, c, r, txt):
        for i, ch in enumerate(txt):
            if ch != ' ':
                s.set(c + i, r, CH[ch])

    def pillar(s, c, h, w=1, mat='STONE'):
        for x in range(c, c + w):
            for r in range(11 - h, 11):
                s.set(x, r, mat)

    def carrots(s, c, n, r):
        for x in range(c, c + n):
            s.set(x, r, 'BONE')

    def mailbox(s, c, h, mole=False):
        """a red mailbox two columns wide and h high; a mole may live in it"""
        s.mailboxes.append((c, h))
        for x in (c, c + 1):
            for r in range(11 - h, 11):
                s.set(x, r, 'PIPE')
        if mole:
            s.objs.append((c, 11 - h, MOLE, 0))

    def e(s, t, *cs, r=10):
        for c in cs:
            s.objs.append((c, r, t, 0))

    def room(s, c, which, back):
        s.burrows.append((c, B_ROOM, which, back))

    def finish(s):
        s.objs.sort()
        s.burrows.sort()
        return s


DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')


def load(mid):
    """a map from data/level_<id>.json (edit it with editor.py)"""
    d = json.load(open(os.path.join(DATA, 'level_%s.json' % mid), encoding='utf-8'))
    name_of = {ch: n for n, ch in d['legend'].items()}
    L = Map(d['name'], d['theme'], d['w'], d['time'], d['check'])
    L.flags, L.goal = d['flags'], d['goal']
    L.g = [[name_of[ch] for ch in row] for row in d['rows']]
    L.objs = [tuple(o) for o in d['objs']]
    L.burrows = [tuple(b) for b in d['burrows']]
    L.gates = [tuple(g) for g in d['gates']]
    L.mailboxes = [tuple(m) for m in d['mailboxes']]
    L.scenery = [tuple(p) for p in d['scenery']]
    assert len(L.g) == ROWS and all(len(r) == L.w for r in L.g), mid
    return L


def build():
    return [load(mid).finish() for mid in manifest.IDS]


# ================================================================ validator
SOLID = {'GRASS', 'BRICK', 'STONE', 'PIPE', 'BOXB', 'BOXT', 'MULTI', 'BALLB', 'USED'}
DEADLY = set()


def reachable(m, start_col, run, targets):
    """Port of src/player_move.c player_update (terrain only) searched breadth first.  Lifts count as one-way ledges over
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
        for s in [0] + ([m.check] if m.check is not None else []):
            if any(m.g[11][c] not in SOLID for c in range(s + 1, s + 6)):
                errs.append('%s: no floor at start/checkpoint column %d' % (m.name, s))
            bad = [o for o in m.objs if s <= o[0] <= s + 11]
            if bad:
                errs.append('%s: object near start/checkpoint %d: %s' % (m.name, s, bad))
        for c in range(m.w):
            if len([o for o in m.objs if c <= o[0] < c + 16]) > 5:
                errs.append('%s: too many objects in the window at %d' % (m.name, c))
                break
        for b in m.burrows:                       # a mailbox may only lead into a room this stage owns
            if b[1] == B_ROOM and (b[2] >= len(manifest.MAPS) or manifest.MAPS[b[2]].get('room_of') != manifest.IDS[i]):
                errs.append('%s: burrow at column %d leads to map %d, not one of its rooms' % (m.name, b[0], b[2]))
        if not deep:
            continue
        targets = [('goal', m.goal)] if m.goal != 255 else []
        for r in range(ROWS):
            for c in range(m.w):
                if m.g[r][c] == 'BELL':
                    targets.append(('touch', c, r))
                if m.g[r][c] == 'HIDGOLD':
                    targets.append(('hidden', c, r))
        for c, kind, dest, back in m.burrows:
            top = 11 - [h for x, h in m.mailboxes if x == c][0]
            targets.append(('stand', c, top))
        for run in (True,):
            miss = reachable(m, 0, run, targets)
            if miss:
                errs.append('%s: cannot reach %s' % (m.name, sorted(miss)))
    return errs


if __name__ == '__main__':
    print('\n'.join(validate(build())) or 'all maps OK')
