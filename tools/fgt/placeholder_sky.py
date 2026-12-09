#!/usr/bin/env python3
"""placeholder_sky.py — SUPERFORGE GT: a stand-in horizon in the real format.

Emits the `fgt_sky<t>_*` file set (docs/fgt/art_bible.md section 4) for a
plain two-layer silhouette and a simple gradient, so the engine builds and
renders before the background artist's panoramas land.

Usage: placeholder_sky.py THEME_ID OUTDIR
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

W, H = 512, 96
SPLIT = 48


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


def main() -> int:
    tid = int(sys.argv[1])
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1000 + tid)
    img = np.zeros((H, W), dtype=np.uint8)          # palette index, 0 = clear
    pal_of = np.ones((H // 8, W // 8), dtype=np.uint8)   # BG palette 1 or 2
    x = np.arange(W)
    # far layer (lines 24..47): a low ridge, palette 1
    ridge = 40 + 5 * np.sin(2 * math.pi * x / 256 + tid) \
        + 3 * np.sin(2 * math.pi * x / 64 + 2 * tid)
    for xx in range(W):
        img[int(ridge[xx]):SPLIT, xx] = 1
    # near layer (lines 48..95): hills, palette 2; the bottom rows = far ground
    hill = 70 + 9 * np.sin(2 * math.pi * x / 512 * 3 + tid) \
        + 4 * np.sin(2 * math.pi * x / 128 + 1)
    img[SPLIT:, :] = 1                                 # behind the hills: ridge colour
    for xx in range(W):
        img[int(hill[xx]):H, xx] = 2
        img[88:H, xx] = 3
    pal_of[SPLIT // 8:, :] = 2
    # quantise to whole 8x8 tiles with dedupe
    tiles = {bytes(64): 0}
    chr_ = bytearray(32)
    mp = np.zeros((12, 64), dtype=np.uint16)
    for ty in range(12):
        for tx in range(64):
            t = img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            key = t.tobytes()
            if key not in tiles:
                tiles[key] = len(tiles)
                chr_ += enc4(t)
            mp[ty, tx] = tiles[key] | (int(pal_of[ty, tx]) << 10)
    assert len(tiles) <= 224, len(tiles)
    hue = [(8, 14, 24), (10, 18, 12), (4, 4, 12), (22, 12, 6), (20, 10, 16), (12, 12, 14)][tid % 6]
    p1 = [0, bgr(*[max(0, c - 4) for c in hue])] + [0] * 14
    p2 = [0, bgr(*[max(0, c - 4) for c in hue]), bgr(*[max(0, c - 8) for c in hue]),
          bgr(7, 13, 7)] + [0] * 12
    (out / f"fgt_sky{tid}_chr.bin").write_bytes(bytes(chr_))
    (out / f"fgt_sky{tid}_map.bin").write_bytes(mp.astype("<u2").tobytes())
    (out / f"fgt_sky{tid}_pal.bin").write_bytes(
        b"".join(c.to_bytes(2, "little") for c in p1 + p2))
    grad = bytearray()
    for y in range(224):
        if y < 96:
            k = y / 95.0
            rgb = (int(2 + 16 * k), int(4 + 14 * k), int(10 + 10 * k))
        else:
            k = max(0.0, 1.0 - (y - 96) / 40.0) ** 2
            rgb = (int(18 * k), int(18 * k), int(20 * k))
        grad += bytes(rgb)
    (out / f"fgt_sky{tid}_grad.bin").write_bytes(bytes(grad))
    # CGADSUB per line (sky_convert.py add_haze): no seam haze — add, BG1 +
    # backdrop on every line, the picture the static register used to give
    (out / f"fgt_sky{tid}_math.bin").write_bytes(bytes([(1 << 5) | (1 << 0)] * 224))
    (out / f"fgt_sky{tid}_backdrop.bin").write_bytes(bgr(2, 4, 10).to_bytes(2, "little"))
    print(f"placeholder sky {tid}: {len(tiles)} tiles")
    return 0


if __name__ == "__main__":
    sys.exit(main())
