# SUPERFORGE GT — paper cuts: round 4, the race side

Branch `claude/fgt-round4-race` (from `claude/fgt-baked-lines` at
`d681a89f`). Tags as `docs/dx_paper_cuts.md`: clunky / easy / surprise ×
HIGH / MEDIUM / LOW.

## Round 4, race requests (2026-11-14)

- **surprise, MEDIUM — "the 4th track" and "the one short S-curve" point at
  two circuits.** By career order the fourth circuit is NEON HARBOR (STREET
  CUP 1), and the sweeps say it is the easy one (the pack driver wins it);
  its one short S is the Dog-Leg. But the S-curve that is measurably quicker
  FLAT OUT than braked is RED MESA's Narrows (the id order's fourth): 344
  ticks flat out against 365 braked from top speed in the HALCYON C, where
  NEON HARBOR's Dog-Leg was 475 flat out (bouncing off its walls) against
  469 braked. The brief's rule (NEON HARBOR settles it) decided it; the
  record (§2 of the impl record) carries both numbers so the owner can say
  which one was meant. Cost: an hour of probing before the geometry could
  be chosen.
- **clunky, MEDIUM — no tool says how fast a stretch of a circuit can be
  driven.** A "least-curvature line through the floor's room" estimate
  (scratch, numpy: a projected biharmonic smoothing) converged too slowly to
  be useful and gave radii below the centre line's; the answer came from
  the emulator instead — the player's car put on the line at top speed and
  driven through the stretch flat out and braked over a grid of brake points
  (scratch `sprobe.py`, then `test_the_dog_leg_cannot_be_taken_flat_out`).
  Each grid is minutes of emulated driving; a `tools/fgt/` version with the
  grid as arguments would have saved the scratch round.
- **surprise, MEDIUM — new race variables read at setup before they are
  set.** `US_NOCATCH` was first written at the end of `fgtr_arm`, after
  `fgtl_arm` — whose per-car `fgtl_station` already computes a first pace
  (`fgtl_pace`, which reads the switch). The uninitialised-read detector
  caught it (`$0013C0`) in the first probe; the race's setup order is not
  written down anywhere a new variable's author would look. Moved before
  `fgtl_arm`, with a comment.
- **clunky, LOW — background Python logs are empty until the end.** A
  scratch probe run in the background with `print` (no `flush=True`) wrote
  nothing to its log for ten minutes; looked hung. Every scratch tool now
  flushes.
- **clunky, LOW — the shell refuses some heredocs and compound commands.**
  As the brief warned: edits went through small scripts written with the
  Write tool instead.
- **surprise, MEDIUM — one design depends on another's output.**
  `design_hard` prefers each slot's NORMAL car (to keep the HARD field the
  same cars where it can), so redesigning a NORMAL field after its HARD one
  silently made the HARD record stale. `test_fgt_tools` caught it (STREET
  CUP 1), at the cost of a rebuild and a re-run of that event's HARD races.
  Design order is NORMAL, then HARD; the tool does not say so.
- **surprise, MEDIUM — a fault plant that stayed green.** The pole-start
  test drove 30 s and checked every rival's line and surface, and passed
  with rival 5 planted ON the player's slot (the cars pushed apart and
  raced on). Added: no two cars' boxes touch on the grid; red on the
  plant. The lesson the record already has (a test reads the output it
  claims), once more: "the start is not broken" includes the grid.
- **clunky, HIGH — the machine is shared and nothing says how busy.** The
  baked-lines audit and the title agent ran ~20 emulator processes beside
  this one; races ran at a third of real time (a 220 s race took ~860 s)
  and the load average sat near 29 on 4 cores / 8 threads. Stopping the
  scratch batch runner (TaskStop) killed its children too — a dozen
  minutes of solo laps lost. Batch runners now start with nohup and are
  never stopped mid-batch.
- **clunky, LOW — the name tripwire reads plain English.** `make cleanroom`
  matched a retail title in an ordinary phrase of the record ("flat-out"
  followed by the noun for one pass of a car: its pattern allows any
  separator between two common words). Reworded; quoting it here tripped
  it a second time.
