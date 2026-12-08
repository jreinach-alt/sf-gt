# race_i (CONCRETE DAM & RESERVOIR): the mechanical-pop race song, and its two stings

Bank: `race_i` + `win_race_i` + `lose_race_i`, all 44 race effects. A NEW bank, the ninth, at
the end of `banks.json`; `race_i` is song id 12, at the end of the song list. No earlier bank or
id moved.

A new composition, "Slab Count", written for a circuit that is not in the game yet: CONCRETE
DAM & RESERVOIR, a road over long concrete slabs, along a dam wall and beside a huge reservoir.
It is in the manner of 1970s–80s mechanical electronic pop and 1990 dark synth-pop. It was
written from a genre-level style guide only (devices, section lengths, an arrangement plan); the
guide's sources had almost no drums, bass style, synth layers or effects, so that arrangement is
this song's own. Every note is original: no melody, hook, riff, bass line, drum pattern or
progression-with-melody of any existing piece is used. The lead, riff, bass-ostinato and
counter-line phrases are exported as scale degrees and durations in `mml/*.melody.json`, for a
melody and riff similarity check.

**A preview, not yet the owner's choice.** For the preview ROM only, circuit 0 (SUNSET BAY)
plays `race_i` (`game/forge_gt/main.asm` `fgt_track_song`), so the song can be heard in a real
race with the real effects. When CONCRETE DAM & RESERVOIR lands, `race_i` moves to it and SUNSET
BAY goes back to `race_a`, whose bank is still in the ROM, unchanged.

## The song

137.0 BPM (tick 9.125 ms), straight sixteenths, A natural minor with one whole-key lift to
C minor. A 4-bar intro, then a 40-bar loop (70.1 s).

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 | 0:00 | the pulse alone, sixteenths on A; hats; the kick; the figure and a snare fill |
| A | 8 | 0:07 | the pulse, the figure and the drums: A minor, two bars on G (the flat VII) and back; from bar 5 a pad and the figure doubled an octave up |
| B | 8 | 0:21 | the slow upper line enters, a French horn in notes of one to two bars, over Am – F – G – Am (i – flat VI – flat VII – i), the pad holding fifths |
| C | 12 | 0:35 | the lift: every pitched voice a minor third up, in C minor. Four bars on a C pedal while the pad moves above it (a bare fifth, the fourth, the seventh); then A flat, C minor, E flat and B flat. The line falls by step in two-bar notes, then holds one note for four bars. The layer on G changes every four bars: the figure an octave up, a sine arpeggio in eighths, a second horn a fifth under the line |
| D | 4 | 0:56 | the breakdown: the pulse goes on; the figure and the snare drop out. A with no third, then B flat, the flat II; a noise riser and a snare build |
| E | 8 | 1:03 | everything: Am – F – C – G, the line climbing by step to its top note, and a one-bar turnaround, F then G |
| (loop) | | 1:17 | back to A: the pulse unbroken, the figure, the kick and a crash |

One low pulse and one figure run the whole loop. Neither changes its rhythm; each is only moved
to the root of the chord (the figure's last note is the chord's own third). What changes is
around them: the layers, the harmony, the key. No major V anywhere: A minor is reached from G,
from F then G, and twice from B flat, a semitone above it. The lift is a cold step from A minor
to C minor, with no chord preparing it.

- **The pulse** (channel B): sixteen sixteenths a bar on the chord's root, half the step
  sounded and half silent, the off-beat eighth the loud one so that it pumps against the kick.
- **The figure** (channel F): two bars, eight notes a bar, inside a sixth. Bar 1 is root, the
  fifth below, root, the second; then root, fifth, root, fifth. Bar 2 ends on the chord's third
  instead. It rests on beats two and four, where the snare is.
- **The upper line** (channel A): 17 of the 40 bars have a new note (42 %), never more than two
  in a bar; it is silent through A and holds one note for the last four bars of C. Its range is
  A4 to G5. Every held note is a tone of the chord it lands on, and several are tied across a
  chord change (the D over F becomes the fifth of G; the F over E flat becomes the fifth of
  B flat).

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/` (no stored
sample was edited, trimmed, re-pitched or re-encoded, and no new or derived sample was made).
The four `.wav` entries are the game's own effect samples, defined exactly as the effects define
them, so the bank stores each once and the song plays it for nothing.

| voice | file | bytes | used for |
|---|---|---|---|
| synth bass | `synth_bass.brr` | 731 | the pulse |
| French horn | `french_horn.brr` | 974 | the upper line; the second line under it (channel G); both stings' lead |
| rock organ | `rock_organ.brr` | 1,271 | the pad. The sample holds a root and its fifth, so one voice is an open fifth. Its entry also carries the noise generator: the open hat, the crash and the risers are noise, not samples |
| kick | `kick.brr` | 2,880 | four on the floor |
| snare | `snare.brr` | 3,600 | two and four, fills, the build |
| closed hat | `closed_hat.brr` | 1,530 | sixteenths, the off-beat eighth accented |
| the game's 25 % pulse wave | `../../samples/lead_pulse.wav` | 0 | the figure, plucked (resident with the effects) |
| the game's sine | `../../samples/sine.wav` | 0 | the arpeggio on channel G (resident with the effects) |
| the game's tom | `../../samples/tom.wav` | 0 | fills (resident with the effects) |
| the game's clap | `../../samples/clap.wav` | 0 | claps on channel H (resident with the effects) |
| **total** | | **10,986** | with the instrument entries the tool counts 11,164 B |

This is the smallest race bank: its common data is 27,363 B against 37,626 to 43,838 B. The
room goes to the echo.

## Channels

| channel | part |
|---|---|
| A | the slow upper line (French horn) |
| B | the pulse, sixteenths; no echo |
| C | kick; the fills' toms; the breakdown's snare build; no echo |
| D | hats, snare, the noise open hat, crash and risers; no echo |
| E | the pad (rock organ) |
| F | the figure (pulse wave); no echo |
| G | the rotating layer: the figure an octave up (A bars 5–8, C bars 1–4, E bars 5–8), a sine arpeggio in eighths (C bars 5–8, E bars 1–4), a second horn (C bars 9–12) |
| H | claps on two and four |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race, and events, surface loops and the rivals' voice share the other. So **nothing
structural is on G or H**: the song is complete on A–F (line, pulse, kick, hats and snare, pad,
figure). With G and H muted the loop's level moves by 0.14 dB (−20.29 against −20.15 dBFS RMS).
No sound effect uses the noise generator, so an effect never takes the open hat or the crash.

## The echo

224 ms (EDL 14; 28,672 B of audio RAM), volume 34, feedback 50, FIR `44 36 24 14 6 4 0 0`.

- **One eighth note.** An eighth at this tempo is 219 ms, so a repeat lands on the next eighth,
  5 ms late. Every other song's echo is 80 to 128 ms; this is the longest in the game, on
  purpose: the upper line moves once a bar or less, and its repeats are what give it distance.
- **Only on the slow things.** Echo is on for the upper line, the pad and the layer on G. The
  pulse, the figure, the kick, the snare, the hats and the claps are dry, so the grid stays hard.
- **Darker each time.** The filter is the low-pass `race_b` uses (0 dB at 250 Hz, −2.6 dB at
  3 kHz, −10.8 dB at 8 kHz), applied on every pass. Measured on the line alone, after a note
  ends: the first repeat is 11 to 14 dB under the note, each later one 7 to 9 dB under the last.
- The second pass measures the same level as the first to 0.004 dB, so it does not build up.
- **What it costs.** 28,672 B, twice `race_b`'s. It fits because the bank's own samples are
  11 KB: four of the song's voices are samples the effects already keep in audio RAM.
- The stings use the same 224 ms: the win at volume 38, feedback 56; the lose at volume 40,
  feedback 64, where one horn note is left to it.

An earlier listening test in this project found that a 240 ms delay at a high level read as a
repeated note rather than as space. This one is at a moderate level, through the low-pass, and
only on parts that move slowly. If it still reads as repeats, `#EchoLength 112` (one sixteenth)
is a one-line change that leaves 17.5 KB free.

## The two stings

In the race song's key and tempo, on its voices, complete on A–F. No loop point. Each is an
eighth's rest and then 3 bars (600 ticks, 5.48 s). The rest is for the game: it brings a new
song's level up over its first dozen frames, so whatever is on a song's first tick sounds about
20 dB down (measured from the ROM: full level 0.2 s in). With the rest, the sting's first beat
is heard whole.

- **`win_race_i`**: one bar of the pulse and the figure on A; one bar with both lifted a fourth
  onto D, the figure's last note D's major third; then A, held, with no third and its ninth on
  top. The horn rises E – F sharp – A. A snare fill into the last bar, a kick and a noise crash
  on its downbeat, where the pulse stops; the chord fades into the echo.
- **`lose_race_i`**: one kick; the pulse and the figure play one bar and stop. The bass falls
  to a whole note on B flat, the flat II, then to A. One horn note, the tonic, is held across
  both: a seventh over the first, the root of the second. It fades into the echo. No drums
  after the first beat.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_i songs/race_i:win_race_i songs/race_i:lose_race_i --effects race
song         common      song    echo     free
race_i        27363      1972   28672     3201
win_race_i    27363       400   28672     4773
lose_race_i    27363       172   28672     5001
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 11164 B
with the bank's largest song data + echo (30644 B) and the 512 B margin there is room for 13853 B of the songs' own samples; +2689 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

In ROM the export grows from 114,567 to 118,267 B (+3,700 B), inside the windows it already
had (region a 65,273 of 65,280 B, region b 52,994 of 131,072 B; regions c, d and e still
empty). The cartridge's size and mapping are unchanged.

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, first pass. "Over the band": that channel alone against all the others, A-weighted.

| section | RMS dBFS | A-weighted dBFS | line (A), A-weighted dBFS | line's energy above 3 kHz dB | line over the band dB | figure (F), A-weighted dBFS | figure over the band dB |
|---|---|---|---|---|---|---|---|
| intro | −23.2 | −33.3 | | | | −35.4 | +1.9 |
| A | −20.4 | −27.7 | | | | −29.6 | +3.2 |
| B | −19.8 | −25.4 | −29.5 | −22.8 | −1.9 | −29.9 | −2.6 |
| C (the lift) | −19.9 | −24.6 | −28.9 | −19.6 | −2.3 | −28.7 | −1.8 |
| D (the breakdown) | −22.7 | −28.2 | −31.9 | −20.7 | −1.6 | | |
| E | −19.7 | −25.3 | −29.5 | −18.8 | −2.2 | −29.7 | −2.2 |
| the loop | −20.1 | −25.7 | −30.5 | −20.1 | −3.0 | | |

Against the six race songs of int29, measured the same way (intro and one loop; the lead
channel over one loop):

| song | RMS dBFS | peak dBFS | A-weighted dBFS | above 3 kHz dB | above 8 kHz dB | lead, A-weighted dBFS | lead's own energy above 3 kHz dB | lead over band dB (RMS / A-weighted) |
|---|---|---|---|---|---|---|---|---|
| race_a | −21.8 | −7.0 | −25.0 | −12.4 | −25.8 | −26.6 | −8.5 | −3.6 / +2.3 |
| race_b | −20.7 | −5.0 | −26.3 | −18.4 | −26.6 | −30.8 | −21.6 | −9.1 / −3.1 |
| race_c | −20.5 | −5.3 | −24.4 | −11.8 | −25.7 | −25.8 | −6.5 | −4.5 / +2.7 |
| race_d | −20.2 | −5.6 | −26.8 | −14.1 | −27.6 | −28.1 | −6.3 | −7.6 / +3.3 |
| race_e | −20.8 | −4.6 | −26.6 | −16.6 | −26.1 | −29.3 | −11.5 | −8.1 / +0.1 |
| race_f | −21.6 | −5.3 | −25.2 | −12.0 | −25.4 | −27.6 | −7.2 | −5.2 / +1.0 |
| **race_i** | **−20.4** | **−4.0** | **−26.0** | **−18.0** | **−25.6** | **−30.5** | **−20.1** | **−10.1 / −3.0** |

The horn line is the second roundest lead of the seven (after `race_b`'s horn, 1.5 dB behind it)
and, like it, sits under the band over the loop; while it plays (sections B to E) it is 1.6 to
2.3 dB under the band. The whole song is inside the six in level, A-weighted level and top end.
Its peak is 0.6 dB over the highest of the six and inside the −3 to −6 dBFS window the README
sets; with an engine note sweeping and events on top it peaks at −2.3 dBFS with no clipped
sample.

The loop peaks at −4.0 dBFS, no clipped sample. The second pass measures the same RMS as the
first to 0.004 dB. The largest sample-to-sample step within 50 ms of the jump is 0.21 of full
scale (0.24 in the pass: the kick and crash on a downbeat). Every written note of the line, the
pulse, the pad, the figure and the layer on G was pitch-checked against the score in a solo
render (1,199 notes; one short sine note read 31 cents off, every other within 15), and no two
parts are ever a semitone, a major seventh or a minor ninth apart.

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | energy above 3 kHz dB | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|---|
| `win_race_i` | −20.1 | −4.6 | −23.8 | −14.5 | −27.9 | −19.2 | −2.0 |
| `lose_race_i` | −21.1 | −7.5 | −26.3 | −29.7 | −28.8 | −27.7 | +1.4 |

(Each over its own 5.48 s.)
