#!/usr/bin/env python3
"""sheets.py — SUPERFORGE GT cars: contact sheets, the line-up, the anchors.

    python art/fgt/cars/sheets.py [--models 0,2,5]

Writes, from the checked-in indexed strips:

    anchors.json          the per-tier ground-anchor pixel (from rig_const.py)
    sheet_car<m>.png      every tier x all 33 angles, on mid-grey and on asphalt,
                          at 2x, with the anchor pixel ticked in the margin
    lineup.png            all eight at tier 0, a = 0, 8, 16, 24, at 3x
    show_sheet.png        the eight showroom stills at 2x
    fx_sheet.png          the four effects, four frames each, at 6x
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_const as RC  # noqa: E402

G = RC.G
GREY = (128, 128, 128)
ASPHALT = (74, 74, 82)
INK = (236, 236, 236)
N = RC.N_ANGLES


def names():
    return [m["name"] for m in json.loads((HERE / "paints.json").read_text())["models"]]


def write_anchors():
    doc = {
        "about": "SUPERFORGE GT car sprites: where the ground point under the car's "
                 "centre sits in each tier's box. anchor_x is the box centre line "
                 "(the car is symmetric about the seam left of that pixel column); "
                 "anchor_y is the pixel row holding the ground point. Draw a frame "
                 "at (ground_x - anchor_x, ground_y - anchor_y). Written by sheets.py "
                 "from rig_const.py.",
        "tiers": [],
    }
    for t, (bw, bh, body) in enumerate(RC.TIERS):
        ax, ay = RC.anchor(t)
        doc["tiers"].append({
            "tier": t, "box_w": bw, "box_h": bh, "body_px": body,
            "anchor_x": ax, "anchor_y": ay,
            "depression_deg": round(G.render_depression_deg(t), 2),
            "distance_texels": round(G.tier_distance(t), 1),
            "px_per_texel": round(body / G.CAR_W, 4),
        })
    (HERE / "anchors.json").write_text(json.dumps(doc, indent=1) + "\n")


def frame(strip, bw, a):
    return strip.crop((a * bw, 0, (a + 1) * bw, strip.height))


def sheet(m, name):
    strips = [Image.open(HERE / "frames" / f"car{m}_t{t}.png").convert("RGBA")
              for t in range(RC.N_TIERS)]
    cell_w = max(bw for bw, _, _ in RC.TIERS)
    gut_l, gut_t = 22, 12
    rows_h = sum(bh for _, bh, _ in RC.TIERS)
    half_h = gut_t + rows_h
    W, H = gut_l + cell_w * N, half_h * 2 + 14
    im = Image.new("RGB", (W, H), GREY)
    d = ImageDraw.Draw(im)
    for hi, bg in enumerate((GREY, ASPHALT)):
        y0 = hi * half_h
        d.rectangle([0, y0, W, y0 + half_h + (14 if hi else 0)], fill=bg)
        for a in range(N):
            d.text((gut_l + a * cell_w + cell_w // 2 - 6, y0 + 1), f"{a}", fill=INK)
        y = y0 + gut_t
        for t, (bw, bh, _) in enumerate(RC.TIERS):
            d.text((2, y + bh // 2 - 5), f"t{t}", fill=INK)
            ax, ay = RC.anchor(t)
            for a in range(N):
                x = gut_l + a * cell_w + (cell_w - bw) // 2
                fr = frame(strips[t], bw, a)
                im.paste(fr, (x, y), fr)
            d.line([gut_l - 4, y + ay, gut_l - 1, y + ay], fill=(255, 64, 64))
            y += bh
    d.text((gut_l, H - 12), f"car{m}  {name}   rows = size tiers, columns = view angle a   "
           f"red tick = anchor row", fill=INK)
    im = im.resize((W * 2, H * 2), Image.NEAREST)
    im.save(HERE / f"sheet_car{m}.png", optimize=True)


def lineup(models, nm):
    bw, bh, _ = RC.TIERS[0]
    angles = [0, 8, 16, 24]
    cols = 2
    rows = (len(models) + 1) // cols
    cw, ch = bw * len(angles) + 8, bh + 12
    im = Image.new("RGB", (cw * cols, ch * rows), ASPHALT)
    d = ImageDraw.Draw(im)
    for i, m in enumerate(models):
        strip = Image.open(HERE / "frames" / f"car{m}_t0.png").convert("RGBA")
        x0, y0 = (i % cols) * cw, (i // cols) * ch
        d.text((x0 + 4, y0 + 1), f"{m}  {nm[m]}", fill=INK)
        for k, a in enumerate(angles):
            fr = frame(strip, bw, a)
            im.paste(fr, (x0 + 4 + k * bw, y0 + 12), fr)
    im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
    im.save(HERE / "lineup.png", optimize=True)


def show_sheet(models, nm):
    cols = 2
    rows = (len(models) + 1) // cols
    cw, ch = RC.SHOW_W + 8, RC.SHOW_H + 14
    im = Image.new("RGB", (cw * cols, ch * rows), (40, 44, 60))
    d = ImageDraw.Draw(im)
    for i, m in enumerate(models):
        p = HERE / "show" / f"car{m}_show.png"
        if not p.is_file():
            continue
        s = Image.open(p).convert("RGBA")
        x0, y0 = (i % cols) * cw, (i // cols) * ch
        d.text((x0 + 4, y0 + 1), f"{m}  {nm[m]}", fill=INK)
        im.paste(s, (x0 + 4, y0 + 12), s)
    im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    im.save(HERE / "show_sheet.png", optimize=True)


def fx_sheet():
    fx = ["flame", "smoke", "dust", "sparks"]
    if not all((HERE / "frames" / f"fx_{n}.png").is_file() for n in fx):
        return
    bgs = [ASPHALT, (48, 112, 56), GREY]
    im = Image.new("RGB", (len(bgs) * 68, len(fx) * 18 + 2), (16, 16, 16))
    for c, bg in enumerate(bgs):
        for r, n in enumerate(fx):
            s = Image.open(HERE / "frames" / f"fx_{n}.png").convert("RGBA")
            cell = Image.new("RGB", (64, 16), bg)
            cell.paste(s, (0, 0), s)
            im.paste(cell, (2 + c * 68, 2 + r * 18))
    im = im.resize((im.width * 6, im.height * 6), Image.NEAREST)
    im.save(HERE / "fx_sheet.png", optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=",".join(str(m) for m in range(RC.N_MODELS)))
    a = ap.parse_args()
    models = [int(x) for x in a.models.split(",")]
    nm = names()
    write_anchors()
    for m in models:
        sheet(m, nm[m])
        if m == RC.SEAT_MODEL:          # its set R: the driver in the car's right seat
            sheet(RC.tag(m, "R"), nm[m] + " (driver in the right seat)")
    lineup(models, nm)
    show_sheet(models, nm)
    fx_sheet()
    print(f"sheets: anchors.json, {len(models)} contact sheets, lineup.png, show_sheet.png, fx_sheet.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
