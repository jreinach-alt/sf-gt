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
# (int21) The passing tests keyed to the GRAND FINAL (event 11) were written
# for its field on GRAND CIRCUIT's first visit (layout 5); the revisits moved
# the event to GRAND CIRCUIT reversed (layout 11), and those tests raced that
# floor by accident. They race the first visit's floor again (the event's
# field and laps, its track byte patched: lines_watch.LAYOUT / FGT_LAYOUT;
# int22: and its field, the one a career raced there — lines_watch.FIELD_ON);
# the reversed layout has passing checks of its own below (the genuinely-
# quicker test's reversed swap case, ...[e11-...-revisit-4laps-swap], and
# test_the_grand_finals_designed_passes_are_made_on_grand_circuit_reversed).
GF = 11                  # the GRAND FINAL
GF_FLOOR = 5             # ...on GRAND CIRCUIT's first visit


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
    table), with a surface patch's tiles (ids from the converter's PATCH_FIRST:
    art/fgt/tracks/surface_patches.py) counted as the grass they were drawn as."""

    def __init__(self, track):
        self.world = (D.ASSETS / f"fgt_track{track}_map.bin").read_bytes()
        self.surf = (D.ASSETS / "fgt_surfaces.bin").read_bytes()[track * 256:(track + 1) * 256]
        # the converter's own tile count for THIS build (fgt_trackN_meta.inc,
        # written beside the map by tracks_convert.py), not the committed
        # tracks_report.json: that file is rewritten only when every circuit
        # is rebuilt (art/fgt/tracks/build_all.py with no ids), so a circuit
        # re-rendered on its own leaves it stale — phase 2's SAKURA RING: 211
        # tiles, the report 198, so its start line and grid boxes (tiles
        # 198..207, start and road) read as grass here
        # (int12) ...and the patch tiles are PATCH_FIRST..TILES_USED-1:
        # TILES_USED counts them, so `tile >= TILES_USED` (int11 and before)
        # counted none of GRAND CIRCUIT's 383 patch cells as grass
        self.real = D.equates(D.ASSETS / f"fgt_track{track}_meta.inc")[f"FGT_TRACK{track}_PATCH_FIRST"]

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
            # (int9: through NEON HARBOR's split a line follows its branch,
            # which bends out at the slope 1/3 — the drift is across the
            # branch's own road, the line's offset less the branch's)
            drift = max(abs((tr.D(line, i + 1) - tr.br(line, i + 1)) - (tr.D(line, i) - tr.br(line, i)))
                        for i in range(tr.S)) / 4.0 / 16.0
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
    import lines_watch as LW
    rows = []
    contacts = []           # (frame, i, j): the kernel's own contact hold (LW.kernel_contacts)
    with Session() as s:
        D.on_grid(s, event=ev, model=FS.CLASS_CAR[ev], settle=1)
        assert s.u8("US_TRACK") == t
        path = s.g.load_path(t)
        state = {"side": 0, "hold": 0, "flip": 0}
        grid = s.g.cars()
        while s.g.race("US_PHASE") == 0:
            s.m.advance(1)
        prev, tick = s.g.cars(), s.g.race("US_TICKS")
        for k in range(int(seconds * 60)):
            pad = FS.pad_for(s.g, s.g.cars(), path, state)[0] if driver else {}
            s.m.advance(1, pad1=pad)
            cars = s.g.cars()
            now = s.g.race("US_TICKS")
            contacts.extend((k, i, j) for i, j in LW.kernel_contacts(prev, cars, now - tick))
            prev, tick = cars, now
            rows.append([(c, tr.point(c["LN"], c["ST"], c["SF"], c["LAT"])) for c in cars[1:]])
    return {"tr": tr, "rows": rows, "grid": grid, "contacts": contacts}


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


def merges_onto_taken_strips(r: dict) -> list:
    """Each move a rival makes from its lane across to its line, and the
    other rivals in that line's strip then — level with it or up to two
    stations either way (fgtl_clearm's window), nearer than FGT_LN_SEP less
    a texel across the road as the kernel reads where a car is (its line's
    offset at its station and its own offset from it). A nudge (the line
    already in the car's own strip) is not a crossing."""
    import lines_watch as LW
    tr, out = r["tr"], []
    for k in range(1, len(r["rows"])):
        cars = [None] + [c for c, _w in r["rows"][k]]
        prev = [None] + [c for c, _w in r["rows"][k - 1]]
        for i in range(1, 6):
            c, q = cars[i], prev[i]
            if q["LN"] >= NL and c["LN"] < NL \
                    and abs(LW.across16(q) - LW.line16(tr, c["LN"], q)) >= LW.SEP:
                u = LW.unclear(tr, cars, i, c["LN"], 2, 2)
                if u:
                    out.append((k, i, c["LN"], u))
    return out


def test_the_field_leaves_the_grid_on_its_lanes_and_takes_its_lines_in_turn(clean_starts, starts):
    """The start maneuver (the owner: the field should not cross the road at
    the green). On all six circuits, the player at rest behind the field:
    every rival drives straight off its grid slot on its column's lane — none
    more than two texels across the road from where it started until it is
    FGT_LN_MERGE stations past the line — and then takes its own line, one
    at a time as its strip of road is clear (a car with another level with
    it or just ahead on that strip drops back behind it first): every rival
    is on its own line (CF_LN its home, nothing off it) within twenty
    seconds, and no two rivals touch on the way — read from the kernel's own
    contact hold (every rival's CF_HIT, which fgtl_bump re-arms on each tick
    fgtr_collide finds it touching a car: lines_watch.kernel_contacts), not
    from the boxes at the frame's end, which fgtr_collide has pushed apart
    by then (audit-1 A1-3)."""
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
        assert not r["contacts"], \
            f"track {t}: rivals touched in the start (frame, rival, other; 0 the player): {r['contacts'][:8]}"
        assert sorted(home_at) == [1, 2, 3, 4, 5], \
            f"track {t}: rivals still not on their own lines after twenty seconds: " \
            f"{sorted(set(range(1, 6)) - set(home_at))}"
    # every crossing from a lane to a line begins with that line's strip clear
    # of the rivals level with it — with the player at rest behind the field,
    # and with the sweep's driver in the pack (whose shoves bunch the field:
    # there a merge without its clear check takes a strip with a car two
    # stations ahead on it)
    for name, runs in (("the player at rest", clean_starts), ("the sweep's driver in the pack", starts)):
        for t, r in runs.items():
            bad = merges_onto_taken_strips(r)
            assert not bad, f"track {t}, {name}: a rival left its lane for a line whose strip was taken " \
                            f"(frame, rival, line, [(rival, stations ahead, texels across)]): {bad[:4]}"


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


PUSH_EVENTS = (5, 0, 1, 3)     # GRAND CIRCUIT, SUNSET BAY, PINE RIDGE, NEON HARBOR


@pytest.fixture(scope="module")
def pushes():
    import lines_watch as LW
    return {ev: LW.push_max(ev) for ev in PUSH_EVENTS}


def test_a_rival_pushed_as_far_as_a_push_goes_rejoins_without_a_jump(pushes):
    """Audit-1 A1-0: a rival pushed more than 32 texels off its line jumped
    64 texels across the road when its rejoin began (the maneuver's offset,
    a 16-bit signed product, overflowed). On four circuits, the player parked
    off the circuit, the slowest rival (WIDE) and the pole car (INSIDE) are
    each put where a push toward either side leaves a car at the most — its
    offset from the centre line a sixteenth inside FGT_LN_ROOM, so up to 40
    texels off its own line (fgtl_bump's bound), with the contact hold a push
    leaves. Every tick from there until it is back on its line, read from its
    world position (CAR_X/FX, CAR_Y/FY) and CF_LAT: over any three ticks it
    never moves across the road more than 0.16 of a texel a texel of its run
    (the FIRM curve's steepest is 0.13), nor 0.30 in one (a tick's step of
    the curve table is up to twice its mean: 0.257 at the true maximum push,
    audit-2 A2-4), its world position never steps more than a texel beyond its speed
    in a tick (a jump is tens of texels), and it is back on its line within
    six seconds."""
    deepest = 0.0
    for ev, res in pushes.items():
        assert len(res) == 4, f"event {ev}: {len(res)} pushes"
        for p in res:
            tr = p["trace"]
            assert abs(p["lat0"]) >= 15.0, f"event {ev} car {p['car']}: placed only {p['lat0']:.1f} off its line"
            deepest = max(deepest, abs(tr[0]["lat"]))
            for k3 in range(3, len(tr)):
                # over three ticks (audit-2 A2-4: one tick's step of the curve
                # table at the true maximum push reaches 0.257 a texel run; over
                # three the rejoin is 0.157 at most, the FIRM curve 0.13)
                run3 = sum(max(tr[k]["spd"], 64) / 256.0 for k in range(k3 - 2, k3 + 1))
                dl3 = abs(tr[k3]["lat"] - tr[k3 - 3]["lat"])
                assert dl3 <= 0.16 * run3 + 0.01, \
                    f"event {ev} car {p['car']} side {p['side']}: offset {tr[k3 - 3]['lat']:+.2f} -> " \
                    f"{tr[k3]['lat']:+.2f} in three ticks at {run3 / 3:.2f} texels a tick (tick {tr[k3]['t']})"
            for q, r in zip(tr, tr[1:]):
                run = max(r["spd"], 64) / 256.0
                dl = abs(r["lat"] - q["lat"])
                assert dl <= 0.30 * run + 0.01, \
                    f"event {ev} car {p['car']} side {p['side']}: offset {q['lat']:+.2f} -> {r['lat']:+.2f} " \
                    f"in a tick at {r['spd'] / 256:.2f} texels a tick (tick {r['t']})"
                dx = ((r["x"] - q["x"] + 32768) % 65536) - 32768
                dy = ((r["y"] - q["y"] + 32768) % 65536) - 32768
                step = math.hypot(dx, dy) / 16.0
                assert step <= r["spd"] / 256.0 + 1.0, \
                    f"event {ev} car {p['car']} side {p['side']}: moved {step:.1f} texels in a tick at " \
                    f"{r['spd'] / 256:.2f} (tick {r['t']}, offset {q['lat']:+.2f} -> {r['lat']:+.2f})"
            back = next((i for i, r in enumerate(tr) if r["lat"] == 0 and r["mk"] == 0), None)
            assert back is not None and back < 360, \
                f"event {ev} car {p['car']} side {p['side']}: not back on its line ({back})"
    assert deepest > 34.0, f"no push went past 34 texels off a line (deepest {deepest:.1f})"


SLOW_SPAN = 90            # ticks: the longest a rival may run a texel a tick under both
                          # its pace and every car ahead of it (a yield's drop-back is shorter)


@pytest.fixture(scope="module")
def passing():
    """The player parked off the circuit (field_sweep.py --parked), GRAND
    FINAL's pole car made slow (its top speed cut to 3.5 texels a tick at the
    green) so the field behind must get by it; a lap of every rival. On
    GRAND CIRCUIT's first visit (GF_FLOOR), the floor this was written for."""
    import lines_watch as LW
    LW.LAYOUT[GF] = GF_FLOOR
    try:
        return LW.watch(GF, "parked", laps=1, slow_car=5, slow_top=3 * 256 + 128, pass_window=True)
    finally:
        del LW.LAYOUT[GF]


def test_passes_are_made_on_another_line_without_touching(passing):
    """With the field held up by a slow pole car: rivals get by it — order
    changes along the lap that hold two seconds, at least three — and the
    kernel counts the passes it made on another line (US_PASSN), at least
    one, and ONLY those that got by: as many as the passes it began (CF_PASS
    set on a line) that ended with the passer ahead of the passed car — one
    it dropped back from is not a pass (audit-1 A1-9). No two rivals touch at
    any time, read from the kernel's own contact hold (every rival's CF_HIT,
    re-armed by fgtl_bump on each contact tick: lines_watch.kernel_contacts),
    not from frame-end box overlaps, which fgtr_collide has resolved by then
    (audit-1 A1-3: 34 contact ticks, 0 overlaps); every pass begins onto a
    strip of road clear of every other rival from three stations behind to
    five ahead, as the kernel reads where a car is (FGT_LN_SEP); neither car
    of a pass is on grass, sand or a wall from ten seconds before it to two
    after."""
    r = passing
    assert len(r["passes"]) >= 3, f"only {len(r['passes'])} changes of order"
    assert r["passn"] >= 1, "no pass made on another line"
    # (int10) "got by" as the kernel counts it: four stations clear of the
    # passed car (PS_GOT, fgt_lines.asm @gained / @back). A pass that dropped
    # back and went home a station or two ahead — the passer ahead when its
    # pass ended, but never clear — is not one (int8's GRAND FINAL: US_PASSN 2
    # against 3 passes "ahead when they ended")
    got = [e for e in r["episodes"] if e["got"]]
    assert r["passn"] == len(got), \
        f"US_PASSN {r['passn']}, but {len(got)} of the kernel's passes got by: {r['episodes']}"
    assert all(e["by"] for e in got), f"a pass counted with the passer not ahead: {r['episodes']}"
    assert all(e["lead"] < 4 for e in r["episodes"] if e["by"] and not e["got"]), \
        f"a pass that ended four stations clear and was not counted: {r['episodes']}"
    assert r["contact_rr"] == 0, f"rivals touched on {r['contact_rr']} ticks: {r['contact_rr_at'][:10]}"
    assert r["contact_unknown"] == 0, f"{r['contact_unknown']} contacts with nobody near"
    assert not r["pass_unclear"], f"passes begun onto a strip that was not clear: {r['pass_unclear'][:5]}"
    for p in r["passes"]:
        assert not p["touched"], f"pass {p}: the two cars touched"
        assert not p["offroad"], f"pass {p}: off the road"


def test_a_rival_held_up_never_crawls(passing):
    """Audit-1 A1-2: a rival that gave up a pass stayed in its yield — the
    passed car's speed less a texel a tick, never under 1.5 — until its own
    line's strip was clear, and crawled at 1.5 texels a tick for up to 14 s
    with the car it gave way to far up the road. In the slow-pole race every
    rival, every tick, from its own CAR_SPD, CF_TGTE and the speeds of the
    cars up to eight stations ahead of it: it never runs more than a texel a
    tick under both its pace and every car ahead of it for more than 1.5 s
    (on the road and free of contact: a drop-back behind a car is shorter);
    and no span of giving way (CF_PASS's yield bit) lasts more than three
    seconds."""
    r = passing
    for i, (n, at) in r["slow_max"].items():
        assert n <= SLOW_SPAN, f"rival {i} crawled {n} ticks under its pace and the cars ahead (to tick {at})"
    for i, spans in r["yields"].items():
        for t0, t1, low in spans:
            assert t1 is not None and t1 - t0 <= 180, \
                f"rival {i} gave way from tick {t0} to {t1} (lowest speed {low / 256:.2f})"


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


# --- the baked-lines audit-2's constructions (A2-1, A2-2, A2-3, passing) --------------
def case(*args, layout: int | None = None) -> dict:
    """tests/fgt_lines_cases.py in its own process (one emulator a process);
    `layout`: the event (args[1]) raced on that layout (lines_watch.LAYOUT)."""
    env = dict(os.environ)
    env.pop("FGT_LAYOUT", None)
    if layout is not None:
        env["FGT_LAYOUT"] = f"{args[1]}:{layout}"
    r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_lines_cases.py"), *map(str, args)],
                       cwd=SUPERFORGE, capture_output=True, text=True, timeout=3600, env=env)
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTCASE ")]
    assert r.returncode == 0 and line, f"case {args} failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    return json.loads(line[-1][8:])


@pytest.mark.parametrize("track", [5, 1])     # GRAND CIRCUIT, PINE RIDGE
def test_two_rivals_released_level_on_meeting_lines_do_not_grind(track):
    """Audit-2 A2-1 (A1-1 untested): two rivals put level, from rest, by the
    kernel's own rescue, a few or 20-40 stations before a place where the
    INSIDE and WIDE lines (more than 18 texels apart) meet, and released on
    one frame — four placements a circuit, both ways round. Read from the
    kernel's own contact hold (lines_watch.kernel_contacts): the pair never
    grinds — at most one contact tick between them in any placement (the
    rule that drops the one behind back: without it, 25 and 38 ticks on
    GRAND CIRCUIT, boxes 10 texels apart)."""
    r = case("level", track)
    sc = r["scenarios"]
    assert sum(s["placed"] for s in sc) >= 3, f"track {track}: only {sum(s['placed'] for s in sc)} placements"
    for s in sc:
        if s["placed"]:
            assert s["pair_contacts"] <= 1, \
                f"track {track}, waypoint {s['w']} lines {s['lines']}: the pair touched on " \
                f"{s['pair_contacts']} ticks ({s['rival_contacts'][:6]})"


def test_a_rival_in_a_contact_hold_still_follows_the_car_ahead():
    """Audit-2 A2-2: a contact used to blind a rival for its eight-tick hold
    (fgtl_bump cleared its CF_FOL and the hold skipped fgtl_seek), so one
    that touched a slower car from behind drove on toward its own pace into
    it, touched again, re-armed the hold — 71 contact ticks on end in the
    auditor's construction. GRAND CIRCUIT, the player parked, the pole car
    cut to 3.0 texels a tick so the field queues behind it; a rival one to
    three stations behind it in its strip is given what a contact leaves
    (the hold, a texel off its line, no car followed) at the pole car's
    speed (fgt_lines_cases.py bump). Through the hold, while the car ahead
    is inside fgtl_seek's one-to-three-station window, it sees it (its
    CF_FOL names it by its second such turn: int6, the int5 audit-1 D7 — a
    car put three behind drops out of the window as soon as the car ahead
    crosses a station first, and then follows nobody by design; at least
    two placements with the car ahead in the window for two hold ticks;
    gap 1..2 only, tried first, found no placement in 7 minutes) and never
    runs more than a
    sixteenth of a texel a tick faster than it; and in the four seconds that
    follow no run of contact ticks between the two (the kernel's hold)."""
    r = case("bump", 5)
    sc = r["scenarios"]
    assert len(sc) >= 2, f"only {len(sc)} placements"
    seen = 0
    for s in sc:
        hold = s["hold"]
        assert len(hold) >= 7, f"rival {s['b']}: a hold of {len(hold)} ticks"
        # CF_FOL is asked for only while the car ahead is inside fgtl_seek's
        # window (one to three stations ahead): a rival put three behind
        # drops out of it as soon as the car ahead crosses a station first,
        # and then follows nobody by design (int6, the int5 audit-1 D7)
        # (int10) ...and only on the rival's own turns (fgtl_seek runs one
        # tick in four in the hold: (car + US_TICKS) & 3 = 0). int8's GRAND
        # CIRCUIT field put the car ahead at 3, 4, 4, 4, 4, 3, 4 stations
        # (read after each frame) through a hold at station 348: in the window
        # on two ticks, neither of them the rival's turn — it never looked, by
        # design, and "two hold ticks in the window" read that as blind. A
        # placement exercises the rule when the car ahead is in the window on
        # one of the rival's turns or the rival follows it (a car ahead that
        # crosses a station during the frame reads a station further after it)
        inwin = [f for _d, f, g, turn in hold[:8] if 1 <= g <= 3 and turn]
        if inwin or any((f & 0x0F) == (5 * 2 | 1) for _d, f, _g, _t in hold[:8]):
            seen += 1
        if inwin:
            assert any((f & 0x0F) == (5 * 2 | 1) for f in inwin), \
                f"rival {s['b']} at station {s['station']}: blind through the hold with the car ahead in its " \
                f"window on its turn (CF_FOL, stations ahead, turn {[(f, g, t) for _d, f, g, t in hold]})"
        assert max(d for d, _f, _g, _t in hold[4:]) <= 16, \
            f"rival {s['b']}: {max(d for d, _f, _g, _t in hold[4:]) / 256:.2f} texels a tick faster than the car " \
            f"ahead in the hold"
        assert s["pair_run"] <= 2, f"rival {s['b']}: {s['pair_ticks']} contact ticks, {s['pair_run']} on end"
    assert seen >= 2, f"only {seen} placements with the car ahead in the window on the rival's turn or followed: {sc}"


def test_a_rival_held_up_by_a_slower_one_gets_by():
    """The owner: rivals "pass each other when needed". A reversed-pace grid
    (fgt_lines_cases.py swap: the field's five paces dealt out at the green
    quickest to the back of the grid, slowest to pole — built explicitly:
    phase 2's fields are not in pace order) on GRAND CIRCUIT (the GRAND FINAL's
    field, on the first visit's floor: GF_FLOOR), the player parked, three laps. Before (audit-2 §7) the quicker
    cars ran as a train behind slower ones for laps. Now every rival at
    least 2 % quicker (its own lap alone, lines_model) than a car it started
    behind is ahead of that car at the end — the quickest, 4 % quicker, by
    three cars, and the next, 2.2 % quicker than the car it started behind
    (a pass the let-by rule makes: without it, three laps in that car's
    train) — and each such car's last lap within 1 % of its lap alone; with
    no rival-rival contact (the kernel's hold), no wheel off the road, no
    give-way over 3 s and no crawl over 1.5 s (more than a texel a tick under
    its pace and every car ahead)."""
    r = case("swap", GF, "parked", 3, "held", layout=GF_FLOOR)    # (int10: the deal that holds the most cars up)
    alone = {int(k): v for k, v in r["alone"].items()}
    # (quicker car, the slower car it started behind: a higher number is further up the grid)
    pairs = [(j, i) for j in alone for i in alone if i > j and alone[i] >= alone[j] * 1.02]
    print(f"alone {alone}; laps {r['laps']}; order {r['final_order']}; changes {r['changes']}; "
          f"crawl {r['crawl_max']} (unlifted {r['crawl_max_unlifted']}, lifted ticks in the longest "
          f"{r['crawl_lifted']})")
    assert r["rr_ticks"] == 0, f"rivals touched: {r['rr'][:8]}"
    assert not any(r["off"].values()), f"rivals off the road (ticks): {r['off']}"
    assert max(r["yield_max"].values()) <= 180, f"a give-way of {r['yield_max']} ticks"
    # (int6, the int5 audit-1 D6: is the 93-tick crawl a let-by lift, which
    # the 8 s lift bound governs? No — the longest spell, car 2's, has no
    # lifted tick in it (crawl_lifted); only car 4's 78 is all lift. A real
    # crawl, 3 ticks over: left red, the limit kept)
    assert max(r["crawl_max"].values()) <= 90, \
        f"a crawl of {r['crawl_max']} ticks (lifting for a let-by in the longest: {r['crawl_lifted']})"
    order = r["final_order"]
    assert len({j for j, _i in pairs}) >= 2, f"the swap gave too few held-up cars: {pairs}"
    for j, i in pairs:
        assert order.index(j) < order.index(i), \
            f"rival {j} (alone {alone[j]:.2f} s) did not get by rival {i} ({alone[i]:.2f} s): order {order}"
    for j in {j for j, _i in pairs}:
        last = r["laps"][str(j)][-1]
        assert last <= alone[j] * 1.01, f"rival {j}'s last lap {last:.2f} s, alone {alone[j]:.2f} s"


def test_a_give_way_in_a_reversed_grid_neither_grinds_nor_crawls():
    """Audit-2 A2-3: a give-way level with (or ahead of) the car it gave way
    to was not looked at by that car (fgtl_inway skipped any car whose pass
    named it), the two ground together and the give-way crawled at 1.5
    texels a tick; in a train it could not drop back and held the give-way.
    The reversed-pace grid of ROOKIE CUP 2 with the sweep's driver racing
    in it: no rival-rival contact (the kernel's hold), no give-way over 3 s,
    no crawl over 1.5 s."""
    r = case("swap", 1, "sweep", 2)
    print(f"yield {r['yield_max']} crawl {r['crawl_max']} order {r['final_order']} changes {r['changes']}")
    assert r["rr_ticks"] == 0, f"rivals touched: {r['rr'][:8]}"
    assert max(r["yield_max"].values()) <= 180, f"a give-way of {r['yield_max']} ticks"
    assert max(r["crawl_max"].values()) <= 90, f"a crawl of {r['crawl_max']} ticks"


# --- the round-4 race remediation-2: passing when genuinely held up (audit-2 N2, N3, N8) --
HELD_UP = 1.015          # the owner's "genuinely held up": a lap alone (lines_model) at least
                         # this much quicker than the car ahead (decision 2: ~1.5 %)
OFF_PUSHED = 30          # ticks: a rival the player's car shoved toward the edge, waiting
                         # (until int10; now PUSH_LEAD / OFF_BACK, below)
# (int10) A rival off the road is one the player's car shoved there: its last
# contact with the player's car at most PUSH_LEAD ticks before the spell began
# (or during it) — none leaves the road on its own — and it is back on the
# road at most OFF_BACK ticks after that contact. Measured on int8's ROOKIE
# CUP 2 field (the swap's quickest pace dealt to car 1, at the back, beside
# the player's stock car): the sweep's driver, pulling out round a train of
# slower rivals, leaned on car 1 alongside it through a bend for ~105 contact
# ticks and pushed it 28 texels off its WIDE line, onto the grass; it eased
# back at the kernel's rejoin rate and was on the road 213 ticks after the
# last contact — 181 ticks off the road in all, which OFF_PUSHED read as a
# rival that could not hold its line. It had held it (0 texels off) to the
# first contact tick. (int14, the int10 audit-1 A1-10) That acceptance path —
# a spell off the road that a shove explains — was MEASURED only on int8's
# field: on int10's and later ROOKIE CUP 2 fields the swap race leaves no
# rival off the road at all (0 ticks), so the test passes on its strict path
# (no spell) and PUSH_LEAD / OFF_BACK are not exercised there; they stand as
# int8 measured them.
PUSH_LEAD = 120
OFF_BACK = 300


def genuine(r) -> list:
    """(j, i): rival j at least HELD_UP quicker alone than rival i, which it
    started behind (a higher number is further up the grid) and was held
    behind — it followed i (CF_FOL named i) at some point."""
    alone = {int(k): v for k, v in r["alone"].items()}
    return [(j, i) for j in alone for i in alone
            if i > j and alone[i] >= alone[j] * HELD_UP and f"{j}-{i}" in r["fol"]]


def stuck_spells(r, j, i) -> tuple:
    """How long rival j was stuck behind rival i: each spell from when it was
    directly behind it in the order along the lap held two seconds (and had
    caught it: from its first CF_FOL naming it) to when it got ahead of it
    (s); and the spell still running at the end (s, or None)."""
    tl = [(r["green"], r["changes"][0][1])] + [(t, new) for t, _old, new in r["changes"]] \
        if r["changes"] else [(r["green"], r["held_order"])]
    caught = r["green"] + r["fol"][f"{j}-{i}"][0] * 60
    start, spells = None, []
    for t, o in tl:
        a, b = o.index(j), o.index(i)
        if a == b + 1 and start is None:
            start = t
        elif a < b and start is not None:
            spells.append((t - max(start, caught)) / 60.0)
            start = None
        elif a > b + 1:
            start = None
    end = r["green"] + r["seconds"] * 60
    return spells, (None if start is None else max(0.0, (end - max(start, caught)) / 60.0))


# (event, laps, layout; None: the event's own). (int21) WORLD GP 1's field on
# RED MESA's first visit is the auditor's construction on the floor it was
# written for; on its revisit (the second wash) it is the event as raced; the
# GRAND FINAL on GRAND CIRCUIT reversed (its own layout since the revisits)
# is the reversed layout's swap case (int21). It holds there — but read it
# with the record (§7 "int21" 2): in the swap's deal rival 3 (MIDDLE, 64.78
# alone) never gets by rival 5 (INSIDE, 66.23) in four laps. Parked, it sits
# behind rival 4 (65.37, 0.9 % slower than it), which sits behind 5 (1.3 %):
# neither pair is "genuinely quicker" (HELD_UP, 1.5 %), and 3 is never
# directly behind 5, so no spell is read. With the sweep's driver in the
# field it is directly behind 5 and gives up on it eight times (the let-by
# test's construction on this layout): caught in the reversed lap's braking
# zones (the West Hairpin's entry, the Esses, the run to Turn One and to the
# Clubhouse), MIDDLE 7 texels from INSIDE through a bend, its only pass is
# WIDE round the outside, 3.7 % a lap slower — given up for no gain
# (fgtl_pass FGT_LN_GAIN). The same paces get by on the first visit's floor;
# the reversed path's lines, windows and stations are consistent; the GRAND
# FINAL's own field makes every designed pass there (the next test).
QUICKER = [(9, 5, 3), (9, 5, None), (5, 3, None), (GF, 4, None)]
QUICKER_IDS = [D.event_id(9, 3, "5laps"), D.event_id(9, None, "5laps"), D.event_id(5, None, "3laps"),
               D.event_id(GF, None, "4laps", "swap")]


@pytest.mark.parametrize("event,laps,layout", QUICKER, ids=QUICKER_IDS)
def test_a_genuinely_quicker_rival_gets_by_within_two_laps(event, laps, layout):
    """The owner: rivals "pass each other when needed"; decision 2 (the
    round-4 race audit-2 N2): a rival whose lap alone is at least 1.5 %
    quicker than the car it is stuck behind gets past it within about two
    laps. The auditor's constructions (fgt_lines_cases.py swap: the field's
    pace reversed at the green, the player parked): on RED MESA the quickest
    car, 4.5 % quicker than the car ahead of it, never got by in six laps;
    on GRAND CIRCUIT a 1.6 %-quicker car sat behind for three. Read: the
    order along the lap held two seconds (CF_LAP / ST / SF): every spell
    such a car spends directly behind the slower one, from when it has
    caught it (CF_FOL named it), to when it is ahead — none longer than two
    of the slower car's laps alone, and none left running that long at the
    end; no
    rival-rival contact (the kernel's hold), no wheel off the road, no
    give-way over 3 s, no crawl over 2.5 s. (int21) And on GRAND CIRCUIT
    reversed, the GRAND FINAL's layout: the same reading on the field the
    revisits designed for it."""
    r = case("swap", event, "parked", laps, layout=layout)
    alone = {int(k): v for k, v in r["alone"].items()}
    pairs = genuine(r)
    print(f"alone {alone}; held order {r['held_order']}; changes {r['changes']}; fol {r['fol']}; "
          f"aborts {r['aborts']}; lets {r['lets']}")
    assert len(pairs) >= 2, f"the swap held too few cars up: {pairs}"
    assert r["rr_ticks"] == 0, f"rivals touched: {r['rr'][:8]}"
    assert not any(r["off"].values()), f"rivals off the road (ticks): {r['off']}"
    assert max(r["yield_max"].values()) <= 180, f"a give-way of {r['yield_max']} ticks"
    # (the crawl reading counted a car more than a texel a tick under its
    # pace with nobody slower ahead: pulling out of RED MESA's hairpin takes
    # a car 1.5-1.9 s — car 5, never held up, read 113 ticks. int11: a crawl
    # needs a car in the window ahead — fgt_lines_cases.py)
    assert max(r["crawl_max"].values()) <= 150, f"a crawl of {r['crawl_max']} ticks"
    for j, i in pairs:
        spells, still = stuck_spells(r, j, i)
        print(f"rival {j} ({alone[j]:.2f} s) stuck behind {i} ({alone[i]:.2f} s): spells {spells}, "
              f"at the end {still}")
        for sp in spells + ([still] if still is not None else []):
            assert sp <= 2 * alone[i], \
                f"rival {j} (alone {alone[j]:.2f} s) stuck {sp:.1f} s behind rival {i} ({alone[i]:.2f} s: " \
                f"two of its laps {2 * alone[i]:.1f} s)"
    # (no order asked for at the end: a car that has just caught a slower one
    # — RED MESA's quickest caught car 4 28 s from the end — is within its
    # two laps; the spell still running at the end is held to them above)


def test_the_grand_finals_designed_passes_are_made_on_grand_circuit_reversed():
    """(int21) The reversed layout's passing check, on the field the revisits
    designed for it: the GRAND FINAL (GRAND CIRCUIT reversed, its own layout),
    the player parked off the circuit (field_sweep.py --parked: no rubber
    band, nobody in anyone's way but the rivals), six laps. Each designed
    pass (field_design.pairs_for: car 1 starts behind car 2, car 3 behind car
    4, each quicker alone) is made: from the passer's second lap on, its laps
    are its own pace — within 1 % of its lap alone on its line (lines_model)
    — and quicker than the car it started behind, not that car's laps (a
    passer stuck in a train laps as the car ahead). Read: every rival's lap
    times on the emulator, against the build's own lines."""
    import field_design as FD
    import gen_game_data as CAT
    cmd = [sys.executable, str(SUPERFORGE / "tools" / "fgt" / "field_sweep.py"), str(GF), "--parked", "6"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600, cwd=SUPERFORGE)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    laps = {int(ln.split()[2]): [float(x) for x in ln.split()[3:]]
            for ln in r.stdout.splitlines() if ln.strip().startswith(f"laps {GF} ")}
    assert sorted(laps) == [1, 2, 3, 4, 5], r.stdout[-1500:]
    track = CAT.EVENTS[GF][1]
    assert track == 11, "the GRAND FINAL is not on GRAND CIRCUIT reversed"
    alone = dict(enumerate(FD.pace(track, CAT.EVENTS[GF][5]), 1))
    pairs = FD.pairs_for(track, GF, False)
    print(f"laps {laps}; alone {alone}; designed passes {pairs}")
    assert pairs, "the GRAND FINAL's field designs no pass"
    for a, b in pairs:
        own = laps[a][1:]
        assert max(own) <= alone[a] * 1.01, \
            f"rival {a} (alone {alone[a]:.2f} s) lapped {own} — held, not at its own pace"
        assert max(own) < min(laps[b][1:]), \
            f"rival {a} {own} is no quicker than rival {b} {laps[b][1:]}, the car it started behind"


def test_no_genuinely_quicker_rival_is_stuck_in_the_grand_finals_own_field_raced():
    """(int22, the int21 audit-1 A1-3) The reversed layout's known stuck
    pair came from the swap's deal (rival 3 on MIDDLE behind rival 5 on
    INSIDE, caught in the reversed lap's braking zones, giving up eight
    times); does the GRAND FINAL's OWN field, as a career races it — its own
    layout (GRAND CIRCUIT reversed), its own paces where its grid puts them
    (fgt_lines_cases.py swap ... own: no deal), the sweep's driver racing in
    it — leave a genuinely quicker rival stuck? The genuinely-quicker test's
    reading: every rival at least 1.5 % quicker alone than a car it started
    behind and followed (CF_FOL named it) gets by it within two of that car's
    laps (every spell directly behind it, and one left running at the end);
    no rival-rival contact. Red or green on the data: no xfail."""
    r = case("swap", GF, "sweep", 6, "own")
    alone = {int(k): v for k, v in r["alone"].items()}
    pairs = genuine(r)
    print(f"alone {alone}; held order {r['held_order']}; changes {r['changes']}; fol {r['fol']}; "
          f"aborts {r['abort_list']}; genuinely quicker and held {pairs}")
    assert r["rr_ticks"] == 0, f"rivals touched: {r['rr'][:8]}"
    for j, i in pairs:
        spells, still = stuck_spells(r, j, i)
        print(f"rival {j} ({alone[j]:.2f} s) behind {i} ({alone[i]:.2f} s): spells {spells}, at the end {still}")
        for sp in spells + ([still] if still is not None else []):
            assert sp <= 2 * alone[i], \
                f"rival {j} (alone {alone[j]:.2f} s) stuck {sp:.1f} s behind rival {i} ({alone[i]:.2f} s)"


# (int22, the int21 audit-1 A1-5) Designed passes with the player's car in the
# field: NORMAL WORLD GP 2 (PINE RIDGE's revisit, 5 laps), raced whole by
# field_sweep.py with the stock class car (sweep: 2nd, among the field) and
# the class car at its ceiling (it wins). (new tracks: PRO TROPHY 1 was the
# other, on SUNSET BAY's revisit. On RUNWAY 27 its NORMAL field designs no
# pass — field_design NO_PASS_EVENTS (6, False): raced with the pair field,
# car 3 sat 0.25 s behind car 4 for both whole races — so its grid is the
# pace order and it has no row here. Old revisit: WORLD GP 2's rows go in
# phase 2.)
# (phase 2: WORLD GP 2 races ICE MIRROR now — a new circuit, its field the
# designer's own and not raced here yet: no event is left on this list until
# the balance pass races the new fields with the player in them)
DESIGNED_WITH_PLAYER = []
DESIGNED_BY_LAP = 3      # the passer ahead at the end of this lap and at every crossing after


@pytest.mark.parametrize("event,build", DESIGNED_WITH_PLAYER,
                         ids=[D.event_id(e, None, b) for e, b in DESIGNED_WITH_PLAYER])
def test_the_designed_passes_are_made_with_the_player_racing_in_the_field(event, build):
    """(int22, the int21 audit-1 A1-5) A field's designed passes
    (field_design.pairs_for: car 1 starts behind car 2, car 3 behind car 4,
    each quicker alone) are made with the player's car racing among them —
    every passing and tail test before raced it far behind or parked. On
    WORLD GP 2 with the stock car 2nd, rival 3 (2.5 % a lap quicker) sat
    0.33 s behind rival 4 for the race: its asked pass was given up because
    rival 4's lift was held for the player's car just behind it (N8), and
    the give-up was recorded as a lift for nothing, so it never asked again.
    Read: every car's crossing of the line in race ticks (field_sweep.py
    --laps, `cross`): each passer crosses before the car it started behind
    at the end of lap DESIGNED_BY_LAP and at every crossing both make after."""
    import builds as BB
    import field_design as FD
    import gen_game_data as CAT
    model = BB.CLASS_CAR[event]
    parts = BB.ceiling(model) if build == "ceiling" else ()
    driver = FD.player(FD.load_laps(), CAT.EVENTS[event][1], model, tuple(parts))[1] if parts else "sweep"
    cmd = [sys.executable, str(SUPERFORGE / "tools" / "fgt" / "field_sweep.py"), str(event), "--laps",
           "--driver", driver, "--car", str(model), "--parts", ",".join(str(p) for p in parts)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600, cwd=SUPERFORGE)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    head = [ln for ln in r.stdout.splitlines() if ln.startswith("event ")][-1]
    cross = {int(ln.split()[2]): [int(x) for x in ln.split()[3:]]
             for ln in r.stdout.splitlines() if ln.strip().startswith(f"cross {event} ")}
    pairs = FD.pairs_for(CAT.EVENTS[event][1], event, False)
    print(f"{head}; crossings {cross}; designed passes {pairs}")
    assert pairs, f"event {event}'s field designs no pass"
    place = int(head.split("place ")[1].split()[0])
    assert place == (1 if build == "ceiling" else 2), f"the {build} car finished {place}: not the race meant"
    for a, b in pairs:
        both = min(len(cross[a]), len(cross[b]))
        assert both > DESIGNED_BY_LAP, f"rivals {a} and {b} crossed {both} times: too few laps read"
        late = [k for k in range(DESIGNED_BY_LAP, both) if cross[a][k] >= cross[b][k]]
        assert not late, \
            f"rival {a} behind rival {b} at the end of lap(s) {late} ({cross[a]} / {cross[b]})"


LET_BY = [(GF, 4), (1, 2)]       # the GRAND FINAL (on GF_FLOOR), ROOKIE CUP 2


@pytest.mark.parametrize("event,laps", LET_BY,
                         ids=[D.event_id(e, GF_FLOOR if e == GF else None, f"{n}laps") for e, n in LET_BY])
def test_only_a_quicker_rival_asks_to_be_let_by_and_none_tries_again_and_again(event, laps):
    """Decision 2 (the round-4 race audit-2 N2, N3, N8), the reversed-pace
    field with the sweep's driver racing in it. Before: on the GRAND FINAL a
    0.7 %-quicker car pulled alongside, made the car ahead lift for 4.5 s and
    dropped back — every lap; on ROOKIE CUP 2 a car 2.9 % SLOWER asked the
    car ahead to let it by and that car lifted for 19 s. Read, every frame:
    each let-by (a rival lifting: CF_LET) and who asked it (the passer whose
    CF_PASS names it) — the asker at least 1 % quicker alone than the car
    lifting (the kernel asks only when it is 1.56 % quicker at the same
    places on the asker's line: fgtl_meas; a lap alone is on each car's own
    line; without that test a 0.7 %-quicker car asked, twice, on the GRAND
    FINAL), the lift no longer than 8 s, and never with the player's car
    just behind the lifting car (within 64 texels behind it, along its
    heading, and 28 across: no more than a turn and a lift's run-out, 12
    ticks, N8); each pass given up (CF_PASS taking the yield bit): with
    the road clear, the next pass on that car only on a longer window or
    asked for when that one was not (the give-up record's rule, CF_ABRT,
    from each pass's bake window as it began), never more than two on any
    one car, and behind a third car
    on the passing line (its CF_FOL names another car), never twice running
    behind the same one (that is traffic, and traffic moves on); the genuinely quicker cars (1.5 %, held behind)
    ahead at the end on the GRAND FINAL; no rival-rival contact; a rival off
    the road only where the player's car shoved it there (the sweep's
    driver, passing a field it is far quicker than, shoves a rival beside it
    toward the edge, and the rival waits there for the player's car to be
    clear instead of rejoining into it: 16 ticks on ROOKIE CUP 2 at int7),
    and back on it OFF_BACK after the shove (int10: PUSH_LEAD, OFF_BACK)."""
    floor = GF_FLOOR if event == GF else None      # (int21: the GRAND FINAL on the first visit's floor)
    r = case("swap", event, "sweep", laps, layout=floor)
    alone = {int(k): v for k, v in r["alone"].items()}
    print(f"alone {alone}; held order {r['held_order']}; lets {r['lets']}; aborts {r['aborts']}; "
          f"fol {r['fol']}; player-behind runs {r['let_behind']}")
    assert r["rr_ticks"] == 0, f"rivals touched: {r['rr'][:8]}"
    print(f"off the road (ticks) {r['off']}; spells [car, from, to, the last contact with the "
          f"player's car] {r['off_spells']}")
    for car, t0, t1, lastc in r["off_spells"]:
        assert lastc is not None and lastc >= t0 - PUSH_LEAD, \
            f"rival {car} left the road at {t0 / 60:.1f} s with no shove from the player's car " \
            f"(its last contact {lastc})"
        assert t1 - lastc <= OFF_BACK, \
            f"rival {car} still off the road {(t1 - lastc) / 60:.1f} s after the player's car shoved it"
    # (int6, the int5 audit-1 D5) "quicker" as the kernel measures it
    # (fgtl_meas): both cars' paces on the ASKER's line — each car's lap
    # alone on its own line made a rival 1.6 % quicker on the line it asked
    # from read as 0.4 % (63.93 on MIDDLE against 64.20 on INSIDE)
    import gen_game_data as CAT
    import lines_model as LM
    tr = LM.Data(D.ASSETS, D.GEN / "fgt_lines.inc").track(CAT.EVENTS[event][1] if floor is None else floor)
    pace = {int(k): v for k, v in r["pace"].items()}

    def on_line(i, line):
        p = pace[i]
        return LM.predict(tr, p["AISPD"], p["AITOP"], p["ACCROW"], line, laps=2,
                          aispdd=p.get("AISPDD", p["AISPD"]))[1] / 60.0
    for car, by, t0, ticks, _near in r["lets"]:
        assert by, f"rival {car} lifted at {t0 / 60:.1f} s with nobody passing it"
        for b in by:
            line = pace[b]["HOME"]
            assert on_line(b, line) * 1.01 <= on_line(car, line), \
                f"rival {b} ({on_line(b, line):.2f} s on its line {line}) asked rival {car} " \
                f"({on_line(car, line):.2f} s there) to let it by"
        assert ticks <= 8 * 60, f"rival {car} lifted for {ticks} ticks at {t0 / 60:.1f} s"
    assert max(r["let_behind"], default=0) <= 12, \
        f"a rival lifted with the player's car just behind it for {max(r['let_behind'])} ticks"
    # a pass given up on with the road clear is not tried again (on a window
    # no longer, unasked); one given up behind a third car on the passing
    # line is, once that car has gone — but not behind the same third car
    clean, behind = {}, {}
    for passer, passed, third, _t in r["abort_list"]:
        key = (passer, passed)
        if third is None:
            clean[key] = clean.get(key, 0) + 1
        else:
            assert behind.get(key) != third, \
                f"rival {passer} gave up on rival {passed} behind car {third} twice running: {r['abort_list']}"
            behind[key] = third
    # ...and the record's own rule, read from each pass as it began (the
    # bake's window for the passer's new line and the passed car's there,
    # lines_model; asked for: PS_PUSH): after a pass given up with the road
    # clear, the next on that car is on a longer window, or asked for when
    # that one was not (remediation-3: on the GRAND FINAL car 4 gave up on
    # car 5 on a window of 69 cells, asked, and tried again 22 s later on
    # one of 174 — the record allows it — so a count of one a pair, which
    # this test asked before, is not the rule); never more than two a pair
    tries = r["attempts"]
    for passer, passed, third, t in r["abort_list"]:
        if third is not None:
            continue
        before = [a for a in tries if a[0] == passer and a[1] == passed and a[2] * 60 <= t]
        after = [a for a in tries if a[0] == passer and a[1] == passed and a[2] * 60 > t]
        if before and after and before[-1][3] is not None and after[0][3] is not None:
            gave, nxt = before[-1], after[0]
            assert nxt[3] > gave[3] or (nxt[4] and not gave[4]), \
                f"rival {passer} gave up on rival {passed} (window {gave[3]}, asked {gave[4]}) and tried " \
                f"again on a window of {nxt[3]} (asked {nxt[4]}): {tries}"
    assert max(clean.values(), default=0) <= 2, f"passes given up again and again: {r['abort_list']}"
    if event == 11:
        pairs = genuine(r)
        assert pairs, "the swap held nobody up"
        for j, i in pairs:
            assert r["held_order"].index(j) < r["held_order"].index(i), \
                f"rival {j} ({alone[j]:.2f} s) did not get by rival {i} ({alone[i]:.2f} s): {r['held_order']}"


# --- the round-4 race remediation-3: the player's car passed as a rival is --------
# (decision 1: a rival genuinely quicker than the player's car, held behind it,
# passes it by the rule rivals pass one another by — the let-by's: held up
# FGT_LN_PATIENCE turns, genuinely quicker (fgtl_meas), a window long enough on
# a line clear of everyone and of it — never through it, and the player's car
# is never asked to lift)
PASS_WIN = 12            # fgt_lines.asm FGT_LN_PASS_WIN (asserted below)
LW_SEP = 14 * 16         # fgt_lines.asm FGT_LN_SEP: two cars nearer than this across share a strip
PLAYER_PASS_BY = 15.0    # s: caught to by, past the stretch with no window (patience ~3 s, a pass 5-7 s)


@pytest.mark.parametrize("event,where", [(2, "straight"), (2, "bend"), (5, "straight"), (5, "bend")])
def test_a_quicker_rival_gets_past_the_players_car_held_slower(event, where):
    """The player's car HELD on the quickest rival's own line at 0.6 of that
    rival's pace there (fgt_lines_cases.py pslow: put every frame on the
    line's point, run on at a set speed, the kernel left to find it on the
    lap), where that rival catches it — on the circuit's longest straight,
    or at the start of its curviest stretch with no passing window for that
    line (another line stays apart from it under FGT_LN_PASS_WIN cells all
    the way: the rival must follow through it), ROOKIE CUP 3 (SAKURA RING)
    and STREET CUP 3 (GRAND CIRCUIT). Read every frame: the rival's CF_FOL
    (following car 0) and CF_PASS (a pass on car 0), its place along the lap
    against the held car's; at each pass on car 0 as it begins, the bake's
    window for the line it moves to and the held line there (lines_model,
    the ROM's own blob), how near across any other rival is to the passing
    line from a station behind to five ahead (CF_D16 / CF_LAT), and the held
    car's line; the kernel's contact hold against the player's box (and
    between rivals); the floor under every rival. The rival is caught where
    it was put; every pass on the player's car begins on a window of
    FGT_LN_PASS_WIN cells or more, its strip clear of every rival and of the
    held car; the caught rival is four stations ahead and home within
    PLAYER_PASS_BY of the held car's time through the stretch with no
    window ahead of where it caught it; never a tick of contact with the
    player's car or between rivals, never a wheel off the road."""
    r = case("pslow", event, where)
    R = str(r["rival"])
    e = r["events"][R]
    sep = LW_SEP / 16
    print(f"{where}: places {r['places']}; rival {R} on line {r['line']} (the held car {r['v'] / 256:.2f} texels a "
          f"tick where put); "
          f"events {r['events']}; contact with the held car, by spell {r['rp_spells']}")
    assert e["caught"], f"rival {R} never caught the held car (put at station {r['put_at']})"
    t0, st, _turn, _nowin, hst, through = e["caught"]
    S_ = r["S"]
    lo, span = (r["places"]["straight"], r["places"]["straight_len"]) if where == "straight" else \
        (r["places"]["bend"], r["places"]["bend_len"])
    assert (hst - lo) % S_ < span, \
        f"rival {R} caught the held car at its station {hst}, not in the {where} ({lo}+{span})"
    for i, ev in r["events"].items():
        for p in ev["passes"]:
            assert p["window"] >= PASS_WIN, f"rival {i} began a pass on the player's car on a window of " \
                                            f"{p['window']} cells at station {p['st']}"
            assert all(a >= sep for a in p["rivals_across"]), \
                f"rival {i} began a pass on the player's car into a strip with a rival in it: {p}"
            assert p["held_across"] >= sep, f"rival {i} began a pass into the player's car's strip: {p}"
    assert e["by"] is not None, f"rival {R} (caught at {t0 / 60:.1f} s, station {st}) never got by"
    took = (e["by"] - t0) / 60.0
    assert took <= through + PLAYER_PASS_BY, \
        f"rival {R} took {took:.1f} s to get by the held car (its stretch with no window {through:.1f} s)"
    # (contact with the held car, by each spell's first tick: a rival behind
    # it, level with it or within 5 texels ahead, or ahead and no slower the
    # frame before — cutting in — ran into the player's car; the held car, a
    # scripted object that never brakes, runs into a slower one ahead of it:
    # GRAND CIRCUIT's straight, a rival half a station ahead that had slowed
    # under the held car's speed)
    assert not r["rp_rival"], \
        f"rivals ran into the player's car (tick, rival, stations ahead, its speed the frame before, the held " \
        f"car's): {r['rp_rival']}; every spell {r['rp_spells']}"
    assert r["rr_ticks"] == 0, f"rivals touched: {r['rr']}"
    assert not any(r["off"].values()), f"rivals off the road (ticks): {r['off']}"


def test_a_pass_given_up_on_the_players_car_is_not_tried_again_on_a_window_no_longer():
    """The give-up record (CF_ABRT; race audit-2 N2: the same failing pass
    every lap). pslow's construction on ROOKIE CUP 3's longest straight,
    but while the rival's pass on the held car runs the held car keeps level
    with it (its speed), so the pass gains nothing and gives up — and while
    it drops back the held car keeps a little ahead (fgt_lines_cases.py
    pabrt). Read every frame: each pass on car 0 as it begins (CF_PASS) with
    the bake's window there for the pair (lines_model), and each give-up
    (CF_PASS taking the yield bit); the rival in touch of the held car
    throughout (two stations behind to 24 ahead: else the record is
    forgotten). After a pass given up, the next is only on a longer window
    — at least one give-up, and a pass tried again (else the record is not
    exercised)."""
    r = case("pabrt", 2)
    at = r["attempts"]
    print(f"attempts {at}; out of touch {r['out_of_touch']} frames; gap {r['gap_min']}..{r['gap_max']}")
    assert r["out_of_touch"] == 0, f"the rival lost touch of the held car for {r['out_of_touch']} frames"
    assert sum(a["gave_up"] for a in at) >= 1 and len(at) >= 2, f"the construction gave up nothing to retry: {at}"
    for a, b in zip(at, at[1:]):
        if a["gave_up"]:
            assert b["window"] > a["window"], \
                f"a pass given up on a window of {a['window']} cells (at {a['t'] / 60:.1f} s) was tried again " \
                f"on one of {b['window']} (at {b['t'] / 60:.1f} s)"


def test_no_lift_is_renewed_with_the_players_car_just_behind_the_lifting_car():
    """N8 (race audit-2): no rival lifts to let another by just in front of
    the player's car — the renewal (fgtl_pass @passing: the lift renewed on
    each of the passer's turns, not with the player behind the lifting car,
    fgtl_pfront). The GRAND FINAL's reversed field, the player parked, and
    the first let-by (a rival lifting, CF_LET, for a passer whose CF_PASS
    asked it) once it runs: the player's car put 40 texels behind the
    lifting car along its heading, across where it is, and held there at its
    speed (fgt_lines_cases.py plet). Read every tick: whether the lifting
    car still lifts with the player's car within 64 texels behind it and 28
    across. The kernel has the player's car on the lap within a few ticks
    (CF_HIT of car 0 clear) and the lift then runs out within a turn and its
    eight ticks."""
    r = case("plet", GF, layout=GF_FLOOR)
    print(r)
    assert r["lifter"], "no let-by in the construction"
    assert r["found_after"] is not None and r["found_after"] <= 20, f"the player's car not on the lap: {r}"
    assert max(r["runs"], default=0) <= r["found_after"] + 12, \
        f"rival {r['lifter']} lifted with the player's car just behind it for {max(r['runs'])} ticks"
