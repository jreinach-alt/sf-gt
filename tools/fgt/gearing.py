#!/usr/bin/env python3
"""gearing.py — SUPERFORGE GT: the engine and gearbox behind each car's pull.

A car's acceleration over speed is not one curve stretched by two numbers
any more (tuning int9; the owner: "parts that should affect how the car is
geared should actually affect how the car is geared and the acceleration
curve"). Each car model has

  * an ENGINE CHARACTER: how its torque rises and falls with revs, one of a
    few shape tables (CHARACTERS: a lazy V8's flat torque, an ordinary
    four, a peaky high-revving engine, a turbo's lag and plateau);
  * a FIVE-SPEED GEARBOX: where each gear runs out of revs, as a share of
    the car's top speed (R), how heavy the rotating parts are (J: a heavy
    flywheel eats pull in the low gears, where the engine spins fastest
    against the wheels), and how long a change takes (ts, race ticks);
  * a THRUST SCALE P and a DRAG share dk, FITTED so the stock car's solo
    laps are today's (fit below; tools/fgt/solo_laps.json holds the measured
    ones the fit is checked against).

From those the generator works out, for every 15 km/h speed band, which
gear the automatic box is in and how hard the car pulls there: the engine's
torque at the gear's revs, times the gear's ratio, less the rotating parts'
share, less drag. A change lands on a band edge (the box changes up where
the next gear pulls harder, or at the redline), and the band after it pays
the change's lost time: the step the driver feels. The result is a row of
32 bytes per (car, gearbox, final drive, TOP level) — G, the pull as a share
of the car's ACC level's accel0, in 128ths — plus the four bands the gears
change at, each gear's redline speed (the rev needle and the manual
limiter) and the top speed. The race's arm multiplies a car's G row by its
ACC level's accel0 once (fgt_race.asm fgtr_stats); nothing more is done a
tick. tools/fgt/gen_game_data.py packs the rows; `row()` here is the
arm-time multiply, integer for integer.

THE GEARBOX PARTS (they used to be +1 ACC +1 TOP, like any engine part):
  CLOSE RATIOS     the four lower gears closed up toward fifth (their
                   redlines' spread compressed, CLOSE_EXP), so the engine
                   stays nearer its peak through the middle of the range: a
                   stronger mid-range, smaller steps (and a taller first: a
                   softer launch). Its fifth is geared for more power: on its
                   own (the car's TOP no more than its stock + the box's own
                   level) the engine runs out of revs at CLOSE_TOP of the top
                   speed, a few km/h short; paired with another part that
                   raises TOP (a turbo, a manifold) it pulls all the way
  LIGHT FLYWHEEL   the engine revs quicker: less rotating mass (FLY_J) —
                   more pull in the low gears, where it counts most — and
                   quicker changes (FLY_TS)
Each keeps its +1 TOP: the TOP stat IS gearing and drag in this game, and a
lap is mostly top speed (a TOP level is 1-5 % of a lap, an ACC level
0.1-0.6 %: design.md §1.1), so a gearbox part without it would lap a
ceiling build 1-5 % slower. The generic +1 ACC is gone: the shape is what
the part gives instead.

    python3 tools/fgt/gearing.py show [CAR]     # the curves, band by band
    python3 tools/fgt/gearing.py fit            # refit P and dk on the proxy laps
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))

BANDS = 32
BAND_W = 0.25                       # texels a tick per band (15 km/h)
G_ONE = 128                         # G's unit: 1.0 accel0
G_FLOOR = 13                        # a band that begins below the top speed
                                    # still pulls a tenth (the old curve's
                                    # floor: a top speed inside a band is
                                    # reached)
LAUNCH_BANDS = 2                    # the bands under 0.5 texel a tick ...
LAUNCH_CAP = int(round(0.022 * 65536))  # ... pull at most this (traction)
SUB = 64                            # integration steps a band
NCLUTCH = 0.35                      # first gear: the clutch slips the engine
                                    # up to this share of its revs

# ---- engine characters: torque at n = 0, 1/16, ..., 1 of the redline ----------
CHARACTERS = {
    # a big lazy V8: torque from idle, falling away at the top
    "FLAT":  [0.91, 0.93, 0.95, 0.97, 0.98, 0.99, 1.00, 1.00, 1.00, 0.99, 0.98,
              0.96, 0.94, 0.92, 0.89, 0.86, 0.83],
    # an ordinary four
    "MID":   [0.68, 0.72, 0.76, 0.80, 0.84, 0.87, 0.90, 0.93, 0.96, 0.98, 0.99,
              1.00, 1.00, 0.99, 0.97, 0.95, 0.92],
    # a high-revving engine: little low down, everything at the top
    "PEAKY": [0.40, 0.44, 0.48, 0.53, 0.57, 0.62, 0.67, 0.72, 0.77, 0.82, 0.87,
              0.91, 0.95, 0.98, 1.00, 0.99, 0.96],
    # a turbo: lag, then boost and a long plateau
    "TURBO": [0.45, 0.48, 0.51, 0.55, 0.59, 0.64, 0.72, 0.84, 0.95, 1.00, 1.00,
              1.00, 1.00, 0.99, 0.97, 0.94, 0.90],
}


def tau(ch: str, n: float) -> float:
    t = CHARACTERS[ch]
    x = min(max(n, 0.0), 1.0) * 16.0
    i = min(int(x), 15)
    f = x - i
    return t[i] * (1.0 - f) + t[i + 1] * f


# ---- each car's engine and gearbox ---------------------------------------------
# name: character, R (the five gears' redline speeds as a share of the TOP
# level's top speed: fifth just past it, so the stock car is held by drag),
# J (rotating mass), ts (ticks a change takes), P and dk (fitted)
GEARBOX = {
    "PICO 13":     dict(ch="PEAKY", R=(0.27, 0.44, 0.61, 0.80, 1.04), J=0.035, ts=3, P=0.750, dk=0.9),
    "SPARRA RS":   dict(ch="MID",   R=(0.29, 0.47, 0.64, 0.82, 1.03), J=0.030, ts=3, P=0.733, dk=1.0),
    "HALCYON C":   dict(ch="MID",   R=(0.28, 0.46, 0.63, 0.81, 1.03), J=0.030, ts=3, P=0.629, dk=0.8),
    "BISON V8":    dict(ch="FLAT",  R=(0.36, 0.55, 0.72, 0.87, 1.05), J=0.040, ts=4, P=0.668, dk=0.8),
    "GLACIER X4":  dict(ch="TURBO", R=(0.30, 0.48, 0.65, 0.83, 1.03), J=0.030, ts=3, P=0.669, dk=0.9),
    "MERIDIAN GT": dict(ch="PEAKY", R=(0.31, 0.49, 0.66, 0.83, 1.02), J=0.025, ts=3, P=0.692, dk=0.9),
    "NOVALUX S":   dict(ch="TURBO", R=(0.33, 0.51, 0.67, 0.84, 1.02), J=0.025, ts=3, P=0.631, dk=0.9),
    "AEGIR LM":    dict(ch="PEAKY", R=(0.38, 0.55, 0.70, 0.85, 1.01), J=0.015, ts=2, P=0.578, dk=0.8),
}

# ---- the gearbox parts (a car's GEARBOX SLOT: 0 its own box, 1 its class's
# gearbox part fitted — CLOSE RATIOS on a class-C list, LIGHT FLYWHEEL on a
# class-B or A one; class S has none) ------------------------------------------
CLOSE_EXP = 0.70                    # the lower gears' redlines: R5 * (R/R5)^this
CLOSE_TOP = 0.98                    # ...and fifth, unpaired, runs out at this share
                                    # of the top speed (paired: 1.0)
FLY_J = 0.40                        # LIGHT FLYWHEEL: the rotating mass times this
FLY_TS = 0.50                       # ...and a change takes this share of the time

# ---- the final drive (a setting, not a part: STANDARD, SHORT, LONG) ------------
# Set per car in the tune shop (left / right), free, any time. A SHORT final
# multiplies every gear's ratio: more pull at every speed, every gear's
# redline (and the top speed) a little lower; a LONG one the other way. A
# lap is mostly top speed (TOP: 1-5 % of a lap a level; ACC 0.1-0.6 %), so
# the top-speed side is kept small and the pull side large: sized on the
# proxy so SHORT wins the street circuits (NEON HARBOR, GRAND CIRCUIT, and
# for the stronger cars PINE RIDGE) and LONG the fast ones (RED MESA, SAKURA
# RING, SUNSET BAY) by a few tenths — no setting quickest everywhere for
# any car, stock or at its ceiling (the record's table: design.md §1.1).
FINALS = ("STANDARD", "SHORT", "LONG")
FINAL_TOP = (1.0, 0.99, 1.01)       # the top speed (and every redline) times this
FINAL_PULL = (1.0, 1.12, 0.88)      # the pull at every speed times this


def gearbox(name: str, cls: str, slot: int, fin: int = 0, paired: bool = True) -> dict:
    """The gear set car `name` (class `cls`) drives with: its own, or with
    its class's gearbox part (slot 1), at final drive `fin`; `paired`: the
    close box with another part that raises TOP."""
    g = dict(GEARBOX[name])
    R = list(g["R"])
    R5 = R[4]
    if slot:
        if cls == "C":                  # CLOSE RATIOS
            top5 = 1.0 if paired else CLOSE_TOP
            R = [top5 * (r / R5) ** CLOSE_EXP for r in R[:4]] + [top5]
            # (the ratios stay as the stock box's: gear k's pull scales with
            # R5 / R[k] against the STOCK fifth below)
        elif cls in "BA":               # LIGHT FLYWHEEL
            g["J"] = g["J"] * FLY_J
            g["ts"] = g["ts"] * FLY_TS
    g["R"] = tuple(R)
    g["R5_stock"] = R5
    g["top"] = FINAL_TOP[fin]
    g["pull"] = FINAL_PULL[fin]
    return g


class Combo:
    """One (car, gearbox slot, final drive, TOP level): what the ROM holds."""

    def __init__(self, G, shifts, div, vmax88, gears, redline, vtop):
        self.G = G                      # 32 bytes, 128ths of accel0
        self.shifts = shifts            # the bands gears 2..5 begin at (32: never)
        self.div = div                  # each gear's redline speed, 8.8 / 16
        self.vmax88 = vmax88            # the top speed, 8.8
        self.gears = gears              # the gear in each band (1..5)
        self.redline = redline          # each gear's redline speed, texels a tick
        self.vtop = vtop


def combo(name: str, cls: str, stock_acc: int, slot: int, fin: int, top: int,
          vmax_of, accel0_of, stock_top: int = 0) -> Combo:
    g = gearbox(name, cls, slot, fin, paired=top > stock_top + 1)
    vmax = vmax_of(top) * g["top"]
    R = g["R"]
    R5s = g["R5_stock"]
    ratio = [R5s / r for r in R]
    mass = [1.0 + g["J"] * q * q for q in ratio]
    vr = [r * vmax for r in R]
    P = g["P"] * g["pull"]
    a0s = accel0_of(stock_acc)

    def thrust(k: int, v: float) -> float:
        n = v / vr[k]
        if k == 0:
            n = max(n, NCLUTCH)
        return P * tau(g["ch"], n) * ratio[k] / mass[k]

    # drag is the car's, not the box's: sized on its own fifth at the top speed
    ref5 = P * tau(g["ch"], 1.0 / R5s) * 1.0 / (1.0 + g["J"])
    dc = g["dk"] * ref5 / (vmax * vmax)

    def net(k: int, v: float) -> float:
        return thrust(k, v) - dc * v * v

    vtop = min(vmax, vr[4])             # fifth's redline may come first
    shifts = []
    k = 0
    for b in range(1, BANDS):
        v = b * BAND_W
        if k < 4 and (net(k + 1, v) >= net(k, v) or v + BAND_W > vr[k] * 1.0001):
            shifts.append(b)
            k += 1
    shifts += [BANDS] * (4 - len(shifts))
    G, gears = [], []
    for b in range(BANDS):
        gear = sum(1 for s in shifts if s <= b)
        gears.append(gear + 1)
        v0 = b * BAND_W
        if v0 >= vtop:
            G.append(0)
            continue
        hi = min(v0 + BAND_W, vtop)
        t = 0.0
        for i in range(SUB):
            v = v0 + (hi - v0) * (i + 0.5) / SUB
            a = net(gear, v) if v <= vr[gear] else 0.0
            t += (hi - v0) / SUB / max(a * a0s, 1e-6)
        if b in shifts:
            t += g["ts"]
        q = int(round((hi - v0) / t / a0s * G_ONE))
        G.append(max(G_FLOOR, min(255, q)))
    div = [int(round(r * 16.0)) for r in vr]
    assert all(1 <= d <= 255 for d in div), (name, div)
    vmax88 = int(round(vtop * 256.0))
    return Combo(G, shifts, div, vmax88, gears, vr, vtop)


def row(G, acc_a0: int, cap: int | None = None) -> list:
    """fgtr_stats: a car's acceleration row from its G row and its ACC
    level's accel0 (1/65536 texel a tick², u16) — (a0 * G) >> 7 as the
    console makes it (hi * G * 2 + (lo * G) >> 7), the launch bands capped."""
    out = []
    for b, q in enumerate(G):
        a = ((acc_a0 >> 8) * q << 1) + (((acc_a0 & 255) * q) >> 7)
        if b < LAUNCH_BANDS:
            a = min(a, LAUNCH_CAP if cap is None else cap)   # (new tracks: a profile's cap)
        out.append(a)
    return out


# ---- the fit: lap-neutral against the old curve, on a proxy -----------------------
def parabola_row(acc: int, top: int) -> list:
    """The curve every car drove by before int9 (32 bands, as the 16 the
    tables held): accel0 (1 - (v / vmax)^2), a tenth's floor below the top
    speed, the launch capped."""
    import gen_game_data as C
    vm = C.vmax(top)
    out16 = []
    for b in range(16):
        v = (b + 0.5) * 0.5
        r = min(v / vm, 1.0)
        a = C.accel0(acc) * (1.0 - r * r) if v < vm else 0.0
        if b * 0.5 < vm:
            a = max(a, 0.10 * C.accel0(acc))
        if b == 0:
            a = min(a, 0.022)
        out16.append(max(0, min(65535, int(round(a * 65536.0)))))
    return [out16[b >> 1] for b in range(BANDS)]


def proxy_laps(levels, accrow, vmax88, assets=None) -> list:
    """A follower alone on each circuit's line 0 at the car's own grip pace
    (lines_model's integer arithmetic): the fit's stand-in for the measured
    solo laps — it ranks a curve's lap within about 0.2 % of the console's."""
    import lines_model as LM
    import gen_game_data as C
    global _DATA
    if assets is not None and not isinstance(assets, (str, Path)):
        d = assets                          # a lines_model.Data already loaded
    elif assets is not None:
        d = LM.Data(Path(assets))
    else:
        if _DATA is None:
            _DATA = LM.Data()
        d = _DATA
    aispd = min(255, int(round(C.AI_PACE * math.sqrt(C.a_lat(levels[2]) / C.REF_A_LAT) * 256.0)) >> 1)
    # (int10) and its dirt pace (int9's AISPDD), for RED MESA's dry wash
    aispdd = min(255, int(round(C.AI_PACE * math.sqrt(C.a_lat_dirt(levels[2]) / C.REF_A_LAT_DIRT)
                                * 256.0)) >> 1)
    return [LM.predict(d.track(t), aispd, vmax88, accrow, 0, laps=2, aispdd=aispdd)[1] / 60.0
            for t in range(6)]


_DATA = None


def old_vmax88(top: int) -> int:
    import gen_game_data as C
    return max(0, min(65535, int(round(C.vmax(top) * 256.0))))


def deltas(name: str, levels, slot: int = 0, fin: int = 0, data=None, ref_levels=None) -> list:
    """per circuit, % : the proxy lap of car `name` at `levels` with this box
    against the old curve's at `ref_levels` (default the same levels)."""
    import gen_game_data as C
    m = next(i for i, c in enumerate(C.CARS) if c[0] == name)
    car = C.CARS[m]
    acc, top = levels[0], levels[1]
    cb = combo(name, car[1], car[6][0], slot, fin, top, C.vmax, C.accel0, car[6][1])
    new = proxy_laps(levels, row(cb.G, int(round(C.accel0(acc) * 65536))), cb.vmax88, data)
    rl = ref_levels or levels
    old = proxy_laps(rl, parabola_row(rl[0], rl[1]), old_vmax88(rl[1]), data)
    return [100.0 * (n / o - 1.0) for n, o in zip(new, old)]


def fit(name: str) -> tuple:
    """(P, dk, deltas): the thrust scale and drag share that put the stock
    car's proxy laps on the old curve's, the worst circuit as near as the
    grid of dk allows."""
    import gen_game_data as C
    car = next(c for c in C.CARS if c[0] == name)
    keep = dict(GEARBOX[name])
    best = None
    for dk in (0.6, 0.7, 0.8, 0.9, 1.0, 1.1):
        lo, hi = 0.2, 2.5
        for _ in range(20):
            mid = (lo + hi) / 2
            GEARBOX[name] = dict(keep, P=mid, dk=dk)
            d = deltas(name, car[6])
            if sum(d) / len(d) > 0:
                lo = mid
            else:
                hi = mid
        P = round((lo + hi) / 2, 3)
        GEARBOX[name] = dict(keep, P=P, dk=dk)
        d = deltas(name, car[6])
        if best is None or max(map(abs, d)) < max(map(abs, best[2])):
            best = (P, dk, d)
    GEARBOX[name] = keep
    return best


def main() -> int:
    import gen_game_data as C
    what = sys.argv[1] if len(sys.argv) > 1 else "show"
    names = sys.argv[2:] or [c[0] for c in C.CARS]
    if what == "fit":
        for n in names:
            P, dk, d = fit(n)
            print(f"{n:12s} P={P} dk={dk}  " + " ".join(f"{x:+.2f}" for x in d), flush=True)
        return 0
    for m, car in enumerate(C.CARS):
        if car[0] not in names:
            continue
        cls = car[1]
        acc, top = car[6][0], car[6][1]
        for slot in ((0, 1) if cls != "S" else (0,)):
            cb = combo(car[0], cls, acc, slot, 0, top, C.vmax, C.accel0, top)
            r = row(cb.G, int(round(C.accel0(acc) * 65536)))
            print(f"{car[0]:12s} slot {slot} shifts {cb.shifts} top {cb.vmax88} G {cb.G}")
            if what == "show":
                print("   row", r)
                if slot == 0:
                    print("   old", parabola_row(acc, top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
