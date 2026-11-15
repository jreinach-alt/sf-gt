# SUPERFORGE GT — tuning phase 1: paper cuts

Tags as `docs/dx_paper_cuts.md`: the feeling (clunky / easy / surprise) and
the cost (HIGH ≥ 1 h or misled; MEDIUM 15–60 min; LOW < 15 min).

## Tuning phase 1 (2026-11-15)

- **surprise / MEDIUM — a latent read past a ROM table surfaced only because
  the ROM layout moved.** `fgsh_set` with model `FGSH_NONE` compared the
  caller's Y (noise on every "no car" call site) against the paint shown, so
  it often re-armed the palette upload for model 255: `fgsh_nmi` then read
  `fgt_car_paints_bin + 255 * 32 + paint * 10`, which runs off the end of the
  blob's bank. Harmless garbage in a palette nobody shows while the blob sat
  low in its bank; once the new tuning blobs moved it to bank $7D the read
  crossed into $7E — work RAM — and the walk's uninitialised-read test went
  red on the way to HOME. Cost: ~25 min of bisecting (the read address moved
  with the code size, which pointed at a code-layout-dependent pointer, then
  the per-frame read counter on that byte put it in the first menu tick's
  VBlank). Fixed at the source: a turntable told "none" no longer reads the
  paint (`fgt_show.asm fgsh_set`). Lesson: `get_uninitialized_reads` plus
  `Machine.reads(addr)` frame by frame finds the frame; bisecting the build
  finds the routine.
- **surprise / MEDIUM — "parked" is not "invisible" for a 32 x 32.** The tags
  first parked their sprites as 32 x 32 at OAM y 224 (drawn from line 225:
  the last row is line 256 = line 0). The menu suites passed; the race-rules
  suite's whole-race check (no sprite wraps past the bottom onto the top)
  caught it 25 minutes in, in the race's first frames, where the menu's last
  OAM is still up. Parked sprites are now small at 240, and only drawn
  32 x 32s are large. Run a race module, not just the menu's, after any
  menu OAM change.
- **surprise / LOW — a scratch script named `inspect.py` shadowed the
  standard library.** A debugging script in the scratch directory, imported
  beside a test module, broke pytest's own import (`from inspect import
  CO_VARARGS`). Name scratch scripts with a prefix.
- **clunky / LOW — the worktree guard refuses heredocs and any compound
  command it cannot parse**, including a harmless `python - <<EOF`; scripts
  have to be written to scratch first and run plainly (the brief warned).
- **clunky / LOW — the `superforge` MCP server was not connected** for this
  session; the emulator was driven through `vendor/machine.py` directly.
- **easy / LOW — the screenshot crop's row is OAM Y.** A sprite drawn from
  OAM Y lands on the crop's row Y (the PPU draws from line Y + 1 and the crop
  starts at scanline 1: `tests/frame_geometry.py`). Measured with a 5 x 5
  offset search before writing the pixel checks; `fgt_drive.show_opaque_box`
  uses Y + 1 for a different frame of reference, so do not copy it for
  screenshot comparisons.
