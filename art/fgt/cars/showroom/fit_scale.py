#!/usr/bin/env python3
"""fit_scale.py — from render_show.py --fit lines, the one scale and anchor row.

A sprite pixel is car when the car covers half of it, and the outline is one
more pixel outside that. So about the anchor seam (x = 32) the car may reach
29.5 px either way: pixels 3..60 car, 2 and 61 outline, and the 2 px margin
(columns 0, 1, 62, 63) stays clear. The same counting gives the rows.

    fit_scale.py fit.txt
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import show_const as SC  # noqa: E402


def main() -> int:
    rows = []
    for line in Path(sys.argv[1]).read_text().splitlines():
        m = re.match(r"FIT car(\d) half_width ([\d.]+) \(a(\d+)\)  up ([\d.]+) \(a(\d+)\)  down ([\d.]+)", line)
        if m:
            rows.append((int(m[1]), float(m[2]), float(m[4]), float(m[6])))
    if len(rows) != SC.N_MODELS:
        print(f"fit_scale: {len(rows)} FIT lines, expected {SC.N_MODELS}", file=sys.stderr)
        return 1
    half = max(r[1] for r in rows)
    up = max(r[2] for r in rows)
    down = max(r[3] for r in rows)
    reach = SC.BOX_W / 2 - SC.BOX_MARGIN - 0.5            # 29.5
    s_max = reach / half
    s = math.floor(s_max * 10) / 10
    # rows: the ground point is the centre of row ay, so the car's lowest edge
    # is at ay + 0.5 + s*down and its last half-covered row is floor(ay + s*down);
    # the outline is one more
    lowest_ok = SC.BOX_H - 1 - SC.BOX_MARGIN                # 45
    ay = lowest_ok - 1 - math.floor(s * down)
    top = ay + 0.5 - s * up - 1
    print(f"widest half-extent {half:.4f} units (model {max(rows, key=lambda r: r[1])[0]}), "
          f"tallest {up:.4f}, deepest below the ground point {down:.4f}")
    print(f"largest scale {s_max:.3f} px/unit -> PX_PER_UNIT = {s:.1f}  (show_const has {SC.PX_PER_UNIT})")
    print(f"anchor row = {ay}  (show_const has {SC.ANCHOR_Y});  top of the tallest car at row {top:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
