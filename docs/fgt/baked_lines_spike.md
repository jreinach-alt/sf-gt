# SUPERFORGE GT — the baked-lines spike (GRAND CIRCUIT)

Branch `claude/fgt-baked-lines` (from `claude/forge-gt-next` at `75d530d9`).
Not pushed, not merged. ROM measured: `make forge_gt` → md5 `e2ed499da28987227c63fb135d3804d4`.
Baseline: `78e5c8267e868c52cac3933eb4ea43ac` (the same branch point).

## 0. What was asked, and the answer in one paragraph

The owner (binding):

> "Instead of trying to actively drive these cars along one fixed path, we
> should predefine several paths the cars can follow, including fixed speeds
> at which they move. If they get knocked off by the player, then they just
> need to know how to actively nudge back into place and resume speed." /
> "A car knocked off course needs to continue to accelerate forward and
> nudge its way back into its line, it shouldn't make hard unnatural turns.
> This should take the form of some pre-built maneuvers it can choose from
> to get back on course." / "Same thing for passing other cars. We should
> have pre-baked options for passing on turns or straightaways that the cars
> can use to pass each other when needed." — and the CPU cannot afford
> complex runtime math; the new rival code must cost no more than what it
> replaces.

On GRAND CIRCUIT the rivals now FOLLOW one of four lines baked by the build,
each with its own speed profile from its own curvature; a knocked car
nudges back on one baked S-curve run over one of four lengths; a quicker car
passes on another line where the bake says the lines stay apart, and
otherwise follows. Measured: the worst PAL frame before the flag
falls 18–38 lines on GRAND CIRCUIT's two events (288 → 250 of 312 on STREET
CUP 3, 286 → 268 on the GRAND FINAL with the pack driver); the five rivals
cost 30–33 lines a tick against 50 (−38 %); a rival's lap alone is
predicted from the bake to 0.02 s; no rival leaves the tarmac with the
surface patch removed (the steering rivals: up to 1,471 ticks a race); a
shoved rival eases back at ≤ 0.16 texel a texel and keeps accelerating;
rivals pass one another (1–4 baked passes and 4–9 changes of order a race)
and never touch. Two costs: the baked rivals are 2.6–5 % slower than the
steering ones on these fields, so the stock car now WINS both events (it was
2nd: fields need redesigning, which the bake makes exact); and the data is
14 KB for one circuit with 4.4 KB of the ROM left (the rollout needs ROM).

**Recommendation: GO WITH CHANGES** (§5).

## 1. The design

### 1.1 Stations: one index for every line

A lap is cut into S stations of 16 texels of the CENTRE line (840 on GRAND
CIRCUIT, 15.99 texels each). A follower's progress is a station and a
fraction of one (`CF_ST`, `CF_SF`: 4096 = a station, 1/256 texel units of
centre line), so all lines share one index: changing line is a change of
lateral offset, never a search. Its speed (`CF_SPD`, 8.8 as for every car) is
centre-line texels a tick; an inside line covers less road per station, and
its speed profile is stored in centre units so that it is right.

### 1.2 The data (`tools/fgt/lines_bake.py` → `build/assets/fgt/fgt_lines.bin`)

Claim `fgt_lines` (`engine/features/fgt_tracks/feature.toml`): 14,336 B, of
which 13,946 used. Per-station arrays run two stations past the lap so the
kernel reads i + 2 without wrapping.

| section | per | bytes (GRAND CIRCUIT) | what |
|---|---|---|---|
| CX, CY | station | 2 × 842 × 2 = 3,368 | the centre line's point, 12.4 texels (16 bits = the 4096-texel torus exactly; the chord to the next station IS the 8.8 forward unit, because a station is 16 texels) |
| CH | station | 842 | the centre line's heading, 256ths of a turn |
| D0..D3 | line × station | 4 × 842 = 3,368 | each line's offset from the centre, quarter texels (signed byte, + right of travel) |
| V0..V3 | line × cell (2 stations) | 4 × 420 = 1,680 | each line's speed, 1/32 texel a tick (the path's unit), centre-referenced: min over the cell and the next |
| P0..P3 | line × cell | 1,680 | passing: window (cells the lines stay ≥ 15 texels apart) × 4 + the line to pass on |
| WPST | waypoint | 560 | waypoint → station (a rescue) |
| STWP | station | 1,680 | station → the waypoint reached there (fgtr_track's job) |
| CURVE, SLOPE | 256 each | 512 | the maneuver S-curve (1 + cos πx)/2 and its slope sin πx, 0..255 |
| RUN_GENTLE, RUN_FIRM | 128 each | 256 | |M| in quarter texels → the maneuver's run, log2 texels (6..9) |

Plus `build/fgt/fgt_lines.inc`: offsets, S, the grid slots' station,
fraction and offset from each car's line, and the line each car takes.

### 1.3 The lines

Four, each `side × (lane + (bend − lane) × smoothstep(1 − distance to the
nearest bend / 160))`, Gaussian-smoothed along the arc (σ 48 texels) four
times and clipped to the road less 11 texels (`MARGIN`, the old
`FGT_AI_MARGIN`). `side` is the nearest bend's inside; DEFENSIVE counts a
past bend three times as far, so it turns to the next bend's inside early.

| line | bend | lane | offset range | steepest drift | lap at its own profile (reference car) | car (grid place) |
|---|---|---|---|---|---|---|
| INSIDE | +12 | +8 | ±11.9 | 0.089 | 44.14 s | 5 (pole) |
| DEFENSIVE | +13 | +10 | ±12.9 | 0.099 | 44.10 s | 4 |
| MIDDLE | +4 | −8 | ±8.0 | 0.047 | 44.44 s | 3 |
| WIDE | −10 | −8 | ±10.0 | 0.077 | 45.61 s | 2, 1 |

Every texel of every line, and six texels either side of it, is on road,
kerb, start or pit on the circuit's own floor — with the surface patch's
cells counted as the grass they were drawn as (0 of 40,296 samples off, each
line). Each line's speed: the reference car's cornering limit sqrt(A_LAT ×
R) for the LINE's radius, a braking pass at A_BRAKE along the line's own
length (tracks_convert's model), converted to centre units. So the inside
line through a fast bend is slower than the centre line's advised speed —
the §8 limit, fixed in the data (test 2).

Abreast (≥ 15 texels apart) share of the lap: INSIDE/WIDE 87 %, DEFENSIVE/
WIDE 87 %, INSIDE/MIDDLE 41 %, DEFENSIVE/MIDDLE 48 %, MIDDLE/WIDE 0 %,
INSIDE/DEFENSIVE 0 %.

### 1.4 The kernel (`engine/features/fgt_race/fgt_lines.asm`)

`fgtr_arm` → `fgtl_arm`: on `FGT_LN_TRACK` (5) it sets `US_BAKED` and puts
each rival on its grid slot's station, fraction and offset from its line.
Every other circuit: `US_BAKED` = 0 and `fgtr_car` steers the rivals as
before (test 4). The player's car, driving itself home after the flag,
always steers.

Per tick (`fgtl_tick`), a follower on its line:

1. its pace target `CF_TGTE` (worked out once a station, below), held to a
   car it follows (`CF_FOL`) or to the car it gives way to (yield);
2. under the target: its own acceleration row for its speed band
   (`fgtr_speed`'s throttle, halved off the road); over it: down at
   `FGT_LN_DECEL` (0.1 texel/tick²) to the target; the brake lamps when well
   over the uneased pace (fgtr_ai's rule); grass / sand drag as for every car;
3. the run: `SF += SPD`; past 4096 a station step;
4. on its turn (one tick in four) the pass / follow rules; off its line, a
   rejoin or the running maneuver;
5. its position: the line's point at the station plus the way to the next
   one times the fraction (`fgtl_lerp`: one byte multiply an axis); off the
   line, plus the offset along the right of travel there (four more); the
   heading in quarter-station steps (no multiply); the surface (on its line
   it is road — the bake checked — off it, read).

Once a station (`fgtl_step`, every 2–4 ticks): the next point and right of
travel (two byte multiplies: `fgtl_dn`), the heading and its turn, the pace
(`fgtl_pace`: when the cell or line changed, code × AISPD >> 4 capped at
AITOP — fgtr_ai's own arithmetic on the line's own code; then the catch-up
exactly as fgtr_ai eases), and the waypoint (`fgtl_wp`: STWP, forward only,
a lap past the last). `fgtr_track` is not run for followers; the rescue
(`fgtr_rescue`) is kept as a backstop on the car's turn, one tick in four
(`fgtl_rescued` puts a rescued follower back on its home line at WPST).

New race state (work RAM, low mirror, `a:`): 29 car fields (cars block 396 →
744 B), `US_LS` 32 B scratch, `US_BAKED`, `US_PASSN`: **+384 B**. No direct
page. (`US_PROF` grew 18 → 32 B for the profiling stamps 9..15.)

### 1.5 The maneuver library (rejoin)

One S-curve, (1 + cos πx)/2 sampled 256 times, run over 64, 128, 256 or 512
texels of the car's travel: the shortest run whose steepest slope across the
road (πM / 2 run) is within the kind's limit — GENTLE 0.075 (4.3°) at 4
texels/tick and over, FIRM 0.13 (7.4°) under, and FIRM for a pass's moves.
`fgtl_rejoin` picks it from a 128-entry table by |M| (a lookup, no divide);
`fgtl_maneuver` advances it by the car's speed and sets the offset (one byte
multiply) and the heading's lean toward the line (one byte multiply: the
slope shape × the steepest turn). The speed target does not change through
it: the car keeps accelerating.

A CHANGE OF LINE is the same curve carried between the two lines as they are
where the car is (the old line's offset less the new one's, interpolated
like the line, `fgtl_ddiff`) — not a fixed offset from the new line: lines
can cross, and the first build's fixed offset carried cars 20 texels off the
road where they did (§4).

CONTACT (`fgtr_collide` → `fgtl_px/mx/py/my`): a texel's push across the
road moves the car's offset by the right of travel's component (no
multiply: it is that many 8.8 texels), never more than 28 texels from the
centre; a running maneuver is dropped and the car is held where it was
pushed for 8 ticks, then rejoins from there. The push along the road is left
to the speeds meeting in the middle (unchanged). It feels like the old
contact: the speeds meet, the rival is shoved sideways while the player
leans on it, then eases back.

### 1.6 Passing and following (`fgtl_pass`, a follower's turn)

* **In the way**: the nearest follower 1–3 stations ahead in the same strip
  of road (`fgtl_across`: within 14 texels across, whatever its line) — a
  car passing this one does not count (it is the one to give way).
* **Pass** if this car's pace is 1/16 texel/tick over the other's speed, its
  line has a ≥ 20-cell window (640 texels) with the bake's partner line
  here, that line's strip is clear of the slower car and of everyone from 3
  stations behind to 5 ahead, and the player is not within 64 texels: move
  onto the partner line (the FIRM change-of-line curve is the pull-out).
* **Otherwise follow**: hold to its speed (64 under it a station behind).
* **Passing**: 4 stations clear ahead and its own line's strip clear → back
  home (the merge); fewer than 8 cells of window left → yield: under the
  passed car's speed by 1 texel/tick (never under 1.5) until 3 stations
  behind, then home.

Passing on a straight is a move to the other side of the road (the INSIDE /
DEFENSIVE / WIDE lanes sit on opposite sides there); through a bend it is
taking the other line through it (the INSIDE / WIDE pair are 20+ texels
apart in most bends). All compares and table reads; the rule costs ~1–2
lines on the turns it runs.

### 1.7 Pace you can predict

`tools/fgt/lines_model.py` repeats the follower's speed arithmetic tick for
tick from the blob and the car's AISPD, AITOP and acceleration row: a
rival's lap ALONE is a number the build knows (§3.3). That is what the
field-design tools should become (§5).

## 2. Cost

| | baseline | spike |
|---|---|---|
| ROM data | — | 13,946 B (claim 14,336); the ROM's free claim space falls 18,692 → 4,356 B |
| code (window 0) | 10,352 B free | 7,615 B free (+2,737 B: fgt_lines.asm and its hooks; the steering AI stays for the other circuits) |
| race work RAM | | +384 B (§1.4) |
| the five rivals, a tick (profiling build, stamps 7→8, NTSC, 120 s of each race) | mean 49.6–50.0 lines, 99th centile 53–54 | mean 30.4–32.7 lines (−38 %), 99th centile 46–50 |

## 3. Measurements

All on the cycle-accurate emulator, the frozen ROMs above.

### 3.1 Frame cost, GRAND CIRCUIT, whole races to the scene's end

`SF_REGION={ntsc,pal} python3 tools/fgt/frame_scan.py {5,11} --frozen DIR [--noline]`
(`--noline`: audit-8's pack driver, which never pulls out). Worst frame
before the flag, lines of 262 (NTSC) / 312 (PAL); none dropped anywhere.

| event | console | driver | baseline | spike | change |
|---|---|---|---|---|---|
| STREET CUP 3 (5) | NTSC | sweep | 218 | 217 | −1 |
| | NTSC | pack (`--noline`) | 229 | 208 | −21 |
| | PAL | sweep | **288** | **250** | **−38** |
| | PAL | pack | 282 | 250 | −32 |
| GRAND FINAL (11) | NTSC | sweep | 219 | 220 | +1 |
| | NTSC | pack | 229 | 219 | −10 |
| | PAL | sweep | 275 | 252 | −23 |
| | PAL | pack | **286** | **268** | **−18** |

After the flag (the run home): baseline NTSC 156–163, PAL 214–223; spike
NTSC 138–155, PAL 174–185. Dropped frames: none, before or after the flag,
in all sixteen races. (The 95 % bar is 248.9 / 296.4.) The saving shows on
the PAL two-tick frames, where the rivals' work is done twice; on NTSC the
worst frames are set by the cars' redraw and the streamer, not the rivals.
Measured on the build before the last two commits' changes (md5 `1eae70d2…`):
those change the rejoin's lean clamp (never reached within the bake's slope
limits) and the race SETUP (§3.9), not a racing frame.

### 3.2 What the rivals cost a tick

`python3 tools/fgt/rival_cost.py {5,11} --seconds 120 --frozen DIR [--noline]`
on the profiling builds (`make forge_gt FGT_DEFS="-D FGT_PROFILE"`).

| | STREET CUP 3, sweep | STREET CUP 3, pack | GRAND FINAL, sweep | GRAND FINAL, pack |
|---|---|---|---|---|
| baseline: the rivals, mean / p99 lines a tick | 49.6 / 53 | 49.6 / 53 | 50.0 / 54 | 50.0 / 54 |
| spike | 30.4 / 46 | 30.5 / 46 | 31.0 / 47 | 32.7 / 50 |
| baseline: the race tick + sound (stamps 0→1), mean / worst | 73.4 / 79 | 73.7 / 80 | 73.7 / 79 | 74.0 / 82 |
| spike | 54.3 / 88 | 54.5 / 83 | 54.8 / 83 | 56.6 / 83 |

About 19 lines a tick back on average — six lines (roughly a thousand CPU
cycles) a rival instead of ten. The worst single NTSC tick of the kernel is
1–6 lines DEARER (88 against 82): the start, when every rival is rejoining
its line from its grid slot at once (six byte multiplies more each) and the
station steps coincide; the frame scans (§3.1) show no frame of the race
dearer for it. One rival's tick by part (car 5, the profiling build's
stamps 9–15): its speed 1.0 line, the run, a station step (amortised), the
pass rule and maneuvers 2.3–2.6, placing it 2.5–2.7. The first build was 8–9
lines a rival (instruction counting had said 2–3: on this rail almost every
data access is to work RAM or a slow ROM bank, and HDMA takes a slice of
every line); the second moved everything that changes per station off the
tick (§4).

### 3.3 Determinism of pace

`python3 tools/fgt/lines_watch.py {5,11} --driver parked --laps 2 --frozen DIR`
(the player parked off the circuit, as `field_sweep.py --parked`; laps read
every frame) against `lines_model.predict` for each car alone on its line.

Flying laps (s), each rival, NTSC, the player parked (`--parked`):

| | car 1 | car 2 | car 3 | car 4 | car 5 (pole) |
|---|---|---|---|---|---|
| GRAND FINAL predicted alone | 70.95 | 70.80 | 68.03 | 66.00 | 61.02 |
| measured, parked | 70.93 | 70.78 | 68.03 | 66.00 | 61.02 |
| measured, in a race (sweep driver; laps 2–5) | 70.93–70.95 | 70.78–70.80 | 68.02–68.03 | 66.00 | 61.02 |
| STREET CUP 3 predicted alone | 86.47 | 87.07 | 82.22 | 79.52 | 74.53 |
| measured, parked | 87.08 | 87.05 | 82.22 | **82.23** | 74.53 |

Every car with clear road laps within 0.02 s of the prediction — no
calibration, no estimate corrections: the model IS the kernel's arithmetic.
Two STREET CUP 3 cars are slower than alone because they are held up, and
the tool shows by whom: car 1 (0.7 % quicker than car 2 alone, on the same
WIDE line) follows car 2; car 4 (DEFENSIVE, 3.4 % quicker than car 3 alone)
is quicker only in the bends, where its line shares car 3's strip of road,
and car 3 is quicker on the straights, so it follows all race. (Baseline,
for comparison: `field_estimate.py`'s calibrated estimate is within 0.1–2.2
% of the rivals' parked laps and 0.8–5.8 % for the pole cars, design §5.)

### 3.4 Grass

Variants with `surface_patches.py`'s GRAND CIRCUIT entry removed (the floor's
grass beside the two bends drives as grass again), both the baseline and the
spike: rivals' ticks with the floor under their centre (read from the
packed world and surface table, not CAR_SURF) on grass, sand or a wall.
`python3 tools/fgt/lines_watch.py {5,11} --driver {sweep,noline} --frozen DIR`.

Ticks each rival's centre was on grass, sand or a wall, cars 1 → 5, whole races (NTSC):

| race | baseline, patch removed | baseline, with the patch | spike, patch removed |
|---|---|---|---|
| GRAND FINAL, sweep driver (22,491 frames) | 488, 257, 33, **1,471**, 1,233 | 0, 0, 0, 41, 11 | **0, 0, 0, 0, 0** |
| GRAND FINAL, pack driver | 306, 265, 0, **1,573**, 278 | — | **0, 0, 0, 0, 0** |
| STREET CUP 3, sweep driver (14,027 frames) | 0, 0, 7, 13, 68 | 0, 0, 0, 0, 3 | **0, 0, 0, 0, 0** |
| STREET CUP 3, pack driver | 0, 0, 7, 50, 67 | — | **0, 0, 0, 0, 0** |

Zero, as targeted. (Each baked line is checked on the true floor at
build time — test 1 — and a follower on its line is on it; the only way off
is a shove, §3.6.) The patch (`art/fgt/tracks/surface_patches.py`, track 5)
is no longer needed by the rivals; it is kept in this branch because the
player drives those cells too (§5).

### 3.5 Passing

A pass here is a change of order between two rivals along the lap that
holds two seconds (`lines_watch.py`), and the kernel's own count of passes
made on another line and finished back home (`US_PASSN`). Each is checked
for the pair's boxes overlapping (fgtr_collide's test) from ten seconds
before to two after, and either car on grass, sand or a wall then.

| race (spike) | changes of order | baked passes | contact in a pass | off the road in a pass | rival-rival contact ticks, whole race |
|---|---|---|---|---|---|
| GRAND FINAL, sweep | 4 | 1 | 0 | 0 | 0 |
| GRAND FINAL, pack | 2 | 4 | 0 | 0 | 0 |
| STREET CUP 3, sweep | 9 | 3 | 0 | 0 | 0 |
| STREET CUP 3, pack | 9 | 3 | 0 | 0 | 0 |
| GRAND FINAL, parked | 4 | 1 | 0 | 0 | 0 |
| STREET CUP 3, parked | 7 | 3 | 0 | 0 | 0 |
| GRAND FINAL, parked, the pole car's top speed cut to 3.5 texels/tick (the test) | 25 | 2 | 0 | 0 | 0 |
| baseline GRAND FINAL / STREET CUP 3, sweep, with the patch | 0 / 0 | — | — | — | 0 / 0 |
| baseline GRAND FINAL, sweep, patch removed | 12 | — | — | 6 of the 12 (car 4 by on the grass) | 0 |

Where (STREET CUP 3, sweep): stations 4 and 8 (the start straight: cars
sorting out from the grid onto lines on different sides), 77 (Turn One),
333 and 351 (the East Hairpin and out of it), and on later laps 80–83 and
109–110 (car 1 takes the INSIDE line past car 2 through Turn One; car 2
comes back past on the straight after it once car 1 is home on WIDE). Most changes of
order are cars on lines already apart (no maneuver); the baked passes are
the ones the rule made. Screenshots of a pass (the camera put behind the
passer): `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/lines/sheet_pass.png`.

Passes are few because the fields have few overtakes in them (§3.3): a
car is rarely quicker than the one ahead where the lines let it by — the
MIDDLE line shares a strip with INSIDE in the bends and with WIDE on the
straights, so a car behind a MIDDLE car has a partner only part of the lap
(§5).

### 3.6 Rejoin

`python3 tools/fgt/lines_watch.py 5 --knock {straight,bend} --frozen DIR --shots DIR`:
the player put 12 texels beside rival 3 at station 400 (the back straight)
and 254 (the R 200 right-hander), steering into it.

| | straight (station 400) | bend (station 254, R 200) |
|---|---|---|
| shoved off its line | 19.0 texels (onto the grass: 49 ticks off the road) | 2.5 texels |
| rejoin chosen | FIRM (it was slowed under 4 texels/tick), 256 texels | FIRM, 64 texels |
| back on its line | 102 ticks (1.7 s) after the contact let go | 24 ticks |
| steepest crossing (offset change ÷ travel, per tick) | 0.156 | 0.063 |
| most off its line's heading | 6.6° | 3.5° |
| heading change in a tick against its line's | ≤ 0.26° | ≤ 0.48° |
| heading change in a tick (its line's own) | 0.26° (0°) | 2.44° (1.96°) |
| speed when free → back on line | 562 → 782 (2.2 → 3.1 texels/tick) | 678 → 678 (its pace) |
| speed fell while under its pace on the road | never | never |

The straight's offset (texels) every 8 ticks from the contact's end: 18.9,
18.6, 18.0, 16.9, 15.5, 13.8, 11.7, 9.4, 7.0, 4.8, 2.7, 1.1, 0.2, then 0 —
an S; its speed (8.8) at the same ticks 562, 562, 558, 559 (on the grass,
which drags every car), then 570, 601, 633, 658, 681, 704, 728, 751, 772. Screenshots
(`/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/lines/sheet_knock_straight.png`; pictures were taken every third frame,
and a screenshot runs the console one frame — paper cut — so the pictures'
race is not the measured one): the pink rival shoved onto the grass by the
white car noses back to its lane over the next second and a half.
`test_a_rival_shoved_off_its_line_eases_back_and_keeps_its_speed` holds
both rows.

### 3.7 Balance (not rebalanced)

`python3 tools/fgt/field_sweep.py {5,11} --laps --frozen DIR` (the sweep's
scripted driver in the stock class car).

| event | baseline (record, audit-8) | spike |
|---|---|---|
| STREET CUP 3 | 2nd; the leader 1.4–2.5 s ahead at the flag | **1st**; stock car flying laps 72.65–72.72 s, the leader 74.53 |
| GRAND FINAL | 2nd | **1st**; stock car 59.72–59.85 s, the leader 61.02 |

Not rebalanced (as asked). The followers are 2.6–5 % slower than the
steering rivals with the same cars and drivers: the leaders, 74.53 s against
the steering pole car's 71.95–72.45 in a race (STREET CUP 3), 61.02 against
59.2–59.7 (GRAND FINAL). The steering pole car held the inside at the CENTRE
line's speed — too fast for its radius, which is why it ran onto the grass
— and the baked inside line is honest for its own radius. The fields were
designed against the steering rivals and must be redesigned against the
followers; `lines_model.py` makes that exact (§5).

One existing test goes red for this reason, and is left red rather than the
field changed: `test_forge_gt_race_rules.py::test_every_field_is_on_the_
grid_in_its_measured_pace_order` — STREET CUP 3 parked laps, cars 1 → 5,
87.07, 87.00, 82.27, 82.27, 74.53: car 1 is quicker than car 2 alone (and
follows it), car 4 quicker than car 3 alone (and follows it). Every other
field (other circuits) is unchanged.

### 3.8 PAL / NTSC

`tests/test_forge_gt_lines.py::test_a_baked_race_is_tick_for_tick_the_same_on_either_console`:
fifteen seconds of STREET CUP 3, the throttle held from the back of the grid
into the pack; the whole cars block (but CF_PROG) and US_PASSN, every race
tick both consoles end a frame on: identical (passes; contact ticks > 0).
The pass rule runs on the race tick count, never the frame.

### 3.9 The race's setup

The race scene's enter runs over several frame periods under forced blank;
the witness (`US_LOAD_V`) reads a wrapped stamp on its last (audit-7 A7-4),
and the whole-race tests in `test_forge_gt_race_rules.py` count that stamp
as a frame. Clearing the 29 new car fields with the rest of the block (a
12-cycle loop over 174 more words) moved the SUNSET BAY stamp from 244 to
255 of 262 — over the 95 % bar — and two whole-race tests went red on a
circuit the spike does not touch. The fix: `fgtr_arm` clears only the
steering fields; `fgtl_arm` sets each follower's own (§1.4). After it the
stamp is 244 again on SUNSET BAY; on GRAND CIRCUIT the setup (five
followers' first stations) ends earlier in its last period and the stamp
reads 30. (`/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/lines/firstframe.py`, the first 40 frames of each race.)

### 3.10 The tests (`tests/test_forge_gt_lines.py`, about ten minutes)

Each was planted once with a one-line fault (restored by copy, the built
ROM's md5 back each time) and went red:

| # | test | reads | fault planted → red with |
|---|---|---|---|
| 1 | `test_every_line_is_on_the_tarmac_with_a_margin` | every line ± 6 texels on the circuit's floor (patch cells as grass); its drift | the line clip doubled and widened 8 texels → "9,951 of 40,296 samples off the tarmac" |
| 2 | `test_an_inside_line_is_slower_through_a_fast_bend_than_the_centre_line_was` | the blob's speed bytes for INSIDE against sqrt(A_LAT × its radius) and the centre line's speed | the line's speeds × 1.15 → "R 110: runs 2.80, limit 2.43" |
| 3 | `test_rivals_drive_exactly_where_their_lines_are` | every rival's CAR_X/FX/Y/FY every tick for 25 s against the kernel's arithmetic on the blob's bytes; the floor under it | `fgtl_dn` shifting 5 not 6 → "at (568,112,…), its line says (568,0,…)" |
| 4 | `test_a_circuit_without_lines_keeps_the_steering_rivals` | US_BAKED, the follower fields untouched, the rivals moving on SUNSET BAY | the switch on track 0 → "assert 1 == 0" |
| 5, 6 | `test_a_rival_shoved_off_its_line_eases_back_and_keeps_its_speed[straight/bend]` | the shoved rival's offset, heading and speed every tick | every rejoin over 64 texels → "crossed the road at 0.476 texel a texel" (the first version of the test, heading-only, stayed green: it now reads the offset's own slope) |
| 7 | `test_passes_are_made_on_another_line_without_touching` | order along the lap, the pair's boxes and the floor, US_PASSN | the strip of road 2 texels wide, not 14 → "rivals touched for 229 ticks" |
| 8 | `test_a_baked_race_is_tick_for_tick_the_same_on_either_console` | every car's whole state and US_PASSN per race tick, NTSC against PAL (`tests/fgt_lines_probe.py`) | the pass rule's turn on US_FRAMES not US_TICKS → "differ from tick 279 on" |

### 3.11 The suites on the final ROM (`e2ed499d…`), one module a process

    test_forge_gt_frontend.py    31 passed
    test_forge_gt_race_view.py   26 passed
    test_forge_gt_tuning.py      22 passed
    test_forge_gt_race_rules.py  1 failed, 20 passed   (the grid-order test: §3.7)
    test_forge_gt_audio.py        6 passed
    test_forge_gt_region.py      11 passed
    test_forge_gt_lines.py        8 passed
    test_fgt_tools.py 12, test_fgt_cars_convert.py 16, test_fgt_sky_convert.py 30,
    test_fgt_ui_convert.py 20, test_fgt_show_convert.py 60, test_fgt_tracks.py 44: passed

Gates: `make width-check tick-check time-check cleanroom map-check register
rail-registered` all exit 0. (There is no `zp-check` target in this tree;
the spike claims no direct page — its state is work RAM declared in
`state.toml`, and the allocator and `no_literals` ran clean in every build.)

## 4. What worked and what did not

**Worked**

* Following baked lines: the rivals drive exactly where the bake says
  (every tick, every rival, to the sixteenth of a texel — test 3), on the
  tarmac, at a pace the build can predict to 0.02 s a lap.
* The cost: 38 % less for the rivals on average; the dearest PAL frames 18–38
  lines cheaper on the two events (§3.1).
* Contact still feels like contact: the speeds meet in the middle, the
  rival is shoved across the road while the player leans on it, held 8
  ticks, then eases back on an S-curve and keeps its pace (§3.6).
* Passing and following with no rival-on-rival contact in any race.
* PAL / NTSC tick identity (§3.8).

**Did not work first time (and what was changed)**

* The first build cost 8–9 lines a rival a tick, only 20 % under the
  steering AI's 10: it did per tick what changes per station (the pace and
  its multiply, the catch-up, the waypoint search `fgtr_track`, four
  multiplies of the line's geometry). Rewritten: per tick two byte
  multiplies; per station two more and the table reads.
* Changing line by a fixed offset from the new line: lines cross between
  opposite bends, and three cars a race went 20 texels off the road there.
  Now carried between the two lines as they are (`fgtl_ddiff`).
* A car in the way was judged by its line number: two different lines that
  share a strip of road (INSIDE and DEFENSIVE) let a car run into another.
  Now judged by the strip of road (`fgtl_across`), and a car that cannot
  pass follows.
* A deadlock: a passer giving way to the car it was passing while that car
  followed the passer — both stopped. Now a car never follows its passer,
  and the yield is per tick with a floor.
* Clearing the follower fields with the rest of the cars block made the
  race's setup longer and moved the setup frame's wrapped load stamp past
  the 95 % line in the whole-race tests on SUNSET BAY (§3.9). With those
  fields no longer cleared, a contact between two steering rivals read a
  follower field (the right of travel) before checking for a follower — the
  frontend test's uninitialised-read check caught it; the contact path now
  reads nothing of a follower's unless the circuit has lines.

**Limits found**

* Few passes: the fields hold few overtakes, and with four lines on a
  48-texel road the MIDDLE line has no partner for much of the lap.
* At the start every rival crosses from its grid slot to its line (the pole
  car from the left to the INSIDE line's right lane): no contact measured,
  but it is visible.
* The heading steps in quarter stations (up to 3.5° at a time in the
  tightest hairpin): finer than the sprite's 64 views, so not seen.
* A rival's CAR_SPD is centre-line texels a tick; on the inside of a hairpin
  it moves up to 20 % less road than that. Only contact (the speeds meet)
  reads it as a speed.

## 5. Recommendation and rollout

**GO WITH CHANGES.** The idea delivers what the owner asked for and gives
cycles back: rivals that never leave the road, nudge back without hard
turns, keep accelerating, pass on another line without touching, at a pace
the build knows — for 38 % less CPU on average. It is not ready to replace
the steering AI on all six circuits as it stands, for three reasons, each
with a plan:

1. **ROM.** This format is 13.9 KB for GRAND CIRCUIT, about 15 bytes per 16
   texels; all six circuits (68,104 texels) would be ~64 KB, and the ROM has
   4.4 KB of claim space left (18.7 KB before the spike). Before rollout:
   (a) shrink the format — the centre line's positions as one heading byte
   a station plus a checkpoint every 16 stations (−3 KB a circuit), STWP
   derived from WPST (−1.7 KB), three lines instead of four with the passing
   byte per pair (§1.3: MIDDLE is the one that blocks): ~8 B per 16 texels,
   ~34 KB for six; (b) reclaim: the old path blob (15 KB) once the player's
   waypoint tracking reads stations; the two spare sky slots (16 KB,
   `pack.py`'s "six themes + two spare"); windows 126–127 (64 KB, readable
   at $FE/$FF but outside the allocator's claims). Decide this first.
2. **The fields.** Redesign every event against the followers with
   `lines_model.py` (exact for clear road; then `lines_watch.py --parked` to
   see who holds whom up). The field-design tools become: the bake's lines
   + `lines_model.predict` per car and driver (no EVENT_BIAS / PLAYER_BIAS /
   LEADER_BIAS — they existed because the estimate was not the kernel);
   `field_sweep.py --laps` stays for the stock car's place (its driver is
   still physics); the grid order test reads the model's order.
3. **Passing.** Bake a passing window for every pair of lines (not one
   partner per line), and shape the lines so that each has a partner on the
   other side of the road for most of the lap; add a start maneuver (or
   grid slots on the lines' sides) so the field does not cross at the green.

Rollout, circuit by circuit (GRAND CIRCUIT is done): bake (lines_bake.py
gains each circuit's line shapes; the bake's tarmac check with every surface
patch removed must be zero), set `BAKED` / `FGT_LN_TRACK` to a per-track
table (one blob, fixed strides, like the paths), rebalance the circuit's
events, then delete: `fgtr_ai`, `fgtr_line`, `fgtr_geo`, `US_LGEO` (2.5 KB
of work RAM), `CF_LANE/LINE/LWP/LDX/LDY`, `AI_LINE_BY_CAR`, and the surface
patches once the player no longer needs them (they make grass grip like road
for the player too — keep or drop is a feel decision for the owner).

Tests that change: `test_rivals_keep_their_lanes_and_take_their_drivers_
lines_through_bends` (SUNSET BAY lanes) → `test_rivals_drive_exactly_where_
their_lines_are` per circuit; `test_every_field_is_on_the_grid_in_its_
measured_pace_order` → the model's order, checked parked; `test_the_catch_
up_only_slows_a_rival...` → on a follower (the catch-up is the same
arithmetic, once a station); the region probe's tick-identity races → one
baked circuit (done here); `test_fgt_tracks` gains every circuit's lines on
its floor. The race_rules whole-race tests count the setup frame's wrapped
stamp (audit-7 A7-4); that should be fixed in the witness, not dodged.

What an audit should check: the lines on the true floor with every patch
removed (all circuits); the kernel replica test exact every tick; PAL /
NTSC identity on a baked circuit with contact; whole-race frame scans with
both drivers on every changed event; the rivals' cost with the profiling
stamps (and the start's worst tick); parked laps against the model; a
passing scenario with no contact; knocks on a straight and in a bend
measured WITHOUT screenshots; the ROM budget; each event's balance with the
bracket drivers after the redesign.
