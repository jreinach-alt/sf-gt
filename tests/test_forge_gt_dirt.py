"""forge_gt (SUPERFORGE GT) — int9: SUNSET BAY's wide straights and RED MESA's
dirt (the owner: "wider in certain straightaways on the first race ... but
narrow into the curve"; "Dirt surface ... and varied tire handling where your
grip becomes very important ... at least one straight section and portions of
one or two curves").

runtime: about three minutes (one emulator: two short drives from one
restored state, and the first forty seconds of a RED MESA race).

What each test reads, and why it is the output:

  * the floor: the world map and surface table the ROM includes
    (build/assets/fgt/fgt_world.bin, fgt_surfaces.bin) under the centre line
    and across the road — the tiles a car's surface is read from, not the
    definition that asked for them;
  * the bake: the dirt cells the kernel reads (fgt_lines.inc, the lnb copy)
    against the definition's dirt stations;
  * the physics: the player's car, placed on RED MESA's dirt straight and on
    a tarmac straight from the same restored state, driven by the same pad:
    its surface code, speed and direction of travel tick by tick against the
    driving model restated in Python (tests/fgt_model.py, which now has the
    dirt rules), and the numbers that show what dirt does (the turn of the
    direction of travel a tick, the speed gained and shed) dirt against tarmac;
  * the rivals: every follower on a dirt cell in a real race — its line's
    surface, its car's surface, and the pace it was given (the line's code
    times its DIRT pace scale), and that none is ever on grass, sand or a wall.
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
import numpy as np  # noqa: E402  (after the emulator core: see fgt_drive)
import fgt_model as M  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import play  # noqa: E402
import track_defs  # noqa: E402
import trackgeom as TG  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

SURF_ROAD, SURF_KERB, SURF_GRASS, SURF_SAND, SURF_WALL, SURF_START, SURF_PIT, SURF_DIRT = range(8)
ROADLIKE = (SURF_ROAD, SURF_START, SURF_PIT)
EV_WALL, EV_CONTACT = 1 << 5, 1 << 6
FIELD = {n: i for i, n in enumerate(play.FIELDS)}
SUNSET, MESA = 0, 3
STREET_CUP_2 = 4                 # RED MESA (gen_game_data EVENTS)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def floor(track: int):
    """(world tile ids 512 x 512, surface per tile id) as the ROM includes them."""
    world = np.frombuffer((D.ASSETS / "fgt_world.bin").read_bytes()[track * 0x40000:(track + 1) * 0x40000],
                          dtype=np.uint8).reshape(512, 512)
    surf = np.frombuffer((D.ASSETS / "fgt_surfaces.bin").read_bytes()[track * 256:(track + 1) * 256],
                         dtype=np.uint8)
    return world, surf


def surface_at(world, surf, x, y):
    return surf[world[(np.floor(y).astype(int) % 4096) >> 3, (np.floor(x).astype(int) % 4096) >> 3]]


# ---------------------------------------------------------------------------
def test_red_mesas_floor_is_dirt_over_the_dry_wash_and_nowhere_else():
    """RED MESA's built floor: across the road (centre and up to 12 texels
    inside each edge) every texel of its dirt stretch (track_defs `dirt`, 16
    texels in from each end: the boundary is tile-quantised) reads the dirt
    code; outside the stretch (16 texels clear of it) none does; and no other
    circuit has a dirt tile at all."""
    cl = TG.from_def(track_defs.TRACKS[MESA])
    (a, b), = cl.dirt_ranges
    world, surf = floor(MESA)
    inside = (cl.s >= a + 16) & (cl.s < b - 16)
    outside = (cl.s < a - 16) | (cl.s >= b + 16)
    seen = {}
    for lat_k in (-1.0, -0.5, 0.0, 0.5, 1.0):
        lat = lat_k * (cl.hw - 12.0)
        x, y = cl.x + np.cos(cl.h) * lat, cl.y + np.sin(cl.h) * lat
        s = surface_at(world, surf, x, y)
        bad_in = np.nonzero(inside & (s != SURF_DIRT))[0]
        assert len(bad_in) == 0, f"lat {lat_k}: not dirt inside the stretch at s {cl.s[bad_in[:5]]} ({s[bad_in[:5]]})"
        bad_out = np.nonzero(outside & (s == SURF_DIRT))[0]
        assert len(bad_out) == 0, f"lat {lat_k}: dirt outside the stretch at s {cl.s[bad_out[:5]]}"
        seen[lat_k] = int((inside & (s == SURF_DIRT)).sum())
    assert min(seen.values()) > 2000, seen
    for t in range(6):
        if t != MESA:
            w, sf = floor(t)
            assert SURF_DIRT not in set(sf[np.unique(w)].tolist()), f"track {t} has dirt tiles"
    # the floor stays within its 256 tiles
    for t in (SUNSET, MESA):
        used = D.equates(D.ASSETS / f"fgt_track{t}_meta.inc")[f"FGT_TRACK{t}_TILES_USED"]
        assert used <= 256
        print(f"track {t}: {used} floor tiles")


def road_extent(world, surf, cl, j, side, kerb=True):
    """texels from the centre line to the first texel on `side` (-1 left, +1
    right) at dense sample j, on the built floor, that is not the road, a
    kerb (unless `kerb` is False), the start line or dirt (painted run-off is
    a verge here)."""
    for d in np.arange(0.0, 60.0, 0.5):
        x = cl.x[j] + math.cos(cl.h[j]) * d * side
        y = cl.y[j] + math.sin(cl.h[j]) * d * side
        if surface_at(world, surf, np.array([x]), np.array([y]))[0] not in (
                (SURF_ROAD, SURF_KERB, SURF_START, SURF_DIRT) if kerb else (SURF_ROAD, SURF_START, SURF_DIRT)):
            return d
    return 60.0


def test_sunset_bays_long_straights_are_wide_and_narrow_into_the_bends():
    """SUNSET BAY's built floor: on each of its five straights of 560 texels
    and more (not the start straight), at the straight's middle the road
    reaches past the normal width either side of the centre line (68 wide, the
    definition's half width 34; at least 29 either side and 64 across, a
    tile being surfaced by its majority); within 20 texels
    of either end — into the bend — and through every bend the normal 48
    (the tarmac to the kerb or the verge: at most 56 across, the edge being
    cut on 8-texel tiles). The other five circuits keep the normal width off
    their start straights."""
    tdef = track_defs.TRACKS[SUNSET]
    cl = TG.from_def(tdef)
    world, surf = floor(SUNSET)
    w = tdef["widths"]
    wide = [i for i, p in enumerate(cl.pieces) if i and p.kind == "S" and p.length >= w["min_len"]]
    assert len(wide) == 5
    for i in wide:
        a, b = cl.piece_range(i)
        mid = cl.at_s((a + b) / 2)
        got = [road_extent(world, surf, cl, mid, sd) for sd in (-1, 1)]
        # (a tile is surfaced by its majority: an edge tile mostly verge
        # reads grass up to ~4 texels inside the edge)
        assert min(got) >= 29 and sum(got) >= 64, \
            f"straight {i} (s {a:.0f}..{b:.0f}): the road at its middle {got}"
        for s_end in (a + 20, b - 20):
            j = cl.at_s(s_end)
            got = [road_extent(world, surf, cl, j, sd, kerb=False) for sd in (-1, 1)]
            assert sum(got) <= 56, f"straight {i}: the road {s_end - a:.0f} into it {got}"
        print(f"straight {i}: s {a:.0f}..{b:.0f}, half width {cl.hw[mid]:.1f} at its middle")
    for i, p in enumerate(cl.pieces):
        if p.kind == "A":
            a, b = cl.piece_range(i)
            j = cl.at_s((a + b) / 2)
            got = [road_extent(world, surf, cl, j, sd, kerb=False) for sd in (-1, 1)]
            assert sum(got) <= 56, f"bend at control point {p.vertex}: the road {got}"
    for t in range(6):
        if t == SUNSET:
            continue
        c = TG.from_def(track_defs.TRACKS[t])
        assert np.allclose(c.hw[c.piece != 0], TG.ROAD_HALF), f"track {t} is wider off its start straight"


def test_the_kernels_dirt_cells_are_the_dirt_stations():
    """The cells the kernel paces as dirt (fgt_lines.inc FGT_LN_T3_DF..DT,
    copied into the race's lnb by fgtl_arm) cover RED MESA's dirt stretch and
    no more than a cell either side; every other circuit has none."""
    eq = D.equates(D.GEN / "fgt_lines.inc")
    for t in range(6):
        df, dt = eq[f"FGT_LN_T{t}_DF"], eq[f"FGT_LN_T{t}_DT"]
        if t != MESA:
            assert df == dt == 0, f"track {t}: dirt cells {df}..{dt}"
            continue
        cl = TG.from_def(track_defs.TRACKS[t])
        (a, b), = cl.dirt_ranges
        S = eq[f"FGT_LN_T{t}_S"]
        st = cl.length / S
        c_a, c_b = a / st / 2, b / st / 2                 # the stretch, in cells
        assert c_a - 2 <= df <= c_a and c_b <= dt <= c_b + 2, (df, dt, c_a, c_b)


# ---- the physics -----------------------------------------------------------
def waypoint_at(path, cl, s):
    n = len(path)
    return int(round(s / (cl.length / n))) % n


class Drive:
    """The player's car on RED MESA (STREET CUP 2), the rivals parked; work
    RAM read once at the green and written back before each run (every run
    from one state: tests/test_forge_gt_round4.py Runs)."""

    def __init__(self, s: Session, model: int, parts=0):
        self.s = s
        D.on_grid(s, STREET_CUP_2, model=model, parts=parts)
        D.to_green(s)
        D.rivals_away(s)
        s.m.advance(1, pad1={})
        self.snap = s.m.read_region(W)
        self.path = s.g.load_path(MESA)
        self.base = s.at("US_CARS", "race")
        self.joy_at = s.at("ES_INP_CUR")

    def run(self, w: int, spd: int, script, T):
        s = self.s
        s.m.write_bytes(W, 0, self.snap)
        x, y, hd = self.path[w][0], self.path[w][1], self.path[w][2]
        for name, v in (("X", x), ("Y", y), ("OX", x), ("OY", y), ("FX", 128), ("FY", 128),
                        ("H", hd << 8), ("VD", hd << 8), ("SPD", spd), ("SPF", 0),
                        ("WP", (w - 1) % len(self.path)), ("STUCK", 0), ("LOST", 0)):
            s.m.write_bytes(W, self.base + FIELD[name] * 12, struct.pack("<H", v))
        s.m.advance(1, pad1={})                       # the car reads the surface it stands on
        trace, after = [], s.g.cars()[0]
        for frames, pad in script:
            for _ in range(frames):
                before = after
                s.m.advance(1, pad1=pad)
                after = s.g.cars()[0]
                joy = s.m.read_u16(W, self.joy_at)
                ev = s.g.race("US_EV")
                assert not ev & (EV_WALL | EV_CONTACT), f"tick {len(trace)}: a wall or a contact"
                want = M.mirror(before, joy, T)
                got = {k: after[k] for k in want}
                assert got == want, (f"tick {len(trace)}: SURF {before['SURF']} joy {joy:04x}: "
                                     f"the model {want}, the ROM {got}")
                trace.append(dict(before=before, after=after, joy=joy, slip=s.g.race("US_SLIP")))
        return trace


# a lift-free sweep: the direction of travel turns at the tyres' limit
SCRIPT = [(30, {"b": True}), (24, {"b": True, "right": True}), (12, {"y": True})]


def test_dirt_drives_on_its_own_grip_pull_and_brakes():
    """The player's BISON V8 (stock: GRIP 4), placed at the same speed on
    RED MESA's dirt straight (after the Narrows) and on a tarmac straight
    (after the Rim), the same pad: 30 ticks of throttle, 24 of throttle and
    held RIGHT, 12 of brake. Every tick against the driving model with dirt's
    rules (fgt_model.mirror: GRIPD, 3/4 of the pull, 13/16 of the brakes,
    the 10-degree held slip) — and the surface the car reads: dirt (7) on
    every tick of the dirt run, never "off the road". Then what dirt does,
    from the two traces: the direction of travel turns less a tick under the
    held RIGHT (GRIPD against GRIP at the band), the throttle gains about
    3/4 as much, the brakes shed 13/16 as much, and the nose leads the
    tyres by more than tarmac's 4 degrees (the car drifts)."""
    cl = TG.from_def(track_defs.TRACKS[MESA])
    lv = M.levels(3)
    T = M.Rows(lv, 3)                   # (int10: the gearing's rows are the car's own)
    with Session() as s:
        d = Drive(s, 3)
        spd = 3 * 256
        dirt = d.run(waypoint_at(d.path, cl, 4900), spd, SCRIPT, T)
        tarmac = d.run(waypoint_at(d.path, cl, 2700), spd, SCRIPT, T)
    assert all(t["before"]["SURF"] == SURF_DIRT for t in dirt[1:]), \
        f"surfaces on the dirt run: {sorted({t['before']['SURF'] for t in dirt})}"
    assert all(t["before"]["SURF"] in (SURF_ROAD, SURF_KERB) for t in tarmac[1:])

    def gain(tr, a, b):
        return tr[b - 1]["after"]["SPD"] - tr[a]["before"]["SPD"]

    def turn(tr, a, b):
        return sum(abs(((t["after"]["VD"] - t["before"]["VD"] + 32768) & 0xFFFF) - 32768) for t in tr[a:b]) / (b - a)
    g_d, g_t = gain(dirt, 0, 30), gain(tarmac, 0, 30)
    v_d, v_t = turn(dirt, 34, 54), turn(tarmac, 34, 54)
    b_d, b_t = -gain(dirt, 54, 66), -gain(tarmac, 54, 66)
    slip_d = max(t["slip"] for t in dirt[30:54])
    slip_t = max(t["slip"] for t in tarmac[30:54])
    deg = 360.0 / 65536
    print(f"throttle, 30 ticks from {spd}: dirt +{g_d}, tarmac +{g_t} ({g_d / g_t:.3f})")
    print(f"held RIGHT: the travel turns {v_d * deg:.3f} deg a tick on dirt, {v_t * deg:.3f} on tarmac "
          f"({v_d / v_t:.3f})")
    print(f"brakes, 12 ticks: dirt -{b_d}, tarmac -{b_t} ({b_d / b_t:.3f})")
    print(f"the nose's lead: dirt {slip_d * deg:.1f} deg, tarmac {slip_t * deg:.1f} deg")
    assert 0.70 <= g_d / g_t <= 0.80
    band = min(dirt[40]["before"]["SPD"] >> 7, 15)
    want = T.grip_dirt[band] / T.grip[band]
    assert v_d / v_t < 0.9 and abs(v_d / v_t - want) < 0.12, (v_d / v_t, want)
    assert 0.75 <= b_d / b_t <= 0.85
    assert slip_d * deg > 6.0 and slip_t * deg <= 4.1


def test_rivals_pace_the_dirt_on_their_dirt_scale_and_stay_on_it():
    """A whole start of STREET CUP 2 (NORMAL, the player parked on the grid):
    for the first 45 s, every rival on a dirt cell of its line — the cell
    and line its pace was set for (CF_CELL) — has its line's surface dirt
    (CF_LSURF), reads dirt under it when on its line (CF_SURF), and was paced
    at the line's code times its DIRT pace scale (CF_TGT = code x CF_AISPDD
    >> 4, never past its top: lines_model's target), which is below what its
    tarmac scale would give there; and none is ever on grass, sand or a wall
    (the floor under it)."""
    import lines_model as LM
    tr = LM.Data(D.ASSETS, D.GEN / "fgt_lines.inc").track(MESA)
    world, surf = floor(MESA)
    with Session() as s:
        D.on_grid(s, STREET_CUP_2, model=3)
        D.to_green(s)
        seen, off = 0, 0
        for _ in range(45 * 60 // 4):
            s.m.advance(4, pad1={})
            for c in s.g.cars()[1:]:
                cell, line = c["CELL"] & 511, c["CELL"] >> 9
                if c["CELL"] == 0xFFFF or line >= 5:
                    continue
                k = surface_at(world, surf, np.array([c["X"]]), np.array([c["Y"]]))[0]
                off += SURF_GRASS <= k <= SURF_WALL
                if not tr.dirt(cell):
                    assert c["LSURF"] == SURF_ROAD
                    continue
                seen += 1
                assert c["LSURF"] == SURF_DIRT
                if abs(((c["LAT"] + 32768) & 0xFFFF) - 32768) < 2 * 256 and c["MK"] == 0:
                    assert c["SURF"] == SURF_DIRT, c
                want = min((tr.code(line, cell) * c["AISPDD"]) >> 4, c["AITOP"])
                assert c["TGT"] == want, (c["TGT"], want, cell, line)
                assert c["AISPDD"] < c["AISPD"]
    print(f"{seen} rival samples on dirt cells; {off} off the road")
    assert seen > 200 and off == 0
