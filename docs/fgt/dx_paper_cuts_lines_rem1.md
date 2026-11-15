# Paper cuts — baked-lines remediation-1 (audit-1 A1-0 … A1-13)

Format and rubric: `docs/dx_paper_cuts.md` (clunky / easy / surprise; HIGH /
MEDIUM / LOW). Scratch paths are given as `<scratch>/lines_rem1/`.

## Baked-lines remediation-1 (2026-11-14)

- **surprise / HIGH — a contact the kernel resolves in its own tick never
  shows at the frame's end.** The rollout's pass and start tests read two
  rivals' boxes overlapping after the frame; `fgtr_collide` has already
  pushed every touching pair a texel apart by then, so 34 contact ticks
  read as 0. The kernel's own witness is each rival's CF_HIT (re-armed to
  `FGT_LN_HIT` by `fgtl_bump` on every contact tick, counted down once a
  tick). `tools/fgt/lines_watch.py` now has `kernel_contacts(prev, cars,
  dt)` — "HIT higher than its count-down from the last read allows" — and
  both tests and the measurement scripts read contact through it. Any new
  test that claims "no contact" should use it, not a box overlap.

- **surprise / MEDIUM — a 16-bit signed product hid behind a byte
  multiplier.** `fgtl_qmul` multiplies two bytes in the hardware (an
  unsigned 16-bit product) and then put a sign on it: any product past
  32,767 came back with the wrong sign. The "|q| <= 127" in its comment was
  the real contract, and nothing enforced it; a push could reach 161 quarter
  texels. Now the size's bound is an `.assert` against a bake-emitted
  `FGT_LN_DMAX`, and the caller shifts the unsigned product before signing.
  Lesson for any multiply helper: assert the input range at build time from
  the data that feeds it, not in a comment.

- **clunky / MEDIUM — the machine was shared by three agents' emulator
  farms** (load 20–40 on 8 cores for most of the session). Every scenario
  run took 2–4× its emulated time; the measurement campaign (48 whole races,
  stresses, sweeps, suites, plants) was the bulk of the session's wall time.
  Nothing to fix in the tree; worth a note in the orchestrator's dispatch
  plan (stagger the farms, or give each agent a core budget).

- **clunky / LOW — a long `@`-label loop in ca65 overflows its branches
  silently until assembly.** `fgtl_seek` with the level / converging test
  inline was past ±128 bytes; the fix was to move the per-car test into its
  own routine (`fgtl_inway`). Cheap, but every kernel routine near the limit
  will hit it on its next growth.

- **easy / LOW — the auditor's scripts were reusable as-is** (paths
  changed with one `sed`): `races.py`, `fscan.py`, `passwatch.py`,
  `pw_detail.py`, `plant.py`. Keeping audit scripts parameterised on the
  worktree path (one `WT =` line) paid off.

- **surprise / MEDIUM — a fixed kernel can make an old plant meaningless.**
  Audit-1's two green plants (merge without its clear check; `FGT_LN_SEP`
  narrowed) were defined against the rollout's kernel. Once rivals drop
  behind a level car, neither plant produces contact any more, and in the
  clean starts the merge's clear check never even binds (the nearest rival
  at every crossing is 3 stations away, outside its window). A plant only
  proves a test when the scenario exercises the planted rule: probe that
  first (scratch `merge_probe*.py`) before rewriting the test around it.
  `sep_narrow` is still green — the narrowed width is now covered by the
  converging-line rule — and is left open in the record.

- **clunky / MEDIUM — renderer tests ride on rival traffic.** Changing how
  rivals follow each other failed two race-view tests that do not test the
  rivals: the projection test met a car drawn for one frame from its stale
  frame slot (by `fgt_cars.asm`'s design) when it came back into the
  picture, and the brake-lamp test's "saw something" floor (20 braking
  car-frames in 20 s) fell to 18. Both were made to read what they claim
  (the slot's held tier; a 30 s sample), but a kernel change anywhere in
  the race can trip them; worth knowing before reading such a failure as a
  renderer bug.

- **easy / LOW — tree copies for plants.** Running each fault plant in its
  own `tar` copy of the worktree (no `.git`, no `build/`, no
  `__pycache__`) let plants run in parallel with the suites in the tree
  and with each other; every copy built the clean md5 first. (Copying
  `__pycache__` makes tracebacks name the original tree's path — the
  `.pyc` keeps its source path — though the copy's code runs; exclude it.)
  Pytest's rootdir in a worktree under the main checkout is the main
  checkout (its `pytest.ini`): harmless here, confusing in a log.
