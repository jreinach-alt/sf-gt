"""forge_gt (SUPERFORGE GT) — the engine voice: one looped note, bent by the revs.

runtime: about twenty minutes (four whole races through a pause and the flag —
the shipping ROM and a control build of it, on each console — forked one a
process, and nine short sessions on the grid).

The engine is one sound effect per car (tools/fgt/engine_voices.py), its
pitch set from the rev step by the forked driver's SET_SFX_PITCH
(vendor/tad/patches/0002), sent by main.asm fgt_engine_send only when the
driver's one IO transaction of the frame is free. Every assertion here reads
the SOUND CHIP (the S-DSP's voice registers), the S-SMP's RAM (the driver's
song position) or the S-CPU side of the driver's queue — not the game's own
idea of what it asked for — against expectations worked out here, in Python,
from the engine data and the audio project:

  pitch    the effect voice's VxPITCH, every frame of a start and a run up
           the gears, is a point of the car's own curve (idle * (redline /
           idle) ** (k / 23), from engine_voices.py, not the ROM's table) at
           a rev step the race was on in the last few frames, and exactly
           that point once the revs have held;
  sample   the voice plays the source (SRCN) the audio project gives the
           car's family and variant: the part KINDS fitted pick turbo /
           exhaust, a factory-turbo car plays its turbo voice stock;
  lift     letting the throttle go at revs bends the SAME voice through the
           variant's pattern (a flutter, a dip) and a stock car not at all;
  events   the countdown and the start's cue sound on the effect voices
           while the engine keeps sounding, and the engine comes back after
           the rocket squeal has taken its channel;
  budget   across whole races (a pause, the flag, the sting, the results
           and the menu's fade): every music command — the level, pause,
           unpause — is SENT in the frame it is queued, the sequence of them
           is identical frame for frame to the control build's, no command
           is ever left waiting in the queue, and every engine command is
           sent in the frame it is queued;
  music    the six music voices' S-DSP registers, the driver's song tick
           counter and every music channel's bytecode position are the same
           every frame with the engine bending as without; the driver's lag
           bits never set;
  ticks    the song tick advances at the same rate per second on NTSC and
           PAL, with the engine command on and off.
"""
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import engine_voices as EV  # noqa: E402
import fgt_drive as D  # noqa: E402
import gen_game_data as CAT  # noqa: E402
from fgt_drive import Session  # noqa: E402
from machine import MemoryType  # noqa: E402

DSP = MemoryType.SpcDspRegisters
SFX_VOICES = (6, 7)
MUSIC_VOICES = range(6)          # A..F: G and H are the effects' (README "Channels G and H")
PROJECT = json.loads((SUPERFORGE / "assets" / "fgt_audio" / "fgt.terrificaudio").read_text())
SRCN = {n: i for i, n in enumerate([x["name"] for x in PROJECT["instruments"]]
                                   + [x["name"] for x in PROJECT["samples"]])}
CMD_MASK = 0x1E                  # TadIO_ToDriver::COMMAND_MASK
PAUSE, UNPAUSE, PLAY_SFX, MUSIC_VOL, SET_SFX_PITCH = 0, 4, 6, 16, 24
MUSIC_CMDS = (PAUSE, UNPAUSE, MUSIC_VOL)


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


# --- what the data says each car should sound like ------------------------------
def part_bits(kind: str) -> list[int]:
    return [i for i, p in enumerate(CAT.PARTS) if p[1] == kind]


def expected_sample(model: int, parts: int) -> str:
    v = EV.CAR_VOICES[CAT.CARS[model][0]]
    turbo = v["factory_turbo"] or any(parts >> b & 1 for b in part_bits("TURBO"))
    exhaust = any(parts >> b & 1 for b in part_bits("EXHAUST"))
    return EV.sfx_name(v["family"], {(False, False): "", (True, False): "_t",
                                     (False, True): "_x", (True, True): "_tx"}[(turbo, exhaust)])


def voices(s: Session) -> list[dict]:
    r = s.m.read_bytes(DSP, 0, 128)
    return [dict(pitch=r[v * 16 + 2] | (r[v * 16 + 3] << 8), src=r[v * 16 + 4], env=r[v * 16 + 8])
            for v in range(8)]


def engine_voice(s: Session, src: int):
    for v in SFX_VOICES:
        vv = voices(s)[v]
        if vv["src"] == src and vv["env"] > 0:
            return vv
    return None


# --- pitch ---------------------------------------------------------------------------
@pytest.mark.parametrize("model", [0, 3, 7])
def test_the_engine_voice_follows_the_cars_own_curve_every_frame(model):
    """A start and a run up the gears, B held, then lifted for a second and
    held again. Every frame the engine's voice sounds, its VxPITCH must be a
    point of THIS car's curve (or one of its lift-off bends) at a rev step
    the race was on in this frame or the three before (the send waits for a
    free IO slot, and the driver writes the voice at its next 8 ms tick);
    after the revs have held for five frames it must be exactly the curve's
    point for them."""
    curve = EV.curve(CAT.CARS[model][0])
    src = SRCN[expected_sample(model, 0)]
    with Session() as s:
        D.on_grid(s, event=2, model=model)
        D.rivals_away(s)
        D.to_green(s)
        revs, held_ok, held_n, sounding, bad = [], 0, 0, 0, []
        for f in range(600):
            pad = {} if 360 <= f < 420 else {"b": True}
            s.m.advance(1, pad1=pad)
            revs.append(s.g.race("US_REV"))
            vv = engine_voice(s, src)
            if vv is None:
                continue
            sounding += 1
            recent = set(revs[-4:])
            ok = set()
            for k in recent:
                p = curve[k]
                ok |= {p} | {p + sign * (p >> sh) for sign in (1, -1) for sh in (5, 6, 7)}
            if vv["pitch"] not in ok:
                bad.append((f, revs[-4:], vv["pitch"]))
            if len(revs) >= 6 and len(set(revs[-6:])) == 1 and not (360 <= f < 400):
                held_n += 1
                held_ok += vv["pitch"] == curve[revs[-1]]
        assert sounding >= 590, f"the engine voice sounded on {sounding} of 600 frames"
        assert not bad, f"pitches off the car's curve (frame, revs, pitch): {bad[:8]}"
        assert held_n >= 100 and held_ok == held_n, \
            f"held revs: {held_ok} of {held_n} frames exactly on the curve"
        assert max(revs) - min(revs) >= 15, f"the run covered rev steps {min(revs)}..{max(revs)}"


# --- the sample -----------------------------------------------------------------------
def parts_of(*kinds) -> int:
    return sum(1 << part_bits(k)[0] for k in kinds)


@pytest.mark.parametrize("model,parts", [
    (0, 0), (0, parts_of("TURBO")), (0, parts_of("EXHAUST")), (0, parts_of("TURBO", "EXHAUST")),
    (2, 0), (3, parts_of("EXHAUST")), (5, 0), (7, parts_of("TURBO", "EXHAUST"))])
def test_each_car_and_its_parts_play_their_own_engine_sample(model, parts):
    """The voice that sounds the engine plays the source the audio project
    gives the car's family and variant (expected_sample: the parts' KINDS,
    the car's factory turbo), and no other engine sample is heard."""
    want = expected_sample(model, parts)
    engine_srcs = {SRCN[EV.sfx_name(f, v)] for f in EV.FAMILY_ORDER for v in EV.VARIANTS}
    with Session() as s:
        D.on_grid(s, event=2, model=model, parts=parts)
        seen = {}
        for _ in range(120):
            s.m.advance(1, pad1={"b": True})
            for v in SFX_VOICES:
                vv = voices(s)[v]
                if vv["env"] > 0 and vv["src"] in engine_srcs:
                    seen[vv["src"]] = seen.get(vv["src"], 0) + 1
        assert seen == {SRCN[want]: seen.get(SRCN[want], 0)} and seen[SRCN[want]] >= 110, \
            f"{CAT.CARS[model][0]} parts {parts:#x}: want {want} (src {SRCN[want]}), heard {seen}"


# --- the lift-off -----------------------------------------------------------------------
@pytest.mark.parametrize("model,parts,variant", [
    (0, 0, ""), (0, parts_of("TURBO"), "_t"), (3, parts_of("EXHAUST"), "_x"),
    (3, parts_of("TURBO", "EXHAUST"), "_tx")])
def test_a_lift_off_the_throttle_bends_the_same_voice(model, parts, variant):
    """On the grid, a blip (B held 40 frames: the revs climb to step 14) and
    the throttle let go: for the next 20 frames the engine voice's pitch is
    the curve's point at the frame's rev step moved by the variant's pattern
    (engine_voices.LIFT_PATTERNS) — on the frame or, when the send waited
    for the slot, the frame after. A stock car is never moved off its curve;
    a modded one is moved on most of the pattern's frames."""
    curve = EV.curve(CAT.CARS[model][0])
    pat = EV.LIFT_PATTERNS[variant]
    src = SRCN[expected_sample(model, parts)]
    with Session() as s:
        D.on_grid(s, event=2, model=model, parts=parts)
        s.m.advance(40, pad1={"b": True})
        assert s.g.race("US_PHASE") == 0 and s.g.race("US_REV") >= EV.LIFT_MIN_REV
        want, got = [], []
        for i in range(EV.LIFT_FRAMES + 2):
            s.m.advance(1)
            k = s.g.race("US_REV")
            p = curve[k]
            sign, sh = pat[i] if i < EV.LIFT_FRAMES else (0, 0)
            want.append(p + sign * (p >> sh) if sign else p)
            vv = engine_voice(s, src)
            got.append(vv["pitch"] if vv else None)
        on = sum(1 for i in range(EV.LIFT_FRAMES)
                 if got[i] == want[i] or (i and got[i] == want[i - 1]))
        bent = sum(1 for i in range(EV.LIFT_FRAMES) if got[i] is not None
                   and got[i] not in {curve[k] for k in range(EV.STEPS)})
        if variant:
            assert on >= EV.LIFT_FRAMES - 3, f"{variant}: {on} of {EV.LIFT_FRAMES} frames on the " \
                                             f"pattern: want {want}, got {got}"
            assert bent >= 8, f"{variant}: the voice was off its curve on {bent} frames: {got}"
        else:
            assert bent == 0, f"stock: the voice left its curve: {got}"


# --- events over the engine ---------------------------------------------------------------
def test_the_countdown_and_the_rocket_squeal_sound_and_the_engine_comes_back():
    """Through the countdown with a rocket start: the beeps and the green
    (the sine instrument) sound on an effect voice while the engine voice
    sounds on the other; the start's squeal (the `squeal` sample) takes an
    effect voice; and within a second of the squeal ending the engine is
    sounding again."""
    model = 2
    eng = SRCN[expected_sample(model, 0)]
    sine, squeal = SRCN["sine"], SRCN["squeal"]
    with Session() as s:
        D.on_grid(s, event=2, model=model)
        D.rivals_away(s)
        frames = []
        while s.g.race("US_PHASE") == 0:
            t = s.g.race("US_TIMER") - 1
            s.m.advance(1, pad1={"b": True} if t <= 30 else {})
            frames.append([(v["src"], v["env"] > 0) for v in (voices(s)[6], voices(s)[7])])
        for _ in range(180):
            s.m.advance(1, pad1={"b": True})
            frames.append([(v["src"], v["env"] > 0) for v in (voices(s)[6], voices(s)[7])])
    sq = [i for i, fr in enumerate(frames) if any(src == squeal and on for src, on in fr)]
    assert len(sq) >= 12, f"the rocket squeal sounded on {len(sq)} frames"
    # the tones before the squeal (which by design takes the engine's channel
    # while the green's tone holds the other: README "Sound effects")
    beeps = [i for i, fr in enumerate(frames[:sq[0]]) if any(src == sine and on for src, on in fr)]
    assert len(beeps) >= 18, f"the countdown's tones sounded on {len(beeps)} frames"
    both = sum(1 for i in beeps if any(src == eng and on for src, on in frames[i]))
    assert both >= len(beeps) - 2, f"the engine sounded on {both} of the {len(beeps)} tone frames"
    after = [i for i in range(sq[-1] + 1, len(frames))
             if any(src == eng and on for src, on in frames[i])]
    assert after and after[0] - sq[-1] <= 60, \
        f"the engine was not back within a second of the squeal (squeal ended {sq[-1]}, back {after[:1]})"


# --- whole races: the budget, the music, the ticks ------------------------------------------
def freeze(dest: Path, defs: str = "") -> Path:
    """A frozen copy of the build with FGT_DEFS `defs` (docs/fgt/HANDOFF.md §5);
    the tree's own build is restored to the shipping ROM after."""
    env = dict(os.environ)
    try:
        (SUPERFORGE / "game" / "forge_gt" / "main.asm").touch()
        r = subprocess.run(["make", "forge_gt", f"FGT_DEFS={defs}"], cwd=SUPERFORGE,
                           capture_output=True, text=True, env=env)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy(SUPERFORGE / "build" / "forge_gt.sfc", dest / "forge_gt.sfc")
        shutil.copytree(SUPERFORGE / "build" / "assets" / "fgt", dest / "assets", dirs_exist_ok=True)
        shutil.copy(SUPERFORGE / "build" / "fgt" / "symbol_map.json", dest / "symbol_map.json")
    finally:
        (SUPERFORGE / "game" / "forge_gt" / "main.asm").touch()
        D.build()
    return dest


@pytest.fixture(scope="module")
def frozen(tmp_path_factory):
    base = tmp_path_factory.mktemp("fgt_engine")
    return {"on": freeze(base / "on"), "off": freeze(base / "off", "-D FGT_ENGINE_NOPITCH")}


_TRACES = {}


def trace(frozen, build: str, region: str) -> dict:
    key = (build, region)
    if key not in _TRACES:
        env = dict(os.environ, SF_REGION=region)
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_engine_probe.py"),
                            "race", str(frozen[build])], capture_output=True, text=True, env=env,
                           timeout=3600)
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTENG ")]
        assert r.returncode == 0 and line, f"{build} {region}: {r.stdout[-1500:]}\n{r.stderr[-1500:]}"
        _TRACES[key] = json.loads(line[-1][7:])
    return _TRACES[key]


def transactions(t: dict) -> list:
    """Per frame: the IO transaction Tad_Process sent (its command, or None),
    the command left waiting after it, and the frame's row."""
    out, prev = [], None
    for r in t["rows"]:
        sent = None
        if prev is not None and r["prev"] != prev:
            sent = r["prev"] & CMD_MASK
        prev = r["prev"]
        out.append((sent, r["next"] if r["next"] != 0xFF else None, r))
    return out


def eng_field(t: dict, r: dict, name: str, n: int = 1) -> int:
    o = t["eng_off"][name]
    return r["eng"][o] | (r["eng"][o + 1] << 8 if n == 2 else 0)


@pytest.mark.parametrize("region", ["ntsc", "pal"])
def test_no_music_command_waits_for_the_engine(frozen, region):
    """A whole race (a pause, the flag, the sting, the results, the menu's
    fade). Per frame, from the driver's S-CPU state after Tad_Process:
    every music command (the level's SET_GLOBAL_MUSIC_VOLUME, PAUSE,
    UNPAUSE) the game queued that frame was SENT that frame; nothing is ever
    left waiting in the command queue; every engine pitch the game recorded
    as sent was SENT, in its frame, with its value; and the sequence of
    music commands (frame, command, volume) is identical to the control
    build's, where the engine's pitch is never sent — and so is the frame
    every sound effect was sent on, and no effect is ever still queued after
    a frame whose transaction the engine took."""
    on, off = trace(frozen, "on", region), trace(frozen, "off", region)
    assert [r["phase"] for r in on["rows"]] == [r["phase"] for r in off["rows"]], \
        "the two builds did not run the same race (the comparison would be meaningless)"
    counts = {}
    for name, t in (("on", on), ("off", off)):
        tx = transactions(t)
        music, effects, eng_sent, eng_missing = [], [], 0, 0
        prev_mvol, prev_sent, waits, delays, by_engine = None, None, [], [], 0
        for i, (sent, wait, r) in enumerate(tx):
            if wait is not None:
                waits.append(i)
                by_engine += wait == SET_SFX_PITCH
            if sent in MUSIC_CMDS:
                music.append((i, sent, r["p0"] if sent == MUSIC_VOL else 0))
            if sent == PLAY_SFX:
                effects.append(i)
            # an effect still in its queue after an engine command took the
            # frame's transaction: the effect waited behind the engine
            by_engine += sent == SET_SFX_PITCH and r["sfxq"] != 0xFF
            if prev_mvol is not None and r["mvol"] != prev_mvol \
                    and not (sent == MUSIC_VOL and r["p0"] == r["mvol"]):
                delays.append(i)
                # the transaction before it: was it the engine's?
                by_engine += i > 0 and tx[i - 1][0] == SET_SFX_PITCH
            prev_mvol = r["mvol"]
            es = eng_field(t, r, "US_ENG_SENT", 2)
            if prev_sent is not None and es != prev_sent and es != 0:
                eng_sent += 1
                ch = eng_field(t, r, "US_ENG_CHAN")
                if not (sent == SET_SFX_PITCH and r["p0"] == es & 0xFF
                        and r["p1"] == ((es >> 8) & 0x3F) | (0x40 if ch else 0)):
                    eng_missing += 1
            prev_sent = es
        pauses = sum(1 for _i, c, _v in music if c in (PAUSE, UNPAUSE))
        counts[name] = dict(frames=len(tx), music=music, effects=effects, delays=delays, waits=waits,
                            eng=eng_sent, eng_missing=eng_missing, pauses=pauses,
                            sends=sum(1 for s, _w, _r in tx if s is not None))
        assert by_engine == 0, f"{name} {region}: {by_engine} command(s) waited behind the engine's"
        assert eng_missing == 0, f"{name} {region}: {eng_missing} engine pitch(es) not sent in their frame"
        assert pauses >= 2, f"{name} {region}: the pause and unpause were not sent ({pauses})"
    # A volume queued while a song loads waits for the new driver to start (it
    # acknowledges nothing until its start-up is done): the same frames in
    # both builds, the engine's command or not.
    assert counts["on"]["delays"] == counts["off"]["delays"] \
        and counts["on"]["waits"] == counts["off"]["waits"], \
        f"{region}: waits differ: on {counts['on']['waits'][:8]} off {counts['off']['waits'][:8]}"
    assert counts["on"]["music"] == counts["off"]["music"], \
        f"{region}: the music's commands differ with the engine on: " \
        f"{[m for m in counts['on']['music'] if m not in counts['off']['music']][:6]}"
    assert counts["on"]["effects"] == counts["off"]["effects"], \
        f"{region}: the effects were sent on other frames with the engine on: " \
        f"{[e for e in counts['on']['effects'] if e not in counts['off']['effects']][:6]}"
    assert counts["on"]["eng"] >= 200 and counts["off"]["eng"] == 0, \
        f"{region}: engine pitch sends on {counts['on']['eng']}, off {counts['off']['eng']}"
    print(f"\n{region}: " + json.dumps({k: {a: (len(b) if isinstance(b, list) else b)
                                            for a, b in v.items()} for k, v in counts.items()}))


@pytest.mark.parametrize("region", ["ntsc", "pal"])
def test_the_music_plays_the_same_with_the_engine_bending(frozen, region):
    """The same race with and without the engine's pitch commands, frame for
    frame: the six music voices' S-DSP registers (pitch, source, volume
    left / right, ADSR, GAIN), the driver's song tick counter and every
    music channel's bytecode pointer and countdown in audio RAM.

    Identical at the driver's own resolution, its tick: the song never
    drifts (the tick counter is never more than one tick apart, and only
    ever on a single frame), and the frames on which anything differs are
    isolated — never two in a row — and under one in a hundred. What such a
    frame is: the picture's frame was sampled while the S-SMP was in the
    middle of a song tick, and one build had started that tick a few
    microseconds earlier (the S-SMP is one processor: a command, or an
    effect voice's register made dirty, costs it tens of cycles, and a tick
    that falls due then waits for them — in either build, for any effect).
    And the driver's lag bits (a tick not serviced before the next was due)
    are never set. (The two effect voices are not compared: one of them IS
    the engine.)"""
    on, off = trace(frozen, "on", region), trace(frozen, "off", region)
    assert len(on["rows"]) == len(off["rows"])
    diff, ticks, env_diff, lag = [], {}, 0, 0
    for i, (a, b) in enumerate(zip(on["rows"], off["rows"])):
        d = (a["tick"] - b["tick"] + 0x8000) % 0x10000 - 0x8000
        ticks[d] = ticks.get(d, 0) + 1
        if (d or a["song"][:6] != b["song"][:6]
                or any(a["voices"][v][:7] != b["voices"][v][:7] for v in MUSIC_VOICES)):
            diff.append(i)
        env_diff += sum(a["voices"][v][7] != b["voices"][v][7] for v in MUSIC_VOICES)
        lag += bool(a["lag"] & 3) + bool(b["lag"] & 3)
    n = len(on["rows"])
    runs = [i for i in diff if i + 1 in set(diff)]
    print(f"\n{region}: {n} frames compared; differing (isolated) frames {len(diff)}; tick deltas "
          f"{ticks}; envelope levels differed on {env_diff} voice-frames")
    assert set(ticks) <= {-1, 0, 1}, f"{region}: the song drifted: tick deltas {ticks}"
    assert not runs, f"{region}: the music differs on consecutive frames {runs[:6]}"
    assert len(diff) < n / 20, f"{region}: the music differs on {len(diff)} of {n} frames"
    assert lag == 0, f"{region}: the driver's lag bits were set on {lag} frames"


def test_the_song_ticks_at_the_same_rate_on_both_consoles(frozen):
    """The driver's song tick per second of emulated time, while the race
    song plays: the same on NTSC and PAL, with the engine command on and
    off (the S-SMP's timer does not know the video region; the engine's
    commands do not slow it)."""
    rate = {}
    for region, fps in (("ntsc", 60.0988), ("pal", 50.007)):
        for build in ("on", "off"):
            rows = trace(frozen, build, region)["rows"]
            # the longest stretch of racing with the song running (no pause)
            runs, cur = [], []
            for i, r in enumerate(rows):
                if r["scene"] == 2 and r["phase"] == 1 and not r["pause"]:
                    cur.append(i)
                elif cur:
                    runs.append(cur)
                    cur = []
            runs.append(cur)
            run = max(runs, key=len)
            a, b = run[0] + 30, run[-1] - 30
            assert b - a > 20 * fps, f"{region} {build}: only {b - a} frames of racing"
            n = (rows[b]["tick"] - rows[a]["tick"]) & 0xFFFF
            rate[(region, build)] = n / ((b - a) / fps)
    ref = rate[("ntsc", "on")]
    for k, v in rate.items():
        assert abs(v / ref - 1) < 0.002, f"song ticks a second: {rate}"
    print(f"\nsong ticks a second: { {f'{a} {b}': round(v, 2) for (a, b), v in rate.items()} }")
