#!/usr/bin/env python3
"""rec_seeds.py — every difficulty level's first course records, worked out from the design data.

    python3 tools/fgt/rec_seeds.py ASSETS_DIR INC_DIR      # writes INC_DIR/fgt_records.inc
    python3 tools/fgt/rec_seeds.py --show                   # prints the seeds and where each came from

(int26) Each difficulty level has its own course-record table (docs/fgt/design.md
§3 "Lap times and records"): NORMAL, HARD, MAX, MAX 2X .. MAX 9X — eleven
tables of twelve layouts. A new cartridge's tables are not empty: each
record is "set by" the leading car of that level's field on that layout, so
the time to beat is the quickest car the player races there. It is not a
number typed in.

How a seed is made (the owner: "Are we able to just run the cars at each
difficulty level and measure what their lap times are?"):

- The field: the event held on the layout, its NORMAL field on NORMAL
  (gen_game_data.py EVENTS) and its HARD field on HARD and every MAX level
  (HARD_FIELDS; every MAX level is HARD's field, faster: design.md §1.2).
- Each rival's numbers on that level, exactly as the race's arm resolves them
  (fgtr_stats + fgt_maxlv.asm): on MAX nX its corner paces and top speed
  x (1 + p) (the top speed held at FGT_LV_SPD_MAX), its pull x (1 + p)^2 on
  the stretched acceleration row (US_LVSRC), the followers' braking
  FGT_LN_DECEL x (1 + p)^2 (US_LNDEC); each x (1 + p) is x + floor(x n / 10).
  `rival_car` below is that arithmetic; tests/test_forge_gt_max_modes.py
  reads the same numbers back from a race on the console.
- Its flying lap alone on its grid place's line: tools/fgt/lines_model.py
  (field_design.LINE_BY_CAR), the second lap of `predict`.
- The record: the quickest of those laps in the field, MINUS QUICK_ERR.

Why minus QUICK_ERR, and no margin. The course-records measurement of
2026-12-06 (72 races on the int25 ROM, driven on the pad) found the rivals
lap at their modelled time: 287 of 313 un-eased laps within 0.1 %, slower
than the model in traffic, and never more than 3 ticks QUICKER than it. A
seed at the model's own lap could therefore be beaten by a rival by up to 3
ticks; a seed 3 ticks under it cannot be, so no rival's real lap is ever
under its level's record. The player beats it only by out-lapping the
fastest car — an equal lap is not a record (fgsv_laps_far). The model's
laps are whole race ticks, so the "round down" the owner asked for is exact
already: nothing is rounded up. The old +1 % (MARGIN) is gone: it put the
leader under the record and a player finishing 2nd behind it set one.

The record's holder is that rival's driver: the first three letters of the
driver's name (gen_game_data.py DRIVERS — invented words, no person's name).

Also emitted: PAST_SEEDS, every seed an earlier build shipped in the 76-byte
single-table format (int20 .. int25), so the power-on migration
(fgsv_rec_boot_far) can tell a shipped seed from a record a player set.

Only the seeds are generated. The tables the game keeps are in battery RAM
(engine/features/fgt_save/fgt_save.asm); a cartridge whose per-level block
fails its check is seeded from these (and an older single table migrated).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import gen_game_data as C  # noqa: E402
import field_design as FD  # noqa: E402
import gearing  # noqa: E402
import lines_model as LM  # noqa: E402

QUICK_ERR = 3            # ticks: the most a rival was ever measured quicker than the model
TICKS = 60               # a race tick is 1/60 s on either console (design.md §4)
REC_MAX_TICKS = 10 * 60 * TICKS - 1     # the clock holds at 9'59"59 (fgt_race.asm fgtr_rules)
N_LEVELS = len(C.LEVEL_NAMES)           # NORMAL, HARD, MAX, MAX 2X .. MAX 9X


def _spd_max() -> int:
    """fgt_maxlv.asm FGT_LV_SPD_MAX = FGT_BANDS * 64 - 1, read from the source."""
    src = (ROOT / "engine/features/fgt_race/fgt_maxlv.asm").read_text()
    assert re.search(r"^FGT_LV_SPD_MAX = FGT_BANDS \* 64 - 1", src, re.M), \
        "rec_seeds: fgt_maxlv.asm's top-speed hold changed — update _spd_max"
    return C.BANDS * 64 - 1                 # (FGT_BANDS: gen_game_data.py BANDS)


SPD_MAX = _spd_max()

# Every course-record seed a build shipped in the 76-byte, one-table format
# (int20 .. int25: the same magic word, FGT_SAVE_VERSION 4), per layout:
# (ticks, initials). From records/scan_seeds.py over every build delivered.
# int19 and earlier kept six records in 40 bytes: their block fails the
# 76-byte checksum and is simply reseeded.
PAST_SEEDS = {
    0: [(3010, "CLU")],
    1: [(4042, "BRA"), (4065, "SMO")],           # int22 moved PINE RIDGE
    2: [(3908, "BLI")],
    3: [(2457, "CLU")],
    4: [(2911, "VET")],
    5: [(4107, "VET")],
    6: [(2390, "MAN")],                         # (SUNSET BAY's revisit: RUNWAY 27 now)
    7: [(3150, "STA"), (3128, "ACE")],           # int22 moved PINE RIDGE REVISIT
    8: [(3767, "DEM")],
    9: [(2173, "VET"), (2161, "FUR")],           # int21 moved RED MESA REVISIT
    10: [(2507, "DEM")],
    11: [(3580, "MAN")],
}


def lv_mul(x: int, level: int) -> int:
    """fgt_maxlv.asm fgtr_lv_mul: x (1 + p), rounded down (x on NORMAL, HARD)."""
    return x + x * C.level_n(level) // 10


def rival_car(model: int, tune: int, driver: int, level: int, track: int | None = None) -> dict:
    """A rival's pace numbers as the race's arm resolves them on `level`:
    VMAX, ACCROW (32 words), AISPD, AISPDD, AITOP (field_design.Tables.car
    on NORMAL / HARD; fgt_maxlv.asm's scaling on MAX nX)."""
    T = FD.tables()
    acc, top, grip, _brk, _hnd = FD.rival_levels(model, tune)
    cb = C.gear_combo(model, 0, 0, top)
    vmax = min(SPD_MAX, lv_mul(cb.vmax88, level))
    # (new tracks) the layout's road profile, after the level's scaling as
    # the arm applies them (fgtr_lv_car twice, then fgtr_stats' eighths)
    prof = C.track_profile(track)
    pw = C.profile_words(prof)
    a0 = lv_mul(lv_mul(C.a0_u16(acc), level), level)
    if pw["PULL"] != 8:
        a0 = (a0 >> 3) * pw["PULL"]
    row = gearing.row(cb.G, a0, cap=pw["CAP"])
    if level >= C.LEVEL_MAX:
        k = 10 + C.level_n(level)
        row = [row[(20 * b + 10) // (2 * k)] for b in range(32)]
    aispd = min(255, lv_mul(T.u16(T.off["AISPD" + C.profile_key(prof)] + 2 * grip) >> 1, level))
    aispdd = min(255, lv_mul(T.u16(T.off["AISPDD"] + 2 * grip) >> 1, level))
    _n, corner, share = C.DRIVERS[driver]
    cbyte, tb = int(round(corner * 128)), min(255, int(round(share * 256)))
    out = {"VMAX": vmax, "ACCROW": tuple(row),
           "AISPD": min(255, (cbyte * aispd) >> 7), "AISPDD": min(255, (cbyte * aispdd) >> 7),
           "AITOP": ((tb * (vmax & 255)) >> 8) + tb * (vmax >> 8)}
    if level < C.LEVEL_MAX:                 # the same as the catalogue's own on NORMAL / HARD
        assert out == T.car(model, tune, driver, track), (model, tune, driver, level)
    return out


def field_of(event: int, level: int):
    return C.EVENTS[event][5] if level == 0 else C.HARD_FIELDS[event]


def level_laps(track: int, level: int):
    """(ticks, event, rival slot, (model, tune, paint, driver)) for every rival
    of the field held on this layout at `level`: its flying lap alone on its
    grid place's line, with the level's braking (US_LNDEC)."""
    out = []
    old = LM.DECEL
    LM.DECEL = lv_mul(lv_mul(old, level), level)
    try:
        for e, ev in enumerate(C.EVENTS):
            if ev[1] != track:
                continue
            for k, r in enumerate(field_of(e, level)):
                m, tune, _paint, drv = r
                car = rival_car(m, tune, drv, level, track)
                laps = LM.predict(FD.data().track(track), car["AISPD"], car["AITOP"],
                                  car["ACCROW"], FD.LINE_BY_CAR[k + 1], laps=2,
                                  aispdd=car["AISPDD"])
                out.append((laps[1], e, k, r))
    finally:
        LM.DECEL = old
    return out


def seeds():
    """[level][layout] = (ticks, initials, how), layouts in layout order
    (the six circuits' first visits, then their revisits)."""
    tabs = []
    for level in range(N_LEVELS):
        row = []
        for track in range(C.N_LAYOUTS):
            laps = level_laps(track, level)
            assert laps, f"rec_seeds: no event is held on layout {track}"
            ticks, e, k, (m, tune, _p, drv) = min(laps)
            seed = max(1, min(REC_MAX_TICKS, ticks - QUICK_ERR))
            who = C.DRIVERS[drv][0][:3]
            assert len(who) == 3 and who.isalpha() and who.isupper(), who
            how = (f"{C.LEVEL_NAMES[level]} {C.TRACK_NAMES[track]}: {C.EVENTS[e][0]} rival {k + 1} "
                   f"({C.CARS[m][0]} tune {tune}, {C.DRIVERS[drv][0]}) laps {ticks} ticks; "
                   f"-{QUICK_ERR} -> {seed}")
            row.append((seed, who, how))
        tabs.append(row)
    return tabs


def fmt(t: int) -> str:
    return f"{t // 3600}'{t // 60 % 60:02d}\"{t % 60 * 5 // 3:02d}"


def inc_text() -> str:
    L = ["; GENERATED by tools/fgt/rec_seeds.py — do not edit. (int26) Each difficulty",
         "; level's first course records: per level, per layout, the quickest flying",
         "; lap a rival of that level's field there is modelled to run (the rivals",
         f"; lap at the model's time, never more than {QUICK_ERR} ticks quicker: so",
         f"; -{QUICK_ERR}), in race ticks (1/60 s), and that rival's driver as the holder.",
         f"FGT_REC_SEEDS = {C.N_LAYOUTS}",
         f"FGT_REC_LEVELS = {N_LEVELS}",
         f"FGT_REC_MAX_LAPS = {max(e[2] for e in C.EVENTS)}   ; the most laps an event has",
         ".macro FGT_REC_SEED_DATA",
         "fgt_rec_seed:                           ; [level][layout]: time.w, initials (3), 0"]
    for level, row in enumerate(seeds()):
        L.append(f"    ; {C.LEVEL_NAMES[level]}")
        for seed, who, how in row:
            L.append(f'    .word {seed}')
            L.append(f'    .byte "{who}", 0          ; {how}')
    # (new tracks) a layout that is a new circuit now takes nothing from the
    # old one-table block (fgt_save.asm fgsv_rec_migrate skips it: a record
    # there is the old revisit's), so its shipped seeds are not listed
    past = [(t, ticks, who) for t in sorted(PAST_SEEDS) for ticks, who in PAST_SEEDS[t]
            if t not in C.NEW_LAYOUTS]
    L.append("; every seed an earlier one-table build shipped (int20 .. int25): a record")
    L.append("; in an old block that is one of these was never set by a player")
    L.append("fgt_rec_past:                           ; time.w, initials (3), layout")
    for t, ticks, who in past:
        L.append(f'    .word {ticks}')
        L.append(f'    .byte "{who}", {t}')
    L.append(".endmacro")
    L.append(f"FGT_REC_PAST_N = {len(past)}")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("assets", nargs="?", type=Path)
    ap.add_argument("inc", nargs="?", type=Path)
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    if a.assets:
        FD._DATA = LM.Data(a.assets, LM.inc_for(a.assets))
        FD._TAB = FD.Tables(a.assets)
    if a.show or not a.inc:
        for row in seeds():
            for seed, who, how in row:
                print(f"{who} {fmt(seed)}  {how}")
        return 0
    a.inc.mkdir(parents=True, exist_ok=True)
    (a.inc / "fgt_records.inc").write_text(inc_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
