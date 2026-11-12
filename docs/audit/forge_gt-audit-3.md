# forge_gt — audit-3: validation of the remediation of audit-2

Independent validation of [`forge_gt-remediation-2.md`](forge_gt-remediation-2.md)
against the findings of [`forge_gt-audit-2.md`](forge_gt-audit-2.md) — audit-1's
findings 7 and 9, which audit-2 left open, and its own N1..N14 — plus the
owner-feedback changes made in the same period (a song for each circuit; two
rounds of work on the lead instrument's samples). I wrote neither earlier
audit and did neither remediation. No code was changed and nothing was fixed:
defects are documented here.

**Aggregate verdict: PARTIAL** — fifteen of the sixteen findings are closed,
the HIGH one (N1) among them, and nothing audit-2 had verified has regressed.
N2 is improved and not closed: the pad alone still produces frames at 98.9 %
of the frame, and the record's new worst-case figures are wrong. One new
MEDIUM finding (A1, the place badge in a pack) and three LOW. Section 10 has
the reasoning; section 9 lists the new findings.

---

## 1. What was audited

| | |
|---|---|
| tree | `~/SuperForge/.claude/worktrees/showcase-build`, branch `claude/forge-gt`, HEAD **`889f6ad8d88cdc1e2b830367cab35a7263a5387a`**, committed and clean (`git status --short` empty when I began) |
| what changed since audit-2 | the five commits after `c377b71d` (`294c526e`, `73761734`, `308dad49`, `1e7b0d0b`, `889f6ad8`): 47 files, +1,825 / −339. Read as diffs (`git diff c377b71d HEAD -- <file>`) |
| ROM | `build/forge_gt.sfc`, 4,194,304 B, md5 **`a45f798226f0d572b932919048a28dce`** — recorded at the start, `make forge_gt` a no-op on it, stamped into the log of every run below, and the md5 the tree rebuilds to after the profiling build and after each falsification plant (sections 4, 7) |
| date | 2026-11-12 |
| emulator | Mesen2 lockstep core through `vendor/machine.py` / `tests/fgt_drive.py` (`Session`, `Career`); each emulator process had its own `SF_MESEN_HOME` |
| tree integrity at the end | after the profiling build, seven plants, a control plant and the control sweep: `git status --short` shows only this report and `docs/fgt/dx_paper_cuts_audit3.md`; `git diff --stat` is empty (every tracked file is byte-identical to HEAD); `build/forge_gt.sfc` is `a45f7982…` and `make forge_gt` is a no-op on it. Each restore was `cmp`'d and the ROM's md5 checked before the next step (`falsify_all.out`, `profile.out`, `control_sweep.out`) |

Commands run (all from the worktree, `PATH` as the brief gives it):

```
python3 -m pytest tests/<module> -q -p no:cacheprovider        # 12 modules, one at a time per lane, three lanes
make width-check | tick-check | time-check | cleanroom | register | rail-registered
make microzero racer ; md5sum build/microzero.sfc build/racer.sfc
python3 <audit-2 script, unedited>   # badge_flicker, pinned_load, rescue_load, music_cut, music_stress, region_ticks,
                                     # misc2 ground, tour_race2 rescue|fade, tour_menu2   (run from copies where they write pictures)
python3 scratchpad/audit3/*.py       # my own: n1_break, n2_explore, n2_trace, badge_late, music_new, songs_check,
                                     # sliver_count, drop_sens, hud_pal, ppu_partial, region_cmp3   (named where used)
python3 tools/fgt/rescue_load.py ; SF_REGION=pal python3 tools/fgt/rescue_load.py
python3 tests/fgt_region_probe.py ; SF_REGION=pal python3 tests/fgt_region_probe.py
python3 tools/fgt/gen_audio_samples.py <scratch dir> ; tad-compiler ca65-export … (into a scratch dir) ; tad-compiler check
touch game/forge_gt/main.asm; make forge_gt FGT_DEFS="-D FGT_PROFILE"; python3 tools/fgt/vblank_probe.py (both regions); rebuilt plainly
bash scratchpad/audit3/falsify.sh F1 … F8                       # plants, last (F7 is a control)
bash scratchpad/audit3/control_sweep.sh                         # N2's sweeps on a ROM without the fix, then restored
```

Scratch files: `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit3/`
(`*.out` are the logs quoted below, `a2copy/` holds the copies of audit-2's
picture-taking scripts and `a2copy/shots/` their pictures).

Every audit-2 script I re-ran, I ran **unedited**. The brief expected edits
(a sale is now two presses; the turntable is two sprites; eleven songs). The
one script those changes touch is `softlock.py`, whose single press of Y no
longer sells anything: I did not run it, and my `n1_break.py softlock` is the
same walk with Y pressed ten times. The others either never depended on
those things or already allowed for them (`tour_menu2.py` already counted two
turntable sprites). Not re-run: `show_check.py`, `misc2.py clock | start |
corner`, `tour_race2.py pack | results` and `profile_vblank.py` — what they
measured is covered here by the tests, by `sliver_count.py` / `songs_check.py`
and by the implementer's `vblank_probe.py`.

Not done, and not inferred: real hardware; `make bare-check`; listening to
anything; re-rendering any art; building `tad-compiler` at the README's pin
(section 8b says what I used instead).

---

## 2. Test re-run

Every forge_gt module, run by me on the frozen ROM, one module at a time in
three lanes (race_rules | race_view, tuning | the rest), with my own
emulator sessions beside them — hence durations longer than a clean run's.
Summary lines verbatim.

| module | pytest summary line |
|---|---|
| `tests/test_forge_gt_frontend.py` | `======================== 24 passed in 215.44s (0:03:35) ========================` |
| `tests/test_forge_gt_race_view.py` | `======================== 24 passed in 571.94s (0:09:31) ========================` |
| `tests/test_forge_gt_tuning.py` | `======================== 16 passed in 634.32s (0:10:34) ========================` |
| `tests/test_forge_gt_race_rules.py` | `======================== 16 passed in 929.78s (0:15:29) ========================` |
| `tests/test_forge_gt_audio.py` | `======================== 5 passed in 148.95s (0:02:28) =========================` |
| `tests/test_forge_gt_region.py` | `============================== 6 passed in 38.25s ==============================` |
| `tests/test_fgt_tools.py` | `============================== 11 passed in 3.25s ==============================` |
| `tests/test_fgt_cars_convert.py` | `============================== 16 passed in 9.60s ==============================` |
| `tests/test_fgt_sky_convert.py` | `============================== 30 passed in 9.51s ==============================` |
| `tests/test_fgt_ui_convert.py` | `============================== 20 passed in 5.94s ==============================` |
| `tests/test_fgt_show_convert.py` | `============================= 60 passed in 18.70s ==============================` |
| `tests/test_fgt_tracks.py` | `============================= 44 passed in 48.71s ==============================` |

Totals: frontend 24, race_view 24, tuning 16, race_rules 16, audio 5,
region 6, tools + converters 181 (11 + 16 + 30 + 20 + 60 + 44) — the
implementer's counts. Every module exited 0; no failure, no skip, no
"collected 0 items"; the ROM's md5 was the frozen one at the start and at the
end of every module (`tests_progress_{A,B,C}.log`).

Gates (each exit 0):

```
make width-check      width_lint: 0 finding(s) across 287 file(s)
make tick-check       tick_lint: 0 NEW finding(s) across 908 file(s); 352 held by the baseline
make time-check       no_wallclock: 0 NEW finding(s) across 331 file(s); 0 grandfathered by the baseline
make cleanroom        cleanroom: swept 1448 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
                      cleanroom: clean (name tripwire only — NOT a completeness guarantee)
make register         register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction
make rail-registered  rail-registered OK: 43 rail(s) under game/ present at all 10 sites (…)
```

All six were run again after this report and the paper-cut file were written
(the tripwire reads prose): each exit 0, `cleanroom: swept 1450 text files … clean`.

Pinned kit ROMs:

```
make microzero racer        (after `touch game/microzero/main.asm game/racer/main.asm`, so both were re-assembled and re-linked from the tree as it stands; exit 0)
008b19045c002c1026f87696e9350472  build/microzero.sfc
c6021c66b674d3a88c89db16f4708c26  build/racer.sfc
```

---

## 3. Per-finding verdict

Method: for N1..N5 audit-2's own script on the new ROM, then the diff read
against the finding's recommendation, then the cited test read, and for N1,
N3, N5, N8 and N9 / N13 the test falsified (section 4). For the rest the diff and the test
or document it names.

| # | sev | remediation says | verdict | evidence |
|---|---|---|---|---|
| **9 → N1** | HIGH | fixed | **REMEDIATION VERIFIED** | Audit-2's walk, pad only (`n1_break.py softlock`): 12,000 → PICO 13 → SPORT TYRES → SPORT SPRINGS → 2,200 credits; the garage's detail row reads `YOUR ONLY CAR` where it read `Y: SELL 3900`; **ten presses of Y change nothing** — career bytes identical, battery identical, and the car then races (scene 2). Audit-2 had 6,100 credits and no car after one press. The rule is `menu.asm:1045-1054`: a slot is sold only if `mn_car_count` (`:1012-1031`, a plain count of the four slots) is 2 or more. **Tried to break it** (below the table): four cars sold down in three orders, sell-buy-sell, an armed sale carried across a cursor move, a page change, a second button and a held Y, and two fuzzers — in none of about 14,500 presses did a career that had a car reach none, and the car in use is never an empty slot. `test_the_only_car_is_not_for_sale` is audit-2's scenario and is falsified (F1). Design §3 now says what the game does. |
| **N14** | LOW | fixed | **REMEDIATION VERIFIED** | First Y: `SURE? Y: 3900`, career unchanged; second Y sells; any other button or a page change in between takes it back (the mask at `menu.asm:204-212` names every other button; `:338`, `:136`, `:1057-1067`; tried with UP, DOWN, X, B and A). The armed slot is stored as slot + 1 and compared with the cursor at the second press, so a sale armed on one slot cannot be confirmed on another (tried: armed on slot 0, DOWN, one Y → slot 1 is only armed). Y held for 200 frames is one press. The parts still go with the car; §3 says so. Asserted in `test_the_garage_fills_says_so_sells_and_the_choice_is_saved` (`test_forge_gt_frontend.py:347-356`). |
| **7 → N3** | MEDIUM | fixed | **REMEDIATION VERIFIED** for what audit-2 found — with a new finding beside it (A1) | `badge_flicker.py`, unedited, the same scripted race: `US_PLACE` changes **4** times in 6,259 race frames (audit-2: 456), reversals within 12 frames **0** (271), frames with the badge off the picture **0** (456), most changes in one second **1** (34). `fgt_race.asm:1756-1777` (a counted order becomes the place only after twelve counts in a row agree) and `fgt_hud.asm:557-563` (the cell keeps the last place's tiles until the patch lands). The badge is now readable in a pack. The test's order is its own (positions only) and its readability assertions are falsified (F2). **What it costs is A1**: in a pack the twelve-in-a-row never completes, so the badge can show a place that is seconds old; the record's "a fifth to a third of a second" is the best case I measured, not the usual one. By audit-2's own yardstick (a place wrong by more than the cars within 40–45 texels explain) it is still right: 0 frames on NTSC, 9 of 4,800 on PAL. |
| **N2** | MEDIUM | fixed, and measured | **REMEDIATION INCOMPLETE** | **What audit-2 measured is fixed.** `pinned_load.py`, unedited: the rescue frame costs 186–201 of 262 lines on NTSC (audit-2: 238–252) and 182–240 of 312 on PAL (234–297). `rescue_load.py`, unedited, SELECT every 37 / 41 / 43 frames on events 0 / 3 / 5: rescue frames 128–196 lines NTSC (was up to 238), 124–243 PAL (was up to 287); busiest frame of all 235 / 239 / 221 NTSC and 279 / 259 / 254 PAL; no frame dropped in 6 × 3,600. The implementer's `tools/fgt/rescue_load.py` gives the worst of the forty frames after the rescue as **239 of 262** and **289 of 312** on my run too — the record's figures. **But the finding was "the documented worst frame is not the worst", with frames over the 95 % the tests assert and ten lines from a dropped one — and that is still so, by the pad alone, and closer.** The streamer's first fetch now lands two frames after the rescue (`scenes/race.asm:189-212`), and when the pack is still round the car that frame is as dear as the one N2 was about. `n2_explore.py` / `n2_trace.py`, the first event, the throttle held from the lights and SELECT pressed once, no pokes: pressed 213 frames after the green the frame two after the rescue costs **259 of 262 lines (98.9 %)**, three lines from a dropped frame (audit-2's worst was 252); pressed 192 after, 257; and of the 158 timings from 104 to 261 frames after the green, **17 cost 250 or more** (over 95 %). On PAL the same press 190 or 205 frames after the green costs **301 of 312 (96.5 %)**, and 5 of 110 timings are over 95 %. No frame was dropped in any of them. The record's "busiest frame anywhere found", 239 and 289, is about the *median* of those sweeps, and its "23 lines to spare on either console" is 3 and 11. **The fix is worth having, and it is not enough.** The same sweeps on a ROM with the hold removed (plant F7, `control_sweep.sh`: this round's ROM with only the hold taken out): NTSC worst 260, **55** of 158 timings over 95 %, and **four frames dropped**; PAL worst 307, 12 of 110 over, **two dropped**. With the fix: worst 259 and 301, 17 and 5 over, none dropped. So the hold cut the over-budget presses by two thirds and took away dropped frames that nobody had measured — and left the worst frame where it was, because for some presses the frame two after the rescue is dearer than the rescue's own (the press 185 frames after the green costs 241 without the fix and 252 with it; the PAL press at 190 goes from 258 to 301, the fetch now landing on a two-tick frame). Nothing in the test suite measures a frame after a rescue (finding A2). |
| **N4** | LOW | fixed | **REMEDIATION VERIFIED** | `music_stress.py page`, unedited: through HOME → TUNE SHOP and back the screen fades 13 → 0 → 15 and the music level is **181 on every frame** (audit-2: 184 → 0 → 184). `main.asm:411-417`: the level follows brightness only while the scene manager's phase is non-zero. Asserted, strictly (`min == max == full` over 80 frames), in `test_the_music_fades_out_with_the_screen_and_is_never_cut` (`test_forge_gt_audio.py:182-195`). |
| **N5** | LOW | fixed | **REMEDIATION VERIFIED** | `music_cut.py`, unedited. The flag: 183, 157, 132, 108, 84, 58 with the voices still sounding, then the driver stops for the sting's load (audit-2: 183 on every frame, then stopped). CONTINUE on RESULTS: 164, 138, 113, 86, 36, 11, then the load (audit-2: 198 flat, then stopped). `fgt_snd.asm:126-127` and `menu.asm:1903-1904` now leave the song "waiting" for `fgt_music_tick`. Asserted by `fades_before_it_stops` in `check_race` (both whole-race tests) and in the podium test (CONTINUE); falsified (F5). Design §3's "No song is cut" now holds on every change I walked: title → menu, menu → race on all six circuits, the flag, race → RESULTS, CONTINUE, and a page reload. |
| **N6** | LOW | fixed (docs) | **REMEDIATION VERIFIED** | Design §6 now reads "the colours in CGRAM" and adds that the destination test is what makes them the files'; remediation-1 row 11 is corrected. The test is unchanged (`test_forge_gt_race_view.py:170` still indexes `cg`), which is what the sentences now say. |
| **N7** | LOW | fixed | **REMEDIATION VERIFIED** | Remediation-1 row 19 names the pause test; `tools/fgt/vblank_probe.py` is in the tree with the build steps in its docstring. Run by me on a profiling build (md5 `01a93b11…`; the shipping ROM rebuilt to the frozen md5 afterwards): the hook returns by line 252 / 253 / 254 on NTSC and 254 / 254 / 254 on PAL for its three events, no frame into the picture (section 7). |
| **N8** | MEDIUM | fixed (test) | **REMEDIATION VERIFIED** | The test compares each of the three cars with the limit of ITS OWN catalogue level at half a level's tolerance, by a measure independent of where in a speed band the car is (`test_forge_gt_tuning.py:247-299`); the docstring no longer says suspension leaves grip alone. Falsified (F6): with every car on the grip row one level above its own the test is red, and names the row. |
| **N9, N13** | LOW | fixed (test) | **REMEDIATION VERIFIED** | `check_race` asserts the two OAM blocks' order from the symbol map and, on every frame of both whole races, that no opaque pixel lies in a sliver the PPU drops (`test_forge_gt_race_rules.py:162-166`, `fgt_drive.dropped_sprite_pixels`). The 1 % frequency bar is gone. The model is conservative (section 6). Falsified at the second attempt: a reversed depth sort left it green, the player's car drawn sixteen lines higher turned it red (section 4, F3 and F8). |
| **N10** | LOW | fixed (docs) | **REMEDIATION VERIFIED** | §8 now says a long rescue leaves about half the floor wrong for most of a second and gives the bound N / 2 + 2. `tour_race2.py rescue`, unedited: the 39-texel rescue leaves 0 stale tiles on every frame; the 1,141-texel one (143 tiles) has 645–875 of ~1,500 visible tiles stale on each of the first 50 frames and the first clean frame is 62 — two later than audit-2's 60, which is the two-frame wait — against a bound of 73. |
| **N11** | LOW | fixed (test) / for the owner | **REMEDIATION VERIFIED** (the test) / **ACCEPTED-AS-STATED** (one length) | The in-frame test is parametrised over garage (models 0, 6), tune shop (6) and dealer (3), and a slot that does not hold its frame is excused only while an upload is staged (`test_forge_gt_frontend.py:243-287`). `tour_menu2.py`, unedited: all eight models in HOME, GARAGE, DEALER and TUNE SHOP stay inside x 40..99, y 119..147 over a whole turn — audit-2's numbers to the pixel. Every car is still one length on the turntable; the report hands that to the owner. |
| **N12** | LOW | fixed | **REMEDIATION VERIFIED** | `grep -rni` for the retired cup name over `tests/`, `tools/fgt`, `game/forge_gt`, the fgt features, `docs/fgt` and `assets/fgt_audio`: no hit. |

Tally: sixteen findings — fifteen REMEDIATION VERIFIED (the second half of
N11 ACCEPTED-AS-STATED), one REMEDIATION INCOMPLETE (N2). N3's closure carries
a new finding about what the fix costs and what the record now says of it
(A1).

### N1: the attempts to break the rule

`n1_break.py`; credits are poked where several cars have to be afforded, the
selling is always the pad's.

- **Sell down from four.** Garage [0, 1, 2, 3]; Y six times on every slot,
  three passes, in the orders 0-1-2-3, 3-2-1-0 and 1-3-0-2: three cars sell,
  the fourth reads `YOUR ONLY CAR` and stays — [255, 255, 255, 3], [0, 255,
  255, 255], [255, 255, 2, 255] — and the car in use is the one left.
- **Sell, buy, sell.** Four rounds of "buy one, Y four times on every slot":
  one car always left, the car in use always an owned slot.
- **An armed sale and a moved cursor.** Armed on slot 0 (`SURE? Y: 3900`),
  DOWN, one Y: nothing sold, slot 1 now armed (`SURE? Y: 5880`).
- **An armed sale and a page change.** Armed, B, GARAGE again, one Y: nothing
  sold. Armed, A (use the car, HOME), then Y Y on DEALER, TUNE SHOP and
  EVENTS: nothing changes.
- **Y with another button in the same frame**, while armed: Y + DOWN moves
  the cursor and sells nothing; Y + L, Y + X, Y + SELECT, Y + R disarm and
  re-arm in one frame — `SURE?` still showing, nothing sold. (By the code a
  plain Y after that would sell: two presses that both include Y, which is
  the rule as written. I did not press it.)
- **Y held** for 200 frames: one press.
- **Two fuzzers.** 2 × 4,000 random presses over the whole front end (random
  gaps of 1–75 frames, one press in ten two buttons at once, credits rich or
  as dealt): 4 sales, never a career with a car left without one.
  And 2 × 100 rounds that stay where cars are sold — buy a random car when
  there is room, then thirty random presses in the GARAGE, mostly Y, some
  moves, some two-button presses: 134 cars bought, **134 sold**, 2,449
  presses of Y with one car left, and the count never went under one; the
  battery equals the career at the end.

Reading the code for what a fuzzer cannot reach: the only store of "no car"
into a slot is `garage_sell`'s (`menu.asm:1082-1086`), behind the count; the
dealer only fills; `US_MARM` is cleared on every entry to a page and by every
other button; a new career starts with 12,000 credits and no car, and the
tune shop sells nothing without one, so the only state with no car is the
one that can afford the cheapest. I found no sequence of presses that ends a
career.

---

## 4. Falsification

Each plant is one changed line (`scratchpad/audit3/falsify_plant.py`, an exact
single-match replacement), applied by `falsify.sh`: check the ROM is the
frozen one, save the file, plant, `make forge_gt` (the ROM's md5 must move),
run the test, copy the saved file back, `cmp`, rebuild, check the md5 is the
frozen one again. Done last, one at a time, nothing else running
(`falsify_all.out`).

| plant | the one line | test | result |
|---|---|---|---|
| **F1** N1 | `menu.asm:1047` `cmp #2` → `cmp #1` (the count that refuses a sale is one lower: the only car is for sale again) | `test_the_only_car_is_not_for_sale` | **RED** — `assert g.sav() == before and owned(s)[0] == 0 and g.credits() == left`: the career bytes changed. (The label still read YOUR ONLY CAR — the detail row has its own count, which I did not plant — and the second of the three presses sold the car: the test fails on what was done, not on what was written.) |
| **F2** N3 | `forge_gt.inc:151` `FGT_PLACE_HOLD = 12` → `0` (a counted order goes to the badge at once) | `test_the_badge_is_the_running_order_measured_along_the_circuit`, both events | **RED**, both — `the badge changed 20 times in one second (97 in all)` and `… 17 times in one second (114 in all)` |
| **F4** a song for each circuit | `main.asm:461` `Song::race_e` → `Song::race_b` (the mountain road has the city's song again) | `test_every_screen_and_every_circuit_plays_its_own_song` | **RED** — `songs in memory by circuit: … {1: {'race_b'}} != {1: {'race_e'}}` |
| **F5** N5 | `forge_gt.inc:159` `FGT_MUSIC_STEP = 2` → `15` (a waiting song silences the old one in one frame: a cut) | `test_a_podium_pays_the_purse_and_opens_the_next_event`; `test_the_music_fades_out_with_the_screen_and_is_never_cut` | **RED**, both — `at the flag the music went [(183, 0), (183, 0), … (203, 5), …]` (the level never moved before the voices stopped); `the menu's song was stopped at frame 0 with the level at 181 of 181`. The podium test stops at the flag's assertion, so its CONTINUE assertion — the same helper — was not reached. |
| **F6** N8 | `fgt_race.asm:314` `adc #FGT_OFF_GRIP` → `adc #(FGT_OFF_GRIP + (1 << 5))` (every car corners on the grip row one level above its own) | `test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose` | **RED** — `stock: sliding, the path pulled 0.0388; grip level 3 is 0.0366`. 0.0388 is the next level's limit to four places: the measure reads the table row the car is on, and half a level is enough to tell one row from the next. |
| **F3** N9 / N13 | `fgt_cars.asm:516` `bcc @place` → `bcs @place` (the depth sort reversed: cars go into OAM farthest first, so on an over-full line the PPU drops a far car and not the top of the nearest) | `test_a_podium_pays_the_purse_and_opens_the_next_event` | **GREEN** — `1 passed in 120.96s`. No opaque pixel landed in a dropped sliver (below the table). |
| **F8** N9 / N13, again | `fgt_cars.asm:232` `lda #FGT_CAR_LINE` → `lda #(FGT_CAR_LINE - 16)` (the player's car drawn sixteen lines higher: its body, not the empty top of its box, on the crowded lines) | the same test | **RED** — `3255 opaque sprite pixels dropped (266 frames over 34 slivers)` |
| **F7** (a control, for A2) | `forge_gt.inc:154` `FGT_STREAM_HOLD = 2` → `0` (N2's fix removed) | `test_forge_gt_region.py` (6 tests); `test_select_puts_the_car_back_on_the_line_and_never_gains_ground`; `test_a_car_pinned_against_a_barrier_is_put_back_on_the_racing_line` | **GREEN**, all three (`6 passed`, `1 passed`, `1 passed`) — as predicted: nothing in the suite notices the fix is gone. The implementer's tool does: `rescue_load.py` on that ROM gives 253 / 248 / 251 / 238 / 240, on the rescue frame itself (audit-2's 252 / 248 / 250 / 238 / 239). |

Seven plants and a control. Five of the suggested tests went red at the first
plant, each for the reason its name gives. **The dropped-pixel assertion did
not.** F3 reverses the cars' depth sort, so that on an over-full line the
sprite the PPU drops belongs to the farthest car on it and not to the
player's — and the whole race still passed. `drop_sens.py` shows why: on
every over-full line of that race (38 slivers, picture row 169, seven frames)
ten sprites share the line and only three of them have any opaque pixel on
it (one rival's pair with 15 each, another's sprite with 2 or 3); the line
runs through the empty top rows of nearly every box. Renumbered four ways —
farthest first, each car's own sprites reversed, the player after the rivals,
everything reversed — the sprites on those lines lose 0 opaque pixels each
time. So the assertion is real but, in the race it runs on, thinly exercised:
it does not notice most mistakes in OAM order. (The order the design names —
effects in front of cars — has its own structural assertion beside it.) It
does fail when a car's BODY crosses a crowded line: F8 draws the player's car
sixteen lines higher and the test is red with 3,255 opaque pixels dropped on
266 frames. A fault in the game can make it fail; not every fault that should.

After every plant the file was copied back and `cmp`'d identical and the
rebuilt ROM returned to `a45f798226f0d572b932919048a28dce`. The profiling
build (section 7) and the control sweep (section 3, N2) went through the same
save / restore.

---

## 5. Regression check of what audit-2 had verified

The remediation touched the race kernel (rescue hold, running order), the
HUD, the race scene's tick, the music, the menu and the showroom's tests
after audit-2 read them. Re-run, all with audit-2's scripts unedited unless
said:

| audit-2 verified | re-run | result |
|---|---|---|
| PAL / NTSC tick-for-tick identity (§4 of the design) | `region_ticks.py` on events 2, 0, 3 × pads B and B + RIGHT, each region; compared by my `region_cmp3.py` (audit-2's comparison with `CF_PROG` and the badge split out) | **Holds.** 6 × 1,418 common ticks: every car's position (whole and fraction), heading, travel direction, speed, waypoint, lap, surface, stuck and lost counters and finishing place, and the race phase, are identical at every common tick — **0 differences**. `CF_PROG` differs on ~1,225 ticks of each run (as before: it is measured on a different tick). The badge (`US_PLACE`) differs on 13 and 11 ticks of two runs and none of the other four (audit-2: 59–142), by up to 4 places for a tick or two: the debounce counts once a frame, so it settles on a different tick on a 50 Hz console. Nothing the race decides reads it before the flag (`fgt_race.asm:1722-1723`, `:1779-1782`: once the player is home the place is the finishing order, undebounced; that is what the sting and the results use). No frame dropped in the twelve runs. |
| the HUD on a PAL two-tick frame (new this round: speed digits, rev bar, corner arrow and minimap dots are not redrawn on it) | my `hud_pal.py`, PAL, 1,500 frames of scripted driving in the full grid, the OAM shadow of the HUD's block read every frame | **Holds.** On all 300 two-tick frames the block is byte-for-byte the frame before's; no HUD sprite is hidden or moved on one. HUD sprites shown per frame 16–19 on either kind of frame. (The run also showed the corner arrow blinking off for single frames on both consoles — not from this change; finding A3.) |
| rescues never gain ground | `misc2.py ground` | **Holds.** SELECT on the grid loses 26 texels on every circuit; 90 rescues at speed over the six circuits each lose at least 12.7 texels along the line (the same figures as audit-2's). |
| SELECT mashed (new: could the stream hold starve the floor?) | my `n2_explore.py mash`: SELECT every 2 and every 3 frames for 900 frames, both regions | The car stays on its waypoint (a rescue of a car standing on the line does not step back again), 450 / 300 rescues, no frame dropped, and the Mode 7 map matches the world during the mashing and two seconds after. The hold cannot strand the picture. |
| the fade-in on a grid not facing north | `tour_race2.py fade` (events 1, 3, 4, 5; pictures in `a2copy/shots/sheet_fade_e*.png`, looked at) and the test | **Holds.** On the 90° and 270° grids the first lit frame already has the road running up the screen, six cars and the whole HUD; the last faded frame is the first full frame, dimmer. |
| no stray sprites after a race | my `songs_check.py`, four finishes (1st, 4th, 3rd, 6th) | **Holds.** RESULTS 0 sprites, EVENTS 0, HOME 2 (the turntable's pair) every time. |
| the music is never left quiet | `music_stress.py`, all seven parts | **Holds.** After 40 mashed page changes, A on EVENTS 2..30 frames into its fade-in, START mashed every 2, 3 and 5 frames from power-on, 100 pause toggles, START mashed through the flag and RESULTS, and all six circuits' menu → race: `US_MVOL` 255, the queue empty, the driver playing the right song, peak level what an undisturbed run of that song shows (181 title and menu, 183 / 186 / 169 / 209 / 174 / 176 for the six race songs). In the six menu → race changes the level never rose inside the fade. |
| …and the rewritten `fgt_music_tick` treated as new code | read (below); my `music_new.py` | **Holds.** `music_new.py` presses things while a song is WAITING, the new state: A on RESULTS 0..30 frames after the scene change to it (the page ignores a press during its fade-in — nine timings on NTSC and four on PAL were not taken and were pressed again; from 20 frames on it is taken, with the page's own song barely started), CONTINUE then A on EVENTS 1..17 frames later (the menu's song waiting or half loaded when the race's is asked for; seven timings on each console), CONTINUE then B and a backdrop reload (six timings, NTSC). After every one the audio CPU's memory holds exactly the song the driver names and the screen should have, `US_MVOL` 255, level 15, nothing waiting, and the peak level that song shows undisturbed (181 menu, 183 the first race song). None was left quiet, silent or on the wrong song. |
| the turntable in all four pages | `tour_menu2.py` | **Holds** — N11's row above. Pictures looked at (`a2copy/shots/sheet_dealer_m3.png`): the car stands on the deck, inside its frame, at all eight steps. |

**`main.asm` `fgt_music_tick` (`:383-455`), read with the width discipline in
mind.** Entry A16 / I16 by contract and at its one call site (`:521`). One
`sep #$20` at the top; every label inside (`@nowait`, `@rise`, `@send`,
`@out`) is annotated `.a8 .i16` and every arrival at each is in A8. The
level arithmetic is all 8-bit: `sec / sbc #FGT_MUSIC_STEP / bcs` clamps at 0;
`asl ×4 / clc / adc` is level × 17 and 15 × 17 = 255 does not carry. The one
A16 window (`rep / and #255 / tay / tax / sep`) masks whatever B held before
it reaches X and Y. `pha / pla` round the store of the waiting song are both
in A8 (one byte each); `phy / ply` round `Tad_QueueCommand` are both I16, and
`ply` leaves the carry the `bcc` reads. `Tad_LoadSong` and `Tad_QueueCommand`
are called A8 / I16 with DB = 0, as the driver's API asks. The two new table
reads (`menu.asm:1784-1793`, `race.asm:137-145`) widen to A16 to mask the
track byte's neighbour, `tax`, and return to A8 before the byte load — the
`tax` crosses no width mismatch. `make width-check` is clean. No finding.

What "a waiting song" can go wrong with, by reading: the waiting slot is one
byte, so a second request overwrites the first (CONTINUE, then A on EVENTS
inside the eight frames: the race's song wins, which is right). A scene's
own request at enter (`Tad_LoadSongIfChanged`, `menu.asm:83-94`,
`title.asm:27-28`, `race.asm:145`) could be overridden by a song still
waiting — but every waiting song is loaded within eight frames of being
asked for, and the nearest scene change is fifteen frames of fade away. A
pause cannot happen while a song waits in the race (the only request there
is the flag's, and pause is refused once the player is home,
`fgt_race.asm:556-557`). I could not construct a wrong song or a stuck level
by reading, and did not produce one on the emulator.

---

## 6. Test-surface check of this round's tests

Read against three questions: does it assert on the output it names; against
something the engine did not compute; across the state cycle its name claims.

| test | verdict | notes |
|---|---|---|
| `test_the_only_car_is_not_for_sale` (`test_forge_gt_frontend.py:375-421`) | **sound** | VRAM text (`YOUR ONLY CAR`, no `Y: SELL`, no `SURE?`), the career bytes in work RAM and on the battery after three presses, and the race scene entered; then a second console where a second car makes the first saleable and the remaining one is labelled the only car again. The scenario's premise is asserted from the catalogue (`would < cheapest`), so a price change that makes it moot fails loudly. One thing it does not press: Y on the car that is left after the sale (it reads the label only). My runs do. Falsified (F1). |
| `test_the_garage_fills_says_so_sells_and_the_choice_is_saved` (the N14 part) | **sound** | Arm, disarm by UP, re-arm, sell; the save unchanged until the second press; an empty slot pressed twice. |
| `test_the_badge_is_the_running_order_measured_along_the_circuit` (`test_forge_gt_race_view.py:351-476`) | **sound for what it names; blind to A1** | **Is the order independent of the engine's lap and waypoint now? Yes.** Each car's nearest point of the line is found from its position on the grid and followed frame to frame within ±8 points; a wrap is a lap; the arc is to its own projection. No `LAP` or `WP` enters the order (the *pad* still steers by the engine's waypoint, which is the driver, not the oracle). Readability: `blank == 0` over every frame from the green, at most four changes in any 60 frames, at least two changes. But "clear" was widened from 40 to 64 texels and the places required fell from four to three, and inside that band any place between `lo` and `hi` passes for any length of time — so a badge that is seconds stale in a pack is green by construction. Falsified for the flicker (F2). |
| `fgt_drive.dropped_sprite_pixels` + `check_race` (`fgt_drive.py:207-246`, `test_forge_gt_race_rules.py:162-166`) | **sound and conservative; thinly exercised** | See below, and section 4 (F3, F8). |
| `fades_before_it_stops` (`test_forge_gt_race_rules.py:125-137`) at the flag and on CONTINUE | **sound** | **Does it tell a fade from a cut? Yes.** It needs four or more frames before the voices stop, at least four distinct levels in them, never rising, and the last at most a third of the first. A cut is one level and then silence: false on two counts. A rest in the music inside the window can only make it fail, not pass. It reads the DSP's voice volume registers — the output. Falsified (F5). |
| `test_the_music_fades_out_with_the_screen_and_is_never_cut` (the N4 part) | **sound** | The level on each of 80 frames of a backdrop reload must equal the level before it exactly. |
| `test_every_screen_and_every_circuit_plays_its_own_song` (`test_forge_gt_audio.py:221-280`) | **sound** | Section 8a. Falsified (F4). |
| `test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose` | **sound** | **Does it fail for a grip level one out? Yes** (F6). The limit is the catalogue's for each car's own level; the tolerance is half the step between two levels; the measure (turn of the path × the band's centre speed) is the table's own construction and does not move with the speed inside a band. A car that never slides is skipped (`continue`), silently: if a change stopped the stock car sliding, `stock["slid"] > 0.5` would catch it, but for the other two cars "never slid" would pass unremarked. |
| `test_the_turntable_turns_through_every_stored_angle_inside_its_frame` | **sound** | Four page / model cases; the silent skip audit-2 noted is now an assertion unless an upload is staged. |
| `test_forge_gt_region.py` (cited by the remediation for N2) | **unchanged, and does not measure what N2 is about** | The file has no diff since audit-2. It asserts the start (295 of 312 on PAL, a line and a half under its bar) — which the HUD saving of this round is what keeps green — but no rescue. See A2. |

**Is `dropped_sprite_pixels` a faithful model of what the PPU drops?** It is
a conservative one, and nothing it leaves out occurs in this game today.

- *The drop order* (highest-numbered sprite on the line first, stop at 34
  slivers) is the hardware's time-over rule and the game's own PPU test shows
  it on the emulator.
- *A partly covered sprite.* The function counts every pixel of it on that
  line as dropped. The PPU does not: my `ppu_partial.py` (the method of the
  game's PPU test — sprites written into the OAM shadow on the menu, the
  picture read back) puts a 32-pixel sprite at the lowest number with
  sixteen 16-pixel sprites after it, 36 slivers: the large sprite's **two
  leftmost columns are drawn** and two are dropped. So the function
  over-counts by the columns the PPU still fetches. Conservative, not wrong —
  and in the three races I counted there was no partly covered sprite at all
  (the 38-sliver lines drop exactly one whole four-sliver sprite).
- *The tile-row arithmetic* is the hardware's: a large sprite's tile for
  column c, row r is the name bit kept, the high nibble + r and the low
  nibble + c each wrapping within its own nibble —
  `(t & 0x100) | ((t + r * 16) & 0xF0) | ((t + c) & 0x0F)` — and a 4bpp tile's
  row is planes 0/1 at bytes 2r, 2r + 1 and planes 2/3 at 16 + 2r, 17 + 2r.
  The 512-tile read assumes OBSEL's name-select is 0, which is what
  `fgt_cars.asm:202` writes (`(3 << 5) | 2`).
- *Left out:* vertical flip (the row would be mirrored; `Session.oam()` does
  not even decode the bit), sprites that wrap from the bottom of the frame
  onto its top lines, and the PPU's other limit of 32 sprites a line. My
  `sliver_count.py` counted all three on every frame of three races: **0, 0
  and 0**. They are omissions that do not bite today; a vertically flipped
  race sprite would make the function read the wrong row without saying so
  (finding A4).
- *Can a fault in the game make the assertion fail?* Yes — but not every fault that ought to. Section 4: a reversed depth sort (F3) leaves it green, because on this race's over-full lines seven of the ten sprites are transparent on that line; the player's car drawn sixteen lines higher (F8) turns it red.

---

## 7. Claims check

The numbers and statements in `docs/fgt/design.md` that changed this round.

| claim | verdict | how |
|---|---|---|
| §5 busiest frame at the start: NTSC 232 of 262 (88.5 %), PAL 295 of 312 (94.6 %), both asserted under 95 % | **verified** | My run of `tests/fgt_region_probe.py` under each region: `worst_lines` 232 and 295, 0 dropped, 620 ticks and 630.0859375 texels in five seconds on both. The bar is 296.4: the PAL figure is a line and a half under it, as §8 says. |
| §5 "Busiest frame anywhere found: the frames after a rescue — NTSC 239 of 262 (91.2 %), PAL 289 of 312 (92.6 %); none dropped. The rescue moved onto every tick phase" | **verified as measured; not the busiest that can be found** | `tools/fgt/rescue_load.py` on my machine: NTSC 238 / 235 / 239 / 231 / 229 for the five nudges, each two frames after the rescue, dropped 0; PAL 289 / 245 / 238 / 245 / 247, dropped 0. The tool measures what it claims: audit-2's pinned-car scenario, the cost of each of the forty frames after the first rescue, from the same stamp the tests read. Its five nudges do walk the rescue across the ticks; they are still one place on one circuit. My sweeps (`n2_explore.py`), the throttle held from the lights and SELECT pressed once, no pokes: on the first event, every timing from 104 to 261 frames after the green on NTSC — worst **259 of 262 (98.9 %)**, 17 of 158 over 95 %, most of the rest 230–247; 110 timings from 122 to 231 on PAL — worst **301 of 312 (96.5 %)**, 5 over 95 %. Always the frame two after the rescue (on PAL, when that is a two-tick frame). On the oval (event 2) a coarser look found 244 and 291. With three or four rivals put one tick from their own rescue on the same frame (a poke): 258 and 302 — about what the plain press costs. No frame dropped anywhere. |
| §5 / §8 "23 lines to spare after a rescue on either console" | **overtaken** | by the row above: 3 lines on NTSC and 11 on PAL in the worst I found. "Two cases bound it" (§5) is not so: the rescue is not bounded by what was measured. |
| §5 zero dropped frames | **verified, and further** | 0 dropped in every run of the shipping ROM in this audit: the two whole-race tests, 6 × 3,600 frames of SELECT every ~40, the twelve region runs, the ~490 sweep points, 2 × 900 frames of SELECT mashing on each console. (The control ROM without N2's fix dropped six frames in 268 presses: N2's row.) |
| §5 sprite slivers: over 34 on about one frame in a thousand of the scripted podium race, 38 at most; opaque pixels in the dropped slivers 0, asserted on every frame | **verified** | `sliver_count.py`, every frame, the test's own function: 7 of 6,604 race frames (0.11 %), most 38, all on picture row 169, 0 opaque pixels. The same race with twelve coasting frames in it: 68 frames (1.03 %), rows 169–171, most 38, still 0 opaque pixels. At 80 % pace (a 5th place): never over 32. The rate is one race's; the zero is what the test now asserts. |
| §5 the race's VBlank work ends by line 254; tool `tools/fgt/vblank_probe.py` | **verified**, and the tool measures what it claims | `touch game/forge_gt/main.asm; make forge_gt FGT_DEFS="-D FGT_PROFILE"` (md5 `01a93b1148767171c30fed2684a62874`), then the tool under each region: latest scanline the NMI hook returned on — NTSC 252, 253, 254 for events 0, 3, 11 (one frame of 7,200 at 254, 13 at 253); PAL 254 on all three; "frames that ran into the picture" 0 on both. It drives three events for 2,400 frames each with the tests' driver and SELECT every 400, reads the stamp the profiling build writes at the hook's exit, and exits non-zero on a build without stamps — run on the shipping ROM first it said "no stamps: this is not a profiling build", exit 1. Rebuilt plainly afterwards: `a45f7982…`, the frozen ROM. One thing it cannot tell you: its rescues are every 400 frames at whatever moment that is; on the costly rescue of N2's row the hook returned on line 250, ten lines later than its usual 240 — still inside VBlank. |
| §2.4 "the effects' OAM block is in front of the cars'" | **verified** | Symbol map: effects 24..27, cars 28..63; asserted in `check_race`. |
| §3 the garage: asks twice; the only car never for sale | **verified** | N1 and N14 above. |
| §3 "No song is cut" and its three rules | **verified** on every change walked | N4, N5, section 5. |
| §3 "A song for each circuit" | **verified** | Section 8a. |
| §3 "[the badge] follows a pass by a fifth to a third of a second, and a place held for less than that is never shown"; §8 the same | **wrong as a general statement** | `badge_late.py` (section 9, A1): the quickest follow I measured is 19 frames on NTSC (0.32 s) and 18 on PAL (0.36 s) — the top of the stated range is the floor. The median over the passes of two pack races is 0.5 s; passes that took 2, 7 and (never) seconds exist; places truly held for about a second were never shown. |
| §8 "17 lines spare on PAL and 23 on NTSC in the worst cases found" | **overtaken for the rescue** | as above. |
| §8 "No frame has been seen dropped in any run" | **consistent with mine** | 0 in all of them, on the shipping ROM. The margin it rests on is three lines (N2). |
| §8 the floor after a rescue: N tiles → up to N / 2 + 2 frames; about half the floor wrong for most of a second after a long one | **verified** | N10's row: 143 tiles, first clean frame 62, bound 73; 645–875 of ~1,500 tiles on each of the first 50 frames. |
| §8 "The floor tests wait exactly the bound after a rescue, and no longer" | **not what the test does** | `test_forge_gt_race_rules.py:737` waits a fixed 40 frames after the pinned car's rescue, whatever the jump. Harmless (the jump there is short), but it is not "exactly the bound". |
| remediation-2, N2: "on a two-tick frame the HUD sprites that only follow the picture now keep last frame's state — 295" | **verified** | `fgt_hud.asm:412-423`; `hud_pal.py` (section 5); the probe's 295. |
| remediation-2, N2 "where to look": `test_forge_gt_region.py` | **misleading** | That file did not change and holds no rescue (A2). |

---

## 8. The owner-feedback changes since audit-2

### (a) A song for each circuit

- **The table** (`main.asm:460-463`): `race_a, race_e, race_b, race_c,
  race_f, race_d` for circuits 0..5, with a build-time assert that there are
  six circuits. It matches the README's table (SUNSET BAY `race_a`, PINE
  RIDGE `race_e`, NEON HARBOR `race_b`, RED MESA `race_c`, SAKURA RING
  `race_f`, GRAND CIRCUIT `race_d`) and the test's `CIRCUIT_SONG`.
- **Both places that read it.** `menu.asm:1784-1793` (the menu asks for the
  song as it leaves: the track byte masked, the table read, id + 1 left
  waiting) and `race.asm:137-145` (the race's backstop,
  `Tad_LoadSongIfChanged`). No third reader: `grep` for `Song::race_` finds
  only the table.
- **The test** reads the audio CPU's 64 KB for each song's bytes as the
  export holds them (cut out of `tad_audio_data.bin` by the export's own
  offset table), and requires exactly one song present — the screen's. **Is
  that sound?** Yes: a song's data is loaded over the last one's, so two cannot both be
  found whole (in every reading I took, here and in `songs_check.py`, exactly
  one was); the
  helper asserts the eleven blobs are distinct and longer than 64 bytes; and
  on the circuits it also requires three voices sounding, so "loaded and
  silent" fails. It
  reads where the music lives. It is a destination test in the kit's sense.
  Falsified (F4).
- **Does every song play where the design says, including the three no test
  reads?** `songs_check.py` (finishes forced by writing laps; the audio
  CPU's memory read as the test reads it, and the driver's own song id):

  | | in the race | after the flag | RESULTS | after CONTINUE |
  |---|---|---|---|---|
  | event 0, 1st | `race_a` | **`win`** (id 7), 5 voices | **`results`** (id 9), 6 voices | `garage`, level 181, `US_MVOL` 255 |
  | event 0, 4th | `race_a` | **`lose`** (id 8) | `results` | `garage` |
  | event 4 (RED MESA), 3rd | `race_c` | `win` | `results` | `garage` |
  | event 7 (SAKURA RING), 6th | `race_f` | `lose` | `results` | `garage` |

  The sting is `win` for places 1–3 and `lose` for 4–6
  (`fgt_snd.asm:114-127`; the place it reads is the finishing order, not the
  debounced badge). And from `music_stress.py events`, the driver's song id
  on the six circuits: 3, 10, 4, 5, 11, 6 — the table.

### (b) The audio project

- **Ids unchanged: verified.** `git diff c377b71d -- assets/fgt_audio/export/tad_audio_enums.inc`
  shows `LAST_SONG_ID` 9 → 11 and two added lines, `race_e = 10` and
  `race_f = 11`; no other line. In `fgt.terrificaudio` the diff is additions
  only: four instruments appended after the last existing one
  (`lead_saw_round`, `lead_pulse_round`, `brass_round`, `lead_saw_quick`) and
  two songs appended after `results`. `sound-effects.txt` has no diff. The
  28 older samples have no diff.
- **The 32 samples regenerate byte-identical: verified.**
  `python3 tools/fgt/gen_audio_samples.py <scratch>` → 32 wav files, each
  `cmp`-identical to the one in `assets/fgt_audio/samples/`, none extra.
- **The export reproduces from the project: verified, with one caveat.**
  Audit-2 could not check this. There IS a `tad-compiler` on this machine
  (`~/src/terrific-audio-driver/target/release/tad-compiler`, also copied at
  the main checkout's `tools/tad/`; version 0.3.0). `ca65-export` with the
  README's arguments, written to a scratch directory, gives
  `tad_audio_data.asm`, `tad_audio_data.bin` (42,863 B) and
  `tad_audio_enums.inc` **byte-identical** to the three checked in, and
  `tad-compiler check` says "Project is valid and will fit in audio-RAM".
  The caveat: that binary is built from commit `b314570`, not the README's
  pin `822164b` (which is not an object in that clone). I did not build the
  pin: it means fetching third-party source. Identical output from a
  neighbouring build is strong evidence, not the README's exact claim.
- **Provenance statement, read against the generator.** The statement
  (`README.md:8-15`: no sampled, recorded, downloaded or ripped audio; every
  wav computed by the generator; no melody, bass line, progression-with-
  melody, drum signature or sample taken from any game or recording) is
  still literally true of what is in the tree. The four new functions
  (`gen_audio_samples.py`: `bloom`, `bloom_upper`, `soft_front`, and the
  `lead_saw_round` / `lead_pulse_round` / `brass_round` / `lead_saw_quick`
  voices) are sums of sines: harmonic amplitudes from a formula (1 / h^1.5
  to twelve partials; a 25 % pulse's series with the same tilt; the old
  brass with a lower filter), under an envelope made of four breakpoints
  joined by cosines. No array of sample data, no file read. No audio file
  that is not this project's own render is tracked (no `.spc`, `.brr`, or
  module file anywhere in the tree).
- **The reference, read critically.** The README says how the last pass was
  informed: one lead sample of "a reference racing soundtrack of the period"
  was measured — the sample statically, single notes on a DSP emulator, two
  tracks played from their snapshots with the registers logged. What crossed
  from that measurement into this tree, by the README's own table and the
  generator's constants:
  1. *an envelope shape* — speak, sag, bloom over 16 cycles (`BLOOM_SHAPE`:
     72 % at 9 % of the front, 58 % at 40 %, full at the loop). The
     reference's own figures (90 % at 1.9 ms, 49 % at 16 ms, 90 % at 26 ms at
     one pitch) are different numbers; the README says the front was
     deliberately made softer;
  2. *the layout of the sample* — a multi-cycle front and a short loop
     (16 + 1 against the reference's 18 + 4);
  3. *three vibrato figures* — 16 cents, 3.4–3.8 Hz, starting 228–233 ms in,
     against the reference's 15–19 cents, 3.5 Hz, 232 ms. These are matched
     closely, and are the nearest thing here to a copied number;
  4. *echo settings*, from the earlier research (80–128 ms, quiet, a little
     feedback), stated as a region rather than a value.

  All four are technique: an articulation, described in a handful of
  parameters, re-synthesised from formulas. None is a waveform, a note or a
  pattern, and the README says the held tone was left alone (its spectral
  slope was already this project's). I see nothing that is more than
  technique. What I would tell the owner plainly: the lead's articulation is
  now modelled, on purpose and at the owner's pointing, on one particular
  soundtrack's lead instrument, to within a few per cent on the
  vibrato; that is ordinary practice, it is disclosed in the README, and the
  reference is not named anywhere in the tree (the tripwire is clean). It
  also means somebody on this project held that soundtrack's snapshots and
  an extraction of its sample to measure them; those are not in the tree, and
  I cannot see where they are.
- **The name tripwire: clean** (section 2).
- **I cannot listen.** Nothing here says what any of it sounds like. The
  README says nobody has yet heard the soft front either. Mechanical facts
  only: all eleven songs load and sound where they should (8a); peak voice
  levels are 181 (title, menu), 189 (results), 203 / 196 (the stings) and
  169–209 (the race songs).

---

## 9. New findings

HIGH = wrong behaviour a player would hit, a false claim, or a test that
cannot fail. MEDIUM = real but contained. LOW = polish. As audit-2 did, where
a false sentence in the record has no player-facing consequence I have rated
the consequence and say so.

| # | sev | finding | evidence | action |
|---|---|---|---|---|
| **A1** | MEDIUM | **In a pack the place badge can be seconds stale, and the record's "a fifth to a third of a second" is the best case, not the rule.** The fix for N3 shows a newly counted order only after twelve counts in a row agree. Where cars run within a length or two of each other the raw count changes every few frames, twelve in a row do not come, and the badge keeps the place it had. Introduced by this round's fix; the price of a badge that no longer flickers. | `badge_late.py`: my own order from positions alone, **no tolerance**, against the badge's tiles on screen. *Through the field, event 0:* NTSC — 5 real passes (a change of the true place that then holds 45 frames) shown after 19, 29, 30, **127 and 418** frames; the badge differs from the true place on 350 of 4,800 frames, for up to **260 frames (4.3 s)** at a stretch, by two places on 151. PAL — 11 real passes: shown after 18, 24, 37, 53, 107 frames, two were already showing, and **four were never shown** (4TH, 4TH, 2ND, 4TH, each truly held for 0.9 s or more: the badge went 6-5-3-1-3-5 and never read 2ND or 4TH); wrong for up to **266 frames (5.3 s)**, by two places on 227 frames. Counting cars within a car length (16 texels) as level: still wrong for up to 92 frames (1.5 s) NTSC and 75 (1.5 s) PAL, by two places on 17 and 48 frames. At 40 texels: 0 and 9 frames — audit-2's yardstick, which is why its measure and the test stay green. *One sample of the long run:* frames 1,608–1,699, truly 3RD with two rivals 16–32 and 2–16 texels behind; the raw count reads 3 on every sample and changes 27 times in those 92 frames; the badge reads 5TH throughout. *Clean one-on-one passes* (event 0 with a slower car; event 3 on PAL): 24, 29, 28, 20 frames — 0.40–0.56 s. Nothing I measured was quicker than 0.32 s. The raw count equals the true place on 4,405 of 4,800 frames and the badge on 4,449: on average the badge is as right as it was, and readable; it is the tails that grew. `fgt_race.asm:1756-1777`; design §3 and §8; the test's 64-texel band (section 6). | Either say what is true in §3 / §8 (a clean pass shows in a third to a half of a second; in a pack the badge can hold a place for several seconds; a place held for a second may never be shown), or use a filter that cannot starve — the place counted most often over the last N, or a dead band on DISTANCE rather than a run of agreeing counts — and put a lateness assertion in the badge test. |
| **A2** | MEDIUM | **What is left of N2: the frame two after a rescue is still within three lines of a dropped one, the record's "busiest frame anywhere found" is beaten by an ordinary press of SELECT, and no test measures any of it.** (Not a new defect — N2, not yet closed — listed here so that it has an action.) | N2's row has the measurements: the first event, the throttle held from the lights, SELECT once — **259 of 262 lines (98.9 %)** on NTSC at the worst of 158 timings and over 95 % on 17 of them; **301 of 312 (96.5 %)** on PAL and over 95 % on 5 of 110; no frame dropped. A frame by frame trace of the NTSC press 192 frames after the green (`n2_trace.py`): the rescue frame 203 lines, the next 203, the one after **257**, then 234, 189 — the map streamer coming back on top of a cars' redraw that has not settled, with rivals 10 to 98 texels from the car. The profiling build's stamps say where the lines go on that frame: 30 before the tick starts (20 on an ordinary frame — the VBlank before it had more to upload and ran to line 250), kernel 75, **map streamer 52** (1 on an ordinary frame), **cars 86** (75–79), HUD 9, effects 5. The cars' redraw is at 86 on all four frames from the rescue on, not "83, then 75": with the pack that near it has not settled when the streamer comes back, which is the assumption `FGT_STREAM_HOLD = 2` rests on (`scenes/race.asm:189-195`). On PAL the same frame is a two-tick one: kernel 129, streamer 52, cars 81. The record's §5 row ("busiest frame anywhere found … 239 … 289"), its "two cases bound it … 23 on either console" and §8's "23 on NTSC" are measurements of one place on one circuit. `tests/test_forge_gt_region.py` — the file the remediation report points at for N2 — did not change and contains no rescue; `check_race`'s 95 % bar sees only whole races without one. **Control plant F7** (section 4): with `FGT_STREAM_HOLD` set to 0 — the fix removed — no test goes red: the region module (6 passed), the SELECT test and the pinned-car test all pass, on a ROM that drops frames (N2's row). | Put the rescue in a test: the region probe (or `check_race`) pressing SELECT at a handful of offsets on both consoles and asserting the forty frames after it, as `tools/fgt/rescue_load.py` already measures them. Re-state §5 / §8 with the figures above. If the margin matters, the cars' redraw two frames after a jump is the next thing to spread. |
| **A3** | LOW | **The corner arrow blinks off for one frame whenever its grade changes** — the hide-while-the-patch-uploads that N3 removed from the badge is still in `fgth_arrow`. Not introduced this round; the earlier audits did not flag it. | `hud_pal.py`: OAM 17 shown, hidden for one frame, shown again 9 times in 1,500 NTSC frames and 12 times in 1,500 PAL frames of ordinary driving. `fgt_hud.asm:819-821` (`bne @hide ; its tiles land next VBlank`). | The badge's fix: keep the old tiles up until the new patch has landed. |
| **A4** | LOW | **`dropped_sprite_pixels` leaves three things out of its model of the PPU** — vertical flip (the row read is not mirrored; `Session.oam()` does not decode the bit), sprites that wrap from the bottom of the frame to its top, and the 32-sprites-a-line limit (which drops the HIGHEST-numbered sprites, the opposite end). None occurs in the game as it stands (0 / 0 / 0 over three races, `sliver_count.py`), so the assertion is sound today; a later sprite that flips vertically would be read wrong without a word. | `tests/fgt_drive.py:156-169`, `:207-246`; section 6 | Assert the three absences where the function is used (one line each), or model them. |
| **A5** | LOW | **Three sentences that are not quite what is there.** (a) Design §8: "The floor tests wait exactly the bound after a rescue, and no longer" — the test waits a fixed 40 frames. (b) Remediation-2, N2, "where to look": `test_forge_gt_region.py` — unchanged, no rescue in it (see A2). (c) `assets/fgt_audio/README.md` says the export was built at the pin; on this machine it reproduces byte for byte from a neighbouring build, and the pin itself I could not check. | `test_forge_gt_race_rules.py:737`; `git diff c377b71d HEAD --stat -- tests/test_forge_gt_region.py` (empty); section 8b | Reword (a) and (b); nothing to do for (c) but know it. |

On the brief's rubric read literally a false claim is HIGH, and A1's sentence
in the design record ("follows a pass by a fifth to a third of a second") is
false as a general statement. As audit-2 did for its N2, N5 and N6, I have
rated it by what it costs: a player in a close fight reads a place that is a
few seconds old, on a badge that — unlike the one audit-2 saw — can at least
be read. The owner can re-rate it. Nothing here is HIGH on what a player
would hit, and I found no test added this round that cannot fail
(six were falsified; the dropped-pixel assertion needed a second plant, section 4).

Not findings, checked because they looked like they might be: SELECT mashed
every other frame does not starve the map streamer (the car does not move, so
there is nothing to stream); the sting and the results read the finishing
order, not the debounced badge, so the hold cannot pay the wrong purse or
play the wrong sting; the badge differing between the consoles for a tick or
two changes nothing the race decides; `Y + another button` re-arming a sale
in one frame still needs a second press that includes Y.

---

## 10. Aggregate verdict

**PARTIAL.**

- **Closed** (REMEDIATION VERIFIED): audit-1's 9 → **N1** (HIGH), N14, audit-1's
  7 → N3, N4, N5, N6, N7, N8, N9, N10, N11 (its second half
  ACCEPTED-AS-STATED), N12, N13.
- **Remains: N2.** The fix is real — measured against a control, it cut the
  presses of SELECT that cost over 95 % of the frame by two thirds and removed
  dropped frames nobody had measured — but the finding is not closed. By the
  pad alone, on the first event, the frame two after a rescue costs up to 259
  of 262 lines on NTSC and 301 of 312 on PAL; about one press timing in nine
  in the seconds after the start is over 95 % on NTSC; the design record's new
  figures (239, 289, "23 lines to spare", "two cases bound it") are short by
  20 and 12 lines; and no test would notice the fix removed (F7). No frame
  was dropped in any run of the shipping ROM.
- **New:** A1 (MEDIUM) — in a pack the badge can show a place that is seconds
  old, and the record's "a fifth to a third of a second" is the best case;
  A3, A4, A5 (LOW). A2 is N2's remainder with an action attached.
- **Nothing audit-2 verified has regressed** in what I re-ran: the two
  consoles are still tick-for-tick identical in everything the race decides;
  rescues never gain ground; the fade-in is right on grids that do not face
  north; no sprite outlives a race; the music could not be left quiet, silent
  or on the wrong song, through the rewritten tick's new state as well; the
  turntable is inside its frame for every car on every page.
- **The owner-feedback changes are sound as far as they can be checked without
  ears:** every circuit plays its own song and the three no test reads play
  where they should; ids are unchanged; the samples and — for the first time
  checked — the export reproduce byte for byte; the lead's new front is
  synthesis from a handful of parameters, with nothing of the reference in the
  tree.

N1 was the reason for audit-2's REGRESSION, and it is closed on every reading:
I could not find a sequence of presses that ends a career, in about 14,500
tried, and the test that guards it fails without the rule. What stands
between this tree and REMEDIATION VERIFIED is one frame — the one two after a
rescue with the pack near (either spread the cars' redraw as well, or measure
it honestly in the record and put it in a test) — and two sentences about the
badge.
