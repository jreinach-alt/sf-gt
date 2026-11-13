#!/usr/bin/env python3
"""gen_game_data.py — SUPERFORGE GT: the game's numbers.

The driving model's lookup tables and the career's catalogue (cars, parts,
events), from one readable source. The engine never computes a handling
number at run time: a car's five STAT LEVELS (0..15 each) select rows of the
tables below, and tuning parts add levels.

THE FIVE STATS
    ACC    engine power to weight: the acceleration curve's height
    TOP    gearing and aero drag: the speed the curve reaches zero at
    GRIP   tyres (and downforce): lateral acceleration before the car slides
    BRK    brakes: deceleration
    HND    suspension and weight: how fast the nose turns, and how far it may
           lead the direction of travel before the slide is caught

THE MODEL (per car, per frame; speeds in texels/frame, 1 texel = 0.234 m)
    band   = min(speed / 0.5, 15)
    accel  = ACCTOP[acc][top][band]         throttle held
    turn   = STEER[hnd][band]               heading rate, steering held
    grip   = GRIP[grip][band]               the most the DIRECTION OF TRAVEL
                                            may turn this frame: a_lat / v
    When the heading leads the direction of travel by more than `grip`, the
    car slides: the travel direction turns at `grip`, the excess is slip, slip
    scrubs speed, and the heading is held within SLIP_MAX of the travel
    direction. That one rule is understeer, oversteer-on-entry and the reason
    tyres matter more than power on a twisty track.

OUTPUT
    fgt_stats.bin   the tables, in the order of the OFF_* equates
    fgt_game.inc    ca65 equates + the catalogue as data macros' source
    fgt_game_strings.inc   the catalogue's text, as ca65 .asciiz tables

Usage: gen_game_data.py OUTDIR INCDIR
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

LEVELS = 16
BANDS = 16
# TICK: ok — per race tick, and a race tick is 1/60 s on either console (game/forge_gt/scenes/race.asm)
BAND_W = 0.5                       # texels/frame per speed band
HEAD = 65536.0 / (2.0 * math.pi)   # heading units per radian

# --- the model's constants ---------------------------------------------------
def vmax(top: int) -> float:            # texels/frame; x60 = km/h on the HUD
    return 3.0 + 0.215 * top


def accel0(acc: int) -> float:          # texels/frame^2 at a standstill
    return 0.0105 + 0.0021 * acc


def a_lat(grip: int) -> float:          # texels/frame^2 of lateral grip
    return 0.030 + 0.0022 * grip


def brake(brk: int) -> float:
    return 0.045 + 0.0030 * brk


def steer(hnd: int, v: float) -> float:  # radians/frame of heading
    base = 0.026 + 0.0012 * hnd
    return base * min(1.0, v / 0.6) / (1.0 + 0.22 * v)


# TICK: ok — per race tick, and a race tick is 1/60 s on either console (game/forge_gt/scenes/race.asm)
COAST = 0.0045                 # texels/frame^2, throttle released
SLIP_MAX_DEG = 28.0            # the heading may lead the travel direction by this
                               # in a SLIDE: on the brake, or off the road
# On the road and off the brake, steering alone cannot start a slide: the nose
# may lead the tyres by SLIP_HOLD and no more (the owner's play-test: with the
# full 28 degrees on offer to the d-pad, every car slid as soon as left or
# right was HELD above about 100 km/h, and a full slide cost ten times what
# the engine could give back). A held d-pad is now an arc at the tyres' limit.
SLIP_HOLD_DEG = 4.0            # the nose's lead under steering alone
SLIP_FREE_DEG = 3.0            # slip the tyres take without scrubbing speed
# TICK: ok — per race tick, and a race tick is 1/60 s on either console (game/forge_gt/scenes/race.asm)
SLIP_BACK_DEG = 1.5            # per tick: how fast a slide comes back to the
                               # held angle once the brake is released
GRASS_CAP, GRASS_DRAG = 2.2, 0.020
SAND_CAP, SAND_DRAG = 1.4, 0.040
AI_PACE = 0.94                 # a rival takes a corner at this share of the
                               # speed its tyres would allow: the margin a
                               # player's better line and later braking win
REF_A_LAT = 0.060              # the lateral grip the racing line's advised
                               # speeds were computed for (the track
                               # pipeline's A_LAT, tools/fgt/trackgeom.py)


def u16(v: float) -> bytes:
    return max(0, min(65535, int(round(v)))).to_bytes(2, "little")


def tables() -> tuple[bytes, dict]:
    out = bytearray()
    off = {}
    # ACCTOP[acc][top][band]: u16, 1/65536 texel/frame^2
    off["ACCTOP"] = len(out)
    for acc in range(LEVELS):
        for top in range(LEVELS):
            vm = vmax(top)
            for b in range(BANDS):
                v = (b + 0.5) * BAND_W
                r = min(v / vm, 1.0)
                a = accel0(acc) * (1.0 - r * r) if v < vm else 0.0
                # a band that BEGINS below the top speed still pulls: without
                # this floor a top speed inside a band's upper half was never
                # reached (the band's centre is past it), so two neighbouring
                # TOP levels drove alike and a gearing part could do nothing
                if b * BAND_W < vm:
                    a = max(a, 0.10 * accel0(acc))
                # a launch that is not instant: first band is traction-limited
                if b == 0:
                    a = min(a, 0.022)
                out += u16(a * 65536.0)
    off["GRIP"] = len(out)
    for g in range(LEVELS):
        for b in range(BANDS):
            v = max((b + 0.5) * BAND_W, 0.5)
            out += u16(a_lat(g) / v * HEAD)
    off["STEER"] = len(out)
    for h in range(LEVELS):
        for b in range(BANDS):
            out += u16(steer(h, (b + 0.5) * BAND_W) * HEAD)
    off["VMAX"] = len(out)
    for t in range(LEVELS):
        out += u16(vmax(t) * 256.0)
    off["BRAKE"] = len(out)
    for k in range(LEVELS):
        out += u16(brake(k) * 65536.0)
    # AISPD[grip]: the racing line's advised speed (for REF_GRIP) scaled to
    # this grip level, as an 8.8 multiplier
    off["AISPD"] = len(out)
    for g in range(LEVELS):
        out += u16(AI_PACE * math.sqrt(a_lat(g) / REF_A_LAT) * 256.0)
    return bytes(out), off


# --- the catalogue -----------------------------------------------------------
# name, class, hp, kg, drive, price, (acc, top, grip, brk, hnd)
CARS = [
    ("PICO 13",     "C", 78,  810,  "FF", 6500,   (2, 1, 3, 3, 5)),
    ("SPARRA RS",   "C", 116, 890,  "FR", 9800,   (3, 2, 4, 4, 7)),
    ("HALCYON C",   "B", 168, 1180, "FR", 18500,  (4, 4, 5, 5, 6)),
    ("BISON V8",    "B", 305, 1560, "FR", 24000,  (6, 6, 4, 4, 3)),
    ("GLACIER X4",  "B", 228, 1320, "4WD", 29500, (6, 4, 7, 6, 6)),
    ("MERIDIAN GT", "A", 296, 1210, "MR", 46000,  (7, 7, 8, 7, 8)),
    ("NOVALUX S",   "A", 420, 1390, "MR", 88000,  (9, 9, 9, 8, 8)),
    ("AEGIR LM",    "S", 560, 920,  "MR", 250000, (11, 10, 12, 11, 10)),
]

# name, category, price, (acc, top, grip, brk, hnd), hp, kg, needs (part index or -1)
PARTS = [
    ("SPORT ECU",        "ENGINE",  1200,  (1, 0, 0, 0, 0),  12,    0, -1),
    ("PORT + POLISH",    "ENGINE",  3800,  (1, 1, 0, 0, 0),  24,    0, 0),
    ("RACE CAMS",        "ENGINE",  8500,  (2, 1, 0, 0, 0),  45,    0, 1),
    ("TURBO KIT",        "TURBO",   6400,  (2, 1, 0, 0, 0),  58,   18, -1),
    ("BIG TURBO",        "TURBO",   14500, (2, 2, 0, 0, -1), 96,   12, 3),
    ("SPORT EXHAUST",    "EXHAUST", 900,   (0, 1, 0, 0, 0),   8,   -6, -1),
    ("RACE EXHAUST",     "EXHAUST", 2600,  (1, 1, 0, 0, 0),  17,  -11, 5),
    ("CLOSE GEARBOX",    "GEARBOX", 3200,  (1, 0, 0, 0, 0),   0,    0, -1),
    ("RACE GEARBOX",     "GEARBOX", 7800,  (1, 1, 0, 0, 0),   0,   -8, 7),
    ("SPORT TYRES",      "TYRES",   1500,  (0, 0, 2, 1, 0),   0,    0, -1),
    ("SEMI SLICKS",      "TYRES",   4200,  (0, 0, 2, 1, 1),   0,    0, 9),
    ("RACING SLICKS",    "TYRES",   9600,  (0, 0, 3, 1, 1),   0,    0, 10),
    ("SPORT SPRINGS",    "SUSPENSION", 1800, (0, 0, 1, 0, 2), 0,    0, -1),
    ("RACE COILOVERS",   "SUSPENSION", 5600, (0, 0, 1, 0, 3), 0,   -9, 12),
    ("SPORT BRAKES",     "BRAKES",  1400,  (0, 0, 0, 2, 0),   0,    0, -1),
    ("RACE BRAKES",      "BRAKES",  4800,  (0, 0, 0, 3, 0),   0,   -6, 14),
    ("WEIGHT STAGE 1",   "WEIGHT",  1000,  (1, 0, 0, 0, 1),   0,  -55, -1),
    ("WEIGHT STAGE 2",   "WEIGHT",  4500,  (1, 0, 0, 1, 1),   0,  -90, 16),
    ("WEIGHT STAGE 3",   "WEIGHT",  12000, (1, 0, 1, 0, 1),   0, -120, 17),
    ("AERO KIT",         "AERO",    3600,  (0, -1, 2, 0, 1),  0,   14, -1),
]
CATEGORIES = ["ENGINE", "TURBO", "EXHAUST", "GEARBOX", "TYRES", "SUSPENSION",
              "BRAKES", "WEIGHT", "AERO"]

# name, track, laps, class allowed ("" = any), prize for 1st..6th,
# rivals: (model, tune 0..3, paint) x 5
EVENTS = [
    ("ROOKIE CUP 1",   0, 2, "",  (1500, 900, 600, 400, 250, 150),
     [(0, 0, 1), (0, 0, 3), (1, 0, 2), (0, 0, 4), (0, 0, 6)]),
    ("ROOKIE CUP 2",   1, 2, "",  (1800, 1100, 700, 450, 300, 150),
     [(0, 1, 5), (1, 0, 3), (1, 0, 1), (0, 0, 7), (0, 0, 2)]),
    ("ROOKIE CUP 3",   4, 3, "",  (2400, 1400, 900, 600, 350, 200),
     [(1, 1, 4), (1, 0, 6), (0, 1, 2), (2, 0, 1), (0, 1, 3)]),
    ("STREET CUP 1",  2, 3, "",  (4000, 2400, 1500, 900, 500, 300),
     [(2, 0, 2), (2, 1, 5), (3, 0, 0), (1, 2, 3), (4, 0, 4)]),
    ("STREET CUP 2",  3, 3, "",  (4800, 2800, 1700, 1000, 600, 300),
     [(3, 1, 6), (4, 0, 1), (2, 1, 3), (3, 0, 7), (2, 2, 2)]),
    ("STREET CUP 3",  5, 3, "",  (6000, 3500, 2100, 1200, 700, 400),
     [(4, 1, 5), (3, 1, 0), (4, 0, 4), (2, 2, 1), (5, 0, 3)]),
    ("PRO TROPHY 1",    0, 4, "",  (9000, 5200, 3100, 1800, 1000, 500),
     [(5, 0, 1), (4, 2, 2), (5, 1, 6), (3, 2, 4), (4, 1, 7)]),
    ("PRO TROPHY 2",    4, 4, "",  (11000, 6400, 3800, 2200, 1200, 600),
     [(5, 1, 3), (6, 0, 0), (5, 0, 5), (4, 2, 2), (5, 2, 4)]),
    ("PRO TROPHY 3",    2, 4, "",  (13500, 7800, 4600, 2700, 1500, 700),
     [(6, 0, 6), (5, 2, 1), (6, 1, 2), (5, 1, 7), (4, 3, 3)]),
    ("WORLD GP 1",  3, 5, "",  (22000, 12500, 7500, 4200, 2300, 1000),
     [(6, 1, 4), (6, 2, 5), (7, 0, 0), (5, 3, 1), (6, 1, 3)]),
    ("WORLD GP 2",  1, 5, "",  (26000, 15000, 9000, 5000, 2700, 1200),
     [(7, 0, 2), (6, 2, 6), (7, 1, 1), (6, 3, 7), (6, 2, 4)]),
    ("GRAND FINAL",    5, 6, "",  (60000, 34000, 20000, 11000, 6000, 2500),
     [(7, 1, 5), (7, 2, 0), (6, 3, 2), (7, 1, 3), (7, 0, 6)]),
]
TRACK_NAMES = ["SUNSET BAY", "PINE RIDGE", "NEON HARBOR", "RED MESA",
               "SAKURA RING", "GRAND CIRCUIT"]
START_CREDITS = 12000
SELL_PERCENT = 60
# what one tune step adds to a rival: (acc, top, grip, brk, hnd)
RIVAL_TUNE = (1, 1, 1, 1, 1)


def bcd4(n: int) -> str:
    """A number as four BCD bytes, low byte first (the engine keeps credits
    and prices in BCD and adds them in decimal mode)."""
    s = f"{n:08d}"
    return ", ".join(f"${s[i:i + 2]}" for i in (6, 4, 2, 0))


def game_inc(off: dict) -> str:
    L = ["; GENERATED by tools/fgt/gen_game_data.py — do not edit.",
         "FGT_GAME_FORMAT = 1",
         f"FGT_LEVELS = {LEVELS}", f"FGT_BANDS = {BANDS}"]
    for k, v in off.items():
        L.append(f"FGT_OFF_{k} = {v}")
    L += [f"FGT_COAST = {int(round(COAST * 65536))}",
          f"FGT_SLIP_MAX = {int(round(SLIP_MAX_DEG / 360.0 * 65536))}",
          f"FGT_SLIP_HOLD = {int(round(SLIP_HOLD_DEG / 360.0 * 65536))}",
          f"FGT_SLIP_FREE = {int(round(SLIP_FREE_DEG / 360.0 * 65536))}",
          f"FGT_SLIP_BACK = {int(round(SLIP_BACK_DEG / 360.0 * 65536))}",
          f"FGT_GRASS_CAP = {int(round(GRASS_CAP * 256))}",
          f"FGT_GRASS_DRAG = {int(round(GRASS_DRAG * 256))}",
          f"FGT_SAND_CAP = {int(round(SAND_CAP * 256))}",
          f"FGT_SAND_DRAG = {int(round(SAND_DRAG * 256))}",
          f"FGT_N_CAR_MODELS = {len(CARS)}", f"FGT_N_PARTS = {len(PARTS)}",
          f"FGT_N_EVENTS = {len(EVENTS)}", f"FGT_N_CATEGORIES = {len(CATEGORIES)}",
          f"FGT_SELL_PERCENT = {SELL_PERCENT}",
          f"FGT_CAR_REC = 16", f"FGT_PART_REC = 16", f"FGT_EVENT_REC = 48",
          "",
          "; --- the catalogue, emitted by the FGT_GAME_DATA macro at ONE site ---",
          ".macro FGT_GAME_DATA",
          "fgt_start_credits:",
          f"    .byte {bcd4(START_CREDITS)}",
          "; cars: acc, top, grip, brk, hnd, class, drive, pad; hp.w; kg.w; price (4 BCD)",
          "fgt_car_tab:"]
    drives = {"FF": 0, "FR": 1, "MR": 2, "4WD": 3}
    for name, cls, hp, kg, drv, price, st in CARS:
        L.append(f"    .byte {st[0]}, {st[1]}, {st[2]}, {st[3]}, {st[4]}, "
                 f"'{cls}', {drives[drv]}, 0   ; {name}")
        L.append(f"    .word {hp}, {kg}")
        L.append(f"    .byte {bcd4(price)}")
    L.append("; what the dealer pays for a car: SELL_PERCENT of its price (4 BCD)")
    L.append("fgt_sell_tab:")
    for name, _cls, _hp, _kg, _drv, price, _st in CARS:
        L.append(f"    .byte {bcd4(price * SELL_PERCENT // 100 // 10 * 10)}   ; {name}")
    L.append("; parts: acc, top, grip, brk, hnd (signed), category, needs, pad; "
             "hp.w (signed); kg.w (signed); price (4 BCD)")
    L.append("fgt_part_tab:")
    for name, cat, price, st, hp, kg, needs in PARTS:
        sb = ", ".join(str(v & 0xFF) for v in st)
        L.append(f"    .byte {sb}, {CATEGORIES.index(cat)}, {needs & 0xFF}, 0   ; {name}")
        L.append(f"    .word {hp & 0xFFFF}, {kg & 0xFFFF}")
        L.append(f"    .byte {bcd4(price)}")
    L.append("; events: track, laps, pad, pad; six prizes (4 BCD each); five "
             "rivals (model, tune, paint, pad)")
    L.append("fgt_event_tab:")
    for name, track, laps, _cls, prizes, rivals in EVENTS:
        L.append(f"    .byte {track}, {laps}, 0, 0   ; {name}")
        for p in prizes:
            L.append(f"    .byte {bcd4(p)}")
        for m, tune, paint in rivals:
            L.append(f"    .byte {m}, {tune}, {paint}, 0")
    L.append(".endmacro")
    return "\n".join(L) + "\n"


def strings_inc() -> str:
    L = ["; GENERATED by tools/fgt/gen_game_data.py — the catalogue's text.",
         ".macro FGT_GAME_STRINGS"]

    def table(label, names):
        L.append(f"{label}:")
        for i in range(len(names)):
            L.append(f"    .word .loword({label}_{i})")
        for i, n in enumerate(names):
            L.append(f'{label}_{i}: .asciiz "{n}"')

    table("fgt_car_names", [c[0] for c in CARS])
    table("fgt_part_names", [p[0] for p in PARTS])
    table("fgt_cat_names", CATEGORIES)
    table("fgt_event_names", [e[0] for e in EVENTS])
    table("fgt_drive_names", ["FF", "FR", "MR", "4WD"])
    table("fgt_track_names", TRACK_NAMES)
    table("fgt_home_names", ["RACE", "GARAGE", "DEALER", "TUNE SHOP", "SAVE"])
    L.append(".endmacro")
    return "\n".join(L) + "\n"


def main() -> int:
    out = Path(sys.argv[1])
    inc = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    inc.mkdir(parents=True, exist_ok=True)
    blob, off = tables()
    (out / "fgt_stats.bin").write_bytes(blob)
    (inc / "fgt_game.inc").write_text(game_inc(off))
    (inc / "fgt_game_strings.inc").write_text(strings_inc())
    print(f"game data: {len(blob)} B of tables, {len(CARS)} cars, "
          f"{len(PARTS)} parts, {len(EVENTS)} events")
    return 0


if __name__ == "__main__":
    sys.exit(main())
