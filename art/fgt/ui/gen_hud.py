#!/usr/bin/env python3
"""gen_hud.py — SUPERFORGE GT: the race HUD sprites and the 16x16 HUD digits
(4bpp, OBJ palette 6 — uipal.HUD, shared with the effects).

Lettering is stroked: each glyph is a polyline on a small grid, stamped with a
rectangular pen (wide verticals, thinner horizontals, clipped corners), then
sheared into an italic, outlined in black and filled with a two-tone sheen.
The same stroke engine draws the big digits, the banner capitals and the
position badges, so the whole HUD is one hand.

Writes art/fgt/ui/src/hud_obj.png + hud_obj.json and digits.png + digits.json
(128 px wide sheets of 16x16 cells: a sprite whose first tile is N uses
N + x + 16 * y, the way the SNES addresses OBJ tiles).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pix       # noqa: E402
import uipal     # noqa: E402
import gen_font  # noqa: E402

K, GY1, GY2, GY3, W = 1, 2, 3, 4, 5
RD, R, O, Y, PY = 6, 7, 8, 9, 10
GD, G = 11, 12
DU1, DU2, BL = 13, 14, 15

# --- stroked glyphs ----------------------------------------------------------
# digits: pen 3x2 on a grid x 0..6, y 0..11  ->  9 x 13 bodies
DIGITS = {
    "0": [[(1, 0), (5, 0), (6, 1), (6, 10), (5, 11), (1, 11), (0, 10), (0, 1), (1, 0)]],
    "1": [[(1, 2), (3, 0), (3, 11)]],
    "2": [[(0, 1), (1, 0), (5, 0), (6, 1), (6, 4), (0, 10), (0, 11), (6, 11)]],
    "3": [[(0, 1), (1, 0), (5, 0), (6, 1), (6, 4), (5, 5), (2, 5)],
          [(5, 5), (6, 6), (6, 10), (5, 11), (1, 11), (0, 10)]],
    "4": [[(4, 0), (0, 7), (6, 7)], [(4, 0), (4, 11)]],
    "5": [[(6, 0), (0, 0), (0, 5), (5, 5), (6, 6), (6, 10), (5, 11), (1, 11), (0, 10)]],
    "6": [[(6, 1), (5, 0), (1, 0), (0, 1), (0, 10), (1, 11), (5, 11), (6, 10), (6, 6), (5, 5), (0, 5)]],
    "7": [[(0, 0), (6, 0), (6, 3), (3, 6), (3, 11)]],
    "8": [[(1, 0), (5, 0), (6, 1), (6, 4), (5, 5), (6, 6), (6, 10), (5, 11), (1, 11), (0, 10),
           (0, 6), (1, 5), (0, 4), (0, 1), (1, 0)], [(1, 5), (5, 5)]],
    "9": [[(0, 10), (1, 11), (5, 11), (6, 10), (6, 1), (5, 0), (1, 0), (0, 1), (0, 5), (1, 6), (6, 6)]],
    "/": [[(5, 0), (0, 11)]],
    ":": [[(1, 3), (1, 4)], [(1, 8), (1, 9)]],
    "'": [[(2, 0), (1, 3)]],
    '"': [[(2, 0), (1, 3)], [(6, 0), (5, 3)]],
    ".": [[(0, 10), (0, 11)]],
    "-": [[(0, 5), (5, 5)]],
}
# small letters for km/h: pen 2x2, x-height from y = 4
SMALL = {
    "k": [[(0, 0), (0, 10)], [(4, 4), (1, 7)], [(2, 7), (5, 10)]],
    "m": [[(0, 10), (0, 4), (3, 4), (4, 5), (4, 10)], [(4, 5), (5, 4), (7, 4), (8, 5), (8, 10)]],
    "h": [[(0, 0), (0, 10)], [(0, 5), (1, 4), (4, 4), (5, 5), (5, 10)]],
}
# banner capitals: pen 3x2 on a grid x 0..5 (W: 0..8), y 0..9  ->  8 x 11
CAPS = {
    "A": [[(0, 9), (0, 1), (1, 0), (4, 0), (5, 1), (5, 9)], [(0, 5), (5, 5)]],
    "C": [[(5, 1), (4, 0), (1, 0), (0, 1), (0, 8), (1, 9), (4, 9), (5, 8)]],
    "E": [[(5, 0), (0, 0), (0, 9), (5, 9)], [(0, 4), (4, 4)]],
    "F": [[(5, 0), (0, 0), (0, 9)], [(0, 4), (4, 4)]],
    "G": [[(5, 1), (4, 0), (1, 0), (0, 1), (0, 8), (1, 9), (4, 9), (5, 8), (5, 5), (3, 5)]],
    "H": [[(0, 0), (0, 9)], [(5, 0), (5, 9)], [(0, 4), (5, 4)]],
    "I": [[(0, 0), (0, 9)]],
    "L": [[(0, 0), (0, 9), (5, 9)]],
    "N": [[(0, 9), (0, 0)], [(0, 1), (5, 8)], [(5, 0), (5, 9)]],
    "O": [[(1, 0), (4, 0), (5, 1), (5, 8), (4, 9), (1, 9), (0, 8), (0, 1), (1, 0)]],
    "P": [[(0, 9), (0, 0), (4, 0), (5, 1), (5, 4), (4, 5), (0, 5)]],
    "R": [[(0, 9), (0, 0), (4, 0), (5, 1), (5, 4), (4, 5), (0, 5)], [(2, 5), (5, 9)]],
    "S": [[(5, 1), (4, 0), (1, 0), (0, 1), (0, 3), (1, 4), (4, 4), (5, 5), (5, 8), (4, 9), (1, 9), (0, 8)]],
    "U": [[(0, 0), (0, 8), (1, 9), (4, 9), (5, 8), (5, 0)]],
    "W": [[(0, 0), (0, 8), (1, 9), (3, 9), (4, 8), (5, 9), (7, 9), (8, 8), (8, 0)], [(4, 3), (4, 8)]],
    "Y": [[(0, 0), (0, 2), (3, 5), (6, 2), (6, 0)], [(3, 5), (3, 9)]],
}


def stroke(paths, pw, ph):
    xs = [p[0] for pa in paths for p in pa]
    ys = [p[1] for pa in paths for p in pa]
    a = np.zeros((max(ys) + ph, max(xs) + pw), dtype=bool)
    for pa in paths:
        pix.path(a, pa, True, pw, ph)
    return a


def two_tone(mask, top, bottom, split, foot=None):
    """a filled glyph: rows above `split` in `top`, below in `bottom`, and the
    last row in `foot` if given."""
    a = np.zeros(mask.shape, dtype=np.uint8)
    yy = np.mgrid[0:mask.shape[0], 0:mask.shape[1]][0]
    a[mask & (yy < split)] = top
    a[mask & (yy >= split)] = bottom
    if foot is not None:
        a[mask & (yy == mask.shape[0] - 1)] = foot
    return a


def lettered(fill, shadow=True, pad=1):
    """outline a filled glyph in black; optionally a hard shadow down-right."""
    h, w = fill.shape
    a = np.zeros((h + pad * 2 + (1 if shadow else 0), w + pad * 2 + (1 if shadow else 0)), dtype=np.uint8)
    a[pad:pad + h, pad:pad + w] = fill
    m = a != 0
    o = pix.dilate8(m)
    if shadow:
        s = np.zeros_like(m)
        s[2:, 2:] = m[:-2, :-2]
        o |= s
    a[o & ~m] = K
    return a


def digit_art(ch, ramp=(W, GY3, GY2)):
    if ch in SMALL:
        m = stroke(SMALL[ch], 2, 2)
        full = np.zeros((13, m.shape[1]), dtype=bool)
        full[1:1 + m.shape[0]] = m
        m = full
    else:
        m = stroke(DIGITS[ch], 3, 2)
        full = np.zeros((13, m.shape[1]), dtype=bool)
        full[:m.shape[0]] = m
        m = full
    m = pix.shear(m, 0.25)
    cols = np.nonzero(m.any(axis=0))[0]
    m = m[:, cols[0]:cols[-1] + 1]
    return lettered(two_tone(m, ramp[0], ramp[1], 6, None))


def word_art(text, top, bottom, gap=2, space=5, slope=0.2):
    """a banner word: stroked capitals, set, sheared, outlined."""
    glyphs = []
    for ch in text:
        glyphs.append(None if ch == " " else stroke(CAPS[ch], 3, 2))
    w = sum((space if g is None else g.shape[1] + gap) for g in glyphs) - gap
    m = np.zeros((11, w), dtype=bool)
    x = 0
    for g in glyphs:
        if g is None:
            x += space
            continue
        m[:g.shape[0], x:x + g.shape[1]] = g
        x += g.shape[1] + gap
    m = pix.shear(m, slope)
    return lettered(two_tone(m, top, bottom, 5))


# --- start lights ------------------------------------------------------------
def lamp(a, cx, cy, kind, lit):
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    body = pix.disc(a, cx, cy, 4.5, 1, mask_only=True)
    rim = body & ~pix.disc(a, cx, cy, 3.4, 1, mask_only=True)
    low = rim & ((xx - cx) + (yy - cy) > 1)
    if kind == "red":
        base, shade, core = (R, RD, O) if lit else (RD, K, RD)
    else:
        base, shade, core = (G, GD, PY) if lit else (GD, K, GD)
    a[body] = base
    a[low] = shade
    if lit:
        pix.disc(a, cx - 0.5, cy - 0.5, 2.4, core)
        pix.rect(a, int(cx) - 2, int(cy) - 2, int(cx) - 1, int(cy) - 1, PY if kind == "red" else W)
        a[int(cy) - 2, int(cx) - 2] = W
    else:
        a[int(cy) - 2, int(cx) - 2] = GY2
        a[int(cy) - 2, int(cx) - 1] = GY2
        a[int(cy) - 1, int(cx) - 2] = GY2


def lights(red_l, red_r, green):
    a = pix.new(32, 32)
    pix.rect(a, 0, 1, 31, 3, GY2)                # the gantry beam
    pix.rect(a, 0, 1, 31, 1, GY3)
    pix.rect(a, 0, 3, 31, 3, GY1)
    pix.rect(a, 13, 4, 18, 4, GY1)               # hanger
    pix.rect(a, 3, 5, 28, 30, GY1)               # housing
    pix.rect(a, 3, 5, 28, 5, GY2)
    pix.rect(a, 3, 6, 3, 29, GY2)
    pix.rect(a, 5, 7, 26, 28, K)                 # face
    a[5, 3] = 0
    a[5, 28] = 0
    a[30, 3] = 0
    a[30, 28] = 0
    for cx in (10.0, 21.0):
        for cy in (12.0, 23.0):
            pix.rect(a, int(cx) - 4, int(cy) - 5, int(cx) + 4, int(cy) - 5, GY2)   # visor
    lamp(a, 10.0, 12.0, "red", red_l)
    lamp(a, 21.0, 12.0, "red", red_r)
    lamp(a, 10.0, 23.0, "green", green)
    lamp(a, 21.0, 23.0, "green", green)
    m = a != 0
    edge = pix.dilate4(m) & ~m
    a[edge] = K
    return a


# --- position badges ---------------------------------------------------------
SUFFIX = {1: "ST", 2: "ND", 3: "RD", 4: "TH", 5: "TH", 6: "TH"}
RANK_RAMP = {1: (PY, Y, O), 2: (W, GY3, GY2), 3: (PY, O, RD)}
RANK_BAR = {1: Y, 2: GY3, 3: O}


def badge(n):
    a = pix.new(32, 16)
    ramp = RANK_RAMP.get(n, (W, GY3, GY2))
    d = digit_art(str(n), ramp)
    pix.blit(a, d, 1 if n != 1 else 3, 0)
    # the suffix in the menu font's capitals, slightly italic
    m = np.zeros((7, 15), dtype=bool)
    for i, ch in enumerate(SUFFIX[n]):
        m[:, i * 8:i * 8 + 7] = gen_font.body(ch)[:7, :7]
    m = pix.shear(m, 0.17)
    s = lettered(two_tone(m, W, GY3, 3), shadow=False)
    pix.blit(a, s, 32 - s.shape[1], 0)
    # an accent stripe under the suffix, in the rank colour
    bar = np.zeros((3, 13), dtype=np.uint8)
    bar[:] = RANK_BAR.get(n, BL)
    bar = pix.shear(bar, 0.5)
    b = lettered(bar, shadow=False)
    pix.blit(a, b, 31 - b.shape[1], 10)
    return a


# --- corner warning arrows ---------------------------------------------------
def chevrons(count, hi, lo):
    a = pix.new(16, 16)
    th, tips, depth = {1: (5, [4], 5), 2: (3, [2, 8], 5), 3: (2, [2, 6, 10], 4)}[count]
    top, rows = (2, 12) if depth == 5 else (3, 10)
    for tip in tips:
        for j in range(rows):
            y = top + j
            dx = int(abs(j - (rows - 1) / 2.0))
            a[y, tip + dx:tip + dx + th] = hi if j < rows // 2 else lo
    return pix.outline(a, K, eight=True)


# --- minimap dots, rev bar ---------------------------------------------------
def dot(core, ring_c, r):
    a = pix.new(16, 16)
    pix.disc(a, 3.5, 3.5, r, ring_c)
    pix.disc(a, 3.5, 3.5, r - 1.2, core)
    return pix.outline(a, K)


REV = {"off": (GY2, GY1, GY1), "G": (PY, G, GD), "Y": (W, Y, O), "R": (PY, R, RD)}


def rev(left, right):
    a = pix.new(16, 16)
    for k, s in enumerate((left, right)):
        top, body, foot = REV[s]
        for j in range(6):
            y = 1 + j
            sh = (5 - j) // 2
            x0 = 1 + k * 8 + sh
            a[y, x0:x0 + 5] = top if j == 0 else (foot if j == 5 else body)
    return pix.outline(a, K)


def centre(art, w, h=16):
    a = pix.new(w, h)
    ah, aw = art.shape
    assert aw <= w and ah <= h, (art.shape, w, h)
    pix.blit(a, art, (w - aw) // 2, (h - ah) // 2)
    return a


def build_hud():
    sh = pix.Sheet(9)                   # (new tracks) a ninth row: OFF COURSE
    for i, (n, st) in enumerate([("LIGHTS_OFF", (0, 0, 0)), ("LIGHTS_RED1", (1, 0, 0)),
                                 ("LIGHTS_RED2", (1, 1, 0)), ("LIGHTS_GREEN", (0, 0, 1))]):
        sh.put(n, i * 2, 0, lights(*st), group="lights")
    for n in range(1, 7):
        cx, cy = ((n - 1) * 2, 2) if n <= 4 else ((n - 5) * 2, 3)
        sh.put(f"POS_{n}", cx, cy, badge(n), group="badge")
    sh.put("BANNER_PAUSE", 4, 3, centre(word_art("PAUSE", W, GY3), 64), group="banner")
    # FINAL LAP is two 48 px halves so that LAP alone is the right half
    final = word_art("FINAL", PY, Y)
    lap = word_art("LAP", PY, Y)
    fl = pix.new(96, 16)
    pix.blit(fl, final, 48 - final.shape[1], (16 - final.shape[0]) // 2)
    pix.blit(fl, lap, 51, (16 - lap.shape[0]) // 2)
    sh.put("BANNER_FINAL_LAP", 0, 4, fl, group="banner")
    sh.names["BANNER_LAP"] = dict(tile=sh.names["BANNER_FINAL_LAP"]["tile"] + 6, w=48, h=16,
                                  group="banner", alias="right half of BANNER_FINAL_LAP")
    sh.put("DOT_PLAYER", 6, 4, dot(W, Y, 2.6), group="dot", note="8x8 art at the top-left of the cell")
    sh.put("DOT_RIVAL", 7, 4, dot(R, R, 2.2), group="dot", note="8x8 art at the top-left of the cell")
    sh.put("BANNER_WRONG_WAY", 0, 5, centre(word_art("WRONG WAY", O, R), 96), group="banner")
    sh.put("BANNER_FINISH", 0, 6, centre(word_art("FINISH", W, GY3), 80), group="banner")
    # (new tracks) a strict layout's banner (RUNWAY 27: the car has left the
    # cone course): WRONG WAY's colours, its cell and its blink
    sh.put("BANNER_OFF_COURSE", 0, 8, centre(word_art("OFF COURSE", O, R, space=3), 96), group="banner")
    arrows = {1: (G, GD), 2: (PY, Y), 3: (O, R)}
    slots = {"L1": (6, 5), "L2": (7, 5), "L3": (5, 6), "R1": (6, 6), "R2": (7, 6), "R3": (0, 7)}
    for sev, (hi, lo) in arrows.items():
        a = chevrons(sev, hi, lo)
        sh.put(f"ARROW_L{sev}", *slots[f"L{sev}"], a, group="arrow")
        sh.put(f"ARROW_R{sev}", *slots[f"R{sev}"], np.ascontiguousarray(a[:, ::-1]), group="arrow")
    for i, (n, st) in enumerate([("REV_OFF", ("off", "off")), ("REV_G1", ("G", "off")), ("REV_G2", ("G", "G")),
                                 ("REV_Y1", ("Y", "off")), ("REV_Y2", ("Y", "Y")),
                                 ("REV_R1", ("R", "off")), ("REV_R2", ("R", "R"))]):
        sh.put(n, 1 + i, 7, rev(*st), group="rev", note="16x8 art at the top of the cell")
    return sh


DIGIT_PITCH = 13
DIGIT_ORDER = list("0123456789") + ["/", ":", "'", '"', ".", "k", "m", "h", "-"]
DIGIT_NAMES = {"/": "SLASH", ":": "COLON", "'": "MIN", '"': "SEC", ".": "DOT", "-": "DASH",
               "k": "K", "m": "M", "h": "H"}


def build_digits():
    sh = pix.Sheet(3)
    for i, ch in enumerate(DIGIT_ORDER):
        art = digit_art(ch)
        assert art.shape[0] <= 16 and art.shape[1] <= 16, (ch, art.shape)
        a = pix.new(16, 16)
        if ch.isdigit():
            # the ten digits are FIXED PITCH (a changing speed must not jitter):
            # each is centred in a 15-pixel field and advances 13
            pix.blit(a, art, (15 - art.shape[1]) // 2, 0)
            adv = DIGIT_PITCH
        else:
            # punctuation and the unit letters are proportional: the inked
            # width less the outline, so neighbours share an outline pixel
            pix.blit(a, art, 0, 0)
            adv = art.shape[1] - 2
        sh.put("DIGIT_" + DIGIT_NAMES.get(ch, ch), i % 8, i // 8, a, adv=adv)
    return sh


def main() -> int:
    out = HERE / "src"
    out.mkdir(exist_ok=True)
    hud = build_hud()
    pix.save_indexed(hud.a, uipal.flat(uipal.HUD), out / "hud_obj.png")
    pix.save_json({"sprites": hud.names}, out / "hud_obj.json")
    dg = build_digits()
    pix.save_indexed(dg.a, uipal.flat(uipal.HUD), out / "digits.png")
    pix.save_json({"sprites": dg.names, "order": ["DIGIT_" + DIGIT_NAMES.get(c, c) for c in DIGIT_ORDER]},
                  out / "digits.json")
    print(f"wrote {out / 'hud_obj.png'} ({len(hud.names)} sprites), {out / 'digits.png'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
