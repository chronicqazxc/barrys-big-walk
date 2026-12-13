# Third-party software

## EmulatorJS (main web player, `web/index.html`)
- Loaded at run time from the EmulatorJS CDN (https://cdn.emulatorjs.org); **not bundled or modified** in this repo.
- Project: https://emulatorjs.org (GPL-3.0). It runs the libretro NES core in WebAssembly.

## cc65 (C compiler for 6502, build tool only)
- Used to compile `game.c` into the ROM. No cc65 library or runtime code is shipped other than what the compiler links into the ROM.
- Project: https://cc65.github.io/ (zlib license)

The game's own code, graphics, music and sound effects are MIT licensed (see `LICENSE`).
