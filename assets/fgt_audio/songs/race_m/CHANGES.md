# race_m: the acid-techno race song, and its two stings

Bank: `race_m` + `win_race_m` + `lose_race_m`, all 44 race effects. A new bank (the ninth) and a
new song id (12), both at the end of their lists: no existing bank, song or id changes.

A new composition, written from the owner's brief: an original SNES race loop at about 138 BPM
in the manner of early-1990s acid techno, for a night street circuit with sharp right-angle
corners and one right-left split that merges back together. Every note is original: no hook,
riff, bass line, drum pattern or progression of any existing piece is used. The hook, the bass
ostinato and the chord-stab rhythm are exported as scale degrees and durations in
`mml/*.melody.json`, for a melody similarity check.

**PREVIEW ONLY: the circuit.** The circuit this song is for is not in the game yet. For the
preview ROM, NEON HARBOR (circuit 2) is pointed at it (`game/forge_gt/main.asm`
`fgt_track_song`), so that it can be heard in a real race with the real effects. NEON HARBOR's
own song, `race_b`, is still in the ROM, unchanged; the row goes back to it when the new
circuit lands.

## The song

137.8 BPM (`#ZenLen 208`, `#Timer 67`: a tick is 8.375 ms, a sixteenth 13 ticks), straight
sixteenths, A minor. One beat of pick-up, then a **32-bar loop of 55.7 s** with the kick and the
hook in its first bar.

**The hook** is one two-bar acid-synth figure, the same notes all the way round:

    bar 1   A . . C A . G .   (rest)  . . . E'- - . D C
    bar 2   A . . C A . G .   E . G E   and then one of
            v1   the last E clipped: a beat of open space
            v2   a slide, E up to A, through that same beat

- **The rest**: beat three of bar 1 is empty (the kick is alone on it).
- **The accent**: the high E, pushed a sixteenth ahead of beat four and held; always on the
  bright sample, a step louder.
- **The slide**: v2's last beat, an upward portamento from E to A that arrives on the next
  downbeat. It is also the song's pick-up.
- **The split and the merge**: v1 and v2 alternate every two bars. One takes the open road, one
  slides through it, and both come home on the same downbeat (the next A). Nothing is
  synchronised to the car.

**One synth tone, two samples.** `@am` is the tone with its filter nearly shut, `@ab` the same
tone with the filter snapped open (`tools/fgt/acid_voices.py`, `../../library/README.md`). Which
notes take `@ab` is the hook's colour, and the form:

| level | notes on the bright sample |
|---|---|
| 0 | the accent only |
| 1 | the accent and the C on the "a" of one |
| 2 | every note but three (the second A, and the D and C after the accent stay muted) |

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| pick-up | 1 beat | 0:00.0 | the slide, E up to A, and four soft hats |
| A | 1–4 | 0:00.4 | kick on every beat, the hook (level 0), off-beat hats; the bass from bar 3 |
| A' | 5–8 | 0:07.4 | claps on two and four, a sixteenth after each hat; hook level 1 |
| B | 9–12 | 0:14.4 | the chord stabs (Am7, on the "and" of one and the "a" of two); hook level 1, then 2 |
| C | 13–16 | 0:21.3 | the lift: the bass to F, then G (the stab is Am7 over F, Dm7 over G); hook level 2, open hats, the hook doubled a few cents sharp: the brightest the figure gets |
| C' | 17–20 | 0:28.3 | home on A with everything; a third stab under the accent's tail |
| D | 21–24 | 0:35.3 | the filter shut again: kick, bass, hook level 0; claps and stabs come back in bar 23 |
| E | 25–28 | 0:42.2 | the climb: the bass on D, D, F, G (Dm7, Dm7, Am7 over F, Dm7 over G); hook level 1 |
| F | 29–32 | 0:49.2 | everything, level 2 |
| the drop | bar 32, beats 3–4 | 0:55.3 | kick, bass, hats, claps and stab stop; the acid figure alone (E . G E and the slide) |
| (loop) | | 0:56.2 | bar 1: the kick lands with the hook's A |

The brightest variation arrives at bar 13 and holds through bar 20, the middle of the loop. The
harmony never leaves A minor: a tonic pedal, a lift to the flat VI and flat VII, a climb from
the iv. The stab is one minor-seventh chord sample moved in parallel (Am7 and Dm7), so the
flat VI and flat VII are heard as Am7 over F and Dm7 over G. The bass's every fourth bar on A
turns through the flat third and the flat second (C, B flat) back to A.

## The voices

| voice | file | BRR bytes | used for |
|---|---|---|---|
| acid synth, muted | `../../library/acid_muted.wav` | 324 | the hook's muted notes; the bass (two octaves down); the lose's lead |
| acid synth, bright | `../../library/acid_bright.wav` | 1,764 | the hook's accent and its bright notes; the win's lead |
| chord stab | `../../library/acid_stab.wav` | 1,440 | a minor-seventh chord of the same tone, written on its root |
| kick | `../../library/acid_kick.wav` | 1,152 | four on the floor |
| closed hat | `../../library/closed_hat.brr` | 1,530 | hats; its entry also carries the noise generator for the open hat |
| the game's clap | `../../samples/clap.wav` | 0 | claps (resident with the effects) |
| **total** | | **6,210** | with the instrument entries the tool counts 6,258 B |

The four `acid_*.wav` are derived voices, made from two library samples (`synth_bass.brr`,
`kick.brr`) by `tools/fgt/acid_voices.py` the way `tools/fgt/library_voices.py` makes the
title's: decoded, overdriven (`tanh`), filtered, stored on the 250 Hz grid. Their provenance
rows and checksums are in `../../library/README.md`. `closed_hat.brr` is a byte copy of the
library's file. No recorded, sampled or downloaded audio is used.

**Why two samples, and not an envelope or a gain.** The brief offered the choice. An S-DSP voice
has an envelope and a gain and no filter: either changes how loud a note is, never its
spectrum. Measured on the same written notes of the hook, once on each sample (channel A alone,
the real driver): the bright sample is level with the muted one (0.0 to +0.2 dB), with 10 to
16 dB more of its energy above 2 kHz and a spectral centroid 1.6 to 1.7 times higher. A gain
accent on the muted sample moves the first figure and leaves the other two at zero. The two
samples cost 2,088 B together.

## Channels

| channel | part |
|---|---|
| A | the hook |
| B | bass (dry) |
| C | kick (dry) |
| D | hats (dry) |
| E | claps |
| F | chord stabs |
| G | the hook again, a few cents sharp and quiet (bars 13–20 and 29–32) |
| H | ghost hats between the sixteenths (the same bars) |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race. So **nothing structural is on G or H**: the song is complete on A–F. With G and H
muted the loop's level moves by 0.1 dB.

The echo is 112 ms, a sixteenth at this tempo to 3 ms, volume 24, feedback 46, through the race
songs' low-pass filter: the hook's repeats fall on the grid, darker each time, on the hook, the
stabs and the claps. Kick, bass and hats are dry. No sound effect uses noise, so the effects
never mute the open hat.

## The two stings

In the race song's key and tempo, on its voices, complete on A–F. Each starts with a beat's
rest (the game brings a new song's level up over its first quarter of a second).

- **`win_race_m`** (a beat's rest and 3 bars, 5.0 s to its last hit, no loop point): the hook's
  first bar with its filter open; a climb, A C D E G, over the bass on F and then G, and the
  hook's slide carried up to the high A; that A held over Am7 while the kick walks to a last hit
  on beat three. A cold stop.
- **`lose_race_m`** (a beat's rest and 3 bars, 5.4 s, no loop point): half-time, the filter
  shut. The hook's first cell, and where the race's hook slides up and home, this one slides
  down, twice, a step lower each time; the bass falls A – G – F and settles through B flat (the
  flat second) on A. Two soft chords, a kick a bar, one clap. The last note fades.

## Level ramp, loop seam and the music test's reading

- **The first bar.** The game raises a new song's level over its first frames. The song starts
  with a beat of pick-up, so the ramp falls on the pick-up and bar 1's kick and hook sound at
  full level on the first pass. Measured on the ROM at a race's start: the pick-up keys on
  at volume 0, the volume climbs over frames 9 to 20 of the song, and bar 1's kick and A sound on
  frame 26 at the full volume.
- **The seam.** In bar 32's last two beats only channel A (and its double on G) sounds, and it
  sounds without a gap longer than 33 ms: E (to tick 126), G (130 to 140), E slurred into the
  slide (143 to 207 of 208). The music test reads ten quiet frames as a new pass; there are none.
- **The stings** hold a bass note (or the lead) under every rest, so neither has ten quiet
  frames inside it.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_m songs/race_m:win_race_m songs/race_m:lose_race_m --effects race
song         common      song    echo     free
race_m        22457      1370   14336    23045
win_race_m    22457       504   14336    23911
lose_race_m    22457       210   14336    24205
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 6258 B
with the bank's largest song data + echo (15706 B) and the 512 B margin there is room for 28791 B of the songs' own samples; +22533 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | RMS dBFS | peak dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|
| A (bars 1–4) | −20.1 | −8.2 | −26.8 | −27.4 | −16.6 | +9.1 |
| A' (5–8) | −19.5 | −6.1 | −26.1 | −27.3 | −16.0 | +5.3 |
| B (9–12) | −19.0 | −5.2 | −25.1 | −26.9 | −15.8 | +3.0 |
| C (13–16) | −18.6 | −4.5 | −24.0 | −26.6 | −15.4 | +1.5 |
| C' (17–20) | −18.5 | −4.5 | −23.8 | −26.6 | −15.4 | +0.8 |
| D (21–24) | −19.2 | −5.3 | −26.0 | −27.4 | −16.6 | +4.3 |
| E (25–28) | −19.1 | −4.7 | −25.2 | −27.3 | −16.0 | +2.1 |
| F (29–32) | −18.9 | −4.5 | −24.1 | −26.6 | −15.4 | +1.5 |
| the loop | −19.1 | −4.5 | −25.0 | −27.0 | −15.9 | +2.7 |

The loop peaks at −4.5 dBFS (−4.5 in the ROM's recording), no clipped sample. The second pass
measures the same RMS as the first to 0.01 dB (the echo does not build up). Every written hook
and bass note of 9 ticks or longer was pitch-checked against the score in the render (216 hook
notes, the worst 8 cents off; 168 bass notes, the worst 5 cents).

Against the six race songs of int29, measured the same way (80 s of each from its start): its
RMS is 1 dB above the hottest of the six (−19.2 against −21.8 to −20.1: the kick's low end) and
its peak 0.1 dB above the highest (−4.5 against −7.0 to −4.6), inside the −3 to −6 dBFS window;
its A-weighted level is inside the six (−25.2 against −26.5 to −24.1). The lead's share of energy
above 3 kHz is −15.9 dB against −21.6 to −6.3 (rounder than five of the six), and it sits
+3.2 dB over the band, A-weighted, against −3.3 to +3.7.

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| `win_race_m` | −18.9 | −4.0 | −23.6 | −9.5 | +3.4 |
| `lose_race_m` | −22.4 | −6.1 | −28.6 | −34.3 | +4.6 |

**Against the engine** (the owner's audition: the kick and the hook with the race's engine at
racing speed; five engine families, each sent its pitch commands as the game sends them, measured
over the frames at rev step 11 or more):

| | worst of five engines | best |
|---|---|---|
| the hook's level over the engine's while a note sounds, A-weighted | +2.5 dB | +7.4 dB |
| the kick's level over the engine's in the 100 ms after each hit | +5.0 dB | +7.7 dB |
| the hook's written notes found by an onset detector in hook + engine (F-measure; 0.91 with no engine, where the echo's repeats count against it) | 0.93 | 0.98 |

The first draft, on the library's own synth bass and kick, had the hook level with the engine
(−0.5 dB at worst) and nothing of the kick above the engine's band (−7 to −11 dB against it above
300 Hz); the derived voices, the hook's level and the kick's drive come from this measurement.
