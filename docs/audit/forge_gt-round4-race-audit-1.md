# SUPERFORGE GT — round 4, the race side: audit-1

Independent audit of `claude/fgt-round4-race` at `6d8e544e` (base
`d681a89f`, `claude/fgt-baked-lines` before its remediation), against the
owner's round-4 words and the implementation record
`docs/audit/forge_gt-round4-race-impl.md`. No code was changed. Every number
here was measured by this audit on the Mesen2 lockstep core, each process
with its own `SF_MESEN_HOME`; scratch tools are named `<scratch>/…` and are
not committed. I cannot play or hear the game: where a judgement needs a
player's hands or ears it says so.

**Cut short.** The owner's machine was overloaded (load 55–65 on 8
threads); the orchestrator asked this audit to stop new emulator runs and
report. Everything not measured is marked **NOT VERIFIED**. The field and
frame numbers will be re-swept after the rival-AI remediation merges anyway.

**Verdict: REMEDIATE (small).** The four features work as built and every
suite passes; the remediation list is about claims and one user-visible
invariant (§8): the Dog-Leg is still flat-out-able in the circuit's
second event's car and any fast car (A1-1), the rocket start's cue sounds
after the boost has ended (A1-2), and the "4th track" / "2nd best car"
readings need the owner (open questions, §9) — on one plausible reading the
fourth circuit is still won by "the 2nd best car with two upgrades" (A1-3).

## 1. Build, suites, gates

- `make forge_gt` on `6d8e544e`: **`44bfb025498488c87f072508d72227b8`** — the
  claimed ROM. The base `d681a89f`, built from a `git archive` in scratch:
  `6317cea493421956f97f1be45544ea6e` — the claimed base.
- `make microzero racer`: `008b1904…` / `c6021c66…` on this branch, the same
  two md5s built from the base: the branch leaves the other games alone.
- Every forge_gt module, one pytest process each, in parallel, on the ROM
  above (pytest's summary line, verbatim):

| module | result |
|---|---|
| test_fgt_cars_convert | 16 passed in 16.92s |
| test_fgt_sky_convert | 30 passed in 17.65s |
| test_fgt_ui_convert | 20 passed in 8.68s |
| test_fgt_show_convert | 60 passed in 27.55s |
| test_fgt_tracks | 44 passed in 60.65s (0:01:00) |
| test_forge_gt_audio | 7 passed in 1545.11s (0:25:45) |
| test_fgt_tools | 14 passed in 1852.34s (0:30:52) |
| test_forge_gt_frontend | 31 passed in 2068.14s (0:34:28) |
| test_forge_gt_tuning | 22 passed in 3593.59s (0:59:53) |
| test_forge_gt_race_view | 26 passed in 3622.87s (1:00:22) |
| test_forge_gt_round4 | 21 passed in 3712.90s (1:01:52) |
| test_forge_gt_lines | 8 passed in 3868.13s (1:04:28) |
| test_forge_gt_region | 11 passed in 4288.45s (1:11:28) |
| test_forge_gt_race_rules | 22 passed in 10718.05s (2:58:38) |
| **total** | **332 passed, 0 failed** — the claim |

- Gates `make width-check tick-check time-check cleanroom map-check register
  rail-registered`: all exit 0 (width_lint 0 findings across 288 files;
  cleanroom clean; register OK; rail-registered OK).
- `git status --short` after all of it: empty (the two uncommitted audit
  files apart).

## 2. Per request

### 2.1 "4th track is way too easy … go ALL out … extend the one short S-curve" — PARTIAL

**The user-visible invariant, from the owner's words:** on the fourth
circuit the rivals drive flat out, a cheap car with a part or two cannot win
there, and the one short S-curve is long enough that a driver who does not
slow for it loses time — in the cars a player brings there.

**Which circuit and which S.** Both readings have evidence; I looked at
both circuits myself:

| | NEON HARBOR's Dog-Leg (changed) | RED MESA's Narrows (unchanged) |
|---|---|---|
| "4th track" | 4th circuit met in a career (STREET CUP 1, event 3) | 4th in the circuit list / `track_defs.py` (id 3); first met 5th (STREET CUP 2) |
| "way too easy" (base ROM sweeps, the rollout's record) | yes: the pack driver and the late-braking driver WON STREET CUP 1 | no: stock car 2nd for every bracket driver on both RED MESA events |
| "the one short S-curve" | a city grid of 90° corners: five S-shaped corner pairs, the Dog-Leg the short one (320 texels, now 480) | the circuit's blurb: "long sweepers … one tight chicane" — the Narrows is visibly THE S of that circuit (render crop `<scratch>/art/narrows.png`) |
| "make slowing down there not optional" (this audit's drive, `<scratch>/narrows_probe.py` / `dogleg_probe.py`, the round-4 test's method) | base: HALCYON C flat out 531 ticks vs best braked 524 — braking already 7 ticks quicker | today: flat out QUICKER than every braked run tried — HALCYON C 355 vs 401 (−46), BISON V8 378 vs 386 (−8), NOVALUX S 292 vs 334 (−42), through the sand |

So the career order and the "too easy" data point at NEON HARBOR; the
words "the one short S-curve" and "slowing … not optional" fit the Narrows
better (it is the only S on its circuit, and it is the one where slowing is
measurably pointless today). **Recommendation:** ask the owner (§9, Q1). If
the Narrows was meant, the same kind of lengthening (two control points of
`track_defs.py` track 3) is the fix; the all-out field change can stay where
it is if NEON HARBOR is also the "too easy" one.

**The Dog-Leg change, as shipped** (`track_defs.py` points 8 and 9, 160
texels south; lap length unchanged). Flat out against the best of 18 braked
runs (3 brake points × 6 speeds 420–1020), from top speed, ticks to a
waypoint past it:

| car | base ROM | this branch | slowing needed? |
|---|---|---|---|
| HALCYON C stock (STREET CUP 1's car) | +7 | **+32** (590 vs 558; the test's own numbers) | yes |
| SPARRA RS + TURBO KIT + WIDE WHEELS (the "reachable" car) | 0 | **+33** (581 vs 548) | yes |
| SPARRA RS + WIDE WHEELS + SPORT TYRES | — | 0 (544 vs 544) | no (the record says so) |
| MERIDIAN GT stock (the record's PRO TROPHY 3 reachable car) | — | **−18** (497 vs 515) | **no: flat out quicker** |
| NOVALUX S stock (PRO TROPHY 3's own car) | −43 | **−43** (452 vs 495) | **no: flat out quicker** |
| HALCYON C with all 20 parts | −2 | **−20** (405 vs 425) | **no: flat out quicker** |

The flat-out runs that win do so with 40–56 ticks of wall contact: on this
walled circuit a glancing wall costs a sixteenth of the speed a tick
(`fgtr_step`), so a quick car rides the walls through the S. The change
makes slowing necessary for the slow cars of STREET CUP 1, and — for the
fully upgraded HALCYON — made flat out relatively *better* (−2 → −20). See
A1-1. (Caveat, stated plainly: "quicker than every braked run tried" is not
"quicker than any possible braking"; but it is what "not optional" has to
beat, and the test grid is the record's own.)

**Art.** I viewed the committed overview and a full-resolution crop of the
re-rendered top-down image at the Dog-Leg against the base render
(`<scratch>/art/{old,new}_dogleg.png`), and twelve in-game screenshots from
the player's car stopped on the line through it from the tracked ROM
(`<scratch>/shots/dogleg_*.png`, montage `dogleg_montage.png`). Kerbs, walls
and road edges continue cleanly through both corners; the longer leg carries
its centre dashes and four chevrons (one before) in the circuit's style; the
HUD minimap shows the new shape. No seam, tile error or mismatched kerb
found. One cosmetic point: on the middle leg the chevrons sit on the centre
dashes (LOW, A1-9). Whether it reads well in motion: NOT VERIFIED (needs a
player's eyes).

**The all-out fields** (NORMAL, whole races, `field_sweep.py --laps`):

| STREET CUP 1 (NEON HARBOR) | place | leader at the flag |
|---|---|---|
| stock HALCYON C, sweep | 2nd, 226.4 s | +11.55 s |
| stock, late / late3 / brake / pack | 2nd / 2nd / 2nd / 2nd | +3.70 / +7.53 / +8.53 / +9.13 s |
| SPARRA RS + TURBO KIT + WIDE WHEELS: sweep / late / late3 / brake / pack | 2nd for all five | +9.62 / **+3.60** / +6.13 / +7.93 / +13.67 s |
| the same car on the BASE ROM, late | **1st** by 1.02 s | — |
| **HALCYON C + TURBO KIT + WIDE WHEELS**, late / brake | **1st** (every rival behind at the scene's end) / 2nd (+0.40 s) | — |
| HALCYON C with all 20 parts, sweep / brake | 1st / 1st (by more than the run home) | — |

| PRO TROPHY 3 (NEON HARBOR) | place | leader |
|---|---|---|
| stock NOVALUX S, late / brake | 2nd / 2nd | +3.77 / +11.07 s |
| MERIDIAN GT + TURBO KIT + WIDE WHEELS, late | 2nd | +5.73 s |

All reproduce the record's numbers to the hundredth. Read against the
owner: the leader is 3.6–3.8 s up the road from the best scripted driver
and 9–14 s from the ordinary ones — for a careful player it is a runaway, for
a good one it is a target; whether that is "tough but fair" needs a
player's hands (NOT VERIFIED). No scripted driver wins it in the SPARRA
with two parts. But the event's own class car, the HALCYON C, wins it with
TURBO KIT + WIDE WHEELS and the late-braking driver (A1-3). Pole start
safety on NEON HARBOR: §2.3.

### 2.2 The rocket start — ✓ (mechanics), PARTIAL (the cue)

**Invariant:** pressing the throttle between the last beep and the green
gives a short, noticeable, felt and heard boost; nothing else does
(holding early, mashing); same on both consoles.

Measured (`<scratch>/rkt_probe.py`, HALCYON C on SAKURA RING's start
straight, rivals parked, 17 press patterns × NTSC and PAL):

| B pressed from US_TIMER … (held to the green) | NTSC | PAL |
|---|---|---|
| 62, 61, 60 (before the last beep) | no boost | no boost |
| **59 (the beep's own tick)**, 58, 45, 30, 2, 1, **0 (the green's tick)** | boost (US_BOOST 31, EV_BOOST tick 201) | identical |
| after the green | none | none |
| mashing: two presses in the window (30/20; 40/38) | spoiled (US_RKT 2) | identical |
| pressed at 30, let go at 1 | none | none |
| pressed at 30, let go at 2 and pressed again on the green's tick | boost (a press in the window) | identical |
| held from before the beep, let go at 50, pressed at 40 | boost | identical |

The window is exactly 60 ticks (59..0) on both consoles; on PAL the beep's
tick is a frame of its own in this race's frame cadence (the two-tick frame
falls on 57/56), so no PAL press is lost at the beep. The grid has no pause
(START is ignored until a second into the race), so there is no
pause-in-the-countdown exploit. Speeds tick for tick equal on the two
consoles. The boost: HALCYON C 219 vs 144 (8.8) at tick 230, 300 texels
reached 14 ticks (0.23 s) sooner, 49 texels ahead at tick 500; PICO 13
18 ticks; AEGIR LM 10 ticks — the record's numbers. Cost: `fgtr_rocket` is
~15 instructions a grid tick; trivially cheap.

Fairness: "held from before the beep" earns nothing, but releasing and
pressing again anywhere in the last second does — so the skill asked is
"press once in the last second", a generous window (a well-known kart
racer's is a fraction of that). That matches the owner's words ("between
the last beep and start") literally; whether it should be tighter is an
owner question (§9, Q3).

**The cue** (A1-2): EV_BOOST is raised on tick 201, but the effect voices
(DSP voices 6/7) show the start's `count_go` (uninterruptible, ~0.5 s) and
the engine grain occupying both effect channels; the only sample that
appears in boosted runs and never in plain ones (source 24, the squeal)
first sounds on frame **38 after the green on NTSC and frame 32 on PAL —
about 0.63 s after the green, after the 0.5 s boost has ended**. Nothing
visual marks the boost. So the player hears a squeal a moment after the
boost is over. I cannot hear whether that reads as a reward; the record's
"cue on race tick 201" is the event bit, not the sound.

Interaction with the start: from the back of the grid the rocket car meets
the car ahead about 10 ticks earlier (first contact tick 46–48 vs 57–64),
with similar or fewer contact frames; never a rescue or a rival off the
tarmac (all six circuits, §2.3).

### 2.3 The grid by the last finish — ✓

**Invariant:** after finishing Nth, the next race (any event) starts the
player in grid slot N; the badge says N from the lights; a first race or an
old save starts at the back; nothing breaks at the start.

- Finished 1st … 6th through the race's own end path (place set, PHASE 3,
  the results page's `res_apply`), then a **power cycle** (the battery as
  left) and the next event (PINE RIDGE): for every N, the career's byte 53,
  the battery's byte 53 and the reloaded career's byte 53 all N; credits
  kept (the checksum holds); all six cars exactly on the converter's slots
  for that place (the player on slot N−1, the rivals in pace order round
  it); `US_PLACE` N and the badge's tiles in OBJ VRAM showing N
  (`<scratch>/grid_probe.py places`; grid screenshot
  `<scratch>/shots/grid_P1.png`).
- An old save: a career written by the base ROM (`6317cea4`, its byte 53 = 0,
  byte 52 = 0) loads on this ROM with its credits and name, and starts at
  the back, badge 6th (`grid_probe.py oldsave`). New careers zero the block
  (`fgsv_new`), so byte 53 starts at 0.
- A pole start on all six circuits, with and without a rocket start, 20 s
  of the sweep's driver (`grid_probe.py start E`): every rival onto its line,
  none off the tarmac, no player rescue; rivals that are quicker do bump the
  pole-sitter (0–18 contact frames, from tick 121 at the earliest) — they
  never avoided the player (pre-existing, the record says so). From the back
  with the rocket the first contact comes ~10 ticks sooner.
- Balance from pole (`<scratch>/mysweep.py` wrapping `field_sweep.py` with
  SV_LAST 1, NORMAL, the sweep's driver): still 2nd on 8 of 9 events (leader
  +0.07…+2.53 s), 1st on STREET CUP 3 by 0.03 s; from slot 2, 2nd on two.
  So a win does not snowball. Every field number in the record was measured
  from the back of the grid (A1-6).
- The debug session (on `claude/fgt-round4-front`): `fgsv_save` writes
  nothing there and `mn_open` touches only PROG and credits, so SV_LAST
  changes in RAM for the session and the battery keeps the last real
  career's value — a career re-chosen in a debug session starts from its
  battery copy's grid place. No byte conflict (that branch's byte-52 note
  is SV_OPEN, read by nothing). See §6 for the textual conflicts.

### 2.4 NORMAL / HARD — ✓ (mechanics), PARTIAL (the "patience" claim)

**Invariant:** NORMAL is the game as it was; HARD is clearly harder, never
impossible, and an option the player chooses and keeps.

- OPTIONS: a third row LEVEL NORMAL / HARD, saved in `SV_OPT` bit 2, kept
  over a power cycle (frontend suite, 31 passed; plant P7 of the record).
- NORMAL unchanged: this audit's own sweeps of this branch and the base ROM
  (same tools, same frozen-copy method) are **byte-identical logs** for
  ROOKIE CUP 1, 2, 3, STREET CUP 2, 3, PRO TROPHY 1 and 2 (place, every
  car's every lap, flags); STREET CUP 1 differs by design. WORLD GP 1, 2
  and GRAND FINAL: **NOT VERIFIED** (stopped for the machine's load).
- HARD stock car, sweep driver (all twelve): 4th on ten, 5th on ROOKIE CUP 3
  and PRO TROPHY 2 — every row equal to the record's table to the tenth.
  The class car with six cheap parts and the full-brakes driver: 1st on ten,
  4th on WORLD GP 2 (+7.22 s) and the GRAND FINAL (+15.53 s) — equal to the
  record.
- Impossible? No: the AEGIR LM with all 20 parts and the full-brakes driver
  WINS HARD WORLD GP 2 (247.3 s) and the GRAND FINAL (by 1.10 s; the
  late-braking driver by 0.77 s). Nothing measured is unwinnable.
- The penalties: the rescue hold (60 ticks, gas masked from the rescue's own
  tick), the grass/sand caps 1.6/1.0 texel a tick (96/60 km/h): the
  round-4 test passes; my plant PE (HARD's grass cap set to NORMAL's) turns
  it red on the cap (`on the grass at … 561, the cap is 410`).
- **"Will definitely try your patience":** the record's evidence is the
  STOCK car off the podium. But a new HARD career has 12,000 CR and no car:
  what it can buy WINS HARD's first event outright — SPARRA RS + WIDE
  WHEELS (11,300 CR) 1st with the sweep, full-brakes and late drivers (by
  2.2–3.4 s); PICO 13 + SPORT ECU + RACE MANIFOLD + WIDE WHEELS (11,500 CR)
  1st with all three (by 1.4–2.3 s); SPARRA + ECU + EXHAUST 1st (by 4.8 s).
  So HARD's opening is not patience-trying for anyone who spends the
  starting money, and the late game needs cheap parts (the class car + six
  cheap parts wins ten of twelve) — HARD is "a faster field you upgrade
  past", not obviously "try your patience" (A1-4). Whether it feels hard
  enough: NOT VERIFIED (needs play); the middle of a HARD career (with
  money a real career has) was not swept.

## 3. Frame cost

`frame_scan.py`'s whole-race scan (green → flag → run home), wrapped
(`<scratch>/myscan.py`) to add the grid place and a rocket start (B from 30
ticks before the green; US_RKT 1 and US_BOOST 31 confirmed in every rocket
run). 18 races:

| event | driver | level | grid | rocket | NTSC worst to flag / after (of 262) | PAL (of 312) | dropped |
|---|---|---|---|---|---|---|---|
| STREET CUP 1 (NEON HARBOR) | sweep | NORMAL | pole | yes | 195 / 151 | 240 / 188 | 0 |
| STREET CUP 1 | sweep | HARD | back | yes | 224 / 167 | 272 / 187 | 0 |
| STREET CUP 1 | pack | NORMAL | back | yes | **230 (87.8 %)** / 155 | 270 / 189 | 0 |
| STREET CUP 1 | pack | HARD | pole | no | 199 / 152 | 256 / 196 | 0 |
| ROOKIE CUP 3 (SAKURA RING) | pack | NORMAL | back | yes | 226 / 168 | **291 (93.3 %)** / 205 | 0 |
| ROOKIE CUP 3 | sweep | HARD | pole | yes | 198 / 161 | 256 / 201 | 0 |
| WORLD GP 1 (RED MESA) | pack | NORMAL | pole | yes | 193 / 170 | 249 / 214 | 0 |
| WORLD GP 1 | sweep | HARD | back | yes | 220 / 151 | 276 / 195 | 0 |
| WORLD GP 2 (PINE RIDGE) | pack | NORMAL | pole | yes | 198 / 162 | 241 / 208 | 0 |

None over 95 % (248.9 NTSC / 296.4 PAL), none dropped. Two worsts exceed
the record's: NTSC 230 (record 226) and PAL **291 of 312 (93.3 %, record
288)** — the ROOKIE CUP 3 pack race with a rocket start; 5 lines under the
95 % line (A1-5, LOW: the race the rollout found binding, shifted by the
rocket start's different pack). A pole start lowers the cost (the pack is
behind the player's camera).

## 4. PAL / NTSC tick identity

Rocket start: all 17 press patterns give the same boost decision and the
same speed on every tick on both consoles (§2.2). The region suite (11
passed) covers whole-race tick identity on NORMAL; HARD's own tick identity
on both consoles was not separately run: **NOT VERIFIED** (HARD adds only
setup values and a per-tick branch read from the options byte; no frame
dependence found in the diff).

## 5. Width / memory discipline and the save block

Read over `git diff d681a89f -- '*.asm' '*.inc' '*.toml'`:

- Every new branch target carries `.a16`/`.i16`; `fgtr_slot`,
  `fgtr_rocket` and the menu's HARD field read keep A16/I16 throughout;
  `res_apply`'s byte store is a `sep #$20 … rep #$20` pair; width_lint 0
  findings.
- New race state (`rkt rktb boost rhold nocatch gcap scap`) is work RAM
  (`state.toml`, no `@dp`) read with `a:` — the HANDOFF rule. `fgtr_slot`
  clobbers `RC_D0`; its callers (`fgtr_arm`, `fgtl_arm`, the badge) do not
  hold anything in it across the call.
- `US_NOCATCH` is set before `fgtl_arm` (whose first pace reads it): the
  order the record's paper cut describes.
- Save block: `SV_LAST` byte 53 inside the 64-byte block; `fgsv_sum` sums
  every word from SV_CREDITS on, so 53 is covered; written only by
  `res_apply`, before its `fgsv_save`; byte 52 untouched (the SV_OPT word
  RMW in `options_*` preserves it). Old saves: byte 53 = 0 → back of grid
  (measured, §2.3). Out-of-range values → back (plant PC proves the test
  sees it).
- The rocket's boost is applied in `fgtr_speed`, which only the player's
  car runs (rivals `jmp fgtl_car`), so `US_BOOST` is counted once a tick.

## 6. Merge risk

`git merge-tree` against the current branch tips:

- **Into `claude/fgt-baked-lines` (`23229960`, the rival-AI remediation in
  progress): textually clean.** Shared ground, semantically: `fgt_lines.asm`
  — this branch changes `fgtl_grid` (per slot), `fgtl_arm` (slot via
  `fgtr_slot`, scratch `RC_D1`) and `fgtl_pace` (the `US_NOCATCH` early-out);
  the remediation rewrites ~436 lines of the same file (rejoin, passing,
  "no crawl, no teleport"). Risks: (a) if the remediation uses `RC_D0`/`RC_D1`
  inside `fgtl_arm`'s loop or `fgtl_station`, `fgtr_slot` now clobbers
  `RC_D0` there; (b) any remediation code that assumes car k sits on grid
  slot 5−k (the start maneuver, `fgtl_form`'s "car k behind car k+1", the
  lane-by-column logic) now meets the player anywhere in the grid; (c) the
  remediation's own tests start every race from the back (SV_LAST 0), so
  they would not see (b). (d) Both branches move race outcomes: every NORMAL
  and HARD field (incl. NEON HARBOR's all-out leaders, designed against
  this branch's passing behaviour) needs the re-sweep the record asks for;
  `test_every_hard_field_is_the_designers_own` and the NORMAL designer test
  read `field_design_laps.json`, which both branches may regenerate —
  likely a data conflict if both re-measure. A build + the round-4 and
  lines suites on the merged tree: NOT VERIFIED (not run, machine load).
- **With `claude/fgt-round4-front` (`043202eb`): CONFLICTS** in
  `game/forge_gt/forge_gt.inc` (both add lines after `OPT_MANUAL`: SV_LAST /
  OPT_HARD vs the spare-bytes note and `FGT_OPEN_CREDITS`),
  `game/forge_gt/main.asm` (the option strings), `tests/test_forge_gt_frontend.py`
  (the OPTIONS rows), `docs/fgt/design.md`, `docs/fgt/HANDOFF.md`,
  `docs/09_feature_register.md`. `menu.asm` merges textually (the front
  branch's third SPEED help line sits two lines above this branch's LEVEL
  help), but the OPTIONS detail strip then has three lines for SPEED and two
  for LEVEL — check they fit the panel (`test_the_new_pages_text_stays_
  inside_the_panels` on the merged tree).

## 7. Fault plants (this audit's own, one line each)

In a copy of the tree (`<scratch>/plantwt`, made from this worktree, clean
md5 `44bfb025`): one line changed, `make forge_gt`, the named test, the file
restored byte for byte and touched, rebuilt, md5 checked
(`<scratch>/plant.py`). All eight red on the assertion meant; all restored
to `44bfb025`. The worktree itself was never planted.

| plant | change | planted ROM | test → result (the failing line) |
|---|---|---|---|
| PA | `fgtr_rocket`: the let-go-before-green check removed | `092d913a` | rocket test → **failed**: "ntsc letgo: a boost was given" |
| PB | a second press in the window does not spoil (`lda #1` → `#0`) | `8e1c1177` | rocket test → **failed**: "ntsc mash: a boost was given" |
| PH | `EV_BOOST` never raised (`tsb` → `nop nop`) | `f2de07e7` | rocket test → **failed**: "ntsc inside: the cue came on tick None" |
| PC | `fgtr_slot`: an out-of-range SV_LAST not sent to the back | `fee5a5a1` | grid test [9] → **failed**: car 0 not on slot 5 |
| PD | the badge starts one place up (`inc a` removed) | `f52d4470` | grid test [4] → **failed**: "the badge does not start at the grid place" |
| PE | HARD's grass cap = NORMAL's | `e3a3c709` | HARD penalties test → **failed**: "hard True: on the grass at … 561, the cap is 410" |
| PF | the all-out track mask ignored (`and #1` → `and #0`) | `94db0eb1` | field test [3-False] → **failed**: "US_NOCATCH 0" |
| PG | the menu reads the NEXT event's HARD field | `83e3401c` | field test [0-True] → **failed**: rival 1 MODEL 1, catalogue 0 |

Afterwards in the worktree: `git status --short` shows only this report and
the paper-cut file; `git diff --stat` empty; `build/forge_gt.sfc`
`44bfb025`.

Test-quality notes (not plants): the pole-start test prints contact frames
but asserts none (by design — the rivals never avoided the player); the
rocket test checks `EV_BOOST`, not the sound (A1-2 lives in that gap); the
Dog-Leg test checks only the HALCYON C (A1-1 lives there).

## 8. Findings

| id | sev | finding | evidence | action |
|---|---|---|---|---|
| A1-1 | **HIGH** (user-visible invariant fails on half the circuit's events) | "Slowing down there not optional" holds for STREET CUP 1's car and the SPARRA "reachable" car only. For PRO TROPHY 3's own car (NOVALUX S, −43 ticks), the MERIDIAN GT (−18) and a fully upgraded HALCYON (−20, was −2 before the change) flat out — riding the walls — is quicker than every braked run tried. The record's §2 "what it does not do" names the grip car but not these. | §2.1 table; `<scratch>/logs/dl_*.log` | Owner decision first (Q1). If the Dog-Leg stays the target: make wall contact cost what braking saves (a wall tick's speed loss on this circuit), or a tighter second corner; extend the test to the PRO TROPHY 3 car. Correct the record's claim scope either way. |
| A1-2 | MEDIUM | The rocket start's cue (tyre squeal) first sounds ~0.63 s after the green — after the 0.5 s boost has ended — because `count_go` (uninterruptible) and the engine grain hold both effect channels; there is no visual cue. The record's "cue on race tick 201" is the event bit. | §2.2; DSP voice 6/7 sample numbers, 40 frames after the green, both consoles | Give the boost a sound that can play over the start (a higher-priority/interruptible-slot effect, or end `count_go` on a press) or a visual (the HUD), and test the voice, not the bit. Needs a listener's ear. |
| A1-3 | MEDIUM (claim) | On the "2nd best car" reading that the HALCYON C is meant (STREET CUP 1's own class car; 18,500 CR, one repeat rookie win past the start), it still WINS NEON HARBOR with TURBO KIT + WIDE WHEELS and the late-braking driver; 2nd by 0.40 s with full brakes. The record's "reachable car" reading (SPARRA RS, the 2nd in the dealer's list) is one reading; events are repeatable for prize money, so "reachable" is not limited to what 12,000 + three rookie wins buys. | §2.1 table; `halc2_3_*.log` | Owner question Q2; if HALCYON + 2 parts must not win, move ALLOUT_LEAD's reference to it. |
| A1-4 | MEDIUM (claim) | HARD's "try your patience" is evidenced by the STOCK car off the podium; a new HARD career's affordable purchases win HARD's first event by 1.4–4.8 s with every bracket driver. HARD is a faster field that ordinary upgrades beat. | §2.4; `hardnew_*.log` | Owner judgement (Q4). If HARD should bite from the first race, design HARD fields against "what the career can afford by then", not the stock car. |
| A1-5 | LOW | New worst PAL frame 291 of 312 (93.3 %) on ROOKIE CUP 3 (pack, rocket start), NTSC 230 (87.8 %) on STREET CUP 1 — above the record's 288 / 226, under 95 %. | §3 | Note in the record; re-scan after the merge with rocket/pole starts. |
| A1-6 | LOW | Every field and frame number in the record is a back-of-grid, no-rocket race; the tools can't start anywhere else. (Pole measured here: balance holds.) | §2.3, §3 | Add `--last`/`--rocket` to `field_sweep.py` / `frame_scan.py` for the post-merge re-sweep. |
| A1-7 | LOW | `docs/fgt/HANDOFF.md` §5 still says "bytes 52..63 are still spare" — 53 is SV_LAST now. | HANDOFF §5 | One-line doc fix. |
| A1-8 | LOW | The window is the whole last second (any single press from the third beep to the green); generous next to the kart racer the owner named. Matches the words literally. | §2.2 | Owner question Q3. |
| A1-9 | LOW | On the re-rendered middle leg the chevrons are drawn over the centre-line dashes. | `<scratch>/art/new_dogleg.png` | Cosmetic; artist's call. |

Ambiguities the implementer flagged, and how they were resolved:
NEON HARBOR vs RED MESA (resolved toward NEON HARBOR by the brief's rule;
evidence both ways, Q1); "2nd best car" as the SPARRA RS (one reading of
several, Q2); dropping "a better driver can win in the stock car" on NEON
HARBOR (follows the owner's "go ALL out", accepted); all-out with no
catch-up on NORMAL too (follows "full speed", accepted).

## 9. The owner's open questions

1. **Which "4th track" and which S?** NEON HARBOR (the 4th met in a career,
   and the easy one; its Dog-Leg, now 160 texels longer) or RED MESA (4th
   in the circuit list; "one tight chicane", the Narrows — where today
   flat out through the sand is 0.1–0.8 s QUICKER than braking)? Either
   could be lengthened; the Narrows is the one where slowing is
   measurably optional now.
2. **"The 2nd best car"** — the SPARRA RS (2nd in the dealer's list, what a
   new career can buy) or the HALCYON C (the event's own class car, within
   a race or two of grinding)? The SPARRA + two parts no longer wins; the
   HALCYON + TURBO KIT + WIDE WHEELS still does with a late-braking driver.
3. **The rocket window**: the whole last second (any one press after the
   third beep), or a tighter window (e.g. the last third of a second)?
   And should the boost be visible (it has a delayed squeal only, A1-2)?
4. **HARD**: is "a faster field that the starting money's parts beat on the
   first race, and six cheap parts beat on ten of twelve" the patience
   you meant, or should HARD fields be set against what a career can
   afford at each point?
5. **The leader on NEON HARBOR** 3.6–3.8 s ahead of the best scripted
   driver and 9–14 s ahead of an ordinary one: all-out as wanted, or a
   runaway? (Needs your hands.)

## 10. NOT VERIFIED (stopped for the machine's load)

- NORMAL line-for-line identity on WORLD GP 1, WORLD GP 2, GRAND FINAL
  (seven of the ten untouched events verified identical).
- A build and the round-4 / lines suites on the merged tree with the
  rival-AI remediation.
- HARD tick identity PAL/NTSC on its own (no frame dependence in the diff).
- Anything needing a player: how the boost and its squeal feel, how the
  Dog-Leg reads in motion, whether the NEON HARBOR leader feels fair, how
  HARD feels mid-career.
