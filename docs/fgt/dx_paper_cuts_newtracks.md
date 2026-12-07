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
