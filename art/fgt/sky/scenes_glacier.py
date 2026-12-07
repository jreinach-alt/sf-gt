"""scenes_glacier.py — circuit 7, ICE MIRROR: the frozen lake's horizon (Blender side).

A crisp twilight over open ice. One dominant landmark — the Horn, a single
leaning peak — stands clear of a snow range whose west faces still hold the
last light (pink) while their east faces have gone blue; under them the far
shore: a low dark line of pines, a lit cabin or two. No cloud: stars and a
thin moon are compose.py's. Registered into scenes.ELEMENTS[7] (scenes.py
imports this module at its end).
"""
from scenes import el, env
from skylib import E0, fbm, pine, quad, ridge_h, terrain

# the sun is down in the west (the picture's left), a few degrees under the
# rim of the world: what light there is comes in almost level
GLOW = (-0.96, 0.04, 0.27)


def snow_over(line, seed, wob=4.0):
    """snow (class 0) above a wandering snowline wherever the slope will hold
    it, rock and forest (class 1) below."""
    def f(p, n):
        s = line + wob * fbm(p.x, 0.0, 4096, 20, octaves=3, seed=seed)
        return 0 if (p.z > s and n.z > 0.22) else 1
    return f


def t7_range(g, w, h):
    # the range, 256 px and mirrored by compose: high at both ends, a low
    # saddle in the middle where the Horn stands in front of it (x = 128) and,
    # in the mirror image, where the moon hangs (x = 384)
    e = env([(0, 9), (10, 12), (20, 18), (26, 20), (32, 15), (40, 11), (48, 15), (54, 17), (60, 12),
             (70, 8), (82, 10), (90, 7), (104, 5), (120, 4), (128, 4), (140, 5), (152, 9), (158, 11),
             (164, 8), (176, 7), (186, 13), (192, 15), (198, 11), (208, 9), (218, 16), (224, 19),
             (230, 15), (240, 11), (248, 12), (256, 9)])
    terrain(g, w, ridge_h(e, 4096, rough=0.6, size=16, seed=71.0, jag=0.12, jag_size=10, peak=0.7),
            snow_over(4.0, 7.0), cell=1.6, depth=70)


def t7_horn(g, w, h):
    # the landmark: one peak, steep on its lit west side, a long shoulder east
    e = env([(0, 0), (10, 2), (22, 5), (30, 8), (35, 13), (39, 21), (42, 29), (43.5, 31), (45, 28),
             (48, 21), (52, 17), (57, 16), (62, 13), (70, 9), (80, 5), (88, 2), (92, 0)])
    terrain(g, w, ridge_h(e, 4096, rough=0.45, size=13, seed=73.0, jag=0.06, jag_size=9, peak=0.66),
            snow_over(7.0, 9.0, wob=3.0), cell=1.3, depth=54)


def t7_tooth(g, w, h):
    # a two-pronged crag: it stands on the range's mirror line (x = 256), so
    # the mirror never shows
    e = env([(0, 0), (6, 3), (12, 8), (16, 14), (19, 19), (21, 16), (24, 12), (28, 15), (31, 22),
             (33, 18), (37, 11), (42, 6), (48, 2), (52, 0)])
    terrain(g, w, ridge_h(e, 4096, rough=0.5, size=11, seed=75.0, jag=0.06, jag_size=8, peak=0.66),
            snow_over(6.0, 11.0, wob=3.0), cell=1.3, depth=50)


def t7_spur(g, w, h):
    # ...and a long spur on the other one (x = 0)
    e = env([(0, 0), (8, 4), (14, 9), (20, 12), (25, 17), (28, 14), (34, 10), (40, 13), (44, 9),
             (50, 5), (56, 2), (60, 0)])
    terrain(g, w, ridge_h(e, 4096, rough=0.5, size=11, seed=77.0, jag=0.06, jag_size=8, peak=0.66),
            snow_over(5.0, 13.0, wob=3.0), cell=1.3, depth=50)


def t7_shore(g, w, h):
    # one 64-px period of the far shore: a low wooded bank, its pines small
    # with distance; trees near the ends are drawn on both sides so it tiles
    spec = [(3, 6.5, 2.0), (9, 8.5, 2.4), (15, 5.5, 1.8), (20, 7.5, 2.2), (27, 9.5, 2.6), (33, 6.0, 1.9),
            (38, 7.0, 2.1), (44, 8.0, 2.3), (50, 5.5, 1.8), (55, 9.0, 2.5), (61, 6.5, 2.0)]
    for dx in (-64, 0, 64):
        g.box(dx, dx + 64, 0, 8, -1, 2.2, 1)
        for i, (x, hh, r) in enumerate(spec):
            pine(g, x + dx, 1.0, hh, r, m=0, m_trunk=1, tiers=3, seg=6, y=(i % 3) * 2.0, rot=i * 0.9)


def t7_cabin(g, w, h):
    # a lit cabin on the far shore: the warm point in a cold picture
    g.box(2, 14, 0, 8, 0, 3.4, 1)
    g.face([(1, -1, 3.2), (15, -1, 3.2), (15, 4, 6.4), (1, 4, 6.4)], 0)
    g.face([(1, 9, 3.2), (15, 9, 3.2), (15, 4, 6.4), (1, 4, 6.4)], 0)
    g.box(10.5, 12, 3, 4.5, 5.4, 8, 1)
    for x in (4, 8):
        quad(g, x, x + 2, 1, 2.6, -0.4, E0)


el(7, "range", (256, 28), t7_range, GLOW, sun_e=3.4, amb=0.20)
el(7, "horn", (92, 34), t7_horn, GLOW, sun_e=3.4, amb=0.20)
el(7, "tooth", (52, 25), t7_tooth, GLOW, sun_e=3.4, amb=0.20)
el(7, "spur", (60, 20), t7_spur, GLOW, sun_e=3.4, amb=0.20)
el(7, "shore", (64, 12), t7_shore, (-0.6, -0.5, 0.5), sun_e=2.0, amb=0.3)
el(7, "cabin", (16, 9), t7_cabin, (-0.6, -0.5, 0.5), sun_e=2.4, amb=0.3)
