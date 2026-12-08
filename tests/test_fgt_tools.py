"""forge_gt (SUPERFORGE GT) — the build's own numbers, without a console.

runtime: ~5 min (the fields' designer simulates every candidate's lap; the
rest ~15 s). Pure Python over the generators' output and the ROM image.

  the image   every generated blob is in the ROM at the offset the allocator
              gave it, byte for byte (the art converters' files -> pack.py ->
              the .incbin claim sites): what the engine indexes is what the
              tools wrote
  the model   what the stat tables MEAN, asked through the driving model
              (tests/fgt_model.py): every TOP level has its own top speed and
              the car reaches it; every ACC level is quicker than the last;
              grip, braking and steering rise with their levels
  the camera  the baked pose rows are the rotation they claim, at the
              pinhole's scale, and the projection tables agree with
              tools/fgt/geometry.py at every index
  the career  the catalogue is playable: every part does something, needs
              only an earlier part of its own kind, fits the save's 24-bit
              mask; events name real circuits and cars and pay less down the
              order; the first car is affordable from a new career
  the fields  every event's field is what tools/fgt/field_design.py designs
              for it (--design --keep-leaders): no hand edits, no tables
  the packs   the minimap survives packing into 32 tiles; the race's OBJ
              sheet is laid out where the engine's equates say
"""
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
import fgt_model as M  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import gen_tables as TAB  # noqa: E402
import geometry as G  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


@pytest.fixture(scope="module")
def image():
    jmap = json.loads((D.GEN / "symbol_map.json").read_text())
    return D.ROM.read_bytes(), {p["sym"]: p for p in jmap["globals"] if p["class"] == "rom"}


# =============================================================================
# the image
# =============================================================================
def test_every_generated_blob_is_in_the_rom_where_the_allocator_put_it(image):
    rom, syms = image
    checked = 0
    for sym, p in sorted(syms.items()):
        # (the audio export's windows — the spill and, since the sample banks,
        # fgt_tad_bank<w> — are filled by its own ca65 unit: no build/assets
        # file. This test had failed on ES_R_FGT_TAD_BANK121 since those
        # claims landed; found when the new tracks ran the module)
        if not sym.startswith("ES_R_FGT_") or sym.startswith("ES_R_FGT_TAD_"):
            continue
        name = sym[len("ES_R_"):].lower()
        chunk = None
        if p.get("kind") == "chunk":
            name, t = name.rsplit("_t", 1)
            chunk = int(t)
        f = D.ASSETS / f"{name}.bin"
        assert f.exists(), f"{sym}: no generated file {f.name}"
        data = f.read_bytes()
        if chunk is not None:
            data = data[chunk * 32768:(chunk + 1) * 32768]
        assert len(data) <= p["size"], f"{sym}: {f.name} is larger than its claim"
        got = rom[p["start"]:p["start"] + len(data)]
        assert got == data, f"{sym}: the ROM at ${p['start']:06X} is not {f.name}"
        pad = rom[p["start"] + len(data):p["start"] + p["size"]]
        assert not any(pad), f"{sym}: the padding after {f.name} is not zero"
        checked += 1
    assert checked > 120, f"only {checked} blobs were checked"


def test_the_build_is_reproducible_from_its_sources(tmp_path):
    """The generators are deterministic: run again into a scratch directory,
    the tables and the catalogue come out byte-identical."""
    out, inc = tmp_path / "a", tmp_path / "i"
    for tool in ("gen_tables.py", "gen_game_data.py"):
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tools" / "fgt" / tool),
                            str(out), str(inc)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
    for f in ("fgt_poses.bin", "fgt_sin.bin", "fgt_proj_y.bin", "fgt_proj_k.bin",
              "fgt_proj_t.bin", "fgt_bear.bin", "fgt_stats.bin"):
        assert (out / f).read_bytes() == (D.ASSETS / f).read_bytes(), f
    for f in ("fgt_camera.inc", "fgt_game.inc", "fgt_game_strings.inc"):
        assert (inc / f).read_text() == (D.GEN / f).read_text(), f


# =============================================================================
# the model
# =============================================================================
def flat_out(lv, model, slot=0, ticks=9000):
    T = M.Rows(lv, model, slot)
    st = dict(SPD=0, SPF=0, H=0, VD=0, SURF=0)
    to_two = None
    for i in range(ticks):
        st.update(M.mirror(st, M.JOY_B, T))
        if to_two is None and st["SPD"] >= 512:
            to_two = i
    return st["SPD"], to_two, T


def gear_slots(model):
    return (0, 1) if any(CAT.PARTS[p][1] == "GEARBOX" for p in CAT.valid_parts(model)) else (0,)


def test_every_top_level_has_its_own_top_speed_and_the_car_reaches_it():
    """The bug this pins: a top speed that fell in the upper half of a speed
    band was never reached (the band's acceleration was sampled at its centre,
    past the top speed), so two neighbouring TOP levels drove alike and a
    gearing part could do nothing. Since int9 a car's curve is its own engine
    and gearbox (tools/fgt/gearing.py), so: every car, with its own box and
    with its class's gearbox part, at every TOP level it can have (stock to
    ceiling), flat out from rest settles at its top speed — the level's,
    or (CLOSE RATIOS without another TOP part: its fifth runs out of revs
    first) CLOSE_TOP of it — and the top speeds rise level by level."""
    import gearing as GR
    for model, car in enumerate(CAT.CARS):
        lo, hi = CAT.top_range(model)
        for slot in gear_slots(model):
            tops = []
            for top in range(lo, hi + 1):
                v, _t, T = flat_out([car[6][0], top, 5, 5, 5], model, slot)
                assert v == T.vmax, f"{car[0]} slot {slot} top {top}: flat out settles at {v}, the row says {T.vmax}"
                share = GR.CLOSE_TOP if slot and car[1] == "C" and top <= car[6][1] + 1 else 1.0
                assert abs(v / 256.0 - CAT.vmax(top) * share) < 0.01, (car[0], slot, top, v)
                tops.append(v)
            assert all(b > a for a, b in zip(tops, tops[1:])), f"{car[0]} slot {slot}: top speeds {tops}"


def test_every_acc_level_is_quicker_than_the_one_below():
    for model, car in enumerate(CAT.CARS):
        top = car[6][1]
        times = [flat_out([acc, top, 5, 5, 5], model, ticks=2000)[1] for acc in range(CAT.LEVELS)]
        assert all(t is not None for t in times), car[0]
        assert all(b < a for a, b in zip(times, times[1:])), f"{car[0]}: ticks to 2 texels/tick by ACC: {times}"
        assert times[0] > times[-1] * 2, f"{car[0]}: sixteen levels of engine barely matter: {times}"


def test_grip_braking_and_steering_rise_with_their_levels():
    rows = [M.Rows([5, 5, k, k, k], 0) for k in range(CAT.LEVELS)]
    for band in range(1, CAT.BANDS):
        assert all(b.grip[band] > a.grip[band] for a, b in zip(rows, rows[1:])), f"grip, band {band}"
        assert all(b.steer[band] >= a.steer[band] for a, b in zip(rows, rows[1:])), f"steer, band {band}"
    assert all(b.steer[4] > a.steer[4] for a, b in zip(rows, rows[1:]))
    assert all(b.brake >= a.brake for a, b in zip(rows, rows[1:]))
    assert rows[-1].brake > rows[0].brake * 1.5
    # the slide exists: at speed, the nose can turn faster than the tyres on every car
    for model in range(len(CAT.CARS)):
        T = M.Rows(M.levels(model), model)
        assert any(T.steer[b] > T.grip[b] for b in range(4, CAT.BANDS)), \
            f"{CAT.CARS[model][0]} can never slide"


# =============================================================================
# the camera
# =============================================================================
def test_pose_rows_are_the_cameras_rotation_at_the_pinholes_scale():
    blob = (D.ASSETS / "fgt_poses.bin").read_bytes()
    assert len(blob) == G.POSES * G.POSE_STRIDE
    for p in range(0, G.POSES, 7):
        th = 2 * math.pi * p / G.POSES
        q = (p - G.POSES // 4) % G.POSES         # the C/D channel reads this row
        for k in (0, 1, 17, 64, G.POSE_UNIQUE - 1, G.POSE_UNIQUE, G.POSE_ROWS - 1):
            a, b = struct.unpack_from("<2h", blob, p * G.POSE_STRIDE + k * 4)
            c, d = struct.unpack_from("<2h", blob, q * G.POSE_STRIDE + k * 4)
            # a row of its own: its line's scale; a pair-shared row: the scale
            # at the middle of its two lines
            line = G.SEAM + (k if k < G.POSE_UNIQUE else G.POSE_UNIQUE + 2 * (k - G.POSE_UNIQUE) + 0.5)
            s = G.scale_at(line) * 256.0
            for got, want in ((a, s * math.cos(th)), (b, -s * math.sin(th)),
                              (c, s * math.sin(th)), (d, s * math.cos(th))):
                assert abs(got - want) <= 1.0, f"pose {p} line {k}: {got} vs {want:.2f}"


def test_the_pair_shared_floor_rows_stay_within_a_quarter_line_of_the_pinhole():
    """Camera d's floor is 152 lines in 128-row poses: the bottom 48 lines
    share a row in pairs. On every floor line the distance the PPU draws
    (the pivot's distance plus the row's scale times the lines to the pivot)
    lands within a quarter of a line of the pinhole's, and within 0.6 px
    sideways at the screen's edge; the rows above the pairs are exact."""
    assert G.FLOOR_LINES == G.POSE_UNIQUE + 2 * G.POSE_PAIRS and G.POSE_ROWS * 4 == G.POSE_STRIDE
    for sy in range(G.SEAM, G.SCREEN_H):
        off = G.line_of(G.drawn_fwd(sy)) - sy
        side = abs(G.drawn_scale(sy) / G.scale_at(sy) - 1) * 128
        if sy < G.SEAM + G.POSE_UNIQUE:
            assert abs(off) < 1e-9 and side < 1e-9, sy
        else:
            assert abs(off) <= 0.25 and side <= 0.6, (sy, off, side)


def test_projection_tables_are_the_geometry_at_every_index():
    ys = (D.ASSETS / "fgt_proj_y.bin").read_bytes()
    ks = struct.unpack(f"<{TAB.PROJ_N}H", (D.ASSETS / "fgt_proj_k.bin").read_bytes())
    ts = (D.ASSETS / "fgt_proj_t.bin").read_bytes()
    seen_tiers = set()
    for i in range(TAB.PROJ_N):
        v = i / 4.0 if i < TAB.PROJ_NEAR else float(TAB.PROJ_SPLIT + i - TAB.PROJ_NEAR)
        if v < 1.0:
            assert ys[i] == 0
            continue
        line = G.line_of(v)
        if G.SEAM <= line <= 250:
            assert abs(ys[i] - line) <= 0.5
            assert ts[i] == G.tier_for(v)
            seen_tiers.add(ts[i])
            assert abs(ks[i] / 256.0 - G.FOCAL / v) <= 1 / 256.0
        else:
            assert ys[i] == 0
    assert seen_tiers == set(range(G.N_TIERS))
    # the player's own car is the nearest tier, at the car line
    i = round(G.CAR_FWD * 4)
    assert ts[i] == 0 and abs(ys[i] - G.CAR_LINE) <= 1


# =============================================================================
# the career
# =============================================================================
def test_the_catalogue_is_playable():
    assert len(CAT.PARTS) <= 24, "the save's parts mask is 24 bits"
    assert len(CAT.CARS) == 8 and len(CAT.EVENTS) == 12
    for i, (name, cat, price, st, hp, kg, tier) in enumerate(CAT.PARTS):
        assert any(st) or hp or kg, f"{name} changes nothing"
        assert cat in CAT.CATEGORIES and 0 < price < 100_000_000
        # every part is bought on its own, in any order (the owner's play-test:
        # a fixed order of upgrading left no way to go for acceleration and
        # top speed first); its last field is its tier now, not a `needs`
        assert tier in CAT.TIERS, f"{name}: tier {tier!r}"
    for model, (name, _cls, hp, kg, _drv, price, st) in enumerate(CAT.CARS):
        assert all(0 <= v < CAT.LEVELS for v in st)
        best = M.levels(model, range(len(CAT.PARTS)))
        assert sum(best) > sum(st), f"{name}: its parts add nothing"
    prices = [c[5] for c in CAT.CARS]
    assert prices == sorted(prices) and prices[0] <= CAT.START_CREDITS
    for name, track, laps, _cls, prizes, rivals in CAT.EVENTS:
        assert 0 <= track < 12 and 1 <= laps <= 9 and len(rivals) == 5
        assert list(prizes) == sorted(prizes, reverse=True) and len(prizes) == 6
        for model, tune, paint, driver in rivals:
            assert 0 <= model < len(CAT.CARS) and 0 <= tune <= 3 and 0 <= paint < 8
            assert 0 <= driver < len(CAT.DRIVERS)
        # a FIELD, not five of one car: at least three different cars or tunes,
        # at least four different drivers, and nobody shares a paint
        assert len({(m, t) for m, t, _p, _d in rivals}) >= 3, f"{name}: the field is one car"
        assert len({d for _m, _t, _p, d in rivals}) >= 4, f"{name}: the field is one driver"
        assert len({p for _m, _t, p, _d in rivals}) == 5, f"{name}: two rivals wear the same paint"
    firsts = [e[4][0] for e in CAT.EVENTS]
    assert firsts == sorted(firsts), "a later event pays its winner less than an earlier one"
    assert {e[1] for e in CAT.EVENTS} == set(range(12)), "a layout is never raced"


def test_every_field_is_the_designers_own():
    """Phase 2: the twelve NORMAL fields and the twelve HARD ones are what
    `tools/fgt/field_design.py --design [--hard]` designs from a stated
    input (tuning audit-2 A2-3, the baked-lines brief A8-3): the rivals'
    exact laps (lines_model.py over the build's blobs) and the player's
    measured solo laps (tools/fgt/solo_laps.json) for the builds the
    catalogue makes (tools/fgt/builds.py). No hand edits, no correction
    table. And each is a field (int8, the owner's "make them varied"): five
    different (model, tune) pairs, FD.TUNE_SPREAD tune steps and
    FD.MODEL_SPREAD models at least, four drivers at least, five paints —
    the event's own on both settings — tune steps 0..3 on NORMAL and 0..5
    on HARD (held at the car's ceilings); on the all-out circuit every
    driver uses all of the car's top speed and at least the line's corner
    pace; and car 5 (pole) is the owner's leader, kept exactly from int7
    (FD.LEADERS) — but where the circuit changed under it (SAKURA RING,
    int8) and its lap left the pole window: the window's pole car then.
    (Minutes: every candidate's lap is simulated.)"""
    import field_design as FD
    laps = FD.load_laps()
    wrong = []
    for e, (name, track, _l, _c, _p, rivals) in enumerate(CAT.EVENTS):
        for hard, field in ((False, rivals), (True, CAT.HARD_FIELDS[e])):
            field = [tuple(x) for x in field]
            if (e, hard) not in FD.KEPT:            # (kept as int7 had it: the reason in KEPT)
                assert len({(m, t) for m, t, _p, _d in field}) == 5, f"{name} hard {hard}: a car and tune twice"
                assert len({t for _m, t, _p, _d in field}) >= FD.TUNE_SPREAD, f"{name} hard {hard}: tunes"
                assert len({m for m, _t, _p, _d in field}) >= FD.MODEL_SPREAD, f"{name} hard {hard}: models"
            assert len({d for _m, _t, _p, d in field}) >= 4, f"{name} hard {hard}: the field is one driver"
            m5, t5, _p5, d5 = field[4]
            # (new tracks, phase 2) an event on a NEW circuit has no owner's
            # leader to keep: int7's was its pole car on another floor. Its
            # pole car is the designer's own pick (field_design.design_field),
            # held to the window by the pole-car test below
            new_circuit = track in FD.OWN_POLE         # (the four wired in phase 2; RUNWAY 27's leader rule is phase 1's)
            # (int10) a leader changed only where a target forced it, and
            # then its car and tune kept (FD.LEADER_CHANGES: the reason there)
            was = FD.LEADER_CHANGES.get((e, hard), FD.LEADERS[(e, hard)])
            if not new_circuit:
                assert was == INT7_LEADERS[(e, hard)], f"{name} hard {hard}: LEADERS edited"
                assert FD.LEADERS[(e, hard)][:2] == was[:2], f"{name} hard {hard}: a changed leader's car or tune"
            if not new_circuit and (m5, t5, d5) != INT7_LEADERS[(e, hard)] and (e, hard) not in FD.LEADER_CHANGES:
                # only where the circuit or the cars changed under the leader
                # (int8: SAKURA RING's Lantern Step; int10: the gearing's rows
                # and NEON HARBOR's split moved HARD STREET CUP 1's GLACIER X4
                # t1 STORM to 70.15, under its window's 70.33) and its lap left
                # the pole window
                r = FD.rules(e, laps, hard)
                lap = FD.flying(track, *INT7_LEADERS[(e, hard)], 0)
                assert not r["lo"] - 0.005 <= lap <= r["hi"] + 0.005, \
                    f"{name} hard {hard}: the leader changed without cause"
            assert [p for *_r, p, _d in field] == [p for *_r, p, _d in rivals], f"{name} HARD: not its paints"
            assert all(0 <= t < (FD.HARD_TUNES if hard else 4) for _m, t, _p, _d in field)
            if track in CAT.ALL_OUT_TRACKS:
                for _m, _t, _p, d in field:
                    _n, corner, top = CAT.DRIVERS[d]
                    assert corner >= 1.0 and top >= 1.0, f"{name}: {_n} does not go all out"
            got = FD.design(e, laps, hard)
            if got != field:
                wrong.append(f"{name} hard {hard}: catalogue {field}, designer {got}")
    assert not wrong, "fields the designer does not give:\n" + "\n".join(wrong)


# int8: the leaders the owner keeps ("Having that top car race out ahead ...
# is good"), as int7 (01889074) had them — (model, tune, driver), pinned here
# apart from field_design.LEADERS so neither can drift alone
INT7_LEADERS = {
    (0, False): (4, 0, 15), (1, False): (1, 2, 5), (2, False): (2, 2, 14), (3, False): (6, 2, 25),
    (4, False): (6, 0, 15), (5, False): (5, 1, 21), (6, False): (3, 2, 30), (7, False): (6, 2, 29),
    (8, False): (7, 1, 29), (9, False): (7, 1, 10), (10, False): (7, 1, 11), (11, False): (6, 2, 30),
    (0, True): (2, 0, 19), (1, True): (1, 2, 5), (2, True): (4, 1, 10), (3, True): (4, 1, 28),
    (4, True): (3, 4, 3), (5, True): (5, 2, 20), (6, True): (2, 3, 28), (7, True): (7, 0, 12),
    (8, True): (7, 0, 30), (9, True): (6, 2, 23), (10, True): (7, 0, 21), (11, True): (6, 2, 30),
}


def test_every_field_strings_out_behind_its_leader():
    """Int8, the owner after play-testing: "the cars behind it all seem to be
    piled up and there isn't the long tail with gaps between the cars". On
    both settings, from the build's own bytes (lines_model, the rivals'
    exact laps alone): the leader (car 5) quickest; behind it the four in
    pace order each at least FD.TAIL_GAP a lap slower than the one ahead,
    each gap at least the one before (they grow down the order); and over
    the event's whole race their predicted finishes (from rest, alone) at
    least FD.TAIL_FINISH s apart, growing too (field_design.tail_check, with
    the variety rules) — but for a field FD.KEPT names (int7's kept: the
    rules cannot all hold there). The whole races on the emulator: the record §7
    "int8"."""
    import field_design as FD
    bad = []
    for e, (name, track, nlaps, *_r) in enumerate(CAT.EVENTS):
        for hard in (False, True):
            field = [tuple(x) for x in (CAT.HARD_FIELDS[e] if hard else CAT.EVENTS[e][5])]
            broken = FD.tail_check(track, field, nlaps)
            if (e, hard) in FD.KEPT:
                assert field == [tuple(x) for x in FD.KEPT[(e, hard)][0]], f"{name} hard {hard}: not the kept one"
                if (e, hard) in FD.KEPT_BY_RACE:
                    # (int13) kept because the designer's own field lost a
                    # raced target: it keeps the tail rules all the same
                    if broken:
                        bad.append(f"{name} hard {hard} (KEPT_BY_RACE): {broken}")
                    continue
                # int7's field kept (FD.KEPT names why the int8 rules cannot
                # all hold there): it must still need the exception
                assert broken, f"{name} hard {hard}: keeps the tail rules; FD.KEPT no longer needs it"
                continue
            if broken:
                bad.append(f"{name} hard {hard}: {broken}")
    assert not bad, "fields without the tail:\n" + "\n".join(bad)


# The flat-out pair rule (field_design.PAIR_TOP, int6) came in while the owner
# was play-testing the other events' fields; int6 kept three fields that broke
# it (NORMAL and HARD STREET CUP 2, NORMAL PRO TROPHY 2). Int8 re-designed all
# twenty-four with it: none is pending (an entry here names a field that
# breaks it and why).
PAIR_RULE_PENDING = {}


def test_every_flat_out_pair_differs_in_top_speed():
    """Int6 (the int5 audit-1 D2): on a circuit where both cars of a pair
    rule 5 sets up to pass (car 1 behind car 2, car 3 behind car 4) are flat
    out on FLAT_OUT of the stations or more, the passer has PAIR_TOP of the
    held car's top speed — on SAKURA RING pairs at +0.7 % and +1.2 % never
    passed in whole races, those at +1.8 % and more did (the kernel asks a
    car to let it by only 1.56 % quicker at the same places). Every field
    on both settings, from the build's own bytes (lines_model's targets),
    but those PAIR_RULE_PENDING names — which must still break it (an entry
    no longer needed goes)."""
    import field_design as FD
    bad = []
    for e, (name, track, *_r) in enumerate(CAT.EVENTS):
        for hard in (False, True):
            field = [tuple(x) for x in (CAT.HARD_FIELDS[e] if hard else CAT.EVENTS[e][5])]
            breaks = FD.pair_breaks(track, field, e, hard)
            if (e, hard) in PAIR_RULE_PENDING:
                assert breaks, f"{name} hard {hard}: meets the pair rule; PAIR_RULE_PENDING no longer needs it"
            elif breaks:
                bad.append(f"{name} hard {hard}: (passer, held, tops) {breaks}")
    assert not bad, "flat-out pairs with too little top speed between them:\n" + "\n".join(bad)


# Where the owner's rules cannot all hold for a field (field_design.rules: an
# empty window), the designer splits the difference and the record says so.
# Each entry: the event, the setting, and why.
RULE_EXCEPTIONS = {
    # the window is empty: from the back of the grid the class car at its
    # ceiling pays a dearer start than the two-part car (field_design
    # START_COST / REACH_COST), so keeping its win leaves the reach car a
    # margin over REACH_WIN — rule 1 first (the record's tables)
    (0, False): "ROOKIE CUP 1: two laps; the ceiling car's start costs 5 s, the SPARRA RS + 2's 0.4",
    (1, False): "ROOKIE CUP 2: two laps; the SPARRA RS + 2 laps within 0.4 % of the PICO 13 at its ceiling",
    # (new tracks: PRO TROPHY 1 is RUNWAY 27's, five laps — both its pole cars are
    # inside their windows, 47.97..48.08 and 50.87..51.11; removed)
    # (new tracks, phase 2) the five new circuits' events: eight of their ten
    # pole cars are inside their windows; these two windows are empty
    (7, False): "PRO TROPHY 2 on SEVEN ARCHES: the window is empty by 0.43 s (56.23..55.80: a reach car "
                "laps as quick as the MERIDIAN GT at its ceiling on the cobbles); the designer's pole car "
                "laps 56.25, the low end; raced: the ceiling car 1st by 4.18 s",
    (10, True): "WORLD GP 2 HARD on ICE MIRROR: the plausible build is slower than the stock AEGIR LM "
                "(the top car is the class car: the owner's accepted int11 exception, as on PINE RIDGE's "
                "revisit before); the pole car laps 47.48",
    # (int12: GRAND FINAL NORMAL's re-designed pole car is inside its window, 59.66..59.77; removed)
    # (revisits) the GRAND FINAL races GRAND CIRCUIT reversed: its fields re-designed
    (11, False): "GRAND FINAL (revisits, GRAND CIRCUIT reversed): the window's pole car (NOVALUX S t3 "
                 "MANIAC, 58.83) held the ceiling AEGIR LM off from the back, 2nd by 0.28 s; the owner's "
                 "NOVALUX S t2 DEMON (60.13) lets it win (field_design LEADER_BY_RACE); raced: 1st",
    # int8: on the Lantern Step floor the ceiling car's race from the back
    # costs 5.8 s (it ran 2nd, 0.27 s, to a pole car inside the old window):
    # rule 1 first, so int7's leader is kept and a SPARRA RS with two parts
    # wins by more than REACH_WIN
    (2, False): "ROOKIE CUP 3: the SPARRA RS at its ceiling pays 5.8 s from the back on SAKURA RING's "
                "two chicanes; the SPARRA RS + 2 laps within 1.2 s of it",
    # no rival lap inside the window: the nearest that keeps the ceiling's win
    # (PRO TROPHY 2 was one until int5: on SAKURA RING's lines re-baked on the
    # true floor a NOVALUX S with the DEMON laps 33.45, inside 33.38..33.50)
    # (int10: PRO TROPHY 3's pole car is inside its window again; removed)
    # HARD
    (0, True): "ROOKIE CUP 1 HARD: the plausible build's race cost (6.2 s, int10) wants the pole car "
               "at 51.38 or slower, the purse's bound 50.07 or quicker; raced at 51.17: the plausible "
               "build wins by 5.0 s, the purse 2nd",
    # int10 (STREET CUP 2 HARD's pole car is inside its window again; removed)
    (1, True): "ROOKIE CUP 2 HARD: the plausible build's race cost (4.5 s) wants the pole car at 67.80 "
               "or slower, the purse's bound 67.35 or quicker; raced at 67.47: the plausible build "
               "wins by 1.9 s, the purse 3rd",
    # (revisits: GRAND FINAL HARD's re-designed pole car is inside its window, 58.40..59.17; removed)
}


def test_every_pole_car_keeps_the_owners_rules_on_the_measured_laps():
    """Phase 2, the owner's rules (field_design.py's docstring), from the
    pole car's exact lap (lines_model) against the measured solo laps of
    the builds they name — the best of the circuit's bracket drivers:

      NORMAL: the event's class car at its CEILING is quicker than the pole
      car by CEIL_WIN over the race; no REACH car (any car of the class or
      below with its best two parts) is quicker by more than REACH_WIN —
      and on NEON HARBOR none wins at all (ALLOUT_WIN); the STOCK
      class car's careful (sweep) lap is LEAD_MIN slower, so the pole car
      leads it (rule 5).
      HARD: the PLAUSIBLE build (builds.career) is quicker by HARD_WIN; on
      the first three events the PURSE's build is HARD_PURSE_LEAD slower.

    An event whose window is empty is in RULE_EXCEPTIONS with the reason.
    The whole races that hold these on the emulator are in
    test_forge_gt_round4.py and the record's tables."""
    import field_design as FD
    laps = FD.load_laps()
    bad = []
    for e, (name, track, nlaps, *_r) in enumerate(CAT.EVENTS):
        for hard in (False, True):
            r = FD.rules(e, laps, hard)
            m, tu, _p, d = (CAT.HARD_FIELDS[e] if hard else CAT.EVENTS[e][5])[4]
            pole = FD.flying(track, m, tu, d, 0)
            if (e, hard) in RULE_EXCEPTIONS:
                assert r["conflict"] or not r["lo"] <= pole <= r["hi"], f"{name}: an exception no longer needed"
                continue
            if not r["lo"] - 0.005 <= pole <= r["hi"] + 0.005:
                bad.append(f"{name} hard {hard}: pole {pole:.2f}, window {r['lo']:.2f}..{r['hi']:.2f}")
    assert not bad, "\n".join(bad)


def test_no_part_is_dominated_and_no_kind_reads_as_stages():
    """Audit-5 A5-7 / A5-8: with the parts bought in any order, a part that
    another of ITS KIND gives at least as much as on every stat for no more
    money is never the right next buy (five were: the kinds' parts were
    priced as the old stages); and a kind named STAGE 1 / 2 / 3 reads as an
    order the shop no longer has. Held per car's list (tuning phase 1 split
    the catalogue by class) and per kind: since its remediation every part on
    a list counts whatever was fitted before it and the list is bought whole
    to reach the ceilings, so a cheaper part of ANOTHER kind with the same
    line is a price ladder, not a trap — and the lap-time budget a class's
    list may add (a TOP level is worth 2-5 % of a lap) leaves too few levels
    for eleven parts to all differ (tuning phase 1's remediation record).
    And no part takes a level away (audit-1 A1-1: an AERO KIT that cost TOP
    made a car at its ceiling slower)."""
    for m, car in enumerate(CAT.CARS):
        lst = [CAT.PARTS[p] for p in CAT.valid_parts(m)]
        for a in lst:
            for b in lst:
                if a is not b and b[1] == a[1] and b[2] <= a[2]:
                    assert not all(y >= x for x, y in zip(a[3], b[3])), \
                        f"{car[0]}: {a[0]} ({a[2]}: {a[3]}) is dominated by {b[0]} ({b[2]}: {b[3]})"
    for name, _c, _p, st, *_r in CAT.PARTS:
        assert all(v >= 0 for v in st) and any(st), f"{name}: {st}"
        words = name.split()
        assert not any(w in ("STAGE", "LEVEL", "MK") for w in words) and not words[-1].isdigit(), \
            f"{name} reads as a stage of something"


# --- tuning phase 1: parts by class, and ceilings ------------------------------
# The owner: "you shouldn't be able to max out all the bars with the first car
# ... there's no way to turn your Honda Civic into a Ferrari." Each car is
# MAXED within its own list (M.levels with every part: the parts its class
# cannot take count for nothing).
def maxed(model: int) -> list:
    return M.levels(model, range(len(CAT.PARTS)))


def by_class(cls: str) -> list:
    return [m for m, c in enumerate(CAT.CARS) if c[1] == cls]


def test_each_class_takes_the_tiers_its_factory_spec_leaves():
    """A class starts where its factory spec ends: C takes the street and
    sport tiers (eleven parts), B the chassis and race tiers (nine: its stock
    levels already are the sport tier's turbo, head, gearbox and tyres, and
    no street part applies), A the race tier (five: its stock levels have the
    chassis work), and S its works parts alone (three — the remediation's
    Q1: its stock levels already are what the race tier gives). The tiers follow price. Every car's list is its class's —
    no part is ever marked as fitted on a new car: a car's factory spec is
    its stock levels, and the ROM's ceiling records carry nothing else (their
    three pad bytes are 0). Every part fits some class, and the ROM's table
    carries the same fit (fgt_game.inc)."""
    tier = lambda p: CAT.PARTS[p][6]  # noqa: E731
    want = {"C": {"STREET", "SPORT"}, "B": {"CHASSIS", "RACE"}, "A": {"RACE"}, "S": {"WORKS"}}
    for cls, tiers in want.items():
        assert {tier(p) for p in CAT.class_parts(cls)} == tiers, cls
        for m in by_class(cls):
            assert CAT.valid_parts(m) == CAT.class_parts(cls), CAT.CARS[m][0]
    assert [len(CAT.class_parts(c)) for c in "CBAS"] == [11, 9, 5, 3]
    price = lambda t: [CAT.PARTS[p][2] for p in range(len(CAT.PARTS)) if tier(p) == t]  # noqa: E731
    assert max(price("STREET")) < min(price("SPORT") + price("CHASSIS"))
    assert max(price("SPORT") + price("CHASSIS")) < min(price("RACE"))
    assert max(price("RACE")) < min(price("WORKS"))
    assert all(CAT.fits(p) for p in range(len(CAT.PARTS)))
    inc = (D.GEN / "fgt_game.inc").read_text()
    for p, part in enumerate(CAT.PARTS):
        assert f", {CAT.CATEGORIES.index(part[1])}, {CAT.fit_mask(p)}, " in \
            [ln for ln in inc.splitlines() if ln.rstrip().endswith(f"; {part[0]} ({part[6]}: {CAT.fits(p)})")][0]
    for m, car in enumerate(CAT.CARS):
        row = [ln for ln in inc.splitlines() if ln.startswith("    .byte") and f"; {car[0]}" in ln
               and ln.count(",") == 7 and "'" not in ln]          # (fgt_car_ceil's, not fgt_car_tab's)
        assert row and row[0].split(";")[0].split(".byte")[1].replace(" ", "") == \
            ",".join(str(v) for v in (*CAT.ceilings(m), 0, 0, 0)), row


def test_every_part_on_a_list_counts_whatever_was_fitted_before():
    """Audit-1 A1-1: the first ceilings sat below what a list added, so most
    of a class-C list could never raise a level. Now a car's ceilings are
    stock plus everything its list adds, less its trim (gen_game_data.py
    CEILING_TRIM: a level or two of TOP or GRIP on a class's better cars) —
    each ≤ 15. Checked over every subset of the rest of the list: every part
    raises a level from any state, in any order; on a car with no trim it
    raises every level its line names by its whole line, and on a trimmed
    car by its whole line on every untrimmed stat; so the ceilings are
    reached only with the whole list on (the last part always adds). A
    gearbox part (int9) also changes the car's gearbox (its gearbox slot:
    tools/fgt/gearing.py) whatever its TOP level does: that counts as what it
    adds, and a car is at its ceiling only with its gearbox part on too. The
    shop's list is its class's own parts, then the next class's (A1-7)."""
    from itertools import combinations
    for m, car in enumerate(CAT.CARS):
        lst = CAT.valid_parts(m)
        trim = CAT.CEILING_TRIM.get(car[0], (0,) * 5)
        cap = list(CAT.ceilings(m))
        assert cap == [s + sum(CAT.PARTS[p][3][k] for p in lst) - trim[k] for k, s in enumerate(car[6])], car[0]
        assert all(c <= 15 for c in cap) and maxed(m) == cap, car[0]
        for p in lst:
            line = CAT.PARTS[p][3]
            rest = [q for q in lst if q != p]
            for r in range(len(rest) + 1):
                for sub in combinations(rest, r):
                    a, b = M.levels(m, sub), M.levels(m, list(sub) + [p])
                    gain = [y - x for x, y in zip(a, b)]
                    geared = M.slot(m, list(sub) + [p]) != M.slot(m, sub)
                    what = f"{car[0]}: {CAT.PARTS[p][0]} after {[CAT.PARTS[q][0] for q in sub]}: {gain}"
                    assert any(gain) or geared, what
                    assert geared == (CAT.PARTS[p][1] == "GEARBOX"), what
                    assert all(g == d for g, d, t in zip(gain, line, trim) if not t), what
                    assert all(g == min(d, c - x) for g, d, c, x in zip(gain, line, cap, a)), what
            assert (M.levels(m, rest), M.slot(m, rest)) != (cap, M.slot(m, lst)), \
                f"{car[0]} is at its ceilings without {CAT.PARTS[p][0]}"
        k = CAT.CLASSES.index(car[1])
        nxt = CAT.class_parts(CAT.CLASSES[k + 1]) if k + 1 < 4 else []
        own = CAT.class_parts(car[1])
        assert CAT.shop_rows(car[1]) == own + [p for p in nxt if p not in own]


def test_every_part_raises_a_stat_its_kind_promises_whatever_was_fitted_before():
    """Tuning audit-2 A2-2: on the four trimmed cars the last part bought on
    a trimmed stat added only BRK or HND (a gearbox that gave brakes, an
    exhaust or a flywheel that gave handling, a wheel that gave handling).
    Every part on every car's list, after every subset of the rest of the
    list, raises at least one stat its kind promises (gen_game_data.PROMISES:
    engine, turbo and exhaust parts ACC or TOP; gearbox parts TOP or — always
    — the car's gearing (int9: its gearbox slot); tyres GRIP or BRK;
    suspension HND or GRIP; brakes BRK; weight ACC, BRK or HND; aero GRIP or
    HND). And the promises are stated for every kind, and each names a stat
    a part of that kind carries."""
    assert set(CAT.PROMISES) == set(CAT.CATEGORIES)
    for name, cat, _pr, line, *_r in CAT.PARTS:
        assert any(line[k] for k in CAT.PROMISES[cat]), f"{name} ({cat}) carries nothing its kind promises: {line}"
    bad = CAT.check_promises()
    assert not bad, f"{len(bad)} cases, e.g. {bad[:3]}"


# THE OVERLAP, ON THE ROAD (audit-1 A1-2: phase 1 designed it on stat totals,
# and on the road a maxed class-C car reached no stock B, while a maxed A beat
# the stock S). tools/fgt/tuning_laps.json holds solo flying laps of every
# car, stock and maxed within its list, on four circuits, each the BEST of
# the bracket's four drivers (sweep, late, late3, brake: tuning audit-2 A2-1 —
# calibrated on one driver, the margins were thinner than the spread between
# drivers), with every driver's lap and the five levels it was measured at
# (tools/fgt/solo_laps.py tuning). A lap is a function of the levels alone (the driving model
# reads nothing else of a car), so the file stays true exactly as long as the
# catalogue makes those levels: change a stock car, a part or a list and this
# goes red until the laps are measured again.
MARGIN = 0.02          # a maxed C or B car at least this much slower a lap than the next
                       # class's quickest stock car (A2-1: drivers spread 1.5 %)
A_OVER_S = 0.005       # a maxed class-A car may lap at most this much quicker than the stock S


def test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road():
    """For classes C and B, every car maxed within its list laps, on every
    measured circuit, inside the next class's stock band — quicker than the
    slowest stock car of the next class and at least MARGIN slower than its
    quickest — and never quicker than any stock car two classes up; every
    lap the best of the bracket's four drivers, each car driven its own best
    way (A2-1). For
    class A ("some overlap" with the base S): every maxed A car is within
    A_OVER_S of the stock AEGIR LM's lap at best, and quicker than every
    stock car of its own class. The AEGIR LM maxed is the quickest car in
    the game on every circuit. And every lap in the file was measured at the
    levels the catalogue gives that car now."""
    import json
    import solo_laps as SL
    t = json.loads((SUPERFORGE / "tools" / "fgt" / "tuning_laps.json").read_text())
    names = [c[0] for c in CAT.CARS]
    assert len(t["circuits"]) >= 3
    for circ, laps in t["circuits"].items():
        for m, name in enumerate(names):
            assert laps[name]["stock"]["levels"] == list(CAT.CARS[m][6]), f"{circ}: {name} stock"
            assert laps[name]["maxed"]["levels"] == maxed(m), \
                f"{circ}: {name} maxed was measured at {laps[name]['maxed']['levels']}, is now {maxed(m)}"
        lap = lambda m, k: laps[names[m]][k]["lap"]  # noqa: E731
        for m, name in enumerate(names):
            for k in ("stock", "maxed"):
                by = laps[name][k]["by_driver"]
                assert set(by) == set(SL.drivers(circ)) and lap(m, k) == min(by.values()), \
                    f"{circ}: {name} {k} is not the best of the bracket: {laps[name][k]}"
        for cls, nxt in (("C", "B"), ("B", "A")):
            band = [lap(m, "stock") for m in by_class(nxt)]
            two_up = [lap(m, "stock") for m in by_class(CAT.CLASSES[CAT.CLASSES.index(nxt) + 1])]
            for m in by_class(cls):
                x = lap(m, "maxed")
                assert x < max(band), f"{circ}: {names[m]} maxed {x} reaches no stock {nxt} {band}"
                assert x >= min(band) * (1 + MARGIN), \
                    f"{circ}: {names[m]} maxed {x} is not {MARGIN:.0%} slower than the quickest stock {nxt} {band}"
                assert x > max(two_up), f"{circ}: {names[m]} maxed {x} beats a stock car two classes up {two_up}"
        s_stock = lap(by_class("S")[0], "stock")
        for m in by_class("A"):
            x = lap(m, "maxed")
            assert x >= s_stock * (1 - A_OVER_S), f"{circ}: {names[m]} maxed {x} beats the stock S {s_stock}"
            assert x < min(lap(q, "stock") for q in by_class("A")), circ
        best = min(lap(m, "maxed") for m in range(len(names)))
        assert lap(by_class("S")[0], "maxed") == best, f"{circ}: the AEGIR LM maxed is not the quickest"
        assert lap(by_class("S")[0], "maxed") < s_stock


def test_only_the_s_car_nears_fifteen():
    """Only the class-S AEGIR LM nears fifteen (its ceilings ≤ 15, the works
    parts' small gains); every other car stays at 12 or below on every stat,
    and the PICO 13 with every part in the catalogue does not out-state a
    stock AEGIR LM."""
    for m, car in enumerate(CAT.CARS):
        assert max(CAT.ceilings(m)) <= (15 if car[1] == "S" else 12), f"{car[0]}: {CAT.ceilings(m)}"
    assert sum(M.levels(0, range(len(CAT.PARTS)))) < sum(CAT.CARS[by_class("S")[0]][6])


def test_prices_are_stored_as_the_bcd_the_engine_adds():
    inc = (D.GEN / "fgt_game.inc").read_text()
    for n in (0, 5, 900, 6500, 10000, 250000, 99999999):
        b = CAT.bcd4(n)
        digits = "".join(x.strip()[1:] for x in reversed(b.split(",")))
        assert int(digits) == n
    assert f".byte {CAT.bcd4(CAT.START_CREDITS)}" in inc


# =============================================================================
# the packs
# =============================================================================
def test_the_minimap_survives_packing_into_the_text_layers_spare_tiles():
    """Camera d's sky band has 48 lines under the HUD strip, so the HUD's
    map is the converter's 64 x 64 picture drawn at 48 x 48 (6 x 6 cells):
    a source pixel on the line lights the HUD pixel its texels' dots land
    on (texel x 3 >> 8, fgth_dot), and nothing else is lit."""
    eq = D.equates(D.GEN / "fgt_tracks.inc")
    slot, ntiles, cells_n = eq["FGT_MINI_SLOT"], eq["FGT_MINI_TILES"], eq["FGT_MINI_CELLS"]
    packed = (D.ASSETS / "fgt_minis.bin").read_bytes()
    assert len(packed) == 12 * slot and ntiles == 32 and cells_n == 6
    for track in range(12):
        art = (D.ASSETS / f"fgt_track{track}_mini.bin").read_bytes()
        blob = packed[track * slot:(track + 1) * slot]
        tiles, cells = blob[:ntiles * 16], blob[ntiles * 16:]
        assert not any(cells[cells_n * cells_n:]), "the cell map's padding is not empty"
        want = set()
        for cell in range(64):
            for y in range(8):
                p0, p1 = art[cell * 16 + y * 2], art[cell * 16 + y * 2 + 1]
                line = (p0 ^ p1) & 0xFF          # road (1) or start line (2)
                for x in range(8):
                    if line & (0x80 >> x):
                        sx, sy = (cell % 8) * 8 + x, (cell // 8) * 8 + y
                        # the HUD pixel a texel of this source pixel's centre
                        # draws its dot on: texel = 64 sx + 32
                        want.add((((64 * sx + 32) * 3) >> 8, ((64 * sy + 32) * 3) >> 8))
        got = set()
        for cell in range(cells_n * cells_n):
            k = cells[cell]
            for y in range(8):
                row = 0 if k == 0 else tiles[(k - 1) * 16 + y * 2]
                if k:
                    assert tiles[(k - 1) * 16 + y * 2 + 1] == row, "not colour 3"
                for x in range(8):
                    if row & (0x80 >> x):
                        got.add(((cell % cells_n) * 8 + x, (cell // cells_n) * 8 + y))
        assert got == want, f"track {track}: {len(got ^ want)} HUD map pixels differ"
        assert len(got) > 100, f"track {track}'s minimap has only {len(got)} road pixels"


def test_the_race_obj_sheet_is_laid_out_where_the_engine_looks():
    eq = D.equates(D.GEN / "fgt_tracks.inc")
    hud_eq = D.equates(D.ASSETS / "fgt_hud_obj.inc")
    hud = (D.ASSETS / "fgt_hud_obj.bin").read_bytes()
    dig = (D.ASSETS / "fgt_digits.bin").read_bytes()
    fx = (D.ASSETS / "fgt_fx.bin").read_bytes()
    blob = (D.ASSETS / "fgt_race_obj.bin").read_bytes()
    dyn, fix = blob[:eq["FGT_ROBJ_DYN_BYTES"]], blob[eq["FGT_ROBJ_DYN_BYTES"]:]
    assert len(fix) == eq["FGT_ROBJ_FIX_BYTES"]

    def at(part, base, tile, w, h):
        return b"".join(part[(tile - base + r * 16) * 32:(tile - base + r * 16 + w) * 32]
                        for r in range(h))

    def sheet(data, tile, w, h):
        return b"".join(data[(tile + r * 16) * 32:(tile + r * 16 + w) * 32] for r in range(h))

    d0, f0 = eq["FGT_ROBJ_DYN_TILE"], eq["FGT_ROBJ_FIX_TILE"]
    assert at(dyn, d0, eq["FGT_ROBJ_LIGHTS_A"], 4, 4) == sheet(hud, hud_eq["FGT_HUD_LIGHTS_OFF"], 4, 4)
    assert at(dyn, d0, eq["FGT_ROBJ_LIGHTS_B"], 4, 4) == sheet(hud, hud_eq["FGT_HUD_LIGHTS_RED2"], 4, 4)
    assert not any(at(dyn, d0, eq["FGT_ROBJ_BADGE"], 4, 2)), "the badge cell must start blank"
    assert at(fix, f0, eq["FGT_ROBJ_DIGITS"], 16, 2) == sheet(dig, 0, 16, 2)
    assert at(fix, f0, eq["FGT_ROBJ_DIGITS_89"], 4, 2) == sheet(dig, 32, 4, 2)
    assert at(fix, f0, eq["FGT_ROBJ_DOT_PLAYER"], 2, 2) == sheet(hud, hud_eq["FGT_HUD_DOT_PLAYER"], 2, 2)
    assert at(fix, f0, eq["FGT_ROBJ_DOT_RIVAL"], 2, 2) == sheet(hud, hud_eq["FGT_HUD_DOT_RIVAL"], 2, 2)
    assert at(fix, f0, eq["FGT_ROBJ_FX"], 16, 4) == fx
    assert at(fix, f0, eq["FGT_ROBJ_HUD14"], 16, 2) == sheet(hud, 224, 16, 2)
    # the car slots own the rest of both name tables: nothing here overlaps them
    assert d0 >= 12 * 16 and f0 >= 256 + 6 * 16
    assert d0 + len(dyn) // 32 == 256 and f0 + len(fix) // 32 == 512


def test_the_ntsc_preview_smears_one_pixel_detail_and_keeps_large_shapes():
    """tools/fgt/ntsc_preview.py is the view the title art is judged in
    (the owner's console on composite). It must do what it claims: a 1-px
    luma checker (dither) comes out as a nearly flat field with colour
    crawl in it; a 4-px bar pattern keeps most of its contrast; a flat
    colour comes back as itself."""
    import numpy as np
    import ntsc_preview as N
    x = np.arange(256)
    checker = np.zeros((8, 256, 3))
    checker[:, x % 2 == 1] = 0.8
    bars = np.zeros((8, 256, 3))
    bars[:, (x // 4) % 2 == 1] = 0.8
    flat = np.full((8, 256, 3), (0.6, 0.1, 0.1))

    def luma_swing(img):
        d = N.ntsc(img).reshape(8, 256, 4, 3).mean(2) @ np.array([0.299, 0.587, 0.114])
        mid = d[:, 32:224]
        return float(mid.max() - mid.min()), d

    swing_c, _ = luma_swing(checker)
    swing_b, _ = luma_swing(bars)
    assert swing_c < 0.25 * 0.8, f"1-px checker kept {swing_c:.2f} of 0.8 luma swing"
    assert swing_b > 0.5 * 0.8, f"4-px bars kept only {swing_b:.2f} of 0.8 luma swing"
    out = N.ntsc(flat).reshape(8, 256, 4, 3).mean(2)[:, 32:224]
    assert np.abs(out - flat[:, 32:224]).max() < 0.03, "a flat colour does not survive"
