# forge_gt ("SUPERFORGE GT") — audit-1

Independent verification of the finished implementation sprint against the
owner's request. Research only: no source was changed by this audit (the
falsification plants in section 5 were restored byte-for-byte and the tree was
proven identical afterwards).

**Aggregate verdict: FINDINGS — remediation required before this ships.**
The game is real, complete end to end and often good-looking; the handling
model and its tests are the strongest part. But five HIGH findings stand: a
player sees garbage sprites on every menu page after every race, the two
front-row rivals turn round at every start on every circuit, a START pressed in
the first 1.3 s after power-on leaves the menu text misplaced, the race fades in
with the floor at the wrong heading on four of six circuits, and one kit gate
(`make cleanroom`) is red on the tree as delivered.

---

## 1. What was audited

| | |
|---|---|
| Tree | `~/SuperForge/.claude/worktrees/showcase-build`, branch `claude/forge-gt`, uncommitted work on top of `93999d06` |
| ROM | `build/forge_gt.sfc`, md5 `99f7168b363b8b16a357bfacedde4a4a` (`make forge_gt` was a no-op on the tree as found: "Nothing to be done") |
| Date | 2026-11-12 |
| Emulator | the kit's lockstep `Machine` (`vendor/machine.py`) on the patched core; every wait in emulated frames |
| Not available | `build/` is git-ignored here, so there is no tracked binary; `make bare-check` cannot run on an uncommitted tree and was not run |

Commands run (all from the worktree, toolchain on `PATH`):

- `python3 -m pytest tests/<module> -q -p no:cacheprovider`, one module at a
  time, for the eleven modules in section 2.
- `make width-check`, `make time-check`, `make tick-check`, `make cleanroom`,
  `make register`, `make rail-registered`, `make microzero racer`.
- My own scripts (scratch, not in the repo), all under
  `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/`:
  `tour_menu.py`, `tour_race.py`, `rank_check.py`, `rank_start.py`,
  `rank_grid.py`, `start_uturn.py`, `path_stats.py`, `surf56.py`,
  `surf6_emu.py`, `results_oam.py`, `verify_misc.py`, `witness.py`,
  `sliver_shot.py`, `floor_pal.py`, `repro_car.sh`, `falsify.sh`.
- Tree-integrity snapshots: `git diff > before.patch`, `git status --porcelain`,
  and an md5 manifest of all 1,834 non-ignored files, taken before anything
  else and compared again after the falsification plants (section 5).

Two read-only reviewers read the 9,700 lines of new assembly for me (one the
race side, one the front end). Everything of theirs that I report as a finding
I either reproduced on the emulator myself or mark as "code reading, not
reproduced".

---

## 2. Test re-run

All eleven modules, run by me, one at a time. Verbatim summary lines:

```
tests/test_fgt_tools.py ...........                                      [100%]
============================== 11 passed in 1.63s ==============================
tests/test_forge_gt_frontend.py ...............                          [100%]
============================= 15 passed in 56.59s ==============================
tests/test_forge_gt_race_view.py .............                           [100%]
======================== 13 passed in 174.83s (0:02:54) ========================
tests/test_forge_gt_tuning.py ................                           [100%]
======================== 16 passed in 400.73s (0:06:40) ========================
tests/test_forge_gt_race_rules.py ..........                             [100%]
======================== 10 passed in 531.52s (0:08:51) ========================
tests/test_forge_gt_audio.py ...                                         [100%]
============================== 3 passed in 51.88s ==============================
tests/test_forge_gt_region.py ......                                     [100%]
============================== 6 passed in 28.07s ==============================
tests/test_fgt_cars_convert.py                                    16 passed in 6.41s
tests/test_fgt_sky_convert.py                                     30 passed in 6.20s
tests/test_fgt_tracks.py                                          44 passed in 39.63s
tests/test_fgt_ui_convert.py                                      20 passed in 4.84s
```

74 passed in the seven game modules, 110 in the four converter modules; no
failures, no skips, no warnings in any log. This matches the implementer's
counts. (Wall time was longer than the implementer's because my own emulator
sessions ran beside it.)

Gates, verbatim result lines:

```
make width-check      width_lint: 0 finding(s) across 287 file(s)                                   exit 0
make time-check       no_wallclock: 0 NEW finding(s) across 327 file(s); 0 grandfathered by the baseline   exit 0
make tick-check       tick_lint: 0 NEW finding(s) across 904 file(s); 352 held by the baseline      exit 0
make register         register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction   exit 0
make rail-registered  rail-registered OK: 43 rail(s) under game/ present at all 10 sites ...        exit 0
make cleanroom        cleanroom: FAIL — commercial / company name in committed text (above)         exit 2
                      cleanroom: swept 1419 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
```

**`make cleanroom` is RED on the tree as I found it** (finding 5). The one hit
is `docs/fgt/dx_paper_cuts_lead.md:31` — the implementer's own paper-cut note,
which quotes the word the gate had refused earlier. It was red before this
report existed; this report adds no hit (re-run after writing it: the same
single line).

Pinned kit ROMs after the shared-file edits:

```
make microzero racer  -> exit 0
008b19045c002c1026f87696e9350472  build/microzero.sfc
c6021c66b674d3a88c89db16f4708c26  build/racer.sfc
```

Both match the pins.

---

## 3. Per-criterion table

| # | criterion | verdict | evidence |
|---|---|---|---|
| 1 | A complete, playable racing game ROM in 65816 assembly: boot → title → menus → race → results → back | **partial** | Complete and playable end to end: my unpoked career run (`tour_race.py career`) booted, bought PICO 13 (10,000 → 3,500 cr), raced SUNDAY CUP 1 lights to flag (7,600 frames), finished 4th, was paid 400 (→ 3,900), best place stored, battery copy equal to the career block, back to EVENTS, into a second race. No Lua anywhere: `game/forge_gt/*.asm`, `engine/features/fgt_*/*.asm`, linked by ld65 (`Makefile` forge_gt recipe). Held back by findings 1, 2, 3, 4 — defects a player meets in the first race. |
| 2 | Art by separate roles, integrated | ✓ | Four art trees with their own sources, converters and tests (`art/fgt/{cars,tracks,sky,ui}`, `tools/fgt/{cars,tracks,sky,ui}_convert.py`, `tests/test_fgt_{cars,sky,tracks,ui}_convert.py`, 110 tests) plus `assets/fgt_audio/`; a paper-cut file per role (`docs/fgt/dx_paper_cuts_{audio,cars,sky,tracks,ui}.md`). `test_every_generated_blob_is_in_the_rom_where_the_allocator_put_it` (`tests/test_fgt_tools.py:55`) ties the converters' files to the ROM. I can see the role artefacts; I cannot establish how the work was actually divided. |
| 3 | Car models built in Blender (sources present, reproducible) and animated in the game | **✓ built / partial animated** | Sources are Blender Python scripts, not `.blend` files (`art/fgt/cars/car_models.py`, `carlib.py`, `render_car.py`). Reproduced: I re-rendered model 2, tier 3 with Blender 4.2.3 into scratch (23 s) and pixelated it — the result is byte-identical to the checked-in `art/fgt/cars/frames/car2_t3.png` (md5 `6ce6c06046daf2c5022df00bcedf2224`, 0 of 33,792 pixels differ). In the game the "animation" is the 33 view angles × 7 size tiers, a showroom turntable, and two palette tricks (wheel spokes swap, brake lamps light). There is no rendered wheel, suspension or body animation. Which view angle a rival shows in a race is tested by nothing (section 5, plant P4). |
| 4 | Light career racer: money earned by racing buys cars and parts; progress persists | **✓ with defects** | Prize by place, purchases, refusals, prerequisites, unlock on a podium, battery kept / tampered / virgin are all tested at the destination and pass; my unpoked run agrees. Defects: the garage holds four cars, there are eight models, and nothing can be sold, so four purchases close the dealer for the rest of the career with only a deny beep (finding 9). |
| 5 | Components really change how the car handles on the console | ✓ | The strongest part of the work. Ten car/part sets agree tick for tick with a model whose rows come from the catalogue source; outcome tests (sprint, HUD top speed, stopping distance, cornering, sector time) pass; my plant P1 (grip row read from the brake level) left the stock car green and turned `[pico+tyres]` red at tick 151 (section 5). Caveat: the model is a restatement of the kernel and shares its surface rule (finding 6). |
| 6 | Original work only | **partial** | Audio: all 28 samples regenerate byte-identical from `tools/fgt/gen_audio_samples.py` (my run, md5 list equal). Art: procedural Blender and code sources, no imported assets found. But `make cleanroom` is red (finding 5), and two of the four cup names in the event list are, to my knowledge, the names of the first two race series of the inspiration named in the request, as is the 10,000-credit starting purse (finding 15). I did not listen to the music and cannot vouch for melodies. |
| 7 | Steady frame rate on the hardware target; kit gates pass for the new code | **partial** | Frame rate: verified independently. My witness counts the emulator's own write counter on the NMI-arm byte (2 per on-time frame) — 0 late frames in 14,715 NTSC race frames (three events, one whole race) and 8,988 PAL race frames with the full grid in view; busiest frame 85 % NTSC, 91 % PAL. Gates: width, time, tick, register, rail-registered green and the two pinned ROMs reproduce; **cleanroom red**. VBlank overrun was not measured by anyone (finding 25). |
| 8 | The design record's claims are true | **partial** | Most numbers check out (section 6). Wrong or overstated: "no uninitialised read" (finding 8), "can only lose ground" (finding 16), the sprite-limit statement (finding 14), "every test asserts on what the hardware was given" and the test table's "garage" (finding 23), surfaces (finding 6). |

---

## 4. Independent observation of the game

Screenshots are in
`/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/shots/`
(256×224 PNGs; `raw_*` are the emulator's uncropped frames). Contact sheets I
looked at, each a full path:

- `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/sheet_menu1.png` … `sheet_menu5.png` — title, HOME, GARAGE, DEALER, TUNE SHOP, EVENTS, a rich career, a full garage
- `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/sheet_race1.png`, `sheet_race2.png` — SUNSET BAY: lights, start, mid-race
- `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/sheet_harbor1.png`, `sheet_harbor2.png` — NEON HARBOR, a slide
- `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/sheet_t1.png`, `sheet_t4.png`, `sheet_t3.png`, `sheet_t5.png`, `sheet_t0.png` — PINE RIDGE, SAKURA RING, RED MESA, GRAND CIRCUIT, SUNSET BAY with the top car; an off-road frame each
- `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/sheet_misc1.png`, `sheet_misc2.png` — pause, wrong way, SELECT, the finish, RESULTS
- `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/sheet_rank.png` — the start with the player parked
- `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/sheet_fadein.png` — the race's fade-in, brightened
- `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/sheet_results.png` — RESULTS and the four pages after it
- `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit1/sheet_early.png` — HOME after a late and an early START

What I saw.

**Title.** A red sports car on a wet road at sunset under a large chrome
"SUPERFORGE GT" logo; "PRESS START" blinks. Clean. My render is pixel-identical
to `docs/img/fgt_01_title.png`.

**Menus.** Consistent panel layout over three backdrops (garage, workshop,
pit building at dusk). The dealer and garage show the selected car turning on
a turntable; the eight cars are clearly different shapes and read well at this
size. Stat bars with green (gain) and red (loss) preview segments work as
described. Wrong or rough:

- The detail strip packs five text rows at 8-pixel pitch with no leading: the
  "PRICE / PWR / WT" and "ACC … HND" rows touch each other.
- Long names leave the list panel: "PORT + POLISH", "SPORT EXHAUST",
  "CLOSE GEARBOX", "CLUBMAN CUP n" end on the border; "RACE COILOVERS" and
  "WEIGHT STAGE n" run over it; **"SPORT SUSPENSION" wraps: "ON" appears at
  the far left of the next row, outside every panel** (text dump:
  `16 |                  SPORT SUSPENSI|` / `17 |ON`).
- SAVE on HOME prints "SAVED" on top of the detail line: with no car the line
  reads "NO CAR - VISIT THESAVEDER".
- A NEEDS line for RACE COILOVERS reads "SPORT SUSPENSIONHND" (no gap before
  the stat label).
- Buying a fifth car with 99,947,699 credits does nothing but beep; no text
  says why.
- TUNE SHOP opened with no car shows some parts in the "fitted" green.
- After an early START the whole text layer sits about 4 pixels high
  (`sheet_early.png`): "HOME" and the purse touch the top of their boxes and
  the list no longer lines up with its panel.

**Start lights.** Three gantries, red one at a time, then green; the six cars
on a staggered grid; place badge, lap, clock, speed and rev bar in a clean top
band; minimap with dots. On GRAND CIRCUIT the thin white minimap line is drawn
over a white grandstand in the sky and is hard to read.

**Fade-in (wrong).** For the fifteen frames of the race's fade-in the floor is
drawn at heading north whatever the grid heading is: on SUNSET BAY the road
runs across the screen as horizontal bands, no car is drawn, and the HUD reads
"/6  LAP  /2" with blanks. When the fade ends the picture snaps to the correct
view. The first fade frames also show stale tiles in the lower sky band.

**The start (wrong).** On every circuit the two front-row rivals turn through
180° when the lights go green, drive back down the grid, turn again and set
off about six seconds behind the other three (`sheet_rank.png`,
`sheet_t1.png` frame 300, `sheet_t4.png` frame 300, `sheet_t3.png` frame 300,
`sheet_harbor1.png` frame 260 — cars sideways across the road in each). With
the player parked on the grid at 0 km/h and all five rivals gone, the badge
reads 4TH.

**Mid-race, six circuits.** Each circuit has its own palette, sky and
furniture and they are easy to tell apart: palms and a sunset; pines and snow
peaks; a night harbour with cranes and a bridge; mesas and cacti; cherry
blossom and a torii; grandstands and balloons. The perspective floor is stable,
kerbs and painted arrows read well, the haze toward the horizon works, the
corner arrow appears before bends. I saw no garbage tiles on the floor or sky
in about 120 race frames. Rough: rivals bunch into the player's car and are
drawn overlapping it three and four deep for seconds at a time
(`sheet_t4.png` frames 700 and 1000, `sheet_t3.png` frames 700 to 1600); the
corner arrow is sometimes drawn on top of the moon; while cars are bunched the
badge jumps (4TH to 1ST within 2.4 s on SAKURA RING).

**Slide, smoke, off-road.** Small puffs at the rear wheels on wheelspin and
in a slide, dust on grass, a few spark pixels at a wall. The effects are tiny
(a few pixels) — present, not dramatic.

**Pause, wrong way, SELECT.** PAUSE banner centred; cars and clock frozen for
60 frames (state compared); the wheels' spoke colours keep swapping in CGRAM
while paused. SELECT put the car back on the line at rest.

**Finish.** FINISH banner, badge shows the place, the car coasts.

**RESULTS (wrong).** The page text is right ("YOU FINISHED 1ST / PRIZE 1500 /
TIME … / NEXT EVENT UNLOCKED"), but **28 sprites from the race are still on
the picture**, now showing menu background data as their tiles: a 96-pixel
strip of multicoloured garbage across the title bar, blocks over the purse and
the top of the list, and a vertical strip beside the list panel
(`sheet_results.png`). They stay — unchanged 300 frames later — and follow the
player to EVENTS, HOME, GARAGE and DEALER.

---

## 5. Test-surface audit

### 5.1 Module by module

**`tests/test_forge_gt_frontend.py` (15).** Reads destinations: title CHR, map
and CGRAM against the converter's files (`:87-107`), BG3 tilemap text, panel
map tiles decoded into bar segments (`:54-67`), the turntable slot against the
ROM frame for all 33 angles (`:187-208`), cartridge RAM. Sound. Gaps and
narrow names:

- No test opens the GARAGE page, switches car, or fills the garage; the
  design record's test table lists "garage" (finding 23). `:163` checks the
  save block, not the page.
- No test presses SAVE, opens TUNE SHOP without a car, or looks at OAM on any
  page reached after a race.
- `test_no_uninitialised_memory_is_read_from_power_on_to_the_first_corner`
  (`:131-142`) is 600 frames from the grid: 200 of lights and 6.7 s of
  racing, one car, one event, dealer and shop only with a car. It is a path
  test, and the design record states it as a property (finding 8).

**`tests/test_forge_gt_race_view.py` (13).** The best module: VRAM map against
the world file through forward / reverse / idle, screenshot pixels against a
model, OAM boxes against a pinhole projection, CGRAM against ROM paints. But:

- `test_the_floor_band_of_the_screenshot_is_the_world_seen_through_the_camera`
  (`:125-179`) takes its palette from **CGRAM as the machine holds it**
  (`:143`) and its camera from the **engine's own origin shadow**
  (`fgt_drive.py:281-292`). Two consequences, both shown by plants below: a
  wrong floor palette cannot fail it (and nothing else compares CGRAM 48..127
  with `fgt_floor_pals.bin`), and a camera that is not where the cars'
  projection assumes cannot fail it.
- `test_rivals_are_drawn_where_the_camera_projects_them_and_at_the_right_size`
  (`:264-314`) skips cars within 24 pixels of either screen edge (`:295`),
  outside 50..330 texels (`:292`) and near tier edges (`:300`); so sprites
  partly off the left edge (the X-bit-9 case) are never checked. It checks
  box position and size, **not which view angle is drawn**.
- `test_a_cars_slot_always_holds_the_rom_frame_its_sprites_claim`
  (`:337-367`) forgives any mismatch while *any* car's upload is pending
  (`:359-363`), not this car's; and it checks the slot against the frame the
  engine says it holds, not the frame the car's heading calls for.
- `test_nearer_cars_are_drawn_in_front` (`:317-334`) compares OAM order with
  OAM bottoms — both sides from OAM.
- `test_hud_text_badge_speed_and_rev_bar_show_the_race` (`:486-495`) checks
  the badge against `US_PLACE`, the engine's own answer. No test anywhere
  computes the running order independently (finding 7).

**`tests/test_forge_gt_tuning.py` (16) and `tests/fgt_model.py`.** The
tick-for-tick test asserts on work-RAM state (speed, heading, travel
direction), not on a hardware output region; the design record says every test
reads hardware output (finding 23). I judge it legitimate — kinematics have no
other surface, and the outcome tests read HUD sprites — but the model is a
restatement of the kernel: `fgt_model.py:64,82` carries the kernel's
`surface >= 2` rule, so the two agree on a behaviour the art bible contradicts
(finding 6). `test_the_mirror_is_not_vacuous` (`:130-157`) is a real
sensitivity control.

**`tests/test_forge_gt_race_rules.py` (10).** Banners, lap text, results text
and battery are read at the destination; the lap, wrong-way, pause, wall,
rescue and grass tests drive real state cycles. Gaps:

- `check_race` (`:115-153`) takes the finishing place from the engine and
  checks that the page and the purse agree with it. A wrong ranking passes.
- The results page is read as text only (`:137-146`): the garbage sprites of
  finding 1 are on screen while this test passes.
- Whole races are driven on event 0 only; the walled circuit, the longest
  event and the fastest cars are covered by the implementer's sweep, which is
  not a test.
- Nothing looks at what rivals do at the start (finding 2), at car-to-car
  contact, or at sand.

**`tests/test_forge_gt_audio.py` (3).** Reads S-DSP registers — the right
surface. Narrow: "music plays" accepts any voices sounding (`:58-77`), so
which of the nine songs plays where is untested; the module docstring lists a
"cues" check (`:13-14`) that does not exist; 39 of the 40 effects are
untested.

**`tests/test_forge_gt_region.py` (6) and `tests/fgt_region_probe.py`.** Real
seconds, both regions, forked. The overrun check (`:76-82`) runs with the five
rivals moved half a world away (`fgt_region_probe.py:50`), so it is not the
worst case its name suggests. My own PAL runs with the full grid found no late
frame (section 6), so the claim holds; the test is narrower than the claim.

**`tests/test_fgt_tools.py` (11).** Honest about being console-free. The blob
test is a true destination check on the ROM image. The table tests compare
generated tables with the module that generated them, restated; fine as a
regression pin, not independent.

**`tests/test_fgt_{cars,sky,tracks,ui}_convert.py` (110).** Converter tests
against the art sources; skimmed, not audited line by line.

### 5.2 Falsification

Each plant: one line changed, `make forge_gt`, the ROM md5 required to move,
pytest, the file restored from a saved copy (`cmp` clean), rebuilt, md5
required back at `99f7168b…`. Driver: `falsify.sh`; logs `falsify_P*.log`.

| plant | change | test(s) run | result |
|---|---|---|---|
| **P1** | `engine/features/fgt_race/fgt_race.asm:446` `GR_LV + 4` → `GR_LV + 6` (a car's grip row taken from its brake level) | `test_every_tick_follows_the_rows_the_cars_parts_select` `-k "pico or tyres"` | ROM `360cbace…`. `[pico]` and `[pico+engine]` PASSED (stock grip = brake = 3), **`[pico+tyres]` FAILED**: `tick 151: … the model gives {… 'VD': 49411}, the ROM {… 'VD': 49409}`. The test sees part selection. |
| **P2a** | `fgt_race.asm:1838` `sbc #FGT_PIVOT_LINE` → `sbc #(FGT_PIVOT_LINE + 6)` (floor drawn six lines off) | `test_the_floor_band_of_the_screenshot_is_the_world_seen_through_the_camera` | **FAILED** `[0]`: `only 1754/1863 floor pixels are the world's colour through this camera`. Red — but 94.1 % of pixels still matched a picture six scanlines out; the threshold is 97 %. The test is real and coarse. |
| **P2b** | `engine/features/fgt_floor/fgt_floor.asm:89` `fgt_floor_pals_bin, x` → `fgt_floor_pals_bin + 2, x` (every floor colour replaced by its neighbour) | all of `test_forge_gt_race_view.py` and `test_fgt_tools.py` | **24 passed.** A ROM whose floor is drawn in the wrong colours on every circuit passes every picture test. |
| **P2c** | `fgt_race.asm:1812` `lda #FGT_CAR_AHEAD_88` → `lda #(FGT_CAR_AHEAD_88 * 2)` (Mode 7 origin 18.7 texels behind where the cars' projection assumes: the floor slides under every car sprite) | all of `test_forge_gt_race_view.py` | **13 passed.** Nothing ties the sprite layer to the floor layer. |
| **P3** | `engine/features/fgt_cars/fgt_cars.asm:459` `lda #128` → `lda #136` (cars left of centre drawn 8 px right) | `test_rivals_are_drawn_where_the_camera_projects_them_and_at_the_right_size` | **FAILED**: `car 5: drawn at (106,120), the camera puts it at (97.1,120.2)`. |
| **P4** | `fgt_cars.asm:450` `lda a:CAR_H, x` → `lda z:US_CAM_H` (every car on the right half of the screen drawn from astern whatever its heading) | all of `test_forge_gt_race_view.py` | **13 passed.** The view angle a rival shows is untested. |

(My first P2c operand, `+ 24 * 256`, was refused by `no_literals` as a raw
address — the gate working as designed; the build failed and the file was
restored.)

Restoration proof, after the last plant:

```
MANIFEST IDENTICAL (1834 files)            # md5 of every non-ignored file, before vs after
git diff IDENTICAL to before.patch
git status IDENTICAL
99f7168b363b8b16a357bfacedde4a4a  build/forge_gt.sfc
```

The three tests the brief named are all capable of going red (P1, P2a, P3).
The holes are beside them (P2b, P2c, P4).

---

## 6. Claims check

`docs/fgt/design.md` unless noted.

| claim | verdict | how checked |
|---|---|---|
| §2.4 VRAM table, "32,768 of 32,768 words" | verified | `build/fgt/allocation_report.txt:494-500`: `[0000..4000) fgt_m7`, `[4000..6000) fgt_obj_chr`, `[6000..7000) fgt_sky_chr`, `[7000..7400) fgt_txt_chr`, `[7400..7C00) fgt_sky_map`, `[7C00..8000) fgt_txt_map`; "32768/32768 words used, 0 free" |
| §2.4 OAM 0..23 / 24..59 / 60..67; CGRAM ranges | verified | same report `:501-511` |
| §2 "All eight HDMA channels are in use in the race" | verified | report `:656-668` (bgm, tmi, m7ab, m7cd, three COLDATA planes, sky hofs) and the HDMAEN shadow written with all eight bits at `game/forge_gt/scenes/race.asm:102` |
| §2.4 "three tier-0 cars are 24 slivers … a fourth takes it to 32"; §8 "not observed in the scripted races" | **overstated** | The count leaves out the eight effect sprites (16 slivers) that sit on the same lines as the nearest cars. My scripted PAL run of CLUBMAN CUP 1 put 40 slivers on a line for 55 consecutive frames (frames 1887 on; OAM entries 24,25,28..31,34..37 and 60..67 on line 206). I saw no missing sprite part in the three frames I photographed. NTSC runs peaked at 32. (finding 14) |
| §5 "Frames that overran in a whole race (NTSC): 0" | verified, independently | The implementer's witness (`tools/fgt/play.py:164-227`) is sound in principle: `US_FRAMES` is incremented by the scene tick, the NMI hook runs only when the loop armed it (`scene_mgr.asm:372-407`), so a loop that misses a VBlank shows as a frame with no increment. Ways a late frame could go uncounted: the very first watched frame (`if prev_ticks and …` skips a zero), frames in phase 3 or under pause, and fade frames (the counter is 0). None of those is a racing frame. My own witness does not use the game's counter: the emulator's write count on the arm byte must rise by exactly 2 a frame. 0 exceptions in 6,723 frames (a whole SUNDAY CUP 1, won), 3,996 (GRAND FINAL start, top car, all parts) and 3,996 (CLUBMAN CUP 1). |
| §5 "Busiest frame … under 95 % (asserted); 89 % observed" | verified in range | mine: 225 of 262 lines (85 %), 210 (80 %), 222 (84 %); the implementer's sweep log shows up to 236 (90 %) |
| §5 "Typical frame, NTSC 40–70 %" | verified | my histograms: 96 % of frames between 40 % and 70 % |
| §5 race tick breakdown (profiling build) | not verified | needs the `FGT_PROFILE` build; not run |
| §5 PAL "0 overran, 7 s from the start; under 95 % of 312 lines" | verified, and beyond the test | the test measures with the rivals moved away; my PAL runs kept the full grid: 0 late frames in 3 × 2,996, busiest 284 of 312 (91 %) |
| §5 PAL ÷ NTSC distance within 1.5 %, heading within 3 %, lights 3.33 s | verified | `tests/test_forge_gt_region.py` passes; assertions read as stated |
| §5 "Uninitialised memory read … none" | **true for the path tested, wrong as stated** | HOME → TUNE SHOP before buying a car reads work RAM `$7E:131E-$1320`, which nothing has written (the emulator itself printed `[CPU] Uninitialized memory read: $00131E` / `$00131F`), and draws parts in the fitted colour from it (finding 8) |
| §5 "ROM tick-for-tick … exact, 10 car/part sets × ~390 ticks" | verified | ten parameters, 390-frame exercise, `checked > 330` asserted, and P1 |
| §5 VBlank "3,104 B … twelve transfers, 4,512 … against 5,952" | verified as arithmetic; the conclusion is not proven | report `:681` "VBLANK-DMA 3104 + 1408 arm/5952 B/frame (12 transfers)". The model omits CPU work in the hook (palette loop, per-transfer arming, text dirty scan, the 128-byte HDMA shadow copy). A reviewer's estimate puts the worst frame within about a scanline of the end of VBlank. Nobody has measured where the hook ends (finding 25). |
| §4 sixth tick in every fifth PAL frame; no edge input on the catch-up tick; events OR-ed | verified | `race.asm:126-142`; region tests; code read |
| §1.1 "Grass and sand halve grip and acceleration" | incomplete | so do surface codes 5 and 6, which the art bible defines as road (finding 6) |
| §1.1 Rescue "can only lose ground" | **wrong in one case** | throttle and brake held from the green light: after 90 ticks the car is moved 22 texels *forward* to the waypoint ahead of its grid slot, and again every 90 ticks (finding 16) |
| §1 counts: 8 cars, 6 circuits, 12 events, 20 parts in 9 kinds, 9 songs, 40 effects | verified | `tools/fgt/gen_game_data.py`; nine `.mml` files; 40 `===` entries in `sound-effects.txt` |
| §2.3 "two rows and two columns a frame … covers two race ticks at the highest top speed" | verified as arithmetic | top `VMAX` 6.23 texels a tick × 2 < 16 texels |
| §6 "Every test asserts on what the hardware was given … against a source the engine did not compute" | **overstated** | tuning and region tests read work-RAM state; the floor test reads CGRAM and the engine's camera shadow; place and results tests read the engine's place (section 5) |
| §6 test table: frontend "dealer, garage and tune shop" | **overstated** | no garage-page test exists |
| §7 "No art, sample or melody is taken from an existing game" | samples verified, the rest not verifiable by me | 28 samples regenerate byte-identical; I did not listen |
| §8 "two rescues among five rivals in three laps of NEON HARBOR"; "up to five frames" of stale tier | not verified | |
| README: "Twelve of the library's games" | not checked | the section has fifteen `###` entries; I did not establish how the count is meant |
| README: Blender models, 33 × 7, eight HDMA channels, parts tested on the console, PAL parity | verified | as above |
| README image `docs/img/fgt_01_title.png` | verified | pixel-identical (2×) to my own render from the audited ROM |
| `docs/capability_envelope.md:24` "All 40 games build to 524,288-byte ROMs" | **now false** | this sprint added a 4,194,304-byte game to the list below it without touching the sentence or the count (finding 23) |

---

## 7. Code review findings

Width discipline first, because the brief asks: **no width, stack-balance or
index-width defect was found** in any of the new files. Both reviewers
hand-checked push/pull byte balance on every path, A8 `tax`/`tay` use, labels
reached at two widths, `php`/`plp` and `sed`/`cld` pairing (decimal mode is
used only in two straight-line money routines; the CPU clears D on interrupt
entry). `make width-check` agrees (0 findings, 287 files). DMA byte counts are
re-armed before every transfer in the stream, car, text and screen uploaders;
no car frame crosses a 32 KB window (0 of 1,848 directory entries); long reads
carry the right bank; the hardware multiplier and divider are used from the
main thread only.

**NMI against the main thread.** `sm_nmi_hook` (`game/forge_gt/main.asm:205-226`)
runs only when the loop has armed it, and the loop arms it only inside
`sm_frame_sync` while waiting (`scene_mgr.asm:372-385`), so no `*_nmi` routine
can interrupt a main-thread computation and shared scratch is safe. On a late
frame the NMI takes the skip path and touches nothing. What each touches:

| NMI routine | reads / writes | main-thread users |
|---|---|---|
| `oam_nmi_dma` | OAM shadow, channel 1 | every OAM builder |
| `fgtt_nmi` | text dirty flags and buffer, channel 0 | `fgtt_puts` / `fgtt_putc` |
| `fgtp_nmi` | origin shadows, wanted pose; writes held pose and the two matrix pointers | `fgtr_camera`, race enter |
| `fgts_nmi` | staged row/column counts and buffers, channel 3 | `fgts_tick` |
| `fgtk_nmi` | sky scroll shadows | `fgtk_scroll` |
| `fgtc_nmi` | car speeds and controls, tick counter, the upload descriptor; CGRAM; channel 2 | `fgth_stage`, `fgtc_tick` |
| `menu::fgsh_nmi`, `menu::fgsc_bars_nmi` | turntable slot and palette, bar buffer | menu |

The one hole in that protocol is the kit's, not this rail's, and this rail is
the one that exposes it: `sm_nmi_core` saves D but never sets it
(`scene_mgr.asm:389-407`), and the audio driver's loader runs on the main
thread with D pointing at the PPU registers. See finding 3.

Findings from the code, with what I reproduced:

- **Stale OAM across scene switches** — `game/forge_gt/scenes/race.asm:117-120`
  (`exit:` is a bare `rts`), `engine/features/fgt_show/fgt_show.asm:67-81`
  (the menu parks entries 0..7 only), `main.asm:302` (`oam_park_all` once, at
  boot). Reproduced: finding 1. The mirror case — the previous race's car
  sprites during the next race's fade-in — follows from
  `fgt_cars.asm:103-119` and was not photographed.
- **Race enter clears the pose it just computed** — `race.asm:36` calls
  `fgtr_arm` (which sets `FGT_POSE_WANT`, `fgt_race.asm:1840-1844`), then
  `race.asm:87` calls `fgtp_arm`, which zeroes it
  (`engine/features/fgt_persp/fgt_persp.asm:50-51`), then `race.asm:88-90`
  sets pose 0. Reproduced: finding 4.
- **Every car starts with the same waypoint** — `fgt_race.asm:416-419`
  (`PATHN − 5` for all six) with the reach rule at `:1198-1282` and the aim
  at `:726-752`. Reproduced: finding 2.
- **Surface codes ≥ 2 all halve grip and pull** — `fgt_race.asm:916-919`,
  `:1017-1020` (`cpy #SURF_GRASS / bcc`); `forge_gt.inc` defines codes 0..4
  only. Reproduced: finding 6.
- **Place key and tie rule** — `fgt_race.asm:1554-1582`. Reproduced: finding 7.
- **Rescue tests throttle and low speed only** — `fgt_race.asm:1294-1304`;
  brake overrides throttle at `:1004-1006`. Reproduced: finding 16.
- **Race clock minutes unbounded, printed as one character** —
  `fgt_race.asm:1505-1515`, `fgt_hud.asm:382-386`, `menu.asm:1596-1600`.
  Reproduced on RESULTS: finding 17.
- **Tick counter runs under pause** — `fgt_race.asm:507` before the pause
  return at `:559-561`; consumed at `fgt_cars.asm:894-896`. Reproduced:
  finding 19.
- **TUNE SHOP with no car** — `menu.asm:1051-1090`: `shop_has` builds a slot
  offset from `SV_CAR = 255`. Reproduced: finding 8.
- **Dealer** — `menu.asm:982-1003`: full garage and "cannot afford" share one
  silent deny; `FGT_SELL_PERCENT` is emitted and never read. Reproduced:
  finding 9. `garage_ok` (`menu.asm:925-941`) changes the car in use without
  saving it.
- **B on RESULTS** — `menu.asm:254-272` with `mp_back` at `:1756` leaves for
  EVENTS without the `Tad_LoadSongIfChanged` that A takes at `:1654-1666`.
  Code reading; not checked by ear (finding 20).
- **Image upload length** — `engine/features/fgt_screen/fgt_screen.asm:84-92`
  sends `ES_V_FGT_SCR_CHR_WORDS * 2` = 28,672 bytes for every image; three of
  the four blobs are 20,480-byte claims (`build/fgt/engine_state_globals.inc:478-530`).
  It reads 8,192 bytes of whatever follows in ROM into VRAM the maps never
  reference. Harmless today (finding 21).
- **Text surface** — `engine/features/fgt_text/fgt_text.asm:77-96`: arming
  clears the shadow, not VRAM, and rows arrive eight a VBlank after the fade
  has begun. Seen as the stale tiles in the first fade frames (finding 22).
- **HUD patch cache initialised by accident** — `fgt_hud.asm:239-256`: the
  intended "none" value is overwritten and the cells start at 56, which
  happens not to be a valid patch id. Latent; code reading only.
- **Stat preview clamps differently from the purchase** — `menu.asm:1119-1157`
  against `:539-626`. Cosmetic; code reading only.
- **Save** — `engine/features/fgt_save/fgt_save.asm:31-72`: a 16-bit sum over
  bytes 4..63, one copy, magic constant. A torn write fails the sum on the
  next boot and the career is replaced; there is no second copy. Range of
  loaded values is not validated but every consumer I was shown is guarded.
- **Car-to-car push ignores walls** — `fgt_race.asm:1407-1476` moves both
  cars a texel a tick with no surface test; a car pushed two texels into a
  barrier can only be freed by the rescue. Code reading, not reproduced; it
  may be part of the rescues the design record reports on the walled circuit.
- **Wall test is destination-only** — `fgt_race.asm:1087-1090`: a diagonal
  step between two wall tiles touching at a corner passes. 26 such corners
  exist in the six worlds; none inspected breaches a circuit boundary.
  Axis-wise tunnelling is impossible (top speed under one tile a tick; the PAL
  extra tick is a separate collided step).
- **VBlank length** — worst-frame DMA is 3,104 bytes plus an estimated
  3,500–4,100 CPU cycles of hook work the allocator does not model, against
  about 37 lines. Estimated margin: under one scanline on a busy frame,
  negative on a frame that drains two rows and two columns after a rescue.
  **Not measured** (finding 25).

---

## 8. Deviations and gaps

### Against the request

- **"Animate them."** The models are rendered from 33 angles at 7 sizes and
  turn on a showroom turntable. Wheels "turn" by swapping two palette entries;
  brake lamps are a palette entry. No rendered wheel rotation, steering lock,
  body roll, pitch under braking or suspension travel exists. This is the
  thinnest reading of "animate".
- **"Components do affect how the car handles."** Delivered, and proven.
- **"Tune cars with money you earn racing."** Delivered. There is no selling,
  no paint choice for the player's car (the eight paint ramps are used by
  rivals only), no gear-ratio or setup adjustment — tuning is buying parts.
- **"Divide the work into artist roles."** The artefacts are there for five
  roles (section 3, criterion 2).
- **"Explore the music work."** Used for technique, by the audio README's own
  account. I did not listen to the result.
- **"The most incredible racing game ever made for the console."** It is not,
  and the design record does not claim it. See below.

### Short of a finished commercial-quality game (separately from defects)

- **Content.** Six circuits reused across twelve events; one race type; no
  time trial, no qualifying, no licence tests, no two-player mode, no replay,
  no options screen (sound, controls), no pause menu (pause cannot quit or
  restart a race), no ending or credits after the GRAND FINAL, no lap-time
  records, no rival names or standings between events.
- **Presentation.** One title image and three menu backdrops. No intro, no
  attract mode, no event or track preview, no podium scene; RESULTS is three
  lines of text. Menu pages repaint top to bottom over four frames on every
  cursor move. Effects are a few pixels.
- **Rivals.** They follow one line, do not defend, do not avoid the player or
  each other, pile through the player's car, and (finding 2) turn round at the
  start. There is no difficulty setting and no rubber-banding.
- **Feel and balance.** Balance was done by a script, as the record says. In
  the implementer's own all-events sweep the scripted driver, in a car of the
  event's class, finished last in seven of twelve events and took 120-second
  laps on the walled circuit. In my runs a stock cheapest car finished 4th in
  the first event and a mid-range car won it. Nobody has played
  it. Lap counting gives no feedback when it stops counting (finding 10).
- **Sound.** Two effect voices; the engine is a ladder of one-grain effects.
  Functional by measurement; unheard by this audit.
- **Car count on screen.** Six cars; four abreast at close range is at the
  sprite limit (finding 14).
- **Tests of the picture.** Stronger than most of this kit, with the three
  holes shown in section 5.

### Overstated in the design record

Listed in section 6: the uninitialised-read claim, the sprite-limit
statement, "every test asserts on hardware output … against a source the
engine did not compute", the "garage" in the test table, "can only lose
ground".

---

## 9. Findings

HIGH = wrong behaviour a player would hit, a false claim, or a test that
cannot fail (the brief's rubric); I also rate a red landing gate HIGH, because
it blocks. MEDIUM = real but contained. LOW = polish.

| # | sev | finding | evidence | action |
|---|---|---|---|---|
| 1 | **HIGH** | **Race sprites stay on screen as garbage on RESULTS and every menu page after any race.** `race::exit` parks nothing; the menu parks OAM 0..7 only. | `results_oam.py`: 28 sprites on the picture on RESULTS (OAM 8..36, e.g. `OAM 11 x 76 y 16 tile 486`), unchanged 300 frames later and on EVENTS, HOME, GARAGE, DEALER; `sheet_results.png`; also in my unpoked career run (`c_results.png`). `race.asm:117-120`, `fgt_show.asm:67-81`. The results test reads text only (`test_forge_gt_race_rules.py:137-146`). | fix (park all OAM on scene exit or menu enter); add an OAM assertion to the results test and a fade-in check for the second race |
| 2 | **HIGH** | **The two front-row rivals turn round at every start, on all six circuits**, and lose about six seconds. All six cars are given the same starting waypoint behind the grid; a car standing beyond its next waypoints steers back for them. | `start_uturn.py`: rivals 4 and 5 reach 179–180° off the grid heading on every circuit and take 464–607 frames to get 300 texels up the road against 168–218 for the other three. `rank_grid.py`: they finish last of the rivals. Visible in five contact sheets. `fgt_race.asm:416-419`, `:1198-1282`. | fix (seed each car's waypoint from its own grid position); add a test on rival heading over the first seconds |
| 3 | **HIGH** | **START in the first ~1.3 s after power-on leaves the menu's text layer about 4 px high** until the next blanked page reload. Most likely cause (code reading, not confirmed): an NMI taken while the audio loader has the direct page on the PPU registers; `sm_nmi_core` does not reset D, so its "clear the armed flag" lands on BG3's scroll register. If that is right, a dropped frame and one frame without HDMA come with it, and a song load at the flag could trigger the same thing (not observed in my runs). | `verify_misc.py early_start`: START at frames 5, 8, … 80 → the HOME picture differs from the reference by 4,092 pixels, bbox (16,12)-(240,184); frames 83 and 86 → 0. `sheet_early.png`. `scene_mgr.asm:389-407`. Every test waits 90 frames first (`tools/fgt/play.py:121`). | fix in the kit's NMI core (set D on entry) and re-test; add an early-START test |
| 4 | **HIGH** | **The race fades in with the floor at heading north and no cars** on the four circuits whose grid does not face north, then snaps. The first frames also show stale sky and text tiles. | `sheet_fadein.png` (frames 4–12 of the fade, brightness up to 148/255: the road runs across the screen). `race.asm:36,87-90`; `fgt_persp.asm:50-51`. | fix (arm the perspective before computing the pose; draw one frame of cars before the fade) |
| 5 | **HIGH** | **`make cleanroom` is red on the tree as delivered.** One hit, in the implementer's own note. Blocking for landing, one line to fix. | section 2; `docs/fgt/dx_paper_cuts_lead.md:31` | fix (reword the line) |
| 6 | MEDIUM | **Surface codes 5 (start line) and 6 (painted run-off) are driven as grass-grip**, against the art bible's "road". NEON HARBOR has 2,707 code-6 tiles, 1,068 of them within three tiles of the racing line. The Python model carries the same rule, so the tick-for-tick test agrees by construction. | `surf6_emu.py`: twelve ticks of throttle from rest give speed 57 on surface 0 and 28 on surface 6 — the same as grass. `fgt_race.asm:916-919,1017-1020`; `tests/fgt_model.py:64,82`; `docs/fgt/art_bible.md:237-247`. | fix (decide the rule, name codes 5 and 6 in `forge_gt.inc`, test it against the art bible, not the mirror) |
| 7 | MEDIUM | **The place badge is quantised to waypoints (about 48 texels) with ties counted against the player**, and nothing tests the running order independently. Parked last on the grid it reads 4TH; two to three car lengths ahead of two rivals it reads two places worse; in a pack it flips by three places. | `rank_start.py` (badge 4 from tick 216 with the player at 0 speed); `rank_check.py` (17 frames where badge and an arc-length order differ by more than nearby cars explain, e.g. badge 4 vs 2 with the player 23 and 47 texels ahead). `fgt_race.asm:1554-1582`. Finishing order itself is consistent. | fix (rank on distance along the line) or accept and say so; add an independent ranking test |
| 8 | MEDIUM | **TUNE SHOP with no car reads uninitialised work RAM and shows parts as fitted at random.** The design record states "no uninitialised read" as measured fact; its test never takes this path. | `verify_misc.py shop_nocar`: emulator prints `Uninitialized memory read: $00131E`; three of seven visible parts drawn in the fitted colour in a new career; writing `FF FF FF` there turns all of them. `menu.asm:1051-1090`. | fix (guard `shop_item`, or refuse the page without a car); widen the uninitialised-read test |
| 9 | MEDIUM | **The garage can fill for good.** Four slots, eight models, no selling (`FGT_SELL_PERCENT` is dead), and the refusal is a beep with no text. Four cheap cars lock out the cars the late events need. | `tour_menu.py`: with 99,947,699 credits and four cars, A on a fifth does nothing visible. `menu.asm:982-1003`. | fix (sell, or replace a slot with confirmation; say why a purchase is refused) |
| 10 | MEDIUM | **Laps silently stop counting after a cut.** GRAND CIRCUIT's drivable pit lane is out of reach of every waypoint; any cut that skips more than three waypoints does the same. No banner, the badge drops to 6TH, and only SELECT recovers. | `verify_misc.py pitlane`: 699 ticks up the lane, engine waypoint frozen at 275, lap 0, while the nearest waypoint is 20; still frozen 15 s later. `fgt_race.asm:1198-1282`. | fix (a "missed checkpoint" banner; widen the look-ahead or cover the lane) |
| 11 | MEDIUM | **No test compares the floor palette at its destination**; the composited floor test takes its palette from CGRAM. A ROM with every floor colour wrong passes all 24 picture and tool tests (plant P2b). The shipped ROM is correct — I compared CGRAM 48..127 and the Mode 7 CHR with the files on all six circuits (`floor_pal.py`: all True). | section 5.2 | fix (add the destination test) |
| 12 | MEDIUM | **Nothing ties the sprite layer to the floor layer.** With the Mode 7 origin 18.7 texels from where the cars' projection assumes, all 13 picture tests pass (plant P2c). | section 5.2; `tests/fgt_drive.py:281-292` | fix (assert the floor texel under the player's car is its world position) |
| 13 | MEDIUM | **The view angle a rival is drawn at is untested.** With half the screen's cars drawn from astern whatever their heading, all 13 picture tests pass (plant P4). | section 5.2 | fix (assert the slot's angle against heading minus camera heading and bearing) |
| 14 | MEDIUM | **The 34-sliver line limit is exceeded in a scripted race**, because the eight effect sprites share lines with the nearest cars; the design record's count omits them and says the limit was not observed. | `witness.py` under PAL, CLUBMAN CUP 1: 40 slivers on a line for 55 frames; `sliver_shot.py` names the entries. No missing sprite part seen in three frames. | fix the statement; measure with effects; consider dropping effects first |
| 15 | MEDIUM | **Two cup names, and the 10,000-credit starting purse, coincide with the inspiration named in the request** (to my knowledge its first two race series carry these names). The name tripwire does not know them. | `tools/fgt/gen_game_data.py` `EVENTS`, `START_CREDITS`; EVENTS page text | fix (rename the cups; owner to confirm my recollection) |
| 16 | LOW | Throttle and brake held together trip the "stuck" rescue: from the green light the car is moved 22 texels forward after 90 ticks and again every 90. "Can only lose ground" is not true here. | `verify_misc.py by`: (572,1990) → (560,1968) at tick 89, `EV_RESCUE` again at 179. `fgt_race.asm:1294-1304` | fix (do not count a braking car as stuck) |
| 17 | LOW | A race of ten minutes or more prints ":" for the minutes on RESULTS (and, by the code, on the HUD). Reachable by a slow car in the six-lap final. | `verify_misc.py clock`: `TIME   :'00"86` | fix (two digits or a cap) |
| 18 | LOW | Menu text leaves its panels: "SPORT SUSPENSION" wraps to the next row at the screen's left edge; 13- and 14-character names sit on or over the border; "SAVED" overwrites the detail line; a NEEDS name abuts "HND"; the detail rows touch. | `shots/menu_text.log`; `sheet_menu2.png`, `sheet_menu3.png`. `menu.asm:858`, `:1098-1101` | fix |
| 19 | LOW | Wheel spokes keep animating while paused. | `verify_misc.py pause`: both colour pairs seen over 40 paused frames. `fgt_race.asm:507` | fix |
| 20 | LOW | B on RESULTS skips the music change that A makes. Code reading; not heard. | `menu.asm:254-272`, `:1654-1666`, `:1756` | fix |
| 21 | LOW | Every menu image upload reads 8,192 bytes past three of the four image blobs. Harmless today; about 47 extra blanked scanlines a load. | `fgt_screen.asm:84-92`; claim sizes 20,480 against 28,672 sent | fix (send the claim's size) |
| 22 | LOW | The text map is not cleared in VRAM when a scene arms it; the first fade frames show the previous scene's cells. | `sheet_fadein.png` frame 4; `fgt_text.asm:77-96` | fix or accept |
| 23 | LOW | Documentation: `docs/capability_envelope.md:24` still says all games are 524,288-byte ROMs and counts 40; the design record's §6 overstates what the tests read and lists a garage test that does not exist; the audio module's docstring lists a cue test that does not exist; "10 s of racing" is 6.7 s. | section 6 | fix |
| 24 | LOW | Choosing a car in the GARAGE is not saved until the next purchase or result; a torn battery write loses the whole career (one copy). | `menu.asm:925-941`; `fgt_save.asm:31-72` | fix the first; accept or defer the second |
| 25 | LOW (unmeasured) | Whether VBlank work can run past the end of VBlank is not known. The allocator's byte model passes; the CPU work it omits brings the estimate to within a scanline on busy frames. The harness I had cannot read the beam at the hook's exit. | section 7 | defer: measure the hook's last scanline in a pack and in the frames after a rescue |
| 26 | LOW (not reproduced) | Car-to-car push can move a car into a barrier, where only the rescue frees it. | `fgt_race.asm:1407-1476`; code reading | defer: reproduce, then fix |
| 27 | LOW | The PAL overrun test measures with the rivals moved away. The claim holds with the full grid (my runs); the test is narrower than its name. | `tests/fgt_region_probe.py:50` | fix (keep the grid) |
| 28 | LOW | Coverage that does not exist: whole races beyond event 0, the walled circuit's rules, car contact, sand, the GARAGE and SAVE pages, which song plays where, 39 of 40 effects, sprites at the screen's left edge. | section 5.1 | defer, in that order of value |
| 29 | LOW | Polish seen in play: rivals drawn three and four deep through the player's car; the corner arrow over the moon; the minimap unreadable over GRAND CIRCUIT's grandstand; the HUD blank during the fade. | section 4 | accept or defer |

Not verified, and not inferred as passing: the profiling breakdown, the two
measured statements in §8 of the design record, the music by ear, the
converter tests line by line, real hardware, `make bare-check`.
