"""opening_shots.py - the opening's two new shots (docs/fgt/opening_spec.md section 3).

    blender -b --factory-startup -P opening_shots.py -- o01_rim  OUTDIR WIDTH  SAMPLES first:last[:step]
    blender -b --factory-startup -P opening_shots.py -- o25_mark OUTDIR SCALE  SAMPLES first:last[:step]

These are raw renders; opening_post.py makes the film's pictures of them (the emblem over o01_rim, the title's grade
and its still picture on o25_mark). o25_mark is the TITLE's scene and camera, by running scene_title_night.py itself:
OUTDIR/o25_mark_NNNN.png is the film's window on the 256x224 screen with MARGIN pixels more on every side, SCALE
render pixels a screen pixel, so the window's own edges are never a render's edge.
"""
import math
import runpy
import sys
import time
from pathlib import Path

import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
FPS = 30.0494
MARGIN = 4                                 # screen pixels round the film's window (16..239, 40..183)
HUB, RING = (190.0, 72.0), 26.05           # the emblem in the film: its centre; the lip's middle for a stroke the game draws at 26.0
HOLD = 42                                  # o01_rim: the camera's first move
STOP, STILL = 92, 105                      # o25_mark: the car stands; the picture is the title's
sin, cos, pi = math.sin, math.cos, math.pi


def ease(u):
    u = max(0, min(1, u))
    return u * u * (3 - 2 * u)


def mix(a, b, u):
    return a + (b - a) * u


def rim(width, spp):
    """the rear left wheel flat on, its rim exactly the emblem's ring; then back along the flank."""
    sys.path.insert(0, str(HERE))
    import film_shots as F
    S, B, ui = F.S, F.B, F.S.ui_car
    n = 84
    sc = S.setup(width, width * 144 // 224, spp)
    S.neon_bridge(-60, 260)
    for o in bpy.data.objects:             # square on, the nearest towers fill the picture: back, to the size s02_wheel sees them
        if o.name.startswith("bldg") and o.location.x > 0:
            o.location.x *= 1.9
    X = 1.6                                # the car, over to the right: room for the camera inside the rail
    car = S.Car("hero", lamps=False)
    [m for m in bpy.data.materials if m.name.startswith("lamp")][0].node_tree.nodes["Emission"].inputs["Strength"].default_value = .12
    wing(B, ui, car.root)
    car.drive(n, lambda t: (X, 0, 0, 0, 0), bump=0)
    xo = X - (ui.W_(ui.AXLE_R) - .035) - .015 + .012      # the rim lip's outer face
    k = RING / .240                        # film pixels a metre there: mid-lip on mid-stroke
    D = 3.0
    lens = k * D * 36 / 224
    eye0 = Vector((xo - D, ui.AXLE_R + (HUB[0] - 112) / k, ui.WHEEL_R))     # right in the picture is -Y
    eye1, at1, lens1 = Vector((X - 5.5, 2.75, .78)), Vector((X - .1, .42, .50)), 33.0
    at0 = eye0 + Vector((D, 0, 0))

    def u_(f):                             # held, then away: it gathers, and is still moving at the cut
        q = max(0, (f - HOLD) / (n - 1 - HOLD))
        return 1.12 * q ** 2.0 / (q ** 2.0 + .12 + (1 - q) * .55) if q else 0
    e = lambda t: eye0.lerp(eye1, u_(t * FPS))                              # noqa: E731
    g = lambda t: at0.lerp(at1, u_(t * FPS))                                # noqa: E731
    sc.render.use_persistent_data = False
    S.camera(n, e, g, lens=lambda t: mix(lens, lens1, u_(t * FPS)), light=F.NEON)
    # a long lamp's reflection runs down the flank as the picture comes up, and again on the way out
    b = B.area(sc, "sweep", (X - 3.2, 3, 2.3), (X - .9, 3, .5), (.75, .85, 1), 190, size=.5, size_y=2.6)
    for f, y in ((-1, 4.5), (HOLD, -3.0), (n + 1, 2.6)):
        S.key(b, f, (X - 3.2, y, 2.3))
    b.visible_camera = False

    def before(f):
        a = 1 + ease((f - HOLD) / 34) / 7                 # the emblem's square pixels, then the film's 8:7
        sc.render.pixel_aspect_x, sc.render.pixel_aspect_y = a, 1
    return sc, before


def wing(B, ui, root):
    """the front wing's top over the wheel: the model's arch is cut right through it, which only a side view shows."""
    paint = next(m for m in bpy.data.materials if m.name.startswith("paint"))
    vs, fs, n = [], [], 28
    for i in range(n + 1):
        a = math.radians(16 + 148 * i / n)
        c, q = cos(a), sin(a)
        for x, r in ((1.0, .392), (1.0, .432), (.97, .450), (.80, .452), (.50, .425), (.50, .392)):
            vs += [(-x * ui.W_(ui.AXLE_F), ui.AXLE_F + c * r * 1.04, ui.WHEEL_R - .01 + q * r)]
        if i:
            k = 6 * i
            fs += [(k - 6 + j, k + j, k + (j + 1) % 6, k - 6 + (j + 1) % 6) for j in range(6)]
    B.mesh_obj("wingtop", vs, fs, paint, smooth=True, parent=root)


def mark(scale, spp, out):
    """the car comes round out of the sun and stops where the title has it."""
    argv = sys.argv
    sys.argv = argv[:argv.index("--")] + ["--", str(out), str(256 * scale), str(224 * scale), str(spp)]
    T = runpy.run_path(str(HERE.parent / "ui" / "blender" / "scene_title_night.py"), run_name="title")
    sys.argv = argv
    T["set_time"]("sunset")
    sc, root, ui = T["scene"], T["car"], T["ui_car"]
    sys.path.insert(0, str(HERE))
    import film_shots as F                 # (after the title's scene: film_sets has its own box and cylinder)
    S = F.S
    S.gpu()
    sc.render.fps, sc.render.fps_base = 30, 30 / FPS
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, .5
    sc.cycles.use_animated_seed = True
    sc.cycles.transparent_max_bounces = 64
    sc.render.use_persistent_data = False  # (kept data lost the car's parts, now and then)
    n = 126
    hubs = []
    for i, (ya, side) in enumerate([(ui.AXLE_F, 1), (ui.AXLE_F, -1), (ui.AXLE_R, 1), (ui.AXLE_R, -1)]):
        hub = bpy.data.objects.new(f"axle{i}", None)
        sc.collection.objects.link(hub)
        hub.parent = root
        hub.location = (side * (ui.W_(ya) - ui.WHEEL_W / 2 - .035), ya, ui.WHEEL_R)
        for o in list(root.children):
            q = o.name.split(".")[0]
            if q in (f"tyre{i}", f"rimlip{i}", f"rimwell{i}", f"disc{i}", f"hub{i}") or q.startswith(f"spoke{i}_"):
                o.parent = hub
                o.location = o.location - hub.location
        hubs.append(hub)
    for side in (1, -1):                   # the headlights' light goes with the car
        T["bpy"].data.objects[f"beam{side}"].parent = root
    end = STOP / FPS

    def pose(t):
        """-> x, y, yaw, pitch, roll, steer. The spin s15_stop cuts on goes on round, nose right to nose left."""
        u = min(1, t / end)                # (before the cut too: its smoke is already in the air)
        w = (1 - u) ** 1.7
        y, x = -15.0 * w, 1.5 * (1 - u) ** 1.6
        yaw = -2 * pi * 2 / 3 * (1 - u) ** 1.45
        s = max(0, t - end)
        on = ease(s / .06) * max(0, 1 - s / ((STILL - 2 - STOP) / FPS)) ** 1.5     # it rocks on its springs, and is still
        r = sin(s * 2 * pi * 2.6) * on
        lean = ease((1 - u) * 4)
        return x, y, yaw, .010 * r, -.030 * lean + .016 * r, .35 * lean
    for f in range(-1, n + 2):
        x, y, yaw, pitch, roll, steer = pose(f / FPS)
        S.key(root, f, (x, y, 0), (pitch, roll, yaw))
        for i, hub in enumerate(hubs):     # locked wheels: they slide, a last quarter turn in them
            S.key(hub, f, rot=(-(max(0, STOP - f) / STOP) ** 2 * 3.0, 0, steer if i < 2 else 0))
    for o in [root] + hubs:
        S.linear(o)
    def rear(t):
        x, y, yaw = pose(t)[:3]
        return x + 1.3 * sin(yaw), y - 1.3 * cos(yaw), .12
    # off the back wheels, away to the right of the picture (the far side would be behind the car)
    for seed, vel, up in ((4, (-.7, -.9, 1.0), 1.5), (5, (-1.7, -1.5, .5), 1.3), (6, (.2, -.5, 1.7), 1.2)):     # three drifts: one alone piles up like a hill
        F.smoke(n, rear, 84, seed=seed, rgb=(.72, .43, .39), grow=up, vel=vel, alpha=.055, life=1.0, until=2.35, since=-.95)
    # the camera follows it round onto the title's framing
    cam = sc.camera
    home, q1 = cam.location.copy(), cam.rotation_euler.to_quaternion()
    for f in range(-1, n + 2):
        u = 1 - max(0, min(1, f / (STOP + 4)))
        v = u * u * (3 - 2 * u) if f > 0 else 1
        eye = home + Vector((-.5, .9, .18)) * v
        q = Euler((0, 0, -math.radians(15.5) * v)).to_quaternion() @ q1
        S.key(cam, f, eye, q.to_euler("XYZ", cam.rotation_euler))
    S.linear(cam)
    r = sc.render
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = (16 - MARGIN) / 256, (240 + MARGIN) / 256
    r.border_min_y, r.border_max_y = 1 - (184 + MARGIN) / 224, 1 - (40 - MARGIN) / 224
    return sc, lambda f: None


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    name, out, size, spp = a[0], Path(a[1]), int(a[2]), int(a[3])
    q = [int(v) for v in a[4].split(":")]
    out.mkdir(parents=True, exist_ok=True)
    sc, before = rim(size, spp) if name == "o01_rim" else mark(size, spp, out)
    sc.cycles.denoising_use_gpu = True
    for f in range(q[0], (q[1] if len(q) > 1 else q[0]) + 1, q[2] if len(q) > 2 else 1):
        p = out / f"{name}_{f:04d}.png"
        if p.exists():
            continue
        t = time.time()
        sc.frame_set(f)
        before(f)
        sc.render.filepath = str(p.with_name("part.png"))
        bpy.ops.render.render(write_still=True)
        p.with_name("part.png").replace(p)
        print(f"TIME {name} {f} {time.time() - t:.1f}s", flush=True)


if __name__ == "__main__":
    main()
