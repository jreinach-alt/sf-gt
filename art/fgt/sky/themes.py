"""themes.py — the recipe for each theme's panorama (compose.py side).

PAINT[t](c) draws theme t on a compose.Canvas, back to front. Colours are
5-bit (r, g, b). A ramp is [(upper_shade, colour), ...]: a rendered surface
whose white-light shading is below the first bound takes the first colour,
and so on; `ramps` maps the render's material classes (0, 1, 2 diffuse,
3 = emitters) to ramps.

Panorama coordinates: x 0..511 (the near layer shows x = 128 dead ahead at
heading 0 and 180, x = 384 at 90 and 270; the far band, which holds
nothing now, turns at half that rate), y = scanline. Camera d (2026-11-23):
the sky band is lines 0..71, the geometric horizon line 57. Lines 0..23 are the HUD strip and stay empty;
everything else is the near layer (lines 24..71), so the clouds and moons that
had a far layer of their own (lines 24..47 under the old 96-line band) now sit
in the near layer's sky, painted first so the horizon scenery stands in front
of them. The scenery itself kept its place against the horizon: every
element is 24 lines higher than under the old camera, as the horizon is.
"""
import numpy as np

PAINT = {}
HZ = 57                   # the geometric horizon (tools/fgt/geometry.py Y_H)
SEAM = 72                 # the sky band's end (geometry.py SEAM)


class Lcg:
    def __init__(self, seed):
        self.s = seed & 0x7FFFFFFF

    def n(self, m):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return (self.s >> 16) % m


def flat(col):
    return [(2.0, col)]


def ground_strip(c, y0, blend=True):
    """The far ground: the lowest lines are CLEAR (playtest 1, the seam haze).
    The engine puts BG2 and the backdrop in colour math there and adds the
    haze, so the strip is the haze itself, a different colour on every line
    (tools/fgt/sky_convert.py add_haze), and whatever stands in it fogs with
    it. It was one flat paint — the floor's far-edge colour — and read as a
    painted stripe. (`blend` used to checker the line above into that paint;
    the haze is continuous across the strip's top, so there is nothing to
    dither into, and a checker of clear pixels would take the strip's add.)"""
    c.clear(0, y0, np.ones((SEAM - y0, c.lo.shape[1]), bool))
    return c.far_ground()


def far_plain(c, bands=((2, 0.62), (4, 0.30))):
    """The ground between the horizon and the far-ground strip: the floor's
    far-edge colour, paling toward the sky colour that sits on the horizon —
    [(lines, fraction of the way to the sky colour), ...] from line 81 down."""
    g, sky = c.far_ground(), c.sky_at(HZ - 1)
    cols = [(n, tuple(int(round(g[i] + (sky[i] - g[i]) * t)) for i in range(3))) for n, t in bands]
    y = banded(c, HZ, cols)
    return ground_strip(c, y)


def banded(c, y0, bands):
    """Horizontal colour bands from line y0: [(lines, colour), ...], with a
    one-line checker where two bands meet."""
    y = y0
    for i, (n, col) in enumerate(bands):
        c.rows(y, [col] * n)
        if i:
            c.dither_row(y, bands[i - 1][1], phase=y & 1, period=2)
        y += n
    return y


def stars(c, seed, cells, bright, dim, skip=()):
    """One star per chosen 8x8 cell of the sky, from a small set of
    in-cell positions, so the whole field costs a handful of tiles."""
    r = Lcg(seed)
    spots = ((1, 2), (5, 1), (3, 5), (6, 6), (2, 6))
    for ty in (3, 4, 5):
        for tx in range(64):
            pick = r.n(100)
            k = r.n(len(spots))
            b = r.n(5) == 0
            if pick >= cells or (tx, ty) in skip:
                continue
            x, y = tx * 8 + spots[k][0], ty * 8 + spots[k][1]
            if (c.lo[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] >= 0).any():
                continue                      # a star never shares a cell
            c.px(x, y, bright if b else dim)


def petals(c, seed, cells, col_a, col_b):
    """Blossom on the air: one two-pixel petal per chosen empty 8x8 cell of
    the near layer's sky, from a few in-cell positions (a handful of tiles)."""
    r = Lcg(seed)
    spots = ((1, 1), (4, 5), (5, 2))
    for ty in (3, 4, 5):
        for tx in range(64):
            pick, k, b = r.n(100), r.n(len(spots)), r.n(2)
            if pick >= cells or (c.lo[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] >= 0).any():
                continue
            x, y = tx * 8 + spots[k][0], ty * 8 + spots[k][1]
            c.px(x, y, col_b if b else col_a)
            c.px(x + 1, y + 1, col_a)


# =============================================================================
# 0  SUNSET BAY — the sun going down into the sea, a palm headland behind you
# =============================================================================
def paint0(c):
    # --- sky: evening stratus lit from beneath ---------------------------
    cl = {0: [(0.20, (8, 4, 12)), (0.42, (14, 6, 13)), (0.62, (22, 9, 12)),
              (0.82, (29, 15, 10)), (2.0, (31, 24, 14))]}
    # (copies sit on the 8-px grid at the same height modulo 8, so a flipped
    # copy reuses the first one's tiles)
    c.el("cloud_a", 16, y=24, ramps=cl)
    c.el("cloud_b", 208, y=26, ramps=cl)
    c.el("cloud_c", 152, y=40, ramps=cl)
    c.el("cloud_a", 320, y=32, ramps=cl, flip=True)
    c.el("cloud_c", 264, y=24, ramps=cl, flip=True)
    c.el("cloud_b", 448, y=26, ramps=cl, flip=True)

    # --- near layer: the sea ----------------------------------------------------
    sun_core, sun_rim, sun_low = (31, 30, 21), (31, 25, 11), (29, 17, 9)
    c.disc(128.0, float(HZ), 12.0, sun_rim, clip_below=HZ)
    c.disc(128.0, float(HZ), 10.0, sun_core, clip_below=HZ)
    c.el("cloud_c", 104, y=42, ramps={0: [(0.5, (17, 7, 13)), (2.0, (24, 10, 12))]})   # a bar of cloud across the sun
    sea_end = banded(c, HZ, [(2, (26, 14, 10)), (2, (20, 10, 12)), (3, (14, 7, 12)), (5, (9, 5, 11))])
    # the sun's road on the water: dashes that break up and spread as they
    # come toward the camera, mirror-symmetric about x = 128
    for i in range(sea_end - HZ):
        y = HZ + i
        half = 10 + i
        run, gap = (half, 0) if i < 2 else (5 - min(3, i // 3), 1 + i // 3)
        x = (i * 3) % (run + gap) - run + 1 if i >= 2 else 0
        while x < half:
            for dx in range(max(0, x), min(half, x + run)):
                col = sun_core if (i < 3 and dx < 8 - 2 * i) else sun_rim if (dx < half - 4 and i < 8) else sun_low
                c.px(128 + dx, y, col)
                c.px(127 - dx, y, col)
            x += run + gap
    ground_strip(c, sea_end)

    # --- near layer: the land (centred on x = 384) ------------------------------
    far = {0: [(0.52, (17, 8, 13)), (2.0, (23, 11, 13))]}
    mid = {0: [(0.52, (11, 5, 11)), (2.0, (18, 8, 11))]}
    near = {0: flat((9, 4, 9))}
    sil = {0: flat((5, 2, 7)), 1: flat((5, 2, 7))}
    c.el("far_land", 192, base=HZ + 1, ramps=far, clean=2)
    c.el("lighthouse", 196, base=HZ, ramps={0: flat((11, 5, 11)), 1: flat((11, 5, 11)),
                                           3: flat(sun_core)})
    c.el("rocks", 32, base=HZ + 3, ramps=mid, clean=1)
    c.el("rocks", 56, base=HZ + 2, ramps=far, flip=True, crop=(0, 0, 20, 12), clean=1)
    c.el("sail", 168, base=HZ + 4, ramps={0: flat((11, 5, 11)), 1: flat((5, 2, 7))})
    c.el("mid_land", 256, base=HZ + 3, ramps=mid, clean=2)
    for x, name, base, fl in ((296, "palm_b", 58, False), (328, "palm_a", 58, False),
                              (376, "palm_c", 58, True), (400, "palm_a", 58, True),
                              (440, "palm_b", 58, True), (472, "palm_c", 58, False)):
        c.el(name, x, base=base, ramps=sil, flip=fl, alpha=0.4)
    c.el("near_land", 288, base=HZ + 6, ramps=near, clean=2)


PAINT[0] = paint0


# =============================================================================
# 1  PINE RIDGE — snow peaks over forested ridges, pines close by
# =============================================================================
def paint1(c):
    cl = {0: [(0.52, (18, 22, 30)), (0.78, (25, 28, 31)), (2.0, (31, 31, 31))]}
    c.el("cum_a", 16, y=24, ramps=cl)
    c.el("cum_c", 160, y=32, ramps=cl)
    c.el("cum_b", 224, y=24, ramps=cl)
    c.el("cum_a", 328, y=32, ramps=cl, flip=True)
    c.el("cum_c", 296, y=24, ramps=cl, flip=True)
    c.el("cum_b", 464, y=24, ramps=cl, flip=True)

    # the range, the forested ridges below it and their mirror image: the far
    # mountains are symmetric about x = 0 and x = 256 (where they are lowest),
    # which halves what they cost; the trees in front are not
    peaks = {0: [(0.50, (20, 24, 31)), (2.0, (31, 31, 31))],
             1: [(0.42, (11, 14, 22)), (2.0, (16, 19, 26))]}
    ra = {0: [(0.45, (7, 14, 17)), (2.0, (9, 17, 19))]}
    rb = {0: [(0.45, (4, 10, 11)), (2.0, (5, 13, 12))]}
    for x, fl in ((0, False), (256, True)):
        c.el("peaks_a", x, base=HZ + 5, ramps=peaks, flip=fl, clean=1)
        c.el("ridge_a", x, base=HZ + 7, ramps=ra, flip=fl, clean=1)
        c.el("ridge_b", x, base=HZ + 11, ramps=rb, flip=fl, clean=1)
    ground_strip(c, 68, blend=False)
    pn = {0: [(0.28, (2, 6, 5)), (0.58, (3, 10, 6)), (2.0, (6, 14, 7))], 1: flat((2, 6, 5))}
    c.el("cabin", 232, base=68, ramps={0: [(0.5, (20, 24, 31)), (2.0, (31, 31, 31))],
                                       1: [(0.5, (8, 5, 5)), (2.0, (13, 8, 5))],
                                       3: flat((31, 27, 12))})
    c.strip("pines", 16, 144, 64, base=68, ramps=pn)
    c.strip("pines", 304, 432, 64, base=68, ramps=pn)
    c.el("pine_tall", 176, base=68, ramps=pn)
    c.el("pine_tall", 472, base=68, ramps=pn, flip=True)


PAINT[1] = paint1


# =============================================================================
# 2  NEON HARBOR — the lit city across the water, the bridge and the docks
# =============================================================================
def paint2(c):
    neon = [(0.37, (31, 8, 20)), (0.62, (31, 5, 5)), (0.87, (10, 26, 29)), (2.0, (31, 25, 10))]
    dark, dark2, steel = (2, 2, 6), (3, 3, 9), (5, 9, 13)
    # --- sky: moon, stars, thin cloud --------------------------------------
    c.el("moon", 368, y=24, ramps={0: [(0.22, (5, 4, 11)), (0.55, (21, 21, 27)), (2.0, (31, 31, 29))],
                                  1: [(0.22, (5, 4, 11)), (2.0, (21, 21, 27))]})
    nc = {0: [(0.5, (3, 2, 8)), (2.0, (6, 4, 12))]}
    c.el("ncloud_a", 152, y=36, ramps=nc)
    c.el("ncloud_b", 24, y=38, ramps=nc)
    c.el("ncloud_a", 336, y=28, ramps=nc, flip=True)
    c.el("ncloud_b", 440, y=38, ramps=nc, flip=True)
    stars(c, 77, 34, (31, 31, 29), (14, 14, 23))

    # --- near layer: the water, with the lights lying on it -------------------------
    shore = 56
    yel, cyan, mag = neon[3][1], neon[2][1], neon[0][1]
    water_end = banded(c, shore, [(1, (9, 4, 14)), (3, (4, 3, 10)), (9, (2, 2, 7))])
    # three reflection tiles (and plain water), dealt out along the shore: the
    # streaks stay on the 8-px grid so the whole waterfront costs four tiles
    streaks = (((2, yel, (0, 1, 2, 3, 5, 6, 8)),),
               ((5, cyan, (0, 1, 2, 4, 6, 9)),),
               ((1, mag, (0, 1, 3)), (6, yel, (1, 2, 3, 4, 6, 7, 10))))
    r = Lcg(909)
    for tx in range(64):
        k = r.n(7)
        if k < 3:
            for dx, col, ys in streaks[k]:
                for dy in ys:
                    c.px(tx * 8 + dx, shore + 1 + dy, col)
    ground_strip(c, water_end)

    # --- near layer: the far shore ---------------------------------------------------
    # (the far skyline is one 128-px piece, mirrored about the bridge's centre
    # and about the city's, so the bridge's two halves stay tile-identical)
    cf = {0: flat((7, 4, 14)), 1: flat((5, 3, 11))}
    for x, fl in ((0, False), (128, True), (256, False), (384, True)):
        c.el("city_far", x, base=shore, ramps=cf, flip=fl)
    cn = {0: flat(dark), 1: flat(dark2), 3: neon}
    c.el("city_near", 24, base=shore, ramps=cn, despeckle=False)
    c.el("bridge", 288, base=HZ + 7, ramps={0: flat((11, 5, 15)), 1: flat(dark2), 3: neon},
         alpha=0.3, despeckle=False)
    # --- near layer: the working quay -------------------------------------------------
    c.el("sheds", 448, base=HZ + 5, ramps={0: flat(dark), 1: flat(dark2), 2: flat(steel), 3: neon},
         despeckle=False)
    c.el("ship", 336, base=HZ + 9, ramps={0: flat((13, 4, 7)), 1: flat(dark2), 2: flat(steel), 3: neon},
         despeckle=False)
    kr = {0: flat(dark), 1: flat(dark2), 3: neon}
    c.el("crane", 248, base=HZ + 5, ramps=kr, flip=True, alpha=0.35, despeckle=False)
    c.el("crane", 456, base=HZ + 5, ramps=kr, alpha=0.35, despeckle=False)
    c.el("crane", 488, base=HZ + 5, ramps=kr, alpha=0.35, despeckle=False)


PAINT[2] = paint2


# =============================================================================
# 3  RED MESA — buttes, a stone arch and far tablelands under a noon sky
# =============================================================================
def paint3(c):
    # --- sky: fair-weather cumulus --------------------------------------------
    cl = {0: [(0.55, (21, 25, 30)), (0.8, (27, 29, 31)), (2.0, (31, 31, 31))]}
    c.el("dcl_a", 40, y=26, ramps=cl)
    c.el("dcl_c", 152, y=40, ramps=cl)
    c.el("dcl_b", 208, y=28, ramps=cl)
    c.el("dcl_a", 304, y=34, ramps=cl, flip=True)
    c.el("dcl_c", 408, y=24, ramps=cl, flip=True)
    c.el("dcl_b", 456, y=36, ramps=cl, flip=True)

    # --- near layer: tablelands in two distances (mirrored about x = 0 / 256) -------
    far_plain(c)
    D, M, L, B = (10, 4, 6), (20, 9, 6), (29, 14, 7), (24, 11, 7)
    T, TL = (22, 11, 8), (27, 16, 10)
    mf = {0: flat((20, 15, 19)), 1: flat((24, 18, 20))}
    mm = {0: [(0.42, (19, 11, 14)), (2.0, (24, 15, 15))], 1: [(0.5, (24, 15, 15)), (2.0, (27, 19, 17))]}
    for x, fl in ((0, False), (256, True)):
        c.el("mesa_far", x, base=HZ + 1, ramps=mf, flip=fl, clean=1)
        c.el("mesa_mid", x, base=HZ + 3, ramps=mm, flip=not fl, clean=1)
    # --- near layer: the buttes, the spires and the arch ----------------------------
    rock = {0: [(0.28, D), (0.6, M), (2.0, L)],
            2: [(0.28, D), (0.6, M), (2.0, B)],
            1: [(0.45, D), (0.84, T), (2.0, TL)]}
    c.el("butte_a", 24, base=HZ + 5, ramps=rock)
    c.el("spire", 152, base=HZ + 4, ramps=rock)
    c.el("butte_b", 208, base=HZ + 4, ramps=rock, flip=True)
    c.el("arch", 328, base=HZ + 5, ramps=rock)
    c.el("butte_c", 408, base=HZ + 5, ramps=rock)
    c.el("hoodoos", 264, base=HZ + 5, ramps=rock)
    c.el("hoodoos", 112, base=HZ + 5, ramps=rock, flip=True)
    c.el("spire", 472, base=HZ + 4, ramps=rock, flip=True)
    cac = {0: [(0.5, (3, 7, 5)), (2.0, (6, 11, 6))]}
    for x, fl in ((96, False), (192, True), (304, False), (384, True)):
        c.el("cactus", x, base=64, ramps=cac, flip=fl, alpha=0.4)


PAINT[3] = paint3


# =============================================================================
# 4  SAKURA RING — a pagoda among blossom at dusk, a full moon rising
# =============================================================================
def paint4(c):
    # --- sky: the moon, and thin cloud still holding the afterglow ------------
    c.el("moon", 120, y=24, ramps={0: [(0.3, (20, 14, 20)), (0.62, (29, 24, 25)), (2.0, (31, 30, 27))],
                                   1: [(0.62, (24, 18, 22)), (2.0, (29, 24, 25))]})
    dc = {0: [(0.25, (9, 6, 15)), (0.55, (17, 9, 16)), (2.0, (28, 16, 18))]}
    c.el("dcloud_a", 184, y=34, ramps=dc)
    c.el("dcloud_b", 24, y=38, ramps=dc)
    c.el("dcloud_a", 336, y=26, ramps=dc, flip=True)
    c.el("dcloud_b", 448, y=30, ramps=dc, flip=True)

    # --- near layer -------------------------------------------------------------------
    far_plain(c)
    hill_d, hill_l = (9, 7, 16), (13, 10, 20)
    trunk, lamp = (5, 3, 7), (31, 27, 15)
    p_d, p_m, p_l = (17, 7, 14), (26, 14, 20), (31, 23, 26)
    hills = {0: [(0.45, hill_d), (2.0, hill_l)]}
    c.el("hills", 0, base=HZ + 2, ramps=hills, clean=1)
    c.el("hills", 256, base=HZ + 2, ramps=hills, flip=True, clean=1)
    petals(c, 41, 16, p_m, p_l)
    row = {0: [(0.38, p_d), (0.68, (22, 11, 18)), (2.0, p_m)], 1: flat(trunk)}
    c.strip("sakura_row", 0, 512, 64, base=HZ + 5, ramps=row)
    red = {0: [(0.4, (13, 3, 5)), (2.0, (21, 6, 6))], 1: flat(trunk)}
    pg = {0: red[0], 1: [(0.4, trunk), (2.0, hill_d)], 2: flat(hill_l), 3: flat(lamp)}
    c.el("pagoda", 108, base=HZ + 6, ramps=pg)              # centred on x = 128
    c.el("gate", 368, base=HZ + 7, ramps=red, alpha=0.4)    # centred on x = 384
    c.el("footbridge", 292, base=HZ + 9, ramps=red, alpha=0.35)
    bl = {0: [(0.42, p_d), (0.70, p_m), (2.0, p_l)], 1: flat(trunk)}
    c.el("sakura_a", 32, base=HZ + 9, ramps=bl)
    c.el("sakura_b", 168, base=HZ + 9, ramps=bl)
    c.el("sakura_a", 232, base=HZ + 9, ramps=bl, flip=True)
    c.el("sakura_b", 416, base=HZ + 9, ramps=bl, flip=True)
    c.el("sakura_a", 456, base=HZ + 9, ramps=bl)
    for x in (88, 152, 280, 352, 408):
        c.el("lantern", x, base=HZ + 8, ramps={1: flat(trunk), 3: flat(lamp)})


PAINT[4] = paint4


# =============================================================================
# 5  GRAND CIRCUIT — grandstands, control tower and floodlights under a dawn sky
# =============================================================================
def paint5(c):
    # --- sky: heavy cloud catching the first light from below --------------
    st = {0: [(0.13, (8, 7, 13)), (0.32, (13, 9, 15)), (0.54, (20, 10, 14)),
              (0.76, (28, 16, 11)), (2.0, (31, 26, 15))]}
    c.el("storm_a", 8, y=24, ramps=st)
    c.el("storm_b", 152, y=32, ramps=st)
    c.el("storm_c", 248, y=24, ramps=st)
    c.el("storm_a", 304, y=24, ramps=st, flip=True)
    c.el("storm_c", 208, y=40, ramps=st, flip=True)
    c.el("storm_b", 432, y=32, ramps=st, flip=True)

    # --- near layer -----------------------------------------------------------------
    far_plain(c)
    hills = {0: [(0.5, (9, 9, 16)), (2.0, (13, 12, 19))]}
    c.el("hills", 0, base=HZ + 2, ramps=hills, clean=1)
    c.el("hills", 256, base=HZ + 2, ramps=hills, flip=True, clean=1)
    lampc, red, yel, blue = (31, 31, 25), (26, 9, 7), (28, 23, 9), (10, 14, 24)
    dk, md, lt = (7, 8, 12), (16, 17, 20), (25, 25, 26)
    built = {0: [(0.35, dk), (0.7, md), (2.0, lt)], 1: [(0.5, md), (2.0, lt)], 2: flat(dk),
             3: [(0.37, blue), (0.62, yel), (0.87, red), (2.0, lampc)]}
    bal = {0: [(0.42, (19, 6, 7)), (2.0, red)], 1: [(0.42, (22, 18, 12)), (2.0, lampc)], 2: flat(dk)}
    c.el("balloon", 320, y=26, ramps=bal)
    c.el("balloon", 400, y=34, ramps=bal, flip=True)
    c.el("balloon", 264, y=34, ramps=bal)
    c.el("wheel", 464, base=HZ + 3, ramps={0: flat(md), 1: flat(dk), 3: flat(lampc)},
         alpha=0.3, despeckle=False)
    tr = {0: [(0.3, (3, 6, 6)), (0.6, (4, 9, 7)), (2.0, (7, 13, 8))], 1: flat((3, 5, 5))}
    c.strip("trees", 0, 512, 64, base=HZ + 5, ramps=tr)
    stand = dict(built)
    stand[1] = flat(red)
    c.el("stand", 24, base=HZ + 10, ramps=stand, despeckle=False)
    c.el("stand", 120, base=HZ + 10, ramps=stand, despeckle=False)
    c.el("tower", 216, base=HZ + 10, ramps=built, despeckle=False)
    c.el("pits", 296, base=HZ + 9, ramps=built, despeckle=False)
    c.el("gantry", 432, base=HZ + 10, ramps=built, despeckle=False)
    for x in (8, 248, 280, 424, 496):
        c.el("mast", x, base=HZ + 9, ramps=built, alpha=0.4, despeckle=False)


PAINT[5] = paint5


# (new tracks) circuits 6..10: one module per new theme — themes_<name>.py,
# registering itself here — so the five can be made side by side; a theme
# whose module is not written yet is simply absent
import importlib as _importlib                                   # noqa: E402
for _n in ("airport", "oldtown", "autumn", "dam", "glacier"):
    try:
        _importlib.import_module("themes_" + _n)
    except ModuleNotFoundError as _e:
        if _e.name != "themes_" + _n:
            raise
