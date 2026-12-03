# SUPERFORGE GT: the library swap in the game, audit-2

This is an independent audit-2 of the audit-1 remediation of
`claude/fgt-libswap`, following CLAUDE.md "Audit Protocol", step 4.

| | branch | head |
|---|---|---|
| The feature (round 2) | `claude/fgt-libswap` | `1a71690a` |
| Audit-1 | `claude/fgt-libswap-audit1` | `a2222083` (`docs/audit/forge_gt-libswap-audit-1.md`) |
| The remediation (round 3) | `claude/fgt-libswap-rem1` | `0a58fb07` (10 commits on `a2222083`) |
| This audit | `claude/fgt-libswap-audit2` | on `0a58fb07`; this file is its only change |

The implementer's claims are in the resume folder's `libswap/NOTES.md`
("Round 3") and in the round-3 section of `docs/fgt/dx_paper_cuts_libswap.md`.

No code was changed. Every number below was measured for this audit, on the
Mesen2 lockstep core, with at most three emulator or pytest processes at once
and one `SF_MESEN_HOME` per process. The audit's scratch probes are not
committed, and their method is described where each is used:
- `fe_audit.py` walks the front end's five bank changes and logs every frame;
- `restart.py` covers RESTART RACE;
- `trace.py` and `cmp.py` are the lockstep race tracer and comparator;
- `scan_run.py` runs `frame_scan` on a frozen build;
- `title_note.py` finds the title's first note.

The int23 reference is `superforge_gt_int23_2b3a59a0.sfc` (md5 `2b3a59a0…`),
run from a frozen copy with its own symbol map.

**I cannot hear the game.** Every judgement about sound below is a
measurement of the S-DSP's registers.

**Aggregate verdict: REMEDIATION VERIFIED.** All four findings in scope are
closed, and nothing regressed. Two new LOW observations are in §6.

## 1. Rebuild check

`make forge_gt forge_gt_silent` at `0a58fb07`, with
`FGT_TAD_COMPILER=<the patched tad-compiler>` and ca65 from the cc65 build,
gives:

| build | md5 | against the claimed file |
|---|---|---|
| `build/forge_gt.sfc` | `4b48ef538962ac5e4b4093c16134a3c8` | `cmp` identical to `builds/superforge_gt_libswap3_4b48ef53.sfc` |
| `build/forge_gt_silent.sfc` | `ca72b0cef651dc0f24d6a1f0a15a52c8` | `cmp` identical to `builds/superforge_gt_libswap3_silent_ca72b0ce.sfc` |

**Against round 2** (`superforge_gt_libswap2_430a6728.sfc`, and the silent
`…_6c6cdbc8.sfc`), byte for byte over the whole 6,291,456 B image, the
differences are confined to two places on both ROMs:

| region (file offset) | differing bytes, game | differing bytes, silent |
|---|---|---|
| ROM0 `CODE` and its `$40` mirror, the header checksum included (`$8000-$FFFF`, `$408000-$40FFFF`) | 49,562 | 49,562 |
| `FARCODE` (`$FE:8000`, file `$3E8000-$3EC3FA`) | **43** | **43** |
| everything else: `AUDIO_DATA0/1`, every bank's chunks, all assets | **0** | **0** |

**The audio is byte for byte round 2's,** as claimed. The bank tool,
`banks.json` and the export are untouched by the diff, so A1-5 stayed out of
scope as briefed.

**Static gates at `0a58fb07`:** every one exits 0.

| gate | result |
|---|---|
| `make cleanroom` | `clean (name tripwire only — NOT a completeness guarantee)` |
| `make width-check` | `width_lint: 0 finding(s) across 295 file(s)` |
| `make tick-check` | `0 NEW finding(s) across 972 file(s); 352 held by the baseline` |
| `make time-check` | `0 NEW finding(s) across 384 file(s)` |
| `make register` | `census matches the tree (209 dirs)` |
| `make map-check` | `0 NEW finding(s) across 384 file(s); 1844 accessor call site(s) examined` |
| `make rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` | `ok`; `forge_gt_silent.sfc: 49066 B of code identical`; FARCODE 15,365 B free |

The implementer reported 1,842 accessor call sites; I count 1,844 at the
head. The two extra sites are the `self.sym(...)` reads that the last test
commit added to `play.py`. It changes nothing.

`vendor/tad/README.md`'s "sha256 NOW" column matches `sha256sum` of
`tad-audio.inc` (`2d483ea2…`) and `tad-audio.s` (`0cbd0c93…`).

## 2. Suites (pytest's summary line, verbatim)

Every run used `pytest -c /dev/null --rootdir .` with the repository venv's
pytest. The engine-audio module ran in a private copy of the tree, because
its `freeze()` rebuilds `build/forge_gt.sfc`. That copy's `make forge_gt` was
a no-op on md5 `4b48ef53…`.

| run | result |
|---|---|
| `tests/test_fgt_audio_banks.py tests/test_forge_gt_audio.py tests/test_fgt_capture_silent.py` | `17 passed in 478.94s (0:07:58)` |
| `tests/test_forge_gt_intro.py tests/test_forge_gt_frontend.py tests/test_forge_gt_pause_menu.py` | `75 passed in 1538.28s (0:25:38)` |
| `tests/test_forge_gt_ending.py tests/test_forge_gt_max_modes.py` | `37 passed in 1187.50s (0:19:47)` |
| `tests/test_forge_gt_engine_audio.py -k "countdown or gain_ramp or every_music_channel or sends_state"` | `7 passed, 42 deselected in 1692.12s (0:28:12)` |
| **gap:** `tests/test_forge_gt_race_rules.py` (not run by the implementer) | `22 passed in 1577.31s (0:26:17)` |
| **gap:** `tests/test_forge_gt_region.py` (not run by the implementer; it holds WORLD GP 1's PAL mid-race frame budget) | `13 passed in 879.75s (0:14:39)` |

## 3. The gaps the brief named

### 3.1 The PAL frame budget: WORLD GP 1

The race's `enter` changed, so I ran `frame_scan.scan(9, 20.0)` on PAL. This
is the scan behind `test_the_dearest_mid_race_frames_fit_too`. I ran it on
both frozen builds:

| PAL, WORLD GP 1, first 20 s (grid included) | int23 | libswap round 3 |
|---|---|---|
| worst frame | **292 of 312 lines** (frame 488, a two-tick frame) | **292 of 312 lines** (frame 488, a two-tick frame) |
| next five | 289, 284, 280, 277, 277 | 289, 284, 280, 277, 277 (same frames) |
| frames dropped | 0 of 1,166 | 0 of 1,166 |
| tick counts | 933 one-tick, 233 two-tick | 933 one-tick, 233 two-tick |

The test's bound is 95 % of 312, which is 296 lines. **The worst frame is
292, unchanged, and no frame is over budget.**

The whole-race lockstep trace (§3.2) reads the main loop's stamp
(`US_LOAD_V`) on every race-scene frame of the entire race, grid and run home
included:
- the worst is again **292 lines**, 323 frames after the green, on both
  ROMs;
- the race's frame counter never skips;
- 0 frames are dropped in 10,010.

### 3.2 A lockstep race on a third bank

The banks already compared for round 3 are race_e and race_f. I picked
**WORLD GP 1** (event 9, RED MESA REVISIT, **`race_c`**) on **PAL**:
- `field_sweep.race(9, 0)` drives the player's car with the pad on each
  frozen build;
- my own tracer logs every race-scene frame: phase, tick, clock, place, the
  scene manager's phase, the race's frame counter and the whole `US_CARS`
  block;
- my own comparator aligns the two builds on the green and compares from the
  grid's first run-phase frame.

| | int23 | round 3 |
|---|---|---|
| result | place 2 in 159.5 s, 0 % off the road, 0 rescues | place 2 in 159.5 s, 0 % off the road, 0 rescues |
| race-scene frames logged | 10,045 | 10,045 |
| grid frames | 167 | 167 |

**0 of 4,271,076 cells differ**, across 10,026 compared frames with the grid
included.

**RESTART RACE identity** (§4.4) is NTSC event 0 and PAL event 3, 900 frames
each after the restarted green, at five pause phases. **0 of 378,000 cells
differ** in every case.

## 4. Per-finding verdicts

| finding | verdict |
|---|---|
| **A1-1** (MEDIUM): menu effects silent ~80 frames after a front-end bank change | **REMEDIATION VERIFIED** |
| **A1-4** (LOW): RESTART RACE music ~8 frames late | **REMEDIATION VERIFIED** |
| **A1-6** (LOW): stale "old bank" comment | **REMEDIATION VERIFIED** |
| **A1-7** (LOW): library README count | **REMEDIATION VERIFIED** |

### 4.1 A1-1: REMEDIATION VERIFIED

**The change:**
- `game/forge_gt/forge_gt.inc:453` sets `FGT_FRONT_BLOCK = 1`.
- **The menu's `enter`** (`game/forge_gt/scenes/menu.asm:118-159`) finishes
  a bank reload behind the black:
  - If the enter asked for the song itself (carry set from
    `Tad_LoadSongIfChanged`, which covers title → menu and race → RESULTS),
    it waits only for the common data (`@front_common`, `:143-153`, which
    polls `Tad_IsLoadingCommonAudioData`). The song's own data then follows
    at `FGT_SONG_SLICE` behind the fade-in, as int23 does.
  - If the song was already on its way (EXIT TO MENU), it waits for the
    whole song (`:134-141`).
  - Either way it clears `US_SONG_NEXT` (`:131-132`), so the music tick
    cannot start the same song a second time.
- **The blanked page reload in the menu's `tick`** (`menu.asm:427-451`)
  finishes a reload too, but only if one is loading common data. That covers
  RESULTS → the ending and the ending → HOME.
- **The new fork call** is `vendor/tad/tad-audio.s:1823`, imported at
  `tad-audio.inc:571` and documented in `vendor/tad/README.md:135`.

**Method** (`fe_audit.py`). One session per run walks the following chain:
1. title → DRIVERS;
2. pause EXIT TO MENU → EVENTS;
3. the GRAND FINAL forced home by its lap count → RESULTS;
4. RESULTS → the ending;
5. the ending → HOME;
6. HOME → a new race.

How it logs and probes each transition:
- **Every frame** is captured from the trigger press until the new screen has
  settled. `Machine.screenshot` spends one frame, so the captures are
  back-to-back and no frame is skipped. For each frame the log holds the
  brightest channel and mean of the rendered PNG, the scene, its phase, the
  page, the TAD state, the bank byte and the S-DSP ENVX of all eight voices.
- **The menu key** is pressed for 2 frames, 5 and 25 frames after the fade-in
  ends. The probe records the frames from the press to an effect voice (6 or
  7) keying on, meaning its ENVX rises from 0.
- **The music's first note** is the first music voice (0-5) keying on after
  the new song's load starts. It is counted in frames after the first lit
  frame.

**Results: hold length in frames** (every frame of the hold is pure black: the
brightest channel is 0):

| transition | int23 NTSC | round 3 NTSC | int23 PAL | round 3 PAL |
|---|---|---|---|---|
| title → DRIVERS | 4 | 51 (+47) | 3 | 42 (+39) |
| EXIT TO MENU → EVENTS | 4 | 51 (+47) | 4 | 43 (+39) |
| race → RESULTS | 4 | 51 (+47) | 4 | 43 (+39) |
| RESULTS → the ending | 4 | 56 (+52) | 3 | 47 (+44) |
| the ending → HOME | 4 | 51 (+47) | 4 | 43 (+39) |

**Results: the menu key at +5 and +25 frames**, in frames from the press to an
effect voice's key-on:

| transition | int23 NTSC | round 3 NTSC | int23 PAL | round 3 PAL |
|---|---|---|---|---|
| DRIVERS (DOWN) | 4 / 2 | 3 / 2 | 1 / 1 | 1 / 1 |
| EVENTS (DOWN) | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 |
| RESULTS (DOWN) | 2 / 2 | 2 / 2 | 1 / 2 | 1 / 2 |
| the ending (START) | 2 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| HOME (DOWN) | 2 / 2 | 2 / 2 | 2 / 2 | 2 / 2 |

The bank byte changes as expected on every transition: title 0 → menu 1;
race → 1; menu → title 0 for the ending; title → menu 1 for HOME. The loader
passes through the common-data states (`$7B`/`$7D`) every time.

**Round 2's silence is gone.** Every press keys an effect on, on every screen,
on both consoles. The lags match int23's within a frame.

**The NTSC claims hold:** 51 and 56 black frames. On PAL the hold is 39-44
frames longer, about the same time as the NTSC 47-52.

### 4.2 A1-4: REMEDIATION VERIFIED

**The change** is in `game/forge_gt/scenes/race.asm:153-161`:
- After `Tad_LoadSongIfChanged`, `FGT_RACE_SLICE` (384) is set only when
  `Tad_IsLoadingCommonAudioData` reports a bank reload.
- RESTART RACE's song-only load keeps the slice the race's `exit` left. That
  is `FGT_SONG_SLICE` (512), set at `race.asm:174-176`, as in int23.
- The comment at `forge_gt.inc:455-460` says the same.

**Method** (`restart.py`):
- Race, B held, and pause after a delay of 120-124 frames past the green.
  The five phases sample the audio driver's timer against the video frame.
- RESTART RACE, then log every frame from the A press: the TAD state, the
  music key-ons and the restarted green.
- On each build: NTSC event 0 and PAL event 3.

| | song load (loader states, frames after A) | first music note (frames after A, 5 phases) | restarted green |
|---|---|---|---|
| int23 NTSC | +8..+10 / +8..+11 | 27, 28, 28, 28, 28 | +234 |
| round 3 NTSC | +8..+12 | 28, 28, 28, 28, 28 | +234 |
| int23 PAL | +8..+10 / +8..+11 | 25, 24, 25, 25, 25 | +200 |
| round 3 PAL | +8..+10 / +8..+11 | 25, 25, 25, 24, 25 | +200 |

**Within 1 frame of int23 at every phase.** The load window is back to 3-5
frames; audit-1 measured 11 for round 2. My frame origin is the end of the
2-frame A press, so these figures sit about 2-3 frames under the
implementer's +30 and +27, which count from the press.

**No bank reload happens:** the states seen are `$7C`, `$7F`, `$81` and
`$82`, never `$7B`/`$7D`. The restarted races are identical to int23's
(§3.2).

### 4.3 A1-6: REMEDIATION VERIFIED

`tests/test_forge_gt_audio.py:260-263` now reads "about 51 frames for a
43-44 KB race bank, then the driver's first report". The figure matches
audit-1's measured menu-exit reload length. The bound is unchanged at
`60 + 90`.

### 4.4 A1-7: REMEDIATION VERIFIED

`assets/fgt_audio/library/README.md:26-30` now says 23 instruments and cites
`clap`'s gate record: `pass`, head 0.212 against 0.45, no cycle or long
measure.

I checked that record myself. The library's `novelty.json` in the sibling
project holds `gate/clap = {"head": 0.212, "cycle": null, "long": null,
"verdict": "pass"}`, with thresholds `head 0.45, cycle 0.95, long 0.7`. All
51 of its gate entries read `pass`. The library directory holds 26 `.brr`
files.

## 5. The user-visible invariants, re-derived

These are the invariants a player would notice, each measured from what the
console puts out (the rendered screenshots and the S-DSP), with none of the
implementer's numbers reused.

**"Every hold frame is fully black, with no flash of the old or new screen."**
**Holds.**
- In every transition of every run (NTSC, PAL, MAX 9X, DEBUG, early-press):
  - each hold frame's brightest channel is 0;
  - the black frames form exactly one run;
  - the 16 frames before it dim monotonically, the old screen fading out;
  - the frames after it brighten monotonically, the new screen fading in.
- The first lit frame already shows the new page. I viewed the five
  first-lit captures brightened: HOME, EVENTS, RESULTS, the CHAMPION card and
  DRIVERS, with no garbage.
- The fade-out and fade-in mean sequences are byte-identical to int23's in
  the DEBUG run's race → RESULTS. The libswap ROM only lengthens the black
  between them.
- INIDISP's shadow reads `$80` (forced blank) throughout the menu enter's
  hold.

**"A menu key pressed right after each fade-in sounds."** **Holds**, as shown
in the table in §4.1.

**"Music starts with the screen, as in int23."** **Holds**, within 2 frames
on every transition. First music note, in frames after the first lit frame:

| transition | int23 NTSC | round 3 NTSC | int23 PAL | round 3 PAL |
|---|---|---|---|---|
| title → DRIVERS | 20 | 19 | 16 | 16 |
| EXIT TO MENU → EVENTS | 14 | 14 | 11 | 11 |
| race → RESULTS | 16 | 15 | 13 | 13 |
| RESULTS → the ending | 11 | 12 | 9 | 9 |
| the ending → HOME | 14 | 12 | 11 | 9 |

The title's first note after power-on (`title_note.py`) is frame **95** on
NTSC and **91** on PAL on both ROMs.

**"Nothing hangs if the player mashes during a hold."** **Holds.**
- **Mash runs** (`--mash`): every frame the screen was black, the probe
  pressed the next of A, B, START, DOWN, UP, SELECT, X, Y, LEFT, RIGHT, L
  and R. Every transition still completed, and each one's effect probe still
  keyed on.
- **The ending → HOME under mash** lands on DRIVERS (page 6), not HOME.
  int23 does exactly the same under the same mash, so this is a front-end
  behaviour of a press on the ending's last frames, not a regression.
- **Why mashing is safe in the blocks:**
  - In the menu's `enter` hold the CPU sits in its Tad loop and reads no
    pad.
  - In the page reload's hold `$4200` is 0, so the NMI and auto-joypad are
    off.
- **The early-press run** (`--early`) pressed A on RESULTS every other frame
  from its first lit frame:
  - the page left on its first input frame, 9 frames after the first lit
    frame;
  - the results song was already playing;
  - the ending's reload was still caught behind the black (55 frames) and
    its effects played.

**Debug mode.** **Holds.** The code, then START, goes title → HOME, a bank
reload:
- the hold is 51 black frames against int23's 4;
- the music comes 19 frames after the first lit frame, as on int23;
- the effects key on at +5 and +25.

A DEBUG race (a car bought; ROOKIE CUP 1, race_a) → RESULTS: 51 against 4,
music +15 against +15, and the effects play.

**MAX-level runs.** **Holds.** The whole chain ran at **MAX 9X**, confirmed by
the CHAMPION card reading "LEVEL MAX 9X". Every hold, music offset and effect
key-on is identical to the NORMAL run. The ending + max-modes suites pass
(§2).

**The ending → HOME → new race chain.** **Holds.**
- From HOME after the ending, RACE → ROOKIE CUP 1, the race scene arrives
  +67 frames after int23's (NTSC; +56 on PAL). That is the menu-exit block
  the owner already accepted in round 2.
- The green comes +67 later (+56 on PAL), with bank race_a (2) loaded and the
  driver PLAYING.
- 300 frames after the green with B held, the race's frame counter (501 NTSC,
  468 PAL) and the player's speed (1278 NTSC, 300 PAL) equal int23's.

## 6. Review of the changes

### 6.1 The TAD fork call and the loader-state logic

**`Tad_IsLoadingCommonAudioData`** (`tad-audio.s:1814-1835`):
- **What it does:** A8, I unknown, DB = low RAM. It reads `TadPrivate_state`
  and compares it with `WAITING_FOR_LOADER_COMMON` (`$7B`) and
  `LOADING_COMMON_AUDIO_DATA` (`$7D`). Carry out, X and Y untouched.
- **Fenced off from upstream:** it sits under `.ifdef TAD_SUPERFORGE_CHUNKS`,
  in the `.export` (`:47-49`) and the `.import` (`tad-audio.inc:563-572`), so
  the upstream build is unaffected.
- **Width at its three callers:**
  - every caller is A8 (`menu.asm:152`, `:436`; `race.asm:156`);
  - the `ldx #…` that follows each one is assembled I16, and each caller is
    I16;
  - every branch target is annotated `.a8` / `.i16`;
  - `make width-check` reports 0.
- **No false negative right after a request:** `Tad_LoadSong` sets `$7B`
  synchronously when a bank changes (`tad-audio.s:1630-1636`). So a poll
  straight after the request cannot miss the reload.

**A reload requested while one is in progress:**
- **A song in the bank being loaded:** `Tad_LoadSong` only updates
  `nextSong`. The state is below `TAD__FIRST_LOADING_SONG_STATE`, so it takes
  the early return (`:1638-1643`).
- **A song in another bank:** it sets the new bank, sets `$7B` and sends
  SWITCH_TO_LOADER. Audit-1 §4.4 measured that restart as clean.
- **The `@front_common` loop** just keeps polling until the newest bank's
  common data is in. It cannot exit early on a stale state, because it
  re-reads the state after each `Tad_Process`.
- **The menu `tick` block** acts only if a common reload is in progress. It
  then waits for `Tad_IsSongLoaded`, which is true only in `$81`/`$82`. That
  loop has the same structure as the menu `exit` loop int23 shipped. Like
  that loop, it would spin forever only if the audio CPU stopped answering;
  that is not a new risk.
- **The carry-clear `@front_load` path (EXIT TO MENU)** would hang if the
  driver were `PAUSED` (`$80`) with the menu's song already current. That
  state is unreachable:
  - the pause's EXIT TO MENU asks for `garage`;
  - `garage` is in another bank from any race song;
  - either the music tick's `Tad_LoadSong` or the enter's own call leaves
    `PAUSED` for `$7B`.

  The pause suite and my probes exercise the path.
- **Clearing `US_SONG_NEXT` in the enter** (`menu.asm:131-132`) is correct
  for every enter path:
  - the pending song is always the one the enter asks for: the pause's
    `garage` for EVENTS;
  - a sting is never still pending at RESULTS, because it loads within about
    13 frames of the flag.

### 6.2 The test-harness changes

**`play.Career.wait_scene`** (`tools/fgt/play.py:157-180`):
- **Scope of the change:** only scene 1 waits for the scene manager's phase 0
  and then settles again. Every other wait has its old timing. The race
  identity holds, so this does not perturb race timing.
- **It is sound for its purpose.**
- **A2-1, the wait can mask a hang** (see §7): the inner wait has no
  failure. If the menu never left phase 2/3, the loop would fall through
  after `max_frames` and return normally. The test would then fail later on
  whatever it asserted next, not with "the menu never ran".

**`test_forge_gt_ending.continue_`** (`tests/test_forge_gt_ending.py:157-172`):
- **It cannot mask a hang:** it waits for `US_MRELOAD == 0` and the fade to
  end, and raises after 600 frames (`:171`).
- **Its 48-frame tail matches int23's:** int23's 80-frame settle was 32
  frames of fade-out, blank and fade-in, plus 48.

**The new test** (`tests/test_fgt_audio_banks.py:374`):
- it reads a screenshot of the hold (one frame, 20 frames into the common
  data), the bank byte, the loader states and the S-DSP ENVX key-ons;
- its single-frame black check is weaker than the every-frame check here, but
  it is a direct output-region test, not a proxy.

## 7. New findings

| id | severity | finding | recommendation |
|---|---|---|---|
| **A2-1** | LOW | **`wait_scene`'s menu hold wait never fails** (`tools/fgt/play.py:172-178`). The inner `for` has no `else: raise`. A menu `enter` that hangs in its hold would let the wait return after 600 frames plus the settle, and the test would fail later with a misleading message, or, in a test that asserts nothing page-specific afterwards, not at all. No current test is known to depend on this; every suite passed with the hold ending normally. | Add `else: raise AssertionError("the menu never left its hold")` to the inner loop at the next harness touch. |
| **A2-2** | LOW | **The page-reload block depends on frame ordering.** The block at `menu.asm:427-451` assumes the music tick has already started the new song's load before the screen's fade-out ends. The music falls two levels a frame and waits `FGT_MUSIC_HOLD`; the screen falls one a frame. If the load has not started at `@blank`, `Tad_IsLoadingCommonAudioData` is clear, the block is skipped, and the reload runs under the live page. A1-1's silent menu would come back on that page, with nothing to flag it. **Measured margin:** the load starts 8-9 frames after the press, and the first black frame is 14-15, which leaves **≥ 5 frames** on NTSC, on PAL, at MAX 9X and under an early press. It would take the driver refusing the music-volume command for 5+ frames to lose it, and nothing in the front end does that today. | Accept. If it is ever touched: at `@blank`, start a still-pending `US_SONG_NEXT` before the check. |

Nothing at MEDIUM or HIGH was found. A1-5 stays deferred, as briefed: the
banks are byte-identical to `1a71690a`.

## 8. Aggregate verdict

**REMEDIATION VERIFIED.**
- A1-1, A1-4, A1-6 and A1-7 are each closed, with the evidence above.
- The audio is byte for byte round 2's, and both ROMs rebuild identically.
- Every claimed suite passes on re-run, and so do the two the implementer
  did not run (race rules: 22, region: 13).
- Races stay frame-identical to int23 on a third bank (race_c, PAL,
  0 of 4,271,076 cells) and after RESTART (0 of 378,000 × 10).
- The tightest PAL frame (WORLD GP 1) is still **292 of 312 lines**, under the
  296 bound, with 0 drops.

The two new findings are LOW and do not block shipping. The user-visible cost
of the fix is a longer black between front-end screens:
- +47 to +52 frames on NTSC, about 0.8-0.9 s;
- +39 to +44 frames on PAL.

That cost is what `FGT_FRONT_BLOCK = 1` buys, and the owner should know the
number.
