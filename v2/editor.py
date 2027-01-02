"""Barry game editor server (loopback only).  Edits every picture and the level layout of game-v2.
Run from this folder with ComfyUI's venv python:
  ..\\..\\..\\.venv\\Scripts\\python.exe -I editor.py
Open http://127.0.0.1:8768/
Data files (you or Claude can also edit them directly; "Reload" in the page picks them up):
  data/parts.json      scenery, tiles, blocks, items (pixel pictures, NES colour letters)
  data/sprites.json    enemies and items drawn as sprites (pigeon, hedgehog, mole, carrot, tomato)
  data/level_<id>.json level layout: cells, enemies, mailboxes, scenery placement
Barry himself keeps his own editor (sprite_editor.py, port 8767), data in barry_sprite.json.
"Build ROM" runs build.sh (Git Bash) and reports the tile budget."""
import hashlib, json, os, re, shutil, subprocess, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
HIST = os.path.join(HERE, "build", "editor_history")
PAGE = os.path.join(HERE, "editor.html")
ART_PAGE = os.path.join(HERE, "art_editor.html")
ROM = os.path.join(HERE, "build", "barrys_big_walk.nes")
BASH = r"C:\Program Files\Git\bin\bash.exe"
PORT = 8768
ROWS = 13
# parts whose size the game fixes (cell art); the others (scenery) may be resized in the editor
FIXED = {"grass": (16, 32), "brick": (16, 16), "stone": (16, 16), "paw_box": (16, 16), "used_box": (16, 16),
         "carrot": (16, 16), "bell": (16, 16), "mailbox_h2": (32, 32), "mailbox_h3": (32, 48)}

sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import manifest  # noqa: E402
from nesart.nes import NESPAL  # noqa: E402
import v2art  # noqa: E402

PREVIEWS = tuple(f"level_{m}.png" for m in manifest.IDS) + ("enemy_preview.png",)
MAPS = tuple(manifest.IDS)


def path(name):
    return os.path.join(DATA, name)


def read(name):
    with open(path(name), encoding="utf-8") as f:
        return json.load(f)


def write(name, obj):
    os.makedirs(HIST, exist_ok=True)
    if os.path.exists(path(name)):
        shutil.copy2(path(name), os.path.join(HIST, time.strftime("%Y%m%d_%H%M%S_") + name))
    tmp = path(name) + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=0)
        f.write("\n")
    os.replace(tmp, path(name))


def is_int(v, lo=0, hi=255):
    return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi


def check_parts(parts, pal):
    errs = []
    cur = read("parts.json")["parts"]
    for name, rows in parts.items():
        if name not in cur:
            errs.append(f"{name}: unknown part"); continue
        if not isinstance(rows, list) or not rows or not all(isinstance(r, str) for r in rows):
            errs.append(f"{name}: needs a list of row strings"); continue
        w = len(rows[0])
        if w == 0 or any(len(r) != w for r in rows):
            errs.append(f"{name}: rows must all have the same width"); continue
        if name in FIXED and (w, len(rows)) != FIXED[name]:
            errs.append(f"{name}: must stay {FIXED[name][0]}x{FIXED[name][1]}")
        if w > 256 or len(rows) > 256:
            errs.append(f"{name}: too big")
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch != "." and ch not in pal:
                    errs.append(f"{name} ({x},{y}): bad colour {ch!r}"); break
    return errs


def check_sprites(sprites):
    errs = []
    cur = read("sprites.json")
    for name, rows in sprites.items():
        s = cur["sprites"].get(name)
        if s is None:
            errs.append(f"{name}: unknown sprite"); continue
        if not isinstance(rows, list) or len(rows) != 16 or not all(isinstance(r, str) and len(r) == 16 for r in rows):
            errs.append(f"{name}: needs 16 rows of 16"); continue
        letters = set(cur["groups"][s["group"]]["colors"]) | {"."}
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch not in letters:
                    errs.append(f"{name} ({x},{y}): colour {ch!r} is not in this sprite's palette"); break
                if s["group"] == "bird" and ((ch == "y" and not (x < 8 and y < 8)) or (ch == "f" and not (4 <= x < 12 and y >= 8))):
                    errs.append(f"{name} ({x},{y}): the beak (y) belongs in the top-left 8x8 tile, the feet (f) in the bottom row, columns 4-11")
                if ch == "h" and y >= 8:
                    errs.append(f"{name} ({x},{y}): the white shine (h) may only be in the top 8 rows (the game draws just 2 tiles for it)")
    return errs


def check_level(mid, d):
    errs = []
    cur = read(f"level_{mid}.json")
    for k in ("name", "theme", "w", "time", "check", "flags", "goal", "legend", "rows", "objs", "burrows", "gates",
              "mailboxes", "scenery"):
        if k not in d:
            return [f"missing {k}"]
    w = d["w"]
    if not is_int(w, 16, 255) or w != cur["w"]:
        errs.append("width must stay the same as the current file")
    if d["legend"] != cur["legend"]:
        errs.append("legend changed")
    if not (isinstance(d["rows"], list) and len(d["rows"]) == ROWS and all(isinstance(r, str) and len(r) == w for r in d["rows"])):
        return errs + [f"rows: need {ROWS} strings of {w} characters"]
    legend = set(d["legend"].values())
    for r, row in enumerate(d["rows"]):
        for c, ch in enumerate(row):
            if ch not in legend:
                errs.append(f"cell ({c},{r}): unknown {ch!r}"); break
    for o in d["objs"]:
        if not (isinstance(o, list) and len(o) == 4 and all(is_int(v) for v in o) and o[0] < w and o[1] < ROWS and 1 <= o[2] <= 4):
            errs.append(f"bad enemy {o}")
    parts = read("parts.json")["parts"]
    for m in d["mailboxes"]:
        if not (isinstance(m, list) and len(m) == 2 and is_int(m[0], 0, w - 2) and m[1] in (2, 3)):
            errs.append(f"bad mailbox {m} (height 2 or 3)")
    for s in d["scenery"]:
        if not (isinstance(s, list) and len(s) == 3 and s[0] in parts and is_int(s[1], -64, w * 16) and is_int(s[2], 0, 240)):
            errs.append(f"bad scenery {s}")
    if not is_int(d["goal"], 0, 255):
        errs.append("bad goal")
    return errs[:20]


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")

    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/index.html"):
            return self.send(200, open(PAGE, "rb").read(), "text/html; charset=utf-8")
        if p in ("/art", "/art_editor.html"):
            return self.send(200, open(ART_PAGE, "rb").read(), "text/html; charset=utf-8")
        if p == "/api/mtime":
            return self.send(200, {"stamp": max(os.path.getmtime(path(f)) for f in os.listdir(DATA) if f.endswith(".json"))})
        if p.startswith("/preview/") and p[9:] in PREVIEWS and os.path.exists(os.path.join(HERE, "build", p[9:])):
            return self.send(200, open(os.path.join(HERE, "build", p[9:]), "rb").read(), "image/png")
        if p == "/api/all":
            pj = read("parts.json")
            return self.send(200, {
                "nes": ["%06x" % c for c in NESPAL], "bg": [list(x) for x in v2art.BG], "spr": [list(x) for x in v2art.SPR], "sky": v2art.SKY_DAY, "palette": pj["palette"], "parts": pj["parts"], "fixed": FIXED,
                "sprites": read("sprites.json"), "maps": manifest.MAPS, "levels": {m: read(f"level_{m}.json") for m in MAPS}})
        self.send(404, {"error": "not found"})

    def do_PUT(self):
        p = self.path
        try:
            req = self.body()
            if p == "/api/parts":
                cur = read("parts.json")
                errs = check_parts(req["parts"], cur["palette"])
                if errs:
                    return self.send(400, {"error": "invalid", "details": errs})
                cur["parts"].update(req["parts"])
                write("parts.json", cur)
                return self.send(200, {"ok": True})
            if p == "/api/sprites":
                errs = check_sprites(req["sprites"])
                if errs:
                    return self.send(400, {"error": "invalid", "details": errs})
                cur = read("sprites.json")
                for n, rows in req["sprites"].items():
                    cur["sprites"][n]["rows"] = rows
                for g, pal in req.get("palettes", {}).items():       # which sprite palette a creature is drawn with
                    if g not in cur["groups"] or not is_int(pal, 0, 3):
                        return self.send(400, {"error": "invalid", "details": [f"bad palette for {g}"]})
                    grp = cur["groups"][g]
                    grp["palette"] = pal
                    for ch, idx in grp["index"].items():
                        if ch in grp["colors"] and not (g == "bird" and ch in "yf"):
                            grp["colors"][ch] = v2art.SPR[pal][idx - 1]
                write("sprites.json", cur)
                return self.send(200, {"ok": True})
            m = re.fullmatch(r"/api/level/([\w-]+)", p)
            if m and m.group(1) in MAPS:
                errs = check_level(m.group(1), req["level"])
                if errs:
                    return self.send(400, {"error": "invalid", "details": errs})
                write(f"level_{m.group(1)}.json", req["level"])
                return self.send(200, {"ok": True})
        except (KeyError, ValueError, TypeError) as e:
            return self.send(400, {"error": "bad request", "details": [str(e)]})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/build":
            return self.send(404, {"error": "not found"})
        try:
            r = subprocess.run([BASH, "build.sh"], cwd=HERE, capture_output=True, text=True, timeout=300)
            out = (r.stdout + r.stderr)[-4000:]
            sha = hashlib.sha256(open(ROM, "rb").read()).hexdigest()[:12] if r.returncode == 0 else None
            self.send(200, {"ok": r.returncode == 0, "log": out, "rom": sha})
        except Exception as e:
            self.send(200, {"ok": False, "log": str(e)})


if __name__ == "__main__":
    print(f"Barry game editor: http://127.0.0.1:{PORT}/  (Ctrl+C to stop)")
    ThreadingHTTPServer.allow_reuse_address = False
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
