"""scenes_autumn.py — circuit 8, MAPLE KNOT: the flatlands' horizon (Blender side).

The end of an autumn day on flat farmland: the sun is down among the trees,
everything on the skyline is a dark shape with one lit edge. A continuous
line of broad amber crowns and bare trees, poplars, a church with a spire,
a barn and its silos; streaks of cloud lit from beneath. (The railway viaduct,
the circuit's one landmark, is drawn straight onto the canvas in
themes_autumn.py: its arches sit on the 8-pixel grid.) Registered into
scenes.ELEMENTS[8] (scenes.py imports this module at its end).
"""
import math

from scenes import el
from skylib import Rng, round_tree, streak_cloud

BACK = (0.55, 0.72, 0.42)          # the sun low and behind: crowns lit along their top right
UNDER = (0.25, 0.55, -0.80)        # cloud lit from beneath


def bare_tree(g, x, z0, h, seed, spread=0.55, m=1, y=0.0):
    """a leafless tree: a trunk that forks three times into thinner limbs."""
    rng = Rng(seed)

    def limb(p, ang, length, r, depth):
        q = (p[0] + math.sin(ang) * length, y, p[2] + math.cos(ang) * length)
        g.tube([p, ((p[0] + q[0]) / 2 + rng.r(-0.4, 0.4), y, (p[2] + q[2]) / 2), q],
               [r, r * 0.8, r * 0.6], m, seg=5)
        if depth:
            n = 2 if depth < 3 else 3
            for k in range(n):
                a = ang + spread * ((k - (n - 1) / 2) * 1.25 + rng.r(-0.25, 0.25))
                limb(q, a, length * rng.r(0.62, 0.78), max(0.32, r * 0.62), depth - 1)

    limb((x, y, z0), rng.r(-0.08, 0.08), h * 0.36, max(0.7, h * 0.045), 3)


def t8_trees(g, w, h):
    # a line of broad crowns over a hedge, periodic in the element's width
    spec = [(7, 11, 6.2), (20, 14.5, 7.6), (33, 10, 5.6), (45, 15.5, 8.2), (59, 11, 6.0),
            (71, 13.5, 7.2), (84, 9.5, 5.2), (95, 15, 8.0), (109, 12, 6.4), (121, 13, 7.0)]
    for dx in (-w, 0, w):
        for i, (x, hh, r) in enumerate(spec):
            round_tree(g, x + dx, -1, hh, r, 1800 + i, n=8, y=(i % 2) * 5.0)
    g.box(-2, w + 2, -1, 1, -1, 3.2, 1)


def t8_far(g, w, h):
    # the far woods: a low lumpy band
    rng = Rng(1861)
    for dx in (-w, 0, w):
        r2 = Rng(1861)
        for k in range(9):
            g.sphere((dx + k * w / 9 + r2.r(-1.5, 1.5), r2.r(-2, 2), 1.2 + r2.r(0, 1.6)),
                     1.0, 0, scale=(r2.r(4.5, 6.5), 3.0, r2.r(2.2, 3.6)), seg=12, rings=6)
    g.box(-2, w + 2, -1, 1, -1, 1.6, 0)
    del rng


def t8_bare_a(g, w, h):
    bare_tree(g, w / 2, -1, h * 0.98, 1811)


def t8_bare_b(g, w, h):
    bare_tree(g, w / 2 - 1, -1, h * 0.98, 1823, spread=0.68)


def t8_poplars(g, w, h):
    for i, (x, hh, r) in enumerate(((6, 27, 3.2), (16, 31, 3.6), (27, 24, 3.0))):
        g.tube([(x, 0, -1), (x, 0, hh * 0.3)], 0.6, 1, seg=5)
        g.sphere((x, 0, hh * 0.56), 1.0, 0, scale=(r, r, hh * 0.44), seg=12, rings=10)
        g.sphere((x + 0.6, -1, hh * 0.36), 1.0, 0, scale=(r * 1.15, r, hh * 0.22), seg=10, rings=8)


def t8_church(g, w, h):
    # nave, a square tower at its west end, a slated spire
    g.box(10, 30, -5, 5, 0, 7, 0)
    for s in (-1, 1):                                                    # the nave's roof
        g.face([(9.5, s * 5.5, 7), (30.5, s * 5.5, 7), (30.5, 0, 12), (9.5, 0, 12)], 1)
    g.face([(30.5, -5.5, 7), (30.5, 5.5, 7), (30.5, 0, 12)], 0)
    g.box(3, 10, -3.5, 3.5, 0, 17, 0)                                    # the tower
    g.cone((6.5, 0, 17), 5.2, 0.0, 15, 1, seg=4, rot=math.pi / 4)        # the spire
    g.box(6.2, 6.8, -0.3, 0.3, 32, 35, 1)


def t8_farm(g, w, h):
    # a gambrel barn and two silos
    g.box(2, 24, -6, 6, 0, 6, 0)
    prof = [(1.5, 6), (5, 10.5), (13, 13), (21, 10.5), (24.5, 6)]
    for (xa, za), (xb, zb) in zip(prof, prof[1:]):
        g.face([(xa, -6.5, za), (xb, -6.5, zb), (xb, 6.5, zb), (xa, 6.5, za)], 1)
    g.face([(x, -6.5, z) for x, z in prof], 0)
    for (x, r, hh) in ((30, 3.4, 15), (37.5, 3.0, 12)):
        g.cone((x, 0, 0), r, r, hh, 0, seg=12, smooth=True)
        g.sphere((x, 0, hh), r, 1, scale=(1, 1, 0.8), seg=12, rings=6)


el(8, "trees", (128, 18), t8_trees, BACK, sun_e=3.0, amb=0.12)
el(8, "far", (64, 6), t8_far, BACK, sun_e=3.0, amb=0.15)
el(8, "bare_a", (26, 30), t8_bare_a, BACK, sun_e=3.0, amb=0.12)
el(8, "bare_b", (22, 24), t8_bare_b, BACK, sun_e=3.0, amb=0.12)
el(8, "poplars", (34, 32), t8_poplars, BACK, sun_e=3.0, amb=0.12)
el(8, "church", (34, 36), t8_church, BACK, sun_e=3.0, amb=0.12)
el(8, "farm", (42, 18), t8_farm, BACK, sun_e=3.0, amb=0.12)
el(8, "streak_a", (128, 9), lambda g, w, h: streak_cloud(g, w, h, seed=1841, n=9), UNDER, amb=0.15)
el(8, "streak_b", (88, 7), lambda g, w, h: streak_cloud(g, w, h, seed=1847, n=6), UNDER, amb=0.15)
el(8, "streak_c", (56, 5), lambda g, w, h: streak_cloud(g, w, h, seed=1853, n=4), UNDER, amb=0.15)
