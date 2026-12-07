#!/usr/bin/env python3
"""theme_oldtown.py — SUPERFORGE GT circuit 10, SEVEN ARCHES: an old town at golden hour.

Cobbles on the whole lap (docs/fgt/newtracks_spec.md D5: the low grip is the
layout's physics profile; every road tile here is plain ROAD, painted as
grey-and-tan setts between pale marble kerbstones). The walls stand right
behind the kerbstones — a golden wall where the low north-west sun reaches it,
a violet one in shade — and open out twice: the sanded apron outside the
Circus sweep (SAND) and the marble apron outside the Fountain's loop (PIT:
drivable paint).

THE TILE BUDGET. The road edge on the fine lattice is 100 tiles before
anything else is drawn, so everything else is one of:
  * whole tiles of an 8 x 8 texture (`blocks`): roofs, walls, sand, marble
    slabs, the zebra crossings, the columns, the piers, trees;
  * nested shapes whose outlines run on the 8-texel grid or at 45 degrees
    across it (the Circus's tiers, the fountain's basins): two alternating
    materials cost four half tiles however many rings there are;
  * shadows: a 45-degree bar (the sun is in the north-west) re-paints what it
    crosses in the shaded materials. It is clipped tile by tile, and only
    over whole cobble tiles, the edge tiles of the axis-aligned legs and the
    lawn, so a bar costs the same dozen tiles wherever it falls.
The braking language: a zebra crossing means BRAKE. Three before the Arch
Gate, two before every other stop, none before the Via Sacra kink.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

import scene_core as SC
from scene_core import ROAD, KERB, GRASS, SAND, WALL, START, PIT, dilate, erode, coarse, draw_road

CELLS = SC.CELLS

MATS = [
    # the cobbles: grey and tan setts, a joint a little darker, a worn shine
    ("cob_a", "#a09484", ROAD), ("cob_b", "#98948c", ROAD), ("cob_l", "#b4ac98", ROAD),
    ("cob_j", "#847c70", ROAD),
    ("cobs_a", "#787480", ROAD), ("cobs_b", "#747480", ROAD), ("cobs_l", "#848090", ROAD),
    ("cobs_j", "#605c6c", ROAD),
    # the kerbstones: pale marble, the road's edge
    ("marble", "#f4ecd4", ROAD), ("kerb_m", "#e8e0c4", KERB), ("kerb_j", "#b8ac90", KERB),
    ("marble_s", "#aca8b8", ROAD), ("kerbs_m", "#a4a0b4", KERB), ("kerbs_j", "#84809c", KERB),
    ("step_l", "#d0c8b0", ROAD), ("step_d", "#6c6460", ROAD),
    ("zebra", "#f8f8f0", ROAD), ("zebra_j", "#c8c4b4", ROAD),
    ("start_w", "#f8f8f8", START), ("start_k", "#181820", START),
    # walls: the sunlit face and the shaded one
    ("wl", "#ecbc60", WALL), ("wl_l", "#fce4a0", WALL), ("wl_d", "#b88444", WALL),
    ("ws", "#5c4c64", WALL), ("ws_l", "#746480", WALL), ("ws_d", "#3c3048", WALL),
    # roofs: pantiles, the slope towards the sun and the slope away
    ("rf", "#d88448", WALL), ("rf_d", "#c06c38", WALL), ("rs", "#9c5844", WALL), ("rs_d", "#84483c", WALL),
    ("alley", "#483840", WALL), ("terr", "#e0c898", WALL), ("terr_d", "#c4a878", WALL),
    # marble buildings, the fountain, the aqueduct
    ("mw", "#f0e8d0", WALL), ("mw_l", "#fcf8e8", WALL), ("mw_d", "#c4b898", WALL), ("mw_k", "#8c8068", WALL),
    ("sty", "#847c94", WALL), ("sty_d", "#5c5470", WALL),
    ("aq", "#d8bc88", WALL), ("aq_l", "#f0dca8", WALL), ("aq_d", "#a88858", WALL), ("aq_k", "#6c5438", WALL),
    ("water", "#4898a8", WALL), ("water_l", "#88c8c8", WALL), ("water_g", "#f8e0a0", WALL),
    ("spray", "#f8fcfc", WALL),
    # the Circus: tiers, sand
    ("seat_l", "#e4d4ac", WALL), ("seat_d", "#b8a078", WALL), ("seat_k", "#8c7450", WALL),
    ("sand", "#dcc080", SAND), ("sand_l", "#ecd498", SAND), ("sand_d", "#c8a868", SAND),
    ("pave_a", "#f0e4c4", PIT), ("pave_b", "#e0d4b4", PIT), ("pave_j", "#c0b08c", PIT),
    # green things
    ("lawn", "#869044", GRASS), ("lawn_l", "#98a050", GRASS), ("lawns", "#5c6854", GRASS),
    ("lawns_l", "#66745c", GRASS),
    ("dome", "#78a898", WALL), ("dome_l", "#a8d0b8", WALL), ("dome_d", "#507c78", WALL),
    ("tree_d", "#2c4434", WALL), ("tree_m", "#40603c", WALL), ("tree_l", "#688848", WALL),
    ("tree_s", "#3c3448", WALL),
    ("field", "#b4a45c", GRASS), ("field_l", "#c4b468", GRASS), ("field_d", "#a49450", GRASS),
    ("grove", "#6c7c44", GRASS),
]

# the sun: low in the north-west; a shadow runs south-east, this long per
# texel of height (flat paint: lengths are chosen, not computed)
SUN = (1.0, 1.0)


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


def octagon(cx, cy, a, c):
    """half-width a, corners cut by c: every vertex on the 8-grid."""
    assert cx % 8 == 0 and cy % 8 == 0 and a % 8 == 0 and c % 8 == 0
    return np.array([(cx - a + c, cy - a), (cx + a - c, cy - a), (cx + a, cy - a + c),
                     (cx + a, cy + a - c), (cx + a - c, cy + a), (cx - a + c, cy + a),
                     (cx - a, cy + a - c), (cx - a, cy - a + c)], dtype=np.float32)


def clip_rect(poly, x0, y0, x1, y1):
    p = [tuple(q) for q in poly]
    for px, py, nx, ny in ((x0, 0, 1, 0), (x1, 0, -1, 0), (0, y0, 0, 1), (0, y1, 0, -1)):
        if len(p) < 3:
            return None
        p = SC.clip_half(p, px, py, nx, ny)
    if len(p) < 3 or SC.poly_area(p) < 1e-6:
        return None
    return np.array(p, dtype=np.float32)


class Shade:
    """shadows: polygons re-painted in the shaded materials, tile by tile."""

    def __init__(self):
        self.out = {}
        self.touched = np.zeros((CELLS, CELLS), dtype=bool)

    def _add(self, mat, poly):
        if poly is not None:
            self.out.setdefault(mat, []).append(poly)
            x0, y0 = np.floor(poly.min(axis=0) / 8).astype(int)
            x1, y1 = np.ceil(poly.max(axis=0) / 8).astype(int)
            self.touched[y0:y1, x0:x1] = True

    def tiles(self, P, mask, mat):
        """the part of P over each whole tile of `mask`."""
        P = np.asarray(P, dtype=np.float64)
        x0, y0 = np.floor(P.min(axis=0) / 8).astype(int)
        x1, y1 = np.ceil(P.max(axis=0) / 8).astype(int)
        for ty in range(y0, y1):
            for tx in range(x0, x1):
                if mask[ty, tx]:
                    self._add(mat, clip_rect(P, tx * 8, ty * 8, tx * 8 + 8, ty * 8 + 8))

    def leg(self, P, axis, c, hw, lo, hi):
        """the part of P over the two edge rows of an axis-aligned leg: the
        kerbstone strip, the marble line, the cobbles inside it. axis "x": the
        leg runs east-west at y = c, from x = lo to hi."""
        for sg in (-1, 1):
            e = c + sg * hw                      # the road's edge
            for a, b, mat in ((e, e + sg * 4, "kerb_s"), (e - sg * 2, e, "marble_s"),
                              (e - sg * 4, e - sg * 2, "cobble_s")):
                a, b = min(a, b), max(a, b)
                if axis == "x":
                    self._add(mat, clip_rect(P, lo, a, hi, b))
                else:
                    self._add(mat, clip_rect(P, a, lo, b, hi))

    def flush(self, sc, pats):
        for mat, polys in self.out.items():
            sc.add_polys(pats[mat], polys)


def bar(x0, y0, w, length):
    """a shadow bar: from the edge (x0, y0)-(x0 + w, y0) south-east for `length`."""
    return [(x0, y0), (x0 + w, y0), (x0 + w + length, y0 + length), (x0 + length, y0 + length)]


def theme(sc, cl, F, rng):
    for name, col, surf in MATS:
        sc.mat(name, col, surf)
    ty, tx = np.mgrid[0:CELLS, 0:CELLS]
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    straight = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "S"}

    # --- textures ---------------------------------------------------------------
    P = {}
    COB = """
        laajlbbj
        aaajbbbj
        aaajbbbj
        jjjjjjjj
        bjlaajlb
        bjaaajbb
        bjaaajbb
        jjjjjjjj"""
    Lc = {"a": "cob_a", "b": "cob_b", "l": "cob_l", "j": "cob_j"}
    Ls = {"a": "cobs_a", "b": "cobs_b", "l": "cobs_l", "j": "cobs_j"}
    P["cobble"] = sc.art("cobble", Lc, COB)
    P["cobble_s"] = sc.art("cobble_s", Ls, COB)
    # two more ways the same stones lie: the means are the cobble's own
    P["cob2"] = sc.art("cob2", Lc, """
        bbjlaajl
        bbjaaajb
        jjjjjjjj
        ajlbbjla
        ajbbbjaa
        ajbbbjaa
        jjjjjjjj
        bbjaaajb""")
    P["cob3"] = sc.art("cob3", Lc, """
        jjjjjjjj
        lbbjlaaj
        bbbjaaaj
        bbbjaaaj
        jjjjjjjj
        ajlbbjla
        ajbbbjaa
        ajbbbjaa""")
    # the Scalinata's steps: a pale riser across a diagonal alley, corner to corner
    cob_rows = [[sc.m(Lc[c]) for c in r.strip()] for r in COB.strip().split("\n")]
    for nm, f in (("step_a", lambda x, y: x + y - 7), ("step_b", lambda x, y: y - x)):
        a = [row[:] for row in cob_rows]
        for y in range(8):
            for x in range(8):
                d = f(x, y)
                if d in (-1, 0):
                    a[y][x] = sc.m("step_l")
                elif d == 1:
                    a[y][x] = sc.m("step_d")
        P[nm] = sc.pattern(nm, a)
    KS = "\n".join(["mmmmmmmJ"] * 7 + ["JJJJJJJJ"])
    P["kerb"] = sc.art("kerbstone", {"m": "kerb_m", "J": "kerb_j"}, KS)
    P["kerb_s"] = sc.art("kerbstone_s", {"m": "kerbs_m", "J": "kerbs_j"}, KS)
    P["marble_s"] = sc.m("marble_s")
    P["start"] = sc.art("start", {"W": "start_w", "K": "start_k"},
                        "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))
    P["zebra"] = sc.art("zebra", {"z": "zebra", "j": "zebra_j"}, """
        zzzjzzzj
        zzzzzzzz
        zzzzzzzz
        jzzzjzzz
        zzzzzzzz
        zzzzzzzz
        zzjzzzjz
        zzzzzzzz""")
    for nm, m, hi, lo in (("ring_l", "wl", "wl_l", "wl_d"), ("ring_s", "ws", "ws_l", "ws_d")):
        P[nm] = sc.art(nm, {"g": m, "L": hi, "d": lo}, """
            gggggggg
            gLgggggg
            gggggggg
            ggggggdg
            gggggggg
            gggLgggg
            gggggggg
            gdgggggg""")
    Lr = {"r": "rf", "R": "rf_d", "s": "rs", "S": "rs_d", "k": "alley", "t": "terr", "T": "terr_d"}
    P["roof_n"] = sc.art("roof_n", Lr, "\n".join(["rrrrrrrr", "rrrrrrrr", "rrrrrrrr", "RRRRRRRR"] * 2))
    P["roof_s"] = sc.art("roof_s", Lr, "\n".join(["ssssssss", "ssssssss", "ssssssss", "SSSSSSSS"] * 2))
    P["roof_w"] = sc.art("roof_w", Lr, "\n".join(["rrrRrrrR"] * 8))
    P["roof_e"] = sc.art("roof_e", Lr, "\n".join(["sssSsssS"] * 8))
    P["alley"] = sc.art("alley", Lr, "\n".join(["kkkkkkkk"] * 8))
    P["terr"] = sc.art("terr", Lr, "\n".join(["tttttttT"] * 7 + ["TTTTTTTT"]))
    Lm = {"m": "mw", "l": "mw_l", "d": "mw_d", "k": "mw_k"}
    P["mblock"] = sc.art("mblock", Lm, """
        llllllll
        lmmmmmmd
        lmmmmmmd
        lmmmmmmd
        lmmmmmmd
        lmmmmmmd
        lmmmmmmd
        dddddddd""")
    P["mroof"] = sc.art("mroof", Lm, "\n".join(["mmmmmmmm", "mmmmmmmm", "mmmmmmmm", "dddddddd"] * 2))
    # a colonnade: its floor in the shade of the wall behind, the drums catching the sun
    Lm2 = dict(Lm, s="sty", S="sty_d")
    P["styl"] = sc.art("styl", Lm2, "\n".join(["sssssssS"] * 7 + ["SSSSSSSS"]))
    P["column"] = sc.art("column", Lm2, """
        ssllllsS
        slllllmS
        llllmmmd
        lllmmmmd
        llmmmmdd
        lmmmmddS
        smmdddSS
        SSSSSSSS""")
    La = {"a": "aq", "l": "aq_l", "d": "aq_d", "k": "aq_k"}
    P["pier"] = sc.art("pier", La, """
        llllllll
        laaaaaad
        laaaaaad
        laaaaaad
        laaaaaad
        laaaaaad
        laaaaaad
        dddddddd""")
    P["deck"] = sc.art("deck", La, "\n".join(["aaaaaaaa"] * 3 + ["kkkkkkkk", "kkkkkkkk"] + ["aaaaaaaa"] * 3))
    P["deck_n"] = sc.art("deck_n", La, "\n".join(["llllllll"] + ["aaaaaaaa"] * 7))
    P["deck_s"] = sc.art("deck_s", La, "\n".join(["aaaaaaaa"] * 6 + ["dddddddd", "kkkkkkkk"]))
    Lw = {"w": "water", "l": "water_l", "g": "water_g", "p": "spray"}
    P["water"] = sc.art("water", Lw, """
        wwwwwwww
        wwllwwww
        wwwwwwgw
        wwwwwwww
        lwwwwwww
        wwwwllww
        wgwwwwww
        wwwwwwww""")
    P["spray"] = sc.art("spray", Lw, """
        wwlllwww
        wlpppllw
        lppppplw
        lpppppll
        lppppplw
        wlppplww
        wwlllwww
        wwwwwwww""")
    Lt = {"s": "sand", "S": "sand_l", "D": "sand_d"}
    P["seat_l"] = sc.m("seat_l")
    P["seat_d"] = sc.m("seat_d")
    P["sand"] = sc.art("sand", Lt, """
        ssssssss
        sssSssss
        ssssssss
        ssssssDs
        sDssssss
        ssssssss
        ssssSsss
        ssssssss""")
    Lp = {"a": "pave_a", "b": "pave_b", "j": "pave_j"}
    P["pave_a"] = sc.art("pave_a", Lp, "\n".join(["aaaaaaaj"] * 7 + ["jjjjjjjj"]))
    P["pave_b"] = sc.art("pave_b", Lp, "\n".join(["bbbbbbbj"] * 7 + ["jjjjjjjj"]))
    Lg = {"g": "lawn", "l": "lawn_l", "d": "tree_d", "m": "tree_m",
          "t": "tree_l", "s": "tree_s", "f": "field", "F": "field_l", "e": "field_d", "v": "grove"}
    LAWN = """
        gggggggg
        ggglgggg
        gggggggg
        gggggglg
        glgggggg
        gggggggg
        gggglggg
        gggggggg"""
    P["lawn"] = sc.art("lawn", Lg, LAWN)
    P["lawn_s"] = sc.art("lawn_s", {"g": "lawns", "l": "lawns_l"}, LAWN)
    P["cypress"] = sc.art("cypress", Lg, """
        ggddgggg
        gdmmdggg
        dmtmmdgg
        dmmmmdsg
        gdmmdsss
        ggddssss
        gggsssss
        ggggsssg""")
    P["pine"] = sc.art("pine", Lg, """
        gggggdddddgggggg
        gggddmmmmmddgggg
        ggdmmmtttmmmdggg
        gdmmtttttmmmmdgg
        gdmttttmmmmmmdgg
        dmmtttmmmmmmmmdg
        dmmttmmmmmmmmmds
        dmmmmmmmmmmmmmds
        dmmmmmmmmmmmmdss
        gdmmmmmmmmmmmdss
        gdmmmmmmmmmmdsss
        ggdmmmmmmmmdssss
        gggddmmmmddsssss
        gggggdddddssssss
        ggggggssssssssgg
        ggggggggssssgggg""")
    P["field"] = sc.art("field", Lg, """
        ffffffff
        fffFffff
        ffffffff
        ffffffef
        feffffff
        ffffffff
        ffffFfff
        ffffffff""")
    P["grove"] = sc.art("grove", Lg, """
        ffffffff
        ffvvffff
        fvvvvfff
        fvvvveff
        ffvveeff
        ffffffff
        ffffffFf
        ffffffff""")

    # --- the road ---------------------------------------------------------------
    sc.z = 5
    st = dict(tarmac=P["cobble"], line=sc.m("marble"), kerb=P["kerb"], start=P["start"],
              grid=sc.m("marble"), chevron=None, kerb_rmax=0.0, chevron_rmax=0.0,
              outside=P["kerb"], dashes=None, boards=None)
    RD = draw_road(sc, cl, F, st)
    road = RD["road"]                                # whole cobble tiles
    track = RD["road"] | RD["edge"] | RD["shoulder"]
    shade = Shade()
    lay = {}                                         # texture -> tiles

    def put(name, mask):
        lay[name] = lay.get(name, np.zeros_like(track)) | mask
    taken = np.zeros_like(track)                     # off-road tiles already given to something

    def claim(name, mask):
        nonlocal taken
        m = mask & ~track & ~taken
        put(name, m)
        taken |= m
        return m

    # --- the plan: what is drivable -----------------------------------------------
    im = Image.new("L", (CELLS, CELLS), 0)
    ImageDraw.Draw(im).polygon([(float(x) / 8 - 0.5, float(y) / 8 - 0.5)
                                for x, y in zip(cl.x[::8], cl.y[::8])], fill=1)
    interior = np.array(im, dtype=bool)
    # the Circus: the sanded apron outside the sweep, widest at its far point
    CX, CY = 2484, 1144                              # the sweep's centre
    rr = np.hypot(F.gx - CX, (F.gy - CY) * (372.0 / 448.0))
    sand = (F.gy < CY) & (rr < 372) & ~track & ~interior
    # the Fountain: the marble apron outside the loop, from the flick's end to the exit
    FX, FY = 2080, 1848
    sa, sb = arc[7][0], arc[11][1]
    w = np.minimum(36.0, np.minimum((F.s - sa) * 0.6 + 6.0, (sb - F.s) * 0.6 + 6.0))
    apron = (F.s > sa) & (F.s < sb) & (F.lat < 0) & (F.edge < w) & ~track
    drivable = track | sand | apron
    ring = dilate(drivable, 1) & ~drivable           # the wall, right behind the kerbstones
    taken |= sand | apron | ring

    # the town: the loop's inside and a belt round it, in 32-texel blocks
    town = (interior | (F.D < 176)) & (F.gx > 440)
    town = coarse(town, 4)
    town &= ~((F.gx < 584) & (F.gy > 1312) & (F.gy < 2048))     # the west lane runs along the town's edge
    town = (town | dilate(drivable, 3)) & ~F.border
    citywall = dilate(town, 1) & ~town
    town_in = town & ~drivable & ~ring

    # --- the Circus: tiers round the arena, the spina down its middle -----------------------
    SX = 2488                                        # the tiers' centre: a 16-texel cell's middle
    rs = np.where(F.gy < CY, np.hypot(F.gx - SX, F.gy - CY), np.abs(F.gx - SX))
    stadium = (rs < 308) & (F.gy < 1560) & town_in
    g16 = np.arange(8, 4096, 16, dtype=np.float64)
    x16, y16 = np.meshgrid(g16, g16)
    r16 = np.where(y16 < CY, np.hypot(x16 - SX, y16 - CY), np.abs(x16 - SX))
    discs = [(m_, (r16 < r_) & (y16 < 1552 - 2 * (280 - r_) // 3)) for m_, r_ in
             (("seat_l", 280), ("seat_d", 248), ("seat_l", 216), ("sand", 184))]
    spina = R(SX - 8, 968, SX + 8, 1424)
    taken |= stadium
    # a belt of umbrella pines beyond the sand
    rr2 = np.hypot(F.gx - CX, (F.gy - CY) * (428.0 / 504.0))
    belt = (F.gy < CY + 56) & (rr2 < 428) & town_in & ~taken
    taken |= belt

    # --- the Fountain: a marble plinth right behind the kerbstones, two basins --------------
    fr = np.hypot(F.gx - FX, F.gy - FY)
    plinth = ((fr < 128) | R(2056, 1640, 2136, 1768)) & ~track & ~apron
    taken |= plinth
    palace = R(1968, 1552, 2112, 1768) & ~track & ~ring & ~plinth
    taken |= palace

    # --- the aqueduct: piers every 80 texels, the deck between them, the lane through a gap --
    AQ0, AQ1 = 2096, 2128
    piers = np.zeros_like(track)
    garden = (R(696, AQ1, 1208, 2232) | R(448, AQ1, 608, 2224)) & ~track & ~ring & town
    for k in range(-4, 8):
        x0 = 672 + 80 * k if k >= 0 else 592 + 80 * (k + 1)
        piers |= R(x0, AQ0, x0 + 24, AQ1)
        L = 176 if k >= 0 else 96
        b = bar(x0, AQ1, 24, L)
        shade.tiles(b, road, "cobble_s")
        shade.tiles(b, garden, "lawn_s")
        shade.leg(b, "x", 2268, 24, 776, 1216)
    deck = R(368, AQ0, 1256, AQ1) & ~piers & ~R(616, AQ0, 672, AQ1)
    under = [(616, AQ0), (672, AQ0), (672, AQ1), (616, AQ1)]       # the arch the lane runs under
    shade.tiles(under, road, "cobble_s")
    shade.leg(under, "y", 644, 24, AQ0, AQ1)
    aq = (piers | deck) & ~track
    ring &= ~aq
    taken |= aq | garden
    put("pier", piers & ~track)
    put("deck_n", deck & ~track & (ty == AQ0 // 8))
    put("deck_s", deck & ~track & (ty == AQ1 // 8 - 1))
    put("deck", deck & ~track & (ty > AQ0 // 8) & (ty < AQ1 // 8 - 1))
    put("lawn", garden)

    # --- landmarks, each dead ahead at the end of a leg -----------------------------------------
    # the Arch Gate: its piers either side of the colonnade's last hundred texels
    AX0, AX1 = 2776, 2816
    archp = (R(AX0, 3104, AX1, 3168) | R(AX0, 3240, AX1, 3304)) & ~track
    ring &= ~archp
    taken |= archp
    put("mblock", archp)
    put("column", archp & ((tx == AX0 // 8) | (tx == AX1 // 8 - 1)) & ((ty == 3160 // 8) | (ty == 3240 // 8)))
    under = [(AX0, 3160), (AX1, 3160), (AX1, 3248), (AX0, 3248)]
    shade.tiles(under, road, "cobble_s")
    shade.leg(under, "x", 3204, 32, AX0, AX1)
    # ...and the temple beyond the corner, dead ahead down the colonnade
    claim("column", R(3040, 3144, 3048, 3264) & ((ty % 2) == 1))
    claim("styl", R(3040, 3144, 3048, 3264))
    claim("mroof", R(3048, 3136, 3136, 3272))
    claim("mblock", R(1896, 1312, 1952, 1368))       # the campanile: dead ahead leaving the piazza
    claim("alley", R(560, 1136, 600, 1176))          # the Torre: dead ahead on the last alley,
    claim("mblock", R(544, 1120, 616, 1192))         # a dark well inside a pale parapet
    claim("column", R(1480, 3248, 1584, 3256) & ((tx % 2) == 0))   # Porta Colonna's temple front
    claim("styl", R(1480, 3248, 1584, 3256))
    claim("mroof", R(1480, 3256, 1584, 3328))
    # the duomo: its green dome dead ahead on the aqueduct's straight
    DX, DY = 1352, 2200
    claim("mroof", R(1328, 2064, 1376, 2160))
    dome = R(DX - 40, DY - 40, DX + 40, DY + 40)
    taken |= dome

    # --- the legs: crossings mean BRAKE ---------------------------------------------------------
    def zebra(axis, c, hw, at, depth=3):
        """a crossing on an axis-aligned leg: stripes along the direction of
        travel, a tile wide, every other tile across the road."""
        t0 = int(at) // 8
        cc = c // 8
        n = (hw - 4) // 8                               # whole tiles either side of the centre tile
        m = np.zeros_like(track)
        for k in range(-n, n + 1):
            if k % 2 == 0:
                if axis == "x":
                    m[cc + k, t0:t0 + depth] = True
                else:
                    m[t0:t0 + depth, cc + k] = True
        assert not (m & ~road).any(), ("zebra off the whole road tiles", axis, c, at)
        put("zebra", m)
    for x in (2520, 2608, 2696):                     # the Arch Gate: three, then the arch
        zebra("x", 3204, 32, x)
    zebra("y", 2824, 24, 1144 + 232), zebra("y", 2824, 24, 1144 + 112)       # the Circus
    zebra("y", 2144, 24, 1659 - 216), zebra("y", 2144, 24, 1659 - 120)       # the Fountain
    zebra("y", 1924, 24, 1484 + 152), zebra("y", 1924, 24, 1484 + 56)        # the Scalinata
    zebra("y", 644, 24, AQ0 - 240), zebra("y", 644, 24, AQ0 - 136)           # the Aqueduct bend
    zebra("y", 1532, 24, 3044 - 232), zebra("y", 1532, 24, 3044 - 128)       # Porta Colonna

    # the colonnade: columns either side of the start straight, their shadows across it
    cols = [x for x in range(1808, 2500, 32) if not (2080 <= x <= 2304)]
    cm = np.zeros_like(track)
    for x in cols:
        cm |= R(x, 3160, x + 8, 3168) | R(x, 3240, x + 8, 3248)
        b = bar(x, 3168, 8, 72)
        shade.tiles(b, road, "cobble_s")
        shade.leg(b, "x", 3204, 32, 1792, 2760)
    styl = (R(1792, 3160, 2504, 3168) | R(1792, 3240, 2504, 3248)) & ring
    ring &= ~styl
    put("column", cm & styl)
    put("styl", styl & ~cm)

    # the Scalinata: risers across the three diagonal alleys
    for v, nm, key in ((13, "step_a", tx + ty), (14, "step_b", tx - ty), (15, "step_a", tx + ty)):
        a, b = straight[v]
        put(nm, road & (F.s > a + 8) & (F.s < b - 8) & (key % 4 == 0))

    # --- the town's roofs: blocks of uneven size, the ridge along the longer side ----------------
    lx = np.zeros((CELLS, CELLS), dtype=np.int32)
    ly = np.zeros_like(lx)
    bw = np.ones_like(lx)
    bh = np.ones_like(lx)
    hsh = np.zeros_like(lx)
    y = 0
    while y < CELLS:
        h = int(rng.integers(8, 15))
        y1 = min(CELLS, y + h)
        x = -int(rng.integers(0, 6))
        while x < CELLS:
            w_ = int(rng.integers(6, 16))
            x0, x1 = max(0, x), min(CELLS, x + w_)
            lx[y:y1, x0:x1] = np.arange(x0, x1)[None, :] - x
            ly[y:y1, x0:x1] = np.arange(y, y1)[:, None] - y
            bw[y:y1, x0:x1], bh[y:y1, x0:x1] = w_, y1 - y
            hsh[y:y1, x0:x1] = int(rng.integers(0, 12))
            x += w_
        y = y1
    # the avenue: cypresses behind the wall, the length of the Via Sacra
    sv0, sv1 = arc[1][1] + 40, arc[4][0] - 40
    avenue = dilate(ring, 1) & town_in & ~taken & (F.s > sv0) & (F.s < sv1)
    # ...and along the west lane's outer side, the fields beyond them
    wl0, wl1 = arc[17][1] + 30, arc[18][0] - 60
    avenue |= dilate(ring, 1) & town_in & ~taken & (F.s > wl0) & (F.s < wl1) & (F.lat > 0)
    taken |= avenue
    put("cypress", avenue & ((tx + ty) % 2 == 0))
    put("lawn", avenue & ((tx + ty) % 2 == 1))
    built = town_in & ~taken
    alley = (lx == 0) | (ly == 0)
    court = (hsh <= 1) & (lx >= 3) & (lx <= bw - 3) & (ly >= 3) & (ly <= bh - 3)
    terrace = (hsh == 2) | ((hsh == 3) & (lx <= 3))
    ew = bw >= bh
    put("alley", built & alley)
    put("lawn", built & ~alley & court)
    put("terr", built & ~alley & terrace & ~court)
    body = built & ~alley & ~court & ~terrace
    put("roof_n", body & ew & (2 * ly <= bh))
    put("roof_s", body & ew & (2 * ly > bh))
    put("roof_w", body & ~ew & (2 * lx <= bw))
    put("roof_e", body & ~ew & (2 * lx > bw))
    # umbrella pines: in the courtyards and all along the belt beyond the Circus's sand
    put("lawn", belt)
    grp = (lay["lawn"] & ~garden & ~avenue).reshape(CELLS // 2, 2, CELLS // 2, 2).all(axis=(1, 3))
    gy2, gx2 = np.mgrid[0:CELLS // 2, 0:CELLS // 2]
    grp &= ((gx2 * 3 + gy2 * 5) % 3 != 0)
    pines = np.repeat(np.repeat(grp, 2, axis=0), 2, axis=1)
    # the countryside: olive groves, cypresses along the town wall
    country = ~town & ~citywall & ~F.border
    gv = (SC.noise(rng, period=20, octaves=2) > 0.6) & erode(country, 2)
    put("grove", gv)

    # --- the lit and the shaded wall ----------------------------------------------------
    def lit(wall, open_):
        nw = np.roll(open_, 1, 0) | np.roll(open_, 1, 1)          # open to the north or the west
        se = np.roll(open_, -1, 0) | np.roll(open_, -1, 1)
        w_ = np.roll(np.roll(open_, 1, 0), 1, 1) | np.roll(np.roll(open_, -1, 0), 1, 1)
        return wall & (nw | (~se & w_))
    ring &= ~plinth
    # (the track's own wall: by where it stands from the road — a wall to the
    # south or the east of the road faces the sun; no tile-by-tile flicker
    # round an arc)
    rl = ring & ((F.gx - cl.x[F.near]) + (F.gy - cl.y[F.near]) > 0)
    put("ring_l", rl)
    put("ring_s", ring & ~rl)
    cwl = lit(citywall, ~town & ~citywall)
    put("ring_l", citywall & cwl)
    put("ring_s", citywall & ~cwl)

    # --- cobble variants, away from paint and shadow ---------------------------------------
    hv = (tx * 7 + ty * 13 + (tx * ty) % 5) % 11
    s0 = (F.s < 60) | (F.s > cl.length - 170)
    free = road & ~shade.touched & ~s0 & ~lay["zebra"] & ~lay["step_a"] & ~lay["step_b"]
    put("cob2", free & (hv == 3))
    put("cob3", free & (hv == 7))

    # --- paint, bottom to top ---------------------------------------------------------------
    sc.z = 0
    sc.add_rect(P["field"], 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 1
    for nm in ("grove", "alley", "lawn", "terr", "roof_n", "roof_s", "roof_w", "roof_e", "mroof"):
        blocks(sc, P[nm], lay[nm])
    blocks(sc, P["mroof"], palace)
    blocks(sc, P["sand"], sand)
    blocks(sc, P["pave_a"], apron & ((tx + ty) % 2 == 0))
    blocks(sc, P["pave_b"], apron & ((tx + ty) % 2 == 1))
    # the Circus: nested shapes on the 16-grid, two materials turn about
    blocks(sc, P["seat_d"], stadium)
    for k, (m_, d16) in enumerate(discs):
        sc.z = 1.5 + 0.1 * k
        sc.add_mask(P[m_], d16, 16)
    sc.z = 2
    blocks(sc, P["mblock"], spina)
    # the fountain: plinth, basin, island, bowl, jet
    blocks(sc, P["mblock"], plinth)
    for k, (m_, a_, c_) in enumerate((("water", 96, 56), ("mblock", 40, 24), ("water", 24, 16))):
        sc.z = 2.1 + 0.1 * k
        sc.add_polys(P[m_], [octagon(FX, FY, a_, c_)])
    sc.z = 2.5
    blocks(sc, P["spray"], R(FX - 8, FY - 8, FX + 8, FY + 8))
    # the dome
    sc.add_polys(sc.m("dome_d"), [octagon(DX, DY, 40, 24)])
    sc.z = 2.6
    sc.add_polys(sc.m("dome"), [octagon(DX - 8, DY - 8, 32, 16)])
    sc.z = 2.7
    sc.add_polys(sc.m("dome_l"), [octagon(DX - 16, DY - 16, 16, 8)])
    sc.z = 3
    for nm in ("ring_l", "ring_s", "mblock", "styl", "pier", "deck", "deck_n", "deck_s"):
        blocks(sc, P[nm], lay[nm])
    sc.z = 3.5
    blocks(sc, P["column"], lay["column"])
    blocks(sc, P["cypress"], lay["cypress"])
    blocks(sc, P["pine"], pines)
    sc.z = 6
    for nm in ("cob2", "cob3", "zebra", "step_a", "step_b"):
        blocks(sc, P[nm], lay[nm])
    shade.flush(sc, P)
