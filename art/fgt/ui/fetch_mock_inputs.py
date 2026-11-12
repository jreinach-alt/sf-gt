#!/usr/bin/env python3
"""fetch_mock_inputs.py — SUPERFORGE GT interface: snapshot the OTHER roles'
work that the mock-ups are composited over, into art/fgt/ui/mock_inputs/.

The interface artist does not own a sky, a track or a car; the race-HUD and
menu mock-ups borrow whatever the sky and vehicle artists have delivered so
the HUD is judged over a real frame. This script copies those files in (they
are review inputs only — nothing here is converted or shipped):

    sky0.png, fgt_sky0_grad.bin, fgt_sky0_backdrop.bin   (sky artist)
    car_rear.png   frame a=0 of car0_t0.png as RGBA      (vehicle artist)
    car_show.png   car0_show.png as RGBA, if it exists   (vehicle artist)

    python3 art/fgt/ui/fetch_mock_inputs.py DIR [DIR ...]

Each DIR is searched recursively; a file that is not found is skipped and
mockups.py simply leaves that element out.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent / "mock_inputs"


def find(dirs, name, size=None):
    """first file called `name` under the dirs (work/scratch folders last);
    `size` filters images by their pixel size."""
    for d in dirs:
        hits = sorted(Path(d).rglob(name), key=lambda p: (any(q.startswith("_") for q in p.parts), str(p)))
        for h in hits:
            if size is None or Image.open(h).size == size:
                return h
    return None


def indexed_to_rgba(path, box=None):
    im = Image.open(path)
    if im.mode == "P":
        a = np.asarray(im)
        pal = np.array(im.getpalette()[:768], dtype=np.uint8).reshape(-1, 3)
        rgba = np.dstack([pal[a], np.where(a == 0, 0, 255).astype(np.uint8)])
    else:
        rgba = np.asarray(im.convert("RGBA"))
    if box:
        rgba = rgba[box[1]:box[3], box[0]:box[2]]
    return Image.fromarray(rgba, "RGBA")


def main() -> int:
    dirs = sys.argv[1:]
    if not dirs:
        print(__doc__)
        return 1
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*"):
        old.unlink()
    got = []
    for name in ("sky0.png", "fgt_sky0_grad.bin", "fgt_sky0_backdrop.bin"):
        p = find(dirs, name)
        if p:
            shutil.copyfile(p, OUT / name)
            got.append(f"{name} <- {p}")
    p = find(dirs, "car0_t0.png", size=(64 * 33, 48))
    if p:
        indexed_to_rgba(p, (0, 0, 64, 48)).save(OUT / "car_rear.png")
        got.append(f"car_rear.png <- {p} (frame a=0)")
    p = find(dirs, "car0_show.png", size=(128, 80))
    if p:
        indexed_to_rgba(p).save(OUT / "car_show.png")
        got.append(f"car_show.png <- {p}")
    (OUT / "PROVENANCE.txt").write_text(
        "Review inputs borrowed from other art roles for the UI mock-ups only.\n"
        "Not converted, not shipped. Snapshot sources:\n" + "\n".join("  " + g for g in got) + "\n")
    print("\n".join(got) or "nothing found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
