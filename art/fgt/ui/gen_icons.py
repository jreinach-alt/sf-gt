#!/usr/bin/env python3
"""gen_icons.py — SUPERFORGE GT: the 16x16 menu icons (4bpp sprites, one
16-colour palette — uipal.ICON).

Each icon is drawn from 1x primitives inside the 14x14 interior of its cell
and then given a one-pixel dark outline, so every icon holds its shape over
any backdrop. Light comes from the top-left throughout.

Writes art/fgt/ui/src/icons.png (128 px wide = an 8-cell / 16-tile-wide OBJ
sheet) and icons.json (name -> first tile, size).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pix    # noqa: E402
import uipal  # noqa: E402

K, D, M, L, W = 1, 2, 3, 4, 5
GD, G, GL = 6, 7, 8
BZD, BZ = 9, 10
R, U, C, N, P = 11, 12, 13, 14, 15
LEG = {"k": K, "d": D, "m": M, "l": L, "w": W, "G": GD, "g": G, "y": GL,
       "B": BZD, "b": BZ, "r": R, "u": U, "c": C, "n": N, "p": P}


def cell():
    return pix.new(16, 16)


def engine():
    a = cell()
    pix.rect(a, 5, 2, 10, 3, R)          # intake plenum
    pix.rect(a, 5, 2, 9, 2, GL)
    pix.rect(a, 7, 4, 8, 4, M)           # neck
    pix.rect(a, 3, 5, 12, 11, M)         # block
    pix.rect(a, 3, 5, 12, 5, L)
    pix.rect(a, 3, 6, 3, 10, L)
    pix.rect(a, 12, 6, 12, 11, D)
    pix.rect(a, 4, 11, 12, 11, D)
    for x in (5, 7, 9):                  # the cylinder bank
        pix.rect(a, x, 7, x, 9, K)
        a[7, x + 1] = W
    pix.rect(a, 1, 7, 1, 10, L)          # pulley
    pix.rect(a, 2, 8, 2, 9, D)
    pix.rect(a, 13, 7, 14, 8, L)         # exhaust stub
    a[8, 13:15] = D
    pix.rect(a, 5, 12, 10, 13, D)        # sump
    pix.rect(a, 5, 12, 10, 12, M)
    return pix.outline(a, K)


def turbo():
    a = cell()
    pix.rect(a, 7, 2, 13, 5, M)          # outlet duct
    pix.rect(a, 7, 2, 13, 2, L)
    pix.rect(a, 13, 1, 14, 6, L)         # flange
    pix.rect(a, 14, 2, 14, 6, M)
    pix.disc(a, 6.5, 9.0, 5.6, M)        # snail housing
    yy, xx = np.mgrid[0:16, 0:16]
    rim = pix.ring(cell(), 6.5, 9.0, 4.3, 5.6, 1)
    a[rim & (xx + yy < 15)] = L
    a[rim & (xx + yy > 19)] = D
    pix.disc(a, 6.5, 9.0, 3.3, K)        # inlet
    pix.disc(a, 6.5, 9.0, 2.4, D)
    for (x, y) in ((6, 7), (5, 9), (7, 11), (8, 9), (6, 8), (7, 10)):
        a[y, x] = C                       # compressor blades
    a[9, 6] = W
    a[9, 7] = W
    return pix.outline(a, K)


def exhaust():
    a = cell()
    for (x0, y0) in ((1, 2), (3, 8)):            # twin pipes, the near one lower
        pix.rect(a, x0, y0, x0 + 8, y0 + 5, M)
        pix.rect(a, x0, y0, x0 + 8, y0 + 1, L)
        pix.rect(a, x0, y0 + 5, x0 + 8, y0 + 5, D)
        cx, cy = x0 + 9.0, y0 + 2.5
        pix.disc(a, cx, cy, 3.1, L)              # rolled tip
        yy, xx = np.mgrid[0:16, 0:16]
        m = pix.disc(cell(), cx, cy, 3.1, 1, mask_only=True)
        a[m & (xx + yy > cx + cy + 2)] = M
        pix.disc(a, cx + 0.3, cy, 1.8, K)        # the bore
        a[int(cy) - 2, int(cx) - 1] = W
    return pix.outline(a, K)


def gearbox():
    a = cell()
    for x in (3, 7, 11):                 # the H gate
        pix.rect(a, x, 4, x + 1, 13, L)
        pix.rect(a, x + 1, 4, x + 1, 13, M)
    pix.rect(a, 3, 8, 12, 9, L)
    pix.rect(a, 3, 9, 12, 9, M)
    pix.disc(a, 11.5, 3.5, 2.3, R)       # the knob, in fifth
    a[2, 11] = W
    a[3, 10] = W
    return pix.outline(a, K)


def tyres():
    a = cell()
    pix.disc(a, 7.5, 7.5, 6.6, D)        # rubber
    yy, xx = np.mgrid[0:16, 0:16]
    rim = pix.ring(cell(), 7.5, 7.5, 5.4, 6.6, 1)
    a[rim & (xx + yy < 13)] = M
    a[rim & (xx + yy > 18)] = K        # the shadowed shoulder
    for (x, y) in ((4, 2), (2, 4), (1, 7)):
        a[y, x] = L                       # light catching the tread
    pix.disc(a, 7.5, 7.5, 3.7, L)        # wheel
    pix.ring(a, 7.5, 7.5, 2.9, 3.7, M)
    a[4, 6:9] = W
    a[5, 5] = W
    for (x, y) in ((7, 5), (8, 5), (5, 7), (5, 8), (10, 7), (10, 8), (7, 10), (8, 10)):
        a[y, x] = D                       # spoke windows
    pix.rect(a, 7, 7, 8, 8, K)           # hub
    return pix.outline(a, K)


def suspension():
    a = cell()
    pix.rect(a, 5, 1, 10, 2, L)          # top mount
    pix.rect(a, 5, 2, 10, 2, M)
    pix.rect(a, 7, 3, 8, 12, M)          # damper rod
    a[3:13, 7] = L
    for y in (4, 6, 8, 10):              # the coil
        pix.rect(a, 4, y, 11, y, R)
        a[y, 4:6] = W if y == 4 else R
        a[y, 4] = GL
        a[y, 11] = BZD
    pix.rect(a, 5, 12, 10, 12, L)        # lower seat
    pix.disc(a, 7.5, 13.6, 1.3, M)       # eye
    return pix.outline(a, K)


def brakes():
    a = cell()
    pix.disc(a, 7.0, 8.0, 6.3, L)        # rotor
    yy, xx = np.mgrid[0:16, 0:16]
    rim = pix.ring(cell(), 7.0, 8.0, 5.0, 6.3, 1)
    a[rim & (xx + yy > 17)] = M
    pix.ring(a, 7.0, 8.0, 2.6, 3.6, M)
    pix.disc(a, 7.0, 8.0, 2.6, D)        # bell
    a[8, 7] = K
    for (x, y) in ((7, 3), (3, 6), (3, 10), (7, 13), (11, 11), (4, 4), (10, 4)):
        a[y, x] = D                       # drillings
    a[3, 4:6] = W
    pix.rect(a, 10, 4, 14, 9, R)         # caliper
    a[4, 10] = L
    pix.rect(a, 10, 4, 14, 4, GL)
    a[4, 14] = R
    pix.rect(a, 14, 5, 14, 9, BZD)
    a[6, 12] = W
    a[7, 12] = W
    return pix.outline(a, K)


def weight():
    a = cell()
    pix.ring(a, 7.5, 3.8, 1.2, 2.6, L)   # handle
    pix.poly(a, [(4.5, 6), (11.5, 6), (14, 14.5), (2, 14.5)], M)
    pix.rect(a, 5, 6, 10, 6, L)
    for y in range(7, 15):
        row = np.nonzero(a[y] == M)[0]
        if len(row):
            a[y, row[0]] = L
            a[y, row[-1]] = D
    pix.rect(a, 3, 14, 12, 14, D)
    pix.grid(a, 5, 8, ["w....w", "ww..ww", ".wwww.", "..ww.."], LEG)   # 'lighter' chevron
    return pix.outline(a, K)


def aero():
    """a rear wing seen from behind: plane, end plates, pylons, deck."""
    a = cell()
    pix.rect(a, 2, 4, 13, 6, L)                  # main plane
    pix.rect(a, 2, 4, 13, 4, W)
    pix.rect(a, 2, 6, 13, 6, M)
    pix.rect(a, 1, 3, 2, 9, M)                   # end plates
    pix.rect(a, 1, 3, 1, 9, L)
    pix.rect(a, 13, 3, 14, 9, M)
    pix.rect(a, 14, 3, 14, 9, D)
    a[5, 1:3] = R
    a[5, 13:15] = R
    pix.rect(a, 5, 7, 5, 11, M)                  # pylons
    pix.rect(a, 10, 7, 10, 11, D)
    pix.rect(a, 3, 12, 12, 13, M)                # deck
    pix.rect(a, 3, 12, 12, 12, L)
    pix.rect(a, 3, 13, 12, 13, D)
    return pix.outline(a, K)


def aero_flow(a):
    """airflow streaks drawn after the outline so they stay thin."""
    for (x0, x1) in ((3, 6), (9, 12)):
        a[1, x0:x1 + 1] = C
        a[1, x1] = W
    return a


def paint():
    a = cell()
    pix.rect(a, 4, 6, 11, 13, L)         # the tin
    pix.rect(a, 9, 6, 11, 13, M)
    pix.rect(a, 4, 13, 11, 13, D)
    pix.rect(a, 3, 5, 12, 5, W)          # rim
    a[5, 12] = L
    pix.rect(a, 4, 6, 11, 7, P)          # paint running over the lip
    pix.rect(a, 5, 8, 6, 9, P)
    a[10, 5] = P
    pix.rect(a, 9, 8, 9, 11, P)
    a[6, 5] = W
    a[6, 10] = U
    a[7, 10] = U
    # handle
    for (x, y) in ((3, 4), (3, 3), (4, 2), (5, 1), (6, 1), (7, 1), (8, 1), (9, 1), (10, 1), (11, 2), (12, 3), (12, 4)):
        a[y, x] = M
    return pix.outline(a, K)


def tune():
    a = cell()
    pix.line(a, 3, 10, 9, 4, L, pw=3, ph=3)      # shaft
    pix.line(a, 4, 11, 10, 5, M, pw=2, ph=2)
    pix.disc(a, 11.5, 3.5, 3.1, L)               # open jaw
    pix.disc(a, 3.5, 12.0, 2.6, L)               # ring end
    a[pix.disc(cell(), 12.6, 2.4, 1.7, 1, mask_only=True)] = 0
    a[1, 13] = 0
    a[2, 14] = 0
    pix.disc(a, 3.5, 12.0, 0.9, K)
    a[13, 5] = M
    a[14, 4] = M
    a[14, 3] = M
    a[6, 12] = M
    a[6, 11] = M
    a[1, 10] = W
    a[2, 9] = W
    return pix.outline(a, K)


def credits():
    a = cell()
    pix.disc(a, 7.5, 7.5, 6.6, G)
    yy, xx = np.mgrid[0:16, 0:16]
    rim = pix.ring(cell(), 7.5, 7.5, 5.4, 6.6, 1)
    a[rim & (xx + yy <= 14)] = GL
    a[rim & (xx + yy >= 17)] = GD
    pix.grid(a, 4, 3, ["...G.G..", "..GGGGG.", ".GG.G.GG", ".GG.....", ".GG.....", ".GG.....",
                       ".GG.G.GG", "..GGGGG.", "...G.G.."], LEG)
    a[4, 5] = GL
    return pix.outline(a, K)


TROPHY = [
    "................",
    "...yggggggGG....",
    ".kkygggggggGkk..",
    "k.kyyggggggGk.k.",
    "k.kyyggggggGk.k.",
    ".kkyyggggggGkk..",
    "...kyggggggk....",
    "....kyggggk.....",
    ".....kyggk......",
    "......ygG.......",
    "......ygG.......",
    ".....yyggG......",
    "....yggggGG.....",
    "....GGGGGGG.....",
    "................",
    "................",
]


def trophy(dark, mid, light):
    a = cell()
    leg = dict(LEG, G=dark, g=mid, y=light, k=dark)
    pix.grid(a, 1, 0, [r[:15] for r in TROPHY], leg)
    a[2, 6] = W
    a[3, 6] = W
    return pix.outline(a, K)


def lock():
    a = cell()
    pix.ring(a, 7.5, 5.5, 2.2, 4.2, L)           # shackle
    a[6:, :] = 0
    pix.rect(a, 4, 6, 5, 7, L)
    pix.rect(a, 10, 6, 11, 7, M)
    yy, xx = np.mgrid[0:16, 0:16]
    a[(a == L) & (xx >= 10)] = M
    pix.rect(a, 3, 7, 12, 13, G)                 # body
    pix.rect(a, 3, 7, 12, 7, GL)
    pix.rect(a, 3, 8, 3, 12, GL)
    pix.rect(a, 12, 8, 12, 13, GD)
    pix.rect(a, 4, 13, 12, 13, GD)
    pix.rect(a, 7, 9, 8, 10, K)                  # keyhole
    pix.rect(a, 7, 11, 8, 11, K)
    a[11, 8] = GD
    return pix.outline(a, K)


def tick():
    a = cell()
    pix.path(a, [(2, 7), (5, 10), (11, 3)], N, pw=3, ph=3)
    pix.path(a, [(2, 7), (5, 10)], W, pw=1, ph=1)
    pix.path(a, [(6, 9), (11, 3)], W, pw=1, ph=1)
    return pix.outline(a, K)


CURSOR = [
    "yy..........",
    "yyyy........",
    "ygyyyy......",
    "yggggyyy....",
    "ygggggggyy..",
    "yggggggggggy",
    "yGGGGGGGGGGG",
    "yGGGGGGGGG..",
    "yGGGGGGG....",
    "yGGGGG......",
    "yGGG........",
    "yG..........",
]


def cursor(dx):
    a = cell()
    pix.grid(a, 1 + dx, 2, CURSOR, LEG)
    return pix.outline(a, K)


def flag():
    a = cell()
    pix.rect(a, 2, 1, 3, 14, L)
    pix.rect(a, 3, 1, 3, 14, M)
    for j in range(4):
        for i in range(5):
            c = W if (i + j) % 2 == 0 else D
            pix.rect(a, 4 + i * 2, 2 + j * 2, 5 + i * 2, 3 + j * 2, c)
    a[1, 2] = GL
    a[1, 3] = G
    return pix.outline(a, K)


def car():
    a = cell()
    pix.rect(a, 1, 8, 14, 11, R)                 # body
    pix.rect(a, 1, 8, 14, 8, GL)
    a[8, 1] = 0
    a[8, 14] = 0
    pix.rect(a, 1, 11, 14, 11, BZD)
    pix.poly(a, [(4.5, 8), (6.5, 4.5), (10.5, 4.5), (12.5, 8)], C)   # glass
    pix.rect(a, 6, 5, 10, 5, R)
    a[6:8, 8] = R
    a[6, 6] = W
    for cx in (4.0, 11.0):
        pix.disc(a, cx, 11.5, 1.9, D)
        a[11, int(cx)] = L
    a[9, 14] = W
    a[9, 1] = GL
    return pix.outline(a, K)


STAR = [
    "......gg......",
    "......gg......",
    ".....yggg.....",
    ".....yggg.....",
    "yyyyyygggggggg",
    ".yygggggggggG.",
    "..ygggggggGG..",
    "...yggggggG...",
    "...ygggggGG...",
    "..yggggggggG..",
    "..ygggGGgggG..",
    ".yggGG..GGggG.",
    ".yGG......GGG.",
]


def star():
    a = cell()
    pix.grid(a, 1, 1, STAR, LEG)
    return pix.outline(a, K)


def build():
    icons = [
        ("ENGINE", engine()), ("TURBO", turbo()), ("EXHAUST", exhaust()), ("GEARBOX", gearbox()),
        ("TYRES", tyres()), ("SUSPENSION", suspension()), ("BRAKES", brakes()), ("WEIGHT", weight()),
        ("AERO", aero_flow(aero())), ("PAINT", paint()), ("TUNE", tune()), ("CREDITS", credits()),
        ("TROPHY_GOLD", trophy(GD, G, GL)), ("TROPHY_SILVER", trophy(M, L, W)),
        ("TROPHY_BRONZE", trophy(BZD, BZ, GL)), ("LOCK", lock()),
        ("TICK", tick()), ("CURSOR_0", cursor(0)), ("CURSOR_1", cursor(2)),
        ("FLAG", flag()), ("CAR", car()), ("STAR", star()),
    ]
    return icons


def main() -> int:
    icons = build()
    sh = pix.Sheet((len(icons) + 7) // 8)
    for i, (n, a) in enumerate(icons):
        sh.put(n, i % 8, i // 8, a)
    out = HERE / "src"
    out.mkdir(exist_ok=True)
    pix.save_indexed(sh.a, uipal.flat(uipal.ICON), out / "icons.png")
    pix.save_json({"sprites": sh.names, "order": [n for n, _ in icons]}, out / "icons.json")
    print(f"wrote {out / 'icons.png'} ({len(icons)} icons)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
