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
