"""themes_oldtown.py — circuit 10, SEVEN ARCHES: the horizon's recipe (compose side).

Golden hour over an old town: amber and cream, the shadows blue. The ruined
aqueduct is the heading reference — its seven arches stand against the bright
sky dead ahead when the car heads east or west (x = 384: the colonnade
straight looks at it), clear of the hills so the sky shows through every arch
and every bay is the same three columns of tiles. A quarter turn away
(x = 128, north and south) the hill town sits in haze: the duomo's green dome,
the campanile, roofs. Columns, umbrella pines and cypresses stand close by in
near silhouette and cover the panorama's seams. Registered as themes.PAINT[10].
"""
from themes import HZ, PAINT, far_plain


def paint10(c):
    # --- sky: cumulus lit from the low sun, their undersides the sky's own blue ---
    cu = {0: [(0.34, (14, 14, 21)), (0.58, (21, 18, 21)), (0.84, (28, 23, 18)), (2.0, (31, 29, 21))]}
    c.el("cum_a", 16, y=24, ramps=cu)
    c.el("cum_c", 144, y=24, ramps=cu)
    c.el("cum_b", 200, y=24, ramps=cu, flip=True)
    c.el("cum_c", 304, y=24, ramps=cu, flip=True)
    c.el("cum_a", 392, y=24, ramps=cu, flip=True)
    # --- the far ground; hills in blue haze behind the town only -------------------
    far_plain(c)
    hz = {0: [(0.5, (18, 17, 22)), (2.0, (22, 20, 22))]}
    c.el("hills", 0, base=HZ + 2, ramps=hz, clean=1)
    c.el("hill_end", 256, base=HZ + 2, ramps=hz, clean=1)
    c.el("hill_end", 480, base=HZ + 2, ramps=hz, flip=True, clean=1)
    # --- the hill town, in haze ----------------------------------------------------
    town = {0: [(0.42, (17, 15, 19)), (0.78, (24, 20, 18)), (2.0, (29, 25, 19))],
            1: [(0.5, (19, 13, 13)), (2.0, (25, 16, 11))],
            2: [(0.5, (13, 17, 17)), (2.0, (19, 23, 19))]}
    c.el("town", 72, base=HZ + 4, ramps=town, despeckle=False)
    # --- the aqueduct: seven bays and the ruined end ----------------------------------
    stone = {0: [(0.48, (9, 8, 14)), (0.64, (13, 12, 17)), (0.84, (24, 17, 12)), (2.0, (31, 26, 16))],
             1: [(0.48, (9, 8, 14)), (0.64, (13, 12, 17)), (0.84, (25, 18, 12)), (2.0, (31, 27, 17))]}
    for k in range(7):
        c.el("bay", 288 + 24 * k, base=HZ + 7, ramps=stone, despeckle=False)
    c.el("end", 456, base=HZ + 7, ramps=stone, despeckle=False)
    # --- close by: columns, umbrella pines, cypresses ------------------------------------
    green = {0: [(0.36, (5, 9, 9)), (0.7, (9, 14, 9)), (2.0, (16, 18, 9))], 1: [(2.0, (8, 6, 8))]}
    c.el("columns", 224, base=HZ + 8, ramps=stone, despeckle=False)
    c.el("pines", 248, base=HZ + 10, ramps=green, despeckle=False)
    c.el("pines", 488, base=HZ + 10, ramps=green, flip=True, despeckle=False)
    c.el("pine", 0, base=HZ + 9, ramps=green, despeckle=False)
    c.el("cypress", 48, base=HZ + 8, ramps=green, despeckle=False)
    c.el("cypress", 196, base=HZ + 8, ramps=green, flip=True, despeckle=False)


PAINT[10] = paint10
