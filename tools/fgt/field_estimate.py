#!/usr/bin/env python3
"""field_estimate.py — what lap time does a car and a driver make of a circuit?

A point-mass estimate from the game's own tables (tools/fgt/gen_game_data.py)
and each circuit's racing line (build/assets/fgt/fgt_track<t>_path.bin): the
car follows the line's advised corner speeds scaled to its grip and its
driver's corner share, never above the driver's share of its top speed,
pulling with its ACC/TOP row between corners. It is how the events' fields
are DESIGNED (so that a stock car of the event's class, driven cleanly, is
about second fastest); the emulator sweep is what checks them.

    python3 tools/fgt/field_estimate.py            # every event's field
    python3 tools/fgt/field_estimate.py --design   # propose the fields

--design prints a field for each event, to paste into gen_game_data.py's
EVENTS: five rivals at TARGETS (per cent of the stock class car's lap time),
preferring different cars and different drivers, slowest first — the list's
first rival takes the row ahead of the player and its last takes pole.
Nobody but the leader may be closer than CLOSEST, or reach more than PASSABLE
of the stock car's top speed: there is no slipstream in the game, and a car
as fast down the straights cannot be passed, whatever the lap times say (the
first sweep of ROOKIE CUP 1 — a circuit taken flat out — found a "3 % slower"
field the stock car could not get through).
"""
from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import gen_game_data as C  # noqa: E402

ASSETS = ROOT / "build" / "assets" / "fgt"
# the car a player without a tuned garage would bring to each event: the
# cheapest that is not out of its class there
CLASS_CAR = [0, 0, 1, 2, 3, 4, 5, 5, 6, 6, 7, 7]


def path(track: int):
    raw = (ASSETS / f"fgt_track{track}_path.bin").read_bytes()
    return [struct.unpack_from("<HHBBBB", raw, i) for i in range(0, len(raw), 8)]


def lap_time(track: int, levels, corner: float, top: float) -> float:
    """Seconds a lap, flying. `corner` and `top` are the driver's shares."""
    acc, tp, grip, brk, _hnd = [max(0, min(C.LEVELS - 1, v)) for v in levels]
    pts = path(track)
    n = len(pts)
    seg = [math.hypot(((pts[(i + 1) % n][0] - pts[i][0] + 2048) % 4096) - 2048,
                      ((pts[(i + 1) % n][1] - pts[i][1] + 2048) % 4096) - 2048) for i in range(n)]
    vtop = C.vmax(tp) * top
    scale = C.AI_PACE * math.sqrt(C.a_lat(grip) / C.REF_A_LAT) * corner
    # (the line's code: 255 = 8 texels a tick at the reference grip)
    allow = [min(pts[i][3] / 255.0 * 8.0 * scale, vtop) for i in range(n)]
    b = C.brake(brk)
    v = list(allow)
    for _ in range(2):                           # braking: backward
        for i in range(n - 1, -1, -1):
            j = (i + 1) % n
            v[i] = min(v[i], math.sqrt(v[j] ** 2 + 2 * b * seg[i]))
    t, cur = 0.0, min(v)
    for lap in range(2):                         # pulling: forward; time the second lap
        t = 0.0
        for i in range(n):
            j = (i + 1) % n
            band = min(int(cur / C.BAND_W), C.BANDS - 1)
            vm = C.vmax(tp)
            x = (band + 0.5) * C.BAND_W
            a = C.accel0(acc) * (1.0 - min(x / vm, 1.0) ** 2) if x < vm else 0.0
            if band * C.BAND_W < vm:
                a = max(a, 0.10 * C.accel0(acc))
            dt = seg[i] / max(cur, 0.3)
            nxt = min(cur + a * dt, v[j])
            t += seg[i] / max((cur + nxt) / 2, 0.3)
            cur = nxt
    return t / 60.0


def rival_levels(model: int, tune: int):
    return [v + tune * d for v, d in zip(C.CARS[model][6], C.RIVAL_TUNE)]


TARGETS = [-3.0, +2.6, +4.8, +7.2, +10.0]    # the leader, then the cars to be passed
LEADER = (-4.6, -1.8)                        # the window the leader must fall in
CLOSEST = 2.0                                # nobody else quicker than this (per cent slower)
PASSABLE = 0.97                              # ...or faster on the straight than this share
                                             # of the stock class car's top speed


def design() -> int:
    for e, (name, track, _laps, _cls, _prizes, _r) in enumerate(C.EVENTS):
        car = CLASS_CAR[e]
        me = lap_time(track, C.CARS[car][6], 1.0, 1.0)
        mine = C.vmax(C.CARS[car][6][1])
        pool = []
        for m in range(max(0, car - 2), min(len(C.CARS) - 1, car + 1) + 1):
            for tune in range(4):
                lv = rival_levels(m, tune)
                for d, (_dn, corner, top) in enumerate(C.DRIVERS):
                    straight = C.vmax(max(0, min(C.LEVELS - 1, lv[1]))) * top / mine
                    pool.append((100 * (lap_time(track, lv, corner, top) / me - 1), m, tune, d, straight))
        chosen = []
        for k, tgt in enumerate(TARGETS):
            def cost(c, k=k, tgt=tgt):
                gap, m, tune, d, straight = c
                pen = abs(gap - tgt)
                pen += 50 * sum(1 for x in chosen if (x[1], x[2], x[3]) == (m, tune, d))  # never twins
                pen += 1.5 * sum(1 for x in chosen if (x[1], x[2]) == (m, tune))   # different cars
                pen += 0.7 * sum(1 for x in chosen if x[1] == m)
                pen += 4.0 * sum(1 for x in chosen if x[3] == d)                    # different drivers
                pen += 0.4 * tune                                                    # plainer cars first
                if k == 0 and not LEADER[0] <= gap <= LEADER[1]:
                    pen += 50
                if k > 0 and (gap < CLOSEST or straight > PASSABLE):
                    pen += 50
                return pen
            chosen.append(min(pool, key=cost))
        order = sorted(chosen, key=lambda c: -c[0])
        paints = [(e * 3 + i * 5 + 1) % 8 for i in range(5)]
        row = [(m, tune, paints[i], d) for i, (_gap, m, tune, d, _st) in enumerate(order)]
        print(f"    # {name}: " + ", ".join(
            f"{C.CARS[m][0].split()[0]}/t{t} {C.DRIVERS[d][0]} {g:+.1f}% ({100 * st:.0f}% top)"
            for g, m, t, d, st in order))
        print(f"     {row},")
    return 0


def main() -> int:
    if "--design" in sys.argv:
        return design()
    for e, (name, track, laps, _cls, _prizes, rivals) in enumerate(C.EVENTS):
        car = CLASS_CAR[e]
        me = lap_time(track, C.CARS[car][6], 1.0, 1.0)
        out = []
        for m, tune, _paint, d in rivals:
            dn, corner, top = C.DRIVERS[d]
            t = lap_time(track, rival_levels(m, tune), corner, top)
            out.append((t, f"{C.CARS[m][0].split()[0]}/t{tune} {dn}"))
        out.sort()
        place = 1 + sum(1 for t, _ in out if t < me)
        print(f"{name:13s} stock {C.CARS[car][0]:11s} {me:6.1f} s a lap -> about {place}  | "
              + ", ".join(f"{who} {100 * (t / me - 1):+.1f}%" for t, who in out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
