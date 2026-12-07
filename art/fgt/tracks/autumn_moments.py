#!/usr/bin/env python3
"""autumn_moments.py — MAPLE KNOT: the lap from the driver's seat, moment by moment.

    python art/fgt/tracks/autumn_moments.py [--assets build/assets/fgt] [--sky]

make_review.py picks its views by rule. This circuit is judged at its named
moments — hairpin one, the kink, hairpin two, the Orchard esses, the Sickle,
hairpins four and five, the long return, and every pass under the viaduct —
so this writes 24 frames at chosen points of the lap, from the CONVERTED
assets through tools/fgt/preview.py, as two sheets:

    art/fgt/tracks/track8_moments_a.png    the start straight to the Sickle
    art/fgt/tracks/track8_moments_b.png    the Sickle's close to the last corner

--sky pastes the converted sky (build/assets/fgt/fgt_sky8_*) behind them.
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

T = 8


def moments(cl):
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    L = cl.length
    mid = lambda v: (arc[v][0] + arc[v][1]) / 2          # noqa: E731
    return [
        ("the grid", -75.0, 0, 0), ("start straight: the viaduct", arc[1][0] - 440, 0, 0),
        ("hairpin one: boards", arc[1][0] - 170, 0, 0), ("hairpin one: turn in", arc[1][0] - 30, 0, 0),
        ("hairpin one: apex", arc[1][1], 0, 0), ("row 2: under the viaduct", arc[2][1] + 150, 0, 0),
        ("the kink", arc[3][0] - 90, 0, 0), ("hairpin two: in", arc[5][0] - 40, 0, 0),
        ("hairpin two: round the maple", arc[6][0], 0, 0), ("esses: the first crest", arc[8][0] - 70, 0, 0),
        ("esses: the trough", arc[9][0] - 60, 0, 0), ("esses: the second crest", arc[10][0] - 60, 0, 0),
        ("esses: out, the viaduct", arc[11][1] + 10, 0, 0), ("the Sickle: opens", arc[12][0] + 40, 0, 0),
        ("the Sickle: the sweep", arc[13][0], 0, 0), ("the Sickle: it tightens", arc[14][0] - 90, 0, 0),
        ("the Sickle: closes", arc[15][0] - 10, 0, 0), ("row 6: the viaduct", arc[15][1] + 250, 0, 0),
        ("hairpin four: the flick", arc[16][0] - 150, 0, 0), ("hairpin four: the bulb", arc[18][0] + 30, 0, 0),
        ("row 5: the viaduct, hairpin five", arc[20][0] - 420, 0, 0), ("hairpin five: turn in", arc[20][0] - 40, 0, 0),
        ("the long return: the maples", arc[21][1] + 470, 0, 0), ("the last corners", arc[22][0] - 150, 0, 0),
    ]


def main():
    args = sys.argv[1:]
    assets = ROOT / "build" / "assets" / "fgt"
    if "--assets" in args:
        assets = Path(args[args.index("--assets") + 1])
    out = HERE
    if "--out" in args:
        out = Path(args[args.index("--out") + 1])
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
            img = preview.render(m, tl, cg, float(x), float(y), hdg, backdrop=(232, 120, 56))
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
        sheet.save(out / f"track{T}_moments_{name}.png", optimize=True)
    print(f"track {T}: {len(frames)} moments, 2 sheets")


if __name__ == "__main__":
    main()
