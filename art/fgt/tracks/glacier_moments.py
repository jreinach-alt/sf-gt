#!/usr/bin/env python3
"""glacier_moments.py — ICE MIRROR: the lap from the driver's seat, moment by moment.

    python art/fgt/tracks/glacier_moments.py [--assets build/assets/fgt] [--sky] [--out DIR]

make_review.py picks its views by rule. This circuit is judged at its named
moments — can the driver see where to turn in (early: the ice pays steering
out late), where to brake for the Hook, what the Carousel orbits? — so this
writes 24 frames at chosen points of the lap, from the CONVERTED assets
through tools/fgt/preview.py, as two sheets:

    art/fgt/tracks/track7_moments_a.png    the grid to the Slalom
    art/fgt/tracks/track7_moments_b.png    the Slalom to Jetty Corner

--sky pastes the converted sky (build/assets/fgt/fgt_sky7_*) behind them.
A frame's third number turns the view (degrees, + = clockwise): through an
arc the car slides nose-in, so some frames look into the corner as it would.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import geometry as G            # noqa: E402
import preview                  # noqa: E402
import trackgeom as TG          # noqa: E402
import track_defs               # noqa: E402
import make_review              # noqa: E402

T = 7


def moments(cl):
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    mid = lambda v: (arc[v][0] + arc[v][1]) / 2          # noqa: E731
    L = cl.length
    return [
        # (label, distance from the start line, view turned by, lateral offset)
        ("the grid", -75.0, 0, 0), ("start straight", 330.0, 0, 0),
        ("glacier bend: bars", arc[1][0] - 330, 0, 0), ("glacier bend: turn in", arc[1][0] - 90, 0, 8),
        ("glacier bend: the slide", mid(1), 20, 10), ("back straight", arc[1][1] + 300, 0, 0),
        ("carousel: bars", arc[2][0] - 300, 0, 0), ("carousel: turn in", arc[2][0] - 60, 0, 8),
        ("carousel: round the island", arc[2][0] + 300, 25, 10), ("carousel: half way", arc[2][1], 25, 10),
        ("carousel: three quarters", mid(3), 25, 10), ("carousel: out", arc[3][1] - 40, 0, 0),
        ("slalom: gate 1", arc[4][0] - 30, 0, 0), ("slalom: gate 2", arc[5][0] - 50, 0, 0),
        ("slalom: gate 3", arc[6][0] - 50, 0, 0), ("slalom: gate 4", arc[7][0] - 50, 0, 0),
        ("long left", mid(8), -20, -8), ("hook straight", arc[8][1] + 40, 0, 0),
        ("hook: brake", arc[9][0] - 230, 0, 0), ("hook: turn in", arc[9][0] - 50, 0, 6),
        ("hook: apex", arc[9][1] + 10, 25, 8), ("hook: out", arc[10][1] - 30, 0, 0),
        ("west straight", arc[10][1] + 330, 0, 0), ("jetty corner", (arc[0][0] - 110) % L, 0, 0),
    ]


def main():
    args = sys.argv[1:]
    assets = ROOT / "build" / "assets" / "fgt"
    if "--assets" in args:
        assets = Path(args[args.index("--assets") + 1])
    outdir = Path(args[args.index("--out") + 1]) if "--out" in args else HERE
    tdef = next(t for t in track_defs.TRACKS if t["id"] == T)
    cl = TG.from_def(tdef)
    m, tl, cg = make_review.load_assets(assets, T)
    with_sky = "--sky" in args
    if with_sky:
        import sky_preview                                   # the converted sky, composited as the PPU does
    frames = []
    for label, s, dh, lat in moments(cl):
        j = cl.at_s(s)
        x, y = cl.offset(lat, j)
        hdg = math.degrees(cl.h[j]) + dh
        if with_sky:
            img = sky_preview.frame(T, hdg, assets, (m, tl, cg), x=float(x), y=float(y))
        else:
            img = preview.render(m, tl, cg, float(x), float(y), hdg, backdrop=(40, 40, 96))
        d = ImageDraw.Draw(img)
        w = G.body_px(G.CAR_FWD)
        d.rectangle([128 - w / 2, G.CAR_LINE - 12, 128 + w / 2, G.CAR_LINE + 3], outline=(255, 255, 255))
        frames.append((label, img))
    for name, part in (("a", frames[:12]), ("b", frames[12:])):
        sheet = Image.new("RGB", (4 * 256, 3 * 224), (0, 0, 0))
        for n, (label, img) in enumerate(part):
            sheet.paste(img, ((n % 4) * 256, (n // 4) * 224))
        sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
        d = ImageDraw.Draw(sheet)
        for n, (label, img) in enumerate(part):
            d.text(((n % 4) * 512 + 6, (n // 4) * 448 + 6), label, fill=(255, 255, 255))
        sheet.save(outdir / f"track{T}_moments_{name}.png", optimize=True)
    print(f"track {T}: {len(frames)} moments, 2 sheets")


if __name__ == "__main__":
    main()
