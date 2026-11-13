"""forge_gt (SUPERFORGE GT) — parts change how the car drives.

runtime: ~2 min.

This is the game's promise ("tune cars with the money you earn, and the
components affect how the car handles"), so it is tested twice over:

  TICK FOR TICK. A Python mirror of the driving model (tests/fgt_model.py) is stepped
  beside the ROM: from the car's state before a tick and the pad the ROM
  latched, the mirror predicts the speed, the heading and the direction of
  travel after it, using the stat-table rows that the car's catalogue levels
  PLUS ITS FITTED PARTS select. The ROM must agree on every tick of a launch,
  a sweep through a corner, a slide and a stop. The levels come from the
  catalogue source (`tools/fgt/gen_game_data.py` CARS / PARTS), not from the
  ROM, so a part that selected the wrong row, a clamp that bit, or a stat the
  kernel ignored cannot pass.

  IN OUTCOMES A PLAYER SEES. The same launch is quicker with engine parts,
  the top speed read off the HUD's digit sprites is higher with gearing, the
  stop is shorter with brakes, the corner is tighter with tyres, the nose
  turns faster with suspension, and a tuned car covers the same stretch of
  the circuit in less time.

The rivals are moved to the far side of the world at the start of each run
(a test aid: a bump would average two cars' speeds and the comparison would
be about traffic).
"""
import math
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import G, Session, W  # noqa: E402

sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
import gen_game_data as CAT  # noqa: E402
from fgt_model import Rows, levels, mirror  # noqa: E402

JOY_B, JOY_Y, JOY_LEFT, JOY_RIGHT = 1 << 15, 1 << 14, 1 << 9, 1 << 8
SURF_GRASS, SURF_SAND = 2, 3
EV_WALL, EV_CONTACT = 1 << 5, 1 << 6
ENGINE = [0, 1, 2, 3, 4]            # ECU, port, cams, turbo, big turbo
GEARING = [5, 6, 7, 8]              # exhausts and gearboxes
TYRES = [9, 10, 11]
SUSPENSION = [12, 13]
BRAKES = [14, 15]
WEIGHT = [16, 17, 18]
EVERYTHING = list(range(20))


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def mask(parts) -> int:
    return sum(1 << p for p in parts)


def on_the_grid(s: Session, model: int, parts, event=2):
    """A car with these parts on the grid, rivals out of the way, lights out.
    Event 2 is the oval: the longest straight in the game."""
    s.g.boot_to_home()
    s.g.poke_career(credits=0, model=model, parts=mask(parts), prog=11)
    s.g.enter_event(event)
    while s.g.race("US_PHASE") == 0:
        s.m.advance(1)
    D.rivals_away(s)                         # half a world away, and parked


def drive(s: Session, script, T: Rows | None = None):
    """Run [(frames, pad), ...]. Returns the per-tick trace of the player's
    car; with T, every tick is compared with the mirror as it happens."""
    trace, checked = [], 0
    joy_at = s.at("ES_INP_CUR")
    after = s.g.cars()[0]
    for frames, pad in script:
        for _ in range(frames):
            before = after
            s.m.advance(1, pad1=pad)
            after = s.g.cars()[0]
            joy = s.m.read_u16(W, joy_at)        # the pad this tick really saw
            ev = s.g.race("US_EV")
            trace.append(dict(after, joy=joy, ev=ev))
            if T is None or ev & (EV_WALL | EV_CONTACT):
                continue                         # a barrier or a bump: not the model's
            want = mirror(before, joy, T)
            got = {k: after[k] for k in want}
            assert got == want, (f"tick {len(trace)}: from {before['SPD']=} {before['H']=} "
                                 f"{before['VD']=} {before['SURF']=} joy={joy:04x} the model "
                                 f"gives {want}, the ROM {got}")
            checked += 1
    return trace, checked


# the same exercise for every car: a launch, a held sweep (an arc at the
# tyres' limit), a lift, a sweep the other way, braking INTO a corner (which
# must not slide), a SLIDE asked for on the handbrake, the slide coming back
# when the handbrake is let go, and a stop
EXERCISE = [(150, {"b": True}), (30, {"b": True, "right": True}),
            (20, {"b": True}), (45, {"right": True}),
            (25, {"b": True, "left": True}), (12, {"y": True, "left": True}),
            (40, {"b": True}), (18, {"b": True, "a": True, "right": True}),
            (30, {"b": True, "right": True}), (120, {"y": True})]


@pytest.mark.parametrize("model,parts", [
    (0, []), (0, ENGINE), (0, TYRES), (0, SUSPENSION), (0, BRAKES),
    (0, GEARING + WEIGHT), (0, EVERYTHING), (3, []), (5, TYRES + BRAKES), (7, [19]),
], ids=["pico", "pico+engine", "pico+tyres", "pico+suspension", "pico+brakes",
        "pico+gearing+weight", "pico+everything", "bison", "meridian+tyres+brakes",
        "aegir+aero"])
def test_every_tick_follows_the_rows_the_cars_parts_select(model, parts):
    lv = levels(model, parts)
    with Session() as s:
        on_the_grid(s, model, parts)
        trace, checked = drive(s, EXERCISE, Rows(lv))
        assert checked > 330, f"only {checked} ticks were free of contact"
        # the exercise did what it says: the car got up to speed, slid, stopped
        assert max(t["SPD"] for t in trace) > 400
        assert trace[-1]["SPD"] == 0
        assert any(t["H"] != t["VD"] for t in trace), "the car never slid"
        assert s.g.race("US_SLIP") == 0


def test_the_mirror_is_not_vacuous():
    """Falsification: the same run checked against the WRONG car's rows must
    fail, for each stat in turn — otherwise the tick-for-tick test above
    could not see a part that did nothing."""
    with Session() as s:
        on_the_grid(s, 0, [])
        base = levels(0)
        trace, _ = drive(s, EXERCISE)
    # replay the recorded run through mirrors that differ in one stat
    def agrees(lv):
        T = Rows(lv)
        st = dict(SPD=0, SPF=0, H=trace[0]["H"], VD=trace[0]["VD"], SURF=0)
        prev = None
        for t in trace:
            if prev is not None:
                st = {k: prev[k] for k in ("SPD", "SPF", "H", "VD", "SURF")}
            want = mirror(st, t["joy"], T) if prev is not None else None
            if want is not None and not (t["ev"] & (EV_WALL | EV_CONTACT)):
                if any(want[k] != t[k] for k in want):
                    return False
            prev = t
        return True
    assert agrees(base), "the recorded run does not replay against its own rows"
    for stat in range(5):
        other = list(base)
        other[stat] += 2
        assert not agrees(other), \
            f"a car two levels better in stat {stat} is indistinguishable in this exercise"


# =============================================================================
# outcomes
# =============================================================================
def path_length(trace) -> float:
    d, prev = 0.0, None
    for t in trace:
        p = (t["X"] + t["FX"] / 256.0, t["Y"] + t["FY"] / 256.0)
        if prev is not None:
            d += math.hypot(((p[0] - prev[0] + 2048) % 4096) - 2048,
                            ((p[1] - prev[1] + 2048) % 4096) - 2048)
        prev = p
    return d


def run(model, parts, script, event=2):
    with Session() as s:
        on_the_grid(s, model, parts, event)
        return drive(s, script)[0]


def test_engine_parts_shorten_the_sprint_off_the_line():
    def frames_to(trace, texels):
        for i in range(2, len(trace)):
            if path_length(trace[:i]) >= texels:
                return i
        raise AssertionError("never got that far")
    stock = run(0, [], [(260, {"b": True})])
    tuned = run(0, ENGINE, [(260, {"b": True})])
    a, b = frames_to(stock, 400), frames_to(tuned, 400)
    assert b < a * 0.85, f"400 texels: {a} ticks stock, {b} with the engine parts"
    # and the distance really is the speed, integrated
    assert abs(path_length(stock) - sum(t["SPD"] for t in stock) / 256.0) < 4.0


def autopilot(s: Session, path, c) -> dict:
    """The scripted driver's pad for this tick: aim three waypoints on, hold
    the line's advised speed scaled to the car's grip."""
    n = len(path)
    tx, ty = path[(c["WP"] + 3) % n][:2]
    dx = ((tx - c["X"] + 2048) % 4096) - 2048
    dy = ((ty - c["Y"] + 2048) % 4096) - 2048
    err = ((math.degrees(math.atan2(dx, -dy)) - c["H"] / 65536.0 * 360.0 + 180) % 360) - 180
    pad = {"right": True} if err > 2 else {"left": True} if err < -2 else {}
    advised = path[(c["WP"] + 1) % n][3] * 8 * c["AISPD"] / 128.0
    if c["SPD"] > advised + 40:
        pad["y"] = True
    elif c["SPD"] < advised:
        pad["b"] = True
    return pad


def test_gearing_raises_the_top_speed_the_hud_shows():
    """Read off the HUD's digit sprites (OAM) over a lap and a half of the
    oval: each car tops out at its own table row's speed — never above it —
    and the geared car's is the higher."""
    robj = D.equates(D.GEN / "fgt_tracks.inc")

    def top_speed(parts):
        with Session() as s:
            on_the_grid(s, 0, parts)
            path = s.g.load_path(s.u8("US_TRACK"))
            best = 0
            for _ in range(2600):
                s.m.advance(1, pad1=autopilot(s, path, s.g.cars()[0]))
                val = 0
                for o in s.oam()[8:11]:
                    if o["y"] < 224:
                        t = o["tile"] - robj["FGT_ROBJ_DIGITS"]
                        val = val * 10 + (t // 2 if t < 16 else 8 + (t - 32) // 2)
                best = max(best, val)
            return best
    stock, geared = top_speed([]), top_speed(GEARING)
    want = lambda parts: int(Rows(levels(0, parts)).vmax / 256.0 * G.KMH_PER_PXF)  # noqa: E731
    assert stock == want([]), f"stock top speed reads {stock}, its row says {want([])}"
    assert geared == want(GEARING), \
        f"geared top speed reads {geared}, its row says {want(GEARING)}"
    assert geared >= stock + 20


def test_brake_parts_shorten_the_stop():
    def stop_distance(parts):
        tr = run(0, parts, [(200, {"b": True}), (200, {"y": True})])
        i = max(k for k, t in enumerate(tr) if t["joy"] & JOY_B)
        v0 = tr[i]["SPD"]
        return v0, path_length(tr[i:])
    (v_a, d_a), (v_b, d_b) = stop_distance([]), stop_distance(BRAKES)
    assert v_a == v_b, "the two cars were not doing the same speed when they braked"
    assert d_b < d_a * 0.85, f"stopping from {v_a}: {d_a:.0f} texels stock, {d_b:.0f} with brakes"


LEAD_IN = 240          # ticks of throttle from the grid of the oval before the corner


def lead_of(t) -> int:
    """How far the heading leads the travel direction, heading units."""
    return abs(((t["H"] - t["VD"] + 0x8000) & 0xFFFF) - 0x8000)


def corner_from_the_grid(model, parts, corner):
    """LEAD_IN ticks of throttle on the oval, then `corner` (a script). Returns
    the whole trace and how many ticks of the corner the car was on tarmac and
    untouched (a held LEFT from the last grid slot has about fifty before it
    runs out of road: the arc at 150 km/h is wider than the circuit)."""
    tr = run(model, parts, [(LEAD_IN, {"b": True})] + corner, event=2)
    n = next((i for i, t in enumerate(tr[LEAD_IN:])
              if t["SURF"] != 0 or t["ev"] & (EV_WALL | EV_CONTACT)), len(tr) - LEAD_IN)
    return tr, n


def path_grip(tr, first, last) -> float:
    """The lateral grip the car's PATH shows over ticks first..last: the turn
    of the travel direction times the centre speed of the band it was in (the
    grip table holds a_lat / that speed for each half-texel band) — median."""
    out = []
    for p, t in zip(tr[first - 1:last], tr[first:last]):
        w = ((p["VD"] - t["VD"]) & 0xFFFF) / 65536.0 * 2 * math.pi
        band = min(int(p["SPD"] / 256.0 / CAT.BAND_W), 15)
        out.append(w * max((band + 0.5) * CAT.BAND_W, 0.5))
    return sorted(out)[len(out) // 2]


def test_holding_the_d_pad_is_an_arc_at_the_tyres_limit_not_a_slide():
    """The owner's play-test: "a little too punishing/sensitive to holding
    down right or left to steer before you start losing speed and the tires
    squeal". In the first build the nose out-turned the tyres whenever the
    d-pad was held above about 100 km/h, and the slide that followed took the
    starter car from 160 km/h to 80 in a second and a half.

    Three cars, stock, at speed, full lock HELD on the throttle: the nose
    never leads the travel direction by more than the held angle (four
    degrees) past what the tyres turn in a tick; the car does not lose
    speed; the slip stays under the squeal's threshold; and its path turns
    at its own tyres' limit, to half a grip level."""
    hold = int(round(CAT.SLIP_HOLD_DEG / 360.0 * 65536))
    snd = (SUPERFORGE / "engine" / "features" / "fgt_snd" / "fgt_snd.asm").read_text()
    assert "FGSN_SQUEAL_SLIP   = FGT_SLIP_HOLD + " in snd, "the squeal's threshold is no longer set above the held angle"
    for model in (0, 2, 5):
        tr, n = corner_from_the_grid(model, [], [(70, {"b": True, "left": True})])
        assert n >= 40, f"model {model}: only {n} ticks of the corner on the road"
        entry = tr[LEAD_IN - 1]["SPD"]
        assert entry > 256 * 2.4, f"model {model}: only {entry / 256 * 60:.0f} km/h at turn-in"
        # (after a tick the heading's lead over the travel direction IS the
        # slip: the travel direction has just been turned by all the tyres give)
        slips = [lead_of(t) for t in tr[LEAD_IN:LEAD_IN + n]]
        assert max(slips) <= hold, \
            f"model {model}: the nose led the travel direction by {max(slips)} units; the held angle is {hold}"
        assert max(slips) == hold, f"model {model}: full lock never reached the held angle ({max(slips)})"
        slowest = min(t["SPD"] for t in tr[LEAD_IN:LEAD_IN + n])
        assert slowest >= entry - 8, \
            f"model {model}: holding the d-pad took the car from {entry / 256 * 60:.0f} to {slowest / 256 * 60:.0f} km/h"
        limit = CAT.a_lat(levels(model)[2])
        half = (CAT.a_lat(levels(model)[2] + 1) - limit) / 2
        got = path_grip(tr, LEAD_IN + 20, LEAD_IN + n)
        assert abs(got - limit) < half, f"model {model}: the path pulled {got:.4f}; its tyres' limit is {limit:.4f}"


def test_braking_into_a_corner_is_not_a_slide():
    """Braking while turning is ordinary driving, and it must not start a
    slide. (The first version of "a slide is asked for" used the foot brake as
    the asking, and the scripted driver — who, like anyone, brakes into
    corners with the wheel turned — slid at every one and finished last.)
    At speed, brake and full lock together: the nose never leads the travel
    direction by more than the held angle, and the car loses no more speed
    than the same brake in a straight line plus the held angle's own faint
    scrub (a 256th of a texel a tick: the degree between what the tyres take
    for nothing and where the nose is held)."""
    hold = int(round(CAT.SLIP_HOLD_DEG / 360.0 * 65536))
    tr, n = corner_from_the_grid(2, [], [(30, {"y": True, "left": True})])
    assert n >= 30, f"only {n} ticks of the corner on the road"
    slips = [lead_of(t) for t in tr[LEAD_IN:LEAD_IN + 30]]
    assert max(slips) <= hold, f"braking into the corner the nose led by {max(slips)} units; held angle {hold}"
    straight, _n = corner_from_the_grid(2, [], [(30, {"y": True})])
    free = int(round(CAT.SLIP_FREE_DEG / 360.0 * 65536))
    assert tr[LEAD_IN + 29]["SPD"] >= straight[LEAD_IN + 29]["SPD"] - 30 * ((hold - free) >> 7) - 2, \
        f"braking into the corner left {tr[LEAD_IN + 29]['SPD']}, braking straight {straight[LEAD_IN + 29]['SPD']}"


def test_the_handbrake_starts_a_slide_and_letting_it_go_ends_it():
    """A slide is asked for, with the handbrake (A). At speed, on the
    throttle, handbrake and full lock: the nose comes round half as fast
    again and runs out well past the held angle, and the slide scrubs speed.
    Let the handbrake go, still on full lock and throttle, and the slide comes
    back to the held angle without ever growing, and stays there."""
    hold = int(round(CAT.SLIP_HOLD_DEG / 360.0 * 65536))
    full = int(round(CAT.SLIP_MAX_DEG / 360.0 * 65536))
    tr, n = corner_from_the_grid(2, [], [(14, {"b": True, "a": True, "left": True}),
                                         (30, {"b": True, "left": True})])
    assert n >= 36, f"only {n} ticks of the manoeuvre on the road"
    sliding = [lead_of(t) for t in tr[LEAD_IN:LEAD_IN + 14]]
    assert max(sliding) > hold * 2, f"on the handbrake the nose only led by {max(sliding)} units (held angle {hold})"
    assert max(sliding) <= full
    held, _n = corner_from_the_grid(2, [], [(14, {"b": True, "left": True})])
    assert tr[LEAD_IN + 13]["SPD"] < held[LEAD_IN + 13]["SPD"] - 12, \
        f"the handbrake slide left {tr[LEAD_IN + 13]['SPD']}, the held corner {held[LEAD_IN + 13]['SPD']}"
    after = [lead_of(t) for t in tr[LEAD_IN + 14:LEAD_IN + min(n, 44)]]
    assert all(b <= a for a, b in zip(after, after[1:]) if a > hold), f"the slide grew after the handbrake came off: {after}"
    assert after[-1] <= hold, f"off the handbrake the nose still leads by {after[-1]} (held angle {hold})"


def test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose():
    """Holding full lock at speed (an arc at the tyres' limit: see above).

    tyres       the path pulls harder — the arc is tighter — at the limit of
                the car's OWN grip level, to half a level;
    suspension  the NOSE comes round sooner: over the first ticks of lock the
                heading has turned further. (The suspension parts also carry a
                grip level each in the catalogue.)"""
    def corner(parts):
        tr, n = corner_from_the_grid(0, parts, [(70, {"b": True, "left": True})])
        assert n >= 40, f"only {n} ticks of the corner on the road"
        nose = (tr[LEAD_IN - 1]["H"] - tr[LEAD_IN + 5]["H"]) & 0xFFFF
        return dict(grip=path_grip(tr, LEAD_IN + 20, LEAD_IN + n), nose=nose, level=levels(0, parts)[2])
    stock, slicks, susp = corner([]), corner(TYRES), corner(SUSPENSION)
    assert slicks["level"] > susp["level"] > stock["level"], "the catalogue no longer orders these three"
    half_a_level = (CAT.a_lat(stock["level"] + 1) - CAT.a_lat(stock["level"])) / 2
    for name, car in (("stock", stock), ("suspension", susp), ("tyres", slicks)):
        limit = CAT.a_lat(car["level"])
        assert abs(car["grip"] - limit) < half_a_level, \
            f"{name}: the path pulled {car['grip']:.4f}; grip level {car['level']} is {limit:.4f}"
    assert slicks["grip"] > stock["grip"] * 1.15, f"slicks {slicks} against stock {stock}"
    assert susp["nose"] > stock["nose"] * 1.10, \
        f"six ticks of lock turned the nose {stock['nose']} units stock, {susp['nose']} with suspension"


def test_a_tuned_car_covers_the_same_road_in_less_time():
    """The scripted driver takes each car through the same third of a lap of
    SUNSET BAY; the car with every part fitted gets there sooner."""
    def sector(parts):
        with Session() as s:
            on_the_grid(s, 0, parts, event=0)
            path = s.g.load_path(s.u8("US_TRACK"))
            for f in range(4000):
                c = s.g.cars()[0]
                if c["LAP"] >= 1 and 70 <= c["WP"] < 100:
                    return f
                s.m.advance(1, pad1=autopilot(s, path, c))
            raise AssertionError("the sector was never completed")
    stock, tuned = sector([]), sector(EVERYTHING)
    assert tuned < stock * 0.80, f"the sector took {stock} ticks stock and {tuned} fully tuned"
