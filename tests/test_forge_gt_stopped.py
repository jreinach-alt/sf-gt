"""forge_gt (SUPERFORGE GT) — rivals go round a stopped or crawling player's car.

The owner: "Regarding stopped players, that's a bug. We have passing
patterns, use them." With the player's car stopped on the circuit the
rivals that came up behind it followed it at its speed, 0, and queued
there (ROOKIE CUP 2: three rivals stopped behind it and never finished).
Now a rival going round it (engine/features/fgt_race/fgt_lines.asm
fgtl_round): onto another line or lane, beside it, four stations by, home.

runtime: about forty minutes on a loaded machine (eight whole races, one
emulator a case: tests/fgt_lines_cases.py pstop).

Each case: the field races 20 s with the player's car parked off the
circuit; then the player's car is put on the road where no rival is within
ten stations behind it or three ahead, and held there every frame (at rest,
or crawling at a tenth of the quickest rival's pace), the kernel left to find
it on the lap by itself; the race runs until every rival is home. What each
test reads, and why it is the output:

  * every rival's station and fraction (CF_ST, CF_SF) against the player's
    car's place along the lap, every frame: an encounter opens when a rival
    is within 8 stations behind it and closes when that rival is four
    stations ahead of it on its own line again (CF_PASS 0, CF_LAT 0) —
    its length is the time the pass took;
  * the kernel's own contact hold (CF_HIT re-armed: lines_watch.
    kernel_contacts) against the player's box and between rivals;
  * the floor under every rival (the ROM's world map and surface table);
  * every rival's CF_PLACE: home.

The places, on ROOKIE CUP 2 (PINE RIDGE) and STREET CUP 1 (NEON HARBOR):
on the racing line (INSIDE, the two quickest cars') half-way down the
longest straight — on NEON HARBOR in the Warehouse split instead, where no
car may change across the island; on it at the tightest bend's apex; across
the road there (on the centre line, turned a quarter); and crawling from
the straight.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))

import fgt_drive as D  # noqa: E402

PASS_BY = 20.0           # s: a rival within 8 stations behind the player's car to 4 stations by and home.
                         # (Two rivals reaching a crawling car together in NEON HARBOR's S take turns:
                         # the second waits for the first's strip, 14.4 s measured; a queue was forever.)
CASES = [(1, "straight"), (1, "apex"), (1, "across"), (1, "crawl"),
         (3, "split"), (3, "apex"), (3, "across"), (3, "crawl")]


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


def case(*args) -> dict:
    """tests/fgt_lines_cases.py in its own process (one emulator a process)."""
    r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_lines_cases.py"), *map(str, args)],
                       cwd=SUPERFORGE, capture_output=True, text=True, timeout=3600)
    line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTCASE ")]
    assert r.returncode == 0 and line, f"case {args} failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    return json.loads(line[-1][8:])


@pytest.mark.parametrize("event,where", CASES)
def test_every_rival_goes_round_the_stopped_players_car_and_finishes(event, where):
    """The player's car stopped (or crawling) where it is put; every rival
    comes up behind it, goes round it within PASS_BY of being within 8
    stations behind it (four stations by, on its own line again), every
    time it comes round; never a tick of contact with it or between rivals,
    never a wheel off the road; every rival home (CF_PLACE)."""
    args = ["pstop", event, "straight" if where == "split" else where, 600] + (["split"] if where == "split" else [])
    r = case(*args)
    print(f"{where}: at station {r['at']} (of {r['S']}), line {r['line']}, {r['lat']} texels off it, "
          f"{r['share']} of the pace; encounters {r['encounters']}; passes {r['passes']}; home {r['home']}; "
          f"slow {r['slow']}")
    assert r["split"] == (where == "split")
    for i, enc in r["encounters"].items():
        assert enc, f"rival {i} never came up on the player's car (the construction did not exercise it)"
        for t0, took in enc:
            assert took <= 60 * PASS_BY, \
                f"rival {i} took {took / 60:.1f} s to get by the player's car (from {t0 / 60:.1f} s)"
        assert r["open"][i] is None, \
            f"rival {i} was behind the player's car {r['open'][i] / 60:.1f} s at the end and never by"
    assert r["rp_ticks"] == 0, f"rivals touched the player's car (tick, rival, 0): {r['rp']}"
    assert r["rr_ticks"] == 0, f"rivals touched each other: {r['rr']}"
    assert not any(r["off"].values()), f"rivals off the road (ticks): {r['off']}"
    assert all(h is not None for h in r["home"].values()), f"rivals not home: {r['home']} after {r['ticks']} ticks"
