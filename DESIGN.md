# Barry's Big Walk: full game design (8 worlds, 32 stages)

Status: design for implementation. Nothing here is built yet beyond what `game.c` already does.

## 1. Pillars

1. **Barry never dies.** Every failure calls the balloons. No death animation, no gore. Enemies flap away, curl up or nap; bosses are unplugged or sent away.
2. **Teach, test, twist.** A new idea appears first where failing is cheap, is then tested, then combined with an older idea. Each world adds at least one new thing.
3. **Breathers and secrets.** Every stage has a calm stretch and at least one thing for a curious player.
4. **One dog's life.** Places are a dog's world: park, burrows, treetops, temple street, tea hills, harbor, snowy mountain, seaside, the storm, home. His fears (vacuum cleaner, firecrackers, thunder) are what he bravely sends away.
5. **Original.** The classic 8x4 rhythm is the inspiration only. No Mario layouts, names or characters.
6. **Few mechanics, many combinations.**

## 2. Power-ups and rules that must not change

| Item | Behaviour |
|---|---|
| Balloon rescue | As in `rescue()`. Hit while plain, pit, ember/thorn while plain, timer. Costs one life, restarts at stage start or checkpoint. |
| Red bandana | Absorbs one hit (`powered` 1). |
| Squeaky duck | `powered` 2, purple bandana, B fires the bark wave. Works under water. |
| Cheat code | UP UP DOWN DOWN LEFT RIGHT LEFT RIGHT B A on the title: start with the duck, rescues give it back. |
| Carrots | 10 points, 100 = extra life. |
| Golden carrot (new) | Extra life. Only from hidden boxes. Uses the carrot art with SP3 flashing. |
| Tennis ball (new, tier 2) | "Zoomies": about 10 s, enemies touched are knocked away, blink effect. Pits still call balloons. |

**Continue (new, must have).** After GAME OVER ("BARRY WILL WAIT FOR YOU") the title offers CONTINUE WORLD N: Select toggles NEW GAME / CONTINUE; continue starts at stage N-1 with 3 lives, score 0, plain (or duck with cheat). Kept until reset.

**HUD and card:** show `WORLD W-S` (1-1 to 8-4) and the stage name.

## 3. Movement metrics (measured by `test/feel.js`)

Units in code are 1/16 px (`vx`), with 1/256ths of that carried in `vx_acc`. Walk max 25 (1.6 px/f), run max 40 (2.5 px/f). Jump -76, or -84 when speed > 32. Holding A: gravity +3 while rising fast, +2 around the top (|vy| < 12); otherwise +6. Fall cap 64.

Inertia and friction follow the 1985 Super Mario Bros., except a shorter release slide (in 1/4096 px per frame^2):

| State | Rate | From full run |
|---|---|---|
| Walking acceleration | 0x098 | 39 f to walk max |
| Running acceleration | 0x0E4 | 43 f to run max |
| Release (slide) | 0x130 | stops after 34 f, 42 px (walk: 21 f, 16 px) |
| Skid (other direction held) | 0x1A0 | 24 f, 31 px, then he turns |
| Air | half of the above (full acceleration below 0.75 px/f); no friction | |

- The first step starts at 2 units, so a tap still moves him.
- B released: run max is kept for 10 frames (`run_t`), so a bark does not slow him.
- Skid: he keeps facing the old way until the speed is gone; legs-braced frame, dust and a noise screech. A bark goes the held direction.
- A walking jump now needs about 2.5 tiles of run-up to reach walk max.

| | Walk | Run |
|---|---|---|
| Max jump height, A held | 59 px (3.7 tiles) | 72 px (4.5 tiles) |
| Air time / distance, flat | 50 f / 76 px | 56 f / 142 px |

Game feel (all tunable in `game.c`):

| Rule | Value |
|---|---|
| Coyote time (jump after leaving a ledge) | 6 frames |
| Jump buffer (early A press remembered) | 7 frames |
| Air momentum | take-off speed kept even if B is released |
| Corner correction (head clips a plain block) | up to 5 px; question boxes are still hit |
| Ledge assist (feet just under a step) | up to 6 px |
| Stomp | 3 frame freeze; two enemies under him are both stomped |
| Camera | Barry eases from x=112 to x=96 when running |

The authoring limits below predate these rules and are now conservative.

**Authoring limits (columns of gap), never exceed on a required path:**

| Landing is | Walk | Run |
|---|---|---|
| 2+ tiles lower | 3 | 5 |
| level | 3 | 5 |
| 1 tile higher | 3 | 5 |
| 2 higher | 2 | 4 |
| 3 higher | 2 | 4 |
| 4 higher | not possible | 3 |

- Worlds 1-2: required gaps <= 3 (walkable). Run gaps (4-5) appear from world 3, always with at least 4 columns of flat runway.
- 6-column gaps only for optional secrets.
- Block heights, rows as in `gen_assets.py` (floor surface = row 11): boxes you hit from the floor go on row 7 (default) or row 8; row 3 needs a platform on row 7 under it.
- Tunnels 1 tile high are passable. Stomp bounce: 11 px, or 52 px with A held.

## 4. Mechanics (new ones are N1 to N8)

| Id | Mechanic | Exact behaviour | First |
|---|---|---|---|
| N1 | **Swim** (stage flag) | Gravity +1/f, fall cap 16. Each A press sets vy -28. Walk cap 14, B does not run. Ceiling at screen row 0. No stomping: touching any enemy hurts. Bark works. Floor pits still call balloons. Uses jump/run frames as a doggy paddle, plus a few bubble sprites. | 2-2 |
| N2 | **Float platform** (object) | 32x8, SP3, carries Barry, solid from above only. `PH`: moves left/right +-48 px at 0.5 px/f. `PV`: up/down +-48 px at 0.5 px/f. `PF` (tier 3): still until stood on, then sinks 1 px/f. | 1-3 |
| N3 | **Hurt tile** | Metatile flag. Touch = `hurt()`. Thorns (solid, spikes on top) and embers (non-solid, fills pit rows 11-12; plain Barry gets balloons; powered Barry bounces out with vy -76). | 1-4 |
| N4 | **Sparkler wheel** (object) | Pivot on a stone block; 4 or 5 sparks, 8 px apart, rotating; parameter = length, direction, speed (4 or 6 s per turn). One object slot. Only sparks hurt. Cannot be stomped or barked. SP3. | 1-4 |
| N5 | **Burrow** (tile + table) | Stand on a burrow mound and press DOWN: short slide sound, go to a destination = (room or stage, column, swim flag). One system covers bonus rooms, warp zones and the 8-4 maze. | 1-1 |
| N6 | **Loop gate** | At gate column G, Barry's lane is read: HIGH (rows 0-4), MID (5-8), LOW (9-12). Right lane: chime, continue. All objects are cleared and the spawn index re-armed on a loop. Wrong lane: buzz, `cam_x`, `px`, objects and `next_col` move back exactly 32 columns. Map columns G-9..G+10 must equal columns G-41..G-22 so the jump is invisible. No boxes or carrots inside a looping segment. | 4-4 |
| N7 | **Boss + switch** | Boss is 32x32 in a 14-column arena with embers or a drop behind the switch. Touching the **plug** (right end) ends the fight: boss powers down, yawns and naps, carrots shower, stage clear. With the duck, N bark hits also do it. Contact with the boss hurts; it cannot be stomped. | 1-4 |
| N8 | **Hidden box** | Invisible, solid only when hit from below while rising. Gives a golden carrot (or carrots). | 1-1 |

Existing, reused: paw box, power box, used box, stone, log, stump, carrot, checkpoint, doghouse goal.

Tier 3 extras: **cushion spring** (bounce vy -100), **wag post** (height bonus just before the doghouse).

## 5. Enemy roster

All enemies 16x16 unless noted. Only SP2 (grey) and SP3 (orange) for enemies: SP1 changes with the bandana colour.

| Code | Name | Movement | Stomp | Bark | Palette | First |
|---|---|---|---|---|---|---|
| P | Pigeon | Walks 0.5 px/f, turns at walls, walks off ledges. No flapping. | yes (flattens) | yes | SP2 | 1-1 |
| R | Roly bug | Walks, turns at ledges. Stomp: curls into a ball for 5 s. Touch the ball: it rolls 2 px/f, knocks away enemies, breaks nothing, bounces off walls; it hurts Barry on a rebound. Stomp a rolling ball to stop it. | curls | sends it away | SP3 | 1-2 |
| HP | Flap pigeon | Existing `pigeon()`: walks and takes short flights. | yes | yes | SP2 | 1-3 |
| G | Gull | Existing sine flight leftward (`O_CROW`). | yes | yes | SP2 | 1-3 |
| H | Hedgehog | Existing: walks, turns at ledges. | no (hurts) | yes | SP3 | 2-1 |
| F | Koi | Swims left 0.5 px/f in a straight line, slight bob. Passes through tiles. | no (water) | yes | SP3 | 2-2 |
| J | Jellyfish | Drifts down slowly, then darts up and toward Barry every 1.5 s. | no | yes | SP2 | 2-2 |
| LF | Leaping fish | Rises from below in an arc (vy -6 initial, drifting left or right 1 px/f), then falls back. Spawner column repeats every 1.5 s while on screen. | yes | yes | SP3 | 2-3 |
| EP | Ember pop | LF code, straight up and down, ember art. | no | no | SP3 | 2-4 |
| SQ | Squirrel | Paces 2 tiles, hops, throws an acorn in an arc toward Barry every 2 s. Acorn 8x8, hurts, can be barked. | yes | yes | SP3 | 3-1 |
| M | Lantern magpie | Rides a paper lantern at row 1-2, follows Barry from slightly ahead, drops a burr every 3 s (max 2 burrs alive). Leaves after 15 s or when passed far. | yes (if reached) | yes | SP2 | 4-1 |
| BU | Burr | Falls, then walks toward Barry like a hedgehog. | no | yes | SP2 | 4-1 |
| FW | Firework tube | Solid 1x2 tile prop. Every 2.5 s fires a rocket at 1 px/f toward Barry; silent if Barry is within 3 columns. | tube is terrain | - | tiles | 5-1 |
| RK | Rocket | Straight flight, passes through tiles. | yes | yes | SP3 | 5-1 |
| BOSS A | The Big Vacuum | 32x32. Paces 4 columns, hops every 2 s, puffs a dust bunny (8x8, slow, straight) every 2.5 s. 5 bark hits. Tiers: W1 pace only; W2-W3 + hop; W4-W5 + dust; W6-W7 faster, dust in two heights. | no | 5 hits | SP2 | 1-4 |
| BOSS B | Old Thunder | 32x32 dark cloud. Floats in a figure-8 over rows 3-8, drops spark bolts (EP art, falling), swoops to floor height every 5 s. 8 bark hits, or ring the **home bell** (the switch). Leaves by shrinking and the sky clears. | no | 8 hits | SP2 | 8-4 |

**Budget rules:** at most 8 objects live. Map authoring: no more than 4 enemies/hazard objects in any 16-column window (platforms and wheels count), no more than 2 enemies sharing a row within 6 columns, never LF + M + FW all in one window.

## 6. Themes and palettes

BG1 must stay `(0F, 30, 10)` in every theme (HUD text uses it). Values: sky / BG0 ground / BG2 box / BG3 stone-water.

| Theme | Used for | Sky | BG0 | BG2 | BG3 | Notes |
|---|---|---|---|---|---|---|
| PARK | W1 day, 8-3 | 21 | 0F 17 29 | 0F 27 37 | 0F 00 10 | existing |
| RIVER | W2 | 22 | 0F 17 29 | 0F 27 37 | 0F 11 21 | existing |
| TEMPLE NIGHT | W3 | 03 | 0F 07 1A | 0F 16 27 | 0F 06 16 | lanterns |
| TEA HILL | W4 | 31 | 0F 18 1A | 0F 27 37 | 0F 08 18 | terraces |
| HARBOR DUSK | W5 | 25 | 0F 07 19 | 0F 27 38 | 0F 02 12 | crates |
| SNOW NIGHT | W6 | 02 | 0F 10 30 | 0F 27 37 | 0F 11 21 | snow caps |
| SEASIDE | W7 | 21 | 0F 18 28 | 0F 27 37 | 0F 1C 2C | sand |
| STORM | W8 | 00 | 0F 07 18 | 0F 27 37 | 0F 00 10 | rain optional |
| BURROW | x-2 underground, rooms | 0F | 0F 07 17 | 0F 27 37 | 0F 08 18 | roots, stone |
| UNDERWATER | swim stages | 12 | 0F 1B 2B | 0F 27 37 | 0F 01 11 | weeds, bubbles |
| HOUSE | x-4 | 0F | 0F 07 17 | 0F 27 37 | 0F 00 10 | old houses; embers use BG2 or SP3 |

## 7. Warp rules

- **1-2:** an upper route above the ceiling leads to a nook with three mounds, left to right: WORLD 2, WORLD 3, WORLD 4.
- **4-2:** a mound at the end of the upper route leads to WORLD 5. A second, harder secret on the lower path (hidden box used as a step) leads to a deck with WORLD 6, 7, 8.
- Mound labels are written above them as digits.
- Warping keeps score, lives, carrots and power. It sets the continue world.
- Walking past the nook is allowed and the stage finishes normally.

**Bonus rooms:** 16 columns, one screen, no enemies, carrots, one exit mound returning to a column at least 20 ahead of the entrance (so nothing already used can be seen again). 4 reusable layouts: RA (24 carrots in 3 rows), RB (carrot stairs), RC (power box + 12 carrots), RD (hidden golden carrot + 16 carrots). Room visit keeps the timer.

## 8. Stage table

Columns <= 255. CP = checkpoint column; there the map needs floor on row 11 for CP..CP+5 and no enemy spawn in CP..CP+11. Every stage start needs the same for columns 0..11. At least 8 columns follow the goal.

| Stage | Name | Theme | Cols | Time | New idea | Enemies | Hazards | Secrets | CP |
|---|---|---|---|---|---|---|---|---|---|
| 1-1 | MORNING PARK | PARK | 176 | 300 | walk jump boxes stomp | P | pits | room RA, hidden 1up | 88 |
| 1-2 | ROOT BURROW | BURROW | 176 | 300 | roly bug, ceiling route | P R | pits | warp 2 3 4, room RC | 82 |
| 1-3 | TREETOP SWING | PARK | 160 | 300 | float platforms | P HP G | long drops | high carrot perch | 80 |
| 1-4 | THE BROOM CLOSET | HOUSE | 128 | 300 | wheel, embers, vacuum | P R | embers, wheels | hidden carrots | none |
| 2-1 | RIVERBANK RUN | RIVER | 184 | 300 | hedgehog, duck matters | P HP H G | river pits | room RB, 1up | 92 |
| 2-2 | KOI POND DIVE | UNDERWATER | 160 | 400 | swimming | F J | floor pits | carrot cave | 80 |
| 2-3 | SPLASHY BRIDGE | RIVER | 168 | 300 | leaping fish | LF G P | river | low pier carrots | 84 |
| 2-4 | THE PUMP HOUSE | HOUSE | 140 | 300 | ember pops | H R EP | embers, wheels | hidden 1up | none |
| 3-1 | LANTERN STREET | TEMPLE NIGHT | 192 | 400 | squirrel thrower, run gaps | SQ P H | pits | room RC, roly chain 1up | 96 |
| 3-2 | MARKET AWNINGS | TEMPLE NIGHT | 184 | 300 | bounce lines of enemies | R HP SQ | pits | roof road | 92 |
| 3-3 | ROOFTOP ROMP | TEMPLE NIGHT | 160 | 300 | platforms plus throwers | SQ G HP | drops | 1up under roof | 82 |
| 3-4 | OLD BELL HOUSE | HOUSE | 144 | 300 | long wheels | H SQ EP | embers, wheels | hidden carrots | none |
| 4-1 | TEA TERRACES | TEA HILL | 192 | 400 | lantern magpie | M BU P R | pits | room RD | 96 |
| 4-2 | TEA CELLAR | BURROW | 192 | 400 | lifts underground | R H HP | pits, thorns | warps 5 and 6 7 8 | 96 |
| 4-3 | MISTY CANOPY | TEA HILL | 168 | 300 | vertical lift chains | G HP SQ | drops | cloud carrots, 1up | 86 |
| 4-4 | THE ECHO HOUSE | HOUSE | 160 | 400 | loop maze | H EP | embers, wheels | none | none |
| 5-1 | FIREWORK PIER | HARBOR DUSK | 192 | 300 | firework tubes | FW P R HP | water pits | room RA, 1up | 96 |
| 5-2 | CRATE ALLEY | HARBOR DUSK | 184 | 400 | tubes as stepping stones | FW SQ H R | pits | room RB | 92 |
| 5-3 | CRANE HOP | HARBOR DUSK | 168 | 300 | sinking or fast lifts, rockets | FW G LF | drops | 1up on far crane | 86 |
| 5-4 | THE BOILER HOUSE | HOUSE | 152 | 300 | paired wheels | H EP R | embers, wheels | hidden carrots | none |
| 6-1 | SNOWY NIGHT | SNOW NIGHT | 192 | 400 | magpie plus tubes | M BU FW P | pits | room RC, 1up | 96 |
| 6-2 | PINE FOREST | SNOW NIGHT | 184 | 400 | thorn fields | H SQ R HP | thorns, pits | hidden stair | 92 |
| 6-3 | ICICLE LEDGES | SNOW NIGHT | 168 | 300 | small ledges, long jumps | G HP FW | drops | 1up | 86 |
| 6-4 | THE COLD ATTIC | HOUSE | 160 | 300 | thorns plus wheels | H BU EP | embers, thorns, wheels | hidden carrots | none |
| 7-1 | SANDY SHORE | SEASIDE | 200 | 400 | everything on open ground | FW R SQ HP H | pits | room RD, 1up | 100 |
| 7-2 | CORAL DEEP | UNDERWATER | 176 | 400 | currents of fish and jellies | F J | floor pits, thorns as coral | carrot grotto | 88 |
| 7-3 | LONG PIER | SEASIDE | 184 | 300 | fish bridge with roly and gaps | LF G R | water | 1up under pier | 92 |
| 7-4 | THE MIRROR HOUSE | HOUSE | 192 | 400 | two-stage loop maze | H SQ EP | embers, wheels | none | none |
| 8-1 | FIRST RAINDROPS | STORM | 240 | 300 | endurance, tight clock | P R H SQ FW HP | pits | hidden 1up | 120 |
| 8-2 | HOWLING HILL | STORM | 216 | 400 | magpie, tubes, run gaps | M BU FW R | pits | room RC, 1up | 108 |
| 8-3 | AFTER THE FLOOD | STORM | 200 | 400 | squirrel pairs and lifts | SQ H LF FW | water, drops | 1up | 100 |
| 8-4 | THE WAY HOME | HOUSE then PARK | 3 maps | 400 | burrow maze, swim, Old Thunder | H SQ F J EP BOSS B | all | one golden carrot | section start |

8-4 restarts at the start of the section (map A, B or C) last reached.

## 9. Stage beats

Notation: `a-b` column range; `pit n` = n-column gap; `[..]@r` = block row r (`?` carrot box, `T` power box, `S` stone, `X` hidden box with golden carrot unless noted); `stairs n up/down`; `BR` burrow mound; `PH/PV/PF` platform; `W3`/`W5` wheel with 3/5 sparks. Rows: 0 top, floor surface 11. Beats are the build order; filler is flat floor with scenery. `calm` = no enemies (checkpoint goes there).

### World 1
**1-1 MORNING PARK**
1. 0-17 calm: fence, `?`@7 col 12, then one P at 22 with open floor.
2. 24-44 `[S?T?S]@7` (first bandana), two P under and after it.
3. 46-62 three stumps of height 2,3,3; two P between; BR on the third stump (RA, return col 84).
4. 64-80 pit 2, then pit 3, carrot arcs showing the jump.
5. 82-100 calm (CP 88); `X`@7 col 98.
6. 102-130 P P P in a row (stomp chain), `[?T?]@7`, brick deck on row 7 with carrots on row 6.
7. 134-152 stairs 4 up, pit 2, stairs 4 down.
8. 154-175 stairs 6 up, drop, doghouse 166.

**1-2 ROOT BURROW** (ceiling = one stone row on row 3; rows 0-2 above it are the upper route, so Barry never walks in the HUD)
1. 0-18 calm entry, `[?????]@7`.
2. 20-40 first R alone in a walled flat of 14 columns (curl and kick teaching: two P at the far end).
3. 42-70 stone pillars height 1-3, P and R among them, pit 2.
4. 72-90 calm (CP 82); `[T]@7` col 76.
5. 94-122 low corridor with row-7 shelf, R on shelf, carrots; pit 3 twice.
6. 124-140 stairs up to a gap in the ceiling at col 132: climb onto the ceiling top (row 3) and run right.
7. 142-160 below: normal exit path with P R. Above: nook 150-164 with BR WORLD 2 (152), 3 (157), 4 (162). BR to RC at col 112, return 140.
8. 164-175 open air, doghouse 166.

**1-3 TREETOP SWING** (no floor except start, CP, end; LOG and STUMPT ledges)
1. 0-14 floor, calm.
2. 16-40 still ledges rows 10,8,9 with pits 2; P on a wide one.
3. 42-60 first PH over pit 7, nothing else; then a ledge.
4. 62-78 PV between ledge row 10 and row 7; G passes.
5. 80-94 floor island, calm (CP 80).
6. 96-120 HP on wide ledges, PH, high perch row 4 with 6 carrots reached from the PH.
7. 122-146 PV then PH in sequence, two G, ledges 3 wide.
8. 148-159 floor, doghouse 150.

**1-4 THE BROOM CLOSET** (ceiling, stone floor)
1. 0-16 calm; `[T]@7` col 10.
2. 18-36 ember pit 2, then ember pit 3.
3. 38-56 first W3 on a block at row 7, slow, with room to wait; `X`(carrots)@7.
4. 58-80 raised stone path row 8 over embers, two P, one R.
5. 82-108 W3, calm gap, W3 opposite direction; `[T]@7` col 100.
6. 112-127 arena: BOSS A tier 1 (pace only), plug at 123.

### World 2
**2-1 RIVERBANK RUN**
1. 0-20 calm, `[?T?]@7`.
2. 22-34 first H alone on flat with `[T]@7` before it (second power box, so the duck is available).
3. 36-56 river pit 3 with log, P, G.
4. 58-80 stumps 2,3,2 with H between; BR on the 3-high stump (RB, return 112); `X`@7 col 78.
5. 82-104 calm (CP 92).
6. 106-136 log stepping stones over river (pits 2-3, rows 9,7,9); G twice.
7. 138-164 HP HP, H on a shelf, `[S?S]@7`.
8. 166-183 stairs 5 up, drop, doghouse 174.

**2-2 KOI POND DIVE** (swim; floor row 11, coral stone pillars)
1. 0-20 calm, carrots in arcs that teach strokes.
2. 22-44 single F at three heights.
3. 46-70 pillars from floor height 4 and 6, F between; one J.
4. 72-92 calm (CP 80), `[T]@7`.
5. 94-120 floor pit 3 twice with J above one.
6. 122-142 narrow passage rows 4-8, F stream; carrot cave under row 9 at 130-136.
7. 144-159 rising stair of coral, doghouse on a stone deck (col 150, row 9-10).

**2-3 SPLASHY BRIDGE** (long LOG bridge row 9 over water)
1. 0-14 floor, calm.
2. 16-44 solid bridge; single LF spawner at 28, then 38.
3. 46-72 bridge with pits 2; LF at 52, 64.
4. 76-92 stone pier island, calm (CP 84), `[T]@5`.
5. 94-124 bridge pieces 3 wide, pits 2-3, G, P.
6. 126-136 low pier row 10 with carrots (drop down), pit 2 back up.
7. 138-156 LF pairs, one G.
8. 158-167 floor, doghouse 158.

**2-4 THE PUMP HOUSE**
1. 0-14 calm.
2. 16-32 EP in a single ember pit 3, then two pits.
3. 34-56 H on floor with `[T]@7` before it; W3.
4. 58-82 stone islands over embers with EPs between; R.
5. 84-110 W3, W5 (first long wheel, slow), `X`@7 col 96.
6. 112-139 corridor with H, then arena 124-139: BOSS A tier 2, plug 135.

### World 3
**3-1 LANTERN STREET**
1. 0-18 calm, lanterns.
2. 20-42 first SQ on flat with a stone block as cover; `[?T?]@7`.
3. 44-60 runway 6 then first pit 4, carrot arc.
4. 62-88 R with five P ahead (roly chain: golden carrot appears if the ball hits all, else just points); BR (RC, return 118).
5. 90-108 calm (CP 96).
6. 110-140 H, SQ on stone shelf row 7, pit 3.
7. 144-176 runway, pit 5, `[T]@7`, SQ P.
8. 178-191 stairs 4, doghouse 182.

**3-2 MARKET AWNINGS** (awnings = LOG rows 7-8)
1. 0-16 calm.
2. 18-40 awning stairs, R below.
3. 42-70 line of HP, long flat; alternative roof road rows 5-7 with carrots.
4. 72-98 calm 86-98 (CP 92).
5. 100-130 pit 4, awnings across, SQ on one.
6. 132-160 R R on a walled court, `[?T?]@7`.
7. 162-183 stairs, pit 3, doghouse 174.

**3-3 ROOFTOP ROMP**
1. 0-14 floor calm.
2. 16-44 roofs (stone tops, heights rows 10,8,7) pits 2-4.
3. 46-66 PH over pit 8, G.
4. 68-80 SQ on a wide roof.
5. 82-96 calm (CP 82), `[T]@7`.
6. 98-124 PV, SQ roof, HP; `X`@7 under a low roof edge.
7. 126-148 two PH moving opposite, G G.
8. 150-159 floor, doghouse 150.

**3-4 OLD BELL HOUSE**
1. 0-14 calm.
2. 16-40 W5 over a flat; W3 over ember pit 3.
3. 42-64 H then SQ on a shelf above embers.
4. 66-94 stairs with EPs, `[T]@7`.
5. 96-124 three W3 spaced 9 apart, hidden carrots.
6. 128-143 arena: BOSS A tier 2, plug 139.

### World 4
**4-1 TEA TERRACES**
1. 0-18 calm.
2. 20-50 M appears over open terraces with `[T]@7`; burrs few.
3. 52-72 terraces up (rows 10,9,8) and down, R.
4. 74-90 BR (RD, return 112).
5. 94-110 calm (CP 96).
6. 112-150 pit 4, M again, P.
7. 152-178 high stone bridge row 7 (a way to stomp M), R below.
8. 180-191 doghouse 182.

**4-2 TEA CELLAR** (ceiling on row 3 as in 1-2)
1. 0-18 calm.
2. 20-44 thorn strips 2 wide, R, H.
3. 46-70 PV shafts over pits 5 (two).
4. 72-92 PV up into the upper route (on top of the row-3 ceiling) at 78; lower path continues with HP.
5. 94-110 calm (CP 96), `[T]@7`.
6. 112-146 upper route ends at BR WORLD 5 (140). On the lower path the ceiling is open over 146-170: `X`(step, carrots)@7 col 150 is the only way up to a deck on row 4 (154-168) with BR 6 (156), 7 (161), 8 (166).
7. 148-176 lower path: H R, pit 4, thorns.
8. 178-191 exit, doghouse 182.

**4-3 MISTY CANOPY**
1. 0-14 floor calm.
2. 16-40 PV, ledge, PV.
3. 42-66 SQ on tree, G, PH over pit 9.
4. 68-84 ledges 2 wide, pits 3.
5. 86-100 floor island (CP 86), `[T]@7`.
6. 102-130 PV PV staircase to row 3; cloud carrots; `X`@3.
7. 132-156 PF or PH chain, HP, G.
8. 158-167 doghouse 158.

**4-4 THE ECHO HOUSE** (loop maze; CP none)
1. 0-14 calm, wall carving shows an up arrow.
2. 16-47 segment 1: three lanes (floor, row 8 deck, row 4 deck); EP; gate G1 = col 56 requires HIGH.
3. 47-66 repeats columns 15-34 exactly (see N6).
4. 68-85 `[T]@7`, H, W3.
5. 87-138 segment 2 (119-138 repeats 87-106): three lanes, gate G2 = col 128 requires LOW (arrow tiles face down earlier).
6. 139-143 ember pit 2.
7. 144-159 arena: BOSS A tier 3, plug 155.

### World 5
**5-1 FIREWORK PIER**
1. 0-18 calm.
2. 20-36 first FW alone on flat, `[T]@7` before it.
3. 38-60 FW then pit 3; P.
4. 62-88 R, FW at height 2; BR (RA, return 112).
5. 90-108 calm (CP 96).
6. 110-140 water pits 4 with runway, HP.
7. 142-170 two FW facing a flat, `X`@7 col 156.
8. 172-191 stairs, doghouse 182.

**5-2 CRATE ALLEY**
1. 0-16 calm.
2. 18-44 crate (stone) stacks heights 1-3, SQ on top.
3. 46-72 FW tubes as stepping stones over pit 5 (two 1-wide tubes).
4. 74-98 calm 86-98 (CP 92); BR at 80 (RB, return 112).
5. 100-132 crate maze two levels, H, R.
6. 134-160 `[?T?]@7`, FW, SQ.
7. 162-183 pit 4, doghouse 174.

**5-3 CRANE HOP**
1. 0-14 floor calm.
2. 16-40 PH chain.
3. 42-64 FW on a pillar firing across a PH ride.
4. 66-84 PF (or PV) three in a row.
5. 86-100 floor island (CP 86), `[T]@7`.
6. 102-132 LF between pillars, G.
7. 134-156 PV up to far crane, `X`@3, drop.
8. 158-167 doghouse 158.

**5-4 THE BOILER HOUSE**
1. 0-14 calm, `[T]@7`.
2. 16-44 paired W3 (opposite directions).
3. 46-70 PH over ember pit 8 with EPs.
4. 72-98 H R in a low corridor.
5. 100-132 W5 W5, gap to wait between; hidden carrots.
6. 136-151 arena: BOSS A tier 3, plug 147.

### World 6
**6-1 SNOWY NIGHT**
1. 0-18 calm.
2. 20-50 M over flat with one FW.
3. 52-76 pit 3, pit 4, P.
4. 78-92 BR (RC, return 116).
5. 94-110 calm (CP 96).
6. 112-146 FW on stairs, M, `[?T?]@7`.
7. 148-176 pit 5 with runway, `X`@7 col 170.
8. 180-191 doghouse 182.

**6-2 PINE FOREST**
1. 0-16 calm.
2. 18-44 thorn strips 2, stump platforms.
3. 46-70 H on stumps, SQ.
4. 72-98 calm 86-98 (CP 92), `[T]@7`.
5. 100-134 thorn field 14 wide crossed on log stones 2 wide, pits 2 between logs.
6. 136-160 R, HP, hidden-box stair to carrot ledge.
7. 162-183 doghouse 174.

**6-3 ICICLE LEDGES**
1. 0-14 floor calm.
2. 16-44 ledges 2 wide, gaps 3.
3. 46-70 G stream over ledges 3 wide, gaps 4 with 4-column runway ledges.
4. 72-84 PH.
5. 86-100 floor (CP 86), `[T]@7`.
6. 102-132 FW on pillar, HP, ledges rows 9,7,8.
7. 134-156 PV, `X`@3, PH.
8. 158-167 doghouse 158.

**6-4 THE COLD ATTIC**
1. 0-14 calm.
2. 16-40 thorns plus W3.
3. 42-66 BU walking in a low corridor, H; `[T]@7`.
4. 68-96 W5 over thorn bed with stone islands.
5. 98-136 EPs, W3 W3, hidden carrots.
6. 144-159 arena: BOSS A tier 4, plug 155.

### World 7
**7-1 SANDY SHORE**
1. 0-18 calm.
2. 20-46 R chain with HP.
3. 48-74 FW, SQ on dune stairs; BR (RD, return 120).
4. 76-94 pit 4, pit 5 with runways.
5. 96-112 calm (CP 100), `[T]@7`.
6. 114-150 H H shelf, FW, `X`@7.
7. 152-186 HP, SQ, pit 4.
8. 188-199 doghouse 190.

**7-2 CORAL DEEP** (swim)
1. 0-18 calm.
2. 20-44 F at two heights, coral thorns on floor.
3. 46-74 J pairs between tall coral, `[T]@7`.
4. 76-94 calm (CP 88).
5. 96-128 narrow S passage with thorn coral, F.
6. 130-158 floor pit 4 and pit 5, J above; carrot grotto.
7. 160-175 doghouse on deck, col 166.

**7-3 LONG PIER**
1. 0-14 floor calm.
2. 16-48 bridge row 9, LF, pits 3.
3. 50-80 R on bridge with LF; low pier with `X`@7.
4. 84-100 island (CP 92), `[T]@5`.
5. 102-136 bridge pieces 2-3 wide, gaps 3-4, G.
6. 138-170 LF triples, pit 5 with runway.
7. 172-183 doghouse 174.

**7-4 THE MIRROR HOUSE** (loop maze; CP none)
1. 0-14 calm, `[T]@7`.
2. 15-66 three lanes in a 32-column repeating pattern, H; gate G1 = col 56 requires LOW.
3. 68-77 W3, SQ.
4. 79-162 three lanes in a 32-column repeating pattern: gate G2 = col 120 requires MID, gate G3 = col 152 requires HIGH. Clue tiles (arrow carvings) precede each gate.
5. 164-174 ember pit 3, W5, EP.
6. 176-191 arena: BOSS A tier 4, plug 187.

### World 8
**8-1 FIRST RAINDROPS**
1. 0-16 calm.
2. 18-50 P R H mixes, pit 3.
3. 52-84 SQ, FW, pit 4.
4. 86-116 stairs and pit 5.
5. 118-134 calm (CP 120), `[T]@7`.
6. 136-180 HP run, `X`@7, FW pair.
7. 182-224 R, H, pits 4, 3, 4.
8. 226-239 stairs 8, doghouse 232.

**8-2 HOWLING HILL**
1. 0-16 calm.
2. 18-54 M with R.
3. 56-90 FW stairs; BR (RC, return 124).
4. 92-106 stone steps, R.
5. 108-122 calm (CP 108), `[T]@7`.
6. 124-164 pit 5, pit 5, runways, BU.
7. 166-200 M, FW, `X`@7.
8. 202-215 doghouse 206.

**8-3 AFTER THE FLOOD**
1. 0-14 calm.
2. 16-48 water pits, SQ pairs on pillars.
3. 50-82 PH PV chain, LF.
4. 84-96 H on a wide bridge.
5. 98-114 calm (CP 100), `[T]@7`.
6. 116-150 FW across lifts, `X`@3.
7. 152-188 SQ, H, pit 5.
8. 190-199 doghouse 192. First patch of blue sky tiles.

**8-4 THE WAY HOME** (three maps joined by burrows)
- **Map A, the dark house (192 cols):** four chambers, each closed by a full-height wall. Because scrolling is forward only, all mounds of a chamber sit within the 6 columns left of its wall, so they stay on screen (no soft lock). The right mound goes to the next chamber; a wrong one reloads the start of the same chamber. Clue: a carrot above the right mound.
  1. 0-10 calm `[T]@7`. 12-46 W3, embers; wall 47; BR 42, 45 (right: 45).
  2. 48-94 H, SQ, EP; wall 95; BR 89, 91, 93 (right: 89).
  3. 96-142 W5, W3, thorns; wall 143; BR 138, 141 (right: 138).
  4. 144-191 PH over embers; `X`@7 golden carrot; wall 186; single BR 184 to map B.
- **Map B, the flooded cellar (80 cols, swim):** 0-12 calm; 14-60 F, J, coral thorns; 62-79 BR 72 to map C.
- **Map C, the storm yard (64 cols):** 0-12 calm `[T]@7`, second `[T]@7` col 14; 18-32 ember pits 3, EPs; 34-39 calm; 40-55 arena: BOSS B, home bell col 53. Win: sky changes to PARK palette, Barry trots to the doghouse (col 58), then the existing ending screen ("GOOD GIRL, BARRY." and dedication unchanged).

## 10. Engineering notes

- Move to **mapper 2 (UxROM), 128 KB PRG, CHR-RAM** (or any mapper the web player and flash carts handle). CHR-RAM lets themes swap tiles.
- Level format suggestion: shared **column dictionary** (13 bytes per unique column) + one id (1-2 bytes) per level column. Random access stays trivial for collision.
- Object records need a 4th byte (parameter: platform type, wheel length, boss tier). Stage header: width, theme, time, flags (swim, castle), goal, checkpoint, burrow table, loop gates.
- Pit detection (`y >= 196` sets `falling`) must not trigger in swim stages or on legal low ledges; clear it on landing.
- Castle goal is the switch, not the doghouse.
- Prefer a Python validator in `gen_assets.py`: widths, name charset, checkpoint safety, object density, gap limits, loop-column equality.
- The existing PARK, RIVERSIDE and TEMPLE STREET maps may be raided for pieces, but must obey the introduction order above.

## 11. Priority tiers

**T1 must have:** all 32 stages playable in order; mapper and compression; continue; N1-N8; platforms PH and PV; enemies P R HP G H F J LF EP SQ M BU FW RK; BOSS A (at least pace, hop, dust) and BOSS B; both warp stages; 4-4 and 7-4 loops; 8-4 three maps; distinct themes by palette.

**T2 should have:** bonus rooms (all 4 layouts), tennis ball zoomies (place one in 2-3, 4-1, 6-2, 8-1), theme-specific tiles (snow, crates, coral, lanterns), separate underground/water/house/boss music, boss tiers 3-4, roly chain golden carrot.

**T3 cut first:** PF platform (use PV), cushion spring, wag post, rain effect, J homing (let it bob only).

If space runs short, cut in reverse order. Never cut stages by duplicating a map: two stages may share segments, but no two stages may be identical.

## 12. Acceptance checklist

Each item is pass/fail by code reading, map previews or an emulator run. All T1 items must pass; T2/T3 omissions are listed, not failed.

**Structure**
1. `sh build.sh` succeeds from a clean `build/`, and the ROM boots to the title in jsnes.
2. 32 stages exist, in order 1-1 to 8-4, with names and themes matching section 8; each name is <= 20 characters of A-Z, digits and space.
3. A preview PNG exists for every stage map (including 8-4 A, B, C), and no two are identical.
4. HUD and world card show the correct `W-S` for every stage.
5. Widths are <= 255 and within 16 columns of the table; timers match the table.

**Barry's rules**
6. Pit, ember, enemy hit while plain and time-out each call the balloons; there is no death state anywhere.
7. Bandana absorbs one hit; duck gives the purple bandana and bark; bark works in swim stages.
8. The cheat code works and gives the duck back after a rescue.
9. Balloon rescue works in a house stage, a swim stage, a treetop stage and a boss arena, and returns to a safe spot.
10. Game over offers continue at the current world and a new game.

**Difficulty and fairness**
11. No required gap or ledge exceeds the limits in section 3 (checked by validator or planner); worlds 1-2 need no run jump.
12. Every checkpoint and start satisfies the safety rule in section 8; checkpoints match the table within 8 columns.
13. No 16-column window has more than 4 enemy/hazard objects.
14. Each enemy and mechanic first appears in the stage listed, never earlier.
15. Every stage can be completed with plain Barry (no duck needed).
16. Every stage can be finished within its timer by a walking player, with at least 60 units spare (check with the planner bot or a manual run).

**Mechanics**
17. Each of N1-N8 behaves as in section 4.
18. Each enemy matches its stomp and bark columns in section 5.
19. Roly ball knocks out other enemies and can hurt Barry on rebound.
20. Platforms carry Barry without jitter or falling through.
21. All seven BOSS A fights end by plug and by 5 barks; BOSS B ends by bell and by 8 barks.
22. 1-2 warps reach 2, 3, 4; 4-2 reaches 5 and 6, 7, 8; stages are also finishable without warping.
23. 4-4 and 7-4: wrong lane loops with no visible redraw glitch; right lane advances; a clue exists before each gate.
24. 8-4: wrong mounds send back within the chamber; the right path reaches maps B, C, the boss and the ending.

**Variety and spirit**
25. Every world contains one underground/water/athletic variation as listed and ends in a house with a boss.
26. Every stage has a calm stretch of at least 10 columns; every world has at least one golden carrot.
27. No layout, name, character or art is copied from Mario.
28. Tone: no gore or death imagery; bosses nap or leave; the ending dedication is unchanged.

**Technical**
29. The `lag.js` profiler shows no sustained slowdown (under 1% lagged frames per stage in a playthrough sample).
30. No persistent sprite flicker or vanishing of Barry in normal play (8-per-line rule); screenshots of each theme are readable (Barry and enemies stand out from the sky).
31. Nothing was committed: `git status` shows only working-tree changes.
