"""scene_backdrops.py — SUPERFORGE GT menu backdrops: the three rooms the
career lives in.

    blender -b --factory-startup -P scene_backdrops.py -- out.png w h samples WHICH

WHICH = home   a garage at dusk: an empty showroom turntable under a ring
               light, a long window on the evening sky
        shop   a workshop: an empty two-post lift, bench, tool wall, warm lamps
        event  the paddock: the start straight under the gantry, pit building
               and grandstand either side, the last light going

The car is NOT in these pictures — the engine draws it as sprites on the
turntable / the lift. The right-hand part of home and shop (and the lower part
of event) is deliberately plain: the menus sit there, and compose.py flattens
those areas further so they tile.
"""
from __future__ import annotations

import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bl_common as B   # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
out, W, H, SAMPLES = B.args()
WHICH = argv[4] if len(argv) > 4 else "home"
scene = B.reset()
rnd = random.Random(5)


def torus(name, loc, major, minor, material):
    bpy.ops.mesh.primitive_torus_add(location=loc, major_radius=major, minor_radius=minor,
                                     major_segments=64, minor_segments=10)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(material)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def gradient_panel(name, loc, size, rot, low, high, strength):
    """an emissive plane whose colour runs low -> high up its height (the sky
    seen through a window)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*low, 1)
    ramp.color_ramp.elements[1].color = (*high, 1)
    e = ramp.color_ramp.elements.new(0.45)
    e.color = (0.5 * (low[0] + high[0]), 0.35 * (low[1] + high[1]), 0.6 * (low[2] + high[2]), 1)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], o.inputs[0])
    return B.plane(name, loc, size, m, rot=rot)


def room(wall_rgb, floor_rgb, floor_rough, slat_rgb):
    """floor, back wall with horizontal cladding, side walls, ceiling."""
    m_floor = B.mat("floor", floor_rgb, rough=floor_rough, spec=0.6, coat=0.3)
    m_wall = B.mat("wall", wall_rgb, rough=0.7)
    m_slat = B.mat("slat", slat_rgb, rough=0.6)
    m_ceil = B.mat("ceil", (0.01, 0.01, 0.012), rough=0.9)
    B.plane("floor", (0, 0, 0), (40, 40), m_floor)
    B.box("backwall", (0, 8.1, 3.0), (40, 0.2, 6.0), m_wall)
    for i in range(9):
        B.box(f"slat{i}", (0, 7.98, 0.55 + i * 0.55), (40, 0.05, 0.035), m_slat)
    B.box("skirting", (0, 7.96, 0.09), (40, 0.08, 0.18), m_slat)
    B.box("leftwall", (-9.0, 0, 3.0), (0.2, 40, 6.0), m_wall)
    B.box("rightwall", (11.0, 0, 3.0), (0.2, 40, 6.0), m_wall)
    B.plane("ceiling", (0, 0, 5.2), (40, 40), m_ceil, rot=(math.pi, 0, 0))
    return m_wall, m_slat


def tyre_stack(x, y, n, m_tyre, m_rim):
    for i in range(n):
        B.cyl("tyre", (x, y, 0.15 + i * 0.30), 0.36, 0.28, m_tyre, verts=28, bevel=0.06)
        B.cyl("tyrehole", (x, y, 0.15 + i * 0.30 + 0.005), 0.20, 0.29, m_rim, verts=20)


def tool_chest(x, y, m_body, m_trim):
    B.box("chest", (x, y, 0.55), (1.3, 0.55, 0.95), m_body, bevel=0.02)
    B.box("chesttop", (x, y, 1.30), (1.3, 0.55, 0.5), m_body, bevel=0.02)
    for i in range(5):
        B.box("drawer", (x, y - 0.285, 0.22 + i * 0.17), (1.16, 0.02, 0.025), m_trim)
    for i in range(3):
        B.box("drawer", (x, y - 0.285, 1.15 + i * 0.14), (1.16, 0.02, 0.025), m_trim)
    for sx in (-0.5, 0.5):
        B.cyl("castor", (x + sx, y, 0.04), 0.05, 0.08, m_trim, rot=(0, math.pi / 2, 0), verts=12)


# =============================================================================
if WHICH == "home":
    B.setup_render(scene, W, H, SAMPLES, look="AgX - Punchy", exposure=0.3)
    B.world_flat(scene, (0.010, 0.013, 0.026), 1.0)
    m_wall, m_slat = room((0.040, 0.052, 0.090), (0.014, 0.016, 0.024), 0.12, (0.012, 0.016, 0.030))
    m_metal = B.mat("metal", (0.10, 0.11, 0.13), rough=0.3, metal=0.9)
    m_dark = B.mat("dark", (0.01, 0.01, 0.013), rough=0.6)
    m_ring = B.emission("ring", (0.70, 0.86, 1.0), 14.0)
    m_led = B.emission("led", (0.35, 0.75, 1.0), 9.0)
    m_red = B.mat("chestred", (0.35, 0.02, 0.02), rough=0.35, coat=0.6)
    m_tyre = B.mat("tyre", (0.012, 0.012, 0.014), rough=0.85)
    m_rimdk = B.mat("rimdk", (0.002, 0.002, 0.002), rough=0.9)
    TX, TY = -2.05, 0.4                                    # turntable centre
    # the window: the evening sky behind the turntable
    gradient_panel("window", (-3.4, 7.96, 2.55), (9.6, 2.5), (math.pi / 2, 0, 0),
                   (1.0, 0.33, 0.06), (0.10, 0.03, 0.30), 2.4)
    for i in range(7):
        B.box(f"mullion{i}", (-8.2 + i * 1.6, 7.90, 2.55), (0.09, 0.10, 2.6), m_dark)
    B.box("sill", (-3.4, 7.86, 1.26), (9.9, 0.22, 0.09), m_metal)
    B.box("lintel", (-3.4, 7.86, 3.84), (9.9, 0.22, 0.09), m_metal)
    # distant hills in the window: dark blobs low in the glass
    m_sil = B.mat("sil", (0.004, 0.003, 0.008), rough=1.0)
    for i in range(9):
        B.ball(f"hillw{i}", (-8.0 + i * 1.15 + rnd.uniform(-0.2, 0.2), 7.93, 1.30), (0.9, 0.02, rnd.uniform(0.25, 0.55)),
               m_sil)
    # the turntable
    B.cyl("plinth", (TX, TY, 0.05), 2.62, 0.10, m_dark, verts=96)
    B.cyl("table", (TX, TY, 0.12), 2.45, 0.10, m_metal, verts=96)
    B.cyl("tabletop", (TX, TY, 0.175), 2.25, 0.02, B.mat("top", (0.035, 0.038, 0.048), rough=0.25, metal=0.6), verts=96)
    torus("tableled", (TX, TY, 0.12), 2.54, 0.022, m_led)
    for k in range(24):                                    # tick marks round the deck
        a = k * math.tau / 24
        B.box("tick", (TX + math.cos(a) * 2.34, TY + math.sin(a) * 2.34, 0.186), (0.16, 0.03, 0.004), m_metal,
              rot=(0, 0, a))
    # the ring light over it
    torus("ringlight", (TX, TY, 4.25), 2.0, 0.07, m_ring)
    torus("ringhousing", (TX, TY, 4.33), 2.0, 0.13, m_dark)
    for k in range(4):
        a = k * math.tau / 4 + 0.4
        B.cyl("hanger", (TX + math.cos(a) * 2.0, TY + math.sin(a) * 2.0, 4.8), 0.012, 0.9, m_dark, verts=6)
    B.area(scene, "pool", (TX, TY, 4.1), (TX, TY, 0.0), (0.75, 0.88, 1.0), 900.0, size=3.2)
    # furniture, all on the left
    tool_chest(-7.2, 6.9, m_red, m_metal)
    tyre_stack(-5.6, 7.1, 4, m_tyre, m_rimdk)
    tyre_stack(-4.75, 7.2, 3, m_tyre, m_rimdk)
    B.box("bench", (4.6, 7.4, 0.45), (2.6, 0.8, 0.06), m_metal)
    # a cool wash on the back wall, a warm kiss from the window on the floor
    B.area(scene, "wash", (2.0, 3.0, 5.0), (4.0, 8.0, 2.2), (0.30, 0.45, 1.0), 1500.0, size=8.0)
    B.area(scene, "washl", (-7.5, 2.0, 4.8), (-7.0, 8.0, 1.0), (0.35, 0.40, 0.9), 500.0, size=4.0)
    B.area(scene, "sunset", (-3.4, 7.2, 2.6), (-2.5, 0.0, 0.0), (1.0, 0.42, 0.14), 520.0, size=8.0, size_y=2.2)
    B.camera(scene, (0.15, -7.9, 1.50), (0.15, 0.4, 1.18), lens=31.0, shift_y=0.02)

# =============================================================================
elif WHICH == "shop":
    B.setup_render(scene, W, H, SAMPLES, look="AgX - Punchy", exposure=0.25)
    B.world_flat(scene, (0.020, 0.016, 0.014), 1.0)
    m_wall, m_slat = room((0.085, 0.066, 0.052), (0.030, 0.027, 0.025), 0.26, (0.035, 0.026, 0.020))
    m_metal = B.mat("metal", (0.12, 0.12, 0.13), rough=0.35, metal=0.9)
    m_dark = B.mat("dark", (0.012, 0.011, 0.011), rough=0.6)
    m_lift = B.mat("lift", (0.02, 0.10, 0.32), rough=0.4, coat=0.4)
    m_yellow = B.mat("yellow", (0.75, 0.48, 0.02), rough=0.5)
    m_wood = B.mat("wood", (0.16, 0.085, 0.035), rough=0.6)
    m_peg = B.mat("peg", (0.085, 0.065, 0.045), rough=0.8)
    m_red = B.mat("chestred", (0.40, 0.025, 0.02), rough=0.35, coat=0.6)
    m_tyre = B.mat("tyre", (0.014, 0.013, 0.013), rough=0.85)
    m_rimdk = B.mat("rimdk", (0.002, 0.002, 0.002), rough=0.9)
    m_lamp = B.emission("bulb", (1.0, 0.72, 0.36), 26.0)
    m_drum = B.mat("drum", (0.03, 0.16, 0.10), rough=0.45)
    LX, LY = -2.05, 0.6                                    # lift centre
    # the two-post lift, lowered and empty
    for sx in (-1, 1):
        px = LX + sx * 2.42
        B.box("post", (px, LY, 1.95), (0.34, 0.50, 3.9), m_lift, bevel=0.02)
        B.box("postfoot", (px, LY, 0.03), (0.75, 0.95, 0.06), m_metal)
        B.box("hazard", (px, LY - 0.26, 0.42), (0.36, 0.02, 0.5), m_yellow)
        B.box("carriage", (px - sx * 0.10, LY, 0.52), (0.30, 0.62, 0.50), m_dark, bevel=0.02)
        for sy in (-1, 1):                                 # swing arms and their pads
            ax, ay = px - sx * 0.95, LY + sy * 0.92
            B.box("arm", ((px - sx * 0.2 + ax) / 2, (LY + ay) / 2, 0.36), (1.45, 0.14, 0.09), m_metal,
                  rot=(0, 0, math.atan2(sy * 0.92, -sx * 0.75)))
            B.cyl("pad", (ax, ay, 0.44), 0.11, 0.07, m_dark, verts=20)
    B.box("crossbeam", (LX, LY, 3.98), (5.3, 0.36, 0.16), m_lift, bevel=0.02)
    B.box("hose", (LX, LY, 3.82), (4.6, 0.05, 0.05), m_dark)
    # floor paint: a hazard-edged bay
    for sx in (-1, 1):
        B.box("bayline", (LX + sx * 3.3, LY, 0.004), (0.10, 6.6, 0.006), m_yellow)
    # the back wall: bench, pegboard and tools
    B.box("benchtop", (-3.6, 7.45, 0.93), (6.2, 0.80, 0.07), m_wood, bevel=0.01)
    B.box("benchbody", (-3.6, 7.50, 0.45), (6.0, 0.66, 0.88), m_dark)
    for i in range(4):
        B.box("benchdoor", (-5.85 + i * 1.5, 7.16, 0.45), (1.38, 0.02, 0.74), m_metal)
    B.box("pegboard", (-3.6, 7.94, 2.20), (6.0, 0.05, 1.7), m_peg)
    for i in range(22):                                    # tool silhouettes on the board
        x = -6.3 + (i % 11) * 0.54 + rnd.uniform(-0.05, 0.05)
        z = 2.65 if i < 11 else 1.85
        hgt = rnd.uniform(0.28, 0.62)
        B.box("tool", (x, 7.90, z - hgt / 2 + 0.2), (rnd.uniform(0.05, 0.11), 0.03, hgt),
              m_metal if i % 3 else m_red)
    B.box("vise", (-1.2, 7.25, 1.05), (0.25, 0.3, 0.18), m_metal)
    B.cyl("oilcan", (-5.9, 7.35, 1.10), 0.09, 0.26, m_red, verts=16)
    B.cyl("oilcan2", (-5.6, 7.42, 1.06), 0.07, 0.18, m_yellow, verts=16)
    tool_chest(-7.6, 5.6, m_red, m_metal)
    tyre_stack(1.20, 7.2, 4, m_tyre, m_rimdk)
    tyre_stack(0.42, 7.3, 2, m_tyre, m_rimdk)
    B.cyl("drum", (-8.0, 7.2, 0.45), 0.30, 0.90, m_drum, verts=24)
    B.cyl("drum2", (-8.2, 6.5, 0.45), 0.30, 0.90, B.mat("drum2", (0.25, 0.10, 0.02), rough=0.5), verts=24)
    # pendant lamps: warm pools on the bench and the bay
    for i, (x, y, z) in enumerate([(-5.4, 6.6, 3.5), (-1.8, 6.6, 3.5), (LX, LY - 0.4, 4.3)]):
        B.cone("shade", (x, y, z + 0.14), 0.34, 0.30, m_dark, verts=20)
        B.ball("bulb", (x, y, z - 0.02), (0.09, 0.09, 0.09), m_lamp)
        B.cyl("flex", (x, y, z + 0.95), 0.012, 1.5, m_dark, verts=6)
        B.spot(scene, f"pend{i}", (x, y, z - 0.16), (x, y, 0.0), (1.0, 0.70, 0.38),
               (2600.0 if i < 2 else 4200.0), cone_deg=120.0, blend=0.6, radius=0.08)
    B.area(scene, "cool", (5.0, -3.0, 4.6), (3.0, 8.0, 1.8), (0.25, 0.42, 0.85), 900.0, size=6.0)
    B.area(scene, "benchwash", (-3.6, 5.6, 4.6), (-3.6, 8.0, 1.6), (1.0, 0.74, 0.45), 700.0, size=6.0, size_y=1.0)
    B.camera(scene, (0.15, -7.9, 1.50), (0.15, 0.4, 1.18), lens=31.0, shift_y=0.02)

# =============================================================================
else:
    B.setup_render(scene, W, H, SAMPLES, look="AgX - Punchy", exposure=0.3)
    SUN_AZ = math.radians(95.5)
    SUN_DIR = (math.cos(SUN_AZ), math.sin(SUN_AZ), 0.035)
    B.world_dusk(scene, [
        (0.000, (1.00, 0.34, 0.05)),
        (0.030, (0.88, 0.17, 0.07)),
        (0.090, (0.42, 0.045, 0.18)),
        (0.200, (0.11, 0.022, 0.19)),
        (0.380, (0.025, 0.012, 0.09)),
        (1.000, (0.004, 0.004, 0.03)),
    ], SUN_DIR, glow_rgb=(1.0, 0.42, 0.08), glow_power=220.0, glow_strength=2.6, strength=1.0,
        band_rgb=(1.0, 0.30, 0.16), band_strength=0.6, lobes=[((1.0, 0.25, 0.05), 12.0, 0.4)])
    B.sun(scene, (SUN_DIR[0], SUN_DIR[1], 0.14), (1.0, 0.50, 0.22), 3.5, angle_deg=3.0)
    m_road = B.mat("road", (0.020, 0.020, 0.024), rough=0.33, spec=0.6)
    m_grass = B.mat("grass", (0.010, 0.030, 0.020), rough=0.9)
    m_line = B.mat("line", (0.70, 0.70, 0.68), rough=0.5)
    m_kerb = B.checker_mat("kerb", (0.70, 0.03, 0.03), (0.80, 0.80, 0.78), 1.0, rough=0.5)
    m_dark = B.mat("dark", (0.010, 0.008, 0.016), rough=0.9)
    m_conc = B.mat("conc", (0.07, 0.07, 0.085), rough=0.7)
    m_stand = B.mat("stand", (0.030, 0.028, 0.045), rough=0.8)
    m_roof = B.mat("roof", (0.10, 0.10, 0.13), rough=0.5, metal=0.5)
    m_glow = B.emission("glow", (1.0, 0.72, 0.42), 1.1)
    m_win = B.emission("win", (0.55, 0.80, 1.0), 2.0)
    m_led = B.emission("led", (0.95, 0.97, 1.0), 22.0)
    m_truss = B.mat("truss", (0.16, 0.16, 0.19), rough=0.4, metal=0.8)
    m_hill = B.mat("hill", (0.012, 0.006, 0.020), rough=1.0)
    B.plane("grass", (0, 300, -0.03), (2000, 2000), m_grass)
    B.straight_strip("road", -8.0, 8.0, -60, 900, 0.0, m_road)
    B.straight_strip("edge_l", -7.6, -7.4, -60, 900, 0.004, m_line)
    B.straight_strip("edge_r", 7.4, 7.6, -60, 900, 0.004, m_line)
    B.straight_strip("kerb_r", 8.0, 9.2, -60, 900, 0.02, m_kerb, uv_len=2.2)
    for i in range(10):                                    # the grid
        y = 6.0 + i * 8.0
        x = -3.0 if i % 2 == 0 else 3.0
        B.straight_strip(f"slot{i}", x - 1.4, x + 1.4, y + 2.1, y + 2.35, 0.004, m_line)
        B.straight_strip(f"slotl{i}", x - 1.4, x - 1.2, y, y + 2.2, 0.004, m_line)
        B.straight_strip(f"slotr{i}", x + 1.2, x + 1.4, y, y + 2.2, 0.004, m_line)
    for i in range(16):                                    # the start line, chequered
        for j in range(2):
            if (i + j) % 2 == 0:
                B.straight_strip(f"chq{i}_{j}", -8.0 + i, -7.0 + i, 40.0 + j, 41.0 + j, 0.005, m_line)
    # the gantry over the line
    for sx in (-1, 1):
        B.box("gleg", (sx * 9.6, 42.0, 4.0), (0.45, 0.45, 8.0), m_truss)
    B.box("gbeam", (0, 42.0, 8.1), (19.8, 0.5, 0.9), m_truss)
    B.box("gbeam2", (0, 42.0, 7.2), (19.8, 0.3, 0.12), m_truss)
    for i in range(5):
        B.box("lamphouse", (-3.2 + i * 1.6, 41.7, 6.55), (1.1, 0.25, 1.0), m_dark)
        for k in range(2):
            B.cyl("lampeye", (-3.2 + i * 1.6, 41.55, 6.32 + k * 0.46), 0.17, 0.05,
                  B.mat(f"eye{i}{k}", (0.10, 0.006, 0.006), rough=0.3), rot=(math.pi / 2, 0, 0), verts=16)
    # left: the pit wall and the pit building
    B.box("pitwall", (-10.2, 420, 0.55), (0.3, 960, 1.1), m_conc)
    B.box("pits", (-22.0, 190, 3.2), (14.0, 300, 6.4), m_conc)
    B.box("pitsroof", (-21.0, 190, 6.6), (17.0, 304, 0.25), m_roof)
    B.box("pitwin", (-14.95, 190, 4.6), (0.05, 296, 1.3), m_win)
    for i in range(38):
        B.box("pitmull", (-14.9, 44 + i * 8.0, 4.6), (0.08, 0.5, 1.5), m_dark)
        B.box("garage", (-14.95, 44 + i * 8.0 + 4.0, 1.4), (0.05, 5.6, 2.6), m_dark)
    B.box("tower", (-24.0, 78.0, 9.0), (7.0, 9.0, 18.0), m_conc)
    B.box("towerwin", (-20.45, 78.0, 15.0), (0.05, 8.0, 2.0), m_win)
    B.box("towertop", (-24.0, 78.0, 18.2), (8.0, 10.0, 0.4), m_roof)
    # right: barrier, grandstand
    B.box("armco", (12.0, 420, 0.62), (0.12, 960, 0.34), m_truss)
    B.box("armco2", (12.0, 420, 0.24), (0.12, 960, 0.26), m_truss)
    SX0, SY0, SY1 = 17.0, 20.0, 300.0
    for t in range(6):
        B.box(f"tier{t}", (SX0 + 1.2 + t * 2.2, (SY0 + SY1) / 2, 0.8 + t * 0.8),
              (2.3, SY1 - SY0, 1.6 + t * 1.6), m_stand)
    B.box("standroof", (SX0 + 6.0, (SY0 + SY1) / 2, 11.6), (15.5, SY1 - SY0 + 2, 0.25), m_roof,
          rot=(0, math.radians(6), 0))
    B.box("standglow", (SX0 + 5.0, (SY0 + SY1) / 2, 11.2), (10.0, SY1 - SY0 - 2, 0.05), m_glow)
    for i in range(30):
        B.box(f"col{i}", (SX0 - 0.3, SY0 + 2 + i * (SY1 - SY0 - 4) / 29, 5.6), (0.25, 0.25, 11.2), m_dark)
    crowd_cols = [(0.6, 0.55, 0.5), (0.7, 0.2, 0.15), (0.2, 0.3, 0.6), (0.7, 0.65, 0.3), (0.5, 0.5, 0.55)]
    crowd = [B.mat(f"crowd{i}", c, rough=0.9) for i, c in enumerate(crowd_cols)]
    for i in range(420):
        t = rnd.randrange(6)
        B.box(f"fan{i}", (SX0 + 0.3 + t * 2.2 + rnd.uniform(0, 1.4), rnd.uniform(SY0 + 1, 150), 1.75 + t * 1.6),
              (0.4, 0.5, 0.5), crowd[rnd.randrange(5)])
    # flags on the stand roof and the pit roof (plain colours)
    flag_cols = [(0.75, 0.05, 0.05), (0.80, 0.75, 0.70), (0.05, 0.20, 0.65), (0.85, 0.60, 0.05)]
    for i in range(12):
        x, y = (SX0 - 0.6, 26 + i * 11.0) if i % 2 == 0 else (-15.2, 30 + i * 11.0)
        z = 12.4 if i % 2 == 0 else 6.8
        B.cyl("pole", (x, y, z + 1.6), 0.04, 3.4, m_dark, verts=6)
        B.box("flag", (x, y + 0.75, z + 2.8), (0.03, 1.4, 0.8), B.mat(f"flag{i}", flag_cols[i % 4], rough=0.7))
    for i, (x, y) in enumerate([(-30.0, 150.0), (34.0, 190.0), (-32.0, 320.0), (36.0, 380.0)]):
        B.cyl(f"mast{i}", (x, y, 13.0), 0.3, 26.0, m_dark, verts=10)
        B.box(f"masthead{i}", (x, y, 26.4), (4.0, 0.5, 1.6), m_dark)
        B.box(f"mastlamp{i}", (x, y - 0.28, 26.4), (3.6, 0.05, 1.2), m_led)
    m_sun = B.emission("sunball", (1.0, 0.62, 0.22), 30.0)
    B.ball("sunball", (SUN_DIR[0] * 900, SUN_DIR[1] * 900, 30.0), (30, 30, 30), m_sun)
    for i, (az, dist, rad, hgt) in enumerate([(60, 800, 300, 34), (78, 900, 320, 26), (104, 960, 300, 24),
                                              (118, 820, 300, 34), (40, 700, 260, 40), (132, 700, 260, 36)]):
        a = math.radians(az)
        B.ball(f"hill{i}", (math.cos(a) * dist, math.sin(a) * dist, -6.0), (rad, rad, hgt), m_hill)
    for i in range(120):
        side = -1 if i % 2 else 1
        B.cone(f"tree{i}", (side * rnd.uniform(46, 120), rnd.uniform(320, 760), 8.0), rnd.uniform(2.6, 4.0),
               rnd.uniform(10, 18), m_hill, verts=7)
    B.area(scene, "fill", (0.0, -8.0, 9.0), (0.0, 30.0, 0.0), (0.40, 0.48, 1.0), 2600.0, size=14.0)
    B.camera(scene, (0.0, -6.0, 2.3), (0.0, 60.0, -3.2), lens=30.0)

B.render(scene, out)
