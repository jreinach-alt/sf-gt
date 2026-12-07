#!/usr/bin/env python3
"""scene_core.py — SUPERFORGE GT tracks: the scene description and its tools.

A track scene is a stack of flat layers, bottom to top. Each layer is a
triangle mesh with ONE material; a material is either a flat colour or a
world-locked repeating pattern of flat colours. The Blender builder
(blender_build.py) turns the stack into real meshes and emission materials and
renders it top-down; this module only DESCRIBES the scene (numpy, no bpy), so
the same code runs under the build's python for the driving data.

WHY THE ART LOOKS LIKE THIS — the quantiser's contract. The floor is 262,144
tiles drawn from 256, in 80 colours. So:

  * every colour is a flat palette entry — no shading, no gradients, no noise;
  * ground textures are 8x8-periodic and locked to the world tile grid, so a
    field of grass is ONE tile and a road edge crossing it is a function of
    the edge's angle and offset only;
  * area scenery (sea, sand, forest, roofs) is drawn from masks on the tile
    grid with 45-degree chamfers, so a material boundary costs a handful of
    tiles however long it is;
  * object scenery (trees, boats, huts) is modelled once and instanced at
    tile-aligned positions, so a thousand palms cost nine tiles;
  * only the ROAD is a free curve — the tile budget is spent there.

Each material carries the bible's surface type; the render's palette index IS
the material, so the per-pixel surface mask comes out of the same picture.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "fgt"))
import geometry as G       # noqa: E402  the world scale lives there
import trackgeom as TG     # noqa: E402  (int9: a split's profile)

WORLD = G.WORLD_PX
CELLS = G.WORLD_TILES      # the tile grid
ROAD, KERB, GRASS, SAND, WALL, START, PIT, DIRT, WATER, CONE = range(10)
# (new tracks) 8 water: GREYWALL DAM's reservoir — a car on it is fished out;
# 9 cone: RUNWAY 27's knock-down cones — one tile each, on the plain slab
SURFACE_NAMES = ["road", "kerb", "grass", "sand", "wall", "start", "pit", "dirt",
                 "water", "cone"]


def rgb555(hexstr):
    """'#rrggbb' -> (r5, g5, b5)."""
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) >> 3 for i in (0, 2, 4))


class Scene:
    def __init__(self):
        self.mats = []            # (name, (r5, g5, b5), surface)
        self._by_name = {}
        self.patterns = {}        # name -> 2-D int array of material indices
        self.batches = []         # (material, verts (N,2) f32, tris (M,3) i32, z)
        self.z = 0.0              # stack level of what is added next: layers are
                                  # drawn by ascending z, then in the order added

    # -- materials -----------------------------------------------------------
    def mat(self, name, colour, surface):
        if name in self._by_name:
            raise ValueError(f"material {name} defined twice")
        self._by_name[name] = len(self.mats)
        self.mats.append((name, rgb555(colour), surface))
        return len(self.mats) - 1

    def m(self, name):
        return self._by_name[name]

    def pattern(self, name, rows):
        """a world-locked repeating texture: `rows` is a list of equal-length
        strings/lists resolved through `legend`, or an int array of material
        indices. Height and width must divide 4096."""
        a = np.asarray(rows, dtype=np.int32)
        assert a.ndim == 2 and WORLD % a.shape[0] == 0 and WORLD % a.shape[1] == 0
        self.patterns[name] = a
        return ("pat", name)

    def art(self, name, legend, text):
        """pattern from ASCII art: one char per texel, `legend` maps chars to
        material names."""
        rows = [r for r in text.strip().split("\n")]
        a = [[self.m(legend[c]) for c in r.strip()] for r in rows]
        return self.pattern(name, a)

    # -- geometry ------------------------------------------------------------
    def add(self, material, verts, tris):
        verts = np.asarray(verts, dtype=np.float32).reshape(-1, 2)
        tris = np.asarray(tris, dtype=np.int32).reshape(-1, 3)
        if len(tris):
            self.batches.append((material, verts, tris, self.z))

    def add_polys(self, material, polys):
        """convex polygons (each an (n,2) array-like) -> triangle fans."""
        vs, ts, base = [], [], 0
        for p in polys:
            p = np.asarray(p, dtype=np.float32)
            n = len(p)
            vs.append(p)
            ts.append(np.stack([np.full(n - 2, base), base + np.arange(1, n - 1),
                                base + np.arange(2, n)], axis=1))
            base += n
        if vs:
            self.add(material, np.concatenate(vs), np.concatenate(ts))

    def add_rect(self, material, x0, y0, x1, y1):
        self.add_polys(material, [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])

    def add_mask(self, material, mask, cell=8):
        v, t = mask_tris(mask, cell)
        self.add(material, v, t)

    def add_ribbon(self, material, cl, lo, hi, active=None):
        """sweep the lateral interval [lo, hi] (texels right of the centre
        line; scalars or per-sample arrays) along the loop where `active`."""
        n = cl.n
        lo = np.broadcast_to(np.asarray(lo, dtype=np.float64), (n,))
        hi = np.broadcast_to(np.asarray(hi, dtype=np.float64), (n,))
        ax, ay = cl.offset(lo)
        bx, by = cl.offset(hi)
        v = np.empty((2 * n, 2), dtype=np.float32)
        v[0::2, 0], v[0::2, 1] = ax, ay
        v[1::2, 0], v[1::2, 1] = bx, by
        i = np.arange(n)
        if active is not None:
            i = i[active & np.roll(active, -1)]
        j = (i + 1) % n
        t = np.concatenate([np.stack([2 * i, 2 * i + 1, 2 * j + 1], axis=1),
                            np.stack([2 * i, 2 * j + 1, 2 * j], axis=1)])
        self.add(material, v, t)

    def add_stamps(self, stamp, anchors):
        """instance a stamp (a list of (material, [convex polys])) at each
        anchor (x, y): one merged mesh per stamp part, so the stack order of
        the parts holds across all instances."""
        anchors = np.asarray(anchors, dtype=np.float32).reshape(-1, 2)
        if not len(anchors):
            return
        for material, polys in stamp:
            out = []
            for p in polys:
                p = np.asarray(p, dtype=np.float32)
                out.extend(p[None, :, :] + anchors[:, None, :])
            self.add_polys(material, out)


# --- shapes -------------------------------------------------------------------
def disc(cx, cy, r, n=20, rx=None, rot=0.0):
    """a convex n-gon approximating an ellipse (r along x, rx along y)."""
    ry = r if rx is None else rx
    a = np.arange(n) * (2 * math.pi / n) + 0.1
    x, y = np.cos(a) * r, np.sin(a) * ry
    c, s = math.cos(rot), math.sin(rot)
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], axis=1)


def leaf(cx, cy, length, width, ang):
    """a pointed frond from (cx, cy) outward at angle `ang` (radians)."""
    c, s = math.cos(ang), math.sin(ang)
    pts = [(0, 0), (length * 0.45, -width / 2), (length, 0), (length * 0.45, width / 2)]
    return np.array([(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts])


def box(x0, y0, x1, y1):
    return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], dtype=np.float32)


# --- masks on the tile grid -> octilinear polygons -----------------------------
# Marching squares on the DUAL grid (corners at cell centres): the outline runs
# along cell edges and cuts every corner at 45 degrees through cell-edge
# midpoints. Local coordinates of a dual cell: corners a(0,0) b(1,0) c(1,1)
# d(0,1), edge midpoints T(.5,0) R(1,.5) B(.5,1) L(0,.5).
_A, _B, _C, _D = (0, 0), (1, 0), (1, 1), (0, 1)
_T, _R, _Bm, _L = (.5, 0), (1, .5), (.5, 1), (0, .5)
_MS = {
    1: [[_A, _T, _L]], 2: [[_T, _B, _R]], 4: [[_R, _C, _Bm]], 8: [[_L, _Bm, _D]],
    3: [[_A, _B, _R, _L]], 6: [[_T, _B, _C, _Bm]], 12: [[_L, _R, _C, _D]],
    9: [[_A, _T, _Bm, _D]],
    5: [[_A, _T, _R, _C, _Bm, _L]], 10: [[_T, _B, _R, _Bm, _D, _L]],
    7: [[_A, _B, _C, _Bm, _L]], 11: [[_A, _B, _R, _Bm, _D]],
    13: [[_A, _T, _R, _C, _D]], 14: [[_T, _B, _C, _D, _L]],
}


def mask_tris(mask, cell=8):
    """boolean mask (rows x cols of `cell`-texel squares, the world as a
    torus) -> (verts, tris)."""
    mask = np.asarray(mask, dtype=bool)
    ny, nx = mask.shape
    a = mask
    b = np.roll(mask, -1, axis=1)
    c = np.roll(np.roll(mask, -1, axis=0), -1, axis=1)
    d = np.roll(mask, -1, axis=0)
    code = a.astype(np.int32) | (b << 1) | (c << 2) | (d << 3)
    vs, ts, base = [], [], 0
    # full cells: merge horizontal runs into rectangles
    full = code == 15
    pad = np.zeros((ny, 1), dtype=bool)
    edge = np.diff(np.concatenate([pad, full, pad], axis=1).astype(np.int8), axis=1)
    ys, x0 = np.nonzero(edge == 1)
    _, x1 = np.nonzero(edge == -1)
    if len(ys):
        X0 = (x0 + 0.5) * cell
        X1 = (x1 + 0.5) * cell
        Y0 = (ys + 0.5) * cell
        Y1 = (ys + 1.5) * cell
        v = np.stack([np.stack([X0, Y0], 1), np.stack([X1, Y0], 1),
                      np.stack([X1, Y1], 1), np.stack([X0, Y1], 1)], axis=1)
        k = len(ys)
        i = np.arange(k) * 4
        vs.append(v.reshape(-1, 2))
        ts.append(np.concatenate([np.stack([i, i + 1, i + 2], 1),
                                  np.stack([i, i + 2, i + 3], 1)]))
        base += 4 * k
    for cd, polys in _MS.items():
        ys, xs = np.nonzero(code == cd)
        if not len(ys):
            continue
        org = np.stack([(xs + 0.5) * cell, (ys + 0.5) * cell], axis=1)
        for poly in polys:
            p = np.asarray(poly, dtype=np.float64) * cell
            n = len(p)
            v = org[:, None, :] + p[None, :, :]
            i = base + np.arange(len(ys)) * n
            vs.append(v.reshape(-1, 2))
            for f in range(1, n - 1):
                ts.append(np.stack([i, i + f, i + f + 1], 1))
            base += n * len(ys)
    if not vs:
        return np.zeros((0, 2), np.float32), np.zeros((0, 3), np.int32)
    v = np.concatenate(vs)
    t = np.concatenate(ts)
    # the last row/column of dual cells straddles the world seam: repeat the
    # triangles that poke past the far edge on the near edge
    W = nx * cell
    for ax in (0, 1):
        over = (v[t][:, :, ax] > W).any(axis=1)
        if over.any():
            sel = t[over]
            shift = np.zeros(2)
            shift[ax] = -W
            uniq, inv = np.unique(sel, return_inverse=True)
            t = np.concatenate([t, inv.reshape(-1, 3) + len(v)])
            v = np.concatenate([v, v[uniq] + shift])
    return v.astype(np.float32), t.astype(np.int32)


def dilate(mask, n=1):
    m = mask.copy()
    for _ in range(n):
        m = (m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1)
             | np.roll(m, -1, 1) | np.roll(np.roll(m, 1, 0), 1, 1)
             | np.roll(np.roll(m, 1, 0), -1, 1) | np.roll(np.roll(m, -1, 0), 1, 1)
             | np.roll(np.roll(m, -1, 0), -1, 1))
    return m


def erode(mask, n=1):
    return ~dilate(~mask, n)


def smooth_mask(mask, n=1):
    """open then close: drop specks and fill pinholes smaller than n cells."""
    return erode(dilate(dilate(erode(mask, n), n), n), n)


def coarse(mask, f=2):
    """snap a mask to a grid f times coarser (a cell is set if most of it is)."""
    ny, nx = mask.shape
    m = mask.reshape(ny // f, f, nx // f, f).mean(axis=(1, 3)) >= 0.5
    return np.repeat(np.repeat(m, f, axis=0), f, axis=1)


def noise(rng, cells=CELLS, period=8, octaves=3):
    """smooth, torus-periodic value noise in 0..1: `period` lattice cells
    across the world at the first octave."""
    out = np.zeros((cells, cells))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        g = period * (2 ** o)
        lat = rng.random((g, g))
        t = (np.arange(cells) + 0.5) * g / cells
        i0 = np.floor(t).astype(int) % g
        i1 = (i0 + 1) % g
        f = t - np.floor(t)
        f = f * f * (3 - 2 * f)
        rows = lat[i0] * (1 - f)[:, None] + lat[i1] * f[:, None]
        out += amp * (rows[:, i0] * (1 - f)[None, :] + rows[:, i1] * f[None, :])
        tot += amp
        amp *= 0.5
    return out / tot


# --- fields: what the tile grid knows about the road ---------------------------
class Fields:
    """per tile (512 x 512, sampled at the tile centre): distance to the
    centre line, which side, the nearest centre-line sample, and the
    DRIVABLE ZONE the barrier line encloses."""

    def __init__(self, cl, runoff_in=28.0, runoff_out=(28.0, 120.0),
                 runoff_radius=260.0, border=208, pockets=()):
        idx = np.arange(0, cl.n, 4)
        cx, cy = cl.x[idx], cl.y[idx]
        if cl.splits:
            # (int9) a Y split: through it the road is its two branches, not
            # the centre line (which runs down the island) — distances are to
            # the nearer branch's centre, each point standing for its centre-
            # line sample (s, the heading, the half width)
            on = cl.br[idx] > 0
            parts_x, parts_y, parts_i = [cl.x[idx[~on]]], [cl.y[idx[~on]]], [idx[~on]]
            for side in (-1, 1):
                bx, by, _h = cl.branch(side, idx[on])
                parts_x.append(bx)
                parts_y.append(by)
                parts_i.append(idx[on])
            cx, cy = np.concatenate(parts_x), np.concatenate(parts_y)
            idx = np.concatenate(parts_i)
        g = np.arange(CELLS) * 8.0 + 4.0
        self.near = np.empty((CELLS, CELLS), dtype=np.int32)
        self.D = np.empty((CELLS, CELLS), dtype=np.float32)
        dx2 = (g[:, None] - cx[None, :]) ** 2
        ar = np.arange(CELLS)
        for j in range(CELLS):
            d2 = dx2 + ((g[j] - cy) ** 2)[None, :]
            k = d2.argmin(axis=1)
            self.near[j] = idx[k]
            self.D[j] = np.sqrt(d2[ar, k])
        gx, gy = np.meshgrid(g, g)
        self.gx, self.gy = gx, gy
        nr = self.near
        self.lat = ((gx - cl.x[nr]) * np.cos(cl.h[nr])
                    + (gy - cl.y[nr]) * np.sin(cl.h[nr])).astype(np.float32)
        self.right = self.lat > 0
        self.inside = self.right if cl.clockwise else ~self.right
        self.hw = cl.hw[nr].astype(np.float32)
        self.s = cl.s[nr].astype(np.float32)
        # corner-ness: box-filtered curvature over +-64 texels of track
        w = int(64 / cl.ds)
        ker = np.ones(2 * w + 1) / (2 * w + 1)
        kpad = np.concatenate([cl.k[-w:], cl.k, cl.k[:w]])
        ksm = np.convolve(kpad, ker, mode="valid")
        self.ksm = ksm
        k_here = ksm[nr]
        self.outside_corner = (k_here * self.lat) < 0      # far side of the turn
        tight = np.clip(np.abs(k_here) * runoff_radius, 0.0, 1.0)
        self.tight = tight.astype(np.float32)
        ext = np.where(self.outside_corner,
                       runoff_out[0] + (runoff_out[1] - runoff_out[0]) * tight,
                       runoff_in)
        self.edge = self.D - self.hw                      # distance past the road edge
        self.zone = self.edge < ext                       # inside the barrier line
        # POCKETS (phase 2, SAKURA RING's bus-stop): the ground a chicane
        # encloses — inside the centre line from the first of its corners to
        # the last, closed by the chord between them — is walled off, all but
        # a strip of `strip` texels past the road edge (the kerb and a narrow
        # run-off), so the chicane cannot be cut across. pockets: (first
        # control point, last control point, strip[, lead]) — `lead` (int6,
        # RED MESA's Narrows) walls the outside that many texels of centre
        # line further before the first corner and after the last, where a
        # flat line through a short chicane leaves the road on its approach
        # and its exit. strip "kerb" (int6): the wall stands right behind the
        # kerb — the kerb's own width past the road edge where the chicane's
        # corners paint one (kerb_profile, their own radius), at the road
        # edge itself where none is painted — so no run-off is left between
        # the road and the wall. (Tried on SAKURA RING's bus-stop for the
        # int5 audit-1 D3 and reverted: there a car sliding down a wall at
        # the kerb beat braking by more than one clipping the strip did —
        # the record, §7 "int6". Int8: the owner accepts a wall slide, so
        # SAKURA RING's bus-stop and Lantern Step both use it now — §7 "int8".)
        for pk in pockets:
            v0, v1, strip = pk[:3]
            lead = pk[3] if len(pk) > 3 else 0.0
            # (int11, SUNSET BAY's Harbour Gate) a fifth element "inside":
            # one corner walled on its inside only — the side its kerb is
            # on and the side a cut takes — leaving the outside's run-off as
            # it was (the floor's 256 tiles: walling both sides of an R 260
            # arc costs ~25)
            # (int12, GRAND CIRCUIT's hairpins) ...or a run of corners that all
            # turn the same way (a hairpin's two arcs): its inside is one side
            side = np.ones_like(self.zone)
            if len(pk) > 4:
                assert pk[4] == "inside", pk
                sgs = {p.sign for p in cl.pieces if p.kind == "A" and v0 <= p.vertex <= v1}
                assert len(sgs) == 1, (pk, sgs)
                sg = sgs.pop()
                side = self.right if sg > 0 else ~self.right
            arcs = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
            s0, s1 = arcs[v0][0], arcs[v1][1]
            behind_kerb = None
            if isinstance(strip, str):
                assert strip == "kerb", strip
                behind_kerb = self._behind_kerb(cl, v0, v1, s0 - lead, s1 + lead)
                strip = 6.0
            ss = np.arange(s0, s1, 4.0)
            ii = np.array([cl.at_s(v) for v in ss])
            px, py = cl.x[ii], cl.y[ii]
            inside = np.zeros_like(self.zone)
            n = len(px)
            for a in range(n):                            # even-odd ray cast, closed polygon
                b = (a + 1) % n
                xa, ya, xb, yb = px[a], py[a], px[b], py[b]
                cross = ((ya > gy) != (yb > gy)) & (gx < (xb - xa) * (gy - ya) / (yb - ya + 1e-12) + xa)
                inside ^= cross
            self.zone &= ~(inside & (self.edge > strip))
            # ...and the OUTSIDE of its bends and its flat: the ground nearest
            # the chicane's own stretch of centre line is walled off past
            # the same strip, so no wide line runs round it either
            self.zone &= ~((self.s >= s0 - lead) & (self.s <= s1 + lead) & (self.edge > strip) & side)
            if behind_kerb is not None:
                self.zone &= ~(behind_kerb & side)
        self.barrier = dilate(self.zone, 1) & ~self.zone
        self.runoff = self.zone & self.outside_corner & (self.edge > 22) & (tight > 0.45)
        b = border // 8
        # 0 in the wrap border, rising to 1 over the next 240 texels: scale a
        # noise field by it and scenery thins out towards the world's edge
        # instead of being cut off square
        e = np.minimum(np.minimum(gx, WORLD - gx), np.minimum(gy, WORLD - gy))
        self.soft = np.clip((e - border) / 240.0, 0.0, 1.0)
        self.border = np.zeros((CELLS, CELLS), dtype=bool)
        self.border[:b] = self.border[-b:] = True
        self.border[:, :b] = self.border[:, -b:] = True

    def _behind_kerb(self, cl, v0, v1, sa, sb):
        """tiles near the chicane's stretch of centre line (sa..sb) that will
        be drawn mostly as NEITHER road NOR kerb — the run-off a flat line
        clips. Worked out as draw_road paints (road_edges' lattice-snapped
        cuts, the kerb on the outer part of a kerb-zone cut, the 6-texel kerb
        band along a tile side and the kerb block behind a sliver), with the
        kerbs of the chicane's own corners (kerb_profile at their radius:
        every theme kerbs a corner that tight). Walling them puts the wall
        right behind the kerb, or at the road edge where none is painted."""
        rmax = max(p.radius for p in cl.pieces if p.kind == "A" and v0 <= p.vertex <= v1)
        cuts, runs = road_edges(cl, kerb_profile(cl, rmax))
        edge = np.zeros_like(self.zone)
        for (tx, ty) in cuts:
            edge[ty % CELLS, tx % CELLS] = True
        road = (self.D < self.hw) & ~edge
        on = {}                                           # tile -> texels of road or kerb
        blocks = {}
        for (tx, ty), (P, Q, n, kerb, _o) in cuts.items():
            sq = [(tx * 8.0, ty * 8.0), (tx * 8.0 + 8, ty * 8.0), (tx * 8.0 + 8, ty * 8.0 + 8),
                  (tx * 8.0, ty * 8.0 + 8)]
            inside = clip_half(sq, P[0], P[1], n[0], n[1])
            out = clip_half(sq, P[0], P[1], -n[0], -n[1])
            a_in = poly_area(inside) if len(inside) >= 3 else 0.0
            a_out = poly_area(out) if len(out) >= 3 else 0.0
            on[(tx, ty)] = on.get((tx, ty), 0.0) + a_in + (a_out if kerb else 0.0)
            if kerb and a_out < 22.0:
                ax = (-1 if n[0] > 0 else 1, 0) if abs(n[0]) >= abs(n[1]) else (0, -1 if n[1] > 0 else 1)
                blocks[(tx + ax[0], ty + ax[1])] = True
        for t in blocks:
            if t not in cuts and not road[t[1] % CELLS, t[0] % CELLS]:
                on[t] = 64.0
        for P, Q, n, kerb, _o in runs:
            if not kerb:
                continue
            mx, my = (P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2
            tout = (int(math.floor((mx - 4 * n[0]) / 8)), int(math.floor((my - 4 * n[1]) / 8)))
            if tout not in cuts and tout not in blocks:
                on[tout] = on.get(tout, 0.0) + 6.0 * math.hypot(Q[0] - P[0], Q[1] - P[1])
        cand = (self.s >= sa) & (self.s <= sb) & (self.edge > -12.0) & (self.edge <= 12.0) & ~road
        out = np.zeros_like(cand)
        for ty, tx in zip(*np.nonzero(cand)):
            out[ty, tx] = on.get((int(tx), int(ty)), 0.0) < 36.0      # (a half: the render rounds)
        return out

    def clear_of_road(self, margin):
        """tiles at least `margin` texels past the road edge (kerbs are 6)."""
        return self.edge > margin


def place(rng, allowed, w, h, density, occupied, lattice=None, jitter=True):
    """choose tile-aligned anchors for a w x h-tile stamp: on a lattice, where
    every covered tile is `allowed` and not yet `occupied`, kept with
    probability `density` (scalar or a field). Marks `occupied`. Returns
    (x, y) world anchors of the stamps' top-left corners."""
    lw, lh = lattice or (w, h)
    out = []
    dens = np.broadcast_to(np.asarray(density, dtype=np.float64), (CELLS, CELLS))
    ok = allowed & ~occupied
    for ty in range(0, CELLS - lh, lh):
        for tx in range(0, CELLS - lw, lw):
            jx = int(rng.integers(0, lw - w + 1)) if jitter and lw > w else 0
            jy = int(rng.integers(0, lh - h + 1)) if jitter and lh > h else 0
            r = rng.random()
            x, y = tx + jx, ty + jy
            if r >= dens[y + h // 2, x + w // 2]:
                continue
            if not ok[y:y + h, x:x + w].all():
                continue
            ok[y:y + h, x:x + w] = False
            occupied[y:y + h, x:x + w] = True
            out.append((x * 8.0, y * 8.0))
    return out


# --- the road itself ------------------------------------------------------------
def kerb_profile(cl, r_max, lead=18.0, exit_r=210.0, exit_len=70.0, ramp=12.0):
    """kerb width per dense sample on the (left, right) of the road: 6 texels
    on the INSIDE of every corner of radius <= r_max, tapering in and out;
    plus an exit kerb on the outside of corners tighter than exit_r."""
    n = cl.n
    w = [np.zeros(n), np.zeros(n)]            # left, right

    def span(a, b, side):
        length = b - a
        d = (cl.s - a) % cl.length
        on = d < length
        t = np.minimum(d, length - d) / ramp
        w[side][:] = np.maximum(w[side], np.where(on, np.clip(t, 0, 1), 0.0))

    for i, p in enumerate(cl.pieces):
        if p.kind != "A" or p.radius > r_max:
            continue
        a, b = cl.piece_range(i)
        inside = 1 if p.sign > 0 else 0      # right turn: kerb on the right
        span(a - lead, b + lead, inside)
        if p.radius <= exit_r:
            span(b - min(p.length * 0.4, 40.0), b + exit_len, 1 - inside)
    return w[0] * 6.0, w[1] * 6.0


def road_frame(cl, s, snap=True):
    """(origin, right, forward) of the road frame at distance s; with `snap`
    the origin is rounded to the 8-texel tile grid."""
    j = cl.at_s(s)
    h = cl.h[j]
    o = np.array([cl.x[j], cl.y[j]])
    if snap:
        o = np.round(o / 8.0) * 8.0
    return o, np.array([math.cos(h), math.sin(h)]), np.array([math.sin(h), -math.cos(h)])


def in_frame(frame, pts):
    o, r, f = frame
    pts = np.asarray(pts, dtype=np.float64)
    return o[None, :] + pts[:, :1] * r[None, :] + pts[:, 1:] * f[None, :]



# --- the road edge on the tile lattice ---------------------------------------------
# A swept road edge is a free curve: rendered as-is, every 8x8 tile it crosses
# is unique (thousands of tiles; the floor has 256). So the edge is SNAPPED:
# wherever the smooth curve crosses a tile-grid line, the crossing is moved
# along that line to a lattice of `q` texels. Inside each tile the edge is
# then one straight cut between two lattice points on the tile's perimeter —
# a small finite vocabulary of tiles — and the chain of cuts is continuous
# from tile to tile and never more than q/2 texels off the true curve.
# Everything painted ALONG the edge (the white line, the kerb) is tile-local:
# a function of the tile's cut only.
def snapped_chain(ex, ey, qs):
    """ex, ey: a closed dense polyline (the smooth edge). qs: lattice step per
    sample. Returns a list of chain vertices [x, y, u_in, u_out]:
    snapped grid-line crossings in order, consecutive duplicates merged;
    u_in/u_out are the dense-sample parameters where the curve arrives at /
    leaves the vertex."""
    n = len(ex)
    out = []
    for i in range(n):
        j = (i + 1) % n
        x0, y0, x1, y1 = ex[i], ey[i], ex[j], ey[j]
        q = float(qs[i])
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
        cr.sort()
        for t, x, y in cr:
            u = i + t
            if out and out[-1][0] == x and out[-1][1] == y:
                out[-1][3] = u
            else:
                out.append([x, y, u, u])
    while len(out) > 1 and out[0][0] == out[-1][0] and out[0][1] == out[-1][1]:
        out[0][2] = out[-1][2] - n
        out.pop()
    return out


def clip_half(poly, px, py, nx, ny):
    """keep the part of a convex polygon where (p - P) . n >= 0."""
    out = []
    m = len(poly)
    for a in range(m):
        ax, ay = poly[a]
        bx, by = poly[(a + 1) % m]
        da = (ax - px) * nx + (ay - py) * ny
        db = (bx - px) * nx + (by - py) * ny
        if da >= 0:
            out.append((ax, ay))
        if (da > 0 and db < 0) or (da < 0 and db > 0):
            t = da / (da - db)
            out.append((ax + t * (bx - ax), ay + t * (by - ay)))
    return out


def poly_area(poly):
    a = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        a += x0 * y1 - x1 * y0
    return abs(a) / 2.0


Q_FINE = 8.0 / 3.0       # 4 lattice points per tile side: 42 cuts, +-1.33 texels
Q_COARSE = 4.0           # 3 per side: 16 cuts, +-2 texels


def edge_chains(cl, kerb_w):
    """the road's edges as closed dense polylines: [(ex, ey, kerb width,
    curvature, rx, ry)] — rx, ry a point on the road side of each sample (the
    centre line, or through a split the branch's centre). Off a split: the
    two sides at the half width, as they always were. Through a split (int9)
    the two sides follow the OUTER edges of the branches, and the island
    between them is one more closed chain: the left branch's right edge out
    to the merge, the right branch's left edge back to the fork."""
    out = []
    on = cl.br > 0
    for side, kw in ((-1, kerb_w[0]), (1, kerb_w[1])):
        ex, ey = cl.offset(side * cl.hw)
        rx, ry = cl.x, cl.y
        if on.any():
            bx, by = cl.branch_offset(side, side * cl.hw)
            cx, cy, _h = cl.branch(side)
            ex, ey = np.where(on, bx, ex), np.where(on, by, ey)
            rx, ry = np.where(on, cx, rx), np.where(on, cy, ry)
        out.append((ex, ey, kw, cl.k, rx, ry))
    for a, b, _sp in cl.splits:
        lx, ly = cl.branch_offset(-1, cl.hw)              # the left branch's right edge
        rx2, ry2 = cl.branch_offset(1, -cl.hw)            # the right branch's left edge
        lat = (lx - cl.x) * np.cos(cl.h) + (ly - cl.y) * np.sin(cl.h)
        ii = np.nonzero(on & (lat < 0) & cl.in_split(cl.s))[0]
        ii = ii[(cl.s[ii] >= a) & (cl.s[ii] <= b)]
        if not len(ii):
            continue
        lcx, lcy, _h = cl.branch(-1, ii)
        rcx, rcy, _h = cl.branch(1, ii)
        ex = np.concatenate([lx[ii], rx2[ii][::-1]])
        ey = np.concatenate([ly[ii], ry2[ii][::-1]])
        out.append((ex, ey, np.zeros(len(ex)), np.zeros(len(ex)),
                    np.concatenate([lcx, rcx[::-1]]), np.concatenate([lcy, rcy[::-1]])))
    return out


def road_edges(cl, kerb_w, q_plain=Q_FINE, q_kerb=Q_COARSE, tight_r=0.0):
    """snap both road edges to the tile lattice. Returns
    cuts: {(tx, ty): (P, Q, n, kerb, order)} — the tile's cut P->Q, the unit
          normal n pointing INTO the road, whether it is in a kerb zone, and
          its running index along the chain;
    runs: [(P, Q, n, kerb, order)] — cuts that lie along a whole tile side."""
    cuts, runs = {}, []
    for ex, ey, kw, kk, rx, ry in edge_chains(cl, kerb_w):
        qs = np.where(kw > 3.0, q_kerb, q_plain)
        if tight_r > 0:                       # tight corners: the coarse lattice
            qs = np.where(np.abs(kk) > 1.0 / tight_r, q_kerb, qs)
        ch = snapped_chain(ex, ey, qs)
        m = len(ch)
        nn = len(ex)
        order = 0
        for a in range(m):
            x0, y0, _, u0 = ch[a]
            x1, y1, u1, _ = ch[(a + 1) % m]
            if u1 < u0:
                u1 += nn
            um = 0.5 * (u0 + u1)
            i0 = int(math.floor(um)) % nn
            f = um - math.floor(um)
            i1 = (i0 + 1) % nn
            mx = ex[i0] + f * (ex[i1] - ex[i0])
            my = ey[i0] + f * (ey[i1] - ey[i0])
            # into the road: towards the centre line (a branch's own centre
            # through a split)
            cxm = rx[i0] - mx
            cym = ry[i0] - my
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy)
            if ln < 1e-9:
                continue
            nx, ny = -dy / ln, dx / ln
            if nx * cxm + ny * cym < 0:
                nx, ny = -nx, -ny
            kerb = bool(kw[i0] > 3.0)
            order += 1
            along_side = (x0 == x1 and x0 % 8 == 0) or (y0 == y1 and y0 % 8 == 0)
            if along_side:
                if ln >= 8.0 - 1e-9 or kerb:
                    runs.append(((x0, y0), (x1, y1), (nx, ny), kerb, order))
                continue
            tx, ty = int(math.floor(mx / 8.0)), int(math.floor(my / 8.0))
            ok = all(tx * 8 - 1e-6 <= px <= tx * 8 + 8 + 1e-6
                     and ty * 8 - 1e-6 <= py <= ty * 8 + 8 + 1e-6
                     for px, py in ((x0, y0), (x1, y1)))
            if not ok:
                # the midpoint fell in a neighbour: take the tile the cut spans
                tx = int(math.floor((x0 + x1) / 16.0))
                ty = int(math.floor((y0 + y1) / 16.0))
            prev = cuts.get((tx, ty))
            if prev is None or ln > math.hypot(prev[1][0] - prev[0][0],
                                               prev[1][1] - prev[0][1]):
                cuts[(tx, ty)] = ((x0, y0), (x1, y1), (nx, ny), kerb, order)
    return cuts, runs


def snap_frame(cl, s):
    """road frame at distance s with the origin on the 8-texel grid and the
    axes turned to the nearest 45 degrees: paint laid out in this frame with
    vertices on the 8-grid costs a fixed handful of tiles."""
    j = cl.at_s(s)
    h = round(cl.h[j] / (math.pi / 4)) * (math.pi / 4)
    o = np.round(np.array([cl.x[j], cl.y[j]]) / 8.0) * 8.0
    r = np.round(np.array([math.cos(h), math.sin(h)]))
    f = np.round(np.array([math.sin(h), -math.cos(h)]))
    return o, r, f


def draw_road(sc, cl, F, style):
    """paint the road, tile by tile. `style` keys:
      tarmac (pattern), line, kerb (pattern), start (pattern), grid, chevron
      (materials); kerb_rmax, chevron_rmax; q_plain / q_kerb lattice steps;
      outside: None, or a material painted on the off-road part of every edge
               tile (a pavement); dashes: None or a material; boards: None or
               (panel, bar) materials for the braking boards.
      dirt: None, or (int9) (pattern, edge material): the tarmac of the
               centre line's dirt stretches (cl.dirt_ranges, by the tile's
               nearest centre-line distance) painted as dirt and its edge line
               as the dirt's edge (kerbs as anywhere); chevron_dirt: the
               chevrons' material there (int10: surface dirt).
    Returns tile masks: road (whole-road tiles), edge (tiles the edge cuts),
    shoulder (off-road tiles that received a kerb block or a pavement band)."""
    kw = kerb_profile(cl, style.get("kerb_rmax", 460.0))
    cuts, runs = road_edges(cl, kw, style.get("q_plain", Q_FINE),
                            style.get("q_kerb", Q_COARSE), style.get("tight_r", 0.0))
    edge = np.zeros((CELLS, CELLS), dtype=bool)
    for (tx, ty) in cuts:
        edge[ty % CELLS, tx % CELLS] = True
    road = (F.D < F.hw) & ~edge
    shoulder = np.zeros((CELLS, CELLS), dtype=bool)
    dirt = style.get("dirt")
    on_dirt = np.zeros((CELLS, CELLS), dtype=bool)
    if dirt is not None:
        for a, b in cl.dirt_ranges:
            on_dirt |= (F.s >= a) & (F.s < b)

    def dirty(tx, ty):
        return bool(on_dirt[ty % CELLS, tx % CELLS])
    tar, line, outside = [], [], []
    dtar, dline = [], []
    kerbs = []
    kerb_blocks = {}
    for (tx, ty), (P, Q, n, kerb, order) in cuts.items():
        sq = [(tx * 8.0, ty * 8.0), (tx * 8.0 + 8, ty * 8.0), (tx * 8.0 + 8, ty * 8.0 + 8),
              (tx * 8.0, ty * 8.0 + 8)]
        inside = clip_half(sq, P[0], P[1], n[0], n[1])
        if len(inside) >= 3:
            (dtar if dirty(tx, ty) else tar).append(inside)
            band = clip_half(inside, P[0] + 2 * n[0], P[1] + 2 * n[1], -n[0], -n[1])
            if len(band) >= 3:
                (dline if dirty(tx, ty) else line).append(band)
        out = clip_half(sq, P[0], P[1], -n[0], -n[1])
        if len(out) >= 3:
            if kerb:
                kerbs.append(out)
            elif style.get("outside") is not None:
                outside.append(out)
        if kerb and poly_area(out) < 22.0:
            # a sliver of kerb: back it with the whole tile behind it, so the
            # kerb never thins to nothing along a diagonal
            ax = (-1 if n[0] > 0 else 1, 0) if abs(n[0]) >= abs(n[1]) else \
                 (0, -1 if n[1] > 0 else 1)
            kerb_blocks[(tx + ax[0], ty + ax[1])] = order
    for (tx, ty), order in kerb_blocks.items():
        if (tx, ty) not in cuts and not road[ty % CELLS, tx % CELLS]:
            kerbs.append([(tx * 8.0, ty * 8.0), (tx * 8.0 + 8, ty * 8.0),
                          (tx * 8.0 + 8, ty * 8.0 + 8), (tx * 8.0, ty * 8.0 + 8)])
            shoulder[ty % CELLS, tx % CELLS] = True
    for P, Q, n, kerb, order in runs:
        mx, my = (P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2
        tin = (int(math.floor((mx + 4 * n[0]) / 8)), int(math.floor((my + 4 * n[1]) / 8)))
        tout = (int(math.floor((mx - 4 * n[0]) / 8)), int(math.floor((my - 4 * n[1]) / 8)))
        if tin not in cuts and math.hypot(Q[0] - P[0], Q[1] - P[1]) >= 8.0 - 1e-9:
            (dline if dirty(*tin) else line).append([P, Q, (Q[0] + 2 * n[0], Q[1] + 2 * n[1]),
                                                     (P[0] + 2 * n[0], P[1] + 2 * n[1])])
        if tout not in cuts and tout not in kerb_blocks:
            if kerb or style.get("outside") is not None:
                shoulder[tout[1] % CELLS, tout[0] % CELLS] = True
            if kerb:
                kerbs.append([P, Q, (Q[0] - 6 * n[0], Q[1] - 6 * n[1]),
                              (P[0] - 6 * n[0], P[1] - 6 * n[1])])
            elif style.get("outside") is not None:
                outside.append([P, Q, (Q[0] - 8 * n[0], Q[1] - 8 * n[1]),
                                (P[0] - 8 * n[0], P[1] - 8 * n[1])])
    if outside:
        sc.add_polys(style["outside"], outside)
    sc.add_polys(style["kerb"], kerbs)
    # whole-road tiles, as merged runs
    pad = np.zeros((CELLS, 1), dtype=bool)
    for mat, m, cut_polys, line_polys, line_mat in (
            (style["tarmac"], road & ~on_dirt, tar, line, style["line"]),
            (dirt[0] if dirt is not None else None, road & on_dirt, dtar, dline,
             dirt[1] if dirt is not None else None)):
        if mat is None:
            continue
        ed = np.diff(np.concatenate([pad, m, pad], axis=1).astype(np.int8), axis=1)
        ys, x0 = np.nonzero(ed == 1)
        _, x1 = np.nonzero(ed == -1)
        sc.add_polys(mat, [[(a * 8, y * 8), (b * 8, y * 8), (b * 8, y * 8 + 8),
                            (a * 8, y * 8 + 8)] for y, a, b in zip(ys, x0, x1)])
        sc.add_polys(mat, cut_polys)
        sc.add_polys(line_mat, line_polys)
    # dashed centre line on the straights (street circuits)
    if style.get("dashes") is not None:
        polys = []
        for i, p in enumerate(cl.pieces):
            if p.kind != "S" or i == 0 or p.length < 160:
                continue
            a, b = cl.piece_range(i)
            for s in np.arange(a + 40, b - 56, 32.0):
                if cl.in_split(s, pad=24.0):
                    continue                   # (int9: no dashes down the island)
                fr = snap_frame(cl, s)
                polys.append(in_frame(fr, [(-1, 0), (1, 0), (1, 16), (-1, 16)]))
        # ...and down the middle of each branch where it runs parallel (axis-
        # aligned there, B a whole number of tiles off: the same dash tiles)
        for sa, sb, sp in cl.splits:
            _u, _prof, info = TG.split_profile(sp)
            for s in np.arange(sa + info["a3"] + 8, sb - info["a3"] - 16 + 1e-6, 32.0):
                o, r, f = snap_frame(cl, s)
                for side in (-1, 1):
                    fr = (o + r * side * float(sp["B"]), r, f)
                    polys.append(in_frame(fr, [(-1, 0), (1, 0), (1, 16), (-1, 16)]))
        sc.add_polys(style["dashes"], polys)
    # corner chevrons: >> painted on the tarmac before every tight corner —
    # and (int10) on the dirt, in `chevron_dirt` (the same paint whose
    # surface is the dirt's, so a chevron never turns a dirt tile into
    # tarmac by majority: tracks_convert); int9 left them off the dirt and
    # RED MESA's Narrows lost its chevrons
    polys, dpolys = [], []
    rmax = style.get("chevron_rmax", 210.0)
    for i, p in enumerate(cl.pieces):
        prev = cl.pieces[i - 1]
        if p.kind != "A" or p.radius > rmax or prev.kind != "S" or prev.length < 150:
            continue
        a, _ = cl.piece_range(i)
        sg = p.sign
        for back in (72.0, 112.0, 176.0, 216.0):
            if back + 60 > prev.length:
                continue
            on = dpolys if (dirt is not None and style.get("chevron_dirt") is not None
                            and bool(cl.dirt[cl.at_s(a - back)])) else polys
            fr = snap_frame(cl, a - back)
            if abs(fr[1][0]) + abs(fr[1][1]) > 1.5:      # a diagonal frame
                on.append(in_frame(fr, [(-8 * sg, 0), (0, 0), (8 * sg, 8), (0, 8)]))
                on.append(in_frame(fr, [(0, 8), (8 * sg, 8), (0, 16), (-8 * sg, 16)]))
            else:
                on.append(in_frame(fr, [(-16 * sg, 0), (-8 * sg, 0), (8 * sg, 16), (0, 16)]))
                on.append(in_frame(fr, [(0, 16), (8 * sg, 16), (-8 * sg, 32), (-16 * sg, 32)]))
    if style.get("chevron") is not None:
        sc.add_polys(style["chevron"], polys)
    if dpolys:
        sc.add_polys(style["chevron_dirt"], dpolys)
    # braking boards: 3 - 2 - 1 bars on a white panel beside the road at 150,
    # 100 and 50 texels before the same corners (paint on the verge: a tile each)
    if style.get("boards") is not None:
        panels, bars, used = [], [], set()
        for i, p in enumerate(cl.pieces):
            prev = cl.pieces[i - 1]
            if p.kind != "A" or p.radius > rmax or prev.kind != "S" or prev.length < 230:
                continue
            a, _ = cl.piece_range(i)
            for nbar, back in ((3, 150.0), (2, 100.0), (1, 50.0)):
                j = cl.at_s(a - back)
                for side in (-1, 1):
                    x, y = cl.offset(side * (cl.hw[j] + 14.0), j)
                    tx, ty = int(x // 8), int(y // 8)
                    if (edge[ty, tx] or road[ty, tx] or shoulder[ty, tx]
                            or (tx, ty) in kerb_blocks or (tx, ty) in used):
                        continue
                    used.add((tx, ty))
                    x0, y0 = tx * 8.0, ty * 8.0
                    panels.append(box(x0, y0, x0 + 8, y0 + 8))
                    for b in range(nbar):
                        bars.append(box(x0 + 1 + 2 * b, y0 + 1, x0 + 2 + 2 * b, y0 + 7))
        sc.add_polys(style["boards"][0], panels)
        sc.add_polys(style["boards"][1], bars)
    # start line and the 2 x 3 staggered grid
    fr = road_frame(cl, 0.0, snap=False)
    h0 = float(cl.hw[0])
    sc.add_polys(style["start"], [in_frame(fr, [(-h0 + 2, 0), (h0 - 2, 0),
                                                (h0 - 2, 8), (-h0 + 2, 8)])])
    polys = []
    for (x, y, h) in cl.grid_slots():
        g = (np.array([x, y]), fr[1], fr[2])
        polys.append(in_frame(g, [(-7, 9), (7, 9), (7, 11), (-7, 11)]))
        polys.append(in_frame(g, [(-7, 3), (-5, 3), (-5, 9), (-7, 9)]))
        polys.append(in_frame(g, [(5, 3), (7, 3), (7, 9), (5, 9)]))
    sc.add_polys(style["grid"], polys)
    return dict(road=road, edge=edge, shoulder=shoulder & ~road & ~edge)


def save_scene(sc, path):
    """write the scene description for blender_build.py (one .npz)."""
    import json
    arrays = {}
    meta = {"world": WORLD, "mats": [[n, list(c), s] for n, c, s in sc.mats], "batches": [],
            "patterns": sorted(sc.patterns)}
    for name, a in sc.patterns.items():
        arrays["pat_" + name] = a
    stack = sorted(range(len(sc.batches)), key=lambda k: (sc.batches[k][3], k))
    for i, k in enumerate(stack):
        mat, v, t, _ = sc.batches[k]
        arrays[f"v{i}"] = v
        arrays[f"t{i}"] = t
        meta["batches"].append(mat if isinstance(mat, int) else mat[1])
    arrays["meta"] = np.frombuffer(json.dumps(meta).encode(), dtype=np.uint8)
    np.savez(path, **arrays)


def render_colours(mats):
    """one distinct RGB888 per material for the render: the BGR555 colour's
    bucket centre, nudged inside the bucket where two materials share a
    colour (so the render maps back to a material unambiguously and still
    converts to the same SNES colour)."""
    nudges = [(4, 4, 4), (1, 4, 4), (7, 4, 4), (4, 1, 4), (4, 7, 4), (4, 4, 1),
              (4, 4, 7), (1, 1, 4), (7, 7, 4)]
    seen = {}
    out = []
    for _, c, _ in mats:
        k = seen.get(c, 0)
        seen[c] = k + 1
        n = nudges[k]
        out.append(tuple((c[i] << 3) + n[i] for i in range(3)))
    return out
