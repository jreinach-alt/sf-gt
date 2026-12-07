#!/usr/bin/env python3
"""theme_oldtown.py — SUPERFORGE GT circuit 10, SEVEN ARCHES: an old town at golden hour.

Cobbles on the whole lap (docs/fgt/newtracks_spec.md D5: the low grip is the
layout's physics profile; every road tile here is plain ROAD). C0: the ground,
the cobbled road with its marble kerbstones, the wall right behind them, the
start chequer and the grid.
"""
from __future__ import annotations

import numpy as np

import scene_core as SC
from scene_core import ROAD, KERB, GRASS, WALL, START, dilate, draw_road

CELLS = SC.CELLS

MATS = [
    # the cobbles: grey and tan stones, a joint a little darker, a worn shine
    ("cob_a", "#a89880", ROAD), ("cob_b", "#989490", ROAD), ("cob_l", "#bcb098", ROAD),
    ("cob_j", "#7c7468", ROAD),
    # the kerbstones: pale marble, the road's edge
    ("marble", "#f0e8d0", ROAD), ("kerb_m", "#e4dcc0", KERB), ("kerb_j", "#b0a488", KERB),
    ("start_w", "#f8f8f8", START), ("start_k", "#181820", START),
    ("wall", "#c8a468", WALL), ("wall_l", "#e0c080", WALL), ("wall_d", "#5c4430", WALL),
    ("field", "#a89c58", GRASS), ("field_l", "#b8ac64", GRASS), ("field_d", "#98904c", GRASS),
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


def theme(sc, cl, F, rng):
    for name, col, surf in MATS:
        sc.mat(name, col, surf)
    L = {"a": "cob_a", "b": "cob_b", "l": "cob_l", "j": "cob_j", "m": "kerb_m", "J": "kerb_j",
         "W": "start_w", "K": "start_k", "w": "wall", "v": "wall_l", "d": "wall_d",
         "f": "field", "F": "field_l", "g": "field_d"}
    cobble = sc.art("cobble", L, """
        jjjjjjjj
        aaajbbbj
        alajbbbj
        aaajbbbj
        jjjjjjjj
        bjaaajbb
        bjaaajbl
        bjaaajbb""")
    kerb = sc.art("kerbstone", L, "\n".join(["mmmmmmmJ"] * 7 + ["JJJJJJJJ"]))
    start = sc.art("start", L, "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))
    wall = sc.art("wall", L, """
        dddddddd
        dvvvvvvd
        dvwwwwwd
        dvwwwwwd
        dvwwwwwd
        dvwwwwwd
        dvwwwwwd
        dddddddd""")
    field = sc.art("field", L, """
        ffffffff
        fffFffff
        ffffffff
        ffffffgf
        fgffffff
        ffffffff
        ffffFfff
        ffffffff""")
    sc.z = 0
    sc.add_rect(field, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 5
    st = dict(tarmac=cobble, line=sc.m("marble"), kerb=kerb, start=start, grid=sc.m("marble"),
              chevron=None, kerb_rmax=0.0, chevron_rmax=0.0, outside=kerb, dashes=None,
              boards=None)
    R = draw_road(sc, cl, F, st)
    track = R["road"] | R["edge"] | R["shoulder"]
    ring = dilate(track, 1) & ~track
    sc.z = 2
    blocks(sc, wall, ring)
