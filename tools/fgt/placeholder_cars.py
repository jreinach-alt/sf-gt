#!/usr/bin/env python3
"""placeholder_cars.py — SUPERFORGE GT: stand-in car frames in the real format.

Ray-casts a three-box car (body, cabin, wheels) through the same orthographic
rig the vehicle artist renders with — per-tier scale and camera depression
from tools/fgt/geometry.py, 33 yaw angles — and writes the file set of
docs/fgt/art_bible.md section 2 for ONE model:

  fgt_car<m>_t<t>.bin   33 frames x (box_w/8 * box_h/8) 4bpp tiles, row-major
  fgt_car_meta.inc      FGT_CAR_T<t>_ANCHOR_X / _ANCHOR_Y (the ground point's
                        pixel in the frame) — written only with --meta
  fgt_car_paints.bin    8 models x 16 words, then 8 x 5 alternative ramps —
                        written only with --paints

so the engine's sprite path can be built and tested before the Blender cars
land, and a model the art pipeline has not delivered still draws.

Usage: placeholder_cars.py MODEL OUTDIR [--meta] [--paints]
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry as G  # noqa: E402

SS = 3                    # supersampling per axis
W, L = G.CAR_W, G.CAR_L
# (x0, x1, y0, y1, z0, z1, kind) in the car frame: x right, y forward, z up
BOXES = [
    (-W / 2, W / 2, -L / 2, L / 2, 1.0, 3.6, "body"),
    (-W * 0.40, W * 0.40, -L * 0.27, L * 0.12, 3.6, 5.6, "cabin"),
    (-W / 2 - 0.2, -W / 2 + 1.4, L * 0.22, L * 0.42, 0.0, 2.4, "wheel"),
    (W / 2 - 1.4, W / 2 + 0.2, L * 0.22, L * 0.42, 0.0, 2.4, "wheel"),
    (-W / 2 - 0.2, -W / 2 + 1.4, -L * 0.42, -L * 0.22, 0.0, 2.4, "wheel"),
    (W / 2 - 1.4, W / 2 + 0.2, -L * 0.42, -L * 0.22, 0.0, 2.4, "wheel"),
]


def bgr(r, g, b):
    return (b << 10) | (g << 5) | r


def enc4(tile: np.ndarray) -> bytes:
    out = bytearray()
    for lo in (0, 2):
        for row in range(8):
            b0 = b1 = 0
            for col in range(8):
                v = int(tile[row, col])
                b0 = (b0 << 1) | ((v >> lo) & 1)
                b1 = (b1 << 1) | ((v >> (lo + 1)) & 1)
            out += bytes([b0, b1])
    return bytes(out)


def anchor_y(t: int) -> int:
    """The frame row of the ground point: the box bottom, less the deepest the
    car's footprint reaches below its centre at any yaw, less a 2 px margin."""
    bw, bh, body = G.TIERS[t]
    s = body / W
    dep = math.radians(G.tier_depression_deg(t))
    below = 0.5 * math.hypot(W, L) * s * math.sin(dep)
    return int(bh - 2 - math.ceil(below))


KINDS = {"body": 0, "cabin": 1, "wheel": 2}


def render(t: int, a: int) -> np.ndarray:
    """One frame as palette roles (0 = clear), vectorised over all samples."""
    bw, bh, body = G.TIERS[t]
    s = body / W                           # px per texel
    dep = math.radians(G.tier_depression_deg(t))
    yaw = math.radians(a * 360.0 / G.SPRITE_ANGLES)
    ax, ay = bw / 2.0, float(anchor_y(t))
    cd, sd = math.cos(dep), math.sin(dep)
    view = np.array([0.0, cd, -sd])        # the ray direction (down-forward)
    scr_u = np.array([0.0, sd, cd])        # screen up
    cy, sy = math.cos(yaw), math.sin(yaw)
    # world -> car: the car's nose turns to the viewer's RIGHT by +yaw
    rot = np.array([[cy, -sy, 0.0], [sy, cy, 0.0], [0.0, 0.0, 1.0]])
    d_c = rot @ view
    ys, xs = np.mgrid[0:bh * SS, 0:bw * SS]
    u = ((xs + 0.5) / SS - ax) / s
    v = (ay - (ys + 0.5) / SS) / s
    o = (u[..., None] * np.array([1.0, 0.0, 0.0]) + v[..., None] * scr_u
         - view * 60.0)
    o_c = o @ rot.T                        # (H, W, 3) ray origins, car frame
    best = np.full(u.shape, 1e9)
    col = np.zeros(u.shape, dtype=np.uint8)
    d_safe = np.where(np.abs(d_c) < 1e-9, 1e-9, d_c)
    for (x0, x1, y0, y1, z0, z1, kind) in BOXES:
        lo = np.array([x0, y0, z0])
        hi = np.array([x1, y1, z1])
        t1 = (lo - o_c) / d_safe
        t2 = (hi - o_c) / d_safe
        tn = np.minimum(t1, t2)
        tf = np.maximum(t1, t2)
        tnear = tn.max(axis=-1)
        tfar = tf.min(axis=-1)
        hit = (tnear < tfar) & (tfar > 0) & (tnear < best)
        axis = tn.argmax(axis=-1)
        sign = np.where(d_c[axis] > 0, -1.0, 1.0)      # the face normal's sign
        side = (o_c[..., 0] + d_c[0] * tnear) / (W / 2)
        if kind == "wheel":
            c = np.where((axis == 2) & (sign > 0), 14, 9)
        elif kind == "cabin":
            c = np.where((axis == 2) & (sign > 0), 4,
                         np.where((axis == 1) & (sign < 0), 7, 6))
        else:
            lamp = np.abs(side) > 0.62
            c = np.where((axis == 2) & (sign > 0), 4,
                np.where((axis == 1) & (sign < 0), np.where(lamp, 13, 2),
                np.where((axis == 1) & (sign > 0), np.where(lamp, 12, 3),
                np.where(sign < 0, 3, 2))))
        col = np.where(hit, c, col).astype(np.uint8)
        best = np.where(hit, tnear, best)
    # the drop shadow: where no box was hit and the ground point is under the car
    tg = -o_c[..., 2] / d_safe[2]
    gx = o_c[..., 0] + d_c[0] * tg
    gy = o_c[..., 1] + d_c[1] * tg
    shadow = (col == 0) & (np.abs(gx) < W / 2 + 0.8) & (np.abs(gy) < L / 2 + 0.8)
    col = np.where(shadow, 15, col).astype(np.uint8)
    # majority vote per output pixel; a pixel is drawn when a third of it hit
    blocks = col.reshape(bh, SS, bw, SS).transpose(0, 2, 1, 3).reshape(bh, bw, SS * SS)
    counts = np.stack([(blocks == k).sum(axis=-1) for k in range(16)], axis=-1)
    drawn = counts[..., 0] < SS * SS * 2 // 3
    counts_nz = counts.copy()
    counts_nz[..., 0] = -1
    return np.where(drawn, counts_nz.argmax(axis=-1), 0).astype(np.uint8)


def frames_bytes(t: int) -> bytes:
    bw, bh, _ = G.TIERS[t]
    out = bytearray()
    for a in range(G.SPRITE_UNIQUE):
        img = render(t, a)
        for ty in range(bh // 8):
            for tx in range(bw // 8):
                out += enc4(img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8])
    return bytes(out)


RAMPS = [  # eight paint ramps, dark -> light
    [(12, 2, 2), (18, 3, 3), (24, 5, 4), (29, 9, 7), (31, 18, 15)],     # red
    [(2, 5, 13), (3, 8, 19), (5, 12, 25), (9, 17, 30), (17, 24, 31)],   # blue
    [(12, 10, 1), (19, 16, 2), (26, 22, 3), (31, 28, 6), (31, 31, 17)], # yellow
    [(2, 9, 4), (3, 14, 6), (5, 20, 8), (9, 26, 12), (18, 31, 20)],     # green
    [(10, 10, 11), (16, 16, 17), (22, 22, 23), (27, 27, 28), (31, 31, 31)],  # white
    [(2, 2, 3), (4, 4, 6), (7, 7, 9), (11, 11, 14), (17, 17, 20)],      # black
    [(12, 5, 1), (19, 8, 2), (26, 12, 3), (31, 17, 5), (31, 24, 14)],   # orange
    [(8, 2, 10), (13, 4, 16), (18, 6, 22), (23, 10, 27), (28, 18, 31)], # purple
]
FIXED = {6: (4, 7, 11), 7: (9, 14, 19), 8: (20, 25, 30), 9: (2, 2, 3),
         10: (7, 7, 8), 11: (20, 20, 21), 12: (31, 31, 28), 13: (27, 3, 3),
         14: (9, 9, 10), 15: (1, 1, 2)}


def paints() -> bytes:
    out = bytearray()
    for m in range(8):
        pal = [0] * 16
        for i, c in enumerate(RAMPS[m % len(RAMPS)]):
            pal[1 + i] = bgr(*c)
        for i, c in FIXED.items():
            pal[i] = bgr(*c)
        out += b"".join(c.to_bytes(2, "little") for c in pal)
    for ramp in RAMPS:
        out += b"".join(bgr(*c).to_bytes(2, "little") for c in ramp)
    return bytes(out)


def main() -> int:
    m = int(sys.argv[1])
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for t in range(G.N_TIERS):
        (out / f"fgt_car{m}_t{t}.bin").write_bytes(frames_bytes(t))
    if "--meta" in sys.argv:
        lines = ["; GENERATED by tools/fgt/placeholder_cars.py — the ground "
                 "point's pixel in each tier's frame."]
        for t, (bw, bh, _b) in enumerate(G.TIERS):
            lines += [f"FGT_CAR_T{t}_ANCHOR_X = {bw // 2}",
                      f"FGT_CAR_T{t}_ANCHOR_Y = {anchor_y(t)}",
                      f"FGT_CAR_T{t}_BOX_W = {bw}", f"FGT_CAR_T{t}_BOX_H = {bh}"]
        (out / "fgt_car_meta.inc").write_text("\n".join(lines) + "\n")
    if "--paints" in sys.argv:
        (out / "fgt_car_paints.bin").write_bytes(paints())
    print(f"placeholder car {m}: {G.N_TIERS} tiers x {G.SPRITE_UNIQUE} angles")
    return 0


if __name__ == "__main__":
    sys.exit(main())
