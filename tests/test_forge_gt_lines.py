"""forge_gt (SUPERFORGE GT) — rivals that follow baked lines, every circuit.

runtime: about twenty minutes (a race start on each of the six circuits,
three short races, a knock on a straight and in a bend, two races forked
once per console region).

On every circuit the build bakes three lines and two lanes, each with its
own speed profile (tools/fgt/lines_bake.py), and the rivals FOLLOW them
(engine/features/fgt_race/fgt_lines.asm): a station and a fraction of one,
the line, an offset from it that a baked S-curve takes back to nothing, and
passes made by moving onto another line. What these tests read, and why it
is the output:

  * the lines on the circuit's own floor — the map and surface table the ROM
    includes, with any surface patch counted as the grass it was drawn as —
    at the points the ROM's own bytes put them (tools/fgt/lines_model.py
    repeats the kernel's geometry from the blobs, not from the bake);
  * every rival's world position, every tick, against that point for its
    station, fraction, line and offset, and the floor under it;
  * where each rival is across the road from the green until it is on its
    line (the start maneuver), and the pairs' boxes then;
  * a rival the player shoves off its line: its offset, heading and speed
    tick by tick;
  * the order of the rivals along the lap (passes), their boxes (contact)
    and the floor under them while it changes;
  * every car's whole state, tick by tick, on an NTSC and a PAL console.
"""
import json
import math
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session  # noqa: E402

BAKED_EVENT = 5          # STREET CUP 3: GRAND CIRCUIT
FIRST_EVENT = {0: 0, 1: 1, 4: 2, 2: 3, 3: 4, 5: 5}   # a circuit -> its first event
NL = 3                   # real lines; 3, 4 the lanes
MERGE = 4                # fgt_lines.inc FGT_LN_MERGE (asserted below)
RADIUS = 9               # forge_gt.inc FGT_CAR_RADIUS: boxes this near touch


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def s16(v):
    return v - 65536 if v >= 32768 else v


def model():
    import lines_model as LM
    d = LM.Data(D.ASSETS, D.GEN / "fgt_lines.inc")
    assert d.eq["FGT_LN_MERGE"] == MERGE and d.eq["FGT_LN_NL"] == NL
    return d


class Floor:
    """The ROM's floor under a world texel (the packed world and surface
    table), with a surface patch's tiles (ids past the converter's own count:
    art/fgt/tracks/surface_patches.py) counted as the grass they were drawn as."""

    def __init__(self, track):
        self.world = (D.ASSETS / "fgt_world.bin").read_bytes()[track * 0x40000:(track + 1) * 0x40000]
        self.surf = (D.ASSETS / "fgt_surfaces.bin").read_bytes()[track * 256:(track + 1) * 256]
        rep = json.loads((SUPERFORGE / "art" / "fgt" / "tracks" / "tracks_report.json").read_text())
        self.real = rep[str(track)]["tiles_after"]

    def bad(self, x, y) -> bool:
        tile = self.world[((y % 4096) >> 3) * 512 + ((x % 4096) >> 3)]
        s = 2 if tile >= self.real else self.surf[tile]
        return 2 <= s <= 4


# ---------------------------------------------------------------------------
def test_every_line_and_lane_is_on_the_tarmac_with_a_margin():
    """On all six circuits, every line and both lanes as the ROM's bytes put
    them (each station's centre, right of travel and offset, interpolated as
    the kernel does, sixteen points a station) and six texels either side:
    on road, kerb, start or pit — never grass, sand or a wall — with every
    surface patch counted as the grass it was drawn as. And each line is
    smooth: it never drifts across the road faster than 0.12 texel a texel
    of centre line (7 degrees)."""
    d = model()
    for t in range(6):
        tr = d.track(t)
        fl = Floor(t)
        for line in range(NL + 2):
            bad = tot = 0
            where = []
            for i in range(tr.S):
                for sf in range(0, 4096, 256):
                    for lat in (-6 * 256, 0, 6 * 256):
                        x, _fx, y, _fy = tr.point(line, i, sf, lat)
                        tot += 1
                        if fl.bad(x, y):
                            bad += 1
                            where.append(i)
            assert tot > 25000 and bad == 0, \
                f"track {t} line {line}: {bad} of {tot} samples off the tarmac, at stations {where[:8]}"
            drift = max(abs(tr.D(line, i + 1) - tr.D(line, i)) for i in range(tr.S)) / 4.0 / 16.0
            assert drift < 0.12, f"track {t} line {line}: crosses the road at {drift:.3f} texel a texel"


def test_an_inside_line_is_slower_through_a_fast_bend_than_the_centre_line_was():
    """The old record's §8 limit: a rival holding the inside took the CENTRE
    line's advised speed through a tighter radius and ran wide onto the
    grass. Each baked line's speed comes from its own radius: on every
    circuit, through every bend long and gentle enough to measure, in the
    blob's bytes, the INSIDE line's speed (in its own texels a tick: the code
    times its length per centre station) is no more than the reference
    car's limit for the inside line's radius, and below the centre line's
    advised speed there. (Thirty bends or more, on four circuits or more.)"""
    import lines_bake as LB
    d = model()
    checked = {}
    for t in range(6):
        tr = d.track(t)
        cl = LB.TG.from_def(LB.track_defs.TRACKS[t])
        vcen = LB.TG.speed_profile(cl, LB.A_LAT, LB.A_BRAKE)
        n = 0
        for a, e, sgn in LB.bends(cl):
            mid = ((a + e) // 2) % cl.n
            st = int(round(cl.s[mid] / (cl.length / tr.S))) % tr.S
            r_c = 1.0 / abs(cl.k[mid])
            if r_c > 250 or (e - a) * cl.ds < 100:
                continue                                 # (a chicane's flicks: no room)
            inside = tr.D(0, st) / 4.0 * sgn             # INSIDE, texels toward the bend's inside
            if inside < 6:
                continue                                 # (held off a narrow floor there)
            r_line = r_c - inside
            v_phys = tr.code(0, st // 2) / 32.0 * (r_line / r_c)
            assert v_phys <= math.sqrt(LB.A_LAT * r_line) + 0.05, \
                f"track {t} bend R {r_c:.0f}: the inside line runs {v_phys:.2f} texels a tick, " \
                f"its limit is {math.sqrt(LB.A_LAT * r_line):.2f}"
            assert v_phys < vcen[mid] - 0.05, \
                f"track {t} bend R {r_c:.0f}: the inside line ({v_phys:.2f}) is not slower " \
                f"than the centre line ({vcen[mid]:.2f})"
            n += 1
        checked[t] = n
    # (RED MESA's and SAKURA RING's bends are all wider than R 250 or held
    # off a narrow floor: nothing there to measure)
    assert sum(checked.values()) >= 30 and sum(1 for v in checked.values() if v) >= 4, \
        f"bends checked: {checked}"


def race_start(t: int, seconds: float, driver: bool) -> dict:
    """`seconds` from the green on circuit t's first event, the sweep's
    driver in the pack (`driver`) or the player at rest on its grid slot:
    per tick, every rival's fields and the point its station, line and
    offset say."""
    import field_sweep as FS
    ev = FIRST_EVENT[t]
    tr = model().track(t)
    rows = []
    with Session() as s:
        D.on_grid(s, event=ev, model=FS.CLASS_CAR[ev], settle=1)
        assert s.u8("US_TRACK") == t
        path = s.g.load_path(t)
        state = {"side": 0, "hold": 0, "flip": 0}
        grid = s.g.cars()
        while s.g.race("US_PHASE") == 0:
            s.m.advance(1)
        for _ in range(int(seconds * 60)):
            pad = FS.pad_for(s.g, s.g.cars(), path, state)[0] if driver else {}
            s.m.advance(1, pad1=pad)
            cars = s.g.cars()
            rows.append([(c, tr.point(c["LN"], c["ST"], c["SF"], c["LAT"])) for c in cars[1:]])
    return {"tr": tr, "rows": rows, "grid": grid}


@pytest.fixture(scope="module")
def starts():
    """Twelve seconds from the green on every circuit, the sweep's driver in
    the pack."""
    return {t: race_start(t, 12, True) for t in sorted(FIRST_EVENT)}


@pytest.fixture(scope="module")
def clean_starts():
    """Twenty seconds from the green on every circuit, the player at rest on
    its grid slot (behind the field): the rivals' own start."""
    return {t: race_start(t, 20, False) for t in sorted(FIRST_EVENT)}


def test_rivals_drive_exactly_where_their_lines_are(starts):
    """On all six circuits, twelve seconds from the green with the sweep's
    driver in the pack: every tick, every rival's world position (whole
    texels and fraction) is the point the blobs' bytes give for its station,
    fraction, line and offset — the kernel's arithmetic repeated in Python
    from the ROM's data (within a texel on a tick a contact pushed it, after
    the kernel placed it). On its line or lane it is on the road: the floor
    under it is never grass, sand or a wall."""
    for t, r in starts.items():
        fl = Floor(t)
        exact = pushed = online = 0
        for row in r["rows"]:
            for c, want in row:
                got = (c["X"], c["FX"], c["Y"], c["FY"])
                if got == want:
                    exact += 1
                else:
                    assert c["HIT"] > 0 and abs(got[0] - want[0]) <= 1 and abs(got[2] - want[2]) <= 1, \
                        f"track {t}: a rival at station {c['ST']} line {c['LN']} offset {s16(c['LAT'])}: " \
                        f"at {got}, its line says {want}"
                    pushed += 1
                if c["LAT"] == 0 and c["HIT"] == 0:
                    online += 1
                    assert not fl.bad(c["X"], c["Y"]), \
                        f"track {t}: a rival on its line at ({c['X']}, {c['Y']}) is off the tarmac"
        n = 5 * len(r["rows"])
        assert exact > 0.85 * n and online > 0.5 * n, (t, exact, pushed, online)


def across(tr, c) -> float:
    """where a rival is across the road: texels right of the kernel's centre
    at its station (the right of travel there)."""
    px, py = tr.centre(c["ST"])
    nx, ny = tr.normal(c["ST"])
    dx = ((c["X"] * 16 + (c["FX"] >> 4) - px + 32768) % 65536) - 32768
    dy = ((c["Y"] * 16 + (c["FY"] >> 4) - py + 32768) % 65536) - 32768
    return (dx * nx + dy * ny) / 256.0 / 16.0


def test_the_field_leaves_the_grid_on_its_lanes_and_takes_its_lines_in_turn(clean_starts):
    """The start maneuver (the owner: the field should not cross the road at
    the green). On all six circuits, the player at rest behind the field:
    every rival drives straight off its grid slot on its column's lane — none
    more than two texels across the road from where it started until it is
    FGT_LN_MERGE stations past the line — and then takes its own line, one
    at a time as its strip of road is clear (a car with another level with
    it or just ahead on that strip drops back behind it first): every rival
    is on its own line (CF_LN its home, nothing off it) within twenty
    seconds, and no two rivals' boxes touch on the way."""
    for t, r in clean_starts.items():
        tr = r["tr"]
        grid = r["grid"]
        lat0 = {i: None for i in range(1, 6)}
        home_at = {}
        for k, row in enumerate(r["rows"]):
            for i, (c, _want) in enumerate(row, start=1):
                a = across(tr, c)
                if lat0[i] is None:
                    lat0[i] = a
                if c["ST"] >= tr.S // 2 or c["ST"] < MERGE:
                    assert abs(a - lat0[i]) <= 2.0, \
                        f"track {t}: rival {i} moved {a - lat0[i]:+.1f} texels across the road " \
                        f"before it was past the line (station {c['ST']})"
                if i not in home_at and c["LN"] == grid[i]["HOME"] and c["LAT"] == 0 and c["MK"] == 0:
                    home_at[i] = k
            for i in range(5):
                for j in range(i + 1, 5):
                    a, b = row[i][0], row[j][0]
                    assert not (abs(((a["X"] - b["X"] + 2048) % 4096) - 2048) <= RADIUS
                                and abs(((a["Y"] - b["Y"] + 2048) % 4096) - 2048) <= RADIUS), \
                        f"track {t}: rivals {i + 1} and {j + 1} touched at tick {k} of the start"
        assert sorted(home_at) == [1, 2, 3, 4, 5], \
            f"track {t}: rivals still not on their own lines after twenty seconds: " \
            f"{sorted(set(range(1, 6)) - set(home_at))}"


@pytest.fixture(scope="module")
def knocks():
    import lines_watch as LW
    return {w: LW.knock(BAKED_EVENT, w) for w in ("straight", "bend")}


@pytest.mark.parametrize("where", ["straight", "bend"])
def test_a_rival_shoved_off_its_line_eases_back_and_keeps_its_speed(knocks, where):
    """The owner: "a car knocked off course needs to continue to accelerate
    forward and nudge its way back into its line, it shouldn't make hard
    unnatural turns." The player is put alongside rival 1 (the field's
    slowest, on the WIDE line: the car a player catches) on GRAND CIRCUIT's
    back straight, and in its R 200 right-hander, and steers into it until
    the contact has pushed it (or for four seconds). From the tick
    the rival is free: it is back on its line within six seconds; its heading
    never moves against its line's by more than a degree in a tick (the
    rejoin's S-curve, not a steer), its offset never crosses the road faster
    than 0.16 texel a texel of travel (the FIRM curve's steepest is 0.13), it
    is never more than eight degrees off its line's (the FIRM curve's
    steepest is atan 0.13, 7.4 degrees), and never turns in a tick more than
    a degree beyond what its line itself turns there; and its speed never
    falls while it is under its pace and on the road (it keeps accelerating;
    it only slows where its line's pace does, or where grass drags it as it
    drags every car)."""
    k = knocks[where]
    assert k["pushed"], f"{where}: the player never moved the rival"
    assert k["max_lat"] >= 2.0, f"{where}: the push moved it only {k['max_lat']:.2f} texels"
    assert k["ticks_to_line"] is not None and k["ticks_to_line"] < 360, \
        f"{where}: not back on its line ({k['ticks_to_line']})"
    assert k["max_slope"] <= 0.16, f"{where}: crossed the road at {k['max_slope']:.3f} texel a texel"
    assert k["max_off_line_step_deg"] <= 1.0, f"{where}: a {k['max_off_line_step_deg']:.2f} degree jerk"
    assert k["max_off_line_deg"] <= 8.0, f"{where}: {k['max_off_line_deg']:.2f} degrees off its line"
    assert k["max_turn_deg"] <= k["max_line_turn_deg"] + 1.0, \
        f"{where}: turned {k['max_turn_deg']:.2f} degrees in a tick (its line {k['max_line_turn_deg']:.2f})"
    assert not k["unasked_drops"], f"{where}: slowed under its pace: {k['unasked_drops'][:5]}"


def test_passes_are_made_on_another_line_without_touching():
    """The player parked off the circuit (field_sweep.py --parked), GRAND
    FINAL's pole car is made slow (its top speed cut to 3.5 texels a tick at
    the green) so the field behind must get by it. Every rival that does —
    an order change along the lap that holds two seconds — passes without
    the two cars' boxes ever overlapping (fgtr_collide's own test) from ten
    seconds before to two after, and without either on grass, sand or a wall
    then; the kernel counts its own passes (US_PASSN, each counted when the
    passer is back on its line), at least two; and no two rivals touch at
    all."""
    import lines_watch as LW
    r = LW.watch(11, "parked", laps=1, slow_car=5, slow_top=3 * 256 + 128, pass_window=True)
    assert len(r["passes"]) >= 3, f"only {len(r['passes'])} changes of order"
    assert r["passn"] >= 2, f"only {r['passn']} passes made on another line"
    assert r["touch_rr"] == 0, f"rivals touched for {r['touch_rr']} ticks"
    for p in r["passes"]:
        assert not p["touched"], f"pass {p}: the two cars touched"
        assert not p["offroad"], f"pass {p}: off the road"


@pytest.fixture(scope="module")
def regions():
    out = {}
    for region in ("ntsc", "pal"):
        env = dict(os.environ, SF_REGION=region)
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_lines_probe.py")],
                           cwd=SUPERFORGE, env=env, capture_output=True, text=True)
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTLN ")]
        assert r.returncode == 0 and line, f"{region} probe failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
        out[region] = json.loads(line[-1][6:])
    return out


def test_a_race_is_tick_for_tick_the_same_on_either_console(regions):
    """The followers' rules are the tick's, not the frame's (a pass or a
    merge is looked at on the car's turn of the race tick count): every
    car's whole state (but CF_PROG, measured on a different tick of a PAL
    two-tick frame by design), the pass count, at every race tick both
    consoles ended a frame on, over fifteen seconds of STREET CUP 3 and of
    ROOKIE CUP 1 with the player driving into the pack — identical."""
    for ev in ("5", "0"):
        n, p = regions["ntsc"]["races"][ev]["ticks"], regions["pal"]["races"][ev]["ticks"]
        common = sorted(set(n) & set(p), key=int)
        assert len(common) > 600, f"event {ev}: only {len(common)} ticks in common"
        bad = [t for t in common if n[t] != p[t]]
        assert not bad, f"event {ev}: the consoles' races differ from tick {bad[0]} on " \
                        f"({len(bad)} of {len(common)})"
        assert regions["ntsc"]["races"][ev]["contacts"] > 0, \
            f"event {ev}: the player never touched a rival: the bump path was not driven"
