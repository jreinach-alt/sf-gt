"""forge_gt (SUPERFORGE GT) — NEON HARBOR's Warehouse split (int9).

The owner: "Y splits and merges. Not a lot, not on every course. Definitely
1 in the neon harbor tracks." On NEON HARBOR's top straight (Signal Tower
to the Dog-Leg) the road forks round a walled warehouse block and joins
again: two mirror-image branches 80 texels either side of the centre line
(art/fgt/tracks/track_defs.py `splits`, tools/fgt/trackgeom.py
split_profile). The centre line runs on down the island; its waypoints there
carry the branches' offset (the path record's flags byte), and the rivals'
lines through it are offsets from their branch (lines_bake.py split_sides,
fgt_lines.asm fgtl_br).

runtime: about twenty-five minutes, one emulator at a time (a lap driven on each branch, the island
driven at, two whole races with the player parked, two cars put on the two
branches, wrong way and the rescue on each branch, and the branch probe from
one state for three cars).

What each test reads, and why it is the output:

  * the floor: the ROM's own world map and surface table (build/assets/fgt
    fgt_world.bin, fgt_surfaces.bin) under the branches and the island, the
    path records' bytes and the minimap's pixels;
  * a lap on either branch: the car's position every tick (which branch it
    took), the race's waypoint, lap count, lap time and place as the race
    wrote them;
  * the island: the car's position against the island's tiles every tick,
    and the race's wall event;
  * the rivals: every rival's world position every tick against the floor
    and the branch its line is on, and the kernel's own contact hold;
  * the place: US_PLACE, the place badge's count, with the player and a
    rival on different branches either way round;
  * the probe: race ticks from one restored state to a waypoint past the
    merge on each branch.
"""
import math
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
sys.path.insert(0, str(SUPERFORGE / "art" / "fgt" / "tracks"))

import fgt_drive as D  # noqa: E402
import play  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

import numpy as np  # noqa: E402  (after fgt_drive: MesenCore loads before numpy, vendor/mesen_runner.py)

TRACK = 2                    # NEON HARBOR
EVENT = 3                    # STREET CUP 1 (its first event; PRO TROPHY 3 is 8)
# (revisits) an event races its own layout: PRO TROPHY 3 is NEON HARBOR's revisit
# (layout 8, the split kept and a walled bus-stop on the waterfront), its own floor
LAYOUT_OF = {3: TRACK, 8: 8}
FIELD = {n: i for i, n in enumerate(play.FIELDS)}
EV_WALL, EV_RESCUE = 1 << 5, 1 << 9
ROADLIKE = (0, 1, 5, 6)      # road, kerb, start, pit (the pavement)
WALL = 4


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def geometry(layout: int = TRACK):
    """The circuit's centre line (with its split) from its definition."""
    import trackgeom as TG
    import track_defs
    cl = TG.from_def(track_defs.TRACKS[layout])
    assert len(cl.splits) == 1
    return cl


def split_waypoints(path) -> list:
    return [i for i, r in enumerate(path) if play.branch_b(r)]


def put_player(s: Session, x: int, y: int, heading: int, spd: int, wp: int):
    base = s.at("US_CARS", "race")
    for name, v in (("X", x), ("Y", y), ("OX", x), ("OY", y), ("FX", 128), ("FY", 128),
                    ("H", heading), ("VD", heading), ("SPD", spd), ("SPF", 0),
                    ("WP", wp), ("STUCK", 0), ("LOST", 0)):
        s.m.write_bytes(W, base + FIELD[name] * 12, struct.pack("<H", v))


# ---------------------------------------------------------------------------
def test_the_floor_forks_round_a_walled_warehouse():
    """The ROM's floor through the split: along each branch's centre and 18
    texels either side of it (square to the branch) road, kerb, start or
    pavement; the island between them (more than 24 texels past both
    branches' edges: past the pavement) wall, the centre line there included; the floor within
    its 256 tiles. The path records there carry the branches' offset (as the
    centre line's, to the texel) and are axis-aligned; the minimap draws the
    two branches, not the centre line between them."""
    cl = geometry()
    fl = D.Track(TRACK)
    meta = D.equates(D.ASSETS / f"fgt_track{TRACK}_meta.inc")
    assert meta[f"FGT_TRACK{TRACK}_TILES_USED"] <= 256
    on = cl.br > 0
    road_bad, isl_bad, isl_n = [], [], 0
    for j in range(0, cl.n, 4):
        if not on[j]:
            continue
        for side in (-1, 1):
            for lat in (-18.0, 0.0, 18.0):
                x, y = cl.branch_offset(side, lat, j)
                if fl.surface(x, y) not in ROADLIKE:
                    road_bad.append((j, side, lat, int(x), int(y)))
        b, hw = cl.br[j], cl.hw[j] * math.hypot(1.0, cl.brd[j])
        if b - hw > 26:
            for lat in np.arange(-(b - hw - 24), b - hw - 24 + 1e-6, 4.0):
                isl_n += 1
                x, y = cl.x[j] + math.cos(cl.h[j]) * lat, cl.y[j] + math.sin(cl.h[j]) * lat
                if fl.surface(x, y) != WALL:
                    isl_bad.append((j, float(lat), int(x), int(y), fl.surface(x, y)))
    assert not road_bad, f"branch points off the road: {road_bad[:6]}"
    assert isl_n > 300 and not isl_bad, f"island points not wall ({isl_n}): {isl_bad[:6]}"
    # ---- the waypoints
    path = play.Career.load_path(None, TRACK)
    sw = split_waypoints(path)
    assert len(sw) >= 15 and sw == list(range(sw[0], sw[-1] + 1)), sw
    pts = cl.path_points()
    for i in sw:
        assert path[i][2] % 64 == 0, f"waypoint {i} in the split is not axis-aligned"
        assert abs(play.branch_b(path[i]) - cl.br[pts[i]]) <= 0.5, (i, path[i], cl.br[pts[i]])
    assert all(play.branch_b(path[i]) == 0 for i in range(len(path)) if i not in sw)
    # ---- the minimap (64 x 64, 2bpp, pixel = texel >> 6): the parallel part's
    # columns have road (1) on both branches' rows and none on the centre's
    mini = (D.ASSETS / f"fgt_track{TRACK}_mini.bin").read_bytes()

    def px(x, y):
        t = (y >> 3) * 8 + (x >> 3)
        p0, p1 = mini[t * 16 + (y & 7) * 2], mini[t * 16 + (y & 7) * 2 + 1]
        b = 7 - (x & 7)
        return ((p0 >> b) & 1) | (((p1 >> b) & 1) << 1)
    full = [j for j in range(cl.n) if cl.br[j] >= cl.br.max() - 1e-6]
    cols = sorted({int(cl.x[j]) >> 6 for j in full})
    yc = int(cl.y[full[0]]) >> 6
    for xm in cols:
        for side in (-1, 1):
            yb = int(cl.branch(side, full[0])[1]) >> 6
            assert px(xm, yb) == 1, f"minimap column {xm}: no road on branch {side} (row {yb})"
        assert px(xm, yc) != 1, f"minimap column {xm}: the centre line between the branches is drawn"



def drive_lap(side: int, frames: int = 7000):
    """STREET CUP 1 (the HALCYON C), the rivals parked away at the green; the
    sweep's driver keeps to branch `side` through the split. Per tick: the
    car's position, its waypoint, lap and the race's place; the lap time."""
    import field_sweep as FS
    out = []
    with Session() as s:
        D.on_grid(s, event=EVENT, model=FS.CLASS_CAR[EVENT])
        D.to_green(s)
        D.rivals_away(s)
        path = s.g.load_path(TRACK)
        state = {"side": 0, "hold": 0, "flip": 0, "driver": "sweep", "branch": side}
        for _f in range(frames):
            cars = s.g.cars()
            c = cars[0]
            out.append((c["X"], c["Y"], c["WP"], c["LAP"], s.g.race("US_PLACE"), c["SURF"],
                        bool(s.g.race("US_EV") & EV_RESCUE)))
            if c["LAP"] >= 2 and c["WP"] >= 5:
                break
            s.m.advance(1, pad1=FS.pad_for(s.g, cars, path, state)[0])
        lapn = s.g.g8("US_LAPN")
        lapt = s.m.read_u16(W, s.at("US_LAPT"))
    return out, path, lapn, lapt


@pytest.mark.parametrize("side", [-1, 1])
def test_a_lap_on_either_branch_counts(side):
    """The player's car driven a whole lap on one branch of the split and on
    over the line: it goes down that branch (its position between the
    branches' centres, on its side, the whole way through), the race finds
    every waypoint of the split in turn (none skipped, none lost: no rescue),
    counts the lap at the line (CF_LAP 1 -> 2, a lap time stored), and the
    car is first (the rivals parked behind the line)."""
    trace, path, lapn, lapt = drive_lap(side)
    cl = geometry()
    sw = split_waypoints(path)
    assert not any(r[6] for r in trace), "the car was rescued"
    # which branch: where it was across the centre in the middle of the split
    mid = [r for r in trace if sw[len(sw) // 3] <= r[2] <= sw[2 * len(sw) // 3] and r[3] == 1]
    y0 = cl.y[cl.path_points()[sw[0]]]
    assert mid and all((r[1] - y0) * side > 40 for r in mid), \
        f"branch {side}: across the centre {sorted({int(r[1] - y0) for r in mid})}"
    # every waypoint of the split in turn
    seen = [r[2] for r in trace if r[3] == 1]
    order = [w for k, w in enumerate(seen) if k == 0 or w != seen[k - 1]]
    got = [w for w in order if sw[0] - 1 <= w <= sw[-1] + 1]
    assert got == list(range(sw[0] - 1, sw[-1] + 2)), f"the split's waypoints, in order: {got}"
    assert all(b - a in (1, 2, 1 - len(path)) for a, b in zip(order, order[1:])), \
        f"waypoints skipped: {[(a, b) for a, b in zip(order, order[1:]) if b - a not in (1, 2)]}"
    laps = [r[3] for r in trace]
    assert max(laps) >= 2 and laps == sorted(laps), "the lap was not counted"
    assert lapn >= 1 and 2400 < lapt < 4800, f"the lap time stored: {lapn} laps, {lapt} ticks"
    assert trace[-1][4] == 1, f"the place shown: {trace[-1][4]}"
    print(f"branch {side}: lap {lapt} ticks")


def test_the_warehouse_cannot_be_cut():
    """The island is walled: the player's car put on the line just before
    the fork at its top speed and steered at the centre line through the
    split (where its waypoints are), or 20 texels either side of it, from
    one restored state: every tick the car is on road or pavement — never
    over the warehouse — and it hits the wall (the race's wall event); it
    does not get through quicker than down either branch (or at all: the
    rescue puts it back on a branch)."""
    import test_forge_gt_round4 as R4
    path = play.Career.load_path(None, TRACK)
    sw = split_waypoints(path)
    fl = D.Track(TRACK)
    with Session() as s:
        D.on_grid(s, event=EVENT, model=2)
        D.to_green(s)
        D.rivals_away(s)
        r = R4.Runs(s, TRACK, sw[0] - 2, sw[-1] + 3, sw[0], side=-1)
        over = []

        def drive(lat, side):
            r._put()
            walls, t_end = 0, None
            for t in range(1, 1500):
                c = s.g.cars()[0]
                if c["WP"] == r.w1:
                    t_end = t
                    break
                if fl.surface(c["X"], c["Y"]) not in ROADLIKE:
                    over.append((lat, side, c["X"], c["Y"]))
                pad = D.steer_to(c, *play.aim(path, c["WP"] + 2, c, lat, side), dead=1.2)
                pad["b"] = True
                s.m.advance(1, pad1=pad)
                walls += bool(s.g.race("US_EV") & EV_WALL)
            return t_end, walls
        branches = [drive(0.0, side) for side in (-1, 1)]
        cuts = {lat: drive(lat, 0) for lat in (0.0, -20.0, 20.0)}
    print(f"the branches {branches}; at the island {cuts}")
    assert all(t for t, _w in branches), branches
    best = min(t for t, _w in branches)
    assert not over, f"the car over the warehouse: {over[:6]}"
    for lat, (t, walls) in cuts.items():
        assert walls > 0, f"aimed {lat} off the centre: no wall hit"
        assert t is None or t > best, f"aimed {lat} off the centre: through in {t}, a branch {best}"


# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def parked_races():
    """STREET CUP 1 and PRO TROPHY 3 with the player parked off the circuit
    (field_sweep.py --parked's way), two laps of the field: every rival's
    position, station, line and contact hold, every tick."""
    import field_sweep as FS
    import lines_model as LM
    import lines_watch as LW
    out = {}
    for event in (3, 8):
        rows, contacts = [], []
        with Session() as s:
            D.on_grid(s, event=event, model=FS.CLASS_CAR[event], settle=1)
            path = s.g.load_path(LAYOUT_OF[event])
            while s.g.race("US_PHASE") == 0:
                s.m.advance(1)
            clear, px, py = FS._far_from(path)
            base = s.at("US_CARS", "race")
            for name, v in (("PLACE", 6), ("AITOP", 0), ("SPD", 0), ("X", px), ("OX", px), ("Y", py),
                            ("OY", py)):
                s.m.write_bytes(W, base + FIELD[name] * 12, struct.pack("<H", v))
            prev, tick = s.g.cars(), s.g.race("US_TICKS")
            for k in range(60 * 110):
                s.m.advance(1)
                cars = s.g.cars()
                now = s.g.race("US_TICKS")
                contacts.extend((k, i, j, cars[i]["ST"]) for i, j in LW.kernel_contacts(prev, cars, now - tick))
                prev, tick = cars, now
                rows.append(cars[1:])
        out[event] = {"rows": rows, "contacts": contacts,
                      "tr": LM.Data(D.ASSETS, D.GEN / "fgt_lines.inc").track(LAYOUT_OF[event])}
    return out


@pytest.mark.parametrize("event", [3, 8], ids=D.event_id)     # (NEON HARBOR's first visit and its revisit)
def test_rivals_take_both_branches_on_the_tarmac_and_merge_without_contact(parked_races, event):
    """STREET CUP 1 and PRO TROPHY 3, the player parked: two laps of the
    field. Through the split every rival is on the branch its line is baked
    to (its side of the centre line by more than 40 texels: INSIDE on the
    inside of the Dog-Leg, MIDDLE and WIDE the other), both branches are
    used, no rival is ever over a tile of grass, sand or wall (the floor
    under its world position, every tick), and no two rivals touch (the
    kernel's own contact hold) from 16 stations before the fork to 32 past
    the merge."""
    r = parked_races[event]
    tr = r["tr"]
    fl = D.Track(LAYOUT_OF[event])
    cl = geometry(LAYOUT_OF[event])
    y0 = cl.y[cl.at_s(cl.splits[0][0])]
    lo, hi = tr.bs, tr.bs + tr.bn
    used, wrong, off = set(), [], []
    for rows in r["rows"]:
        for i, c in enumerate(rows, 1):
            if fl.surface(c["X"], c["Y"]) not in ROADLIKE:
                off.append((i, c["ST"], c["X"], c["Y"]))
            k = c["ST"] - lo
            if lo + tr.bn // 3 <= c["ST"] < hi - tr.bn // 3:
                side = 1 if tr.bside >> c["LN"] & 1 else -1
                used.add(side)
                if (c["Y"] - y0) * side < 40:
                    wrong.append((i, c["ST"], c["LN"], c["Y"]))
    near = [x for x in r["contacts"] if lo - 16 <= x[3] < hi + 32]
    print(f"event {event}: branches used {sorted(used)}; contacts {len(r['contacts'])} "
          f"({len(near)} at the split); off {len(off)}")
    assert used == {-1, 1}, f"branches used: {used}"
    assert not wrong, f"rivals not on their line's branch: {wrong[:6]}"
    assert not off, f"rivals off the tarmac: {off[:6]}"
    assert not near, f"rivals touching at the split: {near[:6]}"


def test_the_place_is_right_with_cars_on_both_branches():
    """The player's car and a rival on the other branch, level through the
    split, the rest parked behind: the place the race shows (US_PLACE) is
    2nd while the player is behind the rival (put 40 texels back) and 1st
    while it is ahead (put 40 texels on) — the running order through the split is distance down
    the straight, the same on either branch."""
    import field_sweep as FS
    path = play.Career.load_path(None, TRACK)
    sw = split_waypoints(path)
    places = {}
    for ahead in (-40, 40):
        with Session() as s:
            D.on_grid(s, event=EVENT, model=FS.CLASS_CAR[EVENT], settle=1)
            D.to_green(s)
            base = s.at("US_CARS", "race")
            cars = s.g.cars()
            eq = D.equates(D.GEN / "fgt_lines.inc")
            tr_side = {i: 1 if eq[f"FGT_LN_T{TRACK}_BSIDE"] >> cars[i]["HOME"] & 1 else -1
                       for i in range(1, 6)}
            # an INSIDE car, the one furthest up the grid (a parked car ahead
            # of it on the grid would hold it there)
            rival = max(i for i in range(1, 6) if cars[i]["HOME"] == 0)
            # park every rival but this one
            for n in range(1, 6):
                if n == rival:
                    continue
                for name in ("SPD", "AISPD", "TGT", "TGTE"):
                    s.m.write_bytes(W, base + FIELD[name] * 12 + n * 2, struct.pack("<H", 0))
            # the rival runs to the middle of the split
            for _f in range(60 * 90):
                c = s.g.cars()[rival]
                if c["WP"] >= sw[len(sw) // 2 - 2] and c["LAP"] == 1:
                    break
                s.m.advance(1, pad1={})
            c = s.g.cars()[rival]
            assert (c["Y"] - path[sw[0]][1]) * tr_side[rival] > 40, "the rival is not on its branch"
            # the player on the other branch, `ahead` texels down the straight from it
            x = c["X"] + ahead
            wp = max(i for i in sw if path[i][0] <= x)
            px_, py_ = play.aim(path, wp, None, side=-tr_side[rival])
            put_player(s, int(x), int(round(py_)), path[wp][2] << 8, c["SPD"], wp)
            s.m.write_bytes(W, base + FIELD["LAP"] * 12, struct.pack("<H", 1))
            seen = []
            for _f in range(40):
                me, ro = s.g.cars()[0], s.g.cars()[rival]
                pad = D.steer_to(me, *play.aim(path, me["WP"] + 2, me, side=-tr_side[rival]), dead=1.2)
                pad["b" if me["SPD"] < ro["SPD"] else "y"] = True
                s.m.advance(1, pad1=pad)
                seen.append((s.g.race("US_PLACE"), s.g.cars()[0]["X"] - s.g.cars()[rival]["X"]))
            places[ahead] = seen
    print({k: v[-5:] for k, v in places.items()})
    # (the rival may pull away or be caught: what is asserted is the place
    # against where the two cars really are, on the frames it is settled)
    for start, want in ((-40, 2), (40, 1)):
        tail = places[start][-10:]
        assert all((d < 0) == (start < 0) and abs(d) >= 2 for _p, d in tail), \
            f"put {start} texels from the rival, the cars ended {tail}"
        assert [p for p, _d in tail] == [want] * 10, f"put {start} texels from the rival: {tail}"



@pytest.mark.parametrize("side", [-1, 1])
def test_wrong_way_and_the_rescue_work_on_either_branch(side):
    """On each branch, in the middle of the split: the player's car driven
    against the lap there is wrong way (US_WRONG counts to the banner's
    hold) and driven with it is not; a rescue (SELECT) there puts it back
    at a waypoint ON THAT BRANCH — on road or pavement, on its side of the
    centre line, facing down the lap, at rest (fgt_race.asm fgtr_wp_pt_far)
    — never in the warehouse; and so does the stuck rule's rescue for the
    car pinned on the throttle against the island's wall."""
    hold = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["FGT_WRONG_HOLD"]
    path = play.Career.load_path(None, TRACK)
    sw = split_waypoints(path)
    fl = D.Track(TRACK)
    w = sw[len(sw) // 2]
    y0 = path[w][1]
    with Session() as s:
        D.on_grid(s, event=EVENT, model=2)
        D.to_green(s)
        D.rivals_away(s)
        x, y = (int(round(v)) for v in play.aim(path, w, None, side=side))
        hd = path[w][2] << 8
        # ---- against the lap, then with it
        put_player(s, x, y, (hd + 0x8000) & 0xFFFF, 0, w - 1)
        worst = 0
        for _f in range(hold + 30):
            s.m.advance(1, pad1={"b": True})
            worst = max(worst, s.g.race("US_WRONG"))
        assert worst >= hold, f"branch {side}: against the lap, US_WRONG only reached {worst}"
        put_player(s, x, y, hd, 0, w - 1)
        s.m.advance(hold + 30, pad1={"b": True})
        assert s.g.race("US_WRONG") == 0, f"branch {side}: down the lap reads wrong way"
        # ---- SELECT
        put_player(s, x, y, hd, 600, w)
        s.m.advance(20, pad1={"b": True})
        s.m.advance(1, pad1={"select": True})
        assert s.g.race("US_EV") & EV_RESCUE, "SELECT did nothing"
        c = s.g.cars()[0]
        assert fl.surface(c["X"], c["Y"]) in ROADLIKE and (c["Y"] - y0) * side > 40, \
            f"branch {side}: rescued to ({c['X']}, {c['Y']}), surface {fl.surface(c['X'], c['Y'])}"
        assert c["SPD"] == 0 and c["H"] == hd and c["X"] <= x + 120, c
        # ---- pinned on the throttle against the island's wall: the stuck rule
        s.m.advance(30, pad1={})
        put_player(s, x, int(round(y - side * 30)), (hd - side * 0x4000) & 0xFFFF, 0, w)
        rescued = None
        for _f in range(400):
            s.m.advance(1, pad1={"b": True})
            if s.g.race("US_EV") & EV_RESCUE:
                rescued = s.g.cars()[0]
                break
        assert rescued is not None, f"branch {side}: a car pinned at the island was never rescued"
        assert fl.surface(rescued["X"], rescued["Y"]) in ROADLIKE and (rescued["Y"] - y0) * side > 40, \
            f"branch {side}: the stuck rescue put it at ({rescued['X']}, {rescued['Y']})"


# --- the owner's no-shortcut rule: neither branch is quicker, for any car --------
PROBE_W0, PROBE_W1, PROBE_END = 105, 142, 118   # ~430 texels before Signal Tower; past the merge
NOISE = 3                                       # ticks: 0.05 s, the research's target


@pytest.mark.parametrize("model", [0, 5, 7])     # PICO 13, MERIDIAN GT, AEGIR LM (stock)
def test_neither_branch_is_quicker_for_any_car(model):
    """The owner's binding rule: neither branch may be quicker than the other
    for any class of car beyond measurement noise. From ONE restored state
    (test_forge_gt_round4.Runs: work RAM written back before every run) the
    player's car is put on the line ~430 texels before Signal Tower at its
    top speed and driven through the corner, the fork, one branch and the
    merge to a waypoint past it, timed in race ticks: field_sweep's three
    drivers as they drive and braked runs (to five speeds round the
    corner's best, from one waypoint), the same set on each branch. The
    quickest run on each branch within NOISE ticks of the other's (neither
    branch is a shortcut), every run clean (no tick off the tarmac; a wall
    slide is accepted, the owner's decision 1), and every pair of mirror
    runs that are both WALL-FREE within NOISE of each other — as is the
    quickest wall-free run on each branch. Measured at int9: PICO 13 586 /
    587, MERIDIAN GT 448 / 449, AEGIR LM 396 / 398 (a finer braking search;
    the record §7 "int9").

    Int12: int11 made NEON HARBOR's pavement wall (the one-cell painted
    strip between the road's edge and the walls), so the walls now stand
    at the road's edge, and their tile lattice is not mirror-exact where
    the pavement was: a single braked run that rides a wall differs between
    the branches by 4-18 ticks (46 wall ticks against 34) while each
    branch's best still matches the other's within NOISE. A wall slide's
    time is the wall's lattice, not the branch, so a mirror pair is compared
    only where neither run touches a wall; the bests are compared whatever
    they touch."""
    import gen_game_data as CAT
    import test_forge_gt_round4 as R4
    vc = math.sqrt(CAT.a_lat(CAT.CARS[model][6][2]) * 100.0) * 256
    res = {}
    with Session() as s:
        R4.onto_grid(s, EVENT, model=model)
        D.to_green(s)
        D.rivals_away(s)
        for side in (-1, 1):
            r = R4.Runs(s, TRACK, PROBE_W0, PROBE_W1, PROBE_END, side=side)
            runs = {f"{d} as it drives": r.driver(d, side=side) for d in ("late", "late15", "sweep")}
            for k in (1.2, 1.26, 1.3, 1.34, 1.4):
                runs[f"braked {k}"] = r.aim(2, 0.0, PROBE_W0 + 7, int(vc * k), side=side)
            res[side] = runs
    print(f"model {model}: " + "; ".join(f"{k} {res[-1][k][0]}/{res[1][k][0]} "
                                         f"(wall {res[-1][k][4]}/{res[1][k][4]})" for k in res[-1]))
    for side, runs in res.items():
        assert all(v[0] and not v[1] for v in runs.values()), f"branch {side}: a run off the tarmac {runs}"
    best = {side: min(v[0] for v in runs.values()) for side, runs in res.items()}
    assert abs(best[-1] - best[1]) <= NOISE, f"model {model}: the branches' best {best}"
    # (int12) mirror pairs where neither run touches a wall (r[4]: wall ticks)
    free = [k for k in res[-1] if not res[-1][k][4] and not res[1][k][4]]
    print(f"model {model}: wall-free mirror pairs {free}")
    assert len(free) >= 3, f"model {model}: only {len(free)} wall-free mirror pairs: {res}"
    for k in free:
        assert abs(res[-1][k][0] - res[1][k][0]) <= NOISE, f"model {model} {k}: {res[-1][k]} / {res[1][k]}"
    bfree = {side: min(v[0] for v in runs.values() if not v[4]) for side, runs in res.items()}
    assert abs(bfree[-1] - bfree[1]) <= NOISE, f"model {model}: the branches' best wall-free {bfree}"
