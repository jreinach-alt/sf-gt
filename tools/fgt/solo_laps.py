#!/usr/bin/env python3
"""solo_laps.py — measured solo flying laps, by circuit, levels and driver.

    python3 tools/fgt/solo_laps.py need                 # what the designers need and lack
    python3 tools/fgt/solo_laps.py measure --frozen DIR [--slots 2] [--only CIRCUIT]
    python3 tools/fgt/solo_laps.py add RESULTS.jsonl... # merge results measured elsewhere
    python3 tools/fgt/solo_laps.py tuning               # write tools/fgt/tuning_laps.json
    python3 tools/fgt/solo_laps.py floor --frozen DIR --only CIRCUIT [--before]
                                                        # stamp keys measured on DIR's floor

A lap is a function of the car's five stat levels and, since int9, its
engine and gearbox (its model and gearbox slot: tools/fgt/gearing.py — the
driving model reads nothing else of a car: tuning phase 1's remediation,
verified to the hundredth on cars bought through the pad), so every lap is
measured by writing the rows they select into the player's car record at
the green, the rivals parked away: `field_sweep.py --flying 1 --levels`, the
car put on the line before the circuit's slowest bend at its top speed and
timed over a lap from just past it (the same flying lap as a standing lap
then a flying one, `--solo --stop-laps 2`, in about half the time), by each driver of the
bracket (field_sweep.DRIVERS: sweep, late, late3, brake — the owner's
"design against the best of the bracket"; late10 and late15, the walls'
riders, measured and reported apart).

tools/fgt/solo_laps.json: {"how", "roms": {circuit: md5}, "laps": {circuit:
{"A/T/G/B/H@MODEL.SLOT": {driver: flying lap, s}}}, "floors": {circuit:
{key: floor hash}}} (builds.key; a key of levels alone is a lap measured
before int9's gearing). (int17) A key's floor hash (floor_hash: the
circuit's map, flags and path blobs, what a lap is driven on) says which
floor it was measured on, so laps are compared only on the same floor
(tests/test_forge_gt_gearing.py); `measure` stamps it, `floor` stamps keys
measured before it was kept. The levels a designer needs come
from the catalogue (tools/fgt/builds.py): every car stock and at its
ceiling on the four tuning circuits, and on each event's circuit its class
car stock / PLUS2 / ceiling, the REACH cars, the purse's and HARD's
plausible builds. A catalogue change makes `need` list what to measure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import builds as B  # noqa: E402
import gen_game_data as C  # noqa: E402

DB = ROOT / "tools" / "fgt" / "solo_laps.json"
TUNING = ROOT / "tools" / "fgt" / "tuning_laps.json"
BRACKET = ("sweep", "late", "late3", "brake")
# The bracket drivers measured on each circuit (the owner's instruction: the
# drivers that decide it). All four were measured on a sample of cars first
# (stock and maxed, eight to fifteen level sets a circuit: the record, §3);
# where one never came within 0.4 % of the quickest it was dropped there:
# SUNSET BAY's sweep and brake (late3 or late the quickest on every set),
# PINE RIDGE's late and late3 (off the road on the esses, 2-5 % slower).
CIRCUIT_DRIVERS = {"SUNSET BAY": ("late3", "late"), "PINE RIDGE": ("sweep", "brake"),
                   "RED MESA": BRACKET, "SAKURA RING": BRACKET, "NEON HARBOR": BRACKET,
                   "GRAND CIRCUIT": BRACKET,
                   # (new tracks) a new circuit: the whole bracket until a
                   # driver is shown never to decide it there
                   # (phase 3a) each new floor's SUITED drivers — those that lap it
                   # clean (no wall, no rescue, no fish-out, on the road: the
                   # flying laps print it), measured on the clean build: late
                   # fishes out on GREYWALL DAM, puts a wheel on the snow on ICE
                   # MIRROR and hits the walls on SEVEN ARCHES at GRIP 10; on MAPLE
                   # KNOT the whole bracket ran on the grass and into the hedges
                   # (off 7-15 %) and the careful driver 8 % under the advised
                   # corner speed laps quicker and clean; the corridor line (out,
                   # in, out) on the two wide courses
                   "RUNWAY 27": BRACKET + ("corridor",), "ICE MIRROR": ("sweep", "late3", "brake", "corridor"),
                   "MAPLE KNOT": ("careful92",), "GREYWALL DAM": ("sweep", "late3", "brake"),
                   "SEVEN ARCHES": ("sweep",)}   # (late3 and brake hit the walls at GRIP 10 and 11 too)
# (phase 3a) the careful driver of the podium rule, by circuit (else sweep)
CAREFUL = {"MAPLE KNOT": "careful92"}


def careful(circuit: str) -> str:
    return CAREFUL.get(circuit.removesuffix(" REVISIT"), "sweep")


def drivers(circuit: str) -> tuple:
    # (revisits) a revisit layout ("<circuit> REVISIT") races its circuit's bracket
    return CIRCUIT_DRIVERS.get(circuit.removesuffix(" REVISIT"))
WALL = ("late10", "late15")
# the circuits the class overlap is held on (tuning_laps.json), each with an
# event that runs on it (any: the rivals are parked, the laps are the car's)
# (new tracks: SUNSET BAY's was event 6, its revisit — RUNWAY 27's event now;
# event 0 runs on SUNSET BAY's first visit, where its tuning laps were driven
# since int9's wide straights: the rows' floor hashes say so)
TUNING_CIRCUITS = {"SUNSET BAY": 0, "PINE RIDGE": 1, "RED MESA": 4}
CIRCUIT_EVENT = {C.TRACK_NAMES[C.EVENTS[e][1]]: e for e in range(len(C.EVENTS) - 1, -1, -1)}


def load() -> dict:
    if DB.exists():
        return json.loads(DB.read_text())
    return {"how": __doc__.split("\n\n")[2], "roms": {}, "laps": {}}


def save(db: dict) -> None:
    DB.write_text(json.dumps(db, indent=1, sort_keys=True) + "\n")


def floor_hash(assets: Path, circuit: str) -> str:
    """The floor a lap is driven on, as a short hash: the circuit's map,
    flags (each tile's surface) and path (the waypoints the drivers follow)
    blobs, from a build's assets directory (build/assets/fgt, or a frozen
    copy's `assets`). Not the ROM md5, which moves with any change."""
    t = C.TRACK_NAMES.index(circuit)
    h = hashlib.sha1()
    for part in ("map", "flags", "path"):
        h.update((Path(assets) / f"fgt_track{t}_{part}.bin").read_bytes())
    return h.hexdigest()[:12]


def lap(db: dict, circuit: str, levels, driver: str):
    k = levels if isinstance(levels, str) else B.key(levels)
    return db["laps"].get(circuit, {}).get(k, {}).get(driver)


def best(db: dict, circuit: str, levels, drivers_=None):
    """(lap, driver): the quickest of the circuit's bracket drivers (or
    `drivers_`) at these levels, or None if any of them is unmeasured."""
    got = [(lap(db, circuit, levels, d), d) for d in (drivers_ or drivers(circuit))]
    if any(t is None for t, _d in got):
        return None
    return min(got)


def needed() -> dict:
    """{circuit: {levels: set(drivers)}}: every lap the designers read."""
    want = {}

    def add(circ, lv, ds=None):
        want.setdefault(circ, {}).setdefault(B.key(lv), set()).update(ds or drivers(circ))
    for circ in TUNING_CIRCUITS:
        for m in range(len(C.CARS)):
            add(circ, B.levels(m))
            add(circ, B.levels(m, B.ceiling(m)))
    for e, ev in enumerate(C.EVENTS):
        circ = C.TRACK_NAMES[ev[1]]
        m = B.CLASS_CAR[e]
        for parts in ((), B.plus2(m), B.ceiling(m)):
            add(circ, B.levels(m, parts))
        add(circ, B.levels(m), tuple(drivers(circ)) + (careful(circ),))   # the careful driver: the podium rule
        # the REACH builds no other one matches or beats on every level (a
        # lap is a function of the levels, and no level is ever slower)
        rl = [B.levels(rm, rp) for rm, rp in B.reach(e)]
        for lv in rl:
            if not any(o != lv and all(x >= y for x, y in zip(o, lv)) for o in rl):
                add(circ, lv)
        if e < 3:
            add(circ, B.levels(*B.purse()))
        add(circ, B.levels(*B.plausible(e)))
    return want


def missing(db: dict) -> list:
    out = []
    for circ, lvs in needed().items():
        for lv, drivers in sorted(lvs.items()):
            for d in sorted(drivers):
                if lap(db, circ, lv, d) is None:
                    out.append((circ, lv, d))
    return out


def parse(stdout: str):
    for ln in stdout.splitlines():
        m = re.match(r"event\s+\d+ flying levels \S+ driver \w+: ([\d.]+)", ln)
        if m:
            return float(m.group(1))
    return None


def run_one(frozen: Path, circ: str, lv: str, driver: str, env: dict):
    cmd = [sys.executable, str(ROOT / "tools/fgt/field_sweep.py"), str(CIRCUIT_EVENT[circ]),
           "--flying", "1", "--levels", lv, "--driver", driver, "--frozen", str(frozen)]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT, env=env, timeout=3600)
    return parse(p.stdout)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("need", "measure", "add", "tuning", "floor"))
    ap.add_argument("files", nargs="*")
    ap.add_argument("--frozen", type=Path)
    ap.add_argument("--slot", type=int, default=0)
    ap.add_argument("--slots", type=int, default=1)
    ap.add_argument("--only", default="", help="circuits, comma-separated")
    ap.add_argument("--skip", default="", help="circuits not to measure, comma-separated")
    ap.add_argument("--before", action="store_true",
                    help="floor: the keys of levels alone (before the gearing), not the @ keys")
    a = ap.parse_args()
    db = load()
    if a.what == "need":
        miss = missing(db)
        for circ, lv, d in miss:
            print(f"{circ:13s} {lv:15s} {d}")
        print(f"{len(miss)} laps missing")
        return 0
    if a.what == "add":
        for f in a.files:
            for ln in Path(f).read_text().splitlines():
                r = json.loads(ln) if ln.strip() else None
                if not r or not r.get("solo") or r.get("rc"):
                    continue
                laps = r.get("laps", {}).get("0") or []
                if len(laps) < 2:
                    continue
                circ = r.get("circ") or C.TRACK_NAMES[C.EVENTS[r["event"]][1]]
                db["laps"].setdefault(circ, {}).setdefault(r["levels"], {})[r["driver"]] = laps[1]
                if r.get("rom"):
                    db["roms"][circ] = r["rom"]
                if r.get("floor"):
                    db.setdefault("floors", {}).setdefault(circ, {})[r["levels"]] = r["floor"]
        save(db)
        return 0
    if a.what == "floor":
        # (int17) stamp the floor hash of DIR's floor on the circuits' keys
        # already measured — the @ keys, or with --before the keys of levels
        # alone — for keys measured before the hash was kept (the record says
        # which floor each set was measured on: "roms", "roms_before_gearing")
        for circ in a.only.split(","):
            fl = floor_hash(a.frozen / "assets", circ)
            n = 0
            for k in db["laps"][circ]:
                if ("@" in k) != a.before:
                    db.setdefault("floors", {}).setdefault(circ, {})[k] = fl
                    n += 1
            print(f"{circ}: {n} keys on floor {fl}")
        save(db)
        return 0
    if a.what == "measure":
        md5 = hashlib.md5((a.frozen / "forge_gt.sfc").read_bytes()).hexdigest()
        floors = {}
        env = dict(os.environ)
        env["SF_MESEN_HOME"] = str(a.frozen / f"mesen_home_{a.slot}")
        Path(env["SF_MESEN_HOME"]).mkdir(exist_ok=True)
        if a.files:                                # a list of CIRCUIT|A/T/G/B/H|driver lines
            todo = [tuple(ln.split("|")) for f in a.files for ln in Path(f).read_text().splitlines() if ln.strip()]
            todo = [x for x in todo if lap(db, x[0], x[1], x[2]) is None]
        else:
            todo = [x for x in missing(db) if (not a.only or x[0] in a.only.split(","))
                    and x[0] not in a.skip.split(",")]
        for k, (circ, lv, d) in enumerate(todo):
            if k % a.slots != a.slot:
                continue
            t = run_one(a.frozen, circ, lv, d, env)
            if t is None:
                print(f"{circ} {lv} {d}: no lap", flush=True)
                continue
            import fcntl
            with open(str(DB) + ".lock", "w") as lk:   # (another slot writes too)
                fcntl.flock(lk, fcntl.LOCK_EX)
                db = load()
                db["laps"].setdefault(circ, {}).setdefault(lv, {})[d] = t
                db["roms"][circ] = md5
                if circ not in floors:
                    floors[circ] = floor_hash(a.frozen / "assets", circ)
                db.setdefault("floors", {}).setdefault(circ, {})[lv] = floors[circ]
                save(db)
            print(f"{circ} {lv} {d}: {t:.2f}", flush=True)
        return 0
    if a.what == "tuning":
        out = {"how": ("solo flying laps (tools/fgt/solo_laps.py: field_sweep.py --solo --levels, "
                       "one standing lap then the flying lap, timed in race ticks), each the best of "
                       "the bracket's four drivers (sweep, late, late3, brake: phase 2, tuning audit-2 "
                       "A2-1), with the five levels it was measured at and every driver's lap"),
               "circuits": {}}
        for circ, ev in TUNING_CIRCUITS.items():
            c = out["circuits"].setdefault(circ, {"event": ev})
            for m, car in enumerate(C.CARS):
                for k, lv in (("stock", B.levels(m)), ("maxed", B.levels(m, B.ceiling(m)))):
                    b = best(db, circ, lv)
                    if b is None:
                        raise SystemExit(f"{circ} {car[0]} {k} {B.key(lv)}: not every driver measured")
                    c.setdefault(car[0], {})[k] = {
                        "levels": list(lv), "key": B.key(lv), "lap": b[0], "driver": b[1],
                        "by_driver": {d: lap(db, circ, lv, d) for d in drivers(circ)}}
        TUNING.write_text(json.dumps(out, indent=1) + "\n")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
