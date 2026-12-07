"""themes_dam.py — circuit 9, GREYWALL DAM: the horizon's recipe (compose side).

Cold bright mountain light under a clean high blue. The one landmark is the
great pale dam wall between its two dark valley sides, dead ahead when the
car heads south down the spillway bridge or north up the east shore road
(x = 128). The other way (x = 384, the causeway and the dam's east end)
there is no wall: layered ranges going pale into mist, a horn standing over
them, low cloud lying in the valleys. Greyer and mistier than PINE RIDGE's
green alpine day, and no trees. Registered as themes.PAINT[9].
"""
from themes import HZ, PAINT, far_plain, flat


def paint9(c):
    far_plain(c)
    mist, mist_d = (24, 26, 28), (21, 24, 27)
    # --- the ranges: far and pale, nearer and bluer, mist between them ---------------
    far = {0: [(0.42, (15, 19, 25)), (2.0, (18, 22, 27))]}
    mid = {0: [(0.42, (10, 14, 20)), (2.0, (13, 17, 23))]}
    for x, fl in ((0, False), (256, True)):
        c.el("far", x, base=HZ + 1, ramps=far, flip=fl, clean=1)
    c.rows(HZ - 5, [mist_d] * 2 + [mist] * 4)
    c.dither_row(HZ - 6, mist_d, phase=0, period=2)
    for x, fl in ((0, False), (256, True)):
        c.el("mid", x, base=HZ + 3, ramps=mid, flip=fl, clean=1)
    c.rows(HZ, [mist_d] + [mist] * 2)
    c.dither_row(HZ - 1, mist_d, phase=1, period=2)
    # low cloud lying in the valleys (copies on the 8-px grid, mirrored)
    cl = {0: [(0.6, mist_d), (2.0, (28, 29, 30))]}
    c.el("mist_a", 296, y=HZ - 10, ramps=cl)
    c.el("mist_b", 432, y=HZ - 8, ramps=cl)
    c.el("mist_b", 256, y=HZ - 16, ramps=cl, flip=True)
    c.el("mist_a", 392, y=HZ - 2, ramps=cl, flip=True)
    # --- the wall between its valley sides ------------------------------------------------
    w_sh, w_md, w_lt, w_hi = (14, 16, 19), (18, 20, 22), (22, 23, 24), (25, 26, 26)
    wall = {0: [(0.52, w_sh), (0.70, w_md), (0.86, w_lt), (2.0, w_hi)],
            1: flat((30, 30, 29)), 2: flat((7, 9, 13)), 3: flat((31, 31, 31))}
    side = {0: [(0.55, (4, 6, 10)), (0.82, (7, 9, 14)), (2.0, (11, 13, 18))]}
    near = {0: [(0.6, (6, 8, 13)), (2.0, (9, 12, 17))]}
    c.el("near", 288, base=HZ + 5, ramps=near, clean=1, crop=(0, 0, 192, 11))
    c.el("dam", 64, base=HZ + 5, ramps=wall, despeckle=False)
    # the wall's lift joints: a darker line every 16 px, which is what makes it massive
    step = {w_hi: w_lt, w_lt: w_md, w_md: w_sh}
    packed = {(r | (g << 5) | (b << 10)): v for (r, g, b), v in step.items()}
    for x in range(72, 192, 16):
        for y in range(HZ - 22, HZ + 4):
            if int(c.lo[y, x]) in packed:
                c.px(x, y, packed[int(c.lo[y, x])])
    c.el("side", 0, base=HZ + 5, ramps=side, clean=1)
    c.el("side", 144, base=HZ + 5, ramps=side, flip=True, clean=1)
    c.rows(HZ + 3, [mist] * 2)                      # the spray and the mist at the wall's foot
    c.dither_row(HZ + 2, mist, phase=0, period=2, x0=96, x1=160)
    c.el("mist_b", 96, y=HZ - 1, ramps=cl)


PAINT[9] = paint9
