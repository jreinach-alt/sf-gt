# Paper cuts — forge_gt gameplay round (handling, rival fields, drivers page, options, manual gears)

Orchestrator-side friction from the round that followed the owner's first
play-test. Tags: clunky / easy / surprise, and HIGH / MEDIUM / LOW cost.

## A balance sweep whose driver cannot overtake measures the driver, not the balance — surprise, HIGH

The first two sweeps of the new rival fields put the stock car LAST on events
the lap-time estimate said it should finish second in. A second-by-second
probe showed why: the scripted driver follows the racing line exactly, as
the rivals do, so it arrived behind the slowest rival and sat there for two
laps, bumping it. The fields were being judged by a driver with no way past.
About an hour went to doubting the handling change and the estimator before
the probe was written. **Rule kept:** a scripted driver used to judge
difficulty must be able to do what the judgement assumes a player does —
here, leave the line to pass. And print the pack once a second before
believing a finishing place.

## Equal top speeds are un-passable, whatever the lap-time gap says — surprise, MEDIUM

A rival 0.6 % slower a lap in the same car on a circuit that is all straight
is, for a player, a car that cannot be passed: there is no slipstream in the
model, and side by side the two are the same speed. The lap-time target for
"the car just behind a clean stock drive" had to move from about +1 % to
+2.5 % or more, and the estimator now refuses a rival closer than +2 %.

## `pgrep -f "[x]pattern"` still matches the shell that carries the pattern elsewhere — clunky, LOW

The bracket trick only hides the pattern's own text. A command line that also
names the file being matched (a heredoc that edits `sweep_dev.py`, then
`pgrep -f "[s]weep_dev.py" | xargs kill`) matches itself and kills its own
shell (exit 144). Collect PIDs with `ps -eo pid,args | grep "[s]weep"` in a
command that does not otherwise contain the name.

## Tests call `make` at module start — a second module in a chain can rebuild under a first — clunky, MEDIUM

Every forge_gt test module's fixture runs `make forge_gt`. Two pytest
processes started together are safe only while no source changes between
their starts; a chain (`pytest a; pytest b`) re-runs make when `b` starts,
and an edit made meanwhile rebuilds the ROM under whatever else is still
running. The dev worktree made long runs and edits possible side by side,
but the rule is still: no source edit that `make forge_gt` depends on while
any test process in that tree has modules left to start. Generated-data
edits were held back until the chain finished.

## A second work tree was the right call, late — easy, MEDIUM

Development stopped for each ninety-minute gate run until the owner asked why
there was no second work tree. `git worktree add` plus a symlink to the
emulator core (excluded in `.git/info/exclude`) and a separate emulator home
took five minutes. Do it at the first long test run, not the fifth.

## The save block had sixteen spare bytes; the menu had spare page slots — easy, LOW

Initials and options went into bytes 48..51 of the existing 64-byte block,
under the existing checksum, with no format change for the rest; three slots
are three copies of the same block. The menu's page tables took three more
rows. Both were cheap because the first build left room on purpose (design
record §3). Worth repeating: leave the spare bytes, write down that they are
spare.

## A runner script's default silently overrode the tool's — surprise, MEDIUM

The sweep driver's pass offset was changed from 22 texels to 18 in the driver
itself; the shell wrapper that ran it twelve events wide still passed
`${4:-22}`. Two more sweeps "showed" ROOKIE CUP 1 unwinnable (fifth, 5 % of
the race on the grass) while a single traced run of the same ROM, started by
hand, finished second with no grass at all. A default belongs in one place.
The sweep is now a committed tool (`tools/fgt/field_sweep.py`) whose only
copy of the number is its own constant, with the two failure modes written
in its header.

## Session close-out (2026-11-12)

- **The audit of this round was stopped before its report** — surprise,
  MEDIUM. The owner closed the session while audit-5 was about two hours in
  (test re-run done and green, experiments running, nothing written to the
  tree). The round is therefore implemented and self-verified, not audited;
  `docs/fgt/HANDOFF.md` §3 says so and says where its logs are. An audit that
  writes its findings file as it goes, instead of at the end, would have left
  something usable.
- **The self-kill, a third time** — clunky, LOW. `ps … | grep -E "[a]udit5/"
  | xargs kill` in a command that later ran `ls $S/audit5/logs`: the bracket
  hides the pattern, not the other mention. It killed the forty-odd strays
  and its own shell. Write the PID list in one command and kill in another.
- **A lap-time estimate is not a field** — surprise, HIGH. The point-mass
  estimate the fields were designed with is within a couple of points on four
  circuits and eleven points optimistic for rivals on the walled one; the
  sweep found the symptom (the stock car wins there) and only per-car lap
  times (`field_sweep.py --laps`, added at the very end) found the cause.
  Measure the thing being designed — every car's lap time — from the first
  sweep, not the finishing place alone.

## Round 3 (2026-11-12, orchestrator; the owner's second requests + audit-5)

- **The scripted driver had the rivals' bug, and nobody had looked** —
  surprise, HIGH. The rivals were found to cut every bend by ~1.2 texels per
  256th of turn (they aim two waypoints ahead) and the kernel was corrected;
  the sweep's own driver aims the same way and was left cutting. Its passes on
  the inside then landed on the grass, and two RED MESA events "dropped" to
  fourth and sixth — about an hour of redesigning fields before a per-tick
  trace showed the driver, not the field, leaving the road. **Rule kept:**
  when a fix changes how the AI drives, apply it to the measuring driver too,
  or the measurement drifts with it.
- **Every AI change moves every event's balance** — clunky, HIGH. Lanes, the
  cut correction, rival overtaking (tried, removed), the catch-up's coast:
  each one shifted places on events nobody touched. A full twelve-event sweep
  is ~30 minutes under load; budget one per kernel change, and do the field
  design LAST, after the AI is settled.
- **Rival overtaking is a balance change, not a polish** — surprise, MEDIUM.
  Lane-swapping to pass broke up trains as intended, and moved four events
  off their place and the PAL frame to 297/312. Taken out; the fields avoid
  trains instead (the 92 % straight-line rule on WORLD GP 1).
- **A cost spike that is not where you look** — clunky, MEDIUM. The lines'
  first measurement put the extra frame cost at the start; moving the work to
  race setup changed nothing. A frame-by-frame comparison of old and new
  builds showed it on two-tick frames mid-race, where several cars crossing a
  waypoint together all worked out their lines. A one-a-tick budget fixed it.
  Compare per-frame series of both builds before guessing.
- **The audit ran beside the dev work and its measurements fed it** — easy,
  MEDIUM. Asking audit-5 to publish its per-car lap measurements (and telling
  it which areas were being reworked) gave the rebalance ground truth, and
  the audit did not spend its depth on code that was about to change.
- **A probe timed out silently** — clunky, LOW. `timeout 200` around lane
  probes under a load of 17 killed them before they printed; empty logs. Run
  long probes in the background without a short timeout.

## Round 3, remediation of audit-6 (2026-11-13, orchestrator)

- **A cost rule that silently starved half the rivals** — surprise, HIGH.
  "Line work only on an even tick" (to keep a PAL two-tick frame to one) sat
  inside the rival's aim, which runs on alternate ticks by car parity: the
  odd cars never got an even tick and drove the centre line all race. The
  frame scans looked BETTER (less work done), and the balance sweep was run
  on it. Caught only by printing, per car, how many distinct offsets it had
  used in a race (1 for cars 1, 3, 5). **Rule kept:** after any budget or
  scheduling rule, check that every client is served — per client, not in
  aggregate — before believing a cost or balance measurement.
- **Moving work to setup moved it into the harness's blind spot** —
  surprise, MEDIUM. Precomputing the line's geometry at race setup took over
  two frames; the scene id switches before the scene's enter finishes, so
  the harness's "wait for the race scene, then for the green" read race
  state before it existed, and SELECT was pressed during the countdown (the
  region probe's "rescued nobody"). Filled over the countdown instead. A
  scene's enter must stay inside a frame, or the harness needs an "armed"
  signal; there is none.
- **Profile, then attribute, then compare builds on the SAME data** — easy,
  HIGH. The PAL budget question took three measurements to answer: a
  section profile of both builds (the kernel, not the cars, had grown), the
  worst frames' sections (the cars section was the outlier on WORLD GP 1),
  and the old code with the NEW field (306 lines: the field, not the code,
  set the worst frame). Each one would have sent the fix the wrong way on
  its own.
- **Exact speed-ups are the cheap ones** — easy, MEDIUM. Five lines of the
  worst PAL frame came from two changes that alter no result (the multiply
  helper reloading its multiplicand; the aim's two-multiply path for small
  values), proven by a lap-for-lap identical race and the tick-for-tick
  tests. Look for these before trading behaviour for cycles.
