#!/usr/bin/env python3
"""title_fx.py — SUPERFORGE GT: the title screen's sprite effects, as data.

The title is one BG1 picture (tools/fgt/ui_convert.py). Three effects sit on
it as sprites, and this tool makes their tiles, their palettes and their
layout from the CONVERTED picture (the blobs the ROM links, so the sprites
line up with the pixels the PPU draws, not with an earlier render):

  SHINE   48 16x16 sprites that cover every coloured pixel of the logo's
          letters (SUPERFORGE, GT and the speed bars; not their black outline
          or shadow) with that pixel's colour lit up within its own hue —
          navy to pale blue, blue to ice, orange to pale gold, red to light
          orange. The sprites are
          masked by the OBJ window (two slanted bands, set per scanline by
          HDMA) so only a stripe of them shows: a light sweeping across the
          letters, every letter brightening in its own colour.
  GLINTS  a four-point star in three sizes (32x32, 16x16, 16x16) that pops on
          the car's headlights and on its paint.
  GLOW    a ring two pixels wide around PRESS START (the font's glyphs,
          dilated, less the glyphs), coloured in bands across the line so a
          palette rotation runs a warm wave through it.

Outputs (ASSETDIR):
  fgt_title_fx.bin       256 OBJ tiles (4bpp, 8 KB): one OBJ name table laid
                         out as a 16-tile-wide grid (a 16x16 sprite at N uses
                         N, N+1, N+16, N+17)
  fgt_title_fx_pal.bin   48 words: OBJ palettes 0 (shine), 1 (stars), 2 (glow)
  fgt_title_band.bin     the OBJ window's words for every line of the logo at
                         every band position (indirect HDMA reads it: a
                         frame of the sweep costs one pointer)
  fgt_title_fx.inc       the shine sprites' positions and tiles, the bands'
                         lines and timing, the glint spots, the glow's sprites

  python3 tools/fgt/title_fx.py --out build/assets/fgt [--preview DIR]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "art" / "fgt" / "ui"))
import ui_convert as U  # noqa: E402
import logo  # noqa: E402
import title_night as TN  # noqa: E402  (the sun's and the moon's colours share the glints' palette)

LOGO_TOP = 7                    # compose.py draws the logo at top=7
# --- the shine -----------------------------------------------------------------
GRID_X, GRID_Y = 2, 6           # the sprites' 16-px grid origin (fewest sprites:
                                # 48 cover every letter pixel)
SHINE_SPRITES = 48
# a letter colour -> its shine (5-bit RGB): each moves up its own ramp
SHINE_RAMP = {
    (31, 31, 31): (31, 31, 31),     # white stays white
    (24, 26, 29): (31, 31, 31),     # pale -> white
    (12, 17, 27): (28, 30, 31),     # mid blue -> ice
    (3, 5, 14): (19, 24, 31),       # navy -> pale blue
    (30, 25, 9): (31, 31, 27),      # gold -> cream
    (29, 16, 3): (31, 30, 18),      # orange -> pale gold
    (26, 5, 4): (31, 23, 12),       # red -> light orange
    (15, 3, 3): (30, 14, 9),        # dark red -> red-orange
}
# --- the bands (the OBJ window, per line, by indirect HDMA out of ROM) --------
BAND_SLOPE = 2                  # lines per pixel the bands lean ("/")
BAND_W1 = 12                    # the wide band, px
BAND_GAP = 4
BAND_W2 = 4                     # ...and the thin one after it
SWEEP_FROM = -24                # the top line's band position on the first frame
SWEEP_STEP = 3                  # px a frame
SWEEP_FRAMES = 105              # frames the bands take to cross
WIN_EMPTY = 0x00FF              # a window word: left 255, right 0 -> no area
WIN_FULL = 0xFF00               # left 0, right 255 -> the whole line
# --- the glints ----------------------------------------------------------------
# (centre x, centre y) on the picture: the two headlights, read off the
# converted picture (the brightest clusters there), and a highlight on the
# rear wheel's rim and one on the paint of the rear wing
GLINT_SPOTS = [(54, 120), (104, 120), (142, 126), (206, 104)]
STAR_COLOURS = [(31, 31, 31), (31, 31, 26), (31, 28, 19), (28, 22, 15), (22, 16, 13)]
# --- the glow ------------------------------------------------------------------
PROMPT_ROW, PROMPT_COL = 21, 10     # scenes/title.asm TITLE_PROMPT
PROMPT = "PRESS START"
GLOW_X, GLOW_Y = 76, 164            # the six 16x16 sprites' top-left
GLOW_SPRITES = 6
GLOW_BAND = 4                       # px of the line per colour band
GLOW_COLOURS = [(31, 22, 6), (30, 14, 4), (24, 7, 5), (16, 4, 6),
                (24, 7, 5), (30, 14, 4), (31, 22, 6), (31, 28, 15)]
# --- the OBJ name table (16-tile-wide grid) ------------------------------------
T_STAR_L, T_STAR_M, T_STAR_S = 192, 196, 198
T_GLOW = [200, 202, 204, 206, 228, 230]


def w555(c) -> int:
    return c[0] | (c[1] << 5) | (c[2] << 10)


def picture():
    """The title as the PPU draws it: (224, 256, 3) 5-bit RGB."""
    a = ROOT / "build" / "assets" / "fgt"
    return picture_from(a)


def picture_from(adir: Path):
    rgb = U.decode_screen((adir / "fgt_ui_title_chr.bin").read_bytes(),
                          (adir / "fgt_ui_title_map.bin").read_bytes(),
                          (adir / "fgt_ui_title_pal.bin").read_bytes())
    return (rgb.astype(np.int32) >> 3)


def letter_mask(pic5) -> np.ndarray:
    """The logo's coloured pixels: what logo.draw touched, less its black."""
    canvas = np.zeros((224, 256, 3), dtype=np.uint8)
    touched = logo.draw(canvas, top=LOGO_TOP)
    known = np.zeros(touched.shape, dtype=bool)
    for c in SHINE_RAMP:
        known |= np.all(pic5 == np.array(c), axis=2)
    return touched & known


def shine_layer(pic5):
    """(index image 224x256 in 0..8, palette words) for the shine sprites."""
    mask = letter_mask(pic5)
    src = list(SHINE_RAMP)
    idx = np.zeros((224, 256), dtype=np.uint8)
    for i, c in enumerate(src):
        idx[mask & np.all(pic5 == np.array(c), axis=2)] = i + 1
    pal = [0] + [w555(SHINE_RAMP[c]) for c in src]
    return idx, pal + [0] * (16 - len(pal))


def shine_sprites(idx):
    """The 16x16 cells of the grid that hold any letter pixel, in row order."""
    out = []
    for by in range(-1, 15):
        for bx in range(-1, 17):
            y, x = by * 16 + GRID_Y, bx * 16 + GRID_X
            blk = idx[max(0, y):max(0, y + 16), max(0, x):max(0, x + 16)]
            if blk.any():
                out.append((x, y))
    return out


def star(size: int, arm: int) -> np.ndarray:
    """A four-point star: long horizontal and vertical rays, short diagonals,
    colour 1 at the centre fading to 5 at the rays' ends."""
    a = np.zeros((size, size), dtype=np.uint8)
    c = size // 2 - 1          # centre pixel (and the one right/below it)
    for d in range(arm + 1):
        k = 1 + min(4, (d * 5) // (arm + 1))
        for (y, x) in ((c, c - d), (c, c + 1 + d), (c - d, c), (c + 1 + d, c)):
            if 0 <= y < size and 0 <= x < size and (a[y, x] == 0 or a[y, x] > k):
                a[y, x] = k
        for (y, x) in ((c + 1, c - d), (c + 1, c + 1 + d), (c - d, c + 1), (c + 1 + d, c + 1)):
            if d < arm // 2 and 0 <= y < size and 0 <= x < size and (a[y, x] == 0 or a[y, x] > k):
                a[y, x] = k
    for d in range(1, max(2, arm // 3) + 1):
        k = min(5, 2 + d)
        for (y, x) in ((c - d, c - d), (c - d, c + 1 + d), (c + 1 + d, c - d), (c + 1 + d, c + 1 + d)):
            if 0 <= y < size and 0 <= x < size and a[y, x] == 0:
                a[y, x] = k
    return a


def font_glyph(font: bytes, ch: str) -> np.ndarray:
    t = U.decode_tiles(font[(ord(ch) - 32) * 16:(ord(ch) - 31) * 16], 2)[0]
    return t != 0


def glow_layer(font: bytes) -> np.ndarray:
    """(16, 96) indices 0..8: the prompt's two-pixel ring in colour bands."""
    h, w = 16, 16 * GLOW_SPRITES
    glyph = np.zeros((h, w), dtype=bool)
    ox = PROMPT_COL * 8 - GLOW_X
    oy = PROMPT_ROW * 8 - GLOW_Y
    for i, ch in enumerate(PROMPT):
        glyph[oy:oy + 8, ox + i * 8:ox + i * 8 + 8] = font_glyph(font, ch)
    ring = glyph.copy()
    for _ in range(2):
        g = ring.copy()
        g[1:, :] |= ring[:-1, :]
        g[:-1, :] |= ring[1:, :]
        g[:, 1:] |= ring[:, :-1]
        g[:, :-1] |= ring[:, 1:]
        ring = g
    ring &= ~glyph
    out = np.zeros((h, w), dtype=np.uint8)
    xs = np.arange(w)[None, :].repeat(h, 0)
    out[ring] = (1 + ((xs[ring] + GLOW_X) // GLOW_BAND) % 8).astype(np.uint8)
    return out


def win_word(left: int, width: int) -> int:
    """one band on one line as its window word (left | right << 8), clamped to
    the screen; WIN_EMPTY when it is wholly off it."""
    right = left + width - 1
    if right < 0 or left > 255:
        return WIN_EMPTY
    return max(left, 0) | (min(right, 255) << 8)


MOON_LINES = ((31, 24), (35, 30), (47, 37))     # (first line, right edge): see band_rows


def band_rows(lines: int):
    """The band blob, read by two indirect HDMA channels, one a window.

    First five words: outside the logo's lines window 1 is the whole line and
    window 2 none (nothing hidden); then window 2 as a box over the moon
    (title_night.py), for the lines from each of MOON_LINES' three on: while
    the moon is up a sweep has its wide band only below line 31, and the box
    keeps the moon on screen beside it. The boxes clear every lit letter.
    Then window 1's runs, then window 2's: for each band position q from QMAX
    down to QMIN, the band's word twice (two lines). The top line pair at
    position p reads the run starting at record QMAX - p: its pair j gets
    q = p - j, a pixel left every two lines."""
    qmax = SWEEP_FROM + (SWEEP_FRAMES - 1) * SWEEP_STEP
    qmin = SWEEP_FROM - (lines // BAND_SLOPE - 1)
    out = bytearray()
    for w in [WIN_FULL, WIN_EMPTY] + [r << 8 for _y, r in MOON_LINES]:
        out += w.to_bytes(2, "little")
    for left, width in ((0, BAND_W1), (BAND_W1 + BAND_GAP, BAND_W2)):
        for q in range(qmax, qmin - 1, -1):
            out += win_word(q + left, width).to_bytes(2, "little") * 2
    return bytes(out), qmax, qmin


def place(sheet: np.ndarray, tile: int, block: np.ndarray):
    """write a block (h, w multiples of 8) into the 16-wide tile grid at tile."""
    ty, tx = divmod(tile, 16)
    sheet[ty * 8:ty * 8 + block.shape[0], tx * 8:tx * 8 + block.shape[1]] = block


def build(adir: Path):
    pic5 = picture_from(adir)
    idx, shine_pal = shine_layer(pic5)
    spr = shine_sprites(idx)
    assert len(spr) == SHINE_SPRITES, f"the shine needs {len(spr)} sprites, not {SHINE_SPRITES}"
    sheet = np.zeros((128, 128), dtype=np.uint8)        # 16 x 16 tiles
    rows = []
    for i, (x, y) in enumerate(spr):
        blk = np.zeros((16, 16), dtype=np.uint8)
        ys, xs = max(0, -y), max(0, -x)
        blk[ys:, xs:] = idx[y + ys:y + 16, x + xs:x + 16]
        tile = (i // 8) * 32 + (i % 8) * 2
        place(sheet, tile, blk)
        rows.append((x, y, tile))
    place(sheet, T_STAR_L, star(32, 14))
    place(sheet, T_STAR_M, star(16, 6))
    place(sheet, T_STAR_S, star(16, 3))
    glow = glow_layer((adir / "fgt_font.bin").read_bytes())
    for i, t in enumerate(T_GLOW):
        place(sheet, t, glow[:, i * 16:i * 16 + 16])
    tiles = U.cut_tiles(sheet)
    chr_bin = U.encode_tiles(tiles, 4)
    assert len(chr_bin) == 8192
    star_pal = ([0] + [w555(c) for c in STAR_COLOURS] + [0] * 4 + [int(TN.w555(c)) for c in TN.SUN]
                + [int(w) for w in TN.moon_first()] + [0] * 2)
    glow_pal = [0] + [w555(c) for c in GLOW_COLOURS] + [0] * 7
    pal = np.array(shine_pal + star_pal + glow_pal, dtype="<u2")
    assert len(pal) == 48
    ys = [y for _x, y, _t in rows]
    lines = max(ys) + 16 - min(ys)
    band, qmax, qmin = band_rows(lines)
    assert SWEEP_FROM + BAND_W1 + BAND_GAP + BAND_W2 <= 0, "the sweep starts on screen"
    assert qmax - (lines // BAND_SLOPE - 1) > 255, "the sweep ends on screen"
    meta = dict(rows=rows, top=min(ys), lines=lines, idx=idx, glow=glow,
                sheet=sheet, pal=pal, band=band, qmax=qmax, qmin=qmin)
    return chr_bin, pal.tobytes(), meta


def inc_text(meta) -> str:
    L = ["; SUPERFORGE GT — the title's sprite effects (tools/fgt/title_fx.py)",
         "; GENERATED — do not edit.", "",
         f"FGTI_SHINE_N = {SHINE_SPRITES}           ; 16x16 shine sprites",
         f"FGTI_BAND_TOP = {meta['top']}          ; the first line the bands cover",
         f"FGTI_BAND_LINES = {meta['lines']}       ; ...and how many",
         f"FGTI_BAND_SLOPE = {BAND_SLOPE}        ; lines per pixel the bands lean",
         f"FGTI_BAND_W1 = {BAND_W1}", f"FGTI_BAND_GAP = {BAND_GAP}", f"FGTI_BAND_W2 = {BAND_W2}",
         f"FGTI_FROM = {SWEEP_FROM}            ; the top line's band position, first frame",
         f"FGTI_STEP = {SWEEP_STEP}             ; px a frame", f"FGTI_SWEEP = {SWEEP_FRAMES}           ; frames the bands take to cross",
         f"FGTI_QMAX = {meta['qmax']}           ; fgt_title_band.bin: record 0 is position QMAX",
         f"FGTI_BAND_BYTES = {len(meta['band'])}",
         f"FGTI_BAND_POS = {meta['qmax'] - meta['qmin'] + 1}         ; band positions a window's runs hold",
         *[f"FGTI_MOON_L{i} = {b - a}" for i, (a, b) in enumerate(zip([meta['top']] + [y for y, _r in MOON_LINES],
                                                                        [y for y, _r in MOON_LINES] + [meta['top'] + meta['lines']]))],
         f"FGTI_STAR_L = {T_STAR_L}            ; 32x32", f"FGTI_STAR_M = {T_STAR_M}            ; 16x16",
         f"FGTI_STAR_S = {T_STAR_S}            ; 16x16",
         f"FGTI_GLINTS = {len(GLINT_SPOTS)}",
         f"FGTI_GLOW_N = {GLOW_SPRITES}", f"FGTI_GLOW_X = {GLOW_X}", f"FGTI_GLOW_Y = {GLOW_Y}",
         f"FGTI_GLOW_COLOURS = {len(GLOW_COLOURS)}", "",
         "; .macro so the table is emitted at ONE site (scenes/title.asm)",
         ".macro FGTI_TABLES",
         "; the shine sprites: x, y (the picture's), tile",
         "fgti_shine_tab:"]
    for x, y, t in meta["rows"]:
        L.append(f"    .word {x & 0xFFFF}, {y}, {t}")
    L.append("; the glints: the first OAM word (x | y << 8) of the 16x16 frames and")
    L.append("; of the 32x32, centred on each spot")
    L.append("fgti_glint_pos:")
    for x, y in GLINT_SPOTS:
        L.append(f"    .word {(x - 7) | ((y - 7) << 8)}, {(x - 15) | ((y - 15) << 8)}   ; ({x}, {y})")
    L.append("; the glow's tiles")
    L.append("fgti_glow_tiles:")
    L.append("    .word " + ", ".join(str(t) for t in T_GLOW))
    L.append(".endmacro")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "assets" / "fgt")
    ap.add_argument("--preview", type=Path)
    a = ap.parse_args()
    chr_bin, pal_bin, meta = build(a.out)
    (a.out / "fgt_title_fx.bin").write_bytes(chr_bin)
    (a.out / "fgt_title_fx_pal.bin").write_bytes(pal_bin)
    (a.out / "fgt_title_fx.inc").write_text(inc_text(meta))
    (a.out / "fgt_title_band.bin").write_bytes(meta["band"])
    if a.preview:
        preview(a.out, meta, a.preview)
    print(f"title_fx: {SHINE_SPRITES} shine sprites over lines {meta['top']}.."
          f"{meta['top'] + meta['lines'] - 1}, {len(GLINT_SPOTS)} glints, the glow")
    return 0


def preview(adir: Path, meta, outdir: Path):
    """the picture with the shine across it at a few positions, the glints and
    the glow, at 3x — for looking at, not for the build."""
    from PIL import Image
    outdir.mkdir(parents=True, exist_ok=True)
    pic = U.decode_screen((adir / "fgt_ui_title_chr.bin").read_bytes(),
                          (adir / "fgt_ui_title_map.bin").read_bytes(),
                          (adir / "fgt_ui_title_pal.bin").read_bytes())
    pal = U.bgr555_to_rgb(meta["pal"])
    for pos in (60, 130, 200):
        img = pic.copy()
        for y in range(224):
            for x in range(256):
                k = meta["idx"][y, x]
                if not k or not (meta["top"] <= y < meta["top"] + meta["lines"]):
                    continue
                p = pos - (y - meta["top"]) // BAND_SLOPE
                if p <= x < p + BAND_W1 or p + BAND_W1 + BAND_GAP <= x < p + BAND_W1 + BAND_GAP + BAND_W2:
                    img[y, x] = pal[k]
        g = meta["glow"]
        for y in range(16):
            for x in range(96):
                if g[y, x]:
                    img[GLOW_Y + y, GLOW_X + x] = pal[32 + g[y, x]]
        st = star(32, 14)
        for cx, cy in GLINT_SPOTS[:2]:
            for y in range(32):
                for x in range(32):
                    if st[y, x]:
                        img[cy - 15 + y, cx - 15 + x] = pal[16 + st[y, x]]
        Image.fromarray(img).resize((768, 672), Image.NEAREST).save(outdir / f"title_fx_{pos}.png")


if __name__ == "__main__":
    sys.exit(main())
