"""fgt_model.py — the SUPERFORGE GT driving model, restated in Python.

Not a test module. `mirror()` is one race tick of the player's car written
out from the model's description (tools/fgt/gen_game_data.py's docstring and
engine/features/fgt_race), and `Rows` is the set of stat-table rows a car's
levels select. tests/test_forge_gt_tuning.py steps it beside the ROM;
tests/test_fgt_tools.py uses it to ask what the tables MEAN (does every TOP
level have its own top speed?) without a console.

The levels come from the catalogue source (CARS / PARTS), never from the ROM.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
import gen_game_data as CAT  # noqa: E402

JOY_B, JOY_Y, JOY_LEFT, JOY_RIGHT, JOY_A = 1 << 15, 1 << 14, 1 << 9, 1 << 8, 1 << 7
SURF_GRASS, SURF_SAND = 2, 3


def levels(model: int, parts=()) -> list:
    """The car's levels with these parts in its mask (tuning phase 1 and its
    remediation): a part whose tier does not fit the car's class counts for
    nothing; the rest add up; each level is held between 0 and the car's
    ceiling. Restated here from the catalogue's tables (CAT.TIERS,
    CAT.ceilings), not by calling the generator's own tuned_levels."""
    cls = CAT.CARS[model][1]
    lv = list(CAT.CARS[model][6])
    for p in parts:
        if cls in CAT.TIERS[CAT.PARTS[p][6]]:
            lv = [a + b for a, b in zip(lv, CAT.PARTS[p][3])]
    return [min(c, max(0, v)) for v, c in zip(lv, CAT.ceilings(model))]


def slot(model: int, parts=()) -> int:
    """The car's gearbox slot (int9): 1 when a gearbox part its class takes
    is fitted. Restated from the catalogue: a GEARBOX part on its list."""
    cls = CAT.CARS[model][1]
    return int(any(cls in CAT.TIERS[CAT.PARTS[p][6]] and CAT.PARTS[p][1] == "GEARBOX" for p in parts))


class Rows:
    """The rows car `model` with these levels and this gearbox slot drives
    by: its acceleration row and top speed are its engine and gearbox's
    (tools/fgt/gearing.py, built at the race's arm: CAT.accel_row), the rest
    the stat tables' rows the levels select."""

    def __init__(self, lv, model: int, slot: int = 0, final: int = 0):
        blob, off = CAT.tables()
        acc, top, grip, brk, hnd = lv
        w = lambda o, n: list(struct.unpack_from(f"<{n}H", blob, o))  # noqa: E731
        self.acc, self.vmax = CAT.accel_row(model, acc, top, slot, final)
        self.grip = w(off["GRIP"] + grip * 2 * CAT.BANDS, CAT.BANDS)
        self.steer = w(off["STEER"] + hnd * 2 * CAT.BANDS, CAT.BANDS)
        self.brake = w(off["BRAKE"] + brk * 2, 1)[0] >> 8
        self.slip_max = int(round(CAT.SLIP_MAX_DEG / 360.0 * 65536))
        self.slip_hold = int(round(CAT.SLIP_HOLD_DEG / 360.0 * 65536))
        self.slip_free = int(round(CAT.SLIP_FREE_DEG / 360.0 * 65536))
        self.slip_back = int(round(CAT.SLIP_BACK_DEG / 360.0 * 65536))
        self.grass = (int(round(CAT.GRASS_CAP * 256)), int(round(CAT.GRASS_DRAG * 256)))
        self.sand = (int(round(CAT.SAND_CAP * 256)), int(round(CAT.SAND_DRAG * 256)))


def mirror(st: dict, joy: int, T: Rows) -> dict:
    """One race tick of the player's car: the driving model, restated.

    st: SPD (8.8), SPF (8 more fraction bits), H, VD (65536 = a turn), SURF
    (the surface the car stood on when the tick began: road 0, kerb 1, grass
    2, sand 3 — the kernel folds the art's other road codes, start line and
    painted run-off, into 0 when it reads the world, and
    tests/test_forge_gt_race_rules.py checks THAT against the art bible).
    """
    spd, spf, h, vd, surf = st["SPD"], st["SPF"], st["H"], st["VD"], st["SURF"]
    band = min(spd >> 6, CAT.BANDS - 1)
    # ---- the pad: the nose turns at the handling row's rate -----------------
    # (on the handbrake the nose comes round half as fast again)
    rate = T.steer[band] + (T.steer[band] >> 1) if joy & JOY_A else T.steer[band]
    if joy & JOY_LEFT:
        h = (h - rate) & 0xFFFF
    if joy & JOY_RIGHT:
        h = (h + rate) & 0xFFFF
    # ---- grip: the direction of travel follows, as fast as the tyres allow --
    g = T.grip[band] >> 1 if surf >= SURF_GRASS else T.grip[band]
    d = (h - vd) & 0xFFFF
    sign = 1
    if d >= 0x8000:
        d, sign = 0x10000 - d, -1
    if d <= g:
        vd = h
    else:
        slip = d - g
        vd = (vd + sign * g) & 0xFFFF
        # a slide needs the HANDBRAKE, or grass under the car: on the road and
        # off it the nose leads by SLIP_HOLD at most, and a slide left over
        # comes back to that SLIP_BACK a tick
        if (joy & JOY_A) or surf >= SURF_GRASS:
            slip = min(slip, T.slip_max)
        elif slip > T.slip_hold:
            slip = max(T.slip_hold, slip - T.slip_back)
        h = (vd + sign * slip) & 0xFFFF
        spd = max(0, spd - (max(0, slip - T.slip_free) >> 7))
    # ---- throttle, brake, coast ---------------------------------------------
    if joy & JOY_Y:
        spd = max(0, spd - T.brake)
    elif joy & JOY_B:
        a = T.acc[band] >> 1 if surf >= SURF_GRASS else T.acc[band]
        t = a + spf
        spf = t & 255
        spd = min(spd + (t >> 8), T.vmax)
    elif spd:
        spd -= 1
    if joy & JOY_A:                              # the handbrake: half the brakes' rate
        spd = max(0, spd - (T.brake >> 1))
    # ---- the surface's drag ---------------------------------------------------
    for code, (cap, drag) in ((SURF_GRASS, T.grass), (SURF_SAND, T.sand)):
        if surf == code and spd >= cap:
            spd -= drag
    return dict(SPD=spd, SPF=spf, H=h, VD=vd)
