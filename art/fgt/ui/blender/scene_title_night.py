"""scene_title_night.py - SUPERFORGE GT title key art through an evening.

    blender -b --factory-startup -P scene_title_night.py -- OUTDIR W H SAMPLES JOB...

JOB is one of
    fg:<time>        the picture without its sky (RGBA): car, road, line, hills
    sky:<time>       the sky alone, no sun or moon disc
    train:<time>:<first>:<last>   the train's frames (RGBA, only its visible pixels)
    matte            the car's matte
<time>: sunset dusk night dawn. The geometry, camera and car are
scene_title.py's; the grandstand is an elevated high-speed line.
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
JOBS = sys.argv[sys.argv.index("--") + 5:]
os.makedirs(out, exist_ok=True)
scene = B.reset()
B.setup_render(scene, W, H, SAMPLES, look="AgX - Punchy", exposure=0.35)
rnd = random.Random(11)

# ---- sky
SUN_AZ = math.radians(-73.5)
SUN_DIR = (math.cos(SUN_AZ), math.sin(SUN_AZ), 0.040)
MOON_AZ = math.radians(-34.0)
MOON_DIR = (math.cos(MOON_AZ), math.sin(MOON_AZ), 0.16)
SKIES = {
    "sunset": dict(stops=[(0.000, (1.00, 0.30, 0.035)), (0.030, (0.90, 0.16, 0.06)), (0.085, (0.50, 0.045, 0.17)),
                          (0.180, (0.15, 0.022, 0.20)), (0.340, (0.030, 0.012, 0.10)), (1.000, (0.004, 0.004, 0.03))],
                   glow=((1.0, 0.42, 0.08), 260.0, 3.0), band=((1.0, 0.30, 0.16), 0.6),
                   lobes=[((1.0, 0.25, 0.05), 14.0, 0.45)], dir=SUN_DIR, exposure=0.35),
    "dusk": dict(stops=[(0.000, (0.62, 0.13, 0.05)), (0.030, (0.40, 0.06, 0.09)), (0.085, (0.13, 0.03, 0.15)),
                        (0.180, (0.035, 0.018, 0.13)), (0.340, (0.010, 0.010, 0.075)), (1.000, (0.002, 0.003, 0.025))],
                 glow=((0.9, 0.22, 0.05), 60.0, 0.35), band=((0.35, 0.05, 0.12), 0.55),
                 lobes=[((0.8, 0.12, 0.04), 10.0, 0.22)], dir=SUN_DIR, exposure=0.35),
    "night": dict(stops=[(0.000, (0.020, 0.040, 0.110)), (0.030, (0.014, 0.030, 0.095)), (0.085, (0.009, 0.020, 0.075)),
                         (0.180, (0.005, 0.012, 0.052)), (0.340, (0.003, 0.007, 0.034)), (1.000, (0.001, 0.002, 0.012))],
                  glow=((0.10, 0.17, 0.34), 40.0, 0.35), band=((0.022, 0.040, 0.105), 0.7),
                  lobes=[((0.05, 0.10, 0.22), 9.0, 0.25)], dir=MOON_DIR, exposure=0.35),
    "dawn": dict(stops=[(0.000, (0.95, 0.40, 0.20)), (0.030, (0.72, 0.24, 0.24)), (0.085, (0.32, 0.13, 0.32)),
                        (0.180, (0.10, 0.085, 0.32)), (0.340, (0.035, 0.050, 0.22)), (1.000, (0.008, 0.014, 0.08))],
                 glow=((1.0, 0.45, 0.16), 90.0, 0.8), band=((0.85, 0.34, 0.32), 0.6),
                 lobes=[((0.9, 0.28, 0.12), 12.0, 0.35)], dir=SUN_DIR, exposure=0.35),
}
m_sun = B.emission("sunball", (1.0, 0.62, 0.22), 30.0)
sunball = B.ball("sunball", (SUN_DIR[0] * 900, SUN_DIR[1] * 900, 36.0), (32, 32, 32), m_sun)
sunball.visible_camera = False
key_sun = B.sun(scene, (SUN_DIR[0], SUN_DIR[1], 0.16), (1.0, 0.50, 0.22), 5.0, angle_deg=3.0)
key_moon = B.sun(scene, (MOON_DIR[0], MOON_DIR[1], 0.42), (0.52, 0.68, 1.0), 0.0, angle_deg=2.0)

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
m_conc = B.mat("conc", (0.16, 0.15, 0.19), rough=0.8)
m_strip = B.emission("strip", (1.0, 0.70, 0.40), 2.6)
RX, RZ = 30.5, 5.0                                      # the line: its middle, the deck's top
B.box("deck", (RX, -390, RZ - 0.45), (9.0, 1020, 0.9), m_conc)
B.box("parapet", (RX - 4.5, -390, RZ + 0.25), (0.25, 1020, 1.3), m_conc)
B.box("strip", (RX - 4.66, -390, RZ - 0.10), (0.06, 1020, 0.42), m_strip)
for i in range(40):
    y = 60 - i * 14.0
    B.box(f"pier{i}", (RX, y, 2.0), (5.0, 1.9, 4.2), m_conc)
for i in range(24):
    y = 40 - i * 22.0
    B.box(f"mast_{i}", (RX + 4.0, y, RZ + 3.3), (0.22, 0.22, 6.6), m_dark)
    B.box(f"arm_{i}", (RX + 2.0, y, RZ + 6.0), (4.4, 0.14, 0.14), m_dark)

for i in range(260):                                    # (the old crowd's draws: the trees stay where they were)
    rnd.randrange(4); rnd.uniform(0, 1); rnd.uniform(0, 1.4); rnd.randrange(5)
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
fill = B.area(scene, "fill", (-7.0, 7.5, 4.5), (0.0, 0.8, 0.5), (0.42, 0.50, 1.0), 900.0, size=7.0)
kick = B.area(scene, "kick", (-5.5, -3.5, 1.6), (0.0, -0.4, 0.6), (0.9, 0.35, 0.55), 260.0, size=3.0)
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

# ---- the train: one long body per end, both ends a nose, so its film run
# backwards is the same train going the other way
CARL, NCARS, TW, TH = 25.0, 6, 3.3, 3.7
def train(t):
    TR_EMIT = {"sunset": ((1.0, 0.80, 0.76), 0.42), "dusk": ((0.72, 0.72, 1.0), 0.28),
               "night": ((0.55, 0.70, 1.0), 0.16), "dawn": ((0.95, 0.85, 0.95), 0.42)}[t]
    m_white = B.mat("tr_white", (0.86, 0.90, 0.95), rough=0.35, coat=0.3, emit=TR_EMIT[0], emit_strength=TR_EMIT[1])
    m_blue = B.mat("tr_blue", (0.015, 0.06, 0.42), rough=0.3, emit=(0.01, 0.08, 0.60), emit_strength=TR_EMIT[1])
    m_glass = B.emission("tr_glass", (1.0, 0.80, 0.50), 2.4)
    m_black = B.mat("tr_black", (0.01, 0.01, 0.015), rough=0.2)
    m_head = B.emission("tr_head", (1.0, 0.95, 0.85), 40.0)
    m_tail = B.emission("tr_tail", (1.0, 0.04, 0.02), 14.0)
    root = bpy.data.objects.new("train", None); scene.collection.objects.link(root)
    L = CARL * NCARS
    nose = 11.0
    def ring(y, w, h, z0):
        pts = []
        for k in range(16):
            a = 2 * math.pi * k / 16
            c, sn = math.cos(a), math.sin(a)
            e = 0.45
            pts.append((w / 2 * math.copysign(abs(c) ** e, c), y, z0 + h / 2 + h / 2 * math.copysign(abs(sn) ** e, sn)))
        return pts
    sec = []
    for k in range(9):                                    # the front nose: long and low
        t = k / 8.0
        sec.append((-nose * (1 - t), 0.9 + (TW - 0.9) * t ** 0.55, 0.75 + (TH - 0.75) * (t ** 1.25), 0.35))
    rings = [ring(y, w, h, z) for (y, w, h, z) in sec]
    rings += [ring(L - 2 * nose + (-y), w, h, z) for (y, w, h, z) in reversed(sec)]
    verts = [v for r in rings for v in r]; faces = []
    for r in range(len(rings) - 1):
        for k in range(16):
            faces.append((r * 16 + k, r * 16 + (k + 1) % 16, (r + 1) * 16 + (k + 1) % 16, (r + 1) * 16 + k))
    faces.append(tuple(range(16))); faces.append(tuple((len(rings) - 1) * 16 + k for k in range(16)))
    B.mesh_obj("tr_body", verts, faces, m_white, smooth=True, parent=root)
    LB = L - 2 * nose
    x = -TW / 2 - 0.03
    B.box("tr_stripe", (x, LB / 2, 1.45), (0.06, LB, 0.42), m_blue, parent=root)
    n = 0
    for c in range(NCARS):                                # every car the same: the film repeats a car length at a time
        y0 = c * CARL - nose                              # this car's front in the body's own run
        if c:
            B.box(f"tr_gap{c}", (x, y0, 2.05), (0.07, 0.40, 3.1), m_black, parent=root)
        for k in range(10):
            y = y0 + 3.5 + k * 2.0
            if 3.0 < y < LB - 3.0:
                B.box(f"tr_w{n}", (x, y, 2.35), (0.07, 1.35, 0.72), m_glass, parent=root); n += 1
    for end, sg, m_l in ((0.0, 1, m_head), (LB, -1, m_tail)):
        B.box(f"tr_cab{end}", (0, end - sg * 2.9, 2.62), (2.9, 2.6, 0.75), m_black, rot=(sg * math.radians(17), 0, 0), parent=root)
        for sx in (-1, 1):
            B.ball(f"tr_l{end}{sx}", (sx * 1.05, end - sg * 6.0, 1.55), (0.45, 1.0, 0.34), m_l, parent=root)
    root.location = (RX - 1.6, 0, RZ + 0.2)
    return root, LB, nose

def set_time(t):
    k = SKIES[t]
    if scene.world is not None:
        bpy.data.worlds.remove(scene.world)
    B.world_dusk(scene, k["stops"], k["dir"], glow_rgb=k["glow"][0], glow_power=k["glow"][1], glow_strength=k["glow"][2],
                 strength=1.0, band_rgb=k["band"][0], band_strength=k["band"][1], lobes=k["lobes"])
    scene.view_settings.exposure = k["exposure"]
    key_sun.data.energy = {"sunset": 5.0, "dusk": 0.35, "night": 0.0, "dawn": 1.6}[t]
    key_moon.data.energy = {"sunset": 0.0, "dusk": 0.0, "night": 0.45, "dawn": 0.0}[t]
    sunball.hide_render = t != "sunset"
    fill.data.energy = {"sunset": 900.0, "dusk": 520.0, "night": 420.0, "dawn": 760.0}[t]
    kick.data.energy = {"sunset": 260.0, "dusk": 130.0, "night": 60.0, "dawn": 200.0}[t]
    kick.data.color = (0.9, 0.35, 0.55) if t != "night" else (0.35, 0.50, 1.0)
    nosekey.data.energy = {"sunset": 380.0, "dusk": 240.0, "night": 170.0, "dawn": 330.0}[t]
    nosekey.data.color = (1.0, 0.80, 0.66) if t != "night" else (0.72, 0.84, 1.0)
    rearkey.data.energy = {"sunset": 70.0, "dusk": 38.0, "night": 26.0, "dawn": 55.0}[t]
    m_strip.node_tree.nodes["Emission"].inputs["Strength"].default_value = {"sunset": 2.6, "dusk": 2.2, "night": 1.9, "dawn": 2.2}[t]

meshes = [o for o in scene.objects if o.type == "MESH"]
for job in JOBS:
    j = job.split(":")
    if j[0] == "matte":
        continue
    set_time(j[1])
    hidden = {o.name: o.hide_render for o in meshes}
    if j[0] == "sky":
        for o in meshes: o.hide_render = True
        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = "RGB"
        n = scene.cycles.samples; scene.cycles.samples = 16
        B.render(scene, f"{out}/sky_{j[1]}.png")
        scene.cycles.samples = n
    elif j[0] == "fg":
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        B.render(scene, f"{out}/fg_{j[1]}.png")
    elif j[0] == "train":
        root, LB, nose = train(j[1])
        for o in meshes: o.is_holdout = True
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.use_border = True; scene.render.use_crop_to_border = False
        scene.render.border_min_x, scene.render.border_max_x = 0.0, 1.0
        scene.render.border_min_y, scene.render.border_max_y = 0.50, 1.0     # (0.78 cut the near roof off flat)
        # frame f: the leading nose at y = Y0 - f * STEP (left to right = away, -y)
        Y0, STEP = -10.0, 25.0 / 9.0          # 300 km/h: a car length every nine film frames
        for f in range(int(j[2]), int(j[3]) + 1):
            root.location.y = Y0 - f * STEP + nose
            B.render(scene, f"{out}/train_{j[1]}_{f:03d}.png")
        scene.render.use_border = False
        for o in list(root.children): bpy.data.objects.remove(o)
        bpy.data.objects.remove(root)
        for o in meshes: o.is_holdout = False
    for o in meshes: o.hide_render = hidden[o.name]
