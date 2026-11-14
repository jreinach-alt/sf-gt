#!/usr/bin/env python3
"""lines_model.py — a follower's lap, worked out in Python from the baked data.

A rival on a baked line (engine/features/fgt_race/fgt_lines.asm) has no
physics left to surprise anyone: its pace is the line's speed code for the
cell times its AISPD, capped at its AITOP; under it the car pulls by its own
acceleration row for its speed band, over it it slows at FGT_LN_DECEL; it
runs CAR_SPD / 256 texels of centre line a tick. This module repeats that
integer arithmetic tick for tick, so a rival's lap ALONE (no contact, no
pass, no catch-up) is a number the build can know — what the field-design
tools need (docs/fgt/baked_lines_spike.md).

    python3 tools/fgt/lines_model.py --car AISPD AITOP ACCROW LINE [...]

`predict()` is what tools/fgt/lines_watch.py compares with the emulator.
"""
from __future__ import annotations

import argparse
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "build" / "assets" / "fgt"
INC = ROOT / "build" / "fgt" / "fgt_lines.inc"
GAME_INC = ROOT / "build" / "fgt" / "fgt_game.inc"

DECEL = 26          # fgt_lines.asm FGT_LN_DECEL
BANDS = 16          # forge_gt FGT_BANDS
SF_ONE = 4096


def equates(path: Path) -> dict:
    out = {}
    for name, val in re.findall(r"^(\w+)\s*=\s*(-?\d+)", path.read_text(), re.M):
        out[name] = int(val)
    return out


def inc_for(assets: Path) -> Path:
    """fgt_lines.inc beside an asset directory: the tree's (build/assets/fgt
    -> build/fgt) or a frozen copy's (DIR/assets -> DIR/fgt)."""
    for c in (assets.parent / "fgt" / "fgt_lines.inc", assets.parent.parent / "fgt" / "fgt_lines.inc"):
        if c.exists():
            return c
    return INC


class Data:
    def __init__(self, assets: Path = ASSETS, inc: Path = INC, game_inc: Path = GAME_INC):
        self.eq = equates(inc)
        self.blob = (assets / "fgt_lines.bin").read_bytes()
        self.stats = (assets / "fgt_stats.bin").read_bytes()
        self.S = self.eq["FGT_LN_S"]
        self.cells = self.eq["FGT_LN_CELLS"]

    def code(self, line: int, cell: int) -> int:
        return self.blob[self.eq[f"FGT_LN_OFF_V{line}"] + cell]

    def accel(self, accrow: int, spd: int) -> int:
        band = min(spd >> 7, BANDS - 1) * 2
        return struct.unpack_from("<H", self.stats, accrow + band)[0]


def target(d: Data, line: int, st: int, aispd: int, aitop: int) -> int:
    t = (d.code(line, st >> 1) * aispd) >> 4
    return min(t, aitop)


def predict(d: Data, aispd: int, aitop: int, accrow: int, line: int,
            laps: int = 3, st: int = 0, sf: int = 0, spd: int = 0) -> list:
    """Ticks for each lap a follower alone runs on `line`, starting at
    station `st` (fraction `sf`) at speed `spd`; the first lap counted is the
    one that begins at the first wrap of the station past 0."""
    spf = 0
    out = []
    t = 0
    start = None
    while len(out) < laps and t < 60 * 60 * 20:
        tgt = target(d, line, st, aispd, aitop)
        if spd < tgt:
            a = d.accel(accrow, spd) + spf
            spf = a & 255
            spd = min(spd + (a >> 8), tgt)
        else:
            spd = max(spd - DECEL, tgt)
        sf += spd
        if sf >= SF_ONE:
            sf -= SF_ONE
            st += 1
            if st == d.S:
                st = 0
                if start is not None:
                    out.append(t + 1 - start)
                start = t + 1
        t += 1
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--car", nargs=4, type=int, action="append", metavar=("AISPD", "AITOP", "ACCROW", "LINE"),
                    required=True)
    ap.add_argument("--laps", type=int, default=3)
    a = ap.parse_args()
    d = Data()
    for aispd, aitop, accrow, line in a.car:
        laps = predict(d, aispd, aitop, accrow, line, a.laps)
        print(f"AISPD {aispd} AITOP {aitop} ACCROW {accrow} line {line}: "
              + " ".join(f"{n / 60:.2f}" for n in laps) + " s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
