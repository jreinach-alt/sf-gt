# race_h (AUTUMN RING FLATLANDS): the riff-rock race song, and its two stings

Bank: `race_h` + `win_race_h` + `lose_race_h`, all 44 race effects. A NEW bank, the ninth and
last of `banks.json`; `race_h` is song id 12, the last of the song list. No earlier bank number
or song id moves.

**A preview.** AUTUMN RING FLATLANDS is not in the game yet. So that the song can be heard in a
real race with the real effects, the preview build gives it to circuit 4, SAKURA RING
(`game/forge_gt/main.asm` `fgt_track_song`, both layouts). That remap is preview-only: SAKURA
RING's own song is `race_f`, which stays in the ROM with its bank, and the table goes back when
AUTUMN RING lands and takes `race_h`.

A new composition for a flat ring of hairpins (brake hard, back on the throttle, set up for the
next bend at once), in the manner of 1970s riff-driven hard rock with late-1970s–80s progressive
accents. It was written from a genre-level style guide only (devices, section lengths, an
arrangement plan). Every note is original: no melody, riff, bass line, drum pattern or
progression-with-melody of any existing piece is used. The lead, riff, bass and counter-line
phrases are exported as scale degrees and durations in `mml/*.melody.json`, for a melody and riff
similarity check.

Nobody has listened to it. Everything below is a measurement, or what the writing is meant to do.

## The song

160.6 BPM (tick 10.375 ms: `#ZenLen 144`, timer 83), straight eighths, G mixolydian with E flat,
F and B flat borrowed; no dominant seventh chord anywhere. A 4-bar intro, then a loop of 184
beats (68.7 s).

The idea is the course: **the band stops, the drums alone carry the pulse through the gap, and
the band slams back in on the next downbeat.** Five times a loop, at the end of a phrase, about
every eleven seconds; the fifth is the loop's seam, so the jump back to the top is the same
gesture as every other gap.

| section | length | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 bars | 0:00 | drums alone for a bar; the riff on the bass; the first guitar joins; a climb in octaves, D – E – F – F sharp, with a tom fill |
| A | 8 bars | 0:06 | the riff in unison: bass, two guitars an octave above, the organ on its accents. Third pass: the last two accents an eighth early, the flat seventh tied over the bar line. Bar 8, **gap 1** (0:16): one stab on F, then drums alone |
| B1 | 8 bars | 0:18 | the tune on a French horn over a G pedal in the bass, G – F/G – C/G, two bars each; the organ answers on the riff's two on-beat hits; then C – B flat. Bar 8, **gap 2** (0:28): the band holds an open D for three beats over a triplet tom fill |
| B2 | 7 bars + a 2/4 bar | 0:30 | the tune again, over the riff's SHIFTED accents (the guitars and the organ now push on the same eighth as the tune's long note); its second phrase climbs; B flat – C, and a 2/4 bar, **gap 3** (0:40): a stab on D, one beat of fill |
| C | 7 bars + a 2/4 bar | 0:41 | the hook on a guitar lead: a fourth up to a long note, over E flat, over F, over G (with the riff back under the long G); the second time it stays on D over G – B flat. A 2/4 bar, **gap 4** (0:52): a stab on C, one beat of fill |
| D | four pairs of a 4/4 and a 3/4 bar | 0:52 | the riff a beat short each time round, moved up by step, G – A – B flat – C, every part in parallel; the horn holds the second over each root; the hat stays on eighths, two snares mark each 3/4 bar; then a climb in quarters, E – F – F sharp |
| A2 | 8 bars | 1:03 | the riff under two guitar leads in thirds and fourths (the tune's first phrase, then higher). Bar 7: everyone on the riff's accents, the flat seventh tied into bar 8; **gap 5, the seam** (1:13): three beats of drums alone |
| (loop) | | 1:15 | back to A, a crash on its downbeat |

Where each device is: the meter is 4/4 for 164 of the loop's 184 beats (89 %); the two 2/4
"set-up" bars end B2 and C; the one alternating-meter passage is D (28 beats). The anticipation
shift is in A (third pass), in all of B2 against the unchanged tune, and in A2 (second pass and
bar 7). Flat-side chords: F over the G pedal in the tune, B flat – C – D climbing into the hook's
E flat – F – G, C as the last stab before the bridge. The stabs on F and D and the held D are
open fifths.

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/`, and
`lib_organ.wav` is the library's own derived voice as the title plays it (no stored sample was
edited, trimmed, re-pitched or re-encoded, and no new sample was made); `tom.wav` is the game's
own effect sample, defined exactly as the effects define it, so the bank stores it once.

| voice | file | bytes | used for |
|---|---|---|---|
| distortion guitar | `distortion_guitar.brr` | 2,711 | both rhythm guitars (a palm-muted envelope on the pedal, an open one on the accents and chords) and the guitar lead of the hook and of A2, on a flat-sustain envelope |
| overdriven rock organ | `lib_organ.wav` | 900 (as BRR) | the riff's accents, the tune's answers, held roots in the hook and the bridge |
| French horn | `french_horn.brr` | 974 | the round lead of the tune (B1, B2) and of the bridge; the lose's lead |
| slap bass | `slap_bass.brr` | 1,001 | the bass |
| kick | `kick.brr` | 2,880 | |
| snare | `snare.brr` | 3,600 | |
| closed hat | `closed_hat.brr` | 1,530 | hat eighths |
| shaker | `shaker.brr` | 1,350 | the tambourine on two and four of the tune; sixteenths between the hats in the hook |
| crash | `crash_cymbal.brr` | 4,466 | a crash on every re-entry; its entry also carries the noise generator for the open hat |
| the game's tom | `../../samples/tom.wav` | 0 | every fill (resident with the effects) |
| **total** | | **19,412** | with the instrument entries the tool counts 19,570 B |

**The organ's sample is a drawbar registration.** Measured on a held note: the octave below the
written note and the twelfth above that sound as loudly as the note itself (partials 1, 2, 3, 4
and 6 of the lower octave at 0, 0, −2, −4 and −5 dB). A written third would bring the chord's
major seventh with it, so the organ plays roots and fifths only; the thirds are in the leads and,
in the hook, in the second guitar.

## Channels

| channel | part |
|---|---|
| A | the lead: French horn (B1, B2, D), guitar (C, A2). In A, where there is no lead: the second guitar's fifths |
| B | bass. In four of the five gaps: the kick on the beat, under the fill |
| C | kick, snare, toms |
| D | hats, tambourine, crashes, the noise open hat |
| E | first guitar. In four of the five gaps: the snare over the toms |
| F | organ |
| G | second guitar (the riff doubled in A, a little sharp; fifths and thirds after that); the second lead in A2 |
| H | tambourine off-beats and sixteenths |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race, and events, surface loops and the rivals' voice share the other. So **nothing
structural is on G or H**: the song is complete on A–F (lead, bass, two drum channels, first
guitar, organ). Every fill is on C, and the pulse of every gap is on C and D with the bass's and
the first guitar's voices added (they are silent there anyway). With G and H muted the loop
measures −21.1 dBFS RMS against −20.4 with them (0.7 dB: the second guitar).

**Echo:** 96 ms (one sixteenth at this tempo is 93.4 ms, so the repeats sit on the grid), volume
30, feedback 26, a low-pass filter (`58 38 18 8 4 2 0 0`) so each repeat is darker. Only the lead,
the second lead, the organ and the band's stabs are sent to it; bass, drums and the rhythm
guitars are dry, so a stop is clean and only the stab rings on into its gap. No sound effect uses
noise, so the effects never mute the open hat.

## The two stings

In the race song's key and tempo, on its voices. One-shot, no loop point. Each starts five ticks
(52 ms) in: the game gives the driver the music's level back in the frame after a sting starts,
and a note on the very first tick loses its attack (measured in the ROM, the first stab 4 to 5 dB
under its level without the lead-in).

- **`win_race_h`** (4 bars with its ring-out, 6.0 s; the last note ends at 5.3 s): the band's
  stab on G, a bar of drums alone, and the band back in on the hook's rising fourths over
  E flat – F, landing on a held G chord with a crash; the guitar lead holds the tonic on top, the
  second guitar the third.
- **`lose_race_h`** (3.5 bars, 5.2 s; the last note ends at 4.2 s): the stab, a fill that stops a
  beat short, a beat of silence; the band comes back on a held E flat chord in place of G, the
  bass sliding down a fourth under it, a French horn falling from the fifth to the third. No
  crash. Nothing fades: the notes die away on their own envelopes into the echo.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_h songs/race_h:win_race_h songs/race_h:lose_race_h --effects race
song         common      song    echo     free
race_h        35769      4156   12288     8995
win_race_h    35769       446   12288    12705
lose_race_h    35769       234   12288    12917
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 19570 B
with the bank's largest song data + echo (16444 B) and the 512 B margin there is room for 28053 B of the songs' own samples; +8483 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

In ROM the bank takes 5,999 B (40,603 B compiled; the rest is bytes other banks already hold):
120,566 B of audio in all, in the windows the export already had (region `b` at 55,293 of
131,072 B). ROM size and mapping are unchanged.

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | RMS dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| A (no lead) | −20.6 | −26.4 | | | |
| B1 (French horn) | −20.1 | −24.8 | −27.8 | −23.9 | 0.0 |
| B2 (French horn) | −20.2 | −24.8 | −27.6 | −22.8 | +0.3 |
| C (guitar lead) | −20.2 | −24.4 | −27.2 | −11.8 | +0.3 |
| D (French horn) | −20.2 | −23.4 | −26.4 | −26.0 | +0.1 |
| A2 (guitar lead) | −20.8 | −24.6 | −28.0 | −12.1 | −0.9 |
| the five lead sections | −20.3 | −24.4 | −27.4 | −15.1 | −0.1 |
| the loop | −20.4 | −24.7 | | | |

Against the six race songs of int29, measured the same way over one loop of each: the lead's
share of energy above 3 kHz is −15.1 dB against −21.6 (`race_b`) and −11.5 to −6.3 (the other
five); it sits −0.1 dB against the band, A-weighted, against −3.1 (`race_b`) and +0.1 to +3.3.
So the lead is rounder and lower than every race song's but NEON HARBOR's.

The loop peaks at −4.4 dBFS, no clipped sample. The second pass measures the same RMS as the
first to 0.01 dB (the echo does not build up). Every written note of an eighth or longer in the
lead, the bass, both guitars and the organ was pitch-checked against the score in the render
(1,101 notes, the worst 6 cents off; the organ measured at its lower octave, see above).

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| `win_race_h` | −20.1 | −5.3 | −24.4 | −11.7 | +2.5 |
| `lose_race_h` | −22.2 | −5.4 | −27.1 | −29.8 | +1.5 |
