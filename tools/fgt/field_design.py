#!/usr/bin/env python3
"""field_design.py — the events' fields, designed from the baked lines and
the measured laps of the cars a player brings (phase 2).

    python3 tools/fgt/field_design.py                 # every field as it stands, predicted
    python3 tools/fgt/field_design.py --design [--only 0,5]   # NORMAL fields
    python3 tools/fgt/field_design.py --design --hard         # HARD fields
    python3 tools/fgt/field_design.py --rules         # each event's targets and their inputs

A rival FOLLOWS a line baked by the build (tools/fgt/lines_bake.py) and its
lap alone is exact arithmetic (tools/fgt/lines_model.py, from the ROM's own
bytes), so a field is DESIGNED here, not estimated. What is not exact is the
player: its laps are MEASURED, solo, by each scripted driver of the bracket
(tools/fgt/solo_laps.py -> solo_laps.json, a lap a function of the car's
five levels), for the cars the owner's rules name — each made from the
catalogue by tools/fgt/builds.py, so a catalogue change changes them.

THE OWNER'S RULES (phase 2; docs/fgt/design.md §1.2 "The fields"), with the
best of the bracket (sweep, late, late3, brake) as "a good driver":

  NORMAL
  * the event's class car at its CEILING wins: the pole car laps at least
    CEIL_WIN (over the race) slower than its best lap;
  * a REACH car (any car of the class or below with its best two parts)
    wins only narrowly: the pole car no more than REACH_WIN (over the race)
    slower than the quickest of them;
  * the STOCK class car with the careful (sweep) driver makes the podium:
    the pole car at least LEAD_MIN a lap quicker than it (it does not win —
    the leader's pace margin, rule 5), and cars 1..4 all slower than it;
  * passes: cars 1..4 at TARGETS of the sweep's stock lap, so that car 1
    starts behind a car about 2.5 % slower than itself, and car 3 likewise
    (a rival passes another it is held up by and is 1.56 % quicker than:
    fgt_lines.asm fgtl_asks) — the grid is no longer the pace order;
  * NEON HARBOR (ALL_OUT_TRACKS): no REACH car wins: the pole car
    ALLOUT_WIN behind at the flag (its own start cost in); the class car at
    its ceiling still wins.

  HARD (no catch-up; designed against HARD's earnings model, builds.py)
  * the PLAUSIBLE build (what the credits a HARD career plausibly has buy)
    wins: the pole car HARD_WIN (over the race) slower than its best lap;
  * on the first three events the PURSE's build does not: the pole car
    HARD_PURSE_LEAD a lap quicker than it;
  * cars 1..4 at HARD_TARGETS: four of the five quicker than the stock
    car's sweep lap (the stock car is off the podium), with the same
    overlaps for passing.

Rivals are held to their car's ceilings, the player's (menu.asm): a rival's
levels are stock + its tune step, clamped there (rival_levels).
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import builds as B  # noqa: E402
import gen_game_data as C  # noqa: E402
import lines_model as LM  # noqa: E402

CLASS_CAR = B.CLASS_CAR
LINE_BY_CAR = [0, 2, 2, 1, 0, 0]       # lines_bake.py (asserted below)
BRACKET = ("sweep", "late", "late3", "brake")
LAPS_JSON = ROOT / "tools" / "fgt" / "solo_laps.json"

CEIL_WIN = 1.5           # s at the flag: the ceiling car ahead of the pole car by this at least
REACH_WIN = 2.5          # s at the flag: a reach car ahead of the pole car by no more
# What a race costs the player against its solo laps, s: from the back of
# the grid (a career's first race; field_sweep's races) through the five
# rivals, a standing lap against the pole car's own. MEASURED per event from
# whole races of the ceiling, plus-two and plausible builds (the record,
# §4): the pole car's lap times the laps, less the player's solo laps, less
# the margin at the flag. START_COST_DEFAULT where none was measured.
START_COST = {
    # NORMAL: the class car at its ceiling, by its quickest driver
    (0, False): 5.0, (1, False): 3.0, (2, False): 2.3, (3, False): 2.5, (4, False): 3.2,
    (5, False): 2.5, (6, False): 4.2, (7, False): 2.0, (8, False): 1.7, (9, False): 2.1,
    (10, False): 4.1, (11, False): 3.2,
    # HARD: the earnings model's build, by its quickest driver
    (0, True): 4.2, (1, True): 1.9, (2, True): 2.2, (3, True): 2.8, (4, True): 6.5,
    (5, True): 2.6, (6, True): 3.1, (7, True): 2.2, (8, True): 1.3, (9, True): 5.4,
    (10, True): 3.9, (11, True): 2.6,
}
# ...and a reach car's (the class car's two-part build, or NEON HARBOR's
# quickest reach car), by its quickest driver
REACH_COST = {0: 0.4, 1: 0.0, 2: 1.0, 3: 1.4, 4: 1.2, 5: 0.2, 6: 0.7, 7: 1.4, 8: 1.2, 9: 3.4,
              10: 5.6, 11: 1.8}
START_COST_DEFAULT = 3.5


def start_cost(e: int, hard: bool = False) -> float:
    return START_COST.get((e, hard), START_COST.get((e, not hard), START_COST_DEFAULT))
LEAD_MIN = 0.008         # the pole car this much quicker a lap than the stock car's sweep lap, at least
# cars 1..4 (back of the grid -> second) against the stock car's sweep lap:
# + slower. Car 1 starts behind car 2, about 2.4 % slower than itself, and
# car 3 behind car 4 likewise: each is held up and passes (rule 5). All four
# slower than the stock car's careful lap, so that car is second at worst
# behind the pole car (rule 1's podium).
TARGETS = (0.040, 0.065, 0.010, 0.035)
SPACE = 0.012            # cars on the grid next to each other at least this far apart a lap
PASSABLE = 0.97          # of the stock car's top speed, at most (cars 1..4: no slipstream)
PASSABLE_ALLOUT = 1.06   # ...on an ALL-OUT circuit, where every driver uses all of it
ALLOUT_WIN = 0.5        # NEON HARBOR: every reach car behind the pole car at the flag by this

# (int6, the int5 audit-1 D2) ON A FLAT-OUT CIRCUIT the passes rule 5 designs
# for happen only where the two cars differ in TOP SPEED: where both are flat
# out on FLAT_OUT of the stations or more (SAKURA RING, RED MESA) a quicker
# car's lap lives in the few bends, where no window opens, and the kernel
# asks a car ahead to let it by only when it is 1.56 % quicker at the same
# places (fgt_lines.asm fgtl_asks). Measured on SAKURA RING (the record,
# int5): pairs at +1.8 % top speed or more pass, those at +1.2 % or less
# never do. So each held-up pair's passer (car 1 behind car 2, car 3 behind
# car 4) has at least PAIR_TOP of the held car's top speed (AITOP), on
# NORMAL and HARD, wherever both cars of the pair are flat out on FLAT_OUT
# of the stations.
PAIR_TOP = 1.02
FLAT_OUT = 0.80
PAIRS = ((1, 2), (3, 4))   # (passer, the car it starts behind)

HARD_WIN = 1.5           # s at the flag: the plausible build ahead of the pole car by this at least
HARD_PURSE_LEAD = 0.015  # the first three events: the pole car this much quicker a lap than the purse's build
# HARD cars 1..4 against the stock car's sweep lap: three of them quicker
# than it (with the pole car four), car 1 held up by car 2 and car 3 by car 4
HARD_TARGETS = (-0.005, 0.020, -0.030, -0.010)
HARD_TUNES = 6           # a HARD rival's tune step 0..5 (held at the car's ceilings)


def rival_levels(model: int, tune: int) -> list:
    """the five stat levels of a rival: its car's, each tune step one more,
    held at the car's ceilings — the player's own (menu.asm, the event's
    grid; phase 2: before it a rival stopped only at 15)."""
    return [min(c, max(0, v + tune * d))
            for v, d, c in zip(C.CARS[model][6], C.RIVAL_TUNE, C.ceilings(model))]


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
        aispdd = min(255, self.u16(self.off["AISPDD"] + 2 * grip) >> 1)     # (int9: dirt)
        if driver is None:
            return {"VMAX": vmax, "ACCROW": accrow, "AISPD": aispd, "AISPDD": aispdd, "AITOP": vmax}
        _n, corner, share = C.DRIVERS[driver]
        cb, tb = int(round(corner * 128)), min(255, int(round(share * 256)))
        aispd = min(255, (cb * aispd) >> 7)
        aispdd = min(255, (cb * aispdd) >> 7)
        aitop = ((tb * (vmax & 255)) >> 8) + tb * (vmax >> 8)
        return {"VMAX": vmax, "ACCROW": accrow, "AISPD": aispd, "AISPDD": aispdd, "AITOP": aitop}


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
    laps = LM.predict(data().track(track), r["AISPD"], r["AITOP"], r["ACCROW"], line, laps=2,
                      aispdd=r["AISPDD"])
    return laps[1] / 60.0


@lru_cache(maxsize=None)
def flat_share(track: int, model: int, tune: int, driver: int, line: int) -> float:
    """the share of the lap's stations where a rival alone on `line` is held
    by its top speed (AITOP), not by the line's corner pace (lines_model's
    target)."""
    r = tables().car(model, tune, driver)
    tr = data().track(track)
    return sum(tr.target(line, st, r["AISPD"], r["AITOP"], r["AISPDD"]) >= r["AITOP"]
               for st in range(tr.S)) / tr.S


def pair_bound(track: int, passer: tuple, passer_line: int, held: tuple, held_line: int) -> bool:
    """True where PAIR_TOP binds the pair: both cars flat out on FLAT_OUT of
    the stations or more. passer / held: (model, tune, driver)."""
    return (flat_share(track, *passer, passer_line) >= FLAT_OUT
            and flat_share(track, *held, held_line) >= FLAT_OUT)


def pair_ok(track: int, passer: tuple, passer_line: int, held: tuple, held_line: int) -> bool:
    """the flat-out pair rule: the passer has PAIR_TOP of the held car's top
    speed, or the pair is not flat out."""
    if not pair_bound(track, passer, passer_line, held, held_line):
        return True
    return tables().car(*passer)["AITOP"] >= PAIR_TOP * tables().car(*held)["AITOP"]


def pair_breaks(track: int, field) -> list:
    """the field's designed pairs that break the flat-out pair rule:
    [(passer, held, passer AITOP, held AITOP)], cars numbered 1..4."""
    out = []
    for a, b in PAIRS:
        pa, pb = tuple(field[a - 1][i] for i in (0, 1, 3)), tuple(field[b - 1][i] for i in (0, 1, 3))
        if not pair_ok(track, pa, LINE_BY_CAR[a], pb, LINE_BY_CAR[b]):
            out.append((a, b, tables().car(*pa)["AITOP"], tables().car(*pb)["AITOP"]))
    return out


def load_laps(path: Path = LAPS_JSON) -> dict:
    return json.loads(path.read_text())


def player(laps: dict, track: int, model: int, parts=(), drivers=None):
    """(lap, driver): the quickest of `drivers` in that build on that circuit
    (solo_laps.json); raises KeyError naming what is not measured."""
    circ = C.TRACK_NAMES[track]
    lv = B.key(B.levels(model, parts))
    got = laps["laps"].get(circ, {}).get(lv, {})
    import solo_laps
    drivers = drivers or solo_laps.drivers(circ)
    miss = [d for d in drivers if d not in got]
    if miss:
        raise KeyError(f"{circ} {lv}: no lap by {miss} (tools/fgt/solo_laps.py measure)")
    return min((got[d], d) for d in drivers)


def drivers_for(track: int) -> list:
    """the drivers a field on this circuit may have: on an ALL-OUT circuit
    (gen_game_data.py ALL_OUT_TRACKS) only those who take every corner at
    the line's pace or more and use all of the car's top speed — the owner's
    "those cars should go ALL out there, full speed"; elsewhere any driver.
    (Phase 2: with the rivals held to their cars' ceilings, an AEGIR LM at
    its ceiling driven by the ACE laps no quicker than the player's stock
    AEGIR LM on SUNSET BAY, and 6 % slower than a MERIDIAN GT at its
    ceiling on SAKURA RING: the last events' pole cars need the quicker
    cornering drivers round 4 added for NEON HARBOR.)"""
    if track in C.ALL_OUT_TRACKS:
        return [d for d, (_n, corner, top) in enumerate(C.DRIVERS) if corner >= 1.0 and top >= 1.0]
    return list(range(len(C.DRIVERS)))


def rules(e: int, laps: dict, hard: bool = False) -> dict:
    """The event's inputs and the pole car's window (a lap, s): lo..hi."""
    name, track, nlaps, _cls, _prize, rivals = C.EVENTS[e]
    m = CLASS_CAR[e]
    s0 = player(laps, track, m, (), ("sweep",))[0]
    sb = player(laps, track, m)
    cmax = player(laps, track, m, B.ceiling(m))
    out = {"name": name, "track": track, "laps": nlaps, "s0": s0, "stock_best": sb, "ceiling": cmax,
           "stock_vmax": tables().car(m, 0, None)["VMAX"], "rivals": rivals}
    if not hard:
        reach = []
        for rm, rp in B.reach(e):
            try:
                reach.append((player(laps, track, rm, rp), rm, rp))
            except KeyError:
                pass                              # (a build another one matches or beats: unmeasured)
        r2 = min(reach)
        out["reach"] = r2
        p, q = start_cost(e, False), REACH_COST.get(e, START_COST_DEFAULT)
        hi = min(r2[0][0] + (REACH_WIN + q) / nlaps, s0 * (1 - LEAD_MIN))
        lo = cmax[0] + (CEIL_WIN + p) / nlaps
        if track in C.ALL_OUT_TRACKS:
            # NEON HARBOR: no reach car wins — it is ALLOUT_WIN behind at the flag
            hi = min(hi, r2[0][0] + (q - ALLOUT_WIN) / nlaps)
        out["lo"], out["hi"] = lo, hi
        # the middle of the window; where it is empty (a reach car as quick
        # as the class car at its ceiling, or quicker from the back of the
        # grid) rule 1 first: the ceiling car wins, the reach car's margin
        # is what is left (the record's tables)
        out["aim"] = (lo + hi) / 2 if lo <= hi else lo
    else:
        pb = B.plausible(e)
        pl = player(laps, track, *pb)
        out["plausible"] = (pl, pb)
        lo = pl[0] + (HARD_WIN + start_cost(e, True)) / nlaps
        hi = sb[0] * (1 - LEAD_MIN)
        if e < 3:
            pu = B.purse()
            pp = player(laps, track, *pu)
            out["purse"] = (pp, pu)
            hi = min(hi, pp[0] * (1 - HARD_PURSE_LEAD))
        out["lo"], out["hi"] = lo, hi
        # the hardest pole car the plausible build still beats; where that is
        # slower than the stock class car (WORLD GP 2: HARD's money has no
        # AEGIR LM yet) the plausible build's win is the rule kept
        out["aim"] = lo
    out["conflict"] = out["lo"] > out["hi"]
    return out


def design(e: int, laps: dict, hard: bool = False, pair_rule: bool = True) -> list:
    """five rivals (model, tune, paint, driver), the back of the grid first.
    `pair_rule`: the flat-out pair rule (PAIR_TOP, int6); False designs as
    int5 did (the fields designed before it, kept while the owner plays them:
    tests/test_fgt_tools.py PAIR_RULE_PENDING)."""
    r = rules(e, laps, hard)
    tr = r["track"]
    s0 = r["s0"]
    tunes = HARD_TUNES if hard else 4
    cands = [(m, tu, dr) for m in range(len(C.CARS)) for tu in range(tunes) for dr in drivers_for(tr)]
    # the pole car: the candidate nearest the aim inside the window
    inside = [c for c in cands if r["lo"] <= flying(tr, *c, 0) <= r["hi"]]
    lap = lambda c: flying(tr, *c, 0)  # noqa: E731
    if hard:
        # HARD's plausible build wins: the pole car no quicker than the low end
        pool = inside or [c for c in cands if lap(c) >= r["lo"]] or cands
    else:
        # an empty window (a reach car as quick as the class car at its
        # ceiling: the rules split the difference) or none inside it: the
        # ceiling car still wins by half a second at least, and on the
        # all-out circuit no reach car wins at all
        floor = r["ceiling"][0] + (0.5 + start_cost(e, False)) / r["laps"]
        pool = inside or [c for c in cands if lap(c) >= floor and
                          (tr not in C.ALL_OUT_TRACKS or lap(c) <= r["hi"])] \
            or [c for c in cands if lap(c) >= floor] or cands
    lead = min(pool, key=lambda c: (abs(flying(tr, *c, 0) - r["aim"]), c[1], c))
    picks, times = {5: lead}, {5: flying(tr, *lead, 0)}
    used_cars, used_drv = {(lead[0], lead[1])}, {lead[2]: 1}
    targets = HARD_TARGETS if hard else TARGETS
    cap = None if hard else (PASSABLE_ALLOUT if tr in C.ALL_OUT_TRACKS else PASSABLE) * r["stock_vmax"]
    if cap is not None:
        # where every car the stock car can pass on a straight is slower than
        # the targets (a flat-out circuit: SAKURA RING), the targets move with
        # the quickest of them, so the overlaps for passing are kept
        quick = min(flying(tr, *c, 2) for c in cands if tables().car(*c)["AITOP"] <= cap)
        s0 = max(s0, quick / (1 + min(targets)) * (1 + 0.005))
    # the most top speed a car 1..4 may have: a held car leaves PAIR_TOP of
    # its own below it for its passer
    room = cap if cap is not None else max(tables().car(*c)["AITOP"] for c in cands)
    # car 4, then 3, 2, 1: each its target, none quicker than the pole car,
    # and each at least SPACE from its neighbour on the grid ahead
    for k in (4, 3, 2, 1):
        want = s0 * (1 + targets[k - 1])
        need_car = len(used_cars) + (k - 1) < 3
        need_drv = len(used_drv) + (k - 1) < 4
        own = r["rivals"][k - 1][0] if hard else None
        floor = times[5] * (1 + SPACE)
        best = None
        for c in cands:
            if need_car and (c[0], c[1]) in used_cars or need_drv and c[2] in used_drv:
                continue
            if cap is not None and tables().car(*c)["AITOP"] > cap:
                continue
            if pair_rule and k in (1, 3) and not pair_ok(tr, c, LINE_BY_CAR[k], picks[k + 1], LINE_BY_CAR[k + 1]):
                continue
            if pair_rule and k in (2, 4) and flat_share(tr, *c, LINE_BY_CAR[k]) >= FLAT_OUT \
                    and tables().car(*c)["AITOP"] * PAIR_TOP > room:
                continue                                  # (no passer could be quick enough)
            tt = flying(tr, *c, LINE_BY_CAR[k])
            if tt < floor or abs(tt / times[k + 1] - 1) < SPACE:
                continue
            cost = abs(tt / want - 1) + 0.006 * ((c[0], c[1]) in used_cars) \
                + 0.004 * used_drv.get(c[2], 0) + 0.0005 * c[1] \
                + (0.003 * (c[0] != own) if own is not None else 0)
            if best is None or cost < best[0]:
                best = (cost, c)
        assert best is not None, f"event {e} hard {hard}: no car {k} meets the rules"
        c = best[1]
        picks[k], times[k] = c, flying(tr, *c, LINE_BY_CAR[k])
        used_cars.add((c[0], c[1]))
        used_drv[c[2]] = used_drv.get(c[2], 0) + 1
    return [(picks[k][0], picks[k][1], r["rivals"][k - 1][2], picks[k][2]) for k in (1, 2, 3, 4, 5)]


def show(e: int, laps: dict, field, hard=False) -> None:
    r = rules(e, laps, hard)
    tr, s0 = r["track"], r["s0"]
    t = [flying(tr, m, tu, dr, LINE_BY_CAR[k + 1]) for k, (m, tu, _p, dr) in enumerate(field)]
    print(f"{e:2d} {r['name']:13s} {'HARD ' if hard else ''}sweep {s0:6.2f} | "
          + " ".join(f"{x:6.2f}({100 * (x / s0 - 1):+5.1f}%)" for x in t)
          + f" | pole window {r['lo']:.2f}..{r['hi']:.2f}{' CONFLICT' if r['conflict'] else ''}")


def describe_rules(e: int, laps: dict, hard: bool) -> str:
    r = rules(e, laps, hard)
    n = r["laps"]
    s = (f"{e:2d} {r['name']:13s} {'HARD' if hard else 'NORMAL'}: stock sweep {r['s0']:.2f}, "
         f"stock best {r['stock_best'][0]:.2f} ({r['stock_best'][1]}), ceiling {r['ceiling'][0]:.2f} "
         f"({r['ceiling'][1]})")
    if not hard:
        (t, d), rm, rp = r["reach"]
        s += f", reach {t:.2f} ({d}, {C.CARS[rm][0]} {B.key(B.levels(rm, rp))})"
    else:
        (t, d), pb = r["plausible"]
        s += f", plausible {t:.2f} ({d}, {B.describe(*pb)})"
        if "purse" in r:
            (t, d), pu = r["purse"]
            s += f", purse {t:.2f} ({d})"
    s += f"\n     pole window {r['lo']:.2f}..{r['hi']:.2f} a lap ({n} laps){' — CONFLICT' if r['conflict'] else ''}"
    return s


def write_fields(events, laps: dict, hard: bool) -> None:
    """The designed fields into tools/fgt/gen_game_data.py, in place: each
    event's rivals list in EVENTS (NORMAL) or its line in HARD_FIELDS."""
    import re
    p = ROOT / "tools" / "fgt" / "gen_game_data.py"
    src = p.read_text()
    for e in events:
        f = design(e, laps, hard)
        txt = "[" + ", ".join(f"({m}, {tu}, {pa}, {d})" for m, tu, pa, d in f) + "]"
        name = C.EVENTS[e][0]
        if hard:
            pat = re.compile(r"^(    )\[[^\n]*\],(\s*# " + re.escape(name) + r")$", re.M)
            src, n = pat.subn(lambda mo: f"{mo.group(1)}{txt},{mo.group(2)}", src)
        else:
            pat = re.compile(r"(\(\"" + re.escape(name) + r"\",[^\n]*\n     )\[[^\n]*\]\),")
            src, n = pat.subn(lambda mo: f"{mo.group(1)}{txt}),", src)
        assert n == 1, f"{name}: the field's line was not found once ({n})"
        print(f"{e:2d} {name}: {txt}")
    p.write_text(src)


def main() -> int:
    import lines_bake
    assert lines_bake.LINE_BY_CAR == LINE_BY_CAR, "field_design: LINE_BY_CAR differs from the bake's"
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--laps", type=Path, default=LAPS_JSON)
    ap.add_argument("--design", action="store_true")
    ap.add_argument("--rules", action="store_true")
    ap.add_argument("--hard", action="store_true", help="the HARD fields (gen_game_data.py HARD_FIELDS)")
    ap.add_argument("--only", default=",".join(str(e) for e in range(len(C.EVENTS))))
    ap.add_argument("--write", action="store_true",
                    help="with --design: write the fields into gen_game_data.py (EVENTS, HARD_FIELDS)")
    a = ap.parse_args()
    laps = load_laps(a.laps)
    if a.design and a.write:
        write_fields([int(x) for x in a.only.split(",")], laps, a.hard)
        return 0
    for e in (int(x) for x in a.only.split(",")):
        if a.rules:
            print(describe_rules(e, laps, a.hard))
            continue
        f = design(e, laps, a.hard) if a.design else (C.HARD_FIELDS[e] if a.hard else C.EVENTS[e][5])
        show(e, laps, f, a.hard)
        print("     [" + ", ".join(f"({m}, {tu}, {p}, {d})" for m, tu, p, d in f) + "]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
