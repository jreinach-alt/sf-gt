#!/usr/bin/env python3
"""plot_layouts.py — quick look at the centre lines (no Blender, no render).

    python art/fgt/tracks/plot_layouts.py OUTDIR [track ids...]

Draws each circuit's road ribbon at 1/4 scale with the control points
numbered, and prints length, direction, the tightest non-consecutive gap,
radii and the rule check. A layout tool: use it while editing track_defs.py.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "tools" / "fgt"))
import trackgeom as TG       # noqa: E402
import track_defs            # noqa: E402

A_LAT, A_BRAKE = 0.065, 0.08


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    ids = [int(a) for a in sys.argv[2:]] or [t["id"] for t in track_defs.TRACKS]
    S = 4
    for t in track_defs.TRACKS:
        if t["id"] not in ids:
            continue
        im = Image.new("RGB", (4096 // S, 4096 // S), (40, 90, 40))
        d = ImageDraw.Draw(im)
        for g in range(0, 4096, 512):
            d.line([(g // S, 0), (g // S, 4096 // S)], fill=(50, 100, 50))
            d.line([(0, g // S), (4096 // S, g // S)], fill=(50, 100, 50))
        pts = t["pts"]
        try:
            cl = TG.from_def(t)
        except TG.TrackError as e:
            print(t["id"], t["name"], "BUILD FAIL:", e)
            d.line([(x / S, y / S) for x, y, r in pts + [pts[0]]], fill=(255, 0, 0))
            for i, (x, y, r) in enumerate(pts):
                d.text((x / S + 4, y / S), str(i), fill=(255, 255, 0))
            im.save(out / f"layout{t['id']}.png")
            continue
        lx, ly = cl.offset(-cl.hw)
        rx, ry = cl.offset(cl.hw)
        for i in range(0, cl.n, 4):
            j = (i + 4) % cl.n
            d.polygon([(lx[i] / S, ly[i] / S), (lx[j] / S, ly[j] / S),
                       (rx[j] / S, ry[j] / S), (rx[i] / S, ry[i] / S)],
                      fill=(90, 90, 100))
        for i in range(0, cl.n, 200):
            d.ellipse([cl.x[i] / S - 2, cl.y[i] / S - 2,
                       cl.x[i] / S + 2, cl.y[i] / S + 2], fill=(255, 255, 255))
        d.ellipse([cl.x[0] / S - 5, cl.y[0] / S - 5, cl.x[0] / S + 5, cl.y[0] / S + 5],
                  fill=(255, 0, 0))
        d.line([(cl.x[0] / S, cl.y[0] / S), (cl.x[80] / S, cl.y[80] / S)],
               fill=(255, 255, 0), width=3)
        for i, (x, y, r) in enumerate(pts):
            d.text((x / S + 4, y / S), str(i), fill=(255, 255, 0))
        try:
            gap = cl.validate()
            msg = "OK"
        except TG.TrackError as e:
            gap = cl.min_spacing()[0]
            msg = str(e)
        radii = sorted(set(int(p.radius) for p in cl.pieces if p.kind == "A"))
        straights = sorted((int(p.length) for p in cl.pieces if p.kind == "S"),
                           reverse=True)[:5]
        v = TG.speed_profile(cl, A_LAT, A_BRAKE)
        print(f"{t['id']} {t['name']}: L={cl.length:.0f} "
              f"{'cw' if cl.clockwise else 'ccw'} gap={gap:.0f} "
              f"start_straight={cl.start_straight:.0f} radii={radii} "
              f"straights={straights} v(cap 6) avg={np.minimum(v, 6).mean():.2f} "
              f"min={v.min():.2f} :: {msg}")
        im.save(out / f"layout{t['id']}.png")


if __name__ == "__main__":
    main()
