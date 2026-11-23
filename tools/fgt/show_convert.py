#!/usr/bin/env python3
"""show_convert.py — SUPERFORGE GT: showroom turntable strips -> SNES blobs.

The menu's turntable shows a dedicated set of car frames rendered from the
showroom camera (about 9 degrees above the horizontal) instead of the race
tier-0 frames (31.8 degrees). This converts that set. Needs numpy, Pillow and
the standard library only; the build never runs Blender.

    show_convert.py --src DIR --out DIR             write the blobs
    show_convert.py --src DIR --out DIR --check     verify what is there
    show_convert.py ... --models 0,2                a partial roster
    show_convert.py ... --paints PATH               the cars' paints.json

INPUT (under --src)
    frames/show_car<m>.png   2112 x 48 indexed: 33 frames of 64 x 48 side by
                             side, a = 0..32 (the race frames' angle convention);
                             palette = the 16-entry role layout in model m's own
                             colours (index 0 clear)
    show_meta.json           the stated box, margin, anchor, view, recommended
                             screen positions and each frame's opaque extent
    paints.json              NOT under --src: the race set's file, found at
                             --paints, else <src>/paints.json, <src>/../paints.json
                             or <src>/../../cars/paints.json. The engine loads ONE
                             palette per model for the race and the showroom, so
                             the strips are held to exactly that palette.

OUTPUT (under --out)
    fgt_show<m>.bin      33 frames x 48 tiles x 32 B = 50,688 B. Each frame is
                         8 x 6 4bpp tiles in row-major order (tile row 0 left to
                         right, then row 1, ...) — the layout of a tier-0 race
                         frame in cars_convert.py. A tile is 8 rows of (plane0,
                         plane1), then 8 rows of (plane2, plane3); bit 7 is the
                         left pixel.
    fgt_show1r.bin       the SPARRA RS's second set (frames/show_car1r.png: its
                         driver in the car's right seat; show_car1.png: its
                         left). Its end-on views are set L's mirrored, not
                         each mirror-symmetric (the driver sits in one seat)
    fgt_show_meta.inc    ca65 equates: box, anchor, counts, screen positions

REFUSALS — each prints one line naming the strip, the frame and the pixel, and
exits 1. Nothing is ever masked, clamped or quantised to make an input fit.
    * a strip that is missing, not indexed, or not 2112 x 48
    * a pixel whose index is outside 0..15
    * a palette that is not EXACTLY the model's (all of entries 1..15)
    * a frame with no pixel
    * an opaque pixel in the outer 2 px of a frame (the margin)
    * the anchor not as stated:
        - a = 0 or a = 32 not mirror-symmetric about the anchor seam
        - a frame whose opaque extent is not the one show_meta.json records
          (the frame has moved since it was made)
        - a frame whose lowest row is not where the stated anchor row, scale
          and view angle put the car's footprint (the anchor row is wrong,
          or the set was rendered from another camera)
        - a frame not centred on the anchor seam
    * show_meta.json disagreeing with the fixed contract (64 x 48, 33 angles,
      margin 2, anchor seam at 32)

Deterministic: the output is a pure function of the input bytes.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N_MODELS = 8
# the SPARRA RS: two frame sets, its driver in the car's left seat (set L,
# show_car1.png) and in its right (set R, show_car1r.png); the engine picks
# one per draw (docs/fgt/design.md §2.2, "The SPARRA RS's driver")
SEAT_MODEL = 1
N_ANGLES = 33
ANGLE_STEP_DEG = 360.0 / 64
BOX_W, BOX_H = 64, 48
MARGIN = 2
TILES = (BOX_W // 8) * (BOX_H // 8)            # 48
FRAME_BYTES = TILES * 32                        # 1536
PICTURE_W, PICTURE_H = 256, 224
# rows: lowest opaque row against the predicted footprint edge. One row for the
# pixel grid and the outline, plus a quarter of a model unit of footprint depth
# for the cars' rounded corners (the prediction is a square-cornered footprint).
# At 9.07 degrees and 14.1 px/unit that is 1.56 rows; the art's worst is 0.95.
GROUND_TOL_ROWS, GROUND_TOL_UNITS = 1.0, 0.25
CENTRE_TOL = 1.5        # columns: opaque extent's centre against the anchor seam


class Bad(Exception):
    """An input that breaks the contract."""


# ---------------------------------------------------------------------------
# encoding
# ---------------------------------------------------------------------------
def tiles_4bpp(px: np.ndarray) -> bytes:
    """px: H x W array of indices 0..15, H and W multiples of 8 -> SNES 4bpp
    tiles, row-major."""
    if px.max() > 15:
        raise Bad("internal: a pixel index above 15 reached the encoder")
    h, w = px.shape
    t = px.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3)       # ty, tx, y, x
    weights = (1 << np.arange(7, -1, -1)).astype(np.uint16)
    planes = [(((t >> p) & 1) * weights).sum(-1).astype(np.uint8) for p in range(4)]
    lo = np.stack([planes[0], planes[1]], -1).reshape(h // 8, w // 8, 16)
    hi = np.stack([planes[2], planes[3]], -1).reshape(h // 8, w // 8, 16)
    return np.concatenate([lo, hi], -1).tobytes()


def untile_4bpp(blob: bytes, w: int, h: int) -> np.ndarray:
    """The inverse of tiles_4bpp, written a different way (unpack every byte
    to bits, then weigh the four planes)."""
    t = np.frombuffer(blob, np.uint8).reshape(-1, 2, 8, 2)     # tile, lo/hi half, row, plane pair
    bits = np.unpackbits(t[..., None], axis=-1)               # ..., x (bit 7 first)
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


def find_paints(src: Path, given: Path | None) -> Path:
    if given is not None:
        if not given.is_file():
            raise Bad(f"{given}: missing (--paints)")
        return given
    cands = [src / "paints.json", src.parent / "paints.json", src.parent.parent / "cars" / "paints.json"]
    for c in cands:
        if c.is_file():
            return c
    raise Bad("paints.json not found (looked at " + ", ".join(str(c) for c in cands)
              + ") — pass --paints")


def read_palettes(path: Path):
    """Per model: the 16-entry palette (entry 0 unused) the race set uses."""
    doc = load_json(path)
    try:
        models, shared = doc["models"], doc["shared"]
        pals = []
        for e in models:
            ramp = [tuple(int(v) for v in c) for c in e["ramp"]]
            if len(ramp) != 5 or any(len(c) != 3 for c in ramp):
                raise KeyError
            pals.append([None] + ramp + [tuple(int(v) for v in shared[str(i)]) for i in range(6, 16)])
    except (KeyError, TypeError, ValueError):
        raise Bad(f"{path}: needs 'models' (each with a 5-colour 'ramp') and 'shared' 6..15") from None
    if len(pals) != N_MODELS:
        raise Bad(f"{path}: {len(pals)} models, expected {N_MODELS}")
    return pals


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def read_meta(src: Path) -> dict:
    path = src / "show_meta.json"
    doc = load_json(path)
    if not isinstance(doc, dict):
        raise Bad(f"{path}: not an object")
    for key, want in (("models", N_MODELS), ("angles", N_ANGLES), ("box_w", BOX_W),
                      ("box_h", BOX_H), ("margin", MARGIN), ("anchor_x", BOX_W // 2)):
        if doc.get(key) != want:
            raise Bad(f"{path}: '{key}' is {doc.get(key)!r}; the showroom contract fixes it at {want}"
                      + (" (the anchor must be the box's centre seam: the engine draws half the "
                         "circle H-flipped about it)" if key == "anchor_x" else ""))
    ay = doc.get("anchor_y")
    if not _int(ay) or not MARGIN <= ay < BOX_H - MARGIN:
        raise Bad(f"{path}: 'anchor_y' is {ay!r}; it must be a row inside the box's margin "
                  f"({MARGIN}..{BOX_H - MARGIN - 1})")
    for key in ("depression_deg", "px_per_unit", "car_half_w", "car_half_l"):
        v = doc.get(key)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not v > 0:
            raise Bad(f"{path}: '{key}' is {v!r}; it must be a positive number")
    if not doc["depression_deg"] < 90:
        raise Bad(f"{path}: 'depression_deg' is {doc['depression_deg']}; it must be under 90")
    scr = doc.get("screen")
    for room in ("home", "shop"):
        p = scr.get(room) if isinstance(scr, dict) else None
        if (not isinstance(p, list) or len(p) != 2 or not all(_int(v) for v in p)
                or not (0 <= p[0] < PICTURE_W and 0 <= p[1] < PICTURE_H)):
            raise Bad(f"{path}: 'screen.{room}' is {p!r}; it must be [x, y] inside the "
                      f"{PICTURE_W}x{PICTURE_H} picture")
    ext = doc.get("extents")
    ok = (isinstance(ext, list) and len(ext) == N_MODELS
          and all(isinstance(m, list) and len(m) == N_ANGLES
                  and all(isinstance(e, list) and len(e) == 4 and all(_int(v) for v in e) for e in m)
                  for m in ext))
    if not ok:
        raise Bad(f"{path}: 'extents' must be {N_MODELS} models x {N_ANGLES} frames x [x0, x1, y0, y1]")
    er = doc.get("extents_seat_r")
    if doc.get("seat_model") != SEAT_MODEL or not (
            isinstance(er, list) and len(er) == N_ANGLES
            and all(isinstance(e, list) and len(e) == 4 and all(_int(v) for v in e) for e in er)):
        raise Bad(f"{path}: needs 'seat_model' {SEAT_MODEL} and 'extents_seat_r', {N_ANGLES} "
                  f"frames x [x0, x1, y0, y1] of the SPARRA RS's second set (show_car1r.png)")
    return doc


def where(path: Path, a: int, x=None, y=None) -> str:
    s = f"{path}: frame {a}"
    if x is not None:
        s += f", pixel ({int(x)}, {int(y)}) [strip pixel ({a * BOX_W + int(x)}, {int(y)})]"
    return s


def load_strip(path: Path, model: int, pal) -> np.ndarray:
    """The strip's indices, after the checks that need no meta: the file, the
    index range, the palette."""
    if not path.is_file():
        raise Bad(f"{path}: missing")
    im = Image.open(path)
    if im.mode != "P":
        raise Bad(f"{path}: not an indexed (palette) PNG — mode {im.mode}; refusing to "
                  f"match colours to the palette")
    if im.size != (BOX_W * N_ANGLES, BOX_H):
        raise Bad(f"{path}: is {im.size[0]}x{im.size[1]}, expected {BOX_W * N_ANGLES}x{BOX_H}")
    px = np.asarray(im)
    if px.max() > 15:
        ys, xs = np.nonzero(px > 15)
        k = int(np.lexsort((ys, xs // BOX_W))[0])
        a = int(xs[k] // BOX_W)
        raise Bad(f"{where(path, a, xs[k] % BOX_W, ys[k])} has index {px[ys[k], xs[k]]}, outside "
                  f"the 16-colour palette ({len(ys)} such pixels)")
    raw = im.getpalette() or []
    got = [tuple(raw[i * 3:i * 3 + 3]) for i in range(len(raw) // 3)]
    for i in range(1, 16):
        have = got[i] if i < len(got) else None
        if have != pal[i]:
            ys, xs = np.nonzero(px == i)
            if len(ys):
                k = int(np.lexsort((xs, ys, xs // BOX_W))[0])
                a = int(xs[k] // BOX_W)
                at = f"first used at {where(path, a, xs[k] % BOX_W, ys[k])}"
            else:
                at = f"{path}: no pixel uses it, but the palette must match exactly"
            raise Bad(f"{at}: palette entry {i} is {have}, model {model}'s palette says {pal[i]} — "
                      f"the strip was drawn in a different palette")
    return px


def sets_of(m: int) -> list:
    """(seat, file stem) of model m's frame sets: ("L", "1"), and ("R", "1r")
    for the SPARRA RS."""
    return [("L", f"{m}")] + ([("R", f"{m}r")] if m == SEAT_MODEL else [])


def check_strip(path: Path, px: np.ndarray, model: int, meta: dict, seat: str = "L"):
    """Margin, anchor and extent rules, frame by frame. The seat model's
    end-on views are not each symmetric (its driver sits in one seat):
    convert() holds its set R's to set L's mirrored instead."""
    extents = meta["extents_seat_r"] if seat == "R" else meta["extents"][model]
    ax, ay = meta["anchor_x"], meta["anchor_y"]
    k = meta["px_per_unit"] * math.sin(math.radians(meta["depression_deg"]))
    for a in range(N_ANGLES):
        fr = px[:, a * BOX_W:(a + 1) * BOX_W]
        solid = fr != 0
        if not solid.any():
            raise Bad(f"{where(path, a)} touches no pixel (it is entirely transparent)")
        edge = solid.copy()
        edge[MARGIN:BOX_H - MARGIN, MARGIN:BOX_W - MARGIN] = False
        if edge.any():
            ys, xs = np.nonzero(edge)
            raise Bad(f"{where(path, a, xs[0], ys[0])} is opaque inside the {MARGIN} px margin "
                      f"of the {BOX_W}x{BOX_H} box ({len(ys)} such pixels in this frame)")
        if a in (0, N_ANGLES - 1) and model != SEAT_MODEL:
            # the anchor seam is the box centre, so mirroring the box mirrors about it
            diff = fr != fr[:, ::-1]
            if diff.any():
                ys, xs = np.nonzero(diff)
                raise Bad(f"{where(path, a, xs[0], ys[0])}: the end-on view is not mirror-symmetric "
                          f"about the anchor seam x = {ax} ({len(ys)} pixels differ) — the engine "
                          f"meets this frame flipped and unflipped")
        ys, xs = np.nonzero(solid)
        got = [int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())]
        want = extents[a]
        if got != want:
            out = (xs < want[0]) | (xs > want[1]) | (ys < want[2]) | (ys > want[3])
            if out.any():
                i = int(np.nonzero(out)[0][0])
                px_at = (xs[i], ys[i])
                why = "lies outside the stated extent"
            else:                         # the frame shrank: name the stated corner
                px_at = (want[0], want[3])
                why = "is a corner of the stated extent the frame no longer reaches"
            raise Bad(f"{where(path, a, *px_at)} {why}: the frame's opaque pixels span "
                      f"x {got[0]}..{got[1]}, y {got[2]}..{got[3]} but show_meta.json states "
                      f"x {want[0]}..{want[1]}, y {want[2]}..{want[3]} — the frame has moved "
                      f"against its anchor (or the meta is stale)")
        # the footprint: a 2 x 3.79 unit car, yawed, seen from depression d,
        # reaches k * depth rows below the ground point; the outline adds one
        th = math.radians(ANGLE_STEP_DEG * a)
        depth = meta["car_half_l"] * abs(math.cos(th)) + meta["car_half_w"] * abs(math.sin(th))
        resid = (got[3] - ay) - k * depth
        tol = GROUND_TOL_ROWS + GROUND_TOL_UNITS * k
        if abs(resid) > tol:
            x_low = int(xs[ys == got[3]][0])
            raise Bad(f"{where(path, a, x_low, got[3])} is the frame's lowest pixel, "
                      f"{got[3] - ay} rows below the stated anchor row {ay}; a car seen from "
                      f"{meta['depression_deg']} degrees at {meta['px_per_unit']} px/unit puts it "
                      f"{k * depth:.1f} rows below (tolerance {tol:.1f}) — the anchor is not as "
                      f"stated, or the set was rendered from another camera")
        centre = (got[0] + got[1] + 1) / 2
        if abs(centre - ax) > CENTRE_TOL:
            edge_x = got[0] if centre < ax else got[1]
            y_edge = int(ys[xs == edge_x][0])
            raise Bad(f"{where(path, a, edge_x, y_edge)}: the frame spans x {got[0]}..{got[1]}, "
                      f"centred on {centre:.1f}, not on the stated anchor seam x = {ax} "
                      f"(tolerance {CENTRE_TOL}) — the anchor is not as stated")


# ---------------------------------------------------------------------------
# the conversion
# ---------------------------------------------------------------------------
def meta_inc(meta: dict) -> str:
    hx, hy = meta["screen"]["home"]
    sx, sy = meta["screen"]["shop"]
    L = ["; fgt_show_meta.inc -- written by tools/fgt/show_convert.py. Do not edit.",
         "; The showroom turntable set: one blob per model, fgt_show<m>.bin,",
         "; FGT_SHOW_ANGLES frames of FGT_SHOW_TILES 4bpp tiles (8 x 6, row-major) --",
         "; the layout of a tier-0 race frame. Frame a = 0..32 as the race frames;",
         "; turntable positions 33..63 are frame 64 - a drawn H-flipped.",
         "; The ANCHOR is the sprite pixel that sits on the car's ground point:",
         ";   sprite_x = ground_x - ANCHOR_X   (the same when H-flipped: ANCHOR_X is",
         ";                                     the box's centre seam)",
         ";   sprite_y = ground_y - ANCHOR_Y   (the OAM y byte is one less)",
         "; SCREEN_X/_Y is the ground point that stands the car on the centre of the",
         "; turntable in the `home` backdrop; SHOP_SCREEN_X/_Y, on the centre of the",
         "; lift bay in the `shop` backdrop.",
         "",
         f"FGT_SHOW_MODELS        = {N_MODELS}",
         f"FGT_SHOW_ANGLES        = {N_ANGLES}",
         f"FGT_SHOW_BOX_W         = {BOX_W}",
         f"FGT_SHOW_BOX_H         = {BOX_H}",
         f"FGT_SHOW_ANCHOR_X      = {meta['anchor_x']}",
         f"FGT_SHOW_ANCHOR_Y      = {meta['anchor_y']}",
         f"FGT_SHOW_TILES         = {TILES}",
         f"FGT_SHOW_FRAME_BYTES   = {FRAME_BYTES}",
         f"FGT_SHOW_BYTES         = {FRAME_BYTES * N_ANGLES}",
         f"FGT_SHOW_SCREEN_X      = {hx}",
         f"FGT_SHOW_SCREEN_Y      = {hy}",
         f"FGT_SHOW_SHOP_SCREEN_X = {sx}",
         f"FGT_SHOW_SHOP_SCREEN_Y = {sy}"]
    return "\n".join(L) + "\n"


def convert(src: Path, models, paints: Path | None) -> dict[str, bytes]:
    """Everything the converter writes, as {file name: bytes}."""
    pals = read_palettes(find_paints(src, paints))
    meta = read_meta(src)
    out: dict[str, bytes] = {}
    for m in models:
        strips = {}
        for seat, name in sets_of(m):
            path = src / "frames" / f"show_car{name}.png"
            px = load_strip(path, m, pals[m])
            check_strip(path, px, m, meta, seat)
            out[f"fgt_show{name}.bin"] = b"".join(
                tiles_4bpp(px[:, a * BOX_W:(a + 1) * BOX_W]) for a in range(N_ANGLES))
            strips[seat] = (path, px)
        if m == SEAT_MODEL:
            (lpath, lpx), (rpath, rpx) = strips["L"], strips["R"]
            for a in range(N_ANGLES):
                lf, rf = lpx[:, a * BOX_W:(a + 1) * BOX_W], rpx[:, a * BOX_W:(a + 1) * BOX_W]
                if a in (0, N_ANGLES - 1) and not np.array_equal(rf, lf[:, ::-1]):
                    ys, xs = np.nonzero(rf != lf[:, ::-1])
                    raise Bad(f"{where(rpath, a, xs[0], ys[0])}: the end-on view is not "
                              f"{lpath.name}'s mirrored about the anchor seam ({len(ys)} pixels "
                              f"differ) — the same car end-on with its driver in the other seat")
                if np.array_equal(lf, rf):
                    raise Bad(f"{where(rpath, a)} is the same as {lpath.name}'s — the driver did not move")
    out["fgt_show_meta.inc"] = meta_inc(meta).encode("ascii")
    return out


def self_check(src: Path, models, out: dict[str, bytes]):
    """Decode every blob with the second decoder and compare it, pixel for
    pixel, with the PNG it came from."""
    for name in [n for m in models for _seat, n in sets_of(m)]:
        px = np.asarray(Image.open(src / "frames" / f"show_car{name}.png"))
        blob = out[f"fgt_show{name}.bin"]
        if len(blob) != FRAME_BYTES * N_ANGLES:
            raise Bad(f"fgt_show{name}.bin: {len(blob)} B, expected {FRAME_BYTES * N_ANGLES}")
        for a in range(N_ANGLES):
            got = untile_4bpp(blob[a * FRAME_BYTES:(a + 1) * FRAME_BYTES], BOX_W, BOX_H)
            if not np.array_equal(got, px[:, a * BOX_W:(a + 1) * BOX_W]):
                raise Bad(f"fgt_show{name}.bin: frame {a} does not decode back to the PNG")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", type=Path, required=True,
                    help="the directory holding frames/ and show_meta.json")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--paints", type=Path, default=None, help="the cars' paints.json")
    ap.add_argument("--models", default=",".join(str(m) for m in range(N_MODELS)),
                    help="comma-separated model ids to convert (default: all eight)")
    ap.add_argument("--check", action="store_true",
                    help="write nothing: verify the existing output is exactly what "
                         "the input converts to, and that it decodes back to the PNGs")
    a = ap.parse_args()
    try:
        try:
            models = sorted({int(x) for x in a.models.split(",") if x != ""})
        except ValueError:
            raise Bad(f"--models {a.models!r}: not a list of numbers") from None
        if not models or any(not 0 <= m < N_MODELS for m in models):
            raise Bad(f"--models {a.models!r}: ids must be 0..{N_MODELS - 1}")
        out = convert(a.src, models, a.paints)
        self_check(a.src, models, out)
        total = sum(len(b) for b in out.values())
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
            print(f"show_convert --check: {len(out)} files in {a.out} match the art ({total} B)")
            return 0
        a.out.mkdir(parents=True, exist_ok=True)
        for name, blob in sorted(out.items()):
            (a.out / name).write_bytes(blob)
        print(f"show_convert: wrote {len(out)} files to {a.out} ({total} B, models {models})")
        return 0
    except Bad as e:
        print(f"show_convert: ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
