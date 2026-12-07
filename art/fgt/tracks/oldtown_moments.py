#!/usr/bin/env python3
"""oldtown_moments.py — SEVEN ARCHES: the lap from the driver's seat, moment by moment.

    python art/fgt/tracks/oldtown_moments.py [--assets build/assets/fgt] [--sky]
                                             [--only N[,N...] --out DIR]

The circuit is judged at its named moments — is the Arch Gate dead ahead down
the colonnade, can the driver see where to brake, does the Fountain read as a
fountain? — so this writes 32 frames at chosen points of the lap, from the
CONVERTED assets through tools/fgt/preview.py, as two sheets:

    art/fgt/tracks/track10_moments_a.png    the colonnade to the Fountain
    art/fgt/tracks/track10_moments_b.png    the Fountain to Porta Colonna

--sky pastes the converted sky (build/assets/fgt/fgt_sky10_*) behind them.
--only writes single frames (2x) to --out instead of the sheets.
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

T = 10


def moments(cl):
    arc = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    mid = lambda v: (arc[v][0] + arc[v][1]) / 2          # noqa: E731
    return [
        ("porta colonna: onto the colonnade", arc[0][1] - 60, 0, 0), ("the grid", -75.0, 0, 0),
        ("colonnade, flat out", 180.0, 0, 6), ("arch gate: the first crosswalk", arc[1][0] - 330, 0, 0),
        ("arch gate: on the brakes", arc[1][0] - 200, 0, 0), ("arch gate: the piers", arc[1][0] - 170, 0, 0),
        ("arch gate: turn in", arc[1][0] - 10, 0, 0), ("via sacra: the kink ahead", arc[2][0] - 200, 0, 0),
        ("via sacra: the diagonal", arc[2][1] + 150, 0, 0), ("via sacra: kink out", arc[3][0] - 60, 0, 0),
        ("north street", arc[3][1] + 400, 0, 0), ("circus: approach", arc[4][0] - 260, 0, 0),
        ("circus: turn in", arc[4][0] - 30, 0, 0), ("circus: a quarter round", mid(4), 0, 0),
        ("circus: half way", arc[4][1], 0, 0), ("circus: out", arc[5][1] - 80, 0, 0),
        ("fountain: dead ahead", arc[6][0] - 260, 0, 0), ("fountain: brake", arc[6][0] - 100, 0, 0),
        ("fountain: the flick", arc[6][0] + 20, 0, 0), ("fountain: round it", mid(8), 0, 0),
        ("fountain: still round it", mid(10), 0, 0), ("fountain: out", arc[11][1] + 40, 0, 0),
        ("scalinata: in", arc[12][0] - 110, 0, 0), ("scalinata: first tooth", arc[14][0] - 130, 0, 0),
        ("scalinata: second tooth", arc[15][0] - 110, 0, 0), ("scalinata: last tooth", arc[16][0] - 130, 0, 0),
        ("torre corner", arc[17][0] - 30, 0, 0), ("west lane: the aqueduct ahead", arc[18][0] - 330, 0, 0),
        ("aqueduct bend: between the piers", arc[18][0] - 90, 0, 0), ("aqueduct: seven shadows", arc[18][1] + 30, 0, 0),
        ("via lata", arc[19][0] - 70, 0, 0), ("porta colonna: the last corner", arc[0][0] - 150, 0, 0),
    ]


def main():
    args = sys.argv[1:]
    assets = ROOT / "build" / "assets" / "fgt"
    if "--assets" in args:
        assets = Path(args[args.index("--assets") + 1])
    only = None
    if "--only" in args:
        only = [int(v) for v in args[args.index("--only") + 1].split(",")]
    outdir = Path(args[args.index("--out") + 1]) if "--out" in args else HERE
    tdef = next(t for t in track_defs.TRACKS if t["id"] == T)
    cl = TG.from_def(tdef)
    m, tl, cg = make_review.load_assets(assets, T)
    with_sky = "--sky" in args
    if with_sky:
        import sky_preview                                   # the converted sky, composited as the PPU does
    frames = []
    for n, (label, s, dh, lat) in enumerate(moments(cl)):
        if only is not None and n not in only:
            continue
        j = cl.at_s(s)
        x, y = cl.offset(lat, j)
        hdg = math.degrees(cl.h[j]) + dh
        if with_sky:
            img = sky_preview.frame(T, hdg, assets, (m, tl, cg), x=float(x), y=float(y))
        else:
            img = preview.render(m, tl, cg, float(x), float(y), hdg, backdrop=(232, 176, 104))
        d = ImageDraw.Draw(img)
        w = G.body_px(G.CAR_FWD)
        d.rectangle([128 - w / 2, G.CAR_LINE - 12, 128 + w / 2, G.CAR_LINE + 3], outline=(255, 255, 255))
        frames.append((n, label, img))
    if only is not None:
        outdir.mkdir(parents=True, exist_ok=True)
        for n, label, img in frames:
            img.resize((512, 448), Image.NEAREST).save(outdir / f"m{n:02d}.png")
            img.save(outdir / f"m{n:02d}_1x.png")
        print(f"track {T}: frames {only} -> {outdir}")
        return
    for name, part in (("a", frames[:16]), ("b", frames[16:])):
        sheet = Image.new("RGB", (4 * 256, 4 * 224), (0, 0, 0))
        for k, (n, label, img) in enumerate(part):
            sheet.paste(img, ((k % 4) * 256, (k // 4) * 224))
        sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
        d = ImageDraw.Draw(sheet)
        for k, (n, label, img) in enumerate(part):
            d.text(((k % 4) * 512 + 6, (k // 4) * 448 + 6), f"{n} {label}", fill=(255, 255, 255))
        sheet.save(HERE / f"track{T}_moments_{name}.png", optimize=True)
    print(f"track {T}: {len(frames)} moments, 2 sheets")


if __name__ == "__main__":
    main()
