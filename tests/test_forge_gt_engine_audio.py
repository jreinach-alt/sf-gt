"""forge_gt (SUPERFORGE GT) — the engine voice, and the rivals heard near it.

runtime: about forty minutes (eight whole races through a pause and the flag —
two races, the shipping ROM and a control build of it, on each console —
forked one a process, and two dozen short sessions on the grid).

The engine is one sound effect per car (tools/fgt/engine_voices.py), its
pitch set from the rev step by the forked driver's SET_SFX_PITCH
(vendor/tad/patches/0002), sent by main.asm fgt_engine_send only when the
driver's one IO transaction of the frame is free. The rivals near the player
are one more effect on the other channel (fgt_snd.asm fgsn_rival, main.asm
fgt_rival_send): their family's loop, or the two-engine pack, quieter, faded
by distance with SET_SFX_VOLUME (patch 0003) and giving way to every event.
Every assertion here reads the SOUND CHIP (the S-DSP's voice registers), the
S-SMP's RAM (the driver's song position, which effect each effect channel
plays and for how long yet), the emulator's count of the driver's writes, or
the S-CPU side of the driver's queue — not the game's own idea of what it
asked for — against expectations worked out here, in Python, from the engine
data, the catalogue and the audio project:

  pitch    the effect voice's VxPITCH, every frame of a start and a run up
           the gears, is a point of the car's own curve (idle * (redline /
           idle) ** (k / 23), from engine_voices.py, not the ROM's table) at
           a rev step the race was on in the last few frames, and exactly
           that point once the revs have held;
  sample   the voice plays the source (SRCN) the audio project gives the
           car's family and variant: the part KINDS fitted pick turbo /
           exhaust, a factory-turbo car plays its turbo voice stock;
  lift     letting the throttle go at revs bends the SAME voice through the
           pattern of the variant it PLAYS (a factory turbo flutters stock),
           and a stock car's not at all;
  attack   the engine's (re)start is a GAIN ramp, then the fixed level;
  events   the countdown and the start's cue sound on the effect voices
           while the engine keeps sounding, and the engine comes back after
           the rocket squeal has taken its channel; with both channels held
           by events the engine waits for one to END — it never restarts in
           place of an event;
  rivals   one rival near: its own family's loop at its own curve's pitch
           for the speed it is doing, louder the nearer, quieter than the
           player's engine, dropping as it passes, at its own pitch from
           the first frame it is heard; two near: the pack; an event takes
           the rivals' channel, never the engine's (the rivals on channel 8
           or on 9), plays to its end, and the rivals fade back in;
  budget   across whole races (a pause, the flag, the sting, the results
           and the menu's fade): every music command — the level, pause,
           unpause — is SENT in the frame it is queued, the sequence of them
           is identical frame for frame to the control build's (after a song
           load, from each build's own loader ready: the handshake may put it
           a frame apart, and the build ready first may send one more step of
           the fade-in before the two meet), no command
           is ever left waiting in the queue, every engine and rival command
           is sent in the frame it is queued, and the engine's pitch keeps up;
  music    every music channel plays the same NOTES in the same order with
           the engine and the rivals on as with neither, each within one
           frame, every song load asked for on the same frame (only the
           loader's ready handshake may be a frame apart, and each song is
           compared from its own build's ready: load_segments): the driver's own
           note count per channel (its write-back of
           the channel's bytecode pointer), the bytecode position each note
           leaves, and the instrument and pitch the voice sounds it at; the
           song never drifts and the driver's lag bits are never set;
  cut      no effect is ever ended early by the engine or the rivals: an
           effect channel goes from an event to the engine or a rival only
           when the event has run out;
  ticks    the song tick advances at the same rate per second on NTSC and
           PAL, with the engine and rival commands on and off.
"""
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

SUPERFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SUPERFORGE / "tests"))
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))

import engine_voices as EV  # noqa: E402
import fgt_drive as D  # noqa: E402
import gen_game_data as CAT  # noqa: E402
import play  # noqa: E402
from fgt_drive import Session, W  # noqa: E402
from machine import MemoryType  # noqa: E402

DSP = MemoryType.SpcDspRegisters
ARAM = MemoryType.SpcRam
SFX_VOICES = (6, 7)
MUSIC_VOICES = range(6)          # A..F: G and H are the effects' (README "Channels G and H")
PROJECT = json.loads((SUPERFORGE / "assets" / "fgt_audio" / "fgt.terrificaudio").read_text())
# (libswap) the S-DSP source numbers are the loaded bank's: every test here that
# reads them races event 2 (SAKURA RING), whose song's bank they come from
sys.path.insert(0, str(SUPERFORGE / "tools" / "fgt"))
import audio_banks as AB  # noqa: E402
import gen_game_data as _CAT  # noqa: E402
_GRID_SONG = _CAT.race_song(_CAT.EVENTS[2][1])     # (the music fold: gen_game_data.RACE_SONGS)
SRCN = AB.bank_srcn(next(b["name"] for b in AB.layout()["banks"]
                         if _GRID_SONG in AB.bank_song_names(b)))
# ...as the EFFECTS name them: where a song's instrument shares an effect's
# name, the effect's own copy is `<name>_sfx` in the bank (the countdown's sine)
SRCN.update({n[:-len(AB.SFX_SUFFIX)]: v for n, v in list(SRCN.items()) if n.endswith(AB.SFX_SUFFIX)})
SFX_ID = {n: i for i, n in enumerate(PROJECT["high_priority_sound_effects"] + PROJECT["sound_effects"]
                                     + PROJECT["low_priority_sound_effects"])}
RIVAL_IDS = {SFX_ID[n] for n in EV.rival_names()}
ENGINE_IDS = {i for n, i in SFX_ID.items() if n.startswith("engine_")}
# the samples a rival's effect plays: each family's stock loop and the pack
RIVAL_SRCS = {SRCN[EV.sfx_name(f, "")] for f in list(EV.FAMILY_ORDER) + [EV.PACK]}
CMD_MASK = 0x1E                  # TadIO_ToDriver::COMMAND_MASK
PAUSE, UNPAUSE, PLAY_SFX, MUSIC_VOL, SET_SFX_PITCH, SET_SFX_VOLUME = 0, 4, 6, 16, 24, 26
MUSIC_CMDS = (PAUSE, UNPAUSE, MUSIC_VOL)
# the driver's sound-effect state in audio RAM (zero page: tests/fgt_engine_probe.py)
DRV_SFX_REMAIN, DRV_SFX_IDS = 0x0010, 0x0014
# the rivals' voice: its constants read from fgt_snd.asm (the LAW they feed —
# (FAR - d) * 3 / 4 of channel volume, at most VMAX; the doppler a 1/32 turn —
# is the test's own copy of the design)
_SND = (SUPERFORGE / "engine" / "features" / "fgt_snd" / "fgt_snd.asm").read_text()
RIV_FAR, RIV_VMAX, RIV_DOPSH = (int(re.search(rf"^{k}\s*=\s*(\d+)", _SND, re.M).group(1))
                                for k in ("FGSN_RIV_FAR", "FGSN_RIV_VMAX", "FGSN_RIV_DOPSH"))
RIV_FULL = RIV_FAR - (RIV_VMAX * 4 + 2) // 3      # texels: full volume this near and nearer
TICKS_A_FRAME = {"ntsc": 125 / 60.0988, "pal": 125 / 50.007}   # the driver's 8 ms sfx tick
# an effect's ticks left (sfx_remainingTicks) count 32 past its end:
# tad-compiler adds SFX_HEADER_DURATION_OFFSET to every effect's duration so
# the count cannot underflow. "Run out" is 32 left, give or take a frame.
SFX_TAIL = 32


@pytest.fixture(scope="module", autouse=True)
def built():
    D.build()


# --- what the data says each car should sound like ------------------------------
def part_bits(kind: str) -> list[int]:
    return [i for i, p in enumerate(CAT.PARTS) if p[1] == kind]


def parts_of(*kinds) -> int:
    return sum(1 << part_bits(k)[0] for k in kinds)


def variant_of(model: int, parts: int) -> str:
    v = EV.CAR_VOICES[CAT.CARS[model][0]]
    turbo = v["factory_turbo"] or any(parts >> b & 1 for b in part_bits("TURBO"))
    exhaust = any(parts >> b & 1 for b in part_bits("EXHAUST"))
    return {(False, False): "", (True, False): "_t", (False, True): "_x", (True, True): "_tx"}[(turbo, exhaust)]


def expected_sample(model: int, parts: int) -> str:
    return EV.sfx_name(EV.CAR_VOICES[CAT.CARS[model][0]]["family"], variant_of(model, parts))


def family_sample(model: int) -> str:
    return EV.sfx_name(EV.CAR_VOICES[CAT.CARS[model][0]]["family"], "")


def rev_map() -> list[int]:
    """The automatic box's map, speed in 64ths of top speed -> rev step, as
    fgt_race.asm's design states it (FGTR_G2..G5 read from the source; the
    formula is the design's, written out again here)."""
    src = (SUPERFORGE / "engine" / "features" / "fgt_race" / "fgt_race.asm").read_text()
    g = {k: int(re.search(rf"^{k} = (\d+)", src, re.M).group(1)) for k in ("FGTR_G2", "FGTR_G3", "FGTR_G4", "FGTR_G5")}
    g2, g3, g4, g5 = g["FGTR_G2"], g["FGTR_G3"], g["FGTR_G4"], g["FGTR_G5"]
    out = []
    for q in range(64):
        if q < g2:
            out.append(2 + q * 20 // g2)
        elif q < g3:
            out.append(11 + (q - g2) * 11 // (g3 - g2))
        elif q < g4:
            out.append(11 + (q - g3) * 11 // (g4 - g3))
        elif q < g5:
            out.append(11 + (q - g4) * 11 // (g5 - g4))
        else:
            out.append(11 + (q - g5) * 12 // (64 - g5))
    return out


REV_MAP = rev_map()


def rival_pitch(model: int, spd: int, vmax: int, gas: bool) -> int:
    """The pitch a rival of `model` doing `spd` (8.8) with top speed `vmax`
    should sound at: its own curve at the rev step the automatic box gives."""
    spd = 0 if spd >= 0x8000 else spd
    q = 63 if spd >= vmax else spd * 64 // vmax
    k = REV_MAP[q] if gas else max(REV_MAP[q] - 4, 0)
    return EV.curve(CAT.CARS[model][0])[k]


def voices(s: Session) -> list[dict]:
    r = s.m.read_bytes(DSP, 0, 128)
    return [dict(pitch=r[v * 16 + 2] | (r[v * 16 + 3] << 8), src=r[v * 16 + 4], env=r[v * 16 + 8],
                 vol=abs(struct.unpack("b", r[v * 16:v * 16 + 1])[0])
                 + abs(struct.unpack("b", r[v * 16 + 1:v * 16 + 2])[0]),
                 gain=r[v * 16 + 7])
            for v in range(8)]


def engine_voice(s: Session, src: int):
    for v in SFX_VOICES:
        vv = voices(s)[v]
        if vv["src"] == src and vv["env"] > 0:
            return vv
    return None


def sfx_state(s: Session) -> list[tuple]:
    """The driver's two effect channels: (effect id, ticks left) each."""
    z = s.m.read_bytes(ARAM, DRV_SFX_REMAIN, 6)
    return [(z[4], (z[0] | z[1] << 8) & 0x7FFF), (z[5], (z[2] | z[3] << 8) & 0x7FFF)]


def queue_effect(s: Session, name: str):
    """An event, as fgsn_tick queues one: into TAD's one-slot effect queue
    (lowest id wins) at the centre pan, for the next frame's Tad_Process."""
    s.m.write_bytes(W, s.at("ES_TAD_ZP"), bytes((SFX_ID[name], 64)))


def hold_the_lights(s: Session):
    """Keep the countdown before its first beep (a test aid: nothing else is
    queued on the grid but the engine)."""
    s.m.write_bytes(W, s.at("US_TIMER", "race"), struct.pack("<H", 400))


FIELD = {name: i * 12 for i, name in enumerate(play.FIELDS)}


def car_field(s: Session, n: int, name: str) -> int:
    return s.m.read_u16(W, s.at("US_CARS", "race") + FIELD[name] + n * 2)


def park(s: Session, n: int, x: int, y: int, spd: int = 0, model=None):
    """A test aid: rival n standing at world (x, y) (its line's point moved
    there, nothing off the line, no maneuver — tests/fgt_drive.py
    rivals_away's recipe) and doing `spd` (8.8) on the spot: its fraction of
    the station is put back to 0 every frame, so it never reaches the next
    station. `model` repaints nothing: it is the CAR_MODEL the sound reads."""
    cars = s.at("US_CARS", "race")
    vals = [("X", x & 0xFFFF), ("OX", x & 0xFFFF), ("Y", y & 0xFFFF), ("OY", y & 0xFFFF),
            ("QX", (x * 16) & 0xFFFF), ("QY", (y * 16) & 0xFFFF), ("QDX", 0), ("QDY", 0),
            ("LAT", 0), ("MK", 0), ("HIT", 0), ("PASS", 0), ("FOL", 0), ("SF", 0),
            ("SPD", spd), ("SPF", 0), ("AISPD", 0), ("TGT", 0), ("TGTE", 0)]
    if model is not None:
        vals.append(("MODEL", model))
    for name, v in vals:
        s.m.write_bytes(W, cars + FIELD[name] + n * 2, struct.pack("<H", v))


def to_racing_still(s: Session, model=0):
    """On the grid of the oval with the rivals away; the green; the player's
    car left standing (no pad): the rivals' voice runs from the green."""
    D.on_grid(s, event=2, model=model)
    D.rivals_away(s)
    D.to_green(s)
    s.m.advance(30)


def drone(s: Session, engine_src: int):
    """The voice playing the RIVALS' effect, if it sounds: the effect
    channel the driver reports playing a rival effect (ids FGT_RIV_FIRST ..
    FGT_RIV_PACK), read as its S-DSP voice (channel 8 -> G, 9 -> H). (Not
    "any voice on G / H but the engine's": with the rivals' effect released
    the race song takes G / H back, and its notes are not a rival — the
    fade test read the music as one until 2026-12.) `engine_src` is kept
    for the callers."""
    ids = [c for c, _r in sfx_state(s)]
    vs = voices(s)
    for k, v in enumerate(SFX_VOICES):
        # (and the voice already on a rival's sample: the driver's channel
        # state leads the S-DSP by its key-on — on the frame it takes the
        # rival effect, G can still be sounding the song's last note)
        if ids[k] in RIVAL_IDS and vs[v]["env"] > 0 and vs[v]["src"] in RIVAL_SRCS:
            return vs[v]
    return None


def s8(b: int) -> int:
    return b - 256 if b > 127 else b


def sfx_power(s: Session) -> dict:
    """This frame's output of each effect voice by what the driver says it
    plays ("rival" / "engine"): OUTX (the voice after its envelope, before
    its volume) times VOL_L and VOL_R, squared and summed — the power the
    voice puts into the mix at this sample."""
    ids = [c for c, _r in sfx_state(s)]
    r = s.m.read_bytes(DSP, 0, 128)
    out = {}
    for k, v in enumerate(SFX_VOICES):
        role = "rival" if ids[k] in RIVAL_IDS else "engine" if ids[k] in ENGINE_IDS else None
        if role:
            o = s8(r[v * 16 + 9])
            out[role] = (o * s8(r[v * 16])) ** 2 + (o * s8(r[v * 16 + 1])) ** 2
    return out


def cents(a: int, b: int) -> float:
    return 1200.0 * math.log2(a / b) if a and b else 0.0


# --- power-on ----------------------------------------------------------------------
def test_the_engine_sends_state_is_written_before_it_is_read():
    """The kit's power-on rule for the engine voice's state: fgt_engine_send
    runs every frame from the first, and counts US_ENG_WAIT down before it
    looks at the mode — so the boot must write it, not only fgsn_arm (the
    int3 integration found it read from the first frame, before any race).
    The detector drops a byte once anything writes it, and a non-zero power-
    on value is written back by the count-down, so the byte is set to 0 at
    power-on (the debugger's write is not the CPU's): then a read that nothing
    wrote first stays flagged. Asked at HOME, before any race arms."""
    with Session(uninit=True) as s:
        names = ("US_ENG_WAIT", "US_ENG_MODE", "US_ENG_HOLD", "US_RIV_MODE", "US_RIV_WAIT")
        at = {n: s.at(n) for n in names}
        for a in at.values():
            s.m.write_bytes(W, a, b"\x00")
        s.g.boot_to_home()
        bad = set(s.m.get_uninitialized_reads().get(W, []))
        hit = {n: hex(a) for n, a in at.items() if a in bad}
        assert not hit, f"read before the game wrote them: {hit}"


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
@pytest.mark.parametrize("model,parts", [
    (0, 0), (0, parts_of("TURBO")), (0, parts_of("EXHAUST")), (0, parts_of("TURBO", "EXHAUST")),
    (2, 0), (3, parts_of("EXHAUST")), (5, 0), (7, parts_of("TURBO", "EXHAUST"))])
def test_each_car_and_its_parts_play_their_own_engine_sample(model, parts):
    """The voice that sounds the engine plays the source the audio project
    gives the car's family and variant (expected_sample: the parts' KINDS,
    the car's factory turbo), and no other engine sample is heard. The parts
    are poked into the save block, so some cases are CONSTRUCTED ones no
    career can buy since tuning phase 1 (BISON V8 is class B and AEGIR LM
    class S: neither list has an exhaust, and class S has no turbo); the
    voice reads the mask whatever the list says, and those variants stay."""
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
@pytest.mark.parametrize("model,parts", [
    (0, 0), (0, parts_of("TURBO")), (3, parts_of("EXHAUST")), (3, parts_of("TURBO", "EXHAUST")),
    (2, 0), (4, 0), (4, parts_of("EXHAUST"))])
def test_a_lift_off_the_throttle_bends_the_same_voice(model, parts):
    """On the grid, a blip (B held 40 frames: the revs climb to step 14) and
    the throttle let go: for the next 20 frames the engine voice's pitch is
    the curve's point at the frame's rev step moved by the pattern of the
    VARIANT THE CAR PLAYS (engine_voices.LIFT_PATTERNS) — a factory-turbo car
    (HALCYON C, GLACIER X4) plays its turbo voice stock and so flutters stock,
    and dips then flutters with an exhaust part (audit-1 A1-4) — on the frame
    or, when the send waited for the slot, the frame after. A stock car is
    never moved off its curve; a modded one is moved on most of the frames.
    (BISON V8 and GLACIER X4 with an exhaust are CONSTRUCTED cases: their
    class-B list has none since tuning phase 1; the bits are poked.)"""
    variant = variant_of(model, parts)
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


def test_the_engine_restarts_on_a_gain_ramp_then_the_fixed_level():
    """The pause keys every voice off; the unpause restarts the engine. Its
    voice's GAIN register must show the linear rise first (engine_voices
    ATTACK_GAIN, not an instant full-level key-on: audit-1 A1-12) and then,
    a few ticks in, the fixed F127 the steady sound has always had — with
    the game's pitch kept across the change of note (the driver's hold)."""
    rate = int(EV.ATTACK_GAIN[1:])
    ramp, fixed = 0xC0 | rate, 0x7F            # GAIN: 110rrrrr linear increase; 0vvvvvvv fixed
    model = 3
    src = SRCN[expected_sample(model, 0)]
    curve = EV.curve(CAT.CARS[model][0])
    with Session() as s:
        to_racing_still(s, model=model)
        s.m.advance(60)                          # (START pauses after the race's first second)
        s.m.advance(2, pad1={"start": True})
        s.m.advance(30)
        assert s.g.race("US_PAUSE") == 1
        s.m.advance(2, pad1={"start": True})
        gains, pitches = [], []
        for _ in range(30):
            s.m.advance(1)
            for v in SFX_VOICES:
                vv = voices(s)[v]
                if vv["src"] == src:
                    gains.append(vv["gain"])
                    if vv["gain"] == fixed:
                        pitches.append((vv["pitch"], s.g.race("US_REV")))
    assert ramp in gains, f"no GAIN ramp at the restart: GAIN {gains}"
    first_fixed = gains.index(fixed) if fixed in gains else None
    assert first_fixed is not None and gains.index(ramp) < first_fixed \
        and all(g == fixed for g in gains[first_fixed:]), f"GAIN through the restart: {gains}"
    assert pitches and all(p == curve[k] for p, k in pitches[2:]), \
        f"the pitch after the change of note is not the game's: {pitches}"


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


def test_the_engine_restarts_only_into_a_free_channel():
    """Two events and an engine to restart (audit-1 A1-5). On the grid with
    the lights held: the engine plays on one effect channel; a lap chime
    (uninterruptible) takes the other; a wall hit (interruptible) then finds
    both busy and takes the engine's — the driver gives it the only
    interruptible channel. Now both channels play events and the engine
    wants to restart. Read from the driver's own channel state every frame:
    neither event may leave its channel before it has run out (its ticks
    left at most a frame's worth when it goes), and the engine must not come
    back until one of them has ended — and must come back soon after."""
    model = 0
    eng = SFX_ID[expected_sample(model, 0)]
    chime, hit = SFX_ID["lap_chime"], SFX_ID["wall_hit"]
    with Session() as s:
        D.on_grid(s, event=2, model=model)
        D.rivals_away(s)
        hold_the_lights(s)
        for _ in range(20):
            s.m.advance(1)
            hold_the_lights(s)
        assert eng in [c for c, _r in sfx_state(s)], f"the engine is not playing: {sfx_state(s)}"
        queue_effect(s, "lap_chime")
        s.m.advance(1)
        hold_the_lights(s)
        queue_effect(s, "wall_hit")
        rows = []
        for _ in range(90):
            s.m.advance(1)
            hold_the_lights(s)
            rows.append(sfx_state(s))
    ids = [[c for c, _r in r] for r in rows]
    assert any(chime in i and hit in i for i in ids[:3]), \
        f"the set-up did not land (both channels events): {rows[:4]}"
    per_frame = SFX_TAIL + 125 / 60.0988 + 1
    cut = []
    for f in range(1, len(rows)):
        for ch in (0, 1):
            was, left = rows[f - 1][ch]
            now = rows[f][ch][0]
            if was in (chime, hit) and now != was and left > per_frame:
                cut.append((f, ch, was, left, now))
    assert not cut, f"an event left its channel with ticks to run (frame, channel, id, left, now): {cut}"
    ends = [f for f in range(1, len(ids)) if (chime in ids[f - 1] and chime not in ids[f])
            or (hit in ids[f - 1] and hit not in ids[f])]
    back = [f for f in range(len(ids)) if eng in ids[f]]
    assert ends and back and back[0] >= ends[0], \
        f"the engine came back (frame {back[:1]}) before an event ended (frame {ends[:1]})"
    assert back[0] - ends[0] <= 12, f"the engine was back {back[0] - ends[0]} frames after a channel freed"


# --- the rivals ------------------------------------------------------------------------------
@pytest.mark.parametrize("rival_model", [0, 2, 3, 5, 7])
def test_a_rival_near_is_heard_in_its_own_family_at_its_own_speed(rival_model):
    """Racing, the player's car standing, the field away; one rival parked
    40 texels to the side, its speed swept from standing to its top speed
    (on the spot). The effect voice that is not the engine's must play that
    rival's FAMILY loop (engine_voices: its car's family, stock), at the
    pitch of THAT rival's own curve at the rev step its speed gives through
    the automatic box (rival_pitch: worked out here from the catalogue, the
    engine data and fgt_race.asm's gear map), on the frame or one of the
    four before (fgsn_rival works the pitch out on alternate frames; the
    send; the driver's tick); and quieter than the player's engine."""
    player = 3 if rival_model != 3 else 0
    want_src = SRCN[family_sample(rival_model)]
    eng_src = SRCN[expected_sample(player, 0)]
    with Session() as s:
        to_racing_still(s, model=player)
        x, y = car_field(s, 0, "X"), car_field(s, 0, "Y")
        vmax = car_field(s, 1, "VMAX")
        exp, bad, srcs, ks, louder = [], [], {}, set(), 0
        for f in range(330):
            spd = min(vmax, vmax * f // 240)
            park(s, 1, x + 40, y, spd=spd, model=rival_model)
            s.m.advance(1)
            got_spd, ctl = car_field(s, 1, "SPD"), car_field(s, 1, "CTL")
            exp.append(rival_pitch(rival_model, got_spd, vmax, bool(ctl & 1)))
            ks.add(exp[-1])
            dv, ev = drone(s, eng_src), engine_voice(s, eng_src)
            if dv is None or f < 30:
                continue
            srcs[dv["src"]] = srcs.get(dv["src"], 0) + 1
            if dv["pitch"] not in exp[-5:]:
                bad.append((f, got_spd, exp[-5:], dv["pitch"]))
            if ev is not None and dv["vol"] >= ev["vol"]:
                louder += 1
    heard = srcs.get(want_src, 0)
    assert heard >= 290 and set(srcs) == {want_src}, \
        f"{CAT.CARS[rival_model][0]}: want {family_sample(rival_model)} (src {want_src}), heard {srcs}"
    assert not bad, f"the rival's pitch is not its own curve at its speed (frame, spd, want, got): {bad[:6]}"
    assert len(ks) >= 8, f"the sweep covered only {len(ks)} pitches"
    assert louder == 0, f"the rival was as loud as the player's engine on {louder} frames"


def test_a_rival_fades_with_distance_and_drops_as_it_passes():
    """One rival at a steady speed is walked past the player's standing car
    along its heading, from FAR + 60 texels behind to as far ahead, a texel a frame.
    The voice must be silent (or not playing) further out than FGSN_RIV_FAR,
    rise as the rival comes (the channel volume (FAR - d) / 2 up to its
    loudest, never higher where it is further), fall as it goes and be given
    back; and while it closes its pitch is its curve's point raised by 1/32,
    while it goes away lowered by 1/32 — a drop of 108 cents as it passes."""
    player, rival_model = 0, 3
    eng_src, want_src = SRCN[expected_sample(player, 0)], SRCN[family_sample(rival_model)]
    with Session() as s:
        to_racing_still(s, model=player)
        x0, y0 = car_field(s, 0, "X"), car_field(s, 0, "Y")
        h = car_field(s, 0, "H") / 65536.0 * 2 * math.pi
        ux, uy = math.sin(h), -math.cos(h)
        vmax = car_field(s, 1, "VMAX")
        spd = vmax // 2
        rows = []
        for t in range(-(RIV_FAR + 60), RIV_FAR + 61):
            # along the player's heading, 25 texels to its right (never close
            # enough to touch: two cars collide inside 18)
            rx, ry = round(x0 + ux * t - uy * 25), round(y0 + uy * t + ux * 25)
            park(s, 1, rx, ry, spd=spd, model=rival_model)
            s.m.advance(1)
            d = max(abs(rx - car_field(s, 0, "X")), abs(ry - car_field(s, 0, "Y")))
            base = rival_pitch(rival_model, car_field(s, 1, "SPD"), vmax, bool(car_field(s, 1, "CTL") & 1))
            dv = drone(s, eng_src)
            rows.append((t, d, base, dv))
    far = [r for r in rows if r[1] >= RIV_FAR + 12]
    assert far and all(dv is None or dv["vol"] == 0 for _t, _d, _b, dv in far), \
        "the rival was heard further out than FGSN_RIV_FAR"
    near = [r for r in rows if r[1] <= RIV_FULL and r[3] is not None]
    assert near and all(dv["src"] == want_src for _t, _d, _b, dv in near), "the rival's family is not heard"
    loud = max(dv["vol"] for _t, _d, _b, dv in near)
    # louder the nearer: with the send's steps and one or two frames' lag, the
    # volume is never above what a nearer point of the walk had
    up = [(t, d, dv["vol"]) for t, d, _b, dv in rows if dv is not None and t < 0]
    down = [(t, d, dv["vol"]) for t, d, _b, dv in rows if dv is not None and t > 0]
    assert up and down, "the voice was not heard both coming and going"
    worse = [(t, v) for (t, _d, v), (_t2, _d2, v2) in zip(up[3:], up) if v + 2 < v2]
    assert not worse, f"the voice got quieter as the rival came: {worse[:5]}"
    worse = [(t, v) for (t, _d, v), (_t2, _d2, v2) in zip(down[3:], down) if v > v2 + 2]
    assert not worse, f"the voice got louder as the rival went: {worse[:5]}"
    assert loud > 0 and up[0][2] < loud and down[-1][2] < loud
    # ...and by the distance's law: near the edge of hearing (FAR - 30 ..
    # FAR - 10 texels, a channel volume of 7..22 of VMAX) well under its loudest
    edge = [dv["vol"] for _t, d, _b, dv in rows if dv is not None and RIV_FAR - 30 <= d < RIV_FAR - 10]
    assert edge and max(edge) * 2 < loud, f"near the edge of hearing the voice was at {edge[:8]} (loudest {loud})"
    # the doppler: closing = base + base / 32, going away = base - base / 32
    # (the turn comes once the distance has moved FGSN_RIV_DOP texels past
    # its nearest, a few frames after the pass)
    closing = [(t, b, dv["pitch"]) for t, d, b, dv in rows if dv and -RIV_FAR + 40 < t < -30]
    going = [(t, b, dv["pitch"]) for t, d, b, dv in rows if dv and 30 < t < RIV_FAR - 40]
    assert closing and going
    c_ok = sum(1 for _t, b, p in closing if p == b + (b >> RIV_DOPSH))
    g_ok = sum(1 for _t, b, p in going if p == b - (b >> RIV_DOPSH))
    assert c_ok >= len(closing) - 3 and g_ok >= len(going) - 3, \
        f"doppler: closing {c_ok}/{len(closing)} at +1/32, going {g_ok}/{len(going)} at -1/32 " \
        f"{closing[:3]} {going[:3]}"
    drop = cents(sorted(p for _t, _b, p in closing)[len(closing) // 2],
                 sorted(p for _t, _b, p in going)[len(going) // 2])
    assert 100 < drop < 116, f"the drop as it passed: {drop:.1f} cents"


# the rival alongside, against the player's engine, in dB of the power each
# voice puts into the mix: within RIV_AUDIBLE of it, never above it
RIV_AUDIBLE = 6.0


@pytest.mark.parametrize("player", [7, 3])
def test_a_rival_alongside_is_heard_within_6_db_of_the_players_engine(player):
    """The owner's playtest (2026-12): a rival alongside could not be heard —
    it was 8-12 dB under the player's engine and silent past 160 texels
    (newtracks/rival_audio/STATUS.md). Racing, the player's car standing, the
    field away; each rival family in turn (and the pack: a second rival 60
    texels to the other side) parked 40 texels to the side, its speed swept
    across half its range. Once it has faded in (2 s), every frame for 4 s:
    the power each effect voice puts into the mix — OUTX, the S-DSP's own
    output of the voice after its envelope, times VOL_L and VOL_R, squared —
    for the voice the DRIVER reports playing the rival's effect and the one
    playing the player's engine. Their ratio over the 4 s (OUTX read once a
    frame at a phase the pitches keep moving) must be within RIV_AUDIBLE dB
    of the engine and under it. AEGIR LM's engine is the quietest of the
    five (110), BISON V8's the loudest (118)."""
    eng_id = SFX_ID[expected_sample(player, 0)]
    out = {}
    with Session() as s:
        to_racing_still(s, model=player)
        x, y = car_field(s, 0, "X"), car_field(s, 0, "Y")
        vmax = car_field(s, 1, "VMAX")
        for rv in (0, 2, 3, 5, 7, "pack"):
            m = 3 if rv == "pack" else rv
            pw = {"rival": 0, "engine": 0}
            n = 0
            for f in range(360):
                spd = vmax // 4 + (vmax // 2) * (f % 240) // 240
                park(s, 1, x + 40, y, spd=spd, model=m)
                park(s, 2, x - 60 if rv == "pack" else x - 1500, y, spd=spd if rv == "pack" else 0, model=0)
                s.m.advance(1)
                p = sfx_power(s)
                if f >= 120 and "rival" in p and "engine" in p:
                    assert eng_id in [c for c, _r in sfx_state(s)]
                    pw["rival"] += p["rival"]
                    pw["engine"] += p["engine"]
                    n += 1
            name = rv if rv == "pack" else CAT.CARS[m][0]
            assert n >= 200 and pw["rival"] and pw["engine"], f"{name}: heard on {n} of 240 frames"
            out[name] = 10 * math.log10(pw["rival"] / pw["engine"])
            park(s, 1, x - 1500, y, model=m)          # away: faded out and given back
            park(s, 2, x - 1600, y, model=0)
            s.m.advance(90)
    report = ", ".join(f"{k} {v:+.1f}" for k, v in out.items())
    assert all(-RIV_AUDIBLE < v < 0 for v in out.values()), \
        f"{CAT.CARS[player][0]}'s engine: the rival alongside, dB against it: {report}"


def test_two_rivals_near_are_heard_as_the_pack():
    """Two rivals parked near (30 and 70 texels): the effect voice that is
    not the engine's plays the two-engine loop (engine_pack), pitched from
    the NEARER one's curve and speed. Then the second is taken away: once
    the single count has held, the voice fades out, and the nearer one's own
    family comes in, from silence."""
    player, near_m, far_m = 0, 7, 3
    eng_src = SRCN[expected_sample(player, 0)]
    pack, single = SRCN[EV.sfx_name(EV.PACK, "")], SRCN[family_sample(near_m)]
    with Session() as s:
        to_racing_still(s, model=player)
        x, y = car_field(s, 0, "X"), car_field(s, 0, "Y")
        vmax = car_field(s, 1, "VMAX")
        rows = []
        for f in range(320):
            park(s, 1, x + 30, y, spd=vmax // 3, model=near_m)
            park(s, 2, x - 70 if f < 160 else x - 1500, y, spd=vmax, model=far_m)
            s.m.advance(1)
            base = rival_pitch(near_m, car_field(s, 1, "SPD"), vmax, bool(car_field(s, 1, "CTL") & 1))
            rows.append((f, base, drone(s, eng_src)))
    packed = [(f, b, dv) for f, b, dv in rows[40:160] if dv is not None]
    assert packed and all(dv["src"] == pack for _f, _b, dv in packed), \
        f"two near: not the pack ({ {dv['src'] for _f, _b, dv in packed} })"
    assert all(dv["pitch"] == b for _f, b, dv in packed[5:]), "the pack is not at the nearer one's pitch"
    after = [(f, dv) for f, _b, dv in rows[160:]]
    first = next((f for f, dv in after if dv is not None and dv["src"] == single), None)
    assert first is not None, "one near again: its own family never came back"
    gap = [dv for f, dv in after if f < first]
    assert any(dv is None or dv["vol"] == 0 for dv in gap[-6:]) or not gap, \
        "the pack was not faded out before the single voice came in"
    vols = [dv["vol"] for f, dv in after if f >= first and dv is not None][:20]
    assert vols[0] < max(vols), f"the single voice came in at full level: {vols}"


@pytest.mark.parametrize("event", ["car_contact", "wall_hit", "tyre_squeal", "lap_chime", "rocket_squeal"])
def test_an_event_takes_the_rivals_channel_and_the_rivals_fade_back_in(event):
    """A rival parked near: the engine on one effect channel, the rivals'
    voice at its loudest on the other. An event (normal, low or high
    priority, interruptible or not) queued then must land on the RIVALS'
    channel — the engine's channel keeps the engine through it all (the
    driver's channel state, every frame) — play until it has run out, and
    then the rivals' voice comes back on that channel, from silence (its
    first frames quieter than before: a fade, not a click)."""
    player, rival_model = 0, 3
    eng_id, ev_id = SFX_ID[expected_sample(player, 0)], SFX_ID[event]
    eng_src = SRCN[expected_sample(player, 0)]
    with Session() as s:
        to_racing_still(s, model=player)
        x, y = car_field(s, 0, "X"), car_field(s, 0, "Y")
        for _ in range(60):
            park(s, 1, x + 30, y, model=rival_model)
            s.m.advance(1)
        st = sfx_state(s)
        ids = [c for c, _r in st]
        assert eng_id in ids and any(c in RIVAL_IDS for c in ids), f"set-up: {st}"
        eng_ch = ids.index(eng_id)
        steady = drone(s, eng_src)["vol"]
        queue_effect(s, event)
        rows = []
        for _ in range(110):
            park(s, 1, x + 30, y, model=rival_model)
            s.m.advance(1)
            rows.append((sfx_state(s), drone(s, eng_src)))
    assert all(r[0][eng_ch][0] == eng_id for r in rows), \
        f"the engine's channel lost the engine: {[r[0] for r in rows if r[0][eng_ch][0] != eng_id][:3]}"
    on = [i for i, r in enumerate(rows) if r[0][1 - eng_ch][0] == ev_id]
    assert on and on[0] <= 2, f"{event} did not take the rivals' channel: {[r[0] for r in rows[:4]]}"
    last = on[-1]
    assert last + 1 < len(rows) and rows[last][0][1 - eng_ch][1] <= SFX_TAIL + 125 / 60.0988 + 1, \
        f"{event} left its channel with {rows[last][0][1 - eng_ch][1]} ticks to run"
    back = [i for i in range(last + 1, len(rows)) if rows[i][0][1 - eng_ch][0] in RIVAL_IDS]
    assert back and back[0] - last <= 12, f"the rivals' voice was not back (event ended {last}, back {back[:1]})"
    riv_src = SRCN[family_sample(rival_model)]
    vols = [rows[i][1]["vol"] for i in back if rows[i][1] is not None and rows[i][1]["src"] == riv_src]
    assert vols and vols[0] < steady and max(vols) >= steady - 2, \
        f"the rivals came back at {vols[:12]} (steady {steady}): not a fade in"


def test_the_rivals_voice_is_at_its_pitch_from_its_first_audible_frame():
    """Audit-2 N1. A rival's voice starts silent at its effect's own literal
    pitch and is faded in; with both its volume and its pitch due,
    fgt_rival_send sends the one not sent last — and at a start, the pitch
    first. So from the first frame it is HEARD (VOL_L + VOL_R above 0 on the
    S-DSP) the voice is at its curve's point for the rival's speed, never at
    the literal pitch while it rises. Read twice: at the rival's start (it
    parks 40 texels to the side of the standing player), and at its fade back
    in after an event has taken its channel — the rival first moved further
    off (150, then 170 texels: the doppler's turn and two volume steps), so the
    last command sent before the event was a volume, the case the inverted
    alternation got wrong. AEGIR LM's proto loop: its literal pitch is about
    two thirds of its curve's point at half its top speed."""
    player, rival_model, event = 0, 7, "car_contact"
    eng_id, ev_id = SFX_ID[expected_sample(player, 0)], SFX_ID[event]
    eng_src, riv_src = SRCN[expected_sample(player, 0)], SRCN[family_sample(rival_model)]
    with Session() as s:
        to_racing_still(s, model=player)
        x, y = car_field(s, 0, "X"), car_field(s, 0, "Y")
        vmax = car_field(s, 1, "VMAX")
        rows = []
        for f in range(200):
            park(s, 1, x + (40 if f < 60 else 150 if f < 80 else 170), y, spd=vmax // 2, model=rival_model)
            if f == 100:
                queue_effect(s, event)
            s.m.advance(1)
            base = rival_pitch(rival_model, car_field(s, 1, "SPD"), vmax, bool(car_field(s, 1, "CTL") & 1))
            rows.append((f, base, sfx_state(s), drone(s, eng_src)))
    ids = [[c for c, _r in st] for _f, _b, st, _dv in rows]
    assert eng_id in ids[50] and any(c in RIVAL_IDS for c in ids[50]), f"set-up: {rows[50][2]}"
    riv_ch = 1 - ids[50].index(eng_id)
    on = [f for f in range(len(rows)) if ids[f][riv_ch] == ev_id]
    assert on and on[0] - 100 <= 2 and all(ids[f][1 - riv_ch] == eng_id for f in on), \
        f"{event} did not take the rivals' channel: {[rows[f][2] for f in range(99, 104)]}"

    def heard(lo, hi, doppler):
        """(frame, pitches it may be at, the voice) for every frame of lo..hi
        the rival's loop sounds: its curve's point at a speed of the last
        five frames (the send and the driver's tick lag), raised or lowered
        by 1/32 once the doppler has turned."""
        out = []
        for i in range(lo, min(hi, len(rows))):
            f, _b, _st, dv = rows[i]
            if dv is None or dv["src"] != riv_src or dv["vol"] == 0:
                continue
            ok = set()
            for b in (r[1] for r in rows[max(0, i - 4):i + 1]):
                ok |= {b, b + (b >> RIV_DOPSH), b - (b >> RIV_DOPSH)} if doppler else {b}
            out.append((f, ok, dv))
        return out

    for what, part in (("its start", heard(0, 60, False)), ("its fade back in", heard(on[-1] + 1, on[-1] + 40, True))):
        assert len(part) >= 10, f"{what}: the rival's voice was heard on {len(part)} frames"
        vols = [dv["vol"] for _f, _ok, dv in part]
        assert vols[0] < max(vols), f"{what}: not a fade in ({vols[:10]})"
        bad = [(f, sorted(ok), dv["pitch"], dv["vol"]) for f, ok, dv in part if dv["pitch"] not in ok]
        assert not bad, f"{what}: heard off its curve (frame, want, got, level): {bad[:6]}"


def test_an_event_takes_the_rivals_channel_9_and_never_the_engines_8():
    """Audit-2 N2: the forked driver's give-way on effect channel 9. In a
    race the engine starts first, into two free channels, and the driver puts
    it on channel 9 — so every other test has the rival on 8. Built here: the
    player standing, the field away; a countdown beep takes the free channel
    8, then the final-lap cue (uninterruptible) the engine's 9; the beep ends
    first and the engine comes back on 8; a rival parked near from then on,
    and when the cue ends the rivals' voice starts on 9. Then a car contact,
    with both channels busy (the engine, a normal interruptible effect, on 8;
    the rival, a low-priority one, on 9): read from the driver's channel state
    every frame, it must land on 9 — the rival's channel — and channel 8 keep
    the engine through it all."""
    player, rival_model = 0, 3
    eng_id, ev_id = SFX_ID[expected_sample(player, 0)], SFX_ID["car_contact"]
    with Session() as s:
        to_racing_still(s, model=player)
        x, y = car_field(s, 0, "X"), car_field(s, 0, "Y")
        assert sfx_state(s)[1][0] == eng_id, f"set-up: the engine is not on channel 9: {sfx_state(s)}"
        queue_effect(s, "count_beep")
        s.m.advance(1)
        queue_effect(s, "final_lap")
        near = False
        for _ in range(240):
            near = near or sfx_state(s)[0][0] == eng_id
            if near:
                park(s, 1, x + 30, y, model=rival_model)
            s.m.advance(1)
            if near and sfx_state(s)[1][0] in RIVAL_IDS:
                break
        before = sfx_state(s)
        assert before[0][0] == eng_id and before[1][0] in RIVAL_IDS, \
            f"set-up: not the engine on 8 and the rival on 9: {before}"
        for _ in range(30):
            park(s, 1, x + 30, y, model=rival_model)
            s.m.advance(1)
        queue_effect(s, "car_contact")
        rows = []
        for _ in range(40):
            park(s, 1, x + 30, y, model=rival_model)
            s.m.advance(1)
            rows.append(sfx_state(s))
    lost = [(i, r) for i, r in enumerate(rows) if r[0][0] != eng_id]
    assert not lost, f"channel 8 lost the engine (frame, channels): {lost[:3]}"
    on = [i for i, r in enumerate(rows) if r[1][0] == ev_id]
    assert on and on[0] <= 2, f"the car contact did not take the rival's channel 9: {rows[:4]}"
    assert any(r[1][0] in RIVAL_IDS for r in rows[on[-1] + 1:]), \
        f"the rival did not come back on 9 after the event: {rows[on[-1]:on[-1] + 4]}"


# --- whole races: the budget, the music, the ticks ------------------------------------------
# (event, model, parts): the suite's race (BISON V8, ROOKIE CUP 1) and audit-1's
# second (AEGIR LM with a turbo kit and a sport exhaust, STREET CUP 1: every
# lift plays a pattern, and the field runs close). That second car is a
# CONSTRUCTED case: since tuning phase 1 class S fits neither a turbo nor an
# exhaust (its list is the works parts), so no career can buy it; the part
# bits are poked into the save block (play.Career.poke_career), and the ROM's
# voice reads the mask whatever the list says. It is kept because it is the
# one car that exercises the turbo + exhaust lift pattern on the proto voice.
RACES = {"rookie": (0, 3, 0), "street": (3, 7, parts_of("TURBO", "EXHAUST"))}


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


def trace(frozen, build: str, region: str, race: str = "rookie") -> dict:
    key = (build, region, race)
    if key not in _TRACES:
        env = dict(os.environ, SF_REGION=region)
        r = subprocess.run([sys.executable, str(SUPERFORGE / "tests" / "fgt_engine_probe.py"),
                            "race", str(frozen[build])] + [str(a) for a in RACES[race]],
                           capture_output=True, text=True, env=env, timeout=3600)
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("FGTENG ")]
        assert r.returncode == 0 and line, f"{build} {region} {race}: {r.stdout[-1500:]}\n{r.stderr[-1500:]}"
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


OURS = (SET_SFX_PITCH, SET_SFX_VOLUME)
CASES = [(region, race) for race in RACES for region in ("ntsc", "pal")]


@pytest.mark.parametrize("region,race", CASES)
def test_no_music_command_waits_for_the_engine_or_the_rivals(frozen, region, race):
    """A whole race (a pause, the flag, the sting, the results, the menu's
    fade). Per frame, from the driver's S-CPU state after Tad_Process:
    every music command (the level's SET_GLOBAL_MUSIC_VOLUME, PAUSE,
    UNPAUSE) the game queued that frame was SENT that frame; nothing is ever
    left waiting in the command queue behind one of ours; every engine pitch
    and every rival pitch / volume the game recorded as sent was SENT, in its
    frame, with its value; the sequence of music commands (command, volume)
    is identical to the control build's, where the engine's pitch is never
    sent and the rivals are never heard, each on the same frame — and so is
    the frame every other sound effect was sent on, and no effect is ever
    still queued after a frame whose transaction the engine or the rivals
    took. The one tolerance: around a SONG LOAD the two builds may be a frame
    apart (the audio CPU's loader handshake lands either side of a frame's
    poll). Every load is asked for on the same frame in both builds, and the
    music's commands are compared load segment by load segment from each
    build's own ready: the same commands on the same frames, except that the
    song's start and fade-in follow the ready, and the build ready a frame
    earlier may send one more fade-in level step before the two meet again —
    never another command, never from the later build, never away from a
    load (load_segments; int3 / int4's ROOKIE CUP 1). And the engine's
    pitch keeps up: the longest run of racing frames on which a pitch was due
    and not sent is short (printed, and bounded)."""
    on, off = trace(frozen, "on", region, race), trace(frozen, "off", region, race)
    assert [r["phase"] for r in on["rows"]] == [r["phase"] for r in off["rows"]], \
        "the two builds did not run the same race (the comparison would be meaningless)"
    counts = {}
    for name, t in (("on", on), ("off", off)):
        tx = transactions(t)
        rows = t["rows"]
        music, effects, rival_fx, eng_sent, missing = [], [], 0, 0, []
        prev_mvol, waits, delays, by_us = None, [], [], 0
        prev = {"sent": None, "psent": None, "vsent": None}
        rival_cmds, defer, run, worst_run = 0, 0, 0, 0
        for i, (sent, wait, r) in enumerate(tx):
            if wait is not None:
                waits.append(i)
                by_us += wait in OURS
            if sent in MUSIC_CMDS:
                music.append((i, sent, r["p0"] if sent == MUSIC_VOL else 0))
            # a rivals' start: its PLAY_SFX is not one the control build
            # sends. Told from the driver's own channel state: this frame or
            # the next (the driver reports a command's result before it
            # acknowledges it), a channel plays a rival effect it did not
            # play the frame before, or plays it again from the start (its
            # ticks left went UP: the unpause's restart in place). The next
            # frame is looked at only when it sent no PLAY_SFX of its own:
            # an effect the driver takes no channel for (two of the street
            # race's, ntsc frames 3985 / 4005, both builds) followed by a
            # rival's start the next frame is otherwise counted as a second
            # rival start (nt6r: the rivals heard out to 256 texels made
            # that pairing common enough to show)
            nxt = (i,) if i + 1 >= len(rows) or tx[i + 1][0] == PLAY_SFX else (i, i + 1)
            rival_start = sent == PLAY_SFX and i > 0 and any(
                rows[j]["sfx"][ch] in RIVAL_IDS
                and (rows[j]["sfx"][ch] != rows[i - 1]["sfx"][ch]
                     or rows[j]["sfx"][2 + ch] > rows[i - 1]["sfx"][2 + ch])
                for j in nxt for ch in (0, 1))
            if sent == PLAY_SFX:
                if rival_start:
                    rival_fx += 1
                else:
                    effects.append(i)
            # an effect still in its queue after one of our commands took the
            # frame's transaction: the effect waited behind us
            by_us += sent in OURS and r["sfxq"] != 0xFF
            if prev_mvol is not None and r["mvol"] != prev_mvol \
                    and not (sent == MUSIC_VOL and r["p0"] == r["mvol"]):
                delays.append(i)
                by_us += i > 0 and tx[i - 1][0] in OURS
            prev_mvol = r["mvol"]
            es, ch = eng_field(t, r, "US_ENG_SENT", 2), eng_field(t, r, "US_ENG_CHAN")
            if prev["sent"] is not None and es != prev["sent"] and es != 0:
                eng_sent += 1
                if not (sent == SET_SFX_PITCH and r["p0"] == es & 0xFF
                        and r["p1"] == ((es >> 8) & 0x3F) | (0x40 if ch else 0)):
                    missing.append((i, "engine pitch"))
            ps, vs = eng_field(t, r, "US_RIV_PSENT", 2), eng_field(t, r, "US_RIV_VSENT")
            if prev["psent"] is not None and ps != prev["psent"] and ps != 0:
                rival_cmds += 1
                if not (sent == SET_SFX_PITCH and r["p0"] == ps & 0xFF and r["p1"] & 0x3F == (ps >> 8) & 0x3F):
                    missing.append((i, "rival pitch"))
            # (a sent volume back to 0 is a start — the effect starts silent —
            # or the voice found gone, or a fade's last step: only the
            # non-zero ones are checked against a command)
            if prev["vsent"] is not None and vs != prev["vsent"] and vs != 0:
                rival_cmds += 1
                if not (sent == SET_SFX_VOLUME and r["p0"] == vs):
                    missing.append((i, "rival volume"))
            prev.update(sent=es, psent=ps, vsent=vs)
            # the engine's deferral: racing, its pitch due, not sent this frame
            ew = eng_field(t, r, "US_ENG_WANT", 2)
            due = r["phase"] == 1 and not r["pause"] and eng_field(t, r, "US_ENG_MODE") == 1 \
                and es and abs(ew - es) >= es >> 8
            run = run + 1 if due else 0
            defer += bool(due)
            worst_run = max(worst_run, run)
        pauses = sum(1 for _i, c, _v in music if c in (PAUSE, UNPAUSE))
        counts[name] = dict(frames=len(tx), music=music, effects=effects, delays=delays, waits=waits,
                            eng=eng_sent, rival_cmds=rival_cmds, rival_starts=rival_fx, pauses=pauses,
                            defer_frames=defer, worst_deferral=worst_run,
                            sends=sum(1 for s_, _w, _r in tx if s_ is not None))
        assert by_us == 0, f"{name} {region} {race}: {by_us} command(s) waited behind the engine's or rivals'"
        assert not missing, f"{name} {region} {race}: recorded sent but not sent in their frame: {missing[:6]}"
        assert pauses >= 2, f"{name} {region} {race}: the pause and unpause were not sent ({pauses})"
    # A volume queued while a song loads waits for the new driver to start (it
    # acknowledges nothing until its start-up is done): the same frames in
    # both builds, the engine's command or not.
    # A song load is the one place the two builds may be a frame apart: the
    # S-CPU asks the audio CPU to switch to its loader and polls for the
    # loader's ready signal once a frame, and whether that signal lands
    # before or after a frame's poll depends on what the audio CPU was doing
    # the microseconds before — any command or effect moves it. Measured: a
    # race's sting or results load a frame EARLIER in one race and a frame
    # LATER in another, the songs' notes the same. So around a load the
    # frames may differ by one; nothing may be added, dropped or reordered.
    # (a command left waiting while the audio CPU loads — it acknowledges
    # nothing until the new song's driver is up — waits as many frames as the
    # load takes, which the handshake's phase moves by one: those are
    # compared away from the loads only; that none waited behind one of OURS
    # is asserted above, every frame)
    wa = [f for f in counts["on"]["waits"] if not near_load(on, f)]
    wb = [f for f in counts["off"]["waits"] if not near_load(off, f)]
    assert wa == wb, f"{region} {race}: commands waited on other frames away from a load: {wa[:6]} / {wb[:6]}"
    for what in ("delays", "effects"):
        a, b = counts["on"][what], counts["off"][what]
        assert len(a) == len(b) and all(abs(x - y) <= 1 for x, y in zip(a, b)), \
            f"{region} {race}: {what} differ by more than a frame: " \
            f"{[(x, y) for x, y in zip(a, b) if abs(x - y) > 1][:6]} (counts {len(a)} / {len(b)})"
        moved = sum(1 for x, y in zip(a, b) if x != y)
        assert moved == 0 or all(near_load(off, y) for x, y in zip(a, b) if x != y), \
            f"{region} {race}: {what} a frame apart away from a song load"
    # The music's commands, load segment by load segment (load_segments: the
    # race cut at each song's loader ready, each build at its own). A segment
    # ends in a run of commands IDENTICAL in both builds — the same command
    # with the same value on the same frame — and only its head, the frames
    # just after the load, may differ, in one way: the song's start and its
    # fade-in follow the loader's ready, so the build ready a frame earlier
    # sends them a frame earlier (the head is compared aligned by the ready
    # offset: the same commands, values and frames from each build's ready),
    # and its fade, which steps on the S-CPU's frames, gets one more level
    # step per frame of head start before the two meet (int3 / int4, NTSC
    # ROOKIE CUP 1: ready on 8 / 9, the race song's PAUSE on 11 / 12, its
    # fade-in's 0 on 28 / 29, one more step, 170, on 29, then the same
    # commands from frame 30 on; 44 commands / 43). Nothing else: no extra
    # PAUSE / UNPAUSE, none reordered, no value changed, no head without a
    # load or past the window after it, and no extra step from the later build.
    a, b = counts["on"]["music"], counts["off"]["music"]
    for a0, a1, b0, b1 in load_segments(on, off, region, race):
        sa = [x for x in a if a0 <= x[0] < a1]
        sb = [x for x in b if b0 <= x[0] < b1]
        k = 0
        while k < min(len(sa), len(sb)) and sa[-1 - k] == sb[-1 - k]:
            k += 1
        ha, hb = sa[:len(sa) - k], sb[:len(sb) - k]
        what = f"{region} {race}: the music's commands after the load ready on {a0} / {b0}"
        # (where both builds were ready on the same frame — and before the
        # first load — the head can only be empty: the alignment is no shift
        # and an extra step needs an earlier build)
        # (libswap) the window runs 40 frames past the load's END: a sample
        # bank's reload takes some 80 frames between the loader's ready and the
        # song's start, where a song's load took a few
        la_, lb_ = load_length(on, a0), load_length(off, b0)
        assert all(f - s - ll <= 40 for h, s, ll in ((ha, a0, la_), (hb, b0, lb_)) for f, _c, _v in h), \
            f"{what}: the builds differ more than 40 frames after a load: " \
            f"{[x for x in ha if x[0] - a0 - la_ > 40][:3]} / {[x for x in hb if x[0] - b0 - lb_ > 40][:3]}"
        n = min(len(ha), len(hb))
        # (the level a fade-in step takes is the S-CPU's fade on that frame
        # while its first and last step follow the ready, so a head's level
        # may be a step apart — 17, at most two, as before)
        for (fa, ca, va), (fb, cb, vb) in zip(ha, hb):
            assert (fa - a0, ca) == (fb - b0, cb) and (va == vb or (ca == MUSIC_VOL and abs(va - vb) <= 34)), \
                f"{what} differ (frame, command, value): {(fa, ca, va)} / {(fb, cb, vb)}; heads {ha} / {hb}"
        extra, earlier = (ha[n:], a0 < b0) if len(ha) > n else (hb[n:], b0 < a0)
        assert not extra or (earlier and len(extra) <= abs(a0 - b0)
                             and all(c == MUSIC_VOL for _f, c, _v in extra)), \
            f"{what}: more than the earlier build's fade steps: heads {ha} / {hb}"
    assert counts["on"]["eng"] >= 200 and counts["off"]["eng"] == 0, \
        f"{region}: engine pitch sends on {counts['on']['eng']}, off {counts['off']['eng']}"
    assert counts["on"]["rival_starts"] >= 5 and counts["on"]["rival_cmds"] >= 50 \
        and counts["off"]["rival_starts"] == 0 and counts["off"]["rival_cmds"] == 0, \
        f"{region} {race}: the rivals' voice: on {counts['on']['rival_starts']} starts " \
        f"{counts['on']['rival_cmds']} commands; off {counts['off']['rival_starts']} / {counts['off']['rival_cmds']}"
    assert counts["on"]["worst_deferral"] <= 6, \
        f"{region} {race}: the engine's pitch waited {counts['on']['worst_deferral']} frames"
    print(f"\n{region} {race}: " + json.dumps({k: {a: (len(b) if isinstance(b, list) else b)
                                                  for a, b in v.items()} for k, v in counts.items()}))


def song_starts(t: dict) -> list:
    """The frames a song started on: the driver's song tick counter starts
    again from 0 when a loaded song begins."""
    rows = t["rows"]
    return [i for i in range(1, len(rows)) if rows[i]["tick"] < rows[i - 1]["tick"]
            and rows[i]["tick"] < 8]


TAD_WAITING_FOR_LOADER = (0x7B, 0x7C)   # tad-audio.s TadState: WAITING_FOR_LOADER_COMMON / _SONG


def song_loads(t: dict) -> list:
    """Each song load as (request, ready): the frame Tad_LoadSong was called
    (the S-CPU's TadPrivate_state left the PLAYING / PAUSED states, $80 and
    up, for the loader's) and the frame its poll found the loader ready (the
    state left WAITING_FOR_LOADER_*; the request's own frame if the signal
    was already there)."""
    rows = t["rows"]
    out = []
    for i in range(1, len(rows)):
        if rows[i]["state"] < 0x80 <= rows[i - 1]["state"]:
            j = i
            while j < len(rows) and rows[j]["state"] in TAD_WAITING_FOR_LOADER:
                j += 1
            out.append((i, j))
    return out


def load_length(t: dict, ready: int) -> int:
    """Frames from a loader's ready to the song playing (the S-CPU state back
    at PAUSED / PLAYING); 0 for the race's first frame (no load there)."""
    rows = t["rows"]
    j = ready
    while j < len(rows) and rows[j]["state"] < 0x80:
        j += 1
    return j - ready


def near_load(t: dict, f: int, span: int = 40) -> bool:
    """Frame f is within `span` frames after a song load began (the driver
    left the PLAYING / PAUSED states for its loader)."""
    rows = t["rows"]
    return any(rows[j]["state"] < 0x80 for j in range(max(0, f - span), f + 1))


def load_segments(on: dict, off: dict, region: str, race: str) -> list:
    """The race cut at its song loads, each build at its own loader's ready:
    [(on from, on to, off from, off to)] — the first from frame 0, each next
    one from that build's ready of the next load, the last to the race's
    end. Every load is ASKED for on the same frame in both builds (audit-2
    N3: asserted here) and its ready is at most a frame apart (the
    handshake); within a segment the two builds are compared aligned by
    their ready offset, from (a0, b0)."""
    la, lb = song_loads(on), song_loads(off)
    assert len(la) == len(lb) and [r for r, _y in la] == [r for r, _y in lb], \
        f"{region} {race}: the song loads were asked for on other frames (request, ready): {la} / {lb}"
    assert all(abs(ya - yb) <= 1 for (_r, ya), (_r2, yb) in zip(la, lb)), \
        f"{region} {race}: a loader's ready more than a frame apart (request, ready): {la} / {lb}"
    sa, sb = [0] + [y for _r, y in la], [0] + [y for _r, y in lb]
    return list(zip(sa, sa[1:] + [len(on["rows"])], sb, sb[1:] + [len(off["rows"])]))


def note_events(t: dict, c: int) -> list:
    """Channel c's notes, from the driver's own count of them (the emulator's
    write counter of the channel's bytecode pointer: one write each time the
    channel's countdown runs out and it reads the next note or rest). Each
    note is (frame it began on, label): the label — the bytecode position it
    leaves, and the source (instrument) and pitch the driver's voice for the
    channel took at that tick (its virtual channel: the S-DSP's registers are
    written a tick later) — is read for the LAST note of a frame (an earlier
    one in the same frame is counted, its label unseen: None)."""
    out, prev = [], None
    for f, r in enumerate(t["rows"]):
        n = r["notes"][c]
        if prev is not None and n > prev:
            for _ in range(n - prev - 1):
                out.append((f, None))
            pitch, scrn = r["vc"][c]
            # the position as the driver LEFT it: the S-SMP stores the
            # channel's 16-bit bytecode pointer a byte at a time, and the
            # frame's sample can fall between the two stores (a torn read:
            # int4, NTSC STREET CUP 1, channel 5, frame 7439 in the control
            # build: $99F2 read as the pointer went $9910 -> $98F2, the
            # next frame $98F2 in both builds). On the next frame, if the
            # channel read no further note, the pointer is settled: that is
            # the label. (Otherwise the frame's own read, as before.)
            pos = r["song"][c][0]
            if f + 1 < len(t["rows"]) and t["rows"][f + 1]["notes"][c] == n:
                pos = t["rows"][f + 1]["song"][c][0]
            out.append((f, (pos, scrn, pitch)))
        prev = n
    return out


def song_tick(rows: list, i: int) -> tuple:
    """(the driver's 16-bit song tick at frame i, 1 if the read was torn else 0).
    The frame's snapshot can land between the S-SMP's two byte writes of the
    counter's increment — the low byte wrapped to $00, the carry not yet in the
    high byte (int16: pal street, frame 5071, $23FF then $2300 then $2401). A
    read is torn when its low byte is $00 and the frame before has the SAME
    high byte with a low byte near the wrap; its value is then + 256."""
    t = rows[i]["tick"]
    if i and t & 0xFF == 0:
        p = rows[i - 1]["tick"]
        if p >> 8 == t >> 8 and p & 0xFF >= 0xF0:
            return (t + 256) & 0xFFFF, 1
    return t, 0


@pytest.mark.parametrize("region,race", CASES)
def test_every_music_channel_plays_the_same_notes(frozen, region, race):
    """The same race with and without the engine's and the rivals' commands
    (the control build), note for note (audit-1 A1-2): for each of the eight
    music channels, the driver's own count of its notes, every frame from
    each song's start after its load (each build's own: load_segments, then
    the load), may be at most
    one frame ahead or behind the control's — so no note is added,
    dropped or moved by more than a frame — and the notes are the SAME notes
    in the same order: where both builds saw a note, the bytecode position it
    leaves is equal, its instrument (the driver's voice's source) is equal
    and its pitch within 40 cents (vibrato's phase is a tick's timing).
    The song's tick never more than one apart; the driver's lag bits never
    set. (Not frame-sampled statistics: a command costs the S-SMP a few
    dozen cycles, so a song tick can fall on the other side of a frame's
    sample — that is the one frame allowed, and it is all there is.) Every
    song load is ASKED for on the same frame in both builds (audit-2 N3); its
    loader's ready may be a frame apart (the handshake), and its song starts
    exactly that far apart, no further. A song that started a frame earlier
    in one build and is stopped on the same request frame in both may have
    played one more note in the frame only that build ran: that note alone
    is not compared."""
    on, off = trace(frozen, "on", region, race), trace(frozen, "off", region, race)
    assert len(on["rows"]) == len(off["rows"])
    n = len(on["rows"])
    problems, checked, ticks, lag = [], 0, {}, 0
    # every song load is ASKED for on the same frame in both builds (audit-2
    # N3): a load our commands delayed would start its song a frame late only
    # if the handshake did not absorb it, so the request is compared itself.
    # The one frame allowed is the loader's ready handshake (whether its
    # signal lands before or after a frame's poll), and nothing after it: the
    # load then takes the same frames in both builds, so a song's start is
    # exactly as far apart as its loader's ready (asserted below). The notes
    # are compared load segment by load segment, aligned by that ready offset
    # (load_segments): a song that starts a frame earlier in one build and is
    # stopped by the next load's request on the SAME frame in both has run a
    # frame longer there, and may have played a note more in that last frame
    # (int3 / int4: the race song, ready on 8 / 9, stopped by the sting's
    # load) — that note, past the last frame both builds ran, is the only
    # one not compared; every other is, from each build's own ready.
    # (transitions) each segment's notes from its SONG's start in each build
    # (the loader's ready plus its load), not from the ready: under the
    # LOADING card the bank's upload runs as far as each frame's beam allows
    # (main.asm fgt_card_frame), so a load whose ready fell a frame later
    # in one build still ends on the same frame in both (NTSC ROOKIE CUP's
    # race song: ready 45 / 46, playing on 111 in both). Aligned by the
    # ready, the songs were a frame apart before their first note, and a
    # note's own sub-frame straddle then read as two. The starts themselves
    # are held below: never further apart than the ready, the same way round.
    segs = [(a0 + load_length(on, a0), a1, b0 + load_length(off, b0), b1)
            for a0, a1, b0, b1 in load_segments(on, off, region, race)]
    la, lb = song_loads(on), song_loads(off)
    # each segment's load REQUEST frame (the same in both builds): a loader
    # ready in the very frame it was asked for still let the stopped song
    # play that frame, so a note there is the old song's, not the new one's
    # (int9: the race song's last note landed on the sting's request frame
    # in the build whose segment starts there, and every note of the sting
    # was paired one off) — left out of the note pairing (the counts keep it)
    reqs = [None] + [r for r, _y in la]
    for c in range(8):
        a = [r["notes"][c] for r in on["rows"]]
        b = [r["notes"][c] for r in off["rows"]]
        ea, eb = note_events(on, c), note_events(off, c)
        for (a0, a1, b0, b1), req in zip(segs, reqs):
            m = min(a1 - a0, b1 - b0)          # the frames both builds ran from their ready
            for k in range(m):
                lo, hi = b[b0 + max(k - 1, 0)] - b[b0], b[b0 + min(k + 1, m - 1)] - b[b0]
                if not lo <= a[a0 + k] - a[a0] <= hi:
                    problems.append((c, a0 + k, "count", a[a0 + k] - a[a0], (lo, hi), (a0, b0)))
            sa = [(f - a0, lab) for f, lab in ea if a0 <= f < a1 and f != req]
            sb = [(f - b0, lab) for f, lab in eb if b0 <= f < b1 and f != req]
            only = [x for x in sa[len(sb):] + sb[len(sa):] if x[0] < m - 1]
            if only:
                problems.append((c, "notes", (a0, b0), len(sa), len(sb), only[:3]))
            for k, ((fa, la_), (fb, lb_)) in enumerate(zip(sa, sb)):
                if abs(fa - fb) > 1:
                    problems.append((c, k, "frame", fa + a0, fb + b0))
                if la_ is None or lb_ is None:
                    continue
                checked += 1
                if la_[0] != lb_[0] or la_[1] != lb_[1] or abs(cents(la_[2], lb_[2])) > 40:
                    problems.append((c, k, "note", fa + a0, la_, lb_))
    # the song tick, song by song: each song's own start may be a frame apart
    # (the loader's handshake; see the budget test), so the count is compared
    # from each build's own start — and the starts themselves within a frame
    sa, sb = song_starts(on), song_starts(off)
    assert len(sa) == len(sb) and all(abs(x - y) <= 1 for x, y in zip(sa, sb)), \
        f"{region} {race}: the songs started on other frames: {sa} / {sb}"
    for x, y in zip(sa, sb):
        k = max((i for i, (_r, ya) in enumerate(la) if ya <= x), default=None)
        # (libswap) no further apart than the ready, and nearer where the
        # menu's exit held the race until the driver was up and a blank began
        assert k is not None and abs(x - y) <= abs(la[k][1] - lb[k][1]) and (x - y) * (la[k][1] - lb[k][1]) >= 0, \
            f"{region} {race}: a song's start moved by more than its loader's ready: starts {sa} / {sb}, " \
            f"loads (request, ready) {la} / {lb}"
    bounds = list(zip([0] + sa, sa + [n])), list(zip([0] + sb, sb + [n]))
    torn, offsets = [], []
    for (a0, a1), (b0, b1) in zip(*bounds):
        seg = {}
        for k in range(1, min(a1 - a0, b1 - b0) - 1):
            # (libswap) no song ticks while the audio CPU loads, and a sample
            # bank's reload, begun a frame apart, lasts some 80 frames: those
            # frames hold the old song's last tick, a frame's worth apart
            if on["rows"][a0 + k]["state"] < 0x80 or off["rows"][b0 + k]["state"] < 0x80:
                continue
            ta, ca = song_tick(on["rows"], a0 + k)
            tb, cb = song_tick(off["rows"], b0 + k)
            torn += [("on", a0 + k)] * ca + [("off", b0 + k)] * cb
            d = (ta - tb + 0x8000) % 0x10000 - 0x8000
            seg[d] = seg.get(d, 0) + 1
        # (libswap) the menu's exit starts the race on a vertical blank once the
        # driver is up, so the two builds' race songs are SEEN to start on the
        # same frame (or one apart) while the audio CPU began them anywhere up
        # to a frame apart (where the loader's last handshake fell): a song can
        # run a tick or two ahead for its whole length, and a frame's sample
        # then falls on one side of a tick or the other (int3's PAL frames are
        # 20 ms, the race songs' ticks 9-14 ms). The rule is that it never
        # DRIFTS: over the whole song the deltas span at most three adjacent
        # values (a frame's worth of ticks and the sample's side), around an
        # offset of at most two.
        off_ = max(seg, key=seg.get) if seg else 0
        assert abs(off_) <= 2, f"{region} {race}: a song started {off_} ticks apart: {seg}"
        assert not seg or max(seg) - min(seg) <= 3, f"{region} {race}: a song's tick drifted: {seg}"
        offsets.append(off_)
        for d, c in seg.items():
            ticks[d - off_] = ticks.get(d - off_, 0) + c
    assert len(torn) <= 4, f"{region} {race}: too many torn tick reads to be a frame boundary's chance: {torn}"
    for a, b in zip(on["rows"], off["rows"]):
        lag += bool(a["lag"] & 3) + bool(b["lag"] & 3)
    total = sum(on["rows"][-1]["notes"][c] - on["rows"][0]["notes"][c] for c in range(8))
    print(f"\n{region} {race}: {n} frames; {total} notes on eight channels, {checked} labels compared; "
          f"tick deltas {ticks} (each song's start offset {offsets}; torn reads mended: {torn}); "
          f"song starts {sa} / {sb}; "
          f"loads (request, ready) {la} / {lb}")
    assert total > 2000, f"{region} {race}: only {total} notes counted"
    assert not problems, f"{region} {race}: the music differs: {problems[:8]}"
    assert set(ticks) <= {-2, -1, 0, 1, 2}, f"{region} {race}: the song drifted: tick deltas {ticks}"
    assert lag == 0, f"{region} {race}: the driver's lag bits were set on {lag} frames"


@pytest.mark.parametrize("region,race", CASES)
def test_no_effect_is_cut_short_by_the_engine_or_the_rivals(frozen, region, race):
    """From the driver's own channel state every frame of the whole race
    (which effect each channel plays, its ticks left): a channel goes from an
    EVENT to the engine or to a rivals' effect only once the event has run
    out (its ticks left at most a frame's worth); the rivals never take the
    engine's channel; and the engine never loses its channel to an event
    while the rivals' voice holds the other (the event must take theirs)."""
    t = trace(frozen, "on", region, race)
    per_frame = SFX_TAIL + TICKS_A_FRAME[region] + 1
    cut, took, lost, rival_frames = [], [], [], 0
    rows = t["rows"]
    for f in range(1, len(rows)):
        eng = eng_field(t, rows[f - 1], "US_ENG_SFX")
        a, b = rows[f - 1]["sfx"], rows[f]["sfx"]
        rival_frames += any(x in RIVAL_IDS for x in a[:2])
        for ch in (0, 1):
            was, left, now = a[ch], a[2 + ch], b[ch]
            if was == now:
                continue
            event = was not in RIVAL_IDS and was != eng and was != 0xFF
            if event and (now == eng or now in RIVAL_IDS) and left > per_frame:
                cut.append((f, ch, was, left, now))
            if was == eng and now in RIVAL_IDS:
                took.append((f, ch))
            if was == eng and now not in (0xFF, eng) and now not in RIVAL_IDS and a[1 - ch] in RIVAL_IDS \
                    and b[1 - ch] in RIVAL_IDS:
                lost.append((f, ch, now))
    print(f"\n{region} {race}: the rivals' voice held a channel on {rival_frames} of {len(rows)} frames")
    assert rival_frames > 500, f"{region} {race}: the rivals were heard on only {rival_frames} frames"
    assert not cut, f"{region} {race}: events ended early (frame, channel, id, ticks left, by): {cut[:6]}"
    assert not took, f"{region} {race}: the rivals took the engine's channel: {took[:6]}"
    assert not lost, f"{region} {race}: an event took the engine's channel past the rivals: {lost[:6]}"


def test_the_song_ticks_at_the_same_rate_on_both_consoles(frozen):
    """The driver's song tick per second of emulated time, while the race
    song plays: the same on NTSC and PAL, with the engine and rival commands
    on and off (the S-SMP's timer does not know the video region; the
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
