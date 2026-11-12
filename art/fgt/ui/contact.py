#!/usr/bin/env python3
"""contact.py — SUPERFORGE GT interface: contact sheets of the pixel sources.

Reads art/fgt/ui/src/*.png (+ .json) and writes enlarged review sheets to
art/fgt/ui/sheets/. These are for looking at; the mock-ups (mockups.py) are
the ones built from the converter's actual output.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
OUT = HERE / "sheets"


def load(name):
    img = Image.open(SRC / name)
    pal = np.array(img.getpalette()[:768], dtype=np.uint8).reshape(-1, 3)
    return np.asarray(img), pal


def to_rgb(a, pal, bg):
    rgb = pal[a]
    rgb[a == 0] = bg
    return rgb


def enlarge(rgb, k):
    return np.repeat(np.repeat(rgb, k, axis=0), k, axis=1)


def over_bands(a, pal, bands, k=4):
    """the same sheet over several background colours, stacked."""
    rows = [enlarge(to_rgb(a, pal, b), k) for b in bands]
    return np.concatenate(rows, axis=0)


def text(canvas, font, pal, x, y, s, pset=0):
    for i, ch in enumerate(s):
        o = ord(ch) - 32
        g = font[(o // 16) * 8:(o // 16) * 8 + 8, (o % 16) * 8:(o % 16) * 8 + 8]
        reg = canvas[y:y + 8, x + i * 8:x + i * 8 + 8]
        if reg.shape[:2] != (8, 8):
            continue
        for c in (1, 2, 3):
            reg[g == c] = pal[pset * 4 + c]


def main() -> int:
    OUT.mkdir(exist_ok=True)
    sys.path.insert(0, str(HERE))
    import uipal
    tpal = np.array([uipal.snap555(c) for c in uipal.TEXT], dtype=np.uint8)

    # --- font
    font, _ = load("font.png")
    c = np.zeros((176, 256, 3), np.uint8)
    c[:88] = (12, 17, 36)
    c[88:] = (36, 80, 168)
    lines = [("SUPERFORGE GT   PRESS START", 0), ("The quick brown fox jumps over", 0),
             ("the lazy dog. 0123456789 km/h", 0), ("TUNE SHOP  \x7f 12,500  Lv.3 +15%", 1),
             ("NOVALUX S 480ps 1,240kg 4WD", 2), ("+12  GAIN   OK   AFFORDABLE", 3),
             ("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~", 0)]
    for base in (4, 92):
        for i, (l, p) in enumerate(lines):
            text(c, font, tpal, 4, base + i * 10, l, p)
    raw, rawpal = load("font.png")                # every glyph, in ASCII order
    Image.fromarray(over_bands(raw, rawpal, [(12, 17, 36), (36, 80, 168), (150, 90, 60)], 6)).save(
        OUT / "font_glyphs.png")
    Image.fromarray(enlarge(c, 4)).save(OUT / "font_sheet.png")

    # --- panels: an assembled demo
    if (SRC / "panels.png").exists():
        pa, ppal = load("panels.png")
        names = json.loads((SRC / "panels.json").read_text())["tiles"]

        def tile(n):
            i = names[n]
            return pa[(i // 16) * 8:(i // 16) * 8 + 8, (i % 16) * 8:(i % 16) * 8 + 8]

        W, H = 256, 160
        yy, xx = np.mgrid[0:H, 0:W]
        c = np.stack([20 + xx // 8 + yy // 6, 28 + yy // 5, 60 + xx // 6 + yy // 8], -1).astype(np.uint8)
        c[(xx // 8 + yy // 8) % 2 == 0] += 10

        def put(n, tx, ty):
            t = tile(n)
            reg = c[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            reg[t != 0] = ppal[t][t != 0]

        def frame(style, x0, y0, w, h):
            for j in range(h):
                for i in range(w):
                    v = "T" if j == 0 else ("B" if j == h - 1 else "")
                    hh = "L" if i == 0 else ("R" if i == w - 1 else "")
                    put(f"{style}_{(v + hh) or 'C'}", x0 + i, y0 + j)

        frame("GLASS", 1, 1, 18, 14)
        frame("HEAD", 2, 2, 16, 2)
        text(c, font, tpal, 28, 20, "TUNE SHOP", 0)
        for i, (lab, cells) in enumerate([("POWER", "FF FF FF FG GG EE EE EE"),
                                          ("GRIP", "FF FF FE EE EE EE EE EE"),
                                          ("WEIGHT", "FF FF FL LL LE EE EE EE"),
                                          ("BRAKES", "FF FF FF FF FF GE EE EE")]):
            y = 5 + i * 2
            text(c, font, tpal, 20, y * 8, lab, 2)
            for k, s in enumerate(cells.split()):
                put(f"STAT_{s}", 10 + k, y)
        for i in range(3):
            put(["SEL_L", "SEL_M", "SEL_R"][0], 2, 13)
        for i in range(3, 16):
            put("SEL_M", i, 13)
        put("SEL_R", 16, 13)
        text(c, font, tpal, 28, 13 * 8, "Sports exhaust", 0)
        for i in range(2, 18):
            put("DIV_H", i, 12)
        put("HEAD1_L", 20, 1)
        for i in range(21, 30):
            put("HEAD1_M", i, 1)
        put("HEAD1_R", 30, 1)
        text(c, font, tpal, 21 * 8, 8, "GARAGE", 0)
        frame("GLASS", 20, 3, 11, 6)
        text(c, font, tpal, 21 * 8 + 4, 4 * 8 + 2, "\x7f 12,500", 1)
        for k, n in enumerate(["ARROW_UP", "ARROW_DOWN", "ARROW_LEFT", "ARROW_RIGHT", "DIV_V", "FILL_MESH"]):
            put(n, 21 + k, 6)
        for j in range(11, 18):
            for i in range(20, 31):
                put("FILL_MESH", i, j)
        Image.fromarray(enlarge(c, 4)).save(OUT / "panels_demo.png")
        raw = over_bands(pa, ppal, [(0, 0, 0), (60, 70, 100)], 6)
        Image.fromarray(raw).save(OUT / "panels_sheet.png")

    # --- sprite sheets
    for name in ("icons", "hud_obj", "digits", "fx"):
        if (SRC / f"{name}.png").exists():
            a, pal = load(f"{name}.png")
            bands = [(24, 30, 52), (90, 110, 150), (70, 72, 78)] if name == "icons" else \
                    [(96, 150, 230), (70, 72, 78), (230, 140, 80)]
            Image.fromarray(over_bands(a, pal, bands, 4)).save(OUT / f"{name}_sheet.png")
    print(f"wrote sheets to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
