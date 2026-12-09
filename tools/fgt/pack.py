#!/usr/bin/env python3
"""pack.py — SUPERFORGE GT: per-track files -> the fixed-stride ROM blobs.

The art pipeline emits one file set per track (docs/fgt/art_bible.md); the
engine indexes tracks by arithmetic on a runtime track number, so the build
concatenates them here at fixed strides (engine/features/fgt_tracks/
feature.toml carries the layout). Also emits fgt_tracks.inc: the per-track
equates as ca65 tables' sources.

Usage: pack.py ASSETDIR INCDIR
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np

N_TRACKS = 12             # (revisits) layouts: six circuits' first visits, then
                          # their revisits (art/fgt/tracks/track_defs.py)
N_CIRCUITS = 11           # (new tracks) the circuits: one sky and one name each
                          # (layout t is circuit t for 0..10; layout 11 is
                          # circuit 5 reversed: FGT_TRACK<t>_CIRCUIT)
SKY_CHR_FIRST = 8         # themes in fgt_sky_chr (two windows); the rest are
                          # in fgt_sky_chr2 (a third window, four slots)
N_BASE_WORLDS = 6         # layouts in the fgt_world claim; 6..11 a claim each
PATH_SLOT = 320 * 8
# (new tracks) the per-layout parameter block (tracks_convert.py layout_params;
# main.asm fgt_lparam_tab): its circuit, waypoint reach, flags, physics
# profile, the plain tile under its cones and how many cones it has
LPARAMS = ("CIRCUIT", "REACH", "LFLAGS", "PHYS", "PLAIN", "CONES", "MMUL", "MOX", "MOY", "SHIM")
STRIDES = {"map": 0x40000, "tiles": 16384, "pal": 160, "flags": 256}
OUT = {"map": "fgt_world.bin", "tiles": "fgt_tiles.bin",
       "pal": "fgt_floor_pals.bin", "flags": "fgt_surfaces.bin"}


SKY_CHR_SLOT = 8192        # 256 tiles x 32 B; the art budget is 224
SKY_MAP_SLOT = 1536        # 64 x 12 words, stored as two 32 x 12 halves
SKY_GRAD_PLANE = 224       # one COLDATA byte per scanline, per plane


def pack_skies(src: Path) -> list[str]:
    """Per-theme sky files -> fixed-stride blobs.

      fgt_sky_chr.bin    theme t < 8 at t * 8192 (zero padded)
      fgt_sky_chr2.bin   (new tracks) theme t >= 8 at (t - 8) * 8192: the third
                         CHR window (engine/features/fgt_tracks/feature.toml)
      fgt_sky_map.bin    theme t at t * 1536: the LEFT 32 columns of all 12
                         rows, then the RIGHT 32 — a 64-wide BG map is two
                         32-wide screens side by side in VRAM, so each half
                         uploads as one run
      fgt_sky_pal.bin    theme t at t * 64
      fgt_sky_grad.bin   theme t at t * 896: the red plane as 224 PAIRS
                         (CGADSUB, red) — one HDMA unit a line of the mode-1
                         channel that writes $2131 then $2132 (the seam haze:
                         sky_convert.add_haze) — then the green and the blue
                         planes, 224 B each; every COLDATA byte already
                         carries its plane-select bit
      fgt_sky_bd.bin     theme t at t * 2: the backdrop colour
    """
    chr_, map_, pal, grad, bd = (bytearray() for _ in range(5))
    for t in range(N_CIRCUITS):
        c = (src / f"fgt_sky{t}_chr.bin").read_bytes()
        if len(c) > 224 * 32 or len(c) % 32:
            sys.exit(f"pack: fgt_sky{t}_chr.bin is {len(c)} B — over the "
                     f"224-tile budget or not whole tiles")
        chr_ += c + bytes(SKY_CHR_SLOT - len(c))
        m = (src / f"fgt_sky{t}_map.bin").read_bytes()
        if len(m) != SKY_MAP_SLOT:
            sys.exit(f"pack: fgt_sky{t}_map.bin is {len(m)} B, expected {SKY_MAP_SLOT}")
        rows = [m[r * 128:(r + 1) * 128] for r in range(12)]
        map_ += b"".join(r[:64] for r in rows) + b"".join(r[64:] for r in rows)
        p = (src / f"fgt_sky{t}_pal.bin").read_bytes()
        if len(p) != 64:
            sys.exit(f"pack: fgt_sky{t}_pal.bin is {len(p)} B, expected 64")
        pal += p
        g = (src / f"fgt_sky{t}_grad.bin").read_bytes()
        if len(g) != 224 * 3 or max(g) > 31:
            sys.exit(f"pack: fgt_sky{t}_grad.bin is not 224 x 3 bytes of 0..31")
        mth = (src / f"fgt_sky{t}_math.bin").read_bytes()
        if len(mth) != 224 or any(v & 0xC0 for v in mth):
            sys.exit(f"pack: fgt_sky{t}_math.bin is not 224 CGADSUB bytes of add (no "
                     f"subtract, no halve: the fog and the sky are both an add)")
        for y in range(224):
            grad += bytes((mth[y], 0x20 | g[y * 3]))
        for plane, bit in ((1, 0x40), (2, 0x80)):
            grad += bytes(bit | g[y * 3 + plane] for y in range(224))
        b = (src / f"fgt_sky{t}_backdrop.bin").read_bytes()
        if len(b) != 2:
            sys.exit(f"pack: fgt_sky{t}_backdrop.bin is not one colour word")
        bd += b
    n1 = SKY_CHR_FIRST * SKY_CHR_SLOT                # two whole windows ...
    chr2 = chr_[n1:]
    chr2 += bytes(4 * SKY_CHR_SLOT - len(chr2))      # ... and a third
    (src / "fgt_sky_chr.bin").write_bytes(chr_[:n1] + bytes(n1 - len(chr_[:n1])))
    (src / "fgt_sky_chr2.bin").write_bytes(chr2)
    (src / "fgt_sky_map.bin").write_bytes(map_)
    (src / "fgt_sky_pal.bin").write_bytes(pal)
    (src / "fgt_sky_grad.bin").write_bytes(grad)
    (src / "fgt_sky_bd.bin").write_bytes(bd)
    return [f"FGT_SKY_CHR_SLOT = {SKY_CHR_SLOT}", f"FGT_SKY_CHR_FIRST = {SKY_CHR_FIRST}",
            f"FGT_SKY_MAP_SLOT = {SKY_MAP_SLOT}",
            f"FGT_SKY_GRAD_PLANE = {SKY_GRAD_PLANE}",
            f"FGT_SKY_GRAD_SLOT = {SKY_GRAD_PLANE * 4}"]


N_MODELS = 8
N_TIERS = 7
N_ANGLES = 33
CAR_CHUNKS = 45            # the fgt_cars claim: 45 windows (1.47 MB)
# The SPARRA RS's second frame set (its driver in the car's right seat; the
# model's own rows hold him in its left) is ROW 8 of the frame directory and
# of the showroom blob: one row past the eight models (docs/fgt/design.md
# §2.2, "The SPARRA RS's driver"). The engine reads that row instead of
# model 1's when the frame it draws needs the driver in the right seat.
SEAT_MODEL = 1
SEAT_ROW = N_MODELS
N_ROWS = N_MODELS + 1


def row_stem(r: int) -> str:
    """The converter's file stem of frame row r: model r, or the SPARRA RS's set R."""
    return f"{SEAT_MODEL}r" if r == SEAT_ROW else f"{r}"
TIER_TILES = [48, 48, 24, 16, 8, 4, 4]      # (box_w / 8) * (box_h / 8)


def pack_cars(src: Path) -> list[str]:
    """Per-model, per-tier frame files -> one bank-tiled blob + a directory.

      fgt_cars.bin     frames laid end to end; a frame never straddles a
                       32 KB window (the VBlank DMA's source cannot cross a
                       bank), so a window is closed early when the next frame
                       would not fit. Zero padded to the whole claim.
      fgt_car_dir.bin  for row m (a model, or SEAT_ROW: the SPARRA RS's set
                       R), tier t, angle a (0..32), 4 B at
                       ((m * 7 + t) * 33 + a) * 4: the frame's offset inside
                       its window (u16), the window index (u8), 0.

    A model the art pipeline has not delivered ALIASES the first model that
    exists: its directory rows point at that model's frames, so every car
    draws and the blob only grows when real art lands. A missing set R
    aliases the SPARRA RS's own row.
    """
    have = [m for m in range(N_ROWS) if (src / f"fgt_car{row_stem(m)}_t0.bin").exists()]
    if have and have[0] == SEAT_ROW:
        have = []
    if not have:
        sys.exit("pack: no car model present (run placeholder_cars.py 0)")
    blob = bytearray()
    where = {}
    for m in have:
        for t in range(N_TIERS):
            size = TIER_TILES[t] * 32
            data = (src / f"fgt_car{row_stem(m)}_t{t}.bin").read_bytes()
            if len(data) != size * N_ANGLES:
                sys.exit(f"pack: fgt_car{row_stem(m)}_t{t}.bin is {len(data)} B, "
                         f"expected {size * N_ANGLES}")
            for a in range(N_ANGLES):
                if (len(blob) % 32768) + size > 32768:
                    blob += bytes(32768 - len(blob) % 32768)
                where[(m, t, a)] = len(blob)
                blob += data[a * size:(a + 1) * size]
    if len(blob) > CAR_CHUNKS * 32768:
        sys.exit(f"pack: car frames need {len(blob)} B, over the "
                 f"{CAR_CHUNKS}-window fgt_cars claim")
    used = len(blob)
    blob += bytes(CAR_CHUNKS * 32768 - len(blob))
    (src / "fgt_cars.bin").write_bytes(blob)
    d = bytearray()
    for m in range(N_ROWS):
        if m in have:
            mm = m
        elif m == SEAT_ROW and SEAT_MODEL in have:
            mm = SEAT_MODEL
        else:
            mm = have[0]
        for t in range(N_TIERS):
            for a in range(N_ANGLES):
                off = where[(mm, t, a)]
                d += (off % 32768).to_bytes(2, "little") + bytes([off // 32768, 0])
    (src / "fgt_car_dir.bin").write_bytes(d)
    meta = (src / "fgt_car_meta.inc").read_text()
    out = [f"FGT_N_MODELS = {N_MODELS}", f"FGT_CAR_ANGLES = {N_ANGLES}",
           f"FGT_CAR_CHUNKS = {CAR_CHUNKS}", f"FGT_CAR_SEAT_MODEL = {SEAT_MODEL}",
           f"FGT_CAR_SEAT_ROW = {SEAT_ROW}", f"FGT_CAR_ROWS = {N_ROWS}"]
    m_ = re.search(r"^FGT_CAR_SEAT_MODEL\s*=\s*(\d+)", meta, re.M)
    if not m_ or int(m_.group(1)) != SEAT_MODEL:
        sys.exit(f"pack: fgt_car_meta.inc's FGT_CAR_SEAT_MODEL is not {SEAT_MODEL}")
    for t in range(N_TIERS):
        for f in ("ANCHOR_X", "ANCHOR_Y"):
            m_ = re.search(rf"^FGT_CAR_T{t}_{f}\s*=\s*(\d+)", meta, re.M)
            if not m_:
                sys.exit(f"pack: fgt_car_meta.inc lacks FGT_CAR_T{t}_{f}")
            out.append(f"FGT_CAR_T{t}_{f} = {m_.group(1)}")
    print(f"cars: models {have} present, {used} B of frames")
    return out


# --- the race's OBJ tiles that are not cars ----------------------------------
# The car slots take name-table rows 0..11 of the first OBJ table and rows
# 0..5 of the second (engine/features/fgt_cars). What is left:
#   first table, rows 12..15   a DYNAMIC strip the HUD patches in VBlank: two
#                              start-light cells, the banner, the position
#                              badge, a corner arrow
#   second table, rows 6..15   FIXED tiles, uploaded once at scene enter:
#                              digits, minimap dots, effects, the rev bar
ROBJ_DYN_TILE = 12 * 16
ROBJ_FIX_TILE = 256 + 6 * 16
ROBJ = {
    "LIGHTS_A": ROBJ_DYN_TILE + 0,          # 4 x 4
    "LIGHTS_B": ROBJ_DYN_TILE + 4,          # 4 x 4 (the banner reuses it)
    "BANNER": ROBJ_DYN_TILE + 4,            # 12 x 2
    "ARROW": ROBJ_DYN_TILE + 2 * 16 + 8,    # 2 x 2
    "BADGE": ROBJ_DYN_TILE + 2 * 16 + 12,   # 4 x 2
    "DIGITS": ROBJ_FIX_TILE,                # 0..7 here, 8 and 9 two rows down
    "DIGITS_89": ROBJ_FIX_TILE + 2 * 16,
    "DOT_PLAYER": ROBJ_FIX_TILE + 2 * 16 + 4,
    "DOT_RIVAL": ROBJ_FIX_TILE + 2 * 16 + 6,
    "SPLASH": ROBJ_FIX_TILE + 2 * 16 + 8,   # (playtest 1) the water splash: four
                                            # 16x16 frames in the cells beside
                                            # digits 8/9 and the dots, blank before
    "FX": ROBJ_FIX_TILE + 4 * 16,           # the 64-tile effects sheet
    "HUD14": ROBJ_FIX_TILE + 8 * 16,        # the HUD sheet's rows 14 and 15
}


def sheet_tiles(data: bytes, first: int, w: int, h: int) -> list[bytes]:
    """Rows of a 16-tile-wide 4bpp sheet: h rows of w tiles from tile `first`."""
    return [data[(first + r * 16) * 32:(first + r * 16 + w) * 32] for r in range(h)]


SHOW_CHUNKS = 10           # the fgt_show claim: 297 frames (9 rows), 32 a window
SHOW_TOP = 16              # picture rows of the 64 x 48 art box that are empty
SHOW_ROWS = 4              # tile rows kept: a 64 x 32 frame, two 32 x 32 sprites


def pack_show(src: Path) -> list[str]:
    """The showroom turntable set -> one bank-tiled blob.

    show_convert.py writes each model's 33 frames as 8 x 6 tiles (the art's
    64 x 48 box). Every car stands in the lower 32 rows of that box, so the
    two empty tile rows on top are dropped here — and it is CHECKED that they
    are empty, frame by frame: nothing is cut off a car to make it fit.

      fgt_show.bin   frame (row * 33 + angle) at byte (frame * 1024), row a
                     model or SEAT_ROW (the SPARRA RS's set R): 8 x 4
                     tiles, row-major. 32 frames fill a 32 KB window exactly,
                     so no frame straddles one and no directory is needed:
                     window = frame >> 5, offset = (frame & 31) << 10.
    """
    meta = (src / "fgt_show_meta.inc").read_text()

    def eq(name):
        m_ = re.search(rf"^{name}\s*=\s*(\d+)", meta, re.M)
        if not m_:
            sys.exit(f"pack: fgt_show_meta.inc lacks {name}")
        return int(m_.group(1))
    if (eq("FGT_SHOW_MODELS"), eq("FGT_SHOW_ANGLES"), eq("FGT_SHOW_BOX_W"),
            eq("FGT_SHOW_BOX_H")) != (N_MODELS, N_ANGLES, 64, 48):
        sys.exit("pack: the showroom set is not 8 models x 33 angles of 64 x 48")
    full, cut, keep = 48 * 32, (SHOW_TOP // 8) * 8 * 32, SHOW_ROWS * 8 * 32
    blob = bytearray()
    for m in range(N_ROWS):
        data = (src / f"fgt_show{row_stem(m)}.bin").read_bytes()
        if len(data) != full * N_ANGLES:
            sys.exit(f"pack: fgt_show{row_stem(m)}.bin is {len(data)} B, expected {full * N_ANGLES}")
        for a in range(N_ANGLES):
            fr = data[a * full:(a + 1) * full]
            if any(fr[:cut]):
                sys.exit(f"pack: showroom model {m} angle {a} has a pixel in its "
                         f"top {SHOW_TOP} rows — the 64 x 32 frame would cut it off")
            blob += fr[cut:cut + keep]
    if len(blob) > SHOW_CHUNKS * 32768:
        sys.exit(f"pack: showroom frames need {len(blob)} B, over the claim")
    blob += bytes(SHOW_CHUNKS * 32768 - len(blob))
    (src / "fgt_show.bin").write_bytes(blob)
    return [f"FGT_SHOW_CHUNKS = {SHOW_CHUNKS}", f"FGT_SHOW_ROWS = {SHOW_ROWS}",
            f"FGT_SHOW_TOP = {SHOW_TOP}",
            f"FGT_SHOW_ANCHOR_X = {eq('FGT_SHOW_ANCHOR_X')}",
            f"FGT_SHOW_ANCHOR_Y = {eq('FGT_SHOW_ANCHOR_Y')}",
            f"FGT_SHOW_SCREEN_X = {eq('FGT_SHOW_SCREEN_X')}",
            f"FGT_SHOW_SCREEN_Y = {eq('FGT_SHOW_SCREEN_Y')}"]


def pack_race_obj(src: Path) -> list[str]:
    """fgt_race_obj.bin: the dynamic strip's first image (2048 B: lights off
    in cell A, both reds lit in cell B, the rest blank) followed by the fixed
    tiles (5120 B). Each part is one upload at scene enter."""
    hud = (src / "fgt_hud_obj.bin").read_bytes()
    dig = (src / "fgt_digits.bin").read_bytes()
    fx = (src / "fgt_fx.bin").read_bytes()
    spl = (src / "fgt_splash.bin").read_bytes()
    # (new tracks: the HUD sheet has a ninth cell row, the OFF COURSE banner)
    if len(hud) != 288 * 32 or len(dig) != 96 * 32 or len(fx) != 64 * 32 or len(spl) != 32 * 32:
        sys.exit("pack: the HUD, digit, effect or splash sheet is not its stated size")
    hinc = (src / "fgt_hud_obj.inc").read_text()

    def tile(name):
        m = re.search(rf"^FGT_HUD_{name}\s*=\s*(\d+)", hinc, re.M)
        if not m:
            sys.exit(f"pack: fgt_hud_obj.inc lacks FGT_HUD_{name}")
        return int(m.group(1))

    blank = bytes(32)
    dyn = bytearray()
    off = sheet_tiles(hud, tile("LIGHTS_OFF"), 4, 4)
    red = sheet_tiles(hud, tile("LIGHTS_RED2"), 4, 4)
    for r in range(4):
        dyn += off[r] + red[r] + blank * 8
    fix = bytearray()
    fix += dig[0:32 * 32]                                   # digits 0..7
    dots = sheet_tiles(hud, tile("DOT_PLAYER"), 4, 2)       # both dots
    d89 = sheet_tiles(dig, 32, 4, 2)                        # digits 8 and 9
    spr = sheet_tiles(spl, 0, 8, 2)                         # (playtest 1) the splash's
    for r in range(2):                                      # four frames, where eight
        fix += d89[r] + dots[r] + spr[r]                    # blank tiles a row were
    fix += fx
    fix += hud[224 * 32:256 * 32]
    assert len(dyn) == 2048 and len(fix) == 5120
    (src / "fgt_race_obj.bin").write_bytes(bytes(dyn + fix))
    out = [f"FGT_ROBJ_DYN_TILE = {ROBJ_DYN_TILE}", f"FGT_ROBJ_DYN_BYTES = {len(dyn)}",
           f"FGT_ROBJ_FIX_TILE = {ROBJ_FIX_TILE}", f"FGT_ROBJ_FIX_BYTES = {len(fix)}"]
    out += [f"FGT_ROBJ_{k} = {v}" for k, v in ROBJ.items()]
    return out


MINI_TILES = 32            # the text CHR's spare cells (fgt_text_bg)
MINI_SLOT = MINI_TILES * 16 + 64


MINI_SRC = 64              # the converter's minimap: 64 x 64 px (world >> 6)
MINI_PX = 48               # the HUD's: 48 x 48 px (world x 3 >> 8; camera d's
MINI_CELLS = MINI_PX // 8  # sky band leaves 48 lines under the HUD strip)


def mini_shrink(d: bytes) -> np.ndarray:
    """The converter's 64 x 64 2bpp minimap (64 tiles, row-major) -> the
    HUD's 48 x 48 line mask: a source pixel on the line (road or the start
    tick) lights the HUD pixel its centre texel lands on, ((64 p + 32) * 3)
    >> 8, the pixel a car's dot takes there (fgth_dot: texel * 3 >> 8). A
    line 8-connected at 64 px stays 8-connected at 48 (a step of one source
    pixel moves at most one HUD pixel)."""
    src = np.zeros((MINI_SRC, MINI_SRC), dtype=bool)
    for i in range(64):
        ty, tx = divmod(i, 8)
        for r in range(8):
            p0, p1 = d[i * 16 + 2 * r], d[i * 16 + 2 * r + 1]
            line = (p0 ^ p1) & 0xFF                     # road (1) or start (2)
            for b in range(8):
                if line & (0x80 >> b):
                    src[ty * 8 + r, tx * 8 + b] = True
    out = np.zeros((MINI_PX, MINI_PX), dtype=bool)
    ys, xs = np.nonzero(src)
    out[(ys * 192 + 96) >> 8, (xs * 192 + 96) >> 8] = True   # (64 p + 32) * 3 >> 8
    return out


def pack_minis(src: Path) -> list[str]:
    """fgt_minis.bin: per track, MINI_SLOT bytes — 32 2bpp tiles, then a
    MINI_CELLS x MINI_CELLS map of cells (0 = blank, n = tile n - 1 of the
    32), padded to 64 bytes.

    The art is a 64x64 picture in 64 tiles (tracks_convert); the HUD shows it
    at 48 x 48 (mini_shrink: camera d's sky band has 48 lines below the HUD
    strip). A circuit's line crosses about half of the 36 cells, and the text
    layer has 32 spare tiles, so only the distinct non-blank tiles are kept.
    Re-coloured for the text palette: the racing line in colour 3 (white),
    nothing else — the art's outline ring is dropped, because BG3 text tiles
    draw in FRONT of every sprite and the map must be thin enough for a car's
    dot to show around it."""
    blob = bytearray()
    for t in range(N_TRACKS):
        d = (src / f"fgt_track{t}_mini.bin").read_bytes()
        if len(d) != 1024:
            sys.exit(f"pack: fgt_track{t}_mini.bin is {len(d)} B, expected 1024")
        img = mini_shrink(d)
        tiles, cells = [], bytearray()
        for i in range(MINI_CELLS * MINI_CELLS):
            ty, tx = divmod(i, MINI_CELLS)
            out = bytearray()
            for r in range(8):
                line = 0
                for b in range(8):
                    if img[ty * 8 + r, tx * 8 + b]:
                        line |= 0x80 >> b
                out += bytes([line, line])
            out = bytes(out)
            if not any(out):
                cells.append(0)
                continue
            if out not in tiles:
                tiles.append(out)
            cells.append(tiles.index(out) + 1)
        if len(tiles) > MINI_TILES:
            sys.exit(f"pack: track {t}'s minimap needs {len(tiles)} tiles, "
                     f"over the {MINI_TILES} the text layer can spare")
        blob += b"".join(tiles) + bytes((MINI_TILES - len(tiles)) * 16) + cells
        blob += bytes(64 - len(cells))
    (src / "fgt_minis.bin").write_bytes(blob)
    return [f"FGT_MINI_SLOT = {MINI_SLOT}", f"FGT_MINI_TILES = {MINI_TILES}",
            f"FGT_MINI_CELLS = {MINI_CELLS}"]


def main() -> int:
    src = Path(sys.argv[1])
    inc = Path(sys.argv[2])
    for kind, stride in STRIDES.items():
        blob = bytearray()
        for t in range(N_TRACKS):
            data = (src / f"fgt_track{t}_{kind}.bin").read_bytes()
            if len(data) != stride:
                sys.exit(f"pack: fgt_track{t}_{kind}.bin is {len(data)} B, "
                         f"expected {stride}")
            if kind == "map" and t >= N_BASE_WORLDS:
                # (revisits) a revisit's world is its own claim, fgt_world<t>
                (src / f"fgt_world{t}.bin").write_bytes(data)
                continue
            blob += data
        (src / OUT[kind]).write_bytes(blob)
    paths = bytearray()
    lines = ["; GENERATED by tools/fgt/pack.py — per-track equates.",
             "FGT_TRACKS_FORMAT = 2", f"FGT_N_TRACKS = {N_TRACKS}",
             f"FGT_N_CIRCUITS = {N_CIRCUITS}", f"FGT_N_BASE_WORLDS = {N_BASE_WORLDS}",
             f"FGT_PATH_SLOT = {PATH_SLOT}"]
    for t in range(N_TRACKS):
        data = (src / f"fgt_track{t}_path.bin").read_bytes()
        if len(data) % 8 or len(data) > PATH_SLOT:
            sys.exit(f"pack: fgt_track{t}_path.bin is {len(data)} B — not "
                     f"8-byte records, or more than 320 of them")
        paths += data + bytes(PATH_SLOT - len(data))
        meta = (src / f"fgt_track{t}_meta.inc").read_text()
        want = [f"FGT_TRACK{t}_PATH_N", f"FGT_TRACK{t}_LAPS"] + \
               [f"FGT_TRACK{t}_GRID{g}_{f}" for g in range(6)
                for f in ("X", "Y", "HEADING")] + \
               [f"FGT_TRACK{t}_{f}" for f in LPARAMS]
        for name in want:
            m = re.search(rf"^{name}\s*=\s*(\d+)", meta, re.M)
            if not m:
                sys.exit(f"pack: fgt_track{t}_meta.inc lacks {name}")
            lines.append(f"{name} = {m.group(1)}")
        circ = int(re.search(rf"^FGT_TRACK{t}_CIRCUIT\s*=\s*(\d+)", meta, re.M).group(1))
        if circ >= N_CIRCUITS:
            sys.exit(f"pack: track {t} is circuit {circ}, past the {N_CIRCUITS} skies")
        if int(re.search(rf"^FGT_TRACK{t}_PATH_N\s*=\s*(\d+)", meta,
                         re.M).group(1)) * 8 != len(data):
            sys.exit(f"pack: track {t} PATH_N disagrees with its path file")
    (src / "fgt_paths.bin").write_bytes(paths)
    lines += pack_skies(src)
    lines += pack_cars(src)
    lines += pack_show(src)
    lines += pack_race_obj(src)
    lines += pack_minis(src)
    (inc / "fgt_tracks.inc").write_text("\n".join(lines) + "\n")
    print(f"packed {N_TRACKS} layouts of {N_CIRCUITS} circuits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
