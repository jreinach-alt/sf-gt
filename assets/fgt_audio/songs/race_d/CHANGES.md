# race_d (Final Lap) — recomposed to fit its bank

Bank: `race_d` + `win_race_d` + `lose_race_d`, all 44 race effects.

## What changed in the race song, and why

- **The brass section stays** (it is the anthem, half the loop).
- shaker -> `hat_ghost`; open hat -> noise; toms -> the game's own tom (below). race_d uses toms more than
  any other song (the intro, every fill, and the accents on H). The accents on H are a ducked channel;
  with the game's tom they measured 1.2 dB louder than the swap, so H goes from `V100` to `V87`.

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

`mml/win_race_d.mml` and `mml/lose_race_d.mml` are the swap's `win` and `lose`: the same notes, rhythm, length,
tempo, echo and FIR, channel for channel. Only the `@` voices (and, where a voice is louder or softer than
the one it replaces, the channel volume) change, so that every part plays on a sample already in this bank.
They cost song data only (see the check: about 280 B for win, 130-180 B for lose), except where a bank
loads the swap's French horn for the lose lead (race_b, race_c, race_f; 974 B).

- **win_race_d**: the brass harmony goes to race_d's **brass section** (`V146`; the section is about 3 dB
  quieter than the trumpet at the same volume); the slap bass to the **synth bass** (`V81`). Everything
  else is the swap's `win`, the game's tom in the fill.
- **lose_race_d**: the horn line is the race's **violin**, soft (`V59`), on A, in unison with the **game's own sine** (resident with the effects, so free; `V62`) on D, which is free in `lose`. Revision 2: the first version put the line on the violin alone (`V138`), which left the lead 8.4 dB brighter than the horn above 3 kHz and 6.1 dB above 8 kHz; with the sine carrying most of the level the lead is within 1 dB of the horn's energy above 3 kHz and within 2 dB above 8 kHz (table below). The bass goes to the **synth bass** (`V110`); the bell to the **game's bell** (`V87`). Chords and string pad are the swap's.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check recomposed/race_d recomposed/race_d:win_race_d recomposed/race_d:lose_race_d
bank project: recomposed/.banks/race_d  (effects: race)
song         common      song    echo     free
race_d        43744      1042   10240     6182
win_race_d    43744       276   12288     4900
lose_race_d    43744       164   16384      916
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 27545 B
with the bank's largest song data + echo (16548 B) and the 512 B margin there is room for 27949 B of the songs' own samples; +404 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

## Measured against the swap

Rendered with `fgt-render` (the real driver) from the bank project the tool built (all 44 effects resident), for the swap reference's own length; the swap side is rendered from `the swap's project <song>/` the same way (its RMS and peak equal `out/levels.json` for the swap's render of <song>.mp3 to 0.05 dB). Mono sum. "Lead over band": the lead channel(s) alone against everything else (race: A + G; win: A; lose: A + D, the layered lead).

| song | against | RMS dBFS (mine / swap) | peak dBFS | lead over band dB (mine / swap) | energy above 8 kHz dB (mine / swap) | band-spectrum correlation |
|---|---|---|---|---|---|---|
| race_d | the swap's render of race_d.mp3 | -20.2 / -20.2 (-0.0) | -5.6 / -5.1 | -7.7 / -7.8 (+0.0) | -27.5 / -27.1 (-0.4) | 1.000 |
| win_race_d | the swap's render of win.mp3 | -19.4 / -19.4 (-0.0) | -4.6 / -4.0 | +0.6 / +0.5 (+0.1) | -24.0 / -24.8 (+0.8) | 0.988 |
| lose_race_d | the swap's render of lose.mp3 | -21.2 / -21.1 (-0.1) | -7.6 / -5.9 | +2.5 / +2.6 (-0.1) | -44.2 / -44.0 (-0.1) | 0.974 |

Octave bands, mine minus the swap (dB; each spectrum normalised to its own 250 Hz-16 kHz total):

| song | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 16k |
|---|---|---|---|---|---|---|---|---|---|
| race_d | +0.1 | +0.1 | -0.3 | +0.1 | +0.1 | +0.1 | +0.1 | -0.2 | -1.1 |
| win_race_d | +2.6 | +1.6 | -2.0 | +0.5 | -0.2 | +0.3 | +0.5 | +0.7 | +0.8 |
| lose_race_d | +0.1 | -0.3 | +0.1 | +3.2 | -8.8 | -5.7 | -0.9 | +0.9 | -2.4 |

### The lose lead's top end (revision 2: leads rounded, a notch down)

The lose lead rendered alone (A + D, the layered lead) against the swap's horn alone, and the whole sting against the swap's `lose`; power in dBFS (mean power of that part of the spectrum, mono sum).

| | power, dBFS (mine / swap) | above 3 kHz, dBFS | above 8 kHz, dBFS |
|---|---|---|---|
| lose lead | -23.1 / -23.0 (-0.1) | -44.6 / -45.6 (+1.0) | -66.0 / -65.8 (-0.3) |
| whole lose sting | -21.2 / -21.1 (-0.1) | -42.6 / -41.5 (-1.1) | -65.3 / -65.2 (-0.2) |

## The win sting, a notch softer (2026-12-23)

The owner asked, before the game went public, whether any music was too
shrill for a typical listener (`docs/fgt/soft_leads.md`). This bank's win
sting was among the brightest audio in the game. Its saxophone lead sat
3 dB over everything else in it, and the long last chord ended with the
saxophone and the brass held at full level after the bass and the chords had
died away. Two changes; the notes are as they were:

- the lead `V118` -> `V80`, and brass `V146` -> `V110`;
- the held notes now fade (sustain rate 16 on the lead and the brass, as
  the bass already does) where they used to hold flat.

The race song is unchanged (it plays under the engines, and the owner
approved it by ear). Measured by `tools/fgt/audio_brightness.py`: the
sting's 2-5 kHz share 28.0 % -> 12.8 %, sharpness (median / brightest 2 s, acum)
1.71 / 1.96 -> 1.58 / 1.60. The sting now plays at about the race song's level and is no
brighter than it.
