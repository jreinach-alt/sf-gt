# SUPERFORGE GT opening: audit-1

Commit audited: `d434bf6e` (base `claude/fgt-opening`). Research only; nothing fixed.
Emulator: the lockstep core. The full-length runs use the player lane's stand-in
film (1,216 pictures). The real film and score were not in the tree.

**Verdict: no HIGH finding. One visible defect (F1) and one misleading readout
(F2) should be fixed before the console run. Leaving the opening, the menu, a
race, the save and the way back to the title match the standard ROM.**

## Acceptance

| | result | evidence |
|---|---|---|
| O1 emblem unmoved from its stop | yes, but see F1 | own capture of every display frame 0..2638 (NTSC): the emblem's pixels are exact from its stop to picture 0. The stray scrap (F1) is before the stop, outside O1's words and outside its test |
| O2 pictures in order, screen = file, no faults | yes (NTSC, stand-in film) | every display frame 210..2638 captured and compared with the file's picture: 0 differ. Totals all 0; windows end on lines 221 / 257 / 38 (limits 224 / 261 / 40) |
| O3 title on beat 126 +-1 | yes (NTSC) | title on frame 2642, due 2642; 2 black frames, before the beat; hook 2641.3; evening clock 2641 |
| O4 last picture and title line up | not checked | no film picture and no test for it at this commit |
| O5 a press at any moment | yes (NTSC) | the lane's 14 points, and the points in "Presses" below |
| O6 no chip / film / track = today's intro | yes (NTSC) | 4 cases, 330 frames each, VRAM + CGRAM + OAM equal |
| O7 standard md5 | yes | clean build here: `cbd9b6edc0dac20b5f5507b5ed09081f`. The enhanced ROM also reproduces: `b60c5efe897ba37c411856fda02565f5` |
| O8 PAL | yes for O1-O3, O5, O6, by the lane's tests; O4 as above | see "Tests" |

## Findings

### MEDIUM

**F1. A scrap of the emblem's ring shows at the top left while the logo rolls
in.** Display frames 1..17 after beat 0 (console frames 49..65), 76 to 142
pixels on lines 0..15, x from 0. `tools/fgt/open_fx.py:71` parks a wholly
off-screen sprite at y 240; the ring's quarters are 32 px, so their last 16
lines wrap to the top. The coordinator found this too; this is an independent
confirmation, and the only stray pixels in the whole opening. The scene's exit
(`opening.asm` `exit_far`) also parks at y 240 but clears the size bits, so it
is safe. *Fix:* park at y 224 (32 px ends at 256), or clear the size bit.

**F2. The console readout says NO FAULTS when no picture was ever shown.** With
the data port held busy for ever, the emblem stands on black to beat 126, the
title comes on time, and the readout prints `FILM CHECK: NO FAULTS`, `PICTURES
SHOWN 0`. A skipped film says the same. `film_check.inc` judges the six fault
words only, not the picture count nor `ES_MSU_FAIL`. (Run with `7b6efd8c`'s
readout; at `d434bf6e` the numbers' width was never set.) *Fix:* own verdicts
for skipped, no picture, seek timeout. A clean full run reads **1215**, not
1216, because the switch is asked for 2 frames before beat 126.

**F3. The picture test passes when a picture is wrong on screen.** Two ROMs were
built to break picture 30 only: one never switches BG1 to its buffer (the old
picture stays), one leaves the screen black for it. Both pass the emblem,
picture and beat-126 tests. `test_every_picture_goes_up_whole...` reads VRAM
and CGRAM for each picture but the screen for two frames only. *Fix:* compare
the captured screen with the file on every display frame; that took about 3
minutes here for the full film and is clean.

**F4. Three cheap gates are red at this commit and green on the base.**
`width-check` 3 findings, `map-check` 8, `tick-check` 2. The width ones are a
missing contract on `fv2_show` and two local labels that share a name across
routines; none is a real width error. `5ae24922` on the moving branch addresses
them; I did not re-run the gates there.

### LOW

**F5. The slow-cart build does not simulate a slow data seek in GT.** In
`msu1.asm`'s `MSU1_STATUS`, `.ifdef MSU1_BUSY_SIM` is true at the first
expansion only: inside `.scope opening` the macro's own use of the name appears
to make a local symbol, and later expansions assemble without the busy code
(seen in the ROM's bytes). A test built on it would pass without testing the
seek. *Fix:* write `::MSU1_BUSY_SIM`. The results below use that fix.

**F6. If picture 0 arrives corrupt, the emblem changes colour for 4 frames.**
With picture 0's record replaced by noise, frames 210..213 show the emblem in
the wrong palette, then the film goes on. The "hide on a bad picture" rule is
off until the first picture is up. Rare; accept.

## What was tried

**Slow cart** (F5 fixed; busy for N polls on every wait):

| case | result |
|---|---|
| N = 60 | film on time, no faults |
| N = 115 (about 1.9 s a seek) | emblem holds; film joins on its clock at picture 178, 3 re-seeks; title on time |
| N = 200 | film joins late, 2 re-seeks, 968 pictures shown; title on time |
| data never ready | emblem to beat 126, then the title on time |
| sequence words wrong in the last 21 pictures | hidden (black) and re-seeked 10 times; title on time |

The seek starts 111 frames before picture 0, so up to about 1.8 s costs nothing.

**Reset in the film.** Power-on with work RAM, VRAM, CGRAM and OAM as they were
in mid-film: same start, no fault, title on time. No reads of unwritten work RAM
in any run where the detector was on. The reset line itself, and the cart's
state across it, cannot be simulated here. In the code the track is stopped
(`msu1_init`) before anything is cued, and the console's DSP is muted until the
sound driver runs.

**Sound.** The DSP was off mute when the track started and on every frame read
after it, through the film, the switch and the skips. The score lane's current
track (43.95 s) is silent from about 43.5 s, so stopping it at the title cuts nothing.

**Presses.** START for one frame at 28 more points: before the track starts, the first
frames, the card, the switch to the film (13 of the 15 frames around it), the start of the title's
song, and each of the last frames. Up to the switch every one gives the settled
title in 3 frames, exact to the pixel, with its song and one track stop. (One
point read 35 pixels off: the sun on the frame it steps, where my readout is a
frame ahead of the screen; it is right one frame later.) START held for 200
frames does not leave the title. A press on the title's own first frame opens
DRIVERS, as any press on the title does; someone skipping at the last instant
could meet it. Accept.

**After the opening.** The same script on the standard ROM, after a skip and
after a full film: title, DRIVERS, a new career, a car bought, race 1 driven for
1,500 frames, pause, exit, back to the title. At 10 of 11 stops the screens,
CGRAM, OAM and battery RAM are identical in all three. At the eleventh, the
first title after the full film, 35 pixels differ: the sun, one step of its
clock apart. No dropped race tick; the busiest frame uses
233 lines in each. No MSU-1 or IRQ-timer write after the title arrives.

**Interrupts.** The race's longest NMI (INIDISP to HDMAEN) goes from 33.26 to
33.37 lines; VBlank is 37. The stack's lowest byte used is $01DA. No
general-purpose DMA on channel 5 (`mdmaen_census.py`: channels 0-3 only). The
allocator's `vblank_alone` holds in the ROM: on the film frames the test checks,
three VRAM address writes and no OAM write; the undeclared case is refused.

**Tests broken on purpose.** Film one frame late: caught (2 tests). Re-arm
removed: caught (3). Track not stopped on a skip: caught. Stale picture, black
picture: **not caught** (F3).

## Intervals no test looks at on screen

| interval | seen here |
|---|---|
| power-on to beat 0 (47 frames) | black |
| beat 0 to 4, the roll | F1 |
| the card, beat 4 to 9.6 | tests check the emblem and a pixel count; one frame looked at by eye, words and lines right |
| the film but for 2 frames | clean (F3) |
| title frames 3 to 124 after a film or a skip | differences from the still title only where the sweep, glints and prompt are, and the same sequence for all 7 skip points |
| the roll in PAL | not captured by me; F1's cause is the same there |
| the film in PAL | the lane's test: memory every frame, screen two frames |

## Deviations (`opening_port_notes.md`)

All justified. The riskiest, `vblank_alone`, is a promise the allocator cannot
check; its guard is the VMADD / OAMADD count in the picture test, so keep it.

## Tests

```
test_fgt_opening.py, NTSC (-k "not test_pal")   24 passed, 5 deselected in 852.24s (0:14:12)
test_fgt_opening.py, SF_REGION=pal              24 passed, 5 skipped in 855.04s (0:14:15)
test_blank_bands_claim.py                       33 passed in 2.06s
test_forge_gt_intro.py       (standard ROM)     19 passed in 509.31s (0:08:29)
test_fgt_transitions.py      (standard ROM)     9 passed in 172.74s (0:02:52)
test_forge_gt_title_night.py (standard ROM)     32 passed in 693.59s (0:11:33)
rom0-check, time-check, cleanroom               ok
width-check 3, map-check 8, tick-check 2        FAILED (ok on the base)
```

## Not checked

The real film and score; O4; O9 and anything only a console shows (real busy
times, the MSU-1's level against the SPC); the reset line; PAL beyond the lane's
own tests; the work after `d434bf6e` except the readout; a race to the flag.
