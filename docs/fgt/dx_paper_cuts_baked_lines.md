# SUPERFORGE GT — paper cuts: the baked-lines spike (2026-11-13)

Severity rubric as `docs/dx_paper_cuts.md`: HIGH ≥ 1 h or misleading; MEDIUM
15–60 min; LOW < 15 min.

## Baked-lines spike (GRAND CIRCUIT, `claude/fgt-baked-lines`)

- **surprise / HIGH — the ROM is full and nothing says so.** HANDOFF, design
  and the audits never mention that the 4 MB image has 18,692 bytes of free
  claim space (`build/fgt/allocation_report.txt`, ROM line). Any plan that
  adds per-circuit data (this spike's first sketch was world x/y per line
  per 8 texels: ~47 KB for one circuit) has to start from that number. The
  spike's data format was redesigned around it (centre line once, lines as
  byte offsets); the rollout needs ROM reclaimed (the doc's rollout plan).
  Fix: put the free ROM figure in HANDOFF §1 and in design §2.4's budget
  table, and have `make forge_gt` print it.

- **surprise / HIGH — my first per-tick cost estimate was half the truth.**
  Counting instructions at ~1 line per ~200 cycles said a follower would
  cost 2–3 lines a tick; the profiling stamps measured 8–9. On this rail
  nearly every data access is to work RAM or a slow ROM bank (8 master
  clocks), the race's DP is in work RAM too, and HDMA (all eight channels)
  plus refresh take a slice of every line. The stamps (`FGT_PROF`) were the
  only honest instrument; two rounds of rewrite followed. Fix: a line in
  AGENTS.md's "Estimating a cycle count" anti-pattern with this rail's
  measured rate (roughly 160 CPU cycles of useful work a scanline in the
  race's active display), and `tools/fgt/rival_cost.py` as the example.

- **clunky / MEDIUM — eight profiling stamps, six used, one taken by the NMI.**
  `US_PROF` had room for two more; looking inside one rival's tick needed
  seven. Widened to sixteen (`FGT_PROF5`: stamps for car 5 only), which also
  showed that inserting a profiling macro in `fgtr_car` overflows its
  branches — the follower dispatch moved to `fgtl_car` to make room.

- **clunky / MEDIUM — audit-8's pack driver was not in the tree.** A8-1's
  binding frame needs a driver that never pulls out (`noline`); only the
  audit's own scripts had it. Added as `frame_scan.py --noline` /
  `field_sweep.pad_for(state["noline"])`.

- **surprise / MEDIUM — lines that cross make a fixed rejoin offset unsafe.**
  The first passing build switched a car onto another line by giving it a
  fixed offset from the new line and S-curving that to zero; where the two
  lines crossed (an S between opposite bends) the car was carried 20 texels
  off the road (spike1: 1, 71 and 55 off-road ticks in a race). The rejoin
  between lines now runs between the two lines as they are where the car is
  (`fgtl_ddiff`). Any future maneuver library must interpolate between the
  lines' current positions, never a frozen offset.

- **easy / LOW — the emulator reports uninitialised reads.** A new race
  counter (`US_PASSN`) incremented before it was ever cleared printed
  `[CPU] Uninitialized memory read` into every log — caught in minutes.
  Worth knowing it is on by default in `Machine`.

- **clunky / LOW — the worktree guard refuses long heredoc commands.** A
  Python heredoc that patched an `.asm` file was refused as "too complex to
  verify" twice; writing the patch script with the Write tool and running it
  works. (Known from the brief; cost a few minutes each time anyway.)

- **surprise / MEDIUM — `Machine.take_screenshot` runs the console a frame.**
  A rejoin traced with screenshots every third frame showed the offset
  jumping twice as far on the frame after each screenshot (a "hard" 0.25
  slope that the test, run without screenshots, never saw: 0.156). One
  check settles it: `US_TICKS` steps by one across a `take_screenshot`
  call. Any tool that measures per-frame motion while taking screenshots
  (this spike's `lines_watch.py --shots`; other tools that take pictures
  mid-race were not checked) measures a different race from the one without.
  Fix: document it on `Machine.take_screenshot`, or capture without
  stepping; meanwhile, never take numbers from a run that took pictures.
