#!/usr/bin/env python3
"""Render and MEASURE the engine voices (review tool; not needed by the build).

    python3 tools/fgt/engine_review.py <fgt-render binary> <out dir> [--mp3]

`fgt-render` must be built against a TAD clone carrying vendor/tad/patches/0001
and 0002 (assets/fgt_audio/README.md "Regenerating"): the renders run the
forked SPC700 driver on TAD's own S-SMP/S-DSP emulator, so the pitch bends are
the real SET_SFX_PITCH commands, sent the way the game sends them:

  * the effect is queued once at frame 0 (on a blank song it lands on sfx
    channel 9, the driver's first choice);
  * each frame the pitch the race would want is worked out exactly as
    fgsn_pitch does it -- the car's curve (tools/fgt/engine_voices.py) at the
    rev step, plus the variant's lift-off pattern for 20 frames after the
    throttle is let go at rev step 8 or more -- and sent only if it moved by
    at least 1/256 of what was last sent (main.asm fgt_engine_send);
  * the rev step follows a scripted throttle: a sweep (one step every six
    frames up to the redline and back) or a lap (a launch through five gears
    with the rev model's shift drops, two lifts into bends, a late brake).

Writes, per family (each on its first car) and variant: `<car>_<variant>_sweep`
and `<car>_<variant>_lap`, both 32 kHz stereo WAVs (and MP3 with --mp3), plus
a lap of every car stock on the blank song and two laps with race_a under
them, and `metrics_engine.txt`: per render, the commands sent, the firing rate
measured from the waveform at three held steps against the curve, the share
of energy above 3 kHz and the spectral centroid.

numpy + the standard library (+ ffmpeg for --mp3).
"""
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import engine_voices as EV  # noqa: E402

ROOT = HERE.parents[1]
PROJECT = ROOT / "assets" / "fgt_audio" / "fgt.terrificaudio"
RATE = 32000
FPS = 60.0988
SET_SFX_PITCH = 24
CHAN9 = 0x40
VARIANT_NAMES = {"": "stock", "_t": "turbo", "_x": "exhaust", "_tx": "turbo+exhaust"}


# ---- the game's logic, frame by frame ------------------------------------------
def pitches(car: str, variant: str, revs: list[int], gas: list[bool]) -> list[int]:
    """fgsn_pitch: the pitch wanted each frame."""
    curve = EV.curve(car)
    pat = EV.LIFT_PATTERNS[variant]
    out, lift, prev = [], 0, False
    for k, g in zip(revs, gas):
        if prev and not g and k >= EV.LIFT_MIN_REV:
            lift = EV.LIFT_FRAMES
        prev = g
        p = curve[k]
        if lift:
            sign, sh = pat[EV.LIFT_FRAMES - lift]
            lift -= 1
            if sign:
                p = p + sign * (p >> sh)
        out.append(p)
    return out


def commands(want: list[int], chan: int = 1) -> list[tuple[int, int, int]]:
    """fgt_engine_send: (frame, p0, p1) for each frame a pitch is sent."""
    out, sent = [], 0
    for f, w in enumerate(want):
        if sent == 0 or abs(w - sent) >= (sent >> 8):
            v = (w & 0x3FFF) | ((CHAN9 << 8) if chan else 0)
            out.append((f, v & 0xFF, v >> 8))
            sent = w
    return out


def rev_model(gas: list[bool], start=1) -> list[int]:
    """A stand-in for fgtr_engine: the throttle pulls the rev step up a step
    a frame through five gears (a shift drops it to 11); off the throttle it
    sags four steps below where the speed holds it; one step a frame."""
    revs, k, speed = [], start, 0.0
    for g in gas:
        speed = min(1.0, speed + 0.0032) if g else max(0.0, speed - 0.0025)
        q = int(speed * 63)
        if q < 17:
            tab = 2 + q * 20 // 17
        elif q < 29:
            tab = 11 + (q - 17) * 11 // 12
        elif q < 41:
            tab = 11 + (q - 29) * 11 // 12
        elif q < 53:
            tab = 11 + (q - 41) * 11 // 12
        else:
            tab = 11 + (q - 53) * 12 // 11
        target = tab if g else max(0, tab - 4)
        k += (target > k) - (target < k)
        revs.append(k)
    return revs


# the sweep: idle, up a step every six frames with a hold at 11 and at the
# redline, then down the same way (off the throttle: the lift-off pattern
# plays at the top); HOLDS gives (step, first frame, frames) of each hold
HOLDS = ((0, 0, 40), (11, 106, 40), (23, 218, 40))


def sweep() -> tuple[list[int], list[bool]]:
    revs = ([0] * 40 + [1 + f // 6 for f in range(66)] + [11] * 40
            + [12 + f // 6 for f in range(72)] + [23] * 40
            + [max(0, 22 - f // 6) for f in range(6 * 23)] + [0] * 40)
    gas = [False] * 40 + [True] * (66 + 40 + 72 + 40) + [False] * (6 * 23 + 40)
    assert revs[HOLDS[1][1]] == 11 and revs[HOLDS[2][1]] == 23 and revs[HOLDS[2][1] + 39] == 23
    return revs, gas


def lap() -> tuple[list[int], list[bool]]:
    gas = ([False] * 40 + [True] * 540 + [False] * 70 + [True] * 300
           + [False] * 50 + [True] * 260 + [False] * 120 + [True] * 120)
    return rev_model(gas), gas


# ---- rendering -------------------------------------------------------------------
def render(binary: str, song: str, script: str, seconds: float, out: Path) -> np.ndarray:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(script)
        sp = f.name
    subprocess.run([binary, "render", str(PROJECT), song, f"{seconds:.3f}", str(out),
                    "--script", sp], check=True, capture_output=True)
    with wave.open(str(out)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, 2)
    return x.astype(np.float64).mean(axis=1)


def script_for(car: str, variant: str, revs, gas) -> tuple[str, int]:
    fam = EV.CAR_VOICES[car]["family"]
    lines = [f"0 {EV.sfx_name(fam, variant)}"]
    cmds = commands(pitches(car, variant, revs, gas))
    lines += [f"{f + 2} cmd {SET_SFX_PITCH} {p0} {p1}" for f, p0, p1 in cmds]
    return "\n".join(lines) + "\n", len(cmds)


def firing_hz(x: np.ndarray, lo: float, hi: float) -> float:
    """The firing rate from the autocorrelation peak in [1/hi, 1/lo]."""
    x = x - np.mean(x)
    n = len(x)
    spec = np.fft.rfft(x, 2 * n)
    ac = np.fft.irfft(spec * np.conj(spec))[:n]
    a, b = int(RATE / hi), int(RATE / lo)
    lag = a + int(np.argmax(ac[a:b]))
    return RATE / lag


def spectrum_stats(x: np.ndarray) -> tuple[float, float]:
    s = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    tot = float(np.sum(s)) or 1.0
    return 10 * np.log10(max(float(np.sum(s[f >= 3000])) / tot, 1e-12)), float(np.sum(f * s) / tot)


def mp3(wav: Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "192k",
                    str(wav.with_suffix(".mp3"))], check=True)


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    binary, outdir = sys.argv[1], Path(sys.argv[2])
    want_mp3 = "--mp3" in sys.argv
    outdir.mkdir(parents=True, exist_ok=True)
    rep = ["engine voices: renders through the forked driver (tools/fgt/engine_review.py)", ""]
    firsts = {}
    for car, v in EV.CAR_VOICES.items():
        firsts.setdefault(v["family"], car)
    renders = []
    for fam in EV.FAMILY_ORDER:
        car = firsts[fam]
        for var in EV.VARIANTS:
            for kind, (revs, gas) in (("sweep", sweep()), ("lap", lap())):
                renders.append((car, var, kind, "blank", revs, gas))
    for car in EV.CAR_VOICES:
        if firsts[EV.CAR_VOICES[car]["family"]] != car:
            revs, gas = lap()
            renders.append((car, "", "lap", "blank", revs, gas))
    for car in ("BISON V8", "AEGIR LM"):
        revs, gas = lap()
        renders.append((car, "", "lap_race_a", "race_a", revs, gas))
    for car, var, kind, song, revs, gas in renders:
        tag = f"{car.lower().replace(' ', '_')}_{VARIANT_NAMES[var].replace('+', '_')}_{kind}"
        script, ncmd = script_for(car, var, revs, gas)
        secs = len(revs) / FPS + 0.5
        wav = outdir / f"{tag}.wav"
        x = render(binary, song, script, secs, wav)
        if want_mp3:
            mp3(wav)
        line = f"{tag:44s} {len(revs):5d} frames, {ncmd:4d} pitch commands ({ncmd / len(revs) * 60.0988:5.1f}/s)"
        if kind == "sweep":
            curve = EV.curve(car)
            meas = []
            for k, f0, n in HOLDS:
                seg = x[int((f0 + 10) / FPS * RATE): int((f0 + n) / FPS * RATE)]
                want = curve[k] * 250.0 / 4096.0
                got = firing_hz(seg, want / 1.6, want * 1.6)
                meas.append(f"step {k}: {got:6.1f} Hz (curve {want:6.1f}, {1200 * np.log2(got / want):+5.0f} c)")
            k, f0, n = HOLDS[2]
            hi = x[int((f0 + 10) / FPS * RATE): int((f0 + n) / FPS * RATE)]
            top, cen = spectrum_stats(hi)
            line += "; " + "; ".join(meas) + f"; at the redline {top:+.1f} dB above 3 kHz, centroid {cen:.0f} Hz"
        rep.append(line)
        print(line)
    (outdir / "metrics_engine.txt").write_text("\n".join(rep) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
