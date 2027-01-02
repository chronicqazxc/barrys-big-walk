#!/bin/sh
# Builds build/barrys_big_walk.nes  (Git Bash)
set -e
cd "$(dirname "$0")"
# Tools and private inputs live outside the repo; override with these variables (so any worktree depth builds):
#   CC65_HOME  cc65 toolchain    PYTHON  Python with Pillow    BARRY_PHOTO  portrait photo (read by gen/portrait.py)
export CC65_HOME="${CC65_HOME:-$HOME/comfy-tools/cc65}"
PYTHON="${PYTHON:-$HOME/Documents/ComfyUI/.venv/Scripts/python.exe}"
BIN=$CC65_HOME/bin
"$PYTHON" -I gen_assets.py
# --codesize 100 keeps the program inside its 32 KB; src/*.c set 200 (faster) around the per-frame functions
$BIN/cc65.exe -Oirs --codesize 100 -t nes game.c -o build/game.s
$BIN/ca65.exe -t nes build/game.s -o build/game.o
$BIN/ca65.exe -t nes -I $CC65_HOME/asminc crt0.s -o build/crt0.o
$BIN/ld65.exe -C barry.cfg -o build/barrys_big_walk.nes build/crt0.o build/game.o $CC65_HOME/lib/nes.lib -m build/map.txt -Ln build/labels.txt
ls -l build/barrys_big_walk.nes
