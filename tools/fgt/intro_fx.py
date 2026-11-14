#!/usr/bin/env python3
"""intro_fx.py — SUPERFORGE GT: the power-on intro, as data.

The owner's storyboard: black; the SuperForge logo rolls in from off screen
like a tyre and comes to rest; a background layer of the logo's diagonal
lines fades in behind it; that fades out and the logo shrinks and moves onto
the car's wheel in the title picture; the title appears as the logo becomes
the real wheel, and the title is today's title, settled, with its effects
and PRESS START.

Round 2 (the owner: "When the diagonal lines fade in at first, can we have
them animated so it's scrolling down and to the left, at the same angle as
the lines? ... adjust the timing ... so that the logo reaches the position
of the tire on the car, then transitions into a wheel at the same time as
when the car splash screen starts to appear. Dont bring in the car graphics
until the logo has reached the position of the tire."):

  * THE LINES SCROLL down-left along their own 45 degrees, one pixel left
    and one down a frame, from the card's first frame until it has gone.
    A line moving along itself does not look like it moves, so the lines
    are long dashes (DASH line pixels: DASH - GAP on, GAP off, the dashes of
    neighbouring lines staggered by STEP): the dashes travel down-left. The
    lines are their own layer, BG2 (a 64x32 map: the pattern repeats every
    24 px, so a scroll kept to 0..23 along the diagonal never reaches the
    map's edge — no seam), and the card's words are BG1 (its own map, over
    transparent; BG1's tiles and map re-pointed at the card's until the card
    has gone), so only the lines move.
  * THE MOVE is over black: the card gone, the emblem rolls and shrinks onto
    the wheel with the title's colours all zero. On the frame it arrives the
    title starts to fade in and the emblem turns white; the white emblem
    then dissolves, pixel by pixel, into the wheel coming up beneath it.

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
  fgt_intro_card_chr.bin  the card's 4bpp tiles (after the panel tiles): a
                          blank tile, the words' tiles (over transparent),
                          the lines' tiles
  fgt_intro_card_map.bin  the words' 32x28 map words (BG1), then the lines'
                          64x32 map (BG2: two 32x32 screens, left then right)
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
F_MOVE = 48                     # over black, onto the wheel (the last frame on it)
F_FADE = 40                     # the title's colours 0 -> 16, from the arrival
F_FLASH = 3                     # the emblem white on the wheel...
F_DIS = 3                       # ...then a dissolve step every F_DIS frames
DIS_STEPS = 8                   # step k: k/8 of its pixels gone (8: all)
ROLL0 = F_BLACK
CARD0 = ROLL0 + F_ROLL + F_PAUSE
HOLD0 = CARD0 + F_CARD_IN
OUT0 = HOLD0 + F_HOLD
MOVE0 = OUT0 + F_CARD_OUT       # the card dark: BG1/BG2 back to the title's
# ARRIVE (the first frame the emblem is ON the wheel, to the pixel: the
# title's first colour), DIS0, GONE and FRAMES follow q_dot below
REVS = 2                        # whole turns in the roll: it stops upright
# --- the card's lines (art/fgt/ui/intro_card.py draws them in the PNG) ---------
LINE_PERIOD = 24                # a line where (x + y) % 24 == LINE_PHASE
LINE_PHASE = 5
DASH = 24                       # line pixels from one dash to the next
GAP = 6                         # of which off
STEP = 12                       # each line's dashes half a dash on from the last's
WORDS_MAP_BYTES = 32 * 28 * 2   # the card map blob: the words' map (BG1)...
LINES_MAP_BYTES = 64 * 32 * 2   # ...then the lines' (BG2)
LINE_OPACITY = 1.0              # the lines in the SVG's stroke colour at full
                                # strength over the panel (the SVG, and the PNG,
                                # have it at 50 %: 41,33,49 on 16,16,24 on screen,
                                # too faint for a TV — audit A-5); same hue
TEXT_SPLIT_Y = 121              # rows above: SuperForge's colour; below: the tagline's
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
FL_FLASH = 1                    # record flags: the emblem white
FL_CLEAR = 2                    # the card's layers back to the title's
FL_SCROLL = 4                   # the lines a step down-left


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
    rotation (radians, clockwise on screen), dissolve step; the card's and
    the title's colour levels (0..16); flags."""
    lvl_card = lvl_img = 0
    flags = 0
    dis = 0
    shown = ROLL0 <= f < GONE
    if CARD0 <= f < MOVE0:
        flags |= FL_SCROLL                    # the lines move while the card shows
    if f < ROLL0:
        x, y, rx, ry, th = START_X, REST_Y, R0, R0, 0.0
    elif f < ROLL0 + F_ROLL:
        u = (f - ROLL0 + 1) / F_ROLL          # the roll's last frame is at rest
        x = START_X + (REST_X - START_X) * (1 - (1 - u) ** 2)
        y, rx, ry = REST_Y, R0, R0
        th = (x - REST_X) / R0                # rolling without slipping
    elif f < MOVE0:
        x, y, rx, ry, th = REST_X, REST_Y, R0, R0, 0.0
        if CARD0 <= f < HOLD0:
            lvl_card = round(16 * (f - CARD0 + 1) / F_CARD_IN)
        elif HOLD0 <= f < OUT0:
            lvl_card = 16
        elif OUT0 <= f < MOVE0:
            lvl_card = round(16 * (MOVE0 - 1 - f) / F_CARD_OUT)
    else:
        # the move (over black) ends ON the wheel at ARRIVE and stays there
        u = 1.0 if f >= ARRIVE else move_u(f)
        x = REST_X + (WHEEL_CX - REST_X) * u
        y = REST_Y + (WHEEL_CY - REST_Y) * u
        rx = R0 + (WHEEL_RX - R0) * u
        ry = R0 + (WHEEL_RY - R0) * u
        th = morph_angle(f)
        if f == MOVE0:
            flags |= FL_CLEAR
        if f >= ARRIVE:                       # the title from the arrival, never before
            lvl_img = min(16, math.ceil(16 * (f - ARRIVE + 1) / F_FADE))
            flags |= FL_FLASH
        if f >= DIS0:
            dis = 1 + (f - DIS0) // F_DIS
    return dict(x=x, y=y, rx=rx, ry=ry, th=th, card=lvl_card, img=lvl_img,
                flags=flags, shown=shown, dis=dis)


def morph_angle(f):
    """the move keeps rolling: each frame's step left turns the emblem back
    by the step over the ring's mean radius."""
    th = 0.0
    px = REST_X
    for g in range(MOVE0, min(f, ARRIVE) + 1):
        u = 1.0 if g >= ARRIVE else move_u(g)
        x = REST_X + (WHEEL_CX - REST_X) * u
        r = R0 + ((WHEEL_RX + WHEEL_RY) / 2 - R0) * u
        th += (x - px) / r
        px = x
    return th


def q_ring(rx, ry):
    return (float(round(rx)), float(round(ry)))           # whole-pixel steps


def q_dot(rx, ry):
    return (round(rx * 2) / 2, round(ry * 2) / 2)


def move_u(f):
    """the move's progress at frame f (smoothstep over F_MOVE frames)."""
    return smooth(min(1.0, (f - MOVE0 + 1) / F_MOVE))


def _drawn(u):
    """the emblem as drawn at move progress u: centre and ring / disc sizes."""
    x = REST_X + (WHEEL_CX - REST_X) * u
    y = REST_Y + (WHEEL_CY - REST_Y) * u
    rx, ry = R0 + (WHEEL_RX - R0) * u, R0 + (WHEEL_RY - R0) * u
    d = E["dots"][0][1]
    return (round(x), round(y), q_ring(rx, ry), q_dot(d * rx / R0, d * ry / R0))


# the smoothstep's last frames move less than a pixel: the emblem is ON the
# wheel (centre and sizes, as drawn) a frame or two before u reaches 1. That
# frame is the arrival — the move snaps the rest of the way there — so the
# title never waits on an emblem that has visibly arrived.
ARRIVE = next(f for f in range(MOVE0, MOVE0 + F_MOVE) if _drawn(move_u(f)) == _drawn(1.0))
DIS0 = ARRIVE + F_FLASH         # the dissolve's first step
GONE = DIS0 + (DIS_STEPS - 1) * F_DIS   # the emblem gone
FRAMES = ARRIVE + F_FADE        # the settled title's first frame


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


def _hash(x, y):
    """a fixed pseudo-random 32-bit value per pixel (the dissolve's order)."""
    v = ((x * 73856093) ^ (y * 19349663) ^ 0x5BD1E995) & 0xFFFFFFFF
    v = ((v ^ (v >> 15)) * 0x2C1B3C6D) & 0xFFFFFFFF
    v = ((v ^ (v >> 12)) * 0x297A2D39) & 0xFFFFFFFF
    return v ^ (v >> 15)


def dissolve(px, k):
    """px with k/DIS_STEPS of its opaque pixels cleared, in a fixed scattered
    order (each step clears more of the same pixels: a dissolve)."""
    if k == 0:
        return px
    ys, xs = np.nonzero(px)
    order = sorted(range(len(ys)), key=lambda i: _hash(int(xs[i]), int(ys[i])))
    n = (len(order) * k) // DIS_STEPS
    out = px.copy()
    for i in order[:n]:
        out[ys[i], xs[i]] = 0
    return out


def ring_quadrant(rx, ry, k=0):
    """the ring's top-left quadrant, 32x32, its centre at the box's
    bottom-right corner, at dissolve step k. Palette indices 1..3."""
    w = max(MIN_STROKE, E["stroke"])

    def inside(x, y):
        dx, dy = x - QUAD, y - QUAD
        ro = (dx / (rx + w / 2)) ** 2 + (dy / (ry + w / 2)) ** 2
        ri = (dx / (rx - w / 2)) ** 2 + (dy / (ry - w / 2)) ** 2
        return (ro <= 1) & (ri > 1)
    return dissolve(shade(coverage(QUAD, QUAD, inside), 1), k)


def disc(rx, ry, k=0):
    """a disc centred on the 16x16 box's middle corner, at dissolve step k.
    Indices 4..6."""
    def inside(x, y):
        return ((x - DOT / 2) / rx) ** 2 + ((y - DOT / 2) / ry) ** 2 <= 1
    return dissolve(shade(coverage(DOT, DOT, inside), 4), k)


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


def line_pattern(x, y):
    """True where the lines layer has a line pixel (x, y >= 0, layer
    coordinates): 45-degree lines every LINE_PERIOD px, in dashes along
    them. P(x, y + 24) == P(x + 24, y): a scroll of 24 down-left is the
    same picture, so the scroll is kept to 0..23 (fgsc_card_scroll)."""
    x = np.asarray(x)
    y = np.asarray(y)
    on = (x + y) % LINE_PERIOD == LINE_PHASE
    k = (x + y - LINE_PHASE) // LINE_PERIOD           # which line
    u = ((x - y - LINE_PHASE) // 2 + k * STEP) % DASH  # where along it
    return on & (u >= GAP)


def card_split():
    """the card PNG -> the words alone: (rgb, mask) — every pixel that is not
    the panel or a line where intro_card.py drew them; a word pixel that sat
    on a line is re-blended over the panel (its coverage of the text's
    colour recovered from the line it was blended over), since the lines
    now move under the words. Also the panel and line colours."""
    from PIL import Image
    img = np.asarray(Image.open(CARD_PNG).convert("RGB")).astype(np.float64)
    if img.shape != (224, 256, 3):
        raise SystemExit(f"{CARD_PNG.name}: {img.shape[1]}x{img.shape[0]}, not 256x224")
    cols, counts = np.unique(img.reshape(-1, 3), axis=0, return_counts=True)
    order = np.argsort(-counts)
    panel, line = cols[order[0]], cols[order[1]]
    yy, xx = np.mgrid[0:224, 0:256]
    online = (xx + yy) % LINE_PERIOD == LINE_PHASE
    bg = np.where(online[..., None], line, panel)
    mask = np.any(img != bg, axis=2)
    root = ET.parse(SVG).getroot()
    fills = [np.array([int(t.get("fill").lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)
             for t in root.iter(f"{NS}text")]
    out = img.copy()
    for y, x in zip(*np.nonzero(mask & online)):
        f = fills[0] if y < TEXT_SPLIT_Y else fills[1]
        d = f - line
        a = float(np.clip(np.dot(img[y, x] - line, d) / np.dot(d, d), 0, 1))
        out[y, x] = panel + a * (f - panel)
    return np.clip(np.round(out), 0, 255).astype(np.uint8), mask, panel, line


def card():
    """the card -> (tiles bytes, map bytes: the words' 32x28 then the lines'
    64x32, palette words, tile count). One palette: 0 transparent, 1 the
    panel, 2 the line, 3..15 the words' coverage ramps."""
    rgb, mask, panel, _png_line = card_split()
    w = U.rgb_to_bgr555(rgb.reshape(-1, 3)).reshape(224, 256)
    stroke = [e for e in ET.parse(SVG).getroot().iter(f"{NS}g") if e.get("stroke")][0].get("stroke")
    stroke = np.array([int(stroke.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)
    line = np.round(stroke * LINE_OPACITY + panel * (1 - LINE_OPACITY))
    fixed = [int(v) for v in U.rgb_to_bgr555(np.array([panel, line], dtype=np.uint8))]
    cols, counts = np.unique(w[mask], return_counts=True)
    # fifteen colours: the panel and the line exactly, the words' coverage
    # ramps by k-means over the words' own colours, in 5-bit RGB
    rgb5 = lambda v: np.stack([v & 31, (v >> 5) & 31, (v >> 10) & 31], -1).astype(np.float64)  # noqa: E731
    keep = [i for i, c in enumerate(cols) if int(c) not in fixed]
    rest = np.array([int(cols[i]) for i in keep])
    wts = np.array([counts[i] for i in keep], dtype=np.float64)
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
    # the words: each word pixel -> the nearest of the panel and the words'
    # colours (never the line's: a line pixel that stood still would show)
    allp = rgb5(w.reshape(-1))
    cand = np.array([pal5[0]] + list(pal5[2:]), dtype=np.float64)
    d = ((allp[:, None, :] - cand[None]) ** 2).sum(-1)
    near = np.array([1] + list(range(3, 16)))[d.argmin(1)].reshape(224, 256)
    words = np.where(mask, near, 0).astype(np.uint8)
    # the lines: the panel (1) and the dashes (2) over a 512x256 layer
    yy, xx = np.mgrid[0:256, 0:512]
    lines = np.where(line_pattern(xx, yy), 2, 1).astype(np.uint8)
    assert np.array_equal(line_pattern(xx[:-24, :-24], yy[24:, :-24]),
                          line_pattern(xx[:-24, 24:], yy[:-24, :-24])), "the lines do not repeat 24 down-left"
    uniq, seen = [np.zeros((8, 8), dtype=np.uint8)], {}    # tile 0: blank (transparent)
    seen[uniq[0].tobytes()] = 0

    def tile_no(t):
        key = t.tobytes()
        if key not in seen:
            seen[key] = len(uniq)
            uniq.append(t)
        return (PANEL_TILES + seen[key]) | (CARD_PAL << 10) | (1 << 13)
    mapw = [tile_no(t) for t in U.cut_tiles(words)]
    lt = U.cut_tiles(lines).reshape(32, 64, 8, 8)
    for half in (0, 1):                     # 64x32: the left screen, then the right
        mapw += [tile_no(lt[r, half * 32 + c]) for r in range(32) for c in range(32)]
    chr_bytes = U.encode_tiles(np.array(uniq), 4)
    return chr_bytes, np.array(mapw, dtype="<u2"), np.array(palw, dtype="<u2"), len(uniq)


def build():
    """everything: (files dict, inc lines, the per-frame model list)."""
    rings, dots = [], []
    frames = []
    for f in range(FRAMES):
        m = model(f)
        rq = q_ring(m["rx"], m["ry"]) + (m["dis"],)
        s = m["rx"] / R0, m["ry"] / R0
        dr = q_dot(E["dots"][0][1] * s[0], E["dots"][0][1] * s[1]) + (m["dis"],)
        if not m["shown"]:                      # (nothing streamed: the first frames)
            rq, dr = rings[0] if rings else rq, dots[0] if dots else dr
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
        f"FGIN_MOVE0 = {MOVE0}            ; the card dark: BG1/BG2 back to the title's",
        f"FGIN_ARRIVE = {ARRIVE}           ; the emblem on the wheel; the title's first colour",
        f"FGIN_REC = {REC}",
        f"FGIN_HIDDEN = ${HIDDEN:02X}",
        f"FGIN_FL_FLASH = {FL_FLASH}",
        f"FGIN_FL_CLEAR = {FL_CLEAR}",
        f"FGIN_FL_SCROLL = {FL_SCROLL}",
        f"FGIN_LINE_PERIOD = {LINE_PERIOD}     ; the lines' scroll wraps here (down-left)",
        f"FGIN_RINGS = {len(rings)}          ; ring quadrant frames, 512 B each",
        f"FGIN_DOTS = {len(dots)}            ; disc frames, 128 B each",
        f"FGIN_RING_BYTES = {QUAD * QUAD // 2}",
        f"FGIN_DOT_BYTES = {DOT * DOT // 2}",
        f"FGIN_DOT0 = {len(rings) * QUAD * QUAD // 2}    ; the disc frames' offset in the blob",
        f"FGIN_CARD_PAL = {CARD_PAL}",
        f"FGIN_CARD_TILES = {ntiles}",
        f"FGIN_PANEL_TILES = {PANEL_TILES}",
        f"FGIN_WORDS_MAP_BYTES = {WORDS_MAP_BYTES}    ; the card map blob: the words' map (BG1)...",
        f"FGIN_LINES_MAP_BYTES = {LINES_MAP_BYTES}    ; ...then the lines' 64x32 (BG2)",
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
