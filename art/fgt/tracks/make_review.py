#!/usr/bin/env python3
"""make_review.py — SUPERFORGE GT tracks: the review material.

    python art/fgt/tracks/make_review.py [track ids...] [--assets build/assets/fgt]

From the CONVERTED assets (the quantised map, tiles and palette — what the
console will draw, not the source render), per track t:

    art/fgt/tracks/track<t>_overview.png   512 x 512: the whole world, the
                                           racing line coloured by advised
                                           speed, the start line and grid
    art/fgt/tracks/shots/track<t>_<nn>_<what>.png
                                           tools/fgt/preview.py screenshots
                                           (256 x 224) from points on the lap
    art/fgt/tracks/track<t>_sheet.png      the screenshots on one sheet, 2x

The screenshots are the judgement: a track is judged in the frame.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import geometry as G            # noqa: E402
import preview                  # noqa: E402
import trackgeom as TG          # noqa: E402
import track_defs               # noqa: E402
import tracks_convert as TC     # noqa: E402


def load_assets(assets, t):
    m = np.frombuffer((assets / f"fgt_track{t}_map.bin").read_bytes(), np.uint8).reshape(G.WORLD_TILES, G.WORLD_TILES)
    tl = np.frombuffer((assets / f"fgt_track{t}_tiles.bin").read_bytes(), np.uint8).reshape(256, 8, 8)
    cg = preview.load_cgram(assets / f"fgt_track{t}_pal.bin")
    return m, tl, cg


def world_image(m, tl, cg):
    """the quantised world as RGB, 4096 x 4096."""
    lut = preview.bgr555_to_rgb(cg)
    px = tl[m]                                   # (512, 512, 8, 8)
    px = px.transpose(0, 2, 1, 3).reshape(G.WORLD_PX, G.WORLD_PX)
    return lut[px]


def views(cl):
    """(label, s, heading offset in degrees, lateral offset) around the lap:
    the grid, both kinds of straight, the tightest corner (entry, a look into
    it, apex, exit), the longest corner, the quickest change of direction,
    and four evenly spaced points with the camera off the racing line."""
    arcs = [(i, p) for i, p in enumerate(cl.pieces) if p.kind == "A"]
    straights = [(i, p) for i, p in enumerate(cl.pieces) if p.kind == "S" and i != 0]
    tight_i, tight = min(arcs, key=lambda ip: (ip[1].radius, ip[0]))
    a0, a1 = cl.piece_range(tight_i)
    long_i, _ = max(straights, key=lambda ip: (ip[1].length, -ip[0]))
    l0, l1 = cl.piece_range(long_i)
    best = None
    for k, (i, p) in enumerate(arcs):
        j, q = arcs[(k + 1) % len(arcs)]
        if p.sign != q.sign and i != tight_i and j != tight_i:
            gap = (cl.piece_range(j)[0] - cl.piece_range(i)[1]) % cl.length
            if best is None or gap + p.radius + q.radius < best[0]:
                best = (gap + p.radius + q.radius, cl.piece_range(i)[0], p.sign)
    wide_i, wide = max(arcs, key=lambda ip: (ip[1].length, -ip[0]))
    w0, w1 = cl.piece_range(wide_i)
    out = [
        ("grid", -75.0, 0.0, 0.0),
        ("start_straight", (cl.start_straight - cl.start_at) * 0.5, 0.0, 0.0),
        ("straight", (l0 + l1) / 2, 0.0, 6.0),
        ("corner_entry", a0 - 70.0, 0.0, 0.0),
        ("corner_look", a0 - 10.0, 30.0 * tight.sign, 0.0),
        ("apex", (a0 + a1) / 2, 0.0, 8.0 * tight.sign),
        ("exit", a1 + 30.0, -10.0 * tight.sign, 0.0),
        ("long_corner", (w0 + w1) / 2, 0.0, 0.0),
        ("long_corner_outside", (w0 + w1) / 2, -35.0 * wide.sign, -14.0 * wide.sign),
    ]
    if best is not None:
        out.append(("esses_entry", best[1] - 50.0, 0.0, 0.0))
        out.append(("esses_mid", best[1] + 40.0, 12.0 * best[2], 0.0))
    for k, (frac, dh, lat) in enumerate(((0.2, 40.0, 0.0), (0.4, -40.0, 0.0),
                                         (0.6, 0.0, -10.0), (0.8, 60.0, 10.0))):
        out.append((f"lap{int(frac * 100)}", cl.length * frac, dh, lat))
    return out


def review_track(tdef, assets):
    t = tdef["id"]
    cl = TG.from_def(tdef)
    m, tl, cg = load_assets(assets, t)
    # --- overview ------------------------------------------------------------
    world = world_image(m, tl, cg)
    ov = Image.fromarray(world).resize((512, 512), Image.BOX)
    d = ImageDraw.Draw(ov)
    v = TG.speed_profile(cl, TC.A_LAT, TC.A_BRAKE)
    for j in cl.path_points():
        f = min(1.0, max(0.0, (v[j] - 1.8) / 4.2))
        col = (int(255 * (1 - f)), int(220 * f), 60)
        x, y = cl.x[j] / 8, cl.y[j] / 8
        d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=col)
    for (x, y, h) in cl.grid_slots():
        d.rectangle([x / 8 - 1, y / 8 - 1, x / 8, y / 8], fill=(255, 255, 255))
    sx, sy = cl.x[0] / 8, cl.y[0] / 8
    rx, ry = math.cos(cl.h[0]), math.sin(cl.h[0])
    d.line([sx - rx * 7, sy - ry * 7, sx + rx * 7, sy + ry * 7], fill=(255, 255, 255), width=2)
    fx, fy = math.sin(cl.h[0]), -math.cos(cl.h[0])
    d.line([sx, sy, sx + fx * 16, sy + fy * 16], fill=(255, 255, 0), width=2)
    d.text((6, 4), f"{t} {tdef['name']}  {cl.length:.0f} texels "
           f"{'CW' if cl.clockwise else 'CCW'}", fill=(255, 255, 255))
    ov.save(HERE / f"track{t}_overview.png", optimize=True)
    # --- screenshots ---------------------------------------------------------
    shots = HERE / "shots"
    shots.mkdir(exist_ok=True)
    for old in shots.glob(f"track{t}_*.png"):
        old.unlink()
    frames = []
    for n, (label, s, dh, lat) in enumerate(views(cl)):
        j = cl.at_s(s)
        x, y = cl.offset(lat, j)
        hdg = math.degrees(cl.h[j]) + dh
        img = preview.render(m, tl, cg, float(x), float(y), hdg, backdrop=(96, 120, 168))
        # mark the player car's footprint so scale reads (not part of the asset)
        dd = ImageDraw.Draw(img)
        w = G.body_px(G.CAR_FWD)
        dd.rectangle([128 - w / 2, G.CAR_LINE - 12, 128 + w / 2, G.CAR_LINE + 3],
                     outline=(255, 255, 255))
        img.save(shots / f"track{t}_{n:02d}_{label}.png")
        frames.append((label, img))
    cols = 4
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 256, rows * 224), (0, 0, 0))
    for n, (label, img) in enumerate(frames):
        sheet.paste(img, ((n % cols) * 256, (n // cols) * 224))
        ImageDraw.Draw(sheet).text(((n % cols) * 256 + 4, (n // cols) * 224 + 4),
                                   label, fill=(255, 255, 255))
    sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
    sheet.save(HERE / f"track{t}_sheet.png", optimize=True)
    print(f"track {t}: overview, {len(frames)} screenshots, sheet")


def main():
    args = sys.argv[1:]
    assets = ROOT / "build" / "assets" / "fgt"
    if "--assets" in args:
        k = args.index("--assets")
        assets = Path(args[k + 1])
        del args[k:k + 2]
    ids = [int(a) for a in args] or [t["id"] for t in track_defs.TRACKS]
    for tdef in track_defs.TRACKS:
        if tdef["id"] in ids:
            review_track(tdef, assets)


if __name__ == "__main__":
    main()
