#!/usr/bin/env python3
"""placeholder_track.py — SUPERFORGE GT: a stand-in circuit in the real format.

Emits the full `fgt_track<t>_*` file set (docs/fgt/art_bible.md section 3) for
a simple smooth loop, so the engine can be built, driven and tested before the
track artist's rendered circuits land — and so a missing art drop never blocks
a build. The picture is deliberately plain: four flat materials at a 4-texel
grain, which is exactly 4^4 = 256 possible tiles, so no quantiser is needed.

Usage: placeholder_track.py TRACK_ID OUTDIR
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W = 4096
CELL = 4                   # material grain, texels
GRID = W // CELL           # 1024
FLOOR_BASE = 48            # CGRAM index of the first floor colour

GRASS, ROAD, KERB, LINE = 0, 1, 2, 3
# surface codes (art bible): 0 road, 1 kerb, 2 grass, 5 start line
SURF = {GRASS: 2, ROAD: 0, KERB: 1, LINE: 0}

# control points of the loop, texels (clockwise seen from above)
SHAPES = {
    0: [(2048, 600), (2900, 640), (3400, 1000), (3460, 1700), (3000, 2100),
        (3300, 2700), (3100, 3350), (2300, 3500), (1700, 3150), (1150, 3400),
        (640, 2950), (700, 2200), (1150, 1750), (760, 1250), (1000, 760)],
}


def bgr(r, g, b):
    return (b << 10) | (g << 5) | r


PALETTE = [bgr(6, 17, 7), bgr(8, 20, 8),        # grass a/b
           bgr(11, 11, 12), bgr(12, 12, 13),    # road a/b
           bgr(26, 5, 5), bgr(28, 28, 28),      # kerb red / white
           bgr(30, 30, 30), bgr(29, 26, 6)]     # line white / yellow


def catmull(points, per=64):
    pts = np.array(points, dtype=np.float64)
    n = len(pts)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for s in range(per):
            t = s / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t
                              + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return np.array(out)


def resample(curve, step):
    """Points every `step` texels along the closed curve."""
    seg = np.diff(np.vstack([curve, curve[:1]]), axis=0)
    d = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(d)])
    total = cum[-1]
    n = int(total // step)
    out = []
    for i in range(n):
        s = i * total / n
        j = int(np.searchsorted(cum, s, side="right") - 1)
        f = (s - cum[j]) / d[j]
        out.append(curve[j] + seg[j] * f)
    return np.array(out), total


def main() -> int:
    tid = int(sys.argv[1])
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    curve = catmull(SHAPES[tid % len(SHAPES)])
    # start the loop mid-way along the first span, which is a straight
    path, total = resample(np.roll(curve, -32, axis=0), 48.0)

    # ---- material grid: kerb band, then road, then the centre dashes ------
    img = Image.new("L", (GRID, GRID), GRASS)
    dr = ImageDraw.Draw(img)
    loop = [(float(x) / CELL, float(y) / CELL) for x, y in curve] + \
           [(float(curve[0][0]) / CELL, float(curve[0][1]) / CELL)]
    dr.line(loop, fill=KERB, width=15, joint="curve")
    dr.line(loop, fill=ROAD, width=12, joint="curve")
    for i in range(0, len(path), 2):
        x, y = path[i] / CELL
        dr.rectangle([x - 0.5, y - 0.5, x + 0.5, y + 0.5], fill=LINE)
    mat = np.asarray(img, dtype=np.uint8)

    # ---- tiles: id = m(tl) + 4 m(tr) + 16 m(bl) + 64 m(br) ----------------
    m = mat.reshape(512, 2, 512, 2)
    ids = (m[:, 0, :, 0] + 4 * m[:, 0, :, 1]
           + 16 * m[:, 1, :, 0] + 64 * m[:, 1, :, 1]).astype(np.uint8)
    tiles = np.zeros((256, 8, 8), dtype=np.uint8)
    flags = bytearray(256)
    yy, xx = np.mgrid[0:4, 0:4]
    chk = ((xx + yy) & 1)
    for t in range(256):
        quad = [(t >> s) & 3 for s in (0, 2, 4, 6)]
        for q, mm in enumerate(quad):
            oy, ox = (q >> 1) * 4, (q & 1) * 4
            if mm == GRASS:
                px = FLOOR_BASE + chk
            elif mm == ROAD:
                px = FLOOR_BASE + 2 + ((xx * 3 + yy) % 7 == 0)
            elif mm == KERB:
                px = np.full((4, 4), FLOOR_BASE + 4 + (q in (0, 3)))
            else:
                px = np.full((4, 4), FLOOR_BASE + 6)
            tiles[t, oy:oy + 4, ox:ox + 4] = px
        # majority surface; road wins ties so the kerb edge stays drivable
        surf = [SURF[q] for q in quad]
        flags[t] = max(set(surf), key=lambda s: (surf.count(s), -s))

    (out / f"fgt_track{tid}_map.bin").write_bytes(ids.tobytes())
    (out / f"fgt_track{tid}_tiles.bin").write_bytes(tiles.tobytes())
    pal = PALETTE + [0] * (80 - len(PALETTE))
    (out / f"fgt_track{tid}_pal.bin").write_bytes(
        b"".join(c.to_bytes(2, "little") for c in pal))
    (out / f"fgt_track{tid}_flags.bin").write_bytes(bytes(flags))

    # ---- the racing line ---------------------------------------------------
    n = len(path)
    nxt = np.roll(path, -1, axis=0)
    d = nxt - path
    head = (np.degrees(np.arctan2(d[:, 0], -d[:, 1])) % 360.0)
    hb = np.round(head / 360.0 * 256.0).astype(int) % 256
    turn = np.abs(((np.roll(head, -3) - head + 180) % 360) - 180)   # deg / 144 tex
    rec = bytearray()
    for i in range(n):
        ahead = max(turn[(i + k) % n] for k in range(6))
        spd = int(max(96, min(255, 255 - ahead * 5.0)))
        rec += int(round(path[i][0])).to_bytes(2, "little")
        rec += int(round(path[i][1])).to_bytes(2, "little")
        rec += bytes([int(hb[i]), spd, 24, 1 if ahead > 12 else 0])
    (out / f"fgt_track{tid}_path.bin").write_bytes(bytes(rec))

    # ---- grid, meta, minimap ----------------------------------------------
    meta = [f"; GENERATED by tools/fgt/placeholder_track.py — track {tid}",
            f"FGT_TRACK{tid}_PATH_N = {n}",
            f"FGT_TRACK{tid}_LAPS = 3",
            f"FGT_TRACK{tid}_LENGTH = {int(total)}"]
    fwd = d[0] / np.hypot(*d[0])
    right = np.array([-fwd[1], fwd[0]])
    for g in range(6):
        p = path[0] - fwd * (40 + 26 * g) + right * (9 if g % 2 else -9)
        meta += [f"FGT_TRACK{tid}_GRID{g}_X = {int(round(p[0]))}",
                 f"FGT_TRACK{tid}_GRID{g}_Y = {int(round(p[1]))}",
                 f"FGT_TRACK{tid}_GRID{g}_HEADING = {int(hb[0])}"]
    # (new tracks) the per-layout parameter block (tracks_convert.py
    # layout_params): a stand-in is its own circuit, the stock reach, no flags
    meta += [f"FGT_TRACK{tid}_CIRCUIT = {5 if tid == 11 else tid}",
             f"FGT_TRACK{tid}_REACH = 40", f"FGT_TRACK{tid}_LFLAGS = 0",
             f"FGT_TRACK{tid}_PHYS = 0", f"FGT_TRACK{tid}_PLAIN = 0",
             f"FGT_TRACK{tid}_CONES = 0"]
    (out / f"fgt_track{tid}_meta.inc").write_text("\n".join(meta) + "\n")

    mini = Image.new("L", (64, 64), 0)
    ImageDraw.Draw(mini).line([(x / 64.0, y / 64.0) for x, y in curve]
                              + [(curve[0][0] / 64.0, curve[0][1] / 64.0)],
                              fill=1, width=2)
    mp = np.asarray(mini, dtype=np.uint8)
    chr_ = bytearray()
    for ty in range(8):
        for tx in range(8):
            for row in range(8):
                bits = 0
                for col in range(8):
                    bits = (bits << 1) | int(mp[ty * 8 + row, tx * 8 + col])
                chr_ += bytes([bits, 0])
    (out / f"fgt_track{tid}_mini.bin").write_bytes(bytes(chr_))
    print(f"placeholder track {tid}: {int(total)} texels, {n} path points")
    return 0


if __name__ == "__main__":
    sys.exit(main())
