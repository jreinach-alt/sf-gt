"""forge_gt (SUPERFORGE GT) — the new tracks, phase 1: RUNWAY 27 (layout 6).

runtime: ~25 min (one emulator; the scripted laps are most of it).

docs/fgt/newtracks_spec.md: layout 6 is a new circuit — RUNWAY 27, an airport
cone course — where SUNSET BAY's revisit was; layouts 7..10 are still the old
revisits (phase 2 swaps them: tests marked `old revisit` then go).

What each test READS (CLAUDE.md "a test name is a contract"):

  A4  layout 6 is its own place
      * the EVENTS page's BG3 text map in VRAM (the name);
      * the sky's CHR, map and palette in VRAM / CGRAM against the converter's
        files for circuit 6 (and layout 7's against circuit 1's, 11's against
        5's: an old revisit and the reversed final keep their circuits');
      * the minimap's tiles in the text layer's CHR against the packed blob;
      * the battery after the first save: layout 6's record at each of the
        eleven levels against the seeds designed from RUNWAY 27's own field.
  A5  cones
      * the map cell's byte in VRAM (the plain tile within two frames of the
        tick a point of the car is on the cone; the cone tile again when the
        cell is 56 tiles from the stream window's centre, and after it has
        streamed out and back);
      * the picture: the same standing view before and after the knock;
      * the effect sprite's OAM entry and the OBJ tiles it names in VRAM;
      * the car's own run against a control with no cone in the way (the
        speed lost, once);
      * every frame of a long careless drive: each cone cell of the window
        in VRAM is the plain tile exactly when it is on the list;
      * tools/fgt/cone_check.py on the converted floor (every link of the
        cones crossed at 48 headings by the kernel's rule), and crossings
        driven on the emulator.
  A6  strict gates
      * a cut at each of five corners against the clean line, timed between
        the same two waypoints (race ticks); OFF COURSE on the screen (the
        banner's sprites in OAM and their tiles in VRAM against the sheet);
        the car's position after the rescue;
      * a lap driven 50 texels wide of the centre line, both sides.
  A10 the battery
      * a battery the int29 ROM wrote (tests/fixtures/fgt/battery_int29.srm)
        powered on under this ROM: work RAM's record tables and the careers'
        blocks as loaded, cartridge RAM's write counters (nothing written
        until a save), and all of cartridge RAM after the next save;
      * the best places EVENTS shows (the BG3 text map) for that battery, one
        v0.14.0 had already migrated (battery_nt8.srm), and a new one;
      * the owner's two batteries (outside the repo; skipped if absent).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
sys.path.insert(0, str(SUPERFORGE / "art" / "fgt" / "tracks"))

import fgt_drive as D  # noqa: E402  (the emulator core loads here: BEFORE numpy —
from fgt_drive import Session, W, V, SR  # noqa: E402   loaded after it, the core's dlopen segfaults)
import numpy as np  # noqa: E402
import fgt_newtracks as N  # noqa: E402
import play  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import cone_check as CC  # noqa: E402
import rec_seeds  # noqa: E402
import track_defs  # noqa: E402
import tracks_convert as TC  # noqa: E402

CC_ROAD, CC_START = TC.SURFACES.index("road"), TC.SURFACES.index("start")

LAYOUT = 6                                     # RUNWAY 27
SCRUB, SCRUB2 = 3, 4                           # fgt_cones.asm FGTN_SCRUB / _SCRUB2: a knock takes speed >> 3 + speed >> 4, 3/16 (asserted below)
EVENT = 6                                      # PRO TROPHY 1
SHOTS = SUPERFORGE / "build" / "fgt" / "newtracks_shots"
FIXTURE = SUPERFORGE / "tests" / "fixtures" / "fgt" / "battery_int29.srm"
OWNER_BATTERIES = Path.home() / "gt_resume" / "newtracks" / "batteries"

INC = D.equates(SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
SV_SIZE, SV_PB, SV_BEST = INC["SV_SIZE"], INC["SV_PB"], INC["SV_BEST"]
SAVE_VERSION = INC["FGT_SAVE_VERSION"]
LR_TAB, LR_SUM, CR_REC, CR_TAB = INC["LR_TAB"], INC["LR_SUM"], INC["CR_REC"], INC["CR_TAB"]
RV_PB, RV_SUM = INC["RV_PB"], INC["RV_SUM"]
NT, NL = CAT.N_LAYOUTS, len(CAT.LEVEL_NAMES)
LR_LEVEL = NT * CR_REC
LR_SIZE = LR_TAB + NL * LR_LEVEL
RV_SIZE = RV_PB + CAT.N_FIRST * 2
N_SLOTS = 3
NEW = CAT.NEW_LAYOUTS                          # the layouts that are new circuits


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()
    SHOTS.mkdir(parents=True, exist_ok=True)
    src = (SUPERFORGE / "engine" / "features" / "fgt_floor" / "fgt_cones.asm").read_text()
    assert f"FGTN_SCRUB = {SCRUB} " in src and f"FGTN_SCRUB2 = {SCRUB2} " in src, "fgt_cones.asm's FGTN_SCRUB / _SCRUB2 are not the tests'"


def sym(name: str) -> dict:
    return next(p for p in play.load_map()["globals"] if p["sym"] == name)


def words(b: bytes) -> tuple:
    return struct.unpack(f"<{len(b) // 2}H", b)


# =============================================================================
# The layouts, as the tools define them
# =============================================================================
def test_layouts_6_to_10_are_five_new_circuits_and_11_is_the_reverse():
    """The definitions: twelve layouts; 0..5 the first circuits; 6..10 five
    new circuits, each its own (RUNWAY 27, ICE MIRROR, MAPLE KNOT, GREYWALL
    DAM, SEVEN ARCHES); 11 GRAND CIRCUIT reversed, the one revisit left. And
    what each layout's record tells the kernel (fgt_track<t>_meta.inc, the
    bytes main.asm's fgt_lparam_tab is built from): RUNWAY 27 strict gates,
    cones and a reach of 76; GREYWALL DAM water; SEVEN ARCHES the cobble
    profile; ICE MIRROR the ice profile and a reach of 56 (its 44-texel
    corridor); every first circuit and layout 11 as they always were."""
    assert len(track_defs.TRACKS) == 12
    assert CAT.LAYOUT_CIRCUIT == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 5]
    assert CAT.CIRCUIT_NAMES[6:] == ["RUNWAY 27", "ICE MIRROR", "MAPLE KNOT", "GREYWALL DAM", "SEVEN ARCHES"]
    assert CAT.TRACK_NAMES[6:11] == CAT.CIRCUIT_NAMES[6:] and CAT.TRACK_NAMES[11] == "GRAND CIRCUIT REVISIT"
    assert len(CAT.CIRCUIT_NAMES) == CAT.N_CIRCUITS == 11 and len(set(CAT.CIRCUIT_NAMES)) == 11
    assert CAT.N_FIRST == 6 and CAT.NEW_LAYOUTS == tuple(sorted(track_defs.WIRED)) == (6, 7, 8, 9, 10)
    assert [CAT.EVENTS[e][1] for e in range(6, 12)] == [6, 10, 8, 9, 7, 11]
    t = track_defs.TRACKS[LAYOUT]
    assert t["strict"] and t["cones"] and t["half"] == 64.0 and not t["revisit"]
    S_, C_, W_ = 1, 2, 4                           # forge_gt.inc LPF_STRICT / _CONES / _WATER
    want = {6: (76, S_ | C_, 0), 7: (56, 0, 2), 8: (40, 0, 0), 9: (40, W_, 0), 10: (40, 0, 1)}
    for lay in range(12):
        g = N.Floor(lay)
        phys = g.eq[f"FGT_TRACK{lay}_PHYS"]
        assert (g.reach, g.lflags, phys) == want.get(lay, (40, 0, 0)), (lay, g.reach, g.lflags, phys)
        assert g.circuit == CAT.LAYOUT_CIRCUIT[lay]
        assert bool(g.cones()) == (lay == 6)
        assert bool((g.surf == 8).any()) == (lay == 9), f"layout {lay}: water on the floor"
        if phys:                                   # a profile's road has no dirt: the dirt row is tarmac's
            assert not (g.surf == 7).any(), f"layout {lay}: dirt on a {CAT.PROFILES[phys]} layout"
    assert CAT.track_profile(7) == CAT.PROFILES.index("ice") and CAT.track_profile(10) == CAT.PROFILES.index("cobble")


def test_the_generated_song_rows_give_every_layout_its_circuits_race_song():
    """(audit-1 F3: this reads the GENERATED rows, not the sound — what plays
    is held where the race's song is read from the driver's RAM,
    tests/test_forge_gt_audio.py's song test.)
    The generated FGT_LAYOUT<t>_SONGC rows main.asm builds fgt_track_song
    from, as race-song NUMBERS (gen_game_data.RACE_SONGS: 0..5 the first six
    circuits' songs, then the songs folded for the new circuits): every
    circuit its own (the music fold: the five new circuits' songs, NEON
    HARBOR's acid race_m), layout 11 GRAND CIRCUIT's."""
    eq = D.equates(D.GEN / "fgt_game.inc")
    rows = [eq[f"FGT_LAYOUT{t}_SONGC"] for t in range(12)]
    assert [CAT.RACE_SONGS[k] for k in rows] == [
        "race_a", "race_e", "race_m", "race_c", "race_f", "race_d",
        "race_g", "race_j", "race_h", "race_i", "race_k", "race_d"], rows
    assert eq["FGT_N_RACE_SONGS"] == len(CAT.RACE_SONGS) == 12


# =============================================================================
# A10. The battery
# =============================================================================
def lmagic(version: int) -> int:
    return ord("L") | version << 8


def wsum(seed: int, block: bytes, start: int) -> int:
    return (seed + sum(words(block[start:]))) & 0xFFFF


def places_kept(block: bytes, laps) -> bytes:
    """The career block as this build must load it from a battery's: the best
    place (SV_BEST, one an EVENT) of each event on a new circuit's layout is 0
    unless the career has a best lap there (`laps`: its six words for layouts
    6..11, as migrated); every other byte from the credits on as it was."""
    out = bytearray(block)
    for e, ev in enumerate(CAT.EVENTS):
        if ev[1] in NEW and not laps[ev[1] - CAT.N_FIRST]:
            out[SV_BEST + e] = 0
    return bytes(out)


def restamped(block: bytes) -> bytes:
    """A career block with the checksum its bytes need (fgsv_sum's rule)."""
    out = bytearray(block)
    struct.pack_into("<H", out, 2, wsum(words(block[:2])[0], bytes(out), 4))
    return bytes(out)


def lrec_tables(block: bytes) -> list:
    out = []
    for lv in range(NL):
        row = []
        for t in range(NT):
            at = LR_TAB + lv * LR_LEVEL + t * CR_REC
            row.append((struct.unpack_from("<H", block, at)[0], block[at + 2:at + 5].decode("latin1")))
        out.append(row)
    return out


def lrec_believed(block: bytes, version: int) -> bool:
    w = words(block)
    return w[0] == lmagic(version) and wsum(lmagic(version), block, LR_TAB) == w[LR_SUM // 2]


def seed_tables() -> list:
    return [[(ticks, who) for ticks, who, _h in row] for row in rec_seeds.seeds()]


class Battery:
    """Cartridge RAM's blocks, by the claims' own places (the symbol map)."""

    def __init__(self, data: bytes):
        self.data = bytes(data)
        self.sav = sym("ES_S_FGT_SAVE_RAM")["start"]
        self.rec = sym("ES_S_FGT_REC_RAM")["start"]
        self.rv = sym("ES_S_FGT_RVPB_RAM")["start"]
        self.lrec = sym("ES_S_FGT_LREC_RAM")["start"]

    def career(self, slot: int) -> bytes:
        return self.data[self.sav + slot * SV_SIZE:self.sav + (slot + 1) * SV_SIZE]

    def career_valid(self, slot: int) -> bool:
        b = self.career(slot)
        magic = ord("F") | SAVE_VERSION << 8
        return words(b[:2])[0] == magic and wsum(magic, b, 4) == words(b[2:4])[0]

    def rvblock(self, slot: int) -> bytes:
        return self.data[self.rv + slot * RV_SIZE:self.rv + (slot + 1) * RV_SIZE]

    def rv_bests(self, slot: int):
        """(magic word's low byte, the six bests) if the block's own magic and
        checksum hold, else None."""
        b = self.rvblock(slot)
        magic = words(b[:2])[0]
        if magic >> 8 != SAVE_VERSION or wsum(magic, b, RV_PB) != words(b[2:4])[0]:
            return None
        return magic & 255, words(b[RV_PB:])

    def lblock(self) -> bytes:
        return self.data[self.lrec:self.lrec + LR_SIZE]


def to_drivers(s: Session):
    g = s.g
    g.pass_intro(at=60)
    s.m.advance(28)
    g.tap("start")
    g.wait_scene(1)
    assert s.u8("US_PAGE") == play.MP_FILE


def rec_block(s: Session) -> bytes:
    p = sym("US_REC")
    return s.m.read_bytes(W, p["start"], p["size"])


def check_migrated(old: Battery, label: str, expect_rv=None, was_new=(), version=None):
    """Power on a battery an earlier build wrote (once for each career it
    holds): the tables as loaded, the career as loaded, nothing written until
    a save, and the battery after one (the last career's). `expect_rv`:
    {slot: six bests} the careers' revisit blocks must show after the
    migration (the new circuits' cleared). `was_new`, `version` (phase 2):
    the layouts that were ALREADY new circuits in the build that wrote the
    battery, and its record block's version (the phase-1 ROM: layout 6,
    $80 | 1) — those layouts' records and bests are that circuit's own and
    are kept. Returns the saved battery."""
    seeds = seed_tables()
    old_l = old.lblock()
    had_l = lrec_believed(old_l, CAT.LREC_V1 if version is None else version)
    fresh = [t for t in NEW if t not in was_new]         # new circuits since the battery was written
    slots = [k for k in range(N_SLOTS) if old.career_valid(k)]
    assert slots, f"{label}: the battery holds no career"
    for k in slots:
        with Session(battery=old.data) as s:
            w0 = s.battery_writes()
            to_drivers(s)
            # ---- the course records, in work RAM as the menu will show them ----
            got = lrec_tables(rec_block(s))
            for lv in range(NL):
                for t in range(NT):
                    if t in fresh:
                        want, why = seeds[lv][t], "this build's seed"
                    elif had_l:
                        want, why = lrec_tables(old_l)[lv][t], "the record the battery held"
                    else:
                        continue
                    assert got[lv][t] == want, \
                        f"{label}: {CAT.LEVEL_NAMES[lv]} layout {t}: {got[lv][t]}, expected {want} ({why})"
            s.assert_no_battery_writes(w0, f"{label}: power-on to DRIVERS")
            # ---- the career loads, byte for byte ----------------------------------
            for _ in range(k):
                s.g.tap("down")
            s.g.tap("a", settle=20)
            assert s.u8("US_PAGE") == play.MP_HOME, f"{label}: slot {k} did not open on HOME"
            p = sym("US_RVPB")
            rv = words(s.m.read_bytes(W, p["start"] + RV_PB, CAT.N_FIRST * 2))
            assert bytes(s.g.sav()) == places_kept(old.career(k), rv), \
                f"{label}: career {k} in work RAM is not the battery's bytes less the replaced circuits' places"
            ob = old.rv_bests(k)
            want = tuple(0 if (6 + i) in fresh else v for i, v in enumerate(ob[1])) if ob else (0,) * 6
            assert rv == want, f"{label}: career {k}'s revisit bests are {rv}, expected {want}"
            if expect_rv is not None:
                assert rv == tuple(expect_rv[k]), (k, rv)
            s.assert_no_battery_writes(w0, f"{label}: loading career {k}")
            if k != slots[-1]:
                continue
            # ---- a save: the battery from here on -----------------------------------
            s.g.home_pick(5)                            # SAVE
            s.m.advance(60)
            new = Battery(s.battery_bytes())
    last = slots[-1]
    for k in range(N_SLOTS):
        want = restamped(places_kept(old.career(k), rv)) if k == last else old.career(k)
        assert new.career(k) == want, f"{label}: the save changed career {k}'s block"
    assert lrec_believed(new.lblock(), CAT.LREC_VERSION), f"{label}: the saved record block is not this build's"
    assert lrec_tables(new.lblock()) == got, f"{label}: the saved records are not the migrated ones"
    lo, _bests = new.rv_bests(last)
    assert lo == CAT.RV_MAGIC_LO, f"{label}: the saved revisit block's magic is ${lo:02X}"
    for k in range(N_SLOTS):
        if k != last:
            assert new.rvblock(k) == old.rvblock(k), f"{label}: career {k}'s revisit block was written without its save"
    return new


def test_an_int29_battery_keeps_its_careers_and_gives_up_the_new_circuits_records():
    """The fixture (a battery the int29 ROM wrote: two careers, a best on
    every revisit layout, players' records on layouts 2, 6, 8, 11 / 6, 9 /
    10 across three levels): powered on here, the five new circuits' records
    (layouts 6..10) are this build's seeds at all eleven levels and every
    other record is as it was; both careers load byte for byte with their
    bests on layouts 6..10 cleared and layout 11's kept; nothing is written
    until a save; the save writes
    the record block under this build's version and the saved career's
    revisit block under its new magic, and no career block changes."""
    spec = json.loads(FIXTURE.with_suffix(".json").read_text())
    old = Battery(FIXTURE.read_bytes())
    assert lrec_believed(old.lblock(), CAT.LREC_V1) and old.career_valid(0) and old.career_valid(2)
    was = lrec_tables(old.lblock())
    for key, (ticks, who) in spec["records"].items():        # (the fixture holds what its record says)
        lv, lay = (int(v) for v in key.split(","))
        assert was[lv][lay] == (ticks, who)
    expect = {int(k): tuple(0 if (6 + i) in NEW else v for i, v in enumerate(c["rv"]))
              for k, c in spec["careers"].items()}
    assert expect[0][:5] == (0,) * 5 and expect[0][5] == spec["careers"]["0"]["rv"][5] != 0
    new = check_migrated(old, "int29 fixture", expect_rv=expect)
    # ---- ...and the migration is ONCE: the saved battery powers on unchanged ----
    with Session(battery=new.data) as s:
        w0 = s.battery_writes()
        to_drivers(s)
        assert rec_block(s) == new.lblock(), "a block of this build's version was changed at power-on"
        s.g.tap("down")
        s.g.tap("down")
        s.g.tap("a", settle=20)                         # (slot 2: the career that was saved)
        assert s.u8("US_PAGE") == play.MP_HOME
        # a best set on RUNWAY 27 after the migration must survive the next load:
        # put one in the block as a lap's end would, save, power on again
        p = sym("US_RVPB")
        s.m.write_bytes(W, p["start"] + RV_PB, struct.pack("<H", 2777))
        s.g.home_pick(5)
        s.m.advance(60)
        again = Battery(s.battery_bytes())
    with Session(battery=again.data) as s:
        to_drivers(s)
        s.g.tap("down")
        s.g.tap("down")
        s.g.tap("a", settle=20)
        p = sym("US_RVPB")
        rv = words(s.m.read_bytes(W, p["start"] + RV_PB, CAT.N_FIRST * 2))
        assert rv[0] == 2777 and rv[1:] == expect[2][1:], f"a best on a new circuit did not survive a power cycle: {rv}"


def test_a_battery_from_before_the_level_tables_takes_no_old_record_for_a_new_circuit():
    """A battery with only the int20..int25 single table (no per-level
    block): the player's record on layout 6 there was SUNSET BAY's revisit's
    and is not moved in — layout 6 is this build's seed at every level —
    while the player's record on another layout still is."""
    base = Battery(FIXTURE.read_bytes())
    seeds = seed_tables()
    data = bytearray(base.data)
    data[base.lrec:base.lrec + LR_SIZE] = bytes((i * 31 + 7) & 255 for i in range(LR_SIZE))   # no 'L' block
    # the old table, stamped by its own rule: a player's record on 4 and on 6
    rmagic = ord("R") | SAVE_VERSION << 8
    tab = bytearray()
    for t in range(NT):
        ticks, who = (1404, "NTK") if t == 4 else (1406, "NTK") if t == 6 else (0, "\0\0\0")
        tab += struct.pack("<H", ticks) + who.encode("latin1") + b"\0"
    blk = struct.pack("<HH", rmagic, (rmagic + sum(words(bytes(tab)))) & 0xFFFF) + bytes(tab)
    data[base.rec:base.rec + len(blk)] = blk
    with Session(battery=bytes(data)) as s:
        to_drivers(s)
        got = lrec_tables(rec_block(s))
    for lv in range(NL):
        assert got[lv][6] == seeds[lv][6], f"{CAT.LEVEL_NAMES[lv]}: layout 6 took a record from the old table"
    assert got[0][4] == (1404, "NTK"), f"the player's old record on layout 4 was not moved in: {got[0][4]}"
    assert all(got[lv][4] == seeds[lv][4] for lv in range(1, NL)), "it went to more than its career's level"


def test_a_phase_1_battery_keeps_runway_27s_records_and_gives_up_the_other_fours():
    """(phase 2) tests/fixtures/fgt/battery_nt1.srm was written by the
    phase-1 ROM (7a416fcf: layout 6 RUNWAY 27, layouts 7..10 still the old
    revisits; record block $80 | 1, revisit-bests magic $80 | 1), with the
    int29 fixture's contents. Powered on here: layout 6's records and both
    careers' bests there are RUNWAY 27's own and are KEPT (a play-tester's
    lap on the new circuit is not thrown away); layouts 7..10's records are
    this build's seeds at every level and the careers' bests there cleared;
    every other record and layout 11's bests as they were; the careers byte
    for byte; nothing written until a save."""
    f = FIXTURE.with_name("battery_nt1.srm")
    spec = json.loads(f.with_suffix(".json").read_text())
    old = Battery(f.read_bytes())
    v1 = 0x80 | 1
    assert lrec_believed(old.lblock(), v1) and not lrec_believed(old.lblock(), CAT.LREC_VERSION)
    assert old.rv_bests(0)[0] == v1, "the fixture's revisit block is not the phase-1 ROM's"
    was = lrec_tables(old.lblock())
    assert was[0][6] == tuple(spec["records"]["0,6"]) and was[1][6] == tuple(spec["records"]["1,6"])
    expect = {int(k): tuple(v if i in (0, 5) else 0 for i, v in enumerate(c["rv"]))
              for k, c in spec["careers"].items()}
    assert expect[0][0] == 2106 and expect[0][5] == 2111 and expect[0][1:5] == (0,) * 4
    new = check_migrated(old, "phase-1 fixture", expect_rv=expect, was_new=(6,), version=v1)
    got = lrec_tables(new.lblock())
    assert got[0][6] == (1506, "NTK") and got[1][6] == (1606, "QQQ"), "RUNWAY 27's records were not kept"
    assert got[0][8] != (1508, "NTK") and got[3][10] != (1710, "NTK"), "an old revisit's record survived"
    assert got[0][2] == (1502, "NTK") and got[0][11] == (1511, "NTK")


OLD_PLACES = (1, 2, 3, 1, 2, 3, 6, 1, 1, 2, 3, 4)   # a best place on every event, none 0


def with_places(data: bytes, slot: int, places) -> bytes:
    """A battery with a career's twelve best places set, and a car in its
    garage (HOME opens EVENTS only with one), its checksum good."""
    out, at = bytearray(data), Battery(data).sav + slot * SV_SIZE
    out[at + INC["SV_CAR"]] = 0
    out[at + INC["SV_CARS"]:at + INC["SV_CARS"] + 6] = bytes((0, 255, 0, 0, 0, 0))
    out[at + SV_BEST:at + SV_BEST + 12] = bytes(places)
    out[at:at + SV_SIZE] = restamped(bytes(out[at:at + SV_SIZE]))
    return bytes(out)


def shown_places(s: Session, shot: str | None = None) -> tuple:
    """From HOME: EVENTS, the cursor walked down all twelve events; the
    figure beside BEST in each one's detail strip, read from the BG3 text map
    in VRAM (0: nothing there). `shot`: a picture on PRO TROPHY 2."""
    s.g.home_pick(0)
    assert s.u8("US_PAGE") == 4                         # menu.asm MP_EVENTS
    out = []
    for e in range(len(CAT.EVENTS)):
        rows = [r for r in s.text_rows() if "BEST" in r]
        assert len(rows) == 1, rows
        fig = rows[0].split("BEST", 1)[1].split()
        out.append(int(fig[0]) if fig and fig[0].isdigit() else 0)
        if shot and e == 7:
            s.screenshot(SHOTS / shot)
        s.g.tap("down")
    s.g.tap("b", settle=70)
    assert s.u8("US_PAGE") == play.MP_HOME
    return tuple(out)


def save_from_home(s: Session) -> Battery:
    s.g.home_pick(5)
    s.m.advance(60)
    return Battery(s.battery_bytes())


def test_a_v013_careers_best_places_on_the_replaced_circuits_are_gone():
    """The int29 (v0.13.0) fixture with a best place on all twelve events of
    career 0: EVENTS shows none for PRO TROPHY 1..WORLD GP 2 (events 6..10,
    the new circuits) and every other as it was; the rest of the career, the
    records and the other career's bytes as check_migrated holds them; the
    saved career's checksum is good; and a power cycle shows the same."""
    old = Battery(with_places(FIXTURE.read_bytes(), 0, OLD_PLACES))
    assert old.career_valid(0) and [e for e, ev in enumerate(CAT.EVENTS) if ev[1] in NEW] == [6, 7, 8, 9, 10]
    want = OLD_PLACES[:6] + (0,) * 5 + OLD_PLACES[11:]
    with Session(battery=old.data) as s:
        s.g.boot_to_home(slot=0)
        assert shown_places(s, "best_places_v013.png") == want
        new = save_from_home(s)
    assert new.career_valid(0), "the saved career's checksum does not hold"
    c, o = new.career(0), old.career(0)
    assert tuple(c[SV_BEST:SV_BEST + 12]) == want
    assert c[4:SV_BEST] == o[4:SV_BEST] and c[SV_BEST + 12:] == o[SV_BEST + 12:], "the save changed more than the places"
    assert new.career(2) == old.career(2) and new.rvblock(2) == old.rvblock(2)
    with Session(battery=new.data) as s:
        s.g.boot_to_home(slot=0)
        assert shown_places(s) == want
    check_migrated(old, "int29 fixture with places")


def test_a_career_v0140_already_migrated_loses_only_the_places_it_cannot_have_earned():
    """tests/fixtures/fgt/battery_nt8.srm, written by the released v0.14.0
    from that v0.13 career (make_battery_nt8.py): RUNWAY 27 raced to the flag
    there (a real place and lap on event 6), a lap on MAPLE KNOT (event 8:
    the place beside it may be real), none on the other three. Here events 7,
    9 and 10, places with no lap, show none; events 6 and 8 and the seven
    others keep theirs, and every best lap and record is as it was."""
    f = FIXTURE.with_name("battery_nt8.srm")
    spec = json.loads(f.with_suffix(".json").read_text())
    old = Battery(f.read_bytes())
    lo, laps = old.rv_bests(0)
    assert old.career_valid(0) and lo == CAT.RV_MAGIC_LO and list(laps) == spec["laps"]
    was = tuple(old.career(0)[SV_BEST:SV_BEST + 12])
    assert list(was) == spec["best"] and was[6] == spec["raced"]["place"] != OLD_PLACES[6] and all(was)
    want = tuple(0 if e in (7, 9, 10) else p for e, p in enumerate(was))
    with Session(battery=old.data) as s:
        s.g.boot_to_home(slot=0)
        assert shown_places(s, "best_places_v0140.png") == want
        new = save_from_home(s)
    assert new.career_valid(0)
    c, o = new.career(0), old.career(0)
    assert tuple(c[SV_BEST:SV_BEST + 12]) == want
    assert c[4:SV_BEST] == o[4:SV_BEST] and c[SV_BEST + 12:] == o[SV_BEST + 12:]
    assert new.rvblock(0) == old.rvblock(0), "a best lap changed"
    assert new.lblock() == old.lblock(), "a record changed"
    assert new.career(2) == old.career(2) and new.rvblock(2) == old.rvblock(2)


def test_a_fresh_career_and_a_played_one_round_trip_unchanged():
    """A new career on a virgin battery shows no place anywhere and its
    battery is the same after a power cycle and a save. The same career with
    a place and a lap on every event (as races leave them) shows all twelve,
    and all of cartridge RAM is the same after another cycle and save."""
    with Session() as s:
        s.g.boot_to_home(name="NTK")
        s.g.poke_career(model=0)                        # (RACE wants a car)
        assert shown_places(s) == (0,) * 12
        fresh = save_from_home(s)
    with Session(battery=fresh.data) as s:
        s.g.boot_to_home(slot=0)
        assert save_from_home(s).data == fresh.data, "a fresh career did not round-trip"
        sav, rv = sym("US_SAV")["start"], sym("US_RVPB")["start"]
        s.m.write_bytes(W, sav + SV_BEST, bytes(OLD_PLACES))
        s.m.write_bytes(W, sav + SV_PB, struct.pack("<6H", *range(3001, 3007)))
        s.m.write_bytes(W, rv + RV_PB, struct.pack("<6H", *range(2101, 2107)))
        s.g.tap("b", settle=90)                         # HOME -> DRIVERS: saved
        played = Battery(s.battery_bytes())
    assert tuple(played.career(0)[SV_BEST:SV_BEST + 12]) == OLD_PLACES
    with Session(battery=played.data) as s:
        s.g.boot_to_home(slot=0)
        assert shown_places(s) == OLD_PLACES
        assert save_from_home(s).data == played.data, "a played v0.14 career did not round-trip"


@pytest.mark.parametrize("name", ["superforge_gt_int26_1dd7094b.srm", "superforge_gt_libswap3_4b48ef53.srm"])
def test_the_owners_batteries_load_and_migrate(name):
    """The owner's own saves (outside the repo, read only): the same checks."""
    f = OWNER_BATTERIES / name
    if not f.exists():
        pytest.skip(f"{f} is not on this machine (the owner's battery; not in the repo)")
    check_migrated(Battery(f.read_bytes()), name)


def test_a_virgin_battery_saves_every_new_circuits_seed_at_every_level():
    """A4: each new circuit (layouts 6..10) has its own record row at all
    eleven levels — in the battery, after a new career's first save: each
    the lap of the quickest rival of that level's field of the circuit's
    event on its own baked lines less the model's three ticks (rec_seeds),
    a plausible lap of that layout, and none a revisit's seed of old."""
    with Session() as s:
        s.g.boot_to_home(name="NTK")
        s.g.home_pick(5)
        s.m.advance(60)
        bat = Battery(s.battery_bytes())
    assert lrec_believed(bat.lblock(), CAT.LREC_VERSION)
    tabs, seeds = lrec_tables(bat.lblock()), seed_tables()
    assert tabs == seeds
    hows = rec_seeds.seeds()
    old = {t: [v for v, _w in rec_seeds.PAST_SEEDS[t]] for t in rec_seeds.PAST_SEEDS}
    assert NEW == (6, 7, 8, 9, 10)
    for lay in NEW:
        name = CAT.CIRCUIT_NAMES[lay]
        event = next(e for e, ev in enumerate(CAT.EVENTS) if ev[1] == lay)
        for lv in range(NL):
            ticks, who, how = hows[lv][lay]
            assert f"{name}: {CAT.EVENTS[event][0]}" in how, how
            assert 20 * 60 < ticks < 80 * 60, f"{CAT.LEVEL_NAMES[lv]}: a lap of {ticks} ticks on {name}"
        assert tabs[0][lay][0] not in old.get(lay, []), f"{name}'s NORMAL seed is an old revisit's"
        # quicker at each level up (the rivals are): the ladder is a ladder
        laps = [tabs[lv][lay][0] for lv in range(NL)]
        assert laps[-1] < laps[0], f"{name}: MAX 9X's seed is not quicker than NORMAL's: {laps}"


# =============================================================================
# A4. Layout 6 is its own place: name, sky, minimap
# =============================================================================
def race_sym(name: str) -> dict:
    return next(p for p in play.load_map()["scenes"]["race"]["placements"] if p["sym"] == name)


def test_the_events_page_names_every_circuit():
    """Each event's detail strip on EVENTS — the BG3 text map in VRAM — reads
    its layout's circuit: the five new circuits by their own names (PRO
    TROPHY 1 RUNWAY 27, PRO TROPHY 2 SEVEN ARCHES, PRO TROPHY 3 MAPLE KNOT,
    WORLD GP 1 GREYWALL DAM, WORLD GP 2 ICE MIRROR) and none by the circuit
    whose revisit its layout was; the GRAND FINAL still GRAND CIRCUIT."""
    with Session() as s:
        s.g.boot_to_home()
        s.g.poke_career(model=4, prog=11)
        s.g.home_pick(0)
        seen = []
        for e in range(len(CAT.EVENTS)):
            seen.append("\n".join(s.text_rows()[20:27]))
            s.g.tap("down")
    for e, text in enumerate(seen):
        name = CAT.CIRCUIT_NAMES[CAT.circuit(CAT.EVENTS[e][1])]
        assert name in text, f"event {e} ({CAT.EVENTS[e][0]}): {name!r} is not on its detail strip:\n{text}"
    want = {6: "RUNWAY 27", 7: "SEVEN ARCHES", 8: "MAPLE KNOT", 9: "GREYWALL DAM", 10: "ICE MIRROR"}
    was = {6: "SUNSET BAY", 7: "SAKURA RING", 8: "NEON HARBOR", 9: "RED MESA", 10: "PINE RIDGE"}
    for e in want:
        assert want[e] in seen[e] and was[e] not in seen[e], f"event {e}:\n{seen[e]}"
    assert "SUNSET BAY" in seen[0] and "GRAND CIRCUIT" in seen[11]


def sky_files(theme: int) -> tuple:
    a = D.ASSETS
    chr_ = (a / f"fgt_sky{theme}_chr.bin").read_bytes()
    mp = (a / f"fgt_sky{theme}_map.bin").read_bytes()
    rows = [mp[r * 128:(r + 1) * 128] for r in range(12)]
    left, right = b"".join(r[:64] for r in rows), b"".join(r[64:] for r in rows)
    pal = struct.unpack("<32H", (a / f"fgt_sky{theme}_pal.bin").read_bytes())
    return chr_, left, right, pal


@pytest.mark.parametrize("event, theme", [(6, 6), (7, 10), (8, 8), (9, 9), (10, 7), (11, 5)],
                         ids=["runway-27", "seven-arches", "maple-knot", "greywall-dam", "ice-mirror",
                              "the-final-grand-circuits"])
def test_a_layout_shows_its_circuits_sky(event, theme):
    """The sky band as uploaded, against the converter's files for the
    layout's CIRCUIT: BG2's CHR and both halves of its map in VRAM, its two
    palettes in CGRAM. Each new circuit shows its own sky (themes 6..10, the
    last three from the third sky window) and layout 11 GRAND CIRCUIT's;
    and no new circuit's sky is another's."""
    layout = CAT.EVENTS[event][1]
    assert CAT.circuit(layout) == theme
    with N.Race(event=event, park=False) as r:
        s = r.s
        chr_, left, right, pal = sky_files(theme)
        got_chr = s.vram(race_sym("ES_V_FGT_SKY_CHR")["start"], len(chr_))
        base = race_sym("ES_V_FGT_SKY_MAP")["start"]
        got_l, got_r = s.vram(base, len(left)), s.vram(base + 1024, len(right))
        got_pal = s.cgram(race_sym("ES_C_FGT_SKY_PAL")["start"], 32)
    assert got_chr == chr_, f"layout {layout}: the sky CHR in VRAM is not circuit {theme}'s"
    assert got_l == left and got_r == right, f"layout {layout}: the sky map in VRAM is not circuit {theme}'s"
    assert got_pal == pal, f"layout {layout}: the sky palettes in CGRAM are not circuit {theme}'s"
    for other in range(CAT.N_CIRCUITS):
        if other != theme:
            assert got_pal != sky_files(other)[3] or got_chr != sky_files(other)[0][:len(got_chr)], \
                f"layout {layout}'s sky is circuit {other}'s"


@pytest.mark.parametrize("event", [6, 7, 8, 9, 10], ids=["runway-27", "seven-arches", "maple-knot",
                                                         "greywall-dam", "ice-mirror"])
def test_a_new_circuits_minimap_is_its_own_line_and_the_dots_ride_it(event):
    """The HUD's minimap tiles in the text layer's CHR (VRAM) are the
    layout's of the packed blob, and the picture they make is its centre
    line at the layout's own scale (phase 2: (texel - origin) x multiplier
    >> 8 — tracks_convert mini_params; MAPLE KNOT x 6, ICE MIRROR x 5, the
    others x 4): every waypoint lands on a lit pixel or beside one, most on
    one, and the line fills the map (36 px or more on its longer side — at
    the world's scale MAPLE KNOT's was 20). And the DOT: the player's car
    put at six waypoints round the lap, its minimap sprite (OAM entry 18)
    is drawn over the pixel that waypoint has by the same rule — read from
    OAM against the HUD's map origin."""
    layout = CAT.EVENTS[event][1]
    eq = D.equates(D.GEN / "fgt_tracks.inc")
    slot, ntiles, cells = eq["FGT_MINI_SLOT"], eq["FGT_MINI_TILES"], eq["FGT_MINI_CELLS"]
    meta = D.equates(D.ASSETS / f"fgt_track{layout}_meta.inc")
    mul, ox, oy = (meta[f"FGT_TRACK{layout}_{k}"] for k in ("MMUL", "MOX", "MOY"))
    assert mul > 3, f"layout {layout} is still drawn at the world's scale"

    def px(v, o):
        return min(cells * 8 - 1, (((v - o) & 4095) * mul) >> 8)
    blob = (D.ASSETS / "fgt_minis.bin").read_bytes()
    mine = blob[layout * slot:(layout + 1) * slot]
    dots = []
    with N.Race(event=event) as r:
        got = r.s.vram(race_sym("ES_V_FGT_TXT_CHR")["start"] + 96 * 8, ntiles * 16)
        path = r.floor.path
        r.green()
        base = None
        for i in range(0, len(path), max(1, len(path) // 6)):
            x, y, h = r.floor.waypoint(i)
            r.put(x, y, h)
            r.step(3)
            o = r.s.oam()[18]
            dots.append((i, o["x"], o["y"], px(x, ox), px(y, oy)))
    assert got == mine[:ntiles * 16], f"the minimap tiles in VRAM are not layout {layout}'s"
    assert all(mine != blob[t * slot:(t + 1) * slot] for t in range(12) if t != layout)
    cmap = mine[ntiles * 16:ntiles * 16 + cells * cells]
    img = np.zeros((cells * 8, cells * 8), dtype=bool)
    for i, c in enumerate(cmap):
        if c:
            t = got[(c - 1) * 16:c * 16]
            for row in range(8):
                bits = t[row * 2] | t[row * 2 + 1]
                for b in range(8):
                    img[(i // cells) * 8 + row, (i % cells) * 8 + b] = bool(bits & (0x80 >> b))
    lit = img.copy()                               # (the line is drawn from a 64-px picture
    for dy in (-1, 0, 1):                          #  shrunk to 48: within a pixel of the dot)
        for dx in (-1, 0, 1):
            lit |= np.roll(np.roll(img, dy, axis=0), dx, axis=1)
    off = [(x, y) for x, y, *_ in path if not lit[px(y, oy), px(x, ox)]]
    assert not off, f"{len(off)} of {len(path)} waypoints are not on the minimap's line, first {off[:4]}"
    on = sum(1 for x, y, *_ in path if img[px(y, oy), px(x, ox)])
    assert on > len(path) // 2 and 40 < int(img.sum()) < 500, (on, int(img.sum()))
    ys, xs = np.nonzero(img)
    assert max(xs.max() - xs.min(), ys.max() - ys.min()) >= 36, "the line does not fill the map"
    # ---- the dots: every one the same offset from its waypoint's pixel -------------
    offs = {(dx - wx, dy - wy) for _i, dx, dy, wx, wy in dots}
    assert len(offs) == 1, f"the player's dot is not on the line's pixel at every waypoint: {dots}"


# =============================================================================
# A5. Cones
# =============================================================================
# a cone of the pair beside the runway (the start straight, driven west): the
# car comes at it along the cones' own row
def runway_cone(f: N.Floor) -> tuple:
    """(col, row) of a cone beside the start straight with open slab for 90
    texels either side of it along its row (the car comes from the east),
    and no other cone within the car's side points of that row."""
    for col, row in sorted(f.cones(), reverse=True):
        y = row * 8 + 4
        if not (3200 < y < 3400 and 2300 < col * 8 < 2640):
            continue
        ok = True
        for x in range(col * 8 - 90, col * 8 + 98):
            if (x >> 3) == col:
                continue
            if f.code(x, y) not in (0, N.S_CNEAR) or N.S_CONE in (f.code(x, y - 5), f.code(x, y + 5)):
                ok = False
                break
        if ok:
            return col, row
    raise AssertionError("no lone cone beside the runway")


HEAD_W = 192                                    # west, in 256ths of a turn


def fx_frames() -> tuple:
    """(the OAM index of the effects' first sprite, the four OBJ tile numbers
    of the tumbling cone's pictures, the sheet's bytes for each)."""
    teq = D.equates(D.GEN / "fgt_tracks.inc")
    feq = D.equates(D.ASSETS / "fgt_fx.inc")
    sheet = (D.ASSETS / "fgt_fx.bin").read_bytes()
    tiles = [teq["FGT_ROBJ_FX"] + feq[f"FGT_FX_CONE_{k}"] for k in range(4)]
    art = []
    for k in range(4):
        t = feq[f"FGT_FX_CONE_{k}"]
        art.append(b"".join(sheet[(t + d) * 32:(t + d + 1) * 32] for d in (0, 1, 16, 17)))
    return race_sym("ES_O_FGT_FX_OAM")["start"], tiles, art


def knock_frame(r: N.Race, col: int, row: int, max_frames: int = 200, **pad):
    """Drive with `pad` held until the kernel's rule (restated: cone_check.
    knocks) says a point of the car is on the cone (col, row). Returns the
    frames run (the last one is the tick of the knock) and the car's speed
    after each."""
    spd = []
    for f in range(max_frames):
        r.step(1, **pad)
        c = r.car()
        spd.append(c["SPD"])
        six = int(round(c["H"] / 4096.0)) % 16
        x, y = c["X"], c["Y"]
        dx, dy = CC.SIDE[six]
        gate = r.floor.code(x, y) >= N.S_CONE
        on = [((int(px) % 4096) >> 3, (int(py) % 4096) >> 3) for px, py in ((x, y), (x + dx, y + dy), (x - dx, y - dy))]
        if gate and (col, row) in on:
            return f + 1, spd
    raise AssertionError(f"the car never touched the cone at {(col, row)}")


def test_a_knocked_cone_is_plain_slab_in_the_map_and_gone_from_the_picture():
    """The player's car drives through a cone. READS: the cone's map cell in
    VRAM (the cone tile until the tick a point of the car is on it — the
    kernel's rule, restated — the layout's plain tile within two frames of
    it and from then on); the picture, from the same standing place before
    and after (the only pixels that change are a small patch ahead of the
    car, and none of the cone's own colours is left in it); the effect
    sprite (one of the effects' four OAM entries shown from the knock, its
    tile stepping through the four tumbling-cone cells, four frames each;
    those cells' tiles in VRAM against the effects sheet); the car's speed
    against a control run one lane over with no cone in the way (equal until
    the knock; on its tick less three sixteenths; and never lowered again while
    the car is still over the cone's cell)."""
    oam0, fx_tiles, fx_art = fx_frames()
    with N.Race(event=EVENT) as r:
        f = r.floor
        col, row = runway_cone(f)
        cone_tile = int(f.map[row, col])
        assert f.flags[cone_tile] == N.S_CONE and cone_tile != f.plain
        vx, vy = col * 8 + 4 + 56, row * 8 + 4
        r.green()
        r.put(vx, vy, HEAD_W)
        r.settle()
        before = r.s.screenshot(SHOTS / "cone_before.png")
        assert r.cell(col, row) == cone_tile, "the cone is not in the picture's map"
        assert not r.knocked()
        r.sync()
        n, spd = knock_frame(r, col, row, b=True)
        seen = [r.cell(col, row)]
        sprites = []
        for k in range(24):
            shown = [o for o in r.s.oam()[oam0:oam0 + 4] if o["y"] < 224 and o["tile"] in fx_tiles]
            sprites.append(tuple(o["tile"] for o in shown))
            if k == 3:
                r.s.screenshot(SHOTS / "cone_tumbling.png")
                obj = race_sym("ES_V_FGT_OBJ_CHR")["start"]
                for t, art in zip(fx_tiles, fx_art):
                    got = b"".join(r.s.vram(obj + (t + d) * 16, 32) for d in (0, 1, 16, 17))
                    assert got == art, f"OBJ tile {t}: the tumbling cone's cell in VRAM is not the sheet's"
            r.step(1, b=True)
            seen.append(r.cell(col, row))
            spd.append(r.car()["SPD"])
        assert (col, row) in r.knocked()
        # ---- the map cell: plain within two frames, and it stays ----------------
        assert seen[2] == f.plain, f"two frames after the knock the cell is tile {seen[2]}, not the plain {f.plain}"
        assert all(v == f.plain for v in seen[2:]), seen
        # ---- the sprite: the four pictures, in order, then gone -----------------
        flat = [t[0] for t in sprites if t]
        assert all(len(t) <= 1 for t in sprites), f"more than one cone in the air: {sprites}"
        runs = [flat[0]] + [b for a, b in zip(flat, flat[1:]) if a != b]
        assert runs == fx_tiles, f"the tumbling cone's pictures were {runs}, not {fx_tiles}"
        assert 12 <= len(flat) <= 16 and not sprites[-1], sprites
        # ---- the picture, from where it was first looked at -----------------------
        r.put(vx, vy, HEAD_W)
        r.settle()
        assert r.cell(col, row) == f.plain
        after = r.s.screenshot(SHOTS / "cone_after.png")
    a, b = np.asarray(before).astype(int), np.asarray(after).astype(int)
    diff = (a != b).any(axis=2)
    diff[:64] = False                              # (the HUD's clock runs; the sky band)
    ys, xs = np.nonzero(diff)
    assert len(ys) >= 6, "knocking the cone changed nothing in the picture"
    assert ys.max() - ys.min() < 40 and xs.max() - xs.min() < 48, \
        f"the picture changed over {xs.min()}..{xs.max()} x {ys.min()}..{ys.max()}: more than a cone"
    assert 96 < xs.mean() < 160 and ys.max() < 200, "the change is not on the floor ahead of the car"
    cone_px = {tuple(v) for v in a[diff]}
    orange = [c for c in cone_px if c[0] > c[2] + 40]
    assert orange, f"the cone's patch had no cone colour before the knock: {sorted(cone_px)[:6]}"
    box = b[ys.min():ys.max() + 1, xs.min():xs.max() + 1].reshape(-1, 3)
    left = [tuple(v) for v in box if tuple(v) in set(orange)]
    assert not left, f"{len(left)} pixels of the cone's colours are still in its patch"
    # ---- the speed: three sixteenths (fgt_cones.asm FGTN_SCRUB / _SCRUB2), once --------------------
    with N.Race(event=EVENT) as r:
        r.green()
        r.put(vx, vy + 24, HEAD_W)                 # a lane over: open slab all the way
        r.settle()
        r.sync()                                   # (the same frame of PAL's five as the knock run)
        ctrl, ticks = [], []
        for _ in range(len(spd)):
            t = r.g.race("US_TICKS")
            r.step(1, b=True)
            ctrl.append(r.car()["SPD"])
            ticks.append((r.g.race("US_TICKS") - t) & 0xFFFF)
        assert not r.knocked()
    assert spd[:n - 1] == ctrl[:n - 1], "the two runs differ before the cone"
    exact = ctrl[n - 1] - (ctrl[n - 1] >> SCRUB) - (ctrl[n - 1] >> SCRUB2)
    if ticks[n - 1] == 1:
        assert spd[n - 1] == exact, f"at the knock the speed is {spd[n - 1]}; 3/16 off {ctrl[n - 1]} is {exact}"
    else:
        # (PAL: the knock's frame ran two ticks. Knocked on the second, the
        # speed is the control's less three sixteenths; on the first, the
        # quarter came off before the second tick's pull — a unit or two
        # more, and never under 3/16 off the frame before's)
        assert ticks[n - 1] == 2 and n >= 2
        assert ctrl[n - 2] - (ctrl[n - 2] >> SCRUB) - (ctrl[n - 2] >> SCRUB2) <= spd[n - 1] <= exact + 4, \
            f"at the knock (a two-tick frame) the speed is {spd[n - 1]}; the control's {ctrl[n - 2]}, {ctrl[n - 1]}"
    assert all(y >= x for x, y in zip(spd[n - 1:], spd[n:])), "the speed was lowered again after the knock"


def aim_at(car: dict, x: float, y: float, speed: int = 700) -> dict:
    """The pad that steers the car's nose at the texel (x, y), throttle on
    under `speed` (8.8 texels a tick)."""
    dx = ((x - car["X"] + 2048) % 4096) - 2048
    dy = ((y - car["Y"] + 2048) % 4096) - 2048
    want = math.degrees(math.atan2(dx, -dy)) % 360.0
    err = ((want - car["H"] / 65536.0 * 360.0 + 180.0) % 360.0) - 180.0
    pad = {"right": True} if err > 1.5 else {"left": True} if err < -1.5 else {}
    if car["SPD"] < speed:
        pad["b"] = True
    return pad


AXES = {"west": (-1, 0), "east": (1, 0), "north": (0, -1), "south": (0, 1)}


def axis_legs(f: N.Floor, span: int = 13, least: float = 520.0) -> dict:
    """For each axis direction, the waypoint from which the lap runs furthest
    that way over the next `span` waypoints (64 tiles and more: a cone
    knocked there leaves the stream window while the car drives on)."""
    n = len(f.path)
    out = {}
    for name, (ax, ay) in AXES.items():
        best = max(range(n), key=lambda i: (((f.path[(i + span) % n][0] - f.path[i][0] + 2048) % 4096) - 2048) * ax
                   + (((f.path[(i + span) % n][1] - f.path[i][1] + 2048) % 4096) - 2048) * ay)
        run = (((f.path[(best + span) % n][0] - f.path[best][0] + 2048) % 4096) - 2048) * ax \
            + (((f.path[(best + span) % n][1] - f.path[best][1] + 2048) % 4096) - 2048) * ay
        if run >= least:
            out[name] = best
    return out


def test_a_knocked_cone_left_behind_in_every_direction_leaves_no_phantom_and_stands_again_a_lap_on():
    """Audit-1 F1 and F3, DRIVEN (the car is never placed: pad only, from the
    grid, the fastest car with every part). Round a lap of RUNWAY 27 the car
    is steered into the cone wall at the start of the leg that runs furthest
    west, east, north and south, knocks a cone there, and drives on down the
    leg at racing pace; then a second lap as far as the first of those cones.
    READS, after EVERY frame of both laps: the whole 128 x 128 Mode 7 map in
    VRAM — no rim left out — against the world in ROM with the listed cells
    plain (Race.map_errors); the list; the car's speed.

    Holds: not one map cell is ever anything but the world's tile or a
    listed cone's plain slab — so no cone tile appears 128 tiles on from a
    knocked cone when its column or row is replaced (phase 1's phantom: its
    put-back poke landed after the frame's stream slices), in any of the
    four directions, at 4 texels a tick and more; every listed cell is
    inside the window the picture holds; a knocked cone left 64 tiles behind
    is off the list. And a lap later the first cone STANDS AGAIN — its own
    tile in the map, brought back by the streamer, not on the list — and
    driven into again is knocked again: plain within two frames. A11: "a
    knocked cone is gone and stays gone while you can see where it was"."""
    with N.Race(event=EVENT, model=7, parts=(1 << 24) - 1) as r:
        f = r.floor
        n = len(f.path)
        legs = axis_legs(f)
        assert set(legs) == set(AXES), f"RUNWAY 27 has no long leg {sorted(set(AXES) - set(legs))}: {legs}"
        cones = np.array(f.cones())
        target = {}
        for name, i in legs.items():
            x, y, _h = f.waypoint(i + 2)
            d = np.hypot(cones[:, 0] * 8 + 4 - x, cones[:, 1] * 8 + 4 - y)
            c = cones[int(np.argmin(d))]
            assert d.min() < 100, (name, i, float(d.min()))
            target[i] = (name, int(c[0]), int(c[1]))
        order = sorted(target)
        r.green()
        st = N.driver_state("sweep")
        hit = {}                   # trigger waypoint -> (frame, the cell knocked, the car's place then)
        fastest = {}
        aiming = None
        first_again = None
        back = False
        frames = 0
        for fr in range(60 * 150):
            cars = r.g.cars()
            c = cars[0]
            lap2 = len(hit) == len(order)
            trig = next((i for i in order if i not in hit and (c["WP"] - (i - 1)) % n < 3), None) if not lap2 else None
            if lap2 and first_again is None and (c["WP"] - (order[0] - 1)) % n < 3 and frames - hit[order[0]][0] > 600:
                # the first cone, a lap on: standing again before the car touches it
                _nm, cx, cy = target[order[0]]
                cell0 = hit[order[0]][1]
                assert cell0 not in r.knocked(), "a lap on, the first cone is still on the list"
                assert r.cell(*cell0) == int(f.map[cell0[1], cell0[0]]) != f.plain, "a lap on, the first cone is not standing in the map"
                first_again = "aim"
            if trig is not None:
                aiming = trig
            if c["LOST"] >= 20:
                back = True                             # a third of a second off the course: back to it
            elif c["LOST"] == 0:
                back = False
            if aiming is not None or first_again == "aim":
                _nm, cx, cy = target[aiming if aiming is not None else order[0]]
                pad = aim_at(c, cx * 8 + 4, cy * 8 + 4)
            elif back:
                pad = N.toward(f, c, c["WP"] + 1, speed=500)
            else:
                pad, _b = N.FS.pad_for(r.g, cars, f.path, st)
            before = set(r.knocked())
            r.step(1, **pad)
            frames += 1
            kn = r.knocked()
            new = [k for k in kn if k not in before]
            if new and aiming is not None:
                c2 = r.car()
                hit[aiming] = (frames, new[0], (c2["X"], c2["Y"]))
                aiming = None
            elif new and first_again == "aim":
                first_again = (frames, new[0])
            assert not r.word("US_FISH"), f"frame {frames}: the car was rescued (CAR_LOST {c['LOST']}): this is a driven test"
            bad = r.map_errors()
            assert not bad, (f"frame {frames}: {len(bad)} map cell(s) are neither the world's tile nor a listed "
                             f"cone's plain slab, first {bad[:4]} (col, row, got, want); list {kn}; hits {hit}")
            for cell in kn:
                assert r.in_window(*cell), f"frame {frames}: the listed cell {cell} is outside the window"
            c2 = r.car()
            for i, (f0, cell, (hx, hy)) in hit.items():
                name = target[i][0]
                ax, ay = AXES[name]
                gone = (((c2["X"] - hx + 2048) % 4096) - 2048) * ax + (((c2["Y"] - hy + 2048) % 4096) - 2048) * ay
                if 0 < gone and frames - f0 < 400:
                    fastest[name] = max(fastest.get(name, 0), c2["SPD"])
            if aiming is not None and (c["WP"] - aiming) % n > 8 and (c["WP"] - aiming) % n < n // 2:
                raise AssertionError(f"the car never knocked a cone at the {target[aiming][0]} leg (waypoint {aiming})")
            if isinstance(first_again, tuple) and frames - first_again[0] >= 3:
                break
        assert len(hit) == 4 and isinstance(first_again, tuple), (hit, first_again)
        cell = first_again[1]
        assert r.cell(*cell) == f.plain and cell in r.knocked(), "the cone knocked a second time is not plain in the map"
    assert all(v >= 4 * 256 for v in fastest.values()) and set(fastest) == set(AXES), \
        f"the car did not drive away at 4 texels a tick in every direction: {fastest}"


def test_the_audits_pad_script_leaves_no_phantom_cone():
    """Audit-1 F1's own reproduction (docs/audit/forge_gt-newtracks-p1-audit-1/
    f1_pads_ntsc.json: 249 frames of held buttons from the green, the fastest
    car — on the phase-1 ROM it knocked the marker cone at cell (325, 420)
    and, 128 tiles down the runway, left a cone's tile at (197, 420) over
    plain slab with the list empty). Replayed here on NTSC, then 200 frames
    more on the throttle. READS: the whole map against the world and the
    list after every frame, and cell (197, 420) itself. (The script was
    timed against phase 1's kernel: here it is a fixed pad sequence that
    knocks a cone beside the runway and drives on west — the same race of
    the put-back against the streamer cannot happen, because nothing is put
    back while its cell is near the window's edge.)"""
    script = json.loads((SUPERFORGE / "docs" / "audit" / "forge_gt-newtracks-p1-audit-1" / "f1_pads_ntsc.json").read_text())
    assert len(script) == 249
    if os.environ.get("SF_REGION", "").lower() == "pal":
        pytest.skip("the audit's script is an NTSC one")
    with N.Race(event=EVENT, model=7, parts=(1 << 24) - 1) as r:
        f = r.floor
        r.green()
        knocked = set()
        for k, held in enumerate(script + [["b"]] * 200):
            r.step(1, **{b: True for b in held})
            knocked |= set(r.knocked())
            bad = r.map_errors()
            assert not bad, f"frame {k}: {bad[:4]} (col, row, got, want); list {r.knocked()}"
            if r.in_window(197, 420):
                assert r.cell(197, 420) == int(f.map[420, 197]), f"frame {k}: a cone's tile at (197, 420)"
    assert knocked, "the script knocked no cone here"



def test_the_map_and_the_list_never_disagree_through_a_careless_drive():
    """2,400 frames of a car thrown about the Turnpad's and the Slalom's cone
    walls: throttle down, the stick changed at random, and steered back
    toward the course only when it has been off it half a second (the
    strict gates rarely have to fetch it: at most two rescues are allowed,
    their fades skipped, the check on every lit frame). After every frame EVERY cell of the
    128 x 128 stream window in VRAM (audit-1 F3: no rim left out) is the world's own
    tile from ROM — except the cells on the knocked list, which are the
    plain tile — a poke still waiting excused. So a cone is plain in the
    picture exactly while the kernel holds it knocked, the streamer's slices
    and the pokes never write over one another, and the list (16)
    overflowing gives the oldest cone back.

    Then 600 frames with rescues (SELECT; the car left to stray): every
    listed cell is still inside the window and plain in the map, and
    (phase 2: a rescue on this layout fades and reseeds the floor —
    fgt_water.asm) the whole window is the world's again on every frame the
    picture is lit."""
    import random
    rng = random.Random(27)
    with N.Race(event=EVENT) as r:
        f = r.floor
        world = f.map
        r.green()
        # (audit-1 F3: DRIVEN to the Turnpad from the grid — a car put there
        # leaves the streamer's own stale tiles at the window's edge)
        r.drive(N.driver_state("sweep"), 1500, on_frame=lambda _f, c: 34 <= c["WP"] < 60)
        assert 34 <= r.car()["WP"] < 60 and not r.map_errors()
        knocks, seen, most, stood, pad, back = 0, set(), 0, 0, {}, 0
        was = r.car()
        beat = None
        rescued_wild, checked_wild = 0, 0
        t_start = r.g.race("US_TICKS")             # (on NTSC the beat is then frame for frame the old fr % 24)
        for fr in range(3000):
            wild = fr < 2400
            c = was
            if wild and c["LOST"] >= 30:
                back = True                             # half a second off the course: back to it
            elif c["LOST"] == 0:
                back = False
            # (the stick changes every 24 race TICKS, not frames: the same
            # drive in race time on a PAL console, which runs six ticks in
            # every five frames — phase 3a, audit p2 A2-1)
            now_beat = ((r.g.race("US_TICKS") - t_start) & 0xFFFF) // 24
            if back:
                pad = N.toward(f, c, c["WP"] + 1, speed=400)
            elif now_beat != beat:
                beat = now_beat
                pad = {"b": True}
                k = rng.random()
                if k < 0.4:
                    pad["left"] = True
                elif k < 0.8:
                    pad["right"] = True
                if not wild and rng.random() < 0.25:
                    pad["select"] = True
            r.step(1, **pad)
            now = r.car()
            jump = abs(((now["X"] - was["X"] + 2048) & 4095) - 2048) + \
                abs(((now["Y"] - was["Y"] + 2048) & 4095) - 2048) > 24
            rescued_wild += bool(wild and jump)          # (a strict-gate rescue's fade skips the check below for
                                                         # ~20 frames; the drive is random — counted, bounded below)
            was = now
            tx, ty = r.window()
            kn = r.knocked()
            pend = r.pending()
            most = max(most, len(kn))
            knocks += len([c for c in kn if c not in seen])
            stood += len([c for c in seen if c not in kn])
            seen = set(kn)
            assert len(kn) <= N.CONE_LIST
            if r.word("US_FISH") or r.m.read_bytes(W, r.g.sym("ES_SM_NMI")["start"] + 1, 1)[0] != 15:
                continue                                # (a rescue's fade: the floor is being put back —
                                                        # the black tick is longer than a frame)
            for (c, rw) in kn:
                assert r.in_window(c, rw), f"frame {fr}: the listed cell {(c, rw)} is outside the stream window"
                if N.map_word(c, rw) not in pend:
                    assert r.cell(c, rw) == f.plain, f"frame {fr}: the listed cone {(c, rw)} is not plain in the map"
            bad = r.map_errors()                        # (audit-1 F3: the whole window, no rim left out)
            checked_wild += wild
            assert not bad, \
                f"frame {fr}: {len(bad)} map cell(s) in VRAM are neither the world's tile nor a listed cone's " \
                f"plain slab, first {bad[:4]} (window centre {(tx, ty)}, list {kn})"
            if fr == 2399:
                wild_knocks, wild_most, wild_stood = knocks, most, stood
    assert checked_wild >= 0.95 * 2400 - 40 * rescued_wild and rescued_wild <= 2, (checked_wild, rescued_wild)
    # (coverage: the list of 16 overflowing and giving cones back — phase 3a: 30, the drive's knocks moved
    # with the tick-paced stick and the two-row floor: 39 on NTSC, more on PAL; the next two asserts are the point)
    assert wild_knocks >= 30, f"only {wild_knocks} cones were knocked: the drive did not try the list"
    assert wild_most == N.CONE_LIST, f"the list never filled ({wild_most}): the oldest was never given back"
    assert wild_stood > 0


@pytest.mark.parametrize("event", [0, 6], ids=["sunset-bay", "runway-27"])
def test_the_stream_window_holds_every_cell_of_itself_while_it_catches_up(event):
    """Audit p2 T1 / A2-1 (a streamer defect latent since int29): on a frame
    where the streamer stages only some of its slices (the rescue's ease:
    one row and one column a frame; FGTS_ONE: a PAL two-tick or late frame),
    an entering row was staged over the CAMERA's columns while the window's
    centre on that axis still lagged it, so the window's trailing corner
    took the tile 128 cells away — and kept it if the window then stepped
    back on the lagging axis (the audit drove to it: on screen 162 frames).
    Phase 3a: every slice is staged over the window the map holds
    (fgt_stream.asm: ST_LAST_*, not ST_CAM_*).

    Driven: the fastest car on SUNSET BAY (an old circuit: a rescue there
    holds the map, then eases it in at one slice an axis — the slice-limited
    frames, on either console) and on RUNWAY 27 (the strict layout's
    reseeding rescue), the sweep's driver from the green; then three times a
    rescue that jumps twelve waypoints back (SELECT, the car's last waypoint
    set back first), and 200 frames of driving on after each — the window
    walking diagonally at one slice an axis to the camera and past it.
    READS, after EVERY frame: the whole 128 x 128 Mode 7 map in VRAM, no rim
    left out, against the world in ROM (Race.map_errors: the window the
    picture holds, a listed cone's plain slab and a pending poke excused).
    Holds: not one wrong cell on any frame — a stale tile is never in the
    map, so never on screen."""
    with N.Race(event=event, model=7, parts=(1 << 24) - 1) as r:
        f = r.floor
        n = len(f.path)
        r.green()
        state = N.driver_state("sweep")
        r.drive(state, 400)
        frames = 0
        for k in range(3):
            c = r.car()
            r.set(0, WP=(c["WP"] - 12) % n, LOST=0)
            r.step(1, select=True)
            for fr in range(200):
                if r.word("US_FISH") or r.m.read_bytes(W, r.g.sym("ES_SM_NMI")["start"] + 1, 1)[0] != 15:
                    r.drive(state, 1)
                    continue                    # (a strict layout's fade: the floor is being put back)
                r.drive(state, 1)
                bad = r.map_errors()
                frames += 1
                assert not bad, (f"rescue {k}, frame {fr}: {len(bad)} map cell(s) are not the world's, first {bad[:4]} "
                                 f"(window {r.window()}, camera {(r.m.read_u16(W, r.hot), r.m.read_u16(W, r.hot + 2))})")
        assert frames >= 450, frames


def test_no_line_of_cones_can_be_crossed_without_a_knock():
    """tools/fgt/cone_check.py on the converted floor: every link of the
    cones (two that touch, or stand a cell apart) crossed at 48 headings, 11
    places, 8 phases and five speeds up to 6.5 texels a tick by the kernel's
    rule — none missed. And the test can fail: with the two side points
    taken away (the centre alone) the same crossings are missed in their
    thousands; and no cone hides from the gate — every road cell that
    touches one carries the converter's mark."""
    f = N.Floor(LAYOUT)
    res = CC.check(f.surf, [1.0, 2.5, 4.0, 5.5, 6.5])
    assert res["cones"] == len(f.cones()) > 300 and res["links"] > 300
    assert res["misses"] == 0, f"{res['misses']} of {res['crossings']} crossings knock nothing: {res['miss_list'][:3]}"
    side = CC.SIDE
    try:
        CC.SIDE = [(0, 0)] * 16
        blind = CC.check(f.surf, [6.5])
    finally:
        CC.SIDE = side
    assert blind["misses"] > 1000, "the check cannot tell three points from one"
    cone = f.surf == N.S_CONE
    near = np.zeros_like(cone)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(cone, dy, axis=0), dx, axis=1)
    near &= ~cone
    unmarked = near & np.isin(f.surf, (0, 5, 6))
    assert not unmarked.any(), f"{int(unmarked.sum())} road cells touch a cone and are not marked"
    assert (f.surf[near] == N.S_CNEAR).all(), "a cone stands against something that is not road"


def crossings(f: N.Floor, n: int) -> list:
    """n places to cross a cone wall on the emulator: (link, heading 0..255,
    start x, y) — a link of two cones one cell apart, the path through the
    middle of the gap at one of 16 headings, 40 texels of road-like floor
    either side."""
    out, used = [], set()
    links = [lk for lk in CC.links(f.surf) if max(abs(lk[2] - lk[0]), abs(lk[3] - lk[1])) == 2]
    step = max(1, len(links) // 97)
    for k, lk in enumerate(links[::step]):
        mx, my = (lk[0] + lk[2]) * 4 + 4, (lk[1] + lk[3]) * 4 + 4
        h16 = (k * 5) % 16
        if h16 in used:
            continue
        th = h16 * np.pi / 8
        fx, fy = np.sin(th), -np.cos(th)
        ang = np.arctan2(lk[3] - lk[1], lk[2] - lk[0])
        if abs(((ang - np.arctan2(fy, fx) + np.pi / 2) % np.pi) - np.pi / 2) < np.radians(30):
            continue
        if any(f.code(mx + fx * d, my + fy * d) not in (0, N.S_CONE, N.S_CNEAR) for d in range(-44, 45, 4)):
            continue
        used.add(h16)
        out.append((lk, h16 * 16, mx - fx * 40, my - fy * 40))
        if len(out) == n:
            break
    return out


def test_crossing_a_cone_wall_at_speed_knocks_a_cone_on_the_emulator():
    """Eight crossings of the airport's cone walls on the ROM: the car put 40
    texels short of the gap between two cones a cell apart, on a line through
    the middle of the gap, at 6 texels a tick and coasting, at eight
    different headings of the sixteen. READS: the map in VRAM — within the
    crossing, a cone cell of that wall turns to the plain tile."""
    f = N.Floor(LAYOUT)
    places = crossings(f, 8)
    assert len(places) == 8, f"only {len(places)} crossings found on the floor"
    with N.Race(event=EVENT) as r:
        r.green()
        for lk, head, x, y in places:
            r.put(x, y, head)
            r.settle()
            cones = [(c, rw) for c, rw in f.cones() if abs(c - lk[0]) <= 6 and abs(rw - lk[1]) <= 6]
            assert all(r.cell(c, rw) == int(f.map[rw, c]) for c, rw in cones if (c, rw) not in r.knocked())
            was = set(r.knocked())
            r.set(0, SPD=6 * 256)
            hit = None
            for _ in range(16):
                r.step(1)
                new = [c for c in r.knocked() if c not in was]
                if new:
                    hit = new[0]
                    break
            assert hit in cones, f"crossing {lk} at heading {head} from {(x, y)}: no cone of the wall was knocked ({hit})"
            r.step(2)
            assert r.cell(*hit) == f.plain, f"crossing {lk}: the knocked cone {hit} is not plain in the map"
            r.set(0, SPD=0)


# =============================================================================
# A6. Strict gates
# =============================================================================
# A cut: (the last waypoint on the course, where the cut comes back to it,
# the sector's end). The first five are lines across open slab (and through
# the cone walls); the cargo box's and the apron's infields hold buildings
# and airliners, walls: a cut there is stopped by them before any gate is.
CUTS = {
    "turnpad": (33, 52, 58),            # across the hairpin's infield
    "slalom": (56, 79, 82),             # straight through the four gates
    "tower-corner": (160, 174, 178),    # the corner's chord
    "hangar-row": (176, 196, 200),      # straight through the jog
    "threshold": (206, 228, 232),       # the last corner's chord, over the grass
    "bravo-cargo-box": (78, 101, 106),
    "apron-sweep": (110, 136, 150),
}
OPEN_CUTS = ("turnpad", "slalom", "tower-corner", "hangar-row", "threshold")


@pytest.fixture(scope="module")
def course(built):
    """One race on RUNWAY 27, the rivals parked, the car ours to place."""
    with N.Race(event=EVENT) as r:
        r.green()
        yield r


def banner_shown(r: N.Race) -> bool:
    """OFF COURSE is on the picture: six 16 x 16 sprites of the banner's
    tiles shown in OAM, and those tiles in VRAM are the sheet's OFF COURSE
    cells."""
    teq = D.equates(D.GEN / "fgt_tracks.inc")
    heq = D.equates(D.ASSETS / "fgt_hud_obj.inc")
    first = teq["FGT_ROBJ_BANNER"]
    spr = [o for o in r.s.oam() if o["y"] < 224 and first <= o["tile"] < first + 12 and not o["large"]]
    if len(spr) != 6:
        return False
    sheet = (D.ASSETS / "fgt_hud_obj.bin").read_bytes()
    src = heq["FGT_HUD_BANNER_OFF_COURSE"]
    obj = race_sym("ES_V_FGT_OBJ_CHR")["start"]
    for row in range(2):
        got = r.s.vram(obj + (first + row * 16) * 16, 12 * 32)
        if got != sheet[(src + row * 16) * 32:(src + row * 16 + 12) * 32]:
            return False
    return True


def sector(r: N.Race, a: int, b: int, cut_to: int | None = None, shot: str | None = None) -> dict:
    """From two waypoints before `a` at 700 (2.7 texels a tick) to waypoint
    `b`. Tidy: the sweep's `late` driver all the way. A cut (`cut_to`): that
    driver to `a`, then flat out straight at waypoint `cut_to`, then on along
    the course from wherever the car is. Returns the race ticks taken (None:
    never arrived in 1,800), the cones knocked, whether OFF COURSE was on
    the picture, and where a rescue put the car."""
    f = r.floor
    n = len(f.path)
    x, y, h = f.waypoint(a - 2)
    r.put(x, y, h, speed=700, wp=(a - 3) % n)
    st = N.driver_state("late")
    cutting, done_cut = False, False
    t0 = r.g.race("US_TICKS")
    out = dict(ticks=None, knocked=0, banner=False, rescue=None, max_wp_before=a, lost=0)
    seen = set(r.knocked())
    was = r.car()
    for fr in range(1800):
        c = was
        ahead = (c["WP"] - a) % n
        if cut_to is not None and not done_cut and not cutting and ahead < 100:
            cutting = True
        if cutting:
            cx, cy, _ = f.waypoint(cut_to)
            if np.hypot(((cx - c["X"] + 2048) % 4096) - 2048, ((cy - c["Y"] + 2048) % 4096) - 2048) < 40 \
                    or fr > 900:
                cutting, done_cut = False, True
            pad = N.toward(f, c, cut_to, speed=2000)
        elif done_cut and out["rescue"] is None and c["LOST"] > 0:
            near = f.nearest_wp(c["X"], c["Y"])
            pad = N.toward(f, c, near + 3, speed=int(f.path[(near + 3) % n][3] * 8 * c["AISPD"] / 128.0))
        else:
            pad, _ = N.FS.pad_for(r.g, r.g.cars(), f.path, st)
        r.step(1, **pad)
        now = r.car()
        if abs(((now["X"] - was["X"] + 2048) & 4095) - 2048) + abs(((now["Y"] - was["Y"] + 2048) & 4095) - 2048) > 24:
            out["rescue"] = (now["X"], now["Y"], now["SPD"], now["WP"])
        elif out["rescue"] is None:
            out["max_wp_before"] = max(out["max_wp_before"], a + ((now["WP"] - a) % n if (now["WP"] - a) % n < 100 else 0))
        was = now
        out["lost"] = max(out["lost"], now["LOST"])
        kn = set(r.knocked())
        out["knocked"] += len(kn - seen)
        seen = kn
        if now["LOST"] >= 130 and not out["banner"] and banner_shown(r):
            out["banner"] = True
            if shot:
                r.s.screenshot(SHOTS / shot)
        if (now["WP"] - b) % n < 100:
            out["ticks"] = r.g.race("US_TICKS") - t0
            break
    return out


@pytest.mark.parametrize("name", list(CUTS))
def test_a_cut_is_never_quicker_than_the_tidy_line(course, name):
    """A6. One corner of RUNWAY 27, twice from the same place at the same
    speed to the same waypoint past it: the tidy line (the sweep's driver),
    and a cut — straight at a waypoint beyond the corner, flat out, then on
    along the course. The cut is not quicker (race ticks). Across open slab
    (five of the seven) it never counts: OFF COURSE comes up on the picture
    (the banner's six sprites in OAM, their tiles in VRAM the sheet's OFF
    COURSE cells), the waypoints where the cut comes back to the course are
    not reached, and the car is put back on the centre line at a waypoint
    short of them, at rest — from where it has to drive the corner after
    all. (The cargo box and the apron: the cut meets a
    wall first.)"""
    a, c, b = CUTS[name]
    r = course
    f = r.floor
    tidy = sector(r, a, b)
    cut = sector(r, a, b, cut_to=c, shot=f"off_course_{name}.png")
    print(f"\n{name}: tidy {tidy['ticks']} ticks ({tidy['knocked']} cones); cut {cut['ticks']} ticks "
          f"({cut['knocked']} cones, lost {cut['lost']}, rescue {cut['rescue']})")
    assert tidy["ticks"] is not None and tidy["rescue"] is None and tidy["lost"] < 120, tidy
    assert cut["ticks"] is None or cut["ticks"] > tidy["ticks"], \
        f"{name}: the cut took {cut['ticks']} ticks, the tidy line {tidy['ticks']}"
    if name not in OPEN_CUTS:
        return
    assert cut["max_wp_before"] < c - 3, \
        f"{name}: the cut reached waypoint {cut['max_wp_before']} before any rescue (it aimed at {c})"
    assert cut["banner"], f"{name}: OFF COURSE never showed"
    assert cut["rescue"] is not None, f"{name}: the car was never put back"
    x, y, spd, wp = cut["rescue"]
    back = [k for k in range(a - 8, c - 3) if f.waypoint(k)[:2] == (x, y)]
    assert back and spd == 0, f"{name}: the rescue put the car at {(x, y)} at speed {spd}: not a waypoint at rest"


WIDE = 40                                       # texels off the centre line the wide lap aims


# ---- lines through the cones: every corner, two cars (phase 3a) -------------------------------
CONE_OFFS = (10, 25, 40, 55, 72, 90)   # texels inside the centre line at the apex (the cones stand at 60..84)
CONE_KS = (0.85, 1.0, 1.15, 1.3)       # of the line's advised speed
CONE_SLOWER = (0.7, 0.55)              # tried only where none of those touched no cone (the class car runs
                                       # wide through the Turnpad at the advised speed: a careful human brakes)
CONE_CARS = {"class-car": (None, 0), "fastest-car": (7, (1 << 24) - 1)}
CONE_N = 8                             # RUNWAY 27's corners by cone_corners (asserted)
# (car, corner) -> what was measured where a graze (1 or 2 cones) still beats the best clean line, at
# 3/16 on the 1,251-cone floor, every line independent (phase 3a; the docstring below). Open: the floor.
GRAZE_PAYS = {("class-car", 3): "79..91: 1 cone 146 / 2 cones 145 ticks vs clean 151 (at 1/4: 146 / 150 vs 151)",
              ("class-car", 4): "90..102: 1 cone 153 vs 155 (at 1/4: no longer pays)",
              ("class-car", 5): "110..123: 1 cone 142 vs 149 (a finer search: clean 145; at 1/4: 143 vs 149)",
              ("class-car", 6): "Tower Corner 161..174: 1 cone 148 vs 155 (at 1/4: 150 vs 155)",
              ("fastest-car", 7): "215..228: 1 cone 123 vs 126 (at 1/4: no longer pays)"}


def cone_corners(f: N.Floor) -> list:
    """RUNWAY 27's corners (the lap turning 50 degrees or more in five
    waypoints), two waypoints either side."""
    n = len(f.path)
    turn = lambda a, b: ((f.path[b % n][2] - f.path[a % n][2] + 128) % 256) - 128   # noqa: E731
    out, i = [], 0
    while i < n:
        if abs(turn(i, i + 5)) >= 36:
            j = i + 5
            while abs(turn(j - 2, j + 1)) >= 10 and j - i < 16:
                j += 1
            out.append((i - 2, j + 2))
            i = j + 2
        else:
            i += 1
    return out


@pytest.mark.parametrize("corner", range(CONE_N))
@pytest.mark.parametrize("car", list(CONE_CARS))
def test_no_line_through_the_cones_beats_the_best_line_that_touches_none(car, corner):
    """The owner: cones are "cones you can run over" — and the standing rule:
    no line that leaves the course may beat the best line on it.

    At EVERY corner of RUNWAY 27, with the event's class car and with the
    fastest car there is (every part): pure pursuit of the centre line moved
    inside by 10 to 90 texels round the apex at 0.85 to 1.3 of the advised
    speed, 24 lines a corner (and 12 more at 0.7 and 0.55 where none of
    those touched no cone — a careful driver brakes harder there). EVERY
    LINE MEETS THE CORNER WHOLE: it starts after a rescue (SELECT: on this
    strict layout the fade reseeds the floor and empties the cones' list)
    and the car is put at rest on the waypoint six before the corner, then
    given 0.8 of the advised speed (phase 3a: before this a cone knocked by
    one line stayed down for the next ones at that corner, and "clean"
    lines ran through the holes). READS: race ticks (US_TICKS) between the
    same two waypoints as the game counts them, and the cones each line
    knocked (the kernel's list). The lines are sorted by cones knocked —
    none (the tidy lines), one, two, three and more (to the line through the
    apex's two rows) — and the best of each kind must not beat the best
    that knocks none.

    MEASURED (phase 3a, the 1,251-cone floor, every line independent): no
    line that knocks THREE or more cones pays anywhere, at 3/16. A line that
    GRAZES the apex — one cone, two at one corner — still pays at five
    (car, corner) pairs, by 2 to 7 ticks (GRAZE_PAYS, each case's numbers
    there), and the scrub is not the lever: at 1/4 the same lines are 1 to 2
    ticks slower and three of the five still pay (a knock costs ~1-2 ticks a
    sixteenth at a corner's speed; the graze buys a tighter line through a
    single cone of the first row). Those pairs are strict xfails: when the
    floor is changed so a graze meets two cones (or the cones stand where the
    best clean line runs), they XPASS and fail — remove them then."""
    model, parts = CONE_CARS[car]

    def line(r, f, a, b, off, k, inside):
        n = len(f.path)
        mid, half = (a + b) / 2.0, (b - a) / 2.0
        # every line meets the corner's cones STANDING and the floor whole:
        # a rescue to the waypoint before the start (SELECT; on this strict
        # layout it fades, reseeds the floor round the car and empties the
        # cones' list — fgt_water.asm), the hold sat out, then the car put on
        # the next waypoint at rest and the window settled
        r.set(0, WP=(a - 7) % n, LOST=0)
        r.step(1, select=True)
        for _w in range(600):
            if not (r.word("US_FISH") or r.word("US_RHOLD")):
                break
            r.step(1)
        x, y, h = f.waypoint(a - 6)
        r.put(x, y, h, speed=0, wp=a - 7)
        r.settle()
        assert not r.knocked() and not r.map_errors(), "a line would start with a cone of the corner down"
        r.set(0, SPD=int(f.path[(a - 6) % n][3] * 8 * 0.8), SPF=0)
        r.step(2)
        t0 = t1 = None
        knocked, was = 0, set(r.knocked())
        for _ in range(900):
            c = r.car()
            w = c["WP"] + 2
            bump = max(0.0, 1.0 - abs((w - mid) / half))
            adv = min(f.path[(c["WP"] + j) % n][3] * 8 for j in (1, 2, 3))
            tk = r.g.race("US_TICKS")
            r.step(1, **N.toward(f, c, w, speed=int(adv * k), lat=inside * off * bump))
            now = set(r.knocked())
            knocked += len(now - was)
            was = now
            c = r.car()
            if t0 is None and (c["WP"] - a) % n < n // 2:
                t0 = tk
            if (c["WP"] - b) % n < n // 2:
                t1 = r.g.race("US_TICKS")
                break
            if r.word("US_FISH"):
                break                          # (fetched back: this line never arrived)
        for _w in range(400):
            if not (r.word("US_FISH") or r.word("US_RHOLD")):
                break
            r.step(1)
        return None if t0 is None or t1 is None else (t1 - t0, knocked)

    with N.Race(event=EVENT, model=model, parts=parts) as r:
        f = r.floor
        n = len(f.path)
        r.green()
        corners = cone_corners(f)
        assert len(corners) == CONE_N, corners
        a, b = corners[corner]
        turn = sum(((f.path[(k + 1) % n][2] - f.path[k % n][2] + 128) % 256) - 128 for k in range(a, b))
        inside = 1 if turn > 0 else -1
        best = {}
        for ks in (CONE_KS, CONE_SLOWER):
            if 0 in best:
                break
            for off in CONE_OFFS:
                for k in ks:
                    got = line(r, f, a, b, off, k, inside)
                    if got is not None:
                        kind = min(got[1], 3)
                        if kind not in best or got[0] < best[kind][0]:
                            best[kind] = (got[0], off, k, got[1])
    print(f"{car}, corner {a}..{b}: {{cones: (ticks, inside, speed, cones)}} {best}")
    assert 0 in best, f"{car}, corner {a}..{b}: no line touched no cone: {best}"
    assert 3 not in best or best[3][0] >= best[0][0], \
        f"{car}, corner {a}..{b}: a line through {best[3][3]} cones took {best[3][0]} ticks, the best that touched none {best[0][0]}"
    pays = [f"{best[kind][3]} cone(s) {best[kind][0]} ticks against {best[0][0]}" for kind in (1, 2)
            if kind in best and best[kind][0] < best[0][0]]
    if (car, corner) in GRAZE_PAYS:
        assert pays, f"{car}, corner {a}..{b}: no graze pays any more — remove it from GRAZE_PAYS ({best})"
        pytest.xfail(f"a graze of the apex pays: {pays} (measured: {GRAZE_PAYS[(car, corner)]})")
    assert not pays, f"{car}, corner {a}..{b}: a line that grazed the cones beat the best clean line: {pays}"
    assert any(v[3] >= 2 for kk, v in best.items() if kk), f"{car}, corner {a}..{b}: no line went through the apex's rows"


@pytest.mark.parametrize("side", [-1, 1], ids=["left", "right"])
def test_a_wide_line_inside_the_cones_is_never_off_course(course, side):
    """A lap of RUNWAY 27 driven wide of the centre line all the way round on
    one side — at the median more than 32 texels off it, never beyond the
    cones' own cells, 60..68 (measured every frame against the path's own
    chords): every
    waypoint is reached in turn, the car is never more than half a second
    without one, OFF COURSE never shows, and it is never rescued."""
    r = course
    f = r.floor
    n = len(f.path)
    x, y, h = f.waypoint(2)
    th = h * 2 * np.pi / 256
    r.put(x + np.cos(th) * WIDE * side, y + np.sin(th) * WIDE * side, h, speed=500, wp=1)
    was = r.car()
    lost, off, reached, laps0, shown = 0, [], 0, was["LAP"], 0
    for fr in range(7000):
        c = was
        pad = N.toward(f, c, c["WP"] + 2, lat=WIDE * side,
                       speed=int(f.path[(c["WP"] + 3) % n][3] * 8 * c["AISPD"] / 128.0 * 0.8))
        r.step(1, **pad)
        now = r.car()
        assert abs(((now["X"] - was["X"] + 2048) & 4095) - 2048) + abs(((now["Y"] - was["Y"] + 2048) & 4095) - 2048) < 24, \
            f"frame {fr}: the car was rescued at waypoint {was['WP']}"
        reached += (now["WP"] - was["WP"]) % n
        off.append(f.off_centre(now["X"], now["Y"]))
        lost = max(lost, now["LOST"])
        if fr % 16 == 0 and banner_shown(r):
            shown += 1
        was = now
        if now["LAP"] > laps0 and now["WP"] >= 4:
            break
    else:
        raise AssertionError(f"the lap was not finished (waypoint {was['WP']})")
    off = np.array(off)
    assert reached >= n, f"only {reached} waypoints were reached in the lap of {n}"
    # (phase 2: a knocked cone takes a quarter of the speed — a wide lap that
    # brushes the cones is slower between waypoints than it was: 33 ticks at
    # the most, measured; OFF COURSE is 120)
    assert lost < 60 and shown == 0, f"up to {lost} ticks without a waypoint; OFF COURSE shown {shown} times"
    assert np.median(off) > 32 and off.max() < 68, \
        f"the line was {np.median(off):.0f} texels off the centre at the median, {off.max():.0f} at the most: " \
        f"not wide-but-legal"


# =============================================================================
# The floor under the car, and a lap's streaming
# =============================================================================
def test_runway_27s_rival_lines_keep_to_the_slab_and_clear_of_the_cones():
    """The rivals' baked lines on layout 6, as the ROM's blobs hold them
    (tools/fgt/lines_model.py reads the packed station and cell blobs and
    interpolates as the kernel does: sixteen points a station): all three
    lines and both grid lanes, the line itself and nine texels either side
    (a car's half width), lie on road or the start line of the converted
    floor — never on a cone's cell, a cell beside one (surface 10), the
    painted run-off or the grass. READS: build/assets' line blobs and the
    floor's map and surface table (no emulator: where the rivals DRIVE
    against these lines is test_forge_gt_lines.py's, on the first circuits).
    And the three lines are three: somewhere each is 8 texels or more from
    each other."""
    import lines_model as LM
    d = LM.Data(D.ASSETS, D.GEN / "fgt_lines.inc")
    nl = d.eq["FGT_LN_NL"]
    tr = d.track(6)
    f = N.Floor(6)
    assert tr.S > 600
    ok = {CC_ROAD, CC_START}
    for line in range(nl + 2):
        tot, bad = 0, []
        for i in range(tr.S):
            for sf in range(0, 4096, 256):
                for lat in (-9 * 256, 0, 9 * 256):
                    x, _fx, y, _fy = tr.point(line, i, sf, lat)
                    tot += 1
                    if f.code(x, y) not in ok:
                        bad.append((i, f.code(x, y)))
        assert tot > 30000 and not bad, f"line {line}: {len(bad)} of {tot} samples off the slab, {bad[:6]}"
    for a in range(nl):
        for b in range(a + 1, nl):
            apart = max(abs(tr.point(a, i, 0, 0)[0] - tr.point(b, i, 0, 0)[0])
                        + abs(tr.point(a, i, 0, 0)[2] - tr.point(b, i, 0, 0)[2]) for i in range(tr.S))
            assert apart >= 8, f"lines {a} and {b} are never 8 texels apart ({apart})"


def test_the_surface_code_the_race_holds_under_the_car_on_and_round_a_cone(course):
    """(audit-1 F3: this reads the kernel's own surface words — CF_SURF and
    US_SRAW — not what the car then does; that a cone is road to the car's
    physics is the knock test's control run, tick for tick the same speeds
    as a lane with no cone until the knock.)
    The surface the race reads under the player's car (CF_SURF, what its
    grip, pull, sound and dust go by): road on a standing cone's cell, on a
    knocked one's, on a cell beside one and on plain slab; grass on the grass
    beyond the fence line, a wall on the fence — and the floor's own code
    there (US_SRAW) is the cone's 9 and the marked cell's 10."""
    r = course
    f = r.floor
    col, row = runway_cone(f)
    grass = next((c, rw) for rw in range(row - 40, row + 40) for c in range(col - 40, col + 40)
                 if f.surf[rw, c] == 2 and (f.surf[rw - 1:rw + 2, c - 1:c + 2] == 2).all())
    wall = next((c, rw) for rw in range(64, 448) for c in range(64, 448)
                if f.surf[rw, c] == 4 and (f.surf[rw - 1:rw + 2, c - 1:c + 2] == 4).all())
    places = [("a cone", (col, row), 0, N.S_CONE), ("beside it", (col + 1, row), 0, N.S_CNEAR),
              ("plain slab", (col, row - 3), 0, 0), ("grass", grass, 2, 2)]
    for what, (c, rw), want, raw in places:
        assert f.surf[rw, c] == raw, (what, int(f.surf[rw, c]))
        r.put(c * 8 + 4, rw * 8 + 4, HEAD_W)
        r.step(3)
        car = r.car()
        assert (car["X"] >> 3, car["Y"] >> 3) == (c, rw), f"{what}: the car moved off the cell"
        assert car["SURF"] == want, f"{what}: the race reads surface {car['SURF']} under the car, not {want}"
        assert r.word("US_SRAW") == raw, f"{what}: the floor's own code read is {r.word('US_SRAW')}, not {raw}"
    assert (col, row) in r.knocked(), "standing on the cone did not knock it"
    r.put(col * 8 + 4, row * 8 + 4, HEAD_W)
    r.step(3)
    assert r.car()["SURF"] == 0 and r.cell(col, row) == f.plain
    assert f.surf[wall[1], wall[0]] == 4
    r.put(col * 8 + 4, (row - 3) * 8 + 4, HEAD_W)
    r.settle()


def test_a_lap_of_runway_27_streams_its_own_floor():
    """Driven from the grid (the sweep's driver, nudged into the cones now
    and then; no teleport, no rescue — a session of its own: the streamer
    leaves stale tiles behind a car that is moved, docs/fgt/HANDOFF.md §4):
    every second of a lap, every tile the camera can see in the Mode 7 map
    (VRAM) is layout 6's world's — or, for a cone the car has knocked and
    the list still holds, the plain slab."""
    with N.Race(event=EVENT) as r:
        f = r.floor
        r.green()
        st = N.driver_state("late")
        world = D.world_map(LAYOUT)
        checks, knocked, was = 0, set(), r.car()
        lap0 = was["LAP"]
        for fr in range(7000):
            pad, _ = N.FS.pad_for(r.g, r.g.cars(), f.path, st)
            if was["LOST"] < 10 and 200 <= fr % 300 < 216:
                pad["left"] = True                      # (a nudge toward the cones)
                pad.pop("right", None)
            r.step(1, **pad)
            now = r.car()
            assert abs(((now["X"] - was["X"] + 2048) & 4095) - 2048) + \
                abs(((now["Y"] - was["Y"] + 2048) & 4095) - 2048) < 24, f"frame {fr}: the car was rescued"
            knocked |= set(r.knocked())
            if fr % 60 == 59:
                m7 = r.s.vram(r.s.at("ES_V_FGT_M7", "race"), 128 * 128 * 2)
                listed, pend = set(r.knocked()), r.pending()
                tiles = D.visible_tiles(D.camera(r.s))
                bad = []
                for tx, ty in tiles:
                    want = f.plain if (tx, ty) in listed else world[ty * 512 + tx]
                    if m7[N.map_word(tx, ty) * 2] != want and N.map_word(tx, ty) not in pend:
                        bad.append((tx, ty))
                assert not bad, \
                    f"frame {fr}: {len(bad)} of {len(tiles)} visible tiles are not the floor's, e.g. {bad[:5]}"
                checks += 1
            was = now
            if now["LAP"] >= lap0 + 2:
                break
        else:
            raise AssertionError(f"the lap was not finished (waypoint {was['WP']})")
    assert checks >= 40 and len(knocked) >= 1, (checks, len(knocked))
