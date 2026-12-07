#!/usr/bin/env python3
"""cone_cost.py — what the cones cost the player's car a race tick, measured.

    make forge_gt_coneprof
    python3 tools/fgt/cone_cost.py [--event 6] [--frames 2400]
    python3 tools/fgt/cone_cost.py --event 0          # a layout with no cones

The cone test is one far call a tick from fgtr_car (`jsl fgtn_tick_far`,
engine/features/fgt_floor/fgt_cones.asm). The profiling build (FGT_CONEPROF:
build/fgt_coneprof/forge_gt.sfc, the game with four beam stamps and nothing
else) latches the PPU's line and dot before the call and after it (stamps 0
and 1), and twice more with nothing between (2 and 3: a stamp's own cost,
taken off). A dot is 4 master clocks, a line 1364; a FastROM cycle is 6
master clocks and a work-RAM cycle 8. Measured on the emulator, every tick
of a driven lap; nothing is estimated.

The driver is the sweep's (field_sweep pad_for) with a nudge toward the
cones now and then, so the samples are a lap as it is driven: ticks nowhere
near a cone (the flag test and one compare), ticks with the knocked list in
use (two entries looked at), ticks on a cone or beside one (the three points
read; a knock).

Prints, by kind of tick: the count, the least, the median and the most, in
master clocks, scanlines, and FastROM cycles (master clocks / 6: an upper
bound on the cycles, since a RAM cycle is 8).
"""
from __future__ import annotations

import argparse
import json
import statistics
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "vendor"))
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
from machine import Machine, MemoryType  # noqa: E402
import play  # noqa: E402
import field_sweep as FS  # noqa: E402
import builds  # noqa: E402

W = MemoryType.SnesWorkRam
LINE, DOT = 1364, 4
PROF_ROM = ROOT / "build" / "fgt_coneprof" / "forge_gt.sfc"


def stamps(m, at: int) -> list:
    """[(line, dot)] x 4 from US_PROF."""
    raw = m.read_bytes(W, at, 16)
    return [struct.unpack_from("<HH", raw, i * 4) for i in range(4)]


def span(a, b, lines: int) -> int:
    """master clocks from stamp a to stamp b (the same frame, or across its end)."""
    dv = (b[0] - a[0]) % lines
    return dv * LINE + (b[1] - a[1]) * DOT


def measure(event: int, frames: int) -> dict:
    kinds = {"no cones on the layout": [], "list empty, not near a cone": [],
             "list in use, not near a cone": [], "on or beside a cone": [], "a knock": []}
    with Machine(str(PROF_ROM)) as m:
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(model=builds.CLASS_CAR[event], prog=11)
        g.enter_event(event)
        for _ in range(900):
            if g.race("US_PHASE") == 1:
                break
            m.advance(1)
        path = g.load_path(g.g8("US_TRACK"))
        state = {"driver": "late", "side": 0, "hold": 0, "flip": 0}
        sym = lambda n, sc="race": g.sym(n, sc)["start"]                      # noqa: E731
        prof = g.sym("US_PROF")["start"]
        lines = 312 if m.read_u16(W, g.sym("ES_RGN_PAL")["start"]) else 262
        lflags = m.read_u16(W, sym("US_LFLAGS"))
        for f in range(frames):
            pad, _ = FS.pad_for(g, g.cars(), path, state)
            if (f // 150) % 3 == 2 and f % 3 == 0:
                pad["left"] = True            # (wander: some ticks by the cones)
                pad.pop("right", None)
            live = m.read_u16(W, sym("US_CNLIVE")) if lflags & 2 else 0
            m.advance(1, pad1=pad)
            if g.race("US_PHASE") != 1:
                break
            s = stamps(m, prof)
            cost = span(s[0], s[1], lines) - span(s[2], s[3], lines)
            now = m.read_u16(W, sym("US_CNLIVE")) if lflags & 2 else 0
            sraw = m.read_u16(W, sym("US_SRAW"))
            ev = g.race("US_EV")
            if not lflags & 2:
                kinds["no cones on the layout"].append(cost)
            elif ev & (1 << 11):
                kinds["a knock"].append(cost)
            elif sraw >= 9:
                kinds["on or beside a cone"].append(cost)
            elif live or now:
                kinds["list in use, not near a cone"].append(cost)
            else:
                kinds["list empty, not near a cone"].append(cost)
    return kinds


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--event", type=int, default=6)
    ap.add_argument("--frames", type=int, default=2400)
    ap.add_argument("--json")
    a = ap.parse_args()
    if not PROF_ROM.exists():
        raise SystemExit("make forge_gt_coneprof first")
    kinds = measure(a.event, a.frames)
    out = {}
    for k, v in kinds.items():
        if not v:
            continue
        med = int(statistics.median(v))
        out[k] = dict(n=len(v), least=min(v), median=med, most=max(v))
        print(f"{k:30s} n {len(v):5d}  least {min(v):5d}  median {med:5d}  most {max(v):5d} master clocks"
              f"  = {min(v) / LINE:.2f} / {med / LINE:.2f} / {max(v) / LINE:.2f} lines"
              f"  = at most {min(v) // 6} / {med // 6} / {max(v) // 6} cycles")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
