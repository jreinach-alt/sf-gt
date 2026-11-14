"""fgt_intro_probe.py — the power-on intro's frame cost under ONE console region.

A helper for tests/test_forge_gt_intro.py, not a test module: the emulator's
region is fixed for the life of the process (`SF_REGION`, read once by
vendor/mesen_runner.py), so the test runs one probe per region.

    SF_REGION=pal python3 tests/fgt_intro_probe.py OUT.json

From the title scene's first frame to the intro's end, and 300 settled title
frames after it, every frame: the intro's own frame (IN_F) or the effects'
frame count (TI_T), and US_LOAD_V — the line the main loop finished its work
on (main.asm's frame-cost stamp). Written as JSON to OUT.json (the emulator
core owns stdout).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

from fgt_drive import Session  # noqa: E402


def main() -> int:
    region = os.environ.get("SF_REGION", "ntsc").strip().lower() or "ntsc"
    out = dict(region=region, intro=[], settled=[])
    with Session() as s:
        g = s.g
        n = g.intro_frames()
        while not (g.scene() == 0 and g.intro_frame() < 8):
            s.m.advance(1)
        while g.intro_frame() < n:
            s.m.advance(1)
            out["intro"].append((g.intro_frame(), s.u16("US_LOAD_V")))
        out["pal_flag"] = s.u16("ES_RGN_PAL")    # (set at boot by region_init)
        for _ in range(300):
            s.m.advance(1)
            out["settled"].append((s.u16("ES_FGT_TI", "title"), s.u16("US_LOAD_V")))
    Path(sys.argv[1]).write_text(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
