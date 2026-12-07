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
SURF_GRASS, SURF_SAND, SURF_WALL, SURF_DIRT = 2, 3, 4, 7


def offroad(surf: int) -> bool:
    """grass or sand (or a wall): what halves the grip and the pull — never
    dirt (int9), which is the circuit."""
    return SURF_GRASS <= surf <= SURF_WALL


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

    def __init__(self, lv, model: int, slot: int = 0, final: int = 0, profile: int = 0):
        """`profile` (new tracks): the layout's road physics — 0 tarmac, 1
        cobble, 2 ice (CAT.PROFILES): its grip table, the pull and the brakes
        at its eighths, its four slide angles."""
        blob, off = CAT.tables()
        acc, top, grip, brk, hnd = lv
        w = lambda o, n: list(struct.unpack_from(f"<{n}H", blob, o))  # noqa: E731
        P = CAT.PROFILE[CAT.PROFILES[profile]]
        self.profile = profile
        self.acc, self.vmax = CAT.accel_row(model, acc, top, slot, final, profile)
        gkey = "GRIP" + ("" if profile == 0 else CAT.PROFILES[profile][0].upper())
        self.grip = w(off[gkey] + grip * 2 * CAT.BANDS, CAT.BANDS)
        self.grip_dirt = w(off["GRIPD"] + grip * 2 * CAT.BANDS, CAT.BANDS)        # (int9)
        self.steer = w(off["STEER"] + hnd * 2 * CAT.BANDS, CAT.BANDS)
        self.brake = ((w(off["BRAKE"] + brk * 2, 1)[0] >> 8) * P["brake8"]) >> 3
        self.slip_max = int(round(P["max"] / 360.0 * 65536))
        self.slip_hold = int(round(P["hold"] / 360.0 * 65536))
        self.slip_free = int(round(P["free"] / 360.0 * 65536))
        self.slip_back = int(round(P["back"] / 360.0 * 65536))
        self.slip_hold_dirt = int(round(CAT.SLIP_HOLD_DIRT_DEG / 360.0 * 65536))
        self.slip_free_dirt = int(round(CAT.SLIP_FREE_DIRT_DEG / 360.0 * 65536))
        self.grass = (int(round(CAT.GRASS_CAP * 256)), int(round(CAT.GRASS_DRAG * 256)))
        self.sand = (int(round(CAT.SAND_CAP * 256)), int(round(CAT.SAND_DRAG * 256)))


def mirror(st: dict, joy: int, T: Rows) -> dict:
    """One race tick of the player's car: the driving model, restated.

    st: SPD (8.8), SPF (8 more fraction bits), H, VD (65536 = a turn), SURF
    (the surface the car stood on when the tick began: road 0, kerb 1, grass
    2, sand 3, dirt 7 (int9) — the kernel folds the art's other road codes,
    start line and painted run-off, into 0 when it reads the world, and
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
    dirt = surf == SURF_DIRT
    if dirt:
        g = T.grip_dirt[band]                    # (int9) dirt: its own row
    else:
        g = T.grip[band] >> 1 if offroad(surf) else T.grip[band]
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
        hold = T.slip_hold_dirt if dirt else T.slip_hold
        if (joy & JOY_A) or offroad(surf):
            slip = min(slip, T.slip_max)
        elif slip > hold:
            slip = max(hold, slip - T.slip_back)
        h = (vd + sign * slip) & 0xFFFF
        free = T.slip_free_dirt if dirt else T.slip_free
        spd = max(0, spd - (max(0, slip - free) >> 7))
    # ---- throttle, brake, coast ---------------------------------------------
    if joy & JOY_Y:
        b = T.brake - ((3 * T.brake + 8) >> 4) if dirt else T.brake    # (int9: 13/16, rounded)
        spd = max(0, spd - b)
    elif joy & JOY_B:
        a = T.acc[band]
        if offroad(surf):
            a >>= 1
        elif dirt:
            a -= a >> 2                          # (int9: three quarters)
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
