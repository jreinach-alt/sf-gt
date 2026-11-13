#!/usr/bin/env python3
"""field_sweep.py — where does the event's stock car finish, driven by a script?

    python3 tools/fgt/field_sweep.py                 # all twelve events
    python3 tools/fgt/field_sweep.py 0,3 --trace 60  # two events, a line a second
    python3 tools/fgt/field_sweep.py --frozen DIR    # a copy of build/ made earlier
    python3 tools/fgt/field_sweep.py --laps          # ...and every car's lap times

The check on tools/fgt/field_estimate.py's fields: each event is raced on the
emulator in the car the event is meant for (field_estimate.CLASS_CAR, no
parts) by a scripted driver, and the place it finishes in is printed. A
whole race takes about as long as it does to play; `--frozen DIR` reads the
ROM, the assets and the symbol map from DIR (forge_gt.sfc, assets/,
symbol_map.json) so that the tree can be rebuilt while a sweep runs.

THE DRIVER, and what it is not. It aims two waypoints on along the racing
line, holds the speed the line advises for its car over the next eight
waypoints (braking for the ones it can see coming), and — the part that
matters — PULLS OUT TO PASS: a slower car close ahead on its line moves its
aim PASS_OFF texels to one side until it is by, and to the other side if
that put it on the grass. Without that it queues behind the slowest rival
for the whole race and the sweep measures the driver, not the field (the
first two sweeps of this tool's life did exactly that). PASS_OFF matters as
much: at 22 texels the pass is on the grass on SUNSET BAY and the stock car
finishes fifth; at 18 it is second. It is a careful, unimaginative driver:
it never defends, never dives up the inside, and never uses the handbrake.
Its finishing place is a floor for a careful player, not a prediction.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "vendor"))
import play  # noqa: E402
from field_estimate import CLASS_CAR  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402

SR = MemoryType.SnesSaveRam
PASS_OFF = 18.0          # texels beside the line while passing
EV_RESCUE = 1 << 9


def wrap(d: float) -> float:
    return ((d + 2048) % 4096) - 2048


def pad_for(g, cars, path, state) -> tuple:
    """This tick's pad for the player's car, and the car it is blocked by."""
    c = cars[0]
    n = len(path)
    wp = c["WP"]
    tx, ty = path[(wp + 2) % n][:2]
    # ---- overtaking: a slower car close ahead on our line -> a line beside it
    h = c["H"] / 65536.0 * 2 * math.pi
    fx, fy = math.sin(h), -math.cos(h)
    rx, ry = math.cos(h), math.sin(h)
    blocked = None
    for r in cars[1:]:
        ex, ey = wrap(r["X"] - c["X"]), wrap(r["Y"] - c["Y"])
        fwd, lat = ex * fx + ey * fy, ex * rx + ey * ry
        if -14 < fwd < 90 and abs(lat) < 30 and r["SPD"] < c["SPD"] + 40:
            if blocked is None or fwd < blocked[0]:
                blocked = (fwd, lat)
    if blocked:
        if not state["side"]:
            state["side"] = -1 if blocked[1] > 3 else 1
        state["hold"] = 20
    elif state["hold"]:
        state["hold"] -= 1
        if not state["hold"]:
            state["side"] = 0
    if state["side"] and c["SURF"] >= 2 and not state["flip"]:
        state["side"], state["flip"] = -state["side"], 40     # on the grass: the other side
    if state["flip"]:
        state["flip"] -= 1
    if state["side"]:
        ax, ay = path[(wp + 1) % n][:2]
        bx, by = path[(wp + 3) % n][:2]
        ux, uy = wrap(bx - ax), wrap(by - ay)
        ul = math.hypot(ux, uy) or 1.0
        tx += -uy / ul * PASS_OFF * state["side"]
        ty += ux / ul * PASS_OFF * state["side"]
    pad = {}
    want = math.degrees(math.atan2(wrap(tx - c["X"]), -wrap(ty - c["Y"]))) % 360.0
    err = ((want - c["H"] / 65536.0 * 360.0 + 180.0) % 360.0) - 180.0
    if err > 1.2:
        pad["right"] = True
    elif err < -1.2:
        pad["left"] = True
    # ---- the speed to be doing now so as to make every advised speed ahead
    brake = max(c["BRAKE"], 1)
    target = 1e9
    for k in range(1, 9):
        adv = path[(wp + k) % n][3] * 8 * c["AISPD"] / 128.0
        dist = 48.0 * max(k - 1, 0) + 10
        target = min(target, math.sqrt(adv * adv + 2.0 * brake * 0.8 * dist * 256.0))
    if c["SPD"] > target + 24:
        pad["y"] = True
    elif c["SPD"] < target:
        pad["b"] = True
    return pad, blocked


def race(event: int, trace: int, laps: bool = False) -> str:
    with Machine(str(play.ROM)) as m:
        size = m.get_memory_size(SR)
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(size)))   # an unformatted battery
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
        g.enter_event(event)
        path = g.load_path(g.g8("US_TRACK"))
        state = {"side": 0, "hold": 0, "flip": 0}
        frames = off = rescues = 0
        cars = g.cars()
        crossed = [[] for _ in cars]             # per car: the tick each lap began
        seen_lap = [c["LAP"] for c in cars]
        while frames < 40000 and g.scene() == 2:
            cars = g.cars()
            pad = {}
            if g.race("US_PHASE") == 1:
                pad, blocked = pad_for(g, cars, path, state)
                c = cars[0]
                for i, r in enumerate(cars):
                    if r["LAP"] != seen_lap[i]:
                        seen_lap[i] = r["LAP"]
                        crossed[i].append(frames)
                off += c["SURF"] >= 2
                rescues += bool(g.race("US_EV") & EV_RESCUE)
                frames += 1
                if trace and frames % trace == 0:
                    print(f"  t {frames / 60:6.1f} lap {c['LAP']} wp {c['WP']:3d} spd {c['SPD']:4d} "
                          f"place {g.race('US_PLACE')} side {state['side']:2d} "
                          f"blocked {None if not blocked else (round(blocked[0]), round(blocked[1]))} | "
                          + " ".join(f"{r['LAP']}/{r['WP']:3d}:{r['SPD']:4d}" for r in cars[1:]), flush=True)
            m.advance(1, pad1=pad)
        place = g.g8("US_RES_PLACE")
        out = (f"event {event:2d} car {CLASS_CAR[event]}: place {place} in {frames / 60:6.1f} s, "
               f"off the road {100 * off / max(frames, 1):.0f} % of it, rescues {rescues}")
        if laps:
            # flying laps only (the first crossing is the start line, a few ticks in)
            for i, at in enumerate(crossed):
                times = [(b - a) / 60.0 for a, b in zip(at, at[1:])]
                out += f"\n  laps {event} {i} " + " ".join(f"{t:.2f}" for t in times)
        return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("events", nargs="?", default=",".join(str(e) for e in range(12)))
    ap.add_argument("--frozen", type=Path, help="read the ROM, assets and symbol map from this copy")
    ap.add_argument("--trace", type=int, default=0, help="print the pack every N race ticks")
    ap.add_argument("--laps", action="store_true", help="print every car's flying lap times")
    a = ap.parse_args()
    if a.frozen:
        play.ROM = a.frozen / "forge_gt.sfc"
        play.ASSETS = a.frozen / "assets"
        play.load_map = lambda: json.loads((a.frozen / "symbol_map.json").read_text())
    for e in (int(x) for x in a.events.split(",")):
        print(race(e, a.trace, a.laps), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
