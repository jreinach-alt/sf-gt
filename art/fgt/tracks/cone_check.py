#!/usr/bin/env python3
"""cone_check.py — SUPERFORGE GT, RUNWAY 27: no car crosses a cone wall untouched.

    python art/fgt/tracks/cone_check.py [-t 6] [--assets build/assets/fgt]
                                        [--steps 8,7,6,5,4,3,2,1] [--png OUT.png]

Reads the CONVERTED floor (fgt_track<t>_map.bin + _flags.bin: a cone is a map
cell whose tile's surface is 9) and the track's definition, and proves the
spec's rule (docs/fgt/newtracks_spec.md D1/A5): through every corner, and for
LEAD - TRIM texels of straight either side of it, both edges of the corridor
are a wall of cones that a car cannot cross without a hit, at any of 16
headings.

THE MODEL is the engine's knock test: the car is three points — its centre and
one PROBE (5) texels to its left and right, across its heading — and it moves
in a straight line, `step` texels a tick; a tick is a hit when any of the
three points is on a cone cell. A CROSSING is a stretch of such a line that
takes the centre from at least EDGE (8) texels inside the cone line (the
centre line offset by the corridor's half width) to at least EDGE outside it,
or back, all of it beside a walled stretch of the lap. A crossing LEAKS at a
step when some tick phase crosses it with no hit. Lines are laid every DQ
(0.5) texels across each heading and sampled every DT (0.5) texels; every
tick phase of every step is tried.

Exit status 0: no leak at any step asked for. 1: leaks (listed, and drawn with
--png). Needs numpy + Pillow; no Blender, no emulator.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import trackgeom as TG          # noqa: E402
import track_defs               # noqa: E402

CELLS = 512
SURF_CONE = 9
LEAD = 120.0         # the spec's wall: this far along the straight either side of a corner
TRIM = 16.0          # ...less this at either end (a car may round the wall's end)
PROBE = 5.0          # the knock test's side points
EDGE = 8.0           # a crossing goes from this far inside the cone line to this far outside
REACH = 20.0         # hits this far before/after the crossing's own stretch count
DQ = 0.5
DT = 0.5
HEADINGS = 16


def load_cones(assets, t):
    m = np.frombuffer((assets / f"fgt_track{t}_map.bin").read_bytes(), np.uint8)
    f = np.frombuffer((assets / f"fgt_track{t}_flags.bin").read_bytes(), np.uint8)
    return (f[m] == SURF_CONE).reshape(CELLS, CELLS)


def tile_fields(cl):
    """per tile centre: distance to the centre line, and the lap distance of
    the nearest centre-line sample."""
    idx = np.arange(0, cl.n, 2)
    cx, cy = cl.x[idx], cl.y[idx]
    g = np.arange(CELLS) * 8.0 + 4.0
    D = np.empty((CELLS, CELLS), dtype=np.float32)
    S = np.empty((CELLS, CELLS), dtype=np.float32)
    dx2 = (g[:, None] - cx[None, :]) ** 2
    ar = np.arange(CELLS)
    for j in range(CELLS):
        d2 = dx2 + ((g[j] - cy) ** 2)[None, :]
        k = d2.argmin(axis=1)
        D[j] = np.sqrt(d2[ar, k])
        S[j] = cl.s[idx[k]]
    return D, S


def corner_ranges(cl, lead):
    out = []
    for i, p in enumerate(cl.pieces):
        if p.kind == "A":
            a, b = cl.piece_range(i)
            out.append((a - lead, b + lead, p.vertex))
    return out


def bilinear(A, x, y):
    gx = np.clip(x / 8.0 - 0.5, 0, CELLS - 1.001)
    gy = np.clip(y / 8.0 - 0.5, 0, CELLS - 1.001)
    x0 = gx.astype(np.int32)
    y0 = gy.astype(np.int32)
    fx = (gx - x0).astype(np.float32)
    fy = (gy - y0).astype(np.float32)
    return (A[y0, x0] * (1 - fx) * (1 - fy) + A[y0, x0 + 1] * fx * (1 - fy)
            + A[y0 + 1, x0] * (1 - fx) * fy + A[y0 + 1, x0 + 1] * fx * fy)


def check(cl, cone, steps, lead=LEAD - TRIM, log=print):
    """-> list of leaks: dict(step, heading_deg, x, y, corner)."""
    half = float(cl.hw[0])
    D, S = tile_fields(cl)
    L = cl.length
    leaks = []
    n_cross = 0
    for a, b, vertex in corner_ranges(cl, lead):
        zone = (((S - a) % L) < (b - a)) & (D < half + 40.0)
        ys, xs = np.nonzero(zone)
        if not len(ys):
            continue
        cx = (xs.min() + xs.max() + 1) * 4.0
        cy = (ys.min() + ys.max() + 1) * 4.0
        rb = math.hypot((xs.max() - xs.min() + 1) * 4.0, (ys.max() - ys.min() + 1) * 4.0) + 32.0
        q = np.arange(-rb, rb, DQ)
        tt = np.arange(-rb, rb, DT)
        for k in range(HEADINGS):
            th = k * 2 * math.pi / HEADINGS
            fx, fy = math.sin(th), -math.cos(th)
            rx, ry = math.cos(th), math.sin(th)
            X = (cx + q[:, None] * rx + tt[None, :] * fx).astype(np.float32)
            Y = (cy + q[:, None] * ry + tt[None, :] * fy).astype(np.float32)
            ok = (X >= 8) & (X < 4088) & (Y >= 8) & (Y < 4088)
            Xc, Yc = np.clip(X, 8, 4087), np.clip(Y, 8, 4087)
            Ds = bilinear(D, Xc, Yc)
            Ds[~ok] = 0.0
            lab = np.where(Ds <= half - EDGE, 0, np.where(Ds >= half + EDGE, 2, 1)).astype(np.int8)
            mid = lab == 1
            if not mid.any():
                continue
            # the middle runs, line by line: start/end where `mid` changes
            pad = np.zeros((len(q), 1), dtype=bool)
            dm = np.diff(np.concatenate([pad, mid, pad], axis=1).astype(np.int8), axis=1)
            rl, rs = np.nonzero(dm == 1)                 # run start (first mid sample)
            _, re = np.nonzero(dm == -1)                 # one past the last
            keep = (rs > 0) & (re < len(tt))
            rl, rs, re = rl[keep], rs[keep], re[keep]
            before = lab[rl, rs - 1]
            after = lab[rl, re]
            cross = (before != after)                    # 0|2 or 2|0: the line is crossed
            # ...all of it beside the walled stretch
            zs = zone[(Yc.astype(np.int32) >> 3), (Xc.astype(np.int32) >> 3)] & ok
            cz = np.cumsum(np.concatenate([np.zeros((len(q), 1), np.int32),
                                           (mid & ~zs).astype(np.int32)], axis=1), axis=1)
            cross &= (cz[rl, re] - cz[rl, rs]) == 0
            rl, rs, re = rl[cross], rs[cross], re[cross]
            if not len(rl):
                continue
            n_cross += len(rl)
            # the hits: any of the three points on a cone
            band = (Ds > half - EDGE - REACH - 8) & (Ds < half + EDGE + REACH + 8) & ok
            bl, bt = np.nonzero(band)
            hx, hy = Xc[bl, bt], Yc[bl, bt]
            hit = cone[hy.astype(np.int32) >> 3, hx.astype(np.int32) >> 3]
            for sg in (-1.0, 1.0):
                px = np.clip(hx + sg * PROBE * rx, 0, 4095).astype(np.int32)
                py = np.clip(hy + sg * PROBE * ry, 0, 4095).astype(np.int32)
                hit |= cone[py >> 3, px >> 3]
            hl, ht = bl[hit], bt[hit]
            # each hit belongs to the crossing(s) whose stretch, REACH wider, holds it
            W = int(round(REACH / DT))
            NT = len(tt) + 4 * W
            starts = rl.astype(np.int64) * NT + rs
            order = np.argsort(starts)
            starts, rl_o, rs_o, re_o = starts[order], rl[order], rs[order], re[order]
            pos = hl.astype(np.int64) * NT + ht
            j = np.searchsorted(starts, pos + W, side="right") - 1
            pairs_r, pairs_t = [], []
            for jj in (j, j - 1):
                v = (jj >= 0)
                jc = np.clip(jj, 0, len(starts) - 1)
                v &= (rl_o[jc] == hl) & (ht >= rs_o[jc] - W) & (ht < re_o[jc] + W)
                pairs_r.append(jc[v])
                pairs_t.append(ht[v])
            pr = np.concatenate(pairs_r)
            pt = np.concatenate(pairs_t)
            for step in steps:
                K = int(round(step / DT))
                cov = np.zeros((len(starts), K), dtype=bool)
                cov[pr, pt % K] = True
                bad = np.nonzero(~cov.all(axis=1))[0]
                for r in bad[:2000]:
                    m = (rs_o[r] + re_o[r]) // 2
                    leaks.append(dict(step=step, heading=k * 360.0 / HEADINGS, corner=int(vertex),
                                      x=float(X[rl_o[r], m]), y=float(Y[rl_o[r], m])))
    log(f"cone_check: {n_cross} crossings tried")
    return leaks


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-t", "--track", type=int, default=6)
    ap.add_argument("--assets", type=Path, default=ROOT / "build" / "assets" / "fgt")
    ap.add_argument("--steps", default="8,7,6,5,4,3,2,1",
                    help="texels a tick to try (the speed byte's ceiling is 7.97)")
    ap.add_argument("--png", type=Path, help="draw the cones and the leaks, 1 px = 4 texels")
    a = ap.parse_args()
    tdef = next(t for t in track_defs.TRACKS if t["id"] == a.track)
    cl = TG.from_def(tdef)
    cone = load_cones(a.assets, a.track)
    steps = [float(s) for s in a.steps.split(",")]
    leaks = check(cl, cone, steps)
    if a.png:
        from PIL import Image
        im = np.full((1024, 1024, 3), 150, dtype=np.uint8)
        im[np.kron(cone, np.ones((2, 2), dtype=bool))] = (240, 120, 20)
        for lk in leaks:
            im[int(lk["y"]) // 4, int(lk["x"]) // 4] = (255, 0, 255)
        Image.fromarray(im).save(a.png)
    print(f"cone_check: track {a.track} {tdef['name']}: {int(cone.sum())} cones, "
          f"{len(leaks)} leaks at steps {a.steps}")
    by = {}
    for lk in leaks:
        by.setdefault((lk["corner"], lk["step"], lk["heading"]), []).append(lk)
    for (c, st, hd), v in sorted(by.items())[:60]:
        print(f"  corner {c}: step {st:g}, heading {hd:5.1f}: {len(v)} lines, e.g. "
              f"({v[0]['x']:.1f}, {v[0]['y']:.1f})")
    return 1 if leaks else 0


if __name__ == "__main__":
    sys.exit(main())
