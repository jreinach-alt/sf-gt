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

*int8, the owner's decision on the wall* (the int5 audit-1 D3, settled):
**"No change needed to hitting the wall behavior."** The wall's physics
stay as they are, and the shortcut rule is now: a cut over the grass,
sand or run-off never beats the best clean line; a line whose only
contact off the tarmac is sliding along a wall is accepted (its gain is
measured and reported, not asserted). `Runs._drive` counts the two apart
(ticks on grass/sand/run-off; ticks with a wall event) and
`no_shortcut` asserts the rule; the bus-stop's test and the new Lantern
Step's test both hold it (§7, "int8").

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
RED with these numbers. *(int8: the owner decided it — "No change needed
to hitting the wall behavior." A wall slide is accepted; only a cut over
grass, sand or run-off has to lose to the best clean line. The test
asserts that rule now: §7 "int8".)*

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

**int8: SAKURA RING's Lantern Step; varied fields with a long tail**
(`claude/fgt-int8-sakura2-fields`, from int7 `01889074`).

*The owner* (SAKURA RING): "it's still a lot of flat-out racing with only
the one turn, that bus stop, to worry about. Can we add a 2nd one of those
on the opposite side of the track, but, make it a curve, then a short
straight, then another curve. Basically similar to the original curve we
have now, with the walls, but add a short straightaway there." And on the
walls (decided during the sprint): **"No change needed to hitting the wall
behavior."**

*The Lantern Step* (`track_defs.py` control points 1..4). On the front
straight, opposite the bus-stop (stations 517–562 of 580; the bus-stop is
now 228–258): a step into the infield (a curve: R 60 corners, a 56° side,
126 texels deep — the bus-stop's own depth and sides), a 320-texel straight,
and a step back out. The start line moves 280 texels down the straight
after it (`start=(4, 280)`; it was 520 into the front straight, which the
step now splits): the back of the grid sits 162 texels clear of the step's exit. The
lap is 9,294 texels (was 9,180), 194 waypoints (191), 580 stations (574).
Chevrons: the theme paints them before every corner of R 120 or less with
150+ texels of straight before it, so the Lantern Step has the bus-stop's
two on its approach and four more on its short straight, before the step
out. Walls: both chicanes are walled right behind the kerb on both sides
(strip "kerb", int6's construction), from 120 texels before the first
corner to 120 after the last (`pockets=((1, 4, "kerb", 120.0), (7, 10,
"kerb", 120.0))`). The bus-stop's wall moved from 6 texels past the kerb to
the kerb (below: on the strip the quickest held line touched the strip's
grass on its way to the wall). Re-rendered (Blender 4.2.3; a re-render of
the unchanged int7 circuit first matched the committed `track4_top.png`
byte for byte), `tracks_convert --check` OK, 248 tiles (int7 211; the
limit 256), `tracks_report.json` refreshed (SAKURA RING only), review
images redrawn. Renders: `<resume>/int8_shots/topdown_*_before_after.png`.

*The rivals' lines* re-bake from the build's own floor (`lines_bake.py`
reads `fgt_track4_meta.inc`): every line and lane on the tarmac with the
bake's 6-texel margin (0 of 27,840 samples off, all five). Through the
Lantern Step (stations 483..597, every 1/16 station, the kernel's own
points): nearest off-tarmac texel 8.3–15.5 (lines) / 7.1–7.3 (lanes),
nearest wall 9.1–18.0 / 7.1–8.0; through the bus-stop (199..297) 7.9–12.0 /
7.0–7.8 and walls 10.6–16.5 / 7.0–7.8. The lines brake for it twice: speed
codes from ~240 (7.5 texels a tick) at station 483 to 56–64 (1.8–2.0)
through the step in (517–525), back up to 165 on the short straight
(537), down to 56–64 through the step out (549–561), then 255 onto the
start straight. The wall moves leave the line bytes identical
(`fgt_lines_st.bin`, `fgt_lines_cell.bin`).

*A braking zone, and the shortcut rule.* From one state (`Runs`; every
run from the same work RAM), the car put on the line 13 waypoints before
the step at its top speed and timed to 9 past it:

| car | best clean braked line | quickest line that never brakes (held / late15 held) | best wall-only line (wall-slide gain) | best line touching grass, sand or run-off |
|---|---|---|---|---|
| SPARRA RS + TURBO KIT, RACE MANIFOLD (ROOKIE CUP 3; VMAX 988) | 483 ticks (849 from W0+10, 6 out) | 535 / 615 (+52) | 480 (889 from W0+10, 6 out; 3 wall ticks): **3 ticks, 0.05 s** | 741 (a held line: 1 tick on grass, 117 on the wall) |
| MERIDIAN GT at its ceiling (PRO TROPHY 2; VMAX 1318) | 401 (962 from W0+10, 3 out) | 447 / 503 (+46) | 398–400 (988 from W0+10, 3 out; 1 wall tick): **1–3 ticks, 0.02–0.05 s** | 768 (a held line, rescued) |

The scripted drivers as they drive: late 639 / 528, late3 646 / 534,
late15 615 / 507, sweep 666 / 552, brake 654 / 542 ticks (they brake to the
line's advisory). On the first floor tried (the wall 6 texels past the kerb,
as the bus-stop had it) a braked MERIDIAN GT line clipping 3 ticks of the
strip took 405 against the best clean line found there, 428: a grass cut
beating the clean line. With the wall at the kerb there is no grass
between road and wall: the shortcut rule holds, and the wall-slide gain
the owner accepts is 1–3 ticks.

*The bus-stop on the int8 floor* (the test's own runs, SPARRA RS + 2): best
clean 456 ticks (650 from W0+12, on the line); the quickest held line 431
(aiming 2 ahead, 4 out; 13 wall ticks, no grass): **a wall-slide gain of 25
ticks (0.42 s)**, accepted. On int6's strip floor the same probe read a held
line at 447 with 5 ticks on the strip's grass and 17 on the wall — a grass
contact beating the clean 456, so by the owner's rule a cut; with the wall
at the kerb it is a wall slide. (int6's "440 against 457" was the old
probe's mixed count.)

*Tests*: `test_sakuras_lantern_step_cannot_be_cut[meridian ceiling]` and
`[sparra+2]` — the owner's rule (`no_shortcut`) and a braking zone (every
line that never brakes `CUT_MARGIN` slower than the best clean braked
line); `test_sakuras_bus_stop_cannot_be_cut_or_run_wide` asserts the rule
as decided (green; int6 red). `Runs._drive` returns the surface-off ticks
and the wall ticks apart; `wall_slide_gain` reports the gain.

*SAKURA RING's solo laps* re-measured (all 40 the designers read, on the
final floor): the Lantern Step costs the player 3.4–4.3 s a lap (SPARRA RS
stock with the sweep 47.58 → 51.80; the MERIDIAN GT at its ceiling with
late 32.50 → 36.25); the same laps on the floor with only the Lantern
Step walled at the kerb agree to 0.04 s. `solo_laps.json` updated.

*The fields: the owner's question.* After play-testing: "Having that top
car race out ahead in Rookie cup 2/3 and Street Cup 1 is good, I can't
catch up to that guy in the first car with the initial wallet. I'm
concerned that the cars behind it all seem to be piled up and there isn't
the long tail with gaps between the cars in conjunction with a variance in
performance and tuning that I'd expect to see. Are they all the same car
with the same features? If so, fix that, make them varied."

**The answer: partly yes.** In int7's fields (below) NORMAL ROOKIE CUP 1
ran three stock PICO 13s and ROOKIE CUP 2 three stock PICO 13s and two
SPARRA RSs — the same cars, differing only by driver; every other field had
five different (model, tune) pairs but the same shape: behind the leader,
car 3, car 4, car 1 and car 2 at +1.0, +3.5, +4.0 and +6.5 % of the stock
car's careful lap (TARGETS), so cars 4 and 1 ran 0.1–0.6 s a lap apart and
the four within 2–4 s a lap of each other — the pile-up. The cause of the
sameness was a rule: phase 2's PASSABLE (cars 1..4 at most 97 % of the stock
car's top speed, so it can pass them on a straight) admits, under the stock
PICO 13's 823, only a stock PICO 13 or a LEARNER-driven car one top level
up.

Each cell: the car, its tune step, its driver and its flying lap alone on
its grid place's line (`lines_model`, the build's own bytes; the race_rules
grid test holds the emulator's parked laps to these within 0.1 s); the
last column the pace order behind the leader and the gaps a lap (s).

BEFORE (int7, `01889074`; SAKURA RING without the Lantern Step):

#### NORMAL

| event | car 1 (row ahead of the player) | car 2 | car 3 | car 4 | car 5 (pole) | pace order behind the leader, gaps a lap |
|---|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY, 2 laps) | PICO 13 t0 ROLLER 58.73 | SPARRA RS t0 LEARNER 60.22 | PICO 13 t0 KEEN 56.98 | PICO 13 t0 TOURER 58.28 | GLACIER X4 t0 CLUBMAN 49.63 | 3, 4, 1, 2; +7.35, +1.30, +0.45, +1.48; 2 repeated (model, tune) |
| 1 ROOKIE CUP 2 (PINE RIDGE, 2 laps) | PICO 13 t0 STEADY 79.33 | PICO 13 t0 TOURER 81.78 | PICO 13 t0 CRUISER 78.05 | SPARRA RS t0 LEARNER 79.52 | SPARRA RS t2 BRAKER 66.52 | 3, 1, 4, 2; +11.53, +1.28, +0.18, +2.27; 2 repeated (model, tune) |
| 2 ROOKIE CUP 3 (SAKURA RING, 3 laps) | HALCYON C t0 LEARNER 53.13 | PICO 13 t1 NOVICE 54.27 | SPARRA RS t0 KEEN 51.38 | PICO 13 t0 CHARGER 52.62 | HALCYON C t2 SMOOTH 43.32 | 3, 4, 1, 2; +8.07, +1.23, +0.52, +1.13 |
| 3 STREET CUP 1 (NEON HARBOR, 3 laps) | SPARRA RS t2 DEMON 78.30 | SPARRA RS t3 RAZOR 79.75 | GLACIER X4 t0 FURY 75.57 | HALCYON C t0 STORM 77.70 | NOVALUX S t2 BLITZ 64.28 | 3, 4, 1, 2; +11.28, +2.13, +0.60, +1.45 |
| 4 STREET CUP 2 (RED MESA, 3 laps) | HALCYON C t2 FLATOUT 44.37 | GLACIER X4 t0 MANIAC 45.47 | GLACIER X4 t1 DEMON 43.02 | GLACIER X4 t2 CRUISER 44.10 | NOVALUX S t0 CLUBMAN 39.38 | 3, 4, 1, 2; +3.63, +1.08, +0.27, +1.10 |
| 5 STREET CUP 3 (GRAND CIRCUIT, 3 laps) | SPARRA RS t1 STORM 79.65 | GLACIER X4 t0 VETERAN 81.52 | HALCYON C t0 RAZOR 77.52 | SPARRA RS t3 SMOOTH 79.42 | MERIDIAN GT t1 FULL 68.90 | 3, 4, 1, 2; +8.62, +1.90, +0.23, +1.87 |
| 6 PRO TROPHY 1 (SUNSET BAY, 4 laps) | HALCYON C t3 SURGE 44.08 | MERIDIAN GT t0 VETERAN 45.12 | BISON V8 t0 DEMON 42.92 | GLACIER X4 t2 RACER 43.93 | BISON V8 t2 MANIAC 39.50 | 3, 4, 1, 2; +3.42, +1.02, +0.15, +1.03 |
| 7 PRO TROPHY 2 (SAKURA RING, 4 laps) | MERIDIAN GT t1 NOVICE 41.03 | BISON V8 t0 FLATOUT 41.95 | GLACIER X4 t2 BLITZ 39.80 | MERIDIAN GT t0 CLUBMAN 40.80 | NOVALUX S t2 DEMON 33.45 | 3, 4, 1, 2; +6.35, +1.00, +0.23, +0.92 |
| 8 PRO TROPHY 3 (NEON HARBOR, 4 laps) | NOVALUX S t2 STORM 65.22 | AEGIR LM t0 SURGE 66.83 | NOVALUX S t3 RAZOR 63.35 | MERIDIAN GT t2 FURY 65.07 | AEGIR LM t1 DEMON 58.32 | 3, 4, 1, 2; +5.03, +1.72, +0.15, +1.62 |
| 9 WORLD GP 1 (RED MESA, 5 laps) | NOVALUX S t0 KEEN 39.28 | MERIDIAN GT t0 FURY 40.15 | BISON V8 t3 RAZOR 38.10 | MERIDIAN GT t1 HOTSHOT 39.05 | AEGIR LM t1 VETERAN 35.05 | 3, 4, 1, 2; +3.05, +0.95, +0.23, +0.87 |
| 10 WORLD GP 2 (PINE RIDGE, 5 laps) | NOVALUX S t0 DEMON 54.77 | BISON V8 t3 MANIAC 55.80 | MERIDIAN GT t2 RAZOR 53.00 | AEGIR LM t0 SMOOTH 54.43 | AEGIR LM t1 STAR 51.80 | 3, 4, 1, 2; +1.20, +1.43, +0.33, +1.03 |
| 11 GRAND FINAL (GRAND CIRCUIT, 6 laps) | NOVALUX S t0 DEMON 66.13 | AEGIR LM t0 HOTSHOT 67.43 | MERIDIAN GT t2 RAZOR 63.93 | MERIDIAN GT t0 DEMON 65.50 | NOVALUX S t2 MANIAC 58.73 | 3, 4, 1, 2; +5.20, +1.57, +0.63, +1.30 |

#### HARD

| event | car 1 (row ahead of the player) | car 2 | car 3 | car 4 | car 5 (pole) | pace order behind the leader, gaps a lap |
|---|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY, 2 laps) | GLACIER X4 t0 LEARNER 54.55 | SPARRA RS t1 NOVICE 55.77 | PICO 13 t1 HOTSHOT 52.87 | PICO 13 t0 STORM 54.10 | HALCYON C t0 SHARP 50.20 | 3, 4, 1, 2; +2.67, +1.23, +0.45, +1.22 |
| 1 ROOKIE CUP 2 (PINE RIDGE, 2 laps) | PICO 13 t2 SMOOTH 71.73 | PICO 13 t1 FULL 73.30 | PICO 13 t3 CLUBMAN 69.80 | SPARRA RS t0 KEEN 71.28 | SPARRA RS t2 BRAKER 66.52 | 3, 4, 1, 2; +3.28, +1.48, +0.45, +1.57 |
| 2 ROOKIE CUP 3 (SAKURA RING, 3 laps) | SPARRA RS t2 ROLLER 47.18 | PICO 13 t2 SPRINTER 48.47 | SPARRA RS t4 KEEN 46.18 | PICO 13 t4 CRUISER 47.12 | GLACIER X4 t1 VETERAN 43.12 | 3, 4, 1, 2; +3.07, +0.93, +0.07, +1.28 |
| 3 STREET CUP 1 (NEON HARBOR, 3 laps) | MERIDIAN GT t1 FLATOUT 74.68 | SPARRA RS t3 MANIAC 76.60 | GLACIER X4 t2 FULL 73.10 | HALCYON C t2 SURGE 74.62 | GLACIER X4 t1 STORM 70.07 | 3, 4, 1, 2; +3.03, +1.52, +0.07, +1.92 |
| 4 STREET CUP 2 (RED MESA, 3 laps) | HALCYON C t4 HOTSHOT 41.23 | MERIDIAN GT t0 BRAKER 42.30 | BISON V8 t0 STORM 41.78 | GLACIER X4 t2 SURGE 41.23 | BISON V8 t4 TOURER 40.70 | 1, 4, 3, 2; +0.53, +0.00, +0.55, +0.52 |
| 5 STREET CUP 3 (GRAND CIRCUIT, 3 laps) | NOVALUX S t0 SHARP 72.23 | GLACIER X4 t3 SMOOTH 74.17 | HALCYON C t4 STAR 70.48 | SPARRA RS t4 DEMON 71.88 | MERIDIAN GT t2 FLATOUT 67.45 | 3, 4, 1, 2; +3.03, +1.40, +0.35, +1.93 |
| 6 PRO TROPHY 1 (SUNSET BAY, 4 laps) | HALCYON C t4 BLITZ 42.33 | MERIDIAN GT t1 SMOOTH 43.43 | BISON V8 t0 DEMON 42.92 | GLACIER X4 t3 STAR 42.30 | HALCYON C t3 STORM 41.78 | 4, 1, 3, 2; +0.52, +0.03, +0.58, +0.52 |
| 7 PRO TROPHY 2 (SAKURA RING, 4 laps) | MERIDIAN GT t3 TOURER 36.98 | BISON V8 t3 ACE 37.93 | NOVALUX S t0 PUSH 36.02 | MERIDIAN GT t1 SURGE 36.82 | AEGIR LM t0 HOTSHOT 34.77 | 3, 4, 1, 2; +1.25, +0.80, +0.17, +0.95 |
| 8 PRO TROPHY 3 (NEON HARBOR, 4 laps) | NOVALUX S t4 MANIAC 62.48 | AEGIR LM t2 BLITZ 64.18 | AEGIR LM t1 RAZOR 60.93 | NOVALUX S t1 DEMON 62.10 | AEGIR LM t0 MANIAC 59.28 | 3, 4, 1, 2; +1.65, +1.17, +0.38, +1.70 |
| 9 WORLD GP 1 (RED MESA, 5 laps) | NOVALUX S t1 SURGE 36.22 | MERIDIAN GT t2 BLITZ 37.12 | AEGIR LM t0 SMOOTH 36.47 | MERIDIAN GT t3 FLATOUT 36.00 | NOVALUX S t2 PUSH 35.43 | 4, 1, 3, 2; +0.57, +0.22, +0.25, +0.65 |
| 10 WORLD GP 2 (PINE RIDGE, 5 laps) | NOVALUX S t3 BLITZ 55.02 | AEGIR LM t1 PUSH 54.30 | MERIDIAN GT t3 STAR 55.00 | BISON V8 t3 DEMON 54.32 | AEGIR LM t0 FULL 53.62 | 2, 4, 3, 1; +0.68, +0.02, +0.68, +0.02 |
| 11 GRAND FINAL (GRAND CIRCUIT, 6 laps) | AEGIR LM t2 RAZOR 61.85 | AEGIR LM t1 STORM 61.05 | MERIDIAN GT t3 MANIAC 60.28 | NOVALUX S t3 DEMON 59.50 | NOVALUX S t2 MANIAC 58.73 | 4, 3, 2, 1; +0.77, +0.78, +0.77, +0.80 |

*The design rule* (`field_design.py`, int8; its docstring). The leader is
kept exactly (`LEADERS`, int7's car 5 on both settings) — unless the circuit
changed under it and its lap left a pole window some rival fits: then the
window's pole car, the leader's own car and tune first (only HARD PRO TROPHY 2,
below). The four behind it are searched for together:

* **variety**: no two of the five share a (model, tune); at least
  `TUNE_SPREAD` 3 tune steps and `MODEL_SPREAD` 3 models among the five;
  models one class either side of the event's class car (`CLASS_SPAN`);
  four drivers at least (as before);
* **the tail**: in pace order behind the leader (car 3, car 4, car 1, car
  2; where no designed pass happens, the grid order car 4, 3, 2, 1 — below) at
  `TAIL_TARGETS` +1.0, +3.5, +6.5, +10.0 % of the stock car's sweep lap on
  NORMAL (`HARD_TAIL_TARGETS` −4.5, −2.0, +1.0, +4.5 % on HARD); each car
  at least **`TAIL_GAP` 2.0 % a lap** slower than the one ahead of it and
  each gap at least the one before (the gaps grow down the order); over the
  whole race (`lines_model` from rest, alone: `race_time`) each finish at
  least **`TAIL_FINISH` 1.0 s** behind the one ahead, those gaps growing
  too (within 0.05 s);
* **NORMAL's stock car still 2nd**: the nearest of the four at least
  `STOCK_GAIN` 2.5 s slower than the stock car's sweep lap over the race;
  every one at most `PASSABLE_ALLOUT` 106 % of the stock car's top speed
  (NEON HARBOR's figure since round 4) — 97 % (`PASSABLE`) for cars 3 and
  4 on the flat-out circuits (`FLAT_TRACKS`: RED MESA, SAKURA RING);
* the flat-out pair rule (int6, `PAIR_TOP`) for every designed passing
  pair, now on all 24 fields (`PAIR_RULE_PENDING` is empty).

Picked from the data: 2.0 % because the first int8 design's 1.9 % pair
(ROOKIE CUP 1, car 3 behind car 4) got by only near the end of a two-lap
race (parked, the two finished 0.33 s apart); 1.0 s at the flag as a floor
(a car a second back is a gap, not a train; the designs predict 1.6 s
or more everywhere, the measured gaps are below). Checks:
`field_design.tail_check` and `tests/test_fgt_tools.py
test_every_field_strings_out_behind_its_leader` (and the variety rules in
`test_every_field_is_the_designers_own`).

*Where the rules gave way* (the owner's targets first, then the tail):

* **NORMAL ROOKIE CUP 1 keeps int7's field** (`field_design.KEPT`). In its
  class range only three (model, tune) pairs lap more than 2.5 s slower than
  the stock PICO 13 over its two laps (PICO 13 tune 0, PICO 13 tune 1 and
  SPARRA RS tune 0, the last two only with LEARNER or NOVICE); a fourth
  different pair laps at most +2.7 % (the tune-2 PICO 13 with LEARNER) and
  is quicker than the stock car on the straights. The varied field the rules
  allowed (`[(1, 1, 1, 8), (0, 0, 6, 3), (1, 0, 3, 7), (0, 2, 0, 8), (4, 0,
  5, 15)]`) put the stock PICO 13 (sweep) **3rd**, 0.12 s behind that car.
* **HARD GRAND FINAL keeps int7's field** (`KEPT`): the varied tail field
  (`[(5, 5, 2, 30), (5, 4, 7, 28), (7, 0, 4, 29), (6, 4, 1, 27), (6, 2, 6,
  30)]`) left HARD's plausible build — the AEGIR LM at its ceiling, sweep —
  **2nd, 0.35 s** behind the pole car, which it caught in lap 4 and could
  not pass (laps 58.43–58.68 against the leader's 58.72). int7's field
  already has five different cars and tunes, three models and three tune
  steps; its cars 1..4 are 1.3 % a lap apart (short of `TAIL_GAP`).
* **The flat-out circuits.** The first int8 ROOKIE CUP 3 (cars 3 and 4 at
  104 % and 99.5 % of the stock SPARRA RS's top speed) left the stock car
  **4th**, behind both: hence `PASSABLE` for cars 3 and 4 on `FLAT_TRACKS`.
  The next (with it) had car 3 2.0 % a lap and 2.6 % of top speed the
  quicker of the pair it starts behind — and it sat behind car 4 for all
  three laps parked (0.1 s apart at the flag): on SAKURA RING the INSIDE
  and MIDDLE lines are never 15 texels apart for 20 cells (the bake's
  passing windows, `lines_bake --report`), so the designed 3-passes-4 pair
  cannot pass; PRO TROPHY 2's car 1, 3.0 % the quicker, sat behind car 2 all four laps
  (0.2 s). Nor did ROOKIE CUP 2's or STREET CUP 1's car 3 get by car 4 (0.5 s, 0.1 s at
  the flag, parked). There (`NO_PASS`: SAKURA RING; `NO_PASS_EVENTS`: NORMAL ROOKIE CUP 2
  and STREET CUP 1) the grid is the pace order (car 4, 3, 2, 1) and no pass
  is designed; the race_rules grid test reads the designed pairs from
  `field_design.pairs_for`.
* On HARD the stock car is off the podium where three rivals lap quicker
  than it; with the leaders kept, four HARD fields could not put two of the
  four more than 2 % quicker than the stock car behind a leader only 1.5–2.6
  % quicker (STREET CUP 2, PRO TROPHY 1, WORLD GP 1, WORLD GP 2): their
  tails start at the leader + 1.2 % (`SPACE`).
* **The races moved three windows and two more fields** (re-raced, below).
  On the Lantern Step floor the ceiling car's race from the back costs
  more than phase 2 measured on the old floor: ROOKIE CUP 3 5.8 s (was
  2.3; the SPARRA RS at its ceiling ran 2nd, 0.27 s, to a pole car the old
  window allowed), PRO TROPHY 2 4.7 s (was 2.0; the MERIDIAN GT 2nd by
  1.00 s), HARD PRO TROPHY 2 8.8 s (was 2.2; the plausible MERIDIAN GT 2nd
  by 0.3 s to int7's AEGIR LM, which it caught and could not pass on
  SAKURA's straights). `START_COST` holds the new figures: NORMAL ROOKIE CUP
  3 and PRO TROPHY 2's windows are then empty (`RULE_EXCEPTIONS`: rule 1
  first) and **int7's leaders stand, exactly**; HARD PRO TROPHY 2's window
  (40.18–40.32) takes a pole car the plausible build can beat — **the one
  leader changed: AEGIR LM tune 0, HOTSHOT → VETERAN** (the same car and
  tune, 0.48 s a lap slower). NORMAL WORLD GP 2's varied field left the
  AEGIR LM at its ceiling 2nd (1.2 s) and HARD PRO TROPHY 1's left the
  plausible BISON V8 2nd (1.0 s): both keep int7's fields (`KEPT`; each has
  five different cars and tunes already).

* **HARD ROOKIE CUP 3's purse is 4th, not on the podium (open).** Round
  4's test asks the purse's build (SPARRA RS + WIDE WHEELS) not to win the
  first three HARD events but to make the podium. On the Lantern Step floor
  it ran 4th three times: 0.53 s and 0.55 s behind a car 0.85 s a lap
  slower but quicker on the straights, then — with `PURSE_PODIUM` (the
  second of the four 2.5 s slower than the purse over the race) and every
  car behind it no quicker than the purse on the straights — 0.80 s behind
  a SPARRA RS of its own top speed. SAKURA RING is won on the straights and
  no pass is designed there: only a car under 97 % of the purse's top speed
  lets it by, and the stock SPARRA RS has that same top speed, so such a
  field puts the stock car on the podium too (a search with a wider beam
  found one: cars 1.8–22 % slower than the stock car). Kept: the purse does
  not win (the brief's rule), the plausible build wins by 2.5 s, the stock
  car is 4th; `test_hard_is_not_won_with_the_starting_purse[2]` is red. The
  owner's call: HARD ROOKIE CUP 3's purse on the podium, or its stock car
  off it.

AFTER (this branch; `KEPT` fields are int7's):

#### NORMAL

| event | car 1 (row ahead of the player) | car 2 | car 3 | car 4 | car 5 (pole) | pace order behind the leader, gaps a lap |
|---|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY, 2 laps) | PICO 13 t0 ROLLER 58.73 | SPARRA RS t0 LEARNER 60.22 | PICO 13 t0 KEEN 56.98 | PICO 13 t0 TOURER 58.28 | GLACIER X4 t0 CLUBMAN 49.63 | 3, 4, 1, 2; +7.35, +1.30, +0.45, +1.48; 2 repeated (model, tune) |
| 1 ROOKIE CUP 2 (PINE RIDGE, 2 laps) | HALCYON C t0 LEARNER 79.83 | SPARRA RS t0 CRUISER 77.10 | PICO 13 t1 ROLLER 75.08 | PICO 13 t0 STAR 73.38 | SPARRA RS t2 BRAKER 66.52 | 4, 3, 2, 1; +6.87, +1.70, +2.02, +2.73 |
| 2 ROOKIE CUP 3 (SAKURA RING, 3 laps) | PICO 13 t2 LEARNER 60.20 | SPARRA RS t1 NOVICE 58.35 | SPARRA RS t0 STEADY 57.07 | PICO 13 t0 STORM 55.90 | HALCYON C t2 SMOOTH 48.53 | 4, 3, 2, 1; +7.37, +1.17, +1.28, +1.85 |
| 3 STREET CUP 1 (NEON HARBOR, 3 laps) | HALCYON C t1 FULL 82.87 | SPARRA RS t3 FURY 80.12 | GLACIER X4 t0 PUSH 78.10 | PICO 13 t2 DEMON 76.30 | NOVALUX S t2 BLITZ 64.28 | 4, 3, 2, 1; +12.02, +1.80, +2.02, +2.75 |
| 4 STREET CUP 2 (RED MESA, 3 laps) | BISON V8 t3 LEARNER 45.38 | HALCYON C t1 STAR 46.95 | GLACIER X4 t2 ROLLER 43.15 | HALCYON C t3 CRUISER 44.23 | NOVALUX S t0 CLUBMAN 39.38 | 3, 4, 1, 2; +3.77, +1.08, +1.15, +1.57 |
| 5 STREET CUP 3 (GRAND CIRCUIT, 3 laps) | SPARRA RS t3 STORM 77.33 | GLACIER X4 t0 HOTSHOT 80.10 | GLACIER X4 t1 PUSH 73.60 | HALCYON C t2 SHARP 75.23 | MERIDIAN GT t1 FULL 68.90 | 3, 4, 1, 2; +4.70, +1.63, +2.10, +2.77 |
| 6 PRO TROPHY 1 (SUNSET BAY, 4 laps) | GLACIER X4 t1 SURGE 45.37 | MERIDIAN GT t2 LEARNER 46.88 | NOVALUX S t0 TOURER 43.15 | HALCYON C t3 SHARP 44.17 | BISON V8 t2 MANIAC 39.50 | 3, 4, 1, 2; +3.65, +1.02, +1.20, +1.52 |
| 7 PRO TROPHY 2 (SAKURA RING, 4 laps) | MERIDIAN GT t0 PILOT 47.02 | BISON V8 t1 RAZOR 45.60 | GLACIER X4 t2 FURY 44.32 | HALCYON C t3 MANIAC 43.20 | NOVALUX S t2 DEMON 37.83 | 4, 3, 2, 1; +5.37, +1.12, +1.28, +1.42 |
| 8 PRO TROPHY 3 (NEON HARBOR, 4 laps) | AEGIR LM t0 SURGE 66.83 | NOVALUX S t3 FULL 69.12 | NOVALUX S t2 RAZOR 63.75 | MERIDIAN GT t2 FURY 65.07 | AEGIR LM t1 DEMON 58.32 | 3, 4, 1, 2; +5.43, +1.32, +1.77, +2.28 |
| 9 WORLD GP 1 (RED MESA, 5 laps) | MERIDIAN GT t0 RAZOR 40.03 | HALCYON C t3 MANIAC 41.32 | NOVALUX S t0 HOTSHOT 38.03 | BISON V8 t2 ACE 38.90 | AEGIR LM t1 VETERAN 35.05 | 3, 4, 1, 2; +2.98, +0.87, +1.13, +1.28 |
| 10 WORLD GP 2 (PINE RIDGE, 5 laps) | NOVALUX S t0 DEMON 54.77 | BISON V8 t3 MANIAC 55.80 | MERIDIAN GT t2 RAZOR 53.00 | AEGIR LM t0 SMOOTH 54.43 | AEGIR LM t1 STAR 51.80 | 3, 4, 1, 2; +1.20, +1.43, +0.33, +1.03 |
| 11 GRAND FINAL (GRAND CIRCUIT, 6 laps) | AEGIR LM t1 SURGE 63.67 | MERIDIAN GT t2 STORM 65.73 | NOVALUX S t3 DEMON 60.28 | AEGIR LM t0 BLITZ 61.78 | NOVALUX S t2 MANIAC 58.73 | 3, 4, 1, 2; +1.55, +1.50, +1.88, +2.07 |

#### HARD

| event | car 1 (row ahead of the player) | car 2 | car 3 | car 4 | car 5 (pole) | pace order behind the leader, gaps a lap |
|---|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY, 2 laps) | PICO 13 t1 PILOT 55.08 | SPARRA RS t1 LEARNER 57.55 | PICO 13 t2 SPRINTER 52.17 | SPARRA RS t0 SMOOTH 53.60 | HALCYON C t0 SHARP 50.20 | 3, 4, 1, 2; +1.97, +1.43, +1.48, +2.47 |
| 1 ROOKIE CUP 2 (PINE RIDGE, 2 laps) | PICO 13 t5 TOURER 72.73 | SPARRA RS t4 NOVICE 75.18 | HALCYON C t0 CHARGER 68.67 | PICO 13 t1 HOTSHOT 70.50 | SPARRA RS t2 BRAKER 66.52 | 3, 4, 1, 2; +2.15, +1.83, +2.23, +2.45 |
| 2 ROOKIE CUP 3 (SAKURA RING, 3 laps) | PICO 13 t0 STAR 60.02 | PICO 13 t1 ACE 56.32 | SPARRA RS t0 MANIAC 52.85 | HALCYON C t2 ROLLER 49.62 | GLACIER X4 t1 VETERAN 48.08 | 4, 3, 2, 1; +1.53, +3.23, +3.47, +3.70 |
| 3 STREET CUP 1 (NEON HARBOR, 3 laps) | PICO 13 t5 MANIAC 75.98 | HALCYON C t2 SURGE 78.50 | BISON V8 t4 FLATOUT 71.82 | SPARRA RS t3 DEMON 73.70 | GLACIER X4 t1 STORM 70.07 | 3, 4, 1, 2; +1.75, +1.88, +2.28, +2.52 |
| 4 STREET CUP 2 (RED MESA, 3 laps) | HALCYON C t3 HOTSHOT 43.03 | GLACIER X4 t1 FULL 43.95 | BISON V8 t2 ROLLER 41.33 | MERIDIAN GT t0 CLUBMAN 42.17 | BISON V8 t4 TOURER 40.70 | 3, 4, 1, 2; +0.63, +0.83, +0.87, +0.92 |
| 5 STREET CUP 3 (GRAND CIRCUIT, 3 laps) | BISON V8 t4 CHARGER 73.35 | GLACIER X4 t0 RAZOR 75.87 | NOVALUX S t1 STEADY 69.35 | HALCYON C t3 ACE 71.10 | MERIDIAN GT t2 FLATOUT 67.45 | 3, 4, 1, 2; +1.90, +1.75, +2.25, +2.52 |
| 6 PRO TROPHY 1 (SUNSET BAY, 4 laps) | HALCYON C t4 BLITZ 42.33 | MERIDIAN GT t1 SMOOTH 43.43 | BISON V8 t0 DEMON 42.92 | GLACIER X4 t3 STAR 42.30 | HALCYON C t3 STORM 41.78 | 4, 1, 3, 2; +0.52, +0.03, +0.58, +0.52 |
| 7 PRO TROPHY 2 (SAKURA RING, 4 laps) | BISON V8 t3 FURY 43.40 | GLACIER X4 t5 MANIAC 42.43 | NOVALUX S t1 BRAKER 41.52 | MERIDIAN GT t2 ACE 40.68 | AEGIR LM t0 VETERAN 40.20 | 4, 3, 2, 1; +0.48, +0.83, +0.92, +0.97 |
| 8 PRO TROPHY 3 (NEON HARBOR, 4 laps) | NOVALUX S t4 DEMON 63.50 | NOVALUX S t5 FURY 65.75 | AEGIR LM t1 STORM 60.18 | MERIDIAN GT t3 DEMON 61.70 | AEGIR LM t0 MANIAC 59.28 | 3, 4, 1, 2; +0.90, +1.52, +1.80, +2.25 |
| 9 WORLD GP 1 (RED MESA, 5 laps) | AEGIR LM t0 PILOT 37.37 | BISON V8 t4 STORM 38.15 | MERIDIAN GT t3 FULL 35.88 | NOVALUX S t5 KEEN 36.62 | NOVALUX S t2 PUSH 35.43 | 3, 4, 1, 2; +0.45, +0.73, +0.75, +0.78 |
| 10 WORLD GP 2 (PINE RIDGE, 5 laps) | AEGIR LM t3 STEADY 56.62 | MERIDIAN GT t4 BRAKER 57.88 | MERIDIAN GT t2 BLITZ 54.28 | NOVALUX S t1 HOTSHOT 55.38 | AEGIR LM t0 FULL 53.62 | 3, 4, 1, 2; +0.67, +1.10, +1.23, +1.27 |
| 11 GRAND FINAL (GRAND CIRCUIT, 6 laps) | AEGIR LM t2 RAZOR 61.85 | AEGIR LM t1 STORM 61.05 | MERIDIAN GT t3 MANIAC 60.28 | NOVALUX S t3 DEMON 59.50 | NOVALUX S t2 MANIAC 58.73 | 4, 3, 2, 1; +0.77, +0.78, +0.77, +0.80 |

*The tail, measured* (`field_sweep.py E --parked LAPS`, the event's whole
race, NORMAL's fields — `--parked` races NORMAL only — every rival's own
pace with the player off the circuit): each car's flying lap (its second
lap; designed above) and the gaps between neighbours at the flag, in
finishing order behind the leader. The rule: 1.0 s or more between
neighbours. Every re-designed field holds it — the smallest gap 2.9 s
(STREET CUP 2), most 3.5–9 s, growing down the order on eight of the ten
(STREET CUP 2: 3.9, 2.9, 4.7; PRO TROPHY 1: 4.3, 6.3, 3.7 — its car 1 stayed behind car 2 for
a lap); the two `KEPT` fields do not (ROOKIE CUP 1: 0.9, 0.3; WORLD GP 2:
0.6). HARD's tails are the designs' (`lines_model`; the predicted finish
gaps 2.0–6.0 s) and the HARD rows' flags.

| event | pace order (cars) | flying laps measured, car 1..5 (s) | finish gaps behind the leader, in order (s) |
|---|---|---|---|
| 0 ROOKIE CUP 1 | 5 > 3 > 4 > 1 > 2 | 58.80, 60.20, 58.33, 58.67, 49.67 | 18.5, 0.9, 0.3, 3.0 |
| 1 ROOKIE CUP 2 | 5 > 4 > 3 > 2 > 1 | 79.80, 77.07, 75.13, 73.40, 66.47 | 15.7, 3.2, 3.5, 5.3 |
| 2 ROOKIE CUP 3 | 5 > 4 > 3 > 2 > 1 | 60.13, 58.33, 57.00, 55.87, 48.53 | 23.8, 3.7, 4.4, 5.1 |
| 3 STREET CUP 1 | 5 > 4 > 3 > 2 > 1 | 82.87, 80.07, 78.07, 76.27, 64.33 | 37.7, 5.5, 6.0, 8.2 |
| 4 STREET CUP 2 | 5 > 3 > 4 > 1 > 2 | 45.40, 46.93, 43.13, 44.27, 39.33 | 12.4, 3.9, 2.9, 4.7 |
| 5 STREET CUP 3 | 5 > 3 > 4 > 1 > 2 | 77.33, 80.07, 73.60, 75.20, 68.87 | 17.1, 4.6, 4.9, 8.3 |
| 6 PRO TROPHY 1 | 5 > 3 > 4 > 1 > 2 | 46.87, 47.00, 43.20, 44.13, 39.47 | 16.4, 4.3, 6.3, 3.7 |
| 7 PRO TROPHY 2 | 5 > 4 > 3 > 2 > 1 | 47.00, 45.60, 44.33, 43.20, 37.80 | 22.1, 4.2, 5.4, 5.6 |
| 8 PRO TROPHY 3 | 5 > 3 > 4 > 1 > 2 | 66.80, 69.07, 63.73, 65.07, 58.27 | 24.4, 5.5, 5.6, 9.3 |
| 9 WORLD GP 1 | 5 > 3 > 4 > 1 > 2 | 40.00, 41.27, 38.00, 38.93, 35.07 | 17.0, 4.5, 4.6, 6.6 |
| 10 WORLD GP 2 | 5 > 3 > 4 > 1 > 2 | 54.73, 55.80, 53.00, 54.40, 51.80 | 7.8, 7.4, 0.6, 5.2 |
| 11 GRAND FINAL | 5 > 3 > 4 > 1 > 2 | 63.60, 65.73, 60.27, 61.80, 58.73 | 11.2, 9.2, 10.1, 12.8 |

*The target rows* (one whole race each, NTSC, the player from the back,
the documented drivers; `field_sweep.py E --laps --car M --parts … [--hard]`
on frozen copies of the build each event's bytes match in the final ROM;
passes are rival-on-rival):

NORMAL

| event | stock (sweep) | ceiling | reach | plus2 | late15 |
|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY) | 2nd, leader +6.0 (sweep; 1 passes) | won by 3.8 (late; 1 passes) |  |  |  |
| 1 ROOKIE CUP 2 (PINE RIDGE) | 2nd, leader +5.3 (sweep; 0 passes) | won by 2.9 (sweep; 0 passes) |  |  |  |
| 2 ROOKIE CUP 3 (SAKURA RING) | 2nd, leader +4.1 (sweep; 0 passes) | won, field not home (late; 1 passes) |  | 2nd, leader +0.8 (late; 1 passes) | ceiling: won, field not home (late15; 1 passes)<br>plus2: won by 5.3 (late15; 1 passes) |
| 3 STREET CUP 1 (NEON HARBOR) | 2nd, leader +34.0 (sweep; 0 passes) | won by 4.9 (late; 0 passes) | 2nd, leader +2.3 (late; 0 passes) |  |  |
| 4 STREET CUP 2 (RED MESA) | 2nd, leader +1.7 (sweep; 2 passes) | won, field not home (late3; 2 passes) |  |  |  |
| 5 STREET CUP 3 (GRAND CIRCUIT) | 2nd, leader +3.7 (sweep; 2 passes) | won, field not home (sweep; 2 passes) |  |  |  |
| 6 PRO TROPHY 1 (SUNSET BAY) | 2nd, leader +4.4 (sweep; 2 passes) | won by 2.9 (late; 2 passes) |  |  |  |
| 7 PRO TROPHY 2 (SAKURA RING) | 2nd, leader +5.9 (sweep; 0 passes) | won by 1.1 (late; 0 passes) |  | 2nd, leader +0.8 (late; 0 passes) | ceiling: won, field not home (late15; 0 passes)<br>plus2: won by 1.8 (late15; 0 passes) |
| 8 PRO TROPHY 3 (NEON HARBOR) | 2nd, leader +20.2 (sweep; 2 passes) | won by 3.6 (late; 2 passes) | 2nd, leader +0.6 (late; 2 passes) |  |  |
| 9 WORLD GP 1 (RED MESA) | 2nd, leader +1.4 (sweep; 2 passes) | won by 4.3 (late; 2 passes) |  |  |  |
| 10 WORLD GP 2 (PINE RIDGE) | 2nd, leader +0.8 (sweep; 2 passes) | won by 3.8 (sweep; 2 passes) |  |  |  |
| 11 GRAND FINAL (GRAND CIRCUIT) | 2nd, leader +1.5 (sweep; 2 passes) | won by 4.0 (sweep; 2 passes) |  |  |  |

HARD

| event | plausible | purse | stock (sweep) | plus2 |
|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY) | won by 4.0 (late3; 2 passes) | 2nd, leader +2.9 (late; 2 passes) | 4th, leader +9.9 (sweep; 2 passes) |  |
| 1 ROOKIE CUP 2 (PINE RIDGE) | won by 1.9 (sweep; 3 passes) | 2nd, leader +4.9 (sweep; 1 passes) | 4th, leader +12.2 (sweep; 4 passes) |  |
| 2 ROOKIE CUP 3 (SAKURA RING) | won by 2.5 (late; 0 passes) | 4th, leader +16.1 (late; 0 passes) | 4th, leader +16.1 (sweep; 0 passes) | 2nd, leader +1.1 (late; 0 passes) |
| 3 STREET CUP 1 (NEON HARBOR) | won by 2.7 (late; 2 passes) |  | 4th, leader +16.8 (sweep; 2 passes) |  |
| 4 STREET CUP 2 (RED MESA) | won, field not home (late3; 2 passes) |  | 3rd, leader +5.0 (sweep; 2 passes) |  |
| 5 STREET CUP 3 (GRAND CIRCUIT) | won by 3.6 (sweep; 2 passes) |  | 4th, leader +16.3 (sweep; 2 passes) |  |
| 6 PRO TROPHY 1 (SUNSET BAY) | won by 2.5 (late3; 2 passes) |  | 3rd, leader +2.7 (sweep; 3 passes) |  |
| 7 PRO TROPHY 2 (SAKURA RING) | won, field not home (late; 0 passes) |  | 5th, leader +10.2 (sweep; 0 passes) | won, field not home (late; 0 passes) |
| 8 PRO TROPHY 3 (NEON HARBOR) | won by 3.9 (late; 2 passes) |  | 4th, leader +15.2 (sweep; 2 passes) |  |
| 9 WORLD GP 1 (RED MESA) | won by 4.8 (late; 2 passes) |  | 4th, leader +9.0 (sweep; 2 passes) |  |
| 10 WORLD GP 2 (PINE RIDGE) | won by 4.0 (brake; 2 passes) |  | won, field not home (sweep; 2 passes) |  |
| 11 GRAND FINAL (GRAND CIRCUIT) | won by 4.0 (sweep; 0 passes) |  | 4th, leader +10.4 (sweep; 0 passes) |  |

Against the owner's targets:

| target | result |
|---|---|
| NORMAL: the class car at its ceiling wins | **12 of 12** (1.1 s at PRO TROPHY 2 … "field not home") |
| NORMAL: the stock class car (sweep) 2nd | **12 of 12** (leader +0.8 … +34.0 s) |
| NEON HARBOR: no 1–2 part reach car wins | **both 2nd** (STREET CUP 1 +2.3 s, PRO TROPHY 3 +0.6 s) |
| HARD: the earnings model's build wins | **12 of 12** (1.9 s at ROOKIE CUP 2 … "field not home") |
| HARD: the purse does not win the first three (and, round 4's test, makes the podium) | **2nd, 2nd, 4th** — does not win; ROOKIE CUP 3 off the podium (open, above) |
| HARD GRAND FINAL: the best car at its ceiling wins | **won by 4.0 s** (the plausible build is that car) |
| int6's flat-out pair rule (passers ≥ 2 % top speed) | every designed pair on both settings (`PAIR_RULE_PENDING` empty; on SAKURA RING, ROOKIE CUP 2 and STREET CUP 1 NORMAL no pair is designed) |
| (recorded, not a brief target) a 1–2 part reach car wins only narrowly | ROOKIE CUP 3 and PRO TROPHY 2 are now `RULE_EXCEPTIONS` (empty windows); the SPARRA RS + 2 is 2nd there (+0.8 s on both), late15 with two parts wins by 5.3 s and 1.8 s |
| (recorded) HARD's stock car off the podium | 3rd on STREET CUP 2 and PRO TROPHY 1 (as in phase 2), won on WORLD GP 2 (phase 2's exception), 4th–5th elsewhere |

Rival-on-rival passes: 0–4 a race; none where no pass is designed
(SAKURA RING, ROOKIE CUP 2, STREET CUP 1 NORMAL) — the owner's "rivals
passing each other early … is fine" allows it, and those grids start in
pace order. The course-record seed for SAKURA RING is now DEM 0'38"21 (PRO
TROPHY 2's pole car, int7's NOVALUX S, 37.83 s + 1 %; was DEM 0'33"80 on
the old floor); the other five are unchanged (`rec_seeds.py --show`).

*Tests and gates (int8; targeted, by the brief; at most three emulator or
pytest processes at once)* on the final ROM `b3742193…` unless stated:
`tests/test_fgt_tools.py` `21 passed in 361.72s`; `test_forge_gt_race_rules.py`
`22 passed in 1349.13s` (the grid pace-order test green: int5/int6's PRO
TROPHY 2 red is gone); round 4's shortcut tests and event-2/7 cases (the
bus-stop, the Lantern Step ×2, the Narrows, the player's grid place [2],
PRO TROPHY 2 HARD mid-grid start, the purse [2]) `1 failed, 6 passed`
(the purse [2]: 4th — open, above; on the build before HARD ROOKIE CUP 3's
last field, which moved only its rivals); `test_forge_gt_laptimes.py`
`1 failed, 11 passed` (PAL splits: a lap begun on a two-tick frame read one
tick long — the test's slack now covers the lap before as well; the
splits, board, hook and seeds tests re-run `6 passed`); the lines' tarmac
tests `2 passed`. Gates: rom0-check (with the silent ROM: 36,861 B of code
identical; ROM0 2,365 B free), cleanroom, width-check, tick-check,
time-check, map-check — each exit 0.

**int9: NEON HARBOR's Warehouse split** (`claude/fgt-int9-neon-split`,
from int8 `b771743d`). The owner: "Y splits and merges. Not a lot, not on
every course. Definitely 1 in the neon harbor tracks." The research
(the resume folder's `research/gt_track_ideas.md` §2) recommended one
symmetric split on the top straight; built as recommended, with the
rivals on both branches. What it is: `docs/fgt/design.md` §1.2 "NEON
HARBOR's Warehouse split". Fields NOT re-designed (the brief: a balance
pass follows); measured here.

*The branches, from one restored state* (`Runs`; W0 = waypoint 105, ~430
texels before Signal Tower, at top speed; W1 = 142, past the merge; the
three bracket drivers as they drive and braked runs, five speeds from
W0 + 7, the same set on each branch; ticks left / right branch):

| car (stock) | late | late15 | sweep | braked 1.2 / 1.26 / 1.3 / 1.34 / 1.4 × corner speed | best |
|---|---|---|---|---|---|
| PICO 13 | 609 / 609 | 597 / 598 | 621 / 620 | 598/598, 592/592, 586/587, 604/607, 620/622 | **586 / 587** |
| MERIDIAN GT | 471 / 470 | 465 / 466 | 481 / 481 | 460/461, 455/455, 450/451, 448/449, 486/488 | **448 / 449** |
| AEGIR LM | 418 / 418 | 408 / 409 | 427 / 426 | 403/403, 400/401, 398/400, 396/398, 407/409 | **396 / 398** |

A wider search per car (13 coarse runs and 4 refined a side, scratch
`probe_branch.py`) gave the same bests (586 / 587, 448 / 449, 396 / 398).
The left branch is at most 2 ticks (0.033 s) quicker, the right never;
mirror runs differ by 0–3 ticks (the approach: Signal Tower's exit and
the Dog-Leg's entry are both on the left). No run left the tarmac.
Before the split (int8) this stretch was one road; the research's
asymmetric quay road was 1.9–2.3 s quicker.

*Rivals* (`lines_watch.py`, whole races with the sweep's driver, and the
test's parked runs): STREET CUP 1 — every rival's lap within 0.02 s of
`lines_model.py` alone, 0 ticks off the road, 0 rival-rival contacts, no
pass begun; PRO TROPHY 3 — laps within 0.03 s of `lines_model.py`, 0 off
the road, 0 rival-rival contacts, four passes begun (two by), one
completing at station 422 (the merge) without contact. Parked, two laps
each: both branches used, every rival on its line's branch by 40+ texels,
no contact from 16 stations before the fork to 32 past the merge.

*The events' target rows* (one whole race each, `field_sweep.py --laps`):
STREET CUP 1 — NORMAL stock HALCYON C (sweep) 2nd (the leader 2.67 s
ahead); NORMAL ceiling HALCYON C (late) 1st by 4.82 s; NORMAL reach
GLACIER X4 + 2 (late) 2nd, 2.40 s behind; HARD plausible BISON V8 (late)
1st by 3.07 s; HARD stock (sweep) 4th. PRO TROPHY 3 — NORMAL stock NOVALUX S
(sweep) 2nd (4.88 s behind); NORMAL ceiling NOVALUX S + 5 (late) 1st by
3.53 s; NORMAL reach NOVALUX S + 2 (late) 2nd, 0.60 s behind; HARD
plausible MERIDIAN GT + 5 (late) 1st by 3.70 s; HARD stock (sweep) 4th.
Every row as int8 targeted it (NORMAL ceiling wins, stock car 2nd, no
NEON reach win; HARD plausible wins, stock off the podium).

*Frame scans* (`frame_scan.py`, the sweep's driver, through the run home):
STREET CUP 1 NTSC 219 of 262 (83.6 %), PAL 281 of 312 (90.1 %); after the
flag 160 / 192. PRO TROPHY 3 NTSC 231 (88.2 %), PAL 276 (88.5 %); after
the flag 154 / 203. None dropped. The rivals' cost a tick with a car in
the split against without (profiling build, PRO TROPHY 3): NTSC mean
37.9 / 37.8 lines, worst 75 / 87; PAL 35.3 / 35.4, worst 79 / 91.

*Tests* (ROM `74b28bd7…`, silent `5d166996…`): `test_forge_gt_split.py`
`12 passed`; `test_fgt_tools.py` 21 passed and `test_fgt_tracks.py`
`44 passed` (its racing-line and minimap checks made split-aware);
`test_forge_gt_laptimes.py` `12 passed`; `test_forge_gt_race_rules.py`
`22 passed`; round 4's dog-leg, chicane and NEON reach tests `7 passed`;
`test_forge_gt_lines.py` `5 failed, 20 passed` — the push test (its
helper placed the car from the centre line; split-aware now, `1 passed`)
and four reds that are int8's own, the same messages and numbers on
`b771743d` rebuilt from source (`4 failed, 2 passed` there): the pass count
(US_PASSN 2 against 3), the contact hold at station 348, the reversed
swap's held-up cars, ROOKIE CUP 2's 34 ticks off the road. Gates:
rom0-check (with the silent ROM: 37,301 B of code identical; ROM0 2,010 B
free), cleanroom, width-check, tick-check, time-check, map-check — each
exit 0.

*Not changed and not re-measured:* the solo laps (`solo_laps.json`) and
the fields designed from them: NEON HARBOR's player lap is ~19 texels
longer on either branch (+0.05–0.1 s a lap); the rivals' baked lines
there are capped at their top speed through the R 600 kinks.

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

**int10: the integration and the final balance pass** (`claude/fgt-int10`,
from int9 split `b62cc6a0`, with int8 pause `a0d884a4`, int9 width/dirt
`46317353` and int9 gearing `2a35aa4b` merged; ROM md5s in the last commit
message).

*The merges.* Every conflict was resolved by keeping both features:

| where | one side | the other | int10 |
|---|---|---|---|
| `fgt_lines.asm`, `state.toml` `lnb` | the split's BS/BN/B/BSIDE at words 17..20 (21 words) | width/dirt: the dirt's DF/DT at words 17..18 (19 words) | 23 words: the split at 17..20, the dirt at 21..22; `fgtl_arm` indexes `fgtl_trk` at track × 46 |
| `trackgeom.py` | `CenterLine(splits=)` | `CenterLine(widths=, dirt=)` | all three |
| `lines_model.predict` | `standing` (int8); the acceleration row itself (gearing) | `aispdd` (width/dirt) | all three; every caller passes the dirt pace (`race_time`, `gearing.proxy_laps`, `lines_model.main`, `lines_watch`, the swap case) |
| `play.py` driver | `play.aim` (split); `unstick` (gearing) | two waypoints ahead on dirt | `aim(path, wp + (1 when unsticking, 2 on dirt, else 3))` |
| round 4's shortcut probe | off-tarmac and wall ticks counted apart (int8) | dirt (7) is road: off = surface 2..4 | off = 2..4, wall ticks apart |
| `test_fgt_tracks` racing line | the split's branch points | `TC.ROADLIKE` (dirt) | branch points checked against `ROADLIKE` |
| `state.toml` | the pause's words (int8) | the gearing's `accrow` / `pgear` / `pdiv` | all; the car block 70 fields (width/dirt's two) |
| `fgt_stats` claim | gearing 16,384 B | width/dirt's GRIPD / AISPDD | 16,640 B (the blob 16,624); GRIPD at the gearing's 32 bands; claim sites re-packed (`blob_order.py --write`) |
| `fgt_race.asm` | gearing's US_ACCROW asserts | the claim covering AISPDD | both; `fgtr_pull`'s 3/4 on dirt applies to the US_ACCROW pull (the dirt test against the mirror, every tick) |
| `field_sweep.level_rows`, `fgt_model.Rows` | the gearing's per-car rows | AISPDD, GRIPD | both |
| `solo_laps.json`, `tracks_report.json` | | | re-measured / regenerated |
| tests | `test_manual_gears…` launched unsteered on int7's SAKURA RING start | int8 put the start on the short straight after the Lantern Step | compared while every run is on the tarmac |

Clean build after the gearing merge: ROM0 1,517 B free (int9 split 2,010;
gearing alone 2,131), FARCODE 24,932 B free.

*Step 2, the five known issues:*

1. **int9's in-game width/dirt shots were a teleport artefact, not a render
   bug.** They were taken by restoring work RAM at the green and writing the
   car to a far waypoint: the floor streams round the camera incrementally,
   so the camera jumped onto ground the VRAM had never received. Reproduced
   (`assert_floor_matches_world` at the teleported points): 1,269 of 1,586,
   1,406 of 1,485 and 1,538 of 1,611 visible tiles not the world's. Driven
   there in a race (`late`, the MERIDIAN GT, PRO TROPHY 1 and STREET CUP 2):
   every visible tile matches the world at every shot, and in a floor check
   every 15 frames (155 round SUNSET BAY, 121 round RED MESA, 0 mismatched).
   Every int9wd in-game view is re-shot by driving (`<resume>/int10_shots/`).
   Driven, the dirt at a distance ran into the desert pan and the cliff
   shade: the earth is a step darker and greyer (`#6c5044`, berm `#34241c`;
   luma ~88 against the pan's ~137, was ~98).
2. **RED MESA's Narrows has its chevrons back** — six, as on int7 (four
   before the first corner, two before the second), on the dirt in
   `chevron_d`: the chevron paint with surface DIRT (in the tarmac's paint a
   chevron could turn a dirt tile into tarmac by majority; that is why int9
   left them off).
3. **SUNSET BAY's Shell Corner is walled right behind its kerb**, 200 texels
   either side (`pockets=((4, 4, "kerb", 200.0),)`; at 120 a held wall
   slide ran onto the exit's outside grass past the wall's end: 201 ticks
   with 9 grass ticks). Measured (the MERIDIAN GT at its ceiling, one state,
   before the gearing merge): best clean 220 (1133 from W0 + 6, 8 texels
   in; late as it drives 228, late3 231, sweep 235), the only line off the
   tarmac 248 (one tick), the quickest held line a wall slide, 201 — a gain
   of 19 ticks, accepted. `test_sunset_bays_wide_straights_open_no_line_off_the_tarmac[shell-corner]`
   is a passing test of the rule (was a strict xfail). The wall's tiles
   took the floor to 257; the beach umbrellas' shade now stays in its own
   tile (5 tiles → 2): 252, nothing approximated.
4. **The scripted driver's pass offset is fixed**: 15 texels (PASS_EDGE 9
   inside the narrowest road), no longer read from the width ahead.
5. **The lines tests** (on the build before the gearing merge). ROOKIE CUP
   2's swap rival off the road was car 1 — dealt the field's quickest pace
   at the back, beside the player's stock car — which held its WIDE line (0
   texels off) until the sweep's driver, pulling out round a train of
   slower rivals, leaned on it through a bend at PINE RIDGE's stations
   157–170 for ~105 contact ticks and pushed it 28 texels off; it eased back
   at the kernel's rejoin rate: 181 ticks off the road. Not the field's car
   and line: the test now tells a shove from a car leaving the road
   (`off_spells`: none leaves the road without contact from the player's
   car in the 2 s before; back on it within 5 s of the last contact: 117
   ticks measured). The other three: US_PASSN 2 against 3 (the kernel counts
   a pass four stations clear, PS_GOT; the third "ahead when it ended" was
   1 → 2, which dropped back and went home 3.68 stations ahead — the test
   counts the kernel's passes and checks an uncounted one ended under four
   stations clear; green); the contact hold at station 348 (the car ahead in
   fgtl_seek's window on two hold ticks, neither the rival's turn — seek
   runs one tick in four in the hold; the test reads the window on the
   rival's turns; green); the reversed swap's held-up cars (GRAND FINAL: on
   int8's field the deal by INSIDE-line lap put the quicker paces on the
   slow WIDE line, laps alone 61.33–62.58 s, no pair 2 % apart).

*Step 3, the final balance pass* (every change in: the pause, the widths and
the dirt, the split, the walls, the gearing).

*The solo laps* (`solo_laps.py measure`, frozen `2b3f08fe…`, the gearing
merge before any field moved; four slots): all 300 laps the designers read
— every car stock and at its ceiling on the tuning circuits, each event's
class car stock / plus2 / ceiling, the reach cars, the purse's and HARD's
plausible builds, by the circuit's bracket drivers, keyed by car
(`A/T/G/B/H@MODEL.SLOT`), the STANDARD final drive. `tuning_laps.json`
regenerated from them. The gearing's stock fit, re-based: its "before"
laps were int7's floors' (−9 % against the Lantern Step); re-measured on
`689e90ce…` (int10 with every merge but the gearing), one driver a circuit
as the gearing's record, plus the BISON V8's RED MESA bracket (on the dirt
`late` alone slides: 46.98 → 46.55): every stock car's mean change over the
six circuits within ±0.13 %, 44 of 48 cells within ±0.3 %, the largest
+0.45 % (HALCYON C, GRAND CIRCUIT). **The class overlap on PINE RIDGE**
(recorded, not changed — no target needs it): the HALCYON C at its ceiling
laps 56.22, 1.8 % behind the quickest stock A car (NOVALUX S 55.22), under
the 2 % margin; the BISON V8 56.68 (2.6 %), the GLACIER X4 56.72 (2.7 %).
`test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road`
is red on that one assertion.

*The fields* (`field_design.py --design --write`, NORMAL and HARD, int8's
rules on the new laps; every leader kept where its window allowed, int8's
`KEPT` fields kept). Then each event was raced and four moved again:

* **HARD ROOKIE CUP 1 and 2** — on the gearing's rows the plausible build
  ran 2nd, 0.85 s behind the HALCYON C t0 SHARP (50.20) and 0.72 s behind
  the SPARRA RS t2 BRAKER (66.68). The owner's HARD rule (the career build
  wins) forces the change: each leader keeps its car and tune with a slower
  driver, VETERAN (51.17 / 67.47; `LEADER_CHANGES`); `START_COST` holds
  the measured costs (6.2 / 4.5 s). Raced: the plausible build wins by 5.0
  and 1.9 s, the purse 2nd and 3rd.
* **HARD STREET CUP 1** — the designer moved its leader (GLACIER X4 t1 STORM
  → RAZOR, 70.15 → 71.03): STORM's lap fell under the window's 70.33 (the
  plausible BISON V8 could not win by HARD_WIN). Raced: won by 5.2 s.
* **NORMAL STREET CUP 2** — the stock BISON V8 (sweep) ran 3rd behind car 3
  (designed +2.0 %, then +3.1 %): from the back its laps were 48.30 / 44.83 /
  44.08 against 43.13 alone, on the dry wash in traffic. `STOCK_GAIN_AT`
  {4: 6.0 s}: car 3 +4.6 %; raced: 2nd, the leader +4.0 s.
* **NORMAL WORLD GP 1** — parked, car 1 (designed 4.3 % the quicker) sat
  behind car 2 all five laps on RED MESA and finished 0.3 s behind it.
  `NO_PASS_EVENTS` takes it: the grid is the pace order, no pass designed.

The fields (int10; each cell the car, its tune, its driver and its flying
lap alone on its grid place's line, `lines_model`; the last column the pace
order behind the leader, the laps and finishes apart):

#### NORMAL

| event | car 1 (row ahead of the player) | car 2 | car 3 | car 4 | car 5 (pole) | pace order behind the leader; laps apart; finishes apart (lines_model) |
|---|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY, 2 laps) | PICO 13 t0 ROLLER 58.83 | SPARRA RS t0 LEARNER 60.30 | PICO 13 t0 KEEN 57.02 | PICO 13 t0 TOURER 58.33 | GLACIER X4 t0 CLUBMAN 49.67 | 3, 4, 1, 2; 2.3 %, 0.9 %, 2.5 %; 2.6 s, 1.0 s, 2.5 s (KEPT); tail rule broken |
| 1 ROOKIE CUP 2 (PINE RIDGE, 2 laps) | HALCYON C t0 LEARNER 79.88 | SPARRA RS t0 CLUBMAN 77.28 | PICO 13 t1 ROLLER 75.18 | PICO 13 t0 STAR 73.52 | SPARRA RS t2 BRAKER 66.68 | 4, 3, 2, 1; 2.3 %, 2.8 %, 3.4 %; 3.1 s, 4.1 s, 5.0 s |
| 2 ROOKIE CUP 3 (SAKURA RING, 3 laps) | PICO 13 t0 ROLLER 62.12 | SPARRA RS t1 LEARNER 59.93 | PICO 13 t1 CLUBMAN 57.87 | SPARRA RS t0 VETERAN 56.08 | HALCYON C t2 SMOOTH 48.45 | 4, 3, 2, 1; 3.2 %, 3.6 %, 3.6 %; 5.3 s, 6.0 s, 6.9 s |
| 3 STREET CUP 1 (NEON HARBOR, 3 laps) | HALCYON C t1 FULL 82.90 | SPARRA RS t3 FURY 80.20 | GLACIER X4 t0 PUSH 78.02 | PICO 13 t2 DEMON 76.30 | NOVALUX S t2 BLITZ 64.48 | 4, 3, 2, 1; 2.2 %, 2.8 %, 3.4 %; 5.0 s, 6.5 s, 8.2 s |
| 4 STREET CUP 2 (RED MESA, 3 laps) | HALCYON C t3 NOVICE 47.45 | SPARRA RS t2 HOTSHOT 49.05 | GLACIER X4 t1 RACER 45.13 | BISON V8 t0 TIDY 46.22 | NOVALUX S t0 CLUBMAN 40.53 | 3, 4, 1, 2; 2.4 %, 2.7 %, 3.4 %; 3.3 s, 3.5 s, 5.0 s |
| 5 STREET CUP 3 (GRAND CIRCUIT, 3 laps) | HALCYON C t1 FURY 77.68 | PICO 13 t3 SURGE 80.30 | SPARRA RS t2 DEMON 73.77 | GLACIER X4 t0 PUSH 75.62 | MERIDIAN GT t1 FULL 68.83 | 3, 4, 1, 2; 2.5 %, 2.7 %, 3.4 %; 5.4 s, 6.3 s, 7.8 s |
| 6 PRO TROPHY 1 (SUNSET BAY, 4 laps) | GLACIER X4 t2 SMOOTH 45.43 | MERIDIAN GT t1 NOVICE 47.00 | NOVALUX S t0 TOURER 43.25 | HALCYON C t3 CHARGER 44.17 | BISON V8 t2 MANIAC 39.43 | 3, 4, 1, 2; 2.1 %, 2.9 %, 3.4 %; 3.7 s, 4.8 s, 6.3 s |
| 7 PRO TROPHY 2 (SAKURA RING, 4 laps) | BISON V8 t1 STAR 47.02 | MERIDIAN GT t0 FULL 45.53 | HALCYON C t3 STORM 44.28 | GLACIER X4 t2 DEMON 43.17 | NOVALUX S t2 DEMON 37.82 | 4, 3, 2, 1; 2.6 %, 2.8 %, 3.3 %; 4.7 s, 5.0 s, 5.9 s |
| 8 PRO TROPHY 3 (NEON HARBOR, 4 laps) | NOVALUX S t3 BLITZ 67.08 | GLACIER X4 t2 MANIAC 69.30 | MERIDIAN GT t3 RAZOR 63.82 | AEGIR LM t0 FULL 65.13 | AEGIR LM t1 DEMON 58.43 | 3, 4, 1, 2; 2.1 %, 3.0 %, 3.3 %; 5.4 s, 7.6 s, 8.8 s |
| 9 WORLD GP 1 (RED MESA, 5 laps) | GLACIER X4 t3 SHARP 41.93 | NOVALUX S t0 BRAKER 40.62 | BISON V8 t2 STORM 39.47 | MERIDIAN GT t1 RAZOR 38.57 | AEGIR LM t1 VETERAN 35.82 | 4, 3, 2, 1; 2.3 %, 2.9 %, 3.2 %; 4.5 s, 5.7 s, 6.4 s |
| 10 WORLD GP 2 (PINE RIDGE, 5 laps) | NOVALUX S t0 DEMON 54.88 | BISON V8 t3 MANIAC 55.80 | MERIDIAN GT t2 RAZOR 52.93 | AEGIR LM t0 SMOOTH 54.48 | AEGIR LM t1 STAR 51.80 | 3, 4, 1, 2; 2.9 %, 0.7 %, 1.7 %; 7.7 s, 2.2 s, 4.4 s (KEPT); tail rule broken |
| 11 GRAND FINAL (GRAND CIRCUIT, 6 laps) | AEGIR LM t1 SURGE 63.68 | MERIDIAN GT t2 RAZOR 66.02 | NOVALUX S t3 DEMON 60.50 | AEGIR LM t0 BLITZ 61.85 | NOVALUX S t2 MANIAC 58.95 | 3, 4, 1, 2; 2.2 %, 3.0 %, 3.7 %; 8.2 s, 11.0 s, 14.0 s |

#### HARD

| event | car 1 (row ahead of the player) | car 2 | car 3 | car 4 | car 5 (pole) | pace order behind the leader; laps apart; finishes apart (lines_model) |
|---|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY, 2 laps) | PICO 13 t1 STEADY 55.22 | SPARRA RS t1 LEARNER 57.70 | PICO 13 t2 SPRINTER 52.22 | SPARRA RS t0 SMOOTH 53.62 | HALCYON C t0 VETERAN 51.17 | 3, 4, 1, 2; 2.7 %, 3.0 %, 4.5 %; 2.7 s, 3.2 s, 4.6 s |
| 1 ROOKIE CUP 2 (PINE RIDGE, 2 laps) | PICO 13 t4 TOURER 72.80 | SPARRA RS t3 NOVICE 75.50 | HALCYON C t0 RACER 68.85 | PICO 13 t1 SHARP 70.67 | SPARRA RS t2 VETERAN 67.47 | 3, 4, 1, 2; 2.6 %, 3.0 %, 3.7 %; 3.7 s, 3.8 s, 5.3 s |
| 2 ROOKIE CUP 3 (SAKURA RING, 3 laps) | PICO 13 t0 SURGE 58.93 | SPARRA RS t0 SURGE 55.70 | PICO 13 t1 MANIAC 52.68 | PICO 13 t2 DEMON 49.83 | GLACIER X4 t1 VETERAN 48.03 | 4, 3, 2, 1; 5.7 %, 5.7 %, 5.8 %; 8.6 s, 9.0 s, 9.8 s |
| 3 STREET CUP 1 (NEON HARBOR, 3 laps) | BISON V8 t3 FLATOUT 75.95 | PICO 13 t5 FURY 78.73 | HALCYON C t4 FULL 72.05 | SPARRA RS t2 MANIAC 73.67 | GLACIER X4 t1 RAZOR 71.03 | 3, 4, 1, 2; 2.2 %, 3.1 %, 3.7 %; 4.9 s, 6.8 s, 8.1 s |
| 4 STREET CUP 2 (RED MESA, 3 laps) | MERIDIAN GT t0 CLUBMAN 44.45 | GLACIER X4 t1 SHARP 45.53 | HALCYON C t3 ACE 42.67 | BISON V8 t5 NOVICE 43.53 | BISON V8 t4 TOURER 42.13 | 3, 4, 1, 2; 2.0 %, 2.1 %, 2.4 %; 2.2 s, 3.0 s, 3.2 s |
| 5 STREET CUP 3 (GRAND CIRCUIT, 3 laps) | BISON V8 t5 SMOOTH 73.60 | HALCYON C t1 STORM 76.17 | NOVALUX S t0 SHARP 69.63 | GLACIER X4 t4 PILOT 71.45 | MERIDIAN GT t2 VETERAN 67.77 | 3, 4, 1, 2; 2.6 %, 3.0 %, 3.5 %; 5.1 s, 6.5 s, 8.0 s |
| 6 PRO TROPHY 1 (SUNSET BAY, 4 laps) | HALCYON C t4 BLITZ 42.23 | MERIDIAN GT t1 SMOOTH 43.50 | BISON V8 t0 DEMON 42.87 | GLACIER X4 t3 STAR 42.28 | HALCYON C t3 STORM 41.73 | 1, 4, 3, 2; 0.1 %, 1.4 %, 1.5 %; 0.0 s, 2.7 s, 2.2 s (KEPT); tail rule broken |
| 7 PRO TROPHY 2 (SAKURA RING, 4 laps) | GLACIER X4 t3 STORM 43.30 | NOVALUX S t1 RACER 41.95 | MERIDIAN GT t2 PUSH 41.05 | BISON V8 t4 MANIAC 40.22 | AEGIR LM t0 HOTSHOT 39.72 | 4, 3, 2, 1; 2.1 %, 2.2 %, 3.2 %; 3.2 s, 3.7 s, 5.3 s |
| 8 PRO TROPHY 3 (NEON HARBOR, 4 laps) | MERIDIAN GT t3 MANIAC 63.55 | MERIDIAN GT t4 RAZOR 65.88 | AEGIR LM t1 STORM 60.25 | NOVALUX S t2 DEMON 61.47 | AEGIR LM t0 MANIAC 59.48 | 3, 4, 1, 2; 2.0 %, 3.4 %, 3.7 %; 4.9 s, 8.3 s, 9.4 s |
| 9 WORLD GP 1 (RED MESA, 5 laps) | AEGIR LM t0 BRAKER 38.23 | BISON V8 t3 MANIAC 39.15 | MERIDIAN GT t4 PUSH 36.72 | NOVALUX S t5 VETERAN 37.47 | NOVALUX S t2 ACE 36.25 | 3, 4, 1, 2; 2.0 %, 2.0 %, 2.4 %; 3.5 s, 3.9 s, 4.8 s |
| 10 WORLD GP 2 (PINE RIDGE, 5 laps) | NOVALUX S t1 SURGE 56.53 | MERIDIAN GT t5 BRAKER 57.90 | NOVALUX S t3 PUSH 54.27 | MERIDIAN GT t4 SHARP 55.37 | AEGIR LM t0 FULL 53.62 | 3, 4, 1, 2; 2.0 %, 2.1 %, 2.4 %; 5.4 s, 6.0 s, 6.6 s |
| 11 GRAND FINAL (GRAND CIRCUIT, 6 laps) | AEGIR LM t2 RAZOR 61.90 | AEGIR LM t1 STORM 61.07 | MERIDIAN GT t3 MANIAC 60.10 | NOVALUX S t3 DEMON 59.73 | NOVALUX S t2 MANIAC 58.95 | 4, 3, 2, 1; 0.6 %, 1.6 %, 1.4 %; 2.2 s, 6.0 s, 4.9 s (KEPT); tail rule broken |

*The tail, measured* (`field_sweep.py E --parked LAPS`, NORMAL, every
rival's own pace, the player off the circuit; the frozen final fields):

| event | finishing order (cars) | flying laps measured, car 1..5 (s) | finish gaps behind the leader, in order (s) |
|---|---|---|---|
| 0 ROOKIE CUP 1 | 5 > 3 > 4 > 1 > 2 | 58.80, 60.33, 58.13, 58.67, 49.67 | 18.5, 0.7, 0.7, 2.9 |
| 1 ROOKIE CUP 2 | 5 > 4 > 3 > 2 > 1 | 79.87, 77.33, 75.20, 73.47, 66.73 | 15.2, 3.3, 3.8, 5.1 |
| 2 ROOKIE CUP 3 | 5 > 4 > 3 > 2 > 1 | 62.13, 59.93, 57.87, 56.07, 48.47 | 24.1, 5.1, 6.5, 6.0 |
| 3 STREET CUP 1 | 5 > 4 > 3 > 2 > 1 | 82.87, 80.20, 78.00, 76.33, 64.47 | 37.1, 5.3, 6.5, 7.9 |
| 4 STREET CUP 2 | 5 > 3 > 4 > 1 > 2 | 47.40, 49.07, 45.20, 46.60, 40.60 | 15.5, 3.3, 2.7, 4.9 |
| 5 STREET CUP 3 | 5 > 3 > 4 > 1 > 2 | 77.67, 80.33, 73.73, 75.60, 68.87 | 17.9, 4.8, 5.2, 7.9 |
| 6 PRO TROPHY 1 | 5 > 3 > 4 > 1 > 2 | 45.40, 47.00, 43.27, 44.20, 39.47 | 16.9, 4.1, 4.5, 5.9 |
| 7 PRO TROPHY 2 | 5 > 4 > 3 > 2 > 1 | 47.00, 45.53, 44.33, 43.13, 37.80 | 21.3, 4.3, 5.5, 5.9 |
| 8 PRO TROPHY 3 | 5 > 3 > 4 > 1 > 2 | 67.07, 69.27, 63.80, 65.27, 58.40 | 24.8, 4.9, 6.1, 8.5 |
| 9 WORLD GP 1 | 5 > 4 > 3 > 2 > 1 | 41.93, 40.60, 39.40, 38.60, 35.80 | 15.2, 4.3, 5.7, 6.1 |
| 10 WORLD GP 2 | 5 > 3 > 4 > 1 > 2 | 54.93, 55.80, 52.93, 54.47, 51.80 | 7.4, 7.9, 0.9, 4.7 |
| 11 GRAND FINAL | 5 > 3 > 4 > 1 > 2 | 63.67, 66.00, 60.53, 61.87, 58.93 | 11.2, 8.5, 9.5, 14.3 |

Every re-designed field keeps 1.0 s or more between neighbours at the flag
(the smallest 2.7 s, STREET CUP 2; most 4–8 s); the gaps grow down the order
on eight of ten (STREET CUP 2 3.3 / 2.7 / 4.9; ROOKIE CUP 3 6.5 / 6.0 at the
back). The two `KEPT` fields do not, as in int8 (ROOKIE CUP 1 0.7 / 0.7;
WORLD GP 2 0.9).

*The target rows* (one whole race each, NTSC, the player from the back,
`field_sweep.py E --laps --car M --parts … [--hard] --frozen`; the frozen
builds `5a1e9590…` and, for the four fields that moved, `3c3a2ea3…`,
`7977a866…`, `767747fe…` — each event's bytes the final ROM's; the
ceiling car by its quickest bracket driver and by `late` where that
differs; passes are rival-on-rival):

NORMAL

| event | stock (sweep) | ceiling | reach | plus2 | late15 |
|---|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY) | 2nd, leader +5.9 (sweep; 1 passes) | won by 3.0 (late; 1 passes)<br>won by 3.3 (late3; 1 passes) |  |  |  |
| 1 ROOKIE CUP 2 (PINE RIDGE) | 2nd, leader +6.0 (sweep; 0 passes) | 2nd, leader +1.8 (late; 0 passes)<br>won by 1.6 (sweep; 2 passes) |  |  |  |
| 2 ROOKIE CUP 3 (SAKURA RING) | 2nd, leader +3.6 (sweep; 0 passes) | won, field not home (late; 0 passes) |  | won by 4.2 (late; 0 passes) | won, field not home ceiling (late15; 0 passes)<br>won, field not home plus2 (late15; 0 passes) |
| 3 STREET CUP 1 (NEON HARBOR) | 2nd, leader +33.5 (sweep; 0 passes) | won by 5.2 (late; 0 passes) | 2nd, leader +1.9 (late; 0 passes) |  |  |
| 4 STREET CUP 2 (RED MESA) | 2nd, leader +4.0 (sweep; 2 passes) | 2nd, leader +1.7 (late; 2 passes)<br>won, field not home (late3; 2 passes) |  |  |  |
| 5 STREET CUP 3 (GRAND CIRCUIT) | 2nd, leader +4.6 (sweep; 2 passes) | won by 3.8 (late; 2 passes)<br>won, field not home (sweep; 2 passes) |  |  |  |
| 6 PRO TROPHY 1 (SUNSET BAY) | 2nd, leader +4.5 (sweep; 6 passes) | won by 1.5 (late; 4 passes)<br>won by 2.3 (late3; 4 passes) |  |  |  |
| 7 PRO TROPHY 2 (SAKURA RING) | 2nd, leader +4.5 (sweep; 0 passes) | won by 4.8 (late; 0 passes) |  | 2nd, leader +0.5 (late; 0 passes) | won, field not home ceiling (late15; 0 passes)<br>won, a dead heat (the same tick) plus2 (late15; 0 passes) |
| 8 PRO TROPHY 3 (NEON HARBOR) | 2nd, leader +20.7 (sweep; 2 passes) | won by 3.0 (late; 2 passes) | 2nd, leader +1.3 (late; 2 passes) |  |  |
| 9 WORLD GP 1 (RED MESA) | 2nd, leader +1.4 (sweep; 0 passes) | won by 4.1 (late; 0 passes) |  |  |  |
| 10 WORLD GP 2 (PINE RIDGE) | 2nd, leader +0.8 (sweep; 2 passes) | 3rd, leader +1.4 (late; 2 passes)<br>won by 4.1 (sweep; 2 passes) |  |  |  |
| 11 GRAND FINAL (GRAND CIRCUIT) | 2nd, leader +1.4 (sweep; 2 passes) | 2nd, leader +1.2 (late; 2 passes)<br>won by 5.0 (sweep; 2 passes) |  |  |  |

HARD

| event | plausible | purse | stock (sweep) | plus2 |
|---|---|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY) | won by 5.0 (late3; 2 passes) | 2nd, leader +1.1 (late; 2 passes) | 4th, leader +7.9 (sweep; 2 passes) |  |
| 1 ROOKIE CUP 2 (PINE RIDGE) | won by 1.9 (sweep; 2 passes) | 3rd, leader +6.2 (sweep; 2 passes) | 4th, leader +10.3 (sweep; 4 passes) |  |
| 2 ROOKIE CUP 3 (SAKURA RING) | won, field not home (late; 0 passes) | 3rd, leader +10.1 (late; 0 passes) | 4th, leader +15.4 (sweep; 0 passes) | 2nd, leader +0.4 (late; 0 passes) |
| 3 STREET CUP 1 (NEON HARBOR) | won by 5.2 (late; 2 passes) |  | 4th, leader +13.7 (sweep; 2 passes) |  |
| 4 STREET CUP 2 (RED MESA) | won by 2.0 (late3; 1 passes) |  | 4th, leader +6.2 (sweep; 2 passes) |  |
| 5 STREET CUP 3 (GRAND CIRCUIT) | won by 2.0 (sweep; 2 passes) |  | 4th, leader +16.6 (sweep; 2 passes) |  |
| 6 PRO TROPHY 1 (SUNSET BAY) | won by 3.5 (late3; 4 passes) |  | 3rd, leader +1.8 (sweep; 2 passes) |  |
| 7 PRO TROPHY 2 (SAKURA RING) | won, field not home (late; 0 passes) |  | 5th, leader +10.9 (sweep; 1 passes) | won, field not home (late; 0 passes) |
| 8 PRO TROPHY 3 (NEON HARBOR) | won, field not home (late; 2 passes) |  | 4th, leader +14.4 (sweep; 2 passes) |  |
| 9 WORLD GP 1 (RED MESA) | won by 5.2 (late; 2 passes) |  | 4th, leader +8.4 (sweep; 2 passes) |  |
| 10 WORLD GP 2 (PINE RIDGE) | won by 2.7 (brake; 2 passes) |  | won, field not home (sweep; 2 passes) |  |
| 11 GRAND FINAL (GRAND CIRCUIT) | won by 5.2 (sweep; 0 passes) |  | 4th, leader +8.0 (sweep; 0 passes) |  |

Against the owner's targets:

| target | result |
|---|---|
| NORMAL: the class car at its ceiling wins | **12 of 12** by its quickest driver (1.6 s at ROOKIE CUP 2 … "field not home"); `late`, where it is not the quickest, is 2nd on ROOKIE CUP 2, STREET CUP 2, GRAND FINAL and 3rd on WORLD GP 2 (it runs wide in traffic: 3–9 % off the road) |
| NORMAL: the stock class car (sweep) 2nd | **12 of 12** (leader +0.8 … +33.5 s) |
| NEON HARBOR: no 1–2 part reach car wins | **both 2nd** (STREET CUP 1 +1.9 s, PRO TROPHY 3 +1.3 s) |
| HARD: the career (plausible) build wins | **12 of 12** (1.9 s at ROOKIE CUP 2 … "field not home") |
| HARD: the purse does not win the first three | **2nd, 3rd, 3rd** — on the podium all three (ROOKIE CUP 3's 4th, accepted, is now 3rd) |
| HARD: the stock car off the podium | 4th on nine, 5th on PRO TROPHY 2; **3rd on PRO TROPHY 1** (int7's KEPT field, as int8); **won WORLD GP 2** (the exception since phase 2: there the plausible build is slower than the stock AEGIR LM) |
| HARD GRAND FINAL: the best car at its ceiling wins | **won by 5.2 s** |
| int8's field rules: variety, the tail, the pair rule | every re-designed field (`test_every_field_is_the_designers_own`, `…strings_out…`, the pair rule's test: green); the `KEPT` four as int8 |
| the leaders | 21 of 24 int7's exactly; HARD ROOKIE CUP 1 / 2 a slower driver in the same car (forced by the career rule); HARD STREET CUP 1 the designer's window pick |
| (recorded) SAKURA RING's plus2 / late15 rows | ROOKIE CUP 3: plus2 won by 4.2 s, late15 with two parts won; PRO TROPHY 2: plus2 2nd +0.5 s, late15 with two parts a dead heat (the same tick, given the win) |

*The course records* (`rec_seeds.py --show`, generated by the build from
the designed fields): SUNSET BAY MAN 0'39"83, PINE RIDGE STA 0'52"33, NEON
HARBOR DEM 0'59"03, RED MESA VET 0'36"18, SAKURA RING DEM 0'38"20, GRAND
CIRCUIT MAN 0'59"55.

*Tests and gates (int10, step 4: the one full pass; at most four emulator
or pytest processes, race_rules alone, the ROM-rebuilding modules in a
second copy of the tree)* on the final ROM `767747fe…` (silent
`ff3be05f…`). Each module's summary line, verbatim:

```
test_forge_gt_round4: 4 failed, 36 passed in 5685.68s (1:34:45)
test_forge_gt_lines: 2 failed, 23 passed in 3462.30s (0:57:42)
test_forge_gt_split: 12 passed in 1005.53s (0:16:45)
test_forge_gt_laptimes: 12 passed in 1096.39s (0:18:16)
test_forge_gt_pause_menu: 8 passed in 747.82s (0:12:27)
test_forge_gt_tuning: 4 failed, 18 passed in 500.60s (0:08:20)
test_forge_gt_tuning_shop: 14 passed in 184.10s (0:03:04)
test_forge_gt_gearing: 1 failed, 11 passed in 185.61s (0:03:05)
test_forge_gt_dirt: 5 passed in 53.36s
test_forge_gt_rom0: 21 passed in 45.63s
test_forge_gt_engine_audio: 49 passed in 1992.71s (0:33:12)
test_fgt_capture_silent: 4 passed in 8.01s
test_forge_gt_audio: 1 failed, 6 passed in 199.83s (0:03:19)
test_forge_gt_intro: 19 passed in 153.22s (0:02:33)
test_forge_gt_frontend: 1 failed, 40 passed in 473.93s (0:07:53)
test_forge_gt_race_view: 26 passed in 520.24s (0:08:40)
test_forge_gt_region: 11 passed in 619.87s (0:10:19)
test_fgt_cars_convert: 16 passed in 5.81s
test_fgt_show_convert: 60 passed in 11.52s
test_fgt_sky_convert: 30 passed in 5.06s
test_fgt_ui_convert: 20 passed in 3.45s
test_fgt_tools: 1 failed, 20 passed in 476.84s (0:07:56)
test_fgt_tracks: 44 passed in 25.93s
test_forge_gt_race_rules: 1 failed, 21 passed in 1318.04s (0:21:58)
```

Fixed and re-run (only the failures), each test construction:

* `test_forge_gt_tuning` ×4 (the held-LEFT arc, the tyres, manual gears to
  the limiter, too high / too low a gear): sized to SAKURA RING's int7
  front straight, which int8 replaced (held LEFT on tarmac 46 / 39 / 30
  ticks, 40 asked; throttle-only 344 of 570). On the gearing branch alone
  (int7's floor) all four pass; they start from STREET CUP 1's grid now
  (`CORNER_EVENT`: 53 / 50 / 46, 600+): `4 passed`.
* `test_menu_text_stays_inside_its_panels` (also red on the gearing branch
  alone): the gearing's FINAL row sits under the car on the showroom floor
  (row 20, cols 2..14), like FITS; exempted on the tune shop's page: `1 passed`.
* `test_no_final_drive_is_quickest_on_every_circuit`: its 24 final-drive
  laps were in the laps file the re-measure replaced; re-measured on int10
  (and `test_each_stock_car_laps_as_it_did_before_int9` on the re-based
  before-laps): `2 passed`.
* `test_a_genuinely_quicker_rival_gets_by_within_two_laps[9-5]`: crawl 159
  > 150, every rival's longest at stations 323–331 on the dirt out of the
  Narrows (car 5, never held up, 116) — the dirt's 3/4 pull; dirt cells left
  out of the reading: `passed`.
* `test_a_car_that_cuts_the_line_is_found_again_and_one_that_skips_too_far_is_brought_back`:
  the rescue set the car down at waypoint 34, two before the 36 it was seen
  at — `fgtr_rescue_now` steps back while the waypoint is still ahead of
  the car along the line (up to FGT_RESCUE_BACK, 6), and on the gearing's
  rows the car had run further in its ten seconds; the test accepts the
  rule's step-back: `1 passed`.

**Left red, with the evidence** (none is a brief target; none was fixed by
changing the AI, the wall physics or a car's stats):

* `test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road`:
  PINE RIDGE, the HALCYON C at its ceiling 56.22 against the stock NOVALUX S
  55.22 — 1.8 %, under the 2 % margin (the gearing's record found 1.8–1.9 %
  too). Recorded, as asked; no target needs a stat change.
* `test_the_engine_note_rises_with_the_revs_the_hud_shows`: rev steps heard
  9..21 (span 12, 14 asked) — the same on the gearing branch alone (9..22):
  with a real gearbox the needle falls at each upshift and the low steps
  pass in first gear in fewer than the eight frames the reading needs. The
  gearing's, not the merge's.
* `test_a_rival_held_up_by_a_slower_one_gets_by` (GRAND FINAL, the "held"
  deal now holds three cars up and every one got by): car 2's longest crawl
  95 ticks against 90, at station 402 on its second lap, with no lifted
  tick in it — the slowest car's pull out of a slow corner (cars 3, 4, 5:
  75–83 at the same corners); int6 left the same assertion red at 93.
* round 4 `test_sakuras_lantern_step_cannot_be_cut[sparra+2]`: "no braking
  zone" — the quickest line that never brakes (aiming 2 ahead, 16 texels
  right) took 493 ticks with 10 wall ticks and none on the grass, against
  the best clean braked line's 496 (braked lines touching the wall 486).
  The owner's rule holds (no grass line beats the clean one; the gain is a
  wall slide, accepted); int8's braking-zone margin does not, on the
  gearing's pull.
* round 4 `test_sunset_bays_wide_straights_open_no_line_off_the_tarmac[harbour-gate]`:
  a held line aiming 3 ahead 24 texels right ran 84 ticks off the tarmac
  and took 275 — equal to the best clean line (275), not CUT_MARGIN slower.
  It does not beat the clean line (the owner's rule holds, by zero ticks);
  walling Harbour Gate at its kerb as Shell Corner is the next step (the
  floor has 4 tiles to spare).
* round 4 `test_a_player_on_pole_or_mid_grid_does_not_break_the_start[0-1-False-False]`:
  ROOKIE CUP 1 (int7's KEPT field), the player on pole: 25 rival ticks of
  contact with the player in 30 s (10 asked) — the rivals' launch on their
  own rows (the gearing) round a pole car; the AI is not changed.
* round 4 `test_a_nailed_start_pulls_away_from_the_cars_beside[9]`: WORLD GP
  1's re-designed field — rival 4 (the MERIDIAN GT t1) is level with a plain
  start at one second (0 texels; "stays ahead" asks < 0).

Gates on the final tree: rom0-check (with `FGT_ROM0_ALSO` the silent ROM:
39,023 B of code identical; ROM0 1,517 B free, FARCODE 24,932 B free),
cleanroom, width-check, tick-check, time-check, map-check — each exit 0.

In-game screenshots, every one driven (no teleport), each with the Mode 7
floor checked against the world file (0 mismatched):
`<resume>/int10_shots/` — SUNSET BAY's wide straights and Shell Corner's
wall, RED MESA's dirt and chevrons (every int9wd view under its own name),
SAKURA RING's Lantern Step, NEON HARBOR's split, the pause menu, ROOKIE
CUP 2's field strung out and its result.

**int11: the int10 audit-1 remediation** (`claude/fgt-int11`, from the
audit's branch at `0a240dad`; ROM md5s in the last commit message). The
audit: `docs/audit/forge_gt-int10-audit-1.md`. Every shortcut probe below
drives the player's car from ONE restored state (round 4's `Runs`
plumbing: work RAM written back before each run, the car on W0 at its top
speed, the rivals parked) and counts, per tick, the car's surface, the
race's wall event AND the floor under the car (`fgt_drive.Track.surface`,
which sees painted run-off). Each probe is a grid and then a LOCAL
REFINEMENT of each class until it stops moving (coordinate descent from
the class's best: aim ±1 waypoint, offset ±2 / ±4 texels, brake point ±1
waypoint, target ±0.01 / ±0.02 of VMAX; classes clean, clean-or-wall-slide,
off the road). Tools and every result file: `<resume>/int11_tools/`
(`probe2.py`, `summ.py`, `cut/*.json`).

*A1-2 (HIGH), SUNSET BAY's Harbour Gate.* Walled right behind its kerb as
Shell Corner, 180 texels either side, on its INSIDE only (`pockets`
`(0, 0, "kerb", 180.0, "inside")`; `scene_core.Fields` takes the fifth
element). The floor decided the shape: both sides at 200 took SUNSET BAY
to 277 tiles, the inside at 200 to 258, the inside at 180 to 256 with
nothing approximated. Re-rendered (Blender 4.2.3), `tracks_convert
--check` OK, the lines re-baked byte-identical.

| Harbour Gate (MERIDIAN GT ceiling, PRO TROPHY 1) | best clean | quickest line with grass under it |
|---|---|---|
| int10, the suite | 275 | 275 (84 ticks off: a tie) |
| int10, the audit's probe | 267 | 264 (31 ticks, the inside at the entry) |
| int10, int11's probe | 258 | 255 (6 ticks, the inside at the apex) |
| int11 (walled), converged probe (372 runs) | **253** (aim 4, 16 out, braked to 0.78 from W0 + 11) | **255** (1 tick, the exit's outside) |
| int11, the suite (widened) | **253** | 255; 257 with 31 ticks on the exit's outside |

The inside grass lines are wall contacts now; no grass line beats the
clean one. The suite's braked search is widened to the audit's resolution
and past it (aim 3–4 at −8..+8 texels from W0 + 5/6 to 0.78–0.88; the wide
entry, aim 3–4 at −24..−16 from W0 + 8..11 to 0.76–0.80): without the
wide entry its clean reference read 267 and a line with one grass tick at
the exit (265) "beat" it. **Left red:** int6's stricter CUT_MARGIN — a line
run wide onto the exit's outside grass for 31 ticks takes 257, 4 over the
best clean line, not 15. Walling the exit's outside as well was tried (256
tiles, from 40 to 180 texels past the arc): the clean line fell to 250, and
a line wide on the ENTRY's outside grass (17 ticks) took 255, 5 over it —
the same red one corner earlier. Only both sides walled the whole way would
hold the margin (277 tiles); not shipped. The owner's rule holds.

SUNSET BAY's solo laps, re-measured on the final ROM (`7e34af7f…`): all
52 measured since the gearing (every lap the rules read, and the rest on
the circuit) are the int10 laps to the hundredth — no lap moved, so
ROOKIE CUP 1's and PRO TROPHY 1's target rows stand as raced at int10
(`solo_laps.json` carries the new ROM's md5 for the circuit). Shell
Corner's widened test: best clean 214, its wall slide 200 — passed.

*A1-13, PINE RIDGE's S-bend (control points 9–10, AEGIR LM ceiling, WORLD
GP 2).* Two independent probes (a 104-run and a 120-run grid round the
audit's lines, each refined to a stop) converge on the same pair: **best
clean 230** (aim 3, on the line, braked to 0.46 from W0 + 9), the quickest
line with grass under it **231** (1 tick at waypoint 156). The audit's 236
grass line is 6 ticks slower than the converged clean line: no wall, no
test needed; recorded here.

*A1-6, painted run-off.* (a) `Runs._drive` (round 4; the split test reuses
it) reads the floor under the car as well as `CAR_SURF`: a paint tick
counts as off the tarmac. (b) The survey:

| circuit | surface-6 cells | where | lines over it vs the best line off it | verdict |
|---|---|---|---|---|
| SUNSET BAY, PINE RIDGE, RED MESA, SAKURA RING | 0 | — | — | nothing to cut |
| GRAND CIRCUIT | 812 | the pit lane's apron, behind its pit wall, reachable only across 3+ cells of grass | 12 lines aimed 40..64 texels right down the start straight: none touched it, every one 212+ ticks slower (928+ grass ticks) | not usable |
| NEON HARBOR | 2,725 | the pavement: a one-cell strip between the road's edge and the walls, everywhere (depth 1 from the road) | Pier Head 172 vs 184, Customs House 182 vs 190 (no clean line exists: the AEGIR LM at its ceiling touches a wall in every line; the reference is the best line off the paint); Signal Tower 372 vs 387 / 367 vs 421 (the audit) | **cuts pay, every corner probed** |

(c) The smallest change, from data. Grass's drag in the floor data was
tried first (one material pair's surface flag): it still paid — Pier Head
170 (10 ticks on the pavement) vs 185, Customs House 185 vs 192 — a few
ticks of grass drag (5/256 a tick above its cap) cost nothing. As WALL —
the construction of every walled corner: nothing between the road and the
wall — NEON HARBOR's floor has road, kerb, wall and the start line only, so
every line through every corner is clean or a wall slide (accepted):
Pier Head's quickest line 175, Customs House 189, the next corner 179, all
wall slides. One surface flag (`scene_themes.py` `pave`, `pave_l`): no
tile, no pixel, no line moved (196 tiles; the lines re-bake byte-identical).
Wall physics untouched. (d) No rival line or lane comes within 6 texels of
a surface-6 cell on any circuit (`lines_paint.py`: every line and lane as
the kernel interpolates it, every 1/16 station, centre and ±6 texels), and
the bake with paint read as off the road is byte-identical — the rivals'
laps cannot move. NEON HARBOR's solo laps, re-measured on the final ROM:
39 of the 53 since the gearing moved, by 0.08 s at most (0.1 %; a bracket
driver's line that brushed the pavement now brushes a wall), written to
`solo_laps.json`. The target rows raced again on the final ROM (round 4's
`test_no_car_a_new_career_brings_wins_on_neon_harbor`): STREET CUP 1's
reach build 2nd, the leader +1.85 s; PRO TROPHY 3's NOVALUX S +
INTERCOOLER, RACE COMPOUND 2nd, +1.33 (int10: +1.3) — decision 3 holds.

What the wall moved: two tests that time lines riding NEON's walls.
**The Dog-Leg** (`test_the_dog_leg_cannot_be_taken_flat_out`, STREET CUP
1's HALCYON C stock): int10 flat out 596 against braked 563 (its best
braked lines ran over the pavement); on the int11 floor its braked grid
read 620 (riding the wall) against flat out 626 — red. A converged probe
(151 runs) found the clean braked line its grid missed: from W0 + 11 to
0.68 of the top speed, 533 (held to W1 as the test holds it, 563). The
test now includes those lines: flat out 626 against braked 563, a
braking zone by 63 ticks — passed (`1 passed … in 320.23s`). **Left red:
the split's mirror runs** (`test_neither_branch_is_quicker_for_any_car[0, 5, 7]`): each
branch's BEST run still matches the other's within 3 ticks (the owner's
"neither branch is a shortcut" holds), but single braked runs that ride
the walls now differ by 4–17 ticks between the two branches (wall ticks 46
against 34): the walls' lattice is not mirror-exact where the pavement was.
Both read the walls at the road's edge, which the owner's decision 1
accepts; reverting the pavement to paint would bring them back and the cut
with them.

*A1-1, the crawl measure* (`tests/fgt_lines_cases.py`): a crawl tick now
needs a car in the 8-station window ahead; the dirt exclusion is gone.
GRAND FINAL's swap: longest crawls {1: 6, 2: 1, 3: 0, 4: 0, 5: 0} (car 2
was 95) — the red resolves on its merits; ROOKIE CUP 2's give-way 10;
WORLD GP 1 and STREET CUP 3 genuinely-quicker passed.

*The test-construction reds.*

* ROOKIE CUP 1 from pole: the contact count takes only contacts a rival
  makes (the rival level with the player's car or behind it along its
  heading). 0 (and 25 ticks of the sweep's script running into the leader
  ahead of it); all seven start cases pass.
* WORLD GP 1's nailed start: the premise is now "a plain start is not
  already clear of rival 4" (a car's length, 2 × FGT_CAR_RADIUS), every
  assertion reported before the test fails. [0]: plain −7, rocket +24 at
  1 s, +64 at 2 s; [9]: plain 0, rocket +32, +52 — both pass.
* The engine note: flat out and steered from STREET CUP 1's grid until the
  car first leaves the tarmac or touches a wall (538 frames, NEON
  HARBOR's start straight). **Left red, reported, not loosened**: the rev
  steps heard for 8 frames or more are 15..22 (span 7); the same run on the
  build without the gearing (`689e90ce`) hears 12..21 (span 9) — genuinely
  narrower at the bottom, where a real gearbox runs the needle through the
  low steps in first gear in 1–3 frames each. Both are under the 14 the
  test asks; the old run met it only on the grass. The pitch range heard is
  wider (977..3632 against 977..3412; `probe_note2.py`).
* Manual gears: from STREET CUP 1's grid every run keeps the tarmac for the
  whole 420 ticks (int10 accepted 240 on SAKURA RING) — passed; the old
  window holds on the gearing model.

*Tests and gates (int11; targeted, at most four emulator / pytest
processes, the worktree's own pytest config)* on the final ROM `7e34af7f…`
(silent `51a178a1…`; the Harbour Gate run on `11993afb…`, an
intermediate build whose SUNSET BAY bytes are the final's). Summary lines, verbatim:

```
round4 -k "wide_straights and harbour":  1 failed, 39 deselected in 1824.32s (0:30:24)   (CUT_MARGIN, above)
round4 -k "wide_straights and shell":    1 passed, 39 deselected in 1247.34s (0:20:47)
round4 -k "pole_or_mid_grid or nailed or dog_leg or neon_harbor":
                                         1 failed, 11 passed, 28 deselected in 922.01s (0:15:22)   (the Dog-Leg, before its fix)
round4 -k dog_leg (fixed):               1 passed, 39 deselected in 320.23s (0:05:20)
round4 -k "bus_stop or narrows":         2 passed, 38 deselected in 1145.96s (0:19:05)
round4 -k lantern:                       1 failed, 1 passed, 38 deselected in 753.74s (0:12:33)   ([sparra+2]: int8's braking-zone premise, 493 / 496 as int10; accepted)
lines (the swap / give-way / genuinely quicker [9-5], [5-3]):
                                         4 passed, 21 deselected in 939.61s (0:15:39)
test_forge_gt_split:                     3 failed, 9 passed in 944.69s (0:15:44)   (mirror runs on the walls, above)
tuning + gearing (arc, tyres, limiter, labours, manual gears):
                                         7 passed, 27 deselected in 190.80s (0:03:10)
test_forge_gt_audio + test_fgt_tracks:   1 failed, 50 passed in 208.36s (0:03:28)   (the engine note, above)
test_fgt_tools:                          1 failed, 20 passed in 407.13s (0:06:47)   (PINE RIDGE overlap 1.8 %, accepted)
test_forge_gt_race_rules (alone):        22 passed in 1324.20s (0:22:04)
```

laptimes not run: the seeded course records (`build/fgt/fgt_records.inc`)
are byte-identical to int10's. Gates on the final tree, each exit 0:
`rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` (ROM0 1,517 B free,
FARCODE 24,932 B free, `39023 B of code identical`, the profiling build
ok), `cleanroom`, `width-check` (0 findings), `tick-check`, `time-check`,
`map-check` (0 NEW). Driven screenshots, the floor checked against the
world every 15 frames (437 checks, 0 mismatched): `<resume>/int11_shots/`
— Harbour Gate's way in, apex and exit (the wall behind the inside kerb),
NEON's Signal Tower in and out, the Dog-Leg, Pier Head.

*Found on the way, not fixed (out of int11's scope):*
* **GRAND CIRCUIT's East Hairpin (6–7): a grass cut beats the converged
  clean line, 240 against 244** (AEGIR LM ceiling, GRAND FINAL; 25 ticks on
  the inside grass at waypoints 111–113; 130 runs, the clean search refined
  six rounds from 279 to 244). The West Hairpin (9–10) ties: 224 = 224 (one
  grass tick). No test covers either. The same remedy as SUNSET BAY (the
  inside behind the kerb) would close it; GRAND CIRCUIT has 46 tiles spare.
* **GRAND CIRCUIT's surface patches are not counted as grass anywhere.**
  `tracks_report.json` lists 383 patch cells (tile ids 203–209); the
  converter's `TILES_USED` is 210, so `lines_bake.floor_map`'s "patch tiles
  as the grass they were drawn as" (`mp >= used`) marks none of them, and
  no probe sees them (they read road). A line over them is a cut no
  `CAR_SURF`- or floor-reading probe can see — the paint problem again, on
  another surface. (HANDOFF §4 item 4 already asks whether to keep them.)

**int12: GRAND CIRCUIT's patches and hairpins; the split's mirror test**
(`claude/fgt-int12`, from int11 `25f19d8b`; ROM md5s in the last commit
message). Tools and every result file: `<resume>/int12_tools/` (`probe2.py`
— int11's, now reading the patch tiles from `PATCH_FIRST` and repeating the
three classes' descents until a whole pass moves none of them; `summ.py`;
`cut/*.json`; `patch_lines.py`, `patch_race.py`; `laps/`; `rows/`).

*1. The surface patches.* GRAND CIRCUIT's 383 patch cells (ids 203–209,
the grass within 3 tiles of the road beside the East and West Hairpins'
exits) were drawn as grass and driven as road, and nothing saw them:
`TILES_USED` (210) counts the patch copies, so `lines_bake.floor_map`'s
`mp >= TILES_USED`, the lines test's `Floor` and int11's probe all marked
none. Evidence, on int11's build (`7e34af7f…`):

| question | answer |
|---|---|
| any rival line or lane over a patch cell? (`patch_lines.py`: every line and lane as the kernel draws it, every 1/16 station, centre and ±6 texels) | **none** (0 samples on any of the five) |
| the bake with the patches read as grass | offsets byte-identical (the room moves 0.19 texel, no byte) |
| any rival on a patch in a whole race? (`patch_race.py`, field_sweep's driver; STREET CUP 3 and GRAND FINAL, NORMAL and HARD) | **0 ticks** for all five rivals in all four races |
| the player's lines | field_sweep's `sweep` 375–418 ticks a race over them (waypoints 116–120 and 167–171); the West Hairpin's converged "clean" line (224) **17**; the East's grass cut (240) 19 more |

The patches were made for rivals that ran wide before they followed baked
lines; none needs them now, and they were a road only the player's lines
used. Removed (`surface_patches.PATCHES` empty; the mechanism stays):
grass that looks like grass drives as grass. The converter writes
`FGT_TRACKn_PATCH_FIRST` (the first patch id; = TILES_USED with none);
`floor_map`, the lines test's `Floor`, `fgt_drive.Track.drawn` (round 4's
`Runs` counts a tick there as off the tarmac) and the probe read it;
`test_grid_and_meta` holds the mask to the converter's patch-cell count (the
patches put back in memory: 311 cells; int11's rule read 0). The lines
re-bake byte-identical; only GRAND CIRCUIT's floor surface bytes moved.

*2. The hairpins* (the AEGIR LM at its ceiling, GRAND FINAL; every run from
one state; a grid and a local refinement of each class until a whole pass
moves none):

| hairpin, floor | runs | best clean | quickest line with grass under it | verdict |
|---|---|---|---|---|
| East (6–7), int11 (patches unseen) | 130 | 244 | 240 (25 grass + 19 patch ticks, the inside at 111–113) | grass beats by 4 |
| West (9–10), int11 (patches unseen) | 139 | "224" — over 17 patch ticks: not clean | 224 | no clean line found |
| East, patches gone | 184 | 244 (aim 2, 16 out, braked to 0.46 from W0 + 8) | **242** (24 ticks, the inside at the apex, 111–113) | **grass beats by 2** |
| West, patches gone | 184 + 62 | 227 (aim 3, 24 right, braked to 0.44 from W0 + 8) | **225** (18 ticks, run wide onto the EXIT's OUTSIDE, 168–170) | **grass beats by 2** |
| East, walled behind the kerb on its inside (shipped) | 149 + 52 | **244** | 254 (15 ticks wide on the exit's outside, 117–118); the old cut a wall contact (639) | ok by 10 |
| West, walled on its inside only | 48+ | 227 | 225 (the exit's outside, as before) | grass beats by 2 — the cut was on the outside |
| West, walled behind the kerb on both sides (shipped) | 140 | **227** | none (no line in the grid leaves the tarmac); a wall slide 225 (accepted) | ok |

East: `pockets (6, 7, "kerb", 180.0, "inside")` (Harbour Gate's
construction; `scene_core.Fields` now takes an "inside" pocket over a run
of corners that turn the same way — a hairpin's two arcs). West: `(9, 10,
"kerb", 180.0)`, both sides (RED MESA's Narrows' construction; its outside
sand run-off is now stands behind the wall). Re-rendered (Blender 4.2.3),
`tracks_convert --check` OK; GRAND CIRCUIT 212 floor tiles (203 after the
patches went; 256 the limit); the lines re-bake byte-identical. Wall
physics untouched; no rival AI change. Round 4:
`test_grand_circuits_hairpins_cannot_be_cut[east-hairpin, west-hairpin]`
(`no_shortcut` over each hairpin's coarse grid, the converged
neighbourhoods, the drivers and the held lines).

*3. GRAND CIRCUIT's laps moved.* All 54 recorded solo laps re-measured on
the final floor (`e375d473…`, the fields' bytes aside; the 46 keyed since
the gearing written to `solo_laps.json`; the walls do not move them: two
laps measured on the floor without walls are the walled floor's to the
hundredth). Field_sweep's `sweep` and `brake` drivers ran over the patches
and now run on the grass (+1.1 … +3.4 s a lap); `late` and `late3` gain
1.1–1.7 s (the West's outside wall holds a wide exit on the road). The
best of the bracket, the figure the fields are designed against:

| build (levels@model) | int11 best | int12 best |
|---|---|---|
| AEGIR LM ceiling 12/11/13/12/11@7.0 (GRAND FINAL ceiling / HARD plausible) | 57.95 (sweep) | 58.88 (late) |
| AEGIR LM stock 11/10/12/11/10@7.0 (GRAND FINAL stock) | 59.33 (brake; sweep 59.87) | 60.83 (late; sweep 61.58) |
| GLACIER X4 stock 6/4/7/6/6@4.0 (STREET CUP 3 stock) | 72.90 (sweep) | 72.73 (late; sweep 74.85) |
| GLACIER X4 ceiling 10/7/9/10/10@4.1 | 65.52 (sweep) | 65.67 (late) |
| BISON V8 plausible 8/8/8/7/6@3.0 (HARD STREET CUP 3) | 66.37 (sweep) | 66.20 (late) |

The target rows (one whole race each, NTSC, the player from the back,
`field_sweep.py E --laps --driver D --car M --parts … [--hard] --frozen`;
`<resume>/int12_tools/rows/`). First on int11's fields over the final floor
(`e375d473…`):

| row | result | target |
|---|---|---|
| NORMAL STREET CUP 3 stock (sweep) | 2nd, leader +6.8 | holds |
| NORMAL GRAND FINAL stock (sweep) | **3rd**, leader +3.7 (car 3 ahead by 1.4) | **broken** |
| HARD GRAND FINAL plausible (AEGIR LM ceiling, late) | **3rd**, leader +5.5 | **broken** |

So the GRAND FINAL was re-designed (`field_design.py --design --only 11
--write`: NORMAL; its leader the window's pick, NOVALUX S t3 DEMON 59.73,
MANIAC's 58.95 having left the window 59.66..59.77). HARD GRAND FINAL is a
KEPT field (int7's): its leader keeps its car and tune with a slower
driver, NOVALUX S t2 DEMON (60.00, inside the window 59.56..60.34), the way
int10 changed HARD ROOKIE CUP 1 and 2 (`LEADER_CHANGES`); its
`RULE_EXCEPTIONS` entry (pole over the window) is no longer needed.
STREET CUP 3's targets hold and its fields stay as they were — the brief
re-designs only where a target breaks — so `field_design --design` now
gives a different STREET CUP 3 field than the catalogue (the tail is
placed against the stock car's sweep lap, which moved): see the tests.

On the final ROM (`186ea25f…`):

NORMAL

| event | stock (sweep) | ceiling |
|---|---|---|
| 5 STREET CUP 3 | 2nd, leader +6.8 (on `e375d473…`: event 5's bytes the final's) | won, field not home (late) |
| 11 GRAND FINAL | 2nd, leader +1.8 | won by 0.55 (late) |

HARD

| event | plausible | stock (sweep) |
|---|---|---|
| 5 STREET CUP 3 | won by 2.6 (BISON V8 + six parts, late) | 4th, leader +22.1 |
| 11 GRAND FINAL | won by 2.9 (AEGIR LM ceiling, **sweep**); **3rd, leader +1.7 (late)** | 4th, leader +11.2 |

HARD GRAND FINAL's plausible build wins with `sweep` (int10's winning
driver there) but not with `late`, now its quickest solo driver (58.88
against sweep's 59.88): `late` loses 2–3 s a lap passing three cars that
lap 59.7–60.1 (laps 61.3 and 61.6 in traffic, 58.9 clear). Round 4's
`test_hard_is_won_with_upgrades` races the solo-quickest driver — see the
tests. Course records: GRAND CIRCUIT's seed follows the field (`rec_seeds`
at the build): DEM 3620 ticks (HARD GRAND FINAL's car 4, NOVALUX S t3
DEMON, 59.73 s + 1 %; the quickest designed lap now that MANIAC left),
was MAN 3573; every other circuit's seed byte-identical.

*4. The split's mirror test* (`test_neither_branch_is_quicker_for_any_car`):
every run clean (a wall slide accepted), each branch's best within NOISE
of the other's, every mirror pair where neither run touches a wall within
NOISE (at least three such pairs) and the quickest wall-free run on each
branch within NOISE. On int12's first build (NEON HARBOR's bytes are
int11's and the final's): `12 passed in 940.54s (0:15:40)`; wall-free pairs
PICO 13 6 (best 588/589), MERIDIAN GT 7 (447/448), AEGIR LM 6 (398/399);
the wall-riding pairs 4–18 ticks apart (739/722 with 46/34 wall ticks).

*Tests and gates (int12; targeted, at most four emulator / pytest
processes, race_rules alone, the worktree's own pytest config)* on the
final ROM `186ea25f…` (silent `6f2c9442…`; the split on `920f5b9d…`, whose
NEON HARBOR bytes are the final's). Summary lines, verbatim:

```
round4 -k hairpins:                      2 passed, 40 deselected in 2352.60s (0:39:12)
round4 -k hard_is_won:                   1 failed, 1 passed, 40 deselected in 458.52s (0:07:38)   ([11]: late 3rd, above)
test_forge_gt_split:                     12 passed in 940.54s (0:15:40)
test_fgt_tracks:                         44 passed in 24.70s
test_fgt_tools:                          3 failed, 18 passed in 408.68s (0:06:48)
test_fgt_tools (after the stale GRAND FINAL exception went):
                                         2 failed, 1 passed, 18 deselected in 340.04s (0:05:40)   (STREET CUP 3 not re-designed; PINE RIDGE overlap 1.8 %, accepted)
lines -k "tarmac_with_a_margin or held_up_by_a_slower or (only_a_quicker and 11)":
                                         1 failed, 2 passed, 22 deselected in 560.38s (0:09:20)   ([11-4]: rival 4 lifted 527 ticks, below)
test_forge_gt_laptimes:                  12 passed in 910.49s (0:15:10)
test_forge_gt_race_rules (alone):        22 passed in 1267.57s (0:21:07)
```

Hairpins (the test's own runs): East best clean 244 (braked to 0.46 from
W0 + 8, aiming 2, 20 texels out), no line off the tarmac quicker, wall-slide
gain −11; West best clean 227 (0.44 from W0 + 8, aiming 3, 24 right),
wall-slide gain 0. Gates on the final tree, each exit 0: `rom0-check
FGT_ROM0_ALSO=build/forge_gt_silent.sfc` (ROM0 1,517 B free, FARCODE
24,932 B free, `39023 B of code identical`, the profiling build ok),
`cleanroom`, `width-check` (0 findings), `tick-check`, `time-check`,
`map-check` (0 NEW). Driven screenshots (GRAND FINAL, the AEGIR LM, sweep),
the floor checked against the world every 15 frames (158 checks, 0
mismatched): `<resume>/int12_shots/` — each hairpin's way in, apex, exit and
its old patch area (`east_patch`: the driver on the grass there, surface
2), and `gc_east_patch.png` / `gc_west_patch.png` (int11's patch cells
over the render and the floor).

*Left red, and why:*
* `test_every_field_is_the_designers_own`: STREET CUP 3 NORMAL and HARD —
  its targets hold, so its fields were not re-designed (the brief);
  `field_design --design --only 5 [--hard] --write` and four races settle it.
* `test_hard_is_won_with_upgrades[11]`: the solo-quickest driver (`late`)
  finishes 3rd; `sweep` wins by 2.9 s (above).
* `test_only_a_quicker_rival_asks_to_be_let_by_and_none_tries_again_and_again[11-4]`:
  rival 4 lifted for 527 ticks at 181.9 s (the limit 480) in the
  re-designed GRAND FINAL NORMAL field; rival AI untouched — the field
  composition is what changed. Not re-derived (time).
* The PINE RIDGE class overlap (1.8 %): carried, accepted.
* The East Hairpin's CUT_MARGIN: the probe's 254-tick wide line (15 ticks
  on the exit's outside grass, 10 over the best clean) is outside the
  test's grid; int6's margin would read it red, as at Harbour Gate.

**int13: HARD GRAND FINAL and STREET CUP 3, the fields** (`claude/fgt-int13`,
from int12 `bc0a14b4`; ROM md5s in the last commit message). Tools and every
result file: `<resume>/int13_tools/` (`try.py` — an event's rules, its field
and the designer's with KEPT lifted; `cands.py`, `tail.py` — the pole and
tail candidates; `rows/` — every race below). Every row: one whole race,
NTSC, the player from the back, `field_sweep.py E --laps --driver D --car M
--parts … [--hard] --frozen`. No lap, line, rival-AI, wall or car-stat byte
moved; only three fields did.

*1. HARD GRAND FINAL.* The best car at its ceiling (the AEGIR LM, levels
12/11/13/12/11 — also HARD's plausible build here, one row) laps 58.88 /
59.45 / 59.88 alone with `late` / `late3` / `sweep`; the stock car's
`sweep` lap is 61.58 (its best, `late`, 60.83). The pole window is
59.56..60.34. KEPT was lifted and the designer's varied tail field raced
(`frozen/c1`, `3f94f2e8…`):

| field | ceiling, late | ceiling, late3 | ceiling, sweep | stock, sweep |
|---|---|---|---|---|
| designer's: `[(5,2,2,30), (7,4,7,23), (7,1,4,25), (6,3,1,26), (6,2,6,29)]`, pole DEMON 60.00, cars 3/4 60.75 / 61.97 | won by 3.18 | **2nd, +0.15** (held behind the pole car from lap 3: 60.22 / 60.05 / 60.12 against its 60.17 / 60.15 / 60.18) | won by 1.22 (stuck behind it to the last lap, then 58.87) | 4th, 0.83 s off 3rd |
| **shipped (KEPT by hand)**: `[(5,2,2,30), (7,4,7,23), (5,3,4,29), (7,0,1,26), (6,2,6,28)]`, pole NOVALUX S t2 **STORM 60.80**, cars 3/4 60.90 / 61.25 | **won by 5.20** | **won, the field not home** (pole car 4 laps in, on 60.8: ~5.4 s) | **won, the field not home** (~4.3 s) | **4th**, 5.5 s off 3rd (+9.2 on the pole car) |

Why the designer cannot do it: the pole car has to be slow enough that the
`sweep` and `late3` drivers (racing at 59.4–60.0) get by it — against
60.00 both sat behind it — and the stock car (racing at ~61.8–62.0 with
`sweep`) has to finish behind cars 3 and 4. The tail rules put car 3 1.2 %
(SPACE) and car 4 2.0 % more (TAIL_GAP) behind the pole car: from a 60.00
pole car car 4 is at 61.97 and beat the stock car by only 0.83 s; from any
slower one it is behind it. So the owner's targets first (int7's way, the
reason in `KEPT[(11, True)]`): the int7 leader's car and tune with a slower
driver (`LEADER_CHANGES`, as int10 and int12), cars 3 and 4 0.2–0.7 %
behind it (short of TAIL_GAP — `test_every_field_strings_out` requires a
KEPT field to break the tail), cars 1 and 2 the designer's. Variety holds:
five (model, tune) pairs, four tunes, three models, five drivers, the
event's paints. The pole car is over the window (60.80 > 60.34):
`RULE_EXCEPTIONS[(11, True)]`. Raced with the stock car's best driver too
(`late`): **2nd, 2.65 s behind the pole car** (cars 3 and 4 1.4 / 0.9 s
behind it) — the pole car still beats the stock car, but the stock car with
`late` is on the podium; the owner's target row (the stock car, `sweep`)
holds. A field that put the stock car's `late` off the podium needs three
cars quicker than its ~61.3 race pace and slow enough for `sweep` to pass:
int7's field was that, and `late` finished 3rd in it.

*2. STREET CUP 3.* `field_design.py --design --only 5 --write`, and with
`--hard` (`frozen/c1`):

| row | result | target |
|---|---|---|
| NORMAL stock (sweep) | 2nd, leader +6.87 | holds |
| NORMAL ceiling (GLACIER X4 + nine parts, late) | won, the field not home | holds |
| HARD stock (sweep) | 4th, leader +20.75 | holds |
| HARD plausible (BISON V8 + six parts, late) | **2nd, leader +0.42** | **broken** |

NORMAL takes the designer's field (`[(0,3,0,25), (4,3,5,8), (2,2,2,12),
(3,0,7,18), (5,1,4,21)]`). HARD keeps int11's (`[(3,5,0,14), (2,1,5,28),
(6,0,2,19), (4,4,7,13), (5,2,4,10)]`, won by 2.6 s on int12's floor, int12's
rows): `KEPT[(5, True)]` with the reason, and `KEPT_BY_RACE` — a field kept
because the designer's own lost a raced target, which still keeps the tail
rules (the strings-out test holds it to them instead of requiring it to
break them).

*3. Course records.* Unmoved: GRAND CIRCUIT's seed is NORMAL GRAND FINAL's
pole car (NOVALUX S t3 DEMON, 59.73 s + 1 % = 3620 ticks, DEM), which no
field change touched; every circuit's seed byte-identical (`rec_seeds.py
--show`). The laptimes suite was not re-run.

On the final ROM (`f2b6b08a…`; the rows above on `frozen/c1` `3f94f2e8…`
(event 5 NORMAL, the final's bytes) and `frozen/c2` `10c15193…` (event 11
HARD, the final's bytes); HARD STREET CUP 3's bytes are int12's final's):

| event | NORMAL stock | NORMAL ceiling | HARD plausible | HARD stock |
|---|---|---|---|---|
| 5 STREET CUP 3 | 2nd, +6.87 | won | won by 2.6 (int12's row, same bytes) | 4th (int12: +22.1) |
| 11 GRAND FINAL | (int12's: 2nd, +1.8) | (int12's: won by 0.55) | won with late (5.20), late3, sweep | 4th (sweep); 2nd with late |

*Tests and gates (int13; targeted, at most four emulator / pytest
processes, race_rules alone, the worktree's own pytest config)* on the final
ROM `f2b6b08a…` (silent `337f2faf…`). Summary lines, verbatim:

```
test_fgt_tools:                          1 failed, 20 passed in 381.48s (0:06:21)   (the PINE RIDGE class overlap 1.8 %, carried and accepted)
round4 -k "hard_is_won or hard_is_not_won":
                                         5 passed, 37 deselected in 1042.62s (0:17:22)
lines -k let_by:                         1 failed, 1 passed, 23 deselected in 464.19s (0:07:44)   ([11-4]: rival 4 lifted 527 ticks at 181.9 s, as int12)
test_forge_gt_race_rules (alone):        22 passed in 1306.16s (0:21:46)
```

`test_every_field_is_the_designers_own`, `…_strings_out_behind_its_leader`,
`…_flat_out_pair…` and `…_keeps_the_owners_rules…` pass. Round 4's
`test_hard_is_won_with_upgrades[11]` races `late` (the solo-quickest): won
by 5.20 s on the final ROM, the c2 row to the hundredth. The let-by test's
[11-4] races the swap case on NORMAL's GRAND FINAL field, which int13 did not
change: the same 527-tick lift at 181.9 s (the limit 480), not re-derived.
The laptimes suite was not run: no seed moved. Gates on the final tree,
each exit 0: `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` (ROM0
1,517 B free, FARCODE 24,932 B free, `39023 B of code identical`, the
profiling build ok), `cleanroom`, `width-check` (0 findings), `tick-check`,
`time-check`, `map-check` (0 NEW).

*Left red, and why:*
* `test_the_lap_table_…_overlap_on_the_road`: the PINE RIDGE class overlap
  (1.8 %), carried and accepted.
* `let_by[11-4]`: NORMAL GRAND FINAL's field (int12's), untouched.
* Not a test, a row: HARD GRAND FINAL's stock car with `late` is 2nd
  (above); with `sweep`, the owner's target row, 4th.
* Not in scope, seen in int12's rows: NORMAL GRAND FINAL's ceiling car wins
  by 0.55 s with `late` (CEIL_WIN asks 1.5).

**int14: every corner swept; GRAND CIRCUIT walled; NORMAL GRAND FINAL's
field** (`claude/fgt-int14`, from the int13 audit-2's branch `578075d3`;
ROM md5s in the last commit message). The findings: the int13 audit-2's
A2-0 (GRAND CIRCUIT's chicane and Clubhouse cut flat out over the grass)
and A2-2 (`let_by[11-4]` red since int12's NORMAL GRAND FINAL field) and
its LOWs, and the int10 audit-1's A1-4, A1-9 and A1-10. Tools and every
result file: `<resume>/int14_tools/` (`p14.py` — the probe; `complexes.py`
— every window; `cut/*.json` — every run; `laps/`, `rows/`, `runs/`).

*1. The probe.* `p14.py`: round 4's `Runs` plumbing (work RAM restored
before each run, the rivals parked), the car put on W0 — on the straight
BEFORE the complex, never inside it — at the racing line's advised speed
there (the audit-2's lesson; never more than the top speed), timed to W1.
The line family is the audit-2's (`aprobe.py`: aim k waypoints ahead, an
entry offset until W0 + wa and an exit offset after it, a brake zone from
W0 + wb to a fraction of the top speed, released at W0 + wr) plus its
second brake zone (`a2zone*.py`) for complexes of several corners. Per
tick: off if `CAR_SURF` is 2..4 or the floor as drawn under the car is
grass, sand or paint; a wall tick if `EV_WALL`. A seed grid (with the
earlier probes' best lines as seeds), then a coordinate descent from the
best clean AND the best off-tarmac line (and from the best wall slide into
clean), repeated until one whole pass improves neither ("converged") or
the run cap. field_sweep's four drivers are timed through every window.
A clean line found after a wall is clean on the floor before it too (it
touches no wall, and the grass under every other line is unchanged), so
the before/after comparisons below use the better of the two clean figures.

*2. The sweep* (ticks W0 → W1; "clean" no off tick and no wall tick;
"off" the quickest line with a tick on grass, sand or paint, its off
ticks in brackets; the car: the AEGIR LM at its ceiling on GRAND CIRCUIT
— the GRAND FINAL — and the MERIDIAN GT at its ceiling on SUNSET BAY —
PRO TROPHY 1; the proven corners' rows are the earlier rounds' cars):

| circuit | complex (control points; W0, W1) | runs | best clean | quickest off-road | fix |
|---|---|---|---|---|---|
| GRAND CIRCUIT | chicane + Clubhouse (12-14; the audit-2's window, 178, 203) | 132 before (open), 144 after (converged) | 272 | **261** (59) before; none after | walled both sides (11-14) |
| GRAND CIRCUIT | Infield right + chicane + Clubhouse (11-14; 168, 203) | 170 / 224 | 444 | 454 (16) before; none after | (same pocket) |
| GRAND CIRCUIT | the Esses (2-4; 30, 69) | 97 / 248 (converged) | 437 | **434** (108: a line aiming 4 ahead, braked to 0.80, over all three insides) before; none after | walled both sides (2-4) |
| GRAND CIRCUIT | Lake right + Back Stretch right (15-16; 200, 228) | 383 (converged) / 141 (converged) | 306 | **304** (19) before; none after | walled both sides (15-16) |
| GRAND CIRCUIT | Paddock Bend (0; 246, 269) | 220 / 200 | 229 | **228** (8, the inside) before; 236 (13) after | walled inside (0) |
| GRAND CIRCUIT | Flat Right (5; 73, 97 / 73, 103) | 220 / 101 + 214 (converged) | 237 (W1 97); 286 (W1 103) | **233** (5, the inside apex) before; after: 235 (9) to W1 97 — wide on the EXIT's outside in the window's last waypoints — and 290 (23) timed to W1 103 | walled inside (5) |
| GRAND CIRCUIT | Turn One (1; 14, 34) | 321 (converged) | 203 | 203 (3) — a tie | none |
| GRAND CIRCUIT | Stadium left (8; 117, 135) | 220 (converged) | 188 | 188 (1) — a tie | none |
| GRAND CIRCUIT | East / West Hairpin (6-7, 9-10) | int12 / audit-2 | 240 / 235 | 245 / 443 | proven (int12) |
| SUNSET BAY | beach esses (5-6; 90, 120) | 220 (converged) | 309 | **294** (40: flat out aiming 4 ahead over v6's inside, 107-111, and the exit, 117-119) | **NOT FIXED** (time; SUNSET BAY's floor is at 256 tiles) |
| SUNSET BAY | Lighthouse hook (8-9; 131, 162) | 220 (the cap, not converged) | 319 | **316** (3) | **open: a grass line ahead by 3 so far** |
| SUNSET BAY | Harbour Gate (0), Shell Corner (4) | int11 / audit-2 | 248 / 219 | 253 / 239 | proven |
| PINE RIDGE | S-bend (9-10) | int11 / audit-2 | 226 | 230 | proven |
| NEON HARBOR | every corner | static | — | none possible (no grass, sand or paint cell on the floor since int11) | proven |
| RED MESA | the Narrows (4-5) | int6 / audit-2 | 218 | 301 | proven |
| SAKURA RING | bus-stop (7-10), Lantern Step (1-4) | int8 / audit-2 | 457 / 497 | 485 / 542 | proven |
| SUNSET BAY | Breakwater (1), Cliff Sweep (2), the bluff (3), esses 6-7, Palm Row (10) | — | — | — | **not probed** (time) |
| PINE RIDGE | Sawmill (0), Lakeside (1), the Ladder (2-7), ridge kink (8), return loop (11-12), Timber Drop (13), valley kink (14) | — | — | — | **not probed** |
| RED MESA | Sun Bowl (1), the Rim (2), Coyote (3), Dry Wash (6), Mesa esses (7-8, 0) | — | — | — | **not probed** |
| SAKURA RING | West Arc (5-6), East Arc (11-0) | — | — | — | **not probed** |

The windows of the probed and unprobed complexes alike are in
`complexes.py`; `queue.txt` lists the ones still to run.

*3. GRAND CIRCUIT's walls.* `track_defs` GRAND CIRCUIT `pockets`: the
Esses (2, 4), the Infield right to the Clubhouse (11, 14) and the Lake
and Back Stretch (15, 16) walled right behind the kerb on BOTH sides —
their cuts run across the insides of corners that turn both ways — and
Paddock Bend (0) and Flat Right (5) on the inside (the kerb's side and
the cut's), each 180 texels either side (the hairpins' construction).
The Infield right's own grass line (454) was 10 ticks over the best clean
line found later (444): its pocket starts at 11 only because the
chicane's approach was walled with it. Re-rendered (Blender 4.2.3),
`tracks_convert --check` OK, 252 floor tiles (the limit 256; inside-only
pockets cost no tile), the lines re-baked byte-identical
(`fgt_lines_st.bin` `a050b2f0…`, `fgt_lines_cell.bin` `8e61e3c2…`,
`fgt_lines.inc` `ee4bca2f…`). Wall physics and the rival AI untouched
(no engine byte). Round 4: `test_the_corners_int14_walled_cannot_be_cut`
— `no_shortcut` over each walled complex (gc-esses, gc-chicane-clubhouse,
gc-infield-to-clubhouse, gc-lake, gc-paddock, gc-flat-right): the coarse
flat grid, the converged neighbourhoods before and after the wall
(`pick_lines.py`: the post-wall probe's eight best clean and four best
wall-slide lines, the pre-wall probe's ten quickest cuts and six best
clean), the drivers and the held lines, every run entered at the advised
speed (`Runs.line`, `Runs(entry=)`, `advised_speed`).

*4. GRAND CIRCUIT's laps moved.* Unlike int12's, these walls move the
scripted drivers: their wide lines meet a wall. All 54 recorded solo laps
re-measured on the walled floor (`e3e6c357…`; the 46 keyed since the
gearing written to `solo_laps.json`); 24 moved by 0.05 s or more, e.g.
the stock AEGIR LM's `sweep` 61.58 → 62.15, its `late` 60.83 → 60.72,
the ceiling's `sweep` 59.88 → 59.40 and `late` 58.88 → 58.93, the
two-part reach car's `late` 59.05 → 58.97. STREET CUP 3's designer gives
the catalogue's field on both settings still (HARD KEPT); the GRAND FINAL
NORMAL design moved (below); HARD GRAND FINAL is KEPT.

*5. NORMAL GRAND FINAL (A2-2, and the 0.55 s margin).* START_COST and
REACH_COST for the GRAND FINAL re-measured from int12's rows on the int13
build: the ceiling car (`late`) won by 0.55 s against a 59.73 pole car
(6 × (59.73 − 58.88) − 0.55 = 4.55, was 3.2) and the reach car (`late`)
was 2nd by 0.25 (6 × (59.73 − 59.05) + 0.25 = 4.33, was 1.8). The window
moves to 59.94..60.11 (walled floor), its pick NOVALUX S t2 DEMON (60.00; int7's
own car and tune). Cars 1..4: the
lines suite's let-by test races the field reversed, and its result is not
in `lines_model`. Raced on six fields (the designer's picks and its next
bests, `field_design.design(..., veto=)`), five were turned down
(`field_design.py` int14 note: lifts of 499-671 ticks, a pass given up
three times) and one passed on both int14 floors —
`[(7, 2, 2, 13), (5, 3, 7, 19), (7, 1, 4, 17), (6, 3, 1, 5), (6, 2, 6, 29)]`,
the designer's own pick on the laps before the walls (swap gaps 5.13 /
1.31 / 1.98 / 0.97 %; the failed ones' in the note). But on the final
walled floor that field's pole car held the ceiling car (`late`) 2nd by
0.60 s from lap 3 — the walls took the line it had passed on (on the
first candidate floor, the Esses and chicane walled only, it won by 4.00).
Rule 1 first: the pole car becomes int7's car and tune with STORM (60.80,
HARD's own pole car), the ceiling car wins with every driver, and the
let-by test, raced again (and with NOVALUX S t1 DEMON, 60.83), lifts no
car over 4.7 s and gives no pass up twice running but leaves car 3 (64.77
alone) behind car 5 (65.92) at the flag — red. Shipped:
`[(7, 2, 2, 13), (5, 3, 7, 19), (7, 1, 4, 17), (6, 3, 1, 5), (6, 2, 6, 28)]`,
`KEPT[(11, False)]` and `KEPT_BY_RACE` (the tail rules kept: cars 3 > 4 >
1 > 2, 2.2 / 2.9 / 2.9 % a lap apart, `tail_check` empty), the pole car
over the window (`RULE_EXCEPTIONS[(11, False)]` in test_fgt_tools: the
reach car laps 0.04 s slower than the ceiling car on the walled floor, so
whatever lets one win lets the other). Course records: GRAND CIRCUIT's
seed is now HARD GRAND FINAL's pole car's (the same car, tune and driver),
STO 3685 ticks (60.80 s + 1 %), was DEM 3620.

The rows (one whole race each, NTSC, the player from the back,
`field_sweep.py 11 --laps --driver D --car 7 --parts … [--hard] --frozen`,
on the final ROM's bytes):

| event | row (build, driver) | on the walled floor, the final field | before (int13) |
|---|---|---|---|
| NORMAL GRAND FINAL | ceiling (AEGIR LM + QUALI MAP, VENTURI FLOOR, CARBON BRAKES), `late` | **won**, the field not home | won by 0.55 |
| | ceiling, `late3` | **won**, the field not home | — |
| | ceiling, `sweep` | **won**, the field not home | — |
| | stock, `sweep` | **2nd**, leader +1.47 | 2nd, +1.8 |
| | reach (+ QUALI MAP, VENTURI FLOOR), `late` | won, the field not home (REACH_WIN broken: RULE_EXCEPTIONS, rule 1 first) | 2nd, +0.25 |
| HARD GRAND FINAL (KEPT, int13's field) | plausible = ceiling, `late` / `late3` / `sweep` | **won** / **won** (the field not home) / **won by 5.00** | won (5.20) / won / won |
| | stock, `sweep` | **4th**, 0.55 off 3rd | 4th |
| | stock, `late` (A2-1) | **4th**, 2.08 off 3rd | 2nd |
| NORMAL STREET CUP 3 | stock, `sweep` / ceiling, `late` | **2nd**, +6.82 / **won**, the field not home | 2nd +6.87 / won |
| HARD STREET CUP 3 | plausible (BISON V8 + six parts), `late` / stock, `sweep` | **won by 2.37** / **4th** | won by 2.6 / 4th |

On the way (the same cars 1..4): with the window's pole car (DEMON,
60.00) the ceiling car won by 4.00 (`late`) and 2.12 (`sweep`) on the
first walled candidate (the Esses and the chicane only), was 2nd by 0.27
with `late3`; on the final walled floor it was 2nd by 0.60 with `late`,
held behind the pole car from lap 3 (laps 60.45 / 60.00 / 60.42 / 60.25
against its 60.05-60.17): the floor's new walls took the line it passed
on. A2-1 (HARD's stock car 2nd with `late`) resolves the same way, the
other way round: the stock car's `late` loses 2.8 s to cars 3 and 4 on
the walled floor and is 4th.

*6. The LOW items.*
* A1-4 (the engine note): the test now launches the car four times down
  NEON HARBOR's start straight — 70 frames of throttle, braked to rest —
  before the full-throttle run, and hears only throttle frames: the low steps
  the gearbox runs through in 2-6 frames each are heard 6-18 frames over
  the launches. The bin (8 frames), the span (14 steps) and the monotone
  and semitone rules are unchanged: steps 2..22 heard (span 20), the note
  rises a semitone a step — passed. The note was never narrower; one
  start could not hear its bottom.
* A1-9 (the rescue's step back): the test reads the car where the rescue
  found it (the tick before) and asserts the step-back rule's condition
  itself — every waypoint stepped over was ahead of the car along the
  line there, the one it stopped at was not, unless it stopped at the
  furthest back (FGT_RESCUE_BACK − 1).
* A1-10 (the shove separation): the note is in the test — `PUSH_LEAD` /
  `OFF_BACK` were measured on int8's field; on int10's and later fields
  the swap race leaves no rival off the road, so the test passes on its
  strict path.

*Tests and gates (int14; targeted, at most four emulator / pytest
processes, race_rules alone, the worktree's own pytest config)* on the
final ROM `465c5f2e…` (silent `1aaa9d37…`; the walled-corner runs on `e3e6c357…` / `ac746a18…`, whose GRAND CIRCUIT floor is the final's and whose fields the tests park). Summary lines, verbatim:

```
round4 -k "int14_walled and (esses or chicane or paddock)":
                                         3 passed, 44 deselected in 1483.60s (0:24:43)
round4 -k "int14_walled and (infield or lake)":
                                         2 passed, 45 deselected in 1023.00s (0:17:03)
round4 -k "int14_walled and flat":       1 failed, 47 deselected in 397.10s (0:06:37)   (CUT_MARGIN, below)
round4 -k "hard_is_won or hard_is_not_won":
                                         5 passed, 43 deselected in 1056.43s (0:17:36)
test_fgt_tracks:                         44 passed in 25.54s
test_fgt_tools:                          1 failed, 20 passed in 373.92s (0:06:13)   (the PINE RIDGE class overlap 1.8 %, accepted)
lines -k "let_by or tarmac":             1 failed, 2 passed, 22 deselected in 484.43s (0:08:04)   ([11-4], below)
test_forge_gt_race_rules (own process):  1 failed, 21 passed in 1341.07s (0:22:21)   (the new A1-9 check, on the wrong axis: fixed)
race_rules -k cuts_the_line (fixed):     1 passed, 21 deselected in 34.86s
test_forge_gt_race_rules (own process, again):
                                         22 passed in 1284.94s (0:21:24)
test_forge_gt_laptimes (seeds moved):    12 passed in 964.41s (0:16:04)
test_forge_gt_audio:                     7 passed in 189.66s (0:03:09)
```

Gates on the final tree, each exit 0: `rom0-check
FGT_ROM0_ALSO=build/forge_gt_silent.sfc` (ROM0 1,517 B free, FARCODE
24,932 B free, `39023 B of code identical`, the profiling build ok),
`cleanroom` (after one fix: a hyphenated phrase in the new
engine-note text read as a game's name across the hyphen), `width-check`
(0 findings), `tick-check`, `time-check`, `map-check` (0 NEW). Driven
screenshots (GRAND FINAL, the stock AEGIR LM, `late`, the first racing
lap), the floor checked against the world at each shot and every 15
frames (239 checks, 0 mismatched): `<resume>/int14_shots/` — the Esses'
way in, middle and exit, Flat Right's apex, the Infield right's exit, the
chicane and its exit, the Clubhouse, the Lake, the Back Stretch and
Paddock Bend's apex: a tyre wall right behind each new kerb, stands where
the chicane's sand was.

*Left red, and why:*
* `test_the_corners_int14_walled_cannot_be_cut[gc-flat-right]`: int6's
  CUT_MARGIN, not the owner's rule — a line 26 ticks wide on Flat Right's
  exit's outside grass takes 294 against the best clean 286 (8 over, not
  15); no line off the tarmac beats the clean one. Walling the exit's
  outside too would move the circuit's laps again (Harbour Gate's red,
  the same construction question).
* `let_by[11-4]`: the shipped GRAND FINAL field (rule 1 first) — car 3
  (64.77 alone) behind car 5 (65.92) at the flag; no let-by over 4.7 s and
  no pass given up twice running. The field that passes (with the 60.00
  pole car) put the ceiling car 2nd on the walled floor.
* `test_the_lap_table_…_overlap_on_the_road`: the PINE RIDGE class overlap
  (1.8 %), carried and accepted.
* Not a test, a row: NORMAL GRAND FINAL's reach car wins with the field not
  home (REACH_WIN 2.5 broken; RULE_EXCEPTIONS: it laps 0.04 s slower than
  the ceiling car on the walled floor).
* **Not fixed, found:** SUNSET BAY's beach esses (5-6), converged: 294 over
  the grass against the best clean 309 — the floor at 256 tiles and the
  laps / rows it would move did not fit the time; the Lighthouse hook
  (8-9), not converged at 220 runs, has a grass line at 316 against the
  best clean 319 so far. And the corners the table marks "not probed".

**rubber-band: the rubber band and the long tail** (`claude/fgt-rubberband`,
from int18 `7317338f`; ROM md5s in the last commit message). The owner:
"I'd like to adjust our balance to add some rubber-banding that's common
for this era so that one wrong move doesn't cost the race to where you're
driving dead for the next lap and a half. In this pass, I also want to
establish a longer tail to where the cars are bunched up at first but
drift apart as the race progresses." Tools and every result file:
`<resume>/rubberband_tools/` (`variant.py` — a frozen copy of a build
with other rows patched into its `fgt_stats` blob; `fs.sh` / `q.sh` —
`field_sweep.py` runs two at a time; `tail.py` — the tail; `results/`).

*1. The mechanism* (`fgt_lines.asm` fgtl_pace, `fgt_race.asm` fgtr_arm,
design §1.2 "The rubber band"). Was: a rival 8 waypoints or more ahead of
the player eased by 1/16 of its pace, 24 or more by 1/8; nothing on HARD,
on any MAX level or on NEON HARBOR. Now: a rival ahead of the player is
eased by its gap's band — bands of two waypoints (`RB_SHIFT` 1), laps
included (two laps or more ahead: the last band) — from one byte a band in
256ths of its pace (`gen_game_data.py RUBBER_BAND`, 16 bands a row, two
rows in the `fgt_stats` blob at `FGT_OFF_RB`; the race's row in
`US_RBTAB`), the last band held. Nobody behind is sped up and the player
is never boosted. The easing is `hi(pace) × e + (lo(pace) × e >> 8)`, two
byte multiplies, once a station a rival, as before (the station's pace is
worked out with the waypoint it had before the station: `fgtl_pace` runs
before `fgtl_wp`). The dead copy of the old catch-up in `fgtr_ai` (it
drives only the player's car, home, after its flag) is gone.

| difficulty | the row (256ths of the pace, bands of 2 waypoints from level) | in % |
|---|---|---|
| NORMAL | 0, 4, 12, 20, 28, 36, 44, then 48 held | 0, 1.6, 4.7, 7.8, 10.9, 14.1, 17.2, **18.75** from 14 waypoints |
| HARD | 0, 2, 5, 12, 18, 22, 26, 30, then 32 held | 0, 0.8, 2.0, 4.7, 7.0, 8.6, 10.2, 11.7, **12.5** from 16 waypoints |
| MAX .. MAX 9X | none (`US_NOCATCH` bit 1) | — |
| NEON HARBOR (all-out) | NORMAL: HARD's row; HARD and MAX: none (`US_NOCATCH` bit 0) | — |

The optional half of the brief — rivals far BEHIND gaining slightly — is
not used: none of the rows measured needed it (the field behind the
player is the slower cars by design, and the int8 tail wants them to drop
away), and a rival over its line's pace would corner over its baked speed.

*2. How it was tuned.* One scripted mistake (`field_sweep.py --mistake
150`: half-way round lap 1 the driver brakes the car to rest and sits 150
ticks, a spin; rivals behind go by), whole races, the player from the
back. The mistake costs 4.3 s on lap 1 (ROOKIE CUP 2: the ceiling car's
lap 1 72.10 against 67.78 clean). Every row below is one race:

| build (rows, 256ths) | NORMAL ROOKIE CUP 2: ceiling + mistake | HARD ROOKIE CUP 2: career build + mistake | the rows' other races |
|---|---|---|---|
| int18 (the old catch-up: 1/16 from 8 waypoints, 1/8 from 24; HARD none) | **2nd**, leader +0.97 (clean: won by 1.58) | — | — |
| rb1: 4-waypoint bands; N 0, 0, 8, 16, 24, 32, 40, 48; H 0, 0, 0, 8, 12, 16, 20, 24 | 2nd, +0.30 | 2nd, +0.55 | — |
| rb2: 4-waypoint bands; N 0, 12, 24, 32, 40, 48; H 0, 6, 12, 18, 24 | 2nd, +0.20 | won by 1.68 | — |
| rb3: 2-waypoint bands; N 0, 8, 16, 24, 32, 40, 48; H 0, 2, 4, 6, 9, 12, 15, 18, 21, 24 | **won by 2.08** | won by 0.13 | NORMAL: the stock car 2nd, +1.73; PRO TROPHY 1 ceiling + mistake won by 2.70, its stock car 2nd, +1.33. HARD purse: ROOKIE CUP 1 2nd, +2.28; CUP 2 2nd, +1.38; CUP 3 3rd |
| rb4: rb3, H 0, 4, 8, 12, 16, 18, 20, 22, 24 | — | won by 1.43 | **HARD ROOKIE CUP 1's purse 2nd by 0.05 s** |
| rb5: N 0, 4, 12, 20, 28, 36, 44, 48; H 0, 2, 5, 10, 14, 18, 21, 24 | won by 1.10 (clean: won by 0.27) | **2nd, +0.60** (clean: won by 2.57) | the test module's races (§4) |
| **final**: N as rb5; H 0, 2, 5, 12, 18, 22, 26, 30, 32 | (as rb5: NORMAL's row unchanged) | won by 1.38 (rb6) | §4 |

What decided it: the gap is in waypoints, and the circuits run 4.0 (PINE
RIDGE) to 5.6 (RED MESA) waypoints a second at the winning cars' pace, so
the old 8-waypoint dead zone is 1.4–2.0 s; a recovered car stalled there,
held off by raw pace alone (rb1, rb2: 0.2–0.3 s short on PINE RIDGE's
two laps). Two-waypoint bands (rb3) closed it. The near bands are held
under the deficit of the slower builds the target rows name: a slower car
settles at the first band whose easing reaches its deficit, so a first
band of 4/256 on HARD (rb4, 1.6 %) sat the purse — 1.5 % a lap slower
than HARD ROOKIE CUP 1's pole car — 0.05 s off the win; HARD's 2/256
(0.8 %) keeps it a band further back. NORMAL's first band was halved
from rb3's for the same reason (the stock car 0.8 % a lap slower than
the pole car in the designs). Past the first two bands HARD's row was
then raised (rb5 → final: 10, 14, 18, 21, 24 → 12, 18, 22, 26, 30, 32): with
rb5's the career build, after the mistake, spent lap 2 behind the two slow
cars that had gone by during it and was 2nd by 0.60 s. HARD stays the
milder row in every band (its cap 12.5 % against NORMAL's 18.75 %).

*3. NEON HARBOR, decided from data* (STREET CUP 1, NORMAL, the class car
at its ceiling — HALCYON C + nine parts, `late` — with the mistake; the
quickest one- or two-part car a new career brings, GLACIER X4 +
INTERCOOLER, CARBON PANELS, `late` (`allout_reach`), clean):

| NEON HARBOR rule | ceiling + mistake | reach car |
|---|---|---|
| exempt (as int18) | **2nd**, leader +0.12 | (int10: 2nd, +1.9) |
| NORMAL's row (rb3) | won by 4.18 | 2nd, leader +0.50 |
| HARD's row | **won by 3.15** | **2nd, leader +0.63** |
| (the stock car, sweep, NORMAL's row) | — | 2nd, leader +5.97 |

Exempt, one mistake cost the race — the owner's complaint, on the circuit
where it is most likely (no run-off: the walls). NORMAL's row brought the
reach car within half a second. HARD's row keeps both rules on these
races, and keeps the circuit the one where the field gives least: so on
an ALL-OUT circuit the rubber band is one level milder (HARD's row on
NORMAL, none on HARD).

*4. The target rows on the final build* (`5fcbeaeb…`), the test module's
own races (`tests/test_forge_gt_rubberband.py`) and two more purse races:

The build meant to win, clean and with the mistake (the mistake's own
cost: lap 1 on an empty road, the rivals parked, with and without it):

| event | build (driver) | clean | one mistake on lap 1 | its cost alone |
|---|---|---|---|---|
| NORMAL ROOKIE CUP 2 (PINE RIDGE, 2 laps) | PICO 13 at its ceiling (sweep) | won by 0.27 (int18: 1.58) | **won by 1.10** (int18: 2nd, +0.97) | +4.13 s |
| NORMAL PRO TROPHY 1 (SUNSET BAY, 4 laps) | MERIDIAN GT at its ceiling (late3) | won by 3.78 | **won by 2.67** | +4.00 s |
| HARD ROOKIE CUP 2 (PINE RIDGE, 2 laps) | SPARRA RS + seven parts, the career model's (sweep) | won by 2.82 | **won by 1.38** | +4.55 s |
| NORMAL STREET CUP 1 (NEON HARBOR, 3 laps; HARD's row there) | HALCYON C at its ceiling (late) | — | **won by 3.15** (exempt: 2nd, +0.12) | (+4.3 s, its lap 1 against the clean races') |

The clean ROOKIE CUP 2 win is narrower than int18's: the back markers
the ceiling car starts behind are ahead of it, so eased, and on PINE
RIDGE's narrow road it spends longer behind them (its lap 1 69.42 s
against int18's 67.78) while the pole car gets away; once by them the
pole car is the eased one. With the mistake the back markers go by
during the spin and are passed again at full pace.

The target rows, clean (no mistake):

| event | row | result |
|---|---|---|
| NORMAL ROOKIE CUP 2 | the stock PICO 13 (sweep) | **2nd**, leader +2.03 (int10: +6.0) |
| NORMAL PRO TROPHY 1 | the stock MERIDIAN GT (sweep) | **2nd**, leader +1.45 (int10: +4.5) |
| HARD ROOKIE CUP 1 / 2 / 3 | the starting purse's SPARRA RS + WIDE WHEELS (its quickest driver) | **3rd** (leader +1.40) / **2nd** (+1.03) / **3rd** (+1.20); HARD ROOKIE CUP 3's stock SPARRA RS 4th (round 4's test; int10: 2nd, 3rd, 3rd) |
| NEON HARBOR, STREET CUP 1 / PRO TROPHY 3 | the quickest reach car (round 4's test) | **2nd** both: the GLACIER X4 + 2, leader +0.62; the NOVALUX S + 2, leader +0.57 (int10: +1.9, +1.3) |

The leader pulls away from a player who stays behind, to where its
easing equals that player's deficit — about a second on these circuits —
and stays there: the rubber band holds a leader within reach, it does not
hand a slower car the win (the first band is never eased, so the last
second is the cars' own pace). The equilibrium is why the near bands are
small: a slower build that settles a band behind a leader is a pass away
from a win it has not earned (rb4's purse, 0.05 s).

*5. The tail* (`tail.py`, the final build; the player sat on the grid all
race — never home, so every rival is in the last band from the first
seconds and the easing is the same for all of them: the spread is the
field's own pace, scaled; neighbour gaps by crossing order, s):

Measured on the emulator (the tail test's own two events; s, in crossing
order; % — each flag gap as a share of the race):

| event | end of lap 1: neighbour gaps | at the flag | % of the race |
|---|---|---|---|
| NORMAL ROOKIE CUP 2 (cars 5, 4, 3, 2, 1) | 8.93, 2.20, 2.93, 3.70 | 17.23, 3.73, 5.57, 7.13 | 9.75, 2.08, 3.01, 3.72 |
| NORMAL PRO TROPHY 1 (lap 1: 5, 4, 3, 1, 2; flag: 5, 3, 4, 1, 2 — the designed pass) | 5.93, 0.63, 2.47, 1.00 | 19.90, 3.87, 7.07, 5.80 | 9.52, 1.80, 3.21, 2.56 |

Every gap grows from lap 1 to the flag and the order behind the leader is
the designed one. The pole car is clear of the rest from the first lap
(the int7/int8 leaders are kept: 5-15 % quicker a lap than car 3); behind
it the four start within 0.6-3.7 s of each other and string out. (Sat on
the grid instead, the player's car is a car in the rivals' way: three of
ROOKIE CUP 2's rivals queued behind it at the end of lap 1 and stopped —
a parked player blocks the field. Not changed here: a player who stops
on the line has stopped racing; noted for the AI's next pass.)

Every field by the designer's own model (`field_design.tail`, the
rivals' laps alone — what the far-behind runs measure, the easing being
the same for all of them; int8's rule: 2.0 % a lap and 1.0 s at the flag
between neighbours, both growing down the order):

| setting | event | order | % a lap apart (leader, then down the order) | s apart at the flag | int8 rules |
|---|---|---|---|---|---|
| NORMAL | ROOKIE CUP 1 | 5, 3, 4, 1, 2 | 14.8, 2.3, 0.9, 2.5 | 15.1, 2.6, 1.0, 2.5 | **breaks**: lap gaps 2.31 %, 0.86 %, 2.49 %; finish gaps 2.65, 1.05, 2.52; a (model, tune) twice; fewer than 3 tune steps |
| NORMAL | ROOKIE CUP 2 | 5, 4, 3, 2, 1 | 10.2, 2.3, 2.8, 3.4 | 14.1, 3.1, 4.1, 5.0 | kept |
| NORMAL | ROOKIE CUP 3 | 5, 4, 3, 2, 1 | 15.8, 3.2, 3.6, 3.6 | 23.0, 5.3, 6.0, 6.9 | kept |
| NORMAL | STREET CUP 1 | 5, 4, 3, 2, 1 | 18.3, 2.2, 2.8, 3.4 | 35.6, 5.0, 6.5, 8.2 | kept |
| NORMAL | STREET CUP 2 | 5, 3, 4, 1, 2 | 11.3, 2.4, 2.7, 3.4 | 13.8, 3.3, 3.5, 5.0 | kept |
| NORMAL | STREET CUP 3 | 5, 3, 4, 1, 2 | 10.1, 2.6, 2.8, 3.3 | 20.7, 5.9, 6.5, 7.5 | kept |
| NORMAL | PRO TROPHY 1 | 5, 3, 4, 1, 2 | 9.7, 2.1, 2.9, 3.4 | 15.1, 3.7, 4.8, 6.3 | kept |
| NORMAL | PRO TROPHY 2 | 5, 4, 3, 2, 1 | 14.1, 2.6, 2.8, 3.3 | 21.3, 4.7, 5.0, 5.9 | kept |
| NORMAL | PRO TROPHY 3 | 5, 3, 4, 1, 2 | 9.2, 2.1, 3.0, 3.3 | 21.4, 5.4, 7.6, 8.8 | kept |
| NORMAL | WORLD GP 1 | 5, 4, 3, 2, 1 | 7.7, 2.3, 2.9, 3.2 | 13.8, 4.5, 5.7, 6.4 | kept |
| NORMAL | WORLD GP 2 | 5, 3, 4, 1, 2 | 2.2, 2.9, 0.7, 1.7 | 5.7, 7.7, 2.2, 4.4 | **breaks**: lap gaps 2.93 %, 0.73 %, 1.67 %; finish gaps 7.68, 2.20, 4.43 |
| NORMAL | GRAND FINAL | 5, 3, 4, 1, 2 | 5.1, 2.2, 2.9, 2.9 | 18.4, 8.1, 11.4, 11.5 | kept |
| HARD | ROOKIE CUP 1 | 5, 3, 4, 1, 2 | 2.1, 2.7, 3.0, 4.5 | 2.2, 2.7, 3.2, 4.6 | kept |
| HARD | ROOKIE CUP 2 | 5, 3, 4, 1, 2 | 2.1, 2.6, 3.0, 3.7 | 3.0, 3.7, 3.8, 5.3 | kept |
| HARD | ROOKIE CUP 3 | 5, 4, 3, 2, 1 | 3.7, 5.7, 5.7, 5.8 | 5.6, 8.6, 9.0, 9.8 | kept |
| HARD | STREET CUP 1 | 5, 3, 4, 1, 2 | 1.4, 2.2, 3.1, 3.7 | 3.0, 4.9, 6.8, 8.1 | kept |
| HARD | STREET CUP 2 | 5, 3, 4, 1, 2 | 1.3, 2.0, 2.1, 2.4 | 1.9, 2.2, 3.0, 3.2 | kept |
| HARD | STREET CUP 3 | 5, 3, 4, 1, 2 | 2.8, 2.6, 3.0, 3.5 | 5.8, 5.1, 6.5, 8.0 | kept |
| HARD | PRO TROPHY 1 | 5, 1, 4, 3, 2 | 1.2, 0.1, 1.4, 1.5 | 2.0, 0.0, 2.7, 2.2 | **breaks**: lap gaps 0.12 %, 1.38 %, 1.48 %; finish gaps 0.03, 2.68, 2.25 |
| HARD | PRO TROPHY 2 | 5, 4, 3, 2, 1 | 1.3, 2.1, 2.2, 3.2 | 2.1, 3.2, 3.7, 5.3 | kept |
| HARD | PRO TROPHY 3 | 5, 3, 4, 1, 2 | 1.3, 2.0, 3.4, 3.7 | 3.0, 4.9, 8.3, 9.4 | kept |
| HARD | WORLD GP 1 | 5, 3, 4, 1, 2 | 1.3, 2.0, 2.0, 2.4 | 2.4, 3.5, 3.9, 4.8 | kept |
| HARD | WORLD GP 2 | 5, 3, 4, 1, 2 | 1.2, 2.0, 2.1, 2.4 | 3.1, 5.4, 6.0, 6.6 | kept |
| HARD | GRAND FINAL | 5, 3, 4, 1, 2 | 0.2, 0.6, 3.5, 2.4 | 0.5, 2.2, 12.9, 9.2 | **breaks**: lap gaps 0.57 %, 3.51 %, 2.44 %; finish gaps 2.23, 12.87, 9.23 |

**The fields whose tails do not spread** (all four are int8's `KEPT`
fields, kept for the owner's targets, not re-designed here — the balance
pass after the track variants owns them): NORMAL ROOKIE CUP 1 (cars 4 → 1
0.9 % a lap, 1.0 s at the flag, and a (model, tune) twice), NORMAL WORLD
GP 2 (cars 4 → 1 0.7 %, 2.2 s, the gaps not growing), HARD PRO TROPHY 1
(cars 1 → 4 0.1 %, 0.03 s: a pair that finishes together) and HARD GRAND
FINAL (cars 3 → 4 0.6 % a lap, the gaps not growing). The start is bunched enough
everywhere: the grid is 20 texels a slot, and no launch phase was needed.

*6. The cost.* `tools/fgt/rival_cost.py 1 --seconds 60` on the FGT_PROFILE
build of this branch (the five rivals' share of a race tick, in scanlines
of 262, NORMAL ROOKIE CUP 2, the stock car racing from the back — rivals
ahead of it eased): with the rows **mean 38.8, p99 62, worst 76**; the same
build with both rows zeroed (the band looked up, nothing to multiply)
mean 38.1, p99 60, worst 73. About 0.7 of a line a tick on the mean, 3 at
the worst (the races differ: the easing moves the cars). The frame budget
was not re-scanned (`frame_scan.py`); the worst tick moved by 3 lines.
ROM0 is unchanged (1,464 B free: the code is in FARCODE, 19,168 B free);
the `fgt_stats` claim grew 32 B (16,640 → 16,672, `blob_order.py
--write`).

*Tests and gates (rubber-band; at most two emulator / pytest processes,
race_rules alone):*

On the final ROM `4b5a26ef…` (silent `e0093b71…`) unless stated.
Summary lines, verbatim:

```
test_forge_gt_rubberband -k "rom_holds or eased_by or max_has or hard":
                                         7 passed, 8 deselected in 921.29s (0:15:21)
test_forge_gt_rubberband -k "normal and not eased_by":
                                         6 passed, 9 deselected in 1600.38s (0:26:40)
test_forge_gt_rubberband -k strings_out: 2 passed, 13 deselected in 467.82s (0:07:47)
test_forge_gt_race_rules (own process):  22 passed in 1783.35s (0:29:43)
round4 -k "hard or neon":                12 passed, 37 deselected in 2485.18s (0:41:25)
test_forge_gt_lines:                     25 passed in 4213.79s (1:10:13)
test_forge_gt_max_modes:                 23 passed in 504.31s (0:08:24)
test_fgt_tools:                          1 failed, 20 passed in 551.31s (0:09:11)   (the PINE RIDGE class overlap, 1.8 %: int14's accepted red, solo laps only)
pause_menu -k restarted_race_runs_exactly (HARD's rules there):
                                         1 passed, 9 deselected in 25.06s
```

(The NORMAL rubber-band rows were raced before HARD's row was raised:
the NORMAL row and every byte they read are the final's; the HARD rows,
the table tests and the tails ran on the final ROM.) Gates on the final
tree, each exit 0: `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`
(ROM0 1,464 B free, FARCODE 19,168 B free, `44840 B of code identical`,
the profiling build ok), `cleanroom`, `width-check`, `tick-check`,
`time-check`, `map-check`.

*Open, for the owner:*
* MAX's OPTIONS text still reads "HARD, AND RIVALS +N0%": a MAX level is
  HARD less its rubber band too. The three rows of 28 have no room for
  "NO EASING" beside the prizes and the climb; left as it was.
* A player's car stopped on the circuit is a car in the rivals' way
  (they queue behind it, §5): unchanged.
* The clean ceiling-car win on NORMAL ROOKIE CUP 2 is 0.27 s (int18:
  1.58), §4.

**revisits: the six revisit events on their new layouts** (`claude/fgt-revisits`,
from int19 `b855e31d`, rubber band in place; ROM md5s in the last commit
message). Each circuit's second event races a harder layout of it
(design.md §3.2): PRO TROPHY 1 SUNSET BAY's straights narrowed to 48, PRO
TROPHY 2 SAKURA RING's second bus-stop, PRO TROPHY 3 NEON HARBOR's waterfront
bus-stop, WORLD GP 1 RED MESA's second wash, WORLD GP 2 PINE RIDGE's logging
road, the GRAND FINAL on GRAND CIRCUIT reversed. Tools and results:
`<resume>/revisits_tools/` (`rows.py`, the probes, `solo_measure.log`).

*1. The solo laps* (`solo_laps.py measure`, 83 laps on the revisit floors,
`tools/fgt/solo_laps.json`, keyed `<circuit> REVISIT`), the best of the
bracket, first visit → revisit:

| event (layout) | car | stock: first visit → revisit | at its ceiling: first visit → revisit |
|---|---|---|---|
| PRO TROPHY 1 (6) | MERIDIAN GT | 41.90 → **41.90** (+0.00; late3) | 38.08 → **38.08** (+0.00; late3) |
| PRO TROPHY 2 (10) | MERIDIAN GT | 40.68 → **43.27** (+2.59; late) | 36.02 → **38.47** (+2.45; late) |
| PRO TROPHY 3 (8) | NOVALUX S | 61.13 → **64.63** (+3.50; late) | 57.53 → **60.65** (+3.12; late) |
| WORLD GP 1 (9) | NOVALUX S | 36.62 → **36.65** (+0.03; late) | 34.72 → **34.73** (+0.01; late) |
| WORLD GP 2 (7) | AEGIR LM | 51.73 → **51.82** (+0.09; brake) | 50.58 → **50.72** (+0.14; sweep) |
| GRAND FINAL (11) | AEGIR LM | 60.72 → **59.65** (-1.07; late) | 58.93 → **57.72** (-1.21; late) |

What it says: the narrowing and the dirt change little for a scripted
driver on the racing line (SUNSET BAY's straights were "the player's room"
since int9; RED MESA's second wash costs the NOVALUX S +0.01..0.03 s a
lap — the rivals' reference line +0.27 — not analysed further; PINE RIDGE's
dirt is on two straights). The bus-stops cost 2.4-3.5 s a lap. GRAND CIRCUIT reversed is
about 1.1 s a lap QUICKER for the player (the rivals' reference lines lap
the same, 44.13 s against 44.14: the difference is the scripted drivers'
over the reversed corners; not analysed further).

*2. The fields* (`field_design.py --design [--hard] --write --only
6,7,8,9,10,11`), against those laps, int8's rules (variety, the long tail,
the pair rule) and the leaders kept where their windows allow:

| event | setting | field (car 1 .. car 5 = pole) | |
|---|---|---|---|
| PRO TROPHY 1 | NORMAL | GLACIER X4 t2 SMOOTH, MERIDIAN GT t1 NOVICE, NOVALUX S t0 TOURER, HALCYON C t3 CHARGER, BISON V8 t2 MANIAC | as int19 (the designer's own on the revisit) |
| PRO TROPHY 1 | HARD | HALCYON C t4 BLITZ, MERIDIAN GT t1 SMOOTH, BISON V8 t0 DEMON, GLACIER X4 t3 STAR, HALCYON C t3 STORM | as int19 (the designer's own on the revisit) |
| PRO TROPHY 2 | NORMAL | BISON V8 t3 RACER, MERIDIAN GT t0 RAZOR, GLACIER X4 t2 STORM, HALCYON C t3 MANIAC, NOVALUX S t2 DEMON | re-designed |
| PRO TROPHY 2 | HARD | BISON V8 t5 DEMON, MERIDIAN GT t4 FURY, NOVALUX S t3 BLITZ, AEGIR LM t1 FLATOUT, AEGIR LM t0 RAZOR | re-designed |
| PRO TROPHY 3 | NORMAL | MERIDIAN GT t3 RAZOR, BISON V8 t3 MANIAC, NOVALUX S t2 STORM, MERIDIAN GT t2 FURY, AEGIR LM t1 DEMON | re-designed |
| PRO TROPHY 3 | HARD | AEGIR LM t4 RAZOR, MERIDIAN GT t2 DEMON, AEGIR LM t1 STORM, NOVALUX S t3 STORM, AEGIR LM t0 MANIAC | re-designed |
| WORLD GP 1 | NORMAL | GLACIER X4 t3 SHARP, NOVALUX S t0 BRAKER, BISON V8 t2 STORM, MERIDIAN GT t1 RAZOR, AEGIR LM t1 VETERAN | as int19 (the designer's own on the revisit) |
| WORLD GP 1 | HARD | AEGIR LM t0 STEADY, BISON V8 t3 DEMON, MERIDIAN GT t4 PUSH, NOVALUX S t1 RACER, NOVALUX S t2 ACE | re-designed |
| WORLD GP 2 | NORMAL | NOVALUX S t0 DEMON, BISON V8 t3 MANIAC, MERIDIAN GT t2 RAZOR, AEGIR LM t0 SMOOTH, AEGIR LM t1 STAR | as int19 (the designer's own on the revisit) |
| WORLD GP 2 | HARD | AEGIR LM t4 STEADY, NOVALUX S t1 PUSH, MERIDIAN GT t2 BLITZ, MERIDIAN GT t3 SHARP, AEGIR LM t0 FULL | re-designed |
| GRAND FINAL | NORMAL | AEGIR LM t0 STAR, MERIDIAN GT t3 KEEN, AEGIR LM t1 RACER, NOVALUX S t3 BRAKER, NOVALUX S t2 DEMON | re-designed |
| GRAND FINAL | HARD | NOVALUX S t4 STORM, AEGIR LM t5 KEEN, MERIDIAN GT t3 MANIAC, AEGIR LM t1 PUSH, NOVALUX S t2 MANIAC | re-designed |

(The fields marked "as int19" are the designer's own on the revisit's laps:
PRO TROPHY 1's laps are the first visit's to the hundredth, WORLD GP 1's
NORMAL field fits its window as it was, and int7's KEPT fields stay where
their reasons do: WORLD GP 2 NORMAL and PRO TROPHY 1 HARD, the revisit's laps
within 0.15 s of the first visit's. The GRAND FINAL's two KEPT fields were
for the other direction and are the designer's again; its NORMAL pole car is
the owner's NOVALUX S t2 with DEMON (60.13 a lap, over the window
58.73..58.91), LEADER_BY_RACE: the window's pole car, NOVALUX S t3 MANIAC
(58.83), held the ceiling AEGIR LM off from the back and it finished 2nd by
0.28 s — int14's finding on the first visit's floor again. NEON HARBOR's
PRO TROPHY 3 keeps its leader AEGIR LM t1 DEMON (62.15) although its window
(61.45..61.80) holds no candidate: the next quicker, MANIAC, laps 61.08 and
would leave the ceiling car no margin; raced, the quickest reach car is 2nd,
the leader +0.60 s.)

*3. The target rows, raced whole* (`tests/test_fgt_revisits.py
test_the_revisit_events_target_rows`, `field_sweep.py --laps`, one race
each):

| event | row (target) | build, driver | place | flags against the player (s; + ahead) |
|---|---|---|---|---|
| PRO TROPHY 1 | NORMAL, the class car at its ceiling (1st) | MERIDIAN GT + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL, late3 | **1** | ['-', '-', '-', '-', '-3.78'] |
| PRO TROPHY 1 | NORMAL, the stock class car (sweep) (2nd) | MERIDIAN GT + no parts, sweep | **2** | ['-', '-', '-4.25', '-', '+1.45'] |
| PRO TROPHY 1 | HARD, the plausible career build (1st) | BISON V8 + RACE CAMS, INTERCOOLER, RACE COMPOUND, RACE DAMPERS, BIG DISCS, CARBON PANELS, STRIPPED SHELL, AERO KIT, late3 | **1** | ['-4.72', '-', '-4.42', '-2.53', '-0.67'] |
| PRO TROPHY 1 | HARD, the stock class car (sweep) (4th or worse) | MERIDIAN GT + no parts, sweep | **3** | ['-1.63', '-4.30', '-1.32', '+0.75', '+0.33'] |
| PRO TROPHY 2 | NORMAL, the class car at its ceiling (1st) | MERIDIAN GT + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL, late | **1** | ['-', '-', '-', '-', '-'] |
| PRO TROPHY 2 | NORMAL, the stock class car (sweep) (2nd) | MERIDIAN GT + no parts, sweep | **2** | ['-', '-', '-', '-', '+1.32'] |
| PRO TROPHY 2 | HARD, the plausible career build (1st) | MERIDIAN GT + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, late | **1** | ['-', '-', '-', '-', '-'] |
| PRO TROPHY 2 | HARD, the stock class car (sweep) (4th or worse) | MERIDIAN GT + no parts, sweep | **4** | ['-', '-1.77', '+0.97', '+1.97', '+1.62'] |
| PRO TROPHY 3 | NORMAL, the class car at its ceiling (1st) | NOVALUX S + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL, late | **1** | ['-', '-', '-', '-', '-4.18'] |
| PRO TROPHY 3 | NORMAL, the stock class car (sweep) (2nd) | NOVALUX S + no parts, sweep | **2** | ['-', '-', '-3.52', '-', '+3.23'] |
| PRO TROPHY 3 | NORMAL, the quickest 1-2-part car (not 1st) | NOVALUX S + INTERCOOLER, RACE COMPOUND, late | **2** | ['-', '-', '-', '-', '+0.60'] |
| PRO TROPHY 3 | HARD, the plausible career build (1st) | MERIDIAN GT + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL, late | **1** | ['-', '-', '-', '-', '-'] |
| PRO TROPHY 3 | HARD, the stock class car (sweep) (4th or worse) | NOVALUX S + no parts, sweep | **4** | ['-4.98', '-', '+9.25', '+3.85', '+16.03'] |
| WORLD GP 1 | NORMAL, the class car at its ceiling (1st) | NOVALUX S + RACE CAMS, INTERCOOLER, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL, late | **1** | ['-', '-', '-', '-', '-4.12'] |
| WORLD GP 1 | NORMAL, the stock class car (sweep) (2nd) | NOVALUX S + no parts, sweep | **2** | ['-', '-', '-', '-3.73', '+0.93'] |
| WORLD GP 1 | HARD, the plausible career build (1st) | NOVALUX S + RACE CAMS, INTERCOOLER, RACE COMPOUND, STRIPPED SHELL, late | **1** | ['-', '-', '-', '-', '-3.98'] |
| WORLD GP 1 | HARD, the stock class car (sweep) (4th or worse) | NOVALUX S + no parts, sweep | **2** | ['-4.68', '-', '-0.55', '-1.58', '+1.07'] |
| WORLD GP 2 | NORMAL, the class car at its ceiling (1st) | AEGIR LM + QUALI MAP, VENTURI FLOOR, CARBON BRAKES, sweep | **1** | ['-', '-', '-', '-', '-'] |
| WORLD GP 2 | NORMAL, the stock class car (sweep) (2nd) | AEGIR LM + no parts, sweep | **2** | ['-', '-', '-', '-', '+0.18'] |
| WORLD GP 2 | HARD, the plausible career build (1st) | NOVALUX S + RACE CAMS, INTERCOOLER, RACE COMPOUND, STRIPPED SHELL, brake | **1** | ['-', '-', '-', '-', '-4.87'] |
| WORLD GP 2 | HARD, the stock class car (sweep) (4th or worse) | AEGIR LM + no parts, sweep | **1** | ['-', '-', '-', '-', '-'] |
| GRAND FINAL | NORMAL, the class car at its ceiling (1st) | AEGIR LM + QUALI MAP, VENTURI FLOOR, CARBON BRAKES, late | **1** | ['-', '-', '-', '-', '-'] |
| GRAND FINAL | NORMAL, the stock class car (sweep) (2nd) | AEGIR LM + no parts, sweep | **2** | ['-', '-', '-4.88', '-', '+1.32'] |
| GRAND FINAL | HARD, the plausible career build (1st) | AEGIR LM + QUALI MAP, VENTURI FLOOR, CARBON BRAKES, late | **1** | ['-', '-', '-', '-', '-'] |
| GRAND FINAL | HARD, the stock class car (sweep) (4th or worse) | AEGIR LM + no parts, sweep | **4** | ['-4.95', '-', '+2.28', '+1.32', '+3.10'] |

*Open:*
* HARD's "stock car off the podium" does not hold on three revisits, each
  recorded in the test's REVISIT_ROW_EXCEPTIONS: PRO TROPHY 1 3rd and WORLD
  GP 2 1st are the owner's accepted int11 exceptions (WORLD GP 2's class car
  is the top car, and HARD's plausible build is slower than it stock, so no
  pole car the plausible build beats can beat the stock car); WORLD GP 1 2nd
  — HARD's pole window (36.16..36.36 a lap) and int8's tail rules (the
  next car 1.2 % slower than the pole, the one after 2 % slower again) leave
  room for two rivals under the stock car's sweep lap (37.43), not three,
  and raced, car 3 at -1.6 % still finished 0.55 s behind it. Closing it
  means relaxing a tail rule on this event or a quicker pole car (the
  plausible build won by 3.98 s: there is room) — the owner's call.
* The narrowing (SUNSET BAY) and the dirt (RED MESA, PINE RIDGE) do not slow
  a scripted driver on the racing line (+0.00 .. +0.14 s a lap): the fields
  there are the first visit's pace. The challenge is in leaving the line —
  less room to pass, dirt where a car runs wide — which no solo lap measures.
* GRAND CIRCUIT reversed is ~1.1 s a lap quicker for the player than the
  first visit's direction.


**int21: the final integration pass** (`claude/fgt-int21`, from the orbit
`fdd2030e`; ROM md5s in HANDOFF §3 "int21"). Tools and logs:
`<resume>/int21_tools/` (`rows.py`, `fd_try.py`, `fd_unkept.py`,
`write_unkept.py`, `tail21.py`, `logs/`).

*1. HARD WORLD GP 1 (RED MESA's revisit): the stock car off the podium.* The
revisits' field (pole NOVALUX S t2 0, 36.28 a lap; START_COST (9, True) 5.4,
the window 36.16..36.36) raced the plausible build to a 3.98 s win, so its
race cost was 3.5 s, not 5.4, and the window had room for only two rivals
under the stock car's sweep lap (37.43): the stock car 2nd. The pole car was
moved quicker through START_COST, each field the designer's own
(`field_design.py --design --hard --write --only 9`), each raced whole:

| START_COST (9, True) | pole (a lap) | car 3 / car 4 against the stock lap | HARD, the plausible build (late) | HARD, the stock car (sweep) |
|---|---|---|---|---|
| 5.4 (revisits) | NOVALUX S t2 0, 36.28 | -1.6 % / +0.5 % | **1**, by 3.98 | **2** (car 3 0.55 behind) |
| 3.5 | NOVALUX S t2 25, 35.88 | -2.8 % / -0.7 % | 1, by 3.75 | 3 (car 4 -0.18) |
| 2.0 | NOVALUX S t2 28, 35.48 | -3.9 % / -1.9 % | 1, by 1.70 | 3 (car 4 -0.20) |
| **2.5 (kept)** | NOVALUX S t2 26, 35.65 | -3.6 % / -1.5 % | **1, by 2.90** | **4** (leader +2.58, car 3 +2.12, car 4 +1.60) |

The kept field: `[(5, 5, 4, 0), (3, 3, 1, 30), (7, 1, 6, 18), (5, 4, 3,
21), (6, 2, 0, 26)]` (MERIDIAN GT t5 ACE, BISON V8 t3 MANIAC, AEGIR LM t1
KEEN, MERIDIAN GT t4 FULL, NOVALUX S t2 FURY): tail 1.2, 2.2, 2.5, 3.7 % a
lap, 1.9 .. 7.0 s at the flag. The cost is not linear in the pole car's
pace (HARD's rubber band eases a leader the plausible build has not caught):
2.5 is the one value of the three that keeps both rows. RED MESA REVISIT's
seeded record follows the field: FUR 0'36"01 (was VET 0'36"21).
`REVISIT_ROW_EXCEPTIONS (9, "hstock")` is gone. NORMAL's two rows on this
event are unchanged (their field is untouched).

*2. Passing on GRAND CIRCUIT reversed* (`tests/fgt_lines_cases.py swap`,
which now records where each pass was given up, `abort_at`). With the
swap's deal (the five paces reversed at the green) rival 3 (MIDDLE, 64.78
alone) gives up on rival 5 (INSIDE, 66.23) eight times in four laps and is
behind it at the flag, raced (`sweep`) or parked. Where: the reversed lap's
braking zones — the West Hairpin's entry (station ~355), the Esses (~736),
the run to Turn One (~790) and to the Clubhouse (~140). Why: MIDDLE runs 7
texels from INSIDE through a bend (lines_bake LINES: +5 against +12), so 3
catches 5 there, in its strip, and its only pass is WIDE round the outside
(-10), 3.7 % a lap slower than INSIDE; the pass loses 6-10 stations in the
bend and is given up for no gain (FGT_LN_GAIN) with 31-147 cells of window
still open. The same five paces on the first visit's floor: two give-ups,
then by. Not a kernel fault of the reversed path (lines baked for its own
direction, windows counted forward — 69 cells at the hairpin's entry, 44 left
25 cells on — stations consistent) and not the field's: the GRAND FINAL's
own field, parked, six laps on its own layout, laps 67.20 / 69.47 / 63.80 /
65.40 / 60.13 from lap 2 (cars 1..5) — both designed passes made (car 3 at
its own pace, 63.82 alone, from lap 2; car 1 likewise). The kernel is
unchanged; the reversed swap case is a strict xfail with this reason, and
`test_the_grand_finals_designed_passes_are_made_on_grand_circuit_reversed`
is the reversed layout's check.

*3. The four fields whose tails did not spread* (§7 "rubber-band" §5):

| field | outcome | evidence |
|---|---|---|
| NORMAL WORLD GP 2 | **re-designed**: the designer's own varied field, `[(6, 1, 7, 26), (7, 0, 4, 17), (5, 2, 1, 28), (6, 3, 6, 0), (7, 1, 3, 11)]`, the leader kept; KEPT (10, False) dropped | the model: 1.4, 2.5, 2.9, 3.3 % a lap, 3.6, 6.6, 8.0, 9.1 s (growing). Raced (rubber band on): the AEGIR LM at its ceiling (sweep) 1st; the stock AEGIR LM (sweep) 2nd, the leader +0.20. Raced with the player far behind (tail21.py, every rival in the band's last row): neighbour gaps 2.03, 1.03, 2.57, 1.90 s at the end of lap 1, 4.37, 6.80, 8.93, 12.90 at the flag — every one grows (order 5, 3, 4, 1, 2) |
| HARD PRO TROPHY 1 | **kept** (int7's) | the designer's own field (`[(5, 1, 3, 13), (3, 2, 0, 18), (4, 2, 5, 25), (6, 0, 2, 15), (2, 3, 7, 28)]`) raced: the plausible BISON V8 won by 5.37 — and the stock MERIDIAN GT (sweep) won too (int7's field: 3rd, the owner's accepted exception); the pole window is empty (41.65..41.56) |
| NORMAL ROOKIE CUP 1 | **kept** (int7's) | no varied field meets the rules (`design()`: none; none with STOCK_GAIN eased to 1.5 s): KEPT's reason (two laps, the stock PICO 13's 823 top speed) stands |
| HARD GRAND FINAL | **already strings out** | the first visit's field races nowhere since the revisits; the reversed layout's (the revisits' design) keeps the rules: 2.0, 2.8, 3.0, 3.6 % a lap, 7.0, 10.2, 10.9, 13.8 s. Raced the same way: 1.97, 2.07, 1.87, 3.07 s at the end of lap 1, 8.63, 12.10, 10.60, 18.60 at the flag — every one grows |


**int22: the int21 audit-1 remediation** (`claude/fgt-int22`; ROM md5s in
HANDOFF §3 "int22"). Tools and logs: `<resume>/int22_tools/` (`ptrace.py`,
`fd10.py`, `mkfs.py`, `logs/`). Every row below raced whole by
`field_sweep.py --laps` with the row's build and driver
(`test_fgt_revisits.row_build`), on a frozen copy of the build named.

*1. The designed pass with the player in the race (A1-5).* NORMAL WORLD GP
2, the stock AEGIR LM (sweep) 2nd: at int21 rival 3 crossed the line 15
ticks behind rival 4 at every lap's end (3590/3575, 6831/6816, ...). With
the kernel fix (PS_PHELD: a give-up whose lift was held for the player's
car is not recorded as asked) on int21's field: rival 3 ahead of rival 4
from the end of lap 2 (6798 / 6857, 9960 / 10098, 13121 / 13340); the stock
car 2nd, the leader +0.20 (unchanged); the ceiling AEGIR LM (sweep) 1st by
4.35 (unchanged), 3 ahead of 4 from lap 2.

*2. WORLD GP 2's stock-car row (L-3).* The leader the same car and tune
with ACE (51.62 a lap alone; STAR's 51.97; the window empty, 51.84 ..
51.76), cars 1..4 the designer's round it (`field_design.design`, leader
by race): `[(6, 1, 7, 26), (6, 3, 4, 21), (5, 2, 1, 28), (7, 0, 6, 12),
(7, 1, 3, 0)]` (the model: 55.60, 57.32, 52.68, 54.00, 51.62; paints kept):

| build (driver) | int21's field | int22's field |
|---|---|---|
| stock AEGIR LM (sweep) | 2nd, leader +0.20 | **2nd, leader +0.43** |
| AEGIR LM at its ceiling (sweep) | 1st by 4.35 | **1st by 4.12** |
| rival 3 against rival 4 (stock car racing) | never by | by at the end of lap 2 |

The stock car's margin is the rubber band's equilibrium: the leader, ahead
of the player, eases by its gap (NORMAL: 1.6 % two waypoints up, 4.7 % at
four), so it settles a band or two ahead whatever its pace; ACE (the
quickest driver the leader rule allows) buys 0.23 s.

*3. NEON HARBOR on HARD (L-1).* The third row, "HARD ALL-OUT": 0, 1, 2, 6,
9, 11, 13, 15, then 16 held (6.25 % at the cap; HARD's 12.5 %):

| HARD event | the plausible build (late) | the stock car (sweep) | the quickest reach car (late) | reach car, no band (int21 ROM) |
|---|---|---|---|---|
| STREET CUP 1 (NEON HARBOR) | stock BISON V8: **1st** by 5.18 | HALCYON C: **4th** (cars 3, 4, 5 ahead by 3.92, 2.35, 6.47) | GLACIER X4 + INTERCOOLER, CARBON PANELS: **1st** (the leader 11 s back after two laps) | 1st, the same race to the tick |
| PRO TROPHY 3 (NEON HARBOR revisit) | MERIDIAN GT + 5 parts: **1st** (no rival home before the scene left) | NOVALUX S: **4th** (cars 3, 4, 5 ahead by 3.30, 1.72, 6.63) | NOVALUX S + INTERCOOLER, RACE COMPOUND: **1st** by 4.18 | 1st by 4.17 |

Two of NEON's targets hold on HARD with the row (the career build wins,
the stock car off the podium); the third (no one/two-part reach win) fails
with any row, the band's mildest (none) included: the HARD fields there are
slower than the reach builds — HANDOFF §4 "int22" 2.

*4. NORMAL ROOKIE CUP 2's leader (the rubber band's recovery, invariant 1).*
With the rivals going round a stopped player's car, `test_forge_gt_rubberband`'s
recovery race — the PICO 13 at its ceiling (sweep), one scripted mistake on
lap 1 (4.13 s on an empty road) — lost by 0.35 s to the leader, SPARRA RS
t2 BRAKER (66.68 a lap alone). The same race on the int22 builds in order:
won by 1.22 (int21 and the first two), lost by 0.35, won by 1.22, lost
(the last three): it turned on how the scripted driver got by rival 4,
which had gone round it during the mistake (the traces part as the player
catches it, ~10 s after), not on the leader, which was ahead of the player
all race. Clean, the same build won by only 0.27 s. The leader the same car
and tune with SMOOTH (67.07; the window empty, 66.92 .. 66.03), cars 1..4
the designer's, unchanged:

| ROOKIE CUP 2 NORMAL | BRAKER (int21's leader) | SMOOTH (int22) | KEEN (66.90; not taken) |
|---|---|---|---|
| ceiling PICO 13 (sweep), one mistake | won by 1.22 (int21 ROM); 2nd, +0.35 (int22's kernel) | **won by 1.40** | won by 1.32 |
| ceiling PICO 13 (sweep), clean | won by 0.27 | **won by 2.38** | — |
| stock PICO 13 (sweep) | 2nd, leader +2.03 | **2nd, leader +2.00** | — |

PINE RIDGE's seeded course record follows the field (SMO, 4065 ticks).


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
