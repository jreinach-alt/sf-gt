# Softer leads: is any of GT's music too shrill? (2026-12-23)

The owner was getting close to making SUPERFORGE GT public and asked whether
any of its music would sound shrill to a typical listener. The title and the garage/menu themes mattered most. This page holds what was
measured, what changed and what was left alone.

## How it was measured

Every song was rendered by `fgt-render` (`tools/fgt/audio_render`: the real
driver on TAD's S-SMP/S-DSP core, 32 kHz stereo, what the console plays),
the whole mix and each channel alone, from the banks the game ships
(`tools/fgt/audio_banks.py`). `tools/fgt/audio_brightness.py` measured:

- **the share of the power between 2 and 5 kHz.** The ear canal resonates
  there, so it is the most sensitive band and the one that makes a mix
  harsh and tiring. Measured over the song and per 250 ms frame;
- **sharpness, DIN 45692, in acum**, of 2 s windows, every track at the same
  70 dB SPL. 1 acum is a 1 kHz narrow-band noise at 60 dB; pink noise is
  2.0 and white noise 2.6.

No published "too harsh" threshold for music was found, so the yardstick is
classic SNES music measured the same way: five tracks from three
first-party games of 1990-91 (two from a racing game, one from an action
game, two from a platformer), rendered outside this repository. These are
measurements only, and no audio from them is used. They range 0-7 % in 2-5 kHz and 0.6-1.6 acum.
The brightest was one of the racing game's tracks (called "the racing
reference" below), at 7.0 % and 1.62 acum.

## What was found (before)

| | 2-5 kHz | acum, median / 90th pct / max |
|---|---|---|
| title | 3.3 % | 1.44 / 1.48 / 1.56 |
| garage | 6.3 % | 1.59 / 1.73 / 1.79 |
| results | 10.7 % | 1.57 / 1.67 / 1.69 |
| race_a, race_c, race_f | 10.5-11.2 % | 1.48-1.52 / 1.61-1.62 / 1.63-1.74 |
| win sting, race_a / _c / _d / _f banks | 19-28 % | 1.65-1.71 / 1.81-1.91 / 1.86-1.96 |
| the six new circuits' songs, race_b, race_e | 1.8-3.9 % | 1.33-1.49 |

The cause was the same in every bright song: the lead, not the drums. Two
of the swap's voices are the library's saxophone and clarinet re-pitched
straight up to 500 Hz (2.27x and 2.14x), and the formant went up with
them. At G5, 47 % of the swap's saxophone tone is in 2-5 kHz, and 32 % of
its clarinet. The title's saxophone (`lib_sax.wav`, the same instrument
with its formant kept) has 13 %. The trumpet was the next brightest.

## What changed

The owner's direction: the racing reference plays over engines and effects, so its
brightness is useful there. The garage plays with nothing over it, and it
"should lean more towards elevator music characteristics than brightness
above buzzy SFX".

- **garage**: the title's saxophone, plus a clarinet played softly
  (`lib_clarinet.wav`: the swap's straight re-pitch, then a 1.2 kHz low-pass
  at the stored pitch), with each part back at its old level and the hook
  and harmony about 1 dB further back (`songs/garage/CHANGES.md`);
- **results**: the title's saxophone, back at its old level
  (`songs/results/CHANGES.md`);
- **the win stings of race_a, race_c, race_d and race_f**: the lead and
  the brass turned down, and their held last notes now fade like the bass
  instead of holding flat (each bank's `CHANGES.md`). Those race banks
  have too little audio RAM for a new voice (race_a's `lose` has 774 B
  free).

The notes are unchanged everywhere. Left alone: the race songs (they play
under the engines and the owner approved them by ear), the title, and
everything else.

## After

| | 2-5 kHz | acum, median / 90th pct / max |
|---|---|---|
| garage | 6.3 -> **1.8 %** | 1.59 / 1.73 / 1.79 -> **1.38 / 1.49 / 1.78** |
| results | 10.7 -> **4.0 %** | 1.57 / 1.67 / 1.69 -> **1.41 / 1.44 / 1.45** |
| win_race_a, win_race_f | 25.8 -> **11.8 %** | 1.68 / 1.89 / 1.94 -> **1.45 / 1.53 / 1.55** |
| win_race_c | 19.2 -> **6.3 %** | 1.65 / 1.81 / 1.86 -> **1.29 / 1.43 / 1.47** |
| win_race_d | 28.0 -> **12.8 %** | 1.71 / 1.91 / 1.96 -> **1.58 / 1.60 / 1.60** |

The garage is now darker than the title (3.3 %, 1.44). Its brightest 2 s
(1.78) is the breakdown: four bars of break-beat, bass and guitar scratch
with no lead, 3 dB under the rest of the song. The stings now play at about
their race song's level (-22.4 dBFS against -21.8) and are no brighter than
it. Every other song and sting measures as before.

Audio RAM: the menu bank's common data is 1,062 B smaller (garage free
4,720 -> 5,782 B). The race banks are unchanged. The export is 517 B smaller
in ROM. ROM size and mapping are unchanged.

## Caveats

- Five excerpts from three games is a small yardstick.
- The renders are the console's digital output. The analog output and a
  TV's speakers change the top end, in either direction.
- The best final check is a listener comparing the
  garage before and after.
