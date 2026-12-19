# Writes the built graphics of 1-1 in the raw formats NES tile editors (NEXXT / NES Screen Tool) open:
#   art_export/level_1-1.chr  8 KB: background tiles (first 4 KB), sprite tiles (second 4 KB)
#   art_export/bg.pal, spr.pal  16 NES colour numbers each
# Read-only for the game: editing these files does not change the ROM.  Run after build.sh.
import os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import v2art

rom = open(os.path.join(HERE, 'build', 'barrys_big_walk.nes'), 'rb').read()
wram = open(os.path.join(HERE, 'build', 'maps.bin'), 'rb').read()
chr_ = rom[16 + rom[4] * 16384:]
bg_unit, spr_unit = wram[60], wram[62]                 # header of the first map, in 1 KB CHR units
out = os.path.join(HERE, 'art_export')
os.makedirs(out, exist_ok=True)
data = chr_[bg_unit * 1024:bg_unit * 1024 + 4096] + chr_[spr_unit * 1024:spr_unit * 1024 + 4096]
assert len(data) == 8192
open(os.path.join(out, 'level_1-1.chr'), 'wb').write(data)
for name, pals in (('bg.pal', v2art.BG), ('spr.pal', v2art.SPR)):
    open(os.path.join(out, name), 'wb').write(bytes(c for p in pals for c in (v2art.SKY_DAY,) + p))
print('wrote', out)
