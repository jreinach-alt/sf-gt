"""themes_autumn.py — circuit 8, MAPLE KNOT: the horizon's recipe (compose side).

The sun has just gone down behind the trees: a fiery sky (the gradient: teal
overhead, gold, amber, crimson on the horizon), streaks of cloud lit from
beneath, and a skyline of dark shapes with one lit edge. Landlocked and hot,
where SUNSET BAY is a purple dusk over the sea.

What stands where (x = 128 is dead ahead heading north or south, x = 384
heading east or west — the way all six rows of the knot run):
  x 384  THE VIADUCT, the circuit's one landmark: a long arcade of round
         arches across the view, a goods train on it — what the driver sees
         ahead on every row, and then drives under the shadow of;
  x 128  the sun, low among the trees: it swings through the windscreen in the
         middle of every hairpin; the church and its spire to its left;
  a continuous line of amber crowns over a hedge all the way round, bare
  trees and poplars standing out of it, a barn and two silos.
Registered as themes.PAINT[8].
"""
import numpy as np

from themes import HZ, PAINT, far_plain, flat


def viaduct(c, x0, n, base, col, rim, pitch=16, pier=4, spring=7, deck=4):
    """a round-arched viaduct, drawn pixel by pixel: n arches of `pitch`
    pixels from x0 (a multiple of 8, so every arch is the same two tiles),
    standing on line `base`; piers `pier` wide, the arches spring `spring`
    lines up, `deck` lines of masonry over their crowns; a lit parapet."""
    r = (pitch - pier) // 2
    hh = spring + r + deck
    m = np.ones((hh, n * pitch + pier), dtype=bool)
    for k in range(n):
        ox = k * pitch + pier
        for y in range(hh):
            up = hh - 1 - y                      # lines above the base
            for x in range(pitch - pier):
                dx = x + 0.5 - r
                if up < spring or (up - spring + 0.5) ** 2 + dx * dx < r * r:
                    m[y, ox + x] = False
    c.mask(x0, base - hh, m, col)
    c.rect(x0 - 2, base - hh - 1, x0 + n * pitch + pier + 2, base - hh, rim)
    return base - hh - 1


def paint8(c):
    # --- sky: streaks of cloud, lit from beneath -------------------------------
    cl = {0: [(0.22, (15, 5, 7)), (0.48, (25, 8, 6)), (0.72, (31, 15, 6)), (2.0, (31, 24, 11))]}
    c.el("streak_a", 16, y=31, ramps=cl)
    c.el("streak_b", 200, y=25, ramps=cl)
    c.el("streak_c", 168, y=41, ramps=cl)
    c.el("streak_a", 312, y=39, ramps=cl, flip=True)
    c.el("streak_b", 408, y=25, ramps=cl, flip=True)
    c.el("streak_c", 296, y=33, ramps=cl)
    # --- the sun, down among the trees ------------------------------------------
    core, glow = (31, 31, 22), (31, 25, 9)
    c.disc(128.0, 50.0, 17.0, glow)
    c.disc(128.0, 50.0, 14.0, core)
    c.el("streak_c", 100, y=41, ramps={0: [(0.5, (22, 7, 6)), (2.0, (30, 12, 6))]})   # a bar of cloud across it
    # --- the far fields and the far woods ------------------------------------------
    far_plain(c)
    c.strip("far", 0, 512, 64, base=HZ + 1, ramps={0: [(0.5, (17, 5, 6)), (2.0, (21, 7, 6))]}, clean=1)
    # --- the viaduct, and the train on it ---------------------------------------------
    stone, lit, dark = (11, 4, 5), (30, 15, 6), (6, 2, 4)
    top = viaduct(c, 296, 11, HZ + 3, stone, lit, spring=12)
    for k, (x, wdt) in enumerate(((336, 9), (347, 12), (361, 12), (375, 12), (389, 12))):
        c.rect(x, top - (5 if k == 0 else 4), x + wdt, top, dark)
    c.rect(338, top - 7, 340, top - 5, dark)                    # the engine's chimney
    for i, (dx, dy) in enumerate(((0, 0), (-2, -1), (-4, -1), (-6, -2), (-9, -2), (-12, -3))):
        c.px(338 + dx, top - 8 + dy, (22, 9, 8))                # its smoke, blown back
    # --- the line of trees, and what stands out of it ------------------------------------
    crown = {0: [(0.10, (6, 2, 4)), (0.30, (13, 4, 4)), (0.55, (22, 9, 4)), (2.0, (30, 16, 5))],
             1: flat((6, 2, 4))}
    sil = {0: flat((6, 2, 4)), 1: flat((6, 2, 4))}
    built = {0: [(0.45, (6, 2, 4)), (0.8, (13, 4, 4)), (2.0, (28, 13, 5))],
             1: [(0.5, (6, 2, 4)), (2.0, (20, 8, 5))]}
    c.el("church", 56, base=HZ + 5, ramps=built, despeckle=False)
    c.el("farm", 216, base=HZ + 5, ramps=built, despeckle=False)
    c.el("poplars", 472, base=HZ + 6, ramps=crown)
    c.el("poplars", 176, base=HZ + 6, ramps=crown, flip=True)
    c.strip("trees", 0, 512, 128, base=HZ + 6, ramps=crown)
    for x, name, fl in ((24, "bare_a", False), (104, "bare_b", False), (152, "bare_a", True),
                        (264, "bare_b", True), (280, "bare_a", False), (464, "bare_b", False)):
        c.el(name, x, base=HZ + 7, ramps=sil, flip=fl, alpha=0.3, despeckle=False)


PAINT[8] = paint8
