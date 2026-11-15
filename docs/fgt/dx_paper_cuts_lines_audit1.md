# SUPERFORGE GT — paper cuts: audit-1 of the baked-lines rollout

Branch `claude/fgt-baked-lines` at `d681a89f`. Tags as
`docs/dx_paper_cuts.md`: clunky / easy / surprise × HIGH / MEDIUM / LOW.
The audit: `docs/audit/forge_gt-lines-audit-1.md`. Scratch:
`<scratch>/lines_audit1/`.

## Audit-1 (2026-11-14)

- **surprise, HIGH — a frame-end box overlap is not a contact.**
  `fgtr_collide` pushes a touching pair a texel apart each, in the same
  tick, along the axis they are furthest apart on; a touch that starts at
  8–9 texels is resolved before the frame ends. So every reader that tests
  `|dx| <= 9 and |dy| <= 9` on positions read after a frame (`lines_watch.py`
  `touch_rr` / `touched`, the start test's "no two rivals touching", and my
  own first `races.py`) sees almost none of them: the pass test's own
  scenario had 34 contact ticks between two rivals and 0 frame-end
  overlaps. The kernel's own witness is a follower's CF_HIT (re-armed to 8
  by `fgtl_bump` on every contact tick; for the player, `EV_CONTACT` in
  `US_EV`). Any future "without touching" assertion should read those.
- **surprise, MEDIUM — parking some rivals but not their stations.** A
  follower's position is worked out from its STATION; moving a rival's CF_X
  / CF_QX away and zeroing its pace leaves CF_ST where it was, and a rival
  behind it on the lap then "follows" it — at speed 0, for ever. My
  one-rival passing probe waited 20 minutes for a car that never moved.
  `field_sweep.park_rivals` parks every rival, so it never meets this; a
  helper that parks some must move CF_ST too (half a lap).
- **surprise, MEDIUM — the profiling build's rival stamps are stale on the
  race's first ticking frame.** `rival_cost.py` reports "worst 183 lines"
  (NTSC; 119 PAL) for the rivals in every race: it is the first frame of
  phase 1, where stamps 7/8 are left from the setup frame (the same frame's
  race tick reads 5 lines). The tool takes every difference at face value;
  a stamp pair outside the frame's own 0..1 window should be dropped, or
  the first frame skipped. It went into design §5 and §8 as a real cost.
- **clunky, LOW — `PLACE = N` hands the player's car to `fgtr_ai`.**
  Poking the player's CF_PLACE to 6 (field_sweep's "catch-up off" for parked
  runs) also makes the car "home": the run-home driver steers it and the pad
  is ignored. Fine for a parked player; a trap for a probe that wants the
  catch-up off and the player driving.
- **clunky, MEDIUM — shared machine, long suites.** With other sessions'
  emulators on the same 8 cores (load 20–40), `test_forge_gt_race_rules.py`
  took 1 h 28 min (the record: 43 min) and every race probe ran at ~0.4×
  real time. Budget audits for it, and trim queues early.
- **clunky, LOW — stopping a background chain killed its child queue.**
  `TaskStop` on a shell script that had started a queue runner with `&`
  took the runner's workers with it (two in-flight probes lost, re-queued).
  Start long-lived runners with `setsid`.
- **clunky, LOW — compound shell lines refused in an isolated worktree.**
  Heredocs, shell functions and multi-command lines naming git were refused
  as "too complex to verify"; writing every script to a file first (as the
  brief says) avoids it.
