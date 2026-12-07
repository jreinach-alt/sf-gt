"""forge_gt (SUPERFORGE GT) — the rubber band and the long tail.

The owner: "I'd like to adjust our balance to add some rubber-banding that's
common for this era so that one wrong move doesn't cost the race to where
you're driving dead for the next lap and a half. In this pass, I also want
to establish a longer tail to where the cars are bunched up at first but
drift apart as the race progresses."

runtime: about an hour (whole races: three with a scripted mistake, three
without, three for the target rows, two tails; and three short runs on the
grid). One emulator a test; run it alone or beside one other module.

What each test reads (CLAUDE.md "a test name is a contract"):

  * the table: the ROM's bytes (the fgt_stats blob at FGT_OFF_RB) against
    gen_game_data RUBBER_BAND; and on the emulator, with the player sat on
    the grid while the field drives away, every rival's eased pace (CF_TGTE,
    the speed the kernel holds it to) against its line's pace (CF_TGT) less
    the easing of its gap's band, worked out from those ROM bytes, at every
    station it reaches, on NORMAL and HARD;
  * MAX: the same run on a MAX level, every rival's CF_TGTE equal to its
    CF_TGT on every read (the gap changes nothing);
  * the recovery: whole races (tools/fgt/field_sweep.py, its own process)
    of the build meant to win the event — the class car at its ceiling on
    NORMAL, the career model's build on HARD — once clean and once with one
    scripted mistake on lap 1 (braked to rest, 2.5 s there): the
    mistake's own cost (lap 1 alone, the rivals parked, against the same lap
    clean: 3 to 5.5 s), the
    place the race ends in (US_RES_PLACE: 1);
  * the target rows, clean: the stock class car (sweep) 2nd on NORMAL — the
    leader's flag ahead of it — and the starting purse's build not winning
    on HARD (US_RES_PLACE);
  * the tail: with the player's car at rest far from the line all race (so
    far behind that every rival is in the band's last row) each rival's
    line crossings in race
    ticks: neighbour gaps at the end of lap 1 and at the flag, the flag's
    gaps larger, and each at least TAIL_PER_LAP of the race.

State cycles driven: a rival's gap from level to far ahead (every band, the
cap held) on the grid runs; a race lost and recovered.
"""
import re
import struct
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import builds as B  # noqa: E402
import fgt_drive as D  # noqa: E402
import field_sweep as FS  # noqa: E402
import field_design as FD  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import play  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

MISTAKE = 150              # ticks at rest after braking to rest: a spin on lap 1
MISTAKE_COST = (3.0, 5.5)  # what it must cost (s: lap 1 on an empty road, against the same lap clean)
TAIL_PER_LAP = 1.0         # each flag gap at least this % of the race (int8's
                           # 2 % a lap is the design's on raw pace; measured
                           # on the emulator, from a standing start)
SV_OPT, SV_LEVEL, SV_CHAMP, SV_MRUN = 51, 52, 71, 67
MAX = 2

# (event, hard): the events raced whole — two NORMAL, one HARD
RECOVERY = [(1, False), (6, False), (1, True)]


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def rb_rows() -> tuple:
    """The rubber band's rows as the ROM holds them: (NORMAL, HARD, the
    band's shift, and (int22) HARD's on an all-out circuit)."""
    eq = D.equates(D.GEN / "fgt_game.inc")
    n, off = eq["FGT_RB_N"], eq["FGT_OFF_RB"]
    rom = (SUPERFORGE / "build" / "forge_gt.sfc").read_bytes()
    smap = play.load_map()
    start = next(p["start"] for p in smap["globals"] if p["sym"] == "ES_R_FGT_STATS")
    blob = rom[start + off:start + off + 3 * n]
    return tuple(blob[:n]), tuple(blob[n:2 * n]), eq["FGT_RB_SHIFT"], tuple(blob[2 * n:])


def ease_of(pace: int, gap: int, laps_ahead: int, row, shift: int) -> int:
    """fgtl_pace's easing: the band's 256ths of the pace (hi * e + lo * e
    >> 8), the last band held, two laps ahead held; nothing behind."""
    if laps_ahead < 0 or gap < 0:
        return 0
    band = len(row) - 1 if laps_ahead >= 2 else min(gap >> shift, len(row) - 1)
    e = row[band]
    return (pace >> 8) * e + (((pace & 255) * e) >> 8)


def set_level(g, level: int):
    """The career's level in work RAM, as OPTIONS stores it, the level open
    (test_forge_gt_max_modes.set_level's rule)."""
    b = bytearray(g.sav())
    b[SV_CHAMP] = max(b[SV_CHAMP], level)
    if level >= MAX:
        b[SV_MRUN] = level << 4 | (len(CAT.EVENTS) - 1)
    b[SV_LEVEL] = level
    b[SV_OPT] = (b[SV_OPT] & ~play.OPT_HARD) | (play.OPT_HARD if level else 0)
    g.m.write_bytes(W, g.sym("US_SAV")["start"], bytes(b))


def sat_on_grid(event: int, level: int, seconds: int, each):
    """The player's car sits on the grid from the green (no pad: never
    rescued, never home) while the field drives away; `each(s, cars, prev)`
    every tick for `seconds`."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=500000, model=2, prog=11)
        set_level(s.g, level)
        s.g.enter_event(event)
        assert s.g.scene() == D.SCENE_RACE
        D.to_green(s)
        prev = s.g.cars()
        n = len(s.g.load_path(s.g.g8("US_TRACK")))
        for _ in range(seconds * 60):
            s.m.advance(1)
            cars = s.g.cars()
            each(s, cars, prev, n)
            prev = cars
        return s.g.cars()


# --- 1. the table ------------------------------------------------------------------
def test_the_rom_holds_each_difficultys_table():
    """The ROM's rows are the catalogue's (gen_game_data RUBBER_BAND), and
    the rules the record states hold for them: none in the first band (a
    rival level with the player or a waypoint ahead: close racing is the
    cars' own pace), never less easing further ahead, HARD
    milder than NORMAL in every band and at the cap, the cap under a quarter
    of the pace. (int22) And HARD's row on an all-out circuit (NEON HARBOR:
    until int22 none) milder than HARD's, and not none."""
    normal, hard, shift, allout = rb_rows()
    assert normal == CAT.RUBBER_BAND["NORMAL"] and hard == CAT.RUBBER_BAND["HARD"], (normal, hard)
    assert allout == CAT.RUBBER_BAND["HARD ALL-OUT"], allout
    assert shift == CAT.RB_SHIFT
    for row in (normal, hard, allout):
        assert row[0] == 0, row
        assert list(row) == sorted(row) and row[-1] < 64, row
    assert all(h <= nm for h, nm in zip(hard, normal)) and hard[-1] < normal[-1]
    assert all(a <= h for a, h in zip(allout, hard)) and 0 < allout[-1] < hard[-1]


@pytest.mark.parametrize("level,event", [(0, 0), (1, 0), (1, 3)], ids=["normal", "hard", "hard-neon-harbor"])
def test_each_rival_is_eased_by_its_gaps_band(level, event):
    """The player sits on the grid of ROOKIE CUP 1 for 40 s while the field
    drives away through every band to the cap. At every station a rival
    reaches (its CF_ST one on since the tick before, free of a pass) its
    eased pace CF_TGTE is its line's pace CF_TGT less the ROM table's easing
    for its gap the tick before (the waypoint the station's pace was worked
    out with; fgtl_pace runs before fgtl_wp). Every band of the row is met.
    (int22) And on HARD STREET CUP 1 (NEON HARBOR, the all-out circuit) by
    its own row, HARD ALL-OUT's."""
    rows = rb_rows()
    allout = CAT.EVENTS[event][1] in CAT.ALL_OUT_TRACKS
    row, shift = (rows[3] if allout else rows[level]), rows[2]
    bad, bands = [], set()

    def each(s, cars, prev, n):
        me = cars[0]
        for i in range(1, 6):
            c, p = cars[i], prev[i]
            if c["PASS"] or p["PASS"] or c["ST"] - p["ST"] != 1:
                continue                     # (one station on this tick, not the lap's edge)
            gap = (p["LAP"] - me["LAP"]) * n + p["WP"] - me["WP"]
            want = c["TGT"] - ease_of(c["TGT"], gap, p["LAP"] - me["LAP"], row, shift)
            bands.add(min(gap >> shift, len(row) - 1) if gap >= 0 else -1)
            if c["TGTE"] != want:
                bad.append((i, c["ST"], gap, c["TGT"], c["TGTE"], want))

    sat_on_grid(event, level, 40, each)
    assert not bad, f"{len(bad)} stations off the table: {bad[:6]}"
    assert set(range(len(row))) <= bands, f"bands met {sorted(bands)}"


def test_max_has_no_rubber_band():
    """On MAX the same run: rivals far ahead of a player sat on the grid, and
    on every read every rival's CF_TGTE is its CF_TGT — its pace is the
    line's whatever the gap (pure challenge, the owner's MAX)."""
    eased, far = [], [0]

    def each(s, cars, prev, n):
        me = cars[0]
        for i in range(1, 6):
            c = cars[i]
            far[0] = max(far[0], (c["LAP"] - me["LAP"]) * n + c["WP"] - me["WP"])
            if c["TGTE"] != c["TGT"]:
                eased.append((i, c["ST"], c["TGT"], c["TGTE"]))

    sat_on_grid(0, MAX, 30, each)
    assert far[0] >= (CAT.RB_N - 1) << CAT.RB_SHIFT, f"the field never got away ({far[0]} waypoints)"
    assert not eased, f"a rival eased on MAX: {eased[:5]}"


# --- 2. whole races ----------------------------------------------------------------
@lru_cache(maxsize=None)
def race(event: int, model: int, parts: tuple, driver: str, hard: bool, mistake: int = 0,
         solo: bool = False) -> dict:
    """A whole race (tools/fgt/field_sweep.py --laps, its own process): the
    player's place, its lap times, each rival's flag against the player's.
    `solo`: the rivals parked away at the green and only lap 1 run (an empty
    road: the mistake's own cost)."""
    cmd = [sys.executable, str(SUPERFORGE / "tools" / "fgt" / "field_sweep.py"), str(event), "--laps",
           "--driver", driver, "--car", str(model), "--parts", ",".join(str(p) for p in parts)]
    if hard:
        cmd.append("--hard")
    if mistake:
        cmd += ["--mistake", str(mistake)]
    if solo:
        cmd += ["--solo", "--stop-laps", "1"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600, cwd=SUPERFORGE)
    assert r.returncode == 0, f"field_sweep failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    out = r.stdout
    head = [ln for ln in out.splitlines() if ln.startswith("event ")][-1]
    laps0 = [ln for ln in out.splitlines() if ln.strip().startswith(f"laps {event} 0 ")][-1].split()[3:]
    flag = ([ln for ln in out.splitlines() if ln.strip().startswith("flag ")] or ["flag e"])[-1].split()[2:]
    spin = [ln for ln in out.splitlines() if ln.strip().startswith("mistake ")]
    print(out)
    return {"place": int(head.split("place ")[1].split()[0]), "laps": [float(x) for x in laps0],
            "flag": flag, "spin": spin[-1] if spin else ""}


def winner_build(event: int, hard: bool) -> tuple:
    """The build meant to win: the class car at its ceiling (NORMAL), the
    career model's build (HARD); by its quickest bracket driver."""
    model, parts = B.plausible(event) if hard else (B.CLASS_CAR[event], B.ceiling(B.CLASS_CAR[event]))
    driver = FD.player(FD.load_laps(), CAT.EVENTS[event][1], model, parts)[1]
    return model, tuple(parts), driver


@pytest.mark.parametrize("event,hard", RECOVERY, ids=[D.event_id(e, None, 'hard' if h else 'normal') for e, h in RECOVERY])
def test_the_scripted_mistake_costs_three_to_five_seconds(event, hard):
    """The mistake the recovery test makes is a realistic one: on an empty
    road (the rivals parked away at the green), the same build and driver,
    lap 1 with the mistake (braked to rest half-way round, MISTAKE ticks
    there) takes 3 to 5.5 s longer than without (the race ticks of lap 1,
    each crossing of the line). On an empty road, because in the race the
    clean lap's own traffic moves with the rubber band."""
    model, parts, driver = winner_build(event, hard)
    clean = race(event, model, parts, driver, hard, solo=True)
    spun = race(event, model, parts, driver, hard, MISTAKE, solo=True)
    cost = spun["laps"][0] - clean["laps"][0]
    print(f"event {event} hard {hard}: lap 1 alone {clean['laps'][0]:.2f} s, with the mistake "
          f"{spun['laps'][0]:.2f} s: +{cost:.2f} s ({spun['spin']})")
    assert "(done)" in spun["spin"], spun["spin"]
    assert MISTAKE_COST[0] <= cost <= MISTAKE_COST[1], f"the mistake cost {cost:.2f} s"


@pytest.mark.parametrize("event,hard", RECOVERY, ids=[D.event_id(e, None, 'hard' if h else 'normal') for e, h in RECOVERY])
def test_one_mistake_on_lap_one_does_not_cost_the_race(event, hard):
    """The owner: "one wrong move doesn't cost the race". The build meant to
    win the event, raced whole clean and with one mistake on lap 1 (braked
    to rest half-way round, MISTAKE ticks there; its cost alone the test
    above's): the race is won (US_RES_PLACE 1), clean and with the
    mistake."""
    model, parts, driver = winner_build(event, hard)
    clean = race(event, model, parts, driver, hard)
    spun = race(event, model, parts, driver, hard, MISTAKE)
    print(f"event {event} hard {hard} {B.describe(model, parts)} {driver}: clean {clean['place']} "
          f"{clean['flag']} laps {clean['laps']}, mistake {spun['place']} {spun['flag']} laps {spun['laps']} "
          f"({spun['spin']})")
    assert "(done)" in spun["spin"], spun["spin"]
    assert clean["place"] == 1, f"clean: place {clean['place']} {clean['flag']}"
    assert spun["place"] == 1, f"after the mistake: place {spun['place']} {spun['flag']}"


@pytest.mark.parametrize("event,hard", RECOVERY, ids=[D.event_id(e, None, 'hard' if h else 'normal') for e, h in RECOVERY])
def test_the_target_rows_hold_without_a_mistake(event, hard):
    """Rubber-banding must not let a slower build win. Clean races: on NORMAL
    the stock class car (sweep, no parts) is 2nd with the leader's flag
    ahead of it — the leader pulls away from a player who stays behind; on
    HARD the starting purse's build (builds.purse) by its quickest bracket
    driver does not win."""
    if hard:
        model, parts = B.purse()
        driver = FD.player(FD.load_laps(), CAT.EVENTS[event][1], model, parts)[1]
        r = race(event, model, tuple(parts), driver, True)
        print(f"HARD event {event}: the purse's {B.describe(model, parts)} {driver}: {r['place']} {r['flag']}")
        assert r["place"] >= 2, f"the starting purse won HARD event {event} ({r['flag']})"
    else:
        r = race(event, B.CLASS_CAR[event], (), "sweep", False)
        print(f"NORMAL event {event}: the stock car (sweep): {r['place']} {r['flag']}")
        assert r["place"] == 2, f"the stock car finished {r['place']} ({r['flag']})"
        assert r["flag"][4] != "-" and float(r["flag"][4]) > 0, f"the leader was not ahead ({r['flag']})"


# --- 3. the long tail ---------------------------------------------------------------
def crossings(event: int, seconds_cap: int = 900) -> tuple:
    """Every rival's line crossings with the player far behind all race: at
    the green its car is put at rest at the point of the world furthest from
    the line (field_sweep._far_from; on the grid it is a car in the rivals'
    way, and they queue behind it at the end of lap 1) and never moves —
    never home and on lap 0, so every rival is in the band's last row.
    Keyed by the lap each crossing BEGINS (CF_LAP's new value: 2 is the end
    of lap 1, laps + 1 the flag — the pole car may start on the line, so a
    crossing count is not a lap). Returns (laps, {car: {lap: race tick}})."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=500000, model=B.CLASS_CAR[event], prog=11)
        s.g.enter_event(event)
        nlaps = s.g.g8("US_LAPS")
        path = s.g.load_path(s.g.g8("US_TRACK"))
        D.to_green(s)
        _clear, px, py = FS._far_from(path)
        base, f = s.at("US_CARS", "race"), {name: i * 12 for i, name in enumerate(play.FIELDS)}
        for name, v in (("X", px), ("OX", px), ("Y", py), ("OY", py), ("SPD", 0), ("SPF", 0)):
            s.m.write_bytes(W, base + f[name], struct.pack("<H", v))
        seen = [c["LAP"] for c in s.g.cars()]
        crossed = {i: {} for i in range(1, 6)}
        for _ in range(seconds_cap * 30):
            s.m.advance(2)
            now = s.g.race("US_TICKS")
            for i, c in enumerate(s.g.cars()[1:], start=1):
                if c["LAP"] != seen[i]:
                    seen[i] = c["LAP"]
                    crossed[i][c["LAP"]] = now
            if all(nlaps + 1 in v for v in crossed.values()):
                break
        me = s.g.cars()[0]
        assert me["PLACE"] == 0 and me["LAP"] == 0, f"the player's car moved on: {me['PLACE']} {me['LAP']}"
        return nlaps, crossed


@pytest.mark.parametrize("event", [1, 6], ids=D.event_id)     # (int21: PRO TROPHY 1 on SUNSET BAY's revisit; new tracks: on RUNWAY 27)
def test_the_field_starts_bunched_and_strings_out(event):
    """The owner: "the cars are bunched up at first but drift apart as the
    race progresses". The player far behind (the rubber band the same for
    every rival, so the spread is the field's own); each rival's crossing of the line at the
    end of lap 1 and at its flag, in race ticks: in the order they cross,
    every neighbour gap at the flag is larger than it was at the end of lap
    1, and at least TAIL_PER_LAP % of the race of the car behind (from the
    end of lap 1 to its flag, per lap)."""
    nlaps, crossed = crossings(event)
    assert all(nlaps + 1 in v and 2 in v for v in crossed.values()), f"not every rival home: {crossed}"

    def at(lap):
        t = {i: v[lap] for i, v in crossed.items()}
        return sorted(t, key=t.get), t

    o1, t1 = at(2)
    of, tf = at(nlaps + 1)
    g1 = {(a, b): (t1[b] - t1[a]) / 60 for a, b in zip(o1, o1[1:])}
    # a lap of the car behind, from the end of lap 1 to its flag
    gf = [((a, b), (tf[b] - tf[a]) / 60, (tf[b] - t1[b]) / 60 / (nlaps - 1)) for a, b in zip(of, of[1:])]
    print(f"event {event}: lap 1 {o1} {[round(v, 2) for v in g1.values()]}; flag {of} "
          f"{[round(g, 2) for _p, g, _r in gf]} (% of a lap a lap: "
          f"{[round(100 * g / lap / nlaps, 2) for _p, g, lap in gf]})")
    for pair, gap, lap in gf:
        assert 100 * gap / (lap * nlaps) >= TAIL_PER_LAP, f"{pair}: {gap:.2f} s at the flag, laps of {lap:.1f} s"
        if pair in g1:
            assert gap > g1[pair], f"{pair}: {gap:.2f} s at the flag, {g1[pair]:.2f} s after lap 1"
