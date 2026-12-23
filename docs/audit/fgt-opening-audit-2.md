# SUPERFORGE GT opening: audit-2

Commit checked: `cc3bd3c8`, against audit-1's findings on `d434bf6e`. Research
only; nothing fixed. Lockstep core, the real film and track (1,216 / 1,011
pictures NTSC / PAL, 43.953 s) unless a line says otherwise.

**Verdict: VERIFIED. F1 to F5 are closed, and no regression was found.** Two LOW
notes for later (N1, N2). Nothing stands in the way of the console run.

| | verdict | where | own measurement |
|---|---|---|---|
| F1 emblem scrap | VERIFIED | `tools/fgt/open_fx.py:71` (parked sprites are small) | below |
| F2 film check verdicts | VERIFIED | `game/forge_gt/msu1/film_check.inc` `@held`, `fc_any`; `scenes/opening.asm` `exit_far`, `op_go` | below |
| F3 picture test | VERIFIED | `tests/test_fgt_opening.py` `test_every_picture_goes_up_whole...` | below |
| F4 gates | VERIFIED | labels, contract, TICK notes in `opening.asm`, `msu1_fmv2.asm` | width-, map-, tick-, time-check, cleanroom, rom0-check: exit 0 |
| F5 slow-cart switch | VERIFIED | `engine/features/msu1/msu1.asm:77` (`::MSU1_BUSY_SIM`) | below |
| F6 | accepted before; not looked at | | |

## F1

Own script, not the lane's reference picture: every display frame from power-on
to beat 4 + 4 frames captured (NTSC 0..136, PAL 0..114, none missing), and all
lit pixels boxed. Black to beat 0 + 13 (NTSC) / + 11 (PAL); from there one box
at most 66 px a side, never above line 60, never moving back, ending at x
179..232, y 85..138. Also looked at by eye (NTSC, every third frame).

A skip at nine points (beats 0.3, 1.5, 3, 5, 7, 9.8, 12, 60, 119), then 66 (NTSC)
or 56 (PAL) frames captured with none left out. In all 18 runs: at most one more
frame of what was there, two or three black frames, then the title from its first
frame, with nothing lit beyond the standard ROM's own title on the same effect
frame. The lane's test starts at the title's third effect frame; these include
the frames before it.

## F2

The port made really busy, not the player's state written:

| the check ROM with | NTSC | PAL |
|---|---|---|
| the VBlank poll answering busy for ever (two bytes of the ROM patched) | PROBLEM / NO PICTURE SHOWN, 0, FLAG 1 | the same |
| busy 60 polls a wait | NO FAULTS, 1215 | NO FAULTS, 1011 |
| busy 115 polls | PROBLEM / A TOTAL IS NOT 0, 1037, SEEK 3 | the same, 881, SEEK 2 |
| busy 200 polls | PROBLEM / A TOTAL IS NOT 0, 968, SEEK 2, FLAG 1 | the same, 653, SEEK 3, FLAG 1 |
| the dead port, skipped at beat 40 | SKIPPED / AT PICTURE 0 PROBLEM, FLAG 1 | the same |

With the dead port the emblem stands and the title still comes. PICTURES
MISSING was reached only by the lane's test, which writes the player's state:
every real cause tried here also counts a re-seek or sets the flag, and those
verdicts come first.

**N1 (LOW).** With a dead port, a skip before the seek-timeout flag is set (120
polls: up to about beat 10.5 NTSC, 12 PAL) says SKIPPED / AT PICTURE 0 and not
PROBLEM. Seen at beat 11 on PAL. Only a whole run is a verdict on the cartridge.

## F3

Two ROMs with the player itself broken for picture 30 (assembled from a changed
copy, short test film): one never switches to the picture's buffer, one leaves
the screen black. Both now fail, on the right frame:

    AssertionError: display frame 270: the screen is not picture 30

The same recipe without a change gives the released md5 and passes. The test
stops 4 frames before the title; captured separately, those frames are the
film's last picture, then two black, then the title on its due frame, NTSC and PAL.

## F5

Both of `MSU1_STATUS`'s expansions carry the busy code in the slow-cart ROM's
bytes ($3F004E, $3F0128). Its emblem, picture and beat-126 tests pass at 40
polls, and the table above shows longer waits do delay the film.

## The emblem test's new rule

**N2 (LOW). It can pass wrongly on its own, and the picture test covers it.** The rule asks
only that the screen is *not the emblem* on the due frame, not that it is the
right picture. A ROM that shows black for the first new picture passes it; the
picture test fails there (`display frame 212: the screen is not picture 1`).
The due frame is also read from the film file, so a film file that holds the
emblem too long is "right" by definition. The real film holds it for pictures
0..3 (NTSC) and 0..2 (PAL); picture 4 / 3 is the first to differ, by 41 pixels.

## Builds

Clean builds in this worktree, and again by `publish.py`:

    30301c3ffba10d28f17b32e79c002153  forge_gt.sfc
    b233ce77c8fe19feca3a811689d1eecb  forge_gt_msu1.sfc
    1ea678638c81563f061f694ee0be5e67  forge_gt_msu1_check.sfc

The readout's strings are absent from the standard and the enhanced ROM.
`publish.py audit2 --film ... --dest <own folder>` copied both builds with the
film and the track, byte for byte; with an untracked file in the tree it refuses.

## Red before this work

All three fail on `29b32e4a` and on `cc3bd3c8` with the same message:

- `test_fgt_exhirom::test_a_bank_tiled_run_...`: "ROM asset space full" (the
  byte count in it is 6,191,104 on the old commit, 6,187,008 on the new)
- `test_forge_gt_rom0::test_the_asset_windows_...`: the same, same two counts
- `test_fgt_tools::test_every_generated_blob_...`: "the padding after
  fgt_ui_title_chr.bin is not zero", identical

## Tests

    test_fgt_opening.py, NTSC, real film        35 passed, 9 deselected in 923.49s (0:15:23)
    test_fgt_opening.py, PAL, real film         35 passed, 9 deselected in 877.89s (0:14:37)
    test_fgt_opening_check.py, NTSC, real film  11 passed in 377.34s (0:06:17)
    test_fgt_opening_check.py, PAL, real film   10 passed, 1 skipped in 191.98s (0:03:11)
    slow-cart build, 3 tests, short film        3 passed, 41 deselected in 94.11s (0:01:34)

(The deselected ones are `test_pal`, which starts the PAL half; that was run
directly.) `test_allocator.py` with
`test_blank_bands_claim.py`: `78 passed in 1.89s`.

## Not checked

Anything only a console shows; the film's look and the track's sound; the save
fix `4a207873` (accepted before); the standard-side intro, title and transition
modules; a port that goes dead in mid-film; `make gates` as a whole.
