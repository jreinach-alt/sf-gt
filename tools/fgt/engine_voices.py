#!/usr/bin/env python3
"""SUPERFORGE GT's engine voices: one looped note per car, bent by the revs.

    python3 tools/fgt/engine_voices.py samples assets/fgt_audio/samples
    python3 tools/fgt/engine_voices.py audio   assets/fgt_audio
    python3 tools/fgt/engine_voices.py inc     build/fgt
    python3 tools/fgt/engine_voices.py curve   "BISON V8"      # print a car's pitches

The engine is ONE sustained effect on a looped sample, started when the race
arms and restarted only when an event has taken its channel; the game bends
its pitch every frame it may, through the forked driver's SET_SFX_PITCH
(vendor/tad/patches/0002). This file holds everything the build bakes for it:

* FAMILIES -- five engine characters, each synthesised here (numpy, fixed
  seeds, byte-reproducible; nothing sampled, recorded or ripped), and each in
  four VARIANTS: stock, turbo (a whine partial over the same engine), exhaust
  (rougher and louder) and both. 5 x 4 = 20 looped samples of 512 samples
  (four firing periods of 128: 250 Hz of firing at VxPITCH $1000), 288 B of
  BRR each, and 20 one-note sound effects.
* CAR_VOICES -- keyed by the car's NAME (tools/fgt/gen_game_data.py CARS):
  its family, its idle and redline firing rates (Hz), and whether its class
  comes with a factory turbo. The rev step k (0 .. FGT_REV_STEPS-1) sounds at
  idle * (redline / idle) ** (k / (STEPS - 1)): the old ladder's equal steps
  in log pitch, each car with its own range.
* LIFT_PATTERNS -- what a lift off the throttle does to the SAME voice, for 20
  frames, as offsets of the current pitch by a power of two (the game shifts,
  it does not multiply): turbo -- a flutter of +-27 cents at 15 Hz, dying to
  +-14; exhaust -- a dip of 54 cents and an irregular crackle; both -- the dip
  and then the flutter.

`samples` writes the wavs, `audio` rewrites the engine section of
sound-effects.txt and the engine entries of fgt.terrificaudio (samples list
and export order) -- both checked in, then exported with the patched
tad-compiler (assets/fgt_audio/README.md). `inc` writes `fgt_engine.inc` for
the ROM build: each car's pitch curve, its four effect ids, and the part
masks of the TURBO and EXHAUST kinds -- derived at build time from
gen_game_data.PARTS, so a change to the catalogue moves them with it.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

STEPS = 24                       # FGT_REV_STEPS (game/forge_gt/forge_gt.inc)
PERIOD = 128                     # samples per firing at the sample's own rate
LOOP = 4 * PERIOD                # four firings a loop: the unevenness repeats
FIRING_AT_UNITY = 32000.0 / PERIOD   # 250 Hz at VxPITCH $1000
NOTE_TICKS = 32000               # the effect's one note: 256 s at 8 ms a tick (the
                                 # driver's limit for an effect is 32735 ticks)
                                 # (the game restarts it if it ever ends)

# ---- the five characters ----------------------------------------------------
# gains / shifts: the four firings of the loop (their level and their place
# in samples off the even grid) -- unevenness is what puts energy at 1/4, 1/2
# and 3/4 of the firing rate, the burble. formants: (period in samples,
# decay in samples, level) of the damped rings a firing excites. fund: a
# sine at the firing rate under it; sub: one at half the firing rate. drive:
# the tanh saturation; grit: shaped noise in the pulse train; fc: the
# rounding -- a one-pole roll-off (in harmonics of the firing rate at which
# a partial is 3 dB down) applied to the loop's spectrum, so nothing shrill
# sits on top; seed: the grit's.
FAMILIES = {
    "four": dict(   # small four: even, buzzy, light
        gains=(1.00, 0.95, 0.98, 0.92), shifts=(0.0, 1.0, -1.0, 0.5),
        formants=((18.0, 22.0, 1.0), (9.5, 10.0, 0.45)),
        fund=0.30, sub=0.05, drive=1.8, grit=0.12, fc=16.0, seed=71,
        volume=112, note="small four: even and buzzy"),
    "v8": dict(     # cross-plane V8: uneven, low, heavy
        gains=(1.00, 0.70, 0.90, 0.62), shifts=(0.0, 4.0, -3.0, 6.0),
        formants=((40.0, 34.0, 1.0), (22.0, 16.0, 0.50)),
        fund=0.45, sub=0.38, drive=2.6, grit=0.18, fc=12.0, seed=72,
        volume=118, note="V8: the uneven burble, low"),
    "flat": dict(   # flat (boxer) engine: pairs of firings, the half-rate rumble
        gains=(1.00, 0.78, 0.96, 0.74), shifts=(0.0, 3.0, 0.0, 3.0),
        formants=((30.0, 26.0, 1.0), (14.0, 12.0, 0.45)),
        fund=0.35, sub=0.25, drive=2.2, grit=0.15, fc=14.0, seed=73,
        volume=114, note="flat engine: pairs of firings, a half-rate rumble"),
    "six": dict(    # smooth six: even, tonal, mellow
        gains=(1.00, 0.99, 1.00, 0.99), shifts=(0.0, 0.0, 0.0, 0.0),
        formants=((26.0, 48.0, 0.8), (13.0, 18.0, 0.25)),
        fund=0.55, sub=0.02, drive=1.4, grit=0.05, fc=12.0, seed=74,
        volume=112, note="smooth six: even, tonal, mellow"),
    "proto": dict(  # prototype racer: even, hard, a rounded scream
        gains=(1.00, 0.97, 0.99, 0.96), shifts=(0.0, 0.5, -0.5, 0.0),
        formants=((16.0, 20.0, 1.0), (11.0, 12.0, 0.55), (32.0, 30.0, 0.4)),
        fund=0.30, sub=0.03, drive=2.0, grit=0.10, fc=15.0, seed=75,
        volume=110, note="prototype: even and hard, rounded on top"),
}
FAMILY_ORDER = ("four", "v8", "flat", "six", "proto")

# ---- the four variants --------------------------------------------------------
# turbo: a whine partial at 45 cycles a loop (11.25 x the firing rate: off
# the engine's own harmonics, so it reads as a second sound; 0.6 kHz at a
# 55 Hz idle, 2.4 kHz at 210 Hz) with a little breath around it, kept low.
# exhaust: more drive, more grit, the unevenness exaggerated, a touch more
# top and a louder note.
VARIANTS = ("", "_t", "_x", "_tx")       # stock, turbo, exhaust, both
WHINE_CYCLES = 45
WHINE_LEVEL = 0.075
EXHAUST = dict(drive=1.45, grit=1.8, uneven=1.6, fc=1.15, volume=14)

# ---- the cars (keyed by gen_game_data.CARS name) ------------------------------
CAR_VOICES = {
    "PICO 13":     dict(family="four",  idle=62.0, redline=240.0, factory_turbo=False),
    "SPARRA RS":   dict(family="four",  idle=66.0, redline=262.0, factory_turbo=False),
    "HALCYON C":   dict(family="flat",  idle=52.0, redline=212.0, factory_turbo=True),
    "BISON V8":    dict(family="v8",    idle=42.0, redline=168.0, factory_turbo=False),
    "GLACIER X4":  dict(family="flat",  idle=48.0, redline=200.0, factory_turbo=True),
    "MERIDIAN GT": dict(family="six",   idle=56.0, redline=236.0, factory_turbo=False),
    "NOVALUX S":   dict(family="six",   idle=60.0, redline=252.0, factory_turbo=False),
    "AEGIR LM":    dict(family="proto", idle=74.0, redline=300.0, factory_turbo=False),
}

# ---- what a lift off the throttle does (frames; one entry a frame) ------------
# An entry is (sign, shift): the offset is sign * (pitch >> shift); (0, 0) is
# none. 1/32 = 54 cents, 1/64 = 27, 1/128 = 14 -- all well over the game's
# send threshold (pitch >> 8, 7 cents), so every entry is heard.
LIFT_FRAMES = 20
_F, _f = (+1, 6), (-1, 6)        # flutter, +-27 cents
_g, _G = (+1, 7), (-1, 7)        # ... dying, +-14
_D, _d = (-1, 5), (-1, 6)        # the dip
_0 = (0, 0)
LIFT_PATTERNS = {
    "":    [_0] * LIFT_FRAMES,
    "_t":  [_F, _F, _f, _f, _F, _F, _f, _f, _F, _F, _f, _f, _g, _g, _G, _G, _g, _G, _0, _0],
    "_x":  [_D, _D, _D, _d, _0, _d, _0, _0, _G, _0, _d, _0, _0, _G, _0, _0, _G, _0, _0, _0],
    "_tx": [_D, _D, _d, _0, _F, _F, _f, _f, _F, _F, _f, _f, _g, _g, _G, _G, _g, _G, _0, _0],
}
LIFT_MIN_REV = 8                 # a lift below this step is not heard as one


def sfx_name(family: str, variant: str) -> str:
    return f"engine_{family}{variant}"


def pitch_reg(hz: float) -> int:
    return int(round(4096.0 * hz / FIRING_AT_UNITY))


def curve(car: str) -> list[int]:
    v = CAR_VOICES[car]
    return [pitch_reg(v["idle"] * (v["redline"] / v["idle"]) ** (k / (STEPS - 1)))
            for k in range(STEPS)]


# ---- synthesis -------------------------------------------------------------------
def synth(family: str, variant: str):
    import numpy as np
    import gen_audio_samples as G
    p = dict(FAMILIES[family])
    exhaust = "x" in variant
    turbo = "t" in variant
    gains = np.array(p["gains"])
    shifts = np.array(p["shifts"])
    drive, grit, fc = p["drive"], p["grit"], p["fc"]
    if exhaust:
        gains = 1.0 - (1.0 - gains) * EXHAUST["uneven"]
        shifts = shifts * EXHAUST["uneven"]
        drive *= EXHAUST["drive"]
        grit *= EXHAUST["grit"]
        fc *= EXHAUST["fc"]
    n = LOOP
    t = np.arange(n, dtype=np.float64)
    pulse = np.zeros(n)
    for i in range(4):
        tt = (t - i * PERIOD - shifts[i]) % n
        seg = np.zeros(n)
        m = tt < PERIOD
        for per, dec, lev in p["formants"]:
            seg[m] += lev * np.exp(-tt[m] / dec) * np.sin(G.TAU * tt[m] / per)
        pulse += gains[i] * seg
    pulse /= np.max(np.abs(pulse))
    pulse += p["fund"] * np.sin(G.TAU * t / PERIOD + 0.3)
    pulse += p["sub"] * np.sin(G.TAU * t / (2 * PERIOD) + 1.1)
    noise = G.shaped_noise(n, lambda k: (k > 3) * (k < 120) / (1.0 + k / 14.0), p["seed"])
    noise /= np.max(np.abs(noise))
    x = np.tanh(drive * (pulse / np.max(np.abs(pulse)) + grit * noise))
    # round the top: a one-pole roll-off over the loop's own spectrum (the
    # loop is periodic, so this is exact and cannot click at the seam)
    spec = np.fft.rfft(x)
    k = np.arange(len(spec), dtype=np.float64)
    harm = k / 4.0                              # bin k = k/4 x the firing rate
    spec *= 1.0 / np.sqrt(1.0 + (harm / fc) ** 2)
    spec[0] = 0.0
    x = np.fft.irfft(spec, n)
    x /= np.max(np.abs(x))
    if turbo:
        whine = np.sin(G.TAU * WHINE_CYCLES * t / n)
        breath = G.shaped_noise(n, lambda k: np.exp(-((k - WHINE_CYCLES) / 2.5) ** 2), p["seed"] + 100)
        breath /= np.max(np.abs(breath))
        x = x + WHINE_LEVEL * (whine + 0.45 * breath)
    return x                     # periodic in LOOP by construction: the loop is the whole sample


def volume(family: str, variant: str) -> int:
    return FAMILIES[family]["volume"] + (EXHAUST["volume"] if "x" in variant else 0)


def write_samples(outdir: Path) -> int:
    import gen_audio_samples as G
    outdir.mkdir(parents=True, exist_ok=True)
    brr = 0
    for fam in FAMILY_ORDER:
        for var in VARIANTS:
            name = sfx_name(fam, var)
            brr += G.write_wav(outdir, name, G.finish(synth(fam, var), peak=0.70), 0, PERIOD,
                               note=FAMILIES[fam]["note"] + {"": "", "_t": "; turbo",
                                                             "_x": "; exhaust",
                                                             "_tx": "; turbo + exhaust"}[var])
    return brr


# ---- the audio project -----------------------------------------------------------
BEGIN, END = "; >>> engine voices", "; <<< engine voices"


def sfx_section() -> str:
    out = []
    for fam in FAMILY_ORDER:
        idle = [c for c, v in CAR_VOICES.items() if v["family"] == fam]
        start = min(curve(c)[0] for c in idle)
        for var in VARIANTS:
            name = sfx_name(fam, var)
            out.append(
                f"\n=== {name} === one interruptible\n"
                f"    ; {FAMILIES[fam]['note']}; the game sets the pitch\n"
                f"    set_instrument_and_gain {name} F127\n"
                f"    set_volume {volume(fam, var)}\n"
                f"    play_pitch {start} no_keyoff {NOTE_TICKS}\n")
    return "".join(out)


def sample_entry(name: str, note: str) -> dict:
    return {
        "name": name,
        "source": f"samples/{name}.wav",
        "loop": "loop_reset_filter",
        "loop_setting": 0,
        "evaluator": "default",
        "ignore_gaussian_overflow": False,
        "sample_rates": [8000],
        "envelope": "gain F127",
        "comment": note,
    }


def write_audio(project_dir: Path) -> None:
    names = [sfx_name(f, v) for f in FAMILY_ORDER for v in VARIANTS]
    # sound-effects.txt
    sfx = project_dir / "sound-effects.txt"
    text = sfx.read_text()
    a, b = text.index(BEGIN), text.index(END)
    sfx.write_text(text[: a + len(BEGIN)] + "\n" + sfx_section() + "\n" + text[b:])
    # fgt.terrificaudio: the engine samples (replacing any engine* entry, in
    # place of the first) and the engine effects in the export order (in
    # place of the first engine* effect)
    proj = project_dir / "fgt.terrificaudio"
    d = json.loads(proj.read_text())
    entries = [sample_entry(n, f"engine voice {n}: a 512-sample loop of four firings "
                               f"(firing period {PERIOD}); one sustained play_pitch, "
                               f"bent by the game (SET_SFX_PITCH)") for n in names]
    smp = d["samples"]
    first = next(i for i, s in enumerate(smp) if s["name"].startswith("engine"))
    smp[:] = smp[:first] + entries + [s for s in smp[first:] if not s["name"].startswith("engine")]
    order = d["sound_effects"]
    first = next(i for i, s in enumerate(order) if s.startswith("engine"))
    order[:] = order[:first] + names + [s for s in order[first:] if not s.startswith("engine")]
    proj.write_text(json.dumps(d, indent=2) + "\n")
    print(f"engine_voices: {len(names)} effects into {sfx.name} and {proj.name}")


# ---- the ROM's tables --------------------------------------------------------------
def part_masks() -> tuple[int, int]:
    import gen_game_data as CAT
    turbo = exhaust = 0
    for i, part in enumerate(CAT.PARTS):
        if part[1] == "TURBO":
            turbo |= 1 << i
        elif part[1] == "EXHAUST":
            exhaust |= 1 << i
    assert turbo and exhaust, "engine_voices: the catalogue has no TURBO or no EXHAUST part"
    assert max(turbo, exhaust) < 1 << 24, "engine_voices: a part mask is 24 bits (SVC_PARTS)"
    return turbo, exhaust


def write_inc(outdir: Path) -> None:
    import gen_game_data as CAT
    cars = [c[0] for c in CAT.CARS]
    missing = [c for c in cars if c not in CAR_VOICES]
    assert not missing, f"engine_voices: no engine voice for {missing} (CAR_VOICES)"
    turbo, exhaust = part_masks()
    L = ["; GENERATED by tools/fgt/engine_voices.py -- do not edit.",
         "; The engine voice of each car (gen_game_data.CARS order): its pitch",
         "; curve, its four effects, and what a lift off the throttle does.",
         f"FGT_ENG_CARS      = {len(cars)}",
         f"FGT_ENG_STEPS     = {STEPS}",
         f"FGT_ENG_LIFT      = {LIFT_FRAMES}          ; frames a lift-off pattern lasts",
         f"FGT_ENG_LIFT_REV  = {LIFT_MIN_REV}           ; the lowest rev step a lift is heard at",
         f"FGT_ENG_TURBO_PARTS   = ${turbo:06X}   ; SVC_PARTS bits of the TURBO kind",
         f"FGT_ENG_EXHAUST_PARTS = ${exhaust:06X}   ; ... and of the EXHAUST kind",
         "",
         "; VxPITCH per rev step, FGT_ENG_STEPS words a car",
         "fgt_eng_pitch:"]
    for c in cars:
        L.append(f"    .word {', '.join(str(p) for p in curve(c))}   ; {c}")
    L += ["", "; the effect per car and variant (stock, turbo, exhaust, both); a car",
          "; with a factory turbo plays its turbo voice stock",
          "fgt_eng_sfx:"]
    for c in cars:
        v = CAR_VOICES[c]
        vs = [("_t" if v["factory_turbo"] else ""), "_t",
              ("_tx" if v["factory_turbo"] else "_x"), "_tx"]
        L.append(f"    .byte {', '.join('SFX::' + sfx_name(v['family'], x) for x in vs)}   ; {c}")
    L += ["", "; the lift-off pattern per variant: FGT_ENG_LIFT bytes, one a frame;",
          "; bit 7 = subtract, bits 0..3 = the shift (0 = no offset)",
          "fgt_eng_lift:"]
    for var in VARIANTS:
        pat = LIFT_PATTERNS[var]
        assert len(pat) == LIFT_FRAMES
        b = [0 if s == 0 else ((0x80 if s < 0 else 0) | sh) for s, sh in pat]
        L.append(f"    .byte {', '.join(f'${x:02X}' for x in b)}   ; {var or 'stock'}")
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "fgt_engine.inc").write_text("\n".join(L) + "\n")
    print(f"engine_voices: {outdir / 'fgt_engine.inc'} ({len(cars)} cars)")


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "samples":
        write_samples(Path(arg))
    elif cmd == "audio":
        write_audio(Path(arg))
    elif cmd == "inc":
        write_inc(Path(arg))
    elif cmd == "curve":
        c = curve(arg)
        print(arg, CAR_VOICES[arg], c)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
