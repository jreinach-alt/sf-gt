#!/usr/bin/env python3
"""field_sweep.py — where does the event's stock car finish, driven by a script?

    python3 tools/fgt/field_sweep.py                 # all twelve events
    python3 tools/fgt/field_sweep.py 0,3 --trace 60  # two events, a line a second
    python3 tools/fgt/field_sweep.py --frozen DIR    # a copy of build/ made earlier
    python3 tools/fgt/field_sweep.py --laps          # ...and every car's lap times
                                                      # (the first is a standing lap)

The check on tools/fgt/field_design.py's fields: each event is raced on the
emulator in the car the event is meant for (field_design.CLASS_CAR, no
parts) by a scripted driver, and the place it finishes in is printed. A
whole race takes about as long as it does to play; `--frozen DIR` reads the
ROM, the assets and the symbol map from DIR (forge_gt.sfc, assets/,
symbol_map.json) so that the tree can be rebuilt while a sweep runs.

THE DRIVER, and what it is not. It aims two waypoints on along the racing
line, holds the speed the line advises for its car over the next eight
waypoints (braking for the ones it can see coming), and — the part that
matters — PULLS OUT TO PASS: a slower car close ahead on its line moves its
aim PASS_OFF texels to one side until it is by, and to the other side if
that put it on the grass — on the side of the ROAD the other car is not on
(so a rival holding the inside of a bend is passed round the outside). The
offset is FIXED (int10): 15 texels, PASS_EDGE 9 inside the edge of the
narrowest road on any circuit (48 wide). Until int10 it was read from the
road's half width two waypoints ahead (min(18, half width - 9)); on int9's
widened SUNSET BAY straights that put the pass 18 texels out on a 68-wide
road, and where the road narrowed back to 48 before a bend the car left
it (PRO TROPHY 1's ceiling run, 6 % of the race off the road). Without passing it queues behind the
slowest rival for the whole race and the sweep measures the driver, not the
field (the first two sweeps of this tool's life did exactly that); passing
on the side nearer the other car, once the rivals held lanes and lines,
put it on the sand on RED MESA every lap (fifth in WORLD GP 1). PASS_OFF matters as
much: at 22 texels the pass is on the grass on SUNSET BAY and the stock car
finishes fifth; at 18 it is second. It is a careful, unimaginative driver:
it never defends, never dives up the inside, and never uses the handbrake.
Its finishing place is a floor for a careful player, not a prediction.

--parked: every rival's OWN pace. In a race the catch-up eases a rival well
ahead of the player, so the leader's laps there are its eased laps, not its
pace (audit-7 A7-6: a leader correction measured that way designed leaders
5 % too quick). Here the player's car is taken off the circuit at the green
and counted home — the catch-up applies only while the player races — and
sits at rest far from the line, so nobody eases and nobody is in anyone's
way: each rival's lap times are those of its car, driver and line alone,
with the rest of its field round it. Prints `laps E i ...` lines for the
rivals (the first a standing lap), the format `--laps` prints, and
the grid-order test reads them.

--solo: the rivals parked away at the green — the driver's own clean laps
(tools/fgt/solo_laps.py measures them with --flying, the same lap in half
the time: tools/fgt/solo_laps.json, field_design.py's measured input).
--flying N --levels A/T/G/B/H: N solo flying laps at those levels, no
standing lap (flying_lap).
--driver: the sweep's own driver or one of the bracket (DRIVERS).
--last N: the career's last place N (SV_LAST: the player starts on that
place's grid slot, 1 = pole; 0, the default, the back of the grid).
--rocket: the throttle pressed ROCKET_AT ticks before the green and held (a
rocket start: design §1.1); the race's `start` line says whether it was given.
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
from field_design import CLASS_CAR  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402

SR = MemoryType.SnesSaveRam
W = MemoryType.SnesWorkRam
PASS_EDGE = 9.0          # texels the pass keeps inside the road's edge...
PASS_OFF = 24.0 - PASS_EDGE   # ...so, fixed, beside the line while passing: on the
                              # narrowest road (half width 24) 9 inside its edge
                              # (int10: fixed, not read from the width ahead — a
                              # wide straight narrowing to a bend took the car off)
CUT_PER, CUT_MAX = 19 / 16, 24   # this driver's cut correction (the old steering AI's, kept
                                 # for the driver: the rivals now follow baked lines)
EV_RESCUE = 1 << 9
EV_WALL = 1 << 5          # forge_gt.inc: the player's car touched a wall this tick
ROCKET_AT = 30           # --rocket: B pressed this many ticks before the green (in the window)
# The bracket (audit-7 / audit-8's drivers, tools of their scratch, folded in
# here so their results reproduce from the tree): name -> (braking share of
# the car's brakes, share of the line's advised corner speed, pulls out to
# pass). "sweep" is this tool's own driver; "late" is audit-7's better driver
# (later braking, 106 % in the corners), "late3" the same at 103 %, "brake"
# all its brakes at 100 %; "noline" (worse) never pulls out to pass and sits
# in the pack (audit-8 A8-1).
DRIVERS = {"sweep": (0.8, 1.00, True), "late": (1.0, 1.06, True), "late3": (1.0, 1.03, True),
           "brake": (1.0, 1.00, True), "noline": (0.8, 1.00, False),
           # variants tried on STREET CUP 3 for a driver quicker than the sweep's
           # there in the class car (none was: docs/audit/forge_gt-lines-impl.md)
           "x90": (0.9, 1.00, True), "x8c2": (0.8, 1.02, True), "x85c1": (0.85, 1.01, True),
           "x70": (0.7, 1.00, True), "x8c98": (0.8, 0.98, True), "x75c1": (0.75, 1.01, True),
           # round 4 remediation: "flat" never brakes and never lifts (the
           # advised speed nine times over is never reached) — the owner's own
           # way round NEON HARBOR ("full speed, like I do"), riding its walls
           "flat": (1.0, 9.00, True),
           # round 4's race remediation-2 (audit-2 N1, the owner's way round NEON
           # HARBOR — "full speed ... riding the walls"): brakes as late does
           # but carries 10 / 15 % over the line's advised corner speed and
           # lets the wall take it. Between late (1.06) and flat: on NEON
           # HARBOR in a GLACIER X4 + INTERCOOLER + RACE CAMS, solo flying
           # laps 62.12 (1.08), 61.73 (1.10), 61.45 (1.12), 61.38 (1.13),
           # 61.27 (1.14), 61.17 (1.15), 62.05 (1.20): late15 the quickest
           # measured, 1.1 % quicker than late's 62.57. In the bracket for
           # the tuning redesign's fields (the NEON HARBOR fields are not
           # redesigned against it yet: the remediation-2 record)
           "late10": (1.0, 1.10, True), "late15": (1.0, 1.15, True),
           # (new tracks, phase 2) "tidy": sweep's braking, 8 % under the
           # line's advised corner speed. Not a bracket driver: the measuring
           # stick for what a part is WORTH on a layout whose walls punish
           # the bracket's lines at higher grip (SEVEN ARCHES: at GRIP 10
           # sweep, late and brake all run wide into the Circus's sand and
           # the wall at waypoint 103, and lap slower than at GRIP 8)
           "tidy": (0.8, 0.92, True),
           # (new tracks, phase 3a) the SUITED reference drivers (SUITED below):
           # "careful" is sweep's braking and corner pace, but it passes only
           # where the floor beside the line is road for the whole move (never
           # by stepping onto water, sand, grass or into a wall) and otherwise
           # sits behind the slower car at its speed; "corridor" is careful on
           # a line that uses a wide course: out, in at the apex, out again;
           # "careful_late" is careful with late's braking and corner pace
           "careful": (0.8, 1.00, True), "corridor": (0.8, 1.00, True), "careful_late": (1.0, 1.06, True),
           # "careful_nocut" aims at the line's own waypoints (no bend correction:
           # MAPLE KNOT's knots, where the correction put the bracket on the grass),
           # "careful92" is careful 8 % under the advised corner speed (tidy's)
           "careful_nocut": (0.8, 1.00, True), "careful92": (0.8, 0.92, True),
           # "careful3": careful at late3's braking and 103 % (the quickest
           # bracket driver that laps every new floor clean but MAPLE KNOT's)
           "careful3": (1.0, 1.03, True), "careful88": (0.8, 0.88, True)}
# driver -> its suited options: "room" (pass only with room; hold behind),
# "wide" (the corridor line's swing, texels: at most the waypoint reach less
# 16, and only where the floor under the moved aim is road)
SUITED = {"careful": {"room": True}, "corridor": {"room": True, "wide": 32}, "careful_late": {"room": True},
          "careful_nocut": {"room": True, "nocut": True}, "careful92": {"room": True}, "careful3": {"room": True}, "careful88": {"room": True}}
# (phase 3a) on the five new floors (layouts 6..10: water, walls close by, cones,
# hedges) every driver of the bracket passes as the careful one does — only with
# room, else it sits behind: the brief's "passes the way a careful human would"
NEW_FLOORS = (6, 7, 8, 9, 10)
PASS_TURN = 24                # (of 256) the most the line turns over the pass's five waypoints
ROOM = {"room": True}
DRIVE_OK = (0, 1, 5, 6, 7, 9, 10)     # road, kerb, start line, paint, dirt, a cone's cell and its neighbours


def wrap(d: float) -> float:
    return ((d + 2048) % 4096) - 2048


_DIRT = {}
_SURF = {}


def surf_at(g, x: float, y: float) -> int:
    """The floor's surface code at texel (x, y) of the layout the race runs
    (the converted world and surface table the ROM includes: play.ASSETS)."""
    t = g.g8("US_TRACK")
    key = (t, str(play.ASSETS))
    if key not in _SURF:
        _SURF[key] = ((play.ASSETS / f"fgt_track{t}_map.bin").read_bytes(),
                      (play.ASSETS / "fgt_surfaces.bin").read_bytes()[t * 256:(t + 1) * 256])
    world, surf = _SURF[key]
    return surf[world[((int(y) % 4096) >> 3) * 512 + ((int(x) % 4096) >> 3)]]


def room_beside(g, path, wp: int, c, side: int, off: float) -> bool:
    """(phase 3a, the suited drivers) is the floor road along the pass line
    — up to `off` texels to `side` of the line (the pass's offset and half a
    car) — over the next five waypoints? The careful driver pulls out only
    then. (A first version looked 10 texels further: wider than the
    narrowest roads, so on GREYWALL DAM and SEVEN ARCHES the driver never
    passed at all and finished behind slower cars.)"""
    n = len(path)
    turn = ((path[(wp + 6) % n][2] - path[(wp + 1) % n][2] + 128) % 256) - 128
    if abs(turn) > PASS_TURN:
        return False                         # (a pass is made on a straight or under braking into a bend, not round it)
    for k in range(1, 6):
        x, y, h = path[(wp + k) % n][:3]
        th = h * 2 * math.pi / 256
        for d in (off * 0.5, off):
            if surf_at(g, x + math.cos(th) * d * side, y + math.sin(th) * d * side) not in DRIVE_OK:
                return False
    return True


def dirt_at(g, path) -> list:
    """(int9) per waypoint: is it on dirt (the art bible's surface 7), read
    from the floor the ROM includes (play.ASSETS: the frozen copy's, if any).
    A driver's advised speed there is the line's dirt speed times the car's
    dirt pace scale (CF_AISPDD), as a rival's is (fgt_lines.asm fgtl_pace)."""
    key = (id(path), str(play.ASSETS))
    if key not in _DIRT:
        t = g.g8("US_TRACK")
        world = (play.ASSETS / f"fgt_track{t}_map.bin").read_bytes()
        surf = (play.ASSETS / "fgt_surfaces.bin").read_bytes()[t * 256:(t + 1) * 256]
        _DIRT[key] = [surf[world[((r[1] % 4096) >> 3) * 512 + ((r[0] % 4096) >> 3)]] == 7 for r in path]
    return _DIRT[key]


def blunder_spots(g, path, kind: str) -> dict:
    """(phase 3a) waypoint -> side (+1 right of travel, -1 left) where water
    ("dunk") or a wall ("bank") lies 16..80 texels beside the line across
    drivable floor only — the place a careless driver goes in."""
    out = {}
    for i, rec in enumerate(path):
        x, y, h = rec[:3]
        th = h * 2 * math.pi / 256
        for side in (1, -1):
            for d in range(16, 80 if kind == "dunk" else 200, 4):     # (ICE MIRROR's snowbanks stand far out)
                code = surf_at(g, x + math.cos(th) * d * side, y + math.sin(th) * d * side)
                if code == (8 if kind == "dunk" else 4):
                    out.setdefault(i, side)
                    break
                if code not in DRIVE_OK and not (kind == "bank" and code in (2, 3, 7)):
                    break
    return out


def pad_for(g, cars, path, state) -> tuple:
    """This tick's pad for the player's car, and the car it is blocked by.
    state["driver"] picks a bracket driver (DRIVERS; "sweep" if absent);
    state["noline"] is the old spelling of the "noline" driver; state["branch"]
    (int9) -1 / +1 takes that branch through a Y split (else the one the car
    is on: play.aim)."""
    brake_k, corner_k, passes = DRIVERS[state.get("driver") or ("noline" if state.get("noline") else "sweep")]
    c = cars[0]
    n = len(path)
    wp = c["WP"]
    # (int9) through a Y split: the branch the car is on (play.aim)
    tx, ty = play.aim(path, wp + 2, c, side=state.get("branch"))
    # ---- aiming two waypoints ahead cuts a bend: move the aim out by what
    # it cuts (1.18 texels per 256th of turn across the target, counted to 24:
    # the old steering AI's correction, before the rivals followed baked
    # lines; the driver keeps it). Without it this driver ran
    # inside every bend, and a pass on the inside put it on the grass at speed
    # (fourth in STREET CUP 2, 6 % of the race off the road).
    th = path[(wp + 2) % n][2] * 2 * math.pi / 256
    turn = ((path[(wp + 3) % n][2] - path[(wp + 1) % n][2] + 128) % 256) - 128
    opts = SUITED.get(state.get("driver"), {})
    if not opts and g.g8("US_TRACK") in NEW_FLOORS:
        opts = ROOM                          # (phase 3a) on a new floor every driver passes only with room
    cut = 0.0 if opts.get("nocut") else max(-CUT_MAX, min(CUT_MAX, turn)) * CUT_PER
    tx -= math.cos(th) * cut
    ty -= math.sin(th) * cut
    if opts.get("wide"):
        # (phase 3a) the corridor: out before a bend, in at its apex, out after
        tn = lambda a, b: ((path[(wp + b) % n][2] - path[(wp + a) % n][2] + 128) % 256) - 128   # noqa: E731
        near, far = tn(1, 4), tn(4, 8)
        wide = min(opts["wide"], max(0, g.race("US_WPREACH") - 16))
        lat = wide * (max(-1.0, min(1.0, near / 16.0)) - max(-1.0, min(1.0, far / 16.0)))
        lat = max(-wide, min(wide, lat))
        mx, my = tx + math.cos(th) * lat, ty + math.sin(th) * lat
        if lat and surf_at(g, mx + math.cos(th) * 12 * (1 if lat > 0 else -1),
                           my + math.sin(th) * 12 * (1 if lat > 0 else -1)) in DRIVE_OK:
            tx, ty = mx, my
    # ---- overtaking: a slower car close ahead on our line -> a line beside it
    h = c["H"] / 65536.0 * 2 * math.pi
    fx, fy = math.sin(h), -math.cos(h)
    rx, ry = math.cos(h), math.sin(h)
    # the line's own right-of-travel at the next waypoint: where a car is
    # across the ROAD (not relative to us)
    lh = path[(wp + 1) % n][2] * 2 * math.pi / 256
    lrx, lry = math.cos(lh), math.sin(lh)
    lx, ly = play.aim(path, wp + 1, c, side=state.get("branch"))
    blocked = None
    for r in cars[1:]:
        ex, ey = wrap(r["X"] - c["X"]), wrap(r["Y"] - c["Y"])
        fwd, lat = ex * fx + ey * fy, ex * rx + ey * ry
        if -14 < fwd < 90 and abs(lat) < 30 and r["SPD"] < c["SPD"] + 40:
            if blocked is None or fwd < blocked[0]:
                road = wrap(r["X"] - lx) * lrx + wrap(r["Y"] - ly) * lry
                blocked = (fwd, lat, road)
                behind = r["SPD"]
    if blocked and not passes:
        blocked = None                       # the pack driver: never pulls out
    sit = None
    if blocked and opts.get("room") and not state["side"]:
        # (phase 3a) the careful driver: out only where the floor beside the
        # line is road for the whole move; else it sits behind at that speed
        want = -1 if blocked[2] > 0 else 1
        if room_beside(g, path, wp, c, want, PASS_OFF + 6):
            state["side"] = want
        elif room_beside(g, path, wp, c, -want, PASS_OFF + 6):
            state["side"] = -want
        elif blocked[0] > 8:
            sit, blocked = behind, None
        else:
            blocked = None                   # (alongside or behind: not a car to sit behind)
    if blocked:
        if not state["side"]:
            # pass on the side of the road the other car is NOT on: a rival
            # holding the inside of a bend is passed round the outside
            state["side"] = -1 if blocked[2] > 0 else 1
        state["hold"] = 20
    elif state["hold"]:
        state["hold"] -= 1
        if not state["hold"]:
            state["side"] = 0
    if state["side"] and opts.get("room") and not room_beside(g, path, wp, c, state["side"], PASS_OFF):
        state["side"], state["hold"] = 0, 0  # (the careful driver: the room ran out — back on the line)
    if state["side"] and 2 <= c["SURF"] <= 4 and not state["flip"]:
        state["side"], state["flip"] = -state["side"], 40     # on the grass: the other side
    if state["flip"]:
        state["flip"] -= 1
    if state["side"]:
        ax, ay = play.aim(path, wp + 1, c, side=state.get("branch"))
        bx, by = play.aim(path, wp + 3, c, side=state.get("branch"))
        ux, uy = wrap(bx - ax), wrap(by - ay)
        ul = math.hypot(ux, uy) or 1.0
        tx += -uy / ul * PASS_OFF * state["side"]     # fixed: stays on any road (int10)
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
    dirt = dirt_at(g, path)
    for k in range(1, 9):
        scale = c.get("AISPDD", c["AISPD"]) if dirt[(wp + k) % n] else c["AISPD"]
        adv = path[(wp + k) % n][3] * 8 * scale / 128.0 * corner_k
        dist = 48.0 * max(k - 1, 0) + 10
        target = min(target, math.sqrt(adv * adv + 2.0 * brake * brake_k * dist * 256.0))
    if sit is not None:
        target = min(target, max(sit - 8, 96))   # (never to rest behind a car: it would wait for us)
    if c["SPD"] > target + 24:
        pad["y"] = True
    elif c["SPD"] < target:
        pad["b"] = True
    return pad, blocked


def park_rivals(m, g):
    """Every rival half a world away, at rest, its pace zeroed: it follows a
    baked line (fgt_lines.asm), so its POINT is moved (CF_QX, the way to the
    next station zeroed) and it never reaches a station that would work the
    point out again, and is never on the throttle (no rescue)."""
    import struct
    base = g.sym("US_CARS", "race")["start"]
    n = play.N_CARS
    f = {name: i * n * 2 for i, name in enumerate(play.FIELDS)}
    for c in range(1, n):
        qx = (m.read_u16(W, base + f["QX"] + 2 * c) + 2048 * 16) & 0xFFFF
        x = (m.read_u16(W, base + f["X"] + 2 * c) + 2048) & 4095
        for name, v in (("X", x), ("OX", x), ("QX", qx), ("QDX", 0), ("QDY", 0), ("LAT", 0),
                        ("MK", 0), ("HIT", 0), ("PASS", 0), ("FOL", 0), ("SPD", 0), ("SPF", 0),
                        ("AISPD", 0), ("TGT", 0), ("TGTE", 0)):
            m.write_bytes(W, base + f[name] + 2 * c, struct.pack("<H", v))


def countdown_pad(g, rocket: bool) -> dict:
    """The pad on a grid tick: with `rocket`, B from ROCKET_AT ticks before
    the green on (one press in the window, held through it: a rocket start)."""
    return {"b": True} if rocket and g.race("US_TIMER") - 1 <= ROCKET_AT else {}


def level_rows(levels, model: int, slot: int = 0, final: int = 0, profile: int = 0) -> dict:
    """The rows car `model` with five levels and this gearing (its gearbox
    slot and final drive) drives by, as fgtr_stats (fgt_race.asm) resolves
    them for the player's car: VMAX, ACCROW (car 0's offset in US_ACCROW),
    GRIPROW, AISPD, AISPDD (int9), BRAKE, STEERROW — and "_ROW", the 32 words of its
    acceleration row (US_ACCROW), "_PGEAR" / "_PDIV" its gearbox's tables
    (gen_game_data.accel_row and gear_combo: the driving model reads nothing
    else of a car). `profile` (new tracks): the layout's road physics
    (gen_game_data.PROFILES) — its grip table and pace row, the pull's and
    the brakes' eighths, as the arm resolves them on such a layout."""
    import struct
    import gen_game_data as CAT
    stats = (play.ASSETS / "fgt_stats.bin").read_bytes()
    inc_path = play.ASSETS.parent / "fgt" / "fgt_game.inc"
    if not inc_path.exists():
        inc_path = ROOT / "build" / "fgt" / "fgt_game.inc"
    off = {}
    for ln in inc_path.read_text().splitlines():
        if ln.startswith("FGT_OFF_") and "=" in ln:
            k, v = ln.split("=")
            off[k.strip()[8:]] = int(v)
    acc, top, grip, brk, hnd = (max(0, min(15, v)) for v in levels)
    u16 = lambda at: struct.unpack_from("<H", stats, at)[0]  # noqa: E731
    row, vmax = CAT.accel_row(model, acc, top, slot, final, profile)
    cb = CAT.gear_combo(model, slot, final, top)
    key = CAT.profile_key(profile)
    b8 = CAT.profile_words(profile)["BRAKE"]
    return {"VMAX": vmax, "ACCROW": 0,
            "GRIPROW": off["GRIP" + key] + grip * 64,
            "AISPD": min(255, u16(off["AISPD" + key] + 2 * grip) >> 1),
            "BRAKE": ((u16(off["BRAKE"] + 2 * brk) >> 8) * b8) >> 3, "STEERROW": off["STEER"] + hnd * 64,
            "_ROW": row, "_PGEAR": cb.gears, "_PDIV": cb.div,
            "AISPDD": min(255, u16(off["AISPDD"] + 2 * grip) >> 1)}


def track_profile(g) -> int:
    """The physics profile of the layout the race is on (new tracks)."""
    import gen_game_data as CAT
    return CAT.track_profile(g.g8("US_TRACK"))


def put_levels(m, g, rows: dict) -> None:
    """Write level_rows' rows into the player's car (car 0) — its fields, its
    acceleration row and its gearbox's tables."""
    import struct
    base = g.sym("US_CARS", "race")["start"]
    for name, v in rows.items():
        if not name.startswith("_"):
            m.write_bytes(W, base + play.FIELDS.index(name) * play.N_CARS * 2, struct.pack("<H", v))
    m.write_bytes(W, g.sym("US_ACCROW", "race")["start"], struct.pack("<32H", *rows["_ROW"]))
    m.write_bytes(W, g.sym("US_PGEAR", "race")["start"], bytes(rows["_PGEAR"]))
    m.write_bytes(W, g.sym("US_PDIV", "race")["start"], struct.pack("<5H", *rows["_PDIV"]))


def parse_levels(text: str, event: int):
    """--levels A/T/G/B/H[@MODEL.SLOT[.FINAL]] -> (levels, model, slot,
    final); no model: the event's class car (a key of levels alone is a lap
    from before int9's gearing)."""
    import builds as B
    lv, model, slot, final = B.parse_key(text)
    return lv, (CLASS_CAR[event] if model is None else model), slot, final


def race(event: int, trace: int, laps: bool = False, driver: str = "sweep", solo: bool = False,
         model: int | None = None, parts: int = 0, hard: bool = False, last: int = 0,
         rocket: bool = False, levels=None, stop_laps: int = 0, mistake: int = 0,
         mistake_at: float = 0.5, blunder: str = "") -> str:
    """One race of `event` in its stock class car (or `model` with the
    `parts` mask) with `driver`; `solo`: the rivals parked away at the green
    (the driver's own clean laps; the race ends at its flag); `hard`: the
    career on HARD (design §1.2 "Difficulty"); `last`: the career's last
    place (the grid slot: 1 = pole; 0 the back); `rocket`: a rocket start;
    `levels`: five stat levels whose rows are written into the player's car
    record at the green (a lap is a function of the levels alone: tuning
    phase 1's method, tools/fgt/tuning_laps.py); `stop_laps`: with `solo`,
    stop once the player has run that many laps (the first a standing one).
    Not solo, the race's rival-on-rival passes are counted (`passes`).
    `mistake` (the rubber-band pass): one scripted mistake on the first
    racing lap — at `mistake_at` of the lap's waypoints the driver brakes the
    car to rest (steering on as before), sits there `mistake` ticks, then
    races on: a spin, as far as the clock and the field are concerned (the
    rivals behind go by). Printed as a `mistake` line.
    `blunder` (new tracks, phase 3a: the mistakes table) "dunk:N" — on each
    of the first N racing laps, at `mistake_at` of its waypoints, the driver
    steers off the line toward the nearest water beside it until the car is
    in (the fish-out) and then races on; "bank:N" the same toward the
    nearest wall (a snowbank on ICE MIRROR) until it touches it."""
    car = CLASS_CAR[event] if model is None else model
    with Machine(str(play.ROM)) as m:
        size = m.get_memory_size(SR)
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(size)))   # an unformatted battery
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=car, parts=parts, prog=11)
        g.set_options(hard=hard, last=last)
        g.enter_event(event)
        grid_place = g.race("US_PLACE")
        path = g.load_path(g.g8("US_TRACK"))
        state = {"side": 0, "hold": 0, "flip": 0, "driver": driver}
        frames = off = rescues = 0
        spin = {"phase": "armed" if mistake else "none", "t0": None, "t1": None, "left": mistake}
        seg = [None, None]                       # race ticks at mistake_at and a quarter lap on (lap 1)
        spots = blunder_spots(g, path, blunder.split(":")[0]) if blunder else {}
        bl = {"n": int(blunder.split(":")[1]) if blunder else 0, "lap": 0, "on": None, "log": []}
        cars = g.cars()
        crossed = [[] for _ in cars]             # per car: the tick each lap began
        seen_lap = [c["LAP"] for c in cars]
        finish = [None for _ in cars]            # per car: the tick it took its flag
        orders = []                              # the rivals' order on the road, 4 a second
        nlaps = None
        while frames < 40000 and g.scene() == 2:
            cars = g.cars()
            pad = {}
            phase = g.race("US_PHASE")
            if phase in (1, 2):
                # lap crossings, stamped in race ticks (1/60 s on either
                # console), on through the finish hold: the rivals behind the
                # player, and the player's own last lap, cross after it ends
                now = g.race("US_TICKS")
                if nlaps is None:
                    nlaps = g.g8("US_LAPS")
                for i, r in enumerate(cars):
                    if r["LAP"] != seen_lap[i]:
                        seen_lap[i] = r["LAP"]
                        crossed[i].append(now)
                        if r["LAP"] > nlaps and finish[i] is None:
                            finish[i] = now
            if solo and phase == 1 and not frames:
                park_rivals(m, g)
            if levels is not None and phase == 1 and not frames:
                put_levels(m, g, level_rows(*levels, profile=track_profile(g)))
            if solo and phase == 2:
                break
            if solo and stop_laps and len(crossed[0]) > stop_laps:
                break
            if not solo and phase == 1 and frames % 15 == 0 and "ST" in cars[0]:
                # the rivals' order along the lap (station and its fraction),
                # four times a second: a pass is a change of that order held
                # two seconds (tests/fgt_lines_cases.py swap's rule)
                orders.append(tuple(sorted(range(1, len(cars)), key=lambda i: -(
                    cars[i]["LAP"] * (1 << 24) + cars[i]["ST"] * 4096 + cars[i]["SF"]))))
            if phase == 0:
                pad = countdown_pad(g, rocket)
            if phase == 1:
                pad, blocked = pad_for(g, cars, path, state)
                c = cars[0]
                for k, at in enumerate((mistake_at, mistake_at + 0.25)):
                    if seg[k] is None and c["LAP"] == 1 and c["WP"] >= int(at * len(path)):
                        seg[k] = g.race("US_TICKS")
                if spin["phase"] == "armed" and c["LAP"] == 1 and c["WP"] >= int(mistake_at * len(path)):
                    spin["phase"], spin["t0"] = "brake", g.race("US_TICKS")
                if spin["phase"] == "brake":
                    pad.pop("b", None)
                    pad["y"] = True
                    if c["SPD"] < 16:
                        spin["phase"] = "sit"
                if spin["phase"] == "sit":
                    pad = {}
                    spin["left"] -= 1
                    if spin["left"] <= 0:
                        spin["phase"], spin["t1"] = "done", g.race("US_TICKS")
                if bl["n"] and bl["on"] is None and bl["lap"] < bl["n"] and c["LAP"] == bl["lap"] + 1 \
                        and c["WP"] >= int(mistake_at * len(path)):
                    w = next((k for k in range(c["WP"], c["WP"] + len(path)) if k % len(path) in spots), None)
                    bl["on"] = (w % len(path), spots[w % len(path)], g.race("US_TICKS"))
                if bl["on"] is not None:
                    w, side, t0 = bl["on"]
                    x, y, h = path[w][:3]
                    th = h * 2 * math.pi / 256
                    tx2, ty2 = x + math.cos(th) * 70 * side, y + math.sin(th) * 70 * side
                    want = math.degrees(math.atan2(wrap(tx2 - c["X"]), -wrap(ty2 - c["Y"]))) % 360.0
                    err = ((want - c["H"] / 65536.0 * 360.0 + 180.0) % 360.0) - 180.0
                    pad = {"b": True, ("right" if err > 0 else "left"): True}
                    kind = blunder.split(":")[0]
                    hit = g.race("US_FISH") if kind == "dunk" else (g.race("US_EV") & EV_WALL)
                    if hit or g.race("US_TICKS") - t0 > 600:
                        bl["log"].append((bl["lap"] + 1, w, side, g.race("US_TICKS") - t0, bool(hit)))
                        bl["on"], bl["lap"] = None, bl["lap"] + 1
                off += 2 <= c["SURF"] <= 4
                rescues += bool(g.race("US_EV") & EV_RESCUE)
                frames += 1
                if trace and frames % trace == 0:
                    print(f"  t {frames / 60:6.1f} lap {c['LAP']} wp {c['WP']:3d} spd {c['SPD']:4d} "
                          f"place {g.race('US_PLACE')} side {state['side']:2d} "
                          f"blocked {None if not blocked else (round(blocked[0]), round(blocked[1]))} | "
                          + " ".join(f"{r['LAP']}/{r['WP']:3d}:{r['SPD']:4d}" for r in cars[1:]), flush=True)
            m.advance(1, pad1=pad)
        place = g.g8("US_RES_PLACE") if not solo else 0
        out = (f"event {event:2d} car {car} driver {driver}: place {place} in {frames / 60:6.1f} s, "
               f"off the road {100 * off / max(frames, 1):.0f} % of it, rescues {rescues}")
        if not solo:
            # lap 1 from `mistake_at` to a quarter lap on, in race ticks (with
            # or without a mistake: the mistake's cost is the difference)
            out += f"\n  segment {event} {seg[0]} {seg[1]}"
        if blunder:
            out += f"\n  blunder {event} {blunder} at {mistake_at:.2f}: (lap, waypoint, side, ticks to it, made) {bl['log']}"
        if mistake:
            out += (f"\n  mistake {event} ticks {mistake} at {mistake_at:.2f} of lap 1: race ticks "
                    f"{spin['t0']} to {spin['t1']} ({spin['phase']})")
        if last or rocket:
            out += (f"\n  start {event} grid place {grid_place} (last {last}) rocket {int(rocket)}: "
                    f"US_RKT {g.race('US_RKT')}")
        if not solo:
            # rival-on-rival passes: each pair whose order differs between two
            # successive orders each held two seconds (8 reads); and the
            # kernel's own count (US_PASSN, which counts passes on the
            # player's car too)
            held, rr = None, 0
            for k in range(7, len(orders)):
                o = orders[k]
                if all(orders[k - d] == o for d in range(8)):
                    if held is not None and o != held:
                        pos = {c: j for j, c in enumerate(held)}
                        rr += sum(1 for a in range(len(o)) for b in range(a + 1, len(o))
                                  if pos[o[a]] > pos[o[b]])
                    held = o
            out += f"\n  passes {event} rr {rr} passn {g.race('US_PASSN')}"
        if laps:
            # every lap each car completed, in seconds: the FIRST is the
            # standing lap (from the crossing a few ticks after the green, at
            # a crawl); the rest are flying laps — field_design.py
            # --calibrate drops the first
            for i, at in enumerate(crossed):
                times = [(b - a) / 60.0 for a, b in zip(at, at[1:])]
                out += f"\n  laps {event} {i} " + " ".join(f"{t:.2f}" for t in times)
            # (int22) ...and the race tick of every crossing (each car's
            # order at the line, lap by lap: a designed pass made or not)
            for i, at in enumerate(crossed):
                out += f"\n  cross {event} {i} " + " ".join(str(t) for t in at)
            # ...and how far ahead of the stock car each car crossed the line
            # the stock car took its flag on (s; + = ahead, the same lap)
            me = crossed[0]
            if solo:
                return out
            # ...and each rival's flag against the stock car's (s; + = ahead;
            # "-" = not home before the scene left)
            out += f"\n  flag {event} " + " ".join(
                "-" if finish[i] is None or finish[0] is None else f"{(finish[0] - finish[i]) / 60.0:+.2f}"
                for i in range(1, len(cars)))
            out += f"\n  ahead {event} " + " ".join(
                f"{(me[-1] - at[len(me) - 1]) / 60.0:+.2f}" if len(at) >= len(me) else "-"
                for at in crossed[1:])
        return out


def flying_lap(event: int, levels, driver: str = "sweep", laps: int = 1) -> dict:
    """A solo flying lap on `event`'s circuit at five stat levels, without a
    standing lap (phase 2: the same lap as `race(..., solo, levels,
    stop_laps=2)`'s flying lap in about half the time — solo_laps.py). At
    the green the rivals are parked away, the levels' rows written into the
    player's car, and the car put on the racing line ten waypoints before
    the circuit's slowest one (the least advised speed) at its top speed,
    facing along the line; the driver brakes for that bend as it would
    have, so from the bend on the car is in its own lap's state. The lap is
    timed in race ticks from the car reaching the waypoint three past the
    bend to its reaching it again (`laps` times). Returns {"laps": [s],
    "off": share of ticks off the road}."""
    import struct
    with Machine(str(play.ROM)) as m:
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
        g.enter_event(event)
        path = g.load_path(g.g8("US_TRACK"))
        n = len(path)
        while g.race("US_PHASE") == 0:
            m.advance(1)
        park_rivals(m, g)
        base = g.sym("US_CARS", "race")["start"]
        ticks_at = g.sym("US_TICKS", "race")["start"]

        def put(name, v):
            m.write_bytes(W, base + play.FIELDS.index(name) * play.N_CARS * 2, struct.pack("<H", v & 0xFFFF))
        put_levels(m, g, level_rows(*levels, profile=track_profile(g)))
        wc = min(range(n), key=lambda i: (path[i][3], i))
        w0, ws = (wc - 10) % n, (wc + 3) % n
        x, y, hd = path[w0][0], path[w0][1], path[w0][2]
        for name, v in (("X", x), ("Y", y), ("OX", x), ("OY", y), ("FX", 128), ("FY", 128),
                        ("H", hd << 8), ("VD", hd << 8), ("SPD", g.cars()[0]["VMAX"]), ("SPF", 0),
                        ("WP", (w0 - 1) % n), ("STUCK", 0), ("LOST", 0)):
            put(name, v)
        state = {"side": 0, "hold": 0, "flip": 0, "driver": driver}
        marks, prev, off, ticks = [], None, 0, 0
        walls = rescues = fish = 0
        fish_was = 0
        for _ in range(40000):
            cars = g.cars()
            c = cars[0]
            if c["WP"] == ws and prev != ws:
                marks.append(m.read_u16(W, ticks_at))
                if len(marks) > laps:
                    break
            prev = c["WP"]
            if marks:
                off += 2 <= c["SURF"] <= 4
                ticks += 1
                # (phase 3a) what a clean lap means on the new floors: no wall,
                # no rescue, no fish-out
                ev = g.race("US_EV")
                walls += bool(ev & EV_WALL)
                rescues += bool(ev & EV_RESCUE)
                fw = g.race("US_FISH")
                fish += bool(fw and not fish_was)
                fish_was = fw
            pad, _b = pad_for(g, cars, path, state)
            m.advance(1, pad1=pad)
        return {"laps": [(b - a) / 60.0 for a, b in zip(marks, marks[1:])],
                "off": off / max(ticks, 1), "from": ws, "walls": walls, "rescues": rescues, "fish": fish}


def _far_from(path) -> tuple:
    """The point of the world (a 4096-texel torus, on a 64-texel grid)
    furthest from every waypoint of the line."""
    best = (-1.0, 0, 0)
    pts = path[::2]
    for gx in range(0, 4096, 64):
        for gy in range(0, 4096, 64):
            d = min(math.hypot(wrap(gx - p[0]), wrap(gy - p[1])) for p in pts)
            if d > best[0]:
                best = (d, gx, gy)
    return best


def parked(event: int, laps: int = 2, chunk: int = 4) -> dict:
    """Every rival's laps, the player parked off the circuit and counted home
    from the green (see --parked). Returns {"laps": {car: [s, ...]} for cars
    1..5 (the first a standing lap), "player": (x, y, speed) at the end,
    "parked_at": (x, y), "clear": texels from the line}. Lap crossings are
    read every `chunk` frames (to 1/15 s at the default)."""
    import struct
    with Machine(str(play.ROM)) as m:
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
        g.enter_event(event)
        path = g.load_path(g.g8("US_TRACK"))
        clear, px, py = _far_from(path)
        base = g.sym("US_CARS", "race")["start"]
        n = play.N_CARS
        field = {f: i for i, f in enumerate(play.FIELDS)}

        def put(name, value):                      # the player's car (car 0)
            m.write_bytes(W, base + field[name] * n * 2, struct.pack("<H", value & 0xFFFF))

        while g.race("US_PHASE") == 0:
            m.advance(1)
        put("PLACE", n)                            # home: the catch-up is off
        put("AITOP", 0)                            # ...and it drives itself nowhere
        put("SPD", 0)
        for name, v in (("X", px), ("OX", px), ("Y", py), ("OY", py)):
            put(name, v)
        lap_at = base + field["LAP"] * n * 2
        tgt_at = base + field["TGT"] * n * 2
        tgte_at = base + field["TGTE"] * n * 2
        ticks_at = g.sym("US_TICKS", "race")["start"]
        eased = 0                                  # rival-reads whose pace the catch-up cut
        seen = struct.unpack(f"<{n}H", m.read_bytes(W, lap_at, 2 * n))
        crossed = {i: [] for i in range(1, n)}
        for _ in range(40000 // chunk):
            m.advance(chunk)
            now = m.read_u16(W, ticks_at)
            lap = struct.unpack(f"<{n}H", m.read_bytes(W, lap_at, 2 * n))
            tgt = struct.unpack(f"<{n}H", m.read_bytes(W, tgt_at, 2 * n))
            tgte = struct.unpack(f"<{n}H", m.read_bytes(W, tgte_at, 2 * n))
            eased += sum(tgte[i] != tgt[i] for i in range(1, n))
            for i in range(1, n):
                if lap[i] != seen[i]:
                    crossed[i].append(now)
            seen = lap
            if all(len(v) > laps for v in crossed.values()):
                break
        c0 = g.cars()[0]
        return {"laps": {i: [(b - a) / 60.0 for a, b in zip(at, at[1:])] for i, at in crossed.items()},
                "player": (c0["X"], c0["Y"], c0["SPD"]), "parked_at": (px, py), "clear": clear,
                "eased": eased}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("events", nargs="?", default=",".join(str(e) for e in range(12)))
    ap.add_argument("--frozen", type=Path, help="read the ROM, assets and symbol map from this copy")
    ap.add_argument("--trace", type=int, default=0, help="print the pack every N race ticks")
    ap.add_argument("--laps", action="store_true",
                    help="print every car's lap times (the first a standing lap)")
    ap.add_argument("--parked", type=int, default=0, metavar="LAPS",
                    help="no race: every rival's own pace over LAPS laps, the player parked off "
                         "the circuit and counted home (no catch-up)")
    ap.add_argument("--solo", action="store_true",
                    help="the rivals parked away at the green: the driver's own clean laps (with --laps)")
    ap.add_argument("--driver", default="sweep", choices=sorted(DRIVERS),
                    help="the player's driver: the sweep's own, or a bracket driver (DRIVERS)")
    ap.add_argument("--car", type=int, default=None, help="this model instead of the event's class car")
    ap.add_argument("--parts", default="", help="parts fitted, by catalogue index: 9,10 (gen_game_data PARTS)")
    ap.add_argument("--hard", action="store_true", help="the career on HARD")
    ap.add_argument("--last", type=int, default=0,
                    help="the career's last place (SV_LAST): the grid slot, 1 = pole (0: the back)")
    ap.add_argument("--rocket", action="store_true",
                    help=f"a rocket start: B pressed {ROCKET_AT} ticks before the green and held")
    ap.add_argument("--mistake", type=int, default=0, metavar="TICKS",
                    help="one scripted mistake on the first racing lap: braked to rest, then "
                         "TICKS ticks sitting there (a spin), then racing on")
    ap.add_argument("--mistake-at", type=float, default=0.5,
                    help="with --mistake: where on lap 1, as a share of its waypoints")
    ap.add_argument("--blunder", default="",
                    help="dunk:N / bank:N — on each of the first N racing laps, at --mistake-at, "
                         "steer into the water beside the line (or into a wall), then race on")
    ap.add_argument("--levels", default="",
                    help="A/T/G/B/H[@MODEL.SLOT[.FINAL]]: these five levels' rows, for that "
                         "car's engine and gearbox (default: the event's class car, its own box), "
                         "written into the player's car at the green")
    ap.add_argument("--flying", type=int, default=0, metavar="LAPS",
                    help="with --levels: that many solo flying laps without a standing one (flying_lap)")
    ap.add_argument("--stop-laps", type=int, default=0,
                    help="with --solo: stop once the player has run this many laps (the first standing)")
    a = ap.parse_args()
    mask = sum(1 << int(p) for p in a.parts.split(",") if p != "")
    if a.frozen:
        play.ROM = a.frozen / "forge_gt.sfc"
        play.ASSETS = a.frozen / "assets"
        play.load_map = lambda: json.loads((a.frozen / "symbol_map.json").read_text())
    for e in (int(x) for x in a.events.split(",")):
        if a.flying:
            r = flying_lap(e, parse_levels(a.levels, e), a.driver, a.flying)
            print(f"event {e:2d} flying levels {a.levels} driver {a.driver}: "
                  + " ".join(f"{t:.2f}" for t in r["laps"]) + f" off {100 * r['off']:.0f} %"
                  + f" walls {r['walls']} rescues {r['rescues']} fish {r['fish']}", flush=True)
            continue
        if a.parked:
            r = parked(e, a.parked)
            print(f"event {e:2d} parked at {r['parked_at']} ({r['clear']:.0f} texels from the line), "
                  f"the player's car at the end {r['player']}, eased {r['eased']}", flush=True)
            for i, t in r["laps"].items():
                print(f"  laps {e} {i} " + " ".join(f"{x:.2f}" for x in t), flush=True)
            continue
        lv = parse_levels(a.levels, e) if a.levels else None
        print(race(e, a.trace, a.laps, a.driver, a.solo, a.car, mask, a.hard, a.last, a.rocket,
                   lv, a.stop_laps, a.mistake, a.mistake_at, a.blunder)
              + (f"\n  setup {e} car {a.car} parts {a.parts or '-'} hard {int(a.hard)}"
                 + (f" levels {a.levels}" if lv else "")
                 if (a.car is not None or mask or a.hard or lv) else ""), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
