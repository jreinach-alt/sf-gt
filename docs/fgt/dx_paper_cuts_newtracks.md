# DX paper cuts — SUPERFORGE GT, five new circuits

> Per-lane entries for the new-tracks sprint (docs/fgt/newtracks_spec.md).
> Tags: clunky / easy / surprise (the feeling) and HIGH / MEDIUM / LOW (the
> cost), as in AGENTS.md "Final report format" item 7.

## Phase 1 — airport art (2026-12-07)

- **surprise / HIGH — "a one-tile gap between cones" is only uncrossable along
  a row or a column.** The brief's rule (adjacent wall cones may leave at most
  an 8-texel gap, "including on diagonal runs") reads as if any 8-connected
  spacing would do. `art/fgt/tracks/cone_check.py` (the knock test's three
  points, 16 headings, every tick phase at 1..8 texels a tick, on the
  converted floor) says otherwise: cones touching corner to corner leak at 7
  and 8 texels a tick on the 45-degree headings; a knight's move apart leaks
  from 5; two tiles apart diagonally leaks at any speed. The only sparse
  spacing that holds is one tile apart ALONG A ROW OR A COLUMN. Three
  generators were written before this was understood (nearest-plain-cell
  chain with elbow removal; rook-tight chain; greedy knight thinning); the
  one that shipped puts every cone on one 16-texel lattice (odd column, even
  row) so wall neighbours are always a row/column gap apart, and it needed
  four control points moved so 64 texels either side of every axis-aligned
  leg is a lattice line. Cost: about two hours. Write the checker first.

- **surprise / MEDIUM — the expected cone count (400-700) cannot hold.** The
  walls the brief asks for (every corner and 120 texels either side, both
  edges) are 13,100 texels of edge on this lap; at the sparsest tight spacing
  (one cone per 16 texels on axis runs, per 11.3 on diagonals) that is 1,000
  cones. Delivered: 1,082. The engine's 16-entry knocked list does not care,
  but anything sized from "about 500 cones" should be re-read.

- **surprise / MEDIUM — the chase camera shows almost nothing beside the
  course.** At the car the view is 33 texels either side (the corridor is 64)
  and a 128-texel airliner 70 texels behind the cones is a three-pixel streak
  at the horizon. The first full floor had its scenery placed like a map
  (terminal, stands, hangars each "beside" their leg) and from the driver's
  seat it was grey concrete and cones. Scenery only reads DEAD AHEAD at the
  end of a leg, just behind the cone line; everything was re-placed that way.
  `make_review.py`'s rule-picked views did not show this; a per-track list of
  named moments (`airport_moments.py`) did. Suggest every new track gets one.

- **clunky / MEDIUM — a 32-texel slab-joint pattern multiplies every tile
  painted over it.** Any shape drawn over the jointed concrete makes a new
  tile for each joint phase it meets (six grid boxes would have been 24 tiles
  instead of 8). The fix is to lay the plain texture under every painted
  shape (`Ink` in theme_airport.py does it from the polygons' own coverage).
  The same will bite cobbles, planks and ice cracks on the other four tracks.

- **clunky / LOW — `lattice_directions` silently re-solves the whole polygon
  if one edge is off a lattice slope.** Moving a slalom apex 8 texels in y
  alone would have shifted several other points by fractions of a texel
  (and off the tile grid). Keep 3:2 legs exact when moving a point; check
  with `plot_layouts.py` and print `cl.x[0], cl.y[0]` after any edit.

- **clunky / LOW — the lap length ceiling (11,300 here) had 20 texels of
  room**, so every point moved for the lattice had to be paid back elsewhere
  (the Turnpad moved 8 east to give back Bravo's 16).

- **clunky / LOW — `superforge` and `fetch` MCP servers did not connect**
  (as in earlier sprints). Nothing here needed them.

- **easy / (win) — the pipeline's turn-round.** Blender renders this floor in
  9-11 s and the converter takes 3 s; the sky's nine elements render in 4 s.
  A full floor iteration with the crossing check is under a minute, which is
  what made twenty iterations possible.

- **easy / (win) — polygons on the 8-grid with 45-degree edges.** One full
  tile and four half tiles per colour buys any amount of signage, lettering,
  aircraft and buildings. 119 tiles for the whole airfield.

## Phase 1 — engine (2026-12-07)

- **surprise / HIGH — the square waypoint box counted a cut through the cones.**
  The spec's strict gate ("reach = half width + 12; a cone line is the visible
  edge of the box") is a Chebyshev box, so across a 45-degree leg it reaches
  107 texels, 43 beyond the cones. A straight line through the Hangar Row jog
  stayed inside every box, knocked 12 cones (a sixteenth of the speed each:
  about a third of a tick lost apiece) and was 10 % quicker than the tidy
  line (331 against 370 ticks). Found only because the cut probes were run
  before the gate tests were written around them. Fixed in the kernel (a
  strict layout's box has its corners off: an octagon, the same reach in all
  eight directions; 32 B of ROM0). Lesson for phase 2: probe a rule with the
  scripted drivers before writing its acceptance test, and state a reach
  rule in a shape, not a number.
- **surprise / HIGH — the streamer's stale tiles are permanent after a far
  jump, and every teleporting test trips them.** HANDOFF §4 has "stale far
  tiles for 6..20 frames after an off-road rescue". Measured here: while the
  window catches a moved car up, each slice is staged for the CAMERA's span,
  so cells at the window's trailing edge hold tiles from 128 cells away — and
  they STAY wrong if the car turns back before they have scrolled out (a
  62-tile jump left a wrong tile 24 tiles from the window's centre 200
  frames later, a plain-slab tile shown where the floor is grass). A
  whole-window "VRAM is the world" invariant therefore fails after any
  rescue or `put`, with or without cones; three rewrites of the careless-
  drive test went into finding that it was not the cones' pokes. RUNWAY 27
  makes it matter: with no walls a strict-gate rescue can fetch a car from
  1,000 texels away. Not fixed (the streamer is out of this lane's scope):
  the tests keep whole-window checks to sessions with no jump. Phase 2's
  forced-blank reseed (the fish-out) should be given to every far rescue.
- **surprise / MEDIUM — an anonymous label inserted inside a `bne :+` span
  retargets the branch, silently.** Adding four lines with their own `:`
  between `bne :+` and its `:` made the branch land in the middle of the
  block (the cone's cell and screen x read from scratch that had not been
  set: a "knocked" cell at column 65280). It assembled, width-check was
  clean, and only the test that reads the knocked list and OAM saw it.
  Use named locals for any branch that skips more than a few lines.
- **surprise / MEDIUM — `import numpy` before the emulator core segfaults the
  process at collection.** `tests/test_fgt_revisits.py` says so in a comment
  ("first: MesenCore before numpy"); the test-authoring skill does not. A new
  module that imports numpy first dies in `_eager_preload_mesen_core` with a
  core dump and no test names. Worth one line in the skill.
- **clunky / MEDIUM — no cycle counter on the lockstep `Machine`.** The
  breakpoint / master-clock API is the free-running `MesenRunner`'s; a
  bracket of a few dozen cycles inside a driven race needed a build variant
  with beam stamps (`make forge_gt_coneprof`, `tools/fgt/cone_cost.py`,
  after `FGT_HPROF`'s pattern). It worked first time, but a `Machine`
  accessor for the master clock at a breakpoint would have been ten lines
  of test instead of a build target.
- **clunky / MEDIUM — the scripted drivers follow the centre line.** On a
  128-texel corridor the sweep's and `late`'s laps say what a careful driver
  does, not what the corridor allows; a "tidy line" for the cut tests and
  the laps the field is designed against are both conservative there (a
  human straightens the Slalom inside the cones). Balance on wide tracks
  needs a line-optimising driver, or the play pass.
- **clunky / LOW — `tools/fgt/blob_order.py --write` had been stale since
  the audio banks got claims** (it wrote `FGT_BLOB` lines for
  `fgt_tad_bank*`, which have no file): the first rom-claim edit of the
  sprint failed the build seven times over. Fixed (it skips them).
- **clunky / LOW — the width lint pools same-named `@locals` of one file.**
  An A8 `@out` in the NMI stub and A16 `@out`s in the far code of the same
  file are reported as one label reached in both widths. Renamed the stub's.
- **surprise / LOW — `fgt_drive.equates()` reads only `NAME = number`.** An
  equate written as an expression (`FGT_LREC_VERSION = FGT_LREC_NEW |
  FGT_NEW_MASK`) vanishes from it and two test modules die with KeyError at
  import. The number is generated into `fgt_game.inc` instead and the tests
  read `gen_game_data.LREC_VERSION`.
- **surprise / LOW — `solo_laps.py need` does not notice a changed floor.**
  The floor hash is recorded beside each lap but `need` lists only missing
  keys, so after the art lane moved five control points it said "0 laps
  missing" for laps measured on the old floor. Deleted and re-measured by
  hand (20 laps, 25 minutes on two emulators).
- **surprise / MEDIUM — two tests were red on the base and nobody had seen
  one of them.** `test_fgt_tools`'s first test (every generated blob is in
  the ROM where the allocator put it) had failed on `ES_R_FGT_TAD_BANK121`
  since the audio sample banks' claims landed: those windows are filled by
  the export's own ca65 unit, there is no `build/assets` file. Its
  `the_lap_table…` red is the documented one (HANDOFF §4); a module with a
  known red is run with `-k` or read past, and a second red hides behind it.
  Fixed here (the test skips `ES_R_FGT_TAD_*`). A module that is "known red"
  should carry an `xfail(strict=True)` with the reason, so a new failure
  shows. Two more of the kind, found the same way and left red: the
  allocator tests that add 256 KB to the game's own claims
  (`test_fgt_exhirom` `a_bank_tiled_run…`, `test_forge_gt_rom0`
  `the_asset_windows…`) — the map has had under 28 KB of room for one claim
  since before this branch.
- **clunky / LOW — the committed audio export has a `report.json` that lists
  the regions.** Removing the unused region `e` (window 189, for the third
  sky window) left `verify_committed()` red until `audio_banks.py export`
  was run again (it changes that file only: no bank bytes). The test that
  holds it is in `test_fgt_audio_banks.py`, 5 minutes away from the edit.
- **surprise / LOW — the old track tests held three properties of the six
  first circuits as laws.** Start straight 64 wide and the lap 48; every
  cell's surface the majority of its texels' (but for the listed patches);
  one ground tile either side of the world's seam. RUNWAY 27 breaks all
  three honestly (a constant corridor; cone-near twins; a two-tile mown
  pattern). Rewritten as the property meant (`test_fgt_tracks.py`); the
  phase-2 layouts will meet the same three.
- **easy — the far-code pattern.** New per-tick logic behind one `jsl`,
  per-layout parameters read at the arm into low-RAM words that replace
  immediates: 157 B of ROM0 for the whole slice, and `rom0-check` named the
  one thing it could have got wrong.
- The `superforge` MCP server was disconnected for the whole session (as in
  the recon): everything went through `make` and the Python tools.
