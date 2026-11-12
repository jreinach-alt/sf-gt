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


# the same exercise for every car: a launch, a sweep, a slide, a stop
EXERCISE = [(150, {"b": True}), (30, {"b": True, "right": True}),
            (20, {"b": True}), (45, {"right": True}),
            (25, {"b": True, "left": True}), (120, {"y": True})]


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


def test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose():
    """Holding full lock at speed.

    stock       the car slides, and while it does its PATH turns at the rate
                its tyres allow;
    tyres       the path pulls harder, the car slides for less of the corner
                and carries more speed round it;
    suspension  the NOSE comes round sooner (the heading leads the travel
                direction further). The suspension parts also carry a grip
                level each in the catalogue, so its path pulls at the limit
                of ITS levels, two above stock.

    The limit is checked for each car against its OWN grip level from the
    catalogue, to under half a level (audit-2 N8: a fifth either way spanned
    six levels and could not tell them apart). The grip table holds one turn
    rate for each half-texel speed band — a_lat / the band's centre speed —
    so on a sliding tick  (turn of the path) x (that centre speed)  IS the
    car's lateral grip, whatever its speed inside the band."""
    script = [(140, {"b": True}), (150, {"b": True, "right": True})]

    def corner(parts):
        tr = run(0, parts, script, event=0)
        turning = [t for t in tr if t["joy"] & JOY_RIGHT]
        lat, grip, speeds, prev = [], [], [], None
        for t in turning[4:]:
            if prev is not None and t["SURF"] == 0 and prev["SURF"] == 0 \
                    and not t["ev"] & (EV_WALL | EV_CONTACT):
                w = ((t["VD"] - prev["VD"]) & 0xFFFF) / 65536.0 * 2 * math.pi
                lat.append(prev["SPD"] / 256.0 * w)
                speeds.append(t["SPD"] / 256.0)
                if t["H"] != t["VD"] and prev["H"] != prev["VD"]:
                    band = min(int(prev["SPD"] / 256.0 / CAT.BAND_W), 15)
                    grip.append(w * max((band + 0.5) * CAT.BAND_W, 0.5))
            prev = t
        assert len(lat) > 15, "the car left the road too soon to measure"
        lead = max(((t["H"] - t["VD"] + 0x8000) & 0xFFFF) - 0x8000 for t in turning[:40])
        return dict(lat=sum(lat) / len(lat), v=sum(speeds) / len(speeds), lead=lead,
                    slid=len(grip) / len(lat), grip=sorted(grip)[len(grip) // 2] if grip else None,
                    level=levels(0, parts)[2])
    stock, slicks, susp = corner([]), corner(TYRES), corner(SUSPENSION)
    assert stock["slid"] > 0.5, f"the stock car slid for {stock['slid']:.0%} of the corner"
    assert slicks["level"] > susp["level"] > stock["level"], "the catalogue no longer orders these three"
    half_a_level = (CAT.a_lat(stock["level"] + 1) - CAT.a_lat(stock["level"])) / 2
    for name, car in (("stock", stock), ("suspension", susp), ("tyres", slicks)):
        if car["grip"] is None:
            continue                             # it never slid: its limit was not reached
        limit = CAT.a_lat(car["level"])
        assert abs(car["grip"] - limit) < half_a_level, \
            f"{name}: sliding, the path pulled {car['grip']:.4f}; grip level {car['level']} is {limit:.4f}"
    assert slicks["lat"] > stock["lat"] * 1.15 and slicks["v"] > stock["v"] \
        and slicks["slid"] < stock["slid"], f"slicks {slicks} against stock {stock}"
    assert susp["lead"] > stock["lead"] * 1.15, \
        f"the nose led by {stock['lead']} stock, {susp['lead']} with suspension"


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
