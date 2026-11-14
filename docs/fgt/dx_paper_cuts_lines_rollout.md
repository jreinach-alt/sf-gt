# SUPERFORGE GT — paper cuts: the baked-lines rollout (all six circuits)

Branch `claude/fgt-baked-lines`, after the spike (`0591f2ce`). Tags as
`docs/dx_paper_cuts.md`: clunky / easy / surprise × HIGH / MEDIUM / LOW.

## The rollout (2026-11-13)

- **surprise, HIGH — the allocator's "ROM free" is not the cartridge's.**
  `build/fgt/allocation_report.txt`'s `ROM used/capacity` counts only the
  windows the packer has MATERIALISED (it grows the list as claims need
  windows); `vendor/rom/lorom_4m.cfg` links windows 1–125, and on the
  spike's build windows 123–125 were empty and linkable (96 KB) — checked
  byte for byte in the image. The spike reported "4.4 KB of the ROM left"
  from the report's line, and the owner's ROM decision ("option 1, let's
  try to pack this in") was made on that number; the real free space was
  ~100 KB. Fix: the report (or `blob_order.py`) should print the free space
  against the linker's window count, not the materialised one. Until then:
  `python3` over the report's placements plus the cfg's window count (this
  rollout's `holes.py`, scratch).
- **clunky, LOW — `no_literals` reads a small immediate as an address.**
  `and #2047` / `adc #512` in fgtl_lines.asm (fgt_sin byte offsets) were
  refused as "an allocated address (WRAM claim ES_FGT_TXT_BUF)". The tree's
  idiom is an expression (`#((1 << 11) - 1)`, `#(1 << 9)`), as fgtr_unit
  writes it; nothing says so where the refusal is printed.
- **clunky, LOW — `.repeat SYMBOL` inside a scene's `.scope` needs `::`.** A
  generated equate used as a `.repeat` count inside the race scope is
  "Constant expression expected" unless written `::FGT_N_TRACKS` (the
  spike already did this for `FGT_CATCH_NEAR_SHIFT`; easy to miss again).
- **surprise, MEDIUM — a test aid that silently stops doing anything.**
  `tests/fgt_drive.py rivals_away` moved each rival's CF_X half a world and
  zeroed its speed. A follower's position is worked out from its station
  every tick, so the move is undone on the next tick and a rival sits on
  the grid in the player's way; nothing failed to say so. Rewritten to move
  the follower's line point (CF_QX, the way to the next station zeroed) and
  zero its pace (CF_TGT / CF_TGTE). Any tool that pokes a rival's position
  needs the same (`field_sweep.py park_rivals`).
- **surprise, LOW — DP scratch spent by a callee in a setup loop.**
  `fgtl_arm` kept the grid table's base in `RC_T` across `fgtl_station`,
  which spends `RC_T` (the pace's scratch): cars 2–5 read their slots from
  garbage. Caught at once by the first boot (stations of 49980). The race's
  direct page has no spare word; recompute per iteration.
