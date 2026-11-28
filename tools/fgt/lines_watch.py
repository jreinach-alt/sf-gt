#!/usr/bin/env python3
"""lines_watch.py — what the followers did in a race, read off the emulator.

    python3 tools/fgt/lines_watch.py 11 [--driver sweep|noline|parked] [--frozen DIR]
    python3 tools/fgt/lines_watch.py 5 --knock straight --frozen DIR

What the followers did (docs/fgt/design.md §1.2; the spike that proved them:
docs/fgt/baked_lines_spike.md). Every frame it reads the six cars' fields (positions, speeds,
the followers' stations, lines and offsets) and, from them and the
circuit's own floor (the map and surface table the ROM was built from):

  * grass: every tick a rival's centre sits on grass, sand or a wall — read
    from the MAP under its world position, not from CAR_SURF (a follower on
    its line writes SURF_ROAD without reading the floor: that is the claim
    being tested, so it cannot be the evidence);
  * passes: every change of order between two rivals along the lap that
    lasts two seconds, where it happened (the station, and whether the
    centre line bends there), and whether the pair touched (the kernel's
    contact hold, below) or either left the road within two seconds of it;
    plus the kernel's own pass count (US_PASSN), and every pass the kernel
    began (CF_PASS set on a line, not a merge) with how it ended: by (the
    passer ahead of the passed car when CF_PASS clears) or dropped back;
  * contacts: read from the kernel's own contact hold — fgtl_bump re-arms a
    rival's CF_HIT to FGT_LN_HIT on every tick fgtr_collide finds it touching
    a car (HIT rising, or held, against its once-a-tick count down) — and
    given to the pair when both rivals' holds were re-armed with their boxes
    within a push of touching; NOT a box overlap at the frame's end, which
    fgtr_collide has already pushed apart (audit-1 A1-3: 34 contact ticks,
    0 overlaps); the overlaps are kept as `overlap_rr` for comparison;
  * yields and slow spans: each rival's spans giving way (CF_PASS's yield
    bit), and its longest span more than a texel a tick under both its own
    pace (CF_TGTE) and the speed of every car up to eight stations ahead of
    it, not gaining speed, on the road, free of contact (a crawl: audit-1
    A1-2; a car accelerating to its pace gains speed every tick);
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
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "vendor"))
import field_sweep as FS  # noqa: E402
import lines_model as LM  # noqa: E402
import play  # noqa: E402
from field_design import CLASS_CAR  # noqa: E402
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
        self.map = (assets / f"fgt_track{track}_map.bin").read_bytes()
        self.flags = (assets / "fgt_surfaces.bin").read_bytes()[track * 256:(track + 1) * 256]

    def surf(self, x: int, y: int) -> int:
        return self.flags[self.map[((y & 4095) >> 3) * 512 + ((x & 4095) >> 3)]]


def offroad(s: int) -> bool:
    return 2 <= s <= 4                     # grass, sand, wall


# (int21) An event raced on another layout than its own: FGT_LAYOUT="11:5"
# puts the GRAND FINAL (its laps, its rivals) on GRAND CIRCUIT's first visit,
# the floor the passing tests keyed to event 11 were written for before the
# revisits moved that event to the reversed layout (11). The event table's
# track byte is patched (in ROM0 and its bank-$00 mirror, the bytes the menu
# reads when the event is entered): the race then loads that layout's floor,
# stream, lines, path and grid as it would for its own event.
# (int22, the int21 audit-1 A1-3) ...and its FIELD with it: the revisits
# re-designed the GRAND FINAL's rivals for the reversed layout, so the floor
# alone raced a field / floor pairing no career contains. FIELD_ON names, for
# every (event, layout) an override may ask for, the five rivals a career
# raced there — the event's field on that layout before the revisits — and
# patch_layout writes them into the event's record too (NORMAL's table: the
# passing tests race NORMAL). An override with no entry is refused.
LAYOUT = {int(a): int(b) for a, b in (kv.split(":") for kv in os.environ.get("FGT_LAYOUT", "").split(",") if kv)}
FIELD_ON = {
    # the GRAND FINAL on GRAND CIRCUIT's first visit: its field from int14
    # (5210c36c, re-raced on the walled floor) to the revisits (f8dde98c)
    (11, 5): [(7, 2, 2, 13), (5, 3, 7, 19), (7, 1, 4, 17), (6, 3, 1, 5), (6, 2, 6, 28)],
    # WORLD GP 1 on RED MESA's first visit: the revisits kept its NORMAL field
    # (int21 moved only HARD's pole car)
    (9, 3): [(4, 3, 4, 19), (6, 0, 1, 5), (3, 2, 6, 28), (5, 1, 3, 27), (7, 1, 0, 10)],
}


def layout_of(event: int) -> int:
    """the layout `event` is raced on here: LAYOUT's, else the event table's."""
    import gen_game_data as C
    return LAYOUT.get(event, C.EVENTS[event][1])


def patch_layout(m, event: int, layout: int) -> None:
    """Write `layout` into event `event`'s track byte in the running ROM
    (fgt_event_tab: track, laps, 0, 0, six 4-byte BCD prizes, five rivals),
    found by its header and prizes, once in ROM0 and once in its mirror;
    and (int22) the five rivals a career raced it with on that layout
    (FIELD_ON) over its record's own, read back first."""
    import gen_game_data as C
    _n, track, laps, _c, prizes, rivals = C.EVENTS[event]
    assert (event, layout) in FIELD_ON, \
        f"no field is known for event {event} on layout {layout}: no career raced that pairing"
    field = bytes(b for r in FIELD_ON[(event, layout)] for b in r)
    own = bytes(b for r in rivals for b in r)
    key = bytes((track, laps, 0, 0)) + b"".join(
        bytes(int(b[1:], 16) for b in C.bcd4(p).split(", ")) for p in prizes)
    rom = Path(play.ROM).read_bytes()
    at, i = [], rom.find(key)
    while i >= 0:
        at.append(i)
        i = rom.find(key, i + 1)
    assert len(at) == 2 and at[1] - at[0] == 0x400000, \
        f"event {event}'s record is not once in ROM0 and once in its mirror: {at}"
    for a in at:
        assert m.read_bytes(MemoryType.SnesPrgRom, a + 28, 20) == own, \
            f"event {event}'s rivals are not at its record's offset 28"
        m.write_bytes(MemoryType.SnesPrgRom, a, bytes((layout,)))
        m.write_bytes(MemoryType.SnesPrgRom, a + 28, field)
        assert m.read_bytes(MemoryType.SnesPrgRom, a, 1)[0] == layout
        assert m.read_bytes(MemoryType.SnesPrgRom, a + 28, 20) == field


def _boot(m, event):
    m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
    if event in LAYOUT:
        patch_layout(m, event, LAYOUT[event])
    g = play.Career(m)
    g.boot_to_home()
    g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
    g.enter_event(event, settle=1)
    if event in LAYOUT:
        assert g.g8("US_TRACK") == LAYOUT[event], f"event {event} entered on layout {g.g8('US_TRACK')}"
        models = [c["MODEL"] for c in g.cars()[1:]]
        assert models == [r[0] for r in FIELD_ON[(event, LAYOUT[event])]], \
            f"event {event} on layout {LAYOUT[event]}: the grid's rivals are models {models}"
    return g


def _put(m, g, car, name, value):
    base = g.sym("US_CARS", "race")["start"]
    fi = play.FIELDS.index(name)
    m.write_bytes(W, base + fi * N * 2 + car * 2, struct.pack("<H", value & 0xFFFF))


SEP = 14 * 16       # fgt_lines.asm FGT_LN_SEP: two cars nearer than this across the road share a strip


def across16(c: dict) -> float:
    """Where follower c is across the road as the kernel's strip rule reads
    it (fgtl_across): its line's offset at its station (CF_D16) plus its own
    offset from the line, sixteenths of a texel."""
    return s16(c["D16"]) + s16(c["LAT"]) / 16.0


def line16(tr, line: int, c: dict) -> float:
    """Line `line`'s offset where follower c is (fgtl_dat: between its
    station's and the next's by the fraction run), sixteenths of a texel."""
    f = (c["SF"] >> 4) / 256.0
    return 4 * (tr.D(line, c["ST"]) * (1 - f) + tr.D(line, (c["ST"] + 1) % tr.S) * f)


def unclear(tr, cars: list, i: int, line: int, behind: int, ahead: int) -> list:
    """The other rivals within a texel of sharing line `line`'s strip where
    rival i is (closer than SEP less a texel across the road, by the kernel's
    reading), from `behind` stations behind it to `ahead` ahead."""
    c, S = cars[i], tr.S
    at = line16(tr, line, c)
    out = []
    for j in range(1, len(cars)):
        if j == i:
            continue
        gap = ((cars[j]["ST"] - c["ST"] + S // 2) % S) - S // 2
        if -behind <= gap <= ahead and abs(across16(cars[j]) - at) < SEP - 16:
            out.append((j, gap, round((across16(cars[j]) - at) / 16, 1)))
    return out


def kernel_contacts(prev: list, cars: list, dt: int) -> list:
    """The contacts the kernel registered over `dt` race ticks between two
    reads of the cars: a rival whose contact hold (CF_HIT, counted down once
    a tick, set to FGT_LN_HIT by fgtl_bump on a contact tick) is higher than
    its count down from `prev` allows was in contact. Returns (i, j) for each:
    j the other rival when both were re-armed and their boxes are within a
    push of touching, 0 the player when it is that near, -1 unknown."""
    hit = [i for i in range(1, len(cars))
           if cars[i]["HIT"] and cars[i]["HIT"] > prev[i]["HIT"] - max(dt, 1)]
    near = RADIUS + 3                       # boxes touching, then a texel's push each

    def close(a, b):
        return abs(wrap(cars[a]["X"] - cars[b]["X"])) <= near and abs(wrap(cars[a]["Y"] - cars[b]["Y"])) <= near
    out = []
    for i in hit:
        rr = [j for j in hit if j != i and close(i, j)]
        if rr:
            out.extend((i, j) for j in rr if j > i)
        elif close(i, 0):
            out.append((i, 0))
        else:
            out.append((i, -1))
    return out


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
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        S = tr.S
        state = {"side": 0, "hold": 0, "flip": 0, "noline": driver == "noline"}
        passn_at = g.sym("US_PASSN", "race")["start"]
        while g.race("US_PHASE") == 0:
            m.advance(1)
        cars = g.cars()
        params = {i: {k: cars[i].get(k, 0) for k in ("AISPD", "AISPDD", "AITOP", "ACCROW", "HOME", "MODEL")}
                  for i in range(1, N)}
        for i, p in params.items():             # (the row itself: lines_model reads it)
            p["ROW"] = g.accrow(p["ACCROW"])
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
        overlap_rr = 0
        touch_pl = 0
        contacts = []       # (tick, i, j): the kernel's contact hold (kernel_contacts)
        yields = {i: [] for i in range(1, N)}
        ystart = {i: None for i in range(1, N)}
        slow = {i: 0 for i in range(1, N)}
        slow_max = {i: (0, None) for i in range(1, N)}
        episodes = []       # passes the kernel began: passer, passed, start, end, by
        pass_unclear = []   # passes begun onto a strip that was not clear
        ep_open = {}
        prev = cars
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
            now0 = ticks
            now = g.race("US_TICKS")
            ticks = now
            cars = g.cars()
            racing += 1
            for i, j in kernel_contacts(prev, cars, now - now0):
                contacts.append((now, i, j))
            for i in range(1, N):
                c = cars[i]
                # ---- the yield spans; a crawl: more than a texel a tick under its
                # pace and under every car up to eight stations ahead, on the road
                if c["PASS"] & 128:
                    if ystart[i] is None:
                        ystart[i] = [now, c["SPD"]]
                    ystart[i][1] = min(ystart[i][1], c["SPD"])
                elif ystart[i] is not None:
                    yields[i].append((ystart[i][0], now, ystart[i][1]))
                    ystart[i] = None
                lim = c["TGTE"]
                for j in range(1, N):
                    gap = (cars[j]["ST"] - c["ST"]) % S
                    if j != i and 0 < gap <= 8:
                        lim = min(lim, cars[j]["SPD"])
                if c["SPD"] + 256 < lim and c["SPD"] <= prev[i]["SPD"] and c["HIT"] == 0 \
                        and not offroad(floor.surf(c["X"], c["Y"])):
                    slow[i] += 1
                    if slow[i] > slow_max[i][0]:
                        slow_max[i] = (slow[i], now)
                else:
                    slow[i] = 0
                # ---- a pass the kernel began (on a line, not a merge), and how it ended
                ps, pq = c["PASS"], prev[i]["PASS"]
                if i not in ep_open and ps and not (ps & 32) and c["LN"] < 3:
                    ep_open[i] = {"passer": i, "passed": (ps & 14) >> 1, "start": now, "got": False}
                if i in ep_open and ps & 16:
                    ep_open[i]["got"] = True        # (int10) PS_GOT: the kernel's "by" (4 stations clear)
                    if c["LN"] != prev[i]["LN"]:
                        # onto the passing line: its strip must have been clear of
                        # everyone from three behind to five ahead (fgtl_clear;
                        # a station less either way for the tick's order)
                        u = unclear(tr, cars, i, c["LN"], 2, 4)
                        if u:
                            pass_unclear.append((now, i, c["LN"], u))
                elif i in ep_open and not ps:
                    e = ep_open.pop(i)
                    j = e["passed"]
                    pi = (c["LAP"] * S + c["ST"]) * 4096 + c["SF"]
                    pj = (cars[j]["LAP"] * S + cars[j]["ST"]) * 4096 + cars[j]["SF"]
                    e.update(end=now, by=pi > pj, lead=round((pi - pj) / 4096, 2))
                    episodes.append(e)
            prev = cars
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
                prog = (c["LAP"] * S + c["ST"]) * 4096 + c["SF"]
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
                        overlap_rr += 1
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
                        touched = any(t0 - 600 <= t <= now and {i, j} == {a, b} for t, i, j in contacts)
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
        passn = m.read_u16(W, passn_at)
        for i in range(1, N):
            if ystart[i] is not None:
                yields[i].append((ystart[i][0], None, ystart[i][1]))
    contact_rr = [(t, i, j) for t, i, j in contacts if j > 0]
    # ---- each pass: contact or off-road within two seconds of it? ----------
    # (re-read from a second pass over nothing: the window check is done from
    # the per-pass record below, kept simple: contact counts are global)
    lapt = {i: [(b - a) / 60.0 for a, b in zip(at, at[1:])] for i, at in crossed.items()}
    pred = {}
    for i, p in params.items():
        pl = LM.predict(tr, p["AISPD"], p["AITOP"], p["ROW"], p["HOME"], laps=3, aispdd=p["AISPDD"])
        pred[i] = [t / 60.0 for t in pl]
    return {"event": event, "driver": driver, "frames": racing,
            "off": off, "off_where": off_where, "contact_rr": len(contact_rr), "contact_rr_at": contact_rr[:40],
            "contact_pl": sum(1 for _t, _i, j in contacts if j == 0),
            "contact_unknown": sum(1 for _t, _i, j in contacts if j < 0),
            "overlap_rr": overlap_rr, "touch_pl": touch_pl,
            "yields": yields, "slow_max": slow_max, "episodes": episodes, "episodes_open": list(ep_open.values()),
            "pass_unclear": pass_unclear,
            "passes": passes, "passn": passn, "laps": lapt, "pred": pred, "params": params,
            "place": None}


# where --knock puts the player beside rival KNOCK_CAR: a station on GRAND
# CIRCUIT's long back straight, and one in its R 200 right-hander
KNOCK_AT = {"straight": 400, "bend": 254}
KNOCK_CAR = 1                  # the slowest rival (the WIDE line): the one a player catches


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


def asm_const(name: str) -> int:
    """An equate of fgt_lines.asm (`NAME = a * b` or `NAME = n`), evaluated."""
    import re
    src = (ROOT / "engine" / "features" / "fgt_race" / "fgt_lines.asm").read_text()
    mt = re.search(rf"^{name}\s*=\s*([0-9 *]+)", src, re.M)
    v = 1
    for part in mt.group(1).split("*"):
        v *= int(part)
    return v


def push_max(event: int, cars=(1, 5), sides=(1, -1), settle: float = 25.0) -> list:
    """The furthest a push can leave a rival off its line, and its rejoin
    from there (audit-1 A1-0). The player parked off the circuit; `settle`
    seconds after the green, each rival of `cars` in turn, once it is on its
    own line with nothing running, is put where fgtl_bump's bound leaves a
    car pushed toward `side` (+1 the right of travel): its offset from the
    centre line one sixteenth of a texel inside FGT_LN_ROOM, so its offset
    from its own line is ROOM plus or less the line's there (up to 40 texels:
    an INSIDE car pushed out, a WIDE car pushed in) — CF_LAT, with the
    contact hold (CF_HIT) at FGT_LN_HIT as a push leaves it. Then every tick
    until it is back on its line: its world position, offset, speed. Returns
    one record per push: `trace` from the first tick placed there."""
    room = asm_const("FGT_LN_ROOM")
    hit = asm_const("FGT_LN_HIT")
    out = []
    with Machine(str(play.ROM)) as m:
        g = _boot(m, event)
        track = g.g8("US_TRACK")
        floor = Floor(track, play.ASSETS)
        path = g.load_path(track)
        tr = LM.Data(play.ASSETS, LM.inc_for(play.ASSETS)).track(track)
        while g.race("US_PHASE") == 0:
            m.advance(1)
        clear, px, py = FS._far_from(path)
        _put(m, g, 0, "PLACE", N)
        _put(m, g, 0, "AITOP", 0)
        _put(m, g, 0, "SPD", 0)
        for nm, v in (("X", px), ("OX", px), ("Y", py), ("OY", py)):
            _put(m, g, 0, nm, v)
        m.advance(int(settle * 60))
        for car in cars:
            for side in sides:
                n = 0
                while n < 3000:
                    r = g.cars()[car]
                    if r["LN"] == r["HOME"] and r["LAT"] == 0 and r["MK"] == 0 and r["PASS"] == 0 \
                            and r["HIT"] == 0:
                        break
                    m.advance(1)
                    n += 1
                r = g.cars()[car]
                d16 = s16(r["D16"])                       # the line's offset here, 1/16 texel
                # (int9) through a Y split the room is from the line's BRANCH
                # (fgtl_bump): the line's offset from it
                d16 -= 4 * tr.br(r["LN"], r["ST"])
                lat = side * (room - 16) - d16 * 16       # D16 * 16 + LAT just inside ROOM
                _put(m, g, car, "LAT", lat)
                _put(m, g, car, "HIT", hit)
                _put(m, g, car, "MK", 0)
                _put(m, g, car, "MFROM", 0)
                trace = []
                k = 0
                while k < 900:
                    m.advance(1)
                    k += 1
                    c = g.cars()[car]
                    trace.append({"t": g.race("US_TICKS"), "x": c["X"] * 16 + (c["FX"] >> 4),
                                  "y": c["Y"] * 16 + (c["FY"] >> 4), "lat": s16(c["LAT"]) / 256,
                                  "spd": c["SPD"], "mk": c["MK"], "hit": c["HIT"], "st": c["ST"],
                                  "surf": floor.surf(c["X"], c["Y"])})
                    if c["LAT"] == 0 and c["MK"] == 0 and c["HIT"] == 0:
                        break
                out.append({"car": car, "side": side, "line": r["HOME"], "d16": d16,
                            "lat0": lat / 256, "station": r["ST"], "trace": trace})
    return out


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
    print(f"event {a.event} driver {a.driver}: {r['frames']} racing frames")
    for i in range(1, N):
        p = r["params"][i]
        print(f"  car {i} line {p['HOME']} AISPD {p['AISPD']} AITOP {p['AITOP']} ACCROW {p['ACCROW']}: "
              f"off the road {r['off'][i]} ticks; laps " + " ".join(f"{t:.2f}" for t in r["laps"][i])
              + "; predicted alone " + " ".join(f"{t:.2f}" for t in r["pred"][i]))
        if r["off_where"][i]:
            print(f"    off at {r['off_where'][i][:5]}")
    print(f"  player laps " + " ".join(f"{t:.2f}" for t in r["laps"][0]))
    print(f"  rival-rival contacts (the kernel's hold) {r['contact_rr']} {r['contact_rr_at'][:10]}; "
          f"player-rival {r['contact_pl']}; unattributed {r['contact_unknown']}; "
          f"frame-end box overlaps rival-rival {r['overlap_rr']}")
    print(f"  yields {r['yields']}; longest slow span (ticks, at) {r['slow_max']}")
    print(f"  passes the kernel began: {r['episodes']} open {r['episodes_open']}")
    print(f"  passes (order changes held 2 s): {len(r['passes'])}; the kernel's count {r['passn']}")
    for p in r["passes"]:
        print(f"    t {p['tick'] / 60:6.1f}: car {p['passer']} by car {p['passed']} at station {p['station']} "
              f"(on line {p['line']}); touched {p['touched']}, off the road {p['offroad']}")
    if a.json:
        a.json.write_text(json.dumps(r, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
