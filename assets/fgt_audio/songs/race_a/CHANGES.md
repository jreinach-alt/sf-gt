# race_a (Open Road) — recomposed to fit its bank

Bank: `race_a` + `win_race_a` + `lose_race_a`, all 44 race effects.

## What changed in the race song, and why

- **The middle eight's brass.** The swap's `brass_section` (6,779 B, the largest sample in the song; the swap's
  own notes call its detune "too wide, low confidence") is replaced by the library **trumpet** (2,171 B, the
  swap's `win` trumpet). To keep a section rather than a soloist, channel G (which rests through the middle
  eight in the swap) doubles the line on the same trumpet **14 cents sharp** (`MD+14`), panned 70 against
  the lead's 58. A goes from `V60` to `V48`, the double is `V30`. G is a ducked channel, and this is only a
  doubling, so nothing structural moved there. Measured on single notes the trumpet's spectrum is within
  3.8 dB (band RMS) of the section, with 6-8 dB less above 8 kHz: rounder, not brighter.
- **The library tom stays** (the room the brass freed pays for it), so the fills are the swap's.
- **Hats:** shaker -> `hat_ghost`, open hat -> noise (below).

### The drums: what every race bank does the same way

- **Open hat.** The library `open_hat` (5,400 B) is not loaded. The open hat is the S-DSP **noise generator**
  (`N30`) played on the crash's instrument (`cymbal`, whose looped tail lets the noise last until the envelope
  ends), with the release one ADSR step faster than the swap's open hat (`adsr 15 7 7 26`, or `27` where the
  swap used `26`). The channel volume drops to 0.2x for that one hit and comes back on the next
  (`V34 @oh N30 V170` on a `V170` hat channel). No effect uses noise, so the effects never mute it.
  Chosen by measuring single hits: noise at `N30`/`N31` against the library open hat, the crash re-pitched,
  and the closed hat slowed down; `N30` at 0.2x gave the closest whole-song top end (hat channel within
  1 dB of the swap above 4 kHz).
- **Ghost hats / shaker** (where the library `shaker`, 1,350 B, is not loaded): `hat_ghost`, the library
  closed hat at 32 kHz under the swap's shaker gain. Single-hit band-shape difference to the shaker 2.9 dB RMS.
- **Toms** (where the library `tom`, 3,600 B, is not loaded): the game's own `tom`, the effects' sample,
  resident in every race bank and shared with them at no cost. Its definition is the committed one,
  byte for byte, which is what lets the tool share it.
- Kick, snare (or clap), closed hat and crash are the swap's library samples, unchanged.
- **No stored sample was edited, trimmed, re-pitched or re-encoded.** Every `.brr` here is a byte copy of
  the swap's `lib/` file; the `.wav` files are the game's committed effect samples.
- **Echo, FIR, tempo, tick, key, form, notes and loop points are the swap's**, in the race song and both stings.

### The stings in this bank

`mml/win_race_a.mml` and `mml/lose_race_a.mml` are the swap's `win` and `lose`: the same notes, rhythm, length,
tempo, echo and FIR, channel for channel. Only the `@` voices (and, where a voice is louder or softer than
the one it replaces, the channel volume) change, so that every part plays on a sample already in this bank.
They cost song data only (see the check: about 280 B for win, 130-180 B for lose), except where a bank
loads the swap's French horn for the lose lead (race_b, race_c, race_f; 974 B).

- **win_race_a**: every voice of the swap's `win` is resident here (saxophone lead, trumpet, slap bass,
  electric-piano chords, library kick, snare, tom and crash), so it is the swap's `win`, voice for voice.
- **lose_race_a**: the horn line is the race's **violin**, soft (`V59`), on A, in unison with the **game's own sine** (resident with the effects, so free; `V62`) on D, which is free in `lose`. Revision 2: the first version put the line on the violin alone (`V138`), which left the lead 8.4 dB brighter than the horn above 3 kHz and 6.1 dB above 8 kHz; with the sine carrying most of the level the lead is within 1 dB of the horn's energy above 3 kHz and within 2 dB above 8 kHz (table below). The bell figure goes to the **game's own bell** (resident, `V87`); the upright bass part to the race's **slap bass** (`adsr 14 3 5 13`, `V210`). Chords and the string pad are the swap's.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check recomposed/race_a recomposed/race_a:win_race_a recomposed/race_a:lose_race_a
bank project: recomposed/.banks/race_a  (effects: race)
song         common      song    echo     free
race_a        43838      1614   10240     5516
win_race_a    43838       276   12288     4806
lose_race_a    43838       164   16384      822
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 27639 B
with the bank's largest song data + echo (16548 B) and the 512 B margin there is room for 27949 B of the songs' own samples; +310 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

## Measured against the swap

Rendered with `fgt-render` (the real driver) from the bank project the tool built (all 44 effects resident), for the swap reference's own length; the swap side is rendered from `the swap's project <song>/` the same way (its RMS and peak equal `out/levels.json` for the swap's render of <song>.mp3 to 0.05 dB). Mono sum. "Lead over band": the lead channel(s) alone against everything else (race: A + G; win: A; lose: A + D, the layered lead).

| song | against | RMS dBFS (mine / swap) | peak dBFS | lead over band dB (mine / swap) | energy above 8 kHz dB (mine / swap) | band-spectrum correlation |
|---|---|---|---|---|---|---|
| race_a | the swap's render of race_a.mp3 | -21.8 / -21.9 (+0.1) | -7.0 / -6.9 | -2.5 / -2.7 (+0.3) | -25.8 / -25.7 (-0.1) | 1.000 |
| win_race_a | the swap's render of win.mp3 | -19.4 / -19.4 (+0.0) | -4.0 / -4.0 | +0.5 / +0.5 (+0.0) | -24.8 / -24.8 (+0.0) | 1.000 |
| lose_race_a | the swap's render of lose.mp3 | -21.1 / -21.1 (-0.0) | -6.9 / -5.9 | +2.4 / +2.6 (-0.1) | -44.2 / -44.0 (-0.2) | 0.969 |

Octave bands, mine minus the swap (dB; each spectrum normalised to its own 250 Hz-16 kHz total):

| song | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 16k |
|---|---|---|---|---|---|---|---|---|---|
| race_a | -0.2 | -0.2 | -0.2 | +0.0 | +0.1 | +0.1 | +0.0 | -0.2 | -1.0 |
| win_race_a | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |
| lose_race_a | -4.6 | +0.5 | +2.5 | +3.0 | -8.9 | -5.9 | -1.2 | +0.7 | -2.6 |

### The lose lead's top end (revision 2: leads rounded, a notch down)

The lose lead rendered alone (A + D, the layered lead) against the swap's horn alone, and the whole sting against the swap's `lose`; power in dBFS (mean power of that part of the spectrum, mono sum).

| | power, dBFS (mine / swap) | above 3 kHz, dBFS | above 8 kHz, dBFS |
|---|---|---|---|
| lose lead | -23.1 / -23.0 (-0.1) | -44.6 / -45.6 (+1.0) | -66.0 / -65.8 (-0.3) |
| whole lose sting | -21.1 / -21.1 (-0.0) | -42.6 / -41.5 (-1.1) | -65.3 / -65.2 (-0.2) |

## The win sting, a notch softer (2026-12-23)

The owner asked, before the game went public, whether any music was too
shrill for a typical listener (`docs/fgt/soft_leads.md`). This bank's win
sting was among the brightest audio in the game. Its saxophone lead sat
3 dB over everything else in it, and the long last chord ended with the
saxophone and the brass held at full level after the bass and the chords had
died away. Two changes; the notes are as they were:

- the lead `V118` -> `V80`, and trumpet `V100` -> `V75`;
- the held notes now fade (sustain rate 16 on the lead and the brass, as
  the bass already does) where they used to hold flat.

The race song is unchanged (it plays under the engines, and the owner
approved it by ear). Measured by `tools/fgt/audio_brightness.py`: the
sting's 2-5 kHz share 25.8 % -> 11.8 %, sharpness (median / brightest 2 s, acum)
1.68 / 1.94 -> 1.45 / 1.55. The sting now plays at about the race song's level and is no
brighter than it.
