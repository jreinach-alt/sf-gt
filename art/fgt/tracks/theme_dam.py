#!/usr/bin/env python3
"""theme_dam.py — SUPERFORGE GT circuit 9, GREYWALL DAM: a dam and its reservoir.

No run-off (docs/fgt/newtracks_spec.md D4): a ribbon of light concrete between
deep water and a wall. The reservoir is INSIDE the loop, on the driver's left
all the way round; on his right stands a parapet (the dam's crest, with the
void behind it) or a rock face — except on the spillway bridge and on the
causeway, where it is water on both sides.

THE EDGE. scene_core.draw_road paints the concrete, its white edge line, the
start chequer and the grid, with no kerbs; `paint_edges` here then paints the
off-road part of every edge tile (the same lattice cuts: scene_core.road_edges)
  * where water lies beyond it: hazard yellow — on the straights yellow and
    black blocks, 16 texels of each along the lap; round the bends plain
    yellow (the black twin of every bend's edge tile is thirty tiles the
    floor has better uses for) — KERB, so it rumbles, about 4 texels wide,
    and then WATER;
  * where the wall stands beyond it: a grey gutter (KERB) — then the parapet.
So every edge tile is road or kerb whichever way its majority falls, the
drivable width is the whole road everywhere, and the first whole tile past
the edge is WATER (surface 8: the car is fished out) or WALL. Nothing else
borders the road: there is no grass and no sand on this floor.
art/fgt/tracks/dam_check.py proves it on the CONVERTED floor.

THE EDGE LATTICE. Every road edge is snapped to the COARSE lattice (4 texels:
scene_core.Q_COARSE) — a third of the edge tiles the fine one needs. That
lattice holds a straight edge exactly only on an axis-aligned leg through a
tile's middle and on a 45-degree leg whose x+y (or x-y) is 2 mod 4, which is
why the layout (track_defs.py NEW_CIRCUITS[9]) is octilinear with those
coordinates.

THE WATER. Whole tiles of 8 x 8 textures in deep blues, with sparse highlight
texels in two colours nothing but water uses — the materials `water_hi1` and
`water_hi2` — so the engine can shimmer the reservoir by cycling those two
palette entries. Everything a car can fall into is surface WATER; the river
far below the dam is WALL (nothing reaches it).

THE TILE BUDGET. As RUNWAY 27 (theme_airport.py): whole tiles of 8 x 8
textures for everything that repeats, flat polygons on the 8-texel grid with
45-degree edges for every shape, one uniform ground under each of them.
"""
from __future__ import annotations

import math

import numpy as np

import scene_core as SC
from scene_core import ROAD, KERB, WALL, START, WATER, dilate, erode

CELLS = SC.CELLS
JOINT = 64                # texels between the slabs' expansion joints
BRIDGE = (-264.0, 648.0)  # the spillway bridge: lap distance from the start line (y 1248 .. 2160)

MATS = [
    # the road: concrete slabs
    ("conc", "#a0a8b0", ROAD), ("conc_l", "#a8b0b8", ROAD), ("conc_d", "#98a0a8", ROAD),
    ("conc_dd", "#9098a0", ROAD), ("joint", "#788090", ROAD),
    ("line", "#e8f0f0", ROAD), ("bar_y", "#f0c020", ROAD), ("shade_r", "#7c8494", ROAD),
    ("stain", "#8c94a0", ROAD), ("stain_d", "#808894", ROAD),
    ("grate_k", "#303840", ROAD), ("grate_m", "#606870", ROAD),
    ("start_w", "#f8f8f8", START), ("start_k", "#181820", START),
    # the edges
    ("haz_y", "#f0c020", KERB), ("haz_k", "#202028", KERB), ("gutter", "#788090", KERB),
    # the water: hi1 and hi2 are the two entries the engine cycles
    ("water", "#184878", WATER), ("water_d", "#103c68", WATER),
    ("water_hi1", "#3878b0", WATER), ("water_hi2", "#285c98", WATER),
    ("shal", "#205888", WATER), ("shal_l", "#2c6ca0", WATER),
    ("chute", "#3474a0", WATER), ("chute_l", "#5090b8", WATER), ("foam", "#d8e8f0", WATER),
    # the parapet and what stands on it
    ("para", "#505868", WALL), ("para_l", "#687084", WALL), ("para_d", "#3c4254", WALL),
    ("ph_y", "#f0c020", WALL), ("ph_k", "#202028", WALL),
    ("lamp_w", "#f8f0c0", WALL), ("lamp_g", "#a8a488", WALL),
    ("sign_w", "#f0f0f0", WALL), ("sign_k", "#202028", WALL), ("sign_r", "#d03828", WALL),
    # rock
    ("rock", "#666a72", WALL), ("rock_l", "#7c8088", WALL), ("rock_d", "#52565e", WALL),
    ("rock_k", "#3c4048", WALL), ("scree", "#908c84", WALL),
    ("pine_d", "#1c4030", WALL), ("pine_m", "#2c5840", WALL), ("pine_l", "#44704c", WALL),
    # the void: the dam's downstream face and the valley below
    ("face_a", "#56627a", WALL), ("face_b", "#465068", WALL), ("face_c", "#363e54", WALL),
    ("streak", "#2c3448", WALL), ("vfloor", "#283038", WALL), ("vfloor_l", "#34404c", WALL),
    ("vforest", "#1c3028", WALL), ("river", "#2c6078", WALL), ("river_l", "#88b8c8", WALL),
    # buildings and machinery
    ("roof_r", "#a84830", WALL), ("roof_rd", "#883820", WALL), ("roof_rl", "#c86040", WALL),
    ("wallc", "#b8bcc0", WALL), ("wallc_d", "#8c9098", WALL),
    ("roof_g", "#606878", WALL), ("roof_gl", "#8890a0", WALL),
    ("steel", "#384858", WALL), ("steel_l", "#58708c", WALL),
    ("yel", "#f0c020", WALL), ("yel_d", "#b88c10", WALL), ("dark", "#202830", WALL),
    ("buoy_o", "#f07020", WALL), ("hull", "#e0e0d8", WALL), ("deck", "#a87848", WALL),
]

# the north arm of the reservoir, beyond the causeway (corners 8 mod 16)
ARM = [(1608, 984), (1608, 840), (1720, 728), (1720, 600), (1880, 440), (1880, 376), (1976, 280),
       (2200, 280), (2264, 344), (2392, 344), (2456, 280), (2600, 280), (2792, 472), (2792, 520),
       (3064, 792), (3064, 984)]


# --- small tools ---------------------------------------------------------------------
def blocks(sc, material, mask):
    """whole tiles, merged in horizontal runs."""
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


def up2(m):
    return np.repeat(np.repeat(m, 2, axis=0), 2, axis=1)


def inside_poly(poly, px, py):
    """even-odd point-in-polygon for arrays of points."""
    ins = np.zeros(px.shape, dtype=bool)
    n = len(poly)
    for a in range(n):
        (xa, ya), (xb, yb) = poly[a], poly[(a + 1) % n]
        if ya != yb:
            ins ^= ((ya > py) != (yb > py)) & (px < (xb - xa) * (py - ya) / (yb - ya) + xa)
    return ins


def cells16(poly):
    """an octilinear polygon whose corners are 8 mod 16 -> the 256 x 256 mask
    scene_core.add_mask(.., 16) draws as that polygon: the cells whose centre
    is inside it or on its outline."""
    assert all(x % 16 == 8 and y % 16 == 8 for x, y in poly), poly
    g = np.arange(256) * 16.0 + 8.0
    gx, gy = np.meshgrid(g, g)
    m = np.zeros((256, 256), dtype=bool)
    for dx in (-0.25, 0.25):
        for dy in (-0.25, 0.25):
            m |= inside_poly(poly, gx + dx, gy + dy)
    return m


def full512(m256):
    """the tiles add_mask(m256, 16) covers whole."""
    u = up2(m256)
    return u & np.roll(u, 1, 0) & np.roll(u, 1, 1) & np.roll(np.roll(u, 1, 0), 1, 1)


def octagon(x0, y0, size, cut):
    s, c = size, cut
    return [(x0 + c, y0), (x0 + s - c, y0), (x0 + s, y0 + c), (x0 + s, y0 + s - c),
            (x0 + s - c, y0 + s), (x0 + c, y0 + s), (x0, y0 + s - c), (x0, y0 + c)]


class Ink:
    """flat convex polygons on the 8-grid (45-degree edges allowed), kept per
    layer and material, with the tiles they touch — so one ground can be kept
    under all of them."""

    def __init__(self):
        self.layers = {}
        self.touched = np.zeros((CELLS, CELLS), dtype=bool)

    def poly(self, z, mat, pts):
        p = np.asarray(pts, dtype=np.float32)
        assert np.all(p % 4 == 0), pts
        self.layers.setdefault((z, mat), []).append(p)
        x0, y0 = np.floor(p.min(axis=0) / 8).astype(int)
        x1, y1 = np.ceil(p.max(axis=0) / 8).astype(int)
        gx, gy = np.meshgrid(np.arange(x0 * 8, x1 * 8) + 0.5, np.arange(y0 * 8, y1 * 8) + 0.5)
        ins = inside_poly([tuple(v) for v in p], gx, gy)
        self.touched[y0:y1, x0:x1] |= ins.reshape(y1 - y0, 8, x1 - x0, 8).any(axis=(1, 3))

    def box(self, z, mat, x0, y0, x1, y1):
        self.poly(z, mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

    def flush(self, sc, zbase):
        for (z, mat) in sorted(self.layers):
            sc.z = zbase + z * 0.1
            sc.add_polys(sc.m(mat), self.layers[(z, mat)])


# --- the lap -------------------------------------------------------------------------
def lap_ranges(cl):
    """the stretches of the lap (centre-line distance from the start line)
    where the water is on BOTH sides — the spillway bridge on the start
    straight and the causeway across the north arm — and each corner's
    (from, to) by control point."""
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    causeway = (arc[8][1] + 48.0, arc[11][0] - 8.0)      # Silo Corner's exit .. the gate kink
    return dict(bridge=BRIDGE, causeway=causeway, arc=arc, L=cl.length)


def between(F, cl, a, b):
    return ((F.s - a) % cl.length) < (b - a)


def paint_edges(sc, cl, F, road, wet_right, hazard, gutter):
    """the off-road part of every edge tile: hazard yellow where the water is
    beyond (`hazard` = (yellow, black): black blocks every other 16 texels of
    lap on the straights), `gutter` where the wall is. Returns the tile masks
    (edge, shoulder): the tiles the edge cuts, and the whole tiles past an
    edge that runs along a tile side (painted too)."""
    kw = (np.zeros(cl.n), np.zeros(cl.n))
    cuts, runs = SC.road_edges(cl, kw, SC.Q_COARSE, SC.Q_COARSE, 0.0)
    out = {0: [], 1: [], 2: []}                          # hazard yellow, hazard black, gutter
    edge = np.zeros((CELLS, CELLS), dtype=bool)
    shoulder = np.zeros_like(edge)
    straight = cl.k[F.near] == 0.0

    def kind(tx, ty):
        tx, ty = tx % CELLS, ty % CELLS
        if F.right[ty, tx] and not wet_right[ty, tx]:
            return 2
        return int(F.s[ty, tx] // 16) % 2 if straight[ty, tx] else 0

    for (tx, ty), (P, Q, n, _kerb, _order) in cuts.items():
        edge[ty % CELLS, tx % CELLS] = True
        sq = [(tx * 8.0, ty * 8.0), (tx * 8.0 + 8, ty * 8.0), (tx * 8.0 + 8, ty * 8.0 + 8),
              (tx * 8.0, ty * 8.0 + 8)]
        o = SC.clip_half(sq, P[0], P[1], -n[0], -n[1])
        if len(o) >= 3:
            out[kind(tx, ty)].append(o)
    for P, Q, n, _kerb, _order in runs:
        mx, my = (P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2
        tout = (int(math.floor((mx - 4 * n[0]) / 8)), int(math.floor((my - 4 * n[1]) / 8)))
        if tout in cuts:
            continue
        shoulder[tout[1] % CELLS, tout[0] % CELLS] = True
        out[kind(*tout)].append([P, Q, (Q[0] - 8 * n[0], Q[1] - 8 * n[1]),
                                 (P[0] - 8 * n[0], P[1] - 8 * n[1])])
    # ...and any other tile that touches a whole road tile side to side (an
    # edge that follows a tile side for less than a tile): a whole tile of it,
    # so no wall or water tile ever stands against the road itself
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        nb = np.roll(np.roll(road, dy, 0), dx, 1) & ~road & ~edge & ~shoulder
        for ty, tx in zip(*np.nonzero(nb)):
            shoulder[ty, tx] = True
            out[kind(int(tx), int(ty))].append([(tx * 8.0, ty * 8.0), (tx * 8.0 + 8, ty * 8.0),
                                                (tx * 8.0 + 8, ty * 8.0 + 8), (tx * 8.0, ty * 8.0 + 8)])
    sc.add_polys(hazard[0], out[0])
    sc.add_polys(hazard[1], out[1])
    sc.add_polys(gutter, out[2])
    return edge, shoulder & ~edge


def textures(sc):
    """every 8 x 8 texture of the floor, by name."""
    P = {}
    L = {".": "conc", "l": "conc_l", "d": "conc_d", "D": "conc_dd", "j": "joint", "Y": "bar_y",
         "s": "stain", "S": "stain_d", "k": "grate_k", "m": "grate_m",
         "W": "start_w", "K": "start_k",
         "w": "water", "v": "water_d", "1": "water_hi1", "2": "water_hi2", "h": "shal",
         "H": "shal_l", "c": "chute", "f": "foam", "F": "chute_l",
         "p": "para", "P": "para_l", "q": "para_d", "y": "ph_y", "x": "ph_k",
         "L": "lamp_w", "g": "lamp_g", "b": "sign_w", "B": "sign_k", "r": "sign_r"}

    def tex(name, text, legend=L):
        P[name] = sc.art(name, legend, text)

    def over(base, text):
        """a texture drawn over another: '.' keeps the base's texel."""
        b = [r.strip() for r in base.strip().split("\n")]
        rows = [r.strip() for r in text.strip().split("\n")]
        return "\n".join("".join(b[y][x] if c == "." else c for x, c in enumerate(r))
                         for y, r in enumerate(rows))

    CONC = """
        ........
        .....l..
        ..d.....
        ........
        ......d.
        .l......
        ........
        ....l..."""
    tex("conc", CONC)
    tex("concb", """
        dddddddd
        ddDddddd
        dddddd.d
        dddddddd
        d.dddddd
        dddddDdd
        dddddddd
        ddd.dddd""")
    tex("joint_h", over(CONC, "jjjjjjjj\n" + "\n".join(["........"] * 7)))
    tex("joint_v", over(CONC, "\n".join(["j......."] * 8)))
    tex("joint_d1", over(CONC, "\n".join("." * i + "j" + "." * (7 - i) for i in range(8))))
    tex("joint_d2", over(CONC, "\n".join("." * (7 - i) + "j" + "." * i for i in range(8))))
    tex("bar", "\n".join(["YYYYYYYY"] * 8))
    # a bridge deck's steel finger joint, across the road (N-S travel, E-W travel)
    FJ = ["kkkkkkkk", "mkmkmkmk", "mkmkmkmk", "kkkkkkkk", "kmkmkmkm", "kmkmkmkm", "kkkkkkkk", "jjjjjjjj"]
    tex("finger_h", "\n".join(FJ))
    tex("finger_v", "\n".join("".join(FJ[x][y] for x in range(8)) for y in range(8)))
    tex("stain", over(CONC, """
        ........
        ...ss...
        ..sSSs..
        ..sSSss.
        .ssSSs..
        ..sSs...
        ...s....
        ........"""))
    tex("grate", over(CONC, """
        ........
        .kkkkkk.
        .kmkmkk.
        .kmkmkk.
        .kmkmkk.
        .kmkmkk.
        .kkkkkk.
        ........"""))
    tex("start", "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))
    # --- water ---------------------------------------------------------------------
    WATER_A = """
        wwwwwwww
        wvvvwwww
        wwwww11w
        wwwwwwww
        wwwwvvvw
        w22wwwww
        wwwwwwww
        vvwwwwwv"""
    tex("water_a", WATER_A)
    tex("water_b", """
        wwwwvvww
        w11wwwww
        wwwwwwww
        vvvwwwww
        wwwwww2w
        wwwvvwww
        wwwwwwww
        ww2wwwww""")
    tex("water_c", """
        ww111www
        wwwwwwww
        wvvwww22
        wwwwwwww
        1wwwvvww
        www22www
        wwwwwww1
        wvvwwwww""")
    tex("shallow", """
        hhhhhhhh
        hhHHhhhh
        hhhhhh1h
        hhhhhhhh
        Hhhhhhhh
        hhhh22hh
        hhhhhhhh
        hhhHHhhh""")
    tex("sheet", """
        cccccccc
        FFFccccc
        cccccFFF
        cccccccc
        cccFFFFc
        cccccccc
        FFcccccc
        ccccFFFc""")
    tex("foam", """
        FFFFFFFF
        ffFFFFFc
        FFFFFFFF
        FFcFFFFF
        FFFFffFF
        FFFFFFFF
        FFFFFFcF
        FFFFFFFF""")
    OB = dict(L, o="buoy_o", b="sign_w", k="dark", r="sign_r", Y="yel")
    tex("buoy", over(WATER_A, """
        ........
        ..koo...
        .koboo..
        .koooov.
        .koooov.
        ..kooov.
        ...vvv..
        ........"""), OB)
    tex("float", over(WATER_A, """
        ........
        ........
        ...oo...
        ..oboo..
        ..koov..
        ...vv...
        ........
        ........"""), OB)
    tex("post", over(WATER_A, """
        ........
        .kkkkk..
        .kYYYkv.
        .kYbYkv.
        .kYYYkv.
        .kkkkkv.
        ..vvvvv.
        ........"""), OB)
    # --- the parapet -----------------------------------------------------------------
    tex("para", """
        PPPPPPPP
        pppppppp
        pppppppp
        ppppPppp
        pppppppp
        pPpppppp
        pppppppp
        qqqqqqqq""")
    # the parapet's hazard paint at a corner: whole tiles, two yellow then two
    # black along the lap (a stripe inside the tile would have a 6-texel
    # period and shimmer at any distance)
    tex("para_y", "\n".join(["yyyyyyyy"] * 7 + ["xxxxxxxx"]))
    tex("para_k", "\n".join(["xxxxxxxx"] * 7 + ["qqqqqqqq"]))
    tex("lamp", """
        qqqqqqqq
        qqqggqqq
        qqgLLgqq
        qgLLLLgq
        qgLLLLgq
        qqgLLgqq
        qqqggqqq
        qqqqqqqq""")
    for n_, cols in ((3, (1, 3, 5)), (2, (2, 4)), (1, (3,))):
        rows = ["bbbbbbbb"] + ["".join("B" if x in cols else "b" for x in range(8))] * 6 + ["bbbbbbbb"]
        tex(f"board{n_}", "\n".join(rows))
    # --- rock --------------------------------------------------------------------------
    RK = {"r": "rock", "R": "rock_l", "x": "rock_d", "k": "rock_k", "e": "scree",
          "D": "pine_d", "M": "pine_m", "T": "pine_l"}
    tex("rock", """
        rrrrrrrr
        rrRRrrrr
        rrrrrrxr
        rrrrrxxr
        rxrrrrrr
        rrrrrRRr
        rrRrrrrr
        rrrrxrrr""", RK)
    tex("rock_lit", """
        RRRRRRRR
        RReeRRRR
        RRRRRRrR
        RRRRRrrR
        RrRRRRRR
        RRRRReeR
        RRRRRRRR
        RRRrRRRR""", RK)
    tex("rock_shade", """
        xxxxxxxx
        xxrrxxxx
        xxxxxxkx
        xxxxxkkx
        xkxxxxxx
        xxxxxrxx
        xxkxxxxx
        xxxxkxxx""", RK)
    tex("scree", """
        eReeRere
        eeReeeeR
        ReeereRe
        eeeRReee
        eReeeeRe
        eerReeee
        ReeeeRre
        eeReReee""", RK)
    tex("pines", """
        xDDxxDMx
        DMMDDMTM
        DMTMxDMD
        xDMDxxDx
        DDxxDDxx
        MMDxDMMD
        MTMDDMTM
        DMDxxDMD""", RK)
    # --- the void ------------------------------------------------------------------------
    VD = {"a": "face_a", "b": "face_b", "c": "face_c", "s": "streak", "o": "vfloor",
          "O": "vfloor_l", "t": "vforest", "u": "river", "U": "river_l"}
    for tone, nxt in (("a", "b"), ("b", "c")):
        # the stains run down the face: N-S (`v`) under the middle of the Arch, E-W on the wings
        v = [tone * 8 for _ in range(8)]
        for y in range(8):
            v[y] = v[y][:2] + (nxt if y < 6 else tone) + v[y][3:6] + (nxt if y >= 3 else tone) + v[y][7:]
        tex(f"face_{tone}_v", "\n".join(v), VD)
        tex(f"face_{tone}_h", "\n".join("".join(v[x][y] for x in range(8)) for y in range(8)), VD)
    tex("face_c", """
        cccccccc
        ccsccccc
        ccsccccc
        cccccccc
        ccccccsc
        ccccccsc
        cccccccc
        cccccccc""", VD)
    tex("vfloor", """
        oooooooo
        ooOooooo
        oooooooo
        oooootoo
        oooooooo
        oOOooooo
        ooooooto
        oooooooo""", VD)
    tex("vforest", """
        ttottttt
        tttttott
        tttttttt
        ottttttt
        ttttottt
        tttttttt
        ttotttto
        tttttttt""", VD)
    tex("river", """
        uuuuuuuu
        uuUUuuuu
        uuuuuuuu
        uuuuuuUu
        uuuuuuuu
        Uuuuuuuu
        uuuuUUuu
        uuuuuuuu""", VD)
    tex("cascade", """
        UUuUUUUU
        UUuUUUuU
        UUUUUUuU
        UuUUUUUU
        UuUUUuUU
        UUUUUuUU
        UUUuUUUU
        UUUuUUUU""", VD)
    # --- buildings ---------------------------------------------------------------------------
    BD = {"R": "roof_r", "d": "roof_rd", "l": "roof_rl", "c": "wallc", "C": "wallc_d",
          "g": "roof_g", "G": "roof_gl", "s": "steel", "S": "steel_l", "y": "yel", "Y": "yel_d",
          "k": "dark", "r": "sign_r", "w": "sign_w"}
    tex("roof", "\n".join(["RRRdRRRl"] * 8), BD)
    tex("ridge", "\n".join(["RRRdRRRl"] * 3 + ["llllllll", "dddddddd"] + ["RRRdRRRl"] * 3), BD)
    tex("slab", """
        GGGGGGGg
        Gggggggk
        Gggggggk
        Gggggggk
        Gggggggk
        Gggggggk
        Gggggggk
        gkkkkkkk""", BD)
    tex("pier", """
        cccccccc
        cccccccc
        ccccCccc
        cccccccc
        cccccccc
        cCcccccc
        cccccccc
        CCCCCCCC""", BD)
    tex("gate", "\n".join(["ssssssss", "SSSSSSSS", "ssssssss", "ssssssss", "syyssyys", "ssssssss",
                           "ssssssss", "kkkkkkkk"]), BD)
    tex("hoist", """
        kkkkkkkk
        kyyyyyYk
        kyyyyyYk
        kyykkyYk
        kyykkyYk
        kyyyyyYk
        kYYYYYYk
        kkkkkkkk""", BD)
    tex("beacon", "\n".join(["rrrrwwww"] * 4 + ["wwwwrrrr"] * 4), BD)
    tex("yard", """
        CCCCCCCC
        CccccccC
        CcSScccC
        CcSScccC
        CccccSSC
        CccccSSC
        CccccccC
        CCCCCCCC""", BD)
    return P


def theme(sc, cl, F, rng):
    for name, col, surf in MATS:
        sc.mat(name, col, surf)
    P = textures(sc)
    lr = lap_ranges(cl)
    arc = lr["arc"]
    wet_b = between(F, cl, *lr["bridge"])
    wet_c = between(F, cl, *lr["causeway"])
    wet_right = wet_b | wet_c
    gy, gx = np.mgrid[0:CELLS, 0:CELLS]                  # tile indices
    wx, wy = gx * 8 + 4, gy * 8 + 4                      # tile centres, texels
    hd = cl.h[F.near]                                    # heading of the lap at each tile
    oct_ = np.round(hd / (math.pi / 4)).astype(int) % 8  # ... to the nearest 45 degrees
    fam = oct_ % 4                                       # 0 N-S travel, 2 E-W, 1 NE-SW, 3 NW-SE
    none = np.zeros((CELLS, CELLS), dtype=bool)
    lay = {}

    def put(name, mask):
        assert name in P, name
        lay[name] = lay.get(name, none) | mask

    # --- the road -------------------------------------------------------------------------
    sc.z = 5
    style = dict(tarmac=P["conc"], line=sc.m("line"), kerb=sc.m("gutter"), start=P["start"],
                 grid=sc.m("line"), chevron=None, boards=None, kerb_rmax=0.0,
                 q_plain=SC.Q_COARSE)
    RD = SC.draw_road(sc, cl, F, style)
    road = RD["road"]
    edge, shoulder = paint_edges(sc, cl, F, road, wet_right,
                                 (sc.m("haz_y"), sc.m("haz_k")), sc.m("gutter"))
    assert not (edge ^ RD["edge"]).any(), "paint_edges and draw_road disagree on the edge tiles"
    track = road | edge | shoulder
    ring = dilate(track, 1) & ~track
    ring2 = dilate(track, 2) & ~dilate(track, 1)
    near_r = F.right & (F.edge < 48.0)                   # the 48 texels behind the right edge
    inner = F.inside & ~track

    # --- what is water --------------------------------------------------------------------
    arm256 = cells16(ARM)
    arm = full512(arm256) & ~F.inside
    chute = R(480, 1248, 680, 2160)                      # the spillway's bays, west of the bridge
    channel = R(400, 1248, 480, 3080) | R(400, 3000, 1296, 3080)
    wetforce = near_r & wet_right
    dryforce = near_r & ~wet_right
    water = (inner | arm | chute | channel | wetforce) & ~dryforce & ~track
    land = ~water & ~track

    # --- the void: the dam's downstream face and the valley below -------------------------------
    vwest = 968 + 0.9 * np.maximum(wy - 2696, 0) + 40 * (SC.noise(rng, period=24, octaves=2) - 0.5)
    veast = 2616 - 0.75 * np.maximum(wy - 2856, 0) + 40 * (SC.noise(rng, period=24, octaves=2) - 0.5)
    crest = between(F, cl, arc[1][1] - 8, arc[3][0] + 8)   # the dam: the wings and the Arch
    void = (land & ~F.inside & (wx + wy > 3644) & (wx - wy < -228) & (wy > 2100) & (wy < 3640)
            & (wx > vwest) & (wx < veast) & (crest | (F.D > 300)) & ~channel)
    face = void & (F.D < 344) & crest
    floor_ = void & ~face

    # === the road's own paint ====================================================================
    ink = Ink()
    k8 = JOINT // 8
    jmask = {"joint_h": (fam == 0) & (gy % k8 == 0), "joint_v": (fam == 2) & (gx % k8 == 0),
             "joint_d1": (fam == 1) & ((gx - gy) % 11 == 0), "joint_d2": (fam == 3) & ((gx + gy) % 11 == 0)}
    slab_i = np.where(fam == 0, gy // k8, np.where(fam == 2, gx // k8,
                      np.where(fam == 1, (gx - gy) // 11, (gx + gy) // 11)))
    plain = road & ~between(F, cl, -150.0, 24.0)         # (the grid and the line keep the plain slab)

    def band(mat, s0):
        """a band across the road at lap distance s0, 8 texels deep on an
        axis-aligned leg (a row or a column of whole road tiles), 11 on a
        diagonal one (a chain of whole tiles and the two chains of half tiles
        beside it: its edges run corner to corner)."""
        jj = cl.at_s(s0)
        f = int(np.round(cl.h[jj] / (math.pi / 4))) % 4
        cx, cy = cl.x[jj], cl.y[jj]
        sel = road & (F.D < 40) & between(F, cl, s0 - 28, s0 + 28)
        if f == 0:
            m = sel & (gy == int(cy // 8))
        elif f == 2:
            m = sel & (gx == int(cx // 8))
        else:
            assert f == 3, "a diagonal band: only on legs heading SE or NW"
            c0 = int(round((cx + cy) / 8.0))
            m = sel & (gx + gy == c0)
            for ty, tx in zip(*np.nonzero(sel & (gx + gy == c0 - 1))):
                ink.poly(1, mat, [(tx * 8 + 8, ty * 8), (tx * 8 + 8, ty * 8 + 8), (tx * 8, ty * 8 + 8)])
            for ty, tx in zip(*np.nonzero(sel & (gx + gy == c0 + 1))):
                ink.poly(1, mat, [(tx * 8, ty * 8), (tx * 8 + 8, ty * 8), (tx * 8, ty * 8 + 8)])
        for ty, tx in zip(*np.nonzero(m)):
            ink.box(1, mat, tx * 8, ty * 8, tx * 8 + 8, ty * 8 + 8)

    # countdown bars before the heavy stops, 3 - 2 - 1, and where their boards stand
    bar_at = []
    for v, far, step in ((1, 264.0, 88.0), (3, 240.0, 80.0), (4, 216.0, 72.0), (8, 264.0, 88.0),
                         (9, 264.0, 88.0), (0, 216.0, 72.0), (5, 160.0, 80.0), (11, 176.0, 88.0)):
        # (the Headland's way in and the gate kink are medium stops: 2 - 1 only)
        for n_, back in ((3, far), (2, far - step), (1, far - 2 * step))[v in (5, 11):]:
            bar_at.append((arc[v][0] - back, n_))
            for b in range(n_):
                band("bar_y", arc[v][0] - back + 16.0 * b)
    # the gantry's shadow across the east wing, the gate's across the kink
    s_gantry = arc[3][0] - 336.0
    s_gate = (arc[11][1] + arc[12][0]) / 2
    band("shade_r", s_gantry)
    band("shade_r", s_gate - 6.0)
    band("shade_r", s_gate + 6.0)
    painted = ink.touched
    # steel finger joints across the deck: over every pier of the spillway
    # bridge, and every 192 texels of the causeway (its culverts)
    fingers = none
    for k in range(8):
        fingers = fingers | (R(640, 1256 + 128 * k, 776, 1264 + 128 * k) & (fam == 0))
    cw = wet_c & (fam == 2) & (cl.k[F.near] == 0.0) & ((gx % 24) == 11)
    fingers = (fingers | cw) & plain & ~painted
    put("finger_h", fingers & (fam == 0))
    put("finger_v", fingers & (fam == 2))
    painted = painted | fingers
    joints = none
    for name, m in jmask.items():
        put(name, m & plain & ~painted)
        joints = joints | m
    put("concb", plain & ~painted & ~joints & (slab_i % 2 == 1))
    wall_side = dilate(edge | shoulder, 1) & road & F.right & ~wet_right
    grates = wall_side & (F.s % 128 < 8) & plain & ~painted & ~joints & (cl.k[F.near] == 0.0)
    put("grate", grates)
    put("stain", plain & ~painted & ~joints & ~grates & (rng.random((CELLS, CELLS)) < 0.012))

    # === things ===================================================================================
    wall = none.copy()                                   # solid things that are not parapet
    obj = Ink()                                          # shapes standing in the water
    objl = Ink()                                         # shapes standing on the rock

    def building(x0, y0, x1, y1, roof="roof", ridge=False):
        nonlocal wall
        m = R(x0, y0, x1, y1)
        wall |= m
        put(roof, m)
        if ridge:
            ym = (y0 + y1) // 16 * 8
            put("ridge", R(x0, ym, x1, ym + 8))

    def block(name, x0, y0, x1, y1):
        nonlocal wall
        wall |= R(x0, y0, x1, y1)
        put(name, R(x0, y0, x1, y1))

    # the spillway: eight piers, their hoists, the gates between them, the training walls
    for k in range(8):
        y0 = 1248 + 128 * k
        block("pier", 744, y0, 800, y0 + 16)             # the pier's nose, upstream
        block("hoist", 752, y0, 768, y0 + 16)
        if k in (0, 7):
            block("pier", 400 if k == 0 else 480, y0, 672, y0 + 16)   # the spillway's end walls
        else:
            block("pier", 480, y0, 672, y0 + 8)
        if k < 7:                                        # (a gap at its north end: the slot behind
            block("gate", 768, y0 + 24, 784, y0 + 128)   # it is the reservoir, not a puddle)
    # the boom across the spillway's approach, and the work boat moored at its end
    put("float", R(888, 1200, 896, 2216) & (gy % 2 == 0))
    BX, BY = 904, 2232
    obj.poly(0, "hull", [(BX + 8, BY), (BX + 16, BY + 8), (BX + 16, BY + 48), (BX, BY + 48), (BX, BY + 8)])
    obj.box(1, "deck", BX + 4, BY + 16, BX + 12, BY + 40)
    obj.box(2, "yel", BX + 4, BY + 28, BX + 12, BY + 36)
    # the valve house on the west abutment: dead ahead down the spillway bridge
    building(616, 2712, 736, 2800, "roof", True)
    building(552, 2728, 608, 2784, "slab")
    # the works at the east abutment: the gantry's shed, dead ahead down the east wing
    building(2720, 2944, 2880, 3040, "roof", True)
    building(2896, 2960, 2976, 3024, "slab")
    # the gantry crane astride the east wing: two legs (its beam's shadow is on the road)
    jg = cl.at_s(s_gantry + 6.0)
    for sd in (-1, 1):
        px = int((cl.x[jg] + math.cos(cl.h[jg]) * sd * 46) // 8) * 8
        py = int((cl.y[jg] + math.sin(cl.h[jg]) * sd * 46) // 8) * 8
        block("pier", px - 8, py - 8, px + 16, py + 16)
        block("hoist", px, py, px + 8, py + 8)
    # the crusher shed beyond Quarry Corner, and the quarry's benches behind it
    building(3280, 2880, 3376, 2976, "roof", True)
    quarry = R(3392, 2760, 3640, 3064)
    put("scree", quarry & ((gx + gy) % 6 != 0))
    put("rock_shade", quarry & ((gx + gy) % 6 == 0))
    # the silos beyond Silo Corner, dead ahead up the east shore road, and their shed
    for (x0, y0) in ((3248, 808), (3328, 808)):
        objl.poly(0, "rock_k", octagon(x0 + 8, y0 + 8, 64, 16))
        objl.poly(1, "wallc", octagon(x0, y0, 64, 16))
        objl.poly(2, "wallc_d", octagon(x0 + 16, y0 + 16, 32, 8))
    building(3256, 712, 3384, 784, "roof", True)
    # the keeper's house beyond the last corner
    building(648, 752, 744, 816, "roof", True)
    # the Spillway Gate: two towers astride the kink, the gatehouse on its pier in the water
    jk = cl.at_s(s_gate + 6.0)
    for sd in (-1, 1):
        px = int((cl.x[jk] + math.cos(cl.h[jk]) * sd * 52) // 8) * 8
        py = int((cl.y[jk] + math.sin(cl.h[jk]) * sd * 52) // 8) * 8
        block("pier", px - 16, py - 16, px + 24, py + 24)
        building(px - 8, py - 8, px + 16, py + 16, "slab")
        block("beacon", px, py, px + 8, py + 8)
    block("pier", 1280, 888, 1368, 960)
    building(1288, 896, 1360, 952, "slab")
    # the headland's beacon, on the tip of the point
    block("pier", 3128, 1984, 3160, 2016)
    block("beacon", 3136, 1992, 3152, 2008)
    point = (F.right & between(F, cl, arc[5][0] + 60, arc[7][1] - 60) & (F.edge > 12) & (F.edge < 150)
             & (wx < 3290))
    # the intake tower, in the elbow of the chicane
    obj.poly(0, "wallc_d", octagon(2352, 872, 48, 16))
    obj.poly(1, "wallc", octagon(2360, 880, 32, 8))
    tower_top = R(2368, 888, 2384, 904)
    # the powerhouse and its switchyard at the dam's toe
    building(1576, 2536, 1672, 2608, "slab")
    building(1752, 2544, 1848, 2624, "yard")

    # --- the parapet, its chevrons, the lamps, the boards --------------------------------------------
    para = ring & land
    k_here = F.ksm[F.near]
    outside = ((k_here * F.lat) < 0) & (np.abs(k_here) > 1.0 / 400.0)
    put("para", para & ~outside)
    put("para_y", para & outside & ((F.s // 16) % 2 == 0))
    put("para_k", para & outside & ((F.s // 16) % 2 == 1))
    put("lamp", ring2 & land & F.right & crest & ((F.s % 64) < 8) & ~wall)
    for s0, n_ in bar_at:
        jj = cl.at_s(s0 + 4.0)
        for sd in (-1, 1):
            for dist in (cl.hw[jj] + 12.0, cl.hw[jj] + 20.0, cl.hw[jj] + 28.0):
                tx = int((cl.x[jj] + math.cos(cl.h[jj]) * sd * dist) // 8)
                ty = int((cl.y[jj] + math.sin(cl.h[jj]) * sd * dist) // 8)
                if not track[ty, tx]:
                    break
            put(f"board{n_}" if land[ty, tx] else "post", R(tx * 8, ty * 8, tx * 8 + 8, ty * 8 + 8))

    lamp_pads = []

    def buoy_line(a, b, lat, step, name):
        clear = ~dilate(track, 1) & water & ~wall
        for s0 in np.arange(a, b, step):
            jj = cl.at_s(s0)
            tx = int((cl.x[jj] + math.cos(cl.h[jj]) * lat) // 8)
            ty = int((cl.y[jj] + math.sin(cl.h[jj]) * lat) // 8)
            if clear[ty, tx]:
                put(name, R(tx * 8, ty * 8, tx * 8 + 8, ty * 8 + 8))
    buoy_line(arc[2][0] - 40, arc[2][1] + 40, -52.0, 64.0, "buoy")      # round the outside of the Arch
    buoy_line(arc[6][0] - 20, arc[6][1] + 20, -52.0, 48.0, "buoy")      # ... and of the point
    # the causeway's lamps: each on a pad standing in the water, left and right by turns
    clear = ~dilate(track, 1) & water & ~wall
    for n_, s0 in enumerate(np.arange(lr["causeway"][0] + 72, lr["causeway"][1] - 40, 96.0)):
        jj = cl.at_s(s0)
        if cl.k[jj] != 0.0 or abs(s0 - arc[9][0]) < 120 or abs(s0 - arc[10][1]) < 60:
            continue
        sd = -1 if n_ % 2 else 1
        tx = int((cl.x[jj] + math.cos(cl.h[jj]) * sd * 44) // 8)
        ty = int((cl.y[jj] + math.sin(cl.h[jj]) * sd * 44) // 8)
        if clear[ty:ty + 2, tx:tx + 2].all() and not lay.get("post", none)[ty:ty + 2, tx:tx + 2].any():
            block("pier", tx * 8, ty * 8, tx * 8 + 16, ty * 8 + 16)
            lamp_pads.append((tx, ty))

    # --- rock: shaded relief in three whole-tile tones, scree, stands of pine ---------------------
    h1 = SC.noise(rng, period=16, octaves=3)
    slope = (np.roll(np.roll(h1, -2, 0), -2, 1) - h1) * F.soft   # rising to the south-east: lit from the NW
    core = (erode(land & ~void, 2) & ~F.border & ~dilate(up2(arm256), 3) & ~dilate(chute | channel, 2)
            & ~dilate(wall | objl.touched | quarry, 1))
    lit = core & (slope > 0.024)
    shade = core & (slope < -0.024)
    scree = core & lit & (SC.noise(rng, period=40, octaves=2) > 0.56) & (F.edge > 96)
    pines = core & shade & (SC.noise(rng, period=28, octaves=2) * F.soft > 0.5) & (F.edge > 24)
    lit = lit & ~point
    shade = shade & ~point
    scree = scree & ~point
    pines = (pines & ~lit) | (point & land & ~void & ~ring & ~ring2 & ~wall)

    # --- water: the deep, the wet face of the dam, the arm's shores, the spillway -----------------
    deep = (inner | erode(arm, 3) | (wetforce & wet_c)) & water
    crest_l = inner & between(F, cl, arc[1][1], arc[3][0]) & (F.edge < 22)
    shallow = (crest_l | (arm & ~erode(arm, 3))) & water & ~(wetforce & wet_c)
    put("sheet", (chute | (wetforce & wet_b)) & (wx >= 608) & water)
    put("foam", ((chute & (wx < 608)) | channel) & water)
    objw = obj.touched | tower_top
    open_w = deep & ~shallow & ~objw & ~wall & erode(water, 1)
    for name in ("buoy", "float", "post"):
        open_w = open_w & ~lay.get(name, none)
    w1 = SC.noise(rng, period=14, octaves=2)
    w2 = SC.noise(rng, period=36, octaves=2)

    # === lay it all down, bottom to top ================================================================
    sc.z = 0
    sc.add_rect(P["rock"], 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 0.5
    blocks(sc, P["rock_lit"], lit)
    blocks(sc, P["rock_shade"], shade)
    blocks(sc, P["scree"], scree)
    blocks(sc, P["pines"], pines)
    sc.z = 1
    sc.add_mask(P["shallow"], arm256, 16)
    sc.z = 1.2
    blocks(sc, P["rock"], dryforce & ~track)
    sc.z = 1.5
    blocks(sc, P["water_a"], deep & ~shallow)
    blocks(sc, P["shallow"], shallow)
    blocks(sc, P["water_a"], objw & water)                # one water under whatever stands in it
    sc.z = 1.6
    blocks(sc, P["water_b"], open_w & (w1 > 0.52) & (w2 <= 0.56))
    blocks(sc, P["water_c"], open_w & (w2 > 0.56))
    put("face_a_v", face & (F.D < 150) & (fam == 2))      # streaks run down the face
    put("face_a_h", face & (F.D < 150) & (fam != 2))
    put("face_b_v", face & (F.D >= 150) & (F.D < 260) & (fam == 2))
    put("face_b_h", face & (F.D >= 150) & (F.D < 260) & (fam != 2))
    put("face_c", face & (F.D >= 260))
    put("vfloor", floor_)
    rv = 1708 + 60 * np.sin(wy / 130.0)
    put("vforest", floor_ & (SC.noise(rng, period=30, octaves=2) > 0.5) & (np.abs(wx - rv) > 60))
    put("river", floor_ & (np.abs(wx - rv) < 28) & (wy < 3600))
    put("cascade", (R(1296, 3000, 1680, 3080) & void) | (face & (F.D >= 300) & (np.abs(wx - 1708) < 60)))
    ZS = [
        (2.0, ("face_a_v", "face_a_h", "face_b_v", "face_b_h", "face_c", "vfloor", "sheet", "foam")),
        (2.2, ("vforest", "river", "scree", "rock_shade")),
        (2.3, ("cascade",)),
        (3.0, ("para", "para_y", "para_k")),
        (3.2, ("lamp", "board1", "board2", "board3", "pier", "roof", "slab", "yard")),
        (3.4, ("ridge", "gate", "hoist", "beacon", "buoy", "float", "post")),
        (6.0, ("concb", "joint_h", "joint_v", "joint_d1", "joint_d2", "grate", "stain", "finger_h", "finger_v")),
    ]
    drawn = set()
    for z, names in ZS:
        sc.z = z
        for name in names:
            drawn.add(name)
            if name not in lay:
                continue
            m = lay[name]
            if z >= 6:
                m = m & road
            elif name in ("para", "para_y", "para_k"):
                m = m & ~wall
            else:
                m = m & ~track
            blocks(sc, P[name], m)
    assert set(lay) <= drawn, set(lay) - drawn
    sc.z = 3.5
    pads = none.copy()
    for tx, ty in lamp_pads:
        pads[ty, tx] = True
    blocks(sc, P["lamp"], pads)
    objl.flush(sc, 4)
    obj.flush(sc, 4)
    sc.z = 4.8
    blocks(sc, P["beacon"], tower_top)
    ink.flush(sc, 6.5)
