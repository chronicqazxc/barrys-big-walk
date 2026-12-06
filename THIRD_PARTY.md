# Third-party software

## EmulatorJS (main web player, `web/index.html`)
- Loaded at run time from the EmulatorJS CDN (https://cdn.emulatorjs.org); **not bundled or modified** in this repo.
- Project: https://emulatorjs.org (GPL-3.0). It runs the libretro NES core in WebAssembly.

## jsnes (offline fallback player, bundled in `web/barrys_big_walk.html`)
- Version 1.2.1, by Ben Firshman and contributors
- License: Apache License 2.0 (full text: `licenses/jsnes-LICENSE.txt`, authors: `licenses/jsnes-AUTHORS.md`)
- Project: https://github.com/bfirsh/jsnes
- The minified build is inlined unmodified into the web page; it runs the game ROM in the browser.

## cc65 (C compiler for 6502, build tool only)
- Used to compile `game.c` into the ROM. No cc65 library or runtime code is shipped other than what the compiler links into the ROM.
- Project: https://cc65.github.io/ (zlib license)

The game's own code, graphics, music and sound effects are MIT licensed (see `LICENSE`).
