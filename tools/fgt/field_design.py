#!/usr/bin/env python3
"""field_design.py — the events' fields, designed from the baked lines.

    python3 tools/fgt/field_design.py --parse LOG... > tools/fgt/field_design_laps.json
    python3 tools/fgt/field_design.py                    # every field as it stands, predicted
    python3 tools/fgt/field_design.py --design [--only 0,5]   # propose fields
    python3 tools/fgt/field_design.py --design --adjust RACE_LOG...  # leaders from races
    python3 tools/fgt/field_design.py --design --keep-leaders  # the tree's fields, exactly

How the tree's fields were made: --design (cars 1..4 and a first leader),
then --adjust over rounds of whole races (each leader moved in race time),
then --design --keep-leaders (cars 1..4 again, against the leaders the
rounds left). The last is a fixed point: run on the tree it prints the
tree's fields (tests/test_fgt_tools.py holds that).

The rivals FOLLOW lines baked by the build (tools/fgt/lines_bake.py), and a
follower's lap alone is exact arithmetic: tools/fgt/lines_model.py repeats
the kernel's speed rule tick for tick from the ROM's own bytes, and a rival
with clear road laps within a tick or two of it (docs/fgt/design.md §5). So a
field is DESIGNED here, not estimated: no correction tables (the old
estimator's EVENT_BIAS / PLAYER_BIAS / LEADER_BIAS existed because the
estimate was not the kernel).

What is not exact is the PLAYER: the stock car is driven by a script through
the physics. Its clean laps are this tool's one measured input,
`tools/fgt/field_design_laps.json` — each event's stock class car, alone on
the circuit (the rivals parked away at the green), for each driver of the
bracket: `field_sweep.py E --solo --laps --driver D` (the logs parsed with
--parse; the file records the ROM it was measured on). The rivals' laps come
from the build's own blobs and tables, so the input does not depend on
whichever fields are in the tree (audit-8 A8-3).

A field: five rivals, slowest first (the first takes the row ahead of the
player, the last pole), each on its grid place's line (lines_bake.py
LINE_BY_CAR: the two quickest INSIDE, the middle car MIDDLE, the two slowest
WIDE — the owner's "slower, less tuned cars take wider, unoptimized turns,
while the faster cars hold the inside"):

  * the LEADER quicker than the sweep's driver by enough to finish ahead of
    it (LEAD_MIN a lap at least), but slower than the best driver of the
    bracket by BEAT a lap, so a better driver can win;
  * the other four at TARGETS per cent slower than the sweep's driver, no
    two within SPACE of each other (no near-ties: the grid is the pace
    order, audit-8 A8-4), none reaching more than PASSABLE of the stock
    car's top speed (there is no slipstream: a car as fast on the straights
    cannot be passed there);
  * different cars and drivers where the catalogue allows.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import gen_game_data as C  # noqa: E402
import lines_model as LM  # noqa: E402

LAPS_JSON = ROOT / "tools" / "fgt" / "field_design_laps.json"
# the car a player without a tuned garage would bring to each event: the
# cheapest that is not out of its class there
CLASS_CAR = [0, 0, 1, 2, 3, 4, 5, 5, 6, 6, 7, 7]
LINE_BY_CAR = [0, 2, 2, 1, 0, 0]       # lines_bake.py (asserted below)
BRACKET = ("brake", "late", "late3")    # field_sweep.py DRIVERS: the better drivers
LEAD_MIN = 0.008         # the leader at least this much quicker a lap than the sweep's driver
BEAT = 0.004             # ...and at least this much slower than the bracket's best
LEAD_AIM = 2.2           # seconds ahead at the flag the leader is aimed at
TARGETS = (0.105, 0.08, 0.055, 0.03)   # cars 1..4: per cent slower than the sweep's driver
BEAT_RACE = 0.3          # s: the bracket's best ahead of the leader at its flag by this...
SWEEP_RACE = 0.3         # ...and the leader ahead of the sweep's driver at its flag by this
SPACE = 0.015            # no two rivals within this of each other a lap
PASSABLE = 0.97          # of the stock car's top speed, at most (the leader apart)
PASSABLE_ALLOUT = 1.06   # ...on an ALL-OUT circuit (round 4): its drivers use all
                         # of a car's top speed, so at 97 % only the two
                         # cheapest cars were left, 11-19 % a lap slower than
                         # the stock car (at 100 %, 4-18 %) — no race. At
                         # 106 % cars 1..4 sit at 2.7-12.9 %, near TARGETS:
                         # a little quicker on the straights, passed in the
                         # corners (round 4; the races are in the impl record).
ALLOUT_LEAD = 0.01       # an ALL-OUT circuit's leader: this much quicker a lap than
                         # the best of the stock car's and the reachable car's
                         # bracket laps (round 4)


def rival_levels(model: int, tune: int) -> list:
    """the five stat levels of a rival: its car's, each tune step one more,
    held to 0..15 (fgt_race.asm FGTR_LEVEL)."""
    return [min(C.LEVELS - 1, max(0, v + tune * d)) for v, d in zip(C.CARS[model][6], C.RIVAL_TUNE)]


class Tables:
    """fgt_stats.bin and fgt_game.inc's offsets: fgtr_stats and fgtr_arm's
    driver scaling, in integers."""

    def __init__(self, assets: Path = LM.ASSETS):
        self.stats = (assets / "fgt_stats.bin").read_bytes()
        inc = LM.equates(assets.parent / "fgt" / "fgt_game.inc"
                         if (assets.parent / "fgt" / "fgt_game.inc").exists()
                         else LM.ROOT / "build" / "fgt" / "fgt_game.inc")
        self.off = {k[8:]: v for k, v in inc.items() if k.startswith("FGT_OFF_")}

    def u16(self, at: int) -> int:
        return struct.unpack_from("<H", self.stats, at)[0]

    def car(self, model: int, tune: int, driver: int | None) -> dict:
        acc, top, grip, _brk, _hnd = rival_levels(model, tune)
        vmax = self.u16(self.off["VMAX"] + 2 * top)
        accrow = self.off["ACCTOP"] + (acc * 16 + top) * 32
        aispd = min(255, self.u16(self.off["AISPD"] + 2 * grip) >> 1)
        if driver is None:
            return {"VMAX": vmax, "ACCROW": accrow, "AISPD": aispd, "AITOP": vmax}
        _n, corner, share = C.DRIVERS[driver]
        cb, tb = int(round(corner * 128)), min(255, int(round(share * 256)))
        aispd = min(255, (cb * aispd) >> 7)
        aitop = ((tb * (vmax & 255)) >> 8) + tb * (vmax >> 8)
        return {"VMAX": vmax, "ACCROW": accrow, "AISPD": aispd, "AITOP": aitop}


_DATA = None
_TAB = None


def data() -> LM.Data:
    global _DATA
    if _DATA is None:
        _DATA = LM.Data()
    return _DATA


def tables() -> Tables:
    global _TAB
    if _TAB is None:
        _TAB = Tables()
    return _TAB


@lru_cache(maxsize=None)
def flying(track: int, model: int, tune: int, driver: int, line: int) -> float:
    """seconds: a rival's flying lap alone on `line` (lines_model)."""
    r = tables().car(model, tune, driver)
    laps = LM.predict(data().track(track), r["AISPD"], r["AITOP"], r["ACCROW"], line, laps=2)
    return laps[1] / 60.0


def load_laps(path: Path = LAPS_JSON) -> dict:
    return json.loads(path.read_text())


def parse(logs: list) -> dict:
    """field_sweep.py --solo --laps logs -> {event: {driver: [flying laps]}}"""
    out = {}
    for p in logs:
        ev = drv = None
        for ln in Path(p).read_text().splitlines():
            m = re.match(r"event\s+(\d+) car \d+ driver (\w+):", ln)
            if m:
                ev, drv = int(m.group(1)), m.group(2)
            m = re.match(r"\s+laps (\d+) 0 (.*)", ln)
            if m and ev is not None:
                laps = [float(x) for x in m.group(2).split()][1:]     # the first is a standing lap
                out.setdefault(str(ev), {})[drv] = laps
    return out


def event_info(e: int, laps: dict) -> dict:
    name, track, nlaps, _cls, _prize, rivals = C.EVENTS[e]
    d = laps[str(e)]
    sweep = sum(d["sweep"]) / len(d["sweep"])
    best = min(sum(d[b]) / len(d[b]) for b in BRACKET if b in d)
    stock = tables().car(CLASS_CAR[e], 0, None)
    # round 4, an ALL-OUT circuit: the quickest any car a new career can have
    # by then laps it, with one or two parts and any driver of the bracket
    # ("reach_c<model>_p<parts>_<driver>" in the laps file; the remediation:
    # every car of the event's class or below, its best two parts, and the
    # flat-out driver too — docs/audit/forge_gt-round4-race-remediation-1.md)
    reach = [sum(v) / len(v) for k, v in d.items() if k.startswith("reach")]
    # ...and on HARD's first events, the quickest a new career's 12,000 CR
    # buys ("purse_c<model>_p<parts>_<driver>": the remediation, A1-4)
    purse = [sum(v) / len(v) for k, v in d.items() if k.startswith("purse")]
    # the stock car's quickest with any driver measured (the bracket, and on
    # an ALL-OUT circuit the flat-out driver: the owner's "like I do")
    stock_best = min(sum(v) / len(v) for k, v in d.items() if "_" not in k)
    return {"name": name, "track": track, "laps": nlaps, "sweep": sweep, "best": best,
            "stock_vmax": stock["VMAX"], "rivals": rivals, "reach": min(reach) if reach else None,
            "purse": min(purse) if purse else None, "stock_best": stock_best}


def show(e: int, laps: dict, rivals=None):
    i = event_info(e, laps)
    rivals = rivals or i["rivals"]
    t = [flying(i["track"], m, tu, dr, LINE_BY_CAR[k + 1]) for k, (m, tu, _p, dr) in enumerate(rivals)]
    tops = [tables().car(m, tu, dr)["AITOP"] / i["stock_vmax"] for (m, tu, _p, dr) in rivals]
    gap = (i["sweep"] - t[4]) * i["laps"]
    print(f"{e:2d} {i['name']:13s} sweep {i['sweep']:6.2f} best {i['best']:6.2f} | "
          + " ".join(f"{x:6.2f}({100 * (x / i['sweep'] - 1):+5.1f}%,{100 * v:3.0f})" for x, v in zip(t, tops))
          + f" | leader {gap:+5.1f} s a race ahead of the sweep, {100 * (t[4] / i['best'] - 1):+4.1f}% on the best")
    return t


def drivers_for(track: int) -> list:
    """the drivers a field on this circuit may have: on an ALL-OUT circuit
    (gen_game_data.py ALL_OUT_TRACKS) only those who take every corner at
    the line's pace or more and use all of the car's top speed — the owner's
    "those cars should go ALL out there, full speed"; elsewhere any but
    those added for the all-out circuit (ALL_OUT_DRIVERS: the twenty before
    round 4 are the other fields' own)."""
    if track in C.ALL_OUT_TRACKS:
        return [d for d, (_n, corner, top) in enumerate(C.DRIVERS) if corner >= 1.0 and top >= 1.0]
    return [d for d in range(len(C.DRIVERS)) if C.DRIVERS[d][0] not in C.ALL_OUT_DRIVERS]


def design(e: int, laps: dict, lead=None) -> list:
    """five rivals (model, tune, paint, driver), slowest first. `lead`: the
    leader (model, tune, driver) to keep (from --adjust), else designed."""
    i = event_info(e, laps)
    tr = i["track"]
    sweep, best, n = i["sweep"], i["best"], i["laps"]
    vstock = i["stock_vmax"]
    passable = PASSABLE_ALLOUT if tr in C.ALL_OUT_TRACKS else PASSABLE
    cands = [(m, tu, dr) for m in range(len(C.CARS)) for tu in range(4) for dr in drivers_for(tr)]
    # the leader: aimed LEAD_AIM s ahead of the sweep's driver at the flag,
    # at least LEAD_MIN a lap quicker than it and BEAT slower than the best
    # driver of the bracket; where the bracket is too close to the sweep's
    # driver for both, half way between them
    lo, hi = best * (1 + BEAT), sweep * (1 - LEAD_MIN)
    if lo > hi:
        lo = hi = (best + sweep) / 2
    aim = min(hi, max(lo, sweep - LEAD_AIM / n))
    if lead is None and tr in C.ALL_OUT_TRACKS:
        # round 4, the owner: on this circuit no car a new career can have by
        # then with a part or two may win, and neither may the stock car with
        # any driver measured: the leader at least ALLOUT_LEAD a lap quicker
        # than the best of them all (the slowest candidate that is)
        ref = min(i["stock_best"], i["reach"] or best) * (1 - ALLOUT_LEAD)
        quick = [c for c in cands if flying(tr, *c, 0) <= ref]
        lead = max(quick, key=lambda c: (flying(tr, *c, 0), -c[1]))
    if lead is None:
        lead = min(cands, key=lambda c: (abs(flying(tr, *c, 0) - aim), c[1]))
    picks = {5: lead}
    times = {5: flying(tr, *lead, 0)}
    used_cars, used_drv = {(lead[0], lead[1])}, {lead[2]: 1}
    # then car 4 (the second quickest) back to car 1, each slower than the
    # one ahead of it on the grid by SPACE at least
    for k in (4, 3, 2, 1):
        line = LINE_BY_CAR[k]
        want = sweep * (1 + TARGETS[k - 1])
        floor = times[k + 1] * (1 + SPACE)
        # a FIELD (tests/test_fgt_tools.py): at least three different cars
        # or tunes and four different drivers in the five — with k - 1
        # picks left after this one, a repeat here is allowed only if they
        # can still make up the count
        need_car = len(used_cars) + (k - 1) < 3
        need_drv = len(used_drv) + (k - 1) < 4
        best_c, best_cost = None, None
        for c in cands:
            if need_car and (c[0], c[1]) in used_cars or need_drv and c[2] in used_drv:
                continue
            tt = flying(tr, *c, line)
            if tt < floor or tables().car(*c)["AITOP"] > passable * vstock:
                continue
            cost = abs(tt / want - 1) + 0.006 * ((c[0], c[1]) in used_cars) \
                + 0.004 * used_drv.get(c[2], 0) + 0.0005 * c[1]
            if best_cost is None or cost < best_cost:
                best_c, best_cost = c, cost
        picks[k] = best_c
        times[k] = flying(tr, *best_c, line)
        used_cars.add((best_c[0], best_c[1]))
        used_drv[best_c[2]] = used_drv.get(best_c[2], 0) + 1
    return [(picks[k][0], picks[k][1], i["rivals"][k - 1][2], picks[k][2]) for k in (1, 2, 3, 4, 5)]


# ---- HARD (round 4: "a hard mode that will definitely try your patience") ----
# The same five slots (paint kept, the slot's own car preferred), each rival
# placed by exact laps against the stock car's clean laps — no catch-up
# easing on HARD (fgtr_arm US_NOCATCH), so a rival's lap in a race is its
# lap alone. The pole car HARD_LEAD quicker a lap than the best of the
# bracket's and the sweep's drivers in the stock car (no stock-car driver
# wins); cars 1..4 at HARD_TARGETS of the sweep's driver's lap (+ slower,
# - quicker): three of the five quicker than it, so the stock car with the
# sweep's driver is off the podium. A
# well-upgraded car (docs/audit/forge_gt-round4-race-impl.md) is the way to
# win. No PASSABLE rule: the cars ahead are meant to be quicker.
HARD_LEAD = 0.025
HARD_TARGETS = (0.02, 0.005, -0.01, -0.02)
HARD_SPACE = 0.008       # no two within this of each other a lap
HARD_TUNES = 6           # a HARD rival may be tuned further than the catalogue's
                         # 0..3 (the levels stop at 15: fgt_race.asm FGTR_LEVEL),
                         # so the last events' fields can be quicker than an
                         # AEGIR LM at tune 3


def design_hard(e: int, laps: dict) -> list:
    """the HARD field of event e: (model, tune, paint, driver) x 5, slowest
    first (gen_game_data.py HARD_FIELDS)."""
    i = event_info(e, laps)
    # the pole car beats the stock car with every driver measured, the
    # reachable car on an ALL-OUT circuit, and on the first events what a new
    # career's purse buys (the remediation, A1-4: "a hard mode that will
    # definitely try your patience" — the 12,000 CR's best buy won before)
    tr, sweep = i["track"], i["sweep"]
    best = min(i["best"], i["stock_best"], i["reach"] or sweep, i["purse"] or sweep)
    cands = [(m, tu, dr) for m in range(len(C.CARS)) for tu in range(HARD_TUNES)
             for dr in drivers_for(tr)]
    picks, times = {}, {}
    want = {5: best * (1 - HARD_LEAD)}
    for k in (1, 2, 3, 4):
        want[k] = sweep * (1 + HARD_TARGETS[k - 1])
    used_cars, used_drv = set(), {}
    for k in (5, 4, 3, 2, 1):
        line = LINE_BY_CAR[k]
        own = i["rivals"][k - 1][0]
        # a FIELD, as design()'s: three cars or tunes and four drivers at least
        need_car = len(used_cars) + k - 1 < 3
        need_drv = len(used_drv) + k - 1 < 4
        best_c, best_cost = None, None
        for c in cands:
            if need_car and (c[0], c[1]) in used_cars or need_drv and c[2] in used_drv:
                continue
            tt = flying(tr, *c, line)
            if k < 5 and tt < times[k + 1] * (1 + HARD_SPACE):
                continue
            cost = abs(tt / want[k] - 1) + 0.004 * (c[0] != own) + 0.0005 * c[1] \
                + 0.002 * ((c[0], c[1]) in used_cars) + 0.002 * used_drv.get(c[2], 0)
            if best_cost is None or cost < best_cost:
                best_c, best_cost = c, cost
        picks[k] = best_c
        times[k] = flying(tr, *best_c, line)
        used_cars.add((best_c[0], best_c[1]))
        used_drv[best_c[2]] = used_drv.get(best_c[2], 0) + 1
    return [(picks[k][0], picks[k][1], i["rivals"][k - 1][2], picks[k][2]) for k in (1, 2, 3, 4, 5)]


def parse_races(logs: list) -> dict:
    """field_sweep.py --laps race logs -> {event: {driver: {"place", "time",
    "flag": [rival 1..5: s ahead of the stock car at its flag, or None]}}}"""
    out = {}
    for p in logs:
        ev = drv = None
        for ln in Path(p).read_text().splitlines():
            m = re.match(r"event\s+(\d+) car \d+ driver (\w+): place (\d+) in\s+([\d.]+) s", ln)
            if m:
                ev, drv = int(m.group(1)), m.group(2)
                out.setdefault(str(ev), {})[drv] = {"place": int(m.group(3)), "time": float(m.group(4))}
            m = re.match(r"\s+flag (\d+) (.*)", ln)
            if m and ev is not None:
                out[str(ev)][drv]["flag"] = [None if x == "-" else float(x) for x in m.group(2).split()]
    return out


def adjust(e: int, laps: dict, races: dict) -> tuple | None:
    """A new leader for event e from its races (field_sweep.py --laps with
    the sweep's driver and the bracket's), in RACE time: the stock car's
    with the sweep's driver (R_s) and with the bracket's best (R_b, the
    driver whose race was quickest), and the leader's in that race (R_l0 =
    R_b less the leader's lead at that flag: the leader is near that driver
    there, so not eased). The leader is aimed BEAT_RACE behind the bracket's
    best and SWEEP_RACE ahead of the sweep's driver — as far ahead of the
    sweep's as LEAD_AIM allows inside that window — and moved by the
    difference over the race's laps. The catch-up eases a leader well ahead
    of the player, so a leader's race time follows a slow player; what a
    better driver must beat is its UNEASED pace. Where the window is empty
    (the bracket no quicker than the sweep's driver in a race), the stock
    car's second place is kept: the window's top. Returns (the leader, its
    flying lap, the bracket driver, R_s, R_b, the race time aimed at,
    whether the window was empty) or None."""
    i = event_info(e, laps)
    r = races.get(str(e), {})
    if "sweep" not in r:
        return None
    better = [(r[d]["time"], d) for d in BRACKET
              if d in r and r[d].get("flag") and r[d]["flag"][4] is not None]
    if not better:
        return None
    rb, drv = min(better)
    rs = r["sweep"]["time"]
    rl0 = rb - r[drv]["flag"][4]
    lo, hi = rb + BEAT_RACE, rs - SWEEP_RACE
    empty = lo > hi
    target = hi if empty else min(hi, max(lo, rs - LEAD_AIM))
    m, tu, _p, dr = i["rivals"][4]
    t_old = flying(i["track"], m, tu, dr, 0)
    want = t_old + (target - rl0) / i["laps"]
    cands = [(m, tu, dr) for m in range(len(C.CARS)) for tu in range(4) for dr in drivers_for(i["track"])]
    lead = min(cands, key=lambda c: (abs(flying(i["track"], *c, 0) - want), c[1]))
    return lead, flying(i["track"], *lead, 0), drv, rs, rb, target, empty


def main() -> int:
    import lines_bake
    assert lines_bake.LINE_BY_CAR == LINE_BY_CAR, "field_design: LINE_BY_CAR differs from the bake's"
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--parse", nargs="+", metavar="LOG")
    ap.add_argument("--laps", type=Path, default=LAPS_JSON)
    ap.add_argument("--design", action="store_true")
    ap.add_argument("--keep-leaders", action="store_true",
                    help="with --design: cars 1..4 designed against each event's leader as it stands "
                         "in gen_game_data.py (the leaders --adjust placed): reproduces the tree's fields")
    ap.add_argument("--hard", action="store_true",
                    help="the HARD fields (gen_game_data.py HARD_FIELDS): design_hard")
    ap.add_argument("--only", default=",".join(str(e) for e in range(len(C.EVENTS))))
    ap.add_argument("--adjust", nargs="+", metavar="RACE_LOG",
                    help="move each leader between the bracket's best and the sweep's driver, "
                         "from field_sweep.py --laps race logs (--driver sweep and the bracket's)")
    a = ap.parse_args()
    if a.parse:
        print(json.dumps(parse(a.parse), indent=1, sort_keys=True))
        return 0
    laps = load_laps(a.laps)["laps"]
    if a.hard:
        for e in (int(x) for x in a.only.split(",")):
            f = design_hard(e, laps)
            i = event_info(e, laps)
            t = [flying(i["track"], m, tu, dr, LINE_BY_CAR[k + 1]) for k, (m, tu, _p, dr) in enumerate(f)]
            print(f"{e:2d} {i['name']:13s} sweep {i['sweep']:6.2f} best {i['best']:6.2f} | "
                  + " ".join(f"{x:6.2f}({100 * (x / i['sweep'] - 1):+5.1f}%)" for x in t)
                  + f" | quicker than the sweep: {sum(x < i['sweep'] for x in t)}")
            print("     [" + ", ".join(f"({m}, {tu}, {p}, {d})" for m, tu, p, d in f) + "]")
        return 0
    if a.adjust and a.design:
        races = parse_races(a.adjust)
        for e in (int(x) for x in a.only.split(",")):
            got = adjust(e, laps, races)
            f = design(e, laps, got[0] if got else None)
            show(e, laps, f)
            print(f"     ({f'leader for {got[2]}: sweep {got[3]:.2f} best {got[4]:.2f} aim {got[5]:.2f}' + (' (no window)' if got[6] else '') if got else 'leader designed'})")
            print("     [" + ", ".join(f"({m}, {tu}, {p}, {d})" for m, tu, p, d in f) + "]")
        return 0
    if a.adjust:
        races = parse_races(a.adjust)
        for e in (int(x) for x in a.only.split(",")):
            if str(e) not in races:
                continue
            got = adjust(e, laps, races)
            if got is None:
                print(f"{e:2d}: no measurement or no bracket driver")
                continue
            lead, t, drv, rs, rb, aim, empty = got
            m, tu, p, d = C.EVENTS[e][5][4]
            print(f"{e:2d} {C.EVENTS[e][0]:13s} sweep {rs:6.1f} {drv} {rb:6.1f} aim {aim:6.1f}{' (no window)' if empty else ''}: "
                  f"leader ({m}, {tu}, {p}, {d}) {flying(C.EVENTS[e][1], m, tu, d, 0):6.2f} -> "
                  f"({lead[0]}, {lead[1]}, {p}, {lead[2]}) {t:6.2f}")
        return 0
    for e in (int(x) for x in a.only.split(",")):
        if a.design:
            lead = None
            if a.keep_leaders:
                m, tu, _p, d = C.EVENTS[e][5][4]
                lead = (m, tu, d)
            f = design(e, laps, lead)
            show(e, laps, f)
            print("     [" + ", ".join(f"({m}, {tu}, {p}, {d})" for m, tu, p, d in f) + "]")
        else:
            show(e, laps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
