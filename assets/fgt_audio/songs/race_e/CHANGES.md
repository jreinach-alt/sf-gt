# race_e (Switchback) — recomposed to fit its bank

Bank: `race_e` + `win_race_e` + `lose_race_e`, all 44 race effects. The tightest bank.

## What changed in the race song, and why

- **The horn-call theme's brass.** As in race_a, the swap's `brass_section` (6,779 B) is replaced by the
  library **trumpet** (2,171 B, the swap's `win` trumpet), doubled where G rested (the first eight bars of
  the loop) by a second trumpet **14 cents sharp** for the section sound. A `V58` -> `V41`, the double
  `V26`; G's harmony line in A' (already on the brass) `V36` -> `V25`. Without this the song and two
  stings cannot fit: the brass section alone is a quarter of the bank's room, and the stings need the
  chord samples.
- open hat -> noise; toms -> the game's own tom (below). The library shaker stays (the tambourine on H
  plays it throughout).
- **The bank also carries the three electric-piano chord samples** for the stings (3,318 B); race_e has no
  chord voice.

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

`mml/win_race_e.mml` and `mml/lose_race_e.mml` are the swap's `win` and `lose`: the same notes, rhythm, length,
tempo, echo and FIR, channel for channel. Only the `@` voices (and, where a voice is louder or softer than
the one it replaces, the channel volume) change, so that every part plays on a sample already in this bank.
They cost song data only (see the check: about 280 B for win, 130-180 B for lose), except where a bank
loads the swap's French horn for the lose lead (race_b, race_c, race_f; 974 B).

- **win_race_e**: the brass is the swap's own trumpet, so only the bass changes: the slap bass part goes to
  race_e's **upright bass** (`V105`). The fill uses the game's tom.
- **lose_race_e**: the horn line is the race's **saxophone**, soft (`V25`), on A, in unison with the **game's own sine** (resident with the effects, so free; `V86`) on D, which is free in `lose`. Revision 2: the first version put the line on the clean guitar doubled 8 cents sharp, which left the lead 4.6 dB brighter than the horn above 8 kHz; with the sine carrying most of the level the lead is within 1 dB of the horn's energy above 3 kHz and within 2 dB above 8 kHz (table below). (The guitar was tried with the sine too: its top stays 3.5 dB high above 8 kHz.) The string pad goes to the **trumpet**, soft (`adsr 10 2 6 4`, `V83`; the closest pad voice by spectrum, 6.4 dB band RMS); the bell to the **game's bell**. The upright bass and chords are the swap's.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check recomposed/race_e recomposed/race_e:win_race_e recomposed/race_e:lose_race_e
bank project: recomposed/.banks/race_e  (effects: race)
song         common      song    echo     free
race_e        44012      1606   12288     3302
win_race_e    44012       276   12288     4632
lose_race_e    44012       166   16384      646
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 27813 B
with the bank's largest song data + echo (16550 B) and the 512 B margin there is room for 27947 B of the songs' own samples; +134 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

## Measured against the swap

Rendered with `fgt-render` (the real driver) from the bank project the tool built (all 44 effects resident), for the swap reference's own length; the swap side is rendered from `the swap's project <song>/` the same way (its RMS and peak equal `out/levels.json` for the swap's render of <song>.mp3 to 0.05 dB). Mono sum. "Lead over band": the lead channel(s) alone against everything else (race: A + G; win: A; lose: A + D, the layered lead).

| song | against | RMS dBFS (mine / swap) | peak dBFS | lead over band dB (mine / swap) | energy above 8 kHz dB (mine / swap) | band-spectrum correlation |
|---|---|---|---|---|---|---|
| race_e | the swap's render of race_e.mp3 | -19.6 / -19.7 (+0.1) | -5.0 / -5.0 | -8.5 / -8.9 (+0.4) | -25.6 / -25.3 (-0.3) | 1.000 |
| win_race_e | the swap's render of win.mp3 | -19.4 / -19.4 (-0.0) | -4.4 / -4.0 | +0.6 / +0.5 (+0.0) | -24.8 / -24.8 (+0.0) | 0.988 |
| lose_race_e | the swap's render of lose.mp3 | -21.2 / -21.1 (-0.1) | -6.5 / -5.9 | +2.6 / +2.6 (+0.0) | -41.7 / -44.0 (+2.4) | 0.986 |

Octave bands, mine minus the swap (dB; each spectrum normalised to its own 250 Hz-16 kHz total):

| song | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 16k |
|---|---|---|---|---|---|---|---|---|---|
| race_e | -0.2 | -0.1 | -0.3 | -0.1 | +0.2 | +0.4 | -0.0 | -0.4 | -0.8 |
| win_race_e | +2.6 | +1.6 | -2.1 | +0.1 | +0.2 | +0.3 | +0.3 | +0.3 | +0.3 |
| lose_race_e | +0.1 | +0.1 | +0.1 | +2.6 | -6.8 | -1.5 | +1.4 | +2.5 | +2.2 |

### The lose lead's top end (revision 2: leads rounded, a notch down)

The lose lead rendered alone (A + D, the layered lead) against the swap's horn alone, and the whole sting against the swap's `lose`; power in dBFS (mean power of that part of the spectrum, mono sum).

| | power, dBFS (mine / swap) | above 3 kHz, dBFS | above 8 kHz, dBFS |
|---|---|---|---|
| lose lead | -23.1 / -23.0 (-0.1) | -45.6 / -45.6 (+0.0) | -64.0 / -65.8 (+1.8) |
| whole lose sting | -21.2 / -21.1 (-0.1) | -41.4 / -41.5 (+0.0) | -62.9 / -65.2 (+2.2) |
