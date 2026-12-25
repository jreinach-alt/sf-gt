# SUPERFORGE GT — tracks

Six original circuits (docs/fgt/art_bible.md section 3). Everything here is
authored by the scripts in this directory; nothing is downloaded and no real
circuit is traced or named.

    python art/fgt/tracks/build_all.py            # everything: Blender, convert, review, check
    python art/fgt/tracks/build_all.py --no-render  # from the checked-in renders (no Blender)
    python tools/fgt/tracks_convert.py            # what the build runs (numpy + Pillow only)
    python tools/fgt/tracks_convert.py --check    # the outputs on disk are current

## The pipeline

| step | file | does |
|---|---|---|
| define | `track_defs.py` | the six circuits as data: control points `(x, y, fillet radius)` in driving order, the start line |
| centre line | `tools/fgt/trackgeom.py` | rounds the control polygon into straights + true arcs, validates the rules of the road, emits path / grid / speed |
| describe | `scene_core.py`, `scene_themes.py` | the scene as a stack of flat layers: ground, masks, instanced objects, the road |
| model + render | `blender_build.py` (run by `render_tracks.py`) | builds the layer meshes and emission materials in Blender 4.2, renders top-down orthographic, 4096 x 4096, 1 px = 1 texel, north up |
| index | `render_tracks.py` | snaps the render to the scene's materials -> `track<t>_top.png` (palette index = material) + `track<t>_materials.json` (colour + surface per material) |
| convert | `tools/fgt/tracks_convert.py` | render + definition -> `build/assets/fgt/fgt_track<t>_*` |
| review | `make_review.py` | `track<t>_overview.png`, `shots/`, `track<t>_sheet.png` from the CONVERTED assets through `tools/fgt/preview.py` |

`plot_layouts.py OUTDIR` is the layout tool: centre lines only, no Blender.

## Why the art looks the way it does

The floor is 262,144 tiles drawn from 256, in 80 colours. A free-hand render
cannot be squeezed into that after the fact (a first attempt rendered the
swept road as smooth curves: 1,933 unique tiles for one circuit, and reducing
them to 256 by clustering left ragged kerbs and broken paint). So the source
art is BUILT for the tile grid, and the quantiser is a safety net that, on all
six circuits as delivered, has nothing to do:

* flat emission colours only; the render is one Cycles sample through a
  0.01 px filter (a point sample per texel) — no antialiasing, no noise;
* ground textures are 8 x 8 and locked to the world tile grid;
* area scenery is drawn from masks on the tile grid with 45-degree chamfers
  (or as whole tiles), so a boundary costs a handful of tiles however long;
* objects are modelled once and instanced at tile-aligned positions;
* the road edge is snapped to a lattice on the tile borders (4 points per
  tile side; 3 inside kerbed corners): inside each tile the edge is one
  straight cut between two lattice points, the chain is continuous and never
  more than 1.33 texels (2 in kerb zones) from the true curve. The white edge
  line and the kerb are painted per tile from that cut;
* straights run only in the 24 directions that repeat exactly on that
  lattice (slopes 0, 1/3, 2/3, 1, 3/2, 3, vertical), so a straight edge is a
  perfectly straight line of two or three repeating tiles.

Each material carries a surface type (road, kerb, grass, sand, wall, start,
pit); the render's palette index is the material, so the per-pixel surface
mask is the same picture.

## Files per track `t`

    track<t>_top.png          the Blender render, indexed (converter input)
    track<t>_materials.json   material table (converter input)
    track<t>_overview.png     512 x 512, racing line coloured by advised speed
    track<t>_sheet.png        the screenshots on one sheet
    shots/track<t>_NN_*.png   preview.py frames around the lap (256 x 224)
    tracks_report.json        the converter's numbers for all six

## Circuit 6, RUNWAY 27 (new tracks, phase 1)

A cone course on open concrete: no road ribbon, no kerbs. Its theme is its
own module, `theme_airport.py` (the loader at the foot of `scene_themes.py`
picks up `theme_<name>.py`), with three helpers beside it:

    theme_airport.py     the airfield: pavement plan, paint, buildings, aircraft
    airport_cones.py     where the cones stand (walls, pairs) — the 16-texel lattice
    cone_check.py        proves no car crosses a cone wall untouched, on the
                         CONVERTED floor: 16 headings, 1..8 texels a tick
    airport_moments.py   24 driver's-seat frames at the lap's named moments
                         (`--sky`: over the converted sky) -> track6_moments_{a,b}.png

How this floor stays inside 256 tiles (119 used) with nothing approximated:

* whole tiles of 8 x 8 textures for everything that repeats (concrete, grass,
  roofs, the runway's white paint, taxi lines, skid marks, cones);
* flat polygons with corners on the 8-texel grid and edges along it or at
  45 degrees for everything that is a SHAPE (the runway numbers, arrows,
  chevrons, the airliners, the tower, the tanks): a colour then costs one
  full tile and four half tiles, however much is drawn — provided the ground
  under it is uniform, so the plain slab is laid under every polygon (a slab
  joint under a shape would otherwise mint a variant of every tile it meets);
* nothing free-form at all.

The plain tile (the one a knocked cone's cell is rewritten to) is the only
tile drawn wholly in `slab_plain*` materials; cone tiles are drawn wholly in
`cone_*` materials (surface 9). `tracks_convert.py` reports both
(`plain_tile`, `cone_tiles`, `cones` in `tracks_report.json`;
`FGT_TRACK6_PLAIN_TILE`, `FGT_TRACK6_CONES` in the meta).

The low chase camera sees 33 texels either side of the car at the car and
flattens everything: scenery beside the course is a streak at the horizon.
What reads is paint under the wheels and things DEAD AHEAD at the end of a
leg (the red-and-white hut at the runway's end, the airliner nose-on beyond
the Apron Sweep, the tower beyond Tower Corner, the hangar doors before the
jog). Place landmarks where a straight points, just behind the cone line.

## Circuit 10, SEVEN ARCHES (new tracks, phase 2)

An old town at golden hour: cobbles on the whole lap (the low grip is the
layout's physics profile, not a surface — every road tile is plain ROAD),
walls right behind the kerbstones. Its theme is its own module:

    theme_oldtown.py     the town: cobbles, kerbstones, walls, roofs, the Circus,
                         the fountain, the aqueduct, the shadows, the crossings
    oldtown_moments.py   32 driver's-seat frames at the lap's named moments
                         (`--sky`: over the converted sky; `--only N,N --out DIR`
                         for single frames) -> track10_moments_{a,b}.png

What a driver reads:

* **a zebra crossing means BRAKE** — three before the Arch Gate, two before
  the Circus, the Fountain, the Scalinata, the Aqueduct bend and Porta
  Colonna; none before the Via Sacra kink, which is flat;
* **a dark band between two pale piers is an arch** — the Arch Gate at the
  end of the colonnade, the aqueduct's arch at the entry of its bend;
* **the sun is in the north-west**: a wall that faces it is gold, one that
  does not is violet; shadows run south-east at 45 degrees (the colonnade's
  columns across the start straight, the aqueduct's seven piers across the
  straight after its bend);
* the walls open twice: the sanded apron outside the Circus sweep (SAND) and
  the marble apron outside the Fountain's loop (PIT: drivable paint).

How this floor stays inside 256 tiles (179 used) with nothing approximated:

* the road edge on the fine lattice is 100 tiles before anything else is
  drawn (the Via Sacra's 1:3 diagonal wobbles on the coarse one), and it is
  the same everywhere: cobbles, a marble line, a kerbstone strip (KERB) on
  the off-road part of every edge tile. What stands behind the kerbstones —
  wall, sand, marble — begins on the next whole tile;
* everything off the road is whole tiles of 8 x 8 textures (roofs, walls,
  columns, piers, trees) or nested shapes on the 16-texel grid with
  45-degree corners (the Circus's tiers, the fountain's basins, the dome):
  two materials turn about cost four half tiles however many rings;
* a shadow is a polygon re-painted in shaded materials, clipped tile by tile
  (`Shade`), and only over whole cobble tiles, the edge tiles of
  axis-aligned legs and the lawn: every bar is the same dozen tiles. The
  colonnade's and the aqueduct's legs have the same edge phase (their centre
  lines are 4 mod 8), so they share them;
* cobble variants, crossings and the Scalinata's risers are whole road tiles
  and never touch an edge tile.

## Circuit 9, GREYWALL DAM (new tracks, phase 2)

A ribbon of concrete between deep water and a wall: no run-off anywhere on
the lap. The reservoir is inside the loop, on the driver's left all the way
round; on his right a parapet (the dam's crest, the void behind it) or a rock
face — and on the spillway bridge and the causeway, water on both sides.
Water is surface 8 (`WATER`): a car whose centre is on it is fished out.

    theme_dam.py     the dam, the reservoir, the valley: the road, its two kinds
                     of edge, the paint on the slabs, everything that stands by it
    dam_check.py     proves on the CONVERTED floor that nothing but WATER or WALL
                     borders the road, both sides, every texel of the lap; that the
                     drivable width is the whole road; where the water is on both
                     sides; that no puddle is reachable on the wall side
    dam_moments.py   36 driver's-seat frames at the lap's named moments
                     (`--sky`: over the converted sky) -> track9_moments_{a,b}.png

How this floor is built (180 tiles, 59 colours, nothing approximated; minimap 13 tiles):

* THE EDGE LATTICE IS THE COARSE ONE (4 texels, `scene_core.Q_COARSE`) for the
  whole lap — a third of the fine lattice's edge tiles. It holds a straight
  edge exactly only on an axis-aligned leg through a tile's middle (4 mod 8)
  and on a 45-degree leg whose x+y or x-y is 2 mod 4, so the layout is
  octilinear with those coordinates (`track_defs.py` `NEW_CIRCUITS[9]`).
* THE EDGE IS TILE-LOCAL, like the older circuits' kerbs, but there is one on
  every edge tile of the lap: `paint_edges` fills the off-road part of each
  (about 4 texels, 0 to 8) with hazard yellow where water lies beyond — yellow
  and black blocks 16 texels long on the straights, plain yellow round the
  bends — or with a grey gutter where the wall does. Both are KERB (road in
  physics, a rumble), so an edge tile is drivable whichever way its majority
  falls and the first WHOLE tile past it is water or wall.
* WATER: whole tiles of four 8 x 8 textures (three deep ones laid in broad
  wind lanes, a paler one along the dam's wet face and the north arm's shores)
  plus the spillway's two. Their highlight texels are the materials
  `water_hi1` and `water_hi2`, two colours no other material has — the engine
  shimmers the reservoir by cycling those two palette entries. The river below
  the dam is WALL (nothing reaches it).
* THE SLABS: expansion joints every 64 texels, world-locked in whichever of
  four directions (a row, a column, either diagonal of whole road tiles) is
  nearest square to the lap there, every other slab a shade darker; countdown
  bars (3 - 2 - 1, 8 texels deep) across the road before the six heavy stops
  (2 - 1 before the two medium ones), a board on the parapet or a post in the
  water beside each; a steel finger joint over every pier of the spillway
  bridge and every 192 texels of the causeway.
* THE PARAPET'S CHEVRONS at the outside of each corner are whole tiles, two
  yellow then two black along the lap: a stripe drawn inside the tile has a
  6-texel period and shimmers.
* THE VOID: beyond the crest's parapet the dam's face falls away in three
  darkening tones to the valley floor, the river and the powerhouse — WALL
  scenery whose only job in the frame is a dark band beside the crest.

Landmarks stand dead ahead at the end of each leg, just behind the parapet
(the valve house beyond the bridge, the works shed beyond the east wing, the
crusher shed at Quarry Corner, the silos at Silo Corner, the intake tower in
the chicane's elbow, the gatehouse at the kink, the keeper's house at the
last corner): the low camera shows nothing else of the scenery but a streak.

## Circuit 8, MAPLE KNOT (new tracks, phase 2)

Autumn flatlands: a dense ribbon of hairpins and esses folded on itself, a
railway viaduct across the middle of it. Four files:

    autumn_layout.py     the centre line, BUILT from its design numbers (a
                         214-degree bulb's tangent points and the esses' 2:3
                         diagonals are not round numbers); track_defs.py takes
                         its control points, the theme its rows and the viaduct
    theme_autumn.py      the floor
    autumn_check.py      proves on the CONVERTED floor that the road is walled
                         off from the world, that no patch of run-off touches
                         two legs (no way across a strip), that no run-off
                         inside a corner is deeper than 16 texels (no cut), and
                         that the six passes under the viaduct are square-on
    autumn_moments.py    24 driver's-seat frames at the lap's named moments
                         (`--sky`: over the converted sky) -> track8_moments_{a,b}.png

The layout is a closed meander, not a ladder: six east-west rows cross one
north-south line (the viaduct) and two of the turns WRAP another — the Sickle
(R 400 closing to R 88) sweeps round the outside of hairpin five, the last
corners round hairpin two. Legs are 166 to 260 texels apart, so:

* every strip between two legs has a hedge down its middle (the medial line:
  where the nearest centre-line point jumps from one leg to another) and
  every corner's inside is hedged right behind its kerb (`fields` pockets,
  strip "kerb") — `autumn_check.py` is the proof, run it after any change;
* the viaduct is NOT drawn (the road does not cross anything: newtracks_spec
  D3): only its shadow, a band 64 texels wide on tile borders, and its piers
  either side of each row. Every pass is on an axis-aligned straight, so the
  shadow costs five tiles (tarmac, its two edge-line tiles, grass, hedge).
  Hairpins one and five turn in 240 texels after the shadow's east edge: the
  shadow is the brake marker.

Each strip's wall is its own colour, so a driver knows the row he is on:
clipped hedge round the corners and between rows 1 and 2, the orchard's rows
either side of the esses, red maples along the south of the long return,
amber trees between rows 5 and 6 (whole tiles of the canopy textures).

How this floor stays inside 256 tiles (164 used, 68 colours) with nothing
approximated:

* the road's edge is on the COARSE lattice everywhere (`q_plain = Q_COARSE`):
  101 tiles for the bare ribbon where the fine lattice took 171. The edge is
  within 2 texels of the true curve instead of 1.33;
* axis-aligned legs lie on tile BORDERS (coordinate = 0 mod 8), not middles:
  the ribbon is 48 wide, so both edges are then tile borders — a road tile is
  all road, a verge tile all grass (legs on tile middles made half-and-half
  edge tiles whose surface is a tie);
* canopy is masks on the 16-texel grid with 45-degree corners over ONE ground
  (a ring of the solid grass is laid under every mass); everything else that
  stands on the ground is whole-tile pixel art, its bare ground the grass or
  the hedge under a WALL-surfaced name;
* leaves, fields, the worn middle of the straights, the rubber into the
  stops and the leaves on the tarmac are whole tiles, kept off every tile
  the road's edge cuts and off the tarmac's paint.

## Circuit 7, ICE MIRROR (new tracks, phase 2)

A lane ploughed on a frozen lake at twilight. The whole lane is ROAD painted
as ice (the engine's ice profile does the rest: `physics="ice"` in the
definition); outside it a shoulder of churned snow (SAND, 40-60 texels) and
then the snowbank (WALL). No kerbs: the lane's edge is deep blue ice against
white snow, the strongest value step in the frame.

    theme_glacier.py     the plan: lane, paint, slide marks, shoulder, bank, lake, shore
    glacier_art.py       the materials and the pixel work (tiles, 16 x 16 objects)
    glacier_moments.py   24 driver's-seat frames at the lap's named moments
                         (`--sky`: over the converted sky) -> track7_moments_{a,b}.png
    glacier_check.py     on the CONVERTED floor: the bank is sealed (a flood from
                         the lane through non-wall tiles, diagonal steps allowed,
                         never reaches the lake), every lane tile is road, the
                         shoulder is 32..64 texels deep on both sides all round

The ice pays steering out late, so every corner is signed before it, in one
language painted on the ice in red and white:

* white bars across the lane count down to a corner that ends a straight
  (2, then 1; the Hook, the lap's one heavy stop, counts 3 - 2 - 1);
* THE BAR, striped red and white across the whole lane: turn in here;
* nested red-and-white chevrons through the arc, pointing the way round;
* a red-and-white block against the inside at the apex — through the Slalom
  they alternate left, right, left: the gates;
* red boards on the outside bank of every arc: a dashed line at the top of
  the frame that bends the way the lane does.

Between corners the lane is three lanes of ice: a polished line swept darker
down the middle of every long straight (whole flat tiles), reflections and
hairlines either side of it, a white timing line across each long straight.
Through the corners the polished line gives way to the slide marks.

How this floor stays inside 256 tiles (203 used, 54 colours) with nothing
approximated:

* the lane's edge is the only free curve, cut on the coarse lattice
  (`q_plain=4.0`, 3 points a tile side: an ice-and-snow edge forgives it; the
  fine lattice costs 52 more tiles here);
* the SLIDE MARKS — the scratches a good driver's tyres leave through every
  corner — are free curves too, snapped to the same lattice: inside a tile a
  mark is one straight cut with a 2-texel line beside it, so a tile is a
  function of its cut and any number of marks share ~30 tiles. One cut a
  tile; a mark breaks where paint lies or another mark runs;
* the base ice tile is FLAT, so every polygon of paint (corners on the
  8-grid, edges along it or at 45 degrees) costs a full tile and four halves
  per colour; reflections, cracks, wisps of snow dust and skate scratches are
  whole-tile variants placed singly or in runs, never under paint (cracks are
  walks on the tile grid through six tiles that join at the middles of their
  sides);
* shoulder, bank and the bank's long shadow are masks on the 16-texel grid
  with 45-degree corners; pines, rocks and the fire are 16 x 16 objects on
  that grid; huts are roofs of whole flat tiles.

What the low camera shows is the lane and its shoulders; beyond the bank
only a strip at the horizon. Scenery is therefore spent where a leg points
(the orange hut dead ahead of the Hook's straight, the bonfire beyond the
Carousel's entry, the jetty and the frozen-in boat ahead of the west
straight) and on the INSIDE of the Carousel, whose island is pines to within
two tiles of the bank all the way round, with a lit cabin and a fire in a
clearing half way round.
