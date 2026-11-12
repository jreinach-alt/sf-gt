"""skylib.py — geometry, material and scene helpers for blender_sky.py
(see that file). Runs only inside Blender."""
import math

import bpy
from mathutils import Vector, noise

SS = 4            # render oversampling (pixels per SNES pixel)
TAU = 2 * math.pi


# =============================================================================
# geometry accumulator
# =============================================================================
class Geo:
    """Accumulates triangles/quads with a material class per face."""

    def __init__(self):
        self.v, self.f, self.m, self.s = [], [], [], []

    def face(self, pts, m, smooth=False):
        n = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(n, n + len(pts))))
        self.m.append(m)
        self.s.append(smooth)

    def grid(self, pts, m, smooth=False, closed_u=False):
        """pts[i][j] -> a quad sheet (shared vertices so smooth shading works).
        m may be an int or a function (centroid Vector, normal Vector) -> class."""
        n0 = len(self.v)
        nu, nv = len(pts), len(pts[0])
        for row in pts:
            self.v.extend(row)
        iu = nu if closed_u else nu - 1
        for i in range(iu):
            for j in range(nv - 1):
                a = n0 + i * nv + j
                b = n0 + ((i + 1) % nu) * nv + j
                quad = (a, b, b + 1, a + 1)
                if callable(m):
                    P = [Vector(self.v[k]) for k in quad]
                    for tri in ((0, 1, 2), (0, 2, 3)) if (i + j) % 2 == 0 else ((0, 1, 3), (1, 2, 3)):
                        A, B, C = (P[k] for k in tri)
                        nrm = (B - A).cross(C - A)
                        if nrm.length > 0:
                            nrm.normalize()
                        self.f.append(tuple(quad[k] for k in tri))
                        self.m.append(m((A + B + C) / 3, nrm))
                        self.s.append(smooth)
                else:
                    self.f.append(quad)
                    self.m.append(m)
                    self.s.append(smooth)

    def box(self, x0, x1, y0, y1, z0, z1, m):
        c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
            self.face([c[k] for k in q], m)

    def sphere(self, c, r, m, scale=(1, 1, 1), seg=20, rings=12, smooth=True):
        pts = []
        for i in range(seg):
            a = TAU * i / seg
            row = []
            for j in range(rings + 1):
                t = math.pi * j / rings
                row.append((c[0] + r * scale[0] * math.sin(t) * math.cos(a),
                            c[1] + r * scale[1] * math.sin(t) * math.sin(a),
                            c[2] + r * scale[2] * math.cos(t)))
            pts.append(row)
        self.grid(pts, m, smooth=smooth, closed_u=True)

    def cone(self, c, r0, r1, h, m, seg=10, smooth=False, cap=True, rot=0.0, sy=1.0):
        """Frustum from base centre c (radius r0) up to c+h (radius r1)."""
        pts = []
        for i in range(seg):
            a = TAU * i / seg + rot
            pts.append([(c[0] + r0 * math.cos(a), c[1] + sy * r0 * math.sin(a), c[2]),
                        (c[0] + r1 * math.cos(a), c[1] + sy * r1 * math.sin(a), c[2] + h)])
        self.grid(pts, m, smooth=smooth, closed_u=True)
        if cap and r1 > 0:
            self.face([p[1] for p in pts], m)

    def tube(self, path, radii, m, seg=6, smooth=True):
        """Sweep a round section along a polyline (roughly; the section stays
        perpendicular to the camera-facing plane, which is all a strip needs)."""
        pts = []
        for i in range(seg):
            a = TAU * i / seg
            row = []
            for k, p in enumerate(path):
                r = radii[k] if isinstance(radii, (list, tuple)) else radii
                q = Vector(path[min(k + 1, len(path) - 1)]) - Vector(path[max(k - 1, 0)])
                q.normalize()
                # two vectors spanning the section plane
                side = q.cross(Vector((0, 1, 0)))
                if side.length < 1e-6:
                    side = Vector((1, 0, 0))
                side.normalize()
                up = side.cross(q)
                o = Vector(p) + r * (math.cos(a) * side + math.sin(a) * up)
                row.append(tuple(o))
            pts.append(row)
        self.grid(pts, m, smooth=smooth, closed_u=True)

    def strip(self, top, bot, m, smooth=False):
        """A ribbon between two polylines."""
        self.grid([list(top), list(bot)], m, smooth=smooth)

    def build(self, name="geo"):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for mat in MATS:
            me.materials.append(mat)
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", self.s)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# =============================================================================
# materials: class-coded
# =============================================================================
MATS = []
EMIT_LEVELS = [1.0, 0.75, 0.5, 0.25]     # class 3 values (material index 3..6)
E0, E1, E2, E3 = 3, 4, 5, 6


def make_materials():
    MATS.clear()
    for i, col in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
        m = bpy.data.materials.new(f"class{i}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        d = nt.nodes.new("ShaderNodeBsdfDiffuse")
        d.inputs["Color"].default_value = (*col, 1)
        nt.links.new(d.outputs[0], out.inputs[0])
        MATS.append(m)
    for lv in EMIT_LEVELS:
        m = bpy.data.materials.new(f"emit{lv}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        e = nt.nodes.new("ShaderNodeEmission")
        lin = lv ** 2.2                      # so the saved sRGB value is ~lv
        e.inputs["Color"].default_value = (lin, lin, lin, 1)
        e.inputs["Strength"].default_value = 1.0
        nt.links.new(e.outputs[0], out.inputs[0])
        MATS.append(m)


# =============================================================================
# noise, periodic in x
# =============================================================================
def pnoise(x, y, period, size, seed=0.0):
    """Perlin noise with feature size `size` px, periodic in x over `period`."""
    a = TAU * x / period
    r = period / (TAU * size)
    return noise.noise(Vector((r * math.cos(a) + seed * 7.13, r * math.sin(a) - seed * 3.71,
                               y / size + seed * 1.37)))


def fbm(x, y, period, size, octaves=4, gain=0.5, seed=0.0, ridged=False):
    tot, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        n = pnoise(x, y, period, size / (2 ** o), seed + o * 11.0)
        if ridged:
            n = 1.0 - 2.0 * abs(n)
        tot += amp * n
        norm += amp
        amp *= gain
    return tot / norm


def knots(x, pts):
    """Cosine interpolation through (x, value) control points; flat outside."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, v0), (x1, v1) in zip(pts, pts[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            t = (1 - math.cos(math.pi * t)) / 2
            return v0 + (v1 - v0) * t
    return pts[-1][1]


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Rng:
    """A tiny deterministic generator (no dependence on Python's hash seed)."""

    def __init__(self, seed):
        self.s = (seed * 2654435761 + 12345) & 0xFFFFFFFF

    def u(self):
        self.s = (self.s * 1664525 + 1013904223) & 0xFFFFFFFF
        return (self.s >> 8) / float(1 << 24)

    def r(self, a, b):
        return a + (b - a) * self.u()


# =============================================================================
# reusable builders
# =============================================================================
def terrain(g, w, hfun, cls, depth=60.0, cell=2.5, ny=22, x0=0.0):
    """A heightfield seen from the front. hfun(x, t) -> z for t = 0 (front
    edge) .. 1 (back edge). cls(centroid, normal) -> material class."""
    nx = int(w / cell) + 1
    pts = []
    for i in range(nx + 1):
        x = x0 + w * i / nx
        pts.append([(x, depth * j / ny, hfun(x, j / ny)) for j in range(ny + 1)])
    g.grid(pts, cls)


def ridge_h(env, period, rough=0.25, size=28.0, seed=0.0, peak=0.62, ridged=True, floor=-4.0,
            jag=0.0, jag_size=12.0):
    """A mountain-range height function: a designed skyline `env(x)` carried
    by a ridge that rises from the front edge to `peak` and falls behind.
    `jag` roughens the skyline itself (a fraction of the local height)."""
    def h(x, t):
        e = env(x)
        if jag and e > 0:
            e *= 1.0 + jag * fbm(x, 3.3, period, jag_size, octaves=3, seed=seed + 5.0, ridged=True)
        if t < peak:
            prof = math.sin(0.5 * math.pi * t / peak) ** 0.8
        else:
            prof = math.cos(0.5 * math.pi * (t - peak) / (1 - peak)) ** 0.7
        n = fbm(x, t * 60.0, period, size, octaves=4, seed=seed, ridged=ridged)
        z = e * prof * (1.0 + rough * n) + rough * 0.35 * e * n * prof
        return z if e > 0 else floor
    return h


def palm(g, x, z0, height, lean, seed, m_trunk=1, m_leaf=0, y=0.0, nfr=9, flen=0.42):
    rng = Rng(seed)
    n = 8
    path = []
    for i in range(n + 1):
        t = i / n
        path.append((x + lean * height * 0.30 * t ** 1.7, y, z0 + height * t))
    g.tube(path, [1.15 - 0.45 * i / n for i in range(n + 1)], m_trunk, seg=6)
    top = Vector(path[-1])
    # a little crown boss so the fronds meet in a mass
    g.sphere(top, 1.5, m_leaf, seg=8, rings=5)
    for k in range(nfr):
        # direction angle in the picture plane: a fan over the top, drooping
        ang = math.radians(-25 + 230 * (k + rng.r(-0.25, 0.25)) / (nfr - 1))
        L = height * flen * rng.r(0.8, 1.1)
        ydir = rng.r(-0.5, 0.5)
        steps = 9
        spine = []
        for i in range(steps + 1):
            s = i / steps
            r = L * s
            # the frond leaves along `ang` and gravity bends it down
            px = math.cos(ang) * r
            pz = math.sin(ang) * r * (1 - 0.35 * s) - 0.62 * L * s * s
            spine.append(top + Vector((px, ydir * r * 0.6, pz)))
        wid = [0.5 + 2.3 * math.sin(math.pi * min(1.0, i / steps * 1.08)) ** 0.7 for i in range(steps + 1)]
        up = [tuple(p + Vector((0, 0, 0.45))) for p in spine]
        dn = [tuple(p - Vector((0, 0.8, wid[i])) ) for i, p in enumerate(spine)]
        g.strip(up, dn, m_leaf)


def cloud(g, w, h, seed, n=9, m=0, squash=0.8, base=0.0, rmin=0.30, rmax=0.52, puffs=2):
    """A cumulus bank: heaped spheres, tallest in the middle. The centres sit
    on z = base * h, so the frame's bottom edge cuts them to a flat base."""
    rng = Rng(seed)
    for k in range(n):
        t = (k + 0.5) / n
        bulge = math.sin(math.pi * t) ** 0.7
        r = h * rng.r(rmin, rmax) * (0.35 + 0.65 * bulge)
        cx = w * (0.10 + 0.80 * t) + rng.r(-0.03, 0.03) * w
        cz = h * base + r * rng.r(0.0, 0.25)
        g.sphere((cx, rng.r(-3, 3), cz), r, m, scale=(1.35, 1.0, squash), seg=18, rings=10)
        for p in range(puffs):                      # smaller heads riding on it
            a = rng.r(0.5, 2.6)
            rr = r * rng.r(0.4, 0.62)
            g.sphere((cx + math.cos(a) * r * 1.1, rng.r(-4, 0), cz + math.sin(a) * r * squash * 0.85),
                     rr, m, scale=(1.2, 1.0, 0.9), seg=14, rings=8)


def streak_cloud(g, w, h, seed, n=7, m=0):
    """Long thin evening stratus: stretched ellipsoids strung along a line."""
    rng = Rng(seed)
    for k in range(n):
        t = (k + 0.5) / n
        rx = w * rng.r(0.10, 0.22)
        rz = h * rng.r(0.16, 0.30) * (0.5 + 0.5 * math.sin(math.pi * t))
        cx = w * (0.12 + 0.76 * t) + rng.r(-0.04, 0.04) * w
        cz = h * (0.5 + rng.r(-0.18, 0.18))
        g.sphere((cx, rng.r(-4, 4), cz), 1.0, m, scale=(rx, 6.0, rz), seg=24, rings=10)


# =============================================================================
# scene / render
# =============================================================================
def setup_scene(w, h, sun, sun_e, amb, threads, samples=48, fill=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.cycles.seed = 1
    sc.cycles.pixel_filter_type = "BOX"
    sc.cycles.filter_width = 1.0
    sc.render.threads_mode = "FIXED"
    sc.render.threads = threads
    sc.render.resolution_x = w * SS
    sc.render.resolution_y = h * SS
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.compression = 90
    sc.render.dither_intensity = 0.0
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.display_settings.display_device = "sRGB"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = amb
    sc.world = world
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.sensor_fit = "HORIZONTAL"
    cam.ortho_scale = w
    cam.clip_start = 1.0
    cam.clip_end = 4000.0
    co = bpy.data.objects.new("cam", cam)
    co.location = (w / 2, -1000.0, h / 2)
    co.rotation_euler = (math.pi / 2, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    for i, (d, e) in enumerate([(sun, sun_e)] + ([fill] if fill else [])):
        li = bpy.data.lights.new(f"sun{i}", "SUN")
        li.energy = e
        li.angle = math.radians(3.0)
        lo = bpy.data.objects.new(f"sun{i}", li)
        # the lamp shines along its -Z; d points from the scene TO the sun
        lo.rotation_euler = (-Vector(d).normalized()).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)
    make_materials()
    return sc


# =============================================================================
# more builders: plants, structures
# =============================================================================
def quad(g, x0, x1, z0, z1, y, m):
    """A camera-facing rectangle (emitters: windows, lamps)."""
    g.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], m)


def canopy(g, cx, cz, rx, rz, seed, m=0, n=12, rmin=0.30, rmax=0.46, y=0.0):
    """A leafy mass: lobes scattered through an ellipse, bigger and lower in
    the middle, so the crown reads as heaped clusters (blossom, oak)."""
    rng = Rng(seed)
    base = min(rx, rz)
    for k in range(n):
        a = TAU * (k + rng.r(-0.3, 0.3)) / n
        d = 0.35 + 0.6 * rng.u()
        r = base * rng.r(rmin, rmax) * 1.5
        g.sphere((cx + math.cos(a) * d * (rx - r * 0.6), y + rng.r(-3, 1),
                  cz + math.sin(a) * d * (rz - r * 0.5)), r, m, seg=12, rings=7)
    for k in range(max(2, n // 4)):                # the heart of the crown
        g.sphere((cx + rng.r(-0.3, 0.3) * rx, y + rng.r(0, 2), cz + rng.r(-0.1, 0.35) * rz),
                 base * rng.r(0.42, 0.55), m, seg=12, rings=7)


def round_tree(g, x, z0, h, rx, seed, m_leaf=0, m_trunk=1, lean=0.0, y=0.0, n=12):
    """A broad-crowned tree: a short trunk that forks low into spreading
    limbs, and a wide canopy over them."""
    rng = Rng(seed + 77)
    th = h * 0.36
    path = [(x + lean * t * t * h * 0.3, y, z0 + th * t) for t in (0, 0.35, 0.7, 1.0)]
    g.tube(path, [1.35, 1.05, 0.9, 0.8], m_trunk, seg=6)
    top = path[-1]
    for s, reach in ((-1, 0.62), (1, 0.7), (-1, 0.3), (1, 0.28)):      # limbs into the crown
        g.tube([top, (top[0] + s * rx * reach * 0.55, y, top[2] + h * 0.12),
                (top[0] + s * rx * reach, y, top[2] + h * (0.2 + 0.12 * rng.u()))],
               [0.65, 0.5, 0.35], m_trunk, seg=5)
    canopy(g, top[0], z0 + h * 0.66, rx, h * 0.34, seed, m=m_leaf, n=n, y=y - 1.0)


def pine(g, x, z0, h, r, m=0, m_trunk=1, tiers=4, seg=7, y=0.0, rot=0.0):
    g.cone((x, y, z0), 0.7, 0.5, h * 0.2, m_trunk, seg=5, cap=False)
    for k in range(tiers):
        t0 = 0.12 + 0.72 * k / tiers
        rr = r * (1.0 - 0.72 * k / tiers)
        hh = h * (1 - t0) * (0.62 if k < tiers - 1 else 1.0)
        pts = []
        for i in range(seg):
            a = TAU * i / seg + rot + k * 0.6
            pts.append([(x + rr * math.cos(a), y + rr * math.sin(a), z0 + h * t0),
                        (x, y, z0 + h * t0 + hh)])
        g.grid(pts, m, closed_u=True)


def skyline(g, w, seed, hmin, hmax, wmin, wmax, classes=(0, 1, 2), win=0.3, pitch=(2, 2),
            emit=(3, 4, 5), x0=0, gap=0, crown=0.4, mast=0.25, y=0.0):
    """Flat-fronted blocks standing on z = 0, with lit windows on a pixel grid."""
    rng = Rng(seed)
    x = x0
    while x < w:
        bw = int(rng.r(wmin, wmax + 0.99))
        bw = max(2, min(bw, w - x))
        bh = int(rng.r(hmin, hmax + 0.99))
        m = classes[int(rng.u() * len(classes)) % len(classes)]
        g.box(x, x + bw, y, y + 8, 0, bh, m)
        top = bh
        if rng.u() < crown and bw >= 8:
            ch = int(rng.r(1, 4))
            g.box(x + 2, x + bw - 2, y, y + 8, bh, bh + ch, m)
            top = bh + ch
        if rng.u() < mast and bw >= 4:
            mh = int(rng.r(3, 7))
            mx = x + bw // 2
            g.box(mx, mx + 1, y, y + 1, top, top + mh, m)
            quad(g, mx, mx + 1, top + mh, top + mh + 1, y - 0.5, emit[-1])
        if win > 0 and bw >= 4:
            style = int(rng.u() * 3)
            e = emit[int(rng.u() * (len(emit) - 1)) % max(1, len(emit) - 1)]
            for wx in range(x + 1, x + bw - 1, pitch[0]):
                col_on = rng.u() < 0.6
                for wz in range(1, bh - 1, pitch[1]):
                    p = win * (1.7 if (style == 0 and col_on) else 0.25 if style == 0 else 1.0)
                    if style == 1 and (wz // pitch[1]) % 3 == 0:
                        p = win * 2.2
                    if rng.u() < p:
                        quad(g, wx, wx + 1, wz, wz + 1, y - 0.5, e)
        x += bw + gap


def butte(g, cx, w_top, w_base, h, cliff, seed, strata=3.0, y=0.0, seg=18, m_talus=1, blocks=2):
    """A mesa: a gullied talus skirt (class m_talus) under a vertical caprock
    whose beds alternate class 0 / class 2 and step in and out as ledges; a
    few remnant blocks break the flat top."""
    rng = Rng(seed)
    talus_h = h - cliff
    # talus skirt: three rings with radial noise so it gullies
    rings_t = 3
    prof = [rng.r(0.88, 1.10) for _ in range(seg)]
    pts = []
    for i in range(seg):
        a = TAU * i / seg
        row = []
        for j in range(rings_t + 1):
            t = j / rings_t
            rr = (w_base / 2) * (1 - t) ** 1.25 * prof[i] + (w_top / 2 * 1.10) * (1 - (1 - t) ** 1.25)
            row.append((cx + rr * math.cos(a), y + 0.7 * rr * math.sin(a), talus_h * t))
        pts.append(row)
    g.grid(pts, m_talus, closed_u=True)
    # caprock: a fluted prism built ring by ring so each bed can take a class
    rings = max(2, int(round(cliff / strata)))
    outline = [rng.r(0.80, 1.08) for _ in range(seg)]
    pts = []
    for i in range(seg):
        a = TAU * i / seg
        row = []
        for j in range(rings + 1):
            ledge = 1.0 + (0.045 if (j // 1) % 2 == 0 else -0.02) - 0.02 * j
            rr = w_top / 2 * outline[i] * ledge
            row.append((cx + rr * math.cos(a), y + rr * 0.6 * math.sin(a), talus_h + cliff * j / rings))
        pts.append(row)
    n0 = len(g.v)
    for row in pts:
        g.v.extend(row)
    nv = rings + 1
    for i in range(seg):
        for j in range(rings):
            a = n0 + i * nv + j
            b = n0 + ((i + 1) % seg) * nv + j
            g.f.append((a, b, b + 1, a + 1))
            g.m.append(0 if j % 2 == 0 else 2)
            g.s.append(False)
    g.face([row[-1] for row in pts], 0)
    for k in range(blocks):                          # remnant blocks on the rim
        bx = cx + rng.r(-0.34, 0.34) * w_top
        bw = w_top * rng.r(0.10, 0.22)
        bh = rng.r(1.2, 2.6)
        g.cone((bx, y, h - 0.2), bw / 2 * 1.1, bw / 2 * 0.9, bh, 0, seg=6, rot=rng.r(0, 1))


def city_blocks(g, w, seed, hmin, hmax, classes=(0, 1), emit=(3, 4, 6), widths=(8, 16, 16, 24), zmax=31,
                dens=(0.15, 0.55), y=0.0):
    """A lit skyline built for the tile budget: every block starts on the
    8-px grid and repeats ONE 8x8 window pattern over its whole face, so a
    block costs a pattern tile and a roof tile however large it is."""
    rng = Rng(seed)
    x = 0
    while x < w:
        bw = min(widths[int(rng.u() * len(widths)) % len(widths)], w - x)
        bh = int(rng.r(hmin, hmax + 0.99))
        m = classes[int(rng.u() * len(classes)) % len(classes)]
        g.box(x, x + bw, y, y + 8, 0, bh, m)
        d = rng.r(*dens)
        e_main = emit[int(rng.u() * len(emit)) % len(emit)]
        e_alt = emit[int(rng.u() * len(emit)) % len(emit)]
        style = int(rng.u() * 4)
        pat = []
        for i in range(4):
            col_lit = rng.u() < 0.5
            for j in range(4):
                p = d
                if style == 0:                      # lit shafts
                    p = 0.85 if col_lit else 0.08
                elif style == 1 and j % 2 == 0:     # lit floors
                    p = min(0.95, d * 2.2)
                if rng.u() < p:
                    pat.append((i, j, e_alt if rng.u() < 0.18 else e_main))
        for cx in range(x, x + bw, 8):
            for cz in range(0, bh, 8):
                for i, j, e in pat:
                    px, pz = cx + 1 + 2 * i, cz + 1 + 2 * j
                    if pz + 1 <= bh - 1 and px + 1 <= x + bw:
                        quad(g, px, px + 1, pz, pz + 1, y - 0.5, e)
        top = bh
        if bw >= 16 and rng.u() < 0.55 and zmax - bh >= 2:
            ch = min(int(rng.r(2, 4)), zmax - bh)
            g.box(x + 4, x + bw - 4, y, y + 8, bh, bh + ch, m)
            top = bh + ch
        if rng.u() < 0.4 and zmax - top - 1 >= 2:
            mh = min(int(rng.r(3, 6)), zmax - top - 1)
            mx = x + bw // 2
            g.box(mx, mx + 1, y, y + 1, top, top + mh, m)
            quad(g, mx, mx + 1, top + mh, top + mh + 1, y - 0.5, 5)     # red obstruction lamp
        x += bw
