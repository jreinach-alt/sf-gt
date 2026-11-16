# SUPERFORGE GT — paper cuts, round 4 race remediation-3

The rival kernel passing the player's car, the dearest PAL frame, and the
constructions for the give-up record and N8
(`docs/audit/forge_gt-round4-race-remediation-3.md`).

- **surprise / MEDIUM — the profiling build could not see the dearest frame.**
  `FGT_PROF` stamps only the LAST race tick of a PAL two-tick frame, and
  `FGT_PROF5`'s car-5 stamps share US_PROF slots 9..15 with anything else
  stamped per car, so the first per-car profile read negative costs. To find
  what the 295-line frame was made of I wrote a scratch ACCUMULATING
  profiler (each part's scanlines summed over the frame's ticks into
  US_PROF, the frame's cost beside it): it showed the rivals' placement off
  their lines — reading the floor every tick for a car a few sixteenths off
  its lane — at ~50 lines of the start's two-tick frames, the cause the
  fix went after. Worth committing as a tool (`tools/fgt/`), with the
  instrument macros it needs, rather than rebuilding it each round.
- **surprise / LOW — ca65 anonymous labels in a macro body are the file's.**
  A profiling macro with a `:` inside it, expanded between a branch and its
  `:+` target, retargeted that branch (dozens of range errors, and silently
  wrong code where the range fit). Put the stamp in a subroutine and `jsr`
  it, or use `.local` labels; never `:` in a macro expanded among
  anonymous-branch code.
- **clunky / LOW — `no_literals.py` reads `#($0F | FL_PWAIT)` as a raw
  address.** The `($0F` of an immediate expression parses as an indirect
  operand and fails the build; written `#(FL_PWAIT + 15)` it passes. The
  check should skip operands that start with `#`.
- **clunky / LOW — CF_LAP is counted at waypoint 0, not station 0.** A
  construction that put the player's car on the lap by station and lap
  number read the rival a lap out (a -944-station gap); compare positions
  modulo the lap's stations instead.
- **clunky / LOW — jobs appended before their build finished ran on the
  stale copy.** The token queue starts a job within seconds of its line
  appearing; writing the job lines in the same command as a build that
  then failed started two runs on the previous frozen copy. Append jobs only
  after the freeze has printed its md5.
- **easy / MEDIUM (win) — a construction that HOLDS the player's car on a
  line.** Putting car 0 every frame on a baked line's point at a set speed
  (`tests/fgt_lines_cases.py Held`), with the kernel left to find it on the
  lap, made the rival-behind-the-player cases deterministic and found a
  rear-end the racing drivers never produced (a rival closing on a slowed
  player in a bend held its speed inside a car's length: 186 contact ticks).
- **surprise / MEDIUM — a parked player's car seen for a tick in sixteen.**
  The tracker's "found again from its waypoint" seated a lost car there and
  called it found before checking its point; the next tick lost it again,
  but rivals ticking after car 0 in the seating tick saw a car at rest on
  the road's centre and braked for it. None of the new constructions parks
  the player (they hold it on the road), and the sweeps drive it: only the
  old parked-run grid-order test (race rules) saw it, after an hour of the
  other evidence had been gathered on that build — all re-run. A new state
  that can be "unknown" needs a test where it stays unknown.
- **surprise / MEDIUM — one record word doing two jobs.** CF_ABRT held both
  the record of a pass given up on and the window of the pass running, so
  starting a pass on ANY car erased the record (and getting by any car
  cleared it). Harmless while a rival seldom passed two cars in a row; with
  the player's car passable it let car 4 retry car 5. Found because the
  let-by test's "one give-up a pair" failed — itself a proxy that the
  record's real rule (a longer window, or asked now and not then) allowed
  to fail; the test now reads that rule from each pass's bake window.
  Second full re-run of the evidence.
- **surprise / HIGH — an anonymous label I added retargeted an old branch,
  and the build only warned.** A `:` inserted in `fgtl_tick`'s give-way
  speed sat between a merge branch's `bra :++` and its target; for eight
  builds a merge's give-way used the wrong speed. ca65 printed "No reference
  to unnamed label" and `make forge_gt` exited 0; my build checks grepped
  for errors only. Found while reading a plant log. A scratch checker
  (difflib-aligned: every anonymous reference of the old file that is
  unchanged must resolve to the same line) confirmed it was the only one.
  The build should fail on that warning (or `-W2` / a lint for `:` labels
  inserted between an existing reference and its target), and new code
  should use named `@` labels near existing anonymous ones. Third full
  re-run of the evidence.
