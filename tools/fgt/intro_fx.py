#!/usr/bin/env python3
"""intro_fx.py — SUPERFORGE GT: the power-on intro, as data.

The owner's storyboard: black; the SuperForge logo rolls in from off screen
like a tyre and comes to rest; a background layer of the logo's diagonal
lines fades in behind it; that fades out and the logo shrinks and moves onto
the car's wheel in the title picture while the title fades in around it; in
the last frames the logo is swapped for the real wheel, and the title is
today's title, settled, with its effects and PRESS START.

THE ROUND PART ROLLS. The SuperForge logo (art/fgt/ui/src/superforge-logo.svg,
the kit's own) is a 400x140 card: the word SuperForge and a tagline on the
left, and on the right a round emblem — a ring and four coloured discs. The
card as a whole is not round and would not read as a tyre; the emblem is,
and it is what rolls. The rest of the card (its panel, its diagonal lines,
its words: art/fgt/ui/intro_card.py) is the background layer that fades in
behind the emblem once it has stopped in its slot, so the whole logo stands
assembled for a second before it comes apart.

ROTATION FOR FREE. A ring and four discs: a ring looks the same at every
angle and so does a disc, so rotating the emblem is moving the four discs
round the ring. The emblem is eight sprites — the ring as four 32x32
quadrants (one quadrant's tiles, flipped for the other three) and the discs
as four 16x16s — and a frame of the roll is eight positions: rotation angle
= distance rolled / radius, exactly, at any angle, with no rotated art.

THE MORPH is the same eight sprites with the ring and the discs drawn
smaller: the ring's radii ease from the emblem's (25.8 px) to the rim's in
the picture, an ellipse, and the discs with it. Each drawn size is a frame
of tiles, streamed into OBJ VRAM in VBlank when the size changes.

THE WHEEL. The emblem lands on the car's front wheel, the one under the
flank at the centre of the key art: its rim is the bright ellipse centred on
the corner (145, 132), 17 px across and 32 px high (measured on the
converted picture: tests/test_forge_gt_intro.py measures it again from the
picture the ROM links).

Outputs (ASSETDIR):
  fgt_intro_obj.bin       the ring's quadrant frames (16 tiles, 4 rows of
                          128 B each) then the disc frames (4 tiles, 2 rows of
                          64 B each)
  fgt_intro_pal.bin       OBJ palettes 3..7 (80 words): 3..6 = the ring's
                          shades + disc k's shades, 7 = all white (the flash)
  fgt_intro_tl.bin        a 16-byte record per frame of the intro
  fgt_intro_card_chr.bin  the card's 4bpp tiles (BG2, after the panel tiles)
  fgt_intro_card_map.bin  its 32x28 map words (tile, palette, priority)
  fgt_intro_card_pal.bin  its 16 colours (BG palette FGIN_CARD_PAL)
  fgt_intro.inc           the frame counts and the record layout

  python3 tools/fgt/intro_fx.py --out build/assets/fgt
"""
from __future__ import annotations

import argparse
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import ui_convert as U  # noqa: E402

SVG = ROOT / "art" / "fgt" / "ui" / "src" / "superforge-logo.svg"
CARD_PNG = ROOT / "art" / "fgt" / "ui" / "src" / "intro_card.png"
NS = "{http://www.w3.org/2000/svg}"

SCALE = 0.6                     # SVG units -> pixels (intro_card.py's)
ORIGIN = (8, 70)                # where the SVG's (0, 0) is on the screen
# --- the timeline, in frames from the title scene's first ---------------------
# TICK: ok — frames of picture, a look on either console (PAL plays it 1.2x long)
F_BLACK = 30                    # black
F_ROLL = 72                     # the roll, to rest
F_PAUSE = 8
F_CARD_IN = 24                  # the card's colours ramp 0 -> 16
F_HOLD = 60
F_CARD_OUT = 20                 # 16 -> 0
F_MORPH = 72                    # onto the wheel; the title's colours 0 -> 16
F_FLASH = 3                     # the emblem white, then the wheel
ROLL0 = F_BLACK
CARD0 = ROLL0 + F_ROLL + F_PAUSE
HOLD0 = CARD0 + F_CARD_IN
OUT0 = HOLD0 + F_HOLD
MORPH0 = OUT0 + F_CARD_OUT
FLASH0 = MORPH0 + F_MORPH
FRAMES = FLASH0 + F_FLASH       # the settled title's first frame
REVS = 2                        # whole turns in the roll: it stops upright
# --- the wheel (rim ellipse, mid-stroke) -----------------------------------------
WHEEL_CX, WHEEL_CY = 145, 132   # a pixel CORNER: the quadrants mirror about it
WHEEL_RX, WHEEL_RY = 8.0, 15.5
MIN_STROKE = 1.2                # the ring's line never thins below this (px)
# --- the sprites ----------------------------------------------------------------
QUAD = 32                       # a ring quadrant is a 32x32 sprite
DOT = 16                        # a disc is a 16x16 sprite
SUB = 8                         # coverage supersampling per axis
CARD_PAL = 1                    # the BG palette the card uses
PANEL_TILES = 64                # fgt_screen's panel tiles come first in its claim
REC = 16                        # bytes in a timeline record
HIDDEN = 0xFF                   # a record's ring frame when nothing is shown
FL_FLASH = 1                    # record flags
FL_CLEAR = 2


def svg_emblem():
    """the emblem's geometry and colours, read from the SVG."""
    root = ET.parse(SVG).getroot()
    g = [e for e in root.iter(f"{NS}g") if (e.get("transform") or "").startswith("translate")][0]
    tx, ty = (float(v) for v in g.get("transform")[len("translate("):-1].split())
    circles = g.findall(f"{NS}circle")
    ring = [c for c in circles if c.get("fill") == "none"][0]
    dots = [c for c in circles if c.get("fill") != "none"]
    hexrgb = lambda s: tuple(int(s.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))  # noqa: E731
    return {
        "centre": (ORIGIN[0] + tx * SCALE, ORIGIN[1] + ty * SCALE),
        "r": float(ring.get("r")) * SCALE,
        "stroke": float(ring.get("stroke-width")) * SCALE,
        "ring_rgb": hexrgb(ring.get("stroke")),
        # each disc: (offset x, offset y) from the centre, radius, colour
        "dots": [((float(d.get("cx")) * SCALE, float(d.get("cy")) * SCALE),
                  float(d.get("r")) * SCALE, hexrgb(d.get("fill"))) for d in dots],
    }


E = svg_emblem()
REST_X, REST_Y = int(round(E["centre"][0])), int(round(E["centre"][1]))
R0 = E["r"]
START_X = REST_X - REVS * 2 * math.pi * R0


def smooth(u):
    return u * u * (3 - 2 * u)


def model(f):
    """the emblem at frame f (exact, before rounding): centre x, y, ring radii,
    rotation (radians, clockwise on screen), disc radius scale; the card's and
    the title's colour levels (0..16); flags."""
    lvl_card = lvl_img = 0
    flags = 0
    shown = f >= ROLL0 and f < FRAMES
    if f < ROLL0:
        x, y, rx, ry, th = START_X, REST_Y, R0, R0, 0.0
    elif f < ROLL0 + F_ROLL:
        u = (f - ROLL0 + 1) / F_ROLL          # the roll's last frame is at rest
        x = START_X + (REST_X - START_X) * (1 - (1 - u) ** 2)
        y, rx, ry = REST_Y, R0, R0
        th = (x - REST_X) / R0                # rolling without slipping
    elif f < MORPH0:
        x, y, rx, ry, th = REST_X, REST_Y, R0, R0, 0.0
        if CARD0 <= f < HOLD0:
            lvl_card = round(16 * (f - CARD0 + 1) / F_CARD_IN)
        elif HOLD0 <= f < OUT0:
            lvl_card = 16
        elif OUT0 <= f < MORPH0:
            lvl_card = round(16 * (MORPH0 - 1 - f) / F_CARD_OUT)
    else:
        u = smooth(min(1.0, (f - MORPH0 + 1) / F_MORPH))
        x = REST_X + (WHEEL_CX - REST_X) * u
        y = REST_Y + (WHEEL_CY - REST_Y) * u
        rx = R0 + (WHEEL_RX - R0) * u
        ry = R0 + (WHEEL_RY - R0) * u
        th = morph_angle(f)
        lvl_img = round(16 * min(1.0, (f - MORPH0 + 1) / F_MORPH))
        if f == MORPH0:
            flags |= FL_CLEAR
        if f >= FLASH0:
            flags |= FL_FLASH
    return dict(x=x, y=y, rx=rx, ry=ry, th=th, card=lvl_card, img=lvl_img,
                flags=flags, shown=shown)


def morph_angle(f):
    """the morph keeps rolling: each frame's step left turns the emblem back
    by the step over the ring's mean radius."""
    th = 0.0
    px = REST_X
    for g in range(MORPH0, min(f, FLASH0 - 1) + 1):
        u = smooth(min(1.0, (g - MORPH0 + 1) / F_MORPH))
        x = REST_X + (WHEEL_CX - REST_X) * u
        r = R0 + ((WHEEL_RX + WHEEL_RY) / 2 - R0) * u
        th += (x - px) / r
        px = x
    return th


def q_ring(rx, ry):
    return (float(round(rx)), float(round(ry)))           # whole-pixel steps


def q_dot(rx, ry):
    return (round(rx * 2) / 2, round(ry * 2) / 2)


def coverage(w, h, inside):
    """(h, w) coverage of a shape over a box whose (0, 0) corner is the
    shape's centre minus (w, h) — i.e. the box is the top-left quadrant
    (ring) or a box centred on its middle corner (disc)."""
    o = (np.arange(SUB) + 0.5) / SUB
    ys = (np.arange(h)[:, None] + o[None, :]).reshape(-1)
    xs = (np.arange(w)[:, None] + o[None, :]).reshape(-1)
    return inside(xs[None, :], ys[:, None]).reshape(h, SUB, w, SUB).mean(axis=(1, 3))


def shade(cov, base):
    """coverage -> palette index: base (full), base+1 (2/3), base+2 (1/3), 0."""
    out = np.zeros(cov.shape, dtype=np.uint8)
    out[cov >= 1 / 6] = base + 2
    out[cov >= 1 / 2] = base + 1
    out[cov >= 5 / 6] = base
    return out


def ring_quadrant(rx, ry):
    """the ring's top-left quadrant, 32x32, its centre at the box's
    bottom-right corner. Palette indices 1..3."""
    w = max(MIN_STROKE, E["stroke"])

    def inside(x, y):
        dx, dy = x - QUAD, y - QUAD
        ro = (dx / (rx + w / 2)) ** 2 + (dy / (ry + w / 2)) ** 2
        ri = (dx / (rx - w / 2)) ** 2 + (dy / (ry - w / 2)) ** 2
        return (ro <= 1) & (ri > 1)
    return shade(coverage(QUAD, QUAD, inside), 1)


def disc(rx, ry):
    """a disc centred on the 16x16 box's middle corner. Indices 4..6."""
    def inside(x, y):
        return ((x - DOT / 2) / rx) ** 2 + ((y - DOT / 2) / ry) ** 2 <= 1
    return shade(coverage(DOT, DOT, inside), 4)


def sprite_rows(px):
    """(h, w) indices -> the sprite's tiles, one row of tiles after another
    (each row is w/8 tiles, the order the 16-wide OBJ grid holds them)."""
    return U.encode_tiles(U.cut_tiles(px), 4)


def palettes():
    def scale(rgb, k):
        return tuple(c * k for c in rgb)
    out = []
    for _, _, rgb in E["dots"]:
        p = [(0, 0, 0)]
        p += [scale(E["ring_rgb"], k) for k in (1, 2 / 3, 1 / 3)]
        p += [scale(rgb, k) for k in (1, 2 / 3, 1 / 3)]
        out.append(p + [(0, 0, 0)] * (16 - len(p)))
    out.append([(0, 0, 0)] + [(255, 255, 255)] * 6 + [(0, 0, 0)] * 9)
    words = []
    for p in out:
        a = np.clip(np.round(np.array(p, dtype=np.float64)), 0, 255).astype(np.uint8)
        words += list(U.rgb_to_bgr555(a))
    return np.array(words, dtype="<u2")


def card():
    """the card PNG -> (tiles bytes, map words, palette words, tile count)."""
    from PIL import Image
    img = np.asarray(Image.open(CARD_PNG).convert("RGB"))
    if img.shape != (224, 256, 3):
        raise SystemExit(f"{CARD_PNG.name}: {img.shape[1]}x{img.shape[0]}, not 256x224")
    w = U.rgb_to_bgr555(img.reshape(-1, 3)).reshape(224, 256)
    cols, counts = np.unique(w, return_counts=True)
    # fifteen colours: the panel and the line exactly (the two commonest),
    # the text's coverage ramps by k-means over the rest, in 5-bit RGB
    order = np.argsort(-counts)
    fixed = [int(cols[i]) for i in order[:2]]
    rgb5 = lambda v: np.stack([v & 31, (v >> 5) & 31, (v >> 10) & 31], -1).astype(np.float64)  # noqa: E731
    rest = np.array([int(c) for c in cols if int(c) not in fixed])
    wts = np.array([counts[list(cols).index(c)] for c in rest], dtype=np.float64)
    pts = rgb5(rest)
    k = 13
    cent = pts[np.linspace(0, len(pts) - 1, k).astype(int)]
    for _ in range(60):
        d = ((pts[:, None, :] - cent[None, :, :]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            m = lab == j
            if m.any():
                cent[j] = (pts[m] * wts[m, None]).sum(0) / wts[m].sum()
    cent = np.clip(np.round(cent), 0, 31).astype(int)
    pal5 = [rgb5(np.array([c]))[0].astype(int) for c in fixed] + list(cent)
    palw = [0] + [int(c[0] | (c[1] << 5) | (c[2] << 10)) for c in pal5]
    allp = rgb5(w.reshape(-1))
    d = ((allp[:, None, :] - np.array(pal5, dtype=np.float64)[None]) ** 2).sum(-1)
    idx = (d.argmin(1) + 1).reshape(224, 256).astype(np.uint8)
    tiles = U.cut_tiles(idx)
    uniq, mapw = [], []
    seen = {}
    for t in tiles:
        key = t.tobytes()
        if key not in seen:
            seen[key] = len(uniq)
            uniq.append(t)
        mapw.append((PANEL_TILES + seen[key]) | (CARD_PAL << 10) | (1 << 13))
    chr_bytes = U.encode_tiles(np.array(uniq), 4)
    return chr_bytes, np.array(mapw, dtype="<u2"), np.array(palw, dtype="<u2"), len(uniq)


def build():
    """everything: (files dict, inc lines, the per-frame model list)."""
    rings, dots = [], []
    frames = []
    for f in range(FRAMES):
        m = model(f)
        rq = q_ring(m["rx"], m["ry"])
        s = m["rx"] / R0, m["ry"] / R0
        dr = q_dot(E["dots"][0][1] * s[0], E["dots"][0][1] * s[1])
        if rq not in rings:
            rings.append(rq)
        if dr not in dots:
            dots.append(dr)
        cx, cy = int(round(m["x"])), int(round(m["y"]))
        offs = []
        c, sn = math.cos(m["th"]), math.sin(m["th"])
        for (ox, oy), _, _ in E["dots"]:
            rx_, ry_ = ox * c - oy * sn, ox * sn + oy * c        # clockwise on screen
            offs.append((int(round(rx_ * s[0])), int(round(ry_ * s[1]))))
        frames.append(dict(m, cx=cx, cy=cy, ring=rings.index(rq), dot=dots.index(dr),
                           ring_r=rq, dot_r=dr, offs=offs))
    obj = b"".join(sprite_rows(ring_quadrant(*r)) for r in rings)
    obj += b"".join(sprite_rows(disc(*d)) for d in dots)
    tl = bytearray()
    for fr in frames:
        rec = bytearray(REC)
        rec[0:2] = (fr["cx"] & 0xFFFF).to_bytes(2, "little")
        rec[2] = fr["cy"]
        rec[3] = fr["ring"] if fr["shown"] else HIDDEN
        rec[4] = fr["dot"]
        rec[5] = fr["card"]
        rec[6] = fr["img"]
        rec[7] = fr["flags"]
        for i, (ox, oy) in enumerate(fr["offs"]):
            rec[8 + 2 * i] = ox & 0xFF
            rec[9 + 2 * i] = oy & 0xFF
        tl += rec
    chr_b, mapw, palw, ntiles = card()
    files = {
        "fgt_intro_obj.bin": obj,
        "fgt_intro_pal.bin": palettes().tobytes(),
        "fgt_intro_tl.bin": bytes(tl),
        "fgt_intro_card_chr.bin": chr_b,
        "fgt_intro_card_map.bin": mapw.tobytes(),
        "fgt_intro_card_pal.bin": palw.tobytes(),
    }
    inc = [
        "; fgt_intro.inc — GENERATED by tools/fgt/intro_fx.py; do not edit",
        f"FGIN_FRAMES = {FRAMES}           ; the settled title's first frame",
        f"FGIN_ROLL0 = {ROLL0}",
        f"FGIN_CARD0 = {CARD0}",
        f"FGIN_MORPH0 = {MORPH0}",
        f"FGIN_FLASH0 = {FLASH0}",
        f"FGIN_REC = {REC}",
        f"FGIN_HIDDEN = ${HIDDEN:02X}",
        f"FGIN_FL_FLASH = {FL_FLASH}",
        f"FGIN_FL_CLEAR = {FL_CLEAR}",
        f"FGIN_RINGS = {len(rings)}          ; ring quadrant frames, 512 B each",
        f"FGIN_DOTS = {len(dots)}            ; disc frames, 128 B each",
        f"FGIN_RING_BYTES = {QUAD * QUAD // 2}",
        f"FGIN_DOT_BYTES = {DOT * DOT // 2}",
        f"FGIN_DOT0 = {len(rings) * QUAD * QUAD // 2}    ; the disc frames' offset in the blob",
        f"FGIN_CARD_PAL = {CARD_PAL}",
        f"FGIN_CARD_TILES = {ntiles}",
        f"FGIN_PANEL_TILES = {PANEL_TILES}",
    ]
    return files, inc, frames, rings, dots


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    files, inc, frames, rings, dots = build()
    a.out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (a.out / name).write_bytes(data)
    (a.out / "fgt_intro.inc").write_text("\n".join(inc) + "\n")
    print(f"intro_fx: {FRAMES} frames, {len(rings)} ring frames, {len(dots)} disc frames, "
          f"card {len(files['fgt_intro_card_chr.bin']) // 32} tiles; "
          + ", ".join(f"{n} {len(d)} B" for n, d in files.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
