"""forge_gt (SUPERFORGE GT) — the finish orbit: after the player's flag the
camera turns once round the player's car and hands over to RESULTS behind it.

runtime: ~12 min (seven short races, one lap each).

The owner: "The rotation from behind the car to the side of the car after
you finish the race ... a full rotation". Every claim is read where it
lands, and compared with something the engine did not compute:

  turn      the camera heading, every frame of the hold: one whole turn,
            monotonic, slow at both ends and quickest in the middle, back
            behind the car (on the car's own heading) before RESULTS
  picture   screenshot pixels of the floor band at a quarter, a half and
            three quarters of the turn against the world seen through
            tools/fgt/geometry.py's camera at the race's heading — the
            Mode 7 picture really is the side and the front view
  floor     the Mode 7 map in VRAM against the world file for every tile
            the camera can show, every third frame of the orbit (the
            streamed window's centre sweeps a 180-texel circle)
  car       the player's slot in VRAM holds the ROM frame of the angle the
            camera sees the car from (its heading less the camera's), and
            the orbit walks all 64 of them
  sprites   every sprite on the picture in its subsystem's OAM block; no
            scanline over 32 sprites and no opaque pixel dropped past the
            34-sliver limit, on every frame of the hold
  cull      no rival inside the 112-texel box round the player's car is in
            OAM while the orbit runs (one is put there, and the camera
            would see it)
  HUD       the badge, LAP and the final time stay; the speed, the rev bar,
            the dots, the gear, the unit and the minimap go (OAM and the
            text map in VRAM)
  result    the same race with the orbit switched off (US_ORBX, a test's
            switch) gives the same cars, places and finishing ticks on every
            frame, and the same RESULTS page; (int22) on PAL by race tick
            (tests/fgt_orbit_probe.py: a two-tick frame may fall elsewhere)
  START     skips the hold straight to RESULTS, with the flag's place and
            time
  no flag   a pause's RESTART and EXIT and a DEBUG session's EXIT never
            orbit

OAM and VRAM show the state of a frame ago, so each state-against-PPU check
pairs a frame's state with the next frame's PPU.
"""
import math
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
import geometry as G  # noqa: E402
import play  # noqa: E402
import test_forge_gt_pause_menu as PM  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

WORLD = 4096
NONE = 0xFFFF
EV_FINISH = 16
SLOT_TILE = (0, 8, 96, 104, 256, 264)       # each car's OBJ slot (fgt_cars.asm)
TIER_BOX = ((8, 6), (8, 6), (6, 4), (4, 4), (4, 2), (2, 2), (2, 2))
EVENT = 0                                  # ROOKIE CUP 1, SUNSET BAY


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def wrap(d: int) -> int:
    """A heading difference (65536 = a turn) to -32768..32767."""
    return ((d + 32768) & 0xFFFF) - 32768


def one_lap(s: Session, event=EVENT, orbx=False):
    """On the grid of `event`, through the countdown, and the race cut to one
    lap at the green (as frame_scan.py --laps does): the flag in ~40 s.
    `orbx`: the orbit switched off (US_ORBX, which nothing in the game sets)."""
    D.on_grid(s, event=event, credits=1000, prog=0)
    D.to_green(s)
    s.m.write_bytes(W, s.at("US_LAPS"), bytes((1,)))
    if orbx:
        s.m.write_bytes(W, s.at("US_ORBX", "race"), struct.pack("<H", 1))


def camera_of(cam_h: int, org: tuple):
    """(camera ground point x, y, forward, right) from a heading and the Mode
    7 origin shadows — tests/fgt_drive.py camera(), from recorded state."""
    pose = cam_h * G.POSES // 65536
    h = pose / G.POSES * 2 * math.pi
    f = (math.sin(h), -math.cos(h))
    r = (math.cos(h), math.sin(h))
    return org[0] - G.PIVOT_FWD * f[0], org[1] - G.PIVOT_FWD * f[1], f, r


def floor_bad(s: Session, track: int) -> tuple:
    world = D.world_map(track)
    m7 = s.vram(s.at("ES_V_FGT_M7", "race"), 128 * 128 * 2)
    tiles = D.visible_tiles(D.camera(s))
    bad = [(tx, ty) for tx, ty in tiles if m7[((ty % 128) * 128 + tx % 128) * 2] != world[ty * 512 + tx]]
    return len(bad), len(tiles)


def angle_of(rel: int) -> float:
    """A heading relative to the view -> its place among the 64 view angles."""
    return (rel % 65536) / 1024.0


def frame_angle(fid: int) -> int:
    """A frame id's angle round the full circle (0..63): an H-flipped frame
    is the mirrored angle."""
    a = fid & 0x3F
    return (64 - a) % 64 if fid & 0x80 else a


def push_rival_beside(s: Session, n: int, side: float, back: float):
    """A test aid: move rival `n`'s line point so the car stands `side`
    texels to the player's right and `back` behind it (fgt_lines.asm puts a
    follower at its point plus the way to the next times its fraction every
    tick; at its next station the point is its line's again)."""
    cars = s.at("US_CARS", "race")
    f = {name: i * 12 for i, name in enumerate(play.FIELDS)}
    c = s.g.cars()
    p, r = c[0], c[n]
    h = p["H"] / 65536 * 2 * math.pi
    tx = p["X"] + side * math.cos(h) - back * math.sin(h)
    ty = p["Y"] + side * math.sin(h) + back * math.cos(h)
    for k, t in (("QX", tx), ("QY", ty)):
        here = r["X" if k == "QX" else "Y"]
        d = wrap((int(round(t)) - here) * 16)
        s.m.write_bytes(W, cars + f[k] + n * 2, struct.pack("<H", (r[k] + d) & 0xFFFF))


# =============================================================================
# one race, recorded: the hold, every frame
# =============================================================================
@pytest.fixture(scope="module")
def hold(tmp_path_factory):
    """One lap of ROOKIE CUP 1 to the flag, then the hold to RESULTS, every
    frame: the race state, OAM, the player's slot in VRAM, the text map; the
    floor against the world every third frame; screenshots at a quarter, a
    half and three quarters of the turn. At the flag rival 1 is put 30
    texels beside the player's car, inside the cull box."""
    shots = tmp_path_factory.mktemp("orbit")
    rec = dict(frames=[], pictures=[], floors=[], track=None)
    with Session() as s:
        one_lap(s)
        track = rec["track"] = s.u8("US_TRACK")
        chr_words = s.at("ES_V_FGT_OBJ_CHR", "race")
        cs = s.at("ES_FGT_CS", "race")
        org = s.at("ES_FGT_M7ORG", "race")
        model = s.g.cars()[0]["MODEL"]
        rec["model"] = model
        rec["blocks"] = {k: s.sym(f"ES_O_FGT_{k}_OAM", "race") for k in ("HUD", "FX", "PM", "CAR")}
        want_at = {16384: "quarter", 32768: "half", 49152: "three quarters"}
        state = dict(pushed=False, skip=False)

        def hook(_f, g):
            phase = g.race("US_PHASE")
            if phase < 2:
                return
            if not state["pushed"]:
                push_rival_beside(s, 1, side=30.0, back=8.0)
                state["pushed"] = True
            cars = g.cars()
            have = struct.unpack("<6H", s.m.read_bytes(W, cs, 12))
            row = dict(phase=phase, timer=g.race("US_TIMER"), cam=g.race("US_CAM_H"),
                       orb=g.race("US_ORB"), org=struct.unpack("<2H", s.m.read_bytes(W, org, 4)),
                       cars=cars, oam=s.oam(), have=have, pending=s.u16("ES_FGT_CD", "race", 0),
                       slot0=D.slot_tiles_vram(s, chr_words, 0, 8, 6),
                       slivers=D.dropped_sprite_pixels(s, chr_words), skip=state["skip"])
            state["skip"] = False
            rec["frames"].append(row)
            k = len(rec["frames"])
            if k % 3 == 0 and phase == 2:
                rec["floors"].append((k,) + floor_bad(s, track))
            if k == 12:
                rec["text"] = s.text_rows()
                rec["clock"] = struct.unpack("<3H", s.m.read_bytes(W, s.at("US_CLOCK", "race"), 6))
            for at, name in list(want_at.items()):
                if row["orb"] >= at:
                    del want_at[at]
                    # the state the picture will show, then the picture
                    cam = camera_of(row["cam"], row["org"])
                    s.m.advance(1)
                    img = s.screenshot(shots / f"orbit_{at}.png")
                    boxes = [(o["x"], o["y"] + 1, 32 if o["large"] else 16) for o in s.shown()]
                    rec["pictures"].append((name, cam, img, boxes))
                    state["skip"] = True

        place, _frames, _laps = s.g.drive(on_frame=hook)
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        rec["place"] = place
        rec["results"] = s.text_rows()
    assert rec["frames"], "the race never reached the flag"
    return rec


def orbit_frames(rec):
    return [r for r in rec["frames"] if r["phase"] == 2]


def test_the_camera_turns_once_round_the_car_eased_and_ends_behind_it(hold):
    fr = orbit_frames(hold)
    assert len(fr) >= G.ORBIT_HOLD - 8, f"the hold ran {len(fr)} frames"
    # ---- the offset the camera carries over the chase heading, unwrapped; its
    # step per race tick (the hold's timer counts the ticks: a frame of the
    # recording that took two — a screenshot's — is left out of the steps) ----
    total, prev, prev_t, steps = 0, 0, G.ORBIT_HOLD, {}
    for r in fr:
        d = (r["orb"] - prev) & 0xFFFF
        total += d
        assert d < 1024 * (prev_t - r["timer"]), "the camera jumped (more than 5.6 degrees a tick)"
        if prev_t - r["timer"] == 1:
            steps[G.ORBIT_HOLD - r["timer"]] = d
        prev, prev_t = r["orb"], r["timer"]
    assert total == 65536, f"the camera turned {total * 360 / 65536:.1f} degrees, not one turn"
    moving = sorted(t for t, d in steps.items() if d)
    first, last = moving[0], moving[-1]
    peak = max(steps.values())
    assert first >= 8, "the camera did not hold the chase view for the flag"
    c = (first + last) // 2
    mid = [steps[t] for t in range(c - 40, c + 40) if t in steps]
    steps = [steps.get(t, 0) for t in range(last + 1)]       # (a skipped tick reads 0)
    # eased: the first and the last quarter-second turn at under a fifth of
    # the speed of the middle; the middle is steady
    assert max(steps[first:first + 15]) * 5 < peak and max(steps[last - 14:last + 1]) * 5 < peak, \
        f"not eased: starts {steps[first:first + 15]}, ends {steps[last - 14:last + 1]}, peak {peak}"
    assert max(mid) - min(mid) <= 2, f"the middle of the turn is not steady: {sorted(set(mid))}"
    # ---- the camera heading itself: the chase heading turned by the offset --
    # (the chase heading follows the car's own: a quarter of the gap a tick)
    for r in fr:
        chase = wrap(r["cam"] - r["orb"] - r["cars"][0]["H"])
        assert abs(chase) < 2048, f"the camera is {chase} off its chase of the car"
    # ---- behind the car again before RESULTS ---------------------------------
    # (the chase heading itself: the race camera's quarter-gap ease onto the
    # car's heading, as on any racing frame)
    end = [r for r in fr if G.ORBIT_HOLD - r["timer"] > G.ORBIT_TO]
    assert len(end) >= 8
    assert all(r["orb"] == 0 for r in end), "the turn is not over before the results"
    assert all(abs(wrap(r["cam"] - r["cars"][0]["H"])) < 1024 for r in end), \
        f"not behind the car at the hand-over: {[wrap(r['cam'] - r['cars'][0]['H']) for r in end]}"
    assert fr[-1]["timer"] <= 1


def test_the_picture_is_the_floor_seen_from_the_side_and_the_front(hold):
    """Composited: the floor band of the screenshot at a quarter, a half and
    three quarters of the turn is the world through the race camera at the
    heading the race recorded — so the Mode 7 matrix, the HDMA tables and the
    streamed map all turned with it."""
    track = hold["track"]
    world = D.world_map(track)
    tiles = (D.ASSETS / "fgt_tiles.bin").read_bytes()[track * 16384:(track + 1) * 16384]
    pals = (D.ASSETS / "fgt_floor_pals.bin").read_bytes()[track * 160:(track + 1) * 160]
    cg = [0] * 48 + list(struct.unpack("<80H", pals)) + [0] * 128
    grad = (D.ASSETS / "fgt_sky_grad.bin").read_bytes()[track * 672:(track + 1) * 672]
    assert [p[0] for p in hold["pictures"]] == ["quarter", "half", "three quarters"]

    def colour(wx, wy, sy):
        wx, wy = int(wx) % WORLD, int(wy) % WORLD
        t = world[(wy >> 3) * 512 + (wx >> 3)]
        c = cg[tiles[t * 64 + (wy & 7) * 8 + (wx & 7)]]
        ch = [(c >> k) & 31 for k in (0, 5, 10)]
        ch = [min(31, v + (grad[p * 224 + sy] & 31)) for p, v in enumerate(ch)]
        return tuple((v << 3) | (v >> 2) for v in ch)

    for name, cam, img, boxes in hold["pictures"]:
        total = hits = 0
        misses = []
        for sy in range(G.SEAM + 6, 224, 3):
            for sx in range(2, 256, 5):
                if any(bx <= sx < bx + n and by <= sy < by + n for bx, by, n in boxes):
                    continue
                want = {colour(*D.ground(cam, sx + dx, sy + dy), sy)
                        for dx in (-1, 0, 1) for dy in (-1, -0.5, 0, 0.5, 1)}
                got = img.getpixel((sx, sy))
                total += 1
                if any(max(abs(a - b) for a, b in zip(got, w)) <= 8 for w in want):
                    hits += 1
                elif len(misses) < 6:
                    misses.append(((sx, sy), got, sorted(want)[:3]))
        assert total > 1000
        assert hits / total > 0.97, f"{name}: only {hits}/{total} floor pixels are the world's; e.g. {misses}"


def test_the_floor_is_the_world_through_the_whole_orbit(hold):
    fl = hold["floors"]
    assert len(fl) >= 100, f"only {len(fl)} checks"
    bad = [(k, b, n) for k, b, n in fl if b]
    assert not bad, f"{len(bad)} of {len(fl)} checks found tiles in VRAM that are not the world's: {bad[:5]}"


def test_the_players_car_is_drawn_from_the_angle_the_camera_sees_it_at(hold):
    model = hold["model"]
    fr = hold["frames"]
    with Session() as s:                                  # (the ROM image and its map)
        rom = {}

        def frame(fid):
            key = fid & 0xFF7F                          # (the flip is OAM's)
            if key not in rom:
                rom[key] = D.car_frame_rom(s, model, key >> 8, key & 0x7F)
            return rom[key]

        seen, off = set(), []
        for a, b in zip(fr, fr[1:]):
            if a["phase"] != 2 or b["skip"]:
                continue
            # the frame the slot holds after this frame's tick (an upload it
            # staged lands in the next VBlank): what the next frame's OAM draws
            # and its VRAM holds
            fid = a["have"][0]
            assert fid >> 8 == 0, "the player's car left tier 0"
            assert b["slot0"] == frame(fid), f"slot 0 in VRAM does not hold its frame {fid:#06x}"
            got = frame_angle(fid)
            want = angle_of(a["cars"][0]["H"] - a["cam"])
            err = min((got - want) % 64, (want - got) % 64)
            off.append(err)
            seen.add(got)
            # its sprites: tier 0's 64 x 48 box, the ground point on the car line,
            # flipped exactly when the frame is
            spr = [o for o in b["oam"][hold["blocks"]["CAR"]["start"]:][:36] if o["y"] < 224 and o["pal"] == 0]
            assert spr, "the player's car is not on the picture"
            assert {o["hflip"] for o in spr} == {bool(fid & 0x80)}
        assert max(off) <= 1.5, f"the car's frame lagged the camera by {max(off):.1f} of 64 angles"
        assert sum(1 for e in off if e > 1.0) * 20 < len(off), "the car's frame is often a step behind"
        assert len(seen) == 64, f"the orbit showed {len(seen)} of the 64 angles: missing {sorted(set(range(64)) - seen)}"


def test_every_sprite_is_in_its_block_and_no_scanline_drops_a_pixel(hold):
    b = hold["blocks"]
    rng = {k: range(v["start"], v["start"] + v["size"]) for k, v in b.items()}
    for i, r in enumerate(hold["frames"]):
        worst, lost = r["slivers"]
        assert lost == 0, f"frame {i} of the hold: {lost} opaque sprite pixels dropped ({worst} slivers)"
        for o in r["oam"]:
            if o["y"] >= 224:
                continue
            where = [k for k, v in rng.items() if o["i"] in v]
            assert where, f"frame {i}: OAM {o['i']} is on the picture outside every block"
            if where[0] == "CAR":
                assert o["pal"] < 6, f"frame {i}: a car sprite in palette {o['pal']}"
            else:
                assert o["pal"] >= 6, f"frame {i}: OAM {o['i']} ({where[0]}) in a car's palette"
            assert where[0] != "PM", "the pause panel is up"


def test_no_rival_inside_the_cull_box_is_drawn(hold):
    """While the orbit runs, a rival within ORBIT_CULL texels of the player's
    car on both axes is not in OAM. Rival 1 was put 30 texels beside the car
    at the flag: it must have been there, and where the camera would have
    drawn it, on enough frames for this to mean something."""
    fr = hold["frames"]
    r_in = G.ORBIT_CULL - 6                    # (a car moves a few texels a frame)
    inside = would_show = 0
    for a, b in zip(fr, fr[1:]):
        if a["phase"] != 2 or b["skip"]:
            continue
        p = a["cars"][0]
        cam = camera_of(a["cam"], a["org"])
        for n in range(1, 6):
            c = a["cars"][n]
            dx = ((c["X"] - p["X"] + 2048) % WORLD) - 2048
            dy = ((c["Y"] - p["Y"] + 2048) % WORLD) - 2048
            if max(abs(dx), abs(dy)) >= r_in:
                continue
            inside += 1
            drawn = [o["i"] for o in b["oam"] if o["y"] < 224 and o["pal"] == n
                     and o["i"] in range(hold["blocks"]["CAR"]["start"], hold["blocks"]["CAR"]["start"] + 36)]
            assert not drawn, f"rival {n}, {max(abs(dx), abs(dy))} texels from the player's car, is drawn"
            # where a camera without the cull would put it: ahead and inside the lens
            wx, wy = p["X"] + dx - cam[0], p["Y"] + dy - cam[1]
            v = ((wx + 2048) % WORLD - 2048) * cam[2][0] + ((wy + 2048) % WORLD - 2048) * cam[2][1]
            u = ((wx + 2048) % WORLD - 2048) * cam[3][0] + ((wy + 2048) % WORLD - 2048) * cam[3][1]
            if v > 40 and abs(u) * G.FOCAL / v < 120:
                would_show += 1
    assert inside >= 30 and would_show >= 10, \
        f"the cull was hardly exercised: {inside} rival-frames inside the box, {would_show} in the lens"


def test_the_hud_keeps_the_place_the_lap_and_the_time(hold):
    fr = orbit_frames(hold)
    hud = hold["blocks"]["HUD"]["start"]
    for r in fr[12:]:
        up = {o["i"] - hud for o in r["oam"][hud:hud + 24] if o["y"] < 224}
        assert up and up <= set(range(8)), f"HUD sprites up during the orbit: {sorted(up)}"
        assert {6, 7} <= up, "the position badge is not up"
        assert up & set(range(6)), "the FINISH banner is not up"
    rows = hold["text"]
    fr_, sec, mn = hold["clock"]
    assert f"LAP " in rows[1] and f"{mn}'{sec:02d}\"{fr_ * 5 // 3:02d}" in rows[1], rows[1]
    assert rows[2][20:32].strip() == "", f"the gear / unit are still up: {rows[2]!r}"
    for r in range(3, 9):
        assert rows[r][25:31].strip() == "", f"the minimap is still on row {r}: {rows[r]!r}"
    assert "RESULTS" in hold["results"][2]


# =============================================================================
# the result is the race's, orbit or not
# =============================================================================
KEYS = ("X", "Y", "FX", "FY", "H", "SPD", "LAP", "PLACE", "WP")


def record(orbx: bool) -> dict:
    out = dict(frames=[], orb=set())
    with Session() as s:
        one_lap(s, orbx=orbx)

        def hook(_f, g):
            out["frames"].append((g.race("US_TICKS"), g.race("US_PLACE"), g.race("US_DONE"),
                                  struct.unpack("<3H", s.m.read_bytes(W, s.at("US_CLOCK", "race"), 6)),
                                  tuple(tuple(c[k] for k in KEYS) for c in g.cars())))
            out["orb"].add(g.race("US_ORB"))

        out["place"], _f, _l = s.g.drive(on_frame=hook)
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        rows = s.text_rows()
        out["results"] = rows[2] + "\n" + "\n".join(rows[21:27])
        out["credits"] = s.g.credits()
    return out


def test_the_result_is_the_same_with_and_without_the_orbit():
    a, b = record(orbx=False), record(orbx=True)
    assert len(a["orb"]) > 100 and b["orb"] == {0}, "the switch did not switch the orbit"
    assert len(a["frames"]) == len(b["frames"]), (len(a["frames"]), len(b["frames"]))
    for i, (x, y) in enumerate(zip(a["frames"], b["frames"])):
        assert x == y, f"frame {i}: the race differs with the orbit ({x[:4]} / {y[:4]})"
    # every car's finishing tick, from the record
    fin = {}
    for t, _p, _d, _c, cars in a["frames"]:
        for n, c in enumerate(cars):
            if c[KEYS.index("PLACE")] and n not in fin:
                fin[n] = (t, c[KEYS.index("PLACE")])
    assert 0 in fin, "the player never finished"
    assert a["place"] == b["place"] and a["results"] == b["results"] and a["credits"] == b["credits"]
    print(f"\nplace {a['place']}; finishing (tick, place) per car with and without the orbit: {fin}")
    print(a["results"])


def test_the_result_is_the_same_with_and_without_the_orbit_on_pal_tick_by_tick():
    """(int22, the int21 audit-1 L-6) The same race on a PAL console
    (tests/fgt_orbit_probe.py, its own process: SF_REGION=pal), compared by
    RACE TICK, not by frame: on PAL a frame may run two ticks and the orbit's
    dearer hold may change which frames do. Every tick both runs ended a
    frame on — at least nine in ten of each run's — holds the same cars,
    place, US_DONE and clock; some frames ran two ticks (the PAL path was
    driven); RESULTS' text, the place and the credits are the same."""
    import json
    import os
    import subprocess
    r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_orbit_probe.py")], cwd=SUPERFORGE,
                       env=dict(os.environ, SF_REGION="pal"), capture_output=True, text=True, timeout=1800)
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTORB ")]
    assert r.returncode == 0 and line, f"the probe failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    out = json.loads(line[-1][7:])
    a, b = out["with"], out["without"]
    assert a["pal"] == 1 and b["pal"] == 1, "not a PAL console"
    assert a["orb"] > 80 and b["orb"] == 0, f"the switch did not switch the orbit ({a['orb']}, {b['orb']})"
    assert a["two"] > 0 and b["two"] > 0, "no two-tick frame: the PAL path was not driven"
    common = sorted(set(a["ticks"]) & set(b["ticks"]), key=int)
    assert len(common) >= 0.9 * max(len(a["ticks"]), len(b["ticks"])), \
        (len(common), len(a["ticks"]), len(b["ticks"]))
    bad = [t for t in common if a["ticks"][t] != b["ticks"][t]]
    assert not bad, f"tick {bad[0]}: the race differs with the orbit ({a['ticks'][bad[0]][:3]} / " \
                    f"{b['ticks'][bad[0]][:3]}; {len(bad)} ticks)"
    assert a["place"] == b["place"] and a["results"] == b["results"] and a["credits"] == b["credits"]
    print(f"\nPAL: {len(common)} ticks in common ({a['two']} / {b['two']} two-tick frames); place {a['place']}")


# =============================================================================
# START, and the races that never see the flag
# =============================================================================
def test_start_skips_the_orbit_straight_to_the_results():
    with Session() as s:
        one_lap(s)
        seen = dict(flag=None, left=None, place=None, clock=None)

        def hook(f, g):
            if g.race("US_PHASE") == 2 and seen["flag"] is None:
                seen["flag"] = f
                seen["place"] = g.race("US_PLACE")
                seen["clock"] = struct.unpack("<3H", s.m.read_bytes(W, s.at("US_CLOCK", "race"), 6))
            if seen["flag"] is not None and f == seen["flag"] + 90:
                assert g.race("US_ORB") != 0, "the orbit was not running"
                s.m.advance(1, pad1={"start": True})
                for k in range(4):
                    if s.u8("ES_SM_CTL", None, 2):
                        seen["left"] = k
                        break
                    s.m.advance(1)

        place, frames, _l = s.g.drive(on_frame=hook)
        assert seen["left"] is not None, "START did not leave the race"
        assert frames - seen["flag"] < 120, "the hold ran on after START"
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        assert s.u8("US_PAGE") == PM.MP_RESULTS, "not RESULTS"
        assert place == seen["place"]
        rows = s.text_rows()
        detail = "\n".join(rows[21:27])
        fr, sec, mn = seen["clock"]
        assert f"{mn}'{sec:02d}\"{fr * 5 // 3:02d}" in detail, detail
        assert f"YOU FINISHED {['1ST', '2ND', '3RD', '4TH', '5TH', '6TH'][place - 1]}" in detail


def watch_no_orbit(s: Session, frames: int):
    """`frames` frames of a race being left: in the race scene the flag never
    falls (the player's place stays 0 — phase 4 is the scene's own "leaving",
    asked by the pause menu as by the flag), the orbit never runs, the
    camera keeps to its chase of the car, and the HUD keeps its speed
    digits' and rev bar's sprites (OAM 8..16)."""
    seen = rev = 0
    for _ in range(frames):
        s.m.advance(1)
        if s.g.scene() != D.SCENE_RACE or s.u8("ES_SM_CTL", None, 2) == 0 and s.g.race("US_PHASE") < 2:
            continue
        seen += 1
        assert s.g.cars()[0]["PLACE"] == 0 and s.g.race("US_ORB") == 0
        assert abs(wrap(s.g.race("US_CAM_H") - s.g.cars()[0]["H"])) < 8192
        hud = s.at("ES_O_FGT_HUD_OAM", "race")
        rev += any(o["y"] < 224 for o in s.oam()[hud + 11:hud + 17])
    assert seen, "the race was not seen leaving"
    assert rev, "the rev bar went as the race was left (the orbit's HUD)"


def test_a_race_left_before_the_flag_never_orbits():
    # ---- RESTART RACE, then EXIT TO MENU, from the pause menu ----------------
    with Session() as s:
        D.on_grid(s, event=EVENT, credits=1000, prog=0)
        D.to_green(s)
        s.m.advance(240, pad1={"b": True})
        PM.open_menu(s)
        PM.choose(s, 1)
        watch_no_orbit(s, 60)
        PM.wait_grid(s)
        PM.at_timer(s, 150)                    # (paused on the grid: the countdown's
        PM.open_menu(s)                        # timer is not the hold's)
        PM.choose(s, 2)
        watch_no_orbit(s, 90)
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        assert s.u8("US_PAGE") == PM.MP_EVENTS
    # ---- a DEBUG session's race, left from the pause menu --------------------
    code = ["left", "up", "down", "right", "up", "down", "right", "up", "l", "r"]
    with Session() as s:
        s.g.pass_intro()
        s.m.advance(90)
        for b in code:
            s.g.tap(b, settle=3)
        s.m.advance(20)
        assert s.u8("US_CODE") == 1
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        s.g.buy_car(0)
        s.g.enter_event(5)
        D.to_green(s)
        s.m.advance(120, pad1={"b": True})
        PM.open_menu(s)
        PM.choose(s, 2)
        watch_no_orbit(s, 90)
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        assert s.u8("US_PAGE") == PM.MP_EVENTS
