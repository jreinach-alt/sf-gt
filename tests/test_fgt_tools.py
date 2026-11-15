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
        if not sym.startswith("ES_R_FGT_") or sym == "ES_R_FGT_TAD_SPILL":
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
def flat_out(lv, ticks=9000):
    T = M.Rows(lv)
    st = dict(SPD=0, SPF=0, H=0, VD=0, SURF=0)
    to_two = None
    for i in range(ticks):
        st.update(M.mirror(st, M.JOY_B, T))
        if to_two is None and st["SPD"] >= 512:
            to_two = i
    return st["SPD"], to_two, T


def test_every_top_level_has_its_own_top_speed_and_the_car_reaches_it():
    """The bug this pins: a top speed that fell in the upper half of a speed
    band was never reached (the band's acceleration was sampled at its centre,
    past the top speed), so two neighbouring TOP levels drove alike and a
    gearing part could do nothing."""
    for acc in (0, 5, 15):
        tops = []
        for top in range(CAT.LEVELS):
            v, _t, T = flat_out([acc, top, 5, 5, 5])
            assert v == T.vmax, f"acc {acc} top {top}: flat out settles at {v}, the row says {T.vmax}"
            assert abs(v / 256.0 - CAT.vmax(top)) < 0.01
            tops.append(v)
        assert all(b > a for a, b in zip(tops, tops[1:])), f"acc {acc}: top speeds {tops}"


def test_every_acc_level_is_quicker_than_the_one_below():
    times = [flat_out([acc, 8, 5, 5, 5], ticks=2000)[1] for acc in range(CAT.LEVELS)]
    assert all(t is not None for t in times)
    assert all(b < a for a, b in zip(times, times[1:])), f"ticks to 2 texels/tick by ACC: {times}"
    assert times[0] > times[-1] * 2, "sixteen levels of engine barely matter"


def test_grip_braking_and_steering_rise_with_their_levels():
    rows = [M.Rows([5, 5, k, k, k]) for k in range(CAT.LEVELS)]
    for band in range(1, CAT.BANDS):
        assert all(b.grip[band] > a.grip[band] for a, b in zip(rows, rows[1:])), f"grip, band {band}"
        assert all(b.steer[band] >= a.steer[band] for a, b in zip(rows, rows[1:])), f"steer, band {band}"
    assert all(b.steer[4] > a.steer[4] for a, b in zip(rows, rows[1:]))
    assert all(b.brake >= a.brake for a, b in zip(rows, rows[1:]))
    assert rows[-1].brake > rows[0].brake * 1.5
    # the slide exists: at speed, the nose can turn faster than the tyres on every car
    for model in range(len(CAT.CARS)):
        T = M.Rows(M.levels(model))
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
        for k in (0, 1, 17, 64, 127):
            a, b = struct.unpack_from("<2h", blob, p * G.POSE_STRIDE + k * 4)
            c, d = struct.unpack_from("<2h", blob, q * G.POSE_STRIDE + k * 4)
            s = G.scale_at(G.SEAM + k) * 256.0
            for got, want in ((a, s * math.cos(th)), (b, -s * math.sin(th)),
                              (c, s * math.sin(th)), (d, s * math.cos(th))):
                assert abs(got - want) <= 1.0, f"pose {p} line {k}: {got} vs {want:.2f}"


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
        assert 0 <= track < 6 and 1 <= laps <= 9 and len(rivals) == 5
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
    assert {e[1] for e in CAT.EVENTS} == set(range(6)), "a circuit is never raced"


def test_every_field_is_the_designers_own():
    """The twelve fields are reproducible from the committed tools and a
    stated input (the baked-lines brief; audit-8 A8-3): with each event's
    leader as it stands (placed by `field_design.py --adjust` from whole
    races), `field_design.py --design --keep-leaders` designs cars 1..4 from
    the rivals' exact laps (lines_model.py over the build's blobs) and the
    stock car's measured clean laps (field_design_laps.json) — and gives
    every field in the catalogue exactly. No correction table is involved.
    (Minutes, not seconds: every candidate's lap is simulated.)"""
    import field_design as FD
    laps = FD.load_laps()["laps"]
    wrong = []
    for e, (name, *_r) in enumerate(CAT.EVENTS):
        field = [tuple(x) for x in CAT.EVENTS[e][5]]
        m, tu, _p, d = field[4]
        got = FD.design(e, laps, (m, tu, d))
        if got != field:
            wrong.append(f"{name}: catalogue {field}, designer {got}")
    assert not wrong, "fields the designer does not give:\n" + "\n".join(wrong)


def test_every_hard_field_is_the_designers_own_and_a_field():
    """Round 4: HARD's twelve fields (gen_game_data.py HARD_FIELDS) are what
    `field_design.py --hard` designs from the same input (design_hard: the
    rivals' exact laps, the stock car's measured clean laps) — no hand
    edits — and each is a field as the NORMAL ones are (three cars or tunes,
    four drivers, five paints, the event's own paints); a HARD rival may be
    tuned to 5, not past. On the all-out circuit every driver, on either
    setting, uses all of the car's top speed and at least the line's corner
    pace. (Minutes: every candidate's lap is simulated.)"""
    import field_design as FD
    laps = FD.load_laps()["laps"]
    wrong = []
    for e, (name, track, _l, _c, _p, rivals) in enumerate(CAT.EVENTS):
        hard = [tuple(x) for x in CAT.HARD_FIELDS[e]]
        assert len({(m, t) for m, t, _p, _d in hard}) >= 3, f"{name} HARD: the field is one car"
        assert len({d for _m, _t, _p, d in hard}) >= 4, f"{name} HARD: the field is one driver"
        assert [p for _m, _t, p, _d in hard] == [p for _m, _t, p, _d in rivals], f"{name} HARD: not its paints"
        assert all(0 <= t < FD.HARD_TUNES for _m, t, _p, _d in hard)
        if track in CAT.ALL_OUT_TRACKS:
            for field in (rivals, hard):
                for _m, _t, _p, d in field:
                    _n, corner, top = CAT.DRIVERS[d]
                    assert corner >= 1.0 and top >= 1.0, f"{name}: {_n} does not go all out"
        got = FD.design_hard(e, laps)
        if got != hard:
            wrong.append(f"{name}: catalogue {hard}, designer {got}")
    assert not wrong, "HARD fields the designer does not give:\n" + "\n".join(wrong)


def test_the_leaders_beat_what_a_new_career_can_bring():
    """The round-4 remediation's two design rules, against the catalogue and
    the measured laps (field_design_laps.json), the leaders' laps exact
    (lines_model):

      * NEON HARBOR (an ALL-OUT circuit), the owner: no car a new career can
        have by then with one or two parts may win. The laps file holds a
        measured lap for every car of the event's class or a lower one (the
        cars a new career reaches with a few replays of the events before:
        the remediation record), and the leader's lap is ALLOUT_LEAD quicker
        than the quickest lap measured there — any of those cars, its best
        parts, any driver of the bracket and the flat-out one, and the
        event's own stock car;
      * HARD's first three events, "a hard mode that will definitely try
        your patience": the laps file holds what a new career's 12,000 CR
        buys (both cars it can afford), and the pole car's lap is at least
        1.5 % quicker than the quickest of them (design_hard aims at
        HARD_LEAD, 2.5 %, as nearly as the catalogue allows).

    The whole races that show it hold on the emulator are in
    test_forge_gt_round4.py."""
    import field_design as FD
    laps = FD.load_laps()["laps"]
    rank = "CBAS"
    mean = lambda v: sum(v) / len(v)  # noqa: E731
    for e, (name, track, *_r) in enumerate(CAT.EVENTS):
        d = laps[str(e)]
        if track in CAT.ALL_OUT_TRACKS:
            top = rank.index(CAT.CARS[FD.CLASS_CAR[e]][1])
            for m, car in enumerate(CAT.CARS):
                if rank.index(car[1]) <= top:
                    assert any(k.startswith(f"reach_c{m}_") for k in d), f"{name}: no lap for the {car[0]}"
            m, tu, _p, dr = CAT.EVENTS[e][5][4]
            lead = FD.flying(track, m, tu, dr, 0)
            quickest = min(mean(v) for v in d.values())
            assert lead <= quickest * (1 - FD.ALLOUT_LEAD), \
                f"{name}: the leader laps {lead:.2f}, the quickest a new career brings {quickest:.2f}"
        if e < 3:
            for m in (0, 1):
                assert any(k.startswith(f"purse_c{m}_") for k in d), f"{name}: no purse lap for car {m}"
            m, tu, _p, dr = CAT.HARD_FIELDS[e][4]
            lead = FD.flying(track, m, tu, dr, 0)
            purse = min(mean(v) for k, v in d.items() if k.startswith("purse"))
            assert lead <= purse * (1 - 0.015), \
                f"{name} HARD: the pole car laps {lead:.2f}, the starting purse's best {purse:.2f}"


def test_no_part_is_dominated_and_no_kind_reads_as_stages():
    """Audit-5 A5-7 / A5-8: with the parts bought in any order, a part that
    another gives at least as much as on every stat for no more money is never
    the right next buy (five were: the prices were the old stages'); and a
    kind named STAGE 1 / 2 / 3 reads as an order the shop no longer has."""
    for a in CAT.PARTS:
        for b in CAT.PARTS:
            if a is not b and b[2] <= a[2]:
                assert not all(y >= x for x, y in zip(a[3], b[3])), \
                    f"{a[0]} ({a[2]}: {a[3]}) is dominated by {b[0]} ({b[2]}: {b[3]})"
    for name, *_ in CAT.PARTS:
        words = name.split()
        assert not any(w in ("STAGE", "LEVEL", "MK") for w in words) and not words[-1].isdigit(), \
            f"{name} reads as a stage of something"


# --- tuning phase 1: parts by class, and ceilings ------------------------------
# The owner: "you shouldn't be able to max out all the bars with the first car
# ... there's no way to turn your Honda Civic into a Ferrari." Each car is
# MAXED within its own list (M.levels with every part: the parts its class
# cannot take count for nothing, each level stops at its ceiling).
def maxed(model: int) -> list:
    return M.levels(model, range(len(CAT.PARTS)))


def by_class(cls: str) -> list:
    return [m for m, c in enumerate(CAT.CARS) if c[1] == cls]


def test_each_class_takes_the_tiers_its_factory_spec_leaves():
    """A class starts where its factory spec ends: C takes the street, sport
    and chassis tiers (fifteen parts), B the chassis and race tiers (nine: it
    leaves the factory with the sport tier's turbo, head, gearbox and tyres,
    and no street part applies), A and S the race tier alone (five). The
    tiers follow price: every street part is cheaper than every sport or
    chassis part, and those cheaper than every race part. Every part fits
    some class, and the ROM's table carries the same fit (fgt_game.inc)."""
    tier = lambda p: CAT.PARTS[p][6]  # noqa: E731
    want = {"C": {"STREET", "SPORT", "CHASSIS"}, "B": {"CHASSIS", "RACE"},
            "A": {"RACE"}, "S": {"RACE"}}
    for cls, tiers in want.items():
        for m in by_class(cls):
            assert {tier(p) for p in CAT.valid_parts(m)} == tiers, CAT.CARS[m][0]
            assert all(tier(p) in tiers for p in CAT.valid_parts(m))
    assert [len(CAT.valid_parts(by_class(c)[0])) for c in "CBAS"] == [15, 9, 5, 5]
    assert {p for p in range(len(CAT.PARTS)) if "B" in CAT.fits(p)} \
        .isdisjoint({p for p in range(len(CAT.PARTS)) if tier(p) in ("STREET", "SPORT")})
    price = lambda t: [CAT.PARTS[p][2] for p in range(len(CAT.PARTS)) if tier(p) == t]  # noqa: E731
    assert max(price("STREET")) < min(price("SPORT") + price("CHASSIS"))
    assert max(price("SPORT") + price("CHASSIS")) < min(price("RACE"))
    assert all(CAT.fits(p) for p in range(len(CAT.PARTS)))
    inc = (D.GEN / "fgt_game.inc").read_text()
    for p, part in enumerate(CAT.PARTS):
        assert f", {CAT.CATEGORIES.index(part[1])}, {CAT.fit_mask(p)}, " in \
            [ln for ln in inc.splitlines() if ln.rstrip().endswith(f"; {part[0]} ({part[6]}: {CAT.fits(p)})")][0]


def test_a_maxed_car_lands_among_the_next_classs_stock_cars_and_no_further():
    """The catalogue's invariants (the owner's "some performance overlap
    between upgraded lower tier cars and the base version of the next tier"):
    for classes C, B and A, every car maxed within its list

      * does not beat the best stock car of the next class on total,
      * reaches at least the slowest stock car of the next class on total,
      * and on no stat passes the next class's highest ceiling for it.

    Only the class-S AEGIR LM nears fifteen: every other car's ceilings are
    at most 12 on any stat, and its maxed total is the highest."""
    total = lambda lv: sum(lv)  # noqa: E731
    for cls, nxt in zip("CBA", "BAS"):
        stock_next = [total(CAT.CARS[m][6]) for m in by_class(nxt)]
        cap_next = [max(CAT.ceilings(m)[k] for m in by_class(nxt)) for k in range(5)]
        for m in by_class(cls):
            lv = maxed(m)
            name = CAT.CARS[m][0]
            assert total(lv) <= max(stock_next), f"{name} maxed {lv} beats class {nxt}'s best stock car"
            assert total(lv) >= min(stock_next), f"{name} maxed {lv} does not reach class {nxt}'s slowest"
            assert all(v <= c for v, c in zip(lv, cap_next)), \
                f"{name} maxed {lv} passes class {nxt}'s ceilings {cap_next}"
    for m, car in enumerate(CAT.CARS):
        if car[1] != "S":
            assert max(CAT.ceilings(m)) <= 12, f"{car[0]}: ceilings {CAT.ceilings(m)}"
    assert max(range(len(CAT.CARS)), key=lambda m: total(maxed(m))) == by_class("S")[0]
    # the PICO 13 with all twenty parts no longer out-states a stock AEGIR LM
    assert total(M.levels(0, range(20))) < total(CAT.CARS[by_class("S")[0]][6])


def test_ceilings_are_what_the_cars_list_reaches_and_keep_its_character():
    """A car's ceiling is the level its list, fully fitted, reaches — so the
    bar's cap mark is reachable and nothing past it is — never below stock,
    never above 15, and stated by the generator's rule (gen_game_data.py
    ceilings). Character: the stat a car is strongest in stock is among its
    strongest maxed, and its weakest stays among its weakest (the BISON V8
    stays a straight-line car, the SPARRA RS keeps the nimblest nose of its
    class)."""
    for m, car in enumerate(CAT.CARS):
        name, st, cap = car[0], car[6], CAT.ceilings(m)
        assert all(s <= c <= 15 for s, c in zip(st, cap)), f"{name}: {st} -> {cap}"
        assert maxed(m) == list(cap), f"{name}: maxed {maxed(m)} is not its ceilings {cap}"
        assert sum(cap) == CAT.target_total(m), name
        lv = maxed(m)
        strong = [k for k in range(5) if st[k] == max(st)]
        weak = [k for k in range(5) if st[k] == min(st)]
        assert any(lv[k] == max(lv) for k in strong), f"{name}: stock {st}, maxed {lv}"
        assert any(lv[k] == min(lv) for k in weak), f"{name}: stock {st}, maxed {lv}"
    bison, sparra = 3, 1
    assert maxed(bison)[1] >= max(maxed(m)[1] for m in by_class("B"))       # the B with the most top
    assert maxed(bison)[4] == min(maxed(m)[4] for m in by_class("B"))       # ...and the least nose
    assert maxed(sparra)[4] == max(maxed(m)[4] for m in by_class("C"))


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
    eq = D.equates(D.GEN / "fgt_tracks.inc")
    slot, ntiles = eq["FGT_MINI_SLOT"], eq["FGT_MINI_TILES"]
    packed = (D.ASSETS / "fgt_minis.bin").read_bytes()
    assert len(packed) == 6 * slot and ntiles == 32
    for track in range(6):
        art = (D.ASSETS / f"fgt_track{track}_mini.bin").read_bytes()
        blob = packed[track * slot:(track + 1) * slot]
        tiles, cells = blob[:ntiles * 16], blob[ntiles * 16:]
        road = 0
        for cell in range(64):
            for y in range(8):
                p0, p1 = art[cell * 16 + y * 2], art[cell * 16 + y * 2 + 1]
                want = (p0 ^ p1) & 0xFF          # road (1) or start line (2)
                k = cells[cell]
                got = 0 if k == 0 else tiles[(k - 1) * 16 + y * 2]
                assert got == want, f"track {track} cell {cell} row {y}"
                if k:
                    assert tiles[(k - 1) * 16 + y * 2 + 1] == got, "not colour 3"
                road += bin(want).count("1")
        assert road > 150, f"track {track}'s minimap has only {road} road pixels"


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
