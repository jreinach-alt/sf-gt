# race_g (AIRPORT TARMAC CIRCUIT): the guitar-rock-over-funk race song, and its two stings

Bank: `race_g` + `win_race_g` + `lose_race_g`, all 44 race effects. A NEW bank, the ninth, at the
end of `banks.json`; `race_g` is a new song id, 12, at the end of the song list. No existing id
moved.

A new composition for the AIRPORT TARMAC CIRCUIT (broad, fast runway straights, then tight
sections where the cars weave between cones), in the manner of late-1980s–90s instrumental guitar
rock over a 1970s–90s funk rhythm section. It was written from a genre-level style guide only
(devices, section lengths, an arrangement plan). Every note is original: no melody, hook, riff,
bass line, drum pattern or progression-with-melody of any existing piece is used. The lead, hook,
riff, bass-ostinato and counter-line phrases are exported as scale degrees and durations in
`mml/*.melody.json`, for a melody and riff similarity check.

**A preview. Nobody has listened to it.** Everything below is a measurement made with the real
driver or the emulator, or what the writing is meant to do.

**The circuit is not in the game yet.** For the preview ROM only, circuit 3, RED MESA, plays
`race_g` (`fgt_track_song`, `game/forge_gt/main.asm`), so the song is heard in a real race under
the real effects. RED MESA's own `race_c` stays in the ROM, in its own bank, under its own id,
unplayed meanwhile. When the AIRPORT TARMAC CIRCUIT lands, it takes `race_g` and RED MESA goes
back to `race_c`.

## The song

147.06 BPM (tick 8.5 ms), straight sixteenths, A minor: dorian in the cones (the D9 chord and the
lead's F sharp), the flat VI and flat VII in the lift. A 4-bar intro, then a 42-bar loop (68.5 s).

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 | 0:00 | the pedal bass in eighths and a gallop chug on a muted guitar, hats, one electric-piano stab a bar; the beat in bar 3; bar 4 is a stop (one hit, the bass, the chord and a crash left to ring) with a drum pick-up |
| A1 runway | 8 | 0:07 | the hook on the lead guitar: two-bar cells, three pick-up notes into a long note bent up into (the fourth, then the second; then the fifth), over an A pedal under Am – G – F – G; the fourth cell closes it, up to the seventh and down the scale to A; the chug moves with the chords, a clean guitar plays the arpeggio in eighths |
| B cones | 8 | 0:20 | the same tempo, the groove changed: a syncopated two-bar riff, slap bass and muted guitar an octave apart, over Am7 – D9 \| Am7 – G, with chromatic walk-ups; sixteenth hats with one open hat a bar; the lead in short clipped cells, electric-piano chords in its gaps; the eighth bar is the stop again, then a pick-up |
| A2 runway | 8 | 0:33 | the hook again; the bass in a gallop, the arpeggio in sixteenths, the chug with an octave on the fourth beat, a second guitar a third to a sixth under the lead |
| C lift | 6 | 0:46 | F – G – Am – F(♯11) – G – E7 altered: the lead in long notes climbing in thirds, the guitar's roots left to ring, held electric-piano chords, open hats off the beat; the sixth bar is three hits (3 + 3 + 2) and a walk up |
| D break | 4 | 0:55 | the riff again, thinned: bass and drums, then the guitar and the chords; four short lead phrases, bent notes, no runs |
| A3 runway | 8 | 1:02 | the hook with everything; the last bar walks up E – F♯ – G – G♯ under a one-bar fill |
| (loop) | | 1:15 | back to A1 on a crash |

The loop ends on the dominant's walk-up and restarts on the hook's downbeat with the whole band.
The lead, the arpeggio and the hats are out by the third beat of the last bar; the bass and the
rhythm guitar walk up to the bar line and the fill runs to it.

What comes from the style guide's data and what was supplied from genre practice: the guide gives
the hook-led form, the long lead notes over a sixteenth-note engine, the minor-modal vamp over a
pedal with open chords, the stop bar, the altered turnaround, the six-bar lift. Its sources print
no drums, no bass under the guitar-rock scores, no pads and no effects. Supplied here: both drum
grooves (a straight back-beat with pushed kicks on the runway; a kick locked to the riff's
syncopation in the cones) and their fills; the slap bass's pedal, gallop and riff; the chug, the
arpeggio and the electric-piano stabs; the organ pad; the echo.

## The voices

Every `.brr` is the library file of the same name in `../../library/`, referenced in place (no
stored sample was edited, trimmed, re-pitched or re-encoded, and no new or derived sample was
made); the two `.wav` entries are the game's own effect samples, defined exactly as the effects
define them, so the bank stores them once.

| voice | file | bytes | used for |
|---|---|---|---|
| distortion guitar | `distortion_guitar.brr` | 2,711 | the lead (a 10 ms attack, a slow fall, late vibrato); the second guitar under it; the rhythm guitar (a short muted envelope for the chug and the riff, a ringing one in the lift) |
| electric guitar | `electric_guitar.brr` | 2,054 | the clean arpeggio of the runway sections |
| slap bass | `slap_bass.brr` | 1,001 | the bass |
| electric-piano chords | `chord_m7.brr` 1,442, `chord_m7b5.brr` 722 | 2,164 | the stabs and held chords: the minor-seventh sample on A is Am7, and over an F bass F major 9; on E it is G6, and over F the lift's sharp-eleventh chord; the half-diminished sample on F sharp is D9, on D it is E7 with a flat ninth and a sharp fifth |
| rock organ | `rock_organ.brr` | 1,271 | the pad, low in the mix |
| kick | `kick.brr` | 2,880 | |
| snare | `snare.brr` | 3,600 | |
| closed hat | `closed_hat.brr` | 1,530 | hats, accented and soft |
| crash | `crash_cymbal.brr` | 4,466 | crashes; its entry also carries the noise generator for the open hat |
| the game's tom | `../../samples/tom.wav` | 0 | fills (resident with the effects) |
| the game's clap | `../../samples/clap.wav` | 0 | claps on channel H (resident with the effects) |
| **total** | | **21,677** | with the instrument entries the tool counts 21,941 B |

## Channels

| channel | part |
|---|---|
| A | the lead guitar |
| B | slap bass |
| C | kick, snare, toms |
| D | hats, crashes, the noise open hat |
| E | rhythm guitar: the chug (runway), the riff (cones, break), ringing roots (lift) |
| F | the clean arpeggio (runway); electric-piano chords (intro, cones, lift, break) |
| G | a second guitar under the lead (A2, lift, A3) |
| H | organ pad (runway, lift); claps on two and four (cones, break) |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race, and events, surface loops and the rivals' voice share the other. So **nothing
structural is on G or H**: the song is complete on A–F (hook, bass, two drum channels, rhythm
guitar, chords). With G and H muted the loop's level moves by 0.4 dB (−20.4 to −20.8 dBFS RMS).
The second runway's build is on A–F too: the bass's gallop, the arpeggio's sixteenths and the
chug's octave do not depend on the second guitar.

**The echo:** 96 ms, about one sixteenth at this tempo (102 ms), volume 30, feedback 44, through
a low-pass filter (`62 36 18 8 4 0 0 0`), so each repeat is darker than the last. On the lead, the
second guitar, the arpeggio, the electric-piano chords and the pad; the bass, the drums and the
rhythm guitar are dry. An eighth-note echo (208 ms) would have cost 26.6 KB of audio RAM against
12.3 KB and read as a repeated note; the stings use the same delay a little wetter. No sound
effect uses noise or echo.

## The two stings

In the race song's key and tempo, on its voices, complete on A–F. One-shot, no loop point, no
tempo change (the bank tool times a sting from its ticks).

- **`win_race_g`** (3 bars and a tail, 5.7 s): the hook's first cell over the runway groove; a
  walk up, B – C♯ – D in the lead over E – F♯ – G♯ in the bass; one hit on A major with the ninth
  (the one place the tonic turns major), the lead on the fifth, the second guitar on the major
  third, a crash; the chord fades into the echo.
- **`lose_race_g`** (3 bars and a tail, 5.7 s): half-time, no drums after the first hit. One bare
  hit on A; then G6 and F major 9 over a bass that falls by semitones, A – G♯ – G – F♯ – F – E, to
  A minor, where the lead's last note is the second; the lead is one low line, E – D – B. Each
  chord is held longer than the one before (12, 16 and 20 sixteenths): a written slowing-down.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_g songs/race_g:win_race_g songs/race_g:lose_race_g --effects race
song         common      song    echo     free
race_g        38140      3868   12288     6912
win_race_g    38140       686   12288    10094
lose_race_g    38140       206   12288    10574
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 21941 B
with the bank's largest song data + echo (16156 B) and the 512 B margin there is room for 28341 B of the songs' own samples; +6400 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

In ROM the new bank adds 5,250 B (42,899 B compiled: its drums, its guitars, its chord samples and
the effects are bytes other banks already hold). The export is 119,817 B in ROM; the cartridge's
size and mapping are unchanged.

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | RMS dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| A1 runway | −20.5 | −25.2 | −27.6 | −12.3 | +1.5 |
| B cones | −21.9 | −27.7 | −31.8 | −12.4 | −1.9 |
| A2 runway | −19.9 | −24.3 | −27.5 | −12.3 | −0.5 |
| C lift | −19.4 | −24.5 | −26.9 | −12.0 | +1.3 |
| D break | −21.4 | −26.6 | −28.8 | −11.7 | +2.0 |
| A3 runway | −20.0 | −24.4 | −27.6 | −12.3 | −0.4 |
| the loop | −20.4 | −25.2 | −28.1 | −12.2 | +0.2 |

Against the six race songs of int29, measured the same way (channel A against the rest, one
loop):

| song | RMS dBFS | peak dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band dB (RMS / A-weighted) |
|---|---|---|---|---|---|---|
| race_a | −21.6 | −7.0 | −24.6 | −26.6 | −8.5 | −3.6 / +2.3 |
| race_b (its hook is a bell on channel F) | −20.5 | −5.0 | −26.0 | −30.8 | −21.6 | −9.1 / −3.1 |
| race_c | −20.3 | −5.3 | −24.0 | −25.8 | −6.5 | −4.5 / +2.7 |
| race_d | −20.1 | −5.6 | −26.4 | −28.1 | −6.3 | −7.6 / +3.3 |
| race_e | −20.8 | −4.6 | −26.4 | −29.3 | −11.5 | −8.1 / +0.1 |
| race_f | −21.5 | −5.3 | −25.1 | −27.6 | −7.2 | −5.2 / +1.0 |
| **race_g** | **−20.4** | **−5.0** | **−25.2** | **−28.1** | **−12.2** | **−4.9 / +0.2** |

The lead guitar has less of its energy above 3 kHz than any other guitar, trumpet or saxophone
lead in the game (only `race_b`'s French horn is rounder), and it sits level with the band,
A-weighted, where the others' leads are 1.0 to 3.3 dB over it (`race_e`'s +0.1). Its top note is
G5: an eighth and a quarter note in the hook, one half note in the lift.

The loop peaks at −5.0 dBFS, no clipped sample. The second pass measures the same RMS as the first
to 0.01 dB (the echo does not build up). Every written note of a sixteenth or longer in the lead,
the bass, both guitars, the arpeggio and the pad was pitch-checked against the score in the render
(1,273 notes read, the worst 7 cents off).

A music voice always has a live envelope, the stop bars included (the bass, the chord and a crash
ring through them): the game's tests find "the driver stopped the song" by all six music voices
being at rest, so a bar of plain silence reads as a stopped song.

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| `win_race_g` | −21.3 | −5.9 | −24.6 | −12.1 | +3.0 |
| `lose_race_g` | −22.7 | −5.6 | −28.8 | −17.4 | +3.5 |

The MML is written by a score script (kept with the review material, not in the repository):
one subroutine a distinct bar, the channels calling them section by section.
