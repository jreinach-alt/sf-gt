# Paper cuts — ROM0 relief (the far code bank), 2026-11-16

Branch `claude/fgt-rom0-relief` (from `8f79ece8`). The title scene and the
race's arm routines moved to FARCODE (`$FE:8000`); `make rom0-check` added.

- **surprise / HIGH — ld65 truncates a cross-bank `jsr` / `lda abs` without a
  word.** A `jsr label` whose label is linked in another bank assembles and
  links cleanly: the instruction keeps the label's low 16 bits and lands at
  that offset in the caller's own bank (checked on a two-segment toy: no
  range error, exit 0). The same holds for a DB-relative read of a far table.
  Nothing in the toolchain would have caught one missed thunk; it is now
  `make rom0-check`'s job (it reads ld65's debug info: each symbol's
  referencing lines, their segments and their source text), fault-planted in
  `tests/test_forge_gt_rom0.py`. Anyone adding a second code bank to another
  rail should take the checker with it.
- **surprise / MEDIUM — the emulator's power-on battery bytes are seeded per
  ROM image.** Work RAM, VRAM, CGRAM and OAM power on identical for two
  different builds under the harness's seed; the save RAM does not (it
  differs between two ROMs of the same game). An A/B trace of two builds
  therefore diverges on the frame the menu reads the battery — the save
  block's noise, then the menu's palettes — although both builds behave the
  same. Write the same bytes to `SnesSaveRam` at frame 0 of both runs before
  comparing. Cost ~15 min of chasing a "difference" that was the harness's.
- **clunky / LOW — a worktree-isolated agent's shell refuses compound commands
  that name git** (and some long python one-liners) as "too complex to
  verify": every git step has to be its own call, and multi-step inspection
  goes into scratch scripts. Cheap once known; it cost a few retries.
- **easy / LOW — the debug info was one flag away.** `ca65 -g` plus
  `ld65 --dbgfile` gave per-file, per-scope and per-line byte attribution of
  ROM0 (spans, scopes, symbol references with resolved values) without
  changing one byte of the image. A per-feature ROM0 table from it would be a
  cheap addition to the allocation report.
- **clunky / LOW — the GT Makefile recipe was the merge hazard, not the asm.**
  The first trial merge with engine-audio conflicted on the one `ca65` line
  both branches edit (`-g` vs `$(FGT_TAD_DEFS)`); `-g` now rides on
  `FGT_INC += -g`, a line of its own. Likewise a HANDOFF bullet placed beside
  race2's and tuning's edits conflicted and was moved.
- **surprise / LOW — a session's scratch directory is shared with parallel
  agents of the same session.** Two commit-message files this sprint wrote
  there (`msg1.txt`, `msg2.txt`) were overwritten mid-sprint by another
  branch's agent writing its own messages under the same names. Nothing was
  lost (the commits had been made), but scratch files meant to outlive one
  step want names no other agent will pick (a sprint prefix).
