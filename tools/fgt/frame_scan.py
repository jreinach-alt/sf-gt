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
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
sys.path.insert(0, str(ROOT / "vendor"))
import field_sweep as FS  # noqa: E402
import play  # noqa: E402
from field_design import CLASS_CAR  # noqa: E402


def _water_const(name: str) -> int:
    """fgt_water.asm's own constant (the fade's black tick, its last tick)."""
    import re
    t = (Path(__file__).resolve().parents[2] / "engine/features/fgt_floor/fgt_water.asm").read_text()
    return int(re.search(rf"^{name}\s*=\s*(\d+)", t, re.M).group(1))


FGTW_BLACK, FGTW_END = _water_const("FGTW_BLACK"), _water_const("FGTW_END")
from machine import Machine, MemoryType  # noqa: E402

W = MemoryType.SnesWorkRam
SR = MemoryType.SnesSaveRam


def floor_bad(m, g, world: bytes) -> tuple:
    """The Mode 7 map in VRAM against the world file for every tile the
    camera can show (each other floor line, every 4th column, +-1 tile: the
    check of tests/fgt_drive.py assert_floor_matches_world), from the
    race's state (the origin shadows and the camera heading). Returns (bad
    tiles, tiles checked)."""
    import math
    import geometry as G
    org = g.sym("ES_FGT_M7ORG", "race")["start"]
    px, py = struct.unpack("<2H", m.read_bytes(W, org, 4))
    h = g.race("US_CAM_H") * G.POSES // 65536 / G.POSES * 2 * math.pi
    f, r = (math.sin(h), -math.cos(h)), (math.cos(h), math.sin(h))
    cx, cy = px - G.PIVOT_FWD * f[0], py - G.PIVOT_FWD * f[1]
    m7 = m.read_bytes(MemoryType.SnesVideoRam, g.sym("ES_V_FGT_M7", "race")["start"] * 2, 128 * 128 * 2)
    tiles = set()
    for sy in range(G.SEAM, 224, 2):
        v, sc = G.drawn_fwd(sy + 0.5), G.drawn_scale(sy + 0.5)
        for sx in range(0, 257, 4):
            u = (min(sx, 255) + 0.5 - 128) * sc
            tx, ty = int((cx + v * f[0] + u * r[0]) // 8), int((cy + v * f[1] + u * r[1]) // 8)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    tiles.add(((tx + dx) % 512, (ty + dy) % 512))
    bad = sum(1 for tx, ty in tiles if m7[((ty % 128) * 128 + tx % 128) * 2] != world[ty * 512 + tx])
    return bad, len(tiles)


def scan(event: int, seconds: float = 0.0, home: bool = True, two_ticks_home: bool = False,
         laps: int = 0, noline: bool = False, hard: bool = False, last: int = 0,
         rocket: bool = False, floor: int = 0) -> dict:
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
    `floor` > 0: every `floor`-th frame from the flag on (the finish
    orbit), the floor-vs-world check (floor_bad): `home_floor` is
    [(frame, bad tiles, tiles checked)].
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
        blank = {False: [], True: []}           # (audit p2 G1) designed blanks: the fish-out's / reseed's black tick
        fish_at = g.sym("US_FISH", "race")["start"]
        fish_prev = m.read_u16(W, fish_at)
        floors = []
        world = (play.ASSETS / f"fgt_track{g.g8('US_TRACK')}_map.bin").read_bytes() if floor else b""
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
            fish_now = m.read_u16(W, fish_at)
            if f != (prev_f + 1) & 0xFFFF:
                # the fade's black tick masks the NMI for the floor's reseed
                # (fgt_water.asm, scene_mgr sm_dark_on_far): by design one
                # frame is not counted there. A drop on a frame whose tick took
                # the sequence through black is that blank, not an overrun
                if fish_prev and fish_prev <= FGTW_BLACK < (fish_now or FGTW_END + 1):
                    blank[after].append(i)
                else:
                    dropped[after].append(i)
            fish_prev = fish_now
            prev_f = f
            v = m.read_u16(W, load)
            t = g.race("US_TICKS")
            rows[after].append((i, v - 225 if v >= 225 else v + lines - 225, t - t_prev))
            t_prev = t
            if floor and g.race("US_PHASE") >= 2 and len(rows[True]) % floor == 0:
                floors.append((i,) + floor_bad(m, g, world))
            i += 1
    out = {"lines": lines, "grid_place": grid_place, "rocket": out_rkt, "home_floor": floors}
    for after, pre in ((False, ""), (True, "home_")):
        top = sorted(rows[after], key=lambda r: -r[1])[:8]
        out.update({pre + "frames": len(rows[after]), pre + "worst": top[0][1] if top else 0,
                    pre + "top": top, pre + "dropped": dropped[after], pre + "blank": blank[after],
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
    ap.add_argument("--floor", type=int, default=0,
                    help="every N frames from the flag on (the finish orbit): the floor-vs-world check")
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
             noline=a.noline, hard=a.hard, last=a.last, rocket=a.rocket, floor=a.floor)
    if a.last or a.rocket:
        print(f"event {a.event}, the start: grid place {r['grid_place']} (last {a.last}), "
              f"rocket {int(a.rocket)}: (US_RKT, US_BOOST) at the green {r['rocket']}")
    for pre, what in (("", "to the flag"), ("home_", "after the flag" + (", every frame two ticks" if a.two_ticks_home else ""))):
        if pre and not r["home_frames"]:
            continue
        print(f"event {a.event}, {what}: {r[pre + 'frames']} frames, worst {r[pre + 'worst']} of {r['lines']} lines "
              f"({100 * r[pre + 'worst'] / r['lines']:.1f} %), dropped {len(r[pre + 'dropped'])} {r[pre + 'dropped'][:5]}"
              f", designed blanks {len(r[pre + 'blank'])} {r[pre + 'blank'][:5]}")
        print("  dearest (frame, lines, race ticks in it):", r[pre + "top"])
    fl = r["home_floor"]
    if a.floor:
        print(f"event {a.event}, the floor after the flag: {len(fl)} checks, "
              f"{sum(1 for x in fl if x[1])} with a tile not the world's, "
              f"{sum(x[1] for x in fl)} bad of {sum(x[2] for x in fl)} tiles checked")
    return 0 if not (r["dropped"] or r["home_dropped"] or any(x[1] for x in fl)) else 1


if __name__ == "__main__":
    sys.exit(main())
