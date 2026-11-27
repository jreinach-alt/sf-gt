#!/usr/bin/env python3
"""preview.py — SUPERFORGE GT: a software rendering of the race view.

What the SNES will draw, computed in numpy from the same assets and the same
camera (tools/fgt/geometry.py), so an artist can see a track, a horizon or a
car in the real frame before the ROM exists. It is a PREVIEW, not the oracle:
the engine's own emulator screenshots are the ground truth once it runs.

    python3 tools/fgt/preview.py --map track0_map.bin --tiles track0_tiles.bin \
        --pal track0_pal.bin --x 2048 --y 2048 --heading 0 -o shot.png \
        [--sky sky.png] [--grad grad.bin] [--car car.png] [--scale 3]

  --map     262144 B, 512x512 tile ids, row-major (row 0 = north)
  --tiles   16384 B, 256 Mode 7 tiles, 64 B each, one byte per pixel = CGRAM index
  --pal     BGR555 words for CGRAM FLOOR_PAL_BASE.. (the floor's 80 colours);
            a 512-B file is taken as the whole CGRAM instead
  --x --y   world position of the PLAYER CAR's ground point (texels)
  --heading camera heading in degrees, 0 = north (-y), clockwise positive
  --sky     a 512 x SEAM RGBA image: the horizon panorama (transparent = sky)
  --grad    224*3 B: per-scanline fixed-colour add, R G B each 0..31
  --car     an RGBA sprite pasted with its bottom-centre ANCHOR on the car line
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry as G  # noqa: E402

FLOOR_PAL_BASE = 48       # CGRAM index of the floor palette's first colour
FLOOR_PAL_COLORS = 80


def bgr555_to_rgb(words: np.ndarray) -> np.ndarray:
    r = words & 31
    g = (words >> 5) & 31
    b = (words >> 10) & 31
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint16)
    return ((rgb << 3) | (rgb >> 2)).astype(np.uint8)


def load_cgram(pal_path: Path) -> np.ndarray:
    raw = np.frombuffer(pal_path.read_bytes(), dtype="<u2")
    cg = np.zeros(256, dtype=np.uint16)
    if raw.size == 256:
        cg[:] = raw
    else:
        cg[FLOOR_PAL_BASE:FLOOR_PAL_BASE + raw.size] = raw
    return cg


def render(map_ids, tiles, cgram, x, y, heading_deg, sky=None, grad=None,
           car=None, backdrop=(0, 0, 0)):
    """Return a 224x256x3 uint8 frame."""
    rgb_lut = bgr555_to_rgb(cgram)
    frame = np.zeros((G.SCREEN_H, G.SCREEN_W, 3), dtype=np.uint8)
    frame[:G.SEAM] = backdrop
    th = math.radians(heading_deg)
    fx, fy = math.sin(th), -math.cos(th)      # forward
    rx, ry = math.cos(th), math.sin(th)       # right
    # the camera's ground point sits CAR_FWD behind the car
    cx = x - fx * G.CAR_FWD
    cy = y - fy * G.CAR_FWD
    sx = np.arange(G.SCREEN_W) - 128.0
    for sy in range(G.SEAM, G.SCREEN_H):
        v = G.drawn_fwd(sy)                 # (the pair-shared rows as drawn)
        s = G.drawn_scale(sy)
        wx = cx + fx * v + rx * sx * s
        wy = cy + fy * v + ry * sx * s
        ix = np.floor(wx).astype(np.int64) % G.WORLD_PX
        iy = np.floor(wy).astype(np.int64) % G.WORLD_PX
        tid = map_ids[iy >> 3, ix >> 3]
        pix = tiles[tid, iy & 7, ix & 7]
        frame[sy] = rgb_lut[pix]
    # The PPU adds the fixed colour to the BACKDROP and to BG1 (the floor), not
    # to BG2: the gradient goes on first, and the panorama is pasted over it.
    if grad is not None:
        g = np.frombuffer(grad, dtype=np.uint8).reshape(G.SCREEN_H, 3).astype(np.uint16)
        add = ((g << 3) | (g >> 2))[:, None, :]
        frame = np.minimum(frame.astype(np.uint16) + add, 255).astype(np.uint8)
    if sky is not None:
        # 512 px of panorama per half turn: one full turn scrolls it twice
        shift = int(round((heading_deg % 360.0) / 360.0 * 1024.0)) % 512
        pano = np.roll(np.asarray(sky.convert("RGBA")), -shift, axis=1)[:G.SEAM, :256]
        a = pano[..., 3:4] > 127
        frame[:G.SEAM] = np.where(a, pano[..., :3], frame[:G.SEAM])
    img = Image.fromarray(frame, "RGB")
    if car is not None:
        car = car.convert("RGBA")
        img.paste(car, (128 - car.width // 2, G.CAR_LINE + 4 - car.height), car)
    return img


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", type=Path, required=True)
    ap.add_argument("--tiles", type=Path, required=True)
    ap.add_argument("--pal", type=Path, required=True)
    ap.add_argument("--x", type=float, default=2048)
    ap.add_argument("--y", type=float, default=2048)
    ap.add_argument("--heading", type=float, default=0)
    ap.add_argument("--sky", type=Path)
    ap.add_argument("--grad", type=Path)
    ap.add_argument("--car", type=Path)
    ap.add_argument("--backdrop", default="0,0,0")
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("-o", "--out", type=Path, required=True)
    a = ap.parse_args()
    map_ids = np.frombuffer(a.map.read_bytes(), dtype=np.uint8).reshape(512, 512)
    tiles = np.frombuffer(a.tiles.read_bytes(), dtype=np.uint8).reshape(256, 8, 8)
    cgram = load_cgram(a.pal)
    img = render(map_ids, tiles, cgram, a.x, a.y, a.heading,
                 sky=Image.open(a.sky) if a.sky else None,
                 grad=a.grad.read_bytes() if a.grad else None,
                 car=Image.open(a.car) if a.car else None,
                 backdrop=tuple(int(c) for c in a.backdrop.split(",")))
    if a.scale > 1:
        img = img.resize((img.width * a.scale, img.height * a.scale), Image.NEAREST)
    img.save(a.out)
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
