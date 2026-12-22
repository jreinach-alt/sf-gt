#!/usr/bin/env python3
"""stage_assets.py — SUPERFORGE GT: put every per-item asset file in place.

For each asset family the art pipeline owns (docs/fgt/art_bible.md), run the
family's converter when it and its source art are in the tree; otherwise emit
a placeholder in the SAME file format. The build therefore never depends on an
art drop having landed, and a landed drop replaces its placeholder without a
line of engine code changing. Prints, per family, which path was taken — a
ROM built from placeholders says so in its build log.

Usage: stage_assets.py ASSETDIR
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TOOLS = ROOT / "tools" / "fgt"
N = 11                    # circuits: one sky each (new tracks: 0..10)
N_LAYOUTS = 12            # (revisits) track layouts: art/fgt/tracks/track_defs.py


def run(*args) -> None:
    subprocess.run([sys.executable, *map(str, args)], check=True, cwd=ROOT)


def have_art(converter: str, marker: Path) -> bool:
    return (TOOLS / converter).exists() and marker.exists()


def main() -> int:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    report = []

    # ---- tracks (every layout) ------------------------------------------------
    for t in range(N_LAYOUTS):
        if have_art("tracks_convert.py", ROOT / "art/fgt/tracks" / f"track{t}_top.png"):
            run(TOOLS / "tracks_convert.py", "--tracks", t, "--out", out)
            report.append(f"track {t}: art")
        else:
            run(TOOLS / "placeholder_track.py", t, out)
            report.append(f"track {t}: PLACEHOLDER")

    # ---- skies ---------------------------------------------------------------
    for t in range(N):
        if have_art("sky_convert.py", ROOT / "art/fgt/sky" / f"sky{t}.png"):
            run(TOOLS / "sky_convert.py", "--theme", t, "--out", out)
            report.append(f"sky {t}: art")
        else:
            run(TOOLS / "placeholder_sky.py", t, out)
            report.append(f"sky {t}: PLACEHOLDER")

    # ---- cars ----------------------------------------------------------------
    if have_art("cars_convert.py", ROOT / "art/fgt/cars/frames/car0_t0.png"):
        run(TOOLS / "cars_convert.py", "--out", out)
        report.append("cars: art")
    else:
        if not (out / "fgt_car0_t6.bin").exists():
            run(TOOLS / "placeholder_cars.py", 0, out, "--meta", "--paints")
        report.append("cars: PLACEHOLDER (one model, aliased)")

    # ---- the showroom turntable set (no placeholder: the menu's car) ---------
    run(TOOLS / "show_convert.py", "--src", ROOT / "art/fgt/cars/showroom", "--out", out)
    report.append("showroom: art")

    # ---- the font ------------------------------------------------------------
    # (the interface has no placeholder path: its art is in the tree, and a
    # front end drawn from stand-in panels would not be worth building)
    run(TOOLS / "ui_convert.py", "--out", out)
    report.append("interface: art")
    # the title's evening: the sky, the script, the stars, the train's film
    run(TOOLS / "title_night.py", "--out", out, "--report")
    report.append("title evening")
    # the title's effect sprites, made from the converted title picture
    run(TOOLS / "title_fx.py", "--out", out)
    report.append("title effects")
    # the power-on intro: the SuperForge emblem's frames and card
    run(TOOLS / "intro_fx.py", "--out", out)
    report.append("intro")

    print("stage_assets: " + "; ".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
