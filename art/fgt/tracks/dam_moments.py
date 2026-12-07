#!/usr/bin/env python3
"""dam_moments.py — GREYWALL DAM: the lap from the driver's seat, moment by moment.

    python art/fgt/tracks/dam_moments.py [--assets build/assets/fgt] [--sky]

make_review.py picks its views by rule (the tightest corner, the longest
straight). This circuit is judged at its named moments — can the driver see
where to brake and where the water is? — so this writes 36 frames at chosen points of the lap, from the CONVERTED assets through
tools/fgt/preview.py, as two sheets:

    art/fgt/tracks/track9_moments_a.png    the bridge, the crest, the east abutment
    art/fgt/tracks/track9_moments_b.png    the shore road, the Headland, the causeway, the gate

--sky pastes the converted sky (build/assets/fgt/fgt_sky9_*) behind them.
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

T = 9


def moments(cl):
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    mid = lambda v: (arc[v][0] + arc[v][1]) / 2          # noqa: E731
    return [
        ("last corner: onto the bridge", arc[0][1] - 40, 0, 0), ("the grid", -75.0, 0, 0),
        ("spillway bridge, flat out", 300.0, 0, 0), ("bridge end: boards", arc[1][0] - 330, 0, 0),
        ("west abutment: brake", arc[1][0] - 110, 0, 0), ("west abutment: turn in", arc[1][0] + 10, 0, 0),
        ("west abutment: apex", mid(1), 0, 0), ("onto the crest", arc[1][1] + 40, 0, 0),
        ("crest: the Arch ahead", arc[2][0] - 120, 0, 0), ("the Arch: turn in", arc[2][0] + 60, 0, 0),
        ("the Arch: half way", mid(2), 0, 0), ("the Arch: out", arc[2][1] - 80, 0, 0),
        ("east wing, flat out", arc[2][1] + 300, 0, 0), ("east abutment: brake", arc[3][0] - 150, 0, 0),
        ("east abutment", arc[3][0] + 30, 0, 0), ("quarry corner: brake", arc[4][0] - 120, 0, 0),
        ("quarry corner: apex", mid(4), 0, 0), ("shore road", arc[4][1] + 80, 0, 0),
        ("headland: in", arc[5][0] + 20, 0, 0), ("headland: the point ahead", arc[6][0] - 30, 0, 0),
        ("headland: round the point", mid(6), 0, 0), ("headland: back", arc[7][0] + 10, 0, 0),
        ("shore road north", arc[7][1] + 200, 0, 0), ("silo corner: brake", arc[8][0] - 130, 0, 0),
        ("silo corner: apex", mid(8), 0, 0), ("causeway", arc[8][1] + 120, 0, 0),
        ("chicane: boards", arc[9][0] - 260, 0, 0), ("chicane: brake", arc[9][0] - 100, 0, 0),
        ("chicane: in", arc[9][0] + 5, 0, 0), ("chicane: the jog", arc[10][0] - 30, 0, 0),
        ("chicane: out", arc[10][1] + 20, 0, 0), ("causeway west", arc[10][1] + 400, 0, 0),
        ("gate kink: ahead", arc[11][0] - 140, 0, 0), ("gate kink: in", arc[11][0] + 30, 0, 0),
        ("gate kink: through", arc[12][0] + 10, 0, 0), ("last corner: brake", arc[0][0] - 120, 0, 0),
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
    for name, part in (("a", frames[:18]), ("b", frames[18:])):
        sheet = Image.new("RGB", (6 * 256, 3 * 224), (0, 0, 0))
        for n, (label, img) in enumerate(part):
            sheet.paste(img, ((n % 6) * 256, (n // 6) * 224))
        sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
        d = ImageDraw.Draw(sheet)
        for n, (label, img) in enumerate(part):
            d.text(((n % 6) * 512 + 6, (n // 6) * 448 + 6), label, fill=(255, 255, 255))
        sheet.save(HERE / f"track{T}_moments_{name}.png", optimize=True)
    print(f"track {T}: {len(frames)} moments, 2 sheets")


if __name__ == "__main__":
    main()
