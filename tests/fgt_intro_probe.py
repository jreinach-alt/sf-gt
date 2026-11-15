"""fgt_intro_probe.py — the power-on intro's frame cost under ONE console region.

A helper for tests/test_forge_gt_intro.py, not a test module: the emulator's
region is fixed for the life of the process (`SF_REGION`, read once by
vendor/mesen_runner.py), so the test runs one probe per region.

    SF_REGION=pal python3 tests/fgt_intro_probe.py OUT.json

From the title scene's first frame to the intro's end, and 300 settled title
frames after it, every frame: the intro's own frame (IN_F) or the effects'
frame count (TI_T), US_LOAD_V — the line the main loop finished its work on
(main.asm's frame-cost stamp) — and how many times the main loop wrote that
stamp in the frame (1: it finished in the frame; 0: it ran over). Then, from
fresh power-ons, START pressed at SKIP_AT (from the title song's load to the
dissolve): the same per frame, for the press frame and the frames after.
Written as JSON to OUT.json (the emulator core owns stdout).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

from fgt_drive import Session, W  # noqa: E402

SKIP_AT = (1, 12, 30, 45, 56, 100, 150, 220, 262, 285)   # intro frames


def stamp(s):
    """(US_LOAD_V, the main loop's writes to it so far)."""
    return s.u16("US_LOAD_V"), s.m.writes(W, s.at("US_LOAD_V"))


def main() -> int:
    region = os.environ.get("SF_REGION", "ntsc").strip().lower() or "ntsc"
    out = dict(region=region, intro=[], settled=[])
    with Session() as s:
        g = s.g
        n = g.intro_frames()
        while not (g.scene() == 0 and g.intro_frame() < 8):
            s.m.advance(1)
        w0 = stamp(s)[1]
        while g.intro_frame() < n:
            s.m.advance(1)
            v, w = stamp(s)
            out["intro"].append((g.intro_frame(), v, w - w0))
            w0 = w
        out["pal_flag"] = s.u16("ES_RGN_PAL")    # (set at boot by region_init)
        for _ in range(300):
            s.m.advance(1)
            v, w = stamp(s)
            out["settled"].append((s.u16("ES_FGT_TI", "title"), v, w - w0))
            w0 = w
    out["skips"] = {}
    for at in SKIP_AT:
        with Session() as s:
            g = s.g
            while not (g.scene() == 0 and g.intro_frame() < 8):
                s.m.advance(1)
            while g.intro_frame() < at:
                s.m.advance(1)
            rows = []
            w0 = stamp(s)[1]
            for k in range(8):                  # START held two frames, then six
                s.m.advance(1, pad1={"start": True} if k < 2 else None)
                v, w = stamp(s)
                rows.append((g.intro_frame(), v, w - w0))
                w0 = w
            out["skips"][str(at)] = rows
    Path(sys.argv[1]).write_text(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
