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
