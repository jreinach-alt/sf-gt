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

**The extension (2026-12-08).** The owner played the first version (a loop of 184 beats, 68.7 s)
and liked it; a race on the circuit takes four to six minutes, so the loop is now **358 beats,
133.7 s**, about twice round in a race. The first 184 beats are the approved song, note for
note and at the same levels (sections A to A2 below); the other 174 beats are new music
(sections E to C2), not a repeat. The stings are unchanged. Nobody has listened to the new half:
everything said about it below is a measurement, or what the writing is meant to do.

## The song

160.6 BPM (tick 10.375 ms: `#ZenLen 144`, timer 83), straight eighths, G mixolydian with E flat,
F and B flat borrowed; no dominant seventh chord anywhere. A 4-bar intro, then a loop of 358
beats (133.7 s).

The idea is the course: **the band stops, the drums alone carry the pulse through the gap, and
the band slams back in on the next downbeat.** Eight times a loop, at the end of a phrase; the
eighth is the loop's seam, so the jump back to the top is the same gesture as every other gap.

| section | length | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 bars | 0:00 | drums alone for a bar; the riff on the bass; the first guitar joins; a climb in octaves, D – E – F – F sharp, with a tom fill |
| A | 8 bars | 0:06 | the riff in unison: bass, two guitars an octave above, the organ on its accents. Third pass: the last two accents an eighth early, the flat seventh tied over the bar line. Bar 8, **gap 1** (0:16): one stab on F, then drums alone |
| B1 | 8 bars | 0:18 | the tune on a French horn over a G pedal in the bass, G – F/G – C/G, two bars each; the organ answers on the riff's two on-beat hits; then C – B flat. Bar 8, **gap 2** (0:28): the band holds an open D for three beats over a triplet tom fill |
| B2 | 7 bars + a 2/4 bar | 0:30 | the tune again, over the riff's SHIFTED accents; its second phrase climbs; B flat – C, and a 2/4 bar, **gap 3** (0:40): a stab on D, one beat of fill |
| C | 7 bars + a 2/4 bar | 0:41 | the hook on a guitar lead: a fourth up to a long note, over E flat, over F, over G (with the riff back under the long G); the second time it stays on D over G – B flat. A 2/4 bar, **gap 4** (0:52): a stab on C, one beat of fill |
| D | four pairs of a 4/4 and a 3/4 bar | 0:52 | the riff a beat short each time round, moved up by step, G – A – B flat – C, every part in parallel; the horn holds the second over each root; then a climb in quarters, E – F – F sharp |
| A2 | 8 bars | 1:03 | the riff under two guitar leads in thirds and fourths. Bar 7: everyone on the riff's accents, the flat seventh tied into bar 8; **gap 5** (1:13): three beats of drums alone |
| **E** (new) | 8 bars | 1:15 | the band does NOT all come back: a second riff, in G dorian, on the bass alone with kick and toms (two pedal eighths, a hole, a long note off the beat, two notes down: F – E – D, then C – B flat – A). Every two bars a part joins: the organ on the long note, the first guitar, the second guitar in thirds |
| **F1** (new) | 8 bars | 1:27 | a second tune, on the horn: a repeated note, a dotted step down to a long note, then the same a step higher with the long note flattened. Under it the bass walks down an octave, a bar a step, G – F – C/E – E flat – G/D – C – B flat – F, the guitar in broken fifths, the organ holding the roots |
| **F2** (new) | 7 bars + a 2/4 bar | 1:39 | the second tune on two guitar leads, sixteenths in the hats; B flat – C, and the 2/4 bar of B2 again, **gap 6** (1:49): a stab on D, one beat of fill. In B2 that stab led to E flat; here it leads home |
| **G** (new) | 8 bars | 1:50 | the second riff by the whole band. A guitar lead rides it for four bars (a pick-up in the riff's hole, then the riff's own long note and tail, two octaves up, once reaching past it); the horn takes the same four bars |
| **H** (new) | 4 bars | 2:02 | the only half-time bars: kick on one, snare on three, floor tom between, over a D pedal, the guitars moving D – C – D C above it, the horn climbing A – C – D – E. Bar 4, **gap 7** (2:06): a held D over a fill |
| **C2** (new) | 8 bars | 2:08 | the hook again, on two guitar leads a third apart, the organ answering each leap with the same two notes falling. The second time it goes up to G as well, over the riff's shifted bar; the lead steps down onto the tied flat seventh; **gap 8, the seam** (2:18): three beats of drums alone |
| (loop) | | 2:20 | back to A, a crash on its downbeat |

What is new against what was kept: **kept**, A to A2 unchanged (184 beats), the intro, both
stings, the voices, the tempo, the key, the echo. **New**: a second riff (E, G), a second tune
(F1, F2), a lead over the second riff (G), the half-time build (H), and the hook's last statement
re-voiced with new answers (C2). The hook is still the last thing before the seam.

Of the loop's 358 beats, 324 are in plain 4/4 (90 %): the rest is the one alternating-meter
passage (D, 28 beats) and three 2/4 set-up bars (B2, C, F2). The flat-side colour of the second half is the dorian
sixth (E natural against B flat in the second riff) and the bass's walk through E flat.

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/`, and
`lib_organ.wav` is the library's own derived voice as the title plays it (no stored sample was
edited, trimmed, re-pitched or re-encoded, and no new sample was made); `tom.wav` is the game's
own effect sample, defined exactly as the effects define it, so the bank stores it once. The
extension uses the same voices and adds none.

| voice | file | bytes | used for |
|---|---|---|---|
| distortion guitar | `distortion_guitar.brr` | 2,711 | both rhythm guitars (a palm-muted envelope on the pedal, an open one on the accents, chords and broken fifths) and the guitar leads, on a flat-sustain envelope |
| overdriven rock organ | `lib_organ.wav` | 900 (as BRR) | the riffs' accents and long notes, the tune's answers, held roots, the last hook's answers |
| French horn | `french_horn.brr` | 974 | the round lead of both tunes, the bridge, the build, half of G; the lose's lead |
| slap bass | `slap_bass.brr` | 1,001 | the bass |
| kick | `kick.brr` | 2,880 | |
| snare | `snare.brr` | 3,600 | |
| closed hat | `closed_hat.brr` | 1,530 | hat eighths |
| shaker | `shaker.brr` | 1,350 | the tambourine on two and four of the tune; sixteenths between the hats in the hooks and in F2 |
| crash | `crash_cymbal.brr` | 4,466 | a crash on every re-entry; its entry also carries the noise generator for the open hat |
| the game's tom | `../../samples/tom.wav` | 0 | every fill, the breakdown, the half-time bars (resident with the effects) |
| **total** | | **19,412** | with the instrument entries the tool counts 19,570 B |

**The organ's sample is a drawbar registration.** Measured on a held note: the octave below the
written note and the twelfth above that sound as loudly as the note itself (partials 1, 2, 3, 4
and 6 of the lower octave at 0, 0, −2, −4 and −5 dB). A written third would bring the chord's
major seventh with it, so the organ plays roots and fifths only; the thirds are in the leads and
in the second guitar.

## Channels

| channel | part |
|---|---|
| A | the lead: French horn (B1, B2, D, F1, H, the second half of G), guitar (C, A2, F2, C2, the first half of G). In A, where there is no lead: the second guitar's fifths. Silent in E |
| B | bass. In seven of the eight gaps: the kick on the beat, under the fill |
| C | kick, snare, toms |
| D | hats, tambourine, crashes, the noise open hat |
| E | first guitar. In seven of the eight gaps: the snare over the toms |
| F | organ |
| G | second guitar; the second lead in A2, F2 and C2 |
| H | tambourine off-beats and sixteenths |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race, and events, surface loops and the rivals' voice share the other. So **nothing
structural is on G or H**: the song is complete on A–F (lead, bass, two drum channels, first
guitar, organ). Every fill is on C, and the pulse of every gap is on C and D with the bass's and
the first guitar's voices added (they are silent there anyway). With G and H muted the loop
measures −21.0 dBFS RMS against −20.3 with them (0.7 dB: the second guitar and the second leads).

**Echo:** 96 ms (one sixteenth at this tempo is 93.4 ms, so the repeats sit on the grid), volume
30, feedback 26, a low-pass filter (`58 38 18 8 4 2 0 0`) so each repeat is darker. Only the lead,
the second lead, the organ and the band's stabs are sent to it; bass, drums and the rhythm
guitars are dry, so a stop is clean and only the stab rings on into its gap. No sound effect uses
noise, so the effects never mute the open hat.

## The two stings

Unchanged by the extension (the win's quote of the hook is still the hook). In the race song's
key and tempo, on its voices. One-shot, no loop point. Each starts five ticks (52 ms) in: the
game gives the driver the music's level back in the frame after a sting starts, and a note on
the very first tick loses its attack (measured in the ROM, the first stab 4 to 5 dB under its
level without the lead-in).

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
race_h        35769      6252   12288     6899
win_race_h    35769       446   12288    12705
lose_race_h    35769       234   12288    12917
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 19570 B
with the bank's largest song data + echo (18540 B) and the 512 B margin there is room for 25957 B of the songs' own samples; +6387 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

The extension cost 2,096 B of song data in audio RAM (4,156 to 6,252 B); 6,899 B stay free under
the race song, so no sample, echo or pattern had to be traded for it. In ROM the bank takes
8,095 B (42,699 B compiled; the rest is bytes other banks already hold): 122,662 B of audio in
all, in the windows the export already had (region `b` at 57,389 of 131,072 B). ROM size and
mapping are unchanged.

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | RMS dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| A (no lead) | −20.6 | −26.4 | | | |
| B1 (French horn) | −20.1 | −24.8 | −27.8 | −23.9 | 0.0 |
| B2 (French horn) | −20.2 | −24.7 | −27.6 | −22.8 | +0.3 |
| C (guitar lead) | −20.2 | −24.4 | −27.2 | −11.8 | +0.3 |
| D (French horn) | −20.2 | −23.4 | −26.4 | −26.0 | 0.0 |
| A2 (guitar lead) | −20.8 | −24.6 | −27.9 | −12.1 | −0.9 |
| E, new (no lead; builds from −24.0 to −21.7) | −22.9 | −29.5 | | | |
| F1, new (French horn) | −19.8 | −24.2 | −27.6 | −22.7 | −0.6 |
| F2, new (guitar lead) | −19.5 | −23.2 | −26.2 | −12.1 | 0.0 |
| G, new (guitar lead, then French horn) | −20.9 | −24.5 | −27.5 | −13.5 | −0.1 |
| H, new (French horn) | −18.9 | −23.5 | −27.0 | −24.1 | −0.8 |
| C2, new (guitar lead) | −19.7 | −23.1 | −25.9 | −11.5 | +0.3 |
| the first half's five lead sections | −20.3 | −24.4 | −27.4 | −15.1 | −0.1 |
| the second half's five lead sections | −19.8 | −23.7 | −26.8 | −13.3 | −0.1 |
| the loop | −20.3 | −24.5 | | | |

Against the six race songs of int29, measured the same way over one loop of each: the lead's
share of energy above 3 kHz is −15.1 dB in the first half and −13.3 in the second against −21.6 (`race_b`) and −11.5 to −6.3 (the other
five); it sits −0.1 dB against the band in both halves, A-weighted, against −3.1 (`race_b`) and +0.1 to +3.3.

The loop peaks at −4.2 dBFS, no clipped sample. The second pass measures the same RMS as the
first to 0.01 dB (the echo does not build up). Every written note of an eighth or longer in the
lead, the bass, both guitars and the organ was pitch-checked against the score in the render
(1,846 notes, the worst 6 cents off; the organ measured at its lower octave, see above).

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| `win_race_h` | −20.1 | −5.3 | −24.4 | −11.7 | +2.5 |
| `lose_race_h` | −22.2 | −5.4 | −27.1 | −29.8 | +1.5 |
