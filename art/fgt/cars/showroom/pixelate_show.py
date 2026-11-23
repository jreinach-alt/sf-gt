#!/usr/bin/env python3
"""pixelate_show.py — SUPERFORGE GT showroom turntable: raw Blender data
frames -> indexed sprite strips.

Input: what render_show.py writes into the work directory — supersampled RGB
PNGs whose channels are R = sunlight, G = material id, B = ambient occlusion.
Output (beside this script):

    frames/show_car<m>.png   2112 x 48 indexed: 33 frames of 64 x 48
    frames/show_car1r.png    the SPARRA RS's second set: its driver in the
                             car's right seat (show_car1.png: its left); its
                             two end-on views are set L's mirrored
    show_meta.json           box, margin, anchor, view, screen positions and
                             each frame's measured extent (the converter
                             checks the strips against it)

The pixel rules are the race pipeline's (art/fgt/cars/pixelate.py), restated
here so a change to the race set cannot silently restyle this one:

  1. ROLE   each sprite pixel's raw samples vote by material id (small parts
            weigh more); under half covered = empty, or contact shadow.
  2. STEP   the winning material's brightness picks the step on its ramp.
  3. CLEAN  lone pixels fold into their neighbours; sunlit panes get the glass
            highlight; a = 0 and a = 32 are forced exactly symmetric.
  4. LINE   every empty pixel 4-adjacent to the car becomes index 15, as does
            the contact shadow.
  5. FIT    NOTHING may leave the box less its 2 px margin — not the car, not
            the shadow, not the outline. A spill is an error, never a crop.

The PALETTE is the race set's, read from art/fgt/cars/paints.json: the engine
loads one palette per model for both sets. No colour is introduced here; the
pipeline only ever writes palette INDICES by role.

    python pixelate_show.py --work DIR [--models 0,1,...] [--frames 0,8,16]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import show_const as SC  # noqa: E402
import rig_const as RC  # noqa: E402

M = RC.MAT_ID
CAR_IDS = [M["body"], M["glass"], M["tyre"], M["spokeA"], M["spokeB"],
           M["lamp"], M["tail"], M["trim"], M["bodydk"]]
# vote weight per material: small important parts must not vanish
VOTE = {"body": 1.0, "bodydk": 1.0, "glass": 1.15, "tyre": 1.0, "spokeA": 1.3,
        "spokeB": 1.3, "lamp": 1.7, "tail": 1.9, "trim": 0.9}
# brightness = (SUN * sunlight + SKY * open-sky fraction) * GAIN; thresholds
# between ramp steps. Tuned for the showroom light (show_const.SUN_ELEV_DEG):
# the flank facing the viewer carries the paint's main colour (step 3), the
# shoulder and bonnet step 4, the roof's crown and the sun's glint step 5, the
# sill and anything turned away 2, wheel wells and undersides 1.
SUN, SKY, GAIN = 1.02, 0.30, 1.0
BODY_T = [0.15, 0.36, 0.62, 0.86]       # -> body steps 1..5
GLASS_T = [0.50]                        # -> glass steps 6..7; 8 is the glint
COVER = 0.5


def load_palette(model):
    doc = json.loads((SC.CARS / "paints.json").read_text())
    pal = [(255, 0, 255)] + [tuple(c) for c in doc["models"][model]["ramp"]]
    pal += [tuple(doc["shared"][str(i)]) for i in range(6, 16)]
    return pal


def block_view(a, ss):
    h, w = a.shape[0] // ss, a.shape[1] // ss
    return a.reshape(h, ss, w, ss).transpose(0, 2, 1, 3).reshape(h, w, ss * ss)


def quantise(raw, ss):
    """raw: HxWx3 uint8 data frame -> (index image, car mask, shadow mask)."""
    shade = block_view(SUN * raw[..., 0].astype(np.float32) / 255.0
                       + SKY * raw[..., 2].astype(np.float32) / 255.0, ss) * GAIN
    ids = block_view(raw[..., 1], ss)
    n = ss * ss
    names = {v: k for k, v in M.items()}
    counts = {k: (ids == k).sum(-1) for k in CAR_IDS + [M["shadow"]]}
    car_cov = sum(counts[k] for k in CAR_IDS) / n
    sh_cov = counts[M["shadow"]] / n
    score = np.stack([counts[k] * VOTE[names[k]] for k in CAR_IDS], -1)
    win = np.array(CAR_IDS)[score.argmax(-1)]
    is_car = car_cov >= COVER
    wmask = ids == win[..., None]
    lum = (shade * wmask).sum(-1) / np.maximum(wmask.sum(-1), 1)
    body = np.minimum(np.digitize(lum, BODY_T) + 1, 5)
    glass = np.digitize(lum, GLASS_T) + 6
    fixed = {M["tyre"]: RC.IDX_TYRE, M["spokeA"]: RC.IDX_SPOKE_A, M["spokeB"]: RC.IDX_SPOKE_B,
             M["lamp"]: RC.IDX_LAMP, M["tail"]: RC.IDX_TAIL, M["trim"]: RC.IDX_TRIM}
    out = np.zeros(win.shape, np.uint8)
    out = np.where(win == M["body"], body, out)
    out = np.where(win == M["bodydk"], np.maximum(body - 1, 1), out)
    out = np.where(win == M["glass"], glass, out)
    for k, idx in fixed.items():
        out = np.where(win == k, idx, out)
    out = np.where(is_car, out, 0).astype(np.uint8)
    shadow = (~is_car) & ((car_cov + sh_cov) >= 0.5)
    return out, is_car, shadow


def neighbours4(a):
    p = np.pad(a, 1, mode="edge")
    return np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]], 0)


def despeckle(img):
    """Fold a body or glass pixel into its neighbours when it is a lone step:
    different from all four neighbours while at least three of them agree."""
    out = img.copy()
    nb = neighbours4(img)
    for lo, hi in ((1, 5), (6, 8)):
        inr = (img >= lo) & (img <= hi)
        nb_in = (nb >= lo) & (nb <= hi)
        for v in range(lo, hi + 1):
            agree = ((nb == v) & nb_in).sum(0)
            fix = inr & (img != v) & (agree >= 3) & ~(nb == img).any(0)
            out[fix] = v
    return out


def glint(img):
    """The glass highlight: the top edge of every sunlit pane (a step-7 pixel
    with no glass above it) becomes step 8 where the pane is three deep."""
    g = (img >= 6) & (img <= 8)
    up = np.zeros_like(g)
    up[1:] = g[:-1]
    d1 = np.zeros_like(g)
    d1[:-1] = g[1:]
    d2 = np.zeros_like(g)
    d2[:-2] = g[2:]
    out = img.copy()
    out[(img == 7) & ~up & d1 & d2] = 8
    return out


def finish(img, car, shadow):
    img = glint(despeckle(img))
    out = img.copy()
    out[shadow & ~car] = RC.IDX_OUTLINE
    out[neighbours4(car).any(0) & ~car] = RC.IDX_OUTLINE
    return out


def symmetrise(img):
    w = img.shape[1]
    out = img.copy()
    out[:, w // 2:] = img[:, :w // 2][:, ::-1]
    return out


def crop(img, label):
    """Cut the box out of the rendered canvas. ANY pixel outside the box less
    its margin is an error."""
    m, g = SC.RENDER_MARGIN, SC.BOX_MARGIN
    ok = np.zeros(img.shape, bool)
    ok[m + g:m + SC.BOX_H - g, m + g:m + SC.BOX_W - g] = True
    spill = (img != 0) & ~ok
    if spill.any():
        ys, xs = np.nonzero(spill)
        raise SystemExit(f"pixelate_show: {label}: {len(ys)} px outside the {SC.BOX_W}x{SC.BOX_H} box "
                         f"less its {g} px margin (x {xs.min() - m}..{xs.max() - m}, "
                         f"y {ys.min() - m}..{ys.max() - m}) — lower PX_PER_UNIT or move the anchor")
    return img[m:m + SC.BOX_H, m:m + SC.BOX_W]


def save_indexed(arr, pal, path):
    im = Image.fromarray(arr, "P")
    im.putpalette([v for c in pal for v in c])
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, transparency=0, optimize=False)


def do_model(model, work, frames=None, seat="L", lset=None):
    """One model's strip. The SPARRA RS's (RC.SEAT_MODEL) driver sits in one
    seat, so its end-on views are not forced symmetric; its set R's end-on
    views are set L's (`lset`) mirrored."""
    bw, bh = SC.BOX_W, SC.BOX_H
    strip = np.zeros((bh, bw * SC.N_ANGLES), np.uint8)
    name = RC.tag(model, seat)
    seated = model == RC.SEAT_MODEL
    for a in (frames or range(SC.N_ANGLES)):
        if seated and seat == "R" and a in (0, SC.N_ANGLES - 1):
            strip[:, a * bw:(a + 1) * bw] = RC.seat_mirror_of(lset[:, a * bw:(a + 1) * bw])
            continue
        raw = np.asarray(Image.open(work / f"show{name}_a{a:02d}.png").convert("RGB"))
        want = ((bh + 2 * SC.RENDER_MARGIN) * SC.SUPERSAMPLE, (bw + 2 * SC.RENDER_MARGIN) * SC.SUPERSAMPLE)
        if raw.shape[:2] != want:
            raise SystemExit(f"pixelate_show: show{name}_a{a:02d}.png is {raw.shape[1]}x{raw.shape[0]}, "
                             f"expected {want[1]}x{want[0]} — re-render (the rig constants changed)")
        img, car, shadow = quantise(raw, SC.SUPERSAMPLE)
        if a in (0, SC.N_ANGLES - 1) and not seated:
            img, car, shadow = symmetrise(img), symmetrise(car), symmetrise(shadow)
        strip[:, a * bw:(a + 1) * bw] = crop(finish(img, car, shadow), f"car{name} a{a}")
    return strip


def frame_extents(strip):
    """[x0, x1, y0, y1] of the opaque pixels of each frame (inclusive)."""
    out = []
    for a in range(SC.N_ANGLES):
        ys, xs = np.nonzero(strip[:, a * SC.BOX_W:(a + 1) * SC.BOX_W])
        out.append([int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())])
    return out


def write_meta(out_dir):
    """show_meta.json, from the constants and the strips on disk."""
    ext = []
    for m in range(SC.N_MODELS):
        strip = np.asarray(Image.open(out_dir / "frames" / f"show_car{m}.png"))
        ext.append(frame_extents(strip))
    # the SPARRA RS's set R (its driver in the car's right seat)
    ext_r = frame_extents(np.asarray(Image.open(
        out_dir / "frames" / f"show_car{RC.tag(RC.SEAT_MODEL, 'R')}.png")))
    home, shop = SC.screen_point(SC.HOME_TABLE), SC.screen_point(SC.SHOP_BAY)
    vh, vs = SC.view_at(SC.HOME_TABLE), SC.view_at(SC.SHOP_BAY)
    doc = {
        "about": "SUPERFORGE GT showroom turntable set. 33 frames per model, a = 0..32, the race "
                 "frames' angle convention. anchor_x is a pixel SEAM (the ground point lies between "
                 "columns anchor_x - 1 and anchor_x); anchor_y is the pixel ROW holding the ground "
                 "point. 'screen' is where that ground point belongs in the 256x224 picture for the "
                 "car to stand on the turntable centre (home) / the lift bay centre (shop). 'extents' "
                 "is [x0, x1, y0, y1] of the opaque pixels of each frame, per model; 'extents_seat_r' the "
                 "same for the seat model's (the SPARRA RS's) second set, show_car1r.png, its "
                 "driver in the car's right seat. car_half_w / "
                 "car_half_l are every car's footprint in model units; px_per_unit is the one scale. "
                 "Written by pixelate_show.py.",
        "models": SC.N_MODELS, "angles": SC.N_ANGLES,
        "box_w": SC.BOX_W, "box_h": SC.BOX_H, "margin": SC.BOX_MARGIN,
        "anchor_x": SC.ANCHOR_X, "anchor_y": SC.ANCHOR_Y,
        "depression_deg": SC.SHOW_DEPRESSION_DEG, "px_per_unit": SC.PX_PER_UNIT,
        "sun_elev_deg": SC.SUN_ELEV_DEG,
        # every car's footprint in model units (rig_const): half width, half length
        "car_half_w": RC.HALF_W, "car_half_l": round(RC.HALF_L, 4),
        "view": {
            "home": {"sight_deg": round(vh["sight_deg"], 2), "depression_deg": round(vh["depression_deg"], 2),
                     "px_per_metre": round(vh["px_per_metre"], 2)},
            "shop": {"sight_deg": round(vs["sight_deg"], 2), "depression_deg": round(vs["depression_deg"], 2),
                     "px_per_metre": round(vs["px_per_metre"], 2)},
        },
        "screen": {"home": list(home), "shop": list(shop)},
        "extents": ext,
        "seat_model": RC.SEAT_MODEL,
        "extents_seat_r": ext_r,
    }
    text = json.dumps(doc, indent=1)
    # one frame's four numbers per line
    import re
    text = re.sub(r"\[\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+)\s+\]", r"[\1, \2, \3, \4]", text)
    text = re.sub(r"\[\s+(\d+),\s+(\d+)\s+\]", r"[\1, \2]", text)
    (out_dir / "show_meta.json").write_text(text + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--models", default=",".join(str(m) for m in range(SC.N_MODELS)))
    ap.add_argument("--frames", default="", help="a partial strip, for looking (no meta written)")
    ap.add_argument("--out", type=Path, default=HERE)
    a = ap.parse_args()
    frames = [int(f) for f in a.frames.split(",")] if a.frames else None
    models = [int(x) for x in a.models.split(",")]
    for m in models:
        strip = do_model(m, a.work, frames)
        save_indexed(strip, load_palette(m), a.out / "frames" / f"show_car{m}.png")
        if m == RC.SEAT_MODEL:          # the SPARRA RS's set R, from set L's end-on views
            rset = do_model(m, a.work, frames, seat="R", lset=strip)
            save_indexed(rset, load_palette(m), a.out / "frames" / f"show_car{RC.tag(m, 'R')}.png")
        if frames is None:
            e = np.array(frame_extents(strip))
            print(f"  show_car{m}: x {e[:, 0].min()}..{e[:, 1].max()} of 0..{SC.BOX_W - 1},  "
                  f"y {e[:, 2].min()}..{e[:, 3].max()} of 0..{SC.BOX_H - 1}  "
                  f"(anchor seam {SC.ANCHOR_X}, row {SC.ANCHOR_Y})")
    if frames is None and all((a.out / "frames" / f"show_car{m}.png").is_file()
                              for m in range(SC.N_MODELS)):
        write_meta(a.out)
        print("  show_meta.json written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
