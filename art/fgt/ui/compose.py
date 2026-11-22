#!/usr/bin/env python3
"""compose.py — SUPERFORGE GT interface: Blender renders to the checked-in
full-screen sources (art/fgt/ui/src/{title,home,shop,event}.png).

    python3 art/fgt/ui/compose.py [title|home|shop|event|all]

Per screen: box-downsample the render (renders/<name>_render.png, an exact
multiple of 256x224) to 1x, grade it, add what is drawn rather than rendered
(the title logo), flatten the areas the menus sit over, and quantise to eight
palettes with one palette per tile (quantize.py). Also writes a side-by-side
before/after preview to sheets/<name>_preview.png.

  title   all eight palettes; palette 0's colours 1..3 are the white text set
          (PRESS START is BG3 text and shares CGRAM 1..3 with BG1 palette 0),
          and palettes 0 and 1 carry the logo's colours exactly. The car's
          nose (its matte, renders/title_render_carmask.png) is quantised
          without dither, so it survives a composite TV; and a palette split
          that moves the front wheel's rim (where the intro lands) is refused.
  home / shop / event
          palettes 2..7 only — 0 is the text palette and 1 the panel palette,
          and the PNG's palette rows 0 and 1 are filled in with those, so the
          converter's <name>_pal.bin sets up a whole menu screen in one load.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import logo       # noqa: E402
import quantize   # noqa: E402
import uipal      # noqa: E402

RENDERS = HERE / "renders"
SRC = HERE / "src"
SHEETS = HERE / "sheets"
BACKDROP = uipal.TEXT[2]          # CGRAM 0 everywhere in the menus: near black


def load(name):
    img = Image.open(RENDERS / f"{name}_render.png").convert("RGB")
    if img.size[0] % 256 or img.size[1] % 224 or img.size[0] // 256 != img.size[1] // 224:
        raise SystemExit(f"{name}_render.png: {img.size} is not a whole multiple of 256x224")
    return img.resize((256, 224), Image.BOX)


def grade(img, bright=1.0, contrast=1.0, sat=1.0, sharpen=0, lift=0.0):
    if sharpen:
        img = img.filter(ImageFilter.UnsharpMask(radius=1, percent=sharpen, threshold=0))
    a = np.asarray(img, dtype=np.float64) / 255.0
    a = a * bright + lift
    a = (a - 0.5) * contrast + 0.5
    grey = a @ np.array([0.299, 0.587, 0.114])
    a = grey[..., None] + (a - grey[..., None]) * sat
    return np.clip(np.round(a * 255), 0, 255).astype(np.uint8)


def calm_columns(a, x0, feather, sample=24):
    """make everything right of x0 constant along x: each row takes its mean
    over the first `sample` columns of that region, so the wall simply carries
    on at the brightness it had; blend in over `feather` pixels."""
    out = a.astype(np.float64)
    row = out[:, x0:x0 + sample, :].mean(axis=1, keepdims=True)
    out[:, x0:, :] = row
    for i in range(feather):
        t = (i + 1) / (feather + 1)
        x = x0 - feather + i
        out[:, x, :] = out[:, x, :] * (1 - t) + row[:, 0, :] * t
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def calm_rows(a, y0, feather, fade_to=1.0):
    """make every row from y0 down constant along x (blending in above it),
    and let the ground sink to `fade_to` of its brightness by the bottom row —
    the menus sit there."""
    out = a.astype(np.float64)
    row = out.mean(axis=1, keepdims=True)
    h = a.shape[0]
    for y in range(y0 - feather, h):
        t = min(1.0, (y - (y0 - feather) + 1) / (feather + 1))
        out[y] = out[y] * (1 - t) + row[y] * t
        if y >= y0:
            out[y] *= 1.0 + (fade_to - 1.0) * (y - y0) / (h - 1 - y0)
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


def side_by_side(before, after, path, k=2):
    both = np.concatenate([before, after], axis=1)
    Image.fromarray(both).resize((both.shape[1] * k, both.shape[0] * k), Image.NEAREST).save(path)


# the car's nose on the title: the part of the car's matte left of this column
# (the front wheel, whose rim the intro's emblem lands on, starts right of it)
NOSE_X1 = 130


def nose_mask():
    """the title car's nose as a 256x224 bool mask: the car's matte (rendered
    at 256x224 beside the picture by scene_title.py) more than half covered,
    left of NOSE_X1. Every pixel in it is quantised without dither."""
    path = RENDERS / "title_render_carmask.png"
    if not path.exists():
        raise SystemExit(f"{path.name} is missing: re-render the title (make_all.sh --render)")
    matte = Image.open(path).convert("L")
    if matte.size != (256, 224):
        raise SystemExit(f"{path.name}: {matte.size}, expected the 256x224 matte")
    m = np.asarray(matte) > 127
    m[:, NOSE_X1:] = False
    return m


def wheel_kept(idx, pal):
    """The intro lands its emblem on the front wheel's rim exactly where
    tools/fgt/intro_fx.py puts it (WHEEL_CX / WHEEL_CY, a pixel corner, and
    WHEEL_RX / WHEEL_RY), and tests/test_forge_gt_intro.py measures the rim from this
    picture: the box of pixels whose 5-bit channels sum above 45 under the
    flank. The rim's anti-aliased top and bottom pixels sit near that line,
    so a palette split can drop one and move the measured centre half a
    pixel off the corner the emblem's quadrants mirror about. Refuse it."""
    sys.path.insert(0, str(HERE.parents[2] / "tools" / "fgt"))
    import intro_fx   # noqa: E402
    p = (quantize.preview(idx, pal).astype(int) >> 3)[100:160, 120:170].sum(axis=2)
    ys, xs = np.nonzero(p > 45)
    keep = (xs >= 10) & (xs <= 38)
    ys, xs = ys[keep] + 100, xs[keep] + 120
    cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    rx, ry = (xs.max() - xs.min() + 1) / 2, (ys.max() - ys.min() + 1) / 2
    # (the tool's radii are mid-stroke; the measured box is the outer edge)
    return (abs(cx - intro_fx.WHEEL_CX) <= 0.5 and cy == intro_fx.WHEEL_CY
            and rx == intro_fx.WHEEL_RX + 0.5 and ry == intro_fx.WHEEL_RY + 0.5)


def do_title():
    a = grade(load("title"), bright=1.04, contrast=1.10, sat=1.25, sharpen=70)
    touched = logo.draw(a, top=7)
    text3 = [uipal.TEXT[1], uipal.TEXT[2], uipal.TEXT[3]]
    idx, pal, _ = quantize.quantize_best(
        a, range(8), [44, 52, 60, 68], fixed={0: text3}, backdrop=BACKDROP, pin=touched,
        pin_colours=text3 + logo.LOGO_COLOURS, dither_span=0.085, edge_limit=0.045, max_tiles=896,
        flat=nose_mask(), accept=wheel_kept)
    quantize.save_screen(idx, pal, SRC / "title.png")
    return a, quantize.preview(idx, pal)


def do_backdrop(name):
    params = {
        "home": dict(bright=0.80, contrast=0.96, sat=1.05, sharpen=60),
        "shop": dict(bright=0.72, contrast=0.96, sat=1.0, sharpen=60),
        "event": dict(bright=0.74, contrast=0.98, sat=1.10, sharpen=60),
    }[name]
    a = grade(load(name), **params)
    if name == "event":
        a = calm_rows(a, 128, 20, fade_to=0.62)
    else:
        if name == "shop":
            # the lamp pools spill right of the lift; let the light die away
            # before the plain wall starts, so the calm area has no hot floor
            x = np.arange(256, dtype=np.float64)
            t = np.clip((x - 104.0) / (160.0 - 104.0), 0.0, 1.0)
            fall = 1.0 - 0.42 * t * t * (3 - 2 * t)
            a = np.clip(np.round(a * fall[None, :, None]), 0, 255).astype(np.uint8)
        a = calm_columns(a, 160, 12)
    idx, pal, _ = quantize.quantize_best(a, range(2, 8), [36, 44, 52], backdrop=BACKDROP, dither_span=0.07,
                                         edge_limit=0.04, max_tiles=640)
    quantize.save_screen(idx, pal, SRC / f"{name}.png", reserve_ui=True)
    return a, quantize.preview(idx, pal)


def main() -> int:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = ["title", "home", "shop", "event"] if which == "all" else [which]
    SHEETS.mkdir(exist_ok=True)
    for n in names:
        if not (RENDERS / f"{n}_render.png").exists():
            print(f"  {n}: no render yet, skipped")
            continue
        print(f"  {n}:")
        before, after = do_title() if n == "title" else do_backdrop(n)
        side_by_side(before, after, SHEETS / f"{n}_preview.png")
        print(f"    wrote src/{n}.png and sheets/{n}_preview.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
