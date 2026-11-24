"""render_car.py — SUPERFORGE GT cars: build one model, rig it, render it.

    blender -b --factory-startup -P art/fgt/cars/render_car.py -- \
        --model 0 --out build/fgt_cars_work [--tiers 0,1,2] [--frames 0,8,16] \
        [--show] [--inspect] [--samples 16] [--threads 2]

What it renders is DATA, not a picture: every material is neutral clay, and
the compositor packs three planes into an 8-bit RGB PNG with the view
transform set to Raw:

    R = sunlight  (luminance of the clay under one point sun, direct light
                   only, scene-linear, clipped at 1 — cast shadows included)
    G = material  (the material pass index: which palette ROLE the surface is)
    B = ambient occlusion (how much open sky the surface sees)

`pixelate.py` turns those into indexed sprite frames: the role comes from G by
majority vote (never from colour matching), the step along the role's ramp
from R.

The turntable is an animation: frames 0..32 are view angles a = 0..32
(5.625 degrees each, nose swinging to the viewer's right), the wheels are
keyed to roll. Each size tier is that animation rendered through its own
orthographic camera, at the depression angle tools/fgt/geometry.py gives.

--inspect renders ordinary colour pictures of the model (for looking at the
shape); it is not part of the sprite pipeline.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_const as RC  # noqa: E402
import carlib as CL  # noqa: E402
import car_models  # noqa: E402

sys.path.insert(0, str(HERE / "showroom"))
import det_mesh  # noqa: E402

# carlib.ellipsoid's faces come out in a different order in each Blender
# process; rebuild them canonically so a re-render is reproducible (see
# showroom/det_mesh.py — the showroom set has always done this).
det_mesh.install()

G = RC.G


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=int, required=True)
    ap.add_argument("--seat", default="L", choices=RC.SEATS,
                    help="the SPARRA RS's frame set: its driver in the car's left seat or its right")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tiers", default="")
    ap.add_argument("--frames", default="")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--inspect", action="store_true")
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--threads", type=int, default=2)
    return ap.parse_args(argv)


def setup_scene(samples, threads):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    scene = bpy.context.scene
    r = scene.render
    r.engine = "CYCLES"
    c = scene.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = False
    c.use_denoising = False
    c.max_bounces = 0             # direct light only: no noise to average away
    c.diffuse_bounces = 0
    c.glossy_bounces = 0
    c.transmission_bounces = 0
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.seed = 13
    r.threads_mode = "FIXED"
    r.threads = threads
    r.use_persistent_data = True
    r.dither_intensity = 0.0
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 15
    scene.view_settings.view_transform = "Raw"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    bpy.context.view_layer.use_pass_material_index = True
    bpy.context.view_layer.use_pass_ambient_occlusion = True

    # light: a soft sun above and behind the camera, on the centre line, over
    # an even sky. Nothing is off-centre, so a frame and its mirror agree.
    w = bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = 0.0      # the sky's share is added from the AO plane
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 2.6
    sun.angle = 0.0                       # a point sun: crisp, repeatable shading
    so = bpy.data.objects.new("sun", sun)
    scene.collection.objects.link(so)
    elev = math.radians(56.0)
    travel = Vector((0.0, math.cos(elev), -math.sin(elev)))   # from behind the camera
    so.rotation_euler = travel.to_track_quat("-Z", "Y").to_euler()

    cam = bpy.data.cameras.new("cam")
    co = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(co)
    scene.camera = co
    cam.clip_start = 0.5
    cam.clip_end = 200.0
    return scene, co, so


def setup_compositor(scene):
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    bw = nt.nodes.new("CompositorNodeRGBToBW")
    bw2 = nt.nodes.new("CompositorNodeRGBToBW")
    div = nt.nodes.new("CompositorNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = 255.0
    comb = nt.nodes.new("CompositorNodeCombineColor")
    comb.mode = "RGB"
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], bw.inputs[0])
    nt.links.new(bw.outputs[0], comb.inputs[0])
    nt.links.new(rl.outputs["IndexMA"], div.inputs[0])
    nt.links.new(div.outputs[0], comb.inputs[1])
    nt.links.new(rl.outputs["AO"], bw2.inputs[0])
    nt.links.new(bw2.outputs[0], comb.inputs[2])
    nt.links.new(comb.outputs[0], comp.inputs[0])


def aim(co, forward):
    co.rotation_euler = forward.to_track_quat("-Z", "Y").to_euler()


def set_tier_camera(scene, co, t):
    bw, bh, _ = RC.TIERS[t]
    ss, m = RC.SUPERSAMPLE[t], RC.MARGIN
    W, H = bw + 2 * m, bh + 2 * m
    s = RC.px_per_unit(t)
    d = math.radians(G.render_depression_deg(t))
    scene.render.resolution_x = W * ss
    scene.render.resolution_y = H * ss
    cam = co.data
    cam.type = "ORTHO"
    cam.shift_x = cam.shift_y = 0.0
    cam.ortho_scale = max(W, H) / s
    f = Vector((0.0, math.cos(d), -math.sin(d)))
    u = Vector((0.0, math.sin(d), math.cos(d)))
    ax, ay = RC.anchor(t)
    cx, cy = m + ax, m + ay + 0.5         # where the ground point must land
    centre = Vector((1, 0, 0)) * ((W / 2 - cx) / s) + u * ((cy - H / 2) / s)
    co.location = centre - f * 40.0
    aim(co, f)


def car_points(kit):
    """World-space vertices of everything on the turntable (current frame)."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob.name.startswith("ground"):
            continue
        ev = ob.evaluated_get(dg)
        mw = ev.matrix_world
        pts.extend(mw @ v.co for v in ev.data.vertices)
    return pts


def set_show_camera(scene, co, w, h, elev_deg=11.0, pad=(5, 4, 5, 5)):
    """An orthographic three-quarter view fitted to the car's own extent.
    pad = spare sprite pixels (left, top, right, bottom)."""
    scene.frame_set(RC.SHOW_FRAME)
    bpy.context.view_layer.update()
    d = math.radians(elev_deg)
    f = Vector((0.0, math.cos(d), -math.sin(d)))
    u = Vector((0.0, math.sin(d), math.cos(d)))
    rgt = Vector((1, 0, 0))
    pts = car_points(None)
    xs = [p.dot(rgt) for p in pts]
    zs = [p.dot(u) for p in pts]
    ew, eh = max(xs) - min(xs), max(zs) - min(zs)
    s = min((w - pad[0] - pad[2]) / ew, (h - pad[1] - pad[3]) / eh)
    cam = co.data
    cam.type = "ORTHO"
    cam.shift_x = cam.shift_y = 0.0
    cam.ortho_scale = max(w, h) / s
    # centre horizontally; sit the lowest point pad[3] pixels above the bottom
    cxw = 0.5 * (max(xs) + min(xs))
    czw = min(zs) + (h / 2 - pad[3]) / s
    co.location = rgt * cxw + u * czw - f * 40.0
    aim(co, f)
    return s


def fit_report(scene, m):
    """Project every vertex through every tier camera at every angle and
    print how the car (plus a 1 px outline) sits in its box. No rendering."""
    import numpy as np
    scene.frame_set(0)
    bpy.context.view_layer.update()
    P = np.array([tuple(p) for p in car_points(None)])
    ok = True
    for t, (bw, bh, _) in enumerate(RC.TIERS):
        s = RC.px_per_unit(t)
        d = math.radians(G.render_depression_deg(t))
        ax, ay = RC.anchor(t)
        lo_x = hi_x = lo_y = hi_y = None
        worst = {}
        for a in range(RC.N_ANGLES):
            yaw = -math.radians(RC.ANGLE_STEP_DEG * a)
            c, sn = math.cos(yaw), math.sin(yaw)
            x = P[:, 0] * c - P[:, 1] * sn
            y = P[:, 0] * sn + P[:, 1] * c
            sx = ax + s * x
            sy = (ay + 0.5) - s * (y * math.sin(d) + P[:, 2] * math.cos(d))
            e = (sx.min() - 1, sx.max() + 1, sy.min() - 1, sy.max() + 1)
            for k, v, better in (("x0", e[0], min), ("x1", e[1], max), ("y0", e[2], min), ("y1", e[3], max)):
                if k not in worst or better(v, worst[k][0]) == v:
                    worst[k] = (v, a)
        over = (worst["x0"][0] < -0.5 or worst["x1"][0] > bw + 0.5
                or worst["y0"][0] < -0.5 or worst["y1"][0] > bh + 0.5)
        ok = ok and not over
        print(f"FIT car{m} t{t} box {bw}x{bh}: x {worst['x0'][0]:6.1f}(a{worst['x0'][1]}) .. "
              f"{worst['x1'][0]:6.1f}(a{worst['x1'][1]})   y {worst['y0'][0]:6.1f}(a{worst['y0'][1]}) .. "
              f"{worst['y1'][0]:6.1f}(a{worst['y1'][1]})   {'OVER' if over else 'ok'}")
    return ok


def render_to(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def inspect(scene, co, kit, m, out, colours):
    """Plain colour pictures of the model from four sides."""
    kit.set_mode("beauty", colours)
    scene.use_nodes = False
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.color_mode = "RGB"
    scene.cycles.samples = 32
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    bpy.data.lights["sun"].angle = math.radians(12.0)
    for ob in bpy.data.objects:
        if ob.name.startswith("shadow"):
            ob.hide_render = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.9, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.45
    views = {"rear": (0, 30), "rq": (6, 22), "side": (16, 10), "fq": (26, 16), "top": (16, 80)}
    scene.render.resolution_x, scene.render.resolution_y = 420, 300
    cam = co.data
    cam.type = "ORTHO"
    cam.ortho_scale = 5.2
    for name, (a, elev) in views.items():
        scene.frame_set(a)
        d = math.radians(elev)
        f = Vector((0.0, math.cos(d), -math.sin(d)))
        u = Vector((0.0, math.sin(d), math.cos(d)))
        co.location = u * 0.55 - f * 40.0
        aim(co, f)
        render_to(scene, out / f"car{m}_insp_{name}.png")


def main():
    a = parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    scene, co, so = setup_scene(a.samples, a.threads)
    kit = CL.Kit()
    CL.add_ground()
    car_models.build(kit, a.model, a.seat)
    CL.add_shadow(kit, grow=0.02)
    CL.key_turntable(kit)
    m = RC.tag(a.model, a.seat)     # file names: car1 (set L), car1r (set R)

    if a.fit:
        fit_report(scene, m)
        return

    if a.inspect:
        paints = json.loads((HERE / "paints.json").read_text())
        ramp = paints["models"][a.model]["ramp"]
        sh = paints["shared"]

        def lin(c):
            return tuple(((v / 255.0) ** 2.2) for v in c)
        colours = {
            "body": lin(ramp[3]), "bodydk": lin(ramp[2]), "glass": lin(sh["6"]),
            "tyre": lin(sh["9"]), "spokeA": lin(sh["10"]), "spokeB": lin(sh["11"]),
            "lamp": lin(sh["12"]), "tail": lin(sh["13"]), "trim": lin(sh["14"]),
            "shadow": (0, 0, 0),
        }
        inspect(scene, co, kit, m, a.out, colours)
        return

    kit.set_mode("data")
    setup_compositor(scene)
    tiers = [int(t) for t in a.tiers.split(",")] if a.tiers else []
    frames = [int(f) for f in a.frames.split(",")] if a.frames else list(range(RC.N_ANGLES))
    for t in tiers:
        set_tier_camera(scene, co, t)
        for fr in frames:
            scene.frame_set(fr)
            render_to(scene, a.out / f"car{m}_t{t}_a{fr:02d}.png")
    if a.show:
        scene.render.resolution_x = RC.SHOW_W * RC.SHOW_SS
        scene.render.resolution_y = RC.SHOW_H * RC.SHOW_SS
        set_show_camera(scene, co, RC.SHOW_W, RC.SHOW_H)
        render_to(scene, a.out / f"car{m}_show.png")


if __name__ == "__main__":
    main()
