"""forge_gt (SUPERFORGE GT) — (int26) course records, one table a difficulty level.

runtime: ~35 min (34 whole races driven on the pad, three emulators at a
time, then eight powered-on sessions with no race).

The owner: "Are we able to just run the cars at each difficulty level and
measure what their lap times are? That seems like the simplest solution
here." (docs/fgt/design.md §3 "Lap times and records".) Each level —
NORMAL, HARD, MAX .. MAX 9X — has its own course-record table; each layout's
starting record there is the leading car of that level's field, so a
player must out-lap the fastest car to set one.

What each test READS (CLAUDE.md "a test name is a contract"):

  * MEASURED: every rival's line crossings in a real race on the ROM, driven
    on the pad (CF_LAP and the race tick, every frame; the player held just
    behind the leader so the leader is never eased), at every level on three
    layouts each (every layout covered) — its best flying lap against the
    level's record as the ROM holds it in work RAM (US_REC) at the green;
  * the owner's case (SUNSET BAY, ROOKIE CUP 1, NORMAL, 2nd right behind
    the leader) and a real record (HARD, a lap quicker than the field):
    the RESULTS page's BG3 text map in VRAM, US_RES_REC, the record tables
    in work RAM before and after, and all of cartridge RAM after RESULTS'
    save;
  * the migration: hand-built batteries in the real formats (careers the
    game wrote, then edited and stamped by the format's own rule; old
    single tables stamped by theirs), powered on — work RAM's tables, the
    battery's write counter from power-on to DRIVERS (nothing written), the
    careers byte for byte, and cartridge RAM after the next save.
"""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
import play  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import rec_seeds  # noqa: E402

INC = D.equates(D.SUPERFORGE / "game" / "forge_gt" / "forge_gt.inc")
SAVE_VERSION = INC["FGT_SAVE_VERSION"]
LREC_VERSION = CAT.LREC_VERSION                # (generated: fgt_game.inc FGT_LREC_VERSION)
SV_SIZE, SV_NAME, SV_OPT, SV_LEVEL = INC["SV_SIZE"], INC["SV_NAME"], INC["SV_OPT"], INC["SV_LEVEL"]
SV_CHAMP, SV_MRUN = INC["SV_CHAMP"], INC["SV_MRUN"]
OPT_HARD = play.OPT_HARD                      # (forge_gt.inc spells it 1 << 2: equates() reads 1)
assert OPT_HARD == 4
LR_SUM, LR_TAB, CR_SUM, CR_TAB, CR_REC = INC["LR_SUM"], INC["LR_TAB"], INC["CR_SUM"], INC["CR_TAB"], INC["CR_REC"]
RES_NEW_CR = INC["RES_NEW_CR"]
NT = len(CAT.TRACK_NAMES)                      # layouts
NL = len(CAT.LEVEL_NAMES)                      # levels
LR_LEVEL = NT * CR_REC
LR_SIZE = LR_TAB + NL * LR_LEVEL
CR_SIZE = CR_TAB + NT * CR_REC
LMAGIC = ord("L") | LREC_VERSION << 8
RMAGIC = ord("R") | SAVE_VERSION << 8
FMAGIC = ord("F") | SAVE_VERSION << 8
NORMAL, HARD, MAX = 0, 1, 2
RUNS = SUPERFORGE / "build" / "fgt" / "records_runs"
SHOTS = SUPERFORGE / "build" / "fgt" / "records_shots"
JOBS = 3                                       # emulators at once (the machine's cap)
CAP = 3 * 1024 ** 3                            # each under a 3 GB address-space cap
MIN_FREE_GB = 5                                # never start one with less available


def fmt(t: int) -> str:
    return f"{t // 3600}'{t // 60 % 60:02d}\"{t % 60 * 5 // 3:02d}"


def words(b: bytes) -> tuple:
    return struct.unpack(f"<{len(b) // 2}H", b)


def sym(name: str) -> dict:
    return next(p for p in play.load_map()["globals"] if p["sym"] == name)


def tables(block: bytes) -> list:
    """[level][layout] = (ticks, initials) of a per-level block (US_REC or the
    battery's fgt_lrec_ram); every record's fourth byte is 0."""
    out = []
    for lv in range(NL):
        row = []
        for t in range(NT):
            at = LR_TAB + lv * LR_LEVEL + t * CR_REC
            assert block[at + 5] == 0, f"level {lv} layout {t}: the record's zero byte is {block[at + 5]}"
            row.append((struct.unpack_from("<H", block, at)[0], block[at + 2:at + 5].decode("latin1")))
        out.append(row)
    return out


def believed(block: bytes) -> bool:
    """The per-level block's rule: magic 'L' + FGT_LREC_VERSION, a checksum =
    the magic plus every word from LR_TAB on."""
    w = words(block)
    return w[0] == LMAGIC and (LMAGIC + sum(w[LR_TAB // 2:])) & 0xFFFF == w[LR_SUM // 2]


def seed_tables() -> list:
    return [[(ticks, who) for ticks, who, _h in row] for row in rec_seeds.seeds()]


def flying_bests(r: dict) -> list:
    """Each car's best complete flying lap (laps 2..N: from its crossing into
    lap k to its crossing into k + 1), or None if it ran none."""
    out = []
    for cr in r["crossed"]:
        at = {lap: tick for tick, lap in cr}
        laps = [at[k + 1] - at[k] for k in range(2, r["laps"] + 1) if k in at and k + 1 in at]
        out.append(min(laps) if laps else None)
    return out


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()
    RUNS.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)


# =============================================================================
# 1. MEASURED: every level's field, raced on the ROM
# =============================================================================
def event_on(layout: int) -> int:
    return next(e for e, ev in enumerate(CAT.EVENTS) if ev[1] == layout)


# Three layouts a level, rotated so every layout is raced at two or three
# levels: level L races layouts 3L, 3L + 1, 3L + 2 (mod 12).
MEASURED = [(lv, (3 * lv + k) % NT) for lv in range(NL) for k in range(3)]
OWNER = (NORMAL, 0)                       # SUNSET BAY, ROOKIE CUP 1: run to RESULTS
REAL = (HARD, 0)                          # a player quicker than HARD's field, to RESULTS
assert OWNER in MEASURED and len({t for _l, t in MEASURED}) == NT


def _avail_gb() -> float:
    for ln in open("/proc/meminfo"):
        if ln.startswith("MemAvailable"):
            return int(ln.split()[1]) / 1024 / 1024
    return 0.0


@pytest.fixture(scope="module")
def races():
    """Every race of MEASURED (the owner's case to RESULTS), and the real
    record, each in its own process: JOBS at once, each under CAP, none
    started with under MIN_FREE_GB available. {(kind, level, layout): run}."""
    jobs = []
    for lv, t in MEASURED:
        res = (lv, t) == OWNER
        extra = ["--results", "--shot", str(SHOTS / "owner_case_normal.png"), "--name", "OWN"] if res else []
        jobs.append((("tail", lv, t), [str(event_on(t)), str(lv), "tail"], extra))
    jobs.append((("front", *REAL), [str(event_on(REAL[1])), str(REAL[0]), "front"],
                 ["--results", "--shot", str(SHOTS / "real_record_hard.png"), "--name", "PLR"]))
    pending, running, out = list(jobs), [], {}
    t0 = time.time()
    while pending or running:
        for p, key, path, errf in list(running):
            if p.poll() is not None:
                running.remove((p, key, path, errf))
                errf.close()
                assert p.returncode == 0, f"{key} probe failed:\n{Path(errf.name).read_text()[-3000:]}"
                out[key] = json.loads(path.read_text())
        while pending and len(running) < JOBS and _avail_gb() >= MIN_FREE_GB:
            key, args, extra = pending.pop(0)
            path = RUNS / f"{key[0]}_l{key[1]}_t{key[2]}.json"
            errf = open(RUNS / f"{key[0]}_l{key[1]}_t{key[2]}.log", "w")
            # each emulator its own Mesen home: a shared one hands a sibling's
            # screenshot or .srm to the wrong process (vendor/mesen_runner.py)
            home = RUNS / f"home_{key[0]}_l{key[1]}_t{key[2]}"
            env = dict(os.environ, SF_MESEN_HOME=str(home))
            p = subprocess.Popen(["prlimit", f"--as={CAP}", sys.executable,
                                  str(SUPERFORGE / "tests" / "fgt_records_probe.py"), *args, str(path), *extra],
                                 cwd=SUPERFORGE, stdout=errf, stderr=subprocess.STDOUT, env=env)
            running.append((p, key, path, errf))
        time.sleep(2)   # WALL-CLOCK: ok — polls host child processes (each its own emulator): job scheduling, no emulated machine is read on it
    print(f"\n{len(jobs)} races in {time.time() - t0:.0f} s")
    return out


@pytest.mark.parametrize("level,layout", MEASURED,
                         ids=[f"{CAT.LEVEL_NAMES[lv].replace(' ', '')}-{CAT.TRACK_NAMES[t].lower().replace(' ', '-')}"
                              for lv, t in MEASURED])
def test_no_rival_laps_under_its_levels_starting_record(races, level, layout):
    """A whole race at `level` on `layout`'s event, the player held just
    behind the leading rival on the pad (the leader is never eased): the
    level's starting record (US_REC at the green, a new cartridge) is the
    generated seed, and every rival's best flying lap is at or above it —
    the leading car's included, and it ran one."""
    r = races[("tail", level, layout)]
    assert r["track"] == layout
    rec = tables(bytes(r["rec_before"]))
    record, who = rec[level][layout]
    assert (record, who) == seed_tables()[level][layout], "the ROM's starting record is not the generated seed"
    bests = flying_bests(r)
    timed = [b for b in bests[1:] if b is not None]
    assert timed, "no rival ran a flying lap"
    fastest = min(timed)
    print(f"\n{CAT.LEVEL_NAMES[level]:7s} {CAT.TRACK_NAMES[layout]:22s} record {record} ({who}) "
          f"fastest rival {fastest} (+{fastest - record}); rivals {bests[1:]}")
    under = [(i, b) for i, b in enumerate(bests) if i and b is not None and b < record]
    assert not under, f"rival(s) lapped under the record {record}: {under}"


def test_the_owners_case_second_behind_the_leader_sets_no_record(races):
    """SUNSET BAY, ROOKIE CUP 1, NORMAL: the player finishes 2nd right behind
    the leading car (its laps the leader's). RESULTS shows no NEW COURSE
    RECORD, labels the record NORMAL's and shows its holder and time, and the
    record tables in work RAM are as they were at the green."""
    r = races[("tail", *OWNER)]
    rows = r["rows"]
    assert r["page"] == 5 and "RESULTS" in rows[2]
    assert "YOU FINISHED 2ND" in rows[22], rows[22]
    bests = flying_bests(r)
    home = r["laps"] + 1                                # the crossing into lap N + 1: the flag
    fin = [next((tick for tick, lap in cr if lap == home), 10 ** 9) for cr in r["crossed"]]
    lead = min(range(1, 6), key=lambda i: fin[i])       # the first rival home
    assert fin[0] - fin[lead] < 60, f"the player was not right behind the leader: {fin[0]} vs {fin[lead]}"
    assert abs(bests[0] - bests[lead]) <= 3, f"the player's lap {bests[0]}, the leader's {bests[lead]}"
    record, who = tables(bytes(r["rec_before"]))[NORMAL][0]
    assert bests[0] >= record
    assert not r["res_rec"] & RES_NEW_CR and "NEW COURSE RECORD" not in "".join(rows), \
        "a 2nd place behind the leader set a course record"
    assert rows[11][16:29] == "NORMAL RECORD", rows[11]
    assert rows[12][16:29] == f"{who}   {fmt(record)}", rows[12]
    assert r["rec_after"] == r["rec_before"], "the record tables changed"


def test_a_real_record_goes_to_its_levels_table_only_and_to_the_battery(races):
    """HARD, SUNSET BAY: a player quicker than HARD's whole field. Its best
    lap is a new course record: the banner, the board labelled HARD's with
    the career's initials and the lap; in work RAM HARD's SUNSET BAY record
    is that lap under PLR and every other record of every level (NORMAL's
    SUNSET BAY included) is as it was; RESULTS' save put exactly that block
    in cartridge RAM (its magic and checksum good), and the int20..int25
    single table's bytes there are the virgin battery's still (never written)."""
    r = races[("front", *REAL)]
    rows = r["rows"]
    lapt = struct.unpack("<6H", bytes(r["lapt"]))[:r["lapn"]]
    best = min(lapt)
    before, after = tables(bytes(r["rec_before"])), tables(bytes(r["rec_after"]))
    assert best < before[HARD][0][0], f"the race's best {best} did not beat HARD's record {before[HARD][0]}"
    assert r["res_rec"] & RES_NEW_CR and "NEW COURSE RECORD" in rows[18], rows[17:19]
    assert rows[11][16:29] == "HARD RECORD  ", rows[11]
    assert rows[12][16:29] == f"PLR   {fmt(best)}", rows[12]
    assert after[HARD][0] == (best, "PLR")
    changed = [(lv, t) for lv in range(NL) for t in range(NT) if after[lv][t] != before[lv][t]]
    assert changed == [(HARD, 0)], f"records changed elsewhere: {changed}"
    bat = bytes(r["battery"])
    la, ra = sym("ES_S_FGT_LREC_RAM")["start"], sym("ES_S_FGT_REC_RAM")["start"]
    assert bat[la:la + LR_SIZE] == bytes(r["rec_after"]) and believed(bat[la:la + LR_SIZE]), \
        "RESULTS' save did not write the per-level block"
    virgin = bytes((i * 167 + 13) & 255 for i in range(ra, ra + CR_SIZE))
    assert bat[ra:ra + CR_SIZE] == virgin, "the old single table was written"


# =============================================================================
# 2. the migration from the int20..int25 single table
# =============================================================================
INT20 = [(3010, "CLU"), (4042, "BRA"), (3908, "BLI"), (2457, "CLU"), (2911, "VET"), (4107, "VET"),
         (2390, "MAN"), (3150, "STA"), (3767, "DEM"), (2173, "VET"), (2507, "DEM"), (3580, "MAN")]
INT25 = [(3010, "CLU"), (4065, "SMO"), (3908, "BLI"), (2457, "CLU"), (2911, "VET"), (4107, "VET"),
         (2390, "MAN"), (3128, "ACE"), (3767, "DEM"), (2161, "FUR"), (2507, "DEM"), (3580, "MAN")]


def old_block(recs: list) -> bytes:
    """An int20..int25 course-record block: 'R' + FGT_SAVE_VERSION, its
    checksum by that format's rule, one record a layout."""
    b = bytearray(CR_SIZE)
    for t, (ticks, who) in enumerate(recs):
        struct.pack_into("<H", b, CR_TAB + t * CR_REC, ticks)
        b[CR_TAB + t * CR_REC + 2:CR_TAB + t * CR_REC + 5] = who.encode()
    struct.pack_into("<H", b, 0, RMAGIC)
    struct.pack_into("<H", b, CR_SUM, (RMAGIC + sum(words(bytes(b))[CR_TAB // 2:])) & 0xFFFF)
    return bytes(b)


def career(base: bytes, name: str, level: int, opt_hard: bool | None = None) -> bytes:
    """A career block the game wrote (`base`), its initials and level set as
    OPTIONS would leave them (the level byte, HARD's bit, the CHAMPION mark
    that opens the level, a MAX level's climb), stamped by the format's rule.
    opt_hard=True with level 0: a career saved before the levels, on HARD."""
    b = bytearray(base)
    b[SV_NAME:SV_NAME + 3] = name.encode()
    b[SV_LEVEL] = level
    hard = (level >= HARD) if opt_hard is None else opt_hard
    b[SV_OPT] = (b[SV_OPT] & ~OPT_HARD) | (OPT_HARD if hard else 0)
    b[SV_CHAMP] = max(b[SV_CHAMP], level)
    b[SV_MRUN] = level << 4 if level >= MAX else 0
    struct.pack_into("<H", b, 0, FMAGIC)
    struct.pack_into("<H", b, 2, (FMAGIC + sum(words(bytes(b))[2:])) & 0xFFFF)
    return bytes(b)


@pytest.fixture(scope="module")
def base_career() -> tuple:
    """(a career block as the game saves one, the battery's size)."""
    with Session() as s:
        s.g.boot_to_home(name="BAS")
        at = sym("ES_S_FGT_SAVE_RAM")["start"]
        return s.battery_bytes()[at:at + SV_SIZE], s.m.get_memory_size(D.SR)


def battery(base: tuple, careers: list, old: bytes) -> bytes:
    """An int25 cartridge: three career slots, the old table, and noise where
    the per-level block goes (int25 never wrote there)."""
    blk, size = base
    raw = bytearray((i * 167 + 13) & 255 for i in range(size))
    sa, ra = sym("ES_S_FGT_SAVE_RAM")["start"], sym("ES_S_FGT_REC_RAM")["start"]
    for n, c in enumerate(careers):
        raw[sa + n * SV_SIZE:sa + (n + 1) * SV_SIZE] = career(blk, *c) if c else bytes(SV_SIZE)
    raw[ra:ra + CR_SIZE] = old
    return bytes(raw)


def expect(changes: dict) -> list:
    tab = seed_tables()
    for (lv, t), rec in changes.items():
        tab[lv][t] = rec
    return tab


S = seed_tables()
CASES = {
    # (a) an int20-era block, its seeds only — and a career named CLU, as a
    # seed holder is: a seed is told by its time AND initials, not the name
    "a-int20-seeds-only": ([("CLU", NORMAL), ("VET", HARD), None], INT20, {}),
    # (b) the int25 seeds and two player records from careers at different
    # levels: AAX (HARD) quicker than HARD's seed -> HARD only; BBY (MAX 3X)
    # slower than MAX 3X's seed there -> dropped (a rival is faster)
    "b-two-players-two-levels": ([("AAX", HARD), ("BBY", 4), ("CCZ", NORMAL)],
                                 [(2900, "AAX") if t == 0 else (2400, "BBY") if t == 3 else r
                                  for t, r in enumerate(INT25)],
                                 {(HARD, 0): (2900, "AAX")}),
    # (c) initials no career holds -> NORMAL (quicker: kept; slower: dropped);
    # initials two careers at different levels hold -> NORMAL; an old HARD
    # career (level byte 0, HARD's bit) -> HARD.
    # (new tracks: the quicker no-career record that is kept is on layout 11
    # now. The one on layout 6 stays in the old table and is NOT moved in:
    # layout 6 is a new circuit (RUNWAY 27), and what the old table holds
    # there was set on SUNSET BAY's revisit — fgt_save.asm fgsv_rec_migrate;
    # quicker than this build's seed, so the old rule would have kept it)
    "c-no-career-and-ties": ([("OHH", NORMAL, True), ("DUP", HARD), ("DUP", MAX)],
                             # (phase 2: layouts 7..10 are new circuits too — the slower
                             # no-career record and the two-careers one moved to layouts 4 and 5)
                             [(2300, "ZZZ") if t == 6 else (3000, "ZZZ") if t == 4 else
                              (3300, "ZZZ") if t == 11 else
                              (4000, "DUP") if t == 5 else (4000, "OHH") if t == 2 else r
                              for t, r in enumerate(INT20)],
                             {(NORMAL, 11): (3300, "ZZZ"), (NORMAL, 5): (4000, "DUP"),
                              (HARD, 2): (4000, "OHH")}),
}
assert 6 in CAT.NEW_LAYOUTS and not {2, 4, 5, 11} & set(CAT.NEW_LAYOUTS)
assert S[HARD][0][0] > 2900 and S[4][3][0] < 2400 and S[NORMAL][6][0] > 2300 and S[NORMAL][4][0] < 3000 \
    and S[NORMAL][11][0] > 3300 \
    and S[NORMAL][5][0] > 4000 and S[HARD][2][0] > 4000, "the cases no longer straddle the seeds"


def power_on_to_drivers(s: Session):
    g = s.g
    g.pass_intro()
    s.m.advance(90)
    g.tap("start")
    g.wait_scene(D.SCENE_MENU)
    assert s.u8("US_PAGE") == play.MP_FILE


@pytest.mark.parametrize("case", list(CASES))
def test_an_old_battery_migrates_to_the_level_tables(base_career, case):
    """Power on an int25 cartridge (careers, the old single table, no
    per-level block): work RAM's tables are every level's seeds with the old
    table's player records moved by the owner's rules; nothing was written to
    cartridge RAM from power-on to DRIVERS (the write counters), the careers
    byte for byte; the tables are marked to be saved. The next save (HOME's
    SAVE) writes exactly them, stamped, to the per-level block, the old
    table and the careers as they were; and a power cycle then believes the
    new block (nothing to save)."""
    careers, old, changes = CASES[case]
    raw = battery(base_career, careers, old_block(old))
    want = expect(changes)
    la, ra, sa = (sym(n)["start"] for n in ("ES_S_FGT_LREC_RAM", "ES_S_FGT_REC_RAM", "ES_S_FGT_SAVE_RAM"))
    with Session(battery=raw) as s:
        w0 = s.battery_writes()
        power_on_to_drivers(s)
        s.assert_no_battery_writes(w0, "power-on to DRIVERS")
        assert s.battery_bytes() == raw
        rec = s.m.read_bytes(W, s.at("US_REC"), LR_SIZE)
        got = tables(rec)
        diff = [(lv, t, got[lv][t], want[lv][t]) for lv in range(NL) for t in range(NT) if got[lv][t] != want[lv][t]]
        assert not diff, f"{case}: (level, layout, got, want) {diff}"
        assert s.u8("US_REC_DIRTY") != 0, "the migrated tables are not marked for the next save"
        s.g.pick_driver(0)
        s.g.home_pick(play.HOME_SAVE)
        bat = s.battery_bytes()
        assert bat[la:la + LR_SIZE] == s.m.read_bytes(W, s.at("US_REC"), LR_SIZE) and believed(bat[la:la + LR_SIZE])
        assert tables(bat[la:la + LR_SIZE]) == want
        assert bat[ra:ra + CR_SIZE] == raw[ra:ra + CR_SIZE], "the save wrote the old table"
        assert bat[sa:sa + 3 * SV_SIZE] == raw[sa:sa + 3 * SV_SIZE], "the careers changed"
        assert s.u8("US_REC_DIRTY") == 0
        saved = bat
    with Session(battery="keep") as s:
        w0 = s.battery_writes()
        power_on_to_drivers(s)
        s.assert_no_battery_writes(w0, "the second power-on")
        assert tables(s.m.read_bytes(W, s.at("US_REC"), LR_SIZE)) == want and s.u8("US_REC_DIRTY") == 0
        assert s.battery_bytes() == saved


def test_a_valid_level_block_is_kept_and_a_corrupt_one_rebuilt_from_the_old_table(base_career):
    """Case (b)'s cartridge after its first save holds both blocks. A record
    then written into the per-level block (stamped by its rule) is believed
    over the old table at power-on (kept, nothing to save, nothing
    migrated); the same block with one byte broken fails its check, and the
    tables are rebuilt from the seeds and the old table again — case (b)'s
    tables — with nothing written at power-on and the careers untouched."""
    careers, old, changes = CASES["b-two-players-two-levels"]
    raw = bytearray(battery(base_career, careers, old_block(old)))
    la = sym("ES_S_FGT_LREC_RAM")["start"]
    blk = bytearray(LR_SIZE)
    for lv, row in enumerate(expect(changes)):
        for t, (ticks, who) in enumerate(row):
            struct.pack_into("<H", blk, LR_TAB + lv * LR_LEVEL + t * CR_REC, ticks)
            blk[LR_TAB + lv * LR_LEVEL + t * CR_REC + 2:LR_TAB + lv * LR_LEVEL + t * CR_REC + 5] = who.encode()
    at = LR_TAB + 7 * LR_LEVEL + 5 * CR_REC                  # MAX 6X, GRAND CIRCUIT: a player's
    struct.pack_into("<H", blk, at, 2000)
    blk[at + 2:at + 5] = b"KEP"
    struct.pack_into("<H", blk, 0, LMAGIC)
    struct.pack_into("<H", blk, LR_SUM, (LMAGIC + sum(words(bytes(blk))[LR_TAB // 2:])) & 0xFFFF)
    assert believed(bytes(blk))
    raw[la:la + LR_SIZE] = blk
    kept = expect({**changes, (7, 5): (2000, "KEP")})
    with Session(battery=bytes(raw)) as s:
        w0 = s.battery_writes()
        power_on_to_drivers(s)
        s.assert_no_battery_writes(w0, "power-on (a good block)")
        assert tables(s.m.read_bytes(W, s.at("US_REC"), LR_SIZE)) == kept
        assert s.m.read_bytes(W, s.at("US_REC"), LR_SIZE) == bytes(blk)
        assert s.u8("US_REC_DIRTY") == 0
    raw[la + LR_TAB + 3 * LR_LEVEL] ^= 0x40                  # one bit of MAX 2X's SUNSET BAY
    with Session(battery=bytes(raw)) as s:
        w0 = s.battery_writes()
        power_on_to_drivers(s)
        s.assert_no_battery_writes(w0, "power-on (a broken block)")
        assert s.battery_bytes() == bytes(raw)
        assert tables(s.m.read_bytes(W, s.at("US_REC"), LR_SIZE)) == expect(changes)
        assert s.u8("US_REC_DIRTY") != 0


def test_a_virgin_battery_holds_every_levels_seeds():
    """Noise in cartridge RAM (no block of either format): every level's
    seeds, written by the first save (a new career) under the block's rule."""
    with Session() as s:
        s.g.boot_to_home(name="NEW")
        la = s.at("ES_S_FGT_LREC_RAM")
        blk = s.battery_bytes()[la:la + LR_SIZE]
        assert believed(blk) and tables(blk) == seed_tables()
        assert s.m.read_bytes(W, s.at("US_REC"), LR_SIZE) == blk
