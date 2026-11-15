# SUPERFORGE GT round 4 — menus / title branch, merged: audit-2 (validation)

Auditor: an independent agent; wrote none of the code, audits or
remediations under review. Research only: no code changed, nothing
remediated. Subject: `claude/fgt-round4-front` at the merge `763e1382`
("Merge claude/fgt-round4-intro2 into claude/fgt-round4-front"), checked out
detached. What is validated:

- **A.** the debug-session audit's A-1, A-2, A-3
  (`docs/audit/forge_gt-round4-debug-audit.md`; fixes `eb5fd034`, `043202eb`);
- **B.** the intro audit's A-1, A-2, A-3, A-5
  (`docs/audit/forge_gt-round4-intro-audit.md`; fixes on the intro2 branch,
  `de4d3da7`, `e367629a`, `6bd6ea51`);
- **C.** the owner's intro round 2 (his words below);
- **D.** the merge itself.

Scratch paths are `<scratch>/…` (this audit's scratch directory). Every
emulator process had its own Mesen home. **I cannot see the game move or
hear it**: every motion judgement below is from per-frame screenshots, OAM,
CGRAM and work RAM, and still strips I looked at; where a judgement needs a
moving picture or sound it is listed for the owner.

## Verdict: **REMEDIATION VERIFIED**

Every finding the two audits asked to be fixed is closed on the merged ROM,
by its code and by a test that goes red when the fix is planted out. The
owner's three requests hold on screen on both consoles, and the settled
title is the pre-intro ROM's to the pixel. One new MEDIUM (a test blind
spot left by A-1's remediation: two of the six byte-read sites can regress
with the whole suite green) and four LOW notes; none blocks.

## 1. Rebuild, suites, gates

| check | result |
|---|---|
| `make forge_gt` at `763e1382` | `9f12f303cbb1671e476409a4770d9046` = claimed |
| title before the intro, `git archive c27a7460` built from nothing | `0b1dcbc899a8a7c526d3859c61b09a2c` (the debug audit's / intro audit's ROM) |
| `make microzero racer` (in a copy of the tree, outputs removed first) | `008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26` = expected |
| `python3 tools/fgt/blob_order.py` | its packed order (45 claims) = the FGT_BLOB order between BLOBS-BEGIN/END in `game/forge_gt/main.asm`, line for line: no change |

Gates, worktree at `763e1382`, all exit 0:

| gate | result |
|---|---|
| `make width-check` | `width_lint: 0 finding(s) across 290 file(s)` |
| `make tick-check` | `tick_lint: 0 NEW finding(s) across 920 file(s); 352 held by the baseline` |
| `make time-check` | `no_wallclock: 0 NEW finding(s) across 339 file(s); 0 grandfathered by the baseline` |
| `make cleanroom` | `cleanroom: clean (name tripwire only — NOT a completeness guarantee)` (3 hits exempted by allowlist, as before) |
| `make map-check` | `map_lint: 0 NEW finding(s) across 339 file(s); 1594 accessor call site(s) examined, 0 baselined` |
| `make register` | `register OK: census matches the tree (208 dirs)` |
| `make rail-registered` | `rail-registered OK: 43 rail(s) under game/ present at all 10 sites` |

Suites, worktree, one module a process, all thirteen started together on a
shared machine (load average 35–65 on 8 cores, hence the wall times);
verbatim last lines:

```
test_forge_gt_intro.py       19 passed in 1365.62s (0:22:45)
test_forge_gt_frontend.py    41 passed in 4966.22s (1:22:46)
test_forge_gt_race_view.py   26 passed in 4226.81s (1:10:26)
test_forge_gt_tuning.py      22 passed in 4141.28s (1:09:01)
test_forge_gt_race_rules.py  21 passed in 7401.70s (2:03:21)
test_forge_gt_audio.py        6 passed in 1603.99s (0:26:43)
test_forge_gt_region.py      11 passed in 5446.79s (1:30:46)
test_fgt_tools.py            12 passed in 26.18s
test_fgt_cars_convert.py     16 passed in 61.78s (0:01:01)
test_fgt_sky_convert.py      30 passed in 61.42s (0:01:01)
test_fgt_ui_convert.py       20 passed in 42.25s
test_fgt_show_convert.py     60 passed in 106.13s (0:01:46)
test_fgt_tracks.py           44 passed in 360.32s (0:06:00)
```

Frontend 41 = the round's 40 + the DEBUG uninit test; intro 19 (round 1's
16 + the scroll and over-black tests, the B skip case; the swap test
replaced). 328 tests (the intro2 branch's 327 + the DEBUG uninit test), none skipped, none failed. (While race_rules
crawled, its tests 5–21 were also run split across processes in a frozen
copy of the tree with the same ROM — all passed; the full module's own run
above is the result.)

## 2. A — the debug-session follow-ups

| finding | verdict | evidence |
|---|---|---|
| **A-1** US_CODE read as a word at five (six) sites, reading US_EVENT `$7E:0D89` before it was written | **REMEDIATION VERIFIED** (code); the tests' coverage of it is incomplete — new finding N-1 | below |
| **A-2** the erase refusal had no test that could fail | **REMEDIATION VERIFIED** | plant M7 red at the first Y |
| **A-3** "8 KB" for 2 KB | **REMEDIATION VERIFIED** | test docstring `test_forge_gt_frontend.py:1146`, impl record :227, `design.md:595` say "all of cartridge RAM (2 KB)"; no "8 KB" about cartridge RAM left (impl record :77's "8 KB upload" is the title's VRAM upload) |

**A-1, the code.** `grep US_CODE` over `engine/` and `game/`: one writer at
power-on (`main.asm:571`, A8, `= 0`), one at the code (`title.asm:176`, A8,
`= 1`), and seven readers — `mn_open` (`menu.asm:183`, already A8) and the
six named: `fgt_save.asm:67` (`fgsv_save`), `:143` (`fgsv_erase`);
`menu.asm:986` (`home_count`), `:1013` (`home_page`), `:1084` (HOME's
`@save`), `:2310` (`file_erase`). Each is now `sep #$20 / .a8 / lda
f:US_CODE_LONG / rep #$20 / .a16` before its `beq`/`bne`: a byte load sets
Z, `REP #$20` touches only M, so the branch tests the byte. No 16-bit read of
US_CODE is left. Every branch target after them was already `.a16 .i16`
(`width-check` 0). On every path after the `rep` A is reloaded before use or
the routine returns with A declared clobbered (read at each site).

**A-1, on the emulator** (`<scratch>/scripts/merge_check.py`, `Session(uninit=True)`,
NTSC and PAL, identical results):

| where the detector was asked | result |
|---|---|
| HOME after a NEW DRIVER (`fgsv_save`, `home_page`, `home_count`), no code | `{}` |
| right after HOME's SAVE, before any event (`@save`, `fgsv_save`) | `{}` ("SAVED" shown) |
| right after an ordinary erase on DRIVERS (`file_erase`, `fgsv_erase`; SURE? asked, slot erased) | `{}` |
| DEBUG session after the **whole intro**: the code, a Y on DRIVERS (refused), the career opened, 8 downs on HOME | `{}` |
| the same after a **skip** (START at intro frame 45) | `{}` |
| each of those two after a purchase and HOME→DRIVERS | `{}` |

So no uninitialised read at HOME, with or without the code. **Each site
planted back alone** (the old `lda f:US_CODE_LONG / and #255` in place of
the byte read, in a copy of the tree; the two tests that ask at HOME run):

| plant | site | walk test (asks after `boot_to_home` and at the end) | DEBUG uninit test | 
|---|---|---|---|
| M1 | `fgsv_save` | **RED** `uninitialised reads on the way to HOME: {SnesWorkRam: [3465]}` (:154) | green |
| M3 | `home_count` | **RED** (:154) | **RED** `uninitialised reads in a DEBUG session: {SnesWorkRam: [3465]}` (:1299) |
| M4 | `home_page` | **RED** (:154) | **RED** (:1299) |
| M6 | `file_erase` | green | **RED** (:1299) |
| M2 | `fgsv_erase` | green | green — **survives** |
| M5 | HOME's `@save` | green | green — **survives** |

3465 = `$0D89` = US_EVENT. M2 and M5 are real regressions the suite cannot
see: on those planted ROMs my scripted session's detector reports
`{SnesWorkRam: [3465]}` right after HOME's SAVE (M5) and right after an
ordinary erase (M2) — Mesen logs `Uninitialized memory read: $7E0D89`. The
walk test does HOME's SAVE before `enter_event` but asks only before the
walk and at its end, after `enter_event` has written the byte; nothing asks
after an erase. The fix is right; the guard is partial → **N-1**.

**A-2.** Plant M7 (`file_erase`'s `beq :+` → `bra :+`, the menu's refusal
removed — the debug audit's plant B, green before): **RED**
`a DEBUG session asked SURE? Y: ERASE` (`test_forge_gt_frontend.py:1180`).
On the merged ROM, after the whole intro and after a skip, NTSC and PAL:
first Y on DRIVERS → no `SURE?`, `US_MARM` 0.

## 3. B — the intro audit's findings, on the merged ROM

| finding | verdict | evidence |
|---|---|---|
| **A-1** the flash was two frames, claimed three | **REMEDIATION VERIFIED** | screenshots, white pixels on the wheel per frame (`<scratch>/scripts/white.py`), NTSC = PAL: 284 white px on frames 262–264 (**3**), then 253 / 213 / 186 / 146 / 111 / 76 / 40 for exactly 3 frames each, then 0 from 286. OAM: all eight sprites OBJ palette 7 on 262–285, palettes 3..6 on 261. Plants I2 (a two-frame flash) and I7 (four frames) both go red (§6); I7 by the test's exact count `== [F_FLASH] + [F_DIS] * 7` that replaced round 1's `>= 2` |
| **A-2** no test pressed B | **REMEDIATION VERIFIED** | Plant I5 (B dropped from the skip mask): **RED** `b at 200 did not skip / assert 203 == 300`, the other 8 cases pass. B skips in my sweep at all 35 NTSC and 16 PAL points it was pressed at (A at 36 / 16, START at 34 / 34) |
| **A-3** an NTSC skip during the song load overran a frame | **REMEDIATION VERIFIED** | §4 skip sweep: 105 NTSC + 66 PAL skip points, START/A/B, press frame and 61 after: **0 frames over**; worst NTSC 190 of 262 lines (press at intro frame 31, the press frame), PAL 185 of 312. Level 16 is the blob copied (`fgt_screen_fade.asm:206–224`). Plant I4 → §6 |
| **A-5** the lines very faint | **VERIFIED as changed**; brightness is the owner's call | on screen the lines are 5-bit 8,6,10 on a 2,2,3 panel (RGB 66,49,82 on 16,16,24), was 41,33,49 — the SVG's stroke colour at full strength, not its 50 %. A stated deviation from the SVG |

## 4. C — the owner's round 2, on the emulator

The owner: *"When the diagonal lines fade in at first, can we have them
animated so it's scrolling down and to the left, at the same angle as the
lines? Then, can we adjust the timing of the logo's fade in and wheel move
towards the car so that the logo reaches the position of the tire on the
car, then transitions into a wheel at the same time as when the car splash
screen starts to appear. Dont bring in the car graphics until the logo has
reached the position of the tire."*

My captures (`<scratch>/scripts/cap.py`): every frame from the title's first
tick to 440 frames after the settle, NTSC and PAL, state read then a real
emulator screenshot (`<scratch>/cap/new_full_ntsc/`, `…_pal/`). Frame numbers
below are the intro frame read just before each screenshot. NTSC and PAL
give the same picture, frame for frame (only the frame cost differs). Looked
at: `<scratch>/gif/ntsc_sheet.png` (every 6th frame), `ntsc_arrival.png`
(3x, frames 252–276), `lines_strip.png` (4x, 150–155), `hold_full.png`
(3x), `fadein.png` (110–121); GIFs `<scratch>/gif/ntsc_seq.gif` (every 2nd
frame at 33 ms ≈ real time), `ntsc_lines2x.gif` (every frame of the hold,
2x), `ntsc_linescrop3x.gif`.

| request | on screen | verdict |
|---|---|---|
| the lines, as they fade in, scroll down and to the left | the card's colours (palette 1 only, every other BG word 0) are up on 112–214. Between every pair of consecutive frames 112→211 the lines' pixels move by exactly **(−1, +1)**: the best whole-pixel shift of frame t's line pixels onto frame t+1's, searched over ±3 px, is (−1, +1) on **100 of 100** pairs (`<scratch>/scripts/analyze.py`; the one other pair, 212→213, is the card fading to black). They move from the first frame of the fade-in through the hold and the fade-out. | ✓ |
| at the same angle as the lines | the SVG's lines run `M-45 140 L100 0` (bottom-left to top-right; ~44°, drawn at 45°); a step of one left and one down is along them | ✓ |
| (the text stays still) | outside the emblem, the pixels that are neither panel nor line nor black are the same set on every hold frame (1,970 px); the only frames where the set differs are the first and last fade levels (112–119, 209–212), where at levels 1–3 a word colour rounds onto the panel's or line's (my classifier, not motion) | ✓ |
| why dashes | the implementer's reasoning holds: a solid line moved along itself changes no pixel. With dashes, about 5 % of the line pixels change per frame (93–96 % of a frame's line pixels were line pixels the frame before, unshifted; the dash ends crawl), at 85 px/s along the line on NTSC (71 on PAL) | ✓ reasoning; whether it *reads* as scrolling at speed: **owner** (I cannot watch it move) |
| the logo reaches the position of the tyre | the emblem moves over black from 214 and keeps moving (≥ 1 px a frame, discs turning) to 261; its centre is (145, 132) from 261 and every sprite is at its final place from **262** (OAM, `<scratch>/scripts/tail.py`). In `ntsc_arrival.png` the ring sits on the rim's ellipse. | ✓ |
| then transitions into a wheel at the same time as the car splash screen starts to appear | the first frame with any non-zero CGRAM 0..127 after the card is **262** (the title's palette at level 1, 96 words); the emblem's first white frame is **262**; frame 261: CGRAM 0..127 all zero, sprites in their own palettes. Then white 3 frames, a 7-step dissolve, the picture climbing to level 16 by frame 299 | ✓ same frame |
| don't bring in the car graphics until the logo has reached the tyre | frames 215–261: CGRAM 0..127 all zero and **no lit pixel outside the emblem's eight sprite boxes** in any screenshot (47 frames, NTSC and PAL). (Frames 212–214 show the card's last fade-out level, the card's own palette; not the title.) The title's OBJ palettes (CGRAM 128..175) hold colours during the move, but nothing uses them until the settle | ✓ |
| the settled title is the title before this round | keyed by the effects' frame count `ES_FGT_TI`, every frame vs the `c27a7460` ROM (`<scratch>/scripts/cmp_old.py`): after the **whole intro** effect frames 16–439 **424 of 424 pixel-identical**, NTSC and PAL; after a **START skip at 45** 16–440 **425 of 425** identical; frames 1–15 differ only because the old title opened under its 15-frame brightness fade (as audit-1 found). CGRAM 0..175 identical on every compared frame; only 176..255 differ (the emblem's OBJ palettes where the old ROM had power-on noise; unclaimed, invisible — intro audit A-8) | ✓ |
| skip (START / A / B) from anywhere, incl. the song load | `<scratch>/scripts/skips.py`, one power-on per point, the key rotating START/A/B: NTSC intro frames **0–62 every frame** and 70–290 every 10, 212–215, 255–265, 283–285, 298, 299 (105 points); PAL 0–60 every 3rd + 56–60 + the same later points (66). Every press: the intro frame is 300 on the press frame, the scene stays the title for the 61 frames after, and at effect frame 125 the screenshot is **identical to the old ROM's** and CGRAM 0..175 identical — 105/105 and 66/66 | ✓ |
| the code works after both | after the whole intro and after a skip, NTSC and PAL: `US_CODE` 1, still on the title, DEBUG session as in §5; and after a skip at 27 NTSC / 22 PAL of the sweep's points (0–299) `US_CODE` 1 | ✓ |
| frame cost, no missed frame | below | ✓ |

**Frame cost** (lines of main-loop work after VBlank began, from US_LOAD_V;
"missed" = a frame in which the main loop's writes to US_LOAD_V were not
exactly 1, read every frame):

| | NTSC (of 262) | PAL (of 312) |
|---|---|---|
| black (song load), 0–29 | 170–172 | 169–171 |
| roll + rest, 30–109 | 19–184 | 19–182 |
| card, lines scrolling, 110–213 | 19–45 | 19–45 |
| move over black, 214–261 | 19–117 | 19–115 |
| arrival, white, dissolve, fade, 262–299 | 12–123 | 12–122 |
| settled title, 440 frames | 13–28 | 13–28 |
| skip press frame and the 61 after, all points | ≤ 190 | ≤ 185 |
| frames missed | **0** | **0** |

(The impl record's table puts the move's end at 259 and its cost at 19–25;
my frame labels are the frame read before the tick, so the record's 260 is
my 262 — the move's last frames, which stream the shrinking ring, cost up to
117 lines. Within the frame either way.)

## 5. D — the merge

- **Debug session and intro together** (NTSC and PAL, `merge_check.py`):
  after the whole intro (300 frames) and after a skip, the code →
  `US_CODE` 1 on the title; DRIVERS: first Y refused; the career opened
  (5,000,000 CR); HOME row 16 `DEBUG MODE`, all ten cells palette field 2
  (dim); the cursor reaches rows {0..4} only; a car bought; the battery
  byte-identical after the purchase and after HOME→DRIVERS; no
  uninitialised read anywhere on the way.
- **Menus not regressed:** the frontend suite (41 tests: the round's 40 + the
  DEBUG uninit test) — §1. DRIVERS / HOME after an intro were already
  compared pixel-for-pixel with the old ROM by the intro audit; the merge
  adds no menu code beyond the A-1 byte reads.
- **The merge's content:** `git diff 6bd6ea51 763e1382` (vs the intro2 tip)
  is exactly the debug follow-ups (`fgt_save.asm`, `menu.asm`, the frontend
  test, their docs); `git diff 043202eb 763e1382` is exactly the intro2
  branch. No code conflict.
- **Blob list:** consistent (§1).
- **The two conflict-resolved docs** (`docs/audit/forge_gt-round4-front-impl.md`,
  `docs/fgt/dx_paper_cuts_round4_front.md`): both appended sections kept, in
  branch order (debug follow-ups, then intro round 2), each self-contained
  with its own file:line references; they read coherently. Two small
  inconsistencies: N-2, N-3.

## 6. Falsification

Each plant is a one-place change in an `rsync` copy of the worktree under
`<scratch>/plants/<name>/` (the worktree itself never edited), built there
(the copy's ROM md5 recorded — every one differs from `9f12f303…`), and the
named test(s) run in the copy with their own Mesen home.

| # | plant | test(s) | result (planted ROM md5) |
|---|---|---|---|
| M1 | `fgsv_save`: the byte read → the old word read + `and #255` | walk; DEBUG uninit | **RED** walk :154 (`18a9431d…`) |
| M2 | `fgsv_erase`: same | walk; DEBUG uninit | green, green — **survives** (N-1) (`e02c65cc…`) |
| M3 | `home_count`: same | walk; DEBUG uninit | **RED** both (`e4ab51d6…`) |
| M4 | `home_page`: same | walk; DEBUG uninit | **RED** both (`126cc26a…`) |
| M5 | HOME's `@save`: same | walk; DEBUG uninit | green, green — **survives** (N-1) (`bc2091a0…`) |
| M6 | `file_erase`: same | walk; DEBUG uninit | **RED** DEBUG uninit :1299 (`d558bad4…`) |
| M7 | `file_erase` `beq :+` → `bra :+` (refusal removed) | `test_the_code_starts_a_debug_session_that_never_writes_the_battery` | **RED** `a DEBUG session asked SURE? Y: ERASE` :1180 (`1646521c…`) |
| I1 | `fgsc_card_scroll` `cmp #FGIN_LINE_PERIOD` → `cmp #(FGIN_LINE_PERIOD + 1)` (the step reaches 24: a frame that does not move) | `…lines_scroll_down_left…` | **RED** `frame 136: the lines stepped 0 -> 0, not one left and one down` (`198b8e9a…`) |
| I2 | `intro_fx.py` `DIS0 = ARRIVE + F_FLASH` → `- 1` (a two-frame flash: intro audit A-1's defect) | `…becomes_the_wheel_from_the_frame_it_arrives` | **RED** `the title had colour before the emblem arrived` (`012fd1ee…`) — caught, but by the test's arrival rule (the emblem drawn alike on three frames, which a two-frame flash breaks), not by the flash count; hence I7 |
| I7 | `intro_fx.py` `DIS0 = ARRIVE + F_FLASH` → `+ 1` (a four-frame flash) | same | **RED** `white then the dissolve's steps, frames each: [4, 3, 3, 3, 3, 3, 3, 3]` — the exact-count assertion (`5c7ead0a…`) |
| I3 | `title.asm` the intro branch's `rts` → `bra @title` (the title's own tick also runs during the intro) | `…moves_onto_the_wheel_over_black…` | **RED** `frame 216: 525 lit pixels outside the emblem before it arrived` (`fe0d23e6…`) |
| I4 | `fgsc_fade_image` `cmp #(16 * 32)` → `cmp #(16 * 32 + 1)` (level 16 scaled again, A-3's cost back) | `test_every_frame_of_the_intro_fits_the_frame` (both) | **RED [ntsc]** `START at 1: the main loop ran over: [[300, 40, 0], …]`; [pal] passes — right, PAL fits the scaled frame (`314574dc…`) |
| I5 | `fgin_tick` `and #(JOY_START \| JOY_A \| JOY_B)` → without `JOY_B` | `test_start_skips…` (9) | **RED** `[b-200]`: `b at 200 did not skip`, 8 passed (`33d09e4b…`) |
| I6 | `fgin_tick` the picture's level read 2 records ahead (`FGIN_TL + 6 + 2 * FGIN_REC`) | `…over_black…`; `…from_the_frame_it_arrives` | **RED** both: `frame 260: BG colours before the emblem arrived`; `the title had colour before the emblem arrived` (`db5b09eb…`) |

New or changed tests falsified: the walk test (M1, M3, M4), the DEBUG uninit
test (M3, M4, M6), the DEBUG battery test at the first Y (M7), the lines'
scroll (I1), the arrival/dissolve test (I2, I6), the move-over-black test
(I3, I6), the skip test's B case (I5), the frame-cost probe (I4). Two
survivors, both one finding (N-1).

Afterwards: `git status --short` lists only this report and
`docs/fgt/dx_paper_cuts_round4_front_audit2.md`; `git diff --stat` is empty;
`build/forge_gt.sfc` is `9f12f303cbb1671e476409a4770d9046`.

## 7. New findings

| id | severity | finding | evidence | action |
|---|---|---|---|---|
| N-1 | **MEDIUM** (a guard that cannot fail for two of the six sites; no player-visible effect on the shipped ROM) | **A-1's regression guard covers four of the six byte-read sites.** The old 16-bit read planted back at `fgsv_erase` alone (M2) or at HOME's `@save` alone (M5) leaves the walk test and the DEBUG uninit test green, though the planted ROMs read `$7E:0D89` uninitialised (my session's detector, right after an ordinary erase / right after HOME's SAVE). The walk test does HOME's SAVE before `enter_event` but asks only after `boot_to_home` and after the race; nothing asks after an erase. The remediation's own falsification reverted all six at once, which goes red through the covered sites. | §2, §6 | In the walk test ask `uninit_reads` right after HOME's SAVE (before `enter_event`), and add an ordinary erase on DRIVERS with the detector asked right after it; or the "16-bit access to a u8 symbol" lint the remediation's paper cut proposes, which covers the class (the masked-word pattern survives elsewhere, e.g. `fgsv_base` reads US_SLOT `$0D90` as a word, `fgt_save.asm:33`, and `menu.asm:1970` US_TRACK — no detector hit in any of my sessions, so not a finding here). |
| N-2 | LOW | The impl record (and commit `eb5fd034`'s message) say "the five sites" and list six. | `forge_gt-round4-front-impl.md` A-1 bullet | "six sites". |
| N-3 | LOW | No suite result is recorded for the merged tree: the merge commit records the ROM md5 and the gates; the impl record's suites are the intro2 branch's (frontend 40) and the debug branch's (frontend 41, intro 16). | merge `763e1382` message; impl record | Add the merged tree's run (this report's §1 is one). |
| N-4 | LOW | The skip frame during the song load is recorded as 184–186 lines (NTSC); I measured up to 190 (press at intro frame 31, a point the committed probe does not press at). Within the 262-line frame; the claim's number is slightly low. | §4 | Optional: "≤ 190". |
| N-5 | LOW (note) | The move-over-black test's black check starts at `MOVE0 + 2`; frames 212–214 (my labels) still show the card's last fade-out level. That is the card, not the title, and the title's CGRAM is zero there — no defect; noted so nobody reads the test as covering those frames. | `test_forge_gt_intro.py:464` | none |

No HIGH finding. No false behavioural claim found in the remediation or
round-2 records.

## 8. For the owner (sign-off, not defects)

1. **The lines are dashes** (24 px dash period: 18 on, 6 off, neighbouring
   lines staggered half a dash), not the SVG's solid lines. Needed: motion
   along a solid line is invisible. Per frame only the dash ends change
   (~5 % of line pixels), so the scroll reads as dashes crawling down-left at
   85 px/s (NTSC). Whether that reads as "scrolling" at speed is the owner's
   eye — I can only see still frames.
2. **The lines are brighter than the SVG** (its stroke colour at full
   strength, 66,49,82 on 16,16,24; the SVG has it at 50 %).
3. **The arrival:** on the frame the emblem lands the picture is at level 1
   of 16 (nearly black) and the emblem turns solid white over the wheel for
   3 frames (284 white pixels), then breaks up in 7 three-frame steps while
   the car brightens. A bright white disc on a dark picture for ~0.4 s.
4. **The card's fade** still passes through blue / neutral casts at its
   lowest levels (intro audit A-4, not taken): visible in `fadein.png`
   frames 115–117.
5. **Length:** 300 frames, 5.0 s NTSC / 6.0 s PAL (was 289).
6. Carried from round 1, already seen by the owner: the card's panel fills
   the screen (the SVG is a 400x140 rounded card); only the emblem rolls.

No sound was judged (none on the arrival, as round 1).
