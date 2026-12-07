#!/usr/bin/env python3
"""theme_autumn.py — SUPERFORGE GT circuit 8, MAPLE KNOT: autumn flatlands.

A dense ribbon folded on itself in golden-orange grassland at the end of the
day (art/fgt/tracks/autumn_layout.py is the centre line). What the floor is:

  * THE HEDGES. Every strip between two legs has a clipped hedge down its
    middle and every corner's inside is hedged right behind its kerb, so the
    ribbon is hemmed in, no leg can be reached from another and no corner can
    be cut (autumn_check.py proves both on the converted floor). The hedge is
    the Fields barrier (48 texels of run-off, pockets behind the kerbs) plus
    the MEDIAL line between any two legs, as whole tiles.
  * THE VIADUCT. A railway viaduct crosses the whole knot north to south. It
    is not part of the circuit and is not drawn: only its SHADOW is — a band
    64 texels wide, on tile borders, that every one of the six rows passes
    under square-on — and its stone piers either side of each row. Shadowed
    versions of the tarmac, its two edge-line tiles, the grass and the hedge.
  * TREES. Amber and red canopy is drawn as masses with 45-degree corners on
    the 16-texel grid (one full tile and four half tiles per colour, over
    one uniform ground); single trees, the orchard's rows, the bales, the
    barn and the farmhouse are whole-tile pixel art whose bare ground is the
    grass (or the hedge) under another name with the surface WALL, so a
    tile of them is solid whatever share of it the object covers.
  * LANDMARKS stand DEAD AHEAD at the end of a leg, just behind the hedge
    (the chase camera sees 33 texels either side and flattens the rest): the
    barn beyond hairpin one, the bale walls beyond hairpins two and five, the
    Great Maple inside hairpin two, the red maples where the Sickle closes,
    the pond beyond hairpin four, the slate farmhouse at the long return's
    end, the copse beyond the last corner.
  * LEAVES. Whole-tile variants of the grass with red, orange and yellow
    leaves, thick under the trees and along the hedges, never under a tile
    the road's edge cuts (the ground under every cut is the plain grass).

THE TILE BUDGET. The road's edge is on the coarse lattice everywhere
(q_plain = 4: three points a tile side) — 101 tiles for the bare ribbon where
the fine lattice took 171 — and every axis-aligned leg lies on a tile BORDER
(coordinate = 0 mod 8): the ribbon is 48 wide, so both its edges are then tile
borders, a road tile is all road and a verge tile all grass.
"""
from __future__ import annotations

import math

import numpy as np

import scene_core as SC
from scene_core import ROAD, KERB, GRASS, SAND, WALL, START, dilate, draw_road, noise
import autumn_layout as AL

CELLS = SC.CELLS

MATS = [
    # the road
    ("tarmac", "#40404c", ROAD), ("tarmac_speck", "#383844", ROAD),
    ("worn", "#484850", ROAD), ("worn_l", "#505058", ROAD),
    ("rubber", "#2c2c34", ROAD),
    ("line", "#f0e8d0", ROAD),
    ("kerb_a", "#a84028", KERB), ("kerb_b", "#f0e0b0", KERB),
    ("start_w", "#f8f8f8", START), ("start_k", "#181820", START),
    ("chevron", "#f8c830", ROAD),
    ("rleaf_r", "#a03820", ROAD), ("rleaf_o", "#c86820", ROAD), ("rleaf_y", "#d8a830", ROAD),
    # the grass, and the same colours under the things that stand on it
    ("grass", "#d09830", GRASS), ("grass_l", "#e0b040", GRASS), ("grass_d", "#b88028", GRASS),
    ("wg", "#d09830", WALL), ("wg_l", "#e0b040", WALL), ("wg_d", "#b88028", WALL),
    ("leaf_r", "#c85028", GRASS), ("leaf_o", "#d87820", GRASS), ("leaf_y", "#f0c840", GRASS),
    ("leaf_b", "#a87028", GRASS),
    ("board", "#f0e0b0", GRASS), ("board_bar", "#a84028", GRASS), ("board_k", "#503020", GRASS),
    # fields beyond the hedge
    ("stub", "#d8b048", GRASS), ("stub_d", "#b89038", GRASS),
    ("plough", "#946030", GRASS), ("plough_d", "#784824", GRASS),
    # hedges and trees
    ("hedge", "#586020", WALL), ("hedge_l", "#788030", WALL), ("hedge_d", "#384018", WALL),
    ("amb", "#d07818", WALL), ("amb_l", "#f0a830", WALL), ("amb_d", "#a85410", WALL),
    ("amb_k", "#783810", WALL),
    ("red", "#b83020", WALL), ("red_l", "#e05030", WALL), ("red_d", "#881c18", WALL),
    ("red_k", "#581010", WALL),
    ("bark", "#583820", WALL), ("bark_l", "#806040", WALL),
    ("orch", "#909028", WALL), ("orch_l", "#b0a838", WALL), ("orch_d", "#687018", WALL),
    ("apple", "#d03020", WALL),
    ("shade", "#a87428", GRASS), ("wshade", "#a87428", WALL),
    # the farm
    ("roof", "#a03c28", WALL), ("roof_d", "#782818", WALL), ("roof_l", "#c86040", WALL),
    ("wall_c", "#e8d8b0", WALL), ("wall_d", "#b0a080", WALL), ("wall_k", "#503828", WALL),
    ("slate", "#687488", WALL), ("slate_d", "#505c70", WALL), ("slate_l", "#8c98a8", WALL),
    ("bale", "#e8c858", WALL), ("bale_d", "#b89038", WALL), ("bale_l", "#f8e088", WALL),
    ("pond", "#4c7c98", SAND), ("pond_l", "#70a0b8", SAND), ("pond_d", "#38607c", SAND),
    # the viaduct: its shadow, and its piers
    ("tarmac_s", "#282830", ROAD), ("tarmac_s2", "#20202a", ROAD), ("line_s", "#a09880", ROAD),
    ("grass_s", "#886428", GRASS), ("grass_sl", "#987830", GRASS), ("grass_sd", "#745420", GRASS),
    ("hedge_s", "#384018", WALL), ("hedge_sl", "#4c5420", WALL), ("hedge_sd", "#242c10", WALL),
    ("stone", "#989088", WALL), ("stone_l", "#c0b8a8", WALL), ("stone_d", "#605850", WALL),
    ("stone_k", "#3c3830", WALL),
]

GRASS_ART = """
gggggggg
gglggggg
gglggdgg
gggggdgg
gggggggg
gdggglgg
gdggglgg
gggggggg"""


def rows_of(text):
    return [r.strip() for r in text.strip().split("\n")]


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
    x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1))
    assert x0 % 8 == 0 and y0 % 8 == 0 and x1 % 8 == 0 and y1 % 8 == 0, (x0, y0, x1, y1)
    m = np.zeros((CELLS, CELLS), dtype=bool)
    m[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = True
    return m


def octagon16(cx, cy, r, cut=None):
    """a mask on the 16-texel grid (256 x 256): an octagon of half-width r
    cells about cell (cx, cy), its corners cut by `cut` cells."""
    cut = r // 2 if cut is None else cut
    yy, xx = np.mgrid[0:256, 0:256]
    dx, dy = np.abs(xx - cx), np.abs(yy - cy)
    return (dx <= r) & (dy <= r) & (dx + dy <= 2 * r - cut)


def up2(m):
    return np.repeat(np.repeat(m, 2, axis=0), 2, axis=1)


def medial(F, L, far=420.0):
    """tiles either side of the line that is as near one leg of the loop as
    another: where the nearest centre-line point jumps by more than `far`
    texels of lap between neighbouring tiles."""
    s = F.s.astype(np.float64)
    out = np.zeros(s.shape, dtype=bool)
    for ax in (0, 1):
        n = np.roll(s, -1, axis=ax)
        d = np.abs(s - n)
        j = np.minimum(d, L - d) > far
        out |= j | np.roll(j, 1, axis=ax)
    return out


def theme(sc, cl, F, rng):
    for name, col, surf in MATS:
        sc.mat(name, col, surf)
    K = AL.KNOT
    rows = K["rows"]
    V, BAND = int(K["V"]), int(K["band"])
    grows = rows_of(GRASS_ART)
    G_ = {"g": "grass", "l": "grass_l", "d": "grass_d"}
    WG = {"g": "wg", "l": "wg_l", "d": "wg_d"}
    P = {}
    HEDGE = """
        hhkhhHhh
        hHhhkhhh
        hhhHhhkh
        khhhhhhH
        hhHhkhhh
        hkhhhHhh
        Hhhkhhhk
        hhhhHhhh"""

    def tex(name, legend, text, ground=G_):
        """an 8 x 8 texture: '.' is the grass at that place (through `ground`:
        the grass itself, or its WALL-surfaced twin)."""
        rws = rows_of(text)
        a = [[sc.m(ground[grows[y % 8][x % 8]]) if c == "." else sc.m(legend[c])
              for x, c in enumerate(row)] for y, row in enumerate(rws)]
        P[name] = sc.pattern(name, a)
        return P[name]

    hrows = rows_of(HEDGE)
    HGm = {"h": "hedge", "H": "hedge_l", "k": "hedge_d"}

    def obj(name, legend, text, ground="grass"):
        """whole-tile pixel art of something solid: a W x H-tile picture cut
        into tiles (name_x_y); its bare ground ('.') is the WALL-surfaced
        grass, or the hedge it stands in."""
        rws = rows_of(text)
        h, w = len(rws) // 8, len(rws[0]) // 8
        gnd = (lambda x, y: WG[grows[y][x]]) if ground == "grass" else (lambda x, y: HGm[hrows[y][x]])
        for j in range(h):
            for i in range(w):
                a = [[sc.m(gnd(x, y)) if rws[j * 8 + y][i * 8 + x] == "."
                      else sc.m(legend[rws[j * 8 + y][i * 8 + x]]) for x in range(8)] for y in range(8)]
                P[f"{name}_{i}_{j}"] = sc.pattern(f"{name}_{i}_{j}", a)
        return w, h

    # --- textures --------------------------------------------------------------------
    T = {".": "tarmac", "o": "tarmac_speck", "w": "worn", "W": "worn_l", "k": "rubber",
         "a": "kerb_a", "b": "kerb_b", "S": "start_w", "K": "start_k",
         "r": "rleaf_r", "e": "rleaf_o", "y": "rleaf_y"}
    TAR = """
        ........
        ...o....
        ........
        ......o.
        ........
        .o......
        ........
        ....o..."""
    tar = sc.art("tarmac", T, TAR)
    P["worn"] = sc.art("worn", T, """
        wwwwwwww
        www.wwww
        wwwwwwWw
        wwwwwwww
        wWwwwwww
        wwwww.ww
        wwwwwwww
        wwwWwwww""")
    P["skid"] = sc.art("skid", T, """
        ........
        kkkkkkkk
        kkkkkkkk
        ......o.
        ........
        .o......
        kkkkkkkk
        ....o...""")
    P["rleaf"] = sc.art("rleaf", T, """
        ........
        ...o.r..
        .e......
        ......o.
        ...y....
        .o....e.
        ..r.....
        ....o...""")
    start = sc.art("start", T, "\n".join(["SSSSKKKK"] * 4 + ["KKKKSSSS"] * 4))
    kerb = sc.art("kerb", T, "\n".join(["aaaabbbb"] * 4 + ["bbbbaaaa"] * 4))
    grass = tex("grass", {}, "\n".join(["........"] * 8))
    wgrass = tex("wgrass", {}, "\n".join(["........"] * 8), ground=WG)   # the same, solid
    LF = {"r": "leaf_r", "o": "leaf_o", "y": "leaf_y", "b": "leaf_b"}
    tex("leaf1", LF, """
        ........
        ........
        .....o..
        ....oo..
        ........
        .b......
        ........
        ........""")
    tex("leaf2", LF, """
        ........
        .oo.....
        .or.....
        ........
        .....b..
        ....yy..
        .....y..
        ........""")
    tex("leaf3", LF, """
        .oo...b.
        .or..bb.
        ......o.
        ..yy....
        ..y..rr.
        b....ro.
        bb.o....
        ...oo...""")
    tex("leaf4", LF, """
        ........
        ......y.
        .....yy.
        .b......
        .bo.....
        ..oo....
        ........
        ........""")
    tex("stub", {"s": "stub", "t": "stub_d"},
        "\n".join(["ssssssss", "ssssssss", "tttttttt", "ssssssss"] * 2))
    tex("plough", {"p": "plough", "q": "plough_d"}, "\n".join(["ppqqppqq"] * 8))
    HG = {"h": "hedge", "H": "hedge_l", "k": "hedge_d", "A": "amb", "a": "amb_l", "D": "amb_d",
          "x": "amb_k", "R": "red", "r": "red_l", "E": "red_d", "X": "red_k"}
    tex("hedge", HG, HEDGE)
    tex("amber", HG, """
        AAaAADAA
        AaaaADDA
        aaAaAAAD
        AAADxDAA
        DAADDAaA
        DDAAAaaa
        xDAaAAaA
        ADAAaADD""")
    tex("maple", HG, """
        RRrRRERR
        RrrrREER
        rrRrRRRE
        RRREXERR
        ERREERrR
        EERRRrrr
        XERrRRrR
        RERRrREE""")
    tex("shade", {"s": "shade"}, "\n".join(["ssssssss"] * 8))
    # the viaduct's shadow
    S = {".": "tarmac_s", "o": "tarmac_s2", "g": "grass_s", "l": "grass_sl", "d": "grass_sd",
         "h": "hedge_s", "H": "hedge_sl", "k": "hedge_sd",
         "s": "stone", "L": "stone_l", "D": "stone_d", "K": "stone_k"}
    P["tar_s"] = sc.art("tar_s", S, TAR)
    P["grass_s"] = sc.art("grass_s", S, GRASS_ART)
    P["hedge_s"] = sc.art("hedge_s", S, HEDGE)
    P["pier_n"] = sc.art("pier_n", S, """
        LLLLLLLL
        LLLLLLLL
        sssLssss
        sssLssss
        LLLLLLLL
        ssssssLs
        ssssssLs
        LLLLLLLL""")
    P["pier_s"] = sc.art("pier_s", S, """
        sssLssss
        sssLssss
        LLLLLLLL
        ssssssLs
        ssssssLs
        DDDDDDDD
        KKKKKKKK
        KKKKKKKK""")
    # things that stand on the grass (solid)
    O = {"A": "amb", "a": "amb_l", "D": "amb_d", "x": "amb_k", "R": "red", "r": "red_l",
         "E": "red_d", "X": "red_k", "t": "bark", "T": "bark_l", "s": "wshade",
         "O": "orch", "o": "orch_l", "Q": "orch_d", "p": "apple",
         "f": "roof", "F": "roof_d", "e": "roof_l", "c": "wall_c", "C": "wall_d",
         "b": "bale", "B": "bale_d", "y": "bale_l",
         "K": "wall_k", "g": "slate", "G": "slate_d", "h": "slate_l"}
    TREE = """
        .....DDDD.......
        ...DDAAAAAD.....
        ..DAAAaaAAAD....
        .DAAaaaaaAAAD...
        .DAaaaaaAAAADs..
        DAAaaaAAAAAADss.
        DAAAaAAAAADADss.
        DAAAAAAAAAADDss.
        DAAAAAAADAADDss.
        xDAAAADAAADDxss.
        .DDAAAAADDDDsss.
        .xDDADDDDDDxsss.
        ..xDDDDDDxxssss.
        ...xxxxxxsssss..
        .....ssssssss...
        ................"""
    OH = dict(O, s="hedge_d")                      # in a hedge, a tree's shadow is the hedge's dark
    obj("tree", OH, TREE, "hedge")
    obj("rtree", dict(OH, A="red", a="red_l", D="red_d", x="red_k"), TREE, "hedge")
    obj("bare", OH, """
        ................
        ...t......t.....
        ....t....t..t...
        .t...t..t..t....
        ..tt..tTt.t.....
        ....ttTTtt...t..
        .tt...TTTtttt...
        ...tttTTTt..s...
        .....tTTTtss....
        ...tt.tTt.tss...
        ..t...ts.t.ts...
        .t...ts..st.ts..
        ....t.s...s.....
        ...t.s..........
        ................
        ................""", "hedge")
    obj("orch", O, """
        ................
        ....QQQQQQ......
        ..QQOOOOOOQQ....
        .QOOoooOOpOOQ...
        .QOooooOOOOOQ...
        QOOopoOOOOOOOQs.
        QOOoOOOOOpOOOQs.
        QOOOOOOpOOOOOQss
        QOpOOOOOOOOOQQss
        QOOOOOOOOOOQQQss
        .QOOOpOOOQOQQsss
        .QQOOOOOQQQQQss.
        ..QQQQQQQQQQsss.
        ....QQQQQQsssss.
        ......ssssss....
        ................""")
    obj("bale", O, """
        ........
        .yyyyyy.
        ybbbbbbB
        ybBbbBbB
        ybbbbbbB
        ybBbbBbB
        .BBBBBBs
        ..ssssss""")
    P["roof"] = sc.art("roof", O, "\n".join(["fffFfffF"] * 8))
    P["ridge"] = sc.art("ridge", O, "\n".join(["fffFfffF"] * 3 + ["eeeeeeee", "FFFFFFFF"]
                                             + ["fffFfffF"] * 3))
    P["wallv"] = sc.art("wallv", O, "\n".join(["cccccccC"] * 2 + ["ccKKKccC"] * 4 + ["cccccccC"] * 2))
    P["slate"] = sc.art("slate", O, "\n".join(["gggGgggG"] * 8))
    P["sridge"] = sc.art("sridge", O, "\n".join(["gggGgggG"] * 3 + ["hhhhhhhh", "GGGGGGGG"]
                                               + ["gggGgggG"] * 3))
    PD = {"w": "pond", "W": "pond_l", "d": "pond_d"}
    P["pond"] = sc.art("pond", PD, """
        wwwwwwww
        wwWWwwww
        wwwwwwdw
        wwwwwwww
        wdwwwWWw
        wwwwwwww
        wwwWwwww
        wwwwwwww""")
    B = {"p": "board", "x": "board_bar", "k": "board_k"}
    for n, art in ((3, "pxpxpxpp"), (2, "ppxpxppp"), (1, "pppxpppp")):
        tex(f"board{n}", B, "\n".join(["pppppppp"] + [art] * 5 + ["pppppppp", "kkkkkkkk"]))

    # --- the road first: its masks decide where everything else may go --------------------
    sc.z = 5
    st = dict(tarmac=tar, kerb=kerb, start=start, line=sc.m("line"), grid=sc.m("line"),
              chevron=sc.m("chevron"), boards=None,
              kerb_rmax=420.0, chevron_rmax=140.0, q_plain=SC.Q_COARSE)
    rd = draw_road(sc, cl, F, st)
    road, edge, shoulder = rd["road"], rd["edge"], rd["shoulder"]
    hard = road | edge | shoulder                # tiles the road layer paints into
    ty, tx = np.mgrid[0:CELLS, 0:CELLS]
    band = (tx >= V // 8) & (tx < (V + BAND) // 8)
    y_top, y_bot = int(rows["y1"]) - 232, int(rows["y6"]) + 312
    band &= (ty >= y_top // 8) & (ty < y_bot // 8)

    # --- the hedges --------------------------------------------------------------------
    med = medial(F, cl.length) & (F.edge >= 30) & (F.edge < 112)
    K_ = AL.KNOT
    orchard_box = R(int(K_["xA"]) + 136, int(rows["y2e"]) + 40, V - 24, int(rows["y4"]) - 32)
    wall = (dilate(F.zone, 2) & ~F.zone) | med | (~F.zone & (F.edge < 48) & ~orchard_box)
    wall &= ~hard

    import os
    if os.environ.get("AUT_DEBUG"):
        np.savez(os.environ["AUT_DEBUG"], zone=F.zone, wall=wall, hard=hard, road=road)

    # --- the viaduct: shadow and piers -----------------------------------------------------
    piers = np.zeros_like(road)
    cross = []                                   # (row y, half width) of each crossing
    for key in ("y1", "y2e", "y3", "y4", "y5", "y6"):
        yc = int(rows[key])
        j = int(np.argmin(np.hypot(cl.x - (V + BAND / 2), cl.y - yc)))
        assert abs(cl.y[j] - yc) < 0.5 and abs(math.sin(cl.h[j])) > 0.999, (key, cl.y[j], cl.h[j])
        hw = int(round(cl.hw[j]))
        assert hw % 8 == 0
        cross.append((yc, hw))
        for sgn in (-1, 1):
            y0 = yc + sgn * (hw + 16) - (16 if sgn < 0 else 0)
            piers |= R(V + 8, y0, V + BAND - 8, y0 + 16)
    for y0 in (y_top, y_top + 96, y_bot - 16, y_bot - 112):
        piers |= R(V + 8, y0, V + BAND - 8, y0 + 16)
    assert not (piers & hard).any()

    # --- canopy: masses of amber and red, on the 16-texel grid ------------------------------
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    xw, xA, xE, xS, xH4 = (int(K[k]) for k in ("xw", "xA", "xE", "xS", "xH4"))
    y1, y2e, y2w, y3, y4, y5, y6 = (int(rows[k]) for k in ("y1", "y2e", "y2w", "y3", "y4", "y5", "y6"))
    amber16 = np.zeros((256, 256), dtype=bool)
    maple16 = np.zeros((256, 256), dtype=bool)
    pond16 = np.zeros((256, 256), dtype=bool)

    clear = ~hard & (F.edge >= 24.0)                 # where something solid may stand

    def clump(kind, x, y, r, cut=None, margin=24.0):
        m = octagon16(int(round(x / 16.0)), int(round(y / 16.0)), r, cut)
        ring = dilate(up2(m), 1)
        if hard[ring].any() or F.edge[ring].min() < margin:
            print(f"autumn: the {kind} clump at ({x:.0f}, {y:.0f}) would touch the road: left out")
            return
        (amber16 if kind == "amber" else maple16)[m] = True

    def beyond_from(x, y, dx, dy, what=None):
        """walk from (x, y) by tiles in direction (dx, dy): the first tile
        past the run-off (or of `what`). Returns its texel corner."""
        cx, cy = int(x // 8), int(y // 8)
        for _ in range(60):
            if (what[cy, cx] if what is not None else (not F.zone[cy, cx] and not hard[cy, cx])):
                return cx * 8, cy * 8
            cx, cy = cx + dx, cy + dy
        raise ValueError(f"nothing beyond ({x}, {y})")

    clump("maple", xA + 104, y2w + 104, 3, 2, margin=4.0)      # the Great Maple, inside hairpin two's bulb
    sx_, sy_ = beyond_from(xS, y6 + 32, 0, 1)        # where the Sickle closes: dead ahead
    clump("maple", xS + 8, sy_ + 56, 2)
    clump("maple", xS - 88, sy_ + 40, 1, 1)
    nx_, ny_ = beyond_from(xw, y1 - 40, 0, -1)       # the copse beyond the last corner
    clump("amber", xw, ny_ - 56, 3)
    clump("amber", xw - 104, ny_ - 8, 2)
    ex_, ey_ = beyond_from(xE + 40, y3, 1, 0)        # beyond the Sickle's opening
    clump("amber", ex_ + 56, y3 - 16, 2)
    clump("amber", ex_ + 120, y3 + 56, 2)
    clump("amber", V + 32, y_top - 40, 3)            # the banks the viaduct stands on
    clump("amber", V + 32, y_bot + 40, 3)
    # the pond, behind the hedge dead ahead of row 6 (hairpin four), and its trees
    px_, py_ = beyond_from(xH4 - 32, y6 + 24, -1, 0)
    pond16[(y6 - 40) // 16:(y6 + 72) // 16, (px_ - 104) // 16:(px_ - 24) // 16] = True
    pond16[(y6 - 40) // 16, (px_ - 104) // 16] = pond16[(y6 + 56) // 16, (px_ - 40) // 16] = False
    clump("amber", px_ - 152, y6 + 88, 2)
    clump("maple", px_ - 136, y6 - 72, 1, 1)
    # copses out in the fields
    for (cx_, cy_, r_, kind_) in ((616, 712, 3, "amber"), (696, 808, 1, "maple"), (3416, 904, 2, "amber"),
                                  (3320, 3208, 3, "amber"), (3432, 3128, 1, "maple"), (712, 3304, 2, "amber"),
                                  (1912, 616, 2, "amber"), (2712, 3512, 2, "amber"), (504, 2008, 2, "amber"),
                                  (3608, 2104, 3, "amber"), (3512, 2008, 1, "maple"), (1208, 3608, 1, "maple")):
        clump(kind_, cx_, cy_, r_, 1 if r_ == 1 else None)
    canopy = up2(amber16 | maple16)
    canopy_ring = dilate(canopy, 1)
    pond = up2(pond16)
    pond_ring = dilate(pond, 1)
    assert not (pond_ring & (hard | F.zone)).any(), "the pond is in the run-off"

    # --- the farm, and the other things placed dead ahead of a leg ------------------------------
    lay = {}                                     # texture -> tiles (whole-tile things)
    solid = np.zeros_like(road)                  # tiles taken by something solid

    def put(name, mask):
        lay[name] = lay.get(name, np.zeros_like(road)) | mask

    def building(x0, y0, x1, y1_, roofs, face):
        """a roof [x0, x1) x [y0, y1_), its ridge running north-south, a
        cream wall one tile wide on its `face` side ("w" or "e")."""
        nonlocal solid
        m = R(x0, y0, x1, y1_)
        xr = (x0 + x1) // 16 * 8
        put(roofs[0], m & ~R(xr, y0, xr + 8, y1_))
        put(roofs[1], R(xr, y0, xr + 8, y1_))
        fx = x0 - 24 if face == "w" else x1
        put("wallv", R(fx, y0, fx + 24, y1_))
        solid |= m | R(fx, y0, fx + 24, y1_)

    def bales(x0, y0, x1, y1_):
        nonlocal solid
        put("bale_0_0", R(x0, y0, x1, y1_))
        solid |= R(x0, y0, x1, y1_)

    bx, _ = beyond_from(xE + 88 + 32, y1, 1, 0)      # the barn: dead ahead of the start straight
    building(bx + 40, y1 - 64, bx + 176, y1 + 56, ("roof", "ridge"), "w")
    bales(bx + 16, y1 + 72, bx + 72, y1 + 96)
    mx, _ = beyond_from(xA - 32, y2w, -1, 0, wall)   # the bale wall dead ahead of hairpin two
    bales(mx - 24, y2w - 40, mx + 24, y2w + 40)
    mx, _ = beyond_from(xE + 88 + 32, y5, 1, 0, wall)          # ...and of hairpin five
    bales(mx - 16, y5 - 40, mx + 40, y5 + 40)
    hx, _ = beyond_from(xw - 32, y4, -1, 0)          # the farmhouse: dead ahead of the long return
    building(hx - 168, y4 - 56, hx - 40, y4 + 48, ("slate", "sridge"), "e")
    # bales in the hedge north of the grid: the paddock
    for sv in np.arange(-232.0, 120.0, 48.0):
        j = cl.at_s(sv)
        gx_, gy_ = beyond_from(cl.x[j], cl.y[j] - cl.hw[j] - 8.0, 0, -1)
        bales(gx_ // 16 * 16, gy_, gx_ // 16 * 16 + 24, gy_ + 16)
    assert clear[solid].all(), "a building stands on the road's edge"
    assert not (solid & canopy_ring).any()

    # --- trees: the orchard round the esses, single trees along the hedges ---------------------
    ring1 = dilate(F.zone, 1) & ~F.zone              # the hedge's first row: always hedge
    beyond = ~F.zone & ~hard
    occ = solid | canopy_ring | pond_ring | band | piers | wall
    occ_t = occ.copy()
    okc = beyond & ~occ & orchard_box
    blk = okc & np.roll(okc, -1, 0) & np.roll(okc, -1, 1) & np.roll(np.roll(okc, -1, 0), -1, 1)
    anchors = {"orch": [], "tree": [], "bare": [], "rtree": []}
    for cy, cx in zip(*np.nonzero(blk & (tx % 4 == 1) & (ty % 4 == 1))):
        anchors["orch"].append((cx, cy))
        occ_t[cy:cy + 2, cx:cx + 2] = True
    occ_t = (occ_t & ~wall) | solid | canopy_ring | pond_ring | band | piers
    okw = wall & ~occ_t
    # each strip has its own wall, so a driver knows the row he is on: a clipped
    # hedge between rows 1 and 2 and round the corners, a line of red maples
    # along the south of the long return (rows 4 | 5), a line of amber trees
    # between rows 5 and 6. Whole tiles of the canopy textures: no new tiles.
    # (Under the viaduct every wall is the shadowed hedge.)
    wy, wx = ty * 8 + 4, tx * 8 + 4
    red_line = wall & ~band & ~occ_t & (wy > y4 + 24) & (wy < y5 - 24) & (wx > xw + 160) & (wx < xE - 16)
    amb_line = wall & ~band & ~occ_t & (wy > y5 + 24) & (wy < y6 - 24) & (wx > xH4 + 160) & (wx < xE - 16)
    occ_t |= red_line | amb_line
    ret_a, ret_b = arc[21][1] + 520.0, arc[21][1] + 880.0     # where the maples' leaves lie on the road
    # red trees in the hedge round the inside of the Sickle's sweep: they count the corner round
    for sv in np.arange(arc[12][0] + 40.0, arc[13][1] + 30.0, 56.0):
        j = cl.at_s(sv)
        ix, iy = math.cos(cl.h[j]), math.sin(cl.h[j])            # towards the inside (a right turn)
        hx_, hy_ = cl.x[j] + ix * (cl.hw[j] + 60.0), cl.y[j] + iy * (cl.hw[j] + 60.0)
        cx, cy = int(hx_ // 8), int(hy_ // 8)
        best = None
        for dy_ in (0, -1, 1, -2, 2):
            for dx_ in (0, -1, 1, -2, 2):
                if okw[cy + dy_:cy + dy_ + 2, cx + dx_:cx + dx_ + 2].all() \
                        and not occ_t[cy + dy_ - 1:cy + dy_ + 3, cx + dx_ - 1:cx + dx_ + 3].any():
                    best = best or (cx + dx_, cy + dy_)
        if best:
            anchors["rtree"].append(best)
            occ_t[best[1]:best[1] + 2, best[0]:best[0] + 2] = True
    kinds = ("tree", "tree", "tree", "bare", "bare", "rtree")
    for ty0 in range(0, CELLS - 4, 3):
        for tx0 in range(0, CELLS - 6, 5):
            cx, cy = tx0 + int(rng.integers(0, 4)), ty0 + int(rng.integers(0, 2))
            if rng.random() > 0.7:
                continue
            if okw[cy:cy + 2, cx:cx + 2].all() and not occ_t[cy - 1:cy + 3, cx - 1:cx + 3].any():
                anchors[kinds[int(rng.integers(0, len(kinds)))]].append((cx, cy))
                occ_t[cy:cy + 2, cx:cx + 2] = True
    trees = np.zeros_like(road)
    for name, lst in anchors.items():
        for (cx, cy) in lst:
            for j in range(2):
                for i in range(2):
                    put(f"{name}_{i}_{j}", R(cx * 8 + i * 8, cy * 8 + j * 8, cx * 8 + i * 8 + 8, cy * 8 + j * 8 + 8))
            trees[cy:cy + 2, cx:cx + 2] = True
    print("autumn: trees", {k: len(v) for k, v in anchors.items()})

    # --- the fields beyond the hedges --------------------------------------------------------
    # a patchwork on an 88-tile block: a block is one field, two (split either
    # way) or four; pasture (the plain grass), stubble or plough; a hedge
    # between any two. Whole blocks only, clear of the world's wrap border
    FS, F0 = 88, 36
    bx_, by_ = (tx - F0) // FS, (ty - F0) // FS
    u, w_ = (tx - F0) % FS, (ty - F0) % FS
    nb = (CELLS - 2 * F0) // FS
    whole = (tx >= F0) & (ty >= F0) & (bx_ < nb) & (by_ < nb)
    split = (bx_ * 5 + by_ * 3 + (bx_ * by_) % 4) % 4          # 0 whole, 1 W|E, 2 N/S, 3 quarters
    hx_ = np.where((split == 1) | (split == 3), u // (FS // 2), 0)
    hy_ = np.where((split == 2) | (split == 3), w_ // (FS // 2), 0)
    fkind = (bx_ * 7 + by_ * 13 + hx_ * 3 + hy_ * 5 + (bx_ + 2 * by_) % 3) % 6     # 0 1 2 pasture, 3 4 stubble, 5 plough
    lane = (u == 0) | (w_ == 0) | ((hx_ > 0) & (u == FS // 2)) | ((hy_ > 0) & (w_ == FS // 2)) \
        | (((split == 1) | (split == 3)) & (u == FS // 2)) | (((split == 2) | (split == 3)) & (w_ == FS // 2))
    far = whole & ~F.inside & ~dilate(F.zone | wall, 6) & ~occ & ~trees & ~dilate(band, 3)
    fields = {"stub": far & ~lane & ((fkind == 3) | (fkind == 4)),
              "plough": far & ~lane & (fkind == 5)}
    fhedge = far & lane
    # ...and the one enclosed by the knot itself, between row 2 and row 3 east of the viaduct
    inner = beyond & ~wall & ~occ & ~trees & R(V + BAND + 16, y2e + 40, xE + 200, y3 - 40)
    fields["stub"] = fields["stub"] | (inner & ~dilate(wall, 1))

    # --- leaves: drifts, thick under the trees and along the hedges -----------------------------
    n1 = noise(rng, period=28, octaves=2)
    n2 = rng.random((CELLS, CELLS))
    w_ = wall | canopy | trees
    prox = np.where(dilate(w_, 1), 1.0, np.where(dilate(w_, 2), 0.6, np.where(dilate(w_, 3), 0.3, 0.0)))
    v = 0.42 * prox + 1.8 * (n1 - 0.5) + 0.22 * n2
    taken = hard | wall | band | canopy_ring | pond_ring | solid | trees | far | inner
    leafy = ~taken & (F.edge < 220)
    kind = (rng.random((CELLS, CELLS)) * 2).astype(int)
    put("leaf3", leafy & (v > 0.62))
    put("leaf2", leafy & (v > 0.40) & (v <= 0.62) & (kind == 0))
    put("leaf4", leafy & (v > 0.40) & (v <= 0.62) & (kind == 1))
    put("leaf1", leafy & (v > 0.22) & (v <= 0.40))

    # --- on the tarmac: the worn middle of the straights, rubber into the stops, leaves ----------
    worn = np.zeros_like(road)
    skid = np.zeros_like(road)
    keep = np.ones(cl.n, dtype=bool)                 # where the tarmac carries no paint
    for v_ in arc:
        p = next(q for q in cl.pieces if q.kind == "A" and q.vertex == v_)
        if p.radius <= st["chevron_rmax"]:
            a0 = arc[v_][0]
            keep &= ~(((cl.s - (a0 - 252.0)) % cl.length) < 252.0)
    keep &= ~(((cl.s + 110.0) % cl.length) < 130.0)  # the grid and the chequer
    for i, p in enumerate(cl.pieces):
        if p.kind != "S" or p.length < 200 or min(abs(math.sin(p.h0)), abs(math.cos(p.h0))) > 1e-6:
            continue
        a0, b0 = cl.piece_range(i)
        on = (((F.s - (a0 + 48.0)) % cl.length) < (p.length - 96.0)) & keep[F.near]
        worn |= road & on & (np.abs(F.lat) < 8.0)
    for v_, back, ln in ((1, 380.0, 128.0), (16, 300.0, 250.0), (20, 380.0, 128.0), (22, 380.0, 128.0)):
        a0 = arc[v_][0]
        sg = next(q for q in cl.pieces if q.kind == "A" and q.vertex == v_).sign
        on = ((F.s - (a0 - back)) % cl.length) < ln
        lat = F.lat * (-sg)                          # towards the outside of the corner to come
        skid |= road & on & (lat > 8.0) & (lat < 16.0)
    worn &= ~band & ~skid
    skid &= ~band
    es_a, es_b = arc[7][1], arc[11][1] + 40.0
    rl = road & ((((F.s - es_a) % cl.length) < (es_b - es_a))
                 | (((F.s - ret_a) % cl.length) < (ret_b - ret_a))) & (np.abs(F.lat) > 8.0) \
        & ~dilate(edge | shoulder, 1) & (rng.random((CELLS, CELLS)) < 0.30)
    # the marker where the Sickle tightens: two chevrons on its short straight
    chev = []
    for back in (24.0, 56.0):
        o, r, f = SC.snap_frame(cl, arc[14][0] - back)
        for q in ([(-16, 0), (-8, 0), (8, 16), (0, 16)], [(0, 16), (8, 16), (-8, 32), (-16, 32)]):
            chev.append(SC.in_frame((o, r, f), q))
    # ...and one before hairpin two, on the few texels of straight the kink leaves it
    o, r, f = SC.snap_frame(cl, arc[5][0] - 34.0)
    for q in ([(16, 0), (8, 0), (-8, 16), (0, 16)], [(0, 16), (-8, 16), (8, 32), (16, 32)]):
        chev.append(SC.in_frame((o, r, f), q))
    # braking boards on the outside of the stops, 150 / 100 / 50 before the turn
    for v_ in (1, 14, 16, 20, 22):
        a0 = arc[v_][0]
        sg = next(q for q in cl.pieces if q.kind == "A" and q.vertex == v_).sign
        for nbar, back in ((3, 150.0), (2, 100.0), (1, 50.0)):
            j = cl.at_s(a0 - back)
            x, y = cl.offset(-sg * (cl.hw[j] + 12.0), j)
            cx, cy = int(x // 8), int(y // 8)
            fr = SC.snap_frame(cl, a0 - back)
            ox, oy = int(-sg * fr[1][0]), int(-sg * fr[1][1])        # one tile further out
            x0_, x1_ = sorted((cx, cx + ox))
            y0_, y1_ = sorted((cy, cy + oy))
            if abs(ox) + abs(oy) == 1 and not (hard | wall | band | solid | trees | pond_ring)[y0_:y1_ + 1, x0_:x1_ + 1].any():
                for name in ("leaf1", "leaf2", "leaf3", "leaf4"):
                    lay[name][y0_:y1_ + 1, x0_:x1_ + 1] = False
                put(f"board{nbar}", R(x0_ * 8, y0_ * 8, x1_ * 8 + 8, y1_ * 8 + 8))

    # --- paint, bottom to top -------------------------------------------------------------------
    sc.z = 0
    sc.add_rect(grass, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 1
    for name, mask in fields.items():
        blocks(sc, P[name], mask)
    for name in ("leaf1", "leaf2", "leaf3", "leaf4", "board1", "board2", "board3"):
        if name in lay:
            blocks(sc, P[name], lay.pop(name))
    sc.z = 2
    blocks(sc, P["hedge"], (wall | fhedge) & ~band & ~red_line & ~amb_line)
    blocks(sc, P["maple"], red_line)
    blocks(sc, P["amber"], amb_line)
    sc.z = 3
    blocks(sc, wgrass, canopy_ring & ~canopy)
    blocks(sc, grass, pond_ring & ~pond)
    sc.z = 3.2
    sc.add_mask(P["amber"], amber16, 16)
    sc.add_mask(P["maple"], maple16, 16)
    sc.add_mask(P["pond"], pond16, 16)
    sc.z = 4
    for name, mask in lay.items():
        blocks(sc, P[name], mask)
    sc.z = 6
    blocks(sc, P["worn"], worn)
    blocks(sc, P["skid"], skid)
    blocks(sc, P["rleaf"], rl & ~worn & ~skid & ~band)
    sc.add_polys(sc.m("chevron"), chev)
    sc.z = 7
    blocks(sc, P["grass_s"], band & ~hard & ~wall)
    blocks(sc, P["hedge_s"], band & wall & ~piers)
    for yc, hw in cross:
        sc.add_rect(P["tar_s"], V, yc - hw, V + BAND, yc + hw)
        sc.add_rect(sc.m("line_s"), V, yc - hw, V + BAND, yc - hw + 2)
        sc.add_rect(sc.m("line_s"), V, yc + hw - 2, V + BAND, yc + hw)
    sc.z = 8
    pn = piers & ~np.roll(piers, 1, axis=0)
    blocks(sc, P["pier_n"], pn)
    blocks(sc, P["pier_s"], piers & ~pn)
