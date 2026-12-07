# race_e (PINE RIDGE): the guitar-pop race song, and its two stings

Bank: `race_e` + `win_race_e` + `lose_race_e`, all 44 race effects.

This replaces the first `race_e` (141 BPM in 12/8, D mixolydian, the horn-call theme). It is a new
composition, written for the owner's request for "a driving and English country roads vibe" on
PINE RIDGE, in the manner of 1960s British guitar pop. It was written from a genre-level style
guide only (devices, section lengths, an arrangement plan). Every note is original: no melody,
riff, bass line or progression-with-melody of any existing piece is used. The lead, riff, bass
and counter-line phrases are exported as scale degrees and durations in `mml/*.melody.json`, for
a melody similarity check.

The owner listened to the preview (ROM `7d6a4dff`) and chose it for the game on 2026-12-06: "that came
out really well. Fold it in." It is in the game from int27, unchanged from the preview. A melody
similarity check against the style survey's readable vocal openings flagged nothing; the longest
shared run was three intervals.

## The song

156 BPM (tick 8 ms), straight eighths, D major. A 4-bar intro, then a 52-bar loop (79.9 s).

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 | 0:00 | the riff alone, bass and riff guitar an octave apart; then the band, the cornet on the riff's push |
| verse 1 | 8 | 0:06 | the riff over D – D – C – D – D – D – C G – D (the flat VII); a soft trumpet chants off the beat on the fifth and the blue seventh; cornet punches in the gaps |
| chorus 1 | 8 | 0:18 | the lift: the trumpet up a register, in long notes on the beat, over G(add9) – D(sus4→3) twice, then G – E (the major II) – A(sus4) – A; the bass in a two-beat gallop, tambourine sixteenths, the back-beat kept; a second trumpet a third or sixth under the last four bars |
| link | 2 | 0:31 | the riff again, the cornet on its flat-seventh push (with the chorus, a ten-bar phrase) |
| verse 2 | 8 | 0:34 | the verse; the cornet answers in the gaps, and the last phrase climbs |
| bridge | 8 | 0:46 | the French horn over D – C – G – D with D held in the bass and piano chords off the beat; then F (the flat III) – C – G – A, the bass back in its gallop |
| riff break | 8 | 0:58 | a guitar lead over the verse: one two-bar idea three times, half of every phrase left empty |
| chorus 2 | 8 | 1:11 | the chorus again |
| turnaround | 2 | 1:23 | two stop-time hits on C, one on A, a drum fill |
| (loop) | | 1:26 | back to verse 1, the full band |

The loop ends open, on the dominant, and restarts on the verse's downbeat with the whole band.
Every pitched part rests from the second beat of the last bar, so no note or release tail is
held over the jump; the drums' fill runs up to it.

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/` (no stored
sample was edited, trimmed, re-pitched or re-encoded, and no new sample was made); the two `.wav`
entries are the game's own effect samples, defined exactly as the effects define them, so the
bank stores them once.

| voice | file | bytes | used for |
|---|---|---|---|
| trumpet | `trumpet.brr` | 2,171 | the verse and chorus lead; the cornet on channel G (punches, answers, the line under the chorus); the win's lead; the lose's second line |
| French horn | `french_horn.brr` | 974 | the bridge lead; the lose's lead; the win's second line |
| electric guitar | `electric_guitar.brr` | 2,054 | the rhythm guitar's eighth-note arpeggios (a muted envelope in the verses, a ringing one in the chorus and bridge); the riff break's lead |
| distortion guitar | `distortion_guitar.brr` | 2,711 | the riff guitar, an octave above the bass |
| upright bass | `upright_bass.brr` | 902 | the bass |
| electric-piano chords | `chord_quartal.brr` 1,298, `chord_m7.brr` 1,442 | 2,740 | the "piano": the quartal sample on A is G add9 and D sus4, on E it is A sus4, on B it is A add9; the minor-7th sample on B is D6, and so on for every sixth chord |
| kick | `kick.brr` | 2,880 | |
| snare | `snare.brr` | 3,600 | |
| closed hat | `closed_hat.brr` | 1,530 | hat eighths |
| shaker | `shaker.brr` | 1,350 | the tambourine: on two and four in the verses, sixteenths in the chorus and bridge; the win's roll |
| crash | `crash_cymbal.brr` | 4,466 | crashes; its entry also carries the noise generator for the open hat |
| the game's tom | `../../samples/tom.wav` | 0 | fills (resident with the effects) |
| the game's clap | `../../samples/clap.wav` | 0 | claps on channel H (resident with the effects) |
| **total** | | **25,378** | with the instrument entries the tool counts 25,584 B |

No longer loaded in this bank: the saxophone, the clarinet, the major-7th and half-diminished
chord samples (the first `race_e` and its stings used them).

## Channels

| channel | part |
|---|---|
| A | the lead: trumpet (verses, choruses), French horn (bridge), electric guitar (riff break) |
| B | bass |
| C | kick, snare, toms |
| D | hats, the tambourine, crashes, the noise open hat |
| E | rhythm guitar |
| F | riff guitar (intro, verses, link, riff break, turnaround); the piano chords (chorus, bridge) |
| G | the cornet: punches, answers, the line a third or sixth under the chorus's second half |
| H | tambourine off-beats, claps |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race, and events, surface loops and the rivals' voice share the other. So **nothing
structural is on G or H**: the song is complete on A–F (lead, bass, two drum channels, rhythm
guitar, riff or chords). With G and H muted the loop's level does not move (−20.8 dBFS RMS
either way).

Echo and FIR are the first `race_e`'s: 96 ms, volume 28, feedback 34, the same filter as every
race song. No sound effect uses noise, so the effects never mute the open hat.

## The two stings

In the race song's key and tempo, on its voices, complete on A–F.

- **`win_race_e`** (3.5 bars, 5.4 s, no loop point): half a bar of the riff, its flat-seventh
  push landing on C (the flat VII), then G (IV) and D with the fourth held over it; the fourth
  falls to the third on the last chord, a ninth in the piano chord, a tambourine roll, and a cold
  stop. Trumpet lead; the French horn's second line is on G.
- **`lose_race_e`** (3 bars with the fade, 4.6 s, no loop point): half-time; the bass falls by
  semitones, D – C♯ – C – B – B♭, under a held D chord, through G and G minor (the borrowed iv)
  to D with a ninth; the horn follows it down, 3 – 2 – 1, then 6 – ♭6 – 5. One tom, one soft
  cymbal. The last chord fades. Its echo is 96 ms (the first `lose` here used 128 ms), which is
  where most of this bank's new headroom comes from.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_e songs/race_e:win_race_e songs/race_e:lose_race_e --effects race
song         common      song    echo     free
race_e        41783      2154   12288     4983
win_race_e    41783       288   12288     6849
lose_race_e    41783       202   12288     6935
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 25584 B
with the bank's largest song data + echo (14442 B) and the 512 B margin there is room for 30055 B of the songs' own samples; +4471 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

| song | free in int26 | free now | least allowed |
|---|---|---|---|
| `race_e` | 3,302 B | **4,983 B** | 512 |
| `win` | 4,632 B | **6,849 B** | 512 |
| `lose` | 646 B | **6,935 B** | 512 |

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | RMS dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| verse 1 (trumpet) | −20.4 | −26.3 | −29.0 | −13.0 | +0.5 |
| chorus 1 (trumpet) | −21.0 | −25.9 | −28.9 | −8.1 | +0.3 |
| verse 2 (trumpet) | −20.4 | −26.2 | −29.0 | −11.6 | +0.2 |
| bridge (French horn) | −20.5 | −26.4 | −29.0 | −23.4 | +0.9 |
| riff break (guitar) | −20.4 | −26.4 | −29.1 | −22.3 | +0.3 |
| chorus 2 (trumpet) | −21.0 | −26.0 | −28.9 | −8.1 | +0.2 |
| the loop | −20.8 | −26.4 | −29.3 | −11.5 | +0.1 |

Against the six race songs of int26, measured the same way: the lead's share of energy above
3 kHz is −11.5 dB against −8.5 to −4.9 (the roundest lead of the seven by 3 dB), and it sits
+0.1 dB over the band, A-weighted, against +1.0 to +4.6 (the lowest of the seven by 0.9 dB).

The loop peaks at −4.6 dBFS (−4.5 in the ROM's recording), no clipped sample. The second pass
measures the same RMS as the first to 0.01 dB. Every written note of an eighth or longer in the
lead, the bass, both guitars and the cornet was pitch-checked against the score in the render
(1,104 notes, the worst 11 cents off).

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| `win_race_e` | −19.3 | −4.3 | −21.6 | −6.6 | +2.2 |
| int26's `win` in this bank | −17.9 | −4.4 | −18.5 | −6.1 | +2.8 |
| `lose_race_e` | −19.6 | −5.2 | −23.7 | −23.3 | +3.0 |
| int26's `lose` in this bank | −19.2 | −6.5 | −21.6 | −22.5 | +2.9 |
