# Barry's Big Walk: source layout

## Build and check (run in `v2/`)
- `sh build.sh` writes `build/barrys_big_walk.nes`. It needs cc65 (`CC65_HOME`), Python with Pillow (`PYTHON`) and the portrait photo (`BARRY_PHOTO`); the first two default at the top of `build.sh`, the photo path in `gen/portrait.py`.
- `python levels.py` checks every map, including reachability (the build runs only the quick checks).
- `node test/mechanics.js` plays the built ROM and checks the 1-1 rules (jsnes and pngjs: `NES_MODULES`).

## Modules and who owns what

### Game code (C)
`game.c` holds the pragmas, the include list and `main()`. Everything in `src/` is included into it as **one translation unit**; no file is compiled on its own.

| Owner | Files in `src/` |
|---|---|
| Core loop and engine | `core_defs.h` (registers, work RAM map), `core_state.c` (shared variables), `core_sound.c`, `core_ppu.c`, `core_sprites.c`, `core_map.c`, `core_hud.c`, `core_level.c` (loading, camera, pause), `core_play.c` (per-frame loop), `core_screens.c` (cards, title, game over, stage clear, `new_stage`) |
| Player | `player_sprites.c`, `player_rig.c` (balloon rescue), `player_damage.c`, `player_move.c` |
| Enemies | `enemy_state.c` (object types and arrays), `enemy_objects.c` |
| Level mechanics | `mech_blocks.c`, `mech_confetti.c`, `mech_goal.c` |

### Art, palettes and sound (`gen/`, imported by `gen_assets.py`)
One file per library. **Several still contain older pictures that the build replaces**, so check this table before editing.

| File | Reaches the ROM |
|---|---|
| `gen/base.py` | shared helpers, NES colours, the three tile tables |
| `gen/font.py` | the font |
| `gen/blocks.py` | only the HUD carrot and dot icons. Blocks and scenery are drawn from `data/parts.json` |
| `gen/barry.py` | Barry and the bandana; the pictures are in `barry_sprite.json` |
| `gen/pigeon.py` | nothing. Enemies are drawn from `data/sprites.json` |
| `gen/pickups.py` | treat, rubber duck, bark |
| `gen/rig.py` | balloons, strings, basket, confetti, star |
| `gen/enemies.py` | only the dust puff |
| `gen/portrait.py` | title and ending portrait |
| `gen/palettes.py` | card, title and fallback palettes |
| `gen/sound.py` | short jingles and sound effects. Stage and title tunes are in `music.py` |

### Other art and data
| What | Where | Editor |
|---|---|---|
| Map list | `data/maps.json` | by hand |
| Map layouts | `data/level_<id>.json` | `editor.py` (port 8768) |
| Blocks, scenery, items | `data/parts.json` | `editor.py` |
| Enemies, carrot, tomato | `data/sprites.json` | `editor.py` |
| Barry | `barry_sprite.json` | `sprite_editor.py` (port 8767) |
| The family at the goal | `data/family.json`, `family.py` | `family_editor.py` (port 8769) |
| Background palettes per theme | `THEMES` in `v2art.py` | by hand |
| Background painting, sprite sheet | `v2art.py` | by hand |
| CHR-ROM layout, title screens | `artpack.py` (with `nesart/`) | by hand |

## Where parallel work collides
- The bell, the checkpoint and the goal are still inside `player_update` (`player_move.c`). Objects that are not enemies (treats, carrot pops) are in `enemy_objects.c`.
- `core_state.c` is shared. Declare new globals in your own file.
- The include order in `game.c` matters. `enemy_objects.c` leaves one `#pragma codesize (push, 200)` open, which affects the files after it.
- The import order in `gen_assets.py` is the order tiles get their numbers. Adding a tile can renumber the libraries after it, and each table holds 256 tiles.
- `gen_assets.py` imports every `gen/` file with `*`: give new globals unique names, or a later file silently replaces an earlier one.
- The program (code and constants) shares the fixed 32 KB, whoever adds it. `build/map.txt` shows the segments.
- All maps of one theme share 256 background tiles and 128 metatiles. The build prints the use (`art park: ...`).

## Adding a stage
Stage numbers come from `level` in `data/maps.json`: 0 is 1-1, 1 is 1-2, and 4 is 2-1. No C change is needed for a stage built from existing pieces.

1. **Append** an entry at the **end** of `data/maps.json`. A map's id number is its position in this list, and mailboxes refer to it by number, so inserting or reordering breaks them.
   ```json
   {"id": "1-2", "label": "1-2 ...", "theme": "park", "music": "park", "level": 1}
   ```
   `level` values must run 0, 1, 2, ... without gaps. `theme` is a key of `THEMES` in `v2art.py` (`park`, `room`). `music` is a tune name in `music.py`.
2. Create `data/level_1-2.json`, for example by copying another level. Then set:
   - `name`: the stage card text, at most 19 characters.
   - `w`: width in columns, up to 255. A map wider than 16 is painted as outdoors. `rows` must be 13 strings of `w` characters. `editor.py` cannot change the width, so resize by hand.
   - `check`: checkpoint column or `null`. `goal`: column of the family and house, 255 for none. A stage needs a goal to be cleared.
   - `objs`: `[column, row, type, parameter]`, types 1 pigeon, 2 gull, 3 hedgehog, 4 mole.
   - `burrows`: `[column, 0, map number, return column]` enters a room, `[column, 4, 0, 0]` leaves it. **Remove the room entries from a copied level**: a mailbox may only lead to a room of its own stage.
3. For a secret room, append another entry with `"room_of": "1-2"` instead of `level`, make its `level_<id>.json`, and add the mailbox in the stage.
4. Run `sh build.sh`, `python levels.py` and `node test/mechanics.js`. Arrange the layout in `editor.py`.

The `park` theme is already fairly full (227 of 256 tiles, 96 of 128 metatiles). If new scenery overflows it, add a theme: a key in `THEMES` (`v2art.py`) with its sky and four palettes, and name it in `maps.json`. A new tune is a `tune(...)` call in `music.py`. A new enemy or mechanic needs C code.

Each map costs a few bytes of program space and its data goes in the 96 KB of data banks (4 KB at most per map). `ai/`, `web/` and `test/mechanics.js` only know 1-1.

## What happens between stages
Clearing a stage shows `STAGE x-y CLEAR!` with the score, then the next stage's card. Score, lives, carrots and power-up carry over; the checkpoint starts again. The last stage shows `MORE WALKS SOON` and returns to the title. After a game over the title starts again at 1-1: the title has `CONTINUE WORLD` code, but nothing turns it on yet.
