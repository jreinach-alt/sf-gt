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
from fgt_model import Rows, levels, mirror, slot  # noqa: E402

JOY_B, JOY_Y, JOY_LEFT, JOY_RIGHT = 1 << 15, 1 << 14, 1 << 9, 1 << 8
SURF_GRASS, SURF_SAND = 2, 3
EV_WALL, EV_CONTACT = 1 << 5, 1 << 6
ENGINE = [0, 1, 2, 3, 4]            # ECU, port, cams, turbo, big turbo
GEARING = [5, 6, 7, 8]              # exhausts and gearboxes
TYRES = [9, 10, 11]
SUSPENSION = [12, 13]
BRAKES = [14, 15]
WEIGHT = [16, 17, 18]
EVERYTHING = list(range(len(CAT.PARTS)))


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def mask(parts) -> int:
    return sum(1 << p for p in parts)


def on_the_grid(s: Session, model: int, parts, event=2, mph=None):
    """A car with these parts on the grid, rivals out of the way, lights out.
    Event 2 is the oval: the longest straight in the game. `mph`: the
    career's unit (None: a new career's own — mph on the NTSC console the
    emulator runs as, since the units seat)."""
    s.g.boot_to_home()
    s.g.poke_career(credits=0, model=model, parts=mask(parts), prog=11)
    if mph is not None:
        s.g.set_options(mph=mph)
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
    (0, GEARING + WEIGHT), (0, EVERYTHING), (3, []), (5, TYRES + BRAKES), (7, [20, 21, 22]),
], ids=["pico", "pico+engine", "pico+tyres", "pico+suspension", "pico+brakes",
        "pico+gearing+weight", "pico+everything", "bison", "meridian+tyres+brakes",
        "aegir+works"])
def test_every_tick_follows_the_rows_the_cars_parts_select(model, parts):
    lv = levels(model, parts)
    with Session() as s:
        on_the_grid(s, model, parts)
        trace, checked = drive(s, EXERCISE, Rows(lv, model, slot(model, parts)))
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
        T = Rows(lv, 0)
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
    # (tuning phase 1: the PICO 13 takes three of the five engine parts and its
    # ACC stops at its ceiling, 4 — a tenth quicker, where it was a third)
    assert b < a * 0.92, f"400 texels: {a} ticks stock, {b} with the engine parts"
    # and the distance really is the speed, integrated
    assert abs(path_length(stock) - sum(t["SPD"] for t in stock) / 256.0) < 4.0


def autopilot(s: Session, path, c) -> dict:
    """The scripted driver's pad for this tick: aim three waypoints on, hold
    the line's advised speed scaled to the car's grip."""
    n = len(path)
    tx, ty = D.play.aim(path, c["WP"] + 3, c)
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
            # (int21) the HUD in km/h, the unit the row's speed is worked in: a
            # new career's NTSC default is mph since the units seat (int19),
            # and the stock PICO 13's 192 km/h read 119 (mph)
            on_the_grid(s, 0, parts, mph=False)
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
    want = lambda parts: int(Rows(levels(0, parts), 0, slot(0, parts)).vmax / 256.0 * G.KMH_PER_PXF)  # noqa: E731
    assert stock == want([]), f"stock top speed reads {stock}, its row says {want([])}"
    assert geared == want(GEARING), \
        f"geared top speed reads {geared}, its row says {want(GEARING)}"
    assert geared >= stock + 10                  # (TOP 1 -> 2: its ceiling, phase 1)


def test_brake_parts_shorten_the_stop():
    # (tuning phase 1's remediation: on the class-B HALCYON C, whose list's
    # brake part is BIG DISCS, +2 BRK — measured 6 % shorter; a PICO 13's
    # SPORT PADS are +1. A level of BRK is a small step; every part's own
    # line is checked on the console by test_forge_gt_tuning_shop.py)
    def stop_distance(parts):
        tr = run(2, parts, [(200, {"b": True}), (200, {"y": True})])
        i = max(k for k, t in enumerate(tr) if t["joy"] & JOY_B)
        v0 = tr[i]["SPD"]
        return v0, path_length(tr[i:])
    (v_a, d_a), (v_b, d_b) = stop_distance([]), stop_distance(BRAKES)
    assert v_a == v_b, "the two cars were not doing the same speed when they braked"
    assert d_b < d_a * 0.95, f"stopping from {v_a}: {d_a:.0f} texels stock, {d_b:.0f} with brakes"


LEAD_IN = 240          # ticks of throttle from the grid of the oval before the corner
# (int10) the grid these unsteered runs start from: STREET CUP 1's (NEON
# HARBOR's long top straight). They were sized to SAKURA RING's front straight
# (ROOKIE CUP 3) until int8 moved its start line onto the short straight after
# the Lantern Step: there the held LEFT kept the tarmac 46 / 39 / 30 ticks
# (PICO 13 / HALCYON C / MERIDIAN GT, under the 40 asked) and a throttle-only
# run 344 of the 570 the manual-gears windows need; from STREET CUP 1's grid
# 53 / 50 / 46 and 600+ (tools/fgt probe on the int10 build)
CORNER_EVENT = 3


def lead_of(t) -> int:
    """How far the heading leads the travel direction, heading units."""
    return abs(((t["H"] - t["VD"] + 0x8000) & 0xFFFF) - 0x8000)


def corner_from_the_grid(model, parts, corner):
    """LEAD_IN ticks of throttle on the oval, then `corner` (a script). Returns
    the whole trace and how many ticks of the corner the car was on tarmac and
    untouched (a held LEFT from the last grid slot has about fifty before it
    runs out of road: the arc at 150 km/h is wider than the circuit)."""
    tr = run(model, parts, [(LEAD_IN, {"b": True})] + corner, event=CORNER_EVENT)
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
        bw = CAT.BAND_W * CAT.COARSE            # (the grip table's half-texel bands)
        band = min(int(p["SPD"] / 256.0 / bw), 15)
        out.append(w * max((band + 0.5) * bw, 0.5))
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


# (Tuning phase 1: a PICO 13 takes tyres and suspension up to the same GRIP
# ceiling, 5, so the three would no longer differ on it. A HALCYON C, class
# B, takes RACE COMPOUND (GRIP 5 -> 8) and RACE DAMPERS (GRIP 6, HND 6 -> 9):
# smaller gains than the old unlimited ones, hence the lower margins.)
TUNE_CAR = 2


def test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose():
    """Holding full lock at speed (an arc at the tyres' limit: see above).

    tyres       the path pulls harder — the arc is tighter — at the limit of
                the car's OWN grip level, to half a level;
    suspension  the NOSE comes round sooner: over the first ticks of lock the
                heading has turned further."""
    def corner(parts):
        tr, n = corner_from_the_grid(TUNE_CAR, parts, [(70, {"b": True, "left": True})])
        assert n >= 40, f"only {n} ticks of the corner on the road"
        nose = (tr[LEAD_IN - 1]["H"] - tr[LEAD_IN + 5]["H"]) & 0xFFFF
        return dict(grip=path_grip(tr, LEAD_IN + 20, LEAD_IN + n), nose=nose, level=levels(TUNE_CAR, parts)[2])
    stock, slicks, susp = corner([]), corner(TYRES), corner(SUSPENSION)
    # (on a class-B car the tyres' part is RACE COMPOUND, +2 GRIP, and the
    # suspension's RACE DAMPERS, +1 GRIP +2 HND)
    assert slicks["level"] > susp["level"] > stock["level"], "the catalogue no longer orders these three"
    half_a_level = (CAT.a_lat(stock["level"] + 1) - CAT.a_lat(stock["level"])) / 2
    for name, car in (("stock", stock), ("suspension", susp), ("tyres", slicks)):
        limit = CAT.a_lat(car["level"])
        assert abs(car["grip"] - limit) < half_a_level, \
            f"{name}: the path pulled {car['grip']:.4f}; grip level {car['level']} is {limit:.4f}"
    # (RACE COMPOUND is +2 GRIP, 5 -> 7: the table's a_lat rises 10.6 %)
    assert slicks["grip"] > stock["grip"] * 1.08, f"slicks {slicks} against stock {stock}"
    assert susp["nose"] > stock["nose"] * 1.06, \
        f"six ticks of lock turned the nose {stock['nose']} units stock, {susp['nose']} with suspension"


def test_a_tuned_car_covers_the_same_road_in_less_time():
    """The scripted driver takes each car through the same third of a lap of
    SUNSET BAY; the car with every part fitted gets there sooner. (A PICO
    13 with its whole list is at its ceilings, 7/5/5/6/10 — its flying lap
    is 16 % quicker than stock: tools/fgt/tuning_laps.json.)"""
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
    assert tuned < stock * 0.95, f"the sector took {stock} ticks stock and {tuned} fully tuned"


# ---------------------------------------------------------------------------
# manual gears (the career's option): R up, L down
# ---------------------------------------------------------------------------
# The car's own gearbox (int9: tools/fgt/gearing.py, the combo record the
# race's arm reads): a gear's limiter is its redline speed — the speed at
# which fgtr_engine's revs (speed * 4 / the gear's divisor) reach 64ths.
def redline(model: int, gear: int, parts=()) -> float:
    lv = levels(model, parts)
    cb = CAT.gear_combo(model, slot(model, parts), 0, lv[1])
    return 16.0 * cb.div[gear - 1]


def manual_grid(s: Session, model=2, event=None):
    event = CORNER_EVENT if event is None else event
    s.g.boot_to_home()
    s.g.poke_career(credits=0, model=model, prog=11)
    s.g.set_options(manual=True)
    s.g.enter_event(event)
    while s.g.race("US_PHASE") == 0:
        s.m.advance(1)
    D.rivals_away(s)


def shift(s: Session, button, pad=None):
    """One press of a shoulder button (two frames down, two up)."""
    s.m.advance(2, pad1=dict(pad or {}, **{button: True}))
    s.m.advance(2, pad1=pad or {})


def test_manual_gears_run_to_the_limiter_and_a_press_is_one_gear():
    """Throttle held from the lights and nothing else: in an automatic the
    box would be in third inside three seconds. Here the car stays in first,
    reaches the top of first — its own first gear's redline (int9: the
    car's gearbox) — and sits there on the limiter; each press of R is one
    gear and the next band of speed."""
    with Session() as s:
        manual_grid(s)
        gas = {"b": True}
        vmax = s.g.cars()[0]["VMAX"]
        top = lambda g: redline(2, g)  # noqa: E731
        # (the windows are sized to the oval's straight: the car is not steered)
        for gear, ticks in ((1, 140), (2, 140), (3, 200), (4, 90)):
            speeds = []
            for _ in range(ticks):
                s.m.advance(1, pad1=gas)
                c = s.g.cars()[0]
                speeds.append(c["SPD"])
                assert c["SURF"] == 0 and not s.g.race("US_EV") & (EV_WALL | EV_CONTACT), "the test left the road"
                assert s.g.race("US_GEAR") == gear, "the box changed gear by itself"
            assert max(speeds) <= top(gear) + 12, \
                f"gear {gear}: {max(speeds)} is past the top of the gear ({top(gear):.0f})"
            if gear < 4:                         # (fourth has no room to run out in)
                assert min(speeds[-50:]) >= top(gear) - 16, \
                    f"gear {gear}: the car settled at {speeds[-1]}, short of the gear's top ({top(gear):.0f})"
                assert s.u16("US_MPULL", "race") & 0x8000 or speeds[-1] < top(gear), \
                    "at the top of the gear, and not on the limiter"
            else:
                assert speeds[-1] > top(3) + 40, "fourth did not pull past the top of third"
            shift(s, "r", gas)
            assert s.g.race("US_GEAR") == gear + 1, "one press of R was not one gear"
        for _ in range(4):
            shift(s, "r", gas)
        assert s.g.race("US_GEAR") == 5, "R past fifth"
        for want in (4, 3, 2, 1, 1, 1):
            shift(s, "l")
            assert s.g.race("US_GEAR") == want, "one press of L was not one gear down (or went below first)"


def test_too_high_a_gear_labours_and_too_low_a_gear_holds_the_car_back():
    def sprint(gear, ticks=60):
        with Session() as s:
            manual_grid(s)
            for _ in range(gear - 1):
                shift(s, "r")
            assert s.g.race("US_GEAR") == gear and s.g.cars()[0]["SPD"] == 0
            s.m.advance(ticks, pad1={"b": True})
            return s.g.cars()[0]["SPD"]
    def model(gear, ticks=60):
        """the rule, restated: each tick pulls the car's row for its band,
        halved for each gear the held one is above the box's for the speed
        it ended the last tick at (twice at most; US_MPULL is worked out
        after the tick's physics), nothing past the held gear's redline."""
        lv = levels(2)
        row, vmax = CAT.accel_row(2, lv[0], lv[1])
        cb = CAT.gear_combo(2, 0, 0, lv[1])
        spd = spf = 0
        lug = min(gear - 1, 2)                  # (set on the grid, at rest)
        for _ in range(ticks):
            if lug < 0:                         # on the limiter: the throttle is a coast
                spd = max(spd - 1, 0)
            else:
                t = (row[min(spd >> 6, 31)] >> lug) + spf
                spf, spd = t & 255, min(spd + (t >> 8), vmax)
            want = cb.gears[min(spd >> 6, 31)]
            lug = -1 if spd * 4 // cb.div[gear - 1] >= 64 else min(max(gear - want, 0), 2)
        return spd
    first, second, fifth = sprint(1), sprint(2), sprint(5)
    assert first > 150
    # (int9: the car's own first gear pulls about twice what the old shared
    # curve did at the line, so the bounds are the rule's own numbers)
    assert (first, second, fifth) == (model(1), model(2), model(5)), \
        f"from rest in first, second, fifth: {first, second, fifth}, the rule says {model(1), model(2), model(5)}"
    assert 0.35 * first < second < 0.8 * first, f"second from rest: {second} against first's {first}"
    assert 0.15 * first < fifth < 0.5 * first, f"fifth from rest: {fifth} against first's {first}"
    # changing down at speed: the engine is past its limit and pulls nothing
    # until the car has slowed into the gear
    with Session() as s:
        manual_grid(s)
        gas = {"b": True}
        vmax = s.g.cars()[0]["VMAX"]
        for gear in (1, 2):
            s.m.advance(200, pad1=gas)
            shift(s, "r", gas)
        s.m.advance(200, pad1=gas)
        fast = s.g.cars()[0]["SPD"]
        assert fast > vmax * 36 / 64.0
        shift(s, "l", gas)
        shift(s, "l", gas)
        assert s.g.race("US_GEAR") == 1
        trace = []
        for _ in range(240):
            s.m.advance(1, pad1=gas)
            trace.append(s.g.cars()[0]["SPD"])
        assert all(b <= a for a, b in zip(trace, trace[1:60])), "on the limiter the car gained speed"
        assert trace[59] < fast - 40, "past the limit the throttle still pulled"


def test_an_automatic_career_ignores_the_shoulder_buttons():
    with Session() as s:
        on_the_grid(s, 2, [])
        a = []
        for i in range(240):
            s.m.advance(1, pad1={"b": True, "r": i % 8 < 2, "l": i % 8 in (4, 5)})
            a.append((s.g.cars()[0]["SPD"], s.g.race("US_GEAR")))
    with Session() as s:
        on_the_grid(s, 2, [])
        b = []
        for _ in range(240):
            s.m.advance(1, pad1={"b": True})
            b.append((s.g.cars()[0]["SPD"], s.g.race("US_GEAR")))
    assert a == b and b[-1][1] >= 3
