#!/usr/bin/env python3
"""airport_cones.py — RUNWAY 27: where the cones stand.

The course is a corridor of cones over open concrete (docs/fgt/
newtracks_spec.md D1/D2): a cone is ONE floor tile, and a cone may only stand
on a cell that is exactly the plain slab tile (a knocked cone's cell is
rewritten to that one tile). `layout(cl, allowed, D)` returns the cone cells:

  walls   along both corridor edges through every corner and LEAD texels of
          straight either side of it. A wall is a chain of cells traced along
          the edge (the centre line offset by the half width), each sample
          snapped to the nearest ALLOWED cell; where a slab joint or a painted
          line bars a cell the chain steps over it (never more than one tile:
          a longer bar is a hole, returned for the theme to refuse). The chain
          is then thinned to the look of a line of cones — every other cell
          along a straight run of the tile grid, the elbow of a stair-step —
          keeping it uncrossable (art/fgt/tracks/cone_check.py proves it on
          the converted floor at 16 headings).
  pairs   on the straights between walls, one either side every ~PAIR_STEP
          texels: the corridor reads without a sea of pylons.

Pure numpy; no Blender. The theme (theme_airport.py) paints what this returns.
"""
from __future__ import annotations

import math

import numpy as np

CELLS = 512
LEAD = 120.0          # a wall runs this far along the straight before/after a corner
MERGE_GAP = 200.0     # two walls closer than this along the lap are one wall
PAIR_STEP = 112.0     # a pair of cones every ~this far on a straight


def wall_ranges(cl, lead=LEAD, merge=MERGE_GAP):
    """[(a, b)] distances from the start line (a may be negative, b may pass
    the lap length): each corner's arc and `lead` of straight either side,
    neighbours merged."""
    iv = []
    for i, p in enumerate(cl.pieces):
        if p.kind == "A":
            a, b = cl.piece_range(i)
            iv.append([a - lead, b + lead])
    iv.sort()
    out = []
    for a, b in iv:
        if out and a <= out[-1][1] + merge:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    L = cl.length
    if len(out) > 1 and out[-1][1] - L >= out[0][0] - merge:
        out[0][0] = out[-1][0] - L
        out[0][1] = max(out[0][1], out[-1][1] - L)
        out.pop()
    return [(float(a), float(b)) for a, b in out]


def straight_ranges(cl, walls):
    """the stretches of the lap between walls: [(a, b)]."""
    out = []
    n = len(walls)
    for k in range(n):
        a = walls[k][1]
        b = walls[(k + 1) % n][0] + (cl.length if k == n - 1 else 0.0)
        if b > a:
            out.append((a, b))
    return out


def _edge_point(cl, s, side, half):
    j = cl.at_s(s)
    c, sn = math.cos(cl.h[j]), math.sin(cl.h[j])
    return cl.x[j] + c * side * half, cl.y[j] + sn * side * half, c * side, sn * side


def _nearest(allowed, x, y, ox, oy, reach=2):
    """the allowed cell whose centre is nearest (x, y); ties go outward
    (ox, oy: the unit vector away from the centre line)."""
    cx, cy = int(x // 8), int(y // 8)
    best, bd = None, 1e9
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            tx, ty = cx + dx, cy + dy
            if not (0 <= tx < CELLS and 0 <= ty < CELLS) or not allowed[ty, tx]:
                continue
            px, py = tx * 8 + 4.0, ty * 8 + 4.0
            d = math.hypot(px - x, py - y) - 0.01 * ((px - x) * ox + (py - y) * oy)
            if d < bd - 1e-9:
                best, bd = (tx, ty), d
    return best, bd


def _tight(p, q):
    """two chain cells a car cannot pass between: touching (edge or corner),
    or one tile apart along a row or a column."""
    dx, dy = abs(p[0] - q[0]), abs(p[1] - q[1])
    return max(dx, dy) <= 1 or (dx, dy) in ((2, 0), (0, 2))


def trace_wall(cl, a, b, side, half, allowed, D):
    """the chain of cells along one edge of the corridor from s = a to b.
    Returns (cells in order, holes): a hole is a pair of consecutive chain
    cells more than one barred tile apart."""
    cells, seen = [], set()
    for s in np.arange(a, b + 0.5, 1.0):
        x, y, ox, oy = _edge_point(cl, float(s), side, half)
        c, d = _nearest(allowed, x, y, ox, oy)
        if c is None or d > 14.0 or c in seen:
            continue
        seen.add(c)
        cells.append(c)
    # connectors: where two consecutive cells are not tight, an L-step
    out, holes = [], []
    for c in cells:
        if out and not _tight(out[-1], c):
            p = out[-1]
            cand = [k for k in ((p[0], c[1]), (c[0], p[1]))
                    if allowed[k[1], k[0]] and k not in seen and _tight(p, k) and _tight(k, c)]
            if cand:
                k = max(cand, key=lambda k: (D[k[1], k[0]], k))
                seen.add(k)
                out.append(k)
            else:
                holes.append((p, c))
        out.append(c)
    return out, holes


def thin(chain):
    """drop the cells a line of cones does not need: the elbow of a
    stair-step (its two neighbours touch corner to corner), then every other
    cell inside a straight run along a row or a column."""
    c = list(chain)
    k = 1
    while k < len(c) - 1:
        p, q, n = c[k - 1], c[k], c[k + 1]
        if (abs(p[0] - n[0]) == 1 and abs(p[1] - n[1]) == 1
                and abs(p[0] - q[0]) + abs(p[1] - q[1]) == 1
                and abs(n[0] - q[0]) + abs(n[1] - q[1]) == 1):
            del c[k]
        else:
            k += 1
    keep = [True] * len(c)
    i = 0
    while i < len(c) - 1:
        d = (c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1])
        j = i
        if abs(d[0]) + abs(d[1]) == 1:
            while j + 1 < len(c) and (c[j + 1][0] - c[j][0], c[j + 1][1] - c[j][1]) == d:
                j += 1
        if j - i >= 2:                       # a run of j - i + 1 >= 3 cells
            for m in range(i + 1, j, 2):
                keep[m] = False
            if (j - i) % 2 == 1:             # even count: the last two stay together
                keep[j - 1] = True
        i = max(j, i + 1)
    return [q for q, kp in zip(c, keep) if kp]


def layout(cl, allowed, D, half=None, lead=LEAD, pair_step=PAIR_STEP, do_thin=True):
    """-> dict(walls=[cells], pairs=[cells], holes=[...], ranges=[(a, b)]).
    `allowed`: (512, 512) bool, the cells that are exactly the plain slab
    tile; `D`: (512, 512) distance of each cell's centre from the centre
    line."""
    half = float(cl.hw[0]) if half is None else half
    allowed = allowed.copy()
    ranges = wall_ranges(cl, lead)
    walls, holes = [], []
    for a, b in ranges:
        for side in (-1, 1):
            chain, h = trace_wall(cl, a, b, side, half, allowed, D)
            holes += h
            if do_thin:
                chain = thin(chain)
            for c in chain:
                allowed[c[1], c[0]] = False
            walls += chain
    pairs = []
    for a, b in straight_ranges(cl, ranges):
        n = int(round((b - a) / pair_step)) - 1
        for i in range(1, n + 1):
            s = a + (b - a) * i / (n + 1)
            for side in (-1, 1):
                x, y, ox, oy = _edge_point(cl, s, side, half)
                c, d = _nearest(allowed, x, y, ox, oy)
                if c is not None and d <= 14.0:
                    allowed[c[1], c[0]] = False
                    pairs.append(c)
    return dict(walls=walls, pairs=pairs, holes=holes, ranges=ranges)
