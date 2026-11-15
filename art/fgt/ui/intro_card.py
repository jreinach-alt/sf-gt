#!/usr/bin/env python3
"""intro_card.py — SUPERFORGE GT power-on intro: the SuperForge card, rasterised.

The kit's own logo (src/superforge-logo.svg, a copy of the kit repository's
`.github/superforge-logo.svg`) is a 400x140 card: a near-black panel crossed
by faint diagonal lines, the word SuperForge with BUILD WORLDS IN 16 BITS
under it, and on the right a round emblem — a ring and four coloured discs.

The intro rolls the EMBLEM in as a tyre (sprites, tools/fgt/intro_fx.py draws
those from the SVG's geometry) and then fades the rest of the card in behind
it. This script draws that rest — the card without its emblem — at the scale
the intro uses (0.6: the emblem's ring 53 px across), placed so the emblem's
slot is where the roll stops, and extended to the whole screen:

  * the panel colour (#0d1117) everywhere;
  * the diagonal lines as one-pixel 45-degree lines, every 24 px, in the
    SVG's stroke colour at its 50 % opacity over the panel. (The SVG's are
    0.7 units wide at 44 degrees, 45 units apart: at 0.6 scale that is a
    0.4-px line 27 px apart, which the SNES's pixels would lose; 45 degrees
    and 24 px make them repeat every three tiles, so a whole screen of them
    is nine tiles);
  * the two text lines rendered by cairosvg from the SVG's own text elements
    (font, weight, size, spacing and colour as written there) and laid over
    the lines.

Since round 2 the intro shows the card as two layers (tools/fgt/intro_fx.py):
the words, cut from this PNG (every pixel that is not the panel or one of
these lines), stay put on BG1, and the lines are drawn again by intro_fx.py
as dashes in the SVG's stroke colour at full strength, scrolling down-left on
BG2. The PNG's own lines (and their 50 % colour) are only what the cut
recognises as "not the words".

The output, src/intro_card.png (256x224 RGB), is the COMMITTED source the
build reads: the text depends on the fonts the rasterising machine resolves
for the SVG's font list, so the build does not re-rasterise. Made with
cairosvg 2.7.1 (pip) on a machine whose fontconfig resolved the SVG's
`-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif` to its default
sans; re-run only to change the card:

    pip install cairosvg==2.7.1
    python3 art/fgt/ui/intro_card.py
"""
from __future__ import annotations

import io
import sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SVG = HERE / "src" / "superforge-logo.svg"
OUT = HERE / "src" / "intro_card.png"
NS = "{http://www.w3.org/2000/svg}"
ET.register_namespace("", NS[1:-1])

SCALE = 0.6                 # SVG units -> screen pixels (tools/fgt/intro_fx.py)
ORIGIN = (8, 70)            # where the SVG's (0, 0) lands on the screen
LINE_PERIOD = 24            # px between the lines along a row
LINE_PHASE = 5              # a line where (x + y) % LINE_PERIOD == LINE_PHASE
W, H = 256, 224
SUPER = 4                   # text rendered at 4x, coverage averaged down


def hexrgb(s):
    s = s.lstrip("#")
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


def parse():
    root = ET.parse(SVG).getroot()
    g = root.find(f"{NS}g")
    bg = hexrgb(g.find(f"{NS}rect").get("fill"))
    lines = g.find(f"{NS}g[@stroke]")
    stroke = hexrgb(lines.get("stroke"))
    opacity = float(lines.get("opacity"))
    texts = g.findall(f"{NS}text")
    return root, bg, stroke, opacity, texts


def text_coverage(root, text):
    """one of the SVG's text elements alone, at the intro's scale and place:
    its coverage per screen pixel (cairosvg renders it at SUPER times the
    size; the alpha is box-averaged down, so the edges are grey coverage and
    never the colour fringes of a sub-pixel renderer)."""
    import cairosvg
    vb_x = -ORIGIN[0] / SCALE
    vb_y = -ORIGIN[1] / SCALE
    attrs = " ".join(f"{k}={quoteattr(v)}" for k, v in root.attrib.items()
                     if k in ("font-family", "font-weight"))
    body = ET.tostring(text, encoding="unicode")
    body = body.replace(' xmlns="http://www.w3.org/2000/svg"', "")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" {attrs} '
           f'viewBox="{vb_x} {vb_y} {W / SCALE} {H / SCALE}" '
           f'width="{W * SUPER}" height="{H * SUPER}">{body}</svg>')
    png = cairosvg.svg2png(bytestring=svg.encode())
    al = np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"), dtype=np.float64)[..., 3] / 255.0
    return al.reshape(H, SUPER, W, SUPER).mean(axis=(1, 3))


def main() -> int:
    root, bg, stroke, opacity, texts = parse()
    line = stroke * opacity + bg * (1 - opacity)
    a = np.empty((H, W, 3), dtype=np.float64)
    a[:] = bg
    yy, xx = np.mgrid[0:H, 0:W]
    a[(xx + yy) % LINE_PERIOD == LINE_PHASE] = line
    for t in texts:
        cov = text_coverage(root, t)[..., None]
        a = hexrgb(t.get("fill")) * cov + a * (1 - cov)
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)).save(OUT)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
