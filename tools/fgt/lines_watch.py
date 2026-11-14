#!/usr/bin/env python3
"""lines_watch.py — what the followers did in a race, read off the emulator.

    python3 tools/fgt/lines_watch.py 11 [--driver sweep|noline|parked] [--frozen DIR]
    python3 tools/fgt/lines_watch.py 5 --knock straight --frozen DIR

The spike's measurements (docs/fgt/baked_lines_spike.md) on a circuit with
baked lines. Every frame it reads the six cars' fields (positions, speeds,
the followers' stations, lines and offsets) and, from them and the
circuit's own floor (the map and surface table the ROM was built from):

  * grass: every tick a rival's centre sits on grass, sand or a wall — read
    from the MAP under its world position, not from CAR_SURF (a follower on
    its line writes SURF_ROAD without reading the floor: that is the claim
    being tested, so it cannot be the evidence);
  * passes: every change of order between two rivals along the lap that
    lasts two seconds, where it happened (the station, and whether the
    centre line bends there), and whether the pair touched (their boxes
    overlapped, fgtr_collide's test) or either left the road within two
    seconds of it; plus the kernel's own pass count (US_PASSN);
  * contacts: ticks a rival touched another rival, or the player;
  * laps: each car's lap times (--driver parked: the player parked off the
    circuit, as field_sweep.py --parked, so nobody eases) against
    tools/fgt/lines_model.py's prediction for a car alone on its line.

--knock straight|bend: the player is put alongside rival 3 (16 texels to its
side, at its speed and heading) at a station on a straight or in a bend,
and steers into it for a few ticks; the rival's offset from its line, its
heading and its speed are recorded every tick until it is back on its line,
with the largest heading change in a tick (a hard turn), whether its speed
kept rising while it rejoined, and screenshots into --shots.
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "vendor"))
import field_sweep as FS  # noqa: E402
import lines_model as LM  # noqa: E402
import play  # noqa: E402
from field_estimate import CLASS_CAR  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402

W = MemoryType.SnesWorkRam
SR = MemoryType.SnesSaveRam
RADIUS = 9          # forge_gt.inc FGT_CAR_RADIUS
N = play.N_CARS


def s16(v: int) -> int:
    return v - 65536 if v >= 32768 else v


def wrap(d: float) -> float:
    return ((d + 2048) % 4096) - 2048


class Floor:
    """The circuit's surface under a world texel, from the blobs the ROM
    includes (fgt_world.bin, fgt_surfaces.bin: tests/fgt_drive.py Track)."""

    def __init__(self, track: int, assets: Path):
        self.map = (assets / "fgt_world.bin").read_bytes()[track * 0x40000:(track + 1) * 0x40000]
        self.flags = (assets / "fgt_surfaces.bin").read_bytes()[track * 256:(track + 1) * 256]

    def surf(self, x: int, y: int) -> int:
        return self.flags[self.map[((y & 4095) >> 3) * 512 + ((x & 4095) >> 3)]]


def offroad(s: int) -> bool:
    return 2 <= s <= 4                     # grass, sand, wall


def _boot(m, event):
    m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
    g = play.Career(m)
    g.boot_to_home()
    g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
    g.enter_event(event, settle=1)
    return g


def _put(m, g, car, name, value):
    base = g.sym("US_CARS", "race")["start"]
    fi = play.FIELDS.index(name)
    m.write_bytes(W, base + fi * N * 2 + car * 2, struct.pack("<H", value & 0xFFFF))


def watch(event: int, driver: str = "sweep", max_frames: int = 40000, laps: int = 0,
          trace: int = 0, slow_car: int = 0, slow_top: int = 0, pass_window: bool = True) -> dict:
    """Race `event` with the sweep's driver ("sweep"), the pack driver
    ("noline"), or the player parked off the circuit ("parked", `laps`
    flying laps of every rival). `slow_car` / `slow_top`: that rival's top
    speed (CAR_AITOP) is cut to slow_top at the green, so the field has to
    pass it. Returns the measurements (see the module); each pass carries
    `touched` (the pair's boxes overlapped from ten seconds before it to two
    after) and `offroad` (either car on grass, sand or a wall then)."""
    with Machine(str(play.ROM)) as m:
        g = _boot(m, event)
        track = g.g8("US_TRACK")
        floor = Floor(track, play.ASSETS)
        path = g.load_path(track)
        have = (play.ASSETS / "fgt_lines.bin").exists()
        d = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)) if have else None
        S = d.S if d else 1
        state = {"side": 0, "hold": 0, "flip": 0, "noline": driver == "noline"}
        # (a ROM from before the spike has neither: its rivals steer)
        syms = {p["sym"] for p in g.map["scenes"]["race"]["placements"]}
        baked = m.read_u16(W, g.sym("US_BAKED", "race")["start"]) if "US_BAKED" in syms else 0
        passn_at = g.sym("US_PASSN", "race")["start"] if "US_PASSN" in syms else None
        npath = len(path)
        while g.race("US_PHASE") == 0:
            m.advance(1)
        cars = g.cars()
        params = {i: {k: cars[i].get(k, 0) for k in ("AISPD", "AITOP", "ACCROW", "LN", "MODEL")}
                  for i in range(1, N)}
        if slow_car:
            _put(m, g, slow_car, "AITOP", slow_top)
        if driver == "parked":
            clear, px, py = FS._far_from(path)
            _put(m, g, 0, "PLACE", N)
            _put(m, g, 0, "AITOP", 0)
            _put(m, g, 0, "SPD", 0)
            for nm, v in (("X", px), ("OX", px), ("Y", py), ("OY", py)):
                _put(m, g, 0, nm, v)
        off = {i: 0 for i in range(1, N)}
        off_where = {i: [] for i in range(1, N)}
        touch_rr = 0
        touch_pl = 0
        crossed = {i: [] for i in range(N)}
        seen = [c["LAP"] for c in cars]
        order = {}          # (a, b) -> (sign, since tick, candidate sign)
        passes = []
        hist = []           # per tick: (tick, [(x, y, off, prog)])
        ticks = g.race("US_TICKS")
        f = 0
        racing = 0
        while g.scene() == 2 and f < max_frames:
            pad = {}
            phase = g.race("US_PHASE")
            if phase == 1 and driver != "parked":
                pad, _ = FS.pad_for(g, g.cars(), path, state)
            m.advance(1, pad1=pad)
            f += 1
            phase = g.race("US_PHASE")
            if phase not in (1, 2):
                break
            now = g.race("US_TICKS")
            cars = g.cars()
            racing += 1
            for i, c in enumerate(cars):
                if c["LAP"] != seen[i]:
                    seen[i] = c["LAP"]
                    crossed[i].append(now)
            row = []
            for i in range(1, N):
                c = cars[i]
                o = offroad(floor.surf(c["X"], c["Y"]))
                if o:
                    off[i] += 1
                    if len(off_where[i]) < 20:
                        off_where[i].append((now, c["X"], c["Y"], c.get("ST", c["WP"]), c.get("LN", 0), s16(c.get("LAT", 0)) / 256))
                if baked:
                    prog = (c["LAP"] * S + c["ST"]) * 4096 + c["SF"]
                else:                              # a steering rival: by waypoint
                    prog = (c["LAP"] * npath + c["WP"]) * 65536 + c["PROG"]
                row.append((c["X"], c["Y"], o, prog, c.get("ST", c["WP"]), c.get("PASS", 0),
                            c.get("LN", 0)))
            hist.append((now, row))
            if len(hist) > 800:
                hist.pop(0)
            for a in range(1, N):
                ca = cars[a]
                if abs(wrap(ca["X"] - cars[0]["X"])) <= RADIUS and abs(wrap(ca["Y"] - cars[0]["Y"])) <= RADIUS \
                        and driver != "parked":
                    touch_pl += 1
                for b in range(a + 1, N):
                    cb = cars[b]
                    if abs(wrap(ca["X"] - cb["X"])) <= RADIUS and abs(wrap(ca["Y"] - cb["Y"])) <= RADIUS:
                        touch_rr += 1
                    pa = row[a - 1][3]
                    pb = row[b - 1][3]
                    sg = 1 if pa > pb else -1
                    st = order.get((a, b))
                    if st is None:
                        order[(a, b)] = [sg, now, sg, now]
                    elif sg != st[2]:
                        st[2], st[3] = sg, now            # a candidate change
                    elif sg != st[0] and now - st[3] >= 120:
                        # held for two seconds: a pass at st[3]
                        passer, passed = (a, b) if sg > 0 else (b, a)
                        t0 = st[3]
                        win = [(t, rw) for t, rw in hist if t0 - 600 <= t <= t0 + 120]
                        touched = any(abs(wrap(rw[a - 1][0] - rw[b - 1][0])) <= RADIUS
                                      and abs(wrap(rw[a - 1][1] - rw[b - 1][1])) <= RADIUS
                                      for _t, rw in win)
                        offr = any(rw[a - 1][2] or rw[b - 1][2] for _t, rw in win)
                        at = next((rw for t, rw in win if t >= t0), row)
                        passes.append({"tick": t0, "passer": passer, "passed": passed,
                                       "station": at[passer - 1][4], "line": at[passer - 1][6],
                                       "touched": touched, "offroad": offr,
                                       "window_ticks": len(win)})
                        st[0], st[1] = sg, now
            if trace and f % trace == 0:
                print(f"  t {now / 60:6.1f} " + " ".join(
                    f"{c['LAP']}/{c['ST']:3d} ln{c['LN']} lat{s16(c['LAT']) / 256:+5.1f} v{c['SPD']:4d} p{c['PASS']:3d}"
                    for c in cars[1:]), flush=True)
            if driver == "parked" and laps and all(len(crossed[i]) > laps for i in range(1, N)):
                break
            if driver != "parked" and phase == 2 and g.race("US_DONE") >= N:
                break
        passn = m.read_u16(W, passn_at) if passn_at is not None else 0
    # ---- each pass: contact or off-road within two seconds of it? ----------
    # (re-read from a second pass over nothing: the window check is done from
    # the per-pass record below, kept simple: contact counts are global)
    lapt = {i: [(b - a) / 60.0 for a, b in zip(at, at[1:])] for i, at in crossed.items()}
    pred = {}
    for i, p in params.items():
        pl = LM.predict(d, p["AISPD"], p["AITOP"], p["ACCROW"], p["LN"], laps=3) if baked else []
        pred[i] = [t / 60.0 for t in pl]
    return {"event": event, "driver": driver, "baked": baked, "frames": racing,
            "off": off, "off_where": off_where, "touch_rr": touch_rr, "touch_pl": touch_pl,
            "passes": passes, "passn": passn, "laps": lapt, "pred": pred, "params": params,
            "place": None}


# where --knock puts the player beside rival KNOCK_CAR: a station on GRAND
# CIRCUIT's long back straight, and one in its R 200 right-hander
KNOCK_AT = {"straight": 400, "bend": 254}
KNOCK_CAR = 3


def fmul(d: int, f: int) -> int:
    """fgt_lines.asm fgtl_fmul: (d * f) >> 8 toward zero."""
    m = (abs(d) * f) >> 8
    return -m if d < 0 else m


def line_heading(r: dict) -> int:
    """The heading fgtl_place gives a follower on its line: the station's
    (CAR_HH), and a quarter of the turn to the next station's (CAR_HD) for
    each quarter of the station run."""
    q = (r["SF"] >> 4) >> 6
    return (r["HH"] + q * (s16(r["HD"]) >> 2)) & 0xFFFF


def knock(event: int, where: str, shots: Path | None = None, side: int = 0,
          car: int = KNOCK_CAR) -> dict:
    """Put the player alongside rival `car` at station KNOCK_AT[where] and
    steer into it; record the rival every tick until it is back on its line.
    `side`: +1 the player on its right, -1 on its left, 0 the side of the
    road its line is not on (the push is then toward the road's edge)."""
    with Machine(str(play.ROM)) as m:
        g = _boot(m, event)
        track = g.g8("US_TRACK")
        floor = Floor(track, play.ASSETS)
        path = g.load_path(track)
        state = {"side": 0, "hold": 0, "flip": 0}
        st0 = KNOCK_AT[where]
        while g.race("US_PHASE") == 0:
            m.advance(1)
        f = 0
        while f < 30000:
            c = g.cars()
            r = c[car]
            if r["LAP"] >= 1 and st0 - 3 <= r["ST"] <= st0 and r["MK"] == 0 \
                    and r["LAT"] == 0 and r["PASS"] == 0:
                break
            pad, _ = FS.pad_for(g, c, path, state)
            m.advance(1, pad1=pad)
            f += 1
        r = g.cars()[car]
        h = r["H"] / 65536.0 * 2 * math.pi
        rx, ry = math.cos(h), math.sin(h)          # the rival's right
        if not side:
            side = 1 if s16(r["D16"]) < 0 else -1
        px = r["X"] + rx * 12 * side
        py = r["Y"] + ry * 12 * side
        for nm, v in (("X", round(px)), ("OX", round(px)), ("Y", round(py)), ("OY", round(py)),
                      ("H", r["H"]), ("VD", r["H"]), ("SPD", r["SPD"] + 32), ("FX", 0), ("FY", 0)):
            _put(m, g, 0, nm, v)
        trace = []
        pushing = 0
        released = None
        n = 0
        while n < 900:
            cs = g.cars()
            me, r = cs[0], cs[car]
            pad = {"b": True}
            if released is None:
                # steer into it: at a point beyond it, a little ahead (its
                # heading now: in a bend it turns)
                hr = r["H"] / 65536.0 * 2 * math.pi
                tx = r["X"] - math.cos(hr) * 8 * side + math.sin(hr) * 4
                ty = r["Y"] - math.sin(hr) * 8 * side - math.cos(hr) * 4
                want = math.degrees(math.atan2(wrap(tx - me["X"]), -wrap(ty - me["Y"])))
                err = ((want - me["H"] / 65536.0 * 360.0 + 180) % 360) - 180
                pad["right" if err > 0 else "left"] = True
                if r["HIT"]:
                    pushing += 1
                if pushing >= 10 or n > 240:
                    released = n
            else:
                pad = {"y": True}                  # brake away, let it go
            m.advance(1, pad1=pad)
            n += 1
            r = g.cars()[car]
            line_h = line_heading(r)
            trace.append({"n": n, "lat": s16(r["LAT"]) / 256, "h": r["H"], "line_h": line_h,
                          "spd": r["SPD"], "tgt": r["TGT"], "mk": r["MK"], "hit": r["HIT"],
                          "st": r["ST"], "x": r["X"], "y": r["Y"],
                          "surf": floor.surf(r["X"], r["Y"]), "released": released is not None})
            if shots and n % 3 == 0:
                m.take_screenshot(str(shots / f"{where}_{n:04d}.png"))
            if released is not None and r["MK"] == 0 and r["LAT"] == 0 and r["HIT"] == 0 \
                    and n - released > 30:
                break
    return analyse_knock(trace, where)


def analyse_knock(trace: list, where: str) -> dict:
    """From the first tick the rival was free (its contact hold over) to back
    on its line: the most it turned in a tick, the most its heading moved
    against its line's in a tick (a hard turn would be degrees a tick), its
    offset when free, and its speed (did it keep rising?)."""
    hit = [i for i, t in enumerate(trace) if t["hit"]]
    if not hit:
        return {"where": where, "pushed": False, "trace": trace}
    start = hit[-1] + 1
    rej = trace[start:]

    def dh(a, b):
        return ((a - b + 32768) % 65536) - 32768
    turn = [abs(dh(b["h"], a["h"])) * 360 / 65536 for a, b in zip(rej, rej[1:])]
    lturn = [abs(dh(b["line_h"], a["line_h"])) * 360 / 65536 for a, b in zip(rej, rej[1:])]
    rel = [abs(dh(t["h"], t["line_h"])) * 360 / 65536 for t in rej]
    relstep = [abs(dh(b["h"], b["line_h"]) - dh(a["h"], a["line_h"])) * 360 / 65536
               for a, b in zip(rej, rej[1:])]
    spd = [t["spd"] for t in rej]
    # a fall in speed under its pace, with the car on the road (on grass or
    # sand every car is dragged: fgtr_speed's surface rule, not the rejoin)
    drops = [(a["spd"], b["spd"], b["tgt"]) for a, b in zip(rej, rej[1:])
             if b["spd"] < a["spd"] and a["spd"] < a["tgt"]
             and not offroad(a["surf"]) and not offroad(b["surf"])]
    # the rejoin's own measure: texels across the road per texel along (its
    # steepest slope; a "hard turn" is a steep one), from the offset itself
    slope = [abs(b["lat"] - a["lat"]) / max(b["spd"] / 256.0, 0.25) for a, b in zip(rej, rej[1:])]
    back = next((i for i, t in enumerate(rej) if t["lat"] == 0 and t["mk"] == 0), None)
    return {"where": where, "pushed": True, "lat0": rej[0]["lat"] if rej else 0,
            "max_lat": max(abs(t["lat"]) for t in trace), "ticks_to_line": back,
            "max_turn_deg": max(turn) if turn else 0.0, "max_line_turn_deg": max(lturn) if lturn else 0.0,
            "max_off_line_deg": max(rel) if rel else 0.0, "max_slope": max(slope) if slope else 0.0,
            "max_off_line_step_deg": max(relstep) if relstep else 0.0,
            "spd_free": spd[0] if spd else 0, "spd_back": spd[back] if back is not None else None,
            "spd_min": min(spd) if spd else 0, "unasked_drops": drops,
            "offroad_ticks": sum(1 for t in trace if offroad(t["surf"])), "trace": trace}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("event", type=int)
    ap.add_argument("--driver", default="sweep", choices=["sweep", "noline", "parked"])
    ap.add_argument("--laps", type=int, default=2, help="parked: flying laps to wait for")
    ap.add_argument("--trace", type=int, default=0)
    ap.add_argument("--frozen", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--knock", choices=sorted(KNOCK_AT))
    ap.add_argument("--side", type=int, default=0)
    ap.add_argument("--shots", type=Path)
    ap.add_argument("--slow", nargs=2, type=int, metavar=("CAR", "AITOP"), default=(0, 0),
                    help="cut this rival's top speed (8.8) at the green")
    a = ap.parse_args()
    if a.frozen:
        play.ROM = a.frozen / "forge_gt.sfc"
        play.ASSETS = a.frozen / "assets"
        play.load_map = lambda: json.loads((a.frozen / "symbol_map.json").read_text())
    if a.knock:
        if a.shots:
            a.shots.mkdir(parents=True, exist_ok=True)
        r = knock(a.event, a.knock, a.shots, a.side)
        tr = r.pop("trace")
        print(json.dumps(r))
        for t in tr[::4]:
            print(f"  n {t['n']:4d} lat {t['lat']:+6.2f} h {t['h'] * 360 / 65536:6.1f} "
                  f"line {t['line_h'] * 360 / 65536:6.1f} spd {t['spd']:4d} tgt {t['tgt']:4d} "
                  f"mk {t['mk']} hit {t['hit']} surf {t['surf']}")
        if a.json:
            a.json.write_text(json.dumps(dict(r, trace=tr)))
        return 0
    r = watch(a.event, a.driver, laps=a.laps, trace=a.trace, slow_car=a.slow[0], slow_top=a.slow[1])
    print(f"event {a.event} driver {a.driver}: baked {r['baked']}, {r['frames']} racing frames")
    for i in range(1, N):
        p = r["params"][i]
        print(f"  car {i} line {p['LN']} AISPD {p['AISPD']} AITOP {p['AITOP']} ACCROW {p['ACCROW']}: "
              f"off the road {r['off'][i]} ticks; laps " + " ".join(f"{t:.2f}" for t in r["laps"][i])
              + "; predicted alone " + " ".join(f"{t:.2f}" for t in r["pred"][i]))
        if r["off_where"][i]:
            print(f"    off at {r['off_where'][i][:5]}")
    print(f"  player laps " + " ".join(f"{t:.2f}" for t in r["laps"][0]))
    print(f"  rival-rival contact ticks {r['touch_rr']}, player-rival {r['touch_pl']}")
    print(f"  passes (order changes held 2 s): {len(r['passes'])}; the kernel's count {r['passn']}")
    for p in r["passes"]:
        print(f"    t {p['tick'] / 60:6.1f}: car {p['passer']} by car {p['passed']} at station {p['station']} "
              f"(on line {p['line']}); touched {p['touched']}, off the road {p['offroad']}")
    if a.json:
        a.json.write_text(json.dumps(r, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
