#!/usr/bin/env python3
"""theme_autumn.py — SUPERFORGE GT circuit 8, MAPLE KNOT: autumn flatlands.

C0: the ground, the road, its edges, a hedge on the barrier line, the start
chequer and the grid.
"""
from __future__ import annotations

import numpy as np

import scene_core as SC
from scene_core import ROAD, KERB, GRASS, WALL, START, draw_road

CELLS = SC.CELLS

MATS = [
    ("tarmac", "#40404c", ROAD), ("tarmac_speck", "#383844", ROAD),
    ("line", "#f0e8d0", ROAD),
    ("kerb_a", "#a84028", KERB), ("kerb_b", "#f0e0b0", KERB),
    ("start_w", "#f8f8f8", START), ("start_k", "#181820", START),
    ("chevron", "#f8c830", ROAD),
    ("board", "#f0e0b0", GRASS), ("board_bar", "#a84028", GRASS),
    ("grass", "#d09830", GRASS), ("grass_l", "#e0b040", GRASS), ("grass_d", "#b88028", GRASS),
    ("hedge", "#585c20", WALL), ("hedge_l", "#787828", WALL), ("hedge_d", "#383c18", WALL),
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
    L = {".": "tarmac", "o": "tarmac_speck", "a": "kerb_a", "b": "kerb_b",
         "W": "start_w", "K": "start_k", "g": "grass", "l": "grass_l", "d": "grass_d",
         "h": "hedge", "H": "hedge_l", "k": "hedge_d"}
    tar = sc.art("tarmac", L, """
        ........
        ...o....
        ........
        ......o.
        ........
        .o......
        ........
        ....o...""")
    start = sc.art("start", L, "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))
    kerb = sc.art("kerb", L, "\n".join(["aaaabbbb"] * 4 + ["bbbbaaaa"] * 4))
    grass = sc.art("grass", L, """
        gggggggg
        ggglgggg
        gggggggg
        ggggggdg
        gdgggggg
        gggggggg
        gggglggg
        gggggggg""")
    hedge = sc.art("hedge", L, """
        hhkhhHhh
        hkkkhhhH
        kkhkhhhh
        hkkhhHhk
        hhhHHhkk
        Hhhhhhkk
        hhkhhhhk
        hkkkhhhh""")
    sc.z = 0
    sc.add_rect(grass, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 2
    blocks(sc, hedge, F.barrier)
    sc.z = 5
    st = dict(tarmac=tar, kerb=kerb, start=start, line=sc.m("line"), grid=sc.m("line"),
              chevron=sc.m("chevron"), boards=(sc.m("board"), sc.m("board_bar")),
              kerb_rmax=260.0, chevron_rmax=140.0, q_plain=SC.Q_COARSE)
    draw_road(sc, cl, F, st)
