# SUPERFORGE GT — showroom turntable set (hand-over)

The owner's note: the menu turns the cars "from top-down" while the showroom
is seen from the side, and the turning car overlaps the bottom of the frame.
Cause: the menu's turntable shows the **race tier-0 frames**, rendered from
31.8 degrees above the horizontal, with the ground point at (68, 156) — the
front edge of the turntable deck, 12 rows above the detail strip.

This folder is a dedicated set for the menu: the same eight models, the same
33 angles, the same 64 x 48 box and tile layout, the same palettes — rendered
from the showroom backdrop's own camera angle, with a ground point that stands
the car on the centre of the turntable.

## The numbers

| | |
|---|---|
| camera depression | **9.07 degrees** (race tier 0: 31.8) |
| projection | orthographic, one scale for all 33 angles and all eight models |
| scale | **14.1 px per model unit**: body 28 px wide end-on, 54 px long broadside (race tier 0: 15.0) |
| box | 64 x 48, nothing opaque in the outer 2 px (content spans x 2..61, y 16..44) |
| anchor | **(32, 40)**: x = the seam between columns 31 and 32, y = the row holding the ground point. Same pixel in all 33 frames of all eight models. |
| ground point on screen, `home` | **(70, 143)** — the turntable's centre |
| ground point on screen, `shop` | **(71, 147)** — the lift bay's centre |
| bytes | 50,688 per model (33 x 48 tiles x 32 B), 405,504 for the eight, plus a 1.2 KB `.inc` |
| light | one point sun on the car's centre plane, 64 degrees up, in front of the car (the viewer's side) — left-right symmetric |
| wheels | still (the race rig rolls them a quarter turn across the 33 frames; a parked car's do not) |
| shadow | the car's plan outline on the deck, flat index 15, inside the box at every angle |

### How the angle was derived

`show_const.py` restates the backdrop camera from
`art/fgt/ui/blender/scene_backdrops.py` (`home` and `shop` share it): at
(0.15, -7.9, 1.50) aimed at (0.15, 0.4, 1.18), 31 mm on a 36 mm sensor,
`shift_y` 0.02, rendered 768 x 672 and box-filtered to 256 x 224 with no crop.
The turntable's deck top is centred on (-2.05, 0.4, 0.185), radius 2.25.

A sprite is an orthographic picture; the backdrop is a perspective one. The
orthographic camera that agrees with the perspective picture at a point is the
picture's local linear map there. At the turntable centre it is:

    one metre across the room (X)  ->  (+26.42,   0.00) px
    one metre into the room   (Y)  ->  ( +6.96,  -4.16) px
    one metre up              (Z)  ->  ( -0.27, -26.28) px

so a circle on the deck is squashed to 4.16 / 26.42 = 0.1576 of its width:
**asin(0.1576) = 9.07 degrees**. That is the angle the set is rendered from.
For comparison, the plain line of sight from the camera to the turntable
centre is 8.71 degrees below the horizontal, and the whole deck's outline in
the picture (119 px wide, 20 px tall: its near half is drawn bigger than its
far half) has the axis ratio of a 9.8 degree view. The lead's "roughly 9" is
right on all three readings; 9.07 is the one that matches the deck under the
car. At the shop's lift bay the same camera gives 10.10 degrees (line of sight
9.69): one degree, 0.4 px over the car's half-length — one set serves both.

Checked against the real picture, not just the script: `verify_view.py` finds
the turntable's LED ring in `art/fgt/ui/renders/home_render.png` by colour
(2,153 pixels) and measures their distance to the ellipse the projection
predicts — mean 0.47 px, worst 0.96 px in 256 x 224 pixels (the ring itself is
about 1.5 px thick).

### How the scale and the anchor were chosen

`render_show.py --fit` projects every vertex of every model through the camera
at all 33 angles (no rendering). The widest thing is NOVALUX S on the diagonal
(a = 12): 2.081 model units either side of the ground point. A sprite pixel is
car when the car covers half of it and the outline is one pixel more, so 29.5
px either side of the seam is the most the 2 px margin allows:
29.5 / 2.081 = 14.17, floored to **14.1**. On the pixels the eight strips span
x 2..61 exactly. The box's height is not the limit: the tallest car (GLACIER
X4) stops at row 16 of 48, so the anchor row was chosen to sit the car low —
row 40, the lowest outline pixel on row 44, the margin starting at row 46.

### Where the car lands on screen

With the ground point at (70, 143) in `home`, over all eight models and all 64
turntable positions (33 frames plus 31 flipped) the car covers **x 40..99,
y 119..147**; with (71, 147) in `shop`, x 41..100, y 123..151. The free area
is x 8..108, y 36..166 (list panel from x = 112, detail strip from y = 168,
title box to y = 31): at least 8 px clear on the right, 15 below, 83 above.
`preview/frame_check.txt` is that check's output; the test repeats it.

## What to look at

- `preview/before_after_home.png`, `preview/before_after_shop.png` — the
  tier-0 race frame at (68, 156) against this set at the new ground point,
  five turntable positions, two cars, 3x, the panel rectangles drawn in.
- `preview/stage_car0_1x.png`, `_car4_`, `_car6_` (and `_3x`) — the whole
  256 x 224 picture: `home` (top two rows) and `shop` (bottom two) at turntable
  positions 0, 8, 16, 24, 32 and the flipped 40, 48, 56.
- `preview/stage_zoom_car<m>.png` — the same, cropped to the car, 3x.
- `preview/contact.png`, `contact_1x.png` — all eight cars at eight angles.
- `preview/all_frames.png` — every frame of every car at 2x with the anchor
  ticked: the car does not hop or breathe.

## Files

    frames/show_car<m>.png   m = 0..7: 2112 x 48 indexed, 33 frames of 64 x 48
    show_meta.json           box, margin, anchor, view, screen positions, each
                             frame's opaque extent (the converter checks against it)
    show_const.py            the numbers: the backdrop camera and its projection,
                             the derived angle, the box, scale, anchor, light
    render_show.py           Blender: one model, 33 angles (adapted render_car.py)
    det_mesh.py              makes the models build the same mesh every run
                             (see "A fault found on the way")
    pixelate_show.py         data frames -> indexed strips + show_meta.json
                             (adapted pixelate.py; fails on any spill past the margin)
    sheets_show.py           preview/ and the frame check
    fit_all.sh, fit_scale.py the scale / anchor fit (no rendering)
    verify_view.py           the projection against the rendered backdrop
    build_showroom.sh        all of it, from the models
    show_convert.py          -> tools/fgt/show_convert.py
    test_fgt_show_convert.py -> tests/test_fgt_show_convert.py
    preview/                 the pictures above
    dx_paper_cuts_showroom.md

The models, materials and turntable yaw come from `art/fgt/cars/`
(`car_models.py`, `carlib.py`, `rig_const.py`) by import — nothing there is
copied or changed. The palette is read from `art/fgt/cars/paints.json`.

## Integrating

1. Move this folder's contents to `art/fgt/cars/showroom/`, except
   `show_convert.py` -> `tools/fgt/` and `test_fgt_show_convert.py` -> `tests/`.
   Every script finds `art/fgt/cars` as its parent directory there (and as
   `../../cars` here); nothing else needs editing.
2. Build step: `python3 tools/fgt/show_convert.py --src art/fgt/cars/showroom
   --out build/assets/fgt` (it finds `../paints.json` itself), and
   `... --check` to verify. Output: `fgt_show0.bin` .. `fgt_show7.bin`,
   `fgt_show_meta.inc`.
3. Engine (`fgt_show.asm`), as far as I can see from reading it:
   - stream the frame from `fgt_show<model>.bin + frame * FGT_SHOW_FRAME_BYTES`
     instead of the tier-0 entry of the car directory. Frame size, tile order,
     the 8 x 6 slot and the six-sprite layout are those of a tier-0 frame.
   - `FGSH_X = FGT_SHOW_SCREEN_X`, `FGSH_Y = FGT_SHOW_SCREEN_Y` (70, 143), and
     `FGT_SHOW_SHOP_SCREEN_X/_Y` (71, 147) on the shop screen.
   - the OAM y uses `FGSH_Y - FGT_SHOW_ANCHOR_Y - 1` in place of
     `FGT_CAR_T0_ANCHOR_Y`; x stays `FGSH_X - 32` flipped or not (the anchor is
     the box's centre seam).
   - palette: unchanged. The strips use each model's race palette; paint swaps
     of roles 1..5 work as they do now.
   - do not run the race's spoke swap (roles 10 / 11) in the menu: the car is
     parked.
4. `build_showroom.sh` regenerates the set (about two minutes of Blender on
   four cores). It writes raw renders to `build/fgt_show_work/` and converts
   into `build/assets/fgt/` unless told otherwise (`--work`, `--assets`).

## What was verified, and how

- **The view.** (a) The camera angle is measured from the finished strips:
  in a three-quarter frame the two visible wheels are a wheelbase apart in
  depth, so their vertical separation over their horizontal one, times
  tan(yaw), is sin(depression) — independent of the scale and the wheelbase.
  Over 14 frames each: PICO 13 8.96, HALCYON C 9.09, GLACIER X4 9.14 degrees
  (stated 9.07), and the scale comes out 14.1 px/unit. The identical
  measurement on the race tier-0 strips gives 31.8, 31.9 and 32.1 degrees and
  15.0 px/unit — the race camera — so it tells the two apart. (b) The stated
  angle and screen positions are re-derived in the test from the camera line
  parsed out of `scene_backdrops.py`, with a second projection written there.
  (c) That projection is checked against the rendered backdrop (the LED ring).
- **Falsified.** In a scratch copy of the integrated layout I re-rendered the
  whole set from the race camera (31.8 degrees) and ran the test module: 9
  tests went red (the three wheel-angle tests, the three wheel-hub tests, the
  stated-view test, the anchor test, the one-scale test). Presenting those
  strips under a meta that claims 9.07 degrees makes the converter refuse them
  ("...puts it 4.2 rows below ... rendered from another camera").
- **The frame.** Every opaque pixel of all 264 frames is inside x 2..61,
  y 2..45 (`pixelate_show.py` fails otherwise; the converter and the test
  check again). No pixel of any of the 8 x 64 turntable positions enters a
  panel, in either room.
- **The palette.** Each strip's entries 1..15 equal the model's colours in
  `paints.json` and, read straight from the PNG, the palette of that model's
  race tier-0 strip. The pipeline writes palette indices by material role and
  never matches colours.
- **Determinism.** Two complete runs of `build_showroom.sh` into separate work
  directories (separate Blender renders) gave byte-identical strips,
  `show_meta.json`, blobs and `.inc`, and all 264 raw renders were
  pixel-identical between the two. Blender's own PNG files are not
  byte-comparable (it stamps them) and are never checked in.
  **This did not hold at first, and the cause is in the shared car library**:
  see "A fault found on the way" below.
- **The converter.** Round trip through a decoder written in the test; tile
  bytes against planes worked out by hand; `--check` on fresh, stale and
  missing output; every refusal driven by a planted fault.
- **The integrated layout.** The test module was run from `tests/` in a
  scratch tree laid out as in "Integrating" above (60 passed), as well as from
  this folder (60 passed).

Not verified: nothing here was run on the console or in the emulator — I was
asked not to build a ROM. The engine notes above come from reading
`fgt_show.asm`, not from running it.

## A fault found on the way (it also affects the race frames)

My first two-run comparison passed. After a change to the rig I repeated it
and one sprite pixel of AEGIR LM (frame 9) differed between two runs of the
same scripts. The cause is not in the showroom rig:

- `carlib.ellipsoid` builds its mesh with `bmesh.ops.create_uvsphere`. From
  one Blender process to the next that mesh has the same vertices but its
  faces in a different order, each starting at a different corner. The first
  corner decides which diagonal a quad is split along when it is rendered.
- AEGIR LM's four fender humps are ellipsoids, and the wheel arches are cut
  out of them with the EXACT boolean, which carries the scrambled order into
  its result. SPARRA RS and AEGIR LM also have ellipsoid head lamps.
- Measured: built three times each, the unpatched models 1 and 7 gave three
  different mesh signatures (only the `head`, `fhump`, `rhump` objects
  differ); the other six models gave the same signature every time. Six
  AEGIR frames rendered four times differed from the first render in 82 raw
  pixels in total; between two full builds 19 of its 33 raw frames had at
  least one differing pixel, and one of those tipped a sprite pixel.

`det_mesh.py` fixes it for this set without editing `carlib.py`: it wraps
`carlib.ellipsoid` so each ellipsoid's mesh is rebuilt in a canonical order
(vertices sorted, each face rotated to start at its lowest vertex, faces
sorted) before anything uses it. With it, all eight models give one mesh
signature over three builds, the same six AEGIR frames are pixel-identical
over four renders, and two full builds agree byte for byte.

**The race pipeline still has the fault**: `art/fgt/cars/build_all.sh` can
produce a `car7_t<t>.png` (and in principle `car1`) that differs by a pixel
from the checked-in one. The checked-in strips are the build's inputs, so
nothing is wrong in the ROM; but a re-render there is not reproducible until
`carlib.ellipsoid` gets the same treatment (`det_mesh.canonicalise`, called
on each object at the end of `ellipsoid`). I did not touch it — it is outside
this task and could change race frames by a pixel.

(Later: the race pipeline's `render_car.py` now calls `det_mesh.install()`
too, so its re-renders are reproducible. It went in with the SPARRA RS's
driver, when only model 1 was re-rendered; the other seven models' race
strips were not re-rendered and still carry whatever diagonal their own run
picked. The driver's own round parts are built from explicit rings
(`car_models._ovoid`), never `create_uvsphere`.)

## What is not right, or is the lead's call

1. **The car is small for the room.** The backdrop is drawn at 26.4 px per
   metre at the turntable; a model unit is about 0.9 m, so a true-to-scale car
   would be 90 px long. The 64 px box caps it at 54 px: the car is 0.59 of the
   room's scale and takes up under half of the deck's 119 px. It stands on the
   turntable correctly and reads as a car at 1x, but it is a small car on a
   large turntable. A bigger sprite box would not cure it: the turntable's
   centre is at x = 70 and the list panel starts at x = 112, so with 3 px to
   spare the car can reach 35 px either side of its ground point, against 30
   now — in a 72 x 48 box (9 x 6 tiles instead of 8 x 6) about 16 px/unit,
   0.68 of the room's scale. The pipeline is parametric (`BOX_W`,
   `BOX_H`, `PX_PER_UNIT` in `show_const.py`) if that is wanted. The fuller
   cure is on the backdrop's side: a smaller deck (radius about 1.4 instead of
   2.25), its centre and the camera left where they are — the frames here
   would not change — or a turntable further from the panel.
2. **The shadow is flat, not soft.** The palette has one dark entry (15) and
   no room for another; a dithered edge at this size read as dirt. On the lit
   deck it reads as the contact line; on the shop's dark floor it all but
   disappears, which is harmless.
3. **Orthographic, not perspective.** The backdrop camera is 8.6 m from the
   turntable centre, so a real car there would show perspective: in a
   three-quarter view its near wheel would be drawn about a fifth bigger
   than its far one. The set has none of that. I kept it orthographic because
   one scale for all angles was asked for, because the race frames are, and
   because the box is already the limit: a perspective car's near end is
   magnified, so the whole car would have to be drawn 15 to 20% smaller to
   stay inside the same 64 px. Say if you want it anyway; a perspective camera
   on the car's centre plane keeps the flip trick valid.
4. **Two screen positions.** `home` and `shop` differ by (1, 4) px because the
   lift bay is 0.2 m further from the camera than the turntable and on the
   floor rather than on a 0.185 m deck. If one constant is preferred, the
   turntable's (70, 143) must be the one: the deck is a visible ellipse and
   the car has to turn about its centre; in the shop nothing marks the spot.
   I composited the shop at (70, 143) as well and it looks right there too
   (the car sits 4 px further back between the posts), and it clears the
   panels by more than the shop's own position does.
5. **`show_meta.json` carries each frame's extent** and the converter refuses
   a strip that no longer matches it. That is deliberate (a nudged frame is
   caught at the pixel), but it means the strips and the meta must be
   regenerated together — `pixelate_show.py` always does.
