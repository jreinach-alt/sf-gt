# SUPERFORGE GT — art bible (asset contracts)

> **Working notes.** We wrote this for ourselves while building the game. It's long,
> and parts of it are out of date. For the short version, read
> [How the art was made](../art.md).

> Status: LIVE — the contract between the art roles and the engine. Every
> number here is either hardware (`docs/01_substrate_reference.md`) or comes
> from `tools/fgt/geometry.py`, which is the single source of truth for the
> race camera. If this file and `geometry.py` ever disagree, `geometry.py`
> wins and this file is the bug.

SUPERFORGE GT is an original career racing game for the SNES: buy a car, win
prize money on eleven circuits, spend it on parts that change how the car drives.
It is a plain 6 MB ExHiROM cart — no coprocessor — at a hard 60 fps. The race is
a Mode 7 floor under a Mode 1 sky band; cars are pre-rendered sprites streamed
into VRAM as they turn and recede.

**Everything is original.** No real car makes or models, no real circuits, no
real brands or sponsors, no existing game's names, characters, art or music.
Nothing is downloaded: every asset is authored here, procedurally or by hand,
and the script that made it is committed beside it.

## 0. Shared conventions

| thing | format |
|---|---|
| colour | SNES BGR555, little-endian word: `0bbbbbgg gggrrrrr`. A palette file is N words. |
| 4bpp tile | 32 B, SNES planar: 8 rows of (plane0, plane1), then 8 rows of (plane2, plane3). Pixel value 0 is transparent. |
| 2bpp tile | 16 B: 8 rows of (plane0, plane1). Pixel value 0 is transparent. |
| Mode 7 tile | 64 B: 8x8 pixels row-major, one byte per pixel = an absolute CGRAM index. |
| BG tilemap word | `vhopppcc cccccccc`: tile number (10 bits), palette (3), priority (1), H/V flip. Little-endian. |
| angles | heading 0 = north (world -y), increasing CLOCKWISE (east = 90 deg). |
| world | 4096 x 4096 texels, a torus. +x = east, +y = south. Map row 0 is the north edge. |

Source art lives under `art/fgt/<role>/` (Blender-generating scripts, renders,
contact sheets); converters live under `tools/fgt/`; the build runs the
converters and never runs Blender. **Rendered PNGs are checked in** — they are
the converters' inputs.

Blender is at `~/toolchains/blender/blender` (4.2 LTS). Render headless with
Cycles on the CPU (`blender -b --factory-startup -P script.py -- args`);
EEVEE works but takes a minute to start its software GL context.

## 1. The race frame

```
line   0 ┌──────────────────────────────┐
         │ HUD strip (BG3 text)         │  lines 0..23
      24 ├──────────────────────────────┤
         │ far sky: gradient + clouds   │  lines 24..47   BG2 rows 3..5, slow scroll
      48 ├┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┤
         │ horizon panorama             │  lines 48..95   BG2 rows 6..11, heading-locked
      96 ├──────────────────────────────┤  the seam: Mode 1 above, Mode 7 below
         │ Mode 7 floor, 128 lines      │  far clip 390 texels at line 96
         │              ▄▄              │
     200 │            [car]             │  player car ground point (128, 200)
     223 └──────────────────────────────┘
```

Camera (from `geometry.py`): pinhole, focal 192 px (67 deg horizontal FOV),
30.5 texels above the ground, geometric horizon at line 81. A ground point
`v` texels ahead and `u` texels to the right lands on
`(128 + 192 u / v, 81 + 5856 / v)`. The player car sits 49.2 texels ahead of
the camera. A car is 7.7 texels wide and 14.6 long; the road is nominally 48
texels (6 tiles) wide; the far clip is 390 texels.

`tools/fgt/preview.py` renders this exact view in software from a map, a
tileset, a palette, a panorama, a gradient and a car sprite. Use it: an asset
is judged in the frame, not on a contact sheet.

### CGRAM budget in the race

| words | owner |
|---|---|
| 0 | backdrop: the sky's base colour (the gradient adds onto it) |
| 1..15 | BG3 HUD text palettes (2bpp: four 4-colour palettes) |
| 16..47 | BG2 horizon panorama: two 16-colour palettes (BG palettes 1 and 2) |
| 48..127 | the Mode 7 floor: 80 colours |
| 128..143 | OBJ palette 0: the player's car |
| 144..223 | OBJ palettes 1..5: the five opponents |
| 224..239 | OBJ palette 6: HUD sprites and effects |
| 240..255 | OBJ palette 7: the pause menu's glass panel — the front end's panel colours, from the HOME palette at the race's enter (what was there is written back at its exit) |

### OBJ budget in the race

Sprites are **16 × 16 or 32 × 32 only** (OBSEL size pair 3): there is no 8 × 8
sprite, so every HUD piece sits in a 16 × 16 cell. The 512 OBJ tiles are:

| tiles | owner |
|---|---|
| first table, rows 0..11 | car slots 0..3 (8 × 6 tiles each) |
| first table, rows 12..15 | the HUD's **dynamic strip**, patched in VBlank: two start-light cells (4 × 4), the banner (12 × 2, sharing the second light cell), a corner arrow (2 × 2), the position badge (4 × 2). While the race is paused the first light cell holds the pause panel's glass block (fgt_pause.asm), restored as the menu closes |
| second table, rows 0..5 | car slots 4..5 |
| second table, rows 6..15 | fixed tiles, uploaded at scene enter: digits 0..9, the two minimap dots, the 64-tile effects sheet, the HUD sheet's last two rows (rev bar) |

`tools/fgt/pack.py` (`pack_race_obj`) lays the non-car tiles out and emits
their positions (`FGT_ROBJ_*`). OAM: 0..23 HUD, 24..27 effects, 28..63 cars,
64..87 the pause panel's glass (paused only; it ends above every car's line)
(effects in front: past 34 slivers a line the PPU drops the lowest-numbered
sprites, and that should be a puff of smoke, never a piece of a car).

### CGRAM budget in the menus

| words | owner |
|---|---|
| 0..15 | BG palette 0: the four 3-colour text sets (word 0 the backdrop) |
| 16..31 | BG palette 1: the BG2 panels (its 13..15 = the red text set) |
| 32..127 | BG palettes 2..7: the backdrop image |
| 128..143 | OBJ palette 0: the turntable's car |
| 144..175 | OBJ palettes 1..2: the class badges, and the same dimmed (a class a part does not fit) |
| 176..207 | OBJ palettes 3..4: the parts' pictures (`uipal.ICON`), and the same dimmed (a part the car cannot take) |

## 2. Cars (role: vehicle artist)

Eight original car models, built and animated in Blender, rendered to sprite
frames. In-engine the car you see most is your own, from behind and above; the
frames have to hold up there first.

| id | name | archetype |
|---|---|---|
| 0 | PICO 13 | compact front-drive hatchback — the starter |
| 1 | SPARRA RS | small light open roadster — two seats, its driver in view on the units' side (two frame sets) |
| 2 | HALCYON C | 2+2 sport coupe |
| 3 | BISON V8 | heavy muscle coupe |
| 4 | GLACIER X4 | all-wheel-drive rally saloon |
| 5 | MERIDIAN GT | mid-engine sports car |
| 6 | NOVALUX S | low wide supercar |
| 7 | AEGIR LM | closed-cockpit endurance prototype |

Each must read as its archetype from its silhouette alone at 30 px wide.

**The driver (open cars).** The SPARRA RS is the one car whose cockpit is
open, so its driver is modelled (`car_models.driver`). He is an original figure
in a stock-car racing firesuit look:
- a white full-face helmet (lamp white) with a smoked visor (glass) and a
  paint-coloured crest stripe;
- a one-piece suit in the car's own paint (ramp 1..5, so a paint swap dresses
  the driver too), with darker side panels and a dark band across the back;
- a black collar;
- arms in the suit, white gloves at ten-to-two on a black wheel.

He sits on the car's LEFT with mph and on its RIGHT with km/h (the owner's
call; design.md §2.2 "The SPARRA RS's driver"). The engine mirrors half the
angles, which carries him into the other seat, so the model has **two frame
sets** and the engine draws the one that puts him on the units' side:
- **set L** (`car1_t<t>.png`, `show/car1_show.png`,
  `showroom/frames/show_car1.png`): the driver in the car's left seat (x < 0);
- **set R** (`car1r_...`, `show_car1r.png`): the driver in its right seat
  (`render_car.py` / `render_show.py --seat R`).
- The other seat is empty: its back, cushion and headrest (trim) show; the
  roll hoops stand behind both.
- Every part of the figure is symmetric about the figure's own centre line,
  so the two renders are mirror images of each other. Set R's end-on views
  (a = 0, 32) are not rendered: they are set L's mirrored (`pixelate.py`
  pixelates set L first), and the converters check it. The SPARRA's own end-on
  views are not forced symmetric (its driver is in one seat).
- Only the roles every car has are used; the windscreen has its full glass
  ramp (6..8). Never use the spoke pair (10/11, swapped to turn the wheels) or
  the tail-lamp red (13, brightened under braking) on a figure.
- The helmet is the read at sprite scale: 12 px or more in tier 0 from astern
  to the flank (a solid 2 x 2 at least), and a pixel or two by tier 5. The
  gloves show from a three-quarter view round to the flank; from dead astern
  the shoulders hide them, as they would.

**View angles.** `a = 0..32`, yaw = `a * 5.625` degrees. `a = 0` is the car
seen from directly behind; increasing `a` turns the car's nose to the viewer's
RIGHT (so `a = 16` shows the car's left flank, nose pointing right; `a = 32`
is head-on). The engine draws the other half-circle by H-flipping, so **the
model and its lighting must be left-right symmetric** (light from above and
behind the camera, on the centre line).

**Size tiers.** Seven, each rendered from its own camera elevation — a distant
car is seen from a shallower angle:

| tier | box (px) | body width (px) | camera depression |
|---|---|---|---|
| 0 | 64 x 48 | 30 | 31.8 deg |
| 1 | 64 x 48 | 24 | 26.3 deg |
| 2 | 48 x 32 | 19 | 21.4 deg |
| 3 | 32 x 32 | 15 | 17.2 deg |
| 4 | 32 x 16 | 11 | 12.8 deg |
| 5 | 16 x 16 | 7.5 | 8.8 deg |
| 6 | 16 x 16 | 5 | 5.9 deg |

"Body width" is the car's on-screen width in the `a = 0` frame; every other
angle keeps the same scale (orthographic camera, fixed scale per tier), so the
car does not breathe as it turns. The car must fit its box at every angle.

**Anchor.** The ground point under the car's centre (midway between the four
wheels) is one fixed pixel per TIER, the same in all 33 frames of that tier;
the engine places that pixel on the projected ground position. As delivered
the anchors are (32,31) (32,35) (24,23) (16,25) (16,12) (8,12) (8,12) for
tiers 0..6 — `cars_convert.py` writes them to `fgt_car_meta.inc` and the
engine reads them from there (the first draft of this bible said
`(box_w / 2, box_h - 4)`; the renders' true ground point is what shipped).

**Palette.** Every frame of every model uses this fixed 16-entry role layout,
so one palette swap repaints a car:

| index | role |
|---|---|
| 0 | transparent |
| 1..5 | body paint ramp, darkest to lightest |
| 6..8 | glass ramp, dark to highlight |
| 9 | tyre / deep black |
| 10, 11 | wheel spokes A and B — the engine swaps these two each few frames to spin the wheels, so paint the wheel faces as alternating A/B wedges |
| 12 | lamp white / chrome |
| 13 | tail-lamp red (the engine brightens it under braking) |
| 14 | trim / grille / underbody grey |
| 15 | outline and the drop shadow |

(The SPARRA RS's two frame sets share this palette; see "The driver" above.)

A flat dark drop shadow (index 15) sits under the car, part of the frame.

**Animation, in Blender.** The turntable is an animation — yaw keyed over the
frame range, wheels keyed to roll — and the sprite frames are that animation
rendered. Also authored as animation: a 4-frame exhaust flame (16x16), a
4-frame tyre-smoke puff (16x16) and a 4-frame dust puff (16x16), in the
effects palette (section 5).

**Showroom turntable set.** The menus do NOT reuse the race frames: the
backdrops are drawn from a camera about 9 degrees above the floor (9.07 at
the turntable's centre, measured from `ui/scene_backdrops.py`'s camera), the
race tier 0 from 31.8. Per model, 33 frames `a = 0..32` in the race frames'
angle convention, rendered orthographically from that depression at ONE scale
(14.1 px per model unit), in a 64 x 48 box with a 2 px margin, the ground
point on the seam at x = 32, row 40; the car occupies rows 16..44 only, so
the engine stores 64 x 32. Wheels are held still (a turntable does not roll
them). `show_meta.json` states the box, anchor, view and the screen position
of the turntable's centre in each backdrop (`home` (70, 143), `shop`
(71, 147)); the engine uses the `home` point in both. The frames must stay
left of the list panel (x < 112) and above the detail panel (y < 168) at
every angle.

### Deliverables

- `art/fgt/cars/` — the Blender scripts that build each model and the rig,
  the renders, and a contact sheet per model (`sheet_car<m>.png`: all tiers x
  all 33 angles) plus `lineup.png` (all eight, tier 0, `a = 0, 8, 16, 24`).
- `art/fgt/cars/frames/car<m>_t<t>.png` — per model and tier, an indexed PNG
  strip: 33 frames side by side, each `box_w x box_h`, palette = the role
  layout above (index 0 transparent).
- `art/fgt/cars/showroom/frames/show_car<m>.png` — indexed, 2112 x 48: the
  turntable set; `show_meta.json`; `tools/fgt/show_convert.py` →
  `fgt_show<m>.bin` (33 frames x 48 tiles) and `fgt_show_meta.inc`, refusing
  a strip rendered from another camera, off its anchor, or in its margin.
- `art/fgt/cars/paints.json` — the default body ramp per model (5 RGB888
  colours) plus eight alternative paint ramps the opponents and the paint shop
  use, and the shared non-body colours (indices 6..15).
- `tools/fgt/cars_convert.py` — PNG strips to `build/assets/fgt/` blobs:
  `fgt_car<m>_t<t>.bin` = 33 frames, each `(box_w/8) * (box_h/8)` 4bpp tiles
  in row-major order (tile row 0 left to right, then row 1, ...);
  `fgt_car<m>_show.bin` (160 tiles, row-major); `fgt_car_paints.bin`.
  Deterministic; fails loudly on a pixel outside the palette or a frame that
  touches no pixel.

## 3. Tracks (role: track artist)

Eleven circuits. Each is a 4096 x 4096 texel torus world: design the loop, model
it in Blender (road mesh swept along the centre line, kerbs, run-off, terrain,
painted-on scenery), render it top-down orthographic, and quantise the render
to the Mode 7 format. The same centre line emits the driving data.

| id | name | theme | character |
|---|---|---|---|
| 0 | SUNSET BAY | coast road, palms, evening sea | fast, flowing, forgiving — the first race |
| 1 | PINE RIDGE | alpine forest | medium speed, linked esses, one hairpin |
| 2 | NEON HARBOR | night city docks | 90-degree street corners between walls; (int9) the Warehouse split: the top straight forks round a walled warehouse block, two mirror-image branches |
| 3 | RED MESA | desert canyon | long sweepers, sand run-off, one tight chicane |
| 4 | SAKURA RING | blossom park speedway | very fast: two long arcs, a bus-stop and (int8) the Lantern Step, its walled two-step chicane with a short straight |
| 5 | GRAND CIRCUIT | purpose-built grand prix track | technical: hairpins, chicane, gravel traps |

Rules of the road:

- The driving line is ONE closed loop, 9,000 to 14,000 texels long, driven
  CLOCKWISE or counter-clockwise — your choice per track, declared in the meta.
- Road width 48 texels nominal (40 minimum, 64 on the start straight). Kerbs
  6 texels wide on the inside of corners. Minimum centre-line radius 56 texels.
- A start/finish straight of at least 600 texels, with a painted start line
  and a 2 x 3 staggered grid.
- Any two pieces of road that are not consecutive stay at least 160 texels
  apart (the view reaches 390 texels; near-misses read as a wrong turn).
- The world wraps, so the outer 200 texels must tile against the opposite
  edge (sea, forest, sand — whatever the theme's ground is).
- No height: hills, bridges and tunnels are paint.

**The tileset** is 256 Mode 7 tiles and 80 colours (CGRAM 48..127 — tile
pixels hold those absolute indices). The world is 262,144 tiles drawn from
256, so the render must be quantised: flat-shaded, limited-palette source art
quantises cleanly; noisy or dithered art does not. Edges matter most — the
road edge is 4 screen pixels per texel at the bottom of the frame.

**Surfaces.** One byte per tile id:

| value | surface | effect |
|---|---|---|
| 0 | road | full grip |
| 1 | kerb | full grip, rumble |
| 2 | grass | low grip, heavy drag |
| 3 | sand / gravel | very heavy drag |
| 4 | wall / barrier | solid |
| 5 | start line | road |
| 6 | pit (GRAND CIRCUIT's pit apron) | road. Not run-off: NEON HARBOR's pavement, the painted strip between its road edge and its walls, was surface 6 until int11 and is surface 4 (wall) since — the owner's rule: no run-off line may beat the best clean line; as grass it still paid |
| 7 | dirt (int9) | the circuit, not run-off: its own grip table (lower, and each GRIP level worth more), 3/4 of the pull, 13/16 of the brakes, a 10° held drift; no cap, no drag; dust and the gravel rumble |
| 8 | water (new tracks: GREYWALL DAM) | road to every car's physics; the PLAYER's centre on it starts the fish-out — a splash, a fade, the car back at its last waypoint at rest, held to tick 120 (3.2 to 3.8 s against a clean pass). A rival's way round is refused where the floor across from it is water. Never merged with another surface in a tile. (Phase 3a) Two of the water's colours must be materials NAMED `water_hi1` and `water_hi2`, neighbours in the palette: they swap every 16 race ticks (the shimmer; the converter refuses them apart). Corners with water beside the road get a margin in the advised speed (no fish-out on the line); none after the flag |
| 9 | cone (new tracks: RUNWAY 27) | road to every car's physics; a point of the player's car on a cone's cell knocks it down — the cell is redrawn as the layout's plain tile, the car loses three sixteenths of its speed (phase 3a; the apex of every corner is two rows of cones deep). A cone tile is the cone on the plain-slab texture and nothing else |
| 10 | beside a cone (the converter's own mark, never drawn) | road; a copy of the tile of each road cell that touches a cone (`tracks_convert.py mark_cone_near`): the cheap gate that tells the knock test a cone is near |

A layout's ROAD can also be cobble or ice (new tracks: SEVEN ARCHES, ICE
MIRROR). That is not a surface code: it is the layout's physics profile
(`track_defs` `physics`; design.md §3.5), applied to the whole lap — surface
0 there has the profile's grip, pull, brakes and slide. Snow shoulders are
surface 3 (sand) painted white; snowbanks, hedges and parapets surface 4.
A profile's layout paints no dirt (surface 7).

Dirt is a stretch of the lap, not a verge: RED MESA's dry wash (the braking
zone into the Narrows, the chicane, the straight after it and the Dry Wash
bend: `track_defs.py` `dirt`) is packed earth from edge to edge, with a dark
berm where tarmac has its white line; the Narrows keeps its kerbs and (int10)
its chevrons, painted in a paint of surface dirt (`chevron_d`) so no tile of
the wash reads as tarmac. int10 darkened and greyed the earth (`dirt`
#6c5044, berm #34241c) so the wash reads against the pan at a distance in
Mode 7. The rivals' lines are baked with the dirt's grip and pace it by their
own tyres (`lines_bake.py`, `fgt_lines.asm` fgtl_pace).

A tile takes the surface of the majority of its pixels; the quantiser must not
merge tiles of different surfaces into one id.

### Deliverables (per track `t`)

- `art/fgt/tracks/` — the track definitions (control points as data), the
  Blender scene builder, the top-down render (`track<t>_top.png`, 4096 x 4096),
  a 512 x 512 overview, and at least six `preview.py` screenshots from
  different points on the lap.
- `tools/fgt/tracks_convert.py` — render + definition to `build/assets/fgt/`:
  - `fgt_track<t>_map.bin` — 262,144 B, 512 x 512 tile ids, row-major.
  - `fgt_track<t>_tiles.bin` — 16,384 B.
  - `fgt_track<t>_pal.bin` — 160 B, the 80 floor colours.
  - `fgt_track<t>_flags.bin` — 256 B, the surface table.
  - `fgt_track<t>_path.bin` — the racing line: `N` records of 8 B, one every
    48 texels along the loop from the start line: `x` u16, `y` u16, `heading`
    u8 (0..255 = full turn, clockwise from north), `speed` u8 (the advised
    speed for this point, 0..255 = 0..8 texels/frame — derive it from the
    curvature ahead), `half_width` u8 (texels of road either side), `flags`
    u8 (bit 0: braking zone). `N` is at most 320.
  - `fgt_track<t>_meta.inc` — ca65 equates: `FGT_TRACK<t>_PATH_N`, the six
    grid slots (`_GRID<i>_X`, `_Y`, `_HEADING`), `_LAPS` (default laps),
    `_LENGTH` (texels).
  - `fgt_track<t>_mini.bin` — a 64 x 64 2bpp minimap of the road outline (64
    tiles, row-major), drawn from the same centre line.

## 4. Horizons and skies (role: background artist)

One set per track theme. The sky band is 96 lines of Mode 1: BG2 carries a
512-pixel-wide panorama that scrolls with the camera heading (the picture
passes twice per full turn, so it must tile seamlessly at 512), and a
per-scanline colour gradient is added to the backdrop behind it.

- **The panorama** is modelled in Blender — terrain, skyline, trees, sea —
  and rendered as a 512 x 72 strip (lines 24..95; the top 24 lines are the HUD
  strip and stay empty). Pixels are transparent wherever the sky shows. The
  top three tile rows (lines 24..47) are the far layer — clouds, a sun or
  moon, distant peaks — and scroll at half speed; the bottom six rows (lines
  48..95) are the near layer. Nothing may cross the row boundary at line 48.
- Budget: at most 224 unique 4bpp tiles (tile 0 is the empty tile) and two
  16-colour palettes (colour 0 of each transparent). H/V flips count as the
  same tile.
- **The gradient**: 224 scanlines of R, G, B (each 0..31), added by the PPU's
  fixed-colour maths to the backdrop in the sky and to the floor below it.
  Lines 0..95 paint the sky (deep above, glowing at the horizon); lines
  96..223 are distance haze over the floor — strongest at line 96, zero by
  about line 136 — which is what hides the floor's far clip. The gradient
  only ADDS light, so the backdrop base colour is the sky's darkest tone.
- The panorama's bottom edge must meet the haze: the lowest rows are the far
  ground's own colour so the seam at line 96 disappears.

### Deliverables (per theme `t`)

- `art/fgt/sky/` — Blender scripts, renders, and a `preview.py` screenshot per
  theme over that theme's track (or a flat test floor).
- `art/fgt/sky/sky<t>.png` — the 512 x 96 RGBA panorama.
- `art/fgt/sky/grad<t>.json` — backdrop base colour and gradient key stops.
- `tools/fgt/sky_convert.py` — to `build/assets/fgt/`: `fgt_sky<t>_chr.bin`
  (224 tiles max, 32 B each), `fgt_sky<t>_map.bin` (64 x 12 tilemap words,
  rows = lines 0..95, palette bits already set to BG palettes 1 and 2),
  `fgt_sky<t>_pal.bin` (64 B), `fgt_sky<t>_grad.bin` (224 x 3 B),
  `fgt_sky<t>_backdrop.bin` (2 B).

## 5. Menus, HUD and type (role: interface artist)

The front end is where the career lives: title, home, dealer, garage, tune
shop, event select, results. All Mode 1: BG1 4bpp artwork, BG2 4bpp panels,
BG3 2bpp text, sprites for cursors, icons and the showroom car.

- **Title screen**: a 256 x 224 key art image — a Blender render of the hero
  car on a circuit at dusk with the SUPERFORGE GT logo — as 4bpp tiles with
  eight 16-colour palettes chosen per tile. At most 896 unique tiles.
- **Backdrops**: three 256 x 224 4bpp images — `home` (a garage interior),
  `shop` (a workshop with a lift), `event` (a paddock / grandstand) — dark and
  low-contrast enough for white text to read over them. Same format.
- **Type**: an original 8 x 8 2bpp font, ASCII 32..127 (96 glyphs), upright,
  wide, legible at 1x; plus 16 x 16 digits 0..9 and `/ : ' " . k m h` for the
  HUD, 4bpp sprites.
- **Panels**: a 4bpp 9-slice frame tileset for menu boxes (two styles), a
  selection bar, stat-bar segments (empty / filled / gain / loss; and the
  ceiling: a gold tick after the capped segment, closed segments past it), and a
  scroll arrow.
- **Icons** (16 x 16 4bpp sprites): the eleven part categories — engine,
  turbo, exhaust, gearbox, tyres, suspension, brakes, weight, aero, paint,
  tune — plus credits, trophy gold / silver / bronze, lock, tick, cursor.
- **Tuning** (tuning phase 1, `art/fgt/ui/gen_tuning.py`, pixel art drawn
  in code): the four **class badges** C B A S — a chrome italic racing
  letter (an original bold face, sheared a quarter, sky / horizon / ground
  chrome, outlined, drop-shadowed) on a slanted plate with a chrome rim in
  the class's colour (green, blue, red, gold) — 32 x 32, and 16 x 16 for
  the tune shop's "fits" row (`uipal.BADGE`); and a 32 x 32 **picture of
  each of the twenty parts**, what the component looks like, in the
  category icons' palette. The converter adds a dimmed copy of each palette
  (luminance at about 40 %, tinted to the panels' blue).
- **HUD sprites** (OBJ palette 6): start lights (32 x 32, four states), a
  position badge (1st..6th, 32 x 16), `LAP`, `FINAL LAP`, `FINISH`,
  `WRONG WAY` banners, a corner-warning arrow (left / right, three
  severities), minimap car dots (player, rival), a rev-bar segment set.
- **Effects** (OBJ palette 6, 16 x 16, 4 frames each): tyre smoke, dust,
  sparks, exhaust flame. (Shared with the vehicle artist — whoever lands
  first; identical format.)

### Deliverables

- `art/fgt/ui/` — sources (Blender scripts for the rendered pieces, the font
  and icon sheets as PNG), contact sheets, and mock-ups of the title and one
  menu page composited at 256 x 224.
- `tools/fgt/ui_convert.py` — to `build/assets/fgt/`: per image
  `fgt_ui_<name>_chr.bin`, `_map.bin` (32 x 28 words), `_pal.bin` (256 B);
  `fgt_font.bin` (96 x 16 B); `fgt_hud_obj.bin` + `fgt_hud_obj.inc` (tile
  indices per named sprite); `fgt_ui_panels.bin`; `fgt_ui_pal.bin`.

## 6. Music and sound (role: composer / sound designer)

Terrific Audio Driver (TAD), vendored at commit `822164b`. One TAD project
holds every instrument, song and sound effect; all samples are synthesised by
a committed script — no sampled or ripped material.

- **Songs**: a title theme; a front-end theme (laid-back, harmonically rich —
  the garage is where the player spends their time); six race themes with
  different energy, one a circuit (the first build had four, shared by
  circuit number; the owner asked for each track's own); a win sting and a
  lose sting; a results tally loop. Original compositions.
- **Sound effects**: an engine note as a ladder of 24 pitch steps
  (`engine_00`..`engine_23`, each a short loopable drone the game retriggers
  as revs change), tyre squeal, off-road rumble, kerb rumble, gear shift,
  wall hit, car contact, countdown beep, go tone, lap chime, final-lap
  fanfare, menu move / select / back / deny, purchase, credits tick.
- The audio CPU has 64 KiB for the driver, every sample, the largest song and
  the echo buffer; `tad-compiler` refuses a project that does not fit.

### Deliverables

- `assets/fgt_audio/` — the `.terrificaudio` project, `mml/`, `samples/`
  (generated), `sound-effects.txt`, and `export/` (`tad_audio_data.asm`,
  `.bin`, `tad_audio_enums.inc`) built with the pinned compiler.
- `tools/fgt/gen_audio_samples.py` — the deterministic sample synthesiser.
- WAV renders of every song for review, and a short note on what each song is
  doing musically and which lessons from the project's audio research shaped it.
