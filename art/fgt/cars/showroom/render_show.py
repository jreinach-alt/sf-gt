"""render_show.py — SUPERFORGE GT showroom turntable: build one model, render
its 33 turntable angles from the SHOWROOM camera.

    blender -b --factory-startup -P render_show.py -- --model 0 --out WORKDIR \
        [--frames 0,8,16] [--fit] [--samples 2] [--threads 2]

An adaptation of art/fgt/cars/render_car.py. The MODELS, the materials, the
turntable animation (frame a = view angle a, 5.625 degrees a step, nose
swinging to the viewer's right) and the data-frame format are the race
pipeline's own, imported from art/fgt/cars — the showroom set is the same
eight cars. What differs is the camera, the light, and the wheels (held
still: the car is parked on the turntable):

    camera   orthographic, SHOW_DEPRESSION_DEG above the horizontal (the race
             tier-0 frames are 31.8 degrees), one fixed scale, the ground
             point under the car's centre on one fixed pixel
    light    one point sun on the car's centre plane, high and a little in
             front (the ring light over the turntable). On the centre plane,
             so a frame and its mirror image agree: the engine draws half the
             circle by flipping.

What is rendered is DATA (see render_car.py): R = sunlight, G = material id,
B = ambient occlusion. pixelate_show.py turns it into indexed frames.

--fit renders nothing: it projects every vertex through the camera at every
angle and prints the car's extents about the ground point, in model units,
from which the one scale and the anchor row are chosen (show_const.py).
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import show_const as SC  # noqa: E402  (puts art/fgt/cars on sys.path)
import rig_const as RC  # noqa: E402
import carlib as CL  # noqa: E402
import car_models  # noqa: E402
import det_mesh  # noqa: E402

# carlib's ellipsoids come out of Blender in a different face order every run;
# rebuild them canonically so two runs render the same pixels (see det_mesh.py)
det_mesh.install()


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=int, required=True)
    ap.add_argument("--seat", default="L", choices=RC.SEATS,
                    help="the SPARRA RS's frame set: its driver in the car's left seat or its right")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--frames", default="")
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
    c.max_bounces = 0             # direct light only: nothing to average away
    c.diffuse_bounces = 0
    c.glossy_bounces = 0
    c.transmission_bounces = 0
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.seed = 13
    c.use_animated_seed = False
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

    w = bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = 0.0      # the room's fill is added from the AO plane
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = SC.SUN_ENERGY
    sun.angle = 0.0                       # a point sun: crisp, repeatable shading
    so = bpy.data.objects.new("sun", sun)
    scene.collection.objects.link(so)
    elev = math.radians(SC.SUN_ELEV_DEG)
    # travelling away from the camera and down: above the car, in front of it
    travel = Vector((0.0, math.cos(elev), -math.sin(elev)))
    so.rotation_euler = travel.to_track_quat("-Z", "Y").to_euler()

    cam = bpy.data.cameras.new("cam")
    co = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(co)
    scene.camera = co
    cam.clip_start = 0.5
    cam.clip_end = 200.0
    return scene, co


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


def set_camera(scene, co):
    """Orthographic, SHOW_DEPRESSION_DEG down, the ground point under the car's
    centre landing on the centre of anchor row ANCHOR_Y, on the seam ANCHOR_X."""
    bw, bh = SC.BOX_W, SC.BOX_H
    ss, m = SC.SUPERSAMPLE, SC.RENDER_MARGIN
    W, H = bw + 2 * m, bh + 2 * m
    s = SC.PX_PER_UNIT
    d = math.radians(SC.SHOW_DEPRESSION_DEG)
    scene.render.resolution_x = W * ss
    scene.render.resolution_y = H * ss
    cam = co.data
    cam.type = "ORTHO"
    cam.shift_x = cam.shift_y = 0.0
    cam.ortho_scale = max(W, H) / s
    f = Vector((0.0, math.cos(d), -math.sin(d)))
    u = Vector((0.0, math.sin(d), math.cos(d)))
    cx, cy = m + SC.ANCHOR_X, m + SC.ANCHOR_Y + 0.5
    centre = Vector((1, 0, 0)) * ((W / 2 - cx) / s) + u * ((cy - H / 2) / s)
    co.location = centre - f * 40.0
    co.rotation_euler = f.to_track_quat("-Z", "Y").to_euler()


def car_points():
    """World-space vertices of everything on the turntable at frame 0."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob.name.startswith("ground"):
            continue
        ev = ob.evaluated_get(dg)
        mw = ev.matrix_world
        pts.extend(tuple(mw @ v.co) for v in ev.data.vertices)
    return pts


def fit_report(scene, m):
    """The car's extents about its ground point, in model units, over all 33
    angles: half-width either side, height above, depth below. One line."""
    scene.frame_set(0)
    bpy.context.view_layer.update()
    P = car_points()
    d = math.radians(SC.SHOW_DEPRESSION_DEG)
    sd, cd = math.sin(d), math.cos(d)
    half = up = down = 0.0
    wa = ua = da = 0
    for a in range(SC.N_ANGLES):
        yaw = -math.radians(SC.ANGLE_STEP_DEG * a)
        c, sn = math.cos(yaw), math.sin(yaw)
        for (px, py, pz) in P:
            x = px * c - py * sn
            y = px * sn + py * c
            v = y * sd + pz * cd              # up the screen
            if abs(x) > half:
                half, wa = abs(x), a
            if v > up:
                up, ua = v, a
            if -v > down:
                down, da = -v, a
    print(f"FIT car{m} half_width {half:.4f} (a{wa})  up {up:.4f} (a{ua})  down {down:.4f} (a{da})")


def main():
    a = parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    scene, co = setup_scene(a.samples, a.threads)
    kit = CL.Kit()
    CL.add_ground()
    car_models.build(kit, a.model, a.seat)
    CL.add_shadow(kit, grow=0.02)         # the contact shadow: the plan outline, on the deck
    CL.key_turntable(kit)
    # The race rig also keys the wheels to roll a quarter turn across the 33
    # frames. A car parked on a turntable does not roll: hold the wheels still,
    # or they would rock forward and back once per revolution.
    for (ob, _side, _r) in kit.wheels:
        ob.animation_data_clear()
        ob.rotation_euler = (0.0, 0.0, 0.0)
    if a.fit:
        fit_report(scene, a.model)
        return
    kit.set_mode("data")
    setup_compositor(scene)
    set_camera(scene, co)
    frames = [int(f) for f in a.frames.split(",")] if a.frames else list(range(SC.N_ANGLES))
    for fr in frames:
        scene.frame_set(fr)
        scene.render.filepath = str(a.out / f"show{RC.tag(a.model, a.seat)}_a{fr:02d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
