#!/usr/bin/env python3
"""vblank_probe.py — where does the race's VBlank work end? (design record §5)

Needs the PROFILING build, which stamps the beam's scanline at the exit of the
NMI hook into US_PROF[6]:

    touch game/forge_gt/main.asm
    make forge_gt FGT_DEFS="-D FGT_PROFILE"
    python3 tools/fgt/vblank_probe.py            # NTSC
    SF_REGION=pal python3 tools/fgt/vblank_probe.py
    touch game/forge_gt/main.asm && make forge_gt   # back to the shipping build

(The `touch` matters: the defines are not a dependency, so `make` alone would
not rebuild.) On three events it drives 2,400 frames from the grid with the
tests' scripted driver, pressing SELECT every 400 frames — a rescue is the
streamer's and the car uploads' worst case — and reports the latest scanline
the hook returned on. VBlank is lines 225..261 (NTSC) / 225..311 (PAL); a
stamp below 225 is work that ran into the picture.
"""
from __future__ import annotations

import collections
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402


def main() -> int:
    lines = 312 if os.environ.get("SF_REGION", "ntsc").lower() == "pal" else 262
    hist = collections.Counter()
    worst_all = 0
    for event, model in ((0, 0), (3, 2), (11, 7)):
        with Session() as s:
            D.on_grid(s, event=event, model=model, settle=1)
            path = s.g.load_path(s.u8("US_TRACK"))
            n = len(path)
            stamp = s.at("US_PROF") + 12
            late, worst = 0, 0
            for f in range(2400):
                c = s.g.cars()[0]
                pad = {}
                if s.g.race("US_PHASE") == 1:
                    tx, ty = D.play.aim(path, c["WP"] + 3, c)
                    pad = D.steer_to(c, tx, ty)
                    adv = path[(c["WP"] + 1) % n][3] * 8 * c["AISPD"] / 128.0
                    if c["SPD"] > adv + 40:
                        pad["y"] = True
                    elif c["SPD"] < adv:
                        pad["b"] = True
                    if f % 400 == 399:
                        pad["select"] = True
                s.m.advance(1, pad1=pad)
                v = s.m.read_u16(W, stamp)
                if v >= lines or (v == 0 and f < 30):
                    continue                    # (no stamp yet)
                hist[v] += 1
                if v < 225:
                    late += 1
                worst = max(worst, v if v >= 225 else v + lines)
            worst_all = max(worst_all, worst)
            print(f"event {event}: the hook returned by line {worst} at the latest "
                  f"(VBlank is 225..{lines - 1}); frames that ran into the picture: {late}", flush=True)
    if not hist:
        print("no stamps: this is not a profiling build (see the docstring)")
        return 1
    print("latest:", sorted(hist.items())[-4:], " earliest:", sorted(hist.items())[:3])
    return 0 if worst_all < lines else 1


if __name__ == "__main__":
    sys.exit(main())
