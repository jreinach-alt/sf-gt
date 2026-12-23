# race_c (Heat Haze) — recomposed to fit its bank

Bank: `race_c` + `win_race_c` + `lose_race_c`, all 44 race effects.

## What changed in the race song, and why

- open hat -> noise (below); toms -> the game's own tom. The library shaker stays.
- **The bank also carries the three electric-piano chord samples** (`chord_maj7`, `chord_m7`,
  `chord_m7b5`, 3,318 B together). race_c has no chord voice, and the stings' harmony is four-note chords
  that one organ or guitar channel cannot play. That is why the library tom (3,600 B) could not stay.
- **The bank also carries the swap's French horn** (974 B) for the lose sting's lead (revision 2).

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

`mml/win_race_c.mml` and `mml/lose_race_c.mml` are the swap's `win` and `lose`: the same notes, rhythm, length,
tempo, echo and FIR, channel for channel. Only the `@` voices (and, where a voice is louder or softer than
the one it replaces, the channel volume) change, so that every part plays on a sample already in this bank.
They cost song data only (see the check: about 280 B for win, 130-180 B for lose), except where a bank
loads the swap's French horn for the lose lead (race_b, race_c, race_f; 974 B).

- **win_race_c**: the brass harmony goes to race_c's **organ** (`V115`). The saxophone was spectrally
  closer (band-spectrum correlation of the whole sting 0.999 against 0.994), but the organ is race_c's
  signature and the difference in the mix is small; it is rounder (less above 4 kHz). Everything else is
  the swap's `win`, the game's tom in the fill.
- **lose_race_c**: the horn line is the **swap's own French horn** (`lead_soft`, 974 B, the swap's settings and level, `V120`), loaded in this bank for it. Revision 2: the first version used the clean guitar doubled 8 cents sharp on D; the owner wants the leads rounded and a notch down, and the horn fits here with the 512 B margin. The string pad goes to the **organ** (its swap level, `v6`); the upright bass part to the **slap bass** (`V210`); the bell to the **game's bell** (`V87`).

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check recomposed/race_c recomposed/race_c:win_race_c recomposed/race_c:lose_race_c
bank project: recomposed/.banks/race_c  (effects: race)
song         common      song    echo     free
race_c        43095      1384   10240     6489
win_race_c    43095       276   12288     5549
lose_race_c    43095       130   16384     1599
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 26896 B
with the bank's largest song data + echo (16514 B) and the 512 B margin there is room for 27983 B of the songs' own samples; +1087 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

## Measured against the swap

Rendered with `fgt-render` (the real driver) from the bank project the tool built (all 44 effects resident), for the swap reference's own length; the swap side is rendered from `the swap's project <song>/` the same way (its RMS and peak equal `out/levels.json` for the swap's render of <song>.mp3 to 0.05 dB). Mono sum. "Lead over band": the lead channel(s) alone against everything else (race: A + G; win: A; lose: A, the horn).

| song | against | RMS dBFS (mine / swap) | peak dBFS | lead over band dB (mine / swap) | energy above 8 kHz dB (mine / swap) | band-spectrum correlation |
|---|---|---|---|---|---|---|
| race_c | the swap's render of race_c.mp3 | -20.5 / -20.5 (+0.0) | -5.3 / -5.3 | -3.8 / -3.8 (-0.0) | -25.8 / -25.7 (-0.1) | 1.000 |
| win_race_c | the swap's render of win.mp3 | -19.4 / -19.4 (-0.0) | -3.9 / -4.0 | +0.5 / +0.5 (-0.1) | -25.0 / -24.8 (-0.2) | 0.992 |
| lose_race_c | the swap's render of lose.mp3 | -21.2 / -21.1 (-0.1) | -6.8 / -5.9 | +3.0 / +2.6 (+0.4) | -44.0 / -44.0 (+0.0) | 0.986 |

Octave bands, mine minus the swap (dB; each spectrum normalised to its own 250 Hz-16 kHz total):

| song | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 16k |
|---|---|---|---|---|---|---|---|---|---|
| race_c | +0.0 | +0.1 | -0.0 | +0.0 | +0.0 | +0.0 | -0.0 | -0.1 | -0.4 |
| win_race_c | +0.1 | +1.4 | +1.7 | +0.8 | +0.4 | -1.2 | -1.2 | -0.3 | +0.0 |
| lose_race_c | -4.5 | +0.5 | +3.9 | -1.1 | +0.5 | -0.5 | -4.7 | -1.5 | +1.1 |

### The lose lead's top end (revision 2: leads rounded, a notch down)

The lose lead rendered alone (A, the horn) against the swap's horn alone, and the whole sting against the swap's `lose`; power in dBFS (mean power of that part of the spectrum, mono sum).

| | power, dBFS (mine / swap) | above 3 kHz, dBFS | above 8 kHz, dBFS |
|---|---|---|---|
| lose lead | -23.0 / -23.0 (+0.0) | -45.6 / -45.6 (+0.0) | -65.8 / -65.8 (+0.0) |
| whole lose sting | -21.2 / -21.1 (-0.1) | -45.5 / -41.5 (-4.0) | -65.2 / -65.2 (-0.1) |

## The win sting, a notch softer (2026-12-23)

The owner asked, before the game went public, whether any music was too
shrill for a typical listener (`docs/fgt/soft_leads.md`). This bank's win
sting was among the brightest audio in the game. Its saxophone lead sat
3 dB over everything else in it, and the long last chord ended with the
saxophone held at full level after the bass and the chords had
died away. Two changes; the notes are as they were:

- the lead `V118` -> `V80`, and (its organ, already dark, is unchanged);
- the held notes now fade (sustain rate 16 on the lead, as
  the bass already does) where they used to hold flat.

The race song is unchanged (it plays under the engines, and the owner
approved it by ear). Measured by `tools/fgt/audio_brightness.py`: the
sting's 2-5 kHz share 19.2 % -> 6.3 %, sharpness (median / brightest 2 s, acum)
1.65 / 1.86 -> 1.29 / 1.47. The sting now plays at about the race song's level and is no
brighter than it.
