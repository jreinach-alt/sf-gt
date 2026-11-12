#!/usr/bin/env python3
"""gen_fx.py — SUPERFORGE GT: the race effects, in the HUD palette (OBJ
palette 6): tyre smoke, dust, sparks and an exhaust flame, 16x16, four frames
each.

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


def flame(frame):
    """a jet to the right of the pipe mouth at (1, 8)."""
    a = pix.new(16, 16)
    length = [8, 12, 9, 13][frame]
    wob = [0, 1, 0, -1][frame]
    for x in range(length):
        t = x / (length - 1)
        half = 2.8 * (1 - t) ** 0.75 + (0.6 if x < 2 else 0)
        yc = 7.5 + wob * t * 1.2
        for y in range(16):
            d = abs(y - yc)
            if d <= half:
                k = d / max(half, 0.01)
                c = PY if (k < 0.35 and t < 0.55) else (Y if k < 0.62 and t < 0.75 else (O if t < 0.88 else R))
                a[y, 1 + x] = c
    a[7:9, 1] = W
    a[7:9, 2] = W if frame % 2 else PY
    a[5, 1] = BL
    a[10, 1] = BL
    if frame in (1, 3):                               # a shed lick of flame
        a[7 + wob, 1 + length + 1] = R
    return a


def build():
    sh = pix.Sheet(2)
    for f in range(4):
        sh.put(f"SMOKE_{f}", f, 0, puff(f, GY2, GY3, W), group="smoke")
        sh.put(f"DUST_{f}", 4 + f, 0, puff(f, DU1, DU2, GY3), group="dust")
        sh.put(f"SPARKS_{f}", f, 1, sparks(f), group="sparks")
        sh.put(f"FLAME_{f}", 4 + f, 1, flame(f), group="flame", note="jet to the right; H-flip for the other pipe")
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
