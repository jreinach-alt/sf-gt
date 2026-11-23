#!/usr/bin/env python3
"""fgt_units_probe.py — a new career's unit of speed under ONE console region.
A helper for tests/test_forge_gt_region.py, not a test module.

A separate process because the emulator's region is fixed for the life of the
process (`SF_REGION`, read once by vendor/mesen_runner.py); the test forks one
probe per region. Prints one `FGTUNITS {json}` line.

Three power-ons on one battery:
  1. a virgin battery: DRIVERS -> NEW DRIVER -> HOME, a new career. The
     options byte in work RAM and in its battery slot; the career's car on a
     grid, the HUD's unit label as the text layer in VRAM spells it.
  2. the battery kept: the same career, its SPEED changed on OPTIONS (saved
     at once, as the page does).
  3. the battery kept: the career again: the options byte as saved, and the
     unit on the HUD — the region's default must not have overridden it.
  4. the battery kept: a DEBUG session (the title's code): its fresh DBG
     career's options byte.

    SF_REGION=pal python3 tests/fgt_units_probe.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
import play  # noqa: E402


def hud_unit(s: Session) -> str:
    """The race HUD's unit label as the text layer in VRAM holds it."""
    row = s.text_rows()[2]
    units = [u for u in ("KM/H", "MPH") if u in row]
    return units[0] if len(units) == 1 else f"? {row!r}"


def race_unit(s: Session) -> str:
    s.g.poke_career(credits=50000, model=0, prog=11)
    s.g.enter_event(0)
    s.m.advance(30)
    assert s.g.scene() == D.SCENE_RACE
    return hud_unit(s)


def slot0(s: Session) -> bytes:
    at = s.at("ES_S_FGT_SAVE_RAM")
    return s.battery_bytes()[at:at + play.SV_SIZE]


def main() -> int:
    region = os.environ.get("SF_REGION", "").strip().lower() or "auto"
    opt = play.SV_OPT
    out = dict(region=region)
    with Session() as s:
        s.g.boot_to_home(slot=0, name="NEW")
        out["pal_flag"] = s.m.read_u16(W, s.at("ES_RGN_PAL"))
        out["new_opt"] = s.g.sav()[opt]
        out["new_opt_battery"] = slot0(s)[opt]
        out["new_hud"] = race_unit(s)
    with Session(battery="keep") as s:
        s.g.boot_to_home(slot=0)
        out["kept_opt_before"] = s.g.sav()[opt]
        s.g.home_pick(play.HOME_OPTIONS)
        s.g.tap("a")                            # SPEED: the other unit
        out["changed_opt"] = s.g.sav()[opt]
        out["changed_opt_battery"] = slot0(s)[opt]
    with Session(battery="keep") as s:
        s.g.boot_to_home(slot=0)
        out["kept_opt"] = s.g.sav()[opt]
        out["kept_hud"] = race_unit(s)
    with Session(battery="keep") as s:
        from test_forge_gt_frontend import start_debug
        start_debug(s)
        assert bytes(s.g.sav()[play.SV_NAME:play.SV_NAME + 3]) == b"DBG"
        out["debug_opt"] = s.g.sav()[opt]
    print("FGTUNITS " + json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
