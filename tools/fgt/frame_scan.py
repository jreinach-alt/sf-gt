#!/usr/bin/env python3
"""frame_scan.py — the dearest frames of a whole race, on one console.

    python3 tools/fgt/frame_scan.py 9                    # WORLD GP 1, NTSC
    SF_REGION=pal python3 tools/fgt/frame_scan.py 4 --seconds 60
    python3 tools/fgt/frame_scan.py 9 --frozen DIR       # a copy of build/

The region probe (tests/fgt_region_probe.py) measures fixed moments: the
start and the forty frames after a SELECT. Audit-6 (A6-3) scanned whole
races instead and found the dearest frames elsewhere: mid-race, a PAL
two-tick frame with the pack together on RED MESA — one over 95 % and one
that overran. This walks a race with the sweep's scripted driver
(tools/fgt/field_sweep.py) and reads, after every frame:

  * `US_LOAD_V` — the scanline the frame's work ended on, as lines of work
    (the frame is 262 lines on NTSC, 312 on PAL);
  * `US_FRAMES` — which must step by exactly one: a frame whose work runs
    past the next VBlank is NOT counted, and reads as a cheap frame (its
    work ended early in the next one), so the cost alone cannot see an
    overrun.

Prints the dearest frames and the dropped ones; `scan()` returns them for
tests/fgt_region_probe.py.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "vendor"))
import field_sweep as FS  # noqa: E402
import play  # noqa: E402
from field_estimate import CLASS_CAR  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402

W = MemoryType.SnesWorkRam
SR = MemoryType.SnesSaveRam


def scan(event: int, seconds: float = 0.0) -> dict:
    """Race `event` in its stock class car on the console this process runs
    as; `seconds` > 0 stops after that much racing. Returns {lines, frames,
    worst, top (frame, cost, ticks), dropped (frame numbers)}."""
    with Machine(str(play.ROM)) as m:
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
        g.enter_event(event, settle=1)
        lines = 312 if m.read_u16(W, g.sym("ES_RGN_PAL")["start"]) else 262
        fps = 50 if lines == 312 else 60
        path = g.load_path(g.g8("US_TRACK"))
        state = {"side": 0, "hold": 0, "flip": 0}
        fr = g.sym("US_FRAMES", "race")["start"]
        load = g.sym("US_LOAD_V")["start"]
        while m.read_u16(W, fr) == 0:
            m.advance(1)
        rows, dropped = [], []
        prev_f, t_prev, racing = m.read_u16(W, fr), g.race("US_TICKS"), 0
        i = 0
        while g.scene() == 2 and g.race("US_PHASE") < 2:
            cars = g.cars()
            pad = {}
            if g.race("US_PHASE") == 1:
                pad, _ = FS.pad_for(g, cars, path, state)
                racing += 1
                if seconds and racing > seconds * fps:
                    break
            m.advance(1, pad1=pad)
            f = m.read_u16(W, fr)
            if f != (prev_f + 1) & 0xFFFF:
                dropped.append(i)
            prev_f = f
            v = m.read_u16(W, load)
            t = g.race("US_TICKS")
            rows.append((i, v - 225 if v >= 225 else v + lines - 225, t - t_prev))
            t_prev = t
            i += 1
    top = sorted(rows, key=lambda r: -r[1])[:8]
    return {"lines": lines, "frames": len(rows), "worst": top[0][1] if top else 0,
            "top": top, "dropped": dropped}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("event", type=int)
    ap.add_argument("--seconds", type=float, default=0.0, help="stop after this much racing (0: the whole race)")
    ap.add_argument("--frozen", type=Path, help="read the ROM, assets and symbol map from this copy")
    a = ap.parse_args()
    if a.frozen:
        play.ROM = a.frozen / "forge_gt.sfc"
        play.ASSETS = a.frozen / "assets"
        play.load_map = lambda: json.loads((a.frozen / "symbol_map.json").read_text())
    r = scan(a.event, a.seconds)
    print(f"event {a.event}: {r['frames']} frames, worst {r['worst']} of {r['lines']} lines "
          f"({100 * r['worst'] / r['lines']:.1f} %), dropped {len(r['dropped'])} {r['dropped'][:5]}")
    print("  dearest (frame, lines, race ticks in it):", r["top"])
    return 0 if not r["dropped"] else 1


if __name__ == "__main__":
    sys.exit(main())
