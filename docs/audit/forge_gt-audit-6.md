# SUPERFORGE GT — audit-6: round 3 (audit-2 of audit-5's remediation + audit-1 of three new requests)

Independent verification, by observation on the emulator, of round 3
(`88834d84..eb35628a`): the remediation of audit-5's findings A5-1 … A5-11, and
three new owner requests (the initials screen, the rebalanced fields, the
rivals' lanes and lines), against the owner's own words
(`docs/audit/forge_gt-round3-impl.md` §1). No code was changed and nothing was
remediated. *(Written section by section as the evidence came in.)*

## 1. What was audited

| | |
|---|---|
| tree | `~/SuperForge/.claude/worktrees/showcase-build`, branch `claude/forge-gt`, HEAD **`eb35628a`** (`git log --oneline -1`: "forge_gt round 3: rivals' lanes and lines, rebalanced fields, audit-5 remediated"); `git status --short` empty when I began |
| the round | `git diff 88834d84 --stat`: 21 files, +2,228 / −316 (`ce10ff93` the initials screen, `eb35628a` the rest) |
| ROM | `build/forge_gt.sfc`, 4,194,304 B, md5 **`f4ef65de9d3ccbedd1a1b49041290cf2`** (the brief's); `make -n forge_gt` "Nothing to be done" at the start. A `-g` re-assembly of the same sources into scratch, linked with a label file (`relink.sh`), is byte-identical (md5 `f4ef65de…`): the label file decodes the tables below from the ROM image |
| comparison build | `88834d84` (the round audit-5 read), extracted with `git archive` into scratch (no checkout, no worktree) and built there: md5 `dcb6ac0faff8127a3f8a29a5461f0f6e` — audit-5's ROM exactly (`build_old.sh`) |
| date | 2026-11-13 |
| emulator | Mesen2 lockstep core through `tests/fgt_drive.py` (`Session`) and `tools/fgt/play.py` (`Career`); every process with its own `SF_MESEN_HOME`; experiments read a frozen copy of the ROM, assets, generated includes and symbol map (`frozen/`, md5 checked) so nothing depended on `build/` staying put |
| not done | real hardware; listening (I cannot hear the game); playing by hand — every "driver" below is a script, and I say which. Where a verdict needs a person's hands or ears I say so |

Commands (from the worktree, with the brief's `PATH`; scripts in scratch, each run with its own
`SF_MESEN_HOME` by `run_py.sh` / `q.sh`):

```
python3 -m pytest tests/<module> -q -p no:cacheprovider --junitxml=…   # 12 modules, one per process
make width-check tick-check time-check cleanroom map-check register rail-registered ; make microzero racer ; md5sum …
python3 tools/fgt/field_sweep.py <events> --frozen <copy> --laps        # all twelve, four processes
python3 tools/fgt/field_estimate.py [--design]
python3 tests/fgt_region_probe.py ; python3 tools/fgt/rescue_load.py   # each under SF_REGION=ntsc and pal
e9_region_ticks.py / e6_region.py (+ comparers)   # PAL/NTSC identity, audit-5's method and with presses
e6_slow_base.py, e6_slow_trace.py, e6_wall.py      # the rescue against slow driving and a pinned labouring box
e6_menu.py, uninit_mrep.py                         # NEW DRIVER, OPTIONS, HOME → DRIVERS, uninitialised reads
e6_decode.py                                       # the catalogue from the ROM image
e6_race.py <event> ref|late|noline|park (new and audit-5's build), an6_*.py   # whole races, lanes, gaps, road use
e6_pass.py <event> <car> inside|outside <bend>     # passing attempts
e6_cost.py <event> <seconds> [--select-every N]    # per-frame cost, both consoles, both builds
falsify6.py                                        # §8, last
```

Scratch: `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit6/`
(scripts at the top, `logs/` the outputs quoted below, `shots/` pictures). Some scripts began
as audit-5's (`audit5b/`); I read each before running it, changed what I needed, and every
number below comes from my own run on this build.

## 2. Test re-run

One module per process (`python3 -m pytest tests/<module> -q -p no:cacheprovider`, with
`--junitxml` beside it), the six emulator modules side by side, each with its own
`SF_MESEN_HOME` (`run_all_tests.sh` → `logs/<module>_run1.log` / `.xml`). The ROM was
`f4ef65de…` before the run (`logs/md5_before_tests.txt`) and after it. The machine was loaded
by my own races and probes beside the suite (load 10–20 on 8 cores), so the durations are not
the modules' own. The summary lines, verbatim, with the count each module collected:

| module | collected | summary line | exit |
|---|---|---|---|
| `test_forge_gt_frontend.py` | 31 | `======================== 31 passed in 284.72s (0:04:44) ========================` | 0 |
| `test_forge_gt_race_view.py` | 26 | `======================== 26 passed in 745.13s (0:12:25) ========================` | 0 |
| `test_forge_gt_tuning.py` | 22 | `======================== 22 passed in 738.27s (0:12:18) ========================` | 0 |
| `test_forge_gt_race_rules.py` | 20 | `======================= 20 passed in 1368.77s (0:22:48) ========================` | 0 |
| `test_forge_gt_audio.py` | 6 | `======================== 6 passed in 189.36s (0:03:09) =========================` | 0 |
| `test_forge_gt_region.py` | 9 | `======================== 9 passed in 560.80s (0:09:20) =========================` | 0 |
| `test_fgt_tools.py` | 12 | `============================== 12 passed in 3.20s ==============================` | 0 |
| `test_fgt_cars_convert.py` | 16 | `============================== 16 passed in 7.86s ==============================` | 0 |
| `test_fgt_sky_convert.py` | 30 | `============================== 30 passed in 6.96s ==============================` | 0 |
| `test_fgt_ui_convert.py` | 20 | `============================== 20 passed in 4.48s ==============================` | 0 |
| `test_fgt_show_convert.py` | 60 | `============================= 60 passed in 15.21s ==============================` | 0 |
| `test_fgt_tracks.py` | 44 | `============================= 44 passed in 43.17s ==============================` | 0 |

The JUnit files agree (tests / failures / errors / skipped per module: 31/0/0/0, 26/0/0/0,
22/0/0/0, 20/0/0/0, 6/0/0/0, 9/0/0/0, 12/0/0/0, 16/0/0/0, 30/0/0/0, 20/0/0/0, 60/0/0/0, 44/0/0/0).
**296 collected, 296 passed, no failure, no skip.** The counts match the design record's §6
table (31, 26, 22, 20, 6, 9, 12, and 170 for the five converter modules). `build/forge_gt.sfc`
was `f4ef65de…` after the run (`logs/md5_after_tests.txt`).

Gates (`gates.sh` → `logs/gates.log`, `logs/gate_*.log`), the brief's list:

| command | result line | exit |
|---|---|---|
| `make width-check` | `width_lint: 0 finding(s) across 287 file(s)` | 0 |
| `make tick-check` | `tick_lint: 0 NEW finding(s) across 911 file(s); 352 held by the baseline` | 0 |
| `make time-check` | `no_wallclock: 0 NEW finding(s) across 334 file(s); 0 grandfathered by the baseline` | 0 |
| `make cleanroom` | `cleanroom: clean (name tripwire only — NOT a completeness guarantee)` | 0 |
| `make map-check` | `map_lint: 0 NEW finding(s) across 334 file(s); 1552 accessor call site(s) examined, 0 baselined` | 0 |
| `make register` | `register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction` | 0 |
| `make rail-registered` | notes only, no error (site 6: 61 images) | 0 |
| `make microzero racer` | both relinked (make found them out of date), exit 0 | 0 |
| `md5sum build/microzero.sfc build/racer.sfc` | `008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26` — the brief's two: the kit's other rails are untouched | — |

`git status --short` after the gates: only `?? docs/audit/forge_gt-audit-6.md`.

## 3. Audit-5's findings: validation (audit-2)

Verdict per finding first; the evidence follows. For each behaviour, audit-5's own experiment
was re-run on this ROM (its scripts, adapted only to the new boot and symbols), and where the
remediation's claim went beyond audit-5's case I added one.

### 3.0 Verdict table

| # | sev. | implementer's action | verdict | evidence (3.n) |
|---|---|---|---|---|
| A5-1 | HIGH | gearbox every tick; only the note on PAL's second tick | **REMEDIATION VERIFIED** | 3.1 |
| A5-2 | MED | labouring manual box judged by the texel rule only | **REMEDIATION VERIFIED** | 3.2 |
| A5-3 | MED | deferred to the owner's play-test | **ACCEPTED-AS-STATED** (steering unchanged this round: `fgtr_grip` / `fgtr_pad` steering not in the diff; needs a person's hands — I cannot judge feel) | — |
| A5-4 | LOW | coast over the eased pace; brake only 40 over the uneased | **REMEDIATION VERIFIED** | 3.4 |
| A5-5 | MED | three tests added; squeal-by-sound and excursion cost not | **REMEDIATION VERIFIED** for the three tests asked for (each red on its own fault); the two residuals **ACCEPTED-AS-STATED** | 3.5, §7, §8 |
| A5-6 | LOW | `stz US_MREP` on page entry | **REMEDIATION VERIFIED** (harness blind spot unchanged, as stated) | 3.6 |
| A5-7 | MED | five parts re-specified | **REMEDIATION VERIFIED** | 3.7 |
| A5-8 | LOW | weight parts renamed; NEEDS path removed | **REMEDIATION VERIFIED** | 3.7 |
| A5-9 | LOW | B on HOME saves and goes to DRIVERS; the rest not done | **ACCEPTED-AS-STATED** (the part done is verified; the empty credits panel and the first-release career's initials remain, as the report says) | 3.8 |
| A5-10 | LOW | left/right a press each; choose, not toggle; no-op writes nothing | **REMEDIATION VERIFIED** (the no-write half has no test: §7) | 3.9 |
| A5-11 | MED | fields re-measured, three (five) redesigned, §8 corrected | **REMEDIATION VERIFIED** (new issues in the rebalance: A6-5) | 3.10, 4.2 |

### 3.1 A5-1 — PAL / NTSC identity with a manual box

Code: `fgtr_tick` now calls `fgtr_engine` on every racing tick (`fgt_race.asm:706`); the
gearbox half (the auto box's gear, the manual box's limiter / labour state `US_MPULL`) runs
on both ticks of a PAL two-tick frame, and only the note (`@note`, `:2604-2609`: `US_REV`
chasing its target) returns early on the first. **Does anything in the physics read the note?**
`US_REV` is read by `fgt_hud.asm` (the rev bar) and `fgt_snd.asm` (the engine's pitch) and by
nothing in `fgt_race.asm` but `fgtr_engine` itself (`grep -rn US_REV engine game`). No.

**Audit-5's own method, re-run** (`e9_region_ticks.py` + comparison, `logs/e9_*.log`,
`region/{ntsc,pal}_*.json`): 1,500 race ticks, every car's state each frame keyed by the tick it
ended on, `CF_PROG` counted apart (it is taken on a different tick of a two-tick frame by
design):

| run (audit-5's labels) | audit-5 (`88834d84`) | this ROM: ticks where any car's state but PROG differs, of the common ticks |
|---|---|---|
| ROOKIE CUP 1, B, manual (first gear, on and off the limiter) | **differs** from tick ~318 | **0 of 1,251** (MPULL seen 0 and $8000) |
| ROOKIE CUP 3, B + RIGHT, manual | **differs** | **0 of 1,251** |
| ROOKIE CUP 3, B, manual, third gear from the green (labouring, then the limiter) | **differs** | **0 of 1,251** (MPULL seen 0, 1, 2, $8000) |
| ROOKIE CUP 1, B + RIGHT, automatic | identical | 0 of 1,251 |
| STREET CUP 1, B + RIGHT, automatic | identical | 0 of 1,251 |

**With presses** — audit-5's runs held the pad still, and the suite's new test does too. My
`e6_region.py` (`region/e6_*.json`, `e6_region_cmp.py`): the PAL run presses at the first frame
whose starting race tick is at or past each target and records the ticks it used; the NTSC run
presses at exactly those ticks (a frame starting at tick T takes the edge on tick T+1 on either
console). Compared after every frame: the WHOLE cars block (all 33 fields of six cars, PROG
zeroed), `US_GEAR` and `US_MPULL`, byte for byte.

| run | presses (race ticks) | gears / MPULL seen | common ticks | differing |
|---|---|---|---|---|
| ROOKIE CUP 1, manual, B held: R ×4, L ×2, R, L ×3, SELECT | 300 … 1400 | 1–5 / 0, 1, 2, $8000 | 1,251 | **0** |
| STREET CUP 1, manual, the same presses | 300 … 1400 | 1–5 / 0, 1, 2, $8000 | 1,251 | **0** |
| STREET CUP 2, manual, R ×3 in the first ten ticks (fourth from rest: labouring), L ×2, SELECT | 204 … 1300 | 1–4 / 0, 1, 2, $8000 | 1,251 | **0** |
| ROOKIE CUP 1, automatic, B + RIGHT: R, L (ignored) and SELECT ×2 | 200 … 1100 | 1–3 / 0 | 1,084 | **0** |
| ROOKIE CUP 3, manual, B + RIGHT held (into the run-off and barriers), the same presses | 300 … 1400 | 1–5 / 0, 1, 2, $8000 | 1,251 | **0** |
| *positive control:* ROOKIE CUP 1, manual, presses, on **audit-5's build** `88834d84` | 300 … 1400 | — | 1,251 | **1,128, from tick 348** |

The positive control shows the comparison sees the defect A5-1 described; on this ROM the race
is tick-for-tick the same with a manual box — at rest, labouring, on the limiter, shifting both
ways, rescued with SELECT — and with an automatic one. The busiest frames in these runs: NTSC
201–223/262, PAL 260–279/312, none dropped. **REMEDIATION VERIFIED.**

### 3.2 A5-2 — the rescue and a labouring manual box

Code (`fgt_race.asm:1987-2010`): a car under `FGT_STUCK_SPD` used to count on every
throttle-only tick; now the PLAYER's car (`cpx #0`) with `US_MPULL & $7FFF` non-zero
(labouring: 1 or 2; bit 15, the limiter, is masked out) is sent to the texel rule instead —
counted only on a tick that ends on the texel it began, and leaking 8 on a tick that moves.
Rivals and automatic boxes are untouched (MPULL is 0 for them: `fgtr_engine` clears it
whenever the box is not the player's manual one).

**Is merely slow driving still rescued?** Audit-5's experiment (`e9e_slow_open.py`, extended to
15 s and every gear: `e6_slow_base.py`, `logs/slow_0.log`, `logs/slow_4.log`): a PICO 13 put
at rest on open grass or sand (120 texels of the same surface ahead, no barrier), throttle held.

| case (two circuits: SUNSET BAY, RED MESA) | audit-5 (`88834d84`) | this ROM: rescued while on the open patch? | STUCK peak (rescue at 90) |
|---|---|---|---|
| manual, grass, 2nd from rest | no (peak 70) | no / no | 24 / 33 |
| manual, grass, **3rd** from rest | **rescued at 1.48 s** | no / no | 40 / 37 |
| manual, grass, 4th, 5th | (5th: **rescued at 1.48 s**) | no / no | 40 / 37 |
| manual, sand, 2nd | — | no / no | 28 / 89 *after* it left the patch at 7.1 s (below) |
| manual, sand, **3rd, 4th, 5th** | **rescued at 1.48 s** | no / no (on SUNSET BAY 551 ticks under a quarter texel a tick in 15 s, never rescued) | 49 / 89 *after* it left the patch at 10.2 s (below) |
| automatic, grass | peak 36 | no / no | 89 / 89, both *after* leaving the patch (10.4 s, 11.4 s) |
| automatic, sand | peak 34 | no / no | 34 / 89 *after* leaving the patch at 5.2 s |

Every labouring case now gets going (on grass in third: 27, 55, 111, 232 units at 1, 2, 4, 8 s).
Every rescue in these runs came *after* the car had driven off its open patch (5–14 s in: RED
MESA's sand runs, the automatic grass runs, and a manual run on the road in fifth); I traced three of them (RED MESA, sand: manual 2nd, manual 3rd, automatic;
`e6_slow_trace.py`, `logs/slowtrace.log`): in each the car was sitting at (3591, 2808) against a
barrier (wall within 24 texels, wall events, position fixed for 1.5 s) — a pinned car, rescued as
it should be. The other late rescues (automatic on grass, fifth on the road) I did not trace; in
each the rescue came 1–4 s after the car had left its patch.

**Can a genuinely stuck car now escape?** The suite's pinned-car scenario (NEON HARBOR, steered
each tick through the nearest barrier, throttle held), with a manual box in every gear
(`e6_wall.py`, `logs/wall.log`):

| box | rescued after | ticks labouring | longest run on one texel |
|---|---|---|---|
| automatic | 3.28 s | 0 | 52 |
| manual, 1st | 2.57 s | 0 | 77 |
| manual, 2nd | 3.80 s | 180 | 49 |
| manual, 3rd | 3.22 s | 194 | 61 |
| manual, 4th | 2.87 s | 173 | 67 |
| manual, 5th | 2.75 s | 166 | 88 |

A labouring box pressed into a barrier does not move a texel, so the texel rule counts it and
it is rescued as fast as an automatic one. The exemption only stops counting ticks that
MOVE the car. One residual, by arithmetic and not hit in any run: a labouring car that moves
a texel less often than every ninth tick (under about 28/256 texel a tick) still gains on
the count (+1 a tick, −8 a texel); the slowest labouring crawl measured (sand, 55 units) is
twice that. **REMEDIATION VERIFIED.**

### 3.4 A5-4 — the catch-up braked a rival on a straight

Code (`fgt_race.asm:1081, 1126-1140`): the uneased pace is kept in `RC_D1`; over the eased pace
a rival only lifts (no throttle, no brake), and brakes only when 40 or more over the UNEASED
pace. Audit-5's experiment, the player parked on the grid for 150 s so every rival is soon
"far" (`e6_race.py … park`, `an6_park.py`, `logs/race6_{0,4}_park.json`):

| | audit-5 (`88834d84`) | this ROM |
|---|---|---|
| brake ticks on straights (the line asks for more than the cap), per rival per race | 6–8 (ROOKIE CUP 1), 6–20 (STREET CUP 2) | **0** on both events, every rival |
| steady straight-line speed far ahead (median) vs 7/8 of the cap | exactly 7/8 | ROOKIE CUP 1: 663, 684, 683, 677, 744 against 664, 684, 684, 678, 744; STREET CUP 2: 861, 868, 885, 908, 997 against 861, 867, 884, 909, 997 |

The easing is unchanged and no longer brakes. The suite's new test reads the same thing
(§7) and went red on the old rule (§8). **REMEDIATION VERIFIED.**

### 3.5 A5-5 — requests with no test that would fail

Audit-5 asked for three tests: a stock-car podium race on at least the first event, a test that
reads the catch-up, and a manual pad in the region identity check. All three exist
(`test_the_first_event_is_a_podium_for_its_own_stock_car`, `test_the_catch_up_only_slows_a_rival_far_ahead_and_never_brakes_it`,
`test_a_manual_race_is_tick_for_tick_the_same_on_either_console`), each reads the output it
names (§7), and each went red on a plant of the defect it guards (§8: F1, F4, F7). The two the
report says were not done — the squeal read from the sound state, and the cost of an
excursion — are still untested, as stated. Reach: the region test holds first gear only (the
limiter, not labouring or a shift: §7).
**REMEDIATION VERIFIED** (the residuals accepted as stated; the region test's narrow reach is A6-7).

### 3.6 A5-6 — `US_MREP` read before written

Code: `menu_page_enter` now clears it (`menu.asm:144`, `stz z:US_MREP`), before any page's
first tick. Audit-5's own experiment (`uninit_mrep.py`, adapted; `logs/uninit.log`), with
uninitialised-read detection on, and two cases added for the page that now reads the counter:

| case | audit-5 (`88834d84`) | this ROM |
|---|---|---|
| (a) START tapped, nothing held | nothing reported | nothing reported |
| (b) START with RIGHT held from the title into DRIVERS | the core printed `[CPU] Uninitialized memory read: $000057` / `$000058` | **nothing printed**; US_MREP 0 |
| (c) START every other frame from the title | HOME after 35 frames, slot 1's career | the same |
| (d) UP held title → DRIVERS → A → NEW DRIVER (the repeat counter is read on every frame of that page) | — | nothing printed; US_MREP 22 (the repeat running) |
| (e) RIGHT held the same way | — | nothing printed |

The harness's `get_uninitialized_reads()` still returns empty in every case (the blind spot
audit-5 described, which the implementer says was not changed): the verdict rests on the
core's own printed lines, which this log captures (audit-5's log shows them for (b)).
**REMEDIATION VERIFIED.**

### 3.7 A5-7 / A5-8 — the price list, and names that read as stages

Decoded from the ROM image (`e6_decode.py` → `logs/e6_decode.log`; labels from the md5-identical
relink): all twenty `needs` bytes are $FF; **no part is dominated** by another single part
(at least as much on every stat for no more money) — audit-5's five are gone: SPORT ECU 900
(1,0,0,0,0), PORT + POLISH 3,400 (2,0,…), RACE CAMS 8,500 (1,2,…), CLOSE RATIOS 4,000 (0,2,…),
LIGHT FLYWHEEL 9,000 (2,1,0,0,1). The weight kind is LIGHT SEATS / CARBON PANELS / STRIPPED
SHELL; no part name contains STAGE, LEVEL or MK; the string `NEEDS` is no longer in the ROM
image, and `shop_needs` is gone from `menu.asm` (the generator now `assert`s `needs == -1`,
`gen_game_data.py:333`). The only `LETTER` left in the image is in `UP / DOWN: LETTER`.

Did the re-spec break anything a test pins? `test_gearing_raises_the_top_speed_the_hud_shows`
buys GEARING = parts 5–8: its TOP delta is now 1+1+2+1 = 5 (was 3), and the test compares the
HUD's reading with the row the levels select, then `geared >= stock + 20` — it passed (§2).
ENGINE (parts 0–4) still totals ACC +8 / TOP +5, so the sprint test's car is unchanged.
`test_no_part_is_dominated_and_no_kind_reads_as_stages` reads the generator's table, not the
ROM's; the ROM decode above is the independent check, and they agree.

Not a finding, a note for the owner: by a weaker test — a part whose gains two cheaper parts
of other kinds give together for less — most expensive parts are "beaten" (e.g. STRIPPED
SHELL 12,000 = SPORT ECU + SPORT SPRINGS for 2,700 on ACC/GRP/HND). That is normal for a
stacking shop and not what A5-7 asked. CLOSE RATIOS now buys top speed (0,2,0,0,0); real
close ratios buy acceleration — a naming nit only. **A5-7 and A5-8: REMEDIATION VERIFIED.**

### 3.8 A5-9 — the way back from HOME, and the rest

`mp_back` for HOME is now `MP_FILE` and the B handler saves first when leaving HOME
(`menu.asm:299-307`). On the emulator (`e6_menu.py`, `logs/e6_menu.log`): a new career ACA
started, B on HOME → DRIVERS (page 6) listing `>1 ACA` with its 12,000 credits
(`shots/ini_23_B_on_HOME.png`), the slot written. The parts not done, as the report says:
DRIVERS and NEW DRIVER still draw an empty credits panel (`shots/ini_01_DRIVERS.png`,
`ini_02…png`, top right), and a first-release career cannot be given initials.
**ACCEPTED-AS-STATED** (the done part verified).

### 3.9 A5-10 — left / right on OPTIONS

Code: the menu's left/right dispatch reads `ES_INP_PRESS` (a press each, `menu.asm:327`), and
OPTIONS' handler is `options_lr` (`menu.asm:2480-2507`): right sets the bit, left clears it,
and if the bit is already as asked it plays the deny sound and returns before `options_set`
(the only store and save). On the emulator (`e6_menu.py`): before each step I flipped a
sentinel byte (offset 60) of slot 1 in cartridge RAM; any save of the career rewrites it.

| row | key | result | battery written? |
|---|---|---|---|
| SPEED | right (KM/H → MPH) | MPH | yes |
| SPEED | right again; right held 1.5 s | MPH | **no**, **no** |
| SPEED | left (→ KM/H); left again; left held | KM/H | yes; no; no |
| SPEED | right held 1.5 s from KM/H; left held from MPH | MPH; KM/H | yes (once each) |
| GEARS | the same eight steps | AUTO ↔ MANUAL, the same pattern | the same pattern |
| — | A (still a toggle) | flips | yes |

The page's rows and the strip (`LEFT / RIGHT: CHOOSE`) are in `shots/opt_*.png`. Held, an
option is chosen once; a press that changes nothing writes nothing. **REMEDIATION VERIFIED.**
(The suite's test cannot see the "writes nothing" half — §7, and falsified in §8.)

### 3.10 A5-11 — the fields and the record's account of them

The three actions audit-5 asked for were taken: PRO TROPHY 3 was redesigned with STREET CUP 1
and GRAND FINAL (and WORLD GP 1, 2); the design now uses measured per-event corrections rather
than the raw estimate; §8's wrong explanation is corrected and the better driver's wins are
recorded as accepted. Measured (4.2): the stock car is 2nd on all twelve; the better driver now
wins STREET CUP 1 and PRO TROPHY 3 by 4.3 and 5.0 s (audit-5: by 15.8 s each) and is 2nd in
GRAND FINAL (audit-5: 1st by 22 s) — no event is a walkover. **REMEDIATION VERIFIED.** What
the rebalance left behind is new and filed separately: stale corrections for three redesigned
events, two shipped fields the tool no longer reproduces, and the 4 % rule broken on the kept
STREET CUP 3 (A6-5).

## 4. The three owner requests (audit-1)

### 4.0 Verdict table

| request (owner's words) | invariant I derived | verdict | evidence |
|---|---|---|---|
| 1 "a simple entry screen where up-down changes the letter and left-right changes your position with Start to continue is standard fare" | the letters in a row, the one being set marked; up/down change only it, round the alphabet both ways; left/right move only the mark and stop at the ends; START accepts from anywhere; B backs out; the battery untouched until START; nothing carried in from the last page | **✓** (polish A6-4) | 4.1 |
| 2 "street cup 1 and the grand final needing rebalancing" | every event a podium for a careful driver in its stock car; a better driver wins some, none by a street; nothing out of the podium's reach; the first race friendly; the design reproducible | **✓** for play (2nd on all twelve; the better driver wins two by 4–5 s; the first race a podium even for a driver who cannot pass); the method behind it partly irreproducible (A6-5) | 4.2 |
| 3 "different waypoints and lane positions so they don't hog the same positions … slower, less tuned cars take wider, unoptimized turns, while the faster cars hold the inside and make it harder for the player to pass" | rivals visibly on different parts of the road; the slower, less tuned cars wide and the faster inside; an inside-holder harder to pass; no more grass, walls or rescues than before | **partial**: lanes ✓ everywhere, inside/wide separation ✓ on open circuits but every "wide" driver is inside the centre line on the three tight circuits; harder to pass ✓; road use better than before ✓; but the line follows the driver, not the car's pace — the owner's ordering holds in 4 fields of 12 and is reversed in the GRAND FINAL (A6-1) | 4.3 |

### 4.1 Request 1 — the initials screen

*Derived invariant:* on the NEW DRIVER page the three letters sit in a row with the one being
set plainly marked; UP and DOWN change only that letter, round the alphabet both ways (held,
it repeats at a readable rate); LEFT and RIGHT move the mark and nothing else, and stop at the
ends; START accepts from any position; nothing is written to the battery until it does; B (the
era's convention, and the page says so) backs out leaving nothing; no other key does anything;
and nothing typed on the previous page carries into this one.

Driven key by key (`e6_menu.py`, `logs/e6_menu.log`); after every step the letters and
chevrons were read off the text layer, the career block's initials and the whole of cartridge
RAM compared with its state on arrival, and a screenshot taken (`shots/ini_NN_*.png`, 29; I looked at
`ini_01`, `02`, `08`, `09`, `23`, `24`; every state is also in the log as text-layer reads).

| step | on screen (letters, chevron column) | battery |
|---|---|---|
| A on DRIVERS' empty slot 1 | `AAA`, ^/v at column 18 (the first), first letter gold; strip `YOUR INITIALS AAA`, `UP / DOWN: LETTER`, `LEFT / RIGHT: MOVE`, `START: DONE   B: BACK` (`ini_02`) | unchanged |
| DOWN at A | `ZAA` (wraps) | unchanged |
| UP at Z, UP again | `AAA`, `BAA` | unchanged |
| LEFT on the first letter; LEFT held 60 frames | no move, no change (the code queues the deny sound; I cannot hear it) | unchanged |
| RIGHT, UP, RIGHT | mark on 2nd (`BBA`), then 3rd (`ini_09`) | unchanged |
| RIGHT on the last letter; RIGHT held 60 frames | no move | unchanged |
| UP held 120 frames on the 3rd | a change on the press, then at frame 19, then every 4 frames (27 changes) | unchanged |
| DOWN held 60 | the same cadence downward | unchanged |
| the 3rd letter to Z, UP; then DOWN | `…A`, then `…Z` (both alphabet ends on the last letter too) | unchanged |
| UP+DOWN held together | UP wins (letter goes up) | unchanged |
| LEFT+RIGHT pressed together | LEFT wins (mark moves left) | unchanged |
| X, Y, L, R, SELECT tapped | nothing | unchanged |
| A on the 1st or 2nd letter | the mark moves on (A on the last finishes: the suite's test, re-run green) | unchanged |
| B | DRIVERS, `1 NEW GAME` (`ini_19`) | **unchanged, byte for byte** |
| A again | NEW DRIVER at `AAA` with the mark on the first | unchanged |
| RIGHT, UP, UP, START from the middle letter | HOME, `NO CAR - VISIT THE DEALER`; career `ACA` | 64 bytes changed, all in slot 1 (offsets 0..63), equal to the live block |

Keys held IN from DRIVERS (held from 10 frames before the A that opens the page, through 80
frames on it):

| held | what the page did |
|---|---|
| RIGHT, B | nothing (both act on a press only) |
| A, START | nothing more than the press that opened the page |
| **DOWN** | **the first letter turned on the page's first live frame (`ZAA`) and kept repeating (`YAA`, `XAA` …)** |
| **UP** | **the same upward (`BAA`, `CAA` …)** |

So a player who reaches slot 2 or 3 with DOWN and is still holding it when pressing A finds the
first letter already turning. `menu_page_enter` clears `US_MREP` and `name_input` counts a held
UP/DOWN as a fresh press when the counter is 0 (`menu.asm:2270-2287`) — the hold from the
previous page is taken as a press on this one. Finding **A6-4** (LOW).

Also measured: a LEFT/RIGHT press made while UP is held can be lost — 1 of 16 phases tried —
because a frame on which the held letter repeats returns (`jmp menu_draw`) before the
left/right/A/START/B checks (`menu.asm:2310`). Folded into A6-4.

Verdict: **✓ as asked** — up/down the letter, left/right the position, START to continue, B
back, the battery untouched until START, the screen plainly the era's. Polish: A6-4. (How it
*feels* — the 19-frame delay and 4-frame repeat — needs the owner's hands.)

### 4.2 Request 2 — STREET CUP 1 and GRAND FINAL rebalanced (and the rest of A5-11)

*Derived invariant:* (the owner's earlier words, which these fields serve: "a well executed
racer [can] come in the top 3 even if we haven't unlocked all the tuning upgrades") in every
event a careful driver in the event's own stock car reaches the podium; a slightly better
driver can win some, but no event is a walkover (won by a street) or out of the podium's
reach; the first race in particular is friendly to a new player. And, for the record's
method: the fields are designed from measurements that reproduce.

**The sweep, all twelve events, on the frozen ROM** (`field_sweep.py --frozen … --laps`, four
processes: `logs/sweep_[abcd].log`). Each event also re-run by my `e6_race.py ref`, which calls
the tool's own `pad_for` and reproduced every place and every lap time to the tick
(`logs/race6_<e>_ref.json`); the gaps at the flag are from those runs (`an6_gaps.py`):

| event | stock car | place | off the road | rescues | leader ahead at the flag | 3rd behind |
|---|---|---|---|---|---|---|
| ROOKIE CUP 1 | PICO 13 | 2 | 0 % | 0 | 1.9 s | 3.0 s |
| ROOKIE CUP 2 | PICO 13 | 2 | 0 % | 0 | 2.2 s | 5.8 s |
| ROOKIE CUP 3 | SPARRA RS | 2 | 0 % | 0 | 1.8 s | 4.9 s |
| **STREET CUP 1** | HALCYON C | 2 | 0 % | 0 | 1.9 s | 10.6 s |
| STREET CUP 2 | BISON V8 | 2 | 0 % | 0 | 1.6 s | 4.7 s |
| STREET CUP 3 | GLACIER X4 | 2 | **6 %** | 0 | 3.7 s | **1.2 s** (4th 3.8 s) |
| PRO TROPHY 1 | MERIDIAN GT | 2 | 0 % | 0 | 1.5 s | 6.8 s |
| PRO TROPHY 2 | MERIDIAN GT | 2 | 0 % | 0 | 1.3 s | 5.3 s |
| **PRO TROPHY 3** | NOVALUX S | 2 | 0 % | 0 | 1.8 s | 17.2 s |
| WORLD GP 1 | NOVALUX S | 2 | 0 % | 0 | 4.2 s | 12.4 s |
| WORLD GP 2 | AEGIR LM | 2 | 0 % | 0 | 6.2 s | 8.3 s |
| **GRAND FINAL** | AEGIR LM | 2 | 4 % | 0 | 1.6 s | 22.9 s |

The record's row ("2nd on all twelve events … at most 6 % of a race off the road") reproduces
exactly. The pattern is uniform: the quickest rival laps within 1 % of the stock car (1.7–2.0 %
quicker on the two WORLD GPs; `logs/an6_sweep.log`), the stock car starts last, and the sweep's
driver ends 1.3–6.2 s behind the leader.

**Bracketed** with drivers of my own (`e6_race.py`, the sweep's `pad_for` with knobs, as
audit-5's): `late` brakes at all its brakes will do and corners at 106 % of the rivals' pace
(better); `noline` never pulls out to pass (worse).

| event | worse (`noline`) | the sweep's driver | better (`late`) | audit-5's `late` on round 2 |
|---|---|---|---|---|
| ROOKIE CUP 1 | **2nd**, 1.9 s behind (3rd 1.5 s back) | 2nd, 1.9 s behind | 2nd, 2.0 s behind | 2nd (audit-5's `noline`: **6th**) |
| STREET CUP 1 | 4th, 0.3 s behind 3rd | 2nd, 1.9 s behind | **1st by 4.3 s** | 1st by 15.8 s |
| STREET CUP 3 | 4th, 0.8 s behind 3rd | 2nd, 3.7 s behind; 3rd 1.2 s back | 2nd, 2.9 s behind (3rd 1.5 s back) | 2nd |
| PRO TROPHY 3 | 3rd (6.4 s behind the leader) | 2nd, 1.8 s behind | **1st by 5.0 s** | 1st by 15.8 s |
| GRAND FINAL | 2nd, 1.6 s behind (3rd 18.9 s back) | 2nd, 1.6 s behind | 2nd, 3.8 s behind (3rd 16.7 s back) | 1st by 22.0 s |

Read: **no event is a walkover any more** — of the three events audit-5's better driver won by
16–22 s, a driver with the same knobs (on the sweep's round-3 driver) now wins two (STREET CUP 1, PRO TROPHY 3) by 4–5 s and is 2nd in the
third (GRAND FINAL); **none is out of the podium's
reach** for the sweep's driver; the GRAND FINAL's win is out of reach for all three scripted
drivers (the pole car on the stock car's pace, 1.6–3.8 s ahead after six laps), which is the
record's "winning takes parts, or the next car". **The first race is friendly**: in ROOKIE CUP 1
even a driver who never pulls out to pass is 2nd (audit-5's build: 6th). Where the field is
close (STREET CUP 1, STREET CUP 3) a driver who cannot pass is 4th, a few tenths off the podium.
I cannot say how a person fares; every driver here is a script.

**Are `EVENT_BIAS` / `PLAYER_BIAS` measurements or fudge factors?** The code uses them only
where the header says: `lap_time(...) * (1 + bias / 100)` in `design()` and `main()`
(`field_estimate.py:131, 139, 175, 179`), nowhere else, and the ROM does not see them. No
script in the tree computes them. I recomputed both from my sweep's `--laps` output
(`an6_sweep.py`, `logs/an6_sweep.log`): rival bias = median over the non-leading rivals of
measured / estimate − 1; player bias = the stock car's measured / estimate − 1.

| event | `EVENT_BIAS` | measured, every interval | measured, first interval dropped | `PLAYER_BIAS` | measured (first dropped) |
|---|---|---|---|---|---|
| ROOKIE CUP 1 | +0.1 | +1.8 | **+0.1** | −0.8 | **−0.8** |
| ROOKIE CUP 2 | — | +1.4 | (no second lap for rivals) | −2.5 | **−2.5** |
| ROOKIE CUP 3 | +0.8 | +1.8 | **+0.8** | −0.8 | **−0.8** |
| STREET CUP 1 *(redesigned)* | +1.3 | +3.2 | +2.1 | −5.0 | −4.9 |
| STREET CUP 2 | +1.0 | +1.8 | **+1.0** | −0.8 | **−0.8** |
| STREET CUP 3 | +0.2 | +0.5 | +0.1 | +1.9 | **+1.9** |
| PRO TROPHY 1 | +0.7 | +0.7 | **+0.7** | −0.9 | **−0.9** |
| PRO TROPHY 2 | +1.1 | +1.2 | **+1.1** | −0.8 | −0.9 |
| PRO TROPHY 3 *(redesigned)* | +0.9 | +2.6 | **+2.5** | −4.6 | **−4.6** |
| WORLD GP 1 *(redesigned)* | +0.9 | +0.9 | **+0.9** | −0.4 | **−0.4** |
| WORLD GP 2 *(redesigned)* | +2.5 | +2.3 | +2.3 | −2.2 | **−2.2** |
| GRAND FINAL *(redesigned)* | +3.0 | +2.3 | +2.2 | **+0.9** | **−1.8** |

So they are **measurements**, not fudge: on the seven unchanged fields and WORLD GP 1 they
reproduce to 0.1 % — *if* the first interval `--laps` prints is dropped. That interval is not
a flying lap (it runs from the start line a few ticks after the green; the stock car's is
~1.8 s slower than its next), although the tool's comment says "flying laps only"
(`field_sweep.py:178`). For three of the five redesigned events they are stale — measured on
the field before the redesign: STREET CUP 1's rivals are now 2.1 % slow (bias says 1.3),
PRO TROPHY 3's 2.5 % (0.9), and GRAND FINAL's stock car is 1.8 % *quicker* than estimated
where the table says 0.9 % slower (2.7 points). The fields still land where intended (2nd on
all twelve), so the staleness did not bite; but `field_estimate.py --design` with the committed
biases no longer prints two of the shipped redesigned fields (WORLD GP 1: a STEADY driver and a
tune-1 leader where it prints SPRINTER and tune 0; WORLD GP 2: an entirely different field),
and the record does not say they were hand-edited (it says so only for GRAND FINAL's leader).
And the tool's own estimate for the shipped STREET CUP 3 says "about 4" (three rivals quicker
than the stock car); measured, the leader is −1.1 % and the next two +0.4 and +1.3 % — the
record's "every rival but the leader at least 4 % slower a lap" does not hold on this kept field,
nor, narrowly, on the redesigned WORLD GP 2 (its CRUISER at +3.2 %).
Finding **A6-5**.

### 4.3 Request 3 — lanes and lines

*Derived invariant, from the owner's words:* (a) the rivals visibly use different parts of the
road — on a straight they are not nose to tail on one line, and through a bend they are not on
one line either; (b) the slower, less tuned cars swing wide through the bends and the faster
cars hold the inside — so the ordering is by the CAR's pace in that field, not a label; (c) a
car holding the inside is harder to pass there; (d) none of this costs the rivals the road (no
more grass, walls or rescues than before).

**How it was measured.** Every rival's position each tick of whole races (`e6_race.py`, the
sweep's driver as the player, `logs/race6_*.json`), projected onto the converter's centre line
— the path polyline from the path file the race loads, nothing the kernel computed — giving a
signed offset (+ right of travel); "straight" where the turn across the nearer waypoint is
≤ 2/256, "bend" where it is ≥ 10/256 (the suite's own thresholds), the bend offset signed so
+ = toward the inside (`an6_races.py`). Every event, all six circuits; the same on audit-5's
build for comparison.

**(a) Lanes and lines, per circuit** (mean offset; cars 1, 3, 5 should be left = −, 2, 4 right = +):

| circuit (event) | straights | bends: inside-line drivers | bends: wide-line drivers | audit-5's build, same event |
|---|---|---|---|---|
| SUNSET BAY (ROOKIE CUP 1) | −6.2, +5.8, −6.2, +6.7, −5.7 | BRAKER +10.2, STEADY +3.3 | NOVICE −5.1, LEARNER −4.2, TOURER −3.5 | **every rival +0.3 … +1.8 on the straights and +13.6 … +14.0 in the bends: one line** |
| PINE RIDGE (WORLD GP 2) | −3.4, +6.2, −4.3, +6.0, −4.8 | BRAKER +10.6, ACE +9.0, CHARGER +7.8, STEADY +4.5, CRUISER +3.9 | (none in this field) | — |
| SAKURA RING (ROOKIE CUP 3) | −7.4, +7.0, −7.2, +6.7, −7.3 | CHARGER +7.2, STEADY +6.1 | TOURER **+2.3**, NOVICE **+1.5**, LEARNER **+1.3** | every rival −0.2 … +1.9 on the straights, +11.4 … +11.6 in the bends: one line |
| NEON HARBOR (STREET CUP 1) | −5.2, +6.4, −5.3, +6.3, −5.0 | BRAKER +12.8, CHARGER +11.6, ACE +11.0, STEADY +10.6, CRUISER +9.7 | (none) | (round 2's field) every rival +0.3 … +1.2 on the straights, +19.5 … +21.1 in the bends |
| NEON HARBOR (PRO TROPHY 3) | −5.1, +6.1, −5.3, +5.9, −5.0 | ACE, CHARGER, BRAKER +11.2 each, STEADY +8.5 | LEARNER **+3.7** | — |
| RED MESA (WORLD GP 1) | −5.7, +5.6, −6.3, +5.4, −6.3 | BRAKER +8.3, ACE +7.9, CHARGER +6.1, STEADY +3.4 | NOVICE −4.4 | — |
| RED MESA (STREET CUP 2) | −6.0, +5.9, −6.4, +5.5, −6.4 | ACE +7.4, CHARGER +6.0, STEADY +4.6 | SPRINTER −2.2, TOURER −3.2 | — |
| GRAND CIRCUIT (STREET CUP 3) | −6.0, +5.6, −5.3, +6.0, −6.2 | BRAKER +10.2, STEADY +7.5 | TOURER **+2.6**, NOVICE **+1.2**, LEARNER **+1.0** | (the same field) every rival −0.0 … +1.0 on the straights, +14.9 … +18.6 in the bends |
| GRAND CIRCUIT (GRAND FINAL) | −6.2, +5.1, −5.9, +4.5, −6.0 | CHARGER +9.3, BRAKER +8.7, STEADY +6.4, CRUISER +5.9 | TOURER **+1.3** | (round 2's field) every rival −1.2 … +0.4 on the straights, +10.9 … +17.1 in the bends |

Read: **lanes ✓** — on every circuit each rival keeps to the side of the grid it started from
(±3.4 … ±7.4 on average), where audit-5's build ran all five on one line. **Lines ✓ on the open
circuits** (SUNSET BAY, RED MESA): the wide drivers are 2–5 texels outside the centre line and
the inside drivers 3–10 inside; the screenshots of a bend with the pack in it show it plainly
(`shots/sheet_shots0.png`, SUNSET BAY, against `sheet_shotso0.png`, the same moments on
audit-5's build: there the cars are bunched on the inside, here a car sits on the outside of the
right-hander while two run inside it). **On the tight circuits** (SAKURA RING, NEON HARBOR,
GRAND CIRCUIT) every "wide" driver is still *inside* the centre line (+1.0 … +3.7): the order
holds (inside drivers further in than wide ones, in every field), as the record says, but no car
takes a wide line there, and on NEON HARBOR the five inside-line drivers of STREET CUP 1 share
one strip (+9.7 … +12.8). The record's own table says the same (SAKURA wide +3.5 … +4.3, NEON
LEARNER +7.5); the implementer's report §4 says "wide drivers outside the centre line through
the bends on every circuit measured" — that is wrong (A6-2).

**(b) Are the SLOWER, LESS TUNED cars the wide ones?** The line belongs to the DRIVER
(`fgt_driver_tab` byte 2), and the fields were designed for pace with the drivers chosen by the
estimate; nothing ties the line to the car's place in its field. From the sweep's measured
flying laps (`an6_sweep.py`), each field in pace order with its drivers' lines, and the rank
correlation between pace and line (+1 = the quickest hold the inside, the slowest go wide):

| event | quickest → slowest (driver, line) | ρ |
|---|---|---|
| ROOKIE CUP 1 | STEADY +4, BRAKER +12, TOURER −7, LEARNER −12, NOVICE −10 | +0.8 |
| ROOKIE CUP 2 | BRAKER +12, STEADY +4, CRUISER +2, LEARNER −12, NOVICE −10 | +0.9 |
| ROOKIE CUP 3 | **NOVICE −10** (HALCYON, the leader), STEADY +4, TOURER −7, CHARGER +9, LEARNER −12 | +0.1 |
| STREET CUP 1 | ACE +12, STEADY +4, CHARGER +9, CRUISER +2, **BRAKER +12** (slowest) | +0.3 |
| STREET CUP 2 | CHARGER +9, ACE +12, STEADY +4, TOURER −7, SPRINTER −8 | +0.9 |
| STREET CUP 3 | **NOVICE −10** (MERIDIAN t1, the leader), STEADY +4, BRAKER +12, LEARNER −12, TOURER −7 | +0.1 |
| PRO TROPHY 1 | STEADY +4, TOURER −7, CRUISER +2, CHARGER +9, SPRINTER −8 | +0.3 |
| PRO TROPHY 2 | CRUISER +2, STEADY +4, ACE +12, LEARNER −12, **CHARGER +9** (slowest) | −0.2 |
| PRO TROPHY 3 | BRAKER +12, CHARGER +9, LEARNER −12, STEADY +4, **ACE +12** (slowest) | +0.3 |
| WORLD GP 1 | CHARGER +9, BRAKER +12, ACE +12, NOVICE −10, STEADY +4 | +0.6 |
| WORLD GP 2 | BRAKER +12, CRUISER +2, STEADY +4, ACE +12, **CHARGER +9** (slowest; no wide driver at all) | +0.1 |
| **GRAND FINAL** | STEADY +4, CRUISER +2 (the most tuned car, MERIDIAN t3), TOURER −7, CHARGER +9, **BRAKER +12** (the slowest and least tuned, NOVALUX t0) | **−0.6** |

The owner's ordering holds clearly in four fields (ROOKIE CUP 1 and 2, STREET CUP 2, WORLD GP 1).
In five the SLOWEST car holds an inside line (+9 … +12), and in two the quickest car (the
leader) runs wide; the GRAND FINAL — one of the two events the owner named — is ordered the
wrong way round. Finding **A6-1**.

**(c) Is an inside-holding rival harder to pass?** A controlled attempt (`e6_pass.py`,
`logs/pass_*.log`): ROOKIE CUP 1, the other four rivals parked, the target put on the line on
its own lane five waypoints before a bend at 80 % of its cap, the player (a HALCYON C, quicker)
40 texels behind it, driving the sweep's line with its aim held 14 texels (or the road's room) to
the inside or the outside for the whole attempt; three bends of SUNSET BAY:

| target | pass on the | bend 85 (right) | bend 111 (left) | bend 195 (right) |
|---|---|---|---|---|
| BRAKER, line +12 (this ROM) | inside | ahead after **9.0 s**, 15 contact ticks, 10 off-road | **4.0 s**, 4 contacts | **4.1 s**, 4 contacts |
| | outside | 3.6 s, 0 | 3.5 s, 0 | 5.3 s, 0 |
| LEARNER, line −12 (this ROM) | inside | **2.2 s**, 0 | **2.0 s**, 0 | **1.8 s**, 0 |
| | outside | 3.2 s, 0 | 5.4 s, 9 contacts | 3.5 s, 3 contacts |
| car 4 on audit-5's build (one shared line, +13.6 in bends) | inside | 5.4 s, 12 contacts | 4.9 s, 6 | 5.3 s, 6 |
| | outside | 3.6 s, 0 | 3.8 s, 0 | 5.4 s, 0 |

✓ — the inside-holder blocks an inside pass (2–4× longer, with contact) and must be taken round
the outside; the wide driver is passed up the inside in two seconds without a touch. (A
scripted pass, not a player's; how it feels needs the owner's hands.)

**(d) Does any rival now leave the road, hit walls or get rescued more than before?**
(`an6_races.py`, `an6_edge.py`, `an6_off.py`; "near a wall" = a barrier tile within 10 texels of
the car's centre, the same measure on both builds)

| circuit (event) | build | rivals off the road (max / mean) | near a wall (max / mean) | rescues | centre within 9 texels of the edge |
|---|---|---|---|---|---|
| SUNSET BAY (ROOKIE CUP 1) | this ROM | 0.00 / 0.00 % | 0 / 0 % | 0 | 0.6 % |
| | audit-5's | 0.00 / 0.00 % | 0 / 0 % | 0 | 8.2 % |
| SAKURA RING (ROOKIE CUP 3) | this ROM | 0.00 / 0.00 % | 0 / 0 % | 0 | 3.0 % |
| | audit-5's | 0.13 / 0.10 % | 0 / 0 % | 0 | 3.3 % |
| NEON HARBOR (STREET CUP 1) | this ROM | 0 / 0 % | **8.9 / 8.0 %** | 0 | 10.9 % |
| | audit-5's (round 2's field) | 0 / 0 % | **19.3 / 16.6 %** | 0 | 23.7 % |
| NEON HARBOR (PRO TROPHY 3) | this ROM | 0 / 0 % | 8.2 / 6.4 % | 0 | 8.8 % |
| GRAND CIRCUIT (STREET CUP 3, same field on both) | this ROM | 0.01 / 0.00 % | 0 / 0 % | 0 | 7.2 % |
| | audit-5's | **7.48** / 2.46 % | 2.75 / 0.55 % | 0 | 24.3 % |
| GRAND CIRCUIT (GRAND FINAL) | this ROM | **7.08** / 2.11 % (BRAKER) | 3.90 / 0.78 % | 0 | 9.5 % |
| | audit-5's (round 2's field) | **8.98** / 5.43 % | 5.26 / 2.53 % | 0 | 26.5 % |
| PINE RIDGE (WORLD GP 2) | this ROM | 2.30 / 0.80 % (CHARGER) | 0.16 / 0.03 % | 0 | 5.2 % |
| the other five events | this ROM | ≤ 0.05 % | 0 % | 0 | 0.2–3.5 % |

(Rescues are counted as a jump of more than 24 texels in one tick: none for any rival in any of
the twelve races on either build.) **No rival leaves the road, meets a wall or is rescued more
than before** — less, clearly, on NEON HARBOR (against a wall 6–9 % of the race instead of
15–19 %) and on GRAND CIRCUIT (the same STREET CUP 3 field: 0.0 % off the road instead of up to
7.5 %; the GRAND FINAL's rivals off the road 2.1 % of the race on average instead of 5.4 %). Two rivals still run wide off the road for a noticeable share: GRAND FINAL's BRAKER
(NOVALUX t0) 7.1 % of the race, every episode on the OUTSIDE of the bends at waypoints 116–119
and 168–171 (`an6_off.py`: 10 excursions), and WORLD GP 2's CHARGER 2.3 % (PINE RIDGE,
waypoints 161–164, outside). The implementer's "off the road 0.1–0.2 % of a race" holds for
the circuits it measured, not these (A6-2).

## 5. Frame cost

**The tree's probes, each under both regions** (run from the tree against `build/`, before any
plant; `logs/probe_{ntsc,pal}.log`, `logs/rescue_{ntsc,pal}.log`):

| probe | NTSC (of 262) | PAL (of 312) | record §5, round-3 row |
|---|---|---|---|
| `tests/fgt_region_probe.py` — busiest frame at the start, full grid | **229** (87.4 %) | **286** (91.7 %) | 229 / 286 ✓ |
| same — ten SELECT presses in the pack on two circuits, forty frames after each | **227** | **278** | 227 / 278 ✓ |
| `tools/fgt/rescue_load.py` — a car held on a barrier until rescued, five nudges | 196–198 | 222–247 | (not quoted for round 3; 201 / 242 on round 2) |
| the probe's other outputs | countdown 3.33 / 3.34 s; distance in 5 s 599.75 on both; heading turned in 2 s 20,400 on both; clock 7.0 s; no frame dropped; the shifter's ten presses `[1]*10` on both | | ✓ |

Every number in the round-3 row reproduces exactly.

**The dearest frames I could find.** The probes measure fixed moments (the start; forty frames
after a SELECT). I scanned whole stretches of races frame by frame instead (`e6_cost.py`: the
sweep's driver, `US_LOAD_V` read after every frame — the beam line when the frame's work ended —
and `US_FRAMES` checked to step by exactly one; per frame also the race ticks it ran and how many
rivals changed waypoint in it), the first 70 s of nine events on PAL and four on NTSC, whole
races for three, and the same scenarios on audit-5's build:

| scenario (PAL unless said) | this ROM: worst frame | dropped | audit-5's build `88834d84` |
|---|---|---|---|
| **WORLD GP 1** (RED MESA), whole race | 296 / 312 (94.9 %) and **one overrun**: a two-tick frame ~4.4 s after the green whose work ended 2 lines into the next VBlank (≈ 314 lines, 100.6 %) | **1** | 287 / 312, 0 dropped (round 2's field) |
| **STREET CUP 2** (RED MESA), whole race | **297 / 312 (95.2 %)**, a two-tick frame ~6.9 s after the green | 0 | **290**, 0 dropped (same field) |
| ROOKIE CUP 2 (PINE RIDGE), whole race | 291 (93.3 %) | 0 | 276, 0 dropped (same field) |
| STREET CUP 1 (NEON HARBOR), 70 s | 287 | 0 | 287 (round 2's field) |
| ROOKIE CUP 1, 70 s | 284 | 0 | 281 (same field) |
| PRO TROPHY 2, PRO TROPHY 3, WORLD GP 2, GRAND FINAL, 70 s each | 287, 282, 284, 281 | 0 | — |
| SELECT every ~40 frames from 1 s after the green, ROOKIE CUP 1 / 2, STREET CUP 1 | 262, 262, 271 | 0 | — |
| NTSC WORLD GP 1 / ROOKIE CUP 2 / ROOKIE CUP 1 / STREET CUP 1, 70 s | **236** (90.1 %), 229, 223, 220 | 0 | — |

The overrun reproduced exactly on a second run (`logs/cost9_pal_rerun.log`): frame 389 of the
scene, `US_FRAMES` unchanged, no race tick, `US_LOAD_V` = 227. A dropped frame on PAL is a
repeated picture — one, in a three-minute race, on one console; that frame runs no race tick
(frames 386–390 ran 1, 1, 2, 0, 1 ticks), so the race falls one frame behind real time there. In the comparisons with the same field on both builds, round 3's
PAL two-tick frames are 3–15 lines dearer (and one-tick frames 9–14: 227 against 213 on
STREET CUP 2), which is the per-tick work this round added (`fgtr_engine` on both ticks of a
two-tick frame, the line offsets in `fgtr_ai`, one `fgtr_line` a tick). The dearest frames are
two-tick frames with the pack together; how many rivals changed waypoint in the frame does
not decide it (the worst came with 0 or 1).

So: **the record's §5 numbers are right for what they measure, and wrong as a statement of the
round's budget.** The record still names "a full grid at point blank range on a PAL two-tick
frame" as the binding case (286 on this build); mid-race PAL frames on RED MESA are dearer, one
is over 95 %, and one overruns. Nothing in the suite measures a mid-race frame on PAL. Finding
**A6-3** (HIGH).

## 6. Width and memory discipline

Read: `git diff 88834d84 -- '*.asm' '*.inc' '*.toml'` (`--numstat`: fgt_race +411/−14, menu
+222/−108, forge_gt.inc +10/−3, main +4/−4, state.toml +5/−2). Each case was read against the
CPU's width at that instruction, not the annotation; `make width-check` is green (§2).

| site | class | verdict |
|---|---|---|
| `fgtr_line` (`fgt_race.asm:1237-1453`) | stack balance on every path | The early exit (`lane | line == 0`, the player after the flag) pushes nothing. The work path: `phx` [car]; `pha` [car, heading-before]; `plx` drops heading-before into X (X then reloaded with `lda 1,s / tax`); `pha` [car, offset]; … `pla` (offset), `plx` (car), `rts`. Every push and pull is a word: the routine never leaves A16/I16 except two straight-line `sep #$20 … rep #$20` windows for the multiplier ports, with no branch or push inside them. `lda 3,s` is read only while two words are stacked, `lda 1,s` the top one — both correct at each use. Balanced. |
| `fgtr_line` / `fgtr_lmul` / `fgtr_arm` new labels | branch targets at the wrong width | every new label and anonymous target carries `.a16 .i16`, and every path into them is A16/I16. |
| multiplier ports in `fgtr_line`, `fgtr_lmul` | 8-bit port writes of 16-bit DP words | each A8 `lda z:` takes the low byte on purpose: \|t\| ≤ 24, \|line·sign − lane\| ≤ 19, FGT_AI_CUT 19, \|u\| < 256 (the 1.0 case branches round the multiply), \|aim\| ≤ room + cut ≤ 21 + 28 = 49 (half widths 24..32 in all six paths: checked in the path data). All under 256. |
| `lda a:fgt_driver_tab + 2, y`; `lda f:fgt_paths_bin + 4 / + 6, x` | word reads of byte fields | each masked (`and #255`) or deliberately byte-swapped (`xba / and #$FF00` for the heading); the line byte is sign-extended by hand (`cmp #128 / ora #$FF00`). Driver records are now 4 bytes and the index is `asl / asl` (`fgt_race.asm:464-465`). |
| `fgtr_line` "after − before" turn | 16-bit subtract of two byte fields | the high byte of the A16 load is the advised-speed byte; `and #255` after the subtract keeps the low byte, which is the mod-256 difference regardless of the high bytes. Correct. |
| `fgtr_ai` call site (`fgt_race.asm:958-976`) | clobbers across the call | `fgtr_line` clobbers RC_T, RC_STEPX/Y, RC_MAG, RC_SGN, A, Y; `fgtr_ai` holds its target offset in RC_D0/RC_D1/RC_D2, which `fgtr_line`, `fgtr_wp_rec` and `fgtr_unit` never touch, reloads Y after, and gets X back (pulled). |
| `options_lr` (`menu.asm:2470-2498`) | 16-bit RMW of the 8-bit options byte | `and` / `ora` / `eor` of the word at `US_SAV + SV_OPT` with a bit < 256 and `sta` back: byte 52 is rewritten unchanged. As audit-5 found for `options_ok`. Harmless. |
| `name_detail` (`menu.asm:2181`) | stack across `fgtt_putc` | `phx / jsr / plx` and `phx / … / pla` (X pushed, pulled into A: both words) — balanced. |
| tick's HOME → DRIVERS (`menu.asm:300-312`) | stack across a call | `pha` (the target page) / `jsr ::fgsv_save` / … / `pla` — balanced, A16 both. |
| tick → `name_input` (`menu.asm:221-228`) | flags across `rep` | `cmp #MP_NAME` in A8, then `rep #$20`, then `bne`: REP changes only M, so Z survives. Correct. |
| new state: `CF_LANE … CF_LDY` | declared? | five fields added to the car `.enum`, `FGT_CAR_FIELDS = 33` asserted against `CF_LDY + 1`, and `cars = "u16[198]"` (33 × 6) in `state.toml`; `play.FIELDS` extended to match. `US_LINEB` declared in the race scene (`lineb = "u16"`), asserted below the low-RAM mirror. |
| reads before writes | `CAR_LANE / CAR_LINE` of the player; `CAR_LWP`; `US_LINEB`; `US_MREP` | `fgtr_arm` zeroes the whole cars block first (`fgt_race.asm:371-376`, sized by `US_CARS_SIZE`, so it grew with the block), then sets every car's `CAR_LWP = $FFFF` and the rivals' lanes and lines, then works out every rival's first line; the player's lane and line stay 0, so its post-flag `fgtr_line` takes the centre-line exit. `US_LINEB` is cleared at the top of every racing tick before any car reads it. `US_MREP`: 3.6. |
| `CAR_LWP` invalidation | cache correctness after a rescue or a lost-line seek | `CAR_LDX/LDY` are a pure function of (`CAR_WP`, lane, line, the track): nothing in them depends on where the car is. A rescue does not change `CAR_WP` (`fgtr_rescue_now` moves the car to waypoint RC_T's point but leaves `CAR_WP`), so the cached offset is still right for it; a lost-line seek changes `CAR_WP`, which misses the cache and recomputes. No invalidation is needed, and none is missing. |
| `US_LINEB` | can the one-a-tick budget starve a car? | priority is by car index (lower first), and a car only asks when its waypoint changed. A rival aims on alternate ticks (odd cars on odd ticks), so at most three ask on a tick (1, 3, 5 or 2, 4); a waypoint is 48 texels and the fastest car does 8 a tick, so a car asks at most once every third of its aim ticks. Car 5 can be passed over at most twice in a row (by 1 and 3), i.e. it waits at most 4 ticks with its previous offset. Never starved. |
| the PAL first tick | does physics still read the note? | `US_REV` (the note) is read only by `fgt_hud` (the rev bar) and `fgt_snd` (`grep`); `US_MPULL` and `US_GEAR` are written on every tick before `@note` (`fgt_race.asm:2604`) returns early on PAL's first tick. On the grid (phase 0) `fgtr_engine` jumps to `@chase` before the `@note` check, so the grid blip chases on both ticks of a two-tick frame — but that path was already called every tick before this round (`@grid`), so it is unchanged. |

No width, stack, bank, dirty-high-byte or read-before-write defect was found in the new 65816
code.

## 7. Test-surface check

For each test the implementer's §5 lists, and the ones changed: does it read the output it
names, against something the engine did not compute, across the state cycle its name claims?
(Read in the test source; whether each can fail is §8.)

| test | output read | independent of the engine? | state cycle | verdict |
|---|---|---|---|---|
| `test_initials_are_set_the_eras_way_up_down_letter_left_right_position` | the text layer (row 9 letters at columns 18/22/26, `^`/`v` on rows 8/10, a stray-chevron check), the block's initials, cartridge RAM through `believed()` | yes (screen cells; the save rule re-derived from the record) | both alphabet ends on the first and last letters, both row ends, held UP repeat, A moving on, B abandoning, START from the first letter, A on the last letter | ✓. Gaps: the battery is checked only as "not a believed career" before START (a torn or partial write that is not a valid career would pass); a key held in from DRIVERS is not tried (A6-4) |
| `test_rivals_keep_their_lanes_and_take_their_drivers_lines_through_bends` | every rival's position each tick against the converter's path (centre line, headings) and the track file's surfaces | yes | a 70 s race on SUNSET BAY with the sweep's driver | ✓ for SUNSET BAY. It is the only circuit tested, and SUNSET BAY is where the lines are cleanest; on NEON HARBOR, SAKURA RING and GRAND CIRCUIT the "wide" drivers are inside the centre line (§4.3) and this test would not notice a change there. "Harder to pass" has no test at all |
| `test_the_catch_up_only_slows_a_rival_far_ahead_and_never_brakes_it` | every rival's speed and CTL bits each tick, against a cap computed from the catalogue (the cap itself checked against VMAX × share) | yes | 60 s, player parked: every rival goes near → far | ✓ for "only slows far ahead" and "never brakes". "Nobody behind is ever sped up" (its docstring) is not exercised: with the player parked no rival is ever behind |
| `test_the_first_event_is_a_podium_for_its_own_stock_car` | `US_RES_PLACE` after a whole race (the game's own banked result) | the place is the game's; the driver is a script | a whole race | ✓ for what it names (ROOKIE CUP 1). Nothing tests a walkover, or any other event |
| `test_a_manual_race_is_tick_for_tick_the_same_on_either_console` | md5 of the whole cars block (PROG zeroed) + `US_MPULL` + `US_GEAR` at every common tick | yes (console against console) | two 15 s manual races, **no presses**: first gear only, so the limiter is exercised and labouring (MPULL 1–2) is never reached | partial: catches A5-1 (§8 F1) but not a defect confined to labouring or to a shift (my runs in 3.1 cover those) |
| `test_a_manual_box_labouring_on_open_grass_is_not_taken_for_a_stuck_car` | the gearbox state, the race's rescue event, position (moved > 20 texels) | yes | 4 s from rest in third on open grass | ✓; the converse (a labouring car against a barrier IS rescued) is not tested (my 3.2 table) |
| `test_holding_left_or_right_on_options_chooses_once` | the options byte in work RAM and cartridge RAM, the page's rows | yes | right/left held twice each on SPEED, right on GEARS | ✓ for "chooses once". The second half of the claim it backs — "a press that changes nothing saves nothing" — it cannot see: a redundant save writes identical bytes (§8 F6b) |
| `test_no_part_is_dominated_and_no_kind_reads_as_stages` | the generator's table | the ROM is built from that table; my ROM decode (3.7) agrees | — | ✓ |
| `test_a_cars_slot_always_holds_the_rom_frame_its_sprites_claim` (changed: 150 → 300 iterations) | as before | as before | ten seconds instead of five, because STREET CUP 1's new field shows fewer frames in five | ✓ — the change widens the run; nothing weakened |

**Requests and findings with no test that would fail if they regressed:**

- request 3, "make it harder for the player to pass": no test; and the lines on any circuit
  but SUNSET BAY;
- request 2: only ROOKIE CUP 1's podium is pinned — nothing pins the other eleven fields,
  a walkover, or the 4 % passing rule; `EVENT_BIAS` / `PLAYER_BIAS` are hand-entered numbers
  with no test or script that reproduces them (§4.2);
- A5-10's "a press that changes nothing writes nothing" (F6b);
- A5-1 under labouring or a shift (the region test holds first gear);
- A6-4 (a key held in from DRIVERS);
- audit-5's residuals the report names as not done: the squeal from the sound state, the cost
  of an excursion.

## 8. Falsification

Done LAST, after every probe, race and test that reads `build/` had finished (the one process
still running then was my comparison race on audit-5's build, which reads only its own copy in
scratch). `falsify6.py` → `logs/falsify.out`, per-plant `logs/falsify_F*.log`. For each plant:
the exact text was asserted to occur once, replaced, `touch game/forge_gt/main.asm && make
forge_gt` (the ROM's md5 checked to have MOVED), the named test run with `-k`, the file copied
back from a byte copy, `cmp`-ed, `git diff` on it checked empty, the ROM rebuilt and its md5
checked against `f4ef65de…` before the next plant. Every plant is one line except F1, which puts back
the three pre-remediation lines verbatim (no single line re-creates A5-1).

| # | test | plant (old → new) | re-creates | result | why it failed |
|---|---|---|---|---|---|
| F1 | `test_a_manual_race_is_tick_for_tick_the_same_on_either_console` | `fgt_race.asm` `fgtr_tick`: `jsr fgtr_engine` → audit-5's lines back verbatim (`lda z:US_SUB / and #FGT_SUB_FIRST / bne :+ / jsr fgtr_engine / :`) | A5-1 itself: the gearbox left to a PAL frame's second tick | **1 failed** | "limiter: the consoles' races differ from tick 318 on (653 of 750 ticks)" — the tick audit-5 found it starting at |
| F2 | `test_rivals_keep_their_lanes_and_take_their_drivers_lines_through_bends` | `fgtr_arm`: `sta a:CAR_LINE, x` → `stz a:CAR_LINE, x` | every driver on the same line through a bend (lanes kept) | **1 failed** | "car 4 (BRAKER) does not hold the inside: … BRAKER 3.5 …" — all five between +1.4 and +4.3 |
| F3 | `test_initials_are_set_the_eras_way…` | `name_input`: `and #JOY_UP` → `and #JOY_DOWN` | up and down swapped | **1 failed** | "down from A is Z" (`BAA` ≠ `ZAA`) |
| F3b | same | `name_input @moved`: `jsr menu_sfx` → `jsr ::fgsv_save` | the half-made career written to the battery when the mark moves | **1 failed** | "the driver was saved before START" |
| F4 | `test_the_catch_up_only_slows_a_rival_far_ahead_and_never_brakes_it` | `fgtr_ai`: `sbc z:RC_D1` → `sbc z:RC_T` (brake against the EASED pace) | A5-4: the easing brakes a rival on a straight | **1 failed** | "rival 5 braked on a straight (far)" |
| F5 | `test_a_manual_box_labouring_on_open_grass_is_not_taken_for_a_stuck_car` | `fgtr_rescue`: the exemption's `beq @slow` → `bra @slow` | A5-2: a labouring box counted by the speed rule | **1 failed** | "a car labouring on open grass was rescued" |
| F6 | `test_holding_left_or_right_on_options_chooses_once` | `mp_lr`: OPTIONS' `options_lr` → `options_ok` | A5-10: left/right toggle instead of choosing | **1 failed** | "a second of right held left the option 0" |
| F6b | same | `options_lr @same`: `jmp menu_sfx` → `jmp ::fgsv_save` | a refused press WRITES the battery (the other half of A5-10's claim) | **1 passed** — the test cannot see it (A6-7) | (a save of an unchanged career writes identical bytes; the test compares contents) |
| F7 | `test_the_first_event_is_a_podium_for_its_own_stock_car` | `gen_game_data.py` ROOKIE CUP 1's rivals → five tuned SPARRA / HALCYON with quick drivers | the first event out of a stock car's reach | **1 failed** | "the first event in its stock car: … place 6" |
| F8 | `test_no_part_is_dominated_and_no_kind_reads_as_stages` | `gen_game_data.py` SPORT ECU 900 → 1,100 | A5-7: a part dominated again | **1 failed** | "SPORT ECU (1100 …) is dominated by LIGHT SEATS (1000 …)" |

Nine of the ten plants turned their test red, each for the reason the test exists; F6b stayed
green as expected and shows the gap in A6-7. At the end (`falsify.out`): `git status --short`
shows only `?? docs/audit/forge_gt-audit-6.md` and `?? docs/fgt/dx_paper_cuts_audit6.md`;
`git diff --stat` is empty; `build/forge_gt.sfc` is `f4ef65de9d3ccbedd1a1b49041290cf2`.

## 9. Claims check

Every number and statement the design record gained or changed this round
(`git diff 88834d84 -- docs/fgt/design.md`), and the implementer's report's measured claims.
**V** verified, **NV** not verified (and why), **W** wrong.

| where | claim | how checked | |
|---|---|---|---|
| §1.2 | a rival aims two waypoints ahead, beside the centre line at its own line | code (`fgtr_ai`, `fgtr_line`); 4.3 | V |
| §1.2 table | the nine drivers' line column (12 in, 9 in, 4 in, 7 wide, 10 wide, 12 in, 8 wide, 2 in, 12 wide) | ROM `fgt_driver_tab` byte 2 (`logs/e6_decode.log`) | V |
| §1.2 Lines | the racing line is the centre line; road 48 wide, a car about 18 | path data: half widths 24–32 (48–64 wide); `FGT_CAR_RADIUS` 9 | V |
| §1.2 Lines | lane 7 texels to the side of the grid it started from, cars 1, 3, 5 left, 2, 4 right | code; measured straights ±3.4 … ±7.4 with the right signs in all twelve races (4.3) | V |
| §1.2 Lines | blending lane → line as the turn grows to 16/256 | code | V |
| §1.2 Lines | "Where it drives is kept 11 texels inside the road's edge" | the AIM's offset is clamped there (code); where the car DRIVES is not: on NEON HARBOR and GRAND CIRCUIT the rivals' centres are within 11 texels of the edge 12–15 % of the time and within 9 (the car's body over it) 7–11 % (`an6_edge.py`) | **W** (as worded) |
| §1.2 Lines | the aim moved out by 96²/2R = 1.18 texels per 256th of turn, counted to 24 | arithmetic (48·2π/256 = 1.178; `FGT_AI_CUT` 19/16 = 1.1875); code | V |
| §1.2 Lines | before the correction every rival drove 8 to 25 texels inside the centre line in bends | audit-5's build: all five +13.6 … +14.0 on SUNSET BAY, +11.4 … +11.6 on SAKURA RING (p10/p90 −2 … +22) | V |
| §1.2 Lines | …and on NEON HARBOR spent 2–5 % of the race off the road | audit-5's build (round 2's STREET CUP 1): 0.0 % off the road, but against a wall 15–19 % of the race. The 2–5 % was an intermediate build (lanes without the correction), not in the tree | NV |
| §1.2 Lines | worked out once a waypoint, cached; at most one car a tick; the first line at setup | code; §6 | V |
| §1.2 | tried and taken out: rivals passing one another; PAL start then 297/312 | history; not in the tree | NV |
| §1.2 measured table | SUNSET BAY: straights 5.8–6.8; BRAKER +11.0, STEADY +4.4; wide −2.4 … −4.1; off 0.1–0.2 % | mine (polyline, not nearest waypoint): 5.7–6.7; +10.2, +3.3; −3.5 … −5.1; 0.0 % | V (within the method) |
| | SAKURA RING: 6.9–7.5; CHARGER +9.3, STEADY +8.1; wide +3.5 … +4.3 | 6.7–7.4; +7.2, +6.1; +1.3 … +2.3 | V (within the method; the "wide" drivers are inside) |
| | NEON HARBOR (STREET CUP 1): 5.4–6.5; ACE +15.3, BRAKER +15.4, CHARGER +12.2; LEARNER +7.5 | 5.0–6.4; +11.0, +12.8, +11.6 — **the shipped STREET CUP 1 has no LEARNER**: the row was measured on the field before its redesign. PRO TROPHY 3's LEARNER: +3.7 | V (the row predates the field) |
| §1.2 | the hairpins pull everyone inward, but the order holds: the quick drivers always inside the slow ones | inside-LINE drivers are further in than wide-line drivers in every field (4.3 a) | V for drivers; but see A6-1: not for the quick CARS |
| §1.2 | counting the cut to 32 moved the tight circuits 1–3 texels, the widest driver on the grass 0.9 % | not reproduced (needs another build) | NV |
| §1.2 The field, round 3 | STREET CUP 1 went from a stock-car win to third with the lines, WORLD GP 2 the other way | intermediate builds, not in the tree | NV |
| §1.2 | with the cut correction the estimate holds within about 1 % for the rivals on most events (`EVENT_BIAS`) | the biases are 0.1 … 3.0 %; they reproduce to 0.1 % from `--laps` with the first interval dropped, except STREET CUP 1, PRO TROPHY 3, GRAND FINAL (stale: 4.2) | V (with that caveat) |
| §1.2 | the stock car 5 % quicker than estimated on NEON HARBOR | −4.9 % (STREET CUP 1), −4.6 % (PRO TROPHY 3) | V |
| §1.2 | the inside-line drivers 7–10 % slower than estimated on GRAND CIRCUIT | GRAND FINAL's BRAKER +9.8 %, but its CHARGER +3.3 %, STREET CUP 3's BRAKER +1.7 % | partly (one driver, the one that runs off the road) |
| §1.2 | the passing rule is now 4 % (targets +4.5, +6.5, +8.5, +11); WORLD GP 1 at most 92 % of the stock car's top speed | code (`TARGETS`, `CLOSEST`, `PASSABLE_BY_EVENT`); WORLD GP 1's non-leaders at 88.3–92.2 % in the ROM (the share byte 236/256 rounds 0.92 up) | V as a rule; the kept STREET CUP 3 field breaks it (4.2) |
| §1.2 | GRAND FINAL's designed leader (an ACE) 7 % slower than estimated; a STEADY leader chosen by hand | ROM: AEGIR t2 STEADY on pole; measured +0.4 % on the stock car | V |
| §1.2 | redesigned: STREET CUP 1, PRO TROPHY 3, WORLD GP 1, WORLD GP 2, GRAND FINAL; the other seven keep their fields | `git diff 88834d84 -- tools/fgt/gen_game_data.py` | V |
| §3 | NEW DRIVER: the row, gold letter between chevrons, up/down turn (held repeats), left/right move, A on (last finishes), START from any, nothing written until then, B leaves the slot empty | 4.1 | V |
| §4 | the gearbox runs in both ticks; `test_a_manual_race_is_tick_for_tick…` holds it | 3.1; the test holds the limiter case, not labouring or a shift (§7) | V (the test's reach overstated) |
| §5 round-3 row | start NTSC 229/262, PAL 286/312; the probe's SELECT presses 227 / 278; none dropped | 5: exactly | V |
| §5 prose | the binding case is a full grid at point blank on a PAL two-tick frame | mid-race PAL frames on RED MESA are dearer (297) and one overruns (5) | **W** (A6-3) |
| §5 sweep row | round 3: 2nd on all twelve, at most 6 % off the road; the estimate vs laps as above | my sweep: exactly (4.2) | V |
| §5 sweep row | "nine in one sweep; STREET CUP 1, PRO TROPHY 3 and GRAND FINAL … raced again on the final build" | all twelve on the final build here | V |
| §6 table | 31, 26, 22, 20, 6, 9, 12 (+170) | §2 | V |
| §8 | a skilled player will win some events without parts, which the design accepts | `late` wins STREET CUP 1 by 4.3 s and PRO TROPHY 3 by 5.0 s; is 2nd in ROOKIE CUP 1 and GRAND FINAL | V |
| §8 | round 2's "the catch-up is the likely reason" was wrong for GRAND FINAL | audit-5 | V |
| impl. §4 | lines: "inside drivers inside, wide drivers outside the centre line through the bends on every circuit measured" | the record's own table and mine: the wide drivers are INSIDE the centre line on SAKURA RING, NEON HARBOR, GRAND CIRCUIT | **W** (A6-2) |
| impl. §4 | rivals off the road 0.1–0.2 % of a race | GRAND FINAL: BRAKER 7.1 %, CHARGER 1.6 %, STEADY 1.3 %; WORLD GP 2: CHARGER 2.3 % (4.3 d) | **W** (A6-2) |
| impl. §4 | frame cost (region probe) and "none dropped" | the probe: exactly; a race: one frame dropped on PAL (5) | V for the probe; W as the round's frame cost (A6-3) |
| impl. §3 | A5-1 … A5-11 actions | §3 | as the table there |

## 10. New findings

Severities per the brief (HIGH = wrong behaviour a player would hit, a false claim, or a test
that cannot fail; MEDIUM = real but contained; LOW = polish).

| # | sev. | finding | evidence | action |
|---|---|---|---|---|
| A6-1 | MEDIUM | **The lines follow the driver, not the car's pace — "slower, less tuned cars wide, faster cars inside" holds in four fields of twelve.** In five fields the slowest car holds an inside line (+9 … +12), in two the leader runs wide, and the GRAND FINAL — named by the owner — is ordered backwards (its slowest, least-tuned car, NOVALUX t0 BRAKER, holds +12; its most-tuned, MERIDIAN t3, +2; ρ = −0.6). Lanes, and the inside-vs-wide separation on open circuits, are as asked | 4.3 (b): the sweep's measured flying laps per field against the ROM's driver lines | **fix** in the field data (choose drivers so the line order follows the field's pace order, or give each field's slots their lines by pace) — no kernel change needed |
| A6-2 | HIGH (a false claim) | **The implementer's report §4 misstates the lines' measurements.** "Inside drivers inside, wide drivers outside the centre line through the bends on every circuit measured" — the record's own table (SAKURA RING wide +3.5 … +4.3, NEON HARBOR LEARNER +7.5) and my twelve races (wide drivers +1.0 … +3.7 on SAKURA RING, NEON HARBOR, GRAND CIRCUIT) show them inside on the tight circuits. "Off the road 0.1–0.2 % of a race" — GRAND FINAL's BRAKER 7.1 %, WORLD GP 2's CHARGER 2.3 %. (The record's prose is accurate: "the hairpins still pull everyone inward". It is the report that over-claims.) | 4.3 (a), (d) | **fix** the report (and the record's "where it drives is kept 11 texels inside the road's edge", which describes the aim, not where the car drives: §9) |
| A6-3 | HIGH | **A PAL frame overruns in a normal race, and round 3 made the dearest frames dearer.** WORLD GP 1 on PAL, the sweep's driver: one two-tick frame ~4.4 s after the green ends 2 lines into the next VBlank (≈ 314 of 312 lines) — a dropped frame, reproduced exactly. STREET CUP 2 on PAL: 297/312 (95.2 %). On the same fields audit-5's build peaks at 290 and 276 where this one reaches 297 and 291. The record's §5 still names the PAL start (286) as the binding case and the report says none dropped; no test measures a mid-race PAL frame | 5; `logs/costfull_pal_9.log`, `cost9_pal_rerun.log`, `costfull*_pal_{1,4}.log` | **fix**: find the cost (the profiling build's stamps on that frame), take it back under 95 %, and add a mid-race PAL scan to the region test |
| A6-4 | LOW | **NEW DRIVER takes a key held in from DRIVERS as a press**: holding DOWN (or UP) while pressing A on DRIVERS turns the first letter on the page's first live frame and keeps repeating; and a frame on which a held letter repeats drops any LEFT/RIGHT/A/START/B pressed on it (1 of 16 phases tried) | 4.1 | fix (start the repeat counter "held" on page entry so a held key must be released first; check the other keys before returning on a turn) |
| A6-5 | MEDIUM | **The fields' design is not reproducible from the tree, and the stated passing rule does not hold on all fields.** `EVENT_BIAS` / `PLAYER_BIAS` are hand-entered; they reproduce to 0.1 % only if `--laps`' first interval (a standing lap the tool calls "flying") is dropped; for STREET CUP 1, PRO TROPHY 3 and GRAND FINAL they predate the redesign (GRAND FINAL's player bias +0.9 against −1.8 measured); `--design` does not print the shipped WORLD GP 1 and 2 fields and the record does not say they were edited; STREET CUP 3 (kept) has two rivals within 1.3 % of the stock car (estimate: "about 4"), WORLD GP 2's CRUISER is at +3.2 % — against the record's "every rival but the leader at least 4 % slower a lap" | 4.2 | fix (a script that computes the biases from `--laps`; label the first interval; re-measure the three; record which fields were hand-edited and why; re-check STREET CUP 3) — or accept with a line in the record |
| A6-6 | LOW | GRAND FINAL's BRAKER (NOVALUX t0, line +12) runs off the road on the outside of two bends ten times in the race (7.1 % of it), and WORLD GP 2's CHARGER 2.3 %. Not a regression — round 2's GRAND FINAL rivals were off the road up to 9.0 % (mean 5.4 %), its STREET CUP 3 BRAKER 7.5 %, and that field is now clean — but a quick, brave rival visibly ploughing onto the grass in the final is the opposite of "holds the inside" | 4.3 (d), `an6_off.py` | defer (look at the advised speed on an inside line at those bends; or give that slot another driver, which A6-1 may do anyway) |
| A6-7 | LOW | Two of this round's tests are narrower than what they are cited for: the manual identity test holds first gear (the limiter only — no labouring, no shift; A5-1's defect in those paths would pass it), and the OPTIONS test cannot see "a press that changes nothing writes nothing" (F6b: a plant that saves on every refused press leaves it green) | §7, §8 | fix (add a press schedule — my `e6_region.py` method — and a cartridge-RAM sentinel) |

## 11. Aggregate verdict

**Remediation of audit-5 (audit-2): REMEDIATION VERIFIED.** All eleven findings: A5-1, A5-2,
A5-4, A5-5, A5-6, A5-7, A5-8, A5-10, A5-11 verified on the emulator against audit-5's own
experiments (and, for A5-1, with presses and a positive control on audit-5's build); A5-3 and
A5-9 accepted as stated (the owner's play-test; the parts not done are named in the report). No
remediation introduced a regression in the behaviour it touched. The frame-cost rise (A6-3) comes
from the round's added per-tick work — the gearbox on both ticks of a PAL frame and the rivals'
lines together; I did not separate the two — and is filed as new.

**The three requests (audit-1): PARTIAL.**

| request | verdict |
|---|---|
| 1 — the initials screen | **VERIFIED** (polish: A6-4) |
| 2 — STREET CUP 1 and GRAND FINAL rebalanced | **VERIFIED** for what a player meets (2nd on all twelve for the careful driver, no walkover, the first race friendly); the design method behind it is partly irreproducible (A6-5) |
| 3 — lanes and lines | **PARTIAL**: lanes, the inside-vs-wide separation on open circuits, "harder to pass" and the rivals' road use are as asked; the ordering the owner asked for — slower, less tuned cars wide, faster cars inside — holds in four fields of twelve and is reversed in the GRAND FINAL (A6-1); on the tight circuits no car takes a wide line |

**Overall: PARTIAL.** The suite is green (296/296), every gate is green, the save, the options
and the PAL identity are sound, and the round's tests each went red on their own fault (§8)
— two of them narrower than cited (A6-7). Two HIGH: a PAL frame overruns in WORLD GP 1 and the
dearest frames rose above the record's binding case (A6-3); the implementer's report misstates
the lines' measurements (A6-2). Two MEDIUM: the lines are not ordered by pace (A6-1), and the
field design is not reproducible from the tree (A6-5). Three LOW (A6-4, A6-6, A6-7). Feel, sound
and a person's racing are not judged here: every driver is a script and I cannot hear the game.
