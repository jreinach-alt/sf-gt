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
    python3 tools/fgt/field_estimate.py --design --only 3,9   # ...for some events
    python3 tools/fgt/field_estimate.py --calibrate LOG...    # the per-event corrections,
                                                     # from field_sweep.py --laps output
                                                     # (and --parked: give those last)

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


def lap_time(track: int, levels, corner: float, top: float, line: float = 0.0) -> float:
    """Seconds a lap, flying. `corner` and `top` are the driver's shares;
    `line` its line through a bend (texels toward the inside; - = wide): a
    segment of a bend is that much shorter or longer, by line x curvature,
    blended in as the kernel does (fgt_race.asm fgtr_line). The player is
    estimated on the centre line."""
    acc, tp, grip, brk, _hnd = [max(0, min(C.LEVELS - 1, v)) for v in levels]
    pts = path(track)
    n = len(pts)
    seg = [math.hypot(((pts[(i + 1) % n][0] - pts[i][0] + 2048) % 4096) - 2048,
                      ((pts[(i + 1) % n][1] - pts[i][1] + 2048) % 4096) - 2048) for i in range(n)]
    if line:
        for i in range(n):
            dh = ((pts[(i + 1) % n][2] - pts[i][2] + 128) % 256) - 128      # 256ths, this segment
            t = ((pts[(i + 2) % n][2] - pts[i][2] + 128) % 256) - 128       # across two
            off = line * min(abs(t), C.AI_TURN) / C.AI_TURN
            off = max(-(pts[i][4] - C.AI_MARGIN), min(pts[i][4] - C.AI_MARGIN, off))
            k = abs(dh) * 2 * math.pi / 256 / max(seg[i], 1.0)               # 1/texels
            seg[i] *= max(0.5, 1.0 - off * k)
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


# what the emulator says the estimate misses: per cent added to a rival's
# estimated lap, per EVENT (the leader apart). Measured with `--calibrate` on
# the build before audit-7's remediation (round 3's final fields, round 3's
# sweep driver): the stock car's laps from a `field_sweep.py --laps` sweep of
# all twelve, every rival's from `field_sweep.py --parked 3` (the player
# parked and counted home, so nobody is eased) — the record's §1.2 and §5.
# These are the values the remediation's redesign (STREET CUP 1 and 3, PRO
# TROPHY 3, WORLD GP 1 and 2, GRAND FINAL) started from; the estimate is
# only a start: on NEON HARBOR and PINE RIDGE the measured spread of a field
# was about half the estimate's, and the shipped fields were then set by
# measurement (`--parked`), not by `--design` alone.
EVENT_BIAS: dict = {0: 0.3, 1: 0.3, 2: 0.8, 3: 0.8, 4: 0.9, 5: 0.1, 6: 0.8, 7: 1.0, 8: 1.0,
                    9: 0.8, 10: 2.2, 11: 0.3}
# ...and the same for the stock car (the sweep's driver, with nothing in its way
# — its laps measured against its estimate). On NEON HARBOR it is 5 % quicker
# than the estimate says, so a field designed "3 % quicker" there was slower.
PLAYER_BIAS: dict = {0: -0.7, 1: -2.5, 2: -0.7, 3: -4.9, 4: -0.8, 5: -2.3, 6: -0.9,
                     7: -0.6, 8: -4.6, 9: -0.4, 10: -2.2, 11: -3.5}
# ...and the leader's own (the pole car, holding the inside), from the parked
# runs. Round 3 measured it from RACE laps, where the catch-up eases a leader
# well ahead of the player, got 9-11 % on four events, and designed leaders
# that lapped 5.6-9.4 % quicker than the stock car (audit-7 A7-6); parked, the
# same cars measure 1-6 %.
LEADER_BIAS: dict = {0: 1.1, 1: 0.8, 2: 1.6, 3: 3.8, 4: 1.1, 5: 1.9, 6: 1.4, 7: 1.7, 8: 3.7,
                     9: 0.8, 10: 5.8, 11: 2.9}
TARGETS = [-3.0, +4.5, +6.5, +8.5, +11.0]    # the leader, then the cars to be passed
LEADER = (-4.6, -1.8)                        # the window the leader must fall in
CLOSEST = 4.0                                # nobody else quicker than this (per cent slower):
                                             # 2 until the rivals held lanes (round 3); then a
                                             # car 2-3 % slower held the player off for a race
PASSABLE = 0.97                              # ...or faster on the straight than this share
                                             # of the stock class car's top speed
# ...tighter where the straights decide the lap: on RED MESA a WORLD GP 1 field
# at 95-97 % of the stock car's top speed lapped as one pack the stock car could
# not get through (sixth, its laps 7-12 % slower than alone)
PASSABLE_BY_EVENT = {9: 0.92}


def design(only=None) -> int:
    for e, (name, track, _laps, _cls, _prizes, _r) in enumerate(C.EVENTS):
        if only is not None and e not in only:
            continue
        car = CLASS_CAR[e]
        me = lap_time(track, C.CARS[car][6], 1.0, 1.0) * (1 + PLAYER_BIAS.get(e, 0.0) / 100)
        mine = C.vmax(C.CARS[car][6][1])
        pool = []
        for m in range(max(0, car - 2), min(len(C.CARS) - 1, car + 1) + 1):
            for tune in range(4):
                lv = rival_levels(m, tune)
                for d, (_dn, corner, top) in enumerate(C.DRIVERS):
                    straight = C.vmax(max(0, min(C.LEVELS - 1, lv[1]))) * top / mine
                    # its line by the slot it is chosen for (slot k = car 5 - k:
                    # the leader on pole holds the inside, the slowest goes wide)
                    times = [lap_time(track, lv, corner, top, C.AI_LINE_BY_CAR[5 - k])
                             * (1 + (LEADER_BIAS.get(e, EVENT_BIAS.get(e, 0.0)) if k == 0
                                     else EVENT_BIAS.get(e, 0.0)) / 100) for k in range(5)]
                    pool.append(([100 * (t / me - 1) for t in times], m, tune, d, straight))
        chosen = []
        for k, tgt in enumerate(TARGETS):
            def cost(c, k=k, tgt=tgt):
                gaps, m, tune, d, straight = c
                gap = gaps[k]
                pen = abs(gap - tgt)
                pen += 50 * sum(1 for x in chosen if (x[1], x[2], x[3]) == (m, tune, d))  # never twins
                pen += 1.5 * sum(1 for x in chosen if (x[1], x[2]) == (m, tune))   # different cars
                pen += 0.7 * sum(1 for x in chosen if x[1] == m)
                pen += 4.0 * sum(1 for x in chosen if x[3] == d)                    # different drivers
                pen += 0.4 * tune                                                    # plainer cars first
                if k == 0 and not LEADER[0] <= gap <= LEADER[1]:
                    pen += 50
                if k > 0 and (gap < CLOSEST or straight > PASSABLE_BY_EVENT.get(e, PASSABLE)):
                    pen += 50
                return pen
            best = min(pool, key=cost)
            chosen.append((best[0][k],) + best[1:])
        order = sorted(chosen, key=lambda c: -c[0])
        paints = [(e * 3 + i * 5 + 1) % 8 for i in range(5)]
        row = [(m, tune, paints[i], d) for i, (_gap, m, tune, d, _st) in enumerate(order)]
        print(f"    # {name}: " + ", ".join(
            f"{C.CARS[m][0].split()[0]}/t{t} {C.DRIVERS[d][0]} {g:+.1f}% ({100 * st:.0f}% top)"
            for g, m, t, d, st in order))
        print(f"     {row},")
    return 0


def calibrate(paths) -> int:
    """EVENT_BIAS, PLAYER_BIAS and LEADER_BIAS from `field_sweep.py --laps`
    output (any number of logs): per event, every rival's mean FLYING lap
    (its first lap, a standing one, dropped) against its estimate here — the
    leader apart — and the stock car's against its own. In a race the
    catch-up eases a leader well ahead, so a race's laps are not its pace:
    the leader's correction is clean only from `field_sweep.py --parked`
    logs (the player parked and counted home: nobody eases), or where the
    leader finished behind the stock car. A car's laps are taken from the
    LAST log that has them: give the race logs first and the parked ones
    after, and the rivals' corrections come from the parked runs, the stock
    car's from the races. Per cent; paste the three dicts above."""
    import statistics
    laps, clean = {}, set()
    for p in paths:
        text = Path(p).read_text()
        is_parked = " parked at " in text
        for line in text.splitlines():
            w = line.split()
            if w[:1] == ["laps"] and len(w) > 4:          # two laps or more: one flying
                laps[(int(w[1]), int(w[2]))] = [float(x) for x in w[3:]]
                if is_parked:
                    clean.add(int(w[1]))
    ev, pl, ld = {}, {}, {}
    for e, (_name, track, _laps, _cls, _prizes, rivals) in enumerate(C.EVENTS):
        flying = lambda i: statistics.mean(laps[(e, i)][1:]) if (e, i) in laps else None  # noqa: E731
        est = [lap_time(track, rival_levels(m, tune), C.DRIVERS[d][1], C.DRIVERS[d][2],
                        C.AI_LINE_BY_CAR[pos]) for pos, (m, tune, _p, d) in enumerate(rivals, start=1)]
        lead = min(range(5), key=lambda k: est[k])
        b = [100 * (flying(k + 1) / est[k] - 1) for k in range(5) if k != lead and flying(k + 1)]
        if b:
            ev[e] = round(statistics.mean(b), 1)
        if flying(lead + 1):
            ld[e] = round(100 * (flying(lead + 1) / est[lead] - 1), 1)
        if flying(0):
            pl[e] = round(100 * (flying(0) / lap_time(track, C.CARS[CLASS_CAR[e]][6], 1.0, 1.0) - 1), 1)
    print("EVENT_BIAS =", ev)
    print("PLAYER_BIAS =", pl)
    print("LEADER_BIAS =", ld, " # clean from --parked runs:", sorted(e for e in ld if e in clean),
          "(the others: race laps, eased if the leader was well ahead)")
    return 0


def main() -> int:
    if "--calibrate" in sys.argv:
        return calibrate(sys.argv[sys.argv.index("--calibrate") + 1:])
    if "--design" in sys.argv:
        only = None
        if "--only" in sys.argv:
            only = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")}
        return design(only)
    for e, (name, track, laps, _cls, _prizes, rivals) in enumerate(C.EVENTS):
        car = CLASS_CAR[e]
        me = lap_time(track, C.CARS[car][6], 1.0, 1.0) * (1 + PLAYER_BIAS.get(e, 0.0) / 100)
        out = []
        for pos, (m, tune, _paint, d) in enumerate(rivals, start=1):
            dn, corner, top = C.DRIVERS[d]
            t = (lap_time(track, rival_levels(m, tune), corner, top, C.AI_LINE_BY_CAR[pos])
                 * (1 + EVENT_BIAS.get(e, 0.0) / 100))
            out.append((t, f"{C.CARS[m][0].split()[0]}/t{tune} {dn}"))
        out.sort()
        place = 1 + sum(1 for t, _ in out if t < me)
        print(f"{name:13s} stock {C.CARS[car][0]:11s} {me:6.1f} s a lap -> about {place}  | "
              + ", ".join(f"{who} {100 * (t / me - 1):+.1f}%" for t, who in out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
