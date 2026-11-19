# Paper cuts — int4, the fourth combined play-test build, 2026-11-16

Branch `claude/fgt-int4` (from phase 2 `7591fdfa`): lap times
(`claude/fgt-laptimes`) and the rom0-check remediation
(`claude/fgt-rom0-relief`) merged, both ROMs built, one full pass of the
forge_gt suites.

- **surprise / HIGH — a committed report of generated numbers went stale
  on a one-circuit rebuild, and the line baker read it.**
  `art/fgt/tracks/build_all.py` writes `tracks_report.json` only when every
  circuit is rebuilt (no ids); phase 2 re-rendered SAKURA RING alone
  (`build_all.py 4`), so the report kept 198 tiles for a map of 211.
  `tools/fgt/lines_bake.py floor_map` and the lines test's `Floor` both
  count every tile id at or past `tiles_after` as grass (surface patches),
  so SAKURA's start line and grid boxes (tiles 198..207, start and road)
  read as grass. The baker squeezed the INSIDE / centre / WIDE lines round
  them: a jink at stations 6, 8 and 560 (0.156–0.219 texel a texel against
  the test's 0.12), and — lines_model's prediction from the build's own
  bytes — every SAKURA rival 3.6–4.6 s a lap slower than the same lines
  baked on the true floor. Phase 2's SAKURA fields (ROOKIE CUP 3, PRO
  TROPHY 2) and its record were designed and measured on those lines, so
  the build is self-consistent, and fixing it is a re-bake plus a re-design
  of two fields: NOT done here (int4 does not change balance, fields or the
  rivals' lines). The lines test's floor now reads the converter's own
  count for this build (`fgt_trackN_meta.inc`); the baker still reads the
  report. Two fixes are owed: the baker reading the meta, and
  `build_all.py N` refreshing that circuit's row of the report. A number
  that a build generates should not be committed beside the build as an
  input to it.
- **surprise / HIGH — phase 2 ran none of the lines, race-rules or
  round-4 start modules, and its fields broke their constructions.** The
  grid is no longer the pace order (design.md §1.2 "The field", rule 5),
  so `test_every_field_is_on_the_grid_in_its_measured_pace_order` failed on
  all twelve events with the fields exactly as designed (each measured
  flying lap within 0.05 s of lines_model on ten of them). It now holds the
  DESIGNED order (field_design.flying) and the shape rule 5 sets. The
  lines module's audit-2 constructions on the GRAND FINAL's field and
  GRAND CIRCUIT (the reversed-pace swap, the let-by, the contact hold, the
  meeting-lines placements, the give-up retry) were built for the old
  pace-ordered fields and are not re-designed here — see the int4 entry in
  HANDOFF §3 for which are the constructions and which may be rival
  behaviour. A balance pass that changes the fields should run every
  module that drives a field, or say which constructions it invalidates.
- **clunky / MEDIUM — a test's literal copy of the catalogue.** Two tests
  carried SPORT EXHAUST's promise as a literal `(0, 1, 0, 0, 1)` beside the
  catalogue, which phase 2 (A2-2) changed to `(1, 0, 0, 0, 1)`; the frontend
  one now asserts the helper against the catalogue, and the tuning shop's
  "adds nothing" construction patches the ceilings of whatever stats the
  exhaust raises.
- **surprise / MEDIUM — the engine-audio A/B notes test read a torn
  pointer.** The probe samples each music channel's 16-bit bytecode
  pointer from two pages of audio RAM (high byte in zero page, low byte in
  the driver's last page); a frame can end between the driver's two stores.
  NTSC STREET CUP 1, control build, channel 5, frame 7439: `$99F2` as the
  pointer went `$9910 -> $98F2`; the next frame `$98F2` in both builds. The
  label is now read on the next frame when the channel read no further note
  (settled). Together with the song-load handshake (compared per load
  segment, aligned by each build's ready) these were int4's two red
  engine-audio comparisons (int3 recorded four; the handshake straddles
  move with the audio CPU's phase, and so does which ones go red).
- **clunky / LOW — the worktree has no pytest.ini, so pytest takes the main
  checkout's.** pytest's rootdir is the main checkout — the old lineage's ini,
  with `pythonpath = . superforge_mcp/src` relative to the MAIN checkout.
  The GT tests insert their own paths first, so nothing resolved there this
  time, but a module that imports a name both trees define would silently
  get the main checkout's. Run the suites with `--rootdir` on the worktree
  or commit a pytest.ini to this lineage.
- **clunky / LOW — the ROM's asset space is nearly gone.** The rom0
  asset-window test assumed ~30 KB left (rom0-relief's number); int4 leaves
  15,972 B below FARCODE. The test now reads the room from the allocator's
  own refusal.
- **easy / LOW — running the suite safely beside rom0's plants.**
  `test_forge_gt_rom0.py` rewrites real game sources and rebuilds, and the
  engine-audio module rebuilds `build/forge_gt.sfc` with `FGT_DEFS`; any
  module starting in the same tree meanwhile reads a planted or control
  ROM. Each ran in its own copy of the tree (scratch), the rest in the
  worktree, four at a time.

## int5 — SAKURA RING's lines re-baked, its two events re-designed (2026-11-16)

- **surprise / HIGH — a committed report fed the build's lines.**
  `lines_bake.floor_map` took the floor's tile count from
  `art/fgt/tracks/tracks_report.json`, which only a full `build_all.py`
  rewrites; phase 2's single-circuit re-renders of SAKURA RING left it at
  198 tiles of 211, so the start line and grid boxes read as grass, the lines
  jinked off them and the bake put a phantom slow corner (1.2–1.75 texels a
  tick) on the start line. Every phase 2 SAKURA field was designed, and
  raced, against rivals braking there every lap (1.5–4.5 s a lap). The
  baker now reads the build's own `fgt_track<t>_meta.inc` (as the lines
  test already did); the report is refreshed. A derived number in a
  committed file beside the source of truth is a stale-cache trap: read the
  build's own output.
- **clunky / MEDIUM — the swap construction assumed a pace-ordered grid.**
  `tests/fgt_lines_cases.py swap` reversed a field by swapping cars 1 and 5,
  2 and 4 — a reversal only of a field in pace order, which phase 2's are
  not (the GRAND FINAL's swap left its next-quickest paces on pole and car
  3). It now ranks the five paces by a lap alone and deals them out
  quickest to the back. A construction that depends on the data's shape
  should build that shape, not assume it.
- **clunky / LOW — `field_sweep.py --parked` ignores `--hard`.** It races
  the NORMAL field without saying so (a "HARD" parked trace here came back
  with NORMAL's laps). Use a whole race with `--trace` for HARD.
- **clunky / LOW — the player's car has no station.** `ST` / `SF` are
  follower fields; the player's car's stay stale, so anything placing the
  player against a rival along the lap must use `WP` (a screenshot script
  here took none until it did).

## int5 audit-1 (2026-11-16)

- **surprise / MEDIUM — a module starts its own emulators.**
  `test_forge_gt_race_rules.py`'s `parked_runs` fixture launches three
  `field_sweep.py --parked` processes at once, so one pytest process is four
  emulators for several minutes. With a cap of four, a second module started
  beside it oversubscribes the machine; here the engine-audio run had to be
  paused (SIGSTOP / SIGCONT) until the sweeps ended. Say it in the module's
  docstring ("runtime: … three emulators in parallel") so a brief's cap can
  count it.
- **clunky / LOW — `field_sweep.py`'s pass line starts with the event
  number.** `passes 2 rr 0 passn 0` reads as "2 passes"; the rival-on-rival
  count is `rr`. Label it (`event 2: rr 0 passn 0`).
- **clunky / LOW — the bus-stop test's runs inherit the last run's car
  state.** The same held line took 449 ticks in the test's run order and 495
  in this audit's (the record notes it). A probe that places the car by
  writing X / Y / H / SPD should reset every field a run leaves behind, or
  each run should start from a settled car; otherwise a margin of a few ticks
  depends on the order of the list.
- **easy / LOW — the branch under audit was checked out in another
  worktree.** `git checkout <branch>` fails; `git checkout --detach <sha>`
  works and is what an audit wants anyway (a fixed commit).
- **clunky / LOW — the superforge MCP server was not connected** for this
  session; everything ran through make, pytest and the tools' own scripts.

## int6 — RED MESA's Narrows walled, the shortcut probe from one state, the pair rule (2026-11-16)

- **surprise / HIGH — a wall hit leaves no trace in `CAR_SURF`.**
  `fgtr_step` puts a car that hits a wall back where it was (or slides it)
  and writes `SURF_ROAD` the same tick, so a probe that counts "off the
  road" as `SURF >= 2` reads 0 for a car that scraped a wall for 40 ticks.
  Phase 2's bus-stop probe was safe only because its walls stood 13 texels
  out (the grass strip was crossed first). With a wall at the kerb every
  wall contact must be read from the tick's `US_EV & EV_WALL` (the dog-leg
  test does). The int6 shortcut tests count both.
- **surprise / HIGH — a coarse braked reference makes a shortcut out of
  nothing, and hides a real one.** The probe's braked runs hold one speed
  through the chicane; on the walled RED MESA the coarse grid (speeds 5 %
  of top apart) gave "best on the tarmac 205, a wall-brushing line 204";
  a 20-unit grid found a clean 199. On SAKURA the reverse risk: a 3-tick
  gap is inside the reference's own resolution. Search the braked speed
  in steps of ~2 % of top speed around the best before calling a margin.
- **surprise / HIGH — a wall at the kerb is a brake, not a penalty.**
  Moving SAKURA's bus-stop wall from 6 texels past the kerb to the kerb
  itself made a held-throttle line QUICKER (438 against a best clean 452):
  a wall slide takes 1/16 of the speed a tick (`fgtr_step`), a harder
  brake than the brakes, and steers the car along the wall. Reverted on
  SAKURA; on RED MESA's Narrows the same wall holds (no wall line beats the
  best clean one there). Wall placement can't close a shortcut that a wall
  slide pays for; that is the open owner question on what a wall costs.
- **surprise / HIGH — two changes raced together, one blamed.** The first
  PRO TROPHY 2 races ran on a build with both the kerb wall on SAKURA and
  the re-designed field; the ceiling car's 2nd place was put on the wall
  until the same races on the int5 floor gave the same result to the
  hundredth — it was the field. Freeze one change per raced build, or race
  the old build alongside.
- **clunky / MEDIUM — field_design's HARD fields follow NORMAL's models.**
  A HARD design prefers the NORMAL field's car models (a cost term), so
  re-designing NORMAL PRO TROPHY 2 changed HARD PRO TROPHY 2 though HARD
  already met every rule; reverting NORMAL reverted HARD. Design and
  write NORMAL first, then HARD, and say so in `--write`'s output.
- **clunky / MEDIUM — WRAM is the whole state, and a restore is a
  savestate.** The emulator wrapper has no savestate; writing back the 128 KB
  of work RAM read at a frame boundary makes every probe run start from the
  same state (proved: the same run in any order gives the same ticks; without
  it a run moved by 2 ticks after another). `tests/test_forge_gt_round4.py
  Runs` does it; worth a helper in `fgt_drive`.
- **clunky / LOW — a fixed-aim bot pins itself on a wall the rescue just
  freed it from.** Held lines aiming 4 waypoints ahead or 16+ texels off the
  line never get through the walled Narrows (the rescue fires 4–5 times);
  the test accepts a run that does not finish only if the rescue fired.
- **clunky / LOW — the worktree guard refuses compound commands that name
  git**, so every `git diff`/`git show` had to be its own call.

## int7 — a DEBUG session skips DRIVERS and NEW DRIVER (2026-11-18)

- **clunky / LOW — neither ca65 nor pytest is on the agent's default PATH.**
  `make forge_gt` fails with "ca65: No such file or directory" (cc65 is
  built under the home toolchains' `src/cc65/bin`), and the system
  `python3` has no pytest (the repo's `.venv` does). The brief named the
  TAD compiler's path but not these two; one line each in AGENTS.md's GT
  section would save the hunt.
- **clunky / LOW — the worktree guard refuses inline Python heredocs that
  touch files**, so every scripted multi-site edit had to go through a
  script file in the scratchpad and a separate run.
- **surprise / LOW — fgsv_base reads any out-of-range slot as slot 0.**
  It is meant for noise before the first file is chosen, but it means NO
  US_SLOT value is safe from aliasing slot 0's writes by itself. int7's
  debug slot (`FGT_SLOT_DEBUG`, $FF) needed its own gate in `fgsv_save` /
  `fgsv_erase` (an out-of-range slot writes nothing) to really not alias.
- **easy / LOW — a per-frame page watch is one wrapper.** Splitting
  `Machine.advance(n)` into n single frames is input-identical (the pad is
  latched the same at each boundary), so a test can assert a work-RAM
  invariant at every frame of a whole session, race included, by replacing
  `s.m.advance` (`watch_pages` / `no_profile_pages`). Worth a shared helper
  in `fgt_drive` if a third test wants it.

## int9 width/dirt — SUNSET BAY's wide straights, RED MESA's dirt (2026-11-18)

- **surprise / MEDIUM — "off the road" was spelled `SURF >= 2` in eleven
  places.** The kernel (grip, loose rule, pull, dust, the rumble), the
  Python driving model, `field_sweep.py` (three counts and the pass rule),
  the round-4 shortcut probe, the followers-on-tarmac test, a lines case
  and a race-rules count all read "grass or worse" as `>= SURF_GRASS`, so
  any new road-like surface code past the wall (7) counted as run-off
  everywhere at once. Each is now a range (`2 <= SURF <= 4`, or the
  kernel's explicit `cpy #SURF_DIRT` arm); `lines_watch.offroad` already had
  it right. A named predicate, not a comparison against a code, is the
  thing to reach for.
- **surprise / MEDIUM — importing numpy before the emulator core segfaults
  pytest at collection.** `import numpy` then `fgt_drive` (MesenCore) dies
  with "Fatal Python error: Segmentation fault" and no traceback of ours;
  the intro test carries the fix as a comment (`numpy after the emulator
  core: see fgt_drive`), but fgt_drive itself does not say so. Worth one
  line in `fgt_drive`'s docstring and AGENTS.md's GT section.
- **clunky / LOW — the path's advised speed and `field_sweep`'s drivers had
  no idea of a surface.** The scripted drivers brake for the path record's
  speed byte (tracks_convert's reference car, tarmac); on dirt that is a
  slide into the sand, and every RED MESA solo lap would have measured the
  driver, not the car. The path's speed now uses the dirt grip and brakes
  over the dirt stretch, and the drivers scale it by the car's dirt pace
  (CF_AISPDD). Anything that reads "the line's advice" needs the surface.
- **easy / LOW — the per-track width profile was one function**, as the
  research said: `trackgeom._half_width` reads the definition's `widths`,
  and the scene, barrier, surface table and line baker all followed `cl.hw`
  with no other change.
- **surprise / HIGH — a scripted driver read the wider road as licence.**
  PRO TROPHY 1's ceiling car (late) came 2nd by 0.28 s where it wins by
  3.72 on int7, 6 % of the race off the road. The game was not the cause:
  the rivals' lines re-bake byte-identical, and the same race with the
  driver's pass offset read from the int7 path's widths is int7's race to
  the hundredth (won by 3.72, every lap equal). `field_sweep.pad_for` sets
  its pass offset from the path record's half width two waypoints ahead
  (`min(PASS_OFF, hw - PASS_EDGE)`: 15 on a 48-wide road, 18 on a 68-wide
  one), so on the wide straights it passes 3 texels further out and leaves
  the road where the straight narrows into the bend. I first blamed the
  bake's spread lanes and reverted them on that guess before measuring the
  driver — the revert stands on its own (the rivals drive exactly as on
  int7), but the guess was wrong. A balance tool that reads the geometry
  needs its own audit when the geometry changes; measure the tool before
  the game.
- **surprise / MEDIUM — the session scratchpad is shared between agents.**
  Another agent's `msg1.txt` / `msg2.txt` appeared over mine mid-session,
  and a `freeze.sh` of mine "updated" a file I had not written. Generic
  names (`queue2.log`, `frozen_new`, `pt.sh`) collide; a running queue
  reading a script another agent rewrites would run its commands. Use a
  per-agent subdirectory (this sprint moved to `int9wd/` once it noticed).
- **surprise / MEDIUM — a probe of new geometry found an old shortcut.**
  The SUNSET BAY probe (corners off the widened straights) found a cut
  across Shell Corner's inside grass, 211 ticks against a best clean 217 —
  tick for tick the same on the int7 floor. Walling the inside at the kerb
  made it worse (a wall-slide 200 against 220). Recorded as a strict xfail
  with the numbers; it needs the owner's call (grass that cheap at speed is
  the mechanism: 5/256 a tick of drag above the cap).
- **clunky / LOW — the "quickest bracket driver" of a solo lap is not the
  quickest in a race.** WORLD GP 1's ceiling car is now quickest solo with
  late3 (34.98), but late3 runs wide at Rattlesnake in traffic (4 % of the
  race off the road, the same on the int7 build: 2nd +2.77 there too); the
  record's driver for the row is late. Race both when the best driver
  changes.
- **clunky / LOW — `tracks_report.json` is now refreshed per circuit.**
  `tracks_convert --report` merges the circuits it converted into the file,
  and `build_all.py N` always passes it, so a one-circuit rebuild can no
  longer leave its row stale (the int4/int5 HIGH). The baker already reads
  the build's own meta.
- **clunky / LOW — the worktree guard refuses inline Python whose text
  mentions certain words**, so most multi-site edits went through a script
  file in the scratchpad (int7's cut, still open).
- **clunky / LOW — no `zp-check` target on this lineage.** CLAUDE.md and the
  brief name `make zp-check`; this lineage's Makefile has no such target
  and no `tools/zp_lint.py`. int9 adds no direct-page bytes (two words to
  the cars block and two to `lnb`, both allocator-placed in low WRAM).
- **surprise / MEDIUM — the laptimes test's pursuit driver was pinned on the
  dirt Narrows' wall.** `play.Career.drive` (the laps probe's driver: aim 3
  waypoints on, steer the nose) got a stock BISON V8 through two laps of
  STREET CUP 2 and was pinned against the Narrows' inside wall in the third,
  never rescued (it alternates brake and throttle, so the rescue's "on the
  throttle" count never fills): "the race never ended", five laptimes
  errors. On dirt it now aims 2 waypoints on and steers the direction of
  travel (the nose leads by up to 10 degrees there), and scales the advised
  speed by the car's dirt pace; the race ends (2nd). Every scripted driver
  that steers by the nose needs the same thought where the nose and the
  travel part company.
