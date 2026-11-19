# SUPERFORGE GT — phase 2: balance (the record)

Branch `claude/fgt-phase2`, from `claude/fgt-int3` at `938c733a` (round 4's
race, tuning phase 1 and the engine audio, merged). The rival-AI
remediation-4 was cancelled by the owner: the rivals are int3's, unchanged
(`fgt_lines.asm` untouched). Final ROM `make forge_gt` →
**`ddb6510fc7c87ec005a6fd3faf44f62e`** (4 MB), copied to
`<resume>/builds/superforge_gt_phase2_ddb6510f.sfc`. Paper cuts:
`docs/fgt/dx_paper_cuts_phase2.md`. `<resume>` is the session's resume
folder; `<scratch>` its scratch directory (transient).

The owner's instructions during the sprint, applied: targeted testing (the
sweeps that decide the design; late15 on SAKURA RING and NEON HARBOR
only; no full suites — one integration pass later; frame scans on the
re-baked SAKURA fields and the worst known case); remediation-4 not
merged.

## 0. What changed

| | |
|---|---|
| SAKURA RING | the bus-stop 126 texels deep (was 64), sides 56° (were 45°), R 60 corners as before, walled at its kerbs on both sides — the pocket it encloses and the outside of its bends (the owner's decision: no off-tarmac line beats braking); re-rendered, lines re-baked (§2) |
| Rivals | held to their car's ceilings, the player's (`menu.asm`, the event's start: `mn_caps`; was 15) |
| Catalogue | every part raises a stat its kind promises from any state (A2-2); TURBO KIT 2/1/0/0/0 (A2-7); trims and two stock cars moved so the overlap holds on the best of the bracket with 2 % (A2-1) (§3) |
| Fields | all twelve NORMAL and twelve HARD redesigned by `tools/fgt/field_design.py --design [--hard] --write` against the owner's rules, from the rivals' exact laps and the player's MEASURED solo laps of the builds the rules name, each race's start cost in (§4, §5) |
| HARD | an earnings model (`tools/fgt/builds.py career`) names the build a career plausibly has at each event; the strict xfail is a real assertion (§6) |
| Tools | `builds.py` (the builds from the catalogue), `solo_laps.py` + `solo_laps.json` (measured laps by levels and driver), `field_sweep.py --flying` (a flying lap in half the time) and `--levels`, rival-on-rival pass counting; `field_design_laps.json` retired |
| Tests | A2-2 promises, A2-5, A2-6 console buy-to-ceiling, the overlap on the best of the bracket, the fields the designer's own and inside the rules' windows (exceptions named), SAKURA's bus-stop, round 4's HARD/NEON builds from the catalogue (A2-3) |

## 1. Method

**Solo laps.** A lap is a function of the car's five levels (tuning phase
1's finding, re-confirmed: a level-poked lap equals a pad-bought car's to
the hundredth). `field_sweep.py --flying 1 --levels A/T/G/B/H --driver D`
writes the rows those levels select into the player's car at the green,
parks the rivals, puts the car on the line ten waypoints before the
circuit's slowest bend at its top speed and times one lap from three
waypoints past it: the same lap as `--solo --stop-laps 2`'s flying lap to
±0.04 s (47.75 = 47.75, 51.33 vs 51.37, 71.95 = 71.95) in about half the
wall time — a lap here is ~1x real time and the machine is shared.
`tools/fgt/solo_laps.py` keeps them (`solo_laps.json`, 430 laps), lists
what the designers need (`need`) and writes `tuning_laps.json`.

**The bracket by circuit.** All four drivers (sweep, late, late3, brake)
were measured on 8–15 level sets a circuit first; a driver that never came
within 0.4 % of the quickest was dropped there (`solo_laps.CIRCUIT_DRIVERS`):
SUNSET BAY late3 + late (sweep and brake never quickest), PINE RIDGE sweep +
brake (late and late3 leave the road in the esses, 2–5 % slower); RED MESA,
SAKURA RING, NEON HARBOR and GRAND CIRCUIT all four. The stock class car's
sweep lap is always measured (the careful driver's podium).

**Builds** (`tools/fgt/builds.py`, from the catalogue; "quickest" ranked
TOP, then GRIP, then ACC): STOCK, PLUS2 (the class car's two quickest
parts), CEILING (its whole list), REACH (every car of the event's class or
lower with its PLUS2 pair — round 4's rule; GLACIER X4 and BISON V8 count),
PURSE (the quickest build 12,000 CR buys: the SPARRA RS + WIDE WHEELS), and
HARD's PLAUSIBLE build (§6).

**Race costs.** The first fields, set on solo laps, lost the races they
were designed to be won: from the back of the grid the class car at its
ceiling pays 2–6.5 s more than its solo laps (the standing lap, five cars
to pass), a two-part car 0–1.8 s. `field_design.START_COST` (the ceiling
car on NORMAL, the plausible build on HARD) and `REACH_COST` were measured
per event from whole races of the first design, then two HARD events and
the GRAND FINAL corrected from the second (`a69f9e5d`).

**Whole races** (`field_sweep.py E --laps --car M --parts … [--hard]`,
NTSC, the player at the back of the grid, one race each, frozen copies of
the build): the event's class car at STOCK by the sweep's driver and by the
circuit's quickest bracket driver in it, at PLUS2 and at CEILING by its
quickest bracket driver; HARD's PLAUSIBLE and PURSE builds by theirs;
NEON HARBOR's quickest REACH car; late15 on SAKURA RING and NEON HARBOR
(PLUS2 and CEILING on NORMAL, PLUS2 on HARD). Rival-on-rival passes: every
pair of rivals whose order on the road (lap, station) changed between two
orders each held two seconds — the count `fgt_lines_cases.py swap` uses;
`US_PASSN` (which counts passes on the player too) beside it in the raw
results. The races of an event whose fields did not change between the
second and final design were raced on that build (`df026739…`): its
catalogue and those fields are byte-identical to the final ROM's; HARD
STREET CUP 2, HARD WORLD GP 2 and the GRAND FINAL were raced on the final
build.

## 2. SAKURA RING's bus-stop

**The change.** `art/fgt/tracks/track_defs.py` control points 3..6: the
bus-stop dips 126 texels into the infield (was 64), its sides at slope 3/2
(56°; were 45°), its flat 136 texels as before, its four corners R 60 as
before. The lap is 9,180 texels (was 9,109), 191 waypoints (was 189).
Following the Dog-Leg's precedent: a re-render of the UNCHANGED circuit
first (`render_tracks.py 4`, Blender 4.2.3 headless) matched the committed
`track4_top.png` byte for byte; then the new geometry, the converter's
`--check` OK, the review images (`make_review.py 4`), and the build
re-bakes the lines and stations (the bake's own on-tarmac check passed).
Renders: `<resume>/sakura_s_curve/before_*`, `after_*`,
`before_after_bus_stop.png` (the bus-stop cropped, before above, after
below).

**How it was measured.** The car the owner named — the SPARRA RS with its
best two parts (`builds.plus2`: TURBO KIT + RACE MANIFOLD on the final
catalogue; the probes ran 4/4/4/4/8, the int3 catalogue's pair) — put on the
racing line 13 waypoints (~620 texels) before the bus-stop at its top
speed, facing along the line, the rivals parked away, and driven to the
waypoint 9 past it (`<scratch>/sprobe.py`, frozen builds):

* **late15 as it drives** (field_sweep's own driver: brakes as late does,
  carries 15 % over the line's advised corner speed) and **late15 with its
  brake never pressed** (its own steering, the throttle held);
* **fifteen flat-out aims** (2, 3 or 4 waypoints ahead; on the line and 8
  or 16 texels either side; the throttle held).

| bus-stop | late15 as it drives | late15, throttle held | best of 15 flat-out aims | flat-out aims that stay on the road |
|---|---|---|---|---|
| before (64 deep, 45°) | 483 ticks, 0 off the road, min 502/256 (118 km/h) | **457** ticks (26 quicker), 56 off, min 72 km/h | **353** ticks, 3 off, min **974**/988 (228 of 232 km/h) | the best one (3 ticks on the kerb's grass) |
| after (126 deep, 56°) | **533** ticks, 0 off, min 502 (118 km/h) | 654 ticks (**121 slower**), 222 off, stuck (min 2) | 444 ticks, **96 off**, min 558 (131 km/h: the grass's cap) | **none** (97–332 ticks off each) |

(The windows differ — the new bus-stop is 71 texels longer — so compare
within a row.) The speed trace: `<resume>/sakura_s_curve/speed_trace_late15.png`
(late15 as it drives and held, before and after); the per-tick traces are
the JSON beside it.

* **Before**, holding the throttle was 26 ticks QUICKER than late15's
  braking, and the best flat-out line kept 228 of 232 km/h through it: the
  owner's "rip through without slowing down", measured.
* **After**, late15 with the throttle held is 121 ticks (2.0 s) slower than
  braking and ends stuck in the run-off; every one of the fifteen flat-out
  aims leaves the road, and the best of them is slowed to the grass's cap
  (131 km/h): no line takes it flat.
* **The minimum speed** of SPARRA+2 with late15 is 502/256 texel a tick
  (118 km/h) before and after: the scripted drivers brake to the line's
  ADVISED speed, which comes from the centre line's R 60 corners, the same
  in both. That is why late15 "braked" before too — needlessly: the held
  throttle shows it did not have to.

**Not kept** (measured, the record of the search): 162 deep / R 60
(late15 held 871 vs 563 — the same verdict, a harsher bend); 162 deep / R 140
(the best flat aim 431 ticks with 24 off, min 3.2 texels a tick: still
nearly flat); 144 deep / R 100 (every flat aim off the road, as kept). The
kept one is the smallest change of the four that removes every flat line,
and its corners keep the circuit's R 60.

**What it does not do.** A flat-out line that cuts the grass between the
bends (the best aim, 96 ticks off at the grass's cap) is quicker than the
scripted drivers' braking (444 vs 533 ticks): they brake to the centre
line's advisory, a careful 118 km/h. A clean braked line on the tarmac was
not found by the probe's simple controllers either (they too cut the
grass). The grass cap (132 km/h on NORMAL, 96 on HARD) is what punishes a
cut — not enough: the owner's decision was a wall (below).

**The first fix missed the point** (the owner, at wrap-up). The
complaint was the CUT across the grass between the bends, and the table
above shows it still open after the deepening: a flat-out cut over the
grass, 444 ticks, against late15's braking, 533. The first fix measured the
scripted drivers' braking (late15 brakes to the centre line's advisory
whatever the geometry), not the shortcut.

**The wall** (the owner's decision). The pocket the bus-stop encloses —
inside the centre line from the first corner to the last, closed by the
chord between them — is walled off past its kerb: `scene_core.Fields`
`pockets` (control points 3..6, strip 6 texels: the kerb; a first try at a
12-texel run-off strip left a near-clean flat line, 427 ticks), set in
`track_defs.py`. Car and wall physics unchanged; the deepened bus-stop kept
(the wall follows its inside and reads as a walled infield). Re-rendered
(Blender 4.2.3), `tracks_convert --check` OK, review images redrawn, the
lines re-baked (the bake's own check: every line and lane 6+ texels on the
tarmac — rivals have no wall physics and never touch it). Renders:
`<resume>/sakura_s_curve/wall_before_*` (deepened, no wall),
`wall_after_*`, and `before_after_wall_bus_stop.png` (int3 above, the final
below).

Measured on the final build, the SPARRA RS + TURBO KIT + RACE MANIFOLD
(6/4/4/4/7), from top speed 620 texels before it:

| run | ticks | wall ticks | off the road | least speed |
|---|---|---|---|---|
| late15 as it drives (braking) | **527** | 0 | 0 | 502 (118 km/h) |
| late15, throttle held | 1,038 | — | 532 | 0 (rescued) |
| braked, to 680 from two waypoints before, aiming two ahead | **455** | 0 | 3 | 667 |
| flat out into the pocket (aims 8–32 texels to its side, 2–3 ahead: the cut and the wall-ride) | **510**–976 | 18–238 | 6–296 | 0–413 |
| flat out wide onto the OUTSIDE run-off (aims +8/+16, 3 ahead) | **430**, 455 | 5, 7 | 31, 77 | 551, 567 |
| flat out aiming 4 ahead | not through in 1,500 ticks (pinned on the wall, the rescue putting it back where the aim drives it in again) | | | |

- The cut is closed: every flat-out aim into the pocket is at least 55
  ticks slower than the braked run (510 against 455) and 1–9 s slower than
  late15's braking; late15 held loses 8.5 s.
- No one is stuck for good: a car pinned square on the wall is put back on
  the line by the automatic rescue (1.5 s going nowhere); every aim a
  driver would steer gets through.
- Not closed by the pocket wall alone: a flat-out line that ran wide onto
  the OUTSIDE run-off at the grass's cap was 25 ticks quicker than the best
  braked run (430 against 455) — closed next, below.

**The outside too** (the owner: no off-tarmac line through the bus-stop
may beat braking). The ground nearest the bus-stop's own stretch of centre
line is walled past the same kerb strip on both sides (`scene_core.Fields`
pockets: the outside of both bends and the flat as well as the pocket);
re-rendered, `tracks_convert --check` OK, the lines re-baked (the bake's
on-tarmac check passed; rivals have no wall physics). Renders:
`<resume>/sakura_s_curve/wall2_*` and `before_after_wall2_bus_stop.png`
(int3, the pocket wall, the final). Measured on the final build:

| run | ticks | wall ticks | off the road |
|---|---|---|---|
| best braked run (to 680 from two waypoints before, aiming two ahead) | **455** | 0 | 3 |
| quickest flat-out line (on the line, aiming two ahead) | 487 | 29 | 6 |
| flat out wide (+8..+24, 2–3 ahead) | 495–1,098 | 29–221 | 21–325 |
| flat out into the pocket / wall-scrape (−8..−32) | 510–971 | 18–234 | 8–290 |
| late15, throttle held | 532 | — | 5 |
| late15 braking (the advisory's 118 km/h) | 527 | 0 | 0 |

Every off-tarmac or wall-contact line is slower than the best braked run;
the smallest margin is **32 ticks (0.53 s)** (487 against 455, in the
probe and again in the test). One held line — aiming 8 texels out, two
waypoints ahead, no wall — took 449 ticks in the test's run order (495 in
the probe's, where it hit the wall: a run's first ticks carry the last
run's state), 6 under the best braked run the probe's simple controller
found. *Corrected in int6 (the int5 audit-1 D3):* this line does NOT stay
on the tarmac — its 9 ticks are on the run-off strip past the kerb, grass
under the car (the test's own off-road reading, surface ≥ grass), so under
the owner's rule it is a shortcut, not a racing line. It is still open
after int6 (measured from one state it is 451 against a best clean 457,
and a braked line over the strip onto the wall 440: §7, "int6"). Every
aim a driver would
steer (2–3 waypoints ahead) drives off the wall and rejoins; an aim held
four waypoints ahead pins the car on a wall, where the automatic rescue
puts it back on the line (and that aim drives it back in). The test:
`test_sakuras_bus_stop_cannot_be_cut_or_run_wide` (every held line off the
road 15 ticks or more at least 15 ticks slower than the best braked run;
every held line through): `1 passed, 34 deselected in 214.13s`.

## 3. The tuning calibration (tuning audit-2 A2-1..A2-7)

- **A2-1** — the class overlap on the BEST of the bracket per car with 2 %:
  every C/B car at its ceiling laps inside the next class's stock band, at
  least 2 % slower than its quickest stock car; never quicker than any stock
  car two classes up; a maxed A car at most 0.5 % quicker than a stock
  AEGIR LM; the AEGIR LM with its works parts the quickest everywhere. To
  get there: the class-C list's TOP sum 3 (was 4: the SPARRA RS and PICO 13
  at their ceilings TOP 4), the HALCYON C's stock TOP 3 (was 4: the
  slowest B car opens the B band upward), the GLACIER X4 trimmed TOP 1 too.
  Three circuits (SAKURA RING left the table with its new bus-stop).
  Margins on the quickest stock car of the next class: C maxed +3.4…+8.2 %,
  B maxed +2.1 % (HALCYON C, PINE RIDGE)…+7.0 %; A maxed vs the stock AEGIR
  LM −0.3 % (NOVALUX S, RED MESA)…+3.0 %. The table (best driver in
  brackets) is design.md §1.1's, from `tools/fgt/tuning_laps.json`:

| car | SUNSET BAY stock / maxed | PINE RIDGE stock / maxed | RED MESA stock / maxed |
|---|---|---|---|
| PICO 13 | 54.35 (late3) / 46.42 (late) | 71.47 (brake) / 64.28 (sweep) | 53.08 (late) / 44.33 (late) |
| SPARRA RS | 51.18 (late) / 46.32 (late) | 68.78 (sweep) / 64.75 (sweep) | 49.93 (late) / 44.27 (late) |
| HALCYON C | 48.68 (late) / 41.27 (late3) | 66.02 (sweep) / 56.23 (brake) | 47.07 (late) / 38.43 (late) |
| BISON V8 | 44.78 (late3) / 40.62 (late3) | 62.35 (sweep) / 56.62 (sweep) | 40.98 (late3) / 37.08 (late3) |
| GLACIER X4 | 46.12 (late3) / 41.12 (late3) | 61.87 (brake) / 56.42 (sweep) | 44.42 (late) / 38.30 (late) |
| MERIDIAN GT | 42.18 (late3) / 38.08 (late) | 57.43 (brake) / 53.23 (brake) | 38.65 (late) / 34.28 (late) |
| NOVALUX S | 39.60 (late3) / 37.27 (late) | 55.07 (brake) / 52.43 (brake) | 35.93 (late3) / 34.03 (late) |
| AEGIR LM | 36.97 (late) / 36.18 (late3) | 51.70 (brake) / 50.68 (sweep) | 34.13 (late3) / 33.02 (late3) |

- **A2-2** — every part raises a stat its kind promises from any state of
  the rest of its list (`gen_game_data.PROMISES` / `check_promises`,
  asserted by the generator; `test_every_part_raises_a_stat_its_kind_promises_whatever_was_fitted_before`;
  on the console `test_a_trimmed_car_bought_to_its_ceilings_part_by_part`,
  the four trimmed cars, trimmed-stat parts bought last). Lines: SPORT
  EXHAUST 1/0/0/0/1 (was 0/1/0/0/1), CLOSE RATIOS and LIGHT FLYWHEEL
  1/1/0/0/0 (were 0/1/0/1/0, 0/1/0/0/1: every TOP part carries ACC),
  WIDE WHEELS 0/0/1/1/0 and SPORT TYRES 0/0/1/2/0 (tyres carry BRK). The
  NOVALUX S's stock ACC 8 (was 9: with the A list's ACC 4 its ceiling would
  pass the AEGIR LM's 12).
- **A2-3** — `HARD_PURSE`, `ALLOUT_REACH`, `HARD_UPGRADED` are gone from
  `test_forge_gt_round4.py`: the builds come from `builds.py` and their
  drivers from the measured laps.
- **A2-4** — `forge_gt.inc`'s save-version comment ("the part lines
  changed"; no version bump: every part stays on its list, a mask names the
  same parts).
- **A2-5** — the FITS exemption on the tune shop's page only.
- **A2-6** — the console test above.
- **A2-7** — TURBO KIT 2/1/0/0/0 (the RACE MANIFOLD stays 1/1/0/0/0).

Final ceilings (stock → ceiling): PICO 13 2/1/3/3/5 → 10/4/5/7/9; SPARRA RS
3/2/4/4/7 → 11/4/5/8/11 (trim TOP 1 GRIP 1); HALCYON C 4/3/5/5/6 →
9/7/9/9/10; BISON V8 6/6/4/4/3 → 11/8/8/8/7 (TOP 2); GLACIER X4 6/4/7/6/6 →
11/7/9/10/10 (TOP 1 GRIP 2); MERIDIAN GT 7/7/8/7/8 → 11/10/10/9/9; NOVALUX S
8/9/9/8/8 → 12/10/11/10/9 (TOP 2); AEGIR LM 11/10/12/11/10 → 12/11/13/12/11.

## 4. Rivals at their ceilings

`menu.asm`'s event start: a rival's level = stock + its tune step, clamped
at `fgt_car_ceil` of its model (`mn_caps`), the player's own ceilings;
`field_design.rival_levels` mirrors it and `test_each_setting_races_its_own_field`
(round 4) reads the race's rows against it. ROM0: 2,504 B free (int3
2,509). The consequence: an AEGIR LM at its ceiling with the ACE laps no
quicker than the player's STOCK AEGIR LM on SUNSET BAY, so the late events'
pole cars use round 4's quicker-cornering drivers (SURGE … MANIAC, corner
shares 1.06–1.20) now allowed on every circuit; on SAKURA RING's new
bus-stop even an AEGIR LM with the MANIAC (33.37 s) cannot reach PRO TROPHY
2's window (33.38–33.50): recorded as an exception. (int5: an artefact of
the stale-floor bake, §7 "int5"; on the re-baked lines a NOVALUX S with the
DEMON laps 33.45, inside the window, and the exception is gone.)

## 5. The fields, by the owner's rules

`field_design.py` (its docstring states them). NORMAL: the pole car
between `lo` (the class car at its ceiling ahead at the flag by CEIL_WIN
1.5 s, its race cost in) and `hi` (a reach car ahead by no more than
REACH_WIN 2.5 s with its own cost in; the stock car's sweep lap 0.8 %
slower; on NEON HARBOR every reach car behind by ALLOUT_WIN 0.5 s); the
middle of the window, or — where it is empty — `lo` (rule 1 first). Cars
1..4: 4.0, 6.5, 1.0, 3.5 % slower than the stock car's sweep lap (car 1 is
held up by car 2, car 3 by car 4: each about 2.4 % quicker than the car it
starts behind; on a flat-out circuit the targets move with the quickest car
the stock car can pass). HARD: the pole car where the plausible build wins
by HARD_WIN 1.5 s with its cost in, the purse's build 1.5 % a lap slower on
the first three events; cars 1..4 at −0.5, +2.0, −3.0, −1.0 %.

Exceptions (`tests/test_fgt_tools.py RULE_EXCEPTIONS`), where the rules
cannot all hold: ROOKIE CUP 1 and 2 (two laps: the PICO 13 at its ceiling
pays 5 s from the back, the SPARRA RS with two parts 0.4 s, and laps within
2 % of it), PRO TROPHY 1 (a NOVALUX S with two parts laps quicker than the
MERIDIAN GT at its ceiling), WORLD GP 2 and the GRAND FINAL (an AEGIR LM with
two works parts is the ceiling car less one BRK level), PRO TROPHY 2 until
int5 (no rival reached the window on the stale-floor bake), PRO TROPHY 3 (no all-out rival laps between
57.38 and 58.31 s); HARD ROOKIE CUP 1 (the purse's bound is on solo laps),
HARD STREET CUP 2 (its race cost puts the pole car inside the stock BISON's
best by 0.05 s a lap), HARD WORLD GP 2 (HARD's money has no AEGIR LM yet:
the plausible NOVALUX S is slower than the stock class car).

## 6. HARD and the strict xfail

The owner's rules: the purse cannot win the early events; each event is
winnable after plausible earnings; the GRAND FINAL by the best car at its
ceiling. The earnings model (`builds.career`): 12,000 CR; before each
event six replays of it finished second (its second prize each); then the
quickest build the money buys — more parts for the car it has, or that car
sold (60 %, its parts lost) for another; then the event won (its first
prize). It runs:

| event | credits in hand | the build it wins with | spent |
|---|---|---|---|
| ROOKIE CUP 1 | 17,400 | SPARRA RS + SPORT EXHAUST, RACE MANIFOLD, CLOSE RATIOS (6/4/4/4/8, 17,300 CR) | 17,300 |
| ROOKIE CUP 2 | 8,200 | SPARRA RS + SPORT ECU, PORT + POLISH, SPORT EXHAUST, RACE MANIFOLD, CLOSE RATIOS, WIDE WHEELS, SPORT SPRINGS (9/4/5/5/10, 24,900 CR) | 7,600 |
| ROOKIE CUP 3 | 10,800 | SPARRA RS + SPORT ECU, PORT + POLISH, TURBO KIT, SPORT EXHAUST, RACE MANIFOLD, CLOSE RATIOS, WIDE WHEELS, SPORT SPRINGS, SPORT PADS, LIGHT SEATS (11/4/5/6/11, 33,700 CR) | 8,800 |
| STREET CUP 1 | 18,800 | BISON V8 + no parts (6/6/4/4/3, 24,000 CR) | 18,120 |
| STREET CUP 2 | 21,480 | BISON V8 + RACE CAMS, BIG DISCS, CARBON PANELS, AERO KIT (8/8/5/6/4, 45,400 CR) | 21,400 |
| STREET CUP 3 | 25,880 | BISON V8 + RACE CAMS, LIGHT FLYWHEEL, RACE COMPOUND, RACE DAMPERS, BIG DISCS, CARBON PANELS, AERO KIT (9/8/8/7/6, 69,600 CR) | 24,200 |
| PRO TROPHY 1 | 38,880 | BISON V8 + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, RACE DAMPERS, BIG DISCS, CARBON PANELS, STRIPPED SHELL, AERO KIT (11/8/8/8/7, 96,100 CR) | 26,500 |
| PRO TROPHY 2 | 59,780 | MERIDIAN GT + RACE CAMS, LIGHT FLYWHEEL, RACE COMPOUND (9/9/10/8/8, 73,100 CR) | 58,700 |
| PRO TROPHY 3 | 58,880 | MERIDIAN GT + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL (11/10/10/9/9, 99,600 CR) | 26,500 |
| WORLD GP 1 | 120,880 | NOVALUX S + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL (12/10/11/10/9, 141,600 CR) | 114,000 |
| WORLD GP 2 | 118,880 | NOVALUX S + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL (12/10/11/10/9, 141,600 CR) | 0 |
| GRAND FINAL | 348,880 | AEGIR LM + QUALI MAP, VENTURI FLOOR, CARBON BRAKES (12/11/13/12/11, 316,000 CR) | 263,200 |

**`test_hard_is_won_with_upgrades`** (strict xfail through tuning phase 1;
XPASSed on int3: a SPARRA RS with five parts, 19,700 CR, won HARD ROOKIE CUP
1 by 0.92 s). Decided from the rule: a build at or above the money the
model gives must be able to win, so that XPASS was the rule working, not a
fault — the model's ROOKIE CUP 1 build (the SPARRA RS + SPORT EXHAUST,
RACE MANIFOLD, CLOSE RATIOS, 17,300 CR of the model's 17,400) is the one
the field is designed to lose to. The test is now a real assertion,
parametrized over ROOKIE CUP 1 and the GRAND FINAL (the AEGIR LM at its
ceiling, asserted to be the model's build there): `US_RES_PLACE == 1` by
the build's quickest bracket driver. Measured: ROOKIE CUP 1 won by 0.98 s
(late3); the GRAND FINAL won by 3.57 s (sweep).
`test_hard_is_not_won_with_the_starting_purse` covers ROOKIE CUP 1, 2 and 3
(the purse's SPARRA RS + WIDE WHEELS: 2nd +3.6 s, 2nd +5.9 s, 3rd +14.7 s).

## 7. The tables

Each cell: place, margin at the flag (s; "won, field not home" — every
rival still out when the results took over, more than the finish hold),
the driver, rival-on-rival passes in the race. AFTER is §1's set; BEFORE is int3 (`38809967…`), cut short (below).

### AFTER (this branch)

#### NORMAL

| event | stock | plus2 | ceiling | reach | late15 |
|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY) | 2nd, leader +6.0 (sweep; 1 passes) | 2nd, leader +1.5 (late3; 1 passes) | won by 3.8 (late; 1 passes) | won by 2.3 (late3; 1 passes) |  |
| 1 ROOKIE CUP 2 (PINE RIDGE) | 2nd, leader +5.9 (sweep; 2 passes) | 2nd, leader +1.3 (brake; 2 passes) | won by 1.7 (sweep; 2 passes) | won by 2.2 (sweep; 2 passes) |  |
| 2 ROOKIE CUP 3 (SAKURA RING) — int5 | 2nd, leader +5.6 (sweep; 2 passes) | won by 1.6 (late; 2 passes) | won by 2.0 (late; 4 passes) |  | ceiling: won by 2.4 (late15; 4 passes)<br>plus2: won by 1.9 (late15; 2 passes) |
| 3 STREET CUP 1 (NEON HARBOR) | 2nd, leader +34.0 (sweep; 2 passes) | 2nd, leader +13.6 (late; 2 passes) | won by 4.9 (late; 2 passes) | 2nd, leader +2.3 (late; 2 passes) | plus2: 2nd, leader +8.8 (late15; 2 passes)<br>ceiling: won, field not home (late15; 2 passes) |
| 4 STREET CUP 2 (RED MESA) | 2nd, leader +2.3 (sweep; 2 passes) | 2nd, leader +2.3 (sweep; 2 passes) | won, field not home (late3; 2 passes) |  |  |
| 5 STREET CUP 3 (GRAND CIRCUIT) | 2nd, leader +3.9 (sweep; 2 passes) | 2nd, leader +1.5 (sweep; 2 passes) | won, field not home (sweep; 2 passes) |  |  |
| 6 PRO TROPHY 1 (SUNSET BAY) | 2nd, leader +4.5 (sweep; 2 passes) | 2nd, leader +1.6 (late3; 2 passes) | won by 3.7 (late; 2 passes) | won by 5.1 (late3; 2 passes) |  |
| 7 PRO TROPHY 2 (SAKURA RING) — int5 | 2nd, leader +4.3 (sweep; 1 passes) | 2nd, leader +1.2 (late; 1 passes) | won by 2.3 (late; 1 passes) | 2nd, leader +0.1 (late; 1 passes) | ceiling: won by 2.6 (late15; 1 passes)<br>plus2: 2nd, leader +0.9 (late15; 1 passes) |
| 8 PRO TROPHY 3 (NEON HARBOR) | 2nd, leader +20.1 (sweep; 2 passes) | 2nd, leader +0.6 (late; 2 passes) | won by 3.6 (late; 2 passes) | 2nd, leader +0.6 (late; 2 passes) | plus2: 2nd, leader +0.7 (late15; 2 passes)<br>ceiling: won, field not home (late15; 2 passes) |
| 9 WORLD GP 1 (RED MESA) | 2nd, leader +1.4 (sweep; 2 passes) | won by 1.3 (late; 2 passes) | won by 4.3 (late; 2 passes) |  |  |
| 10 WORLD GP 2 (PINE RIDGE) | 2nd, leader +0.8 (sweep; 2 passes) | won by 1.1 (brake; 2 passes) | won by 3.8 (sweep; 2 passes) |  |  |
| 11 GRAND FINAL (GRAND CIRCUIT) | 2nd, leader +1.5 (sweep; 2 passes) | won, field not home (brake; 2 passes) | won by 2.2 (sweep; 2 passes) |  |  |

#### HARD

| event | stock | plus2 | ceiling | plausible | purse | late15 |
|---|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY) | 4th, leader +10.8 (sweep; 2 passes)<br>4th, leader +10.2 (late3; 2 passes) | 2nd, leader +0.7 (late3; 2 passes) | won by 4.1 (late; 2 passes) | won by 1.0 (late3; 4 passes) | 2nd, leader +3.6 (late; 4 passes) |  |
| 1 ROOKIE CUP 2 (PINE RIDGE) | 4th, leader +12.4 (sweep; 1 passes)<br>4th, leader +11.8 (brake; 1 passes) | 2nd, leader +3.3 (brake; 1 passes) | 2nd, leader +0.4 (sweep; 1 passes) | won by 3.8 (sweep; 1 passes) | 2nd, leader +5.9 (sweep; 1 passes) |  |
| 2 ROOKIE CUP 3 (SAKURA RING) — int6 | 4th, leader +15.0 (sweep; 2 passes) | won by 1.3 (late; 2 passes) | won by 3.1 (late; 2 passes) | won by 2.2 (late; 2 passes) | 3rd, leader +13.8 (late; 1 passes) | plus2: won by 1.7 (late15; 2 passes) |
| 3 STREET CUP 1 (NEON HARBOR) | 4th, leader +16.6 (sweep; 2 passes) | won by 3.4 (late; 2 passes) | won, field not home (late; 2 passes) | won by 3.4 (late; 2 passes) |  | plus2: won, field not home (late15; 2 passes) |
| 4 STREET CUP 2 (RED MESA) | 3rd, leader +3.9 (sweep; 1 passes)<br>3rd, leader +2.9 (late3; 1 passes) | won by 3.5 (sweep; 1 passes) | won, field not home (late3; 1 passes) | won, field not home (late3; 1 passes) |  |  |
| 5 STREET CUP 3 (GRAND CIRCUIT) | 4th, leader +16.1 (sweep; 2 passes) | 2nd, leader +10.6 (sweep; 2 passes) | won, field not home (sweep; 2 passes) | won by 3.7 (sweep; 2 passes) |  |  |
| 6 PRO TROPHY 1 (SUNSET BAY) | 3rd, leader +2.7 (sweep; 3 passes) | won, field not home (late3; 2 passes) | won, field not home (late; 2 passes) | won by 2.5 (late3; 2 passes) |  |  |
| 7 PRO TROPHY 2 (SAKURA RING) — int5 | 4th, leader +11.0 (sweep; 2 passes) | won by 2.2 (late; 2 passes) | won, field not home (late; 2 passes) | won by 2.6 (late; 2 passes) |  | plus2: won by 3.1 (late15; 2 passes) |
| 8 PRO TROPHY 3 (NEON HARBOR) | 4th, leader +15.0 (sweep; 2 passes) | won by 3.8 (late; 2 passes) | won, field not home (late; 2 passes) | won by 3.8 (late; 2 passes) |  | plus2: won, field not home (late15; 2 passes) |
| 9 WORLD GP 1 (RED MESA) | 4th, leader +6.3 (sweep; 1 passes) | 2nd, leader +2.2 (late; 1 passes) | won by 5.3 (late; 1 passes) | won by 5.3 (late; 1 passes) |  |  |
| 10 WORLD GP 2 (PINE RIDGE) | won, field not home (sweep; 1 passes)<br>won, field not home (brake; 1 passes) | won, field not home (brake; 1 passes) | won, field not home (sweep; 1 passes) | won by 3.8 (brake; 1 passes) |  |  |
| 11 GRAND FINAL (GRAND CIRCUIT) | 4th, leader +10.4 (sweep; 0 passes)<br>3rd, leader +8.6 (brake; 0 passes) | won, field not home (brake; 0 passes) | won by 4.0 (sweep; 0 passes) | won by 4.0 (sweep; 0 passes) |  |  |

Read against the rules:

- **Rule 1, NORMAL.** The class car at its ceiling wins all twelve (1.7 s
  at ROOKIE CUP 2 to "field not home"). The stock car with the careful
  driver is 2nd on all twelve. The class car with two parts: 2nd on eight,
  wins by 1.1–1.4 s on four (ROOKIE CUP 3, WORLD GP 1 and 2) and big on the
  GRAND FINAL, where the two parts are the ceiling less one BRK level. The
  quickest REACH car wins narrowly at ROOKIE CUP 1 and 2 and PRO TROPHY 2
  (2.2–2.5 s) and by 5.1 s at PRO TROPHY 1 (a NOVALUX S with two parts,
  quicker than the MERIDIAN GT at its ceiling: an exception, §5).
- **late15** (reported apart): on SAKURA RING it wins with two parts by
  1.6 s (ROOKIE CUP 3; was "field not home", i.e. half a lap and more) and
  is 2nd at PRO TROPHY 2; on NEON HARBOR it is 2nd with two parts (+8.8 s,
  +0.7 s) — rule 2 holds for it on NORMAL; on HARD it wins NEON HARBOR's two
  with two parts (STREET CUP 1 and PRO TROPHY 3 by more than the finish
  hold: HARD's fields are designed against the plausible build, which there
  has as much as a two-part car or more — §5).
- **Rule 2, NEON HARBOR.** No reach car wins: the GLACIER X4 with two parts
  2nd +2.3 s (STREET CUP 1), the NOVALUX S with two 2nd +0.6 s (PRO TROPHY
  3); the class car at its ceiling wins both.
- **Rule 4, HARD.** The earnings model's build wins all twelve (1.0 s at
  ROOKIE CUP 1 … "field not home" at STREET CUP 2); the purse is 2nd, 2nd,
  3rd on the first three; the GRAND FINAL is won by the AEGIR LM at its
  ceiling by 4.0 s. The stock car is off the podium on ten of twelve (3rd
  on STREET CUP 2 and PRO TROPHY 1; on WORLD GP 2 the stock AEGIR LM wins —
  HARD's money has none there, the exception of §5).
- **Rule 5, passes.** One to three rival-on-rival passes in every race but
  the HARD GRAND FINAL (none); before, none in the races measured.

**SAKURA RING after the walls** (the final build, walled on both sides;
the tables above were raced before them): ROOKIE CUP 3 — the SPARRA RS at its ceiling won by 1.9 s
(late), the SPARRA RS with two parts 2nd, the leader +0.8 s (late; it won
by 1.4 s before the wall); PRO TROPHY 2 — the MERIDIAN GT at its ceiling
won by 2.6 s (late) and the NOVALUX S with two parts by 2.5 s (late);
HARD ROOKIE CUP 3 — the earnings model's build won by
1.9 s (late). Every field stays inside its window: none retrimmed. The
other ten events' fields and catalogue are byte-identical between the
builds the tables were raced on and the final one; only SAKURA RING's
floor and lines differ.

**int5: SAKURA RING's lines re-baked, its two events re-designed**
(`claude/fgt-int4-sakura-lines`; the ROOKIE CUP 3 and PRO TROPHY 2 rows
above, marked int5, replace phase 2's). The walls' re-render left
`art/fgt/tracks/tracks_report.json` at 198 tiles for SAKURA RING (the map
has 211); `lines_bake.py` counted every tile id from the report's count on
as grass, so the start line and the grid boxes read as grass and every line
jinked off them across the start/finish straight (stations 6, 8 and 560:
0.156–0.219 texel a texel, the limit 0.12). From that jink's curvature the
bake gave the straight a phantom slow corner AT THE LINE: speed codes
39–56 (1.2–1.75 texels a tick) where the reference car is flat out (255).
Every phase 2 SAKURA field was designed, and every race above raced, on
rivals braking to ~20 % of their speed at the line every lap. The baker
now reads the tile count from the build's own `fgt_track4_meta.inc`; the
report is refreshed (only SAKURA RING's entry was stale).

*Where the rivals' time comes from* (`lines_model`, each rival of the
phase 2 fields alone on its line, stale bake against true bake, by station
range): 85–90 % on the start/finish straight (stations 520..573 and 0..19:
the phantom corner and its braking ramp), the rest in the re-acceleration
through stations 20..229 (the West Arc and the back straight); the bus-stop
approach and the bus-stop ±0.02 s. ROOKIE CUP 3 NORMAL: +4.28, +4.52,
+4.03, +1.97, +1.70 s a lap (cars 1..5); PRO TROPHY 2 NORMAL +3.78, +3.60,
+3.33, +2.33, +1.48; HARD +1.85..+3.80. A car on the INSIDE line lost less
(its phantom minimum 56, the others' 39). The lines through the bus-stop
are identical between the two bakes (offsets and speed codes, stations
230..329): the gain is the removal of an artefact, not a cut. Per station
through the bus-stop (stations 264..295, and 34 either side), every line
and both lanes, at the line and 6 texels either side, 16 points a
station: road only (no kerb, grass, sand or wall); speed codes from 228
(7.1 texels a tick) at station 240 down to 64 (2.0) at 264 and held
64–80 through it (the brake); nearest off-tarmac texel 7.25–12.25 texels,
nearest wall 13.5–22.25 texels. On the emulator (whole races, every tick a
rival is in the bus-stop, the floor under its world position): road on
every tick, all five rivals, ROOKIE CUP 3 (3 laps) and PRO TROPHY 2 (4
laps).

*The re-design.* `field_design.py --design --write --only 2,7` and the
same with `--hard`, unchanged rules and start costs, from the measured
solo laps (four SAKURA RING laps re-measured on the walled floor first:
41.82, 32.50, 37.15, 41.88 — identical to `solo_laps.json`, measured
before the walls). The fields: ROOKIE CUP 3 `[(2, 0, 7, 8), (0, 1, 4, 4),
(1, 0, 1, 18), (0, 0, 6, 1), (2, 2, 3, 14)]`, PRO TROPHY 2 `[(5, 1, 6, 4),
(3, 0, 3, 20), (4, 2, 0, 25), (5, 0, 5, 15), (6, 2, 2, 29)]`; HARD ROOKIE
CUP 3 `[(2, 0, 7, 0), (0, 2, 4, 6), (1, 1, 1, 27), (0, 4, 6, 7), (4, 1, 3,
10)]`, HARD PRO TROPHY 2 `[(5, 3, 6, 3), (3, 3, 3, 0), (6, 0, 0, 23), (5,
1, 5, 24), (7, 0, 2, 12)]`. Raced once each on the build `5824a5b0…`
(the rows above). Against the rules: the class car at its ceiling wins
both (2.0, 2.3 s); the stock car with the sweep 2nd on both (+5.6, +4.3);
the two-part car wins ROOKIE CUP 3 narrowly (1.6 s) and is 2nd at PRO
TROPHY 2 (+1.2); PRO TROPHY 2's reach car (NOVALUX S + 2) 2nd by 0.1 s (it
won by 2.5 before: the rule caps a reach car's win, it does not ask one).
HARD: the earnings model's build wins both (1.8, 2.6 s; HARD_WIN 1.5), the
purse 3rd at ROOKIE CUP 3 (+13.9), the stock car 4th on both. PRO TROPHY
2's exception is gone (its pole car is inside the window). One deviation:
**HARD ROOKIE CUP 3 has no rival-on-rival pass** in any of its six races
(rule 5's observation, 1–3 elsewhere; the HARD GRAND FINAL had none in
phase 2 too). A traced race (stock car, sweep): car 1 (HALCYON C, ACE,
47.30 alone) ran its laps in 48.38–49.13 behind car 2 (48.47), car 3
(SPARRA RS, RAZOR, 46.17) in 47.10–47.15 behind car 4 (47.12), all race.
On SAKURA RING both pairs hold the same top speed (929/256) on the
straights and arcs, so the quicker car's 2–2.4 % is all in the bus-stop,
where no window opens. Rival AI unchanged, so left as a finding (HARD has
no top-speed cap on cars 1..4, NORMAL's PASSABLE rule: field_design).
The SAKURA RING course-record seed is now DEM 0'33"80 (PRO TROPHY 2's pole
car, 33.45 s + 1 %; was MAN 0'33"71).

**Open (int5): PRO TROPHY 2 does not run in its designed pace order.**
`test_every_field_is_on_the_grid_in_its_measured_pace_order` (all twelve
events parked, two laps) fails on PRO TROPHY 2 alone: flying laps measured
41.13, 42.47, 40.80, 40.80, 33.47 against designed 41.03, 41.95, 39.80,
40.80, 33.45 — car 3 (GLACIER X4, BLITZ, MIDDLE) is held behind car 4
(MERIDIAN GT, FLATOUT, INSIDE) through its first flying lap, and car 2 in
the train behind it. It is the same mechanism as HARD ROOKIE CUP 3's
missing passes: on the true SAKURA RING the pairs the rules set up to pass
share their top speed on the straights and arcs, so the quicker car's
2.5 % is in the bus-stop, where no window opens; on the stale bake the
phantom corner at the start line gave them a second place to differ (and
the long straight after it to pass on). Not fixed: it needs either a
design rule for flat-out circuits (the held-up pairs differing in top
speed, as NORMAL's PASSABLE cap does for the stock car) or rival behaviour
— both outside this sprint's brief (targets and rival AI unchanged). In
whole races the NORMAL PRO TROPHY 2 field still made one rival pass.

**int6: RED MESA's Narrows walled, the shortcut probe from one state, the
pair rule** (`claude/fgt-int6`, from the int5 audit-1 `c959fde9`; the
audit `docs/audit/forge_gt-int5-audit-1.md` D1–D9).

*The probe (D9).* Every run through a chicane now starts from one state:
the race brought to the green with the rivals parked, the whole of work RAM
read at that frame boundary and written back before each run (the
emulator wrapper has no savestate; every byte of the race's state is in
work RAM). Proved: the same held line in any order and after any other
run gives the same ticks (175, 175, 175); without the restore it read 177
after another run. A wall hit is now counted as off the tarmac too: with a
wall near the kerb `fgtr_step` puts the car back on the road the same tick,
so `CAR_SURF` never reads wall and only the tick's `EV_WALL` shows it.

*RED MESA (D1).* The Narrows chicane (control points 4..5, waypoints
94.3–100.9) is walled right behind its kerb on both sides — the kerb's own
width past the road edge where its corners paint one, the road edge
itself where none is painted — from 200 texels of centre line before its
first corner to 200 after its last (`track_defs.py` `pockets=((4, 5,
"kerb", 200.0),)`; `scene_core.Fields._behind_kerb` works out the tiles
draw_road will paint mostly as neither road nor kerb, from its own
lattice-snapped cuts). The canyon cliffs the theme already draws "right
up against the chicane" follow the new barrier line; the sand traps
beside it are gone. Re-rendered (Blender 4.2.3; a re-render of the
unchanged circuit first matched the committed `track3_top.png` byte for
byte), `tracks_convert --check` OK, review images redrawn,
`tracks_report.json` refreshed (RED MESA: 189 tiles, was 176). The
lines re-bake byte-identical on all six circuits (`fgt_lines_st.bin`,
`fgt_lines_cell.bin`, `fgt_lines.inc`); the rivals' clearance through
the Narrows (stations 250..335, every quarter station, the three lines
and two lanes): nearest off-tarmac tile 7.05–14.58 texels, unchanged;
nearest wall 7.05–15.40 texels (was 28.9–35.3). From one state, the AEGIR
LM at its ceiling (the car the grass cap punishes least), waypoints
85→105:

| run | before (int5 floor) | after |
|---|---|---|
| the audit's cut: held, aiming 4 ahead, 4 texels right | **175** ticks (30 off, least speed 1032) | rescued 5 times, not through in 900 ticks (the fixed aim drives it back into the wall) |
| quickest held line through | 175 | 236 (aiming 2 ahead, 8 left; 22 ticks on the wall) |
| quickest line off the tarmac 15 ticks or more | 175 | 226 (braked to 1020, 15 on the wall) |
| quickest line touching it at all | 175 | 199 (braked to 1020 from waypoint 93, 4 left: one wall tick) |
| best line fully on the tarmac | 210 (the audit's coarse grid) | **199** (braked to 1000 from waypoint 93, 4–6 left) |
| field_sweep's drivers (late, late3, late15, sweep, brake) | 249–268, 0 off | 249–268, 0 off (identical) |

The NOVALUX S at its ceiling (WORLD GP 1's class car): best clean 210,
quickest touching the wall 211; the BISON V8 at its ceiling (STREET CUP
2's): best clean 224, quickest touching the wall 227. **The owner's
invariant holds on RED MESA for all three**: no line that leaves the
tarmac is quicker than the best that stays on it, and every line off it
15 ticks or more is 26+ ticks slower. (A coarse braked grid — speeds 5 %
of top apart — first read "best on 205, a wall-brushing line 204"; the
finer grid closed it: the reference has to be searched finely before a
margin of a few ticks means anything.) Held lines aimed 4 waypoints ahead
or 16+ texels off the line pin themselves: the rescue fires 4–5 times and
the fixed aim drives the car back in; a driver would steer off it.
Screenshots: `<resume>/int6_shots/narrows_*` (the late driver through it
in the AEGIR LM; the barrier at the kerb on both sides).

*RED MESA's balance.* The 36 solo laps the designer's rules read on RED
MESA (STREET CUP 2 and WORLD GP 1: the class cars stock / two parts /
ceiling by all four bracket drivers, the reach cars, HARD's plausible
builds) re-measured on the walled floor: **all 36 identical to the
hundredth** (`solo_laps.json` unchanged). STREET CUP 2 and WORLD GP 1 —
the two events on RED MESA — keep their fields: their rivals' lines are
the same bytes and the player's laps the same laps.

*SAKURA RING's strip (D3) — not closed.* From one state, with a finer
reference (160 braked runs, 650..755 from W0 + 11..14, on the line to 8
texels out): the best clean line is **457** ticks (650 from W0 + 12); a
braked line that runs wide over the strip onto the wall **440** (740 from
W0 + 14, 6 out: 12 ticks off, 8 on the wall), and 22 such lines beat 457;
the held line aiming 2 ahead 4 out 451 (6 off). The audit's 0.07–0.15 s is
0.28 s with the fixed probe. And phase 2's "every held line off the road
15 ticks or more is 32 ticks slower" was a run-order artefact: from one
state the held line aiming 3 ahead 4 out is 464 (21 off), 7 slower.
Tried: the wall moved to the kerb, as on RED MESA (every strip tile a
wall; the rivals' nearest wall 6.95 texels). A held line sliding down the
new wall took **438** against a best clean 452: a wall slide takes 1/16
of the speed a tick (`fgtr_step`) — a harder brake than the brakes, and a
guide rail — so it made the shortcut worse. Reverted: SAKURA's floor is
int5's, byte for byte. A slower strip surface (sand) was not tried: its
drag (10/256 a tick) is far weaker than the wall slide that already pays.
Closing it needs the owner's call on what a wall costs (round 4's open
question: "should walls cost more speed so wall-riding stops paying") or
a re-design of the bus-stop's run-off. `test_sakuras_bus_stop_cannot_be_
cut_or_run_wide` now asserts the owner's whole rule from one state and is
RED with these numbers.

*The pair rule (D2).* `field_design.py`: on a flat-out circuit — both
cars of a designed passing pair (car 1 behind car 2, car 3 behind car 4)
held by their top speed on FLAT_OUT = 80 % of the stations or more
(lines_model's targets) — the passer has PAIR_TOP = 1.02 of the held
car's top speed (AITOP), on NORMAL and HARD; the designer applies it (a
held car leaves PAIR_TOP of the room below it for its passer). Check:
`test_fgt_tools.py::test_every_flat_out_pair_differs_in_top_speed`.
Flat-out circuits by that measure: SAKURA RING (0.92–0.93) and RED MESA
(0.87–0.96 for most pairs). Fields that break it: NORMAL STREET CUP 2
(car 3 1038 vs car 4 1020, +1.8 %), HARD STREET CUP 2 (cars 3 and 4 both
1093; car 3 the slower — HARD_TARGETS' shape not met), NORMAL PRO TROPHY 2
(+1.8 %, +0.7 %) — not re-designed (STREET CUP 2 by the brief; PRO TROPHY
2 below), named in `PAIR_RULE_PENDING`.

*ROOKIE CUP 3 and PRO TROPHY 2 re-designed* (`--design --write --only
2,7`, and with `--hard`). NORMAL ROOKIE CUP 3 already meets the rule
(+2.6 %, +2.5 %) and is unchanged; so does HARD PRO TROPHY 2 (+4.0 %,
+4.6 %). **HARD ROOKIE CUP 3** is `[(1, 2, 7, 16), (0, 2, 4, 6), (1, 4, 1,
18), (0, 4, 6, 7), (4, 1, 3, 10)]`: cars 1 and 3 now SPARRA RS tune 2 and
tune 4 (949 vs 929, +2.2 %; 937 vs 918, +2.1 %; laps 47.18 / 48.47 /
46.18 / 47.12 / 43.12, the pole car unchanged). **NORMAL PRO TROPHY 2** was
re-designed `[(3, 1, 6, 12), (3, 0, 3, 20), (4, 3, 0, 2), (5, 0, 5, 15),
(6, 2, 2, 29)]` (1116 vs 1093, +2.1 %; 1116 vs 1085, +2.9 %) and raced:
the rivals passed (2 a race) but **the MERIDIAN GT at its ceiling came
2nd** — 0.10 s behind the pole car with late, 0.17 s with late3 (it won
by 2.6 s with late15). The trace: past the pole car in lap 2 and passed
back at the bus-stop, it ran the last two and a half laps beside it (1318
against the pole car's 1312/256: 0.5 %, never enough to get by on
SAKURA's straights). Rule 1 (the class car at its ceiling wins every
NORMAL event) first: int5's field is kept and PRO TROPHY 2 stays in
`PAIR_RULE_PENDING`; the race_rules grid-order red stays (D2 open for
it). It is the same mechanism one level up: the player's ceiling car and
the pole car need the pair rule's gap on a flat-out circuit too — a
change to the pole car's window, so not done here.

Races on the int6 build (one each, frozen copies; passes are
rival-on-rival):

| row | int5 record | int6 |
|---|---|---|
| HARD ROOKIE CUP 3, plausible (SPARRA RS + 10), late | won by 1.8, 0 passes | **won by 2.2, 2 passes** |
| HARD ROOKIE CUP 3, ceiling, late | won by 1.9, 0 | won by 3.1, 2 |
| HARD ROOKIE CUP 3, plus2, late | won by 0.5, 0 | won by 1.3, 2 |
| HARD ROOKIE CUP 3, purse (SPARRA RS + WIDE WHEELS), late | 3rd +13.9, 0 | 3rd +13.8, 1 |
| HARD ROOKIE CUP 3, stock, sweep | 4th +15.0, 0 | 4th +15.0, 2 |
| HARD ROOKIE CUP 3, plus2, late15 | 2nd +4.6, 0 (1 rescue) | won by 1.7, 2 |
| NORMAL ROOKIE CUP 3 (field unchanged), stock, sweep | 2nd +5.6, 2 | 2nd +5.55, 2 |
| NORMAL ROOKIE CUP 3, plus2, late | won by 1.6, 2 | won by 1.55, 2 |
| NORMAL ROOKIE CUP 3, ceiling, late | won by 2.0, 4 | won by 2.03, 4 |
| NORMAL ROOKIE CUP 3, ceiling / plus2, late15 | won by 2.4 / 1.9 | won by 2.37 / 1.85 |
| NORMAL PRO TROPHY 2 (re-designed, not kept), ceiling: late / late3 / late15 | won by 2.3 (late) | 2nd +0.10 / 2nd +0.17 / won by 2.62 |
| NORMAL PRO TROPHY 2 (re-designed, not kept): stock sweep / plus2 late / reach late | 2nd +4.3 / 2nd +1.2 / 2nd +0.1 | 2nd +4.32 / 2nd +1.18 / 2nd +0.12 (2 passes each) |

HARD ROOKIE CUP 3 keeps every int5 target (the plausible build wins by
more than HARD_WIN 1.5 s, the purse 3rd, the stock car off the podium)
and now has rival-on-rival passes (2 a race; 0 before). The HARD PRO
TROPHY 2 races of the re-designed pass (its field followed NORMAL's
models through the designer's own-model preference) are void: with
NORMAL kept, HARD PRO TROPHY 2 is int5's field and its int5 rows stand.
The SAKURA RING course-record seed is unchanged (DEM 0'33"80, PRO TROPHY
2's pole car); `rec_seeds.py --show` gives the HANDOFF's six.

**int9: SUNSET BAY's wide straights, RED MESA's dirt** (`claude/fgt-int9-width-dirt`,
from int7 `01889074`; ROM `88b685ba…`, silent `e938e718…`; ROM0 2,182 B free
(int7 2,365), FARCODE 26,181 (26,246)). Measured, not re-designed: the
fields are int7's (another workstream re-designs every field; a final
balance pass follows).

*What changed.* SUNSET BAY's five straights of 560 texels and more are 68
wide (half 34; the waypoint box holds 36), back to 48 for 160 texels before
each bend over a 200-texel smoothstep (`track_defs.py` `widths`,
`trackgeom._half_width`); the start straight is as it was. RED MESA's dry
wash — centre-line distance 4,300..6,400: the braking zone into the
Narrows, the chicane, the straight after it, the Dry Wash bend — is dirt
(surface 7: the circuit, not run-off). Floors: SUNSET BAY 236 tiles (234),
RED MESA 236 (189). The rivals' lines re-bake byte-identical in the station
blob (a widened straight keeps its lines; spreading the lanes was tried and
reverted); RED MESA's cells carry the dirt speeds and its dirt cells
(133..199).

*Dirt, measured on the emulator* (`test_dirt_drives_on_its_own_grip_pull_and_brakes`:
a stock BISON V8, GRIP 4, from 3.0 texels a tick, the same pad on RED
MESA's dirt straight and on a tarmac straight, every tick against
`fgt_model.mirror`): 30 ticks of throttle +57 against +76 (0.750); the
direction of travel under a held RIGHT turns 0.461° a tick against 0.673°
(0.686 = GRIPD / GRIP at the band); 12 ticks of brakes −132 against −168
(0.786); the nose leads the tyres by 10.0° against 4.0°. Rivals (a STREET
CUP 2 start, 45 s): 1,071 samples on dirt cells, every one paced at its
line's code × CF_AISPDD (below its AISPD), surface dirt; none off the road.

*Solo laps* (`solo_laps.py measure`, 130 laps, on `de98e227…`, which
differs from the final ROM only in SUNSET BAY's rival lines — the rivals
are parked in a solo lap): SUNSET BAY within −0.16..+0.01 s of int7 on all
22 rule-bearing level sets (the bracket drivers keep the line; the width is
room). RED MESA +0.55..+1.88 s a lap (+1.5..+4.8 %), the low-grip builds
losing most: BISON V8 stock +1.74, 9/8/4/4/3 +1.88, 8/8/5/6/4 +1.55; the
AEGIR LM at its ceiling +0.55, the NOVALUX S stock +0.67. The rivals
(lines_model, alone on their lines): STREET CUP 2 +0.85..+1.38 s, WORLD GP
1 +0.77..+1.32; SUNSET BAY's ±0.02. RED MESA's course-record seed VET
0'35"41 → 0'36"18.

*What three GRIP levels are worth on RED MESA* (solo flying laps, the best
of late / late3; int7 on `d5d4990c…`, int9 on `de98e227…`):

| car | int7: stock → +3 GRIP | int9 |
|---|---|---|
| PICO 13 (2/1/3/3/5) | 53.08 → 52.83: 0.25 s | 54.15 → 53.58: **0.57 s** |
| BISON V8 (6/6/4/4/3) | 40.98 → 40.48: 0.50 s | 42.72 → 41.25: **1.47 s** |
| NOVALUX S (8/9/9/8/8) | 35.93 → 35.40: 0.53 s | 36.60 → 35.95: **0.65 s** |

*Races* (NORMAL, one each, the player at the back, frozen copies of the
final build; the stock car by the careful driver, the ceiling car by its
quickest bracket driver on the new solo laps, and by late — the AFTER
table's driver — where that differs):

| event | stock (sweep) | ceiling | AFTER table |
|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY) | 2nd, leader +5.97 | won by 2.97 (late) | 2nd +6.0; won by 3.8 |
| 6 PRO TROPHY 1 (SUNSET BAY) | 2nd, leader +4.42 | **2nd, leader +0.28** (late; 6 % off the road) | 2nd +4.5; won by 3.7 |
| 4 STREET CUP 2 (RED MESA) | 2nd, leader +2.87 | won, field not home (late3); won by 0.20 (late, 5 % off) | 2nd +2.3; field not home |
| 9 WORLD GP 1 (RED MESA) | 2nd, leader +1.45 | won by 2.27 (late); 2nd +2.95 (late3, 4 % off) | 2nd +1.4; won by 4.3 |

Read against the rules: the stock car is 2nd on all four. The ceiling car
wins three, by more than CEIL_WIN (1.5 s) on ROOKIE CUP 1, STREET CUP 2
(late3) and WORLD GP 1 (late). PRO TROPHY 1 is the scripted driver, not the
game: the rivals' lines are int7's byte for byte, and the same race with
`field_sweep.pad_for`'s pass offset read from the int7 path's widths is
int7's race to the hundredth (won by 3.72, every lap equal). The driver
sets its pass offset from the road's half width two waypoints ahead (15
texels on a 48-wide road, 18 on a 68-wide one), passes further out on the
wide straights and leaves the road where they narrow (waypoints 43–51,
98–102, 115–119, 140–144). WORLD GP 1 with late3 is int7's own excursion
(2nd +2.77 on int7: the same wide line at Rattlesnake, waypoints 177–182,
in traffic). Open for the balance pass: the driver's pass offset on a
narrowing road (or a cap at the int7 width), then PRO TROPHY 1's ceiling
row again.

*The shortcut rule.* RED MESA's Narrows on dirt (the AEGIR LM at its
ceiling, every run from one state, the braked reference in steps of 20
around the best, ~1.5 % of its top speed): the best clean line 216 ticks
(900 from W0 + 7; 199 on tarmac at int6), the quickest line off the tarmac
217 (880 from W0 + 8, 6 texels left: two ticks on the wall); the drivers as
they drive 262–286 (late15 / late / sweep), late15 held 298. SUNSET BAY, the corners the wide
straights run into (the MERIDIAN GT at its ceiling, PRO TROPHY 1's):
Harbour Gate holds (best clean 275, the quickest off the tarmac 297);
Cliff Sweep, the bluff and Palm Row are flat out and no line off the
tarmac beats the best on it (195 / 161 / 188), though a wide one costs
only 1–12 ticks there. **Shell Corner does not hold, and did not on int7:**
a held line aiming 4 waypoints ahead 12 texels inside cuts its inside grass
for 41 ticks and takes 211 against the best clean 217 — tick for tick the
same on int7's floor (the extra width ends 160 texels before the bend).
Walling the inside at the kerb was tried and reverted: a held wall-slide
then took 200 against 220. `test_sunset_bays_wide_straights_open_no_line_off_the_tarmac[shell-corner]`
is a strict xfail with these numbers; it needs the owner's call (grass is
5/256 a tick of drag above its cap: a short cut at speed is cheap).

*Frames* (`frame_scan.py 9`, WORLD GP 1, the pack through the dirt):
NTSC worst 230 of 262 lines (87.8 %), PAL 268 of 312 (int7 269), none
dropped.

### BEFORE (int3, reduced)

The before column was cut short by the owner's time limit after its first
eleven races (int3's own records cover the rest: the tuning remediation's
impact table — the class car at its ceiling 1st on ten of twelve NORMAL
events, 2nd on NEON HARBOR's two; HARD 2nd on ROOKIE CUP 1 and 2, 4th on
WORLD GP 2; and the int3 record — the stock car with the sweep's driver
WINS ROOKIE CUP 3 and STREET CUP 3):


### NORMAL

| event | stock | plus2 | ceiling | reach | late15 |
|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY) | 2nd, leader +0.8 (sweep; 0 passes) | won, field not home (late3; 0 passes) | won, field not home (late3; 0 passes) |  |  |
| 1 ROOKIE CUP 2 (PINE RIDGE) | 2nd, leader +0.9 (sweep; 0 passes) | won by 4.1 (late3; 0 passes) | won, field not home (late3; 0 passes) |  |  |
| 2 ROOKIE CUP 3 (SAKURA RING) | won by 0.2 (sweep; 0 passes) | won, field not home (late3; 0 passes) | won, field not home (late3; 0 passes) |  | plus2: won, field not home (late15; 0 passes) |
| 3 STREET CUP 1 (NEON HARBOR) | 2nd, leader +36.7 (sweep; 0 passes) |  |  |  |  |


|---|---|---|---|---|---|---|

## 8. Frame scans

Per the owner's instruction, SAKURA RING only (the changed circuit and its
re-baked lines), one event on each setting and console
(`tools/fgt/frame_scan.py`, the build before the pocket wall (`56f86841…`; the wall changed the floor and re-baked the lines, not re-scanned), the sweep's driver, through
the run home):

| scan | worst frame to the flag | after the flag | dropped |
|---|---|---|---|
| ROOKIE CUP 3, NORMAL, NTSC | 234 of 262 lines (89.3 %) | 153 (58.4 %) | 0 |
| PRO TROPHY 2, HARD, PAL | 285 of 312 lines (91.3 %; a two-tick frame) | 221 (70.8 %) | 0 |

On the final walled build (`ddb6510f…`): ROOKIE CUP 3, NORMAL, NTSC —
worst 234 of 262 lines (89.3 %) to the flag, 158 (60.3 %) after it, none
dropped.

Both under the 95 % budget (int3's worst: NTSC 228/262, PAL 280/312, on
other circuits; not re-scanned).

## 9. Tests and gates

Targeted, by the owner's instruction (no full suites: one integration
pass is owed), on the final build unless stated, one module a process,
at most two emulator processes:

| tests | result (verbatim summary line) |
|---|---|
| `tests/test_fgt_tools.py` (the catalogue, promises A2-2, overlap A2-1, fields the designer's own, rules windows) | `19 passed in 198.09s (0:03:18)` (before the wall; the module reads no floor) |
| `test_forge_gt_round4.py -k cut_or_run_wide` (SAKURA's walls, the final build) | `1 passed, 34 deselected in 214.13s (0:03:34)` |
| `test_forge_gt_round4.py -k hard_is_won` (the former strict xfail: ROOKIE CUP 1, GRAND FINAL) | `2 passed, 33 deselected in 434.38s (0:07:14)` (ROOKIE CUP 1 won by 0.98 s, late3; GRAND FINAL by 4.05 s, sweep) |
| `test_forge_gt_tuning_shop.py -k trimmed` (A2-6, four trimmed cars bought to their ceilings) | `4 passed, 10 deselected in 68.07s (0:01:08)` (before the wall: menus only) |
| `test_forge_gt_frontend.py -k panels` (A2-5) | `2 passed, 39 deselected in 14.06s` (before the wall: menus only) |
| round 4's purse and NEON HARBOR tests | not re-run as tests; their races are the tables' (§7: the purse 2nd/2nd/3rd; NEON HARBOR's quickest reach car 2nd on both), the same commands on the same fields |

Gates, `make width-check tick-check time-check cleanroom map-check register
rail-registered rom0-check`: each exit 0 (run before the wall; cleanroom
and rom0-check re-run on the final build: clean; ROM0 2,504 B free, margin
512). Not run, by instruction: the engine-audio, lines and race-rules
modules, the full suites.

## 10. Not done, and what to watch

- The tables are one race each; a race's margin moves by a second with a
  rival's pass or the player's start (the windows carry 1.5 s for that).
- Rule 1's "+1–2 parts only narrowly" cannot hold where a two-part car is
  the ceiling car less a level of BRK (AEGIR LM, WORLD GP 2 and the GRAND
  FINAL) or the next car of the class (NOVALUX S at PRO TROPHY 1): there
  the class car at its ceiling wins and the two-part car wins too (§7).
- SAKURA RING's bus-stop is walled at its kerbs on both sides; every held
  line is at least 32 ticks slower than the best braked run (§2). The SAKURA
  events were re-raced on the final walled build for their decisive cars
  only (§7, the note under it).
- The before table is reduced (§7); the after table's late10 is not run
  (late15 only, on SAKURA RING and NEON HARBOR).
