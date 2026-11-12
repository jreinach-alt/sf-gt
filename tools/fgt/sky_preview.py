#!/usr/bin/env python3
"""sky_preview.py — SUPERFORGE GT: a theme's CONVERTED sky in the race frame.

    sky_preview.py [--themes 0 5 ...] [--headings 0 90 180 270]
                   [--assets build/assets/fgt] [--out art/fgt/sky/preview]
                   [--tracks DIR] [--stock]

It decodes build/assets/fgt/fgt_sky<t>_{chr,map,pal,grad,backdrop}.bin — the
bytes the ROM will carry, not the source PNG — and renders the frame with
tools/fgt/preview.py's camera and floor code.

Two things differ from calling preview.py --sky directly, both following the
art bible rather than preview.py's shortcut:

  * the gradient is added to the BACKDROP in the sky band and to the FLOOR
    below it, and the panorama (BG2) is drawn opaque on top, outside colour
    math. preview.py adds the gradient over the panorama as well, which a
    dark silhouette against a glowing horizon cannot survive (--stock shows
    that reading for comparison);
  * the far layer (lines 0..47) turns at half the near layer's rate.

The floor is the theme's converted track if --tracks DIR holds
fgt_track<t>_{map,tiles,pal}.bin (the camera stands on racing-line record
--point; files are then named sky<t>_..._track.png), otherwise a flat test
floor in the theme's ground colour (grad<t>.json "ground") with a road
through it.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry as G  # noqa: E402
import preview as P  # noqa: E402
import sky_convert as SC  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def ex(c):
    return tuple((int(v) << 3) | (int(v) >> 2) for v in c)


def bgr(c):
    return int(c[0]) | (int(c[1]) << 5) | (int(c[2]) << 10)


def test_floor(ground):
    """A flat floor in the theme's ground colour: a faint 32-texel checker so
    distance reads, and a 48-texel road every 1024 texels both ways."""
    g = np.array(ground, dtype=np.int32)
    g2 = np.clip(g + np.array([1, 1, 0]), 0, 31)
    road, line, kerb = (7, 7, 8), (27, 27, 26), (24, 8, 6)
    cg = np.zeros(256, dtype=np.uint16)
    for i, c in enumerate((g, g2, road, line, kerb)):
        cg[P.FLOOR_PAL_BASE + i] = bgr(c)
    tiles = np.zeros((256, 8, 8), dtype=np.uint8)
    for i in range(5):
        tiles[i] = P.FLOOR_PAL_BASE + i
    tiles[5] = P.FLOOR_PAL_BASE + 2                 # road with a centre dash
    tiles[5][:, 3:5] = P.FLOOR_PAL_BASE + 3
    yy, xx = np.mgrid[0:512, 0:512]
    m = (((xx // 4) + (yy // 4)) & 1).astype(np.uint8)          # checker of 32-texel squares
    for axis, other in ((xx, yy), (yy, xx)):
        d = (axis - 256 + 3) % 128                  # road centred on texel 2048 (+ k*1024)
        m[d < 6] = 2
        m[(d == 6) | (d == 127)] = 4
        m[(d == 3) & ((other // 2) % 2 == 0) & (m == 2)] = 5
    return m, tiles, cg


def load_floor(t, spec, tracks, point=0):
    """-> (map, tiles, cgram, kind, (x, y)). On a converted track the camera
    stands on racing-line record `point` (8 B each: x u16, y u16, ...)."""
    if tracks:
        f = [tracks / f"fgt_track{t}_{k}.bin" for k in ("map", "tiles", "pal")]
        if all(p.exists() for p in f):
            m = np.frombuffer(f[0].read_bytes(), dtype=np.uint8).reshape(512, 512)
            tl = np.frombuffer(f[1].read_bytes(), dtype=np.uint8).reshape(256, 8, 8)
            xy = (2048.0, 2048.0)
            path = tracks / f"fgt_track{t}_path.bin"
            if path.exists():
                rec = np.frombuffer(path.read_bytes(), dtype="<u2").reshape(-1, 4)
                xy = (float(rec[point % len(rec), 0]), float(rec[point % len(rec), 1]))
            return m, tl, P.load_cgram(f[2]), "track", xy
    m, tl, cg = test_floor(spec.get("ground", (6, 10, 6)))
    return m, tl, cg, "test floor", (2048.0, 2048.0)


def frame(t, heading, assets, floor, stock=False, x=2048.0, y=2048.0):
    pano = SC.decode(t, assets)
    grad = (assets / f"fgt_sky{t}_grad.bin").read_bytes()
    w = int.from_bytes((assets / f"fgt_sky{t}_backdrop.bin").read_bytes(), "little")
    backdrop = ex((w & 31, (w >> 5) & 31, (w >> 10) & 31))
    m, tl, cg = floor
    if stock:
        return P.render(m, tl, cg, x, y, heading, sky=Image.fromarray(pano, "RGBA"),
                        grad=grad, backdrop=backdrop)
    img = np.asarray(P.render(m, tl, cg, x, y, heading, sky=None, grad=grad,
                              backdrop=backdrop)).copy()
    near = int(round((heading % 360.0) / 360.0 * 1024.0)) % 512
    far = int(round((heading % 360.0) / 360.0 * 512.0)) % 512
    view = np.concatenate([np.roll(pano[:G.SKY_SPLIT], -far, axis=1),
                           np.roll(pano[G.SKY_SPLIT:], -near, axis=1)])[:, :256]
    op = view[..., 3:4] > 127
    img[:G.SEAM] = np.where(op, view[..., :3], img[:G.SEAM])
    return Image.fromarray(img, "RGB")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--themes", type=int, nargs="*")
    ap.add_argument("--headings", type=float, nargs="*", default=[0, 90, 180, 270])
    ap.add_argument("--assets", type=Path, default=ROOT / "build/assets/fgt")
    ap.add_argument("--src", type=Path, default=ROOT / "art/fgt/sky")
    ap.add_argument("--out", type=Path, default=ROOT / "art/fgt/sky/preview")
    ap.add_argument("--tracks", type=Path,
                    help="directory of converted tracks (fgt_track<t>_*.bin) to stand on")
    ap.add_argument("--point", type=int, default=0,
                    help="with --tracks: the racing-line record the camera stands on")
    ap.add_argument("--stock", action="store_true",
                    help="composite the way preview.py --sky does (for comparison)")
    ap.add_argument("--scale", type=int, default=2)
    a = ap.parse_args()
    themes = a.themes if a.themes else [t for t in range(SC.N_THEMES)
                                        if (a.assets / f"fgt_sky{t}_chr.bin").exists()]
    a.out.mkdir(parents=True, exist_ok=True)
    tops = {}                                # heading -> [(theme, top of the frame)]
    for t in themes:
        spec = json.loads((a.src / f"grad{t}.json").read_text())
        m, tl, cg, kind, (x, y) = load_floor(t, spec, a.tracks, a.point)
        suffix = ("_track" if kind == "track" else "") + ("_stock" if a.stock else "")
        shots = []
        for h in a.headings:
            img = frame(t, h, a.assets, (m, tl, cg), stock=a.stock, x=x, y=y)
            img.save(a.out / f"sky{t}_h{int(h):03d}{suffix}.png")
            shots.append(img)
            if kind != "track" and not a.stock:
                tops.setdefault(int(h), []).append((t, img.crop((0, 0, 256, 120))))
        n = len(shots)
        cols = 2 if n > 1 else 1
        rows = (n + cols - 1) // cols
        s = a.scale
        sheet = Image.new("RGB", (cols * 256 * s + (cols - 1) * 4, rows * 224 * s + (rows - 1) * 4), (40, 40, 40))
        for i, img in enumerate(shots):
            big = img.resize((256 * s, 224 * s), Image.NEAREST)
            sheet.paste(big, ((i % cols) * (256 * s + 4), (i // cols) * (224 * s + 4)))
        sheet.save(a.out / f"sky{t}_sheet{suffix}.png")
        print(f"sky{t}: {n} frames over the {kind} -> {a.out}/sky{t}_sheet{suffix}.png")
    if len(themes) > 1:
        # every theme side by side, the top 120 lines of the frame, per heading
        s = a.scale
        for h, crops in tops.items():
            sheet = Image.new("RGB", (2 * 256 * s + 4, 3 * 120 * s + 8), (40, 40, 40))
            for t, crop in crops:
                sheet.paste(crop.resize((256 * s, 120 * s), Image.NEAREST),
                            ((t % 2) * (256 * s + 4), (t // 2) * (120 * s + 4)))
            sheet.save(a.out / f"overview_h{h:03d}.png")
        print(f"overviews -> {a.out}/overview_h*.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
