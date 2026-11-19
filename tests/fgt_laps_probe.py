#!/usr/bin/env python3
"""fgt_laps_probe.py — one whole race under ONE console region: its lap
splits as the game stored them, the line crossings as the emulator saw them,
the cost of every frame, and the RESULTS page's lap board. A helper for
tests/test_forge_gt_laptimes.py, not a test module.

A separate process because the emulator's region is fixed for the life of the
process (`SF_REGION`, read once by vendor/mesen_runner.py). Prints one
`FGTLAPS {json}` line.

    SF_REGION=pal python3 tests/fgt_laps_probe.py EVENT [SHOT.png]

What it reads, after every frame of the race (from the green to the scene's
change to RESULTS): car 0's CF_LAP (laps begun), the race clock (frames,
seconds, minutes — the HUD's own), the race's tick count, and the frame's
cost (US_LOAD_V, the scanline the main loop finished on, as lines of work).
A frame in which CF_LAP has gone up is a CROSSING frame; the clock read after
it is the race time at that line (on NTSC exactly: one tick a frame; on PAL a
two-tick frame may hold one more tick than the crossing's).
"""
from __future__ import annotations

import json
import os
import struct
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
from field_design import CLASS_CAR  # noqa: E402


def clock_ticks(s: Session) -> int:
    fr, sec, mn = struct.unpack("<3H", s.m.read_bytes(W, s.at("US_CLOCK", "race"), 6))
    return (mn * 60 + sec) * 60 + fr


def main() -> int:
    event = int(sys.argv[1])
    shot = sys.argv[2] if len(sys.argv) > 2 else None
    out = dict(region=os.environ.get("SF_REGION", "ntsc") or "ntsc", event=event)
    with Session() as s:
        g = s.g
        g.boot_to_home(name="LAP")
        g.poke_career(credits=1000, model=CLASS_CAR[event], prog=event)
        g.enter_event(event, settle=2)
        lines = 312 if s.m.read_u16(W, s.at("ES_RGN_PAL")) else 262
        load = s.at("US_LOAD_V")
        frames = []                         # (lap, clock ticks, race ticks, cost)

        def on_frame(f, g):
            # the state after the frame before this one
            if g.race("US_PHASE") == 0:
                return
            v = s.m.read_u16(W, load)
            cost = v - 225 if v >= 225 else v + lines - 225
            frames.append((g.cars()[0]["LAP"], clock_ticks(s), g.race("US_TICKS"), cost))

        place, _f, _laps = g.drive(on_frame=on_frame, unstick=600)
        out.update(lines=lines, place=place, dropped=g.dropped, worst=g.worst_v)
        crossings = []
        for i in range(1, len(frames)):
            if frames[i][0] > frames[i - 1][0]:
                crossings.append(dict(lap=frames[i][0], clock=frames[i][1],
                                      ticks_in_frame=frames[i][2] - frames[i - 1][2],
                                      cost=frames[i][3],
                                      around=[c for _l, _c, _t, c in frames[max(0, i - 30):i + 30]]))
        out["crossings"] = crossings
        out["costs"] = [c for _l, _c, _t, c in frames]
        g.wait_scene(D.SCENE_MENU)
        s.m.advance(40)
        out["lapt"] = list(struct.unpack("<6H", s.m.read_bytes(W, s.at("US_LAPT"), 12)))
        out["lapn"] = s.u8("US_LAPN")
        fr, sec, mn = struct.unpack("<3H", s.m.read_bytes(W, s.at("US_RES_TIME"), 6))
        out["res_time"] = (mn * 60 + sec) * 60 + fr
        out["res_rec"] = s.u8("US_RES_REC")
        out["track"] = s.u8("US_TRACK")
        out["rows"] = s.text_rows()
        out["attrs"] = [[s.text_attr(r, c) for c in range(32)] for r in range(28)]
        sav = s.g.sav()
        out["sav"] = list(sav)
        out["rec"] = list(s.m.read_bytes(W, s.at("US_REC"), s.sym("US_REC")["size"]))
        out["battery"] = list(s.battery_bytes()[:512])
        if shot:
            s.screenshot(Path(shot))
    print("FGTLAPS " + json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
