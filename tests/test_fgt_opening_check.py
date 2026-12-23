"""runtime: ~3 min - lockstep. The console test build (make forge_gt_msu1_check).

The player's fault totals on the settled title while X, Y, L and R are held
(game/forge_gt/msu1/film_check.inc): after a whole film, after one with a
planted fault, and with no film; that the title is itself again on release,
that three of the four keys do nothing, that the title's code and START still
work after it — and that the released builds hold none of it.
FGT_OPENING_PACK=<base> runs it on <base>.msu / -1.pcm.
"""
import os
import shutil
import subprocess

import pytest

from test_fgt_opening import (M, REG, REGION, ROM, STD, SUPERFORGE, TITLE, W, K, Run, V,  # noqa: F401
                              frame, np)

CHECK = SUPERFORGE / "build" / "forge_gt_msu1_check.sfc"
MENU = 1
HOLD = {"x": True, "y": True, "l": True, "r": True}
CODE = ["left", "up", "down", "right", "up", "down", "right", "up", "l", "r"]
N = 90


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    if not os.environ.get("FGT_OPENING_BUILT"):
        r = subprocess.run(["make", "forge_gt_msu1_check"], cwd=SUPERFORGE, text=True, capture_output=True)
        assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
    d = tmp_path_factory.mktemp("check")
    shutil.copy(CHECK, d / "gt.sfc")
    base = os.environ.get("FGT_OPENING_PACK")
    if base:
        os.symlink(base + ".msu", d / "gt.msu")
        os.symlink(base + "-1.pcm", d / "gt-1.pcm")
    else:
        K.synthetic(d / "gt.sfc", N)
    return d / "gt.sfc"


def rows(r):
    """the text layer as VRAM holds it, rows 23..26."""
    b = r.m.read_bytes(M.SnesVideoRam, r.at("ES_V_FGT_TXT_MAP", "title") * 2 + 23 * 64, 4 * 64)
    w = np.frombuffer(b, "<u2").reshape(4, 32) & 0x3FF
    return ["".join(chr(t + 32) if t < 96 else "#" for t in x).strip() for x in w]


def test_the_readout_after_a_whole_film_and_the_title_after_it(files, tmp_path):
    n = len(V.read_file(files.with_suffix(".msu"))[REGION])
    with Run(files, tmp_path) as r:
        r.beat0().to(frame(K.TITLE_BEAT) + 30)
        assert r.scene() == TITLE and rows(r) == [""] * 4
        r.m.advance(6, pad1={"x": True, "y": True, "l": True})
        assert rows(r) == [""] * 4, "three of the keys were enough"
        r.m.advance(4)
        r.m.advance(6, pad1=HOLD)
        got = rows(r)
        print("readout:", got)
        # the switch to the title comes over the film's last pictures
        shown = int(got[1].split()[-1])
        assert got[0] == "FILM CHECK: NO FAULTS", got
        assert n - 3 <= shown <= n and got[1].startswith("PICTURES SHOWN"), got
        assert got[2].split() == ["SHORT", "0", "OUT", "OF", "ORDER", "0"], got
        assert got[3].split() == ["LATE", "0", "SEEK", "0", "OVER", "0"], got
        r.m.advance(1, pad1=HOLD)
        r.m.take_screenshot(str(SUPERFORGE / "build" / f"check_readout_{REGION}.png"))
        r.m.advance(8)
        assert rows(r) == [""] * 4, "the readout stayed up"
        for k in CODE:
            r.m.advance(2, pad1={k: True})
            r.m.advance(3)
        assert r.m.read_byte(W, r.at("US_CODE") & 0x1FFFF) == 1, "the title's code no longer works"
        r.m.advance(2, pad1={"start": True})
        for _ in range(200):
            if r.scene() == MENU and r.phase() == 0:
                break
            r.m.advance(1)
        else:
            raise AssertionError("START no longer leaves the title")


def test_a_fault_is_a_problem(files, tmp_path):
    """picture 20's sequence word planted wrong."""
    d = tmp_path / "bad"
    d.mkdir()
    shutil.copy(files, d / "gt.sfc")
    shutil.copy(files.with_name("gt-1.pcm"), d / "gt-1.pcm")
    p = V.read_file(files.with_suffix(".msu"))
    recs = {k: list(p[k][:60]) for k in ("ntsc", "pal")}
    at = V.P1_BYTES + V.P2_BYTES
    for x in recs.values():
        x[20] = x[20][:at] + b"\x63\x00" + x[20][at + 2:]
    V.write_file(d / "gt.msu", recs["ntsc"], recs["pal"])
    with Run(d / "gt.sfc", tmp_path) as r:
        r.beat0().to(frame(20))
        r.m.advance(1, pad1={"start": True})
        r.m.advance(30)
        r.m.advance(6, pad1=HOLD)
        got = rows(r)
        assert got[0] == "FILM CHECK: PROBLEM" and got[2].split()[-1] == "1", got


def test_without_a_film_it_says_so(files, tmp_path):
    d = tmp_path / "none"
    d.mkdir()
    shutil.copy(files, d / "gt.sfc")
    with Run(d / "gt.sfc", tmp_path) as r:
        r.m.advance(100)
        r.m.advance(1, pad1={"start": True})
        r.m.advance(30)
        r.m.advance(6, pad1=HOLD)
        assert rows(r)[0] == "THE FILM DID NOT PLAY"


def test_the_released_roms_hold_none_of_it():
    for rom in (ROM, STD):
        assert b"FILM CHECK" not in rom.read_bytes(), rom.name
    assert b"FILM CHECK" in CHECK.read_bytes()


def _career(rom, tmp_path, build, played):
    """From the settled title: a new career, a car bought, the first event
    raced for ten seconds on the throttle. -> what the game holds on the way.
    `played`: 30 beats of the opening are watched first; else the standard
    ROM's intro, skipped."""
    import play
    play.BUILD_NAME = build
    out = {}
    with Run(rom, tmp_path, build.replace("forge_gt", "fgt")) as r:
        n = r.m.get_memory_size(M.SnesSaveRam)
        r.m.write_bytes(M.SnesSaveRam, 0, bytes((i * 167 + 13) & 255 for i in range(n)))
        if played:
            r.beat0().to(frame(30))
        else:
            r.m.advance(120)
        r.m.advance(2, pad1={"start": True})
        r.m.advance(60)
        g = play.Career(r.m)
        g.tap("start")
        g.wait_scene(MENU)
        g.pick_driver(0, "ABC")
        out["home"] = (r.m.read_region(M.SnesCgRam), r.m.read_region(M.SnesSpriteRam), r.shot())
        g.poke_career(credits=900000)
        g.buy_car(1)
        out["career"] = g.sav()
        out["battery"] = r.m.read_region(M.SnesSaveRam)
        g.enter_event(0)
        # the grid, the lights, ten seconds of it
        f = 0
        while f < 800:
            r.m.advance(1, pad1={"b": True})
            f += 1
        out["race"] = (r.scene(), [(c["X"], c["Y"], c["SPD"], c["LAP"]) for c in g.cars()])
        out["muted"] = r.muted()
    # the power off and on again, the battery as it was left
    with Run(rom, tmp_path, build.replace("forge_gt", "fgt")) as r:
        out["kept"] = r.m.read_region(M.SnesSaveRam)
    return out


def test_after_the_film_it_is_the_same_game_and_it_saves(files, tmp_path):
    """The career, HOME's picture, the battery and a race's first ten seconds
    after 30 beats of the opening equal the standard ROM's under the same
    presses; the battery outlives a power cycle."""
    if REGION == "pal":
        pytest.skip("the save is the same code; NTSC covers it")
    a = _career(STD, tmp_path, "forge_gt", False)
    b = _career(files, tmp_path, "forge_gt_msu1", True)
    assert b["career"] == a["career"] and b["battery"] == a["battery"]
    # (the screen, not all of VRAM: the title skips its intro card's tiles after
    # the film, and nothing at HOME shows the cells they would have left)
    assert b["home"][:2] == a["home"][:2] and (b["home"][2] == a["home"][2]).all(), "HOME's picture differs"
    assert b["kept"] == b["battery"], "the battery did not outlive the power cycle"
    assert not b["muted"] and b["race"][0] == a["race"][0] == 2
    assert b["race"] == a["race"], "the race runs differently"
