# Barry frames (data in barry_sprite.json) and the bandana overlay
import os
from gen.base import HERE, grid, sp, split_tiles

# ---------------------------------------------------------------- sprites
# Barry 24x16 facing right.  SP0: K=black W=white T=dark brown (0x07).  Tile (1,1) uses SP1 (R=red collar).
def frame(rows):
    assert len(rows) == 16 and all(len(r) == 24 for r in rows), [len(r) for r in rows]
    return rows

# Frames live in barry_sprite.json (edit with: python sprite_editor.py -> http://127.0.0.1:8767/)
import json
_SPR = json.load(open(os.path.join(HERE, 'barry_sprite.json'), encoding='utf-8'))['frames']
FRAME_KEYS = ('idle', 'run1', 'run2', 'jump', 'bark', 'hurt')  # index = frame number f in src/player_sprites.c
BARRY = {k: frame(_SPR[k]) for k in FRAME_KEYS}
# bandana power-up: an 8x8 overlay sprite (palette SP1: black/white/red) drawn on top of Barry at band_pos
_SPRJ = json.load(open(os.path.join(HERE, 'barry_sprite.json'), encoding='utf-8'))
_BAND = _SPRJ['band']; BAND_X, BAND_Y = _SPRJ.get('band_pos', [8, 8])
assert 0 <= BAND_X <= 16 and 0 <= BAND_Y <= 8, ('band_pos', BAND_X, BAND_Y)
for _k, _t in _BAND.items():
    assert len(_t) == 8 and all(len(r) == 8 and set(r) <= set('.KWR') for r in _t), ('band', _k)
# left-facing frames are stored as seen (facing left); missing ones default to a mirror of the right frame
def _mirror(rows): return [r[::-1] for r in rows]
for _k in FRAME_KEYS:
    BARRY[_k + '_left'] = frame(_SPR[_k + '_left']) if _k + '_left' in _SPR else _mirror(BARRY[_k])
barry_tiles = {}; barry_band = {}
for name, rows in BARRY.items():
    tiles = split_tiles(grid(rows), 24, 16)
    barry_tiles[name] = [sp.add(t) for t in tiles]
    barry_band[name] = sp.add(grid(_BAND[name]))
    # sanity: tile 4 (col1,row1) must not contain brown (T) since it uses SP1
    for y in range(8, 16):
        for x in range(8, 16):
            assert rows[y][x] != 'T', (name, x, y)
    # other tiles must not contain R
    for y in range(16):
        for x in range(24):
            if rows[y][x] == 'R': assert 8 <= x < 16 and 8 <= y < 16, (name, x, y)
