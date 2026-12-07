#!/usr/bin/env python3
"""theme_airport.py — SUPERFORGE GT circuit 6, RUNWAY 27: an airfield.

A cone course on open concrete (docs/fgt/newtracks_spec.md): there is no road
ribbon here. Everything paved is one slab texture a car can drive on; the
course is a corridor of knock-down cones laid over the airfield's own paint.

THE PLAIN TILE. A knocked cone's map cell is rewritten to ONE tile, so every
cone stands on a cell that is exactly that tile. It is the 8 x 8 slab texture
drawn in the materials `slab_plain*` and in nothing else: the only tile whose
64 texels are all `slab_plain*` materials (the joint tiles use `slab*`, the
same colours under other names). A cone tile is the cone on that same texture,
every texel a CONE-surface material (`cone_*`).
"""
from __future__ import annotations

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

CONE_ART = """
.kkkkk..
koooook.
koOOOoks
koOwOoks
koOOOoks
kooooo ks
.kkkkkss
..sssss.""".replace(" ", "")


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


def rect(mask, x0, y0, x1, y1, v=True):
    """set the tiles of the world rectangle [x0, x1) x [y0, y1) (texels, on
    the 8-grid)."""
    assert x0 % 8 == 0 and y0 % 8 == 0 and x1 % 8 == 0 and y1 % 8 == 0, (x0, y0, x1, y1)
    mask[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = v


def art_rows(text):
    return [r.strip() for r in text.strip().split("\n")]


def theme(sc, cl, F, rng):
    for name, col, surf in [
        # the plain slab tile and nothing else
        ("slab_plain", "#a8a8a0", ROAD), ("slab_plain_l", "#b0b0a8", ROAD),
        ("slab_plain_d", "#a0a098", ROAD),
        # the same concrete everywhere else
        ("slab", "#a8a8a0", ROAD), ("slab_l", "#b0b0a8", ROAD), ("slab_d", "#a0a098", ROAD),
        ("joint", "#888880", ROAD),
        ("paint_w", "#f8f8f8", ROAD),
        ("start_w", "#f8f8f8", START), ("start_k", "#181820", START),
        ("grass", "#789038", GRASS), ("grass_l", "#98a848", GRASS),
        ("grass_d", "#688030", GRASS),
        ("fence_k", "#30343c", WALL), ("fence_m", "#70747c", WALL),
        # the cone, on the plain slab: every texel is surface CONE
        ("cone_g", "#a8a8a0", CONE), ("cone_gl", "#b0b0a8", CONE), ("cone_gd", "#a0a098", CONE),
        ("cone_s", "#787870", CONE), ("cone_k", "#402010", CONE), ("cone_o", "#d85010", CONE),
        ("cone_O", "#f88020", CONE), ("cone_w", "#f8f8f8", CONE),
    ]:
        sc.mat(name, col, surf)

    # --- textures ---------------------------------------------------------------
    plain_rows = art_rows(PLAIN)
    plain = sc.art("slab_plain", {".": "slab_plain", "l": "slab_plain_l", "d": "slab_plain_d"},
                   PLAIN)
    # the slab field: 32 x 32, the plain tile nine times in sixteen, a joint
    # along the top row of every JOINT_Y-th tile row and the left column of
    # every JOINT_X-th tile column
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
    grass = sc.art("grass", {"g": "grass", "l": "grass_l", "d": "grass_d"}, """
        gggggggggggggggg
        gggglggggggggggg
        ggggggggggdggggg
        gggggggggggggggg
        gdgggggggggggglg
        gggggggggggggggg
        gggggggglggggggg
        gggggggggggggggg
        ggglgggggggggggg
        ggggggggggggdggg
        gggggggggggggggg
        ggggggdggggggggg
        gggggggggggggglg
        glgggggggggggggg
        gggggggggdgggggg
        gggggggggggggggg""")
    fence = sc.art("fence", {"k": "fence_k", "m": "fence_m"}, """
        kkkkkkkk
        kmkmkmkm
        mkmkmkmk
        kmkmkmkm
        mkmkmkmk
        kmkmkmkm
        mkmkmkmk
        kkkkkkkk""")
    start = sc.art("start", {"W": "start_w", "K": "start_k"},
                   "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))
    cone_rows = art_rows(CONE_ART)
    cone_leg = {"k": "cone_k", "o": "cone_o", "O": "cone_O", "w": "cone_w", "s": "cone_s"}
    gnd = {".": "cone_g", "l": "cone_gl", "d": "cone_gd"}
    cone = sc.pattern("cone", [[sc.m(cone_leg[c]) if c != "." else sc.m(gnd[plain_rows[y][x]])
                                for x, c in enumerate(row)] for y, row in enumerate(cone_rows)])

    # --- the plan, on the tile grid ---------------------------------------------
    ty, tx = np.mgrid[0:CELLS, 0:CELLS]
    paved = np.zeros((CELLS, CELLS), dtype=bool)
    rect(paved, 328, 408, 3768, 3688)                   # C0: all concrete inside the fence
    ring = np.zeros_like(paved)
    rect(ring, 320, 400, 3776, 3696)
    ring &= ~paved
    jointcell = ((tx % 4) == JOINT_X) | ((ty % 4) == JOINT_Y)
    dirty = np.zeros_like(paved)                        # cells with paint on them

    # the start line: a chequer across the corridor, whole tiles, and the grid
    fx, fy = float(np.sin(cl.h[0])), float(-np.cos(cl.h[0]))      # forward
    assert abs(abs(fx) + abs(fy) - 1.0) < 1e-9, "the start straight is axis-aligned"
    sx, sy = float(cl.x[0]), float(cl.y[0])
    half = float(cl.hw[0])
    chq = np.zeros_like(paved)
    span = int(half // 8) * 8 - 4                       # 60: inside the cone line
    if abs(fx) > 0.5:
        x0 = sx if fx > 0 else sx - 8
        rect(chq, int(round(x0)), int(sy - span), int(round(x0)) + 8, int(sy + span))
    else:
        y0 = sy if fy > 0 else sy - 8
        rect(chq, int(sx - span), int(round(y0)), int(sx + span), int(round(y0)) + 8)
    dirty |= chq
    gridpolys, under = [], np.zeros_like(paved)
    rx, ry = float(np.cos(cl.h[0])), float(np.sin(cl.h[0]))
    for (x, y, h) in cl.grid_slots():
        def w(lat, fwd):
            return (x + rx * lat + fx * fwd, y + ry * lat + fy * fwd)
        for a, b in (((-7, 9), (7, 11)), ((-7, 3), (-5, 9)), ((5, 3), (7, 9))):
            p, q = w(*a), w(*b)
            bx0, bx1 = sorted((p[0], q[0]))
            by0, by1 = sorted((p[1], q[1]))
            gridpolys.append(box(bx0, by0, bx1, by1))
            under[int(by0 // 8):int((by1 - 1e-6) // 8) + 1,
                  int(bx0 // 8):int((bx1 - 1e-6) // 8) + 1] = True
    dirty |= under

    # --- the cones ----------------------------------------------------------------
    allowed = paved & ~jointcell & ~dirty
    lay = AC.layout(cl, allowed, F.D)
    if lay["holes"]:
        raise ValueError(f"airport: the cone walls have holes at {lay['holes'][:6]}")
    cones = np.zeros_like(paved)
    for cx, cy in lay["walls"] + lay["pairs"]:
        assert allowed[cy, cx] and not cones[cy, cx]
        cones[cy, cx] = True
    print(f"airport: {len(lay['walls'])} wall cones + {len(lay['pairs'])} on the straights "
          f"= {int(cones.sum())}")

    # --- paint, bottom to top -------------------------------------------------------
    sc.z = 0
    sc.add_rect(grass, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 1
    blocks(sc, slab, paved)
    blocks(sc, fence, ring)
    sc.z = 2
    blocks(sc, plain, under)                            # no joint under a grid box
    sc.z = 3
    blocks(sc, start, chq)
    sc.add_polys(sc.m("paint_w"), gridpolys)
    sc.z = 6
    blocks(sc, cone, cones)
