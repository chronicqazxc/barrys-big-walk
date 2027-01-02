# title/ending portrait made from Barry's photo (BARRY_PHOTO)
import os
import itertools
from PIL import Image
from gen.base import BUILD, port, rgb

# the portrait photo is private: it stays outside the repo (BARRY_PHOTO overrides)
PHOTO = os.environ.get('BARRY_PHOTO') or os.path.expanduser('~/Documents/ComfyUI/lora/barry/work/facecrops/f_16.png')

# ---------------------------------------------------------------- portrait from Barry's photo
img = Image.open(PHOTO).convert('RGB')
w, h = img.size
side = min(w, h)
img = img.crop(((w - side)//2 + 4, 0, (w - side)//2 + side - 4, side - 8))
PW, PH = 80, 80
small = img.resize((PW, PH), Image.LANCZOS)
cands = [0x00, 0x10, 0x2D, 0x07, 0x17, 0x27, 0x37, 0x08, 0x18, 0x28, 0x38, 0x36, 0x26, 0x30]
px = list(small.getdata())
def err(c, p):
    return (c[0]-p[0])**2*3 + (c[1]-p[1])**2*4 + (c[2]-p[2])**2*2
best = None
for combo in itertools.combinations(cands, 3):
    pal = [rgb(0x0F)] + [rgb(c) for c in combo]
    e = sum(min(err(c, p) for c in pal) for p in px[::3])
    if best is None or e < best[0]: best = (e, combo)
PORT_PAL = [0x0F] + list(best[1])
# order: dark -> light by luminance
PORT_PAL = [0x0F] + sorted(best[1], key=lambda c: sum(rgb(c)))
pal_rgb = [rgb(c) for c in PORT_PAL]
# Floyd-Steinberg dither
buf = [[list(map(float, small.getpixel((x, y)))) for x in range(PW)] for y in range(PH)]
idx = [[0]*PW for _ in range(PH)]
for y in range(PH):
    for x in range(PW):
        o = buf[y][x]
        k = min(range(4), key=lambda i: err(pal_rgb[i], o))
        idx[y][x] = k
        e = [o[j] - pal_rgb[k][j] for j in range(3)]
        for dx, dy, f in ((1, 0, 7/16), (-1, 1, 3/16), (0, 1, 5/16), (1, 1, 1/16)):
            xx, yy = x+dx, y+dy
            if 0 <= xx < PW and 0 <= yy < PH:
                for j in range(3): buf[yy][xx][j] += e[j] * f * 0.75
port_map = []
for ty in range(PH // 8):
    for tx in range(PW // 8):
        t = [row[tx*8:tx*8+8] for row in idx[ty*8:ty*8+8]]
        port_map.append(port.add(t))
pv = Image.new('RGB', (PW, PH))
for y in range(PH):
    for x in range(PW): pv.putpixel((x, y), pal_rgb[idx[y][x]])
pv.resize((PW*4, PH*4), Image.NEAREST).save(os.path.join(BUILD, 'portrait_preview.png'))
