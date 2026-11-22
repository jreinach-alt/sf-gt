"""forge_gt (SUPERFORGE GT) — the difficulty ladder: NORMAL, HARD, MAX, MAX 2X
.. MAX 9X (the max modes; docs/fgt/design.md §1.2 "Difficulty").

runtime: ~6 min (short powered-on sessions; one whole race at MAX 9X).

The owner: "Change it so you have to finish top 2 to unlock the next race on
hard. Then I want you to put in a Max mode. You must finish 1st to unlock the
next race. Reduce winning payouts by 10%, rounding up to the nearest 100, and
increase costs of everything by 10%. Increase all rival speeds by 10% ...
add Max 2X through 9X. At each interval, that 10% becomes 10% more."

What each test READS (CLAUDE.md "a test name is a contract"):

  * the unlock rule: the career's progress byte (SV_PROG) and best place in
    work RAM and in the battery after a race's RESULTS, the place handed
    over by the race itself (the player's car put over the line in that
    place — a test aid, the same kind as poke_career);
  * money: the credits in the save block before and after (a prize banked, a
    purchase paid, a sale), and the amounts on screen read from the BG3
    tilemap in VRAM — against gen_game_data's level_prize / level_cost /
    sale_price (the formula, worked in Python from the catalogue);
  * the rivals' pace: each rival's CF_VMAX, CF_AISPD, CF_AISPDD, CF_AITOP
    and its acceleration row (US_ACCROW) as the race's arm resolved them,
    and the followers' braking (US_LNDEC), against the same arithmetic
    worked in Python from the catalogue and the stat tables;
  * a whole race at MAX 9X: every rival's speed (held under the engine's
    limit), progress round its lap and its finish; the floor in VRAM against
    the world map periodically; the frame counter (no dropped frame);
  * the level kept: the battery's bytes across a power cycle; an old career
    (HARD's bit, the level byte 0) read back as HARD;
  * a DEBUG session at MAX: all of cartridge RAM unchanged.

State cycles driven: the level stepped up from NORMAL to MAX 9X and refused
past it, and back down; a car bought on one level and sold on another.
"""
import re
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
import play  # noqa: E402

sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
import gen_game_data as CAT  # noqa: E402  (the catalogue's own source)

SV_CREDITS, SV_CAR, SV_PROG, SV_CARS, SV_BEST = 4, 8, 9, 12, 36
SV_OPT, SV_LEVEL = 51, 52
SV_CHAMP = 71                            # the ending's CHAMPION mark (int16: the levels open)
SV_MRUN = 67                             # (int17) the MAX run: level << 4 | newest event open
SVC_REC, SVC_LEVEL = 6, 5
MP_EVENTS, MP_RESULTS = 4, 5
INC = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
assert (INC["SV_LEVEL"], INC["SVC_LEVEL"], INC["FGT_LV_N"], INC["SV_CHAMP"], INC["SV_MRUN"]) == \
    (SV_LEVEL, SVC_LEVEL, len(CAT.LEVEL_NAMES), SV_CHAMP, SV_MRUN)
NORMAL, HARD, MAX = 0, 1, 2
MAX3X, MAX5X, MAX9X = 4, 6, 10
SPD_MAX = 32 * 64 - 1                    # fgt_maxlv.asm FGT_LV_SPD_MAX
CF = {f: i for i, f in enumerate(play.FIELDS)}
DECEL = 26                               # fgt_lines.asm FGT_LN_DECEL


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


# --- aids ---------------------------------------------------------------------
def set_level(g, level: int):
    """The career's level in work RAM, as OPTIONS stores it (the level byte,
    and HARD's bit from HARD up), and (int16) the level OPEN: a career that
    has won the GRAND FINAL on the level below it (the CHAMPION mark, which
    is what opens a MAX level, raised to `level` if under it). The menu must
    be showing. (int17) On a MAX level its climb has reached the GRAND FINAL
    (SV_MRUN: the level's run, every event open), so any event can be raced
    there; the climb itself is tested below with the run set by hand."""
    b = bytearray(g.sav())
    b[SV_CHAMP] = max(b[SV_CHAMP], level)
    if level >= MAX:
        b[SV_MRUN] = level << 4 | (len(CAT.EVENTS) - 1)
    b[SV_LEVEL] = level
    b[SV_OPT] = (b[SV_OPT] & ~play.OPT_HARD) | (play.OPT_HARD if level else 0)
    g.m.write_bytes(W, g.sym("US_SAV")["start"], bytes(b))


def credits(sav) -> int:
    return int("".join(f"{x:02x}" for x in reversed(sav[SV_CREDITS:SV_CREDITS + 4])))


def slot_block(s: Session, slot: int) -> bytes:
    at = s.at("ES_S_FGT_SAVE_RAM") + slot * play.SV_SIZE
    return s.m.read_bytes(D.SR, at, play.SV_SIZE)


def number_after(s: Session, row: int, word: str) -> int:
    """The number printed after `word` on a text row (BG3 map in VRAM)."""
    m = re.search(word + r"\s+(\d+)", s.text_rows()[row])
    assert m, f"no {word} amount on row {row}: {s.text_rows()[row]!r}"
    return int(m.group(1))


def finish_as(s: Session, place: int):
    """In a race on the grid: through the countdown, then the player's car
    put over the line in `place` — the race's own finish takes it from there
    (CF_PLACE, US_PLACE, the finish hold, US_RES_PLACE, RESULTS). A test aid:
    the cars home before it (US_DONE) and the player's lap count past the
    race's (CF_LAP). Waits for the RESULTS page."""
    g = s.g
    D.to_green(s)
    s.m.advance(30)
    laps = g.g8("US_LAPS")
    cars = s.at("US_CARS", "race")
    s.m.write_bytes(W, s.at("US_DONE", "race"), struct.pack("<H", place - 1))
    s.m.write_bytes(W, cars + CF["LAP"] * 12, struct.pack("<H", laps + 1))
    s.m.advance(2)
    assert g.cars()[0]["PLACE"] == place, "the player's car did not take the flag"
    g.wait_scene(D.SCENE_MENU, max_frames=1500, settle=60)
    assert s.u8("US_PAGE") == MP_RESULTS and "YOU FINISHED" in s.text()
    assert g.g8("US_RES_PLACE") == 0, "RESULTS did not bank the race"


def lv_mul(x: int, level: int) -> int:
    """fgt_maxlv.asm fgtr_lv_mul: x (1 + p), rounded down."""
    n = CAT.level_n(level)
    return x + x * n // 10


def rival_on(model: int, tune: int, driver: int, level: int) -> dict:
    """A rival's numbers as the race's arm resolves them on `level`, worked in
    Python from the catalogue and the stat tables (field_design.Tables: the
    arm's arithmetic on NORMAL and HARD), with MAX's scaling: the top speed
    and the corner paces x (1 + p) (the top speed held at SPD_MAX), the pull
    x (1 + p)^2, band b of the row taking the stock row's band
    (20 b + 10) // (2 (10 + n))."""
    import field_design as FD
    import gearing
    T = FD.tables()
    acc, top, grip, _brk, _hnd = FD.rival_levels(model, tune)
    cb = CAT.gear_combo(model, 0, 0, top)
    vmax = min(SPD_MAX, lv_mul(cb.vmax88, level))
    row = gearing.row(cb.G, lv_mul(lv_mul(CAT.a0_u16(acc), level), level))
    if level >= CAT.LEVEL_MAX:
        k = 10 + CAT.level_n(level)
        row = [row[(20 * b + 10) // (2 * k)] for b in range(32)]
    aispd = min(255, lv_mul(T.u16(T.off["AISPD"] + 2 * grip) >> 1, level))
    aispdd = min(255, lv_mul(T.u16(T.off["AISPDD"] + 2 * grip) >> 1, level))
    _n, corner, share = CAT.DRIVERS[driver]
    cbyte, tb = int(round(corner * 128)), min(255, int(round(share * 256)))
    return {"VMAX": vmax, "ACCROW": tuple(row),
            "AISPD": min(255, (cbyte * aispd) >> 7), "AISPDD": min(255, (cbyte * aispdd) >> 7),
            "AITOP": ((tb * (vmax & 255)) >> 8) + tb * (vmax >> 8)}


def onto_grid(s: Session, event: int, level: int, model=2, parts=0):
    s.g.boot_to_home()
    s.g.poke_career(credits=500000, model=model, parts=parts, prog=11)
    set_level(s.g, level)
    s.g.enter_event(event)
    assert s.g.scene() == D.SCENE_RACE


# --- 1. the unlock rule ---------------------------------------------------------------
@pytest.mark.parametrize("level,place,opens", [
    (NORMAL, 3, True), (HARD, 3, False), (HARD, 2, True),
    (MAX, 2, False), (MAX, 1, True), (MAX9X, 2, False), (MAX9X, 1, True)])
def test_the_next_event_opens_by_the_levels_rule(level, place, opens):
    """NORMAL: a podium place opens the next event (as before); HARD: the top
    two; every MAX level: a win. ROOKIE CUP 1, the newest event open, raced
    to RESULTS in `place`. (int17) On a MAX level — the top open one, its
    GRAND FINAL not yet won — the newest event is its own climb's (SV_MRUN,
    the level's run at ROOKIE CUP 1) and the win opens the next event THERE:
    the run becomes level << 4 | 1 while the career's shared progress
    (SV_PROG, NORMAL's and HARD's) stays 0. Read: SV_PROG, SV_MRUN and
    SV_BEST in the block and in the battery slot, the RESULTS page's NEXT
    EVENT UNLOCKED, US_LEVEL there."""
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=500000, model=2, prog=0)
        set_level(g, level)
        if level >= MAX:
            b = bytearray(g.sav())
            b[SV_MRUN] = level << 4                     # the climb at ROOKIE CUP 1
            g.m.write_bytes(W, g.sym("US_SAV")["start"], bytes(b))
        g.enter_event(0)
        finish_as(s, place)
        sav = g.sav()
        assert sav[SV_BEST] == place
        prog = sav[SV_PROG] if level < MAX else sav[SV_MRUN] & 15
        assert prog == (1 if opens else 0), \
            f"level {CAT.LEVEL_NAMES[level]}, place {place}: progress {prog}"
        if level >= MAX:
            assert sav[SV_PROG] == 0, "a MAX race moved the shared progress"
            assert sav[SV_MRUN] >> 4 == level, f"the run is not the level's: {sav[SV_MRUN]:#x}"
        assert slot_block(s, 0) == sav, "the result was not saved"
        assert ("NEXT EVENT UNLOCKED" in s.text()) == opens
        assert s.u8("US_LEVEL") == level, "US_LEVEL at RESULTS is not the race's level"


# --- 2. prizes --------------------------------------------------------------------------
@pytest.mark.parametrize("level,event,place", [
    (MAX, 0, 5), (MAX, 11, 1), (MAX9X, 0, 6), (MAX9X, 11, 1), (MAX9X, 4, 3)])
def test_the_prize_is_the_levels(level, event, place):
    """A prize on MAX nX is the catalogue's x (1 - p), rounded UP to the next
    100 CR (ROOKIE CUP 1's 5th, 250, is 300 on MAX; its 6th, 150, is 100 on
    MAX 9X). Read: the event's purse on the EVENTS page (VRAM), the credits
    before the race and after RESULTS, and RESULTS' PRIZE line."""
    prizes = CAT.EVENTS[event][4]
    want = CAT.level_prize(prizes[place - 1], level)
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=500000, model=2, prog=11)
        set_level(g, level)
        g.home_pick(0)                                  # EVENTS
        for _ in range(event):
            g.tap("down")
        shown = [number_after(s, 23 + i, ("1ST", "2ND", "3RD")[i]) for i in range(3)]
        assert shown == [CAT.level_prize(p, level) for p in prizes[:3]], f"the purse on screen {shown}"
        assert f"LEVEL {CAT.LEVEL_NAMES[level]}" in s.text_rows()[25]
        before = credits(g.sav())
        g.tap("a")
        g.wait_scene(D.SCENE_RACE)
        finish_as(s, place)
        after = credits(g.sav())
        assert after - before == want, f"{CAT.LEVEL_NAMES[level]} event {event} place {place}: " \
                                       f"paid {after - before}, the formula {want}"
        assert number_after(s, 23, "PRIZE") == want


# --- 3. prices ----------------------------------------------------------------------------
def test_prices_on_max_3x_are_the_levels_and_resale_is_of_what_was_paid():
    """On MAX 3X every price is the catalogue's x 1.3, rounded up to the next
    100 CR: a car (PICO 13: 6,500 -> 8,500) and a part, as shown on the
    DEALER and TUNE SHOP pages and as taken from the credits. The car's
    resale is 60 % of what was paid on MAX 3X, shown and paid — still so
    after the career goes back to NORMAL (it was paid at MAX 3X). Read: the
    PRICE / SELL amounts in VRAM, the credits, the garage record's level."""
    model, part = 0, CAT.shop_rows("C")[0]
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=500000, model=1)
        set_level(g, MAX3X)
        g.home_pick(2)                                  # DEALER
        for _ in range(model):
            g.tap("down")
        price = CAT.level_cost(CAT.CARS[model][5], MAX3X)
        assert number_after(s, 22, "PRICE") == price
        before = credits(g.sav())
        g.tap("a", settle=30)
        sav = g.sav()
        assert before - credits(sav) == price
        slot = sav[SV_CAR]
        assert sav[SV_CARS + slot * SVC_REC] == model and sav[SV_CARS + slot * SVC_REC + SVC_LEVEL] == MAX3X
        # a part for it, in the tune shop
        g.home_pick(3)
        for _ in range(g.shop_row(part)):
            g.tap("down")
        pprice = CAT.level_cost(CAT.PARTS[part][2], MAX3X)
        assert number_after(s, 22, "PRICE") == pprice
        before = credits(g.sav())
        g.tap("a", settle=20)
        assert before - credits(g.sav()) == pprice
        g.tap("b", settle=70)
        # its resale: shown, then (back on NORMAL) still 60 % of the MAX 3X price
        sale = CAT.sale_price(model, MAX3X)
        assert sale == price * 6 // 10
        g.home_pick(1)                                  # GARAGE
        # slot 0: the car the career had before the levels (its level byte
        # 0) sells at the catalogue's 60 %, as it always did
        rec = g.sav()[SV_CARS:SV_CARS + SVC_REC]
        assert slot == 1 and rec[0] == 1 and rec[SVC_LEVEL] == 0
        assert number_after(s, 26, "SELL") == CAT.CARS[1][5] * 6 // 10
        for _ in range(slot):
            g.tap("down")
        assert number_after(s, 26, "SELL") == sale
        set_level(g, NORMAL)
        g.tap("up")
        g.tap("down")
        assert number_after(s, 26, "SELL") == sale
        before = credits(g.sav())
        g.tap("y")
        g.tap("y", settle=20)
        assert credits(g.sav()) - before == sale
        assert g.sav()[SV_CARS + slot * SVC_REC] >= len(CAT.CARS), "the car was not sold"


# --- 4. the rivals' pace ----------------------------------------------------------------
@pytest.mark.parametrize("event,level", [(3, MAX5X), (8, MAX9X), (0, HARD)])
def test_the_rivals_pace_is_the_levels(event, level):
    """MAX nX races HARD's field (HARD_FIELDS), every rival (1 + p) times as
    quick everywhere: its top speed and corner paces x (1 + p), its pull
    x (1 + p)^2 on a stretched row, the followers' braking x (1 + p)^2; the
    top speed held just under 8 texels a tick (the engine's limit, the hold
    binding for every rival of PRO TROPHY 3 on MAX 9X). HARD: the catalogue's
    own. Read: each rival's fields and row as the arm resolved them,
    US_LNDEC / US_LNDEC2, US_LEVEL."""
    field = CAT.HARD_FIELDS[event]
    with Session() as s:
        onto_grid(s, event, level)
        assert s.u8("US_LEVEL") == level
        dec = lv_mul(lv_mul(DECEL, level), level)
        assert (s.u16("US_LNDEC", "race"), s.u16("US_LNDEC2", "race")) == (dec, 2 * dec)
        # the rubber band (fgtr_arm): off on every MAX level (US_NOCATCH bit
        # 1), HARD's row on HARD; test_forge_gt_rubberband races it
        assert bool(s.u16("US_NOCATCH", "race") & 2) == (level >= MAX), s.u16("US_NOCATCH", "race")
        assert s.u16("US_RBTAB", "race") == CAT.RB_N
        cars = s.g.cars()
        held = 0
        for k, (m, tu, _p, d) in enumerate(field, 1):
            want = rival_on(m, tu, d, level)
            got = {f: cars[k][f] for f in want}
            got["ACCROW"] = tuple(s.g.accrow(cars[k]["ACCROW"]))
            assert got == want, f"{CAT.LEVEL_NAMES[level]} event {event}: rival {k} {got}, want {want}"
            held += got["VMAX"] == SPD_MAX
            if level >= MAX:
                base = rival_on(m, tu, d, HARD)
                assert got["AITOP"] > base["AITOP"] and got["AISPD"] >= base["AISPD"]
        print(f"{CAT.LEVEL_NAMES[level]} event {event}: {held} rival(s) at the speed limit")
        if (event, level) == (8, MAX9X):
            assert held == 5, "PRO TROPHY 3 on MAX 9X: every rival should be held at the engine's limit"
        player = cars[0]
        assert player["VMAX"] == player["AITOP"] < SPD_MAX     # the player's car is never scaled


# --- 5. a whole race at MAX 9X ------------------------------------------------------------
def test_a_whole_race_at_max_9x_finishes_clean():
    """PRO TROPHY 1 (SUNSET BAY, four laps; HARD's field, two of its rivals
    held at the engine's speed limit) on MAX 9X, the player in a maxed AEGIR
    LM driven by the pure-pursuit driver to the flag. Every
    rival's speed stays under the engine's limit; none stands still for good
    (its waypoint moves at least every 15 s); (int17, audit A1-4) EVERY rival
    is home under its own power — its CF_PLACE, which only the line sets, read
    on every frame of the race — before the race leaves for RESULTS (so the
    player, at MAX 9X's pace, is last: 6th); the floor in VRAM matches the
    world map every ten seconds; no frame is dropped."""
    event = 6
    track = CAT.EVENTS[event][1]
    with Session() as s:
        g = s.g
        onto_grid(s, event, MAX9X, model=7, parts=(1 << 24) - 1)
        state = {"wp": [None] * 6, "since": [0] * 6, "worst": [0] * 6, "top": 0, "floor": 0,
                 "home": [None] * 6}
        places = s.at("US_CARS", "race") + CF["PLACE"] * 12

        def on(f, gg):
            for k, p in enumerate(struct.unpack("<6H", s.m.read_bytes(W, places, 12))):
                if p and state["home"][k] is None:
                    state["home"][k] = (p, f)
            if f % 15:
                return
            cs = gg.cars()
            for k in range(1, 6):
                c = cs[k]
                state["top"] = max(state["top"], c["SPD"])
                assert c["SPD"] <= SPD_MAX, f"rival {k} at {c['SPD']} over the engine's limit"
                if c["PLACE"]:
                    state["since"][k] = 0
                elif c["WP"] == state["wp"][k]:
                    state["since"][k] += 15
                    state["worst"][k] = max(state["worst"][k], state["since"][k])
                else:
                    state["since"][k] = 0
                state["wp"][k] = c["WP"]
            if f % 600 == 0 and gg.race("US_PHASE") == 1:
                D.assert_floor_matches_world(s, track, f"frame {f}")
                state["floor"] += 1
        place, frames, _laps = g.drive(on_frame=on)
        print(f"MAX 9X PRO TROPHY 1: place {place}, {frames} frames, rival top speed {state['top']}, "
              f"longest a rival stood on one waypoint {max(state['worst'])} frames, "
              f"{state['floor']} floor checks, dropped {g.dropped}, worst {g.worst_v} of {g.lines}")
        assert s.u8("US_PAGE") == MP_RESULTS and 1 <= place <= 6
        print("home (place, frame):", state["home"])
        missing = [k for k in range(1, 6) if state["home"][k] is None]
        assert not missing, f"rival(s) {missing} never finished: {state['home']}"
        assert sorted(p for p, _f in state["home"]) == list(range(1, 7)), state["home"]
        assert state["home"][0][0] == place == 6, (place, state["home"])
        hard_top = max(rival_on(m, tu, d, HARD)["AITOP"] for m, tu, _p, d in CAT.HARD_FIELDS[event])
        assert state["top"] > hard_top, f"no rival ran past HARD's quickest top speed ({hard_top})"
        assert max(state["worst"]) < 15 * 60, "a rival stood on one waypoint for 15 s"
        assert state["floor"] >= 3
        assert g.dropped == 0, f"{g.dropped} frames dropped"


# --- 6. the level kept ------------------------------------------------------------------
def test_the_level_is_chosen_on_options_and_survives_a_power_cycle():
    """OPTIONS' LEVEL: right steps NORMAL, HARD, MAX, MAX 2X .. MAX 9X and is
    refused past it; left steps back; A goes one up and round. Each change is
    the level byte and HARD's bit in the block and the battery; HOME and
    EVENTS show it. Then a power cycle: the career is still MAX 9X. Read:
    the LEVEL row in VRAM, SV_LEVEL / SV_OPT in work RAM and the battery
    slot, US_LEVEL. (int16: a career with every level open — the GRAND
    FINAL won at MAX 9X, the CHAMPION mark 11; the unlock rule itself is
    tests/test_forge_gt_ending.py's.)"""
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=90000, model=0)
        b = bytearray(g.sav())
        b[SV_CHAMP] = len(CAT.LEVEL_NAMES)                      # every level open
        g.m.write_bytes(W, g.sym("US_SAV")["start"], bytes(b))
        g.home_pick(play.HOME_OPTIONS)
        g.tap("down")
        g.tap("down")
        for level, name in enumerate(CAT.LEVEL_NAMES):
            row = [r.strip() for r in s.text_rows()[10:11]][0]
            assert row == f">LEVEL   {name}", row
            sav = g.sav()
            assert sav[SV_LEVEL] == level and bool(sav[SV_OPT] & play.OPT_HARD) == (level >= HARD)
            if level:                                   # (each change saved)
                assert slot_block(s, 0) == sav
            g.tap("right")
        assert g.sav()[SV_LEVEL] == MAX9X, "right went past MAX 9X"
        g.tap("left")
        assert g.sav()[SV_LEVEL] == MAX9X - 1
        g.tap("a")
        g.tap("a", settle=20)
        assert g.sav()[SV_LEVEL] == NORMAL and not g.sav()[SV_OPT] & play.OPT_HARD, "A did not go round"
        g.tap("left")
        assert g.sav()[SV_LEVEL] == NORMAL, "left went under NORMAL"
        for _ in range(10):
            g.tap("right")
        assert g.sav()[SV_LEVEL] == MAX9X and slot_block(s, 0) == g.sav()
        g.tap("b", settle=30)
        assert "LEVEL MAX 9X" in s.text_rows()[25]                      # HOME
    with Session(battery="keep") as s:
        g = s.g
        g.boot_to_home()
        assert g.sav()[SV_LEVEL] == MAX9X, "the level did not survive a power cycle"
        assert "LEVEL MAX 9X" in s.text_rows()[25]
        assert s.u8("US_LEVEL") == MAX9X
        g.home_pick(0)
        assert "LEVEL MAX 9X" in s.text_rows()[25]                      # EVENTS


def rival_held(model: int, tune: int, level: int) -> bool:
    """A rival is held at an engine limit on `level`: its top speed x (1 + p)
    over SPD_MAX, or a corner pace x (1 + p) over a byte (rival_on's own
    arithmetic, before its clamps)."""
    import field_design as FD
    T = FD.tables()
    _acc, top, grip, _brk, _hnd = FD.rival_levels(model, tune)
    cb = CAT.gear_combo(model, 0, 0, top)
    paces = [T.u16(T.off[k] + 2 * grip) >> 1 for k in ("AISPD", "AISPDD")]
    return lv_mul(cb.vmax88, level) > SPD_MAX or any(lv_mul(x, level) > 255 for x in paces)


def test_options_describes_each_level_without_overstating():
    """(int17, audit A1-3) OPTIONS' detail for LEVEL, read from the BG3 map
    in VRAM at all eleven levels. NORMAL and HARD say what they are (HARD
    names its run-off); MAX nX says RIVALS +N0% while no rival of any HARD
    field is held at an engine limit on it, and RIVALS UP TO +N0% from the
    first level on which one is (worked out here from every HARD field, not
    read from the ROM) -- never a flat figure some rival does not reach;
    PRIZES -N0%  PRICES +N0% on every MAX level, and (int17) that it is a
    new climb where a win opens the next; every line inside the strip's 28
    columns."""
    fields = [(m, tu) for f in CAT.HARD_FIELDS for m, tu, _p, _d in f]
    held = [lv for lv in range(MAX, MAX9X + 1) if any(rival_held(m, tu, lv) for m, tu in fields)]
    assert held and held == list(range(held[0], MAX9X + 1)), held
    assert not any(rival_held(m, tu, HARD) for m, tu in fields)
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=90000, model=0)
        b = bytearray(g.sav())
        b[SV_CHAMP] = len(CAT.LEVEL_NAMES)                      # every level open
        g.m.write_bytes(W, g.sym("US_SAV")["start"], bytes(b))
        g.home_pick(play.HOME_OPTIONS)
        g.tap("down")
        g.tap("down")
        for level, name in enumerate(CAT.LEVEL_NAMES):
            rows = s.text_rows()
            assert rows[10].strip() == f">LEVEL   {name}", rows[10]
            text = [rows[r][2:30].rstrip() for r in (22, 23, 24)]
            for r in (22, 23, 24):
                assert rows[r][:2] == "  " and rows[r][30:] == "  ", f"{name}: row {r} outside the strip: {rows[r]!r}"
            if level == NORMAL:
                assert text == ["THE GAME AS IT WAS MADE", "A PODIUM OPENS THE NEXT", ""], text
            elif level == HARD:
                assert "QUICKER RIVALS" in text[0] and "RUN-OFF" in " ".join(text), text
                assert text[0] == "QUICKER RIVALS, LESS EASING,", text   # (rubber band: HARD's milder row)
                assert "SLOWER RESCUES" in " ".join(text), text      # (int17b: the rescue hold)
                assert text[2] == "TOP TWO OPEN THE NEXT", text
            else:
                pc = CAT.level_n(level) * 10
                rivals = f"HARD, AND RIVALS {'UP TO ' if level in held else ''}+{pc}%"
                assert text[0] == rivals, (name, text[0], rivals)
                assert text[1] == f"PRIZES -{pc}%  PRICES +{pc}%", text
                assert text[2] == "NEW CLIMB: A WIN OPENS NEXT", text      # (int17: each MAX a climb)
            g.tap("right")
    print(f"first level with a rival held: {CAT.LEVEL_NAMES[held[0]]}")


def test_an_old_hard_career_loads_as_hard():
    """A career saved before the levels: HARD's bit set and the level byte
    (then spare) 0 — the block the previous ROM writes, checksummed and saved
    by the game. After a power cycle it is HARD: OPTIONS and HOME say so,
    US_LEVEL is 1, its race is HARD's field at the catalogue's pace with
    NORMAL's braking, and a 3rd place does not open the next event."""
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=500000, model=2, prog=0)
        g.set_options(hard=True)                        # the bit alone
        g.home_pick(play.HOME_SAVE)
        blk = slot_block(s, 0)
        assert blk[SV_LEVEL] == 0 and blk[SV_OPT] & play.OPT_HARD
    with Session(battery="keep") as s:
        g = s.g
        g.boot_to_home()
        assert g.sav()[SV_LEVEL] == 0 and "LEVEL HARD" in s.text_rows()[25]
        assert s.u8("US_LEVEL") == HARD
        g.home_pick(play.HOME_OPTIONS)
        assert s.text_rows()[10].strip() == "LEVEL   HARD"
        g.tap("b", settle=30)
        g.enter_event(0)
        cars = g.cars()
        for k, (m, tu, _p, d) in enumerate(CAT.HARD_FIELDS[0], 1):
            want = rival_on(m, tu, d, HARD)
            got = {f: cars[k][f] for f in want}
            got["ACCROW"] = tuple(g.accrow(cars[k]["ACCROW"]))
            assert got == want
        assert s.u16("US_LNDEC", "race") == DECEL and s.u16("US_NOCATCH", "race") == 0 \
            and s.u16("US_RBTAB", "race") == CAT.RB_N          # HARD's rubber band
        finish_as(s, 3)
        assert g.sav()[SV_PROG] == 0, "HARD: a 3rd place opened the next event"


# --- 8. (int17) each MAX level a fresh climb ---------------------------------------
def test_a_max_climb_opens_on_wins_survives_a_power_cycle_and_leaves_hard_alone():
    """(int17, the owner's decision on int16 audit-1 A1-1) A career that has
    won HARD's GRAND FINAL (the mark 2: MAX its top open level) with HARD's
    whole calendar open (SV_PROG 11), its MAX run at ROOKIE CUP 1 (SV_MRUN
    $20). On MAX, EVENTS offers ROOKIE CUP 1 alone (each event's detail line
    in VRAM: A: RACE or LOCKED). 2nd there opens nothing (run and shared
    progress unchanged, block = battery); 1st opens the next event on MAX
    only (run $21). After a power cycle MAX still offers ROOKIE CUP 1 and
    ROOKIE CUP 2, the run $21 in the battery and in work RAM; HARD (left on
    OPTIONS) still offers every event — its shared progress untouched."""
    every = [True] * len(CAT.EVENTS)
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=500000, model=2, prog=len(CAT.EVENTS) - 1)
        b = bytearray(g.sav())
        b[SV_CHAMP], b[SV_MRUN], b[SV_LEVEL] = HARD + 1, MAX << 4, MAX
        b[SV_OPT] |= play.OPT_HARD
        g.m.write_bytes(W, g.sym("US_SAV")["start"], bytes(b))
        assert s.events_open() == [True] + [False] * (len(CAT.EVENTS) - 1)
        g.enter_event(0)
        finish_as(s, 2)
        sav = g.sav()
        assert (sav[SV_MRUN], sav[SV_PROG]) == (MAX << 4, len(CAT.EVENTS) - 1), (sav[SV_MRUN], sav[SV_PROG])
        assert "NEXT EVENT UNLOCKED" not in s.text() and slot_block(s, 0) == sav
        g.tap("a", settle=80)                           # CONTINUE -> EVENTS
        g.tap("b", settle=70)                           # -> HOME
        g.enter_event(0)
        finish_as(s, 1)
        sav = g.sav()
        assert (sav[SV_MRUN], sav[SV_PROG]) == (MAX << 4 | 1, len(CAT.EVENTS) - 1), (sav[SV_MRUN], sav[SV_PROG])
        assert "NEXT EVENT UNLOCKED" in s.text() and slot_block(s, 0) == sav
    with Session(battery="keep") as s:
        g = s.g
        g.boot_to_home()
        assert g.sav()[SV_MRUN] == slot_block(s, 0)[SV_MRUN] == MAX << 4 | 1
        assert s.u8("US_LEVEL") == MAX
        assert s.events_open() == [True, True] + [False] * (len(CAT.EVENTS) - 2)
        g.home_pick(play.HOME_OPTIONS)
        g.tap("down")
        g.tap("down")
        g.tap("left")
        assert s.text_rows()[10].strip() == ">LEVEL   HARD"
        g.tap("b", settle=30)
        assert s.events_open() == every, "HARD's shared progress was touched"
        assert g.sav()[SV_PROG] == len(CAT.EVENTS) - 1 and g.sav()[SV_MRUN] == MAX << 4 | 1


def test_a_career_saved_before_the_climb_loads_its_max_run_at_rookie_cup_1():
    """(int17) A career as int16 saved it: HARD's GRAND FINAL won (the mark
    2), level MAX, every event open on the shared progress (SV_PROG 11),
    byte 67 zero (spare then) — checksummed and saved by the game. After a
    power cycle: the run reads ROOKIE CUP 1 alone on MAX (EVENTS, VRAM),
    the load makes the byte MAX's run ($20) in work RAM only — not one
    cartridge-RAM byte written from power-on to HOME (the write counters) and
    the battery's byte still 0 — and HARD still offers every event."""
    with Session() as s:
        g = s.g
        g.boot_to_home()
        g.poke_career(credits=500000, model=2, prog=len(CAT.EVENTS) - 1)
        b = bytearray(g.sav())
        b[SV_CHAMP], b[SV_MRUN], b[SV_LEVEL] = HARD + 1, 0, MAX
        b[SV_OPT] |= play.OPT_HARD
        g.m.write_bytes(W, g.sym("US_SAV")["start"], bytes(b))
        g.home_pick(play.HOME_SAVE)
        blk = slot_block(s, 0)
        assert blk[SV_MRUN] == 0 and blk[SV_CHAMP] == HARD + 1 and blk[SV_LEVEL] == MAX
    with Session(battery="keep") as s:
        g = s.g
        w0 = s.battery_writes()
        before = s.battery_bytes()
        g.boot_to_home()
        s.assert_no_battery_writes(w0, "loading an int16 career")
        assert s.battery_bytes() == before
        assert slot_block(s, 0)[SV_MRUN] == 0 and g.sav()[SV_MRUN] == MAX << 4
        assert s.events_open() == [True] + [False] * (len(CAT.EVENTS) - 1)
        b = bytearray(g.sav())
        b[SV_LEVEL] = HARD
        g.m.write_bytes(W, g.sym("US_SAV")["start"], bytes(b))
        assert s.events_open() == [True] * len(CAT.EVENTS)


# --- 7. DEBUG -------------------------------------------------------------------------------
CODE = ["left", "up", "down", "right", "up", "down", "right", "up", "l", "r"]


def test_a_debug_session_at_max_writes_nothing():
    """The title's code, then MAX on OPTIONS, a car bought at MAX's price, a
    race won to RESULTS at MAX's prize: the career in work RAM shows each,
    and all of cartridge RAM is what it was before the session's first
    press — and (int17, audit A1-4) not one byte of it WRITTEN since, so a
    write of the value already there fails too. Read: cartridge RAM byte for
    byte and the memory system's write counter of each of its bytes, the
    block in work RAM."""
    with Session() as s:
        g = s.g
        g.pass_intro()
        s.m.advance(90)
        before = s.battery_bytes()
        w0 = s.battery_writes()
        for b in CODE:
            g.tap(b, settle=3)
        s.m.advance(20)
        assert s.u8("US_CODE") == 1
        g.tap("start")
        g.wait_scene(D.SCENE_MENU)
        assert s.u8("US_PAGE") == play.MP_HOME
        g.home_pick(play.HOME_OPTIONS)
        g.tap("down")
        g.tap("down")
        g.tap("right")
        g.tap("right")
        assert g.sav()[SV_LEVEL] == MAX and s.battery_bytes() == before
        s.assert_no_battery_writes(w0, "a DEBUG session's level change")
        g.tap("b", settle=30)
        cash = credits(g.sav())
        g.buy_car(2)
        assert cash - credits(g.sav()) == CAT.level_cost(CAT.CARS[2][5], MAX)
        assert s.battery_bytes() == before, "a purchase at MAX wrote the battery"
        s.assert_no_battery_writes(w0, "a DEBUG session's purchase at MAX")
        assert s.events_open() == [True] * len(CAT.EVENTS), "(int17) DEBUG: not every event open on MAX"
        s.assert_no_battery_writes(w0, "a DEBUG session's EVENTS on MAX")
        cash = credits(g.sav())
        g.enter_event(0)
        finish_as(s, 1)
        assert credits(g.sav()) - cash == CAT.level_prize(CAT.EVENTS[0][4][0], MAX)
        assert s.battery_bytes() == before, "a race at MAX wrote the battery"
        s.assert_no_battery_writes(w0, "a DEBUG session's race at MAX")
