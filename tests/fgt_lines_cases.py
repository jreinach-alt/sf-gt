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
parked: "parked") with the field's pace reversed at the green (the five
paces — AISPD, AITOP and the acceleration row — ranked by a lap alone on
one line and dealt out quickest to car 1, slowest to car 5), so the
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
        # (int6, the int5 audit-1 D4) the placements spread over the plans
        # first, then the rest: a plan whose setup times out (the field
        # states phase 2's paces reach less often) is replaced by another,
        # up to twice max_scen tries, until max_scen are placed
        first = plans[::max(1, len(plans) // max_scen)][:max_scen]
        plans = (first + [p for p in plans if p not in first])[:2 * max_scen]
        placed = 0
        for p in plans:
            if placed >= max_scen:
                break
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
            placed += ok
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
    less the slower car's, its CF_FOL and how many stations ahead the slower
    car is (int6: fgtl_seek looks one to three ahead, so a car put at three
    drops out of its window as soon as the car ahead crosses a station
    first — the int5 audit-1 D7); then 240 ticks of the pair's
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
                        ahead = ((cars[A_]["ST"] - cars[b]["ST"] + S // 2) % S) - S // 2
                        # (int10) and whether this tick was the car's turn: it
                        # looks for the car ahead (fgtl_seek) only on ticks where
                        # (car + US_TICKS) & 3 is 0 (fgt_lines.asm, the hold)
                        sc["hold"].append((cars[b]["SPD"] - cars[A_]["SPD"], cars[b]["FOL"], ahead,
                                           (b + now) & 3 == 0))
                    sc["nearest"] = min(sc["nearest"], max(abs(LW.wrap(cars[A_]["X"] - cars[b]["X"])),
                                                           abs(LW.wrap(cars[A_]["Y"] - cars[b]["Y"]))))
                pair = [c[0] for c in sc["contacts"] if {c[1], c[2]} == {b, A_}]
                sc["pair_ticks"], sc["pair_run"] = len(pair), runs(pair)
                res.append(sc)
                break
    return {"event": event, "scenarios": res}


def swap(event: int, driver: str, laps: int, deal: str = "inside") -> dict:
    """A reversed-pace grid (see the module). `deal` "held" (int10): the deal
    of the five paces to the five grid places, of all 120, that holds the most
    cars up — a rival at least 2 % quicker alone ON ITS OWN LINE than a car it
    starts behind — then the most pairs out of order (the GRAND FINAL's int8 /
    int10 fields, dealt by the INSIDE-line lap, put the quicker paces on the
    slow WIDE line: laps alone within 2 % of each other, at most one pair).
    `deal` "own" (int22): no deal — the field's own paces where its grid
    puts them, the race the event is (the same readings)."""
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
        # the reversal, built explicitly: the five paces ranked by a lap
        # alone on one line (INSIDE, lines_model), the quickest given to car
        # 1 (the back of the grid) ... the slowest to car 5 (pole). (It was
        # a pairwise swap, 1 <-> 5 and 2 <-> 4, which reverses only a field
        # in pace order; phase 2's fields are not — cars 1..4 sit at
        # +4.0 / +6.5 / +1.0 / +3.5 % of the stock car's lap, so the swap
        # left the GRAND FINAL's quickest pace on car 1 but its next two on
        # cars 5 and 3, and on ROOKIE CUP 2 its second-slowest on pole.)
        # Each car then runs its grid place's line, and WIDE (cars 1 and 2)
        # is the slow one, so car 2's lap alone can still be the slowest;
        # on the GRAND FINAL, ROOKIE CUP 2 and STREET CUP 3 no deal of the
        # five paces does better (the fewest pairs out of order, each on its
        # own line: the same deal as this).
        paces = [{nm: cars[i][nm] for nm in ("AISPD", "AISPDD", "AITOP", "ACCROW")} for i in range(1, N)]
        if deal != "own":                        # (int22) "own": the field as raced, no deal
            paces.sort(key=lambda p: LM.predict(tr, p["AISPD"], p["AITOP"], g.accrow(p["ACCROW"]), INSIDE,
                                                laps=2, aispdd=p["AISPDD"])[1])
        if deal == "held":
            import itertools
            homes = [cars[i]["HOME"] for i in range(1, N)]
            lap = {(k, h): LM.predict(tr, p["AISPD"], p["AITOP"], g.accrow(p["ACCROW"]), h, laps=2,
                                      aispdd=p["AISPDD"])[1]
                   for k, p in enumerate(paces) for h in set(homes)}

            def score(perm):                     # perm[i]: the pace of car i + 1
                t = [lap[(perm[i], homes[i])] for i in range(N - 1)]
                held = sum(1 for j in range(N - 1) for i in range(j + 1, N - 1) if t[i] >= t[j] * 1.02)
                out = sum(1 for j in range(N - 1) for i in range(j + 1, N - 1) if t[i] > t[j])
                return held, out
            best = max(itertools.permutations(range(N - 1)), key=score)
            paces = [paces[k] for k in best]
        for i, p in zip(range(1, N), paces):
            for nm, v in p.items():
                put(m, g, i, nm, v)
        cars = g.cars()
        pace = {i: {k: cars[i][k] for k in ("AISPD", "AISPDD", "AITOP", "ACCROW", "HOME")} for i in range(1, N)}
        for p in pace.values():                  # (the row itself, int9: lines_model reads it)
            p["ACCROW"] = g.accrow(p["ACCROW"])
        # each rival's lap alone on its line, with its (swapped) pace: lines_model
        alone = {i: LM.predict(tr, p["AISPD"], p["AITOP"], p["ACCROW"], p["HOME"], laps=2,
                               aispdd=p["AISPDD"])[1] / 60.0
                 for i, p in pace.items()}
        if driver == "parked":
            park_player(m, g, path)
        state = {"side": 0, "hold": 0, "flip": 0, "driver": driver}
        prev, tick = g.cars(), g.race("US_TICKS")
        seen = [c["LAP"] for c in prev]
        crossed = {i: [] for i in range(1, N)}
        rr, off = [], {i: 0 for i in range(1, N)}
        # (int10) each spell a rival is off the road: [car, first tick, last
        # tick, its last contact with the player's car before the spell began
        # or during it (ticks from the green, None: none)] — to tell a rival
        # the player's car shoved off from one that left the road on its own
        last_rp, off_spells, open_off = {}, [], {}
        yield_run = {i: 0 for i in range(1, N)}
        yield_max = {i: 0 for i in range(1, N)}
        crawl_run = {i: 0 for i in range(1, N)}
        crawl_max = {i: 0 for i in range(1, N)}
        crawl_at = {i: None for i in range(1, N)}
        # (int6) the same reading with the ticks a car is LIFTING for a
        # let-by left out (CF_LET: the asker's pass, bounded by the let-by
        # rule's own 8 s, not a crawl), and the longest crawl spell's lifted
        # ticks
        crawl_run_nl = {i: 0 for i in range(1, N)}
        crawl_max_nl = {i: 0 for i in range(1, N)}
        crawl_lift = {i: 0 for i in range(1, N)}
        crawl_lift_max = {i: 0 for i in range(1, N)}
        orders, frames, trace = [], 0, []
        green = g.race("US_TICKS")
        # the round-4 race remediation-2: every let-by (a rival lifting: CF_LET),
        # who asked it (the passer whose CF_PASS names it), how near the
        # player's car was to the lifting car (the largest axis, texels);
        # every pass given up on (a rival's CF_PASS taking the yield bit, not
        # a merge's), by (passer, passed); rival-player contact ticks
        lets, open_lets, aborts, rp, abort_list, abort_at = [], {}, {}, 0, [], []
        fol = {}                             # (a, b): [first tick a followed b (s), ticks it did]
        was_yield = {i: False for i in range(1, N)}
        was_pass, attempts = {i: False for i in range(1, N)}, []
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
                    last_rp[i] = now - green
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
                # every pass as it begins: passer, passed, s from the green, the
                # bake's window for its new line and the passed car's there
                # (lines_model), asked for (PS_PUSH); the record (CF_ABRT)
                on = bool(c["PASS"] & 1) and not c["PASS"] & (32 | 64 | 128 | 256)
                if on and not was_pass[i]:
                    pd = (c["PASS"] & 14) // 2
                    lb = cars[pd]["LN"]
                    attempts.append([i, pd, round((now - green) / 60.0, 2),
                                     tr.window(c["LN"], lb, c["ST"] >> 1) if lb < 3 and lb != c["LN"] else None,
                                     bool(c["PASS"] & 512), c["ABRT"]])
                was_pass[i] = on
                y = bool(c["PASS"] & 128) and not c["PASS"] & 32
                if y and not was_yield[i]:
                    passed = (c["PASS"] & 14) // 2
                    key = f"{i}-{passed}"
                    aborts[key] = aborts.get(key, 0) + 1
                    # given up behind a third car on the passing line (its
                    # CF_FOL names another car, 0 the player's) or not (None)
                    third = (c["FOL"] & 14) // 2 if c["FOL"] & 1 else None
                    abort_list.append([i, passed, None if third == passed else third, now - green])
                    # (int21) where it gave up: the passer's station and
                    # line, the passed car's, the bake's window left for the
                    # pair there (cells; None: the same line or a lane) and
                    # the gap (stations, + the passed car ahead)
                    pc = cars[passed]
                    gap = ((pc["ST"] - c["ST"] + S // 2) % S) - S // 2
                    abort_at.append([i, passed, now - green, c["ST"], c["LN"], pc["ST"], pc["LN"],
                                     tr.window(c["LN"], pc["LN"], c["ST"] >> 1)
                                     if pc["LN"] < 3 and pc["LN"] != c["LN"] and c["LN"] < 3 else None,
                                     gap, c["LAP"]])
                was_yield[i] = y
                if c["LAP"] != seen[i]:
                    seen[i] = c["LAP"]
                    crossed[i].append(now)
                off[i] += LW.offroad(floor.surf(c["X"], c["Y"]))
                if LW.offroad(floor.surf(c["X"], c["Y"])):
                    sp = open_off.setdefault(i, [i, now - green, now - green, last_rp.get(i)])
                    sp[2], sp[3] = now - green, last_rp.get(i)
                elif i in open_off:
                    off_spells.append(open_off.pop(i))
                y = bool(c["PASS"] & 128)
                yield_run[i] = yield_run[i] + (now - tick) if y else 0
                yield_max[i] = max(yield_max[i], yield_run[i])
                # a crawl (the no-crawl test's own reading): more than a texel
                # a tick under its pace and under every rival up to eight
                # stations ahead, on the road, free of contact
                ahead = [cars[k]["SPD"] for k in range(1, N) if k != i and
                         0 < ((cars[k]["ST"] - c["ST"] + S // 2) % S) - S // 2 <= 8]
                # (int11, the int10 audit-1 A1-1) and only WITH a car in that
                # window: with nobody ahead `all([])` was true, so a car still
                # pulling up to its pace out of a slow corner read as a crawl —
                # every rival out of RED MESA's Narrows on the dirt (int10 left
                # the dirt cells out instead, 21 % of that lap) and the GRAND
                # FINAL swap's car 2 (95 ticks, lapping at its own pace)
                cr = bool(ahead) and c["SPD"] + 256 < c["TGTE"] and all(c["SPD"] + 256 < v for v in ahead) \
                    and not c["HIT"] and not 2 <= c["SURF"] <= 4 and now - 200 > 300
                crawl_run[i] = crawl_run[i] + (now - tick) if cr else 0
                crawl_lift[i] = crawl_lift[i] + (now - tick) if cr and c["LET"] else (crawl_lift[i] if cr else 0)
                if crawl_run[i] > crawl_max[i]:
                    crawl_lift_max[i] = crawl_lift[i]
                if crawl_run[i] > crawl_max[i]:
                    crawl_at[i] = [c["ST"], c["LAP"], tr.dirt(c["ST"] >> 1)]   # (int10) where
                crawl_max[i] = max(crawl_max[i], crawl_run[i])
                cn = cr and not c["LET"]
                crawl_run_nl[i] = crawl_run_nl[i] + (now - tick) if cn else (crawl_run_nl[i] if cr else 0)
                crawl_max_nl[i] = max(crawl_max_nl[i], crawl_run_nl[i])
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
                "crawl_max_unlifted": crawl_max_nl, "crawl_at": crawl_at, "crawl_lifted": crawl_lift_max,
                "pace": pace, "changes": changes, "final_order": orders[-1][1] if orders else None,
                "passn": g.race("US_PASSN"), "place": g.race("US_PLACE"), "trace": trace,
                "lets": lets + list(open_lets.values()), "aborts": aborts, "rp_ticks": rp,
                "behind": behind, "fol": fol, "seconds": round((now - green) / 60.0, 2),
                "held_order": list(held) if held else None, "green": green,
                "let_behind": let_behind + [v for v in behind_run.values() if v],
                "abort_list": abort_list, "abort_at": abort_at, "attempts": attempts,
                "off_spells": off_spells + list(open_off.values())}


# --- the round-4 race remediation-3: the player's car passed as a rival is -----
PS_YIELD, PS_BACK, PS_HOME, PS_MERGE, PS_PUSH = 128, 256, 64, 32, 512
FS_PASS_WIN = LW.asm_const("FGT_LN_PASS_WIN")      # cells: the shortest window a pass begins on
SHARE = 0.6                                         # the held car's speed: this of the rival's pace there


def curvature(tr, i: int) -> int:
    """|H[i + 1] - H[i]|: a chord's turn to the next (256ths of a turn)."""
    return abs(((tr.H((i + 1) % tr.S) - tr.H(i % tr.S) + 128) & 255) - 128)


def places(tr, line: int) -> dict:
    """Where on the circuit to hold the player's car on `line`: the longest
    straight (the first station of the longest run whose chords turn by
    1/256 or less), and the curviest stretch of 24 stations or more where no
    other line stays apart from `line` long enough to pass on (the bake's
    window under FGT_LN_PASS_WIN cells for both: the rival must follow
    through it), with its length."""
    S = tr.S
    best, run, start = (0, 0), 0, 0
    for i in range(2 * S):
        if curvature(tr, i) <= 1:
            run += 1
            if run > best[0]:
                best = (run, start % S)
        else:
            run, start = 0, i + 1
    others = [o for o in range(3) if o != line]
    runs, run, start = [], 0, 0
    for i in range(2 * S):
        if max(tr.window(o, line, (i % S) >> 1) for o in others) < FS_PASS_WIN:
            run += 1
        else:
            if run >= 24 and start < S:
                runs.append((start % S, run))
            run, start = 0, i + 1
    bend = max(runs, key=lambda r: sum(curvature(tr, r[0] + k) for k in range(r[1])))
    return {"straight": best[1], "straight_len": min(best[0], S), "bend": bend[0], "bend_len": bend[1],
            "bend_turn": sum(curvature(tr, bend[0] + k) for k in range(bend[1]))}


class Held:
    """The player's car HELD on a baked line at a set speed (a construction):
    put every frame where fgtl_place would put a follower on `line` at its
    station and fraction (lines_model), run on by `spd` (8.8 texels a tick)
    times the race ticks since, heading along the station's chord, CF_SPD and
    CF_AITOP `spd` (the rivals following it read its speed), its waypoint the
    last one whose station it has passed (so fgtr_track and the rescue leave
    it alone); finished (CF_PLACE: no catch-up easing either way). The
    kernel finds it on the lap by itself (fgtl_ptrack, fgtl_pfind)."""

    def __init__(self, m, g, tr, line: int, st: int, sf: int, spd: int, lap: int):
        self.m, self.g, self.tr = m, g, tr
        self.line, self.st, self.sf, self.spd, self.lap = line, st % tr.S, sf, spd, lap
        self.wss = [tr.ws(w) for w in range(tr.nwp)]
        self.put()

    def wp(self) -> int:
        S = self.tr.S
        return min(range(len(self.wss)), key=lambda w: (self.st - self.wss[w]) % S)

    def put(self):
        x, fx, y, fy = self.tr.point(self.line, self.st, self.sf)
        h = (self.tr.H(self.st) << 8) & 0xFFFF
        for nm, v in (("X", x), ("OX", x), ("FX", fx), ("Y", y), ("OY", y), ("FY", fy), ("H", h), ("VD", h),
                      ("SPD", self.spd), ("SPF", 0), ("AITOP", self.spd), ("AISPD", 255), ("PLACE", N),
                      ("STUCK", 0), ("LOST", 0), ("WP", self.wp()), ("LAP", self.lap)):
            put(self.m, self.g, 0, nm, v)

    def run(self, ticks: int):
        self.sf += self.spd * ticks
        while self.sf >= 4096:
            self.sf -= 4096
            self.st += 1
            if self.st == self.tr.S:
                self.st, self.lap = 0, self.lap + 1
        self.put()


def ahead_of(tr, c, held) -> float:
    """How far rival c is ahead of the held car along the lap, stations
    (within half a lap either way)."""
    S4 = tr.S * 4096
    d = (c["ST"] * 4096 + c["SF"] - held.st * 4096 - held.sf) % S4
    return (d - S4 if d >= S4 // 2 else d) / 4096


def pslow(event: int, where: str, seconds: float = 45.0) -> dict:
    """The player's car held slower on the quickest rival's own line (Held),
    put so that the rival catches it on the circuit's longest straight or
    in its tightest bend (`where`), the field having raced 20 s with the
    player parked. Every frame: each rival's CF_FOL (following car 0: low
    bits 1), CF_PASS (a pass on car 0: low bits 1), its place along the lap
    against the held car's; each pass on car 0 as it begins — the rival's
    station, the line it moves to (CF_LN) and from (CF_MFROM - 1), the
    held line, the bake's window for that pair there (lines_model), how near
    across any other rival is to the passing line from one station behind
    to five ahead, and the held car across from it; when it is by (four
    stations ahead of the held car, on its own line again); rival-player
    and rival-rival contact (the kernel's hold); the floor under every rival."""
    with Machine(str(play.ROM)) as m:
        g = LW._boot(m, event)
        track = g.g8("US_TRACK")
        floor = LW.Floor(track, play.ASSETS)
        path = g.load_path(track)
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        S = tr.S
        while g.race("US_PHASE") == 0:
            m.advance(1)
        park_player(m, g, path)
        m.advance(60 * 20)
        cars = g.cars()
        R = next((r for r in (5, 4, 3) if cars[r]["PASS"] == 0 and cars[r]["LAT"] == 0 and cars[r]["MK"] == 0
                  and cars[r]["LN"] == cars[r]["HOME"]), 5)
        line = cars[R]["HOME"]
        pl = places(tr, line)
        target = pl[where]
        span = pl["straight_len"] if where == "straight" else pl["bend_len"]
        aispd, aitop, aispdd = cars[R]["AISPD"], cars[R]["AITOP"], cars[R]["AISPDD"]

        def vh(st):                                  # the held car's speed: 0.6 of the rival's pace there
            return int(SHARE * tr.target(line, st % S, aispd, aitop, aispdd))
        v = vh(target)
        # the held car put at the stretch's start, gap0 stations ahead of the
        # rival: it is caught there
        gap0 = 8
        s0 = (target + 2) % S
        # the rival at the station gap0 behind s0, then the tick before the
        # kernel looks for a lost player's car (every 16): it is found at once
        n = 0
        while n < 60 * 120 and (s0 - gap0 - g.cars()[R]["ST"]) % S > 2:
            m.advance(1)
            n += 1
        while g.race("US_TICKS") % 16 != 14:
            m.advance(1)
        cars = g.cars()
        s0 = (cars[R]["ST"] + gap0) % S
        held = Held(m, g, tr, line, s0, 0, v, cars[R]["LAP"])
        prev, tick = g.cars(), g.race("US_TICKS")
        t_put = tick
        ev = {i: {"caught": None, "passes": [], "by": None, "gave_up": 0} for i in range(1, N)}
        was_pass = {i: False for i in range(1, N)}
        rp, rr, off = [], [], {i: 0 for i in range(1, N)}
        spells, last_rp = [], {}
        fol0 = {i: 0 for i in range(1, N)}
        trace = []
        for _f in range(int(60 * seconds)):
            m.advance(1)
            cars, now = g.cars(), g.race("US_TICKS")
            held.spd = vh(held.st)
            held.run(now - tick)
            if TRACE and (_f % 15 == 0 or _f < 150):
                trace.append([now - t_put, held.st, held.sf, cars[0]["ST"], cars[0]["SF"], cars[0]["HIT"],
                              cars[0]["D16"], held.line, 4 * tr.D(held.line, held.st)] +
                             [[cars[k][f_] for f_ in ("ST", "SF", "LN", "LAT", "SPD", "TGTE", "FOL", "PASS", "HELD",
                                                      "PCAR", "PACC", "ABRT", "D16")] for k in range(1, N)])
            for i, j in LW.kernel_contacts(prev, cars, now - tick):
                # (with the player's car: how far the rival is ahead of the
                # held car then, stations, its speed and the held car's —
                # the held car is a scripted object at a set speed that
                # never brakes, so it runs into a rival ahead of it that is
                # slower; a rival behind it, level with it, or just ahead
                # and quicker — cutting in — ran into the player's car)
                if j == 0:
                    # (each spell of contact by its first tick: where the
                    # rival was then and its speed the frame before, when the
                    # two speeds had not yet met)
                    if not rp or rp[-1][1] != i or now - t_put - last_rp.get(i, -99) > 2:
                        spells.append((now - t_put, i, round(ahead_of(tr, cars[i], held), 2), prev[i]["SPD"],
                                       held.spd))
                    last_rp[i] = now - t_put
                    rp.append((now - t_put, i, round(ahead_of(tr, cars[i], held), 2), cars[i]["SPD"], held.spd))
                else:
                    rr.append((now - t_put, i, j))
            for i in range(1, N):
                c = cars[i]
                e = ev[i]
                off[i] += LW.offroad(floor.surf(c["X"], c["Y"]))
                if (c["FOL"] & 0x0F) == 1:
                    fol0[i] += now - tick
                    if e["caught"] is None:
                        # where it caught it, the turn there, and how many
                        # stations the held line runs from the held car
                        # before another line stays apart from it long
                        # enough to pass on (the bake's window, lines_model)
                        # stations, and the held car's time through them (s)
                        k = 0
                        while k < S and max(tr.window(o, line, ((held.st + k) % S) >> 1)
                                            for o in range(3) if o != line) < FS_PASS_WIN:
                            k += 1
                        through = sum(4096 / vh(held.st + q) for q in range(k)) / 60.0
                        e["caught"] = [now - t_put, c["ST"], curvature(tr, c["ST"]), k, held.st, round(through, 2)]
                on = (c["PASS"] & 0x0F) == 1 and not c["PASS"] & (PS_YIELD | PS_BACK | PS_MERGE)
                if on and not was_pass[i] and not c["PASS"] & PS_HOME:
                    frm = c["MFROM"] - 1 if c["MFROM"] else None
                    near = []
                    for k in range(1, N):
                        if k == i:
                            continue
                        ck = cars[k]
                        dg = ((ck["ST"] - c["ST"] + S // 2) % S) - S // 2
                        if -1 <= dg <= 5:
                            near.append(round(abs(LW.across16(ck) - LW.line16(tr, c["LN"], c)) / 16, 1))
                    hx = abs(4 * tr.D(line, held.st) - LW.line16(tr, c["LN"], c)) / 16
                    e["passes"].append({"t": now - t_put, "st": c["ST"], "to": c["LN"], "from": frm,
                                        "held": line, "window": tr.window(c["LN"], line, c["ST"] >> 1),
                                        "rivals_across": near, "held_across": round(hx, 1),
                                        "gap": round(-ahead_of(tr, c, held), 2)})
                if was_pass[i] and c["PASS"] & PS_YIELD and (c["PASS"] & 0x0F) == 1:
                    e["gave_up"] += 1
                was_pass[i] = on
                if e["caught"] is not None and e["by"] is None and ahead_of(tr, c, held) >= 4 \
                        and c["PASS"] == 0 and c["LAT"] == 0:
                    e["by"] = now - t_put
            prev, tick = cars, now
        return {"event": event, "where": where, "places": pl, "rival": R, "line": line, "v": v, "S": S,
                "put_at": s0, "put_gap": gap0, "seconds": seconds, "events": ev, "rp": rp[:20],
                "rp_ticks": len(rp), "rp_spells": spells,
                "rp_rival": [c for c in spells if c[2] <= 0.3 or c[3] >= c[4]],
                "rr": rr[:20],
                "rr_ticks": len(rr), "off": off, "fol0": fol0, "trace": trace,
                "window_min": FS_PASS_WIN}


def pabrt(event: int, seconds: float = 130.0) -> dict:
    """The give-up record (CF_ABRT): pslow's construction on the longest
    straight, but whenever the rival's pass on the held car is running (not
    yet dropping back) the held car runs at the rival's own speed, so the
    pass gains nothing and gives up (the gain check, FGT_LN_GAIN turns, or
    the window running out); then the held car slows again. Every pass on
    car 0 as it begins (the bake's window for the pair there, lines_model)
    and every give-up; the rival is never out of touch of the held car (it
    follows it). A pass given up is not to be tried again on that car on a
    window no longer than the one given up on."""
    with Machine(str(play.ROM)) as m:
        g = LW._boot(m, event)
        track = g.g8("US_TRACK")
        path = g.load_path(track)
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        S = tr.S
        while g.race("US_PHASE") == 0:
            m.advance(1)
        park_player(m, g, path)
        m.advance(60 * 20)
        cars = g.cars()
        R = next((r for r in (5, 4, 3) if cars[r]["PASS"] == 0 and cars[r]["LAT"] == 0 and cars[r]["MK"] == 0
                  and cars[r]["LN"] == cars[r]["HOME"]), 5)
        line = cars[R]["HOME"]
        target = places(tr, line)["straight"]
        aispd, aitop, aispdd = cars[R]["AISPD"], cars[R]["AITOP"], cars[R]["AISPDD"]
        gap0 = 8
        s0 = (target + 2) % S
        n = 0
        while n < 60 * 120 and (s0 - gap0 - g.cars()[R]["ST"]) % S > 2:
            m.advance(1)
            n += 1
        while g.race("US_TICKS") % 16 != 14:
            m.advance(1)
        cars = g.cars()
        held = Held(m, g, tr, line, (cars[R]["ST"] + gap0) % S, 0,
                    int(SHARE * tr.target(line, (cars[R]["ST"] + gap0) % S, aispd, aitop, aispdd)), cars[R]["LAP"])
        prev, tick = g.cars(), g.race("US_TICKS")
        t_put = tick
        attempts, was, rp, gaps = [], False, 0, []
        for _f in range(int(60 * seconds)):
            m.advance(1)
            cars, now = g.cars(), g.race("US_TICKS")
            c = cars[R]
            on = (c["PASS"] & 0x0F) == 1 and not c["PASS"] & (PS_YIELD | PS_BACK | PS_MERGE | PS_HOME)
            # (a pass on car 0 running: the held car keeps level with the
            # rival; given up — dropping back, or back on its line — while
            # it is not yet three stations behind, a little quicker: it does
            # not let the rival by, nor get away from it)
            if on:
                held.spd = c["SPD"]
            else:
                v = int(SHARE * tr.target(line, held.st, aispd, aitop, aispdd))
                held.spd = max(v, c["SPD"] + 128) if (c["PASS"] & 0x0F) == 1 and ahead_of(tr, c, held) > -3 else v
            held.run(now - tick)
            rp += sum(1 for _i, j in LW.kernel_contacts(prev, cars, now - tick) if j == 0)
            if on and not was:
                attempts.append({"t": now - t_put, "st": c["ST"], "to": c["LN"],
                                 "window": tr.window(c["LN"], line, c["ST"] >> 1), "gave_up": False,
                                 "abrt": c["ABRT"]})
            if was and (c["PASS"] & 0x0F) == 1 and c["PASS"] & PS_YIELD and attempts:
                attempts[-1]["gave_up"] = True
                attempts[-1]["abrt_after"] = c["ABRT"]
            was = on
            gaps.append(-ahead_of(tr, c, held))
            prev, tick = cars, now
        return {"event": event, "rival": R, "line": line, "attempts": attempts, "rp_ticks": rp,
                "gap_min": round(min(gaps), 2), "gap_max": round(max(gaps), 2),
                "out_of_touch": sum(1 for x in gaps if not -2 <= x <= 24)}


def plet(event: int, seconds: float = 120.0) -> dict:
    """N8 (no lift just in front of the player's car), the lift's renewal:
    swap's reversed-pace grid, the player parked; the first time a rival
    lifts to let a car by (CF_LET, the passer's CF_PASS asked: PS_PUSH), the
    player's car is put 40 texels behind the lifting car along its heading
    (the tangent of CF_NX / CF_NY), across where it is, and HELD there —
    every frame at that place behind it, at its speed — through the let-by.
    Every tick: whether the lifting car still lifts with the player's car
    within 64 texels behind it and 28 across (the kernel finds the player's
    car on the lap, then does not renew the lift: it runs out). Before the
    player arrives the lift is renewed every turn; with it there, for no
    more than a turn and the run-out after the kernel has it on the lap."""
    with Machine(str(play.ROM)) as m:
        g = LW._boot(m, event)
        track = g.g8("US_TRACK")
        path = g.load_path(track)
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        S = tr.S
        while g.race("US_PHASE") == 0:
            m.advance(1)
        cars = g.cars()
        for x_, y_ in ((1, 5), (2, 4)):
            for nm in ("AISPD", "AITOP", "ACCROW"):
                vx, vy = cars[x_][nm], cars[y_][nm]
                put(m, g, x_, nm, vy)
                put(m, g, y_, nm, vx)
        park_player(m, g, path)
        s16 = lambda v_: v_ - 65536 if v_ >= 32768 else v_
        wss = [tr.ws(w) for w in range(tr.nwp)]
        prev, tick = g.cars(), g.race("US_TICKS")
        green = tick
        B = A = None
        runs, behind, lift_before, t_put, found, ticks_lift = [], 0, 0, None, None, []
        for _f in range(int(60 * seconds)):
            m.advance(1)
            cars, now = g.cars(), g.race("US_TICKS")
            if B is None:
                for i in range(1, N):
                    if cars[i]["LET"]:
                        by = [k for k in range(1, N) if k != i and (cars[k]["PASS"] & 0x0F) == i * 2 + 1
                              and cars[k]["PASS"] & PS_PUSH]
                        if by and now % 16 == 14:
                            B, A = i, by[0]
                            t_put = now
                            break
            if B is not None:
                c = cars[B]
                nx, ny = s16(c["NX"]) / 256.0, s16(c["NY"]) / 256.0
                px = (c["X"] - 40 * ny) % 4096
                py = (c["Y"] + 40 * nx) % 4096
                st = c["ST"]
                wp = min(range(len(wss)), key=lambda w: (st - 3 - wss[w]) % S)
                h = c["H"]
                for nm, val in (("X", int(px)), ("OX", int(px)), ("Y", int(py)), ("OY", int(py)), ("H", h),
                                ("VD", h), ("SPD", c["SPD"]), ("AITOP", c["SPD"]), ("STUCK", 0), ("LOST", 0),
                                ("WP", wp), ("LAP", c["LAP"])):
                    put(m, g, 0, nm, val)
                c0 = g.cars()[0]
                if found is None and not c0["HIT"]:
                    found = now - t_put
                dx, dy = LW.wrap(c0["X"] - c["X"]), LW.wrap(c0["Y"] - c["Y"])
                along, across = dx * ny - dy * nx, dx * nx + dy * ny
                if c["LET"]:
                    ticks_lift.append(now - t_put)
                if c["LET"] and -64 < along < 0 and abs(across) < 28:
                    behind += now - tick
                elif behind:
                    runs.append(behind)
                    behind = 0
                if now - t_put > 60 * 6:
                    break
            prev, tick = cars, now
        if behind:
            runs.append(behind)
        return {"event": event, "lifter": B, "passer": A, "put_at": None if t_put is None else (t_put - green) / 60.0,
                "found_after": found, "runs": runs, "lift_ticks_after_put": ticks_lift[-1] if ticks_lift else None,
                "lifting_ticks": len(ticks_lift)}


# --- the stopped-player pass: a parked or crawling player's car is passed ------
STOP_SHARE = {"straight": 0.0, "apex": 0.0, "across": 0.0, "crawl": 0.1}
PS_ROUND = 1024                                     # fgt_lines.asm: going round the stopped player's car
SHOTS = os.environ.get("FGT_SHOTS")                 # pstop: screenshots of a rival going round, here


def apex(tr, line: int = INSIDE) -> int:
    """The circuit's tightest bend's apex: the station whose chords turn the
    most over the five round it."""
    S = tr.S
    return max(range(S), key=lambda i: sum(curvature(tr, (i + k) % S) for k in range(-2, 3)))


def pstop(event: int, where: str, cap_s: float = 400.0, split: bool = False) -> dict:
    """The player's car stopped (or crawling at a tenth of the quickest
    rival's pace) on the circuit: on the racing line (INSIDE, the two
    quickest cars') half-way down the longest straight (`straight`; `split`:
    in the split's own branch instead), on it at the tightest bend's apex
    (`apex`), across the road there (on the centre line, turned a quarter:
    `across`), or crawling from the straight on INSIDE (`crawl`).

    (int23, the int22 audit-2 N-4) DRIVEN there by the pad, as pdrive: from
    the green, play.Career.drive's pursuit driver on a path moved onto that
    line (or the centre) for its last waypoints (offset_path), to the
    waypoint at that station on lap 1 — the game tracks the car's waypoint,
    lap and station itself — then held there at rest every frame (X, Y,
    heading, speed; `across` its heading a quarter turned: a car spun across
    the road), or (`crawl`) driven on by the pad at a tenth of the quickest
    rival's pace there (crawl_pad: the pursuit's steering, the throttle and
    the brake). Nothing else of it is written: no CF_PLACE (int22 and before
    wrote CF_PLACE = 6 — counted home, the rubber band off — and its AITOP
    and AISPD, which a stopped player's car does not carry, and put it on
    the road 20 s after the green where no rival was near). So it stops in
    the field, rivals close behind it, as a player's would. Then round_watch
    until every rival is home: every frame each rival's place along the lap
    against the player's car; an encounter begins when a rival is within 8
    stations behind it and ends when that rival is four stations ahead of it
    on its own line again (CF_PASS 0, CF_LAT 0): its length (ticks). Contact
    (the kernel's hold, with the player's car and between rivals), the floor
    under every rival, and how long each rival was at under half a texel a
    tick."""
    with Machine(str(play.ROM)) as m:
        g = LW._boot(m, event)
        track = g.g8("US_TRACK")
        floor = LW.Floor(track, play.ASSETS)
        path = g.load_path(track)
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        S = tr.S
        line, off, turn = INSIDE, 0.0, 0
        if where in ("straight", "crawl"):
            if split and tr.bn:
                s0 = tr.bs + tr.bn // 2
            else:
                pl = places(tr, INSIDE)
                s0 = (pl["straight"] + pl["straight_len"] // 2) % S
        else:
            s0 = apex(tr)
            if where == "across":
                line, off, turn = 1, -tr.D(1, s0) / 4.0, 64     # (MIDDLE: onto the centre line)
        n = len(path)
        k = min(range(n), key=lambda w: min((tr.ws(w) - s0) % S, (s0 - tr.ws(w)) % S))
        path = offset_path(tr, path, k, line, off)
        g.load_path = lambda _t: path

        class Done(Exception):
            pass

        def at_k(_f, gg):
            c = gg.cars()[0]
            if c["LAP"] >= 1 and k - 1 <= c["WP"] <= k + 2:
                raise Done
        try:
            g.drive(on_frame=at_k)
        except Done:
            pass
        c0 = g.cars()[0]
        x, y = c0["X"], c0["Y"]
        h = (c0["H"] + (turn << 8)) & 0xFFFF
        cars = g.cars()
        fast = max(range(1, N), key=lambda r: cars[r]["AITOP"])
        aispd, aitop, aispdd = cars[fast]["AISPD"], cars[fast]["AITOP"], cars[fast]["AISPDD"]
        share = STOP_SHARE[where]

        def vh(st):
            return int(share * tr.target(INSIDE, st % S, aispd, aitop, aispdd))

        if where == "crawl":
            held = Parked(c0["ST"], c0["SF"])

            def pad():
                return crawl_pad(g, path, vh)

            def hold(_dt):
                c = g.cars()[0]
                held.st, held.sf = c["ST"], c["SF"]
        else:
            def put0():
                for nm, v in (("X", x), ("OX", x), ("Y", y), ("OY", y), ("H", h), ("SPD", 0), ("SPF", 0)):
                    put(m, g, 0, nm, v)
            for _ in range(8):                      # (the kernel measures it: a tick in four)
                put0()
                m.advance(1)
            c0 = g.cars()[0]
            held = Parked(c0["ST"], c0["SF"])
            pad = None

            def hold(_dt):
                put0()
        out = round_watch(m, g, tr, floor, held, hold, cap_s, f"pstop_{event}_{where}", pad=pad)
        out.update({"event": event, "where": where, "split": split, "S": S, "at": c0["ST"], "s0": s0,
                    "wp": c0["WP"], "lap": c0["LAP"], "line": line, "lat": round(off, 2), "share": share})
        return out


def crawl_pad(g, path, vh) -> dict:
    """(int23) One frame of a crawling player's pad: play.Career.drive's pure
    pursuit (three waypoints on) and the throttle or the brake to hold the
    speed at vh(its station)."""
    c = g.cars()[0]
    tx, ty = play.aim(path, c["WP"] + 3, c)
    dx = ((tx - c["X"] + 2048) % 4096) - 2048
    dy = ((ty - c["Y"] + 2048) % 4096) - 2048
    want = math.degrees(math.atan2(dx, -dy)) % 360.0
    have = c["H"] / 65536.0 * 360.0
    err = ((want - have + 180.0) % 360.0) - 180.0
    pad = {}
    if err > 2.0:
        pad["right"] = True
    elif err < -2.0:
        pad["left"] = True
    v = vh(c["ST"])
    if c["SPD"] > v + 8:
        pad["y"] = True
    elif c["SPD"] < v:
        pad["b"] = True
    return pad


def round_watch(m, g, tr, floor, held, hold, cap_s: float, shot_name: str, pad=None) -> dict:
    """(int22: pstop's watch, shared with pdrive.) From now (the player's car
    just put), every frame: `hold(race ticks since the last frame)` keeps the
    player's car where it is; each rival's place along the lap against it
    (`held.st`, `held.sf`); an encounter begins when a rival is within 8
    stations behind it and ends when that rival is four stations ahead of it
    on its own line again (CF_PASS 0, CF_LAT 0); contact (the kernel's hold,
    with the player's car and between rivals), the floor under every rival,
    how long each was at under half a texel a tick; until every rival is
    home (CF_PLACE) or `cap_s`. `pad` (int23): the player's pad each frame, or
    none (a neutral pad)."""
    prev, tick = g.cars(), g.race("US_TICKS")
    t_put = tick
    enc = {i: [] for i in range(1, N)}
    open_ = {i: None for i in range(1, N)}
    passes = {i: [] for i in range(1, N)}
    rp, rr, off, slow = [], [], {i: 0 for i in range(1, N)}, {i: 0 for i in range(1, N)}
    home = {i: None for i in range(1, N)}
    trace, shots, last_shot = [], [], -999
    frames = 0
    while frames < int(60 * cap_s):
        m.advance(1, pad1=pad() if pad else None)
        frames += 1
        cars, now = g.cars(), g.race("US_TICKS")
        hold(now - tick)
        for i, j in LW.kernel_contacts(prev, cars, now - tick):
            (rp if j == 0 else rr).append((now - t_put, i, j))
        for i in range(1, N):
            c = cars[i]
            off[i] += LW.offroad(floor.surf(c["X"], c["Y"]))
            if c["SPD"] < 128 and c["PLACE"] == 0:
                slow[i] += now - tick
            if home[i] is None and c["PLACE"]:
                home[i] = now - t_put
                open_[i] = None                 # (home: past the flag, what it does is its own)
            a = ahead_of(tr, c, held)
            if open_[i] is None and -8 <= a <= 0 and c["PLACE"] == 0:
                open_[i] = now - t_put
            if open_[i] is not None:
                on = (c["PASS"] & 0x0F) == 1 and not c["PASS"] & (PS_YIELD | PS_BACK | PS_MERGE | PS_HOME)
                if on and not (prev[i]["PASS"] & 0x0F) == 1:
                    passes[i].append([now - t_put, c["ST"], c["LN"], round(a, 2)])
                if a >= 4 and c["PASS"] == 0 and c["LAT"] == 0:
                    enc[i].append([open_[i], now - t_put - open_[i]])
                    open_[i] = None
                elif a < -9:
                    open_[i] = None
        if SHOTS and len(shots) < 8 and frames - last_shot > 40 and any(
                cars[i]["PASS"] & PS_ROUND and -1.5 <= ahead_of(tr, cars[i], held) <= 0.5 for i in range(1, N)):
            shots.append(m.screenshot(str(Path(SHOTS) / f"{shot_name}_{len(shots)}.png")))
            last_shot = frames
        if TRACE and frames % 30 == 0:
            trace.append([now - t_put, held.st, cars[0]["ST"], cars[0]["HIT"], cars[0]["D16"]] +
                         [[cars[k][f_] for f_ in ("ST", "SF", "LN", "LAT", "SPD", "TGTE", "FOL", "PASS",
                                                  "HELD", "PCAR", "PACC", "ABRT", "LAP", "PLACE")]
                          for k in range(1, N)])
        prev, tick = cars, now
        if all(home[i] is not None for i in range(1, N)):
            break
    return {"encounters": enc, "open": {i: (None if open_[i] is None else (tick - t_put) - open_[i])
                                    for i in range(1, N)},
            "passes": passes, "rp": rp[:20], "rp_ticks": len(rp), "rr": rr[:20], "rr_ticks": len(rr),
            "off": off, "slow": slow, "home": home, "ticks": tick - t_put, "laps": g.g8("US_LAPS"),
            "trace": trace, "shots": shots}


class Parked:
    """(int22) Where the player's car stopped (its own tracked station and
    fraction: CF_ST / CF_SF of car 0, the game's), for ahead_of."""

    def __init__(self, st: int, sf: int):
        self.st, self.sf = st, sf


def offset_path(tr, path, k: int, line: int, off: float) -> list:
    """The driver's path (play.Career.load_path's records) with waypoints
    k - 14 .. k + 8 moved across the road, eased in over the first six and
    out over the last three, to `off` texels off line `line` (its offset at
    the nearest station, + right of travel, as CF_D16 reads): the pursuit
    driver aims three waypoints on, so the ones it aims at as it stops are
    moved too."""
    out = list(path)
    n = len(path)

    def xy(q):
        return q[0] + q[1] / 256.0, q[2] + q[3] / 256.0
    for j in range(k - 14, k + 9):
        x, y, *rest = path[j % n]
        i = min(range(tr.S), key=lambda s_: (LW.wrap(xy(tr.point(1, s_, 0))[0] - x) ** 2
                                             + LW.wrap(xy(tr.point(1, s_, 0))[1] - y) ** 2))
        mx, my = xy(tr.point(1, i, 0))
        nx, ny = xy(tr.point(1, i, 0, 256))
        nx, ny = LW.wrap(nx - mx), LW.wrap(ny - my)              # a texel right of travel
        across = tr.D(1, i) / 4.0 + LW.wrap(x - mx) * nx + LW.wrap(y - my) * ny
        d = (tr.D(line, i) / 4.0 + off - across) * min(1.0, (j - (k - 14)) / 6.0, (k + 9 - j) / 3.0)
        out[j % n] = (int(round(x + d * nx)) % 4096, int(round(y + d * ny)) % 4096, *rest)
    return out


def pdrive(event: int, frac: float, line=None, off: float = 0.0, cap_s: float = 400.0) -> dict:
    """(int22, the int21 audit-1 A1-1's construction) The player's car DRIVEN
    by the pad from the green (play.Career.drive's pursuit driver: the game
    tracks its waypoint, lap and station itself — a teleported car keeps the
    grid's, and the rivals do not see it) to the waypoint `frac` of the way
    round its first lap, then held at rest there every frame (its X, Y,
    heading and speed rewritten; nothing else of it touched: no CF_PLACE, no
    AITOP — a stopped player's car is not home); with `line`, driven the
    last waypoints there `off` texels off that line (the driver's path
    moved across, so the car stops where a player's would, a station or two
    from a rival close behind it: a car moved across after it stopped was put
    into the rival beside it). Then round_watch until every rival is home."""
    with Machine(str(play.ROM)) as m:
        g = LW._boot(m, event)
        track = g.g8("US_TRACK")
        floor = LW.Floor(track, play.ASSETS)
        path = g.load_path(track)
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        k = int(len(path) * frac)
        if line is not None:
            path = offset_path(tr, path, k, line, off)
            g.load_path = lambda _t: path

        class Done(Exception):
            pass

        def at_k(_f, gg):
            c = gg.cars()[0]
            if c["LAP"] >= 1 and k - 1 <= c["WP"] <= k + 2:
                raise Done
        try:
            g.drive(on_frame=at_k)
        except Done:
            pass
        c0 = g.cars()[0]
        x, y, h = c0["X"], c0["Y"], c0["H"]

        def put0():
            for nm, v in (("X", x), ("OX", x), ("Y", y), ("OY", y), ("H", h), ("SPD", 0), ("SPF", 0)):
                put(m, g, 0, nm, v)
        for _ in range(8):                          # (the kernel measures it: a tick in four)
            put0()
            m.advance(1)
        c0 = g.cars()[0]
        held = Parked(c0["ST"], c0["SF"])
        lines_at = [tr.D(L, c0["ST"]) / 4.0 for L in range(3)]
        across = LW.s16(c0["D16"]) / 16.0
        out = round_watch(m, g, tr, floor, held, lambda _dt: put0(), cap_s, f"pdrive_{event}_{k}")
        out.update({"event": event, "frac": frac, "wp": c0["WP"], "lap": c0["LAP"], "S": tr.S, "at": c0["ST"],
                    "across": across, "lines_at": lines_at,
                    "off_lines": [round(across - v, 1) for v in lines_at]})
        return out


def main() -> int:
    kind = sys.argv[1]
    if kind == "level":
        out = level(int(sys.argv[2]))
    elif kind == "rearend":
        out = rearend(int(sys.argv[2]))
    elif kind == "bump":
        out = bump(int(sys.argv[2]))
    elif kind == "swap":
        out = swap(int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), *sys.argv[5:6])
    elif kind == "pslow":
        out = pslow(int(sys.argv[2]), sys.argv[3])
    elif kind == "pabrt":
        out = pabrt(int(sys.argv[2]))
    elif kind == "pstop":
        out = pstop(int(sys.argv[2]), sys.argv[3], *(float(a) for a in sys.argv[4:5]),
                    **({"split": True} if "split" in sys.argv[5:] else {}))
    elif kind == "pdrive":
        out = pdrive(int(sys.argv[2]), float(sys.argv[3]), *(
            (int(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else ()),
            **({"cap_s": float(sys.argv[6])} if len(sys.argv) > 6 else {}))
    elif kind == "plet":
        out = plet(int(sys.argv[2]))
    else:
        raise SystemExit(f"unknown case {kind}")
    print("FGTCASE " + json.dumps(out), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
