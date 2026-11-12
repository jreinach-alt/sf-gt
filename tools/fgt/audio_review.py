#!/usr/bin/env python3
"""Render and MEASURE the SUPERFORGE GT audio project (review tool).

    python3 tools/fgt/audio_review.py <fgt-render binary> [song ...]

For every song (or the ones named) this renders, through the real driver in
TAD's emulator (tools/fgt/audio_render), the full mix in stereo and in mono,
each of the eight channels solo, and the six-channel mix that is left when
sound effects hold channels G and H.  It writes

    assets/fgt_audio/review/<song>.wav        16 kHz mono, one pass + seam
    assets/fgt_audio/review/metrics.txt       the numbers below

and prints, per song: peak and clipped-sample count, RMS, the loudest and
quietest second, the longest silence, per-channel RMS / peak / spectral
centroid / share of time sounding, the level lost without G+H, and -- for a
looping song -- how well the second pass of the loop matches the first
(correlation of the 50 ms RMS envelopes, and the level difference), which is
what "loops cleanly and the echo does not run away" means in numbers.

numpy + the standard library only.  Nothing here is needed by the build.
"""
import subprocess
from concurrent.futures import ThreadPoolExecutor
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "assets" / "fgt_audio" / "fgt.terrificaudio"
REVIEW = ROOT / "assets" / "fgt_audio" / "review"
RATE = 32000
CHANNELS = "ABCDEFGH"
MAX_REVIEW_SECONDS = 62.0          # 16 kHz mono 16-bit: under 2 MB per file


def run(binary, *args):
    r = subprocess.run([str(binary), *map(str, args)], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"fgt-render failed: {r.stderr}")
    return r.stdout


def load(path):
    with wave.open(str(path)) as w:
        d = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    return d.reshape(-1, 2).astype(np.float64)


def db(x):
    return 20.0 * np.log10(max(x, 1e-9) / 32768.0)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


def envelope(m, win):
    n = len(m) // win
    return np.sqrt(np.mean(np.square(m[: n * win].reshape(n, win)), axis=1))


def centroid(m):
    if rms(m) < 1.0:
        return 0.0
    spec = np.abs(np.fft.rfft(m * np.hanning(len(m))))
    f = np.fft.rfftfreq(len(m), 1.0 / RATE)
    return float(np.sum(f * spec) / np.sum(spec))


def to_16k_mono(st):
    m = st.mean(axis=1)
    spec = np.fft.rfft(m)
    keep = len(m) // 4 + 1                  # brick-wall at 8 kHz
    half = np.fft.irfft(spec[:keep], (keep - 1) * 2) * 0.5
    return np.clip(np.round(half), -32768, 32767).astype("<i2")


def write_review(name, st):
    REVIEW.mkdir(parents=True, exist_ok=True)
    pcm = to_16k_mono(st)
    parts = int(np.ceil(len(pcm) / (MAX_REVIEW_SECONDS * 16000)))
    size = int(np.ceil(len(pcm) / parts))
    out = []
    for i in range(parts):
        p = REVIEW / (f"{name}.wav" if parts == 1 else f"{name}_part{i + 1}.wav")
        with wave.open(str(p), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(16000)
            w.writeframes(pcm[i * size:(i + 1) * size].tobytes())
        out.append(f"{p.name} ({p.stat().st_size} B)")
    return ", ".join(out)


def parse_info(text):
    songs, common = {}, {}
    for line in text.splitlines():
        f = line.split()
        if f[0] == "song":
            d = {f[i]: f[i + 1] for i in range(2, 16, 2)}
            chans = [c.split(":")[1].split("/") for c in f[17:]]
            d["loop_tick"] = max(int(c[0]) for c in chans)
            d["ticks"] = max(int(c[1]) for c in chans)
            d["same_length"] = len({c[1] for c in chans}) == 1
            songs[f[1]] = d
        elif f[0] != "sfx":
            common[f[0]] = f[1]
    return common, songs


def review(binary, name, s, tmp, lines):
    tick = int(s["timer"]) * 0.000125
    total = s["ticks"] * tick
    looping = s["looping"] == "1"
    loop_len = (s["ticks"] - s["loop_tick"]) * tick if looping else 0.0
    seconds = total + loop_len + 1.5 if looping else total + 2.5

    # every render is its own emulator process; run them side by side
    jobs = {"st": (seconds, []), "mono": (min(seconds, 40.0), ["--mono"]),
            "six": (total + 1.0, ["--mask", "3f"])}
    for i, ch in enumerate(CHANNELS):
        jobs[ch] = (total + 1.0, ["--mask", f"{1 << i:02x}"])

    def job(tag):
        secs, extra = jobs[tag]
        p = tmp / f"{name}_{tag}.wav"
        run(binary, "render", PROJECT, name, f"{secs:.3f}", p, *extra)
        return tag, load(p)

    with ThreadPoolExecutor(max_workers=6) as pool:
        done = dict(pool.map(job, jobs))

    def render(tag, *_):
        return done[tag]

    st = render("st")
    mono = render("mono", "--mono")
    m = st.mean(axis=1)
    start = int(np.argmax(np.abs(m) > 64)) / RATE
    env1 = envelope(m, RATE)
    body = env1[int(start) + 1:int(start + total) - 1]
    quiet = envelope(m[int(start * RATE):int((start + total) * RATE)], RATE // 100)
    silent, run_len = 0, 0
    for v in quiet:
        run_len = run_len + 1 if v < 33.0 else 0        # below -60 dBFS
        silent = max(silent, run_len)
    lines.append(f"== {name}: {total:.2f} s, tick {tick * 1000:.3f} ms, "
                 f"{'loop ' + format(loop_len, '.2f') + ' s' if looping else 'one-shot'}, "
                 f"all channels same length: {s['same_length']}")
    lines.append(f"   ARAM: song {s['data']} B + echo {s['echo']} B, end {s['aram_end']}, "
                 f"free {s['free']} B")
    lines.append(f"   stereo: peak {db(np.max(np.abs(st))):6.1f} dBFS, clipped samples "
                 f"{int(np.sum(np.abs(st) >= 32767))}, RMS {db(rms(m[int(start * RATE):])):6.1f} dBFS; "
                 f"mono mode: peak {db(np.max(np.abs(mono))):6.1f}, RMS "
                 f"{db(rms(mono.mean(axis=1)[int(start * RATE):])):6.1f}")
    lines.append(f"   first sound at {start:.3f} s; per-second RMS {db(body.min()):6.1f} .. "
                 f"{db(body.max()):6.1f} dBFS; longest silence {silent * 10} ms")
    a, b = int(start * RATE), int((start + total) * RATE)
    for i, ch in enumerate(CHANNELS):
        solo = render(ch, "--mask", f"{1 << i:02x}").mean(axis=1)[a:b]
        if rms(solo) < 1.0:
            lines.append(f"   {ch}: silent")
            continue
        e = envelope(solo, RATE // 50)
        lines.append(f"   {ch}: RMS {db(rms(solo)):6.1f} dBFS, peak {db(np.max(np.abs(solo))):6.1f}, "
                     f"centroid {centroid(solo):5.0f} Hz, sounding "
                     f"{100.0 * np.mean(e > 33.0):3.0f}% of the time")
    six = render("six", "--mask", "3f").mean(axis=1)[a:b]
    lines.append(f"   without G+H (sound effects playing): RMS {db(rms(six)):6.1f} dBFS "
                 f"({db(rms(six)) - db(rms(m[a:b])):+.1f} dB)")
    if looping:
        w = RATE // 20
        p1 = envelope(m[int((start + s["loop_tick"] * tick) * RATE):][:int(loop_len * RATE)], w)
        p2 = envelope(m[int((start + total) * RATE):][:int(loop_len * RATE)], w)
        n = min(len(p1), len(p2)) - 2
        corr = float(np.corrcoef(p1[:n], p2[:n])[0, 1])
        lines.append(f"   loop: pass 2 vs pass 1 envelope correlation {corr:.4f}, level "
                     f"{db(rms(p2[:n])) - db(rms(p1[:n])):+.2f} dB")
        seam = m[int((start + total - 0.5) * RATE):int((start + total + 0.5) * RATE)]
        lines.append(f"   loop seam +-0.5 s: RMS {db(rms(seam)):6.1f} dBFS, peak "
                     f"{db(np.max(np.abs(seam))):6.1f}")
        keep = st[:int((start + total + 4.0) * RATE)]
    else:
        tail = m[int((start + total) * RATE):]
        lines.append(f"   after the last note: RMS {db(rms(tail[-RATE // 2:])):6.1f} dBFS at the end "
                     f"of the render")
        keep = st
    lines.append(f"   review: {write_review(name, keep)}")


def main() -> int:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    binary = Path(sys.argv[1])
    common, songs = parse_info(run(binary, "info", PROJECT))
    names = sys.argv[2:] or list(songs)
    lines = [f"common audio data {common['common_data_size']} B at ARAM {common['common_data_addr']} "
             f"(BRR {common['brr_bytes']} B, sound effects {common['sfx_bytes']} B, "
             f"pitch table {common['pitch_table_bytes']} B)"]
    with tempfile.TemporaryDirectory() as tmp:
        for name in names:
            review(binary, name, songs[name], Path(tmp), lines)
    text = "\n".join(lines) + "\n"
    print(text, end="")
    if len(sys.argv) == 2:
        REVIEW.mkdir(parents=True, exist_ok=True)
        (REVIEW / "metrics.txt").write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
