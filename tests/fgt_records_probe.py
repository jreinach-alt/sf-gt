#!/usr/bin/env python3
"""fgt_records_probe.py — one real race of SUPERFORGE GT at a difficulty
level, driven on the pad: every car's line crossings, and (optionally) the
RESULTS page and the course records it left. A helper for
tests/test_fgt_records.py (int26 course records), not a test module; a
separate process so the test can run three at once, each under its own
address-space cap.

    python3 tests/fgt_records_probe.py EVENT LEVEL SCENARIO OUT.json [--results] [--shot PNG] [--name ABC]

LEVEL: 0 NORMAL, 1 HARD, 2 MAX .. 10 MAX 9X.
SCENARIO (as the 2026-12-06 measurement, records/measure.py):
  tail   the player in an AEGIR LM at its ceiling, held just behind the
         leading rival on the pad (never ahead of it), so no rival AHEAD of
         the player is the leader and the rubber band never eases the
         leader: the leading car runs its own pace.
  front  the same car from pole (SV_LAST = 1), driven flat out: a player
         quicker than the field.

The career is set as a save would have it on the menu before the race (the
harness's established test aid: play.Career poke_career and the level byte,
as tests/test_forge_gt_max_modes.py set_level). Nothing is written during the
race: the player's car is driven with the pad only.

Read every frame of the race (green to flag): each car's CF_LAP and the race
tick (US_TICKS) the frame it changes — a line crossing. Without --results the
race is followed until every rival has taken the flag (the player may still
be running: at the MAX levels it is far behind). With --results it runs to
the RESULTS page and reads: the BG3 text map in VRAM, the banners' palette,
US_RES_REC, US_RES_PLACE, US_LEVEL, the course records in work RAM (US_REC)
before the race and after RESULTS, and all of cartridge RAM after RESULTS.
Prints one `FGTREC {json}` line and writes OUT.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import fgt_drive as D  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
import play  # noqa: E402
import builds as B  # noqa: E402
import field_sweep as FS  # noqa: E402
import gen_game_data as C  # noqa: E402

SV_OPT, SV_LEVEL, SV_MRUN, SV_CHAMP = 51, 52, 67, 71
AEGIR = 7


def set_level(g, level):
    """The career's level as OPTIONS would leave it (tests/test_forge_gt_max_modes.py
    set_level): the level byte, HARD's bit from HARD up, the CHAMPION mark
    that opens it, and on a MAX level its climb with every event open."""
    b = bytearray(g.sav())
    b[SV_CHAMP] = max(b[SV_CHAMP], level)
    if level >= 2:
        b[SV_MRUN] = level << 4 | (len(C.EVENTS) - 1)
    b[SV_LEVEL] = level
    b[SV_OPT] = (b[SV_OPT] & ~play.OPT_HARD) | (play.OPT_HARD if level else 0)
    g.m.write_bytes(W, g.sym("US_SAV")["start"], bytes(b))


def run(event: int, level: int, scenario: str, results: bool, shot: str | None, name: str) -> dict:
    mask = sum(1 << p for p in B.ceiling(AEGIR))
    last = 1 if scenario == "front" else 0
    with Session() as s:
        g = s.g
        g.boot_to_home(name=name)
        g.poke_career(credits=500000, model=AEGIR, parts=mask, prog=len(C.EVENTS) - 1)
        g.set_options(last=last)
        set_level(g, level)
        g.tap("down")
        g.tap("up")
        rec_size = s.sym("US_REC")["size"]
        rec0 = list(s.m.read_bytes(W, s.at("US_REC"), rec_size))
        g.enter_event(event)
        track = g.g8("US_TRACK")
        path = g.load_path(track)
        npath = len(path)
        state = {"side": 0, "hold": 0, "flip": 0, "driver": "late"}
        cars = g.cars()
        n = len(cars)
        seen = [c["LAP"] for c in cars]
        crossed = [[] for _ in cars]
        nlaps = None
        frames = 0
        while frames < 60000 and g.scene() == D.SCENE_RACE:
            cars = g.cars()
            phase = g.race("US_PHASE")
            pad = {}
            if phase in (1, 2):
                now = g.race("US_TICKS")
                if nlaps is None:
                    nlaps = g.g8("US_LAPS")
                for i, r in enumerate(cars):
                    if r["LAP"] != seen[i]:
                        seen[i] = r["LAP"]
                        crossed[i].append((now, r["LAP"]))
                if not results and all(cars[i]["LAP"] > nlaps for i in range(1, n)):
                    break                           # every rival home
            if phase == 1 and scenario == "tail":
                prog = [r["LAP"] * npath + r["WP"] for r in cars]
                lead = max(range(1, n), key=lambda i: prog[i])
                gap = prog[lead] - prog[0]
                others = [c for i, c in enumerate(cars) if i != lead] if gap <= 4 else cars
                pad, _ = FS.pad_for(g, others, path, state)
                ls = cars[lead]["SPD"]
                cap = ls - 40 if gap <= 0 else (ls + 4 if gap == 1 else None)
                if cap is not None and cars[0]["SPD"] > cap:
                    pad.pop("b", None)
                    if cars[0]["SPD"] > cap + 24:
                        pad["y"] = True
                frames += 1
            elif phase == 1:
                pad, _ = FS.pad_for(g, cars, path, state)
                frames += 1
            s.m.advance(1, pad1=pad)
        out = {"event": event, "level": level, "scenario": scenario, "track": track, "laps": nlaps,
               "crossed": crossed, "rec_before": rec0, "name": name}
        if results:
            g.wait_scene(D.SCENE_MENU, max_frames=1500, settle=60)
            s.m.advance(60)
            rows = s.text_rows()
            out.update(
                page=s.u8("US_PAGE"), rows=rows,
                attrs=[[s.text_attr(r, c) for c in range(32)] for r in range(28)],
                res_rec=s.u8("US_RES_REC"), place=s.u8("US_RES_PLACE"),
                us_level=s.u8("US_LEVEL"),
                rec_after=list(s.m.read_bytes(W, s.at("US_REC"), rec_size)),
                battery=list(s.battery_bytes()),
                lapn=s.u8("US_LAPN"),
                lapt=list(s.m.read_bytes(W, s.at("US_LAPT"), 12)))
            if shot:
                s.screenshot(Path(shot))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("event", type=int)
    ap.add_argument("level", type=int)
    ap.add_argument("scenario", choices=("tail", "front"))
    ap.add_argument("out", type=Path)
    ap.add_argument("--results", action="store_true")
    ap.add_argument("--shot")
    ap.add_argument("--name", default="REC")
    a = ap.parse_args()
    r = run(a.event, a.level, a.scenario, a.results, a.shot, a.name)
    a.out.write_text(json.dumps(r))
    print("FGTREC " + json.dumps({k: r[k] for k in ("event", "level", "track", "laps")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
