# SUPERFORGE GT — round 4, the race side: implementation record

Branch `claude/fgt-round4-race`, from `claude/fgt-baked-lines` at
`d681a89f` (ROM `6317cea4…`). Not pushed, not merged. The system as it now
stands: `docs/fgt/design.md` §1.1 (the rocket start), §1.2 (difficulty, the
all-out circuit, the grid), §3 (OPTIONS, the save block), §5, §6, §8.

Every number here was measured on the cycle-accurate emulator (Mesen2
lockstep core) from a frozen copy of the build named with it (`--frozen
DIR`: the ROM, `build/assets/fgt` as `assets/`, the generated `.inc`s and
`symbol_map.json`), each process with its own `SF_MESEN_HOME`. The final
ROM is `44bfb025…` ("final3"); the sweeps ran on "final2" (`ce7fa723…`),
which differs from it in eleven bytes — HARD STREET CUP 1's field record
(9) and the header checksum (2), compared byte for byte — so every race
except HARD on STREET CUP 1 is the final ROM's; that event's HARD races
ran on final3. Scratch tools named below (`sprobe.py`, `batch.py`,
`plant.py`) lived in the session's scratch directory and are not
committed; the commands that matter are the committed tools'.

**Merge note.** The audit of the baked-lines rollout found defects in the
rivals' rejoin and passing code, being fixed on `claude/fgt-baked-lines`
in parallel. This branch does not touch that code: its only changes in
`fgt_lines.asm` are `fgtl_grid` (per slot, :171), `fgtl_arm` (the slot of a
car, :374–392) and `fgtl_pace` (the catch-up switch, :939). Race outcomes
will move after the merge (passing behaviour changes): every field number
below is as measured on this branch, and the fields want re-sweeping then.

## 1. What was asked

The owner (round 4), verbatim:

1. "4th track is way too easy, those cars should go ALL out there, full
   speed, like I do. The 2nd best car can win there with only one or two
   upgrades, totally reachable in a new profile. I would also suggest we
   extend the length of the one short S-curve slightly. Just enough to make
   slowing down there not optional."
2. "Can we implement a short acceleration boost if you hit start
   accelerating between the last beep and start, like [a well-known kart
   racer] has?"
3. "Track the last finish position of the player's car, and, place them
   there on the starting grid."
4. "I also think this may benefit from difficulty settings, specifically a
   hard mode that will definitely try your patience."

Standing: no expensive run-time math (cost anything per tick first); every
frame under 95 % (296.4 / 312 PAL, 248.9 / 262 NTSC); the next ROM size
approved if needed (not needed: the ROM grew by a few hundred bytes of
code and 240 B of HARD fields in the 4 MB image).

## 2. Request 1: the fourth circuit

**Which circuit.** NEON HARBOR (track 2). Evidence:

- In a career's order it is the fourth circuit met (ROOKIE CUP 1–3:
  SUNSET BAY, PINE RIDGE, SAKURA RING; STREET CUP 1: NEON HARBOR).
- It was the easy one: on the base ROM the pack driver (never pulls out)
  WON STREET CUP 1 and the bracket's late-braking driver won it by 3.6 s
  (design §5 before this round), and a new career's reachable car won it
  (below: SPARRA RS + TURBO KIT + WIDE WHEELS, late-braking driver, 1st by
  1.02 s on the base ROM, `field_sweep.py 3 --laps --driver late --car 1
  --parts 3,9 --frozen BASE`).
- Its one SHORT S-curve is the Dog-Leg chicane (control points 7 → 8: a
  90° right, 158 texels, a 90° left, 320 texels across); its other three
  S pairs are 600–680 texels apart.

A caveat for the owner, measured: RED MESA (track 3, the fourth by id)
has "one tight chicane" (the Narrows), and it is the S-curve that is
measurably QUICKER flat out than braked: the HALCYON C from top speed,
quickest flat out 344 ticks (15 ticks on the sand), best braked 365. If
the owner meant that one, the fix there would be the same kind of
lengthening (its run-off is sand, so a car that cannot make it leaves the
road). It was not changed.

**The S-curve lengthened.** The Dog-Leg's middle leg went from 320 to 480
texels (`art/fgt/tracks/track_defs.py` points 8 and 9 moved 160 texels
south; Crane Row 160 shorter, so the lap is still 12,928 texels and 269
waypoints). Re-rendered with the Blender the scripts name, 4.2 LTS
(`~/toolchains/blender/blender`, 4.2.3, already installed): a re-render of
the UNCHANGED circuit first, `render_tracks.py 2`, matched the committed
`track2_top.png` byte for byte (and the materials file); then the changed
one, the converter (`tracks_convert.py -t 2 --check`: OK), the review
images (`make_review.py 2`), the bake (every line and lane on the tarmac:
the bake's own check and `test_forge_gt_lines`). Looked at: the overview
and a crop of the render (the new leg, its kerbs, chevrons and walls in
the circuit's style).

How long: measured, not guessed. `sprobe.py` puts the player's car on the
line ~620 texels before the Dog-Leg at its top speed, the rivals parked,
and drives it to a waypoint ~430 past it, timed in race ticks — flat out
(throttle held, aiming 1–4 waypoints ahead, and at the line ±8/16 texels
to either side: ten lines) and braked (from one of three waypoints to one
of five speeds: fifteen runs). The best of each:

| Dog-Leg | car | best flat out | best braked | flat − braked |
|---|---|---|---|---|
| 320 (before) | HALCYON C (STREET CUP 1's car), stock | 475 (27 wall ticks) | 469 | +6 (0.1 s): optional |
| 400 | HALCYON C | 490 | 491 | −1: still optional |
| **480 (shipped)** | HALCYON C | 508 | 483 | **+25 (0.42 s)** |
| 320 | SPARRA RS + WIDE WHEELS + SPORT TYRES (grip 8) | 484 | 480 | +4 |
| 400 | same | 481 | 478 | +3 |
| 480 | same | 482 | 479 | +3 |

So 80 texels did not do it and 160 did, for the event's own car. **What it
does not do**: a high-grip, low-top-speed car (the SPARRA RS with two tyre
parts, 206 km/h) is within 3 ticks either way at every length — its top
speed is near the S's cornering speed, so it barely needs to slow there at
all. And why flat out was ever close: on this walled circuit a glancing
wall contact slides the car on, costing a sixteenth of its speed a tick
(`fgtr_step`), which costs about what braking does. Lengthening the S puts
more of a flat-out car's run against the walls; it does not change that
physics (NORMAL must stay as it was). The test
(`test_the_dog_leg_cannot_be_taken_flat_out`, its own grid of three flat
lines and fifteen braked runs) measures flat out 590 ticks against braked
558 on the shipped geometry.

**All out.** On NEON HARBOR (`gen_game_data.py ALL_OUT_TRACKS = (2,)`):

- No catch-up, on NORMAL too (`US_NOCATCH`, set in `fgtr_arm` :578–611,
  read in `fgtl_pace` :939). Why: easing a leader is the opposite of "ALL
  out"; the catch-up's job (keep a slow player in touch) is done here by
  the field's design (cars 1..4 slower than the stock car).
- Every rival's driver takes the line's corners at its pace or more and
  uses all of the car's top speed: ACE (104/100 %) and four added for it,
  FLATOUT 100/100, RUSH 101/100, FULL 102/100, PUSH 103/100 (used only
  there: `field_design.py drivers_for`).
- The fields redesigned (`field_design.py --design`, all-out rules):

**Which car is reachable.** A new career has 12,000 CR. The cars it can
buy are the PICO 13 (6,500) and the SPARRA RS (9,800); the HALCYON C
(18,500) is out of reach before STREET CUP 1 even winning all three rookie
cups (12,000 − 9,800 + 1,500 + 1,800 + 2,400 = 7,900; selling a PICO back
gives 3,900). So "the 2nd best car" read as the SPARRA RS (the second in
the dealer's list, the best a new career can buy), with the best one or
two parts 7,900 CR buys. Tested (solo laps, three laps, bracket drivers):
TURBO KIT + WIDE WHEELS (7,900): 71.77 s a lap with the late-braking
driver — as quick as the HALCYON C stock with it (71.78); WIDE WHEELS +
SPORT TYRES (5,700): 73.92. For PRO TROPHY 3 (event 8) the reachable car
was taken as the MERIDIAN GT (46,000, affordable by then winning) with
TURBO KIT + WIDE WHEELS: 60.60 s a lap (NOVALUX S stock: late 60.37).

**The rule, and the conflict.** The leader is the slowest candidate at
least 1 % a lap quicker than the best of the stock car's bracket drivers
AND the reachable car's (`ALLOUT_LEAD`); cars 1..4 as before against the
stock car's sweep laps (10.5, 8, 5.5, 3 % slower, each 1.5 % apart), but
allowed up to 106 % of the stock car's top speed (`PASSABLE_ALLOUT`: with
all-out drivers the old 97 % left only the two cheapest cars, 11–19 % a
lap slower — no race). This drops the old rule "a better driver can win
in the stock car" on this circuit (the owner's words first: nobody wins
here without a better car); the stock car's 2nd for the sweep driver still
holds.

| | before (base ROM) | after |
|---|---|---|
| STREET CUP 1 field, back → pole | SPARRA RS t2 KEEN, GLACIER X4 HOTSHOT, GLACIER BRAKER, GLACIER HOTSHOT, GLACIER t3 SPRINTER | HALCYON C t1 ACE, GLACIER X4 t1 FLATOUT, GLACIER X4 ACE, SPARRA RS t3 PUSH, BISON V8 t3 FULL |
| its laps alone (lines_model), back → pole | 83.47 … 74.33 | 81.32, 78.97, 77.72, 75.75, **71.02** (stock car sweep driver 73.73) |
| stock HALCYON C, sweep driver | 2nd, leader +0.52 s | 2nd, leader +11.55 s, car 4 beaten by 2.70 s |
| stock, full brakes ("brake") | 2nd | 2nd, leader +8.53 s |
| stock, late-braking ("late") | **1st** by 3.57 s | 2nd, leader +3.70 s |
| stock, "late3" | 2nd | 2nd, leader +7.53 s |
| pack driver ("noline") | **1st** by 0.85 s | 2nd, leader +9.13 s |
| SPARRA RS + TURBO KIT + WIDE WHEELS, late | **1st** by 1.02 s | **2nd**, leader +3.60 s |
| PRO TROPHY 3 field | NOVALUX t3 ACE, AEGIR CRUISER, MERIDIAN t2 HOTSHOT, AEGIR CRUISER, AEGIR t2 KEEN | MERIDIAN GT t3 FLATOUT, AEGIR LM FULL, AEGIR LM PUSH, AEGIR LM ACE, AEGIR LM t3 ACE |
| its laps alone, back → pole | 72.27 … 61.93 | 70.32, 68.42, 65.75, 64.48, **59.70** (stock sweep 62.28) |
| stock NOVALUX S, sweep | 2nd, leader +1.15 s | 2nd, leader +13.02 s |
| stock, late / late3 / brake | 2nd / **1st** / 2nd | 2nd (+3.77 s) / 2nd (+6.62 s) / 2nd (+11.07 s) |
| MERIDIAN GT + TURBO KIT + WIDE WHEELS, late | — | **2nd**, leader +5.73 s |

The commands: `field_sweep.py E --solo --laps --driver D [--car M --parts
P] --frozen DIR` (the laps file, `field_design_laps.json`, events 3 and 8
re-measured, `reach_*` keys), `field_design.py --design --only 3,8`, then
`field_sweep.py E --laps [--driver D] [--car M --parts P] --frozen FINAL2`.

## 3. Request 2: the rocket start

`fgtr_rocket` (`fgt_race.asm` :807), called on every grid tick: the
throttle (B) FIRST pressed while `US_TIMER` < `FGT_ROCKET_WIN` (60: from
the last beep's tick, 59, to the green's, 0) and still held on the green's
tick sets `US_BOOST`; `fgtr_speed` (:1410) adds `FGT_BOOST_ACC` (655/65536
= 0.010 texel/tick²) to the player's pull for 30 ticks and raises
`EV_BOOST` on the first; the sound turns it into `tyre_squeal` (the tyres
spinning up; `fgt_snd.asm` :157 — the green's own frame has the start's
cue, and the driver keeps one queued effect a frame). Held from before the
beep: no press in the window, nothing. A second press in the window
(mashing): spoiled (`US_RKT` = 2). Let go before the green: nothing. The
pad is read as a LEVEL each tick, so a PAL frame's second tick sees no new
press and the window is 60 ticks — one second — on either console.

Size, from the driving model (`tests/fgt_model.py`, 0.005–0.020 × 20–45
ticks tried): +0.010 for 30 ticks is 75/256 texel a tick (18 km/h) more
after half a second in a HALCYON C, and ~14 ticks (0.23 s, ~45 texels, two
grid rows) gained by 300 texels, kept after; smaller cars gain a little
more (PICO 13: 18 ticks), bigger less (AEGIR LM: 10).

Measured (`tests/fgt_rocket_probe.py`, both consoles, the oval's start
straight, rivals parked): pressed at timer 30, on the beep's tick or on
the green's tick → boost, cue on race tick 201, speeds tick for tick the
model's with the boost; held from timer 61, pressed after the green,
pressed twice, let go before the green → no boost, the model's plain
launch tick for tick; PAL and NTSC identical on every tick both show.

Cost: `fgtr_rocket` ~40 cycles a grid tick (the grid's ticks are cheap);
racing, a load and a branch in `fgtr_speed` and one at its pull, the
player's car only: ~12 cycles a tick.

## 4. Request 3: the grid by the last finish

`res_apply` (`menu.asm` :1996–2003) writes the race's place to `SV_LAST`
(save byte 53; the checksum covers it; byte 52 untouched for the title's
work); `fgtr_slot` (`fgt_race.asm` :363) gives each car its slot: the
player the place's slot (1 = pole; 0 or out of range — a first race, an
old save — the back, as before), the rivals the other five in pace order
(car 5 the front-most free slot). `fgtr_arm` places every car from its
slot's record in the converter's grid table; `fgtl_arm` reads the bake's
lane and offset for that slot (`fgtl_grid` is per slot now: :171). Lines
stay by car (pace order); lanes go by the slot's column; `fgtl_form`
(unchanged) holds car k behind car k+1, which the player's slot does not
disturb. The badge starts at the grid place.

With the player on pole (`test_a_player_on_pole_does_not_break_the_start`,
three circuits, 30 s driven by the sweep's script): every rival leaves its
lane for its line, none off the tarmac, none counting towards a rescue,
all round their laps; the player not rescued. The rivals do not avoid the
player (they never did): a quicker rival that catches the pole-sitter at
the start bumps it (contact frames are printed, not asserted).

Cost: setup only.

## 5. Request 4: NORMAL / HARD

OPTIONS gains LEVEL, NORMAL / HARD (`OPT_HARD`, bit 2 of the options
byte; `menu.asm` options_* :2434–2575, the strings in `main.asm`), shown
and chosen exactly as SPEED and GEARS are. HARD:

- **Its own fields** (`fgt_event_hard`, `HARD_FIELDS`; the menu reads them
  through the same offsets, `menu.asm` :1745–1766): the same five slots
  and paints, designed by `field_design.py --hard` (`design_hard` :286):
  pole 2.5 % a lap quicker than the best of the stock car's drivers (and,
  on NEON HARBOR, the reachable car), cars 1..4 at +2, +0.5, −1, −2 % of
  the sweep's driver (three of the five quicker than it), 0.8 % apart, a
  field's variety; tunes to 5 (so the late events can be quicker than an
  AEGIR LM at tune 3). Every HARD field is the designer's own
  (`test_every_hard_field_is_the_designers_own_and_a_field`).
- **No catch-up** (`US_NOCATCH`).
- **Run-off that bites**: the player held to 1.6 / 1.0 texel a tick (96 /
  60 km/h) on grass / sand, 2.2 / 1.4 on NORMAL (`US_GCAP` / `US_SCAP`).
- **A rescue that costs**: a second at rest (`FGT_HARD_HOLD`, the gas
  masked in `fgtr_pad` and on the rescue's own tick).

Cost: setup, and a branch in the player's tick (the hold), a branch once a
station per rival (the catch-up switch).

HARD sweep (`field_sweep.py E --laps --hard --frozen FINAL2`; STREET CUP 1
on FINAL3) and the well-upgraded car: the event's class car with SPORT
ECU, RACE MANIFOLD, WIDE WHEELS, SPORT TYRES, SPORT SPRINGS and SPORT
PADS (12,400 CR: +2 ACC, +1 TOP, +5 GRIP, +4 BRK, +3 HND), driven by the
bracket's full-brakes driver (`--driver brake --parts 0,6,9,10,12,14`):

| event | HARD field, back → pole | stock car, sweep's driver | class car + 6 parts, full-brakes driver |
|---|---|---|---|
| ROOKIE CUP 1 | PICO 13 t2 NOVICE, PICO 13 t1 TIDY, PICO 13 t1 BRAKER, PICO 13 t1 SMOOTH, SPARRA RS t0 HOTSHOT | 4th, 111.9 s, leader +3.73 s | 1st, 104.9 s, by 3.30 s |
| ROOKIE CUP 2 | SPARRA RS t1 STEADY, PICO 13 t3 TOURER, PICO 13 t1 SHARP, PICO 13 t1 HOTSHOT, GLACIER X4 t1 LEARNER | 4th, 147.1 s, leader +5.98 s | 1st, 134.9 s, by more than the run home |
| ROOKIE CUP 3 | PICO 13 t2 VETERAN, SPARRA RS t1 SPRINTER, PICO 13 t2 STAR, HALCYON C t0 TOURER, SPARRA RS t2 BRAKER | 5th, 145.1 s, leader +7.75 s, 1 % off | 1st, 134.9 s, by 2.35 s |
| STREET CUP 1 | HALCYON C t3 ACE, GLACIER X4 t3 FLATOUT, GLACIER X4 t2 FULL, MERIDIAN GT t0 PUSH, BISON V8 t3 ACE | 4th, 223.6 s, leader +11.02 s | 1st, 206.8 s, by more than the run home |
| STREET CUP 2 | GLACIER X4 t5 LEARNER, BISON V8 t2 TIDY, HALCYON C t3 HOTSHOT, GLACIER X4 t3 SPRINTER, GLACIER X4 t4 CLUBMAN | 4th, 126.5 s, leader +5.05 s | 1st, 119.5 s, by 1.88 s |
| STREET CUP 3 | SPARRA RS t5 HOTSHOT, GLACIER X4 t5 TOURER, MERIDIAN GT t0 STAR, GLACIER X4 t2 HOTSHOT, BISON V8 t3 SHARP | 4th, 223.4 s, leader +10.40 s, 1 % off | 1st, 198.9 s, by more than the run home |
| PRO TROPHY 1 | BISON V8 t3 HOTSHOT, GLACIER X4 t5 ROLLER, GLACIER X4 t3 CHARGER, MERIDIAN GT t3 TOURER, NOVALUX S t0 SHARP | 4th, 172.4 s, leader +6.88 s | 1st, 164.9 s, by 0.68 s, 2 % off |
| PRO TROPHY 2 | MERIDIAN GT t1 SHARP, MERIDIAN GT t3 NOVICE, MERIDIAN GT t2 KEEN, GLACIER X4 t4 ACE, NOVALUX S t0 CHARGER | 5th, 149.1 s, leader +6.45 s, 1 % off | 1st, 140.9 s, by 1.78 s, 1 % off |
| PRO TROPHY 3 | NOVALUX S t5 FULL, AEGIR LM t5 RUSH, AEGIR LM t3 FLATOUT, AEGIR LM t2 ACE, AEGIR LM t4 ACE | 4th, 251.6 s, leader +14.22 s | 1st, 233.2 s, by 4.18 s |
| WORLD GP 1 | BISON V8 t5 SHARP, NOVALUX S t1 ACE, NOVALUX S t2 BRAKER, MERIDIAN GT t4 TIDY, AEGIR LM t2 ROLLER | 4th, 184.0 s, leader +7.93 s | 1st, 174.3 s, by 1.87 s |
| WORLD GP 2 | NOVALUX S t5 TIDY, AEGIR LM t3 HOTSHOT, MERIDIAN GT t5 STAR, AEGIR LM t4 STEADY, AEGIR LM t2 ACE | 4th, 263.1 s, leader +9.68 s | 4th, 260.7 s, leader +7.22 s, 5 % off |
| GRAND FINAL | AEGIR LM t4 HOTSHOT, AEGIR LM t5 ACE, AEGIR LM t5 SHARP, AEGIR LM t3 ACE, AEGIR LM t5 STAR | 4th, 362.0 s, leader +12.93 s | 4th, 364.6 s, leader +15.53 s, 4 % off |

On HARD the stock car with the sweep's driver is OFF the podium in all
twelve (4th on ten, 5th on two). The well-upgraded car with the
full-brakes driver WINS ten of twelve; on WORLD GP 2 and the GRAND FINAL —
where the class car is already the AEGIR LM, and the HARD field is AEGIRs
at tune 3–5 — it is 4th, 7.2 and 15.5 s down (and off the road 4–5 % of
the race: the script's limits in a car that much quicker than its line's
advised speeds). "By more than the run home": every rival still out when
the scene left. (STREET CUP 1's HARD races ran on the final ROM; the same
races on final2's stale record — 4th and 1st — are not in the table.)

NORMAL is today's game: the sweep's driver in each event's stock car (`field_sweep.py E --laps
--frozen FINAL2`, a fresh career: SV_LAST 0, the back of the grid, as every
race was) against the same races on the base ROM `6317cea4` (the
rollout's logs `f15` for GRAND FINAL and `f14` — whose image differs from
`6317cea4` only in GRAND FINAL's field — for the rest), compared line for
line (the place line, every car's every lap, the flag and the ahead lines:
scratch `normcmp.py`):

| event | this branch, NORMAL | base | |
|---|---|---|---|
| ROOKIE CUP 1 | 2nd, 112.7 s | 2nd, 112.7 s | identical (9 lines) |
| ROOKIE CUP 2 | 2nd, 147.8 s | 2nd, 147.8 s | identical |
| ROOKIE CUP 3 | 2nd, 143.2 s | 2nd, 143.2 s | identical |
| STREET CUP 1 | 2nd, 226.4 s, leader +11.55 s | 2nd, 226.2 s, leader +0.52 s | changed by design (§2) |
| STREET CUP 2 | 2nd, 128.0 s | 2nd, 128.0 s | identical |
| STREET CUP 3 | 2nd, 221.9 s | 2nd, 221.9 s | identical |
| PRO TROPHY 1 | 2nd, 175.1 s | 2nd, 175.1 s | identical |
| PRO TROPHY 2 | 2nd, 148.6 s | 2nd, 148.6 s | identical |
| PRO TROPHY 3 | 2nd, 253.4 s, leader +13.02 s | 2nd, 252.5 s, leader +1.15 s | changed by design (§2) |
| WORLD GP 1 | 2nd, 185.1 s | 2nd, 185.1 s | identical |
| WORLD GP 2 | 2nd, 263.3 s | 2nd, 263.3 s | identical |
| GRAND FINAL | 2nd, 363.5 s | 2nd, 363.5 s | identical |

The stock car with the sweep's driver is 2nd on all twelve; ten of the
twelve races are the base ROM's to the tick.

## 6. Frame cost

`frame_scan.py E [--noline] [--hard] --frozen FINAL3`, whole races through
the run home, NTSC and PAL (`SF_REGION=pal`): NEON HARBOR (STREET CUP 1,
the changed circuit), SAKURA RING (ROOKIE CUP 3) and RED MESA (WORLD GP 1,
the binding PAL case before), the sweep's driver and the pack driver,
NORMAL and HARD — 24 races:

| event | driver | level | NTSC worst to the flag / after it (of 262) | PAL worst to the flag / after it (of 312) | dropped |
|---|---|---|---|---|---|
| STREET CUP 1 (NEON HARBOR) | sweep | NORMAL | 218 (83.2 %) / 148 | 285 (91.3 %) / 187 | 0 |
| STREET CUP 1 (NEON HARBOR) | sweep | HARD | 222 (84.7 %) / 157 | 285 (91.3 %) / 194 | 0 |
| STREET CUP 1 (NEON HARBOR) | pack | NORMAL | 212 (80.9 %) / 146 | 271 (86.9 %) / 198 | 0 |
| STREET CUP 1 (NEON HARBOR) | pack | HARD | 213 (81.3 %) / 155 | 271 (86.9 %) / 191 | 0 |
| WORLD GP 1 (RED MESA) | sweep | NORMAL | 217 (82.8 %) / 164 | 271 (86.9 %) / 226 | 0 |
| WORLD GP 1 (RED MESA) | sweep | HARD | 216 (82.4 %) / 165 | 272 (87.2 %) / 211 | 0 |
| WORLD GP 1 (RED MESA) | pack | NORMAL | 226 (86.3 %) / 173 | 271 (86.9 %) / 222 | 0 |
| WORLD GP 1 (RED MESA) | pack | HARD | 218 (83.2 %) / 187 | 274 (87.8 %) / 226 | 0 |
| ROOKIE CUP 3 (SAKURA RING) | sweep | NORMAL | 222 (84.7 %) / 158 | 271 (86.9 %) / 190 | 0 |
| ROOKIE CUP 3 (SAKURA RING) | sweep | HARD | 221 (84.4 %) / 161 | 276 (88.5 %) / 204 | 0 |
| ROOKIE CUP 3 (SAKURA RING) | pack | NORMAL | 226 (86.3 %) / 170 | 288 (92.3 %) / 205 | 0 |
| ROOKIE CUP 3 (SAKURA RING) | pack | HARD | 217 (82.8 %) / 176 | 267 (85.6 %) / 200 | 0 |

Worst before the flag: NTSC **226 of 262 (86.3 %)** (WORLD GP 1 and ROOKIE
CUP 3, the pack driver, NORMAL), PAL **288 of 312 (92.3 %)** (ROOKIE CUP 3,
the pack driver, NORMAL — the frame and the cost the rollout's record
found there: the NORMAL race is the base ROM's); after the flag 187 and
226; **none dropped in 24 races**. The changed circuit's worst: NTSC 222
(HARD), PAL 285. HARD's fields do not raise the dearest frame. The
round-4 code's own per-tick cost (§3–§5: tens of cycles) is below what a
frame scan resolves.

## 7. Tests

| test | reads | fault plant (one line) → result |
|---|---|---|
| `test_forge_gt_round4.py::test_the_player_starts_where_the_last_race_finished` (×6: SV_LAST 0, 1, 2, 4, 6, 9) | every car's world position on the grid against the converter's slots (`fgt_tracks.inc`); the badge's place and its tiles in OBJ VRAM against the HUD sheet | P1 |
| `::test_the_place_a_race_ends_in_is_saved_and_starts_the_next_grid` | the career block and the battery's byte 53 after the results page; the next race's grid | P2 |
| `::test_a_player_on_pole_does_not_break_the_start` (×3) | every rival's line, surface, stuck count, lap and waypoint for 30 s; the player's rescue events | P1b |
| `::test_the_rocket_start_is_a_press_between_the_last_beep_and_the_green` | the player's speed every tick (both consoles, forked) against `fgt_model.mirror` with and without the boost; US_RKT, US_BOOST, EV_BOOST | P3 |
| `::test_each_setting_races_its_own_field` (×5) | each rival's model, acceleration row, corner pace and top speed as resolved against the catalogue's NORMAL / HARD field in Python; US_NOCATCH | P4 |
| `::test_the_leaders_ease_only_on_normal_off_the_all_out_circuit` (×3) | CF_TGTE against CF_TGT for every rival, 25 s, the player on the grid | P5 |
| `::test_hard_holds_a_rescued_car_and_the_run_off_holds_it_slower` | the player's speed tick by tick after SELECT, and on a grass tile, NORMAL and HARD | P6 |
| `::test_the_dog_leg_cannot_be_taken_flat_out` | race ticks through the Dog-Leg, flat out vs braked; wall events | P9 |
| `test_forge_gt_frontend.py` OPTIONS tests (three rows; LEVEL chosen, saved, kept over a power cycle) | the BG3 text rows; the career block and the battery | P7 |
| `test_fgt_tools.py::test_every_hard_field_is_the_designers_own_and_a_field` | HARD_FIELDS against `design_hard`; variety; the all-out drivers | P8 |
| `test_forge_gt_race_rules.py` whole race | + the career's SV_LAST equal to the place | (P2's plant, by its quick test) |

### Fault plants

Scratch `plant.py` / `plant2.py`, in a copy of the tree: one change, `make
forge_gt`, the test (it must fail), the file restored and touched, `make
forge_gt`, the ROM's md5 back to the clean `44bfb025` — every time.

| plant | change | planted ROM | the test | restored |
|---|---|---|---|---|
| P1 | `fgtr_slot`: the rivals not moved back round the player's slot (`inc a` → `nop`) | `bfd103be` | the grid test [SV_LAST 2]: **failed** | clean |
| P1b | the same, against the pole start | `bfd103be` | **passed** — the test drove 30 s and checked lines and surfaces, and the cars pushed apart and raced on. The test now also checks that no two cars touch on the grid; re-planted: **failed** (19.9 s) | clean |
| P2 | `res_apply`: the place not kept (`sta SV_LAST` → `nop`) | `fcb2b641` | the saved-place test: **failed** | clean |
| P3 | `FGT_ROCKET_WIN` 60 → 63 (the window opens before the last beep) | `f8c5c546` | the rocket test: **failed** ("before" got a boost) | clean |
| P4 | the menu's HARD branch `beq` → `bra` (HARD races the NORMAL field) | `f8fca86e` | the field test [0-True]: **failed** | clean |
| P5 | `fgtl_pace`: the catch-up switch's branch removed | `86bc3b53` | the easing test [3-False-False]: **failed** | clean |
| P6 | the rescue hold `FGT_HARD_HOLD / 2` | `4160bb81` | the HARD penalties test: **failed** | clean |
| P7 | OPTIONS' third row changes `OPT_MANUAL` | `e1a07075` | the frontend's options test: **failed** | clean |
| P8 | one HARD field's tune edited by hand (ROOKIE CUP 1, pole: tune 0 → 1) | `4de93c18` | `test_every_hard_field_is_the_designers_own_and_a_field`: **failed** | clean |
| P9 | the Dog-Leg as it was (the definition and the committed render and materials) | `f13473db` | the dog-leg test: **failed** — flat out 475 ticks, braked 469 (the "before" numbers of §2, re-measured) | clean |

The race-rules whole race's new assertion (the career's SV_LAST equal to
the place) is P2's mechanism; it was not planted on its own (a whole race
is most of an hour on this shared machine).

### The suites on the final ROM `44bfb025` (one module a process, its own `SF_MESEN_HOME`)

The machine was shared with two other agents' emulator runs (load average
30–55 on 4 cores): the times are wall-clock under that load, two to three
times the rollout's.

| module | result (pytest's summary line) |
|---|---|
| test_forge_gt_frontend.py | 31 passed in 801.09s (0:13:21) |
| test_forge_gt_race_view.py | 26 passed in 2481.20s (0:41:21) |
| test_forge_gt_tuning.py | 22 passed in 2419.24s (0:40:19) |
| test_forge_gt_race_rules.py | 22 passed in 7673.85s (2:07:53) |
| test_forge_gt_audio.py | 7 passed in 1775.39s (0:29:35) |
| test_forge_gt_region.py | 11 passed in 4387.83s (1:13:07) |
| test_forge_gt_lines.py | 8 passed in 2651.36s (0:44:11) |
| test_forge_gt_round4.py | 21 passed in 1908.67s (0:31:48) |
| test_fgt_tools.py | 14 passed in 1243.22s (0:20:43) |
| test_fgt_cars_convert.py | 16 passed in 14.49s |
| test_fgt_sky_convert.py | 30 passed in 14.31s |
| test_fgt_ui_convert.py | 20 passed in 7.84s |
| test_fgt_show_convert.py | 60 passed in 21.90s |
| test_fgt_tracks.py | 44 passed in 61.44s (0:01:01) |
| **total** | **332 passed, 0 failed** |

After that run one test changed: the pole-start test gained the grid
check (P1b's plant had stayed green); it was re-run on the same ROM (a
copy of the tree, md5 `44bfb025`): 3 passed in 911.85s (0:15:11), and
planted red (P1b′). An earlier run of `test_fgt_tools.py` on `final2`
failed one test — the HARD field record that went stale (§5; fixed in
`6e570d02`); the run above is on the fixed ROM.

Gates: `make width-check tick-check time-check cleanroom map-check
register rail-registered` — all exit 0 (width_lint 0 findings; tick_lint
0 new; no_wallclock 0 new; cleanroom clean; map_lint 0 new; register OK;
rail-registered OK).

## 8. What to check

1. The suites one module a process on the final ROM, and the gates.
2. The plants (§7): each one line, red, restored to the clean md5.
3. The Dog-Leg: `test_the_dog_leg_cannot_be_taken_flat_out`, and the table
   in §2 — and whether the owner meant RED MESA's Narrows instead.
4. NEON HARBOR's fields against the owner's words: the reachable car
   (SPARRA RS + TURBO KIT + WIDE WHEELS, late-braking driver) 2nd; whether
   a leader 8–13 s up the road from the sweep's driver reads as "all out"
   or as a runaway.
5. HARD against "will definitely try your patience" (§5's table).
6. NORMAL unchanged on the ten untouched events (§5).
7. After the merge with the rollout's remediation: re-sweep the fields.
