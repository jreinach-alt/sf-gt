"""scenes.py — the modelled elements of each theme's horizon (Blender side).

ELEMENTS[theme][name] = {
    "size":  (w, h)   the element's box in SNES pixels (1 unit = 1 px),
    "build": f(g, w, h)   adds the geometry to a skylib.Geo,
    "sun":   direction TO the sun (x right, y away from the camera, z up),
    "sun_e", "amb": lamp and sky strengths, "fill": optional (direction, strength)
}
Material classes 0/1/2 are diffuse (compose.py maps each to a colour ramp by
shading); skylib.E0..E3 are emitters (class 3) at four grey levels.
"""
import math


from skylib import (E0, E1, E2, E3, TAU, Rng, butte, city_blocks, cloud, fbm, knots, palm, pine, quad,
                    ridge_h, round_tree, skyline, streak_cloud, terrain)

ELEMENTS = {}


def env(pts):
    return lambda x: knots(x, pts)


def one(c):
    return lambda p, n: c


def el(theme, name, size, build, sun, sun_e=3.0, amb=0.25, fill=None):
    ELEMENTS.setdefault(theme, {})[name] = dict(size=size, build=build, sun=sun, sun_e=sun_e,
                                                amb=amb, fill=fill)


# =============================================================================
# 0  SUNSET BAY — coast at evening
# =============================================================================
def t0_far_land(g, w, h):
    e = env([(0, 0), (16, 2.5), (56, 7), (104, 11), (150, 8), (196, 15), (236, 23),
             (270, 16), (306, 11), (344, 5), (372, 2), (384, 0)])
    terrain(g, w, ridge_h(e, 4096, rough=0.2, size=30, seed=1.0, jag=0.10, jag_size=40), one(0), cell=3.0)


def t0_mid_land(g, w, h):
    e = env([(0, 0), (14, 3), (44, 7), (84, 12), (124, 8), (162, 14), (204, 10),
             (244, 6), (268, 2.5), (280, 0)])
    terrain(g, w, ridge_h(e, 4096, rough=0.22, size=22, seed=2.0, jag=0.12, jag_size=24), one(0), cell=2.5)


def t0_near_land(g, w, h):
    e = env([(0, 0), (10, 3), (40, 7), (80, 9.5), (120, 7), (160, 10), (190, 5), (208, 0)])
    terrain(g, w, ridge_h(e, 4096, rough=0.2, size=16, seed=3.0, jag=0.10, jag_size=16), one(0), cell=2.5)


def t0_rocks(g, w, h):
    e = env([(0, 0), (4, 3), (9, 9), (13, 5), (18, 2.5), (24, 5.5), (28, 2), (32, 0)])
    terrain(g, w, ridge_h(e, 4096, rough=0.5, size=7, seed=7.0, jag=0.3, jag_size=6), one(0), cell=1.5,
            depth=16)


def t0_lighthouse(g, w, h):
    g.cone((8, 0, 0), 2.2, 1.4, 12, 0, seg=10, smooth=True)
    g.box(6.2, 9.8, -1.8, 1.8, 12, 12.7, 1)                       # gallery
    quad(g, 7, 9, 12.7, 14.7, -1.5, E0)                             # the lamp
    g.cone((8, 0, 14.7), 1.7, 0.0, 1.8, 1, seg=8)                  # cap
    g.box(2, 6.5, -2, 2, 0, 3.2, 1)                                 # keeper's house
    g.box(10, 13, -2, 2, 0, 2.2, 1)


def t0_sail(g, w, h):
    g.box(2, 12, -1, 1, 0, 1.6, 1)                                  # hull
    g.face([(7, 0, 2), (7, 0, 12), (12.5, 0, 2)], 0)                # main sail
    g.face([(6.3, 0, 2.5), (6.3, 0, 10), (2, 0, 2.5)], 0)           # jib


def t0_palm_a(g, w, h):
    palm(g, 13, -1, 24, 0.5, seed=11, flen=0.52, nfr=9)


def t0_palm_b(g, w, h):
    palm(g, 14, -1, 18, -0.35, seed=23, nfr=8, flen=0.56)


def t0_palm_c(g, w, h):
    palm(g, 8, -1, 11, 0.3, seed=37, nfr=7, flen=0.6)


LAND_SUN = (-0.75, 0.45, 0.4)
CLOUD_SUN = (0.35, -0.45, -0.8)
el(0, "far_land", (384, 28), t0_far_land, LAND_SUN, amb=0.2)
el(0, "mid_land", (280, 20), t0_mid_land, LAND_SUN, amb=0.2)
el(0, "near_land", (208, 14), t0_near_land, LAND_SUN, amb=0.2)
el(0, "rocks", (32, 12), t0_rocks, (0.75, 0.45, 0.4), amb=0.2)
el(0, "lighthouse", (16, 18), t0_lighthouse, LAND_SUN, amb=0.2)
el(0, "sail", (16, 14), t0_sail, (0.6, -0.5, 0.5), amb=0.3)
el(0, "palm_a", (32, 32), t0_palm_a, LAND_SUN, amb=0.2)
el(0, "palm_b", (24, 24), t0_palm_b, LAND_SUN, amb=0.2)
el(0, "palm_c", (16, 16), t0_palm_c, LAND_SUN, amb=0.2)
el(0, "cloud_a", (128, 16), lambda g, w, h: streak_cloud(g, w, h, seed=5, n=9), CLOUD_SUN, amb=0.15)
el(0, "cloud_b", (88, 12), lambda g, w, h: streak_cloud(g, w, h, seed=9, n=6), CLOUD_SUN, amb=0.15)
el(0, "cloud_c", (48, 8), lambda g, w, h: streak_cloud(g, w, h, seed=14, n=4), CLOUD_SUN, amb=0.15)


# =============================================================================
# 1  PINE RIDGE — alpine forest by day
# =============================================================================
def snow_cls(line, seed):
    def f(p, n):
        s = line + 5.0 * fbm(p.x, 0.0, 4096, 22, octaves=3, seed=seed)
        return 0 if (p.z > s and n.z > 0.30) else 1
    return f


def t1_peaks_a(g, w, h):
    e = env([(0, 7), (22, 10), (46, 18), (62, 13), (84, 23), (104, 14), (128, 10), (150, 17),
             (170, 11), (196, 20), (218, 12), (240, 8), (256, 7)])
    terrain(g, w, ridge_h(e, 4096, rough=0.55, size=26, seed=21.0, jag=0.22, jag_size=18, peak=0.7),
            snow_cls(11.0, 3.0), cell=2.6, depth=70)


def forest_ridge(g, w, pts, seed, tree_h=(3.0, 5.0), step=3.2, peak=0.62):
    e = env(pts)
    hf = ridge_h(e, 4096, rough=0.2, size=20, seed=seed, peak=peak)
    terrain(g, w, hf, one(0), cell=2.5)
    rng = Rng(int(seed * 10))
    x = 1.0
    while x < w - 1:                                    # a serrated crest of conifers
        hh = rng.r(*tree_h)
        pine(g, x, hf(x, peak) - 1.0, hh + 1.0, hh * 0.36, m=0, m_trunk=0, tiers=2, seg=5, y=60 * peak)
        x += step * rng.r(0.7, 1.3)


def t1_ridge_a(g, w, h):
    forest_ridge(g, w, [(0, 8), (30, 12), (64, 9), (104, 15), (140, 11), (176, 16), (214, 10),
                        (240, 7), (256, 8)], 31.0)


def t1_ridge_b(g, w, h):
    forest_ridge(g, w, [(0, 5), (36, 8), (70, 12), (110, 7), (150, 5), (190, 10), (226, 7), (256, 5)],
                 33.0, tree_h=(4.0, 6.5), step=4.0)


def t1_pines(g, w, h):
    # one 64-px period of the near treeline; trees near the ends are drawn
    # on both sides so the strip tiles
    spec = [(4, 17, 4.6), (13, 23, 5.4), (22, 15, 4.2), (30, 20, 5.0), (39, 26, 5.8), (48, 16, 4.4),
            (56, 21, 5.2)]
    for dx in (-64, 0, 64):
        for i, (x, hh, r) in enumerate(spec):
            pine(g, x + dx, -1, hh, r, m=0, m_trunk=1, tiers=4, seg=7, y=(i % 3) * 4.0, rot=i * 0.9)


def t1_pine_tall(g, w, h):
    pine(g, 12, -1, 42, 9.5, m=0, m_trunk=1, tiers=6, seg=8)


def t1_cabin(g, w, h):
    g.box(4, 24, 0, 12, 0, 6, 1)
    # gable roof: two slopes meeting on a ridge that runs left-right
    g.face([(2, -2, 5.5), (26, -2, 5.5), (26, 6, 11), (2, 6, 11)], 0)
    g.face([(2, 14, 5.5), (26, 14, 5.5), (26, 6, 11), (2, 6, 11)], 0)
    g.box(18, 20.5, 4, 6, 9, 13, 1)                                 # chimney
    for x in (7, 12, 19):
        quad(g, x, x + 2, 2, 4, -0.5, E0)


DAY_SUN = (-0.55, -0.45, 0.7)
PEAK_SUN = (-0.8, -0.05, 0.6)
el(1, "peaks_a", (256, 36), t1_peaks_a, PEAK_SUN, sun_e=3.4, amb=0.22)
el(1, "ridge_a", (256, 24), t1_ridge_a, DAY_SUN, sun_e=3.0, amb=0.3)
el(1, "ridge_b", (256, 20), t1_ridge_b, DAY_SUN, sun_e=3.0, amb=0.3)
el(1, "pines", (64, 28), t1_pines, DAY_SUN, sun_e=3.0, amb=0.25)
el(1, "pine_tall", (24, 44), t1_pine_tall, DAY_SUN, sun_e=3.0, amb=0.25)
el(1, "cabin", (32, 14), t1_cabin, DAY_SUN, sun_e=3.0, amb=0.3)
el(1, "cum_a", (112, 16), lambda g, w, h: cloud(g, w, h, seed=41, n=10), (-0.5, -0.4, 0.75), amb=0.45)
el(1, "cum_b", (72, 16), lambda g, w, h: cloud(g, w, h, seed=47, n=7), (-0.5, -0.4, 0.75), amb=0.45)
el(1, "cum_c", (40, 8), lambda g, w, h: cloud(g, w, h, seed=53, n=5), (-0.5, -0.4, 0.75), amb=0.45)


# =============================================================================
# 2  NEON HARBOR — night city docks
# =============================================================================
def t2_city_far(g, w, h):
    skyline(g, w, 61, 5, 19, 4, 12, classes=(0, 1), win=0.0, crown=0.35, mast=0.0)


def t2_city_near(g, w, h):
    city_blocks(g, w, 67, 12, 27, classes=(0, 1), emit=(E0, E1, E3, E0))
    # neon: abstract bars and a vertical strip — signs without lettering
    for x, z, ww, hh, e in ((18, 12, 5, 1, E3), (98, 14, 6, 1, E1), (150, 9, 4, 1, E3),
                            (71, 6, 1, 9, E3), (135, 5, 1, 8, E1)):
        quad(g, x, x + ww, z, z + hh, -0.6, e)


def t2_bridge(g, w, h):
    # exactly mirror-symmetric about x = w/2, and about each tower's axis
    deck = 9.0
    towers = (48.0, 144.0)
    top = 30.0
    g.box(0, w, 0, 4, deck, deck + 1.6, 1)
    for tx in towers:
        for dx in (-2.5, 1.3):
            g.box(tx + dx, tx + dx + 1.2, 0, 2, 0, top, 0)
        for z in (deck + 5, deck + 12, top - 2):
            g.box(tx - 2.5, tx + 2.5, 0, 2, z, z + 1.0, 0)
        quad(g, tx - 1, tx + 1, top, top + 1, -0.5, E2)

    def cable(x):
        if x <= towers[0]:
            t = x / towers[0]
            return deck + 1.0 + (top - deck - 1.0) * t ** 1.8
        if x >= towers[1]:
            t = (w - x) / (w - towers[1])
            return deck + 1.0 + (top - deck - 1.0) * t ** 1.8
        t = (x - towers[0]) / (towers[1] - towers[0])
        return deck + 3.5 + (top - deck - 3.5) * (2 * t - 1) ** 2
    pts = [(x, 1, cable(x)) for x in [i * 2.0 for i in range(int(w / 2) + 1)]]
    g.tube(pts, 0.5, 0, seg=5)
    x = 4.0
    while x < w:
        if all(abs(x - tx) > 3 for tx in towers) and cable(x) - deck > 2.5:
            g.box(x - 0.25, x + 0.25, 0.8, 1.2, deck + 1.6, cable(x), 0)
        x += 4.0
    for x in range(8, int(w), 8):
        quad(g, x - 1, x + 1, deck + 1.6, deck + 2.6, -0.5, E0)   # deck lamps
    for x in range(12, int(w), 16):                                # a string of lights on the cable
        if all(abs(x - tx) > 6 for tx in towers):
            z = round(cable(x))
            quad(g, x - 1, x + 1, z, z + 1, -0.5, E1)
    for tx in towers:                                              # piers
        g.box(tx - 3.5, tx + 3.5, 0, 4, 0, deck, 1)


def t2_crane(g, w, h):
    # a level-luffing quay crane: portal, machine house, jib
    for a, b in (((6, 0, 0), (10, 0, 14)), ((18, 0, 0), (14, 0, 14))):
        g.tube([a, b], 0.75, 0, seg=5)
    g.box(5, 19, -1, 1, 6, 7.2, 0)
    g.box(8, 18, -2, 2, 14, 19, 1)                                  # machine house
    quad(g, 14, 16, 16, 17, -2.5, E0)
    g.tube([(13, 0, 19), (13, 0, 27)], 0.7, 0, seg=5)               # A-frame
    g.tube([(15, 0, 17), (36, 0, 33)], 0.8, 0, seg=5)               # the jib
    g.tube([(13, 0, 27), (36, 0, 33)], 0.3, 0, seg=4)               # stay
    g.tube([(13, 0, 27), (6, 0, 17)], 0.35, 0, seg=4)               # back stay
    g.box(3, 9, -1.5, 1.5, 14, 17.5, 1)                             # counterweight
    g.box(35.6, 36.2, -0.3, 0.3, 14, 33, 0)                         # hoist rope
    g.box(34.5, 37.5, -1, 1, 12, 14, 0)                             # hook block
    quad(g, 36, 37, 33, 34, -0.5, E2)                               # obstruction lamp
    quad(g, 13, 14, 27, 28, -0.5, E2)


def t2_ship(g, w, h):
    rng = Rng(83)
    # hull with a raked bow (right) and counter stern
    g.face([(2, 0, 5), (4, 0, 0.5), (86, 0, 0.5), (94, 0, 5)], 1)
    g.box(2, 94, 0.2, 6, 4.2, 5, 1)
    x = 24
    while x < 84:                                                   # container stacks
        tiers = 1 + int(rng.u() * 3)
        for k in range(tiers):
            g.box(x, x + 5.6, 0.5, 5, 5 + k * 2.5, 5 + k * 2.5 + 2.2, int(rng.u() * 3) % 3)
        x += 6
    g.box(6, 18, 0.5, 5, 5, 13, 0)                                  # deckhouse
    g.box(8, 16, 0.5, 5, 13, 15, 0)
    g.box(10.5, 12.5, 1, 3, 15, 17.5, 1)                            # funnel
    for z in (7, 9, 11):
        for x in range(7, 17, 2):
            if rng.u() < 0.7:
                quad(g, x, x + 1, z, z + 1, 0.2, E0)
    quad(g, 90, 91, 6, 7, -0.2, E2)
    quad(g, 11, 12, 17.5, 18.5, -0.2, E2)


def t2_sheds(g, w, h):
    # one 64-px period of quayside sheds: saw-tooth roofs and a lamp per bay
    for dx in (0, 32):
        g.box(dx, dx + 32, 0, 8, 0, 5, 0)
        for k in range(4):
            x0 = dx + k * 8
            g.face([(x0, 0, 5), (x0 + 8, 0, 5), (x0 + 8, 0, 5.2), (x0 + 1.5, 0, 8.2)], 1)
        quad(g, dx + 5, dx + 6, 2, 3, -0.5, E0)
        quad(g, dx + 21, dx + 22, 2, 3, -0.5, E0)
    for x in range(40, 62, 6):                                      # stacked boxes on the quay
        g.box(x, x + 5.5, -2, 0, 0, 2.4, 2)
    g.box(46, 51.5, -2, 0, 2.4, 4.8, 2)


def t2_moon(g, w, h):
    g.sphere((w / 2, 0, h / 2), w / 2 - 1.5, 0, seg=40, rings=24)
    for dx, dz, r in ((-2.0, 1.5, 2.2), (1.8, -2.4, 1.6), (2.6, 2.6, 1.2)):   # maria
        g.sphere((w / 2 + dx, -(w / 2 - 1.5) + 1.2, h / 2 + dz), r, 1, scale=(1, 0.55, 1), seg=14, rings=8)


el(2, "city_far", (128, 24), t2_city_far, (0.3, -0.6, 0.6), sun_e=1.0, amb=0.5)
el(2, "city_near", (192, 32), t2_city_near, (0.3, -0.6, 0.6), sun_e=1.0, amb=0.5)
el(2, "bridge", (192, 34), t2_bridge, (0.3, -0.6, 0.6), sun_e=1.0, amb=0.5)
el(2, "crane", (40, 36), t2_crane, (0.3, -0.6, 0.6), sun_e=1.0, amb=0.5)
el(2, "ship", (96, 20), t2_ship, (0.3, -0.6, 0.6), sun_e=1.0, amb=0.5)
el(2, "sheds", (64, 10), t2_sheds, (0.3, -0.6, 0.6), sun_e=1.0, amb=0.5)
el(2, "moon", (20, 20), t2_moon, (0.75, -0.5, 0.35), sun_e=4.0, amb=0.04)
el(2, "ncloud_a", (120, 10), lambda g, w, h: streak_cloud(g, w, h, seed=91, n=8), (0.5, -0.4, 0.7), amb=0.3)
el(2, "ncloud_b", (72, 8), lambda g, w, h: streak_cloud(g, w, h, seed=97, n=5), (0.5, -0.4, 0.7), amb=0.3)


# =============================================================================
# 3  RED MESA — desert canyon at noon
# =============================================================================
def mesa_cls(p, n):
    return 0 if n.z < 0.55 else 1


def t3_mesa_far(g, w, h):
    e = env([(0, 4), (20, 4), (30, 11), (72, 11.5), (82, 5), (104, 4.5), (114, 13), (150, 13.5),
             (160, 8), (176, 8), (184, 3), (206, 3), (214, 9.5), (240, 9.5), (248, 4), (256, 4)])
    terrain(g, w, ridge_h(e, 4096, rough=0.10, size=14, seed=51.0, peak=0.5, ridged=True), mesa_cls,
            cell=2.0, depth=40)


def t3_butte_a(g, w, h):
    butte(g, 40, 44, 78, 30, 16, 501, strata=2.6)
    butte(g, 14, 9, 22, 21, 10, 503, strata=2.5, y=-6)


def t3_butte_b(g, w, h):
    butte(g, 26, 22, 52, 25, 13, 507, strata=2.6)


def t3_spire(g, w, h):
    butte(g, 12, 7, 23, 30, 19, 511, strata=2.7, seg=9)
    butte(g, 19, 3.5, 9, 17, 10, 513, strata=2.5, seg=7, y=-4)


def t3_arch(g, w, h):
    # a natural arch: a thick rib over an opening, heavier at the abutments
    n = 14
    path = []
    for i in range(n + 1):
        a = math.pi * i / n
        path.append((28 - 17 * math.cos(a), 0, -1 + 17.5 * math.sin(a) ** 0.85))
    rad = [5.2 - 1.9 * math.sin(math.pi * i / n) for i in range(n + 1)]
    g.tube(path, rad, 0, seg=9, smooth=False)
    rng = Rng(521)
    for cx, r in ((8, 7.5), (48, 6.5), (4, 4.5), (52, 4.0)):
        g.sphere((cx, rng.r(-1, 1), 2.5), r, 0, scale=(1.0, 0.9, 1.05), seg=9, rings=6, smooth=False)
    g.cone((28, 0, -1), 30, 23, 3.5, 1, seg=12, cap=False)          # talus


def t3_cactus(g, w, h):
    g.tube([(6, 0, 0), (6, 0, 12.5)], 1.15, 0, seg=6)
    g.tube([(6, 0, 5), (2.6, 0, 5.4), (2.5, 0, 9.5)], 0.8, 0, seg=5)
    g.tube([(6, 0, 7), (9.4, 0, 7.4), (9.5, 0, 10.8)], 0.8, 0, seg=5)


NOON_SUN = (-0.5, -0.35, 0.8)
el(3, "mesa_far", (256, 18), t3_mesa_far, NOON_SUN, sun_e=3.0, amb=0.35)
el(3, "butte_a", (80, 34), t3_butte_a, NOON_SUN, sun_e=3.0, amb=0.3)
el(3, "butte_b", (56, 28), t3_butte_b, NOON_SUN, sun_e=3.0, amb=0.3)
el(3, "spire", (32, 34), t3_spire, NOON_SUN, sun_e=3.0, amb=0.3)
el(3, "arch", (56, 24), t3_arch, NOON_SUN, sun_e=3.0, amb=0.3)
el(3, "cactus", (12, 14), t3_cactus, NOON_SUN, sun_e=3.0, amb=0.3)
el(3, "dcl_a", (88, 14), lambda g, w, h: cloud(g, w, h, seed=61, n=8, squash=0.7), (-0.4, -0.4, 0.8), amb=0.5)
el(3, "dcl_b", (56, 10), lambda g, w, h: cloud(g, w, h, seed=67, n=6, squash=0.7), (-0.4, -0.4, 0.8), amb=0.5)
el(3, "dcl_c", (32, 7), lambda g, w, h: cloud(g, w, h, seed=71, n=4, squash=0.7), (-0.4, -0.4, 0.8), amb=0.5)


# =============================================================================
# 4  SAKURA RING — blossom park at dusk
# =============================================================================
def t4_hills(g, w, h):
    e = env([(0, 7), (34, 12), (70, 8), (110, 16), (150, 11), (190, 14), (226, 9), (256, 7)])
    terrain(g, w, ridge_h(e, 4096, rough=0.22, size=26, seed=71.0, jag=0.08, jag_size=30), one(0), cell=3.0)


def t4_pagoda(g, w, h):
    cx = w / 2
    z = 0.0
    g.box(cx - 10, cx + 10, -8, 8, 0, 2, 2)                         # stone base
    z = 2.0
    for i in range(5):
        bw = 6.6 - i * 0.95                                         # body half-width
        bh = 3.4 - i * 0.2
        g.box(cx - bw, cx + bw, -bw, bw, z, z + bh, 0)
        # lantern-lit openings
        quad(g, cx - 1, cx + 1, z + 0.8, z + 2.0, -bw - 0.4, E0)
        if i < 3:
            for s in (-1, 1):
                quad(g, cx + s * (bw - 2.2) - 0.5, cx + s * (bw - 2.2) + 0.5, z + 1, z + 2, -bw - 0.4, E1)
        z += bh
        rw = bw + 5.2 - i * 0.35                                    # eave half-width
        g.cone((cx, 0, z), rw * math.sqrt(2), (bw - 1.0) * math.sqrt(2), 2.6, 1, seg=4,
               rot=math.pi / 4, cap=True)
        for s in (-1, 1):                                           # upturned eave tips
            g.box(cx + s * rw - 0.6, cx + s * rw + 0.6, -rw, rw, z + 0.2, z + 1.2, 1)
        z += 2.6
    g.cone((cx, 0, z), 0.9, 0.15, 7.0, 1, seg=6)                    # finial
    for k in range(3):
        g.box(cx - 1.4, cx + 1.4, -1.4, 1.4, z + 1.4 + k * 1.5, z + 1.9 + k * 1.5, 1)


def t4_gate(g, w, h):
    cx = w / 2
    for s in (-1, 1):
        g.tube([(cx + s * 8.5, 0, 0), (cx + s * 7.6, 0, 15)], 1.1, 0, seg=7)
    g.box(cx - 10.5, cx + 10.5, -1, 1, 10.2, 11.6, 0)               # tie beam
    g.box(cx - 12.5, cx + 12.5, -1.5, 1.5, 14, 15.6, 0)             # lintel
    g.box(cx - 14.5, cx + 14.5, -2, 2, 15.6, 17, 1)                 # cap
    for s in (-1, 1):
        g.box(cx + s * 14.5 - 1, cx + s * 14.5 + 1, -2, 2, 16.6, 18, 1)
    g.box(cx - 0.9, cx + 0.9, -1, 1, 11.6, 14, 0)


def t4_sakura_a(g, w, h):
    round_tree(g, 24, -1, 29, 23, 801, lean=0.12, n=20)


def t4_sakura_b(g, w, h):
    round_tree(g, 20, -1, 23, 19, 811, lean=-0.15, n=16)


def t4_sakura_row(g, w, h):
    spec = [(5, 12, 6.5), (16, 15, 8), (29, 11, 6), (40, 14, 7.5), (52, 12, 6.5), (60, 10, 5)]
    for dx in (-64, 0, 64):
        for i, (x, hh, r) in enumerate(spec):
            round_tree(g, x + dx, -1, hh, r, 820 + i, n=8, y=(i % 2) * 5.0)


def t4_footbridge(g, w, h):
    n = 16
    arc = [(4 + (w - 8) * i / n, 0, 1.0 + 7.0 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    g.tube(arc, 1.0, 0, seg=6)
    rail = [(p[0], -1.0, p[2] + 3.2) for p in arc]
    g.tube(rail, 0.45, 0, seg=5)
    for i in range(1, n, 2):
        g.box(arc[i][0] - 0.35, arc[i][0] + 0.35, -1.2, -0.8, arc[i][2], arc[i][2] + 3.2, 0)
    for s in (0, n):
        g.box(arc[s][0] - 1, arc[s][0] + 1, -1.5, 1.5, 0, arc[s][2] + 4.5, 1)


def t4_lantern(g, w, h):
    g.box(3.5, 4.5, -0.5, 0.5, 0, 8, 1)
    g.box(2, 6, -2, 2, 8, 8.8, 1)
    quad(g, 3, 5, 8.8, 11, -2.2, E0)
    g.cone((4, 0, 11), 3.2, 0.3, 1.8, 1, seg=4, rot=math.pi / 4)


def t4_moon(g, w, h):
    g.sphere((w / 2, 0, h / 2), w / 2 - 1.5, 0, seg=48, rings=28)
    for dx, dz, r in ((-3.0, 2.2, 2.8), (2.2, -3.0, 2.1), (3.5, 3.0, 1.6), (-1.8, -4.4, 1.3)):
        g.sphere((w / 2 + dx, -(w / 2 - 1.5) + 1.6, h / 2 + dz), r, 1, scale=(1, 0.5, 1), seg=14, rings=8)


DUSK_SUN = (0.7, 0.25, 0.4)
el(4, "hills", (256, 22), t4_hills, DUSK_SUN, sun_e=3.0, amb=0.25)
el(4, "pagoda", (40, 44), t4_pagoda, (0.6, -0.5, 0.5), sun_e=2.5, amb=0.3)
el(4, "gate", (32, 20), t4_gate, (0.6, -0.5, 0.5), sun_e=2.5, amb=0.3)
el(4, "sakura_a", (48, 32), t4_sakura_a, (0.55, -0.5, 0.6), sun_e=3.0, amb=0.3)
el(4, "sakura_b", (40, 26), t4_sakura_b, (0.55, -0.5, 0.6), sun_e=3.0, amb=0.3)
el(4, "sakura_row", (64, 18), t4_sakura_row, (0.55, -0.5, 0.6), sun_e=3.0, amb=0.3)
el(4, "footbridge", (56, 14), t4_footbridge, (0.55, -0.5, 0.6), sun_e=3.0, amb=0.3)
el(4, "lantern", (8, 14), t4_lantern, (0.55, -0.5, 0.6), sun_e=3.0, amb=0.3)
el(4, "moon", (24, 24), t4_moon, (0.25, -0.9, 0.3), sun_e=3.2, amb=0.1)
el(4, "dcloud_a", (112, 12), lambda g, w, h: streak_cloud(g, w, h, seed=101, n=8), (0.4, -0.4, -0.75), amb=0.2)
el(4, "dcloud_b", (72, 9), lambda g, w, h: streak_cloud(g, w, h, seed=107, n=5), (0.4, -0.4, -0.75), amb=0.2)


# =============================================================================
# 5  GRAND CIRCUIT — a grand-prix track under a dramatic dawn
# =============================================================================
def t5_hills(g, w, h):
    e = env([(0, 6), (40, 10), (84, 7), (126, 13), (170, 9), (214, 11), (256, 6)])
    terrain(g, w, ridge_h(e, 4096, rough=0.2, size=28, seed=111.0, jag=0.06, jag_size=30), one(0), cell=3.0)


def t5_trees(g, w, h):
    spec = [(4, 9, 5), (13, 12, 6.5), (24, 10, 5.5), (34, 13, 7), (45, 9, 5), (54, 11, 6)]
    for dx in (-64, 0, 64):
        for i, (x, hh, r) in enumerate(spec):
            round_tree(g, x + dx, -1, hh, r, 900 + i, n=7, y=(i % 2) * 5.0)


def t5_stand(g, w, h):
    rng = Rng(131)
    steps = 12
    # the terrace: one riser per pixel row, each pixel of crowd its own class
    pat = [[(E1, E2, E3)[int(rng.u() * 3) % 3] for _ in range(16)] for _ in range(steps)]
    for j in range(steps):
        y = 2.0 * j
        z = 3 + j
        for x in range(2, w - 2):
            aisle = (x % 16) in (0, 15)
            quad(g, x, x + 1, z, z + 1, y, 0 if aisle else pat[j][x % 16])
    g.box(0, w, -1, 0, 0, 3, 0)                                     # front wall
    g.box(0, 2, -1, 26, 0, 22, 0)                                   # end walls
    g.box(w - 2, w, -1, 26, 0, 22, 0)
    g.box(2, w - 2, 25, 26, 15, 22, 2)                              # back wall in the roof's shade
    # the cantilever roof: a fascia and a sloping top that catches the light
    g.box(-1, w + 1, -6, 27, 22, 23.5, 0)
    g.face([(-1, -6, 23.5), (w + 1, -6, 23.5), (w + 1, 27, 26.5), (-1, 27, 26.5)], 0)
    for x in range(8, w, 16):
        g.box(x - 0.6, x + 0.6, 20, 21, 15, 22, 0)                  # roof columns
        quad(g, x - 1, x + 1, 20.5, 21.5, 24.5, E0)                 # lamps under the roof
    for x in range(16, w, 32):                                      # flag poles on the roof
        g.box(x - 0.3, x + 0.3, 10, 10.6, 25, 30, 0)
        g.face([(x + 0.3, 10, 30), (x + 0.3, 10, 27.6), (x + 4.3, 10, 28.8)], 1 if (x // 32) % 2 else 2)


def t5_tower(g, w, h):
    cx = w / 2
    g.cone((cx, 0, 0), 4.6, 3.4, 22, 0, seg=8, rot=math.pi / 8, smooth=False)   # tapered shaft
    for z in (5, 10, 15):
        quad(g, cx - 0.5, cx + 0.5, z, z + 2, -4.8, 2)              # stair windows
    g.cone((cx, 0, 22), 4.0, 10.5, 3.0, 0, seg=8, rot=math.pi / 8)  # corbel
    g.cone((cx, 0, 25), 10.5, 12.0, 5.0, 2, seg=8, rot=math.pi / 8)  # the cab: tinted glass
    for a in range(-5, 5):                                          # lit desks behind the glass
        quad(g, cx + a * 2 + 0.2, cx + a * 2 + 1.4, 26, 29, -12.2, E2)
    g.cone((cx, 0, 30), 12.6, 9.0, 1.6, 0, seg=8, rot=math.pi / 8)  # roof
    g.cone((cx, 0, 31.6), 4.5, 4.0, 2.4, 0, seg=8, rot=math.pi / 8)  # plant room
    g.box(cx - 0.4, cx + 0.4, -0.4, 0.4, 34, 41, 0)                 # mast
    g.box(cx - 2.5, cx + 2.5, -0.3, 0.3, 37, 37.6, 0)
    quad(g, cx - 0.5, cx + 0.5, 41, 42, -0.5, E1)


def t5_wheel(g, w, h):
    # an observation wheel beyond the paddock
    cx, cz, r = w / 2, 19.0, 14.0
    n = 48
    ring = [(cx + r * math.cos(TAU * i / n), 0, cz + r * math.sin(TAU * i / n)) for i in range(n + 1)]
    g.tube(ring, 0.55, 0, seg=5)
    inner = [(cx + (r - 2.2) * math.cos(TAU * i / n), 0, cz + (r - 2.2) * math.sin(TAU * i / n))
             for i in range(n + 1)]
    g.tube(inner, 0.3, 0, seg=4)
    for k in range(12):
        a = TAU * k / 12
        g.tube([(cx, 0, cz), (cx + r * math.cos(a), 0, cz + r * math.sin(a))], 0.3, 0, seg=4)
        gx, gz = cx + (r + 0.2) * math.cos(a), cz + (r + 0.2) * math.sin(a)
        g.box(gx - 1.0, gx + 1.0, -1.5, -0.5, gz - 2.0, gz - 0.2, 1)        # gondola
        quad(g, gx - 0.5, gx + 0.5, gz - 1.5, gz - 0.5, -1.6, E0)
    g.sphere((cx, -0.5, cz), 1.6, 1, seg=10, rings=6)
    for s in (-1, 1):
        g.tube([(cx, 0.5, cz), (cx + s * 8, 0.5, 0)], 0.75, 1, seg=5)


def t5_balloon(g, w, h):
    cx, cz = w / 2, h - 8.0

    def gore(p, n):
        a = math.atan2(p.y, p.x - cx)
        return int((a + math.pi) / TAU * 8) % 2

    seg, rings = 24, 14
    pts = []
    for i in range(seg):
        a = TAU * i / seg
        row = []
        for j in range(rings + 1):
            t = math.pi * j / rings
            # a teardrop: round on top, drawn in to the mouth below
            rr = 6.6 * math.sin(t) * (1.0 if t < math.pi / 2 else 0.55 + 0.45 * math.sin(t))
            zz = cz + 7.0 * math.cos(t) * (1.0 if t < math.pi / 2 else 1.35)
            row.append((cx + rr * math.cos(a), rr * math.sin(a), zz))
        pts.append(row)
    g.grid(pts, gore, closed_u=True)
    g.box(cx - 1.2, cx + 1.2, -1, 1, 0.4, 2.4, 2)                   # basket


def t5_mast(g, w, h):
    cx = w / 2
    g.tube([(cx, 0, 0), (cx, 0, 36)], [0.75, 0.5], 0, seg=6)
    g.box(cx - 3.5, cx + 3.5, -1, 0.5, 36, 41, 0)                   # the lamp frame
    for r in range(2):
        for c in range(3):
            quad(g, cx - 3 + c * 2, cx - 2 + c * 2 + 0.2, 36.6 + r * 2.2, 38.2 + r * 2.2, -1.3, E0)


def t5_pits(g, w, h):
    g.box(0, w, 0, 14, 0, 9, 0)                                     # garages
    for x in range(0, w, 8):
        quad(g, x + 1, x + 7, 0.5, 5, -0.4, 2)                      # doors
        quad(g, x + 2, x + 6, 6.2, 7.2, -0.4, E2)                   # the lit band above
    g.box(-1, w + 1, -3, 15, 9, 10.2, 1)                            # roof slab
    for x in range(4, w, 8):                                        # rail
        g.box(x - 0.3, x + 0.3, -3, -2.6, 10.2, 12.4, 1)
    g.box(0, w, -3, -2.7, 12, 12.5, 1)


def t5_gantry(g, w, h):
    # the start gantry: two legs and a boxed beam carrying the lights
    for x in (2.0, w - 5.0):
        g.box(x, x + 3, -1, 1, 0, 16, 0)
    g.box(0, w, -2, 2, 16, 22, 0)                                   # the beam
    for i in range(0, w - 4, 2):                                    # a chequer band along it
        for j in range(2):
            if (i // 2 + j) % 2 == 0:
                quad(g, 2 + i, 4 + i, 17 + j * 2, 19 + j * 2, -2.3, 2)
    for i in range(5):                                              # the start lights
        x = w / 2 - 8 + i * 4
        quad(g, x - 1, x + 1, 13.5, 15.5, -1.2, 2)
        quad(g, x - 0.5, x + 0.5, 14, 15, -1.4, E1)


DAWN_SUN = (-0.75, -0.3, 0.35)
el(5, "hills", (256, 18), t5_hills, (-0.8, 0.4, 0.35), sun_e=3.0, amb=0.25)
el(5, "trees", (64, 16), t5_trees, DAWN_SUN, sun_e=3.0, amb=0.25)
el(5, "stand", (96, 32), t5_stand, DAWN_SUN, sun_e=3.0, amb=0.4)
el(5, "tower", (32, 44), t5_tower, DAWN_SUN, sun_e=3.0, amb=0.3)
el(5, "mast", (8, 44), t5_mast, DAWN_SUN, sun_e=3.0, amb=0.3)
el(5, "pits", (128, 14), t5_pits, DAWN_SUN, sun_e=3.0, amb=0.35)
el(5, "gantry", (64, 24), t5_gantry, DAWN_SUN, sun_e=3.0, amb=0.3)
el(5, "wheel", (32, 36), t5_wheel, DAWN_SUN, sun_e=3.0, amb=0.3)
el(5, "balloon", (16, 24), t5_balloon, DAWN_SUN, sun_e=3.2, amb=0.3)
STORM_SUN = (-0.6, -0.3, -0.72)
el(5, "storm_a", (128, 24), lambda g, w, h: cloud(g, w, h, seed=141, n=11, squash=0.7, base=0.42, puffs=3,
                                                 rmin=0.26, rmax=0.42), STORM_SUN, sun_e=3.2, amb=0.12)
el(5, "storm_b", (88, 16), lambda g, w, h: cloud(g, w, h, seed=149, n=8, squash=0.7, base=0.42, puffs=3,
                                                rmin=0.26, rmax=0.42), STORM_SUN, sun_e=3.2, amb=0.12)
el(5, "storm_c", (48, 8), lambda g, w, h: cloud(g, w, h, seed=157, n=5, squash=0.7, base=0.42, puffs=2,
                                               rmin=0.26, rmax=0.42), STORM_SUN, sun_e=3.2, amb=0.12)


# --- later additions ---------------------------------------------------------
def t3_mesa_mid(g, w, h):
    e = env([(0, 4), (14, 4), (24, 10), (60, 11), (70, 6.5), (92, 6), (100, 13), (128, 13.5),
             (136, 7), (160, 6.5), (170, 4), (200, 4), (210, 9), (236, 9.5), (246, 4.5), (256, 4)])
    terrain(g, w, ridge_h(e, 4096, rough=0.12, size=12, seed=57.0, peak=0.5, ridged=True), mesa_cls,
            cell=2.0, depth=40)


el(3, "mesa_mid", (256, 22), t3_mesa_mid, NOON_SUN, sun_e=3.0, amb=0.3)


def t3_butte_c(g, w, h):
    # two tall remnants on one apron, and a low fin between them
    butte(g, 22, 13, 40, 31, 19, 531, strata=2.7, seg=12)
    butte(g, 45, 9, 30, 26, 16, 533, strata=2.6, seg=10, y=-4)
    butte(g, 34, 5, 14, 17, 9, 535, strata=2.4, seg=8, y=-8, blocks=0)


def t3_hoodoos(g, w, h):
    for i, (x, hh, wt) in enumerate(((5, 9, 3), (11, 13, 3.4), (17, 10, 3), (24, 14, 3.6), (29, 8, 2.6))):
        butte(g, x, wt, wt * 2.4, hh, hh * 0.62, 541 + i, strata=2.2, seg=7, y=-(i % 2) * 3, blocks=0)


el(3, "butte_c", (64, 36), t3_butte_c, NOON_SUN, sun_e=3.0, amb=0.3)
el(3, "hoodoos", (32, 16), t3_hoodoos, NOON_SUN, sun_e=3.0, amb=0.3)


# (new tracks) circuits 6..10: one module per new theme — scenes_<name>.py,
# registering itself here — so the five can be made side by side; a theme
# whose module is not written yet is simply absent
import importlib as _importlib                                   # noqa: E402
for _n in ("airport", "oldtown", "autumn", "dam", "glacier"):
    try:
        _importlib.import_module("scenes_" + _n)
    except ModuleNotFoundError as _e:
        if _e.name != "scenes_" + _n:
            raise
