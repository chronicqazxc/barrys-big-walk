# Barry's Big Walk (NES)

**The website now runs the new game in `v2/`** (stage 1-1 and its secret room; `sh v2/build.sh`, then copy `v2/build/barrys_big_walk.nes` to `v2/release/`). The rest of this file describes the earlier game.

A homebrew NES platformer starring Barry, the Jack Russell Terrier. It's an original game in the classic side-scrolling style (run, jump, stomp, blocks with prizes), not a copy of any existing game.

**ROM:** `build/barrys_big_walk.nes` (iNES, mapper 4 / MMC3: 128 KB PRG, 128 KB CHR, 8 KB work RAM, vertical mirroring). Runs in common NES emulators (Mesen, FCEUX, Nestopia, RetroArch); on a flash cart it needs MMC3 support (not tried on hardware).

## Controls
| Button | Action |
|---|---|
| D-pad left/right | walk |
| D-pad down | on a burrow mound: go down it |
| Select | title screen after a game over: CONTINUE / NEW GAME |
| A | jump (hold for a higher jump) |
| B | hold to run; with the **squeaky rubber duck** power-up, press to bark (bark wave knocks out enemies in front) |
| Start | start / pause |

## Game
- 8 worlds of 4 stages (32), designed in `DESIGN.md`: parks, burrows, treetops with moving platforms, swim stages, fish bridges, night streets, a snowy forest, and a house with a boss at the end of every world (The Big Vacuum: touch its plug or bark 5 times). 8-4 is a burrow maze, a flooded cellar and Old Thunder (ring the home bell or bark 8 times).
- Secrets: bonus rooms down burrow mounds, hidden golden carrots (extra life), warps to worlds 2-4 in 1-2 and 5-8 in 4-2. 4-4 and 7-4 loop until you take the lane the arrows show.
- Paw boxes: hit from below for a carrot (Barry likes carrots). Power-up boxes (2 per stage) work like Mario's mushroom / fire flower:
  - plain Barry gets the **red bandana**: it absorbs one hit;
  - Barry with the bandana gets a **squeaky rubber duck** (bath toy): it rises out of the box, hops, then slides along like the bandana. Collected, his bandana turns **purple** (like his real purple bandana) and B now fires the **bark wave**. Plain or red-bandana Barry can only run, not bark.
  - A hit drops one level (duck -> red bandana -> plain, with 100 frames of blinking safety); a hit while plain calls the balloons.
  - Code: `powered` 0/1/2, `O_DUCK`, `band_col()`/`band_pal()` in `game.c`; art `DUCK_IT` in `gen_assets.py` (16x16, SP3: orange beak, light orange body; flipped when it slides left). The purple is SP1 colour 3 (`DUCK_BAND_COL`), which the collar shares, so the collar turns purple too.
- **Mode select:** SELECT on the title screen switches MODE A (default; only the duck gives the bark) and MODE B (Barry can bark from the start, with or without power-ups; hits and power-ups work as in MODE A). Kept until reset or power-off. Code: `mode_b` in `game.c`.
- **Cheat code:** on the title screen press UP UP DOWN DOWN LEFT RIGHT LEFT RIGHT B A. A sparkly sound (`SFX_CHEAT`) plays and "CHEAT ON" appears. Barry then starts every game with the duck (level 2). A balloon rescue always returns Barry to plain (no bandana, no duck); only with the cheat is it different. A hit still drops one level, and every balloon rescue (a hit while plain, a pit, the timer) gives the duck back. The cheat stays on until reset or power-off. Code: `cheat`, `cheat_seq` in `game.c`.
- Carrots: 10 points each, 100 carrots = extra life. (In the code they are still called `bone`/`BONE`.)
- Enemies: pigeons, flap pigeons, gulls, roly bugs (stomp, then kick the ball), squirrels, lantern magpies and fireworks can be stomped or barked; hedgehogs, burrs, koi and jellyfish are **bark only**; ember pops and thunder bolts can only be dodged. In water nothing can be stomped.
- GAME OVER keeps the world reached until reset: the title offers to continue there.
- Midpoint checkpoint in most stages (none in the houses). Time bonus at the doghouse.
- **Barry never dies.** This game is made in memory of Barry, so nothing kills him: every failure (falling into a pit or the river, an enemy, hedgehog spikes, the timer running out) calls the balloon rescue instead. The challenge stays: each rescue costs a life, and with no lives left it is GAME OVER ("BARRY WILL WAIT FOR YOU", Barry shown safe) and the game returns to the title.
- **Balloon rescue (this `game-ballon` version):** from a pit, the rig rises from below with him; anywhere else (enemy, timer) the empty rig swoops down to where he stands, catches him and lifts him off (`rescue()` in `game.c`, rig_phase 3 = swoop). Details: a basket under a big bunch of pink and gold balloons (seven 16x16 balloons) catches Barry (sprite palettes 1 and 3 switch red->pink and orange->gold only while the rescue is on screen), confetti bursts, and he floats off the top of the screen. The WORLD card shows the new life count, then the stage reloads at the stage start (or at the midpoint checkpoint once passed), with enemies, boxes and the timer reset. The balloons then lower him back and the empty basket floats away (1 s of blinking safety). The red bandana still absorbs one enemy hit before the balloons are needed. There is no death animation any more.
- **Hit / fall reaction:** when an enemy hits him, Barry yelps (`SFX_YELP`, a 'ki-yi!'), shows his hurt frame (ear flipped up, eyes squeezed, mouth open) and hops back away from the enemy with two dizzy stars circling over his head; no control and no enemy contact during the hop. With the bandana he just loses it and plays on; without it he stays dazed with the stars until the balloons arrive. Falling into a pit shows the hurt frame and a sliding 'aaah' (`SFX_FALL`); he is rescued once he drops to y 236. Code: `hurt()`, `ouch`/`dazed`/`falling`, `draw_stars()` in `game.c`; star tile `STAR` in `gen_assets.py`.
- Title and ending screens show a 4-colour NES portrait made from a real photo of Barry (`lora/barry/work/facecrops/f_16.png`).

## Files
- `levels.py`: the 38 maps (32 stages, 8-4 parts B and C, 4 bonus rooms) and a validator that replays Barry's jump physics to prove goals, switches and mounds are reachable (`python -I levels.py [map ids]`, a few minutes for all).
- `gen_assets.py`: draws all graphics (CHR), palettes, music and sound effects, packs the maps -> `build/chr.bin`, `build/maps.bin`, `build/assets.h`, previews `build/maps/*.png`.
- `game.c`: game logic (C, cc65). `crt0.s`: startup, NMI (OAM DMA, column streaming, sprite-0 HUD split), joypad. `barry.cfg`: linker map.
- `build.sh`: builds the ROM (Git Bash). Needs cc65 in `C:\Users\chronicqazxc\comfy-tools\cc65`.
- Balloon code: `game.c` pstate 3 (carried up) / 4 (lowered back), `draw_rig`, `confetti_tick`; `play_level()` returns 2 after a rescue and `main()` replays the stage without the card. Art in `gen_assets.py`: `BAL_RED`/`BAL_GOLD` (16x16 balloons), `BASKET`, `CONF` sprites, `CROW1/2` (pigeon).
- `test/`: headless tests with jsnes (`run.js` scripted input + screenshots, `lag.js` slowdown profiler, `planner.js` lookahead bot, written for the old 3-stage game). `test/mechanics.js` checks the game rules, `test/stages.js` loads and runs every map and reports slowdown, `test/profile.js` shows CPU time per function.

## Rebuild
```sh
sh build.sh
```
This builds two ROMs:
- `build/barrys_big_walk.nes` (local development, served by `node web/serve.js`): all 32 stages, with a stage picker on the title (LEFT/RIGHT stage, UP/DOWN world) in place of the CONTINUE menu.
- `release/barrys_big_walk.nes` (the public website): stage 1-1 only; clearing it shows the ending.

## Play on iPad / other devices on the home Wi-Fi
`node web/serve.js` serves the game on port 8080 to the local network (it prints the URL, e.g. `http://192.168.11.17:8080/`).
- `web/index.html` runs EmulatorJS from its CDN (same setup as `C:\Users\chronicqazxc\Developer\simulate-all`) and auto-loads `/game.nes`, which is read fresh from `build/barrys_big_walk.nes` on every request (`Cache-Control: no-store`). Workflow: `sh build.sh`, then refresh the page on the iPad.

## Editing Barry's sprite
Barry's frames (idle, run1, run2, jump, bark, hurt; 24x16) are in `barry_sprite.json`. Edit them in the browser:
```sh
../../.venv/Scripts/python.exe -I sprite_editor.py   # then open http://127.0.0.1:8767/
```
Pencil/fill/picker, undo, onion skin, live NES-colour preview with game timing, Save, and **Build ROM** (runs `build.sh`). The JSON can also be edited directly; the open page reloads it. Each save backs up the previous version to `build/sprite_history/`.

## License and credits
- Game code, graphics, music: MIT (`LICENSE`).
- The web player (`web/index.html`) loads EmulatorJS from its CDN. See `THIRD_PARTY.md`.
- Online: https://chronicqazxc.github.io/barrys-big-walk/ (the new game in `v2/`, stage 1-1 only; deployed by `.github/workflows/pages.yml` from `v2/release/`; set Settings > Pages > Source to "GitHub Actions").

## In memory
Barry's memorial site: https://barry.waynehsiao.app/ (linked from the start page).
