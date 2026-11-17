# SUPERFORGE GT — int4 + int5 integration, audit-1

Independent audit-1 (CLAUDE.md "Audit Protocol", step 2) of
`claude/fgt-int4-sakura-lines` at **`f1c1a076`**: phase 2's balance
(`claude/fgt-phase2`, `938c733a..7591fdfa`, branched from int3 `938c733a`),
the int4 merges and test fixes (`5602f974`: `claude/fgt-laptimes` +
`claude/fgt-rom0-relief`) and int5 (SAKURA RING's lines re-baked and its two
events re-designed, `b1563893..f1c1a076`). Research only: no code changed.

Records audited: `docs/audit/forge_gt-phase2-balance.md` (§2–§7 and its
"int5" section), `docs/fgt/HANDOFF.md` §3, `docs/fgt/design.md`,
`docs/fgt/dx_paper_cuts_int4.md`, `docs/fgt/dx_paper_cuts_phase2.md`.
Owner decisions held as binding (from the brief): class car at its ceiling
wins every NORMAL event and the stock class car is 2nd; no 1–2-part reach car
wins at NEON HARBOR; on HARD the career build wins and the starting purse does
not win the first events; rivals pass each other some of the time; rival AI
unchanged; no shortcut faster than the tarmac.

Method notes: everything ran in this worktree at `f1c1a076` (detached; the
branch itself is checked out in another worktree), at most four emulator
processes at once (two of the modules start their own children; the
engine-audio run was paused with SIGSTOP while race_rules' three parked
sweeps ran, then resumed — its traces count emulated frames, not wall time).
The engine-audio module, which rebuilds `build/forge_gt.sfc` with
`FGT_DEFS`, ran in a copy of the tree. pytest picked up the main checkout's
`pytest.ini` as its config file (the known int4 LOW paper cut); every run
passed `--rootdir` on the tree.

## Verdict

**Remediate, narrowly.** The build is what the records say it is: both ROMs
rebuild to the recorded md5s, every gate is clean, every test the
implementers called green is green here, and every §7 row spot-checked
reproduces to the hundredth. The int5 diagnosis (a stale committed tile count
put a phantom corner on SAKURA RING's start line) is confirmed
independently, and the re-bake leaves the bus-stop lines untouched. The test
fixes in int4/int5 are fair updates; none hides a regression.

What needs action:

1. **HIGH — a shortcut beats the tarmac on RED MESA** (not int5's change, but
   it breaks a binding owner decision): through the chicane at waypoints
   85–105, an AEGIR LM at its ceiling holding the throttle across 30 ticks of
   run-off is **35 ticks (0.58 s) quicker** than the best of the 40
   fully-on-tarmac runs among 128 tried (D1).
2. **MEDIUM — field design: held-up pairs that cannot pass on flat-out
   SAKURA RING.** It accounts for the race_rules red (NORMAL PRO TROPHY 2: car
   3 behind car 4 the whole race, in both whole races and the parked run
   here) and for HARD
   ROOKIE CUP 3's zero passes. The remedy is a field rule, not rival AI (D2).
3. **LOW items:** the bus-stop record calls a line that runs 9 ticks on the
   run-off strip "on the tarmac" (D3); three of the four red lines tests are
   test constructions and one is a marginal real reading (D4–D7); a stale test
   docstring and an owner-request trade-off are undocumented (D8); the
   bus-stop test's runs depend on run order (D9).

## 1. Build and gates

| check | result |
|---|---|
| `make forge_gt` | `5824a5b04deeb496a7f9d6c5d29e2e07` = the int5 ROM in the resume folder's `builds/` ✓ |
| `make forge_gt_silent` (the patched tad-compiler) | `1580cdcb0c80a8e030e065b9bf04ab0c` = the int5 silent ROM ✓ |
| `make rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` | exit 0: `ROM0 30242 of 32704 B used ...; 2462 B free, margin 512`; `FARCODE ... 26256 B free`; `forge_gt_silent.sfc: 36754 B of code identical`; FGT_PROFILE 2072 B free; one unreachable site noted (`fgt_screen.asm:327`, unchanged since rom0-relief) ✓ |
| `make cleanroom` / `width-check` / `tick-check` / `time-check` / `map-check` | each exit 0 ✓ |

## 2. Claims, verified

### int4

| claim | verdict | evidence |
|---|---|---|
| one full pass: 484 passed, 14 failed | not re-run (the brief: no whole suite) | HANDOFF.md:148–150 |
| engine-audio A/B comparisons re-aligned per song-load segment | ✓ fair (§3) | `tests/test_forge_gt_engine_audio.py:1007–1047`, `:1095–1110`; module **`49 passed in 2489.73s (0:41:29)`** |
| race_rules grid order: the designed order | ✓ fair update (§3); **red again** on PRO TROPHY 2 after int5 (D2) | `tests/test_forge_gt_race_rules.py:399–446` |
| SPORT EXHAUST's part bonus | ✓ fair: both tests now read the catalogue | `tests/test_forge_gt_tuning_shop.py:437–476`, `tests/test_forge_gt_frontend.py` exhaust preview |
| the rom0 asset window | ✓ fair, floor lowered (LOW: watch, D10) | `tests/test_forge_gt_rom0.py:119–154` |
| the lines surface map | ✓ fair: reads `FGT_TRACK<t>_TILES_USED` from the build's meta | `tests/test_forge_gt_lines.py:73–83` |
| course-record seeds regenerated from the rivals | ✓ a build step; `rec_seeds.py --show` on this build gives the HANDOFF's six, with SAKURA RING now DEM 0'33"80 (2,007 ticks + 1 %) — 1.3 s over the quickest measured SAKURA player lap (32.50, `solo_laps.json`) | Makefile `$(FGT_RECS)`; HANDOFF.md:116 |
| ROM0 2,462 B free | ✓ | rom0-check above |

### int5

| claim | verdict | evidence |
|---|---|---|
| the baker read a stale `tracks_report.json` (198 tiles against 211) and put a phantom corner at SAKURA's start | ✓ **reproduced independently**: the lines re-baked here with the count forced back to 198 give speed codes 56 / 39 / 39 (INSIDE / MIDDLE / WIDE) on stations 520–573 and 0–19; the shipped bake 242 / 240 / 234 (255 at the line) | `tools/fgt/lines_bake.py:378–394`; the stale bake differs at 46–52 stations a line, all on the start/finish straight |
| lines through the bus-stop identical, on tarmac | ✓ codes AND offsets identical on stations 230–329, all three lines (lanes 3 and 4 identical everywhere); on-tarmac by `test_every_line_and_lane_is_on_the_tarmac_with_a_margin`'s floor (not re-run here: the lines module was not in scope beyond its reds) | stale-vs-true comparison above |
| the bake reads the build's own count; the report is refreshed | ✓; the Makefile's `$(FGT_LINES)` rule depends on `$(FGT_TRACKS)`, whose step writes the meta files, so a floor change still re-bakes | Makefile:2084–2087 |
| RC3 and PT2 meet their targets on both difficulties | ✓ for the rows raced here (§7); NORMAL PT2's reach car "2nd +0.1 s" is inside the rule (REACH_WIN caps a win, does not require a loss) | `tools/fgt/gen_game_data.py:479–490`; §5 below |
| PT2 exception removed; NOVALUX S + DEMON reaches its window | ✓ `test_fgt_tools.py` (rules windows, designer's own fields) green with the exception gone | `tests/test_fgt_tools.py:273–275` |
| ROM / silent ROM md5s | ✓ | §1 |
| reversed-pace swap "built explicitly" | ✓ fair (§3) | `tests/fgt_lines_cases.py:363–383` |
| "both pairs hold the same top speed (929/256)" (HARD RC3) | **partial**: car 1/car 2 929/929; car 3/car 4 929/918 (+1.2 %). The conclusion stands (D2) | `field_design.Tables.car` on the build's stats |
| HARD RC3: no rival-on-rival pass in six races | ✓ in the one HARD RC3 race run here (`rr 0`) | §5 |

### Tests re-run (verbatim summary lines)

| module / selection | result |
|---|---|
| `tests/test_fgt_tools.py` | `======================== 19 passed in 242.04s (0:04:02) ========================` |
| `tests/test_forge_gt_laptimes.py` | `======================== 12 passed in 958.05s (0:15:58) ========================` |
| `tests/test_forge_gt_race_rules.py` | `================== 1 failed, 21 passed in 1362.26s (0:22:42) ===================` (the known PRO TROPHY 2 grid-order red, the same laps to the hundredth as int5's record: measured `[41.13, 42.47, 40.8, 40.8, 33.47]` / designed `[41.03, 41.95, 39.8, 40.8, 33.45]`) |
| round4: `test_the_player_starts_where_the_last_race_finished[2]` (SV_LAST 2, event 0 — the parameter is the last place, not an event), `test_a_player_on_pole_or_mid_grid_does_not_break_the_start[7-3-False-True]` (PRO TROPHY 2 HARD mid-grid), `test_hard_is_not_won_with_the_starting_purse[2]` (ROOKIE CUP 3), `test_sakuras_bus_stop_cannot_be_cut_or_run_wide` | `======================== 4 passed in 426.63s (0:07:06) =========================` (purse: 3rd; bus-stop: braked best 455, quickest held line off the tarmac 15+ ticks 487) |
| `tests/test_forge_gt_engine_audio.py` (in a copy of the tree) | `49 passed in 2489.73s (0:41:29)` |
| the four red lines tests (grind `[5]`, let-by `[11-4]`, held-up swap, contact hold) | `======================== 4 failed in 1045.26s (0:17:25) ========================` — each with the failure int5 recorded (§4) |

## 3. The test changes, against the code

**Engine-audio A/B re-alignment — fair, not weakened.** The budget test
(`:1007–1047`) used to require identical command lists, each within a frame,
values equal or within 34 near a load. It now cuts the race at each song's
loader ready (each build's own; `load_segments`, `:1095–1110`, which still
asserts every load is REQUESTED on the same frame and its ready at most a
frame apart), requires each segment's tail to be identical in frame, command
and value, and allows a head only within 40 frames of the ready, compared
aligned by the ready offset (same relative frame, same command, values equal
or a fade step apart), plus at most `|a0 − b0|` extra MUSIC_VOL steps, only
from the build ready earlier. The relative-frame match is stricter than the
old ±1; the one loosening (extra fade steps) is bounded by the handshake
offset and justified by a measured case (int3/int4 NTSC ROOKIE CUP 1: ready 8
/ 9, one more fade step on 29). A command added, dropped, reordered or
re-valued anywhere but a ≤40-frame head after a load still fails. The notes
test compares counts and labels per segment from each build's ready; the
only note excused is one at or after the last frame both builds ran
(`:1197`, `x[0] < m - 1`) — it excuses relative frame m−1 as well as m, one
frame more than the docstring says, harmless at the ±1-frame tolerance the
test already grants. The torn-pointer fix (`:1128–1139`) reads the label on
the next frame only when that channel read no further note, so the pointer
is settled; applied identically to both builds — a measurement fix, not a
tolerance. The traces here: NTSC ROOKIE CUP 1 loads `(8, 8)` / `(8, 9)`,
song starts `[11, 6155, 6488] / [12, 6155, 6488]` — exactly the handshake
case the change is for.

**race_rules grid order — fair update; it now catches a real field defect.**
The old test asserted grid order = pace order; phase 2's rule 5 deliberately
sets car 1 behind a slower car 2 and car 3 behind a slower car 4. The new
assertion (`:430–446`) checks the measured flying-lap order equals the
DESIGNED order (`field_design.flying`), cars more than 0.1 s apart, pole
quickest, car 1 < car 2 and car 3 < car 4. Because a flying lap is lap 2,
that order holds only if the held-up cars have got by during lap 1 — so the
test also asserts the passes rule 5 designs for, which is exactly what fails
on PRO TROPHY 2 (D2). Not weakened.

**Reversed-pace swap — fair, and the stronger construction.** The pairwise
swap (1↔5, 2↔4) reversed only a pace-ordered field; on phase 2's fields it
left near-quickest paces on pole. The new deal (`fgt_lines_cases.py:363–383`)
ranks the five paces by a lap alone on INSIDE and deals quickest to the back.
The test's assertions (`test_forge_gt_lines.py:562–593`) are unchanged
(docstring only). A full reversal asks more passes of the kernel than the
pairwise swap did, so it is not a weakening. One caveat: with lines by grid
place the lap alone on each car's own line is not monotone (`alone {1: 61.8,
2: 66.13, 3: 63.93, 4: 64.2, 5: 65.5}` on the GRAND FINAL), so the deal can
put two cars 0.4 % apart on their own lines next to each other — the let-by
red (D5).

**SPORT EXHAUST, the asset window, the lines Floor** — fair: each now reads
the source of truth (the catalogue, the allocator's own refusal, the build's
meta) instead of a literal. The asset-window floor fell from "16 KB still
fits" to "≥ 4 KB left, half of it fits": acceptable for a test whose subject
is the refusal, but the ROM's asset space (15,972 B below FARCODE) is now a
budget to watch (D10).

**`test_fgt_tools.py` RULE_EXCEPTIONS** — the PRO TROPHY 2 exception removed
with the field that no longer needs it; the window test is green, so the
removal is earned.

## 4. The five reds and HARD RC3's zero passes, classified

Data common to D2: each held-up pair of every field, from the build's own
bytes (rival AITOP, the lap alone on its grid line, and on how many stations
the quicker car's target pace is above the slower's):

| field | car 1 > car 2 (top speeds; stations quicker) | car 3 > car 4 | rival passes in whole races |
|---|---|---|---|
| NORMAL ROOKIE CUP 3 (SAKURA) | 830 / 809 (+2.6 %); 532 of 574 | 833 / 813 (+2.5 %); 546 of 574 | 2–4 a race (record), 2 here |
| NORMAL PRO TROPHY 2 (SAKURA) | 1113 / 1093 (+1.8 %); 528 of 574 | **1093 / 1085 (+0.7 %); 46 of 574** | 1 a race (record and both races here: car 1 gets by, car 3 never — laps 41.98, 40.80, 40.80 behind car 4's 42.27, 40.80, 40.78) |
| HARD ROOKIE CUP 3 (SAKURA) | **929 / 929 (0 %); 44 of 574** | **929 / 918 (+1.2 %)**; 574 of 574 | **0** (record: six races; here: one, `rr 0`, car 1 48.63 behind car 2's 48.47, car 3 47.15 behind car 4's 47.12) |
| HARD PRO TROPHY 2 (SAKURA) | 1251 / 1203 (+4.0 %) | 1258 / 1203 (+4.6 %) | 2 a race |

SAKURA RING is flat out for both cars of a pair on ~530 of its 574 stations;
where the top speeds are equal (or within the kernel's 1.56 % "genuinely
quicker" bar, `fgt_lines.asm:3197–3222` `fgtl_asks`), the quicker car's
2–2.5 % a lap lives in the bus-stop, which has no passing window. On this
circuit the pairs with ≥ 1.8 % top speed pass; those with ≤ 1.2 % never do.

| red | class | evidence | remedy (no rival-AI change) |
|---|---|---|---|
| race_rules grid order on PT2 | **real behaviour; breaks the design's own rule 5, not an owner decision** (rivals still pass once a race in PT2) | car 3 / car 4 table above; the pair never passes in three whole races and the parked run | field rule in `field_design.py`: on a circuit where both cars of a held-up pair are flat out on ≥ 80 % of stations, the passer's AITOP ≥ the held car's × 1.02 (above the 1.56 % ask bar with margin). NORMAL has `PASSABLE` against the stock car (`field_design.py:105`) but nothing between the paired rivals. Re-design PT2 NORMAL with it; the test stays as is |
| HARD RC3 zero passes | **real behaviour; acceptable against the owner's "some of the time"** (rivals pass in 22 of the 24 events-and-settings; the HARD GRAND FINAL has none either, phase 2), but it misses the design's rule 5 | table above; HARD has no top-speed cap or pair rule at all (`field_design.py:288`, `cap = None if hard`) | the same pair rule, applied on HARD; re-design HARD RC3. Separately, five HARD fields do not have the rule-5 shape at all (car 3 slower than car 4 on STREET CUP 2, PRO TROPHY 1, WORLD GP 1 and 2, GRAND FINAL; car 1 slower than car 2 on WORLD GP 2 and the GRAND FINAL — `HARD_TARGETS` can't be met under the pole-car floor): record it, and have the designer report when a target shape is not met |
| lines let-by `[11-4]` | **test construction** (the proxy measure), with a marginal real lift | the asker: rival 3 63.93 s on MIDDLE vs rival 4 64.20 s on INSIDE (0.4 %, the test's own-line proxy), 1.6 % by the kernel's measure (both on the asker's line). Three lifts by rival 4 for rival 3: 259, 259 and **543** ticks (the test allows 480), 4 passes aborted 3-on-4 before it got by. Only arises in the constructed reversed grid (D5) | assert "genuine" with the kernel's own measure (lines_model on the asker's line, ≥ 1.56 %), and have the swap deal avoid two cars within ±0.5 % of the ask bar next to each other on the grid; keep the 8 s lift bound and see if it still trips |
| reversed-pace swap crawl 93 > 90 | **real behaviour, acceptable** (3 ticks, 0.05 s over; every pass the test asks for was made, no contact, no wheel off) | crawl by car `{'1': 89, '2': 93, '3': 0, '4': 78, '5': 71}`; final order `[1, 5, 4, 3, 2]` | instrument whether the crawl ticks coincide with a let-by lift (CF_LET), which the 8 s lift bound already governs; if so exclude them from the crawl reading. Not proven here — no per-tick trace was taken |
| contact hold, "blind through the hold" | **test construction** | re-run of `fgt_lines_cases.py bump 5`: three placements, all at `gap 3` — the far edge of `fgtl_seek`'s "one to three stations ahead" window (`fgt_lines.asm:3238–3252`). Two follow car 5 (CF_FOL 11) from the second tick; the third (rival 4, station 310) never sees it (CF_FOL 0 for all 7 hold ticks), closes at most 12/256 texel a tick (the test's own bound is 16), 0 contacts, nearest 39 texels. A car placed at the window's edge drops out as soon as the car ahead crosses a station first | place at gap 1–2 (inside the window), or assert CF_FOL only while the car ahead is within the window |
| grind `[5]`, 2 of 4 placements | **test construction** | `track 5: only 2 placements`; the placements wait (`fgt_lines_cases.py level`, up to 90 s) for field states phase 2's GRAND CIRCUIT paces reach less often; the int5 record: the two made had 0 contacts; GRAND CIRCUIT's lines did not change in phase 2/int4/int5 | widen the placement search (more meets / longer wait) so it reaches 3 placements; the contact assertion is unchanged |

## 5. The shortcut invariant

### SAKURA RING's bus-stop (independent probe, ROM 5824a5b0)

Same car as the test (SPARRA RS + TURBO KIT + RACE MANIFOLD, top 988), the
same start (waypoint 75 at top speed) and finish (waypoint 107), rivals
parked; my own controller code, a wider search than the test's: field_sweep's
five drivers as they drive and late15 with its throttle held; 22 held-throttle
aims (2 or 3 waypoints ahead, −32…+24 texels); 60 braked runs (brake to 62–78
% of top speed from waypoint 85 or 87 to the bus-stop's end, aims −16…+12).
Off the road = ticks with the surface under the car ≥ grass.

| class of run | best | ticks off the road |
|---|---|---|
| fully on the tarmac (0 ticks off) | **458** (braked to 652 from 87, on the line) | 0 |
| clipping the run-off strip (1–14 ticks off) | 451 (held, 2 ahead, +4 texels) | 6 |
| off the tarmac (≥ 15 ticks off: cut, wall-scrape, wide) | 464 (held, 3 ahead, +4) | 21 |
| field_sweep's drivers | late15 527, late 544, sweep 566 | 0 |

**The invariant holds for every real cut**: every line with 15 or more ticks
off the tarmac is slower than the best fully-on-tarmac run (464 against
458; the test's own 487 against 455). Nothing was left on a wall. But the
quickest lines of all — 451 here, 449 in the test's run order, both with
the throttle held — spend 6–9 ticks on the 6-texel strip past the kerb, and
beat every braked line either probe found by 4–9 ticks (0.07–0.15 s). See
D3.

### The other five circuits

A static screen first: every chord between two centre-line waypoints (2–30
apart) that crosses no wall and leaves the tarmac, timed as a lower bound
with the kernel's grass drag (−5/256 a tick above the cap 563,
`fgt_game.inc`; instant recovery on tarmac) against the path's advised
speeds. Its top candidate on each circuit was then driven on the emulator
with an AEGIR LM at its ceiling (top 1373, the case a grass cap punishes
least), from 8 waypoints before to 8 after: the five drivers, 14
held-throttle aims, 18 braked runs (RED MESA: a second, finer probe, 128
runs in all).
NEON HARBOR had no wall-free chord (its walls).

| circuit (waypoints) | best on tarmac | best off tarmac | verdict |
|---|---|---|---|
| SUNSET BAY (128–149) | 216 | 231 (95 off) | tarmac quicker ✓ |
| PINE RIDGE (146–166) | 262 (sweep) | 303 | tarmac quicker ✓ |
| GRAND CIRCUIT (153–173) | 266 | 320 | tarmac quicker ✓ |
| GRAND CIRCUIT (103–123) | 270 | 352 | tarmac quicker ✓ |
| **RED MESA (85–105, the chicane)** | **210** (braked to 947 from 92) | **175** (held, 4 ahead, +4 texels; 30 ticks off, least speed 1032) | **off-tarmac 35 ticks (0.58 s) quicker** ✗ |

On RED MESA, four held-throttle lines through the chicane's run-off (175, 180,
196, 198 ticks; 30–50 off) beat all 40 runs that stayed fully on the
tarmac; the drivers manage
249–268. This is the SAKURA complaint ("rip through without slowing down")
on another circuit, and it is not new: RED MESA's floor did not change in
phase 2, int4 or int5. Only the one candidate a circuit was driven; this is
a screen, not a proof that the other four have no cut.

## 6. Visual check (from the int5 ROM, md5 printed by the script: 5824a5b0…)

Saved to the resume folder's `audit1_shots/` and viewed:

- `busstop_wp084…`, `wp088`, `wp091`, `wp094`, `wp097`, `wp100` — ROOKIE CUP
  3, SPARRA RS + 2, field_sweep's late driver, through the bus-stop: tarmac,
  red-white kerbs, the white barriers past the kerb strip on the outside and
  inside, nothing out of place; speeds 988 → 478–487 → 651 (the late driver
  brakes to the advisory).
- `results_0..5` — ROOKIE CUP 1 won with an AEGIR LM at its ceiling: the lap
  board lists LAP 1 0'40"85 and LAP 2 0'36"73 (the quicker in gold), TOTAL
  1'17"58, PERSONAL BEST and COURSE RECORD both 0'36"73 (initials AAA), the
  NEW PERSONAL BEST / NEW COURSE RECORD banners, and YOU FINISHED 1ST, PRIZE
  1500. The BG3 text rows read the same.

## 7. Balance spot-checks (whole races on 5824a5b0, one each)

Chosen for risk: the binding rows on the re-designed SAKURA fields with the
smallest margins or the broken pace order.

| row | why | record | here |
|---|---|---|---|
| HARD ROOKIE CUP 3, the earnings model's build (SPARRA RS + 10 parts), late | the smallest margin on a binding HARD row (HARD_WIN 1.5) | won by 1.8, 0 passes | **won by 1.78, rr 0** ✓ |
| NORMAL PRO TROPHY 2, MERIDIAN GT at its ceiling, late | binding; the field whose designed pace order fails | won by 2.3, 1 pass | **won by 2.27, rr 1** ✓ |
| NORMAL PRO TROPHY 2, stock MERIDIAN GT, sweep | binding "stock 2nd" on the same field | 2nd, +4.3 | **2nd, +4.33, rr 1** ✓ |
| NORMAL ROOKIE CUP 3, stock SPARRA RS, sweep | binding "stock 2nd" | 2nd, +5.6 | **2nd, +5.55, rr 2** ✓ |

All four reproduce. The binding owner decisions hold on these rows; car 3's
laps in both PRO TROPHY 2 races repeat car 4's to the hundredth (D2).

## 8. Deviations

| id | severity | finding | recommendation |
|---|---|---|---|
| D1 | **HIGH** | RED MESA's chicane (waypoints 85–105): a held-throttle line over the run-off is 35 ticks quicker than the best of 40 fully-on-tarmac runs (128 tried; AEGIR LM at its ceiling). Breaks "no shortcut faster than the tarmac". Pre-existing, outside int5's diff. | **fix**, in its own track sprint: measure with the class cars of STREET CUP 2 and WORLD GP 1 too, then the SAKURA remedy (a walled kerb strip or a deeper run-off) and a test like the bus-stop's. Re-screen the other circuits' next candidates |
| D2 | MEDIUM | Held-up pairs on SAKURA RING that cannot pass: NORMAL PT2 car 3/4 (+0.7 % top) and HARD RC3 both pairs (0 %, +1.2 %). Source of the race_rules red and of RC3's zero passes. The int5 record names the mechanism but not that HARD has no pair rule at all; five other HARD fields lack the rule-5 shape | **fix** in `field_design.py` (a pair top-speed rule above the ask bar on flat-out circuits, NORMAL and HARD), re-design NORMAL PT2 and HARD RC3, re-race their rows; record the HARD fields whose shape is not met |
| D3 | LOW | The bus-stop record (balance §2, line 212) says the quickest held line "stays on the tarmac — … 9 ticks on the kerb's strip"; those ticks are on the run-off past the kerb (surface ≥ grass, the test's own off-road reading). Such lines (451/449) beat every braked line found (455–458) by 0.07–0.15 s. The test exempts lines under 15 ticks off (`test_forge_gt_round4.py:651, 667`) | **fix the wording**; **defer** the call to the owner: either accept a sub-0.2 s run-off clip as a racing line (and say so), or paint the strip as run-off that drives as road (surface 6), or tighten the exemption — in each case strengthen the braked reference (a finer brake search, or a held line with 0 ticks off) |
| D4 | LOW | grind `[5]` red: 2 of 4 placements (construction) | **fix the construction** (more placements tried) |
| D5 | LOW | let-by `[11-4]` red: the own-line proxy flags an ask the kernel rightly made at 1.6 %; one lift of 543 ticks | **fix the test's measure**; then re-judge the 543-tick lift |
| D6 | LOW | swap crawl 93 > 90 | **accept** pending the CF_LET instrumentation; do not change the AI |
| D7 | LOW | contact hold red: placements at the seek window's edge | **fix the construction** (gap 1–2) |
| D8 | LOW | `test_the_quick_cars_hold_the_inside_and_the_slow_ones_go_wide`'s docstring still says the two front cars are "every field's quickest"; under rule 5 car 4 (INSIDE) is slower than car 3 (MIDDLE) and car 2 (WIDE) slower than car 1 (WIDE) — at odds with the owner's earlier "faster cars hold the inside" and not recorded as a decision | **fix the docstring**; **defer** to the owner whether rule 5's pairs should be across lines this way |
| D9 | LOW | the bus-stop test's runs carry state from the run before (`(2, 8)`: 449 ticks in the test's order, 495 here; the record notes it) | **fix**: reset the car's slip/angle fields between runs, or run each line from a fresh settle |
| D10 | LOW | ROM asset space 15,972 B below FARCODE; the rom0 test now only asks for ≥ 4 KB | **defer**: note in the HANDOFF as a budget |

Not re-verified: the int4 full pass (484 / 14), the lines module beyond its
four reds, frame scans (int5 changed lines only on SAKURA; phase 2 scanned
it), the HARD six-race claim beyond one race.
