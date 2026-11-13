# SUPERFORGE GT — audit-8: validation of the remediation of audit-7 (audit-2)

Independent validation, by observation on the emulator, of the remediation of audit-7's findings
A7-1 (HIGH), A7-6 (MEDIUM) and A7-2 (MEDIUM) (`docs/audit/forge_gt-audit-7.md`; the implementer's
account in `docs/audit/forge_gt-remediation-7.md`). I did not write audit-7 and did not do the
remediation. No code was changed and nothing was remediated. A7-3, A7-4 (except text the
remediation rewrote) and A7-5 were deferred by the owner and are not re-audited; I report only
regressions in them. *(Written section by section as the evidence came in.)*

## 1. What was audited

| | |
|---|---|
| tree | `~/SuperForge/.claude/worktrees/showcase-build`, branch `claude/forge-gt`, HEAD **`3a4cbf13`** ("docs(fgt): audit-7 report and its paper cuts"); `git status --short` empty when I began |
| since audit-7's build (`6b0a2778`) | `25b32754` GRAND CIRCUIT surface patch (data; not the remediation, but in the tree); `66c49784` A7-1; `b7a87c35` A7-6 / A7-2; `a0418370` the record; `3a4cbf13` audit-7's report. Code (`git diff 6b0a2778 --numstat`): `fgt_snd.asm` +3, `forge_gt.inc` +8, `race.asm` +6; tools `field_sweep.py` +89, `frame_scan.py` +67/−20, `field_estimate.py` +41/−28, `gen_game_data.py` +9/−9 (six fields), `tracks_convert.py` +38/−1, `art/fgt/tracks/surface_patches.py` (new); tests `fgt_region_probe.py` +20, `test_forge_gt_region.py` +26, `test_forge_gt_race_rules.py` +63/−10, `test_fgt_tracks.py` +13/−1 |
| ROM | `build/forge_gt.sfc`, 4,194,304 B, md5 **`78e5c8267e868c52cac3933eb4ea43ac`** (the brief's and the remediation's "final") |
| comparison ROMs (read only) | audit-7's frozen build of `6b0a2778` (`…/scratchpad/audit7/frozen/`, md5 `e7711d21…`); the remediation's frozen "before" (`…/scratchpad/rem7/base/`, md5 `943f37a4…`, claimed to be `25b32754`'s build — I checked it is `e7711d21` plus data only: 542 bytes differ, all in GRAND CIRCUIT's tile / map / surface data and the header checksum; the code is byte-identical) |
| date | 2026-11-13 |
| emulator | Mesen2 lockstep core through `tests/fgt_drive.py` (`Session`) and `tools/fgt/play.py` (`Career`); every process with its own `SF_MESEN_HOME`; my experiments read a frozen copy of the final build (`audit8/frozen/`: ROM, `build/assets/fgt`, `build/fgt/*.inc`, symbol map; md5 `78e5c826…`) |
| not done | real hardware; listening (I cannot hear the game); playing by hand — every "driver" below is a script and I say which |

Commands (from the worktree, with the brief's `PATH`; scripts in
`/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit8/`, each
process with its own `SF_MESEN_HOME` via `run_py.sh` / `q.sh`; outputs in `logs/`):

```
python3 -m pytest tests/<module> -q -p no:cacheprovider --junitxml=…   # 12 modules, one per process (run_all_tests.sh)
make width-check tick-check time-check cleanroom map-check register rail-registered ; make microzero racer ; md5sum …
python3 tools/fgt/field_sweep.py <events> --frozen <copy> --laps | --parked 2 | --parked 3     # NTSC and PAL
python3 tools/fgt/field_estimate.py --calibrate <sweep logs> <parked logs>                     # on the "before" build
e8_race.py EVENT ref|late|late3|brake|noline [--laps N] [--force2] [--home]   # whole races, every frame, both consoles,
                                    # on through the run home, the menu's RESULTS and CONTINUE (post8.py, an8.py)
e6_region.py / e9_region_ticks.py (+ comparers)                         # PAL / NTSC identity, audit-6/7's method
falsify8.py                                                             # §6, last and alone
```

## 2. Test re-run and gates

One module per process (`python3 -m pytest tests/<module> -q -p no:cacheprovider`, `--junitxml`
beside it), the six emulator modules side by side, each with its own `SF_MESEN_HOME`
(`run_all_tests.sh` → `logs/<module>_run1.log` / `.xml`). My whole races, sweeps and region pairs ran
beside the suite (load 10–22 on 8 cores), so the durations are not the modules' own. The ROM was
`78e5c826…` before the run and after it (`logs/md5_before_tests.txt`, `md5_after_tests.txt`).
Summary lines, verbatim:

| module | collected (JUnit tests / failures / errors / skipped) | summary line | exit |
|---|---|---|---|
| `test_forge_gt_frontend.py` | 31 / 0 / 0 / 0 | `======================== 31 passed in 297.95s (0:04:57) ========================` | 0 |
| `test_forge_gt_race_view.py` | 26 / 0 / 0 / 0 | `======================== 26 passed in 846.25s (0:14:06) ========================` | 0 |
| `test_forge_gt_tuning.py` | 22 / 0 / 0 / 0 | `======================== 22 passed in 827.71s (0:13:47) ========================` | 0 |
| `test_forge_gt_race_rules.py` | 21 / 0 / 0 / 0 | `======================= 21 passed in 2048.18s (0:34:08) ========================` | 0 |
| `test_forge_gt_audio.py` | 6 / 0 / 0 / 0 | `======================== 6 passed in 201.72s (0:03:21) =========================` | 0 |
| `test_forge_gt_region.py` | 11 / 0 / 0 / 0 | `======================= 11 passed in 1058.03s (0:17:38) ========================` | 0 |
| `test_fgt_tools.py` | 12 / 0 / 0 / 0 | `============================== 12 passed in 3.26s ==============================` | 0 |
| `test_fgt_cars_convert.py` | 16 / 0 / 0 / 0 | `============================== 16 passed in 7.99s ==============================` | 0 |
| `test_fgt_sky_convert.py` | 30 / 0 / 0 / 0 | `============================== 30 passed in 8.62s ==============================` | 0 |
| `test_fgt_ui_convert.py` | 20 / 0 / 0 / 0 | `============================== 20 passed in 5.43s ==============================` | 0 |
| `test_fgt_show_convert.py` | 60 / 0 / 0 / 0 | `============================= 60 passed in 17.01s ==============================` | 0 |
| `test_fgt_tracks.py` | 44 / 0 / 0 / 0 | `============================= 44 passed in 47.05s ==============================` | 0 |

**299 collected, 299 passed, no failure, no skip** — the remediation's count (race rules 21 and
region 11, one more each than audit-7's run).

Gates (`logs/gate_*.log`), run after the suite:

| command | result line | exit |
|---|---|---|
| `make width-check` | `width_lint: 0 finding(s) across 287 file(s)` (6 cross-file widths unprovable, a note) | 0 |
| `make tick-check` | `tick_lint: 0 NEW finding(s) across 912 file(s); 352 held by the baseline` | 0 |
| `make time-check` | `no_wallclock: 0 NEW finding(s) across 335 file(s); 0 grandfathered by the baseline` | 0 |
| `make cleanroom` | `cleanroom: clean (name tripwire only — NOT a completeness guarantee)` | 0 |
| `make map-check` | `map_lint: 0 NEW finding(s) across 335 file(s); 1570 accessor call site(s) examined, 0 baselined` | 0 |
| `make register` | `register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction` | 0 |
| `make rail-registered` | `rail-registered OK: 43 rail(s) under game/ present at all 10 sites …` | 0 |
| `make microzero racer` → `md5sum` | `008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26` — the brief's two; `build/forge_gt.sfc` still `78e5c826…` | 0 |

## 3. Audit-7's findings in scope: validation

### 3.0 Verdict table

| # | sev. (audit-7) | the remediation | verdict | evidence |
|---|---|---|---|---|
| A7-1 | HIGH | the flag shrinks TAD's slice to 64 bytes; race exit restores 512; `frame_scan` past the flag; new region test | **REMEDIATION VERIFIED** — audit-7's overrun reproduces on its build and is gone on this one (the same frame: 258 of 312); nothing after the flag over 82.7 % PAL / 69.5 % NTSC in the run home in 42 races; the menu's loads unchanged; the slice restored on the only exit path; the new test fails with the old timing. The sting is keyed 3–4 frames later (not heard) | 3.1, 6 |
| A7-6 | MEDIUM | `--parked`; recalibrated corrections; four leaders slowed | **REMEDIATION VERIFIED** — leaders 2.2–2.5 s up at the flag (1.5–2.6 % a lap), stock car 2nd on all twelve, no walkover, `late` wins STREET CUP 1 and PRO TROPHY 3; the parked measurement sound; the corrections reproduce exactly from my logs (with the old catalogue). Residual (the remediation's own): no scripted driver wins on GRAND CIRCUIT | 3.2 |
| A7-2 | MEDIUM | fields regridded by measured pace; new grid-order test | **REMEDIATION VERIFIED** — every grid in pace order, parked, NTSC and PAL, and in races for every car with a flying lap; lanes follow; the test reads emulator lap times and fails on a grid fault. PRO TROPHY 3's pair is equal in pace (its order is the lines', §6 F3) | 3.3, 4.3, 6 |

### 3.1 A7-1 (HIGH) — a PAL frame overran after the flag (the podium sting's load)

*Claim (remediation §A7-1):* at the flag `fgsn_tick` sets the loader's slice to 64 bytes
(`FGT_STING_SLICE`), race `exit` restores 512 (`FGT_SONG_SLICE`); the sting loads over five frames at
~20 lines each and starts ~4 frames later; `frame_scan.py` scans past the flag;
`test_the_run_home_after_the_flag_fits_too` guards it.

**My scanner** (`e8_race.py`, built on audit-7's `e7_race.py`): every emulated frame from the race's
entry, through the flag, the run home, the scene's fade-out and switch, the menu's RESULTS page (its
song's load), A on CONTINUE and 700 frames of the EVENTS page (the garage song's load, on screen).
Before every frame `US_LOAD_V` gets the sentinel `$FFFF`; after it I read whether the main loop
overwrote it (a loop that runs past the park point is caught even if its later stamp reads cheap),
the cost in lines, whether `US_FRAMES` stepped, the race ticks in the frame, and from the flag on TAD's
state (`$1F02`), its slice (`$1F03`, `bytesToTransferPerFrame`), bytes left (`$1F09`), `US_SONG_NEXT`,
`US_MLEV`, and the S-DSP (every voice's ENVX, KON). `post8.py` splits the frames into the run home
("race.run", scene manager idle), the fade-out ("race.leave"), the menu from its switch ("menu") and
the EVENTS page after A ("events"). Logs: `logs/race8_*.json`, summary `logs/post8_all.txt`.

**Positive control — audit-7's overrun reproduces on audit-7's build** (`e7711d21`, STREET CUP 2, PAL,
`noline`, `old_pal_4_noline`): flag + 9 the loader waits (`$7C`), flag + 10 it is ready (276 bytes),
flag + 11 a two-tick frame sends all 276 and **does not finish** (sentinel untouched), flag + 12
`US_FRAMES` did not step (a dropped frame). **The same race on the final ROM** (`pal_4_noline`): the
slice is 64 from the frame after the flag; the 276 bytes go 276 → 212 → 148 → 84 → 20 → 0 over flag +
11 … + 15; flag + 11, the same two-tick frame, costs **258 of 312** (the two-tick frames either side
without a load: 242), none unfinished, none dropped.

**Whole races, every event, both consoles, final ROM** (the sweep's driver; worst frame of each
segment; "load" = the five sting frames):

| event | NTSC: run home (load frames) | PAL: run home (load frames) | PAL, every frame after the flag two ticks |
|---|---|---|---|
| ROOKIE CUP 1 | 171 (134–171) | 227 (132–227) | 233 |
| ROOKIE CUP 2 | 167 | 224 | — |
| ROOKIE CUP 3 | 168 (one lap: 182) | 217 | one lap: **240** (`frame_scan --laps 1 --two-ticks-home`) |
| STREET CUP 1 | 172 | 230 | — |
| STREET CUP 2 | 166 | 227 | 227 |
| STREET CUP 3 | 156 | 214 | — |
| PRO TROPHY 1 | 170 | 233 | — |
| PRO TROPHY 2 | 175 | 237 | one lap: **261** |
| PRO TROPHY 3 | 174 | 234 | — |
| WORLD GP 1 | 163 | 231 | 235 |
| WORLD GP 2 | 174 | 235 | — |
| GRAND FINAL | 162 | 222 | — |
| *PAL, other drivers* | | `noline`: STREET CUP 2 **258**, PRO TROPHY 3 253, STREET CUP 1 230, WORLD GP 2 235, GRAND FINAL 223, WORLD GP 1 233, STREET CUP 3 214; `late`: 203–229 | |

Every frame after the flag, in 42 scanned races on the final ROM (13 NTSC, 29 PAL, three of them forced two-tick):
the loop finished in the frame and `US_FRAMES` stepped — **none dropped, none unfinished, the dearest
258 of 312 (82.7 %) PAL and 182 of 262 (69.5 %) NTSC**. The remediation's numbers reproduce exactly
where we both measured (ROOKIE CUP 1 171 / 227 / 233, STREET CUP 2 166 / 227 / 227, WORLD GP 1
163 / 231 / 235, the eight whole-race rows of its table, ROOKIE CUP 3 one lap 182 NTSC / 240 PAL). Its
"before" numbers reproduce on its frozen "before" build (`frame_scan.py --laps 1 --two-ticks-home`,
`logs/fsb_*.log`): ROOKIE CUP 3 **307 of 312**, PRO TROPHY 2 **one frame dropped**; the same two on the
final ROM: 240 and 261, none dropped. The record's "after the flag … 227–240 of 312" is the range of
the races it measured; PRO TROPHY 2 cut to one lap (261) and the `noline` driver (258) go above it.

**The rest of the way home — scene change, menu, the next song.**

| segment | final ROM, NTSC / PAL | audit-7's build (`e7711d21`), the same race | |
|---|---|---|---|
| fade-out of the race ("race.leave", 17 frames) | ≤ 163 / ≤ 220 | 132 / 132–214 | one frame per switch does not finish — the switch itself (forced blank, NMI masked; nothing on screen), as on the old build |
| the menu's first frames: RESULTS, its song (630 bytes) loaded **at 512 a frame** — slice restored | load frame **229–235 of 262** (89.7 % at worst, WORLD GP 2), 178–186 of 312 | 232 / 182–183 (ROOKIE CUP 1, STREET CUP 2) | the dearest frame on the way home on NTSC; it is the old frame, unchanged (the slice was 512 there before too); 14 lines under the 95 % bar |
| A on CONTINUE: the garage song (2,375 bytes) at 512 a frame, EVENTS page on screen | 170 / 168 on each of its five load frames | 170 / 168 | unchanged |

So the restore leaves the menu's own loads exactly as they were (same frames, same costs, same
bytes a frame); nothing on the way from the flag to the EVENTS page drops a frame on either console.

**Every exit path.** The race scene has ONE way out: `race.asm` 288 `SM_SWITCH "RACE", "MENU"` when
the run home ends (`grep SM_SWITCH`: the other two are the title's and the menu's). There is no retire
and no quit from pause (START only pauses; SELECT is the rescue). That switch always calls the scene's
`exit` (`scene_mgr.asm` 300, `jsr (sm_exit_tab, x)`, in phase 2 and in the cut). Power-on / reset
runs `main.asm` 545 (`ldx #FGT_SONG_SLICE / jsr Tad_SetTransferSize` after `Tad_Init`). Observed in the
42 final-ROM races: the slice is 512 at boot and at the green, **64 from the frame after the flag**, and
**512 again once the race scene has gone** (read in the first frame of the menu: `exit_slice` in
every `race8_*.json`). `Machine` has no reset button, so a mid-race reset was not exercised; a power
cycle is every run's first frame (512). Nothing else loads a song while the slice is 64 (the race
song was loaded before the green; the next load is the menu's, after `exit`).

**When the sting is heard.** I cannot hear it; I measured when the driver starts it and when its
first voice is keyed on (the first frame after the load with any voice's ENVX > 0, the S-DSP read
each frame):

| | load begins (TAD waits for the loader) | TAD playing | first voice keyed (ENVX > 0) |
|---|---|---|---|
| audit-7's build, NTSC (ROOKIE CUP 1) | flag + 9 | flag + 11 | flag + 27 |
| final, NTSC (all twelve) | flag + 9 | flag + 15 | flag + 31 |
| audit-7's build, PAL (ROOKIE CUP 1, STREET CUP 2) | flag + 9 | flag + 11 / + 12 | flag + 25 |
| final, PAL | flag + 9 | flag + 15 | flag + 28 / + 29 |
| final, PAL, off the podium (the 126-byte sting, two slices) | flag + 9 | flag + 12 | flag + 26 |

The podium sting's first note comes **4 frames (67 ms) later on NTSC and 3–4 frames (60–80 ms) on
PAL**, about half a second after the flag in both builds (the race song's fade-out and hold take the
first nine frames, the song's own lead-in the last ~13). Whether 70 ms reads as late needs a
person's ears. (The record says the 276-byte sting is `lose` and `win` is 126; observed it is the
other way round — place 2 loads 276 bytes, place 4 loads 126 — a naming slip, §7.)

**The test.** `test_the_run_home_after_the_flag_fits_too` reads `fgt_region_probe.py`'s scan of
ROOKIE CUP 3 cut to one lap: per frame `US_FRAMES` (must step) and `US_LOAD_V` (under 95 %), from the
green through the run home to the moment the scene manager begins to leave; on PAL every frame after
the flag is forced to two ticks and the test checks they were (`home_tick_counts == {"2"}`). It reads
the output it names (the frame counter and the stamp — the frame budget), on the console that
matters (PAL: the forced two-tick frame is the one that overran), and it fails with the old timing
(§6 F1: re-created by a different one-line plant from the remediation's). Its window stops where
`frame_scan` stops — at the start of the fade — so the fade, the switch and the menu's loads
(above) are outside every test; the restore of the 512 slice is guarded by no test (§6 F7). Its
margin on PAL: 240 of the bar's 296.4.

Verdict: **REMEDIATION VERIFIED.** The overrun is gone on the frame and console that produced it,
nothing after the flag comes near a frame's length (≤ 82.7 % PAL, ≤ 69.5 % NTSC in the run home), the
menu's loads are unchanged, the slice is restored on the only exit path, the change adds no per-frame
work (two `Tad_SetTransferSize` calls a race), and the new test can fail. The sting starts 3–4 frames
later (not heard).

### 3.2 A7-6 (MEDIUM) — the redesigned fields put the win out of reach

*Claim:* the leaders measured parked; the four redesigned leaders slowed to 1.5–2.6 % quicker a lap
than the stock car; the stock car 2nd on all twelve with the leader 1.4–2.5 s ahead at its flag on
ten (4.1 s WORLD GP 1, 6.2 s WORLD GP 2); `late` wins STREET CUP 1 and PRO TROPHY 3 by 2.0 and 3.0 s.

**The sweep** (`field_sweep.py --frozen … --laps`, all twelve, four processes,
`logs/sweep_fin_*.log`), and independently my own whole races with the same driver (`e8_race.py ref`,
NTSC, which give the same lap times to the hundredth):

| event | place | leader ahead at the flag (s) | stock car off the road / rescues | audit-7 (its build) |
|---|---|---|---|---|
| ROOKIE CUP 1 | 2 | 1.83 | 0 % / 0 | 2 / 1.8 |
| ROOKIE CUP 2 | 2 | 1.98 | 1 % / 0 | 2 / 2.0 |
| ROOKIE CUP 3 | 2 | 1.78 | 0 / 0 | 2 / 1.8 |
| STREET CUP 1 | 2 | **2.42** | 0 / 0 | 2 / **15.1** |
| STREET CUP 2 | 2 | 1.42 | 0 / 0 | 2 / 1.4 |
| STREET CUP 3 | 2 | **2.42** | 0 / 0 | 2 / **12.3** |
| PRO TROPHY 1 | 2 | 1.47 | 0 / 0 | 2 / 1.5 |
| PRO TROPHY 2 | 2 | 1.35 | 0 / 0 | 2 / 1.4 |
| PRO TROPHY 3 | 2 | **2.18** | 0 / 0 | 2 / **14.1** |
| WORLD GP 1 | 2 | 4.05 | 0 / 0 | 2 / 4.0 |
| WORLD GP 2 | 2 | 6.15 | 0 / 0 | 2 / 6.0 |
| GRAND FINAL | 2 | **2.48** | 0 / 0 | 2 / **15.0** |

The remediation's table reproduces to the hundredth. **Each leader's own pace**, parked
(`--parked 3`, mean of its flying laps, `logs/parked3_n_*.log`) against the stock car's sweep lap:
ROOKIE CUP 1 −1.4 %, 2 −2.4, 3 −1.5, STREET CUP 1 **−1.5**, 2 −2.4, 3 **−2.5**, PRO TROPHY 1 −1.8,
2 −1.0, 3 **−1.8**, WORLD GP 1 **−7.1**, WORLD GP 2 −2.5, GRAND FINAL **−2.6** — the record's "1–2.6 %
quicker on eleven events; WORLD GP 1's 7 %". (WORLD GP 1's leader is the round-3 car the remediation
kept; it is outside the estimator's own leader window, −4.6 … −1.8, and only the catch-up keeps it 4 s
up the road. The record says so. Not a regression: audit-7 measured 4.0 s there.)

**The bracket** (NTSC, whole races, `e8_race.py` with audit-7's driver knobs on the tree's own
`pad_for`, checked line for line; place, and the leader's lead at the player's flag — negative = the
player won by that much; `logs/race8_ntsc_*_{late,late3,brake,noline}.json`, `gap8.py`):

| event | `noline` (worse) | sweep driver | `brake` | `late3` (103 %) | `late` (106 %) |
|---|---|---|---|---|---|
| STREET CUP 1 | 3rd, 6.3 s (0.15 s off 2nd) | 2nd, 2.4 | 2nd, 1.8 | 2nd, 0.6 | **1st by 1.95** |
| STREET CUP 3 | 2nd, 2.7 | 2nd, 2.4 | 2nd, 4.0 | 2nd, 5.6 | 2nd, 4.5 |
| PRO TROPHY 3 | **4th**, 6.5 s (0.3 s off 3rd) | 2nd, 2.2 | 2nd, 1.5 | **1st by 0.75** | **1st by 2.95** |
| GRAND FINAL | 2nd, 2.65 | 2nd, 2.5 | 2nd, 2.0 | 2nd, 5.5 | 2nd, 9.0 |
| WORLD GP 1 | **4th**, 10.0 s (0.05 s off 2nd) | 2nd, 4.05 | — | — | 2nd, 3.8 |
| WORLD GP 2 | 2nd, 6.35 | 2nd, 6.15 | — | — | **4th**, 21.5 s (9.8 % of the race off the road) |
| ROOKIE CUP 1 | 2nd, 1.8 | 2nd, 1.8 | — | — | 2nd, 2.15 |
| STREET CUP 2 | 2nd, 1.4 | 2nd, 1.4 | — | — | 2nd, 4.95 (4 % off the road) |

Every number the remediation gives for the bracket reproduces (STREET CUP 1 late 1st by 1.95, noline
3rd 6.3 / 0.15; PRO TROPHY 3 late 1st by 2.95, noline 4th 6.5 / 0.3; STREET CUP 3 late 2nd 4.5,
noline 2.7, brake 4.0, late3 5.6; GRAND FINAL late 9.0, noline 2.7, brake 2.0, late3 5.5).

Read against the finding: **no walkover** — the largest scripted win is 2.95 s, and on ten events no
scripted driver wins at all; **the leaders are back to a couple of seconds** on the four fields (2.2–
2.5 s for the careful driver, from 12–15 s); **a better driver wins** STREET CUP 1 (`late`) and
PRO TROPHY 3 (`late`, `late3`) — the two events audit-6's `late` used to win. On GRAND CIRCUIT
(STREET CUP 3 and the GRAND FINAL — the latter one of the two events the owner named) no scripted
driver I have wins: `late` and `late3` are slower there than the sweep's driver (they run wide: 2.6–
4.9 % of the race off the road), and the best, `brake`, is 2.0 s down in the GRAND FINAL. That is the
remediation's own open item, stated plainly in its report; whether a person wins there needs a
person. The worse driver (`noline`) is off the podium in PRO TROPHY 3 and WORLD GP 1 by 0.3 and
0.05 s (in WORLD GP 1 it sits in traffic: cars 3 and 4 lap at its own 38.8 s) — a podium in reach,
not assured, as the record says.

**The parked measurement, checked.** Read: `fgt_race.asm` — every place a rival reads car 0: the
catch-up (1110: `lda a:CAR_PLACE / bne @paced` — skipped when the player is home), the running order
and flag (2449–2565: the player's own place; a rival's `CAR_PLACE` is written but read by nothing that
drives it), collisions and blocking (`fgtr_collide`, the AI's look-ahead: by distance; the parked car
is 1,024–1,458 texels off the line), rescues (`fgtr_rescue*`: per car, its own stuck count; car 0 never
has the throttle: `AITOP` 0 at line 774's "drives itself" path, speed held at 0). Observed:
(a) the parked car never moved, all twelve events, both consoles (`… the player's car at the end (x,
y, 0)` = where it was put); (b) **parked somewhere else** (801 texels from the line, a different
corner of the world; `park_alt.py`, PRO TROPHY 3 and STREET CUP 1): every rival's laps **identical to
the hundredth**; (c) **not counted home** (the `PLACE` write removed in a copy of `parked()`): every
rival ~4–5 % slower (the catch-up eases them all) — so the "counted home" write is what makes these
laps a car's own pace, and it does. A parked player is outside every effect on the rivals I could
find, by reading and by measurement. ((c) also shows the order of PRO TROPHY 3 and STREET CUP 1
survives the catch-up — 68.87 / 68.60 — so the grid-order test sees a catch-up leak only where it
happens to invert a field: it did, in STREET CUP 3, §6 F8.)

Verdict: **REMEDIATION VERIFIED** — the leaders a couple of seconds up on the four fields (as
re-measured: 1.5–2.6 % a lap, 2.2–2.5 s at the flag), the stock car 2nd on all twelve, no walkover,
a better driver winning two events, and the measurement behind it sound. Residual, stated by the
remediation and not a defect I can show: no scripted driver wins on GRAND CIRCUIT (STREET CUP 3, the
GRAND FINAL); a person's hands are needed there.

### 3.3 A7-2 (MEDIUM) — the grid was not the measured pace order in three fields

*Claim:* every field's grid is its measured pace order (car 1 slowest … car 5 quickest), measured
parked; the tightest pairs PRO TROPHY 3 cars 2 / 3 (0.2 %) and STREET CUP 1 cars 2 / 3 (0.4 %);
`test_every_field_is_on_the_grid_in_its_measured_pace_order` measures all twelve.

**Parked, both consoles** (`field_sweep.py --parked 2`, the test's own measurement, each rival's first
flying lap; `logs/parked2_n_*.log`, `parked2_p_*.log`), cars 1 → 5, seconds:

| event | NTSC | in order (closest gap) | PAL | in order (closest gap) |
|---|---|---|---|---|
| ROOKIE CUP 1 | 60.87, 59.13, 58.20, 57.13, 53.87 | yes (0.93 s) | 60.88, 59.12, 58.25, 57.20, 53.92 | yes (0.87 s) |
| ROOKIE CUP 2 | 81.67, 79.73, 76.80, 75.13, 70.27 | yes (1.67 s) | 81.68, 79.68, 76.88, 75.12, 70.25 | yes (1.76 s) |
| ROOKIE CUP 3 | 53.33, 50.73, 49.93, 48.60, 46.07 | yes (0.80 s) | 53.28, 50.80, 50.00, 48.63, 46.08 | yes (0.80 s) |
| STREET CUP 1 | 80.13, 78.60, 78.33, 77.27, 72.60 | yes (0.27 s) | 80.15, 78.57, 78.32, 77.28, 72.65 | yes (0.25 s) |
| STREET CUP 2 | 46.60, 45.33, 43.73, 43.13, 40.33 | yes (0.60 s) | 46.57, 45.35, 43.77, 43.12, 40.33 | yes (0.65 s) |
| STREET CUP 3 | 80.53, 80.07, 78.00, 76.80, 70.87 | yes (0.46 s) | 80.57, 80.08, 78.00, 76.80, 70.80 | yes (0.49 s) |
| PRO TROPHY 1 | 48.00, 46.67, 45.13, 43.87, 41.73 | yes (1.26 s) | 48.00, 46.63, 45.13, 43.92, 41.77 | yes (1.21 s) |
| PRO TROPHY 2 | 40.80, 39.73, 39.07, 37.80, 36.13 | yes (0.66 s) | 40.80, 39.68, 39.03, 37.83, 36.15 | yes (0.65 s) |
| PRO TROPHY 3 | 67.87, 66.13, 66.00, 64.40, 61.13 | yes (0.13 s) | 67.85, 66.07, 66.00, 64.40, 61.03 | yes (0.07 s) |
| WORLD GP 1 | 42.07, 40.93, 39.87, 39.07, 33.67 | yes (0.80 s) | 42.08, 40.95, 39.83, 39.12, 33.68 | yes (0.71 s) |
| WORLD GP 2 | 59.67, 56.27, 54.67, 54.40, 50.67 | yes (0.27 s) | 59.68, 56.23, 54.65, 54.47, 50.72 | yes (0.18 s) |
| GRAND FINAL | 66.00, 65.07, 64.13, 63.33, 58.13 | yes (0.80 s) | 66.00, 65.05, 64.08, 63.37, 58.08 | yes (0.71 s) |

**In a race, with the player present** (the conditions a player meets): every rival's mean flying lap
in the sweep's whole races (`logs/sweep_fin_*.log`, NTSC; ROOKIE CUP 1 and 2 are two-lap races, so
their cars 1–3, behind the player, have no flying lap before the scene leaves):

| event | cars 1 → 5, race laps (s) | in order |
|---|---|---|
| ROOKIE CUP 1 | –, –, –, 57.12, 54.67 | yes |
| ROOKIE CUP 2 | –, –, –, 75.10, 71.97 | yes |
| ROOKIE CUP 3 | 53.33, 50.77, 49.97, 48.62, 46.64 | yes |
| STREET CUP 1 | 80.13, 78.60, 78.33, 77.30, 73.38 | yes |
| STREET CUP 2 | 46.60, 45.33, 43.75, 43.06, 41.33 | yes |
| STREET CUP 3 | 80.53, 80.05, 77.97, 76.77, 72.20 | yes |
| PRO TROPHY 1 | 48.00, 46.64, 45.13, 43.90, 42.40 | yes |
| PRO TROPHY 2 | 40.80, 39.73, 39.03, 37.78, 36.47 | yes |
| PRO TROPHY 3 | 67.83, 66.15, **66.08**, 64.42, 61.98 | yes (0.07 s) |
| WORLD GP 1 | 42.01, 40.93, 39.84, 39.13, 35.76 | yes |
| WORLD GP 2 | 59.32, 56.23, 55.43, 54.44, 50.96 | yes |
| GRAND FINAL | 65.95, 65.03, 64.08, 63.57, 59.57 | yes |

In a race the leader laps at the player's pace (the catch-up: e.g. STREET CUP 2 41.33 against the
player's 41.33), so a race cannot measure a leader; the others agree with their parked laps to a few
hundredths. With other drivers the middle of a field can be held to the player's pace in traffic
(WORLD GP 1, `noline`: cars 3 and 4 both at 38.8 s, the player's own) — traffic, not the grid.
Across the road in bends the pack is in grid order (§4.3).

**The tight pairs.** PRO TROPHY 3 cars 2 / 3: 0.13 s NTSC parked, **0.07 s PAL parked, 0.07 s in the
NTSC race**; STREET CUP 1 cars 2 / 3: 0.27 / 0.25 / 0.27 s. The order is the same in every run on
both consoles (the emulator is deterministic: a re-run gives the same hundredths — my parked runs
equal the remediation's logged values where we overlap, e.g. PRO TROPHY 3 67.87 / 66.13 / 66.00 /
64.40 / 61.13). But the parked measurement reads a crossing every 4th frame: ±3 ticks a crossing,
so a lap is good to about ±0.05 s NTSC and ±0.06 s PAL, and PRO TROPHY 3's pair on PAL (0.07 s) is
at that resolution — "in order" there is a measurement on the edge of the instrument. The test runs
NTSC (0.13 s). And §6 F3: with the pair SWAPPED on the grid (the two cars exchanged, so each takes
the other's line) the test is still green — the swapped grid is also "in pace order". The two cars
are equal in pace; the line the grid place gives (+4 inside against −7 wide) is what orders them.
For this pair "the grid is the pace order" holds whichever way round they are put.

**The test.** It runs `field_sweep.py --parked 2` (the emulator — no estimator anywhere in it), reads
each rival's second lap from its line crossings in work RAM (`CF_LAP`, timed by `US_TICKS`), and
asserts strict order on all twelve, and that the parked car never moved. It fails on a gross grid
fault (§6 F2), on a parked car that drives (§6 F6), and — through STREET CUP 3 only — on a parked
player not counted home (§6 F8). It does not assert that the runs were uneased (a lap-time
check against the race laps, or the catch-up's state, would): the order is its claim, and it catches
a catch-up leak only where the easing inverts a field. Its name says
"measured pace order"; it measures it parked, not in a race (above: in a race the same order holds
for every car with a flying lap).

Verdict: **REMEDIATION VERIFIED** — every grid in its measured pace order on all twelve, on both
consoles, parked, and in the sweep's races for every car that completes a flying lap; the lanes
follow (§4.3). The PRO TROPHY 3 pair is in order everywhere I measured, by 0.07–0.13 s.

## 4. Regression check

### 4.1 PAL / NTSC tick identity, automatic and manual, with presses

Audit-6/7's method re-run on this ROM (`e6_region.py`: presses planned on PAL, replayed on NTSC at the
same race ticks; the WHOLE cars block but `CF_PROG`, plus `US_GEAR` and `US_MPULL`, at every common
tick; `e9_region_ticks.py` with the pad held; `logs/rg_*.log`, `logs/e9_*.log`, `region/*.json`):

| run | box | pad | common ticks | ticks that differ |
|---|---|---|---|---|
| ROOKIE CUP 1 `mpress` | manual | B held; R ×4, L ×2, R, L ×3, SELECT | 1,251 (200..1700) | **0** (gears 1–5; MPULL 0, 1, 2, $8000) |
| ROOKIE CUP 3 `mpressr` | manual | the same with RIGHT held (grass, barriers) | 1,251 | **0** |
| STREET CUP 1 `mpress` | manual | as `mpress` | 1,251 | **0** |
| STREET CUP 2 `mlab` | manual | R ×3 from rest (labouring), L ×2, SELECT | 1,251 | **0** |
| ROOKIE CUP 1 `apress` | automatic | B + RIGHT; R, L, SELECT ×3 | 1,251 | **0** |
| WORLD GP 1 `apress` | automatic | the same, on the NEW field | 1,251 | **0** |
| ROOKIE CUP 1 `br`, `mb`; ROOKIE CUP 3 `mb3`, `mbr`; STREET CUP 1 `br` | both | held pads | 1,251 each | **0** |

Identical on every common tick in all eleven pairs. The remediation's code change is audio-side
(the loader's slice) and runs only from the flag; the fields are data the race reads identically on
both consoles. The suite's `test_a_manual_race_is_tick_for_tick_the_same_on_either_console` is green
(§2).

### 4.2 Frame cost before the flag

Whole races, every frame, with the sentinel (§3.1's scanner); worst frame from the green to the flag:

| event | NTSC (sweep driver) | PAL (sweep driver) | PAL, `noline` (never pulls out) | PAL, `late` (106 % in bends) |
|---|---|---|---|---|
| ROOKIE CUP 1 | 218 | 274 | — | — |
| ROOKIE CUP 2 | 216 | 286 | — | — |
| ROOKIE CUP 3 | 222 | 270 | — | — |
| STREET CUP 1 | 218 | 274 | **289** | 274 |
| STREET CUP 2 | 224 | 289 | 286 | 289 |
| STREET CUP 3 | 218 | 288 | 282 | 285 |
| PRO TROPHY 1 | 221 | 267 | — | — |
| PRO TROPHY 2 | 219 | 276 | — | — |
| PRO TROPHY 3 | 225 | 283 | **292** | 283 |
| WORLD GP 1 | 213 | 275 | **299 (95.8 %)** | 275 |
| WORLD GP 2 | 221 | 274 | 283 | **292** |
| GRAND FINAL | 219 | 275 | 286 | 275 |

None dropped, no loop left unfinished, before the flag, in any of the 42 races. The sweep driver's
column is the remediation's (STREET CUP 2 289 / 224 the dearest; WORLD GP 1 275 / 213; STREET CUP 3 288;
PRO TROPHY 3 283) and reproduces exactly. But **with a driver who stays in the pack the new WORLD GP 1
field gives a dearer frame than any the record names: 299 of 312 lines, PAL, 4.9 s after the green**
(frame 408 of `pal_9_noline`; and 298 at 5.4 s), over the project's 95 % bar (296.4), 13 lines from a
dropped frame. The same driver on the same event on audit-7's build and on the remediation's "before"
build (the old WORLD GP 1 field) reaches **293** (`old_pal_9_noline_40`, `base_pal_9_noline_40`:
identical, frame 498, 6.6 s after the green) — audit-7's own figure for it. So the field change that A7-2 made
to WORLD GP 1 (its cars 1–3) made the pack's dearest PAL frame 6 lines dearer for a player stuck in it;
with the sweep driver it fell (295 → 275), which is all the record measured. The region test's
mid-race scan (WORLD GP 1's first 20 s, the sweep driver) reads 275 and cannot see it.
New finding **A8-1** (§8).

### 4.3 Lanes: the quick cars inside, the slow wide

`an8.py` (audit-7's `an7.py` on these races): each rival's mean offset across the road in bends
(+ = inside, texels), NTSC, the sweep driver, cars 1 → 5:

| event | final ROM | audit-7 (its build) |
|---|---|---|
| ROOKIE CUP 1 | −6.8, −0.9, +3.7, +8.4, +8.6 | the same |
| ROOKIE CUP 2 | −3.7, −0.9, +6.4, +8.8, +10.7 | the same |
| ROOKIE CUP 3 | +1.1, +2.4, +5.5, +7.5, +7.9 | the same |
| STREET CUP 1 | +3.1, +5.7, +9.2, +12.7, +12.3 | +3.1, +5.7, +9.2, +12.7, +11.9 |
| STREET CUP 2 | −3.8, −3.3, +4.6, +5.8, +8.2 | the same |
| STREET CUP 3 | −0.3, +3.8, +7.7, +9.6, +11.3 | +0.6, +3.0, +8.3, +11.2, +11.0 |
| PRO TROPHY 1 | −7.1, −3.3, +3.0, +8.5, +8.2 | the same |
| PRO TROPHY 2 | −0.0, +2.1, +4.6, +6.9, +7.3 | the same |
| PRO TROPHY 3 | +1.6, +3.0, +9.7, +10.7, +12.0 | +1.6, +3.0, +9.7, +10.7, +12.1 |
| WORLD GP 1 | −5.1, −3.6, +4.4, +5.7, +7.8 | −5.3, −3.7, +4.0, +6.2, +8.2 |
| WORLD GP 2 | −6.9, −3.1, +3.9, +7.8, +10.7 | −6.9, −3.2, +5.4, +7.0, +10.6 |
| GRAND FINAL | −2.3, +1.7, +6.7, +7.4, +9.7 | −2.4, +1.7, +4.7, +9.4, +10.1 |

The pack crosses the road in grid order in ten of twelve; in STREET CUP 1 and PRO TROPHY 1 cars 4
and 5 are level within 0.4 texels (as on audit-7's build). STREET CUP 3, whose field changed, is now
in order (it was not). As measured by audit-7 or better.

### 4.4 Rivals' road use and rescues

Per rival, share of racing ticks on grass or sand, and jumps of more than 24 texels in a tick
(rescues), the sweep driver's NTSC races (`an8.py`): **no rescue of any rival in any of the twelve**;
off the road at most 0.2 % per car except WORLD GP 2 (PINE RIDGE: cars 1, 3, 5 at 1.2, 0.7, 0.7 %,
as on audit-7's build: 1.2, 0, 0, 1.1, 0.8). The GRAND FINAL, where audit-7 measured car 3 on the grass
6.9 % of the race (A6-6), is now ≤ 0.2 % for every car (the new field and the surface patch); STREET
CUP 3 ≤ 0.02 % (was up to 0.5 %).

### 4.5 The GRAND CIRCUIT surface patch (`25b32754`)

From the built assets (final `build/assets/fgt` against audit-7's frozen copy): the only data that
differ are GRAND CIRCUIT's map (383 cells), its tile set (7 new tiles, ids 203–209, 148 bytes) and
surface table (the 7 new ids → road), plus a comment line in every track's `meta.inc`; the ROMs differ
in exactly 383 + 148 + 7 + 4 (checksum) = 542 bytes. Rendering every track's 4096 × 4096 floor from
map + tiles: **0 cells differ in pixels on all six tracks**. All 383 changed cells were grass, are now
a road-surfaced copy of the same tile, lie inside the two listed rectangles, and are 1–3 tiles
(4-neighbour) from a road / kerb / start / pit cell (139, 137, 107 cells) — every grass cell in the
rectangles within 3 tiles was patched, none outside. The floor is pixel-identical; the patched cells
are only in the listed areas. (The player drives those cells at road grip too: a grass verge that
drives as tarmac, by design, `surface_patches.py`.)

## 5. Width and memory discipline

Read: `git diff 6b0a2778 -- '*.asm' '*.inc' '*.toml'` — three files, +17 lines, no deletions:
`fgt_snd.asm` +3, `forge_gt.inc` +8 (one constant and its comment), `race.asm` +6. No `.toml`
change, no new state, no new direct-page or work-RAM byte. Each site read against the CPU's width
at that instruction, and the assembled bytes read out of the ROM:

| site | class | verdict |
|---|---|---|
| `fgsn_tick` at the flag (`fgt_snd.asm` 130–131): `ldx #FGT_STING_SLICE` / `jsr ::Tad_SetTransferSize` | width; DB; clobbers | inside the function's one A8/I16 window (`.a8 .i16` at `@sting`); ROM file offset `$4051`: `1A 8F 90 0D 7E A2 40 00 20 22 D7` — `inc a`, `sta $7E0D90` (US_SONG_NEXT), **`ldx #$0040` (3 bytes, I16)**, `jsr $D722`. `$D722` is `Tad_SetTransferSize` (`E0 20 03 90 03 A2 20 03 E0 20 00 B0 03 A2 20 00` … `stx abs`: the 800 / 32 clamps, then the store). Its contract is ".i16, A unknown, DB access lowram": `fgsn_tick` is DB = 0 (its contract); 64 is inside the clamps, so X comes back 64. The code after `@nofinish` reloads A and does not read X before writing it (the pause commands take no parameter). `fgsn_tick`'s contract still says only "a song load begun at the flag" — it does not mention that it now changes the loader's slice (polish) |
| race `exit` (`race.asm` 158–163): `sep #$20` / `ldx #FGT_SONG_SLICE` / `jsr` / `rep #$20` | width; DB; what the caller expects | ROM offset `$4F66`: `E2 20 A2 00 02 20 22 D7 C2 20 60` — `ldx #$0200` (I16), the same target, back to A16 before `rts`, so the scene manager's `@switch` (which follows with `jsr sm_hdma_shadow_clear` in A16 and reloads X before `jsr (sm_enter_tab, x)`) sees the width it saw before. DB = 0 there (phase 2 runs from the main loop). The `sep` is not needed (the callee takes A unknown) and harmless |
| `FGT_STING_SLICE = 1 << 6` (`forge_gt.inc` 188) | a rate constant | carries the `; TICK: ok — …` override with a reason (bytes a frame, a load's pace): the tick lint's convention; 64 is inside TAD's 32..800 |
| observed | the stores land | the slice (TAD's `bytesToTransferPerFrame`, `$1F03`) read every frame in my scans: 512 from boot to the flag, **64 from the frame after the flag to the race's exit, 512 again from the switch on** — in every one of my races (§3.1) |

No width, stack, bank, dirty-high-byte or read-before-write defect. `make width-check` (§2) is green.

## 6. Falsification

Done LAST and alone: every emulator process of mine had finished (`ps`: none), the suite long done.
`falsify8.py` → `logs/falsify.out`, per plant `logs/falsify_F*.log`. For each plant: the exact old
text asserted to occur once, replaced (one line), `touch game/forge_gt/main.asm && make forge_gt`
(the ROM's md5 recorded — MOVED for every plant in the game or a build tool), the named test run, the
file copied back from a byte copy, `cmp`-ed, `git diff` on it checked empty, the file and `main.asm`
touched and the ROM rebuilt, its md5 checked to be `78e5c826…` before the next plant.

| # | test (new / changed this round) | plant (one line) | re-creates | result | why |
|---|---|---|---|---|---|
| F1 | `test_the_run_home_after_the_flag_fits_too` (new) | `fgt_snd.asm` 131 `jsr ::Tad_SetTransferSize` → `nop` (a different route from the remediation's plant: the slice is simply never shrunk) | A7-1: the sting in one frame at 512 a frame | **1 failed** | "pal: after the flag a frame took 307 of 312 lines ([[2483, 307, 2], …])" — on PAL, the console that matters; the 9.5-minute probe |
| F2 | `test_every_field_is_on_the_grid_in_its_measured_pace_order` (new) | `gen_game_data.py` WORLD GP 1: leader and car 1 exchanged | a field whose quickest car is on the back row | **1 failed** | "WORLD GP 1 [34.13, 40.93, 40.8, 39.07, 40.87]" — emulator lap times, not the estimate |
| F3 | the same | `gen_game_data.py` PRO TROPHY 3: cars 2 and 3 exchanged (the 0.2 % pair) | the test's resolution | **1 passed** | the swapped grid is ALSO in measured order: the two cars are equal and the grid place's line orders them (§3.3) |
| F6 | the same | `field_sweep.py` 245 `put("AITOP", 0)` → `400` | the parked car drives (not parked) | **1 failed** | "ROOKIE CUP 1: the parked car moved: ((3840, 0), (2643, 720, 461))" |
| F8 | the same | `field_sweep.py` 244 `put("PLACE", n)` → `pass` | the parked player not counted home: the catch-up eases every rival | **1 failed** | "STREET CUP 3 [85.2, 85.73, 82.8, 81.6, 75.27]" — caught because the easing happens to invert STREET CUP 3; on PRO TROPHY 3 and STREET CUP 1 the eased order holds (`park_alt.py noplace`) |
| F4 | lanes test (changed: its estimate check removed) | `fgt_race.asm` 1481 `bpl :+` → `bmi :+` (audit-7's F1) | A6-1 reversed: every line signed to the outside | **1 failed** | "car 1 is further inside than car 2: … 9.9 / 8.8 …" |
| F5 | `test_floor_reproduces_the_render` (changed) | `tracks_convert.py` 443: the patch area extended 40 tile rows down | the converter patching grass outside the listed areas | **1 failed** | `assert not (patched & ~area).any()` |
| F7 | (no test claims it) `test_forge_gt_audio.py`, whole module | `race.asm` 161 `jsr ::Tad_SetTransferSize` → `nop` | race exit no longer restores 512: the menu's songs load at 64 a frame | **6 passed** | expected: nothing guards the restore (§3.1) |

All four of the round's new or changed tests went red on a one-line fault each, for the reason
each exists (F1; F2, F6, F8; F4; F5 — six plants); F3 shows a limit of resolution in one field (equal cars); F7 shows the restore of the
menu's slice is unguarded. At the end (`falsify.out`): `git status --short` shows only
`?? docs/audit/forge_gt-audit-8.md`; `git diff --stat` is empty; `build/forge_gt.sfc` is
`78e5c8267e868c52cac3933eb4ea43ac`.

## 7. Claims check

Every number and statement the record gained or changed since `6b0a2778` (`docs/fgt/HANDOFF.md`,
`docs/fgt/design.md`, `docs/audit/forge_gt-remediation-7.md`, the three commit messages), against my
own runs.

| claim (where) | verdict | evidence |
|---|---|---|
| 299 tests, one module a process, all pass (HANDOFF §3, commit `a0418370`, report) | **verified** | §2 |
| gates clean; `microzero` `008b1904…`, `racer` `c6021c66…` unchanged (same) | **verified** | §2 |
| final ROM md5 `78e5c826…` (commit, report) | **verified** | §1 |
| the stock car 2nd on all twelve; the leader 1.4–2.5 s ahead on ten, 4.1 s WORLD GP 1, 6.2 s WORLD GP 2 (HANDOFF §3, design §5, report table) | **verified** (1.35–2.48; 4.05; 6.15) | §3.2 |
| the stock car at most 1 % of a race off the road, no rescues (design §5, report) | **verified** | §3.2 |
| every grid in its measured pace order, parked, all twelve (HANDOFF §3, design §1.2, §6) | **verified**, NTSC and PAL | §3.3 |
| tight pairs PRO TROPHY 3 cars 2 / 3 0.2 %, STREET CUP 1 0.4 %; STREET CUP 3 cars 1 / 2 0.5 %, WORLD GP 2 cars 3 / 4 0.7 % (HANDOFF, report) | **verified** on NTSC, `--parked 3` means (66.16 / 66.03; 78.60 / 78.30; 80.50 / 80.07; 54.84 / 54.44). On PAL the PRO TROPHY 3 pair is 0.07 s (0.1 %) | §3.3 |
| the parked car never moved (report) | **verified** (all twelve, both consoles) | §3.2 |
| non-leaders' parked laps agree with race laps within 0.08 % for 40 of 42; WORLD GP 2's cars 1 and 4 0.7–0.8 % slower parked (design §1.2 point 4, report) | **verified** on the "before" build: 42 non-leaders with a flying lap; 38 within 0.08 % and two at 0.08 (rounding); WORLD GP 2 car 1 +0.80 %, car 4 +0.72 % | `logs/sweep_base_*`, `parked3_base_*` |
| the leaders of the before build lapped 5.6–9.4 % quicker than the stock car (design point 4, report) | **verified**: STREET CUP 1 −9.4, STREET CUP 3 −5.6, PRO TROPHY 3 −8.2, GRAND FINAL −6.2 % (parked, before build) | same |
| the four redesigned leaders parked against the stock car: −1.5, −2.5, −1.8, −2.6 % (report, HANDOFF, design) | **verified** | §3.2 |
| "the leaders are 1–2.6 % quicker on eleven events; WORLD GP 1's is 7 %, and the catch-up holds it 4 s up the road" (design §1.2) | **verified** (−1.0 … −2.6; −7.1; 4.05 s) | §3.2 |
| design §1.2's table of parked flying laps, cars 1 → 5, for the six changed fields | **verified** to the hundredth from `--parked 3` (e.g. PRO TROPHY 3 67.84, 66.16, 66.03, 64.40, 61.10); the stock-car column: 73.68, 62.20 (62.22), 36.27, 52.08, 59.75 (59.74) verified; STREET CUP 3's "stock 72.57" — my sweep gives **72.62** (the report's own text also uses 72.62) | `logs/parked3_n_*`, `sweep_fin_*` |
| `EVENT_BIAS`, `PLAYER_BIAS`, `LEADER_BIAS` in `field_estimate.py` are `--calibrate` on the before build, sweep logs then `--parked 3` logs (field_estimate comment, design §1.2, report) | **verified — reproduced exactly**, all three dicts, every value, from logs I generated on the frozen before build — but ONLY with `gen_game_data.py` taken from `25b32754` (the catalogue those logs raced). Run from the tree as it stands, `--calibrate` on the same logs reads today's catalogue and gives different values for the six changed events (e.g. `LEADER_BIAS[3]` −3.9 instead of 3.8) without a warning. On the final build's own logs it gives values within 0.7 of the file's | `logs/calibrate_audit8.log`, `calibrate_final.log`; A8-3 |
| `--calibrate` takes the rivals' laps from the parked logs given last (field_estimate docstring) | **verified** (the code; and the result above) | — |
| the bracket: `late` wins STREET CUP 1 and PRO TROPHY 3 by 2.0 and 3.0 s, is 2nd on STREET CUP 3 and the GRAND FINAL; `noline` 3rd, 4th, 2nd, 2nd (HANDOFF, design §8, report) | **verified** (1.95, 2.95; 4.5, 9.0; noline 3rd 6.3, 4th 6.5, 2nd 2.7, 2nd 2.65) | §3.2 |
| `brake` GRAND FINAL 2nd 2.0 s, STREET CUP 3 2nd 4.0 s; `late3` 5.5 / 5.6 s (report) | **verified** | §3.2 |
| "`late` laps 2–4 % slower on GRAND CIRCUIT (62.2 against 59.75 …)" (report) | **verified** on the final build (62.18 against 59.74) | §3.2 |
| the sting loads 64 bytes a frame over five frames at ~20 lines each; starts ~4 frames (~70 ms) later (HANDOFF, design §5, report) | **verified** (276 → 212 → 148 → 84 → 20 → 0; +3 to +4 frames to the first key-on) | §3.1 |
| "the `lose` sting, 276 bytes; `win` is 126" (report §A7-1) | **wrong** — place 2 (podium, `Song::win`) loads 276 bytes, place 4 (`Song::lose`) 126 | §3.1; A8-2 |
| the before frame: NTSC 226 (ROOKIE CUP 1) on the load frame; 297 forced PAL ROOKIE CUP 1 (report) | 226 **verified** (`old_ntsc_0_ref`); 297 not re-measured | §3.1 |
| one-lap forced-PAL runs on the old timing 294–307 (five over 95 %) and PRO TROPHY 2 overran (design §5, report, commit `66c49784`) | **verified for the two I re-ran** (ROOKIE CUP 3 307, PRO TROPHY 2 one frame dropped); the other six not re-measured | `logs/fsb_*` |
| after the flag: whole races NTSC / PAL, forced two-tick, the per-event table (report, design §5) | **verified** every number I re-measured (eleven of eleven) | §3.1 |
| "after the flag, PAL with every frame forced to two ticks: 227–240 of 312; NTSC 156–182 of 262" (HANDOFF §3) | **verified as the range of the races measured**; not the range of the run home: PRO TROPHY 2 cut to one lap 261 (forced), STREET CUP 2 `noline` 258 (natural) | §3.1; A8-2 |
| "the race is untouched: PAL / NTSC identity …" (report) | **verified** | §4.1 |
| "before the flag on the A7-1-only build WORLD GP 1 PAL 295, NTSC 236 exactly as audit-7" (HANDOFF, design §5) | PAL **verified** (`frame_scan` on the remediation's frozen `6d7f721b`: 295, frame 488, none dropped); NTSC not re-run | `logs/fs1_p9.log` |
| on the final build WORLD GP 1's worst fell to 275 / 213 (HANDOFF, design §5, §8) | **verified** for the sweep driver | §4.2 |
| "the dearest pre-flag frame measured on the final build is STREET CUP 2's PAL 289 of 312 (NTSC 224)" (design §5, §8, report) | **true of the sweep driver only; not the game's dearest**: WORLD GP 1 with a driver who stays in the pack, 299 of 312 (over the 95 % bar), 293 on the old field | §4.2; A8-1 |
| "none dropped" (HANDOFF, design) | **verified** — none dropped anywhere in my whole races on the final ROM (66, both consoles, five drivers: not one racing frame dropped or left unfinished) | §3.1, §4.2 |
| the region test (11) and race rules (21) descriptions (design §6) | **verified** (read; and §6) | §6 |
| the fault plants and their results, restored to `78e5c826…` (report) | **verified by re-creation** (my own plants, §6) | §6 |

## 8. New findings

Severities as audit-7 (HIGH = wrong behaviour a player would hit, a false claim, or a test that
cannot fail; MEDIUM = real but contained; LOW = polish).

| # | sev. | finding | evidence | action |
|---|---|---|---|---|
| A8-1 | **MEDIUM** | **The new WORLD GP 1 field makes the dearest pre-flag PAL frame dearer, past the 95 % bar, and the record names a cheaper one as the dearest.** With a driver who stays in the pack (`noline`), WORLD GP 1 on PAL reaches **299 of 312 lines (95.8 %)** and 298, two two-tick frames 4.8 and 5.3 s after the green — 13 lines from a dropped frame; none dropped. The same driver on the old field (audit-7's build and the remediation's "before" build) reaches 293. The A7-2 change to WORLD GP 1's cars 1–3 made the sweep driver's worst fall (295 → 275) and this one rise. The record (design §5, §8; the report) says "the dearest pre-flag frame measured on the final build is STREET CUP 2's PAL 289" — true of the sweep driver only; the region test's mid-race scan (WORLD GP 1, sweep driver, 20 s) reads 275 and cannot see it. Other drivers: PRO TROPHY 3 `noline` 292, WORLD GP 2 `late` 292, STREET CUP 1 `noline` 289 | §4.2; `logs/race8_pal_9_noline.json`, `old_pal_9_noline_40`, `base_pal_9_noline_40` | **fix the record** (the binding case is 299, WORLD GP 1, PAL, a player in the pack); then decide: accept (no drop, 13 lines) or look at that frame (the pack of big cars at the first bend); scan a second driver in the mid-race test |
| A8-2 | LOW | **The record's account of the run home and the sting has two slips.** (a) "After the flag, PAL forced two ticks: 227–240 of 312" (HANDOFF §3; design §5) is the range of the races measured; PRO TROPHY 2 cut to one lap reaches 261 forced, and STREET CUP 2 with `noline` 258 naturally (none dropped; both far under the bar). (b) "276 bytes — the `lose` sting; `win` is 126" (report): the other way round — a podium place loads 276 bytes, place 4 loads 126. (c) design §1.2's "stock 72.57" for STREET CUP 3: measured 72.62 (the report's own figure) | §3.1, §7 | fix the text |
| A8-3 | LOW | **Two things the remediation relies on are guarded by nothing, and one is reproducible only with a file the tree no longer has.** (a) race `exit`'s restore of the 512 slice: removed, every audio test is green (§6 F7) and no scan reaches the menu (the menu's loads are unchanged and safe today, §3.1). (b) That a `--parked` run is uneased: the grid-order test catches a catch-up leak only where the easing inverts a field (STREET CUP 3, §6 F8); nothing asserts it — and the calibration (`LEADER_BIAS`) rests on it. (c) `--calibrate` on the "before" logs reproduces the three dicts exactly only with `gen_game_data.py` from `25b32754`; run from the tree it silently uses today's catalogue and gives different values for the six changed events (e.g. `LEADER_BIAS[3]` −3.9 for 3.8). (d) `fgsn_tick`'s CONTRACT does not say it now changes the loader's slice | §3.1, §3.2, §6, §7, §5 | (a), (b): a cheap assertion each (the slice read in the menu's first frame; a parked lap against its race lap for the non-leaders, or the catch-up's state); (c): say in the record which catalogue the dicts belong to, or have `--calibrate` refuse logs whose fields differ; (d) one line |
| A8-4 | LOW | **PRO TROPHY 3's cars 2 and 3 are equal in pace; their order is the lines'.** Parked: 66.13 / 66.00 NTSC, 66.07 / 66.00 PAL (at the parked measurement's resolution, ±0.05–0.06 s a lap); in a race 66.15 / 66.08. Swapped on the grid (each takes the other's line) the test is still green: the swapped grid is also "in pace order" (§6 F3). Nothing is wrong on screen — the inside car is the quicker one either way — but "the slower, less tuned car takes the wider line" has no content for this pair (round 3's back four, kept) | §3.3, §6 F3 | accept (or separate the pair by a tuning step when PRO TROPHY 3 is next touched) |

Deferred findings, regression check only: A7-3 (the pole car's stale line) — not re-measured beyond
`an8.py`'s staleness column, which reads as audit-7's on the unchanged fields (ROOKIE CUP 1 car 5:
21.9 %, 10 ticks, the same) — no regression; A7-4's text — the remediation rewrote parts of §1.2 and
§5; what it rewrote is checked in §7 (A8-2); A7-5 — `US_LGEOI`'s assert and `FGT_PATH_MAX` unchanged,
no regression.

## 9. Aggregate verdict

**Remediation of audit-7 (audit-2): REMEDIATION VERIFIED.**

| # | verdict |
|---|---|
| A7-1 (HIGH) | **REMEDIATION VERIFIED** — the overrun gone on its frame and console; the run home ≤ 82.7 % PAL / 69.5 % NTSC in 42 races; the menu's loads and the switch unchanged; the slice restored on the only exit path; the test fails with the old timing. The sting is keyed 3–4 frames (60–80 ms) later — not heard |
| A7-6 (MEDIUM) | **REMEDIATION VERIFIED** — the four leaders 2.2–2.5 s up, stock car 2nd on all twelve, no walkover, a better driver wins two events; the parked measurement sound, the corrections reproduced exactly. Residual (stated by the remediation): no scripted driver wins on GRAND CIRCUIT |
| A7-2 (MEDIUM) | **REMEDIATION VERIFIED** — every grid in measured pace order, both consoles, parked and in races; the test reads emulator laps and can fail |

No regression in what the remediation touched: PAL / NTSC identical tick for tick (eleven pairs);
the suite 299/299 and every gate green, the kit's other two rails byte-identical; lanes as audit-7
measured or better; rivals' road use better (the GRAND FINAL from 6.9 % to ≤ 0.2 %), no rescues; the
surface patch pixel-identical and confined to its areas. One thing got worse beside the findings: the
new WORLD GP 1 field raised the dearest pre-flag PAL frame, for a driver who sits in the pack, from
293 to 299 of 312 — over the 95 % bar, not dropped — and the record names a cheaper frame as the
dearest (A8-1, MEDIUM).

New findings: **one MEDIUM** (A8-1), **three LOW** (A8-2 record slips; A8-3 two unguarded
dependencies and a calibration that needs the old catalogue; A8-4 an equal pair ordered by its lines).

Not judged here: feel and sound — every driver is a script and I cannot hear the game; whether the
sting's later start, or a 2-second gap to a GRAND CIRCUIT leader, reads well needs the owner's ears
and hands. Real hardware not tested.
