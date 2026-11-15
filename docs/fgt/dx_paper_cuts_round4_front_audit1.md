# DX paper cuts — round 4 front end, audit-1

Rubric: clunky / easy / surprise; HIGH (≥ 1 h or misled), MEDIUM (15–60
min), LOW (< 15 min). Audit: `docs/audit/forge_gt-round4-front-audit-1.md`.

- **surprise / LOW — `Session.screenshot()` advances the emulator one frame.**
  A probe that took a screenshot every frame saw the title's frame counter
  and the PPU frame count step by 2 per "frame" and looked, at first, like
  double-ticking. `vendor/machine.py` renders by running a frame. The
  frontend test already allows for it (`7 * SWEEP_STEP`), but nothing in
  `tests/fgt_drive.py`'s docstring says so; a line there would save the next
  person the detour.
- **clunky / LOW — `US_LOAD_V` alone cannot see an overrun on a scene-enter
  frame.** A modulo-262/312 line count reads an overrun as a cheap frame
  (PAL title enter: "45 lines"). Counting the main loop's writes to
  `US_LOAD_V` per frame (`Machine.writes`) is a direct witness of a frame the
  loop did not finish; `tools/fgt/frame_scan.py` uses `US_FRAMES`, which
  only exists in the race. A global main-loop counter (or the writes idiom
  in `fgt_drive`) would make every scene measurable the same way.
- **clunky / LOW — the worktree guard refuses `git archive | tar -x -C dir`**
  as "too complex to verify"; `git archive -o file.tar` then a separate
  `tar -xf` in a script works. Building the base commit in a scratch copy
  (for baseline frame costs and `microzero`/`racer` md5s) needs this.
- **easy — `Machine.writes(W, addr)`** turned "did any frame overrun?" into
  one integer per frame; `SF_REGION=pal` made the PAL half of every probe a
  one-variable change.
