# Barry's Big Walk (NES)

A homebrew NES platformer starring Barry, the Jack Russell Terrier, made in his memory. It is an original game in the classic side-scrolling style. Play it online: https://chronicqazxc.github.io/barrys-big-walk/ (currently stage 1-1 and its secret room). The site also has a page where you can watch an AI play stage 1-1 (`v2/web/watch.html`, made with the tools in `v2/ai/`).

All the code is in [`v2/`](v2/). The ROM runs in common NES emulators (mapper 4 / MMC3).

## Controls
| Button | Action |
|---|---|
| D-pad left/right | walk |
| D-pad down | on a mound or mailbox: go down |
| A | jump (hold for a higher jump) |
| B | hold to run; with the squeaky rubber duck power-up, press to bark |
| Select | on the title screen: MODE A (default; only the duck gives the bark) or MODE B (Barry can bark from the start); kept until reset |
| Start | start / pause |

Cheat: on the title screen press UP UP DOWN DOWN LEFT RIGHT LEFT RIGHT B A to start with the duck.

## Build (Windows, Git Bash)
```sh
sh v2/build.sh            # writes v2/build/barrys_big_walk.nes
node v2/web/serve.js      # play it in a browser on the local network (port 8080)
```
Needs cc65 (`C:\Users\chronicqazxc\comfy-tools\cc65`) and a Python with Pillow (`../../../.venv` relative to `v2/`). Tests: `node v2/test/mechanics.js`, `node v2/test/lag.js` (jsnes).

## Publishing
`.github/workflows/pages.yml` deploys the pages in `v2/web/` and `v2/release/barrys_big_walk.nes` to GitHub Pages. The released ROM is copied from the build by hand, so only finished stages go online.

## License and credits
- Code, graphics and music: MIT (`LICENSE`).
- The web player loads EmulatorJS from its CDN. See `THIRD_PARTY.md`.
- Barry's memorial site: https://barry.waynehsiao.app/
