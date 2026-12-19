#!/bin/sh
# Builds build/barrys_big_walk.nes  (Git Bash)
set -e
cd "$(dirname "$0")"
export CC65_HOME=/c/Users/chronicqazxc/comfy-tools/cc65
BIN=$CC65_HOME/bin
../../.venv/Scripts/python.exe -I gen_assets.py
# --codesize 100 keeps the program inside its 32 KB; game.c sets 200 (faster) around the per-frame functions
$BIN/ca65.exe -t nes -I $CC65_HOME/asminc crt0.s -o build/crt0.o
link() {   # link OUTPUT.nes [extra cc65 flags]
    out=$1; shift
    $BIN/cc65.exe -Oirs --codesize 100 -t nes "$@" game.c -o build/game.s
    $BIN/ca65.exe -t nes build/game.s -o build/game.o
    $BIN/ld65.exe -C barry.cfg -o $out build/crt0.o build/game.o $CC65_HOME/lib/nes.lib -m build/map.txt -Ln build/labels.txt
}
mkdir -p release
link release/barrys_big_walk.nes -D RELEASE     # public website: stage 1-1 only
link build/barrys_big_walk.nes                  # local development: all stages, stage picker (tests use this one)
ls -l build/barrys_big_walk.nes release/barrys_big_walk.nes
