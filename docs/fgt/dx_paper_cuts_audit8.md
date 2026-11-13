# forge_gt — audit-8 paper cuts (validation of remediation-7, 2026-11-13)

Friction met while validating `docs/audit/forge_gt-remediation-7.md` (report:
`docs/audit/forge_gt-audit-8.md`). Tags as `docs/dx_paper_cuts.md`.

- **surprise / MEDIUM — the dearest frame depends on the driver, and every tool scans one driver.**
  `frame_scan.py`, the region probe and the record's frame table all use the sweep's driver. A
  driver who sits in the pack (`noline`) found WORLD GP 1 PAL at 299 / 312 on the new field (293 on
  the old); the sweep driver reads 275 there. Audit-6 and audit-7 each found their binding case the
  same way (varying the driver). `frame_scan.py` could take a `--driver` knob (the bracket's
  `pad_var` is a dozen lines) so the next field change is scanned with more than one driver.
  (A8-1.)

- **clunky / MEDIUM — nothing scans past the start of the race's fade.** `frame_scan.py` now runs
  through the run home but stops when the scene manager begins to leave; the fade, the switch, the
  menu's RESULTS song load (the dearest frame on the way home on NTSC: 229–235 / 262) and the garage
  song's load are outside every tool and test. I wrote `e8_race.py` (audit-7's `e7_race.py` + the
  menu, TAD's state and the S-DSP each frame) in scratch to see them. Worth folding into
  `frame_scan.py --to-menu`.

- **surprise / LOW — `--calibrate` silently uses whatever catalogue the tree has.** The dicts in
  `field_estimate.py` are reproducible exactly from logs of the "before" build, but only with
  `gen_game_data.py` from `25b32754`; from the tree it gives different numbers for the six changed
  events with no warning. Cost ~10 minutes. The logs carry no record of the field they raced.

- **clunky / LOW — the TAD loader's state has no symbol.** `$1F02` (state), `$1F03` (slice), `$1F09`
  (bytes left) come from `tad-audio.s`'s `.bss` order (the remediation's scratch had them as
  constants); neither the symbol map nor a label file lists them. A `--dbg`/label export of the TAD
  `.bss` would make "is the slice restored?" a one-line read.

- **easy / LOW — `Machine` has no reset button.** A soft reset mid-race could not be exercised; I
  reasoned it from `main.asm` (the boot path sets the slice) and the power-on frame.

- **clunky / LOW — the `superforge` MCP server did not connect** (`CONNECTION_CLOSED`) for this
  session; everything went through scripts and `MesenRunner`/`Machine` directly.

- **easy — oversubscription is fine but slow.** Suite (≈10 processes) + 4–6 race workers on 8 cores
  ran at load ~20; nothing timed out (no per-test timeouts), the race-rules module took 34 min. The
  queue-file worker pattern (`flock` on a line list, appendable while running) from audit-7 again
  paid for itself; appending a tag that already ran re-runs it — check before appending.
