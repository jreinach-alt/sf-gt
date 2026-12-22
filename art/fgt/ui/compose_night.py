#!/usr/bin/env python3
"""compose_night.py - SUPERFORGE GT: the title's evening, renders to sources.

    python3 art/fgt/ui/compose_night.py [--train DIR]

Reads renders/night/{fg,sky}_{sunset,dusk,night,dawn}.png (scene_title_night.py,
768 x 672), grades them as compose.py grades the title, puts the logo on, and
quantises them JOINTLY (quantize_joint.py): one set of tiles right at all four
times, so that the evening is a palette change. Writes, under src/:

  title.png         BG1, the foreground: car, road, line, hills and the logo.
                    Pixel = palette * 16 + colour, colour 0 where the sky shows
  title_sky.png     BG2, the sky: the same, palettes 5..7; colour 0 where the
                    foreground hides it. Colours 12..15 of each sky palette are
                    the stars' (STARS below), used by no pixel here
  title_night.json  the 128 colours at each of the four times; the train's 15
                    by day and by night; the stars (x, y, kind, on, off, phase)

With --train DIR (scene_title_night.py's train:sunset and train:night frames,
too many to check in; docs/fgt/design.md section 3, "The title's evening", has
the command) it also makes

  title_train.png   the train's film: one 256 x TRAIN_H strip a frame, one
                    under the other, indexed 0..15 (15: the lamp at either
                    end). Where the car, the line or the LOGO is in front there
                    is no pixel: the train is drawn over everything.

The build (tools/fgt/title_night.py) needs only src/.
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
import compose as C           # noqa: E402
import logo                   # noqa: E402
import quantize as Q          # noqa: E402
import quantize_joint as J    # noqa: E402
import uipal                  # noqa: E402

NIGHT = HERE / "renders" / "night"
SRC = HERE / "src"
TIMES = ["sunset", "dusk", "night", "dawn"]
WEIGHTS = [1.2, 1.0, 1.2, 1.0]
FG_SLOTS, SKY_SLOTS = range(0, 5), range(5, 8)
FG_TILES, SKY_TILES = 640, 256
# the stars' colours, entries 12..15 of the sky palettes: white, blue-white,
# dim, and the glow round the brightest
STARS = [(248, 248, 248), (168, 192, 248), (120, 136, 200), (72, 96, 168)]
N_STARS = 44
TRAIN_Y, TRAIN_H = 40, 64
BORDER = 0.50               # the render's lower border (scene_title_night.py): the train must clear it
LAMP = 15
# palette 0: the text's three, then the logo's; colours 5..7 are also the
# text's GOLD set (the secret code's line): gold, dark, orange
MB, NV, GD, OR, RD, DR = logo.LOGO_COLOURS
PAL0 = [uipal.TEXT[1], uipal.TEXT[2], uipal.TEXT[3], MB, GD, NV, OR, RD, DR]


def picture():
    fgs, skys = [], []
    for t in TIMES:
        sk = Image.open(NIGHT / f"sky_{t}.png").convert("RGB")
        f = Image.open(NIGHT / f"fg_{t}.png").convert("RGBA")
        both = Image.alpha_composite(sk.convert("RGBA"), f).convert("RGB").resize((256, 224), Image.BOX)
        alpha = np.asarray(f.resize((256, 224), Image.BOX))[..., 3]
        a = C.grade(both, bright=1.04, contrast=1.10, sat=1.25, sharpen=70)
        touched = logo.draw(a, top=7)
        fgs.append(a)
        skys.append(C.grade(sk.resize((256, 224), Image.BOX), bright=1.04, contrast=1.10, sat=1.25))
    return fgs, skys, (alpha > 127) | touched, touched


def pick_stars(solid):
    """N_STARS open-sky pixels, well apart; each comes out at its own moment."""
    rng = np.random.RandomState(5)
    free = ~solid & (np.mgrid[0:224, 0:256][0] < 92)
    out = []
    while len(out) < N_STARS:
        y, x = int(rng.randint(2, 90)), int(rng.randint(1, 255))
        if free[y, x] and all((x - s[0]) ** 2 + (y - s[1]) ** 2 > 130 for s in out):
            out.append([x, y, int(rng.choice([0, 0, 1, 2])), round(14 + 11 * rng.rand(), 3),
                        round(45 + 6 * rng.rand(), 3), int(rng.randint(0, 64))])
    return out


def save(idx, pal, path):
    im = Image.fromarray(idx.astype(np.uint8), "P")
    im.putpalette(np.concatenate([pal, np.zeros((256 - len(pal), 3), np.uint8)]).astype(np.uint8).ravel().tolist())
    im.save(path, optimize=True)


def do_picture():
    fgs, skys, solid, touched = picture()
    car = np.asarray(Image.open(HERE / "renders" / "title_render_carmask.png").convert("L")) > 127
    fg, pf, _ = J.layer(fgs, WEIGHTS, solid, list(FG_SLOTS), 60, FG_TILES, fixed={0: PAL0}, pin=touched,
                        pin_cols=PAL0, flat=car, edge_limit=0.045, dither_span=0.17, grain=0.16)
    sky, ps, _ = J.layer(skys, WEIGHTS, ~solid, list(SKY_SLOTS), 33, SKY_TILES, edge_limit=1, dither_span=0.12,
                         keep=len(STARS))
    pal = np.concatenate([pf[:, :80], ps[:, 80:]], 1)
    pal[:, 0::16] = Q.snap555(np.array(C.BACKDROP))
    for s in SKY_SLOTS:
        pal[:, s * 16 + 12:s * 16 + 16] = Q.snap555(np.array(STARS, np.uint8))
    if not C.wheel_kept(fg, pal[0]):
        raise SystemExit("the front wheel's rim is not where the intro lands its emblem")
    save(fg, pal[0], SRC / "title.png")
    save(sky, pal[0], SRC / "title_sky.png")
    return dict(times={t: ["%02x%02x%02x" % tuple(int(v) for v in c) for c in pal[i]] for i, t in enumerate(TIMES)},
                stars=pick_stars(solid))


MID = 49                    # the render in the middle of a pass: the body fills the line, no lamp shows


def near_lamp(a):
    """the lamp at the near end (rendered red): its pixels, core and all."""
    r, g = a[..., 0].astype(int), a[..., 1].astype(int)
    return (a[..., 3] > 127) & (r > 200) & (r - g > 28)


def far_lamp(a):
    """the lamp at the far end (rendered white), there while that end crosses:
    the patch of white nearest the nose's tip. The roof catches the sun as
    white too, so only the patch counts."""
    out = np.zeros(a.shape[:2], bool)
    solid = a[..., 3] > 127
    if not solid.any():
        return out
    white = solid & (a[..., :3].min(-1) > 225)
    xs = np.nonzero(solid.any(0))[0].max()
    tip = (int(np.nonzero(solid[:, xs])[0].mean()), int(xs))
    ys, xw = np.nonzero(white)
    if not len(ys):
        return out
    d = (ys - tip[0]) ** 2 + (xw - tip[1]) ** 2
    if d.min() > 30 ** 2:
        return out
    todo = [(int(ys[d.argmin()]), int(xw[d.argmin()]))]
    while todo:
        y, x = todo.pop()
        if 0 <= y < 224 and 0 <= x < 256 and white[y, x] and not out[y, x]:
            out[y, x] = True
            todo += [(y + i, x + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    return out


def do_train(src: Path):
    def load(kind):
        return [np.asarray(Image.open(f).convert("RGBA").resize((256, 224), Image.BOX))
                for f in sorted(src.glob(f"train_{kind}_*.png"))]
    day, night = load("sunset"), load("night")
    if len(day) != 100 or len(night) != 100:
        raise SystemExit(f"{src}: {len(day)} / {len(night)} train frames, expected 100 of each")
    touched = logo.draw(np.zeros((224, 256, 3), np.uint8), top=7)
    solid = [(a[..., 3] > 127) & ~touched for a in day]
    keep = [i for i, s in enumerate(solid) if s.any()]
    ys = np.nonzero(np.any(solid, 0).any(1))[0]
    assert ys.min() > 0 and ys.max() < 224 * (1 - BORDER) - 1, f"the render's border cuts the train: {ys.min()}..{ys.max()}"
    assert ys.min() >= TRAIN_Y and ys.max() < TRAIN_Y + TRAIN_H, (ys.min(), ys.max())
    lamp = [s & (far_lamp(a) if i < MID - 2 else near_lamp(a) & (i > MID + 2)) for i, (a, s) in enumerate(zip(day, solid))]
    vec = [np.concatenate([Q.to_lab(a[..., :3]), Q.to_lab(b[..., :3])], -1) for a, b in zip(day, night)]
    pts = np.concatenate([v[s & ~l] for v, s, l in zip(vec, solid, lamp)])[::11]
    cen = Q.kmeans(pts, np.ones(len(pts)), 14, iters=30)
    out = []
    for i in range(keep[0], keep[-1] + 1):
        idx = np.zeros((224, 256), np.uint8)
        px = vec[i][solid[i]]
        if len(px):
            idx[solid[i]] = 1 + ((px[:, None] - cen[None]) ** 2).sum(-1).argmin(1)
        idx[lamp[i]] = LAMP
        out.append(idx[TRAIN_Y:TRAIN_Y + TRAIN_H])
    a = Q.snap555(Q.from_lab(cen[:, :3]))
    b = Q.snap555(Q.from_lab(cen[:, 3:]))
    pal = np.zeros((16, 3), np.uint8)
    pal[1:15], pal[15] = a, (248, 56, 48)
    save(np.concatenate(out), pal, SRC / "title_train.png")
    print(f"    train: {len(out)} frames")
    return dict(lab_day=[[round(float(v), 5) for v in c] for c in cen[:, :3]],
                lab_night=[[round(float(v), 5) for v in c] for c in cen[:, 3:]], y=TRAIN_Y, h=TRAIN_H, frames=len(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", type=Path)
    a = ap.parse_args()
    path = SRC / "title_night.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    meta = do_picture()
    meta["train"] = do_train(a.train) if a.train else old["train"]
    path.write_text(json.dumps(meta, indent=1) + "\n")


if __name__ == "__main__":
    main()
