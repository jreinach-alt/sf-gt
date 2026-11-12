#!/usr/bin/env python3
"""witness.py — SUPERFORGE GT: quick 60 fps check + main-loop idle estimate.

Drives a scripted input, reads US_TICKS (one increment per race tick) every
frame, and reports frames on which the tick did not advance (a frame whose
work overran). Also samples how many scanlines of the frame the main loop
spent WAITING, by reading the PPU's current scanline at each park — not
available from the lockstep park point, so the idle figure here is the tick
witness only; the measured cost band lives in the tests.

    witness.py frames:buttons [frames:buttons ...]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "vendor"))
from machine import Machine, MemoryType  # noqa: E402

MAP = json.loads((ROOT / "build/fgt/symbol_map.json").read_text())


def sym(name, scene="race"):
    pool = MAP["scenes"][scene]["placements"] if scene else MAP["globals"]
    return next(p for p in pool if p["sym"] == name)


def main() -> int:
    ticks = sym("US_TICKS")["start"]
    loadv = sym("US_LOAD_V", scene=None)["start"]
    worst = 0
    W = MemoryType.SnesWorkRam
    with Machine(str(ROOT / "build/forge_gt.sfc")) as m:
        m.advance(60)
        prev = m.read_u16(W, ticks)
        total = dropped = 0
        for step in sys.argv[1:]:
            n, _, btn = step.partition(":")
            pad = {b: True for b in btn.split("+")} if btn else {}
            for _ in range(int(n)):
                m.advance(1, pad1=pad)
                cur = m.read_u16(W, ticks)
                total += 1
                dropped += (cur == prev)
                prev = cur
                # lines of work since the NMI at line 225 (262-line frame)
                worst = max(worst, (m.read_u16(W, loadv) - 225) % 262)
        print(f"{total} frames, {dropped} dropped ticks; the busiest frame "
              f"finished {worst} scanlines after VBlank began "
              f"({100 * worst // 262}% of the frame)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
