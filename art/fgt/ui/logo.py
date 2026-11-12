#!/usr/bin/env python3
"""logo.py — SUPERFORGE GT: the title logo, drawn pixel by pixel.

Original lettering (no typeface, no existing logotype): every letter is a
polyline on a 7x10 grid, stroked with a broad rectangular pen, clipped at the
corners, sheared into an italic. SUPERFORGE is set in chrome — sky tones
above a dark horizon band, warm ground tones below — and GT, half as tall
again, burns from white through gold to red, trailing three speed bars.

draw(canvas_rgb) paints the logo onto a 256x224 RGB array at 1x and returns
the mask of pixels it touched, so the quantiser can keep them exact.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pix    # noqa: E402
import uipal  # noqa: E402

# colours: the three text colours are reused so the logo, the PRESS START line
# and the picture can all live in palette 0
WHITE = uipal.TEXT[3]
PALE = uipal.TEXT[1]
BLACK = uipal.TEXT[2]
MIDBLUE = (96, 136, 224)
NAVY = (24, 40, 112)
GOLD = (248, 208, 72)
ORANGE = (240, 128, 24)
RED = (216, 40, 32)
DKRED = (120, 24, 24)
LOGO_COLOURS = [MIDBLUE, NAVY, GOLD, ORANGE, RED, DKRED]      # beyond the text three

GLYPHS = {
    "S": [[(6, 1), (5, 0), (1, 0), (0, 1), (0, 3), (1, 4), (5, 4), (6, 5), (6, 8), (5, 9), (1, 9), (0, 8)]],
    "U": [[(0, 0), (0, 8), (1, 9), (5, 9), (6, 8), (6, 0)]],
    "P": [[(0, 9), (0, 0), (5, 0), (6, 1), (6, 4), (5, 5), (0, 5)]],
    "E": [[(6, 0), (0, 0), (0, 9), (6, 9)], [(0, 4), (5, 4)]],
    "R": [[(0, 9), (0, 0), (5, 0), (6, 1), (6, 4), (5, 5), (0, 5)], [(3, 5), (6, 9)]],
    "F": [[(6, 0), (0, 0), (0, 9)], [(0, 4), (5, 4)]],
    "O": [[(1, 0), (5, 0), (6, 1), (6, 8), (5, 9), (1, 9), (0, 8), (0, 1), (1, 0)]],
    "G": [[(6, 1), (5, 0), (1, 0), (0, 1), (0, 8), (1, 9), (5, 9), (6, 8), (6, 5), (3, 5)]],
    "T": [[(0, 0), (6, 0)], [(3, 0), (3, 9)]],
}


def word_mask(text, sx, sy, pw, ph, gap, slope):
    glyphs = []
    for ch in text:
        paths = [[(int(round(x * sx)), int(round(y * sy))) for (x, y) in pa] for pa in GLYPHS[ch]]
        w = int(round(6 * sx)) + pw
        h = int(round(9 * sy)) + ph
        a = np.zeros((h, w), dtype=bool)
        for pa in paths:
            pix.path(a, pa, True, pw, ph)
        glyphs.append(a)
    h = glyphs[0].shape[0]
    w = sum(g.shape[1] + gap for g in glyphs) - gap
    m = np.zeros((h, w), dtype=bool)
    x = 0
    for g in glyphs:
        m[:, x:x + g.shape[1]] = g
        x += g.shape[1] + gap
    return pix.shear(m, slope)


def banded(mask, bands, blend=True):
    """fill a mask with horizontal colour bands [(rows, colour), ...]; where
    two bands meet, one row is a checker of the two (a restrained blend)."""
    h, w = mask.shape
    row_col = []
    for rows, c in bands:
        row_col += [c] * rows
    row_col = (row_col + [bands[-1][1]] * h)[:h]
    out = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        out[y, :] = row_col[y]
        if blend and y + 1 < h and row_col[y + 1] != row_col[y] and y > 0 and row_col[y - 1] == row_col[y]:
            out[y, (np.arange(w) + y) % 2 == 0] = row_col[y + 1]
    return out


def stamp(canvas, touched, mask, fill_rgb, x, y, outline=2, shadow=(2, 2)):
    """paint fill where mask, a black outline around it and a hard shadow."""
    h, w = mask.shape
    pad = outline + max(shadow) + 1
    big = np.zeros((h + pad * 2, w + pad * 2), dtype=bool)
    big[pad:pad + h, pad:pad + w] = mask
    ol = big.copy()
    for _ in range(outline):
        ol = pix.dilate8(ol)
    sh = np.zeros_like(ol)
    sh[shadow[1]:, shadow[0]:] = ol[:ol.shape[0] - shadow[1], :ol.shape[1] - shadow[0]]
    dark = ol | sh
    y0, x0 = y - pad, x - pad
    reg = canvas[y0:y0 + big.shape[0], x0:x0 + big.shape[1]]
    tr = touched[y0:y0 + big.shape[0], x0:x0 + big.shape[1]]
    reg[dark] = BLACK
    tr[dark] = True
    fill = np.zeros((big.shape[0], big.shape[1], 3), dtype=np.uint8)
    fill[pad:pad + h, pad:pad + w] = fill_rgb
    reg[big] = fill[big]


def draw(canvas, top=8):
    """paint the logo; returns the mask of logo pixels."""
    touched = np.zeros(canvas.shape[:2], dtype=bool)

    # ---- SUPERFORGE: chrome
    m = word_mask("SUPERFORGE", 2, 2.5, 5, 3, 3, 0.25)
    chrome = banded(m, [(2, WHITE), (6, PALE), (4, MIDBLUE), (2, NAVY),
                        (5, GOLD), (5, ORANGE), (2, DKRED)], blend=False)
    x = (256 - m.shape[1]) // 2 - 1
    stamp(canvas, touched, m, chrome, x, top, outline=1, shadow=(2, 2))

    # ---- GT: hot
    g = word_mask("GT", 3, 3, 8, 5, 5, 0.27)
    hot = banded(g, [(2, WHITE), (7, GOLD), (8, ORANGE), (10, RED), (5, DKRED)])
    gx = 256 - g.shape[1] - 30
    gy = top + m.shape[0] + 6
    # speed bars trailing left of GT, aligned to its gold / orange / red bands
    for k, (c, yy, length) in enumerate([(GOLD, gy + 3, 118), (ORANGE, gy + 13, 100), (RED, gy + 23, 82)]):
        bar = np.ones((5, length), dtype=bool)
        # a tapering, broken tail: the bar thins out to dashes on the left
        for i in range(length):
            if i < 30 and (i // 3) % 2 == 0:
                bar[:, i] = False
            elif i < 52 and (i // 5) % 4 == 0:
                bar[:, i] = False
        bar = pix.shear(bar, 0.27)
        bx = gx - 6 - length + int(round((g.shape[0] - (yy - gy) - 5) * 0.27)) + 2
        fill = np.zeros((bar.shape[0], bar.shape[1], 3), dtype=np.uint8)
        fill[:] = c
        fill[0] = WHITE if k == 0 else (GOLD if k == 1 else ORANGE)
        stamp(canvas, touched, bar, fill, bx, yy, outline=1, shadow=(1, 1))
    stamp(canvas, touched, g, hot, gx, gy)
    return touched


if __name__ == "__main__":
    from PIL import Image
    c = np.zeros((224, 256, 3), dtype=np.uint8)
    yy = np.mgrid[0:224, 0:256][0]
    c[..., 0] = 40 + yy // 2
    c[..., 1] = 16 + yy // 6
    c[..., 2] = 90 - yy // 6
    draw(c)
    out = HERE / "sheets"
    out.mkdir(exist_ok=True)
    Image.fromarray(c[:96]).resize((1024, 384), Image.NEAREST).save(out / "logo_test.png")
    print("wrote", out / "logo_test.png")
