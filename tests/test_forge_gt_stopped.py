"""forge_gt (SUPERFORGE GT) — rivals go round a stopped or crawling player's car.

The owner: "Regarding stopped players, that's a bug. We have passing
patterns, use them." With the player's car stopped on the circuit the
rivals that came up behind it followed it at its speed, 0, and queued
there (ROOKIE CUP 2: three rivals stopped behind it and never finished).
Now a rival going round it (engine/features/fgt_race/fgt_lines.asm
fgtl_round): onto another line or lane, beside it, four stations by, home.

runtime: about an hour on a loaded machine (fourteen whole races, one
emulator a case: tests/fgt_lines_cases.py pstop and pdrive).

Each case (int23, the int22 audit-2 N-4: DRIVEN there by the pad, as the
driven cases below — int22 and before parked the car off the circuit for
20 s and then put it on the road, writing CF_PLACE = 6, AITOP and AISPD,
which a stopped player's car does not carry): the player's car driven from
the green to its place on lap 1 and stopped there — held at rest every frame,
or crawling on by the pad at a tenth of the quickest rival's pace — its
waypoint, lap and station the game's own; the race runs until every rival
is home. What each test reads, and why it is the output:

  * every rival's station and fraction (CF_ST, CF_SF) against the player's
    car's place along the lap, every frame: an encounter opens when a rival
    is within 8 stations behind it and closes when that rival is four
    stations ahead of it on its own line again (CF_PASS 0, CF_LAT 0) —
    its length is the time the pass took;
  * the kernel's own contact hold (CF_HIT re-armed: lines_watch.
    kernel_contacts) against the player's box and between rivals;
  * the floor under every rival (the ROM's world map and surface table);
  * every rival's CF_PLACE: home.

The places, on ROOKIE CUP 2 (PINE RIDGE) and STREET CUP 1 (NEON HARBOR):
on the racing line (INSIDE, the two quickest cars') half-way down the
longest straight — on NEON HARBOR in the Warehouse split instead, where no
car may change across the island; on it at the tightest bend's apex; across
the road there (on the centre line, turned a quarter); and crawling from
the straight.

(int22, the int21 audit-1 A1-1) And DRIVEN there (tests/fgt_lines_cases.py
pdrive): the player's car driven by the pad from the green to a waypoint of
lap 1 and stopped there — its waypoint, lap and station the game's own,
nothing else of it written (no CF_PLACE: a stopped car is not home) — so it
stops where a player's would, with the rivals close behind it: on ROOKIE CUP
1 (SUNSET BAY) three and seven tenths of the way round, where the pad's
line leaves it a texel or four off MIDDLE (the audit's two places: four and
five rivals queued behind it for minutes, none home), and BETWEEN lines or
beyond them, driven its last waypoints off its line (offset_path): on
SUNSET BAY between MIDDLE and INSIDE, and outside every line (12 texels
past INSIDE), and on ROOKIE CUP 3 (SAKURA RING) between INSIDE and MIDDLE.
Then the same readings. The kernel's tiers of the way round are checked against the cars'
boxes in Python too (the last test).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402

# s: a rival within 8 stations behind the player's car to 4 stations by and
# home. (int22, the int21 audit-1 A1-4) A bound a case: 12 s for a car at
# rest; the crawl from NEON HARBOR's straight PASS_BY_QUEUE — two rivals
# reach the crawling car together in the S before the split and take turns,
# the second waiting for the first's strip (14.4 s measured at int19: the
# crawling car drifts across the S's INSIDE line, the way round needs its
# four texels more, and one strip is free at a time); a queue was forever.
PASS_BY = 12.0
PASS_BY_QUEUE = 16.0
BOUND = {(3, "crawl"): PASS_BY_QUEUE}
CASES = [(1, "straight"), (1, "apex"), (1, "across"), (1, "crawl"),
         (3, "split"), (3, "apex"), (3, "across"), (3, "crawl")]
# (int22) driven there: (event, share of lap 1 round, None or (line, texels off it))
INSIDE, MIDDLE, WIDE = 0, 1, 2
DRIVEN = [(0, 0.30, None), (0, 0.70, None), (0, 0.30, (MIDDLE, 5.0)), (0, 0.60, (MIDDLE, 5.0)),
          (2, 0.40, (MIDDLE, -5.0)), (0, 0.30, (WIDE, 0.0))]
DRIVEN_IDS = ["sunset-30pc", "sunset-70pc", "sunset-30pc-between-middle-and-inside",
              "sunset-60pc-outside-every-line", "sakura-40pc-between-inside-and-middle",
              "sunset-30pc-on-wide-stopped-dead-from-speed"]
# (int23, the int22 audit-2 N-2) the last: driven onto WIDE at SUNSET BAY 30 %
# and stopped dead there from racing speed (pdrive holds the car at rest from
# the frame it gets there: a crash stop, not a braking one) — the rival
# tailgating it on WIDE stopped 19 texels straight behind it, too near for the
# 16-texel swerve, and waited for the race (int22; braked to rest by the pad
# there, every rival goes round). It takes the 8-texel swerve from rest.


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def case(*args) -> dict:
    """tests/fgt_lines_cases.py in its own process (one emulator a process)."""
    r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_lines_cases.py"), *map(str, args)],
                       cwd=SUPERFORGE, capture_output=True, text=True, timeout=3600)
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTCASE ")]
    assert r.returncode == 0 and line, f"case {args} failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    return json.loads(line[-1][8:])


@pytest.mark.parametrize("event,where", CASES)
def test_every_rival_goes_round_the_stopped_players_car_and_finishes(event, where):
    """The player's car stopped (or crawling) where it is put; every rival
    comes up behind it, goes round it within PASS_BY of being within 8
    stations behind it (four stations by, on its own line again), every
    time it comes round; never a tick of contact with it or between rivals,
    never a wheel off the road; every rival home (CF_PLACE)."""
    args = ["pstop", event, "straight" if where == "split" else where, 600] + (["split"] if where == "split" else [])
    r = case(*args)
    print(f"{where}: at station {r['at']} (of {r['S']}), line {r['line']}, {r['lat']} texels off it, "
          f"{r['share']} of the pace; encounters {r['encounters']}; passes {r['passes']}; home {r['home']}; "
          f"slow {r['slow']}")
    assert r["split"] == (where == "split")
    went_round(r, BOUND.get((event, where), PASS_BY))


def went_round(r: dict, bound: float) -> None:
    """Every rival came up on the player's car and got by it within `bound`
    s each time, none still behind it at the end; no contact with it or
    between rivals; no wheel off the road; every rival home."""
    for i, enc in r["encounters"].items():
        assert enc, f"rival {i} never came up on the player's car (the construction did not exercise it)"
        for t0, took in enc:
            assert took <= 60 * bound, \
                f"rival {i} took {took / 60:.1f} s to get by the player's car (from {t0 / 60:.1f} s)"
        assert r["open"][i] is None, \
            f"rival {i} was behind the player's car {r['open'][i] / 60:.1f} s at the end and never by"
    assert r["rp_ticks"] == 0, f"rivals touched the player's car (tick, rival, 0): {r['rp']}"
    assert r["rr_ticks"] == 0, f"rivals touched each other: {r['rr']}"
    assert not any(r["off"].values()), f"rivals off the road (ticks): {r['off']}"
    assert all(h is not None for h in r["home"].values()), f"rivals not home: {r['home']} after {r['ticks']} ticks"


@pytest.mark.parametrize("event,frac,across", DRIVEN, ids=DRIVEN_IDS)
def test_every_rival_goes_round_the_players_car_driven_to_a_stop_and_finishes(event, frac, across):
    """(int22, the int21 audit-1 A1-1) The player's car driven by the pad to
    a waypoint `frac` of the way round lap 1 and stopped there, the rivals
    close behind (on SUNSET BAY a rival stopped 18 texels behind it, too
    near for either swerve, and waited there for the race; another, on its
    way home from a pass, followed it at 0 and never moved; and two rivals
    at rest behind it were each in the other's way round; and rivals that
    went round it in a line held each other off their lines for up to 36 s)
    — or driven its last waypoints to `across` (a line, texels off it), and
    stopped on none of the lines. The same readings as above, PASS_BY each."""
    args = ["pdrive", event, frac] + ([across[0], across[1], 600] if across else [])
    r = case(*args)
    print(f"stopped at waypoint {r['wp']} lap {r['lap']}, station {r['at']} (of {r['S']}), {r['across']} texels "
          f"across (off INSIDE / MIDDLE / WIDE {r['off_lines']}); encounters {r['encounters']}; "
          f"passes {r['passes']}; home {r['home']}; slow {r['slow']}")
    assert r["lap"] == 1, f"the player's car stopped on lap {r['lap']}"
    if across and across[1]:                        # (off its line: on none of them)
        assert min(abs(x) for x in r["off_lines"]) >= 2.0, \
            f"stopped {r['off_lines']} texels off INSIDE / MIDDLE / WIDE: on a line"
    went_round(r, PASS_BY)


def _clears(d0: float, run: float, a: float, t: float, radius: float) -> bool:
    """A car `d0` texels straight behind a stopped car and `a` across from it
    swerves to `t` across over `run` texels of its travel on the kernel's
    S-curve ((1 - cos pi u) / 2: lines_bake.py curve_tables); the two boxes
    (fgtr_collide: closer than `radius` on both world axes touches) never
    meet, on any heading of the road (every 1/128 turn of a quarter: the
    boxes are square, so a quarter turn is all of them)."""
    import math
    for k in range(33):
        th = k * math.pi / 64
        c, s = math.cos(th), math.sin(th)
        q = 0.0
        while q <= d0 + 2 * radius + 2:
            u = min(q / run, 1.0)
            lat = a + (t - a) * (1 - math.cos(math.pi * u)) / 2
            along = d0 - q
            if abs(along * c - lat * s) <= radius and abs(along * s + lat * c) <= radius:
                return False
            q += 0.25
    return True


def test_each_way_round_clears_the_stopped_cars_box_from_where_it_may_begin():
    """(int22) The kernel's tiers of the way round a stopped player's car
    (fgt_lines.asm fgtl_round_far): from FGT_LN_RLONG behind it the 64-texel
    swerve, from FGT_LN_RNEAR the 32-texel one, and (new) from FGT_LN_RTINY
    less half of how far across of it the car is already (from FGT_LN_RSIDE,
    to FGT_LN_RTA; straight behind it FGT_LN_RTINYS) the 16-texel one — a
    rival that stopped
    18 texels behind it and 8 across waited there for the race (the int21
    audit-1 A1-1). Read: the constants from the kernel's own source and the
    car's box from forge_gt.inc; at the nearest distance each tier begins
    from, for every start across from 0 to 13 texels (and up to FGT_LN_RSIDE
    the wrong way, straight behind: either side), the swerve to FGT_LN_SEP
    across never meets the stopped car's box; nor (new) the crossing to the
    other side behind it, from FGT_LN_RCROSS on the 64-texel swerve, from
    FGT_LN_RNEAR on the 32 and from FGT_LN_RCROSST on the 16, from up to 13
    texels the wrong side; and (int23) for a car AT REST, from
    FGT_LN_RSNAP the 8-texel swerve, on its own side or crossing behind it,
    from any start across up to 13 texels either way. (A model of the
    kernel's geometry; the races above are the evidence that the kernel
    drives it.)"""
    import lines_watch as LW
    radius = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["FGT_CAR_RADIUS"]
    sep = LW.asm_const("FGT_LN_SEP") / 16
    side, ta = LW.asm_const("FGT_LN_RSIDE") / 16, LW.asm_const("FGT_LN_RTA") / 16
    tiers = [(64, lambda a: LW.asm_const("FGT_LN_RLONG") / 256),
             (32, lambda a: LW.asm_const("FGT_LN_RNEAR") / 256),
             (16, lambda a: LW.asm_const("FGT_LN_RTINY") / 256 - min(a, ta) / 2 if a >= side
              else LW.asm_const("FGT_LN_RTINYS") / 256)]
    starts = [x / 2 for x in range(-int(2 * side) + 1, 27)]      # (a car FGT_LN_RSIDE across goes its own way)
    bad = [(run, a, round(from_(abs(a)), 2)) for run, from_ in tiers for a in starts
           if not _clears(from_(abs(a)), run, a, sep, radius)]
    # ...and the crossing (no way round on its own side: the other side,
    # behind it, from FGT_LN_RCROSS on the 64-texel swerve), from up to 13
    # texels the wrong side
    cross, near = LW.asm_const("FGT_LN_RCROSS") / 256, LW.asm_const("FGT_LN_RNEAR") / 256
    crosst = LW.asm_const("FGT_LN_RCROSST") / 256
    bad += [("cross", run, -a / 2, d) for run, d in ((64, cross), (32, near), (16, crosst)) for a in range(0, 27)
            if not _clears(d, run, -a / 2, sep, radius)]
    snap = LW.asm_const("FGT_LN_RSNAP") / 256
    bad += [("snap", 8, a / 2, snap) for a in range(-26, 27) if not _clears(snap, 8, a / 2, sep, radius)]
    bad += [("snap-cross", 8, -a / 2, snap) for a in range(0, 27) if not _clears(snap, 8, -a / 2, sep, radius)]
    assert not bad, f"(swerve, across, from) whose boxes meet: {bad}"
