"""themes_airport.py — circuit 6, RUNWAY 27: the horizon's recipe (compose side).

The big-sky circuit: a clear noon, high thin cloud, two contrails. The control
tower is the one tall thing on the horizon — dead ahead when the car heads
north or south (x = 128) — with the terminal and its parked airliners beside
it; the hangar line, the radar head and the windsock are what the runway and
taxiway Alpha look at (x = 384). Registered as themes.PAINT[6].
"""
from themes import HZ, PAINT, far_plain, flat


def paint6(c):
    # --- sky: cirrus, and two contrails (one-pixel lines: a tile a cell) ------
    ci = {0: [(0.6, (25, 29, 31)), (2.0, (30, 31, 31))]}
    c.el("cirrus_a", 16, y=26, ramps=ci)
    c.el("cirrus_b", 184, y=34, ramps=ci)
    c.el("cirrus_a", 296, y=34, ramps=ci, flip=True)
    c.el("cirrus_b", 432, y=26, ramps=ci, flip=True)
    trail = (29, 31, 31)
    for i in range(72):                       # rising to the right, 1 in 4
        c.px(216 + i, 47 - i // 4, trail)
        if i < 44:
            c.px(60 + i, 44 + i // 4 - 11, trail)
    # --- the far ground and the hills in haze ------------------------------------
    far_plain(c)
    hills = {0: [(0.5, (16, 21, 27)), (2.0, (19, 24, 28))]}
    c.el("hills", 0, base=HZ + 2, ramps=hills, clean=1)
    c.el("hills", 256, base=HZ + 2, ramps=hills, flip=True, clean=1)
    # --- the airfield -------------------------------------------------------------
    dk, sh, cn, wh = (7, 9, 12), (16, 17, 18), (23, 23, 22), (30, 30, 29)
    red, red_d, glass, roof, roof_d = (27, 8, 6), (19, 6, 6), (8, 17, 20), (18, 21, 24), (13, 16, 20)
    built = {0: [(0.38, sh), (0.72, cn), (2.0, wh)], 1: [(0.5, red_d), (2.0, red)], 2: flat(glass),
             3: flat(red)}
    hang = {0: [(0.4, sh), (0.75, cn), (2.0, wh)], 1: [(0.45, roof_d), (2.0, roof)], 2: flat(dk)}
    term = {0: [(0.4, sh), (0.75, cn), (2.0, wh)], 1: [(0.5, sh), (2.0, cn)], 2: flat(glass)}
    jet_t = {0: [(0.45, sh), (0.8, cn), (2.0, wh)], 1: flat((5, 18, 20)), 2: flat(dk)}
    jet_r = dict(jet_t)
    jet_r[1] = flat(red)
    c.el("hangars", 300, base=HZ + 7, ramps=hang, despeckle=False)
    c.el("radar", 432, base=HZ + 7, ramps=built, despeckle=False)
    c.el("sock", 280, base=HZ + 8, ramps=built, despeckle=False)
    c.el("tanks", 464, base=HZ + 8, ramps=built, despeckle=False)
    c.el("terminal", 148, base=HZ + 7, ramps=term, despeckle=False)
    c.el("jet", 164, base=HZ + 10, ramps=jet_t, despeckle=False)
    c.el("jet", 20, base=HZ + 10, ramps=jet_r, flip=True, despeckle=False)
    c.el("tower", 114, base=HZ + 9, ramps=built, despeckle=False)


PAINT[6] = paint6
