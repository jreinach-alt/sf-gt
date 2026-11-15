#!/usr/bin/env python3
"""fgt_lines_cases.py — constructed traffic for the rivals' lines (a helper
for tests/test_forge_gt_lines.py, not a test module; the baked-lines audit-2's
constructions, docs/audit/forge_gt-lines-audit-2.md, made reproducible here).
One case a process (the emulator is one per process); prints one
`FGTCASE {json}` line.

    python3 tests/fgt_lines_cases.py level TRACK      # A2-1: two rivals released level
    python3 tests/fgt_lines_cases.py rearend EVENT    # A2-2: a quicker rival onto a slower one's back
    python3 tests/fgt_lines_cases.py swap EVENT DRIVER LAPS   # A2-3 / passing: a reversed-pace grid

level: the player parked off the circuit. For each of the first places where
the INSIDE and WIDE lines are more than 18 texels apart and come within 9
of each other inside 8 stations (lines_model, the ROM's own blobs), a
waypoint a few (2..10) or 20..40 stations before it: rival 5 is put on it by
the kernel's own rescue (CF_WP, at rest) and held, then rival 4 likewise,
the two on INSIDE and WIDE (one way round, then the other), and both
released on one frame: level, from rest, on lines that meet. Contact is
read from the kernel's own hold (lines_watch.kernel_contacts).

rearend: the player parked, rival 5 slowed to 3.0 texels a tick so the
field catches it. A rival B two stations behind it, whose own line keeps
more than 16 texels from car 5's for 40 stations, is put where a shove
would leave it — 7 texels across from car 5 on the far side from B's own
line, with a push's contact hold (CF_HIT) — and watched 300 ticks: it
rejoins across car 5's path while closing on it.

swap: a whole race (the player driven by field_sweep.py's DRIVER, or
parked: "parked") with each pair of the field's pace swapped at the green
(rivals 1 and 5, 2 and 4: AISPD, AITOP and the acceleration row), so the
slowest car is on pole and the quickest at the back: every lap crossing,
every rival-rival contact, the longest give-way and the longest crawl,
the order along the lap held 2 s, US_PASSN, ticks off the road.
"""
from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
sys.path.insert(0, str(SUPERFORGE / "vendor"))
import field_sweep as FS  # noqa: E402
import lines_model as LM  # noqa: E402
import lines_watch as LW  # noqa: E402
import play  # noqa: E402
from field_design import CLASS_CAR  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402

import os  # noqa: E402

if os.environ.get("FGT_FROZEN"):            # a frozen copy of build/ (field_sweep.py --frozen's)
    _fz = Path(os.environ["FGT_FROZEN"])
    play.ROM, play.ASSETS = _fz / "forge_gt.sfc", _fz / "assets"
    play.load_map = lambda: json.loads((_fz / "symbol_map.json").read_text())

W = MemoryType.SnesWorkRam
N = 6
TRACE = bool(os.environ.get("FGT_TRACE"))     # swap: every rival's state twice a second
FIRST_EVENT = {0: 0, 1: 1, 4: 2, 2: 3, 3: 4, 5: 5}
INSIDE, WIDE = 0, 2


def put(m, g, car, name, value):
    base = g.sym("US_CARS", "race")["start"]
    m.write_bytes(W, base + play.FIELDS.index(name) * N * 2 + car * 2, struct.pack("<H", value & 0xFFFF))


def park_player(m, g, path):
    _clear, px, py = FS._far_from(path)
    for nm, v in (("PLACE", N), ("AITOP", 0), ("SPD", 0), ("X", px), ("OX", px), ("Y", py), ("OY", py)):
        put(m, g, 0, nm, v)


def meets(tr) -> list:
    """(a, b, from station, under-9 station, apart): INSIDE / WIDE more than
    18 texels apart and within 9 inside 8 stations, one per run."""
    out = []
    for a in range(3):
        for b in range(a + 1, 3):
            for i in range(tr.S):
                da = abs(tr.D(a, i) - tr.D(b, i)) / 4
                if da > 18:
                    for k in range(1, 9):
                        j = (i + k) % tr.S
                        if abs(tr.D(a, j) - tr.D(b, j)) / 4 < 9:
                            out.append((a, b, i, j, round(da, 1)))
                            break
    m2 = []
    for e in out:
        if not m2 or not (e[0] == m2[-1][0] and e[1] == m2[-1][1] and e[3] == m2[-1][3]):
            m2.append(e)
    return m2


def level(track: int, max_scen: int = 4) -> dict:
    A_, B_ = 5, 4
    ev = FIRST_EVENT[track]
    res = []
    with Machine(str(play.ROM)) as m:
        g = LW._boot(m, ev)
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        S = tr.S
        path = g.load_path(track)
        while g.race("US_PHASE") == 0:
            m.advance(1)
        park_player(m, g, path)
        m.advance(60 * 22)
        home0 = {c: g.cars()[c]["HOME"] for c in range(1, N)}
        wss = [tr.ws(w) for w in range(tr.nwp)]
        WSS = set(wss)

        def hold_frames(n, hold=()):
            for _ in range(n):
                for c in hold:
                    for nm in ("SPD", "SPF", "SF", "STUCK"):
                        put(m, g, c, nm, 0)
                m.advance(1)

        def rescue(car, w, ws, hold):
            for k in range(12):
                for nm, v in (("WP", w), ("SPD", 0), ("SPF", 0), ("STUCK", 89)):
                    put(m, g, car, nm, v)
                for c in hold:
                    for nm in ("SPD", "SPF", "SF", "STUCK"):
                        put(m, g, c, nm, 0)
                st0 = g.cars()[car]["ST"]
                m.advance(1)
                r = g.cars()[car]
                if k >= 2 and r["SPD"] < 64 and r["SF"] < 512 and (r["ST"] == ws or (r["ST"] != st0 and r["ST"] in WSS)):
                    return r["ST"]
            return None

        plans = []
        for (_la, _lb, i, j, apart) in meets(tr)[:3]:
            for lo, hi in ((2, 10), (20, 40)):
                cand = [w for w, s in enumerate(wss) if lo <= (i - s) % S <= hi]
                if not cand:
                    continue
                w = cand[len(cand) // 2]
                for lines in ((INSIDE, WIDE), (WIDE, INSIDE)):
                    for lead in (0, 6):
                        plans.append({"meet": (i, j, apart), "w": w, "ws": wss[w], "lines": lines, "lead4": lead})
        plans = plans[::max(1, len(plans) // max_scen)][:max_scen]
        for p in plans:
            w, ws = p["w"], p["ws"]
            r_ = dict(p)
            put(m, g, A_, "HOME", p["lines"][0])
            put(m, g, B_, "HOME", p["lines"][1])
            n = 0
            while n < 60 * 90:
                r = g.cars()[A_]
                if 2 <= (r["ST"] - ws) % S <= 40 and r["HIT"] == 0:
                    break
                hold_frames(1)
                n += 1
            got = rescue(A_, w, ws, ()) if n < 60 * 90 else None
            ok = got is not None
            if ok:
                ws = got
                w = wss.index(got)
                n = 0
                while n < 60 * 90:
                    r = g.cars()[B_]
                    dd = ((r["ST"] - ws + S // 2) % S) - S // 2
                    if -8 <= dd <= 40 and r["HIT"] == 0:
                        break
                    hold_frames(1, (A_,))
                    n += 1
                ok = n < 60 * 90
                if ok:
                    st4 = g.cars()[B_]["ST"]
                    past = [k for k, s_ in enumerate(wss) if 1 <= (st4 - s_) % S <= 30]
                    w2 = max(past, key=lambda k: -((st4 - wss[k]) % S))
                    if ((wss[w2] - ws + S // 2) % S) - S // 2 > 0:
                        w2 = w
                    g4 = rescue(B_, w2, wss[w2], (A_,))
                    g5 = rescue(A_, w2, wss[w2], (B_,)) if g4 is not None else None
                    ok = g4 is not None and g4 == g5
            r_["placed"] = ok
            if ok:
                if p["lead4"]:
                    hold_frames(p["lead4"], (A_,))
                prev, tick = g.cars(), g.race("US_TICKS")
                contacts, near, j = [], 99, p["meet"][1]
                for _k in range(60 * 10):
                    m.advance(1)
                    cars, now = g.cars(), g.race("US_TICKS")
                    contacts.extend((now, a, b) for a, b in LW.kernel_contacts(prev, cars, now - tick))
                    prev, tick = cars, now
                    ca, cb = cars[A_], cars[B_]
                    near = min(near, max(abs(LW.wrap(ca["X"] - cb["X"])), abs(LW.wrap(ca["Y"] - cb["Y"]))))
                    if 12 < (ca["ST"] - j) % S < S // 2 and 12 < (cb["ST"] - j) % S < S // 2:
                        break
                r_["pair_contacts"] = sum(1 for c in contacts if {c[1], c[2]} == {A_, B_})
                r_["rival_contacts"] = [c for c in contacts if c[2] != 0][:12]
                r_["nearest"] = near
            res.append(r_)
            for c in (A_, B_):
                put(m, g, c, "HOME", home0[c])
    return {"track": track, "scenarios": res}


def runs(ticks: list) -> int:
    """The longest run of consecutive race ticks in `ticks`."""
    best = cur = 0
    last = None
    for t in sorted(set(ticks)):
        cur = cur + 1 if last is not None and t == last + 1 else 1
        best = max(best, cur)
        last = t
    return best


def rearend(event: int, max_scen: int = 3, off: float = 7.0) -> dict:
    A_ = 5
    res = []
    with Machine(str(play.ROM)) as m:
        g = LW._boot(m, event)
        track = g.g8("US_TRACK")
        path = g.load_path(track)
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        S = tr.S
        room, hit = LW.asm_const("FGT_LN_ROOM"), LW.asm_const("FGT_LN_HIT")
        while g.race("US_PHASE") == 0:
            m.advance(1)
        park_player(m, g, path)
        put(m, g, A_, "AITOP", 768)
        m.advance(60 * 15)
        f, last_try = 0, {}
        while len(res) < max_scen and f < 60 * 420:
            m.advance(1)
            f += 1
            cars = g.cars()
            ca = cars[A_]
            if ca["LN"] != ca["HOME"] or ca["LAT"] or ca["MK"] or ca["HIT"]:
                continue
            for b in range(1, 5):
                cb = cars[b]
                gap = ((ca["ST"] - cb["ST"] + S // 2) % S) - S // 2
                if gap != 2 or max(abs(LW.wrap(ca["X"] - cb["X"])), abs(LW.wrap(ca["Y"] - cb["Y"]))) < 18 \
                        or cb["LN"] != cb["HOME"] or cb["LAT"] or cb["MK"] or cb["PASS"] or cb["HIT"]:
                    continue
                if f - last_try.get(b, -10 ** 6) < 60 * 8:
                    continue
                sep = min(abs(tr.D(cb["HOME"], (cb["ST"] + k) % S) - tr.D(ca["HOME"], (cb["ST"] + k) % S)) / 4.0
                          for k in range(0, 41))
                if sep <= 16.0:
                    continue
                xa = LW.across16(ca)
                lb = LW.line16(tr, cb["HOME"], cb)
                s = 1 if xa > lb else -1
                want = xa + s * off * 16
                d16 = LW.s16(cb["D16"])
                lat = int(round((want - d16) * 16))
                if abs(d16 * 16 + lat) >= room - 16:
                    continue
                put(m, g, b, "LAT", lat)
                put(m, g, b, "HIT", hit)
                for nm in ("MK", "MFROM", "FOL"):
                    put(m, g, b, nm, 0)
                last_try[b] = f
                prev, tick = g.cars(), g.race("US_TICKS")
                sc = {"b": b, "station": cb["ST"], "contacts": [], "nearest": 99}
                for _k in range(300):
                    m.advance(1)
                    f += 1
                    cars, now = g.cars(), g.race("US_TICKS")
                    for i, j in LW.kernel_contacts(prev, cars, now - tick):
                        if {i, j} & {b, A_}:
                            sc["contacts"].append((now, i, j))
                    prev, tick = cars, now
                    sc["nearest"] = min(sc["nearest"], max(abs(LW.wrap(cars[A_]["X"] - cars[b]["X"])),
                                                           abs(LW.wrap(cars[A_]["Y"] - cars[b]["Y"]))))
                pair = [c[0] for c in sc["contacts"] if {c[1], c[2]} == {b, A_}]
                sc["pair_ticks"] = len(pair)
                sc["pair_run"] = runs(pair)
                res.append(sc)
                break
    return {"event": event, "scenarios": res}


def bump(event: int, max_scen: int = 3) -> dict:
    """A rival touched just behind a slower car (audit-2 A2-2): the player
    parked, the pole car cut to 3.0 texels a tick so the field queues behind
    it. When a rival is one to three stations behind it in its strip of road
    (within 6 texels across), on its line with nothing running, it is given
    what a contact leaves: the hold (CF_HIT = FGT_LN_HIT), a texel off its
    line (CF_LAT), no car followed (CF_FOL 0, as fgtl_bump used to leave
    it), at the slower car's speed. Through the hold, every tick: its speed
    less the slower car's, and its CF_FOL; then 240 ticks of the pair's
    contacts from the kernel's own hold. Blind for the hold (before), it
    drove on toward its own pace, into the car ahead."""
    A_ = 5
    res = []
    with Machine(str(play.ROM)) as m:
        g = LW._boot(m, event)
        track = g.g8("US_TRACK")
        path = g.load_path(track)
        S = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track).S
        hit = LW.asm_const("FGT_LN_HIT")
        while g.race("US_PHASE") == 0:
            m.advance(1)
        park_player(m, g, path)
        put(m, g, A_, "AITOP", 768)
        m.advance(60 * 15)
        f, last = 0, -10 ** 6
        while len(res) < max_scen and f < 60 * 420:
            m.advance(1)
            f += 1
            if f - last < 60 * 4:
                continue
            cars = g.cars()
            ca = cars[A_]
            if ca["LN"] != ca["HOME"] or ca["LAT"] or ca["MK"] or ca["HIT"] or ca["PASS"]:
                continue
            for b in range(1, 5):
                cb = cars[b]
                gap = ((ca["ST"] - cb["ST"] + S // 2) % S) - S // 2
                if gap not in (1, 2, 3) or abs(LW.across16(ca) - LW.across16(cb)) > 6 * 16 \
                        or cb["LN"] != cb["HOME"] or cb["LAT"] or cb["MK"] or cb["PASS"] or cb["HIT"]:
                    continue
                put(m, g, b, "SPD", ca["SPD"])
                put(m, g, b, "HIT", hit)
                put(m, g, b, "LAT", 256)
                put(m, g, b, "FOL", 0)
                last = f
                prev, tick = g.cars(), g.race("US_TICKS")
                sc = {"b": b, "station": cb["ST"], "gap": gap, "contacts": [], "nearest": 99, "hold": []}
                for _k in range(240):
                    m.advance(1)
                    f += 1
                    cars, now = g.cars(), g.race("US_TICKS")
                    for i, j in LW.kernel_contacts(prev, cars, now - tick):
                        if {i, j} & {b, A_}:
                            sc["contacts"].append((now, i, j))
                    prev, tick = cars, now
                    if cars[b]["HIT"]:              # through the hold: its speed less car 5's, CF_FOL
                        sc["hold"].append((cars[b]["SPD"] - cars[A_]["SPD"], cars[b]["FOL"]))
                    sc["nearest"] = min(sc["nearest"], max(abs(LW.wrap(cars[A_]["X"] - cars[b]["X"])),
                                                           abs(LW.wrap(cars[A_]["Y"] - cars[b]["Y"]))))
                pair = [c[0] for c in sc["contacts"] if {c[1], c[2]} == {b, A_}]
                sc["pair_ticks"], sc["pair_run"] = len(pair), runs(pair)
                res.append(sc)
                break
    return {"event": event, "scenarios": res}


def swap(event: int, driver: str, laps: int) -> dict:
    """A reversed-pace grid (see the module)."""
    with Machine(str(play.ROM)) as m:
        g = LW._boot(m, event)
        track = g.g8("US_TRACK")
        floor = LW.Floor(track, play.ASSETS)
        path = g.load_path(track)
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        S = tr.S
        crawl = LW.asm_const("FGT_LN_CRAWL")
        while g.race("US_PHASE") == 0:
            m.advance(1)
        cars = g.cars()
        for x_, y_ in ((1, 5), (2, 4)):
            for nm in ("AISPD", "AITOP", "ACCROW"):
                vx, vy = cars[x_][nm], cars[y_][nm]
                put(m, g, x_, nm, vy)
                put(m, g, y_, nm, vx)
        cars = g.cars()
        pace = {i: {k: cars[i][k] for k in ("AISPD", "AITOP", "ACCROW", "HOME")} for i in range(1, N)}
        # each rival's lap alone on its line, with its (swapped) pace: lines_model
        alone = {i: LM.predict(tr, p["AISPD"], p["AITOP"], p["ACCROW"], p["HOME"], laps=2)[1] / 60.0
                 for i, p in pace.items()}
        if driver == "parked":
            park_player(m, g, path)
        state = {"side": 0, "hold": 0, "flip": 0, "driver": driver}
        prev, tick = g.cars(), g.race("US_TICKS")
        seen = [c["LAP"] for c in prev]
        crossed = {i: [] for i in range(1, N)}
        rr, off = [], {i: 0 for i in range(1, N)}
        yield_run = {i: 0 for i in range(1, N)}
        yield_max = {i: 0 for i in range(1, N)}
        crawl_run = {i: 0 for i in range(1, N)}
        crawl_max = {i: 0 for i in range(1, N)}
        orders, frames, trace = [], 0, []
        green = g.race("US_TICKS")
        # the round-4 race remediation-2: every let-by (a rival lifting: CF_LET),
        # who asked it (the passer whose CF_PASS names it), how near the
        # player's car was to the lifting car (the largest axis, texels);
        # every pass given up on (a rival's CF_PASS taking the yield bit, not
        # a merge's), by (passer, passed); rival-player contact ticks
        lets, open_lets, aborts, rp, abort_list = [], {}, {}, 0, []
        fol = {}                             # (a, b): [first tick a followed b (s), ticks it did]
        was_yield = {i: False for i in range(1, N)}
        let_behind, behind_run = [], {i: 0 for i in range(1, N)}   # the player just behind a lifting car
        while frames < 60 * 600 and g.scene() == 2:
            pad = FS.pad_for(g, prev, path, state)[0] if driver != "parked" and g.race("US_PHASE") == 1 else {}
            m.advance(1, pad1=pad)
            frames += 1
            cars, now = g.cars(), g.race("US_TICKS")
            for i, j in LW.kernel_contacts(prev, cars, now - tick):
                if j != 0:
                    rr.append((now, i, j))
                else:
                    rp += 1
            c0 = cars[0]
            for i in range(1, N):
                c = cars[i]
                pd = max(abs(LW.wrap(c["X"] - c0["X"])), abs(LW.wrap(c["Y"] - c0["Y"])))
                if c["LET"] and i not in open_lets:
                    by = [k for k in range(1, N) if k != i and (cars[k]["PASS"] & 0x0F) == i * 2 + 1]
                    open_lets[i] = [i, by, now - green, 0, pd]
                # the player's car behind this one along its heading (the right
                # of travel NX/NY's tangent) within 64 texels, 28 across
                if c["LET"]:
                    s16 = lambda v: v - 65536 if v >= 32768 else v
                    nx, ny = s16(c["NX"]) / 256.0, s16(c["NY"]) / 256.0
                    dx, dy = LW.wrap(c0["X"] - c["X"]), LW.wrap(c0["Y"] - c["Y"])
                    along, across = dx * ny - dy * nx, dx * nx + dy * ny
                    if -64 < along < 0 and abs(across) < 28:
                        behind_run[i] += now - tick
                    elif behind_run[i]:
                        let_behind.append(behind_run[i])
                        behind_run[i] = 0
                elif behind_run[i]:
                    let_behind.append(behind_run[i])
                    behind_run[i] = 0
                if i in open_lets:
                    e = open_lets[i]
                    e[3] = now - green - e[2]
                    e[4] = min(e[4], pd)
                    if not c["LET"]:
                        lets.append(open_lets.pop(i))
                if c["FOL"] & 1 and c["FOL"] & 14:
                    key = f"{i}-{(c['FOL'] & 14) // 2}"
                    e = fol.setdefault(key, [round((now - green) / 60.0, 2), 0])
                    e[1] += now - tick
                y = bool(c["PASS"] & 128) and not c["PASS"] & 32
                if y and not was_yield[i]:
                    passed = (c["PASS"] & 14) // 2
                    key = f"{i}-{passed}"
                    aborts[key] = aborts.get(key, 0) + 1
                    # given up behind a third car on the passing line (its
                    # CF_FOL names another car, 0 the player's) or not (None)
                    third = (c["FOL"] & 14) // 2 if c["FOL"] & 1 else None
                    abort_list.append([i, passed, None if third == passed else third, now - green])
                was_yield[i] = y
                if c["LAP"] != seen[i]:
                    seen[i] = c["LAP"]
                    crossed[i].append(now)
                off[i] += LW.offroad(floor.surf(c["X"], c["Y"]))
                y = bool(c["PASS"] & 128)
                yield_run[i] = yield_run[i] + (now - tick) if y else 0
                yield_max[i] = max(yield_max[i], yield_run[i])
                # a crawl (the no-crawl test's own reading): more than a texel
                # a tick under its pace and under every rival up to eight
                # stations ahead, on the road, free of contact
                ahead = [cars[k]["SPD"] for k in range(1, N) if k != i and
                         0 < ((cars[k]["ST"] - c["ST"] + S // 2) % S) - S // 2 <= 8]
                cr = c["SPD"] + 256 < c["TGTE"] and all(c["SPD"] + 256 < v for v in ahead) \
                    and not c["HIT"] and c["SURF"] < 2 and now - 200 > 300
                crawl_run[i] = crawl_run[i] + (now - tick) if cr else 0
                crawl_max[i] = max(crawl_max[i], crawl_run[i])
            if TRACE and frames % 30 == 0:
                trace.append([now] + [[cars[k][f_] for f_ in ("ST", "LN", "LAT", "SPD", "TGTE", "FOL", "PASS", "HELD")]
                                      for k in range(1, N)])
            if frames % 15 == 0:
                orders.append((now, sorted(range(1, N), key=lambda i: -(cars[i]["LAP"] * S * 4096 +
                                                                        cars[i]["ST"] * 4096 + cars[i]["SF"]))))
            prev, tick = cars, now
            if all(len(v) > laps for v in crossed.values()):
                break
        # the order along the lap, held two seconds (8 reads): its changes;
        # and each pair (a, b): the last time (s from the green) a was behind
        # b in a held order (the raw order at the end mixes cars that have
        # finished with cars that have not)
        held, last, changes, behind = None, None, [], {}
        for k in range(len(orders)):
            o = tuple(orders[k][1])
            if k >= 8 and all(tuple(orders[k - d][1]) == o for d in range(8)):
                if held is not None and o != held:
                    changes.append((orders[k][0], list(held), list(o)))
                held = o
            if held is not None:
                for ia, a in enumerate(held):
                    for b in held[:ia]:
                        behind[f"{a}-{b}"] = round((orders[k][0] - green) / 60.0, 2)
        return {"event": event, "driver": driver, "alone": alone,
                "laps": {i: [(b - a) / 60.0 for a, b in zip(v, v[1:])] for i, v in crossed.items()},
                "rr": rr[:40], "rr_ticks": len(rr), "off": off, "yield_max": yield_max, "crawl_max": crawl_max,
                "changes": changes, "final_order": orders[-1][1] if orders else None,
                "passn": g.race("US_PASSN"), "place": g.race("US_PLACE"), "trace": trace,
                "lets": lets + list(open_lets.values()), "aborts": aborts, "rp_ticks": rp,
                "behind": behind, "fol": fol, "seconds": round((now - green) / 60.0, 2),
                "held_order": list(held) if held else None, "green": green,
                "let_behind": let_behind + [v for v in behind_run.values() if v],
                "abort_list": abort_list}


def main() -> int:
    kind = sys.argv[1]
    if kind == "level":
        out = level(int(sys.argv[2]))
    elif kind == "rearend":
        out = rearend(int(sys.argv[2]))
    elif kind == "bump":
        out = bump(int(sys.argv[2]))
    elif kind == "swap":
        out = swap(int(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
    else:
        raise SystemExit(f"unknown case {kind}")
    print("FGTCASE " + json.dumps(out), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
