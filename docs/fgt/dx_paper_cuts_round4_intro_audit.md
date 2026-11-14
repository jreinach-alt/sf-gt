# DX paper cuts — round 4, the power-on intro (audit)

Rubric: clunky / easy / surprise; HIGH (≥ 1 h or misled), MEDIUM (15–60
min), LOW (< 15 min). Audit record: `docs/audit/forge_gt-round4-intro-audit.md`.

- **surprise / LOW — the `superforge` MCP server was down for the whole
  audit** (connection closed at session start). Everything was done with
  scripts on `vendor/machine.py` + `tools/fgt/play.py`; no capability was
  missing, but OAM / CGRAM / VRAM inspection needed hand-written readers
  each time.
- **clunky / LOW — a worktree-isolated agent cannot pipe `git archive`
  into `tar` in one command.** The isolation guard refuses any compound
  command that names git in a form it cannot prove stays in the worktree.
  `git archive -o <scratch>/old.tar <rev>` as its own call, then `tar -x`
  in a second call, works. Worth a line in AGENTS.md's "build an older
  ROM for comparison" recipe (the audit protocol asks for exactly this).
- **surprise / LOW — tracebacks from a copied tree name the ORIGINAL
  tree's paths.** Plants were run in `rsync` copies of the worktree; the
  copied `tests/__pycache__` (pytest's assertion-rewritten `.pyc`) carries
  the original `co_filename`, so a failure in the copy prints the
  worktree's path. Cosmetic (`__file__`, and so `SUPERFORGE`, the build and
  the ROM, are the copy's — confirmed by the copy's ROM md5 changing and
  the worktree's not), but alarming the first time. `--exclude=__pycache__`
  on the copy avoids it.
- **clunky / MEDIUM — the frame-cost probe measures only the path nobody
  takes.** `tests/fgt_intro_probe.py` (and the impl's scratch `cost.py`)
  watch the intro played through; the frames where START skips it were
  never measured, and on NTSC a skip during the title song's load (intro
  frames 0–~57) runs one frame long (A-3 in the audit). A frame-cost probe
  for any skippable sequence should drive the skip at each phase too; the
  `writes(W, US_LOAD_V)` delta (exactly 1 a frame) is a cheap, direct
  missed-frame detector for it.
- **easy / LOW — `Machine.writes()` as a missed-frame oracle.** Counting
  the main loop's writes to its frame-cost stamp between two `advance(1)`
  calls (1 = the loop finished in the frame; 0 = it ran over) needs no
  game-side counter and no per-scene symbol. Worth naming in AGENTS.md next
  to US_LOAD_V.
- **clunky / LOW — the box was shared with other agents' suites**: eight
  cores, six test modules of this audit plus two other agents' runs, so a
  60-case skip sweep took ~25 min and plants were run two at a time.
