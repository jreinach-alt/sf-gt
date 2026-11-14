# SUPERFORGE GT — the baked-lines rollout: implementation record

Branch `claude/fgt-baked-lines`, from the spike's `0591f2ce`. Not pushed, not
merged. The spike and its plan: `docs/fgt/baked_lines_spike.md` (§5 is this
work's brief). The system as it now stands: `docs/fgt/design.md` §1.2; the
measurements §5; the tests §6; the limits §8.

**After audit-1 (remediation-1):** the kernel's rejoin, follow, pass and
yield rules, the pass and start tests and the measurements named below have
changed — `docs/audit/forge_gt-lines-remediation-1.md` is the record of what
changed and the numbers on the remediated build; where this record and that
one differ, that one is current. Corrected in place here: §6's "worst single
tick" (a stale profiling stamp, audit-1 A1-10); §8's "no rival-rival contact
in every watch" (counted with frame-end box overlaps, which cannot see a
contact: audit-1 A1-3).

Every number here was measured on the cycle-accurate emulator (Mesen2
lockstep core) from a frozen copy of the build named with it (`--frozen
DIR`: the ROM, `build/assets/fgt` as `assets/`, the generated `.inc`s and
`symbol_map.json`), each process with its own `SF_MESEN_HOME`. Scratch:
`/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/lines_rollout/`
(`logs/`, `suite/`, `frozen/`).

## 1. What was asked

The owner (binding): rivals follow predefined lines with fixed speeds; "A
car knocked off course needs to continue to accelerate forward and nudge its
way back into its line, it shouldn't make hard unnatural turns … pre-built
maneuvers it can choose from to get back on course." "Same thing for passing
other cars … pre-baked options for passing on turns or straightaways that the
cars can use to pass each other when needed." Round 3, standing: "Have the
slower, less tuned cars take wider, unoptimized turns, while the faster cars
hold the inside and make it harder for the player to pass." The 4 MB
cartridge kept ("Proceed with option 1, let's try to pack this in"); no
per-tick work beyond the spike's kernel without costing it; every frame
under 95 %.

## 2. What changed

| where | what |
|---|---|
| `tools/fgt/lines_bake.py` | every circuit (`BAKED = 0..5`). The compact format: per station one chord heading (`centre`, :309) and a checkpoint every 16 stations — the kernel's centre is the checkpoint plus 16 texels along each chord after it (`fgt_sin`'s 8.8 forward unit is the 12.4 step), the right of travel the tangent between two chords (:138–149); three lines (INSIDE, MIDDLE, WIDE, :98) instead of four, each clipped to the FLOOR's room (`floor_room`, :237: the road's half width less 11, and never within 8 texels of the floor's own first grass / sand / wall texel, smoothed); two LANES (:109, constant ±11 texels: the grid's columns less a texel); the offsets put on the kernel's own centre; speeds for the five; a passing window for every PAIR of lines (:470–480); a waypoint → station table (WS) instead of the spike's station → waypoint (STWP) and waypoint → station (WPST); the grid's slots on their lanes. `check_surface` (:389) checks the kernel's own interpolation, 16 points a station, ±6 texels, with patch tiles as grass |
| `Makefile` (FGT_LINES) | two blobs (`fgt_lines_st.bin`, `fgt_lines_cell.bin`) and the `.inc`; the bake now depends on the floors (`$(FGT_TRACKS)`) and `gen_tables.py` (fgt_sin) |
| `engine/features/fgt_tracks/feature.toml` | claims `fgt_lines_st` (24,576 B) and `fgt_lines_cell` (17,408 B) for the spike's `fgt_lines` (14,336) |
| `engine/features/fgt_race/fgt_lines.asm` | the kernel for every circuit. `fgtl_trk` / `fgtl_grid` (:156, :171): per circuit its sections and its grid; `fgtl_arm` (:349) copies them to US_LNB and puts every rival on its slot's lane; `fgtl_hpair` / `fgtl_tan` / `fgtl_norm` / `fgtl_chord` / `fgtl_cp` / `fgtl_next` (:423–578): the centre and the right of travel from H and the checkpoints; `fgtl_station` (:579, a walk of ≤ 15 chords: setup and rescue only), `fgtl_reline` (:637, a change of line), `fgtl_step` (:674, once a station; the tangent at i carried from the station before in CF_TAN); `fgtl_wp` (:992) from WS; `fgtl_tick` (:1077): on its line a car runs the pass / follow rules on its turn even while a contact holds it (:1304 `@online`: a push along the road leaves it on its line, and the spike's hold kept two cars in contact ramming on); `fgtl_clear` / `fgtl_clearm` (:1938, :1945); `fgtl_window` (:1994, a PAIR's window); `fgtl_pnear` (:2016); `fgtl_seek` (:2050, who is in the way, and follow it); `fgtl_pass` (:2238): the start maneuver on a lane (:2250–2330), the pass on whichever other line stays apart from the slower car's longest, the merge's yield (PS_MERGE) following whoever is ahead too (:2453). `fgtl_here` (:2127: another car's pace at this car's place, the pass rule's "quicker"); `fgtl_form` (:2182: the start keeps the grid's order); the slower car lets a quicker one in at the start (`@letin`, :2433). Removed: `US_BAKED` and its switch, `fgtl_m16` (unused), STWP / WPST |
| `engine/features/fgt_race/fgt_race.asm` | removed: `fgtr_line`, `fgtr_lmul`, `fgtr_amul`, `fgtr_geo`, the line-work budget (`US_LINEB`), the arm's lanes and lines, the countdown's geometry fill. `fgtr_car` (:717): every rival `jmp fgtl_car` (:745); `fgtr_ai` (:909) only drives the player's car home after the flag (at the centre line, as it did: its line offset was nought) with `fgtr_smul` |
| `game/forge_gt/forge_gt.inc` | car fields: CF_LANE / LINE / LWP / LDX / LDY out; CF_PX0 / PY0 / PX1 / PY1 (the centre at this station and the next), CF_TAN in (62 fields); FGT_GEO_* out |
| `game/forge_gt/state.toml` | out: `lgeo` (2,560 B), `lgeoi`, `lineb`, `baked`; in: `lnb` (34 B); `cars` 372 words (as the spike's) |
| `game/forge_gt/main.asm` | the two blobs' claim sites (`blob_order.py --write`) |
| `tools/fgt/gen_game_data.py` | the twelve fields redesigned (§4); eleven drivers added (steps between the nine: `RACER` … `SHARP`); `AI_LINE_BY_CAR`, `AI_LANE`, `AI_MARGIN`, `AI_TURN`, `AI_CUT*`, `fgt_line_tab` out |
| `tools/fgt/lines_model.py` | the kernel's geometry repeated from the blobs' bytes (`Track.point`: the centre walk, the tangent, a line's point, an offset off it) and the pace model per circuit (`predict`) |
| `tools/fgt/field_design.py` (new) | `--design --keep-leaders` reproduces the tree's fields (§4); replaces `field_estimate.py` (deleted): no EVENT_BIAS / PLAYER_BIAS / LEADER_BIAS. The rivals' laps come from `lines_model` (exact for clear road); the one measured input is the stock car's clean laps for each driver (`field_design_laps.json`, with the ROM and command it was measured with), so `--design` does not depend on the fields in the tree (audit-8 A8-3 c). `--adjust` places each leader in RACE time between the bracket's quickest race and the sweep's (§4) |
| `tools/fgt/field_sweep.py` | the bracket drivers (`DRIVERS`: sweep, late, late3, brake, noline — audit-7 / -8's knobs folded in), `--driver`, `--solo` (the rivals parked away: a driver's clean laps), every rival's flag against the stock car's (`flag` line), `park_rivals` for followers, the parked run's eased count (`eased`) |
| `tools/fgt/frame_scan.py` | `--setup`: the race's first forty frames from the menu's A |
| `tools/fgt/lines_watch.py`, `rival_cost.py`, `play.py` | the new format and fields; the knock now on rival 1 (the WIDE line: the car a player catches) |
| `tests/fgt_drive.py` | `rivals_away` for followers (it moved CF_X, which a follower overwrites every tick from its station) |

## 3. ROM: the format, the reclaim, what is free

**The cartridge stays 4 MB LoROM** (`vendor/rom/lorom_4m.cfg` unchanged; the
image is 4,194,304 B).

**What was actually free.** The spike reported "4.4 KB of the ROM left" from
`build/fgt/allocation_report.txt`'s `ROM used/capacity` line. That line
counts only the windows the allocator has MATERIALISED (it grows its list as
claims need windows, `allocator/allocate.py` `place_rom`); the linker config
links windows 1–125, and on the spike's build windows 123, 124 and 125 were
empty and linkable — every byte $00 in the image (checked:
`python3 -c` over `build/forge_gt.sfc`, windows 123–127 all zero), so the
true free space was 4,356 + 3 × 32,768 = **102,660 B** (116,996 without the
spike's claim). Windows 126 and 127 (64 KB) exist in the image but carry no
segment (reachable only at $FE/$FF); using them would change the linker
config and the allocator's model, and is not done. Free space is computed
here from the report's placements against the cfg's window count (scratch
`holes.py`); a paper cut asks the report to print it.

**The format** (`tools/fgt/lines_bake.py` → two blobs), six circuits, 4,258
stations:

| section | per | bytes |
|---|---|---|
| H (chord headings, padded) | station | 4,276 |
| D (three lines' offsets, padded) | line × station | 12,810 |
| lanes (two constant offsets, shared) | — | 1,684 |
| WS (waypoint → station) | waypoint (1,418) | 2,836 |
| checkpoints | 16 stations | 1,076 |
| maneuver curves and runs | — | 768 |
| V (speed codes: three lines, two lanes) | cell | 10,645 |
| P (passing windows: three pairs) | cell | 6,387 |
| **total** | | **40,482** (23,450 + 17,032; claims 24,576 + 17,408) |

Against the spike's format for six circuits (~64 KB by its own estimate,
13,946 B for GRAND CIRCUIT alone) and its §5 target of ~34 KB: the target's
format (a heading byte and checkpoints for the centre, three lines with a
passing byte per pair, STWP derived from WPST) is what was built, at 34,108 B
(29,876 + 4,232 without the lanes); the lanes the start maneuver needed
(their offsets and their own speed profiles) are the other 6,374.

**The reclaim, reader by reader.**

- *The path blob* (`fgt_paths`, 15,360 B): still needed, not reclaimed. Its
  readers in the ROM: `fgtr_track` (the player's waypoint and laps),
  `fgtr_rescue` / `fgtr_rescue_now` (where a rescue puts a car, and its
  heading), `fgtr_rules` (WRONG WAY: the player's heading against the
  line's), `fgtr_prog` (the place badge's distance past a waypoint),
  `fgth_arrow` (the corner arrow), `fgtr_ai` (the player's car driving home
  after the flag), the minimap is drawn from it at build time; in the tools
  and tests `play.load_path` (field_sweep's and the bracket's drivers,
  frame_scan, lines_watch, rival_cost, badge_late, vblank_probe, and the
  race_rules / race_view / tuning / audio / lines tests). Only the rivals
  stopped reading it.
- *The two spare sky slots* (16 KB in `fgt_sky_chr`): not needed (windows
  124–125 hold the rollout with room to spare); not touched.
- *Windows 126–127*: not linkable (above); not used.

**Free at the end:** 75,012 B in linkable windows (9,296 in window 123, all of 124 and 125, and a few hundred bytes in the windows below; scratch `holes.py` over `build/fgt/allocation_report.txt`), plus 1,502 B of slack inside the two lines claims. The allocator's own report line says "9476 free" (it counts only the windows it has materialised: paper cut). Under the owner's mid-task approval to move to the next ROM size if the lines did not fit cleanly: they fit with no repacking, no runtime cost and no hack, so the cartridge stays 4 MB LoROM, FastROM, battery RAM and every address as it was.

## 4. The twelve fields

**How they were made** (`tools/fgt/field_design.py`, design §1.2 "The field"):

1. The one measured input: the stock class car's clean laps for the sweep's
   driver and each driver of the bracket (`brake`, `late`, `late3`), alone
   on each circuit — `field_sweep.py E --solo --laps --driver D`, parsed
   with `--parse` into `tools/fgt/field_design_laps.json` (it records the
   ROM it was measured on). Nothing in it depends on the fields.
2. `--design`: cars 1 → 4 from the rivals' exact laps (`lines_model.py`
   over the build's own blobs and tables) at 10.5 / 8 / 5.5 / 3 % slower than
   the sweep's driver, each at least 1.5 % slower than the car ahead, none
   over 97 % of the stock car's top speed, three cars or tunes and four
   drivers at least; a first leader aimed between the bracket's best clean
   laps and the sweep's.
3. `--adjust RACE_LOGS`: each leader moved in RACE time, between the
   bracket's quickest race and the sweep's driver's race (0.3 s each side),
   from whole races on the emulator (`field_sweep.py E --laps --driver D`).
   Five rounds before the kernel's last changes, then GRAND FINAL three
   more (its traffic changed with each kernel change): SHARP → RACER →
   SMOOTH → TIDY. (The commit message of `68909664` names the first two
   steps wrongly, "SHARP -> TIDY -> SMOOTH"; the catalogue and this list
   are right.)
4. `--design --keep-leaders`: cars 1 → 4 again, against the leaders as
   they stand. This is a fixed point and the tree is it:
   `test_fgt_tools.py::test_every_field_is_the_designers_own`. (Before this
   step, seven fields' cars 1 → 4 had been designed against earlier leaders
   and were not reproducible from the tools.)

No correction table remains (EVENT_BIAS, PLAYER_BIAS, LEADER_BIAS went
with `field_estimate.py`).

**What the final build does with them** (whole races, NTSC; events 0–10
from the frozen build `f14`, GRAND FINAL from `f15`, which differs from
`f14` only in GRAND FINAL's leader and car 1 — the kernel and every other
field are byte-identical; scratch `logs/f14_*`, `logs/f15_*`):

| event (circuit) | field, back → pole (driver) | parked flying laps, back → pole (s) | stock car, sweep's driver: place, leader ahead at its flag | best of the bracket | pack driver (never pulls out) |
|---|---|---|---|---|---|
| ROOKIE CUP 1 (SUNSET BAY) | LEARNER, CLUBMAN, BRAKER, HOTSHOT, ROLLER | 60.20, 59.20, 57.33, 56.07, 55.00 | 2nd, 112.7 s, leader +0.53 s | 2nd late3, 112.2 s, leader +0.02 s | 3rd, 114.9 s, leader +0.92 s |
| ROOKIE CUP 2 (PINE RIDGE) | LEARNER, KEEN, VETERAN, BRAKER, LEARNER | 83.07, 78.00, 75.87, 74.47, 72.40 | 2nd, 147.8 s, leader +0.93 s | 2nd brake, 147.9 s, leader +0.65 s | 2nd, 148.4 s, leader +1.05 s |
| ROOKIE CUP 3 (SAKURA RING) | CHARGER, TOURER, KEEN, HOTSHOT, NOVICE | 52.20, 51.20, 50.33, 49.40, 46.93 | 2nd, 143.2 s, leader +0.32 s | **1st** late, 142.4 s, by 0.37 s | 2nd, 144.9 s, leader +1.00 s |
| STREET CUP 1 (NEON HARBOR) | KEEN, HOTSHOT, BRAKER, HOTSHOT, SPRINTER | 83.47, 81.33, 78.80, 77.33, 74.33 | 2nd, 226.2 s, leader +0.52 s | **1st** late, 221.7 s, by 3.57 s | **1st**, 225.5 s, by 0.85 s |
| STREET CUP 2 (RED MESA) | ROLLER, VETERAN, KEEN, STEADY, TOURER | 45.73, 44.73, 43.60, 42.60, 41.53 | 2nd, 128.0 s, leader +0.95 s | 2nd brake, 127.9 s, leader +0.77 s | 2nd, 127.3 s, leader +0.85 s |
| STREET CUP 3 (GRAND CIRCUIT) | KEEN, HOTSHOT, BRAKER, HOTSHOT, RACER | 82.13, 80.13, 77.73, 76.33, 72.80 | 2nd, 221.9 s, leader +1.12 s, 1 % off | 2nd late3, 224.4 s, leader +1.55 s, 2 % off | 2nd, 222.1 s, leader +0.92 s |
| PRO TROPHY 1 (SUNSET BAY) | TIDY, ACE, STEADY, KEEN, CRUISER | 47.00, 45.73, 44.73, 43.73, 42.87 | 2nd, 175.1 s, leader +1.33 s, 1 % off | **1st** late3, 171.7 s, by 1.43 s, 1 % off | 2nd, 174.6 s, leader +0.22 s |
| PRO TROPHY 2 (SAKURA RING) | SPRINTER, NOVICE, PILOT, HOTSHOT, BRAKER | 40.27, 39.67, 39.00, 38.20, 36.40 | 2nd, 148.6 s, leader +0.93 s | **1st** late3, 147.4 s, by 0.15 s, 1 % off | 2nd, 148.8 s, leader +0.88 s |
| PRO TROPHY 3 (NEON HARBOR) | ACE, CRUISER, HOTSHOT, CRUISER, KEEN | 72.27, 71.07, 68.87, 67.67, 61.93 | 2nd, 252.5 s, leader +1.15 s | **1st** late3, 248.6 s, by 0.97 s | 2nd, 251.9 s, leader +1.13 s |
| WORLD GP 1 (RED MESA) | ACE, CRUISER, SMOOTH, HOTSHOT, VETERAN | 40.07, 39.07, 38.33, 37.53, 36.40 | 2nd, 185.1 s, leader +0.82 s | 2nd late, 186.5 s, leader +0.48 s, 2 % off | 2nd, 184.8 s, leader +0.73 s |
| WORLD GP 2 (PINE RIDGE) | ACE, HOTSHOT, BRAKER, HOTSHOT, CRUISER | 57.93, 56.33, 55.07, 53.73, 52.07 | 2nd, 263.3 s, leader +0.68 s | 2nd brake, 263.5 s, leader +1.13 s, 1 % off | 2nd, 264.6 s, leader +0.72 s |
| GRAND FINAL (GRAND CIRCUIT) | KEEN, HOTSHOT, BRAKER, HOTSHOT, TIDY | 69.00, 67.47, 65.20, 64.20, 60.07 | 2nd, 363.5 s, leader +0.65 s, 1 % off | **1st** brake, 359.3 s, by 3.23 s | 2nd, 363.6 s, leader +0.58 s |

Against the brief:

| aim | outcome |
|---|---|
| the stock car 2nd with the sweep's driver | **met**, all twelve |
| the leader 1.5–3 s ahead (aim) | **not met**: 0.3–1.3 s. The catch-up eases a leader 8+ waypoints ahead of the player, so a leader's lead over a slower player settles near a second whatever its pace; a larger lead needs a leader quicker than a better driver can beat, which the next aim forbids. Trading the two is the owner's call |
| a better driver can win every event, including GRAND CIRCUIT | **partly**: a bracket driver wins six — ROOKIE CUP 3, STREET CUP 1, PRO TROPHY 1, 2, 3 and the GRAND FINAL (GRAND CIRCUIT, by 3.2 s). On the other six the bracket's best race is 0.02–1.6 s behind the leader; on STREET CUP 3 (also GRAND CIRCUIT) no bracket driver is quicker than the sweep's even alone (`field_design_laps.json`), so there is no window at all. The bracket's drivers are better than the sweep's by 0.15–3 % a lap: a person who is clearly better will find more (paper cut "the bracket's better drivers") |
| the worse driver is not left with an event out of reach | **met** as far as measured: the pack driver (never pulls out to pass, so it barges) is on the podium in all twelve. The bracket's `late` driver, which goes off the road on some circuits (up to 12 % of a race), finishes 4th or 5th on three — a driver who makes mistakes loses places, as it should |
| ROOKIE CUP 1 friendly | the stock car 2nd, 0.53 s behind the leader; the pack driver 3rd |
| grids in measured pace order, no near-ties | **met**: parked runs, every car 0.6 s a lap or more quicker than the one behind, within 0.07 s of `lines_model`, no rival eased (`test_every_field_is_on_the_grid_in_its_measured_pace_order`, `test_a_parked_run_is_uneased`) |
| bias tables retired, reproducible from committed tools with a stated input | **met**: steps 1–4 above; the input is `field_design_laps.json` plus the adjust races' logs (scratch, named above), the result held by a test |

Deterministic but brittle: each kernel change in the last day moved
GRAND FINAL's bracket result by 1–3 s through traffic alone (won by 2.2,
lost by 0.25, won by 3.2). Any change to the kernel or a field should be
followed by the twelve-event round (`field_sweep.py --laps`, five drivers,
~1.5 h on eight emulators).

## 5. The kernel's rules, and what finding them took

The spike's kernel ran one circuit with four lines and a lane for each grid
column; the rollout's (design §1.2 has the rules in full) differs in:

- **The centre is computed, not stored**: per station a chord heading and a
  checkpoint every sixteen. `fgtl_step` (once a station) carries the tangent
  in CF_TAN and the centre at this station and the next in CF_PX0..PY1, so a
  tick still costs one multiply an axis (§6 measures it).
- **A pass is per PAIR of lines**: P0..P2 hold, per cell, how long two lines
  stay 15 texels apart; the passer takes whichever other line stays apart
  from the slower car's longest, and needs 20 cells (640 texels).
- **The start maneuver** (spike: a lane per column and a merge at once):
  four stations past the line a car takes its own line — at once if it is in
  the strip the car is in, else when that strip is clear from two stations
  behind to two ahead. Found and fixed one by one, each by the six-circuit
  start test or the parked runs on a circuit the previous fix had not been
  tried on:
  1. two cars each giving way to the other stopped (a car does not give way
     to a car giving way to it);
  2. a quicker car level with a slower one on its target strip, both held in
     a train, never got ahead (SUNSET BAY) — the hold has a deadline,
     FGT_LN_HOLD stations;
  3. three cars each giving way to the next while one followed the first
     slowed one another to the crawl floor (PINE RIDGE) — a merge's yield is
     under the other car's PACE, not its speed, and ends three stations
     ahead of it too;
  4. a car finishing a merge ran into the back of a slower car on its new
     strip and then began a pass from a station behind it (NEON HARBOR) —
     a car mid-maneuver follows on its turn; a pass needs two stations;
  5. the hold's deadline made the QUICKER car give way, and five fields'
     parked runs had a quicker rival a lap behind a slower one (lap times
     equal to the hundredth: it could not pass — the fields' pace gaps are
     a few per cent, FGT_LN_PASS_DV ~1.5 %, a pass must finish inside 640
     texels) — the slower car gives way instead (`@letin`);
  6. still two fields (GRAND FINAL, ROOKIE CUP 2) with a car quicker on the
     straights but slower over a lap getting ahead of the car in front off
     the line and holding it up through every bend — `fgtl_form`: to 48
     stations past the line no car draws level with the car one place up
     the grid. With it all twelve parked runs are in grid order (on the
     fields before and after the last redesign).
  7. with the order kept, ROOKIE CUP 1's back car (1 % quicker on the
     straights only) caught the car ahead while that one followed a third,
     read it as slower and sat half a lap on the INSIDE line beside it
     (the lines-by-pace test) — and comparing paces where each car IS did
     the same at the next bend (the car ahead brakes first). "Quicker" is
     now this car's pace against the other car's at the SAME place
     (`fgtl_here`: this car's line and cell, that car's share and top
     speed, less its easing; one multiply, on a car's turn, only when a car
     is in its way).
- **Contact**: a car on its line runs the pass and follow rules on its turn
  even while a contact holds it (the spike's hold kept two cars ramming).
- Removed with the old AI: `fgtr_line`, `fgtr_lmul`, `fgtr_amul`, `fgtr_geo`,
  the line-work budget (US_LINEB), US_BAKED and its switch (every circuit is
  baked), the arm's lanes and lines, the countdown's geometry fill.

## 6. Frame cost

All on the frozen final build (`f15`, md5 in the last commit), each process
its own emulator. Budget: 95 % — 248.9 of 262 lines (NTSC), 296.4 of 312
(PAL).

**Whole races, frame by frame** (`tools/fgt/frame_scan.py E [--noline]
--frozen DIR`, `SF_REGION=ntsc|pal`; every frame from the lights to the
flag, then on through the run home until the scene leaves). Worst frame,
lines: before the flag / after it. "sweep" = the stock car with the
sweep's driver; "pack" = the pack driver (never pulls out: it drives
through the field).

| event | NTSC sweep | NTSC pack | PAL sweep | PAL pack |
|---|---|---|---|---|
| ROOKIE CUP 1 | 223 / 164 | 218 / 181 | 259 / 200 | 257 / 233 |
| ROOKIE CUP 2 | 214 / 159 | 215 / 159 | 261 / 208 | 260 / 195 |
| ROOKIE CUP 3 | 222 / 157 | 226 / 170 | 271 / 190 | 288 / 204 |
| STREET CUP 1 | 220 / 167 | 219 / 164 | 284 / 204 | 270 / 207 |
| STREET CUP 2 | 220 / 169 | 219 / 167 | 284 / 200 | 271 / 200 |
| STREET CUP 3 | 215 / 153 | 216 / 149 | 271 / 185 | 271 / 189 |
| PRO TROPHY 1 | 216 / 154 | 224 / 174 | 268 / 203 | 267 / 234 |
| PRO TROPHY 2 | 227 / 176 | 216 / 173 | 273 / 214 | 272 / 219 |
| PRO TROPHY 3 | 224 / 153 | 230 / 167 | 271 / 202 | 267 / 202 |
| WORLD GP 1 | 217 / 164 | 225 / 173 | 270 / 225 | 271 / 222 |
| WORLD GP 2 | 220 / 169 | 239 / 170 | 270 / 205 | 271 / 213 |
| GRAND FINAL | 215 / 156 | 226 / 159 | 272 / 190 | 268 / 196 |
worst: NTSC [239, 181], PAL [288, 234]; dropped 0

Worst of all 48: **NTSC 239 of 262 (91.2 %)**, WORLD GP 2 with the pack
driver; **PAL 288 of 312 (92.3 %)**, ROOKIE CUP 3 with the pack driver;
after the flag 181 and 234. **No frame dropped.** Every one under 95 %.

**The setup frame** (`frame_scan.py E --setup`: the race's first forty
frames from the menu's A, six circuits, both consoles): worst NTSC 106 of
262 (40.5 %), PAL 122 of 312 (39.1 %) — the frame that arms the race
(every rival's station found by a walk, its lane, the grid).

**The rescue probe** (scratch `rescue_frozen.py` → `tools/fgt/rescue_load.py`
on the frozen build: SELECT in the pack, the frames after it): worst NTSC
173 of 262 (66.0 %), PAL 210 of 312 (67.3 %); none dropped.

**What the rivals cost a tick** (`tools/fgt/rival_cost.py E [--noline]
--frozen DIR` on the profiling build `make forge_gt FGT_DEFS="-D
FGT_PROFILE"`, a whole race, 11,000–22,000 racing frames; frozen as `prof3`):

| | STREET CUP 3 sweep | STREET CUP 3 pack | GRAND FINAL sweep | GRAND FINAL pack |
|---|---|---|---|---|
| NTSC: the rivals, mean / p99 / worst lines a tick | 31.8 / 50 / ~~183~~ | 32.1 / 51 / ~~183~~ | 32.9 / 52 / ~~183~~ | 33.0 / 52 / ~~183~~ |
| PAL | 29.8 / 48 / ~~119~~ | 30.1 / 48 / ~~119~~ | 30.9 / 49 / ~~119~~ | 30.9 / 49 / ~~119~~ |
| NTSC: the race tick + sound, mean / worst | 55.5 / 104 | 55.9 / 111 | 56.6 / 93 | 56.7 / 93 |
| PAL | 61.5 / 153 | 62.0 / 153 | 62.8 / 159 | 62.9 / 160 |
| the old steering AI (spike §3.2, NTSC): rivals mean / p99; tick + sound mean / worst | 49.6 / 53; 73.4 / 79 | 49.6 / 53; 73.7 / 80 | 50.0 / 54; 73.7 / 79 | 50.0 / 54; 74.0 / 82 |

About 17–18 lines a tick back on average against the old AI (the spike's
one circuit: 19). **Correction (audit-1 A1-10, remediation-1):** the
"worst" column above (183 NTSC, 119 PAL) is NOT a tick: it is a stale pair
of profiling stamps on the race's first frame (left over from the setup
frame; that frame's whole race tick is 5 lines), which `rival_cost.py` read
as a tick. It now counts a frame's rivals' stamps only when they fall inside
that frame's own race-tick window. The real dearest ticks, located by
audit-1 on this build: the race tick 104 lines (rivals 80) at the START,
1.4–2.3 s after the green, with all five rivals mid-merge from lane to line;
mid-race 84 (rivals 61), all five stepping a station on one tick. The tick's
worst 93–111 against the old AI's 79–82 stands, and is the start's merges.
The remediation's own measurements (its kernel adds the level / converging
check and the pass feasibility test): `docs/audit/forge_gt-lines-remediation-1.md`
§ Frame cost. The frame scans above include those ticks; no frame of a
whole race with the sweep's or the pack driver is over 92.3 % — but a start
with the player driving into the merging field is: PAL 291 of 312 (93.3 %,
audit-1 A1-13; the remediation's figure is in its record). The per-tick work the rollout ADDED over the spike's
kernel, and what it costs: `fgtl_form` (one gap compare a car's turn, the
first 48 stations only), `@letin` (once, at a hold's deadline), `fgtl_here`
(one hardware multiply, on a car's turn, only when a car is in its way);
`fgtl_step` now builds the centre from H and the checkpoints instead of
reading a stored point (once a station). These are in the means above.

## 7. Tests, plants and gates

### What each new or changed test reads

| module :: test | new / changed | the feature | the output region it reads | state cycles driven |
|---|---|---|---|---|
| `test_forge_gt_lines.py::test_every_line_and_lane_is_on_the_tarmac_with_a_margin` | changed (all six circuits, the lanes, the kernel's own geometry from the blobs) | the baked lines | the ROM's floor (`fgt_world.bin` + `fgt_surfaces.bin`, patch tiles as grass) under every line and lane at 16 points a station ±6 texels, the points worked out by `lines_model.Track.point` from `fgt_lines_st.bin` bytes | every station of every circuit |
| `…::test_an_inside_line_is_slower_through_a_fast_bend_than_the_centre_line_was` | changed (all six circuits) | a line's speed from its own radius | the blob's INSIDE offset and speed code bytes per bend, against the converter's centre-line geometry | 41+ bends on four circuits |
| `…::test_rivals_drive_exactly_where_their_lines_are` | changed (all six circuits) | the kernel's placement | every rival's CAR_X/FX/Y/FY every tick (12 s, sweep driver in the pack) against the point the blobs' bytes give; the floor under a car on its line | start, merges, contact |
| `…::test_the_field_leaves_the_grid_on_its_lanes_and_takes_its_lines_in_turn` | new (replaces the spike's steering-circuit test) | the start maneuver | each rival's position across the road (its CAR_X/Y against the kernel's centre and right of travel at its station) until 4 stations past the line; CF_LN/CF_LAT/CF_MK (home, on it); every pair's boxes | 20 s from the green, player at rest, six circuits |
| `…::test_a_rival_shoved_off_its_line_eases_back_and_keeps_its_speed[straight/bend]` | changed (rival 1, the WIDE line) | the rejoin | the shoved rival's CF_LAT, CAR_H against the line's heading, CAR_SPD every tick | push, hold, rejoin, back on line |
| `…::test_passes_are_made_on_another_line_without_touching` | changed (≥ 2 passes) | passing | the order along the lap (station, lap), the pairs' boxes, the floor under them, US_PASSN | a whole lap, a slowed pole car |
| `…::test_a_race_is_tick_for_tick_the_same_on_either_console` | changed (two circuits) | PAL / NTSC identity | md5 of the whole cars block (but CF_PROG) + US_PASSN per race tick, NTSC and PAL | 15 s × 2 races × 2 consoles |
| `test_forge_gt_race_rules.py::test_the_quick_cars_hold_the_inside_and_the_slow_ones_go_wide` | new (replaces the lanes test); line by line (every car on a line outside every car on the next line in — two cars SHARING a line are not ordered: which averages a texel further in is where each was sampled) | lines by pace | every rival's position across the road against the converter's path (its points and headings) in bends; the floor | 60 s of a race from the 20th second |
| `…::test_every_field_is_on_the_grid_in_its_measured_pace_order` | changed (0.1 s apart; a fixture) | the fields | rivals' lap crossings (CF_LAP by US_TICKS) in parked runs, all twelve | 2 laps × 12 |
| `…::test_a_parked_run_is_uneased` | new (audit-8 A8-3 b) | the parked measurement | every rival's CF_TGTE against CF_TGT every fourth frame of the twelve parked runs | the same runs |
| `…::test_the_catch_up_only_slows_a_rival_far_ahead_and_never_brakes_it` | changed (on followers; the speed allowed over the eased pace only while coming down at FGT_LN_DECEL, read from the source, a tick's lag; and CF_TGTE checked equal to the line's pace eased by the band's rate) | the catch-up | every rival's CAR_SPD and CF_TGTE against its pace from the blob's bytes (lines_model), eased by its band; CF_CTL's brake bit on straights; CF_AITOP against the catalogue | 60 s, player parked on the grid |
| `test_forge_gt_audio.py::test_the_race_hands_the_menu_its_song_slice_back` | new (audit-8 A8-3 a) | the loader's slice | TAD's own `TadPrivate_bytesToTransferPerFrame` (its address from ES_TAD_BSS + the .res layout of tad-audio.s) before the green, after the flag, on the menu's first frame | a one-lap race to the menu |
| `test_fgt_tools.py::test_every_field_is_the_designers_own` | new | the fields' reproducibility | the catalogue's twelve fields (gen_game_data.py EVENTS) against field_design.design(e, laps, the leader) — the rivals' laps simulated by lines_model over the build's blobs | all twelve events |

### The suites on the final build (one module a process, `SF_MESEN_HOME` each)

| module | result |
|---|---|
| test_forge_gt_frontend.py | 31 passed in 565.89s (0:09:25) |
| test_forge_gt_race_view.py | 26 passed in 1173.10s (0:19:33) |
| test_forge_gt_tuning.py | 22 passed in 1169.32s (0:19:29) |
| test_forge_gt_race_rules.py | 22 passed in 2587.09s (0:43:07) |
| test_forge_gt_audio.py | 7 passed in 506.48s (0:08:26) |
| test_forge_gt_region.py | 11 passed in 1387.46s (0:23:07) |
| test_forge_gt_lines.py | 8 passed in 1315.83s (0:21:55) |
| test_fgt_tools.py | 13 passed in 379.28s (0:06:19) |
| test_fgt_cars_convert.py | 16 passed in 25.32s |
| test_fgt_sky_convert.py | 30 passed in 27.42s |
| test_fgt_ui_convert.py | 20 passed in 17.65s |
| test_fgt_show_convert.py | 60 passed in 44.12s |
| test_fgt_tracks.py | 44 passed in 102.71s (0:01:42) |
| **total** | **310 passed, 0 failed** |

After that run one test changed: the catch-up test gained the CF_TGTE
rate check (its plant had stayed green, below); it was re-run alone on the
same build, 1 passed in 89.54s, and planted red.

### Fault plants (scratch `plant.py`: a one-line change, rebuild, the test, the file copied back and touched, rebuild; the restored ROM's md5 equal to the clean one every time)

| plant | file: the one line | test | result (planted) | restored md5 = clean |
|---|---|---|---|---|
| tarmac | `tools/fgt/lines_bake.py`: `LANES = [("LEFT", -(TG.GRID_LAT - 1)), ("RIGHT", TG.GRID_LAT - 1)]` → `LANES = [("LEFT", -(TG.GRID_LAT + 4)), ("RIGHT", TG.GRID_LAT + 4)]` | `test_every_line_and_lane_is_on_the_tarmac_with_a_margin` | red: AssertionError: track 0 line 3: 1769 of 31008 samples off the tarmac, at stations [57, 57, 57, 57, 57, 57, 57, 57] | yes |
| inside | `tools/fgt/lines_bake.py`: `return v / k, v, k` → `return v / k * 1.15, v, k` | `test_an_inside_line_is_slower_through_a_fast_bend_than_the_centre_line_was` | red: AssertionError: track 0 bend R 210: the inside line runs 3.84 texels a tick, its limit is 3.45 | yes |
| exact | `engine/features/fgt_race/fgt_lines.asm`: `.repeat 6 ⏎         lsr ⏎     .endrepeat ⏎ @sign:` → `.repeat 5 ⏎         lsr ⏎     .endrepeat ⏎ @sign:` | `test_rivals_drive_exactly_where_their_lines_are` | red: AssertionError: track 0: a rival at station 52 line 0 offset 0: at (2356, 160, 642, 0), its line says (2356, 176, 642, 0) | yes |
| start | `engine/features/fgt_race/fgt_lines.asm`: `cmp #FGT_LN_MERGE ⏎     bcc @seek` → `cmp #0 ⏎     bcc @seek` | `test_the_field_leaves_the_grid_on_its_lanes_and_takes_its_lines_in_turn` | red: AssertionError: track 0: rival 4 moved -2.2 texels across the road before it was past the line (station 3) | yes |
| knock | `tools/fgt/lines_bake.py`: `return k ⏎     return MAN_RUNS[-1]` → `return 6 ⏎     return MAN_RUNS[-1]` | `test_a_rival_shoved_off_its_line_eases_back_and_keeps_its_speed` | red: AssertionError: straight: crossed the road at 0.459 texel a texel | yes |
| pass | `engine/features/fgt_race/fgt_lines.asm`: `FGT_LN_PASS_DV = 16` → `FGT_LN_PASS_DV = 16 * 255` | `test_passes_are_made_on_another_line_without_touching` | red: AssertionError: only 0 passes made on another line | yes |
| region | `engine/features/fgt_race/fgt_lines.asm`: `txa ⏎     lsr ⏎     clc ⏎     adc z:US_TICKS ⏎     and #3 ⏎     bne @put` → `txa ⏎     lsr ⏎     clc ⏎     adc z:US_FRAMES ⏎     and #3 ⏎     bne @put` | `test_a_race_is_tick_for_tick_the_same_on_either_console` | red: AssertionError: event 5: the consoles' races differ from tick 283 on (682 of 750) | yes |
| inside_rr | `tools/fgt/lines_bake.py`: `LINE_BY_CAR = [0, 2, 2, 1, 0, 0]` → `LINE_BY_CAR = [0, 0, 0, 1, 2, 2]` | `test_the_quick_cars_hold_the_inside_and_the_slow_ones_go_wide` | red: assert 11.746803597915216 <= 0 | yes |
| uneased | `tools/fgt/field_sweep.py`: `put("PLACE", n)                            # home: the catch-up is off` → `pass                            # home: the catch-up is off` | `test_a_parked_run_is_uneased` | red: AssertionError: the catch-up eased a rival in a parked run: {0: 13405, 3: 17925, 6: 10454, 9: 8888, 1: 17746, 4: 10144, 7: 8856, 10: 12742, 2: 11401, … | yes |
| catchup | `engine/features/fgt_race/fgt_lines.asm`: `.repeat ::FGT_CATCH_NEAR_SHIFT ⏎         lsr ⏎     .endrepeat ⏎     bra :++` → `.repeat ::FGT_CATCH_NEAR_SHIFT - 2 ⏎         lsr ⏎     .endrepeat ⏎     bra :++` | `test_the_catch_up_only_slows_a_rival_far_ahead_and_never_brakes_it` | red: AssertionError: a rival's pace is not its line's, eased by its band's rate: [(5, 'near', 65, 633, 791), ...] | yes |
| grid | `tools/fgt/gen_game_data.py`: `[(0, 1, 1, 8), (0, 0, 6, 15), (0, 0, 3, 5), (0, 0, 0, 12), (1, 0, 5, 16)]` → `[(1, 0, 5, 16), (0, 0, 6, 15), (0, 0, 3, 5), (0, 0, 0, 12), (0, 1, 1, 8)]` | `test_every_field_is_on_the_grid_in_its_measured_pace_order` | red: AssertionError: the grid is not the measured pace order (cars 1 -> 5, back -> pole, flying lap s, each more than 0.1 s apart): ROOKIE CUP 1 [59.0, 59.… | yes |
| designer | `tools/fgt/field_design.py`: `SPACE = 0.015` → `SPACE = 0.02` | `test_every_field_is_the_designers_own` | red: TypeError: Value after * must be an iterable, not NoneType | yes |
| form | `engine/features/fgt_race/fgt_lines.asm`: `bcs @out                            ; (pole)` → `bra @out                            ; (pole)` | `test_every_field_is_on_the_grid_in_its_measured_pace_order` | red: AssertionError: the grid is not the measured pace order (cars 1 -> 5, back -> pole, flying lap s, each more than 0.1 s apart): ROOKIE CUP 2 [83.0, 78.… | yes |
| slice | `game/forge_gt/scenes/race.asm`: `jsr ::Tad_SetTransferSize` → `nop` | `test_the_race_hands_the_menu_its_song_slice_back` | red: AssertionError: the slice before the green, after the flag, in the menu: 512, 64, 64 | yes |

### Gates

`make width-check tick-check time-check cleanroom map-check register
rail-registered`: all exit 0 on the final tree (width_lint: 0 findings
across 288 files). `make microzero racer`: 008b19045c002c1026f87696e9350472
and c6021c66b674d3a88c89db16f4708c26, unchanged. `make gates` (the kit's
whole suite) not run.

## 8. Not done, open, and what an audit should check

**Not done or not met:**

- **The leader 1.5–3 s ahead** (an aim): 0.3–1.3 s (§4: the catch-up and
  "a better driver can win" pull against it; the owner's trade).
- **A better driver wins every event**: six of twelve (§4). On STREET CUP
  3 (GRAND CIRCUIT) no scripted driver is quicker than the sweep's even
  alone; GRAND CIRCUIT is won on the GRAND FINAL.
- **`make gates`** (the kit's whole suite) not run on this branch.
- **FGT_LN_SEP has no test of its own** (paper cut: the plant narrowing it
  stayed green; the pass test's plant is "no passes").
- **A rival can be pushed onto the grass by the player.** In the final
  watch of STREET CUP 1 (`lines_watch.py 3 --driver sweep`) the stock car
  leaned on car 3 for about three seconds and pushed it 25 texels off its
  line (a texel at a time, the contact rule), five ticks on the grass at
  the road's edge; the push is limited to 28 texels from the centre, not to
  the floor. Not a pass (the brief's "passes never end off the road" holds
  in every watch: no pass off the road; "no rival-rival contact" was counted
  with frame-end box overlaps, which cannot see a contact — audit-1 A1-3; the
  kernel's own contact hold found 34 contact ticks in the pass test's
  scenario), but a player can see it. (It was a WALL texel, not grass:
  audit-1 A1-6, left recorded.)
- The commit message of `68909664` names GRAND FINAL's leader steps wrongly
  (§4); not rewritten (history on the branch left as it is).

**For the audit (independent, per CLAUDE.md's Audit Protocol):**

1. Re-run the suites one module a process and the gates (§7). The ROM in
   `build/` is the last commit's (`make forge_gt` is deterministic).
2. Re-derive the fields' claims from the logs, not this record: the
   twelve-event round (`field_sweep.py E --laps --driver D` for the five
   drivers; `--parked 2`), and `field_design.py --design --keep-leaders`
   against the catalogue.
3. The frame scans (§6): at least the two worst races (ROOKIE CUP 3 PAL
   pack, WORLD GP 2 NTSC pack) on the committed ROM.
4. The kernel's start rules (§5, items 5–7) against the owner's words: the
   grid's order kept on the road is a choice made for the fields (rivals
   seldom pass), and `fgtl_form` holds a quicker-off-the-line car behind the
   car ahead for the first 48 stations — is that visible as odd in play?
5. Feel: nobody has judged by hand the start, a shove and its rejoin, a
   pass, the leaders' margins.
