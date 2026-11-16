#!/usr/bin/env python3
"""gen_panels.py — SUPERFORGE GT: the BG2 menu panel tiles (4bpp, one palette).

Authored as small masters (a 24x24 frame is cut into its nine 8x8 slices) so a
frame's corners, edges and centre always agree. Corners are 3-pixel chamfers —
the same clipped-corner idea as the font.

Writes art/fgt/ui/src/panels.png (128 px wide, 16 tiles per row) and
panels.json (tile name -> index). Tile 0 is the empty tile.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pix    # noqa: E402
import uipal  # noqa: E402

# palette roles (see uipal.PANEL)
F1, F2, F3 = 1, 2, 3
BD, BM, BB, WH = 4, 5, 6, 7
UD, UM, UL = 8, 9, 10
GOLD, GREEN, RED, BLK, LRED = 11, 12, 13, 14, 15


def chamfer_mask(w, h, k, corners="tl tr bl br"):
    m = np.ones((h, w), dtype=bool)
    for i in range(k):
        n = k - i
        if "tl" in corners:
            m[i, :n] = False
        if "tr" in corners:
            m[i, w - n:] = False
        if "bl" in corners:
            m[h - 1 - i, :n] = False
        if "br" in corners:
            m[h - 1 - i, w - n:] = False
    return m


def edge_of(m):
    """pixels of m that touch outside (4-neighbour)."""
    p = np.pad(m, 1)
    inner = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m & ~inner


def glass_master():
    """24x24: dark glass, thin bright border, sheen under the top edge."""
    a = pix.new(24, 24)
    m = chamfer_mask(24, 24, 3)
    a[m] = F1
    e = edge_of(m)
    yy, xx = np.mgrid[0:24, 0:24]
    lit = (yy + xx) < 23           # top / left half of the border is brighter
    a[e & lit] = BB
    a[e & ~lit] = BM
    # second ring: a dark inner line so the bright border stays one pixel
    m2 = m & ~e
    e2 = edge_of(m2)
    a[e2] = BLK
    # sheen: two lighter rows under the top inner line
    m3 = m2 & ~e2
    a[m3 & (yy == 2)] = F3
    a[m3 & (yy == 3)] = F3
    a[m3 & (yy == 4)] = F2
    a[m3 & (yy == 5)] = F2
    # corner glints
    a[3, 0] = WH
    a[2, 1] = WH
    a[1, 2] = WH
    a[0, 3] = WH
    a[0, 4] = WH
    return a


def header_master():
    """24x24: a lit blue header plate with a gold foot line."""
    a = pix.new(24, 24)
    m = chamfer_mask(24, 24, 3, "tl br")
    yy, xx = np.mgrid[0:24, 0:24]
    a[m] = UM
    a[m & (yy <= 4)] = UL
    a[m & (yy >= 19)] = UD
    e = edge_of(m)
    a[e] = BM
    a[e & (yy == 0)] = BB
    a[e & (xx + yy <= 3)] = WH          # the top-left chamfer catches the light
    a[e & (xx == 0)] = BB
    a[e & (yy == 23)] = BLK
    a[e & (xx == 23)] = UD
    a[e & (xx + yy >= 43)] = BLK
    a[m & ~e & (yy == 22)] = GOLD
    a[m & ~e & (yy == 1)] = BB          # gloss line under the top edge
    return a


def slices9(master):
    return [master[y:y + 8, x:x + 8].copy() for y in (0, 8, 16) for x in (0, 8, 16)]


def header1():
    """a one-row (8 px) header bar as a 3-slice."""
    a = pix.new(24, 8)
    m = chamfer_mask(24, 8, 2, "tl br")
    yy, xx = np.mgrid[0:8, 0:24]
    # text sits ON this bar and fills its 8-pixel row, so the body is one flat
    # dark blue and nothing runs along the top or bottom edge that letters
    # would break into dashes: the accent is a gold tab at the left end.
    a[m] = UD
    a[m & (yy == 0)] = BM
    a[m & (yy == 7)] = BLK
    a[m & (xx <= 1)] = GOLD
    a[m & (xx == 2)] = BLK
    a[0, 2] = WH
    a[1, 1] = WH
    return [a[:, x:x + 8].copy() for x in (0, 8, 16)]


def selbar():
    """the selection bar: gold tab, blue body, a dithered fade on the right."""
    a = pix.new(24, 8)
    yy, xx = np.mgrid[0:8, 0:24]
    a[:] = UM
    a[0] = UL
    a[7] = UD
    a[:, 0:2] = GOLD
    a[0, 0:2] = WH
    a[7, 0:2] = BD
    a[:, 2] = BLK
    # the right tile fades out in three dither steps
    r = a[:, 16:24]
    ry, rx = np.mgrid[0:8, 0:8]
    r[(rx >= 2) & (rx < 4) & ((rx + ry) % 4 == 3)] = 0
    r[(rx >= 4) & (rx < 6) & ((rx + ry) % 2 == 1)] = 0
    r[(rx >= 6) & ((rx + ry * 2) % 4 != 0)] = 0
    return [a[:, x:x + 8].copy() for x in (0, 8, 16)]


SEG = {  # half-cell segment looks: (top row, body, foot row)
    "E": (BLK, BD, BD),
    "F": (WH, BB, BM),
    "G": (WH, GREEN, GREEN),
    "L": (LRED, RED, RED),
}


def stat(left, right):
    """Two segments. A look ending in T (tuning phase 1) is that look at the
    car's CEILING: a gold tick, the bar's full height and a pixel more, in the
    gap after it. X is a segment past the ceiling: closed — a dark hatch where
    the empty slot would be, so the bar visibly stops at the tick."""
    a = pix.new(8, 8)
    for k, s in enumerate((left, right)):
        x = k * 4
        if s == "X":
            for y in range(2, 6):
                for i in range(3):
                    a[y, x + i] = BD if (x + i + y) % 2 == 0 else BLK
            continue
        top, body, foot = SEG[s[0]]
        a[1, x:x + 3] = top
        a[2:6, x:x + 3] = body
        a[6, x:x + 3] = foot
        if s.endswith("T"):
            a[0:8, x + 3] = GOLD
    return a


# (left, right) pairs a bar with a ceiling can hold: the tick on the right
# segment, then on the left one before a closed one, then two closed
CAPPED = [("E", "ET"), ("F", "ET"), ("F", "FT"), ("F", "GT"), ("F", "LT"),
          ("G", "ET"), ("G", "GT"), ("L", "ET"), ("L", "LT"),
          ("ET", "X"), ("FT", "X"), ("GT", "X"), ("LT", "X"), ("X", "X")]


ARROWS = {
    "UP": ["........", "...wb...", "..wbbb..", ".wbbbbm.", "wbbbbbbm", "kkkkkkkk", "........", "........"],
    "DOWN": ["........", "........", "wbbbbbbm", "kbbbbbmk", ".kbbbmk.", "..kbmk..", "...kk...", "........"],
    "LEFT": ["....wk..", "...wbk..", "..wbbk..", ".wbbbk..", ".mbbbk..", "..mbbk..", "...mbk..", "....mk.."],
    "RIGHT": ["..wk....", "..wbk...", "..wbbk..", "..wbbbk.", "..mbbbk.", "..mbbk..", "..mbk...", "..mk...."],
}


def arrow(direction):
    a = pix.new(8, 8)
    pix.grid(a, 0, 0, ARROWS[direction], {"w": WH, "b": BB, "m": BM, "k": BLK})
    return a


def build():
    tiles = [("BLANK", pix.new(8, 8))]
    for n, t in zip("TL T TR L C R BL B BR".split(), slices9(glass_master())):
        tiles.append((f"GLASS_{n}", t))
    for n, t in zip("TL T TR L C R BL B BR".split(), slices9(header_master())):
        tiles.append((f"HEAD_{n}", t))
    for n, t in zip("L M R".split(), header1()):
        tiles.append((f"HEAD1_{n}", t))
    for n, t in zip("L M R".split(), selbar()):
        tiles.append((f"SEL_{n}", t))
    for l, r in ("EE", "FE", "FF", "FG", "GE", "GG", "FL", "LE", "LL"):
        tiles.append((f"STAT_{l}{r}", stat(l, r)))
    for d in ("UP", "DOWN", "LEFT", "RIGHT"):
        tiles.append((f"ARROW_{d}", arrow(d)))
    dh = pix.new(8, 8)
    dh[3] = BM
    dh[4] = BLK
    tiles.append(("DIV_H", dh))
    dv = pix.new(8, 8)
    dv[:, 3] = BM
    dv[:, 4] = BLK
    tiles.append(("DIV_V", dv))
    mesh = pix.new(8, 8)
    yy, xx = np.mgrid[0:8, 0:8]
    mesh[(xx + yy) % 2 == 0] = F1
    tiles.append(("FILL_MESH", mesh))
    solid = pix.new(8, 8)
    solid[:] = BLK
    tiles.append(("FILL_BLACK", solid))
    for l, r in CAPPED:                 # (after the rest: their indices stay)
        tiles.append((f"STAT_{l}_{r}", stat(l, r)))
    return tiles


def main() -> int:
    tiles = build()
    rows = (len(tiles) + 15) // 16
    sheet = pix.new(128, rows * 8)
    names = {}
    for i, (n, t) in enumerate(tiles):
        sheet[(i // 16) * 8:(i // 16) * 8 + 8, (i % 16) * 8:(i % 16) * 8 + 8] = t
        names[n] = i
    out = HERE / "src"
    out.mkdir(exist_ok=True)
    pix.save_indexed(sheet, uipal.flat(uipal.PANEL), out / "panels.png")
    pix.save_json({"tiles": names, "count": len(tiles)}, out / "panels.json")
    print(f"wrote {out / 'panels.png'} ({len(tiles)} tiles)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
