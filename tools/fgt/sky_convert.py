#!/usr/bin/env python3
"""sky_convert.py — SUPERFORGE GT: horizon panoramas and sky gradients to SNES data.

Art bible section 4. Per theme t (0..5) this reads

    art/fgt/sky/sky<t>.png    512 x 72 RGBA panorama (lines 0..23 empty)
    art/fgt/sky/grad<t>.json  backdrop base colour + gradient key stops

and writes, under build/assets/fgt/,

    fgt_sky<t>_chr.bin       <= 224 tiles x 32 B, SNES 4bpp planar, tile 0 empty
    fgt_sky<t>_map.bin       64 x 12 tilemap words (lines 0..71 and three empty
                             rows: the engine's slot), little-endian
                             `vhopppcc cccccccc`: tile number relative to the
                             start of the sky CHR, palette field 1 or 2 (BG
                             palettes 1 and 2 = CGRAM 16..31 and 32..47),
                             priority 0, H/V flip bits as needed
    fgt_sky<t>_pal.bin       32 BGR555 words for CGRAM 16..47 (two palettes,
                             colour 0 of each is the transparent slot = 0)
    fgt_sky<t>_grad.bin      224 x 3 B: R, G, B (0..31) per scanline
    fgt_sky<t>_math.bin      224 B: CGADSUB per scanline ($21, or $23 on the
                             scenery's haze lines over the strip: BG2 in
                             the math too — add_haze)
    fgt_sky<t>_backdrop.bin  one BGR555 word: CGRAM 0 in the race

Deterministic (pure integer work, no clocks, no randomness); needs only numpy,
Pillow and the standard library. Budget or format violations exit non-zero
with a message naming the theme and the rule.

    sky_convert.py                      convert every theme found in --src
    sky_convert.py --themes 0 5         only these (--theme 3 is the same flag)
    sky_convert.py --check              re-derive and compare with the files
                                        already in --out (non-zero on a diff)
    sky_convert.py --roundtrip DIR      decode the files in --out back to
                                        DIR/sky<t>_roundtrip.png and require a
                                        pixel-exact match with the source PNG

grad<t>.json
    {"theme": "SUNSET BAY",
     "backdrop": [r, g, b],             5-bit; the sky's darkest tone
     "stops": [[line, r, g, b], ...],   5-bit key stops, lines ascending, the
                                        first at line 0 and the last at 223;
                                        linear interpolation, round half up
     "fog": {"k": 0.85, "from": 0.15},  optional distance fog on the floor lines
                                        (add_fog); "colour": [r, g, b] overrides
                                        the add it ramps to (by default what
                                        takes "ground" to the horizon's sky)
     "haze": {"white": 0.4, "top": 54,  optional seam haze (add_haze): the
              "gamma": 2, "lift": 1.8}} panorama's lines top..71 (BG2 in the
                                        math over the strip; "top" on the
                                        strip fogs no scenery) and the floor
                                        both fog
                                        into one haze — the sky just above
                                        the horizon taken `white` of the way
                                        to white ("colour" names it instead).
                                        "gamma" bends the scenery's ramp,
                                        "lift" pushes its dark feet further
                                        into the haze, "base" overrides the
                                        colour the add is measured from (each
                                        haze line's own mean). The floor's fog then
                                        ramps to the haze and its "colour" is
                                        not used. The panorama's far-ground
                                        strip must be CLEAR: it shows the haze
    Any other key is ignored (the artist keeps notes there).

The two palettes are solved from the picture: every tile's colours must sit
inside one 15-colour palette, and the solver finds the split. Within a palette
the colours are ordered darkest first, so the output does not depend on the
order pixels happen to be met in.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry as G  # noqa: E402

N_THEMES = 11         # (new tracks) circuits 0..10: a sky each
PANO_W = 512
PANO_H = G.SEAM                      # 72: the Mode 1 sky band (camera d)
MAP_W = PANO_W // 8                  # 64
ART_ROWS = PANO_H // 8               # 9 map rows hold the picture
MAP_H = 12                           # the engine's map slot (fgt_sky: two 32 x 12
                                     # halves); rows ART_ROWS.. are the empty tile
MAX_TILES = 224                      # including the empty tile 0
PAL_COLORS = 15                      # usable colours per palette (index 0 = clear)
PAL_FIELDS = (1, 2)                  # BG palette numbers the map selects
FOG_FROM_MIN = 0.15                  # the fog starts no nearer than this x the far clip
HAZE_END = int(G.line_of(FOG_FROM_MIN * G.FAR_FWD)) + 2   # 159: the gradient is
                                     # zero from here down (the cars' lines)
SOLVER_NODE_LIMIT = 2_000_000


class SkyError(Exception):
    pass


# --- colour ------------------------------------------------------------------
def expand5(c: int) -> int:
    return (c << 3) | (c >> 2)


def bgr555(rgb5) -> int:
    r, g, b = (int(v) for v in rgb5)
    return (b << 10) | (g << 5) | r


def luma_key(rgb5):
    """Sort key: darkest first, ties broken on the colour itself."""
    r, g, b = rgb5
    return (2 * r + 5 * g + b, r, g, b)


# --- the gradient ------------------------------------------------------------
def build_gradient(spec: dict, tag: str) -> tuple[np.ndarray, tuple[int, int, int]]:
    try:
        backdrop = tuple(int(v) for v in spec["backdrop"])
        stops = [tuple(int(v) for v in s) for s in spec["stops"]]
    except (KeyError, TypeError, ValueError) as e:
        raise SkyError(f"{tag}: grad json needs 'backdrop' [r,g,b] and 'stops' "
                       f"[[line,r,g,b],...] ({e})") from None
    if len(backdrop) != 3 or not all(0 <= v <= 31 for v in backdrop):
        raise SkyError(f"{tag}: backdrop {backdrop} is not three 0..31 values")
    if len(stops) < 2:
        raise SkyError(f"{tag}: the gradient needs at least two stops")
    for s in stops:
        if len(s) != 4 or not all(0 <= v <= 31 for v in s[1:]):
            raise SkyError(f"{tag}: stop {s} is not [line, r, g, b] with 0..31 colours")
    lines = [s[0] for s in stops]
    if lines != sorted(set(lines)):
        raise SkyError(f"{tag}: stop lines must be strictly ascending: {lines}")
    if lines[0] != 0 or lines[-1] != G.SCREEN_H - 1:
        raise SkyError(f"{tag}: the first stop must be line 0 and the last line "
                       f"{G.SCREEN_H - 1} (got {lines[0]} and {lines[-1]})")
    grad = np.zeros((G.SCREEN_H, 3), dtype=np.uint8)
    for (y0, *c0), (y1, *c1) in zip(stops, stops[1:]):
        span = y1 - y0
        for y in range(y0, y1 + 1):
            for ch in range(3):
                num = c0[ch] * (y1 - y) + c1[ch] * (y - y0)
                grad[y, ch] = (2 * num + span) // (2 * span)      # round half up
    fog = spec.get("fog")
    if fog is not None:
        grad = add_fog(grad, fog, backdrop, spec.get("ground"), tag)
    if grad[HAZE_END:].any():
        y = HAZE_END + int(np.argmax(grad[HAZE_END:].any(axis=1)))
        raise SkyError(f"{tag}: the floor haze must be zero from line {HAZE_END} "
                       f"down, but line {y} is {grad[y].tolist()}")
    return grad, backdrop


def add_fog(grad: np.ndarray, fog: dict, backdrop, ground, tag: str) -> np.ndarray:
    """The distance fog (design.md 2.1): on each floor line y, whose ground
    is v(y) texels ahead, the add becomes at least

        k * f(v) * C,   f = clamp((v - from*far) / ((1 - from)*far), 0, 1)

    where C is what the theme's ground needs to become the sky's colour on
    the horizon line (backdrop + the gradient at Y_H, less the ground colour,
    each channel at least 0) — or "colour" if the spec names one. It ramps
    from `from` x the far clip (no add) to the seam (k x C), so the far
    floor fades into the sky it meets and its shimmer and hard edge go with
    it. Additive colour can only brighten: a channel where the ground is
    already brighter than the sky keeps its own. No CPU and no HDMA channel:
    it is the same three COLDATA planes' data.

    "gamma" (default 1) bends the ramp (f ** gamma: under 1 the fog reaches
    nearer). "haze": "replace" (the default) makes the fog the floor lines'
    whole add — the stops' own floor haze, drawn for the old camera, peaked
    past the sky's colour and read as a pale band; "keep" takes the larger."""
    try:
        k, v0 = float(fog["k"]), float(fog["from"])
        gamma = float(fog.get("gamma", 1.0))
        keep = fog.get("haze", "replace") == "keep"
        colour = fog.get("colour")
    except (KeyError, TypeError, ValueError) as e:
        raise SkyError(f"{tag}: fog needs 'k' and 'from' ({e})") from None
    if not (0.0 < k <= 1.0) or not (FOG_FROM_MIN <= v0 < 1.0) or not (0.5 <= gamma <= 2.0):
        raise SkyError(f"{tag}: fog k {k} must be in (0, 1], from {v0} in [{FOG_FROM_MIN}, 1) "
                       f"and gamma {gamma} in [0.5, 2]")
    if fog.get("haze", "replace") not in ("keep", "replace"):
        raise SkyError(f"{tag}: fog haze must be 'keep' or 'replace'")
    if colour is None:
        if ground is None:
            raise SkyError(f"{tag}: fog without a 'colour' needs the theme's 'ground'")
        colour = [max(0, min(31, int(backdrop[c]) + int(grad[int(G.Y_H), c])) - int(ground[c]))
                  for c in range(3)]
    hz = [int(v) for v in colour]
    if len(hz) != 3 or not all(0 <= v <= 31 for v in hz):
        raise SkyError(f"{tag}: the fog colour {hz} is not three 0..31 values")
    out = grad.copy()
    far = G.FAR_FWD
    for y in range(G.SEAM, G.SCREEN_H):
        f = min(1.0, max(0.0, (G.fwd_at(y) - v0 * far) / ((1.0 - v0) * far))) ** gamma
        for ch in range(3):
            add = int(k * f * hz[ch] + 0.5)
            out[y, ch] = max(int(out[y, ch]), add) if keep else add
    return out


# --- the seam haze (playtest 1) ------------------------------------------------
# CGADSUB per scanline, written by the red plane's HDMA channel beside its
# COLDATA byte (engine/features/fgt_sky): add, BG1 + backdrop everywhere —
# the sky's gradient on the backdrop, the fog on the floor — and on the HAZE
# LINES add, BG1 + BG2 + backdrop, so the panorama's lowest lines take the
# fixed colour too. Bits: b7 subtract (0), b5 backdrop, b1 BG2, b0 BG1.
MATH_BASE = (1 << 5) | (1 << 0)          # $21: what the static CGADSUB was
MATH_HAZE = MATH_BASE | (1 << 1)         # $23: ...and BG2
HAZE_TOP_MIN = G.HUD_LINES               # 24: the haze lines may climb the scenery
                                         # (they must be opaque: add_haze)


def haze_colour(spec: dict, backdrop, grad: np.ndarray) -> list[int]:
    """The seam haze T (5-bit): `colour`, or the sky's colour just above the
    geometric horizon taken `white` of the way to white — and never darker
    than the theme's ground, which is what the floor shows under it at the
    seam (the fog is an add: it cannot take the floor below its own colour)."""
    hz = spec["haze"]
    if "colour" in hz:
        t = [int(v) for v in hz["colour"]]
    else:
        w = float(hz["white"])
        y = int(G.Y_H) - 1
        sky = [min(31, int(backdrop[c]) + int(grad[y, c])) for c in range(3)]
        t = [min(31, int(sky[c] + w * (31 - sky[c]) + 0.5)) for c in range(3)]
    return [max(t[c], int(spec["ground"][c])) for c in range(3)]


def haze_base(spec: dict, col: np.ndarray, y: int) -> list[float]:
    """The colour line y's haze is added FROM: the mean of the panorama's
    pixels on that line (or the haze's "base") — so the add points from what
    the line, on average, is toward the haze: a line of pale far plain takes
    a little, a line of dark mountain feet a lot, and neither is tinted."""
    hz = spec["haze"]
    if "base" in hz:
        return [float(v) for v in hz["base"]]
    px = col[y][col[y] >= 0]
    return [float(((px >> (5 * c)) & 31).mean()) for c in range(3)]


def haze_strip_top(col: np.ndarray) -> int:
    """The first line of the far-ground strip: the run of lines down to the
    seam that each have a clear pixel (PANO_H if line 71 is opaque)."""
    y = PANO_H
    while y > 0 and (col[y - 1] < 0).any():
        y -= 1
    return y


def add_haze(grad: np.ndarray, spec: dict, backdrop, col: np.ndarray, tag: str):
    """The seam haze (docs/fgt/design.md 2.1 "The seam haze"): one haze T that
    the sky's lowest lines and the floor's farthest lines both ramp into.

      * the scenery's lines `top`..(strip − 1): BG2 joins the math and the
        add draws each line toward the haze, lift x a ** gamma of the way —
        its feet fog into the haze ("top" on the strip: none do);
      * the strip's lines: the strip is CLEAR in the panorama, so it shows
        the backdrop plus the add — the haze itself, a different colour on
        every line — and BG2 stays out of the math there, so whatever stands
        in it keeps its own colours;
      * the floor (line 72 down): the "fog" block's ramp, now to T − ground
        (k x of it on the seam line), so the far floor's average meets the
        haze's last line and its detail shows through the add.

    Returns (grad, math): the COLDATA planes and the CGADSUB byte per line.
    A theme without "haze" keeps the old picture: math is $21 on every line."""
    math = np.full(G.SCREEN_H, MATH_BASE, dtype=np.uint8)
    hz = spec.get("haze")
    if hz is None:
        return grad, math
    try:
        top = int(hz["top"])
        gamma = float(hz.get("gamma", 1.0))
        lift = float(hz.get("lift", 1.0))
        if "colour" not in hz:
            float(hz["white"])
    except (KeyError, TypeError, ValueError) as e:
        raise SkyError(f"{tag}: haze needs 'top' and 'white' (or 'colour') ({e})") from None
    if not (HAZE_TOP_MIN <= top <= PANO_H - 2) or not (0.25 <= gamma <= 4.0):
        raise SkyError(f"{tag}: haze top {top} must be in {HAZE_TOP_MIN}..{PANO_H - 2} "
                       f"and gamma {gamma} in [0.25, 4]")
    if not (1.0 <= lift <= 3.0):
        raise SkyError(f"{tag}: haze lift {lift} must be in [1, 3]")
    if "colour" not in hz and not (0.0 <= float(hz["white"]) <= 1.0):
        raise SkyError(f"{tag}: haze white {hz['white']} must be in [0, 1]")
    fog = spec.get("fog")
    if fog is None or spec.get("ground") is None:
        raise SkyError(f"{tag}: haze needs the floor's 'fog' block and the theme's 'ground'")
    t = haze_colour(spec, backdrop, grad)
    if not all(0 <= v <= 31 for v in t) or any(t[c] < int(backdrop[c]) for c in range(3)):
        raise SkyError(f"{tag}: the haze {t} must be 0..31 and no darker than the backdrop "
                       f"{list(backdrop)} it is added to")
    # the far-ground strip is CLEAR: it shows the backdrop plus the add, so
    # the add is its colour. Every haze line above it must be opaque (a clear
    # pixel there would show the backdrop plus a sliver of haze: a dark hole)
    ys = haze_strip_top(col)
    if ys < top:
        raise SkyError(f"{tag}: the haze top {top} is under the clear strip (line {ys}): the "
                       f"haze must start on the strip or on the scenery above it")
    clear = col[top:ys] < 0
    if clear.any():
        y, x = np.argwhere(clear)[0]
        raise SkyError(f"{tag}: the haze lines {top}..{ys - 1} above the strip must be opaque "
                       f"(BG2 is in the math there: a clear pixel would show the backdrop "
                       f"plus the haze, not the sky); pixel ({x},{top + y}) is clear")
    floor = dict(fog, colour=[max(0, t[c] - int(spec["ground"][c])) for c in range(3)], haze="replace")
    out = add_fog(grad, floor, backdrop, spec["ground"], tag)
    # the clear strip shows at least the backdrop, so the floor's seam line
    # must reach it on average or the two cannot meet: a channel whose fog
    # stops short of the backdrop has its whole floor ramp scaled up to it
    for c in range(3):
        need = int(backdrop[c]) - int(spec["ground"][c])
        have = int(out[G.SEAM, c])
        if need > have:
            if have <= 0:
                raise SkyError(f"{tag}: the floor's fog adds nothing to channel {c} at the seam, "
                               f"but the ground is {need} under the backdrop there; give the "
                               f"haze more of that channel")
            for y in range(G.SEAM, G.SCREEN_H):
                out[y, c] = min(31, int(int(out[y, c]) * need / have + 0.5))
    # the scenery's lines, top..ys-1: the add that takes the line's mean
    # colour (a ** gamma) of the way to the haze, all the way at the strip —
    # `lift` times that, so the darker part of the scenery's feet reaches the
    # haze too (the lighter clips toward white: thick haze) —
    # the haze is thickest where the ground meets the scenery, the farthest
    # ground in the picture (an add: a channel already past it keeps its own)
    for y in range(top, ys):
        a = lift * ((y - top + 1) / (ys - top)) ** gamma
        base = haze_base(spec, col, y)
        out[y] = [max(0, min(31, int((t[c] - base[c]) * a + 0.5))) for c in range(3)]
        math[y] = MATH_HAZE
    # the strip's lines, ys..71: ground nearer and nearer, so the haze thins
    # in a straight line from the scenery's foot as the picture shows it
    # (the line over the strip, its mean, fogged) — or from the haze itself
    # where no scenery line is fogged (`top` on the strip) — to the floor's
    # seam line as the floor shows it on average (its ground plus its fog
    # add): neither the strip's top edge nor the seam is a step, and no two
    # lines far apart are one colour. BG2 stays OUT of the math on the strip's
    # lines: their clear pixels (the backdrop, always in the math) are the
    # haze, and anything standing in the strip — a grandstand's foot, a
    # hangar's door, a lantern — keeps its own colours, a solid thing with
    # the haze round it, not a light band across it (playtest 1, GRAND
    # CIRCUIT's stand)
    near = [min(31, int(spec["ground"][c]) + int(out[PANO_H, c])) for c in range(3)]
    if ys > top:
        above = col[ys - 1]
        peak = [float(np.minimum(31, ((above >> (5 * c)) & 31) + int(out[ys - 1, c])).mean())
                for c in range(3)]
    else:
        peak = [float(v) for v in t]
    for y in range(ys, PANO_H):
        f = (y - ys + 1) / (PANO_H - ys + 1)
        want = [peak[c] + (near[c] - peak[c]) * f for c in range(3)]
        out[y] = [max(0, min(31, int(want[c] - int(backdrop[c]) + 0.5))) for c in range(3)]
    # a flat line of the haze — one colour end to end AS SHOWN: the clear
    # strip with nothing standing in it, or scenery whose add clips every
    # pixel to white — three such lines in a row must not be one colour, or
    # the band is back
    bd = np.array([int(v) for v in backdrop])
    # ...and the strip itself, where it is clear (the haze as it is, whether
    # or not something stands in the line): no three lines one colour
    haze = [tuple(min(31, int(bd[k]) + int(out[y, k])) for k in range(3)) for y in range(ys, PANO_H)]
    for k in range(len(haze) - 2):
        if haze[k] == haze[k + 1] == haze[k + 2]:
            raise SkyError(f"{tag}: the clear strip's lines {ys + k}..{ys + k + 2} are all "
                           f"{list(haze[k])} — a flat band; lower the floor fog's 'k' (the strip "
                           f"thins from the scenery's foot to the floor's seam line: too few steps)")
    shown, run = None, 0
    for y in range(top, PANO_H):
        row = col[y]
        rgb = np.stack([(row >> (5 * k)) & 31 for k in range(3)], axis=1)
        add = out[y].astype(int)[None, :]
        px = np.where((row < 0)[:, None], np.minimum(31, bd[None, :] + add),
                      np.minimum(31, rgb + add) if math[y] != MATH_BASE else rgb)
        if not (px == px[0]).all():
            shown, run = None, 0
            continue
        c = tuple(int(v) for v in px[0])
        run = run + 1 if c == shown else 1
        shown = c
        if run >= 3:
            raise SkyError(f"{tag}: lines {y - 2}..{y} of the haze show {list(c)} end to end — "
                           f"a flat band; if it is white the scenery's feet clip (lower 'lift' "
                           f"or 'gamma'), else the strip has too few steps from its foot to "
                           f"the floor (lower the floor fog's 'k')")
    return out, math


# --- the panorama ------------------------------------------------------------
def load_panorama(path: Path, tag: str) -> np.ndarray:
    """Return a (PANO_H, 512) int32 array: -1 where transparent, else the 15-bit
    colour r | g << 5 | b << 10."""
    img = Image.open(path)
    if img.size != (PANO_W, PANO_H):
        raise SkyError(f"{tag}: {path.name} is {img.size[0]}x{img.size[1]}, "
                       f"must be {PANO_W}x{PANO_H}")
    px = np.asarray(img.convert("RGBA")).astype(np.int32)
    alpha = px[..., 3]
    bad = (alpha != 0) & (alpha != 255)
    if bad.any():
        y, x = np.argwhere(bad)[0]
        raise SkyError(f"{tag}: alpha must be 0 or 255; pixel ({x},{y}) has "
                       f"{alpha[y, x]} ({int(bad.sum())} such pixels)")
    opaque = alpha == 255
    if opaque[:G.HUD_LINES].any():
        y, x = np.argwhere(opaque[:G.HUD_LINES])[0]
        raise SkyError(f"{tag}: lines 0..{G.HUD_LINES - 1} are the HUD strip and "
                       f"must be empty; pixel ({x},{y}) is opaque")
    c5 = px[..., :3] >> 3
    exact = ((c5 << 3) | (c5 >> 2)) == px[..., :3]
    off = opaque & ~exact.all(axis=-1)
    if off.any():
        y, x = np.argwhere(off)[0]
        raise SkyError(f"{tag}: pixel ({x},{y}) is {px[y, x, :3].tolist()}, not an "
                       f"exact 5-bit colour ({int(off.sum())} such pixels) — "
                       f"author in BGR555 steps (v << 3 | v >> 2)")
    straddle = opaque[G.SKY_SPLIT - 1] & opaque[G.SKY_SPLIT]
    if straddle.any():
        x = int(np.argmax(straddle))
        raise SkyError(f"{tag}: something crosses the parallax seam at line "
                       f"{G.SKY_SPLIT} (column {x}, {int(straddle.sum())} columns): "
                       f"lines {G.SKY_SPLIT - 1} and {G.SKY_SPLIT} are both opaque "
                       f"there, and the two layers scroll at different speeds")
    col = c5[..., 0] | (c5[..., 1] << 5) | (c5[..., 2] << 10)
    return np.where(opaque, col, -1)


def cells(col: np.ndarray):
    for ty in range(ART_ROWS):
        for tx in range(MAP_W):
            yield ty, tx, col[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]


def solve_palettes(col: np.ndarray, tag: str) -> list[list[int]]:
    """Split the picture's colours into two palettes of <= 15 such that every
    tile's colours sit inside one of them. Deterministic backtracking over the
    maximal per-tile colour sets."""
    sets = set()
    for ty, tx, cell in cells(col):
        s = frozenset(int(v) for v in np.unique(cell) if v >= 0)
        if len(s) > PAL_COLORS:
            raise SkyError(f"{tag}: tile ({tx},{ty}) [pixels x {tx * 8}.., y {ty * 8}..] "
                           f"uses {len(s)} colours; a tile may use at most {PAL_COLORS}")
        if s:
            sets.add(s)
    maximal = [s for s in sets if not any(s < o for o in sets)]
    maximal.sort(key=lambda s: (-len(s), sorted(s)))
    pals: list[set] = [set(), set()]
    nodes = 0

    def place(i: int) -> bool:
        nonlocal nodes
        nodes += 1
        if nodes > SOLVER_NODE_LIMIT:
            raise SkyError(f"{tag}: the palette split did not converge — simplify "
                           f"the colour sets the tiles use")
        if i == len(maximal):
            return True
        s = maximal[i]
        for p in (0, 1):
            if i == 0 and p == 1:
                break                           # symmetry: the first set goes in palette 1
            add = s - pals[p]
            if len(pals[p]) + len(add) <= PAL_COLORS:
                pals[p] |= add
                if place(i + 1):
                    return True
                pals[p] -= add
        return False

    if not place(0):
        total = len(set().union(*sets)) if sets else 0
        raise SkyError(f"{tag}: the picture's {total} colours cannot be split into "
                       f"two {PAL_COLORS}-colour palettes with every tile inside one "
                       f"palette — reduce the colours, or keep each tile to one ramp family")

    def unpack(v):
        return (v & 31, (v >> 5) & 31, (v >> 10) & 31)

    return [sorted(p, key=lambda v: luma_key(unpack(v))) for p in pals]


def encode_tile(idx: np.ndarray) -> bytes:
    """8x8 palette indices (0..15) -> 32 B SNES 4bpp planar."""
    if idx.min() < 0 or idx.max() > 15:
        raise SkyError("internal: palette index outside 0..15")
    out = bytearray()
    for lo in (0, 2):
        for y in range(8):
            for plane in (lo, lo + 1):
                byte = 0
                for x in range(8):
                    byte |= ((int(idx[y, x]) >> plane) & 1) << (7 - x)
                out.append(byte)
    return bytes(out)


def decode_tile(blob: bytes) -> np.ndarray:
    idx = np.zeros((8, 8), dtype=np.uint8)
    for y in range(8):
        planes = (blob[2 * y], blob[2 * y + 1], blob[16 + 2 * y], blob[17 + 2 * y])
        for x in range(8):
            v = 0
            for p in range(4):
                v |= ((planes[p] >> (7 - x)) & 1) << p
            idx[y, x] = v
    return idx


def build_tiles(col: np.ndarray, pals: list[list[int]], tag: str):
    """Return (chr bytes, map words uint16[12,64], per-map-row new-tile counts)."""
    lut = [{c: i + 1 for i, c in enumerate(p)} for p in pals]
    pal_sets = [set(p) for p in pals]
    tiles: list[bytes] = [bytes(32)]              # tile 0: the empty tile
    index: dict[bytes, tuple[int, int]] = {}      # variant bytes -> (tile, flip bits)

    def register(idx: np.ndarray) -> None:
        n = len(tiles)
        tiles.append(encode_tile(idx))
        # every orientation of the stored tile, so a later cell finds its flip
        for flip, arr in ((0, idx), (1, idx[:, ::-1]), (2, idx[::-1, :]), (3, idx[::-1, ::-1])):
            index.setdefault(arr.tobytes(), (n, flip))

    tmap = np.full((MAP_H, MAP_W), PAL_FIELDS[0] << 10, dtype=np.uint16)
    new_per_row = [0] * MAP_H
    pal_use = [0, 0]
    for ty, tx, cell in cells(col):
        used = set(int(v) for v in np.unique(cell) if v >= 0)
        if not used:
            tmap[ty, tx] = PAL_FIELDS[0] << 10
            continue
        p = 0 if used <= pal_sets[0] else 1
        idx = np.zeros((8, 8), dtype=np.uint8)
        for c in used:
            idx[cell == c] = lut[p][c]
        key = idx.tobytes()
        if key not in index:
            register(idx)
            new_per_row[ty] += 1
        n, flip = index[key]
        pal_use[p] += 1
        tmap[ty, tx] = n | (PAL_FIELDS[p] << 10) | ((flip & 1) << 14) | ((flip >> 1) << 15)
    if len(tiles) > MAX_TILES:
        rows = ", ".join(f"row {r}: {n}" for r, n in enumerate(new_per_row) if n)
        raise SkyError(f"{tag}: {len(tiles)} unique tiles (with the empty tile; flips "
                       f"folded), the budget is {MAX_TILES}. New tiles first met per "
                       f"map row — {rows}")
    return b"".join(tiles), tmap, new_per_row, pal_use


# --- one theme ---------------------------------------------------------------
def convert(t: int, src: Path):
    tag = f"sky{t}"
    png, js = src / f"sky{t}.png", src / f"grad{t}.json"
    for p in (png, js):
        if not p.exists():
            raise SkyError(f"{tag}: missing {p}")
    try:
        spec = json.loads(js.read_text())
    except json.JSONDecodeError as e:
        raise SkyError(f"{tag}: {js.name} is not valid JSON ({e})") from None
    grad, backdrop = build_gradient(spec, tag)
    col = load_panorama(png, tag)
    grad, math = add_haze(grad, spec, backdrop, col, tag)
    pals = solve_palettes(col, tag)
    chr_blob, tmap, new_per_row, pal_use = build_tiles(col, pals, tag)
    pal_words = np.zeros(32, dtype="<u2")
    for p, colours in enumerate(pals):
        pal_words[p * 16 + 1:p * 16 + 1 + len(colours)] = colours   # already bgr555
    blobs = {
        f"fgt_sky{t}_chr.bin": chr_blob,
        f"fgt_sky{t}_map.bin": tmap.astype("<u2").tobytes(),
        f"fgt_sky{t}_pal.bin": pal_words.tobytes(),
        f"fgt_sky{t}_grad.bin": grad.tobytes(),
        f"fgt_sky{t}_math.bin": math.tobytes(),
        f"fgt_sky{t}_backdrop.bin": int(bgr555(backdrop)).to_bytes(2, "little"),
    }
    assert len(blobs[f"fgt_sky{t}_map.bin"]) == MAP_W * MAP_H * 2
    assert len(blobs[f"fgt_sky{t}_pal.bin"]) == 64
    assert len(blobs[f"fgt_sky{t}_grad.bin"]) == G.SCREEN_H * 3
    assert len(blobs[f"fgt_sky{t}_math.bin"]) == G.SCREEN_H
    info = {
        "name": spec.get("theme", ""),
        "tiles": len(chr_blob) // 32,
        "far": sum(new_per_row[:G.SKY_SPLIT // 8]),
        "near": sum(new_per_row[G.SKY_SPLIT // 8:]),
        "pal": [len(p) for p in pals],
        "pal_cells": pal_use,
    }
    return blobs, info


def decode(t: int, out: Path) -> np.ndarray:
    """The files in `out` back to a PANO_H x 512 RGBA array."""
    chr_blob = (out / f"fgt_sky{t}_chr.bin").read_bytes()
    tmap = np.frombuffer((out / f"fgt_sky{t}_map.bin").read_bytes(), dtype="<u2").reshape(MAP_H, MAP_W)
    pal = np.frombuffer((out / f"fgt_sky{t}_pal.bin").read_bytes(), dtype="<u2")
    ntiles = len(chr_blob) // 32
    tiles = [decode_tile(chr_blob[i * 32:i * 32 + 32]) for i in range(ntiles)]
    img = np.zeros((PANO_H, PANO_W, 4), dtype=np.uint8)
    if (tmap[ART_ROWS:] != PAL_FIELDS[0] << 10).any():
        raise SkyError(f"sky{t}: the map rows below the sky band ({ART_ROWS}..{MAP_H - 1}) are not empty")
    for ty in range(ART_ROWS):
        for tx in range(MAP_W):
            w = int(tmap[ty, tx])
            n, p = w & 0x3FF, (w >> 10) & 7
            if n >= ntiles:
                raise SkyError(f"sky{t}: map cell ({tx},{ty}) names tile {n} of {ntiles}")
            if p not in PAL_FIELDS:
                raise SkyError(f"sky{t}: map cell ({tx},{ty}) selects palette {p}")
            if w & 0x2000:
                raise SkyError(f"sky{t}: map cell ({tx},{ty}) has the priority bit set")
            idx = tiles[n]
            if w & 0x4000:
                idx = idx[:, ::-1]
            if w & 0x8000:
                idx = idx[::-1, :]
            words = pal[(p - 1) * 16 + idx.astype(np.int32)]
            cell = img[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            for ch, sh in enumerate((0, 5, 10)):
                v = (words >> sh) & 31
                cell[..., ch] = (v << 3) | (v >> 2)
            cell[..., 3] = np.where(idx > 0, 255, 0)
            cell[idx == 0, :3] = 0
    return img


def roundtrip(t: int, src: Path, out: Path, dest: Path) -> None:
    img = decode(t, out)
    dest.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img, "RGBA").save(dest / f"sky{t}_roundtrip.png")
    ref = np.asarray(Image.open(src / f"sky{t}.png").convert("RGBA")).copy()
    ref[ref[..., 3] == 0] = 0
    diff = (img != ref).any(axis=-1)
    if diff.any():
        y, x = np.argwhere(diff)[0]
        raise SkyError(f"sky{t}: round trip differs from the source at {int(diff.sum())} "
                       f"pixels, first at ({x},{y}): {img[y, x].tolist()} vs {ref[y, x].tolist()}")


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--src", type=Path, default=root / "art/fgt/sky")
    ap.add_argument("--out", type=Path, default=root / "build/assets/fgt")
    ap.add_argument("--themes", "--theme", type=int, nargs="*", dest="themes", metavar="T",
                    help="theme ids to convert (default: every sky<t>.png in --src)")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--roundtrip", type=Path, metavar="DIR")
    a = ap.parse_args()
    themes = a.themes if a.themes else [t for t in range(N_THEMES) if (a.src / f"sky{t}.png").exists()]
    if not themes:
        print(f"sky_convert: no sky<t>.png found in {a.src}", file=sys.stderr)
        return 1
    rc = 0
    for t in themes:
        try:
            if not 0 <= t < N_THEMES:
                raise SkyError(f"sky{t}: theme must be 0..{N_THEMES - 1}")
            blobs, info = convert(t, a.src)
            if a.check:
                for name, blob in blobs.items():
                    f = a.out / name
                    if not f.exists():
                        raise SkyError(f"sky{t}: --check: {f} is missing")
                    if f.read_bytes() != blob:
                        raise SkyError(f"sky{t}: --check: {f} is stale (differs from "
                                       f"what the sources convert to)")
            else:
                a.out.mkdir(parents=True, exist_ok=True)
                for name, blob in blobs.items():
                    (a.out / name).write_bytes(blob)
            if a.roundtrip:
                roundtrip(t, a.src, a.out, a.roundtrip)
            verb = "ok " if a.check else "-> "
            print(f"sky{t} {info['name']:<14s} {verb} {info['tiles']:3d}/{MAX_TILES} tiles "
                  f"(far {info['far']}, near {info['near']}, +1 empty)  palettes "
                  f"{info['pal'][0]}+{info['pal'][1]} colours, {info['pal_cells'][0]}+"
                  f"{info['pal_cells'][1]} cells"
                  + ("  round trip exact" if a.roundtrip else ""))
        except SkyError as e:
            print(f"sky_convert: ERROR: {e}", file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
