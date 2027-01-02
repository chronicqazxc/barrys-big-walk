"""Editor server for Barry's people, the woman and the man who hug him (loopback only).
Run from this folder:  python3 family_editor.py     then open http://127.0.0.1:8769/
Save writes data/family.json (used by the next full build) and patches the pictures into
build/barrys_big_walk.nes, so no compiler is needed to try them."""
import json, os, shutil, time
import manifest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "data", "family.json")
PAGE = os.path.join(HERE, "family_editor.html")
BUILD = os.path.join(HERE, "build")
ROM = os.path.join(BUILD, "barrys_big_walk.nes")
BASE_ROM = os.path.join(BUILD, "family_base.nes")     # the ROM and art before editing: every patch starts from them
LAST_ROM = os.path.join(BUILD, "family_last.nes")     # what Save wrote last, to notice a ROM changed by something else
BASE_ART = os.path.join(BUILD, "family_base.json")
HIST = os.path.join(BUILD, "family_history")
PORT = 8769
PRG = slice(16, 16 + 128 * 1024)
# the sprite tiles come after the theme banks and the title set (4 KB each), see v2art.finish
SPR = 16 + 128 * 1024 + (4 * len(manifest.THEMES) + 4) * 1024
KEY = {".": 0, "k": 1, "b": 2, "s": 3, "w": 2, "r": 3}


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def read(p):
    with open(p, "rb") as f:
        return f.read()


def check(art):
    errs = []
    base = load(ART)
    if not isinstance(art, dict) or set(art) != set(base):
        return ["wrong set of pictures"]
    for name, rows in art.items():
        w, h = len(base[name][0]), len(base[name])
        if not isinstance(rows, list) or len(rows) != h or not all(isinstance(r, str) and len(r) == w for r in rows):
            errs.append(f"{name}: needs {h} rows of {w}")
            continue
        for y, r in enumerate(rows):
            ok = ".kwr" if name == "spr_heart" or y >= 8 else ".kbs"
            if set(r) - set(ok):
                errs.append(f"{name} row {y}: only {ok} allowed there")
    return errs


def tiles(rows):
    """8x8 tiles of a picture, row by row, as 16 CHR bytes each"""
    out = []
    for ty in range(0, len(rows), 8):
        for tx in range(0, len(rows[0]), 8):
            px = [[KEY[c] for c in rows[ty + y][tx:tx + 8]] for y in range(8)]
            out.append(bytes(sum(((px[y][x] >> p) & 1) << (7 - x) for x in range(8)) for p in (0, 1) for y in range(8)))
    return out


def patch(rom, old, new):
    """returns rom with the pictures 'old' replaced by 'new'.  The game holds a list of tile numbers per picture;
    changed tiles go into blank sprite tiles and the list is repointed."""
    out = bytearray(rom)
    slots = [bytes(rom[SPR + i * 16:SPR + i * 16 + 16]) for i in range(256)]
    have = {}
    for i, t in enumerate(slots):
        have.setdefault(t, i)
    free = [i for i in range(1, 256) if i != 0x20 and not any(slots[i])]
    lists = {}
    for name, rows in old.items():
        if any(t not in have for t in tiles(rows)):
            raise ValueError(f"{name} is not in the ROM; delete build/family_base.* and save again")
        lists.setdefault(bytes(have[t] for t in tiles(rows)), []).append(name)
    for seq, names in lists.items():
        if len(seq) == 1:                                      # the heart: one tile, change it in place
            i = seq[0]
            out[SPR + i * 16:SPR + i * 16 + 16] = tiles(new[names[0]])[0]
            continue
        prg, at, found = rom[PRG], -1, []
        while (at := prg.find(seq, at + 1)) >= 0:
            found.append(PRG.start + at)
        if len(found) != len(names):
            raise ValueError(f"cannot locate {', '.join(names)} in the ROM")
        for name, pos in zip(names, found):
            if new[name] == old[name]:
                continue
            for k, t in enumerate(tiles(new[name])):
                if t not in have:
                    if not free:
                        raise ValueError("no blank sprite tiles left")
                    i = free.pop(0)
                    out[SPR + i * 16:SPR + i * 16 + 16] = t
                    have[t] = i
                out[pos + k] = have[t]
    return bytes(out)


def save(art):
    os.makedirs(HIST, exist_ok=True)
    if not all(map(os.path.exists, (ROM, LAST_ROM, BASE_ROM, BASE_ART))) or read(ROM) != read(LAST_ROM):
        src = ROM if os.path.exists(ROM) else os.path.join(HERE, "release", "barrys_big_walk.nes")
        shutil.copy2(src, BASE_ROM)
        shutil.copy2(ART, BASE_ART)
    rom = patch(read(BASE_ROM), load(BASE_ART), art)
    shutil.copy2(ART, os.path.join(HIST, time.strftime("family_%Y%m%d_%H%M%S.json")))
    with open(ART, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(art, indent=1) + "\n")
    for p in (ROM, LAST_ROM):
        with open(p, "wb") as f:
            f.write(rom)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            with open(PAGE, "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        if self.path == "/api/art":
            barry = load(os.path.join(HERE, "barry_sprite.json"))["frames"]["idle"]
            return self.send(200, {"art": load(ART), "barry": barry})
        self.send(404, {"error": "not found"})

    def do_PUT(self):
        # only this page may write: a foreign site cannot send JSON here without a preflight, which is refused
        if self.path != "/api/art" or self.headers.get("Content-Type") != "application/json":
            return self.send(404, {"error": "not found"})
        art = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        errs = check(art)
        if errs:
            return self.send(400, {"error": "; ".join(errs[:5])})
        try:
            save(art)
        except (ValueError, OSError) as e:
            return self.send(400, {"error": str(e)})
        self.send(200, {"ok": True})


if __name__ == "__main__":
    print(f"Family editor: http://127.0.0.1:{PORT}/  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
