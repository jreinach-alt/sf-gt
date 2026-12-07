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
