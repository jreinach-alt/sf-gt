# SUPERFORGE GT opening, the arrival: audit-1

Commit checked: `41c45d11`, the diff `407de793..41c45d11` (8 commits). Research
only; nothing fixed. Lockstep core, the real film and track unless a line says
otherwise.

**Verdict: nothing in this diff has to be fixed before the release.** No HIGH
finding. One MEDIUM (one picture lost
anywhere in the film can cost the player the whole arrival; the fallback is clean) and two LOW.

The standard build, `make clean` then `make forge_gt`: md5
`30301c3ffba10d28f17b32e79c002153`, as required. The enhanced build:
`b4cd003aea079aa3f6d1a3219e14503d`.

## The spec, point by point

`A` = `game/forge_gt/msu1/arrival.inc`, `O` = `game/forge_gt/msu1/scenes/opening.asm`,
`T` = `tests/test_fgt_opening_arrival.py`.

| what a player should see | met | code | what the check reads |
|---|---|---|---|
| The picture stands from beat 124; nobody sees the title take over | yes | A:145 `ar_begin`, A:280 `ar_change` | T:112 every whole screen against the film's own record, NTSC and PAL |
| The bars open on all four sides, easing, only ever outward, no logo yet | yes | A:497 `ar_nmi`; `arrival_fx.py:109` | T:115 every frame, whole screen |
| The beam crosses left to right; no logo ahead of it, all of it behind | yes | A:528, A:397 | T:122 every frame; the control a frame early fails |
| Logo whole on beat 126, soft flash, PRESS START | yes | A:657 `live_nmi_far` | T:127, T:129 every frame |
| No black frame from the film's first picture on | partial | O:317, A:145 | yes for a film that plays clean (T, control included). After a lost picture: F1 |
| The title and its evening go on as after a skip | yes | `scenes/title.asm` `live_far` | T:196 (VRAM, CGRAM), T:214 (evening); own memory diff below |
| START, A or B at any moment: the settled title, that press spent | yes | O:255, O:334 | T:249 at 8 frames; own sweep below at every frame |
| A film that does not stand there in time: cut on beat 126, at most two black frames | yes | A:145, A:387 | T:274, T:287; own re-seek runs below |
| Outside the crop at most 48 cells, 8 steps off | yes | `arrival_fx.py:170` | T:99 |
| The standard ROM is unchanged | yes | | md5 above |
| Same battery layout | yes | | `test_both_builds_keep_the_battery_the_same`; the diff has no battery write |

The tests judge screens, VRAM and CGRAM, not stand-in variables, and `judge()`
has two controls that go red. `T:260` lets the title take up to 12 frames after a
press; the spec's own words are "straight".

## Findings

### F1. MEDIUM, demonstrated: one lost picture anywhere in the film can cost the whole arrival

`ar_begin` (A:155) asks that the picture that stays is in buffer A
(`ES_FV2_FRONT` = 0). Which buffer it lands in depends on how many flips there
have been. A re-seek skips pictures (`msu1_fmv2.asm` `fv2_resync`), so skipping an
odd number swaps the buffers for the rest of the film.

Scenario: a slower cartridge or card misses one read 21 s in. The player
recovers, the rest of the film is right and the last picture stands on time. The
bars then never open: the letterbox stays to beat 126, two black frames, and the
title appears. Forced by setting the stream's state to RESYNC:

| re-seek at beat | last picture | buffer | arrival | black frames |
|---|---|---|---|---|
| 60 | 1195, on time | B | none | beat 126 - 2, - 1 |
| 60 and 80 | 1195, on time | B | none | beat 126 - 2, - 1 |
| 123.8 | 1195, on time | A | whole | none |

The spec (§3) excuses only a film that is "not standing there in time"; here it
is standing. Nothing is broken on the screen: this is how the opening ended before
this work. A cartridge that plays without a fault never meets it.

Fix, not urgent: from beat 122 or so, if the buffers are swapped, let the film
stop one picture later (`ES_FV2_COUNT` + 1, and the same number in `ar_begin`):
the last 21 pictures are the same, and the later one is in buffer A. The bars
already wait for the tiles (A:346), so their first two or so frames would be
skipped. Add a test with a re-seek at beat 60. If it is not fixed before the
release, say so in the spec.

### F2. LOW, demonstrated: `make tick-check` is red

    game/forge_gt/msu1/arrival.inc:324: [tick-routine] `ar_tick` is a per-frame routine by name.
    tick_lint: 1 NEW finding(s) across 1030 file(s); 352 held by the baseline

It is green on `407de793`. The `TICK: ok` note is there (A:321), but the equate
`AR_FULL` at A:323 stands between it and the label. With that line moved above
the note, in a copy, the gate passes. No byte of a ROM changes.

### F3. LOW, reasoned: the arrival's copies do not check that they arrived

The film reads DAS back after each band copy, because the first console CPU
revision can drop a DMA near an INIDISP HDMA. `ar_window` (A:243) does not. A
dropped copy would leave wrong tiles in the picture until the title is next
loaded. The gate already has the published workaround (`blank_bands.asm`, BBAD
$FF), these are about nine band windows against the film's thousands, and the
film's own totals are what would show the fault on a console. If the film check
reads zero there, this can stay as it is.

## The console risks, one by one

- **VBlank.** Stamped in a copy of the build, V counter at the NMI hook's end and
  after its write to HDMAEN, which has to land before line 0 (NTSC, last line 261):

  | NTSC | hook ends | HDMAEN written |
  |---|---|---|
  | the film, worst | 258 | 259 |
  | the arrival's copies, worst (beat 126 - 40) | 256 | 257 |
  | the bars open, copies going, worst | 245 | 245 |
  | beat 126 | 251 | 255 |
  | the flash, worst | 243 | 248 |

- **The bands.** Worst end of an arrival copy, NTSC and PAL alike: bottom band line
  217 (VBlank starts at 225), top band 33 (the picture starts at 40), VBlank 256.
  The late guard never fired.
- **Channel 5.** `mdmaen_census` on the finished ROM: channels 0 to 3 only, no
  store unresolved. The arrival copies on 0 and 3; its HDMA is on 2.
- **HDMA.** Its tables and the channel's shadow are written in VBlank only
  (A:497 to A:626). The beam's table is in global work RAM, so the last beam frame
  is still drawn right while the title's state is made; `live_l` clears the shadow
  and not the channels, for the same reason. Channel 2 is used for the beam's HDMA
  and then for the title's palette copies, never in the same part of a frame.
- **Banks.** No copy's source crosses a 64 KB bank (checked in the link's symbols).
- **Widths and stack.** Read line by line; `make width-check` is clean. Pushes and
  pulls balance on every arm of `ar_tick` and `ar_logo`.
- **RAM and VRAM at power-on.** Three power-on seeds: every frame from four before
  the bars to beat 126 + 40 is the same, and the core reports no read of
  uninitialised work RAM. `US_ALIVE` is cleared in MAIN.
- **State left behind.** All of work RAM, VRAM, CGRAM and OAM compared after the
  arrival and after a skip, at the same title frame, and again in the menu. In work
  RAM the song's clock and what follows it, scratch, dead stack and the arrival's
  own words differ. In VRAM and CGRAM, only what the settled title and the menu do
  not show. The menu's screen is the same to the pixel and is reached in 66 frames
  both ways. `irq_disarm` is not called on this path (it is on a skip); nothing
  after the opening enables the V-IRQ, so that is harmless.
- **Presses.** One at every frame, NTSC beat 126 - 44 to + 2 (START; A and B at
  every fourth): before the title has the scene, 0 pixels wrong on the settled title
  and the same VRAM and colours each time; from beat 126 - 1 on the title's own START
  opens the menu. The same sweep on PAL: the same result.

## Runs

    make clean; make forge_gt; make forge_gt_msu1
      30301c3ffba10d28f17b32e79c002153  build/forge_gt.sfc
      b4cd003aea079aa3f6d1a3219e14503d  build/forge_gt_msu1.sfc
      forge_gt_msu1.sfc.part: ch0 x41, ch1 x3, ch2 x4, ch3 x19
      mdmaen_census: 1 ROM(s), 0 store(s) firing a refused channel [5]

`tests/test_fgt_opening_arrival.py`, in parts:

| part | film | result |
|---|---|---|
| every frame; black control; early control; same memory as a skip | real, NTSC | 4 passed (the run was then stopped by me, before its fifth) |
| film that does not stand; lost copies, with their PAL halves | real | `4 passed, 24 deselected in 408.15s` |
| all but the presses | real, PAL | `7 passed, 21 deselected in 715.76s` |
| every frame, with its PAL half | made by the test | `2 passed, 26 deselected in 238.28s` |
| the evening | made by the test, NTSC | `1 passed, 27 deselected in 253.45s` |

`tests/test_fgt_opening.py`, NTSC, without its press and every-picture tests:
`19 passed, 1 skipped, 24 deselected in 365.49s`.

Gates: `rom0-check` 0, `width-check` 0, `map-check` 0, `tick-check` 2 (F2).

The press sweep and the band stamps moved the clocks on from beat 11 to beat 116
and let the stream re-seek, to save time; the arrival itself ran untouched. The
stamped builds were made in a copy of the tree. I also looked at twelve screens
across the arrival by eye: they show what the spec says.

## Not checked

- Any of it on a console, or on a cartridge.
- The author's own press tests (`T:249`): my sweep stands in for them.
- `test_fgt_opening.py`'s press and every-picture tests, and its PAL half; the
  console check build and its test; the slow-cartridge build.
- A race after the arrival (only the menu).
- The film's and track's content, and the parts audits 1 and 2 of the opening covered.
