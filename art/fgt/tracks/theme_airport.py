#!/usr/bin/env python3
"""theme_airport.py — SUPERFORGE GT circuit 6, RUNWAY 27: an airfield.

A cone course on open concrete (docs/fgt/newtracks_spec.md): there is no road
ribbon here. Everything paved is one slab texture a car can drive on; the
course is a corridor of knock-down cones laid over the airfield's own paint —
runway 09/27 along the south, its turn pad, the parallel taxiway Alpha, the
cargo apron, the terminal apron with its parked airliners, the control tower,
the hangar apron.

THE PLAIN TILE. A knocked cone's map cell is rewritten to ONE tile, so every
cone stands on that tile. It is the 8 x 8 slab texture drawn in the materials
`slab_plain*` and in nothing else: the only tile whose 64 texels are all
`slab_plain*` materials (every other piece of concrete uses `slab*`, the same
colours under other names). A cone tile is the cone on that same texture,
every texel a CONE-surface material (`cone_*`). A cone's cell is drawn whole,
over whatever ran there: a slab joint or a taxi line is broken for the eight
texels under a cone, so what a knocked cone uncovers is what the art had.

THE TILE BUDGET. Everything is drawn one of three ways, each of which costs a
fixed handful of tiles however much of it there is:
  * whole tiles of an 8 x 8 texture (`blocks`): concrete, grass, roofs, the
    runway's white paint, taxi lines, skid marks, cones;
  * flat polygons whose corners are on the 8-texel grid and whose edges run
    along it or at 45 degrees (`Ink`): a colour then costs its full tile and
    four half tiles, on ONE background — the plain slab is laid under them
    (no joint variants); the runway numbers, the arrows, the airliners, the
    tower and the tanks are all this;
  * the six grid boxes, which sit where the grid slots are (8 tiles).
"""
from __future__ import annotations

import math

import numpy as np

import scene_core as SC
from scene_core import ROAD, GRASS, WALL, START, CONE, box
import airport_cones as AC

CELLS = SC.CELLS

# the slab joints: every fourth tile row and column (32-texel slabs). The
# phase keeps every axis-aligned line of cones off a joint row or column
JOINT_X, JOINT_Y = 2, 3

PLAIN = """
........
.....l..
........
..d.....
........
......d.
.l......
........"""

MATS = [
    # the plain slab tile and nothing else
    ("slab_plain", "#a8a8a0", ROAD), ("slab_plain_l", "#b0b0a8", ROAD),
    ("slab_plain_d", "#a0a098", ROAD),
    # the same concrete everywhere else
    ("slab", "#a8a8a0", ROAD), ("slab_l", "#b0b0a8", ROAD), ("slab_d", "#a0a098", ROAD),
    ("joint", "#989890", ROAD),
    ("paint_w", "#f8f8f8", ROAD), ("paint_y", "#f8c818", ROAD), ("paint_k", "#282830", ROAD),
    ("rubber", "#404044", ROAD), ("rubber_l", "#74746e", ROAD),
    ("start_w", "#f8f8f8", START), ("start_k", "#181820", START),
    ("grass", "#7c9440", GRASS), ("grass_l", "#98a850", GRASS), ("grass_d", "#6c8438", GRASS),
    ("mow", "#88a048", GRASS), ("mow_l", "#a0b058", GRASS),
    ("shade_s", "#787870", ROAD), ("shade_g", "#58702c", GRASS),
    ("fence_k", "#30343c", WALL), ("fence_m", "#70747c", WALL),
    # buildings
    ("hang", "#8ca0b4", WALL), ("hang_d", "#7088a0", WALL), ("hang_l", "#b0c4d4", WALL),
    ("door", "#485868", WALL), ("door_l", "#6c8090", WALL),
    ("term", "#d8d4c8", WALL), ("term_d", "#b0aca0", WALL), ("unit", "#888478", WALL),
    ("glass", "#3c8898", WALL), ("glass_l", "#78c0d0", WALL),
    ("cargo", "#b08850", WALL), ("cargo_d", "#906c3c", WALL), ("cargo_l", "#c8a468", WALL),
    ("box_r", "#c84838", WALL), ("box_b", "#3868c0", WALL), ("box_g", "#38a068", WALL),
    ("box_o", "#e08830", WALL), ("dark", "#283038", WALL),
    # aircraft, tanks, the tower
    ("obj_w", "#f0f0f0", WALL), ("obj_g", "#b8bcc8", WALL), ("obj_k", "#303848", WALL),
    ("liv_t", "#1890a0", WALL), ("liv_r", "#d04040", WALL),
    ("tower", "#c8c8c0", WALL), ("tower_d", "#989890", WALL), ("beacon", "#e83030", WALL),
    # the cone, on the plain slab: every texel is surface CONE
    ("cone_g", "#a8a8a0", CONE), ("cone_g_l", "#b0b0a8", CONE), ("cone_g_d", "#a0a098", CONE),
    ("cone_s", "#787870", CONE), ("cone_k", "#402010", CONE), ("cone_o", "#d85010", CONE),
    ("cone_O", "#f88020", CONE), ("cone_w", "#f8f8f8", CONE),
]

CONE_UP = """
.kkkkk..
koooook.
koOOOoks
koOwOoks
koOOOoks
koooooks
.kkkkkss
..sssss."""
# a pointer: a cone on its side, tip to the north (the south one is its mirror)
CONE_LIE = """
...oo...
...OO...
..oOOo..
..owwos.
.oOOOOos
.oOOOOos
kkkkkkks
.sssssss"""

# the runway numbers: 6 x 16 cells, strokes two cells wide. # full, a b c d
# a half cell: the corner that is painted (a up-left, b up-right, c down-left,
# d down-right in the glyph's own frame)
GLYPH = {
    "2": ["d####c", "######", "##..##", "##..##", "....##", "....##", "...d##", "..d##a",
          ".d##a.", "d##a..", "##a...", "##....", "##....", "##....", "######", "######"],
    "7": ["######", "######", "....##", "....##", "...d##", "..d##a", ".d##a.", ".##a..",
          ".##...", ".##...", ".##...", ".##...", ".##...", ".##...", ".##...", ".##..."],
    "0": ["d####c", "######", "##..##", "##..##", "##..##", "##..##", "##..##", "##..##",
          "##..##", "##..##", "##..##", "##..##", "##..##", "##..##", "######", "b####a"],
    "9": ["d####c", "######", "##..##", "##..##", "##..##", "##..##", "######", "b#####",
          "....##", "....##", "....##", "....##", "....##", "....##", "#####a", "####a."],
}


# the taxiways' names, painted on their centre lines: yellow on a black panel
LETTER = {"A": ["###", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
          "C": ["###", "#..", "#..", "#..", "###"], "E": ["###", "#..", "##.", "#..", "###"]}


def letter(ink, ch, cx, cy, up):
    """a taxiway's letter, 3 x 10 tiles on a 5 x 12 panel, centred on the tile
    holding (cx, cy), its top towards `up` (N, E, S or W)."""
    f = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}[up]
    r = (-f[1], f[0])
    tx, ty = cx // 8, cy // 8
    for v in range(12):
        for u in range(5):
            x = (tx + r[0] * (u - 2) + f[0] * (5.5 - v)) * 8
            y = (ty + r[1] * (u - 2) + f[1] * (5.5 - v)) * 8
            x, y = int(math.floor(x + 0.5 * abs(f[0]) * 8 + 1e-6)), int(math.floor(y + 0.5 * abs(f[1]) * 8 + 1e-6))
            on = 1 <= v <= 10 and 1 <= u <= 3 and LETTER[ch][(v - 1) // 2][u - 1] == "#"
            tri(ink, 2 if on else 1, "paint_y" if on else "paint_k", x, y)


def blocks(sc, material, mask):
    """whole tiles, merged in horizontal runs (scene_themes.blocks)."""
    pad = np.zeros((mask.shape[0], 1), dtype=bool)
    edge = np.diff(np.concatenate([pad, mask, pad], axis=1).astype(np.int8), axis=1)
    ys, x0 = np.nonzero(edge == 1)
    _, x1 = np.nonzero(edge == -1)
    if not len(ys):
        return
    polys = np.stack([np.stack([x0 * 8, ys * 8], 1), np.stack([x1 * 8, ys * 8], 1),
                      np.stack([x1 * 8, (ys + 1) * 8], 1),
                      np.stack([x0 * 8, (ys + 1) * 8], 1)], axis=1)
    sc.add_polys(material, list(polys))


def R(x0, y0, x1, y1):
    """the tiles of the world rectangle [x0, x1) x [y0, y1) (texels on the 8-grid)."""
    assert x0 % 8 == 0 and y0 % 8 == 0 and x1 % 8 == 0 and y1 % 8 == 0, (x0, y0, x1, y1)
    m = np.zeros((CELLS, CELLS), dtype=bool)
    m[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = True
    return m


def art_rows(text):
    return [r.strip() for r in text.strip().split("\n")]


class Ink:
    """flat polygons on the 8-grid over a uniform ground. Keeps, per layer and
    material, the polygons, and the tiles they touch (their bounding boxes)."""

    def __init__(self):
        self.layers = {}                 # (z, material name) -> [polys]
        self.touched = np.zeros((CELLS, CELLS), dtype=bool)

    def poly(self, z, mat, pts, off=(0, 0)):
        p = np.asarray(pts, dtype=np.float32) + np.asarray(off, dtype=np.float32)
        assert np.all(p % 4 == 0), pts
        self.layers.setdefault((z, mat), []).append(p)
        x0, y0 = np.floor(p.min(axis=0) / 8).astype(int)
        x1, y1 = np.ceil(p.max(axis=0) / 8).astype(int)
        # the tiles it covers any texel of (texel centres, even-odd)
        gx, gy = np.meshgrid(np.arange(x0 * 8, x1 * 8) + 0.5, np.arange(y0 * 8, y1 * 8) + 0.5)
        inside = np.zeros(gx.shape, dtype=bool)
        for a in range(len(p)):
            (xa, ya), (xb, yb) = p[a], p[(a + 1) % len(p)]
            if ya != yb:
                inside ^= ((ya > gy) != (yb > gy)) & (gx < (xb - xa) * (gy - ya) / (yb - ya) + xa)
        self.touched[y0:y1, x0:x1] |= inside.reshape(y1 - y0, 8, x1 - x0, 8).any(axis=(1, 3))

    def box(self, z, mat, x0, y0, x1, y1, off=(0, 0)):
        self.poly(z, mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], off)

    def flush(self, sc, zbase):
        for (z, mat) in sorted(self.layers):
            sc.z = zbase + z * 0.1
            sc.add_polys(sc.m(mat), self.layers[(z, mat)])


def glyph(ink, z, mat, ch, tx, ty, up):
    """a runway numeral, 6 x 16 tiles. up "W": read by a driver heading west
    (its top is west, its right is north), (tx, ty) its south-west tile.
    up "E": read heading east, (tx, ty) its north-east tile."""
    for v, row in enumerate(GLYPH[ch]):
        for u, c in enumerate(row):
            if c == ".":
                continue
            if up == "W":
                x, y = (tx + v) * 8, (ty - u) * 8
                # glyph frame -> world: up = W, right = N. up-left = SW,
                # up-right = NW, down-left = SE, down-right = NE
                corner = {"a": "sw", "b": "nw", "c": "se", "d": "ne"}.get(c)
            else:
                x, y = (tx - v) * 8, (ty + u) * 8
                # up = E, right = S: up-left = NE, up-right = SE, down-left = NW, down-right = SW
                corner = {"a": "ne", "b": "se", "c": "nw", "d": "sw"}.get(c)
            tri(ink, z, mat, x, y, corner)


def tri(ink, z, mat, x, y, corner=None):
    """one tile at (x, y): whole, or the half holding `corner`."""
    q = {"nw": [(0, 0), (8, 0), (0, 8)], "ne": [(0, 0), (8, 0), (8, 8)],
         "sw": [(0, 0), (8, 8), (0, 8)], "se": [(8, 0), (8, 8), (0, 8)],
         None: [(0, 0), (8, 0), (8, 8), (0, 8)]}[corner]
    ink.poly(z, mat, q, (x, y))


def octagon(x0, y0, size, cut):
    s, c = size, cut
    return [(x0 + c, y0), (x0 + s - c, y0), (x0 + s, y0 + c), (x0 + s, y0 + s - c),
            (x0 + s - c, y0 + s), (x0 + c, y0 + s), (x0, y0 + s - c), (x0, y0 + c)]


# an airliner from above, nose to the south, 128 x 128: fuselage two tiles
# wide, cranked wings swept 45 degrees, a tail plane, a coloured fin
def _mirror(poly):
    return [(128 - x, y) for x, y in poly][::-1]


JET_WING = [(72, 56), (96, 56), (120, 32), (120, 40), (72, 88)]
JET_STAB = [(72, 16), (80, 16), (96, 0), (96, 8), (72, 32)]
JET_BODY = [(56, 8), (64, 0), (72, 8), (72, 112), (64, 120), (56, 112)]
JET_WHITE = [JET_BODY, JET_WING, _mirror(JET_WING), JET_STAB, _mirror(JET_STAB)]


def jet(ink, x0, y0, livery):
    for p in JET_WHITE:
        ink.poly(0, "shade_s", p, (x0 + 8, y0 + 8))
    for p in JET_WHITE:
        ink.poly(1, "obj_w", p, (x0, y0))
    ink.box(2, livery, 60, 4, 68, 32, (x0, y0))                    # the fin
    ink.poly(2, "obj_k", [(60, 104), (68, 104), (68, 108), (64, 112), (60, 108)], (x0, y0))


def theme(sc, cl, F, rng):
    for name, col, surf in MATS:
        sc.mat(name, col, surf)
    plain_rows = art_rows(PLAIN)

    def ground(ch_legend, text, base="slab"):
        """an 8 x 8 texture over the slab: '.' is the concrete (its flecks
        where the plain tile has them), the rest through the legend."""
        gl = {".": base, "l": base + "_l", "d": base + "_d"}
        rows = art_rows(text)
        return [[sc.m(ch_legend[c]) if c != "." else sc.m(gl[plain_rows[y][x]])
                 for x, c in enumerate(row)] for y, row in enumerate(rows)]

    # --- textures ---------------------------------------------------------------
    plain = sc.pattern("slab_plain", ground({}, "\n".join(["........"] * 8), "slab_plain"))
    pl = {".": sc.m("slab_plain"), "l": sc.m("slab_plain_l"), "d": sc.m("slab_plain_d")}
    jn = {".": sc.m("slab"), "l": sc.m("slab_l"), "d": sc.m("slab_d")}
    field = np.zeros((32, 32), dtype=np.int32)
    for ty in range(4):
        for tx in range(4):
            jx, jy = tx == JOINT_X, ty == JOINT_Y
            leg = jn if (jx or jy) else pl
            for y in range(8):
                for x in range(8):
                    m = leg[plain_rows[y][x]]
                    if (jx and x == 0) or (jy and y == 0):
                        m = sc.m("joint")
                    field[ty * 8 + y, tx * 8 + x] = m
    slab = sc.pattern("slab", field)
    P = {}

    def tex(name, legend, text, base="slab"):
        P[name] = sc.pattern(name, ground(legend, text, base))

    G = {"g": "grass", "l": "grass_l", "d": "grass_d", "m": "mow", "M": "mow_l"}
    P["grass"] = sc.art("grass", G, """
        gggggggg
        ggglgggg
        gggggggg
        ggggggdg
        gdgggggg
        gggggggg
        gggglggg
        gggggggg""")
    P["mow"] = sc.art("mow", G, """
        mmmmmmmm
        mmmmmMmm
        mmmmmmmm
        mMmmmmmm
        mmmmmmmm
        mmmmmmgm
        mmmMmmmm
        mmmmmmmm""")
    P["fence"] = sc.art("fence", {"k": "fence_k", "m": "fence_m"}, """
        kkkkkkkk
        kmkmkmkm
        mkmkmkmk
        kmkmkmkm
        mkmkmkmk
        kmkmkmkm
        mkmkmkmk
        kkkkkkkk""")
    P["start"] = sc.art("start", {"W": "start_w", "K": "start_k"},
                        "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))
    W = {"W": "paint_w", "Y": "paint_y", "k": "paint_k", "r": "rubber", "R": "rubber_l"}
    tex("white", W, "\n".join(["WWWWWWWW"] * 8))
    tex("edge_h", W, "\n".join(["........"] * 2 + ["WWWWWWWW"] * 4 + ["........"] * 2))
    tex("dash_h", W, "\n".join(["........"] * 3 + ["WWWWWWWW"] * 2 + ["........"] * 3))
    tex("taxi_h", W, "\n".join(["........"] * 2 + ["kkkkkkkk", "YYYYYYYY", "YYYYYYYY", "kkkkkkkk"]
                               + ["........"] * 2))
    tex("taxi_v", W, "\n".join(["..kYYk.."] * 8))
    tex("taxi_x", W, "\n".join(["..kYYk.."] * 2 + ["kkkYYkkk", "YYYYYYYY", "YYYYYYYY", "kkkYYkkk"]
                               + ["..kYYk.."] * 2))
    tex("hold", W, """
        YYYYYYYY
        kkkkkkkk
        YYYYYYYY
        kkkkkkkk
        YYYkkYYY
        kkkkkkkk
        YYYkkYYY
        ........""")
    tex("hazard", W, """
        YYYYkkkk
        kYYYYkkk
        kkYYYYkk
        kkkYYYYk
        kkkkYYYY
        YkkkkYYY
        YYkkkkYY
        YYYkkkkY""")
    tex("skid1", W, """
        ........
        ........
        RRRRRRRR
        rrrrrrrr
        ........
        ........
        RRRRRRRR
        ........""")
    tex("skid2", W, """
        ........
        RRRRRRRR
        rrrrrrrr
        rrrrrrrr
        rrrrrrrr
        RRRRRRRR
        ........
        ........""")
    tex("skid3", W, """
        ........
        ........
        ........
        RRRRRRRR
        RRRRRRRR
        ........
        ........
        ........""")
    tex("shade", {"s": "shade_s"}, "\n".join(["ssssssss"] * 8))
    tex("stain", W, """
        ........
        ...RR...
        ..RrrR..
        .RrrrrR.
        ..RrrR..
        ...RRr..
        ........
        ........""")
    P["shade_g"] = sc.art("shade_g", {"s": "shade_g"}, "\n".join(["ssssssss"] * 8))
    B = {"h": "hang", "H": "hang_d", "L": "hang_l", "o": "door", "O": "door_l",
         "t": "term", "T": "term_d", "u": "unit", "q": "glass", "Q": "glass_l",
         "c": "cargo", "C": "cargo_d", "e": "cargo_l", "k": "dark",
         "1": "box_r", "2": "box_b", "3": "box_g", "4": "box_o",
         "w": "obj_w", "v": "obj_g", "n": "obj_k", "x": "tower", "X": "tower_d", "b": "beacon"}
    P["hangar"] = sc.art("hangar", B, "\n".join(["hhhHhhhL"] * 8))
    P["hridge"] = sc.art("hridge", B, "\n".join(["hhhHhhhL"] * 3 + ["LLLLLLLL", "HHHHHHHH"]
                                                + ["hhhHhhhL"] * 3))
    P["hdoor"] = sc.art("hdoor", B, "\n".join(["HHHHHHHH", "oooooooO", "oooooooO", "oooooooO",
                                               "oooooooO", "oooooooO", "oooooooO", "kkkkkkkk"]))
    P["term"] = sc.art("term", B, """
        tttttttT
        tttttttT
        tttttttT
        tttttttT
        tttttttT
        tttttttT
        tttttttT
        TTTTTTTT""")
    P["tunit"] = sc.art("tunit", B, """
        tttttttT
        tuuuuutT
        tuTTTutT
        tuTTTutT
        tuuuuutT
        tttttttT
        tttttttT
        TTTTTTTT""")
    P["glass"] = sc.art("glass", B, "\n".join(["kkkkkkkk", "qqqQqqqQ", "qqqQqqqQ", "qqQqqqQq",
                                              "qqQqqqQq", "qQqqqQqq", "qQqqqQqq", "kkkkkkkk"]))
    P["bridge"] = sc.art("bridge", B, "\n".join(["kTttttTk"] * 8))
    P["croof"] = sc.art("croof", B, "\n".join(["cccCccce"] * 8))
    P["cridge"] = sc.art("cridge", B, "\n".join(["cccCccce"] * 3 + ["eeeeeeee", "CCCCCCCC"]
                                                + ["cccCccce"] * 3))
    for c in "1234":
        P["box" + c] = sc.art("box" + c, B, "\n".join(
            ["kkkkkkkk"] + [f"k{c}{c}k{c}{c}{c}k"] * 6 + ["kkkkkkkk"]))
    tex("truck_a", B, """
        ........
        .wwwwwww
        .wvvvvvv
        .wvvvvvv
        .wvvvvvv
        .wwwwwww
        .kk..kk.
        ........""")
    tex("truck_b", B, """
        ........
        ww.3333.
        vv.3nn3.
        vv.3nn3.
        vv.3333.
        ww.3333.
        .kk.kk..
        ........""")
    tex("carts", B, """
        ........
        .11.22..
        .11k22k.
        ........
        ..44.11.
        ..44k11k
        ........
        ........""")
    P["tbase"] = sc.art("tbase", B, "\n".join(["bbbbwwww"] * 4 + ["wwwwbbbb"] * 4))
    P["beacon"] = sc.art("beacon", B, """
        wwwwwwww
        wwwwwwww
        wwkkkkww
        wwkbbkww
        wwkbbkww
        wwkkkkww
        wwwwwwww
        wwwwwwww""")
    P["hatch"] = sc.art("hatch", B, """
        wwwwwwww
        wwvvvvww
        wvwwwwvw
        wvwnnwvw
        wvwnnwvw
        wvwwwwvw
        wwvvvvww
        wwwwwwww""")
    tex("engine", B, """
        ........
        .vvvvvv.
        .vwwwwv.
        .vwwwwv.
        .vwwwwv.
        .vwwwwv.
        .vnnnnv.
        ..nnnn..""")
    cone_leg = {"k": "cone_k", "o": "cone_o", "O": "cone_O", "w": "cone_w", "s": "cone_s"}
    cone = sc.pattern("cone", ground(cone_leg, CONE_UP, "cone_g"))
    lie_n = sc.pattern("cone_n", ground(cone_leg, CONE_LIE, "cone_g"))
    lie_s = sc.pattern("cone_s", ground(cone_leg, "\n".join(art_rows(CONE_LIE)[::-1]), "cone_g"))

    # --- the plan, on the tile grid ---------------------------------------------
    ty, tx = np.mgrid[0:CELLS, 0:CELLS]
    paved = (R(560, 3200, 3560, 3400)            # runway 09/27
             | R(560, 2800, 1120, 3200)          # the turn pad
             | R(1120, 2824, 3320, 2976)         # taxiway Alpha
             | R(1120, 2600, 2424, 2824)         # the slalom pad
             | R(2424, 2016, 2592, 2824)         # Bravo
             | R(1584, 2184, 2424, 2600)         # the cargo apron
             | R(1416, 2016, 2592, 2184)         # the cargo lane
             | R(1416, 720, 3088, 2016)          # Echo and the terminal apron
             | R(2920, 1344, 3656, 2016)         # the hangar apron
             | R(3320, 2016, 3488, 3200)         # Charlie
             | R(1440, 2976, 1576, 3200)         # connector A1
             | R(2144, 2976, 2280, 3200)         # connector A2
             | R(2864, 2336, 3024, 2496)         # the helipad
             | R(1104, 1520, 1416, 1840)         # the fuel farm
             | R(2592, 2232, 2664, 2824)         # the cargo stands east of Bravo
             | R(3032, 736, 3160, 864)           # the tower's pad
             | R(3216, 3096, 3320, 3200))        # the fillet where Charlie meets the runway
    diag = {}                                    # corner cut off the pavement -> tiles

    def chamfer(cx, cy, n, sx, sy):
        """cut the pavement's corner at tile (cx, cy) (the corner tile itself,
        the pavement running sx, sy = +-1 away from it): n tiles a side."""
        key = {(1, 1): "nw", (-1, 1): "ne", (1, -1): "sw", (-1, -1): "se"}[(sx, sy)]
        for i in range(n):
            for j in range(n - i):
                paved[cy + sy * j, cx + sx * i] = False
            diag.setdefault(key, []).append((cx + sx * i, cy + sy * (n - i)))
        diag[key].append((cx + sx * n, cy))
    chamfer(1416 // 8, 720 // 8, 28, 1, 1)       # the Apron Sweep's outside
    chamfer(560 // 8, 2800 // 8, 20, 1, 1)       # the turn pad
    chamfer(560 // 8, 3399 // 8, 10, 1, -1)
    chamfer(3216 // 8, 3096 // 8, 12, 1, 1)      # the Threshold corner's inside
    ring = R(320, 400, 3776, 3696) & ~R(328, 408, 3768, 3688)
    jointcell = ((tx % 4) == JOINT_X) | ((ty % 4) == JOINT_Y)
    hard = np.zeros_like(paved)                  # cells no cone may take
    ink = Ink()                                  # paint on the concrete
    obj = Ink()                                  # things standing on it
    lay = {}                                     # texture name -> cells

    def put(name, mask):
        lay[name] = lay.get(name, np.zeros_like(paved)) | mask

    # --- runway 09/27 ---------------------------------------------------------------
    ROW = 3300 // 8                              # 412: the centre line's tile row
    put("edge_h", (R(560, 3208, 3560, 3216) & ~R(560, 3200, 1120, 3400) & ~R(1440, 3200, 1576, 3400)
                   & ~R(2144, 3200, 2280, 3400) & ~R(3320, 3200, 3488, 3400))
        | R(560, 3384, 3560, 3392))
    dash = R(1056, ROW * 8, 2960, ROW * 8 + 8) & (((tx - 2) % 8) < 5) & ~R(2640, 3200, 2816, 3400)
    put("dash_h", dash)
    white = np.zeros_like(paved)
    keys = [ROW + d for d in (-10, -6, -4, -2, 2, 4, 6, 10)]      # not the cone rows (+-8)
    for r in keys:
        white |= R(3112, r * 8, 3168, r * 8 + 8)
        if abs(r - ROW) < 8:                     # (09's outer keys: the Turnpad's wall stands there)
            white |= R(856, r * 8, 896, r * 8 + 8)
    for r in range(ROW - 10, ROW + 11):          # the threshold bar of 27
        if abs(r - ROW) != 8:
            white |= R(3176, r * 8, 3192, r * 8 + 8)
    for d in (3, 5, 7):                          # touchdown zone: three bars a side
        white |= R(2824, (ROW - d) * 8, 2904, (ROW - d) * 8 + 8)
        white |= R(2824, (ROW + d) * 8, 2904, (ROW + d) * 8 + 8)
    white |= R(2400, (ROW - 6) * 8, 2512, (ROW - 2) * 8) | R(2400, (ROW + 3) * 8, 2512, (ROW + 7) * 8)
    for d in (3, 5):                             # ...two bars, then one
        white |= R(2200, (ROW - d) * 8, 2280, (ROW - d) * 8 + 8)
        white |= R(2200, (ROW + d) * 8, 2280, (ROW + d) * 8 + 8)
    white |= R(2000, (ROW - 4) * 8, 2080, (ROW - 2) * 8) | R(2000, (ROW + 3) * 8, 2080, (ROW + 5) * 8)
    put("white", white)
    hard |= white
    # the numbers: 27 for a driver heading west, 09 upside down to him
    glyph(ink, 1, "paint_w", "2", 2968 // 8, ROW + 7, "W")
    glyph(ink, 1, "paint_w", "7", 2968 // 8, ROW - 2, "W")
    glyph(ink, 1, "paint_w", "0", 1040 // 8 - 1, ROW - 7, "E")
    glyph(ink, 1, "paint_w", "9", 1040 // 8 - 1, ROW + 2, "E")
    # the displaced threshold's arrows, east of the bar, pointing down the runway
    for ax in (3248, 3384, 3480):
        ink.box(1, "paint_w", ax + 16, ROW * 8, ax + 64, ROW * 8 + 8)
        ink.poly(1, "paint_w", [(ax, ROW * 8 + 4), (ax + 16, ROW * 8 - 12), (ax + 16, ROW * 8 + 20)])
    # skid marks: the touchdown zones of 27 (east) and 09 (west)
    for (cx, n) in ((2520, 46), (1300, 22)):
        for _ in range(n):
            r = ROW + int(rng.choice([-4, -3, -3, -2, -2, -1, 1, 2, 2, 3, 3, 4]))
            x0 = int(cx + rng.normal(0, 190)) // 8 * 8
            ln = int(rng.integers(6, 30)) * 8
            kind = ("skid2", "skid1", "skid1", "skid3", "skid3")[int(rng.integers(0, 5))]
            if abs(r - ROW) == 1 and kind == "skid2":
                kind = "skid1"
            m = R(max(1056, x0), r * 8, min(2960, x0 + ln), r * 8 + 8) if x0 + ln > 1056 else None
            if m is not None:
                put(kind, m & ~R(2640, 3200, 2808, 3400) & ~white)
    # --- taxi lines ----------------------------------------------------------------
    th = (R(880, 2896, 3408, 2904) | R(1496, 2096, 2512, 2104) | R(1904, 800, 3008, 808))
    tv = (R(2504, 2096, 2512, 2904) | R(1496, 1208, 1504, 2104) | R(3000, 800, 3008, 1456)
          | R(3400, 1952, 3408, 3200) | R(1504, 2896, 1512, 3200) | R(2208, 2896, 2216, 3200))
    put("taxi_h", th & ~tv)
    put("taxi_v", tv & ~th)
    put("taxi_x", th & tv)
    put("hold", R(1440, 3168, 1576, 3176) | R(2144, 3168, 2280, 3176) | R(3320, 3168, 3488, 3176))
    # --- the start line and the grid -----------------------------------------------------
    fx, fy = float(np.sin(cl.h[0])), float(-np.cos(cl.h[0]))
    rx, ry = float(np.cos(cl.h[0])), float(np.sin(cl.h[0]))
    assert abs(fx + 1.0) < 1e-9, "RUNWAY 27 starts heading west"
    sx, sy = int(round(cl.x[0])), int(round(cl.y[0]))
    chq = R(sx - 8, sy - 60, sx, sy + 60)
    hard |= chq
    gridpolys, under = [], np.zeros_like(paved)
    for (x, y, h) in cl.grid_slots():
        for a, b in (((-7, 9), (7, 11)), ((-7, 3), (-5, 9)), ((5, 3), (7, 9))):
            px = sorted((x + rx * a[0] + fx * a[1], x + rx * b[0] + fx * b[1]))
            py = sorted((y + ry * a[0] + fy * a[1], y + ry * b[0] + fy * b[1]))
            gridpolys.append(box(px[0], py[0], px[1], py[1]))
            under[int(py[0] // 8):int((py[1] - 1e-6) // 8) + 1,
                  int(px[0] // 8):int((px[1] - 1e-6) // 8) + 1] = True
    hard |= under
    # --- the course's own paint: chevrons before the corners -------------------------------
    for i, p in enumerate(cl.pieces):
        prev = cl.pieces[i - 1]
        if p.kind != "A" or prev.kind != "S" or prev.length < 300 or p.length < 150:
            continue
        a, _ = cl.piece_range(i)
        sg = p.sign
        # (the Turnpad's stand further back: the 09 lies where they would)
        for back in ((232.0, 328.0, 424.0) if p.vertex == 1 else (104.0, 200.0, 296.0)):
            if back + 100 > prev.length:
                continue
            o, r, f = SC.snap_frame(cl, a - back)
            if abs(r[0]) + abs(r[1]) > 1.5:
                continue
            for q in ([(-32 * sg, 0), (-16 * sg, 0), (16 * sg, 32), (0, 32)],
                      [(0, 32), (16 * sg, 32), (-16 * sg, 64), (-32 * sg, 64)]):
                ink.poly(1, "paint_y", [(o[0] + r[0] * u + f[0] * v, o[1] + r[1] * u + f[1] * v)
                                        for u, v in q])
    # ...and one half way round the Turnpad, where the 180 shows only its outer wall
    for i, p in enumerate(cl.pieces):
        if p.kind == "A" and p.vertex == 2:
            a, _ = cl.piece_range(i)
            o, r, f = SC.snap_frame(cl, a - 24.0)
            for q in ([(-32, 0), (-16, 0), (16, 32), (0, 32)], [(0, 32), (16, 32), (-16, 64), (-32, 64)]):
                ink.poly(1, "paint_y", [(o[0] + r[0] * u + f[0] * v, o[1] + r[1] * u + f[1] * v)
                                        for u, v in q])
    # --- buildings and what stands on the aprons ----------------------------------------
    wall = np.zeros_like(paved)
    shade = np.zeros_like(paved)

    def building(x0, y0, x1, y1):
        m = R(x0, y0, x1, y1)
        nonlocal wall, shade
        wall |= m
        shade |= (R(x0 + 8, y1, x1 + 8, y1 + 8) | R(x1, y0 + 8, x1 + 8, y1 + 8))
        return m
    h1 = building(3248, 1352, 3648, 1616)        # the north-east hangar
    h2 = building(2656, 1664, 3040, 1928)        # the south-west hangar: dead ahead of the leg from Tower Corner
    put("hangar", h1 | h2)
    put("hridge", R(3248, 1480, 3648, 1488) | R(2656, 1792, 3040, 1800))
    put("hdoor", R(3248, 1608, 3648, 1616) | R(2656, 1664, 3040, 1672))
    term = building(1960, 1056, 2704, 1296) | building(1784, 1168, 1960, 1296)
    put("term", term)
    put("tunit", term & ((tx % 6) == 3) & ((ty % 5) == 2))
    put("glass", R(1960, 1056, 2704, 1064) | R(1784, 1168, 1960, 1176))
    # the cargo shed stands in the corner Bravo turns round, its stacks of
    # containers either side of Bravo: "between the cargo stands"
    shed = building(1688, 2200, 2408, 2392)
    put("croof", shed)
    put("cridge", R(1688, 2288, 2408, 2296))
    put("hazard", R(1672, 2184, 2424, 2192) | R(1672, 2184, 1680, 2408) | R(1672, 2400, 2424, 2408)
        | R(2416, 2184, 2424, 2408) | R(2592, 2232, 2664, 2240))
    stack = ((R(1704, 2424, 2392, 2456) & ((tx % 5) != 0)) | (R(1616, 2216, 1648, 2376) & ((ty % 4) != 0))
             | (R(2608, 2248, 2640, 2800) & ((ty % 5) != 0)))
    pick = (tx * 3 + ty * 5 + (tx // 5)) % 4
    for c in range(4):
        put(f"box{c + 1}", stack & (pick == c))
    wall |= stack
    # the terminal's stands: the airliners stand nose in, their tails 24
    # texels behind the cones of the Apron Sweep and the north apron; two
    # more on remote stands beside Echo
    stands = [(1800, 992, "liv_t", 1168), (1976, 888, "liv_r", 1056), (2160, 888, "liv_t", 1056),
              (2344, 888, "liv_r", 1056), (2528, 888, "liv_t", 1056),
              (1584, 1480, "liv_r", 0), (1584, 1680, "liv_t", 0),
              # ...and two on the OUTSIDE of the Apron Sweep, nose to the course: the
              # driver comes up Echo straight at one and sweeps round them
              (1440, 960, "liv_r", -1), (1624, 776, "liv_t", -1)]
    for (x0, y0, liv, face) in stands:
        jet(obj, x0, y0, liv)
        put("engine", R(x0 + 88, y0 + 72, x0 + 96, y0 + 88) | R(x0 + 32, y0 + 72, x0 + 40, y0 + 88))
        if face > 0:                             # a jet bridge from the terminal to the nose
            put("bridge", R(x0 + 72, y0 + 96, x0 + 80, face))
        if face < 0:
            continue
        put("carts", R(x0 + 16, y0 + 96, x0 + 40, y0 + 104) | R(x0 + 96, y0 + 104, x0 + 112, y0 + 112))
        put("stain", R(x0 + 88, y0 + 96, x0 + 96, y0 + 104))
    # the fuel farm beside Echo: four tanks, a tanker
    for (x0, y0) in ((1128, 1544), (1272, 1544), (1128, 1688), (1272, 1688)):
        obj.poly(0, "shade_s", octagon(x0 + 8, y0 + 8, 112, 32))
        obj.poly(1, "obj_w", octagon(x0, y0, 112, 32))
        put("hatch", R(x0 + 48, y0 + 48, x0 + 64, y0 + 64))
    for (x0, y0) in ((1112, 1664), (1600, 2424), (2344, 2520), (2600, 1704), (1840, 1416)):
        put("truck_a", R(x0, y0, x0 + 8, y0 + 8))
        put("truck_b", R(x0 + 8, y0, x0 + 16, y0 + 8))
    # the taxiways' names on their centre lines
    letter(ink, "A", 1040, 2900, "E")
    letter(ink, "B", 2508, 2484, "N")
    letter(ink, "C", 3404, 2400, "S")
    letter(ink, "E", 1500, 1760, "N")
    # the control tower, outside Tower Corner, and its long shadow
    TX, TY = 3056, 760
    for k in range(6, 34):
        for w_ in range(10):
            sx_, sy_ = TX + 8 * k + 8 * w_ - 16, TY + 8 * k + 8
            tri(obj, 0, "shade_s" if paved[sy_ // 8, sx_ // 8] else "shade_g", sx_, sy_)
    put("tbase", building(TX, TY, TX + 80, TY + 80))
    obj.poly(1, "obj_k", octagon(TX + 8, TY + 8, 64, 16))
    obj.poly(2, "obj_w", octagon(TX + 24, TY + 24, 32, 8))
    put("beacon", R(TX + 32, TY + 32, TX + 48, TY + 48))
    # the localiser hut at the runway's end: red and white, dead ahead of the
    # longest straight — the brake marker for the Turnpad
    put("tbase", building(608, 3264, 672, 3328))
    # the helipad: an H in a box
    HX, HY = 2864, 2336
    hp = (R(HX + 16, HY + 16, HX + 144, HY + 24) | R(HX + 16, HY + 136, HX + 144, HY + 144)
          | R(HX + 16, HY + 16, HX + 24, HY + 144) | R(HX + 136, HY + 16, HX + 144, HY + 144)
          | R(HX + 48, HY + 40, HX + 64, HY + 120) | R(HX + 96, HY + 40, HX + 112, HY + 120)
          | R(HX + 64, HY + 72, HX + 96, HY + 88))
    put("white", hp)

    # --- what the cells are -----------------------------------------------------------------
    objm = obj.touched.copy()
    on_obj = objm | wall
    for name in ("engine", "bridge", "carts", "hatch", "truck_a", "truck_b", "beacon", "stain"):
        on_obj |= lay.get(name, np.zeros_like(paved))
    under |= ink.touched | (objm & paved)
    hard |= ink.touched | on_obj | shade
    for key, cells in diag.items():
        for (cx, cy) in cells:
            hard[cy, cx] = True
    assert not (on_obj & ~paved & ~R(TX - 32, TY - 8, TX + 368, TY + 368)).any(), \
        "something stands on the grass"

    # --- the cones ----------------------------------------------------------------------------
    allowed = paved & ~hard
    layc = AC.layout(cl, allowed, F.D)
    if layc["holes"]:
        raise ValueError(f"airport: the cone walls have holes at {layc['holes'][:6]}")
    cones = np.zeros_like(paved)
    for cx, cy in layc["walls"] + layc["pairs"]:
        assert allowed[cy, cx] and not cones[cy, cx], (cx, cy)
        cones[cy, cx] = True
    # the Slalom's gates: three pointer cones on the inside of each, lying
    # with their tips to the gate
    ptr = {"n": np.zeros_like(paved), "s": np.zeros_like(paved)}
    for i, p in enumerate(cl.pieces):
        if p.kind != "A" or p.vertex not in (3, 4, 5, 6):
            continue
        a, b = cl.piece_range(i)
        j = cl.at_s((a + b) / 2)
        inx, iny = math.cos(cl.h[j]) * p.sign, math.sin(cl.h[j]) * p.sign    # towards the inside
        assert abs(iny) > 0.9, "a slalom gate's inside is north or south"
        iny = 1.0 if iny > 0 else -1.0
        cx, cy0 = AC.nearest(cl.x[j] + inx * 64.0, cl.y[j] + 64.0 * iny, inx, iny)
        k = 0
        for step in range(2, 12):
            cy = cy0 + int(iny) * step
            if allowed[cy, cx] and not cones[cy, cx] and not jointcell[cy, cx] and k < 3:
                ptr["n" if iny > 0 else "s"][cy, cx] = True     # tip towards the corridor
                k += 1
    # ...and a yellow-and-black bar across the corridor at each gate's apex,
    # from wall to wall: the four gates read as gates from the driver's seat
    gate = np.zeros_like(paved)
    for i, p in enumerate(cl.pieces):
        if p.kind != "A" or p.vertex not in (3, 4, 5, 6):
            continue
        a, b = cl.piece_range(i)
        j = cl.at_s((a + b) / 2)
        gx = int(round(cl.x[j])) // 8
        gy = int(round(cl.y[j])) // 8
        for d in range(-9, 10):
            if abs(F.D[gy + d, gx] - 0.0) < 58.0 and not cones[gy + d, gx] and not hard[gy + d, gx]:
                gate[gy + d, gx] = True
    lay["hazard"] = lay["hazard"] | gate
    n_ptr = int(ptr["n"].sum() + ptr["s"].sum())
    print(f"airport: {len(layc['walls'])} wall cones + {len(layc['pairs'])} on the straights "
          f"+ {n_ptr} pointers = {int(cones.sum()) + n_ptr}")

    # --- paint, bottom to top -------------------------------------------------------------------
    MARKS = ("white", "edge_h", "dash_h", "taxi_h", "taxi_v", "taxi_x", "hold", "hazard",
             "skid1", "skid2", "skid3")
    TOPS = ("engine", "bridge", "carts", "hatch", "beacon", "truck_a", "truck_b", "stain")
    diagm = np.zeros_like(paved)
    sc.z = 0
    sc.add_rect(P["grass"], 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 1
    nomow = SC.dilate(paved | wall | R(TX - 32, TY - 8, TX + 368, TY + 368), 2)
    blocks(sc, P["mow"], ((ty // 6) % 2 == 0) & ~nomow)
    sc.z = 2
    blocks(sc, slab, paved)
    blocks(sc, P["fence"], ring)
    tris = {"nw": [(0, 0), (8, 0), (0, 8)], "ne": [(0, 0), (8, 0), (8, 8)],
            "sw": [(0, 0), (8, 8), (0, 8)], "se": [(8, 0), (8, 8), (0, 8)]}
    gtri = []
    for key, cells in diag.items():              # the pavement's 45-degree corners
        for (cx, cy) in cells:
            diagm[cy, cx] = True
            gtri.append(np.array([(cx * 8 + u, cy * 8 + v) for u, v in tris[key]], dtype=np.float32))
    sc.z = 3
    blocks(sc, plain, under | diagm)             # one ground under every polygon
    sc.z = 3.5
    sc.add_polys(P["grass"], gtri)
    sc.z = 4
    clear = paved & ~on_obj & ~under & ~diagm
    for name in MARKS:
        if name in lay:
            blocks(sc, P[name], lay[name] & (clear | (R(HX, HY, HX + 160, HY + 160) & paved)))
    blocks(sc, P["shade"], shade & paved & ~wall)
    blocks(sc, P["shade_g"], shade & ~paved & ~wall)
    ink.flush(sc, 5)
    sc.z = 6
    blocks(sc, P["start"], chq)
    sc.add_polys(sc.m("paint_w"), gridpolys)
    sc.z = 6.5
    for name, mask in lay.items():
        if name not in MARKS and name not in TOPS:
            blocks(sc, P[name], mask)
    obj.flush(sc, 7)
    sc.z = 8
    for name in TOPS:
        blocks(sc, P[name], lay[name])
    sc.z = 9
    blocks(sc, cone, cones)
    blocks(sc, lie_n, ptr["n"])
    blocks(sc, lie_s, ptr["s"])
