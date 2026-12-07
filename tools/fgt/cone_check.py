#!/usr/bin/env python3
"""cone_check.py — SUPERFORGE GT: can a line of cones be crossed without a knock?

    python3 tools/fgt/cone_check.py [ASSETDIR] [-t 6] [--speed 6.5] [--json OUT]

The race knocks a cone down by the rule in engine/features/fgt_floor/
fgt_cones.asm (fgtn_tick_far), once a race tick, at the car's position after
its step:

  * the gate: the cell under the car's centre is a cone (surface 9) or a cell
    the converter marked as touching one (10, tools/fgt/tracks_convert.py
    mark_cone_near); otherwise nothing is read;
  * three points: the centre and 5 texels to the car's left and right — the
    right vector of the heading's nearest sixteenth (fgtn_side, restated
    here as SIDE); a point on a cone cell knocks it. A car under 3.25
    texels a tick reads the two side points on every other tick only.

A car moves up to its top speed a tick (6.225 texels at the highest level,
gen_game_data.vmax), so the rule samples a path, it does not sweep it. This
tool measures what that leaves: every LINK of the layout's cones — two cone
cells that touch, by an edge or a corner, or stand one cell apart: the cells
of a cone wall — is crossed by straight paths at 48 headings, 11 places along the link, 8 phases
of the step and each `--speed`, from 20 texels before the link to 20 past
it; a crossing with no knock on any tick is a MISS. Paths within 15 degrees of the link's own direction are not crossings
(a car running along a wall is on its cones' own cells for many ticks).

Reads the converted floor (fgt_track<t>_map.bin, _flags.bin): the bytes the
ROM is built from. Prints the links, the crossings tried and the misses;
exits 1 if any crossing was missed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
S_CONE, S_CNEAR = 9, 10
SIDE_TEXELS = 5
# fgt_cones.asm fgtn_side: the car's right, by its heading's sixteenth (0
# north, clockwise; x east, y south)
SIDE = [(5, 0), (5, 2), (4, 4), (2, 5), (0, 5), (-2, 5), (-4, 4), (-5, 2),
        (-5, 0), (-5, -2), (-4, -4), (-2, -5), (0, -5), (2, -5), (4, -4), (5, -2)]
assert all((round(SIDE_TEXELS * math.cos(k * math.pi / 8)), round(SIDE_TEXELS * math.sin(k * math.pi / 8))) == SIDE[k]
           for k in range(16)), "SIDE is not round(5 cos), round(5 sin)"
TOP_SPEED = 6.225          # texels a tick: gen_game_data.vmax(15)
SIDE_FAST = 3.25           # fgt_cones.asm FGTN_FAST: under it the side points are
                           # read every other tick (the race's tick count's parity)
HEADINGS = 48
PLACES = 11
PHASES = 8
REACH = 20.0               # texels of path either side of the crossing point
GRAZE_DEG = 15.0


def load(assets: Path, t: int):
    mp = np.frombuffer((assets / f"fgt_track{t}_map.bin").read_bytes(), dtype=np.uint8).reshape(512, 512)
    fl = np.frombuffer((assets / f"fgt_track{t}_flags.bin").read_bytes(), dtype=np.uint8)
    return fl[mp]


def knocks(surf: np.ndarray, x: np.ndarray, y: np.ndarray, sixteenth: int, sides: bool = True) -> np.ndarray:
    """The kernel's rule at integer texel positions (x, y): True where a cone
    is knocked on that tick. `sides`: the side points are read this tick (a
    car under SIDE_FAST reads them every other tick)."""
    xi = np.floor(x).astype(np.int64) & 4095
    yi = np.floor(y).astype(np.int64) & 4095
    c = surf[yi >> 3, xi >> 3]
    gate = c >= S_CONE
    hit = c == S_CONE
    dx, dy = SIDE[sixteenth]
    for sg in (1, -1) if sides else ():
        hit |= surf[((yi + sg * dy) & 4095) >> 3, ((xi + sg * dx) & 4095) >> 3] == S_CONE
    return gate & hit


# the cells of a cone wall: two cones that touch by an edge or a corner, or
# stand with ONE cell between them (the airport's walls are every other cell
# along a run of the grid: art/fgt/tracks/airport_cones.py). Half the plane,
# so a pair is one link.
LINK_STEPS = ((1, 0), (0, 1), (1, 1), (1, -1),
              (2, 0), (0, 2), (2, 1), (2, -1), (1, 2), (1, -2), (2, 2), (2, -2))


def links(surf: np.ndarray, steps=LINK_STEPS):
    """Every pair of cone cells within two cells of each other on both axes
    (touching, or one cell apart): (ax, ay, bx, by) cell coordinates. A pair
    two apart with a third cone touching both (a filled gap, an elbow) is
    not a link of its own: the two shorter links cover it."""
    cone = surf == S_CONE
    out = []
    for dx, dy in steps:
        other = np.roll(np.roll(cone, -dy, axis=0), -dx, axis=1)
        both = cone & other
        if max(abs(dx), abs(dy)) == 2:
            # a cone in between (touching both ends)?
            mid = np.zeros_like(cone)
            for mx in range(min(0, dx), max(0, dx) + 1):
                for my in range(min(0, dy), max(0, dy) + 1):
                    if (mx, my) in ((0, 0), (dx, dy)):
                        continue
                    if max(abs(mx), abs(my)) <= 1 and max(abs(dx - mx), abs(dy - my)) <= 1:
                        mid |= np.roll(np.roll(cone, -my, axis=0), -mx, axis=1)
            both &= ~mid
        ys, xs = np.nonzero(both)
        out += [(int(x), int(y), int(x) + dx, int(y) + dy) for x, y in zip(xs, ys)]
    return out


def check(surf: np.ndarray, speeds) -> dict:
    lk = links(surf)
    res = dict(cones=int((surf == S_CONE).sum()), near=int((surf == S_CNEAR).sum()),
               links=len(lk), crossings=0, misses=0, miss_list=[], speeds=list(speeds))
    if not lk:
        return res
    L = np.array(lk, dtype=np.float64)
    ax, ay = L[:, 0] * 8 + 4, L[:, 1] * 8 + 4
    bx, by = L[:, 2] * 8 + 4, L[:, 3] * 8 + 4
    lang = np.arctan2(by - ay, bx - ax)
    place = np.linspace(0.0, 1.0, PLACES)
    for hi in range(HEADINGS):
        th = hi * 2 * math.pi / HEADINGS            # 0 north, clockwise
        fx, fy = math.sin(th), -math.cos(th)
        sixteenth = int(round(th / (math.pi / 8))) % 16
        path_ang = math.atan2(fy, fx)
        d = np.abs(((lang - path_ang + math.pi / 2) % math.pi) - math.pi / 2)   # 0..90 deg between them
        ok = d >= math.radians(GRAZE_DEG)
        if not ok.any():
            continue
        for sp in speeds:
            for ph in range(PHASES):
                off = sp * ph / PHASES
                # [link, place]: the crossing point; then per tick
                cx = ax[ok, None] + (bx - ax)[ok, None] * place[None, :]
                cy = ay[ok, None] + (by - ay)[ok, None] * place[None, :]
                nk = int(math.ceil(REACH / sp))
                # a slow car's side points are read on every other tick: both
                # parities of the tick count are tried, and a crossing is
                # missed if either misses it
                hit = np.ones(cx.shape, dtype=bool)
                for parity in ((0, 1) if sp < SIDE_FAST else (None,)):
                    h = np.zeros(cx.shape, dtype=bool)
                    for k in range(-nk, nk + 1):
                        s = off + k * sp
                        h |= knocks(surf, cx + fx * s, cy + fy * s, sixteenth,
                                    sides=parity is None or (k & 1) == parity)
                    hit &= h
                res["crossings"] += int(hit.size)
                miss = ~hit
                n = int(miss.sum())
                if n:
                    res["misses"] += n
                    if len(res["miss_list"]) < 40:
                        idx = np.nonzero(ok)[0]
                        for i, j in zip(*np.nonzero(miss)):
                            if len(res["miss_list"]) >= 40:
                                break
                            res["miss_list"].append(dict(
                                link=lk[int(idx[i])], heading=hi * 360.0 / HEADINGS, speed=sp,
                                at=(float(cx[i, j]), float(cy[i, j])), phase=ph))
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("assets", nargs="?", default=str(ROOT / "build" / "assets" / "fgt"))
    ap.add_argument("-t", "--track", type=int, default=6)
    ap.add_argument("--speed", type=float, action="append",
                    help="texels a tick (repeatable; default 1, 2.5, 4, 5.5, 6.5)")
    ap.add_argument("--json")
    a = ap.parse_args()
    speeds = a.speed or [1.0, 2.5, 4.0, 5.5, 6.5]
    surf = load(Path(a.assets), a.track)
    res = check(surf, speeds)
    print(f"track {a.track}: {res['cones']} cones, {res['near']} cells marked beside one, "
          f"{res['links']} links; {res['crossings']} crossings at speeds {speeds}: "
          f"{res['misses']} missed")
    for m in res["miss_list"][:12]:
        print("  MISS", m)
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1))
    return 1 if res["misses"] else 0


if __name__ == "__main__":
    sys.exit(main())
