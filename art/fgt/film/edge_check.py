#!/usr/bin/env python3
"""edge_check.py - the four edges of every film picture (an earlier title render was cut by a render border; only a TV showed it).

    edge_check.py DIR [SHOT ...] [--sheet OUT.png]        the cut's pictures in DIR (opening_cut.py), 0 missing / flagged = clean

For each edge of each picture, measured on the render itself (2 render pixels = 1 film pixel):
  empty   the outer 1..8 film pixels are black while the picture just inside is not
  flat    the outer lines are one single colour, and then the picture starts at once
  step    a straight seam parallel to the edge within 8 film pixels: one brightness jump along nearly the whole edge,
          far above the jumps beside it. A real upright or horizon can do this too: look at the sheet
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
EDGES = ("top", "bottom", "left", "right")
DEEP = 8                                  # film pixels looked at from each edge


def strips(a):
    """-> {edge: (depth, along, 3)}, depth 0 the outermost line."""
    return dict(top=a, bottom=a[::-1], left=a.transpose(1, 0, 2), right=a[:, ::-1].transpose(1, 0, 2))


def measure(a):
    """a picture (h, w, 3) uint8 -> [(edge, kind, at film pixel, number)]"""
    k = a.shape[1] / 224
    out = []
    for e, s in strips(a.astype(float)).items():
        d = round(DEEP * k)
        y = s[: 3 * d] @ [.299, .587, .114]
        dark = (y.max(1) < 3)                          # a whole line of nothing
        n = int(np.argmin(dark)) if not dark.all() else len(dark)
        if n and y[n:n + d].size and y[n:n + d].mean() > 6:
            out.append((e, "empty", n / k, round(float(y[n:n + d].mean()), 1)))
        plain = s[: 3 * d].std(1).max(1) < .7          # a whole line of one colour
        m = int(np.argmin(plain)) if not plain.all() else 0
        if m > n and s[m:m + d].std(1).max(1).mean() > 6 and np.abs(s[m] - s[m - 1]).mean() > 4:
            out.append((e, "flat", m / k, round(float(s[m:m + d].std(1).max(1).mean()), 1)))
        j = np.diff(y, axis=0)                         # the jump from each line to the next, all along
        same = np.maximum((j > 4).mean(1), (j < -4).mean(1))
        size = np.abs(np.median(j, 1))
        for i in range(min(d, len(j))):
            near = np.delete(size[max(0, i - 4):i + 5], min(i, 4))
            if same[i] > .85 and size[i] > 6 and size[i] > 4 * (np.median(near) + .5):
                out.append((e, "step", (i + 1) / k, round(float(size[i]), 1)))
    return out


def zoom(a, name):
    """the four edges, 12 film pixels deep, four times up."""
    h, w = a.shape[:2]
    k = w // 224
    a = np.asarray(Image.fromarray(a).resize((224, 144), Image.BOX)) if k > 1 else a
    c = Image.new("RGB", (224 * 4 + 120, 12 * 4 * 2 + 144 * 2 + 28), (60, 60, 70))
    im = Image.fromarray(a)
    c.paste(im.crop((0, 0, 224, 12)).resize((896, 48), 0), (60, 14))
    c.paste(im.crop((0, 132, 224, 144)).resize((896, 48), 0), (60, 14 + 48 + 288 + 8))
    c.paste(im.crop((0, 0, 12, 144)).resize((48, 288), 0), (4, 66))
    c.paste(im.crop((212, 0, 224, 144)).resize((48, 288), 0), (964, 66))
    c.paste(im.resize((448, 288), 0), (284, 66))
    ImageDraw.Draw(c).text((60, 1), name, fill="yellow")
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("shots", nargs="*")
    ap.add_argument("--sheet", type=Path)
    a = ap.parse_args()
    import opening_cut as C
    bad = 0
    ims = []
    for shot, first, n, _, _ in C.frames():
        if a.shots and shot not in a.shots:
            continue
        hits, miss = {}, []
        for f in range(first, first + n):
            p = a.dir / f"{shot}_{f:04d}.png"
            if not p.exists():
                miss.append(f)
                continue
            q = np.asarray(Image.open(p).convert("RGB"))
            for e, kind, at, v in measure(q):
                hits.setdefault((e, kind), []).append((f, at, v))
            if f in (first, first + n // 2, first + n - 1):
                ims.append(zoom(q, f"{shot} {f}"))
        print(f"{shot:11s} {n - len(miss)} pictures", f"MISSING {miss}" if miss else "", "clean" if not hits else "")
        for (e, kind), v in hits.items():
            bad += 1
            print(f"    {e} {kind}: {len(v)} pictures, {v[0][0]}..{v[-1][0]}, at {min(q[1] for q in v):g}..{max(q[1] for q in v):g} px, size {max(q[2] for q in v)}")
    if a.sheet and ims:
        w, h = ims[0].size
        s = Image.new("RGB", (w * 3, h * -(-len(ims) // 3)))
        for i, m in enumerate(ims):
            s.paste(m, (i % 3 * w, i // 3 * h))
        s.save(a.sheet)
    print("flags:", bad)


if __name__ == "__main__":
    main()
