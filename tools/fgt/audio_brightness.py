#!/usr/bin/env python3
"""How bright (shrill) SUPERFORGE GT's music is, against classic SNES music.

    python3 tools/fgt/audio_brightness.py OUT.json WAVDIR REFDIR

WAVDIR holds fgt-render renders (tools/fgt/audio_render): <song>_st.wav, the
whole mix, and <song>_ch0..7.wav, each channel alone (--mask). REFDIR holds
renders of classic SNES tracks (kept outside the repository: the
measurements are the yardstick, the audio is never used). Measured, per song:

* the share of the power in 2-5 kHz (the ear canal's resonance, where
  harshness lives), over the song and per 250 ms frame (median, 95th
  percentile, the brightest frame and when it is);
* 1/3-octave levels, each relative to the song's total;
* DIN 45692 sharpness (acum) of 2 s windows, every song at the same 70 dB SPL
  (1 acum: a 1 kHz narrow-band noise at 60 dB; pink noise is 2.0);
* per channel: its own 2-5 kHz share and its part of the mix's 2-5 kHz power.

A review tool, not a build step: it needs numpy, scipy and mosqito (pip),
which the build does not. Used for docs/fgt/soft_leads.md.
"""
import json, sys, wave, glob, os
import numpy as np
from scipy.signal import welch, resample_poly, stft
from mosqito import sharpness_din_st

S = None
REFDIR = None
def refs(refdir):
    """{label: path}: every .wav in REFDIR, labelled by its file name. The
    references are renders of classic SNES tracks kept OUTSIDE this
    repository (measurements only; no audio of theirs is used)."""
    return {os.path.splitext(os.path.basename(p))[0]: p for p in sorted(glob.glob(os.path.join(refdir, '*.wav')))}


BANDS = {'low': (20, 250), 'body': (250, 2000), 'presence': (2000, 5000), 'air': (5000, 15500)}
FS = 32000
SPL = 70.0          # every track judged at the same listening level


def load(p):
    with wave.open(p) as w:
        fs, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
        d = np.frombuffer(w.readframes(n), dtype='<i2').astype(np.float64) / 32768
    d = d.reshape(-1, ch).mean(axis=1)
    if fs == 48000:
        d = resample_poly(d, 2, 3)
    return d


def bandpow(f, p, lo, hi):
    m = (f >= lo) & (f < hi)
    return float(np.sum(p[m]))


def spectrum_metrics(x):
    f, p = welch(x, FS, nperseg=4096)
    tot = bandpow(f, p, 20, 15500)
    out = {k: bandpow(f, p, *v) / tot for k, v in BANDS.items()} if tot > 0 else {}
    if tot > 0:
        out['presence_vs_body_db'] = 10 * np.log10(max(out['presence'], 1e-12) / max(out['body'], 1e-12))
        out['centroid_hz'] = float(np.sum(f * p) / np.sum(p))
        out['rms_dbfs'] = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
        # 1/3-octave levels relative to total, for the balance curve
        centres = 1000 * 2.0 ** (np.arange(-16, 12) / 3)       # 25 Hz .. 12.7 kHz
        thirds = []
        for c in centres:
            thirds.append(10 * np.log10(bandpow(f, p, c / 2 ** (1 / 6), c * 2 ** (1 / 6)) / tot + 1e-15))
        out['thirds_centres'] = centres.tolist()
        out['thirds_db'] = thirds
    return out


def frame_metrics(x):
    """Moment-to-moment: 250 ms frames. The worst moments, not the average."""
    f, t, Z = stft(x, FS, nperseg=8000, noverlap=0)
    P = np.abs(Z) ** 2
    tot = P[(f >= 20) & (f < 15500)].sum(axis=0)
    pres = P[(f >= 2000) & (f < 5000)].sum(axis=0)
    lvl = 10 * np.log10(tot + 1e-15)
    loud = lvl > lvl.max() - 15                   # frames that actually carry music
    share = pres[loud] / tot[loud]
    i = np.argmax(np.where(loud, pres / (tot + 1e-15), 0))
    # presence-band level relative to the track's long-term level
    pres_rel = 10 * np.log10(pres + 1e-15) - 10 * np.log10(tot.mean() + 1e-15)
    return {'presence_share_p50': float(np.median(share)), 'presence_share_p95': float(np.percentile(share, 95)),
            'worst_time_s': float(t[i]), 'worst_share': float(pres[i] / tot[i]),
            'presence_peak_rel_db': float(np.percentile(pres_rel[loud], 99))}


def sharpness(x):
    """DIN 45692 sharpness (acum) of 2 s windows at SPL dB; median and 90th pct."""
    y = resample_poly(x, 3, 2)          # 48 kHz for the loudness model
    fs = 48000
    rms = np.sqrt(np.mean(y ** 2))
    y = y / rms * 20e-6 * 10 ** (SPL / 20)
    win = 2 * fs
    starts = range(0, max(1, len(y) - win), win)
    vals = []
    for s in starts:
        seg = y[s:s + win]
        if np.sqrt(np.mean(seg ** 2)) < 20e-6 * 10 ** ((SPL - 15) / 20):
            continue                     # skip near-silence
        vals.append(float(sharpness_din_st(seg, fs, weighting='din')))
    whole = float(sharpness_din_st(y[: min(len(y), 60 * fs)], fs, weighting='din'))
    return {'acum_whole': whole, 'acum_p50': float(np.median(vals)), 'acum_p90': float(np.percentile(vals, 90)),
            'acum_max': float(np.max(vals))}


def analyse(p, sharp=True):
    x = load(p)
    r = spectrum_metrics(x)
    if not r:
        return None
    r.update(frame_metrics(x))
    if sharp:
        r.update(sharpness(x))
    return r


def main():
    global S, REFDIR
    S, REFDIR = sys.argv[2], sys.argv[3]
    out = {'refs': {}, 'songs': {}, 'noise': {}}
    rng = np.random.default_rng(1)
    w = rng.standard_normal(FS * 10)
    pink = np.fft.irfft(np.fft.rfft(w) / np.sqrt(np.maximum(np.fft.rfftfreq(len(w), 1 / FS), 20)))
    for name, sig in (('white noise', w / 4), ('pink noise', pink / np.abs(pink).max() / 2)):
        out['noise'][name] = sharpness(sig)
        out['noise'][name].update(spectrum_metrics(sig))
    for name, path in refs(REFDIR).items():
        out['refs'][name] = analyse(path)
        print('ref', name, round(out['refs'][name]['presence'] * 100, 1), round(out['refs'][name]['acum_p50'], 2), flush=True)
    for st in sorted(glob.glob(S + '/*_st.wav')):
        song = os.path.basename(st)[:-7]
        r = analyse(st)
        r['channels'] = {}
        for c in range(8):
            cp = S + f'/{song}_ch{c}.wav'
            if os.path.exists(cp):
                x = load(cp)
                if np.sqrt(np.mean(x ** 2)) < 1e-5:
                    continue
                f, pp = welch(x, FS, nperseg=4096)
                tot = bandpow(f, pp, 20, 15500)
                r['channels']['ABCDEFGH'[c]] = {
                    'presence_pow': bandpow(f, pp, 2000, 5000), 'total_pow': tot,
                    'presence_share': bandpow(f, pp, 2000, 5000) / tot,
                    'centroid_hz': float(np.sum(f * pp) / np.sum(pp)),
                    'rms_dbfs': 20 * np.log10(np.sqrt(np.mean(x ** 2)))}
                # who carries the presence band at the song's brightest moment
                a = int(r['worst_time_s'] * FS)
                seg = x[max(0, a - 4000): a + 4000]
                if len(seg) > 1000:
                    f2, p2 = welch(seg, FS, nperseg=1024)
                    r['channels']['ABCDEFGH'[c]]['presence_at_worst'] = bandpow(f2, p2, 2000, 5000)
        sp = sum(v['presence_pow'] for v in r['channels'].values()) or 1
        for v in r['channels'].values():
            v['share_of_mix_presence'] = v['presence_pow'] / sp
        out['songs'][song] = r
        print(song, round(r['presence'] * 100, 1), round(r['acum_p50'], 2), round(r['acum_p90'], 2), flush=True)
    json.dump(out, open(sys.argv[1], 'w'), indent=1)


if __name__ == '__main__':
    main()
