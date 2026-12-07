#!/usr/bin/env python3
"""theme_glacier.py — SUPERFORGE GT circuit 7, ICE MIRROR: a frozen lake at twilight.

A lane ploughed on lake ice (docs/fgt/newtracks_spec.md, D5): the whole lane
is ROAD painted as ice; outside it a shoulder of churned snow (SAND, the
engine's slow run-off) and then the snowbank (WALL). The lake around it is
wind-packed snow under a twilight sky, pines on the shore and the islands,
and the warm things people brought: huts, fires, lit windows.

WHAT THE DRIVER READS. The ice pays steering out late, so every corner is
signed before it, in one language painted on the ice in red and white:

  * white bars across the lane count down to a corner that ends a straight
    (2, then 1; the Hook, the lap's one heavy stop, counts 3 - 2 - 1);
  * THE BAR, striped red and white across the whole lane: you should already
    be turning here;
  * nested red-and-white chevrons through the arc, on its outside, pointing
    the way round;
  * a red-and-white block against the inside edge at the apex — through the
    Slalom these alternate left, right, left: the gates.

The lane's edge is the strongest value step in the frame: deep blue ice
against the shoulder's white.

THE TILE BUDGET (256, aim 200). The lane's edge is the only free curve
(scene_core's lattice, 3 points a tile side: an ice-and-snow edge forgives a
coarser cut than a kerb). Everything else is
  * a whole 8 x 8 tile (ice reflections and cracks, drift, flags, huts);
  * a 16 x 16 object on the 16-texel grid (a pine, a rock, the fire);
  * a flat polygon with its corners on the 8-grid and its edges along it or
    at 45 degrees, on UNIFORM ground (all the paint: the base ice is flat,
    and its reflections keep off the paint);
  * a mask on the 16-texel grid with 45-degree corners (shoulder, bank).
"""
from __future__ import annotations

import math

import numpy as np

import scene_core as SC
from scene_core import dilate, erode, noise, draw_road
import glacier_art as A

CELLS = SC.CELLS
C16 = CELLS // 2


def down2(m):
    return m.reshape(C16, 2, C16, 2).mean(axis=(1, 3)) >= 0.5


def up2(m):
    return np.repeat(np.repeat(m, 2, axis=0), 2, axis=1)


def shift(mask, dx, dy):
    return np.roll(np.roll(mask, dy, axis=0), dx, axis=1)


def dilate4(m):
    return m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)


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


def open_chain(ex, ey, q):
    """scene_core.snapped_chain for an OPEN polyline: its crossings of the
    tile grid's lines, each moved along its line to a lattice of q texels."""
    out = []
    for i in range(len(ex) - 1):
        x0, y0, x1, y1 = ex[i], ey[i], ex[i + 1], ey[i + 1]
        cr = []
        fa, fb = math.floor(x0 / 8.0), math.floor(x1 / 8.0)
        if fa != fb:
            for k in range(min(fa, fb) + 1, max(fa, fb) + 1):
                t = (8.0 * k - x0) / (x1 - x0)
                cr.append((t, 8.0 * k, math.floor((y0 + t * (y1 - y0)) / q + 0.5003) * q))
        fa, fb = math.floor(y0 / 8.0), math.floor(y1 / 8.0)
        if fa != fb:
            for k in range(min(fa, fb) + 1, max(fa, fb) + 1):
                t = (8.0 * k - y0) / (y1 - y0)
                cr.append((t, math.floor((x0 + t * (x1 - x0)) / q + 0.5003) * q, 8.0 * k))
        for _t, x, y in sorted(cr):
            if not out or out[-1] != (x, y):
                out.append((x, y))
    return out


def chamfer_tiles(m16):
    """the 8 x 8 tiles that sc.add_mask(.., m16, 16) cuts on a diagonal: at
    every corner of the mask, the quarter of a 16-cell that faces the corner."""
    a = m16
    b = np.roll(m16, -1, axis=1)
    c = np.roll(np.roll(m16, -1, axis=0), -1, axis=1)
    d = np.roll(m16, -1, axis=0)
    n = a.astype(int) + b + c + d
    out = np.zeros((CELLS, CELLS), dtype=bool)
    ys, xs = np.nonzero((n == 1) | (n == 3) | ((n == 2) & (a == c)))
    for j, i in zip(ys, xs):
        odd = (a[j, i], b[j, i], c[j, i], d[j, i])
        k = n[j, i]
        for q, (ty, tx) in enumerate(((2 * j + 1, 2 * i + 1), (2 * j + 1, 2 * i + 2),
                                      (2 * j + 2, 2 * i + 2), (2 * j + 2, 2 * i + 1))):
            # one corner set: its tile; three set: the unset one's; a saddle: b's and d's
            if (k == 1 and odd[q]) or (k == 3 and not odd[q]) or (k == 2 and q in (1, 3)):
                out[ty % CELLS, tx % CELLS] = True
    return out


class Ink:
    """flat polygons on the 8-grid over uniform ground, by layer and material."""

    def __init__(self):
        self.layers = {}

    @staticmethod
    def cover(pts):
        """the tiles a polygon covers any texel of."""
        p = np.asarray(pts, dtype=np.float64)
        assert np.all(p % 8 == 0), pts
        x0, y0 = np.floor(p.min(axis=0) / 8).astype(int)
        x1, y1 = np.ceil(p.max(axis=0) / 8).astype(int)
        gx, gy = np.meshgrid(np.arange(x0 * 8, x1 * 8) + 0.5, np.arange(y0 * 8, y1 * 8) + 0.5)
        inside = np.zeros(gx.shape, dtype=bool)
        for a in range(len(p)):
            (xa, ya), (xb, yb) = p[a], p[(a + 1) % len(p)]
            if ya != yb:
                inside ^= ((ya > gy) != (yb > gy)) & (gx < (xb - xa) * (gy - ya) / (yb - ya) + xa)
        t = inside.reshape(y1 - y0, 8, x1 - x0, 8).any(axis=(1, 3))
        ys, xs = np.nonzero(t)
        return [(int(y + y0), int(x + x0)) for y, x in zip(ys, xs)]

    def add(self, z, mat, pts):
        self.layers.setdefault((z, mat), []).append(np.asarray(pts, dtype=np.float32))

    def flush(self, sc, zbase):
        for (z, mat) in sorted(self.layers):
            sc.z = zbase + z * 0.1
            sc.add_polys(sc.m(mat), self.layers[(z, mat)])


def theme(sc, cl, F, rng):
    for name, col, surf in A.MATS:
        sc.mat(name, col, surf)
    P = {}

    def tex(name, text):
        P[name] = sc.art(name, A.LEGEND, text)
        return P[name]

    ice, sh, snow = tex("ice", A.ICE), tex("sh", A.SH), tex("snow", A.SNOW)
    tex("start", "\n".join(["WWWWKKKK"] * 4 + ["KKKKWWWW"] * 4))
    for k, t in enumerate(A.STREAK_V):
        tex(f"sv{k}", t)
    for k, t in enumerate(A.STREAK_H):
        tex(f"shz{k}", t)
    for k, t in enumerate(A.ROSE_H):
        tex(f"rose{k}", t)
    tex("thin_v", A.THIN_V), tex("thin_h", A.THIN_H)
    for k, t in A.CRACK.items():
        tex("crack_" + k, t)
    for k, t in enumerate(A.SCRATCH):
        tex(f"scr{k}", t)
    for k, t in enumerate(A.SH_CLOD):
        tex(f"clod{k}", t)
    tex("bank", A.BANK)
    tex("flag_r", A.FLAG["r"]), tex("flag_y", A.FLAG["y"]), tex("pole", A.POLE)
    tex("bale", A.BALE), tex("tyres", A.TYRES), tex("pylon", A.PYLON)
    for k, t in enumerate(A.DRIFT):
        tex(f"drift{k}", t)
    for k, t in enumerate(A.WISP):
        tex(f"wisp{k}", t)
    tex("hole", A.HOLE), tex("sled", A.SLED), tex("slate", A.ROOF_SLATE)
    tex("windows", A.WINDOWS), tex("cabin_win", A.CABIN_WIN), tex("plank", A.PLANK)
    tex("truss", A.TRUSS), tex("truss_s", A.TRUSS.replace("t", "<").replace("T", ">"))
    tex("fire", A.FIRE), tex("rock", A.ROCK), tex("boat", A.BOAT)
    tex("forest", A.FOREST), tex("pine", A.PINE)
    for name in ("hut_o", "hut_O", "hut_r", "hut_R", "hut_y", "hut_Y", "glow_a", "glow_b",
                 "shadow", "board"):
        P["flat_" + name] = sc.m(name)

    ty, tx = np.mgrid[0:CELLS, 0:CELLS]
    y16, x16 = np.mgrid[0:C16, 0:C16]
    gx16, gy16 = x16 * 16.0 + 8.0, y16 * 16.0 + 8.0
    Z = lambda: np.zeros((CELLS, CELLS), dtype=bool)                   # noqa: E731
    lay = {}                                     # texture name -> tiles (the lake and its things)

    def put(name, mask):
        lay[name] = lay.get(name, Z()) | mask

    def R(x0, y0, x1, y1):
        """the tiles of the world rectangle [x0, x1) x [y0, y1)."""
        assert x0 % 8 == 0 and y0 % 8 == 0 and x1 % 8 == 0 and y1 % 8 == 0, (x0, y0, x1, y1)
        m = Z()
        m[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = True
        return m

    # === the lane ====================================================================
    sc.z = 5
    rd = draw_road(sc, cl, F, dict(
        tarmac=ice, kerb=sh, start=P["start"], line=sc.m("frost"), grid=sc.m("paint_w"),
        chevron=None, boards=None, outside=sh, kerb_rmax=0.0, chevron_rmax=0.0, q_plain=4.0))
    road, edge = rd["road"], rd["edge"]
    # whole lane tiles with lane all round them: the outermost row carries the
    # edge's frost line on the straights, so nothing but the bars is laid on it
    inner = road & ~dilate(~road, 1)
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    sign = {p.vertex: p.sign for p in cl.pieces if p.kind == "A"}
    mid = lambda v: (arc[v][0] + arc[v][1]) / 2                         # noqa: E731

    # --- frames --------------------------------------------------------------------
    def aframe(s):
        """an axis-aligned leg at distance s: the centre tile and unit vectors."""
        j = cl.at_s(s)
        c, sn = math.cos(cl.h[j]), math.sin(cl.h[j])
        assert min(abs(c), abs(sn)) < 1e-6, f"the leg at s={s:.0f} is not axis-aligned"
        return (int(cl.x[j] // 8), int(cl.y[j] // 8), (int(round(c)), int(round(sn))),
                (int(round(sn)), -int(round(c))))

    def sframe(s, on_line=False):
        """the road frame at s snapped to the 8-grid and to 45 degrees: origin
        (a grid vertex), right, forward — integer vectors, (+-1, +-1) on a
        diagonal. on_line: slide along a 45-degree leg to the vertex the
        centre line passes through."""
        j = cl.at_s(s)
        if on_line:
            j = min(range(j - 8, j + 9), key=lambda q: abs(cl.x[q % cl.n] / 8 - round(cl.x[q % cl.n] / 8))
                    + abs(cl.y[q % cl.n] / 8 - round(cl.y[q % cl.n] / 8))) % cl.n
        h = round(cl.h[j] / (math.pi / 4)) * (math.pi / 4)
        o = (int(round(cl.x[j] / 8.0)) * 8, int(round(cl.y[j] / 8.0)) * 8)
        r = (int(round(math.cos(h))), int(round(math.sin(h))))
        f = (int(round(math.sin(h))), -int(round(math.cos(h))))
        return o, r, f

    def world(fr, u, v):
        o, r, f = fr
        return (o[0] + 8 * (r[0] * u + f[0] * v), o[1] + 8 * (r[1] * u + f[1] * v))

    paint = {"paint_r": Z(), "paint_w": Z()}     # whole tiles of paint
    ink = Ink()                                  # polygons of paint
    taken = Z()                                  # lane tiles that carry paint

    def place(polys, z=0, own=None):
        """polys: [(material, points)] — laid only if every tile they touch is
        a whole lane tile nothing else has painted (`own`: the tiles of the
        same figure, which its next piece may share)."""
        tiles = set()
        for _m, pts in polys:
            tiles.update(Ink.cover(pts))
        if any(not road[t] or (taken[t] and (own is None or t not in own)) for t in tiles):
            return False
        if own is not None:
            own.update(tiles)
        for t in tiles:
            taken[t] = True
        for m, pts in polys:
            ink.add(z, m, pts)
        return True

    def cell(fr, u, v, w=1, d=1):
        return [world(fr, u, v), world(fr, u + w, v), world(fr, u + w, v + d), world(fr, u, v + d)]

    # --- the paint ---------------------------------------------------------------------
    def bar(s, white=False, depth=2):
        """across the whole lane on an axis-aligned leg: 11 tiles, striped red
        and white (red at both edges), or white."""
        cx, cy, r, f = aframe(s)
        for b in range(depth):
            for a in range(-5, 6):
                x, y = cx + r[0] * a + f[0] * b, cy + r[1] * a + f[1] * b
                assert road[y, x] and not taken[y, x], (s, a, b)
                paint["paint_w" if (white or a % 2 == 0) else "paint_r"][y, x] = True
                taken[y, x] = True

    def dbar(s):
        """THE BAR on a 45-degree leg: six diamonds a side... six across, two deep."""
        fr = sframe(s, on_line=True)
        assert abs(fr[1][0]) + abs(fr[1][1]) == 2, "a diagonal leg"
        ok = place([("paint_w" if a % 2 else "paint_r", cell(fr, a, b))
                    for a in range(-3, 3) for b in range(2)])
        assert ok, f"the diagonal bar at s={s:.0f} does not fit"

    def countdown(v, marks, bar_at):
        """white bars before corner v's arc: marks = [(bars, distance before
        the arc of the group's first bar)], and THE BAR."""
        a0 = arc[v][0]
        for n, back in marks:
            for k in range(n):
                bar(a0 - back + 32 * k, white=True)
        bar(a0 - bar_at)

    def chevron(s, sg, lat=0):
        """a red chevron and a white one nested ahead of it, pointing to the
        inside (sg: +1 right). Returns whether it fitted."""
        fr = sframe(s)
        diag = abs(fr[1][0]) + abs(fr[1][1]) == 2
        w, n = (1, 3) if diag else (2, 4)        # stroke, half length (cells)
        for off in (lat, lat + sg, lat - sg, lat + 2 * sg):
            polys = []
            for k, m in ((0, "paint_r"), (w, "paint_w")):
                u0 = off - sg * n
                polys.append((m, [world(fr, u0, k), world(fr, u0 + sg * w, k),
                                  world(fr, u0 + sg * (w + n), k + n), world(fr, u0 + sg * n, k + n)]))
                polys.append((m, [world(fr, u0 + sg * n, k + n), world(fr, u0 + sg * (w + n), k + n),
                                  world(fr, u0 + sg * w, k + 2 * n), world(fr, u0, k + 2 * n)]))
            if place(polys):
                return True
        return False

    def apex(s, sg, length=6, thick=2):
        """a red-and-white block against the inside edge."""
        fr = sframe(s)
        n, own = 0, set()
        for b in range(length):                  # row by row, as near the edge as whole lane tiles allow
            for k in (4, 3, 2, 1):
                if place([("paint_r" if (b + i) % 2 == 0 else "paint_w",
                           cell(fr, (k - i) if sg > 0 else -(k - i) - 1, b - length // 2))
                          for i in range(thick)], own=own):
                    n += 1
                    break
        return n >= length - 1

    def trap(s):
        """a timing line across the lane on an axis-aligned leg: white, a red
        tile at each end. Something passes under the car on the long straights."""
        cx, cy, r, f = aframe(s)
        for a in range(-5, 6):
            x, y = cx + r[0] * a, cy + r[1] * a
            assert road[y, x] and not taken[y, x], (s, a)
            paint["paint_r" if abs(a) == 5 else "paint_w"][y, x] = True
            taken[y, x] = True

    # the start: a two-tile chequer, the gantry's truss and its shadow, the pylons
    sfr = aframe(0.0)
    start_m, truss_m, truss_s, shade_m, pylon_m, reserved = Z(), Z(), Z(), Z(), Z(), Z()
    for a in range(-11, 12):
        for b in range(-19, 8):
            x, y = sfr[0] + sfr[2][0] * a + sfr[3][0] * b, sfr[1] + sfr[2][1] * a + sfr[3][1] * b
            if abs(a) <= 5:
                reserved[y, x] = True
                if b in (0, 1):
                    start_m[y, x] = True
                if b == 4:
                    truss_m[y, x] = True
                if b == 5:
                    shade_m[y, x] = True
            elif abs(a) <= 9 and b == 4:
                truss_s[y, x] = True             # the truss over the shoulder: still run-off
            elif abs(a) in (10, 11) and b in (4, 5):
                pylon_m[y, x] = True             # the pylons stand at the foot of the bank
    taken |= reserved

    # the corners, in lap order
    countdown(1, [(2, 350.0), (1, 240.0)], 130.0)            # Glacier Bend
    countdown(2, [(2, 320.0), (1, 220.0)], 110.0)            # the Carousel
    countdown(9, [(3, 362.0), (2, 232.0), (1, 134.0)], 60.0)  # the Hook: three, two, one
    countdown(0, [(2, 300.0), (1, 200.0)], 100.0)            # Jetty Corner
    bar(arc[4][0] - 48.0)                                    # the Slalom: a bar on every link
    dbar((arc[4][1] + arc[5][0]) / 2 - 8)
    bar((arc[5][1] + arc[6][0]) / 2 - 8)
    dbar((arc[6][1] + arc[7][0]) / 2 - 8)
    bar((arc[7][1] + arc[8][0]) / 2 - 8)                     # ...and into the Long Left
    for v in (4, 5, 6, 7):                                   # the gates
        assert apex(mid(v), sign[v]), f"slalom gate {v}"
    n_chev = 0
    for v, at in ((1, (0.06, 0.26)), (2, (0.10, 0.40, 0.70)), (3, (0.05, 0.35, 0.65)),
                  (8, (0.10,)), (9, (0.15,)), (10, (0.10,)), (0, (0.08,))):
        a0, a1 = arc[v]
        for t in at:
            n_chev += chevron(a0 + t * (a1 - a0), sign[v])
    n_apex = 0
    for v, t in ((1, 0.5), (2, 1.0), (8, 0.5), (9, 0.92), (0, 0.5)):
        n_apex += apex(arc[v][0] + t * (arc[v][1] - arc[v][0]), sign[v], length=8)
    for s_ in (300.0, arc[1][1] + 330.0, arc[10][1] + 300.0):                # a timing line on each long straight
        trap(s_)
    print(f"glacier: {n_chev} chevrons, {n_apex} + 4 apex blocks")

    # --- slide marks: where a good driver's tyres have scratched the ice ---------------------
    # A free curve, so it is snapped to the tile lattice as the lane's edge is
    # (3 points a tile side): inside a tile a mark is one straight cut with a
    # 2-texel line on its right — a tile is a function of its cut, so any
    # number of marks share one small set of tiles. One cut a tile; a mark is
    # broken where paint lies or another mark already runs.
    slide_cut = {}

    def slide(keys, s_step=1.0):
        """keys: [(s, texels right of the centre line)], smooth between them."""
        ss = np.arange(keys[0][0], keys[-1][0], s_step)
        ks, kl = np.array([k[0] for k in keys]), np.array([k[1] for k in keys])
        i = np.clip(np.searchsorted(ks, ss, side="right") - 1, 0, len(ks) - 2)
        t = (ss - ks[i]) / (ks[i + 1] - ks[i])
        t = t * t * (3 - 2 * t)
        lat = kl[i] + (kl[i + 1] - kl[i]) * t
        jj = np.array([cl.at_s(s) for s in ss])
        ex = cl.x[jj] + np.cos(cl.h[jj]) * lat
        ey = cl.y[jj] + np.sin(cl.h[jj]) * lat
        ch = open_chain(ex, ey, 4.0)
        for (x0, y0), (x1, y1) in zip(ch[:-1], ch[1:]):
            ln = math.hypot(x1 - x0, y1 - y0)
            if ln < 1e-9:
                continue
            nx, ny = -(y1 - y0) / ln, (x1 - x0) / ln                 # right of travel
            along = (x0 == x1 and x0 % 8 == 0) or (y0 == y1 and y0 % 8 == 0)
            if along and ln < 8.0 - 1e-9:
                continue
            mx, my = (x0 + x1) / 2 + (nx if along else 0.0), (y0 + y1) / 2 + (ny if along else 0.0)
            t = (int(my // 8), int(mx // 8))
            if inner[t] and not taken[t] and t not in slide_cut:
                slide_cut[t] = ((x0, y0), (nx, ny))

    def corner_line(v0, v1, lead, apex_t, hold_t=None, out=22.0, inn=24.0, exit_out=None, shift=0.0):
        a0, a1 = arc[v0][0], arc[v1][1]
        sg, ln = sign[v0], arc[v1][1] - arc[v0][0]
        keys = [(a0 - lead, -sg * out), (a0 + apex_t * ln, sg * inn)]
        if hold_t is not None:
            keys.append((a0 + hold_t * ln, sg * inn))
        keys.append((a1 + 0.8 * lead, -sg * (out if exit_out is None else exit_out)))
        slide([(s + shift, l) for s, l in keys])

    for k, (amp, sh_) in enumerate(((1.0, 0.0), (0.55, 34.0))):
        o, i = 22.0 * amp, 24.0 * amp
        corner_line(1, 1, 130.0, 0.50, out=o, inn=i, shift=sh_)                  # Glacier Bend
        corner_line(2, 3, 110.0, 0.22, 0.78, out=o, inn=i, exit_out=4.0, shift=sh_)   # the Carousel
        slide([(s + sh_, l * amp) for s, l in (                                      # the Slalom, the Long Left
            (arc[4][0] - 30.0, 8.0), (mid(4), -24.0), (mid(5), 24.0), (mid(6), -24.0),
            (mid(7), -20.0), (arc[8][0], -8.0), (arc[8][0] + 0.55 * (arc[8][1] - arc[8][0]), -24.0),
            (arc[8][1] + 90.0, 22.0))])
        corner_line(9, 10, 60.0, 0.55, 0.72, out=o, inn=i, shift=sh_)             # the Hook
        corner_line(0, 0, 100.0, 0.50, out=o, inn=i, shift=sh_)                  # Jetty Corner
    slide_m = Z()
    slide_polys = []
    for t, ((x0, y0), (nx, ny)) in slide_cut.items():
        sq = [(t[1] * 8.0, t[0] * 8.0), (t[1] * 8.0 + 8, t[0] * 8.0), (t[1] * 8.0 + 8, t[0] * 8.0 + 8),
              (t[1] * 8.0, t[0] * 8.0 + 8)]
        band = SC.clip_half(SC.clip_half(sq, x0, y0, nx, ny), x0 + 2 * nx, y0 + 2 * ny, -nx, -ny)
        if len(band) >= 3:
            slide_polys.append(band)
            slide_m[t] = True
    print(f"glacier: slide marks on {int(slide_m.sum())} tiles")

    # === the shoulder and the snowbank =================================================
    zone16 = down2(F.edge < 50.0)
    bank16 = dilate(zone16, 1) & ~zone16
    zone8, bank8 = up2(zone16), up2(bank16)
    cut8 = chamfer_tiles(zone16) | chamfer_tiles(zone16 | bank16)
    bank_full = bank8 & ~cut8
    bank_in = bank_full & dilate4(zone8)         # the bank's row that faces the lane
    # twilight: the bank's long shadow, one 16-texel cell to the south-east —
    # over the shoulder where the bank stands north or west of the lane (still
    # run-off: its paint is SAND), over the lake's snow elsewhere
    shade16 = shift(bank16, 1, 1) & ~bank16
    shade16 &= dilate4(shade16 & ~(shade16 & ~(shift(shade16, 1, 0) | shift(shade16, -1, 0)
                                               | shift(shade16, 0, 1) | shift(shade16, 0, -1))))
    lane = dilate(road | edge, 1)

    # flags on the bank down both sides of the start straight
    on_start = ((F.s < cl.start_straight - cl.start_at - 40) | (F.s > cl.length - cl.start_at + 40))
    put("flag_r", bank_in & on_start & (tx % 8 == 2))
    put("flag_y", bank_in & on_start & (tx % 8 == 6))
    # ...and all the way round the INSIDE of the Carousel: the island the car orbits is flagged
    on_car = ((F.s - arc[2][0]) % cl.length) < (arc[3][1] - arc[2][0])
    isle_bank = bank_in & on_car & ((F.lat * sign[2]) > 0)
    put("flag_r", isle_bank & ((tx + 2 * ty) % 6 == 0))
    put("flag_y", isle_bank & ((tx + 2 * ty) % 6 == 3))
    # red boards on the outside bank of every arc, every other tile: a dashed
    # line at the top of the frame that bends the way the lane does
    board = Z()
    for v, (a0, a1) in arc.items():
        on = ((F.s - (a0 - 16.0)) % cl.length) < (a1 - a0 + 32.0)
        board |= bank_in & on & ((F.lat * sign[v]) < 0)

    def ahead(v, reach=420.0):
        """where the straight into corner v, carried on, meets the foot of the
        bank: the tile, and the unit vector of travel."""
        j = cl.at_s(arc[v][0] - 2.0)
        fx, fy = math.sin(cl.h[j]), -math.cos(cl.h[j])
        for d in np.arange(40.0, reach, 4.0):
            x, y = cl.x[j] + fx * d, cl.y[j] + fy * d
            if bank8[int(y) // 8, int(x) // 8]:
                return x - fx * 8, y - fy * 8, fx, fy
        raise ValueError(f"corner {v}: no bank dead ahead")

    def beyond(v, w, h, grid=8, gap=0.0):
        """dead ahead of corner v's straight, the first place past the bank
        where a w x h-texel box (centred on the line) stands on open lake:
        its top-left corner on `grid`, and the direction of travel."""
        x, y, fx, fy = ahead(v)
        for d in np.arange(16.0 + gap, 400.0, 8.0):
            cx, cy = x + fx * d, y + fy * d
            x0, y0 = int(cx - w / 2 + grid / 2) // grid * grid, int(cy - h / 2 + grid / 2) // grid * grid
            if not (R(x0 - 8, y0 - 8, x0 + w + 8, y0 + h + 8) & (occ | ~lake)).any():
                return x0, y0, fx, fy
        raise ValueError(f"corner {v}: no room dead ahead")

    # a wall of hay bales and tyres at the foot of the bank, dead ahead of every straight
    for v, n in ((1, 44.0), (2, 44.0), (9, 52.0), (0, 44.0), (4, 30.0), (8, 36.0), (6, 30.0)):
        x, y, fx, fy = ahead(v)
        near = bank_in & (np.hypot(tx * 8 + 4 - x, ty * 8 + 4 - y) < n)
        cells_ = sorted((float(cx * -fy + cy * fx), int(cy), int(cx)) for cy, cx in np.argwhere(near))
        for k, (_key, cy, cx) in enumerate(cells_):
            put("bale" if (k // 2) % 2 == 0 else "tyres", R(cx * 8, cy * 8, cx * 8 + 8, cy * 8 + 8))
        board &= ~near

    put("flat_board", board & ((tx + ty) % 2 == 0) & ~lay["flag_r"] & ~lay["flag_y"])

    # === the lake ========================================================================
    lake = ~(zone8 | bank8)                      # tiles of open lake
    occ = dilate(zone8 | bank8, 1)               # what the lake's scenery keeps off
    e16 = np.minimum(np.minimum(gx16, SC.WORLD - gx16), np.minimum(gy16, SC.WORLD - gy16))
    n_shore = noise(rng, cells=C16, period=6, octaves=3)
    n_far = noise(rng, cells=C16, period=5, octaves=2)
    course16 = dilate(zone16 | bank16, 2)

    # --- the shore: the lake is a rounded basin in the pines, its north-west
    # shore close behind the start straight and Jetty Corner, coves and
    # headlands all round -----------------------------------------------------------------
    q4 = ((gx16 - 2000.0) / 1500.0) ** 4 + ((gy16 - 1950.0) / 1350.0) ** 4
    wood16 = (e16 < 224) | (q4 > 1.0 + 0.55 * (n_shore - 0.5))
    wood16 |= np.hypot(gx16 - 3560.0, gy16 - 1480.0) < 250 + 140 * (n_far - 0.5)    # the east headland
    wood16 |= np.hypot(gx16 - 2080.0, gy16 - 3420.0) < 260 + 140 * (n_far - 0.5)    # the south point
    wood16 = SC.smooth_mask(wood16 & ~course16, 1)

    # --- the islands -------------------------------------------------------------------------
    def blob(cx, cy, r, wob=0.0):
        return np.hypot(gx16 - cx, gy16 - cy) < r + wob * (n_far - 0.5)

    p2 = next(p for p in cl.pieces if p.kind == "A" and p.vertex == 2)
    CX, CY = p2.cx, p2.cy                        # the Carousel's centre
    rr = np.hypot(gx16 - CX, gy16 - CY)
    # the Carousel's island: pines to within a tile or two of the bank all the
    # way round, a glade in the middle, and a clearing on its south shore —
    # half way round the corner — for the cabin and its fire
    GX, GY = CX - 24.0, CY + 190.0
    isle16 = (rr < 300) & (rr > 64) & ~dilate(zone16 | bank16, 1)
    isle16 &= ~(np.hypot(gx16 - GX, (gy16 - GY) * 1.3) < 112)
    more16 = blob(2264, 2024, 44)                # dead ahead into the Slalom
    more16 |= blob(2016, 1480, 46)               # dead ahead out of its second bend
    more16 |= blob(1836, 1856, 34)               # outside its right-hander
    more16 |= blob(2560, 1560, 120, 160)         # the big island in the middle of the lake
    more16 |= blob(3300, 2200, 70, 100)          # ...one out east of the back straight
    more16 |= blob(1660, 2760, 80, 120)          # ...and one south, between the Hook and the Carousel
    wood16 |= isle16 | (more16 & ~course16)
    fringe16 = wood16 & ~erode(wood16, 1)
    deep16 = wood16 & ~fringe16
    # loose pines off the wood's edge, rocks along it
    loose16 = (dilate(wood16, 2) & ~wood16 & ~course16 & (rr > 300) & (rng.random((C16, C16)) < 0.16))
    rock16 = dilate(wood16, 1) & ~wood16 & ~course16 & ~loose16 & (rng.random((C16, C16)) < 0.06)
    occ |= up2(dilate(wood16 | loose16 | rock16, 1))

    obj = Ink()                                  # flat things standing on the lake
    skipped = []

    def house(x0, y0, w, h, lit, dark, win):
        """a roof from above, w x h tiles: its north pitch lit, its south
        pitch in shade, a row of lit windows under the south eave, a shadow."""
        nonlocal occ
        foot = R(x0, y0, x0 + 8 * w + 8, y0 + 8 * h + 16)
        assert not (foot & (occ | ~lake)).any(), f"the house at ({x0}, {y0}) is not on open lake"
        put(lit, R(x0, y0, x0 + 8 * w, y0 + 8 * (h // 2)))
        put(dark, R(x0, y0 + 8 * (h // 2), x0 + 8 * w, y0 + 8 * h))
        put(win, R(x0, y0 + 8 * h, x0 + 8 * w, y0 + 8 * h + 8))
        put("flat_shadow", R(x0 + 8 * w, y0 + 8, x0 + 8 * w + 8, y0 + 8 * h + 16)
            | R(x0 + 8, y0 + 8 * h + 8, x0 + 8 * w + 8, y0 + 8 * h + 16))
        occ |= dilate(foot, 1)

    def hut(x0, y0, w, h, c):
        """an ice-fishing shanty: a flat roof of whole tiles, lit pitch and
        shaded pitch, its shadow to the south-east. Skipped if it has no room."""
        nonlocal occ
        foot = R(x0, y0, x0 + 8 * w + 8, y0 + 8 * h + 8)
        if (foot & (occ | ~lake)).any():
            skipped.append(("hut", x0, y0))
            return False
        put("flat_hut_" + c, R(x0, y0, x0 + 8 * w, y0 + 8 * (h // 2)))
        put("flat_hut_" + c.upper(), R(x0, y0 + 8 * (h // 2), x0 + 8 * w, y0 + 8 * h))
        put("flat_shadow", R(x0 + 8 * w, y0 + 8, x0 + 8 * w + 8, y0 + 8 * h + 8)
            | R(x0 + 8, y0 + 8 * h, x0 + 8 * w, y0 + 8 * h + 8))
        occ |= dilate(foot, 1)
        return True

    def fire(x0, y0, big=1.0):
        """the bonfire (16 x 16 at a 16-aligned corner) and its light on the snow."""
        nonlocal occ
        assert x0 % 16 == 0 and y0 % 16 == 0
        assert not (R(x0 - 8, y0 - 8, x0 + 24, y0 + 24) & (occ | ~lake)).any(), f"the fire at ({x0}, {y0})"
        d = np.hypot(tx * 8 + 4 - (x0 + 8), ty * 8 + 4 - (y0 + 8))
        put("flat_glow_b", (d < 54 * big) & lake & ~occ)
        put("flat_glow_a", (d < 34 * big) & lake & ~occ)
        put("fire", R(x0, y0, x0 + 16, y0 + 16))
        occ |= d < 54 * big + 8

    def thing(what, x0, y0, w=8):
        nonlocal occ
        x0 -= x0 % w
        m = R(x0, y0, x0 + w, y0 + 8)
        if (m & (occ | ~lake)).any():
            skipped.append((what, x0, y0))
            return
        put(what, m)
        occ |= dilate(m, 1)

    def camp(x0, y0, spots):
        """a fishing camp: (dx, dy, what) in tiles from its corner; what is a
        hut's colour and size ("o22": orange, 2 x 2 tiles), "hole" or "sled"."""
        for dx, dy, what in spots:
            x, y = x0 + 8 * dx, y0 + 8 * dy
            if what == "sled":
                thing("sled", x, y, 16)
            elif what == "hole":
                thing("hole", x, y)
            else:
                hut(x, y, int(what[1]), int(what[2]), what[0])

    # the Carousel's island: a red cabin in the south clearing, windows lit, a fire beside it
    gx0, gy0 = int(GX) // 16 * 16, int(GY) // 16 * 16
    house(gx0 - 64, gy0 - 24, 9, 4, "flat_hut_r", "flat_hut_R", "cabin_win")
    fire(gx0 + 32, gy0 - 16, 0.8)
    camp(gx0 - 64, gy0 - 24, [(-4, 1, "sled"), (3, -4, "hole")])
    # the bonfire dead ahead of the back straight, beyond the Carousel's bank
    x, y, fx, fy = beyond(2, 32, 32, 16)
    fire(x + 8 - (x + 8) % 16, y + 8 - (y + 8) % 16, 1.2)
    # ...and one on the islet the Hook turns round
    p9 = next(p for p in cl.pieces if p.kind == "A" and p.vertex == 9)
    fire(int(p9.cx - 4) // 16 * 16, int(p9.cy - 4) // 16 * 16, 0.8)
    # the orange hut dead ahead of the Hook's straight: the brake marker of the lap
    hx, hy, fx, fy = beyond(9, 72, 64)
    house(hx, hy, 8, 6, "flat_hut_o", "flat_hut_O", "windows")
    camp(hx, hy, [(10, 1, "sled"), (10, 4, "sled"), (-4, 1, "hole"), (-5, 4, "r22"), (11, 7, "y22")])
    # the fishing village behind the outside bank of Glacier Bend, from the end
    # of the start straight a third of the way round
    a0, a1 = arc[1]
    k = 0
    for s in np.arange(a0 - 160.0, a0 + 300.0, 30.0):
        j = cl.at_s(s)
        x, y = cl.offset(-sign[1] * (150.0 + (k * 37) % 64), j)
        w, h = ((2, 2), (3, 2), (2, 2), (2, 4), (3, 2))[k % 5]
        if hut(int(x) // 8 * 8, int(y) // 8 * 8, w, h, "oryroyyro"[k % 9]) and k % 3 == 0:
            thing("hole", int(x) // 8 * 8 - 16, int(y) // 8 * 8 + 24)
        if k % 5 == 2:
            thing("sled", int(x) // 8 * 8 + 32, int(y) // 8 * 8 - 16, 16)
        k += 1
    # the timing hut north of the start line, sleds parked beside it
    sx, sy = int(cl.x[0]), int(cl.y[0])
    house(sx - 40, sy - 180, 10, 4, "slate", "slate", "windows")
    camp(sx - 40, sy - 180, [(13, 1, "sled"), (13, 3, "sled"), (16, 2, "sled"), (-4, 2, "sled")])
    # the marshals' post dead ahead of the Long Left's entry
    mx, my, fx, fy = beyond(8, 48, 48, 16)
    house(mx, my, 5, 2, "slate", "slate", "windows")
    camp(mx, my, [(-3, 0, "sled"), (-3, 4, "sled"), (1, -4, "r22")])
    # the jetty and the boat frozen in beside it, dead ahead of the west straight
    x, y, fx, fy = ahead(0)
    jx = int(x) // 16 * 16
    jy1 = int(y - 56) // 8 * 8
    jy0 = jy1
    while not wood16[(jy0 - 8) // 16, jx // 16] and jy0 > 400:
        jy0 -= 8
    put("plank", R(jx - 8, jy0 - 16, jx + 8, jy1))
    put("flat_shadow", R(jx + 8, jy0, jx + 16, jy1 + 8))
    put("boat", R(jx + 32, (jy1 - 56) // 32 * 32, jx + 48, (jy1 - 56) // 32 * 32 + 32))
    occ |= dilate(R(jx - 8, jy0 - 16, jx + 48, jy1 + 8), 1)
    camp(jx, jy1, [(-6, -6, "r22"), (-9, -2, "hole"), (9, -12, "y22")])
    # camps out on the lake
    for n, (cx, cy) in enumerate(((2700, 1260), (2380, 1880), (1560, 1180), (3260, 1840),
                                  (2760, 3060), (1480, 2560), (760, 2760), (3240, 2760))):
        c = "ory"
        camp(cx // 16 * 16, cy // 8 * 8, [(0, 0, c[n % 3] + "22"), (4, 1, "hole"), (6, -3, c[(n + 1) % 3] + "32"),
                                          (-3, 3, "hole"), (7, 2, "sled")])
    if skipped:
        print(f"glacier: {len(skipped)} things had no room: {skipped}")

    # --- wind-swept bare ice, far from the course ------------------------------------------
    glare16 = (n_far > 0.66) & ~dilate(zone16 | bank16, 14) & ~dilate(wood16 | loose16 | rock16, 2)
    glare16 = SC.smooth_mask(glare16, 1) & ~down2(occ)
    occ_g = occ | up2(dilate(glare16, 1))
    # --- drift: low ridges the west wind left, in loose rows --------------------------------
    n_drift = up2(noise(rng, cells=C16, period=9, octaves=2))
    drift = {0: Z(), 1: Z(), 2: Z()}
    for y in range(8, CELLS - 8):
        if y % 3 != 0:
            continue
        x = int(rng.integers(0, 12))
        while x < CELLS - 12:
            ln = int(rng.integers(3, 9))
            y1 = y + int(rng.integers(0, 2))
            if n_drift[y1, x] > 0.47 and lake[y1, x:x + ln].all() and not occ_g[y1, x - 1:x + ln + 1].any():
                drift[0][y1, x] = True
                drift[1][y1, x + 1:x + ln - 1] = True
                drift[2][y1, x + ln - 1] = True
            x += ln + int(rng.integers(3, 14))

    # === the ice: reflections, cracks, scratches =========================================
    # the polished line: down the middle of every long straight the ice is
    # swept darker (three whole tiles of flat colour), from where the last
    # corner's slide marks end to where the next one's begin
    polish = Z()
    for i, p in enumerate(cl.pieces):
        if p.kind != "S" or p.length < 300.0:
            continue
        a_, b_ = cl.piece_range(i)
        j = cl.at_s(a_ + 1.0)
        if min(abs(math.cos(cl.h[j])), abs(math.sin(cl.h[j]))) > 1e-6:
            continue
        on = ((F.s - (a_ + 96.0)) % cl.length) < (p.length - 96.0 - 120.0)
        polish |= road & on & (np.abs(F.lat) < 12.0)
    polish &= ~dilate(taken, 1) & ~slide_m
    free = inner & ~dilate(taken, 1) & ~dilate(slide_m, 1) & ~dilate(polish, 1)
    used = Z()
    icel = {}
    heading_ew = np.abs(np.sin(cl.h[F.near])) > 0.7       # the lane runs east-west here
    cells = np.argwhere(free)

    # (cracks and scratches may run beside a slide mark, the polished line or
    # a reflection; reflections keep a tile clear of everything)
    loose = inner & ~dilate(taken, 1) & ~slide_m & ~polish

    def claim(tiles, tight=True):
        tiles = [(int(y), int(x)) for y, x in tiles]
        if any(not (free if tight else loose)[t] or used[t] for t in tiles):
            return False
        if tight:
            for y, x in tiles:
                if (used[y - 1:y + 2, x - 1:x + 2]).any():
                    return False
        return True

    def lay_run(names, y, x, ln, vertical):
        """a run of ln tiles from (y, x): cap, body, cap (or one name)."""
        tiles = [(y + i, x) if vertical else (y, x + i) for i in range(ln)]
        if not claim(tiles):
            return False
        for i, t in enumerate(tiles):
            used[t] = True
            n = names[0] if len(names) == 1 else names[0 if i == 0 else (2 if i == ln - 1 else 1)]
            icel.setdefault(n, Z())[t] = True
        return True

    def scatter(n, names, lo, hi, vertical, where=None):
        k = 0
        for _ in range(n * 40):
            if k >= n:
                break
            y, x = cells[int(rng.integers(0, len(cells)))]
            if where is not None and not where[y, x]:
                continue
            k += lay_run(names, y, x, int(rng.integers(lo, hi)), vertical)
        return k

    n_ice = [scatter(70, ["sv0", "sv1", "sv2"], 4, 14, True, ~heading_ew),
             scatter(70, ["shz0", "shz1", "shz2"], 4, 14, False, heading_ew),
             scatter(14, ["sv0", "sv1", "sv2"], 3, 7, True, heading_ew),
             scatter(14, ["shz0", "shz1", "shz2"], 3, 7, False, ~heading_ew),
             scatter(26, ["rose0", "rose1", "rose2"], 5, 12, False, heading_ew),
             scatter(40, ["wisp0", "wisp1", "wisp2"], 3, 8, False, F.edge > -22.0),
             scatter(70, ["thin_v"], 3, 11, True, ~heading_ew),
             scatter(70, ["thin_h"], 3, 11, False, heading_ew)]
    # cracks: a walk that keeps to one quarter of the compass
    OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}
    STEP = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}
    NAME = {frozenset("NS"): "NS", frozenset("EW"): "EW", frozenset("NE"): "NE",
            frozenset("ES"): "ES", frozenset("SW"): "SW", frozenset("NW"): "NW"}
    cracky = F.tight > 0.0
    lcells = np.argwhere(loose)
    n_crack = 0
    for _ in range(4000):
        if n_crack >= 44:
            break
        y, x = (int(v) for v in lcells[int(rng.integers(0, len(lcells)))])
        if rng.random() < 0.6 and not cracky[y, x]:
            continue
        quarter = ("NE", "NW", "SE", "SW")[int(rng.integers(0, 4))]
        enter = OPP[quarter[int(rng.integers(0, 2))]]
        path = []
        for _step in range(int(rng.integers(5, 22))):
            out = quarter[int(rng.integers(0, 2))]
            if out == enter:
                out = OPP[enter]
            if not claim([(y, x)], tight=False) or (y, x) in [p[0] for p in path]:
                break
            path.append(((y, x), NAME[frozenset(enter + out)]))
            y, x = y + STEP[out][0], x + STEP[out][1]
            enter = OPP[out]
        if len(path) < 4:
            continue
        for t, name in path:
            used[t] = True
            icel.setdefault("crack_" + name, Z())[t] = True
        n_crack += 1
    # skate scratches where the cars turn
    scr = loose & ~used & (F.tight > 0.3) & (rng.random((CELLS, CELLS)) < 0.03)
    pick = rng.random((CELLS, CELLS)) < 0.5
    icel["scr0"], icel["scr1"] = scr & pick, scr & ~pick
    print(f"glacier: ice runs {n_ice}, {n_crack} cracks, {int(scr.sum())} scratches")

    # === paint, bottom to top ===============================================================
    sc.z = 0
    sc.add_rect(snow, 0, 0, SC.WORLD, SC.WORLD)
    sc.z = 1
    sc.add_mask(sc.m("glare"), glare16, 16)
    for k in range(3):
        blocks(sc, P[f"drift{k}"], drift[k])
    sc.z = 2
    blocks(sc, P["forest"], up2(deep16))
    blocks(sc, P["pine"], up2(fringe16 | loose16))
    blocks(sc, P["rock"], up2(rock16))
    sc.add_mask(sh, zone16, 16)
    sc.add_mask(sc.m("sh_shade"), shade16 & zone16, 16)
    sc.add_mask(sc.m("shadow"), shade16 & ~zone16, 16)
    sc.add_mask(P["bank"], bank16, 16)
    clod = zone8 & ~cut8 & ~dilate(road | edge, 2) & ~dilate(bank8 | up2(shade16), 1)
    pick = rng.random((CELLS, CELLS))
    blocks(sc, P["clod0"], clod & (pick < 0.07))
    blocks(sc, P["clod1"], clod & (pick > 0.93))
    sc.z = 3
    for name, mask in lay.items():
        blocks(sc, P[name], mask)
    obj.flush(sc, 3.5)
    sc.z = 5.5
    sc.add_polys(sc.m("mark"), slide_polys)
    sc.z = 6
    blocks(sc, sc.m("ice_d"), polish)
    for name, mask in icel.items():
        blocks(sc, P[name], mask & road)
    for name, mask in paint.items():
        blocks(sc, sc.m(name), mask)
    ink.flush(sc, 6.5)
    sc.z = 7
    blocks(sc, P["start"], start_m)
    blocks(sc, P["truss"], truss_m)
    blocks(sc, P["truss_s"], truss_s)
    blocks(sc, sc.m("shade_i"), shade_m)
    blocks(sc, P["pylon"], pylon_m)
