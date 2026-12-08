# race_j (GLACIER ICE LAKE): the atmospheric electronic race song, and its two stings

Bank: `race_j` + `win_race_j` + `lose_race_j`, all 44 race effects. A NEW bank, the ninth, and a
new song id (`race_j` = 12, the last): no earlier id moved.

**A preview.** GLACIER ICE LAKE is not in the game yet. Until it is, the per-circuit table plays
this song on PINE RIDGE (circuit 1, and its revisit), so it can be heard in a real race with the
real effects. That remap is PREVIEW ONLY: PINE RIDGE's own song is `race_e`, which stays in the
ROM, and the remap comes out when `race_j` moves to its circuit (`game/forge_gt/main.asm`
`fgt_track_song`, the README's circuit table, the tests' circuit maps; each place is marked).

"Sideslip Meridian" is a new composition for a frozen lake: grip is low, the car slides sideways
for long stretches, the turns are long and sweeping. It is in the manner of late-1990s atmospheric
electronic dance-pop and electronic instrumental film music, and was written from a genre-level
style guide only (devices, section lengths, an arrangement plan). Every note is original: no
melody, riff, bass line, drum signature or progression-with-melody of any existing piece is used.
The lead, hook, riff, bass-ostinato and counter-line phrases are exported as scale degrees and
durations in `mml/*.melody.json`, for a melody similarity check.

Nobody has listened to it yet. What follows is what is written and what was measured.

## The song

140.8 BPM (tick 8.875 ms), straight sixteenths, A natural minor. A 4-bar intro, then a 40-bar
loop (68.2 s). A bar is 1.70 s.

The idea is a fast surface over a floor that turns slowly. Three things never stop: a kick on
every beat; a bass that plays off the beat and lands on each bar's root an eighth early; and one
sixteenth-note motion cell on a plucked pulse wave, whose rhythm is the same in every bar of the
song and whose low note comes round every third sixteenth (five times a bar against the kick's
four). Only its four tones follow the harmony, which changes once every one to eight bars.

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 | 0:00 | the cell, the bass and a high string note over the A pedal; kick and hats from bar 3; a fill |
| A "glide" | 8 | 0:07 | the bass holds A for all eight bars; above it A minor (add 9) – F/A – G/A – D minor/A, two bars each, and one pad note, E, that belongs to all four (the fifth, a major seventh, a sixth, a ninth). Clap on two and four. The horn enters in bar 5, low: three notes up to a long A, and down to a long F |
| B "carve" | 8 | 0:20 | the bass moves: F – C – D minor – G, two bars each. The horn's main phrase, twice four bars: after a beat's rest, A to a long C, a step down, and a note held six beats; the second time the long note is D |
| C "long slide" | 12 (2 × 6) | 0:34 | the horn and the pad hold D for four bars while the bass steps down F – E – D – C under it: the same note is a sixth, a seventh, the root and a ninth. Then G with the fourth held (bar 5) and resolved (bar 6). At 0:44 the same six bars a minor third up, unprepared: F held over A flat – G – F – E flat, one slide down a third, and the same G, which falls home to A minor. A wetter echo; no back-beat in the first six bars, the clap back for the second six, a snare roll in the last |
| D "pull out" | 8 | 0:55 | the pedal again (A minor – D minor/A – F/A – G/A) and the main phrase, its second half reaching up a fifth to E. A snare on two and four, open hats on every off-beat, and electric-piano chords in fourths pushing on the off-sixteenths |
| tag | 4 | 1:08 | the bass on E, the chord with no third (the fourth and the seventh instead); a repeated-note pulse in eighths, B then D; a fill, and the bass pushing G – A into bar 1 |
| (loop) | | 1:15 | back to A with the full groove and no lead for four bars |

The loop ends open, on the dominant with no third, and restarts on A's downbeat with the whole
rhythm section; the cell, the bass and the kick run straight through the seam, and the echo's
settings are the same on both sides of it.

How the circuit's driving is in it:

- **a sense of speed, motion inside every bar**: 16 attacks a bar from the cell, 7 from the bass,
  a kick on every beat, sixteenth hats; none of it ever stops, in the slide either;
- **phrases that stretch across several bars**: every horn phrase has a note of six beats or more,
  and the two of the slide are held for three and a half bars (6 s);
- **a slow harmonic turn for the long slide**: section A changes chord every two bars over a bass
  that does not move for eight; section C holds the top still while the bass turns under it, one
  step a bar.

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/` (no stored
sample was edited, trimmed, re-pitched or re-encoded, and no new or derived sample was made); the
two `.wav` entries are the game's own samples, defined exactly as the effects' project defines
them, so the bank stores them once (the pulse wave is the effects' `lead_pulse`).

| voice | file | bytes | used for |
|---|---|---|---|
| French horn | `french_horn.brr` | 974 | the lead |
| synth bass | `synth_bass.brr` | 731 | the bass |
| strings | `violin.brr` | 1,172 | the two pad notes (a slow attack) |
| electric-piano chord in fourths | `chord_quartal.brr` | 1,298 | section D's stabs (the sample's tones are the root, the 4th, the flat 7th and the 9th) |
| kick | `kick.brr` | 2,880 | |
| snare | `snare.brr` | 3,600 | section D's back-beat, the fills, the roll |
| closed hat | `closed_hat.brr` | 1,530 | |
| shaker | `shaker.brr` | 1,350 | channel H only |
| crash | `crash_cymbal.brr` | 4,466 | crashes; its entry also carries the noise generator for the open hat |
| the game's pulse wave | `../../samples/lead_pulse.wav` | 0 | the motion cell; the tag's repeated note (resident with the effects) |
| the game's clap | `../../samples/clap.wav` | 0 | the back-beat of A, B and the slide's second half (resident with the effects) |
| **total** | | **18,001** | with the instrument entries the tool counts 18,189 B |

Chosen for clarity at speed: a plucked pulse wave for the cell (a short, bright front on every
sixteenth), a round horn for the lead, strings for the held notes. No bell, chime or mallet.

## Channels

| channel | part |
|---|---|
| A | the lead (French horn); the pulse tag of the last four bars |
| B | bass (dry) |
| C | kick (dry) |
| D | hats, clap or snare, short crashes, the noise open hat |
| E | the pad's held colour note |
| F | the motion cell |
| G | a second pad note a fourth, fifth or ninth from E's (through the slide it glides to each next note); in D the chord stabs |
| H | shaker, claps, long crashes |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race, and events, surface loops and the rivals' voice share the other. So **nothing
structural is on G or H**: the song is complete on A–F, and the cell with channel E's pad note
spells every chord without G. With G and H muted the loop's level falls 0.16 dB (−20.8 to
−20.9 dBFS RMS).

The echo is 112 ms, about one sixteenth at this tempo (106.5 ms), volume 30, feedback 56, through
a low-pass filter (`46 36 24 12 6 4 0 0`): each repeat comes back on the grid and darker. It is on
the horn, the pads, the cell, the stabs and the back-beat; bass, kick and hats are dry. Through
the long slide the echo volume is 40. No sound effect uses noise or the echo.

## The two stings

In the race song's key and tempo, on its voices, complete on A–F. Each starts with a quarter
rest, because the game brings a new song's level up over its first frames.

- **`win_race_j`** (3.25 bars, 5.5 s, no loop point): the motion cell over a rising bass, a bar
  of F and half a bar of G; the horn steps C – D up to E and holds it to the end. The bass arrives
  on A half a bar early with the fourth in the chord; on the next bar line the fourth falls to the
  MAJOR third (the one major tonic in the bank), a crash, and the chord rings for a bar and fades
  into the echo. The held E is the major seventh of F, the sixth of G and the fifth of A.
- **`lose_race_j`** (3.25 bars, 5.5 s, no loop point): one bar of the cell, quietly, and it
  stops. The pad holds a high E while the bass sinks by step, A – G – F, to D: the E is the fifth,
  a sixth, a seventh and at last the ninth of a D minor chord that does not resolve. The horn
  falls C – B – A. No drums. It fades into a longer, wetter echo (volume 40, feedback 70).

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_j songs/race_j:win_race_j songs/race_j:lose_race_j --effects race
song         common      song    echo     free
race_j        34388      3092   14336     9392
win_race_j    34388       394   14336    12090
lose_race_j    34388       192   14336    12292
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 18189 B
with the bank's largest song data + echo (17428 B) and the 512 B margin there is room for 27069 B of the songs' own samples; +8880 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

In ROM the bank adds 4,738 B (the export: 373,838 B compiled, 119,305 B in ROM; 335,774 and
114,567 before it), all in windows 121-124. The ROM is the same size and mapping.

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | RMS dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| A (horn, bars 5–8) | −20.8 | −25.7 | −30.8 | −31.1 | −3.5 |
| B (horn) | −20.7 | −25.5 | −29.4 | −27.2 | −1.8 |
| C, first six (horn) | −20.7 | −26.6 | −29.4 | −24.9 | +0.2 |
| C, second six (horn) | −20.7 | −25.6 | −29.1 | −21.4 | −0.8 |
| D (horn) | −20.8 | −25.6 | −29.2 | −25.3 | −1.4 |
| tag (pulse) | −21.0 | −26.1 | −30.7 | −12.8 | −2.2 |
| the loop | −20.8 | −25.8 | −29.7 | −21.4 | −1.7 |

Against the six race songs of int29, measured the same way (one loop):

| song | RMS dBFS | stereo peak dBFS | energy above 3 kHz dB | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|
| `race_a` | −21.6 | −7.0 | −12.1 | −26.6 | −8.5 | +2.4 |
| `race_b` | −20.5 | −5.0 | −18.3 | −30.8 | −21.5 | −3.1 |
| `race_c` | −20.3 | −5.3 | −11.5 | −25.8 | −6.5 | +2.7 |
| `race_d` | −20.1 | −5.6 | −13.7 | −28.0 | −6.3 | +3.4 |
| `race_e` | −20.8 | −4.6 | −16.5 | −29.3 | −11.5 | +0.1 |
| `race_f` | −21.5 | −5.3 | −11.9 | −27.6 | −7.2 | +1.0 |
| **`race_j`** | **−20.8** | **−4.2** | **−17.2** | **−29.7** | **−21.4** | **−1.7** |

The lead is as round as `race_b`'s (the two roundest of the seven, 10 dB less of their energy
above 3 kHz than the next) and sits under the band: lower than five of the six, 1.4 dB above
`race_b`'s. The loop peaks at −4.2 dBFS, the highest of the seven by 0.4 dB, inside the −3 to
−6 dBFS window; no clipped sample. The second pass measures the same RMS as the first to
0.01 dB. Every written note of the horn, the bass, the cell and both pad parts was pitch-checked
against the score in the render (1,104 notes, the worst 17 cents off, a bass note).

| sting | sounding s | RMS dBFS | stereo peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|
| `win_race_j` | 5.5 | −20.7 | −4.1 | −23.7 | −21.4 | −0.1 |
| `lose_race_j` | 5.7 | −21.3 | −7.9 | −23.1 | −27.0 | −0.5 |
