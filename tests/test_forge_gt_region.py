"""forge_gt (SUPERFORGE GT) — the same race on a 50 Hz console.

runtime: about six minutes on an idle machine (two forked probes, one per region, each booting
the game eleven times; then the units probe, once per region, four power-ons each).

A PAL machine shows 50 frames a second. Left alone, a game that advances once
a frame runs at five sixths speed there. This rail's race tick is 1/60 s on
either console: on PAL every fifth frame runs a sixth tick (scenes/race.asm).

`tests/fgt_region_probe.py` runs the same script — written in SECONDS — under
each region and reports, in real time: how long the start lights take, how
far the car travels in five seconds of throttle, how far its nose turns in
two seconds of lock, what the race clock says, and whether any frame overran.
The two consoles must agree to within a frame's worth of rounding.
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


@pytest.fixture(scope="module")
def probes():
    D.build()
    out = {}
    for region in ("ntsc", "pal"):
        env = dict(os.environ, SF_REGION=region)
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_region_probe.py")],
                           cwd=SUPERFORGE, env=env, capture_output=True, text=True)
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTRGN ")]
        assert r.returncode == 0 and line, f"{region} probe failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
        out[region] = json.loads(line[-1][7:])
    return out


def test_each_console_knows_what_it_is(probes):
    assert probes["ntsc"]["pal_flag"] == 0 and probes["pal"]["pal_flag"] == 1
    assert probes["ntsc"]["lines"] == 262 and probes["pal"]["lines"] == 312


def test_the_start_lights_take_the_same_time(probes):
    n, p = probes["ntsc"]["countdown_s"], probes["pal"]["countdown_s"]
    assert abs(n - 200 / 60.0) < 0.05, f"NTSC countdown {n:.3f} s"
    assert abs(p - n) < 0.05, f"countdown: {n:.3f} s on NTSC, {p:.3f} s on PAL"


def test_the_car_covers_the_same_ground_in_the_same_time(probes):
    n, p = probes["ntsc"], probes["pal"]
    ratio = p["dist_5s"] / n["dist_5s"]
    assert 0.985 < ratio < 1.015, \
        f"five seconds of throttle: {n['dist_5s']:.1f} texels NTSC, {p['dist_5s']:.1f} PAL ({ratio:.4f})"
    assert abs(p["speed_5s"] - n["speed_5s"]) <= 12, "the two cars were at different speeds"
    # uncorrected, PAL would cover five sixths of the ground
    assert ratio > 0.95


def test_the_nose_turns_at_the_same_rate(probes):
    n, p = probes["ntsc"]["turned_2s"], probes["pal"]["turned_2s"]
    assert n > 3000
    assert abs(p - n) < 0.03 * n, f"two seconds of lock: {n} heading units NTSC, {p} PAL"


def test_the_race_clock_keeps_real_time_on_both(probes):
    for region in ("ntsc", "pal"):
        pr = probes[region]
        assert abs(pr["clock_s"] - pr["real_s"]) < 0.06, \
            f"{region}: {pr['real_s']:.3f} s of racing reads {pr['clock_s']:.3f} on the clock"


def test_no_frame_overruns_on_either_console(probes):
    for region in ("ntsc", "pal"):
        pr = probes[region]
        assert pr["dropped"] == 0, f"{region}: {pr['dropped']} frame(s) overran"
        assert pr["worst_lines"] < 0.95 * pr["lines"], \
            f"{region}: the busiest frame took {pr['worst_lines']} of {pr['lines']} lines"


def test_the_frames_after_a_rescue_fit_too(probes):
    """Audits 2 and 3: a rescue moves the camera at once, and the frames after
    it were the costliest the game had — within three scanlines of a dropped
    frame — with no test looking. SELECT pressed in the pack at ten moments
    after the green on two circuits, on each console: no frame dropped, and
    the busiest of the forty after each press under 95 % of the frame."""
    for region in ("ntsc", "pal"):
        pr = probes[region]
        assert pr["rescue_dropped"] == 0, f"{region}: {pr['rescue_dropped']} frame(s) dropped after a rescue"
        assert pr["rescue_worst_lines"] < 0.95 * pr["lines"], \
            f"{region}: after a rescue a frame took {pr['rescue_worst_lines']} of {pr['lines']} lines " \
            f"(by press: {pr['rescue_by_press']})"


def test_one_press_of_the_shifter_is_one_gear_on_either_console(probes):
    for region in ("ntsc", "pal"):
        assert probes[region]["gear_steps"] == [1] * 10, \
            f"{region}: presses of R a frame apart in phase moved the box {probes[region]['gear_steps']} gears"


def test_a_manual_race_is_tick_for_tick_the_same_on_either_console(probes):
    """Audit-5 A5-1: with manual gears the limiter / labouring state was
    worked out once a frame, and the first tick of a PAL two-tick frame drove
    with the last frame's — so a manual career's race drifted from the NTSC
    one (the player's speed by up to 136/256 texel a tick within seven
    seconds). Every car's state (but CF_PROG) and the gearbox's, at every
    race tick both consoles ended a frame on, over fifteen seconds of three
    races — first gear held, the d-pad held through the bends, and (audit-6
    A6-7) a race shifting up early through the gears, labouring, and down
    once — identical; and the gear changes landed on the same ticks."""
    changes = {r: probes[r]["manual_gear_changes"]["shifts"] for r in ("ntsc", "pal")}
    assert len(changes["ntsc"]) == 5 and [g for _t, g in changes["ntsc"]] == [2, 3, 4, 5, 4], \
        f"the shifting race did not shift as scripted: {changes['ntsc']}"
    assert changes["ntsc"] == changes["pal"], f"the gear changed on different ticks: {changes}"
    for name in ("limiter", "bends", "shifts"):
        n, p = probes["ntsc"]["manual_ticks"][name], probes["pal"]["manual_ticks"][name]
        common = sorted(set(n) & set(p), key=int)
        assert len(common) > 600, f"{name}: only {len(common)} ticks in common"
        bad = [t for t in common if n[t] != p[t]]
        assert not bad, f"{name}: the consoles' races differ from tick {bad[0]} on ({len(bad)} of {len(common)} ticks)"


def test_the_dearest_mid_race_frames_fit_too(probes):
    """Audit-6 A6-3: whole races scanned frame by frame found the dearest
    frames mid-race, not at the start the probes measured — PAL two-tick
    frames with the pack together on RED MESA, one over 95 % and one that
    overran. WORLD GP 1's first twenty seconds, on each console: no frame
    dropped (counted by the scene's own frame counter, which an overrun frame
    does not step), and every frame under 95 % of its lines."""
    for region in ("ntsc", "pal"):
        pr = probes[region]
        assert pr["midrace_dropped"] == 0, f"{region}: {pr['midrace_dropped']} frame(s) dropped mid-race"
        assert pr["midrace_worst_lines"] < 0.95 * pr["lines"], \
            f"{region}: mid-race a frame took {pr['midrace_worst_lines']} of {pr['lines']} lines ({pr['midrace_top']})"


def test_the_run_home_after_the_flag_fits_too(probes):
    """Audit-7 A7-1: twelve frames after the player's flag the podium sting
    was loaded into the audio CPU in one frame — ~85 lines on top of the run
    home's — and on a PAL two-tick frame that overran (one repeated picture
    as the field ran home); nothing scanned past the flag. A race (ROOKIE
    CUP 3, cut to one lap at the green) from the flag on through the run
    home until the scene begins to leave, frame by frame, on each console —
    on PAL with every one of those frames made a two-tick frame, the worst a
    run-home frame can be whatever the phase the player crossed on: no
    frame dropped (the scene's own frame counter steps by one every frame),
    and every frame's work ends under 95 % of its lines."""
    for region in ("ntsc", "pal"):
        pr = probes[region]
        assert pr["home_frames"] > 120, f"{region}: only {pr['home_frames']} frames after the flag were scanned"
        if region == "pal":
            assert set(pr["home_tick_counts"]) == {"2"}, \
                f"pal: the run home was not two ticks a frame throughout: {pr['home_tick_counts']}"
        assert pr["home_race_dropped"] == 0 and pr["home_race_worst_lines"] < 0.95 * pr["lines"], \
            f"{region}: before that race's flag a frame took {pr['home_race_worst_lines']} of {pr['lines']} " \
            f"lines ({pr['home_race_dropped']} dropped)"
        assert pr["home_dropped"] == 0, f"{region}: {pr['home_dropped']} frame(s) dropped after the flag"
        assert pr["home_worst_lines"] < 0.95 * pr["lines"], \
            f"{region}: after the flag a frame took {pr['home_worst_lines']} of {pr['lines']} lines " \
            f"({pr['home_top']})"


# =============================================================================
# a new career's unit of speed follows the console (the owner: "let's make MPH
# the default ... or, if you're able to read the region hardware at startup,
# change the default appropriately")
# =============================================================================
@pytest.fixture(scope="module")
def units():
    """tests/fgt_units_probe.py forked under each region, one at a time."""
    D.build()
    out = {}
    for region in ("ntsc", "pal"):
        env = dict(os.environ, SF_REGION=region)
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_units_probe.py")],
                           cwd=SUPERFORGE, env=env, capture_output=True, text=True)
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTUNITS ")]
        assert r.returncode == 0 and line, f"{region} probe failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
        out[region] = json.loads(line[-1][9:])
    return out


OPT_MPH = 1                                      # forge_gt.inc


def test_a_new_career_speaks_the_consoles_unit(units):
    """A new career begun on an NTSC console (the US's, and Japan's: the
    hardware cannot tell them apart) reads mph; on a PAL console, km/h. Read
    where the game keeps and shows it: the options byte in work RAM and in
    the career's battery slot, and the race HUD's unit label as the text
    layer in VRAM spells it. A DEBUG session's fresh career follows the same
    rule."""
    for region, mph in (("ntsc", True), ("pal", False)):
        u = units[region]
        assert u["pal_flag"] == (0 if mph else 1), f"{region}: the console reported {u['pal_flag']}"
        want = OPT_MPH if mph else 0
        assert u["new_opt"] & OPT_MPH == want and u["new_opt_battery"] & OPT_MPH == want, \
            f"{region}: a new career's options byte is {u['new_opt']} (battery {u['new_opt_battery']})"
        assert u["new_hud"] == ("MPH" if mph else "KM/H"), f"{region}: the HUD reads {u['new_hud']}"
        assert u["debug_opt"] & OPT_MPH == want, f"{region}: a DEBUG career's options byte is {u['debug_opt']}"


def test_an_existing_career_keeps_its_own_unit(units):
    """A career saved with the other unit (SPEED changed on OPTIONS, saved at
    once) keeps it across a power cycle on the same console: the region's
    default is a new career's only — the options byte read back after the
    power-on, and the HUD of its next race."""
    for region in ("ntsc", "pal"):
        u = units[region]
        assert u["kept_opt_before"] == u["new_opt"]
        assert u["changed_opt"] == u["new_opt"] ^ OPT_MPH == u["changed_opt_battery"], u
        assert u["kept_opt"] == u["changed_opt"], f"{region}: the saved unit did not survive: {u}"
        assert u["kept_hud"] == ("MPH" if u["kept_opt"] & OPT_MPH else "KM/H"), \
            f"{region}: the kept career's HUD reads {u['kept_hud']}"
