"""forge_gt (SUPERFORGE GT) — a car's pull is its own engine and gearbox (int9).

runtime: ~3 min.

The owner: "parts that should affect how the car is geared should actually
affect how the car is geared and the acceleration curve". Since int9 every
car has an engine character and a five-speed gearbox (tools/fgt/gearing.py);
the race's arm builds each car's acceleration row from them
(fgt_race.asm fgtr_stats), and the player's gear, rev needle and engine note
follow the same gearbox (fgtr_engine). These tests read the console:

  THE LAUNCH. Throttle held from rest to the top speed: the speed read off
  the car's record every tick (CF_SPD and its fraction, WRAM), the gear
  (US_GEAR) and the revs (US_REV). Every tick's gain is the row's pull for
  the speed band the tick began in — the model's row, which is also the row
  the ROM built (US_ACCROW) — the gear is the gearbox's gear for that band,
  so the gear changes exactly where the pull steps; and after every upshift
  the rev needle falls.

  THE GEARBOX PARTS reshape the curve: the row the ROM builds with CLOSE
  RATIOS (and with LIGHT FLYWHEEL) against a build with the same TOP level
  and a generic part differs band by band by different factors — not one
  scale — and the close box's gears change at other bands.

  MANUAL can match the automatic, never beat it.

  THE STOCK FIT: each stock car's measured solo laps
  (tools/fgt/solo_laps.json, solo_laps.py) against its laps before int9
  (the same file's keys of levels alone): the mean within FIT_MEAN, each
  circuit within FIT_CELL.
"""
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
import gen_game_data as CAT  # noqa: E402
from fgt_model import Rows, levels, mirror, slot  # noqa: E402

EV_WALL, EV_CONTACT, EV_SHIFT = 1 << 5, 1 << 6, 1 << 7
CLOSE, FLY, MANIFOLD, CARBON = 7, 8, 6, 17
FIT_MEAN = 0.0015           # a stock car's laps: their mean change within 0.15 %
FIT_CELL = 0.007            # ...and each circuit's within the drivers' noise


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def on_the_grid(s: Session, model: int, parts=(), event=2, manual=False):
    s.g.boot_to_home()
    s.g.poke_career(credits=0, model=model, parts=sum(1 << p for p in parts), prog=11)
    if manual:
        s.g.set_options(manual=True)
    s.g.enter_event(event)
    while s.g.race("US_PHASE") == 0:
        s.m.advance(1)
    D.rivals_away(s)


def rom_row(s: Session, car: int = 0) -> list:
    """Car `car`'s acceleration row as the ROM built it (US_ACCROW at the
    car's CF_ACCROW)."""
    off = s.g.cars()[car]["ACCROW"]
    return list(struct.unpack("<32H", s.m.read_bytes(W, s.at("US_ACCROW", "race") + off, 64)))


def rom_gears(s: Session) -> list:
    return list(s.m.read_bytes(W, s.at("US_PGEAR", "race"), 32))


def steer(s: Session, path, c) -> dict:
    """Throttle, and the d-pad toward the line three waypoints on (never the
    brake): the launch runs a lap of the oval's line."""
    import math
    n = len(path)
    tx, ty = path[(c["WP"] + 3) % n][:2]
    dx = ((tx - c["X"] + 2048) % 4096) - 2048
    dy = ((ty - c["Y"] + 2048) % 4096) - 2048
    err = ((math.degrees(math.atan2(dx, -dy)) - c["H"] / 65536.0 * 360.0 + 180) % 360) - 180
    pad = {"b": True}
    if err > 3:
        pad["right"] = True
    elif err < -3:
        pad["left"] = True
    return pad


def launch(model: int, parts=(), ticks=1500):
    """From rest, throttle held (steered round the oval, no brake): per tick
    the car's state before it, the pad the ROM saw, and after it the speed,
    the gear and the revs; and the rows the ROM built."""
    with Session() as s:
        on_the_grid(s, model, parts)
        path = s.g.load_path(s.u8("US_TRACK"))
        row, gears = rom_row(s), rom_gears(s)
        joy_at = s.at("ES_INP_CUR")
        out = []
        after = s.g.cars()[0]
        for _ in range(ticks):
            before = after
            s.m.advance(1, pad1=steer(s, path, before))
            after = s.g.cars()[0]
            out.append(dict(before=before, after=after, joy=s.m.read_u16(W, joy_at),
                            ev=s.g.race("US_EV"), gear=s.g.race("US_GEAR"), rev=s.g.race("US_REV")))
            if after["SPD"] >= after["VMAX"] and len(out) > 60:
                break
        return out, row, gears


@pytest.mark.parametrize("model,parts", [(0, ()), (5, ()), (0, (CLOSE,)), (2, (FLY,))],
                         ids=["pico", "meridian", "pico+close", "halcyon+flywheel"])
def test_a_launch_runs_through_the_cars_own_gears(model, parts):
    """Rest to top speed. The ROM's row is the model's (gen_game_data
    .accel_row, gearing.py). Every tick follows the model (fgt_model.mirror,
    with that row); every tick on the road with no steering gains exactly
    the row's pull for the band its speed began in; the gear the ROM shows
    after a tick is the gearbox's gear for the band the speed is in; across
    the run all five gears are used, each change lands on its shift band —
    where the pull steps — and the car reaches its top speed."""
    lv = levels(model, parts)
    sl = slot(model, parts)
    want_row, vmax = CAT.accel_row(model, lv[0], lv[1], sl)
    cb = CAT.gear_combo(model, sl, 0, lv[1])
    trace, row, gears = launch(model, parts)
    assert row == want_row, f"the ROM built {row}, the model says {want_row}"
    assert gears == cb.gears, f"the ROM's gear table {gears}, the model's {cb.gears}"
    T = Rows(lv, model, sl)
    assert T.acc == row and T.vmax == vmax
    pulls = {}
    shifted_at = []
    for i, t in enumerate(trace):
        b, a = t["before"], t["after"]
        if t["ev"] & (EV_WALL | EV_CONTACT):
            continue
        want = mirror(b, t["joy"], T)
        assert {k: a[k] for k in want} == want, f"tick {i}: the model gives {want}, the ROM {a}"
        band = min(b["SPD"] >> 6, 31)
        gain = (a["SPD"] * 256 + a["SPF"]) - (b["SPD"] * 256 + b["SPF"])
        if b["SURF"] == 0 and not t["joy"] & (3 << 8) and a["SPD"] < vmax:
            assert gain == row[band], f"tick {i}: band {band} gained {gain}, its row says {row[band]}"
            pulls.setdefault(band, set()).add(gain)
        assert t["gear"] == cb.gears[min(a["SPD"] >> 6, 31)], \
            f"tick {i}: speed {a['SPD']} (band {a['SPD'] >> 6}) in gear {t['gear']}, the box's {cb.gears}"
        if i and t["gear"] != trace[i - 1]["gear"]:
            assert t["gear"] == trace[i - 1]["gear"] + 1 and t["ev"] & EV_SHIFT, f"tick {i}"
            shifted_at.append(min(a["SPD"] >> 6, 31))
    assert trace[-1]["after"]["SPD"] == vmax, f"never reached its top speed {vmax}: {trace[-1]['after']['SPD']}"
    assert [t["gear"] for t in trace[-1:]] == [5]
    assert shifted_at == [s for s in cb.shifts if s < 32], f"changed up in bands {shifted_at}, the box's {cb.shifts}"
    # the pull steps where the gear changes: each shift band's pull is not the
    # band before's (the change's lost time, then the next gear's own pull)
    for s in cb.shifts:
        if s - 1 in pulls and s in pulls:
            assert pulls[s] != pulls[s - 1], f"no step at the shift into band {s}: {pulls}"
    assert sum(1 for s in cb.shifts if s - 1 in pulls and s in pulls) >= 3, \
        f"the run measured too few shift points straight: {sorted(pulls)}"


def test_the_rev_needle_drops_at_every_upshift():
    """The rev step (US_REV, which the engine note plays) climbs through each
    gear and falls after each upshift — by as much as the car's own ratios
    say (fgtr_engine: the speed as 64ths of the gear's redline)."""
    trace, _row, _gears = launch(5, ())
    ups = [i for i in range(1, len(trace)) if trace[i]["gear"] > trace[i - 1]["gear"]]
    assert len(ups) == 4, f"upshifts at ticks {ups}"
    for i in ups:
        before = trace[i - 1]["rev"]
        low = min(t["rev"] for t in trace[i:i + 12])
        assert low <= before - 3, f"tick {i}: the needle went {before} -> {low} after gear {trace[i]['gear']}"
        assert before >= 15, f"tick {i}: changed up at rev {before}, short of the gear's top"


def rows_of(model: int, parts) -> tuple:
    with Session() as s:
        on_the_grid(s, model, parts)
        return rom_row(s), rom_gears(s), s.g.cars()[0]["VMAX"]


@pytest.mark.parametrize("model,gearbox,generic", [(0, CLOSE, MANIFOLD), (2, FLY, CARBON)],
                         ids=["close-ratios", "light-flywheel"])
def test_a_gearbox_part_reshapes_the_curve_band_by_band(model, gearbox, generic):
    """The row the ROM builds with the gearbox part, against the row with a
    generic part at the same TOP level (a +1 ACC +1 TOP part): if the
    gearbox part were a scalar on the curve (the old +1 ACC), the ratio of
    the two rows would be the same in every band. It is not: it differs band
    by band, above and below its mean; and CLOSE RATIOS moves the gear
    changes (its lower gears closed up toward fifth)."""
    a_lv, b_lv = levels(model, [generic]), levels(model, [gearbox])
    assert a_lv[1] == b_lv[1], (a_lv, b_lv)
    a_row, a_gears, _va = rows_of(model, [generic])
    b_row, b_gears, _vb = rows_of(model, [gearbox])
    assert a_row == CAT.accel_row(model, a_lv[0], a_lv[1], 0)[0]
    assert b_row == CAT.accel_row(model, b_lv[0], b_lv[1], 1)[0]
    ratios = [b / a for a, b in zip(a_row, b_row) if a and b]
    assert len(ratios) >= 10
    mean = sum(ratios) / len(ratios)
    assert max(ratios) > mean * 1.08 and min(ratios) < mean * 0.92, \
        f"the gearbox part is a scale on the curve: ratios {[round(r, 2) for r in ratios]}"
    if gearbox == CLOSE:
        assert a_gears != b_gears, "the close box changes gear where the car's own box does"


def test_manual_gears_can_match_the_automatic_never_beat_it():
    """The same launch, automatic and manual. Manual changed up where the
    box would (R pressed as soon as the box's gear for the speed is higher)
    keeps level with the automatic; held in each gear to its limiter, and
    changed up early, it is never ahead of the automatic at any tick."""
    def run(manual, policy, ticks=420):
        with Session() as s:
            on_the_grid(s, 2, (), event=3, manual=manual)
            gears = rom_gears(s)
            out, press = [], 0
            for _ in range(ticks):
                c = s.g.cars()[0]
                pad = {"b": True}
                if manual:
                    held = s.g.race("US_GEAR")
                    want = gears[min(c["SPD"] >> 6, 31)]
                    if press:
                        press -= 1
                        if press >= 2:
                            pad["r"] = True
                    elif policy(held, want, c, s) and held < 5:
                        pad["r"] = True
                        press = 3
                s.m.advance(1, pad1=pad)
                c = s.g.cars()[0]
                out.append((c["SPD"], 2 <= c["SURF"] <= 4 or bool(s.g.race("US_EV") & EV_WALL)))
            return out
    runs = [run(False, None), run(True, lambda held, want, c, s: want > held),
            run(True, lambda held, want, c, s: bool(s.u16("US_MPULL", "race") & 0x8000)),
            run(True, lambda held, want, c, s: want >= held)]
    # (int10) compared while every run is still on the start straight's
    # tarmac: unsteered, int8's SAKURA RING (the start line on the shorter
    # straight after the Lantern Step) runs a car off the road inside 420
    # ticks, and from there its speed is the grass's and the wall's, not the
    # gearbox's. (int11, the int10 audit-1 A1-11: int10 accepted a window cut
    # to 240 ticks, which can stop before the upper gears; launched from
    # STREET CUP 1's grid on NEON HARBOR's long waterfront straight, as the
    # tuning tests do (CORNER_EVENT), every run keeps the tarmac for the
    # whole 420 — the window the test had before int8)
    n = min(next((i for i, (_v, off) in enumerate(r) if off), len(r)) for r in runs)
    assert n == len(runs[0]), f"a launch left the tarmac after {n} ticks"
    auto, matched, limiter, early = ([v for v, _off in r[:n]] for r in runs)
    for name, tr in (("matched", matched), ("to the limiter", limiter), ("early", early)):
        ahead = [i for i, (a, m) in enumerate(zip(auto, tr)) if m > a]
        assert not ahead, f"manual {name} is ahead of the automatic at ticks {ahead[:5]}"
    assert sum(matched) >= sum(auto) - 12 * len(auto), "manual changing where the box does fell behind"
    # (the distance run: the speeds summed — both catch up at the top speed)
    assert sum(limiter) < sum(auto) and sum(early) < sum(auto), (sum(auto), sum(limiter), sum(early))


def test_each_stock_car_laps_as_it_did_before_int9():
    """tools/fgt/solo_laps.json holds, for each stock car on each circuit, the
    solo flying laps measured before int9 (keys of levels alone, pre-int9
    ROM) and after (levels@model.slot), by the bracket drivers. A car's lap
    there is the best of the drivers measured both times. (int17, the int16
    audit-1 A1-5) Each key carries the floor it was measured on ("floors":
    solo_laps.floor_hash, the circuit's map, flags and path blobs); a circuit
    is compared only where the two keys' floors are the same — a floor moved
    since the before-gearing baseline (int11's NEON HARBOR and SUNSET BAY,
    int12/int14's GRAND CIRCUIT) moves the laps with it, which is not the
    gearing — and is skipped with the reason printed. Every stock car is
    compared on at least three circuits; its laps' mean change over those is
    within FIT_MEAN (what the fitted thrust scale sets: gearing.py fit), and
    each circuit's within FIT_CELL. (FIT_CELL is the bracket drivers' own
    noise, not the fit's: one driver's lap moves up to ~0.7 % between two
    ROMs whose curves differ in shape alone — the MERIDIAN GT on SUNSET BAY,
    late3 -0.66 % and late +0.46 % — because a braking point lands on
    another tick; the record's table has every cell and how many are within
    0.3 %.)"""
    import json
    import builds as B
    rec = json.loads((SUPERFORGE / "tools" / "fgt" / "solo_laps.json").read_text())
    db, floors = rec["laps"], rec["floors"]
    bad, means, skipped = [], {}, set()
    for m, car in enumerate(CAT.CARS):
        lv = B.levels(m)
        old, new = "/".join(str(v) for v in lv), B.key(lv)
        cells = []
        for circ, laps in db.items():
            ds = [d for d in laps.get(new, {}) if d in laps.get(old, {})]
            if not ds:
                continue
            was_on, now_on = floors.get(circ, {}).get(old), floors.get(circ, {}).get(new)
            if was_on is None or now_on is None or was_on != now_on:
                why = ("no floor recorded for a key" if was_on is None or now_on is None else
                       f"floor moved since the before-gearing baseline ({was_on} -> {now_on}): "
                       f"re-measure `levels` on the current floor")
                skipped.add((circ, why))
                continue
            was = min(laps[old][d] for d in ds)
            now = min(laps[new][d] for d in ds)
            cells.append(now / was - 1.0)
            if abs(now / was - 1.0) > FIT_CELL:
                bad.append(f"{car[0]} {circ}: {was:.2f} -> {now:.2f} ({100 * (now / was - 1):+.2f} %)")
        assert len(cells) >= 3, f"{car[0]}: compared on {len(cells)} circuits on the same floor"
        means[car[0]] = sum(cells) / len(cells)
    for circ, why in sorted(skipped):
        print(f"skipped {circ}: {why}")
    assert not bad, "stock laps moved:\n" + "\n".join(bad)
    off = {n: f"{100 * v:+.2f} %" for n, v in means.items() if abs(v) > FIT_MEAN}
    assert not off, f"a stock car's mean lap moved: {off}"


# =============================================================================
# milestone 2: the final drive (a setting, not a part)
# =============================================================================
FIN_ROW = 20                # the tune shop's FINAL row (menu.asm MDA_FIN_ROW)
ACCEL_ROW = 25              # ...and its acceleration line (MD_ROW + 3)


def shop(s: Session, model: int, parts=(), final=0):
    s.g.boot_to_home()
    s.g.poke_career(credits=500000, model=model, parts=sum(1 << p for p in parts), prog=11, final=final)
    s.g.set_options(mph=False)          # the 0-160 line (a new NTSC career starts at mph: units seat)
    s.g.home_pick(3)
    s.m.advance(30)


def sav_final(s: Session) -> int:
    return s.g.sav()[66] & 3


def test_the_final_drive_is_chosen_in_the_tune_shop_and_kept():
    """The tune shop's left / right: SHORT <- STANDARD -> LONG, a press past
    either end refused. The row reads FINAL and the setting with its arrows;
    the save byte's two bits for the car (SV_FINAL) follow; the acceleration
    line's time is the generator's for that final drive (shorter with SHORT,
    longer with LONG); and the race arms the car with that final drive's row
    and top speed (GR_GEAR bits 1..2 -> fgtr_stats)."""
    import builds as B
    model = 2
    lv = levels(model)
    with Session() as s:
        shop(s, model)
        t = {}
        for press, want, name in ((None, 0, "FINAL < STD >"), ("left", 1, "FINAL  SHORT>"),
                                  ("left", 1, "FINAL  SHORT>"), ("right", 0, "FINAL < STD >"),
                                  ("right", 2, "FINAL <LONG  "), ("right", 2, "FINAL <LONG  ")):
            if press:
                s.g.tap(press, settle=20)
            assert sav_final(s) == want, f"after {press}: SV_FINAL {sav_final(s)}, want {want}"
            row = s.text_rows()[FIN_ROW]
            assert row[2:15] == name, f"after {press}: {row!r}"
            line = s.text_rows()[ACCEL_ROW][2:17]
            cb = CAT.gear_combo(model, 0, want, lv[1])
            ticks = 2 * CAT.sprint_units(CAT.accel_row(model, lv[0], lv[1], 0, want)[0], cb.vmax88, CAT.SPRINT_KMH)
            secs = f"{ticks // 60}.{(ticks % 60) * 100 // 60:02d}"
            assert line.startswith("0-160") and line[6:10] == secs, f"final {want}: {line!r}, want {secs}"
            t[want] = ticks
        assert t[1] < t[0] < t[2], f"0-160 ticks by final drive {t}"
        # the race, LONG: the car armed with that final drive's row and top speed
        s.g.tap("b", settle=70)
        s.g.enter_event(3)
        while s.g.race("US_PHASE") == 0:
            s.m.advance(1)
        grid = s.m.read_bytes(W, s.at("US_GRID"), 2)
        assert grid[1] == 2 << 1, f"GR_GEAR {grid[1]}"
        row, vmax = CAT.accel_row(model, lv[0], lv[1], 0, 2)
        assert rom_row(s) == row and s.g.cars()[0]["VMAX"] == vmax
        assert B.key(B.levels(model, final=2)).endswith("@2.0.2")


def test_a_new_car_comes_with_the_standard_final_drive():
    """A car bought into a garage slot starts STANDARD, whatever the slot's
    last car had (the dealer clears the slot's two bits)."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=500000, model=0, prog=11, final=1)
        assert sav_final(s) == 1
        b = bytearray(s.g.sav())
        b[66] = 0b01010101                      # every slot SHORT
        s.m.write_bytes(W, s.at("US_SAV"), bytes(b))
        s.g.buy_car(1)
        slot = s.g.sav()[8]
        assert slot != 0 and (s.g.sav()[66] >> (2 * slot)) & 3 == 0, f"slot {slot}: {s.g.sav()[66]:08b}"
        assert s.g.sav()[66] & 3 == 1, "the car already in slot 0 lost its final drive"


def test_no_final_drive_is_quickest_on_every_circuit():
    """The trade is sized so each setting wins somewhere: for every build
    measured with all three final drives on all six circuits
    (tools/fgt/solo_laps.json, keys @MODEL.SLOT[.FINAL]), no final drive is
    the quickest on every circuit — SHORT wins somewhere, LONG wins
    somewhere."""
    import json
    db = json.loads((SUPERFORGE / "tools" / "fgt" / "solo_laps.json").read_text())["laps"]
    builds = {}
    for circ, laps in db.items():
        for k, by in laps.items():
            if "@" not in k:
                continue
            base, _, g = k.partition("@")
            parts = g.split(".")
            fin = int(parts[2]) if len(parts) > 2 else 0
            for d, t in by.items():
                builds.setdefault((base, ".".join(parts[:2])), {}).setdefault(circ, {}).setdefault(d, {})[fin] = t
    checked = 0
    for b, circs in builds.items():
        # a circuit counts with a driver measured on all three settings there
        full = {}
        for c, by_d in circs.items():
            for d, f in sorted(by_d.items()):
                if set(f) == {0, 1, 2}:
                    full[c] = f
                    break
        if len(full) < 6:
            continue
        checked += 1
        best = {c: min(f, key=f.get) for c, f in full.items()}
        assert 1 in best.values() and 2 in best.values(), f"{b}: {best} ({full})"
    assert checked >= 2, "fewer than two builds measured with every final drive on all six circuits"
