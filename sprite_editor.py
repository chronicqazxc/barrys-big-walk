"""Barry sprite editor server (loopback only).
Run from the game folder with ComfyUI's venv python:
  ..\\..\\.venv\\Scripts\\python.exe -I sprite_editor.py
Open http://127.0.0.1:8767/
The page edits barry_sprite.json. Anyone (you or Claude) can also edit that file directly:
the open page reloads it automatically. "Build ROM" runs build.sh (Git Bash)."""
import json, os, re, shutil, subprocess, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SPRITE = os.path.join(HERE, "barry_sprite.json")
PAGE = os.path.join(HERE, "sprite_editor.html")
HIST = os.path.join(HERE, "build", "sprite_history")
BASH = r"C:\Program Files\Git\bin\bash.exe"
FRAMES = ("idle", "run1", "run2", "jump", "bark", "hurt", "idle_left", "run1_left", "run2_left", "jump_left", "bark_left", "hurt_left")
PORT = 8767


def validate(frames):
    errs = []
    for k in FRAMES:
        rows = frames.get(k)
        if not isinstance(rows, list) or len(rows) != 16:
            errs.append(f"{k}: needs 16 rows"); continue
        for y, r in enumerate(rows):
            if not isinstance(r, str) or len(r) != 24:
                errs.append(f"{k} row {y}: needs 24 chars"); continue
            for x, c in enumerate(r):
                if c not in ".KWTR":
                    errs.append(f"{k} ({x},{y}): bad colour {c!r}")
                collar = 8 <= x < 16 and 8 <= y < 16
                if c == "R" and not collar:
                    errs.append(f"{k} ({x},{y}): red only allowed in the collar tile")
                if c == "T" and collar:
                    errs.append(f"{k} ({x},{y}): brown not allowed in the collar tile")
    return errs


def validate_band(band):
    errs = []
    for k in FRAMES:
        rows = band.get(k)
        if not isinstance(rows, list) or len(rows) != 8 or not all(isinstance(r, str) and len(r) == 8 for r in rows):
            errs.append(f"bandana {k}: needs 8 rows of 8 chars"); continue
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c not in ".KWR":
                    errs.append(f"bandana {k} ({x + 8},{y + 8}): colour {c!r} not allowed (only . K W R)")
    return errs


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode() if ctype == "application/json" else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/index.html"):
            return self.send(200, open(PAGE, "rb").read(), "text/html; charset=utf-8")
        if p == "/api/mtime":
            return self.send(200, {"mtime": os.path.getmtime(SPRITE)})
        if p == "/api/sprite":
            data = json.load(open(SPRITE, encoding="utf-8"))
            return self.send(200, {"mtime": os.path.getmtime(SPRITE), "data": data})
        if p == "/preview.png":
            f = os.path.join(HERE, "build", "barry_preview.png")
            if os.path.exists(f):
                return self.send(200, open(f, "rb").read(), "image/png")
        self.send(404, {"error": "not found"})

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_PUT(self):
        if self.path != "/api/sprite":
            return self.send(404, {"error": "not found"})
        req = self.body()
        frames = req.get("frames", {})
        band = req.get("band")
        pos = req.get("band_pos")
        errs = validate(frames) + (validate_band(band) if band is not None else [])
        if pos is not None and not (isinstance(pos, list) and len(pos) == 2 and all(isinstance(v, int) for v in pos)
                                    and 0 <= pos[0] <= 16 and 0 <= pos[1] <= 8):
            errs.append("band_pos must be [x 0-16, y 0-8]")
        if errs:
            return self.send(400, {"error": "invalid sprite", "details": errs[:20]})
        if req.get("base_mtime") and abs(req["base_mtime"] - os.path.getmtime(SPRITE)) > 1e-6 and not req.get("force"):
            return self.send(409, {"error": "file changed on disk since you loaded it"})
        os.makedirs(HIST, exist_ok=True)
        shutil.copy2(SPRITE, os.path.join(HIST, time.strftime("barry_sprite_%Y%m%d_%H%M%S.json")))
        data = json.load(open(SPRITE, encoding="utf-8"))
        data["frames"] = {k: frames[k] for k in FRAMES}
        if band is not None:
            data["band"] = {k: band[k] for k in FRAMES}
        if pos is not None:
            data["band_pos"] = pos
        tmp = SPRITE + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(data, indent=1) + "\n")
        os.replace(tmp, SPRITE)
        self.send(200, {"mtime": os.path.getmtime(SPRITE)})

    def do_POST(self):
        if self.path != "/api/build":
            return self.send(404, {"error": "not found"})
        try:
            r = subprocess.run([BASH, "build.sh"], cwd=HERE, capture_output=True, text=True, timeout=300)
            out = (r.stdout + r.stderr)[-4000:]
            self.send(200, {"ok": r.returncode == 0, "log": out})
        except Exception as e:
            self.send(200, {"ok": False, "log": str(e)})


if __name__ == "__main__":
    print(f"Barry sprite editor: http://127.0.0.1:{PORT}/  (Ctrl+C to stop)")
    ThreadingHTTPServer.allow_reuse_address = False  # Windows would otherwise let a second copy share the port
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
