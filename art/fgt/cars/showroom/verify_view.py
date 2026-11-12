#!/usr/bin/env python3
"""verify_view.py — check show_const.project() against the real backdrop.

The projection in show_const.py is hand-written maths. This script proves it
against the interface artist's actual render (art/fgt/ui/renders/home_render.png,
768 x 672, the 3x source of the 256 x 224 `home` backdrop): the turntable's LED
ring is the brightest cyan thing in the lower half of that picture, so its
pixels are found by colour alone and compared with where project() says a
circle of radius 2.54 at z = 0.12 round the turntable centre should fall.

Prints the worst and mean distance (in 1x picture pixels) from each detected
LED pixel to the predicted ellipse, and the detected ring's bounding box
against the predicted one. Writes an overlay picture when --out is given.

    python3 verify_view.py [--out overlay.png]
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import show_const as SC  # noqa: E402

UI = SC.CARS.parent / "ui"


def ring_points(radius, z, n=720):
    cx, cy, _ = SC.HOME_TABLE
    return np.array([SC.project((cx + radius * math.cos(2 * math.pi * k / n),
                                 cy + radius * math.sin(2 * math.pi * k / n), z))
                     for k in range(n)])


def measure():
    im = np.asarray(Image.open(UI / "renders" / "home_render.png").convert("RGB")).astype(np.int32)
    k = im.shape[1] // SC.PICTURE_W
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    # the LED strip burns out to blue-white; the lit deck beside it is warm
    led = (np.minimum(np.minimum(r, g), b) > 205) & (b > r + 8)
    led[: im.shape[0] // 2] = False                   # the ring light overhead is blue-white too
    ys, xs = np.nonzero(led)
    if len(ys) < 200:
        raise SystemExit(f"verify_view: only {len(ys)} LED pixels found — detection failed")
    det = np.stack([(xs + 0.5) / k, (ys + 0.5) / k], 1)          # 1x picture coordinates
    pred = ring_points(SC.HOME_LED_RADIUS, SC.HOME_LED_Z)
    # the far half of the LED ring is hidden behind the deck: only the near
    # half shows. Distance from each detected pixel to the predicted curve:
    d = np.sqrt(((det[:, None, :] - pred[None, :, :]) ** 2).sum(-1)).min(1)
    return dict(n=len(det), worst=float(d.max()), mean=float(d.mean()),
                det_box=(det[:, 0].min(), det[:, 0].max(), det[:, 1].min(), det[:, 1].max()),
                pred_box=(pred[:, 0].min(), pred[:, 0].max(), pred[:, 1].min(), pred[:, 1].max()),
                det=det, pred=pred, k=k)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    m = measure()
    print(f"LED ring: {m['n']} pixels found in home_render.png")
    print(f"  distance to the predicted ellipse: mean {m['mean']:.2f} px, worst {m['worst']:.2f} px (1x pixels)")
    print("  detected  x %.1f..%.1f  y %.1f..%.1f" % m["det_box"])
    print("  predicted x %.1f..%.1f  y %.1f..%.1f  (whole ring; the far half is hidden)" % m["pred_box"])
    if a.out:
        k = 3
        im = Image.open(UI / "renders" / "home_render.png").convert("RGB")
        px = im.load()
        deck = ring_points(SC.HOME_TABLE_RADIUS, SC.HOME_TABLE[2])
        for pts, col in ((m["pred"], (255, 0, 0)), (deck, (255, 255, 0))):
            for x, y in pts:
                xi, yi = int(x * k), int(y * k)
                if 0 <= xi < im.size[0] and 0 <= yi < im.size[1]:
                    px[xi, yi] = col
        cx, cy = SC.project(SC.HOME_TABLE)
        for dd in range(-6, 7):
            px[int(cx * k) + dd, int(cy * k)] = (0, 255, 0)
            px[int(cx * k), int(cy * k) + dd] = (0, 255, 0)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        im.save(a.out)
        print("  overlay:", a.out)
    return 0 if m["worst"] < 1.5 else 1


if __name__ == "__main__":
    sys.exit(main())
