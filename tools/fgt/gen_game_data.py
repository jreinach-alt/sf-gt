#!/usr/bin/env python3
"""gen_game_data.py — SUPERFORGE GT: the game's numbers.

The driving model's lookup tables and the career's catalogue (cars, parts,
events), from one readable source. The engine never computes a handling
number at run time: a car's five STAT LEVELS (0..15 each) select rows of the
tables below, and tuning parts add levels.

THE FIVE STATS
    ACC    engine power to weight: the acceleration curve's height
    TOP    gearing and aero drag: the speed the curve reaches zero at
    (and the curve's SHAPE is the car's own engine and gearbox: gearing.py)
    GRIP   tyres (and downforce): lateral acceleration before the car slides
    BRK    brakes: deceleration
    HND    suspension and weight: how fast the nose turns, and how far it may
           lead the direction of travel before the slide is caught

THE MODEL (per car, per frame; speeds in texels/frame, 1 texel = 0.234 m)
    band   = min(speed / 0.25, 31)
    accel  = row[band]                      throttle held: the car's own row,
                                            built once at the race's arm from
                                            its engine and gearbox (gearing.py:
                                            accel0(ACC) x G[model][gearbox]
                                            [final][TOP][band])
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

import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

LEVELS = 16
BANDS = 32                         # the kernel's speed bands (int9: 32 of a
                                   # quarter texel, so a gear change lands
                                   # within 15 km/h of where the box makes it)
# TICK: ok — per race tick, and a race tick is 1/60 s on either console (game/forge_gt/scenes/race.asm)
BAND_W = 0.25                      # texels/frame per speed band
COARSE = 2                         # grip and steering are still sampled on
                                   # half-texel bands: each value held over
                                   # two of the kernel's bands (int9 changed
                                   # how fine the acceleration is, nothing else)
HEAD = 65536.0 / (2.0 * math.pi)   # heading units per radian

# --- the model's constants ---------------------------------------------------
def vmax(top: int) -> float:            # texels/frame; x60 = km/h on the HUD
    return 3.0 + 0.215 * top


def accel0(acc: int) -> float:          # texels/frame^2 at a standstill
    return 0.0105 + 0.0021 * acc


def a_lat(grip: int) -> float:          # texels/frame^2 of lateral grip
    return 0.030 + 0.0022 * grip


def a_lat_dirt(grip: int) -> float:     # (int9) on DIRT: less grip, and each
    return 0.015 + 0.0028 * grip         # level worth ~1.3x what it is on tarmac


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
SLIP_FREE_DEG = 4.0            # slip the tyres take without scrubbing speed: ALL
                               # of the held angle. (It was three degrees at
                               # first, for "a faint scrub at the limit" — one
                               # 256th of a texel a tick, which is more than
                               # twice what a car pulls near its top speed: any
                               # long bend taken flat out bled speed.)
# TICK: ok — per race tick, and a race tick is 1/60 s on either console (game/forge_gt/scenes/race.asm)
SLIP_BACK_DEG = 1.5            # per tick: how fast a slide comes back to the
                               # held angle once the brake is released
# DIRT (int9; the art bible's surface code 7: a racing surface, part of the
# circuit, not run-off — no cap, no drag, not "off the road"): its own grip
# table (a_lat_dirt), the pull and the brakes at these shares (the kernel's
# arithmetic: a - a/4, b - (3b + 8)/16), and the nose may lead the tyres by
# SLIP_HOLD_DIRT under steering alone (the car drifts on its own), all of it
# taken without scrubbing speed, as on tarmac (SLIP_FREE = SLIP_HOLD there)
DIRT_PULL = 0.75
DIRT_BRAKE = 13.0 / 16.0
# TICK: ok — an angle, not a rate
SLIP_HOLD_DIRT_DEG = 10.0
SLIP_FREE_DIRT_DEG = 10.0
GRASS_CAP, GRASS_DRAG = 2.2, 0.020
SAND_CAP, SAND_DRAG = 1.4, 0.040
# HARD (an option, kept with the career): the player's car is held to less on
# the run-off — 96 and 60 km/h instead of 132 and 84 (design §1.2 "Difficulty")
GRASS_CAP_HARD, SAND_CAP_HARD = 1.6, 1.0
AI_PACE = 0.94                 # a rival takes a corner at this share of the
                               # speed its tyres would allow: the margin a
                               # player's better line and later braking win
REF_A_LAT = 0.060              # the lateral grip the racing line's advised
                               # speeds were computed for (the track
                               # pipeline's A_LAT, tools/fgt/trackgeom.py)
# (int9) the grip level the reference stands for, and what that level holds
# on dirt: the bake's dirt speeds are for it (tools/fgt/lines_bake.py)
REF_GRIP = (REF_A_LAT - 0.030) / 0.0022
REF_A_LAT_DIRT = 0.015 + 0.0028 * REF_GRIP

# --- road physics profiles (new tracks, docs/fgt/newtracks_spec.md D5) --------
# A LAYOUT has one (track_defs `physics`; tracks_convert layout_params
# FGT_TRACK<t>_PHYS), applied to every car at the race's arm in far code
# (fgt_race.asm fgtr_prof / fgtr_stats): which grip table the car's GRIP level
# picks its row from (and the rivals' pace row with it), the share of its pull
# and of its brakes it keeps (eighths, built into its acceleration row, the
# launch's traction cap and its brake word), and the slide model's four
# angles on the ROAD — how far the nose may lead the tyres under steering
# alone (hold), how much of that scrubs no speed (free), how fast a lead past
# the hold comes back (back, a tick), and what a slide may run to on the
# handbrake or the run-off (max). Tarmac is the game as it was: the same
# table, x 8/8, the same four angles.
#   cobble: the event's class car (GRIP 8) keeps 70 % of its tarmac grip and
#     a level is worth 8 % of that (tarmac: 4.6 %); the nose leads by 7
#     degrees.
#   ice: 37 % of the grip at GRIP 8, a level worth 11 % of it; half the pull,
#     three eighths of the brakes.
#     (The spec's draft tables were 0.019 + 0.0026 g and 0.008 + 0.0012 g.
#     Measured with them — a MERIDIAN GT's flying lap, stock and with RACE
#     COMPOUND, the sweep driver: RUNWAY 27 53.45 -> 52.00 (2.71 %), SEVEN
#     ARCHES 54.67 -> 53.10 (2.87 %: 1.06 times tarmac's), ICE MIRROR 46.97 ->
#     45.33 (3.49 %: 1.29 times) — against the owner's rule that tyres be
#     worth 1.3 times on cobble and twice on ice. The slopes below keep the
#     ice as it was at GRIP 8 and make the cobble plainly slipperier there.)
#     On ice the
#     nose leads the direction of travel by up to ICE_HOLD degrees for no
#     speed, and the direction of travel comes round only as fast as the ice
#     lets it. `back` is larger than any car's steering rate (1.92 degrees a
#     tick at the most, steer(15, 0.6)), so a held stick cannot wind the nose
#     past the hold: the car never spins. (The spec's draft had 0.5 a tick,
#     "comes back slowly" — but `back` is only what trims a lead PAST the
#     hold; under it a held stick adds steer - grip - back a tick without
#     end. What comes back slowly on ice is the direction of travel.)
PROFILES = ("tarmac", "cobble", "ice")
PROFILE = {
    "tarmac": dict(a_lat=(0.030, 0.0022), pull8=8, brake8=8,
                   hold=SLIP_HOLD_DEG, free=SLIP_FREE_DEG, back=SLIP_BACK_DEG, max=SLIP_MAX_DEG,
                   squeal=True, spray=None, rumble=0),
    "cobble": dict(a_lat=(0.0117, 0.0027), pull8=7, brake8=6,
                   hold=7.0, free=7.0, back=SLIP_BACK_DEG, max=SLIP_MAX_DEG,
                   squeal=True, spray=None, rumble=20),
    "ice":    dict(a_lat=(0.0025, 0.0019), pull8=4, brake8=3,
                   hold=45.0, free=45.0, back=2.5, max=45.0,
                   squeal=False, spray=10.0, rumble=0),
}
# ...and what the road sounds and looks like under the player's car:
#   squeal: the tyres squeal (and smoke) once the nose leads by SQUEAL_OVER
#     heading units more than the hold — never on ice;
#   spray: (ice) instead, a slide past this many degrees throws the smoke
#     sprite — white on that layout — and so does the snow shoulder (the
#     run-off's dust would be brown);
#   rumble: (cobble) the kerb's rumble, softly: once every this many race
#     ticks while the car is moving on the road (the kerb's own is every 10
#     frames). 0: a silent road.
SQUEAL_OVER = 180
NO_SQUEAL = 0xFFFF
assert PROFILE["tarmac"]["a_lat"] == (0.030, 0.0022)


def a_lat_p(profile, grip: float) -> float:
    """Lateral grip (texels a tick, a tick) of GRIP level `grip` on a road of
    this profile (its name or its index)."""
    a, b = PROFILE[PROFILES[profile] if isinstance(profile, int) else profile]["a_lat"]
    return a + b * grip


def ref_a_lat_p(profile) -> float:
    """What the lines' reference car holds on this profile: the bake's and the
    converter's advised speeds on such a layout are for it."""
    return a_lat_p(profile, REF_GRIP)


def track_profile(t) -> int:
    """The physics profile (an index into PROFILES) of layout `t` — None: 0."""
    if t is None:
        return 0
    return PROFILES.index(_TD.TRACKS[t].get("physics", "tarmac"))


def profile_key(profile) -> str:
    """The profile's suffix on its tables' names: GRIP / GRIPC / GRIPI."""
    i = profile if isinstance(profile, int) else PROFILES.index(profile)
    return "" if i == 0 else PROFILES[i][0].upper()


def deg16(deg: float) -> int:
    return int(round(deg / 360.0 * 65536))


def profile_words(profile) -> dict:
    """The profile's record as the kernel holds it (fgtr_prof copies it to
    low RAM at the arm): blob offsets come from tables()."""
    P = PROFILE[PROFILES[profile] if isinstance(profile, int) else profile]
    import gearing
    hold = deg16(P["hold"])
    squeal = hold + SQUEAL_OVER if P["squeal"] else NO_SQUEAL
    return dict(PULL=P["pull8"], BRAKE=P["brake8"], CAP=(gearing.LAUNCH_CAP * P["pull8"]) >> 3,
                HOLD=hold, HOLD1=hold + 1, BACK=deg16(P["back"]), FREE=deg16(P["free"]), MAX=deg16(P["max"]),
                SQUEAL=squeal, SMOKE=squeal if P["spray"] is None else deg16(P["spray"]),
                RUMBLE=P["rumble"],
                OFFFX=1 if P["spray"] is None else 0)    # fgt_fx.asm FX_DUST / FX_SMOKE off the road


def u16(v: float) -> bytes:
    return max(0, min(65535, int(round(v)))).to_bytes(2, "little")


# --- the acceleration: engine and gearbox (tools/fgt/gearing.py) ----------------
# A car's acceleration row is built once, at the race's arm, from
#   A0[acc]                       accel0 of its ACC level (u16, 1/65536)
#   GPTR[(model * 6 + slot * 3 + final) * 16 + top]
#                                 the offset in this blob of its combo record
#   a combo record (GC_REC bytes) G[32] the pull in 128ths of accel0, band by
#                                 band; SHIFT[4] the bands gears 2..5 begin at;
#                                 DIV[5] each gear's redline speed (8.8 / 16:
#                                 the rev needle's divisor); VMAX the top speed;
#                                 T160[16] / T100M[16] the time from rest to
#                                 160 km/h / 100 mph at each ACC level, in PAIRS of
#                                 race ticks (the tune shop's acceleration line:
#                                 sprint_units; up to 8.5 s)
# slot: 0 the car's own box, 1 its class's gearbox part fitted (gearbox_slot).
# A combo exists for every TOP level the car can have (stock .. ceiling: a
# rival's tune is held at the ceilings too); GPTR clamps any other to the
# nearest one.
GC_REC = 76
GC_SHIFT, GC_DIV, GC_VMAX, GC_T160, GC_T100M = 32, 36, 42, 44, 60
SPRINT_KMH = int(round(160 / 60 * 256))         # 160 km/h, 8.8 texels a tick
SPRINT_MPH = int(round(100 * 1.609344 / 60 * 256))  # 100 mph


def sprint_ticks(row, vmax88: int, target: int) -> int:
    """Race ticks from rest to `target` (8.8) on the throttle alone, as the
    kernel steps the speed (fgtr_speed: the row's pull plus the fraction
    carried, capped at the top speed); 510 if longer (or never)."""
    spd = spf = 0
    for t in range(510):
        if spd >= target:
            return t
        a = row[min(spd >> 6, BANDS - 1)] + spf
        spf = a & 255
        spd = min(spd + (a >> 8), vmax88)
    return 510


def sprint_units(row, vmax88: int, target: int) -> int:
    """sprint_ticks in the byte the ROM keeps: pairs of ticks, rounded up
    (a LONG final drive on a stock PICO 13 is past 255 ticks)."""
    return min(255, (sprint_ticks(row, vmax88, target) + 1) // 2)


N_FINALS = 3
GEAR_SLOTS = 2


def gear_slot(model: int, parts=()) -> int:
    """1 when a gearbox part the car's list carries is fitted, else 0."""
    ok = set(valid_parts(model))
    return int(any(p in ok and PARTS[p][1] == "GEARBOX" for p in parts))


def top_range(model: int) -> tuple:
    return CARS[model][6][1], ceilings(model)[1]


@functools.lru_cache(maxsize=None)
def gear_combo(model: int, slot: int, final: int, top: int):
    """The combo record's contents (gearing.Combo), TOP clamped to the car's
    range as GPTR clamps it."""
    import gearing
    lo, hi = top_range(model)
    top = max(lo, min(hi, top))
    car = CARS[model]
    return gearing.combo(car[0], car[1], car[6][0], slot, final, top, vmax, accel0, car[6][1])


def a0_u16(acc: int) -> int:
    return max(0, min(65535, int(round(accel0(max(0, min(LEVELS - 1, acc))) * 65536.0))))


def accel_row(model: int, acc: int, top: int, slot: int = 0, final: int = 0, profile=0) -> tuple:
    """(row, vmax): the car's 32-word acceleration row and its top speed
    (8.8), exactly as fgtr_stats builds them at the race's arm — on a layout
    of this physics profile (new tracks): accel0 and the launch's cap at the
    profile's eighths."""
    import gearing
    cb = gear_combo(model, slot, final, top)
    w = profile_words(profile)
    a0 = a0_u16(acc)
    if w["PULL"] != 8:
        a0 = (a0 >> 3) * w["PULL"]               # (the kernel's order: the shift first)
    return gearing.row(cb.G, a0, cap=w["CAP"]), cb.vmax88


def brake_word(brk: int, profile=0) -> int:
    """CAR_BRAKE: 8.8 a tick, at the profile's eighths (fgtr_stats)."""
    return ((int(brake(brk) * 65536.0 + 0.5) >> 8) * profile_words(profile)["BRAKE"]) >> 3


def tables() -> tuple[bytes, dict]:
    import gearing
    out = bytearray()
    off = {}
    off["GRIP"] = len(out)
    for g in range(LEVELS):
        for b in range(BANDS):
            v = max((b // COARSE + 0.5) * BAND_W * COARSE, 0.5)
            out += u16(a_lat(g) / v * HEAD)
    off["STEER"] = len(out)
    for h in range(LEVELS):
        for b in range(BANDS):
            out += u16(steer(h, (b // COARSE + 0.5) * BAND_W * COARSE) * HEAD)
    off["A0"] = len(out)
    for acc in range(LEVELS):
        out += a0_u16(acc).to_bytes(2, "little")
    # the combo records, then the pointer table into them
    recs = {}
    blob = bytearray()
    for m in range(len(CARS)):
        lo, hi = top_range(m)
        slots = (0, 1) if any(PARTS[p][1] == "GEARBOX" for p in valid_parts(m)) else (0,)
        for slot in slots:
            for fin in range(N_FINALS):
                for top in range(lo, hi + 1):
                    cb = gear_combo(m, slot, fin, top)
                    rec = bytes(cb.G) + bytes(cb.shifts) + bytes(cb.div) + b"\0" \
                        + cb.vmax88.to_bytes(2, "little")
                    for target in (SPRINT_KMH, SPRINT_MPH):
                        rec += bytes(sprint_units(gearing.row(cb.G, a0_u16(acc)), cb.vmax88, target)
                                     for acc in range(LEVELS))
                    assert len(rec) == GC_REC
                    if rec not in recs:
                        recs[rec] = len(blob)
                        blob += rec
                    recs[(m, slot, fin, top)] = recs[rec]
    off["GPTR"] = len(out)
    gear0 = off["GPTR"] + len(CARS) * GEAR_SLOTS * N_FINALS * LEVELS * 2
    for m in range(len(CARS)):
        lo, hi = top_range(m)
        for slot in range(GEAR_SLOTS):
            for fin in range(N_FINALS):
                for top in range(LEVELS):
                    t = max(lo, min(hi, top))
                    key = (m, slot, fin, t) if (m, slot, fin, t) in recs else (m, 0, fin, t)
                    out += (gear0 + recs[key]).to_bytes(2, "little")
    off["GEAR"] = len(out)
    assert off["GEAR"] == gear0
    out += blob
    assert gearing.BANDS == BANDS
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
    # (int9) GRIPD[grip][band]: GRIP on dirt
    off["GRIPD"] = len(out)
    for g in range(LEVELS):
        for b in range(BANDS):
            v = max((b + 0.5) * BAND_W, 0.5)
            out += u16(a_lat_dirt(g) / v * HEAD)
    # (int9) AISPDD[grip]: AISPD on a dirt cell — the line's dirt speed (baked
    # for REF_A_LAT_DIRT) scaled to this grip level's dirt grip
    off["AISPDD"] = len(out)
    for g in range(LEVELS):
        out += u16(AI_PACE * math.sqrt(a_lat_dirt(g) / REF_A_LAT_DIRT) * 256.0)
    # (new tracks) GRIP<p>[grip][band] and AISPD<p>[grip] for the cobble and
    # ice profiles: GRIP's own arithmetic with the profile's a_lat; the pace
    # scale against what the lines' reference car holds on that profile
    for name in PROFILES[1:]:
        key = name[0].upper()
        off["GRIP" + key] = len(out)
        for g in range(LEVELS):
            for b in range(BANDS):
                v = max((b // COARSE + 0.5) * BAND_W * COARSE, 0.5)
                out += u16(a_lat_p(name, g) / v * HEAD)
        off["AISPD" + key] = len(out)
        for g in range(LEVELS):
            out += u16(AI_PACE * math.sqrt(a_lat_p(name, g) / ref_a_lat_p(name)) * 256.0)
    # the rubber band: NORMAL's row, then HARD's, then (int22) HARD's on an
    # all-out circuit (fgtr_arm's US_RBTAB), a byte a band (fgt_lines.asm
    # fgtl_pace reads a word: one byte over the end)
    off["RB"] = len(out)
    for row in RB_ROWS:
        out += bytes(RUBBER_BAND[row])
    out += b"\0"
    return bytes(out), off


# --- the catalogue -----------------------------------------------------------
# name, class, hp, kg, drive, price, (acc, top, grip, brk, hnd)
CARS = [
    ("PICO 13",     "C", 78,  810,  "FF", 6500,   (2, 1, 3, 3, 5)),
    ("SPARRA RS",   "C", 116, 890,  "FR", 9800,   (3, 2, 4, 4, 7)),
    ("HALCYON C",   "B", 168, 1180, "FR", 18500,  (4, 3, 5, 5, 6)),
    ("BISON V8",    "B", 305, 1560, "FR", 24000,  (6, 6, 4, 4, 3)),
    ("GLACIER X4",  "B", 228, 1320, "4WD", 29500, (6, 4, 7, 6, 6)),
    ("MERIDIAN GT", "A", 296, 1210, "MR", 46000,  (7, 7, 8, 7, 8)),
    ("NOVALUX S",   "A", 420, 1390, "MR", 88000,  (8, 9, 9, 8, 8)),
    ("AEGIR LM",    "S", 560, 920,  "MR", 250000, (11, 10, 12, 11, 10)),
]

# Every part is bought on its own, in any order, and does what its line says:
# the parts of a kind add up. (The first build made each one need the one
# before it in its kind; the owner's play-test: "a fixed order of upgrading …
# I can't focus on, say, acceleration and top speed".) So a kind's parts are
# named as different pieces of the car, not as stages of one piece: two
# turbos or three sets of tyres on one car would read as a mistake. And no part
# on a car's list may be DOMINATED — another on the same list giving at least
# as much on every stat for no more money — or it is never the right next buy
# (audit-5 A5-7); nor may a kind read as stages 1/2/3 (A5-8).
# tests/test_fgt_tools.py holds both.
#
# (The last field was `needs`, a part that had to be fitted first — always -1
# since the owner's "any order". Tuning phase 1 made it the part's TIER.)
#
# No part takes a level away (tuning phase 1's remediation, A1-1: an AERO KIT
# that cost a level of TOP made a car at its ceiling slower for 3,600 CR).
#
# name, category, price, (acc, top, grip, brk, hnd), hp, kg, tier
PARTS = [
    ("SPORT ECU",        "ENGINE",  900,   (1, 0, 0, 0, 0),  12,    0, "STREET"),
    ("PORT + POLISH",    "ENGINE",  3400,  (2, 0, 0, 0, 0),  24,    0, "SPORT"),
    ("RACE CAMS",        "ENGINE",  8500,  (1, 1, 0, 0, 0),  45,    0, "RACE"),
    ("TURBO KIT",        "TURBO",   6400,  (2, 1, 0, 0, 0),  58,   18, "SPORT"),
    ("INTERCOOLER",      "TURBO",   14500, (2, 1, 0, 0, 0),  70,   12, "RACE"),
    ("SPORT EXHAUST",    "EXHAUST", 900,   (1, 0, 0, 0, 1),   8,   -6, "STREET"),
    ("RACE MANIFOLD",    "EXHAUST", 2600,  (1, 1, 0, 0, 0),  17,  -11, "SPORT"),
    # (int9: the gearbox parts reshape the car's gearing — gearing.py CLOSE_*
    # and FLY_*: a class-C car's CLOSE RATIOS, a class-B or A car's LIGHT
    # FLYWHEEL — instead of the generic +1 ACC every engine part gives; each
    # keeps its TOP, the gearing stat)
    ("CLOSE RATIOS",     "GEARBOX", 4000,  (0, 1, 0, 0, 0),   0,    0, "SPORT"),
    ("LIGHT FLYWHEEL",   "GEARBOX", 9000,  (0, 1, 0, 0, 0),   0,   -8, "RACE"),
    ("WIDE WHEELS",      "TYRES",   1500,  (0, 0, 1, 1, 0),   0,    0, "STREET"),
    ("SPORT TYRES",      "TYRES",   4200,  (0, 0, 1, 2, 0),   0,    0, "SPORT"),
    ("RACE COMPOUND",    "TYRES",   9600,  (0, 0, 2, 1, 0),   0,    0, "RACE"),
    ("SPORT SPRINGS",    "SUSPENSION", 1800, (0, 0, 0, 0, 2), 0,    0, "STREET"),
    ("RACE DAMPERS",     "SUSPENSION", 5600, (0, 0, 1, 0, 2), 0,   -9, "CHASSIS"),
    ("SPORT PADS",       "BRAKES",  1400,  (0, 0, 0, 1, 0),   0,    0, "STREET"),
    ("BIG DISCS",        "BRAKES",  4800,  (0, 0, 0, 2, 0),   0,   -6, "CHASSIS"),
    ("LIGHT SEATS",      "WEIGHT",  1000,  (0, 0, 0, 0, 1),   0,  -55, "STREET"),
    ("CARBON PANELS",    "WEIGHT",  4500,  (1, 1, 0, 0, 0),   0,  -90, "CHASSIS"),
    ("STRIPPED SHELL",   "WEIGHT",  12000, (0, 0, 0, 1, 1),   0, -120, "RACE"),
    ("AERO KIT",         "AERO",    3600,  (0, 0, 1, 0, 1),   0,   14, "CHASSIS"),
    # class S's own: the works parts (tuning phase 1's remediation, the owner's
    # "the next class comes with race parts already" carried to the top: an S
    # car's stock levels are already what a race kit gives, so the race tier
    # is not on its list, and what is left is the works team's last few per
    # cent — small, optional, bought like any other part)
    ("QUALI MAP",        "ENGINE",  18000, (1, 1, 0, 0, 0),  35,    0, "WORKS"),
    ("VENTURI FLOOR",    "AERO",    22000, (0, 0, 1, 0, 1),   0,    6, "WORKS"),
    ("CARBON BRAKES",    "BRAKES",  26000, (0, 0, 0, 1, 0),   0,  -14, "WORKS"),
]
CATEGORIES = ["ENGINE", "TURBO", "EXHAUST", "GEARBOX", "TYRES", "SUSPENSION",
              "BRAKES", "WEIGHT", "AERO"]
# What a part's kind promises (phase 2, tuning audit-2 A2-2): the stats a
# player buying it expects to rise — 0 ACC, 1 TOP, 2 GRIP, 3 BRK, 4 HND. On a
# trimmed car (CEILING_TRIM) the last part bought on a trimmed stat used to
# add only BRK or HND (a gearbox that gave brakes, a flywheel that gave
# handling). Now every part on a list raises a stat its kind promises from
# ANY state of the rest of the list (check_promises, run by the generator and
# by tests/test_fgt_tools.py): every part with TOP carries ACC too, so where
# the trim has taken its TOP it still adds power.
PROMISES = {
    "ENGINE": (0, 1), "TURBO": (0, 1), "EXHAUST": (0, 1),
    "GEARBOX": (1,),                    # TOP, and the gearing itself (gear_slot)
    "TYRES": (2, 3),                    # grip, cornering and braking
    "SUSPENSION": (4, 2), "BRAKES": (3,),
    "WEIGHT": (0, 3, 4),                # a lighter car pulls, stops and turns
    "AERO": (2, 4),
}

# --- tuning: which parts a car takes, and how far they can take it ------------
# (Tuning phase 1; the owner: "there's no way to turn your Honda Civic into a
# Ferrari" — before it, every part fitted every car and a PICO 13 with all
# twenty out-stated a stock AEGIR LM. Its remediation, audit-1 A1-1 / A1-2:
# the first ceilings sat far below what a list added, so most of a class-C
# list did nothing, and the overlap between the classes was designed on stat
# totals and did not hold on the road.)
#
# THE TIERS (by price, and by which class's stock car already has them):
#   STREET   the cheap bolt-ons, 900..1,800 CR: ECU, exhaust, seats, pads,
#            wide wheels, springs
#   SPORT    2,600..6,400 CR, the engine, gearbox and tyre pieces a class-B
#            car's stock levels already embody: head work, manifold, close
#            ratios, sport tyres, the turbo
#   CHASSIS  3,600..5,600 CR, the chassis work a class-A car's stock levels
#            already embody: aero, carbon panels, big discs, race dampers
#   RACE     8,500..14,500 CR: cams, flywheel, compound, stripped shell, the
#            intercooler — what a class-S car's stock levels already embody
#   WORKS    18,000 CR and up: the works team's parts, for class S alone
# A car's factory spec is its STOCK LEVELS and nothing else: no part is ever
# marked as fitted on a new car (no bit in a new car's mask, no record in the
# catalogue). The owner: a car's stats are its base stats plus the parts the
# player bought, held at its ceilings.
# THE LISTS: a class starts where its factory spec ends.
#   C  street + sport (11 parts)
#   B  chassis + race (9)
#   A  race (5)
#   S  works (3)
CLASSES = "CBAS"                        # class index 0..3, slowest first
TIERS = {"STREET": "C", "SPORT": "C", "CHASSIS": "B", "RACE": "BA", "WORKS": "S"}

def part_index(name: str) -> int:
    return next(i for i, p in enumerate(PARTS) if p[0] == name)


def fits(part: int) -> str:
    """The classes part `part` fits, as letters."""
    return TIERS[PARTS[part][6]]


def fit_mask(part: int) -> int:
    """...as a bit set, bit k = class CLASSES[k] (the ROM's part byte 6)."""
    return sum(1 << CLASSES.index(c) for c in fits(part))


def car_class(model: int) -> int:
    return CLASSES.index(CARS[model][1])


def class_parts(cls: str) -> list:
    """The parts class `cls` takes, in catalogue order."""
    return [p for p in range(len(PARTS)) if cls in fits(p)]


def valid_parts(model: int) -> list:
    """The parts car `model` can be given — its LIST: its class's, in
    catalogue order. (A car's factory spec is its stock levels and nothing
    else: no part is ever marked as fitted on a new car.)"""
    return class_parts(CARS[model][1])


def list_sum(model: int) -> list:
    """What every part on the car's list adds, per stat."""
    out = [0] * 5
    for p in valid_parts(model):
        out = [a + b for a, b in zip(out, PARTS[p][3])]
    return out


# Where a car of a class lands against the next class is MEASURED in lap time
# (audit-1 A1-2), and the cars of a class differ more than the next class's
# band is wide (a stock SPARRA RS laps 5 % quicker than a PICO 13; the stock B
# cars span 4 % on SUNSET BAY), so a class's better cars stop a level or two
# short of their list on TOP (or GRIP) — their TRIM. A trim never kills a part:
# every part on such a car's list also carries a level of a stat the trim does
# not touch, or more of the trimmed stat than the trim (asserted in ceilings),
# so it still raises a level from any state, and the ceilings are reached only
# with the whole list on. name -> (acc, top, grip, brk, hnd) held back.
CEILING_TRIM = {
    "SPARRA RS": (0, 1, 1, 0, 0),
    "BISON V8":  (0, 2, 0, 0, 0),
    "GLACIER X4": (0, 1, 2, 0, 0),
    "NOVALUX S": (0, 2, 0, 0, 0),
}


def ceilings(model: int) -> tuple:
    """THE RULE FOR A CAR'S CEILINGS: stock + everything its list adds, less
    its trim (CEILING_TRIM; nothing for most cars). Every part on the list
    then raises a level its line names whatever was fitted before it and in
    any order — by its whole line unless the trim cuts it short on that stat
    — and the bars stop at their cap marks exactly when the last part of the
    list is on; nothing is ever bought for nothing. (Phase 1's first rule set
    the ceilings far below the list and left two thirds of a class-C list
    dead: audit-1 A1-1.) The lists, the parts' lines and the trims are set by
    measured lap time (docs/fgt/design.md §1.1, the lap table: audit-1
    A1-2)."""
    name = CARS[model][0]
    trim = CEILING_TRIM.get(name, (0,) * 5)
    out = tuple(s + a - t for s, a, t in zip(CARS[model][6], list_sum(model), trim))
    assert all(0 <= v <= 15 for v in out), (name, out)
    for p in valid_parts(model):          # a trim never kills a part (a
        # gearbox part always reshapes the car's gearing: gear_slot)
        assert PARTS[p][1] == "GEARBOX" or any(d > t for d, t in zip(PARTS[p][3], trim)), \
            (name, PARTS[p][0], trim)
    assert sum(PARTS[p][1] == "GEARBOX" for p in valid_parts(model)) <= 1, name
    return out


def check_promises() -> list:
    """Every (car, part, the parts fitted before it) where the part raises
    no stat its kind promises (PROMISES) — none, by design (A2-2). A gearbox
    part's promise is the car's gearing: it always changes the car's gearbox
    (gear_slot), whatever its TOP level does."""
    from itertools import combinations
    bad = []
    for m, car in enumerate(CARS):
        lst = valid_parts(m)
        for p in lst:
            rest = [q for q in lst if q != p]
            for r in range(len(rest) + 1):
                for sub in combinations(rest, r):
                    a, b = tuned_levels(m, sub), tuned_levels(m, list(sub) + [p])
                    if PARTS[p][1] == "GEARBOX" and gear_slot(m, sub) != gear_slot(m, list(sub) + [p]):
                        continue
                    if not any(b[k] > a[k] for k in PROMISES[PARTS[p][1]]):
                        bad.append((car[0], PARTS[p][0], [PARTS[q][0] for q in sub]))
    return bad


def shop_rows(cls: str) -> list:
    """The tune shop's list for a car of class `cls`: its class's own parts
    first, then — greyed, the owner's "see what the next class opens" — the
    next class's parts it cannot take; nothing from the classes below
    (audit-1 A1-7: an S car scrolled fifteen grey rows to find its five).
    Catalogue order within each. A car with no class (none owned) sees C's."""
    own = class_parts(cls)
    k = CLASSES.index(cls)
    nxt = [p for p in class_parts(CLASSES[k + 1]) if p not in own] if k + 1 < len(CLASSES) else []
    return own + nxt


SHOP_ROWS_MAX = 24                      # the ROM's rows a class (and the mask's bits)


def tuned_levels(model: int, parts=()) -> list:
    """A car's five levels with these parts fitted: the parts not on its list
    (another class's) count for nothing,
    the rest add up, and each stat is held between 0 and the car's ceiling
    (the kernel's rule: menu.asm mn_mask_levels; with the ceilings above the
    hold never bites on a list's own parts)."""
    lv = list(CARS[model][6])
    ok = set(valid_parts(model))
    for p in parts:
        if p in ok:
            lv = [a + b for a, b in zip(lv, PARTS[p][3])]
    return [max(0, min(c, v)) for v, c in zip(lv, ceilings(model))]


def tuning_table() -> str:
    """Stock / maxed within the car's list (= ceiling), per car."""
    L = [f"{'car':12} cls  {'stock':17} tot  {'maxed (= ceiling)':17} tot  list"]
    for m, c in enumerate(CARS):
        mx = tuned_levels(m, valid_parts(m))
        assert tuple(mx) == ceilings(m)
        f = lambda v: "/".join(f"{x:2d}" for x in v)  # noqa: E731
        L.append(f"{c[0]:12} {c[1]:3}  {f(c[6])}  {sum(c[6]):3}  {f(mx)}  {sum(mx):3}  "
                 f"{len(valid_parts(m))} parts")
    return "\n".join(L)

# --- the rivals' drivers -------------------------------------------------------
# A rival is a car AND a driver. The first build gave every rival the same
# one: the line's advised corner speed at AI_PACE of what the car's tyres
# allow, and all of its top speed — so five near-identical cars ran nose to
# tail for the whole race (the owner's play-test). A driver is two numbers:
#   corner  the share of AI_PACE's corner speed this one takes (1.0 = AI_PACE)
#   top     the share of the car's top speed this one uses on a straight
# name (for this file and the record only), corner, top
DRIVERS = [
    ("ACE",       1.04, 1.00),     # 0  quick everywhere
    ("CHARGER",   1.00, 0.99),     # 1  the old everyman
    ("STEADY",    0.97, 0.97),     # 2
    ("TOURER",    0.93, 0.95),     # 3
    ("NOVICE",    0.89, 0.92),     # 4  the back of the field
    ("BRAKER",    1.02, 0.94),     # 5  brave in the corners, lifts early on the straights
    ("SPRINTER",  0.91, 1.00),     # 6  all straight-line speed, slow in the turns
    ("CRUISER",   0.96, 0.93),     # 7  tidy in the turns, never flat out
    ("LEARNER",   0.86, 0.89),     # 8  slower than the novice, everywhere
    # (the baked-lines rollout: steps between the nine, so a field's leader
    # can be placed inside the narrow window between a better driver and the
    # sweep's — tools/fgt/field_design.py; a rival's pace is exact arithmetic
    # now, and the old nine left gaps of a third of a second a lap)
    ("RACER",     1.01, 0.98),     # 9
    ("VETERAN",   0.99, 0.96),     # 10
    ("STAR",      1.03, 0.98),     # 11
    ("HOTSHOT",   1.02, 0.97),     # 12
    ("PILOT",     0.98, 0.97),     # 13
    ("SMOOTH",    1.00, 0.96),     # 14
    ("CLUBMAN",   0.95, 0.94),     # 15
    ("ROLLER",    0.94, 0.96),     # 16
    ("TIDY",      1.01, 0.95),     # 17
    ("KEEN",      1.016, 0.95),    # 18
    ("SHARP",     1.016, 0.98),    # 19
    # (round 4: the owner's "those cars should go ALL out there, full speed,
    # like I do" — drivers for an ALL-OUT circuit, who take every corner at
    # the line's pace or more and use all of the car's top speed. Used only
    # there: tools/fgt/field_design.py drivers_for)
    ("FLATOUT",   1.00, 1.00),     # 20
    ("FULL",      1.02, 1.00),     # 21
    ("RUSH",      1.01, 1.00),     # 22
    ("PUSH",      1.03, 1.00),     # 23
    # (round 4's remediation: the owner — no car a new career has with one or
    # two parts may win there. The late-braking driver laps NEON HARBOR 9 %
    # quicker in a HALCYON C with two parts, and a NOVALUX S with two is
    # quicker than any rival ACE drives; these take the line's corners
    # quicker still. Used only there, as the four above)
    ("SURGE",     1.06, 1.00),     # 24
    ("BLITZ",     1.08, 1.00),     # 25
    ("FURY",      1.10, 1.00),     # 26
    ("RAZOR",     1.12, 1.00),     # 27
    ("STORM",     1.14, 1.00),     # 28
    ("DEMON",     1.17, 1.00),     # 29
    ("MANIAC",    1.20, 1.00),     # 30
]
ALL_OUT_DRIVERS = ("FLATOUT", "FULL", "RUSH", "PUSH",
                   "SURGE", "BLITZ", "FURY", "RAZOR", "STORM", "DEMON", "MANIAC")
# --- the rivals' lines ------------------------------------------------------------
# The rivals follow lines baked by the build (tools/fgt/lines_bake.py): its
# LINE_BY_CAR puts the quicker cars inside and the slower wide, by grid place
# — the owner's "have the slower, less tuned cars take wider, unoptimized
# turns, while the faster cars hold the inside and make it harder for the
# player to pass". Every field is laid out slowest on the row ahead of the
# player (car 1) to the quickest on pole (car 5), in its measured pace order.
# --- the rubber band ------------------------------------------------------------
# The owner: "add some rubber-banding that's common for this era so that one
# wrong move doesn't cost the race". A rival AHEAD of the player eases off by
# how far ahead it is: the gap in waypoints of the racing line (about 48
# texels each), laps included, in bands of 2^RB_SHIFT waypoints; each band's
# easing in 256ths of the rival's pace (fgt_lines.asm fgtl_pace: pace x
# (256 - e) / 256), the last band held (the cap). Nobody behind is sped up and
# the player's car is never boosted. A gap of the first bands is not eased, so
# close racing is the cars' own pace: a slower build cannot be pulled past a
# leader. NORMAL the strongest, HARD milder (both measured: the record §7
# "rubber-band"); none on a MAX level (pure challenge) or on an ALL-OUT circuit.
RB_SHIFT = 1                       # a band is two waypoints (about 96 texels)
RUBBER_BAND = {
    "NORMAL": (0, 4, 12, 20, 28, 36, 44, 48, 48, 48, 48, 48, 48, 48, 48, 48),
    "HARD":   (0, 2, 5, 12, 18, 22, 26, 30, 32, 32, 32, 32, 32, 32, 32, 32),
    # (int22) HARD on an ALL-OUT circuit: milder still (HARD's row halved;
    # the owner's "HARD milder" — until int22 NEON HARBOR's HARD had none)
    "HARD ALL-OUT": (0, 1, 2, 6, 9, 11, 13, 15, 16, 16, 16, 16, 16, 16, 16, 16),
}
RB_ROWS = ("NORMAL", "HARD", "HARD ALL-OUT")     # the blob's order (fgtr_arm's US_RBTAB / RB_N)
RB_N = len(RUBBER_BAND["NORMAL"])
assert all(len(r) == RB_N and all(0 <= e < 128 for e in r) and list(r) == sorted(r)
           for r in RUBBER_BAND.values())
# On an ALL-OUT circuit the rivals go flat out — the owner's round 4: "those
# cars should go ALL out there, full speed, like I do" (NEON HARBOR:
# docs/audit/forge_gt-round4-race-impl.md) — and the rubber band is one level
# milder there (fgtr_arm): HARD's row on NORMAL, and (int22) "HARD ALL-OUT"
# on HARD (until int22 none: the record §7 "int22" 4). (Exempt, a
# 4.3 s mistake cost the ceiling car STREET CUP 1 by 0.12 s; with HARD's row
# it won by 3.15 and the quickest reach car was still 2nd: the record §7.)
ALL_OUT_TRACKS = (2,)             # NEON HARBOR (its revisit, layout 8, is MAPLE
                                  # KNOT now). (new tracks: none of the five —
                                  # RUNWAY 27's corridor is open concrete between
                                  # cones, nothing to ride; on SEVEN ARCHES and
                                  # MAPLE KNOT the bracket's drivers already lose
                                  # time to the walls and hedges, they do not
                                  # ride them; the dam's edge is water)

# name, track LAYOUT (revisits: 0..5 a circuit's first visit, 6 + c circuit
# c's revisit — art/fgt/tracks/track_defs.py; every circuit is held twice, the
# second time on its revisit), laps, class allowed ("" = any), prize for 1st..6th,
# rivals: (model, tune 0..3, paint, driver) x 5 — nearest the front of the grid
# LAST (car 1 takes slot 4, the row ahead of the player; car 5 takes pole).
# Designed with tools/fgt/field_design.py --design (phase 2): every rival
# from its exact laps (lines_model.py) against the measured solo laps of the
# builds the owner's rules name (tools/fgt/solo_laps.json, builds.py):
# docs/fgt/design.md §1.2 "The field" and docs/audit/forge_gt-phase2-balance.md.
EVENTS = [
    ("ROOKIE CUP 1",   0, 2, "",  (1500, 900, 600, 400, 250, 150),
     [(0, 0, 1, 16), (1, 0, 6, 8), (0, 0, 3, 18), (0, 0, 0, 3), (4, 0, 5, 15)]),
    ("ROOKIE CUP 2",   1, 2, "",  (1800, 1100, 700, 450, 300, 150),
     [(2, 0, 4, 8), (1, 0, 1, 15), (0, 1, 6, 16), (0, 0, 3, 11), (1, 2, 0, 14)]),
    ("ROOKIE CUP 3",   4, 3, "",  (2400, 1400, 900, 600, 350, 200),
     [(0, 0, 7, 16), (1, 1, 4, 8), (0, 1, 1, 15), (1, 0, 6, 10), (2, 2, 3, 14)]),
    ("STREET CUP 1",  2, 3, "",  (4000, 2400, 1500, 900, 500, 300),
     [(2, 1, 2, 21), (1, 3, 7, 26), (4, 0, 4, 23), (0, 2, 1, 29), (6, 2, 6, 25)]),
    ("STREET CUP 2",  3, 3, "",  (4800, 2800, 1700, 1000, 600, 300),
     [(2, 3, 5, 4), (1, 2, 2, 12), (4, 1, 7, 9), (3, 0, 4, 17), (6, 0, 1, 15)]),
    ("STREET CUP 3",  5, 3, "",  (6000, 3500, 2100, 1200, 700, 400),
     [(0, 3, 0, 25), (4, 3, 5, 8), (2, 2, 2, 12), (3, 0, 7, 18), (5, 1, 4, 21)]),
    ("PRO TROPHY 1",    6, 5, "",  (9000, 5200, 3100, 1800, 1000, 500),
     [(3, 1, 3, 27), (2, 3, 0, 26), (6, 0, 5, 14), (4, 2, 2, 25), (5, 3, 7, 28)]),
    ("PRO TROPHY 2",    10, 4, "",  (11000, 6400, 3800, 2200, 1200, 600),
     [(2, 1, 6, 30), (5, 0, 3, 26), (4, 3, 0, 12), (5, 1, 5, 11), (6, 2, 2, 25)]),
    ("PRO TROPHY 3",    8, 4, "",  (13500, 7800, 4600, 2700, 1500, 700),
     [(6, 1, 1, 14), (2, 1, 6, 30), (4, 2, 3, 27), (5, 3, 0, 16), (7, 0, 5, 17)]),
    ("WORLD GP 1",  9, 6, "",  (22000, 12500, 7500, 4200, 2300, 1000),
     [(4, 2, 4, 5), (7, 1, 1, 4), (5, 0, 6, 0), (6, 3, 3, 16), (3, 2, 0, 30)]),
    ("WORLD GP 2",  7, 5, "",  (26000, 15000, 9000, 5000, 2700, 1200),
     [(5, 3, 7, 27), (6, 2, 4, 23), (7, 0, 1, 11), (5, 1, 6, 28), (7, 1, 3, 0)]),
    ("GRAND FINAL",    11, 6, "",  (60000, 34000, 20000, 11000, 6000, 2500),
     [(7, 0, 2, 11), (5, 3, 7, 18), (7, 1, 4, 9), (6, 3, 1, 5), (6, 2, 6, 29)]),
]
# HARD: each event's field on that difficulty — the same five slots, slowest
# first, designed with tools/fgt/field_design.py --design --hard against
# HARD's earnings model (builds.career) and the measured solo laps (design
# §1.2 "Difficulty").
HARD_FIELDS = [
    [(0, 1, 1, 2), (1, 1, 6, 8), (0, 2, 3, 6), (1, 0, 0, 14), (2, 0, 5, 10)],       # ROOKIE CUP 1
    [(0, 4, 4, 3), (1, 3, 1, 4), (2, 0, 6, 9), (0, 1, 3, 19), (1, 2, 0, 10)],        # ROOKIE CUP 2
    [(0, 0, 7, 24), (1, 0, 4, 24), (0, 1, 1, 30), (0, 2, 6, 29), (4, 1, 3, 10)],        # ROOKIE CUP 3
    [(3, 3, 2, 20), (0, 5, 7, 26), (2, 4, 4, 21), (1, 2, 1, 30), (4, 1, 6, 27)],       # STREET CUP 1
    [(5, 0, 5, 15), (4, 1, 2, 19), (2, 3, 7, 0), (3, 5, 4, 4), (3, 4, 1, 3)],       # STREET CUP 2
    [(3, 5, 0, 14), (2, 1, 5, 28), (6, 0, 2, 19), (4, 4, 7, 13), (5, 2, 4, 10)],      # STREET CUP 3
    [(4, 2, 3, 29), (5, 5, 0, 10), (6, 4, 5, 23), (7, 0, 2, 2), (2, 3, 7, 30)],       # PRO TROPHY 1
    [(3, 4, 6, 27), (7, 0, 3, 13), (5, 0, 0, 28), (3, 3, 5, 29), (6, 0, 2, 26)],        # PRO TROPHY 2
    [(3, 4, 1, 27), (5, 2, 6, 21), (6, 3, 3, 18), (7, 1, 0, 6), (4, 2, 5, 28)],       # PRO TROPHY 3
    [(4, 5, 4, 24), (5, 4, 1, 21), (7, 1, 6, 3), (6, 3, 3, 18), (6, 2, 0, 23)],       # WORLD GP 1
    [(7, 1, 7, 7), (7, 4, 4, 16), (6, 2, 1, 11), (5, 3, 6, 0), (6, 0, 3, 28)],       # WORLD GP 2
    [(6, 4, 2, 28), (7, 5, 7, 18), (5, 3, 4, 30), (7, 1, 1, 23), (6, 2, 6, 30)],       # GRAND FINAL
]
# --- circuits and layouts (new tracks: docs/fgt/newtracks_spec.md) ------------
# Twelve track LAYOUTS (art/fgt/tracks/track_defs.py TRACKS). A layout's
# CIRCUIT is its name and its sky: layout t is circuit t for 0..10 once the
# five new circuits are wired (track_defs.WIRED); an old revisit layout still
# in place is its first visit's circuit, and layout 11 is always circuit 5,
# GRAND CIRCUIT, driven in reverse. Nothing here is sized by "six" except
# N_FIRST: the six first-visit circuits, whose personal bests are the career
# block's SV_PB words (the battery's layout does not change).
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "art" / "fgt" / "tracks"))
import track_defs as _TD  # noqa: E402

N_FIRST = 6                 # first-visit circuits: layouts 0..5 (SV_PB's words)
N_CIRCUITS = 11             # circuits: a name and a sky each (pack.py N_CIRCUITS)
N_LAYOUTS = len(_TD.TRACKS)
LAYOUT_CIRCUIT = [int(t["circuit"]) for t in _TD.TRACKS]
assert N_LAYOUTS == 12 and LAYOUT_CIRCUIT[:N_FIRST] == list(range(N_FIRST)) \
    and LAYOUT_CIRCUIT[11] == 5 and max(LAYOUT_CIRCUIT) < N_CIRCUITS, LAYOUT_CIRCUIT
# every circuit's name, by circuit id (a new circuit's from its definition,
# wired or not: the game stores only the names its layouts use)
CIRCUIT_NAMES = [t["name"] for t in _TD.TRACKS[:N_FIRST]] + \
                [_TD.NEW_CIRCUITS[c]["name"] for c in range(N_FIRST, N_CIRCUITS)]
assert CIRCUIT_NAMES[:N_FIRST] == ["SUNSET BAY", "PINE RIDGE", "NEON HARBOR", "RED MESA",
                                   "SAKURA RING", "GRAND CIRCUIT"], CIRCUIT_NAMES
# per track LAYOUT, the tools' key for it (solo_laps.json rows, the record's
# prose): a layout that is its circuit's own carries the circuit's name; a
# second layout of a circuit (an old revisit still in place; layout 11) is
# its circuit's name + " REVISIT". The game shows the circuit's name on
# either (strings_inc: fgt_track_names)
TRACK_NAMES = [CIRCUIT_NAMES[c] + (" REVISIT" if c != t else "")
               for t, c in enumerate(LAYOUT_CIRCUIT)]
# the race songs, by NUMBER (main.asm FGT_SONG_C<k>: the TAD song each is):
# 0..5 the songs written for the six first-visit circuits, in circuit order;
# from 6 on the songs written for the new circuits and NEON HARBOR's acid
# song, in the order they were folded (the music fold, docs/fgt/
# dx_paper_cuts_newtracks.md "Music fold"). Every race song is in the ROM and
# on the music test's page, played by a circuit or not.
RACE_SONGS = ["race_a", "race_e", "race_b", "race_c", "race_f", "race_d",
              "race_g", "race_h", "race_i", "race_j", "race_k", "race_m"]
N_RACE_SONGS = len(RACE_SONGS)
# the race song each CIRCUIT plays (by number). Every circuit has its own,
# written for it: the first six theirs, except NEON HARBOR, which plays its
# acid song race_m since the music fold (the owner's choice, 2026-12-08;
# race_b, its song before, stays in the ROM and on the music test's page);
# RUNWAY 27 race_g, ICE MIRROR race_j, MAPLE KNOT race_h, GREYWALL DAM
# race_i, SEVEN ARCHES race_k.
CIRCUIT_SONG_OF = [RACE_SONGS.index(s) for s in
                   ("race_a", "race_e", "race_m", "race_c", "race_f", "race_d",
                    "race_g", "race_j", "race_h", "race_i", "race_k")]
assert len(CIRCUIT_SONG_OF) == N_CIRCUITS and max(CIRCUIT_SONG_OF) < N_RACE_SONGS
# the music test's race songs (menu_music.asm mt_rsong): each circuit's song
# in circuit order, then the songs no circuit plays, each shown under its
# EXTRA name (one at most: menu_music.asm holds one such string)
EXTRA_SONG_NAMES = {"race_b": "NEON HIGHWAY"}    # (NEON HARBOR's song before race_m:
                                                 # the take the owner called NEON HIGHWAY)
# (a circuit is named by its first layout: fgt_track_names is by layout)
MT_RACE = [(CIRCUIT_SONG_OF[c], LAYOUT_CIRCUIT.index(c)) for c in range(N_CIRCUITS)]
MT_RACE = [r for i, r in enumerate(MT_RACE) if r[0] not in [q[0] for q in MT_RACE[:i]]]
MT_RACE += [(k, 255) for k, s in enumerate(RACE_SONGS) if k not in CIRCUIT_SONG_OF]
assert sorted(k for k, _c in MT_RACE) == list(range(N_RACE_SONGS)), MT_RACE
assert [RACE_SONGS[k] for k, c in MT_RACE if c == 255] == list(EXTRA_SONG_NAMES)
assert len(EXTRA_SONG_NAMES) <= 1 and all(len(n) <= 14 for n in EXTRA_SONG_NAMES.values())


# the layouts that are NEW circuits in this build (track_defs.WIRED): the
# battery's course records and revisit bests of these are another track's
# (the revisit that layout was), so they are reseeded / cleared once
# (fgt_save.asm; forge_gt.inc FGT_LREC_VERSION, FGSV_PMAGIC). A mask of
# layouts 6..10, bit 0 = layout 6.
NEW_LAYOUTS = tuple(sorted(_TD.WIRED))
assert all(N_FIRST <= t < 11 for t in NEW_LAYOUTS), NEW_LAYOUTS
NEW_MASK = sum(1 << (t - N_FIRST) for t in NEW_LAYOUTS)
LREC_V1 = 1                 # the per-level record block's version, int26..int29
LREC_NEW = 0x80             # ...and since the new tracks: this | the mask of the
LREC_VERSION = LREC_NEW | NEW_MASK      # layouts it was reseeded for
RV_NEW = 0x80               # a career's revisit-bests block likewise: its magic
RV_MAGIC_LO = RV_NEW | NEW_MASK         # word's low byte ('P' before the new tracks)


def circuit(track: int) -> int:
    """the circuit a track layout is (its name and its sky)"""
    return LAYOUT_CIRCUIT[track]


def song_circuit(track: int) -> int:
    """the race song (its number, RACE_SONGS) a track layout plays"""
    return CIRCUIT_SONG_OF[circuit(track)]


def race_song(track: int) -> str:
    """the race song (its TAD name) a track layout plays"""
    return RACE_SONGS[song_circuit(track)]


START_CREDITS = 12000
SELL_PERCENT = 60

# --- the difficulty ladder (max modes; design.md §1.2 "Difficulty") ----------
# NORMAL, HARD, then MAX, MAX 2X .. MAX 9X: level 0..10 (forge_gt.inc FGT_LV_*).
# MAX nX is level n + 1 and p = n * LEVEL_STEP per cent. On every MAX level a
# prize is x (1 - p) and a price x (1 + p), each rounded UP to the next 100 CR
# (fgt_level.asm fgt_money_far, in BCD); resale is SELL_PERCENT of what was
# paid. NORMAL and HARD keep the catalogue's own numbers. The rivals' pace on
# MAX is the race's (fgt_maxlv.asm). The owner: no balance pass; past some
# level progress becomes impossible, by design.
LEVEL_NAMES = ["NORMAL", "HARD", "MAX"] + [f"MAX {n}X" for n in range(2, 10)]
LEVEL_STEP = 10                         # per cent a MAX step adds
LEVEL_MAX = 2                           # the first MAX level


def level_n(level: int) -> int:
    """n of MAX nX (MAX: 1); 0 on NORMAL and HARD."""
    return level - 1 if level >= LEVEL_MAX else 0


def level_cost(price: int, level: int) -> int:
    """A price on `level`: x (1 + p), rounded up to the next 100 CR."""
    if level < LEVEL_MAX:
        return price
    w = price * (100 + LEVEL_STEP * level_n(level))
    return -(-w // 10000) * 100


def level_prize(prize: int, level: int) -> int:
    """A prize on `level`: x (1 - p), rounded up to the next 100 CR."""
    if level < LEVEL_MAX:
        return prize
    w = prize * (100 - LEVEL_STEP * level_n(level))
    return -(-w // 10000) * 100


def sale_price(model: int, level_bought: int) -> int:
    """What the dealer pays for a car bought on `level_bought`: SELL_PERCENT
    of what was paid (on NORMAL the catalogue price's, as fgt_sell_tab was)."""
    return level_cost(CARS[model][5], level_bought) * SELL_PERCENT // 100


# every price a whole hundred (so the resale's x 6 / 10 is exact, and is the
# old table's price * 60 // 100 // 10 * 10 on NORMAL)
assert all(c[5] % 100 == 0 for c in CARS) and all(p[2] % 100 == 0 for p in PARTS)
assert all(sale_price(m, 0) == c[5] * SELL_PERCENT // 100 // 10 * 10 for m, c in enumerate(CARS))
assert SELL_PERCENT % 10 == 0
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
    L += [f"FGT_GC_REC = {GC_REC}", f"FGT_GC_SHIFT = {GC_SHIFT}", f"FGT_GC_DIV = {GC_DIV}",
          f"FGT_GC_VMAX = {GC_VMAX}", f"FGT_GC_T160 = {GC_T160}", f"FGT_GC_T100M = {GC_T100M}",
          f"FGT_N_FINALS = {N_FINALS}", f"FGT_GEAR_SLOTS = {GEAR_SLOTS}",
          f"FGT_CAT_GEARBOX = {CATEGORIES.index('GEARBOX')}",
          f"FGT_LAUNCH_BANDS = {__import__('gearing').LAUNCH_BANDS}",
          f"FGT_LAUNCH_CAP = {__import__('gearing').LAUNCH_CAP}"]
    # (new tracks) the physics profiles' records: fgt_race.asm fgt_prof_tab
    for i, name in enumerate(PROFILES):
        w = profile_words(name)
        key = "" if i == 0 else name[0].upper()
        w = dict(GRIP=off["GRIP" + key], AISPD=off["AISPD" + key], **w)
        L += [f"FGT_PROF{i}_{k} = {v}" for k, v in w.items()]
    L.append(f"FGT_N_PROFILES = {len(PROFILES)}")
    L += [f"FGT_COAST = {int(round(COAST * 65536))}",
          f"FGT_SLIP_MAX = {int(round(SLIP_MAX_DEG / 360.0 * 65536))}",
          f"FGT_SLIP_HOLD = {int(round(SLIP_HOLD_DEG / 360.0 * 65536))}",
          f"FGT_SLIP_FREE = {int(round(SLIP_FREE_DEG / 360.0 * 65536))}",
          f"FGT_SLIP_BACK = {int(round(SLIP_BACK_DEG / 360.0 * 65536))}",
          f"FGT_SLIP_HOLD_DIRT = {int(round(SLIP_HOLD_DIRT_DEG / 360.0 * 65536))}",
          f"FGT_SLIP_FREE_DIRT = {int(round(SLIP_FREE_DIRT_DEG / 360.0 * 65536))}",
          f"FGT_GRASS_CAP = {int(round(GRASS_CAP * 256))}",
          f"FGT_GRASS_DRAG = {int(round(GRASS_DRAG * 256))}",
          f"FGT_SAND_CAP = {int(round(SAND_CAP * 256))}",
          f"FGT_SAND_DRAG = {int(round(SAND_DRAG * 256))}",
          f"FGT_GRASS_CAP_HARD = {int(round(GRASS_CAP_HARD * 256))}",
          f"FGT_SAND_CAP_HARD = {int(round(SAND_CAP_HARD * 256))}",
          f"FGT_ALLOUT_MASK = {sum(1 << t for t in ALL_OUT_TRACKS)}",
          f"FGT_N_LAYOUTS = {N_LAYOUTS}",
          f"FGT_N_RACE_SONGS = {N_RACE_SONGS}",
          f"FGT_NEW_MASK = {NEW_MASK}",
          f"FGT_LREC_V1 = {LREC_V1}", f"FGT_LREC_NEW = {LREC_NEW}",
          f"FGT_LREC_VERSION = {LREC_VERSION}", f"FGT_RV_NEW = {RV_NEW}",
          *[f"FGT_LAYOUT{t}_SONGC = {song_circuit(t)}" for t in range(N_LAYOUTS)],
          # the music test's race songs: (race song number, layout named or 255)
          *[f"FGT_MT_RACE{i}_SONG = {k}" for i, (k, _c) in enumerate(MT_RACE)],
          *[f"FGT_MT_RACE{i}_LAYOUT = {c}" for i, (_k, c) in enumerate(MT_RACE)],
          '.define FGT_MT_EXTRA_NAME "%s"' % "".join(EXTRA_SONG_NAMES.values()),
          f"FGT_N_CAR_MODELS = {len(CARS)}", f"FGT_N_PARTS = {len(PARTS)}",
          f"FGT_N_EVENTS = {len(EVENTS)}", f"FGT_N_CATEGORIES = {len(CATEGORIES)}",
          f"FGT_SELL_PERCENT = {SELL_PERCENT}",
          f"FGT_CAR_REC = 16", f"FGT_PART_REC = 16", f"FGT_EVENT_REC = 48",
          f"FGT_SHOP_ROWS = {SHOP_ROWS_MAX}",
          f"FGT_N_DRIVERS = {len(DRIVERS)}",
          f"FGT_RB_SHIFT = {RB_SHIFT}", f"FGT_RB_N = {RB_N}",
          "",
          "; --- the catalogue, emitted by the FGT_GAME_DATA macro at ONE site ---",
          ".macro FGT_GAME_DATA",
          "fgt_start_credits:",
          f"    .byte {bcd4(START_CREDITS)}",
          "; cars: acc, top, grip, brk, hnd, class letter, drive, class index (0 C .. 3 S);",
          ";       hp.w; kg.w; price (4 BCD)",
          "fgt_car_tab:"]
    drives = {"FF": 0, "FR": 1, "MR": 2, "4WD": 3}
    for name, cls, hp, kg, drv, price, st in CARS:
        L.append(f"    .byte {st[0]}, {st[1]}, {st[2]}, {st[3]}, {st[4]}, "
                 f"'{cls}', {drives[drv]}, {CLASSES.index(cls)}   ; {name}")
        L.append(f"    .word {hp}, {kg}")
        L.append(f"    .byte {bcd4(price)}")
    L.append("; each car's ceilings: the most its list makes of each stat (8 bytes a car)")
    L.append("fgt_car_ceil:")
    for m, c in enumerate(CARS):
        L.append(f"    .byte {', '.join(str(v) for v in ceilings(m))}, 0, 0, 0   ; {c[0]}")
    L.append("; the tune shop's list for each class: how many rows, then the part on each")
    L.append("; row (its own parts, then the next class's, greyed), SHOP_ROWS_MAX a class")
    L.append("fgt_shop_n:")
    L.append(f"    .byte {', '.join(str(len(shop_rows(c))) for c in CLASSES)}")
    L.append("fgt_shop_rows:")
    for c in CLASSES:
        rows = shop_rows(c)
        assert len(rows) <= SHOP_ROWS_MAX
        L.append(f"    .byte {', '.join(str(p) for p in rows + [255] * (SHOP_ROWS_MAX - len(rows)))}"
                 f"   ; class {c}")
    # (what the dealer pays for a car — SELL_PERCENT of the price paid, at
    # the level it was bought at — is worked out on the console: fgt_level.asm
    # fgt_sale_far, sale_price below; the table it had, fgt_sell_tab, went
    # with the max modes)
    L.append("; parts: acc, top, grip, brk, hnd (signed), category, the classes it "
             "fits (bit k: CLASSES[k]), tier (0 street .. 4 works); "
             "hp.w (signed); kg.w (signed); price (4 BCD)")
    L.append("fgt_part_tab:")
    for i, (name, cat, price, st, hp, kg, tier) in enumerate(PARTS):
        sb = ", ".join(str(v & 0xFF) for v in st)
        L.append(f"    .byte {sb}, {CATEGORIES.index(cat)}, {fit_mask(i)}, "
                 f"{list(TIERS).index(tier)}   ; {name} ({tier}: {fits(i)})")
        L.append(f"    .word {hp & 0xFFFF}, {kg & 0xFFFF}")
        L.append(f"    .byte {bcd4(price)}")
    L.append("; events: track, laps, pad, pad; six prizes (4 BCD each); five "
             "rivals (model, tune, paint, driver)")
    L.append("fgt_event_tab:")
    for name, track, laps, _cls, prizes, rivals in EVENTS:
        L.append(f"    .byte {track}, {laps}, 0, 0   ; {name}")
        for p in prizes:
            L.append(f"    .byte {bcd4(p)}")
        for m, tune, paint, driver in rivals:
            assert 0 <= driver < len(DRIVERS)
            L.append(f"    .byte {m}, {tune}, {paint}, {driver}")
    L.append("; HARD: each event's five rivals on that difficulty (model, tune, paint, "
             "driver), slowest first, as the event's own")
    L.append("fgt_event_hard:")
    assert len(HARD_FIELDS) == len(EVENTS)
    for (name, *_r), rivals in zip(EVENTS, HARD_FIELDS):
        assert len(rivals) == 5
        L.append(f"    ; {name}")
        for m, tune, paint, driver in rivals:
            assert 0 <= driver < len(DRIVERS) and 0 <= m < len(CARS)
            L.append(f"    .byte {m}, {tune}, {paint}, {driver}")
    L.append("; drivers: corner pace (128 = the table's pace), share of top speed (256ths)")
    L.append("fgt_driver_tab:                        ; corner, top")
    for name, corner, top in DRIVERS:
        L.append(f"    .byte {int(round(corner * 128))}, {min(255, int(round(top * 256)))}   ; {name}")
    L.append(".endmacro")
    return "\n".join(L) + "\n"


def strings_inc() -> str:
    L = ["; GENERATED by tools/fgt/gen_game_data.py — the catalogue's text.",
         ".macro FGT_GAME_STRINGS"]

    def table(label, names):
        # a name already in the table is not stored twice: its pointer is the
        # first one's (revisits: a revisit layout carries its circuit's name)
        first = {}
        L.append(f"{label}:")
        for i, n in enumerate(names):
            first.setdefault(n, i)
            L.append(f"    .word .loword({label}_{first[n]})")
        for i, n in enumerate(names):
            if first[n] == i:
                L.append(f'{label}_{i}: .asciiz "{n}"')

    table("fgt_car_names", [c[0] for c in CARS])
    table("fgt_part_names", [p[0] for p in PARTS])
    # the same catalogue in the other spelling: shown when the speed is in mph
    table("fgt_part_names_us", [p[0].replace("TYRE", "TIRE") for p in PARTS])
    table("fgt_event_names", [e[0] for e in EVENTS])
    table("fgt_track_names", [CIRCUIT_NAMES[circuit(t)] for t in range(N_LAYOUTS)])
    table("fgt_home_names", ["RACE", "GARAGE", "DEALER", "TUNE SHOP", "OPTIONS", "SAVE"])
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
    bad = check_promises()
    assert not bad, f"parts that raise nothing their kind promises: {bad[:4]}"
    print(tuning_table())
    print(f"game data: {len(blob)} B of tables, {len(CARS)} cars, "
          f"{len(PARTS)} parts, {len(EVENTS)} events")
    return 0


if __name__ == "__main__":
    sys.exit(main())
