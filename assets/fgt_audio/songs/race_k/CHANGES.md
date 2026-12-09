# race_k (SEVEN ARCHES, the old town circuit): the cinematic jazz-funk race song, and its two stings

Bank: `race_k` + `win_race_k` + `lose_race_k`, all 44 race effects. The ninth bank; song id 12.

**A preview.** SEVEN ARCHES (OLD TOWN COBBLESTONE in these notes' first version) is not in this
branch's game. Until it is, GRAND CIRCUIT (circuit 5) plays this song so that it can be heard in
a real race with the real effects; that remap is PREVIEW ONLY (`game/forge_gt/main.asm`
`fgt_track_song`, the README's circuit table and the tests' copies of it are each marked).
GRAND CIRCUIT's own song, `race_d`, is still in the ROM in its own bank.

A composition for a low-grip cobblestone street circuit that winds through an old town and
opens onto a marble plaza, in the manner of 1970s–80s cinematic jazz-funk, with 1960s film-theme
writing and medium-tempo bossa and samba. It was written from a genre-level style guide only
(devices, section lengths, an arrangement plan). Every note is original: no melody, riff, bass
line or progression-with-melody of any existing piece is used. The lead, riff, bass, guitar and
counter-line phrases are exported as scale degrees and durations in `mml/*.melody.json`, for a
melody similarity check.

The MML was written out by the composer's score script (the score as data: every part on a
sixteenth-note grid, checked for semitone and minor-ninth meetings between the parts before it
was written). The three `.mml` files here are the source.

## The extension (2026-12-08): the loop is 84 bars, 131.0 s

The owner played the circuit, liked the song, and asked for a longer loop: a race there takes
four to six minutes, and the first version's 68.6 s came round four to six times. The loop is
now **84 bars, 131.0 s**, so a race hears it about twice.

- **Kept, note for note:** the first version's 44 bars (A1, A2, the plaza, the break, A3, the
  turnaround) and the intro, with their voices, levels, echo, tempo and key. The score's events
  for those bars are the same events (checked one by one); A3 and the turnaround are 40 bars
  later. The two stings are unchanged, byte for byte.
- **New: 40 bars between the break and A3**, in six sections (the table below): a second theme
  and a breakdown (arcade 1 and 2), a two-trumpet riff in D dorian, a four-bar lift, the first
  theme in C dorian on the French horn (A4), and four bars on a held E that bring the theme
  home. Each is in a key the song had not been in, and each is reached by a cadence, not a cut.
- **What it cost.** Song data 5,318 B (3,654 before); the bank still has **1,366 B** of audio
  RAM free with the race effects (3,030 before; the least allowed is 512). No sample was
  dropped, the echo is the same 96 ms, and nothing was shortened. The one trade is in how the
  song is written down: on the bass, chord and guitar channels a bar that is another bar's
  figure on a different root now calls that bar's subroutine under the driver's transpose
  (`_+3 !b2 … _0`). The notes played are the same ones (each of the 1,377 notes on those three
  channels was compared in a render against the same score written without the transposes);
  it saves 600 B. Written without it the song would also fit, with 766 B free.
- **A side effect to know about.** Because the song's bytes changed, the driver reads them at
  slightly different moments within a tick, and notes of the kept sections start up to two
  output samples (0.06 ms) earlier or later than in the first version. The notes, their order,
  lengths and levels are the same; section by section the kept bars measure the same to 0.1 dB.

## The song

153.8 BPM (`#Timer 65`, a tick of 8.125 ms), straight sixteenths, A dorian. A 4-bar intro, then
the 84-bar loop. A bar is 1.56 s.

The groove runs at the full tempo and never stops for the tune; the tune moves at half that
speed, one to four notes a bar, and lands early (an eighth before the bar, with the chords'
pushes).

| section | bars | starts at (first pass) | | what happens |
|---|---|---|---|---|
| intro | 4 | 0:00 | kept | the cell alone: bass, kick and snare, sixteenth shaker; the muted guitar from bar 2; the electric-piano chords and a vibraphone answer from bar 3 |
| A1 | 8 | 0:06 | kept | the theme on a soft trumpet: a call up a fifth and a step more, landing early and held, then the same call settling on the tonic, over Am9 – Am6 on a held A; then F – Em – Dm6 – E, the line falling by step and the fourth over E held and resolved |
| A2 | 8 | 0:18 | kept | the theme again, recoloured: F/A and A9sus under it, one half-step side-step by the whole band in bar 4; a vibraphone answers in the held notes; the last phrase climbs to the seventh of D9 |
| plaza | 14 | 0:31 | kept | G major, the French horn, one phrase of six bars and eight. Gmaj9 – G6/9 – Cmaj9 with the raised fourth held five beats – Bm7 – E9; then Am7 – D9 and a chain of ii–V cells falling by whole steps, C♯m7♭5 F♯7 – Bm7 E9 – Am7 D9 – Gm7 C9, one long note a bar over it; the line lifts back onto Fmaj9 and holds seven beats, then E9. The bass in a samba cell, hats in eighths with an open hat off the beat, a string pad, the chords in the echo and the echo turned up |
| break | 4 | 0:53 | kept | A dorian again: stop-time hits on the pushes (trumpet on top), a three-against-four figure in bars 2 and 4; the bass cell and the shaker run on |
| arcade 1 | 8 | 0:59 | **new** | a second theme, and a breakdown. The break's dominant falls to F instead of A. A three-three-two figure on one note that steps down, four times (on C, on C again reaching up, on A, on G rising), on the vibraphone, over F – Em – F – Em – Dm9 – G13sus – Cmaj9 – E. Only the bass cell, the shaker, a kick and a cross-stick, and one long electric-piano chord a bar, in the echo |
| arcade 2 | 8 | 1:11 | **new** | the second theme on the trumpet, an octave lower, with the whole band back (a crash, the snare, the guitar, the pushed chords); the vibraphone answers in the held notes; its last chord is A9 instead of E |
| riff | 8 | 1:24 | **new** | D dorian, Dm9 and Dm6 in turn. Two trumpets a fourth or fifth apart on one two-bar figure (root, fifth, seventh, off the beat, then the dorian sixth) and three variations of its second bar; no long notes |
| lift | 4 | 1:36 | **new** | a held G under G13sus and G9sus; the French horn climbs C – D – F, a trumpet a third under it; a short fill |
| A4 | 8 | 1:43 | **new** | the first theme in C dorian on the French horn (the mode shift: the lift's G resolves to C minor, not C major), a trumpet answering in its held notes; the continuation runs A♭ – Gm, then F and E turn it towards home |
| pedal | 4 | 1:55 | **new** | a held E: A minor over it, then the suspended dominant, A minor, the dominant. The trumpet steps up A – B – C – D, a second trumpet a sixth under it; a snare build |
| A3 | 6 | 2:01 | kept | the theme at home, shortened; a second trumpet a third under it |
| turnaround | 4 | 2:11 | kept | ii–V cells a beat each sliding down by half steps (Dm7 G9 C♯m7 F♯9 – Cm7 F9 Bm7 E9), the trumpet falling by semitones through them, A – G♯ – G – F♯ – F; B♭9, E7, a drum fill |
| (loop) | | 2:17 | | back to A1, the full band, the theme starting on the note the falling line was heading for |

The loop ends open, on the dominant. Every pitched part rests from the second beat of the last
bar, so no note or release tail is held over the jump; the drums' fill runs up to it.

The keys: A dorian – G major (plaza) – A dorian (break) – F and C major (arcade) – D dorian
(riff) – C dorian (A4) – A dorian. Every move is a cadence: E to F (the dominant falling to the
flat sixth), A9 to Dm9, G to C minor, F – E to A.

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/` (no stored
sample was edited, trimmed, re-pitched or re-encoded, and no new or derived sample was made).
The three `.wav` entries are the game's own effect samples, defined exactly as the effects
define them, so the bank stores them once. The extension added no voice.

| voice | file | bytes | used for |
|---|---|---|---|
| trumpet | `trumpet.brr` | 2,171 | the lead of the A sections, arcade 2, the riff and the pedal, kept between D4 and C5 with a soft attack (D5 five times in the loop, never longer than two and a half beats); the second trumpet on channel G; the win's lead |
| French horn | `french_horn.brr` | 974 | the lead of the plaza, the lift and A4; the lose's lead |
| upright bass | `upright_bass.brr` | 902 | the bass |
| electric-piano chords | `chord_m7.brr` 1,442, `chord_maj7.brr` 1,154, `chord_m7b5.brr` 722, `chord_quartal.brr` 1,298 | 4,616 | the chords, on ONE voice. Each sample is a four-note voicing; over the bass they spell the song's harmony: the major seventh on C is Am9, on F Dm9 and G13sus; the half-diminished on F♯ is Am6 and D9, on G♯ E9, on B Dm6 and the suspended E, on D both B♭9 and E7(♭9, ♯5); the minor seventh on A is Fmaj9, on B Gmaj9; the fourths on A are A9sus |
| electric guitar | `electric_guitar.brr` | 2,054 | the muted guitar: single sixteenths in the gaps of the bass cell; the lose's quarter notes |
| violin | `violin.brr` | 1,172 | the plaza's pad; the lose's falling line |
| kick | `kick.brr` | 2,880 | |
| snare | `snare.brr` | 3,600 | the back-beat; ghosted at a lower rate |
| shaker | `shaker.brr` | 1,350 | sixteenths, the last of each beat accented |
| closed hat | `closed_hat.brr` | 1,530 | the plaza's eighths |
| crash | `crash_cymbal.brr` | 4,466 | four a loop (the top, the plaza, arcade 2, A4); its entry also carries the noise generator for the open hat |
| the game's vibraphone bar | `../../samples/bell.wav` | 0 | the lead of arcade 1; the answers on channel G (resident with the effects) |
| the game's cross-stick | `../../samples/rim.wav` | 0 | the ghosted rim; arcade 1's back-beat (resident with the effects) |
| the game's tom | `../../samples/tom.wav` | 0 | fills (resident with the effects) |
| **total** | | **25,715** | with the instrument entries the tool counts 26,037 B |

(A correction to this file's first version: the half-diminished sample on a dominant's third is
that dominant's NINTH chord, with a natural ninth. The chord under the theme's cadence is E9
after its suspension, not E7 with a flat ninth as these notes first called it. The notes have
not changed; the name has.)

## Channels

| channel | part |
|---|---|
| A | the lead: trumpet; French horn in the plaza, the lift and A4; vibraphone in arcade 1 |
| B | bass |
| C | kick, snare, cross-stick, toms |
| D | shaker; hats and the open hat in the plaza; crash |
| E | electric-piano chords |
| F | muted guitar; the string pad in the plaza (silent in arcade 1) |
| G | vibraphone answers; the second trumpet |
| H | a cross-stick pattern |

Sound effects take H first and then G, and mute the song there; the engine holds one of them
for the whole race, and events, surface loops and the rivals' voice share the other. So
**nothing structural is on G or H**: the song is complete on A–F (lead, bass, two percussion
channels, chords, guitar or pad). With G and H muted the loop's level moves by 0.2 dB (−21.0
against −20.8 dBFS RMS); what goes is the answers and the lower trumpet of the riff.

**The echo.** One unit, 96 ms (a sixteenth at this tempo is 97.5 ms, so each repeat returns on
the grid), volume 26, feedback 30, through the same low-pass filter as every race song. Only the
lead and channel G are in it in the A sections; the bass, the drums, the shaker, the guitar and
the chords are dry. For the plaza the chords and the pad are sent to it as well and its volume
rises to 36 (`\evol`); for arcade 1 the chords are sent and it rises to 32; both go back
afterwards. The delay length never changes. No sound effect uses noise, so the effects never
mute the open hat.

## The two stings

Unchanged by the extension. In the race song's key and tempo, on its voices, complete on A–F.
Each opens with a quarter-note rest (0.39 s): the game brings a new song's level up over its
first 15 frames.

- **`win_race_k`** (5.9 s with its closing rest, no loop point): a rising unison pickup (bass,
  guitar and trumpet, three eighths), two bars of the race's cell over Dmaj9 and E13sus, and the
  tonic turned major with its ninth, pushed and held, a crash on it. The trumpet's line is the
  first theme's call ending a major third above the tonic instead of a minor one; that theme is
  still the song's hook, so the quote stands.
- **`lose_race_k`** (5.5 s with its closing rest, no loop point): half-time. One bass note a bar
  under a guitar in quarter notes; an inner line on the strings falls by semitones, A – G♯ – G –
  F♯, under a held horn note; the horn steps down and stops on the ninth of an A minor sixth
  chord, unresolved. A floor tom, two cross-sticks, one soft cymbal.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_k songs/race_k:win_race_k songs/race_k:lose_race_k --effects race
song         common      song    echo     free
race_k        42236      5318   12288     1366
win_race_k    42236       500   12288     6184
lose_race_k    42236       230   12288     6454
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 26037 B
with the bank's largest song data + echo (17606 B) and the 512 B margin there is room for 26891 B of the songs' own samples; +854 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

In ROM the audio export is 121,090 B: 1,664 B more than with the first version of the song,
6,523 B more than int29's eight banks. It still sits in windows 1-2 and 121-124; the ROM's size
and mapping are unchanged.

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | RMS dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| A1 (trumpet) | −21.1 | −27.5 | −30.0 | −13.5 | +1.1 |
| A2 (trumpet) | −21.0 | −27.1 | −29.9 | −11.7 | +0.3 |
| plaza (French horn) | −20.1 | −26.4 | −28.9 | −20.9 | +1.1 |
| break (trumpet) | −21.4 | −27.3 | −30.5 | −10.6 | −0.6 |
| arcade 1 (vibraphone) | −21.8 | −30.0 | −32.3 | −20.2 | +1.6 |
| arcade 2 (trumpet) | −20.8 | −27.3 | −30.4 | −13.1 | 0.0 |
| riff (trumpet) | −20.6 | −26.7 | −30.0 | −12.9 | −0.1 |
| lift (French horn) | −20.8 | −25.9 | −29.1 | −23.4 | −0.4 |
| A4 (French horn) | −20.6 | −26.5 | −29.2 | −24.4 | +0.8 |
| pedal (trumpet) | −20.9 | −26.4 | −29.4 | −11.1 | +0.1 |
| A3 (trumpet) | −21.2 | −27.4 | −30.6 | −12.2 | −0.3 |
| turnaround (trumpet) | −21.6 | −27.3 | −30.5 | −18.1 | −0.3 |
| the loop | −20.8 | −27.1 | −29.9 | −14.7 | +0.4 |

(The seven kept rows are the first version's figures to 0.1 dB.) Against the six race songs of
int29, measured the same way (lead's energy above 3 kHz / lead over band, A-weighted): `race_a`
−8.5 / +2.3, `race_b` −21.6 / −3.1, `race_c` −6.5 / +2.7, `race_d` −6.3 / +3.3, `race_e`
−11.5 / +0.1, `race_f` −7.2 / +1.0, **`race_k` −14.7 / +0.4**: rounder than every lead but NEON
HARBOR's horn, and lower against its band than every lead but that one and PINE RIDGE's.

The loop peaks at −5.3 dBFS, no clipped sample. The second pass measures the same RMS as the
first to 0.001 dB (the echo does not build up). The longest stretch in which the six music
voices are all quiet is 86 ms (the breakdown included), so nothing in the song reads as an
ending. Every written note of an eighth or longer in the lead, the bass, the pad and channel G
was pitch-checked against the score in the render (655 notes, the worst 10 cents off).

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| `win_race_k` | −20.1 | −4.9 | −24.7 | −11.9 | +1.2 |
| `lose_race_k` | −20.8 | −6.0 | −24.0 | −22.3 | +3.1 |

(Each sting over its first four bars, 6.24 s, its opening and closing rests included.)
