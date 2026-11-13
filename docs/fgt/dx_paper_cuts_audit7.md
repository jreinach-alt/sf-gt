# Paper cuts — audit-7 (validation of the remediation of audit-6), 2026-11-13

Rubric as `docs/dx_paper_cuts.md`: the feeling (clunky / easy / surprise) and the cost (HIGH ≥ 1 h
or actively misleading; MEDIUM 15–60 min; LOW < 15 min).

- **surprise / MEDIUM — `US_LOAD_V` cannot measure a frame longer than a frame, and the record
  quoted one as if it could.** The design record's §5 gives "the race's first frame, while the
  screen is still dark (setup …), 244 of 262". The scene switch that runs the race's `enter`
  (forced blank, NMI masked) spans about five frame periods on both consoles; the scanline the
  main loop stamps when it finally finishes is line 207 of the fifth, and `207 + 262 − 225 = 244`
  is that stamp read as if the work had started at line 225 of the frame before. The stamp is a
  scanline, not a duration: any work that crosses a VBlank wraps. Found by writing a sentinel
  (`$FFFF`) into `US_LOAD_V` before every emulated frame and counting the frames on which the main
  loop did not overwrite it. Suggestion: `frame_scan.py` and the region probe should both use that
  sentinel (or the PPU frame counter) rather than the stamp alone; `frame_scan.py`'s check of
  `US_FRAMES` stepping by one catches an overrun mid-race but not a multi-frame scene switch.
- **clunky / LOW — the `superforge` MCP server did not connect (`CONNECTION_CLOSED`)** and `fetch`
  is missing `uvx`; everything here went through scripts in scratch. No loss, but AGENTS.md's
  tool table was unusable this session.
- **clunky / LOW — the Mesen2 source is not on this machine** (`/tmp/Mesen2` holds only the built
  `InteropDLL`), so CLAUDE.md's "check the emulator's source" step for the multiplier's register
  semantics fell back to fullsnes (`docs/reference/fullsnes.txt` "SNES Maths Multiply/Divide").
  A `find /` for it costs minutes on WSL; say in AGENTS.md where the source is (or is not).
- **surprise / HIGH — "whole race" frame scans stop at the flag.** `tools/fgt/frame_scan.py`
  loops `while … US_PHASE < 2`, and the region test's mid-race scan is its first 20 s; the
  record calls the result the race's binding case. The dearest PAL frame I found (an overrun) is
  twelve frames AFTER the flag, when the podium sting starts loading — still on screen, still a
  dropped frame. A scanner named for whole races should run to the scene's exit. (Audit-7 A7-1.)
- **clunky / MEDIUM — a race recorder that checks the cached line offsets against a model of
  the old arithmetic on every frame was the cheapest way to prove `fgtr_geo` exact.** Worth
  keeping as a tool: `an7.py`'s `geo` / `line_model` plus the per-frame `CAR_LWP/LDX/LDY` read
  catches a line-work starvation like the "odd cars never get a line" bug directly, not through
  its effect on lane positions.
- **clunky / MEDIUM — SELECT "every N frames" as a load hunt is self-defeating**: each rescue
  sends the player back, the pack leaves, and a 54,000-frame run measures rescues alone (and
  never reaches the flag, so it runs to its cap: ~35 min of a worker). Press SELECT only while
  a rival is within a few car lengths.
- **easy / LOW — `q.sh` workers on one flock'd queue file** let me reprioritise (move the menu
  and probe runs ahead, drop jobs) mid-run without killing anything; the parallel race budget
  was the machine (8 cores), not the scripts.
- **clunky / LOW — the "better" bracket driver is not better on every circuit.** Audit-6's
  `late` (corners at 106 %) finishes 4th on ROOKIE CUP 2 and 5th on WORLD GP 2 on this build;
  a bracket needs a driver that is better by construction (e.g. the sweep's driver with only
  braking improved), or the bracket's direction has to be measured per event.
