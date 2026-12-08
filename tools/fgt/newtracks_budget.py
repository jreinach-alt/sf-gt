#!/usr/bin/env python3
"""newtracks_budget.py — the new events' frame budget, pinned over whole races.

    make build/fgt_profile/forge_gt.sfc                  # the PROFILING build (its own directory)
    SF_REGION=pal python3 tools/fgt/newtracks_budget.py 10 --hard --kind ship --frozen DIR [--json OUT]
    python3 tools/fgt/newtracks_budget.py 10 --hard --kind prof --frozen PROFDIR [--json OUT]
    python3 tools/fgt/newtracks_budget.py --check docs/fgt/newtracks_budget.json

A whole race of event E (6..10: the five new circuits), from the green past
the player's flag and through the run home until the scene starts to leave,
in the event's stock class car with the pack driver (frame_scan.py
--noline: it sits in the pack — the dearest frames are there), on one
of two builds: `--kind ship`, the shipping ROM (the frame costs and the
dropped frames are judged on it), or `--kind prof`, the PROFILING build
(Makefile `$(FGT_PROF)/forge_gt.sfc`: the shipping code plus the beam stamps
— the VBlank's end line is judged on it; its frame costs are the shipping
ones plus the stamps', ~5 lines at the worst). After every frame it reads

  * `US_LOAD_V` — the scanline the frame's work ended on, as lines of work
    from line 225 (the frame is 262 lines on NTSC, 312 on PAL);
  * `US_FRAMES` — which must step by exactly one (a frame whose work runs
    past the next VBlank is not counted: frame_scan.py);
  * `US_PROF[6]` — the scanline the race's VBlank work (the NMI hook:
    streamer slices, cone pokes, the water's shimmer, car and HUD uploads)
    returned on. It must be inside VBlank: 225..261 on NTSC, 225..311 on PAL.

and `US_PROF[0..5]` (the race scene's stamps: race ticks + sound, camera +
stream, HUD stage + cars, scroll + HUD, effects) for the worst frames'
breakdown. THRESHOLDS (docs/fgt/newtracks_spec.md section 5): no frame
dropped on either console; the worst PAL frame <= 296 of 312 lines; the
VBlank's work ends inside VBlank on every frame. Exit 1 if a threshold
fails. `--json` appends the result to a JSON list (the recorded
measurement, docs/fgt/newtracks_budget.json); `--check FILE` re-reads a
recorded list and applies the thresholds to it (no emulator).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "vendor"))
import fgt_drive  # noqa: E402,F401  (the emulator core loads BEFORE numpy)
import play  # noqa: E402
import field_sweep as FS  # noqa: E402
from field_design import CLASS_CAR  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402

W, SR = MemoryType.SnesWorkRam, MemoryType.SnesSaveRam
from frame_scan import FGTW_BLACK as FS_BLACK, FGTW_END as FS_END  # noqa: E402
PAL_WORST = 296                 # of 312 lines: 95 % (newtracks_spec.md section 5)
NAMES = ("ticks+sound", "camera+stream", "hud+cars", "scroll+hud", "effects")


def race(event: int, hard: bool) -> dict:
    with Machine(str(play.ROM)) as m:
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
        g.set_options(hard=hard, last=0)
        g.enter_event(event, settle=1)
        lines = 312 if m.read_u16(W, g.sym("ES_RGN_PAL")["start"]) else 262
        path = g.load_path(g.g8("US_TRACK"))
        state = {"side": 0, "hold": 0, "flip": 0, "noline": True}
        fr = g.sym("US_FRAMES", "race")["start"]
        load = g.sym("US_LOAD_V")["start"]
        prof = g.sym("US_PROF")["start"]
        sm_phase = g.sym("ES_SM_CTL")["start"] + 2
        while m.read_u16(W, fr) == 0:
            m.advance(1)

        def work(v: int) -> int:
            return v - 225 if v >= 225 else v + lines - 225

        rows, dropped, nmi, blank = [], [], [], []
        fish_at = g.sym("US_FISH", "race")["start"]
        fish_prev = m.read_u16(W, fish_at)
        prev_f, t_prev, i = m.read_u16(W, fr), g.race("US_TICKS"), 0
        while g.scene() == 2 and m.read_bytes(W, sm_phase, 1)[0] == 0:
            phase = g.race("US_PHASE")
            pad = FS.countdown_pad(g, False) if phase == 0 else {}
            if phase == 1:
                pad, _ = FS.pad_for(g, g.cars(), path, state)
            m.advance(1, pad1=pad)
            f = m.read_u16(W, fr)
            fish_now = m.read_u16(W, fish_at)
            if f != (prev_f + 1) & 0xFFFF:
                # (audit p2 G1) the fade's black tick masks the NMI by design
                if fish_prev and fish_prev <= FS_BLACK < (fish_now or FS_END + 1):
                    blank.append(i)
                else:
                    dropped.append(i)
            fish_prev, prev_f = fish_now, f
            st = [m.read_u16(W, prof + 2 * k) for k in range(7)]
            t = g.race("US_TICKS")
            rows.append((i, work(m.read_u16(W, load)), (t - t_prev) & 0xFFFF, [work(x) for x in st[:6]]))
            nmi.append(st[6])
            t_prev, i = t, i + 1
    top = sorted(rows, key=lambda r: -r[1])[:5]
    return {"event": event, "hard": hard, "lines": lines, "frames": len(rows), "dropped": dropped, "blank": blank,
            "worst": top[0][1], "nmi_last": max(nmi), "nmi_in_picture": sum(1 for v in nmi if v < 225),
            "top": [{"frame": r[0], "lines": r[1], "ticks": r[2], "start": r[3][0],
                     **{n: r[3][k + 1] - r[3][k] for k, n in enumerate(NAMES)}} for r in top]}


def judge(r: dict) -> list:
    bad = []
    if r.get("kind", "ship") == "ship":
        if r["dropped"]:
            bad.append(f"{len(r['dropped'])} frame(s) dropped")
        if r["lines"] == 312 and r["worst"] > PAL_WORST:
            bad.append(f"worst frame {r['worst']} > {PAL_WORST} of 312")
        return bad
    if r["nmi_in_picture"] or not 225 <= r["nmi_last"] < r["lines"]:
        bad.append(f"the VBlank's work ended in the picture ({r['nmi_in_picture']} frames; latest line {r['nmi_last']})")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("event", type=int, nargs="?")
    ap.add_argument("--hard", action="store_true")
    ap.add_argument("--kind", choices=("ship", "prof"), default="ship",
                    help="ship: judge the frames (the shipping ROM); prof: judge the VBlank's end (the profiling ROM)")
    ap.add_argument("--frozen", type=Path, help="a copy of build/ (forge_gt.sfc: the build --kind names)")
    ap.add_argument("--json", type=Path, help="append the result to this JSON list")
    ap.add_argument("--check", type=Path, help="apply the thresholds to a recorded list")
    a = ap.parse_args()
    if a.check:
        rec = json.loads(a.check.read_text())
        fails = [(r["event"], r["lines"], r["hard"], judge(r)) for r in rec if judge(r)]
        for r in rec:
            print(f"event {r['event']} {'PAL' if r['lines'] == 312 else 'NTSC'} {'HARD' if r['hard'] else 'NORMAL'} "
              f"({r.get('kind', 'ship')}): {r['frames']} frames, worst {r['worst']} of {r['lines']}, "
              f"dropped {len(r['dropped'])}"
              + (f", VBlank work ends by line {r['nmi_last']}" if r.get("kind") == "prof" else ""))
        print("FAIL " + repr(fails) if fails else f"ok: {len(rec)} races within the thresholds")
        return 1 if fails else 0
    if a.frozen:
        play.ROM = a.frozen / "forge_gt.sfc"
        play.ASSETS = a.frozen / "assets"
        play.load_map = lambda: json.loads((a.frozen / "symbol_map.json").read_text())
    elif a.kind == "prof":
        play.ROM = ROOT / "build" / "fgt_profile" / "forge_gt.sfc"
    r = race(a.event, a.hard)
    r["kind"] = a.kind
    r["rom"] = __import__("hashlib").md5(play.ROM.read_bytes()).hexdigest()
    bad = judge(r)
    print(json.dumps({k: v for k, v in r.items() if k != "dropped"} | {"dropped": len(r["dropped"])}))
    print("FAIL: " + "; ".join(bad) if bad else "ok")
    if a.json:
        rec = json.loads(a.json.read_text()) if a.json.exists() else []
        rec.append(r)
        a.json.write_text(json.dumps(rec, indent=1) + "\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
