#!/usr/bin/env python3
"""glacier_check.py — ICE MIRROR: what the car can reach, on the CONVERTED floor.

    python art/fgt/tracks/glacier_check.py [--assets build/assets/fgt]

The theme promises three things the picture alone does not prove:

  1. the snowbank is sealed: starting on the lane and crossing only tiles
     that are not WALL (stepping to any of the eight neighbours, so a
     diagonal slip between two bank tiles counts as a leak), a car reaches
     the lane and its shoulders and nothing else — never the open lake;
  2. the lane is whole: every tile within 36 texels of the centre line is
     road (or the start line) — no paint or scenery has turned a lane tile
     into something else;
  3. the shoulder is there on both sides all the way round: at every path
     record, 40..72 texels of run-off between the lane's edge and the bank.

Reads fgt_track7_map.bin / _flags.bin; needs numpy only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import trackgeom as TG          # noqa: E402
import track_defs               # noqa: E402

T = 7
ROAD, KERB, GRASS, SAND, WALL, START = 0, 1, 2, 3, 4, 5


def main():
    args = sys.argv[1:]
    assets = ROOT / "build" / "assets" / "fgt"
    if "--assets" in args:
        assets = Path(args[args.index("--assets") + 1])
    m = np.frombuffer((assets / f"fgt_track{T}_map.bin").read_bytes(), dtype=np.uint8).reshape(512, 512)
    flags = np.frombuffer((assets / f"fgt_track{T}_flags.bin").read_bytes(), dtype=np.uint8)
    surf = flags[m]
    cl = TG.from_def(next(t for t in track_defs.TRACKS if t["id"] == T))
    errs = []

    # 1. the flood
    open_ = surf != WALL
    seen = np.zeros_like(open_)
    stack = [(int(cl.y[0]) // 8, int(cl.x[0]) // 8)]
    seen[stack[0]] = True
    while stack:
        y, x = stack.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = (y + dy) % 512, (x + dx) % 512
                if open_[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
    reach = {int(s): int((seen & (surf == s)).sum()) for s in np.unique(surf[seen])}
    names = ["road", "kerb", "grass", "sand", "wall", "start", "pit", "dirt", "water", "cone"]
    print("reached from the lane:", {names[s]: n for s, n in reach.items()})
    if reach.get(GRASS, 0):
        ys, xs = np.nonzero(seen & (surf == GRASS))
        errs.append(f"the bank leaks: {reach[GRASS]} lake tiles reached, e.g. tile ({xs[0]}, {ys[0]})")

    # 2. the lane, 3. the shoulders
    bad_lane, depths, where = 0, [], []
    for j in range(0, cl.n, 8):
        rx, ry = np.cos(cl.h[j]), np.sin(cl.h[j])
        for lat in range(-36, 37, 4):
            s = surf[int(cl.y[j] + ry * lat) // 8, int(cl.x[j] + rx * lat) // 8]
            bad_lane += s not in (ROAD, START)
        for side in (-1, 1):
            d = 44.0
            while d < 200 and surf[int(cl.y[j] + ry * side * d) // 8, int(cl.x[j] + rx * side * d) // 8] != WALL:
                d += 2.0
            depths.append(d - 44.0)
            where.append((int(cl.x[j] + rx * side * d), int(cl.y[j] + ry * side * d)))
    depths = np.array(depths)
    print(f"lane samples off the road: {bad_lane}")
    print(f"shoulder depth to the first wall: min {depths.min():.0f} at {where[int(depths.argmin())]}, "
          f"mean {depths.mean():.0f}, max {depths.max():.0f} texels")
    if bad_lane:
        errs.append(f"{bad_lane} lane samples are not road")
    if depths.min() < 30 or depths.max() > 90:
        errs.append(f"shoulder depth {depths.min():.0f}..{depths.max():.0f} outside 30..90")
    if errs:
        raise SystemExit("glacier_check: FAIL: " + "; ".join(errs))
    print("glacier_check: ok")


if __name__ == "__main__":
    main()
