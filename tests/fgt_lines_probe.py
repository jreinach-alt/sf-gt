#!/usr/bin/env python3
"""fgt_lines_probe.py — two races of rivals on baked lines, tick by tick,
under ONE console region. A helper for tests/test_forge_gt_lines.py, not a
test module (the emulator's region is fixed for the life of a process:
tests/fgt_region_probe.py).

Fifteen seconds of STREET CUP 3 (GRAND CIRCUIT) and of ROOKIE CUP 1 (SUNSET
BAY) from the green in the quickest car (the AEGIR LM) with the throttle held
and nothing else (the same pad on every tick of either console; from the
back of the grid the player's car runs into the pack as the rivals take
their lines, so the contact path is driven): after every frame, a digest of the
whole cars block (but CF_PROG, measured on a different tick of a PAL
two-tick frame by design) and the kernel's pass count, keyed by the race
tick the frame ended on. Prints one `FGTLN {json}` line.

    SF_REGION=pal python3 tests/fgt_lines_probe.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402


def main() -> int:
    import play
    prog = play.FIELDS.index("PROG")
    hit = play.FIELDS.index("HIT")
    out = {"races": {}}
    for event in (5, 0):
        r = out["races"][str(event)] = {"ticks": {}, "contacts": 0}
        with Session() as s:
            D.on_grid(s, event=event, model=7, settle=1)
            fps = 50 if s.u16("ES_RGN_PAL") else 60
            while s.g.race("US_PHASE") == 0:
                s.m.advance(1)
            cars, size = s.at("US_CARS", "race"), s.sym("US_CARS", "race")["size"]
            for _ in range(15 * fps):
                s.m.advance(1, pad1={"b": True})
                raw = bytearray(s.m.read_bytes(W, cars, size))
                raw[prog * 12:prog * 12 + 12] = bytes(12)
                if any(raw[hit * 12 + 2:hit * 12 + 12]):
                    r["contacts"] += 1
                raw += s.m.read_bytes(W, s.at("US_PASSN", "race"), 2)
                r["ticks"][s.g.race("US_TICKS")] = hashlib.md5(bytes(raw)).hexdigest()[:12]
    print("FGTLN " + json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
