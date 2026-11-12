"""fx_render.py — SUPERFORGE GT: the four race effects, animated in Blender.

    blender -b --factory-startup -P art/fgt/cars/fx_render.py -- --out build/fgt_cars_work

Four little animations, four frames each, 16 x 16 sprite pixels at the tier-0
car scale (15 px per model unit):

    flame   an exhaust backfire: nested teardrops, keyed to flare and gutter
    smoke   a tyre-smoke puff: a clump of spheres keyed to swell, rise and thin
    dust    a dust puff: a lower, wider clump, keyed to spread along the ground
    sparks  a scrape burst: streaks keyed out along ballistic paths

Like the cars, the render is DATA (R = sunlight, G = material id, B = ambient
occlusion, view transform Raw); fx_pixelate.py turns it into indexed frames in
the effects palette. Each effect is its own collection; rendering an effect
hides the others. The camera looks level along +Y: X is screen right, Z is up,
and "nearer the camera" (-Y) is how one flame layer sits in front of the next.
"""
from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_const as RC  # noqa: E402
import render_car as RR  # noqa: E402

FX_PX = 16
FX_SS = 16
FX_FRAMES = 4
UNITS = FX_PX / RC.px_per_unit(0)        # the frame is this many model units square
HALF = UNITS / 2

# material pass indices (fx_pixelate.py maps them onto the effects palette)
FX_ID = {"smoke": 1, "dust": 2, "flame_red": 3, "flame_orange": 4, "flame_yellow": 5,
         "flame_core": 6, "spark_head": 7, "spark_mid": 8, "spark_tail": 9}


def material(name):
    m = bpy.data.materials.new("fx_" + name)
    m.use_nodes = True
    m.pass_index = FX_ID[name]
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Specular IOR Level"].default_value = 0.0
    return m


def new_collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def add_mesh(coll, name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def sphere(coll, name, mat, seg=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=1.0)
    return add_mesh(coll, name, bm, mat)


def teardrop(coll, name, mat):
    """A unit teardrop hanging from the origin: blunt head at z = 0, point at
    z = -1, widest radius 0.5, flattened front to back."""
    bm = bmesh.new()
    n, seg = 14, 16
    rings = []
    for i in range(1, n):
        t = i / n
        r = 1.30 * (t ** 0.55) * ((1 - t) ** 0.85)
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg),
                                    0.25 * r * math.sin(2 * math.pi * k / seg), -t))
                      for k in range(seg)])
    top = bm.verts.new((0, 0, 0))
    tip = bm.verts.new((0, 0, -1))
    for k in range(seg):
        bm.faces.new((top, rings[0][k], rings[0][(k + 1) % seg]))
        bm.faces.new((tip, rings[-1][(k + 1) % seg], rings[-1][k]))
        for i in range(len(rings) - 1):
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % seg],
                          rings[i][(k + 1) % seg]))
    return add_mesh(coll, name, bm, mat)


def key(ob, frame, loc=None, scale=None, rot=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert("location", frame=frame)
    if scale is not None:
        ob.scale = scale
        ob.keyframe_insert("scale", frame=frame)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert("rotation_euler", frame=frame)


def build_flame(mats):
    """Nozzle at the top centre; the flame streams down the frame (towards the
    camera, as seen from behind the car)."""
    coll = new_collection("flame")
    top = HALF - 0.10
    #        length, width, sideways lean, per frame
    shape = [(0.52, 0.56, 0.00), (0.88, 0.50, 0.03), (0.74, 0.42, -0.04), (0.50, 0.26, 0.02)]
    layers = [("flame_red", 1.00, 1.00), ("flame_orange", 0.80, 0.76),
              ("flame_yellow", 0.58, 0.52), ("flame_core", 0.34, 0.28)]
    for li, (mat, kl, kw) in enumerate(layers):
        ob = teardrop(coll, "flame_" + mat, mats[mat])
        for f, (ln, wd, lean) in enumerate(shape):
            # the core dies first as the flame gutters
            fade = 1.0 if f < 3 else (1.0, 0.9, 0.6, 0.0)[li]
            key(ob, f, loc=(lean * kl, -0.05 * li, top),
                scale=(max(wd * kw * fade, 1e-3), 0.1, max(ln * kl * fade, 1e-3)),
                rot=(0, lean * 1.5, 0))
    return coll


def build_puff(mats, name, n, spread, rise, flat, seed, rmin=0.07, rmax=0.13):
    """A clump of spheres that swells, drifts and thins over the four frames."""
    coll = new_collection(name)
    rnd = random.Random(seed)
    base_z = -HALF + 0.10
    grow = [0.45, 0.72, 0.95, 1.10]
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.15, 1.0)
        dirv = Vector((math.cos(a) * d, math.sin(a) * d * 0.6, rnd.uniform(0.1, 1.0)))
        r0 = rnd.uniform(rmin, rmax)
        late = rnd.random()
        ob = sphere(coll, f"{name}_{i}", mats[name])
        for f in range(FX_FRAMES):
            k = grow[f]
            pos = Vector((dirv.x * spread * k, dirv.y * spread * k,
                          base_z + r0 + dirv.z * rise * k + 0.05 * f))
            r = r0 * (0.75 + 0.75 * k)
            if f == 3:                      # thinning: most wisps shrink away
                r *= 0.22 if late < 0.62 else 0.70
            key(ob, f, loc=pos, scale=(r, r, r * flat))
    return coll


def build_sparks(mats):
    """A burst from low centre: each spark is a head and two tail beads laid
    back along its path, keyed along a ballistic arc."""
    coll = new_collection("sparks")
    rnd = random.Random(7)
    origin = Vector((0.0, 0.0, -HALF + 0.16))
    g = -0.50
    times = [0.14, 0.42, 0.70, 0.98]
    for i in range(7):
        a = math.radians(15 + 150 * (i + 0.5) / 7 + rnd.uniform(-10, 10))
        sp = rnd.uniform(0.30, 0.78)
        v = Vector((math.cos(a) * sp, 0.0, math.sin(a) * sp))
        life = rnd.uniform(0.65, 1.35)
        beads = [("spark_head", 0.0, 0.048), ("spark_mid", 0.12, 0.042), ("spark_tail", 0.24, 0.036)]
        for bname, lag, rad in beads:
            ob = sphere(coll, f"spark{i}_{bname}", mats[bname], seg=8)
            for f, t in enumerate(times):
                tt = max(t - lag, 0.0)
                pos = origin + v * tt + Vector((0, 0, 0.5 * g * tt * tt))
                alive = t < life
                # heads burn out first; a dying spark is only its cooling tail
                if bname == "spark_head" and t > life - 0.28:
                    alive = False
                r = rad if alive else 1e-4
                key(ob, f, loc=(pos.x, -0.02 * i, pos.z), scale=(r, r, r))
    return coll


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--threads", type=int, default=2)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)

    scene, co, so = RR.setup_scene(4, a.threads)
    RR.setup_compositor(scene)
    mats = {n: material(n) for n in FX_ID}
    colls = {
        "flame": build_flame(mats),
        "smoke": build_puff(mats, "smoke", 18, spread=0.31, rise=0.38, flat=1.0, seed=5,
                            rmin=0.06, rmax=0.12),
        "dust": build_puff(mats, "dust", 15, spread=0.38, rise=0.20, flat=0.9, seed=11,
                           rmin=0.06, rmax=0.11),
        "sparks": build_sparks(mats),
    }
    cam = co.data
    cam.type = "ORTHO"
    cam.ortho_scale = UNITS
    co.location = (0.0, -30.0, 0.0)
    RR.aim(co, Vector((0, 1, 0)))
    scene.render.resolution_x = scene.render.resolution_y = FX_PX * FX_SS
    for name, coll in colls.items():
        for other in colls.values():
            other.hide_render = other is not coll
        for f in range(FX_FRAMES):
            scene.frame_set(f)
            RR.render_to(scene, a.out / f"fx_{name}_f{f}.png")


if __name__ == "__main__":
    main()
