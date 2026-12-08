#!/usr/bin/env python3
"""airport_cones.py — RUNWAY 27: where the cones stand.

The course is a corridor of cones over open concrete (docs/fgt/
newtracks_spec.md D1/D2): a cone is ONE floor tile. `layout(cl, allowed, D)`
returns the cone cells:

  walls   along both corridor edges through every corner and LEAD texels of
          straight either side of it;
  apex    a SECOND row one lattice step behind the first round the inside
          of every corner's arc (phase 3a);
  pairs   on the straights between walls, one either side every ~PAIR_STEP
          texels: the corridor reads without a sea of pylons.

EVERY CONE STANDS ON ONE LATTICE: the cells whose column is odd and whose row
is even (16 texels apart both ways). A wall is the chain of lattice cells
nearest the corridor's edge (the centre line offset by the half width), so two
neighbours in a wall are always ONE TILE APART ALONG A ROW OR A COLUMN — the
only spacing, short of cones edge to edge, that a car cannot pass at any
heading or speed (art/fgt/tracks/cone_check.py proves it on the converted
floor: the knock test's three points span 10 texels, a gap is 8; cones corner
to corner, a knight's move apart or two tiles apart diagonally all leak at 5
to 8 texels a tick — tried). Where the edge runs diagonally the chain steps
along it in L's. The lattice also never meets a slab joint (theme_airport.py:
joints on even columns and odd rows), and the circuit's axis-aligned legs are
placed so that 64 texels either side of them is a lattice row or column
(track_defs.py), so on a straight the cones stand exactly on the corridor's
edge and nowhere more than 8 texels off it on a curve.

Pure numpy; no Blender. The theme (theme_airport.py) paints what this returns.
"""
from __future__ import annotations

import math

import numpy as np

CELLS = 512
LEAD = 120.0          # a wall runs this far along the straight before/after a corner
MERGE_GAP = 200.0     # two walls closer than this along the lap are one wall
PAIR_STEP = 112.0     # a pair of cones every ~this far on a straight
PARITY = (1, 0)       # the lattice: column % 2, row % 2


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


def nearest(x, y, ox=0.0, oy=0.0, parity=PARITY):
    """the lattice cell whose centre is nearest (x, y); ties go outward
    (ox, oy: the unit vector away from the centre line)."""
    x += 0.01 * ox
    y += 0.01 * oy
    cx = int(round((x - 4.0 - 8.0 * parity[0]) / 16.0)) * 2 + parity[0]
    cy = int(round((y - 4.0 - 8.0 * parity[1]) / 16.0)) * 2 + parity[1]
    return cx, cy


def trace_wall(cl, a, b, side, half, allowed, D):
    """the chain of lattice cells along one edge of the corridor from s = a
    to b. Returns (cells in order, holes): a hole is a lattice cell the chain
    needs and may not take, or a step no L joins."""
    cells, seen, holes = [], set(), []
    for s in np.arange(a, b + 0.5, 1.0):
        x, y, ox, oy = _edge_point(cl, float(s), side, half)
        c = nearest(x, y, ox, oy)
        if c in seen:
            continue
        seen.add(c)
        if not allowed[c[1], c[0]]:
            holes.append((c, c))
            continue
        cells.append(c)
    out = []
    for c in cells:
        if out:
            p = out[-1]
            d = (abs(p[0] - c[0]), abs(p[1] - c[1]))
            if d == (2, 2):                      # a diagonal step: an L through the
                cand = [k for k in ((p[0], c[1]), (c[0], p[1]))      # outer corner cell
                        if allowed[k[1], k[0]] and k not in seen]
                if cand:
                    k = max(cand, key=lambda k: (D[k[1], k[0]], k))
                    seen.add(k)
                    out.append(k)
                else:
                    holes.append((p, c))
            elif d not in ((2, 0), (0, 2)):
                holes.append((p, c))
        out.append(c)
    return out, holes


APEX_BACK = 16.0      # texels: the second row stands this far behind the first (one lattice step)
APEX_LEAD = 24.0      # ...and runs this far past each end of the arc


def apex_ranges(cl):
    """[(a, b, side)]: each corner's arc (APEX_LEAD either end) and its INSIDE
    (curvature is positive for a right turn: the inside is the right, +1)."""
    out = []
    for i, p in enumerate(cl.pieces):
        if p.kind == "A":
            a, b = cl.piece_range(i)
            j = cl.at_s((a + b) / 2.0)
            out.append((float(a - APEX_LEAD), float(b + APEX_LEAD), 1 if cl.k[j] > 0 else -1))
    return out


def layout(cl, allowed, D, half=None, lead=LEAD, pair_step=PAIR_STEP):
    """-> dict(walls=[cells], pairs=[cells], holes=[...], ranges=[(a, b)]).
    `allowed`: (512, 512) bool, the cells a cone may take (paved, nothing
    standing or painted hard on them); `D`: (512, 512) distance of each
    cell's centre from the centre line."""
    half = float(cl.hw[0]) if half is None else half
    allowed = allowed.copy()
    # a cell all of whose eight neighbours a cone might also take: paved all
    # round (the second row stands further out than the corridor's edge, and
    # near the edge of the concrete: a cone against the grass or a building
    # would have a neighbour the kernel's "near a cone" mark cannot be on)
    inner = allowed.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            inner &= np.roll(np.roll(allowed, dy, axis=0), dx, axis=1)
    ranges = wall_ranges(cl, lead)
    walls, holes = [], []
    for a, b in ranges:
        for side in (-1, 1):
            chain, h = trace_wall(cl, a, b, side, half, allowed, D)
            holes += h
            for c in chain:
                allowed[c[1], c[0]] = False
            walls += chain
    # (phase 3a) THE APEX IS TWO ROWS DEEP: a second chain one lattice step
    # behind the first round the inside of every corner's arc, so a line
    # through the apex meets two cones at the least — one row of cones you
    # can run over made the inside of every corner a toll of one cone, and a
    # clipped apex was quicker than a clean one (Tower Corner, the Threshold:
    # tests/test_fgt_newtracks.py). The straights' walls and pairs stay single.
    apex = []
    for a, b, side in apex_ranges(cl):
        chain, _h = trace_wall(cl, a, b, side, half + APEX_BACK, allowed & inner, D)   # (a hole in the second row is no hole in the course)
        for c in chain:
            allowed[c[1], c[0]] = False
        apex += chain
    walls += apex
    pairs = []
    for a, b in straight_ranges(cl, ranges):
        n = int(round((b - a) / pair_step)) - 1
        for i in range(1, n + 1):
            s = a + (b - a) * i / (n + 1)
            for side in (-1, 1):
                x, y, ox, oy = _edge_point(cl, s, side, half)
                c = nearest(x, y, ox, oy)
                if allowed[c[1], c[0]]:
                    allowed[c[1], c[0]] = False
                    pairs.append(c)
    return dict(walls=walls, pairs=pairs, holes=holes, ranges=ranges, apex=apex)
