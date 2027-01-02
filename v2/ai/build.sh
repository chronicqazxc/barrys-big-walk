#!/bin/sh
# Mac build of the ROM + labels.txt for the AI player, into ai/build/. Leaves v2/build alone.
# The portrait photo is not in this repo: build with a blank stand-in, then graft.js takes the graphics from release/.
set -e
AI=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
S=$T/a/b/c
mkdir -p "$S/v2" "$T/a/lora/barry/work/facecrops" "$AI/build"
# a blank stand-in portrait, handed to gen_assets.py through BARRY_PHOTO
export BARRY_PHOTO="$T/a/lora/barry/work/facecrops/f_16.png"
(cd "$AI/../.." && tar cf - --exclude=v2/ai --exclude=.git --exclude=.env .) | (cd "$S" && tar xf -)
"$AI/.venv/bin/python" -c "from PIL import Image; Image.new('RGB',(256,256),(128,96,64)).save('$T/a/lora/barry/work/facecrops/f_16.png')"
cd "$S/v2"
mkdir -p build
"$AI/.venv/bin/python" gen_assets.py >/dev/null
[ "$(cc65 --version 2>&1 | grep -c 'V2.18')" = 1 ] && sed -i '' 's/c_sp/sp/g' crt0.s
cc65 -Oirs --codesize 100 -t nes game.c -o build/game.s
ca65 -t nes build/game.s -o build/game.o
ca65 -t nes crt0.s -o build/crt0.o
ld65 -C barry.cfg -o "$AI/build/barrys_big_walk.nes" build/crt0.o build/game.o nes.lib -Ln "$AI/build/labels.txt"
node "$AI/graft.js" "$AI/build/barrys_big_walk.nes" "$AI/build/labels.txt"
ls -l "$AI/build"
