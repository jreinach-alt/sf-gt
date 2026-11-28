#!/usr/bin/env python3
"""fgt_spin_probe.py — one whole race with a player's mistake, under ONE console
region: the cost of every frame where the rivals meet the spun car. A helper for
tests/test_forge_gt_spin_frames.py, not a test module.

A separate process because the emulator's region is fixed for the life of the
process (`SF_REGION`, read once by vendor/mesen_runner.py). Prints one
`FGTSPIN {json}` line.

    SF_REGION=pal python3 tests/fgt_spin_probe.py EVENT [MISTAKE_TICKS]

The race is the balance record's (tools/fgt/field_sweep.race: the stock class
car, the `sweep` driver) with its scripted mistake: at half of lap 1 the pad
brakes the car to rest and leaves it there MISTAKE_TICKS (150) race ticks, then
races on — the rivals behind come up on a car at rest and go round it
(fgt_lines.asm fgtl_round_far, the way round's search). What it reads after
every race frame: the frame's cost (US_LOAD_V, the scanline the main loop
finished the frame's work on, as play.Career.drive reads it), US_FRAMES (it
must step by one: a frame the main loop overran is one it did not count), and
every rival's CF_PASS (PS_ROUND: going round the player's car — the evidence
that the frames read are the ones the way round runs on).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
sys.path.insert(0, str(SUPERFORGE / "vendor"))
import field_sweep as FS  # noqa: E402
import play  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402

W = MemoryType.SnesWorkRam
PS_ROUND = 1024                     # fgt_lines.asm: PS_BACK 256 << 2 (PS_PUSH, then PS_ROUND)


class Watched(Machine):
    """field_sweep.race's Machine, read after every frame the race runs."""
    g = None
    syms = None
    lines = 262
    frames_prev = None
    rows = []                       # (race tick, cost, rivals going round)
    dropped = []                    # (race frame, race tick): US_FRAMES did not step by one

    def advance(self, k=1, pad1=None, **kw):
        r = super().advance(k, pad1=pad1, **kw)
        W_ = Watched
        if W_.g is None:
            try:
                W_.g = play.Career(self)
            except Exception:
                pass
            return r
        g = W_.g
        try:
            racing = g.scene() == 2 and g.race("US_PHASE") in (1, 2) and not g.race("US_PAUSE")
        except Exception:
            racing = False
        if not racing:
            W_.frames_prev = None
            return r
        if W_.syms is None:
            W_.syms = {"load": g.sym("US_LOAD_V")["start"], "frames": g.sym("US_FRAMES", "race")["start"]}
            W_.lines = 312 if self.read_u16(W, g.sym("ES_RGN_PAL")["start"]) else 262
        fr = self.read_u16(W, W_.syms["frames"])
        if W_.frames_prev is not None and fr != (W_.frames_prev + 1) & 0xFFFF:
            W_.dropped.append((len(W_.rows), g.race("US_TICKS")))
        W_.frames_prev = fr
        v = self.read_u16(W, W_.syms["load"])
        cost = v - 225 if v >= 225 else v + W_.lines - 225
        cars = g.cars()
        W_.rows.append((g.race("US_TICKS"), cost, [i for i in range(1, len(cars)) if cars[i]["PASS"] & PS_ROUND]))
        return r


def main() -> int:
    event = int(sys.argv[1])
    mistake = int(sys.argv[2]) if len(sys.argv) > 2 else 150
    FS.Machine = Watched
    summary = FS.race(event, 0, laps=True, mistake=mistake)
    rows = Watched.rows
    lines = Watched.lines
    rounding = [k for k, row in enumerate(rows) if row[2]]
    # the frames the way round runs on: from a second before the first rival
    # went round the spun car to a second after the last
    lo, hi = (max(0, rounding[0] - 60), min(len(rows), rounding[-1] + 60)) if rounding else (0, 0)
    near = sorted(((rows[k][1], k, rows[k][0]) for k in range(lo, hi)), reverse=True)[:5]
    top = sorted(((row[1], k, row[0]) for k, row in enumerate(rows)), reverse=True)[:5]
    out = dict(region=os.environ.get("SF_REGION", "ntsc") or "ntsc", event=event, mistake=mistake,
               lines=lines, frames=len(rows), dropped=Watched.dropped,
               worst=max(row[1] for row in rows), top=top,
               round_frames=len(rounding), round_cars=sorted({i for row in rows for i in row[2]}),
               near_worst=near[0][0] if near else None, near_top=near,
               mistake_line=[ln for ln in summary.splitlines() if "mistake" in ln])
    print("FGTSPIN " + json.dumps(out), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
