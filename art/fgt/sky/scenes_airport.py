"""scenes_airport.py — circuit 6, RUNWAY 27: the airfield's horizon (Blender side).

A clear bright day, the game's big-sky circuit. One dominant landmark — the
control tower — a line of arched hangars, the terminal, parked airliners
side-on, a radar head and a windsock, low hills in haze. Registered into
scenes.ELEMENTS[6] (scenes.py imports this module at its end).
"""
import math

from scenes import el, env, one
from skylib import E1, quad, ridge_h, streak_cloud, terrain

DAY = (-0.55, -0.45, 0.7)


def t6_hills(g, w, h):
    e = env([(0, 5), (36, 9), (80, 6), (120, 12), (160, 8), (204, 10), (256, 5)])
    terrain(g, w, ridge_h(e, 4096, rough=0.16, size=30, seed=611.0, jag=0.05, jag_size=34), one(0), cell=3.0)


def t6_tower(g, w, h):
    cx = w / 2
    g.cone((cx, 0, 0), 3.4, 2.7, 22, 0, seg=8, rot=math.pi / 8)          # the shaft
    g.cone((cx, 0, 14), 3.1, 2.95, 3.6, 1, seg=8, rot=math.pi / 8)       # its warning band
    for z in (3, 8):
        quad(g, cx - 0.5, cx + 0.5, z, z + 2, -3.6, 2)                   # slit windows
    g.cone((cx, 0, 22), 3.0, 9.0, 3.0, 0, seg=8, rot=math.pi / 8)        # the corbel
    g.cone((cx, 0, 25), 9.0, 11.6, 4.6, 2, seg=8, rot=math.pi / 8)       # the cab: glass leaning out
    g.cone((cx, 0, 29.6), 12.4, 10.0, 1.3, 0, seg=8, rot=math.pi / 8)    # roof
    g.cone((cx, 0, 30.9), 3.4, 3.0, 1.6, 1, seg=8, rot=math.pi / 8)      # plant room
    g.sphere((cx, 0, 34.6), 2.4, 0, seg=10, rings=6)                     # radome
    g.box(cx - 0.3, cx + 0.3, -0.3, 0.3, 36.6, 40, 0)                    # mast
    quad(g, cx - 0.6, cx + 0.6, 40, 41, -0.5, E1)                        # beacon


def t6_hangars(g, w, h):
    # three arched hangars, doors to the camera
    for x0 in (2.0, 42.0, 82.0):
        ww, d, wall, apex, n = 36.0, 22.0, 7.0, 14.0, 10
        g.box(x0, x0 + ww, 0, d, 0, wall, 0)
        pts = [(x0 + ww / 2 - ww / 2 * math.cos(math.pi * k / n), wall + (apex - wall) * math.sin(math.pi * k / n))
               for k in range(n + 1)]
        for k in range(n):
            (xa, za), (xb, zb) = pts[k], pts[k + 1]
            g.face([(xa, 0, za), (xb, 0, zb), (xb, d, zb), (xa, d, za)], 1)           # the roof
            quad(g, xa, xb, wall, (za + zb) / 2, -0.02, 0)                           # the gable
        quad(g, x0 + 4, x0 + ww - 4, 0.4, wall - 0.6, -0.3, 2)                        # the doors
        for k in range(1, 4):
            quad(g, x0 + 4 + k * (ww - 8) / 4 - 0.2, x0 + 4 + k * (ww - 8) / 4 + 0.2, 0.4, wall - 0.6, -0.4, 0)


def t6_terminal(g, w, h):
    g.box(0, w, 0, 18, 0, 8, 0)
    quad(g, 2, w - 2, 2.4, 6.2, -0.3, 2)                                 # the glass
    for x in range(10, w - 4, 12):
        quad(g, x - 0.3, x + 0.3, 2.4, 6.2, -0.4, 0)                     # mullions
    g.box(-1, w + 1, -3, 19, 8, 9.2, 1)                                  # the roof's edge
    g.box(w * 0.3, w * 0.7, 4, 14, 9.2, 11.5, 0)                         # plant on the roof


def t6_jet(g, w, h):
    # an airliner side-on, nose to the left
    z = 6.5
    g.tube([(3, 0, z - 0.6), (8, 0, z), (50, 0, z), (62, 0, z + 1.6), (68, 0, z + 2.6)],
           [0.9, 3.0, 3.0, 2.0, 0.8], 0, seg=10)
    g.face([(50, 0, z + 2.2), (61, 0, z + 12.5), (66.5, 0, z + 12.5), (63, 0, z + 2.6)], 1)   # the fin
    g.box(57, 68, -6, 6, z + 2.4, z + 2.9, 0)                            # tail plane
    g.box(24, 42, -16, 16, z - 2.2, z - 1.6, 0)                          # the wing
    g.tube([(25, -7, z - 3.6), (33, -7, z - 3.6)], 1.7, 2, seg=8)        # an engine
    quad(g, 6.2, 9.4, z + 0.6, z + 1.6, -2.9, 2)                         # flight-deck glass
    for x in (16, 38):                                                   # undercarriage
        g.box(x - 0.4, x + 0.4, -1, 1, 0, z - 2.6, 2)
        g.box(x - 1.2, x + 1.2, -1.4, 1.4, 0, 1.6, 2)


def t6_radar(g, w, h):
    cx = w / 2
    for s in (-1, 1):                                                    # a lattice mast
        g.tube([(cx + s * 3.6, 0, 0), (cx + s * 1.6, 0, 15)], 0.4, 0, seg=4)
    for z in (4, 8, 12):
        g.box(cx - 3.2, cx + 3.2, -0.3, 0.3, z, z + 0.5, 0)
    g.box(cx - 2.4, cx + 2.4, -2, 2, 15, 16.6, 0)                        # the turning gear
    g.sphere((cx, 0, 20.2), 1.0, 1, scale=(8.5, 1.6, 2.2), seg=16, rings=8)   # the antenna
    g.box(cx - 6.5, cx + 6.5, 0.6, 1.0, 22.2, 23.0, 0)                   # its horn bar
    g.box(cx - 0.5, cx + 0.5, -0.5, 0.5, 16.6, 20, 0)


def t6_sock(g, w, h):
    g.tube([(2, 0, 0), (2, 0, 11)], 0.35, 0, seg=5)
    g.tube([(2.2, 0, 10.4), (5.5, 0, 10.0), (9.2, 0, 9.0)], [1.5, 1.2, 0.7], 1, seg=8)


el(6, "hills", (256, 16), t6_hills, (-0.8, 0.4, 0.35), sun_e=3.0, amb=0.3)
el(6, "tower", (28, 42), t6_tower, DAY, sun_e=3.0, amb=0.35)
el(6, "hangars", (120, 16), t6_hangars, DAY, sun_e=3.0, amb=0.35)
el(6, "terminal", (112, 13), t6_terminal, DAY, sun_e=3.0, amb=0.35)
el(6, "jet", (72, 21), t6_jet, DAY, sun_e=3.0, amb=0.4)
el(6, "radar", (20, 25), t6_radar, DAY, sun_e=3.0, amb=0.35)
el(6, "sock", (12, 13), t6_sock, DAY, sun_e=3.0, amb=0.4)


def t6_tanks(g, w, h):
    # the fuel farm: three white tanks and their pipe bridge
    for i, (x, r, hh) in enumerate(((8, 6.5, 9.0), (23, 6.5, 9.0), (36, 5.0, 7.0))):
        g.cone((x, i * 2.0, 0), r, r, hh, 0, seg=16, smooth=True)
        g.cone((x, i * 2.0, hh), r, r * 0.25, 1.4, 0, seg=16, smooth=True)
    g.box(4, 40, -7.6, -7.2, 3.0, 3.5, 2)


el(6, "tanks", (44, 12), t6_tanks, DAY, sun_e=3.0, amb=0.35)
CIRRUS_SUN = (-0.3, -0.4, 0.85)
el(6, "cirrus_a", (112, 6), lambda g, w, h: streak_cloud(g, w, h, seed=631, n=9), CIRRUS_SUN, sun_e=3.0, amb=0.5)
el(6, "cirrus_b", (72, 5), lambda g, w, h: streak_cloud(g, w, h, seed=637, n=6), CIRRUS_SUN, sun_e=3.0, amb=0.5)
