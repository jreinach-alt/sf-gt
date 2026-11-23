#!/usr/bin/env python3
"""cars_convert.py — SUPERFORGE GT: car sprite strips -> SNES blobs.

Reads the checked-in vehicle art (indexed PNGs + JSON, see docs/fgt/art_bible.md
section 2) and writes what the engine includes. Needs numpy, Pillow and the
standard library only; the build never runs Blender.

    python3 tools/fgt/cars_convert.py                 # write build/assets/fgt/
    python3 tools/fgt/cars_convert.py --check         # verify what is there
    python3 tools/fgt/cars_convert.py --models 0,2    # a partial roster

INPUT (under --src, default art/fgt/cars)
    frames/car<m>_t<t>.png   33 frames side by side, each box_w x box_h, indexed,
                             palette = the 16-entry role layout (index 0 clear)
    show/car<m>_show.png     128 x 80 indexed, same roles
    frames/car1r_t<t>.png,   the SPARRA RS's (SEAT_MODEL's) second frame set:
    show/car1r_show.png      its driver in the car's right seat (car1_...: in
                             its left). Its end-on views are set L's mirrored
    frames/fx_<name>.png     4 frames of 16 x 16 side by side, indexed, in the
                             effects palette          (flame, smoke, dust, sparks)
    paints.json              default body ramp per model, 8 alternative ramps,
                             the shared colours 6..15
    fx_palette.json          the 16-colour effects palette
    anchors.json             the per-tier ground-anchor pixel

OUTPUT (under --out, default build/assets/fgt)
    fgt_car<m>_t<t>.bin   33 frames; each frame (box_w/8) * (box_h/8) 4bpp tiles
                          in row-major order (tile row 0 left to right, then
                          row 1, ...). 32 B a tile: 8 rows of (plane0, plane1),
                          then 8 rows of (plane2, plane3). Bit 7 is the left pixel.
    fgt_car<m>_show.bin   160 tiles (16 x 10), row-major
    fgt_car1r_t<t>.bin,   the same for the SPARRA RS's set R
    fgt_car1r_show.bin
    fgt_car_paints.bin    BGR555 little-endian words: for each of the 8 models
                          a 16-word palette (word 0 = 0, words 1..5 the model's
                          default ramp, words 6..15 the shared colours), then
                          8 alternative ramps of 5 words each   (168 words)
    fgt_fx.bin            4 effects x 4 frames x 4 tiles (2 x 2, row-major)
    fgt_fx_pal.bin        16 BGR555 words
    fgt_car_meta.inc      ca65 equates: box sizes, anchors, tile and byte counts

Deterministic: the output is a pure function of the input bytes. Every input
is validated — size, indexed mode, every pixel inside the 16-colour palette,
the palette itself against paints.json, no empty frame, the two end-on views
(a = 0, a = 32) mirror-symmetric (the SPARRA RS's: set R's the mirror of set
L's, its driver being in one seat), every colour a real SNES colour — and any
violation prints one clear line and exits non-zero.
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

REPO = Path(__file__).resolve().parents[2]
N_MODELS = 8
N_ANGLES = G.SPRITE_UNIQUE
N_ALT = 8
SHOW_W, SHOW_H = 128, 80
FX_NAMES = ["flame", "smoke", "dust", "sparks"]
FX_FRAMES, FX_SIZE = 4, 16
# The SPARRA RS (model 1) has two frame sets: its driver in the car's LEFT seat
# (car1_..., set L) and in its RIGHT (car1r_..., set R). The engine draws
# half the angles H-flipped, which carries the driver into the other seat, so
# it picks the set per draw: set L exactly when mph XOR flipped
# (docs/fgt/design.md §2.2, "The SPARRA RS's driver").
SEAT_MODEL = 1


def sets_of(m: int) -> list[str]:
    """The file stems of model m's frame sets: car<m>, and car1r for the SPARRA RS."""
    return [f"car{m}"] + ([f"car{m}r"] if m == SEAT_MODEL else [])


class Bad(Exception):
    """An input that breaks the contract."""


# ---------------------------------------------------------------------------
# encoding
# ---------------------------------------------------------------------------
def bgr555(rgb) -> int:
    r, g, b = (int(v) for v in rgb)
    for v in (r, g, b):
        if not 0 <= v <= 255:
            raise Bad(f"colour {rgb} has a channel outside 0..255")
        if ((v >> 3) << 3 | (v >> 5)) != v:
            raise Bad(f"colour {tuple(rgb)} is not an SNES colour: channel {v} is not "
                      f"a 5-bit value expanded to 8 (expected {(v >> 3) << 3 | (v >> 5)})")
    return (b >> 3) << 10 | (g >> 3) << 5 | (r >> 3)


def words(vals) -> bytes:
    return np.asarray(vals, dtype="<u2").tobytes()


def tiles_4bpp(px: np.ndarray) -> bytes:
    """px: H x W array of indices 0..15, H and W multiples of 8 -> SNES 4bpp
    tiles, row-major."""
    h, w = px.shape
    t = px.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3)       # ty, tx, y, x
    weights = (1 << np.arange(7, -1, -1)).astype(np.uint16)
    planes = [(((t >> p) & 1) * weights).sum(-1).astype(np.uint8) for p in range(4)]
    lo = np.stack([planes[0], planes[1]], -1).reshape(h // 8, w // 8, 16)
    hi = np.stack([planes[2], planes[3]], -1).reshape(h // 8, w // 8, 16)
    return np.concatenate([lo, hi], -1).tobytes()


def untile_4bpp(blob: bytes, w: int, h: int) -> np.ndarray:
    """The inverse of tiles_4bpp, written a different way (unpack every byte
    to bits, then weigh the four planes) so --check compares each blob with
    its PNG through a second code path."""
    t = np.frombuffer(blob, np.uint8).reshape(-1, 2, 8, 2)     # tile, lo/hi half, row, plane pair
    bits = np.unpackbits(t[..., None], axis=-1)               # ... , x (bit 7 first)
    px = (bits[:, 0, :, 0] | bits[:, 0, :, 1] << 1 | bits[:, 1, :, 0] << 2
          | bits[:, 1, :, 1] << 3).astype(np.uint8)            # tile, y, x
    return px.reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w)


# ---------------------------------------------------------------------------
# reading and validating
# ---------------------------------------------------------------------------
def load_json(path: Path):
    if not path.is_file():
        raise Bad(f"{path}: missing")
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as e:
        raise Bad(f"{path}: not JSON ({e})") from None


def load_indexed(path: Path, w: int, h: int, pal) -> np.ndarray:
    """An indexed PNG of exactly w x h whose pixels are all 0..15 and whose
    palette entries 1..15 are `pal`."""
    if not path.is_file():
        raise Bad(f"{path}: missing")
    im = Image.open(path)
    if im.mode != "P":
        raise Bad(f"{path}: not an indexed (palette) PNG — mode {im.mode}")
    if im.size != (w, h):
        raise Bad(f"{path}: is {im.size[0]}x{im.size[1]}, expected {w}x{h}")
    px = np.asarray(im)
    if px.max() > 15:
        ys, xs = np.nonzero(px > 15)
        raise Bad(f"{path}: pixel ({xs[0]}, {ys[0]}) has index {px[ys[0], xs[0]]}, "
                  f"outside the 16-colour palette ({len(ys)} such pixels)")
    raw = im.getpalette() or []
    got = [tuple(raw[i * 3:i * 3 + 3]) for i in range(len(raw) // 3)]
    for i in range(1, 16):
        if not (px == i).any():
            continue
        if i >= len(got) or got[i] != tuple(pal[i]):
            have = got[i] if i < len(got) else None
            raise Bad(f"{path}: palette entry {i} is {have}, the role layout says "
                      f"{tuple(pal[i])} — the strip was drawn in a different palette")
    return px


def check_frames(path: Path, px: np.ndarray, fw: int, n: int, mirror=()):
    """Every frame must touch a pixel; the frames listed in `mirror` must be
    left-right symmetric (a = 0 and a = 32: the engine meets them from both
    sides, flipped and unflipped, so an asymmetric one would visibly pop)."""
    for f in range(n):
        fr = px[:, f * fw:(f + 1) * fw]
        if not fr.any():
            raise Bad(f"{path}: frame {f} touches no pixel (it is entirely transparent)")
        if f in mirror and not np.array_equal(fr, fr[:, ::-1]):
            ys, xs = np.nonzero(fr != fr[:, ::-1])
            raise Bad(f"{path}: frame {f} is not left-right symmetric "
                      f"({len(ys)} pixels differ, first at ({xs[0]}, {ys[0]}))")


def check_seat_sets(strips, fw: int):
    """The SPARRA RS's two sets: each end-on view (a = 0, a = 32) of set R is
    set L's mirrored (the same car seen end-on with its driver in the other
    seat), and the two strips differ (the driver moved; at the smallest
    tiers single frames may round to the same pixels)."""
    (lpath, lpx), (rpath, rpx) = strips
    for f in range(N_ANGLES):
        lf, rf = lpx[:, f * fw:(f + 1) * fw], rpx[:, f * fw:(f + 1) * fw]
        if f in (0, N_ANGLES - 1) and not np.array_equal(rf, lf[:, ::-1]):
            ys, xs = np.nonzero(rf != lf[:, ::-1])
            raise Bad(f"{rpath}: end-on frame {f} is not {lpath.name}'s mirrored "
                      f"({len(ys)} pixels differ, first at ({xs[0]}, {ys[0]}))")
    if np.array_equal(lpx, rpx):
        raise Bad(f"{rpath}: the same strip as {lpath.name} — the driver did not move")


def read_paints(src: Path):
    doc = load_json(src / "paints.json")
    try:
        models, alts, shared = doc["models"], doc["alternates"], doc["shared"]
    except (KeyError, TypeError):
        raise Bad("paints.json: needs 'models', 'alternates' and 'shared'") from None
    if len(models) != N_MODELS:
        raise Bad(f"paints.json: {len(models)} models, expected {N_MODELS}")
    if len(alts) != N_ALT:
        raise Bad(f"paints.json: {len(alts)} alternative ramps, expected {N_ALT}")
    for what, lst in (("model", models), ("alternate", alts)):
        for i, e in enumerate(lst):
            if len(e.get("ramp", [])) != 5 or any(len(c) != 3 for c in e["ramp"]):
                raise Bad(f"paints.json: {what} {i} needs a ramp of 5 RGB colours")
    for i in range(6, 16):
        if str(i) not in shared or len(shared[str(i)]) != 3:
            raise Bad(f"paints.json: shared colour {i} is missing")
    pals = []
    for e in models:
        pals.append([(0, 0, 0)] + [tuple(c) for c in e["ramp"]]
                    + [tuple(shared[str(i)]) for i in range(6, 16)])
    return pals, [[tuple(c) for c in e["ramp"]] for e in alts]


def read_fx_palette(src: Path):
    doc = load_json(src / "fx_palette.json")
    cols = doc.get("colours") if isinstance(doc, dict) else None
    if not cols or len(cols) != 16 or any(len(c) != 3 for c in cols):
        raise Bad("fx_palette.json: needs 'colours', a list of 16 RGB colours")
    return [tuple(c) for c in cols]


def read_anchors(src: Path):
    doc = load_json(src / "anchors.json")
    tiers = doc.get("tiers") if isinstance(doc, dict) else None
    if not tiers or len(tiers) != G.N_TIERS:
        raise Bad(f"anchors.json: needs 'tiers', a list of {G.N_TIERS} entries")
    out = []
    for t, e in enumerate(tiers):
        bw, bh, _ = G.TIERS[t]
        if (e.get("box_w"), e.get("box_h")) != (bw, bh):
            raise Bad(f"anchors.json: tier {t} box is {e.get('box_w')}x{e.get('box_h')}, "
                      f"geometry.py says {bw}x{bh}")
        ax, ay = e.get("anchor_x"), e.get("anchor_y")
        if not (isinstance(ax, int) and isinstance(ay, int) and 0 <= ax <= bw and 0 <= ay < bh):
            raise Bad(f"anchors.json: tier {t} anchor ({ax}, {ay}) is outside the box")
        out.append((ax, ay))
    return out


# ---------------------------------------------------------------------------
# the conversion
# ---------------------------------------------------------------------------
def convert(src: Path, models) -> dict[str, bytes]:
    """Everything the converter writes, as {file name: bytes}."""
    out: dict[str, bytes] = {}
    pals, alts = read_paints(src)
    anchors = read_anchors(src)
    for m in models:
        seated = m == SEAT_MODEL
        for t, (bw, bh, _) in enumerate(G.TIERS):
            strips = []
            for name in sets_of(m):
                path = src / "frames" / f"{name}_t{t}.png"
                px = load_indexed(path, bw * N_ANGLES, bh, pals[m])
                check_frames(path, px, bw, N_ANGLES, mirror=() if seated else (0, N_ANGLES - 1))
                blob = b"".join(tiles_4bpp(px[:, a * bw:(a + 1) * bw]) for a in range(N_ANGLES))
                out[f"fgt_{name}_t{t}.bin"] = blob
                strips.append((path, px))
            if seated:
                check_seat_sets(strips, bw)
        for name in sets_of(m):
            path = src / "show" / f"{name}_show.png"
            px = load_indexed(path, SHOW_W, SHOW_H, pals[m])
            check_frames(path, px, SHOW_W, 1)
            out[f"fgt_{name}_show.bin"] = tiles_4bpp(px)

    paint_words = []
    for m in range(N_MODELS):
        paint_words += [0] + [bgr555(c) for c in pals[m][1:]]
    for ramp in alts:
        paint_words += [bgr555(c) for c in ramp]
    out["fgt_car_paints.bin"] = words(paint_words)

    fxpal = read_fx_palette(src)
    blob = b""
    for name in FX_NAMES:
        path = src / "frames" / f"fx_{name}.png"
        px = load_indexed(path, FX_SIZE * FX_FRAMES, FX_SIZE, fxpal)
        check_frames(path, px, FX_SIZE, FX_FRAMES)
        blob += b"".join(tiles_4bpp(px[:, f * FX_SIZE:(f + 1) * FX_SIZE])
                         for f in range(FX_FRAMES))
    out["fgt_fx.bin"] = blob
    out["fgt_fx_pal.bin"] = words([0] + [bgr555(c) for c in fxpal[1:]])

    out["fgt_car_meta.inc"] = meta_inc(anchors).encode("ascii")
    return out


def meta_inc(anchors) -> str:
    L = ["; fgt_car_meta.inc -- written by tools/fgt/cars_convert.py. Do not edit.",
         "; Car sprite layout: one blob per model and size tier, fgt_car<m>_t<t>.bin,",
         "; FGT_CAR_ANGLES frames of FGT_CAR_T<t>_TILES 4bpp tiles, row-major.",
         "; The ANCHOR is the sprite pixel that sits on the car's projected ground",
         "; point: sprite_x = ground_x - ANCHOR_X, sprite_y = ground_y - ANCHOR_Y.",
         "; For an H-flipped frame use sprite_x = ground_x - (BOX_W - ANCHOR_X).",
         "",
         f"FGT_CAR_MODELS          = {N_MODELS}",
         f"FGT_CAR_ANGLES          = {N_ANGLES}",
         f"FGT_CAR_TIERS           = {G.N_TIERS}", ""]
    for t, (bw, bh, _) in enumerate(G.TIERS):
        nt = (bw // 8) * (bh // 8)
        ax, ay = anchors[t]
        L += [f"FGT_CAR_T{t}_BOX_W        = {bw}",
              f"FGT_CAR_T{t}_BOX_H        = {bh}",
              f"FGT_CAR_T{t}_ANCHOR_X     = {ax}",
              f"FGT_CAR_T{t}_ANCHOR_Y     = {ay}",
              f"FGT_CAR_T{t}_TILES        = {nt}",
              f"FGT_CAR_T{t}_FRAME_BYTES  = {nt * 32}",
              f"FGT_CAR_T{t}_BYTES        = {nt * 32 * N_ANGLES}", ""]
    L += [f"FGT_CAR_SHOW_W          = {SHOW_W}",
          f"FGT_CAR_SHOW_H          = {SHOW_H}",
          f"FGT_CAR_SHOW_TILES      = {(SHOW_W // 8) * (SHOW_H // 8)}",
          f"FGT_CAR_SHOW_BYTES      = {(SHOW_W // 8) * (SHOW_H // 8) * 32}", "",
          "; fgt_car_paints.bin: FGT_CAR_MODELS palettes of 16 words, then",
          "; FGT_CAR_PAINT_ALTS body ramps of 5 words (CGRAM entries 1..5 of a car palette).",
          "FGT_CAR_PAINT_PAL_BYTES = 32",
          f"FGT_CAR_PAINT_ALTS      = {N_ALT}",
          f"FGT_CAR_PAINT_ALT_OFS   = {N_MODELS * 32}",
          "FGT_CAR_PAINT_ALT_BYTES = 10",
          "FGT_CAR_PAL_RAMP        = 1      ; first body-ramp entry (5 entries)",
          "FGT_CAR_PAL_SPOKE_A     = 10     ; swap with SPOKE_B to spin the wheels",
          "FGT_CAR_PAL_SPOKE_B     = 11",
          "FGT_CAR_PAL_TAIL        = 13     ; tail lamps: brighten under braking",
          f"FGT_CAR_SEAT_MODEL      = {SEAT_MODEL}      ; the SPARRA RS: two frame sets, its driver",
          "                                 ; in the car's left seat (car1) or right (car1r)", "",
          "; fgt_fx.bin: 4 effects x 4 frames x 4 tiles (16x16, row-major), OBJ palette 6.",
          f"FGT_FX_FRAMES           = {FX_FRAMES}",
          "FGT_FX_FRAME_BYTES      = 128",
          "FGT_FX_EFFECT_BYTES     = 512"]
    L += [f"FGT_FX_{n.upper():<17}= {i}" for i, n in enumerate(FX_NAMES)]
    return "\n".join(L) + "\n"


def self_check(src: Path, models, out: dict[str, bytes]):
    """Decode every tile blob with the independent decoder and compare it,
    pixel for pixel, with the PNG it came from."""
    for name in [n for m in models for n in sets_of(m)]:
        for t, (bw, bh, _) in enumerate(G.TIERS):
            px = np.asarray(Image.open(src / "frames" / f"{name}_t{t}.png"))
            blob = out[f"fgt_{name}_t{t}.bin"]
            per = (bw // 8) * (bh // 8) * 32
            if len(blob) != per * N_ANGLES:
                raise Bad(f"fgt_{name}_t{t}.bin: {len(blob)} B, expected {per * N_ANGLES}")
            for a in range(N_ANGLES):
                got = untile_4bpp(blob[a * per:(a + 1) * per], bw, bh)
                if not np.array_equal(got, px[:, a * bw:(a + 1) * bw]):
                    raise Bad(f"fgt_{name}_t{t}.bin: frame {a} does not decode back to the PNG")
        px = np.asarray(Image.open(src / "show" / f"{name}_show.png"))
        if not np.array_equal(untile_4bpp(out[f"fgt_{name}_show.bin"], SHOW_W, SHOW_H), px):
            raise Bad(f"fgt_{name}_show.bin: does not decode back to the PNG")
    for i, name in enumerate(FX_NAMES):
        px = np.asarray(Image.open(src / "frames" / f"fx_{name}.png"))
        for f in range(FX_FRAMES):
            blob = out["fgt_fx.bin"][(i * FX_FRAMES + f) * 128:(i * FX_FRAMES + f + 1) * 128]
            if not np.array_equal(untile_4bpp(blob, FX_SIZE, FX_SIZE),
                                  px[:, f * FX_SIZE:(f + 1) * FX_SIZE]):
                raise Bad(f"fgt_fx.bin: {name} frame {f} does not decode back to the PNG")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", type=Path, default=REPO / "art" / "fgt" / "cars")
    ap.add_argument("--out", type=Path, default=REPO / "build" / "assets" / "fgt")
    ap.add_argument("--models", default=",".join(str(m) for m in range(N_MODELS)),
                    help="comma-separated model ids to convert (default: all eight)")
    ap.add_argument("--check", action="store_true",
                    help="write nothing: verify the existing output is exactly what "
                         "the input converts to, and that it decodes back to the PNGs")
    a = ap.parse_args()
    try:
        models = sorted({int(x) for x in a.models.split(",") if x != ""})
        if not models or any(not 0 <= m < N_MODELS for m in models):
            raise Bad(f"--models {a.models!r}: ids must be 0..{N_MODELS - 1}")
        out = convert(a.src, models)
        self_check(a.src, models, out)
        if a.check:
            bad = []
            for name, blob in sorted(out.items()):
                p = a.out / name
                if not p.is_file():
                    bad.append(f"{p}: missing")
                elif p.read_bytes() != blob:
                    bad.append(f"{p}: differs from what the art converts to (stale?)")
            if bad:
                raise Bad("; ".join(bad[:6]) + (f" (+{len(bad) - 6} more)" if len(bad) > 6 else ""))
            print(f"cars_convert --check: {len(out)} files in {a.out} match the art "
                  f"({sum(len(b) for b in out.values())} B)")
            return 0
        a.out.mkdir(parents=True, exist_ok=True)
        for name, blob in sorted(out.items()):
            (a.out / name).write_bytes(blob)
        print(f"cars_convert: wrote {len(out)} files to {a.out} "
              f"({sum(len(b) for b in out.values())} B, models {models})")
        return 0
    except Bad as e:
        print(f"cars_convert: ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
