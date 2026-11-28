#!/usr/bin/env python3
"""fgt_orbit_probe.py — the finish orbit's with/without race, by race tick
(a helper for tests/test_forge_gt_orbit.py, not a test module; one console a
process: SF_REGION is read once, at the emulator's start).

    SF_REGION=pal python3 tests/fgt_orbit_probe.py

(int22, the int21 audit-1 L-6) The orbit test's equivalence check compares
the race frame by frame on NTSC. On PAL a frame may run two race ticks, and
the orbit's dearer hold may change WHICH frames do without changing any
tick's result, so here the record is keyed by the race tick each frame ended
on (US_TICKS): every car's X/Y/FX/FY/H/SPD/LAP/PLACE/WP, the place, US_DONE
and the clock; then RESULTS' text and the credits. Prints one `FGTORB {json}`
line: both records and the console's region.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

KEYS = ("X", "Y", "FX", "FY", "H", "SPD", "LAP", "PLACE", "WP")


def record(orbx: bool) -> dict:
    out = {"ticks": {}, "orb": 0, "two": 0}
    with Session() as s:
        D.on_grid(s, event=0, credits=1000, prog=0)
        D.to_green(s)
        s.m.write_bytes(W, s.at("US_LAPS"), bytes((1,)))
        if orbx:
            s.m.write_bytes(W, s.at("US_ORBX", "race"), struct.pack("<H", 1))
        out["pal"] = s.m.read_u16(W, s.at("ES_RGN_PAL"))
        last = [None]

        def hook(_f, g):
            t = g.race("US_TICKS")
            if last[0] is not None and t - last[0] == 2:
                out["two"] += 1
            last[0] = t
            out["ticks"][t] = [g.race("US_PLACE"), g.race("US_DONE"),
                               list(struct.unpack("<3H", s.m.read_bytes(W, s.at("US_CLOCK", "race"), 6))),
                               [[c[k] for k in KEYS] for c in g.cars()]]
            out["orb"] += bool(g.race("US_ORB"))

        out["place"], _f, _l = s.g.drive(on_frame=hook)
        s.g.wait_scene(D.SCENE_MENU, settle=60)
        rows = s.text_rows()
        out["results"] = rows[2] + "\n" + "\n".join(rows[21:27])
        out["credits"] = s.g.credits()
    return out


if __name__ == "__main__":
    a, b = record(False), record(True)
    print("FGTORB " + json.dumps({"with": a, "without": b}), flush=True)
