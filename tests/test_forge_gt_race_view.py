"""forge_gt (SUPERFORGE GT) — what the race puts on the screen.

runtime: ~1.5 min.

Every claim here is about the PICTURE, so every assertion reads an output
region and compares it with something the engine did not compute:

  floor      the Mode 7 tilemap IN VRAM against the track's world file, for
             every tile the camera can see — on the grid, after driving
             forward, after turning round and driving back, and standing
             still (the streaming state cycle: forward, reverse, idle)
  picture    SCREENSHOT pixels of the floor band against a model built from
             `tools/fgt/geometry.py` (the camera), the world file, the tile
             set, the palette IN CGRAM and the theme's haze gradient — the
             composited result of Mode 7 + HDMA matrix + colour math
  sky        BG2 tiles in VRAM against the sky converter's file; the
             panorama's measured shift in the screenshot against the heading
             change (camera d: every row under the HUD is the near layer)
  cars       OAM boxes per car (palette n is car n) against the pinhole
             projection of the cars' world positions; the OBJ slot's tiles
             against the frame in the ROM image; CGRAM against the palette
             blob
  HUD        the text surface in VRAM; OAM tiles for the badge, the speed,
             the rev bar, the lights and the map dots; the patched tiles in
             VRAM against the interface converter's sheet

The model side never reads the engine's intermediate results (screen x/y,
tier, pose): it starts from world positions and the camera heading — the
race's STATE — and derives where things must appear.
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
from fgt_drive import G, Session  # noqa: E402
import play  # noqa: E402
from fgt_drive import assert_floor_matches_world, camera, ground, world_map  # noqa: E402

WORLD = 4096
NONE = 0xFFFF


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def race(s: Session, event=0, model=0, parts=0, settle=40, mph=None):
    """New career -> a car in the garage -> on the grid of `event`. `mph`:
    the career's unit (None: a new career's own, mph on the NTSC console the
    emulator runs as — units seat)."""
    s.g.boot_to_home()
    s.g.poke_career(credits=50000, model=model, parts=parts, prog=11)
    if mph is not None:
        s.g.set_options(mph=mph)
    s.g.enter_event(event, settle=settle)
    assert s.g.scene() == D.SCENE_RACE


def stop(s: Session):
    """Brake to a standstill and let the camera settle behind the car, so the
    picture, OAM and the race's state all describe the same instant (the PPU
    shows the state of a frame ago while anything moves)."""
    for _ in range(600):
        s.m.advance(1, pad1={"y": True})
        c = s.g.cars()[0]
        if c["SPD"] == 0 and s.g.race("US_CAM_H") == c["H"]:
            break
    else:
        raise AssertionError("the car never came to rest")
    s.m.advance(4)


def to_green(s: Session, pad=None):
    while s.g.race("US_PHASE") == 0:
        s.m.advance(1, pad1=pad or {})


# =============================================================================
# the floor
# =============================================================================
def drive_leg(s: Session, frames: int, pad: dict):
    """Hold `pad` for `frames`. The car is driven blind here and may end up
    held against a barrier, where the kernel's rescue moves it — up to
    hundreds of texels at once. The Mode 7 map follows the camera at two rows
    and two columns a frame, after a wait and a half-pace start (docs/fgt/
    design.md, known limits), so after a jump of N tiles it is owed N / 2 + 6
    frames: N / 2 + 8 are given here, counted from the rescue, before the
    caller reads the map."""
    owed = 0
    for _ in range(frames):
        b = s.g.cars()[0]
        s.m.advance(1, pad1=pad)
        c = s.g.cars()[0]
        owed = max(0, owed - 1)
        if s.g.race("US_EV") & (1 << 9):
            jump = max(abs(((c[k] - b[k] + 2048) % WORLD) - 2048) for k in ("X", "Y"))
            owed = jump // 16 + 8
    if owed:
        s.m.advance(owed, pad1=pad)


def test_the_mode7_map_is_the_world_through_a_forward_reverse_idle_cycle():
    """Streaming, read where it lands: every visible tile of the VRAM map is
    the world file's tile. Forward for a third of a lap, turned right round,
    back the way it came (re-entering tiles it left), and at rest."""
    with Session() as s:
        race(s, event=0)
        track = s.u8("US_TRACK")
        n0 = assert_floor_matches_world(s, track, "on the grid")
        assert n0 > 1000, "the visible set is implausibly small"
        to_green(s)
        start = (s.g.cars()[0]["X"], s.g.cars()[0]["Y"])
        # ---- forward, checking as it goes -----------------------------------
        seen_origins = set()
        for leg in range(8):
            drive_leg(s, 110, {"b": True})
            assert_floor_matches_world(s, track, f"forward leg {leg}")
            c = s.g.cars()[0]
            seen_origins.add((c["X"] >> 6, c["Y"] >> 6))
        far = s.g.cars()[0]
        travelled = math.hypot(((far["X"] - start[0] + 2048) % WORLD) - 2048,
                               ((far["Y"] - start[1] + 2048) % WORLD) - 2048)
        assert travelled > 600, f"the car only got {travelled:.0f} texels from the grid"
        # ---- turn right round on the spot, then drive back -------------------
        s.m.advance(60, pad1={"y": True})
        for _ in range(400):
            s.m.advance(1, pad1={"left": True, "b": True} if s.g.cars()[0]["SPD"] < 200
                        else {"left": True})
            h0 = far["H"]
            if ((s.g.cars()[0]["H"] - h0) & 0xFFFF) in range(0x7C00, 0x8400):
                break
        assert_floor_matches_world(s, track, "after turning round")
        for leg in range(6):
            drive_leg(s, 100, {"b": True})
            assert_floor_matches_world(s, track, f"reverse leg {leg}")
        # ---- idle ------------------------------------------------------------
        s.m.advance(90, pad1={"y": True})
        s.m.advance(30)
        assert s.g.cars()[0]["SPD"] == 0
        assert_floor_matches_world(s, track, "standing still")


@pytest.mark.parametrize("event", [0, 3, 5])
def test_the_floor_band_of_the_screenshot_is_the_world_seen_through_the_camera(event, tmp_path):
    """Composited verification: sample the floor band of the rendered frame
    and require each pixel to be the colour the world has there — world tile
    -> tile pixel -> CGRAM -> plus the theme's haze for that scanline —
    allowing the matrix's rounding one texel either way. Sprites are masked
    out by their OAM boxes."""
    with Session() as s:
        race(s, event=event)
        track = s.u8("US_TRACK")
        to_green(s)
        s.m.advance(240, pad1={"b": True})     # out on the circuit, turning
        s.m.advance(25, pad1={"b": True, "right": True})
        stop(s)
        img = s.screenshot(tmp_path / f"floor_{event}.png")
        cam = camera(s)
        world = world_map(track)
        tiles = (D.ASSETS / "fgt_tiles.bin").read_bytes()[track * 16384:(track + 1) * 16384]
        cg = s.cgram()
        grad = (D.ASSETS / "fgt_sky_grad.bin").read_bytes()[track * 672:(track + 1) * 672]
        boxes = [(o["x"], o["y"] + 1, 32 if o["large"] else 16) for o in s.shown()]

        def colour(wx, wy, sy):
            wx, wy = int(wx) % WORLD, int(wy) % WORLD
            t = world[(wy >> 3) * 512 + (wx >> 3)]
            c = cg[tiles[t * 64 + (wy & 7) * 8 + (wx & 7)]]
            ch = [(c >> k) & 31 for k in (0, 5, 10)]
            ch = [min(31, v + (grad[p * 224 + sy] & 31)) for p, v in enumerate(ch)]
            return tuple((v << 3) | (v >> 2) for v in ch)

        total = hits = 0
        misses = []
        for sy in range(G.SEAM + 6, 224, 3):
            for sx in range(2, 256, 5):
                if any(bx <= sx < bx + n and by <= sy < by + n for bx, by, n in boxes):
                    continue
                # the texel the model puts here, or the one a pixel away: the
                # matrix is 8.8 and the pose a rounded heading
                want = {colour(*ground(cam, sx + dx, sy + dy), sy)
                        for dx in (-1, 0, 1) for dy in (-1, -0.5, 0, 0.5, 1)}
                got = img.getpixel((sx, sy))
                total += 1
                if any(max(abs(a - b) for a, b in zip(got, w)) <= 8 for w in want):
                    hits += 1
                elif len(misses) < 6:
                    misses.append(((sx, sy), got, sorted(want)[:3]))
        assert total > 1200
        assert hits / total > 0.97, (f"only {hits}/{total} floor pixels are the world's "
                                     f"colour through this camera; e.g. {misses}")
        # and it is a picture of something: road and verge are both in view
        surf = (D.ASSETS / "fgt_surfaces.bin").read_bytes()[track * 256:(track + 1) * 256]
        kinds = {surf[world[(int(wy) % WORLD >> 3) * 512 + (int(wx) % WORLD >> 3)]]
                 for sy in range(120, 224, 8) for sx in range(0, 256, 16)
                 for wx, wy in [ground(cam, sx, sy)]}
        assert 0 in kinds and len(kinds) >= 2, f"surfaces in view: {kinds}"


@pytest.mark.parametrize("event", [0, 1, 2, 3, 4, 5])
def test_floor_palette_and_tiles_reach_the_ppu(event):
    """Audit-1 finding 11: the composited floor test takes its colours from
    CGRAM, so a wrong palette could not fail it. This is the destination
    test: CGRAM 48..127 and the Mode 7 tiles in VRAM against the track
    converter's files, on every circuit."""
    with Session() as s:
        race(s, event=event)
        track = s.u8("US_TRACK")
        pals = (D.ASSETS / "fgt_floor_pals.bin").read_bytes()[track * 160:(track + 1) * 160]
        assert s.cgram(48, 80) == struct.unpack("<80H", pals), \
            f"track {track}: the floor's 80 colours in CGRAM are not the converter's"
        tiles = (D.ASSETS / "fgt_tiles.bin").read_bytes()[track * 16384:(track + 1) * 16384]
        m7 = s.vram(s.at("ES_V_FGT_M7", "race"), 128 * 128 * 2)
        assert m7[1::2] == tiles, f"track {track}: the Mode 7 tiles in VRAM are not the converter's"
        assert len(set(struct.unpack("<80H", pals))) > 12


def test_the_floor_under_the_players_car_is_the_ground_the_car_stands_on():
    """Audit-1 finding 12: nothing tied the sprite layer to the floor layer —
    with the Mode 7 origin 19 texels off, every picture test passed while the
    road slid under the cars. The player's car is drawn at (128, CAR_LINE);
    the floor texel the camera puts there must be the car's own position, at
    rest on the grid and wherever it is stopped."""
    with Session() as s:
        race(s, event=1)
        def check(where):
            c = s.g.cars()[0]
            gx, gy = ground(camera(s), 127.5, G.CAR_LINE - 0.5)
            dx = ((gx - c["X"] - c["FX"] / 256 + 2048) % WORLD) - 2048
            dy = ((gy - c["Y"] - c["FY"] / 256 + 2048) % WORLD) - 2048
            # the pose is a heading rounded down to 1/512 turn: at the car's
            # 19 texels from the pivot that is under a quarter texel
            assert abs(dx) <= 1.5 and abs(dy) <= 1.5, \
                f"{where}: the floor under the car is ({dx:+.1f}, {dy:+.1f}) texels from the car"
        check("on the grid")
        to_green(s)
        for leg, pad in enumerate(({"b": True}, {"b": True, "right": True},
                                   {"b": True, "left": True}, {"b": True})):
            s.m.advance(150, pad1=pad)
            stop(s)
            check(f"stop {leg}")


def test_each_rival_is_drawn_from_the_angle_it_is_seen_at():
    """Audit-1 finding 13: with every rival on half the screen drawn from
    astern whatever its heading, every picture test passed. The frame a car's
    slot holds (tier | flip | angle) must be the view of that car from where
    the camera is: its heading, less the camera's, less the bearing of the
    screen column it stands in — to the nearest of the 64 rendered angles."""
    with Session() as s:
        race(s, event=3)                         # right-angle corners: every angle
        to_green(s)
        checked, angles, flips = 0, set(), set()
        cs = s.at("ES_FGT_CS", "race")
        for f in range(900):
            s.m.advance(1, pad1={"b": True} if f % 3 else {"b": True, "right": f < 60})
            if f % 3:
                continue
            cars = s.g.cars()
            h = s.g.race("US_CAM_H")
            f_, r_ = (math.sin(h / 65536 * 2 * math.pi), -math.cos(h / 65536 * 2 * math.pi)), \
                     (math.cos(h / 65536 * 2 * math.pi), math.sin(h / 65536 * 2 * math.pi))
            have = struct.unpack("<6H", s.m.read_bytes(D.W, cs, 12))
            want = struct.unpack("<6H", s.m.read_bytes(D.W, cs + 12, 12))
            p = cars[0]
            for n in range(1, 6):
                if want[n] == NONE or have[n] != want[n]:
                    continue                     # not in view, or its frame is still queued
                c = cars[n]
                dx = ((c["X"] - p["X"] + 2048) % WORLD) - 2048 + (c["FX"] - p["FX"]) / 256.0
                dy = ((c["Y"] - p["Y"] + 2048) % WORLD) - 2048 + (c["FY"] - p["FY"]) / 256.0
                v = dx * f_[0] + dy * f_[1] + G.CAR_FWD
                u = dx * r_[0] + dy * r_[1]
                if v < 45:
                    continue
                bearing = math.atan2(u, v) / (2 * math.pi) * 65536
                rel = (c["H"] - h - bearing) % 65536
                idx = rel / 1024.0                               # of 64
                got = have[n] & 0x3F             # (0x40: a SPARRA RS's frame set)
                got64 = (64 - got) % 64 if have[n] & 0x80 else got
                err = min((got64 - idx) % 64, (idx - got64) % 64)
                assert err <= 1.0, (f"car {n}: heading {c['H']}, camera {h}, bearing "
                                    f"{bearing:.0f} -> angle {idx:.1f} of 64; its slot holds {got64}")
                checked += 1
                angles.add(got64)
                flips.add(bool(have[n] & 0x80))
        assert checked > 300, f"only {checked} views were checked"
        assert len(angles) >= 5 and flips == {False, True}, f"angles seen: {sorted(angles)}"


def test_the_race_fades_in_on_the_grid_it_will_start_from(tmp_path):
    """Audit-1 findings 4 and 22. The scene does not tick while it fades in;
    it used to fade in with the floor facing north, no cars and a blank HUD,
    then snap. During the fade the PPU must already hold what it holds once
    the fade is over: the same sprites, the same text, the same pose — and
    the faded picture must be the final picture, dimmer."""
    for event in (0, 3):
        with Session() as s:
            race(s, event=event, settle=1)
            for _ in range(60):                  # the fade begins once the scene
                if s.m.read_bytes(D.W, s.at("ES_FADE_CTL"), 1)[0]:   # is armed
                    break
                s.m.advance(1)
            s.m.advance(3)                       # a few frames into the fade
            fade_level = s.m.read_bytes(D.W, s.at("ES_FADE_CTL"), 1)[0]
            assert 0 < fade_level < 15, f"not mid-fade (level {fade_level})"
            assert s.g.race("US_FRAMES") == 0, "the scene is already ticking"
            oam_fade = [(o["i"], o["x"], o["y"], o["tile"], o["pal"], o["large"]) for o in s.shown()]
            text_fade = s.text_rows()
            dim = s.screenshot(tmp_path / f"fade_{event}.png")
            assert_floor_matches_world(s, s.u8("US_TRACK"), "during the fade-in")
            lo = s.at("ES_O_FGT_CAR_OAM", "race")
            cars_drawn = {o["pal"] for o in s.shown(lo, lo + 36)}
            assert cars_drawn == {0, 1, 2, 3, 4, 5}, f"cars drawn during the fade: {cars_drawn}"
            assert "LAP 1/" in text_fade[1] and "0'00\"00" in text_fade[1] and "/6" in text_fade[1]
            # (at the first levels of the ramp the picture has a handful of
            # shades: compare a frame from later in the fade, still unticked)
            while s.m.read_bytes(D.W, s.at("ES_FADE_CTL"), 1)[0] < 10:
                s.m.advance(1)
            assert s.g.race("US_FRAMES") == 0
            dim = s.screenshot(tmp_path / f"fade_{event}.png")
            while s.g.race("US_FRAMES") < 2:
                s.m.advance(1)
            full = s.screenshot(tmp_path / f"full_{event}.png")
            now = [(o["i"], o["x"], o["y"], o["tile"], o["pal"], o["large"]) for o in s.shown()]
            assert now == oam_fade, "the sprites changed when the fade ended"
            assert s.text_rows() == text_fade, "the text changed when the fade ended"
            # the dim frame is the full frame scaled: compare brightness-normalised
            pts = [(x, y) for y in range(8, 224, 6) for x in range(4, 256, 6)]
            a = [sum(dim.getpixel(p)) for p in pts]
            b = [sum(full.getpixel(p)) for p in pts]
            ma, mb = sum(a) / len(a), sum(b) / len(b)
            cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
            va = sum((x - ma) ** 2 for x in a) ** 0.5
            vb = sum((y - mb) ** 2 for y in b) ** 0.5
            assert cov / (va * vb) > 0.97, \
                f"event {event}: the faded picture is not the picture it fades in to ({cov / (va * vb):.3f})"


def test_the_corner_arrow_stays_up_through_a_change_of_grade():
    """Audit-3 A3: when the corner ahead changed grade the arrow blinked off
    for the frame its new tiles were on their way (the same hide the badge
    had). Over a lap and a half of the scripted driver on PINE RIDGE the
    arrow comes and goes with the corners many times, and is never off the
    screen for a gap shorter than six frames."""
    with Session() as s:
        race(s, event=1, model=2)
        path = s.g.load_path(s.u8("US_TRACK"))
        n = len(path)
        to_green(s)
        up = []
        for f in range(3600):
            c = s.g.cars()[0]
            tx, ty = D.play.aim(path, c["WP"] + 3, c)
            pad = D.steer_to(c, tx, ty)
            adv = path[(c["WP"] + 1) % n][3] * 8 * c["AISPD"] / 128.0
            if c["SPD"] > adv + 40:
                pad["y"] = True
            elif c["SPD"] < adv:
                pad["b"] = True
            s.m.advance(1, pad1=pad)
            up.append(s.oam()[17]["y"] < 224)
        gaps, i = [], 0
        while i < len(up):
            if not up[i]:
                j = i
                while j < len(up) and not up[j]:
                    j += 1
                if 0 < i and j < len(up):
                    gaps.append(j - i)
                i = j
            else:
                i += 1
        assert len(gaps) >= 6, f"the arrow only went off {len(gaps)} times in a lap and a half"
        assert min(gaps) >= 6, f"the arrow blinked: off for {sorted(gaps)[:5]} frames"


def badge_shown(s: Session, robj, hud, sheet):
    """The place the badge shows (from the tiles in its cell), or None."""
    if not [o for o in s.oam()[6:8] if o["y"] < 224]:
        return None
    cell = D.slot_tiles_vram(s, s.at("ES_V_FGT_OBJ_CHR", "race"), robj["FGT_ROBJ_BADGE"], 4, 2)
    for n in range(1, 7):
        t = hud[f"FGT_HUD_POS_{n}"]
        if cell == sheet[t * 32:(t + 4) * 32] + sheet[(t + 16) * 32:(t + 20) * 32]:
            return n
    raise AssertionError("the badge shows tiles that are no place of the sheet")


@pytest.mark.parametrize("event", [0, 2])
def test_the_badge_is_the_running_order_measured_along_the_circuit(event):
    """Audit-1 finding 7 and audit-2 N3. The badge was only ever checked
    against the engine's own answer; then against an order that still began
    from the engine's lap and waypoint; and it flickered in a pack. Here the
    order is the test's own, from positions alone: each car's nearest point
    of the circuit's line is FOLLOWED from the grid (a search round where it
    was last frame; a wrap past the last point is a lap), and its distance
    round the circuit is laps x length + the arc to its projection.

    Whenever the player is clear of every rival the badge must be that order
    — parked on the grid, through the start, and in the pack. "Clear" is
    forty texels, under three car lengths: one car's place along its stretch
    is measured each tick (so a measure can be six ticks, 37 texels, old),
    and the badge follows the count through a tally of twelve.

    The badge must be READABLE: always on screen once the race is on, never
    changing more than four times in any second (it changed 34 times in one,
    in a pack, and was blank for 7 % of a race), and never changing and
    changing BACK within twelve frames (audit-4 B1: a tally that weighted a
    count by its distance hopped between places two apart, 5-3-5-3, while two
    rivals ran level with the player).

    The driving is audit-3's: ten seconds of the scripted driver, ten at 55 %
    of its pace, over and over — so the field passes the player and is passed
    again, and the player spends its time IN the pack, where every one of
    those failures lived.

    And it must not go STALE (audit-3 A1: a filter that waited for twelve
    agreeing counts in a row sat on an old place for over four seconds in a
    pack, two places out). Counting only rivals within ONE car length
    (sixteen texels) as level with the player, the badge is never outside
    what the rest allow for longer than half a second (that filter: 1.5 s);
    and with no tolerance at all it is never two places out for longer than
    a second (a quick car sweeping past a clump: the count itself is a few
    ticks behind there). Two cars side by side within a length can keep the
    badge on either of their places for as long as they stay there — that is
    the flicker it exists to hide."""
    robj = D.equates(D.GEN / "fgt_tracks.inc")
    hud = D.equates(D.ASSETS / "fgt_hud_obj.inc")
    sheet = (D.ASSETS / "fgt_hud_obj.bin").read_bytes()
    clear = 40
    with Session() as s:
        race(s, event=event, model=5)            # quick enough to come through the field
        path = s.g.load_path(s.u8("US_TRACK"))
        n = len(path)
        pts = [(p[0], p[1]) for p in path]

        def d2(i, c):
            dx = ((c["X"] - pts[i % n][0] + 2048) % WORLD) - 2048
            dy = ((c["Y"] - pts[i % n][1] + 2048) % WORLD) - 2048
            return dx * dx + dy * dy
        seg = [math.hypot(((pts[(i + 1) % n][0] - pts[i][0] + 2048) % WORLD) - 2048,
                          ((pts[(i + 1) % n][1] - pts[i][1] + 2048) % WORLD) - 2048)
               for i in range(n)]
        arc = [0.0]
        for d in seg[:-1]:
            arc.append(arc[-1] + d)
        length = sum(seg)
        # each car's own nearest point of the line, followed from the grid
        cars0 = s.g.cars()
        near = [min(range(n), key=lambda i: d2(i, c)) for c in cars0]
        # (the grid straddles the end of the line: a car whose nearest point is
        # already one of the first is a lap's length on from one still at the last)
        laps = [1 if i < n // 2 else 0 for i in near]

        def follow(cars):
            for k, c in enumerate(cars):
                best = min(range(near[k] - 8, near[k] + 9), key=lambda i: d2(i, c))
                if best >= n:
                    laps[k] += 1
                elif best < 0:
                    laps[k] -= 1
                near[k] = best % n

        def along(k, c):
            """laps x length + the arc to the car's projection on the nearer of
            the two segments that meet at its nearest point."""
            best = None
            for i in (near[k] - 1, near[k]):
                ax, ay = pts[i % n]
                bx, by = pts[(i + 1) % n]
                ux, uy = ((bx - ax + 2048) % WORLD) - 2048, ((by - ay + 2048) % WORLD) - 2048
                px, py = ((c["X"] - ax + 2048) % WORLD) - 2048, ((c["Y"] - ay + 2048) % WORLD) - 2048
                t = max(0.0, min(1.0, (px * ux + py * uy) / (seg[i % n] ** 2)))
                d = math.hypot(px - t * ux, py - t * uy)
                a = arc[i % n] + t * seg[i % n] - (length if i < 0 else 0)
                if best is None or d < best[0]:
                    best = (d, a)
            return laps[k] * length + best[1]

        checked, seen, exact = 0, set(), 0
        shown_at, blank = [], 0
        run = dict(near=0, two=0, worst_near=0, worst_two=0)

        def check():
            """Every rival more than `clear` ahead is a place lost, every one
            more than `clear` behind a place held; the ones in between may be
            called either way. The badge must lie in that range — which is one
            exact place whenever the player is clear of everybody."""
            nonlocal checked, exact, blank
            cars = s.g.cars()
            follow(cars)
            dist = [along(k, c) for k, c in enumerate(cars)]
            gaps = [dist[k] - dist[0] for k in range(1, 6)]
            lo = 1 + sum(1 for g in gaps if g > clear)
            hi = 1 + sum(1 for g in gaps if g > -clear)
            s.m.advance(1, pad1=pad)             # ...a frame for the PPU to show it
            shown = badge_shown(s, robj, hud, sheet)
            if shown is None:
                blank += 1
                return
            shown_at.append((f, shown))
            true = 1 + sum(1 for g in gaps if g > 0)
            lo1 = 1 + sum(1 for g in gaps if g > 16)
            hi1 = 1 + sum(1 for g in gaps if g > -16)
            run["near"] = run["near"] + 1 if not lo1 <= shown <= hi1 else 0
            run["two"] = run["two"] + 1 if abs(shown - true) >= 2 else 0
            run["worst_near"] = max(run["worst_near"], run["near"])
            run["worst_two"] = max(run["worst_two"], run["two"])
            assert lo <= shown <= hi, (f"frame {f}: the badge shows {shown}; along the circuit "
                                       f"the player is between {lo} and {hi} "
                                       f"(gaps to the rivals {[round(g) for g in gaps]})")
            checked += 1
            exact += lo == hi
            seen.add(shown)

        # ---- parked on the grid while the others drive away ---------------------
        to_green(s)
        pad = {}
        for f in range(240):
            check()
        assert seen == {6}, f"parked last on the grid, the badge showed {sorted(seen)}"
        # ---- then through the field ----------------------------------------------
        for f in range(240, 5040):
            c = s.g.cars()[0]
            tx, ty = D.play.aim(path, c["WP"] + 3, c)
            pad = D.steer_to(c, tx, ty)
            adv = path[(c["WP"] + 1) % n][3] * 8 * c["AISPD"] / 128.0
            if ((f - 240) // 600) % 2:
                adv *= 0.55                      # ten seconds in two, let the field by
            if c["SPD"] > adv + 40:
                pad["y"] = True
            elif c["SPD"] < adv:
                pad["b"] = True
            check()
        assert checked > 3600 and exact > 300, f"{checked} frames checked, {exact} of them exact"
        # (a place held for under a fifth of a second is never shown: a quick
        # car sweeping past three rivals at once goes 6 - 4 - 1)
        assert len(seen) >= 2 and 6 in seen, f"the player only ever held places {sorted(seen)}"
        # ---- and it can be read ----------------------------------------------------
        assert blank == 0, f"the badge was off the screen for {blank} frames of the race"
        changes = [f for (f, a), (_g, b) in zip(shown_at[1:], shown_at) if a != b]
        busiest = max((sum(1 for g in changes if f <= g < f + 60) for f in changes), default=0)
        assert busiest <= 4, f"the badge changed {busiest} times in one second ({len(changes)} in all)"
        places = [p for _f, p in shown_at]
        back = [shown_at[i][0] for i in range(len(places))
                if any(places[j] != places[i] for j in range(i + 1, min(i + 12, len(places))))
                and any(places[j] == places[i] and any(places[k] != places[i] for k in range(i + 1, j))
                        for j in range(i + 2, min(i + 13, len(places))))]
        assert not back, f"the badge changed and changed back within twelve frames, first at frames {back[:5]}"
        assert len(changes) >= 2, "the player came through the field and the badge never moved"
        # ---- and it is not stale ---------------------------------------------------
        assert run["worst_two"] <= 60, \
            f"the badge was two places from the true one for {run['worst_two']} frames running"
        assert run["worst_near"] <= 30, \
            f"the badge was outside what cars beyond a car length allow for {run['worst_near']} frames running"


# =============================================================================
# the sky
# =============================================================================
def test_sky_tiles_reach_vram_and_the_panorama_follows_the_heading(tmp_path):
    with Session() as s:
        race(s, event=0)
        track = s.u8("US_TRACK")
        src = (D.ASSETS / f"fgt_sky{track}_chr.bin").read_bytes()
        assert s.vram(s.at("ES_V_FGT_SKY_CHR", "race"), len(src)) == src, \
            "the sky's BG2 tiles in VRAM are not the converter's"
        pal = struct.unpack("<32H", (D.ASSETS / f"fgt_sky{track}_pal.bin").read_bytes())
        assert s.cgram(16, 32) == pal
        to_green(s)
        s.m.advance(40)
        a = s.screenshot(tmp_path / "sky_a.png")
        h0 = s.g.race("US_CAM_H")
        s.m.advance(40, pad1={"right": True, "b": True})
        s.m.advance(40)                          # the camera settles
        b = s.screenshot(tmp_path / "sky_b.png")
        dh = (s.g.race("US_CAM_H") - h0) & 0xFFFF
        assert 1500 < dh < 20000, f"heading moved {dh}"
        near_px = dh / 64.0                      # the panorama passes twice a turn

        def shift(y0, y1):
            """The horizontal shift that best maps band a onto band b."""
            best, best_err = None, None
            for d in range(0, 200):
                err = n = 0
                for y in range(y0, y1, 2):
                    for x in range(0, 256 - d, 3):
                        pa, pb = a.getpixel((x + d, y)), b.getpixel((x, y))
                        err += sum(abs(p - q) for p, q in zip(pa, pb))
                        n += 1
                err /= max(n, 1)
                if best_err is None or err < best_err:
                    best, best_err = d, err
            return best

        # (camera d) the band under the HUD is all near layer: the horizon
        # rows and the clouds above them move together, at the panorama's
        # rate; the far band is the HUD strip and draws nothing
        assert G.SKY_SPLIT == G.HUD_LINES
        near = shift(G.SKY_SPLIT + 12, G.SEAM - 2)   # the horizon rows
        assert abs(near - near_px) <= 2, \
            f"the panorama moved {near} px for a heading change worth {near_px:.1f}"
        top = shift(G.SKY_SPLIT + 2, G.SKY_SPLIT + 22)   # the clouds' rows
        assert abs(top - near_px) <= 2, \
            f"the cloud rows moved {top} px; {near_px:.1f} was expected (the near layer)"


# =============================================================================
# the cars
# =============================================================================
def car_boxes(s: Session) -> dict:
    """car (= OBJ palette) -> its sprites' bounding box (x0, y0, x1, y1) on
    screen, from OAM. y is the line the PPU draws it on (OAM y + 1)."""
    out = {}
    lo = s.sym("ES_O_FGT_CAR_OAM", "race")
    for o in s.shown(lo["start"], lo["start"] + lo["size"]):
        n = 32 if o["large"] else 16
        b = out.setdefault(o["pal"], [o["x"], o["y"] + 1, o["x"] + n, o["y"] + 1 + n])
        b[0], b[1] = min(b[0], o["x"]), min(b[1], o["y"] + 1)
        b[2], b[3] = max(b[2], o["x"] + n), max(b[3], o["y"] + 1 + n)
    return out


def test_the_players_car_is_its_rom_frame_in_its_own_palette_at_the_car_line():
    meta = D.equates(D.GEN / "fgt_tracks.inc")
    for model in (0, 5):
        with Session() as s:
            race(s, event=0, model=model)
            s.m.advance(20)
            box = car_boxes(s)[0]
            ax, ay = meta["FGT_CAR_T0_ANCHOR_X"], meta["FGT_CAR_T0_ANCHOR_Y"]
            assert (box[2] - box[0], box[3] - box[1]) == (64, 48)
            assert (box[0] + ax, box[1] + ay) == (128, G.CAR_LINE), \
                f"model {model}: ground point at {(box[0] + ax, box[1] + ay)}"
            have = s.u16("ES_FGT_CS", "race", 0)             # the frame slot 0 holds
            assert have >> 8 == 0 and (have & 0x7F) == 0, "tier 0, dead astern"
            vram = D.slot_tiles_vram(s, s.at("ES_V_FGT_OBJ_CHR", "race"), 0, 8, 6)
            assert vram == D.car_frame_rom(s, model, 0, 0), \
                f"model {model}: slot 0 in VRAM is not its tier-0 angle-0 frame"
            pal = struct.unpack("<16H", s.rom_blob("ES_R_FGT_CAR_PAINTS", model * 32, 32))
            assert s.cgram(128, 16)[1:] == pal[1:]


def test_rivals_are_drawn_where_the_camera_projects_them_and_at_the_right_size():
    """Cars' world positions + the camera heading -> where each must appear
    (pinhole, tools/fgt/geometry.py) -> compared with the car's OAM box.
    Checked on the grid, off the line, and mid-pack for five seconds."""
    meta = D.equates(D.GEN / "fgt_tracks.inc")
    with Session() as s:
        race(s, event=0)
        checked = pending = 0
        frames = [0] * 3 + [1] * 60 + [3] * 160
        to_green_at = 3
        for i, step in enumerate(frames):
            if i == to_green_at:
                to_green(s)
            s.m.advance(step, pad1={"b": True}) if step else None
            # OAM shows the state of one frame ago: read the state, then let
            # one more frame carry it to the PPU
            cars = s.g.cars()
            h = s.g.race("US_CAM_H") / 65536.0 * 2 * math.pi
            f, r = (math.sin(h), -math.cos(h)), (math.cos(h), math.sin(h))
            s.m.advance(1, pad1={"b": True} if step else {})
            boxes = car_boxes(s)
            p = cars[0]
            for n in range(1, 6):
                c = cars[n]
                dx = ((c["X"] - p["X"] + 2048) % WORLD) - 2048 + (c["FX"] - p["FX"]) / 256.0
                dy = ((c["Y"] - p["Y"] + 2048) % WORLD) - 2048 + (c["FY"] - p["FY"]) / 256.0
                v = dx * f[0] + dy * f[1] + G.CAR_FWD
                u = dx * r[0] + dy * r[1]
                if not (50 < v < 330):
                    continue                     # near the clips: either answer is fair
                sx, sy = 128 + u * G.FOCAL / v, G.line_of(v)
                if not (24 < sx < 232):
                    continue
                tier = G.tier_for(v)
                edges = [math.sqrt(G.tier_distance(t) * G.tier_distance(t + 1))
                         for t in range(G.N_TIERS - 1)]
                if any(abs(v - e) < 0.06 * e for e in edges):
                    continue                     # on a tier boundary
                assert n in boxes, f"car {n} at v={v:.0f} u={u:.0f} is not drawn"
                b = boxes[n]
                # a car whose slot is waiting for its upload is drawn from the
                # frame the slot HOLDS (fgt_cars.asm: one car's frame is staged
                # a frame) — e.g. the first frame a car is back in the picture
                # after the camera swung: its size is the held frame's tier
                have = s.u16("ES_FGT_CS", "race", 2 * n)
                want = s.u16("ES_FGT_CS", "race", 12 + 2 * n)
                if have != want and have >> 8 != tier:
                    hw, hh, _body = G.TIERS[have >> 8]
                    assert (b[2] - b[0], b[3] - b[1]) == (hw, hh), \
                        f"car {n} waiting for its upload is drawn {b[2]-b[0]}x{b[3]-b[1]}, " \
                        f"its slot holds tier {have >> 8} ({hw}x{hh})"
                    # ...and where the camera puts it, by the held frame's
                    # anchor (the projection does not depend on the frame
                    # held: audit-2 A2-5)
                    gx = b[0] + meta[f"FGT_CAR_T{have >> 8}_ANCHOR_X"]
                    gy = b[1] + meta[f"FGT_CAR_T{have >> 8}_ANCHOR_Y"]
                    tol = 3 if v > 90 else 5
                    assert abs(gx - sx) <= tol and abs(gy - sy) <= tol, \
                        f"car {n} (waiting for its upload): drawn at ({gx},{gy}), " \
                        f"the camera puts it at ({sx:.1f},{sy:.1f})"
                    pending += 1
                    continue
                w, hgt, _body = G.TIERS[tier]
                assert (b[2] - b[0], b[3] - b[1]) == (w, hgt), \
                    f"car {n} at {v:.0f} texels is drawn {b[2]-b[0]}x{b[3]-b[1]}, tier {tier} is {w}x{hgt}"
                ax = meta[f"FGT_CAR_T{tier}_ANCHOR_X"]
                ay = meta[f"FGT_CAR_T{tier}_ANCHOR_Y"]
                gx, gy = b[0] + ax, b[1] + ay
                tol = 3 if v > 90 else 5         # sub-texel position, 12.4 maths
                assert abs(gx - sx) <= tol and abs(gy - sy) <= tol, \
                    f"car {n}: drawn at ({gx},{gy}), the camera puts it at ({sx:.1f},{sy:.1f})"
                checked += 1
        assert checked > 120, f"only {checked} car placements were checkable"
        assert pending <= checked // 20, f"{pending} placements drawn from a frame still being uploaded"


def test_nearer_cars_are_drawn_in_front():
    """OAM index is sprite priority: among the cars' entries, a car nearer
    the camera never sits behind one further away."""
    with Session() as s:
        race(s, event=0)
        to_green(s)
        lo = s.at("ES_O_FGT_CAR_OAM", "race")
        for _ in range(40):
            s.m.advance(5, pad1={"b": True})
            order = []
            for o in s.shown(lo, lo + 36):
                if o["pal"] not in order:
                    order.append(o["pal"])
            ys = car_boxes(s)
            bottoms = [ys[n][3] for n in order]
            # nearer = lower on the screen (allowing the tier boxes' padding)
            assert all(a >= b - 6 for a, b in zip(bottoms, bottoms[1:])), \
                f"draw order {order} has bottoms {bottoms}"


def test_a_cars_slot_always_holds_the_rom_frame_its_sprites_claim():
    """Whatever (tier, angle) each car's slot says it holds, the tiles in
    VRAM are that frame — through a start, where every rival changes tier and
    angle repeatedly and uploads queue one a frame."""
    slot_tile = (0, 8, 96, 104, 256, 264)
    tier_box = ((8, 6), (8, 6), (6, 4), (4, 4), (4, 2), (2, 2), (2, 2))
    with Session() as s:
        race(s, event=3)
        to_green(s)
        checked = set()
        for _ in range(300):                     # ten seconds: STREET CUP 1's round-3
            s.m.advance(2, pad1={"b": True})     # field shows fewer frames in five
            cs = s.at("ES_FGT_CS", "race")
            have = struct.unpack("<6H", s.m.read_bytes(D.W, cs, 12))
            cars = s.g.cars()
            for n, hv in enumerate(have):
                if hv == NONE:
                    continue
                tier, angle = hv >> 8, hv & 0x7F
                tw, th = tier_box[tier]
                rom = D.car_frame_rom(s, cars[n]["MODEL"], tier, angle)
                # a frame staged this frame lands in the coming VBlank
                pending = s.u16("ES_FGT_CD", "race", 0)
                vram = D.slot_tiles_vram(s, s.at("ES_V_FGT_OBJ_CHR", "race"),
                                         slot_tile[n], tw, th)
                if vram != rom and pending:
                    continue
                assert vram == rom, f"car {n}: slot is not tier {tier} angle {angle}"
                checked.add((n, tier, angle))
        assert len(checked) > 20, f"only {len(checked)} distinct frames were seen"
        assert len({t for _n, t, _a in checked}) >= 4, "few tiers were exercised"


CAR_ART = D.CAR_ART / "frames"
OPT_MPH = 1
SETR = D.SETR                                # a frame id's bit: the SPARRA RS's set R


def left_set(mph: bool, flip: bool) -> bool:
    """The SPARRA RS's frame set that puts its driver on the units' side (the
    car's left with mph, its right with km/h) once the frame is drawn: an
    H-flip carries him into the other seat, so set L exactly when mph XOR
    flipped."""
    return mph != flip


# FGT_SHOTS=<dir>: also keep the screenshots the seat tests read (for the owner)
SHOTS = Path(os.environ.get("FGT_SHOTS", "/nonexistent"))


@pytest.mark.parametrize("mph", [True, False], ids=["mph", "kmh"])
def test_the_sparra_rs_driver_sits_on_the_units_side_from_behind_and_turning(mph, tmp_path):
    """The owner: "move the driver in the Sparra convertible to the left when
    MPH is enabled, and to the right when KMH is enabled" — and, with the
    6 MB image, the arms, gloves and wheel he lost back. Driven, not placed:
    a career's garage holds the SPARRA RS, its unit set as OPTIONS would, the
    race entered from the menu and the car driven on the pad — astern down
    the straight, then steered right and left at speed, so the camera sees
    the car from a turning angle on both sides of the mirror (the left
    turn's frame is H-flipped). At each view, once the player's slot has held
    one frame for several ticks:

    - the frame id names the set that puts the driver on the units' side
      through the flip (set L exactly when mph XOR flipped), and VRAM holds
      THAT set's frame, read from the ROM through the directory's row;
    - OAM: the car's sprites carry the frame's flip;
    - the SCREENSHOT, where the artist's two strips put the seats (mirrored
      for a flipped frame, placed by the car's OAM box): the driver's helmet
      and gloves lamp white, and the empty seat — where the other set has
      its helmet — showing no lamp white;
    - from behind, where the car's left is the picture's left, the helmet's
      pixels lie wholly left of the car's centre line with mph and wholly
      right of it with km/h;
    - over the three views his gloves are seen beside him (lamp-white pixels
      of the seat area within a few pixels of the helmet)."""
    meta = D.equates(D.GEN / "fgt_tracks.inc")
    seen, gloves = {}, 0
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=50000, model=1, prog=11)
        s.g.set_options(mph=mph)
        s.g.enter_event(0, settle=40)
        assert s.g.scene() == D.SCENE_RACE and s.g.cars()[0]["MODEL"] == 1
        assert s.g.sav()[play.SV_OPT] & OPT_MPH == (OPT_MPH if mph else 0)
        to_green(s, pad={"b": True})
        cs = s.at("ES_FGT_CS", "race")
        script = [("astern", 150, {"b": True}), ("right", 40, {"b": True, "right": True}),
                  ("left", 70, {"b": True, "left": True})]
        for what, frames, pad in script:
            steady, last = 0, None
            for f in range(frames):
                s.m.advance(1, pad1=pad)
                have = s.m.read_u16(D.W, cs)
                steady = steady + 1 if have == last else 0
                last = have
                tier, flip, angle = have >> 8, bool(have & 0x80), have & 0x3F
                if what in seen or have == NONE or steady < 4 or tier != 0:
                    continue
                if (what == "astern") != (angle == 0) or (what == "left") != flip:
                    continue
                right = not left_set(mph, flip)
                assert bool(have & SETR) == right, \
                    f"{what}: frame {have:04x} (mph {mph}, flip {flip}) is from the wrong set"
                vram = D.slot_tiles_vram(s, s.at("ES_V_FGT_OBJ_CHR", "race"), 0, 8, 6)
                if vram != D.car_frame_rom(s, 1, 0, have & 0x7F):
                    continue                     # (its upload has not landed yet)
                lo = s.sym("ES_O_FGT_CAR_OAM", "race")["start"]
                mine = [o for o in s.shown(lo, lo + 36) if o["pal"] == 0]
                assert mine and all(o["hflip"] == flip for o in mine), f"{what}: OAM flips {mine}"
                box = car_boxes(s)[0]
                ax, ay = meta["FGT_CAR_T0_ANCHOR_X"], meta["FGT_CAR_T0_ANCHOR_Y"]
                assert (box[2] - box[0], box[3] - box[1]) == (64, 48)
                if not flip:
                    assert (box[0] + ax, box[1] + ay) == (128, G.CAR_LINE)
                white = D.rgb555(pal(s, 0)[D.LAMP])
                img = s.screenshot(tmp_path / f"{what}.png")
                if s.m.read_u16(D.W, cs) != have:
                    continue                     # it changed under the capture: try again
                seats = D.sparra_seats(CAR_ART / "car1_t0.png", CAR_ART / "car1r_t0.png", 64,
                                       angle, right)
                assert len(seats["helmet"]) >= 8, f"{what}: the art's helmet is {len(seats['helmet'])} px"
                # crop row r is scanline r + 1: box[1] - 1 is the frame's row 0
                xs = D.check_sparra_seats(img, seats, box[0], box[1] - 1, 64, flip, white,
                                          f"{what} (angle {angle}, flip {flip})")
                if what == "astern":             # the car's left is the picture's left
                    assert (max(xs) < 128) if mph else (min(xs) >= 128), \
                        f"from behind the helmet covers x {min(xs)}..{max(xs)}, centre 128"
                hx = [p[0] for p in seats["helmet"]]
                hy = [p[1] for p in seats["helmet"]]
                beside = [p for p in seats["gloves"]
                          if min(hx) - 8 <= p[0] <= max(hx) + 8 and min(hy) - 4 <= p[1] <= max(hy) + 10]
                assert len(beside) == len(seats["gloves"]), f"{what}: a glove far from the driver"
                gloves += len(beside)
                if SHOTS.is_dir():
                    img.save(SHOTS / f"race_{'mph' if mph else 'kmh'}_{what}.png")
                seen[what] = (angle, flip)
    assert set(seen) == {"astern", "right", "left"}, f"views checked: {seen}"
    assert gloves > 0, f"no glove of the driver was seen at the views {seen}"


def test_every_sparra_rs_on_the_road_draws_its_driver_by_its_own_frame():
    """Every SPARRA RS in a race — the player's and rivals' (ROOKIE CUP 2
    fields two, one in another paint), at every size grade the race shows
    them at — draws the frame set that puts its driver on the units' side
    through the flip its own sprites show: for each such car whose slot has
    held one frame for two ticks, its OAM sprites carry that frame's flip,
    its frame id names set L exactly when mph XOR flipped, and its VRAM slot
    holds that set's frame (the directory's model row, or row 8 for set R),
    read from the ROM. Both units are driven (the option changed between
    two races). No other model ever names set R, and no car's palette is
    repainted for a seat any more: every car's glass, tyre, lamp, trim and
    outline entries (6..9, 12, 14, 15) are its model's own."""
    paints = D.ASSETS / "fgt_car_paints.bin"
    words = struct.unpack("<" + "H" * (len(paints.read_bytes()) // 2), paints.read_bytes())
    for mph in (True, False):
        with Session() as s:
            s.g.boot_to_home()
            s.g.poke_career(credits=50000, model=1, prog=11)
            s.g.set_options(mph=mph)
            s.g.enter_event(1, settle=40)
            cars = s.g.cars()
            sparras = [i for i, c in enumerate(cars) if c["MODEL"] == 1]
            assert len(sparras) >= 3, f"models on the grid: {[c['MODEL'] for c in cars]}"
            assert len({cars[i]["PAINT"] for i in sparras}) >= 2, "every SPARRA RS in one paint"
            cs = s.at("ES_FGT_CS", "race")
            lo = s.sym("ES_O_FGT_CAR_OAM", "race")["start"]
            slot_tile = (0, 8, 96, 104, 256, 264)            # fgtc_slot_tile
            tier_box = [(G.TIERS[t][0] // 8, G.TIERS[t][1] // 8) for t in range(7)]
            last = [None] * 6
            checked, tiers, flips, vram_ok = 0, set(), set(), 0
            to_green(s, pad={"b": True})
            for f in range(900):
                pad = {"b": True, "right": (f // 90) % 3 == 1, "left": (f // 90) % 3 == 2}
                s.m.advance(1, pad1=pad)
                haves = struct.unpack("<6H", s.m.read_bytes(D.W, cs, 12))
                steady = [haves[i] == last[i] for i in range(6)]
                last = list(haves)
                if f % 3:
                    continue
                oam = s.shown(lo, lo + 36)
                cg = s.cgram(128, 96)
                pending = s.u16("ES_FGT_CD", "race", 0)
                for i, c in enumerate(cars):
                    p = cg[i * 16:(i + 1) * 16]
                    base = c["MODEL"] * 16
                    for e in (6, 7, 8, 9, 12, 14, 15):
                        assert p[e] == words[base + e], \
                            f"car {i} (model {c['MODEL']}): entry {e} is {p[e]:04x}, not its model's {words[base + e]:04x}"
                    if haves[i] == NONE:
                        continue
                    if c["MODEL"] != 1:
                        assert not haves[i] & SETR, f"car {i} (model {c['MODEL']}) names set R"
                        continue
                    if not steady[i]:
                        continue
                    flip = bool(haves[i] & 0x80)
                    mine = [o for o in oam if o["pal"] == i]
                    if not mine:
                        continue
                    assert all(o["hflip"] == flip for o in mine), f"car {i}: OAM flips vs frame {haves[i]:04x}"
                    assert bool(haves[i] & SETR) == (not left_set(mph, flip)), \
                        f"car {i} frame {haves[i]:04x}, mph {mph}: the wrong set for its flip"
                    tier = haves[i] >> 8
                    tw, th = tier_box[tier]
                    vram = D.slot_tiles_vram(s, s.at("ES_V_FGT_OBJ_CHR", "race"), slot_tile[i], tw, th)
                    if vram == D.car_frame_rom(s, 1, tier, haves[i] & 0x7F):
                        vram_ok += 1
                    else:
                        assert pending, f"car {i}: its slot is not frame {haves[i]:04x} and nothing is staged"
                    checked += 1
                    tiers.add(tier)
                    flips.add((i == 0, flip))
            assert checked > 300 and vram_ok > 250, (checked, vram_ok)
            assert len(tiers) >= 4 and 0 in tiers, f"size grades seen: {sorted(tiers)}"
            # (the player's flipped views are the test above's; here the
            # rivals' must come both ways)
            assert {(True, False), (False, False), (False, True)} <= flips, flips


def test_the_cars_sprites_stay_in_their_oam_block_with_a_sparra_rs():
    """The driver is drawn without a sprite of its own (the frames hold him;
    the frame set seats him), so a race of SPARRAs uses exactly the OAM the cars
    always had: every sprite drawn in a car's palette is in the cars' block
    (OAM 52..87 since camera d put the pause panel in front of them), and no
    sprite of the block uses another subsystem's palette (6: the HUD and
    effects, 7: the pause panel)."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(credits=50000, model=1, prog=11)
        s.g.enter_event(1, settle=40)
        lo = s.sym("ES_O_FGT_CAR_OAM", "race")
        assert (lo["start"], lo["size"]) == (52, 36)
        to_green(s, pad={"b": True})
        drawn = 0
        for f in range(300):
            s.m.advance(1, pad1={"b": True, "left": 100 <= f < 160})
            for o in s.shown():
                inblock = lo["start"] <= o["i"] < lo["start"] + lo["size"]
                if inblock:
                    assert o["pal"] < 6, f"OAM {o['i']} in the cars' block uses palette {o['pal']}"
                    drawn += 1
                else:
                    assert o["pal"] >= 6 or o["tile"] >= 12 * 16, \
                        f"OAM {o['i']} outside the cars' block draws a car slot's tile {o['tile']} in palette {o['pal']}"
        assert drawn > 1000


def pal(s: Session, n: int) -> tuple:
    """Car n's sixteen colours, from CGRAM."""
    return s.cgram(128 + n * 16, 16)


def test_wheels_turn_and_brake_lamps_light_in_the_cars_palettes():
    """The cars' palette animation, read from CGRAM: while a car moves, its
    two wheel-spoke colours (entries 10 and 11) trade places every fourth
    tick; standing still they are the model's own; the tail-lamp entry (13)
    is the bright red while that car's driver is braking and the model's own
    otherwise. Checked for the player (standing, driving, braking, stopped)
    and for the rivals as they brake for a corner."""
    with Session() as s:
        race(s, event=0, model=0)
        own = {m: struct.unpack("<16H", s.rom_blob("ES_R_FGT_CAR_PAINTS", m * 32, 32))
               for m in range(8)}

        models = [c["MODEL"] for c in s.g.cars()]
        s.m.advance(10)
        for n in range(6):                       # on the grid: nothing moves
            p = pal(s, n)
            assert (p[10], p[11], p[13]) == (own[models[n]][10], own[models[n]][11],
                                             own[models[n]][13]), f"car {n} on the grid"
        to_green(s)
        # ---- driving: both wheel phases are seen, and only those two ----------
        seen, lamps = set(), set()
        for _ in range(60):
            s.m.advance(1, pad1={"b": True})
            p = pal(s, 0)
            seen.add((p[10], p[11]))
            lamps.add(p[13])
        a, b = own[models[0]][10], own[models[0]][11]
        assert a != b, "the model's two spoke colours are the same: nothing can turn"
        assert seen == {(a, b), (b, a)}, f"wheel colours seen while driving: {seen}"
        assert lamps == {own[models[0]][13]}, "the brake lamp lit under throttle"
        # ---- braking: the lamp, a frame after the pedal ------------------------
        s.m.advance(3, pad1={"y": True})
        lit = pal(s, 0)[13]
        assert lit != own[models[0]][13] and lit & 31 == 31, f"lamp under braking: {lit:04x}"
        for _ in range(200):
            s.m.advance(1, pad1={"y": True})
            if s.g.cars()[0]["SPD"] == 0:
                break
        s.m.advance(3)
        p = pal(s, 0)
        assert (p[10], p[11]) == (a, b), "the wheels still turn on a stopped car"
        assert p[13] == own[models[0]][13], "the lamp stayed lit with the pedal released"
    # ---- the rivals: a lamp is lit exactly when that car's driver brakes ------
    # (NEON HARBOR: right-angle corners, so the rivals do brake)
    with Session() as s:
        race(s, event=3, model=2)
        models = [c["MODEL"] for c in s.g.cars()]
        to_green(s)
        braked = 0
        # (thirty seconds: rivals that drop behind a car level with them
        # rather than run into it brake less in the start's first twenty —
        # 18 braking car-frames there after audit-1's remediation)
        for _ in range(1800):
            ctl = [c["CTL"] for c in s.g.cars()]
            s.m.advance(1)                       # (the PPU shows the frame before)
            for n in range(1, 6):
                want_lit = bool(ctl[n] & 2)
                is_lit = pal(s, n)[13] != own[models[n]][13]
                assert is_lit == want_lit, f"car {n}: braking={want_lit}, lamp lit={is_lit}"
                braked += want_lit
        assert braked > 20, "no rival braked in thirty seconds: the check saw nothing"


# =============================================================================
# the HUD
# =============================================================================
def digits_shown(s: Session, robj: dict):
    """The speed as the three digit sprites spell it (None: no digit)."""
    val = 0
    any_digit = False
    for o in s.oam()[8:11]:
        if o["y"] >= 224:
            continue
        t = o["tile"] - robj["FGT_ROBJ_DIGITS"]
        d = t // 2 if t < 16 else 8 + (t - 32) // 2
        assert 0 <= d <= 9 and o["pal"] == 6, f"OAM {o['i']} is not a digit: {o}"
        val = val * 10 + d
        any_digit = True
    return val if any_digit else None


def test_hud_text_badge_speed_and_rev_bar_show_the_race(tmp_path):
    robj = D.equates(D.GEN / "fgt_tracks.inc")
    hud = D.equates(D.ASSETS / "fgt_hud_obj.inc")
    sheet = (D.ASSETS / "fgt_hud_obj.bin").read_bytes()
    digits = (D.ASSETS / "fgt_digits.bin").read_bytes()
    with Session() as s:
        race(s, event=0, mph=False)              # (the km/h reading)
        s.m.advance(30)
        rows = s.text_rows()
        laps = s.u8("US_LAPS")
        assert "/6" in rows[1] and f"LAP 1/{laps}" in rows[1] and "0'00\"00" in rows[1]
        assert "KM/H" in rows[2]
        chr_base = s.at("ES_V_FGT_OBJ_CHR", "race")
        # the digit tiles in VRAM are the sheet's (0..7, then 8 and 9)
        assert s.vram(chr_base + robj["FGT_ROBJ_DIGITS"] * 16, 32 * 32) == digits[:32 * 32]
        assert D.slot_tiles_vram(s, chr_base, robj["FGT_ROBJ_DIGITS_89"], 4, 2) == \
            digits[32 * 32:36 * 32] + digits[48 * 32:52 * 32]
        assert s.cgram(224, 16)[1:] == struct.unpack(
            "<16H", (D.ASSETS / "fgt_hud_obj_pal.bin").read_bytes())[1:]
        to_green(s)
        seen_speeds, seen_places, seen_revs = set(), set(), set()
        for _ in range(140):
            s.m.advance(2, pad1={"b": True})
            # OAM shows the state of one frame ago: read the state, then let
            # one more frame carry it to the PPU
            c = s.g.cars()[0]
            place = s.g.race("US_PLACE")
            rev = s.g.race("US_REV")
            s.m.advance(1, pad1={"b": True})
            # ---- speed: km/h = texels per tick * 60 --------------------------
            kmh = int(c["SPD"] / 256.0 * G.KMH_PER_PXF)
            assert digits_shown(s, robj) == kmh, f"speed {c['SPD']} reads {digits_shown(s, robj)}"
            seen_speeds.add(kmh)
            # ---- the badge: the place, as tiles patched from the sheet -------
            badge = [o for o in s.oam()[6:8] if o["y"] < 224]
            if badge:
                assert [o["tile"] for o in badge] == [robj["FGT_ROBJ_BADGE"],
                                                      robj["FGT_ROBJ_BADGE"] + 2]
                got = D.slot_tiles_vram(s, chr_base, robj["FGT_ROBJ_BADGE"], 4, 2)
                t = hud[f"FGT_HUD_POS_{place}"]
                want = sheet[t * 32:(t + 4) * 32] + sheet[(t + 16) * 32:(t + 20) * 32]
                assert got == want, f"the badge on screen is not the sheet's place {place}"
                seen_places.add(place)
            # ---- the rev bar: twelve segments ---------------------------------
            lit = 0
            for i, o in enumerate(s.oam()[11:17]):
                t = o["tile"] - robj["FGT_ROBJ_HUD14"] + 224
                segs = {hud["FGT_HUD_REV_OFF"]: 0, hud["FGT_HUD_REV_G1"]: 1,
                        hud["FGT_HUD_REV_G2"]: 2, hud["FGT_HUD_REV_Y1"]: 1,
                        hud["FGT_HUD_REV_Y2"]: 2, hud["FGT_HUD_REV_R1"]: 1,
                        hud["FGT_HUD_REV_R2"]: 2}
                assert t in segs, f"rev sprite {i} shows tile {t}"
                lit += segs[t]
            assert lit == (rev + 1) // 2
            seen_revs.add(lit)
        assert len(seen_speeds) > 40 and max(seen_speeds) > 120
        assert len(seen_revs) >= 6, f"the rev bar only ever showed {sorted(seen_revs)}"
        assert seen_places, "the badge was never on screen"
        # the clock runs in the text layer
        assert "0'07\"" in s.text_rows()[1] or "0'06\"" in s.text_rows()[1]


def test_the_hud_speaks_the_careers_unit_and_shows_the_gear():
    """With MPH chosen the dash reads miles: the digit sprites spell the
    speed in km/h times 159/256 (0.621), the label says MPH. The gear's digit
    sits at the end of the rev bar in either unit, and follows the gearbox."""
    robj = D.equates(D.GEN / "fgt_tracks.inc")
    for mph in (False, True):
        with Session() as s:
            s.g.boot_to_home()
            s.g.poke_career(credits=50000, model=0, prog=11)
            s.g.set_options(mph=mph)
            s.g.enter_event(0)
            s.m.advance(30)
            row = s.text_rows()[2]
            assert ("MPH" in row) == mph and ("KM/H" in row) == (not mph), row
            to_green(s)
            speeds, gears = set(), set()
            for _ in range(150):
                s.m.advance(2, pad1={"b": True})
                c = s.g.cars()[0]
                gear = s.g.race("US_GEAR")
                s.m.advance(1, pad1={"b": True})
                kmh = int(c["SPD"] / 256.0 * G.KMH_PER_PXF)
                want = kmh * 159 // 256 if mph else kmh
                assert digits_shown(s, robj) == want, \
                    f"speed {c['SPD']} ({kmh} km/h) reads {digits_shown(s, robj)}, not {want}"
                assert s.text_rows()[2][22] == str(gear), \
                    f"gear {gear}, the dash says {s.text_rows()[2][22]!r}"
                speeds.add(want)
                gears.add(gear)
            assert len(speeds) > 40 and gears >= {1, 2, 3, 4}, (len(speeds), gears)
            top = max(speeds)
            assert (top < 130) if mph else (top > 150), f"top reading {top}"


def test_start_lights_count_down_in_sprites_and_go_green():
    """State cycle: all off -> one, two, three gantries red -> all green ->
    gone. Read from OAM (which cell each gantry shows) and from VRAM (what is
    in the cell), against the interface sheet."""
    robj = D.equates(D.GEN / "fgt_tracks.inc")
    hud = D.equates(D.ASSETS / "fgt_hud_obj.inc")
    sheet = (D.ASSETS / "fgt_hud_obj.bin").read_bytes()

    def art(name):
        t = hud[f"FGT_HUD_LIGHTS_{name}"]
        return b"".join(sheet[(t + r * 16) * 32:(t + r * 16 + 4) * 32] for r in range(4))

    with Session() as s:
        race(s, event=0, settle=2)               # from the first frames of the grid
        chr_base = s.at("ES_V_FGT_OBJ_CHR", "race")
        history = []
        for _ in range(370):
            s.m.advance(1)
            lights = [o for o in s.oam()[0:3] if o["y"] < 224 and o["large"]]
            state = []
            for o in lights:
                cell = D.slot_tiles_vram(s, chr_base, o["tile"], 4, 4)
                state.append({art("OFF"): "off", art("RED2"): "red",
                              art("GREEN"): "green"}.get(cell, "?"))
            key = (s.g.race("US_PHASE"), tuple(state))
            if not history or history[-1] != key:
                history.append(key)
        seq = []
        if history[0][1] == ():
            history = history[1:]                # the frame before the first OAM upload
        for _ph, st in history:
            if not seq or seq[-1] != st:
                seq.append(st)
        assert seq == [("off",) * 3, ("red", "off", "off"), ("red", "red", "off"),
                       ("red",) * 3, ("green",) * 3, ()], f"the lights went {history}"
        # green is on screen the frame after the start (the PPU shows the
        # state of a frame ago), never while the grid still holds
        greens = [ph for ph, st in history if st == ("green",) * 3]
        assert greens == [1], f"green was shown in phases {greens}"
        last_red = [ph for ph, st in history if st == ("red",) * 3]
        assert last_red in ([0], [0, 1])


def test_the_minimap_is_the_circuit_and_each_dot_sits_on_it():
    """The map's tiles in the text CHR and its cells on the BG3 map are the
    packed minimap — camera d's 6 x 6 cells (48 px) on text rows 3..8, the
    sky band under the HUD; the dots (OAM 18..23) are where the cars are
    (texel x 3 >> 8), and where the dot is, the map's own picture has road
    — the dot rides the line."""
    robj = D.equates(D.GEN / "fgt_tracks.inc")
    n = robj["FGT_MINI_CELLS"]
    row0, col0 = 3, 25                           # fgt_hud.asm HD_MAP_ROW / HD_MAP_COL
    assert (row0 + n) * 8 <= G.SEAM and row0 * 8 >= G.HUD_LINES
    with Session() as s:
        race(s, event=4)
        track = s.u8("US_TRACK")
        slot = robj["FGT_MINI_SLOT"]
        blob = (D.ASSETS / "fgt_minis.bin").read_bytes()[track * slot:(track + 1) * slot]
        ntiles = robj["FGT_MINI_TILES"]
        s.m.advance(30)
        got = s.vram(s.at("ES_V_FGT_TXT_CHR", "race") + 96 * 8, ntiles * 16)
        assert got == blob[:ntiles * 16], "the minimap tiles in VRAM are not the packed ones"
        tm = s.at("ES_V_FGT_TXT_MAP", "race")
        for r in range(n):
            cells = [w & 0x3FF for w in s.vram_words(tm + (row0 + r) * 32 + col0, n)]
            want = [0 if c == 0 else 95 + c for c in blob[ntiles * 16 + r * n:ntiles * 16 + r * n + n]]
            assert cells == want, f"minimap row {r}"
        # the map's own picture, as VRAM holds it: its lit pixels
        road = set()
        for cell in range(n * n):
            k = blob[ntiles * 16 + cell]
            for y in range(8):
                row = 0 if k == 0 else blob[(k - 1) * 16 + y * 2]
                for x in range(8):
                    if row & (0x80 >> x):
                        road.add(((cell % n) * 8 + x, (cell // n) * 8 + y))
        to_green(s)
        checked = 0
        for _ in range(30):
            s.m.advance(30, pad1={"b": True})
            cars = s.g.cars()
            # (nobody steers: the car runs off, is held by a barrier and rescued.
            # For the ten frames after a rescue the HUD draws only what answers
            # events — design record §4 — and the dots wait)
            waiting = s.u16("US_SHOLD", "race") | s.u16("US_SEASE", "race")
            s.m.advance(1, pad1={"b": True})     # ...and a frame to reach the PPU
            waiting |= s.u16("US_SHOLD", "race") | s.u16("US_SEASE", "race")
            if waiting:
                continue
            checked += 1
            dots = s.oam()[18:24]
            # the player's dot moves every frame; a rival's within five
            c, o = cars[0], dots[0]
            cx, cy = o["x"] + 3 - col0 * 8, o["y"] + 1 + 3 - row0 * 8
            assert (cx, cy) == ((c["X"] * 3) >> 8, (c["Y"] * 3) >> 8), "the player's dot is not at the car"
            assert o["tile"] == robj["FGT_ROBJ_DOT_PLAYER"]
            assert any((cx + dx, cy + dy) in road for dx in (-1, 0, 1) for dy in (-1, 0, 1)), \
                f"the player's dot at {(cx, cy)} is off the drawn circuit"
            for k in range(1, 6):
                o = dots[k]
                assert o["tile"] == robj["FGT_ROBJ_DOT_RIVAL"]
                cx, cy = o["x"] + 3 - col0 * 8, o["y"] + 1 + 3 - row0 * 8
                assert abs(cx - ((cars[k]["X"] * 3) >> 8)) <= 1 and abs(cy - ((cars[k]["Y"] * 3) >> 8)) <= 1
        assert checked >= 24, f"only {checked} of 30 samples fell outside a rescue: the test saw too little"
