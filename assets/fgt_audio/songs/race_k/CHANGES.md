# race_k (OLD TOWN COBBLESTONE): the cinematic jazz-funk race song, and its two stings

Bank: `race_k` + `win_race_k` + `lose_race_k`, all 44 race effects. The ninth bank; song id 12.

**A preview.** OLD TOWN COBBLESTONE is not in the game yet. Until it is, GRAND CIRCUIT (circuit
5) plays this song so that it can be heard in a real race with the real effects; that remap is
PREVIEW ONLY (`game/forge_gt/main.asm` `fgt_track_song`, the README's circuit table and the
tests' copies of it are each marked). GRAND CIRCUIT's own song, `race_d`, is still in the ROM in
its own bank. Nobody has listened to this song yet: what follows is what the notes are meant to
do and what was measured, not what was heard.

A new composition for a low-grip cobblestone street circuit that winds through an old town and
opens onto a marble plaza, in the manner of 1970s–80s cinematic jazz-funk, with 1960s film-theme
writing and medium-tempo bossa and samba. It was written from a genre-level style guide only
(devices, section lengths, an arrangement plan). Every note is original: no melody, riff, bass
line or progression-with-melody of any existing piece is used. The lead, riff, bass, guitar and
counter-line phrases are exported as scale degrees and durations in `mml/*.melody.json`, for a
melody similarity check.

The MML was written out by the composer's score script (the score as data: every part on a
sixteenth-note grid, checked for semitone and minor-ninth meetings between the parts before it
was written). The three `.mml` files here are the source.

## The song

153.8 BPM (`#Timer 65`, a tick of 8.125 ms), straight sixteenths, A dorian; the plaza is in G
major. A 4-bar intro, then a 44-bar loop (68.6 s). A bar is 1.56 s.

The groove runs at the full tempo and never stops for the tune; the tune moves at half that
speed, one to four notes a bar, and lands early (an eighth before the bar, with the chords'
pushes).

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 | 0:00 | the cell alone: bass, kick and snare, sixteenth shaker; the muted guitar from bar 2; the electric-piano chords and a vibraphone answer from bar 3 |
| A1 | 8 | 0:06 | the theme on a soft trumpet: a call up a fifth and a step more, landing early and held, then the same call settling on the tonic, over Am9 – Am6 on a held A; then F – Em – Dm6 – E7, the line falling by step and the fourth over E held and resolved |
| A2 | 8 | 0:18 | the theme again, recoloured: F/A and A9sus under it, one half-step side-step by the whole band in bar 4; a vibraphone answers in the held notes; the last phrase climbs to the seventh of D9 |
| plaza | 14 | 0:31 | G major, the French horn, one phrase of six bars and eight. Gmaj9 – G6/9 – Cmaj9 with the raised fourth held five beats – Bm7 – E7; then Am7 – D9 and a chain of ii–V cells falling by whole steps, C♯m7♭5 F♯7 – Bm7 E9 – Am7 D9 – Gm7 C9, one long note a bar over it; the line lifts back onto Fmaj9 and holds seven beats (the two bars of stretch), then E7. The bass in a samba cell, hats in eighths with an open hat off the beat, a string pad, the chords in the echo and the echo turned up |
| break | 4 | 0:53 | A dorian again: stop-time hits on the pushes (trumpet on top), a three-against-four figure in bars 2 and 4; the bass cell and the shaker run on |
| A3 | 6 | 0:59 | the theme, shortened; a second trumpet a third under it |
| turnaround | 4 | 1:08 | ii–V cells a beat each sliding down by half steps (Dm7 G9 C♯m7 F♯9 – Cm7 F9 Bm7 E9), the trumpet falling by semitones through them, A – G♯ – G – F♯ – F; B♭9, E7, a drum fill |
| (loop) | | 1:14 | back to A1, the full band, the theme starting on the note the falling line was heading for |

The loop ends open, on the dominant. Every pitched part rests from the second beat of the last
bar, so no note or release tail is held over the jump; the drums' fill runs up to it.

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/` (no stored
sample was edited, trimmed, re-pitched or re-encoded, and no new or derived sample was made).
The three `.wav` entries are the game's own effect samples, defined exactly as the effects
define them, so the bank stores them once.

| voice | file | bytes | used for |
|---|---|---|---|
| trumpet | `trumpet.brr` | 2,171 | the A sections' lead, kept between D4 and C5 (D5 on two of the break's hits) with a soft attack; the second trumpet on channel G; the win's lead |
| French horn | `french_horn.brr` | 974 | the plaza's lead; the lose's lead |
| upright bass | `upright_bass.brr` | 902 | the bass |
| electric-piano chords | `chord_m7.brr` 1,442, `chord_maj7.brr` 1,154, `chord_m7b5.brr` 722, `chord_quartal.brr` 1,298 | 4,616 | the chords, on ONE voice. Each sample is a four-note voicing; over the bass they spell the song's harmony: the major seventh on C is Am9; the half-diminished on F♯ is Am6 and D9, on G♯ E7(♭9), on D both B♭9 and E7(♭9, ♯5); the minor seventh on A is Fmaj9, on B Gmaj9; the fourths on A are A9sus |
| electric guitar | `electric_guitar.brr` | 2,054 | the muted guitar: single sixteenths in the gaps of the bass cell; the lose's quarter notes |
| violin | `violin.brr` | 1,172 | the plaza's pad; the lose's falling line |
| kick | `kick.brr` | 2,880 | |
| snare | `snare.brr` | 3,600 | the back-beat; ghosted at a lower rate |
| shaker | `shaker.brr` | 1,350 | sixteenths, the last of each beat accented |
| closed hat | `closed_hat.brr` | 1,530 | the plaza's eighths |
| crash | `crash_cymbal.brr` | 4,466 | one at the top of the loop and one at the plaza; its entry also carries the noise generator for the open hat |
| the game's vibraphone bar | `../../samples/bell.wav` | 0 | the answers on channel G (resident with the effects) |
| the game's cross-stick | `../../samples/rim.wav` | 0 | the ghosted rim (resident with the effects) |
| the game's tom | `../../samples/tom.wav` | 0 | fills (resident with the effects) |
| **total** | | **25,715** | with the instrument entries the tool counts 26,037 B |

## Channels

| channel | part |
|---|---|
| A | the lead: trumpet (A sections, break, turnaround), French horn (plaza) |
| B | bass |
| C | kick, snare, cross-stick, toms |
| D | shaker; hats and the open hat in the plaza; crash |
| E | electric-piano chords |
| F | muted guitar; the string pad in the plaza |
| G | vibraphone answers; a second trumpet under the lead (plaza's last eight bars, break, A3, turnaround) |
| H | a cross-stick pattern |

Sound effects take H first and then G, and mute the song there; the engine holds one of them
for the whole race, and events, surface loops and the rivals' voice share the other. So
**nothing structural is on G or H**: the song is complete on A–F (lead, bass, two percussion
channels, chords, guitar or pad). With G and H muted the loop's level moves by 0.1 dB (−20.9
against −20.8 dBFS RMS).

**The echo.** One unit, 96 ms (a sixteenth at this tempo is 97.5 ms, so each repeat returns on
the grid), volume 26, feedback 30, through the same low-pass filter as every race song. Only the
lead and channel G are in it in the A sections; the bass, the drums, the shaker, the guitar and
the chords are dry. For the plaza the chords and the pad are sent to it as well and its volume
rises to 36 (`\evol`); both go back at the break. The delay length never changes. No sound
effect uses noise, so the effects never mute the open hat.

## The two stings

In the race song's key and tempo, on its voices, complete on A–F. Each opens with a
quarter-note rest (0.39 s): the game brings a new song's level up over its first 15 frames.

- **`win_race_k`** (5.9 s with its closing rest, no loop point): a rising unison pickup (bass,
  guitar and trumpet, three eighths), two bars of the race's cell over Dmaj9 and E13sus, and the
  tonic turned major with its ninth, pushed and held, a crash on it. The trumpet's line is the
  theme's call ending a major third above the tonic instead of a minor one.
- **`lose_race_k`** (5.5 s with its closing rest, no loop point): half-time. One bass note a bar
  under a guitar in quarter notes; an inner line on the strings falls by semitones, A – G♯ – G –
  F♯, under a held horn note; the horn steps down and stops on the ninth of an A minor sixth
  chord, unresolved. A floor tom, two cross-sticks, one soft cymbal.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_k songs/race_k:win_race_k songs/race_k:lose_race_k --effects race
song         common      song    echo     free
race_k        42236      3654   12288     3030
win_race_k    42236       500   12288     6184
lose_race_k    42236       230   12288     6454
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 26037 B
with the bank's largest song data + echo (15942 B) and the 512 B margin there is room for 28555 B of the songs' own samples; +2518 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

In ROM the bank adds 4,859 B to the audio export (119,426 B against 114,567): most of its
samples are already in ROM for the other race banks. The export still sits in windows 1-2 and
121-124; the ROM's size and mapping are unchanged.

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | RMS dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| A1 (trumpet) | −21.1 | −27.5 | −30.0 | −13.5 | +1.1 |
| A2 (trumpet) | −21.0 | −27.1 | −29.9 | −11.7 | +0.4 |
| plaza (French horn) | −20.1 | −26.4 | −28.9 | −20.9 | +1.1 |
| break (trumpet) | −21.4 | −27.3 | −30.5 | −10.6 | −0.6 |
| A3 (trumpet) | −21.2 | −27.4 | −30.6 | −12.2 | −0.3 |
| turnaround (trumpet) | −21.6 | −27.3 | −30.5 | −18.1 | −0.3 |
| the loop | −20.8 | −27.0 | −29.8 | −14.3 | +0.5 |

Against the six race songs of int29, measured the same way (lead's energy above 3 kHz / lead
over band, A-weighted): `race_a` −8.5 / +2.3, `race_b` −21.6 / −3.1, `race_c` −6.5 / +2.7,
`race_d` −6.3 / +3.3, `race_e` −11.5 / +0.1, `race_f` −7.2 / +1.0, **`race_k` −14.3 / +0.5**:
rounder than every lead but NEON HARBOR's horn, and lower against its band than every lead but
that one and PINE RIDGE's.

The loop peaks at −5.4 dBFS, no clipped sample. The second pass measures the same RMS as the
first to 0.001 dB (the echo does not build up). Every written note of an eighth or longer in the
lead, the bass, the guitar, the pad and channel G was pitch-checked against the score in the
render (354 notes, the worst 10 cents off).

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| `win_race_k` | −20.1 | −4.9 | −24.7 | −11.9 | +1.2 |
| `lose_race_k` | −20.8 | −6.0 | −24.0 | −22.3 | +3.1 |

(Each sting over its first four bars, 6.24 s, its opening and closing rests included.)
