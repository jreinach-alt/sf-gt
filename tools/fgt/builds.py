#!/usr/bin/env python3
"""builds.py — the cars a player can bring to an event, from the catalogue.

    python3 tools/fgt/builds.py          # every event's builds and what they cost

Phase 2's balance rules (docs/fgt/design.md §1.2 "The fields") name cars a
player has, not cars the designer imagines; this module makes each of them
from the catalogue (tools/fgt/gen_game_data.py), so a change to a part, a
price, a list or a ceiling changes the builds the fields are designed and
tested against (tuning audit-2 A2-3: round 4's were typed by hand and went
stale):

  * STOCK      the event's class car (field_design.CLASS_CAR) with no part;
  * PLUS2      the class car with the two parts of its list that make it
               quickest (TOP, then GRIP, then ACC — what a lap is measured
               to buy: design §1.1 — the cheaper pair on a tie);
  * CEILING    the class car with its whole list (its ceilings);
  * REACH      every car of the event's class or a lower one, each with its
               PLUS2 pair: the cars a new career can bring with one or two
               parts (round 4's rule for NEON HARBOR, the owner: "GLACIER
               and BISON count as reachable");
  * PURSE      the quickest build a new career's START_CREDITS buy (any car
               and parts at catalogue prices);
  * PLAUSIBLE  HARD's earnings model: the quickest build the credits a HARD
               career plausibly has by the event buy (earnings()).

"Quickest" is ranked by a lap estimate: by `rank`, a function of the five
levels (field_design.py passes the measured-lap model of the circuit), else
the stat order above. Every build's laps are then MEASURED (solo_laps.py).
"""
from __future__ import annotations

import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import gen_game_data as C  # noqa: E402

# the car a player without a tuned garage would bring to each event: the
# cheapest that is not out of its class there
CLASS_CAR = [0, 0, 1, 2, 3, 4, 5, 5, 6, 6, 7, 7]
CLASS = "CBAS"

# HARD's earnings model (the owner's HARD rule: "each event is winnable after
# the earnings a player would plausibly have by then"): the purse, one win
# of every event before, and REPLAYS second places in this one — a player
# races an event it cannot win yet a few times, on the podium, before it
# has the car that wins it (round 4's "up to six replays").
REPLAYS = 6


def stat_rank(levels) -> tuple:
    """the default order of builds: TOP, then GRIP, then ACC (larger first)."""
    return (-levels[1], -levels[2], -levels[0], -levels[3] - levels[4])


def price(model: int, parts=()) -> int:
    return C.CARS[model][5] + sum(C.PARTS[p][2] for p in parts)


class Build(tuple):
    """A car's five levels, and what else its lap depends on since int9: the
    model (its engine and gearbox: tools/fgt/gearing.py) and its gearbox
    slot (1: its class's gearbox part fitted). Compares and unpacks as the
    five levels."""

    def __new__(cls, lv, model: int, slot: int = 0, final: int = 0):
        b = super().__new__(cls, tuple(lv))
        b.model, b.slot, b.final = model, slot, final
        return b


def levels(model: int, parts=(), final: int = 0) -> Build:
    return Build(C.tuned_levels(model, parts), model, C.gear_slot(model, parts), final)


def key(levels_) -> str:
    """a lap's key in solo_laps.json: the five levels, A/T/G/B/H, then (since
    int9: a lap is the levels AND the car's engine and gearbox) @MODEL.SLOT,
    and .FINAL when the final drive is not the standard one."""
    k = "/".join(str(v) for v in levels_)
    if isinstance(levels_, Build):
        k += f"@{levels_.model}.{levels_.slot}"
        if levels_.final:
            k += f".{levels_.final}"
    return k


def parse_key(k: str) -> tuple:
    """(levels, model or None, slot, final) from a key."""
    lv, _, g = k.partition("@")
    parts = [int(x) for x in g.split(".")] if g else []
    return ([int(v) for v in lv.split("/")], parts[0] if parts else None,
            parts[1] if len(parts) > 1 else 0, parts[2] if len(parts) > 2 else 0)


def plus2(model: int, rank=stat_rank) -> tuple:
    """the two parts of the car's list that make it quickest (the cheaper
    pair when two rank alike)."""
    best = None
    for pr in combinations(C.valid_parts(model), 2):
        k = (rank(levels(model, pr)), price(model, pr))
        if best is None or k < best[0]:
            best = (k, pr)
    return best[1]


def ceiling(model: int) -> tuple:
    return tuple(C.valid_parts(model))


def class_of(model: int) -> int:
    return CLASS.index(C.CARS[model][1])


def reach(event: int, rank=stat_rank) -> list:
    """(model, parts): every car of the event's class or a lower one with
    its PLUS2 pair."""
    top = class_of(CLASS_CAR[event])
    return [(m, plus2(m, rank)) for m in range(len(C.CARS)) if class_of(m) <= top]


def best_build(budget: int, rank=stat_rank, models=None) -> tuple:
    """(model, parts): the quickest build `budget` credits buy — any car,
    any subset of its list (the cheaper on a tie)."""
    best = None
    for m in (range(len(C.CARS)) if models is None else models):
        if C.CARS[m][5] > budget:
            continue
        lst = C.valid_parts(m)
        for r in range(len(lst) + 1):
            for sub in combinations(lst, r):
                cost = price(m, sub)
                if cost > budget:
                    continue
                k = (rank(levels(m, sub)), cost)
                if best is None or k < best[0]:
                    best = (k, (m, sub))
    return best[1]


def resale(model: int) -> int:
    """what the dealer pays for a car (gen_game_data fgt_sell_tab: its parts
    are not paid for)."""
    return C.CARS[model][5] * C.SELL_PERCENT // 100 // 10 * 10


def career(rank=stat_rank) -> list:
    """HARD's earnings model, event by event: [(credits in hand before the
    event's purchases, the build it races and wins with, its price)]. A
    career starts with START_CREDITS and no car; before each event it races
    it REPLAYS times and is second each time (that event's second prize),
    then makes the quickest build it can afford — more parts for the car it
    has, or that car sold (at the dealer's price; its parts are lost) for
    another — and wins the event (the winner's prize)."""
    out, cash, car = [], C.START_CREDITS, None
    for e, ev in enumerate(C.EVENTS):
        cash += REPLAYS * ev[4][1]
        opts = []
        if car is not None:
            m, have = car
            rest = [p for p in C.valid_parts(m) if p not in have]
            for r in range(len(rest) + 1):
                for sub in combinations(rest, r):
                    cost = sum(C.PARTS[p][2] for p in sub)
                    if cost <= cash:
                        b = (m, tuple(sorted(have + sub)))
                        opts.append(((rank(levels(*b)), cost), b, cost))
        budget = cash + (resale(car[0]) if car is not None else 0)
        nb = best_build(budget, rank)
        opts.append(((rank(levels(*nb)), price(*nb) - (budget - cash)), nb, price(*nb) - (budget - cash)))
        _k, build, spent = min(opts, key=lambda o: o[0])
        out.append((cash, build, spent))
        cash -= spent
        car = build
        cash += ev[4][0]
    return out


def earnings(event: int, rank=stat_rank) -> int:
    """HARD: the credits in hand at `event` before its purchases (career())."""
    return career(rank)[event][0]


def purse(rank=stat_rank) -> tuple:
    return best_build(C.START_CREDITS, rank)


def plausible(event: int, rank=stat_rank) -> tuple:
    """the build HARD's earnings model wins `event` with (career())."""
    return career(rank)[event][1]


def describe(model: int, parts=()) -> str:
    names = ", ".join(C.PARTS[p][0] for p in parts) or "no parts"
    return f"{C.CARS[model][0]} + {names} ({key(levels(model, parts))}, {price(model, parts):,} CR)"


def main() -> int:
    print(f"PURSE ({C.START_CREDITS:,} CR): {describe(*purse())}")
    for e, ev in enumerate(C.EVENTS):
        m = CLASS_CAR[e]
        print(f"{e:2d} {ev[0]:13s} class car {C.CARS[m][0]}")
        print(f"     PLUS2     {describe(m, plus2(m))}")
        print(f"     CEILING   {describe(m, ceiling(m))}")
        print(f"     PLAUSIBLE ({earnings(e):,} CR) {describe(*plausible(e))}")
        print("     REACH     " + "; ".join(f"{C.CARS[rm][0]} {key(levels(rm, rp))}" for rm, rp in reach(e)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
