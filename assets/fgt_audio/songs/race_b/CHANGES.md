# race_b (NEON HARBOR): the dark synth-pop race song, and its two stings

Bank: `race_b` + `win_race_b` + `lose_race_b`, all 44 race effects.

This replaces the first `race_b` (116 BPM, E dorian, the electro-funk riff). It is a new
composition, "Halogen Quay", written for the owner's request for NEON HARBOR, the tight city street
circuit at night, in the manner of 1990s-era dark synth-pop. It was written from a genre-level
style guide only (devices, section lengths, an arrangement plan); the guide's source had no drums,
no sequenced bass, no synth layers and no effects, so that arrangement is this song's own. Every
note is original: no melody, hook, riff, bass line, drum pattern or progression-with-melody of any
existing piece is used. The lead, hook, riff, bass-ostinato and counter-line phrases are exported
as scale degrees and durations in `mml/*.melody.json`, for a melody similarity check.

**In the game from int29 (v0.13.0).** The owner listened to the preview (ROM `86cff7d6`) and chose
it on 2026-12-07, unchanged. A melody and riff similarity check against the style survey's
readable vocal openings and instrumental riffs flagged nothing.

## The song

135.1 BPM (tick 9.25 ms), straight sixteenths, F sharp natural minor. A 4-bar intro, then a 41-bar
loop (72.8 s).

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 | 0:00 | the bass alone for two bars, sixteenths on F sharp; kick and hats; the bell's two-note call and a snare fill |
| A | 8 | 0:07 | the hook: a bell cell on stacked fifths (C sharp up to G sharp, down to F sharp), no third in it, over an F sharp pedal; for two bars the bass alone drops to D and two of the hook's notes move a semitone with it |
| B | 8 | 0:21 | the chant: a French horn inside a fifth, entering off the beat, half of every phrase left empty, over B minor ↔ D (iv ↔ flat VI); the bell's call answers in its rests; the last bar on C sharp, thirdless |
| C | 9 | 0:36 | the lift: the horn an octave up in long notes over D – E – F♯ – F♯ – D – E – A – C♯, strings in fifths, open hats on every off-beat; the ninth bar holds C sharp (an 8-bar section stretched to 9) |
| D | 8 | 0:52 | the breakdown: bass, kick, a held pad and a bell arpeggio in eighths (the echo fills in the sixteenths); then eighth-note hats, two long horn notes and a snare build |
| E | 8 | 1:06 | everything: the bell and the horn trade 2-bar phrases over off-beat chords in fourths; the last bar sits on D (flat VI) |
| (loop) | | 1:20 | back to A: the hook, a crash, the bass unbroken |

No major V anywhere: the dominant is a bare C sharp fifth. The loop ends on the flat VI and falls
back to the tonic pedal; the bass sixteenths never stop, the only fill is the last half-bar's snare,
and the echo's tails run on over the jump.

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/` (no stored
sample was edited, trimmed, re-pitched or re-encoded, and no new or derived sample was made); the
`.wav` entry is the game's own effect sample, defined exactly as the effects define it, so the bank
stores it once.

| voice | file | bytes | used for |
|---|---|---|---|
| synth bass | `synth_bass.brr` | 731 | the sixteenth-note bass: three one-bar cells (the octave on every off-beat; with two pushes; with a root – fifth – octave turn), moved to each chord's root |
| French horn | `french_horn.brr` | 974 | the lead: the chant (E4 – B4), the lift an octave up (E5 – B5), the breakdown's two long notes; both stings' lead |
| tubular bell | `tubular_bell.brr` | 3,107 | the hook, its answers, the breakdown's arpeggio, the lift's single notes; the second bell on G; one low hit on H |
| rock organ | `rock_organ.brr` | 1,271 | the dark pad. The sample holds a root and its fifth (harmonics 1, 2, 3, 4, 6, 8 of the octave below the written note), so one voice on the chord's root is an open fifth |
| violin | `violin.brr` | 1,172 | the strings of the lift, and a second line on G; the win's strings |
| electric-piano fourths | `chord_quartal.brr` | 1,298 | the off-beat chords of section E: on F♯ it is F♯ – B – E – G♯, on E it is E – A – D – F♯, on B it is B – E – A – C♯ (all inside the key, none a plain triad) |
| kick | `kick.brr` | 2,880 | four on the floor, on a channel of its own |
| snare | `snare.brr` | 3,600 | two and four, fills, the build |
| closed hat | `closed_hat.brr` | 1,530 | sixteenths, the off-beat eighths accented |
| crash | `crash_cymbal.brr` | 4,466 | crashes; its entry also carries the noise generator for the open hat, as in every race bank |
| the game's clap | `../../samples/clap.wav` | 0 | claps on channel H (resident with the effects) |
| **total** | | **21,029** | with the instrument entries the tool counts 21,427 B |

No longer loaded in this bank: the saxophone, the clarinet, the electric guitar, the library clap,
tom and wood block, and three of the four chord samples (the first `race_b` and its stings used
them).

## Channels

| channel | part |
|---|---|
| A | the lead (French horn) |
| B | bass, sixteenths; no echo |
| C | kick; no echo |
| D | hats, snare, crashes, the noise open hat; echo on the snare only |
| E | the pad (rock organ); the strings in the lift; the fourths chords in E |
| F | the hook (tubular bell): the hook, its answers, the lift's notes, the breakdown's arpeggio |
| G | the bell again, three sixteenths late and an octave up; a second string line in the lift |
| H | claps; one low bell on the first beat of A, C and E |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race, and events, surface loops and the rivals' voice share the other. So **nothing
structural is on G or H**: the song is complete on A–F (lead, bass, kick, hats and snare, pad,
hook). With G and H muted the loop's level moves by 0.1 dB (−20.65 against −20.55 dBFS RMS).

## The echo

112 ms (EDL 7; 14,336 B of audio RAM), volume 36, feedback 60, FIR `44 36 24 14 6 4 0 0`.

- **On the grid.** A sixteenth at this tempo is 111 ms, so every repeat lands on the next
  sixteenth. The breakdown's arpeggio is written in eighths and the echo plays the sixteenths
  between them; the hat pattern leaves the sixteenth after each snare empty, and the snare's first
  repeat falls there.
- **Darker each time.** The filter is a low-pass (0 dB at 250 Hz, −2.6 dB at 3 kHz, −4.5 dB at
  4 kHz, −10.8 dB at 8 kHz), applied on every pass round the loop: a repeat is 6.5 dB quieter than
  the one before at the bottom and loses the top faster. Every other song's filter is nearly flat
  (−0.5 dB at 3 kHz).
- **Wet against dry.** Echo is on for the lead, the pad, the hook, the second bell, the claps and
  the snare (switched on and off around each snare hit); the bass, the kick and the hats are dry.
- **Wetter than the other songs** (feedback 60 against 32–40; the volume is inside their 26–36):
  the echo is the style's "space". The second pass measures the same level as the first to
  0.005 dB, so it does not build up.
- **A second, longer delay is written out** on channel G: the hook again, three sixteenths late,
  an octave up and quiet. An effect that takes G takes only that.
- The stings use the same 112 ms (the bank's largest echo sets its ceiling): the win at volume 38,
  feedback 58; the lose at volume 42, feedback 72, where one horn note is left to it.

## The two stings

In the race song's key and tempo, on its voices, complete on A–F. No loop point.

- **`win_race_b`** (3 bars, 5.3 s): the hook's first two notes over the sixteenth-note bass; then
  D (flat VI) and E (flat VII) on kick-and-snare hits; then F sharp, held: the horn sits on the
  second (G sharp) and rises to A sharp, the major third, with the bell on the same note. It is the
  one place the tonic turns major. A crash; the last bar fades into the echo.
- **`lose_race_b`** (3 bars with the fade, 5.3 s): no drums. The bass falls an octave, F sharp – G
  (the flat II) – F sharp, under the organ's bare fifths; one horn note, the minor third, is held
  and fades into the echo; one low bell at the start.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_b songs/race_b:win_race_b songs/race_b:lose_race_b --effects race
song         common      song    echo     free
race_b        37626      1934   14336     7312
win_race_b    37626       248   14336     8998
lose_race_b    37626       106   14336     9140
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 21427 B
with the bank's largest song data + echo (16270 B) and the 512 B margin there is room for 28227 B of the songs' own samples; +6800 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

| song | free in int27 | free now | least allowed |
|---|---|---|---|
| `race_b` | 751 B | **7,312 B** | 512 |
| `win` | 5,779 B | **8,998 B** | 512 |
| `lose` | 1,809 B | **9,140 B** | 512 |

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, first pass. "Over the band": that channel alone against all the others, A-weighted.

| section | RMS dBFS | A-weighted dBFS | lead (A), A-weighted dBFS | lead's energy above 3 kHz dB | lead over the band dB | hook (F), A-weighted dBFS | hook's energy above 3 kHz dB | hook over the band dB |
|---|---|---|---|---|---|---|---|---|
| A (the hook) | −20.5 | −26.3 | | | | −29.4 | −38.0 | 0.0 |
| B (the chant) | −20.7 | −26.4 | −29.4 | −31.5 | −0.2 | −35.2 | −36.5 | −8.2 |
| C (the lift) | −20.2 | −24.5 | −28.1 | −16.8 | −1.3 | −35.5 | −40.7 | −10.6 |
| D (the breakdown) | −20.3 | −26.1 | −31.8 | −29.2 | −4.5 | −30.2 | −38.2 | −2.1 |
| E (the trade) | −21.1 | −27.4 | −31.1 | −31.4 | −1.3 | −32.5 | −38.1 | −3.5 |
| the loop | −20.5 | −26.0 | −30.8 | −21.6 | −3.1 | −31.9 | −38.2 | −4.6 |

Against the six race songs of int27, measured the same way (intro and one loop; the lead channel
over one loop):

| song | RMS dBFS | peak dBFS | A-weighted dBFS | above 3 kHz dB | above 8 kHz dB | lead, A-weighted dBFS | lead's own energy above 3 kHz dB | lead over band dB (RMS / A-weighted) |
|---|---|---|---|---|---|---|---|---|
| race_a | −21.8 | −7.0 | −25.0 | −12.4 | −25.8 | −26.6 | −8.5 | −3.6 / +2.3 |
| race_b (int27) | −21.0 | −6.0 | −26.9 | −11.7 | −22.5 | −27.7 | −5.1 | −5.9 / +4.6 |
| race_c | −20.5 | −5.3 | −24.4 | −11.8 | −25.7 | −25.8 | −6.5 | −4.5 / +2.7 |
| race_d | −20.2 | −5.6 | −26.8 | −14.1 | −27.6 | −28.1 | −6.3 | −7.6 / +3.4 |
| race_e | −20.8 | −4.6 | −26.6 | −16.6 | −26.1 | −29.3 | −11.5 | −8.1 / +0.1 |
| race_f | −21.6 | −5.3 | −25.2 | −12.0 | −25.4 | −27.6 | −7.2 | −5.2 / +1.0 |
| **race_b (new)**, the horn | **−20.7** | **−5.0** | **−26.3** | **−18.4** | **−26.6** | **−30.8** | **−21.6** | **−9.1 / −3.1** |
| … the horn and the bell together | | | | | | −28.3 | −24.1 | −6.0 / +1.5 |

The horn is the roundest lead of the seven by 10 dB (its share of energy above 3 kHz), and the only
one that sits under the band over the loop; while it plays (sections B, C and E) it is 0.2 to
1.3 dB under the band. The whole song has 1.8 dB less of its energy above 3 kHz than the darkest
of the six (`race_e`), and is inside them in level, A-weighted level, peak and above 8 kHz.

The loop peaks at −5.0 dBFS, no clipped sample; with an engine note and events on top −2.0 dBFS,
none clipped. The second pass measures the same RMS as the first to 0.005 dB; the largest
sample-to-sample step within 50 ms of the jump is 0.06 of full scale (0.18 in the pass). Every
written note of the lead, the bass, the pad, the strings and both bells was pitch-checked against
the score in a solo render (984 notes, the worst 3 cents off; the bell has no fundamental, so its
second partial was measured), and no two parts are ever a semitone, a major seventh or a minor
ninth apart.

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | energy above 3 kHz dB | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|---|
| `win_race_b` | −20.1 | −4.1 | −22.7 | −18.5 | −25.0 | −16.6 | +1.5 |
| int27's `win` in this bank | −18.0 | −3.1 | −18.6 | −7.7 | −20.4 | −6.1 | +2.9 |
| `lose_race_b` | −21.5 | −7.8 | −26.6 | −34.8 | −28.9 | −28.5 | +1.6 |
| int27's `lose` in this bank | −19.1 | −7.3 | −20.6 | −21.1 | −21.3 | −22.6 | +7.7 |
