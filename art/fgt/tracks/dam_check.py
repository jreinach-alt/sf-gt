#!/usr/bin/env python3
"""dam_check.py — GREYWALL DAM: no run-off, proved on the CONVERTED floor.

    python art/fgt/tracks/dam_check.py [--assets build/assets/fgt] [--png OUT.png]

The circuit's hook (docs/fgt/newtracks_spec.md D4) is that leaving the
concrete means the water or the wall, nothing in between. A tile's surface is
the plurality of its 64 texels, so the render cannot show this: the check
reads fgt_track9_map.bin and fgt_track9_flags.bin, what the race reads.

  1. the floor has no grass, sand, dirt, pit or cone tile at all;
  2. the DRIVABLE set (road, kerb, start) is one 4-connected piece;
  3. at every texel of the lap, sweeping out from the centre line to each
     side: the car's centre can reach the road's full half width (the edge
     lattice may take 2 texels: scene_core Q_COARSE) and no more than
     MAX_OVER texels past it, and what stops it is WATER or WALL;
  4. the left side (the inside of the loop) is water all the way round,
     except where a wall object stands at the edge (printed);
  5. the right side is wall all the way round except on the spillway bridge
     and the causeway (theme_dam.lap_ranges), where it is water — the ends of
     those two stretches within END_TOL texels of where the theme puts them;
  6. every WATER tile that touches the drivable set is part of a big body of
     water (no puddle a car reaches by accident), and off the bridge and the
     causeway no water lies within WALL_DEPTH texels of the road's right edge.

Exits 1 with the list of failures. Needs numpy (+ Pillow for --png).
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
import theme_dam                # noqa: E402

T = 9
ROAD, KERB, GRASS, SAND, WALL, START, PIT, DIRT, WATER, CONE = range(10)
NAMES = ["road", "kerb", "grass", "sand", "wall", "start", "pit", "dirt", "water", "cone"]
DRIVE = (ROAD, KERB, START)
LATTICE = 2.5        # the coarse edge lattice's reach (2) + the sweep's half step
MAX_OVER = 12.0      # texels past the painted edge a car's centre may get
END_TOL = 24.0       # where the right side turns from wall to water and back
WALL_DEPTH = 24.0    # solid for at least this far behind the right edge
POOL_MIN = 4000      # tiles: anything smaller touching the road is a puddle


def components(mask):
    """4-connected components of a boolean tile mask (torus): label array, sizes."""
    lab = np.zeros(mask.shape, dtype=np.int32)
    n = 0
    sizes = [0]
    H, W = mask.shape
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        lab[y0, x0] = n
        k = 0
        while stack:
            y, x = stack.pop()
            k += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = (y + dy) % H, (x + dx) % W
                if mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    stack.append((yy, xx))
        sizes.append(k)
    return lab, np.array(sizes)


def runs(flag, s):
    """[(s_from, s_to)] of the stretches of the lap where `flag` holds."""
    out = []
    n = len(flag)
    if flag.all():
        return [(float(s[0]), float(s[-1]))]
    start = int(np.nonzero(~flag)[0][0])
    i = 0
    while i < n:
        j = (start + i) % n
        if flag[j]:
            k = i
            while k < n and flag[(start + k) % n]:
                k += 1
            out.append((float(s[j]), float(s[(start + k - 1) % n])))
            i = k
        else:
            i += 1
    return out


def main():
    args = sys.argv[1:]
    assets = ROOT / "build" / "assets" / "fgt"
    if "--assets" in args:
        assets = Path(args[args.index("--assets") + 1])
    tdef = next(t for t in track_defs.TRACKS if t["id"] == T)
    cl = TG.from_def(tdef)
    m = np.frombuffer((assets / f"fgt_track{T}_map.bin").read_bytes(), np.uint8).reshape(512, 512)
    fl = np.frombuffer((assets / f"fgt_track{T}_flags.bin").read_bytes(), np.uint8)
    surf = fl[m]                                         # 512 x 512 surface codes
    fails = []
    used = np.unique(surf)
    print("surfaces on the floor:", ", ".join(f"{NAMES[s]} {int((surf == s).sum())}" for s in used))
    # 1
    bad = [NAMES[s] for s in used if s not in (ROAD, KERB, WALL, START, WATER)]
    if bad:
        fails.append(f"1: the floor has {bad} tiles")
    # 2
    drive = np.isin(surf, DRIVE)
    lab, sizes = components(drive)
    if len(sizes) != 2:
        fails.append(f"2: the drivable set is {len(sizes) - 1} pieces (sizes {sorted(sizes[1:].tolist())[:8]})")
    # 3: the sweep
    n = cl.n
    rx, ry = np.cos(cl.h), np.sin(cl.h)
    reach = np.zeros((2, n))
    stop = np.zeros((2, n), dtype=np.int32)
    for k, sd in enumerate((-1.0, 1.0)):
        alive = np.ones(n, dtype=bool)
        d = 0.0
        while alive.any():
            d += 0.5
            x = (cl.x + rx * sd * d).astype(np.int64) % 4096
            y = (cl.y + ry * sd * d).astype(np.int64) % 4096
            sv = surf[y >> 3, x >> 3]
            hit = alive & ~np.isin(sv, DRIVE)
            reach[k, hit] = d
            stop[k, hit] = sv[hit]
            alive &= ~hit
            if d > 80:
                fails.append("3: a sweep found no edge within 80 texels")
                break
    lr = theme_dam.lap_ranges(cl)
    names = ("left", "right")
    for k in (0, 1):
        short = reach[k] < cl.hw - LATTICE
        over = reach[k] - cl.hw > MAX_OVER
        other = ~np.isin(stop[k], (WATER, WALL))
        print(f"{names[k]:5s}: reach past the painted edge {(reach[k] - cl.hw).min():+.1f} .. "
              f"{(reach[k] - cl.hw).max():+.1f} texels (mean {(reach[k] - cl.hw).mean():+.2f}); "
              f"stopped by water on {int((stop[k] == WATER).sum())} samples, wall on {int((stop[k] == WALL).sum())}")
        if short.any():
            fails.append(f"3: the {names[k]} side is narrower than the road at s = "
                         f"{[round(a) for a, b in runs(short, cl.s)][:10]}")
        if over.any():
            fails.append(f"3: the {names[k]} side lets the car more than {MAX_OVER} past the edge at s = "
                         f"{[round(a) for a, b in runs(over, cl.s)][:10]}")
        if other.any():
            fails.append(f"3: the {names[k]} side ends on something that is not water or wall at s = "
                         f"{[round(a) for a, b in runs(other, cl.s)][:10]}")
    # 4
    lw = runs(stop[0] == WALL, cl.s)
    print(f"left : wall objects at the edge on {len(lw)} stretches: "
          + ", ".join(f"{a:.0f}..{b:.0f}" for a, b in lw))
    # 5
    rw = runs(stop[1] == WATER, cl.s)
    print("right: water on " + ", ".join(f"{a:.0f}..{b:.0f}" for a, b in rw)
          + f"   (theme: bridge {lr['bridge'][0] % cl.length:.0f}..{lr['bridge'][1]:.0f}, "
            f"causeway {lr['causeway'][0]:.0f}..{lr['causeway'][1]:.0f})")
    want = [(lr["bridge"][0] % cl.length, lr["bridge"][1] % cl.length),
            (lr["causeway"][0] % cl.length, lr["causeway"][1] % cl.length)]

    def near(a, b):
        return abs((a - b + cl.length / 2) % cl.length - cl.length / 2) <= END_TOL
    for a, b in rw:
        if not any(near(a, wa) and near(b, wb) for wa, wb in want):
            fails.append(f"5: water on the right from s = {a:.0f} to {b:.0f} is not the bridge or the causeway")
    for wa, wb in want:
        if not any(near(a, wa) and near(b, wb) for a, b in rw):
            fails.append(f"5: no water on the right from s = {wa:.0f} to {wb:.0f}")
    # 6
    water = surf == WATER
    wl, wsz = components(water)
    touch = np.zeros_like(drive)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            touch |= np.roll(np.roll(drive, dy, 0), dx, 1)
    pools = np.unique(wl[touch & water])
    small = [int(wsz[p]) for p in pools if wsz[p] < POOL_MIN]
    print(f"water: {len(wsz) - 1} bodies, sizes {sorted(wsz[1:].tolist(), reverse=True)[:6]} tiles; "
          f"{len(pools)} touch the road")
    if small:
        fails.append(f"6: {len(small)} puddles touch the road (sizes {small[:8]} tiles)")
    dry = np.ones(n, dtype=bool)
    for wa, wb in want:
        dry &= ~(((cl.s - (wa - END_TOL)) % cl.length) < ((wb - wa) % cl.length + 2 * END_TOL))
    leak = np.zeros(n, dtype=bool)
    for d in np.arange(0.0, WALL_DEPTH + 0.1, 2.0):
        x = (cl.x + rx * (reach[1] + d)).astype(np.int64) % 4096
        y = (cl.y + ry * (reach[1] + d)).astype(np.int64) % 4096
        leak |= dry & (surf[y >> 3, x >> 3] == WATER)
    if leak.any():
        fails.append(f"6: water within {WALL_DEPTH:.0f} texels behind the right edge, off the bridge and the causeway, at s = "
                     f"{[round(a) for a, b in runs(leak, cl.s)][:10]}")
    if "--png" in args:
        from PIL import Image
        col = np.array([(168, 176, 184), (240, 192, 32), (0, 255, 0), (255, 0, 255), (72, 76, 84),
                        (255, 255, 255), (255, 0, 0), (255, 0, 0), (24, 72, 120), (255, 128, 0)], np.uint8)
        Image.fromarray(col[surf]).resize((1024, 1024), Image.NEAREST).save(args[args.index("--png") + 1])
    if fails:
        print("dam_check: FAIL")
        for f in fails:
            print("  " + f)
        return 1
    print(f"dam_check: OK — {n} samples of the lap, both sides; no run-off anywhere")
    return 0


if __name__ == "__main__":
    sys.exit(main())
