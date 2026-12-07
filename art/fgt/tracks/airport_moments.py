#!/usr/bin/env python3
"""airport_moments.py — RUNWAY 27: the lap from the driver's seat, moment by moment.

    python art/fgt/tracks/airport_moments.py [--assets build/assets/fgt] [--sky]

make_review.py picks its views by rule (the tightest corner, the longest
straight). This circuit is judged at its named moments — can the driver tell
where the course goes at the Turnpad and through the Slalom? — so this writes
24 frames at chosen points of the lap, from the CONVERTED assets through
tools/fgt/preview.py, as two sheets:

    art/fgt/tracks/track6_moments_a.png    the runway to the Slalom
    art/fgt/tracks/track6_moments_b.png    Bravo to the Threshold corner

--sky pastes the converted sky (build/assets/fgt/fgt_sky6_*) behind them.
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
import make_review              # noqa: E402

T = 6


def moments(cl):
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    mid = lambda v: (arc[v][0] + arc[v][1]) / 2          # noqa: E731
    return [
        ("threshold: onto 27", -470.0, 0, 0), ("the grid", -75.0, 0, 0),
        ("touchdown zone", 120.0, 0, 6), ("runway, flat out", 900.0, 0, -10),
        ("turnpad: chevrons, 09", arc[1][0] - 330, 0, 0), ("turnpad: turn in", arc[1][0] - 40, 0, 0),
        ("turnpad: half way", arc[1][1], 0, 0), ("turnpad: out", arc[2][1] - 60, 0, 0),
        ("alpha: slalom ahead", arc[3][0] - 150, 0, 0), ("slalom: gate 1", arc[3][0] + 10, 0, 0),
        ("slalom: gate 2", arc[4][0] - 40, 0, 0), ("slalom: gate 3", arc[5][0] - 40, 0, 0),
        ("slalom: gate 4", arc[6][0] - 60, 0, 0), ("bravo: in", arc[7][0] - 30, 0, 0),
        ("bravo: north", arc[7][1] + 60, 0, 0), ("cargo apron", arc[8][1] + 120, 0, 0),
        ("cargo bend", arc[9][0] - 110, 0, 0), ("echo: remote stands", arc[9][1] + 100, 0, 0),
        ("apron sweep: in", arc[10][0] - 20, 0, 0), ("apron sweep: the stands", mid(11), 0, 0),
        ("north apron", arc[11][1] + 250, 0, 0), ("tower corner", arc[12][0] - 120, 0, 0),
        ("hangar row", arc[13][0] - 60, 0, 0), ("threshold corner", arc[0][0] - 130, 0, 0),
    ]


def main():
    args = sys.argv[1:]
    assets = ROOT / "build" / "assets" / "fgt"
    if "--assets" in args:
        assets = Path(args[args.index("--assets") + 1])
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
            img = preview.render(m, tl, cg, float(x), float(y), hdg, backdrop=(104, 160, 224))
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
        sheet.save(HERE / f"track{T}_moments_{name}.png", optimize=True)
    print(f"track {T}: {len(frames)} moments, 2 sheets")


if __name__ == "__main__":
    main()
