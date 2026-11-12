#!/usr/bin/env python3
"""sheets_show.py — SUPERFORGE GT showroom turntable: the pictures to judge it by.

    python sheets_show.py

Reads frames/show_car<m>.png and show_meta.json beside this script, the two
backdrops (art/fgt/ui/src/home.png, shop.png) and the race tier-0 strips
(art/fgt/cars/frames/car<m>_t0.png, for the before/after). Writes preview/:

    contact.png / contact_1x.png   all eight cars at eight angles (3x / 1x)
    all_frames.png                 every frame of every car, 2x (does it hop?)
    stage_car<m>_1x.png / _3x.png  the car ON THE REAL BACKDROPS: home (top two
                                   rows) and shop (bottom two), turntable
                                   positions a = 0, 8, 16, 24, 32 and the
                                   flipped 40, 48, 56, the menu's three panel
                                   rectangles drawn in        (m = 0, 4, 6)
    stage_zoom_car<m>.png          the same, cropped to the car's part of the
                                   screen, 3x
    before_after_home.png / _shop.png   the tier-0 race frame at the old ground
                                   point against this set at the new one, 3x
    frame_check.txt                every model x all 64 turntable positions
                                   against the menu's free area and panels

Exits non-zero if any car pixel of any position enters a panel or leaves the
free area.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import show_const as SC  # noqa: E402

UI = SC.CARS.parent / "ui" / "src"
OUT = HERE / "preview"
N = SC.N_ANGLES
BW, BH = SC.BOX_W, SC.BOX_H
INK = (236, 236, 236)
GREY = (96, 100, 116)

# the menu (game/forge_gt/scenes/menu.asm): rectangles the car must not enter,
# inclusive pixel bounds, and the area it must stay inside
PANELS = {"list": (112, 40, 255, 167), "detail": (0, 168, 255, 223), "title": (8, 8, 111, 31)}
FREE = (8, 36, 108, 166)
OLD_SCREEN = (68, 156)                 # where the menu put the tier-0 frame
OLD_ANCHOR = (32, 31)                  # tier 0's anchor
STAGE_TURNS = [0, 8, 16, 24, 32, 40, 48, 56]
STAGE_MODELS = [0, 4, 6]


def names():
    return [m["name"] for m in json.loads((SC.CARS / "paints.json").read_text())["models"]]


def meta():
    return json.loads((HERE / "show_meta.json").read_text())


def frames_of(path):
    im = Image.open(path).convert("RGBA")
    return [im.crop((a * BW, 0, (a + 1) * BW, BH)) for a in range(N)]


def turn_frame(frames, k):
    """Turntable position k = 0..63 -> the sprite the engine shows: frame k,
    or frame 64 - k drawn H-flipped."""
    k %= 64
    if k < N:
        return frames[k]
    return frames[64 - k].transpose(Image.FLIP_LEFT_RIGHT)


def place(canvas, sprite, ground, anchor):
    """Draw the box with its anchor on the ground point (the flipped box sits
    at the same place: the anchor is the box's centre seam)."""
    canvas.alpha_composite(sprite, (ground[0] - anchor[0], ground[1] - anchor[1]))


def backdrop(name):
    return Image.open(UI / f"{name}.png").convert("RGBA")


def with_panels(bg):
    """The backdrop with the menu's panel rectangles tinted and outlined."""
    tint = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(tint)
    for (x0, y0, x1, y1) in PANELS.values():
        d.rectangle((x0, y0, x1, y1), fill=(0, 0, 0, 120), outline=(255, 220, 60, 255))
    out = bg.copy()
    out.alpha_composite(tint)
    return out


def up(im, k):
    return im.resize((im.size[0] * k, im.size[1] * k), Image.NEAREST)


def contact(all_frames, nm):
    angles = [0, 4, 8, 12, 16, 20, 26, 32]
    lab = 78
    sheet = Image.new("RGBA", (lab + len(angles) * BW, 12 + SC.N_MODELS * BH), GREY + (255,))
    d = ImageDraw.Draw(sheet)
    for c, a in enumerate(angles):
        d.text((lab + c * BW + 22, 1), f"a={a}", fill=INK)
    for m in range(SC.N_MODELS):
        d.text((2, 12 + m * BH + 18), nm[m], fill=INK)
        for c, a in enumerate(angles):
            sheet.alpha_composite(all_frames[m][a], (lab + c * BW, 12 + m * BH))
    sheet.convert("RGB").save(OUT / "contact_1x.png")
    big = Image.new("RGBA", (lab + len(angles) * BW * 3, 12 + SC.N_MODELS * BH * 3), GREY + (255,))
    d = ImageDraw.Draw(big)
    for c, a in enumerate(angles):
        d.text((lab + c * BW * 3 + 80, 1), f"a = {a}", fill=INK)
    for m in range(SC.N_MODELS):
        d.text((2, 12 + m * BH * 3 + 66), nm[m], fill=INK)
        for c, a in enumerate(angles):
            big.alpha_composite(up(all_frames[m][a], 3), (lab + c * BW * 3, 12 + m * BH * 3))
    big.convert("RGB").save(OUT / "contact.png")


def all_frames_sheet(all_frames, mt):
    k = 2
    sheet = Image.new("RGBA", (N * BW * k, SC.N_MODELS * BH * k), GREY + (255,))
    d = ImageDraw.Draw(sheet)
    for m in range(SC.N_MODELS):
        for a in range(N):
            sheet.alpha_composite(up(all_frames[m][a], k), (a * BW * k, m * BH * k))
            # the anchor: a tick on the seam, on the ground row
            x, y = (a * BW + mt["anchor_x"]) * k, (m * BH + mt["anchor_y"]) * k
            d.line((x, m * BH * k, x, m * BH * k + 5), fill=(255, 60, 60, 255))
            d.line((a * BW * k, y + k // 2, a * BW * k + 5, y + k // 2), fill=(255, 60, 60, 255))
    sheet.convert("RGB").save(OUT / "all_frames.png")


def stage(frames, mt, m):
    """4 columns x 4 rows of full 256 x 224 pictures: home twice, shop twice."""
    W, H = SC.PICTURE_W, SC.PICTURE_H
    sheet = Image.new("RGBA", (4 * W, 4 * H), (0, 0, 0, 255))
    zoom_box = (0, 80, 144, 176)                      # the car's part of the screen
    zw, zh = zoom_box[2] - zoom_box[0], zoom_box[3] - zoom_box[1]
    zoom = Image.new("RGBA", (4 * zw, 4 * zh), (0, 0, 0, 255))
    for b, room in enumerate(("home", "shop")):
        bg = with_panels(backdrop(room))
        ground = tuple(mt["screen"][room])
        for i, k in enumerate(STAGE_TURNS):
            pic = bg.copy()
            place(pic, turn_frame(frames, k), ground, (mt["anchor_x"], mt["anchor_y"]))
            col, row = i % 4, b * 2 + i // 4
            sheet.alpha_composite(pic, (col * W, row * H))
            zoom.alpha_composite(pic.crop(zoom_box), (col * zw, row * zh))
    sheet.convert("RGB").save(OUT / f"stage_car{m}_1x.png")
    up(sheet, 3).convert("RGB").save(OUT / f"stage_car{m}_3x.png")
    up(zoom, 3).convert("RGB").save(OUT / f"stage_zoom_car{m}.png")


def before_after(room, new, old, mt, models=(0, 6)):
    """Rows: for each model, BEFORE (tier-0 race frame at the old ground point)
    then AFTER (this set at the new one). Columns: turntable 0, 8, 16, 24."""
    box = (0, 72, 144, 180)
    zw, zh = box[2] - box[0], box[3] - box[1]
    turns = [0, 8, 16, 24, 48]
    k = 3
    lab = 14
    sheet = Image.new("RGBA", (len(turns) * zw * k, len(models) * 2 * (zh * k + lab)), (20, 20, 24, 255))
    d = ImageDraw.Draw(sheet)
    bg = with_panels(backdrop(room))
    row = 0
    for m in models:
        for which in ("before", "after"):
            y0 = row * (zh * k + lab)
            if which == "before":
                text = (f"BEFORE  car {m}: race tier-0 frames ({SC.RACE_T0_DEPRESSION_DEG} deg above), "
                        f"ground point {OLD_SCREEN}")
            else:
                text = (f"AFTER   car {m}: showroom set ({mt['depression_deg']} deg above), "
                        f"ground point {tuple(mt['screen'][room])}")
            d.text((4, y0 + 2), text + f"   [{room}]   turntable 0, 8, 16, 24, 48", fill=INK)
            for c, t in enumerate(turns):
                pic = bg.copy()
                if which == "before":
                    place(pic, turn_frame(old[m], t), OLD_SCREEN, OLD_ANCHOR)
                else:
                    place(pic, turn_frame(new[m], t), tuple(mt["screen"][room]),
                          (mt["anchor_x"], mt["anchor_y"]))
                sheet.alpha_composite(up(pic.crop(box), k), (c * zw * k, y0 + lab))
            row += 1
    sheet.convert("RGB").save(OUT / f"before_after_{room}.png")


def frame_check(all_frames, mt):
    """Every model, all 64 turntable positions, both rooms: the opaque pixels'
    screen extent against the free area and the three panels."""
    lines, bad = [], 0
    ax, ay = mt["anchor_x"], mt["anchor_y"]
    for room in ("home", "shop"):
        gx, gy = mt["screen"][room]
        lo = [999, 999]
        hi = [-999, -999]
        for m in range(SC.N_MODELS):
            for k in range(64):
                fr = turn_frame(all_frames[m], k)
                x0, y0, x1, y1 = fr.getchannel("A").getbbox()
                sx0, sy0 = gx - ax + x0, gy - ay + y0
                sx1, sy1 = gx - ax + x1 - 1, gy - ay + y1 - 1
                lo = [min(lo[0], sx0), min(lo[1], sy0)]
                hi = [max(hi[0], sx1), max(hi[1], sy1)]
                if sx0 < FREE[0] or sy0 < FREE[1] or sx1 > FREE[2] or sy1 > FREE[3]:
                    bad += 1
                    lines.append(f"  OUT   {room} car{m} turn {k}: x {sx0}..{sx1}, y {sy0}..{sy1}")
                for pn, (px0, py0, px1, py1) in PANELS.items():
                    if sx0 <= px1 and sx1 >= px0 and sy0 <= py1 and sy1 >= py0:
                        bad += 1
                        lines.append(f"  PANEL {room} car{m} turn {k} enters '{pn}'")
        lines.insert(0 if room == "home" else len(lines), "")
        lines.append(f"{room}: ground point ({gx}, {gy}); over 8 models x 64 positions the cars cover "
                     f"x {lo[0]}..{hi[0]}, y {lo[1]}..{hi[1]}")
        lines.append(f"      free area x {FREE[0]}..{FREE[2]}, y {FREE[1]}..{FREE[3]}: spare "
                     f"left {lo[0] - FREE[0]}, right {FREE[2] - hi[0]}, top {lo[1] - FREE[1]}, "
                     f"bottom {FREE[3] - hi[1]} px")
    lines.append("")
    lines.append("RESULT: " + ("clear — no pixel of any car at any position enters a panel or leaves "
                               "the free area" if not bad else f"{bad} VIOLATIONS"))
    text = "\n".join(l for l in lines if l is not None).strip() + "\n"
    (OUT / "frame_check.txt").write_text(text)
    print(text, end="")
    return bad


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    mt = meta()
    nm = names()
    new = [frames_of(HERE / "frames" / f"show_car{m}.png") for m in range(SC.N_MODELS)]
    old = [frames_of(SC.CARS / "frames" / f"car{m}_t0.png") for m in range(SC.N_MODELS)]
    contact(new, nm)
    all_frames_sheet(new, mt)
    for m in STAGE_MODELS:
        stage(new[m], mt, m)
    for room in ("home", "shop"):
        before_after(room, new, old, mt)
    return 1 if frame_check(new, mt) else 0


if __name__ == "__main__":
    sys.exit(main())
