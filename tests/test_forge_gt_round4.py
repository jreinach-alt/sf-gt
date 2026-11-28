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
SURF_PAINT = 6        # painted run-off (tools/fgt/tracks_convert.py SURFACES "pit"): the kernel drives it as road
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


def ahead_of_player(p: dict, r: dict) -> float:
    """texels car r is ahead of the player's car p along p's heading (< 0: behind)."""
    import math
    import lines_watch as LW
    h = p["H"] / 65536.0 * 2 * math.pi
    return LW.wrap(r["X"] - p["X"]) * math.sin(h) - LW.wrap(r["Y"] - p["Y"]) * math.cos(h)


# (the last, PRO TROPHY 2 on HARD from mid-grid: the player's car and rival 3
# side by side for four seconds, 96 contact ticks and the rival shoved onto
# the grass for 156 — the round-4 race audit-2 N4)
# (int21) each case names the layout it races (events 6..11 race their
# circuits' revisit layouts: WORLD GP 1 the second wash, PRO TROPHY 2 SAKURA
# RING's second bus-stop) — the start is the event's own, whatever its floor
START_CASES = [(0, 1, False, False), (3, 1, True, False), (5, 1, False, False), (1, 3, True, False),
               (9, 4, False, False), (3, 3, False, False), (7, 3, False, True)]


@pytest.mark.parametrize("event,last,rocket,hard", START_CASES,
                         ids=[D.event_id(e, None, f"last{la}", "rocket" if r else "plain", "hard" if h else "normal")
                              for e, la, r, h in START_CASES])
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
    box within a push of the rival's — PLAYER_CONTACT at most, counting
    only the contacts a RIVAL initiates: the rival level with the player's
    car or behind it along the player's heading. (int11, the int10 audit-1
    A1-3: on ROOKIE CUP 1 from pole all 25 counted ticks were the leader 7-12
    texels AHEAD of the player — the sweep's script driving into the back of
    it on the throttle; the test is of the rivals' awareness, not the
    script's.)"""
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
        rivals_touch, with_player, rescues, player_into = [], 0, 0, 0
        prev, tick = s.g.cars(), s.g.race("US_TICKS")
        for t in range(30 * 60):
            pad, _ = FS.pad_for(s.g, prev, path, state)
            s.m.advance(1, pad1=pad)
            cars, now = s.g.cars(), s.g.race("US_TICKS")
            for i, j in LW.kernel_contacts(prev, cars, now - tick):
                if j:
                    rivals_touch.append((t, i, j))
                elif ahead_of_player(cars[0], cars[i]) > 0:
                    player_into += 1           # (the player's car ran into it)
                else:
                    with_player += 1
            rescues += bool(s.g.race("US_EV") & EV_RESCUE)
            for i in range(1, 6):
                c, p = cars[i], prev[i]
                online[i] |= c["LN"] < NL
                off[i] += 2 <= c["SURF"] <= 4 or LW.offroad(floor.surf(c["X"], c["Y"]))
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
              f"contact with the player in 30 s (and {player_into} with the player's car running "
              f"into a rival ahead of it)")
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
    T = M.Rows(M.levels(2), 2)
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


@pytest.mark.parametrize("event", [0, 9], ids=D.event_id)     # (int21: WORLD GP 1 on RED MESA's revisit)
def test_a_nailed_start_pulls_away_from_the_cars_beside(event):
    """The owner: "it should be pretty obvious when you nail the start time
    as you accelerate away from the pack". From mid-grid (the slot for 3rd)
    with the event's field, against the car beside and a row ahead (slot
    2nd, the field's second quickest, rival 4): a rocket start is clear of
    it by more than a car's length (2 x FGT_CAR_RADIUS) at one second, and
    the player is at least 40 texels (two grid rows) further up the road
    than from a plain start at two seconds — while a plain start is NOT
    clear of it at one second (the clear lead is the nailed start's).
    Read: every car's world position, both starts; every assertion is
    reported before the test fails.

    (int11, the int10 audit-1 A1-3: the plain-start premise was "rival 4
    stays AHEAD of a plain start through the first second". Since the
    gearing (int9) WORLD GP 1's class car launches as quickly as rival 4
    and was level with it at one second (0 texels), so the test stopped
    before the rocket's own assertions, which held: +32 at 1 s, +52 at
    2 s. What the premise is for is that a plain start is not already
    clear of the pack.)"""
    radius = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")["FGT_CAR_RADIUS"]
    plain, rocket = start_lead(event, 3, False), start_lead(event, 3, True)
    assert plain["rkt"] == 0 and rocket["rkt"] == 1
    lead = {k: {t: r[t][0] - r[t][4] for t in (60, 120)} for k, r in (("plain", plain), ("rocket", rocket))}
    gain = rocket[120][0] - plain[120][0]
    print(f"event {event}: lead over rival 4 (texels) at 1 s / 2 s: {lead}; "
          f"gain at 1 s / 2 s: {rocket[60][0] - plain[60][0]:+.0f} / {gain:+.0f}")
    bad = []
    if not lead["rocket"][60] > 2 * radius:
        bad.append(f"the rocket start is {lead['rocket'][60]:+.0f} texels on rival 4 at one second "
                   f"(not a car's length, {2 * radius})")
    if not gain >= 40:
        bad.append(f"the rocket start gained {gain:+.0f} texels in two seconds")
    if not lead["plain"][60] <= 2 * radius:
        bad.append(f"a plain start was already clear of rival 4 at one second ({lead['plain'][60]:+.0f})")
    assert not bad, "; ".join(bad)


# --- 4. difficulty -----------------------------------------------------------------
def resolved(model, tune, driver, hard=False):
    """A rival's stat rows, pace and top speed as fgtr_arm resolves them,
    worked out in Python from the catalogue (field_design.Tables)."""
    import field_design as FD
    r = FD.tables().car(model, tune, driver)
    return {"MODEL": model, "ACCROW": r["ACCROW"], "AISPD": r["AISPD"], "AISPDD": r["AISPDD"],
            "AITOP": r["AITOP"]}


SETTING_CASES = [(0, False), (0, True), (3, False), (3, True), (11, True)]


@pytest.mark.parametrize("event,hard", SETTING_CASES,
                         ids=[D.event_id(e, None, "hard" if h else "normal") for e, h in SETTING_CASES])
def test_each_setting_races_its_own_field(event, hard):
    """NORMAL races the event's field (gen_game_data EVENTS), HARD its HARD
    field (HARD_FIELDS): every rival's model, acceleration row, corner pace
    and top speed as the race resolved them, against the catalogue worked
    out in Python. And the rubber band's switches (fgtr_arm): HARD's row of
    the table on HARD, NORMAL's on NORMAL (US_RBTAB); on the all-out circuit
    (NEON HARBOR, event 3) one level milder — HARD's row on NORMAL, and
    (int22) the third, milder row on HARD (until int22 off: US_NOCATCH bit
    0, now clear on every level under MAX)."""
    field = (CAT.HARD_FIELDS if hard else [e[5] for e in CAT.EVENTS])[event]
    with Session() as s:
        onto_grid(s, event, hard=hard)
        cars = s.g.cars()
        for k, (m, tu, _p, d) in enumerate(field, 1):
            want = resolved(m, tu, d)
            got = {f: cars[k][f] for f in want}
            got["MODEL"] &= 7
            got["ACCROW"] = tuple(s.g.accrow(cars[k]["ACCROW"]))   # (int9: the row the arm built)
            assert got == want, f"event {event} hard {hard}: rival {k} {got}, the catalogue says {want}"
        nocatch, rbtab = s.u16("US_NOCATCH", "race"), s.u16("US_RBTAB", "race")
        allout = CAT.EVENTS[event][1] in CAT.ALL_OUT_TRACKS
        assert nocatch == 0, f"event {event} hard {hard}: US_NOCATCH {nocatch}"
        want = CAT.RB_ROWS.index("HARD ALL-OUT" if hard and allout else "HARD" if hard or allout else "NORMAL")
        assert rbtab == want * CAT.RB_N, f"event {event} hard {hard}: US_RBTAB {rbtab}"


@pytest.mark.parametrize("event,hard,eases", [(0, False, True), (0, True, True), (3, False, True), (3, True, True)])
def test_the_leaders_ease_on_normal_and_hard_and_on_the_all_out_circuit(event, hard, eases):
    """The player sits on the grid after the green (no throttle: never
    rescued) while the field drives away. A rival well ahead is eased (its
    CF_TGTE under its line's pace CF_TGT) on NORMAL and (the rubber-band
    pass) on HARD; on NEON HARBOR, the all-out circuit, on NORMAL (HARD's
    row) and (int22: until then never) on HARD, by its milder row."""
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
    # (int9) W0 is in the Warehouse split since it was built: the car is put
    # on its left-hand branch (the outside of the dog-leg, the line's side)
    x, y = (int(round(v)) for v in play.aim(path, w0, None, side=-1))
    hd = path[w0][2]
    for name, v in (("X", x), ("Y", y), ("OX", x), ("OY", y), ("FX", 128), ("FY", 128),
                    ("H", hd << 8), ("VD", hd << 8), ("SPD", vmax), ("SPF", 0),
                    ("WP", (w0 - 1) % n), ("STUCK", 0), ("LOST", 0)):
        s.m.write_bytes(W, base + FIELD[name] * 12, struct.pack("<H", v))
    walls = 0
    for t in range(1, 1500):
        c = s.g.cars()[0]
        if c["WP"] == w1:
            return t, walls
        tx, ty = play.aim(path, c["WP"] + k, c)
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
        # (int11) and later, finer: NEON's pavement is wall since int11, and
        # the grid above, whose best braked line ran over it (563 at int10),
        # now rides the wall (620). int11's converged probe (151 runs) finds
        # the clean braked line from W0 + 11 at 0.68 of the top speed (533,
        # releasing at the dog-leg's end; held to W1 as here, 563 against
        # flat out's 626)
        vmax = s.g.cars()[0]["VMAX"]
        braked += [through_the_dog_leg(s, w0, w1, 2, w0 + wb, int(vmax * f / 100))
                   for wb in (10, 11) for f in (64, 66, 68, 70, 72)]
    f = min(t for t, _w in flat if t)
    b = min(t for t, _w in braked if t)
    print(f"the dog-leg: flat out {f} ticks {flat}, braked {b} ticks")
    assert f >= b + 15, f"flat out ({f} ticks) is not a quarter of a second slower than braking ({b})"


# --- the shortcut invariant: SAKURA RING's bus-stop (phase 2), RED MESA's Narrows (int6) --
# The owner: "You didn't fix that if plowing through the grass is still the
# fastest path. I think putting a wall there might be the best way to prevent
# shortcuts." So: NO LINE THAT LEAVES THE TARMAC IS QUICKER THAN THE BEST LINE
# THAT STAYS ON IT — measured on the exploit itself, the player's car driven
# through the chicane, not on a proxy.
def chicane_waypoints(track: int, v0: int, v1: int, before: int, after: int) -> tuple:
    """(W0, W1, END): the racing line's waypoints `before` waypoints before
    the chicane's first corner (control point v0), `after` past its last
    (v1), and its last corner's end — from the circuit's definition
    (art/fgt/tracks/track_defs.py), each a waypoint index (the window may cross the start line)."""
    sys.path.insert(0, str(SUPERFORGE / "art" / "fgt" / "tracks"))
    import trackgeom as TG
    import track_defs
    cl = TG.from_def(track_defs.TRACKS[track])
    n = int(round(cl.length / TG.PATH_STEP))
    step = cl.length / n
    arcs = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    end = int(round(arcs[v1][1] / step))
    return (int(round(arcs[v0][0] / step)) - before) % n, (end + after) % n, end % n


def bus_stop_waypoints() -> tuple:
    """SAKURA RING's bus-stop (control points 7..10 since int8; 3..6 before): ~620 texels before it,
    ~430 past it."""
    return chicane_waypoints(4, 7, 10, 13, 9)


def lantern_step_waypoints() -> tuple:
    """SAKURA RING's Lantern Step (int8, control points 1..4, on the front
    straight before the start line): ~620 texels before it, ~430 past it
    (across the start line)."""
    return chicane_waypoints(4, 1, 4, 13, 9)


def narrows_waypoints() -> tuple:
    """RED MESA's Narrows (control points 4..5): ~430 texels before it, ~200
    past it (the audit's window, waypoints 85..105)."""
    return chicane_waypoints(3, 4, 5, 9, 4)


class Runs:
    """Every run through a chicane from ONE state (the int5 audit-1 D9: a
    run's first ticks carried the last run's — the same held line took 449
    ticks in one run order and 495 in another). The race is brought to the
    green with the rivals parked; work RAM, where every byte of the race's
    state lives, is read once at that frame boundary and written back before
    each run, so each starts from exactly the state the first did (proved:
    the same run in any order, and after any other, gives the same ticks to
    the tick; without the restore it moved by 2). The car is then put on
    waypoint W0 at its top speed, facing along the line."""

    def __init__(self, s: Session, track: int, w0: int, w1: int, end: int, side: int = -1, entry=None):
        self.s, self.track, self.w0, self.w1, self.end = s, track, w0, w1, end
        # (int14) the speed the car is put on W0 at: the racing line's
        # advised speed there (advised_speed), never more than the top
        # speed — or (None) the top speed, as every window before int14
        self.entry = entry
        self.side = side             # (int9) a W0 in a Y split: the branch it is put on
        self.path = s.g.load_path(track)
        self.n = len(self.path)
        self.floor = D.Track(track)  # (int11) the floor under the car: paint
        s.m.advance(1, pad1={})
        self.snap = s.m.read_region(W)

    def _put(self):
        s, path, w0 = self.s, self.path, self.w0
        s.m.write_bytes(W, 0, self.snap)
        base = s.at("US_CARS", "race")
        vmax = s.g.cars()[0]["VMAX"]
        x, y = (int(round(v)) for v in play.aim(path, w0, None, side=self.side))
        hd = path[w0][2]
        for name, v in (("X", x), ("Y", y), ("OX", x), ("OY", y), ("FX", 128), ("FY", 128),
                        ("H", hd << 8), ("VD", hd << 8),
                        ("SPD", vmax if self.entry is None else min(vmax, self.entry)), ("SPF", 0),
                        ("WP", (w0 - 1) % self.n), ("STUCK", 0), ("LOST", 0)):
            s.m.write_bytes(W, base + FIELD[name] * 12, struct.pack("<H", v))

    def _drive(self, pad_for, limit=1500) -> tuple:
        """(ticks to W1 or None, ticks OFF THE TARMAC, the least speed, the
        automatic rescues, ticks ON A WALL). Off the tarmac: the surface
        under the car grass, sand or wall (the run-off, a cut) — or, read
        off the FLOOR under the car (int11, the int10 audit-1 A1-6), painted
        run-off: the kernel writes a paint (pit-surface, 6) tile into the
        car's SURF as road (fgt_race.asm fgtr_surface), so SURF alone never
        saw a line over it. On a wall: the tick's wall event (EV_WALL) —
        with the wall near the kerb a car that hits it is put back on the
        road the same tick, so its surface never reads wall; int8 counts the
        two apart (the owner: a wall slide is accepted, a cut over the
        run-off is not — no_shortcut)."""
        self._put()
        off, vmin, rescues, wall = 0, 1 << 16, 0, 0
        for t in range(1, limit):
            cars = self.s.g.cars()
            c = cars[0]
            if c["WP"] == self.w1:
                return t, off, vmin, rescues, wall
            self.s.m.advance(1, pad1=pad_for(cars, c))
            ev = self.s.g.race("US_EV")
            # grass, sand, wall (int9: dirt, 7, is the road); painted run-off
            # from the floor (int11)
            # (int12) and a surface patch's tiles as the grass they are drawn
            # as (Track.drawn: GRAND CIRCUIT's patches until int12)
            fs = self.floor.drawn(c["X"], c["Y"])
            off += 2 <= c["SURF"] <= 4 or fs == SURF_PAINT or 2 <= fs <= 3
            wall += bool(ev & EV_WALL)
            rescues += bool(ev & EV_RESCUE)
            vmin = min(vmin, c["SPD"])
        return None, off, vmin, rescues, wall

    def aim(self, k: int, lat: float, brake_at=None, brake_to=0, side=None) -> tuple:
        """Steering at the line's waypoint k ahead, `lat` texels to its right:
        the throttle held throughout — or from waypoint `brake_at` to the
        chicane's end braking down to `brake_to` and holding it, then the
        throttle. Returns (ticks to W1 or None, ticks off the road, the
        least speed)."""
        import math
        path, n, end = self.path, self.n, self.end
        st = {"brake_at": brake_at}

        def pad_for(_cars, c):
            if st["brake_at"] is not None and (c["WP"] - end) % n < n // 2:
                st["brake_at"] = None                      # past the chicane: throttle
            # (int9) through a Y split: on the branch `side`, or the one it is on
            pad = D.steer_to(c, *play.aim(path, c["WP"] + k, c, lat, side), dead=1.2)
            if st["brake_at"] is not None and (c["WP"] - st["brake_at"]) % n < n // 2 \
                    and c["SPD"] > brake_to:
                pad["y"] = True
            else:
                pad["b"] = True
            return pad
        return self._drive(pad_for)

    def line(self, k: int, lat1: float, lat2: float, wa: int, wb, frac: float, wr,
             wb2=None, frac2: float = 1.0) -> tuple:
        """(int14) The int13 audit-2's line family (its probe, aprobe.py, and
        int14's corner sweep, p14.py): steering at the line's waypoint k
        ahead, lat1 texels right of it until the car passes W0 + wa, then
        lat2; brake zone 1 from W0 + wb until W0 + wr (None: the window's
        end) down to frac of the top speed; brake zone 2 (wb2 not None) from
        W0 + wb2 to the window's end down to frac2; the throttle otherwise
        (wb None: no zone 1)."""
        path, n, w0 = self.path, self.n, self.w0
        span = (self.end - w0) % n + 2
        vmax = self.s.g.cars()[0]["VMAX"]
        wr = span if wr is None or wr < 0 else wr

        def pad_for(_cars, c):
            rel = (c["WP"] - w0) % n
            if rel > n // 2:
                rel -= n
            pad = D.steer_to(c, *play.aim(path, c["WP"] + k, c, lat1 if rel < wa else lat2), dead=1.2)
            tgt = None
            if wb is not None and wb <= rel < wr:
                tgt = frac
            elif wb2 is not None and wb2 <= rel <= span:
                tgt = frac2
            if tgt is not None and c["SPD"] > int(vmax * tgt):
                pad["y"] = True
            else:
                pad["b"] = True
            return pad
        return self._drive(pad_for)

    def driver(self, name: str, held: bool = False, side=None) -> tuple:
        """field_sweep's driver `name` as it drives — or with its brake never
        pressed and the throttle held (`held`)."""
        import field_sweep as FS
        state = {"side": 0, "hold": 0, "flip": 0, "driver": name, "branch": side}

        def pad_for(cars, _c):
            pad, _b = FS.pad_for(self.s.g, cars, self.path, state)
            if held:
                pad.pop("y", None)
                pad["b"] = True
            return pad
        return self._drive(pad_for)


CUT_MARGIN = 15              # ticks (a quarter of a second): a real cut's loss at least
OFF_TARMAC = 15              # ticks off the road: a line that cut or ran wide, not one that clipped


def wall_slide_gain(runs: dict) -> tuple:
    """(ticks, the best clean run, the best wall-only run): how much quicker
    the best line whose only contact off the tarmac is a wall (no tick on
    grass, sand or run-off) is than the best clean line (no off tick, no
    wall tick); <= 0 where none is quicker. The owner accepts it (int8: "No
    change needed to hitting the wall behavior."); the record reports it."""
    clean = {k: r for k, r in runs.items() if r[0] is not None and r[1] == 0 and r[4] == 0}
    wall = {k: r for k, r in runs.items() if r[0] is not None and r[1] == 0 and r[4] > 0}
    if not clean or not wall:
        return 0, None, None
    bc = min(clean, key=lambda k: clean[k][0])
    bw = min(wall, key=lambda k: wall[k][0])
    return clean[bc][0] - wall[bw][0], (bc, clean[bc]), (bw, wall[bw])


def no_shortcut(what: str, runs: dict) -> None:
    """The invariant over every run (r = (ticks or None, ticks off the
    tarmac, least speed, rescues, wall ticks): Runs._drive). The owner's
    rule, as decided at int8 ("No change needed to hitting the wall
    behavior."): a cut over the grass, sand or run-off never beats the best
    clean line; a line whose only contact off the tarmac is sliding along a
    wall is accepted (wall_slide_gain reports by how much it gains). So:
    each line with a tick or more on grass, sand or run-off is no quicker
    than the best clean line (no off tick, no wall tick); one off the road
    OFF_TARMAC ticks or more — a cut, a wide line — is CUT_MARGIN slower
    than it. A run that does not get through is slower than all of them; it
    must be one the automatic rescue took back to the line (a fixed aim far
    off the line drives it back into the wall: a driver would steer off it)
    — a car left pinned is not. And the drivers as they drive and the best
    line all get through."""
    print(f"{what}: " + "; ".join(f"{k} {v}" for k, v in runs.items()))
    pinned = [k for k, r in runs.items() if r[0] is None and not r[3]]
    assert not pinned, f"{what}: left on a wall, never rescued: {pinned}"
    drivers = [k for k in runs if k.endswith("as it drives")]
    assert all(runs[k][0] for k in drivers), f"{what}: a driver did not get through: " \
        f"{[(k, runs[k]) for k in drivers]}"
    on = {k: r for k, r in runs.items() if r[1] == 0 and r[4] == 0 and r[0] is not None}
    assert on, f"{what}: no run stayed on the tarmac"
    best_k = min(on, key=lambda k: on[k][0])
    best = on[best_k][0]
    gain, _bc, bw = wall_slide_gain(runs)
    print(f"{what}: best clean {best_k} {best}; wall-slide gain {gain} ticks ({bw})")
    for k, r in runs.items():
        if r[0] is None:                                  # (rescued: slower than every line through)
            continue
        if r[1] >= OFF_TARMAC:
            assert r[0] >= best + CUT_MARGIN, \
                f"{what}: {k} ({r}, off the road {r[1]} ticks) is not {CUT_MARGIN} ticks slower than the " \
                f"best clean line ({best_k}: {best})"
        elif r[1]:
            assert r[0] >= best, \
                f"{what}: {k} ({r}, off the road {r[1]} ticks) is quicker than the best clean line " \
                f"({best_k}: {best})"


def sakura_runs(braked_set: tuple, where=None, event: int = 2, model: int = 1, parts=None) -> tuple:
    """The SAKURA RING chicane runs (by default the bus-stop and the car the
    owner named — the SPARRA RS with its best two parts, builds.plus2, on
    ROOKIE CUP 3 — ~620 texels before it at its top speed, rivals parked,
    every run from one state: Runs): braked runs (braked_set: (lat,
    waypoints from W0, speed)), field_sweep's drivers as they drive, late15
    with its throttle held, and held lines aiming 2 or 3 waypoints ahead,
    -32..+24 texels from the line. `where`: (W0, W1, END), the chicane.
    Returns (braked, held)."""
    import builds as BB
    w0, w1, end = where or bus_stop_waypoints()
    parts = BB.plus2(1) if parts is None else parts
    with Session() as s:
        onto_grid(s, event, model=model, parts=sum(1 << p for p in parts))
        D.to_green(s)
        D.rivals_away(s)
        r = Runs(s, 4, w0, w1, end)
        braked = {f"braked to {vb} from {wb} lat {lat}": r.aim(2, lat, w0 + wb, vb) for lat, wb, vb in braked_set}
        braked.update({f"{d} as it drives": r.driver(d) for d in ("late", "late15", "sweep")})
        held = {"late15 held": r.driver("late15", held=True)}
        held.update({f"held aiming {k} ahead lat {lat}": r.aim(k, lat)
                     for k in (2, 3) for lat in (0, -4, -8, -16, -24, -32, 4, 8, 16, 24)})
    return braked, held


def test_sakuras_bus_stop_cannot_be_cut_or_run_wide():
    """The owner on SAKURA RING (ROOKIE CUP 3, PRO TROPHY 2): "You didn't fix
    that if plowing through the grass is still the fastest path." Phase 2
    deepened the bus-stop (126 texels, 56° sides) and walled it past a
    6-texel strip on both sides — the pocket it encloses and the outside of
    its bends and flat (track_defs.py `pockets`, scene_core.Fields). The
    owner's rule as decided at int8 (no_shortcut; "No change needed to
    hitting the wall behavior."): no line through it that cuts over the
    grass, sand or run-off (a tick with that surface under the car) is
    quicker than the best clean line (no such tick and no wall hit), and
    one off it OFF_TARMAC ticks or more is CUT_MARGIN slower; a line whose
    only contact off the tarmac is a wall slide is accepted, its gain
    printed (wall_slide_gain). Over sakura_runs: braked runs (phase
    2's four — 620 or 680/256 from W0 + 11 on the line or W0 + 14 8 texels
    out — and int6's finer search: 650, 725 or 740 from W0 + 12 or 14, on
    the line or 6 texels out), the drivers, late15 held and the held lines.
    Int6: every run from one state (Runs: the same held line took 449 ticks
    in one run order and 495 in another, the int5 audit-1 D9), and a wall
    hit is read (EV_WALL) — int8 counts it apart from the surface.

    History (the record §7 "int6", "int8"): int6 read this test RED (the
    int5 audit-1 D3) because it counted a wall hit as leaving the tarmac:
    from one state the best clean line 457 ticks and a braked line that
    runs wide over the strip onto the wall 440. The owner settled it at
    int8 — the wall stays as it is and a wall slide is accepted — so the
    rule asserted here is the one above; the numbers on the int8 floor are
    in the record."""
    braked, held = sakura_runs(((0, 11, 620), (0, 11, 680), (8, 14, 620), (8, 14, 680))
                               + tuple((lat, wb, vb) for lat in (0, 6) for wb in (12, 14)
                                       for vb in (650, 725, 740)))
    no_shortcut("the bus-stop", {**braked, **held})


LANTERN_CARS = {
    # ROOKIE CUP 3's car the owner named, the SPARRA RS with its best two
    # parts (VMAX 988): braked to 810..889 from W0 + 10..11 — the best clean
    # line the int8 probe found, 483 ticks (849 from 10, 6 out), among them
    "sparra+2": (2, 1, "plus2", (810, 849, 889), (10, 11)),
    # PRO TROPHY 2's class car at its ceiling, the MERIDIAN GT (VMAX 1318):
    # the probe's best clean 401 ticks (962 from 10, 3 out) among them.
    # (revisits: PRO TROPHY 2 races SAKURA RING's revisit layout, so the car
    # is put on ROOKIE CUP 3's grid, the first-visit floor these lines are on)
    "meridian ceiling": (2, 5, "ceiling", (909, 935, 962), (10, 11)),
}


@pytest.mark.parametrize("car", sorted(LANTERN_CARS))
def test_sakuras_lantern_step_cannot_be_cut(car):
    """Int8, the owner: "add a 2nd one of those on the opposite side of the
    track, but, make it a curve, then a short straight, then another curve
    ... with the walls". The Lantern Step (track_defs.py control points
    1..4, on the front straight before the start line): a step into the
    infield, 320 texels of straight, a step back out — the bus-stop's depth,
    sides and R 60 corners — walled right behind its kerb on both sides
    from 120 texels before it to 120 after (`pockets`, strip "kerb"). The
    owner's rule as decided at int8 (no_shortcut: no cut over grass, sand
    or run-off beats the best clean line; a wall slide is accepted, its gain
    printed), from one state (Runs), in two cars: braked runs on the line
    and 3 or 6 texels out, field_sweep's drivers, late15 held and the held
    lines aiming 2 or 3 ahead (-32..+24 texels). And it is a braking zone:
    the quickest line that never brakes (late15 held, the held lines) is
    CUT_MARGIN slower than the best clean braked line."""
    import builds as BB
    event, model, build, speeds, wbs = LANTERN_CARS[car]
    parts = {"plus2": BB.plus2, "ceiling": BB.ceiling}[build](model)
    braked, held = sakura_runs(tuple((lat, wb, vb) for lat in (0, 3, 6) for wb in wbs for vb in speeds),
                               lantern_step_waypoints(), event, model, parts)
    no_shortcut(f"the Lantern Step, {BB.describe(model, parts)}", {**braked, **held})
    clean = [r[0] for r in braked.values() if r[0] and not r[1] and not r[4]]
    flat = [r[0] for r in held.values() if r[0]]
    assert min(flat) >= min(clean) + CUT_MARGIN, \
        f"the Lantern Step is no braking zone: held {min(flat)} against braked {min(clean)}"


def test_red_mesas_narrows_cannot_be_cut():
    """Int6 (the int5 audit-1 D1, HIGH): through RED MESA's Narrows chicane
    (waypoints 85..105) an AEGIR LM at its ceiling holding the throttle over
    30 ticks of its run-off took 175 ticks against 210 for the best of 40
    runs that stayed on the tarmac — the owner's SAKURA complaint on another
    circuit. Now the Narrows is walled like the bus-stop, right behind the
    kerb on both sides, from 200 texels before its first corner to 200 after
    its last (track_defs.py `pockets`, scene_core.Fields). The car that
    punishes least — the AEGIR LM at its ceiling (WORLD GP 1; the grass cap
    costs a quicker car least) — put on the line ~430 texels before the
    Narrows at its top speed, the rivals parked, driven to a waypoint past
    it, every run from the same state (Runs), timed in race ticks: braked
    runs (to 823..1098/256 texel a tick, 60..80 % of its top speed, from
    one or two waypoints before its first corner, on the line or 4..6
    texels to its left — the quickest clean line found, 1000 from 8 at -4,
    199 ticks, is among them; int9, the Narrows on dirt: 900 from 7, 216
    ticks, searched in 20s around it, ~1.5 % of the top speed), field_sweep's
    drivers as they drive, late15 with its throttle held, and held lines
    aiming 2, 3 or 4 waypoints ahead and up to 24 texels either side of the
    line (the audit's quickest cut: 4 ahead, 4 texels right). no_shortcut
    over all of them."""
    import builds as BB
    w0, w1, end = narrows_waypoints()
    parts = BB.ceiling(7)
    with Session() as s:
        # (revisits) WORLD GP 1 races RED MESA's revisit layout: STREET CUP 2 is
        # the first-visit floor this complex was measured on (the car is put on)
        onto_grid(s, 4, model=7, parts=sum(1 << p for p in parts))
        D.to_green(s)
        D.rivals_away(s)
        r = Runs(s, 3, w0, w1, end)
        runs = {f"braked to {vb} from {wb} lat {lat}": r.aim(2, lat, w0 + wb, vb)
                for lat in (0, -4, -6) for wb in (7, 8)
                for vb in (823, 860, 880, 900, 920, 940, 961, 1000, 1020, 1040, 1098)}
        runs.update({f"{d} as it drives": r.driver(d) for d in ("late", "late15", "sweep")})
        runs["late15 held"] = r.driver("late15", held=True)
        runs.update({f"held aiming {k} ahead lat {lat}": r.aim(k, lat)
                     for k in (2, 3, 4) for lat in (0, -4, -8, -16, -24, 4, 8, 16, 24)})
    no_shortcut(f"the Narrows, {BB.describe(7, parts)}", runs)


def sunset_runs(v: int, before: int, after: int, model: int, parts: tuple, event: int) -> dict:
    """(int9) SUNSET BAY's corner at control point `v`, entered off one of its
    widened straights: the car `model` with `parts` (rivals parked, every run
    from one state: Runs) put on the line `before` waypoints before the
    corner at its top speed and timed to `after` waypoints past it. Braked
    runs (to 64..92 % of its top speed in steps of 2 %, from 4 or 6
    waypoints before the corner, on the line or 8 texels either side — the
    extra width's turn-in points), field_sweep's drivers as they drive,
    late15 with its throttle held, and held lines aiming 2, 3 or 4 waypoints
    ahead and up to 24 texels either side of the line."""
    w0, w1, end = chicane_waypoints(0, v, v, before, after)
    with Session() as s:
        onto_grid(s, event, model=model, parts=sum(1 << p for p in parts))
        D.to_green(s)
        D.rivals_away(s)
        vmax = s.g.cars()[0]["VMAX"]
        r = Runs(s, 0, w0, w1, end)
        runs = {f"braked to {vb} from {wb} lat {lat}": r.aim(2, lat, w0 + wb, vb)
                for lat in (0, -8, 8) for wb in (before - 6, before - 4)
                for vb in [int(vmax * k / 100) for k in range(64, 93, 2)]}
        # (int11, the int10 audit-1 A1-2) braked lines aiming FURTHER ahead
        # too — the audit's resolution: 3 or 4 waypoints ahead, -8..+8 texels
        # in 4s, braking from W0 + before-5 or before-4 to 78..88 % of the top
        # speed in 2 % steps. Harbour Gate's best clean line (267, braked to
        # 0.78 aiming 3 ahead) and the grass line that beat it (264, 0.86
        # aiming 4 ahead) were both outside the aim-2 grid above, which read
        # them as a 275 = 275 tie
        runs.update({f"braked to {vb} from {wb} aiming {k} ahead lat {lat}": r.aim(k, lat, w0 + wb, vb)
                     for k in (3, 4) for lat in (-8, -4, 0, 4, 8) for wb in (before - 5, before - 4)
                     for vb in [int(vmax * f / 100) for f in range(78, 89, 2)]})
        # ...and the wide entry: braked late from the OUTSIDE of the
        # approach (16..24 texels left), aiming 3 or 4 ahead, to 76..80 % —
        # int11's converged probe (372 runs, grid and local refinement)
        # found Harbour Gate's best clean line there (253, aiming 4 ahead 16
        # texels out, braked to 0.78 from W0 + 11; the quickest line with a
        # tick on the grass 255); with only the lines above, the test's
        # clean reference (267) was beaten by a line with one grass tick at
        # the exit (265) that the true best clean line beats by 12
        runs.update({f"braked to {vb} from {wb} aiming {k} ahead lat {lat}": r.aim(k, lat, w0 + wb, vb)
                     for k in (3, 4) for lat in (-24, -20, -16) for wb in range(before - 2, before + 2)
                     for vb in [int(vmax * f / 100) for f in (76, 78, 80)]})
        runs.update({f"{d} as it drives": r.driver(d) for d in ("late", "late3", "sweep")})
        runs["late15 held"] = r.driver("late15", held=True)
        runs.update({f"held aiming {k} ahead lat {lat}": r.aim(k, lat)
                     for k in (2, 3, 4) for lat in (0, -8, -16, -24, 8, 16, 24)})
    return runs


@pytest.mark.parametrize("v,before,after", [
    (0, 10, 4),
    (4, 10, 4)],
    ids=["harbour-gate", "shell-corner"])
def test_sunset_bays_wide_straights_open_no_line_off_the_tarmac(v, before, after):
    """Int9 (the owner: "wider in certain straightaways on the first race
    ... but narrow into the curve"): SUNSET BAY's five long straights are 68
    wide, back to 48 for 160 texels before each bend. The owner's binding
    rule, whole (no_shortcut): through the corner each widened straight runs
    into — Harbour Gate (control point 0, R 260, the tightest, off the Palm
    Row straight) and Shell Corner (4, R 300, off the bluff) — no line that
    leaves the tarmac is quicker than the best line on it, and one off it
    OFF_TARMAC ticks or more is CUT_MARGIN slower. The quickest car SUNSET
    BAY's events bring: PRO TROPHY 1's class car (MERIDIAN GT) at its
    ceiling. Every run from one state (Runs); the braked reference searched
    in 2 % steps of the top speed (int6).

    Measured (int9): Harbour Gate holds — best clean 275 (1001 from W0 + 6,
    8 texels in; late as it drives 275), the quickest line off the tarmac
    297. Shell Corner did not, and did not before the widths: a held line
    aiming 4 waypoints ahead 12 texels inside cut its inside grass for 41
    ticks and took 211 against the best clean line's 217 (a strict xfail).
    Int10 walls it right behind the kerb, 200 texels either side
    (track_defs SUNSET BAY `pockets`, RED MESA's lead: at 120 a held wall
    slide ran onto the exit's outside grass past the wall's end, 201 with 9
    grass ticks): best clean 220 (1133 from W0 + 6, 8 texels in; late as it
    drives 228), the only line off the tarmac 248 (one tick); the quickest
    held line a wall slide, 201 — a gain of 19 ticks the owner accepts
    ("No change needed to hitting the wall behavior."). The three flat-out bends the other wide straights run
    into (Cliff Sweep, the bluff, Palm Row: 2, 3, 10) were probed with the
    same runs outside the suite: no line off the tarmac beats the best on it
    (195 / 161 / 188, held flat out), though a wide one there costs only
    1-12 ticks, under CUT_MARGIN — a flat-out kink's grass is cheap.

    Int11 (the int10 audit-1 A1-2): the audit found Harbour Gate's best
    clean line 267 (outside this test's grid, which read a 275 = 275 tie)
    and a braked line clipping its inside grass at the entry at 264. Harbour
    Gate is walled right behind its kerb on its INSIDE (180 texels either
    side; both sides would take the floor past 256 tiles), and the braked
    search is wider: aiming 3 or 4 ahead at the audit's resolution, and the
    wide entry braked late. Measured on the int11 floor (this test): best
    clean 253 (aiming 4 ahead 16 texels out, braked to 1028 from W0 + 11);
    the inside grass lines are wall contacts now; the quickest line with
    grass under it 255 (one tick at the exit) — no grass line beats the
    clean one. What stays red is int6's stricter margin: a line run wide
    onto the exit's outside grass for 31 ticks takes 257, 4 ticks over the
    best clean line, not CUT_MARGIN (15). Walling the exit's outside too
    (int11, tried: 256 tiles with 40..180 texels past the arc) moves the
    same thing to the entry's outside (a wide line 17 ticks on its grass,
    5 over the best clean 250). Only both sides walled the whole way would
    hold it, and that is 277 tiles."""
    import builds as BB
    parts = BB.ceiling(5)
    runs = sunset_runs(v, before, after, 5, parts, 6)
    no_shortcut(f"SUNSET BAY's control point {v}, {BB.describe(5, parts)}", runs)


def hairpin_runs(v0: int, v1: int, before: int, after: int, braked: list) -> dict:
    """(int12) GRAND CIRCUIT's hairpin from control point v0 to v1 with the
    AEGIR LM at its ceiling (the GRAND FINAL's class car: the quickest car
    the circuit sees), rivals parked, every run from one state (Runs): put
    on the line `before` waypoints before the hairpin at its top speed and
    timed to `after` waypoints past it. `braked`: (aim k waypoints ahead,
    lat texels right of the line, brake from W0 + wb, to frac of the top
    speed) — the corner's grid and the converged neighbourhoods of its best
    clean line and its quickest line off the tarmac; then field_sweep's
    drivers as they drive, late15 with its throttle held, and held lines
    aiming 2, 3 or 4 ahead up to 24 texels either side."""
    import builds as BB
    w0, w1, end = chicane_waypoints(5, v0, v1, before, after)
    with Session() as s:
        # (revisits) the GRAND FINAL races GRAND CIRCUIT reversed: STREET CUP 3
        # is the first-visit floor (the AEGIR LM at its ceiling is put on)
        onto_grid(s, 5, model=7, parts=sum(1 << p for p in BB.ceiling(7)))
        D.to_green(s)
        D.rivals_away(s)
        vmax = s.g.cars()[0]["VMAX"]
        r = Runs(s, 5, w0, w1, end)
        runs = {}
        for k, lat, wb, fr in braked:
            key = f"braked to {fr} from {wb} aiming {k} ahead lat {lat}"
            if key not in runs:
                runs[key] = r.aim(k, lat, w0 + wb, int(vmax * fr))
        runs.update({f"{d} as it drives": r.driver(d) for d in ("late", "late3", "sweep")})
        runs["late15 held"] = r.driver("late15", held=True)
        runs.update({f"held aiming {k} ahead lat {lat}": r.aim(k, lat)
                     for k in (2, 3, 4) for lat in (0, -8, -16, -24, 8, 16, 24)})
    return runs


def grid(ks, lats, wbs, fracs) -> list:
    return [(k, lat, wb, fr) for k in ks for lat in lats for wb in wbs for fr in fracs]


# (int12) each hairpin: (v0, v1, the braked runs) — the corner's coarse grid
# and the converged probe's neighbourhoods (aim, lateral, brake point,
# target): <resume>/int12_tools/probe2.py, a grid and a local refinement of
# the clean and the off-road classes until neither moves
HAIRPINS = {
    "east-hairpin": (6, 7, grid((2, 3, 4), (-16, 0, 16), (6, 8), (0.4, 0.5, 0.6))
                     + grid((2, 3), (-20, -16, -12, -8, -4), (7, 8, 9), (0.44, 0.46))),
    "west-hairpin": (9, 10, grid((2, 3, 4), (-16, 0, 16), (6, 8), (0.4, 0.5, 0.6))
                     + grid((2, 3), (16, 20, 24, 28), (7, 8, 9), (0.44, 0.46))),
}


@pytest.mark.parametrize("which", sorted(HAIRPINS))
def test_grand_circuits_hairpins_cannot_be_cut(which):
    """Int12 (int11's survey: the East Hairpin's inside grass beat the best
    clean line found, 240 against 244; the West tied, 224 = 224). The owner's
    binding rule, whole (no_shortcut): through GRAND CIRCUIT's two hairpins
    (control points 6-7 and 9-10, R 88 each side, a 180-degree turn) no line
    that leaves the tarmac is quicker than the best line on it, and one off
    it OFF_TARMAC ticks or more is CUT_MARGIN slower — with the GRAND FINAL's
    class car, the AEGIR LM, at its ceiling (the quickest car GRAND CIRCUIT
    sees).

    Measured, the converged probe (a grid and a local refinement of each
    class), the AEGIR LM at its ceiling: on int11 the surface patches (grass
    drawn, road driven) hid both answers — the East's grass cut ran 19 ticks
    over them, the West's best "clean" line (224) 17. With the patches gone
    (int12, grass drives as grass): the East best clean 244 against a grass
    line at 242 (24 ticks on the inside grass at waypoints 111-113), the
    West 227 against 225 (18 ticks on the EXIT's OUTSIDE grass at 168-170,
    run wide). So the East is walled right behind the kerb on its INSIDE,
    180 texels either side (track_defs GRAND CIRCUIT `pockets`, Harbour
    Gate's construction; no floor tile added): best clean 244, the quickest
    line with grass under it 254 (15 ticks wide on the exit's outside), the
    old cut a wall contact (639). The West's inside wall alone left its
    exit's outside cut (225 against 227), so the West is walled behind the
    kerb on BOTH sides, 180 texels either side (RED MESA's Narrows'
    construction; 212 floor tiles): no line in the probe's grid leaves the
    tarmac; best clean 227 — the record §7 "int12"."""
    import builds as BB
    v0, v1, braked = HAIRPINS[which]
    runs = hairpin_runs(v0, v1, 10, 4, braked)
    no_shortcut(f"GRAND CIRCUIT's {which}, {BB.describe(7, BB.ceiling(7))}", runs)


def advised_speed(track: int, w: int, path) -> int:
    """(int14) the racing line's advised speed at waypoint w, in SPD units
    (the path record's speed byte over the circuit's FGT_TRACKn_SPEED_UNITS)."""
    import re
    su = int(re.search(rf"FGT_TRACK{track}_SPEED_UNITS\s*=\s*(\d+)",
                       (D.ASSETS / f"fgt_track{track}_meta.inc").read_text()).group(1))
    return int(path[w][3] * 256 / su)


def sweep_runs(track: int, event: int, model: int, v0: int, v1: int, before: int, after: int,
               lines: list, drivers=("late", "late3", "sweep")) -> dict:
    """(int14) A corner complex from control point v0 to v1, the car `model`
    at its ceiling on `event`'s grid (rivals parked, every run from one
    state: Runs) put on the line on the straight `before` waypoints before
    the complex at the racing line's ADVISED speed there (never more than
    its top speed: the int13 audit-2's lesson — a window started inside a
    corner complex at the top speed measures nothing), timed to `after`
    waypoints past it. `lines`: Runs.line's family — the complex's coarse
    grid and int14's converged probe's neighbourhoods of its best clean line
    and its quickest line off the tarmac (on the floor before the wall and
    after it); then field_sweep's drivers as they drive (`drivers`; the
    revisits add `brake` where no probe line gets through clean), late15 with its
    throttle held, and held lines aiming 2, 3 or 4 ahead up to 24 texels
    either side."""
    import builds as BB
    w0, w1, end = chicane_waypoints(track, v0, v1, before, after)
    with Session() as s:
        onto_grid(s, event, model=model, parts=sum(1 << p for p in BB.ceiling(model)))
        D.to_green(s)
        D.rivals_away(s)
        path = s.g.load_path(track)
        r = Runs(s, track, w0, w1, end, entry=advised_speed(track, w0, path))
        runs = {f"line {ln}": r.line(*ln) for ln in lines}
        runs.update({f"{d} as it drives": r.driver(d) for d in drivers})
        runs["late15 held"] = r.driver("late15", held=True)
        runs.update({f"held aiming {k} ahead lat {lat}": r.aim(k, lat)
                     for k in (2, 3, 4) for lat in (0, -8, -16, -24, 8, 16, 24)})
    return runs


# (int14) every corner complex int14's sweep walled: (track, event, model at
# its ceiling, v0, v1, before, after, the lines) — <resume>/int14_tools/p14.py,
# a seed grid and a coordinate descent of the clean and the off-road classes
# until a whole pass moves neither; the lines below are its grid's core and
# each class's converged neighbourhood (k, lat1, lat2, wa, wb, frac, wr, wb2,
# frac2: Runs.line)
WALLED = {
    # GRAND CIRCUIT's Esses (2-4): before the wall a line aiming 4 ahead
    # braked to 0.80 cut all three bends' insides, 434 (108 off ticks) against the best
    # clean line 437; walled both sides behind the kerb: clean 437, no line off the tarmac
    "gc-esses": (5, 5, 7, 2, 4, 7, 8,
                      [(2, 0, 4, 0, 4, 0.65, 21, None, 1.0),
                      (2, 4, 4, 0, 4, 0.65, 21, None, 1.0),
                      (2, 0, 8, 0, 4, 0.65, 21, None, 1.0),
                      (2, 8, 8, 0, 4, 0.65, 21, None, 1.0),
                      (2, -4, 4, 0, 4, 0.65, 21, None, 1.0),
                      (2, 4, 8, 0, 4, 0.65, 21, None, 1.0),
                      (2, -8, 4, 0, 4, 0.65, 21, None, 1.0),
                      (2, 8, 4, 0, 4, 0.65, 21, None, 1.0),
                      (2, 0, 4, 0, 5, 0.65, 21, None, 1.0),
                      (2, 0, 0, 0, 4, 0.65, 21, None, 1.0),
                      (2, 4, 0, 0, 4, 0.65, 21, None, 1.0),
                      (2, 8, 0, 0, 4, 0.65, 21, None, 1.0),
                      (4, 0, 0, 0, 4, 0.8, 33, None, 1.0),
                      (4, 0, 0, 0, 1, 0.8, 33, None, 1.0),
                      (4, 16, 16, 0, 1, 0.8, 33, None, 1.0),
                      (4, -16, -16, 0, 1, 0.8, 33, None, 1.0),
                      (4, 16, 16, 0, 4, 0.8, 33, None, 1.0),
                      (3, 0, 0, 0, 4, 0.65, 33, None, 1.0),
                      (2, 16, 16, 0, 4, 0.65, 33, None, 1.0),
                      (3, -16, -16, 0, 4, 0.65, 33, None, 1.0),
                      (3, 0, 0, 0, 1, 0.65, 33, None, 1.0),
                      (2, 16, 16, 0, 1, 0.65, 33, None, 1.0),
                      (2, 0, 0, 0, 4, 0.65, 33, None, 1.0),
                      (2, 0, 0, 0, 1, 0.65, 33, None, 1.0),
                      (2, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (2, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (2, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (3, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (3, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (3, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (4, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (4, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (4, 16, 16, 0, None, 1.0, 0, None, 1.0)]),
    # the chicane and the Clubhouse (12-14), W0 6 waypoints before the chicane
    # (the int13 audit-2 A2-0's window): before, flat out over the inside grass 261 (59 off
    # ticks) against clean 272; walled both sides: clean 272, no line off the tarmac
    "gc-chicane-clubhouse": (5, 5, 7, 12, 14, 6, 6,
                      [(2, -6, -6, 0, 5, 0.82, 8, 14, 0.62),
                      (2, -10, -6, 0, 5, 0.82, 8, 14, 0.62),
                      (2, -6, -10, 0, 5, 0.82, 8, 14, 0.62),
                      (2, -10, -10, 0, 5, 0.82, 8, 14, 0.62),
                      (2, -2, -6, 0, 5, 0.82, 8, 14, 0.62),
                      (2, -14, -6, 0, 5, 0.82, 8, 14, 0.62),
                      (2, 2, -6, 0, 5, 0.82, 8, 14, 0.62),
                      (2, -6, -6, 2, 5, 0.82, 8, 14, 0.62),
                      (3, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (3, 0, 0, 0, 2, 0.9, 8, 14, 0.7),
                      (3, -20, -16, 0, None, 1.0, 0, None, 1.0),
                      (3, -12, -16, 0, None, 1.0, 0, None, 1.0),
                      (4, -20, -20, 0, None, 1.0, 0, None, 1.0),
                      (3, 12, 12, 0, 2, 0.9, 8, 14, 0.7),
                      (3, -12, -12, 0, 2, 0.9, 8, 14, 0.7),
                      (2, -10, -10, 0, 5, 0.82, 8, 14, 0.6),
                      (2, -6, -10, 0, 5, 0.82, 8, 14, 0.6),
                      (4, 16, 16, 0, 0, 0.8, 21, None, 1.0),
                      (4, 16, 16, 0, 3, 0.8, 21, None, 1.0),
                      (2, -12, -12, 0, 2, 0.8, 8, 14, 0.6),
                      (2, -6, -6, 0, 5, 0.82, 5, 14, 0.6),
                      (2, -6, -6, 0, None, 1.0, 0, 14, 0.6),
                      (2, -6, -6, 0, 5, 0.82, 8, 14, 0.6),
                      (2, -10, -6, 0, 5, 0.82, 8, 14, 0.6),
                      (2, -2, -6, 0, 5, 0.82, 8, 14, 0.6),
                      (2, -14, -6, 0, 5, 0.82, 8, 14, 0.6),
                      (2, 2, -6, 0, 5, 0.82, 8, 14, 0.6),
                      (2, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (2, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (2, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (3, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (3, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (4, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (4, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (4, 16, 16, 0, None, 1.0, 0, None, 1.0)]),
    # the Infield right to the Clubhouse (11-14), from the straight after the
    # West Hairpin: before, the quickest grass line 454; after, clean 444, no line off
    "gc-infield-to-clubhouse": (5, 5, 7, 11, 14, 6, 6,
                      [(2, -24, 8, 4, 4, 0.64, 31, None, 1.0),
                      (2, -16, 8, 4, 4, 0.62, 31, None, 1.0),
                      (2, -24, 8, 4, 4, 0.62, 30, None, 1.0),
                      (2, -20, 8, 4, 4, 0.62, 31, None, 1.0),
                      (2, -24, 8, 2, 4, 0.62, 31, None, 1.0),
                      (2, -24, 4, 4, 4, 0.62, 31, None, 1.0),
                      (2, -24, 0, 4, 4, 0.62, 31, None, 1.0),
                      (2, -24, 8, 4, 4, 0.62, 31, None, 1.0),
                      (3, 4, 0, 0, 3, 0.67, 31, None, 1.0),
                      (3, 8, 0, 0, 3, 0.67, 31, None, 1.0),
                      (3, 12, 0, 0, 3, 0.67, 31, None, 1.0),
                      (3, -4, 0, 0, 3, 0.67, 31, None, 1.0),
                      (3, 0, 0, 0, 3, 0.67, 31, None, 1.0),
                      (3, 8, 8, 0, 3, 0.65, 31, None, 1.0),
                      (3, 0, 0, 0, 2, 0.65, 31, None, 1.0),
                      (3, 0, 8, 0, 3, 0.65, 31, None, 1.0),
                      (3, 4, 4, 0, 3, 0.65, 31, None, 1.0),
                      (3, 0, 4, 0, 3, 0.65, 31, None, 1.0),
                      (2, -32, 0, 6, 2, 0.6, 31, None, 1.0),
                      (2, -32, 8, 6, 2, 0.6, 31, None, 1.0),
                      (3, 0, 0, 0, 3, 0.65, 31, None, 1.0),
                      (3, 0, 0, 2, 3, 0.65, 31, None, 1.0),
                      (2, -24, 8, 6, 2, 0.62, 31, None, 1.0),
                      (2, -24, 8, 4, 2, 0.6, 31, None, 1.0),
                      (2, -24, 8, 6, 3, 0.6, 31, None, 1.0),
                      (2, -16, 8, 6, 2, 0.6, 31, None, 1.0),
                      (2, -24, 8, 6, 2, 0.6, 30, None, 1.0),
                      (2, -24, 0, 6, 2, 0.6, 31, None, 1.0),
                      (2, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (2, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (2, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (3, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (3, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (3, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (4, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (4, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (4, 16, 16, 0, None, 1.0, 0, None, 1.0)]),
    # the Lake right and the Back Stretch right (15-16): before, 304 over the
    # inside grass (19 ticks) against clean 306 (converged); walled both sides: clean 306, no line off
    "gc-lake": (5, 5, 7, 15, 16, 7, 8,
                      [(3, -16, -8, 0, 5, 0.67, 17, None, 1.0),
                      (3, -20, -8, 0, 5, 0.67, 17, None, 1.0),
                      (3, -12, -8, 0, 5, 0.67, 17, None, 1.0),
                      (3, -24, -8, 0, 5, 0.67, 17, None, 1.0),
                      (3, -8, -8, 0, 5, 0.67, 17, None, 1.0),
                      (3, -16, -12, 0, 5, 0.67, 17, None, 1.0),
                      (3, -20, -12, 0, 5, 0.67, 17, None, 1.0),
                      (3, -16, -16, 0, 5, 0.67, 17, None, 1.0),
                      (3, -16, -8, 0, 5, 0.69, 17, None, 1.0),
                      (3, -20, -8, 0, 5, 0.69, 17, None, 1.0),
                      (3, -12, -8, 0, 5, 0.69, 17, None, 1.0),
                      (3, -24, -8, 0, 5, 0.69, 17, None, 1.0),
                      (3, -16, -4, 0, 5, 0.67, 16, None, 1.0),
                      (3, -16, -4, 0, 5, 0.67, 14, None, 1.0),
                      (3, -20, -4, 0, 5, 0.67, 16, None, 1.0),
                      (3, -12, -4, 0, 5, 0.67, 16, None, 1.0),
                      (3, -24, -4, 0, 5, 0.67, 16, None, 1.0),
                      (3, -8, -4, 0, 5, 0.67, 16, None, 1.0),
                      (3, -16, -4, 2, 5, 0.67, 16, None, 1.0),
                      (3, -16, -4, 0, 5, 0.67, 15, None, 1.0),
                      (3, -16, -8, 2, 5, 0.67, 17, None, 1.0),
                      (3, -16, -4, 0, 5, 0.67, 13, None, 1.0),
                      (2, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (2, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (2, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (3, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (3, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (3, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (4, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (4, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (4, 16, 16, 0, None, 1.0, 0, None, 1.0)]),
    # Paddock Bend (0): before, 228 with 8 ticks on the inside grass against
    # clean 229; walled on its inside: clean 229, the quickest line off 236
    "gc-paddock": (5, 5, 7, 0, 0, 10, 8,
                      [(3, -12, 16, 10, 9, 0.75, 16, None, 1.0),
                      (3, -12, 12, 10, 9, 0.75, 16, None, 1.0),
                      (3, -12, 20, 10, 9, 0.75, 16, None, 1.0),
                      (3, -12, 8, 10, 9, 0.75, 16, None, 1.0),
                      (3, -12, 24, 10, 9, 0.75, 16, None, 1.0),
                      (3, -12, 16, 10, 9, 0.73, 16, None, 1.0),
                      (3, -12, 16, 10, 8, 0.75, 16, None, 1.0),
                      (3, -12, 16, 10, 9, 0.75, 17, None, 1.0),
                      (3, -8, 16, 10, 8, 0.75, 17, None, 1.0),
                      (3, -12, 16, 8, 9, 0.75, 17, None, 1.0),
                      (3, -12, 12, 8, 9, 0.75, 17, None, 1.0),
                      (3, -12, 16, 8, 9, 0.75, 16, None, 1.0),
                      (3, -12, 20, 8, 9, 0.75, 17, None, 1.0),
                      (3, -16, 16, 8, 9, 0.75, 17, None, 1.0),
                      (3, -16, 12, 8, 9, 0.75, 17, None, 1.0),
                      (3, -20, 16, 8, 9, 0.75, 17, None, 1.0),
                      (3, -8, 24, 10, 8, 0.75, 17, None, 1.0),
                      (3, -8, 12, 10, 8, 0.75, 17, None, 1.0),
                      (3, -8, 20, 10, 8, 0.75, 17, None, 1.0),
                      (3, -12, 12, 10, 9, 0.75, 17, None, 1.0),
                      (3, -12, 20, 10, 9, 0.75, 17, None, 1.0),
                      (3, -12, 8, 10, 9, 0.75, 17, None, 1.0),
                      (2, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (2, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (2, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (3, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (3, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (3, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (4, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (4, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (4, 16, 16, 0, None, 1.0, 0, None, 1.0)]),
    # Flat Right (5): before, 233 with 5 ticks on the inside grass at its apex
    # against clean 239; walled on its inside: timed further past it (14 waypoints: a line run
    # wide onto the exit's outside grass only gains on a window that ends there), clean 286,
    # the quickest line off 290
    "gc-flat-right": (5, 5, 7, 5, 5, 10, 14,
                      [(3, -12, 8, 10, 8, 0.75, 12, None, 1.0),
                      (3, -12, 4, 10, 8, 0.75, 12, None, 1.0),
                      (3, -12, 0, 10, 8, 0.75, 12, None, 1.0),
                      (3, -12, 12, 10, 8, 0.75, 12, None, 1.0),
                      (3, -12, 16, 10, 8, 0.75, 12, None, 1.0),
                      (3, -12, 8, 10, 8, 0.75, 13, None, 1.0),
                      (3, -12, 8, 10, 8, 0.75, 14, None, 1.0),
                      (3, -20, 8, 10, 8, 0.75, 13, None, 1.0),
                      (3, -8, 8, 10, 8, 0.75, 12, None, 1.0),
                      (3, -8, 12, 10, 8, 0.75, 12, None, 1.0),
                      (4, -16, -20, 0, 7, 0.8, 15, None, 1.0),
                      (3, -4, 8, 10, 8, 0.75, 12, None, 1.0),
                      (4, -20, -20, 0, 7, 0.8, 15, None, 1.0),
                      (4, -12, -20, 0, 7, 0.8, 15, None, 1.0),
                      (4, -24, -20, 0, 7, 0.8, 15, None, 1.0),
                      (4, -8, -20, 0, 7, 0.8, 15, None, 1.0),
                      (4, -16, -20, 0, 8, 0.8, 18, None, 1.0),
                      (4, -16, -24, 0, 7, 0.8, 15, None, 1.0),
                      (4, -20, -24, 0, 7, 0.8, 15, None, 1.0),
                      (4, -16, -28, 0, 7, 0.8, 15, None, 1.0),
                      (4, -24, -28, 0, 7, 0.8, 15, None, 1.0),
                      (3, -24, 8, 10, 8, 0.75, 15, None, 1.0),
                      (3, -16, 8, 10, 7, 0.75, 15, None, 1.0),
                      (3, -16, 16, 10, 7, 0.75, 15, None, 1.0),
                      (3, -24, 8, 10, 7, 0.75, 14, None, 1.0),
                      (3, -24, 8, 10, 7, 0.75, 15, None, 1.0),
                      (3, -24, 4, 10, 7, 0.75, 15, None, 1.0),
                      (2, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (2, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (2, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (3, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (3, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (3, 16, 16, 0, None, 1.0, 0, None, 1.0),
                      (4, -16, -16, 0, None, 1.0, 0, None, 1.0),
                      (4, 0, 0, 0, None, 1.0, 0, None, 1.0),
                      (4, 16, 16, 0, None, 1.0, 0, None, 1.0)]),
}


@pytest.mark.parametrize("which", sorted(WALLED))
def test_the_corners_int14_walled_cannot_be_cut(which):
    """Int14 (the int13 audit-2 A2-0, and its sweep of every corner of every
    circuit). The owner's binding rule, whole (no_shortcut), through each
    corner complex int14 walled right behind the kerb — the record §7
    "int14" has each one's converged numbers before the wall and after."""
    import builds as BB
    track, event, model, v0, v1, before, after, lines = WALLED[which]
    runs = sweep_runs(track, event, model, v0, v1, before, after, lines)
    no_shortcut(f"{which}, {BB.describe(model, BB.ceiling(model))}", runs)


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


@pytest.mark.parametrize("event", [3, 8], ids=D.event_id)     # (int21: PRO TROPHY 3 on NEON HARBOR's revisit)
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


# HARD events where the purse's build may finish off the podium: ROOKIE CUP 3
# (SAKURA RING, won on its straights, no pass designed there): the owner, at
# int10 — "the purse finishing 4th is accepted. Keep the stock car off the
# podium". There the stock class car (sweep) is raced too and must be 4th or
# worse (the purse's build is the stock car's model with one part: a field
# that let the purse onto the podium put the stock car there too, int8).
PURSE_OFF_PODIUM_OK = (2,)


@pytest.mark.parametrize("event", [0, 1, 2], ids=D.event_id)
def test_hard_is_not_won_with_the_starting_purse(event):
    """HARD, "a hard mode that will definitely try your patience": the
    quickest build a new career's 12,000 CR buys (builds.purse), by its
    quickest bracket driver, does not win any of HARD's first three events
    — but is on the podium, so the career goes on (on ROOKIE CUP 3, the
    owner's call, 4th is accepted and the stock car is off the podium:
    PURSE_OFF_PODIUM_OK). Read: US_RES_PLACE of a whole race."""
    model, parts = B.purse()
    driver = best_driver(event, model, parts)
    place, flag = sweep_race(event, model, parts, driver, hard=True)
    print(f"HARD event {event}, the purse's {B.describe(model, parts)}, {driver}: place {place} {flag}")
    if event in PURSE_OFF_PODIUM_OK:
        assert place >= 2, f"the starting purse's car won ({flag})"
        stock = B.CLASS_CAR[event]
        splace, sflag = sweep_race(event, stock, (), "sweep", hard=True)
        print(f"HARD event {event}, the stock {CAT.CARS[stock][0]} (sweep): place {splace} {sflag}")
        assert splace >= 4, f"HARD event {event}: the stock class car finished {splace} ({sflag})"
    else:
        assert 2 <= place <= 3, f"the starting purse's car finished {place}"


@pytest.mark.parametrize("event", [0, 11], ids=D.event_id)    # (int21: the GRAND FINAL on GRAND CIRCUIT reversed)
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
