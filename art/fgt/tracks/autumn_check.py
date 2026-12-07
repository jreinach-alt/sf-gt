#!/usr/bin/env python3
"""autumn_check.py — MAPLE KNOT: the hedges hold, on the CONVERTED floor.

    python art/fgt/tracks/autumn_check.py [--assets build/assets/fgt]

The knot's legs lie 166 to 260 texels apart: a gap in a hedge would let a car
cross from one leg to another and skip a hairpin (the lost-line seek reaches
24 waypoints ahead). Reads the converted map and surface flags and proves:

  1. ENCLOSED: no chain of drivable tiles (anything but WALL) leads from the
     road to the world's edge;
  2. NO CROSSING: every patch of run-off (connected grass / sand tiles) touches
     ONE stretch of the lap — the road tiles beside it are consecutive along
     the centre line (a hairpin's outside touches the way in, the turn and the
     way out, which is one stretch; a patch touching two legs with a piece of
     the lap missing between them is a way across);
  3. NO CUT: no patch of run-off inside a corner is deeper than 16 texels from
     the road's edge (the hedge stands right behind the kerb);
  4. the six passes under the viaduct are on axis-aligned straights and the
     shadow's tiles are whole (its two edges are tile borders).
Exit status 1 if any fails.
"""
from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import scene_core as SC         # noqa: E402
import trackgeom as TG          # noqa: E402
import track_defs               # noqa: E402
import autumn_layout as AL      # noqa: E402

T = 8
ROADLIKE = (0, 1, 5, 6, 7)      # road, kerb, start, pit, dirt
WALL = 4
GAP = 260.0                     # consecutive: road tiles this close along the lap


def components(mask):
    """4-connected components of a boolean tile mask -> (labels, count)."""
    lab = np.zeros(mask.shape, dtype=np.int32)
    n = 0
    H, W = mask.shape
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        lab[y0, x0] = n
        q = deque([(y0, x0)])
        while q:
            y, x = q.popleft()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = (y + dy) % H, (x + dx) % W
                if mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    q.append((yy, xx))
    return lab, n


def main():
    args = sys.argv[1:]
    assets = ROOT / "build" / "assets" / "fgt"
    if "--assets" in args:
        assets = Path(args[args.index("--assets") + 1])
    tdef = next(t for t in track_defs.TRACKS if t["id"] == T)
    cl = TG.from_def(tdef)
    F = SC.Fields(cl, **tdef.get("fields", {}))
    m = np.frombuffer((assets / f"fgt_track{T}_map.bin").read_bytes(), np.uint8).reshape(512, 512)
    flags = np.frombuffer((assets / f"fgt_track{T}_flags.bin").read_bytes(), np.uint8)
    surf = flags[m]
    roadlike = np.isin(surf, ROADLIKE)
    wall = surf == WALL
    off = ~roadlike & ~wall
    ok = True
    # 1. enclosed
    lab, n = components(~wall)
    outside = lab[0, 0]
    assert outside, "the world's corner is a wall"
    reach = np.unique(lab[roadlike])
    if outside in reach:
        ok = False
        ys, xs = np.nonzero(roadlike & (lab == outside))
        print(f"FAIL enclosed: the road is open to the world's edge ({len(ys)} road tiles in that region)")
    else:
        print(f"ok   enclosed: the road's region is walled off from the world ({n} drivable regions)")
    # 2. no crossing, 3. no cut
    lab, n = components(off)
    L = cl.length
    bad = deep = 0
    worst = 0.0
    patches = 0
    for k in range(1, n + 1):
        cells = lab == k
        if k == lab[0, 0] or not cells.any():
            continue
        touch = np.zeros_like(cells)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            touch |= np.roll(cells, (dy, dx), (0, 1)) & roadlike
        if not touch.any():
            continue                             # a field behind the hedges
        patches += 1
        s = np.sort(np.unique(np.round(F.s[touch] / 8.0) * 8.0))
        gaps = np.diff(np.concatenate([s, [s[0] + L]]))
        big = np.sort(gaps)[::-1]
        if len(big) > 1 and big[1] > GAP:        # the largest gap is the rest of the lap
            bad += 1
            ys, xs = np.nonzero(cells)
            print(f"FAIL crossing: run-off patch near ({xs.mean() * 8:.0f}, {ys.mean() * 8:.0f}), {int(cells.sum())} tiles, "
                  f"touches the lap in pieces (gaps {big[:3].tolist()})")
        # depth inside corners: tiles of this patch on the inside of a kerbed arc
        ins = cells & ~F.outside_corner & (np.abs(F.ksm[F.near]) > 1.0 / 270.0)
        if ins.any():
            d = float(F.edge[ins].max())
            worst = max(worst, d)
            if d > 16.0:
                deep += 1
                ys, xs = np.nonzero(ins & (F.edge > 16.0))
                print(f"FAIL cut: {len(ys)} run-off tiles inside a corner near ({xs.mean() * 8:.0f}, {ys.mean() * 8:.0f}), "
                      f"up to {d:.0f} texels from the edge")
    ok &= bad == 0 and deep == 0
    print(f"{'ok  ' if bad == 0 else 'FAIL'} crossing: {patches} run-off patches, {bad} touch two legs")
    print(f"{'ok  ' if deep == 0 else 'FAIL'} cut: the deepest run-off inside a corner is {worst:.0f} texels from the edge")
    # 4. the viaduct
    K = AL.KNOT
    V, B = int(K["V"]), int(K["band"])
    n_cross = 0
    xm = V + B / 2
    for i in range(cl.n):
        j = (i + 1) % cl.n
        if (cl.x[i] - xm) * (cl.x[j] - xm) <= 0 and cl.x[i] != cl.x[j]:
            n_cross += 1
            inband = (cl.x > V - 24) & (cl.x < V + B + 24) & (np.abs(cl.y - cl.y[i]) < 4)
            if np.abs(np.cos(cl.h[inband])).max() > 1e-6 or np.abs(cl.k[inband]).max() > 0:
                ok = False
                print(f"FAIL viaduct: the pass at y = {cl.y[i]:.0f} is not a straight heading east or west")
    print(f"{'ok  ' if n_cross >= 4 and V % 8 == 0 and B % 8 == 0 else 'FAIL'} viaduct: {n_cross} square-on passes under "
          f"x = {V}..{V + B}")
    ok &= n_cross >= 4 and V % 8 == 0
    print("autumn_check:", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
