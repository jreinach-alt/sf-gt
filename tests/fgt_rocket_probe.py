#!/usr/bin/env python3
"""fgt_rocket_probe.py — the rocket start under ONE console region. A helper
for tests/test_forge_gt_round4.py, not a test module.

A separate process because the emulator's region is fixed for the life of
the process (`SF_REGION`). For each way of pressing the throttle (B) through
the countdown — in race TICKS, 1/60 s on either console: the countdown's
US_TIMER is the tick count to the green — it reads, after every frame, the
race tick (US_TICKS) and the player's speed (CF_SPD), the rocket state
(US_RKT) and the boost left (US_BOOST), for the first second of racing.
Prints one `FGTRKT {json}` line: {case: {"ticks": [...], "spd": [...],
"rkt": n, "boost0": n, "ev_boost": frame or null}}.

    SF_REGION=pal python3 tests/fgt_rocket_probe.py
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
from machine import MemoryType  # noqa: E402

EV_BOOST = 1 << 10
DSP = MemoryType.SpcDspRegisters
SFX_VOICES = (6, 7)          # the sound effects' DSP voices (song channels G, H)

# When B is down, as a function of the tick the countdown is on (US_TIMER:
# 59 is the last beep's tick, 0 the green's). The window is 59..0.
CASES = {
    "inside": lambda t: t <= 30,                      # pressed half a second before the green
    "beep": lambda t: t <= 59,                        # pressed on the last beep's own tick
    "green": lambda t: t <= 0,                        # pressed on the green's own tick
    "before": lambda t: t <= 61,                      # pressed two ticks before the last beep, held
    "after": lambda t: False,                         # pressed after the green (B from the first racing frame)
    "mash": lambda t: t <= 30 and not 20 <= t <= 25,  # pressed, let go, pressed again in the window
    "letgo": lambda t: 10 <= t <= 30,                 # pressed in the window, let go before the green
}


def run(case: str) -> dict:
    held = CASES[case]
    with Session() as s:
        D.on_grid(s, event=2, model=2)               # the oval's long start straight
        D.rivals_away(s)
        out = {"ticks": [], "spd": [], "ev_boost": None}
        frame = 0
        while s.g.race("US_PHASE") == 0:
            # the frame's first tick sees US_TIMER - 1; a PAL frame's second
            # tick sees the same pad (no new press), so the level matters, not
            # which tick of the frame takes it
            t = s.g.race("US_TIMER") - 1
            s.m.advance(1, pad1={"b": True} if held(t) else {})
        out["rkt"] = s.u16("US_RKT", "race")
        out["boost0"] = s.u16("US_BOOST", "race")
        out["voices"] = []                        # per frame after the green: the two
        out["ev_frame"] = None                    # effect voices' (src, pitch, env)
        while s.g.race("US_TICKS") < 200 + 60:
            s.m.advance(1, pad1={"b": True})
            frame += 1
            if s.g.race("US_EV") & EV_BOOST and out["ev_boost"] is None:
                out["ev_boost"] = s.g.race("US_TICKS")
                out["ev_frame"] = frame
            out["ticks"].append(s.g.race("US_TICKS"))
            out["spd"].append(s.g.cars()[0]["SPD"])
            r = s.m.read_bytes(DSP, 0, 128)
            out["voices"].append([(r[v * 16 + 4], r[v * 16 + 2] | (r[v * 16 + 3] << 8), r[v * 16 + 8])
                                  for v in SFX_VOICES])
        return out


def main() -> int:
    region = os.environ.get("SF_REGION", "ntsc").strip().lower() or "ntsc"
    only = sys.argv[1:] or list(CASES)
    out = {"region": region}
    for case in only:
        out[case] = run(case)
    print("FGTRKT " + json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
