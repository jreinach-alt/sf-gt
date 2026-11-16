"""forge_gt (SUPERFORGE GT) — the owner's round 4, the race side: the grid by
the last finish, the rocket start, the difficulty (NORMAL / HARD) and the
all-out circuit (NEON HARBOR) with its longer dog-leg.

runtime: about fifteen minutes (race starts on three circuits, two probes
forked once per console region, a pole start driven for half a minute, a
countdown sat through on three settings, the dog-leg driven both ways).

What each test reads, and why it is the output (docs/audit/forge_gt-round4-
race-impl.md §7 lists them with their fault plants):

  * the grid: every car's world position on the grid against the
    converter's own grid slots (build/fgt/fgt_tracks.inc), the place badge's
    state, the battery's byte the results page writes;
  * the rocket start: the player's speed, tick by tick, against the driving
    model restated in Python (tests/fgt_model.py) with and without the boost,
    and the same ticks on a PAL console;
  * the difficulty: each rival's resolved car (model, stat rows, pace and top
    speed) against the catalogue's NORMAL and HARD fields worked out in
    Python, the eased pace against the line's pace, the player's speed on
    the grass and after a rescue;
  * the dog-leg: the player's car driven through it flat out and braking,
    its time and the walls it touched.
"""
import json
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
import fgt_model as M  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import play  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

SV_LAST = 53
EV_RESCUE, EV_WALL, EV_CONTACT = 1 << 9, 1 << 5, 1 << 6
NL = 3                       # real lines; 3, 4 the lanes
FIELD = {n: i for i, n in enumerate(play.FIELDS)}
PLAYER_CONTACT = 10          # rival ticks touching the player's car in a start's 30 s (N4)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def grid_slots(track: int) -> list:
    """The converter's six grid slots for a circuit (x, y), pole first."""
    eq = D.equates(D.GEN / "fgt_tracks.inc")
    return [(eq[f"FGT_TRACK{track}_GRID{g}_X"], eq[f"FGT_TRACK{track}_GRID{g}_Y"]) for g in range(6)]


def onto_grid(s: Session, event: int, last=None, hard=False, model=2, parts=0):
    s.g.boot_to_home()
    s.g.poke_career(credits=500000, model=model, parts=parts, prog=11)
    s.g.set_options(hard=hard, last=last)
    s.g.enter_event(event)
    assert s.g.scene() == D.SCENE_RACE


# --- 3. the grid by the last finish -------------------------------------------
@pytest.mark.parametrize("last", [0, 1, 2, 4, 6, 9])
def test_the_player_starts_where_the_last_race_finished(last):
    """SV_LAST = the place of the last race (0: none yet; 9: a byte out of
    range). The player's car stands on that place's grid slot (the back for
    0 and 9, as every race did before round 4), and the five rivals on the
    other five in pace order — car 5 (the quickest) the front-most free slot.
    Read: every car's world position on the grid against the converter's
    slots; the badge's place."""
    event = 0
    with Session() as s:
        onto_grid(s, event, last=last)
        track = s.u8("US_TRACK")
        slots = grid_slots(track)
        p = last - 1 if 1 <= last <= 6 else 5
        rest = [g for g in range(6) if g != p]          # front to back
        want = {0: p}
        for k in range(1, 6):
            want[k] = rest[5 - k]                        # car 5 the front-most
        cars = s.g.cars()
        got = {i: (c["X"], c["Y"]) for i, c in enumerate(cars)}
        for i in range(6):
            assert got[i] == slots[want[i]], \
                f"SV_LAST {last}: car {i} at {got[i]}, not on slot {want[i]} {slots[want[i]]}"
        assert s.g.race("US_PLACE") == p + 1, "the badge does not start at the grid place"
        # ...and the badge on the screen says so (its tiles in OBJ VRAM)
        s.m.advance(90)
        assert badge_shown(s) == p + 1, f"SV_LAST {last}: the badge shows {badge_shown(s)}"


def badge_shown(s: Session):
    """The place the HUD's badge shows, from the tiles in its cell (the
    sheet's own place tiles), or None (test_forge_gt_race_view.py's reader)."""
    robj = D.equates(D.GEN / "fgt_tracks.inc")
    hud = D.equates(D.ASSETS / "fgt_hud_obj.inc")
    sheet = (D.ASSETS / "fgt_hud_obj.bin").read_bytes()
    if not [o for o in s.oam()[6:8] if o["y"] < 224]:
        return None
    cell = D.slot_tiles_vram(s, s.at("ES_V_FGT_OBJ_CHR", "race"), robj["FGT_ROBJ_BADGE"], 4, 2)
    for n in range(1, 7):
        t = hud[f"FGT_HUD_POS_{n}"]
        if cell == sheet[t * 32:(t + 4) * 32] + sheet[(t + 16) * 32:(t + 20) * 32]:
            return n
    raise AssertionError("the badge shows tiles that are no place of the sheet")


def test_the_place_a_race_ends_in_is_saved_and_starts_the_next_grid():
    """The results page writes the race's place to the career (SV_LAST) and
    the battery, and the next race's grid puts the player there. The race is
    ended by its own end-of-race path with a place set (a test aid: the place
    itself is the running order's — a whole race's place and the battery byte
    are checked by test_forge_gt_race_rules.py)."""
    with Session() as s:
        onto_grid(s, 0)
        D.to_green(s)
        s.m.advance(30)
        s.m.write_bytes(W, s.at("US_PLACE", "race"), struct.pack("<H", 2))
        s.m.write_bytes(W, s.at("US_PHASE", "race"), struct.pack("<H", 3))
        s.g.wait_scene(D.SCENE_MENU, max_frames=600, settle=90)
        assert s.g.sav()[SV_LAST] == 2, "the career did not keep the last place"
        at = s.at("ES_S_FGT_SAVE_RAM")
        assert s.battery_bytes()[at + SV_LAST] == 2, "the battery did not keep the last place"
        s.g.tap("a", settle=70)                  # RESULTS -> EVENTS
        for _ in range(8):
            if s.u8("US_PAGE") == play.MP_HOME:
                break
            s.g.tap("b", settle=70)
        s.g.enter_event(1)
        slots = grid_slots(s.u8("US_TRACK"))
        assert (s.g.cars()[0]["X"], s.g.cars()[0]["Y"]) == slots[1], "the next grid does not start the player second"
        assert s.g.race("US_PLACE") == 2


# (the last, PRO TROPHY 2 on HARD from mid-grid: the player's car and rival 3
# side by side for four seconds, 96 contact ticks and the rival shoved onto
# the grass for 156 — the round-4 race audit-2 N4)
@pytest.mark.parametrize("event,last,rocket,hard", [(0, 1, False, False), (3, 1, True, False),
                                                    (5, 1, False, False), (1, 3, True, False),
                                                    (9, 4, False, False), (3, 3, False, False),
                                                    (7, 3, False, True)])
def test_a_player_on_pole_or_mid_grid_does_not_break_the_start(event, last, rocket, hard):
    """SV_LAST = `last`: the player on pole (1) or in mid-grid (the slots
    for 3rd and 4th), the five rivals round it in pace order, each leaving
    the grid on its own column's lane (fgtl_form, fgtl_pass: the rival-AI
    remediation's start maneuver, written with the player at the back).
    Driven by the sweep's script for 30 s, a rocket start on some: no two
    rivals touch — read from the kernel's own contact hold (every rival's
    CF_HIT: lines_watch.kernel_contacts) — every rival leaves its lane for
    its line, none is ever off the tarmac (its CF_SURF and the floor map
    under it), none is put back (a step of more than 24 texels in a frame)
    or counting towards it, every one is past the line and round its lap;
    the player is not rescued. And the rivals see the player's car as
    they see each other (decision 4, N4: they follow it, wait to rejoin
    until it is clear, and do not merge or cut back in across it): rival
    ticks of contact with the player — the kernel's hold with the player's
    box within a push of the rival's — PLAYER_CONTACT at most."""
    import field_sweep as FS
    import lines_watch as LW
    with Session() as s:
        onto_grid(s, event, last=last, hard=hard)
        assert s.g.race("US_PLACE") == last
        track = s.u8("US_TRACK")
        path = s.g.load_path(track)
        floor = LW.Floor(track, play.ASSETS)
        # six cars on six slots: no two boxes touch on the grid (FGT_CAR_RADIUS)
        grid = [(c["X"], c["Y"]) for c in s.g.cars()]
        for i in range(6):
            for j in range(i + 1, 6):
                assert max(abs(grid[i][0] - grid[j][0]), abs(grid[i][1] - grid[j][1])) >= 9, \
                    f"event {event}: cars {i} and {j} share the grid at {grid[i]} / {grid[j]}"
        while s.g.race("US_PHASE") == 0:
            s.m.advance(1, pad1=FS.countdown_pad(s.g, rocket))
        assert s.u16("US_RKT", "race") == (1 if rocket else 0)
        state = {"side": 0, "hold": 0, "flip": 0}
        online = [False] * 6
        off, jumps = [0] * 6, [0] * 6
        rivals_touch, with_player, rescues = [], 0, 0
        prev, tick = s.g.cars(), s.g.race("US_TICKS")
        for t in range(30 * 60):
            pad, _ = FS.pad_for(s.g, prev, path, state)
            s.m.advance(1, pad1=pad)
            cars, now = s.g.cars(), s.g.race("US_TICKS")
            for i, j in LW.kernel_contacts(prev, cars, now - tick):
                if j:
                    rivals_touch.append((t, i, j))
                else:
                    with_player += 1
            rescues += bool(s.g.race("US_EV") & EV_RESCUE)
            for i in range(1, 6):
                c, p = cars[i], prev[i]
                online[i] |= c["LN"] < NL
                off[i] += c["SURF"] >= 2 or LW.offroad(floor.surf(c["X"], c["Y"]))
                jumps[i] += abs(LW.wrap(c["X"] - p["X"])) > 24 or abs(LW.wrap(c["Y"] - p["Y"])) > 24
            prev, tick = cars, now
        cars = s.g.cars()
        assert not rivals_touch, f"rivals touched (frame, car, other; -1 unattributed): {rivals_touch[:8]}"
        assert all(online[1:]), f"a rival never left its lane: {online}"
        assert not any(off), f"rivals off the tarmac (ticks): {off}"
        assert not any(jumps), f"rivals put back (frames): {jumps}"
        assert rescues == 0, "the player was rescued"
        for i, c in enumerate(cars[1:], 1):
            assert c["LAP"] >= 1 and c["WP"] > 20, f"rival {i} is not round its lap: lap {c['LAP']} wp {c['WP']}"
            assert c["STUCK"] == 0, f"rival {i} is counting towards a rescue"
        print(f"event {event} last {last} rocket {rocket} hard {hard}: {with_player} rival ticks of "
              f"contact with the player in 30 s")
        assert with_player <= PLAYER_CONTACT, \
            f"event {event}: {with_player} rival ticks of contact with the player in 30 s"


# --- 2. the rocket start --------------------------------------------------------
def probes():
    out = {}
    for region in ("ntsc", "pal"):
        env = dict(os.environ, SF_REGION=region)
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_rocket_probe.py")],
                           capture_output=True, text=True, env=env, timeout=3600)
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTRKT ")]
        assert r.returncode == 0 and line, f"{region} probe failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
        out[region] = json.loads(line[-1][7:])
    return out


def model_speeds(boost: bool, n: int = 60) -> dict:
    """The player's speed after each racing tick from rest on the throttle,
    the driving model restated (tests/fgt_model.py) — with FGT_BOOST_ACC more
    pull for FGT_BOOST_TICKS ticks if `boost`. Race tick 201 is the first
    that moves (the green is tick 200)."""
    inc = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
    T = M.Rows(M.levels(2))
    st = dict(SPD=0, SPF=0, H=0, VD=0, SURF=0)
    out = {}
    for k in range(n):
        if boost and k < inc["FGT_BOOST_TICKS"]:
            acc = list(T.acc)
            T.acc = [a + inc["FGT_BOOST_ACC"] for a in acc]
            st.update(M.mirror(st, M.JOY_B, T))
            T.acc = acc
        else:
            st.update(M.mirror(st, M.JOY_B, T))
        out[201 + k] = st["SPD"]
    return out


def squeal_pitch() -> int:
    """rocket_squeal's first pitch (VxPITCH), from the sound effects' source
    (assets/fgt_audio/sound-effects.txt) — not from anything the game wrote."""
    text = (SUPERFORGE / "assets" / "fgt_audio" / "sound-effects.txt").read_text()
    body = text.split("=== rocket_squeal ===", 1)[1].split("===", 1)[0]
    return int(body.split("play_pitch $", 1)[1].split()[0], 16)


def test_the_rocket_start_is_a_press_between_the_last_beep_and_the_green():
    """B first pressed in the window — from the last beep's tick to the
    green's — and held: three quarters of a second of more pull, tick for
    tick what the model says, cued on the first racing tick: EV_BOOST, and
    the SOUND — an effect voice of the S-DSP starts rocket_squeal (its pitch
    from the effect's source) on that frame or the next and holds it at
    least a fifth of a second, where the low-priority squeal used to wait
    for the start's cue to end and sound after the boost (audit-1 A1-2).
    Held from before the beep, pressed after the green, pressed twice in the
    window (mashing), or let go before the green: nothing — the model's
    ordinary launch, tick for tick, and no squeal. And a PAL console gives
    every case the same speed on every tick both show."""
    p = probes()
    plain, boosted = model_speeds(False), model_speeds(True)
    pitch = squeal_pitch()
    for region in ("ntsc", "pal"):
        r = p[region]
        srcs = set()
        for case in ("inside", "beep", "green"):
            c = r[case]
            assert c["rkt"] == 1 and c["boost0"] > 0, f"{region} {case}: no boost ({c['rkt']}, {c['boost0']})"
            assert c["ev_boost"] == 201, f"{region} {case}: the cue came on tick {c['ev_boost']}"
            for t, v in zip(c["ticks"], c["spd"]):
                assert v == boosted[t], f"{region} {case}: tick {t} speed {v}, the model says {boosted[t]}"
            f0 = c["ev_frame"] - 1                       # index of EV_BOOST's frame
            onset = [(k, vi) for k in (f0, f0 + 1) for vi, (_s, pt, env) in enumerate(c["voices"][k])
                     if pt == pitch and env > 0]
            assert onset, f"{region} {case}: no effect voice took up the squeal by the frame after " \
                          f"the cue: {c['voices'][f0:f0 + 3]}"
            k, vi = onset[0]
            src = c["voices"][k][vi][0]
            srcs.add(src)
            held = next((j for j in range(k, len(c["voices"])) if c["voices"][j][vi][0] != src
                         or c["voices"][j][vi][2] == 0), len(c["voices"])) - k
            fps = 50 if region == "pal" else 60
            assert held >= fps // 5, f"{region} {case}: the squeal held its voice {held} frames"
        assert len(srcs) == 1
        for case in ("before", "after", "mash", "letgo"):
            c = r[case]
            assert c["boost0"] == 0 and c["ev_boost"] is None, f"{region} {case}: a boost was given"
            for t, v in zip(c["ticks"], c["spd"]):
                assert v == plain[t], f"{region} {case}: tick {t} speed {v}, the model says {plain[t]}"
            assert not any(s in srcs and env > 0 for fr in c["voices"] for s, _p, env in fr), \
                f"{region} {case}: a squeal with no boost"
        assert r["mash"]["rkt"] == 2 and r["before"]["rkt"] == 0
    for case in p["ntsc"]:
        if case == "region":
            continue
        n = dict(zip(p["ntsc"][case]["ticks"], p["ntsc"][case]["spd"]))
        q = dict(zip(p["pal"][case]["ticks"], p["pal"][case]["spd"]))
        common = sorted(set(n) & set(q))
        assert len(common) >= 40
        assert all(n[t] == q[t] for t in common), f"{case}: PAL and NTSC differ"
    # obvious: half a second after the green the boosted car is this much
    # quicker (8.8 texels a tick: 29 ticks of FGT_BOOST_ACC, about 54 km/h)
    gain = boosted[230] - plain[230]
    assert 130 <= gain <= 160, f"the boost's gain at half a second: {gain} (8.8 texels a tick)"


def start_lead(event: int, last: int, rocket: bool) -> dict:
    """A real start (the event's field on the grid, the player on the slot
    for last place `last`), the throttle pressed 30 ticks before the green
    (`rocket`) or on the green's tick, held, steered by the sweep's script:
    every car's progress along the grid's heading (texels from the player's
    slot) at race tick 200 + t for each t in 30..180."""
    import field_sweep as FS
    import math
    with Session() as s:
        onto_grid(s, event, last=last, model=FS.CLASS_CAR[event])
        path = s.g.load_path(s.u8("US_TRACK"))
        c0 = s.g.cars()[0]
        h = c0["H"] / 65536.0 * 2 * math.pi
        fx, fy = math.sin(h), -math.cos(h)
        while s.g.race("US_PHASE") == 0:
            s.m.advance(1, pad1={"b": True} if rocket and s.g.race("US_TIMER") - 1 <= 30 else {})
        state = {"side": 0, "hold": 0, "flip": 0}
        out = {"rkt": s.u16("US_RKT", "race")}
        while s.g.race("US_TICKS") < 200 + 180:
            pad, _ = FS.pad_for(s.g, s.g.cars(), path, state)
            pad["b"], _ = True, pad.pop("y", None)
            s.m.advance(1, pad1=pad)
            out[s.g.race("US_TICKS") - 200] = [
                (((c["X"] - c0["X"] + 2048) % 4096 - 2048) * fx + ((c["Y"] - c0["Y"] + 2048) % 4096 - 2048) * fy)
                for c in s.g.cars()]
        return out


@pytest.mark.parametrize("event", [0, 9])
def test_a_nailed_start_pulls_away_from_the_cars_beside(event):
    """The owner: "it should be pretty obvious when you nail the start time
    as you accelerate away from the pack". From mid-grid (the slot for 3rd)
    with the event's field: the car beside and a row ahead (slot 2nd, the
    field's second quickest, rival 4) stays ahead of a plain start through
    the first second; a rocket start is ahead of it by more than a car's
    length (2 x FGT_CAR_RADIUS) at one second, and the player is at least
    40 texels (two grid rows) further up the road than from a plain start
    at two seconds. Read: every car's world position, both starts."""
    radius = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["FGT_CAR_RADIUS"]
    plain, rocket = start_lead(event, 3, False), start_lead(event, 3, True)
    assert plain["rkt"] == 0 and rocket["rkt"] == 1
    lead = {k: {t: r[t][0] - r[t][4] for t in (60, 120)} for k, r in (("plain", plain), ("rocket", rocket))}
    print(f"event {event}: lead over rival 4 (texels) at 1 s / 2 s: {lead}; "
          f"gain at 1 s / 2 s: {rocket[60][0] - plain[60][0]:+.0f} / {rocket[120][0] - plain[120][0]:+.0f}")
    assert lead["plain"][60] < 0, f"a plain start was past rival 4 at one second ({lead['plain'][60]:+.0f})"
    assert lead["rocket"][60] > 2 * radius, f"the rocket start is {lead['rocket'][60]:+.0f} texels on rival 4 at one second"
    assert rocket[120][0] - plain[120][0] >= 40, \
        f"the rocket start gained {rocket[120][0] - plain[120][0]:+.0f} texels in two seconds"


# --- 4. difficulty -----------------------------------------------------------------
def resolved(model, tune, driver, hard=False):
    """A rival's stat rows, pace and top speed as fgtr_arm resolves them,
    worked out in Python from the catalogue (field_design.Tables)."""
    import field_design as FD
    r = FD.tables().car(model, tune, driver)
    return {"MODEL": model, "ACCROW": r["ACCROW"], "AISPD": r["AISPD"], "AITOP": r["AITOP"]}


@pytest.mark.parametrize("event,hard", [(0, False), (0, True), (3, False), (3, True), (11, True)])
def test_each_setting_races_its_own_field(event, hard):
    """NORMAL races the event's field (gen_game_data EVENTS), HARD its HARD
    field (HARD_FIELDS): every rival's model, acceleration row, corner pace
    and top speed as the race resolved them, against the catalogue worked
    out in Python. And the catch-up switch: off on HARD and on the all-out
    circuit (NEON HARBOR, event 3), on otherwise."""
    field = (CAT.HARD_FIELDS if hard else [e[5] for e in CAT.EVENTS])[event]
    with Session() as s:
        onto_grid(s, event, hard=hard)
        cars = s.g.cars()
        for k, (m, tu, _p, d) in enumerate(field, 1):
            want = resolved(m, tu, d)
            got = {f: cars[k][f] for f in want}
            got["MODEL"] &= 7
            assert got == want, f"event {event} hard {hard}: rival {k} {got}, the catalogue says {want}"
        nocatch = s.u16("US_NOCATCH", "race")
        allout = CAT.EVENTS[event][1] in CAT.ALL_OUT_TRACKS
        assert bool(nocatch) == (hard or allout), f"event {event} hard {hard}: US_NOCATCH {nocatch}"


@pytest.mark.parametrize("event,hard,eases", [(0, False, True), (0, True, False), (3, False, False)])
def test_the_leaders_ease_only_on_normal_off_the_all_out_circuit(event, hard, eases):
    """The player sits on the grid after the green (no throttle: never
    rescued) while the field drives away. A rival eight waypoints or more
    ahead is eased (its CF_TGTE under its line's pace CF_TGT) on NORMAL; on
    HARD and on NEON HARBOR on NORMAL its pace is never eased."""
    with Session() as s:
        onto_grid(s, event, hard=hard)
        D.to_green(s)
        eased = 0
        for _ in range(25 * 60 // 4):
            s.m.advance(4)
            cars = s.g.cars()
            eased += sum(c["TGTE"] != c["TGT"] for c in cars[1:])
        ahead = max(c["WP"] for c in s.g.cars()[1:])
        assert ahead >= 20, "the field did not get away"
        assert (eased > 0) == eases, f"event {event} hard {hard}: {eased} eased reads"


def test_hard_holds_a_rescued_car_and_the_run_off_holds_it_slower():
    """HARD, the player's own penalties: after a rescue (SELECT) the car sits
    at rest for FGT_HARD_HOLD ticks with B held, where NORMAL pulls away at
    once; and on grass the car is held to FGT_GRASS_CAP_HARD, NORMAL to
    FGT_GRASS_CAP. Read: the player's speed, tick by tick."""
    inc = D.equates(D.GEN / "fgt_game.inc")
    hold = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["FGT_HARD_HOLD"]
    out = {}
    for hard in (False, True):
        with Session() as s:
            onto_grid(s, 0, hard=hard)
            D.rivals_away(s)
            D.to_green(s, pad={})
            s.m.advance(120, pad1={"b": True})
            s.m.advance(2, pad1={"b": True, "select": True})
            spd = []
            for _ in range(hold + 20):
                s.m.advance(1, pad1={"b": True})
                spd.append(s.g.cars()[0]["SPD"])
            out[hard] = spd
            # ---- grass: the car put on a grass tile beside the road at speed
            tr = D.Track(s.u8("US_TRACK"))
            c = s.g.cars()[0]
            gx, gy = tr.nearest(c["X"], c["Y"], 2)
            base = s.at("US_CARS", "race")
            cap = inc["FGT_GRASS_CAP_HARD" if hard else "FGT_GRASS_CAP"]
            # (put on it a little over its cap: the drag takes 0.02 a tick)
            for name, v in (("X", gx), ("OX", gx), ("Y", gy), ("OY", gy), ("SPD", cap + 48), ("SURF", 2)):
                s.m.write_bytes(W, base + FIELD[name] * 12, struct.pack("<H", v))
            caps = []
            for _ in range(60):
                s.m.advance(1, pad1={"b": True})
                c = s.g.cars()[0]
                if c["SURF"] == 2:
                    caps.append(c["SPD"])
            out[("grass", hard)] = caps
    first_move = {h: next(i for i, v in enumerate(out[h]) if v > 0) for h in (False, True)}
    assert first_move[False] <= 2, f"NORMAL: the rescued car waited {first_move[False]} ticks"
    assert hold - 2 <= first_move[True] <= hold + 2, f"HARD: the rescued car waited {first_move[True]} ticks, not {hold}"
    for hard, cap in ((False, inc["FGT_GRASS_CAP"]), (True, inc["FGT_GRASS_CAP_HARD"])):
        sp = out[("grass", hard)]
        assert len(sp) >= 30, f"hard {hard}: the car was not held on the grass"
        tail = sp[-10:]
        assert max(tail) <= cap + inc["FGT_GRASS_DRAG"] and min(tail) >= cap - 2 * inc["FGT_GRASS_DRAG"], \
            f"hard {hard}: on the grass at {tail}, the cap is {cap}"


# --- 1. NEON HARBOR's dog-leg ----------------------------------------------------
def dog_leg_waypoints() -> tuple:
    """(W0, W1): the racing line's waypoints about 620 texels before the
    dog-leg's first corner and about 430 past its second, from the circuit's
    definition (art/fgt/tracks/track_defs.py through trackgeom)."""
    sys.path.insert(0, str(SUPERFORGE / "art" / "fgt" / "tracks"))
    import trackgeom as TG
    import track_defs
    cl = TG.from_def(track_defs.TRACKS[2])
    n = int(round(cl.length / TG.PATH_STEP))
    step = cl.length / n
    arcs = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    return int(round(arcs[7][0] / step)) - 13, int(round(arcs[8][1] / step)) + 9


def through_the_dog_leg(s: Session, w0: int, w1: int, k: int, brake_at=None, brake_to=0) -> tuple:
    """The player's car put on waypoint w0 at its top speed, facing along the
    line, and driven to w1: steering at the waypoint k ahead, the throttle
    held — or, from waypoint `brake_at` until w1, braking down to `brake_to`
    and holding it. Returns (ticks to w1 or None, ticks with a wall event)."""
    path = s.g.load_path(2)
    n = len(path)
    base = s.at("US_CARS", "race")
    vmax = s.g.cars()[0]["VMAX"]
    x, y, hd = path[w0][0], path[w0][1], path[w0][2]
    for name, v in (("X", x), ("Y", y), ("OX", x), ("OY", y), ("FX", 128), ("FY", 128),
                    ("H", hd << 8), ("VD", hd << 8), ("SPD", vmax), ("SPF", 0),
                    ("WP", (w0 - 1) % n), ("STUCK", 0), ("LOST", 0)):
        s.m.write_bytes(W, base + FIELD[name] * 12, struct.pack("<H", v))
    walls = 0
    for t in range(1, 1500):
        c = s.g.cars()[0]
        if c["WP"] == w1:
            return t, walls
        tx, ty = path[(c["WP"] + k) % n][:2]
        pad = D.steer_to(c, tx, ty, dead=1.2)
        ahead = (c["WP"] - brake_at) % n if brake_at is not None else n
        if ahead < n // 2 and c["SPD"] > brake_to:
            pad["y"] = True
        else:
            pad["b"] = True
        s.m.advance(1, pad1=pad)
        walls += bool(s.g.race("US_EV") & EV_WALL)
    return None, walls


def test_the_dog_leg_cannot_be_taken_flat_out():
    """The owner: lengthen NEON HARBOR's one short S-curve "just enough to
    make slowing down there not optional". The event's own car (STREET CUP 1:
    the HALCYON C, no parts) put on the line about 620 texels before the
    dog-leg at its top speed, the rivals parked away, and driven through it
    to a waypoint past it, timed in race ticks: flat out (the throttle held,
    steering at the line 1, 2 or 3 waypoints ahead: its quickest) against
    braking (to one of five speeds from one of three waypoints: its
    quickest). Flat out is at least a quarter of a second slower. (Before
    the change it was within 0.1 s of the quickest braked run: the record,
    section 2.) What this does NOT claim (audit-1 A1-1, the scope the owner
    kept: no change to the walls): in a quicker car — PRO TROPHY 3's NOVALUX
    S, a MERIDIAN GT, a fully upgraded HALCYON — flat out riding the walls is
    still the quicker way through; this test is the event's own car's."""
    w0, w1 = dog_leg_waypoints()
    with Session() as s:
        onto_grid(s, 3, model=2)
        D.to_green(s)
        D.rivals_away(s)
        flat = [through_the_dog_leg(s, w0, w1, k) for k in (1, 2, 3)]
        braked = [through_the_dog_leg(s, w0, w1, 2, w0 + wb, vb)
                  for wb in (6, 9, 12) for vb in (420, 540, 660, 780, 900)]
    f = min(t for t, _w in flat if t)
    b = min(t for t, _w in braked if t)
    print(f"the dog-leg: flat out {f} ticks {flat}, braked {b} ticks")
    assert f >= b + 15, f"flat out ({f} ticks) is not a quarter of a second slower than braking ({b})"


# --- SAKURA RING's bus-stop (phase 2) ------------------------------------------------
def bus_stop_waypoints() -> tuple:
    """(W0, W1, END): the racing line's waypoints about 620 texels before the
    bus-stop's first corner, about 430 past its last, and its last corner's
    end — from the circuit's definition (art/fgt/tracks/track_defs.py)."""
    sys.path.insert(0, str(SUPERFORGE / "art" / "fgt" / "tracks"))
    import trackgeom as TG
    import track_defs
    cl = TG.from_def(track_defs.TRACKS[4])
    n = int(round(cl.length / TG.PATH_STEP))
    step = cl.length / n
    arcs = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    return int(round(arcs[3][0] / step)) - 13, int(round(arcs[6][1] / step)) + 9, int(round(arcs[6][1] / step))


def through_the_bus_stop(s: Session, w0: int, w1: int, end: int, k: int, lat: float,
                         brake_at=None, brake_to=0) -> tuple:
    """The player's car put on waypoint w0 at its top speed, facing along the
    line, and driven to w1, steering at the waypoint k ahead `lat` texels to
    the right of the line: the throttle held throughout — or from waypoint
    `brake_at` to the bus-stop's end braking down to `brake_to` and holding
    it, then the throttle. Returns (ticks to w1 or None, ticks off the road,
    the least speed)."""
    import math
    path = s.g.load_path(4)
    n = len(path)
    base = s.at("US_CARS", "race")
    vmax = s.g.cars()[0]["VMAX"]
    x, y, hd = path[w0][0], path[w0][1], path[w0][2]
    for name, v in (("X", x), ("Y", y), ("OX", x), ("OY", y), ("FX", 128), ("FY", 128),
                    ("H", hd << 8), ("VD", hd << 8), ("SPD", vmax), ("SPF", 0),
                    ("WP", (w0 - 1) % n), ("STUCK", 0), ("LOST", 0)):
        s.m.write_bytes(W, base + FIELD[name] * 12, struct.pack("<H", v))
    off, vmin = 0, 1 << 16
    for t in range(1, 1500):
        c = s.g.cars()[0]
        if c["WP"] == w1:
            return t, off, vmin
        if brake_at is not None and (c["WP"] - end) % n < n // 2:
            brake_at = None                              # past the bus-stop: throttle
        tx, ty, th = path[(c["WP"] + k) % n][:3]
        th *= 2 * math.pi / 256
        pad = D.steer_to(c, tx + math.cos(th) * lat, ty + math.sin(th) * lat, dead=1.2)
        if brake_at is not None and (c["WP"] - brake_at) % n < n // 2 and c["SPD"] > brake_to:
            pad["y"] = True
        else:
            pad["b"] = True
        s.m.advance(1, pad1=pad)
        off += c["SURF"] >= 2
        vmin = min(vmin, c["SPD"])
    return None, off, vmin


def late15_through_the_bus_stop(s: Session, w0: int, w1: int, held: bool) -> tuple:
    """The player's car put on waypoint w0 at its top speed, facing along the
    line, and driven to w1 by field_sweep's late15 driver (the bracket's
    wall-rider: brakes as late does, carries 15 % over the line's advised
    corner speed) — as it drives, or with its brake never pressed and the
    throttle held (`held`). Returns (ticks to w1 or None, ticks off the
    road, the least speed)."""
    import field_sweep as FS
    path = s.g.load_path(4)
    n = len(path)
    base = s.at("US_CARS", "race")
    vmax = s.g.cars()[0]["VMAX"]
    x, y, hd = path[w0][0], path[w0][1], path[w0][2]
    for name, v in (("X", x), ("Y", y), ("OX", x), ("OY", y), ("FX", 128), ("FY", 128),
                    ("H", hd << 8), ("VD", hd << 8), ("SPD", vmax), ("SPF", 0),
                    ("WP", (w0 - 1) % n), ("STUCK", 0), ("LOST", 0)):
        s.m.write_bytes(W, base + FIELD[name] * 12, struct.pack("<H", v))
    state = {"side": 0, "hold": 0, "flip": 0, "driver": "late15"}
    off, vmin = 0, 1 << 16
    for t in range(1, 2000):
        cars = s.g.cars()
        c = cars[0]
        if c["WP"] == w1:
            return t, off, vmin
        pad, _b = FS.pad_for(s.g, cars, path, state)
        if held:
            pad.pop("y", None)
            pad["b"] = True
        s.m.advance(1, pad1=pad)
        off += c["SURF"] >= 2
        vmin = min(vmin, c["SPD"])
    return None, off, vmin


def test_sakuras_bus_stop_cannot_be_cut_or_run_wide():
    """The owner on SAKURA RING (ROOKIE CUP 3, PRO TROPHY 2): the cut across
    the grass between the bus-stop's bends could be taken with no penalty,
    and no off-tarmac line through it may beat braking. Phase 2: the
    bus-stop is deeper (126 texels, 56° sides) and walled at its kerbs on
    both sides — the pocket it encloses and the outside of its bends and
    flat (track_defs.py `pockets`, scene_core.Fields). The car the owner
    named — the SPARRA RS with its best two parts (builds.plus2) — put on
    the line ~620 texels before the bus-stop at its top speed, the rivals
    parked, and driven to a waypoint past it, timed in race ticks. The best
    BRAKED run (down to 620 or 680/256 texel a tick from two waypoints
    before the bus-stop, on the line or 8 texels out) is at least CUT_MARGIN
    quicker than every line that holds the throttle: the cut into the
    pocket and the wall-scrape (aims 8..32 texels to its side, 2 or 3
    waypoints ahead), the wide line (aims 8..24 texels out), the line
    itself, and late15 with its throttle held — every one of them that is
    off the road for OFF_TARMAC ticks or more (on the run-off strip or a
    wall); and every held line gets through (a car on the wall drives off
    it and rejoins). A held line that stays on the tarmac (a few ticks on
    the kerb's strip) is a racing line, not a shortcut, and is not held to
    it. Measured on the final build (the record §2): braked 455, the
    quickest off-tarmac held line 487."""
    import builds as BB
    CUT_MARGIN = 15                                   # ticks: a quarter of a second
    OFF_TARMAC = 15                                   # ticks off the road: a line that left it
    w0, w1, end = bus_stop_waypoints()
    parts = BB.plus2(1)
    with Session() as s:
        onto_grid(s, 2, model=1, parts=sum(1 << p for p in parts))
        D.to_green(s)
        D.rivals_away(s)
        held = late15_through_the_bus_stop(s, w0, w1, held=True)
        braked = [through_the_bus_stop(s, w0, w1, end, 2, lat, w0 + wb, vb)
                  for lat, wb in ((0, 11), (8, 14)) for vb in (620, 680)]
        flat = {(k, lat): through_the_bus_stop(s, w0, w1, end, k, lat)
                for k in (2, 3) for lat in (0, -8, -16, -24, -32, 8, 16, 24)}
    best = min(r[0] for r in braked if r[0])
    print(f"the bus-stop, {BB.describe(1, parts)}: braked {braked}; late15 held {held}; flat {flat}")
    for what, r in [("late15 held", held)] + [(f"flat out aiming {a}", r) for a, r in flat.items()]:
        assert r[0] is not None, f"{what} was left on the wall: {r}"
        if r[1] >= OFF_TARMAC:                        # a line OFF the tarmac or on a wall
            assert r[0] >= best + CUT_MARGIN, \
                f"{what} ({r}) is not {CUT_MARGIN} ticks slower than the best braked run ({best})"


# --- what a career can bring (round 4's remediation; phase 2) --------------------------
# The builds come from the catalogue (tools/fgt/builds.py) and each one's
# driver from the measured solo laps (tools/fgt/solo_laps.json: the best of
# the bracket on that circuit) — tuning audit-2 A2-3: round 4's were typed
# by hand (ALLOUT_REACH, HARD_PURSE, HARD_UPGRADED) and went stale when the
# catalogue changed.
import builds as B  # noqa: E402
import field_design as FD  # noqa: E402


def best_driver(event: int, model: int, parts) -> str:
    """the bracket driver quickest alone in that build on the event's circuit."""
    return FD.player(FD.load_laps(), CAT.EVENTS[event][1], model, parts)[1]


def allout_reach(event: int) -> tuple:
    """NEON HARBOR: the quickest car a new career can bring with one or two
    parts — every car of the event's class or a lower one with its best
    pair (builds.reach) — by measured lap, and its quickest driver."""
    (_t, driver), model, parts = FD.rules(event, FD.load_laps())["reach"]
    return model, tuple(parts), driver


def sweep_race(event: int, model: int, parts: tuple, driver: str, hard: bool = False) -> tuple:
    """A whole race on the emulator (tools/fgt/field_sweep.py --laps, its own
    process): the player's place (US_RES_PLACE) and each rival's flag
    against the player's (s; + = ahead of it)."""
    cmd = [sys.executable, str(SUPERFORGE / "tools" / "fgt" / "field_sweep.py"), str(event), "--laps",
           "--driver", driver, "--car", str(model), "--parts", ",".join(str(p) for p in parts)]
    if hard:
        cmd.append("--hard")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600, cwd=SUPERFORGE)
    assert r.returncode == 0, f"field_sweep failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    head = [ln for ln in r.stdout.splitlines() if ln.startswith("event ")][-1]
    flag = [ln for ln in r.stdout.splitlines() if ln.strip().startswith("flag ")][-1].split()[2:]
    return int(head.split("place ")[1].split()[0]), flag


@pytest.mark.parametrize("event", [3, 8])
def test_no_car_a_new_career_brings_wins_on_neon_harbor(event):
    """The owner: on NEON HARBOR no car a new career can have with one or
    two parts may win — every car of the event's class or a lower one, each
    with its best two parts, GLACIER X4 and BISON V8 included. The quickest
    of them by measured lap (allout_reach), raced whole by its quickest
    bracket driver: it finishes behind the leader (US_RES_PLACE 2 or worse,
    the pole car's flag ahead)."""
    model, parts, driver = allout_reach(event)
    place, flag = sweep_race(event, model, parts, driver)
    print(f"event {event}: {B.describe(model, parts)}, {driver}: place {place}, flags {flag}")
    assert place >= 2, f"event {event}: the {CAT.CARS[model][0]} with parts {parts} won"
    assert flag[4] != "-" and float(flag[4]) > 0, f"event {event}: the leader was not ahead ({flag})"


@pytest.mark.parametrize("event", [0, 1, 2])
def test_hard_is_not_won_with_the_starting_purse(event):
    """HARD, "a hard mode that will definitely try your patience": the
    quickest build a new career's 12,000 CR buys (builds.purse), by its
    quickest bracket driver, does not win any of HARD's first three events
    — but is on the podium, so the career goes on. Read: US_RES_PLACE of a
    whole race."""
    model, parts = B.purse()
    driver = best_driver(event, model, parts)
    place, flag = sweep_race(event, model, parts, driver, hard=True)
    print(f"HARD event {event}, the purse's {B.describe(model, parts)}, {driver}: place {place} {flag}")
    assert 2 <= place <= 3, f"the starting purse's car finished {place}"


@pytest.mark.parametrize("event", [0, 11])
def test_hard_is_won_with_upgrades(event):
    """HARD, the owner's rule: each event is winnable after the earnings a
    player would plausibly have by then (builds.career: the purse, a win of
    each event before, six second places in this one, the money spent on
    the cars and parts it bought on the way), and the GRAND FINAL by the
    best car at its ceiling. The build that model has at ROOKIE CUP 1 (a
    SPARRA RS with three parts) and at the GRAND FINAL (the AEGIR LM with its
    works parts — the best car at its ceiling), by its quickest bracket
    driver, WINS the whole race (US_RES_PLACE 1). (This was a strict xfail
    through tuning phase 1 and XPASSed on int3, where a SPARRA RS with five
    parts, 19,700 CR — more than the model's 17,300 — won by 0.92 s: phase 2
    decided from the rule that a build at or above the model's money must
    win, and the fields were designed so that the model's build does.)"""
    model, parts = B.plausible(event)
    if event == len(CAT.EVENTS) - 1:
        aegir = max(range(len(CAT.CARS)), key=lambda m: CAT.CARS[m][5])
        assert (model, tuple(parts)) == (aegir, B.ceiling(aegir)), "the GRAND FINAL's build is not the best car maxed"
    driver = best_driver(event, model, parts)
    place, flag = sweep_race(event, model, parts, driver, hard=True)
    print(f"HARD event {event}, {B.describe(model, parts)}, {driver}: place {place} {flag}")
    assert place == 1, f"HARD event {event}: the plausible build finished {place} ({flag})"
