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
## Phase 2 — oldtown art (2026-12-07)

- **clunky / MEDIUM — the road edge alone is 100 of the 256 tiles before a
  theme draws anything.** SEVEN ARCHES has no kerbs and one outside material,
  and the fine edge lattice still mints 100 tiles (56 road + 44 kerbstone
  majority). "Aim for <= 200" therefore leaves a theme about 100 tiles for a
  whole town. The coarse lattice (`q_plain=4.0`) halves it (51) but the Via
  Sacra's 1:3 diagonal wobbles by +-2 texels in the frame; coarse on arcs only
  (`tight_r`) is WORSE (109: two vocabularies). A circuit with only
  axis-aligned and 45-degree straights could take the coarse lattice and get
  50 tiles back; worth saying in the brief before a lane chooses its slopes.

- **surprise / MEDIUM — the sky's elements are rendered square-on
  (orthographic): side faces and soffits are not in the picture.** The brief
  asks for "flat silhouettes with one rim light"; a pier's lit flank or an
  arch's underside never reaches the render, so a back-lit or side-lit box is
  one flat tone. The rim has to be MODELLED as faces turned part-way to the
  camera (a pilaster's bevels, a splayed reveal round the arch, a cornice
  tilted up). And an unlit face renders at shade ~0.56 with `amb=0.28` (display
  transform), not ~0.28: set ramp bounds by measuring the render's values, not
  from the lamp numbers. Two extra render rounds, about half an hour.

- **surprise / LOW — "inside the loop" is not "inside the corner".** The
  Fountain's loop is driven clockwise on a counter-clockwise circuit, so the
  fountain stands OUTSIDE the centre line's polygon (and `F.inside` is a side,
  not a region). A plinth masked with the loop's interior came out empty for
  one iteration. For anything a corner wraps, mask by distance from the
  corner's own centre.

- **clunky / LOW — legs on tile middles put every "centre +- n" off the
  8-grid.** The lesson "axis-aligned legs = 4 mod 8" is right for the edge
  tiles, but then `R(x, COLY - 48, ...)`-style rectangles assert (three failed
  builds). Write block rectangles in absolute tile-aligned numbers.

- **clunky / LOW — a build script that pipes the render through `tail` hides
  its failure** (`set -e` without `pipefail`): the converter then ran on the
  previous render and printed perfectly plausible numbers for a theme that had
  crashed. `set -eo pipefail` in the per-lane build script.

- **clunky / LOW — `superforge` and `fetch` MCP servers did not connect**
  (as in earlier sprints). Nothing here needed them.

- **easy / (win) — shadows as re-painted polygons, clipped tile by tile.**
  A 45-degree bar re-drawn in shaded materials over whole cobble tiles, the
  edge tiles of axis-aligned legs and one lawn texture costs a dozen tiles for
  every shadow on the map (22 columns, 12 piers, two arches); legs whose
  centre lines share a phase (4 mod 8) share the edge tiles.

- **easy / (win) — nested shapes with two materials turn about.** Rings drawn
  as discs on the 16-texel grid, each over the last, reuse the same four half
  tiles at every boundary: the Circus's four tiers and the fountain's two
  basins cost 4 + 4 tiles.

- **easy / (win) — one sky bay, repeated.** The aqueduct is a 24-px element
  placed seven times on the 8-px grid with only the gradient behind it: seven
  arches for three columns of tiles (165 of 224 for the whole panorama). The
  sky paper cut about flipped copies on the grid pointed straight at it.

- **easy / (win) — `--only N,N --out DIR` on the moments tool.** Single frames
  at 2x for the loop between full sheets; a sheet is only worth reading at
  checkpoints.

## Phase 2 — dam art (2026-12-07)

- **surprise / HIGH — a road ribbon on the default edge lattice takes the whole
  tile budget before any scenery is drawn.** GREYWALL DAM needs an edge
  treatment on EVERY edge tile of the lap (hazard paint where the water is,
  a gutter where the wall is), in two materials. On the fine lattice
  (`Q_FINE`, `draw_road`'s default off the kerbs) the bare road came to 253
  tiles; coarse on the arcs only (`tight_r`), 204; coarse everywhere with an
  octilinear layout, 116; with the black half of the hazard blocks kept to
  the straights, 99. Nothing in the README or the brief says that the fine
  lattice is only affordable because the older circuits paint nothing
  outside most edge tiles. Rule of thumb now in `art/fgt/tracks/README.md`
  (circuit 9): edge tiles cost (lattice cuts) x (outside materials), and the
  coarse lattice wants axis legs at 4 mod 8 and diagonals at 2 mod 4.

- **surprise / MEDIUM — "put axis-aligned legs on tile middles (4 mod 8)" is
  wrong for a ribbon on the FINE lattice.** A 24-texel half width from a
  tile's middle puts both edges at 4 mod 8, which the 8/3-texel lattice does
  not have: they snap 1.33 texels the same way and the road sits off its
  centre line. The rule (spec section 8, written from the airport, which has
  no ribbon) holds for the coarse lattice only; on the fine one a ribbon's
  axis legs belong on tile BOUNDARIES (the older circuits' 0 mod 8). Cost:
  one wrong layout pass.

- **surprise / MEDIUM — `road_edges` drops an edge segment that follows a
  tile side for less than a tile**, so the tile behind it gets no `outside`
  band and whatever the theme puts there (a wall, water) stands against a
  whole road tile. Harmless with grass; here it was a WALL tile in the kerb
  row at mid-Arch, found by `dam_check.py`, not by eye. `paint_edges` now
  bands every tile that touches a whole road tile side to side.

- **clunky / MEDIUM — `draw_road` cannot paint the two sides of the road
  differently**, nor a kerb along a whole side: `outside` is one material for
  both sides and the kerb profile is corners only. The dam calls it with no
  kerbs and repaints the off-road halves itself from `road_edges` (30 lines
  in `theme_dam.py`, asserted equal to `draw_road`'s edge mask). A
  per-side `outside` callback in `draw_road` would have saved it; the other
  ribbon lanes (old town's walls, the knot's shadow) may want the same.

- **clunky / LOW — which colour is `ground` when every view is half water and
  half rock?** The gradient's fog brightens the far floor toward
  (horizon - ground), and the panorama's bottom strip is ground + haze: with
  the water's colour the far rock overshoots the strip, with the rock's the
  far water undershoots it. `grad9.json` takes the midpoint and says so.
  A per-theme explicit seam colour would be cleaner than a compromise ground.

- **clunky / LOW — the brief's "no high-contrast pattern with a period under
  16 texels" and the game's own kerb (a 4-texel chequer) disagree**, and an
  8 x 8 world-locked texture cannot have a longer period. Resolved here by
  alternating WHOLE flat tiles along the lap (hazard blocks, the parapet's
  chevrons) rather than drawing a stripe inside a tile.

- **clunky / LOW — `superforge` and `fetch` MCP servers did not connect**
  (as before). Nothing here needed them.

- **easy / (win) — write the checker at C0.** `dam_check.py` (the sweep from
  the centre line on the converted flags, 30 lines at first) caught the
  notch above, a puddle behind every spillway gate and a channel cut in two
  by an end wall, each within one 60-second build.

- **easy / (win) — the airport lane's lessons (spec section 8) were worth
  the read**: landmarks dead ahead of each leg and paint under the wheels
  were designed in from the first floor instead of being re-placed.

## Phase 2 — autumn art (2026-12-07)

- **easy / HIGH (a win worth copying) — the coarse edge lattice everywhere.**
  The bare ribbon of MAPLE KNOT (23 corners) took 171 tiles on `draw_road`'s
  default lattice (4 points a tile side off the kerbs) and 101 with
  `q_plain=SC.Q_COARSE` (3 points a side, as the kerbed corners already
  are): 70 tiles back for scenery, at the cost of an edge within 2 texels of
  the true curve instead of 1.33 — not visible from the chase camera. Only
  `tight_r` (arcs coarse, straights fine: 141) is documented as a lever; the
  all-coarse setting is not mentioned anywhere. Any road-ribbon lane short
  of tiles should try it first.

- **surprise / MEDIUM — "axis-aligned legs on tile middles (= 4 mod 8)" is
  the corridor's rule, not a ribbon's.** The brief and spec section 8 give it
  as a rule from the airport, where the corridor is 128 wide and the cones
  stand on whole tiles. A road ribbon is 48 wide (64 on the start straight):
  on a tile MIDDLE both edges fall in the middle of a tile — half road, half
  grass, a tie for the converter's majority surface — and on a tile BORDER
  (0 mod 8) both edges are tile borders. Measured on this layout: 171 tiles
  at 0 mod 8 against 176 at 4 mod 8 (fine lattice); the shadowed variants
  for the viaduct are whole tiles either way. Used 0 mod 8 and said so in
  the README. The rule should read "so the EDGES land on tile borders".

- **surprise / MEDIUM — `Fields` gives no barrier between two legs closer
  than their run-offs.** The barrier is the rim of the union of every
  point's drivable zone, so where two legs are 176 apart and the run-off is
  48 to 72 the zones merge and nothing is walled: a car could cross the
  strip and skip a hairpin (the lost-line seek reaches 24 waypoints). A
  dense layout needs a MEDIAL wall as well (`theme_autumn.medial`: where the
  nearest centre-line point jumps between neighbouring tiles) and a checker
  on the converted floor (`autumn_check.py`: enclosed, no run-off patch
  touching two legs, no run-off inside a corner). Written before the
  scenery, as the airport's lessons advised; it caught a real hole (a ring
  of plain grass round a canopy mass painted over the hedge behind a kerb).

- **clunky / LOW — `draw_road` paints chevrons and boards but returns no
  mask of them.** Whole-tile textures on the tarmac (a worn centre, rubber,
  leaves) must stay off the paint or every painted tile gets a variant; the
  zones had to be re-derived from the same constants (72..216 texels before
  a corner of R <= chevron_rmax after a straight >= 150), and the boards
  re-implemented in the theme (bigger, on the outside only). A returned
  `paint` mask would do.

- **clunky / LOW — control points that are not round numbers.** A 214-degree
  bulb and 2:3 diagonals put tangent points at fractions of a texel, and one
  digit off a lattice slope makes `lattice_directions` re-solve the whole
  polygon silently. The points are therefore BUILT (`autumn_layout.py`) and
  `track_defs.py` imports the module — the first definition that is not a
  literal list; `lattice_directions` leaves it exactly as built (checked: 0.0).

- **surprise / LOW — the sky panorama passes twice in a full turn.** x = 128
  is dead ahead heading north AND south, x = 384 heading east AND west
  (`themes.py`'s header says so; the brief does not). It decides the whole
  composition: on a layout whose six rows all run east-west, whatever is at
  x = 384 is on screen for most of the lap (the viaduct), and whatever is at
  x = 128 swings through the windscreen in the middle of every hairpin (the
  sun). Worth one line in the next sky brief.

- **surprise / LOW — the HUD minimap's scale is fixed (world texel >> 6).** A
  circuit kept compact on purpose is 28 x 18 minimap pixels and its legs,
  176 texels apart, are under 3 pixels apart: the knot will read as a
  smudge on the HUD. For the engine lane to judge, not an art fix.

- **clunky / LOW — `superforge` and `fetch` MCP servers did not connect**
  (as in phase 1). Nothing here needed them.

- **easy / (win) — the turn-round, again.** Floor render 8-13 s under the
  shared Blender lock, convert 3 s, the hedge check 4 s, the sky's ten
  elements a few seconds: some forty floor iterations in the session.

## Phase 2 — glacier art (2026-12-07)

- **surprise / MEDIUM — "a landmark dead ahead at the end of the leg" does
  not work for a wide corner.** The airport's lesson was written on corners of
  radius 110-280. On ICE MIRROR's (R 340-460) the straight's own line leaves
  the lane's outside 200 texels past the turn-in and meets the bank at
  330-470; the view reaches ~390 and the car is already turning, nose-in. The
  first village, bonfire and hut were placed "dead ahead" and no frame showed
  them. What the driver sees of a wide corner is its OUTSIDE BANK sweeping
  across the top of the frame for the first third of the arc: things ON the
  bank (the red boards) and close behind it there (the village) read; things
  on the corner's inside read if they stand within two tiles of the inside
  bank (the Carousel's pines and flags). Dead ahead still works for the Hook
  (R 180). Suggest §8's rule read "dead ahead for tight corners, the outside
  bank's first third for wide ones".

- **surprise / MEDIUM — a whole-tile variant laid on a lane's outermost row
  erases the edge's line there.** On an axis-aligned leg whose edge runs along
  a tile side, `draw_road` paints the 2-texel edge line INSIDE the neighbouring
  whole road tile (its `runs`), and that tile is in the returned `road` mask.
  Reflections placed from `road` blanked the frost line in notches along
  every straight; it showed only in a 3x crop of the render, not in any
  driver's-seat frame. Anything laid on the lane should use
  `road & ~dilate(~road, 1)`. (`draw_road` could return that mask.)

- **surprise / MEDIUM — the picture did not show a wall 8 texels off the
  lane.** The start gantry's pylons (WALL) were drawn a tile outside the
  lane's edge; nothing looked wrong. `glacier_check.py` (flood from the lane
  through non-wall tiles on the converted floor; shoulder depth at every path
  record) found it in its first run. Same lesson as the airport's cone
  checker: a promise about what the car can reach wants a check on the
  converted floor, written before the art is called done.

- **surprise / LOW — the sky's fog takes the far floor to the horizon line's
  colour only in the channels where that is brighter than `ground`.** With
  bright snow as `ground` and a thin apricot band on the horizon, the default
  fog added red alone and the far lake went candy pink. `fog.colour` in the
  grad json fixes it (NEON HARBOR's precedent); a snow or sand track will
  meet this again.

- **clunky / LOW — `draw_road` cannot be told to leave the start line and the
  kerb pattern out** (`style["kerb"]`, `style["start"]` are required even with
  `kerb_rmax=0`; the chequer and the six grid boxes are always painted). A
  theme that lays its own chequer has to draw over them and reserve the
  grid's tiles by hand.

- **clunky / LOW — cells of a 45-degree frame share tiles.** A figure built
  cell by cell on a diagonal (diamonds with corners on the 8-grid) cannot use
  "lay it only where no tile is taken" per cell: each diamond covers halves of
  four tiles its neighbours also cover. The paint needs an "own tiles" set per
  figure (theme_glacier.py `place(.., own=)`).

- **clunky / LOW — `python` is not on the default PATH** (the brief's export
  fixes it; a helper script run without it fails half way through with
  `python: command not found` after Blender has already rendered).
  `superforge` and `fetch` MCP servers did not connect; nothing here needed
  them.

- **easy / (win) — any free curve can ride the edge's lattice.** The slide
  marks (tyre scratches through every corner, two passes, 950 tiles of map)
  are snapped to the same 3-points-a-side lattice as the lane's edge: one
  straight cut a tile, a 2-texel line beside it — about 30 tiles for any
  number of marks. And the coarse lattice for the lane's own edge
  (`q_plain=4.0`) took the bare floor from 112 tiles to 60: an ice-and-snow
  edge forgives the extra 0.7 texel where a kerb would not.

- **easy / (win) — the 16-texel grid with 45-degree corners** (`add_mask(..,
  16)`) for shoulder, bank and the bank's long shadow: four half tiles per
  pair of materials, and the outline is lumpy at the scale piled snow is.
  The first shadow, a whole-tile fringe, stair-stepped along every diagonal.

## Phase 1 — audit-1 (2026-12-07)

> The audit's report is `docs/audit/forge_gt-newtracks-p1-audit-1.md`; its
> probes are outside the repo (`~/gt_resume/newtracks/
> audit1_p1/probes/`).

- **surprise / MEDIUM — a streaming invariant that leaves out the window's
  rim leaves out the bug.** `test_the_map_and_the_list_never_disagree…`
  compares the window "four tiles inside its edges" and its car stays in one
  place; the one defect the audit found in the cones (a cone put back by a
  poke on the frame the streamer replaces its column: a phantom cone 128
  tiles on, finding F1) lives exactly on the edge column, and only for a car
  driving AWAY at speed. The audit's check compares all 128 x 128 cells and
  reports a cell only when it has been wrong three frames running (a slice
  staged this frame is written by the VBlank that ends it) — the rim costs
  nothing that way. Suggest that form for every whole-window check.
- **clunky / MEDIUM — the lockstep `Machine` cannot branch.** A race between
  two per-tick schedules (the list's one-entry-a-tick poll against the
  window's tile steps) needs many phases tried; each try is a fresh power-on
  (about half a minute). A twenty-variant blind sweep found nothing in ten
  minutes because the variants I chose did not move the phase at all (the
  poll's index only runs while the list holds something). A closed loop —
  read the poll index and the window's sub-tile position every frame, feather
  the throttle so the two meet — hit it on the first run. Lesson: steer a
  probe onto a phase; do not sweep for it. A save / restore on `Machine`
  would have made the sweep cheap as well.
- **surprise / MEDIUM — the sprint's base commit does not build.** `8cf228b8`
  wires RUNWAY 27 as layout 6 before its floor exists (`make forge_gt` dies
  in the lines bake), so a "red on the base" claim for a module whose
  fixture builds the ROM cannot be re-run there. The two allocator tests
  need no build (red on the base, confirmed); the lap-table test's body was
  called directly (red on the base, the same assertion). A base that builds
  would have made this a one-liner.
- **surprise / LOW — three test modules in one pytest process dump core at
  collection** (numpy loaded before the emulator core by the first module;
  the engine lane's cut above, met again). HANDOFF §5 says "one module a
  process"; the test-authoring skill still does not.
- **clunky / LOW — `fgt_newtracks.Race.green()` runs 150 frames past the
  green**, so a probe of the launch (the race's dearest frames) writes its
  own loop; and `Race.put` is the only way to a far corner short of driving
  a lap, which is the teleport the streamer's known defect punishes. A
  `drive_to(wp)` that uses the sweep's driver would keep probes pad-only.
- **easy (win) — the instruments were already there.** `US_LOAD_V` (lines of
  work a frame), the FGT_PROFILE build's VBlank stamp, the read-before-write
  `Watch` of `test_fgt_transitions.py`, `fgt_drive.visible_tiles`: frame
  cost with a cone knock, the VBlank's end with pokes in it, power-on
  fidelity on the new event and "what the camera can see" each took minutes.
- The `superforge` and `fetch` MCP servers did not connect (as in the other
  lanes); nothing needed them.

## Phase 2 — engine (2026-12-07)

- **surprise / HIGH — the tools' level poke resolved TARMAC's rows on every
  layout.** `field_sweep.py --levels` (every solo lap, every tyre-worth
  measurement) writes the car's grip row, pace scale and brake word itself;
  after the profiles landed it still wrote tarmac's, and the first cobble and
  ice laps came out IDENTICAL to the hundredth before and after a change of
  the ice table — which is what gave it away. An hour of measurements were
  of a tarmac car on a road advised for ice. Any tool that pokes what the
  arm resolves must be listed beside the arm (`fgtr_stats`): there are two
  (`level_rows`, `fgt_model.Rows`) and now both take the profile.
- **surprise / HIGH — a line THROUGH the cones paid** (audit-1 F3's finer
  cuts, re-run with the event's class car instead of the fastest): at a
  sixteenth of the speed a cone, five cones at Tower Corner cost less than
  the distance they saved (221 ticks against 237 clean). The audit's fastest
  car, near its top speed, had lost 2.5 to 3 ticks a cone and never saw it.
  A probe with one car is a probe of one car.
- **surprise / MEDIUM — on SEVEN ARCHES more grip made every bracket driver
  SLOWER** (GRIP 10: the Circus's sand and the wall at waypoint 103): the
  drivers aim two waypoints ahead and carry the advised speed; between walls
  28 texels off there is no room for their error. A `tidy` driver (8 % under
  the advised corner speed) is the measuring stick there. The fields are
  designed against the bracket's laps, which on that floor are the
  drivers' limit.
- **surprise / MEDIUM — a frame read by the tests is BEFORE that frame's
  VBlank.** The streamer's own tick has already moved the window's centre,
  the slices are staged, and VRAM still holds the window as it was: a
  whole-window comparison against the new centre is wrong along the entering
  edge on every frame the window moves. Phase 1's test left a four-tile rim
  out without knowing why; `Race.map_errors` now compares against the window
  as it was before the step, and the rim is gone.
- **surprise / MEDIUM — `kill` after `grep -q … /proc/<pid>/cmdline` never
  matched** (the file is NUL-separated and grep called it binary): three
  probes I meant to stop kept running beside their three replacements — six
  emulators for two minutes against a cap of three. `tr '\0' ' ' <
  /proc/<pid>/cmdline` and a `case` is the check that works.
- **surprise / LOW — `.repeat` takes no constant from an outer scope** inside
  the race scene's scope (`.repeat FGT_N_PROFILES, i`: "Constant expression
  expected"); written out with an `.assert ::FGT_N_PROFILES = 3`.
- **surprise / LOW — ROM0 holds the game's name strings**: the four new
  circuits' names cost 48 B of the tightest budget in the game with no line
  of code changed (found by attributing a ROM0 delta with a reverted patch).
  The minimap's dots (77 B of ROM0 that only the HUD's frame calls) moved to
  far code to pay for it.
- **clunky / MEDIUM — the emulator's `screenshot()` advances a frame.** A
  per-frame log with screenshots in it shows ticks skipping by two.
- **clunky / LOW — `python3 - <<EOF` edits that assert a block's text fail
  on the `.a16` / `.i16` lines a filtered view hid** (three times): read the
  exact lines before writing the replacement.
- **easy — an immediate is as big as an absolute.** Seven compares in ROM0's
  slide model became reads of the layout's profile at no cost in bytes; the
  whole of the profiles, the water and the reseed took 15 B of ROM0.
- The `superforge` and `fetch` MCP servers were disconnected all session.

## Phase 3a — balance (2026-12-07)

- **surprise / HIGH — a stale prerequisite shipped a ROM no clean build
  gives.** The Makefile's rules for the tracks' blobs and the baked lines
  listed their scripts and a few imports by hand. Phase 2 made
  `tracks_convert.py` and `lines_bake.py` read a layout's physics profile
  from `gen_game_data.py` (`trackgeom.ref_scale`), which neither rule
  listed: when the cobble and ice grip slopes were changed there, the stats
  blob was re-made and the two layouts' path speeds and rival lines were
  NOT. Every test, lap, field and frame scan of layouts 7 and 10 from that
  commit on ran on an image whose advised speeds were for the old grip
  (SEVEN ARCHES 3.4 % too quick on average, ICE MIRROR 5.7 % too slow), and
  `superforge_gt_nt2_f440e6b8.sfc` was copied to the owner's card from it.
  An independent auditor's clean build (`6cdcd0e5`) found it; nothing in
  the tree could have — every gate and test builds incrementally. Cost: a
  phase's measurements on two layouts void. Fixes: every Python source in
  `tools/fgt` and `art/fgt/tracks` is a prerequisite of every generated
  blob (`FGT_PY`: a tool edit re-bakes everything, and cannot go stale);
  `tools/fgt/publish.py` copies a ROM out only as a clean build of a commit
  (a `git archive` in a scratch directory) whose md5 the tree's own build
  matches. The class: **a rule's prerequisites are a hand-kept copy of its
  script's imports** — the same shape as a ZP table kept beside the code.
  Two symptoms were in front of me and I explained both away: flying laps
  IDENTICAL to the hundredth before and after the slope change (I found the
  level poke's bug and stopped looking), and "more grip makes every driver
  slower on SEVEN ARCHES" (I built a `tidy` driver round it).
- **surprise / MEDIUM — `make tick-check` was already red at the phase-2 tip.**
  Four findings not in `reports/tick_lint_baseline.json`: the routine name
  `fgtw_tick` (fgt_water.asm) and three `state.toml` words declared in ticks
  (`wpprog`, `cnnn`, `phys`). It was not in the gate list I ran in phases 1
  and 2 ("gates clean" there meant width, rom0, map, time, blob order).
  Open: declare them or take them into the baseline, and run the Makefile's
  whole gate list, not a remembered one.
- **surprise / MEDIUM — a waiter loop that counted itself.** A background
  `until [ "$(ps aux | grep -c '[f]rame_scan.py')" = 0 ]; do sleep 10; done;
  <then start three emulators>` never ended: the text after the loop named
  `tools/fgt/frame_scan.py`, so the shell's own command line matched. It sat
  for 7.6 hours and would have started a scan and two races the moment
  anything changed. Wait on a `.done` file the job writes, never on `ps`.
- **clunky / LOW — the harness refuses `rm -f $T/*.done`** (a variable in an
  rm target). Give each run's log and done-file a new name instead.
- **surprise / LOW — in an effect, `play_pitch … no_keyoff` then another
  `play_pitch` does not strike the sample again** (it bends the note that is
  sounding): a three-note "wash" on the snare was one 150 ms decay. Notes
  that must each sound are written without `no_keyoff`.
- **easy / LOW — the "no line of cones can be crossed" test caught the
  second row's first layout**: 11 of its cones stood against grass or a
  building (a cell beside a cone must be road, for the kernel's mark). The
  rule was written for the first row and held the second to it unasked.
- **clunky / MEDIUM — the every-corner cone test is ~40 minutes a car** (18
  lines x 8 corners, up to 700 ticks each, one emulator). It is the pin the
  brief asks for; it is too long to run on every change of the floor. Split
  by corner (parametrize) so three emulators share it.


### Phase 3a — balance, the successor lane (2026-12-07 evening)

- **surprise / HIGH — the cone probe's lines were not independent.** Every
  line through a corner started from the same place, but a cone knocked by
  one line stays knocked while its cell is inside the stream window (the
  list's rule since audit-1 F1) — so the next lines at that corner ran
  through the holes the earlier ones made and were counted CLEAN. Both the
  previous lane's 3/16 decision (scratch probe on the 1,270-cone floor) and
  the first runs of the parametrized test were built on that. With every
  line started after a reseeding rescue (SELECT on the strict layout: fade,
  floor reseeded, list emptied) the picture changed: a graze of one apex
  cone pays at five (car, corner) pairs, and 1/4 does not fix it. A put far
  away + settle does NOT restore the floor (the streamer's walk leaves stale
  tiles after a jump); the reseed does. Cost: ~1.5 h of emulator time and a
  wrong conclusion that had already been written into a commit message, an
  asm comment and docs. Rule: a probe that leaves state behind must reset it
  between trials and ASSERT the reset (here: no listed cone, no map error).
- **surprise / MEDIUM — A2-1's corner cell is the streamer's, one frame
  late, after a PAL two-tick frame with a diagonal step.** Found by
  instrumenting `Race.map_errors` in a probe (scratch `a21probe.py`): the
  stale cell held the world tile 128 rows / columns away, exactly at a held
  window corner, gone the next frame. The test now excuses only that cell on
  only that frame, and asserts no screen pixel shows it.
- **clunky / MEDIUM — instrumenting the profiling build moves the worst
  frame.** Extra stamps change the boot's length, which shifts which frames
  are PAL two-tick frames, so the player's inputs per tick and therefore the
  race differ: the spike under study (one rival's maneuver section, ~44
  lines in one tick) did not recur in the instrumented build. Per-car stamps
  into a scratch state array (`xprof`, never committed) were the usable
  method; a sporadic spike needs a recorded tick index, not a frame index.
- **clunky / LOW — a frozen copy's `assets` is `build/assets/fgt`, not
  `build/assets`.** `play.ASSETS` points at the `fgt` subdirectory; copying
  `build/assets` whole fails at boot (`fgt_intro.inc` not found). 5 minutes.
- **clunky / LOW — the `superforge` MCP server did not connect this session**
  (connection closed at start); every inspection went through scratch
  scripts on `MesenRunner`/`Machine` instead.


## Phase 2 — audit (2026-12-07)

> Reports: `docs/audit/forge_gt-newtracks-p1-audit-2.md` (audit-2 of phase 1)
> and `docs/audit/forge_gt-newtracks-p2-audit-1.md` (audit-1 of phase 2);
> probes outside the repo (`~/gt_resume/newtracks/audit_p2/probes/`).

- **surprise / HIGH — a generator that imports another generator is a
  prerequisite the Makefile does not know.** `tracks_convert.py` and
  `lines_bake.py` began reading the road profile's grip from
  `gen_game_data.py` (`trackgeom.ref_scale`); the rules for `$(FGT_TRACKS)` and
  `$(FGT_LINES)` list neither it nor (for the tracks) `trackgeom.py`. A later
  change to the profile's slopes rebuilt the stats and left the two layouts'
  advised speeds and rival lines as they were: the delivered ROM was not the
  commit's (3,037 bytes), every test in the implementer's tree was green
  against the stale image, and an hour of balance work on two events rests on
  it. Found only because the audit's first act is a clean build and an md5.
  Suggest: derive each rule's prerequisites from the tools' own imports (a
  five-line `modulefinder` pass in the Makefile's `$(shell …)`), or make
  `make forge_gt` print the md5 of a from-scratch build in CI-less trees
  before a ROM is called delivered. The "bare-check" gate would have caught it;
  it is asked only of the delivered tip.
- **surprise / MEDIUM — "passes on PAL" does not survive a stricter check.**
  Phase 1's four cone tests passed under `SF_REGION=pal` with a four-tile rim
  left out; the remediation made them rimless and exact on NTSC and nobody
  re-ran them on PAL: two fail (one cell, one frame, at the window's corner
  after a two-tick frame). And the tick-for-tick model test compares a frame
  with a tick, so it cannot pass on PAL at all. A module's docstring should
  say which of its tests are PAL-capable, and the PAL subset should be one
  named pytest marker rather than a `-k` expression each lane re-invents.
- **clunky / MEDIUM — a probe that watches a per-frame shadow misses a PAL
  two-tick frame.** The fish-out's black tick and the tick after it can share
  a frame on PAL: the brightness shadow then never reads `$80` at a frame's
  end, and a probe (mine, first version) that waits for it attributes the
  third fish-out's place to the first. Read `US_FISH` crossing 8, not the
  shadow.
- **clunky / MEDIUM — two emulators at a time, and every probe is a
  30-second power-on plus per-frame 32 KB VRAM reads.** A sixty-case sweep of
  one invariant is half an hour; six such invariants are the afternoon. A
  `Machine` snapshot / restore (asked for in audit-1's cuts too) would have
  cut the pass by more than half.
- **clunky / LOW — `pgrep -f NAME` in a wait loop matches the loop's own
  shell** (HANDOFF §5 warns of `pkill`; the same holds for a harmless-looking
  `until ! pgrep -f …`): two waiters of mine never ended and had to be
  stopped. Wait on a file the job writes last.
- **clunky / LOW — `Race.put()` on a layout that does not reseed leaves the
  streamer's residue in view** (it is a teleport). For screenshots at named
  places the audit's captures on ICE MIRROR show dark stale tiles on the snow
  that are the harness's, not the game's; a `Race.put(…, reseed=True)` that
  calls the kernel's own reseed would make placed captures trustworthy on
  every layout.
- **easy (win) — the art lanes' `*_moments.py` lists.** Thirty-odd named
  poses a circuit, importable: the ROM's frames at the same poses and a
  two-row strip against the lane's own sheet took minutes a circuit.
- **easy (win) — audit-1's probes were left beside its report's logs**
  (`audit1_p1/probes/`): `aud.py`'s whole-window check and the battery diff
  were reused nearly as they were.
- The `superforge` and `fetch` MCP servers did not connect (as in every lane);
  nothing needed them.

### Phase 2 — audit, the second auditor (2026-12-07)

- **surprise / HIGH — a stricter check found an old defect, and nobody owned
  the question "harness or kernel?".** The PAL-red cone tests (A2-1) were
  handed over as "a one-frame corner cell, maybe the read model". It took
  reading `fgt_stream.asm` against two logged frames to see it is the
  streamer: on a slice-limited frame a row is staged over the CAMERA's
  columns, not the window's, so the window's corner holds the cell 128 tiles
  on. It has been there since int29; it persists (and was driven into view)
  if the centre steps back before the catch-up. When a new rimless check goes
  red on old code, the first question should be "which invariant does the
  kernel actually keep?" — write that invariant next to the streamer
  (`VRAM == the LAST window`, or the hybrid) so tests and kernel argue about
  the same thing.
- **surprise / MEDIUM — `Machine.screenshot()` advances a frame, and a probe
  that photographs "on a dropped frame" manufactures more dropped frames.**
  The first replay of the dam's after-flag drop logged ten "uncounted" frames;
  nine were my screenshots (each advancing a frame and so stepping the
  counter twice per loop). After the flag the pads are released anyway, so
  the fix was to let the screenshot BE the frame's advance. Worth a sentence
  in `machine.py`'s docstring next to `screenshot`, not only in STATE files.
- **clunky / MEDIUM — `frame_scan` cannot tell a by-design lag frame from an
  overrun.** A fish-out or a reseed loses one NMI under forced blank; the scan
  reports it as DROPPED. Its pack driver never falls in, so "0 dropped" on the
  new events said nothing about those frames — until the run home on
  GREYWALL DAM fell in by itself (G3) and the scan's one NTSC drop looked like
  an overrun. Let the scan tag a frame whose brightness shadow is `$80` as
  `blank`, separate from `dropped`.
- **clunky / MEDIUM — no snapshot, again.** Proving the corner cell persists
  meant replaying a 1,500-frame drive plus 786 careless frames for every
  variant of the step back; the reverse-and-turn attempt that finally put
  the cell on screen was the sixth replay. (Same ask as audit-1's cuts.)
- **clunky / LOW — a lane log grepped for "end <name>" matches an earlier
  failed run of the same name.** Name re-runs uniquely (`…_b`) or count
  matches.
- **clunky / LOW — the minimap check by screenshot.** A "line pixel" mask of
  bright-and-unchanged pixels takes in the sky behind the HUD map, so a
  dot-to-line distance of 0 proves little; a composite of the sixteen frames
  was the evidence. A HUD-layer read (the minimap's own tiles from VRAM,
  drawn) would make the check exact.
- **easy (win) — the first auditor's probes and STATE file.** Every probe
  had a docstring with its usage; most ran first time. The handover cost
  about twenty minutes of reading.
- The `superforge` and `fetch` MCP servers did not connect; nothing needed
  them.
- **surprise / MEDIUM — a "careful" passing rule that never passes.** The
  first suited driver checked for road 10 texels beyond the pass offset —
  wider than the narrowest roads — so on GREYWALL DAM and SEVEN ARCHES it sat
  behind slower cars to the flag (5th and 4th) and the fields looked wrong.
  A driver rule needs its own sanity race on the narrowest floor before a
  whole race batch is spent on it. ~40 min of emulator time.
- **clunky / MEDIUM — two pytest processes in one tree after a tool edit
  collide in `make`.** Every test module rebuilds at start, and every
  `tools/fgt/*.py` is a prerequisite of the blobs; editing `solo_laps.py`
  while two modules were about to start made both run `make` at once and one
  failed ("make forge_gt failed"). Rule: freeze tool edits while modules are
  queued in that tree, or run measurements from a frozen copy (which the lane
  did for races: `--frozen` everywhere).
- **clunky / LOW — a job queued behind a build ran before the build's output
  existed** (jobs appended to a running chain reached the line before the
  frozen copy was made: eight "ROM not found" races). Gate queued jobs on the
  artefact (`until [ -f ... ]`), not on wall order.
- **clunky / LOW — `ab_trace.py`'s driver could not finish RED MESA or the
  GRAND FINAL** (pure pursuit, "no flag" in 40,000 frames): `record_race`
  now keeps the trace it has. Its compare also flags the DSP's live
  ENVX/OUTX read-outs, which move with a two-line timing shift; read them as
  timing, not behaviour.
- **clunky / LOW — three slots appending to one race log interleave its
  headers.** Each race prints its block at the end, so a header line no
  longer belongs to the block after it; the first table mislabelled rows
  (a "HARD stock" with the ceiling driver). Parse the block's own `setup`
  line and tell the console by headline seconds against the laps (frames vs
  ticks), or give every job its own log.
- **surprise / LOW — the suite's careless drive is a random walk keyed to
  the stick's schedule;** moving that schedule from frames to race ticks
  (so PAL drives the same race time) changed which cones it met and once
  which rescue it met — its coverage floor (40 knocks) is a heuristic, now 30.

## Music fold (2026-12-08)

Six owner-approved songs folded into the new-circuits build
(`claude/fgt-nt-music`, from b3bd245a): race_g RUNWAY 27, race_h MAPLE KNOT,
race_i GREYWALL DAM, race_j ICE MIRROR, race_k SEVEN ARCHES, race_m NEON
HARBOR (race_b kept, played by no circuit, "NEON HIGHWAY" on the music test).

- **clunky / MEDIUM — six song branches, one shape of change, six copies of
  it.** Every composer branch edited the same nine shared files (banks.json,
  banks_export/*, export/*, the enums, menu_music.asm, main.asm's song table,
  the README tables, four test modules), claimed song id 12 and hard-wired a
  PREVIEW remap into main.asm and three test maps. Each merge was 19
  conflicting files, every one resolved the same way. What made it cheap: a
  per-fold script (take the fold's side of every shared file, append the
  bank to banks.json and the stand-in to fgt.terrificaudio, regenerate the
  export with the patched compiler, then the banks; the README rows copied
  from the branch). Better for the next song: the song table and the music
  test are DATA now (`gen_game_data.py` `RACE_SONGS` / `CIRCUIT_SONG_OF`;
  menu_music.asm builds its pieces from the generated `FGT_MT_RACE<i>` rows;
  the tests read banks.json and the README), so a new song's branch should
  touch only its own `songs/<song>/`, one `banks.json` entry, one stand-in
  and one row in each of those two lists — and a preview should be a
  one-line `CIRCUIT_SONG_OF` change, not edits in four files.
- **clunky / LOW — the stand-in convention drifted.** Five branches added an
  id-only stand-in to the old-voice project (each saying "number it 12" in
  its comment, each a different shape: one bar of rest, two bars of the
  song's pulse, a one-note bass); the airport branch hand-edited
  `tad_audio_enums.inc` instead and told the next person to "re-add it after
  regenerating". The fold gave race_g a stand-in like the others and fixed
  the ids in the comments. A stand-in template in the README would stop it.
- **surprise / LOW — the enum ids are the project's song index + 1** (id 0
  is the blank song). The fold script's first guess (the index) would have
  written the wrong id into a comment; the compiler's enums are the truth,
  read them back after every regeneration.
- **surprise / LOW — ca65: a generated equate is not a constant inside the
  menu's scope.** `.sprintf("%d", .ident("FGT_MT_RACE0_SONG"))` inside
  `menu_music.asm` (included in the menu scene's scope) fails "Constant
  expression expected" even though `fgt_game.inc` defines it globally — the
  scoped lookup is deferred. `main.asm` (global scope) works the same
  expression out into `FGT_MT_RSONG<i>` and the menu reads those.
- **clunky / LOW — the music test's text column is 14 characters.** race_b
  needed a name of its own once NEON HARBOR played race_m; "NEON HARBOR
  (OLD)" does not fit. It is "NEON HIGHWAY" (the take's own name, the one
  the owner used) — one string, `gen_game_data.py` `EXTRA_SONG_NAMES`, if
  the owner wants another.
- **clunky / LOW — the README's ARAM table was stale on the base**: every
  figure was from before `splash` / `cone_bonk` (48 B off in every race
  bank). Regenerated from `audio_banks.py report` on the folded tree; the
  table is now generated text in all but name — a `report --markdown` would
  keep it honest.
- **clunky / LOW — the engine-audio module's `freeze()` rebuilds the TREE's
  own build** (touches main.asm, `make FGT_DEFS=...`, copies, restores), so
  no other test module may run in that tree while its whole-race tests
  start: they would read a NOPITCH ROM. Same class as the phase 3a entry
  above (two pytest processes colliding in `make`); the fold ran those
  alone.
- **easy / LOW — "is it the right song" from the audio itself.** The
  composers' own emulator renders (`music5/<circuit>/song/renders/`) make a
  reference: an 8 s in-race recording's onset envelope slid over each
  reference picks its own song every time (r 0.79-0.96, the next best under
  0.52). For a sparse sting under the engine the onset envelope is too weak
  (LOSE 0.11); a log-spectrogram correlation separates WIN and LOSE
  (0.485 / 0.476 against their own, 0.37 / 0.36 against the other). Script:
  `~/gt_resume/newtracks/music_fold/tools/match_audio.py`.
- **surprise / MEDIUM — race_g trips the audio driver's lag detector on
  RUNWAY 27; the songs' own checks never looked.** The engine-audio
  module's same-notes test (run on new layouts by adding them to its RACES
  from a driver script; the module itself races only SUNSET BAY and NEON
  HARBOR) passes on GREYWALL DAM NTSC and PAL outright, and on RUNWAY 27 its
  note comparison is clean (10,053 / 10,137 note labels compared, 0
  differing, ticks never drift) but its last assertion fails: the driver's
  sticky lag bits are set. Clearing them each frame counts 22 frames of a
  4.5-minute NTSC race (36 for the effects' timer), every one in the
  racing phase, spaced in multiples of 98 frames — one bar of race_g at 147
  BPM — so the S-SMP overruns a song tick on a few dense bars, with or
  without the engine's and rivals' commands (the control build lags too).
  The base ROM on the same layout (race_b) never lags; GREYWALL DAM
  (race_i), ICE MIRROR (race_j), NEON HARBOR (race_m), and SEVEN ARCHES
  (race_k) and MAPLE KNOT (race_h) over ~40,000 frames each (the pursuit
  driver does not finish those two) never lag either.
  The composers' "lockstep 0 cells" check is a different one (the RACE's
  state, ROM against ROM) and cannot see this. Not changed here (the fold
  does not touch notes); the owner's call whether a sub-tick slip on a few
  bars matters (nothing audible was found in the recordings).

## Playtest 1 — horizon (2026-12-08)

The seam haze (`claude/fgt-nt-horizon`, from e2f8d679): the owner's "flat
single background color" between the floor and the sky.

- **surprise / MEDIUM — a test pinned the look the owner rejected.**
  `tests/test_fgt_sky_convert.py::test_far_ground_matches_the_floor_edge`
  required the panorama's last line to be ONE colour end to end (the ground
  plus the seam's fog) — i.e. it asserted the flat band as an invariant.
  It was the right check of a design decision and the wrong kind of test to
  keep once the decision is the owner's to judge: an aesthetic written as a
  pixel-equality rule reads as "the contract" to the next agent. Replaced
  by properties of the picture (no three lines one colour, small steps,
  the strip and the floor meet).
- **surprise / MEDIUM — the band was in the SKY's art, not the engine.** The
  brief (rightly cautious) pointed at the floor's far clip and the gradient
  tables; one screenshot read row by row (std 0.0, one colour, picture lines
  65..71 — PNG rows are picture + 7) put it in the panorama's own
  far-ground strip, painted by `themes.ground_strip`. Read the rendered rows
  before reading the HDMA code.
- **easy / MEDIUM — iterate on colour data without a rebuild.** The
  gradient blob's file offset is in the allocator's globals include
  (`ES_R_FGT_SKY_GRAD_FILE`), so a ROM copy can be re-patched from the
  converter in a second (`<resume>/newtracks/horizon/scripts/tune.py`;
  byte-identical to a full build bar the header checksum). A full
  `make forge_gt` is 1-2 min; a capture of twelve events ~10 min. Worth a
  committed tool if anyone tunes the sky again.
- **clunky / LOW — the superforge MCP server was down all session** (connection
  closed at start): everything went through bash and the Machine API.
- **clunky / LOW — the Mesen2 source tree is not on disk** (`/tmp/Mesen2`
  holds only the built core), so CLAUDE.md rule 7's "read the PPU source"
  could not be followed for the HDMA mode-1 / CGADSUB-per-line question; the
  emulator's own pixels (the converter's tables composited exactly, 99 %+ of
  pixels) were the evidence instead.
- **clunky / LOW — growing a rom claim moves every blob after it**: the build
  stops with "address drifted from its rom claim — run
  tools/fgt/blob_order.py --write". The message is the fix; it costs one
  rebuild.
- **surprise / LOW — this lineage has no pytest.ini, so pytest takes the
  MAIN checkout's.** Run from a worktree under `~/SuperForge/.claude/worktrees/`,
  pytest walks up to `~/SuperForge/pytest.ini` (the dead Lua
  lineage's): rootdir is the main checkout and its `pythonpath = .` puts
  that tree on `sys.path`. The FGT test modules insert their own tree's
  `tests/` and `tools/fgt/` first, so nothing here resolved to the wrong
  file, but any bare import that only the main checkout provides would
  silently come from it. A one-line `pytest.ini` (or `-c /dev/null`) in
  this lineage would close it.
- **surprise / LOW — a `-k` selection across modules can supersede a
  module's Machine.** One pytest run of the horizon, converter, race-view
  and `test_fgt_newtracks.py -k "sky or floor..."` reported three
  newtracks cone tests red with `MachineError: this Machine was superseded
  by a later load`; the same three alone: 3 passed. The selection, not the
  ROM — run gameplay modules on their own, or by node id.
- **clunky / LOW — `until ! pgrep -f "<pattern>"` waits on itself.** A wait
  loop that greps the process table for a pattern its OWN command line
  contains never ends (the shell running the loop matches); three such waits
  sat ~10 minutes before anyone noticed. Wait on an output file's line
  count, or on the PID you launched.

## Playtest 1 — gameplay (2026-12-08)

The owner's first play of the five circuits: the run home after the flag hit
walls (SEVEN ARCHES, MAPLE KNOT), no splash showed a car going in, and a
rival pushed off the dam drove on over the water. Branch `claude/fgt-nt-play1`.

- **surprise / HIGH — two indirect-evidence tests shipped both defects.**
  `test_the_run_home_after_the_flag_stays_on_the_road` read the floor code
  under the car's CENTRE: `fgtr_step` slides a car back off a wall tile, so a
  car scraping a wall always has road under its centre — the test was green
  while the probe counted 17 and 42 wall contacts on the two circuits the
  owner named. `test_a_rival_shoved_toward_the_water_eases_back_to_its_line`
  shoved with a pad script that never pushed a rival more than 6.5 texels
  off a line 11-13 texels from the water — it could not reach the case it
  was named for, and the spec was amended from its result ("rivals are never
  fished out"). Reproducing the owner's case took a "lean on it" controller
  (nose 12 degrees into the rival, held level with it) at a place chosen from
  a measurement of where the lines run nearest the water (waypoint 19), not
  from where the water is nearest the centre line. Lesson for the shove
  class: find the place from the follower's own margin, and assert the
  centre REACHED the hazard before asserting anything about what follows.
- **clunky / MEDIUM — `pgrep -f` matches its own wait loop.** An `until !
  pgrep -f 'python probe'` loop never ends (the loop's own command line holds
  the pattern); two background waits had to be stopped by hand. Use `ps -eo
  cmd | grep -q '^python probe'` (anchored on the process's own argv[0]).
- **easy / LOW — a screenshot is a frame, also for a frame-step check.** The
  new run-home test counts `US_FRAMES` steps every frame and takes a picture
  every 30: each picture read as a dropped frame until the count was re-based
  after it (test-authoring.md says so; easy to forget in a loop that does both).
- **surprise / MEDIUM — after a rescue the scene freezes the effect sprites**
  (`scenes/race.asm`: particles hold still for the ease frames), so sprites
  freed at the fish-out's black tick came back with the picture at the old
  place. Freeing is not enough there; the spray's OAM entries are parked
  directly (`fgtw_dry`). Any effect tied to a reseat must do the same.
- **clunky / LOW — OBJ VRAM and CGRAM are full in a race;** the only room was
  sixteen blank tiles in the HUD's fixed strip, and the only water colours
  are the pause panel's palette (OBJ 7, constant through a race). Recorded
  in `tools/fgt/pack.py` ROBJ SPLASH and `fgt_fx.asm`'s asserts.
- MCP `superforge` server disconnected for the whole session (bash fallbacks).
- **surprise / MEDIUM — three cone tests go red only in a whole-module run.**
  `test_fgt_newtracks.py` on NTSC, whole (54 min): `test_a_wide_line_inside_
  the_cones_is_never_off_course[left/right]` and `test_the_surface_code_the_
  race_holds_under_the_car_on_and_round_a_cone` failed with `MachineError:
  this Machine was superseded by a later load` (a harness-state failure, not
  an assertion); the same three re-run alone on the same ROM (88ff564f)
  passed. Not investigated (no cone code changed on this branch); whether it
  is pre-existing needs a whole-module run on the base ROM.
  **Classified (follow-up): harness, pre-existing.** The same three fail the
  same way in a whole-module run on the base ROM d2faee8b (3 failed, 48
  passed, 5 xfailed, `Machine superseded` 9 times in the log), and pass when
  the three are run together alone, on the base ROM and on 659c4800. An
  earlier test in the module leaves the emulator core in a state these three
  trip on — an ordering dependency in the test module, not the ROM.
- **surprise / MEDIUM — "time lost at the flag" is not a measure of a
  penalty for a rival.** The follow-up asked to shorten the rival's time out
  of the race until it lost 3-4 s at the flag; the loss at the flag stayed
  ~5 s for 30, 60, 120 and 160 ticks out (2.6 s at 40 on one console, 5.6 s
  at 30 on the other): it is dominated by which slower rivals the car
  rejoins behind. Measured as A7 measures the player's (ticks to a waypoint
  20 on) the cost is smooth in the time out (2.90 s at 120, 3.25 at 140,
  3.57 at 160) — tuned on that instead (150 ticks: 3.45 NTSC / 3.40 PAL).

## Music fold (extended songs) (2026-12-08)

The five owner-approved extended songs (`race_g` .. `race_k`) folded over
their short versions (`claude/fgt-nt-music-ext`, from a9900711): song
directories, CHANGES.md, the README's rows and paragraphs, banks_export.
Clean build 14a105a7 (6,291,456 B), all 8 gates rc 0; banks 6/6, music
test 5/5, audio 7/7, newtracks subset 13/13, engine-audio subset 13/13;
RUNWAY 27 race-state lockstep against a9900711 0 differing cells NTSC and
PAL; the rival-fade test red with the same assertion as on the base.

- **clunky / MEDIUM — the song branches still describe the preview, the
  tree describes the game.** The earlier fold rewrote each song's README row
  and paragraph (circuit names, "a preview, on X for now" removed); the
  extended commits were made on the preview branches, so a plain "take the
  branch's row and paragraph" (what the first fold's `readme_fold.py` did)
  silently reverted those edits — it did on `race_g` here before a check
  caught it. What worked: a 3-way merge of the README (base = the song
  branch's previous commit, theirs = the extended commit, ours = the tree),
  conflicting hunks resolved by hand (rows, and the `race_i` / `race_j` /
  `race_k` paragraphs whose opening sentences the fold had rewritten). A
  song's prose living in its own `songs/<song>/` file, with the README
  generated from it, would make every later fold a file copy.
- **surprise / LOW — `race_i`'s extension adds a song instrument (`rim`) on
  a sample the effects already hold.** The bank tool renames the effect's
  copy `rim_sfx` and inserts the song's `rim` among the instruments, so
  every instrument after it moves up one id: `race_i`'s WIN sting differs
  in 8 bytes (the closed hat 39 -> 40) though its notes and sound are
  unchanged, and the bank's common data grows 8 B. A byte compare of the
  stings needs the instrument table beside it to tell this from a real
  change.
- **clunky / LOW — `heavyrun`'s one machine-wide lock is shared with hours
  of FPGA jobs.** A `make forge_gt` queued behind several FPGA runs (4 h+
  in the lock); the build is not memory-heavy, so it ran under `prlimit`
  instead. The lock does not tell "heavy" from "must not overlap".
- **clunky / LOW — the worktree guard refuses compound shell lines that
  mention git** (a heredoc whose text has the word, `git show ... >` beside
  other commands, a `for` over git calls). Each git call has to be its own
  command line and scripts have to be files.
- **easy / LOW — "is it the EXTENDED song" from the audio itself.** The
  first fold's onset-envelope match on the race's first 8 s cannot tell
  the short and long versions apart (both start the same); recording 12 s
  after ~95 s of racing and sliding it over the WHOLE extended and short
  renders, onsets to find candidate alignments and a pitch-class profile to
  score them, lands in the extension material of the extended render at the
  expected time (the lane's scratch `match_ext.py`, beside the first fold's
  `match_audio.py`).
- **surprise / LOW — a `pgrep -f PATTERN` wait loop matched itself** (the
  waiting shell's own command line contains the pattern), so two job lanes
  would have waited forever; `[l]agcount.py` breaks the self-match.
- **surprise / LOW — a scratch script named `numbers.py` beside the
  recording tool shadowed the standard library.** Python puts the running
  script's directory first on `sys.path`; `test_forge_gt_audio` imports
  `statistics`, which imports `numbers`, which ran the README-patch script
  and failed two recordings. Name scratch helpers so they cannot collide
  (`readme_numbers.py`), or keep them out of the directory of a script that
  imports the test modules.
- **clunky / LOW — editing a job script while two lanes were running it
  killed both lanes.** Bash reads a script as it goes; adding a case to the
  job runner mid-run left the running copies parsing a shifted file
  ("syntax error near unexpected token"). Copy a runner before changing it,
  or write each batch's runner fresh.
- **surprise / LOW — the RUNWAY 27 driver-tick overrun went DOWN with the
  longer song.** Same count as the first fold (`lagcount.py`, the race's
  lag bits cleared each frame, model 7, NTSC): a9900711 with the short
  `race_g` 17 music / 38 effect-timer frames in a 16,331-frame race; the
  extended song 4 / 8 in 16,335 (the first 42 bars are unchanged, so the
  dense bars the first fold found now come round about half as often).
  MAPLE KNOT, GREYWALL DAM, ICE MIRROR and SEVEN ARCHES: 0 / 0 before and
  after. (The first fold's 22 was on e2f8d679, before the playtest-1
  changes moved the race.)

## UI tweaks (nt6u) (2026-12-11)

- **surprise / MEDIUM — `test_forge_gt_pause_menu.py` no longer collected.**
  Its module-level guard `(ENGINE_IDS, MENU_MOVE, MENU_SELECT) == (range(14, 34),
  12, 9)` went stale when the music fold added songs and moved every effect id
  by two. The ids themselves are read from the export, so only the guard was
  wrong, but the whole file errored at collection: the pause menu went
  untested through the fold. Updated to `(range(16, 36), 14, 11)`. A guard
  that restates values read a line above is a tripwire for the next shift.
- **surprise / MEDIUM — a 2 KB race buffer cannot go in `state.toml`.** The
  allocator sorts the race's user state, it does not keep the file's order, and
  the race's state already nearly fills the low-RAM mirror: adding
  `pmbuf = "u8[2048]"` pushed `US_CARS`, `US_LS` and a dozen DB=0 arrays past
  $2000 (their asserts caught it). The way out is a feature `[[claims.wram]]`
  pinned with `at =` above the mirror (`fgt_pm_buf`, $7E:5C40).
- **surprise / LOW — the no-literals gate rejects a WRAM claim at a round
  address.** Pinned at $8000, every `#$8000` immediate in the engine (bit
  masks) became "an allocated address" — 44 findings. Pick an address no code
  uses as a constant.
- **surprise / LOW — VRAM read-back needs a dummy read.** Reading the BG2
  panel map with VMAIN $80 after setting VMADD, the first word came back
  twice and every saved row was one word late (the latch refills before the
  address steps). One dummy `$2139` read after each VMADD write fixed it; the
  exit window's byte-identical restore test caught it.
- **clunky / LOW — `compose.py title` cannot make a local change.** It
  re-quantizes the whole picture, so brightening one rim moved all eight
  palettes (12,484 pixels changed), and a Blender re-render is not
  bit-identical either. The rear-rim fix was pasted into the render round the
  rear wheel only, and only the 14 tiles there were re-mapped to the
  existing palettes (`ui_tweaks/tools/rim_local.py`).
- **clunky / LOW — `[init] zero` does not clear a WRAM claim on a restart.**
  The ten-restarts drift test saw the pause buffer from the last pause. It is
  composed whole at each open, so it is in the test's SCRATCH set.
- **surprise / MEDIUM — "centred" meant the words inside the frame, not the
  panel on the screen (nt6u -> nt6v).** nt6u moved the whole pause panel to
  the picture's centre; the owner wanted the window where it was and the
  text centred inside it. Measuring the nt5m panel first would have shown
  the real defect: inside the frame the words sat 2 px from the top and 15
  from the bottom. The horizontal complaint came from the labels: the block
  with its cursor was already 7 | 7 px, but the labels alone were 14 | 7.
  For a layout request, measure and report the current gaps before changing
  anything, and confirm which box "centred" refers to.
- **surprise / LOW — the words could not go back on BG3 at the old place.**
  The panel crosses the sky band's seam (line 72), BG3 is not drawn under
  it, and nt5m's text already ended on line 71. So no BG3 placement could
  move the list down. The nt6u sprite-tile words stayed. The worded rows
  were moved under a plain top row on a grid half a cell left of the panel's,
  with the glass under them shifted by 4 px to match. That gave centring
  with no extra sprites on any line.
- **clunky / LOW — `fgt_drive.equates` skips negative equates.** It parses
  only `NAME = 123 | $hex`, so the test's `geo()` lost `FGPM_TXT_X = -4`
  (KeyError). The pause test parses negatives itself now.
- **clunky / LOW — width-lint treats same-named cheap locals in one file as
  one label.** A new `@glass` in fgpm_compose was charged with the A16
  arrivals of fgpm_tiles' `@glass` ("annotation-contradicts-arrival"). The
  fix was a rename (`@gbyte`). This is the second time in this lane; a
  unique local name per file avoids it.

## Rival engine audio status (2026-12-11)

- **surprise / HIGH — a test red for weeks was the test reading the music,
  and nobody looked at the rows.** `test_a_rival_fades_with_distance_and_drops_as_it_passes`
  fails with "the rival was heard further out than FGSN_RIV_FAR"; its
  `drone()` helper takes ANY sounding voice on G/H that is not the player's
  engine as the rival. With nobody near, the rival effect is released and the
  race song takes G back (driver effect channel 8 reports `$ff`, voice G plays
  song sources 1 / 5). The feature is fine at that distance; the helper needs
  to require the driver's channel to report a rival id (40..45). Treating it
  as "pre-existing red" hid that the test had stopped checking anything past
  that line — the real problem (the voice is 9-15 dB under the mix) was never
  under test, because the only level assertion is "quieter than the engine".
- **clunky / MEDIUM — no way to solo one S-DSP voice in the harness.** Mesen
  has no per-voice mute in the lockstep core; the rival-only render was made
  by pointing every other source's DIR entry at an existing silent BRR end
  block every frame (`newtracks/rival_audio/scripts/race_probe.py --mute`),
  verified by 0 differing frames in car positions and effect ids. A
  `Machine.mute_voices(mask)` would make audio-level checks a one-liner.
- **clunky / LOW — a published build has no symbol map beside it.**
  `builds/superforge_gt_nt5m_14a105a7.sfc` cannot drive `play.Career` on its
  own; rebuilt 0dd7a28c (md5 matched) to get `build/fgt/symbol_map.json`.
  Shipping the map next to each published ROM would save the rebuild.
- **clunky / LOW — the worktree guard refuses compound shell lines** (`&&`
  chains with heredocs or `git` with `..` ranges); scripts had to be written
  with the Write tool and run in separate calls. Also: the superforge MCP
  server was down this session.

## Rival engine audio fix (nt6r) (2026-12-12)

- **surprise / MEDIUM — two processes importing the engine-audio test (or
  anything calling `audio_banks.bank_srcn`) at once collide.** `make_bank`
  does `os.makedirs(<build>/fgt_banks/srcn/<bank>/src)` without
  `exist_ok`, so the second process dies at collection with FileExistsError
  (a pytest run) or before its first frame (a measurement run: one of ten
  race recordings was empty and had to be redone). Stagger starts by ~20 s,
  or make the srcn cache atomic (build in a temp dir, rename).
- **surprise / LOW — one loudness cap cannot fit five engine loops.** The
  rival loops differ by ~4 dB in level (V8 loudest, the two-engine pack
  quietest); a single VMAX that put the V8 rival under the player's engine
  dropped the pack more than 6 dB under it. Measured per family on the
  S-DSP (OUTX x VOL) and set a per-effect cap table instead. Any future
  "same channel volume, different sample" mix needs the sample's own level
  measured, not assumed.
- **clunky / LOW — the driver's channel report leads the S-DSP by a key-on.**
  On the frame the driver takes the rival effect, voice G can still be
  sounding the song's last note; a "which voice is the rival" helper must
  also check the voice's source number.
- **easy / LOW — the gain-ramp test is red on nt6u already**
  (`test_the_engine_restarts_on_a_gain_ramp_then_the_fixed_level`: GAIN
  `[127, 127, 218, 218, 127 ...]`); reproduced on the untouched cc39c4db
  tree, so it is not this change. Not investigated here.
- **surprise / MEDIUM — `test_no_music_command_waits_for_the_engine_or_the_rivals[ntsc-street]`
  went red on a test heuristic, not a sound change.** Its "is this PLAY_SFX
  a rival's start" check looked one frame ahead. An ordinary effect the
  driver takes no channel for (street race, NTSC frames 3985 and 4005), with
  a rival starting the next frame, was counted as a rival start too:
  effects 1113 / 1115. Traced both builds: every effect goes out on the same
  frame and the channel state matches apart from the rival filling a free
  channel. The look-ahead is now used only when the next frame sends no
  PLAY_SFX of its own. Since nt6r hears rivals out to 256 texels, rival
  starts are frequent enough for the coincidence to show.

## The title's evening (nt8) (2026-12-21)

- **surprise / MEDIUM — the logo sweep's OBJ window hid every sprite on the
  logo's lines, always.** Between sweeps its bands sit past the right edge, so
  with TMW on nothing of any sprite shows on lines 6..69. Nobody could see it
  while the sweep was the only thing there; a train, a moon and half a sun
  would have vanished on those lines. The windows are on only while a sweep
  runs now, and the second one makes a box for the moon. Before putting a new
  sprite on a screen, read who owns TMW / WOBJSEL.
- **surprise / MEDIUM — transfers, not bytes, are what a VBlank runs out of.**
  The allocator charges 128 B a transfer. The first encoding of the train's
  film (best sharing, 8x8 tiles) was 69 transfers a frame; the bytes were
  never the problem. Encoding it as runs with a price on each run (and new
  tiles bought only for the frames that need them) brought it to 40, 20 a
  VBlank, in the same 32 KB.
- **surprise / LOW — a tile the art never fills still shows what was there.**
  The first build drew blocks of noise beside the train: 21 of its 104 tile
  places are never written by any film frame, and held the intro's emblem or
  power-on VRAM. A streamed sprite needs every tile of its sprites written
  once, not every tile of its art.
- **surprise / LOW — the glow, the prompt's text and the train's dearer half
  could land on one frame** and pass the 40-line guard by one line, on one
  frame of 3,681. Only a probe of the whole loop found it; 300 frames of
  settled title (the older guard) were all green. A screen with a long cycle
  needs its cost measured over the whole cycle.
- **clunky / LOW — quantising tiles in a strip made every tile border an
  edge.** The joint quantiser re-dithered each palette's tiles laid side by
  side, and its edge test then switched dither off on every tile's border
  columns: visible vertical steps in the road. Edges come from the whole
  picture now.
- **clunky / LOW — `width_lint` reads same-named cheap labels (`@out`) of two
  routines in one file as one label** when a plain label between them is a
  data label or an anonymous one, and reports a width contradiction that is
  not there. Renaming one is the way round.
- **clunky / LOW — `make bare-check` is not usable at a lane's end**: it runs
  the whole suite in a clone. `publish.py`'s clean-archive build covers "no
  stale tree"; the rest of what bare-check buys was not run for this change.
- **clunky / LOW — `~/bin/heavyrun`'s lock is one queue for every project.** A
  1 GB Blender render waited behind eight FPGA jobs. It is not one of the jobs
  the lock is for; it ran under its own `systemd-run` cap at `nice 10` instead.
- **easy / LOW — two priorities and a colour 0 did the occlusion.** With the
  sky on BG2 and everything else on BG1 with priority, sprites of priority 2
  rise and set behind the line, the trees and the logo pixel for pixel, with
  no masks at all.
- **clunky / LOW — giving an audio window back changes the committed export
  report.** `audio_banks_export.py regions()` is in `report.json`, and the
  silent build stops when the report differs, though every audio byte is the
  same. Re-export with the patched compiler (`~/toolchains/tad-sf`; its path
  has to be given as `FGT_TAD_COMPILER`) after any change to the regions.
- **surprise / HIGH — the renderer's own border cut the train's roof off, and
  every test agreed with it.** `scene_title_night.py` rendered the train
  inside a border that stopped 8 lines short of the roof at the left edge.
  The film, the approved preview and the tests' reference picture all came
  from those renders, so 27 tests and an audit passed; the owner saw it on a
  console in one look. The new test takes the roof's edge from screenshots
  alone (it must keep falling from the left edge). After rendering into a
  border or a crop, check that nothing touches it; `compose_night.py` stops
  now if something does.
- **surprise / MEDIUM — a "refuse to start" branch skipped the "stop" branch's
  clean-up.** The code restarts the sweep's cycle while a sweep runs; with a
  train due the new cycle was refused, and nothing ended the old sweep: its
  light stood on the letters and its windows cut the train. When a cycle can
  be restarted while it runs, test the restart in every phase of it.
- **clunky / LOW — `Machine` does not expose the emulator's write and execute
  stamps**, which give the exact line of every PPU write in a VBlank. The
  audit reached into the library for them; worth a helper.
- **clunky / LOW — `ab_trace.py record_race` prints nothing until the race is
  over**, about 18 minutes on a loaded box.

## Softer leads (2026-12-23)

- **surprise / MEDIUM — a lead's name is not its voice.** The front-end and
  old race songs' `lead_saw_round` / `lead_pulse_round` are the swap's
  saxophone and clarinet (`songs/<song>/fgt.terrificaudio`), not the
  generated saw and pulse of `gen_audio_samples.py` that the names suggest.
  A brightness check that reads `@` names alone blames the wrong file. Read
  the song project's `source`.
- **clunky / LOW — the brightness review needs a venv.** `audio_brightness.py`
  wants scipy and mosqito, which the project venv does not carry. A
  scratch venv (`pip install numpy scipy matplotlib mosqito`) works.
- **easy / LOW — the cleanroom gate caught my write-up.** I first named the
  reference games in `docs/fgt/soft_leads.md`, and `make cleanroom` failed
  on it. Describe references by kind and year, and keep them outside the tree.
- **clunky / LOW — ca65 lives in `~/toolchains/cc65/bin`** (or
  `~/toolchains/src/cc65/bin`), not on PATH, and the project venv is
  `~/SuperForge/.venv/bin`. A fresh shell's `make forge_gt` fails
  with Error 127 until both are on PATH.

## SUPERFORGE GT: best places of the replaced circuits (2026-12-23)

- **surprise / LOW: a red run can be red for the wrong reason.** The new
  v0.13-save test failed on the unfixed ROM as it should, but at the wrong
  line: the fixture's career has no car, and HOME does not open EVENTS
  without one. It showed only when the same line failed on the fixed ROM.
  Read the failing assertion of a RED run, not just its count.
- **surprise / LOW: a place is stored by EVENT, a best lap by LAYOUT.** Events
  7..10 race layouts 10, 8, 9, 7, so the "same numbers" of the two tables are
  not the same circuits. Go through `fgt_event_tab`.
- **clunky / LOW: `docs/dx_paper_cuts.md` is not on this lineage.** Briefs
  name it; the GT entries live in this file.

## The opening: player lane (2026-12-23)

- **surprise / HIGH — a loaded song is not a running driver.** TAD's loader
  holds the DSP in reset and mute, and after the last byte the driver clears
  its echo buffer (~15 frames) before it unmutes. The emulator plays the
  cartridge's sound through a muted DSP, so the first build started its track
  into silence and sounded right. Read FLG off `SpcDspRegisters`; wait for an
  acknowledged command, not for `Tad_IsSongLoaded`
  (`game/forge_gt/msu1/tad_ready.inc`).
- **surprise / MEDIUM — a capture spends a frame.** `Machine.take_screenshot`
  advances one frame. `advance(1)` + screenshot in a loop samples every other
  frame, which would have let a one-frame blink of the emblem through. For
  "every display frame", capture back to back and advance nothing.
- **surprise / MEDIUM — sound started in a tick is heard a frame before what
  the same tick draws.** The tick runs before the display frame its sound is
  heard with; its picture waits for the next NMI. The hook test found it.
- **clunky / MEDIUM — `fgtt_put_dec` with no width in Y hangs the scene.** Y
  is an input the short name does not suggest, and a wild one loops for
  minutes. A readout "that only prints" still has to be run before a cart.
- **clunky / MEDIUM — two `make`s in one `build/` corrupt each other's
  objects** ("Invalid string index in module"). Side-by-side test modules
  need one build first and a switch that skips the fixture's `make`
  (`FGT_OPENING_BUILT`).
- **surprise / LOW — import numpy after the emulator core**, or the core
  segfaults with no traceback (known; met again in a scratch script).
- **easy — the allocator found the real shortage.** The race has 1 B of direct
  page left; the refusal listed every holder, and the fix took minutes.

## The opening's score (2026-12-23)

- **surprise / MEDIUM: `tools/fgt/audio_brightness.py` reads a 44.1 kHz WAV as
  32 kHz without a word.** `load()` resamples 48 kHz only, so every band is
  measured in the wrong place. `art/fgt/film/opening_check.py` resamples to
  32 kHz first and calls its functions. It should refuse a rate it does not know.
- **surprise / LOW: the title song runs a little fast on the driver.** `#Tempo
  86` renders at about 172.4 BPM, not 172: its hook lands about 6-10 ms before
  8 beats of 172 are up. Harmless over 8 beats; a longer overlap would drift.
- **clunky / LOW: the synth is slow on a loaded machine** (over 2 minutes a
  render; the plucked strings are long recursive filters). Keep the unmixed
  buses and tune level, shelf and drive from those.

## The opening film (2026-12-23)

- **surprise, MEDIUM** Blender with `use_persistent_data` lost most of the title car's parts on one picture in eighteen
  (the lamps, wheels and trim gone, the shell left). Off in `opening_shots.py`; no error is printed, so look at every picture.
- **surprise, MEDIUM** Smoke that "did not render" was exactly behind the car as the camera saw it. Six test renders of
  materials and lights before a look at the line from camera to car: check the geometry first.
- **surprise, LOW** A fit that starts at (0, 0) in scipy's Nelder-Mead takes a first step of 0.00025, so it reported
  "0.00 pixels off" without looking. `opening_joins.py` gives its own first step and was checked with planted shifts.
- **clunky, LOW** Stopping the shell round a capped Blender leaves the Blender running (flock, systemd-run, blender):
  it went on writing old pictures into the final folder. Stop the Blender's own PID.
- **clunky, LOW** `film_shots.py` ran its `main()` on import; it is guarded now. `opening_cut.py` has no `BRIGHT`: `film_cut.py`'s is used.
- **surprise, LOW** `s15_stop`'s first 42 pictures already end with the car side-on and nearly stopped: read the last
  picture of a cut before planning the shot that follows it.
- **surprise / HIGH — y 240 does not park a 32x32 sprite.** It comes round to
  the top 16 lines. The logo's parked ring quadrants kept their "large" bit
  and showed a scrap of ring at the top left for 12 frames; my own "first lit
  pixel" measurement then took the scrap for the logo and reported a wrong
  start-up time. The tests looked at the emblem's own pixels from beat 4 on.
  What was missing is the opposite question, on every frame: is anything lit
  that should not be? (`test_only_the_emblem_is_lit_from_power_on_to_its_stop`)
- **surprise / MEDIUM — a verdict needs a count, not only the absence of
  faults.** "NO FAULTS" was printed for a film that never showed a picture.
- **surprise / MEDIUM — `test_forge_gt_rom0.py` rebuilds the tree's ROM with
  planted defects.** Run beside other modules it broke nine of their tests
  ("another process rebuilt the tree's ROM") and left a modified `title.asm`
  in `git status` until it ended. It belongs in a tree copy of its own.
- **clunky / LOW — three standard-side tests were red before this work**
  (checked on `29b32e4a`): `test_fgt_exhirom.py::test_a_bank_tiled_run_...` and
  `test_forge_gt_rom0.py::test_the_asset_windows_...` ask the allocator for
  eight free windows the full map no longer has;
  `test_fgt_tools.py::test_every_generated_blob_...` finds the title picture's
  padding not zero. Left as they are.

## The opening, audit-1 (2026-12-23)

- **surprise / HIGH: a `.ifdef` on a `-D` symbol inside a macro can turn itself
  off in a scope.** `MSU1_STATUS` tests `.ifdef MSU1_BUSY_SIM` and then uses the
  name. Included in `.scope opening`, the first expansion has the busy code and
  the later ones do not, so the slow-cart build polled the seek with no
  simulated delay and looked perfect. Write `::NAME` in both places, and check
  a test build's bytes before trusting what it shows.
- **surprise / MEDIUM: a 32 px sprite parked at y 240 is on screen.** Its last
  16 lines wrap to the top. y 240 parks 8 and 16 px sprites only.
- **easy / MEDIUM: capturing every display frame is cheap.** The whole opening,
  2,639 frames, was compared with the file and the logo's timeline in about 3
  minutes. Sampling two frames hid two planted faults.
- **clunky / LOW: `Machine` has no reset**, so a reset in mid-film can only be
  approached by loading a mid-film dump of RAM at the reset vector.

## The opening: audit-2 (2026-12-23)

- **clunky / LOW: the check ROM cannot be built slow.** `forge_gt_msu1_busysim`
  has no readout and `forge_gt_msu1_check` has no busy switch, so testing the
  readout's verdicts on a slow port meant rewriting the make recipe by hand
  (`-D FGT_FILMCHECK -D MSU1_BUSY_SIM=115`). A dead port needs a ROM patch: the
  poll count wraps at 256, so no value of the switch is "for ever".
- **surprise / LOW: planting a wrong picture in the film file does not test the
  picture test**, which reads its answer from the same file. Break the player in
  a tree copy instead; three small ROMs took a few minutes
  (`docs/audit/fgt-opening-audit-2.md`, F3).

## The opening: the arrival (2026-12-24)

- **surprise / MEDIUM: `sm_hdma_shadow_clear` clears the channels too** in a
  build with an INIDISP gate. That is right in a scene switch (forced blank,
  HDMA off) and wrong on a lit screen: called while the last frame of the beam
  was still to be drawn, it stopped the frame's window and clipped the logo at
  x 200. Whole-screen captures of every frame showed it at once; nothing else
  would have.
- **surprise / MEDIUM: an overrun VBlank looks like a dim frame, not like
  garbage.** Beat 126's VBlank ended on line 261; the frame came out grey with a
  dark first line. Stamping the V counter at the start and the end of the hook
  found it in one run.
- **clunky / LOW: BG palette 0 of the title is not the logo's alone.** 48 cells
  of the car use entries 10..15. A tool that recolours a "logo palette" has to
  ask the picture, not the comment.
- **clunky / LOW: a scene's DP is garbage until its enter has run**, and
  `ES_SM_CTL` names the scene before that: a script that waits for the scene
  alone reads noise as its state.
- **surprise / MEDIUM: a failed `cd` ran a patch in the wrong tree.** A script
  meant for a scratch worktree that no longer existed carried on in the real one,
  detached its HEAD and patched two sources. Nothing was lost. Scripts that patch
  start with `cd X || exit 1` and check `$PWD`.
- **clunky / LOW: the front-end modules run `make` themselves**, so editing a
  source while one runs changes its ROM under it. Its guard says so plainly; edit
  and measure in a plain copy of the tree instead.
- **surprise / LOW: how late is late?** Builds with a delay put in on purpose
  showed that an overrun on the hit costs one frame, and an overrun while tiles
  are copied costs a broken strip for as long as they are shown. The copying after
  the change now ends 15 lines early; it had ended 4 early for no reason.
- **clunky / MEDIUM: six register-gate tests had been red since the film player
  came in**, and that lane did not report them. Naming WRIO, JOYSER and MSU1 and
  refusing GP-DMA on channel 5 made exact pins stale (a fixture that used WRIO as
  its port without a name, one on channel 5, the list of CPU-bus names). A change
  to `allocator/schemas.py` or `no_literals.py` has to run `test_reg_gate.py`,
  `test_reg_ownership.py` and `test_no_literals.py`: 2 minutes, no emulator.


## The opening: the arrival, audit-1 (2026-12-25)

- **easy / MEDIUM: the film need not be sat through.** Every run of the arrival
  played 40 s of film first: four minutes a run on a busy machine. Moving
  `US_OT0` and `FV2_C_CLOCK0` back by the same frames at beat 11 and setting the
  stream to RESYNC lands at beat 116 in seconds (try a second jump two frames
  longer if the last picture comes up in buffer B). That made a press at every
  frame of the arrival affordable, on both consoles.
- **clunky / LOW: a `TICK: ok` note is for the next line that names something.**
  An equate between the note and its label makes `tick-check` red
  (`docs/audit/fgt-opening-arrival-audit-1.md`, F2).
