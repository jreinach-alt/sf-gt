"""scenes_dam.py — circuit 9, GREYWALL DAM: the valley's horizon (Blender side).

Cold bright mountain light. One dominant landmark — a great pale dam wall
standing between two dark valley sides — and, the other way, layered ranges
going pale into mist with low cloud lying in the valleys. Registered into
scenes.ELEMENTS[9] (scenes.py imports this module at its end).
"""
import math

from scenes import el, env, one
from skylib import E1, quad, ridge_h, streak_cloud, terrain

COLD = (-0.55, -0.5, 0.65)          # the sun: high, from the left, a little behind the camera


def t9_far(g, w, h):
    # the far range: a designed skyline with one horn (x = 128: dead ahead at
    # east and west in the mirrored half of the panorama)
    e = env([(0, 6), (20, 9), (40, 15), (58, 11), (78, 17), (98, 12), (114, 15), (123, 20), (128, 26),
             (134, 19), (146, 14), (160, 11), (184, 17), (206, 11), (232, 8), (256, 6)])
    terrain(g, w, ridge_h(e, 4096, rough=0.3, size=26, seed=911.0, jag=0.16, jag_size=14, peak=0.7),
            one(0), cell=2.6, depth=70)


def t9_mid(g, w, h):
    e = env([(0, 4), (28, 7), (56, 12), (84, 8), (112, 5), (140, 10), (170, 14), (198, 9),
             (228, 6), (256, 4)])
    terrain(g, w, ridge_h(e, 4096, rough=0.28, size=22, seed=923.0, jag=0.10, jag_size=18), one(0), cell=2.6)


def t9_side(g, w, h):
    # a valley side: a shoulder that rises from the outside, stands a little
    # over the wall's crest where the wall meets it (x = 64) and comes down
    # across the wall's foot
    e = env([(0, 2), (12, 9), (28, 20), (44, 28), (56, 31), (64, 29), (76, 21), (88, 12), (100, 5),
             (110, 0.5), (112, 0)])
    terrain(g, w, ridge_h(e, 4096, rough=0.22, size=18, seed=937.0, jag=0.08, jag_size=12, peak=0.5),
            one(0), cell=2.2, depth=50)


def t9_near(g, w, h):
    # a low dark shoulder of rock in front of the ranges
    e = env([(0, 0), (20, 3), (48, 7), (76, 5), (104, 9), (136, 6), (164, 3), (192, 0)])
    terrain(g, w, ridge_h(e, 4096, rough=0.3, size=16, seed=953.0, jag=0.12, jag_size=10), one(0), cell=2.4)


def t9_dam(g, w, h):
    # the wall: an arch seen from downstream, its middle furthest from the
    # camera, its face leaning back; a lit crest; three sluices, one running
    cx, H, n = w / 2, 30.0, 40
    arch = lambda x: 16.0 * (1.0 - ((x - cx) / (w / 2)) ** 2)        # noqa: E731
    pts = []
    for i in range(n + 1):
        x = w * i / n
        pts.append([(x, arch(x) + 0.16 * z, z) for z in (H * j / 6 for j in range(7))])
    g.grid(pts, 0, smooth=True)
    top = []
    for i in range(n + 1):
        x = w * i / n
        y = arch(x) + 0.16 * H
        top.append([(x, y - 0.8, H - 0.2), (x, y - 0.8, H + 1.5), (x, y + 2.5, H + 1.5)])
    g.grid(top, 1)
    for k in (-1, 0, 1):
        x = cx + 15 * k
        quad(g, x - 4, x + 4, H - 6.5, H - 3.0, arch(x) + 0.16 * (H - 5) - 0.4, 2)
    quad(g, cx - 1.5, cx + 1.5, 1.0, H - 6.5, arch(cx) - 0.3, E1)         # the running sluice's veil


el(9, "far", (256, 28), t9_far, (-0.75, 0.3, 0.45), sun_e=3.0, amb=0.3)
el(9, "mid", (256, 16), t9_mid, (-0.7, 0.2, 0.5), sun_e=3.0, amb=0.3)
el(9, "side", (112, 38), t9_side, (-0.8, -0.1, 0.5), sun_e=3.0, amb=0.25)
el(9, "near", (192, 12), t9_near, (-0.8, -0.1, 0.5), sun_e=3.0, amb=0.25)
el(9, "dam", (128, 33), t9_dam, COLD, sun_e=3.0, amb=0.35)
MIST_SUN = (-0.3, -0.4, 0.85)
el(9, "mist_a", (96, 7), lambda g, w, h: streak_cloud(g, w, h, seed=941, n=8), MIST_SUN, sun_e=3.0, amb=0.5)
el(9, "mist_b", (64, 6), lambda g, w, h: streak_cloud(g, w, h, seed=947, n=6), MIST_SUN, sun_e=3.0, amb=0.5)
