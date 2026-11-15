#!/usr/bin/env python3
"""frame_scan.py — the dearest frames of a whole race, on one console.

    python3 tools/fgt/frame_scan.py 9                    # WORLD GP 1, NTSC
    SF_REGION=pal python3 tools/fgt/frame_scan.py 4 --seconds 60
    python3 tools/fgt/frame_scan.py 9 --frozen DIR       # a copy of build/
    SF_REGION=pal python3 tools/fgt/frame_scan.py 0 --two-ticks-home

The region probe (tests/fgt_region_probe.py) measures fixed moments: the
start and the forty frames after a SELECT. Audit-6 (A6-3) scanned whole
races instead and found the dearest frames elsewhere: mid-race, a PAL
two-tick frame with the pack together on RED MESA — one over 95 % and one
that overran. Audit-7 (A7-1) scanned past the flag and found another: the
frame that loaded the podium sting while the field ran home, ~85 lines over
its neighbours, which overran when it fell on a PAL two-tick frame. So this
walks a race with the sweep's scripted driver (tools/fgt/field_sweep.py)
from the green, past the player's flag, through the run home, until the
scene manager begins to leave the race (from then on the race's tick no
longer runs: the frames are the fade's), and reads, after every frame:

  * `US_LOAD_V` — the scanline the frame's work ended on, as lines of work
    (the frame is 262 lines on NTSC, 312 on PAL);
  * `US_FRAMES` — which must step by exactly one: a frame whose work runs
    past the next VBlank is NOT counted, and reads as a cheap frame (its
    work ended early in the next one), so the cost alone cannot see an
    overrun.

The frames before the flag and after it are reported apart. Whether the
run home's dearest frame falls on a PAL two-tick frame depends on the frame
phase the player crosses the line on; `--two-ticks-home` (PAL) makes EVERY
frame after the flag a two-tick one (the scene's PAL frame count is set so
the next frame is its fifth), so the run home is measured at its worst
whatever the phase.

Prints the dearest frames and the dropped ones; `scan()` returns them for
tests/fgt_region_probe.py.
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


def scan(event: int, seconds: float = 0.0, home: bool = True, two_ticks_home: bool = False,
         laps: int = 0, noline: bool = False, hard: bool = False, last: int = 0,
         rocket: bool = False) -> dict:
    """Race `event` in its stock class car on the console this process runs
    as. `seconds` > 0 stops after that much racing (and so before the flag);
    `home` scans on past the flag until the scene begins to leave;
    `two_ticks_home` (PAL) makes every frame after the flag a two-tick one;
    `laps` > 0 shortens the race to that many laps at the green (the field
    is closer together at an early flag: a dearer run home, sooner).
    `noline`: the driver never pulls out to pass — it sits in the pack
    behind whoever is ahead (audit-8 A8-1: the sweep's driver, which gets
    by, hid the dearest frame). `last`: the career's last place (the grid
    slot, 1 = pole; 0 the back); `rocket`: a rocket start (field_sweep.py
    countdown_pad). The grid's frames are scanned too (before the flag).
    Returns {lines, frames, worst, top (frame, cost, ticks), dropped (frame
    numbers)} for the race up to the flag, and the same keys prefixed
    `home_` for the frames from the flag on (`home_frames` 0 if not
    reached); `tick_counts` is {race ticks in a frame: frames}."""
    with Machine(str(play.ROM)) as m:
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
        g.set_options(hard=hard, last=last)       # round 4: the HARD field, the grid slot
        g.enter_event(event, settle=1)
        lines = 312 if m.read_u16(W, g.sym("ES_RGN_PAL")["start"]) else 262
        fps = 50 if lines == 312 else 60
        if two_ticks_home and lines != 312:
            raise ValueError("--two-ticks-home is a PAL measurement")
        path = g.load_path(g.g8("US_TRACK"))
        state = {"side": 0, "hold": 0, "flip": 0, "noline": noline}
        fr = g.sym("US_FRAMES", "race")["start"]
        load = g.sym("US_LOAD_V")["start"]
        palf = g.sym("US_PALF", "race")["start"]
        sm_phase = g.sym("ES_SM_CTL")["start"] + 2
        while m.read_u16(W, fr) == 0:
            m.advance(1)
        if laps:
            while g.race("US_PHASE") == 0:
                m.advance(1)
            m.write_bytes(W, g.sym("US_LAPS")["start"], bytes((laps,)))
        rows = {False: [], True: []}
        dropped = {False: [], True: []}
        prev_f, t_prev, racing = m.read_u16(W, fr), g.race("US_TICKS"), 0
        grid_place, out_rkt = g.race("US_PLACE"), None
        i = 0
        while g.scene() == 2 and m.read_bytes(W, sm_phase, 1)[0] == 0:
            phase = g.race("US_PHASE")
            after = phase >= 2
            if after and not home:
                break
            pad = {}
            if phase == 0:
                pad = FS.countdown_pad(g, rocket)
            if phase == 1:
                if racing == 0:
                    out_rkt = (g.race("US_RKT"), g.race("US_BOOST"))
                pad, _ = FS.pad_for(g, g.cars(), path, state)
                racing += 1
                if seconds and racing > seconds * fps:
                    break
            if after and two_ticks_home:
                m.write_bytes(W, palf, b"\x04\x00")      # the next frame is the fifth
            m.advance(1, pad1=pad)
            f = m.read_u16(W, fr)
            if f != (prev_f + 1) & 0xFFFF:
                dropped[after].append(i)
            prev_f = f
            v = m.read_u16(W, load)
            t = g.race("US_TICKS")
            rows[after].append((i, v - 225 if v >= 225 else v + lines - 225, t - t_prev))
            t_prev = t
            i += 1
    out = {"lines": lines, "grid_place": grid_place, "rocket": out_rkt}
    for after, pre in ((False, ""), (True, "home_")):
        top = sorted(rows[after], key=lambda r: -r[1])[:8]
        out.update({pre + "frames": len(rows[after]), pre + "worst": top[0][1] if top else 0,
                    pre + "top": top, pre + "dropped": dropped[after],
                    pre + "tick_counts": {n: sum(1 for r in rows[after] if r[2] == n)
                                          for n in sorted({r[2] for r in rows[after]})}})
    return out


def setup(event: int, frames: int = 40) -> dict:
    """The race's SETUP: from the menu's A on the event, the race scene's
    first `frames` frames — its enter runs over several frame periods under
    forced blank (fgtr_arm, fgtl_arm: every rival onto its grid slot's
    station), and the witness reads a wrapped stamp on its last period
    (audit-7 A7-4), which the whole-race tests count as a frame. Returns
    {"lines", "costs": [lines of work, a frame], "worst"}."""
    with Machine(str(play.ROM)) as m:
        m.write_bytes(SR, 0, bytes((i * 167 + 13) & 255 for i in range(m.get_memory_size(SR))))
        g = play.Career(m)
        g.boot_to_home()
        g.poke_career(credits=500000, model=CLASS_CAR[event], prog=11)
        lines = 312 if m.read_u16(W, g.sym("ES_RGN_PAL")["start"]) else 262
        g.home_pick(0)
        for _ in range(event):
            g.tap("down")
        m.advance(2, pad1={"a": True})
        load = g.sym("US_LOAD_V")["start"]
        costs = []
        while len(costs) < frames:
            m.advance(1)
            if g.scene() == 2:
                v = m.read_u16(W, load)
                costs.append(v - 225 if v >= 225 else v + lines - 225)
    return {"lines": lines, "costs": costs, "worst": max(costs)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("event", type=int)
    ap.add_argument("--seconds", type=float, default=0.0, help="stop after this much racing (0: the whole race)")
    ap.add_argument("--to-flag", action="store_true", help="stop at the player's flag (the scan before audit-7)")
    ap.add_argument("--two-ticks-home", action="store_true",
                    help="PAL: every frame after the flag a two-tick one (the run home at its worst)")
    ap.add_argument("--laps", type=int, default=0, help="shorten the race to this many laps at the green")
    ap.add_argument("--frozen", type=Path, help="read the ROM, assets and symbol map from this copy")
    ap.add_argument("--noline", action="store_true",
                    help="the pack driver: never pulls out to pass (audit-8 A8-1)")
    ap.add_argument("--hard", action="store_true", help="the career on HARD (its field, no easing)")
    ap.add_argument("--last", type=int, default=0,
                    help="the career's last place (SV_LAST): the grid slot, 1 = pole (0: the back)")
    ap.add_argument("--rocket", action="store_true",
                    help=f"a rocket start: B pressed {FS.ROCKET_AT} ticks before the green and held")
    ap.add_argument("--setup", action="store_true",
                    help="only the race's setup: its first forty frames from the menu's A")
    a = ap.parse_args()
    if a.frozen:
        play.ROM = a.frozen / "forge_gt.sfc"
        play.ASSETS = a.frozen / "assets"
        play.load_map = lambda: json.loads((a.frozen / "symbol_map.json").read_text())
    if a.setup:
        r = setup(a.event)
        print(f"event {a.event}, the race's setup (first {len(r['costs'])} frames): worst {r['worst']} of "
              f"{r['lines']} lines ({100 * r['worst'] / r['lines']:.1f} %): {r['costs'][:12]}")
        return 0
    r = scan(a.event, a.seconds, home=not a.to_flag, two_ticks_home=a.two_ticks_home, laps=a.laps,
             noline=a.noline, hard=a.hard, last=a.last, rocket=a.rocket)
    if a.last or a.rocket:
        print(f"event {a.event}, the start: grid place {r['grid_place']} (last {a.last}), "
              f"rocket {int(a.rocket)}: (US_RKT, US_BOOST) at the green {r['rocket']}")
    for pre, what in (("", "to the flag"), ("home_", "after the flag" + (", every frame two ticks" if a.two_ticks_home else ""))):
        if pre and not r["home_frames"]:
            continue
        print(f"event {a.event}, {what}: {r[pre + 'frames']} frames, worst {r[pre + 'worst']} of {r['lines']} lines "
              f"({100 * r[pre + 'worst'] / r['lines']:.1f} %), dropped {len(r[pre + 'dropped'])} {r[pre + 'dropped'][:5]}")
        print("  dearest (frame, lines, race ticks in it):", r[pre + "top"])
    return 0 if not (r["dropped"] or r["home_dropped"]) else 1


if __name__ == "__main__":
    sys.exit(main())
