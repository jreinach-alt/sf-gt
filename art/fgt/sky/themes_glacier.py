"""themes_glacier.py — circuit 7, ICE MIRROR: the horizon's recipe (compose side).

Crisp twilight: indigo overhead, cold blue down to a thin band of rose and
apricot on the horizon (the gradient). The Horn — one leaning peak, its west
face pink with the last light, its east face blue — is dead ahead when the
car heads north or south (x = 128); when it heads east or west (x = 384) the
range drops to a saddle and a thin moon hangs over it. The far shore is a low
dark line of pines with a lit cabin or two; the first stars are out. No
cloud, no near trees: the lake is open. Registered as themes.PAINT[7].
"""
import numpy as np

from themes import HZ, PAINT, far_plain, flat, stars


def paint7(c):
    # --- the far lake, paling to the sky on the horizon ----------------------------
    far_plain(c)
    # --- the range and the Horn ------------------------------------------------------
    peach, rose, lilac = (31, 25, 23), (28, 18, 20), (19, 16, 24)
    blue, blue_d = (12, 15, 25), (8, 11, 21)
    plum, dusk = (11, 8, 16), (6, 6, 13)
    peaks = {0: [(0.20, blue_d), (0.40, blue), (0.58, lilac), (0.80, rose), (2.0, peach)],
             1: [(0.40, dusk), (2.0, plum)]}
    # only the summits still hold the light: the shade deepens down the slope
    for x, fl in ((0, False), (256, True)):
        c.el("range", x, base=HZ + 1, ramps=peaks, flip=fl, clean=1,
             bias=lambda X, Y: -0.60 * np.clip((Y - 6.0) / 20.0, 0.0, 1.0))
    c.el("horn", 84, base=HZ + 1, ramps=peaks, clean=1,
         bias=lambda X, Y: -0.60 * np.clip((Y - 9.0) / 24.0, 0.0, 1.0))
    # two crags of their own stand on the range's mirror lines
    c.el("tooth", 232, base=HZ + 1, ramps=peaks, clean=1,
         bias=lambda X, Y: -0.60 * np.clip((Y - 9.0) / 16.0, 0.0, 1.0))
    c.el("spur", 486, base=HZ + 1, ramps=peaks, clean=1,
         bias=lambda X, Y: -0.60 * np.clip((Y - 8.0) / 12.0, 0.0, 1.0))
    # --- the far shore: pines, a lit cabin either side of the Horn ---------------------
    wood = {0: flat((3, 5, 9)), 1: flat((3, 5, 9))}
    c.strip("shore", 0, 512, 64, base=HZ + 4, ramps=wood)
    cabin = {0: flat((17, 19, 27)), 1: flat((6, 5, 10)), 3: flat((31, 26, 12))}
    c.el("cabin", 196, base=HZ + 4, ramps=cabin, despeckle=False)
    c.el("cabin", 428, base=HZ + 4, ramps=cabin, flip=True, despeckle=False)
    # --- a thin moon over the saddle, and the first stars --------------------------------
    yy, xx = np.mgrid[0:12, 0:12]
    full = (xx + 0.5 - 6.0) ** 2 + (yy + 0.5 - 6.0) ** 2 <= 5.5 ** 2
    bite = (xx + 0.5 - 8.2) ** 2 + (yy + 0.5 - 5.2) ** 2 <= 5.3 ** 2
    c.mask(396, 28, full & ~bite, (31, 30, 26))
    stars(c, 707, 44, (29, 30, 31), (15, 17, 25))


PAINT[7] = paint7
