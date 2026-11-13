#!/usr/bin/env python3
"""fgt_region_probe.py — one race start under ONE console region, measured in
REAL seconds. A helper for tests/test_forge_gt_region.py, not a test module.

A separate process because the emulator's region is fixed for the life of the
process (`SF_REGION`, read once by vendor/mesen_runner.py); the test forks
one probe per region and compares their JSON.

The script is written in seconds, not frames — a player holds the throttle
for five seconds on either console — and each region converts with its own
frame rate. Prints one `FGTRGN {json}` line.

    SF_REGION=pal python3 tests/fgt_region_probe.py
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402

# frames per second of each console's video (NTSC 60.0988, PAL 50.0070)
FPS = {"ntsc": 21_477_270 / (1364 * 262 - 2), "pal": 21_281_370 / (1364 * 312)}


# (event, frames after the green) at which SELECT is pressed. The pack is round
# the car for the first five seconds or so. The first event's are spread
# across them (audit-3's worst press was at 192); PINE RIDGE's are the presses
# audit-4 found dearest there, where the cars' redraw costs more.
# the race whose run home is scanned (audit-7 A7-1): ROOKIE CUP 3 cut to one
# lap at the green, so the flag comes with the field still close (the run
# home is dearest then) and the scan stays short
HOME_EVENT, HOME_LAPS = 2, 1

RESCUE_PRESSES = ((0, 120), (0, 176), (0, 192), (0, 216), (0, 280),
                  (1, 190), (1, 210), (1, 216), (1, 325), (1, 375))


def main() -> int:
    region = os.environ.get("SF_REGION", "ntsc").strip().lower() or "ntsc"
    fps = FPS[region]
    out = dict(region=region)
    with Session() as s:
        s.g.boot_to_home()
        out["pal_flag"] = s.m.read_u16(W, s.at("ES_RGN_PAL"))
        s.g.poke_career(credits=0, model=2, prog=11)
        s.g.enter_event(2, settle=1)             # the oval: a long straight
        # ---- the countdown: frames from the scene's first tick to the start -
        fr = s.at("US_FRAMES", "race")
        while s.m.read_u16(W, fr) == 0:
            s.m.advance(1)
        frames = 1
        while s.g.race("US_PHASE") == 0:
            s.m.advance(1)
            frames += 1
        out["countdown_s"] = frames / fps
        # (the five rivals stay: the grid off the line is the busiest the
        # frame gets, and that is what the overrun check should measure. The
        # run is tick-for-tick the same on both consoles — the pad is held —
        # so a bump, if there is one, is the same bump.)
        # ---- five real seconds of throttle, then two of full lock ------------
        c0 = s.g.cars()[0]
        dist, prev, dropped, worst = 0.0, c0, 0, 0
        f0 = s.m.read_u16(W, fr)
        lines = 312 if region == "pal" else 262
        n_straight, n_turn = round(5.0 * fps), round(2.0 * fps)
        for i in range(n_straight + n_turn):
            pad = {"b": True} if i < n_straight else {"b": True, "right": True}
            s.m.advance(1, pad1=pad)
            c = s.g.cars()[0]
            dist += math.hypot(((c["X"] - prev["X"] + 2048) % 4096) - 2048 + (c["FX"] - prev["FX"]) / 256,
                               ((c["Y"] - prev["Y"] + 2048) % 4096) - 2048 + (c["FY"] - prev["FY"]) / 256)
            prev = c
            if i == n_straight - 1:
                out["dist_5s"] = dist
                out["speed_5s"] = c["SPD"]
                h5 = c["H"]
            v = s.m.read_u16(W, s.at("US_LOAD_V"))
            worst = max(worst, v - 225 if v >= 225 else v + lines - 225)
        f1 = s.m.read_u16(W, fr)
        out["dropped"] = (n_straight + n_turn) - (f1 - f0)
        out["worst_lines"] = worst
        out["lines"] = lines
        out["turned_2s"] = (prev["H"] - h5) & 0xFFFF
        out["dist_7s"] = dist
        clk = s.m.read_bytes(W, s.at("US_CLOCK", "race"), 6)
        out["clock_s"] = clk[4] * 60 + clk[2] + clk[0] / 60.0
        out["real_s"] = (n_straight + n_turn) / fps
        out["ticks"] = s.g.race("US_TICKS")
    # ---- the frames after a rescue (audits 2 and 3: the costliest the game has) --
    # The full grid, the throttle held from the green, SELECT once: the camera
    # jumps and the map streamer and the cars' redraw both peak in the frames
    # after it. The press is tried at several moments on two circuits while
    # the pack is still round the car, and the forty frames after each are
    # measured.
    worst, dropped, per = 0, 0, {}
    for event, after_green in RESCUE_PRESSES:
        with Session() as s:
            s.g.boot_to_home()
            s.g.poke_career(credits=0, model=2, prog=11)
            s.g.enter_event(event, settle=1)
            fr = s.at("US_FRAMES", "race")
            while s.g.race("US_PHASE") == 0:
                s.m.advance(1)
            s.m.advance(after_green, pad1={"b": True})
            prev, seen, costs = s.m.read_u16(W, fr), False, []
            for i in range(44):
                s.m.advance(1, pad1={"b": True, "select": True} if i == 0 else {"b": True})
                now = s.m.read_u16(W, fr)
                dropped += now != (prev + 1) & 0xFFFF
                prev = now
                seen = seen or bool(s.g.race("US_EV") & (1 << 9))
                v = s.m.read_u16(W, s.at("US_LOAD_V"))
                costs.append(v - 225 if v >= 225 else v + lines - 225)
            assert seen, f"event {event}: SELECT {after_green} frames after the green rescued nobody"
            per[f"{event}:{after_green}"] = max(costs)
            worst = max(worst, max(costs))
    # manual gears: a press of R is ONE gear — on PAL too, where one frame in
    # five runs two race ticks and the second must not take the press again.
    # Ten presses a frame apart in phase, so every frame of the five is tried.
    steps = []
    for phase in range(10):
        with Session() as s:
            s.g.boot_to_home()
            s.g.poke_career(credits=0, model=2, prog=11)
            s.g.set_options(manual=True)
            s.g.enter_event(0, settle=1)
            while s.g.race("US_PHASE") == 0:
                s.m.advance(1)
            s.m.advance(20 + phase)
            before = s.g.race("US_GEAR")
            s.m.advance(1, pad1={"r": True})
            s.m.advance(3)
            steps.append(s.g.race("US_GEAR") - before)
    out["gear_steps"] = steps
    # ---- a manual career's race, tick by tick (audit-5 A5-1): the whole cars
    # block — but CF_PROG, the along-the-line measure, which is taken on a
    # different tick of a PAL two-tick frame by design — plus the gearbox's
    # state, after every frame, keyed by the race tick it ended on. Two runs
    # with the pad held (no presses, so the input is the same on every tick
    # of either console): first gear on and off the limiter, and a lap with
    # the d-pad held through the bends, where the audit saw the drift.
    import hashlib
    import play
    prog = play.FIELDS.index("PROG")
    ticks = {}
    # A third race shifts (audit-6 A6-7: the first two never leave first gear):
    # R early and often — second, third and fourth before the speed wants
    # them, so the engine labours — then L once. A press is taken by the
    # FIRST tick of a frame, so each is made on a race tick that is never the
    # second tick of a PAL two-tick frame (those are the multiples of six:
    # the scene's fifth frame runs ticks 5 and 6, its tenth 11 and 12, …),
    # and the tick each gear change landed on is recorded and compared too.
    shifts = {207: "r", 237: "r", 267: "r", 387: "r", 567: "l"}
    assert all(t % 6 for t in shifts)
    gear_at = {}
    for name, event, pad in (("limiter", 0, {"b": True}), ("bends", 2, {"b": True, "right": True}),
                             ("shifts", 2, {"b": True})):
        with Session() as s:
            s.g.boot_to_home()
            s.g.poke_career(credits=0, model=2, prog=11)
            s.g.set_options(manual=True)
            s.g.enter_event(event, settle=1)
            while s.g.race("US_PHASE") == 0:
                s.m.advance(1)
            cars, size = s.at("US_CARS", "race"), s.sym("US_CARS", "race")["size"]
            digests = {}
            changes, gear = [], s.g.race("US_GEAR")
            for _ in range(round(15 * fps)):
                p = dict(pad)
                if name == "shifts" and s.g.race("US_TICKS") + 1 in shifts:
                    p[shifts[s.g.race("US_TICKS") + 1]] = True
                s.m.advance(1, pad1=p)
                if s.g.race("US_GEAR") != gear:
                    gear = s.g.race("US_GEAR")
                    changes.append((s.g.race("US_TICKS"), gear))
                raw = bytearray(s.m.read_bytes(W, cars, size))
                raw[prog * 12:prog * 12 + 12] = bytes(12)
                raw += s.m.read_bytes(W, s.at("US_MPULL", "race"), 2)
                raw += s.m.read_bytes(W, s.at("US_GEAR", "race"), 2)
                digests[s.g.race("US_TICKS")] = hashlib.md5(bytes(raw)).hexdigest()[:12]
            ticks[name] = digests
            gear_at[name] = changes
    out["manual_ticks"] = ticks
    out["manual_gear_changes"] = gear_at
    # ---- mid-race (audit-6 A6-3): the probes above measure the start and the
    # frames after a rescue, and the dearest frames were neither — they were
    # PAL two-tick frames with the pack together a few seconds into WORLD GP
    # 1 on RED MESA (one over 95 %, one overrun). The first twenty seconds of
    # that race, frame by frame, with the sweep's driver (tools/fgt/frame_scan.py).
    import frame_scan
    r = frame_scan.scan(9, 20.0)
    out["midrace_worst_lines"] = r["worst"]
    out["midrace_dropped"] = len(r["dropped"])
    out["midrace_top"] = r["top"][:4]
    # ---- after the flag (audit-7 A7-1): the scans above stop at the flag, and
    # twelve frames after it the podium sting's load cost ~85 lines on top of
    # the run home — a PAL two-tick frame overran. A race to its flag and on
    # through the run home until the scene begins to leave, frame by frame.
    # Whether that frame falls on a PAL two-tick frame depends on the phase
    # the player crosses the line on, so on PAL EVERY frame after the flag is
    # made a two-tick one: the run home at its worst, whatever the phase.
    r = frame_scan.scan(HOME_EVENT, laps=HOME_LAPS, two_ticks_home=region == "pal")
    out["home_frames"] = r["home_frames"]
    out["home_worst_lines"] = r["home_worst"]
    out["home_dropped"] = len(r["home_dropped"])
    out["home_top"] = r["home_top"][:4]
    out["home_tick_counts"] = r["home_tick_counts"]
    out["home_race_worst_lines"] = r["worst"]
    out["home_race_dropped"] = len(r["dropped"])
    out["rescue_worst_lines"] = worst
    out["rescue_dropped"] = dropped
    out["rescue_by_press"] = per
    print("FGTRGN " + json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
