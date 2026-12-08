#!/usr/bin/env python3
"""Render and MEASURE the SUPERFORGE GT sound effects (review tool).

    python3 tools/fgt/audio_review_sfx.py <fgt-render binary>

Drives the real driver (tools/fgt/audio_render) with frame-timed queue
scripts that follow the protocol in assets/fgt_audio/README.md:

  * the engine: its one effect (the BISON V8's voice, tools/fgt/engine_voices.py)
    queued at frame 0, then, on every frame no effect is queued, its pitch
    sent with SET_SFX_PITCH (the forked driver: build fgt-render against a
    clone with vendor/tad/patches applied) if it moved by 1/256 or more —
    main.asm fgt_engine_send's rule;
  * a surface loop (tyre_squeal ...): every SURFACE_PERIOD frames, on a
    frame the engine does not use;
  * events: any frame.

It writes review wavs (16 kHz mono) and assets/fgt_audio/review/
metrics_sfx.txt with: each effect's length, peak and RMS; for every third
rev step of the engine voice the measured firing frequency against the car's
curve, and the smallest / largest 25 ms RMS while the step is held (the
note's continuity); the same for a sweep idle -> redline -> idle; engine
drop-outs when events and a surface loop compete for the two channels; and
the peak of a race song with the engine and events on top. (Every family and
variant is rendered by tools/fgt/engine_review.py.)

numpy + the standard library only.  Nothing here is needed by the build.
"""
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fgt"))
import engine_voices as EV  # noqa: E402
PROJECT = ROOT / "assets" / "fgt_audio" / "fgt.terrificaudio"
REVIEW = ROOT / "assets" / "fgt_audio" / "review"
RATE = 32000
FPS = 60.0988
ENGINE_CAR = "BISON V8"
SET_SFX_PITCH, CHAN9 = 24, 0x40         # the engine lands on sfx channel 9 (the driver's first choice)
SURFACE_PERIOD = 10

ONE_SHOTS = ["count_beep", "count_go", "lap_chime", "final_lap", "wall_hit", "car_contact",
             "gear_shift", "purchase", "menu_select", "menu_back", "menu_deny", "menu_move",
             "credit_tick", "tyre_squeal", "kerb_rumble", "offroad_rumble", "splash", "cone_bonk"]


def db(x):
    return 20.0 * np.log10(max(float(x), 1e-9) / 32768.0)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


def envelope(m, win):
    n = len(m) // win
    return np.sqrt(np.mean(np.square(m[: n * win].reshape(n, win)), axis=1))


def protocol(frames, step_at, events=(), surface=None):
    """Queue script for `frames` frames.  step_at(frame) -> engine step or
    None; events = [(frame, name)]; surface = (name, first, last)."""
    by_frame = {}
    for f, name in events:
        by_frame.setdefault(f, []).append(name)
    curve = EV.curve(ENGINE_CAR)
    lines, surface_due, sent = [f"0 {EV.sfx_name(EV.CAR_VOICES[ENGINE_CAR]['family'], '')}"], False, 0
    for f in range(1, frames):
        taken = False                       # the CPU-side queue holds one effect
        for name in by_frame.get(f, []):
            lines.append(f"{f} {name}")
            taken = True
        if surface and surface[1] <= f < surface[2] and (f - surface[1]) % SURFACE_PERIOD == 0:
            surface_due = True
        if surface_due and not taken:
            lines.append(f"{f} {surface[0]}")
            surface_due, taken = False, True
        step = step_at(f)
        if step is not None and not taken:  # the slot is the engine's only if free
            w = curve[step]
            if sent == 0 or abs(w - sent) >= sent >> 8:
                lines.append(f"{f} cmd {SET_SFX_PITCH} {w & 255} {(w >> 8) | CHAN9}")
                sent = w
    return "\n".join(lines) + "\n"


class Renderer:
    def __init__(self, binary, tmp):
        self.binary, self.tmp, self.n = binary, tmp, 0

    def __call__(self, song, seconds, script):
        self.n += 1
        s = self.tmp / f"s{self.n}.txt"
        w = self.tmp / f"s{self.n}.wav"
        s.write_text(script)
        r = subprocess.run([str(self.binary), "render", str(PROJECT), song, f"{seconds:.3f}",
                            str(w), "--script", str(s)], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"fgt-render failed: {r.stderr}")
        with wave.open(str(w)) as f:
            d = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2")
        return d.reshape(-1, 2).astype(np.float64)


def save(name, st):
    m = st.mean(axis=1)
    spec = np.fft.rfft(m)
    keep = len(m) // 4 + 1
    half = np.fft.irfft(spec[:keep], (keep - 1) * 2) * 0.5
    pcm = np.clip(np.round(half), -32768, 32767).astype("<i2")
    REVIEW.mkdir(parents=True, exist_ok=True)
    p = REVIEW / f"{name}.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(pcm.tobytes())
    return f"{p.name} ({p.stat().st_size} B)"


def firing_hz(m, expect):
    """Firing rate from the waveform's own period: the autocorrelation peak
    nearest the intended period, taken over 70 ms windows (shorter than one
    grain) and medianed.  A long FFT would instead report multiples of the
    10 Hz re-queue rate, because every grain restarts the sample."""
    win = int(0.07 * RATE)
    found = []
    for a in range(0, len(m) - win, win):
        seg = m[a:a + win] - np.mean(m[a:a + win])
        lo, hi = int(RATE / (expect * 1.12)), int(RATE / (expect / 1.12))
        ac = np.array([np.dot(seg[:-lag], seg[lag:]) / (win - lag) for lag in range(lo, hi + 1)])
        i = int(np.argmax(ac))
        if 0 < i < len(ac) - 1:             # parabolic refinement
            y0, y1, y2 = ac[i - 1], ac[i], ac[i + 1]
            i = i + 0.5 * (y0 - y2) / (y0 - 2.0 * y1 + y2)
        found.append(RATE / (lo + i))
    return float(np.median(found))


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        render = Renderer(Path(sys.argv[1]), Path(tmp))

        out.append("== one-shots and surface grains, alone over the blank song")
        parts = []
        for name in ONE_SHOTS:
            st = render("blank", 1.6, f"6 {name}\n")
            m = st.mean(axis=1)
            e = envelope(m, RATE // 500)
            on = np.where(e > 33.0)[0]
            length = (on[-1] - on[0] + 1) * 2 if len(on) else 0
            out.append(f"   {name:15s} {length:4d} ms  peak {db(np.max(np.abs(st))):6.1f} dBFS  "
                       f"RMS while sounding {db(rms(m[on[0] * 64:(on[-1] + 1) * 64])):6.1f}")
            parts.append(st[:int(1.0 * RATE)])
        out.append(f"   review: {save('sfx_one_shots', np.concatenate(parts))}")

        out.append(f"== the engine voice ({ENGINE_CAR}, stock): every third rev step held 1.5 s")
        worst = 0.0
        curve = EV.curve(ENGINE_CAR)
        for k in range(0, 24, 3):
            st = render("blank", 1.8, protocol(90, lambda f, k=k: k))
            m = st.mean(axis=1)[int(0.3 * RATE):int(1.4 * RATE)]
            want = curve[k] * EV.FIRING_AT_UNITY / 4096.0
            got = firing_hz(m, want)
            e = envelope(m, RATE // 40)
            cents = 1200.0 * np.log2(got / want)
            worst = max(worst, abs(cents))
            out.append(f"   step {k:2d}: firing {got:6.1f} Hz (curve {want:6.1f}, {cents:+5.1f} cents), "
                       f"RMS {db(rms(m)):6.1f} dBFS, peak {db(np.max(np.abs(st))):6.1f}, "
                       f"25 ms RMS min/max {db(e.min()):6.1f} / {db(e.max()):6.1f}")
        out.append(f"   largest pitch error {worst:.1f} cents")

        out.append("== engine sweep idle -> redline -> idle, one step every 12 frames")
        ramp = list(range(24)) + list(range(23, -1, -1))
        frames = len(ramp) * 12
        st = render("blank", frames / FPS + 0.5, protocol(frames, lambda f: ramp[min(f // 12, 47)]))
        m = st.mean(axis=1)[int(0.2 * RATE):int(frames / FPS * RATE)]
        e = envelope(m, RATE // 40)
        out.append(f"   {len(m) / RATE:.1f} s: RMS {db(rms(m)):6.1f} dBFS, peak {db(np.max(np.abs(st))):6.1f}, "
                   f"25 ms RMS min/max {db(e.min()):6.1f} / {db(e.max()):6.1f}, "
                   f"windows below -45 dBFS: {int(np.sum(e < 184.0))}")
        out.append(f"   review: {save('sfx_engine_sweep', st)}")

        out.append("== contention: the engine at step 10, tyre_squeal 1.0-3.0 s, events on top")
        ev = [(90, "gear_shift"), (120, "wall_hit"), (150, "car_contact"), (200, "lap_chime"),
              (215, "wall_hit")]
        frames = 300
        ref = render("blank", 5.2, protocol(frames, lambda f: 10)).mean(axis=1)
        st = render("blank", 5.2, protocol(frames, lambda f: 10, ev, ("tyre_squeal", 60, 180)))
        m = st.mean(axis=1)
        # the engine's own band: its firing line +-20 Hz at step 10
        f10 = EV.curve(ENGINE_CAR)[10] * EV.FIRING_AT_UNITY / 4096.0
        def band(x):
            spec = np.fft.rfft(x)
            f = np.fft.rfftfreq(len(x), 1.0 / RATE)
            spec[(f < f10 - 20.0) | (f > f10 + 20.0)] = 0.0
            return np.fft.irfft(spec, len(x))
        eb, er = envelope(band(m), RATE // 20), envelope(band(ref), RATE // 20)
        gone = (eb < 0.25 * np.median(er))[6:-6]
        run_len = longest = 0
        for g in gone:
            run_len = run_len + 1 if g else 0
            longest = max(longest, run_len)
        out.append(f"   engine band ({f10 - 20:.0f}-{f10 + 20:.0f} Hz) below a quarter of its usual level in "
                   f"{int(gone.sum())} of {len(gone)} 50 ms windows; longest drop-out {longest * 50} ms")
        out.append(f"   peak {db(np.max(np.abs(st))):6.1f} dBFS, clipped samples "
                   f"{int(np.sum(np.abs(st) >= 32767))}")
        # did each event sound?  energy above 1.5 kHz in the 200 ms after it,
        # against the same stretch of the engine-only reference
        def high(x):
            spec = np.fft.rfft(x)
            spec[:int(1500.0 * len(x) / RATE)] = 0.0
            return rms(np.fft.irfft(spec, len(x)))
        for f, name in ev:
            a = int((f / FPS + 0.01) * RATE)
            seg, rseg = m[a:a + RATE // 5], ref[a:a + RATE // 5]
            out.append(f"   {name:12s} at frame {f}: >1.5 kHz energy {db(high(seg)) - db(high(rseg)):+5.1f} dB "
                       f"over the engine alone")
        out.append(f"   review: {save('sfx_race_contention', st)}")

        for song in ("race_a", "race_e", "race_f"):
            out.append(f"== {song} with the engine sweeping and events (what a race sounds like)")
            frames = 1500
            ramp2 = lambda f: int(11.5 + 11.5 * np.sin(f / 95.0))
            ev = [(240, "gear_shift"), (420, "wall_hit"), (600, "lap_chime"), (780, "gear_shift"),
                  (960, "car_contact"), (1140, "final_lap")]
            st = render(song, 25.0, protocol(frames, ramp2, ev, ("tyre_squeal", 300, 400)))
            music = render(song, 25.0, "")
            m = st.mean(axis=1)
            out.append(f"   with effects: peak {db(np.max(np.abs(st))):6.1f} dBFS, clipped samples "
                       f"{int(np.sum(np.abs(st) >= 32767))}, RMS {db(rms(m)):6.1f}; music alone: peak "
                       f"{db(np.max(np.abs(music))):6.1f}, RMS {db(rms(music.mean(axis=1))):6.1f}")
            out.append(f"   review: {save(song + '_with_engine', st)}")

    text = "\n".join(out) + "\n"
    print(text, end="")
    (REVIEW / "metrics_sfx.txt").write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
