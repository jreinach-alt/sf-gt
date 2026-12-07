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
  * where water lies beyond it: yellow-and-black hazard blocks, 16 texels of
    each along the lap (KERB: it rumbles), about 4 texels wide — then WATER;
  * where the wall stands beyond it: a dark gutter (KERB) — then the parapet.
So every edge tile is road or kerb whichever way its majority falls, the
drivable width is the whole road everywhere, and the first whole tile past
the edge is WATER (surface 8: the car is fished out) or WALL. Nothing else
borders the road: there is no grass and no sand on this floor.
art/fgt/tracks/dam_check.py proves it on the CONVERTED floor.

THE WATER. Whole tiles of an 8 x 8 texture in deep blues, with sparse
highlight texels in two colours nothing else on the floor uses — the
materials `water_hi1` and `water_hi2` — so the engine can shimmer the whole
reservoir by cycling those two palette entries.
"""
from __future__ import annotations

import math

import numpy as np

import scene_core as SC
from scene_core import ROAD, KERB, WALL, START, WATER, dilate

CELLS = SC.CELLS

MATS = [
    # the road: concrete slabs
    ("conc", "#a0a8b0", ROAD), ("conc_l", "#a8b0b8", ROAD), ("conc_d", "#98a0a8", ROAD),
    ("line", "#e8f0f0", ROAD),
    ("start_w", "#f8f8f8", START), ("start_k", "#181820", START),
    # the edges
    ("haz_y", "#f0c020", KERB), ("haz_k", "#202028", KERB),
    ("gutter", "#687080", KERB), ("gutter_d", "#586070", KERB),
    # the reservoir
    ("water", "#184878", WATER), ("water_d", "#103c68", WATER),
    ("water_hi1", "#3878b0", WATER), ("water_hi2", "#285c98", WATER),
    # the parapet and the rock
    ("para", "#8890a0", WALL), ("para_l", "#c0c8d0", WALL), ("para_d", "#485060", WALL),
    ("rock", "#70747c", WALL), ("rock_l", "#8c9098", WALL), ("rock_d", "#54585c", WALL),
]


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


def lap_ranges(cl):
    """the stretches of the lap (centre-line distance from the start line)
    where the water is on BOTH sides: the spillway bridge on the start
    straight and the causeway across the north arm."""
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    L = cl.length
    bridge = (-260.0, 640.0)                             # y 1300 .. 2200 on the straight
    causeway = (arc[8][1] + 48.0, arc[11][0] - 8.0)      # Silo Corner's exit .. the gate kink
    return dict(bridge=bridge, causeway=causeway, arc=arc, L=L)


def between(F, cl, a, b):
    return ((F.s - a) % cl.length) < (b - a)


def paint_edges(sc, cl, F, road, wet_right, hazard, gutter):
    """the off-road part of every edge tile: `hazard` (two materials,
    alternating every 16 texels of lap) where the water is beyond, `gutter`
    where the wall is. Returns the tile masks (edge, shoulder, wet): the
    tiles the edge cuts, the whole tiles past an edge that runs along a tile
    side (painted too), and which of both have water beyond."""
    kw = (np.zeros(cl.n), np.zeros(cl.n))
    cuts, runs = SC.road_edges(cl, kw, SC.Q_COARSE, SC.Q_COARSE, 0.0)
    out = {0: [], 1: [], 2: []}                          # hazard a, hazard b, gutter
    edge = np.zeros((CELLS, CELLS), dtype=bool)
    shoulder = np.zeros_like(edge)
    wet = np.zeros_like(edge)

    def kind(tx, ty):
        tx, ty = tx % CELLS, ty % CELLS
        if F.right[ty, tx] and not wet_right[ty, tx]:
            return 2
        wet[ty, tx] = True
        return int(F.s[ty, tx] // 16) % 2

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
    return edge, shoulder & ~edge, wet


def theme(sc, cl, F, rng):
    for name, col, surf in MATS:
        sc.mat(name, col, surf)
    P = {}
    L = {".": "conc", "l": "conc_l", "d": "conc_d", "W": "start_w", "K": "start_k",
         "w": "water", "v": "water_d", "1": "water_hi1", "2": "water_hi2",
         "p": "para", "P": "para_l", "q": "para_d", "r": "rock", "R": "rock_l", "x": "rock_d"}
    P["conc"] = sc.art("conc", L, """
        ........
        .....l..
        ..d.....
        ........
        ......d.
        .l......
        ........
        ....l...""")
    P["start"] = sc.art("start", L, "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))
    P["water"] = sc.art("water", L, """
        wwwwwwww
        wvvvwwww
        wwwww11w
        wwwwwwww
        wwwwvvvw
        w22wwwww
        wwwwwwww
        vvwwwwwv""")
    P["para"] = sc.art("para", L, """
        qqqqqqqq
        qPPPPPPq
        qPppppPq
        qPppppPq
        qPppppPq
        qPppppPq
        qPPPPPPq
        qqqqqqqq""")
    P["rock"] = sc.art("rock", L, """
        rrrrrrrr
        rrRRrrrr
        rrrrrrxr
        rrrrrrrr
        rxxrrrrr
        rrrrrRRr
        rrrrrrrr
        rrrxrrrr""")

    lr = lap_ranges(cl)
    wet_right = between(F, cl, *lr["bridge"]) | between(F, cl, *lr["causeway"])

    # --- the road ---------------------------------------------------------------------
    sc.z = 0
    sc.add_rect(P["water"], 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 5
    style = dict(tarmac=P["conc"], line=sc.m("line"), kerb=sc.m("gutter"), start=P["start"],
                 grid=sc.m("line"), chevron=None, boards=None, kerb_rmax=0.0,
                 q_plain=SC.Q_COARSE)
    R = SC.draw_road(sc, cl, F, style)
    edge, shoulder, wet = paint_edges(sc, cl, F, R["road"], wet_right, (sc.m("haz_y"), sc.m("haz_k")),
                                      sc.m("gutter"))
    assert not (edge ^ R["edge"]).any(), "paint_edges and draw_road disagree on the edge tiles"
    track = R["road"] | edge | shoulder

    # --- the land: everything right of the road where the water is not -------------------
    land = F.right & ~wet_right & (F.edge < 420) & ~track & ~F.border
    ring = dilate(track, 1) & ~track & land
    sc.z = 1
    blocks(sc, P["rock"], land & ~ring)
    sc.z = 2
    blocks(sc, P["para"], ring)
