"""forge_gt (SUPERFORGE GT) — the race's rules, from the lights to the money.

runtime: ~3 min (two whole races are driven), plus the twelve fields measured
parked (three emulators at once, several minutes).

  a race       driven lights to flag by the scripted driver: the events fire
               once and in order, the lap readout and the banners are read
               off the PPU (text map in VRAM, OAM, patched banner tiles
               against the interface sheet), no frame is dropped, and the
               results page and the save agree with the event's prize table
               — on a podium and off it
  laps         crossing the line back and forth scores nothing; only the
               circuit does
  wrong way    facing against the lap raises the banner (blinking), turning
               back clears it
  pause        freezes the cars and the clock (on the grid, the countdown),
               shows its banner, and resumes;
  barriers     the car is never inside a wall tile of the world file, however
               it is driven at one; contact throws sparks (OAM)
  off road     grass holds the car to its cap and throws dust

OAM and patched tiles show the race's state of a frame ago, so every
state-against-PPU comparison reads the state, advances one frame, then reads
the PPU.
"""
import math
import os
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
import gen_game_data as CAT  # noqa: E402

SV_CREDITS, SV_CAR, SV_PROG, SV_CARS, SV_BEST, SV_LAST = 4, 8, 9, 12, 36, 53
EV = dict(COUNT=1, GO=2, LAP=4, FINAL=8, FINISH=16, WALL=32, CONTACT=64, SHIFT=128, PAUSE=256)
PLACES = ["1ST", "2ND", "3RD", "4TH", "5TH", "6TH"]
SURF_ROAD, SURF_KERB, SURF_GRASS, SURF_SAND, SURF_WALL = range(5)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


@pytest.fixture(scope="module")
def art():
    return dict(robj=D.equates(D.GEN / "fgt_tracks.inc"),
                hud=D.equates(D.ASSETS / "fgt_hud_obj.inc"),
                fx=D.equates(D.ASSETS / "fgt_fx.inc"),
                sheet=(D.ASSETS / "fgt_hud_obj.bin").read_bytes())


def banner_shown(s: Session, art) -> str | None:
    """Which banner the PPU is showing: the sprites in OAM 0..5 must be the
    banner cell's tiles, and the tiles in that cell (VRAM) one of the
    interface sheet's banners."""
    robj, hud, sheet = art["robj"], art["hud"], art["sheet"]
    spr = [o for o in s.oam()[0:6] if o["y"] < 224 and not o["large"]]
    if not spr:
        return None
    assert [o["tile"] for o in spr] == [robj["FGT_ROBJ_BANNER"] + 2 * i for i in range(len(spr))]
    assert len({o["y"] for o in spr}) == 1 and \
        [b["x"] - a["x"] for a, b in zip(spr, spr[1:])] == [16] * (len(spr) - 1)
    assert spr[0]["x"] + spr[-1]["x"] + 16 == 256, "the banner is not centred"
    cell = D.slot_tiles_vram(s, s.at("ES_V_FGT_OBJ_CHR", "race"), robj["FGT_ROBJ_BANNER"],
                             len(spr) * 2, 2)
    for name in ("PAUSE", "FINAL_LAP", "WRONG_WAY", "FINISH"):
        t, w = hud[f"FGT_HUD_BANNER_{name}"], hud[f"FGT_HUD_BANNER_{name}_W"] // 8
        want = sheet[t * 32:(t + w) * 32] + sheet[(t + 16) * 32:(t + 16 + w) * 32]
        if w == len(spr) * 2 and cell == want:
            return name
    raise AssertionError(f"{len(spr)} banner sprites show tiles that are no banner of the sheet")


def run_race(s: Session, event: int, model: int, pace: float, art, parts=0):
    """Drive a whole race; returns what was seen on the way."""
    g = s.g
    g.boot_to_home()
    g.poke_career(credits=1000, model=model, parts=parts, prog=event)
    credits0 = g.credits()
    g.enter_event(event, settle=2)
    seen = dict(events=[], banners=[], laps_text=[], clock=None, credits0=credits0)
    chr_words = s.at("ES_V_FGT_OBJ_CHR", "race")

    def on_frame(f, g):
        ev = g.race("US_EV")
        for name, bit in EV.items():
            if ev & bit and name not in ("SHIFT", "CONTACT", "WALL"):
                seen["events"].append((f, name))
        n, lost = D.dropped_sprite_pixels(s, chr_words)
        seen["slivers"] = max(seen.get("slivers", 0), n)
        seen["sliver_over"] = seen.get("sliver_over", 0) + (n > 34)
        seen["dropped_pixels"] = seen.get("dropped_pixels", 0) + lost
        if "FINISH" in [n_ for _f, n_ in seen["events"][-1:]] and "flag_at" not in seen:
            seen["flag_at"] = f
        if "flag_at" in seen and f - seen["flag_at"] < 24:
            seen.setdefault("flag_music", []).append((D.music_level(s), D.music_voices(s)))
        if f % 4 == 0:
            lights = any(o["large"] and o["y"] < 224 for o in s.oam()[0:3])
            b = banner_shown(s, art) if g.race("US_PHASE") >= 1 and not lights else None
            if not seen["banners"] or seen["banners"][-1][1] != b:
                seen["banners"].append((f, b))
        if f % 16 == 0 and f >= 48:              # (the surface uploads over the fade-in)
            row = s.text_rows()[1]
            lap = row[row.index("LAP") + 4:row.index("LAP") + 7] if "LAP" in row else "?"
            if not seen["laps_text"] or seen["laps_text"][-1] != lap:
                seen["laps_text"].append(lap)
        if g.race("US_PHASE") in (1, 2):         # it stops with the flag
            c = s.at("US_CLOCK", "race")
            seen["clock"] = struct.unpack("<3H", s.m.read_bytes(W, c, 6))

    place, frames, _laps = g.drive(on_frame=on_frame, pace=pace)
    seen.update(place=place, frames=frames, dropped=g.dropped, worst=g.worst_v, lines=g.lines)
    g.wait_scene(D.SCENE_MENU)
    return seen


def fades_before_it_stops(levels: list) -> bool:
    """`levels` is [(music level, live voices), ...] from the frame a change of
    song was asked for. The old song must come DOWN before the driver stops
    it for the load (every envelope at rest): at least three falling steps,
    and at most a third of where it began when it stops."""
    start = levels[0][0]
    stop = next((i for i, (_l, v) in enumerate(levels)
                 if v == 0 and all(x[1] == 0 for x in levels[i:i + 3])), None)
    if stop is None or stop < 4:
        return False
    down = [l for l, _v in levels[:stop]]
    return len(set(down)) >= 4 and all(b <= a for a, b in zip(down, down[1:])) \
        and down[-1] * 3 <= start


def check_race(s: Session, seen: dict, event: int):
    """What every finished race must have shown, and what it must have paid."""
    name, _track, laps, _cls, prizes, _rivals = CAT.EVENTS[event]
    ev = [n for _f, n in seen["events"]]
    # ---- events: once each, in order -----------------------------------------
    assert ev.count("GO") == 1 and ev.count("FINISH") == 1 and ev.count("COUNT") == 3
    assert ev.count("FINAL") == (1 if laps > 1 else 0) and ev.count("LAP") == max(0, laps - 2)
    order = [n for n in ev if n != "COUNT"]
    assert order == ["GO"] + ["LAP"] * max(0, laps - 2) + ["FINAL"] * (laps > 1) + ["FINISH"]
    assert ev[:4] == ["COUNT", "COUNT", "COUNT", "GO"]
    # ---- the lap readout in the text layer ------------------------------------
    assert seen["laps_text"] == [f"{n}/{laps}" for n in range(1, laps + 1)], seen["laps_text"]
    # ---- the banners, in the order the race calls them ------------------------
    shown = [b for _f, b in seen["banners"] if b]
    assert shown == (["FINAL_LAP"] if laps > 1 else []) + ["FINISH"], seen["banners"]
    # ---- the PPU's 34 slivers a line (audit-1 14, audit-2 N9 / N13). It IS
    # exceeded: five cars on the same lines as the player threads a pack are
    # 38. What matters is whether a dropped sliver held anything, and that is
    # what is asserted, on every frame of the race: the PPU drops the
    # lowest-numbered sprites on the line — the effects, which are placed in
    # front of the cars for exactly that, then the top rows of the nearest
    # car's box — and not one opaque pixel of them.
    fx, cars = s.sym("ES_O_FGT_FX_OAM", "race"), s.sym("ES_O_FGT_CAR_OAM", "race")
    assert fx["start"] + fx["size"] <= cars["start"], "the effects are not in front of the cars in OAM"
    assert seen["dropped_pixels"] == 0, \
        f"{seen['dropped_pixels']} opaque sprite pixels dropped ({seen['sliver_over']} frames over 34 slivers)"
    assert seen["slivers"] <= 34 + 8, f"{seen['slivers']} sprite slivers on one line"
    # ---- the flag: the race's song fades into the sting, it is not cut ---------
    assert fades_before_it_stops(seen["flag_music"]), f"at the flag the music went {seen['flag_music']}"
    # ---- sixty frames a second -------------------------------------------------
    assert seen["dropped"] == 0, f"{seen['dropped']} frame(s) overran"
    assert seen["worst"] < 0.95 * seen["lines"], \
        f"the busiest frame took {seen['worst']} of {seen['lines']} lines"
    # ---- the results page and the save -----------------------------------------
    place = seen["place"]
    assert 1 <= place <= 6
    rows = s.text_rows()
    assert "RESULTS" in rows[2]
    detail = "\n".join(rows[21:27])
    assert f"YOU FINISHED {PLACES[place - 1]}" in detail
    prize = prizes[place - 1]
    assert str(prize) in detail.split("PRIZE")[1].split("\n")[0]
    fr, sec, mn = seen["clock"]
    assert f"{mn}'{sec:02d}\"{fr * 5 // 3:02d}" in detail, f"race time {seen['clock']} not in {detail!r}"
    assert s.g.credits() == seen["credits0"] + prize
    assert str(seen["credits0"] + prize) in rows[2]
    sav = s.g.sav()
    assert sav[SV_BEST + event] == place
    assert sav[SV_LAST] == place, "round 4: the next grid's slot (SV_LAST) is not this race's place"
    podium = place <= 3
    assert sav[SV_PROG] == event + (1 if podium else 0)
    assert ("NEXT EVENT UNLOCKED" in detail) == podium
    at = s.at("ES_S_FGT_SAVE_RAM")
    assert s.battery_bytes()[at:at + len(sav)] == sav, "the result was not written to the battery"
    # ---- no sprite of the race is still on the picture (audit-1 finding 1) ------
    left = [(o["i"], o["x"], o["y"], o["tile"]) for o in s.shown()]
    assert not left, f"{len(left)} sprites are on the RESULTS page: {left[:6]}"


# =============================================================================
# whole races
# =============================================================================
def test_a_podium_pays_the_purse_and_opens_the_next_event(art):
    """A HALCYON C in the first event: the scripted driver puts it on the
    podium."""
    with Session() as s:
        seen = run_race(s, 0, 2, 1.0, art)
        assert seen["place"] <= 3, f"the HALCYON finished {seen['place']} in the first event"
        check_race(s, seen, 0)
        # B is not a way off this page (it used to skip the change of music)
        s.g.tap("b", settle=30)
        assert "RESULTS" in s.text_rows()[2]
        # CONTINUE -> the events page, with the second event no longer dim; and
        # the tally tune fades out before the menu's song loads (audit-2 N5)
        s.m.advance(90)
        levels = [(D.music_level(s), D.music_voices(s))]
        s.m.advance(1, pad1={"a": True})
        for _ in range(24):
            levels.append((D.music_level(s), D.music_voices(s)))
            s.m.advance(1)
        assert fades_before_it_stops(levels), f"CONTINUE on RESULTS: the music went {levels}"
        s.m.advance(60)
        rows = s.text_rows()
        assert "EVENTS" in rows[2]
        assert not s.shown(), "sprites on the EVENTS page after a race"
        r = next(i for i, row in enumerate(rows) if CAT.EVENTS[1][0] in row)
        c = rows[r].index(CAT.EVENTS[1][0])
        assert s.text_attr(r, c) != 2, "the unlocked event is still drawn dim"
        r3 = next(i for i, row in enumerate(rows) if CAT.EVENTS[2][0] in row)
        assert s.text_attr(r3, rows[r3].index(CAT.EVENTS[2][0])) == 2, "event 3 should be locked"
        s.g.tap("b", settle=70)                  # HOME: the turntable's car and its
        s.m.advance(12)                          # class badge (tuning phase 1), only
        assert [(o["i"], o["pal"]) for o in s.shown()] == [(0, 0), (1, 0), (2, 1)], s.shown()


def test_a_place_off_the_podium_pays_less_and_opens_nothing(art):
    """A stock PICO 13 driven at three fifths of the line's pace."""
    with Session() as s:
        seen = run_race(s, 0, 0, 0.6, art)
        assert seen["place"] >= 4, f"a PICO at 60% pace finished {seen['place']}"
        check_race(s, seen, 0)
        s.g.tap("a", settle=30)
        s.g.tap("down")
        s.g.tap("a", settle=60)                  # the second event is locked
        assert s.g.scene() == D.SCENE_MENU and "EVENTS" in s.text_rows()[2]


def test_no_rival_turns_round_at_the_start():
    """Audit-1 finding 2: every car was seeded with the same waypoint, so the
    front row stood beyond its next ones and drove back for them — a
    half-turn at every start, on every circuit. Through the first six seconds
    no rival may point more than a quarter turn off the racing line's own
    heading where it is, and all five must be making ground."""
    for event in range(6):
        track = CAT.EVENTS[event][1]
        with Session() as s:
            D.on_grid(s, event=event)
            path = s.g.load_path(track)
            n = len(path)
            D.to_green(s)
            worst = [0] * 6
            for _ in range(360):
                s.m.advance(1)                   # the player stays put
                for i, c in enumerate(s.g.cars()[1:], start=1):
                    line = path[c["WP"] % n][2]
                    off = abs((((c["H"] >> 8) - line + 128) % 256) - 128)
                    worst[i] = max(worst[i], off)
            assert max(worst) < 64, \
                f"track {track}: a rival pointed {max(worst) * 360 / 256:.0f} degrees off the line: {worst[1:]}"
            for i, c in enumerate(s.g.cars()[1:], start=1):
                assert c["LAP"] >= 1 and 3 <= c["WP"] < n // 2, \
                    f"track {track}: rival {i} is only at lap {c['LAP']} waypoint {c['WP']} after six seconds"


def lateral_samples(s: Session, path, ticks: int, pad_for=None):
    """Drive `ticks` race ticks (the player by `pad_for`, or parked) and, each
    tick, where every rival is across the road: its offset from the centre
    line at the nearest waypoint (+ = right of travel), the turn across that
    waypoint (256ths, + = right), and the surface under it. The centre line,
    its headings and the surfaces are the converter's files — nothing the
    kernel computed."""
    n = len(path)
    out = {i: [] for i in range(1, 6)}
    state = {"side": 0, "hold": 0, "flip": 0}
    for _ in range(ticks):
        cars = s.g.cars()
        pad = pad_for(s.g, cars, path, state)[0] if pad_for else {}
        for i in range(1, 6):
            c = cars[i]
            best = None
            for k in range(-2, 4):
                j = (c["WP"] + k) % n
                dx = ((c["X"] - path[j][0] + 2048) % 4096) - 2048
                dy = ((c["Y"] - path[j][1] + 2048) % 4096) - 2048
                if best is None or dx * dx + dy * dy < best[0]:
                    best = (dx * dx + dy * dy, j, dx, dy)
            _, j, dx, dy = best
            h = path[j][2] * 2 * math.pi / 256
            lat = dx * math.cos(h) + dy * math.sin(h)
            turn = ((path[(j + 1) % n][2] - path[(j - 1) % n][2] + 128) % 256) - 128
            out[i].append((lat, turn, c["X"], c["Y"]))
        s.m.advance(1, pad1=pad)
    return out


def test_the_quick_cars_hold_the_inside_and_the_slow_ones_go_wide():
    """The owner's second play-test: "Have the slower, less tuned cars take
    wider, unoptimized turns, while the faster cars hold the inside and make
    it harder for the player to pass."

    The rivals follow baked lines (tools/fgt/lines_bake.py), and the line a
    rival takes goes by its grid place: the two at the front (every field's
    quickest, as test_every_field_is_on_the_grid_in_its_measured_pace_order
    measures) INSIDE, the middle car MIDDLE, the two at the back WIDE.
    Measured across the road against the converter's centre line (the path's
    own points and headings, nothing the kernel computed), over a race on
    SUNSET BAY driven by the sweep's scripted player, from the twentieth
    second (by then every rival has left its grid lane for its own line —
    the start maneuver, tests/test_forge_gt_lines.py): in the bends the order
    of the grid, back to front, is the order across the road, outside to
    inside — the quick cars well inside the centre line, the slow ones
    outside it, the two groups visibly apart. Nobody pays for it on the
    grass."""
    import field_sweep as FS
    event = 0
    track = CAT.EVENTS[event][1]
    T = D.Track(track)
    drivers = [CAT.DRIVERS[r[3]] for r in CAT.EVENTS[event][5]]   # car 1 = the list's first
    with Session() as s:
        D.on_grid(s, event=event, model=0)
        path = s.g.load_path(track)
        D.to_green(s)
        state = {"side": 0, "hold": 0, "flip": 0}
        for _ in range(20 * 60):
            s.m.advance(1, pad1=FS.pad_for(s.g, s.g.cars(), path, state)[0])
        samples = lateral_samples(s, path, 60 * 60, pad_for=FS.pad_for)
    inside = {}
    for i, v in samples.items():
        bend = [lat * (1 if t > 0 else -1) for lat, t, _x, _y in v if abs(t) >= 10]
        assert len(bend) > 300, f"car {i}: too few samples in bends ({len(bend)})"
        inside[i] = sum(bend) / len(bend)
        off = sum(1 for _l, _t, x, y in v if SURF_GRASS <= T.surface(x, y) <= SURF_WALL)
        assert off <= len(v) // 100, f"car {i} ({drivers[i - 1][0]}) off the road {off} ticks of {len(v)}"
    report = {i: (drivers[i - 1][0], round(inside[i], 1)) for i in range(1, 6)}
    # the grid's order, back to front, is the bends' order, outside to inside,
    # LINE BY LINE: the two at the back share the WIDE line and the two at
    # the front the INSIDE one (lines_bake.py LINE_BY_CAR), and which of two
    # cars on one line averages a texel further in is where each was
    # sampled, not the rule — every car on a line outside every car on the
    # next line in
    import lines_bake as LB
    by_line = {}
    for i in range(1, 6):
        by_line.setdefault(LB.LINE_BY_CAR[i], []).append(i)
    order = sorted(by_line, reverse=True)            # WIDE (2), MIDDLE (1), INSIDE (0)
    for a, b in zip(order, order[1:]):
        out_most = max(inside[i] for i in by_line[a])
        in_least = min(inside[i] for i in by_line[b])
        assert out_most < in_least, \
            f"cars {by_line[a]} (line {a}) not outside cars {by_line[b]} (line {b}): {report}"
    assert max(inside[1], inside[2]) <= 0, f"the slowest cars do not go wide: {report}"
    assert min(inside[4], inside[5]) >= 6, f"the quickest cars do not hold the inside: {report}"
    assert min(inside[4], inside[5]) - max(inside[1], inside[2]) >= 12, \
        f"the quick and the slow cars are not on visibly different lines: {report}"


@pytest.fixture(scope="module")
def parked_runs(tmp_path_factory):
    """tools/fgt/field_sweep.py --parked 2 on all twelve events, three
    emulators at once: {"laps": {(event, car): [s, ...]}, "parked": {event:
    ((x, y), (x, y, speed) at the end)}, "eased": {event: n}}."""
    import subprocess
    groups = ("0,3,6,9", "1,4,7,10", "2,5,8,11")
    procs = []
    for k, grp in enumerate(groups):                 # one emulator a process
        env = dict(os.environ, SF_MESEN_HOME=str(tmp_path_factory.mktemp(f"parked{k}")))
        procs.append(subprocess.Popen(
            [sys.executable, str(SUPERFORGE / "tools" / "fgt" / "field_sweep.py"), grp, "--parked", "2"],
            cwd=SUPERFORGE, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
    laps, parked, eased = {}, {}, {}
    for p in procs:
        out, err = p.communicate()
        assert p.returncode == 0, f"field_sweep --parked failed:\n{out[-2000:]}\n{err[-2000:]}"
        for line in out.splitlines():
            w = line.split()
            if w[:1] == ["laps"]:
                laps[(int(w[1]), int(w[2]))] = [float(x) for x in w[3:]]
            elif w[:1] == ["event"] and "parked" in w:
                at = line[line.index("at (") + 4:line.index(")")]
                end = line[line.rindex("(") + 1:line.rindex(")")]
                parked[int(w[1])] = (tuple(int(x) for x in at.split(",")),
                                     tuple(int(x) for x in end.split(",")))
                eased[int(w[1])] = int(line.split("eased ")[1].split()[0])
    assert sorted(parked) == list(range(len(CAT.EVENTS))), f"events measured: {sorted(parked)}"
    return {"laps": laps, "parked": parked, "eased": eased}


def test_every_field_is_on_the_grid_in_its_measured_pace_order(parked_runs):
    """The owner's request: "have the slower, less tuned cars take wider,
    unoptimized turns, while the faster cars hold the inside". A rival's line
    goes by its grid place (car 5, pole, and car 4 INSIDE ... cars 2 and 1
    WIDE). Since phase 2 the grid is no longer the pace order (design.md
    §1.2 "The field", rule 5: car 1 starts behind car 2 and car 3 behind
    car 4, each quicker than the car ahead of it, so each is held up and
    passes): the field's pace order is the DESIGNED one — the order of the
    rivals' flying laps alone as lines_model.py works them out from the
    build's own blobs (field_design.flying, the arithmetic the designer
    used) — and the race has to run in it.

    Measured on the emulator, all twelve events (tools/fgt/field_sweep.py
    --parked): each field races with the player's car taken off the circuit
    at the green, parked far from the line and counted home — so the
    catch-up eases nobody (in a race it eases the leader, so a race's lap
    times are not the leader's pace: test_a_parked_run_is_uneased holds it)
    and nobody is in anyone's way but each other's — and every rival's
    second lap (its first flying one) is timed by the race ticks on which it
    crosses the line, read every fourth frame. On every event: the measured
    order of the five flying laps is the designed order, each car more than
    the measurement's resolution apart (0.1 s: no near-ties a race could
    flip, audit-8 A8-4), car 5 (pole) the quickest, each designed passer
    quicker than the car it starts behind (field_design.pairs_for: car 1
    behind car 2 and car 3 behind car 4; on SAKURA RING, int8, car 1 only); and the
    parked car never moved."""
    import field_design as FD
    laps, parked = parked_runs["laps"], parked_runs["parked"]
    report, wrong = {}, []
    for e, (name, track, *_rest, rivals) in enumerate(CAT.EVENTS):
        (px, py), (ex, ey, espd) = parked[e]
        assert (ex, ey, espd) == (px, py, 0), f"{name}: the parked car moved: {parked[e]}"
        flying = []
        for i in range(1, 6):
            t = laps.get((e, i), [])
            assert len(t) >= 2, f"{name}: car {i} completed {len(t)} laps"
            flying.append(t[1])
        designed = [FD.flying(track, m, tune, drv, FD.LINE_BY_CAR[k + 1])
                    for k, (m, tune, _paint, drv) in enumerate(rivals)]
        order = sorted(range(5), key=lambda i: flying[i])
        want = sorted(range(5), key=lambda i: designed[i])
        report[name] = (flying, [round(x, 2) for x in designed])
        if order != want or not all(flying[order[i + 1]] > flying[order[i]] + 0.1 for i in range(4)) \
                or order[0] != 4 or not all(flying[a - 1] < flying[b - 1] for a, b in FD.pairs_for(track, e)):
            wrong.append(name)
    assert not wrong, "the field does not run in its designed pace order (cars 1 -> 5, back -> " \
        "pole: flying lap s measured / designed, each more than 0.1 s apart, the pole car quickest, " \
        "each designed passer quicker than the car it starts behind, field_design.pairs_for): " + \
        "; ".join(f"{n} {report[n][0]} / {report[n][1]}" for n in wrong)


def test_a_parked_run_is_uneased(parked_runs):
    """Audit-8 A8-3 (b): the grid-order test and the field design both rest
    on a parked run being every rival's OWN pace — the catch-up off because
    the player is counted home. Read every fourth frame of all twelve parked
    runs: no rival's pace (CF_TGTE, the speed fgt_lines.asm holds it to) is
    ever under its line's pace for where it is (CF_TGT, worked out from the
    blob's speed code and the car)."""
    assert parked_runs["eased"] and not any(parked_runs["eased"].values()), \
        f"the catch-up eased a rival in a parked run: {parked_runs['eased']}"


def ease_of(pace: int, gap: int, laps_ahead: int, row) -> int:
    """The rubber band's easing (fgt_lines.asm fgtl_pace) of a rival `gap`
    waypoints ahead of the player (laps included; `laps_ahead` its laps over
    the player's) on a difficulty's `row` (gen_game_data RUBBER_BAND): the
    band's 256ths of the pace, the last band held; nothing behind."""
    if laps_ahead < 0 or gap < 0:
        return 0
    band = CAT.RB_N - 1 if laps_ahead >= 2 else min(gap >> CAT.RB_SHIFT, CAT.RB_N - 1)
    e = row[band]
    return (pace >> 8) * e + (((pace & 255) * e) >> 8)


def test_the_catch_up_only_slows_a_rival_far_ahead_and_never_brakes_it():
    """The record (§1.2): a rival ahead of the player runs under its pace by
    its gap's band of NORMAL's rubber band (gen_game_data RUBBER_BAND: none
    in the first bands, more the further ahead, the last band held); nobody
    behind is ever sped up; and (audit-5 A5-4) the easing makes a rival
    coast, never brake.
    A rival follows a baked line, and its pace there is the line's speed
    code for its cell times its AISPD, never past its AITOP (fgt_lines.asm
    fgtl_pace). The player is parked on the grid; every rival's SPEED is
    read each tick against that pace worked out from the blob's own bytes
    (tools/fgt/lines_model.py), eased by its band, five seconds after it
    entered the band (it coasts down a speed unit a tick); its cap
    (CAR_AITOP) is checked against the catalogue (the car's top speed times
    its driver's share); and on a straight — this cell and the one before
    at the cap — it never brakes. Over its pace only while coming down to it
    at the kernel's own rate (FGT_LN_DECEL a tick: a pace steps down at a
    cell's edge, and a follower slows to it, it does not jump)."""
    import lines_model as LM
    event = 0
    track = CAT.EVENTS[event][1]
    tr = LM.Data(D.ASSETS, D.GEN / "fgt_lines.inc").track(track)
    with Session() as s:
        D.on_grid(s, event=event)
        path = s.g.load_path(track)
        n = len(path)
        D.to_green(s)
        cars = s.g.cars()
        for i, (m, tune, _p, d) in enumerate(CAT.EVENTS[event][5], start=1):
            want = CAT.vmax(min(CAT.LEVELS - 1, CAT.CARS[m][6][1] + tune)) * 256 * CAT.DRIVERS[d][2]
            assert abs(cars[i]["AITOP"] - want) <= 6, f"rival {i}: cap {cars[i]['AITOP']}, catalogue {want:.0f}"
        row = CAT.RUBBER_BAND["NORMAL"]
        seen = {"near": 0, "far": 0}
        over = []
        brakes = 0
        entered = {i: (None, 0) for i in range(1, 6)}     # (band, tick it began)
        # a pace steps down at a cell's edge; a follower over it comes down at
        # the kernel's own rate, so a car over its pace and slowing at that
        # rate is not running over it
        import re as _re
        decel = int(_re.search(r"^FGT_LN_DECEL = (\d+)", (SUPERFORGE / "engine" / "features" / "fgt_race"
                                / "fgt_lines.asm").read_text(), _re.M).group(1))
        last = {i: (0, False) for i in range(1, 6)}
        prev_st = {i: -1 for i in range(1, 6)}
        rate = []
        for tick in range(60 * 60):
            s.m.advance(1)                       # the player stays put
            me = s.g.cars()[0]
            for i, c in enumerate(s.g.cars()[1:], start=1):
                pace = tr.target(c["LN"], c["ST"], c["AISPD"], c["AITOP"], c["AISPDD"])
                ahead = (c["LAP"] - me["LAP"]) * n + c["WP"] - me["WP"]
                ease = ease_of(pace, ahead, c["LAP"] - me["LAP"], row)
                bi = None if ahead < 0 else min(ahead >> CAT.RB_SHIFT, CAT.RB_N - 1)
                band = None if not ease else "far" if bi == CAT.RB_N - 1 else ("near", bi)
                cap = pace - ease
                if band:
                    seen["far" if band == "far" else "near"] += 1
                if entered[i][0] != band:
                    entered[i] = (band, tick)
                bad = tick - entered[i][1] > 300 and c["SPD"] > cap + 12 and not c["HIT"] \
                    and c["SPD"] > last[i][0] - decel + 4
                if bad and last[i][1]:           # (the step's own tick: not slowing yet)
                    over.append((i, band, c["ST"], c["SPD"], cap))
                last[i] = (c["SPD"], bad)
                # ...and the pace it is held to IS that eased pace, at the
                # band's rate — not more eased (the kernel's target, CF_TGTE,
                # free of a pass; worked out once a station, so not on the
                # tick a station or a band begins)
                # (the held last band: a band of the ramp is crossed in well
                # under a second here, and its station's pace was worked out
                # with the waypoint before that station's — the band-by-band
                # arithmetic is test_forge_gt_rubberband's)
                if band == "far" and tick - entered[i][1] > 300 and not c["PASS"] and c["ST"] == prev_st[i] \
                        and abs(c["TGTE"] - cap) > 2:
                    rate.append((i, band, c["ST"], c["TGTE"], cap))
                prev_st[i] = c["ST"]
                straight = pace == c["AITOP"] and \
                    tr.target(c["LN"], (c["ST"] - 2) % tr.S, c["AISPD"], c["AITOP"], c["AISPDD"]) == c["AITOP"]
                if straight and c["CTL"] & 2:
                    brakes += 1
        assert seen["near"] > 100 and seen["far"] > 1000, f"the run never put rivals far ahead: {seen}"
        assert not over, f"a rival ran over its (eased) pace: {over[:5]}"
        assert not rate, f"a rival's pace is not its line's, eased by its band's rate: {rate[:5]}"
        assert brakes == 0, f"rivals braked on a straight on {brakes} ticks"


def test_the_first_event_is_a_podium_for_its_own_stock_car():
    """The owner: "a well executed racer [can] come in the top 3 even if we
    haven't unlocked all the tuning upgrades." ROOKIE CUP 1 — the first race
    every new career meets — driven lights to flag in the car it is meant for
    (the cheapest, no parts) by the sweep's scripted driver
    (tools/fgt/field_sweep.py: follows the line, brakes for it, pulls out to
    pass on the free side). The place is read off the results the game banks
    (US_RES_PLACE), and the car must have finished the race."""
    import field_sweep as FS
    import field_design as FE
    line = FS.race(0, 0)
    place = int(line.split("place ")[1].split()[0])
    assert FE.CLASS_CAR[0] == 0
    assert 1 <= place <= 3, f"the first event in its stock car: {line}"


def put_car(s: Session, x: int, y: int, heading=None):
    """A test aid: the player's car at rest at a world position."""
    cars = s.at("US_CARS", "race")
    for field, v in ((0, x), (1, y), (2, 0), (3, 0), (4, x), (5, y), (8, 0), (9, 0)):
        s.m.write_bytes(W, cars + field * 12, struct.pack("<H", v & 0xFFFF))
    if heading is not None:
        for field in (6, 7):
            s.m.write_bytes(W, cars + field * 12, struct.pack("<H", heading & 0xFFFF))


def test_the_start_line_and_painted_run_off_drive_as_road(art):
    """Audit-1 finding 6. The art bible's surface codes 5 (start line) and 6
    (painted run-off) are road; the kernel halved grip and pull on anything
    above kerb, and the Python model carried the same rule, so the
    tick-for-tick test agreed by construction. Here the expectation is the
    bible's: from rest, the same throttle gives the same speed on codes 0, 5
    and 6 — and clearly less on grass. (int11: NEON HARBOR's pavement, its
    painted run-off, is wall now — the int10 audit-1 A1-6 — so code 6 is
    GRAND CIRCUIT's pit apron.)"""
    bible = (SUPERFORGE / "docs" / "fgt" / "art_bible.md").read_text()
    assert "| 5 |" in bible and "| 6 |" in bible, "the art bible no longer lists codes 5 and 6"
    found = {}
    for event in (5, 0):                         # GRAND CIRCUIT (the pit apron), SUNSET BAY
        T = D.Track(CAT.EVENTS[event][1])
        spots = {}
        for ty in range(8, 504):                 # a tile of each surface, from the world file
            for tx in range(8, 504):
                code = T.surf[T.world[ty * 512 + tx]]
                if code in (0, 5, 6, 2, 3) and code not in spots:
                    spots[code] = (tx * 8 + 4, ty * 8 + 4)
        with Session() as s:
            D.on_grid(s, event=event)
            D.to_green(s)
            D.rivals_away(s)
            speeds = {}
            for code, at in sorted(spots.items()):
                put_car(s, *at)
                s.m.advance(2)                   # the car reads the surface it stands on
                put_car(s, *at)                  # (in fourteen ticks it moves under two
                s.m.advance(14, pad1={"b": True})    # texels: it stays on this tile)
                c = s.g.cars()[0]
                assert T.surface(c["X"], c["Y"]) == code
                speeds[code] = c["SPD"]
        for code in (5, 6):
            if code in speeds:
                assert speeds[code] == speeds[0], \
                    f"event {event}: surface {code} gave {speeds[code]} where road gave {speeds[0]}"
        for code in (2, 3):
            if code in speeds:
                assert speeds[code] < speeds[0] * 0.7, \
                    f"event {event}: surface {code} gave {speeds[code]}, road {speeds[0]}"
        found.update(speeds)
    assert 6 in found and (2 in found or 3 in found), f"surfaces tried: {sorted(found)}"


def nearest_index(path, c, hint=None) -> int:
    """The racing-line point nearest the car (searched round `hint`)."""
    n = len(path)
    span = range(n) if hint is None else [(hint + k) % n for k in range(-6, 30)]
    return min(span, key=lambda i: (((path[i][0] - c["X"] + 2048) % 4096) - 2048) ** 2
               + (((path[i][1] - c["Y"] + 2048) % 4096) - 2048) ** 2)


def follow(s: Session, path, frames, each=None):
    """Drive the line by where the car IS (the race's own waypoint is what
    these tests break on purpose)."""
    n = len(path)
    at = nearest_index(path, s.g.cars()[0])
    for f in range(frames):
        c = s.g.cars()[0]
        at = nearest_index(path, c, at)
        pad = D.steer_to(c, *D.play.aim(path, at + 3, c))
        adv = path[(at + 1) % n][3] * 8 * c["AISPD"] / 128.0
        if c["SPD"] > adv + 40:
            pad["y"] = True
        elif c["SPD"] < adv:
            pad["b"] = True
        s.m.advance(1, pad1=pad)
        if each and each(f, s.g.cars()[0], at) is False:
            return f
    return frames


def test_a_car_that_cuts_the_line_is_found_again_and_one_that_skips_too_far_is_brought_back(art):
    """Audit-1 finding 10: after a cut that skipped more than three waypoints
    the lap counter froze for the rest of the race, silently. Now a car that
    has been moving for two seconds without reaching a waypoint looks much
    further along (and wider); and one the race cannot find for ten seconds
    is put back on the line at the last waypoint it was seen at."""
    with Session() as s:
        D.on_grid(s, event=0)
        D.to_green(s)
        D.rivals_away(s)
        path = s.g.load_path(0)
        n = len(path)
        follow(s, path, 900)
        c = s.g.cars()[0]
        assert c["LAP"] == 1 and c["WP"] > 30
        # ---- a cut: six waypoints further round, facing along the line ----------
        wp = c["WP"]
        x, y, h = path[(wp + 6) % n][:3]
        put_car(s, x, y, heading=h << 8)
        trace = []

        def watch(f, c, at):
            trace.append((c["WP"], at))
            assert not s.g.race("US_EV") & (1 << 9), "a cut within reach was treated as lost"
        follow(s, path, 420, watch)
        assert trace[40][0] == wp, "the short look-ahead should not have found the car yet"
        engine, true = trace[-1]
        assert min((true - engine) % n, (engine - true) % n) <= 3, \
            f"the line was never picked up again: the race has waypoint {engine}, the car is at {true}"
        assert s.g.cars()[0]["LAP"] == 1
        # ---- too far: the race believes the car is forty waypoints back. It
        # drives on, on the road; ten seconds later it is back where it was seen
        c = s.g.cars()[0]
        lost_wp = (c["WP"] - 40) % n
        cars = s.at("US_CARS", "race")
        s.m.write_bytes(W, cars + 13 * 12, struct.pack("<H", lost_wp))      # CF_WP
        seen, prev = {}, []

        def until_rescue(f, c, at):
            if s.g.race("US_EV") & (1 << 9):
                seen["at"] = (f, c, prev[-1], prev[-2])
                return False
            prev[:] = (prev + [dict(c)])[-2:]
        follow(s, path, 1500, until_rescue)
        assert "at" in seen, "a car the race had lost for good was never brought back"
        f, c, before, before2 = seen["at"]
        assert f > 450, f"brought back after only {f} ticks"
        # (int10) at the waypoint it was seen at — or, where that waypoint is
        # still ahead of the car along the line's direction there, the one
        # before it, and so on (fgtr_rescue_now steps back up to
        # FGT_RESCUE_BACK - 1, five: a rescue never carries a car forward).
        # On the gearing's rows the car runs further in its ten seconds,
        # round bends where waypoint 36's direction puts it "behind" that
        # waypoint: it was set down two back (34)
        back = next((k for k in range(6) if (c["X"], c["Y"]) == tuple(path[(lost_wp - k) % n][:2])), None)
        assert back is not None and c["WP"] == lost_wp, \
            f"put at {(c['X'], c['Y'])}, not on waypoints {lost_wp - 5}..{lost_wp} (WP {c['WP']})"
        assert c["LAP"] == 1 and c["SPD"] == 0
        # (int14, the int10 audit-1 A1-9) ...and the step-back rule's own
        # condition, read off the car where the rescue found it (the tick
        # before it, within one tick's run of the car): every waypoint it
        # stepped back over was still AHEAD of the car along the line's
        # direction there, and the one it stopped at was not — unless it
        # stopped at the furthest back a rescue goes
        import math
        tick = math.hypot(before["X"] - before2["X"], before["Y"] - before2["Y"]) + 2

        def past(k):
            """how far past waypoint lost_wp - k, along the line's direction
            there (toward the next waypoint), the car was"""
            x, y = path[(lost_wp - k) % n][:2]
            nx, ny = path[(lost_wp - k + 1) % n][:2]
            ux = (nx - x + 2048) % 4096 - 2048
            uy = (ny - y + 2048) % 4096 - 2048
            ln = math.hypot(ux, uy) or 1.0
            dx = (before["X"] - x + 2048) % 4096 - 2048
            dy = (before["Y"] - y + 2048) % 4096 - 2048
            return (dx * ux + dy * uy) / ln
        ahead = [(lost_wp - k, round(past(k), 1)) for k in range(back + 1)]
        print(f"rescued {back} back from {lost_wp}: past each waypoint (texels) {ahead}, a tick {tick:.1f}")
        assert all(past(k) < tick for k in range(back)), \
            f"stepped back over a waypoint the car was already past: {ahead}"
        assert back == 5 or past(back) > -tick, f"stepped back {back}, short of a waypoint still ahead: {ahead}"


def test_holding_the_brake_is_not_being_stuck(art):
    """Audit-1 finding 16: throttle and brake held together tripped the
    rescue and moved the car FORWARD to its waypoint, every 90 ticks."""
    with Session() as s:
        D.on_grid(s, event=0)
        D.to_green(s)
        c0 = s.g.cars()[0]
        for _ in range(300):
            s.m.advance(1, pad1={"b": True, "y": True})
            assert not s.g.race("US_EV") & (1 << 9), "a braking car was rescued"
        c = s.g.cars()[0]
        assert (c["X"], c["Y"]) == (c0["X"], c0["Y"])


def test_the_race_clock_holds_at_its_last_readable_time(art):
    """Audit-1 finding 17: past ten minutes the single minutes digit printed
    ':'. The clock holds at 9'59" instead."""
    with Session() as s:
        D.on_grid(s, event=0)
        D.to_green(s)
        s.m.advance(30, pad1={"b": True})
        clk = s.at("US_CLOCK", "race")
        s.m.write_bytes(W, clk, struct.pack("<3H", 30, 59, 9))    # 9'59"50
        s.m.advance(4, pad1={"b": True})         # (the text row reaches VRAM a frame on)
        for _ in range(200):
            s.m.advance(1, pad1={"b": True})
            row = s.text_rows()[1]
            assert "9'59\"" in row and ":" not in row, row
        fr, sec, mn = struct.unpack("<3H", s.m.read_bytes(W, clk, 6))
        assert (mn, sec) == (9, 59) and fr <= 59


# =============================================================================
# laps, wrong way, pause
# =============================================================================
def test_crossing_the_line_back_and_forth_is_not_a_lap(art):
    with Session() as s:
        D.on_grid(s, event=0)
        D.to_green(s)
        D.rivals_away(s)
        s.m.advance(150, pad1={"b": True})       # over the line: the race's lap 1
        c = s.g.cars()[0]
        assert c["LAP"] == 1
        wp0 = c["WP"]
        for _ in range(3):
            # turn round, back over the line, turn round, over it again
            for want in (0x8000, 0):
                h0 = s.g.cars()[0]["H"]
                for _ in range(500):
                    c = s.g.cars()[0]
                    if ((c["H"] - h0) & 0xFFFF) in range(0x7E00, 0x8200):
                        break
                    s.m.advance(1, pad1={"left": True, "b": c["SPD"] < 180})
                s.m.advance(110, pad1={"b": True})
            c = s.g.cars()[0]
            assert c["LAP"] == 1, "a lap was scored by wiggling across the line"
        assert s.text_rows()[1].count("LAP 1/") == 1
        assert 0 <= (s.g.cars()[0]["WP"] - wp0) % len(s.g.load_path(0)) < 30


def test_wrong_way_raises_the_banner_and_turning_back_clears_it(art):
    with Session() as s:
        D.on_grid(s, event=0)
        D.to_green(s)
        D.rivals_away(s)
        s.m.advance(120, pad1={"b": True})
        assert banner_shown(s, art) is None
        h0 = s.g.cars()[0]["H"]
        for _ in range(500):                     # turn right round
            c = s.g.cars()[0]
            if ((c["H"] - h0) & 0xFFFF) in range(0x7E00, 0x8200):
                break
            s.m.advance(1, pad1={"left": True, "b": c["SPD"] < 180})
        states = []
        hold = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["FGT_WRONG_HOLD"]
        for _ in range(200):                     # and drive against the lap
            wrong = s.g.race("US_WRONG")         # (the PPU shows this next frame)
            s.m.advance(1, pad1={"b": True})
            states.append(banner_shown(s, art))
            assert states[-1] is None or wrong >= hold, \
                f"the banner is up after only {wrong} ticks against the lap"
        assert "WRONG_WAY" in states, "driving against the lap never raised the banner"
        first = states.index("WRONG_WAY")
        tail = states[first:]
        flips = sum(1 for a, b in zip(tail, tail[1:]) if a != b)
        assert flips >= 4 and set(tail) == {"WRONG_WAY", None}, "the banner does not blink"
        assert s.g.cars()[0]["LAP"] <= 1
        h0 = s.g.cars()[0]["H"]
        for _ in range(500):                     # turn back
            c = s.g.cars()[0]
            if ((c["H"] - h0) & 0xFFFF) in range(0x7E00, 0x8200):
                break
            s.m.advance(1, pad1={"left": True, "b": c["SPD"] < 180})
        s.m.advance(40, pad1={"b": True})
        for _ in range(40):
            s.m.advance(1, pad1={"b": True})
            assert banner_shown(s, art) is None, "the banner stayed up after turning back"


def test_pause_freezes_cars_and_clock_and_resumes(art):
    with Session() as s:
        D.on_grid(s, event=0)
        # START during the lights pauses too (int8: the pause menu restarts or
        # leaves the race from the grid): the countdown holds, the PAUSE banner
        # takes the lights' place, and START goes on with the countdown
        s.m.advance(60)
        s.g.tap("start")
        assert s.g.race("US_PAUSE") == 1
        timer = s.g.race("US_TIMER")
        s.m.advance(30)
        assert s.g.race("US_TIMER") == timer and banner_shown(s, art) == "PAUSE"
        s.g.tap("start")
        assert s.g.race("US_PAUSE") == 0 and s.g.race("US_TIMER") < timer
        D.to_green(s)
        s.m.advance(20, pad1={"b": True})
        s.g.tap("start")                         # ...and in the race's first second
        assert s.g.race("US_PAUSE") == 1
        s.g.tap("start")
        assert s.g.race("US_PAUSE") == 0
        s.m.advance(120, pad1={"b": True})
        s.m.advance(2, pad1={"start": True, "b": True})
        s.m.advance(6)
        assert s.g.race("US_PAUSE") == 1
        cars0, clock0, text0 = s.g.cars(), s.text_rows()[1], None
        wheels = set()
        for _ in range(90):
            s.m.advance(1, pad1={"b": True, "right": True})
            assert banner_shown(s, art) == "PAUSE"
            wheels.add(s.cgram(128 + 10, 2))     # the player's wheel spokes
        assert len(wheels) == 1, "the wheels kept turning while the race was paused"
        assert s.g.cars() == cars0, "a car moved while the race was paused"
        assert s.text_rows()[1] == clock0, "the clock ran while the race was paused"
        s.m.advance(2, pad1={"start": True})
        s.m.advance(4, pad1={"b": True})
        assert s.g.race("US_PAUSE") == 0
        s.m.advance(60, pad1={"b": True})
        assert banner_shown(s, art) is None
        assert s.g.cars()[0]["X"] != cars0[0]["X"] or s.g.cars()[0]["Y"] != cars0[0]["Y"]
        assert s.text_rows()[1] != clock0


def test_the_corner_arrow_points_the_way_the_road_then_goes(art):
    """Pace notes. Over a lap of the scripted driver on PINE RIDGE: whenever
    the arrow sprite is up, its cell in VRAM is one of the sheet's six arrows;
    both directions and more than one strength are seen; and for every
    medium or sharp arrow, the car — once it reaches the stretch the arrow
    was about — turns the way the arrow pointed. The arrow is checked against
    where the car then went, not against the number it was computed from."""
    robj, hud, sheet = art["robj"], art["hud"], art["sheet"]
    near, span = 4, 6                            # fgt_hud's HD_ARROW_NEAR / _SPAN
    arrows = {}
    for name in ("L1", "L2", "L3", "R1", "R2", "R3"):
        t = hud[f"FGT_HUD_ARROW_{name}"]
        arrows[sheet[t * 32:(t + 2) * 32] + sheet[(t + 16) * 32:(t + 18) * 32]] = name
    with Session() as s:
        D.on_grid(s, event=1, model=1)
        D.to_green(s)
        D.rivals_away(s)
        path = s.g.load_path(s.u8("US_TRACK"))
        n = len(path)
        trace, shown = [], []                    # (lap * n + wp, heading), arrow
        chr_base = s.at("ES_V_FGT_OBJ_CHR", "race")
        for f in range(7000):
            c = s.g.cars()[0]
            if c["LAP"] >= 2 and c["WP"] > near + span + 2:
                break
            tx, ty = D.play.aim(path, c["WP"] + 3, c)
            pad = D.steer_to(c, tx, ty)
            adv = path[(c["WP"] + 1) % n][3] * 8 * c["AISPD"] / 128.0
            if c["SPD"] > adv + 40:
                pad["y"] = True
            elif c["SPD"] < adv:
                pad["b"] = True
            s.m.advance(1, pad1=pad)             # (the PPU now shows this state)
            trace.append((c["LAP"] * n + c["WP"], c["H"]))
            o = s.oam()[17]
            if o["y"] < 224:
                assert o["tile"] == robj["FGT_ROBJ_ARROW"] and not o["large"] and o["pal"] == 6
                cell = D.slot_tiles_vram(s, chr_base, robj["FGT_ROBJ_ARROW"], 2, 2)
                assert cell in arrows, "the arrow sprite shows tiles that are no arrow"
                shown.append(arrows[cell])
            else:
                shown.append(None)
        assert c["LAP"] >= 2, "the lap was never completed"
        names = {a for a in shown if a}
        assert {a[0] for a in names} == {"L", "R"}, f"arrows seen: {sorted(names)}"
        assert len({a[1] for a in names}) >= 2, f"arrow strengths seen: {sorted(names)}"
        up = sum(1 for a in shown if a) / len(shown)
        assert 0.1 < up < 0.9, f"the arrow was up for {up:.0%} of the lap"
        # ---- each medium or sharp arrow, against the car's own turn through
        # the stretch it was about: from `near` waypoints on, for `span` more --
        first_at = {}
        for i, (pos, _h) in enumerate(trace):
            first_at.setdefault(pos, i)
        checked = 0
        for i in range(0, len(shown), 15):
            a = shown[i]
            if not a or a[1] == "1":
                continue
            pos = trace[i][0]
            i1, i2 = first_at.get(pos + near), first_at.get(pos + near + span)
            if i1 is None or i2 is None:
                continue
            turn = ((trace[i2][1] - trace[i1][1] + 0x8000) & 0xFFFF) - 0x8000
            assert (turn > 0) == (a[0] == "R") and abs(turn) > 1500, \
                f"frame {i}: arrow {a}, but through that stretch the car turned {turn}"
            checked += 1
        assert checked >= 12, f"only {checked} arrows were checked against the road"


# =============================================================================
# barriers and the verge
# =============================================================================
def drive_at(s: Session, target, frames, on_tick):
    for _ in range(frames):
        c = s.g.cars()[0]
        pad = D.steer_to(c, *target)
        pad["b"] = True
        s.m.advance(1, pad1=pad)
        if on_tick(s.g.cars()[0]) is False:
            break


def test_the_car_is_never_inside_a_barrier_and_contact_throws_sparks(art):
    """For the first circuit with a barrier near its grid: drive straight at
    the nearest wall tile and keep the throttle open against it."""
    robj, fx = art["robj"], art["fx"]
    spark_tiles = {robj["FGT_ROBJ_FX"] + fx[f"FGT_FX_SPARKS_{i}"] for i in range(4)}
    for event in range(6):
        track = CAT.EVENTS[event][1]
        T = D.Track(track)
        with Session() as s:
            D.on_grid(s, event=event)
            c = s.g.cars()[0]
            wall = T.nearest(c["X"], c["Y"], SURF_WALL)
            if wall is None:
                continue
            D.to_green(s)
            D.rivals_away(s)
            seen = dict(hit=0, sparks=0, inside=0, speeds=[])

            def on_tick(c):
                if T.surface(c["X"], c["Y"]) == SURF_WALL:
                    seen["inside"] += 1
                if s.g.race("US_EV") & EV["WALL"]:
                    seen["hit"] += 1
                    seen["speeds"].append(c["SPD"])
                lo = s.at("ES_O_FGT_FX_OAM", "race")
                if any(o["tile"] in spark_tiles for o in s.shown(lo, lo + 8)):
                    seen["sparks"] += 1
                return seen["hit"] < 60

            drive_at(s, wall, 1500, on_tick)
            assert seen["hit"] >= 1, f"track {track}: the car never reached the wall at {wall}"
            assert seen["inside"] == 0, f"track {track}: the car was inside a wall tile on {seen['inside']} tick(s)"
            assert seen["sparks"] >= 4, "contact threw no sparks"
            assert min(seen["speeds"]) < 256, "the barrier took no speed off the car"
            return
    raise AssertionError("no circuit has a barrier within reach of its grid")


def rescue_candidates(path, car, back):
    """The waypoints a rescue may use, nearest the car's progress first: for
    each, how far PAST it the car is along the line's own direction there
    (negative: the waypoint is still ahead of the car)."""
    n = len(path)
    out = []
    for k in range(back):
        i = (car["WP"] - k) % n
        x, y, h = path[i][:3]
        dx = ((car["X"] - x + 2048) % 4096) - 2048
        dy = ((car["Y"] - y + 2048) % 4096) - 2048
        a = h / 256.0 * 2 * math.pi
        out.append((i, dx * math.sin(a) - dy * math.cos(a)))
    return out


def assert_rescued_without_gain(path, before, after, back, what):
    """`after` is on a waypoint of the line that is not ahead of where the car
    was (`before`), and it is the nearest such one to the car's progress. (Two
    texels of slack: the kernel's unit vectors are 8.8.)"""
    cands = rescue_candidates(path, before, back)
    at = [(i, along) for i, along in cands if (after["X"], after["Y"]) == tuple(path[i][:2])]
    assert at, f"{what}: the car is at ({after['X']}, {after['Y']}), on none of its last {back} waypoints"
    i, along = at[0]
    k = [c[0] for c in cands].index(i)
    assert along > -2 or k == back - 1, \
        f"{what}: the rescue carried the car {-along:.1f} texels FORWARD along the line"
    assert all(a < 2 for _i, a in cands[:k]), \
        f"{what}: a nearer waypoint was behind the car and was not used: {cands[:k + 1]}"
    h = path[i][2]
    assert after["H"] == after["VD"] == h << 8 and after["SPD"] < 16, f"{what}: not at rest along the line"
    assert after["WP"] == before["WP"] and after["LAP"] == before["LAP"], \
        f"{what}: a rescue changed the car's progress"


def test_a_car_pinned_against_a_barrier_is_put_back_on_the_racing_line(art):
    """Barriers can make a pocket no steering gets out of: the inside of a
    right-angle corner pinned rivals for ever on NEON HARBOR before the
    rescue existed. Here the car is driven off the line into the nearest
    barrier and held on the throttle square against it (steered, each tick,
    at the barrier texel nearest the car: aimed at one fixed point of a flat
    barrier a car slides along it, which is not being pinned). Going nowhere for a second
    and a half, it is put back on the line — at the last waypoint it reached
    that is not ahead of it — at rest, facing along the circuit, and the
    Mode 7 map follows it there."""
    inc = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
    hold, back = inc["FGT_STUCK_TICKS"], inc["FGT_RESCUE_BACK"]
    event = 3
    track = CAT.EVENTS[event][1]
    T = D.Track(track)
    with Session() as s:
        D.on_grid(s, event=event, model=2)
        path = s.g.load_path(track)
        n = len(path)
        D.to_green(s)
        D.rivals_away(s)
        s.m.advance(150, pad1={"b": True})       # off the grid, onto the circuit
        c = s.g.cars()[0]
        wall = T.nearest(c["X"], c["Y"], SURF_WALL)
        assert wall, "no barrier near the first straight of NEON HARBOR"
        rescued, slow, pinned_by_wall = None, 0, False
        for f in range(900):
            c = s.g.cars()[0]
            near = T.nearest(c["X"], c["Y"], SURF_WALL, radius=48) or wall
            dx = ((near[0] - c["X"] + 2048) % 4096) - 2048
            dy = ((near[1] - c["Y"] + 2048) % 4096) - 2048
            pad = D.steer_to(c, c["X"] + 8 * dx, c["Y"] + 8 * dy)   # through it, not at it
            pad["b"] = True
            s.m.advance(1, pad1=pad)
            after = s.g.cars()[0]
            ev = s.g.race("US_EV")
            if ev & (1 << 9):
                rescued = (after, c)
                break
            # going nowhere: on the throttle, and on the texel it began the tick on
            going_nowhere = (after["X"], after["Y"]) == (c["X"], c["Y"]) and after["CTL"] & 1
            slow = slow + 1 if going_nowhere else 0
            pinned_by_wall = pinned_by_wall or (slow > 30 and bool(ev & EV["WALL"]))
            assert slow <= hold + 2, f"going nowhere for {slow} ticks and still not rescued"
        assert rescued, "fifteen seconds of driving at a barrier and no rescue"
        assert pinned_by_wall, "the rescue fired without a barrier holding the car"
        after, before = rescued
        assert_rescued_without_gain(path, before, after, back, "pinned")
        assert after["SPD"] == 0
        assert T.surface(after["X"], after["Y"]) in (SURF_ROAD, SURF_KERB, 5, 6)
        # the picture catches up with the jump, and the car drives away
        s.m.advance(40, pad1={"b": True})
        D.assert_floor_matches_world(s, track, "after the rescue")
        assert s.g.cars()[0]["SPD"] > 100


def test_select_puts_the_car_back_on_the_line_and_never_gains_ground(art):
    back = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["FGT_RESCUE_BACK"]
    with Session() as s:
        D.on_grid(s, event=0)
        path = s.g.load_path(CAT.EVENTS[0][1])
        D.to_green(s)
        D.rivals_away(s)
        # ---- on the grid: the line's first waypoints are AHEAD of the last
        # row, and a rescue there used to be a free ride forward ---------------
        s.m.advance(2)
        before = s.g.cars()[0]
        s.m.advance(1, pad1={"select": True})
        after = s.g.cars()[0]
        assert s.g.race("US_EV") & (1 << 9), "SELECT on the grid did nothing"
        assert_rescued_without_gain(path, before, after, back, "on the grid")
        # ---- at speed -----------------------------------------------------------
        s.m.advance(260, pad1={"b": True})
        before = s.g.cars()[0]
        assert before["SPD"] > 400
        s.m.advance(1, pad1={"select": True, "b": True})
        after = s.g.cars()[0]
        assert_rescued_without_gain(path, before, after, back, "at speed")
        # holding SELECT is one rescue, not one a frame
        s.m.advance(60, pad1={"select": True, "b": True})
        assert s.g.cars()[0]["SPD"] > 100, "the car is rescued again every frame SELECT is held"


def test_past_34_slivers_a_line_the_ppu_drops_the_lowest_numbered_sprite(art, tmp_path):
    """The hardware rule the OAM order is built on (fgt_fx's manifest puts the
    effects in FRONT of the cars so that they, and not a car, are what a
    crowded line loses), shown on the emulator and not taken from a document:
    eighteen 16-pixel sprites on one line are 36 slivers, and the one that
    goes missing is the lowest-numbered; seventeen are 34, and all show."""
    for count, missing in ((18, [0]), (17, [])):
        with Session() as s:
            s.g.boot_to_home()
            s.m.advance(30)
            shadow = s.at("ES_OAM_SHADOW")
            base = s.at("ES_V_FGT_SH_CHR", "menu")
            tile = 200
            for t in (tile, tile + 1, tile + 16, tile + 17):     # one solid tile, colour 1
                s.m.write_bytes(D.V, (base + t * 16) * 2, bytes([0xFF, 0] * 8 + [0, 0] * 8))
            obj_pal0 = s.at("ES_C_FGT_SH_PAL", "menu")           # the turntable's: OBJ palette 0
            s.m.write_bytes(D.C, (obj_pal0 + 1) * 2, struct.pack("<H", 0x7FFF))
            first = 8                             # (the turntable owns 0..7 and parks them)
            for k in range(count):
                s.m.write_bytes(W, shadow + (first + k) * 4, bytes([4 + k * 14, 100, tile, 0x30]))
            hi = bytearray(s.m.read_bytes(W, shadow + 512, 32))
            for k in range(count):
                i = first + k
                hi[i // 4] &= ~(3 << ((i % 4) * 2)) & 255            # small, x bit 8 clear
            s.m.write_bytes(W, shadow + 512, bytes(hi))
            s.m.advance(3)
            img = s.screenshot(tmp_path / f"timeover_{count}.png")
            gone = [k for k in range(count)
                    if img.getpixel((4 + k * 14 + 4, 105)) != (255, 255, 255)]
            assert gone == missing, f"{count} sprites on a line: sprites {gone} are missing"


def test_grass_holds_the_car_to_its_cap_and_throws_dust(art):
    robj, fx = art["robj"], art["fx"]
    dust_tiles = {robj["FGT_ROBJ_FX"] + fx[f"FGT_FX_DUST_{i}"] for i in range(4)}
    cap = int(round(CAT.GRASS_CAP * 256))
    T = D.Track(CAT.EVENTS[0][1])
    with Session() as s:
        D.on_grid(s, event=0, model=5)           # a fast car: the cap must bite
        D.to_green(s)
        D.rivals_away(s)
        s.m.advance(200, pad1={"b": True})       # well past the cap, on the road
        c = s.g.cars()[0]
        assert c["SPD"] > cap * 1.5 and T.surface(c["X"], c["Y"]) == SURF_ROAD
        grass = T.nearest(c["X"], c["Y"], SURF_GRASS, radius=300)
        assert grass is not None
        on_grass, dust = [], 0

        def on_tick(c):
            nonlocal dust
            if T.surface(c["X"], c["Y"]) == SURF_GRASS and c["SURF"] == SURF_GRASS:
                on_grass.append(c["SPD"])
                lo = s.at("ES_O_FGT_FX_OAM", "race")
                if any(o["tile"] in dust_tiles for o in s.shown(lo, lo + 8)):
                    dust += 1
            return len(on_grass) < 400

        # head for the grass, then just keep the throttle open across it
        drive_at(s, grass, 120, lambda c: T.surface(c["X"], c["Y"]) != SURF_GRASS)
        for _ in range(900):
            s.m.advance(1, pad1={"b": True})
            if on_tick(s.g.cars()[0]) is False:
                break
        assert len(on_grass) > 150, f"only {len(on_grass)} ticks were spent on grass"
        settled = on_grass[120:]
        assert max(settled) <= cap + 12, \
            f"on grass the car held {max(settled)} (the cap is {cap})"
        assert dust > 60, f"dust was on screen for only {dust} grass ticks"


def test_a_manual_box_labouring_on_open_grass_is_not_taken_for_a_stuck_car():
    """Audit-5 A5-2: a PICO in third gear from rest on open grass crawls (a
    labouring engine pulls a quarter, the grass halves that again) under the
    rescue's "a quarter texel a tick" — and was put back on the line in a
    second and a half with no barrier near it. The driver's choice of gear is
    not a pocket in a wall: with no wall within 120 texels and four seconds
    of throttle, there is no rescue, and the car gets going. (RED MESA: the
    one circuit with grass that far from a wall near its grid.)"""
    event = 4
    T = D.Track(CAT.EVENTS[event][1])
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=0, model=0, prog=11)
        s.g.set_options(manual=True)
        s.g.enter_event(event)
        D.to_green(s)
        D.rivals_away(s)
        c = s.g.cars()[0]
        spot = None                              # the nearest open grass to the grid
        ring = sorted(((dx, dy) for dx in range(-1200, 1201, 32) for dy in range(-1200, 1201, 32)),
                      key=lambda d: d[0] * d[0] + d[1] * d[1])
        for dx, dy in ring:
            x, y = (c["X"] + dx) & 4095, (c["Y"] + dy) & 4095
            if T.surface(x, y) == SURF_GRASS and T.nearest(x, y, SURF_WALL, radius=120) is None:
                spot = (x, y)
                break
        assert spot, "no open grass within 1200 texels of RED MESA's grid"
        put_car(s, *spot, heading=c["H"])
        for _ in range(2):
            s.m.advance(2, pad1={"r": True})
            s.m.advance(2)
        assert s.g.race("US_GEAR") == 3
        laboured, rescued = 0, 0
        for _ in range(240):
            s.m.advance(1, pad1={"b": True})
            laboured += bool(s.u16("US_MPULL", "race") & 0x7FFF)
            rescued += bool(s.g.race("US_EV") & (1 << 9))
        moved = math.hypot(((s.g.cars()[0]["X"] - spot[0] + 2048) % 4096) - 2048,
                           ((s.g.cars()[0]["Y"] - spot[1] + 2048) % 4096) - 2048)
        assert laboured > 100, "the box was not labouring: the test did not test the case"
        assert not rescued, "a car labouring on open grass was rescued"
        assert moved > 20, f"in four seconds it moved {moved:.0f} texels"
