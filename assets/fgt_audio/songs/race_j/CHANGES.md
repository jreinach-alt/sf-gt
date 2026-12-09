# race_j (ICE MIRROR): the atmospheric electronic race song, and its two stings

Bank: `race_j` + `win_race_j` + `lose_race_j`, all 44 race effects. A NEW bank, the ninth, and a
new song id (`race_j` = 12, the last): no earlier id moved. The circuit is the frozen lake, ICE
MIRROR in the game (GLACIER ICE LAKE while it was being built).

**A preview.** The circuit is not on this branch. Until the song moves to it, the per-circuit
table plays this song on PINE RIDGE (circuit 1, and its revisit), so it can be heard in a real
race with the real effects. That remap is PREVIEW ONLY: PINE RIDGE's own song is `race_e`, which
stays in the ROM, and the remap comes out when `race_j` moves to its circuit
(`game/forge_gt/main.asm` `fgt_track_song`, the README's circuit table, the tests' circuit maps;
each place is marked).

"Sideslip Meridian" is a new composition for a frozen lake: grip is low, the car slides sideways
for long stretches, the turns are long and sweeping. It is in the manner of late-1990s atmospheric
electronic dance-pop and electronic instrumental film music, and was written from a genre-level
style guide only (devices, section lengths, an arrangement plan). Every note is original: no
melody, riff, bass line, drum signature or progression-with-melody of any existing piece is used.
The lead, hook, riff, bass-ostinato and counter-line phrases are exported as scale degrees and
durations in `mml/*.melody.json`, for a melody similarity check.

**The extended loop (2026-12-08).** The owner played the circuit with the first version (a 40-bar
loop of 68.2 s) and liked the song; a race there takes four to six minutes, so the loop is now
**84 bars, 143.1 s**, heard about twice a race. The first loop's sections are all here, unchanged
and in their order; 44 new bars stand between its long slide and its last section. The stings
are unchanged. Nobody has listened to the new bars yet: what follows is what is written and what
was measured.

## The song

140.8 BPM (tick 8.875 ms), straight sixteenths, A natural minor. A 4-bar intro, then an 84-bar
loop (143.1 s). A bar is 1.70 s.

The idea is a fast surface over a floor that turns slowly. Three things run through the song: a
kick on every beat (it rests for four bars, once); a bass that plays off the beat and lands on
each bar's root an eighth early; and one sixteenth-note motion cell on a plucked pulse wave, whose
rhythm is the same in every bar and whose low note comes round every third sixteenth (five times
a bar against the kick's four). Only its four tones follow the harmony, which changes once every
one to eight bars.

| section | bars | starts at (first pass) | | what happens |
|---|---|---|---|---|
| intro | 4 | 0:00 | kept | the cell, the bass and a high string note over the A pedal; kick and hats from bar 3; a fill |
| A "glide" | 8 | 0:07 | kept | the bass holds A for all eight bars; above it A minor (add 9) – F/A – G/A – D minor/A, two bars each, and one pad note, E, that belongs to all four (the fifth, a major seventh, a sixth, a ninth). Clap on two and four. The horn enters in bar 5, low: three notes up to a long A, and down to a long F |
| B "carve" | 8 | 0:20 | kept | the bass moves: F – C – D minor – G, two bars each. The horn's main phrase, twice four bars: after a beat's rest, A to a long C, a step down, and a note held six beats; the second time the long note is D |
| C "long slide" | 12 (2 × 6) | 0:34 | kept | the horn and the pad hold D for four bars while the bass steps down F – E – D – C under it: the same note is a sixth, a seventh, the root and a ninth. Then G with the fourth held and resolved. At 0:44 the same six bars a minor third up, unprepared: F held over A flat – G – F – E flat, one slide down a third, and the same G. A wetter echo; no back-beat in the first six bars, the clap back for the second six, a snare roll in the last. (The first loop's G fell home to A minor; here it goes on to D minor) |
| E "second line" | 8 | 0:55 | **new** | a two-chord vamp, D minor (9) and A minor (7), two bars each, a snare on two and four. The horn's second phrase starts ON the beat with its long note, where the main phrase starts after a rest: E held, a step down to C, and a long A; then D held, up to F, and a long E. Six beats of rest after each |
| E2 "second line, answered" | 8 | 1:08 | **new** | the same phrase; in its rests the tag's pulse voice answers (three repeated notes, then down by step). The second half a step lower, over F and G, answered again. Open hats on every off-beat |
| F "open water" | 8 | 1:22 | **new** | the kick stops for four bars. The bass holds F; above it F – G/F – A minor/F – G/F, a pad note (G) common to all, a wetter echo. At 1:29 the kick comes back, and the horn plays two long notes a step apart |
| G "carve again" | 8 | 1:35 | **new** | the main phrase, note for note as B has it, over other chords: A minor – E minor – F – G. Each half is answered by the pulse voice on the tag's own two notes, B and D. Clap on two and four |
| H "climb" | 12 | 1:49 | **new** | the bass steps UP, D – E – F – G, two bars each, under the pad's held E (a ninth, the root, a major seventh, a sixth). The horn climbs with it, A – B – C – D, in notes of two bars, each arriving a beat early. Then G with the fourth held and resolved, as both halves of the slide end, and a snare roll. Clap, then snare, then open hats |
| D "pull out" | 8 | 2:10 | kept | the pedal again (A minor – D minor/A – F/A – G/A) and the main phrase, its second half reaching up a fifth to E. A snare on two and four, open hats on every off-beat, and electric-piano chords in fourths pushing on the off-sixteenths |
| tag | 4 | 2:23 | kept | the bass on E, the chord with no third (the fourth and the seventh instead); a repeated-note pulse in eighths, B then D; a fill, and the bass pushing G – A into bar 1 |
| (loop) | | 2:30 | | back to A with the full groove and no lead for four bars |

The loop ends as the first version did: open, on the dominant with no third, restarting on A's
downbeat with the whole rhythm section; the cell, the bass and the kick run straight through the
seam, and the echo's settings are the same on both sides of it.

### What the extension adds, and what it keeps

Kept, note for note: the intro, A, B, C, D and the tag, their sounds, the tempo, the key, the
mix and the voice plan. One thing in them changed: the bass's two-note push out of C lands on D
(the second line's first chord) where it landed on A.

New (bars 29 to 72):

- **a second theme** (E, E2). It is built to be the main phrase's opposite: it starts on the beat
  where the main phrase starts after a rest, its long note comes first where the main phrase's
  comes last, and it sits over a two-chord vamp where the main phrase sits over four chords. It is
  as plain as the first: four notes a half.
- **answers.** The pulse voice that only the tag had now answers the horn in its rests, in E2 and
  in G, so the tag's voice is heard coming before the tag arrives.
- **a breakdown and rebuild** (F). The one place the kick rests; the cell and the bass do not.
- **the hook re-harmonised** (G). The main phrase a second time before D, over chords it has not
  had, so its third statement (D, over the pedal) is still not a repeat.
- **the slide's mirror** (H). The long slide holds the top and lets the bass fall; the climb holds
  the top and lets the bass rise, and ends on the slide's own cadence.

The main phrase is stated three times a loop (B, G, D), each over different harmony; the second
line twice; so the phrase the player is left with is the one the owner approved.

How the circuit's driving is in it:

- **a sense of speed, motion inside every bar**: 16 attacks a bar from the cell, 7 from the bass,
  a kick on every beat, sixteenth hats; the cell and the bass never stop, in the slide, the open
  water or the climb;
- **phrases that stretch across several bars**: every horn phrase has a note of five beats or
  more, the two of the slide are held three and a half bars (6 s), and the climb is six notes of
  two bars each;
- **a slow harmonic turn for the long slide**: A, F and D change chord over a bass that does not
  move for eight bars; C and H hold the top still while the bass turns under it, a step every bar
  or two.

## The voices

Unchanged by the extension. Every `.brr` is a byte copy of the library file of the same name in
`../../library/` (no stored sample was edited, trimmed, re-pitched or re-encoded, and no new or
derived sample was made); the two `.wav` entries are the game's own samples, defined exactly as
the effects' project defines them, so the bank stores them once (the pulse wave is the effects'
`lead_pulse`).

| voice | file | bytes | used for |
|---|---|---|---|
| French horn | `french_horn.brr` | 974 | the lead |
| synth bass | `synth_bass.brr` | 731 | the bass |
| strings | `violin.brr` | 1,172 | the two pad notes (a slow attack) |
| electric-piano chord in fourths | `chord_quartal.brr` | 1,298 | section D's stabs (the sample's tones are the root, the 4th, the flat 7th and the 9th) |
| kick | `kick.brr` | 2,880 | |
| snare | `snare.brr` | 3,600 | the back-beat of E, E2, the climb's second half and D; the fills, the rolls |
| closed hat | `closed_hat.brr` | 1,530 | |
| shaker | `shaker.brr` | 1,350 | channel H only |
| crash | `crash_cymbal.brr` | 4,466 | crashes; its entry also carries the noise generator for the open hat |
| the game's pulse wave | `../../samples/lead_pulse.wav` | 0 | the motion cell; the answers; the tag's repeated note (resident with the effects) |
| the game's clap | `../../samples/clap.wav` | 0 | the back-beat of A, B, the slide's second half, G and the climb's first four bars (resident with the effects) |
| **total** | | **18,001** | with the instrument entries the tool counts 18,189 B |

Chosen for clarity at speed: a plucked pulse wave for the cell (a short, bright front on every
sixteenth), a round horn for the lead, strings for the held notes. No bell, chime or mallet.

## Channels

| channel | part |
|---|---|
| A | the lead (French horn); the pulse voice of the answers and of the tag |
| B | bass (dry) |
| C | kick (dry) |
| D | hats, clap or snare, short crashes, the noise open hat |
| E | the pad's held colour note |
| F | the motion cell |
| G | a second pad note a fourth, fifth or ninth from E's (through the slide and the climb it glides to each next note); in D the chord stabs |
| H | shaker, claps, long crashes |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race, and events, surface loops and the rivals' voice share the other. So **nothing
structural is on G or H**: the song is complete on A–F, and the cell with channel E's pad note
spells every chord without G. The answers are on channel A with the horn, not on G, so a race
does not lose them. With G and H muted the loop's level falls 0.17 dB (−20.9 to −21.0 dBFS RMS).

The echo is 112 ms, about one sixteenth at this tempo (106.5 ms), volume 30, feedback 56, through
a low-pass filter (`46 36 24 12 6 4 0 0`): each repeat comes back on the grid and darker. It is on
the horn, the pads, the cell, the stabs and the back-beat; bass, kick and hats are dry. Through
the long slide and the open water the echo volume is 40. No sound effect uses noise or the echo.

## The two stings

Unchanged by the extension (the same bytes): neither quotes a phrase of the loop. In the race
song's key and tempo, on its voices, complete on A–F. Each starts with a quarter rest, because
the game brings a new song's level up over its first frames.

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
race_j        34388      5008   14336     7476
win_race_j    34388       394   14336    12090
lose_race_j    34388       192   14336    12292
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 18189 B
with the bank's largest song data + echo (19344 B) and the 512 B margin there is room for 25153 B of the songs' own samples; +6964 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

The longer loop is 1,916 B more song data (3,092 to 5,008 B); `race_j` has 7,476 B free where it
had 9,392. No trade was needed: no sample dropped, the echo as it was. In ROM the bank adds
6,655 B (the export: 375,755 B compiled, 121,222 B in ROM; 335,774 and 114,567 before the bank),
all in windows 121-124. The ROM is the same size and mapping.

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | | RMS dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|
| A (horn, bars 5–8) | kept | −20.8 | −25.7 | −30.8 | −31.1 | −3.5 |
| B (horn) | kept | −20.7 | −25.5 | −29.4 | −27.2 | −1.8 |
| C, first six (horn) | kept | −20.7 | −26.6 | −29.4 | −24.9 | +0.2 |
| C, second six (horn) | kept | −20.7 | −25.6 | −29.1 | −21.4 | −0.8 |
| E (horn) | new | −21.1 | −26.3 | −30.0 | −22.7 | −1.4 |
| E2 (horn, pulse answers) | new | −20.9 | −25.8 | −29.5 | −19.1 | −1.4 |
| F (horn, bars 5–8) | new | −21.1 | −26.6 | −31.9 | −25.0 | −3.9 |
| G (horn, pulse answers) | new | −20.7 | −25.2 | −29.1 | −22.4 | −1.5 |
| H (horn) | new | −20.9 | −25.3 | −29.0 | −26.0 | −1.4 |
| D (horn) | kept | −20.8 | −25.6 | −29.2 | −25.3 | −1.4 |
| tag (pulse) | kept | −21.0 | −26.1 | −30.7 | −12.8 | −2.2 |
| the loop | | −20.9 | −25.8 | −29.7 | −21.9 | −1.7 |

The first four bars of F, with the kick out, are 1.2 dB under the rest (−22.0 dBFS RMS): the one
dip in the loop.

Against the six race songs of int29, measured the same way (one loop):

| song | RMS dBFS | stereo peak dBFS | energy above 3 kHz dB | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|
| `race_a` | −21.6 | −7.0 | −12.1 | −26.6 | −8.5 | +2.4 |
| `race_b` | −20.5 | −5.0 | −18.3 | −30.8 | −21.5 | −3.1 |
| `race_c` | −20.3 | −5.3 | −11.5 | −25.8 | −6.5 | +2.7 |
| `race_d` | −20.1 | −5.6 | −13.7 | −28.0 | −6.3 | +3.4 |
| `race_e` | −20.8 | −4.6 | −16.5 | −29.3 | −11.5 | +0.1 |
| `race_f` | −21.5 | −5.3 | −11.9 | −27.6 | −7.2 | +1.0 |
| **`race_j`** (84 bars) | **−20.9** | **−4.2** | **−16.9** | **−29.7** | **−21.9** | **−1.7** |
| `race_j` as first written (40 bars) | −20.8 | −4.2 | −17.2 | −29.7 | −21.4 | −1.7 |

The extension did not move the song's level, its peak, or where the lead sits. The lead is as
round as `race_b`'s (the two roundest of the seven, 10 dB less of their energy above 3 kHz than
the next) and sits under the band: lower than five of the six, 1.4 dB above `race_b`'s. The loop
peaks at −4.2 dBFS, the highest of the seven by 0.4 dB, inside the −3 to −6 dBFS window; no
clipped sample. The second pass measures the same RMS as the first to 0.01 dB. Every written
note of the horn, the pulse answers, the bass, the cell and both pad parts was pitch-checked
against the score in the render (2,198 notes, the worst 17 cents off, a bass note). All eight
channels are 16,896 ticks long with the loop point at tick 768.

| sting | sounding s | RMS dBFS | stereo peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|
| `win_race_j` | 5.5 | −20.7 | −4.1 | −23.7 | −21.4 | −0.1 |
| `lose_race_j` | 5.7 | −21.3 | −7.9 | −23.1 | −27.0 | −0.5 |
