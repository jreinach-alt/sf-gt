"""forge_gt (SUPERFORGE GT) — no frame dropped where the field meets a spun car.

runtime: about 30 min (six whole races, one emulator at a time, each in its own
process: tests/fgt_spin_probe.py).

The way round a stopped or crawling player's car (engine/features/fgt_race/
fgt_lines.asm fgtl_round_far) is the dearest thing a rival does: it looks at
every line and lane on both sides of the car and reads the floor at each way
it might take. It runs only where a rival meets a slow player's car — so a
whole clean race never runs it, and the frame scans of clean races (the
laptimes and region tests) cannot see what it costs. int22 made it dearer (a
second look on the other side, a busy rival going round too) and the int22
audit-2 (N-1) found the frames it runs on at the edge: a scripted spin dropped
a frame on NTSC STREET CUP 2 (int21 dropped one on PRO TROPHY 1's), and a
PAL frame of 307 lines of 312 where a rival followed a crawling player.

What each test READS (CLAUDE.md "a test name is a contract"): the race of
tools/fgt/field_sweep.race (the stock class car, the `sweep` driver) with its
scripted mistake — braked to rest by the pad at half of lap 1, 150 ticks at
rest, then racing on — and after EVERY race frame the main loop's own stamp
(US_LOAD_V: the scanline its work for the frame ended on) and the 60 fps
witness (US_FRAMES, stepping by one); and every rival's CF_PASS, PS_ROUND —
the rival going round the spun car — which is the evidence that the race
exercised the way round (a race in which no rival went round the car would
pass these bounds without having tested anything).

The races: STREET CUP 2 (RED MESA, the audit's dropped NTSC frame), PRO
TROPHY 1 (SUNSET BAY revisit, int21's), ROOKIE CUP 1 (SUNSET BAY), on NTSC and
on PAL (a PAL frame runs two race ticks every fifth frame: the dearest).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402

EVENTS = {"street-cup-2": 4, "pro-trophy-1": 6, "rookie-cup-1": 0}
BUDGET = 0.95                       # of the console's lines (the laptimes test's bound)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def spin(event: int, region: str) -> dict:
    env = dict(os.environ, SF_REGION=region)
    r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_spin_probe.py"), str(event)],
                       cwd=SUPERFORGE, env=env, capture_output=True, text=True, timeout=3600)
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTSPIN ")]
    assert r.returncode == 0 and line, f"{region} probe failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    return json.loads(line[-1][8:])


@pytest.mark.parametrize("region", ["ntsc", "pal"])
@pytest.mark.parametrize("name", list(EVENTS))
def test_no_frame_is_dropped_where_the_rivals_go_round_a_spun_car(name, region):
    """The whole race with the mistake, every frame: no frame the main loop
    overran (US_FRAMES steps by one), every frame under 95 % of the console's
    lines — the frames round the rivals going round the car at rest included;
    and at least one rival did go round it (PS_ROUND), or the race did not
    test the way round at all."""
    p = spin(EVENTS[name], region)
    lines = p["lines"]
    print(f"\n{name} {region}: worst frame {p['worst']} of {lines} (frame, tick: {p['top'][0][1:]}); "
          f"round the spun car {p['near_worst']} (rivals {p['round_cars']} going round "
          f"{p['round_frames']} frames); dropped {p['dropped']}; {p['mistake_line']}")
    assert p["round_cars"], f"{name} {region}: no rival went round the spun car — the race did not test it"
    assert not p["dropped"], f"{name} {region}: frame(s) the main loop overran (race frame, tick): {p['dropped']}"
    assert p["worst"] < BUDGET * lines, \
        f"{name} {region}: the dearest frame took {p['worst']} of {lines} lines (frame, tick {p['top'][0][1:]})"
