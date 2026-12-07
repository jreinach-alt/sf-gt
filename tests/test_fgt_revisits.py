"""test_fgt_revisits.py — SUPERFORGE GT: the revisit layouts (a circuit's
second event races a harder layout of it, its own full world).

(new tracks, phase 1) Layout 6 is no longer SUNSET BAY's revisit: it is
RUNWAY 27, a circuit of its own (tests/test_fgt_newtracks.py). What is here
is the four revisits still in place — layouts 7..10, PINE RIDGE's, NEON
HARBOR's, RED MESA's and SAKURA RING's, which phase 2 replaces: the tests
marked `old revisit` go with them — and layout 11, GRAND CIRCUIT reversed,
which stays.

docs/fgt/design.md §3.1 "Layouts". Every assertion reads the state the
feature produces: the event table the menu reads, the floor files the ROM
includes, the Mode 7 map and CHR in VRAM, CGRAM, the surface the race reads
under a car, the rendered picture.

    python -m pytest -c /dev/null --rootdir . tests/test_fgt_revisits.py -q
"""
from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools" / "fgt"))
sys.path.insert(0, str(HERE.parent / "art" / "fgt" / "tracks"))
import fgt_drive as D  # noqa: E402  (first: MesenCore before numpy)
import numpy as np  # noqa: E402
from fgt_drive import G, Session, W, camera, ground, world_map  # noqa: E402
import gen_game_data as C  # noqa: E402
import track_defs  # noqa: E402
import trackgeom as TG  # noqa: E402

WORLD = 4096
ROAD, KERB, GRASS, SAND, WALL = 0, 1, 2, 3, 4
SUNSET = 0
OLD_REVISITS = {7: 1, 8: 2, 9: 3, 10: 4}      # old revisit: layout -> its circuit (phase 2 empties this)
INC = D.equates(D.SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
REVISIT_EVENT = {"WORLD GP 2": 1, "PRO TROPHY 3": 2,                       # old revisit
                 "WORLD GP 1": 3, "PRO TROPHY 2": 4, "GRAND FINAL": 5}


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def surf_map(t: int) -> np.ndarray:
    """the surface of every 8-texel cell of layout t, from the files the ROM
    includes (the map and the surface table)"""
    m = np.frombuffer(world_map(t), dtype=np.uint8).reshape(512, 512)
    f = np.frombuffer((D.ASSETS / "fgt_surfaces.bin").read_bytes()[t * 256:(t + 1) * 256],
                      dtype=np.uint8)
    return f[m]


def event_index(name: str) -> int:
    return [e[0] for e in C.EVENTS].index(name)


# ---- the data: which event races which layout ---------------------------------
def test_every_layout_is_raced_once_and_a_revisit_is_its_circuits_second_event():
    """Twelve layouts, twelve events, one each. Layouts 0..5 are the six
    first visits and 6 is RUNWAY 27, each a circuit of its own; an old
    revisit (7..10) is its circuit's second event and carries its name;
    layout 11 is GRAND CIRCUIT's, reversed."""
    assert len(track_defs.TRACKS) == 12 and track_defs.N_CIRCUITS == 6
    for t, d in enumerate(track_defs.TRACKS):
        own = t < 6 or t in track_defs.WIRED
        assert d["id"] == t and d["circuit"] == (t if own else t - 6) and d["revisit"] == (not own)
        if not own:
            assert d["name"] == track_defs.TRACKS[t - 6]["name"]
    assert sorted(layout for _n, layout, *_ in C.EVENTS) == list(range(12))
    seen = {}
    for name, layout, *_ in C.EVENTS:
        seen.setdefault(C.circuit(layout), []).append((name, layout))
    for c, evs in seen.items():
        if len(evs) == 1:
            assert c in (0, 6), f"circuit {c} is raced once: {evs}"       # SUNSET BAY, RUNWAY 27
            continue
        (first, l0), (second, l1) = evs
        assert (l0, l1) == (c, 6 + c), f"circuit {c}: {evs}"
        assert REVISIT_EVENT[second] == c, second
    assert {t: C.circuit(t) for t in OLD_REVISITS} == OLD_REVISITS            # old revisit
    # the in-game name is the circuit's on both
    assert [C.CIRCUIT_NAMES[C.circuit(t)] for t in range(12)] == \
        C.CIRCUIT_NAMES[:6] + ["RUNWAY 27"] + C.CIRCUIT_NAMES[1:6]            # old revisit: 7..10


def test_the_event_table_the_menu_reads_names_the_revisit_layout():
    """The generated table's track byte (fgt_event_tab +0, the byte the menu
    copies to US_TRACK) is the layout."""
    text = (D.GEN / "fgt_game.inc").read_text()
    rows = [l for l in text.splitlines() if l.strip().startswith(".byte") and "; " in l
            and l.split(";")[1].strip() in [e[0] for e in C.EVENTS]]
    got = {l.split(";")[1].strip(): int(l.split(".byte")[1].split(",")[0]) for l in rows}
    for name, layout, *_ in C.EVENTS:
        assert got[name] == layout, (name, got.get(name))


# ---- on the console ---------------------------------------------------------------
def race(s: Session, event: int, model=4, credits=900000):
    D.on_grid(s, event=event, model=model, credits=credits)


@pytest.mark.parametrize("event", [event_index("PRO TROPHY 1"), event_index("ROOKIE CUP 1"),
                                   event_index("WORLD GP 2")],
                         ids=["runway-27", "sunset-bay", "old-revisit-pine-ridge"])
def test_an_event_uploads_its_own_layout(event):
    """Destination bytes: the menu puts the event's layout in US_TRACK, and
    the race uploads THAT layout's 80 colours to CGRAM, its 256 tiles to the
    Mode 7 CHR and its world around the grid to the Mode 7 map."""
    want = C.EVENTS[event][1]
    with Session() as s:
        race(s, event)
        assert s.u8("US_TRACK") == want
        pals = (D.ASSETS / "fgt_floor_pals.bin").read_bytes()[want * 160:(want + 1) * 160]
        assert s.cgram(48, 80) == struct.unpack("<80H", pals)
        tiles = (D.ASSETS / "fgt_tiles.bin").read_bytes()[want * 16384:(want + 1) * 16384]
        m7 = s.vram(s.at("ES_V_FGT_M7", "race"), 128 * 128 * 2)
        assert m7[1::2] == tiles
        D.assert_floor_matches_world(s, want, "on the grid")


class Stop(Exception):
    pass


# ---- RED MESA's and PINE RIDGE's revisits: more dirt (old revisit) ----------------------------
MESA, MESA_REV, PINE, PINE_REV = 3, 9, 1, 7
SURF_DIRT = 7


def floor_surface_at(sm: np.ndarray, x, y):
    return sm[(np.floor(y).astype(int) % WORLD) >> 3, (np.floor(x).astype(int) % WORLD) >> 3]


@pytest.mark.parametrize("t", [MESA_REV, PINE_REV])
def test_the_revisits_dirt_is_on_their_floor(t):
    """The built floor (map + surface table the ROM includes): across the road
    (the centre and up to 12 texels inside each edge) every texel of each
    declared dirt stretch, 16 texels in from its ends, is dirt; 16 texels
    clear of every stretch none is. RED MESA's revisit has two stretches (the
    first visit's wash, and the Sun Bowl's), PINE RIDGE's two (the logging
    road's straights); the first visits are as they were."""
    cl = TG.from_def(track_defs.TRACKS[t])
    assert len(cl.dirt_ranges) == 2
    sm = surf_map(t)
    inside = np.zeros(cl.n, bool)
    outside = np.ones(cl.n, bool)
    for a, b in cl.dirt_ranges:
        inside |= (cl.s >= a + 16) & (cl.s < b - 16)
        outside &= (cl.s < a - 16) | (cl.s >= b + 16)
    for lat_k in (-1.0, -0.5, 0.0, 0.5, 1.0):
        lat = lat_k * (cl.hw - 12.0)
        sv = floor_surface_at(sm, cl.x + np.cos(cl.h) * lat, cl.y + np.sin(cl.h) * lat)
        bad = np.nonzero(inside & (sv != SURF_DIRT))[0]
        assert len(bad) == 0, f"lat {lat_k}: not dirt at s {cl.s[bad[:5]]}"
        bad = np.nonzero(outside & (sv == SURF_DIRT))[0]
        assert len(bad) == 0, f"lat {lat_k}: dirt outside the stretches at s {cl.s[bad[:5]]}"
    used = D.equates(D.ASSETS / f"fgt_track{t}_meta.inc")[f"FGT_TRACK{t}_TILES_USED"]
    assert used <= 256
    # the first visits: PINE RIDGE has no dirt, RED MESA its one wash
    assert SURF_DIRT not in set(surf_map(PINE).ravel().tolist())
    assert len(TG.from_def(track_defs.TRACKS[MESA]).dirt_ranges) == 1


@pytest.mark.parametrize("t", [MESA_REV, PINE_REV])
def test_the_kernels_two_dirt_runs_are_the_two_stretches(t):
    """The two runs of dirt cells the kernel reads (fgt_lines.inc DF..DT and
    DF2..DT2, copied into the race's lnb) each cover one stretch, no more than
    two cells either side; every layout with one stretch has no second run."""
    eq = D.equates(D.GEN / "fgt_lines.inc")
    cl = TG.from_def(track_defs.TRACKS[t])
    st = cl.length / eq[f"FGT_LN_T{t}_S"]
    runs = sorted([(eq[f"FGT_LN_T{t}_DF"], eq[f"FGT_LN_T{t}_DT"]),
                   (eq[f"FGT_LN_T{t}_DF2"], eq[f"FGT_LN_T{t}_DT2"])])
    for (df, dt), (a, b) in zip(runs, sorted(cl.dirt_ranges)):
        c_a, c_b = a / st / 2, b / st / 2
        assert c_a - 2 <= df <= c_a and c_b <= dt <= c_b + 2, (t, df, dt, c_a, c_b)
    for u in range(12):
        if len(TG.from_def(track_defs.TRACKS[u]).dirt_ranges) < 2:
            assert eq[f"FGT_LN_T{u}_DF2"] == eq[f"FGT_LN_T{u}_DT2"] == 0, u


def test_the_converter_refuses_a_dirt_stretch_the_floor_does_not_paint():
    """The research's trap: `dirt` on a circuit whose render paints none drove
    as tarmac while the path and the rivals were baked for dirt. The
    converter now refuses it: PINE RIDGE's first-visit render with a dirt
    stretch declared (no dirt paint in it) is not converted."""
    import copy
    import tracks_convert as TC
    d = copy.deepcopy(track_defs.TRACKS[PINE])
    d["dirt"] = ((8769.0, 9217.0),)
    with pytest.raises(TC.ConvertError, match="dirt on the floor under only 0%"):
        TC.convert_track(d, log=lambda *a: None)
    # ...and the shipping layouts all pass it, their stretches painted
    for t in (MESA, MESA_REV, PINE_REV):
        rep = __import__("json").loads((HERE.parent / "art/fgt/tracks/tracks_report.json").read_text())
        assert all(f >= TC.DIRT_PAINTED for f in rep[str(t)]["dirt_painted"]), (t, rep[str(t)])


def test_world_gp_1s_rivals_pace_both_washes_as_dirt():
    """WORLD GP 1 (RED MESA's revisit), NORMAL, the player parked on the
    grid: for 50 s every rival's line surface (CF_LSURF, set by fgtl_pace from
    the two runs) is dirt exactly on the cells lines_model says are dirt, its
    pace there the line's code times its DIRT scale (CF_TGT); rivals are seen
    on dirt cells of BOTH runs; none is ever on grass, sand or a wall."""
    import lines_model as LM
    tr = LM.Data(D.ASSETS, D.GEN / "fgt_lines.inc").track(MESA_REV)
    sm = surf_map(MESA_REV)
    runs = sorted([(tr.df, tr.dt), (tr.df2, tr.dt2)])
    assert all(a < b for a, b in runs)
    with Session() as s:
        race(s, event_index("WORLD GP 1"), model=3)
        assert s.u8("US_TRACK") == MESA_REV
        D.to_green(s)
        seen, off = [0, 0], 0
        for _ in range(50 * 60 // 4):
            s.m.advance(4, pad1={})
            for c in s.g.cars()[1:]:
                cell, line = c["CELL"] & 511, c["CELL"] >> 9
                if c["CELL"] == 0xFFFF or line >= 5:
                    continue
                off += GRASS <= floor_surface_at(sm, np.array([c["X"]]), np.array([c["Y"]]))[0] <= WALL
                if not tr.dirt(cell):
                    assert c["LSURF"] == ROAD, (cell, c["LSURF"])
                    continue
                seen[0 if runs[0][0] <= cell < runs[0][1] else 1] += 1
                assert c["LSURF"] == SURF_DIRT
                want = min((tr.code(line, cell) * c["AISPDD"]) >> 4, c["AITOP"])
                assert c["TGT"] == want, (c["TGT"], want, cell, line)
    print(f"rival samples on the two washes: {seen}; off the road {off}")
    assert min(seen) > 60 and off == 0


@pytest.mark.parametrize("event,t,shot", [("WORLD GP 2", PINE_REV, "pine_revisit_logging_road"),
                                          ("WORLD GP 1", MESA_REV, "mesa_revisit_sun_bowl_wash")])
def test_the_players_car_drives_the_revisits_dirt(event, t, shot):
    """Driven (the scripted driver): the player's car reads dirt (CF_SURF)
    under it on both of the layout's stretches and tarmac between them; the
    Mode 7 map is the layout's world throughout; a driven screenshot on each
    stretch is kept."""
    cl = TG.from_def(track_defs.TRACKS[t])
    out = Path.home() / "gt_resume" / "revisits_shots"
    out.mkdir(parents=True, exist_ok=True)
    seen = {}
    with Session() as s:
        race(s, event_index(event), model=4)

        def on_frame(f, g):
            if g.race("US_PHASE") != 1 or f % 15:
                return
            c = g.cars()[0]
            if c["LAP"] >= 2:
                raise Stop
            j = int(np.argmin(np.hypot(((cl.x - c["X"] + 2048) % WORLD) - 2048,
                                       ((cl.y - c["Y"] + 2048) % WORLD) - 2048)))
            sv = cl.s[j]
            for k, (a, b) in enumerate(cl.dirt_ranges):
                if a + 40 <= sv < b - 40:
                    seen.setdefault(k, []).append(c["SURF"])
                    if len(seen[k]) == 6:
                        D.assert_floor_matches_world(s, t, f"stretch {k}")
                        s.screenshot(out / f"{shot}_{k}.png")
                    return
            if all(not (a - 40 <= sv < b + 40) for a, b in cl.dirt_ranges) and c["SURF"] == SURF_DIRT:
                raise AssertionError(f"dirt under the car at s {sv:.0f}, off every stretch")

        with pytest.raises(Stop):
            s.g.drive(on_frame=on_frame)
    assert sorted(seen) == [0, 1], seen
    for k, v in seen.items():
        assert v.count(SURF_DIRT) >= 0.9 * len(v), (k, v)


# ---- records: each revisit its own course record and personal best ---------------
SAVE_VERSION = INC["FGT_SAVE_VERSION"]
SV_SIZE, SV_PB, SV_NAME = INC["SV_SIZE"], INC["SV_PB"], INC["SV_NAME"]
CR_SUM, CR_TAB, CR_REC = INC["CR_SUM"], INC["CR_TAB"], INC["CR_REC"]
RV_SUM, RV_PB = INC["RV_SUM"], INC["RV_PB"]
RV_SIZE = RV_PB + 6 * 2                               # forge_gt.inc RV_SIZE (an expression)
CR_SIZE = CR_TAB + 12 * CR_REC
OLD_CR_SIZE = CR_TAB + 6 * CR_REC                    # int19's: a record a circuit
LR_TAB = INC["LR_TAB"]                               # (int26) the per-level tables
LR_SIZE = LR_TAB + len(C.LEVEL_NAMES) * 12 * CR_REC


def normal_records(rec: bytes) -> list:
    """(int26) NORMAL's table of the per-level block: (ticks, initials) a layout."""
    return [(struct.unpack_from("<H", rec, LR_TAB + t * CR_REC)[0],
             rec[LR_TAB + t * CR_REC + 2:LR_TAB + t * CR_REC + 5].decode()) for t in range(12)]


def words(b: bytes) -> tuple:
    return struct.unpack(f"<{len(b) // 2}H", b)


RV_NOW = C.RV_MAGIC_LO      # (new tracks) a revisit-bests block's magic byte as this
                            # build writes it ('P' until the new circuits: such a
                            # block's bests on the layouts that are new circuits
                            # now are cleared when it is read — test_fgt_newtracks)


def _lo(magic) -> int:
    return magic if isinstance(magic, int) else ord(magic)


def stamped(block: bytearray, magic, sum_at: int, first: int) -> bytes:
    """a block stamped by the game's rule: magic byte + version, a sum = the
    magic word plus every word from `first` on"""
    block[0:2] = bytes([_lo(magic), SAVE_VERSION])
    mw = _lo(magic) | SAVE_VERSION << 8
    struct.pack_into("<H", block, sum_at, (mw + sum(words(bytes(block))[first // 2:])) & 0xFFFF)
    return bytes(block)


def believed(block: bytes, magic, sum_at: int, first: int) -> bool:
    mw = _lo(magic) | SAVE_VERSION << 8
    return block[:2] == bytes([_lo(magic), SAVE_VERSION]) and \
        (mw + sum(words(block)[first // 2:])) & 0xFFFF == words(block)[sum_at // 2]


def test_twelve_course_record_seeds_one_a_layout():
    """rec_seeds.py seeds a record for every layout at every level (int26),
    each from the rivals designed for ITS events — a revisit's from its own
    event's fields on its own lines — and the ROM includes exactly the tool's
    output."""
    import rec_seeds
    tabs = rec_seeds.seeds()
    assert len(tabs) == len(C.LEVEL_NAMES)
    assert (D.GEN / "fgt_records.inc").read_text() == rec_seeds.inc_text()
    for seeds in tabs:
        assert len(seeds) == 12
        for t, (_ticks, _who, how) in enumerate(seeds):
            ev = how.split(": ")[1].split(" rival")[0]
            assert [e[1] for e in C.EVENTS if e[0] == ev] == [t], (t, how)


def test_an_int19_career_loads_unchanged_and_layout_6_keeps_its_own_best():
    """The battery as int19 left it: three careers (format 4) at the start,
    the 40-byte course-record block (six records) after them, and nothing
    past it. Powered on, the career loads byte for byte (its battery copy
    unchanged, its first-visit bests kept) with no revisit best; the course
    records are re-seeded, every level's twelve (the old block fails the
    76-byte table's sum, so nothing of it is moved in: int26).
    A race on layout 6 (PRO TROPHY 1 — RUNWAY 27 since the new tracks, a
    revisit until then — cut to one lap) sets THAT layout's best in the
    career's block of bests for layouts 6..11 (US_RVPB, then the battery's
    fgt_rvpb_ram, stamped), leaves the career's first-visit bests as they
    were, and the record compared is layout 6's; it survives a power cycle."""
    import rec_seeds
    ev = event_index("PRO TROPHY 1")
    with Session() as s:
        s.g.boot_to_home(name="OLD")
        s.g.poke_career(credits=900000, model=4, prog=11)
        base = s.at("ES_S_FGT_SAVE_RAM")
        size = s.m.get_memory_size(D.SR)
        career = bytearray(s.g.sav())
    struct.pack_into("<6H", career, SV_PB, 3003, 0, 2500, 0, 0, 4100)
    career = bytearray(stamped(career, "F", 2, 4))
    noise = bytearray((i * 167 + 13) & 255 for i in range(size))
    bat = bytearray(noise)
    bat[base:base + SV_SIZE] = career                              # slot 0
    old = bytearray(OLD_CR_SIZE)
    for t in range(6):
        struct.pack_into("<H", old, CR_TAB + t * CR_REC, 9000 + t)
        old[CR_TAB + t * CR_REC + 2:CR_TAB + t * CR_REC + 5] = b"INT"
    rec_at = base + 3 * SV_SIZE
    bat[rec_at:rec_at + OLD_CR_SIZE] = stamped(old, "R", CR_SUM, CR_TAB)
    with Session(battery=bytes(bat)) as s:
        assert s.at("ES_S_FGT_REC_RAM") == rec_at, "the records' block moved"
        rv_at = s.at("ES_S_FGT_RVPB_RAM")
        assert rv_at >= rec_at + CR_SIZE
        s.g.boot_to_home()                                         # slot 0: OLD
        assert bytes(s.g.sav()[SV_NAME:SV_NAME + 3]) == b"OLD"
        raw = s.battery_bytes()
        assert raw[base:base + SV_SIZE] == bytes(career), "the career's battery copy changed"
        assert bytes(s.g.sav()) == bytes(career), "the career did not load as it was"
        rv = s.m.read_bytes(W, s.at("US_RVPB"), RV_SIZE)
        assert words(rv)[RV_PB // 2:] == (0,) * 6, f"an int19 career has revisit bests: {rv.hex()}"
        rec = s.m.read_bytes(W, s.at("US_REC"), LR_SIZE)
        assert normal_records(rec) == [(t, w) for t, w, _h in rec_seeds.seeds()[0]], \
            "the records were not re-seeded"
        # ---- a revisit race, one lap -----------------------------------------
        s.g.enter_event(ev, settle=2)
        s.m.write_bytes(W, s.at("US_LAPS"), bytes([1]))
        s.g.drive(pace=0.9)                 # (RUNWAY 27's gates are strict: a tidy lap)
        s.g.wait_scene(D.SCENE_MENU)
        s.m.advance(40)
        assert s.u8("US_PAGE") == 5 and "RESULTS" in s.text_rows()[2]
        lap = struct.unpack("<H", s.m.read_bytes(W, s.at("US_LAPT"), 2))[0]
        assert s.u8("US_RES_REC") & INC["RES_NEW_PB"]
        rv = s.m.read_bytes(W, s.at("US_RVPB"), RV_SIZE)
        assert words(rv)[RV_PB // 2:] == (lap, 0, 0, 0, 0, 0), (lap, rv.hex())
        assert struct.unpack_from("<6H", bytes(s.g.sav()), SV_PB) == (3003, 0, 2500, 0, 0, 4100)
        raw = s.battery_bytes()
        blk = raw[rv_at:rv_at + RV_SIZE]
        assert believed(blk, RV_NOW, RV_SUM, RV_PB) and words(blk)[RV_PB // 2] == lap, blk.hex()
        assert struct.unpack_from("<6H", raw, base + SV_PB) == (3003, 0, 2500, 0, 0, 4100)
        assert raw[base + SV_SIZE:rec_at] == bytes(noise[base + SV_SIZE:rec_at]), \
            "the other two slots were written"
        rec = normal_records(s.m.read_bytes(W, s.at("US_REC"), LR_SIZE))     # (a NORMAL career)
        seed6 = rec_seeds.seeds()[0][6][0]
        want6 = min(seed6, lap)
        assert rec[6][0] == want6
        assert rec[0][0] == rec_seeds.seeds()[0][0][0], "the first visit's record moved"
        shot = Path.home() / "gt_resume" / "revisits_shots"
        s.screenshot(shot / "pro_trophy_1_results_revisit_best.png")
    with Session(battery="keep") as s:
        s.g.boot_to_home()
        rv = s.m.read_bytes(W, s.at("US_RVPB"), RV_SIZE)
        assert words(rv)[RV_PB // 2] == lap, "the revisit best did not survive a power cycle"


def test_erasing_a_career_clears_its_revisit_bests():
    """A career with revisit bests on the battery (its RV block stamped by
    its own rule): erased on DRIVERS (Y, Y), the slot's RV block is cleared
    with the career; a new career there has no revisit best."""
    with Session() as s:
        s.g.boot_to_home(name="ERA")
        raw = bytearray(s.battery_bytes())
        rv_at = s.at("ES_S_FGT_RVPB_RAM")
    rv = bytearray(RV_SIZE)
    struct.pack_into("<6H", rv, RV_PB, 1111, 2222, 0, 0, 0, 6666)
    raw[rv_at:rv_at + RV_SIZE] = stamped(rv, RV_NOW, RV_SUM, RV_PB)
    with Session(battery=bytes(raw)) as s:
        s.g.pass_intro()
        s.m.advance(90)
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        s.g.pick_driver(0)
        rv_ram = s.m.read_bytes(W, s.at("US_RVPB"), RV_SIZE)
        assert words(rv_ram)[RV_PB // 2:] == (1111, 2222, 0, 0, 0, 6666), rv_ram.hex()
    with Session(battery=bytes(raw)) as s:
        s.g.pass_intro()
        s.m.advance(90)
        s.g.tap("start")
        s.g.wait_scene(D.SCENE_MENU)
        s.g.tap("y", settle=20)
        s.g.tap("y", settle=20)
        blk = s.battery_bytes()[rv_at:rv_at + RV_SIZE]
        assert blk == bytes(RV_SIZE), f"the erased career's revisit bests remain: {blk.hex()}"
        s.g.pick_driver(0, name="NEW")
        rv_ram = s.m.read_bytes(W, s.at("US_RVPB"), RV_SIZE)
        assert words(rv_ram)[RV_PB // 2:] == (0,) * 6, rv_ram.hex()


# ---- GRAND CIRCUIT reversed: the GRAND FINAL ----------------------------------------
GC, GC_REV = 5, 11


def test_the_grand_finals_layout_is_grand_circuit_driven_the_other_way():
    """The reversed layout's centre line is the first visit's control points
    in reverse driving order (so it runs the other way round), the main
    straight driven south from Turn One, the grid behind the start line in
    the new direction; every corner complex is walled behind its kerb on both
    sides (`pockets`), and every arc of the layout is in one."""
    base, rev = track_defs.TRACKS[GC], track_defs.TRACKS[GC_REV]
    assert rev.get("reversed") and sorted(rev["pts"]) == sorted(base["pts"])
    cl0, cl1 = TG.from_def(base), TG.from_def(rev)
    assert cl0.clockwise != cl1.clockwise
    assert abs(cl0.length - cl1.length) < 1.0
    meta = D.equates(D.ASSETS / f"fgt_track{GC_REV}_meta.inc")
    P = f"FGT_TRACK{GC_REV}_"
    h = meta[P + "START_HEADING"] * 2 * np.pi / 256
    fwd = (np.sin(h), -np.cos(h))
    assert fwd[1] > 0.99, f"the reversed grid does not face south: {fwd}"
    assert abs(meta[P + "START_X"] - 560) < 16
    for g in range(6):
        gx, gy = meta[P + f"GRID{g}_X"], meta[P + f"GRID{g}_Y"]
        behind = (gx - meta[P + "START_X"]) * fwd[0] + (gy - meta[P + "START_Y"]) * fwd[1]
        assert behind < -8, (g, behind)
    pockets = {(a, b) for a, b, *_ in rev["fields"]["pockets"]}
    assert pockets == set(track_defs.REVERSED_GC_COMPLEXES)
    assert all(len(p) == 4 and p[2] == "kerb" for p in rev["fields"]["pockets"]), \
        "a complex walled on one side only"
    arcs = {p.vertex for p in cl1.pieces if p.kind == "A"}
    walled = {v for a, b in pockets for v in range(a, b + 1)}
    assert arcs <= walled, sorted(arcs - walled)


def chevron_mask(t: int):
    import json
    from PIL import Image
    img = np.asarray(Image.open(HERE.parent / f"art/fgt/tracks/track{t}_top.png"))
    mats = json.loads((HERE.parent / f"art/fgt/tracks/track{t}_materials.json").read_text())["materials"]
    return np.isin(img, [m["index"] for m in mats if m["name"] == "chevron"])


def test_the_reversed_floor_has_its_chevrons_before_each_corner_in_the_new_direction():
    """The render the floor is converted from (palette index = material):
    before every tight corner (R <= the theme's chevron_rmax 120) reached from
    a straight long enough IN THE NEW DIRECTION, the 72..216 texels before it
    hold the corner-chevron paint; and the first visit's chevrons are not the
    reversed layout's (they sit before the other end of each corner)."""
    m1 = chevron_mask(GC_REV)
    cl = TG.from_def(track_defs.TRACKS[GC_REV])
    checked = 0
    for i, p in enumerate(cl.pieces):
        prev = cl.pieces[i - 1]
        if p.kind != "A" or p.radius > 120 or prev.kind != "S" or prev.length < 150 + 60:
            continue
        a, _ = cl.piece_range(i)
        hits = 0
        for back in range(72, 216, 8):
            j = cl.at_s((a - back) % cl.length)
            x, y = int(cl.x[j]) % WORLD, int(cl.y[j]) % WORLD
            hits += int(m1[max(0, y - 12):y + 12, max(0, x - 12):x + 12].any())
        assert hits >= 4, f"no chevrons before the corner at control point {p.vertex}"
        checked += 1
    assert checked >= 4
    m0 = chevron_mask(GC)
    assert (m0 & m1).sum() < 0.2 * m1.sum(), "the reversed layout's chevrons are the first visit's"


def test_the_grand_final_is_raced_the_other_way_round():
    """Driven (the scripted driver, no teleport) on the GRAND FINAL: the Mode 7
    map is layout 11's world; the car counts a lap the new way round (LAP 1 ->
    2) with WRONG WAY never raised; the start and a walled complex are
    screenshotted. Then turned round and driven the first visit's way, the
    race raises WRONG WAY (US_WRONG past FGT_WRONG_HOLD); and SELECT puts the
    car back on the line facing the reversed path's heading."""
    out = Path.home() / "gt_resume" / "revisits_shots"
    out.mkdir(parents=True, exist_ok=True)
    hold = INC["FGT_WRONG_HOLD"]
    cl = TG.from_def(track_defs.TRACKS[GC_REV])
    arcs = {p.vertex: cl.piece_range(i) for i, p in enumerate(cl.pieces) if p.kind == "A"}
    shots = {}
    with Session() as s:
        race(s, event_index("GRAND FINAL"), model=7)
        assert s.u8("US_TRACK") == GC_REV
        s.screenshot(out / "grand_final_reversed_start_grid.png")
        path = s.g.load_path(GC_REV)
        worst = [0]

        rescued = [-999]

        def on_frame(f, g):
            if g.race("US_PHASE") != 1:
                return
            worst[0] = max(worst[0], g.race("US_WRONG"))
            c = g.cars()[0]
            if g.race("US_EV") & (1 << 9):
                rescued[0] = f
            # (a rescue moves the car and turns the camera: the map catches up
            # over the frames after it — FGT_STREAM_HOLD, then the eased pace —
            # and under camera d the window centre, 160 texels ahead, swings
            # with the heading the rescue sets; the check waits it out, as
            # race_view's drive_leg does)
            if f % 90 == 0 and f - rescued[0] > 40:
                D.assert_floor_matches_world(s, GC_REV, f"frame {f}")
            if f == 200:
                s.screenshot(out / "grand_final_reversed_start_away.png")
            if c["LAP"] >= 2:
                raise Stop
            j = int(np.argmin(np.hypot(((cl.x - c["X"] + 2048) % WORLD) - 2048,
                                       ((cl.y - c["Y"] + 2048) % WORLD) - 2048)))
            for name, v in (("east_hairpin", 11), ("esses", 14), ("chicane", 5)):
                a, _b = arcs[v]
                if a - 150 <= cl.s[j] <= a and name not in shots:
                    shots[name] = f
                    s.screenshot(out / f"grand_final_reversed_{name}_walled.png")

        with pytest.raises(Stop):
            s.g.drive(on_frame=on_frame)
        assert worst[0] == 0, f"WRONG WAY counted {worst[0]} ticks on a lap the right way round"
        assert len(shots) == 3, shots
        # ---- turned round: the first visit's way is the wrong way now --------
        h0 = s.g.cars()[0]["H"]
        for _ in range(500):
            c = s.g.cars()[0]
            if ((c["H"] - h0) & 0xFFFF) in range(0x7E00, 0x8200):
                break
            s.m.advance(1, pad1={"left": True, "b": c["SPD"] < 180})
        got = 0
        for _ in range(200):
            s.m.advance(1, pad1={"b": True})
            got = max(got, s.g.race("US_WRONG"))
        assert got >= hold, f"driving the old way round counted {got} ticks (WRONG WAY at {hold})"
        # ---- the rescue faces the reversed line -----------------------------------
        s.m.advance(1, pad1={"select": True})
        s.m.advance(2)
        c = s.g.cars()[0]
        want = path[c["WP"] % len(path)][2] << 8
        err = ((c["H"] - want + 32768) & 0xFFFF) - 32768
        assert abs(err) < 0x1800, f"rescued facing {c['H']:#x}, the reversed line {want:#x}"


# ---- the new walled corners cannot be cut (converged probes) -------------------------
# (revisits) every corner a revisit BUILT — NEON HARBOR's and SAKURA RING's
# bus-stops, every complex of the reversed GRAND CIRCUIT — walled right
# behind its kerb when it was built, so no grass or run-off line may beat the
# clean one; a wall slide is accepted (the owner). Each complex's lines are
# its converged probe's (<resume>/revisits_tools/probe_rv.py, int14's p14.py:
# a seed grid, then a coordinate descent of the clean and the off-road
# classes until a whole pass improves neither, every run from one restored
# state): its best clean, best wall-only and quickest off-tarmac lines, and
# the coarse flat grid (pick_lines_rv.py). (layout, event, model at its
# ceiling, v0, v1, before, after, lines) — round 4's sweep_runs.
REVISIT_WALLED = {}
try:
    from fgt_revisits_lines import REVISIT_WALLED  # noqa: F401,E402  (generated: the probes' lines)
except ImportError:
    pass


@pytest.mark.parametrize("which", sorted(REVISIT_WALLED))
def test_the_revisits_new_corners_cannot_be_cut(which):
    """The owner's binding rule (as the brief states it: "No grass or
    run-off line may beat clean. Wall slides are accepted."), through each
    corner complex a revisit built: every run that gets through with a tick
    on grass, sand or run-off is no quicker than the best clean run (no off
    tick, no wall tick: a probe line or a driver as it drives); a run that
    does not get through was rescued, not left pinned; the drivers as they
    drive get through. Round 4's stricter CUT_MARGIN (a line 15 ticks or
    more off the road a quarter second slower) is printed, not asserted:
    int14 left it red on the first visit's Flat Right and Harbour Gate for
    the same reason (a wide exit past the wall's end only just slower)."""
    import builds as BB
    import test_forge_gt_round4 as R4
    layout, event, model, v0, v1, before, after, lines = REVISIT_WALLED[which]
    # (a slow chicane: SAKURA RING's second stop is taken at about half a
    # MERIDIAN GT's top speed, and every probe line through it touches a
    # wall — the `brake` driver is the clean reference there, as in the probe)
    runs = R4.sweep_runs(layout, event, model, v0, v1, before, after, lines,
                         drivers=("late", "late3", "sweep", "brake"))
    what = f"{which}, {BB.describe(model, BB.ceiling(model))}"
    print(f"{what}: " + "; ".join(f"{k} {v}" for k, v in runs.items()))
    pinned = [k for k, r in runs.items() if r[0] is None and not r[3]]
    assert not pinned, f"{what}: left on a wall, never rescued: {pinned}"
    drivers = [k for k in runs if k.endswith("as it drives")]
    assert all(runs[k][0] for k in drivers), f"{what}: a driver did not get through"
    clean = {k: r for k, r in runs.items() if r[0] is not None and r[1] == 0 and r[4] == 0}
    assert clean, f"{what}: no run stayed on the tarmac"
    best_k = min(clean, key=lambda k: clean[k][0])
    best = clean[best_k][0]
    gain, _bc, bw = R4.wall_slide_gain(runs)
    off = {k: r for k, r in runs.items() if r[0] is not None and r[1]}
    quick = sorted((r[0], r[1], k) for k, r in off.items())[:3]
    print(f"{what}: best clean {best_k} {best}; wall-slide gain {gain} ({bw}); quickest off {quick}")
    short = [(k, r) for k, r in off.items() if r[1] >= R4.OFF_TARMAC and r[0] < best + R4.CUT_MARGIN]
    if short:
        print(f"{what}: CUT_MARGIN not held (printed, not asserted): {short}")
    beats = [(k, r) for k, r in off.items() if r[0] < best]
    assert not beats, f"{what}: a line off the tarmac beats the best clean line ({best_k}: {best}): {beats}"


# ---- balance: the six revisit events' target rows, raced whole ---------------------
# (revisits, milestone 6; docs/audit/forge_gt-phase2-balance.md §7 "revisits")
# The owner's rows, on each revisit event's re-designed fields:
#   nceil  NORMAL: the class car at its ceiling (its quickest bracket driver) wins
#   nstock NORMAL: the stock class car (sweep) is 2nd, the leader's flag ahead
#   reach  NORMAL, NEON HARBOR: the quickest one- or two-part car does not win
#   hplaus HARD: the career's plausible build (builds.plausible) wins — on the
#          GRAND FINAL that is the best car at its ceiling
#   hstock HARD: the stock class car (sweep) is off the podium
# One whole race each (tools/fgt/field_sweep.py --laps, its own process).
# (new tracks: event 6 is RUNWAY 27's now — a new circuit's event, not a
# revisit's; its rows are held here with the others' until phase 2 gives the
# five new events a module of their own)
REVISIT_ROWS = [(e, row) for e in range(6, 12) for row in ("nceil", "nstock", "hplaus", "hstock")] \
    + [(8, "reach")]
# Rows the fields cannot all hold, decided from the races (the record says why)
REVISIT_ROW_EXCEPTIONS: dict = {
    # (new tracks) PRO TROPHY 1 is RUNWAY 27's: its four rows were raced on the
    # designer's fields (the engine lane's record, docs/fgt/HANDOFF.md §6):
    # nceil 1st by 3.68 s, nstock 2nd (+2.25 s), hplaus 1st — and hstock 3rd
    (6, "hstock"): "HARD PRO TROPHY 1 on RUNWAY 27: the stock MERIDIAN GT (sweep) 3rd, 1.57 s behind the "
                   "winner — rival 4 (2.2 % a lap quicker than rival 1) sat behind rival 1 the whole race "
                   "(it out-drags it off the line and is quicker down every straight), so only two rivals "
                   "finished ahead of the stock car. The same place the event's HARD field gave on SUNSET "
                   "BAY's revisit (the owner's accepted HARD stock-car exception since int11, HANDOFF §4); "
                   "phase 2's balance pass re-designs events 6..10",
    # (int21: HARD WORLD GP 1's stock car, 2nd on the revisits' field, is 4th
    # since the pole car went quicker inside the plausible build's margin —
    # field_design START_COST (9, True); the record §7 "int21")
    (10, "hstock"): "HARD WORLD GP 2: the stock AEGIR LM (sweep, 52.18) WINS. Its class car is the top "
                    "car and HARD's plausible build (52.50) is slower than it, so a pole car the "
                    "plausible build beats is slower too (the window conflicts; int19's field the same): "
                    "the owner's accepted int11 exception (test_fgt_tools RULE_EXCEPTIONS (10, True))",
}


def row_build(ev: int, kind: str) -> tuple:
    """(model, parts, driver, hard) for a target row (the round-4 and
    rubber-band tests' builds)."""
    import builds as BB
    import field_design as FD
    laps = FD.load_laps()
    cls = BB.CLASS_CAR[ev]
    if kind in ("nstock", "hstock"):
        return cls, (), "sweep", kind == "hstock"
    if kind == "reach":
        (_t, driver), m, parts = FD.rules(ev, laps)["reach"]
        return m, tuple(parts), driver, False
    if kind == "nceil":
        m, parts = cls, tuple(BB.ceiling(cls))
    else:
        m, parts = BB.plausible(ev)
        parts = tuple(parts)
    return m, parts, FD.player(laps, C.EVENTS[ev][1], m, parts)[1], kind.startswith("h")


@pytest.mark.parametrize("ev,row", REVISIT_ROWS)
def test_the_revisit_events_target_rows(ev, row):
    import builds as BB
    import subprocess
    import sys as _sys
    m, parts, driver, hard = row_build(ev, row)
    cmd = [_sys.executable, str(HERE.parent / "tools" / "fgt" / "field_sweep.py"), str(ev), "--laps",
           "--driver", driver, "--car", str(m), "--parts", ",".join(str(p) for p in parts)]
    if hard:
        cmd.append("--hard")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=7200, cwd=HERE.parent)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    head = [ln for ln in r.stdout.splitlines() if ln.startswith("event ")][-1]
    flag = [ln for ln in r.stdout.splitlines() if ln.strip().startswith("flag ")][-1].split()[2:]
    place = int(head.split("place ")[1].split()[0])
    print(f"{C.EVENTS[ev][0]} {row}: {BB.describe(m, parts)}, {driver}: place {place}, flags {flag}")
    if (ev, row) in REVISIT_ROW_EXCEPTIONS:
        pytest.xfail(REVISIT_ROW_EXCEPTIONS[(ev, row)])
    want = {"nceil": lambda p: p == 1, "nstock": lambda p: p == 2, "reach": lambda p: p >= 2,
            "hplaus": lambda p: p == 1, "hstock": lambda p: p >= 4}[row]
    assert want(place), f"{C.EVENTS[ev][0]} {row}: place {place} ({flag})"
