#!/usr/bin/env python3
"""shot.py — SUPERFORGE GT: scripted emulator screenshots (lockstep Machine).

    shot.py OUTDIR name:frames[:buttons] ...

Each step advances `frames` emulated frames with the named pad-1 buttons held
(`+`-separated: b, a, y, x, l, r, up, down, left, right, start, select), then
captures OUTDIR/<name>.png. A name of `-` advances without a capture. The cart's battery save is
deleted first (the career persists between runs otherwise); pass --keep-save
to continue from it. Prints
the ROM md5 so the pictures provably describe those bytes.
"""
import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "vendor"))
from machine import Machine  # noqa: E402

ROM = ROOT / "build" / "forge_gt.sfc"


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--keep-save"]
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    # A battery save from an earlier run would change what the script meets
    # (the career persists, by design). Start from a virgin cart unless told.
    if "--keep-save" not in sys.argv:
        home = Path(os.environ.get("SF_MESEN_HOME", "/tmp/mesen_home"))
        for srm in home.glob("**/forge_gt.srm"):
            srm.unlink()
    print("rom md5", hashlib.md5(ROM.read_bytes()).hexdigest())
    with Machine(str(ROM)) as m:
        for step in args[1:]:
            parts = step.split(":")
            name, frames = parts[0], int(parts[1])
            pad = {b: True for b in parts[2].split("+")} if len(parts) > 2 and parts[2] else {}
            m.advance(frames, pad1=pad)
            if name != "-":
                m.screenshot(str(out / f"{name}.png"))
                print(f"  {name}.png after {frames} frames {sorted(pad)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
