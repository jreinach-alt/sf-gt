#!/usr/bin/env python3
"""fx_pixelate.py — SUPERFORGE GT: effect data frames -> indexed sprite strips.

Reads the frames fx_render.py wrote (R = sunlight, G = material id, B = ambient
occlusion) and writes

    art/fgt/cars/fx_palette.json          the 16-colour effects palette
    art/fgt/cars/frames/fx_<name>.png     4 frames of 16 x 16 side by side, indexed

The palette is OBJ palette 6, which the HUD sprites share. Its sixteen colours
are the ones the interface artist landed first (art/fgt/ui/uipal.py, HUD):
adopting them — rather than inventing a second set — is what lets smoke, dust,
sparks, flame and the HUD all sit in one palette. They are restated here so
this directory builds on its own; if the HUD palette changes, change it here
too (cars_convert.py --check will not notice; the engine loads one of the two
identical files).

Pixels are decided as for the cars: the material id picks the RAMP, the
brightness picks the step. Nothing is colour-matched.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
FX_PX, FX_SS, FX_FRAMES = 16, 16, 4
NAMES = ["flame", "smoke", "dust", "sparks"]

PALETTE = [
    (0, 0, 0),          # 0  transparent
    (8, 8, 8),          # 1  black
    (57, 57, 74),       # 2  grey dark        smoke shade
    (123, 123, 140),    # 3  grey mid         smoke
    (189, 189, 206),    # 4  grey light       smoke lit
    (247, 247, 247),    # 5  white            smoke top, spark head
    (115, 16, 16),      # 6  dark red
    (239, 33, 33),      # 7  red              flame fringe
    (247, 132, 24),     # 8  orange           flame, cooling spark
    (247, 214, 33),     # 9  yellow           flame, spark
    (255, 247, 156),    # 10 pale yellow      flame core, dust glint
    (8, 82, 33),        # 11 dark green       (HUD)
    (41, 222, 74),      # 12 green            (HUD)
    (140, 107, 66),     # 13 dust dark
    (206, 173, 123),    # 14 dust light
    (57, 156, 247),     # 15 blue             (HUD)
]

# material id -> (palette ramp dark..light, brightness thresholds between steps)
SUN, SKY = 1.02, 0.22
RAMPS = {
    1: ([2, 3, 4, 5], [0.06, 0.30, 0.62]),        # smoke
    2: ([13, 14, 10], [0.34, 0.80]),              # dust
    3: ([7], []), 4: ([8], []), 5: ([9], []), 6: ([10], []),    # flame layers
    7: ([5], []), 8: ([9], []), 9: ([8], []),                    # spark head / mid / tail
}
COVER = {"flame": 0.45, "smoke": 0.5, "dust": 0.5, "sparks": 0.22}
# where the engine should pin each effect (sprite pixel, x then y)
PINS = {"flame": [8, 2], "smoke": [8, 14], "dust": [8, 14], "sparks": [8, 13]}


def snapped(c):
    return tuple(((v >> 3) << 3) | (v >> 5) for v in c)


def block(a, ss):
    h, w = a.shape[0] // ss, a.shape[1] // ss
    return a.reshape(h, ss, w, ss).transpose(0, 2, 1, 3).reshape(h, w, ss * ss)


def frame(raw, cover, prefer_front=False):
    lum = block(SUN * raw[..., 0].astype(np.float32) / 255
                + SKY * raw[..., 2].astype(np.float32) / 255, FX_SS)
    ids = block(raw[..., 1], FX_SS)
    n = FX_SS * FX_SS
    keys = sorted(RAMPS)
    counts = np.stack([(ids == k).sum(-1) for k in keys], -1)
    filled = counts.sum(-1) / n >= cover
    win = np.array(keys)[counts.argmax(-1)]
    out = np.zeros(win.shape, np.uint8)
    for k, (ramp, thr) in RAMPS.items():
        m = ids == k
        mean = (lum * m).sum(-1) / np.maximum(m.sum(-1), 1)
        step = np.digitize(mean, thr) if thr else np.zeros(win.shape, int)
        out = np.where(win == k, np.array(ramp, np.uint8)[step], out)
    return np.where(filled, out, 0).astype(np.uint8)


def main(work=None):
    work = Path(work) if work else HERE.parents[2] / "build" / "fgt_cars_work"
    pal = [snapped(c) for c in PALETTE]
    assert pal == [tuple(c) for c in PALETTE], "PALETTE entries must be SNES colours"
    doc = {
        "about": "SUPERFORGE GT effects palette = OBJ palette 6, shared with the HUD "
                 "sprites (same sixteen colours as art/fgt/ui/uipal.py HUD). Index 0 "
                 "is transparent. RGB888, already SNES 5-bit. Written by fx_pixelate.py.",
        "colours": [list(c) for c in pal],
        "effects": {n: {"file": f"frames/fx_{n}.png", "frames": FX_FRAMES,
                        "size": [FX_PX, FX_PX], "pin": PINS[n]} for n in NAMES},
        "pin_note": "pin = the sprite pixel to place on the effect's source: the "
                    "exhaust tip for flame (it streams down the screen), the ground "
                    "under the tyre for smoke and dust, the scrape point for sparks.",
    }
    (HERE / "fx_palette.json").write_text(json.dumps(doc, indent=1) + "\n")
    flat = [v for c in pal for v in c]
    for name in NAMES:
        strip = np.zeros((FX_PX, FX_PX * FX_FRAMES), np.uint8)
        for f in range(FX_FRAMES):
            raw = np.asarray(Image.open(work / f"fx_{name}_f{f}.png").convert("RGB"))
            img = frame(raw, COVER[name])
            if not img.any():
                raise SystemExit(f"fx_pixelate: {name} frame {f} came out empty")
            strip[:, f * FX_PX:(f + 1) * FX_PX] = img
        im = Image.fromarray(strip, "P")
        im.putpalette(flat)
        (HERE / "frames").mkdir(exist_ok=True)
        im.save(HERE / "frames" / f"fx_{name}.png", transparency=0, optimize=False)
        print(f"  fx_{name}.png  colours used: {sorted(set(strip.flatten().tolist()) - {0})}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
