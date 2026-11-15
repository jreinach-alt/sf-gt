# SUPERFORGE GT — round 4, the race side: audit-2 (validation of remediation-1)

Independent validation of the combined remediation on `claude/fgt-round4-race2`
at `76cb7582` (`a349eb67` the merge of round 4's race side with the
baked-lines rival remediation; then `fec4ff40` … `76cb7582`), against
`docs/audit/forge_gt-round4-race-audit-1.md` (A1-1 … A1-9),
`docs/audit/forge_gt-lines-audit-2.md` (A2-1 … A2-7 and "pass each other
when needed"), the owner's binding decisions, and the claims of
`docs/audit/forge_gt-round4-race-remediation-1.md`. Research only: no code
was changed and nothing was remediated. Every number below was measured by
this audit on the Mesen2 lockstep core, each emulator process with its own
`SF_MESEN_HOME`, never more than four at once (a token-capped queue,
`<scratch>/bin/sched.py`; the race-rules module counted as three because its
fixture forks three). Scratch tools are named `<scratch>/bin/…`; logs
`<scratch>/logs/…`. Whole races were raced from frozen copies of the build
(`<scratch>/frozen/fin` = `89120d2b…`; `m0` = the merge `66daa916…`, built
from `git archive a349eb67`; v0.3 `78e5c826…`, built from `git archive
75d530d9`). I cannot play or hear the game; where a verdict needs hands,
eyes on motion or ears, it says so.

**Aggregate verdict: PARTIAL.** The remediation does what it says for the
rocket start (A1-2 and the owner's "obvious"), HARD's starting purse (A1-4),
the HALCYON C the owner complained about (it no longer wins NEON HARBOR with
any driver, from anywhere on the grid), A2-1, A2-2, A2-4 … A2-7, the NORMAL
sweep (twelve events reproduced to the hundredth) and the frame budget. It
does **not** close the owner's NEON HARBOR rule: a late-braking driver who
carries 10–15 % more than the line's advised corner speed (riding the walls,
the owner's own way round) laps NEON HARBOR **quicker than both leaders** in
the remediation's own "quickest reachable" cars, and the GLACIER X4 with
INTERCOOLER + RACE CAMS **wins STREET CUP 1** from pole (N1, HIGH). The
"pass when needed" kernel is verified on the one construction its test
uses, but not on others (N2, N3, MEDIUM). `make cleanroom` fails on the
committed tree (N6, HIGH as a false claim; a one-line doc fix).

## 1. Build, suites, gates

- `make forge_gt` at `76cb7582`: **`89120d2ba777e4874f6c7b1b9ab33125`**, the
  claimed ROM. A `git archive` of HEAD built in scratch gives the same md5
  (deterministic). `make microzero racer`: **`008b19045c002c1026f87696e9350472`**,
  **`c6021c66b674d3a88c89db16f4708c26`** — the expected pair.
- Every forge_gt module, one pytest process each, each its own
  `SF_MESEN_HOME`; every emulator module's log records `89120d2b…` before and
  after its run. pytest's last line, verbatim:

| module | result |
|---|---|
| test_forge_gt_race_rules | `22 passed in 1292.07s (0:21:32)` |
| test_forge_gt_lines | `15 passed in 1800.10s (0:30:00)` |
| test_forge_gt_round4 | `29 passed in 1209.53s (0:20:09)` |
| test_forge_gt_race_view | `26 passed in 472.53s (0:07:52)` |
| test_forge_gt_tuning | `22 passed in 468.94s (0:07:48)` |
| test_forge_gt_region | `11 passed in 548.77s (0:09:08)` |
| test_forge_gt_frontend | `31 passed in 180.06s (0:03:00)` |
| test_forge_gt_audio | `7 passed in 175.07s (0:02:55)` |
| test_fgt_tools | `15 passed in 114.12s (0:01:54)` |
| test_fgt_cars_convert | `16 passed in 8.06s` |
| test_fgt_sky_convert | `30 passed in 8.24s` |
| test_fgt_ui_convert | `20 passed in 4.98s` |
| test_fgt_show_convert | `60 passed in 13.99s` |
| test_fgt_tracks | `44 passed in 31.84s` |
| **total** | **348 passed, 0 failed** — the claim |

- Gates (`make <gate>`):

| gate | exit | summary |
|---|---|---|
| width-check | 0 | `width_lint: 0 finding(s) across 288 file(s)` |
| tick-check | 0 | `tick_lint: 0 NEW finding(s) across 922 file(s); 352 held by the baseline` |
| time-check | 0 | `no_wallclock: 0 NEW finding(s) across 344 file(s); 0 grandfathered by the baseline` |
| **cleanroom** | **2** | **`cleanroom: FAIL — commercial / company name in committed text`** and **`FAIL — commercial name split across a comment wrap`**: `docs/audit/forge_gt-round4-race-remediation-1.md:488–490`, the record's own sentence quoting the test name its first cleanroom run caught (N6) |
| map-check | 0 | `map_lint: 0 NEW finding(s) across 344 file(s); 1610 accessor call site(s) examined, 0 baselined` |
| register | 0 | `register OK: census matches the tree (207 dirs)…` |
| rail-registered | 0 | `rail-registered OK: 43 rail(s) under game/ present at all 10 sites…` |

The record says cleanroom was `clean`; it was, on the tree before the last
commit (`a34b0e45`). The record itself (`76cb7582`) put the retail name back
in committed text, quoting what had been renamed.

## 2. Per finding

### Round-4 race audit-1 (on the owner's decisions)

| finding | verdict | evidence |
|---|---|---|
| A1-1 Dog-Leg flat-out-able in fast cars | **REMEDIATION VERIFIED** (the owner kept the walls; the claim is scoped) | `design.md` §1.2 ("in a quicker car … riding the walls through it is still quicker"); the Dog-Leg test's docstring names the scope; the test passes (round-4 module) |
| A1-2 the squeal after the boost | **REMEDIATION VERIFIED** | §3.2: `rocket_squeal` (source 30) starts on the first racing frame on both consoles and holds 24 frames NTSC / 19 PAL; none in a plain start |
| A1-3 "2nd tier car + a couple of upgrades" wins NEON HARBOR | **REMEDIATION INCOMPLETE** | the owner's HALCYON C no longer wins (any driver, any grid slot: 2nd, 5.2–40.5 s down). But the reachable class-B cars with two parts lap level with or quicker than the leader with a wall-riding driver, and the GLACIER X4 + INTERCOOLER + RACE CAMS wins STREET CUP 1 from pole (§3.1, N1) |
| A1-4 the starting purse wins HARD | **REMEDIATION VERIFIED** | §3.3: nine purse buys (the remediation's frontier and seven of my Pareto set), every bracket driver: never 1st in ROOKIE CUP 1–3; the upgraded SPARRA RS wins all three |
| A1-5 frame ceiling | **REMEDIATION VERIFIED** | §4: 16 whole-race scans on four circuits + 9 merging-field stress starts: worst PAL 290 of 312 (92.9 %, the record's), NTSC 224 of 262 (85.5 %); none dropped |
| A1-6 `--last` / `--rocket` | **REMEDIATION VERIFIED** | used for every grid-place and rocket race here; `start … grid place N (last N) rocket 1: US_RKT 1` in every log |
| A1-7 HANDOFF byte 53 | **REMEDIATION VERIFIED** | `docs/fgt/HANDOFF.md:137` |
| A1-8 the window | **REMEDIATION VERIFIED** (kept, the owner) | the rocket test's seven press patterns, both consoles, pass |
| A1-9 chevrons | deferred (out of scope) — accepted | — |

### Baked-lines audit-2

| finding | verdict | evidence |
|---|---|---|
| A2-1 level release untested | **REMEDIATION VERIFIED** | `test_two_rivals_released_level_on_meeting_lines_do_not_grind` (×2) passes; the remediation's `bne @lvl → bne @no` plant is red (its record); the lines suite here 15 passed |
| A2-2 a contact blinds a rival | **REMEDIATION VERIFIED** | the hold branch runs `fgtl_seek` on the car's turns (`fgt_lines.asm` hold branch) and `fgtl_bump` keeps CF_FOL. My plant restoring `stz a:CAR_FOL, x` in `fgtl_bump` stays **green** — correctly: the seek on the hold's turns renews CF_FOL by the second turn, so the clear alone no longer blinds (the two halves are redundant); the remediation's plant of the seek (the half that matters) is red |
| A2-3 a give-way level with the passed car | **REMEDIATION VERIFIED** for contact and crawl | my plant (`@ylvl: lda a:CAR_TGTE, y` → `CAR_SPD, y`, the old cap) turns `test_a_give_way_in_a_reversed_grid_neither_grinds_nor_crawls` **red** (`rivals touched: [[1221, 1, 2], [1223, 1, 2]]`). The same race shows a different defect (N3) |
| A2-4 the slope criterion | **REMEDIATION VERIFIED** | three-tick slope ≤ 0.16 and one-tick ≤ 0.30 in the test (read); suite passes |
| A2-5 projection test skips pending cars | **REMEDIATION VERIFIED** (by reading; not planted) | `test_forge_gt_race_view.py:695–703`: position checked by the held frame's anchor; race-view suite 26 passed |
| A2-6 rival_cost part windows | **REMEDIATION VERIFIED** by reading; the profiling build not run | `rival_cost.py:72–75` (stamps 9–13, 15 inside the tick's window; 14 is the documented stale one) |
| A2-7 the passing sentence | **REMEDIATION VERIFIED** | `design.md` §8 now says what was and was not measured |
| "pass each other when needed" | **REMEDIATION INCOMPLETE** | verified on the reversed-pace GRAND FINAL with the player parked (pace order at the end, no contact, no wheel off); not on RED MESA, GRAND CIRCUIT's STREET CUP 3 field, or the GRAND FINAL with the player racing (§3.4, N2), and the let-by can be asked by a slower car (N3) |

## 3. Evidence

### 3.1 NEON HARBOR (the owner: no reachable car with one or two parts wins)

`<scratch>/bin/fsx.py` is `field_sweep.py`'s `main()` with five more drivers
in the bracket's own form (braking share, corner share, passes):
**late10 / late15 / late20 / late30** brake as `late` (1.0) and carry
1.10 / 1.15 / 1.20 / 1.30 of the line's advised corner speed (`late` is 1.06,
`flat` 9.0). They are the gap between the record's two drivers: `late`
brakes for every corner, `flat` never lifts and hits the walls square; a
driver who arrives a little too fast and lets the wall take it — the owner's
"full speed … riding the walls" — was never measured.

**Solo laps** (`--solo --laps`, the flying laps), against the leaders' laps
(the pole car's in every race here: STREET CUP 1 **61.87**, PRO TROPHY 3
**55.40**):

| car + parts | late (the record's) | late10 | **late15** | late20 |
|---|---|---|---|---|
| GLACIER X4 + INTERCOOLER + RACE CAMS (STREET CUP 1) | 62.57, 62.55 (the record's 62.57) | 61.73, 61.73 | **61.17, 61.17** | 62.05, 61.83 |
| BISON V8 + INTERCOOLER + RACE COMPOUND | (63.20, the record) | — | **61.75, 61.72** | 62.20, 62.13 |
| HALCYON C + INTERCOOLER + RACE CAMS | (65.25, the record) | — | 63.50, 63.47 | 65.52, 65.30 |
| SPARRA RS + INTERCOOLER + LIGHT FLYWHEEL | (69.22) | — | 67.62, 67.65 | — |
| HALCYON C stock | 71.78 (record) | — | 70.12, 70.13 | — |
| NOVALUX S + INTERCOOLER + RACE COMPOUND (PRO TROPHY 3) | 56.48–56.53 (races) | 55.73–55.82 (races) | **55.23, 55.23, 55.23** | 55.28, 55.25, 55.22 |

The GLACIER X4 with two parts laps STREET CUP 1 **1.1 % quicker than its
leader**; the BISON V8 with two parts 0.2 % quicker; the NOVALUX S with two
0.3 % quicker than PRO TROPHY 3's. The record's "the bracket's quickest on
this circuit is the late-braking driver in every car measured" and "the
leader 1 % a lap quicker than the quickest lap measured there" are true only
of the drivers it ran.

**Whole races** (`--laps`; "+x" the leader x s ahead at the player's flag):

| STREET CUP 1 | back | front row (`--last 2`) | pole (`--last 1`) | pole + rocket |
|---|---|---|---|---|
| GLACIER X4 + IC + CAMS, late | 2nd +3.93 (the record's) | 2nd +2.28 (the record's) | — | 2nd +2.03 |
| GLACIER X4 + IC + CAMS, late10 | 2nd +1.27 | 2nd +0.63 | — | 2nd +0.68 |
| **GLACIER X4 + IC + CAMS, late15** | 2nd +0.67 | 2nd +0.62 | 2nd +0.62 | **1st, by 2.22 s** (laps 63.00, **61.15, 61.08**; the leader 61.83, 61.88) |
| GLACIER X4 + IC + CAMS, late20 | 2nd +1.27 | 2nd +1.18 | — | 2nd +1.20 |
| GLACIER X4 + IC + CAMS, late30 / flat | 2nd +19.93 / +23.03 | — | — | — |
| GLACIER X4 + IC + FLYWHEEL, late15 | — | — | — | 2nd +0.72 |
| BISON V8 + IC + COMPOUND, late / late15 | — | 2nd +4.17 / +0.65 | — | late10 2nd +1.80, late15 2nd +0.65 |
| HALCYON C + IC + CAMS, late15 | — | 2nd +5.18 | — | 2nd +5.17 (late10 +7.43) |
| HALCYON C + TURBO KIT + WIDE WHEELS (audit-1's winner), late | 2nd +18.10 (the record's) | 2nd +17.03 | — | 2nd +16.10 |
| … the same, late15 / flat | 2nd +14.47 / +40.47 | — | — | — |
| stock HALCYON C: sweep / late / flat | 2nd +36.82 / +31.27 / 5th | — | — | sweep 2nd +34.93, pack 2nd +34.63 |

| PRO TROPHY 3 | back | front row | pole + rocket |
|---|---|---|---|
| NOVALUX S + IC + COMPOUND, late | 2nd +5.48 (the record's) | 2nd +4.62 (the record's) | 2nd +4.20 |
| … late10 | 2nd +2.47 | 2nd +1.93 | 2nd +1.75 |
| … late15 | 2nd +0.65 | 2nd +0.87 | 2nd +0.62 |
| … late20 | — | 2nd +0.60 | 2nd +0.62 |
| … flat | 2nd +28.55 | — | — |
| NOVALUX S + IC + CAMS, late | — | 2nd +4.68 | — |
| stock NOVALUX S, late | 2nd +21.55 (the record's) | — | — |

Where a car that laps quicker than the leader alone finishes 0.6 s behind it,
its flying laps in the race are the leader's to the hundredth (61.85–61.92
on 61.87): the script caught the leader and sat behind it — the sweep's
passing logic pulls out only for a car slower than itself by 40/256 texel a
tick, and the AEGIR LM is not. When the rocket start from pole puts it ahead
(the run that won), it laps 61.15 and the leader cannot follow. A player who
can pass a car of the same speed wins STREET CUP 1 in a GLACIER X4 with two
parts. I cannot say how many players drive this way; the owner told us he
does ("full speed … like I do").

So by the line the remediation drew (the cars of the event's class or lower
with their best two parts), the owner's rule is broken on STREET CUP 1 and
holds by 0.6 s on PRO TROPHY 3 only because the scripts cannot pass. The
HALCYON C — the car the owner named — is beaten everywhere (5–40 s).

**The owner's v0.3 "half a lap" — the diagnosis verified.** On v0.3
(`78e5c826…`, built from `75d530d9`), with v0.3's own `field_sweep.py`
(`<scratch>/bin/v03race.py`: the garage car replaced, the bracket's two
numbers patched into v0.3's `pad_for`):

| v0.3 STREET CUP 1 | place | player's laps | the five rivals' flying laps |
|---|---|---|---|
| stock HALCYON C, sweep | 2nd (the v0.3 tool's `ahead`: +2.42) | 74.68, 73.67, 73.68 | 80.13, 78.60, 78.33, 77.30, pole 73.22 / 73.55 |
| + TURBO KIT + WIDE WHEELS, sweep | **1st**, by more than the run home | 70.40, **69.35, 69.40** | 80.13, 78.60, 78.33, 77.27, 72.60 |
| + TURBO KIT + WIDE WHEELS, late | **1st** | 68.45, 67.45, 67.37 | 80.13, 78.60, 78.33, 77.27, 72.60 |
| + TURBO KIT + WIDE WHEELS, flat (v0.3's `pad_for`, 9× the advised corner speed) | 2nd, +4.57 | 75.98, 75.15, 74.98 | …, pole 74.13, 74.28 (eased: the catch-up, the player behind) |
| `--parked 2` (no player) | — | — | 80.13, 78.60, 78.33, 77.27, 72.60 |

The rivals' race laps are their parked laps to the hundredth (no rescue, no
easing with the player ahead); the four slow cars were 10–13 % slower than
the two-part HALCYON by design. Not a programming error: the field. ✓

### 3.2 The rocket start

`<scratch>/bin/rk.py E L` is the round-4 test's own `start_lead` (the event's
field on the grid, the player on the slot for place L, the sweep's steering
with B held): every car's progress along the grid's heading, plain and
rocket. Gain = the rocket start's progress over the plain one; "on r4" =
the player's lead over rival 4 (the car beside and a row ahead from
mid-grid); "on r5" = over the quickest rival.

| start | gain at 0.5 / 1 / 1.5 / 2 / 3 s (texels) | plain → rocket at 1 s | plain → rocket at 3 s |
|---|---|---|---|
| SUNSET BAY mid-grid | +9 / +33 / +45 / +57 / +76 | on r4 −8 → **+25** | on r4 +13 → +89 |
| NEON HARBOR mid-grid | +9 / +33 / +56 / +75 / +105 | on r4 −12 → **+21** | on r4 −26 → +79 |
| RED MESA mid-grid | +10 / +34 / +48 / +59 / +75 | on r4 −3 → **+31** | on r4 +27 → +102 |
| GRAND CIRCUIT mid-grid | +9 / +32 / +46 / +57 / +71 | on r4 −5 → **+27** | on r4 +17 → +88 |
| SUNSET BAY pole | +9 / +32 / +56 / +76 / +107 | on r5 +16 → +48 | on r5 −8 → **+99** |
| NEON HARBOR pole | +9 / +33 / +56 / +75 / +117 | on r5 +6 → +39 | on r5 −129 → **0** |
| RED MESA pole | +10 / +35 / +59 / +79 / +101 | on r5 +17 → +52 | on r5 −2 → **+92** |
| GRAND CIRCUIT pole | +9 / +33 / +55 / +73 / +96 | on r5 +16 → +49 | on r5 −30 → **+66** |

The record's mid-grid numbers reproduce (SUNSET BAY +25, NEON HARBOR +21,
RED MESA +31 at 1 s). A nailed start is past the car beside by more than a
car's length within a second everywhere and 57–79 texels (three grid rows)
up on a plain start at two seconds; from pole it holds off the quickest
rival that passes a plain start in 1–3 s (on NEON HARBOR only to level at
3 s). Whether it *looks* obvious from the camera: NOT VERIFIED (needs
eyes). PAL and NTSC: every position identical at 0.5–3 s on six of the
eight starts; the two others differ by one texel at one instant (SUNSET
BAY pole, plain, at 1.5 s; RED MESA mid-grid, rocket, at 3 s) — the harness
steers once a frame, so a PAL frame's second tick repeats the pad; the tick identity of the boost
itself is the rocket test's (B only, no steering), which passes on both.
No-cheese rules: the rocket test's `before / after / mash / letgo` cases
pass on both consoles (plain launch tick for tick, no squeal).

**The squeal** (`<scratch>/bin/snd.py`: every S-DSP voice every frame, a
real STREET CUP 1 start from mid-grid; voices 6/7 are the effects'). In a
plain start the engine (source 29) holds voice 7 throughout and `count_go`
(source 7) voice 6 for 30 frames. In a rocket start `count_go` moves to
voice 7, `rocket_squeal` (source 30, pitch `$0F80` → `$1120` → `$0FC0`, the
effect's source) takes voice 6 on frame +1 and holds it **24 frames NTSC /
19 PAL** (0.40 / 0.38 s); the engine is on **no** voice for frames +1…+27
NTSC (0.45 s) and +1…+22 PAL (0.44 s): after the squeal another effect
(source 24, two frames) takes the voice before the engine's next grain. So
the engine note is gone for ~0.45 s, slightly longer than the record's
"for its 0.38 s". The squeal's voice volume is 40 (`$28`) against the
engine's 29 and `count_go`'s 42, envelope full. Whether that reads as a
satisfying launch or as the engine cutting out: I cannot hear it (N9, LOW).

### 3.3 HARD

**What 12,000 CR buys.** Car stats are level sums (`fgt_model.levels`: the
driving model reads nothing else), so I enumerated every purchase within the
purse — the PICO 13 with ≤ 5,500 CR of parts (97 distinct level vectors) and
the SPARRA RS with ≤ 2,200 (10) — and kept the Pareto frontier (17 + 5).
Raced whole on HARD from the back (each event's best bracket driver per the
record, plus others):

| buy | ROOKIE CUP 1 | ROOKIE CUP 2 | ROOKIE CUP 3 |
|---|---|---|---|
| PICO 13 + CLOSE RATIOS + SPORT EXHAUST (the record's best) | late3 2nd +4.58; late 2nd +5.20; late10 6th; late15 6th | brake 2nd +5.95; sweep 2nd +6.83; late10/15 6th | late 2nd +6.92; late3 +7.42; late10 +6.58; late15 +6.40 |
| SPARRA RS + SPORT EXHAUST + LIGHT SEATS | late3 2nd +5.02; late 2nd +8.58; late10 2nd +10.37; late15 5th | brake 3rd +12.87; sweep 2nd +5.15; late10/15 6th | late 2nd +9.20; late3 +9.52; late10 +8.87; late15 +8.42 |
| PICO + SPORT EXHAUST + RACE MANIFOLD + WIDE WHEELS (new) | late3 2nd +4.75 | brake **2nd +4.73** (flying 66.03, under the record's frontier 66.52) | late 2nd +10.23 |
| PICO + EXHAUST + MANIFOLD + SPRINGS (new) | 2nd +5.38 | 2nd +7.42 | 2nd +10.52 |
| PICO + ECU + MANIFOLD + EXHAUST + SEATS | 2nd +6.85 | 2nd +5.68 | 2nd +9.13 |
| PICO + ECU + PORT+POLISH + SEATS (new) | 4th | 3rd | 6th |
| PICO + EXHAUST + WIDE + SPRINGS + SEATS (new) | 2nd +8.45 | 2nd +10.77 | 3rd |
| PICO + ECU + WIDE + SPRINGS + SEATS (new) | 3rd | 2nd +8.73 | 6th |
| SPARRA + ECU + SEATS (new) | 2nd +9.87 | 4th | 3rd |
| **after earnings:** SPARRA + ECU, EXHAUST, MANIFOLD, CLOSE RATIOS, WIDE (+9,900) | **1st by 3.80** | **1st by 5.08** | **1st** by more than the run home |

Nothing the purse buys wins any of the three, with any bracket driver or the
wall-riding ones (which go off these circuits' roads: 9–19 % off); the
upgraded SPARRA wins all three (the record's numbers to the hundredth). ✓

**Later HARD events** (not re-swept by the remediation), the class car and
round 4's six cheap parts (`0,6,9,10,12,14`), full brakes:

| HARD | result |
|---|---|
| STREET CUP 2 | 1st by 1.85 s |
| STREET CUP 3 | 1st by more than the run home |
| PRO TROPHY 1 | 1st by more than the run home |
| WORLD GP 1 | **2nd, +0.08 s** (round 4: 1st by 1.87); the NOVALUX S at every level 15 (`1,2,3,4,7,8,11,13,15,18`) wins by more than the run home |
| WORLD GP 2 | the AEGIR LM at every level 15, brake: 1st by 4.85 s (late: 5th, 14 % off the road) |
| **GRAND FINAL** | the AEGIR LM at **every level 15** (the best car the game has): **2nd +0.25 s** (brake) and **2nd +0.27 s** (late); its flying laps 57.4–58.9 against the pole car's 57.8–57.9, 5–8 % off the road (N5) |

None is shown impossible; the HARD GRAND FINAL is at the very edge of the
best car in the game with the bracket's drivers.

### 3.4 The rival kernel: passing when needed

`<scratch>/bin/letby.py` races a whole event (the sweep's driver, or the
player parked) with the field as designed (`asis`) or with
`fgt_lines_cases.py`'s reversed pace (`swap`: rivals 1↔5, 2↔4), and logs
every let-by (a rival with CF_LET > 0: who passes it, how long, the player's
position relative to it), CF_HELD, contacts from the kernel's hold, ticks
off the road, the order held 2 s, laps; `alone` = each rival's lap alone on
its line at its (swapped) pace (`lines_model`).

| case | pace order (alone) | final order | rival-rival contact / off-road | notes |
|---|---|---|---|---|
| GRAND FINAL reversed, parked (the test's case) | 1, 4, 3, 5, 2 | **1, 4, 3, 5, 2** ✓ | 0 / 0 | car 4 (2 % quicker than car 5) by at 24 s; car 1 by all at 133 s |
| GRAND FINAL reversed, sweep racing, six laps | 1, 4, 3, 5, 2 | 1, 4, **5, 3**, 2 | 0 / 0 | car 3 (0.7 % quicker than 5) pulls alongside car 5 on WIDE every lap, car 5 lifts an eighth for 271–287 ticks, car 3 runs out of window in the next bend and drops back (`PASS` 523 → 779 → 75: push, back, home) — **four times, every lap from lap 3**; car 3 laps 66.12–66.15 against 65.23 alone (N2) |
| STREET CUP 3 (GRAND CIRCUIT) reversed, parked | 4, 1, 3, 5, 2 | 4, **3, 1**, 5, 2 | 0 / 0 | car 1 (1.6 % quicker than car 3) behind it for three laps at its pace (77.67–77.73 against 76.48 alone) |
| STREET CUP 3 reversed, sweep racing | 4, 1, 3, 5, 2 | 4, 3, 1, 5, 2 | 0 / 0 | the same; and a let-by in front of the player (§ below) |
| **WORLD GP 1 (RED MESA) reversed, parked, six laps** | **1**, 4, 2, 3, 5 | 4, 5, 3, **1**, 2 | 0 / 0 | car 1 — **4.5 % quicker than car 5, 2.9 % than car 3** — never gets by either in six laps (3 min 50 s): laps 39.57, 39.62, 38.85, 38.40, 38.87, 38.95 against 37.23 alone; CF_HELD peaked at 79 (> 45), one let-by asked of car 2 only (N2) |
| WORLD GP 1 reversed, sweep racing | 1, 4, 2, 3, 5 | 4, 1, 5, 3, 2 | 0 / 0 | car 1 by car 3 at 121 s, car 5 at 130 s (three laps of a five-lap race) |
| ROOKIE CUP 2 reversed, sweep racing (the give-way test's case) | 4, 1, 3, 2, 5 | 4, 3, **2, 1**, 5 | 0 / 0 | **car 2, 2.9 % slower, asks car 1 to let it by**: car 1 lifts to 7/8 (770 against 879) for **1,128 ticks (19 s)** down the straight with car 2 level beside it at its own top (774), and ends behind it (N3; `<scratch>/logs/tr_swap_1_sweep.log`, the case with `FGT_TRACE`) |
| designed fields (GRAND FINAL sweep, ROOKIE CUP 3 pack, STREET CUP 2 sweep, STREET CUP 3 pack) | — | the pace order | 0 / 0 | **no let-by in any**; CF_HELD peaked at 30 and 49 (the pack driver disturbing STREET CUP 3) without a pass beginning |

**The let-by and the player.** In the designed fields no let-by happened
(four whole races, incl. two with the pack driver ramming the field), so a
player in normal play should not meet one. In a reversed field it can happen
in front of him: STREET CUP 3 reversed, at 9.9 s car 5 lifted for car 4 with
the player 160 texels behind; the sweep's driver closed to 10 texels and
touched it on **11 ticks** during the lift. The same race on a build with
the lift removed (`<scratch>/nolift`, `8f22de1c…`) has 1 contact tick there.
Whether a car lifting by an eighth in front of you looks like a brake-check:
NOT VERIFIED (eyes); it is a lift of 1/8 of pace, not a stop. The player's
car is never "let by" or asked (fgtl_seek scans rivals only, `ldy #2`), so
the player cannot trigger it on purpose or have its own car slowed.

### 3.5 The grid by the last finish

`letby.py E sweep … asis LAST [rocket]` with `FGT_SECONDS=30` (and
`FGT_HARD=1`): rival-rival contacts, rivals off the tarmac, rival-player
contact ticks in the first 30 s.

| event, slot | rival-rival | rivals off the road (ticks) | rival-player contact ticks (when) |
|---|---|---|---|
| ROOKIE CUP 1 mid-grid / pole + rocket | 0 / 0 | 0 / 0 | 0 / 0 |
| STREET CUP 1 mid-grid / 4th + rocket | 0 / 0 | 0 / 0 | 29 (19–24 s) / 16 (2 at 0.8 s, the rest 19–23 s) |
| STREET CUP 2 4th, NORMAL / HARD + rocket | 0 / 0 | 0 / 0 | 10 (21–22 s) / 38 (2 at 0.8–1.6 s, the rest 19–29 s) — the record's 38 |
| STREET CUP 3 mid-grid | 0 | 0 | 0 |
| GRAND FINAL mid-grid + rocket | 0 | 0 | 1 (0.95 s) |
| ROOKIE CUP 2 4th / ROOKIE CUP 3 mid-grid | 0 / 0 | 0 / 0 | 0 / 0 |
| WORLD GP 1 pole + rocket, HARD | 0 | 0 | 3 |
| **PRO TROPHY 2 mid-grid, HARD** | 0 | **rival 3: 156** | **96** (from 4.1 s: the player and rival 3 side by side 10–14 texels apart at equal speed for ~4 s, the rival shoved off its line and onto the grass) |
| PRO TROPHY 2 mid-grid, HARD + rocket | 0 | **rival 2: 67** | 87 |
| PRO TROPHY 2 mid-grid, NORMAL / back, HARD | 0 / 0 | 0 / 0 | 16 / 11 |

The contact the record names (up to 38 ticks from mid-grid) is mostly not at
the launch: 0–2 ticks there, the rest 19–29 s in, where the sweep's driver
catches a slower rival in a bend; the speeds at contact are equal (the
kernel's push), a nudge rather than a hit. Whether a player feels it as a
defect: NOT VERIFIED (hands). The PRO TROPHY 2 case is different: a rival is
pushed off the road by the player driving alongside it. The merge's build
(`m0`) gives **the same 96 contact ticks and 156 off-road ticks** in the
same start: pre-existing, not the remediation's (N4).

### 3.6 NORMAL, all twelve events

`field_sweep.py E --laps --frozen <scratch>/frozen/fin` (the sweep's driver,
the stock class car, a fresh career: the back of the grid). Place, race
time, the pole car's flag ahead of the player's:

| event | place | race | leader | the record |
|---|---|---|---|---|
| ROOKIE CUP 1 | 2nd | 113.0 s | +0.75 | 2nd, 113.0, +0.75 ✓ |
| ROOKIE CUP 2 | 2nd | 148.1 s | +0.93 | ✓ |
| ROOKIE CUP 3 | 2nd | 143.2 s | +0.33 | ✓ |
| STREET CUP 1 (NEON HARBOR) | 2nd | 224.2 s | +36.82 | ✓ |
| STREET CUP 2 | 2nd | 128.8 s | +1.18 | ✓ |
| STREET CUP 3 | 2nd | 221.6 s | +0.87 | ✓ |
| PRO TROPHY 1 | 2nd | 175.0 s | +1.33 | ✓ |
| PRO TROPHY 2 | 2nd | 148.6 s | +0.92 | ✓ |
| PRO TROPHY 3 (NEON HARBOR) | 2nd | 252.3 s | +28.97 | ✓ |
| WORLD GP 1 | 2nd | 185.0 s | +0.78 | ✓ |
| WORLD GP 2 | 2nd | 263.2 s | +0.73 | ✓ |
| GRAND FINAL | 2nd | 363.5 s | +0.63 | ✓ |

All twelve reproduce the record's table to the hundredth: the stock car is
second everywhere, the leader 0.3–1.3 s up except on the two NEON HARBOR
events (29–37 s, by design). The pack driver (`--noline`) on six events:
2nd on five (+0.10 to +1.07), **1st on STREET CUP 3 by 0.10 s** — on the
merge build it was 2nd, +0.72 (N7).

**Is the NEON HARBOR stock-car runaway against the design or the owner's
words?** No: `design.md` §1.2 now drops, there only, "the stock car is 2nd
by a second or two", and the owner's rule speaks of what must not win, not
of the stock car's gap. The stock car still finishes 2nd because cars 1–4
are designed against it. What a stock-car player sees is a lone leader
21.5–37 s up the road and the rest behind — whether that is a good race to
drive is a feel question (NOT VERIFIED).

## 4. Frame cost

`tools/fgt/frame_scan.py E [--noline] [--hard] [--last 1] [--rocket] --frozen
<scratch>/frozen/fin`, whole races green → flag → run home, every frame,
`SF_REGION` ntsc / pal. "sweep" the sweep's driver, "pack" `--noline`.
Budget 95 %: 248.9 of 262, 296.4 of 312.

| event (circuit) | driver | level | grid | rocket | NTSC to the flag / after (262) | PAL to the flag / after (312) | dropped |
|---|---|---|---|---|---|---|---|
| STREET CUP 1 (NEON HARBOR) | sweep | NORMAL | back | yes | 222 (84.7 %) / 147 | 269 (86.2 %) / 189 | 0 |
| STREET CUP 1 | pack | NORMAL | back | — | — | **280 (89.7 %)** / 193 | 0 |
| STREET CUP 1 | sweep | HARD | pole | — | — | 255 / 187 | 0 |
| STREET CUP 1 | pack | HARD | back | yes | 222 / 155 | 264 / 193 | 0 |
| ROOKIE CUP 3 (SAKURA RING) | sweep | NORMAL | back | yes | **224 (85.5 %)** / 160 | 279 / 199 | 0 |
| ROOKIE CUP 3 | pack | NORMAL | back | — | — | **290 (92.9 %)** / 200 | 0 |
| ROOKIE CUP 3 | sweep | HARD | pole | — | — | 242 / 193 | 0 |
| ROOKIE CUP 3 | pack | HARD | back | yes | 223 / 166 | 262 / 199 | 0 |
| ROOKIE CUP 2 (PINE RIDGE) | sweep | NORMAL | back | yes | 212 / 173 | 269 / 201 | 0 |
| ROOKIE CUP 2 | pack | NORMAL | back | — | — | 261 / 195 | 0 |
| ROOKIE CUP 2 | sweep | HARD | pole | — | — | 254 / 199 | 0 |
| ROOKIE CUP 2 | pack | HARD | back | yes | 219 / 160 | 279 (89.4 %) / 196 | 0 |
| STREET CUP 3 (GRAND CIRCUIT) | sweep | NORMAL | back | yes | 218 / 162 | 271 / 180 | 0 |
| STREET CUP 3 | pack | NORMAL | back | — | — | 274 / 185 | 0 |
| STREET CUP 3 | sweep | HARD | pole | — | — | 239 / 191 | 0 |
| STREET CUP 3 | pack | HARD | back | yes | 218 / 153 | 266 / 188 | 0 |

Every rocket run gave `(US_RKT, US_BOOST) = (1, 46)` at the green; every
pole run started on grid place 1. The record's binding PAL race (ROOKIE CUP
3, pack, from the back) gives **290 of 312 (92.9 %), the record's number
exactly**; the worst NTSC frame is 224 (85.5 %), the record's figure for the
same race.

**The prior 293 stress case** — PINE RIDGE, B + LEFT held from the green into
the merging field (the lines audit-2's `fscan.py`, copied to
`<scratch>/bin/fscan.py` with `--last` / `--rocket` added), 30 s, PAL with
the frame phase poked to 0–4 at the green: **261, 271, 276, 276, 279**; B +
RIGHT at phase 2: 274; NTSC B + LEFT: 220; from mid-grid with a rocket start
(phase 2): 258; from pole with a rocket, steering into the nearest rival:
231. The worst is **279 of 312 (89.4 %)**, below the 293 that audit measured
on the kernel before the remediation. None over 95 %, none dropped, NTSC or
PAL.

## 5. Width and memory discipline (`git diff a349eb67 -- '*.asm' '*.inc' '*.toml'`)

- **The car block** (62 → 64 fields): `forge_gt.inc` adds `CF_HELD`,
  `CF_LET` and `FGT_CAR_FIELDS = 64` with `.assert CF_LET + 1 =
  FGT_CAR_FIELDS`; `state.toml` `cars = "u16[384]"` (64 × 6); `fgt_race.asm`
  asserts `US_CARS_SIZE = FGT_CAR_FIELDS * FGT_CAR_STRIDE` and that the block
  stays under `$2000` (DB = 0 addressing) — both assemble. Users: the
  assembler aliases (`CAR_HELD`, `CAR_LET`); `fgtr_arm` clears only the
  steering fields up to `CF_ST` (unchanged); `fgtl_arm` clears HELD and LET
  for each rival; `play.FIELDS` gained `HELD`, `LET` (every Python reader —
  `play.Career.cars`, `lines_watch._put`, `fgt_lines_cases.put`,
  `field_sweep.park_rivals`, `fgt_drive`, the round-4 test's `FIELD` — indexes
  by name or `len(raw)`, none by a hard count). No other user of the block's
  size exists (grep for 62/372/`FGT_CAR_FIELDS`). The player's own HELD/LET
  are never written (`fgtl_seek` and the pass scan rivals from Y = 2) and
  never read for the player.
- **Width**: every new label and branch target carries `.a16` / `.i16`
  (`@nolet`, `@ylvl`, `@ysub`, `@someone`, the `:` targets); the hold
  branch's `txa / lsr / adc z:US_TICKS / and #3` is A16; the candidate loop's
  `pha / phy / pha / pha` and `pla / pla / ply / pla` are words both ways in
  A16/I16 and `pla`/`ply` leave C (fgtl_clear's answer) as the code relies on;
  `ldy a:CAR_HELD, x` before `fgtl_switch` clobbers Y, which `fgtl_switch`
  does not read on entry. `fgt_snd.asm` changes only the queued effect's id
  (A8, as before). `width_lint` 0 findings.
- New TICK constants (`FGT_LN_PATIENCE`, `FGT_LN_LET`) carry `; TICK: ok —`
  notes; tick-check 0 new.

## 6. Falsification (one-line plants)

In a copy of the tree (`git archive HEAD` → `<scratch>/plant`, clean md5
`89120d2b…`), `<scratch>/bin/plant.py`: the clean md5 first, one line
changed, the named test (one pytest process, which rebuilds), the file
restored byte for byte and touched, rebuilt, md5 back to clean — every plant
`restored (bytes identical: True); ROM md5 89120d2b… == clean`. The worktree
itself was never planted.

| plant | change | planted ROM | test → result |
|---|---|---|---|
| held_stz | `fgtl_pass`: `dec a:CAR_HELD, x` → `stz` (the held count cleared whenever nobody is in the way) | `b31a2724…` | `test_a_rival_held_up_by_a_slower_one_gets_by` → **red**: `rival 4 (alone 64.20 s) did not get by rival 5 (65.67 s): order [1, 5, 4, 3, 2]` |
| yield_spd | `@ylvl: lda a:CAR_TGTE, y` → `CAR_SPD, y` (A2-3's give-way cap back to the passed car's speed) | `2e74469b…` | `test_a_give_way_in_a_reversed_grid_neither_grinds_nor_crawls` → **red**: `rivals touched: [[1221, 1, 2], [1223, 1, 2]]` |
| boost25 | `FGT_BOOST_TICKS = 45` → `25` | `a0640922…` | `test_a_nailed_start_pulls_away_from_the_cars_beside` → **red**: `the rocket start is +15 texels on rival 4 at one second` |
| hard_rc1_t0 | HARD ROOKIE CUP 1's pole car tune 2 → 0 | `72513020…` | `test_hard_is_not_won_with_the_starting_purse_but_is_with_upgrades` → **red**: `the starting purse's car finished 1` |
| pt3_fury | PRO TROPHY 3's pole driver DEMON → FURY | `b4d7257d…` | `test_the_leaders_beat_what_a_new_career_can_bring` → **red**: `PRO TROPHY 3: the leader laps 57.58, the quickest a new career brings 56.52` |
| allout_off | `ALL_OUT_TRACKS = (2,)` → `()` (catch-up easing back on NEON HARBOR) | `ab0bb98b…` | `test_no_car_a_new_career_brings_wins_on_neon_harbor[3]` → **green** (`1 passed`): an eased leader stays eight waypoints ahead of a car it is quicker than, so the late driver still does not win — the invariant held, not a blind test |
| bump_stz | `stz a:CAR_FOL, x` restored in `fgtl_bump` | — | `test_a_rival_in_a_contact_hold_still_follows_the_car_ahead` → **green** (`1 passed`): the other half of A2-2's remedy (the seek on the hold's turns) renews CF_FOL, so this half is redundant |

Five red on the assertion meant; two green, each explained by the code. What
no committed test can see: both NEON HARBOR tests use the record's quickest
lap (62.57 / 56.52) and the late driver (N1); the passing tests run one
circuit's reversed grid with the player parked (N2) and assert no order in
the give-way race (N3).

Afterwards in the worktree: `git status --short` shows only this report and
`docs/fgt/dx_paper_cuts_round4_race_audit2.md`; `git diff --stat` empty;
`build/forge_gt.sfc` `89120d2b…`.

## 7. Findings

| id | severity | finding | evidence | action |
|---|---|---|---|---|
| N1 | **HIGH** (the owner's binding rule fails; a false claim; tests that cannot see it) | NEON HARBOR: with a driver who carries 10–15 % more than the advised corner speed (between the bracket's `late` and `flat`; the owner's wall-riding), the record's own quickest reachable cars lap quicker than the leaders — GLACIER X4 + IC + CAMS 61.17 against 61.87 (1.1 %), BISON V8 + IC + COMPOUND 61.72, NOVALUX S + IC + COMPOUND 55.23 against 55.40 — and the GLACIER **wins STREET CUP 1** from pole with a rocket start (1st by 2.22 s). Everywhere else they finish 0.6–1.3 s behind only because the scripted driver cannot pass a car of its own speed. The record's "late is the quickest driver in every car" and "the leader 1 % quicker than the quickest lap measured" are false; `test_the_leaders_beat_what_a_new_career_can_bring` and `test_no_car_a_new_career_brings_wins_on_neon_harbor` read the late driver's laps only | §3.1; `<scratch>/logs/so3_*`, `so8_*`, `n3_gl_late15_l1r.log` | add a wall-riding driver (corner share ~1.10–1.20) to the bracket and to the laps the designer reads; redesign both leaders ≥ 1 % under the new quickest (≈ 60.55 / 54.7: the catalogue may need still quicker all-out drivers or tunes); race the tests from pole with the quickest driver |
| N2 | **MEDIUM** | "Pass when needed" holds on the one construction tested. On RED MESA's reversed field the quickest rival (4.5 % quicker than the car ahead of it, 2.9 % than the next) never gets by in six laps (3 min 50 s) with the player parked, and needs three laps with the player racing; on GRAND CIRCUIT (STREET CUP 3's field) a 1.6 %-quicker car stays behind for three laps; in the GRAND FINAL's reversed field with the player racing, a 0.7 %-quicker car pulls alongside, makes the other lift an eighth for 4.5 s, and drops back, every lap. No contact and no wheel off the road in any of them. Only reached with the pace reversed (the designed fields never hold anyone up) | §3.4; `lb_swap_9_parked6`, `lb_swap_5_*`, `lb_swap_11_sweep`, `tr_swap_11_sweep` | owner's call how quick "genuinely held up" is; if RED MESA's case counts, the pass window (fgtl_reach) needs the circuits' short straights, and the passing test needs more than one circuit and a player racing |
| N3 | **MEDIUM** | A let-by can be asked by a SLOWER car: CF_HELD counts "quicker than the car in its way here" (one bend), so in ROOKIE CUP 2's reversed field (the give-way test's own race) car 2, 2.9 % slower a lap, asks car 1 to let it by; car 1 lifts to 7/8 for 19 s down a straight with car 2 level beside it at its lower top speed, then car 2 is ahead and stays ahead. The give-way test passes (no contact, no crawl, no long give-way) and asserts no order | §3.4; `tr_swap_1_sweep.log` (PASS 515, car 1 770/879 from 38 s to 55 s) | ask only when quicker over the coming window (the TGTE over the strip, or the lap pace), end the lift when the passer is not gaining; assert the order in the give-way race |
| N4 | **MEDIUM** (pre-existing) | A player driving alongside a rival grinds it (96 contact ticks over ~4 s, equal speeds, 10–14 texels apart) and shoves it off the road (156 ticks on the grass): PRO TROPHY 2 HARD from mid-grid (67 off-road ticks of another rival with a rocket start). The merge build gives the same 96 / 156: not the remediation's. The record's grid claim ("none leaves the tarmac") is true of its ten starts only | §3.5; `gx_7_3_h_fin`, `gx_7_3_h_m0b` | owner: acceptable contact or not (the rivals never react to the player beside them); add this start to the grid test's list if it should not happen |
| N5 | **MEDIUM** (owner judgement) | HARD's GRAND FINAL is not won by the best car in the game: the AEGIR LM at every level 15, 2nd by 0.25 s (full brakes) and 0.27 s (late). Not shown impossible (a better human line could find 0.3 s), but no car or bracket driver wins it. WORLD GP 1 with round 4's six cheap parts is now 2nd by 0.08 s (was 1st by 1.87); a maxed NOVALUX S wins it | §3.3; `hl_e11_max_*`, `hl_e9_*` | owner: is a HARD final at the edge of the best car what "try your patience" means; the design text's round-4 "wins ten of twelve" is no longer what the final kernel does: of the four later events raced here with those six parts, three are won and WORLD GP 1 is lost by 0.08 s |
| N6 | **HIGH** (false claim; a gate red on the branch) | `make cleanroom` fails at `76cb7582`: the remediation record's §7 quotes the retail-named test name its first cleanroom run caught, so the record that says "cleanroom clean" trips the gate | §1; `<scratch>/logs/gate_cleanroom.log` | reword the sentence (no name); re-run the gates on the last commit |
| N7 | LOW | NORMAL STREET CUP 3: the stock car with the pack driver (never pulls out) now WINS by 0.10 s (merge build: 2nd, +0.72). The design rule is about the sweep's driver (2nd on all twelve, reproduced), and a better driver may win; this one is a worse one | `pk5_fin`, `pk5_m0` | note it; check why a car that never overtakes gains in the final kernel (likely the contact-follow change) |
| N8 | LOW | In a reversed field a let-by can happen just ahead of the player; the sweep's driver touched the lifting car 11 ticks (1 without the lift). None in the designed fields | §3.4 | none needed unless N2/N3 make let-bys common |
| N9 | LOW | The engine note is absent for ~0.45 s of a rocket start (the squeal 0.38–0.40 s plus a two-frame effect after it), not "for its 0.38 s" | §3.2 | correct the record's figure; a listener should judge whether the gap is noticeable |

Not a finding: the owner's v0.3 report is the field's design, as the
record says (§3.1); HARD's purse rule holds against every buy (§3.3); the
rocket start is a 32–35-texel gain at one second everywhere (§3.2).

## 8. Owner questions (only what the data and the decisions cannot settle)

1. **N1 — which cars must not win NEON HARBOR?** The remediation drew the
   line at the event's class or lower (the GLACIER X4 needs six replays of
   ROOKIE CUP 3, 29,500 CR). On that line the rule fails for a wall-riding
   driver. Redesigning against it puts the leaders near 60.5 s / 54.7 s;
   alternatively the GLACIER X4 (and the BISON V8) count as "a better car".
   The data cannot choose; your words ("a 2nd tier car with a couple
   upgrades") name the HALCYON C, which is beaten by 5–40 s.
2. **N2 — how quick is "genuinely held up"?** A 4.5 %-quicker car stuck on
   RED MESA for six laps seems to be inside your words; a 0.7–1.6 % car
   following for laps may not be.
3. **N5 — the HARD GRAND FINAL** at the limit of the best car: intended?

## 9. NOT VERIFIED

Feel and sound (§3.2, §3.4, §3.5): how the rocket's pull-away and squeal
look and sound, how a lifting car looks from behind, whether the start's
nudges or the PRO TROPHY 2 grind feel wrong. The profiling build
(`rival_cost.py`'s windows, A2-6) was not run. HARD's PAL/NTSC tick identity
beyond the rocket test and the region suite was not run separately (as in
audit-1).
