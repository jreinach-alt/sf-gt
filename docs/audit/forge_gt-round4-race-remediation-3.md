# SUPERFORGE GT — round 4, the race side: remediation-3

The orchestrator's three binding decisions after remediation-2
(`docs/audit/forge_gt-round4-race-remediation-2.md`), on branch
`claude/fgt-round4-race2` from `a72b6c3b`:

1. **Rivals pass the player's car when genuinely quicker**, by the rule they
   let each other by — held behind it ~45 turns, measurably quicker, a clear
   passing window; no contact, no off-road, give up after no gain, no retry
   loop; never bolder than rival-rival passing, never through the player's
   car; the player's car never asked to lift. Then the NORMAL sweep and the
   pack driver re-run, the movement reported, no field redesigned.
2. **Frame headroom**: the worst whole-race PAL frame back to ≤ 290 of 312
   (93 %) with margin after item 1, by making the per-turn checks cheaper —
   measured, not guessed.
3. **The two plants that stayed green** (the give-up record off; N8's guard
   off): constructions that make each matter, in the tests, each plant red.

Every number below was measured on the cycle-accurate emulator (Mesen2, the
lockstep core), each emulator process with its own `SF_MESEN_HOME`, never
more than two of this sprint's at once (a token-capped queue). Scratch tools
are `<scratch>/bin/…` and not committed; the constructions that matter are
the committed `tests/fgt_lines_cases.py` (`pslow`, `pabrt`, `plet`).

| build | what | ROM md5 |
|---|---|---|
| base | remediation-2's final (`a72b6c3b`) | `30414da777a8d4ddba0e861a4191b166` |
| k1 | the player's car's station tracked every tick (four byte multiplies); `fgtl_prel` from it; passing it | `5ed3fb88049c8297e380a92a08bd3693` |
| k2 … k5 | the tracker measured a tick in four along and a tick in four across, carried on by its speed between; the tarmac margin; a pass on the player's car only by the let-by's rule | — |
| k6 | `8261cd03`: the player's car followed from seven stations, braked for at twice the rate, followed straight in front inside a car's length; `fgtl_pway` every turn | `0db468b9f0974a6820b432366fe5492c` |
| k7 | `16c17f74`: a lost player's car found again only where it is (§1.1) — the race-rules suite on k6 caught it | `b25d796b4a78796e4ee7d2edb22421b4` |
| k8 | `8f06a9df`: a pass begun on another car keeps the give-up record (§1.2) — the lines suite on k7 caught it | `b9c6bb1231b2543e5bb2db7e8a261cec` |
| **k9 = fin** | `e2773230` (later commits are docs): a merge's give-way speed restored — an anonymous label added in k1 had taken the merge branch's `bra :++` (§1.5) | **`0b7db690cbe4db276c71d5ef9f719ebe`** |

## 1. What changed (`engine/features/fgt_race/fgt_lines.asm`, `fgt_race.asm`)

### 1.1 The player's car on the lap

Remediation-2 placed the player's car against each follower's own station on
every look (`fgtl_prel`: its point less the centre line's there, projected on
the follower's tangent and normal — four byte multiplies a look, so
`fgtl_pway` ran only every other turn). A rival could not pass a car it had
no station for. Now the player's car has one:

- `fgtl_ptrack` (:2423, called from `fgtr_car` after the player's car moves,
  `fgt_race.asm:889`): car 0's station, tracked in the follower fields the
  player's car never used (CF_ST, CF_SF, CF_PX0/PY0 the centre there, CF_NX/NY
  the right of travel, CF_QX/QY its point less the centre's, CF_D16 across,
  CF_LN the line it is nearest, CF_HIT lost). On a tick `FGT_LN_PALONG` (1 mod
  4) its run along the road (two byte multiplies: a station's length on, the
  next station — up to two a measure; 8 texels behind, the one before); on a
  tick `FGT_LN_PACROSS` (3 mod 4) across it (two more); between, its run
  carried on by its speed (CF_SF += CF_SPD). A PAL frame's two ticks hold at
  most one of the two measures. 128 texels off the centre on an axis it is
  lost (no rival sees it) and looked for again from its waypoint's station
  every 16 ticks (`fgtl_pfind`; a rescue marks it lost, `fgtl_rescued`,
  rather than walking on the rescue's own dear frame) — found only if its
  point is within reach of that station (k7). On k6 it was called found on
  the seat alone: a car parked off the circuit was, for that tick in 16, a
  car at rest on the road's centre at its waypoint, rivals braked for it,
  and the parked runs' car 4 lost 5 s a lap (ROOKIE CUP 1–3 out of their
  pace order: `test_every_field_is_on_the_grid_in_its_measured_pace_order`
  red on k6, `22 run: 1 failed, 21 passed`; on k7 ROOKIE CUP 1–3's parked
  flying laps are back in order, 60.20 / 59.20 / 57.33 / 56.07 / 55.00 and the
  like). Seated on its
  grid slot's station at setup (`fgtl_arm` :419, `fgtl_pseat` :2669).
- Checked against an independent search on the ROM's geometry (every frame of
  30 s of ROOKIE CUP 3 with the sweep's driver, the slab whose station holds
  the player's point, `<scratch>/bin/ptrack.py`): the tracked station right on
  1,766 of 1,800 frames, the station either side at a boundary on the rest
  (22 and 12); the run into it within 0.43 texel on average (9.9 at worst, in
  a slide); across within 1 texel. (A first version that did not carry the
  run on through the across tick lagged by a tick's travel: 164 frames a
  station behind — found by this probe, fixed before k3.)
- `fgtl_prel` (:2794) now reads the two stations (no multiply), four behind
  to seven ahead; `fgtl_prelc` (:2827) the tracked across (`fgtl_pacr`
  :2728). `fgtl_pfront`, `fgtl_pstrip` and `fgtl_pway` are unchanged in what
  they decide.

### 1.2 Passing it (decision 1)

- `fgtl_meas` (:3079) counts the player's car as the car directly ahead like
  any other (CF_PCAR = 1), its "pace" there its SPEED (:3155: it has none
  other) — the same running mean CF_PACC.
- `fgtl_pass` (:3603): when `fgtl_seek` leaves the player's car as the car in
  the way (in this car's strip, not waiting to rejoin beside it), `@pl`
  (:3780): on a line (not a lane), two or three stations behind it, quicker
  here than its speed by `FGT_LN_PASS_DV` — then the rivals' own path from
  `@held` (:3813): held up a turn more, and a pass only by the let-by's rule
  (`fgtl_asks`: held up `FGT_LN_PATIENCE` turns behind the car it measures
  against, CF_PACC over twice its pace; for car 0 no `fgtl_pfront`, :3225),
  against the line the player's car is nearest (`fgtl_pline` :2740), the
  window long enough at its pace over the player's speed with no lift added
  (`fgtl_reach`), that line's strip clear from a station behind
  (`fgtl_clearx`) and of the player's car (`fgtl_pstrip`). Never bolder than
  a rival-rival pass: an unasked pass on a rival needs only to be quicker
  here; on the player's car it must be asked-for quality.
- **The give-up record kept** (k8). CF_ABRT held both the record of a pass
  given up on and, from a pass's start, that pass's window: so beginning a
  pass on ANY car wiped the record, and getting by any car cleared it. With
  the player's car now passable the GRAND FINAL's reversed field had car 4
  give up on car 5 twice with the road clear (the let-by test red on k7:
  `1 failed, 24 passed`). The running pass's window is kept in CF_PGAP's
  high byte (its low byte the gap at the last check, signed); CF_ABRT is
  written only on a give-up and cleared only when a pass gets by the car it
  names (`fgtl_homed`). (That race's two give-ups on car 5 stand on k8 too:
  windows 69 asked, then 174 unasked — a longer window, which the record
  allows; the test now reads that rule, §5.)
- The player's car never lifts: no eighth in the window, and the
  lift is never renewed on car 0 in `@passing`. A give-up records CF_ABRT as
  on a rival, always with ABRT_PUSH (every pass on car 0 is asked), so it is
  never retried on a window no longer while in touch. A passer already ahead
  of the player's car carries on rather than drop back in front of it; one
  level or behind drops back if the player's car is on its line (`@lmr`
  :4123, `fgtl_pline` refreshed there). `fgtl_tick`'s give-way speed under
  car 0 is its speed, level or not (`@ylvl` :1241).

### 1.3 Never through it (found by the held-car construction)

The first held-car runs on k5 found a rival rear-ending the player's car
slowed in a GRAND CIRCUIT bend (186 contact ticks): it saw the car only
within four stations, every other turn, braked at the line's rate, and
inside a car's length treated it as "beside" (remediation-2's knock rule)
and held its speed into it. Now (`fgtl_pway` :2858): the player's car is
followed from up to `FGT_LN_PSEE` (7) stations, closing in — at two its
speed, further a quarter texel a tick over it a station (`FL_FAR`, CF_FOL
bits 8–10; `fgtl_tick @fsame` :1305) — braked for at twice the line's rate
whatever the distance (`@hard` :1396), and straight in front (within
`FGT_LN_PNOSE`, 9 texels across) inside a car's length it is followed (FL_CLOSE,
:2932) — beside it (overlapping, further across) the knock rule stands.
`fgtl_pway` runs on every turn (`fgtl_seek`: its look costs no multiply).

### 1.4 The frame cost (decision 2)

An accumulating profile (scratch `profacc.py`: each part's scanlines summed
over a frame's ticks into US_PROF; the stamps themselves add ~6 lines) of
ROOKIE CUP 3 with the pack driver on PAL, the dearest race, showed the start's
two-tick frames spending 47–52 lines in `fgtl_place` alone: every car on its
lane a few sixteenths off it, or easing back onto a line, read the floor
under it every tick (`fgtr_surface`), and its right of travel was lerped on
straights where it does not change. So:

- `fgtl_place` (:1584): a follower nearer its line than `FGT_LN_TARMAC` (6
  texels) is on the road without reading the floor (:1724) — the bake keeps
  every line and lane and six texels either side on the circuit's tarmac
  (`test_every_line_and_lane_is_on_the_tarmac_with_a_margin`), and of a
  follower's surface only grass and sand count (`fgtl_tick`); and the right of
  travel's change is not lerped when it is zero (a straight).
- The player's car's station tracked once for all rivals (§1.1) instead of
  four multiplies a look.

Profile, frames of the start (with the stamps' own cost): `fgtl_place` 47–52
lines a two-tick frame on base → 37–39 on fin; the rivals' ticks 107–128 →
101–114; the tracker 2–4. §3 has the whole-race scans.

### 1.5 A regression of my own, found and undone (k9)

The give-way speed under the player's car (`fgtl_tick @ylvl`, §1.2) was
first written with an anonymous `:` label between the merge branch's
`bra :++` and its target, so on k1–k8 a merge giving way dropped back under
the other car's pace less `FGT_LN_YIELD` (1 texel a tick) instead of less
`FGT_LN_CLOSE` (a quarter). ca65 warned ("No reference to unnamed label");
the build passed. Named labels now; a scratch checker (`<scratch>/bin/
anoncheck.py`: every anonymous-label reference of `a72b6c3b`'s
`fgt_lines.asm` and `fgt_race.asm` that is unchanged resolves to the same
line) finds no other: 118 and 82 references, none moved. Every result in
this record is from k9 unless a build is named.

## 2. Passing the player's car (decision 1), measured

### 2.1 The constructions (`tests/fgt_lines_cases.py`)

`Held`: the player's car put every frame on a baked line's point (lines_model,
as `fgtl_place` puts a follower) at its station and fraction, run on at a set
speed, its heading the chord's, CF_SPD and CF_AITOP that speed, its waypoint
the last one passed, finished (CF_PLACE: nobody eased) — the kernel left to
find it on the lap itself. `pslow EVENT straight|bend`: after 20 s with the
player parked, held on the quickest rival's own line (INSIDE) at 0.6 of that
rival's pace there, eight stations ahead of it, at the start of the circuit's
longest straight or of its curviest stretch of 24+ stations where no other
line stays apart from INSIDE for `FGT_LN_PASS_WIN` cells (the rival must
follow through it). Read every frame: CF_FOL / CF_PASS of every rival, its
place along the lap against the held car's, at each pass on car 0 as it
begins the bake's window for the pair there and how near across any rival is
to the passing line (one behind to five ahead) and the held car's line;
contact from the kernel's hold, by spell; the floor under every rival.

### 2.2 Results (the case runs on k6, repeated on k9 to the tick for the chosen rival; the suite's own run is §5)

| construction | caught (s after put; the held car's station) | the stretch with no window ahead of it | pass on car 0 began | by (four stations ahead, home) | contact | off road |
|---|---|---|---|---|---|---|
| ROOKIE CUP 3, straight (station 526+120) | 0.1 s; 526 | none | 4.5 s later, window 137 cells, its strip 16 texels from the held line, no rival there | **9.6 s** after catching | 0 | 0 |
| ROOKIE CUP 3, bend (240+52, turning 141/256) | 0.15 s; 242 | 50 stations, 11.8 s | 14.5 s later at station 310 (window 255) — it followed through the stretch | **19.7 s** after catching | 0 | 0 |
| STREET CUP 3, straight (784+128) | 1.9 s; 806 | none | 4.7 s later, window 56 | **9.4 s** | 0 | 0 |
| STREET CUP 3, bend (482+132, turning 317/256) | 0.15 s; 482 | 132 stations, 22.5 s | 23 s later at station 614 (window 174), where the stretch ends | **30.7 s** | 0 | 0 |

The next rivals that caught the held car got by the same way (ROOKIE CUP 3
straight: rival 4 in 11.3 s, rival 3 in 8.7 s; STREET CUP 3 bend: rival 4
in 29.6 s through 90 stations of no window). Every pass on car 0 began on a
window of 56 cells or more, its line's strip clear of every rival and 16–22
texels from the held car's line. Before (base): the rival followed the held
car for the whole construction and never got by (the plant `ppass_off`
reproduces it: §5.1).

On k5 (before §1.3) the STREET CUP 3 bend construction had the rival run into
the held car for 186 ticks; on fin, none in any construction.

### 2.3 In a race: the NORMAL sweep (no field changed)

`tools/fgt/field_sweep.py E --laps --frozen <fin>`, the sweep's driver, the
stock class car, a fresh career (the back of the grid); the leader's flag
against the player's (+ = ahead). Before: remediation-2 §5 (its final build).

| event | before | after (fin) |
|---|---|---|
| ROOKIE CUP 1 | 2nd, 113.0 s, +0.77 | 2nd, 113.0 s, +0.75 |
| ROOKIE CUP 2 | 2nd, 148.2 s, +0.92 | 2nd, 148.2 s, +0.92 |
| ROOKIE CUP 3 | **1st**, 143.4 s, −0.23 | **1st**, 143.4 s, −0.23 |
| STREET CUP 1 (NEON HARBOR) | 2nd, 224.2 s, +36.80 | 2nd, 224.1 s, +36.73 |
| STREET CUP 2 | 2nd, 128.9 s, +1.22 | 2nd, 128.8 s, +1.22 |
| STREET CUP 3 | **1st**, 219.9 s, −1.55 | **1st**, 219.9 s, −1.57 |
| PRO TROPHY 1 | 2nd, 175.1 s, +1.35 | 2nd, 175.1 s, +1.35 |
| PRO TROPHY 2 | 2nd, 148.6 s, +0.90 | 2nd, 148.7 s, +0.90 |
| PRO TROPHY 3 (NEON HARBOR) | 2nd, 252.3 s, +29.02 | 2nd, 252.5 s, +29.17 |
| WORLD GP 1 | 2nd, 185.0 s, +0.77 | 2nd, 185.0 s, +0.77 |
| WORLD GP 2 | 2nd, 263.4 s, +0.73 | 2nd, 263.4 s, +0.73 |
| GRAND FINAL | 2nd, 363.2 s, +0.65 | 2nd, 363.3 s, +0.67 |

The pack driver (`--driver noline`: never pulls out), before → after:
ROOKIE CUP 1 3rd (leader +0.93) → 3rd, 114.8 s, +0.93; ROOKIE CUP 3 2nd
(+1.00) → 2nd, 144.9 s, +1.02; STREET CUP 3 **1st** (−2.47) → **1st**,
220.3 s, −1.72; PRO TROPHY 1 **1st** (−0.07) → **1st**, 173.5 s, −0.03;
WORLD GP 1 2nd (+0.75) → 2nd, 184.8 s, +0.73; GRAND FINAL 2nd (+0.60) →
2nd, 363.0 s, +0.60.

**Did the 2nd-place rule come back by itself? No** — on ROOKIE CUP 3 and
STREET CUP 3 the stock car with the sweep's driver still wins, by the same
margins. The leader there is NOT quicker than that car over a flying lap: on
ROOKIE CUP 3 its laps are 46.93 / 47.77 against the stock car's 46.77 /
46.75, on STREET CUP 3 73.18 / 73.67 against 72.02 / 72.35 (the leader's
alone, `lines_model`: 46.93 and 73.18). Where it is held behind the player's
car it is quicker there — on the straights — and the kernel says so
(`<scratch>/bin/lead.py`, every half second: ROOKIE CUP 3's car 5 follows
car 0 for the last 22 s, CF_HELD 255, CF_PACC 3,600–3,900 against a threshold
of 1,820; STREET CUP 3's for 1,900 frames, genuinely quicker on 1,592 of
them) — but the sweep's driver runs in the middle of the road, between the
lines: all three lines within 8–12 texels of it, so no passing line's strip
(14 texels, `FGT_LN_SEP`; two cars' boxes are 18 apart) is clear of it, and
the window against the line it is nearest is 0–20 cells; by the rule it
follows. Before N4 the leader got by through contact. So the cause was not
only the stuck leader: on these two events the stock car out-paces the field's
leader over a lap, and the sweep's driver's line leaves no room to pass it
cleanly. The fields are being redesigned (the tuning model); these are its
inputs, as before.

## 3. Frame cost (decision 2)

`tools/fgt/frame_scan.py E [--noline] [--hard] [--last 1] [--rocket] --frozen
<k9>`, whole races green → flag → run home, every frame, `SF_REGION` ntsc /
pal, each on both consoles; "sweep" the sweep's driver, "pack" `--noline`.
Before: remediation-2 §6 (its final build; "—" where it ran that console
only). After the flag in brackets.

| event (circuit) | driver | level | grid | rocket | NTSC before → after (of 262; after the flag) | PAL before → after (of 312; after the flag) | dropped |
|---|---|---|---|---|---|---|---|
| STREET CUP 1 (NEON HARBOR) | sweep | NORMAL | back | yes | 225 → **217** (82.8 %; 154) | 274 → **262** (84.0 %; 199) | 0 |
| STREET CUP 1 (NEON HARBOR) | pack | NORMAL | back | — | — → **221** (84.4 %; 154) | 283 → **273** (87.5 %; 194) | 0 |
| STREET CUP 1 (NEON HARBOR) | sweep | HARD | pole | — | — → **195** (74.4 %; 166) | 259 → **250** (80.1 %; 213) | 0 |
| STREET CUP 1 (NEON HARBOR) | pack | HARD | back | yes | 223 → **226** (86.3 %; 172) | 269 → **259** (83.0 %; 198) | 0 |
| STREET CUP 1 (NEON HARBOR) | sweep | NORMAL | pole | yes | 192 → **193** (73.7 %; 155) | — → **241** (77.2 %; 201) | 0 |
| ROOKIE CUP 3 (SAKURA RING) | sweep | NORMAL | back | yes | 228 → **222** (84.7 %; 157) | 280 → **267** (85.6 %; 214) | 0 |
| ROOKIE CUP 3 (SAKURA RING) | pack | NORMAL | back | — | — → **224** (85.5 %; 171) | 295 → **282** (90.4 %; 207) | 0 |
| ROOKIE CUP 3 (SAKURA RING) | sweep | HARD | pole | — | — → **188** (71.8 %; 160) | 246 → **237** (76.0 %; 213) | 0 |
| ROOKIE CUP 3 (SAKURA RING) | pack | HARD | back | yes | 228 → **221** (84.4 %; 159) | 267 → **258** (82.7 %; 210) | 0 |
| ROOKIE CUP 3 (SAKURA RING) | sweep | NORMAL | pole | yes | 178 → **179** (68.3 %; 163) | — → **229** (73.4 %; 203) | 0 |
| ROOKIE CUP 2 (PINE RIDGE) | sweep | NORMAL | back | yes | 219 → **213** (81.3 %; 161) | 280 → **268** (85.9 %; 208) | 0 |
| ROOKIE CUP 2 (PINE RIDGE) | pack | NORMAL | back | — | — → **218** (83.2 %; 164) | 293 → **268** (85.9 %; 220) | 0 |
| ROOKIE CUP 2 (PINE RIDGE) | sweep | HARD | pole | — | — → **185** (70.6 %; 160) | 242 → **242** (77.6 %; 214) | 0 |
| ROOKIE CUP 2 (PINE RIDGE) | pack | HARD | back | yes | 222 → **215** (82.1 %; 159) | 284 → **272** (87.2 %; 201) | 0 |
| ROOKIE CUP 2 (PINE RIDGE) | sweep | NORMAL | pole | yes | 177 → **181** (69.1 %; 160) | — → **218** (69.9 %; 194) | 0 |
| STREET CUP 3 (GRAND CIRCUIT) | sweep | NORMAL | back | yes | 217 → **215** (82.1 %; 153) | 276 → **264** (84.6 %; 192) | 0 |
| STREET CUP 3 (GRAND CIRCUIT) | pack | NORMAL | back | — | — → **212** (80.9 %; 150) | 278 → **267** (85.6 %; 197) | 0 |
| STREET CUP 3 (GRAND CIRCUIT) | sweep | HARD | pole | — | — → **198** (75.6 %; 158) | 239 → **251** (80.4 %; 197) | 0 |
| STREET CUP 3 (GRAND CIRCUIT) | pack | HARD | back | yes | 217 → **215** (82.1 %; 150) | 271 → **275** (88.1 %; 195) | 0 |
| STREET CUP 3 (GRAND CIRCUIT) | sweep | NORMAL | pole | yes | 173 → **177** (67.6 %; 155) | — → **228** (73.1 %; 191) | 0 |

**The worst PAL frame: 295 → 282 of 312 (94.6 % → 90.4 %)** — ROOKIE CUP 3
with the pack driver from the back, the start's two-tick frame 3.4 s after the
green, the same frame as before (frame 203; its next dearest 260). PINE RIDGE
with the pack driver, the race that rose most in remediation-2 (261 → 293),
is 268. NTSC worst 226 of 262 (86.3 %, STREET CUP 1 pack HARD). 40 races, none
dropped a frame before or after the flag. The 8-second scan of the binding
race on each kernel step: base 295, k1 (the tracker every tick) 297, k2 (a
tick in four, the tarmac margin) 282, k6 282; the whole race on k9 282.

The merge stress (PINE RIDGE, B + LEFT held from the green into the merging
field, 30 s, PAL with the frame phase poked 0–4; B + RIGHT; NTSC; mid-grid
with a rocket start; pole with a rocket, steering into the nearest rival —
`<scratch>/bin/fscan.py`), before (remediation-2) → after:

| run | before | after (k9) | dropped |
|---|---|---|---|
| B + LEFT, phase 0 | 266 | 253 of 312 (81.1 %) | 0 |
| B + LEFT, phase 1 | 277 | 264 (84.6 %) | 0 |
| B + LEFT, phase 2 | 281 | 268 (85.9 %) | 0 |
| B + LEFT, phase 3 | 279 | 268 (85.9 %) | 0 |
| B + LEFT, phase 4 | 283 | 271 (86.9 %) | 0 |
| B + RIGHT, phase 2 | 279 | 266 (85.3 %) | 0 |
| B + LEFT, NTSC | 222 of 262 | 217 of 262 (82.8 %) | 0 |
| mid-grid, rocket, B + LEFT, phase 2 | 261 | 252 (80.8 %) | 0 |
| pole, rocket, ramming, phase 2 | 227 | 218 (69.9 %) | 0 |

**PAL / NTSC tick identity:** `test_forge_gt_lines.py::test_a_race_is_tick_for_tick_the_same_on_either_console`
and the region suite pass on k9 (§5); the tracker's measures are keyed to the
race tick (US_TICKS), not the frame, so a PAL two-tick frame runs the same
ticks as two NTSC frames.

## 4. The give-up record and N8's renewal (decision 3)

Remediation-2's plants of these stayed green because no construction reached
them (its §8). With the player's car passable and holdable:

- **The give-up record** (`fgt_lines_cases.py pabrt 2`): the held car on
  ROOKIE CUP 3's longest straight; while the rival's pass on it runs, the held
  car keeps level with the rival (its speed), so the pass gains nothing and
  gives up; while the rival drops back the held car keeps a little ahead (it
  is never let by, nor lost: in touch on every frame, gap 2.9–7.0 stations).
  On fin: two passes in 130 s — on a window of 137 cells (given up, CF_ABRT
  `$8911`: window 137, car 0, asked) and then on 248 (given up). With the
  record off (`bcc @new` → `bra @new`) the same race tries 248 again 51 s later
  (`<scratch>/frozen/v_noabrt`: attempts 137, 248, 248).
- **N8's renewal** (`plet 11`): the GRAND FINAL's reversed field, the player
  parked; when the first let-by runs (car 5 lifting for car 4 at 17.2 s), the
  player's car put 40 texels behind the lifting car along its heading and held
  there at its speed. On fin the kernel has it on the lap 2 ticks later and the
  lifting car's run with it just behind is **5 ticks**; with the renewal's
  guard off (`jsr fgtl_pfront` → `clc` in `@passing`) **362 ticks** (the whole
  let-by).

## 5. Tests, plants, suites, gates

### 5.1 New and changed tests, what they read, and the plants

Plants: one change in a copy of the tree (`git archive` of `e2773230`),
`<scratch>/bin/plant.py`: the clean md5 first, the plant, the named test (one
pytest process, which builds), the file restored byte for byte and touched,
the clean md5 again — each "restored (bytes identical: True); ROM md5
0b7db690… == clean". Run on k9 (and on k8 before it, the same three results).

| test | new / changed | reads | plant → result |
|---|---|---|---|
| `test_forge_gt_lines.py::test_a_quicker_rival_gets_past_the_players_car_held_slower` [2-straight], [2-bend], [5-straight], [5-bend] | new (decision 1) | `fgt_lines_cases.py pslow`: CF_FOL / CF_PASS of every rival every frame and its place along the lap against the held car's; at each pass on car 0 as it begins the bake's window for its new line and the held line there (lines_model), how near across any rival is to the passing line (CF_D16 / CF_LAT, one behind to five ahead) and the held line; the kernel's contact hold by spell; the floor under every rival. Asserts: caught in the stretch it was put in; every pass on car 0 on a window ≥ `FGT_LN_PASS_WIN`, its strip ≥ 14 texels from every rival and from the held car; by (four stations ahead, home) within `PLAYER_PASS_BY` (15 s) of the held car's time through the stretch with no window; no contact a rival made (behind, level, within 5 texels ahead, or cutting in); none off the road | `ppass_off` — `fgtl_pass @seek`'s `bne :+ / jmp @pl` → `bra :+`: [2-straight] **red**, `rival 5 (caught at 0.1 s, station 520) never got by` |
| `…::test_a_pass_given_up_on_the_players_car_is_not_tried_again_on_a_window_no_longer` | new (decision 3, the record) | `pabrt 2`: each pass on car 0 as it begins with the bake's window, each give-up (CF_PASS's yield bit), the rival's gap to the held car every frame (in touch: −2..24). Asserts in touch throughout, a give-up and a retry happened, and after a give-up the next pass is on a longer window | `abrt_off` — `bcc @new ; (a longer window: try again)` → `bra @new`: **red**, `a pass given up on a window of 248 cells (at 39.5 s) was tried again on one of 248 (at 91.2 s)` |
| `…::test_no_lift_is_renewed_with_the_players_car_just_behind_the_lifting_car` | new (decision 3, N8) | `plet 11`: CF_HIT of car 0 (on the lap), the lifting car's CF_LET every tick and the player's car along its tangent (CF_NX/NY) and across. Asserts the player's car is on the lap within 20 ticks and the lift with it just behind runs no more than that plus 12 ticks | `pfront_off` — `@passing`'s `jsr fgtl_pfront` → `clc`: **red**, `rival 5 lifted with the player's car just behind it for 362 ticks` |
| `…::test_only_a_quicker_rival_asks_to_be_let_by_and_none_tries_again_and_again` [11-4], [1-2] | changed | `swap` now also records each pass as it begins (the bake's window, asked or not); the give-up assertion is the record's own rule (after a give-up with the road clear the next pass on that car is on a longer window or asked when that one was not), at most two a pair — it was "at most one a pair", which the rule does not promise and which failed on k7 for a retry on a longer window (§1.2) | (the record's plant is above) |

### 5.2 Suites (k9, `0b7db690…`, one module a process, its own `SF_MESEN_HOME`, at most two at once; each log records the md5 before and after: both `0b7db690…`)

| module | result |
|---|---|
| test_forge_gt_race_rules | `22 passed in 1440.82s (0:24:00)` |
| test_forge_gt_lines | `25 passed in 3699.11s (1:01:39)` |
| test_forge_gt_round4 | `30 passed in 1386.95s (0:23:06)` |
| test_forge_gt_race_view | `26 passed in 508.05s (0:08:28)` |
| test_forge_gt_tuning | `22 passed in 506.99s (0:08:26)` |
| test_forge_gt_region | `11 passed in 633.54s (0:10:33)` |
| test_forge_gt_frontend | `31 passed in 198.66s (0:03:18)` |
| test_forge_gt_audio | `7 passed in 191.20s (0:03:11)` |
| test_fgt_tools | `15 passed in 133.98s (0:02:13)` |
| test_fgt_cars_convert | `16 passed in 5.99s` |
| test_fgt_sky_convert | `30 passed in 4.77s` |
| test_fgt_ui_convert | `20 passed in 3.19s` |
| test_fgt_show_convert | `60 passed in 10.23s` |
| test_fgt_tracks | `44 passed in 25.18s` |

**359 passed, 0 failed** (remediation-2: 353; +6 new lines tests). Earlier
passes, superseded: on k6 race_rules `1 failed, 21 passed` (the parked
phantom, §1.1); on k7 lines `1 failed, 24 passed` (the record, §1.2); k8's
run was stopped when §1.5 was found.

### 5.3 Gates and the other rails (the final tree)

`make <gate>`, every one exit 0: `width-check` (`width_lint: 0 finding(s)
across 288 file(s)`), `tick-check` (`0 NEW finding(s) across 922 file(s);
352 held by the baseline`), `time-check` (`0 NEW finding(s) across 344
file(s)`), `cleanroom` (`clean`), `map-check` (`0 NEW finding(s) across 344
file(s); 1610 accessor call site(s) examined`), `register` (`register OK`),
`rail-registered` (`rail-registered OK: 43 rail(s)`). `make forge_gt`: no
assembler warning (k1–k8 had one: §1.5). `make microzero racer`:
`008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26` —
unchanged. ROM bank 0 (`ROM0`, $7FC0 bytes): CODE $6FD2 = 28,626 B, 4,078
free (base `a72b6c3b`: $6CB0, 4,880 free — this work +802 B).

## 6. What I could not do, or did not

- **The 2nd place did not come back** on ROOKIE CUP 3 and STREET CUP 3 (§2.3):
  the leader passes the player's car only by the rule, and there it is not
  quicker than the stock car over a lap and the sweep's driver leaves no
  clear passing strip. No field touched (the tuning redesign). Whether a
  rival should pass a car in the middle of the road with less than a strip
  of room (it would mean contact, or a line off the baked ones) is a design
  question the data cannot settle.
- **The held player's car is a construction**: a car that never brakes for
  traffic (it ran into slower rivals ahead of it; §5.1 excludes those
  spells by the rival's place and speed) and follows a baked line exactly.
  How a rival passing a human player who weaves looks: NOT VERIFIED (eyes).
- **Three regressions of my own were found by the evidence and fixed**
  (§1.1 k7, §1.2 k8, §1.5 k9), each forcing a full re-run; the record's
  numbers are all from k9 (k6 where a k9 rerun was identical: the case
  table, and the sweep).
- **The tracker's error bounds** are from one 30 s sweep race of ROOKIE CUP 3
  (§1.1); not measured on every circuit or in long slides (the 9.9-texel
  worst was one).
- HARD's PAL/NTSC tick identity is the region suite's and the lines suite's,
  as before; not run separately.
- The accumulating profiler is scratch (a paper cut proposes it as a tool).
