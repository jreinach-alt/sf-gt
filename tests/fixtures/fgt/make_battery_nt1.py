#!/usr/bin/env python3
"""make_battery_nt1.py — how tests/fixtures/fgt/battery_nt1.srm was made.

    python3 tests/fixtures/fgt/make_battery_nt1.py NT1_ROM NT1_SYMBOL_MAP [OUT.srm]

A battery written by the new tracks' PHASE-1 ROM (md5 7a416fcf...: layout 6
RUNWAY 27, layouts 7..10 still the old revisits; record block version
$80 | $01, revisit-bests magic low byte $80 | $01) — the build a play-tester
of phase 1 has a save from. The same contents as battery_int29 (see
make_battery_int29.py: two careers, a best on every layout 6..11, players'
records on layouts 2, 6, 8, 11 / 6, 9 / 10 across three levels), so the
phase-2 migration can be told from the int29 one: here layout 6's records
and bests are RUNWAY 27's own and must be KEPT; 7..10's are the old
revisits' and go.

Needs that image and its build's symbol map (kept beside the play-test copy:
~/gt_resume/newtracks/engine/frozen7/).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_battery_int29 as M  # noqa: E402

M.INT29_MD5 = "7a416fcfc53670f452cbe8bad17c0691"

if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.argv.append(str(Path(__file__).with_name("battery_nt1.srm")))
    sys.exit(M.main())
