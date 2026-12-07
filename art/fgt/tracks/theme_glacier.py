#!/usr/bin/env python3
"""theme_glacier.py — SUPERFORGE GT circuit 7, ICE MIRROR: a frozen lake at twilight.

C0: the minimal floor — lake snow, the ploughed ice lane, its snow shoulders
(SAND), the snowbank (WALL), the pine shore in the wrap border, the start
chequer and the grid.
"""
from __future__ import annotations

import numpy as np

import scene_core as SC
from scene_core import ROAD, SAND, WALL, START, GRASS, dilate, draw_road

CELLS = SC.CELLS

MATS = [
    # the ploughed lane: glassy ice (ROAD)
    ("ice", "#4878b0", ROAD), ("ice_l", "#5888c0", ROAD), ("ice_d", "#4070a8", ROAD),
    ("frost", "#98c0e0", ROAD), ("paint_w", "#f8f8f8", ROAD), ("paint_r", "#d83030", ROAD),
    ("start_w", "#f8f8f8", START), ("start_k", "#181830", START),
    # the shoulder: churned snow thrown up by the plough (SAND)
    ("sh", "#e8f0f8", SAND), ("sh_d", "#c8d8f0", SAND),
    # the snowbank (WALL)
    ("bank", "#f8f8f8", WALL), ("bank_s", "#8898d0", WALL), ("bank_m", "#c0cce8", WALL),
    # the lake's snow cover (GRASS: slow, but nobody gets there)
    ("snow", "#b0c0e0", GRASS), ("snow_l", "#c0d0e8", GRASS), ("snow_d", "#a0b0d8", GRASS),
    # the pine shore (WALL)
    ("pine_d", "#183848", WALL), ("pine_m", "#285060", WALL), ("pine_s", "#d0d8f0", WALL),
]


def down2(m):
    return m.reshape(256, 2, 256, 2).mean(axis=(1, 3)) >= 0.5


def up2(m):
    return np.repeat(np.repeat(m, 2, axis=0), 2, axis=1)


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
    L = {".": "ice", "l": "ice_l", "d": "ice_d", "s": "sh", "S": "sh_d",
         "n": "snow", "N": "snow_l", "m": "snow_d", "b": "bank", "B": "bank_s", "c": "bank_m",
         "D": "pine_d", "M": "pine_m", "P": "pine_s", "W": "start_w", "K": "start_k"}
    ice = sc.art("ice", L, """
        ........
        ....l...
        ........
        .d......
        ........
        ......d.
        ..l.....
        ........""")
    sh = sc.art("sh", L, """
        ssssssss
        sssSssss
        ssssssss
        ssssssSs
        sSssssss
        ssssssss
        ssssSsss
        ssssssss""")
    snow = sc.art("snow", L, """
        nnnnnnnn
        nnNNnnnn
        nnnnnnnn
        nnnnnnmn
        nnnnnnnn
        mnnnnnnn
        nnnnNNnn
        nnnnnnnn""")
    bank = sc.art("bank", L, """
        bbbbbccb
        bbbbcBBc
        bbbbbcBB
        cbbbbbcc
        Bcbbbbbb
        BBcbbbbb
        cBBcbbbb
        bcccbbbb""")
    forest = sc.art("forest", L, """
        MMDMMPMM
        MDDDMMMP
        DDDDMMMM
        MDDMMPMD
        MMMPPMDD
        PMMMPMDD
        MMDMMMMD
        MDDDMMMM""")
    start = sc.art("start", L, "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))

    sc.z = 0
    sc.add_rect(snow, 0, 0, SC.WORLD, SC.WORLD)
    # the shoulder and the bank, on the 16-texel grid: octagonal lumps
    zone16 = down2(F.edge < 50.0)
    bank16 = dilate(zone16, 1) & ~zone16
    sc.z = 2
    blocks(sc, forest, F.border)
    sc.add_mask(bank, bank16, 16)
    sc.add_mask(sh, zone16, 16)
    sc.z = 5
    st = dict(tarmac=ice, kerb=sh, start=start, line=sc.m("frost"), grid=sc.m("paint_w"),
              chevron=None, boards=None, outside=sh, kerb_rmax=0.0, chevron_rmax=0.0)
    draw_road(sc, cl, F, st)
