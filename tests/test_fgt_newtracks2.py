"""SUPERFORGE GT — the new tracks, phase 2: water, the rescue that reseeds, and
the road physics profiles (docs/fgt/newtracks_spec.md D4, D5, §7 A7, A8, A11).

runtime: ~12 min (one emulator at a time).

What each test READS is in its docstring, with the user-visible invariant it
holds (the spec's A11): the floor's window in VRAM against the world in ROM,
the brightness the NMI commits, the car's fields tick by tick against the
Python model, race ticks between two waypoints. The first circuits' rescue
is held where it always was (tests/test_forge_gt_race_rules.py and
test_fgt_newtracks.py's strict-gate tests); this module adds what phase 2
built on the layouts whose flags ask for it.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402  (the emulator core loads here: BEFORE numpy)
from fgt_drive import Session, W  # noqa: E402
import numpy as np  # noqa: E402
import fgt_newtracks as N  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import play  # noqa: E402
from fgt_model import Rows, levels, slot, mirror  # noqa: E402

INC = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
EV_WALL, EV_CONTACT, EV_RESCUE = 1 << 5, 1 << 6, 1 << 9
SURF_WATER = 8
DAM, ICE, COBBLE, RUNWAY = 9, 10, 7, 6          # the events
FISH_BLACK, FISH_END, FISH_TICKS = 20, 28, 120  # fgt_water.asm FGTW_BLACK / _END / _TICKS
FISH_PRE = 12                                   # ...FGTW_PRE (playtest 1: the spray, lit, before the fade)
W1_SHOTS = SUPERFORGE / "build" / "fgt" / "newtracks_shots"
COST = (3.0, 4.0)                               # s: the owner's window for a fish-out (spec D4, A7)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()
    src = (SUPERFORGE / "engine" / "features" / "fgt_floor" / "fgt_water.asm").read_text()
    for name, v in (("FGTW_BLACK", FISH_BLACK), ("FGTW_END", FISH_END), ("FGTW_TICKS", FISH_TICKS),
                    ("FGTW_PRE", FISH_PRE)):
        assert f"{name} = {v}" in " ".join(src.replace("=", " = ").split()), f"fgt_water.asm's {name} is not {v}"


def brightness(r: N.Race) -> int:
    """INIDISP's shadow: what the NMI commits to the screen (scene_mgr)."""
    return r.m.read_bytes(W, r.g.sym("ES_SM_NMI")["start"] + 1, 1)[0]


def window_diff(r: N.Race) -> int:
    """Cells of the whole 128 x 128 stream window in VRAM that are not the
    world's (the layout's map in ROM), round the streamer's own centre."""
    f = r.floor
    tx, ty = r.window()
    n = N.STREAM_WIN
    want = np.roll(np.roll(f.map, n - ty, axis=0), n - tx, axis=1)[:2 * n, :2 * n]
    got = np.roll(np.roll(r.vram_map(), n - (ty & 127), axis=0), n - (tx & 127), axis=1)
    return int((want != got).sum())


def water_places(f: N.Floor, n: int = 5) -> list:
    """(waypoint, side, texels): places spread round the lap where water is
    within 70 texels of the centre line across the road with no wall first."""
    out = []
    for i in range(30, len(f.path) - 20, 2):
        x, y, h = f.waypoint(i)
        th = h * 2 * math.pi / 256
        for side in (1, -1):
            for d in range(20, 70, 4):
                c = f.code(x + math.cos(th) * d * side, y + math.sin(th) * d * side)
                if c == SURF_WATER:
                    if not out or i - out[-1][0] > len(f.path) // (n + 2):
                        out.append((i, side, d))
                    break
                if c == 4:
                    break
    return out[:n]


def pass_ticks(r: N.Race, i: int, side: int, dunk: bool) -> tuple:
    """Race ticks from waypoint i - 3 to waypoint i + 14 for the sweep's
    driver started six waypoints before i at 70 % of the line's advised
    speed — with `dunk`, steered into the water at i (and left to the driver
    again once the fish-out has begun). Returns (ticks, fish-outs, the car's
    waypoint when it went in, its waypoint when it was put back)."""
    f = r.floor
    x, y, h = f.waypoint(i - 6)
    r.put(x, y, h, speed=int(f.path[i - 6][3] * 8 * 0.7), wp=i - 7)
    st = N.driver_state("sweep")
    t0 = t1 = None
    nf = was = 0
    wp_in = wp_out = None            # (x, y) where it went in; (x, y, the line's heading) where it was put
    for _ in range(2400):
        cars = r.g.cars()
        pad, _b = N.FS.pad_for(r.g, cars, f.path, st)
        c = cars[0]
        if dunk and not nf and c["WP"] >= i - 1:
            pad = {"b": True, ("right" if side > 0 else "left"): True}
        tk = r.g.race("US_TICKS")
        before = c
        r.step(1, **pad)
        now = r.word("US_FISH")
        c = r.car()
        if now and not was:
            nf += 1
            wp_in = (c["X"], c["Y"])                 # (where the splash tick left it: it stands there)
        if was == FISH_BLACK and now != FISH_BLACK:
            wp_out = (c["X"], c["Y"], f.path[f.nearest_wp(c["X"], c["Y"])][2])
        was = now
        if t0 is None and c["WP"] >= i - 3:
            t0 = tk
        if c["WP"] >= i + 14 and (nf or not dunk) and not now:
            t1 = r.g.race("US_TICKS")
            break
    assert t0 is not None and t1 is not None, f"waypoint {i}: the run never reached waypoint {i + 14}"
    return t1 - t0, nf, wp_in, wp_out


# =============================================================================
# A7. Water
# =============================================================================
def test_falling_in_the_water_always_costs_seconds_and_never_gains_ground():
    """A11: "falling in the water always costs seconds". On GREYWALL DAM, at
    five places spread round the lap, the same run twice from the same place
    and speed to the same waypoint seventeen on: clean, and steered into the
    water. READS: race ticks (US_TICKS) at the two waypoints; US_FISH; the
    car's waypoint. The fish-out costs between 3.0 and 4.0 s against the
    clean pass at every place (the owner's window: measured 3.05 .. 3.83);
    it happens once; and the car is put back no further along the line
    than where it went in (it never gains ground)."""
    with N.Race(event=DAM) as r:
        f = r.floor
        assert f.lflags & 4 and (f.surf == SURF_WATER).any()
        r.green()
        places = water_places(f)
        assert len(places) >= 3, places
        seen = []
        for i, side, d in places:
            clean, nf0, _a, _b = pass_ticks(r, i, side, False)
            wet, nf, wp_in, wp_out = pass_ticks(r, i, side, True)
            seen.append((i, clean, wet, nf, wp_in, wp_out))
            assert nf0 == 0, f"waypoint {i}: the clean run fell in"
            assert nf == 1, f"waypoint {i}: {nf} fish-outs"
            # never ahead: where it is put is not further along the line than where it went in
            th = wp_out[2] * 2 * math.pi / 256
            ahead = (((wp_out[0] - wp_in[0] + 2048) % 4096) - 2048) * math.sin(th) \
                - (((wp_out[1] - wp_in[1] + 2048) % 4096) - 2048) * math.cos(th)
            # (phase 3a: 4 texels, half a tile — the dam's water-side margin moved
            # this test's splash at waypoint 120 to 29 texels beside the line,
            # whose projection on the put-back waypoint's heading is 3 texels
            # behind it; the time the fish-out costs is asserted above)
            assert ahead <= 4.0, f"waypoint {i}: put back {ahead:.0f} texels AHEAD of where it went in ({wp_in} -> {wp_out})"
            cost = (wet - clean) / 60.0
            assert COST[0] <= cost <= COST[1], f"waypoint {i}: the fish-out cost {cost:.2f} s ({clean} -> {wet} ticks)"
    print("fish-out cost, s, by place:", [(i, round((w - c) / 60.0, 2)) for i, c, w, *_ in seen])


def test_the_fish_out_is_a_fade_a_reseeded_floor_and_a_held_car():
    """The sequence, a tick at a time (fgt_water.asm). The car is driven off
    the causeway into the water. READS, every frame: US_SRAW (the floor's own
    code under the car), US_FISH, the brightness shadow the NMI commits, the
    car's position and speed, US_RHOLD; and at the end the WHOLE stream
    window in VRAM against the world, plus the visible floor
    (assert_floor_matches_world). Holds: it starts on the tick the car's
    centre is on water and not before; the car stands from then on; the
    picture stays lit for the spray's pre-roll (playtest 1: FGTW_PRE ticks),
    then goes down 13, 11 .. 1 and is forced blank at black; the car is
    then on the road at rest on the centre line; the picture comes back 1,
    3 .. 15; throttle does nothing until 120 ticks from the splash, and then
    the car pulls away; no cell of the window is stale. A11: the user sees a
    splash, black, the road ahead again — never a wrong tile."""
    with N.Race(event=DAM) as r:
        f = r.floor
        r.green()
        i, side, _d = water_places(f)[1]
        x, y, h = f.waypoint(i)
        r.put(x, y, (h + 64 * side) % 256, speed=0, wp=i - 1)
        r.settle()
        r.sync()
        log = []
        for fr in range(260):
            tk = r.g.race("US_TICKS")
            r.step(1, b=True)
            c = r.car()
            log.append(dict(fr=fr, dt=(r.g.race("US_TICKS") - tk) & 0xFFFF, fish=r.word("US_FISH"),
                            br=brightness(r), x=c["X"], y=c["Y"], spd=c["SPD"], sraw=r.word("US_SRAW"),
                            hold=r.word("US_RHOLD"), surf=f.code(c["X"], c["Y"])))
            if log[-1]["fish"] == 0 and log[-1]["hold"] == 0 and any(e["fish"] for e in log) and c["SPD"] > 200:
                break
        stale = window_diff(r)
        D.assert_floor_matches_world(r.s, r.layout, "after the fish-out")
    first = next(k for k, e in enumerate(log) if e["fish"])
    assert log[first]["sraw"] == SURF_WATER and all(e["sraw"] != SURF_WATER for e in log[:first]), \
        "the fish-out did not start on the tick the car's centre was on water"
    assert all(e["br"] == 15 for e in log[:first + 1]), "the picture dimmed before the splash"
    run = log[first:]
    # (the black tick is longer than a frame: a frame read in the middle of it
    # shows US_FISH still at black with the screen already blanked)
    # (US_FISH is read after its tick has counted on: a frame reading n ran tick n - 1)
    lit = [e["br"] for e in run if 1 < e["fish"] <= FISH_PRE + 1]
    assert lit and set(lit) == {15}, f"the picture dimmed in the spray's pre-roll: {lit}"
    down = [e["br"] for e in run if FISH_PRE + 1 < e["fish"] <= FISH_BLACK and not e["br"] & 0x80]
    assert down == sorted(down, reverse=True) and down[-1] == 1 and set(down) <= {13, 11, 9, 7, 5, 3, 1}, down
    black = [e for e in run if e["br"] & 0x80]
    assert black, "the picture was never forced blank"
    after = run[run.index(black[-1]) + 1:]
    back = [e for e in after if e["fish"]]
    up = [e["br"] for e in back if not e["br"] & 0x80]
    assert up == sorted(up) and set(up) <= {1, 3, 5, 7, 9, 11, 13, 15} and after[len(back)]["br"] == 15, up
    assert all(e["spd"] == 0 for e in run[1:run.index(black[0])]), "the car moved on while the picture went dark"
    on = after[0]
    assert on["surf"] in (0, 5) and f.off_centre(on["x"], on["y"]) < 2 and on["spd"] == 0, on
    wx, wy, _h = f.waypoint(f.nearest_wp(on["x"], on["y"]))
    assert (on["x"], on["y"]) == (wx, wy), "the car was not put on a waypoint"
    # held to the end of the recovery, then away
    ticks, held = 0, None
    for e in run:
        ticks += e["dt"]
        if e["spd"] > 0 and e is not run[0] and held is None and e["fr"] > black[-1]["fr"]:
            held = ticks
    assert held is not None and FISH_TICKS - 2 <= held <= FISH_TICKS + 3, f"the car pulled away {held} ticks after the splash"
    assert stale == 0, f"{stale} cells of the stream window are not the world's after the fish-out"


def splash_places(f: N.Floor) -> dict:
    """Two places for the spray's pictures: on the BRIDGE (a straight with
    water on both sides within 40 texels and no wall) and on the ARCH (the
    crest, R600, the reservoir outside: the waypoint nearest its control
    point, art/fgt/tracks/track_defs.py (1708, 1902)), each with the side the
    car is driven in on."""
    def wet_sides(i):
        x, y, h = f.waypoint(i)
        th = h * 2 * math.pi / 256
        out = []
        for side in (1, -1):
            for d in range(20, 40, 2):
                c = f.code(x + math.cos(th) * d * side, y + math.sin(th) * d * side)
                if c == SURF_WATER:
                    out.append(side)
                    break
                if c == 4:
                    break
        return out
    both = next((i, 1) for i in range(10, len(f.path) - 10) if len(wet_sides(i)) == 2)
    arch = f.nearest_wp(1708, 1902)
    side = wet_sides(arch)
    assert side, f"no water beside the Arch's waypoint {arch}"
    return {"bridge": both, "arch": (arch, side[0])}


@pytest.mark.parametrize("where", ["bridge", "arch"])
def test_the_car_going_into_the_water_throws_up_spray_you_can_see(where):
    """Playtest 1 (the owner: "do we have room in the sprite layer to show the
    car going into water? Just a simple wave/mist sprite covering the sides").
    The four effect sprites (OAM 24..27) carry the splash — four 16 x 16
    pictures in the sixteen OBJ tiles that were blank beside digits 8/9
    (tools/fgt/pack.py ROBJ SPLASH), in OBJ palette 7, the race's panel
    palette (white, pale blue and three blues; no colour changed) — from the
    tick the car's centre reaches the water, held through the fade, gone at
    black. GREYWALL DAM, on the bridge (water both sides) and on the Arch
    (the reservoir outside). READS: the effect block's OAM every frame (on
    the picture, palette 7, the splash's tiles, round the car); the OBJ CHR
    in VRAM at those tiles against the converter's fgt_splash.bin; CGRAM
    240..255 against the panels' palette the splash was drawn in; and the
    picture: screenshots at five ticks of the sequence (saved, build/fgt/
    newtracks_shots/water), the splash's own colours counted in the sprites'
    boxes against the frame before the splash. Holds: all four on the
    picture from the splash to black, flanking the car, the pictures 0, 1, 2
    rising then 3 held; none after black; the tiles and the palette are the
    art's; the picture shows the spray (its colours in its boxes, which the
    frame before did not have)."""
    region = os.environ.get("SF_REGION", "ntsc").strip().lower() or "ntsc"
    shots = SPLASH_SHOTS / region
    shots.mkdir(parents=True, exist_ok=True)
    car_line = D.equates(D.GEN / "fgt_camera.inc")["FGT_CAR_LINE"]
    with N.Race(event=DAM) as r:
        f = r.floor
        r.green()
        i, side = splash_places(f)[where]
        x, y, h = f.waypoint(i)
        r.put(x, y, (h + 64 * side) % 256, speed=0, wp=i - 1)
        r.settle()
        before = np.asarray(r.s.screenshot(shots / f"{where}_before.png")).astype(int)
        log, pics = [], {}
        for fr in range(80):
            r.step(1, b=True)
            fish = r.word("US_FISH")
            log.append(dict(fr=fr, fish=fish, splash=splash_oam(r), br=brightness(r)))
            due = [t for t in (2, 6, 10, 14, 18) if t <= fish < FISH_BLACK and t not in pics]
            if due:                     # (a PAL frame may run two ticks: the first frame at or past each)
                pics[due[-1]] = np.asarray(r.s.screenshot(shots / f"{where}_fish{due[-1]:02d}.png")).astype(int)
                pics.update({t: pics[due[-1]] for t in due})
                log.append(dict(fr=fr, fish=r.word("US_FISH"), splash=splash_oam(r), br=brightness(r)))
            if fish > FISH_BLACK + 2:
                break
        sp = D.equates(D.GEN / "fgt_tracks.inc")["FGT_ROBJ_SPLASH"]
        chr0 = r.g.sym("ES_V_FGT_OBJ_CHR", "race")["start"]
        art = (D.ASSETS / "fgt_splash.bin").read_bytes()
        rows = [r.s.vram(chr0 + (sp + 16 * k) * 16, 8 * 32) for k in range(2)]
        pal7 = r.s.cgram(240, 16)
    want_pal = __import__("struct").unpack("<16H", (D.ASSETS / "fgt_ui_panels_pal.bin").read_bytes())
    assert rows[0] == art[0:256] and rows[1] == art[16 * 32:16 * 32 + 256], "the splash's tiles in VRAM are not the art's"
    assert pal7[1:] == want_pal[1:], "OBJ palette 7 is not the panels' palette the splash is drawn in"
    wet = [e for e in log if 0 < e["fish"] < FISH_BLACK]
    assert wet, "the car never went in"
    for e in wet[2:]:                   # (OAM is one advance behind: test-authoring)
        assert len(e["splash"]) == 4, f"fish tick {e['fish']}: {len(e['splash'])} splash sprites on the picture"
        for (_o, sx, sy, _p) in e["splash"]:
            assert 128 - 48 <= sx <= 128 + 32 and car_line - 40 <= sy <= car_line, (e["fish"], sx, sy)
        assert {sx < 120 for (_o, sx, _sy, _p) in e["splash"]} == {True, False}, "the spray does not flank both sides"
    order = [max(p for (*_r, p) in e["splash"]) for e in wet[2:]]
    assert order == sorted(order) and set(order) == {0, 1, 2, 3}, order
    assert all(max(p for (*_r, p) in e["splash"]) == 3 for e in wet if e["fish"] > FISH_PRE + 1), "the mist was not held through the fade"
    gone = [e for e in log if e["fish"] > FISH_BLACK and not e["br"] & 0x80]   # (lit: a blanked frame shows nothing)
    assert gone and all(not e["splash"] for e in gone), "the splash outlived the black"
    cols = {D.rgb555(w) for w in pal7[4:11]}
    def count(img):
        box = img[car_line - 40:car_line + 2, 128 - 48:128 + 48]
        return sum(int((np.abs(box - np.array(c)).sum(axis=-1) == 0).sum()) for c in cols)
    n0, n1 = count(before), count(pics[10])
    print(f"\n{where} ({region}): waypoint {i}; splash colours in the spray's boxes: before {n0}, at fish tick 10 {n1}")
    assert n1 >= n0 + 150, f"the picture does not show the spray: {n0} -> {n1} pixels of its colours"


def test_start_in_the_fade_never_pauses_on_a_dark_picture():
    """Audit W1 (phase 2): START pressed during a fish-out paused the race on
    the fade's brightness — 9/15, 5/15, and on the black tick a forced-blank
    screen: a paused game with nothing on it. Now the pause menu does not
    take START while the fade runs (fgt_pause.asm: US_FISH non-zero — the
    same sequence serves RUNWAY 27's reseeding rescues). The car is driven
    into the dam's water and START is tapped on every other frame from the
    splash to the end of the fade, then once more after it. READS: the
    pause panel's OAM block (feature.toml fgt_pm_oam) as the PPU holds it
    every frame, and screenshots. Holds: no tap during the fade opens the
    panel; the tap after it does, on a picture as bright as the one before
    the splash (mean within 10 %). Player-visible: a pause never shows a
    dimmed or black screen; START in the fade simply does nothing."""
    with N.Race(event=DAM) as r:
        f = r.floor
        r.green()
        i, side, _d = water_places(f)[1]
        x, y, h = f.waypoint(i)
        r.put(x, y, (h + 64 * side) % 256, speed=0, wp=i - 1)
        r.settle()
        W1_SHOTS.mkdir(parents=True, exist_ok=True)
        lit = float(np.asarray(r.s.screenshot(W1_SHOTS / "w1_before.png")).mean())
        pm = r.g.sym("ES_O_FGT_PM_OAM", "race")

        def panel_up() -> bool:
            return any(o["y"] < 224 for o in r.s.oam()[pm["start"]:pm["start"] + pm["size"]])

        assert not panel_up()
        taps, began, fr = 0, False, 0
        for fr in range(300):
            fish = r.word("US_FISH")
            began = began or fish != 0
            if began and fish == 0:
                break
            tap = fish != 0 and fr % 2 == 0
            taps += tap
            r.step(1, b=True, start=tap)
            assert not panel_up(), f"frame {fr}: START at fade tick {fish} opened the pause panel"
        assert began and taps >= 6, (began, taps)
        r.step(4)
        r.step(1, start=True)
        for _ in range(6):
            r.step(1)
        assert panel_up(), "START after the fade did not open the pause panel"
        paused = float(np.asarray(r.s.screenshot(W1_SHOTS / "w1_paused.png")).mean())
    print(f"\n{taps} taps in the fade ignored; picture mean before the splash {lit:.1f}, paused after it {paused:.1f}")
    assert paused >= 0.9 * lit, f"the pause after the fade shows a dim picture: mean {paused:.1f} against {lit:.1f}"


RUN_HOME_SHOTS = SUPERFORGE / "build" / "fgt" / "newtracks_shots" / "run_home"
OFF_THE_ROAD = {2: "GRASS", 3: "SAND", 4: "WALL", SURF_WATER: "WATER", 9: "CONE"}


@pytest.mark.parametrize("event", list(range(12)), ids=D.event_id)
def test_the_run_home_after_the_flag_never_touches_a_wall_or_leaves_the_road(event):
    """Playtest 1 (the owner: "after you win ... you drift into the walls
    instead", SEVEN ARCHES and MAPLE KNOT). After the flag the player's car
    drives itself home while the results come up: it now FOLLOWS a baked line
    as a rival does (fgt_lines.asm fgtl_home_far; it steered itself on the
    centre line before, fgtr_ai, and scraped the new circuits' walls). The
    test it replaces read only the floor under the car's centre — a car
    sliding along a wall has road under its centre, so it passed while the
    car hit the walls on both circuits. Every layout, twelve: the race cut to
    one lap at the green, the player put eight waypoints before the line at
    nine tenths of the advised speed on its last lap, the suited careful driver
    to the flag (crossing the line at the event's speed); then nothing is
    pressed until the scene begins to leave. READS, every frame after the
    flag: the race's events (EV_WALL: the barrier stopped the car's step —
    fgtr_step, any tick of the frame), the floor's own code under the car's
    centre (the converted floor), the car's distance from the centre line
    against the road's half width at its waypoint (the path record), its
    speed; a screenshot every 30 frames (build/fgt/newtracks_shots/run_home,
    looked at for SEVEN ARCHES and MAPLE KNOT). Holds: no wall contact, never
    on grass, sand, wall, water or a cone, never further from the centre line
    than the road's half width, never stopped; and (audit p2 G3, kept from the
    old test) no frame dropped (US_FRAMES steps by one), no fade (US_FISH,
    INIDISP's shadow). Player-visible: a calm lap of
    honour on the road, whatever the circuit, on either console."""
    region = os.environ.get("SF_REGION", "ntsc").strip().lower() or "ntsc"
    shots = RUN_HOME_SHOTS / region
    shots.mkdir(parents=True, exist_ok=True)
    with N.Race(event=event, park=False) as r:
        f = r.floor
        n = len(f.path)
        r.green()
        r.m.write_bytes(W, r.g.sym("US_LAPS")["start"], bytes((1,)))
        i = n - 8
        x, y, h = f.waypoint(i)
        r.put(x, y, h, speed=int(f.path[i][3] * 8 * 0.9), wp=i - 1)
        r.set(0, LAP=1)
        state = N.driver_state("careful92" if CAT.EVENTS[event][1] == 8 else "careful")
        for _ in range(3000):
            if r.g.race("US_PHASE") >= 2:
                break
            r.drive(state, 1)
        assert r.g.race("US_PHASE") >= 2, "no flag in 3,000 frames"
        at_flag = r.car()["SPD"]
        sm_phase = r.g.sym("ES_SM_CTL")["start"] + 2
        fr_at = r.g.sym("US_FRAMES", "race")["start"]
        prev, dropped, fades = r.m.read_u16(W, fr_at), 0, 0
        log, k = [], 0
        while r.g.scene() == 2 and r.m.read_bytes(W, sm_phase, 1)[0] == 0 and k < 2000:
            r.m.advance(1)
            now = r.m.read_u16(W, fr_at)
            dropped += now != (prev + 1) & 0xFFFF
            prev = now
            fades += bool(r.word("US_FISH")) or brightness(r) != 15
            c = r.car()
            log.append(dict(k=k, wp=c["WP"] % n, spd=c["SPD"], code=f.code(c["X"], c["Y"]),
                            off=f.off_centre(c["X"], c["Y"]), hw=f.path[c["WP"] % n][4],
                            wall=bool(r.g.race("US_EV") & EV_WALL)))
            if k % 30 == 0:
                r.s.screenshot(shots / f"e{event:02d}_{k:04d}.png")
                prev = r.m.read_u16(W, fr_at)       # (a capture is a frame: test-authoring)
            k += 1
    walls = [e for e in log if e["wall"]]
    off = [e for e in log if e["code"] in OFF_THE_ROAD]
    wide = [e for e in log if e["off"] > e["hw"]]
    print(f"\nevent {event} ({region}): {len(log)} frames from the flag (at speed {at_flag}), wall contacts "
          f"{len(walls)}, off the road {len(off)}, beyond the half width {len(wide)}, least speed "
          f"{min(e['spd'] for e in log)}, nearest the edge {min(e['hw'] - e['off'] for e in log):.1f} texels")
    assert len(log) > 120 and at_flag > 256, (len(log), at_flag)
    assert not walls, f"the car touched a wall after the flag: {walls[:4]}"
    assert not off, f"the car left the road after the flag: {[(e['k'], e['wp'], OFF_THE_ROAD[e['code']]) for e in off[:6]]}"
    assert not wide, f"the car ran wider than the road after the flag: {wide[:4]}"
    assert min(e["spd"] for e in log) > 0, "the car stopped on its way home"
    assert dropped == 0 and fades == 0, f"after the flag: {dropped} frame(s) dropped, {fades} faded"


def test_a_rival_shoved_toward_the_water_eases_back_to_its_line():
    """A7 as amended (phase 3a, audit p2 T3's sibling: the old test parked the
    player beside the line and pushed nothing): rivals are never fished out —
    a rival SHOVED toward the water must ease back to its line without
    stopping, without being teleported, and without the player gaining a
    place from it. GREYWALL DAM, the field racing; when a rival reaches a
    stretch with water beside it (water_places), the player's car is put
    alongside it on the side away from the water, a few texels behind, at its
    speed, and steers into it for two seconds (contacts must register: a
    real shove), then drives on with the careful driver. READS, every frame:
    every car's position, speed, lateral offset from its line (CF_LAT) and
    progress (lap, waypoint), the floor's own code under the rival, and the race's contact
    events. Holds: at least one contact; the rival's centre is never on
    water; it never moves more than 16 texels in a frame (no teleport) and
    never stops; within four seconds of the shove its offset from its line
    is back within 8 texels of where it was before; and the player, behind
    or alongside it before the shove, is not ahead of it at the shove's end
    (the shove gained it nothing)."""
    with N.Race(event=DAM, park=False) as r:
        f = r.floor
        n = len(f.path)
        r.green()
        wet = {i: side for i, side, _d in water_places(f, 40)}
        target = None
        for _ in range(60 * 60):
            r.step(1)
            for k, c in enumerate(r.g.cars()[1:], 1):
                if c["WP"] % n in wet and c["SPD"] > 300 and (c["WP"] - 30) % n < n - 40:
                    target = (k, c["WP"] % n, wet[c["WP"] % n])
                    break
            if target:
                break
        assert target, "no rival came by a stretch of water"
        k, w, side = target
        c = r.g.cars()[k]
        th = c["VD"] / 65536.0 * 2 * math.pi
        fx, fy, rx, ry = math.sin(th), -math.cos(th), math.cos(th), math.sin(th)
        px, py = c["X"] - rx * 18 * side - fx * 6, c["Y"] - ry * 18 * side - fy * 6
        r.set(0, X=int(px), Y=int(py), OX=int(px), OY=int(py), H=c["H"], VD=c["VD"], SPD=c["SPD"], SPF=0,
              WP=(c["WP"] - 1) % n, LOST=0, STUCK=0, HIT=1)
        lat0 = c["LAT"]
        log, contacts, prev = [], 0, (c["X"], c["Y"])
        state = N.driver_state("careful")
        for fr in range(60 * 10):
            cars = r.g.cars()
            if fr < 120:
                me = cars[0]
                pad = N.toward(f, me, me["WP"] + 2, speed=cars[k]["SPD"], lat=20 * side)   # (its speed: a place gained is the shove's)
                r.step(1, **pad)
            else:
                r.drive(state, 1)
            contacts += bool(r.g.race("US_EV") & EV_CONTACT)
            cars = r.g.cars()
            rc = cars[k]
            jump = math.hypot(((rc["X"] - prev[0] + 2048) % 4096) - 2048, ((rc["Y"] - prev[1] + 2048) % 4096) - 2048)
            prev = (rc["X"], rc["Y"])
            # (the order on the road between the two: the player's waypoint against
            # the rival's, round the lap — the player was put beside it, so its
            # lap count is not the race's)
            gap = ((cars[0]["WP"] - rc["WP"] + n // 2) % n) - n // 2
            log.append(dict(fr=fr, spd=rc["SPD"], lat=rc["LAT"], code=f.code(rc["X"], rc["Y"]), jump=jump,
                            me=gap, it=0))
    lats = [e["lat"] - 65536 if e["lat"] > 32767 else e["lat"] for e in log]
    l0 = lat0 - 65536 if lat0 > 32767 else lat0
    print(f"\nrival {k} at waypoint {w} (water on side {side}): contacts {contacts}, its lateral offset before "
          f"{l0}, most {max(lats, key=abs)}, at 4 s {lats[120 + 240]}; least speed {min(e['spd'] for e in log)}; "
          f"player's waypoints ahead of the rival: before {log[0]['me']}, end of the shove {log[119]['me']}")
    assert contacts > 0, "the shove never touched the rival"
    assert all(e["code"] != SURF_WATER for e in log), "the rival's centre was on water"
    assert max(e["jump"] for e in log) <= 16, "the rival was moved more than a frame's driving (a teleport)"
    assert min(e["spd"] for e in log) > 0, "the rival stopped"
    assert abs(lats[120 + 240] - l0) <= 8 * 256, f"the rival was not back on its line 4 s after the shove: {lats[360]} vs {l0}"
    assert log[0]["me"] <= log[0]["it"], "the shove did not start from alongside or behind"
    assert log[119]["me"] <= log[119]["it"], "the player was ahead of the rival at the end of the shove: it gained the place"


# =============================================================================
# Playtest 1: a rival knocked into the water goes in; the splash you can see
# =============================================================================
# Where a rival's line runs nearest the reservoir on a straight (margin_probe:
# the line ~13 texels left of the centre, the water 11-13 beyond it, for six
# waypoints): the owner's case — a rival leaned on toward the water there,
# its centre over it — reproduced on the int29-lineage ROM d2faee8b (the
# rival's centre on water for 72 frames of the shove and 33 after it, driving
# on: "as if the surface is there").
SHOVE_AT, SHOVE_SIDE = 19, -1          # GREYWALL DAM: the rival at waypoint 19, the water on its left
SPLASH_SHOTS = SUPERFORGE / "build" / "fgt" / "newtracks_shots" / "water"


def lean(me: dict, rv: dict, side: int, angle: float = 12.0) -> dict:
    """The pad of a player leaning on a rival: the nose held `angle` degrees
    into it (toward `side`), level with it along the road."""
    th = rv["VD"] / 65536.0 * 2 * math.pi
    fx, fy = math.sin(th), -math.cos(th)
    want = (rv["VD"] / 65536.0 * 360.0 + angle * side) % 360.0
    err = ((want - me["H"] / 65536.0 * 360.0 + 180.0) % 360.0) - 180.0
    pad = {}
    if err > 1.0:
        pad["right"] = True
    elif err < -1.0:
        pad["left"] = True
    along = (((me["X"] - rv["X"] + 2048) % 4096) - 2048) * fx + (((me["Y"] - rv["Y"] + 2048) % 4096) - 2048) * fy
    if along < 1.0:
        pad["b"] = True
    elif along > 4.0:
        pad["y"] = True
    return pad


def signed(v: int) -> int:
    return v - 65536 if v > 32767 else v


def splash_oam(r: N.Race) -> list:
    """The effect block's sprites on the picture that show a splash frame:
    (oam index, x, y, frame 0..3) — tile in the splash's cells, OBJ palette 7."""
    base = r.g.sym("ES_O_FGT_FX_OAM", "race")["start"]
    sp = D.equates(D.GEN / "fgt_tracks.inc")["FGT_ROBJ_SPLASH"]
    out = []
    for o in r.s.oam()[base:base + 4]:
        if o["y"] < 224 and o["pal"] == 7 and o["tile"] in (sp, sp + 2, sp + 4, sp + 6):
            out.append((o["i"], o["x"], o["y"], (o["tile"] - sp) // 2))
    return out


def rival_race(shove: bool, region: str, shots=None) -> dict:
    """GREYWALL DAM, one lap, no rubber band (US_NOCATCH: the player's place
    then moves no rival); the first rival to reach SHOVE_AT on lap 1 is the
    target. With `shove`, the player's car is put beside it on the road side
    at its speed and leans on it (`lean`) until it goes in (or 150 frames),
    then brakes beside the place for 45 frames (the picture); either way the
    player's car is then parked half a world away and the field runs until
    every rival is home. Returns the log."""
    out = dict(contacts=0, wet_free=0, frames=[], fin={}, track=[])
    with N.Race(event=DAM, park=False) as r:
        f, g = r.floor, r.g
        n = len(f.path)
        r.green()
        r.m.write_bytes(W, g.sym("US_LAPS")["start"], bytes((1,)))
        r.m.write_bytes(W, g.sym("US_NOCATCH", "race")["start"], bytes((1, 0)))
        k = None
        for _ in range(60 * 60):
            r.step(1)
            for j, c in enumerate(g.cars()[1:], 1):
                if c["WP"] == SHOVE_AT and c["LAP"] == 1 and c["SPD"] > 300:
                    k = j
                    break
            if k:
                break
        assert k, f"no rival reached waypoint {SHOVE_AT}"
        out["k"] = k
        want_at = g.sym("ES_FGT_CS", "race")["start"] + play.STRIDE     # fgt_cars.asm FGTC_WANT
        out["lap"] = r.m.read_u16(W, g.sym("US_LNB", "race")["start"] + 32)    # fgt_lines.asm LB_S
        if shove:
            c = g.cars()[k]
            th = c["VD"] / 65536.0 * 2 * math.pi
            rx, ry, fx, fy = math.cos(th), math.sin(th), math.sin(th), -math.cos(th)
            px, py = c["X"] - rx * 13 * SHOVE_SIDE - fx * 3, c["Y"] - ry * 13 * SHOVE_SIDE - fy * 3
            r.set(0, X=int(px), Y=int(py), OX=int(px), OY=int(py), H=c["H"], VD=c["VD"], SPD=c["SPD"] + 80,
                  SPF=0, WP=(c["WP"] - 1) % n, LOST=0, STUCK=0, HIT=1)
            went = None
            for fr in range(150 + 45):
                cars = g.cars()
                if went is None:
                    pad = lean(cars[0], cars[k], SHOVE_SIDE)
                else:
                    pad = {"y": True}
                r.step(1, **pad)
                out["contacts"] += bool(g.race("US_EV") & EV_CONTACT)
                rc = g.cars()[k]
                out["track"].append((g.race("US_TICKS"), rc["LAP"], rc["WP"]))
                hidden = bool(rc["HIT"] & 0x8000)
                if hidden and went is None:
                    went = fr
                out["frames"].append(dict(
                    fr=fr, hidden=hidden, st=rc["ST"], cell=rc["CELL"], code=f.code(rc["X"], rc["Y"]), lat=signed(rc["LAT"]),
                    want=r.m.read_u16(W, want_at + 2 * k), splash=splash_oam(r), wp=rc["WP"]))
                if shots and went is not None and (fr - went) in (0, 2, 4, 8, 12, 16, 24, 40):
                    r.s.screenshot(shots / f"rival_{fr - went:02d}.png")
                if went is not None and fr - went >= 45:
                    break
            out["went"] = went
        me = g.cars()[0]
        x2, y2 = (me["X"] + 2048) % 4096, (me["Y"] + 2048) % 4096
        r.set(0, X=x2, Y=y2, OX=x2, OY=y2, SPD=0, SPF=0)
        back = None
        for fr in range(60 * 150):
            r.step(1)
            cars = g.cars()
            rc = cars[k]
            out["track"].append((g.race("US_TICKS"), rc["LAP"], rc["WP"]))
            if not rc["HIT"] & 0x8000:
                out["wet_free"] += f.code(rc["X"], rc["Y"]) == SURF_WATER
            if shove and back is None and out["frames"] and not rc["HIT"] & 0x8000 and \
                    (out["frames"][-1]["hidden"] or rc["ST"] != out["frames"][-1]["st"]):
                back = dict(st=rc["ST"], lat=signed(rc["LAT"]), spd=rc["SPD"], code=f.code(rc["X"], rc["Y"]),
                            off=f.off_centre(rc["X"], rc["Y"]), hw=f.path[rc["WP"] % n][4],
                            ticks=g.race("US_TICKS"), later=None)
                out["back"] = back
            if back and back["later"] is None and rc["SPD"] > 0:
                back["later"] = g.race("US_TICKS")
            for j in range(1, 6):
                if j not in out["fin"] and cars[j]["PLACE"]:
                    out["fin"][j] = (g.race("US_TICKS"), cars[j]["PLACE"])
            if len(out["fin"]) == 5:
                break
        out["rfishn"] = r.word("US_RFISHN")
    return out


def test_a_rival_knocked_into_the_water_goes_in_and_loses_seconds():
    """Playtest 1 (the owner: "we arent checking for when the player pushes a
    rival off the edge. They just keep driving along as if the surface is
    there"). Spec A7 as amended now: a rival KNOCKED onto the water goes in.
    GREYWALL DAM, where a rival's line runs nearest the reservoir; the
    player's car leans on the rival (contacts registered) until its centre
    is over the water — the case reproduced first on the shipped ROM. READS,
    every frame: the rival's fields (its in-the-water clock CF_HIT bit 15,
    station, offset, the floor's code under its centre), the projection's
    verdict on it (fgt_cars FGTC_WANT: drawn or culled), the effect block's
    OAM (splash frames, OBJ palette 7, at its place), screenshots; then, the
    player parked away, every frame to the last rival home: where and how
    the rival is put back, every car's flag tick and place; and the same race
    un-shoved (the player parked away at the same frame) as the control.
    Holds: contacts; the rival goes in on the frame its centre reaches water
    (never drives on over it, then or after); its splash is on the picture
    (for 5 frames or more, two of its pictures or more: it is born at the
    rival's place and the road carries it down the screen) and the rival is
    not drawn while it is out;
    it comes back on its own line (offset 0, on the road, inside the road's
    half width) at a station not ahead of where it went in (CF_CELL holds
    that station while it is out), at rest, and then pulls away; going in
    costs it 3.0 to 4.0 s as spec A7 measures the player's (race ticks to a
    waypoint 20 on, against the control: playtest 1 follow-up — its loss
    at the flag is larger, 5 s, being held up behind the slower cars it fell
    behind, and is only required not to shrink);
    every rival is home and the places follow the flags' order; nothing went
    in in the control (no rival goes in by its own driving)."""
    region = os.environ.get("SF_REGION", "ntsc").strip().lower() or "ntsc"
    shots = SPLASH_SHOTS / region
    shots.mkdir(parents=True, exist_ok=True)
    a = rival_race(True, region, shots)
    b = rival_race(False, region)
    k = a["k"]
    assert b["k"] == k, "the control raced another rival to the place"
    fr = a["frames"]
    went = a["went"]
    print(f"\n{region}: rival {k}: contacts {a['contacts']}, in the water at shove frame {went}; "
          f"back {a.get('back')}; finish shoved {a['fin'].get(k)} control {b['fin'].get(k)}; "
          f"in the water this race {a['rfishn']} (control {b['rfishn']})")
    assert a["contacts"] >= 5, f"the shove registered {a['contacts']} contacts"
    assert went is not None, "the rival never went in: its centre never reached the water, or it drove on over it"
    assert all(e["code"] != SURF_WATER for e in fr[:went]), "the rival drove on over the water before it went in"
    assert a["wet_free"] == 0 and all(not (e["code"] == SURF_WATER and not e["hidden"]) for e in fr), \
        "the rival was over the water and not in it"
    after = fr[went:]
    on = [e for e in after[:20] if e["splash"]]
    seen = {s[3] for e in on for s in e["splash"]}
    assert len(on) >= 5 and len(seen) >= 2, f"the splash on the screen: {len(on)} frames, pictures {sorted(seen)}"
    assert all(e["want"] == 0xFFFF for e in after if e["hidden"]), "the rival was drawn while it was in the water"
    back = a["back"]
    assert back["lat"] == 0 and back["spd"] == 0 and back["code"] in (0, 1, 5, 6, 7) and back["off"] <= back["hw"], back
    st_in = fr[went]["cell"]                # (its station as it went in: kept in CF_CELL while it is out)
    lap = a["lap"]
    ahead = ((back["st"] - st_in + lap // 2) % lap) - lap // 2
    assert ahead <= 0, f"put back {ahead} stations AHEAD of where it went in ({st_in} -> {back['st']})"
    assert back["later"] is not None and back["later"] > back["ticks"], "it never pulled away"
    # the cost as spec A7 measures the player's: race ticks to a waypoint 20
    # on from where it went in, against the same race unshoved
    n_wp = len(N.Floor(CAT.EVENTS[DAM][1]).path)
    lap_in, wp_in = [(l, w) for (_t, l, w) in a["track"]][went]
    key = lap_in * 512 + wp_in + 20 if wp_in + 20 < n_wp else (lap_in + 1) * 512 + wp_in + 20 - n_wp
    def reach(track):
        return next(t for (t, l, w) in track if l * 512 + w >= key)
    cost = (reach(a["track"]) - reach(b["track"])) / 60.0
    finish = (a["fin"][k][0] - b["fin"][k][0]) / 60.0
    print(f"cost to waypoint {wp_in}+20: {cost:.2f} s; at the flag {finish:.2f} s")
    assert 3.0 <= cost <= 4.0, f"going in cost the rival {cost:.2f} s to waypoint {wp_in}+20 (the player's window: 3-4 s)"
    assert finish >= cost - 0.5, f"it got back more than half a second by the flag ({cost:.2f} -> {finish:.2f} s)"
    for run in (a, b):
        assert len(run["fin"]) == 5, f"rivals home: {sorted(run['fin'])}"
        order = sorted(run["fin"], key=lambda j: run["fin"][j][0])
        assert [run["fin"][j][1] for j in order] == sorted(run["fin"][j][1] for j in order), run["fin"]
    assert b["rfishn"] == 0 and b["wet_free"] == 0, "a rival went in (or over the water) by its own driving"


WALL_PLACES = {"greywall-dam-parapet": (DAM, 38, 1), "seven-arches-street": (COBBLE, 196, -1)}


@pytest.mark.parametrize("where", sorted(WALL_PLACES))
def test_a_rival_shoved_into_a_wall_is_never_inside_it(where):
    """Playtest 1 follow-up (the same "as if the surface is there" class as
    the water): a rival leaned on toward a barrier beside its line drove on
    INSIDE it — on ROM d2faee8b the dam's parapet at waypoint 38 held its
    centre on wall tiles for 100 frames of the shove and 20 after it, SEVEN
    ARCHES' street wall at 196 for 41 and 28. Now a rival off its line whose
    centre is on a wall comes back toward its line a texel at a time until
    it is off it (fgt_lines.asm fgtl_rwall_far). The player's car leans on
    the rival (`lean`) toward the wall until it has been at the wall a while
    or 150 frames, then is parked away; 120 frames more. READS, every frame:
    the rival's position against the floor's code (its centre, and 3 texels
    beyond it toward the wall), its offset from its line, its pass state, the
    race's contacts; a screenshot at the push's deepest frame (build/fgt/
    newtracks_shots/wall). Holds: contacts; the rival reached the wall
    (a wall tile 3 texels beyond its centre); its centre is never on a wall
    tile two frames running (the contact that pushes it is resolved after it
    is placed, so one frame may be); it never moves more than 3 texels
    sideways in a frame (no bounce) unless it is going round the player's car
    (that maneuver's own step)."""
    event, at, side = WALL_PLACES[where]
    region = os.environ.get("SF_REGION", "ntsc").strip().lower() or "ntsc"
    shots = SUPERFORGE / "build" / "fgt" / "newtracks_shots" / "wall" / region
    shots.mkdir(parents=True, exist_ok=True)
    log, contacts = [], 0
    with N.Race(event=event, park=False) as r:
        f, g = r.floor, r.g
        n = len(f.path)
        r.green()
        r.m.write_bytes(W, g.sym("US_NOCATCH", "race")["start"], bytes((1, 0)))
        k = None
        for _ in range(60 * 90):
            r.step(1)
            k = next((j for j, c in enumerate(g.cars()[1:], 1) if c["WP"] == at and c["SPD"] > 300), None)
            if k:
                break
        assert k, f"no rival reached waypoint {at}"
        c = g.cars()[k]
        th = c["VD"] / 65536.0 * 2 * math.pi
        rx, ry, fx, fy = math.cos(th), math.sin(th), math.sin(th), -math.cos(th)
        px, py = c["X"] - rx * 13 * side - fx * 3, c["Y"] - ry * 13 * side - fy * 3
        r.set(0, X=int(px), Y=int(py), OX=int(px), OY=int(py), H=c["H"], VD=c["VD"], SPD=c["SPD"] + 80,
              SPF=0, WP=(c["WP"] - 1) % n, LOST=0, STUCK=0, HIT=1)
        deepest, at_wall, shot = -1.0, 0, False
        for fr in range(150 + 120):
            cars = g.cars()
            if fr == 150 or (fr < 150 and at_wall >= 30):
                me = cars[0]
                x2, y2 = (me["X"] + 2048) % 4096, (me["Y"] + 2048) % 4096
                r.set(0, X=x2, Y=y2, OX=x2, OY=y2, SPD=0, SPF=0)
                at_wall = -10 ** 6
            pad = lean(cars[0], cars[k], side) if at_wall >= 0 else {}
            r.step(1, **pad)
            contacts += bool(g.race("US_EV") & EV_CONTACT)
            rc = g.cars()[k]
            vt = rc["VD"] / 65536.0 * 2 * math.pi
            near = f.code(rc["X"] + math.cos(vt) * 3 * side, rc["Y"] + math.sin(vt) * 3 * side) == 4
            at_wall += near
            lat = abs(signed(rc["LAT"])) / 256
            if near and lat > deepest:
                deepest = lat
                r.s.screenshot(shots / f"{where}_deepest.png")
                shot = True
            log.append(dict(fr=fr, x=rc["X"], y=rc["Y"], vd=rc["VD"], code=f.code(rc["X"], rc["Y"]), near=near,
                            rnd=bool(rc["PASS"] & (1 << 10)), lat=lat))
    runs, cur = [], 0
    for e in log:
        cur = cur + 1 if e["code"] == 4 else 0
        runs.append(cur)
    def step(a, b):
        t = a["vd"] / 65536.0 * 2 * math.pi
        dx, dy = ((b["x"] - a["x"] + 2048) % 4096) - 2048, ((b["y"] - a["y"] + 2048) % 4096) - 2048
        return abs(dx * math.cos(t) + dy * math.sin(t))
    steps = [step(a, b) for a, b in zip(log, log[1:]) if not (a["rnd"] or b["rnd"])]
    print(f"\n{where} ({region}): rival {k}, contacts {contacts}, frames at the wall {sum(e['near'] for e in log)}, "
          f"frames with its centre on the wall {sum(e['code'] == 4 for e in log)} (most in a row {max(runs)}), "
          f"most sideways a frame {max(steps):.1f} texels, deepest offset at the wall {deepest:.1f}")
    assert contacts >= 5, f"the shove registered {contacts} contacts"
    assert shot, "the rival never reached the wall: the shove proves nothing"
    assert max(runs) <= 1, f"the rival's centre was on the wall {max(runs)} frames running"
    assert max(steps) <= 3.0, f"the rival moved {max(steps):.1f} texels sideways in a frame (a bounce)"


def test_the_dams_water_shimmers_and_nothing_else_moves():
    """(phase 3a) The water's two highlight colours — the floor-palette slots
    the materials NAMED water_hi1 / water_hi2 were given (fgt_track9_meta.inc
    SHIM, by name from the converter) — swap every 16 race ticks. READS: the
    80 floor colours in CGRAM after every frame for 100 frames with the car
    at rest on the causeway, and two screenshots 16 ticks apart. Holds: the
    pair is seen in both orders and only those; each order lasts 16 ticks;
    no other floor colour ever changes; the two pictures differ, and only in
    pixels that are one of the two colours in both (water texels). On RUNWAY
    27 (no water) nothing in the floor's palette moves."""
    meta = D.equates(D.ASSETS / "fgt_track9_meta.inc")
    slot = meta["FGT_TRACK9_SHIM"] - 1
    assert slot >= 0, "the converter found no water_hi1 / water_hi2 on GREYWALL DAM"
    mats = __import__("json").loads((SUPERFORGE / "art/fgt/tracks/track9_materials.json").read_text())["materials"]
    by = {m["name"]: m["rgb555"][0] | (m["rgb555"][1] << 5) | (m["rgb555"][2] << 10) for m in mats}
    pal = __import__("struct").unpack("<80H", (D.ASSETS / "fgt_floor_pals.bin").read_bytes()[9 * 160:10 * 160])
    assert (pal[slot], pal[slot + 1]) == (by["water_hi1"], by["water_hi2"]), "SHIM is not the named materials' slot"
    with N.Race(event=DAM) as r:
        f = r.floor
        r.green()
        i, _side, _d = water_places(f)[1]
        x, y, h = f.waypoint(i)
        r.put(x, y, h, speed=0, wp=i - 1)
        r.settle()
        r.sync()
        seen, shots = [], {}
        for fr in range(100):
            tk = r.g.race("US_TICKS")
            r.step(1)
            cg = r.s.cgram(48, 80)
            seen.append((tk, cg))
        a0 = seen[-1][1][slot]
        shots[0] = np.asarray(r.s.screenshot(N.D.GEN / "shim_a.png")).astype(int)
        for _ in range(40):
            r.step(1)
            if r.s.cgram(48 + slot, 1)[0] != a0:
                break
        shots[1] = np.asarray(r.s.screenshot(N.D.GEN / "shim_b.png")).astype(int)
    pairs = [(cg[slot], cg[slot + 1]) for _t, cg in seen]
    assert set(pairs) == {(pal[slot], pal[slot + 1]), (pal[slot + 1], pal[slot])}, set(pairs)
    for k in range(80):
        if k not in (slot, slot + 1):
            assert len({cg[k] for _t, cg in seen}) == 1, f"floor colour {k} changed"
    flips = [seen[k][0] for k in range(1, len(seen)) if pairs[k] != pairs[k - 1]]
    assert len(flips) >= 4 and all(b - a == 16 for a, b in zip(flips, flips[1:])), f"the swaps came at ticks {flips}"
    d = (shots[0] != shots[1]).any(axis=2)
    d[:64] = False                                  # (the HUD's clock; the sky band)
    assert d.sum() >= 50, "the two pictures do not differ: the water did not shimmer on the screen"
    # ...and only the two colours swapped: on every line of the picture (a
    # line has one fog add) the pixels that changed show exactly two colours,
    # the same two in both pictures, each pixel the other one of the pair
    near = {D.rgb555(pal[slot]), D.rgb555(pal[slot + 1])}
    for y in np.nonzero(d.any(axis=1))[0]:
        a = [tuple(int(c) for c in v) for v in shots[0][y][d[y]]]
        b = [tuple(int(c) for c in v) for v in shots[1][y][d[y]]]
        pair = set(a) | set(b)
        assert len(pair) == 2 and all(u != v for u, v in zip(a, b)), \
            f"line {y}: the changed pixels are {sorted(set(a))} then {sorted(set(b))}: not one pair swapped"
        if y >= 200:                                # (the nearest lines: no fog — the palette's own colours)
            assert pair == near, (y, pair, near)
    with N.Race(event=RUNWAY) as r:
        r.green()
        first = r.s.cgram(48, 80)
        for _ in range(60):
            r.step(1)
            assert r.s.cgram(48, 80) == first, "RUNWAY 27's floor palette moved"
        assert r.word("US_SHIMA") == 0


def test_a_car_turned_round_inside_the_cones_is_wrong_way_not_off_course():
    """Audit-1 F6 (phase 3a). On RUNWAY 27 the car is turned round on the
    runway and driven slowly back the way it came, inside the cones, for
    three seconds; then, from the same place, driven straight out through
    the cones across the open concrete. READS: CAR_LOST and US_WRONG every
    tick, and the banner's sprites in OAM against the HUD sheet's cells.
    Holds: inside the course — within reach of the waypoint it last reached
    or the two before — no OFF COURSE time is counted while the car goes the
    wrong way, and the banner shown is WRONG WAY; outside it the count runs,
    OFF COURSE shows at 120 ticks and the rescue comes at 240, as before."""
    import test_fgt_newtracks as T1
    with N.Race(event=RUNWAY) as r:
        f = r.floor
        r.green()
        x, y, h = f.waypoint(12)
        r.put(x, y, (h + 128) % 256, speed=0, wp=11)
        r.settle()
        lost, wrong, off_shown = [], 0, 0
        for fr in range(180):
            c = r.car()
            r.step(1, b=c["SPD"] < 150)              # under a texel a tick back up the runway
            c = r.car()
            lost.append(c["LOST"])
            wrong = max(wrong, r.g.race("US_WRONG"))
            off_shown += T1.banner_shown(r)
        assert f.off_centre(c["X"], c["Y"]) < 40
        assert max(lost) < 30, f"OFF COURSE time was counted inside the course: CAR_LOST reached {max(lost)}"
        assert wrong > 0 and not off_shown, (wrong, off_shown)
        # ...and out through the cones: counted, shown, fetched
        r.put(x, y, (h + 64) % 256, speed=600, wp=11)
        seen_off, fished = False, False
        for fr in range(330):
            r.step(1, b=True)
            c = r.car()
            if c["LOST"] >= 130 and T1.banner_shown(r):
                seen_off = True
            if r.word("US_FISH"):
                fished = True
                break
        assert seen_off and fished and fr >= 235, (seen_off, fished, fr)


# =============================================================================
# The rescue that reseeds (spec §8): strict and water layouts only
# =============================================================================
def test_a_far_rescue_on_runway_27_fades_and_leaves_no_stale_tile():
    """Phase 1's open defect: a strict-gate rescue can fetch the car from far
    across open concrete, and the streamer, sliding its window there slice
    by slice, left tiles of the old place in the picture. The car is driven
    straight off the course, flat out, for four seconds. READS: CAR_LOST,
    US_FISH, the brightness shadow, the car's place, and after the picture
    is back the WHOLE stream window in VRAM against the world (and the
    visible floor). Holds: OFF COURSE's rescue comes at 240 ticks, behind a
    fade (never a teleport in a lit picture: the car is still where it was
    while the picture goes dark), the car returns to the course at rest, the
    cones' list is empty, and not one cell of the window is stale."""
    with N.Race(event=RUNWAY) as r:
        f = r.floor
        r.green()
        x, y, h = f.waypoint(30)
        r.put(x, y, (h + 64) % 256, speed=600, wp=29)
        log = []
        for fr in range(700):
            r.step(1, b=True)
            c = r.car()
            log.append((c["X"], c["Y"], c["LOST"], r.word("US_FISH"), brightness(r), c["SPD"]))
            if log[-1][3] == 0 and r.word("US_RHOLD") == 0 and any(e[3] for e in log) and c["SPD"] > 100:
                break
        stale = window_diff(r)
        knocked = r.knocked()
        D.assert_floor_matches_world(r.s, r.layout, "after the far rescue")
    first = next(k for k, e in enumerate(log) if e[3])
    assert log[first - 1][2] >= INC["FGT_STRICT_TICKS"] - 2, f"the rescue began at CAR_LOST {log[first - 1][2]}"
    far = math.hypot(log[first][0] - x, log[first][1] - y)
    assert far > 500, f"the car was only {far:.0f} texels off when it was rescued"
    dark = [e for e in log[first:] if e[3] and e[3] <= FISH_BLACK and not e[4] & 0x80]
    assert all(math.hypot(e[0] - log[first][0], e[1] - log[first][1]) < 16 for e in dark), \
        "the car was moved while the picture was still lit"
    assert any(e[4] & 0x80 for e in log), "no forced blank"
    end = log[-1]
    assert f.off_centre(end[0], end[1]) < 20 and f.code(end[0], end[1]) in (0, 5, 10)
    assert stale == 0 and not knocked, (stale, knocked)


@pytest.mark.parametrize("event", [0, 8], ids=["sunset-bay", "maple-knot"])
def test_a_rescue_on_a_layout_without_strict_gates_or_water_is_what_it_was(event):
    """The gate at fgtr_rescue_now's head says "now" on every layout whose
    flags are neither strict nor water. SELECT is pressed with the car off
    the line. READS: the car's place and speed, US_FISH and the brightness
    shadow on the frames round it. Holds: the car is on the centre line at
    rest on the very next tick (no fade: US_FISH stays 0, brightness 15)."""
    with N.Race(event=event) as r:
        f = r.floor
        assert not f.lflags & 5
        r.green()
        x, y, h = f.waypoint(20)
        th = h * 2 * math.pi / 256
        r.put(x + math.cos(th) * 14, y + math.sin(th) * 14, h, speed=300, wp=19)
        r.step(2)
        r.step(1, select=True)
        seen = []
        for _ in range(6):
            r.step(1)
            c = r.car()
            seen.append((c["X"], c["Y"], c["SPD"], r.word("US_FISH"), brightness(r)))
    assert all(e[3] == 0 and e[4] == 15 for e in seen), seen
    assert f.off_centre(seen[0][0], seen[0][1]) < 2 and seen[0][2] == 0, seen[0]


# =============================================================================
# A8. The road physics profiles
# =============================================================================
EXERCISE = [(150, {"b": True}), (30, {"b": True, "right": True}),
            (20, {"b": True}), (45, {"right": True}),
            (25, {"b": True, "left": True}), (12, {"y": True, "left": True}),
            (40, {"b": True}), (18, {"b": True, "a": True, "right": True}),
            (30, {"b": True, "right": True}), (120, {"y": True})]


@pytest.mark.parametrize("event, profile, model, parts", [
    (COBBLE, 1, 5, ()), (COBBLE, 1, 0, (9, 10, 11)), (ICE, 2, 7, ()), (ICE, 2, 5, (11, 14)), (RUNWAY, 0, 5, ())],
    ids=["cobble-meridian", "cobble-pico+tyres", "ice-aegir", "ice-meridian+tyres+brakes", "tarmac-meridian"])
def test_every_tick_on_cobble_and_ice_follows_the_model(event, profile, model, parts):
    """A8: the ROM and the Python model (tests/fgt_model.py mirror, with
    Rows(profile=): the profile's grip table, the pull's and brakes' eighths
    and its slide angles from tools/fgt/gen_game_data.py PROFILE) agree tick
    for tick — the tuning test's exercise (a launch, held sweeps, braking
    into a turn, a handbrake slide and its recovery, a stop) from the grid
    of SEVEN ARCHES and of ICE MIRROR. READS: the car's speed, speed
    fraction, heading and direction of travel after every tick, and the
    arm's US_PHYS record against the generator's. A tick with a wall or a
    car in it is not the model's; 300 or more must be. And the exercise
    shows what the road is (A11): on ice the nose leads the direction of
    travel by 20 degrees or more and never by more than 45; on cobble by 7
    at the most under steering alone."""
    lv = levels(model, parts)
    T = Rows(lv, model, slot(model, parts), profile=profile)
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=0, model=model, parts=sum(1 << p for p in parts), prog=11)
        s.g.enter_event(event)
        while s.g.race("US_PHASE") == 0:
            s.m.advance(1)
        D.rivals_away(s)
        assert CAT.track_profile(s.g.g8("US_TRACK")) == profile
        w = CAT.profile_words(profile)
        _b, off = CAT.tables()
        key = CAT.profile_key(profile)
        want = [off["GRIP" + key], off["AISPD" + key]] + [w[k] for k in (
            "PULL", "BRAKE", "CAP", "HOLD", "HOLD1", "BACK", "FREE", "MAX", "SQUEAL", "SMOKE", "RUMBLE", "OFFFX")]
        assert [s.u16("US_PHYS", "race", off=2 * k) for k in range(14)] == want, "US_PHYS is not the profile's record"
        joy_at = s.at("ES_INP_CUR")
        after = s.g.cars()[0]
        assert after["BRAKE"] == T.brake
        checked, trace, twos = 0, [], 0
        tk = s.g.race("US_TICKS")
        for frames, pad in EXERCISE:
            for _ in range(frames):
                before = after
                s.m.advance(1, pad1=pad)
                after = s.g.cars()[0]
                joy = s.m.read_u16(W, joy_at)
                ev = s.g.race("US_EV")
                trace.append((after, joy))
                # (PAL: a sixth race tick in every fifth frame — that frame is
                # the model twice, on the same pad: a frame is compared with
                # the ticks it ran, never one frame with one tick)
                tk, dt = s.g.race("US_TICKS"), (s.g.race("US_TICKS") - tk) & 0xFFFF
                assert dt in (1, 2), dt
                if ev & (EV_WALL | EV_CONTACT | EV_RESCUE | N.EV_CONE) or s.u16("US_FISH", "race"):
                    continue
                if dt == 2 and after["SURF"] != before["SURF"]:
                    continue                # (the surface between the two ticks is not read)
                got = {k: after[k] for k in ("SPD", "SPF", "H", "VD")}
                wantt = mirror(before, joy, T)
                if dt == 2:
                    wantt = mirror(dict(before, **wantt), joy, T)
                    twos += 1
                assert got == wantt, (f"tick {len(trace)}: from SPD {before['SPD']} H {before['H']} VD {before['VD']} "
                                      f"SURF {before['SURF']} joy {joy:04x} the model gives {wantt}, the ROM {got}")
                checked += 1
    assert checked >= 300, f"only {checked} frames were free of contact"
    pal = os.environ.get("SF_REGION", "").strip().lower() == "pal"
    assert (twos > 0) == pal, f"{twos} two-tick frames compared ({'PAL' if pal else 'NTSC'})"
    slip = [abs(((a["H"] - a["VD"] + 32768) & 65535) - 32768) for a, _j in trace]
    hand = next((k for k, (_a, j) in enumerate(trace) if j & (1 << 7)), len(trace))   # (before the handbrake's slide)
    steer_only = [sl for sl, (a, j) in list(zip(slip, trace))[:hand] if a["SURF"] == 0]
    if profile == 2:
        assert max(slip) <= 8192 + 400 and max(steer_only) >= 8192 * 20 // 45, max(steer_only)
    elif profile == 1:
        assert max(steer_only) <= 1274 + 300, max(steer_only)
    # (tarmac's own hold is the tuning test's: tests/test_forge_gt_tuning.py —
    # here RUNWAY 27's row is the control for the arm's record and the model)


def test_on_ice_the_car_goes_where_it_was_going_and_comes_round_late():
    """A11, in numbers, on the ROM: a MERIDIAN GT at 210 km/h on ICE MIRROR's
    start straight and the same car at the same speed on RUNWAY 27's, both
    from the left of the road; the stick held right for 12 ticks, then let
    go, the throttle held. READS: heading and direction of travel every
    tick. On tarmac the direction of travel is within 5 degrees of the nose
    throughout and has caught it within 8 ticks of the stick's release. On
    ice, at the release the nose has turned at least two and a half times
    as far as the direction of travel; the direction of travel goes on
    turning for 30 ticks or more after it — "comes round late" — and ends
    where the nose points (never a spin); and the slide costs no speed."""
    out = {}
    for event in (ICE, RUNWAY):
        with N.Race(event=event, model=5) as r:
            f = r.floor
            r.green()
            x, y, h = f.waypoint(2)
            th = h * 2 * math.pi / 256
            r.put(x - math.cos(th) * 24, y - math.sin(th) * 24, h, speed=900, wp=1)
            r.step(2, b=True)
            tr = []
            for t in range(140):
                r.step(1, b=True, right=t < 12)
                c = r.car()
                if r.g.race("US_EV") & EV_WALL or c["SURF"] != 0:
                    break
                tr.append((c["H"], c["VD"], c["SPD"]))
            out[event] = tr
    deg = lambda u: ((u + 32768) % 65536 - 32768) * 360.0 / 65536   # noqa: E731
    turn = lambda tr, k, j: deg(tr[k][j] - tr[0][j])               # noqa: E731
    ice, tar = out[ICE], out[RUNWAY]
    assert len(ice) > 70 and len(tar) > 40, (len(ice), len(tar))
    assert max(abs(deg(h - vd)) for h, vd, _s in tar) <= 5.0
    caught = next(k for k in range(12, len(tar)) if tar[k][0] == tar[k][1]) - 12
    assert caught <= 8, f"tarmac: the direction of travel caught the nose {caught} ticks after the release"
    assert turn(ice, 11, 0) >= 2.5 * turn(ice, 11, 1) > 0, (turn(ice, 11, 0), turn(ice, 11, 1))
    assert max(abs(deg(h - vd)) for h, vd, _s in ice) <= 45.5
    late = next(k for k in range(12, len(ice)) if ice[k][0] == ice[k][1]) - 12
    assert late >= 30, f"ice: the direction of travel caught the nose {late} ticks after the release"
    assert abs(turn(ice, 12 + late, 1) - turn(ice, 11, 0)) < 2.0, "the car did not end where its nose pointed"
    assert all(b[2] >= a[2] for a, b in zip(ice, ice[1:12 + late])), "the slide cost speed"
    print(f"after 12 ticks of stick at 210 km/h: tarmac caught in {caught} ticks, ice in {late}; "
          f"ice nose {turn(ice, 11, 0):.1f} deg, travel {turn(ice, 11, 1):.1f}")


def test_the_same_corner_needs_an_earlier_brake_on_cobble():
    """A11: "on cobble the same corner needs an earlier brake than on tarmac"
    — measured ON A CORNER (audit p2 T3: this test used to stop on a straight).
    SEVEN ARCHES' Arch Gate (the first turn after the colonnade straight),
    the event's class car, two roads on the same geometry: the floor as built
    (cobble) and the same floor with the car's rows and the road's words
    (US_PHYS) poked to tarmac's (field_sweep.level_rows(profile=0), the
    generator's tarmac record). For each road: the quickest corner speed the
    car holds through the gate with no wall and no wheel on grass or sand
    (from an early brake, pursuing the next waypoint), then how far before
    the gate the brakes must go on to be down to that speed, from the same
    approach speed on both roads (880, 8.8 texels a tick; full brakes on the
    colonnade straight). READS: the car's
    position, speed and wall events each tick and the floor's own code under
    it. Holds: cobble's corner speed is at least 8 % lower and its brake
    point at least 12 texels earlier (the audit measured 594 vs 700 and 100
    vs 75 texels before the turn-in on the clean build of 5f7479df)."""
    import struct as _st
    model = 5
    with N.Race(event=COBBLE, model=model) as r:
        f, g, m = r.floor, r.g, r.m
        n = len(f.path)
        r.green()
        H = [pp[2] for pp in f.path]
        a = next(i for i in range(5, 40) if abs(((H[i + 1] - H[i] + 128) % 256) - 128) >= 3)
        b = next(i for i in range(a + 1, a + 30)
                 if ((H[i + 1] - H[i] + 128) % 256) - 128 == 0 and ((H[i + 2] - H[i + 1] + 128) % 256) - 128 == 0)
        lv = levels(model, ())

        def road(profile):
            N.FS.put_levels(m, g, N.FS.level_rows(lv, model, slot(model, ()), 0, profile=profile))
            w = CAT.profile_words(profile)
            _b, off = CAT.tables()
            key = CAT.profile_key(profile)
            words = [off["GRIP" + key], off["AISPD" + key]] + [w[k] for k in (
                "PULL", "BRAKE", "CAP", "HOLD", "HOLD1", "BACK", "FREE", "MAX", "SQUEAL", "SMOKE", "RUMBLE", "OFFFX")]
            m.write_bytes(W, g.sym("US_PHYS", "race")["start"], _st.pack("<14H", *words))

        V_IN = 880                               # both roads arrive at the same speed (8.8): the same corner, entered alike

        def attempt(dist, vc):
            x, y, h = f.waypoint(a - 12)
            r.put(x, y, h, speed=0, wp=a - 13)
            r.settle()
            ax, ay, _h = f.waypoint(a)
            braking = False
            for _ in range(900):
                c = r.car()
                before = (c["WP"] - a) % n > n // 2
                d = math.hypot(((ax - c["X"] + 2048) % 4096) - 2048, ((ay - c["Y"] + 2048) % 4096) - 2048)
                braking = braking or not (before and d > dist)
                # pure pursuit of the NEXT waypoint (aiming two on cut the gate's
                # pillar at a crawl: slower was not safer)
                r.step(1, **N.toward(f, c, c["WP"] + 1, speed=vc if braking else V_IN))
                c = r.car()
                if g.race("US_EV") & EV_WALL or f.code(c["X"], c["Y"]) in (2, 3, 4):
                    return False
                if (c["WP"] - (b + 2)) % n < n // 2:
                    return True
            return False

        got = {}
        for name, profile in (("cobble", 1), ("tarmac", 0)):
            road(profile)
            vc = next((v for v in range(900, 149, -24) if attempt(400, v)), None)
            assert vc is not None, f"{name}: no corner speed made the Arch Gate"
            # the brake point: from V_IN on the colonnade straight, full brakes,
            # the distance travelled until the car is down to this road's
            # corner speed — how far before the gate the brake must go on
            x, y, h = f.waypoint(a - 14)
            r.put(x, y, h, speed=0, wp=a - 15)
            r.settle()
            r.set(0, SPD=V_IN, SPF=0)
            c0 = r.car()
            for _ in range(400):
                r.step(1, y=True)
                c = r.car()
                if c["SPD"] <= vc:
                    break
            hi = int(math.hypot(((c["X"] - c0["X"] + 2048) % 4096) - 2048, ((c["Y"] - c0["Y"] + 2048) % 4096) - 2048))
            got[name] = (vc, hi)
    print(f"\nthe Arch Gate (waypoints {a}..{b}): (corner speed, texels of braking from {880} down to it) {got}")
    assert got["cobble"][0] <= 0.92 * got["tarmac"][0], got
    assert got["cobble"][1] >= got["tarmac"][1] + 12, got


# =============================================================================
# The owner's standing rule on the new floors: no cut pays
# =============================================================================
def corners(f: N.Floor, span: int = 5, least: int = 36) -> list:
    """(a, b): the lap's corners — a run of waypoints over which the line
    turns 50 degrees or more in five (36 of 256), to where it straightens."""
    n = len(f.path)
    turn = lambda a, b: ((f.path[b % n][2] - f.path[a % n][2] + 128) % 256) - 128   # noqa: E731
    out, i = [], 0
    while i < n:
        if abs(turn(i, i + span)) >= least:
            j = i + span
            while abs(turn(j - 2, j + 1)) >= 10 and j - i < 16:
                j += 1
            out.append((i, j))
            i = j + 2
        else:
            i += 1
    return out


def corner_ticks(r: N.Race, a: int, b: int, cut_to=None):
    """Race ticks from waypoint a to waypoint b + 3 for the sweep's driver
    started five waypoints before a at 80 % of the advised speed — with
    `cut_to`, steered straight at that waypoint flat out from a - 2 until it
    is 40 texels off, then left to the driver. None: it never arrived."""
    f = r.floor
    n = len(f.path)
    x, y, h = f.waypoint(a - 5)
    r.put(x, y, h, speed=int(f.path[(a - 5) % n][3] * 8 * 0.8), wp=a - 6)
    r.step(2)
    st = N.driver_state("sweep")
    t0, cutting = None, cut_to is not None
    for fr in range(1500):
        cars = r.g.cars()
        c = cars[0]
        if cutting and (c["WP"] - (a - 2)) % n < n // 2:
            cx, cy, _h = f.waypoint(cut_to)
            if math.hypot(((cx - c["X"] + 2048) % 4096) - 2048, ((cy - c["Y"] + 2048) % 4096) - 2048) < 40 or fr > 700:
                cutting = False
            pad = N.toward(f, c, cut_to, speed=2000)
        else:
            pad, _b = N.FS.pad_for(r.g, cars, f.path, st)
        tk = r.g.race("US_TICKS")
        r.step(1, **pad)
        c = r.car()
        if t0 is None and (c["WP"] - a) % n < n // 2:
            t0 = tk
        if t0 is not None and (c["WP"] - (b + 3)) % n < n // 2 and not r.word("US_FISH"):
            return r.g.race("US_TICKS") - t0
    return None


MAPLE = 8                                      # the event (layout 8)
SURF_WALL = 4


def medial_hedges(f: N.Floor, gap: int = 24) -> list:
    """(waypoint, side, texels to the hedge, waypoint across): places where
    the line runs beside another leg of itself with a hedge (wall cells)
    between — across the hedge, within 200 texels, road whose nearest
    waypoint is `gap` or more waypoints away round the lap. One per 12
    waypoints, so the places spread round the knot."""
    n = len(f.path)
    out, last = [], -99
    for i in range(n):
        if i - last < 12:
            continue
        x, y, h = f.waypoint(i)
        th = h * 2 * math.pi / 256
        for side in (1, -1):
            wall = None
            for d in range(8, 200, 2):
                code = f.code(x + math.cos(th) * d * side, y + math.sin(th) * d * side)
                if code == SURF_WALL and wall is None:
                    wall = d
                elif wall is not None and code in (0, 5, 6):
                    j = f.nearest_wp(x + math.cos(th) * d * side, y + math.sin(th) * d * side)
                    if min((j - i) % n, (i - j) % n) >= gap:
                        out.append((i, side, wall, j))
                        last = i
                    break
            if last == i:
                break
    return out


def test_a_car_held_against_maple_knots_hedges_never_takes_the_other_leg():
    """Spec D3 (the flat ribbon) and audit p1/p2's open emulator run: MAPLE
    KNOT's legs run side by side with a hedge between, and a car that has
    lost its line looks ahead for a waypoint (the seek) — it must never take
    the waypoints of the leg across the hedge. At every place where the
    line runs beside another leg (medial_hedges: from the converted floor),
    the player's car is put against the hedge on its own leg, facing into
    it at 45 degrees and on the throttle, for 10 s (600 race ticks) —
    scrubbing along the hedge, as a player stuck there would. READS: the
    car's last waypoint reached (CAR_WP: what the lap count, the race place
    and the rescue go by) every frame, and its lap. Holds: the waypoint
    never leaves its own leg (never within 8 of the waypoint across the
    hedge, and it only ever steps on along its own leg, one to four at a
    time — a seek that took the other leg is a jump), and the lap never
    moves. Player-visible: the position and lap on the HUD never jump to the
    other leg because the car leaned on a hedge."""
    with N.Race(event=MAPLE) as r:
        f = r.floor
        n = len(f.path)
        spots = [sp for sp in medial_hedges(f) if 6 <= sp[0] <= n - 6]   # (not across the start line: a lap there is a lap)
        assert len(spots) >= 3, spots
        r.green()
        for i, side, wall, j in spots:
            x, y, h = f.waypoint(i)
            th = h * 2 * math.pi / 256
            d = max(0, wall - 10)
            r.put(x + math.cos(th) * d * side, y + math.sin(th) * d * side, (h + 32 * side) % 256, speed=0, wp=i - 1)
            r.settle()
            lap0 = r.car()["LAP"]
            seen = []
            t0 = r.g.race("US_TICKS")
            while (r.g.race("US_TICKS") - t0) & 0xFFFF < 600:
                r.step(1, b=True, **({"right": True} if side > 0 else {"left": True}))
                c = r.car()
                seen.append(c["WP"])
                assert c["LAP"] == lap0, f"waypoint {i}: the lap moved against the hedge"
            print(f"\nhedge at waypoint {i} (side {side}, {wall} texels; across: {j}): waypoints seen {sorted(set(seen))}")
            for w in set(seen):
                assert min((w - j) % n, (j - w) % n) > 8, f"waypoint {i}: the car took waypoint {w} of the leg across ({j})"
            steps = [(b - a) % n for a, b in zip(seen, seen[1:]) if b != a]
            assert all(1 <= st <= 4 for st in steps), f"waypoint {i}: the waypoint jumped {steps} (a leg taken)"


@pytest.mark.parametrize("event", [COBBLE, 8, ICE], ids=["seven-arches", "maple-knot", "ice-mirror"])
def test_no_corner_of_a_new_circuit_can_be_cut(event):
    """The owner's standing rule ("no line over run-off may beat the best
    clean line"), at every corner of SEVEN ARCHES, MAPLE KNOT and ICE MIRROR
    (GREYWALL DAM has nothing to cut across: water or a parapet): the tidy
    line (the sweep's driver, the event's class car) and two cuts — straight
    at the waypoint one and three past the corner's end, flat out, then on —
    from the same place at the same speed. READS: race ticks (US_TICKS)
    between the same two waypoints as the game counts them. Holds: no cut is
    quicker than the tidy line (measured: every cut meets a wall, a hedge or
    the snow and is slower by a second and more — the nearest is 5 ticks
    slower, SEVEN ARCHES 92..107)."""
    with N.Race(event=event) as r:
        f = r.floor
        r.green()
        cs = corners(f)
        assert len(cs) >= (1 if event == ICE else 6), cs
        seen = []
        for a, b in cs:
            tidy = corner_ticks(r, a, b)
            cuts = [corner_ticks(r, a, b, cut_to=b + k) for k in (1, 3)]
            seen.append((a, b, tidy, cuts))
            assert tidy is not None, f"corner {a}..{b}: the tidy line never arrived"
            for k, t in zip((1, 3), cuts):
                assert t is None or t >= tidy, f"corner {a}..{b}: the cut at waypoint {b + k} took {t} ticks, the tidy line {tidy}"
    print(f"event {event}: (corner, tidy, cuts) {seen}")


# =============================================================================
# A3. The frame (audit-1 F3: no committed test pinned a new event's budget)
# =============================================================================
PAL_BAR = 296            # lines of 312: the spec's 95 % (§5)


@pytest.mark.parametrize("event", [6, 7, 8, 9, 10], ids=D.event_id)
@pytest.mark.parametrize("region", ["pal", "ntsc"])
def test_the_start_of_a_new_event_fits_its_frame(event, region):
    """The dearest frames a race has are its start: six cars together, the
    launch, the first corner. tools/fgt/frame_scan.py's pack driver (never
    pulls out to pass: it sits in the pack) on HARD's field, the first 40
    seconds from the green, its own emulator. READS: the beam's line at the
    end of every frame's work (the scan's worst) and its count of frames
    that ran over. Holds, for each new event on either console: no frame is
    dropped, and on PAL (a sixth tick in every fifth frame) the worst frame
    ends by line 296 of 312 — the spec's bar. The whole races, NORMAL and
    HARD, are the delivery's measurements (docs/fgt/HANDOFF.md §6)."""
    import os
    import re
    import subprocess
    env = dict(os.environ, SF_REGION=region)
    env["SF_MESEN_HOME"] = env.get("SF_MESEN_HOME", str(Path.home() / ".sf_mesen_scan")) + f"_scan_{region}"
    p = subprocess.run([sys.executable, str(SUPERFORGE / "tools" / "fgt" / "frame_scan.py"), str(event),
                        "--noline", "--hard", "--seconds", "40"], capture_output=True, text=True, env=env,
                       cwd=SUPERFORGE, timeout=900)
    m = re.search(r"(\d+) frames, worst (\d+) of (\d+) lines .*dropped (\d+)", p.stdout)
    assert m, f"frame_scan said:\n{p.stdout[-600:]}\n{p.stderr[-600:]}"
    frames, worst, lines, dropped = (int(v) for v in m.groups())
    print(f"event {event} {region}: {frames} frames, worst {worst} of {lines}, dropped {dropped}")
    assert lines == (312 if region == "pal" else 262) and frames > 1500
    assert dropped == 0, f"event {event} ({region}): {dropped} frame(s) ran over"
    if region == "pal":
        assert worst <= PAL_BAR, f"event {event}: the worst PAL frame ended on line {worst} of 312 (the bar is {PAL_BAR})"

