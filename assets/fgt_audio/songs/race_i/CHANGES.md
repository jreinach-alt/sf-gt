# race_i (CONCRETE DAM & RESERVOIR, in the game GREYWALL DAM): the mechanical-pop race song, and its two stings

Bank: `race_i` + `win_race_i` + `lose_race_i`, all 44 race effects. A NEW bank, the ninth, at
the end of `banks.json`; `race_i` is song id 12, at the end of the song list. No earlier bank or
id moved.

A new composition, "Slab Count", written for a circuit that is not in the game yet: a road over
long concrete slabs, along a dam wall and beside a huge reservoir. It is in the manner of
1970s–80s mechanical electronic pop and 1990 dark synth-pop. It was written from a genre-level
style guide only (devices, section lengths, an arrangement plan); the guide's sources had almost
no drums, bass style, synth layers or effects, so that arrangement is this song's own. Every
note is original: no melody, hook, riff, bass line, drum pattern or progression-with-melody of
any existing piece is used. The lead, riff, bass-ostinato and counter-line phrases are exported
as scale degrees and durations in `mml/*.melody.json`, for a melody and riff similarity check.

**A preview.** For the preview ROM only, circuit 0 (SUNSET BAY) plays `race_i`
(`game/forge_gt/main.asm` `fgt_track_song`), so the song can be heard in a real race with the
real effects. When the circuit lands, `race_i` moves to it and SUNSET BAY goes back to `race_a`,
whose bank is still in the ROM, unchanged.

**The extension (2026-12-08).** The owner played the preview and liked the song; a race on this
circuit takes four to six minutes, and he asked for a loop of 180 to 240 s made with new music,
not with repeats. The loop was 40 bars (70.1 s); it is now **112 bars (196.2 s)**. The first 40
bars, sections A to E, are the song as he heard it: the same notes, sounds, tempo, key and mix
(their MML differs only in how repeats are packed; rendered, the two match in every octave band
to 0.01 dB). Sections F to K are new. The stings did not change. "What the extension added"
below lists the new material.

## The song

137.0 BPM (tick 9.125 ms), straight sixteenths, A natural minor. A 4-bar intro, then a 112-bar
loop (196.2 s).

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| intro | 4 | 0:00 | the pulse alone, sixteenths on A; hats; the kick; the figure and a snare fill |
| A | 8 | 0:07 | the pulse, the figure and the drums: A minor, two bars on G (the flat VII) and back; from bar 5 a pad and the figure doubled an octave up |
| B | 8 | 0:21 | **the first theme**: the slow upper line, a French horn in notes of one to two bars, over Am – F – G – Am (i – flat VI – flat VII – i), the pad holding fifths |
| C | 12 | 0:35 | the lift: every pitched voice a minor third up, in C minor. Four bars on a C pedal while the pad moves above it (a bare fifth, the fourth, the seventh); then A flat, C minor, E flat and B flat. The line falls by step in two-bar notes, then holds one note for four bars. The layer on G changes every four bars: the figure an octave up, a sine arpeggio in eighths, a second horn a fifth under the line |
| D | 4 | 0:56 | the breakdown: the pulse goes on; the figure and the snare drop out. A with no third, then B flat, the flat II; a noise riser and a snare build |
| E | 8 | 1:03 | everything: Am – F – C – G, the line climbing by step to G, and a one-bar turnaround, F then G |
| **F** | 8 | 1:17 | *new.* The second riff section: Am – C – G – Am. The pad's voice plays a short chord on every off-beat eighth (the stabs) instead of holding; no line, until a pickup on the last beat |
| **G** | 16 | 1:31 | *new.* **The second theme**: a pickup on beat four into a note of nearly two bars, C – B – E, falling back to A; twice eight bars, over F – G – Am, then (1:45) over F – G – C – G, rising to G and ending open on D. A rim click where the snare was for the first eight bars; the full snare, claps and a sine arpeggio for the second |
| **H** | 16 | 1:59 | *new.* The home root turned major. Eight bars on an A pedal: the horn's C sharp says "major" (the figure plays no third here), the pad moves above the bass (D over A, G over A), the snare falls on beat three only. Then (2:13) G – D – A with the full back-beat and open hats, the line rising B – D – F sharp and settling on E |
| **I** | 12 | 2:27 | *new.* The long breakdown and rebuild. Four bars of the pulse, a pad and one kick: the first theme's two notes, E – F, an octave down. Then one thing at a time: hats and the figure (2:34), the kick (2:38), the snare and a move to F and C (2:41), a snare build and a riser |
| **J** | 12 | 2:48 | *new.* The second lift, up a fourth: the second theme in D minor, over B flat – C – Dm, reaching the line's top note, A, as D minor arrives (2:55). Then F and B flat under one note held four bars, a second horn a fourth under it |
| **K** | 8 | 3:09 | *new.* The first theme once more over Am – F – C – G, with the stabs: its first phrase as in B, its climb as in E. A one-bar turnaround, F then G |
| (loop) | | 3:23 | back to A: the pulse unbroken, the figure, the kick and a crash |

One low pulse and one figure run the whole loop. Neither changes its rhythm; each is only moved
to the root of the chord (the figure's last note is the chord's own third). What changes is
around them: the layers, the harmony, the mode, the key. No major V anywhere: A minor is reached
from G, from F then G, and from B flat, a semitone above it; C minor by a cold step; D minor
from C, its flat VII; and A major from G, its flat VII.

- **The pulse** (channel B): sixteen sixteenths a bar on the chord's root, half the step
  sounded and half silent, the off-beat eighth the loud one so that it pumps against the kick.
  It plays all 116 bars.
- **The figure** (channel F): two bars, eight notes a bar, inside a sixth. Bar 1 is root, the
  fifth below, root, the second; then root, fifth, root, fifth. Bar 2 ends on the chord's third
  instead. It rests on beats two and four, where the snare is. It is silent only in the two
  breakdowns (D, and the first four bars of I).
- **The upper line** (channel A): 57 of the 112 bars have a new note (51 %), never more than
  two in a bar. It is silent through A, through F but for a pickup, and for eight bars of I. Its range is E4 to A5; the
  two low notes are the breakdown's, and without them it is A4 to A5. Every held note is a tone
  of the chord it lands on, and several are tied across a chord change.
- **The two themes.** The first (B, E, K; a fragment in I) enters on beat two and moves by a
  semitone: E – F and back. The second (G; lifted in J) enters with a pickup on beat four,
  re-struck, and moves in an arch: down a semitone, up a fourth, down by step to the tonic.

## What the extension added

| | kept from the first version | new |
|---|---|---|
| form | A – B – C – D – E, bar for bar, at the head of the loop | F – G – H – I – J – K after it: 72 bars |
| pulse and figure | the same cell and the same two-bar figure, unchanged | moved to three more roots: D minor, D major, A major |
| line | the first theme (B, E) and the lift's line (C) | the second theme (G); its lift to D minor (J); the major line of H; the first theme an octave down (I) and recombined (K) |
| harmony | A minor, the lift to C minor, B flat as the flat II | Am – C – G (F); F – G – Am and F – G – C – G (G); A major with G and D, and two slash chords over an A pedal (H); a second lift, up a fourth to D minor, again left through B flat (J) |
| pad's voice | held fifths | off-beat stabs in F and K (the same sample, a short envelope, dry) |
| drums | kick on four, snare on two and four, sixteenth hats, noise open hat, crash, risers | a rim click for the snare (G, first half); the snare on beat three only (H, first half); a three-step rebuild (I) |
| layer on G | figure an octave up, sine arpeggio, second horn | the same three, on the new sections' chords |
| samples | six library samples, four of the game's own | one more of the game's own, the rim click: no bytes |
| echo | 224 ms, an eighth note | unchanged |
| stings | `win_race_i`, `lose_race_i` | unchanged (they quote the figure and the pulse, which did not change) |

**The echo was kept at 224 ms.** The longer song needed 1,170 B more song data (3,142 B against
1,972 B). With the 224 ms echo the bank had 3,201 B free, so the extension fits with 2,023 B
free and the 512 B margin intact, and the sound the owner approved did not have to change. The
room came from packing, not from a trade: a repeated bar of the pulse or the figure is a loop,
a transpose is written once a chord, seven bars of the usual hat pattern are one subroutine,
and the arpeggio and the clap bar are subroutines. 2.6 times the bars take 1.6 times the
bytes. The 112 ms echo remains a one-line way to 16 KB more, unused.

## The voices

Every `.brr` is a byte copy of the library file of the same name in `../../library/` (no stored
sample was edited, trimmed, re-pitched or re-encoded, and no new or derived sample was made).
The five `.wav` entries are the game's own effect samples, defined exactly as the effects define
them, so the bank stores each once and the song plays it for nothing.

| voice | file | bytes | used for |
|---|---|---|---|
| synth bass | `synth_bass.brr` | 731 | the pulse |
| French horn | `french_horn.brr` | 974 | the upper line; the second line under it (channel G); both stings' lead |
| rock organ | `rock_organ.brr` | 1,271 | the pad and the stabs. The sample holds a root and its fifth, so one voice is an open fifth. Its entry also carries the noise generator: the open hat, the crash and the risers are noise, not samples |
| kick | `kick.brr` | 2,880 | four on the floor |
| snare | `snare.brr` | 3,600 | two and four, fills, the builds |
| closed hat | `closed_hat.brr` | 1,530 | sixteenths, the off-beat eighth accented |
| the game's 25 % pulse wave | `../../samples/lead_pulse.wav` | 0 | the figure, plucked (resident with the effects) |
| the game's sine | `../../samples/sine.wav` | 0 | the arpeggio on channel G (resident with the effects) |
| the game's tom | `../../samples/tom.wav` | 0 | fills (resident with the effects) |
| the game's clap | `../../samples/clap.wav` | 0 | claps on channel H (resident with the effects) |
| the game's rim click | `../../samples/rim.wav` | 0 | the second theme's back-beat (resident with the effects); added with the extension |
| **total** | | **10,986** | with the instrument entries the tool counts 11,172 B |

This is the smallest race bank: its common data is 27,371 B against 37,626 to 43,838 B. The
room goes to the echo.

## Channels

| channel | part |
|---|---|
| A | the slow upper line (French horn) |
| B | the pulse, sixteenths; no echo |
| C | kick; the fills' toms; the breakdowns' snare builds; no echo |
| D | hats, snare, the rim click, the noise open hat, crash and risers; no echo |
| E | the pad (rock organ); in F and K the off-beat stabs, with no echo |
| F | the figure (pulse wave); no echo |
| G | the rotating layer: the figure an octave up (A 5–8, C 1–4, E 5–8, F 5–8, H 9–16, J 1–4, K 5–8), a sine arpeggio in eighths (C 5–8, E 1–4, G 9–16, H 1–8, I 9–12, J 5–8, K 1–4), a second horn (C 9–12, J 9–12) |
| H | claps on two and four |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race, and events, surface loops and the rivals' voice share the other. So **nothing
structural is on G or H**: the song is complete on A–F (line, pulse, kick, hats and snare, pad
or stabs, figure). With G and H muted the loop's level moves by 0.14 dB (−20.19 against
−20.05 dBFS RMS). No sound effect uses the noise generator, so an effect never takes the open
hat or the crash. The pulse never rests for longer than half a sixteenth, so the song is never
silent for a frame, let alone ten.

## The echo

224 ms (EDL 14; 28,672 B of audio RAM), volume 34, feedback 50, FIR `44 36 24 14 6 4 0 0`.

- **One eighth note.** An eighth at this tempo is 219 ms, so a repeat lands on the next eighth,
  5 ms late. Every other song's echo is 80 to 128 ms; this is the longest in the game, on
  purpose: the upper line moves once a bar or less, and its repeats are what give it distance.
- **Only on the slow things.** Echo is on for the upper line, the pad and the layer on G. The
  pulse, the figure, the stabs, the kick, the snare, the hats and the claps are dry, so the
  grid stays hard.
- **Darker each time.** The filter is the low-pass `race_b` uses (0 dB at 250 Hz, −2.6 dB at
  3 kHz, −10.8 dB at 8 kHz), applied on every pass. Measured on the line alone, after a note
  ends: the first repeat is 11 to 14 dB under the note, each later one 7 to 9 dB under the last.
- The second pass measures the same level as the first to 0.001 dB, so it does not build up.
- **What it costs.** 28,672 B, twice `race_b`'s. It fits because the bank's own samples are
  11 KB: five of the song's voices are samples the effects already keep in audio RAM.
- The stings use the same 224 ms: the win at volume 38, feedback 56; the lose at volume 40,
  feedback 64, where one horn note is left to it.

An earlier listening test in this project found that a 240 ms delay at a high level read as a
repeated note rather than as space. This one is at a moderate level, through the low-pass, and
only on parts that move slowly; the owner has played the preview with it. If it is ever wanted
shorter, `#EchoLength 112` (one sixteenth) is a one-line change that leaves 16 KB free.

## The two stings

Unchanged by the extension. In the race song's key and tempo, on its voices, complete on A–F.
No loop point. Each is an eighth's rest and then 3 bars (600 ticks, 5.48 s). The rest is for the
game: it brings a new song's level up over its first dozen frames, so whatever is on a song's
first tick sounds about 20 dB down (measured from the ROM: full level 0.2 s in). With the rest,
the sting's first beat is heard whole.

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
race_i        27371      3142   28672     2023
win_race_i    27371       400   28672     4765
lose_race_i    27371       172   28672     4993
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 11172 B
with the bank's largest song data + echo (31814 B) and the 512 B margin there is room for 12683 B of the songs' own samples; +1511 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

| song | free before the extension | free now | least allowed |
|---|---|---|---|
| `race_i` | 3,201 B | **2,023 B** | 512 |
| `win` | 4,773 B | **4,765 B** | 512 |
| `lose` | 5,001 B | **4,993 B** | 512 |

(The stings lost 8 B each: the rim click's entry in the bank's common data.)

In ROM the export is 119,351 B: 114,567 B in int29, 118,267 B with the first version of this
bank (+3,700 B), and +1,084 B more for the extension. It is inside the windows the export
already had (region a 65,273 of 65,280 B, region b 54,078 of 131,072 B; regions c, d and e
still empty). The cartridge's size and mapping are unchanged.

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, first pass. "Over the band": that channel alone against all the others, A-weighted.

| section | RMS dBFS | A-weighted dBFS | line (A), A-weighted dBFS | line's energy above 3 kHz dB | line over the band dB | figure (F), A-weighted dBFS | figure over the band dB |
|---|---|---|---|---|---|---|---|
| intro | −23.2 | −33.3 | | | | −35.4 | +1.9 |
| A | −20.4 | −27.7 | | | | −29.6 | +3.3 |
| B | −19.8 | −25.4 | −29.5 | −22.8 | −1.9 | −29.9 | −2.6 |
| C (the lift) | −19.9 | −24.6 | −28.9 | −19.6 | −2.3 | −28.7 | −1.8 |
| D (the breakdown) | −22.7 | −28.1 | −31.9 | −20.7 | −1.6 | | |
| E | −19.7 | −25.3 | −29.5 | −18.8 | −2.3 | −29.7 | −2.2 |
| F (the stabs) | −20.2 | −26.5 | | | | −29.4 | +0.6 |
| G (the second theme) | −19.9 | −25.7 | −29.7 | −22.6 | −1.7 | −29.9 | −2.1 |
| H (A major) | −19.7 | −25.0 | −29.4 | −22.8 | −2.4 | −29.4 | −2.2 |
| I (the rebuild) | −21.0 | −26.9 | −32.0 | −33.9 | −3.4 | −31.4 | −2.6 |
| J (the second lift) | −19.8 | −24.6 | −28.9 | −19.1 | −2.1 | −28.9 | −2.1 |
| K | −19.7 | −24.9 | −29.5 | −19.2 | −2.7 | −29.7 | −2.9 |
| the loop | −20.1 | −25.6 | −30.3 | −21.2 | −3.0 | | |

The new sections sit where the old ones do: G, H, J and K are within 0.2 dB RMS of B, C and E,
with the line 1.7 to 2.7 dB under the band. The stabs are 4.1 dB (F) and 6.6 dB (K) under the
rest of the band, A-weighted, against about 9 dB for the pad in the full sections.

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
| **race_i**, 112 bars | **−20.1** | **−4.1** | **−25.7** | **−18.4** | **−26.1** | **−30.3** | **−21.2** | **−9.7 / −3.0** |
| race_i as first written, 40 bars | −20.4 | −4.0 | −26.0 | −18.0 | −25.6 | −30.5 | −20.1 | −10.1 / −3.0 |

The horn line is still the second roundest lead of the seven (0.4 dB behind `race_b`'s horn)
and sits 3.0 dB under the band over the loop, as before. Its highest note, the A of section J,
is in a section whose line measures −19.1 dB above 3 kHz, as the first lift's does. The whole
song is inside the six in A-weighted level and top end; its RMS is 0.1 dB over the highest of
the six (the intro is now a smaller share of what is measured) and its peak 0.5 dB over, inside
the −3 to −6 dBFS window the README sets.

With an engine note sweeping and an event every three seconds for the whole 205 s (48 events)
no sample clips. The peak is −0.9 dBFS at one moment, a final-lap cue landing on a kick; the
next highest moment is under −2 dBFS, and nine moments in all pass −3 dBFS. The same script on
`race_b`, `race_e` and `race_c` peaks at −2.5, −3.2 and −3.4 dBFS: this song is the hottest of
the four under effects by 1.6 dB, as it was before the extension (the peak is the mix's, not a
new section's: every section peaks between −4.1 and −4.7 dBFS alone).

The loop peaks at −4.1 dBFS, no clipped sample. The second pass measures the same RMS as the
first to 0.001 dB. The largest sample-to-sample step within 50 ms of the jump is 0.21 of full
scale (0.32 in the pass). Every written note of the line, the pulse, the pad and stabs, the
figure and the layer on G was pitch-checked against the score in a solo render (3,409 notes):
seven sine eighths of the arpeggio read 31 to 34 cents off, each measured together with the
echo of the note before it; every other note is within 15 cents. No two parts are ever a
semitone, a major seventh or a minor ninth apart.

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | energy above 3 kHz dB | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|---|
| `win_race_i` | −20.1 | −4.6 | −23.8 | −14.5 | −27.9 | −19.2 | −2.0 |
| `lose_race_i` | −21.1 | −7.5 | −26.3 | −29.7 | −28.8 | −27.7 | +1.4 |

(Each over its own 5.48 s.)
