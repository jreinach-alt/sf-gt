# SUPERFORGE GT — audit-7: validation of the remediation of audit-6 (audit-2)

Independent validation, by observation on the emulator, of `6b0a2778` — the remediation of
audit-6's findings A6-1 … A6-7 (`docs/audit/forge_gt-audit-6.md`, the implementer's account in
`docs/audit/forge_gt-remediation-6.md`) — and of the owner's three round-3 requests as they now
stand. I did not write audit-6 and did not do the remediation. No code was changed and nothing
was remediated. *(Written section by section as the evidence came in.)*

## 1. What was audited

| | |
|---|---|
| tree | `~/SuperForge/.claude/worktrees/showcase-build`, branch `claude/forge-gt`, HEAD **`6b0a2778`** ("forge_gt round 3: remediation of audit-6 — lines by grid place, the PAL budget, reproducible fields"); `git status --short` empty when I began |
| the remediation | `git diff eb35628a --stat`: 20 files, +1,768 / −373 (of which `docs/audit/forge_gt-audit-6.md` +822 and the paper cuts are audit-6's own); code (`--numstat`): `fgt_race.asm` +288/−164, `menu.asm` +14/−1, `forge_gt.inc` +5/−2, `state.toml` +7/−2, `gen_game_data.py`, `field_estimate.py`, `field_sweep.py`, `frame_scan.py` (new); tests: `fgt_region_probe.py`, `test_forge_gt_{frontend,race_rules,race_view,region}.py` |
| ROM | `build/forge_gt.sfc`, 4,194,304 B, md5 **`e7711d21bd77248bb5abc18dae0bc7be`** (the brief's and the commit message's) |
| comparison ROM | audit-6's frozen copy of `eb35628a`'s build (`…/scratchpad/audit6/frozen/`, md5 `f4ef65de9d3ccbedd1a1b49041290cf2`), read only, for the race's setup frames |
| date | 2026-11-13 |
| emulator | Mesen2 lockstep core through `tests/fgt_drive.py` (`Session`) and `tools/fgt/play.py` (`Career`); every process with its own `SF_MESEN_HOME`; my experiments read a frozen copy of the ROM, assets, generated includes and symbol map (`audit7/frozen/`, md5 `e7711d21…`) so nothing depended on `build/` staying put |
| not done | real hardware; listening (I cannot hear the game); playing by hand — every "driver" below is a script, and I say which. Where a verdict needs a person's hands or eyes on the moving game I say so |

Commands (from the worktree, with the brief's `PATH`; scripts in scratch, each run with its own
`SF_MESEN_HOME` by `run_py.sh` / `q.sh`):

```
python3 -m pytest tests/<module> -q -p no:cacheprovider --junitxml=…   # 12 modules, one per process (run_all_tests.sh)
make width-check tick-check time-check cleanroom map-check register rail-registered ; make microzero racer ; md5sum …   (gates.sh)
python3 tools/fgt/field_sweep.py <events> --frozen <copy> --laps        # all twelve, four processes (sweep_run.sh)
python3 tools/fgt/field_estimate.py [--design [--only 3,5,8,11]] [--calibrate LOG…]
python3 tools/fgt/frame_scan.py <event> --frozen <copy>                 # under SF_REGION=ntsc and pal
e7_race.py <event> ref|late|noline|park [--select-every N]              # whole races, every frame recorded, both consoles
an7_*.py                                                                # lanes / lines / staleness / geometry / cost analyses
e6_region.py, e9_region_ticks.py (+ comparers)                          # PAL / NTSC identity, audit-6's method
mulcheck.py                                                             # the multiply helpers, exhaustively
e6_menu.py, e7_menu.py                                                  # NEW DRIVER, OPTIONS
falsify7.py                                                             # §8, last
```

Scratch: `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit7/`
(scripts at the top, `logs/` the outputs quoted below). Some scripts began as audit-6's; I read
each before running it, changed what I needed, and every number below comes from my own run on
this build.

## 2. Test re-run and gates

One module per process (`python3 -m pytest tests/<module> -q -p no:cacheprovider`, with
`--junitxml` beside it), the six emulator modules side by side, each with its own
`SF_MESEN_HOME` (`run_all_tests.sh` → `logs/<module>_run1.log` / `.xml`). The ROM was
`e7711d21…` before the run (checked by hand before launching) and after it (`gates.sh`'s
`md5sum`). My sweep and races ran beside the suite (load 12–19 on 8 cores), so the durations are
not the modules' own. The summary lines, verbatim:

| module | collected | summary line | exit |
|---|---|---|---|
| `test_forge_gt_frontend.py` | 31 | `======================== 31 passed in 383.04s (0:06:23) ========================` | 0 |
| `test_forge_gt_race_view.py` | 26 | `======================= 26 passed in 1043.99s (0:17:23) ========================` | 0 |
| `test_forge_gt_tuning.py` | 22 | `======================= 22 passed in 1042.62s (0:17:22) ========================` | 0 |
| `test_forge_gt_race_rules.py` | 20 | `======================= 20 passed in 1599.02s (0:26:39) ========================` | 0 |
| `test_forge_gt_audio.py` | 6 | `======================== 6 passed in 256.35s (0:04:16) =========================` | 0 |
| `test_forge_gt_region.py` | 10 | `======================= 10 passed in 1039.97s (0:17:19) ========================` | 0 |
| `test_fgt_tools.py` | 12 | `============================== 12 passed in 3.44s ==============================` | 0 |
| `test_fgt_cars_convert.py` | 16 | `============================== 16 passed in 7.44s ==============================` | 0 |
| `test_fgt_sky_convert.py` | 30 | `============================== 30 passed in 7.27s ==============================` | 0 |
| `test_fgt_ui_convert.py` | 20 | `============================== 20 passed in 5.75s ==============================` | 0 |
| `test_fgt_show_convert.py` | 60 | `============================= 60 passed in 17.26s ==============================` | 0 |
| `test_fgt_tracks.py` | 44 | `============================= 44 passed in 59.54s ==============================` | 0 |

The JUnit files agree (tests / failures / errors / skipped per module: 31/0/0/0, 26/0/0/0,
22/0/0/0, 20/0/0/0, 6/0/0/0, 10/0/0/0, 12/0/0/0, 16/0/0/0, 30/0/0/0, 20/0/0/0, 60/0/0/0,
44/0/0/0). The counts are the commit message's (frontend 31, race view 26, tuning 22, race rules
20, audio 6, region 10, tools + converters 182). **297 collected, 297 passed, no failure, no
skip.** `build/forge_gt.sfc` was `e7711d21…` after the suite.

Gates (`gates.sh` → `logs/gates.log`, `logs/gate_*.log`):

| command | result line | exit |
|---|---|---|
| `make width-check` | `width_lint: 0 finding(s) across 287 file(s)` | 0 |
| `make tick-check` | `tick_lint: 0 NEW finding(s) across 912 file(s); 352 held by the baseline` | 0 |
| `make time-check` | `no_wallclock: 0 NEW finding(s) across 335 file(s); 0 grandfathered by the baseline` | 0 |
| `make cleanroom` | `cleanroom: clean (name tripwire only — NOT a completeness guarantee)` | 0 |
| `make map-check` | `map_lint: 0 NEW finding(s) across 335 file(s); 1562 accessor call site(s) examined, 0 baselined` | 0 |
| `make register` | `register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction` | 0 |
| `make rail-registered` | notes only, no error (site 6: 61 images) | 0 |
| `make microzero racer` | relinked, exit 0 | 0 |
| `md5sum build/microzero.sfc build/racer.sfc build/forge_gt.sfc` | `008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26`, `e7711d21bd77248bb5abc18dae0bc7be` — the brief's three | — |

`git status --short` after the gates: only my two files (`?? docs/audit/forge_gt-audit-7.md`,
`?? docs/fgt/dx_paper_cuts_audit7.md`).

## 3. Audit-6's findings: validation

Verdict per finding first; the evidence follows. Each was re-measured on this ROM with
audit-6's own method (its scripts, adapted to the new symbols) and, where the claim went further,
with a measurement of my own.

### 3.0 Verdict table

| # | sev. (audit-6) | implementer's action | verdict | evidence |
|---|---|---|---|---|
| A6-1 | MED | lines by grid place; fields laid out by pace | **REMEDIATION INCOMPLETE** — the line is the grid place's and the pack is in grid order across the road on every circuit; but as MEASURED the grid is not the field's pace order in STREET CUP 3, WORLD GP 2 (also by the estimate) and the GRAND FINAL, whose slowest car holds a +4 line (A7-2) | 3.1 |
| A6-2 | HIGH | false claims corrected | **REMEDIATION INCOMPLETE** — the two named claims are fixed; the replacement text carries new wrong measurements (GRAND FINAL's grass time pinned on the wrong cars, "only SUNSET BAY", "8 waypoints at setup", "a few ticks") (A7-4) | 3.2 |
| A6-3 | HIGH | even-tick line work, geometry precomputed, auto box waits, two exact speed-ups, frame_scan + test | **REMEDIATION VERIFIED** for the mid-race frames it named (no frame over 295/312 before the flag in any scenario; consoles identical; the speed-ups exact) — but a PAL frame still overruns twelve frames AFTER the flag (A7-1, HIGH, pre-existing, outside the tool's scan) and the pole car's line goes stale (A7-3) | 3.3, 4.1–4.3 |
| A6-4 | LOW | held keys wait for a release; same-frame presses taken | **REMEDIATION VERIFIED** (no test guards it) | 3.4 |
| A6-5 | MED | `--calibrate`, labelled standing lap, dicts from it, `--design` reproduces 3,5,8,11 | **REMEDIATION INCOMPLETE** — the tool reproduces §5 and the four fields; WORLD GP 1 / 2 still not reproducible; the 4 % passing rule stated but broken on five fields as measured (A7-5) | 3.5 |
| A6-6 | LOW | addressed by A6-1 and the rebalance | **ACCEPTED-AS-STATED** (not fixed: the GRAND FINAL's car 3 is off the road 6.9 % — the record names the cause as a known limit) | 3.6 |
| A6-7 | LOW | shifting identity race; OPTIONS sentinel | **REMEDIATION VERIFIED** (both strengthened tests go red on faults the old forms missed) | 3.7, 8 |

### 3.1 A6-1 — the lines followed the driver, not the car's pace

*Claim (remediation, record §1.2):* a rival's line goes by its grid place — car 5 (pole) +12,
car 4 +9, car 3 +4, car 2 −7, car 1 −12 — "which is its place in the field's pace (every field is
laid out slowest on the row ahead of the player to quickest on pole)".

**The mechanism — verified.** `fgtr_arm` loads `CAR_LINE` from `fgt_line_tab` by car index
(`fgt_race.asm` 525); `gen_game_data.py` asserts the table is sorted. In every race I recorded
(51 whole-race recordings, both consoles) each rival's `CAR_LINE` was its slot's value on every frame
(`an7.py`: `line [-12]`, `[-7]`, `[4]`, `[9]`, `[12]` for cars 1–5), and across the road the cars
sit in grid order through the bends on all six circuits (mean bend offset, + = inside, NTSC,
the sweep's driver; `logs/an7_all.log`):

| event (circuit) | cars 1 → 5, bends | cars 1 → 5, straights |
|---|---|---|
| ROOKIE CUP 1 (SUNSET BAY) | −6.8, −0.9, +3.7, +8.4, +8.6 | −6.4, +6.0, −5.7, +6.6, −5.4 |
| ROOKIE CUP 2 (PINE RIDGE) | −3.7, −0.9, +6.4, +8.8, +10.7 | −5.2, +6.2, −5.9, +5.5, −5.9 |
| ROOKIE CUP 3 (SAKURA RING) | +1.1, +2.4, +5.5, +7.5, +7.9 | −7.4, +6.5, −6.8, +6.9, −6.4 |
| STREET CUP 1 (NEON HARBOR) | +3.1, +5.7, +9.2, +12.7, +11.9 | −5.7, +6.2, −5.4, +6.3, −5.0 |
| STREET CUP 2 (RED MESA) | −3.8, −3.3, +4.6, +5.8, +8.2 | −5.8, +5.8, −6.5, +5.6, −6.5 |
| STREET CUP 3 (GRAND CIRCUIT) | +0.6, +3.0, +8.3, +11.2, +11.0 | −6.1, +5.7, −5.7, +6.3, −5.6 |
| PRO TROPHY 1 (SUNSET BAY) | −7.1, −3.3, +3.0, +8.5, +8.2 | −6.4, +5.3, −5.6, +6.6, −5.3 |
| PRO TROPHY 2 (SAKURA RING) | −0.0, +2.1, +4.6, +6.9, +7.3 | −7.3, +6.1, −6.7, +6.9, −6.4 |
| PRO TROPHY 3 (NEON HARBOR) | +1.6, +3.0, +9.7, +10.7, +12.1 | −5.6, +5.6, −5.4, +5.8, −5.0 |
| WORLD GP 1 (RED MESA) | −5.3, −3.7, +4.0, +6.2, +8.2 | −5.6, +5.8, −6.3, +5.4, −6.5 |
| WORLD GP 2 (PINE RIDGE) | −6.9, −3.2, +5.4, +7.0, +10.6 | −3.0, +6.7, −4.8, +6.3, −4.7 |
| GRAND FINAL (GRAND CIRCUIT) | −2.4, +1.7, +4.7, +9.4, +10.1 | −6.7, +4.5, −5.5, +5.2, −5.4 |

Monotonic in grid order everywhere within a texel (the front two swap by ≤ 0.8 on NEON HARBOR
and SUNSET BAY, which the lanes test allows). On audit-6's build the same WORLD GP 1 field ran
−4.4, +3.4, +8.3, +7.9, +6.1 (lines by driver).

**But is the grid the field's pace order? — as MEASURED, not in 4 of 12 fields.** From my sweep
(`field_sweep.py --frozen … --laps`, all twelve, `logs/sweep_[abcd].log`, analysed by
`an7_sweep.py`; mean flying lap, the standing first lap dropped; ROOKIE CUP 1 and 2, two-lap
races where the back three have only a standing lap, compared on standing laps):

| event | measured, slowest → quickest | grid order? | the inversion |
|---|---|---|---|
| ROOKIE CUP 1, 2, 3; STREET CUP 1, 2; PRO TROPHY 1, 2, 3 | 1, 2, 3, 4, 5 | ✓ (8 fields; in STREET CUP 1 and PRO TROPHY 3 cars 2 and 3 are only 0.3 / 0.1 % apart) | — |
| **STREET CUP 3** *(redesigned in this remediation)* | 1, **3, 2**, 4, 5 | ✗ | car 3 (GLACIER t0 LEARNER, line **+4 inside**) laps 82.20 s, car 2 (HALCYON t0 CRUISER, line **−7 wide**) 80.63 s — the slower car holds the inside by 1.6 s a lap (2 %); car 4 (80.35) is level with car 2 |
| WORLD GP 1 | **2, 1, 4, 3**, 5 | ≈ (ties) | pairs within 0.07 s and 0.02 s a lap (40.20/40.27, 39.11/39.13): no real order between them |
| **WORLD GP 2** | 1, 2, **4, 3**, 5 | ✗ — **also by the estimate** (`field_estimate.py`: car 3 AEGIR t1 CRUISER +2.5 %, car 4 MERIDIAN t2 ACE +2.9 %) | car 3 (line +4) laps 53.59 s, car 4 (line +9) 55.07 s: the quicker car is the less-inside one, by 1.5 s a lap (2.7 %) |
| **GRAND FINAL** *(redesigned in this remediation; named by the owner)* | **3, 1, 2**, 4, 5 | ✗ | car 3 (NOVALUX t1 BRAKER, line **+4**) is the SLOWEST car of the field (67.44 s), behind car 1 (MERIDIAN t2 CHARGER, −12, 66.93 s) and car 2 (NOVALUX t2 CRUISER, −7, 65.53 s); it is also the one that spends 6.9 % of the race off the road (§3.6) |

Rank correlation between grid place and measured pace: +1.0 in eight fields, +0.9 (STREET CUP
3, WORLD GP 2), +0.8 (WORLD GP 1), **+0.7 (GRAND FINAL)** — against audit-6's +0.8 … −0.6 with
four fields clearly ordered. The leader is on pole and holds the inside in all twelve, and the
slowest car is on the back row wide in eleven.

The remediation's claim is true *by design* (the estimate puts car 1 slowest and car 5 quickest
in every field) but not as measured in three fields, and not even by the estimate in WORLD GP 2,
which this remediation did not redesign. The lanes test checks the estimate's order for ROOKIE
CUP 1 only, and only its two ends (`pace[4] == min(pace) and pace[0] == max(pace)`).

Verdict: **REMEDIATION INCOMPLETE** (much improved). The line is the grid place's, and across
the road the pack is in grid order on every circuit; but "the slower, less tuned cars wide, the
faster inside" holds as measured in 8 (9 counting WORLD GP 1's ties) of 12 fields, and in the
GRAND FINAL — the owner's named event — the slowest car of the field holds a +4 line inside two
quicker wide cars. New finding **A7-2** (MEDIUM). Whether it reads that way on screen needs the
owner's eyes.

### 3.2 A6-2 — the false claims about the lines

*Claim:* the implementer's report §4 and the record now say what was measured.

I read every statement the record (§1.2, §5, §8), the implementer's report and the remediation
report now make about lines and road use, and checked each against my twelve NTSC races (the
sweep's driver; `an7_all.log`), PAL races of the same events, and the sweep.

| where | statement | measured | |
|---|---|---|---|
| impl. §4 (corrected) | "the order quick-inside-slow holds on every circuit" | the order *by grid place* holds across the road on every circuit (table above); quick-inside-slow by PACE does not hold in STREET CUP 3, WORLD GP 2, GRAND FINAL (3.1) | **partly W** |
| impl. §4 | "the wide cars are outside the centre line on the open circuits only" | true of the back two on SUNSET BAY, RED MESA, PINE RIDGE; on SAKURA RING, NEON HARBOR and GRAND CIRCUIT car 2 is inside (+1.7 … +5.7) and car 1 only on GRAND CIRCUIT outside (−2.4) | V |
| impl. §4, record §1.2, §8, HANDOFF | "on GRAND CIRCUIT the inside cars run wide onto the grass 5–6 % of a race"; §8 "the two quickest cars of the GRAND FINAL run wide onto the grass for 5–6 %" | GRAND FINAL, NTSC: cars 1–5 off the road 1.72, 1.30, **6.93**, 0.80, 1.57 % (PAL 1.73, 1.30, 6.92, 0.92, 1.53); STREET CUP 3 (same circuit): 0.0, 0.0, 0.16, 0.28, 0.50 %. The car that ploughs onto the grass is car 3 — line +4, the SLOWEST car of the field — not the two quickest (0.8 % and 1.6 %) | **W** |
| record §1.2 table, GRAND CIRCUIT row | bends −1.4, +3.1, +6.3, +11.2, +10.9; off 2.0, 1.0, 5.1, 0.7, **6.3 %** | −2.4, +1.7, +4.7, +9.4, +10.1; off 1.72, 1.30, 6.93, 0.80, **1.57 %** | bends V (method); **off W for car 5** |
| record §1.2 table, SUNSET BAY / SAKURA / NEON rows | straights within 0.3 of mine; bends 1–2 texels more inside than mine throughout (a different bend threshold — the order is the same); off "0.1–0.2 %" | off 0.0 % on all three | V (within the method) |
| record §1.2 | "Only on the open SUNSET BAY are the back two OUTSIDE the centre line" | also on RED MESA (STREET CUP 2 −3.8, −3.3; WORLD GP 1 −5.3, −3.7) and PINE RIDGE (−3.7, −0.9; −6.9, −3.2) | **W** (understates — the picture is better than the record says) |
| record §1.2 | "Its INTENDED offset is kept within the waypoint's room … The point it AIMS at is then moved out by the cut … Where the car actually drives is the physics' answer" | code; the aim/drive distinction audit-6 asked for is now stated | V |
| record §1.2 | "every car keeps its lane" | straights ±3.0 … ±7.4 with the right sign in every race | V |
| record §8 | "on GRAND CIRCUIT and NEON HARBOR the pole car laps 9–11 % slower than the estimate" | final build `--calibrate`: 6.9–8.0 % (eased leaders, so an upper bound); the record's own §5 says 6–8 % | W (§8 stale against §5) |
| remediation, "found on the way" | "the table is filled at setup for the first 8 waypoints and 4 a tick" | `FGT_GEO_ARM = 4`; `US_LGEOI` = 4 at the first park after the switch, 8 after the first tick (`logs/race7_*` setup rows) | **W** (4, not 8) |
| fgt_race.asm 1436 | "A car that waits keeps its last offset for a few ticks" | the pole car up to 52 ticks / 4 waypoints stale (3.3) | **W** |

Verdict: **REMEDIATION INCOMPLETE.** The two statements audit-6 named are corrected (the
implementer's §4 bullet now says what was measured on SUNSET BAY and RED MESA, the record
separates the aim from where the car drives), but the replacement text carries new wrong
measurements: the GRAND FINAL's grass time is pinned on the two quickest cars when it is the
slowest car's (and the pole car's 6.3 % is 1.6 %), "only SUNSET BAY" understates, the geometry is
filled four waypoints at setup, not eight. New finding **A7-4** (LOW: claims, none hides a
defect; but A6-2 was HIGH precisely because the account of the lines did not match them).

### 3.3 A6-3 — a PAL frame overran mid-race; the dearest frames rose

*Claim:* line work one car on an even race tick; the line's geometry precomputed (`fgtr_geo`);
an automatic gearbox waits for a PAL frame's second tick; two exact speed-ups. "Measured with
`tools/fgt/frame_scan.py`, whole races, PAL: WORLD GP 1 worst 295/312 (94.6 %), STREET CUP 2
289/312, none dropped." The probe scans WORLD GP 1's first 20 s on each console.

**My scanner** (`e7_race.py`): every emulated frame of the race scene, from the switch to the
scene leaving, reads `US_LOAD_V` (cost) and `US_FRAMES` (must step by one), AND writes a sentinel
`$FFFF` into `US_LOAD_V` before each frame and records whether the main loop overwrote it — a
frame whose work runs past the next park point is caught even when the stamp it later leaves
reads cheap. Positive control: on audit-6's build (`eb35628a`, PAL, WORLD GP 1, the same driver)
it finds audit-6's overrun at the same frame (389: loop not finished, then `US_FRAMES` not
stepped; `race7_old_pal_9_ref`).

**The tree's numbers reproduce exactly** (`tests/fgt_region_probe.py`, both regions;
`tools/fgt/frame_scan.py` on the frozen copy): start NTSC 228/262, PAL 279/312; the ten SELECT
presses 223, 265; WORLD GP 1's first 20 s 236 / 295 (`midrace_top` frame 488, two ticks); none
dropped; `frame_scan.py` (`logs/fs_*.log`): WORLD GP 1 PAL 295/312 (9,366 frames, 0 dropped) and
NTSC 236/262; STREET CUP 2 PAL 289, NTSC 224; ROOKIE CUP 2 PAL 286, NTSC 216; none dropped — the
record's mid-race row.

**Whole races, every event, both consoles** (the sweep's driver unless said; worst frame
before / after the flag; `logs/an7_all.log`):

| event | PAL worst (of 312) | NTSC worst (of 262) | dropped |
|---|---|---|---|
| ROOKIE CUP 1 | 274 | 226 (the flag + 12 frame) | 0 |
| ROOKIE CUP 2 | 286 | 218 (flag + 12) | 0 |
| ROOKIE CUP 3 | 270 | 222 | 0 |
| STREET CUP 1 | 272 | 239 (flag + 12) | 0 |
| STREET CUP 2 | 289 | 229 (flag + 12) | 0 |
| STREET CUP 3 | 271 | 227 (flag + 12) | 0 |
| PRO TROPHY 1 | 267 | 238 (flag + 12) | 0 |
| PRO TROPHY 2 | 276 | 239 (flag + 12) | 0 |
| PRO TROPHY 3 | 283 | 225 | 0 |
| WORLD GP 1 | **295** (frame 488, two ticks) | 236 | 0 |
| WORLD GP 2 | 276 | 240 (flag + 12) | 0 |
| GRAND FINAL | 275 | 221 | 0 |
| *variations, PAL* | WORLD GP 1: `late` 295, `noline` 293, MANUAL career shifting where the automatic would 290, SELECT every 37 frames from 0.6 s after the green 260 (see below); STREET CUP 2: `late` 289, `noline` **286 and ONE DROPPED FRAME** (below), manual 286, SELECT every 37 frames 258; ROOKIE CUP 2, SELECT every 37 frames 257 | | |
| *variations, NTSC* | WORLD GP 1 `late` 236, manual 234; STREET CUP 1 `late` 233, **`noline` 252 (96.2 %)**; STREET CUP 3 `late` 217, `noline` 231; PRO TROPHY 3 `late` 225 | | |

(SELECT every 37 frames sends the player back each time — 1,455 rescues in WORLD GP 1 — so after the first seconds the pack is gone and those runs measure rescues alone; the probe's ten presses in the pack give 265.) Before the flag nothing dearer than the record's 295/312 turned up — not with SELECT pressed in
the pack, not with the player driving through it later (`late`) or stuck in it (`noline`), not
with a manual box (whose gearbox still runs on both ticks of a PAL frame: 290). Against audit-6's
build on the same field and driver, WORLD GP 1 PAL went from 296 + one overrun to 295 and none;
NTSC 236 both. So mid-race the remediation holds, with 1.4 lines under the test's 95 % bar.

**After the flag it does not.** Every race has a dear frame exactly twelve frames after the
player's flag (NTSC 213–252 lines where the frames around it cost 130–160). `e7_flag.py`
(ROOKIE CUP 1, `logs/flag_ntsc_0.log`): the flag queues the podium sting
(`fgt_snd.asm` 113–127 sets `US_SONG_NEXT`), the music tick fades the race song out over ten
frames and calls `Tad_LoadSong` (US_SONG_NEXT → 0 at flag + 10), and two frames later the frame
costs ~85 lines more than its neighbours (226 against 150). On NTSC that frame reaches **252 of
262 (96.2 %)** in STREET CUP 1 with the `noline` driver. On PAL, when it falls on a two-tick
frame, it **overruns**: STREET CUP 2, PAL, `noline` driver (`race7_pal_4_noline`, frames
6713/6714): a two-tick frame twelve frames after the flag whose work does not finish before the
next frame (sentinel untouched at the park point; the stamp, when it comes, is line 238 of the
following VBlank — about 325 lines of work), and `US_FRAMES` does not step: one repeated
picture, on screen, as the field runs home behind the finish banner. In my fifteen other PAL
races the frame fell on a one-tick frame (208–238 lines); whether it does depends on the frame
phase the player crosses the line on, so roughly one PAL race in five should drop it. Neither
`frame_scan.py` (`while … US_PHASE < 2`) nor the probe looks past the flag, so the record's
"none dropped" and its binding case are true only of the frames before it. The sting is not this
remediation's (it predates round 3 — audit-6's build, PAL WORLD GP 1, has the same frame at 218
on a one-tick frame); it is found now because I scanned past the flag. New finding **A7-1**.

**The race's first, dark frame** (the setup). The record (§5) gives "the race's first frame,
while the screen is still dark (setup: arming, four waypoints of geometry, every rival's first
line), 244 of 262". Observed with the sentinel (`setup` rows of every `race7_*.json`): the scene
switch that runs the race's `enter` (forced blank, NMI masked) lasts about **five frame periods**
on both consoles — the main loop does not finish an iteration for four whole frames, and finishes
at line 207 (NTSC) / 269–280 (PAL) of the fifth; `207 + 262 − 225 = 244` is that stamp read as if
the work began at line 225 of one frame. It is the same on audit-6's build (line 210 NTSC / 273
PAL of the fifth period: the geometry's four waypoints made the setup no dearer — slightly
cheaper). Nothing is on screen (forced blank), so it costs a player nothing; but the record's
number is not a frame's cost. At the first park point after the scene id changes, `fgtr_arm`
has finished: `US_LGEOI` = 4 and all five rivals have a line worked out (`lines_done 5`, and the
five offsets equal the model) on all six circuits, both consoles — the harness's "one frame
after the scene id changes" now reads an armed race.

**The line work: does the rule serve every rival?** Yes — every rival's line is worked out
(`CAR_LWP` follows `CAR_WP`; the odd cars are served, unlike the remediation's first form) —
but in car order, and the pole car comes last (`an7_all.log`; NTSC unless said; "stale" = ticks
on which the car's waypoint has moved past the one its offset was worked out for):

| event | car 1 | car 3 | car 5 (pole) | car 5: worst wait | car 5: waypoints whose line was never worked out |
|---|---|---|---|---|---|
| ROOKIE CUP 1 | 8.6 % | 11.6 % | 21.9 % | 10 ticks | 0 of 461 |
| STREET CUP 2 | 11.0 % | 18.1 % | 36.0 % | 33 ticks / 2 wp | 5 |
| PRO TROPHY 2 | 11.6 % | 17.6 % | 37.5 % | **52 ticks / 4 wp** | 15 of 800 |
| WORLD GP 1 | 13.0 % | 19.4 % | 44.9 % | 35 ticks / 4 wp | 39 of 1,095 |
| WORLD GP 1, PAL | 11.4 % | 17.9 % | 44.0 % | **46 ticks / 5 wp** | 42 |
| GRAND FINAL | 10.3 % | 15.2 % | 30.1 % | 22 ticks / 2 wp | 20 |
| WORLD GP 1 on audit-6's build (one car any tick) | 12.6 % | 15.1 % | 22.8 % | 6 ticks / 1 wp | 0 |

The rule halves the capacity (one line per two ticks, ~30 a second) while the demand at speed is
five cars × one waypoint every ~6 ticks; `fgtr_ai` serves the lowest car index first, so the
pole car — the inside-holder the owner's request is about — waits longest. Its offset is then
the one worked out for an earlier waypoint, applied at the new target: through a bend that is an
offset for a different heading and turn. The bend order across the road still holds (3.1), and I
measured no road-use cost from it (car 5 off the road ≤ 1.6 % everywhere), so this is a
quality-of-line cost, not a visible fault I can show; the code's comment "a car that waits keeps
its last offset for a few ticks" is wrong for car 5. New finding **A7-3**.

**PAL / NTSC identity** with the even-tick rule and the automatic box's wait: §4.1 — identical.
**Exactness of the two speed-ups and of `fgtr_geo`**: §4.2, §4.3 — bit-identical.

Verdict: **REMEDIATION VERIFIED for what A6-3 named** — no mid-race frame over the record's
295/312 in any scenario I tried, none dropped before the flag, the probe's numbers exact, the
consoles identical, the rewritten code exact. But the frame budget is not met for the whole race:
a PAL frame still overruns, after the flag (A7-1, HIGH), and the record's setup number is a
misreading (A7-4). And the line-work rule starves the pole car (A7-3, LOW).

### 3.4 A6-4 — NEW DRIVER took a key held in from DRIVERS as a press

*Claim:* up / down held into NEW DRIVER wait for a release; a press in the same frame as a held
letter's repeat is still taken.

*Code:* `menu_page_enter` sets `US_MREP = $FFFF` on entering `MP_NAME` (after the A5-6 `stz`);
`name_input` returns to the left/right checks while it reads $FFFF, and only a frame with neither
UP nor DOWN held clears it (`stz z:US_MREP`); the letter-turn path now `jsr menu_draw` and falls
through into the left/right / A / START / B checks instead of `jmp menu_draw`. Width: the inserted
`cmp #MP_NAME` is A8, `rep #$20` keeps Z, both paths into the `:` label are A16/I16; `menu_draw`
returns A16/I16.

*Observed* (audit-6's `e6_menu.py`, unchanged but for the harness module, → `logs/e7_menu.log`,
`shots/ini_*.png`, `shots/opt_*.png`):

| case | audit-6 (eb35628a) | this ROM |
|---|---|---|
| DOWN held from 10 frames before A on DRIVERS through 80 frames on NEW DRIVER | first letter `ZAA` on the first live frame, then `YAA`, `XAA` … (`JAA` at release) | **`AAA` throughout and after release** (`ini_24`) |
| UP held in the same way | `BAA`, `CAA` … (`RAA`) | **`AAA`** (`ini_25`) |
| RIGHT, A, START, B held in | nothing beyond the press that opened the page | the same, row for row |
| LEFT/RIGHT pressed while UP is held and repeating, 16 phases | 1 of 16 lost | **0 of 16 lost** |
| the rest of the page (both alphabet ends on first and last letters, both row ends, the 19-frame delay and 4-frame repeat, UP+DOWN, LEFT+RIGHT, X/Y/L/R/SELECT, A moves on, B abandons with the battery untouched byte for byte, START from the middle letter writes 64 bytes, all slot 1, equal to the live block) | as audit-6 | identical (log lines match audit-6's step for step) |

Verdict: **REMEDIATION VERIFIED.** No test holds a key into the page or presses left/right on a
repeat frame: the fix is unguarded (§8, plant F7, stays green).

### 3.5 A6-5 — the fields' design was not reproducible from the tree

*Claim:* `field_estimate.py --calibrate LOG…` computes `EVENT_BIAS`, `PLAYER_BIAS` and a new
`LEADER_BIAS` from `field_sweep.py --laps` output, dropping the standing first lap (which the
sweep's output and header now name); the dicts in the file are its output for the build the last
redesign used; `--design --only 3,5,8,11` reproduces those four shipped fields; the record says
the fields are data.

**`--calibrate` on my own sweep of the final build** (`logs/calibrate.log`):

| | the file's dicts | `--calibrate` on my sweep | record §5 ("the calibration of the final build") |
|---|---|---|---|
| `EVENT_BIAS` | {0: −0.1, 2: 0.2, 3: 5.9, 4: 0.7, 5: −1.0, 6: −0.0, 7: 0.4, 8: 4.4, 9: 0.8, 10: 0.2, 11: 3.0} | {0: 0.0, 1: 1.0, 2: 0.8, 3: 0.8, 4: 0.9, 5: 0.1, 6: 0.8, 7: 0.9, 8: 1.0, 9: 0.8, 10: 1.8, 11: 2.8} | "the rivals within 0–1.8 % of the estimate on eleven events (2.8 % on GRAND FINAL)" — **exactly** |
| `PLAYER_BIAS` | {0: −0.8, 1: −2.5, 2: −0.8, 3: −4.9, 4: −0.8, 5: 1.8, 6: −0.9, 7: −0.8, 8: −4.6, 9: −0.4, 10: −2.2, 11: −1.8} | {0: −0.7, 1: −2.5, 2: −0.7, 3: −4.9, 4: −0.8, 5: 1.8, 6: −0.9, 7: −0.6, 8: −4.6, 9: −0.4, 10: −2.2, 11: −1.8} | "the stock car 5 % quicker than estimated on NEON HARBOR" — V; the file's dict reproduces to 0.2 |
| `LEADER_BIAS` | {3: 11.1, 5: 9.3, 8: 9.4, 11: 9.4} | {0: 2.6, 1: 3.2, 2: 2.8, 3: 8.0, 4: 3.6, 5: 7.5, 6: 3.1, 7: 2.7, 8: 7.2, 9: 7.2, 10: 6.1, 11: 6.9} (the tool's note: "clean only where the leader finished behind the stock car" — on this build it never does, so these are eased laps) | "the pole car 6–8 % slower … on GRAND CIRCUIT, NEON HARBOR, RED MESA and PINE RIDGE" — V for WORLD GP 1 / 2, NEON HARBOR and GRAND CIRCUIT; not RED MESA's STREET CUP 2 (3.6) or PINE RIDGE's ROOKIE CUP 2 (3.2) |

The tool works and its output on the final build is what §5 says. The file's `EVENT_BIAS`
differs from it by up to 5.1 points on the four events the last redesign touched (STREET CUP 1
5.9 against 0.8, PRO TROPHY 3 4.4 against 1.0) — as the file's comment says, those are the
pre-redesign fields' — and by up to 1.6 on unchanged ones (WORLD GP 2 0.2 against 1.8, PRO
TROPHY 1 −0.0 against 0.8). `LEADER_BIAS` can be measured only on a build where the stock car
beat the leader; no such build is in the tree, so it is not reproducible from it (the record
says where it came from).

**`--design --only 3,5,8,11`** with the file's dicts: prints exactly the four shipped fields
(STREET CUP 1, STREET CUP 3, PRO TROPHY 3, GRAND FINAL; `design_cmp.py`, `logs/design_*.log`).
✓. `--design` for all twelve: the other eight are not reproduced — expected for the six never
redesigned in round 3 (their corrections were never in this file), but also for **WORLD GP 1
and WORLD GP 2, redesigned in round 3**: as audit-6 found, nothing in the tree prints them. The
record now says, generally, that the fields are data and `--design` "reproduces a shipped field
only under the corrections it was designed with", which covers this — but those corrections are
gone.

**The passing rule** (record §1.2: "every rival but the leader at least 4 % slower a lap").
Audit-6 found it broken on STREET CUP 3 and WORLD GP 2. STREET CUP 3 was redesigned and now holds
(car 4 6.3 % slower). WORLD GP 2 was not: its car 3 is **2.9 %** slower measured (2.5 %
estimated). And with the lines now by grid place, car 4 (line +9) of four kept fields is within
4 % as measured: PRO TROPHY 1 **3.4 %**, PRO TROPHY 2 **3.6 %**, PRO TROPHY 3 **3.6 %**, ROOKIE CUP 3
**3.9 %** — and by the tree's own estimate (`field_estimate.py` with no flag, which applies the
file's biases) seven fields have a non-leader inside 4 % (ROOKIE CUP 2 +3.3, ROOKIE CUP 3 +3.1,
STREET CUP 2 +3.5, STREET CUP 3 +3.8, PRO TROPHY 1 +2.8, PRO TROPHY 2 +3.2, WORLD GP 2 +2.5). The
sweep's driver still gets past and finishes 2nd everywhere, so nothing a player meets breaks; the
record's rule is simply not what the fields are.

Verdict: **REMEDIATION INCOMPLETE** (the tool and the record's account of it are good;
`--calibrate` reproduces §5 and the file's `PLAYER_BIAS`; `--design` reproduces the four fields
it claims). Remaining: WORLD GP 1 / 2 not reproducible and not marked as such per field; the
4 % rule stated as a property of the fields when, as measured, five fields break it (the record
should state it as a design target, or the fields should keep it). Part of **A7-5** (LOW).

### 3.6 A6-6 — a quick, brave rival ploughing onto the grass in the final

*Claim:* addressed by A6-1 and the rebalance; rivals' road use re-measured in the record.

GRAND FINAL, the sweep's driver, whole race (`an7_all.log`): off the road cars 1–5 **1.72, 1.30,
6.93, 0.80, 1.57 %** on NTSC (PAL 1.73, 1.30, 6.92, 0.92, 1.53); near a wall 0, 0, 3.11, 0, 0.42 %;
no rescue. On audit-6's build its BRAKER (then the slowest car, line +12) was off 7.1 %. Now
the car that ploughs onto the grass is car 3 — NOVALUX t1 with the BRAKER driver again, line
+4 — at the same rate, and it is the slowest car of this field (3.1). The record calls it "the
two quickest cars … 5–6 %" (§8, §1.2) — wrong car (3.2). Elsewhere: WORLD GP 2 cars 1, 4, 5 off
the road 1.2, 1.1, 0.8 % (audit-6: its CHARGER 2.3 %); every other event ≤ 0.7 %; no rival is
rescued in any of my races.

Verdict: **ACCEPTED-AS-STATED, not fixed** — the record names inside-line-on-fast-bends as a
known limit (§8) with the fix it did not take; the rate is unchanged (7 %), and it moved from the
slowest car to a middle one. LOW, carried in A7-2 (the ordering) and A7-4 (the claim).

### 3.7 A6-7 — two tests narrower than cited

*Claim:* the manual identity test has a third race that shifts (up early through the gears —
labouring — and down once), presses on ticks that are never a PAL frame's second tick, and
checks the gear changed on the same ticks on both consoles; the OPTIONS test seeds a spare
battery byte before each refused press and requires it untouched.

Read: both as described (`fgt_region_probe.py` 149–187, `test_forge_gt_region.py` 105–125,
`test_forge_gt_frontend.py` 930–957). The probe's own output on this ROM (§3.3): the shifting
race's gear changes `[[207, 2], [237, 3], [267, 4], [387, 5], [567, 4]]` on both consoles. The
presses all land on ticks ≡ 3 (mod 6) — one-tick PAL frames — so the first tick of a two-tick
frame is not exercised by the test (my `mpress` pairs in §4.1 do: their 2nd and 9th presses land on ticks 371 and 1241, ≡ 5 mod 6, the first tick of a two-tick frame — identical on both consoles). Falsified in
§8: F2 (a shift fault the two first-gear races cannot see) and F3 (audit-6's F6b, which stayed
green on audit-6's build) — both red: F2 fails on "the shifting race did not shift as scripted: []", F3 on "right changed
nothing and still saved" (audit-6's identical plant had left it green).

Verdict: **REMEDIATION VERIFIED.** (The shifting race's presses could also be put on the first
tick of a two-tick PAL frame; not required by A6-7.)

## 4. Regression check

### 4.1 PAL / NTSC tick identity, automatic and manual, with presses

Audit-6's method, re-run on this ROM (`e6_region.py` with presses planned on PAL and replayed on
NTSC at the same race ticks; `e9_region_ticks.py` with the pad held; comparers `e6_region_cmp.py`
and `e9_cmp_noprog.py`; `logs/rg_*.log`, `logs/e9_*.log`, `region/*.json`). `e6_region` compares
the WHOLE cars block (every field but `CF_PROG`, which a PAL two-tick frame takes on its other tick by
design — so `CAR_LWP`, `CAR_LDX`, `CAR_LDY`, the line work's schedule, are in the comparison) plus
`US_GEAR` and `US_MPULL`, at every race tick both consoles ended a frame on.

| run | box | what the pad does | common ticks | ticks that differ | gears / `US_MPULL` seen |
|---|---|---|---|---|---|
| ROOKIE CUP 1 `mpress` | manual | B held; R ×4 (to fifth), L ×2, R, L ×3, SELECT — two presses land on ticks 371 and 1241 (≡ 5 mod 6: the FIRST tick of a PAL two-tick frame) | 1,251 (200..1700) | **0** | 1–5 / 0, 1, 2, $8000 |
| SAKURA RING `mpressr` | manual | the same with RIGHT held (into the grass and barriers) | 1,251 | **0** | 1–5 / 0, 1, 2, $8000 |
| STREET CUP 1 `mpress` | manual | as `mpress` | 1,251 | **0** | 1–5 / 0, 1, 2, $8000 |
| STREET CUP 2 `mlab` | manual | R ×3 in the first ticks (to fourth from rest: labouring), later L ×2, SELECT | 1,251 | **0** | 1–4 / 0, 1, 2, $8000 |
| ROOKIE CUP 1 `apress` | automatic | B + RIGHT held; R, L (ignored by an automatic box), SELECT ×3 | 1,251 | **0** | 1–3 / 0 |
| WORLD GP 1 `apress` | automatic | the same, on RED MESA with the full grid of big cars | 1,251 | **0** | 1–3 / 0 |
| ROOKIE CUP 1 `br` / STREET CUP 1 `br` | automatic | B + RIGHT held (audit-2's case) | 1,251 each (0..1500) | **0** | — |
| ROOKIE CUP 1 `mb`, SAKURA `mb3`, `mbr` | manual | first gear on and off the limiter; third from rest (labouring); RIGHT held | 1,251 each | **0** | — |

Identical on every tick in all eleven pairs, automatic and manual, with presses — including the
automatic box, whose gearbox now waits for the second tick of a PAL two-tick frame: its gear is a
function of the speed alone (`fgtr_gear_tab`), so the gear after the frame's last tick is the
NTSC gear at that tick, and nothing the physics reads depends on it (`US_MPULL` is the only
gearbox output `fgtr_speed` and `fgtr_rescue` read, and an automatic box never sets it:
`fgt_race.asm` 1766, 2123, 2668). The line work's schedule is the tick's (`US_LINEB` from
`US_TICKS & 1`), so `CAR_LWP/LDX/LDY` agree too.

### 4.2 The multiply helpers: `fgtr_amul`, `fgtr_lmul`, the changed `fgtr_scale`

*Claim:* `fgtr_amul` gives `fgtr_smul`'s product (it takes `fgtr_lmul`'s one-multiply path when
the value is under 256 either way), and `fgtr_scale` gives the same product without re-writing
WRMPYA before its second multiply.

Proof, then an exhaustive check:

- `fgtr_smul(a, u)` = sign(a)·sign(u)·S(|a|, |u|), with `fgtr_scale`'s
  S(m, v) = ⌊(v mod 256)·(m mod 256) / 256⌋ + (v mod 256)·⌊m / 256⌋ + [v ≥ 256]·m. For v ≤ 255
  that is ⌊v·m/256⌋ exactly (the second term is a multiple of 256 before the shift); for
  v = 256 it is m = ⌊256·m/256⌋. `fgtr_lmul(a, u)` = sign(a)·sign(u)·(v ≥ 256 ? m :
  ⌊v·(m mod 256)/256⌋), which for m ≤ 255 is the same ⌊v·m/256⌋. `fgtr_amul` takes `fgtr_lmul` for
  a in 0..255 (`cmp #256 / bcc`) and $FF01..$FFFF = −255..−1 (`cmp #.loword(-255) / bcs`), i.e.
  exactly m ≤ 255, and `fgtr_smul` otherwise. Every unit component the game forms is a value of
  `fgt_sin_bin` or its negation: the table's 1,024 entries run −256..+256 (`logs/mulcheck.log`).
- **Exhaustive check** (`mulcheck.py`, a bit-level model of the three routines — 16-bit wrap,
  8-bit port writes): `fgtr_amul` = `fgtr_lmul` = `fgtr_smul` on **all 262,143** pairs
  a ∈ −255..255 × u ∈ −256..256 (a superset of the game's units), 0 mismatches, and both equal the
  true product rounded toward zero; and `fgtr_amul` = the old `fgtr_smul` on every
  a ∈ −32767..32767 × every one of the 405 distinct unit components the table gives
  (26,541,675 pairs), 0 mismatches. Clobbers: `fgtr_lmul` touches Y, RC_MAG, RC_SGN where
  `fgtr_smul` touched X, Y, RC_MAG, RC_SGN, RC_ACC, RC_SCL; at both call sites in `fgtr_ai`
  (1008, 1015) Y is reloaded before each call, X is reloaded (`ldx z:RC_CAR`) after the second, and
  neither RC_ACC nor RC_SCL is read afterwards.
- **`fgtr_scale` without the second WRMPYA write.** The model can only say the arithmetic is the
  same if WRMPYA still holds |u|.lo; that is a hardware question. Fullsnes ("SNES Maths
  Multiply/Divide", `docs/reference/fullsnes.txt` 2810–2815): "Set WRMPYA (or leave it unchanged,
  if it already contains the desired value), then set WRMPYB …" — a multiply does not consume
  WRMPYA. The same reliance was already in the tree before this round and verified by every
  audit since: `fgtr_arm`'s top-speed product (`fgt_race.asm` 511–512, "$4202 still holds the
  share"). Between the two WRMPYB writes of `fgtr_scale` (lines 135 and 148) the code is
  `lda $4216 / xba / and / sta RC_ACC / sep / lda RC_SCL+1` — no call. Nothing else can write the
  port there: NMI is the only interrupt (`$4200` is written $81 — NMI + auto-joypad — and 0;
  no IRQ bit anywhere; the IRQ vector is the stub), and no NMI path writes $4202–$4206: I
  grepped every feature the race scene includes and every global runtime the NMI hook calls
  (`oam_nmi_dma`, `fgtt_nmi`, `fgtp_nmi`, `fgts_nmi`, `fgtk_nmi`, `fgtc_nmi`, the scene manager's
  core): the only writers of the math ports in the race scene are `fgt_race.asm` (main thread)
  and `fgt_cars.asm`'s `fgtc_project` (main thread, via `fgtr_smul`/`fgtr_mul12`). The
  automatic tick-for-tick check against the Python driving model (`test_forge_gt_tuning.py`,
  green in §2), which exercises `fgtr_scale` on every tick of every car's motion, agrees.

Verdict: the products are bit-identical for every input the game can give. ✓

### 4.3 `fgtr_geo` and the new `fgtr_line`: the same offsets as before

*Claim:* the per-waypoint geometry precomputed by `fgtr_geo` and the new `fgtr_line` that reads
it give the offsets the old `fgtr_line` computed in place.

- Read: `fgtr_geo` computes, per waypoint i, exactly what the old `fgtr_line` computed for its
  target waypoint — the turn t from the headings of i−1 and i+1 (the old code's
  `CAR_WP + LOOK − 1` / `+ LOOK + 1`), the cut ⌊min(|t|, 24)·19/16⌋ signed by t, t clamped to ±16,
  the room max(0, half width − 11), and the unit vector of i's heading — and the new
  `fgtr_line` is the old one's arithmetic with those five values read from the table. The old
  aim was `offset ∓ cut` by the sign of t; the new is `offset − cut_signed`: the same.
  `i − 1` is formed as `i + N − 1` and wrapped by `fgtr_wp_rec`'s single subtraction (valid, it
  is < 2N).
- **The table, exhaustively, in the ROM:** at the green of every race I recorded (§3.3, §4.4), all
  `8 × N` bytes of `US_LGEO` read from work RAM equal a model of the OLD code's per-waypoint
  arithmetic, computed from the converter's path file and the ROM's sine table (`an7.py`
  `geo`), on all six circuits (215, 257, 269, 207, 190, 280 waypoints): **every byte equal**, and
  `US_LGEOI` = N (the table complete) at every green.
- **The offsets, on every frame of every race:** each rival's cached `CAR_LDX`/`CAR_LDY`
  against a model of the OLD `fgtr_line` (eb35628a's arithmetic, `an7.py` `line_model`) for the
  waypoint it was worked out for (`CAR_LWP`) and the car's lane and line: **0 mismatches** in
  all 51 races I recorded on this ROM (about 3.3 million car-frames of racing), and the five first lines worked out at setup
  match too.

Verdict: identical. ✓

### 4.4 The sweep: is the stock car 2nd on all twelve?

My sweep (`field_sweep.py --frozen … --laps`, four processes, `logs/sweep_[abcd].log`) and,
independently, my own whole races with the same driver (`e7_race.py <e> ref`, NTSC — which
reproduced the sweep's lap times to the hundredth on every event I compared):

| event | stock car | sweep place | off the road | rescues | leader ahead at the flag | audit-6's build: leader ahead |
|---|---|---|---|---|---|---|
| ROOKIE CUP 1 | PICO 13 | **2** | 0 % | 0 | 1.8 s | 1.9 s |
| ROOKIE CUP 2 | PICO 13 | **2** | 1 % | 0 | 2.0 s | 2.2 s |
| ROOKIE CUP 3 | SPARRA RS | **2** | 0 % | 0 | 1.8 s | 1.8 s |
| STREET CUP 1 *(redesigned again)* | HALCYON C | **2** | 0 % | 0 | **15.1 s** | 1.9 s |
| STREET CUP 2 | BISON V8 | **2** | 0 % | 0 | 1.4 s | 1.6 s |
| STREET CUP 3 *(redesigned)* | GLACIER X4 | **2** | 5 % | 0 | **12.3 s** | 3.7 s |
| PRO TROPHY 1 | MERIDIAN GT | **2** | 0 % | 0 | 1.5 s | 1.5 s |
| PRO TROPHY 2 | MERIDIAN GT | **2** | 0 % | 0 | 1.4 s | 1.3 s |
| PRO TROPHY 3 *(redesigned again)* | NOVALUX S | **2** | 0 % | 0 | **14.1 s** | 1.8 s |
| WORLD GP 1 | NOVALUX S | **2** | 0 % | 0 | 4.0 s | 4.2 s |
| WORLD GP 2 | AEGIR LM | **2** | 0 % | 0 | 6.0 s | 6.2 s |
| GRAND FINAL *(redesigned again)* | AEGIR LM | **2** | 3 % | 0 | **15.0 s** | 1.6 s |

**2nd on all twelve — the record's row reproduces** (and "at most 5 % of a race off the road":
STREET CUP 3's 5 %). But the four fields this remediation redesigned now put their leader
12–15 s up the road after the race — it laps 4.4–5.8 % quicker than the stock car (STREET CUP 1
69.4 s against 73.7; PRO TROPHY 3 59.1 against 62.2; STREET CUP 3 72.2 against 75.6; GRAND
FINAL 58.2 against 60.8), outside the estimator's own leader window (`LEADER = (−4.6, −1.8)`) on
two of them (STREET CUP 1 −5.8 %, PRO TROPHY 3 −5.0 %) and at its edge on the other two (−4.5, −4.4 %), and against the record's "one rival about 3 % quicker a lap". The new
`LEADER_BIAS` (9–11 %) was measured where the pole car lapped slower than it does on the final
build (6.9–8.0 %, §3.5), so the leaders were designed too quick.

**Bracketed** (audit-6's knobs on the sweep's own `pad_for`: `late` brakes as late as its brakes
allow and corners at 106 % of the rivals' pace; `noline` never pulls out to pass; NTSC):

| event | `noline` | the sweep's driver | `late` | audit-6's build: `late` / `noline` |
|---|---|---|---|---|
| ROOKIE CUP 1 | **2nd**, 1.8 s behind (3rd 1.6 s back) | 2nd, 1.8 s | 2nd, 2.1 s | 2nd / 2nd |
| ROOKIE CUP 2 | — | 2nd, 2.0 s | **4th** | — |
| ROOKIE CUP 3 | — | 2nd, 1.8 s | 2nd, 1.5 s | — |
| STREET CUP 1 | 3rd, 21.4 s (0.1 s behind 2nd) | 2nd, 15.1 s | 2nd, 9.9 s | **1st by 4.3 s** / 4th |
| STREET CUP 2 | — | 2nd, 1.4 s | 2nd, 5.0 s | — |
| STREET CUP 3 | 2nd, 13.8 s | 2nd, 12.3 s | 2nd, 10.0 s | 2nd / 4th |
| PRO TROPHY 1 | — | 2nd, 1.5 s | 2nd, 2.7 s | — |
| PRO TROPHY 2 | — | 2nd, 1.4 s | 2nd, 0.8 s | — |
| PRO TROPHY 3 | 4th, 21.4 s (0.3 s off 3rd) | 2nd, 14.1 s | 2nd, 7.4 s | **1st by 5.0 s** / 3rd |
| WORLD GP 1 | — | 2nd, 4.0 s | 2nd, 4.4 s | — |
| WORLD GP 2 | — | 2nd, 6.0 s | **5th** | — |
| GRAND FINAL | 2nd, 15.1 s | 2nd, 15.0 s | 2nd, 22.5 s | 2nd / 2nd |

Read: **the podium is in reach everywhere for the careful driver, and the first race is
friendly** (ROOKIE CUP 1: even the driver who never pulls out is 2nd). But `late` is not a
uniformly better driver on this build (4th in ROOKIE CUP 2, 5th in WORLD GP 2 — it corners too
fast for PINE RIDGE), and **no scripted driver wins any event**: where audit-6's `late` won
STREET CUP 1 by 4.3 s and PRO TROPHY 3 by 5.0 s it is now 2nd, 10 and 7 s down. The record (§8)
still says "a skilled player will win some events without parts"; on this build that is not
shown by any driver I have, and on the four redesigned events the win looks out of reach without
parts. Whether a person can win there needs a person. New finding **A7-2** (with 3.1).

### 4.5 The geometry fill over the countdown

`e7_countdown.py` (`logs/cd_*.log`) on the longest line (GRAND CIRCUIT, 280 waypoints) and
PINE RIDGE (257), with START, SELECT, A, B, L, R, X, Y pressed in turn every third frame and
START held for 40-frame stretches through the whole countdown:

| run | the green at race tick | `US_LGEOI` at the green | table full at tick | `US_PAUSE` ever set | the timer ever rose |
|---|---|---|---|---|---|
| NTSC, GRAND CIRCUIT, keys | 200 | 280 | 69 | no | no |
| PAL, GRAND CIRCUIT, keys | 200 | 280 | 69 | no | no |
| PAL, GRAND CIRCUIT, no keys | 200 | 280 | 69 | no | no |
| NTSC, PINE RIDGE, keys | 200 | 257 | 64 | no | no |

And at the green of every whole race in §3/§4 (24 + variations, six circuits, both consoles):
`US_LGEOI` = N and the table equal to the model (§4.3). The countdown cannot be cut short or
paused: in phase 0 `fgtr_tick` only decrements `US_TIMER` (from `FGT_COUNTDOWN` = 200, set only
in `fgtr_arm`) and goes to `@grid`; START is read only in the racing phase and only after its
first second; nothing else writes `US_PHASE` to 1. The fill completes at tick 4 + ⌈(N−4)/4⌉ ≤ 79
for the longest legal line (`FGT_PATH_MAX` = 320), which the source asserts against the countdown.
(`FGT_PATH_MAX` duplicates `trackgeom.PATH_MAX` by hand — both 320 today; the converter refuses a
longer line, so nothing is at risk while they agree.) ✓

### 4.6 Initials, options, saves (spot-check)

NEW DRIVER: §3.4 (every step as audit-6's, the two A6-4 cases fixed). OPTIONS (`e6_menu.py`'s
OPTIONS session, a cartridge-RAM sentinel before every press): every press that changes the
option writes the battery (sentinel overwritten, slot = block), every refused press — tapped or
held 90 frames, SPEED and GEARS, left and right — writes nothing (sentinel intact): 16 presses,
as on audit-6's build. Saves: START on NEW DRIVER writes 64 bytes, all slot 1, equal to the live
block; B abandons with cartridge RAM byte-identical; the race's banked result, the prize and the
battery after a whole race are in `test_forge_gt_race_rules.py` (green). ✓

## 5. Width and memory discipline

Read: `git diff eb35628a -- '*.asm' '*.inc' '*.toml'` (`--numstat`: `fgt_race.asm` +288/−164,
`menu.asm` +14/−1, `forge_gt.inc` +5/−2, `state.toml` +7/−2). Each site read against the CPU's
width at that instruction, not the annotation; `make width-check` is green (§2).

| site | class | verdict |
|---|---|---|
| `fgtr_geo` (`fgt_race.asm` 1275–1410) | stack balance | `pha` [count] on entry; per waypoint `pha` [count, heading-before] … `sbc 1,s` … `pla`; the count decremented in place (`lda 1,s / dec / sta 1,s`); both exits (`jmp @done` when `US_LGEOI ≥ RC_PATHN`, and the count reaching 0) go through `@done: pla / rts`. Every push and pull a word (A16 throughout but the two windows). Balanced |
| `fgtr_geo` A8 windows | width | the multiplier window (`sep` … `sta $4202` (\|t\| ≤ 24) … `sta $4203` … `rep`) and the byte-store window (`sep` … t low byte to +4, room to +5 … `rep`) are straight-line, no branch or push inside; `Y` (the cut's sign) survives them |
| `fgtr_geo` bytes and words | dirty high bytes | `fgt_paths_bin + 4 / + 6` word reads masked `and #255`; t sign-extended by hand; the table's t and room stored as bytes (A8), cos / sin / cut as words (A16); the asserts bound t (< 128) and the table's size (`US_LGEO_SIZE ≥ 8 × FGT_PATH_MAX`, 2,560 B) |
| new `fgtr_line` | stack balance and the `n,s` reads | `phx` [car]; `phx` [car, geo] — `lda 3,s` = car; `pha` [car, geo, aim] — `lda 3,s` = geo, `lda 1,s` = the aim; out: `pla`, `pla`, `plx`. Each `n,s` read is at the depth it assumes. Balanced. The `f:US_LGEO_LONG + n, x` reads are long (bank $7E explicit) with X = geo ≤ 2,552 |
| `fgtr_amul` | widths at targets | both labels `.a16 .i16`, entered only from A16/I16 code; tail-`jmp`s keep the callee's `rts` |
| `fgtr_scale` second product | the multiplier | §4.2 |
| `fgtr_ai` line-work block moved before the alternate-tick aim | clobbers | `fgtr_line` clobbers A, Y, RC_T, RC_STEPX/Y, RC_MAG, RC_SGN and keeps X; `fgtr_ai` reads RC_D0..RC_D2 only after it writes them below; X is reloaded (`ldx z:RC_CAR`) at the top and kept by `fgtr_line` |
| `fgtr_tick` `US_LINEB` and the gearbox skip | flags across `rep` / branches | all A16; `@gearbox` / `@geared` labelled `.a16 .i16`; `lda a:US_SAV + SV_OPT / and #OPT_MANUAL` reads the global save block in the low mirror (DB = 0, `$0D22`) |
| `fgtr_arm` driver record now 2 bytes | index | `asl` once; `fgt_driver_tab + 0 / + 1` are the only fields read; `fgt_line_tab` indexed by X = car × 2 (words) |
| `menu_page_enter`, `name_input` | width / flags | `cmp #MP_NAME` (A8), `rep #$20`, `bne` — REP leaves Z; both paths into the `:` label A16/I16; `US_MREP` is a DP word (`u16@dp`); `jsr menu_draw` returns A16/I16 into `@lr` (`.a16 .i16`) |
| new state | declared, placed | `lgeo` (`u16[1280]`, `$7E107E–$1A7D`), `lgeoi` (`$1C0C`), in `state.toml`; the race scene's WRAM grew from 3,074 to 6,700 B (`allocation_report.txt`); the cars block moved to `$1A7E–$1C09`, still asserted inside the low mirror (`fgt_race.asm` 17). **`US_LGEOI` is addressed `a:` (DB = 0, so it must stay below `$2000`) with no `.assert`** — `US_LINEB` and `US_PROGI` beside it have one. Latent only (it is at `$1C0C`); filed in A7-5 |
| reads before writes | `US_LGEO`, `US_LGEOI` | `fgtr_arm` zeroes `US_LGEOI` and fills waypoints 0..3 before the five first `fgtr_line`s (whose targets are waypoint 1 on every circuit: every car's grid waypoint is N − 1, observed on all six); `fgtr_line` reads only its car's target, which the fill reaches by tick ≤ 79, and no rival works a line out before the green (`fgtr_ai` runs only in the racing phase). The table at the green equals the model everywhere (§4.3) |

No width, stack, bank, dirty-high-byte or read-before-write defect in the new 65816 code. One
missing guard (`US_LGEOI`'s mirror assert).

## 6. Test-surface check (this round's new and changed tests)

| test | output read | independent of the engine? | state cycle | verdict |
|---|---|---|---|---|
| `test_rivals_keep_their_lanes_and_take_their_drivers_lines_through_bends` (changed) | every rival's position each tick against the converter's centre line; the estimate's lap times for ROOKIE CUP 1 | yes (path file; estimate) | a 70 s race on SUNSET BAY | ✓ for SUNSET BAY's order across the road. The pace check is the ESTIMATE's, for one field, and only its ends (`pace[4] == min`, `pace[0] == max`): it cannot see the measured inversions of 3.1 or any other field. The name still says "their drivers' lines" — the lines are no longer the drivers' (a test name is a contract) |
| `test_a_manual_race_is_tick_for_tick_the_same_on_either_console` (strengthened) | md5 of the cars block (PROG zeroed) + `US_MPULL` + `US_GEAR` at every common tick; the gear-change ticks | yes (console against console) | three 15 s races, one shifting (up early, labouring, down once) | ✓ — the shifting race now catches a shift fault the first-gear races miss (F2). Its presses land only on one-tick PAL frames (ticks ≡ 3 mod 6) |
| `test_holding_left_or_right_on_options_chooses_once` (strengthened) | the options byte in WRAM and SRAM, a seeded spare SRAM byte | yes | right/left held, refused presses | ✓ — now sees a refused press that writes (F3) |
| `test_the_dearest_mid_race_frames_fit_too` (new) | `US_LOAD_V` and `US_FRAMES` per frame, through `frame_scan.scan(9, 20.0)` | yes (the frame counter) | WORLD GP 1's first 20 s, both consoles | ✓ for what it names (F4). It stops 20 s in, and `frame_scan` itself stops at the flag: the overrun of A7-1 is outside every test. Its bar is 95 %; the measured frame is 295 of the bar's 296.4 |
| `test_the_race_fades_in_on_the_grid_it_will_start_from` (changed: waits for the fade to begin) | sprites, text, screenshots during and after the fade | yes | the fade-in | ✓ — the wait is bounded (60 frames) and the test still fails if the cars are not drawn in the fade (F6) |

Behaviour this round claims with no test that would fail: A6-4 (a key held into NEW DRIVER; a
press on a repeat frame — F7 stays green); lines on any circuit but SUNSET BAY; the measured
pace order of any field; the frames after the flag; the line work's staleness; `--calibrate`
and `--design` reproducing anything.

## 7. The owner's three round-3 requests, as they now stand

| request (owner's words) | invariant (audit-6's) | now | verdict |
|---|---|---|---|
| 1 "a simple entry screen where up-down changes the letter and left-right changes your position with Start to continue is standard fare" | letters in a row, the one being set marked; up/down turn only it, round the alphabet; left/right move only the mark; START from anywhere; B backs out; battery untouched until START; nothing carried in from the last page | every step as audit-6 observed, and the two A6-4 cases fixed (a key held in does nothing; a left/right press on a repeat frame is taken) — 3.4 | **VERIFIED** (how the 19-frame delay and 4-frame repeat feel needs the owner's hands) |
| 2 "street cup 1 and the grand final needing rebalancing" | every event a podium for a careful driver in its stock car; a better driver wins some, none by a street; nothing out of the podium's reach; the first race friendly | 2nd on all twelve for the sweep's driver; ROOKIE CUP 1 a podium even for a driver who never pulls out; no walkover — but the four redesigned fields (STREET CUP 1, STREET CUP 3, PRO TROPHY 3, GRAND FINAL) now have a leader 4.4–5.8 % a lap quicker that finishes 12–15 s ahead, and no scripted driver wins any event (audit-6's `late` won STREET CUP 1 and PRO TROPHY 3; it is now 2nd, 10 and 7 s down) — 4.4 | **PARTIAL**: the podium as asked; the win, which the record says a skilled player will get in some events, is out of every scripted driver's reach in the two events the owner named (A7-6). A person may do better: not judged |
| 3 "different waypoints and lane positions so they don't hog the same positions … slower, less tuned cars take wider, unoptimized turns, while the faster cars hold the inside and make it harder for the player to pass" | rivals visibly on different parts of the road; the slower, less tuned cars wide and the faster inside — by the CAR's pace in its field; an inside-holder harder to pass; no more grass, walls or rescues than before | lanes ✓ on every circuit; across the road in bends the pack is in grid order on every circuit (3.1); the pole car — the field's quickest in all twelve — holds the inside everywhere; the slowest car is on the back row, widest, in eleven; but the middle of the field is out of pace order in STREET CUP 3, WORLD GP 2 and the GRAND FINAL (whose slowest car holds +4 and is the one on the grass 6.9 % of the race); road use otherwise no worse than audit-6 measured; the pole car's line goes stale (A7-3). "Harder to pass": not re-measured by me — the line magnitudes are audit-6's, now assigned by grid place | **PARTIAL** (much improved: audit-6 found the owner's ordering in 4 fields of 12; I measure it in 8–9) |

## 8. Falsification

Done LAST and alone: every emulator process of mine had finished (`ps` showed none reading this
tree; another session was working in a different worktree). `falsify7.py` → `logs/falsify.out`,
per-plant `logs/falsify_F*.log`. For each plant: the exact text asserted to occur once,
replaced, `touch game/forge_gt/main.asm && make forge_gt` (the ROM's md5 checked to have MOVED),
the named test run with `-k`, the file copied back from a byte copy, `cmp`-ed, `git diff` on it
checked empty, the ROM rebuilt and its md5 checked against `e7711d21…` before the next plant.
Every plant is one line.

| # | test (new / changed this round) | plant (old → new) | re-creates | result | why it failed |
|---|---|---|---|---|---|
| F1 | lanes test (`-k lanes`) | `fgtr_line`: `ldy z:RC_T / bpl :+` → `bmi :+` | A6-1 reversed: every line signed to the OUTSIDE — the pole car widest, the back row inside | **1 failed** | "car 1 is further inside than car 2: … 9.9 / 8.8 …" |
| F5 | lanes test, its new pace check | `gen_game_data.py` ROOKIE CUP 1: first and last rival swapped | a field not laid out by pace (quickest on the back row) | **1 failed** | "the field is not laid out slowest at the back to quickest on pole" |
| F2 | manual identity test (`-k manual_race`) | `fgtr_pad`: `and #FGT_SUB_CATCH / bne @noshift` → `beq @noshift` | a shifter that works only on a PAL catch-up tick — never on NTSC; the two first-gear races cannot see it | **1 failed** | "the shifting race did not shift as scripted: []" |
| F3 | OPTIONS test (`-k holding_left_or_right`) | `options_lr @same`: `jmp menu_sfx` → `jmp ::fgsv_save` | audit-6's F6b: a refused press writes the battery (green on audit-6's build) | **1 failed** | "right changed nothing and still saved" (`b'\x00' != b'\xa5'`) |
| F6 | fade-in test (`-k fades_in`) | race `enter`: `ldx #8` (the prime loop) → `ldx #2` | the race fades in with the cars not yet drawn | **1 failed** | "cars drawn during the fade: {0}" |
| F4 | `test_the_dearest_mid_race_frames_fit_too` | `fgtr_ai`: `inc a:US_LINEB` → `nop` | the one-car limit gone: every rival that passed a waypoint works its line out on the same even tick | **1 passed** | with the geometry precomputed, five lines on one tick do not reach 95 % in WORLD GP 1's first 20 s — the limit (and its cost, A7-3) is not what keeps that stretch under the bar |
| F8 | the same | `fgtr_engine`: `.repeat 7` (the divider's wait) → `.repeat 600` | ≈ 1,200 CPU cycles more on every racing frame (≈ 2 % of the dearest) | **1 failed** | "pal: mid-race a frame took 301 of 312 lines" |
| F7 | (initials test, `-k initials`) | `name_input`: `cmp #$FFFF` → `cmp #$FFFE` | A6-4's held-in key back | **1 passed** — expected: no test holds a key into the page (§6). The plant's on-screen effect was not separately observed |

Five of this round's five new or changed tests went red on a one-line fault each, for the
reason the test exists (F1, F5, F2, F3, F6, F8); F4 shows the mid-race test's margin is not
the line-work limit's to defend; F7 shows A6-4 is unguarded. At the end (`falsify.out`, after
F8): `git status --short` shows only `?? docs/audit/forge_gt-audit-7.md` and
`?? docs/fgt/dx_paper_cuts_audit7.md`; `git diff --stat` is empty; `build/forge_gt.sfc` is
`e7711d21bd77248bb5abc18dae0bc7be`.

## 9. New findings

Severities as audit-6 (HIGH = wrong behaviour a player would hit, a false claim that hides one,
or a test that cannot fail; MEDIUM = real but contained; LOW = polish, or a claim that hides
nothing).

| # | sev. | finding | evidence | action |
|---|---|---|---|---|
| A7-1 | **HIGH** | **A PAL frame still overruns — after the flag.** Twelve frames after the player's flag the music tick has faded the race song and started loading the podium sting (`Tad_LoadSong` at flag + 10); two frames later a frame costs ~85 lines more than its neighbours. On NTSC that frame reaches 213–252 of 262 lines (252 = 96.2 %: STREET CUP 1, `noline`). On PAL, when it falls on a two-tick frame, it overruns: STREET CUP 2, PAL, frames 6713–6714 — about 325 lines of work, the main loop's sentinel untouched at the park point, `US_FRAMES` not stepped: one repeated picture as the field runs home. Roughly one PAL race in five should land it on a two-tick frame (it depends on the frame phase of the player's crossing). Not caused by this remediation (audit-6's build has the same frame) — but `frame_scan.py` stops at the flag (`US_PHASE < 2`), so the record's "none dropped" and its binding case (295/312) describe only the race before the flag, and no test looks after it | 3.3; `logs/race7_pal_4_noline.json`, `logs/flag_ntsc_0.log`, `logs/an7_all*.log` | **fix**: keep the sting's load off a two-tick frame (or split it / start it before the flag's frames are dear), and scan to the scene's end in `frame_scan.py` and the region test |
| A7-2 | MEDIUM | **The grid is not the field's pace order in three fields, so the owner's ordering is still inverted in the middle of them.** Measured (flying laps, my sweep): STREET CUP 3 car 3 (+4 inside) 2 % slower than car 2 (−7 wide); WORLD GP 2 car 3 (+4) 2.7 % quicker than car 4 (+9) — inverted by the estimate too; GRAND FINAL car 3 (NOVALUX t1 BRAKER, +4) the slowest car of the field, behind both wide cars — and the one off the road 6.9 % of the race. The remediation's "every field is laid out slowest … to quickest on pole" is a design intent, checked by the lanes test on one field's estimate at its two ends only | 3.1, 3.6; `logs/sweep_*.log`, `an7_sweep.py` | **fix** the three fields (re-design with the final build's calibration and check the MEASURED order), or give the line by measured pace rank; a test that pins every field's measured order (the sweep's laps are already in hand) |
| A7-3 | LOW | **The line work starves the pole car.** One line per two ticks, served in car order: car 5 — the inside-holder — runs with an offset worked out for an earlier waypoint 17–45 % of race ticks, up to 52 ticks / 4 waypoints (PRO TROPHY 2) and 46 ticks / 5 waypoints (WORLD GP 1, PAL), and 13–42 of its waypoints a race (≤ 3.8 %) never get a line. On audit-6's build (one any tick): at most 6 ticks / 1 waypoint, none missed. No road-use cost measured; the code's "keeps its last offset for a few ticks" is wrong | 3.3; `logs/an7_all*.log` | fix (serve the most stale car first, or round-robin from the last served) — a few cycles, no extra line work |
| A7-4 | LOW | **The record's new account of the round still mis-states measurements.** The GRAND FINAL's grass time is given as the two quickest cars' 5–6 % (§1.2, §8, impl. report, HANDOFF) — it is car 3's (6.9 %), the pole car is 1.6 % not 6.3 %; "only on SUNSET BAY are the back two outside the centre line" (also RED MESA and PINE RIDGE); "first 8 waypoints at setup" (4); "a few ticks" (A7-3); "the race's first frame … 244 of 262" (the scene switch is five frame periods; 244 is the wrapped stamp of the last); §8's "9–11 %" against §5's "6–8 %" for the pole car; the lanes test's name ("their drivers' lines") | 3.2, 3.3, 3.6 | fix the text; rename the test |
| A7-5 | LOW | **A6-5's residue and two latent guards.** WORLD GP 1 and 2 (round-3 redesigns) still cannot be reproduced from the tree; the record's 4 % passing rule is broken, as measured, on PRO TROPHY 1 (3.4 %), 2 (3.6), 3 (3.6), ROOKIE CUP 3 (3.9) and WORLD GP 2 (2.9; also by the estimate) — the sweep's driver still gets by, so nothing a player meets; `US_LGEOI` is addressed with DB = 0 but has no low-mirror `.assert` (its neighbours do); `FGT_PATH_MAX` duplicates `trackgeom.PATH_MAX` by hand | 3.5, 5 | state the rule as a design target or keep it; add the assert; derive the constant |
| A7-6 | MEDIUM | **The four fields redesigned in this remediation put the win out of reach.** Their leaders lap 4.4–5.8 % quicker than the stock car (STREET CUP 1 −5.8 %, PRO TROPHY 3 −5.0 %: outside the estimator's own leader window −4.6 … −1.8) and finish 12–15 s ahead of the sweep's driver (audit-6's build: 1.6–3.7 s); audit-6's `late` driver, who won STREET CUP 1 by 4.3 s and PRO TROPHY 3 by 5.0 s, is now 2nd, 10 and 7 s down, and wins none of the twelve. The new `LEADER_BIAS` (9–11 %) assumed a slower pole car than the final build has (6.9–8.0 %). The owner asked for STREET CUP 1 and the GRAND FINAL to be rebalanced; the record still says a skilled player will win some events without parts | 4.4, 3.5 | re-calibrate on the final build and re-design the four (or move the leader window), then re-sweep with the bracket drivers |

## 10. Aggregate verdict

**Remediation of audit-6 (audit-2): PARTIAL.**

| # | verdict |
|---|---|
| A6-1 | **INCOMPLETE** — lines by grid place, in grid order across the road on every circuit; the grid is not the measured pace order in STREET CUP 3, WORLD GP 2 and the GRAND FINAL (A7-2) |
| A6-2 | **INCOMPLETE** — the named claims corrected; new mis-statements in the replacement (A7-4) |
| A6-3 | **VERIFIED** for the mid-race frames it named (none over 295/312 before the flag, none dropped, consoles identical, the new code exact) — with a PAL overrun found after the flag (A7-1, pre-existing) and the pole car's line starved (A7-3) |
| A6-4 | **VERIFIED** |
| A6-5 | **INCOMPLETE** — `--calibrate` and `--design --only 3,5,8,11` do what they claim; WORLD GP 1 / 2 still irreproducible, the 4 % rule broken on five fields as measured (A7-5) |
| A6-6 | **ACCEPTED-AS-STATED** (not fixed; documented as a known limit; it is now the GRAND FINAL's car 3) |
| A6-7 | **VERIFIED** |

No remediation introduced a regression in what it touched: the PAL/NTSC identity holds tick for
tick (eleven pairs, automatic and manual, with presses); the multiply helpers and the geometry are
bit-identical (exhaustive check, and the ROM's table and every cached offset against a model of
the old code); the suite is green (297/297) and every gate is green, with the kit's other two
rails byte-identical. Two things got worse beside the findings: the redesigned fields put the
win out of reach (A7-6, MEDIUM) and the line-work rule leaves the pole car's line stale far
longer than before (A7-3, LOW).

**The owner's three round-3 requests:**

| request | verdict |
|---|---|
| 1 — the initials screen | **VERIFIED** |
| 2 — STREET CUP 1 and GRAND FINAL rebalanced | **PARTIAL**: a podium for the careful driver in all twelve, the first race friendly, no walkover; but in both named events (and two more) the leader is now 15 s up the road for every scripted driver, and none wins anything (A7-6) |
| 3 — lanes and lines | **PARTIAL**: lanes ✓ everywhere; the field crosses the road in grid order on every circuit and the quickest car holds the inside everywhere; in three fields the middle cars' lines are not in pace order, and in the GRAND FINAL the slowest car holds +4 and is the one on the grass (A7-2); "harder to pass" not re-measured |

New findings: **one HIGH** (A7-1: a PAL frame overruns twelve frames after the flag — the sting's
load — and NTSC reaches 96 % there; outside every scan and test), **two MEDIUM** (A7-2 the fields'
measured order; A7-6 the redesigned fields' leaders), **three LOW** (A7-3 line-work starvation of
the pole car; A7-4 the record's new mis-statements; A7-5 A6-5's residue and two latent guards).

Not judged here: feel, sound, and how a person races — every driver is a script and I cannot hear
the game; whether the stale pole-car line or the middle-field inversions read on screen needs the
owner's eyes.
