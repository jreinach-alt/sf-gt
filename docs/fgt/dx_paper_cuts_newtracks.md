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
