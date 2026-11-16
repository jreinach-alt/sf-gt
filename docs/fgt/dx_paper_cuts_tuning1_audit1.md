# SUPERFORGE GT — tuning phase 1, audit-1: paper cuts

Tags as `docs/dx_paper_cuts.md`: the feeling (clunky / easy / surprise) and
the cost (HIGH ≥ 1 h or misled; MEDIUM 15–60 min; LOW < 15 min).

## Tuning phase 1 audit-1 (2026-11-15)

- **clunky / MEDIUM — a two-process emulator cap makes an audit serial.**
  The suites alone (one module a process) are ~2.5 h of emulator time; at two
  processes they hold both slots for ~85 min, and every emulator question
  the audit itself has to ask (screenshots, a maxed car's race, the impact
  rows, the fault plants) queues behind them. Fault plants must also wait,
  because every module starts with `make forge_gt` in the same tree. What
  helped: a `--frozen` copy of the build (ROM, `assets/`, `symbol_map.json`)
  so the audit's own runs and the asm-only plants can share the tree's
  second slot once the suites thin out. A suite runner that frees a slot
  between modules (shortest-first per lane) would help more.
- **surprise / MEDIUM — a balance table in stat totals looked healthy and
  was not.** The record's ceiling table (maxed C 25 / 27 "inside" stock B's
  23–29) reads as overlap; eight solo-lap runs of one circuit
  (`field_sweep.py 6 --solo --laps --frozen`, ~4 min each) showed a maxed
  class-C car 3–13 % a lap slower than every stock B, and a maxed A quicker
  than the stock S. Stat totals weight HND like TOP; lap time does not.
  Lesson: any rule about "performance overlap" should be checked in lap
  time from the start — the tool exists and is cheap.
- **surprise / LOW — pytest's rootdir is the main checkout, not the
  worktree.** The `origin/main` lineage has no `pytest.ini`, so pytest walks
  up past the worktree and takes `<repo>/pytest.ini` from the unrelated
  local-main lineage (`pythonpath = . superforge_mcp/src`, `-v`). Harmless
  here (every forge_gt helper is imported by an explicit `sys.path.insert` of
  the worktree's own `tests/` and `tools/fgt/`, and the main checkout has no
  `tools/fgt` or `vendor/machine.py` to shadow them), but the header line
  `rootdir: <repo>` reads like the tests ran against the wrong tree. A
  one-line `pytest.ini` (or `conftest`-level `rootdir`) in the lineage would
  pin it.
- **clunky / LOW — the worktree guard refuses a `git -C <sibling worktree>`
  in a compound command**, so "which sibling build is the base commit's ROM?"
  cannot be answered by asking the sibling's git; the base-vs-branch timing
  comparison was done instead by a measurement plant in this tree (the
  upload call removed, rebuilt, measured, restored).
