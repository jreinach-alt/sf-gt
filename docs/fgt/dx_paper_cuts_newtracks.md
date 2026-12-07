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
