#!/usr/bin/env python3
"""badge_late.py — how late (audit-3's instrument, kept as a tool; design record §3 quotes it): how late does the badge follow a real pass, and is it ever wrong for long?
usage: SF_REGION=ntsc|pal badge_late.py EVENT MODEL [FRAMES]
The order is mine, from positions alone: each car's nearest point of the circuit's line followed from
the grid (wraps counted as laps), distance = laps x length + arc to the projection. No tolerance: the
'true place' is 1 + the rivals strictly further round. The player alternates ten seconds of the tests'
scripted driving with ten seconds at 55 % of it, so the field passes it and is passed again.
A PASS is a change of the true place that then holds for 45 frames; its lateness is the frames until
the badge ON SCREEN (the tiles in its cell, read from VRAM as the test does) shows the new place."""
import math
import os
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import fgt_drive as D
from fgt_drive import Session
import test_forge_gt_race_view as V

event, model = int(sys.argv[1]), int(sys.argv[2])
frames = int(sys.argv[3]) if len(sys.argv) > 3 else 4800
region = os.environ.get("SF_REGION", "ntsc")
fps = 50.007 if region == "pal" else 60.0988
WORLD = 4096

robj = D.equates(D.GEN / "fgt_tracks.inc")
hud = D.equates(D.ASSETS / "fgt_hud_obj.inc")
sheet = (D.ASSETS / "fgt_hud_obj.bin").read_bytes()

with Session() as s:
    V.race(s, event=event, model=model)
    path = s.g.load_path(s.u8("US_TRACK"))
    n = len(path)
    pts = [(p[0], p[1]) for p in path]

    def wrap(d):
        return ((d + 2048) % WORLD) - 2048

    def d2(i, c):
        return wrap(c["X"] - pts[i % n][0]) ** 2 + wrap(c["Y"] - pts[i % n][1]) ** 2

    seg = [math.hypot(wrap(pts[(i + 1) % n][0] - pts[i][0]), wrap(pts[(i + 1) % n][1] - pts[i][1])) for i in range(n)]
    arc = [0.0]
    for d in seg[:-1]:
        arc.append(arc[-1] + d)
    length = sum(seg)
    cars0 = s.g.cars()
    near = [min(range(n), key=lambda i: d2(i, c)) for c in cars0]
    laps = [1 if i < n // 2 else 0 for i in near]

    def follow(cars):
        for k, c in enumerate(cars):
            best = min(range(near[k] - 8, near[k] + 9), key=lambda i: d2(i, c))
            if best >= n:
                laps[k] += 1
            elif best < 0:
                laps[k] -= 1
            near[k] = best % n

    def along(k, c):
        best = None
        for i in (near[k] - 1, near[k]):
            ax, ay = pts[i % n]
            bx, by = pts[(i + 1) % n]
            ux, uy = wrap(bx - ax), wrap(by - ay)
            px, py = wrap(c["X"] + c["FX"] / 256 - ax), wrap(c["Y"] + c["FY"] / 256 - ay)
            t = max(0.0, min(1.0, (px * ux + py * uy) / (seg[i % n] ** 2)))
            d = math.hypot(px - t * ux, py - t * uy)
            a = arc[i % n] + t * seg[i % n] - (length if i < 0 else 0)
            if best is None or d < best[0]:
                best = (d, a)
        return laps[k] * length + best[1]

    V.to_green(s)
    rows = []          # (frame, true place, US_PLACE, shown, min |gap|, gaps)
    for f in range(frames):
        if s.g.race("US_PHASE") != 1:
            break
        cars = s.g.cars()
        follow(cars)
        dist = [along(k, c) for k, c in enumerate(cars)]
        gaps = [dist[k] - dist[0] for k in range(1, 6)]
        true = 1 + sum(1 for g in gaps if g > 0)
        c = cars[0]
        tx, ty = D.play.aim(path, c["WP"] + 3, c)
        pad = D.steer_to(c, tx, ty)
        adv = path[(c["WP"] + 1) % n][3] * 8 * c["AISPD"] / 128.0
        if (f // 600) % 2 == 1:
            adv *= 0.55
        if c["SPD"] > adv + 40:
            pad["y"] = True
        elif c["SPD"] < adv:
            pad["b"] = True
        s.m.advance(1, pad1=pad)
        shown = V.badge_shown(s, robj, hud, sheet)
        rows.append((f, true, s.g.race("US_PLACE"), shown, min(abs(g) for g in gaps), list(gaps), s.g.race("US_PLN")))

    print(f"{region} event {event} model {model}: {len(rows)} race frames; places the player truly held: {sorted(set(r[1] for r in rows))}; "
          f"badge shown: {sorted(set(r[3] for r in rows if r[3]))}; frames with no badge: {sum(1 for r in rows if r[3] is None)}")
    ch = [(a[0], a[3], b[3]) for a, b in zip(rows[1:], rows) if a[3] != b[3]]
    busiest = max((sum(1 for g in ch if f0 <= g[0] < f0 + round(fps)) for f0, _a, _b in ch), default=0)
    print(f"   the badge on screen changed {len(ch)} times; most in one second: {busiest}")
    # passes
    passes = []
    i = 1
    while i < len(rows):
        if rows[i][1] != rows[i - 1][1]:
            new = rows[i][1]
            j = i
            while j < len(rows) and rows[j][1] == new:
                j += 1
            if j - i >= 45:
                late = next((k - i for k in range(max(0, i - 30), len(rows)) if rows[k][3] == new and all(rows[m][3] == new for m in range(k, min(k + 5, len(rows))))), None)
                passes.append((rows[i][0], rows[i - 1][1], new, late))
            i = j
        else:
            i += 1
    lates = [p[3] for p in passes if p[3] is not None]
    print(f"   real passes (a change of the true place that holds 45 frames): {len(passes)}: (frame, from, to, frames until the badge shows it; negative = the badge was there first)")
    print("     ", passes)
    if lates:
        ls = sorted(lates)
        print(f"   lateness in frames: min {ls[0]}, median {ls[len(ls) // 2]}, max {ls[-1]}  =  {ls[0] / fps:.2f} s, {ls[len(ls) // 2] / fps:.2f} s, {ls[-1] / fps:.2f} s on this console")
    # (column 6 of a row is the badge's tally, US_PLN: the engine no longer keeps the raw count)
    badge_ok = sum(1 for r in rows if r[3] == r[1])
    print(f"   the badge on screen equals the true place on {badge_ok} of {len(rows)} frames; "
          f"its tally peaked at {max(r[6] for r in rows)}")
    # how long is the badge wrong, and by how much, by how clear the player is
    for clear in (0, 8, 16, 24, 32, 40, 64):
        run, worst, total, off2 = 0, (0, None), 0, 0
        for r in rows:
            lo = 1 + sum(1 for g in r[5] if g > clear)
            hi = 1 + sum(1 for g in r[5] if g > -clear)
            if r[3] is not None and not lo <= r[3] <= hi:
                run += 1
                total += 1
                d = min(abs(r[3] - lo), abs(r[3] - hi))
                off2 += d >= 2
                if run > worst[0]:
                    worst = (run, r[0])
            else:
                run = 0
        print(f"   badge outside what cars within {clear} texels allow: {total} frames in all; longest run {worst[0]} frames ({worst[0] / fps:.2f} s) ending frame {worst[1]}; "
              f"frames out by two places or more: {off2}")
        if clear == 16 and worst[1] is not None:
            seg = [r for r in rows if worst[1] - worst[0] < r[0] <= worst[1]]
            print(f"      that run, every 20th frame (frame, true, badge, tally, gaps): {[(r[0], r[1], r[3], r[6], [round(g) for g in r[5]]) for r in seg[::20]]}")
            print(f"      raw count changes inside it: {sum(1 for a, b in zip(seg[1:], seg) if a[6] != b[6])}")
