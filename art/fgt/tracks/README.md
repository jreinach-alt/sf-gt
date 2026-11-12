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
