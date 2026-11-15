#!/usr/bin/env python3
"""rival_cost.py — what the five rivals cost a race tick, in scanlines.

Needs the PROFILING build (`make forge_gt FGT_DEFS="-D FGT_PROFILE"`, with a
`touch game/forge_gt/main.asm` before and after), which stamps the beam's
scanline into US_PROF[7] when the player's car has been stepped and into
US_PROF[8] when the five rivals have (fgt_race.asm fgtr_tick). The rivals'
cost of a tick is the difference. On a PAL two-tick frame the stamps are the
second tick's.

    python3 tools/fgt/rival_cost.py 11 --frozen DIR [--seconds 60] [--noline]

Races the event in its stock class car with the sweep's driver (or the pack
driver) from the green and prints the distribution of the rivals' cost per
tick: mean, the 99th centile, the worst, and the frames it came on.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "vendor"))
import field_sweep as FS  # noqa: E402
import play  # noqa: E402
from field_design import CLASS_CAR  # noqa: E402
from machine import Machine, MemoryType  # noqa: E402

W = MemoryType.SnesWorkRam
SR = MemoryType.SnesSaveRam


def measure(event: int, seconds: float, noline: bool = False) -> dict:
    with Machine(str(play.ROM)) as m:
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
        g.enter_event(event, settle=1)
        lines = 312 if m.read_u16(W, g.sym("ES_RGN_PAL")["start"]) else 262
        path = g.load_path(g.g8("US_TRACK"))
        state = {"side": 0, "hold": 0, "flip": 0, "noline": noline}
        prof = g.sym("US_PROF")["start"]
        if g.sym("US_PROF")["size"] < 18:
            raise SystemExit("rival_cost: this ROM's US_PROF has no stamps 7 and 8")
        costs, kern = [], []
        parts = {k: [] for k in ("tick", "track", "rescue", "speed", "station", "to_place", "place")}
        wide = g.sym("US_PROF")["size"] >= 32
        racing = 0
        while g.scene() == 2 and g.race("US_PHASE") < 2:
            pad = {}
            if g.race("US_PHASE") == 1:
                pad, _ = FS.pad_for(g, g.cars(), path, state)
                racing += 1
                if seconds and racing > seconds * 60:
                    break
            m.advance(1, pad1=pad)
            if g.race("US_PHASE") != 1:
                continue
            p = [m.read_u16(W, prof + 2 * k) for k in range(16 if wide else 9)]
            kern.append((p[1] - p[0]) % lines)
            # the rivals' stamps count only when this frame's race tick wrote
            # them: inside its own window, stamps 0..1 (the race's first frame
            # carries the setup frame's stamps 7 and 8 — a stale pair read as
            # a 183-line tick, audit-1 A1-10)
            win = (p[1] - p[0]) % lines
            if (p[7] - p[0]) % lines <= win and (p[8] - p[0]) % lines <= win:
                costs.append(((p[8] - p[7]) % lines, racing, g.race("US_TICKS")))
            # car 5's part stamps count on the same rule: only a frame whose
            # race tick wrote every one of them (audit-2 A2-6: unchecked, a
            # stale stamp read as a 248-line part of a 56-line tick)
            if wide and p[9] and all((p[k] - p[0]) % lines <= win for k in (9, 10, 11, 12, 13, 15)):
                # car 5's tick, by part (the profiling build's FGT_PROF5 stamps):
                # 9 in, 13 speed done, 14 a station step done (stale when none),
                # 15 maneuver/pass done, 10 placed, 11 tracked, 12 rescued
                parts["tick"].append((p[10] - p[9]) % lines)
                parts["track"].append((p[11] - p[10]) % lines)
                parts["rescue"].append((p[12] - p[11]) % lines)
                parts["speed"].append((p[13] - p[9]) % lines)
                parts["to_place"].append((p[15] - p[13]) % lines)
                parts["place"].append((p[10] - p[15]) % lines)
    s = sorted(c for c, _f, _t in costs)
    worst = max(costs, default=(0, 0, 0))
    pm = {k: (sum(v) / len(v), max(v)) for k, v in parts.items() if v}
    return {"parts": pm, "lines": lines, "n": len(costs), "mean": sum(s) / max(len(s), 1),
            "p99": s[int(0.99 * (len(s) - 1))] if s else 0, "max": s[-1] if s else 0,
            "max_at": {"racing_frame": worst[1], "race_tick": worst[2]},
            "kernel_mean": sum(kern) / max(len(kern), 1), "kernel_max": max(kern) if kern else 0}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("event", type=int)
    ap.add_argument("--seconds", type=float, default=0.0)
    ap.add_argument("--noline", action="store_true", help="the pack driver (never pulls out)")
    ap.add_argument("--frozen", type=Path)
    a = ap.parse_args()
    if a.frozen:
        play.ROM = a.frozen / "forge_gt.sfc"
        play.ASSETS = a.frozen / "assets"
        play.load_map = lambda: json.loads((a.frozen / "symbol_map.json").read_text())
    r = measure(a.event, a.seconds, a.noline)
    print(f"event {a.event} ({r['lines']} lines): {r['n']} racing frames; the rivals a tick: "
          f"mean {r['mean']:.1f} lines, p99 {r['p99']}, worst {r['max']} "
          f"(racing frame {r['max_at']['racing_frame']}, race tick {r['max_at']['race_tick']}); "
          f"race tick + sound (stamps 0..1): mean {r['kernel_mean']:.1f}, worst {r['kernel_max']}")
    if r["parts"]:
        print("  car 5's tick by part (mean, worst lines): " +
              ", ".join(f"{k} {v[0]:.2f}/{v[1]}" for k, v in r["parts"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
