#!/usr/bin/env python3
"""gen_fx.py — SUPERFORGE GT: the race effects, in the HUD palette (OBJ
palette 6): tyre smoke, dust, sparks and a knocked traffic cone (RUNWAY 27;
it took the unused exhaust flame's cells), 16x16, four frames each.

The art bible shares these with the vehicle artist ("whoever lands first").
These are the interface artist's set, drawn to prove that the shared palette
(uipal.HUD) carries smoke, dust and fire as well as the HUD — if the vehicle
artist's Blender-animated set lands, it replaces this one tile for tile (same
sheet format, same names).

Soft things have no outline: their edges are an ordered dither that thins as
the puff ages. Writes art/fgt/ui/src/fx.png + fx.json (a 16-tile-wide sheet;
frames of one effect are consecutive 16x16 cells).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pix    # noqa: E402
import uipal  # noqa: E402

GY1, GY2, GY3, W = 2, 3, 4, 5
RD, R, O, Y, PY = 6, 7, 8, 9, 10
DU1, DU2, BL = 13, 14, 15
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0


def puff(frame, dark, mid, light):
    """a rounded cloud that swells, rises and thins over four frames."""
    a = pix.new(16, 16)
    yy, xx = np.mgrid[0:16, 0:16].astype(float)
    r = 3.2 + frame * 1.15
    cx, cy = 7.5, 10.0 - frame * 1.0
    lobes = [(0.0, 0.05, 1.0), (-0.62, 0.30, 0.70), (0.64, 0.22, 0.66), (0.12, -0.50, 0.70), (-0.35, -0.30, 0.6)]
    dens = np.zeros((16, 16))
    for (ox, oy, k) in lobes:
        d = np.hypot(xx - (cx + ox * r), yy - (cy + oy * r)) / (r * k)
        dens = np.maximum(dens, np.clip(1.25 - d * d, 0, 1))
    dens *= 1.0 - 0.16 * frame
    th = np.tile(BAYER, (4, 4))
    on = dens > th * (0.35 + 0.22 * frame)
    # soft shading: light from the upper left, the tones meeting in a dither
    v = dens * 0.45 + (cy - yy) / r * 0.33 + (cx - xx) / r * 0.14 + (th - 0.5) * 0.22
    a[on] = mid
    a[on & (v > 0.50)] = light
    a[on & (v < 0.12)] = dark
    return a


def sparks(frame):
    a = pix.new(16, 16)
    cols = [(W, PY), (PY, Y), (Y, O), (O, R)][frame]
    angles = [-2.6, -2.0, -1.45, -0.9, -0.35, 0.3, 3.2]
    for i, ang in enumerate(angles):
        if frame == 3 and i % 2:
            continue                                   # half of them have burnt out
        rad = 2.0 + frame * 2.1 + (i % 3) * 0.5
        x = 7.5 + math.cos(ang) * rad
        y = 9.0 + math.sin(ang) * rad + frame * frame * 0.35     # they fall
        tx = x - math.cos(ang) * 1.4
        ty = y - math.sin(ang) * 1.4
        for (px, py, c) in ((tx, ty, cols[1]), (x, y, cols[0])):
            ix, iy = int(round(px)), int(round(py))
            if 0 <= ix < 16 and 0 <= iy < 16:
                a[iy, ix] = c
    if frame == 0:
        pix.grid(a, 6, 7, [".w.", "www", ".w."], {"w": W})
    return a


def cone(frame):
    """(new tracks, RUNWAY 27) a knocked traffic cone, seen from the chase
    camera: struck and tipping, spinning in the air, over its top and
    shrinking, then small and breaking up as it falls away. The engine plays
    the four frames at a knocked cone's place (docs/fgt/newtracks_spec.md D1).
    These are the cells the exhaust FLAME had: nothing drew it."""
    big = pix.new(32, 32)
    ang = math.radians([38.0, 105.0, 190.0, 262.0][frame])       # clockwise from upright
    k = [1.0, 0.95, 0.80, 0.58][frame]                          # scale
    ca, sa = math.cos(ang), math.sin(ang)
    H, WB = 11.0 * k, 4.4 * k                                   # height, half width at the base
    for y in range(32):
        for x in range(32):
            dx, dy = x - 15.5, y - 15.5
            u = dx * ca + dy * sa                               # across the cone
            v = (dx * sa - dy * ca) / H + 0.42                  # 0 at the base .. 1 at the tip
            c = 0
            if -0.20 <= v < 0.0 and abs(u) <= WB + 1.0 * k:
                c = 1                                           # the black base slab
            elif 0.0 <= v <= 1.0 and abs(u) <= WB * (1.0 - v) + 0.55:
                c = O
                if 0.40 <= v < 0.60:
                    c = W                                       # the white collar
                elif u > WB * (1.0 - v) * 0.50:
                    c = R                                       # the side away from the light
                elif u < -(WB * (1.0 - v) - 0.6) and v < 0.8:
                    c = Y                                       # the lit edge
            if c and frame == 3 and (x + y) % 2:
                c = 0                                           # breaking up
            big[y, x] = c
    ys, xs = np.nonzero(big)
    bx, by = (xs.min() + xs.max() + 1) // 2, (ys.min() + ys.max() + 1) // 2
    assert xs.max() - xs.min() < 16 and ys.max() - ys.min() < 16, frame
    rise = [2, -1, -2, 1][frame]                                # up, over the top, and down again
    x0 = bx - 8
    y0 = min(max(by - 8 - rise, ys.max() - 15), ys.min())
    a = big[y0:y0 + 16, x0:x0 + 16].copy()
    if frame == 0:                                              # the knock: a spark at its foot
        a[15, 1] = W
        a[14, 0] = Y
    return a


def build():
    sh = pix.Sheet(2)
    for f in range(4):
        sh.put(f"SMOKE_{f}", f, 0, puff(f, GY2, GY3, W), group="smoke")
        sh.put(f"DUST_{f}", 4 + f, 0, puff(f, DU1, DU2, GY3), group="dust")
        sh.put(f"SPARKS_{f}", f, 1, sparks(f), group="sparks")
        sh.put(f"CONE_{f}", 4 + f, 1, cone(f), group="cone",
               note="a knocked cone tumbling (RUNWAY 27); the four cells the unused exhaust FLAME had")
    return sh


def main() -> int:
    sh = build()
    out = HERE / "src"
    out.mkdir(exist_ok=True)
    pix.save_indexed(sh.a, uipal.flat(uipal.HUD), out / "fx.png")
    pix.save_json({"sprites": sh.names}, out / "fx.json")
    print(f"wrote {out / 'fx.png'} ({len(sh.names)} frames)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
