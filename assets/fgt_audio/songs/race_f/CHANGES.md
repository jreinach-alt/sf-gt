# race_f (SAKURA RING): the J-pop race song, and its two stings

Bank: `race_f` + `win_race_f` + `lose_race_f`, all 44 race effects.

This replaces the first `race_f` (175 BPM, B flat major, the hook on B♭ C D F G). It is a new
composition, written for the owner's request that SAKURA RING's music sound more like Japanese
pop and carry the gestures racing and drifting music is known for. Every note is original; no
melody, riff, bass line or progression-with-melody of any existing piece is used.

A PREVIEW for the owner's ear: nobody has listened to it. Everything said about it here is a
measurement, or what the writing is meant to do.

## The song

176 BPM, G major; the last chorus is a whole tone up, in A major. A 4-bar intro, then a 60-bar
loop (82.1 s).

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 | 0:00 | the riff with the band's hits, then the full groove |
| R, the riff | 4 | 0:05 | trumpet stabs in 3+3+2 over C – D – Bm – Em (IV – V – iii – vi), four-on-the-floor, octave bass |
| A, verse | 8 | 0:11 | the singer low, over G – D/F♯ – Em – Bm – C – G/B – Am – D; the bell figure |
| B, pre-chorus | 8 | 0:22 | long notes climbing a ninth; E9 (V of ii) in bar 4; snare build, noise riser, a gap for the pick-up |
| C, chorus | 16 | 0:33 | the hook over IV – V – iii – vi; G9 (V of IV) in bar 8, B9 (V of vi) in bar 11 |
| D, quiet chorus and build | 4 + 4 | 0:55, 1:00 | the hook on the horn with the band dropped out; then Am – Bm – C D – E9 |
| C', last chorus | 16 | 1:06 | the chorus in A major; its last bar is G9, which turns back to the riff's C |
| (loop) | | 1:28 | back to R |

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/` (no stored
sample was edited, trimmed, re-pitched or re-encoded); the two `.wav` entries are the game's own
effect samples, defined exactly as the effects define them, so the bank stores them once.

| voice | file | bytes | used for |
|---|---|---|---|
| saxophone | `saxophone.brr` | 1,451 | the singer (verse, pre-chorus, choruses); the harmony line; the win's lead |
| French horn | `french_horn.brr` | 974 | the quiet chorus; the lose's lead |
| trumpet | `trumpet.brr` | 2,171 | the riff and its answers in the chorus; the win's harmony |
| violin | `violin.brr` | 1,172 | the strings (pre-chorus climb, chorus line, the build); the lose's pad |
| slap bass | `slap_bass.brr` | 1,001 | the bass; the win's bass |
| upright bass | `upright_bass.brr` | 902 | the quiet chorus's bass; the lose's bass |
| electric-piano chords | `chord_maj7.brr`, `chord_m7.brr`, `chord_m7b5.brr` | 3,318 | every chord, in the song and in both stings |
| tubular bell | `tubular_bell.brr` | 3,107 | the bell figure; the lose's bell |
| kick, snare, closed hat, crash | `kick.brr`, `snare.brr`, `closed_hat.brr`, `crash_cymbal.brr` | 12,476 | the drums (the ghost hats are the closed hat under a lower gain; the open hat and the riser are the S-DSP's noise generator, played on the crash's entry) |
| the game's tom and clap | `../../samples/tom.wav`, `clap.wav` | 0 (resident with the effects) | fills; claps on two and four (channel H) |

## The stings

`mml/win_race_f.mml` and `mml/lose_race_f.mml` keep the notes, rhythm, length, tempo, echo and
levels of the swap's `win` and `lose`, channel for channel. Because this bank now holds the swap's
own voices for them, the voicing is the swap's too:

- **win**: saxophone lead, trumpet harmony, slap bass, the chord samples, library kick, snare and
  crash. One voice differs from the swap: the fill's toms are the game's own tom. Rendered
  against the swap's `win`: RMS equal to 0.0 dB, the 125 Hz octave +0.5 dB, every other octave
  within 0.1 dB.
- **lose**: French horn lead, tubular bell, upright bass, the chord samples, the violin pad: the
  swap's `lose` voice for voice. Rendered against it: equal in every octave band to 0.0 dB.

## The bank

    song         common      song    echo     free
    race_f        43285      3830   10240     3853
    win_race_f    43285       276   12288     5359
    lose_race_f    43285       126   16384     1413

(free = 65,536 - driver 4,328 - common - song - echo; the least allowed is 512.) The song's data
is 3,830 B against the first song's 1,520 B: it is 64 bars written through, not a 40-bar loop of
repeats, so it takes about 5 more frames to load at the menus' slice.

## Channels

A the singer; B bass; C kick and toms (and the snare in the verse and pre-chorus); D hats, the
snare of the four-on-the-floor sections, cymbals, the noise riser; E chords; F the riff, the bell
figure, the strings. G (a second trumpet 14 cents sharp on the riff, a harmony line under the
chorus) and H (claps) are ducked by sound effects, so nothing structural is on them: with G and H
removed the loop's level falls 0.1 dB.

## The win sting, a notch softer (2026-12-23)

The owner asked, before the game went public, whether any music was too
shrill for a typical listener (`docs/fgt/soft_leads.md`). This bank's win
sting was among the brightest audio in the game. Its saxophone lead sat
3 dB over everything else in it, and the long last chord ended with the
saxophone and the brass held at full level after the bass and the chords had
died away. Two changes; the notes are as they were:

- the lead `V118` -> `V80`, and trumpet `V100` -> `V75`;
- the held notes now fade (sustain rate 16 on the lead and the brass, as
  the bass already does) where they used to hold flat.

The race song is unchanged (it plays under the engines, and the owner
approved it by ear). Measured by `tools/fgt/audio_brightness.py`: the
sting's 2-5 kHz share 25.8 % -> 11.7 %, sharpness (median / brightest 2 s, acum)
1.68 / 1.94 -> 1.45 / 1.55. The sting now plays at about the race song's level and is no
brighter than it.
