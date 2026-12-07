"""forge_gt (SUPERFORGE GT) — lap times, personal bests and course records.

runtime: ~25 min (two forked whole-race probes, NTSC and PAL, and six
powered-on sessions, four of them with whole races).

The owner: "I'd like to see us track each lap time, then display them at the
end of the race when you cross the finish line. If you set a new record,
either your personal record or a 'world record' it should display that."
(docs/fgt/design.md §3 "Lap times and records".)

What each test READS (CLAUDE.md "a test name is a contract"):

  * the splits are read from work RAM where the race stored them (US_LAPT),
    and held against the crossings the emulator SAW: car 0's lap count going
    up, and the race clock read after that frame (the HUD's own clock);
  * the lap board is read from the BG3 TILEMAP IN VRAM — glyphs and each
    cell's palette field (gold = the quickest lap, the banners) — never from
    the WRAM shadow the menu writes;
  * bests and records are read from CARTRIDGE RAM (the save block's SV_PB, the
    course-record block), byte for byte, before and after power cycles; their
    checksums are worked out here from the design record's rule;
  * the frame cost is the main loop's own stamp (US_LOAD_V) after every frame
    of a whole race on each console, and the 60 fps witness (US_FRAMES).

State cycles driven: a personal best set, then a slower race that does not
beat it, then a power cycle; a course record set by one career, a power
cycle, and another career's race; a DEBUG session's race; an erase; a
version-3 battery read.
"""
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
import play  # noqa: E402

sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
import gen_game_data as CAT  # noqa: E402
import rec_seeds  # noqa: E402

INC = D.equates(D.SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
SAVE_VERSION = INC["FGT_SAVE_VERSION"]
SV_SIZE, SV_PB, SV_NAME, SV_CARS, SV_CAR = INC["SV_SIZE"], INC["SV_PB"], INC["SV_NAME"], 12, 8
SV_OPT = INC["SV_OPT"]
CR_REC = INC["CR_REC"]
# (int26) the course records: a table a difficulty level (forge_gt.inc LR_*)
LR_SUM, LR_TAB = INC["LR_SUM"], INC["LR_TAB"]
LR_LEVEL = len(CAT.TRACK_NAMES) * CR_REC
LR_SIZE = LR_TAB + len(CAT.LEVEL_NAMES) * LR_LEVEL
LREC_VERSION = CAT.LREC_VERSION                # (generated: fgt_game.inc FGT_LREC_VERSION)
RES_NEW_PB, RES_NEW_CR = INC["RES_NEW_PB"], INC["RES_NEW_CR"]
assert (RES_NEW_PB, RES_NEW_CR) == (1, 2), "forge_gt.inc: the banner bits (read as plain numbers)"
MAGIC_WORD = ord("F") | SAVE_VERSION << 8
REC_MAGIC_WORD = ord("L") | LREC_VERSION << 8      # (int26) the per-level block's own
CODE = ["left", "up", "down", "right", "up", "down", "right", "up", "l", "r"]
LAPS_EVENT = 4                      # STREET CUP 2: RED MESA, three laps
SHOTS = SUPERFORGE / "build" / "fgt" / "laptimes_shots"


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()
    SHOTS.mkdir(parents=True, exist_ok=True)


def pal() -> dict:
    return D.equates(D.ASSETS / "fgt_ui_pal.inc")


def fmt(t: int) -> str:
    """Race ticks as the game prints a time: m'ss"cc, cc = the tick * 5 / 3."""
    return f"{t // 3600}'{t // 60 % 60:02d}\"{t % 60 * 5 // 3:02d}"


def words(b: bytes) -> tuple:
    return struct.unpack(f"<{len(b) // 2}H", b)


def believed(block: bytes) -> bool:
    """The career block's rule (design record §3): magic 'F' + the version,
    a checksum = the magic plus every word from the credits on."""
    w = words(block)
    return block[:2] == bytes([ord("F"), SAVE_VERSION]) and (MAGIC_WORD + sum(w[2:])) & 0xFFFF == w[1]


def rec_believed(block: bytes) -> bool:
    """The course-record block's rule (int26: the per-level block): magic 'L'
    + FGT_LREC_VERSION, a checksum = the magic plus every word from LR_TAB on."""
    w = words(block)
    return block[:2] == bytes([ord("L"), LREC_VERSION]) and \
        (REC_MAGIC_WORD + sum(w[LR_TAB // 2:])) & 0xFFFF == w[LR_SUM // 2]


def stamp_rec(block: bytearray) -> bytes:
    block[0:2] = bytes([ord("L"), LREC_VERSION])
    struct.pack_into("<H", block, LR_SUM, (REC_MAGIC_WORD + sum(words(bytes(block))[LR_TAB // 2:])) & 0xFFFF)
    return bytes(block)


def stamp_career(block: bytearray) -> bytes:
    block[0:2] = bytes([ord("F"), SAVE_VERSION])
    struct.pack_into("<H", block, 2, (MAGIC_WORD + sum(words(bytes(block))[2:])) & 0xFFFF)
    return bytes(block)


def rec_at(track: int, level: int = 0) -> int:
    return LR_TAB + level * LR_LEVEL + track * CR_REC


def record(block: bytes, track: int, level: int = 0) -> tuple:
    """(ticks, initials) of one layout at one level (NORMAL by default: these
    tests' careers are NORMAL's) in a course-record block."""
    at = rec_at(track, level)
    return struct.unpack_from("<H", block, at)[0], block[at + 2:at + 5].decode()


def pb(block: bytes, track: int) -> int:
    """a FIRST visit's best lap (layouts 0..5: SV_PB); a revisit's is in the
    RV block (tests/test_fgt_revisits.py)"""
    assert track < CAT.N_FIRST, track
    return struct.unpack_from("<H", block, SV_PB + track * 2)[0]


def slot(s: Session, n: int) -> bytes:
    at = s.at("ES_S_FGT_SAVE_RAM") + n * SV_SIZE
    return s.battery_bytes()[at:at + SV_SIZE]


def recs(s: Session) -> bytes:
    at = s.at("ES_S_FGT_LREC_RAM")
    return s.battery_bytes()[at:at + LR_SIZE]


def board(s: Session) -> dict:
    """The RESULTS page's lap board, read from the text layer in VRAM."""
    rows = s.text_rows()
    laps = []
    for r in range(8, 14):
        if rows[r][2:5] == "LAP":
            laps.append((rows[r][2:15], s.text_attr(r, 2)))
    banners = [(rows[r].strip(), s.text_attr(r, 7)) for r in (17, 18) if rows[r].strip()]
    return dict(rows=rows, laps=laps, total=rows[15][2:15], pb=rows[9][16:29].strip(),
                cr=rows[12][16:29], banners=banners)


def race(s: Session, event: int, pace=1.0) -> list:
    """Drive `event` to the RESULTS page; the race's splits (US_LAPT)."""
    g = s.g
    g.enter_event(event, settle=2)
    g.drive(pace=pace)
    g.wait_scene(D.SCENE_MENU)
    s.m.advance(40)
    assert s.u8("US_PAGE") == 5 and "RESULTS" in s.text_rows()[2]
    n = s.u8("US_LAPN")
    assert n == CAT.EVENTS[event][2], f"{n} laps stored of {CAT.EVENTS[event][2]}"
    return list(struct.unpack(f"<{n}H", s.m.read_bytes(W, s.at("US_LAPT"), 2 * n)))


def shot(s: Session, name: str):
    s.screenshot(SHOTS / name)


# =============================================================================
# the splits, the board and the frame cost: one whole race on each console
# =============================================================================
@pytest.fixture(scope="module")
def probes():
    out = {}
    for region in ("ntsc", "pal"):               # one emulator at a time
        env = dict(os.environ, SF_REGION=region)
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_laps_probe.py"),
                            str(LAPS_EVENT), str(SHOTS / f"board_{region}.png")],
                           cwd=SUPERFORGE, env=env, capture_output=True, text=True)
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTLAPS ")]
        assert r.returncode == 0 and line, f"{region} probe failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
        out[region] = json.loads(line[-1][8:])
    return out


@pytest.mark.parametrize("region", ["ntsc", "pal"])
def test_the_splits_are_each_laps_time_and_sum_to_the_race_time(probes, region):
    """A three-lap race: the game stores one split a lap, as the car crosses
    the line. Each must be the race clock at that crossing less the clock at
    the one before (the first lap from the green: the clock's zero), and they
    sum to the race time handed to RESULTS. On NTSC (a tick a frame) exactly;
    on PAL a frame that ran two ticks may hold one tick past the crossing."""
    p = probes[region]
    laps = CAT.EVENTS[LAPS_EVENT][2]
    assert p["lapn"] == laps
    split = p["lapt"][:laps]
    assert p["lapt"][laps:] == [0] * (6 - laps)
    x = [c for c in p["crossings"] if c["lap"] >= 2]
    assert [c["lap"] for c in x] == list(range(2, laps + 2)), p["crossings"]
    seen = [x[0]["clock"]] + [b["clock"] - a["clock"] for a, b in zip(x, x[1:])]
    slack = [0 if c["ticks_in_frame"] == 1 else 1 for c in x]
    for k, (got, want, sl) in enumerate(zip(split, seen, slack)):
        # (int8) the lap BEFORE may have begun on a two-tick frame too: the
        # clock read at that frame's end is then a tick past its crossing, so
        # the difference reads one short (PAL STREET CUP 2 on int8's field:
        # crossings 21064 on a two-tick frame and 25427, stored 4364 = 25427
        # - 21063, and the splits sum to the clock exactly)
        pre = slack[k - 1] if k else 0
        assert want - sl <= got <= want + (sl if k else 0) + pre and abs(sum(split[:k + 1]) - x[k]["clock"]) <= sl, \
            f"{region} lap {k + 1}: stored {got}, the clock at the line says {want} (slack {sl})"
    assert sum(split) == p["res_time"], f"{region}: splits {split} sum {sum(split)}, race time {p['res_time']}"
    assert x[-1]["clock"] == p["res_time"], "the clock moved on after the flag"
    assert all(t > 30 * 60 for t in split), f"a lap shorter than half a minute: {split}"


def test_the_board_shows_every_lap_the_quickest_in_gold_and_the_total(probes):
    """The RESULTS page (NTSC probe): every lap in the game's own time format
    (the HUD's m'ss"cc), the quickest in the gold set and the others white,
    the total equal to the race time, the career's best and the course record
    as cartridge RAM now holds them, and the banners the result earned."""
    p = probes["ntsc"]
    colours = pal()
    rows, attrs = p["rows"], p["attrs"]
    split = p["lapt"][:p["lapn"]]
    best = split.index(min(split))
    for k, t in enumerate(split):
        assert rows[8 + k][2:15] == f"LAP {k + 1} {fmt(t)}", rows[8 + k]
        want = colours["FGT_TEXT_GOLD"] if k == best else colours["FGT_TEXT_WHITE"]
        glyphs = [a for a, ch in zip(attrs[8 + k][2:15], rows[8 + k][2:15]) if ch != " "]
        assert glyphs == [want] * 11, f"lap {k + 1}: palette {attrs[8 + k][2:15]}"
    assert rows[8 + len(split)][2:16].strip() == "", "a lap more than the race had"
    assert rows[15][2:15] == f"TOTAL {fmt(p['res_time'])}"
    assert f"TIME   {fmt(p['res_time'])}" in rows[24], "the detail strip's race time"
    assert rows[6][2:11] == "LAP TIMES" and "CONTINUE" in rows[6]
    track = p["track"]
    sav, rec = bytes(p["sav"]), bytes(p["rec"])
    assert pb(sav, track) == min(split), "a first race here is the career's best"
    assert rows[8][16:29] == "PERSONAL BEST" and rows[9][22:29] == fmt(pb(sav, track))
    t, who = record(rec, track)
    assert rows[11][16:29] == "NORMAL RECORD" and rows[12][16:29] == f"{who}   {fmt(t)}"
    want = ["NEW PERSONAL BEST"] + (["NEW COURSE RECORD"] if p["res_rec"] & RES_NEW_CR else [])
    assert [rows[r].strip() for r in (17, 18) if rows[r].strip()] == want
    assert all(a == colours["FGT_TEXT_GOLD"] for a, ch in zip(attrs[17][7:24], rows[17][7:24]) if ch != " ")


@pytest.mark.parametrize("region", ["ntsc", "pal"])
def test_the_lap_hook_costs_no_frame_on_either_console(probes, region):
    """The split is stored only on the tick the car crosses the line (a far
    call from fgtr_track): the whole race, frame by frame, from the green
    through the run home, must keep 60 fps (no frame uncounted) and every
    frame under 95 % of the console's lines — the crossing frames included."""
    p = probes[region]
    lines = p["lines"]
    assert p["dropped"] == 0, f"{region}: {p['dropped']} frame(s) overran"
    assert p["worst"] < 0.95 * lines, f"{region}: the dearest frame took {p['worst']} of {lines} lines"
    for c in p["crossings"]:
        assert c["cost"] < 0.95 * lines, f"{region}: the crossing into lap {c['lap']} took {c['cost']} lines"
    print(f"\n{region}: whole race worst {p['worst']} / {lines}; crossing frames "
          + ", ".join(f"lap {c['lap']}: {c['cost']} (+-30 frames max {max(c['around'])})"
                      for c in p["crossings"]))


# =============================================================================
# bests and records on the battery
# =============================================================================
def test_a_personal_best_is_saved_survives_a_power_cycle_and_a_slower_race_keeps_it():
    """A career's first race on a circuit sets its best lap there (the banner,
    and the battery's SV_PB); a slower race shows no banner and leaves it, byte
    for byte; a power cycle brings it back in the career."""
    track = CAT.EVENTS[0][1]
    with Session() as s:
        g = s.g
        g.boot_to_home(name="PBX")
        g.poke_career(credits=1000, model=2, prog=0)
        assert pb(g.sav(), track) == 0, "a new career has a best lap"
        split = race(s, 0)
        b = board(s)
        assert ("NEW PERSONAL BEST", pal()["FGT_TEXT_GOLD"]) in b["banners"], b["banners"]
        assert s.u8("US_RES_REC") & RES_NEW_PB
        first = slot(s, 0)
        assert believed(first) and pb(first, track) == min(split), \
            f"the battery's best {pb(first, track)}, the race's laps {split}"
        assert b["pb"] == fmt(min(split))
        g.tap("a", settle=70)                     # RESULTS -> EVENTS
        assert "EVENTS" in s.text_rows()[2]
        g.tap("b", settle=70)                     # HOME
        slow = race(s, 0, pace=0.6)
        assert min(slow) > min(split), f"the slow race was not slower: {slow} against {split}"
        b = board(s)
        assert b["banners"] == [], f"a slower race announced {b['banners']}"
        assert s.u8("US_RES_REC") == 0
        assert b["pb"] == fmt(min(split)), "the board's best is not the one kept"
        shot(s, "board_no_banner.png")
        second = slot(s, 0)
        assert believed(second) and pb(second, track) == min(split)
        assert second[SV_PB:SV_PB + 12] == first[SV_PB:SV_PB + 12], "a slower race touched the bests"
    with Session(battery="keep") as s:
        g = s.g
        g.boot_to_home()                          # slot 0, the career PBX
        assert bytes(g.sav()[SV_NAME:SV_NAME + 3]) == b"PBX"
        assert pb(g.sav(), track) == min(split) and slot(s, 0) == second


def slow_records(s: Session, track: int, ticks: int, who: bytes) -> bytes:
    """The battery as it stands with one circuit's NORMAL course record
    replaced (a test aid, stamped by the block's own rule): something a stock
    car beats."""
    raw = bytearray(s.battery_bytes())
    at = s.at("ES_S_FGT_LREC_RAM")
    block = bytearray(raw[at:at + LR_SIZE])
    assert rec_believed(bytes(block)), "the course records were not on the battery"
    struct.pack_into("<H", block, rec_at(track), ticks)
    block[rec_at(track) + 2:rec_at(track) + 5] = who
    raw[at:at + LR_SIZE] = stamp_rec(block)
    return bytes(raw)


def test_a_course_record_set_by_one_career_shows_for_another_and_survives_a_power_cycle():
    """The course records belong to the cartridge: career ONE beats SUNSET
    BAY's record (both banners), the battery's record block then holds ONE's
    lap under ONE's initials; after a power cycle a second career's race there
    — slower — shows ONE's record on its board, with no record banner."""
    track = CAT.EVENTS[0][1]
    with Session() as s:
        s.g.boot_to_home(name="ONE")
        raw = slow_records(s, track, 59 * 60, b"XQZ")
    with Session(battery=raw) as s:
        g = s.g
        g.boot_to_home()                          # slot 0: ONE
        g.poke_career(credits=1000, model=2, prog=0)
        split = race(s, 0)
        b = board(s)
        gold = pal()["FGT_TEXT_GOLD"]
        assert b["banners"] == [("NEW PERSONAL BEST", gold), ("NEW COURSE RECORD", gold)], b["banners"]
        assert record(recs(s), track) == (min(split), "ONE") and rec_believed(recs(s))
        assert b["cr"] == f"ONE   {fmt(min(split))}"
        shot(s, "board_both_banners.png")
        others = [record(recs(s), t, lv) for lv in range(len(CAT.LEVEL_NAMES))
                  for t in range(len(CAT.TRACK_NAMES)) if (t, lv) != (track, 0)]
        kept = recs(s)
    with Session(battery="keep") as s:            # power off and on
        g = s.g
        assert recs(s) == kept, "the course records changed across the power cycle"
        g.boot_to_home(slot=1, name="TWO")
        assert recs(s) == kept
        g.poke_career(credits=1000, model=2, prog=0)
        slow = race(s, 0, pace=0.6)
        assert min(slow) > min(split)
        b = board(s)
        assert b["cr"] == f"ONE   {fmt(min(split))}", f"TWO's board shows {b['cr']!r}"
        assert [t for t, _a in b["banners"]] == ["NEW PERSONAL BEST"], b["banners"]
        assert recs(s) == kept, "a slower lap moved the record"
        assert [record(recs(s), t, lv) for lv in range(len(CAT.LEVEL_NAMES))
                for t in range(len(CAT.TRACK_NAMES)) if (t, lv) != (track, 0)] == others
        shot(s, "board_record_on_another_career.png")


def test_a_new_cartridge_holds_the_seeded_course_records():
    """A battery that has never held this format (noise) gets its course
    records from the seeds — worked out here, now, from the design data by
    the seed tool (int26: at each level, each layout's quickest rival lap in
    that level's field - 3 ticks, that rival's driver's initials) — written
    once the first career is saved, stamped by the block's rule."""
    want = rec_seeds.seeds()
    with Session() as s:
        at = s.at("ES_S_FGT_LREC_RAM")
        s.g.boot_to_home(name="NEW")
        block = recs(s)
        assert rec_believed(block), f"the record block was not written: {block.hex()}"
        for lv, row in enumerate(want):
            for t, (ticks, who, how) in enumerate(row):
                assert record(block, t, lv) == (ticks, who), \
                    f"{CAT.TRACK_NAMES[t]}: {record(block, t, lv)}, seed {how}"
                assert block[rec_at(t, lv) + 5] == 0
        assert s.m.read_bytes(W, s.at("US_REC"), LR_SIZE) == block
        assert at >= 0


def no_profile_pages(s: Session) -> list:
    """From now on EVERY emulated frame of this session reads US_PAGE (work
    RAM) and fails the frame it is DRIVERS or NEW DRIVER (the advance split
    into single frames: the pad is latched the same at each frame boundary
    either way, vendor/machine.py). Returns the pages seen, one a frame."""
    seen = []
    orig = s.m.advance
    at = s.at("US_PAGE")

    def advance(frames=1, pad1=None, pad2=None):
        for _ in range(frames):
            orig(1, pad1=pad1, pad2=pad2)
            page = s.m.read_bytes(W, at, 1)[0]
            assert page not in (play.MP_FILE, play.MP_NAME), \
                f"a DEBUG session showed page {page} (DRIVERS / NEW DRIVER) at frame {len(seen)}"
            seen.append(page)
        return s.m
    s.m.advance = advance
    return seen


def test_a_debug_session_shows_the_banners_and_writes_nothing():
    """The title's code: a DEBUG session, which opens on HOME on a fresh
    career named DBG in work RAM (no DRIVERS, no NEW DRIVER: US_PAGE read at
    every frame from the code's first press). Its race's laps are timed and
    held against the stored best and records — the banners show — but
    nothing is saved: all of cartridge RAM byte for byte as before the code
    after the purchase, the race, an option and B on HOME (refused), and the
    course records in work RAM untouched too (they are the cartridge's)."""
    track = CAT.EVENTS[0][1]
    with Session() as s:
        s.g.boot_to_home(name="OWN")
        raw = slow_records(s, track, 59 * 60, b"XQZ")
    with Session(battery=raw) as s:
        g = s.g
        before = s.battery_bytes()
        g.pass_intro()
        s.m.advance(90)
        seen = no_profile_pages(s)
        for b in CODE:
            g.tap(b, settle=3)
        s.m.advance(20)
        assert s.u8("US_CODE") != 0
        g.tap("start")
        g.wait_scene(D.SCENE_MENU)
        assert s.u8("US_PAGE") == play.MP_HOME, "START in a DEBUG session did not open on HOME"
        assert bytes(g.sav()[SV_NAME:SV_NAME + 3]) == b"DBG" and s.u8("US_SLOT") >= 3
        assert all(pb(g.sav(), t) == 0 for t in range(CAT.N_FIRST)), "not a fresh career"
        assert s.battery_bytes() == before, "opening the DEBUG career wrote to the battery"
        g.buy_car(2)                              # (a DEBUG career buys its car each time)
        assert s.battery_bytes() == before, "a DEBUG purchase wrote to the battery"
        rec_ram = s.m.read_bytes(W, s.at("US_REC"), LR_SIZE)
        split = race(s, 0)
        b = board(s)
        assert [t for t, _a in b["banners"]] == ["NEW PERSONAL BEST", "NEW COURSE RECORD"], b["banners"]
        assert b["cr"] == f"XQZ   {fmt(59 * 60)}", "the board's record is not the stored one"
        assert s.m.read_bytes(W, s.at("US_REC"), LR_SIZE) == rec_ram, "a DEBUG race changed the records"
        assert pb(g.sav(), track) == min(split), "the session's career (work RAM) keeps its best"
        assert s.battery_bytes() == before, "a DEBUG session wrote to the battery"
        g.tap("a", settle=70)                     # RESULTS -> EVENTS
        g.tap("b", settle=70)                     # -> HOME
        assert s.u8("US_PAGE") == play.MP_HOME
        opt = g.sav()[SV_OPT]
        g.home_pick(play.HOME_OPTIONS)
        g.tap("a", settle=20)                     # an option changes over (a save, normally)
        assert g.sav()[SV_OPT] == opt ^ play.OPT_MPH
        assert s.battery_bytes() == before, "a DEBUG option change wrote to the battery"
        g.tap("b", settle=70)                     # -> HOME
        g.tap("b", settle=70)                     # HOME: refused (a save + DRIVERS, normally)
        assert s.u8("US_PAGE") == play.MP_HOME
        assert s.battery_bytes() == before
        assert not {play.MP_FILE, play.MP_NAME} & set(seen) and len(seen) > 2000
    with Session(battery="keep") as s:
        assert s.battery_bytes() == before


def test_erasing_a_career_clears_its_best_laps_but_not_the_course_records():
    """A career with a best lap on every circuit (written as the format
    would, by its own rule) and course records held by it: erased on DRIVERS
    (Y, Y), its slot's bytes are all cleared — the bests with it — and the
    course-record block is untouched, byte for byte."""
    with Session() as s:
        s.g.boot_to_home(name="ERA")
        raw = bytearray(s.battery_bytes())
        at = s.at("ES_S_FGT_SAVE_RAM")
        block = bytearray(raw[at:at + SV_SIZE])
        for t in range(CAT.N_FIRST):               # (the first visits': SV_PB)
            struct.pack_into("<H", block, SV_PB + t * 2, 3000 + t)
        raw[at:at + SV_SIZE] = stamp_career(block)
        ra = s.at("ES_S_FGT_LREC_RAM")
        rblock = bytearray(raw[ra:ra + LR_SIZE])
        struct.pack_into("<H", rblock, rec_at(0), 2400)
        rblock[rec_at(0) + 2:rec_at(0) + 5] = b"ERA"
        raw[ra:ra + LR_SIZE] = stamp_rec(rblock)
    with Session(battery=bytes(raw)) as s:
        g = s.g
        g.pass_intro()
        s.m.advance(90)
        g.tap("start")
        g.wait_scene(D.SCENE_MENU)
        assert believed(slot(s, 0)) and pb(slot(s, 0), 3) == 3003
        kept = recs(s)
        assert rec_believed(kept) and record(kept, 0) == (2400, "ERA")
        g.tap("y", settle=20)
        g.tap("y", settle=20)
        assert slot(s, 0) == bytes(SV_SIZE), f"the erased slot still holds {slot(s, 0).hex()}"
        assert recs(s) == kept, "the erase touched the course records"
        rows = [r[15:30].strip() for r in s.text_rows()[5:21] if r.strip()]
        assert rows[0].endswith("NEW GAME"), rows
        g.pick_driver(0, name="NEW")              # a new career there has no bests
        assert all(pb(g.sav(), t) == 0 for t in range(CAT.N_FIRST))
        assert recs(s) == kept


def test_a_version_3_battery_reads_as_three_empty_slots():
    """The format before this one: three 64-byte careers at 0, 64 and 128,
    magic 'F' 3, each with a checksum good by that format's rule, and no
    record block. Format 4 reads every slot as NEW GAME (no migration), seeds
    the course records, and the first career saved is written in format 4."""
    assert SAVE_VERSION == 4
    with Session() as s:
        s.g.boot_to_home(name="OLD")
        s.g.buy_car(1)
        cur = bytearray(slot(s, 0))
        size = s.m.get_memory_size(D.SR)
    v3 = bytearray(size)
    for n, name in enumerate((b"OLA", b"OLB", b"OLC")):
        blk = bytearray(cur[:64])                 # a garage and a purse, as format 3 kept them
        blk[48:51] = name
        blk[52:64] = bytes(12)
        blk[0:2] = bytes([ord("F"), 3])
        struct.pack_into("<H", blk, 2, ((ord("F") | 3 << 8) + sum(words(bytes(blk))[2:])) & 0xFFFF)
        v3[n * 64:(n + 1) * 64] = blk
    with Session(battery=bytes(v3)) as s:
        g = s.g
        g.pass_intro()
        s.m.advance(90)
        g.tap("start")
        g.wait_scene(D.SCENE_MENU)
        rows = [r[15:30].strip() for r in s.text_rows()[5:21] if r.strip()]
        assert rows == [">1  NEW GAME", "2  NEW GAME", "3  NEW GAME"], rows
        assert s.battery_bytes() == bytes(v3), "reading a format-3 battery wrote to it"
        g.pick_driver(0, name="NEW")
        assert believed(slot(s, 0)) and bytes(slot(s, 0)[SV_NAME:SV_NAME + 3]) == b"NEW"
        assert slot(s, 0)[SV_CARS] >= len(CAT.CARS), "the old career's car came back"
        assert rec_believed(recs(s))


def test_the_seeds_follow_the_design_data():
    """No emulator: the seed tool reads the fields as they stand. Make one
    rival of SUNSET BAY's NORMAL field far quicker (a re-balance, as phase 2
    will) and NORMAL's seed there moves to that rival's lap and driver — no
    other seed of any level moves (HARD and the MAX levels race HARD's
    field); put it back and the seeds are the tree's again — and the
    generated include the ROM was built with is exactly the tool's output
    for the tree."""
    assert (D.GEN / "fgt_records.inc").read_text() == rec_seeds.inc_text(), \
        "the ROM's seeds are not the design data's"
    before = rec_seeds.seeds()
    ev = next(e for e, x in enumerate(CAT.EVENTS) if x[1] == 0)
    saved = CAT.EVENTS[ev]
    rivals = list(saved[5])
    rivals[4] = (7, 6, 0, 30)                     # an AEGIR LM, tuned all the way, MANIAC
    CAT.EVENTS[ev] = saved[:5] + (rivals,)
    try:
        after = rec_seeds.seeds()
    finally:
        CAT.EVENTS[ev] = saved
    assert after[0][0][0] < before[0][0][0] and after[0][0][1] == CAT.DRIVERS[30][0][:3], \
        (before[0][0], after[0][0])
    assert after[0][1:] == before[0][1:] and after[1:] == before[1:]
    assert rec_seeds.seeds() == before
