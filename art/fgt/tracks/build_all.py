#!/usr/bin/env python3
"""build_all.py — SUPERFORGE GT tracks: regenerate everything, one command.

    python art/fgt/tracks/build_all.py [track ids...] [--no-render]

  1. render_tracks.py   definitions -> Blender -> track<t>_top.png + materials
                        (skipped with --no-render: use the checked-in renders)
  2. tracks_convert.py  renders -> build/assets/fgt/fgt_track<t>_*  (+ the
                        report's rows for the circuits rebuilt)
  3. make_review.py     overview + preview.py screenshots from the converted
                        assets
  4. tracks_convert.py --check   the outputs on disk are what the converter
                        makes (determinism)

The build proper only ever runs step 2 (numpy + Pillow, no Blender).
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def run(*cmd):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run([sys.executable, *[str(c) for c in cmd]], cwd=ROOT)
    if r.returncode != 0:
        raise SystemExit(r.returncode)


def main():
    ids = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--no-render" not in sys.argv:
        run(HERE / "render_tracks.py", *ids)
    conv = ROOT / "tools" / "fgt" / "tracks_convert.py"
    sel = ["-t", *ids] if ids else []
    # (int9) the report's rows for the circuits rebuilt are always refreshed
    # (tracks_convert merges): a one-circuit rebuild used to leave its row stale
    report = ["--report", HERE / "tracks_report.json"]
    run(conv, *sel, *report)
    run(HERE / "make_review.py", *ids)
    run(conv, *sel, "--check")


if __name__ == "__main__":
    main()
