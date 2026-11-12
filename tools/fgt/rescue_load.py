#!/usr/bin/env python3
"""rescue_load.py — the costliest frames the game has: the ones after a rescue.

    python3 tools/fgt/rescue_load.py              # NTSC
    SF_REGION=pal python3 tools/fgt/rescue_load.py

The scenario is audit-2's (N2): the throttle held from the lights on the first
event with the full grid, no pokes to the car — it runs wide, is held against
a barrier and rescued. A rescue moves the camera at once, so the map streamer
and the cars' redraw both peak in the frames after it. The player's stuck
counter is nudged by k = 0..4 ticks (a test aid that only moves WHEN the
rescue fires, so it lands on every phase of the cars' turn-taking and, on PAL,
of the five-frame tick cycle). Reports the worst frame in the forty after the
rescue, in scanlines of work (the frame is 262 lines on NTSC, 312 on PAL),
and whether any frame was dropped. Design record §5 quotes its output.
"""
from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import fgt_drive as D  # noqa: E402,F401
from fgt_drive import Session, W  # noqa: E402
import play  # noqa: E402

STUCK = play.FIELDS.index("STUCK") * 12


def main() -> int:
    region = os.environ.get("SF_REGION", "ntsc").lower()
    overall, dropped_all = 0, 0
    for k in range(5):
        with Session() as s:
            g = s.g
            g.boot_to_home()
            g.poke_career(credits=0, model=2, prog=11)
            g.enter_event(0, settle=1)
            lines = 312 if s.m.read_u16(W, s.at("ES_RGN_PAL")) else 262
            fr = s.at("US_FRAMES", "race")
            prev, nudged, since, costs, dropped = None, False, None, [], 0
            for _f in range(2200):
                c = g.cars()[0]
                if not nudged and k and g.race("US_PHASE") == 1 and c["STUCK"] >= 20 + k:
                    s.m.write_bytes(W, s.at("US_CARS", "race") + STUCK, struct.pack("<H", c["STUCK"] - k))
                    nudged = True
                s.m.advance(1, pad1={"b": True})
                now = s.m.read_u16(W, fr)
                if prev not in (None, 0) and now not in ((prev + 1) & 0xFFFF, 0):
                    dropped += 1
                prev = now
                v = s.m.read_u16(W, s.at("US_LOAD_V"))
                cost = v - 225 if v >= 225 else v + lines - 225
                if since is None and g.race("US_EV") & (1 << 9):
                    since = 0
                if since is not None:
                    costs.append(cost)
                    since += 1
                    if since > 40:
                        break
            if not costs:
                print(f"{region} nudge {k}: no rescue in 2,200 frames")
                return 1
            overall, dropped_all = max(overall, max(costs)), dropped_all + dropped
            print(f"{region} nudge {k}: worst frame after the rescue {max(costs)} of {lines} lines "
                  f"({max(costs) * 100 / lines:.1f} %), {costs.index(max(costs))} frames after it; "
                  f"dropped {dropped}", flush=True)
    print(f"{region}: worst {overall} of {lines} ({overall * 100 / lines:.1f} %), dropped {dropped_all}")
    return 0 if dropped_all == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
