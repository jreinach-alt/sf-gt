"""scenes_oldtown.py — circuit 10, SEVEN ARCHES: the old town's horizon (Blender side).

Golden hour. One dominant landmark — a ruined aqueduct, seven arches against
the sky — and, a quarter turn from it, the hill town in haze: the duomo's dome,
a campanile, roofs. Three standing columns, umbrella pines and cypresses close
by; cumulus lit from a low sun. Registered into scenes.ELEMENTS[10] (scenes.py
imports this module at its end).

The aqueduct is ONE bay (a pier and an arch, 24 px: three tiles) repeated by
the recipe, and it stands clear of the hills, so every bay is the same tiles.
"""
import math

from scenes import el, env, one
from skylib import Rng, canopy, cloud, ridge_h, terrain

LOW = (-0.8, -0.45, 0.32)             # the sun on the town and the trees: low, to the left, a little in front
BACK = (-0.95, 0.05, 0.3)             # ...and on the stones: square from the side, so their faces stand dark
                                      # against the sky and only what is turned to the left takes the gold
BAY, PIER, SPRING, RAD = 24.0, 6.0, 12.0, 9.0
TOP = SPRING + RAD + 2.0              # 23: the underside of the channel
REV, REVD = 1.6, 2.6                  # the arch's splayed reveal: this much narrower, this far back


def _arch(g, x0, frac=1.0, n=12):
    """the wall over one arch from x0 (its left springing): the spandrel to
    the channel's underside, and the splayed reveal round the opening (class
    1) — the camera looks square on, so the reveal is all it sees of the
    arch's depth: gold on the side that faces the sun, dark on the other."""
    cx = x0 + RAD
    pts = [(cx - RAD * math.cos(math.pi * i / n), SPRING + RAD * math.sin(math.pi * i / n))
           for i in range(n + 1)]
    inn = [(cx - (RAD - REV) * math.cos(math.pi * i / n), SPRING + (RAD - REV) * math.sin(math.pi * i / n))
           for i in range(n + 1)]
    m = int(round(n * frac))
    for i in range(m):
        (xa, za), (xb, zb) = pts[i], pts[i + 1]
        (ua, wa), (ub, wb) = inn[i], inn[i + 1]
        g.face([(xa, 0, za), (xb, 0, zb), (xb, 0, TOP), (xa, 0, TOP)], 0)        # the spandrel
        g.face([(xa, 0, za), (ua, REVD, wa), (ub, REVD, wb), (xb, 0, zb)], 1)    # the reveal
    g.face([(x0, 0, 0), (x0 + REV, REVD, 0), (x0 + REV, REVD, SPRING), (x0, 0, SPRING)], 1)       # the left jamb
    if frac >= 1.0:
        xr = x0 + 2 * RAD
        g.face([(xr, 0, 0), (xr, 0, SPRING), (xr - REV, REVD, SPRING), (xr - REV, REVD, 0)], 1)   # the right jamb
    return pts


def _pier(g, x0, top=TOP):
    g.face([(x0, 0, 0), (x0 + PIER, 0, 0), (x0 + PIER, 0, top), (x0, 0, top)], 0)
    z1 = min(top, SPRING - 1.2)
    for xa, ya, xb, yb in ((x0 + 0.8, 0, x0 + 2.0, -1.2), (x0 + 2.0, -1.2, x0 + 4.0, -1.2),
                           (x0 + 4.0, -1.2, x0 + 5.2, 0)):                        # a pilaster: bevel, face, bevel
        g.face([(xa, ya, 0), (xb, yb, 0), (xb, yb, z1), (xa, ya, z1)], 0)
    if top >= SPRING:
        g.face([(x0 - 0.4, 0, SPRING - 1.2), (x0 + PIER + 0.4, 0, SPRING - 1.2),
                (x0 + PIER + 0.4, -1.6, SPRING), (x0 - 0.4, -1.6, SPRING)], 0)    # the impost, its face turned down
        g.face([(x0 - 0.4, -1.6, SPRING), (x0 + PIER + 0.4, -1.6, SPRING),
                (x0 + PIER + 0.4, 0, SPRING + 1.0), (x0 - 0.4, 0, SPRING + 1.0)], 0)   # ...and up


def _course(g, x0, x1):
    g.face([(x0, -1.4, TOP), (x1, -1.4, TOP), (x1, 0, TOP + 1.2), (x0, 0, TOP + 1.2)], 0)   # the cornice, turned up to the light
    g.face([(x0, 0, TOP - 0.8), (x1, 0, TOP - 0.8), (x1, -1.4, TOP), (x0, -1.4, TOP)], 0)
    g.face([(x0, 0, TOP + 1.2), (x1, 0, TOP + 1.2), (x1, 0, TOP + 3.6), (x0, 0, TOP + 3.6)], 0)   # the channel


def t10_bay(g, w, h):
    _pier(g, 0.0)
    _arch(g, PIER)
    _course(g, 0.0, BAY)


def t10_end(g, w, h):
    # the last whole pier, part of an arch still hanging from it, then a stump
    _pier(g, 0.0)
    _arch(g, PIER, frac=0.42)
    _course(g, 0.0, PIER + 3.0)
    g.face([(PIER + 3.0, 0, TOP), (PIER + 5.5, 0, TOP), (PIER + 4.6, 0, TOP + 1.6), (PIER + 3.0, 0, TOP + 2.4)], 0)
    _pier(g, BAY, top=8.5)                                                       # the stump
    g.box(BAY + 0.8, BAY + PIER - 1.6, 0.5, 5.5, 8.5, 10.5, 0)
    g.box(13.0, 17.0, -4, -1, 0, 2.2, 0)                                         # fallen blocks
    g.box(18.5, 21.0, -3, -1, 0, 1.4, 0)


def t10_town(g, w, h):
    rng = Rng(1013)
    for i in range(12):                                                          # roofs, stepping up to the middle
        x = 1 + i * 8.2 + rng.r(-1, 1)
        t = 1 - abs((x + 3 - w / 2) / (w / 2))
        ht = 4 + 7.5 * t + rng.r(0, 2.5)
        wd = rng.r(5.5, 8.5)
        y = rng.r(0, 6)
        g.box(x, x + wd, y, y + 6, 0, ht, 0)
        g.cone((x + wd / 2, y + 3, ht), wd * 0.74, 0.3, 2.0, 1, seg=4, rot=math.pi / 4)
    cx = w / 2 + 8                                                               # the duomo
    g.box(cx - 20, cx + 7, 5, 13, 0, 14.5, 0)
    g.box(cx - 21, cx + 8, 4, 14, 14.5, 15.5, 1)
    g.cone((cx, 9, 15.5), 7.4, 7.4, 3.2, 0, seg=12)
    g.sphere((cx, 9, 18.7), 7.4, 2, scale=(1, 1, 1.08), seg=18, rings=10)
    g.cone((cx, 9, 26.4), 1.3, 1.1, 2.0, 0, seg=6)
    g.cone((cx, 9, 28.4), 1.7, 0.0, 1.8, 2, seg=6)
    tx = w / 2 - 24                                                              # the campanile
    g.box(tx - 2.6, tx + 2.6, 2, 7.2, 0, 23, 0)
    g.box(tx - 3.2, tx + 3.2, 1.4, 7.8, 23, 24, 1)
    g.box(tx - 2.2, tx + 2.2, 2.4, 6.8, 24, 26.5, 0)
    g.cone((tx, 4.6, 26.5), 3.2, 0.0, 3.6, 1, seg=4, rot=math.pi / 4)
    ux = w / 2 + 30                                                              # a second, lower tower
    g.box(ux - 2.2, ux + 2.2, 2, 6.4, 0, 17, 0)
    g.cone((ux, 4.2, 17), 3.0, 0.0, 2.6, 1, seg=4, rot=math.pi / 4)


def t10_hills(g, w, h):
    e = env([(0, 5), (30, 8), (64, 6), (100, 11), (128, 13), (160, 11), (196, 7), (226, 9), (256, 5)])
    terrain(g, w, ridge_h(e, 4096, rough=0.14, size=30, seed=1011.0, jag=0.05, jag_size=34), one(0), cell=3.0)


def t10_hill_end(g, w, h):
    e = env([(0, 5), (12, 3.5), (24, 1.5), (32, 0.4)])
    terrain(g, w, ridge_h(e, 4096, rough=0.14, size=30, seed=1017.0), one(0), cell=2.0)


def _column(g, x, top, y=0.0):
    g.box(x - 2.1, x + 2.1, y - 2.1, y + 2.1, 0, 1.2, 0)                         # the base
    g.cone((x, y, 1.2), 1.45, 1.25, top - 1.2, 0, seg=10, smooth=True)
    g.box(x - 2.0, x + 2.0, y - 2.0, y + 2.0, top, top + 1.4, 0)                 # the capital


def t10_columns(g, w, h):
    _column(g, 5, 17)
    _column(g, 15, 17)
    g.box(2.4, 17.6, -2.2, 2.2, 18.4, 21.0, 0)                                   # the piece of entablature they still carry
    _column(g, 27, 11.5)                                                         # a broken one
    g.cone((34.5, -3, 1.3), 1.4, 1.4, 5.5, 0, seg=10, smooth=True, rot=0.0, sy=1.0)
    g.box(31, 39, -5, -1, 0, 1.3, 0)                                             # a fallen drum on its plinth


def _umbrella(g, x, h, rx, seed, lean=0.0):
    top = (x + lean, 0, h * 0.66)
    g.tube([(x, 0, 0), (x + lean * 0.3, 0, h * 0.3), top], [1.1, 0.9, 0.7], 1, seg=6)
    for s in (-1, 1):
        g.tube([top, (top[0] + s * rx * 0.5, 0, h * 0.78)], [0.6, 0.4], 1, seg=5)
    canopy(g, top[0], h * 0.84, rx, h * 0.16, seed, m=0, n=11)


def t10_pines(g, w, h):
    _umbrella(g, 13, 27, 12.0, 1021, lean=1.5)
    _umbrella(g, 31, 22, 10.0, 1023, lean=-1.0)


def t10_pine(g, w, h):
    _umbrella(g, 12, 20, 10.5, 1031, lean=0.8)


def t10_cypress(g, w, h):
    for x, hh, r in ((3.5, 19, 2.4), (9.5, 15, 2.1)):
        g.sphere((x, 0, hh * 0.48), 1.0, 0, scale=(r, r, hh * 0.5), seg=10, rings=8)


CLOUD_SUN = (-0.85, -0.3, 0.3)
el(10, "bay", (24, 27), t10_bay, BACK, sun_e=3.2, amb=0.28)
el(10, "end", (32, 27), t10_end, BACK, sun_e=3.2, amb=0.28)
el(10, "town", (112, 31), t10_town, LOW, sun_e=3.0, amb=0.4)
el(10, "hills", (256, 15), t10_hills, (-0.8, 0.3, 0.35), sun_e=3.0, amb=0.3)
el(10, "hill_end", (32, 7), t10_hill_end, (-0.8, 0.3, 0.35), sun_e=3.0, amb=0.3)
el(10, "columns", (40, 22), t10_columns, BACK, sun_e=3.2, amb=0.28)
el(10, "pines", (44, 29), t10_pines, LOW, sun_e=3.0, amb=0.3)
el(10, "pine", (24, 22), t10_pine, LOW, sun_e=3.0, amb=0.3)
el(10, "cypress", (12, 20), t10_cypress, LOW, sun_e=3.0, amb=0.3)
el(10, "cum_a", (104, 16), lambda g, w, h: cloud(g, w, h, seed=1041, n=10), CLOUD_SUN, amb=0.3)
el(10, "cum_b", (72, 16), lambda g, w, h: cloud(g, w, h, seed=1047, n=7), CLOUD_SUN, amb=0.3)
el(10, "cum_c", (48, 8), lambda g, w, h: cloud(g, w, h, seed=1053, n=5), CLOUD_SUN, amb=0.3)
