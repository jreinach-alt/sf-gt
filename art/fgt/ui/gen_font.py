#!/usr/bin/env python3
"""gen_font.py — SUPERFORGE GT: the 8x8 menu/HUD font, authored as bitmaps.

An original wide, upright, bold face: 7-pixel-wide bodies with 2-pixel stems
and 1-pixel bars, squared bowls with clipped corners. Bodies sit in columns
0..6 / rows 0..6 (descenders use row 7); column 7 is the letter gap and takes
the drop shadow.

  colour 1 = fill, 2 = drop shadow (one pixel down-right), 3 = highlight
  (the top three rows of the body — a two-tone sheen along a line of text).

Writes art/fgt/ui/src/font.png: 128x48 indexed, 16 glyphs per row, ASCII
32..127 in order (glyph 127 is the credits sign; glyph 126, '~', is a
right arrow — no text uses a tilde, and the tune shop's detail strip writes
its "becomes" figures after the arrow: PWR / WT / 0-160, menu.asm MT_ARROW).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import uipal  # noqa: E402

G = {}
G[' '] = ""
G['!'] = "..XX.../..XX.../..XX.../..XX.../..XX.../......./..XX..."
G['"'] = ".XX.XX./.XX.XX./.X..X.."
G['#'] = ".XX.XX./.XX.XX./XXXXXXX/.XX.XX./XXXXXXX/.XX.XX./.XX.XX."
G['$'] = "...X.../.XXXXXX/XX.X.../.XXXXX./...X.XX/XXXXXX./...X..."
G['%'] = ".X...XX/X.X.XX./.X.XX../..XX.../.XX.X../XX.X.X./X...X.."
G['&'] = ".XXX.../XX.XX../XX.XX../.XXX.XX/XX.XXX./XX..XX./.XXX.XX"
G["'"] = "..XX.../..XX.../..X...."
G['('] = "...XX../..XX.../.XX..../.XX..../.XX..../..XX.../...XX.."
G[')'] = "..XX.../...XX../....XX./....XX./....XX./...XX../..XX..."
G['*'] = "/.X.X.X./..XXX../.XXXXX./..XXX../.X.X.X."
G['+'] = "/..XX.../..XX.../XXXXXX./..XX.../..XX..."
G[','] = "/////..XX.../..XX.../.XX...."
G['-'] = "///.XXXXX."
G['.'] = "/////..XX.../..XX..."
G['/'] = ".....XX/....XX./....XX./...XX../..XX.../..XX.../.XX...."
G['0'] = ".XXXXX./XX...XX/XX..XXX/XX.X.XX/XXX..XX/XX...XX/.XXXXX."
G['1'] = "..XX.../.XXX.../..XX.../..XX.../..XX.../..XX.../XXXXXX."
G['2'] = ".XXXXX./XX...XX/.....XX/...XXX./.XXX.../XX...../XXXXXXX"
G['3'] = ".XXXXX./XX...XX/.....XX/..XXXX./.....XX/XX...XX/.XXXXX."
G['4'] = "...XXX./..XXXX./.XX.XX./XX..XX./XXXXXXX/....XX./....XX."
G['5'] = "XXXXXXX/XX...../XXXXXX./.....XX/.....XX/XX...XX/.XXXXX."
G['6'] = ".XXXXX./XX...../XX...../XXXXXX./XX...XX/XX...XX/.XXXXX."
G['7'] = "XXXXXXX/.....XX/....XX./...XX../..XX.../..XX.../..XX..."
G['8'] = ".XXXXX./XX...XX/XX...XX/.XXXXX./XX...XX/XX...XX/.XXXXX."
G['9'] = ".XXXXX./XX...XX/XX...XX/.XXXXXX/.....XX/.....XX/.XXXXX."
G[':'] = "/..XX.../..XX...///..XX.../..XX..."
G[';'] = "/..XX.../..XX...///..XX.../..XX.../.XX...."
G['<'] = "....XX./...XX../..XX.../.XX..../..XX.../...XX../....XX."
G['='] = "//.XXXXX.//.XXXXX."
G['>'] = ".XX..../..XX.../...XX../....XX./...XX../..XX.../.XX...."
G['?'] = ".XXXXX./XX...XX/.....XX/...XXX./..XX.../......./..XX..."
G['@'] = ".XXXXX./XX...XX/XX.XXXX/XX.X.XX/XX.XXXX/XX...../.XXXXX."
G['A'] = ".XXXXX./XX...XX/XX...XX/XXXXXXX/XX...XX/XX...XX/XX...XX"
G['B'] = "XXXXXX./XX...XX/XX...XX/XXXXXX./XX...XX/XX...XX/XXXXXX."
G['C'] = ".XXXXX./XX...XX/XX...../XX...../XX...../XX...XX/.XXXXX."
G['D'] = "XXXXXX./XX...XX/XX...XX/XX...XX/XX...XX/XX...XX/XXXXXX."
G['E'] = "XXXXXXX/XX...../XX...../XXXXXX./XX...../XX...../XXXXXXX"
G['F'] = "XXXXXXX/XX...../XX...../XXXXXX./XX...../XX...../XX....."
G['G'] = ".XXXXX./XX...XX/XX...../XX.XXXX/XX...XX/XX...XX/.XXXXX."
G['H'] = "XX...XX/XX...XX/XX...XX/XXXXXXX/XX...XX/XX...XX/XX...XX"
G['I'] = "XXXXXX./..XX.../..XX.../..XX.../..XX.../..XX.../XXXXXX."
G['J'] = "...XXXX/.....XX/.....XX/.....XX/XX...XX/XX...XX/.XXXXX."
G['K'] = "XX...XX/XX..XX./XX.XX../XXXX.../XX.XX../XX..XX./XX...XX"
G['L'] = "XX...../XX...../XX...../XX...../XX...../XX...../XXXXXXX"
G['M'] = "XX...XX/XXX.XXX/XXXXXXX/XX.X.XX/XX...XX/XX...XX/XX...XX"
G['N'] = "XX...XX/XXX..XX/XXXX.XX/XX.XXXX/XX..XXX/XX...XX/XX...XX"
G['O'] = ".XXXXX./XX...XX/XX...XX/XX...XX/XX...XX/XX...XX/.XXXXX."
G['P'] = "XXXXXX./XX...XX/XX...XX/XXXXXX./XX...../XX...../XX....."
G['Q'] = ".XXXXX./XX...XX/XX...XX/XX...XX/XX.X.XX/XX..XX./.XXX.XX"
G['R'] = "XXXXXX./XX...XX/XX...XX/XXXXXX./XX.XX../XX..XX./XX...XX"
G['S'] = ".XXXXX./XX...XX/XX...../.XXXXX./.....XX/XX...XX/.XXXXX."
G['T'] = "XXXXXX./..XX.../..XX.../..XX.../..XX.../..XX.../..XX..."
G['U'] = "XX...XX/XX...XX/XX...XX/XX...XX/XX...XX/XX...XX/.XXXXX."
G['V'] = "XX...XX/XX...XX/XX...XX/XX...XX/.XX.XX./..XXX../...X..."
G['W'] = "XX...XX/XX...XX/XX...XX/XX.X.XX/XXXXXXX/XXX.XXX/XX...XX"
G['X'] = "XX...XX/XX...XX/.XX.XX./..XXX../.XX.XX./XX...XX/XX...XX"
G['Y'] = "XX..XX./XX..XX./XX..XX./.XXXX../..XX.../..XX.../..XX..."
G['Z'] = "XXXXXXX/.....XX/....XX./...XX../..XX.../.XX..../XXXXXXX"
G['['] = ".XXXX../.XX..../.XX..../.XX..../.XX..../.XX..../.XXXX.."
G['\\'] = ".XX..../..XX.../..XX.../...XX../....XX./....XX./.....XX"
G[']'] = "..XXXX./....XX./....XX./....XX./....XX./....XX./..XXXX."
G['^'] = "...X.../..XXX../.XX.XX./XX...XX"
G['_'] = "//////XXXXXXX"
G['`'] = ".XX..../..XX.../...X..."
G['a'] = "//.XXXXX./.....XX/.XXXXXX/XX...XX/.XXXXXX"
G['b'] = "XX...../XX...../XXXXXX./XX...XX/XX...XX/XX...XX/XXXXXX."
G['c'] = "//.XXXXX./XX...XX/XX...../XX...XX/.XXXXX."
G['d'] = ".....XX/.....XX/.XXXXXX/XX...XX/XX...XX/XX...XX/.XXXXXX"
G['e'] = "//.XXXXX./XX...XX/XXXXXXX/XX...../.XXXXX."
G['f'] = "..XXXX./.XX..../XXXXXX./.XX..../.XX..../.XX..../.XX...."
G['g'] = "//.XXXXXX/XX...XX/XX...XX/.XXXXXX/.....XX/.XXXXX."
G['h'] = "XX...../XX...../XXXXXX./XX...XX/XX...XX/XX...XX/XX...XX"
G['i'] = "..XX.../......./.XXX.../..XX.../..XX.../..XX.../.XXXX.."
G['j'] = "....XX./......./...XXX./....XX./....XX./....XX./XX..XX./.XXXX.."
G['k'] = "XX...../XX...../XX..XX./XX.XX../XXXX.../XX.XX../XX..XX."
G['l'] = ".XXX.../..XX.../..XX.../..XX.../..XX.../..XX.../.XXXX.."
G['m'] = "//XXX.XX./XXXXXXX/XX.X.XX/XX.X.XX/XX...XX"
G['n'] = "//XXXXXX./XX...XX/XX...XX/XX...XX/XX...XX"
G['o'] = "//.XXXXX./XX...XX/XX...XX/XX...XX/.XXXXX."
G['p'] = "//XXXXXX./XX...XX/XX...XX/XXXXXX./XX...../XX....."
G['q'] = "//.XXXXXX/XX...XX/XX...XX/.XXXXXX/.....XX/.....XX"
G['r'] = "//XX.XXX./XXXX.XX/XX...../XX...../XX....."
G['s'] = "//.XXXXXX/XX...../.XXXXX./.....XX/XXXXXX."
G['t'] = ".XX..../.XX..../XXXXXX./.XX..../.XX..../.XX..XX/..XXXX."
G['u'] = "//XX...XX/XX...XX/XX...XX/XX...XX/.XXXXXX"
G['v'] = "//XX...XX/XX...XX/.XX.XX./..XXX../...X..."
G['w'] = "//XX...XX/XX.X.XX/XX.X.XX/XXXXXXX/.XX.XX."
G['x'] = "//XX...XX/.XX.XX./..XXX../.XX.XX./XX...XX"
G['y'] = "//XX...XX/XX...XX/XX...XX/.XXXXXX/.....XX/.XXXXX."
G['z'] = "//XXXXXXX/....XX./..XXX../.XX..../XXXXXXX"
G['{'] = "...XXX./..XX.../..XX.../.XX..../..XX.../..XX.../...XXX."
G['|'] = "..XX.../..XX.../..XX.../..XX.../..XX.../..XX.../..XX..."
G['}'] = ".XXX.../...XX../...XX../....XX./...XX../...XX../.XXX..."
G['~'] = "...X.../...XX../...XXX./.XXXXXX/...XXX./...XX../...X..."   # right arrow (not a tilde):
                     # one cell where " >" took two; the shaft starts in column 1 so the
                     # figure before it keeps a gap
G[chr(127)] = "..X.X../.XXXXX./XX.X.XX/XX...../XX.X.XX/.XXXXX./..X.X.."   # credits sign

HILITE_ROWS = 3      # rows 0..2 of every cell take the highlight colour


def body(ch: str) -> np.ndarray:
    a = np.zeros((8, 8), dtype=bool)
    rows = G[ch].split("/") if G[ch] else []
    assert len(rows) <= 8, ch
    for y, r in enumerate(rows):
        assert len(r) in (0, 7), (ch, y, r)
        for x, c in enumerate(r):
            a[y, x] = c == "X"
    return a


def glyph(ch: str) -> np.ndarray:
    b = body(ch)
    out = np.zeros((8, 8), dtype=np.uint8)
    sh = np.zeros_like(b)
    sh[1:, 1:] = b[:-1, :-1]
    out[sh & ~b] = 2
    out[b] = 1
    hi = b.copy()
    hi[HILITE_ROWS:] = False
    out[hi] = 3
    return out


def build() -> np.ndarray:
    sheet = np.zeros((48, 128), dtype=np.uint8)
    for i in range(96):
        ch = chr(32 + i)
        sheet[(i // 16) * 8:(i // 16) * 8 + 8, (i % 16) * 8:(i % 16) * 8 + 8] = glyph(ch)
    return sheet


def main() -> int:
    out = HERE / "src"
    out.mkdir(exist_ok=True)
    img = Image.fromarray(build(), "P")
    img.putpalette(uipal.flat(uipal.TEXT) + [0] * (240 * 3))   # all four text sets ride along
    img.save(out / "font.png")
    print(f"wrote {out / 'font.png'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
