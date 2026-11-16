#!/usr/bin/env python3
"""gen_tuning.py — SUPERFORGE GT: the tuning art (tuning phase 1), pixel art
drawn in code like the other UI sheets.

  class_badges.png  the four class badges, C B A S: a chrome italic racing
                    letter, outlined and drop-shadowed, on a slanted plate in
                    the class's colour with a chrome rim — 32 x 32 for the
                    car shown, and a 16 x 16 version of each for the tune
                    shop's "fits" row; and the class-S works parts' three
                    pictures, in the same chrome and gold. One palette,
                    uipal.BADGE.
  part_icons.png    the other twenty parts, one 32 x 32 picture each of what the
                    component looks like (an ECU box, a valve, a camshaft, a
                    turbo's snail, ...). One palette, uipal.ICON (the 16 x 16
                    category icons' own), lit from the top left.

Both sheets are 128 px wide, 16-tile-wide OBJ sheets (pix.Sheet) with a JSON
of name -> first tile and size. The converter (tools/fgt/ui_convert.py) turns
them into fgt_badges.bin / fgt_parts.bin and adds the dimmed copy of each
palette the menus use for what a car cannot take.

Original art: letters, plates and parts are drawn here from primitives.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pix    # noqa: E402
import uipal  # noqa: E402

ROOT = HERE.parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import gen_game_data as CAT  # noqa: E402

# =============================================================================
# the badges
# =============================================================================
BK, CD, CM, CL, CW = 1, 2, 3, 4, 5
CLASS_INK = {"C": (6, 7), "B": (8, 9), "A": (10, 11), "S": (12, 13)}
HZ, GR = 14, 15

# a bold racing face, 13 x 16, drawn upright and sheared to italic below
BIG = {
    "C": ["....#########",
          "..###########",
          ".############",
          ".####.....###",
          "####.........",
          "####.........",
          "####.........",
          "####.........",
          "####.........",
          "####.........",
          "####.........",
          "####.........",
          ".####.....###",
          ".############",
          "..###########",
          "....#########"],
    "B": ["##########...",
          "###########..",
          "############.",
          "####....####.",
          "####....####.",
          "####...####..",
          "##########...",
          "###########..",
          "############.",
          "####.....####",
          "####.....####",
          "####.....####",
          "####....#####",
          "############.",
          "###########..",
          "##########..."],
    "A": ["....#####....",
          "...#######...",
          "..#########..",
          "..####.####..",
          ".####...####.",
          ".####...####.",
          "####.....####",
          "####.....####",
          "#############",
          "#############",
          "#############",
          "####.....####",
          "####.....####",
          "####.....####",
          "####.....####",
          "####.....####"],
    "S": ["..###########",
          ".############",
          "#############",
          "####.........",
          "####.........",
          "####.........",
          "############.",
          "#############",
          ".############",
          ".........####",
          ".........####",
          ".........####",
          ".........####",
          "#############",
          "############.",
          "###########.."],
}
# 6 x 8 for the small badges
SMALL = {
    "C": [".####.", "##..##", "##....", "##....", "##....", "##....", "##..##", ".####."],
    "B": ["#####.", "##..##", "##..##", "#####.", "##..##", "##..##", "##..##", "#####."],
    "A": ["..##..", ".####.", "##..##", "##..##", "######", "##..##", "##..##", "##..##"],
    "S": [".#####", "##....", "##....", ".####.", "....##", "....##", "....##", "#####."],
}
# the chrome down a 16-row letter: sky, the horizon, the ground, sky again
CHROME16 = [CW, CW, CL, CL, CL, CM, CM, HZ, CD, GR, GR, CM, CM, CL, CL, CW]
CHROME8 = [CW, CW, CW, CW, CL, CL, CL, CM]     # (too small for a horizon)


def mask(rows):
    return np.array([[ch == "#" for ch in r] for r in rows], dtype=bool)


def plate(w, h, slant, dark, mid, chamfer):
    """A slanted plate: a parallelogram leaning right by `slant` px over its
    height, corners cut, a chrome rim (light on the top edge, dark on the
    bottom), the class colour inside — mid above a diagonal, dark below."""
    a = pix.new(w, h)
    m = np.zeros((h, w), dtype=bool)
    for y in range(h):
        off = int(round((h - 1 - y) * slant / (h - 1)))
        x0, x1 = off, w - 1 - slant + off
        if y < chamfer:                     # the cut top-left and bottom-right
            x0 += chamfer - y
        if y > h - 1 - chamfer:
            x1 -= y - (h - 1 - chamfer)
        m[y, x0:x1 + 1] = True
    yy, xx = np.mgrid[0:h, 0:w]
    a[m] = mid
    a[m & (yy * 3 > xx * 1 + h * 1.4)] = dark          # the livery's split
    edge = m & ~(np.pad(m, 1)[2:, 1:-1] & np.pad(m, 1)[:-2, 1:-1]
                 & np.pad(m, 1)[1:-1, 2:] & np.pad(m, 1)[1:-1, :-2])
    a[edge] = CM
    a[edge & (yy <= 1)] = CL
    a[edge & (yy == 0) & (xx < w * 0.6)] = CW
    a[edge & (yy >= h - 2)] = CD
    return a, m


def letter_art(rows, chrome, slope):
    m = pix.shear(mask(rows), slope)
    a = np.zeros(m.shape, dtype=np.uint8)
    for y in range(m.shape[0]):
        a[y][m[y]] = chrome[y]
    return a


def badge_big(cls):
    dark, mid = CLASS_INK[cls]
    a = pix.new(32, 32)
    p, _m = plate(30, 24, 5, dark, mid, 3)
    pix.blit(a, p, 1, 4)
    let = letter_art(BIG[cls], CHROME16, 0.25)        # 17 x 16
    h, w = let.shape
    # a drop shadow and an outline, then the letter, centred on the plate
    x, y = 8, 8
    sh = np.zeros((32, 32), dtype=bool)
    sh[y + 1:y + 1 + h, x + 1:x + 1 + w] |= let != 0
    ol = np.zeros((32, 32), dtype=bool)
    ol[y:y + h, x:x + w] = let != 0
    a[pix.dilate8(ol) | pix.dilate4(sh)] = BK
    pix.blit(a, let, x, y)
    pix.outline(a, BK)
    return a


def badge_small(cls):
    dark, mid = CLASS_INK[cls]
    a = pix.new(16, 16)
    p, _m = plate(15, 13, 3, dark, mid, 2)
    pix.blit(a, p, 0, 1)
    let = letter_art(SMALL[cls], CHROME8, 0.25)       # 8 x 8
    h, w = let.shape
    x, y = 4, 3
    ol = np.zeros((16, 16), dtype=bool)
    ol[y:y + h, x:x + w] = let != 0
    a[pix.dilate4(ol)] = BK
    a[y + h, x + 1:x + w] = np.where(ol[y + h - 1, x:x + w - 1], BK, a[y + h, x + 1:x + w])
    pix.blit(a, let, x, y)
    pix.outline(a, BK)
    return a


# =============================================================================
# the parts (uipal.ICON)
# =============================================================================
K, D, M, L, W = 1, 2, 3, 4, 5
GD, G, GL = 6, 7, 8
BZD, BZ = 9, 10
R, U, C, N, P = 11, 12, 13, 14, 15


def cell():
    return pix.new(32, 32)


def grid():
    return np.mgrid[0:32, 0:32]


def shade_disc(a, cx, cy, r, base, lit, dark):
    """a disc lit from the top left: the lit crescent, the base, the shade."""
    yy, xx = grid()
    m = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    a[m] = base
    a[m & ((xx - cx + 0.45 * r) ** 2 + (yy - cy + 0.45 * r) ** 2 > (r * 1.05) ** 2)
      & (xx + yy < cx + cy)] = lit
    a[m & ((xx - cx - 0.45 * r) ** 2 + (yy - cy - 0.45 * r) ** 2 > (r * 1.05) ** 2)
      & (xx + yy > cx + cy)] = dark
    return m


def tiny_text(a, x, y, text, c):
    """a 3 x 5 pixel face for labels: E C U only."""
    glyphs = {"E": ["###", "#..", "##.", "#..", "###"],
              "C": [".##", "#..", "#..", "#..", ".##"],
              "U": ["#.#", "#.#", "#.#", "#.#", "###"]}
    for i, ch in enumerate(text):
        for j, r in enumerate(glyphs[ch]):
            for k, v in enumerate(r):
                if v == "#":
                    a[y + j, x + i * 4 + k] = c


def ecu():
    a = cell()
    # the box in three-quarter view: top face, front face, end face
    pix.poly(a, [(8, 8), (27, 8), (23, 12), (4, 12)], L)
    pix.rect(a, 4, 12, 23, 25, M)
    pix.poly(a, [(23, 12), (27, 8), (27, 21), (23, 25)], D)
    pix.rect(a, 5, 12, 22, 12, W)
    for x in range(9, 24, 3):                       # the cooling ribs on top
        pix.line(a, x, 9, x - 3, 11, M)
    pix.rect(a, 7, 15, 20, 21, U)                   # the label
    pix.rect(a, 7, 15, 20, 15, C)
    tiny_text(a, 8, 16, "ECU", W)
    pix.rect(a, 1, 16, 4, 21, K)                    # the plug
    for y in (17, 19):
        a[y, 2:4] = GL
    pix.path(a, [(1, 18), (0, 22), (0, 28), (3, 30)], R)     # the loom
    pix.path(a, [(1, 20), (1, 26), (4, 29)], U)
    return pix.outline(a, K)


def ellipse(a, cx, cy, rx, ry, c):
    yy, xx = grid()
    m = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
    a[m] = c
    return m


def port_polish():
    a = cell()
    # a cylinder head's flank with two ports: the left as cast (dark, rough),
    # the right ported and polished to a mirror, with the shine on it
    pix.poly(a, [(1, 6), (30, 6), (30, 27), (1, 27)], M)     # the head
    pix.rect(a, 1, 6, 30, 7, L)
    pix.rect(a, 1, 26, 30, 27, D)
    for x in (3, 15, 28):                                    # bolt bosses
        pix.rect(a, x - 1, 3, x + 1, 5, D)
        a[3, x - 1:x + 2] = L
    ellipse(a, 9.0, 17.0, 6.0, 7.0, K)                       # the cast port
    ellipse(a, 9.0, 17.5, 4.6, 5.6, D)
    ellipse(a, 9.0, 18.5, 3.0, 3.8, K)
    a[13, 6:8] = M
    a[16, 5] = M
    ellipse(a, 22.0, 17.0, 6.5, 7.5, K)                      # the polished port
    ellipse(a, 22.0, 17.0, 5.5, 6.5, W)
    ellipse(a, 22.0, 17.5, 4.2, 5.2, L)
    ellipse(a, 22.5, 18.5, 2.6, 3.4, C)
    ellipse(a, 23.0, 19.5, 1.4, 1.8, U)
    pix.line(a, 18, 13, 20, 11, W)
    for (x, y) in ((28, 9), (14, 24), (29, 23)):             # the shine
        a[y, x] = W
        a[y - 1, x] = C
        a[y + 1, x] = C
        a[y, x - 1] = C
        a[y, x + 1] = C
    return pix.outline(a, K)


def race_cams():
    a = cell()
    # twin camshafts, side by side: each a shaft with four egg-shaped lobes
    # standing proud of it, the noses turned different ways, and a gold
    # sprocket on its end — the lobes are what says "cam"
    yy, xx = grid()
    for row, cy in enumerate((9.5, 22.5)):
        pix.rect(a, 7, int(cy) - 1, 31, int(cy) + 1, M)      # the shaft
        a[int(cy) - 1, 7:32] = L
        a[int(cy) + 1, 7:32] = D
        for k, cx in enumerate((11.5, 17.5, 23.5, 29.0)):
            up = (k + row) % 2 == 0
            ny = cy - 3.2 if up else cy + 3.2
            lobe = (((xx - cx) / 2.6) ** 2 + ((yy - cy) / 3.0) ** 2 <= 1.0) \
                | (((xx - cx) / 1.8) ** 2 + ((yy - ny) / 2.2) ** 2 <= 1.0)
            a[lobe] = M
            a[lobe & (xx < cx - 0.5)] = L
            a[lobe & (xx > cx + 1.0)] = D
            a[lobe & (np.abs(xx - cx + 1.5) < 0.6) & (np.abs(yy - ny) < 1.2)] = W
            a[lobe & (np.abs(xx - cx - 2.6) < 0.6)] = K     # each lobe stands off the next
        gear(a, 4.5, cy, 3.4, G, GL, GD, 8)                 # the sprocket
    return pix.outline(a, K)


def turbo_kit():
    a = cell()
    pix.rect(a, 15, 2, 27, 8, M)                    # the outlet duct
    pix.rect(a, 15, 2, 27, 3, L)
    pix.rect(a, 15, 8, 27, 8, D)
    pix.rect(a, 27, 0, 29, 10, L)                   # its flange
    a[0:11, 29] = M
    shade_disc(a, 13.5, 18.5, 11.5, M, L, D)        # the snail
    pix.ring(a, 13.5, 18.5, 7.5, 8.5, D)            # the scroll's turn
    pix.disc(a, 13.5, 18.5, 6.5, K)                 # the inlet
    pix.disc(a, 13.5, 18.5, 5.0, D)
    yy, xx = grid()
    for k in range(6):                               # the compressor's blades
        ang = k * np.pi / 3
        for r in np.arange(1.5, 4.6, 0.5):
            x = int(round(13.5 + r * np.cos(ang + r * 0.35)))
            y = int(round(18.5 + r * np.sin(ang + r * 0.35)))
            a[y, x] = C
    pix.disc(a, 13.5, 18.5, 1.2, W)
    hot = ((xx - 13.5) ** 2 + (yy - 18.5) ** 2 <= 11.5 ** 2) & (yy > 26)
    a[hot] = BZ                                      # the hot side, below
    a[hot & (yy > 28)] = BZD
    return pix.outline(a, K)


def intercooler():
    a = cell()
    pix.rect(a, 6, 7, 25, 23, M)                    # the core
    for y in range(8, 23, 2):
        pix.rect(a, 6, y, 25, y, L)
        pix.rect(a, 6, y + 1, 25, y + 1, D)
    pix.rect(a, 2, 6, 6, 24, L)                     # end tanks
    pix.rect(a, 25, 6, 29, 24, M)
    a[6:25, 2] = W
    a[6:25, 29] = D
    pix.rect(a, 3, 2, 5, 6, U)                      # cold pipe in, hot pipe out
    a[2:6, 3] = C
    pix.rect(a, 26, 24, 28, 29, U)
    a[24:30, 26] = C
    pix.rect(a, 2, 1, 6, 2, L)
    pix.rect(a, 25, 29, 29, 30, L)
    return pix.outline(a, K)


def sport_exhaust():
    a = cell()
    pix.rect(a, 0, 15, 5, 17, M)                    # the pipe in
    a[15, 0:6] = L
    pix.rect(a, 5, 9, 21, 23, M)                    # the silencer
    pix.disc(a, 5.5, 16.0, 7.0, M)
    pix.disc(a, 21.0, 16.0, 7.0, M)
    yy, xx = grid()
    body = a == M
    a[body & (yy <= 11)] = L
    a[body & (yy == 10)] = W
    a[body & (yy >= 21)] = D
    pix.rect(a, 13, 9, 13, 23, D)                   # the seam
    pix.rect(a, 22, 13, 28, 19, L)                  # the tip
    pix.disc(a, 28.0, 16.0, 3.5, L)
    pix.disc(a, 28.3, 16.0, 2.2, K)
    a[13, 22:28] = W
    return pix.outline(a, K)


def race_manifold():
    a = cell()
    pix.rect(a, 1, 1, 29, 5, D)                     # the head flange
    pix.rect(a, 1, 1, 29, 1, M)
    for x in (4, 11, 18, 25):
        pix.rect(a, x - 1, 2, x + 1, 4, K)
    ends = [(4, 5), (11, 5), (18, 5), (25, 5)]
    for (x, y) in ends:                             # four primaries, sweeping in
        pts = [(x, y), (x, y + 6), (x + (16 - x) * 0.5, y + 13), (15, 23)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            pix.line(a, int(x0) - 1, int(y0), int(x1) - 1, int(y1), BZ, 3, 1)
    for (x, y) in ends:
        pts = [(x, y), (x, y + 6), (x + (16 - x) * 0.5, y + 13), (15, 23)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            pix.line(a, int(x0) - 1, int(y0), int(x1) - 1, int(y1), GL, 1, 1)
    pix.rect(a, 12, 22, 19, 26, BZD)                # the collector
    pix.rect(a, 13, 26, 18, 31, BZ)
    a[26:32, 13] = GL
    return pix.outline(a, K)


def gear(a, cx, cy, r, base, lit, dark, teeth):
    yy, xx = grid()
    ang = np.arctan2(yy - cy, xx - cx)
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    tooth = (np.cos(ang * teeth) > 0.1) & (rr <= r + 1.8) & (rr > r)
    a[tooth] = dark
    shade_disc(a, cx, cy, r, base, lit, dark)
    pix.disc(a, cx, cy, r * 0.35, K)
    pix.disc(a, cx, cy, r * 0.2, lit)


def close_ratios():
    a = cell()
    gear(a, 11.5, 12.5, 8.5, M, L, D, 12)
    gear(a, 23.0, 23.0, 5.5, G, GL, GD, 8)
    return pix.outline(a, K)


def light_flywheel():
    a = cell()
    # a flywheel seen at an angle — a thick disc, not a wheel: the gold ring
    # gear's teeth all round its edge, its face drilled with big holes
    yy, xx = grid()
    cx, cy, rx, ry = 15.5, 14.0, 14.5, 10.5
    th = 4
    side = (((xx - cx) / rx) ** 2 + ((yy - cy - th) / ry) ** 2 <= 1.0)
    a[side] = GD                                            # the ring gear's depth
    teeth = side & ((xx % 2) == 0) & (yy > cy + 2)
    a[teeth] = G
    face = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0)
    a[face] = G
    rim = face & ~(((xx - cx) / (rx - 2.2)) ** 2 + ((yy - cy) / (ry - 1.8)) ** 2 <= 1.0)
    a[rim & ((xx + yy) % 2 == 0)] = GL                      # the teeth, from above
    inner = (((xx - cx) / (rx - 2.2)) ** 2 + ((yy - cy) / (ry - 1.8)) ** 2 <= 1.0)
    a[inner] = M
    a[inner & (yy < cy - 4)] = L
    a[inner & (yy > cy + 5)] = D
    for k in range(6):                                      # lightening holes
        hx = cx + 7.6 * np.cos(k * np.pi / 3 + 0.2)
        hy = cy + 5.2 * np.sin(k * np.pi / 3 + 0.2)
        ellipse(a, hx, hy, 2.2, 1.6, K)
    ellipse(a, cx, cy, 3.0, 2.2, L)                         # the boss
    ellipse(a, cx, cy, 1.4, 1.0, K)
    return pix.outline(a, K)


def wheel(a, cx, cy, r_tyre, r_rim, rim_col, rim_lit, rim_dark, spokes):
    yy, xx = grid()
    shade_disc(a, cx, cy, r_tyre, D, M, K)
    pix.disc(a, cx, cy, r_rim + 0.8, K)
    shade_disc(a, cx, cy, r_rim, rim_col, rim_lit, rim_dark)
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    ang = np.arctan2(yy - cy, xx - cx)
    windows = (rr < r_rim - 1.2) & (rr > 2.6) & (np.cos(ang * spokes + 0.6) > 0.35)
    a[windows] = K
    pix.disc(a, cx, cy, 2.0, rim_lit)


def wide_wheels():
    a = cell()
    # the tread's width, seen past the near sidewall
    pix.disc(a, 19.5, 15.5, 13.5, K)
    shade_disc(a, 19.5, 15.5, 12.5, D, M, K)
    wheel(a, 14.5, 15.5, 13.5, 9.5, L, W, M, 5)
    return pix.outline(a, K)


def tyre(a, cx, cy, r, tread):
    yy, xx = grid()
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    ang = np.arctan2(yy - cy, xx - cx)
    shade_disc(a, cx, cy, r, D, M, K)
    if tread:
        blocks = (rr > r - 3.0) & (rr <= r) & (np.cos(ang * 18) > 0.3)
        a[blocks] = K
        a[blocks & (xx + yy < cx + cy - 6)] = D
    pix.disc(a, cx, cy, r * 0.48, 0)                # the bead: a tyre, no wheel
    pix.ring(a, cx, cy, r * 0.48, r * 0.48 + 1.2, K)


def sport_tyres():
    a = cell()
    tyre(a, 15.5, 15.5, 14.5, True)
    for k in range(0, 360, 45):                     # sidewall lettering, white
        x = int(round(15.5 + 10.3 * np.cos(np.radians(k - 70))))
        y = int(round(15.5 + 10.3 * np.sin(np.radians(k - 70))))
        a[y, x] = W
    return pix.outline(a, K)


def race_compound():
    a = cell()
    tyre(a, 15.5, 15.5, 14.5, False)                # a slick: no tread
    pix.ring(a, 15.5, 15.5, 9.6, 11.0, R)           # the compound's band
    yy, xx = grid()
    m = ((xx - 15.5) ** 2 + (yy - 15.5) ** 2 <= 14.5 ** 2) & ((xx - 15.5) ** 2 + (yy - 15.5) ** 2 > 12.8 ** 2) \
        & (xx + yy < 22) & (xx + yy > 12)
    a[m] = L                                         # the sheen on a slick
    return pix.outline(a, K)


def coil(a, x0, x1, y0, y1, n, col, lit, dark, back=None):
    """a coil spring seen from the side: n turns between rows y0 and y1, each
    turn the near half of an ellipse (sloping down to the right, lit) over
    the far half (sloping up, in shade) — so it reads round."""
    step = (y1 - y0) / n
    for k in range(n):
        y = y0 + k * step
        if back is not None:                        # the far half first
            pix.line(a, x0, int(round(y + step)), x1, int(round(y + step * 0.5)), back, 1, 2)
    for k in range(n):
        y = y0 + k * step
        pix.line(a, x0, int(round(y)), x1, int(round(y + step * 0.5)), col, 1, 2)
        a[int(round(y)), x0:x0 + 3] = lit
        a[int(round(y + step * 0.5)) + 1, x1 - 1:x1 + 1] = dark


def sport_springs():
    a = cell()
    # a coil spring, a little from above: each turn an ellipse, its far half
    # in shade behind, its near half lit in front
    yy, xx = grid()
    turns = [4.5 + 4.2 * k for k in range(6)]
    for cy in turns:
        ring = (((xx - 15.5) / 10.5) ** 2 + ((yy - cy) / 3.2) ** 2 <= 1.0) \
            & (((xx - 15.5) / 8.6) ** 2 + ((yy - cy) / 1.6) ** 2 > 1.0)
        a[ring & (yy < cy)] = BZD
    for cy in turns:
        ring = (((xx - 15.5) / 10.5) ** 2 + ((yy - cy) / 3.2) ** 2 <= 1.0) \
            & (((xx - 15.5) / 8.6) ** 2 + ((yy - cy) / 1.6) ** 2 > 1.0)
        near = ring & (yy >= cy)
        a[near] = R
        a[near & (xx < 12) & (yy < cy + 2)] = P
        a[near & (xx > 22)] = BZD
    return pix.outline(a, K)


def race_dampers():
    a = cell()
    # a shock absorber on its own (the springs are another part): the body,
    # the chrome shaft out of its top, an eye at each end, the adjuster knob
    pix.disc(a, 15.5, 2.8, 2.8, M)                          # top eye
    pix.disc(a, 15.5, 2.8, 1.1, K)
    pix.rect(a, 14, 5, 17, 12, W)                           # the shaft, chrome
    a[5:13, 17] = L
    pix.rect(a, 12, 11, 19, 12, D)                          # the seal cap
    pix.rect(a, 10, 13, 21, 27, U)                          # the body
    a[13:28, 10:12] = C
    a[13:28, 20:22] = K
    a[13:28, 19] = BZD
    pix.rect(a, 10, 13, 21, 13, C)
    for y in (17, 21):                                      # body bands
        pix.rect(a, 10, y, 21, y, D)
    pix.rect(a, 22, 15, 25, 18, R)                          # the adjuster
    a[15, 22:26] = P
    pix.disc(a, 15.5, 29.0, 2.8, M)                         # bottom eye
    pix.disc(a, 15.5, 29.0, 1.1, K)
    pix.rect(a, 13, 27, 18, 27, D)
    return pix.outline(a, K)


def pad(a, x0, y0, w, h):
    """a brake pad seen face on: a steel backing plate with its lugs, and on
    it a thick block of friction material with the wear slot down its middle."""
    pix.rect(a, x0, y0, x0 + w - 1, y0 + h - 1, M)
    pix.rect(a, x0, y0, x0 + w - 1, y0, L)
    pix.rect(a, x0 - 2, y0 + 1, x0, y0 + 3, M)              # the lugs
    pix.rect(a, x0 + w - 1, y0 + 1, x0 + w + 1, y0 + 3, M)
    bx0, by0, bx1, by1 = x0 + 2, y0 + 2, x0 + w - 3, y0 + h - 2
    pix.rect(a, bx0, by0, bx1, by1, BZ)
    pix.rect(a, bx0, by0, bx1, by0, GL)
    pix.rect(a, bx0, by1, bx1, by1, BZD)
    mid = (bx0 + bx1) // 2
    pix.rect(a, mid, by0 + 1, mid, by1 - 1, BZD)            # the slot


def sport_pads():
    a = cell()
    pad(a, 7, 2, 22, 11)
    pad(a, 3, 17, 22, 11)
    return pix.outline(a, K)


def big_discs():
    a = cell()
    yy, xx = grid()
    shade_disc(a, 14.5, 17.5, 13.5, L, W, M)
    pix.ring(a, 14.5, 17.5, 5.5, 6.5, D)
    for k in range(12):                              # cross-drilling
        for r in (8.5, 11.0):
            ang = k * np.pi / 6 + (0.26 if r > 10 else 0.0)
            a[int(round(17.5 + r * np.sin(ang))), int(round(14.5 + r * np.cos(ang)))] = K
    pix.disc(a, 14.5, 17.5, 5.0, M)                 # the hat
    for k in range(5):
        ang = k * 2 * np.pi / 5
        a[int(round(17.5 + 2.8 * np.sin(ang))), int(round(14.5 + 2.8 * np.cos(ang)))] = K
    # the caliper, red, over the disc's upper right
    cal = ((xx - 14.5) ** 2 + (yy - 17.5) ** 2 <= 15.2 ** 2) & ((xx - 14.5) ** 2 + (yy - 17.5) ** 2 > 9.0 ** 2) \
        & (yy < 14) & (xx > 15)
    a[cal] = R
    a[cal & (yy < 6)] = P
    a[cal & ((xx - 14.5) ** 2 + (yy - 17.5) ** 2 > 14.0 ** 2)] = BZD
    pix.rect(a, 22, 6, 25, 7, W)                    # its badge
    return pix.outline(a, K)


def light_seats():
    a = cell()
    # a bucket seat from the side: the shell, the bolster, the harness slot
    shell = [(9, 1), (17, 1), (19, 4), (19, 17), (28, 19), (29, 24), (26, 28),
             (10, 28), (7, 24), (7, 4)]
    pix.poly(a, shell, D)
    pix.poly(a, [(10, 3), (16, 3), (17, 5), (17, 19), (26, 21), (26, 24), (11, 24), (10, 21)], U)
    pix.rect(a, 11, 4, 12, 22, C)                   # the bolster's light edge
    pix.rect(a, 12, 6, 15, 8, K)                    # the harness slot
    pix.rect(a, 12, 24, 26, 25, M)
    pix.rect(a, 12, 28, 14, 31, M)                  # the mounts
    pix.rect(a, 22, 28, 24, 31, M)
    a[2, 9:17] = M
    return pix.outline(a, K)


def carbon_panels():
    a = cell()
    m = pix.poly(a, [(6, 3), (26, 3), (30, 27), (2, 27)], D)     # a bonnet
    yy, xx = grid()
    weave = ((xx // 2 + yy // 2) % 2 == 0)
    a[m & weave] = K
    a[m & ~weave & ((xx + yy) % 2 == 0)] = M
    streak = m & (np.abs((xx - yy) - 1) <= 1) & (yy > 5) & (yy < 22)
    a[streak] = L
    a[m & (np.abs((xx - yy) - 1) == 0) & (yy > 7) & (yy < 18)] = W
    edge = m & ~(np.pad(m, 1)[2:, 1:-1] & np.pad(m, 1)[:-2, 1:-1]
                 & np.pad(m, 1)[1:-1, 2:] & np.pad(m, 1)[1:-1, :-2])
    a[edge] = M
    a[edge & (yy <= 4)] = L
    return pix.outline(a, K)


def stripped_shell():
    a = cell()
    # a car's shell from the side, stripped to bare metal: no wheels, no
    # glass — through the empty windows, the roll cage
    body = [(1, 20), (3, 15), (9, 14), (13, 8), (22, 8), (27, 14), (30, 15),
            (31, 22), (1, 22)]
    pix.poly(a, body, M)
    pix.rect(a, 1, 22, 31, 23, D)
    pix.line(a, 4, 15, 29, 15, L)                           # the shoulder line
    a[14, 9:13] = L
    win = [(11, 14), (14, 10), (21, 10), (25, 14)]
    pix.poly(a, win, K)                                     # the empty windows
    pix.rect(a, 17, 10, 18, 14, M)                          # the B-pillar
    pix.path(a, [(14, 14), (16, 11), (21, 11), (24, 14)], W)   # the cage, through them
    pix.line(a, 15, 14, 20, 11, L)
    for cx in (7.5, 24.5):                                  # the empty wheel arches
        yy, xx = grid()
        arch = ((xx - cx) ** 2 + (yy - 22.5) ** 2 <= 4.6 ** 2) & (yy >= 18)
        a[arch] = 0
    pix.rect(a, 5, 25, 10, 27, D)                           # on stands
    pix.rect(a, 22, 25, 27, 27, D)
    pix.rect(a, 7, 23, 8, 25, L)
    pix.rect(a, 24, 23, 25, 25, L)
    return pix.outline(a, K)


def aero_kit():
    a = cell()
    # a rear wing on the car it sits on, from behind: the car's tail (its
    # window, lamps and tyres) gives the wing its scale and its place
    pix.rect(a, 2, 15, 29, 26, M)                           # the tail
    pix.rect(a, 2, 15, 29, 15, L)
    pix.poly(a, [(7, 15), (24, 15), (21, 10), (10, 10)], D)  # the rear window
    pix.line(a, 10, 11, 20, 11, U)
    pix.rect(a, 3, 18, 8, 20, R)                            # the lamps
    pix.rect(a, 23, 18, 28, 20, R)
    a[18, 3:9] = P
    a[18, 23:29] = P
    pix.rect(a, 11, 21, 20, 23, D)                          # the plate
    pix.rect(a, 2, 26, 29, 26, D)
    pix.rect(a, 2, 27, 7, 31, K)                            # the tyres
    pix.rect(a, 24, 27, 29, 31, K)
    pix.rect(a, 7, 6, 8, 14, L)                             # the uprights
    pix.rect(a, 23, 6, 24, 14, L)
    pix.rect(a, 0, 2, 31, 6, D)                             # the wing
    pix.rect(a, 0, 2, 31, 2, W)
    pix.rect(a, 0, 3, 31, 3, L)
    pix.rect(a, 0, 6, 31, 6, K)
    pix.rect(a, 0, 0, 1, 7, R)                              # its endplates, thin
    pix.rect(a, 30, 0, 31, 7, R)
    return pix.outline(a, K)


# =============================================================================
# the works parts (class S): drawn in the badges' palette (uipal.BADGE) — the
# chrome and gold of the class — and kept on the badges' sheet (the parts'
# sheet is full at twenty: fgt_show.asm)
def quali_map():
    a = pix.new(32, 32)
    # the works engine map: a gold chip with chrome pins, its window showing
    # the power curve it was written for
    for k in range(5):
        x = 7 + 4 * k
        pix.rect(a, x, 1, x + 1, 4, CL)                     # pins, four sides
        pix.rect(a, x, 27, x + 1, 30, CM)
        pix.rect(a, 1, x, 4, x + 1, CL)
        pix.rect(a, 27, x, 30, x + 1, CM)
    pix.rect(a, 5, 5, 26, 26, 12)                           # the gold body
    pix.rect(a, 5, 5, 26, 6, 13)
    a[5:27, 5] = 13
    pix.rect(a, 9, 9, 22, 22, BK)                           # the window
    pix.rect(a, 10, 10, 21, 21, HZ)
    for x in range(10, 22, 3):
        a[10:22, x] = 8
    pix.path(a, [(10, 20), (13, 18), (16, 14), (19, 11), (21, 11)], CW)   # the curve
    pix.path(a, [(10, 21), (13, 19), (16, 15), (19, 12), (21, 12)], 13)
    a[25, 24] = CW
    return pix.outline(a, BK)


def venturi_floor():
    a = pix.new(32, 32)
    # the car's floor from behind and low down, between the rear tyres: the
    # diffuser's tunnels rising out from under it, chrome strakes between
    # them, gold trim on the lip, and the air leaving
    pix.rect(a, 0, 4, 5, 25, BK)                            # the tyres
    pix.rect(a, 26, 4, 31, 25, BK)
    pix.rect(a, 1, 5, 4, 24, CD)
    pix.rect(a, 27, 5, 30, 24, CD)
    for y in range(7, 24, 3):
        a[y, 1:5] = BK
        a[y, 27:31] = BK
    pix.rect(a, 6, 2, 25, 7, CM)                            # the bumper above
    pix.rect(a, 6, 2, 25, 2, CW)
    pix.poly(a, [(6, 8), (25, 8), (24, 23), (7, 23)], HZ)   # the diffuser
    for x0, x1 in ((9, 10), (13, 13), (18, 18), (22, 21)):  # the strakes
        pix.line(a, x0, 8, x1, 23, CL, 2, 1)
    pix.rect(a, 6, 23, 25, 25, 12)                          # the gold lip
    pix.rect(a, 6, 23, 25, 23, 13)
    for x in (9, 15, 21):                                   # the air, leaving
        pix.line(a, x, 27, x, 31, 9)
    return pix.outline(a, BK)


def carbon_brakes():
    a = pix.new(32, 32)
    yy, xx = np.mgrid[0:32, 0:32]
    cx, cy, r = 14.5, 17.5, 13.5
    disc_m = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    a[disc_m] = CD                                          # carbon-ceramic: dark,
    a[disc_m & ((xx * 7 + yy * 3) % 5 == 0)] = HZ           # flecked
    a[disc_m & (xx + yy < cx + cy - 10)] = CM
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    a[disc_m & (rr > r - 1.2)] = CM
    for k in range(10):                                     # the vanes' holes
        ang = k * np.pi / 5
        a[int(round(cy + 9.5 * np.sin(ang))), int(round(cx + 9.5 * np.cos(ang)))] = BK
    pix.disc(a, cx, cy, 5.5, CL)                            # the hat, chrome
    pix.disc(a, cx, cy, 2.0, BK)
    a[(rr <= 15.0) & (rr > 8.5) & (yy < 15) & (xx > 15)] = 12   # the caliper, gold
    a[(rr <= 15.0) & (rr > 8.5) & (yy < 7) & (xx > 15)] = 13
    pix.rect(a, 21, 6, 25, 7, CW)                           # its badge
    return pix.outline(a, BK)


PART_ART = [ecu, port_polish, race_cams, turbo_kit, intercooler, sport_exhaust,
            race_manifold, close_ratios, light_flywheel, wide_wheels, sport_tyres,
            race_compound, sport_springs, race_dampers, sport_pads, big_discs,
            light_seats, carbon_panels, stripped_shell, aero_kit]
WORKS_ART = [quali_map, venturi_floor, carbon_brakes]
assert len(PART_ART) + len(WORKS_ART) == len(CAT.PARTS)
assert all(CAT.PARTS[len(PART_ART) + k][6] == "WORKS" for k in range(len(WORKS_ART)))


def build_badges():
    # rows 0-1 (cells): the four 32 x 32 badges. Rows 2-3: the second band of
    # the OBJ sheet — its first 32 x 32 slot the four 16 x 16 badges (C B over
    # A S), its other three the works parts' pictures, PART_20.. (fgt_show.asm)
    sh = pix.Sheet(4)
    for k, cls in enumerate(CAT.CLASSES):
        sh.put(f"BADGE_{cls}", 2 * k, 0, badge_big(cls), 2, 2, note=f"class {cls}, 32x32")
    for k, cls in enumerate(CAT.CLASSES):
        sh.put(f"MINI_{cls}", k % 2, 2 + k // 2, badge_small(cls), note=f"class {cls}, 16x16")
    for k, f in enumerate(WORKS_ART):
        p = len(PART_ART) + k
        sh.put(f"PART_{p}", 2 + 2 * k, 2, f(), 2, 2, note=CAT.PARTS[p][0])
    return sh


def build_parts():
    sh = pix.Sheet(10)                   # five rows of four 32 x 32s
    for i, f in enumerate(PART_ART):                 # (the works parts: build_badges)
        sh.put(f"PART_{i}", 2 * (i % 4), 2 * (i // 4), f(), 2, 2, note=CAT.PARTS[i][0])
    return sh


def main() -> int:
    out = HERE / "src"
    out.mkdir(exist_ok=True)
    b = build_badges()
    pix.save_indexed(b.a, uipal.flat(uipal.BADGE), out / "class_badges.png")
    pix.save_json({"sprites": b.names}, out / "class_badges.json")
    p = build_parts()
    pix.save_indexed(p.a, uipal.flat(uipal.ICON), out / "part_icons.png")
    pix.save_json({"sprites": p.names}, out / "part_icons.json")
    print(f"wrote {out / 'class_badges.png'} and {out / 'part_icons.png'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
