#!/usr/bin/env python3
"""opening_check.py - measure the opening's track, and build the hand-over the owner hears.

    opening_check.py handover OPENING.wav TITLE_RENDER.wav OUT.wav     the title song from beat 118 at the console's level
    opening_check.py measure OPENING.wav TITLE_RENDER.wav [MUSIC.wav FX.wav]

TITLE_RENDER is `fgt-render render <bank project> title 21 out.wav` (32 kHz). Needs scipy, mosqito, ffmpeg.
"""
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../tools/fgt"))
SR, BEAT = 44100, 60 / 172
NAMES = "C C# D Eb E F F# G Ab A Bb B".split()


def load(p):
    sr, x = wavfile.read(p)
    x = x.astype(float) / 32768
    return resample_poly(x, 441, 320, axis=0) if sr == 32000 else x


def onset(x):
    """the first sample above -50 dBFS, s."""
    return np.argmax(np.abs(x).max(1) > 10 ** (-50 / 20)) / SR


def mix(op, ti, tail=15.0):
    """the title's first drum on beat 118: a renderer's lead-in is not the song's."""
    t0 = 118 * BEAT - onset(ti)
    out = np.zeros((int((126 * BEAT + tail) * SR), 2))
    out[:len(op)] += op
    i = int(round(t0 * SR))
    y = ti[:len(out) - i].copy()
    k = int(1.5 * SR)
    y[-k:] *= np.linspace(1, 0, k)[:, None]
    out[i:i + len(y)] += y
    return out


def write(p, x):
    assert np.abs(x).max() < 1, "clips"
    wavfile.write(p, SR, np.round(x * 32767).astype(np.int16))


def loud(x):
    with tempfile.TemporaryDirectory() as d:
        write(d + "/a.wav", x)
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", d + "/a.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(\S+) LUFS", r)[-1]), float(re.findall(r"Peak:\s+(\S+) dBFS", r)[-1])


def chroma(x, lo=120, hi=1100):
    """power by pitch class, spectral peaks only; lo is above the kick's sweep."""
    x = x.mean(1) * np.hanning(len(x))
    p = np.abs(np.fft.rfft(x, max(len(x), SR * 2))) ** 2
    f = np.fft.rfftfreq(max(len(x), SR * 2), 1 / SR)
    w = np.convolve(p, np.ones(41) / 41, 'same')
    m = (f > lo) & (f < hi) & (p > 3 * w)
    k = np.round(12 * np.log2(f[m] / 261.626)).astype(int) % 12
    c = np.bincount(k, p[m] / f[m], 12)
    return c / max(c.sum(), 1e-20)


def b(x, a, z):
    return x[int(a * BEAT * SR):int(z * BEAT * SR)]


def measure(op, ti, stems):
    import audio_brightness as A
    I, tp = loud(op)
    print(f"track: {len(op) / SR:.3f} s ({126 * BEAT:.3f} wanted), {I} LUFS, true peak {tp} dBFS, last 50 ms {20 * np.log10(np.abs(op[-2205:]).max() + 1e-9):.0f} dBFS")
    print("title: %s LUFS, true peak %s" % loud(ti))
    m = resample_poly(op.mean(1), 320, 441)
    s, r = A.spectrum_metrics(m), A.sharpness(m)
    print(f"2-5 kHz {100 * s['presence']:.1f} %  acum p50 {r['acum_p50']:.2f} p90 {r['acum_p90']:.2f} max {r['acum_max']:.2f}")
    y = resample_poly(m, 3, 2)
    y *= 20e-6 * 10 ** (A.SPL / 20) / np.sqrt(np.mean(y ** 2))
    w, rows = 96000, []
    for i in range(0, len(y) - w, w // 2):
        g = y[i:i + w]
        lv = 20 * np.log10(np.sqrt(np.mean(g ** 2)) / 20e-6)
        q = A.spectrum_metrics(m[i * 2 // 3:(i + w) * 2 // 3])["presence"]
        rows.append((float(A.sharpness_din_st(g, 48000, weighting="din")), i / 48000 / BEAT, lv, q))
    print("sharpest 2 s windows (acum, beat, dB SPL, 2-5 kHz):", [(round(p, 2), round(q, 1), round(v), f"{100 * z:.0f}%") for p, q, v, z in sorted(rows, reverse=True)[:5]])
    print("most 2-5 kHz:", [(f"{100 * z:.0f}%", round(q, 1), round(v), round(p, 2)) for p, q, v, z in sorted(rows, key=lambda r: -r[3])[:4]])
    ho = mix(op, ti)
    print(" beats       LUFS   music-fx dB (all / 500-2000 Hz)   strongest pitch classes")
    for a, z, n in ((0, 4, "roll"), (4, 10, "card"), (10, 18, "rim"), (18, 26, "ignition"), (26, 34, "grid"), (34, 42, "launch"), (42, 46, "Em"), (46, 50, "C"), (50, 54, "G"), (54, 58, "D"), (58, 62, "tunnel"),
                    (62, 66, "C"), (66, 70, "G"), (70, 74, "D jump"), (74, 78, "Em"), (78, 82, "C"), (82, 86, "D"), (86, 90, "dam"), (90, 94, "D7"), (94, 98, "Gm"), (98, 102, "Eb"), (102, 106, "Bb"), (106, 110, "F"),
                    (110, 112, "Ab"), (112, 114, "Bb"), (114, 118, "G"), (118, 119, "tail"), (119, 122, "tail"), (122, 126, "tail")):
        x, t = b(op, a, z), ""
        if stems:
            t = "/".join(f"{10 * np.log10(np.mean(q(b(stems[0], a, z)) ** 2) / np.mean(q(b(stems[1], a, z)) ** 2) + 1e-9):5.1f}" for q in (lambda v: v, lambda v: A_bp(v)))
        c = chroma(b(stems[0], a, z) if stems else x)
        L = loud(np.tile(x, (4, 1)))[0]
        L2 = f"  with title {loud(np.tile(b(ho, a, z), (4, 1)))[0]}" if z > 118 else ""
        print(f" {a:3d}-{z:3d} {n:9s}{L:6.1f}  {t:14s} " + " ".join(f"{NAMES[i]}{100 * c[i]:.0f}" for i in np.argsort(-c)[:5]) + L2)
    for a in range(126, 134, 4):
        c = chroma(b(ho, a, a + 4))
        print(f" {a}-{a + 4} title alone {loud(b(np.tile(b(ho, a, a + 4), (4, 1)), 0, 16))[0]}", " ".join(f"{NAMES[i]}{100 * c[i]:.0f}" for i in np.argsort(-c)[:5]))
    # onsets: how far the attacks fall from the sixteenth grid
    q = stems[0] if stems else op
    h = 88                                                                        # 2 ms
    e = 10 * np.log10(np.add.reduceat((q ** 2).sum(1), np.arange(0, len(q), h)) / h + 1e-7)
    d = e[4:] - e[:-4]
    pk = [i for i in range(25, len(d) - 25) if d[i] == d[i - 25:i + 26].max() and d[i] > 9]
    g = np.array([(i + 2) * h / SR / BEAT * 4 for i in pk])
    o = (g - np.round(g)) * BEAT / 4 * 1000
    print(f"attacks: {len(o)}; from the sixteenth grid: median {np.median(o):.1f} ms, 90 % within {np.percentile(np.abs(o - np.median(o)), 90):.1f} ms of it")


def A_bp(v):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [500 / (SR / 2), 2000 / (SR / 2)], "band", output="sos"), v, axis=0)


if __name__ == "__main__":
    op, ti = load(sys.argv[2]), load(sys.argv[3])
    if sys.argv[1] == "handover":
        write(sys.argv[4], mix(op, ti))
    else:
        measure(op, ti, [load(p) for p in sys.argv[4:6]] if len(sys.argv) > 5 else None)
