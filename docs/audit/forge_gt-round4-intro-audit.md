# SUPERFORGE GT round 4 — the power-on intro: audit-1

Auditor: an independent agent (did not implement it). Research only: no
code changed, nothing remediated. Subject: `c27a7460..9280fcbc`
(`385edd11` the code and tests, `9280fcbc` the docs) on
`claude/fgt-round4-front`, checked out detached at `9280fcbc`. Claims
audited: `docs/audit/forge_gt-round4-front-impl.md` "Intro",
`docs/fgt/design.md` (the intro section), the dispatch's claim list.
Scratch paths below are `<scratch>/…` (the audit's scratch directory).

**I cannot hear the game.** Nothing below judges the music or the absence
of a sound on the swap except from register / RAM evidence.

## Verdict

**REMEDIATE (small).** The intro is the owner's storyboard, it looks right
on every beat, the settled title is the previous ROM's to the pixel (400
effect frames after the whole intro and after a skip, plus 37 skip points),
skip / code / power-on behaviour is correct, there are no hardware-discipline
problems and the gates and suites are clean. The remediation list is short
and none of it is a player-visible defect of any size:

- **A-1** (HIGH by the rubric — a false claim; tiny on screen): the flash is
  **two** frames on screen, not three; the last flash record is never shown.
  Fix the timeline (one more frame) or the impl record and design.md, which
  say three.
- **A-2** (MEDIUM — test gap): B is a claimed skip key and no test presses
  it: plant P6 (B dropped from the skip mask) passes all 7 skip cases.
- **A-3** (MEDIUM — unmeasured path, a missed frame): on NTSC a skip during
  the title song's load (from the first title tick to intro frame ~57) runs one frame long; the
  "no missed frame" measurement and test cover only the unskipped path.

LOW items (A-4..A-8) are notes / optional.

## 1. Rebuild, suites, gates

| check | result |
|---|---|
| `make forge_gt` at `9280fcbc` | `c24dd98f164f8d242bb494bbe6f377ae` = claimed |
| previous ROM, `git archive c27a7460` built from nothing | `0b1dcbc899a8a7c526d3859c61b09a2c` = claimed |
| `make microzero racer` | `008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26` = expected |
| `make width-check` | exit 0 — `width_lint: 0 finding(s) across 290 file(s)` |
| `make tick-check` | exit 0 — `0 NEW finding(s) across 920 file(s); 352 held by the baseline` |
| `make time-check` | exit 0 — `0 NEW finding(s) across 339 file(s)` |
| `make cleanroom` | exit 0 — `clean (name tripwire only …)` |
| `make map-check` | exit 0 — `0 NEW finding(s) across 339 file(s); 1593 accessor call site(s)` |
| `make register` | exit 0 — `register OK: census matches the tree (208 dirs)` |
| `make rail-registered` | exit 0 |

Suites, one module a process, each with its own `SF_MESEN_HOME`, in the
worktree (verbatim last lines):

```
test_forge_gt_intro.py     16 passed in 413.13s (0:06:53)
test_forge_gt_frontend.py  40 passed in 3839.71s (1:03:59)
test_forge_gt_audio.py      6 passed in 964.21s (0:16:04)
test_forge_gt_region.py    11 passed in 4255.81s (1:10:55)
test_fgt_tools.py          12 passed in 24.58s
test_fgt_ui_convert.py     20 passed in 26.50s
```

(The modules the diff touches are intro, frontend and audio; `play.py`'s
`boot_to_home` changed, so region was run as a representative of the
modules that boot through it; the two converter modules cover
`stage_assets.py`'s new step.)

## 2. Watching it — the storyboard, beat by beat

(Kept brief: the orchestrator reports the owner has asked for two changes
on `claude/fgt-round4-intro2` — the card's lines scrolling, and the morph
re-timed to reach the wheel over black before the picture fades in — so the
per-beat look and timing judged here is partly superseded. The swap,
settled-title equality, skip, code, hardware and cost sections carry over.)

My own captures, every frame from power-on, real emulator frames (no
reconstruction): `<scratch>/cap/ntsc_full/seq.gif` (NTSC, every 2nd frame at
33 ms ≈ real time), `<scratch>/cap/pal_full/seq.gif` (PAL, every 2nd at
40 ms), beat strips `strip_1_black_roll.png`, `strip_2_card.png`,
`strip_3_morph.png`, `strip_4_swap.png`, `strip_5_settled.png` in each, a
6x zoom of the wheel across the swap `<scratch>/swapzoom.png`, the card hold
at 3x `<scratch>/hold3x.png`, and the frames right after skips
`<scratch>/skipsheet.png`. I looked at all of them.

| owner's words | what is on screen | judgement |
|---|---|---|
| "Black screen" | 30 black frames (the title song loads) | ✓ |
| "roll in the SuperForge logo like it's a tire from off screen" | the emblem (ring + four discs) enters from the left edge already rolling (~9 px/frame), decelerates to rest at (206, 112) with the discs upright. Measured from PPU OAM every frame (`<scratch>/roll.py`): every frame's turn matches distance / radius (r = 25.8) within 2.3°, the discs always a square on the ring, 2 whole turns (1.94 counted from the first on-screen frame), never a frame of slide or back-spin. | ✓ reads as a wheel rolling to a stop — rotation in step with travel. Only the emblem rolls, not the wordmark: a stated, reasonable reading ("the logo" is a 400x140 card that is not round); the wordmark arrives with the card. Owner's call (A-7). |
| "then fade in a background layer with our diagonal lines" | the SVG's card (near-black panel, faint 45° lines every 24 px, "SuperForge", "BUILD WORLDS IN 16 BITS") fades in behind the resting emblem over 24 frames, holds 60, fades out over 20 | ✓ it is the SuperForge logo assembled. The lines are faithful to the SVG (stroke at 50 % over the panel: RGB 41,33,49 on 16,16,24) and therefore **very faint**; visible in an emulator capture, likely near-invisible on a CRT/TV (A-5). The fade, from a palette whose brightest panel channel is 8 of 31, steps through neutral and blue casts at low levels (CGRAM 1,1,1 → 1,1,2 → 2,1,2 …; A-4). |
| "Then fade that out and animate or transform the logo so it morphs into the size of the tire's space in the center of our splash screen while we fade in the rest of the SuperForge GT title screen" | the card is fully dark by intro frame 213; from 214 the emblem keeps rolling (left, counter-clockwise), moves from (206,112) to (145,132) and shrinks to the rim's ellipse while the picture's palette climbs 0 → 16 over the same 72 frames | ✓ lands on the front wheel, centred on it, at its size (the 6x zoom shows the ring sitting on the rim's edge and the discs inside it on the last morph frames) |
| "then in the last frames, swap out the logo for the tire/rims" | the emblem goes all white, then is gone; the art's own wheel | ✓ clean: no pop, no misalignment, no colour jump, no flicker or sprite dropout in any frame I looked at; the white covers the rim (discs + ring) and the spokes show between the discs. **But the white lasts 2 frames, not the claimed 3 (A-1).** |
| the title | the settled title, PRESS START from the next frame | ✓ identical to the previous ROM (below) |

Timing: the settled title (IN_F = 289) arrives 289 frames after the title's
first tick: 4.8 s NTSC, 5.8 s PAL (PAL plays the same frames 1.2x as long —
as the title's own effects already do). ✓

### The settled title equals the previous ROM's

Built `c27a7460` myself, screenshotted every frame of both, keyed by the
effects' frame count (`ES_FGT_TI`, which both ROMs start at 0 when the title
opens / settles) — `<scratch>/cmp.py`:

- after the **whole intro**: effect frames 20..419, **400 of 400 pixel-identical**;
- after a **START skip** at frame 45: **400 of 400 identical**;
- effect frames 1..15 differ, 16..19 are identical: the old title opened
  under the scene's 15-frame brightness fade; the new one settles at full
  brightness (the fade ran during the black frames). Expected.
- 37 further skip points (`<scratch>/sweep/`, every phase and every phase
  boundary, START / A / B / START+A+B / held START): the screenshot at
  effect frame 125 identical to the old ROM's at 125 in every case, and
  CGRAM 0..175 identical to the old ROM's.

## 3. Hardware discipline

- **Large uploads during the intro.** The only CPU-side uploads are in the
  scene's enter (`fgsc_card_arm`: card CHR + map by DMA, CGRAM 0..127 black
  by a 256-byte loop; `fgin_arm`: CGRAM 176..255, 160 bytes). The title is
  entered only at power-on (`main.asm:577` enter, *then* `:581` `$4200 = $81`)
  or through `scene_mgr.asm:290-319` (NMI masked, `$4210` acked, enter, NMI
  back on) — so NMI is masked for all of it. ✓ Everything during the intro
  proper is VBlank DMA from the NMI hook (`fgin_nmi` 512 + 128 B,
  `fgsc_fade_nmi` 256 B), with DAS re-armed before every MDMAEN in the
  multi-row loops (`fgt_intro.asm` `@ring` / `@disc`). The intro test
  compares the ring/disc tiles in VRAM with the blob on every roll frame and
  the ring's decoded extent on every morph frame, so a transfer spilling out
  of VBlank would show; it does not (and I re-checked the frames visually).
- **DMA channels.** Title: global TXQ ch0 (VBlank), OAMQ ch1 (VBlank), the
  window HDMA ch0 (active), and the two new VBlank channels SCRQ **ch2** and
  TIQ **ch3** (`build/fgt/engine_state_title.inc`). No active HDMA on 2 or 3
  in the title. The menu also claims SCRQ ch2 (fgt_screen is shared) but
  never runs `fgsc_fade_nmi` (it is called only from the title's NMI hook,
  `main.asm:268`). ✓
- **The menu's VRAM** (allocation report): 24,064 / 32,768 words, all
  claims disjoint; BG2 chr base `$5000` and the card map `$0800` are on the
  hardware's alignment. The rise is the fgt_screen claim (panel chr 64 → 160
  tiles, + a 1,024-word card map) that the menu reserves but never uses
  (A-6). DRIVERS and HOME screenshots after an intro + skip and after the
  whole intro are **pixel-identical** to the previous ROM's. ✓
- **OAM 60–67 after the swap:** read from PPU OAM, all eight at x 0, y 240,
  small, X9 clear (high bytes `$00 $00`) on every frame after the settle and
  after every skip in the sweep. ✓
- **Palettes afterwards.** Race (event 0, car 0) after intro + skip and after
  the whole intro: CGRAM 0..239 **byte-identical** to the previous ROM's at
  race start + 40 and + 140, OAM identical, screenshots identical. The only
  CGRAM differences anywhere are words the scenes never claim or use:
  176..255 on the title / menus and 240..255 in the race, which the old ROM
  left as power-on noise and the new one leaves as the emblem's OBJ palettes
  3..7 (white in 240..255). Not visible (screenshots equal); noted as A-8.
  (The menu's 161..168 differ old vs new only by the title glow palette's
  rotation phase at the moment START was pressed — a timing artefact of my
  driver, identical between new-skip and new-full.)
- **TMW.** `fgin_arm` writes TMW 0 in the enter; `fgti_restart` writes TMW
  `$10` from the main thread at the settle (mid-frame). A TMW write takes
  effect from the next line; the title's own sprites are parked on that
  frame, so nothing can be seen (400 identical frames). ✓

## 4. Skip and code

`<scratch>/sweep.py` (one power-on per case; the press at a capture frame;
then every frame watched to effect frame 125):

| press | result |
|---|---|
| START, tapped, at intro frames 0, 1, 2, 3, 5, 15, 29, 30, 31, 55, 95, 100, 101, 102, 103, 109, 110, 111, 145, 195, 212, 213, 214, 215, 245, 283, 284, 285, 286, 287, 288 (every phase boundary: roll start, rest, card in, card out, morph start, flash, last frame) | skipped on the press frame (IN_F = 289), emblem parked, CGRAM 0..175 = old ROM, picture = old ROM at effect 125, scene stays the title, code 0 |
| A at 145 and 286; B at 55 and 287; START+A+B at 115 | same ✓ |
| START held 60 frames from intro frame 95 | skipped, stays on the title while held ✓ |
| START held from power-on (500 frames) | skips as soon as the title ticks, stays on the title while held ✓ |
| START at the 3 power-on frames before the title's first tick, and on the title's first frame (capture frame 4) | not seen; the intro plays whole (the console is still in its reset/enter; harmless) |
| X, Y, Select, L, R, Up, Down, Left, Right, L+R (tapped at intro frame 145), X+Y+Select held 30 frames | no skip, the intro runs on frame by frame and settles at 289 ✓ |
| START on the first settled frame | leaves for DRIVERS (the next press does what it always did) ✓ |

The code (`<scratch>/codecheck.py`, one power-on each):

```
a_skip           START at 40, then the code on the settled title    -> US_CODE 1, still the title
b_full           the whole intro, then the code                     -> US_CODE 1
c_during         the code's 10 presses from intro frame 60          -> IN_F 110 after them (one a frame:
                                                                       no skip); after the settle US_CODE 0,
                                                                       US_CODEI 0
d_straddle       9 presses ending at intro frame 286, the 10th
                 after the settle                                   -> US_CODE 0, US_CODEI 0
e_last_on_settle 9 presses in the intro, the 10th on the last
                 intro frame                                        -> US_CODE 0, US_CODEI 0
f_held_start     START held from power-on for 400 frames            -> skipped (IN_F 289), still the title
g_held_release   START held 60 frames from power-on, released,
                 then tapped                                        -> skipped and stayed; the tap -> DRIVERS
```

The code counts only on the settled title; presses made in the intro
neither count nor skip; the skip press is spent. ✓

## 5. Frame cost

Played through, every frame, `writes(WRAM, US_LOAD_V)` delta (the main loop
writes its frame-cost stamp once a frame: 1 = finished in the frame, 0 = ran
over) and the stamp's line:

| | NTSC (of 262) | PAL (of 312) |
|---|---|---|
| black (song loading) | 170–172 | 169–171 |
| roll | 19–184 | 19–182 |
| card | 19–44 | 19–44 |
| morph | 19–122 | 19–120 |
| flash | 19–20 | 19–20 |
| settled (first 125) | 13–28 | 13–28 |
| main-loop overruns, intro played through | **0** | **0** |

= the claim. **Skip frames** (`<scratch>/skipcost.py`, 30 press points each):
on **NTSC every skip pressed from the first title tick to intro frame ~57 overruns one frame**
(delta 0 on the press frame, stamp at line 170–184 of the *next* frame:
the song-load slice ~170 lines + `fgsc_fade_image` ~100 lines > 262). The
song loads through intro frame ~58 (the roll's first half costs 177–178
lines for the same reason). PAL fits (worst 271 of 312). Skips after the
load: worst 122 lines, no overrun. See A-3.

## 6. Licence / provenance

- **The logo is first-party.** `art/fgt/ui/src/superforge-logo.svg` is
  byte-identical to `origin/main:.github/superforge-logo.svg` (md5
  `2f629ddd…`), which this repository's own commit `e12a5246` ("README: add
  the SuperForge banner") added. LICENSE: "ALL first-party code and content
  : zlib". (LICENSE's enumerated list names neither `art/` nor `.github/` —
  pre-existing, the GT art already lives under `art/`; A-8.)
- **The font.** I installed cairosvg 2.7.1 into scratch and re-ran
  `art/fgt/ui/intro_card.py` (output redirected): the result is
  **pixel-identical** to the committed `intro_card.png`; re-run with the
  SVG's font list replaced by `DejaVu Sans`, also identical. On this machine
  fontconfig resolves `-apple-system, BlinkMacSystemFont, "Segoe UI",
  sans-serif` to **DejaVu Sans (Bold for weight 800)**. DejaVu: Bitstream
  Vera licence + public-domain changes (`/usr/share/doc/fonts-dejavu-core/
  copyright`) — it governs the *font software*; a raster of a few words set
  in it carries no obligation. No licence problem. Note: the committed PNG
  is reproducible only on a machine whose fontconfig falls back to DejaVu
  Sans — the generator's docstring says "its default sans" without naming
  it (A-8).

## 7. Width / memory discipline; falsification

Over the diff: every branch target in `fgt_intro.asm` and
`fgt_screen_fade.asm` carries `.a16/.i16`; the two NMI routines are entered
and left A8/I16 with balanced A16 windows and `WIDTH-RISK` contracts;
`fgin_nmi` reads the byte-sized pending frames with an A8 `lda/ora` and
clears them in A16. `fgin_put`'s `tax` is from an A16 value. DP: 28 B
`fgt_tin` + 4 B `fgt_scrv`, allocator-claimed; the fade's scratch is
fgt_screen's own (`SC_T/W/H`). WRAM 256 B palette buffer claimed. Code
tables read `a:` with DB = 0, the project's existing convention
(`fgt_title.asm:362` etc.). `make width-check` / `map-check` 0. No finding.

**Plants** (each a one-line change in its own copy of the tree —
`<scratch>/p1..p8`, the worktree never touched; the named test run alone;
the copy's ROM md5 recorded to prove the plant was built):

| # | plant (one line) | test run | result |
|---|---|---|---|
| P1 | `intro_fx.py:149` `th = (x - REST_X) / R0` → `/ (2 * R0)` (the emblem turns half as far as it rolls: a slide) | `…rolls_in_from_off_screen…` | **RED** — `frame 0: turned 0.17 rad at x -109; rolling without slipping says -12.21` (ROM `1e893bac…`) |
| P2 | `fgt_intro.asm:453` `cmp #(FGIN_V_RING + 4 * 16 * 16)` → `3 * 16 * 16` (the ring frame's last tile row never streamed) | `…svgs_ring_and_discs…` | **RED** — `frame 33: the ring's tiles in VRAM` (`6ab25018…`) |
| P3 | `fgt_screen_fade.asm:34` `(V * L + 8) / 16` → `(V * L) / 16` (levels floor instead of round) | `…card_with_its_diagonal_lines…` | **RED** — `frame 112: the card's palette is not the card's at any level` (`0e21a662…`) |
| P4 | `intro_fx.py:91` `WHEEL_CX, WHEEL_CY = 145, 132` → `147, 132` (the morph lands 2 px off the rim) | `…shrinks_onto_the_front_wheel…` | **RED** — `the emblem ended 2.5 px from the rim` (`402a854c…`) |
| P5 | `fgt_intro.asm:231` (in `fgin_skip`) `jsr fgsc_card_off` → `nop` (a skip leaves BG2 on the card's map) | `test_start_skips…` (all 7) | **RED** 5 of 7 — `start at 2: 53897 pixels differ from the title picture` (the 2 that pass skip after the morph already restored BG2 — correct) (`590ed90c…`) |
| P6 | `fgt_intro.asm:143` `and #(JOY_START \| JOY_A \| JOY_B)` → `and #(JOY_START \| JOY_A)` (B no longer skips) | `test_start_skips…` (all 7) | **GREEN — survives.** 7 passed. No test presses B (A-2) (`38a582e4…`) |
| P7 | `title.asm:71` the intro branch's `rts` → `bra @title` (the title's own tick — START, the code, the blink — also runs during the intro) | `test_the_code_works…` | **RED** — `assert (0 == 1)` at `:453` (the skip's START also left the title, so the code after it was never on the title; red, though by the first block rather than the "presses during the intro" one) (`cc39e6fe…`) |
| P8 | `intro_fx.py:169` `flags \|= FL_FLASH` → `flags \|= 0` (no flash) | `…swapped_for_the_wheel…` | **RED** — `no white flash before the swap` (`6393557e…`) |

Seven of the 16 tests falsified (rolls, svgs_ring, card, shrinks, swapped,
skips, code); add the implementer's own plants for `plays_only_at_power_on`
and the two `fits_the_frame` cases, which I did not repeat. One plant
survives: P6 (A-2).

Afterwards in the worktree: `git status --short` = only this report and the
paper-cuts file; `git diff --stat` empty; `build/forge_gt.sfc` =
`c24dd98f164f8d242bb494bbe6f377ae`.

## 8. Findings

| id | severity | finding | evidence | action |
|---|---|---|---|---|
| A-1 | **HIGH** by the rubric (a false claim); cosmetic on screen | **The flash is two frames, not three.** The timeline flags records 286, 287, 288 as flash (`intro_fx.py:168-169`, F_FLASH = 3), but `fgin_tick` processes record 288, increments IN_F to 289 = FGIN_FRAMES and in the same tick takes `@over` → `jsr fgin_park` (`fgt_intro.asm:213-219`), overwriting the OAM shadow before VBlank: record 288's white sprites never reach the PPU. PPU OAM shows palette 7 on exactly two frames, NTSC and PAL; two white frames in the screenshots. The test asserts `len(flash) >= 2` (`test_forge_gt_intro.py:389`), so it cannot tell 2 from 3. | `<scratch>/cap/ntsc_full/log.json` and `pal_full` (OAM 60..67 per frame), `swapzoom.png` | Either show the last record (park on the tick after, or F_FLASH = 4) or correct `design.md` ("286–288 … the emblem white") and the impl record ("three frames"); make the test assert the flash length it claims (`== I.F_FLASH`). Check the intro2 branch, which re-times this end. |
| A-2 | MEDIUM | **B skips, by claim and in fact, but no test presses B.** Plant P6 (B dropped from the skip mask) passes all 7 skip cases. | §7 P6; B skip verified by hand in the sweep (§4) | Add a B case to `test_start_skips…`'s parametrize list. |
| A-3 | MEDIUM | **On NTSC, a skip during the title song's load runs one frame long.** While the song loads (intro frames ~1–57; ~170–178 lines a frame) the skip frame adds `fgsc_fade_image` (~100 lines): every press from the first title tick to intro frame 55 that I tried (16 points) shows a main-loop overrun on the press frame (US_LOAD_V written 0 times in it). PAL fits (worst 271 of 312); after the load, no skip overruns (worst 122). Not visible in practice (the frame is a hard cut and the scene work is complete before the overrun, in the music tick), but the "no missed frame" claim and `test_every_frame_of_the_intro_fits_the_frame` cover only the played-through path, and the early second is exactly when an impatient player presses START. | `<scratch>/skipcost_ntsc.txt` / `_pal.txt` | Either make the skip frame cheap (stage the picture's palette from the blob without scaling — level 16 is the blob — or defer it a frame) or record the exception; add skip frames to the probe. |
| A-4 | LOW | The card's fade steps through hue casts at low levels: the palette's panel colour peaks at 2,2,3 (5-bit) and the darkest steps round channels apart (1,1,1 → 1,1,2 → 2,1,2), so the panel flickers neutral / blue / magenta over the 24-frame fade. Visible in `strip_2_card.png` (frames 116–124, 200–208). | CGRAM log, strips | Optional: scale in a perceptual order, or fade by INIDISP brightness for the card (it is alone on screen). |
| A-5 | LOW | The diagonal lines are faithful to the SVG (stroke at 50 % over the panel) and so very faint: RGB 41,33,49 on 16,16,24. Clear in an emulator capture; may vanish on a TV. (The intro2 branch makes them scroll — check their contrast there.) | `hold3x.png` | Owner's eye. |
| A-6 | LOW | The menu pays for the card: fgt_screen's claims (shared with the menu) grew by 96 panel-chr tiles and a 1,024-word card map (menu VRAM 21,504 → 24,064 words), plus a 256-B WRAM buffer and a VBlank DMA channel, none of which the menu uses. 8,704 words are still free there. | allocation report | Optional: make the card's claims title-only (fgt_title or a title-only feature). |
| A-7 | LOW (note) | Only the emblem rolls; the wordmark arrives with the card. A reasoned reading of "roll in the SuperForge logo like it's a tire" (the logo is a 400x140 card), stated in design.md. | — | Owner's call; no change needed unless he objects. |
| A-8 | LOW (notes) | (a) After the intro, CGRAM 176..255 (title, menus) and 240..255 (race), which no scene claims there, hold the emblem's OBJ palettes instead of power-on noise — invisible (screenshots equal), harmless. (b) A START in the ~4 frames before the title's first tick is ignored (black screen; harmless). (c) `intro_card.py`'s docstring says the text was rasterised with "its default sans"; on the audit machine that is DejaVu Sans (Bold), reproducing the PNG exactly — name it, so a re-run on another machine is known to differ. (d) LICENSE's first-party list names neither `art/` nor `.github/` (pre-existing; "ALL first-party code and content" covers them). | §3, §6 | Optional doc touch-ups. |

No finding on: upload / NMI safety, DMA channel use, VRAM / OAM layout,
OAM 60–67 after the swap, the race's and menus' palettes, the settled
title's equality with the previous ROM, the code, power-on-only, width /
memory discipline, provenance of the logo, the font's licence.

**Verdict: REMEDIATE** — A-1 (fix the flash or the claim, and the test's
`>= 2`), A-2 (a B case), A-3 (cheapen the skip frame or record it, and probe
skip frames). All three are small; carry them onto the intro2 branch rather
than `9280fcbc` if that branch supersedes this one. LOW items optional.
