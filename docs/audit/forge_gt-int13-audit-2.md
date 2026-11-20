# SUPERFORGE GT — int10 remediation (int11, int12, int13): audit-2

Independent validation (CLAUDE.md "Audit Protocol", step 4) of the three
remediation rounds that answer `docs/audit/forge_gt-int10-audit-1.md`
(`0a240dad`): int11 `0a240dad..25f19d8b`, int12 `25f19d8b..bc0a14b4`,
int13 `bc0a14b4..21f96212`, checked out detached at `21f96212`. Inputs: the
audit-1 report, the implementers' record (`docs/audit/forge_gt-phase2-balance.md`
§7 "int11", "int12", "int13"), `docs/fgt/HANDOFF.md` §3–§4 and the diff.
Research only: no game, tool or test file was changed. Every number below
was measured by this audit on the Mesen2 lockstep core, with at most four
emulator / pytest processes at once, each with its own `SF_MESEN_HOME` and
this worktree's own pytest config (`pythonpath` = this worktree). The
implementers' probes were not used: the shortcut probe, the static screen,
the row runner and the screenshot driver are this audit's own, in
`<scratch>/` (not committed); screenshots are in
`<resume>/int13_audit2_shots/`. I cannot play or hear the game: where a
judgement needs a player's hands or ears it says so.

**Verdict: REGRESSION on one count, PARTIAL on the owner's rules (§8).** Every geometry finding audit-1 raised is closed on the owner's binding rule, by my own converged probe: Harbour Gate (clean 248 against the quickest grass line 253), PINE RIDGE's S (226 / 230), GRAND CIRCUIT's East (240 / 245) and West (235 / 443) hairpins; NEON HARBOR has no off-tarmac cell left, so no run-off line can exist; the patches are gone; the crawl measure, the start tests and the manual-gears window are fixed. The build is the claimed build, every gate is clean, no kernel byte moved (wall physics and rival AI as int10), and every targeted run reproduces the record. What does not hold:

- **A2-0 (HIGH, probable; pre-existing, not touched by the three rounds):** GRAND CIRCUIT's chicane and Clubhouse (control points 12-14), which no test covers, are cut flat out across the inside grass: **236 ticks** (59 on the grass) against the best clean line I could find, **245** after six rounds of refinement (309 → 301 → 279 → 261 → 250 → 245; the last round's every push left the road), and 318-347 for field_sweep's drivers. Shown driven: `gc_chicane_cut_wp185.png` / `_wp194.png` (the car on the grass at 297 / 290 km/h). It is the GRAND FINAL's circuit.
- **A2-1 (MEDIUM; owner call):** HARD GRAND FINAL's stock car finishes **2nd** with its own quickest driver (`late`); the target row holds only with `sweep` (4th).
- **A2-2 (MEDIUM; introduced by int12):** `let_by[11-4]` red since NORMAL GRAND FINAL's re-design: car 3 asks car 4 three times, car 4 lifts 8.8 s.
- LOW: the engine-note test permanently red by its bin (A1-4); A1-9 and A1-10 not done and not recorded; NORMAL GRAND FINAL's ceiling margin 0.55 s; HARD GRAND FINAL's bunched front three; wall-riding at NEON 36 ticks quicker than the clean line found at Signal Tower (accepted rule, owner's look).

By the protocol's definitions this is **REGRESSION** on one count (A2-2: remediation turned a green test red and two rounds left it unexplained) and **PARTIAL** on the owner's rules (A2-0, A2-1). §8 has the aggregate.

## 1. Build and gates

- `make forge_gt forge_gt_silent FGT_TAD_COMPILER=…/tad-compiler` on
  `21f96212`: **`f2b6b08a77c62a9cd9bd7272c2e73172`** (= the archived
  `superforge_gt_int13_f2b6b08a.sfc`, byte for byte) and silent
  **`337f2faf11e1bb07dff7eb57594ebe31`** (= `superforge_gt_int13_silent_337f2faf.sfc`).
  Both claimed md5s ✓. Every emulator run below is on these bytes.
- Gates, each exit 0:

| gate | result |
|---|---|
| `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` | ROM0 31,187 of 32,704 B used, **1,517 B free** (margin 512); FARCODE **24,932 B free**; `forge_gt_silent.sfc: 39023 B of code identical`; the profiling build ok (1 unreachable site noted, as at int10) |
| `cleanroom` | clean (1,476 text files) |
| `width-check` | `width_lint: 0 finding(s) across 292 file(s)` |
| `tick-check` | `tick_lint: 0 NEW finding(s) across 950 file(s); 352 held by the baseline` |
| `time-check` | `no_wallclock: 0 NEW finding(s) across 367 file(s)` |
| `map-check` | `map_lint: 0 NEW finding(s) across 367 file(s)` |

The record's numbers ✓. `git diff 0a240dad 21f96212 -- engine/ src/` is
empty: **no kernel byte changed** in the three rounds — the wall physics
and the rival AI (`fgt_race.asm`, `fgt_lines.asm`) are int10's. What moved:
floor geometry (`art/fgt/tracks/track_defs.py`, `scene_core.py`,
`scene_themes.py`, `surface_patches.py`), the converter's PATCH_FIRST
equate, three event fields and one leader (`tools/fgt/gen_game_data.py`,
`field_design.py`), solo laps, tests, docs.

## 2. Targeted re-runs (summary lines verbatim)

One pytest process per line; race_rules in a process of its own (other
emulator work ran beside it, never more than four processes in all).

| run | result (verbatim) | reading |
|---|---|---|
| round4 `-k "wide_straights and harbour"` | `1 failed, 41 deselected in 1801.63s (0:30:01)` | the red int11 left: `braked to 1054 from 11 aiming 4 ahead lat -16 ((257, 31, 963, 0, 0), off the road 31 ticks) is not 15 ticks slower than the best clean line (braked to 1028 from 11 aiming 4 ahead lat -16: 253)` — int6's CUT_MARGIN, not the owner's rule (no grass line is quicker than 253); the record's numbers to the tick |
| round4 `-k hairpins` | `2 passed, 40 deselected in 2378.42s (0:39:38)` | East best clean 244 (0.46 from W0 + 8, aim 2, lat −20), wall-slide gain −11; West best clean 227 (0.44, aim 3, lat 24), gain 0 — the record's numbers |
| round4 `-k "bus_stop or narrows or lantern or dog_leg or (wide_straights and shell)"` | `1 failed, 5 passed, 36 deselected in 3449.93s (0:57:29)` | the red is `[sparra+2]`'s braking-zone premise, `held 493 against braked 496` (accepted by the owner); its `no_shortcut` part passes (wall-slide gain 10, 486 with 4 wall ticks). Dog-Leg flat out 626 against braked 563 ✓; bus-stop best clean 457, wall-slide gain 25; Lantern `[meridian ceiling]` 401, gain 1; Narrows 215, gain 1; Shell Corner 214, gain 14 (a held line, 200, 3 wall ticks) |
| `test_forge_gt_split.py` | `12 passed in 955.74s (0:15:55)` | wall-free mirror pairs 6 / 7 / 6 (PICO 13 best 588/589, MERIDIAN GT 447/448, AEGIR LM 398/399); the wall-riding pairs 4–17 ticks apart, every one slower than its branch's clean best |
| `test_fgt_tools.py` | `1 failed, 20 passed in 405.96s (0:06:45)` | the red: `PINE RIDGE: HALCYON C maxed 56.22 is not 2% slower than the quickest stock A [57.52, 55.22]` — the 1.8 % overlap, accepted |
| `test_fgt_tracks.py` | `44 passed in 25.77s` | incl. `test_grid_and_meta`'s PATCH_FIRST mask |
| round4 `-k "hard_is_won or hard_is_not_won"` | `5 passed, 37 deselected in 1042.17s (0:17:22)` | `hard_is_won_with_upgrades[0, 11]`, `hard_is_not_won_with_the_starting_purse[0, 1, 2]` |
| `test_forge_gt_race_rules.py` (own process) | `22 passed in 1390.30s (0:23:10)` | |
| `test_forge_gt_lines.py` | `1 failed, 24 passed in 3160.17s (0:52:40)` | the red: `test_only_a_quicker_rival_asks_to_be_let_by_and_none_tries_again_and_again[11-4]` — `rival 4 lifted for 527 ticks at 181.9 s` (int12's, §3 R-1). The GRAND FINAL swap (`…held_up_by_a_slower_one_gets_by`), the give-way and both `genuinely_quicker` cases pass with the new crawl measure |
| `test_forge_gt_audio.py` | `1 failed, 6 passed in 190.45s (0:03:10)` | the red: `rev steps heard: [15, 16, 17, 18, 19, 20, 21, 22]` (span 7 < 14), steered on the tarmac for 538 frames — as int11 left it |
| tuning + gearing `-k manual` | `2 passed, 32 deselected in 66.17s (0:01:06)` | `test_manual_gears_run_to_the_limiter_and_a_press_is_one_gear` (tuning) and `test_manual_gears_can_match_the_automatic_never_beat_it` (gearing, now the whole 420-tick window: `n == len(runs[0])`) |

Every red is one the record names, with the record's numbers. Nothing the
record calls green is red.

## 3. Each audit-1 finding, and what arose in remediation

| id | audit-1 recommendation | remediation (diff) | verdict | evidence |
|---|---|---|---|---|
| A1-1 (MEDIUM) | count a crawl tick only with a car in the window ahead; drop the dirt exclusion | `tests/fgt_lines_cases.py:553` `cr = bool(ahead) and …`; the `tr.dirt(…)` clause gone | **REMEDIATION VERIFIED** | lines suite: the GRAND FINAL swap (was 95 ticks) and the give-way (`crawl {'1': 10, …}`) pass; RED MESA's genuinely-quicker case passes with the dirt cells counted again |
| A1-2 (HIGH) | wall Harbour Gate at the kerb; widen the suite's braked grid | `art/fgt/tracks/track_defs.py:46` `(0, 0, "kerb", 180.0, "inside")` (inside only; `scene_core.py:374–412` takes the fifth element); `tests/test_forge_gt_round4.py:946–966` the aim-3/4 and wide-entry grids | **REMEDIATION VERIFIED** (the owner's rule); int6's CUT_MARGIN still red, as recorded | my converged probe (§4): best clean **248**, the quickest line with grass under it **253** (26 ticks on the exit's OUTSIDE grass, waypoints 203–206), the old inside cut now a wall contact. The suite: 253 / 257 (31 ticks). No grass line beats clean; the exit's outside stays open (a 5-tick loss in my probe, 4 in the suite's) |
| A1-3 (LOW) | fix three construction reds (crawl, pole contact, nailed start) | crawl: A1-1. Pole: `test_forge_gt_round4.py:144–150,207–214` counts only contacts the rival initiates (`ahead_of_player ≤ 0`). Nailed: `:390–401`, the plain premise is "not already clear" (≤ 2 × radius), every assertion reported | **REMEDIATION VERIFIED** (by reading; the two start tests were not in this audit's re-run list) | the record's int11 run `pole_or_mid_grid or nailed …: 11 passed` with the Dog-Leg the only red, since fixed (`dog_leg` passed here) |
| A1-4 (LOW) | engine note: steered straight, a pitch-span assertion with a ≥ 3-frame bin | steered on NEON HARBOR's straight, the run ends at the first off-tarmac or wall tick, ≥ 480 frames asserted (`test_forge_gt_audio.py:85–123`); the ≥ 8-frame bin and span ≥ 14 kept (`:130`) | **REMEDIATION INCOMPLETE** (LOW) | still red, by construction: the run is clean now (538 frames), but with a real gearbox the low steps last 2–6 frames each (`frames per rev step {0: 2, 1: 2, 2: 4, … 14: 3, 15: 8, …}`), so an ≥ 8-frame bin can never hear them. The implementer chose not to loosen it and left the call to the owner's ears (HANDOFF §4 int11 item 6) — defensible, but the test is a permanent red that measures the bin, not the note |
| A1-5 (LOW) | accept the Lantern wall slide; restate the braking-zone assertion over wall-free lines; fix design.md | `docs/fgt/design.md:918–928` carries int10's numbers; the test's assertion unchanged | **VERIFIED** for what the owner decided (the wall slide accepted; design.md fixed). The test's red is left as the owner's accepted state — the restatement was not made, so the red cannot tell this slide from a future cut | `held 493 against braked 496`, wall-slide gain 10 — int10's numbers |
| A1-6 (MEDIUM) | probes read the floor under the car; owner question on NEON's paint | (a) `Runs._drive` counts `Track.drawn` 2, 3 and 6 as off (`test_forge_gt_round4.py:682–687`); (b) NEON's pavement made WALL (`art/fgt/tracks/scene_themes.py:492`), no pixel changed | **REMEDIATION VERIFIED** | the built floor: NEON HARBOR's cells are road 10,921, kerb 314, wall 250,901, start 8 — **no grass, sand or paint cell on the circuit**, so no off-tarmac line exists there by construction; my NEON probe (§4) has no off run in 50. Paint (6) is left only on GRAND CIRCUIT's pit apron, 812 cells, not reachable from the racing line without crossing grass (record; my static screen finds no chord to it) |
| A1-7 (LOW) | ROOKIE CUP 1's kept field: owner trade-off | none | **accepted by the owner** (brief) — not a finding | |
| A1-8 (LOW) | HARD stock-car exceptions (PRO TROPHY 1, WORLD GP 2) | none | **accepted by the owner** (brief) | |
| A1-9 (LOW) | rescue-position test: check each skipped waypoint was ahead of the car | no change (`tests/test_forge_gt_race_rules.py:686–690` as at int10; the comment still says "one before it") | **REMEDIATION INCOMPLETE** (LOW) — and not mentioned in the record or HANDOFF | race_rules 22 passed |
| A1-10 (LOW) | note that the shove separation's acceptance path was measured on int8's field | no change (`test_forge_gt_lines.py` around `PUSH_LEAD` / `OFF_BACK`) | **REMEDIATION INCOMPLETE** (LOW; a comment) — not mentioned in the record | |
| A1-11 (LOW) | manual-gears window: STREET CUP 1's grid | `tests/test_forge_gt_gearing.py:219,252` event 3, the whole 420-tick window required | **REMEDIATION VERIFIED** | manual `-k`: 2 passed |
| A1-12 (LOW) | PINE RIDGE overlap 1.8 % | none | **accepted by the owner** (brief) | tools: the one red |
| A1-13 (MEDIUM) | verify PINE RIDGE's S-bend; wall it if a grass line beats clean | probed (record: clean 230, grass 231); no wall | **REMEDIATION VERIFIED** | my converged probe (§4, 180 runs, 3 passes): best clean **226**, the quickest line with grass under it **230** (one tick at waypoint 156); audit-1's 236 grass line is 10 ticks slower than clean. No change needed |

**Arose in remediation:**

| id | change | verdict | evidence |
|---|---|---|---|
| R-NEON (int11) | NEON HARBOR's pavement is wall (`scene_themes.py:492`): the walls stand right behind the kerb on every street | **VERIFIED** against the binding rules: no run-off line can exist (no off-tarmac cell on the floor); wall physics untouched (no kernel byte); the rivals' lines re-baked byte-identical (record) and the split's mirror suite is green with its wall-free pairs (12 passed). **Side effect for the owner's look:** riding the walls is now the quickest way round a NEON corner by a wide margin — at Signal Tower my 50-run probe's best wall line is 202 ticks against the best clean line found, 238 (11 wall ticks). Accepted under decision 1 (wall slides), but it is a bigger gain than anywhere else measured (Shell Corner 14, bus-stop 25) and the clean search there was not converged. The pavement still LOOKS like pavement (`neon_*.png`): the owner should see whether a solid sidewalk reads as a wall | §4, §6 |
| R-GC-patch (int12) | GRAND CIRCUIT's surface patches removed (`surface_patches.py:30` `PATCHES = {}`); the converter writes `FGT_TRACKn_PATCH_FIRST` (`tracks_convert.py:400–406,479`), read by `lines_bake.floor_map` (`:424–426`), the lines test's `Floor`, `fgt_drive.Track.drawn` (`:395–407`) | **VERIFIED** | the built floor: PATCH_FIRST = TILES_USED on all six circuits (212 on GRAND CIRCUIT); `test_grid_and_meta` holds the mask (tracks 44 passed); driven through the old patch areas (`gc_east_oldpatch.png`, `gc_west_oldpatch.png`): grass, floor-checked |
| R-GC-hairpins (int12) | East walled behind its inside kerb, West behind both kerbs, 180 texels either side (`track_defs.py:196`; `scene_core.py:378–388` takes an "inside" pocket over a run of same-sign arcs) | **VERIFIED** | my converged probes (§4): East best clean **240** (4 under the suite's 244), the quickest line with grass under it **245** (33 ticks wide on the EXIT's OUTSIDE, waypoints 117–120); West best clean 235 found, the quickest off line **443** — nothing leaves the tarmac near clean pace. The suite: 2 passed. Visual: a tyre wall behind each inside kerb, grandstands behind the West's outside kerb (§6) |
| R-GF-N (int12) | NORMAL GRAND FINAL re-designed (`gen_game_data.py:652–653`) | **VERIFIED on its target rows; INTRODUCED REGRESSION in one test** | ceiling wins with `late` by **0.55 s** (§5; the owner's rule holds, the designer's CEIL_WIN 1.5 does not); stock 2nd (int12's row, +1.8). `let_by[11-4]` red (R-1 below) |
| R-GF-H (int12, int13) | HARD GRAND FINAL kept by hand, the int7 leader's car and tune with STORM (`gen_game_data.py:671`, `field_design.py:202,293–303`) | **INCOMPLETE against decision 4 as the owner would see it** | §5: the career build wins with `late`, `late3`, `sweep`; the stock car is 4th with `sweep` but **2nd with `late`**, 2.65 s behind the pole car and 0.93 s ahead of car 4 |
| R-SC3 (int13) | STREET CUP 3 NORMAL re-designed (`gen_game_data.py:640–641`), HARD kept (`field_design.py:304–315`, `KEPT_BY_RACE`) | **VERIFIED** | HARD plausible (BISON V8 + six parts, `late`) **won by 2.62** (§5); NORMAL rows: the record's (stock 2nd +6.87, ceiling won); `test_every_field_is_the_designers_own` / `…strings_out…` green in tools |
| R-1 | `test_only_a_quicker_rival_asks_to_be_let_by_…[11-4]` red since int12's NORMAL GRAND FINAL field | **REMEDIATION INTRODUCED REGRESSION** (MEDIUM) | green at int10 (the record's full lines run, `2 failed, 23 passed`, names its two reds: `[9-5]`'s crawl and the GRAND FINAL swap's) and so on int11, which did not touch the field; int12 changed the field and left it "not re-derived". In my run, from the test's own output: rival 4 lifted three times for rival 3 — `lets [[4, [3], 1861, 259, …], [4, [3], 3161, 259, …], [3, [1], 3239, 195, …], [4, [3], 10913, 527, …]]`, aborts `'3-4': 2` — i.e. car 3 asked car 4 to let it by, gave up twice, and on the third ask car 4 lifted for 8.8 s. That is the behaviour the test was written against (round-4 audit-2 N2: "a quicker car pulled alongside, made the car ahead lift for 4.5 s and dropped back — every lap"). It is the swap scenario (the field reversed), not the race as run, and the rival AI is unchanged; the field's cars 3 and 4 (alone 63.22 / 63.75, 0.8 %) are what changed. Not a binding-rule break, but a red the owner's decision 2 depends on, left unexplained by two rounds |

## 4. Shortcuts, independently, on the tracked int13 ROM

**My probe** (`<scratch>/aprobe.py`): round 4's `Runs` plumbing for the
restored state only (work RAM written back before each run, the car put on
W0 at its top speed — or, for GRAND CIRCUIT's chicane, at the path's advised
speed there — rivals parked). Driving, line family, search and
counting are mine. A line is (aim k waypoints ahead, an ENTRY offset `lat1`
until W0 + `wa`, an EXIT offset `lat2` after it, brake from W0 + `wb` to a
fraction of VMAX, release at W0 + `wr`) — the switching offset and the
release point are not in the implementers' family. Per tick: off if
`CAR_SURF` is 2..4 **or** the floor as drawn under the car (`Track.drawn`)
is grass, sand or paint; wall if `EV_WALL`. Classes: clean (no off, no
wall), wall-only, off. Search: a 70–90-run seed grid (aim 2–4, ±16 texels,
flat or braked from two points to 0.50/0.65/0.80, plus switching
offsets), the implementers' best lines added as seeds, then coordinate
descent (aim ±1, each offset ±4/±8, switch point ±2, brake point ±1, target
±0.02/±0.05, release ±3, braked↔flat) on the best clean AND the best off
line, repeated until a whole pass improves neither ("converged"). Cars: the
quickest each circuit's events bring.

| corner (car) | runs | best clean | best wall-only | best off the tarmac | verdict |
|---|---|---|---|---|---|
| SUNSET BAY Harbour Gate (MERIDIAN GT ceiling) | 209, converged | **248** (aim 4, −12 → −16, braked to 0.78 from W0 + 11, released W0 + 17) | 263 | **253** (26 ticks, the exit's outside, 203–206) | ✓ +5 |
| SUNSET BAY Shell Corner (MERIDIAN GT ceiling) | 140, converged | **219** (aim 2, +8, 0.86 from W0 + 6) | **200** (3 wall ticks; the accepted slide) | **239** (1 grass tick, 9 wall) | ✓ +20 |
| PINE RIDGE S-bend 9–10 (AEGIR LM ceiling) | 180, converged | **226** (aim 3, −4 → 0, 0.46 from W0 + 9) | none | **230** (1 tick at 156) | ✓ +4 |
| GRAND CIRCUIT East Hairpin 6–7 (AEGIR LM ceiling) | 145, converged | **240** (aim 2, −12 → −20, 0.46 from W0 + 8) | 240 (17 wall ticks) | **245** (33 ticks, the exit's outside, 117–120) | ✓ +5 |
| GRAND CIRCUIT West Hairpin 9–10 (AEGIR LM ceiling) | 193, converged | **235** (aim 3, +20, 0.46 from W0 + 8; the suite's 227 uses a release point my ±3 step skips) | 235 | **443** (on the approach's grass, 155–157) | ✓ +208 |
| **GRAND CIRCUIT chicane + Clubhouse, 12-14** (AEGIR LM ceiling, GRAND FINAL; W0 = 6 waypoints before the chicane, entered at the path's advised speed, here the top speed) | 340 one-zone (`gc_chic2/3`) + 6 drivers + 108 fine braked + 150 two-zone (`a2zone*`) | **245** (two brake zones: aim 2, 6 left, to 0.82 from W0 + 5 until W0 + 8, then to 0.60 from W0 + 14 to the end; refined 309 → 245, the last round no clean gain). field_sweep's drivers as they drive: late 328, late3 334, sweep 347, brake 340 (late15 318 with 4 off ticks) | none | **236** (aim 4, 12-20 left, **flat out**: 59 ticks on the inside grass at 183-186 and 193-196); 242 (1 grass tick), 243 (36) | **✗ probable, by 9 ticks (0.15 s)**; by 82 against the drivers |
| NEON HARBOR Signal Tower (AEGIR LM ceiling, PRO TROPHY 3) | 50 (seed grid only) | 238 | **202** (11 wall ticks) | **none** — no run of 50 touched an off cell; none exists on the floor | ✓ (wall slide 36 ticks quicker: R-NEON) |
| NEON HARBOR Pier Head, Customs House | static | — | — | **none possible**: NEON's floor has no grass, sand or paint cell (§3 A1-6); driven past both (`neon_pier.png`, `neon_customs_*.png`) on the road | ✓ |
| SAKURA bus-stop (MERIDIAN GT ceiling, PRO TROPHY 2) | 82 (seed grid; stopped for time) | none found in the grid (every seed line touched a wall); the suite's own run: 457 | 389 (38 wall ticks, flat out); the suite's: 432 | **485** (2 grass + 98 wall ticks) | ✓ no grass line within 28 ticks of the suite's best clean |
| SAKURA Lantern Step (SPARRA RS + 2) | 120 | **497** (aim 2, on the line, 0.82 from W0 + 10) | **489** (1 wall tick) | **542** (9 grass ticks at 168-169) | ✓ +45 (the wall slide 8 ticks quicker: accepted) |
| RED MESA Narrows on dirt (AEGIR LM ceiling) | 140 (62 pinned and rescued: flat lines into the walls) | **218** (aim 2, -4, 0.66 from W0 + 7) | 218 (4 wall ticks) | **301** (the best of two off runs; the walls at the kerb leave nowhere to cut) | ✓ +83 |

The suite's own runs (§2) agree everywhere they overlap: no grass, sand or
paint line beats the best clean line through any probed corner.

**Static screen of every other corner** (`<scratch>/static2.py`, my own):
for each arc on all six circuits, straight chords from 0–240 texels before
it to 0–240 after it, ±24 texels at each end in steps of 6, sampled every
2 texels on the built floor as drawn (patches and paint visible). A chord
touching a wall cell is blocked; each open chord with off-tarmac samples is
scored "texels saved against the centre line − off texels × 1.27" (the grass
cap 2.2 texels a tick against ~5 on the road) and compared with the best
all-tarmac chord through the same corner. Floor census first:

| circuit | tiles (PATCH_FIRST) | cells: road / kerb / grass / sand / wall / start / paint / dirt |
|---|---|---|
| SUNSET BAY | 256 (256) | 8,437 / 317 / 58,675 / 37,853 / 156,854 / 8 / 0 / 0 |
| PINE RIDGE | 233 (233) | 9,766 / 369 / 75,899 / 9,192 / 166,911 / 7 / 0 / 0 |
| NEON HARBOR | 196 (196) | 10,921 / 314 / 0 / 0 / 250,901 / 8 / **0** / 0 |
| RED MESA | 241 (241) | 6,221 / 36 / 185,994 / 2,080 / 66,226 / 8 / 0 / 1,579 |
| SAKURA RING | 248 (248) | 7,130 / 91 / 207,117 / 26,957 / 20,842 / 7 / 0 / 0 |
| GRAND CIRCUIT | 212 (212) | 10,605 / 417 / 213,922 / 7,621 / 28,759 / 8 / 812 / 0 |

Every chord through SUNSET BAY's Harbour Gate (0), Shell Corner (4) and
6, SAKURA RING's arcs 3, 4, 5, 6, 8, 9 and 11 (the bus-stop and the Lantern
Step among them) and every NEON corner is blocked or all on the tarmac. Of the open ones, only two score above the best
all-tarmac chord through the same corner, both by under 2 texels with a
2-texel clip of the grass edge: **GRAND CIRCUIT 14 (Clubhouse left, +1.7)**
and **PINE RIDGE 9 (+0.8, driven above: clean wins)**; every other corner
is below its own tarmac chord (the next: PINE RIDGE 1 −0.2, 7 −1.2, SUNSET
BAY 5 −2.8, GRAND CIRCUIT 1 and 11 −2.8). 

The static screen **under-reads** a cut where the car need not slow: it charges grass at the 2.2-texel cap, but the kernel's grass drags a car down toward the cap by 5/256 a tick (the record §7 "int11"), so a short crossing at 290 km/h costs little. GRAND CIRCUIT 14's neighbourhood, driven, is the chicane + Clubhouse row above (`gc_chicane_cut_wp185.png`, `_wp194.png`: the car on the inside grass at 297 / 290 km/h, the chicane's kerbs beside it). Two of my windows measured nothing and are not counted: `gc14` (W0 inside the chicane, the car put there at its top speed) and `gc_chic` (W0 inside the Infield right) — every line left the road at the first corner. The same blind spot applies to every corner audit-1 called "inconclusive" (GRAND CIRCUIT 4, the Esses): the remaining corners need the converged probe with a path-speed entry, not the static screen.

## 5. Balance (one whole race each, NTSC, the player from the back)

`tools/fgt/field_sweep.py E --laps --driver D --car M --parts … [--hard]`
on this worktree's build (`f2b6b08a…`); the builds and drivers derived from
the catalogue by my own row script (`builds.ceiling / plausible`,
`field_design.rules(...)["reach"]`, `field_design.player` for the
quickest solo driver). "flag" = the player's gap to each car at the line
(− = the player ahead).

| row | build, driver | record | measured | owner's rule |
|---|---|---|---|---|
| HARD GRAND FINAL ceiling (= plausible) | AEGIR LM + QUALI MAP, VENTURI FLOOR, CARBON BRAKES, `late` | won by 5.20 | **won by 5.20** (laps 61.93 … 58.77) | ✓ career build wins |
| … `late3` | same | won, field not home | **won**, the pole car one lap short at the flag | ✓ |
| … `sweep` | same | won, field not home | **won**, the pole car one lap short | ✓ |
| HARD GRAND FINAL stock, `sweep` | AEGIR LM stock | 4th | **4th**, 5.53 s off 3rd, +9.23 on the pole car | ✓ |
| HARD GRAND FINAL stock, `late` | AEGIR LM stock | 2nd, 2.65 behind the pole car | **2nd**, +2.65 on the pole car, 1.38 / 0.93 s ahead of cars 3 / 4 | **✗ as the owner would see it** (below) |
| NORMAL GRAND FINAL ceiling, `late` | AEGIR LM + 3 | won by 0.55 | **won by 0.55** (laps 60.32 … 59.75; the pole car 59.68–59.97) | ✓ literally; a 0.55 s margin (CEIL_WIN 1.5) |
| HARD STREET CUP 3 plausible | BISON V8 + RACE CAMS, RACE COMPOUND, RACE DAMPERS, BIG DISCS, CARBON PANELS, AERO KIT, `late` | won by 2.6 | **won by 2.62** | ✓ |
| NORMAL STREET CUP 1 stock (NEON) | HALCYON C stock, `sweep` | 2nd | **2nd**, leader +33.63, 2.70 ahead of car 4 | ✓ |
| NORMAL STREET CUP 1 reach (NEON) | GLACIER X4 + INTERCOOLER, CARBON PANELS, `late` | 2nd, +1.85 | **2nd**, leader +1.85 | ✓ no 1-2-part reach car wins at NEON |
| NORMAL STREET CUP 1 ceiling (NEON) | HALCYON C + 9 parts, `late` | won | **won by 5.20** | ✓ |
| NORMAL ROOKIE CUP 1 ceiling (SUNSET BAY) | PICO 13 + 11 parts, `late3` | won | **won by 3.33** | ✓ |

**HARD GRAND FINAL's stock car with `late`.** The owner's rule is "the
stock car stays off the podium" on HARD (exceptions named: PRO TROPHY 1,
WORLD GP 2 — not the GRAND FINAL). `late` is the stock AEGIR LM's own
quickest driver (60.83 alone against `sweep`'s 61.58), and it finishes
**2nd**: cars 3 and 4 lap 61.2–61.4 and the stock car beats them by about a
second; only the pole car (60.80) is ahead. A player who drives the stock
car as well as `late` does — braking late, not wall-riding — takes 2nd in
HARD's last event without a part fitted. As the owner would see it, the
rule is broken there; the target row holds only because it is raced with
the weaker of the stock car's two drivers. The implementer reports it
honestly (HANDOFF §4 int13 item 0) and the arithmetic of why the tail
rules and the scripted drivers cannot all be satisfied (§7 "int13") —
three cars quicker than ~61.3 in traffic yet passable by `sweep` at ~59.9.
int7's field had `late` 3rd: also a podium. This is an owner call
(redefine the stock car's driver as the best of the bracket — as the
career build already is — and re-design, or accept the exception in
writing), not something to accept silently. **MEDIUM** (HIGH by the
rule's letter).

**NORMAL GRAND FINAL's ceiling margin**, 0.55 s: the owner's rule ("the
class car at its ceiling wins") holds; the designer's own margin (1.5 s)
does not, so a slightly weaker human with the ceiling car may finish 2nd.
**LOW**, recorded by int12/int13 as not in scope.

**Fields: varied, with a long tail.** HARD GRAND FINAL: five (model, tune)
pairs, three models, five drivers; laps (the designer's model) 60.80 /
60.90 / 61.25 / 63.40 / 64.95 — cars 3 and 4 within 0.2 / 0.6 % of the
pole car, then a 3.5 % and 2.4 % step: a bunched front three and a tail of
two, the tail gaps NOT growing down the order (`tail_check`: `lap gaps
0.57 %, 3.51 %, 2.44 %`, `finish gaps 2.23, 12.87, 9.23`). Partial against
decision 5, documented by the implementer (KEPT's reason); the price of
the career-build rule. STREET CUP 3 NORMAL / HARD and NORMAL GRAND FINAL
keep every tail rule (`tail_check` empty). **LOW**.

## 6. Visual check (the tracked ROM, driven laps, no teleport)

`<scratch>/a2shots.py`: a real race with field_sweep's `late` driver from
the green, the screen captured as the player's car reaches a waypoint on
its first racing lap, each shot's Mode 7 floor checked tile for tile
against the world file, plus a check every 15 frames. Saved to
`<resume>/int13_audit2_shots/` and viewed.

| shots | race | floor checks | what they show |
|---|---|---|---|
| `hg_in`, `hg_apex`, `hg_exit` | PRO TROPHY 1, MERIDIAN GT | each OK (1,578–1,593 tiles); 181 periodic, 0 mismatched | Harbour Gate: red/white kerb on the inside with a light-grey wall band right behind it, grass beyond — the wall reads as a low barrier, not as grass. At the exit the driver is on the OUTSIDE grass (surf 2), the open side the probe measures |
| `gc_east_in / apex / exit / oldpatch` | GRAND FINAL, AEGIR LM | each OK (1,495–1,618); 160 periodic, 0 mismatched | the East Hairpin: a red/white/black tyre wall right behind the inside kerb; sand and grass on the exit's outside (the driver runs onto it: surf 2 at `gc_east_exit`); the old patch area beside the exit is plain grass |
| `gc_west_in / apex / exit / oldpatch` | same race | each OK | the West Hairpin: the tyre wall behind the inside kerb and **grandstands right behind the outside kerb** where the sand was; the old patch area plain grass |
| `gc_chicane_cut_wp185.png`, `gc_chicane_cut_wp194.png` | the restored-state probe (§4), the AEGIR LM at its ceiling flat out, aim 4, 20 left | — | A2-0: the car on the inside grass of the chicane (297 km/h) and of the Clubhouse (290 km/h), the kerbs beside it, nothing in the way |
| `neon_customs_in`, `neon_customs_exit`, `neon_signal`, `neon_pier` | STREET CUP 1, HALCYON C | each OK (1,491–1,603); 285 periodic, 0 mismatched | NEON's pavement: a light-grey strip with lamps between the dark road and the walls, unchanged in look — it is solid now. Whether a solid sidewalk reads right is the owner's eye |

Nothing teleported; every floor matched the world.

## 7. Deviations and recommendations

| id | finding | severity | recommendation |
|---|---|---|---|
| A2-1 | HARD GRAND FINAL: the stock AEGIR LM with its own quickest driver (`late`) finishes **2nd** (§5) — decision 4 holds only for the weaker `sweep` | **MEDIUM** (HIGH by the letter) | **Owner call**: either "the stock car" is raced with its best driver (as the career build is) and the field is re-designed against that, or the GRAND FINAL joins PRO TROPHY 1 / WORLD GP 2 as a written exception |
| A2-2 | `let_by[11-4]` red since int12's NORMAL GRAND FINAL field: rival 4 lifted 8.8 s on car 3's third ask, two passes given up (§3 R-1) | **MEDIUM** | **Fix** (fields, not AI): re-derive — race the swap case on the field and separate cars 3 and 4 so the asker is clearly quicker or clearly not; re-run the lines suite |
| A2-3 | NEON's walls at the road's edge make wall-riding the quickest line through its corners (Signal Tower: 202 against the best clean found 238) | LOW (accepted rule; owner's look) | **Owner's look** at NEON with the pavement solid; no change unless the owner wants it |
| A2-4 | Engine-note test permanently red by its ≥ 8-frame bin (A1-4) | LOW | Fix the bin (≥ 3 frames) or mark it as the owner's-ears decision in the test itself |
| A2-5 | A1-9 (rescue range) and A1-10 (shove note) not done, not recorded as deferred | LOW | Fix or list them in HANDOFF §4 |
| A2-6 | NORMAL GRAND FINAL ceiling wins by 0.55 s (CEIL_WIN 1.5) | LOW | Record as the owner's trade or widen in the next field pass |
| A2-7 | HARD GRAND FINAL's tail bunched at the front (cars 3–4 within 0.6 %) | LOW | Documented in KEPT; owner trade-off |
| **A2-0** | **GRAND CIRCUIT's chicane + Clubhouse (12-14) cut flat out over the inside grass: 236 against the best clean line found 245** (§4); pre-existing, no test covers it; the GRAND FINAL's circuit | **HIGH** (probable; binding rule) | **Verify then fix** (geometry): run the converged probe with a path-speed entry and a two-zone braked family; wall the chicane's and the Clubhouse's insides behind the kerb (the hairpins' construction; GRAND CIRCUIT has 44 tiles spare); add a round-4 test; then sweep every remaining corner of all six circuits the same way (HANDOFF §4 int11 item 4 is still open) |

## 8. Aggregate

| finding | verdict |
|---|---|
| A1-1 crawl | REMEDIATION VERIFIED |
| A1-2 Harbour Gate | REMEDIATION VERIFIED (owner's rule; int6 CUT_MARGIN red as recorded) |
| A1-3 start/crawl construction reds | REMEDIATION VERIFIED |
| A1-4 engine note | REMEDIATION INCOMPLETE (LOW) |
| A1-5 Lantern | VERIFIED (accepted; design.md fixed) |
| A1-6 paint | REMEDIATION VERIFIED |
| A1-7, A1-8, A1-12 | accepted by the owner |
| A1-9, A1-10 | REMEDIATION INCOMPLETE (LOW) |
| A1-11 manual gears | REMEDIATION VERIFIED |
| A1-13 PINE RIDGE S | REMEDIATION VERIFIED |
| NEON paint-as-wall | VERIFIED (owner's look at the walls and the wall-riding gain) |
| GRAND CIRCUIT patches, hairpins | VERIFIED |
| STREET CUP 3 fields | VERIFIED |
| GRAND FINAL fields | NORMAL: VERIFIED on its rows, **INTRODUCED REGRESSION** in `let_by[11-4]`; HARD: **INCOMPLETE** (stock car 2nd with `late`) |

**Aggregate: REGRESSION** (A2-2, MEDIUM) **with the owner's rules PARTIAL** (A2-0 HIGH probable and pre-existing, A2-1 an owner call). Loop back: a remediation round for A2-0 (geometry, verified with a path-speed probe) and A2-2 (the NORMAL GRAND FINAL field), the owner's answer on A2-1, then another audit-2. Paper cuts: `docs/fgt/dx_paper_cuts_int4.md` "int13 audit-2".

