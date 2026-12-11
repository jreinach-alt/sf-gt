"""scene_title.py — SUPERFORGE GT title key art: the hero car on the circuit
at dusk.

    blender -b --factory-startup -P scene_title.py -- out.png [w h samples]

writes out.png and, beside it, out_carmask.png (the car's matte; compose.py).

The car stands on the start straight, lamps on, seen low from its front-left;
across the track are the kerb, the barrier and a low grandstand, and beyond
the grandstand's end the sun is going down behind the hills. The top third is
kept as open sky for the logo and the bottom third as open tarmac for the
PRESS START line — both are composited later (art/fgt/ui/compose.py).
"""
from __future__ import annotations

import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bl_common as B   # noqa: E402
import ui_car           # noqa: E402

out, W, H, SAMPLES = B.args()
scene = B.reset()
B.setup_render(scene, W, H, SAMPLES, look="AgX - Punchy", exposure=0.35)
rnd = random.Random(11)

# ---- sky
SUN_AZ = math.radians(-73.5)
SUN_DIR = (math.cos(SUN_AZ), math.sin(SUN_AZ), 0.040)
B.world_dusk(scene, [
    (0.000, (1.00, 0.30, 0.035)),
    (0.030, (0.90, 0.16, 0.06)),
    (0.085, (0.50, 0.045, 0.17)),
    (0.180, (0.15, 0.022, 0.20)),
    (0.340, (0.030, 0.012, 0.10)),
    (1.000, (0.004, 0.004, 0.03)),
], SUN_DIR, glow_rgb=(1.0, 0.42, 0.08), glow_power=260.0, glow_strength=3.0, strength=1.0,
    band_rgb=(1.0, 0.30, 0.16), band_strength=0.6, lobes=[((1.0, 0.25, 0.05), 14.0, 0.45)])
m_sun = B.emission("sunball", (1.0, 0.62, 0.22), 30.0)
B.ball("sunball", (SUN_DIR[0] * 900, SUN_DIR[1] * 900, 36.0), (32, 32, 32), m_sun)
B.sun(scene, (SUN_DIR[0], SUN_DIR[1], 0.16), (1.0, 0.50, 0.22), 5.0, angle_deg=3.0)

# ---- ground
m_road = B.mat("road", (0.020, 0.020, 0.024), rough=0.30, spec=0.6)
m_grass = B.mat("grass", (0.012, 0.035, 0.022), rough=0.9)
m_line = B.mat("line", (0.75, 0.75, 0.72), rough=0.5)
m_kerb = B.checker_mat("kerb", (0.70, 0.03, 0.03), (0.80, 0.80, 0.78), 1.0, rough=0.5)
m_armco = B.mat("armco", (0.35, 0.36, 0.40), rough=0.35, metal=0.8)
m_dark = B.mat("dark", (0.010, 0.008, 0.016), rough=0.9)
m_stand = B.mat("stand", (0.030, 0.028, 0.045), rough=0.8)
m_roof = B.mat("roof", (0.10, 0.10, 0.13), rough=0.5, metal=0.5)
m_hill = B.mat("hill", (0.012, 0.006, 0.020), rough=1.0)
m_glow = B.emission("glow", (1.0, 0.70, 0.40), 2.2)
m_led = B.emission("led", (0.95, 0.97, 1.0), 25.0)

B.plane("grass", (0, -200, -0.03), (2000, 2000), m_grass)
B.straight_strip("road", -7.5, 7.0, -900, 120, 0.0, m_road)
B.straight_strip("edge_far", 6.55, 6.75, -900, 120, 0.004, m_line)
B.straight_strip("edge_near", -7.25, -7.05, -900, 120, 0.004, m_line)
B.straight_strip("kerb_far", 7.0, 8.3, -900, 120, 0.02, m_kerb, uv_len=2.2)
# grid slot markings on the start straight
for i in range(1, 8):
    y = 3.4 - i * 8.0
    x = -2.6 if i % 2 == 0 else 2.6
    B.straight_strip(f"slot{i}", x - 1.3, x + 1.3, y - 0.12, y + 0.12, 0.004, m_line)
    B.straight_strip(f"slotl{i}", x - 1.3, x - 1.1, y - 2.2, y, 0.004, m_line)
    B.straight_strip(f"slotr{i}", x + 1.1, x + 1.3, y - 2.2, y, 0.004, m_line)

# ---- across the track: barrier, fence posts, grandstand
B.box("armco", (10.6, -390, 0.62), (0.12, 1020, 0.34), m_armco)
B.box("armco2", (10.6, -390, 0.24), (0.12, 1020, 0.26), m_armco)
for i in range(60):
    B.box(f"post{i}", (10.75, 40 - i * 4.0, 0.42), (0.10, 0.10, 0.84), m_dark)
SX0, SX1, SY0, SY1 = 27.0, 39.0, -52.0, 70.0           # the grandstand footprint
for t in range(4):                                      # raked tiers
    B.box(f"tier{t}", (SX0 + 1.2 + t * 2.2, (SY0 + SY1) / 2, 0.7 + t * 0.75),
          (2.3, SY1 - SY0, 1.4 + t * 1.5), m_stand)
B.box("standroof", (SX0 + 4.0, (SY0 + SY1) / 2, 5.3), (11.0, SY1 - SY0 + 2, 0.22), m_roof,
      rot=(0, math.radians(-5), 0))
B.box("standglow", (SX0 + 3.5, (SY0 + SY1) / 2, 5.05), (7.0, SY1 - SY0 - 2, 0.05), m_glow)
for i in range(14):
    y = SY0 + 2 + i * (SY1 - SY0 - 4) / 13
    B.box(f"col{i}", (SX0 - 0.3, y, 2.6), (0.22, 0.22, 5.2), m_dark)
# the crowd: a scatter of small pale and coloured specks on the tiers
crowd_cols = [(0.6, 0.55, 0.5), (0.7, 0.2, 0.15), (0.2, 0.3, 0.6), (0.7, 0.65, 0.3), (0.5, 0.5, 0.55)]
crowd = [B.mat(f"crowd{i}", c, rough=0.9) for i, c in enumerate(crowd_cols)]
for i in range(260):
    t = rnd.randrange(4)
    y = rnd.uniform(SY0 + 1, SY1 - 1)
    B.box(f"fan{i}", (SX0 + 0.3 + t * 2.2 + rnd.uniform(0, 1.4), y, 1.55 + t * 1.5),
          (0.4, 0.45, 0.5), crowd[rnd.randrange(5)])
# banners along the barrier (blank colour blocks — no lettering, no brands)
ban_cols = [(0.75, 0.75, 0.75), (0.65, 0.05, 0.05), (0.05, 0.20, 0.60), (0.80, 0.55, 0.05)]
for i in range(30):
    c = ban_cols[i % 4]
    B.box(f"banner{i}", (10.5, 44 - i * 6.2, 1.25), (0.05, 5.8, 0.85), B.mat(f"ban{i}", c, rough=0.6))
# floodlight masts beyond the stand's far end
for i, (x, y) in enumerate([(24.0, -110.0), (26.0, -190.0), (30.0, -300.0)]):
    B.cyl(f"mast{i}", (x, y, 9.0), 0.25, 18.0, m_dark, verts=10)
    B.box(f"masthead{i}", (x, y, 18.2), (0.5, 3.6, 1.4), m_dark)
    B.box(f"mastlamp{i}", (x - 0.28, y, 18.2), (0.05, 3.2, 1.1), m_led)

# ---- far away: tree line and hills, pure silhouettes
for i in range(150):
    x = rnd.uniform(46, 110)
    y = rnd.uniform(-620, -20)
    hgt = rnd.uniform(9, 17)
    B.cone(f"tree{i}", (x, y, hgt / 2 + 1.0), rnd.uniform(2.4, 3.8), hgt, m_hill, verts=7)
for i, (az, dist, rad, hgt) in enumerate([(-84, 700, 260, 38), (-71, 780, 300, 30), (-58, 620, 240, 46),
                                          (-44, 700, 320, 40), (-30, 560, 220, 52), (-98, 640, 240, 34),
                                          (-12, 620, 280, 44)]):
    a = math.radians(az)
    B.ball(f"hill{i}", (math.cos(a) * dist, math.sin(a) * dist, -6.0), (rad, rad, hgt), m_hill)

# ---- the car and its light
car = ui_car.build(scene, paint=(0.60, 0.015, 0.02))
for side in (1, -1):
    B.spot(scene, f"beam{side}", (side * 0.6, 2.2, 0.55), (side * 0.9, 14.0, 0.0), (0.85, 0.92, 1.0),
           1500.0, cone_deg=62.0, blend=0.6)
B.area(scene, "fill", (-7.0, 7.5, 4.5), (0.0, 0.8, 0.5), (0.42, 0.50, 1.0), 900.0, size=7.0)
B.area(scene, "kick", (-5.5, -3.5, 1.6), (0.0, -0.4, 0.6), (0.9, 0.35, 0.55), 260.0, size=3.0)
# a warm key on the bonnet ALONE (Cycles light linking: it reaches the body
# shell and nothing else, so the wheels — the rim the intro's emblem lands on —
# and the rest of the picture are lit exactly as before). Without it the nose
# faced away from the sun and read as near-black red with no value structure.
nosekey = B.area(scene, "nosekey", (-2.6, 6.4, 3.4), (0.0, 1.55, 0.55), (1.0, 0.80, 0.66), 380.0, size=2.4)
lit = bpy.data.collections.new("nosekey_lit")
lit.objects.link(bpy.data.objects["body"])
nosekey.light_linking.receiver_collection = lit
# (nt6u) the owner: "we made the front rim super bright and shiny but the back
# rim is darker. Can we synch those up and make the back match the front?" The
# front rim's shine is the dusk it mirrors toward the camera; the rear rim,
# seen far more obliquely, mirrors dark ground and its dark well. A soft pink
# key at the rear rim's mirror direction (camera ray reflected in the rim's
# face), linked to that rim's metal parts ALONE (the visible rear-left wheel,
# ui_car's wheel 3), brings it to the front rim's level and tint: measured on
# the render through rim mattes, front lum mean 175 (rgb 195/163/179), rear
# 57 before, 176 (187/169/181) with it. Nothing else receives it.
# The checked-in renders/title_render.png takes this render's pixels only
# round the rear wheel (a re-render is not bit-identical elsewhere), and
# src/title.png only its 14 tiles there, each re-mapped to the best of the
# picture's existing 8 palettes: no palette entry moved, the rest of the
# title byte-identical. (compose.py title on this render re-quantises the
# whole picture: its palettes all shift a little.)
rearkey = B.area(scene, "rearkey", (-2.04, -4.09, 0.5), (-0.96, -1.30, 0.345), (1.0, 0.6, 0.78), 70.0, size=2.5)
rim_lit = bpy.data.collections.new("rearkey_lit")
for n in ["rimlip3", "disc3", "hub3"] + [f"spoke3_{k}" for k in range(5)]:
    rim_lit.objects.link(bpy.data.objects[n])
rearkey.light_linking.receiver_collection = rim_lit

# ---- camera: low, off the front-left corner
B.camera(scene, (-3.55, 5.35, 0.60), (0.35, 0.05, 0.50), lens=41.0, shift_y=0.035)
B.render(scene, out)

# ---- the car's matte, beside the render (<out>_carmask.png): 256x224, grey,
# white where the car covers the pixel — the car alone, every surface a plain
# white emitter, on black. compose.py thresholds it to keep the ordered dither
# off the car's nose, and only there (a composite set smears 1-px dither).
car_parts = {car} | set(car.children_recursive)
m_matte = B.emission("matte", (1.0, 1.0, 1.0), 1.0)
for o in scene.objects:
    if o.type != "MESH":
        continue
    if o in car_parts:
        for slot in o.material_slots:
            slot.material = m_matte
    else:
        o.hide_render = True
scene.world = None
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0
scene.render.resolution_percentage = 25
scene.render.image_settings.color_mode = "BW"
scene.cycles.samples = 16
scene.cycles.use_denoising = False
B.render(scene, out[:-4] + "_carmask.png")
