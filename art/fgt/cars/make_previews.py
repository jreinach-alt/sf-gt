#!/usr/bin/env python3
"""make_previews.py — SUPERFORGE GT cars: the sprites in the race frame.

    python art/fgt/cars/make_previews.py

Renders the in-game view with tools/fgt/preview.py (the same camera the engine
uses) over a flat test floor made here — a straight road with kerbs, a centre
line and two-tone grass — and composites car sprites into it:

  * the player's car, tier 0, with its ground anchor on (128, CAR_LINE);
  * opponents placed in the WORLD (on the road), each projected through the
    camera to its ground point, drawn from the tier geometry.tier_for() picks
    for its distance and at the view angle its heading and bearing give, some
    wearing the alternative paints. Composite a puts one car at each tier's
    exact distance.

The sprites are pasted at their per-tier anchor (anchors.json), not through
preview.py's --car option, which assumes the anchor is always box_h - 4.

Writes preview_a.png, preview_b.png, preview_c.png (3x) and their _1x twins.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_const as RC  # noqa: E402
sys.path.insert(0, str(RC.REPO / "tools" / "fgt"))
import preview as PV  # noqa: E402

G = RC.G
PAINTS = json.loads((HERE / "paints.json").read_text())


def bgr(c):
    return (c[2] >> 3) << 10 | (c[1] >> 3) << 5 | (c[0] >> 3)


def test_floor():
    """A straight north-south road through x = 2048: 6 tiles of asphalt, a
    dashed centre line, red-and-white kerbs, checkered grass, one start line."""
    cols = {48: (74, 74, 82), 49: (82, 82, 90), 50: (232, 232, 224), 51: (200, 40, 40),
            52: (232, 232, 232), 53: (56, 128, 56), 54: (48, 112, 52), 55: (24, 24, 32)}
    cgram = np.zeros(256, np.uint16)
    for i, c in cols.items():
        cgram[i] = bgr(c)
    tiles = np.zeros((256, 8, 8), np.uint8)
    tiles[0] = 53                                   # grass A
    tiles[1] = 54                                   # grass B
    tiles[2] = 48                                   # asphalt
    tiles[2, ::4, ::4] = 49
    tiles[3] = tiles[2]
    tiles[3, :, 7] = 50                             # centre line, left half
    tiles[4] = tiles[2]
    tiles[4, :, 0] = 50                             # centre line, right half
    tiles[5] = 51                                   # kerb red
    tiles[6] = 52                                   # kerb white
    tiles[7] = 52                                   # start line: checks
    tiles[7, :4, :4] = 55
    tiles[7, 4:, 4:] = 55
    tiles[8] = tiles[2]
    tiles[8, :, 0] = 50                             # road edge line, left
    tiles[9] = tiles[2]
    tiles[9, :, 7] = 50                             # road edge line, right
    ty, tx = np.mgrid[0:512, 0:512]
    m = np.where(((tx // 4) + (ty // 4)) % 2 == 0, 0, 1).astype(np.uint8)
    road = (tx >= 253) & (tx <= 258)
    m[road] = 2
    m[tx == 253] = 8
    m[tx == 258] = 9
    dash = (ty % 6) < 3
    m[(tx == 255) & dash] = 3
    m[(tx == 256) & dash] = 4
    kerb = (tx == 252) | (tx == 259)
    m[kerb & (ty % 2 == 0)] = 5
    m[kerb & (ty % 2 == 1)] = 6
    m[road & (ty == 240)] = 7
    return m, tiles, cgram


def sprite(model, tier, a, paint=None):
    """RGBA frame for view angle a in -32..32 (negative = mirrored)."""
    bw, bh, _ = RC.TIERS[tier]
    im = Image.open(HERE / "frames" / f"car{model}_t{tier}.png")
    fr = np.asarray(im.crop((abs(a) * bw, 0, (abs(a) + 1) * bw, bh)))
    pal = [(0, 0, 0)] + [tuple(c) for c in (paint or PAINTS["models"][model]["ramp"])]
    pal += [tuple(PAINTS["shared"][str(i)]) for i in range(6, 16)]
    rgba = np.zeros((bh, bw, 4), np.uint8)
    rgba[..., :3] = np.array(pal, np.uint8)[fr]
    rgba[..., 3] = np.where(fr > 0, 255, 0)
    out = Image.fromarray(rgba, "RGBA")
    return out.transpose(Image.FLIP_LEFT_RIGHT) if a < 0 else out


def put(img, spr, gx, gy, tier):
    # anchor_x is the box centre line, so a mirrored frame pins the same way
    ax, ay = RC.anchor(tier)
    img.paste(spr, (int(round(gx)) - ax, int(round(gy)) - ay), spr)


def view_angle(car_heading, cam_heading, bearing):
    """The stored frame for a car pointing car_heading (degrees, clockwise from
    north) seen by a camera pointing cam_heading, the car `bearing` degrees to
    the right of the camera axis. Returns a in -32..32; negative = H-flipped."""
    rel = (car_heading - cam_heading - bearing + 180.0) % 360.0 - 180.0
    return max(-32, min(32, int(round(rel / RC.ANGLE_STEP_DEG))))


def compose(floor, cam_heading, player, opponents, out, px=2060.0, py=2048.0):
    """player = (model, heading). opponents = [(model, paint index or None,
    world x, world y, heading)]. Every car is drawn where the camera projects
    its ground point, from the size tier its distance selects, at the view
    angle its heading and bearing give."""
    m, tiles, cgram = floor
    img = PV.render(m, tiles, cgram, px, py, cam_heading, backdrop=(104, 160, 224))
    th = math.radians(cam_heading)
    fwd = (math.sin(th), -math.cos(th))
    rgt = (math.cos(th), math.sin(th))
    cx, cy = px - fwd[0] * G.CAR_FWD, py - fwd[1] * G.CAR_FWD
    drawn = []
    for (model, paint, wx, wy, hdg) in opponents:
        dx, dy = wx - cx, wy - cy
        v = dx * fwd[0] + dy * fwd[1]
        u = dx * rgt[0] + dy * rgt[1]
        if v < 44.0 or v > G.FAR_FWD:
            continue
        drawn.append((v, u, model, paint, hdg))
    for (v, u, model, paint, hdg) in sorted(drawn, reverse=True):
        t = G.tier_for(v)
        a = view_angle(hdg, cam_heading, math.degrees(math.atan2(u, v)))
        ramp = PAINTS["alternates"][paint]["ramp"] if paint is not None else None
        put(img, sprite(model, t, a, ramp), 128 + u * G.FOCAL / v, G.line_of(v), t)
    a = view_angle(player[1], cam_heading, 0.0)
    put(img, sprite(player[0], 0, a), 128, G.CAR_LINE, 0)
    img.save(HERE / f"{out}_1x.png")
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(HERE / f"{out}.png")
    print(f"wrote {out}.png")


def main():
    floor = test_floor()
    d = [G.tier_distance(t) - G.CAR_FWD for t in range(RC.N_TIERS)]   # ahead of the player
    L, R = 2036.0, 2060.0                                              # the two lanes
    # a: the starter from behind; one opponent standing at each tier's exact distance
    compose(floor, 0.0, (0, 0.0), [
        (2, None, L, 2048 - d[1], 0), (5, None, R, 2048 - d[2], 0), (3, None, L, 2048 - d[3], 0),
        (1, None, R, 2048 - d[4], 0), (4, None, L, 2048 - d[5], 0), (6, None, R, 2048 - d[6], 0),
    ], "preview_a")
    # b: the player cutting across the road to pass, camera swung with the car
    compose(floor, -12.0, (5, -24.0), [
        (7, None, L - 2, 2048 - 22, -4), (0, 1, R + 2, 2048 - 46, 0), (2, 3, L, 2048 - 78, 0),
        (3, 0, R, 2048 - 118, 0), (6, 6, L, 2048 - 190, 0),
    ], "preview_b", px=2056.0)
    # c: trouble ahead: one car broadside across the lane, one facing the wrong way
    compose(floor, 6.0, (7, 10.0), [
        (3, None, L + 2, 2048 - 20, 96), (4, None, R + 4, 2048 - 44, 196), (1, 5, L - 4, 2048 - 66, -30),
        (5, 2, R, 2048 - 104, 0), (2, 4, L, 2048 - 250, 0),
    ], "preview_c", px=2044.0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
