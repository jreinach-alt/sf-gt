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
