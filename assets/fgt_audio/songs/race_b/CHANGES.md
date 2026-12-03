# race_b (Neon Shift) — recomposed to fit its bank

Bank: `race_b` + `win_race_b` + `lose_race_b`, all 44 race effects. race_b's own 128 ms echo is the
largest in the bank, so its room is about 1 KB smaller than the others'.

## What changed in the race song, and why

Only the hats. The race song needs nothing else: its voices (synth bass, muted guitar, four chord stabs,
saxophone, clarinet, kick, clap, tom, rim, closed hat, crash) all stay, the library tom included.

- shaker -> `hat_ghost`; open hat -> noise (below). The library shaker (1,350 B) would not fit with the
  stings' needs and the 512 B margin.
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

`mml/win_race_b.mml` and `mml/lose_race_b.mml` are the swap's `win` and `lose`: the same notes, rhythm, length,
tempo, echo and FIR, channel for channel. Only the `@` voices (and, where a voice is louder or softer than
the one it replaces, the channel volume) change, so that every part plays on a sample already in this bank.
They cost song data only (see the check: about 280 B for win, 130-180 B for lose), except where a bank
loads the swap's French horn for the lose lead (race_b, race_c, race_f; 974 B).

- **win_race_b**: the brass harmony goes to the **saxophone** (race_b's saw-lead voice, `V89`; closest by
  spectrum, 2.6 dB band RMS); the slap bass to race_b's **synth bass** (`V81`); the snare to the **game's
  own snare** (resident; race_b has no snare sample, and the game's snare measured closer to the swap's
  snare than race_b's clap: 4.9 against 9.6 dB band RMS). Lead, chords, kick, tom and crash are the swap's.
- **lose_race_b**: the horn line is the **swap's own French horn** (`lead_soft`, 974 B, the swap's settings and level, `V120`), loaded in this bank for it. Revision 2: the first version used the clean guitar doubled 8 cents sharp on D; the owner wants the leads rounded and a notch down, and the horn fits here with the 512 B margin. The string pad is race_b's **clarinet**, soft (`V40`), in unison with the **game's sine** on D (`V70`; revision 2, the clarinet alone left the pad 11 dB brighter than the swap's above 3 kHz), the bass to the **synth bass** (`V110`), the bell to the **game's bell** (`V87`).

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check recomposed/race_b recomposed/race_b:win_race_b recomposed/race_b:lose_race_b
bank project: recomposed/.banks/race_b  (effects: race)
song         common      song    echo     free
race_b        42865      1208   16384      751
win_race_b    42865       276   12288     5779
lose_race_b    42865       150   16384     1809
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 26666 B
with the bank's largest song data + echo (17592 B) and the 512 B margin there is room for 26905 B of the songs' own samples; +239 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

## Measured against the swap

Rendered with `fgt-render` (the real driver) from the bank project the tool built (all 44 effects resident), for the swap reference's own length; the swap side is rendered from `the swap's project <song>/` the same way (its RMS and peak equal `out/levels.json` for the swap's render of <song>.mp3 to 0.05 dB). Mono sum. "Lead over band": the lead channel(s) alone against everything else (race: A + G; win: A; lose: A, the horn (the pad is on F + D)).

| song | against | RMS dBFS (mine / swap) | peak dBFS | lead over band dB (mine / swap) | energy above 8 kHz dB (mine / swap) | band-spectrum correlation |
|---|---|---|---|---|---|---|
| race_b | the swap's render of race_b.mp3 | -21.0 / -21.0 (+0.0) | -6.1 / -6.1 | -6.0 / -6.0 (+0.0) | -22.6 / -22.4 (-0.2) | 1.000 |
| win_race_b | the swap's render of win.mp3 | -19.4 / -19.4 (-0.1) | -3.0 / -4.0 | +0.6 / +0.5 (+0.1) | -24.5 / -24.8 (+0.3) | 0.990 |
| lose_race_b | the swap's render of lose.mp3 | -21.1 / -21.1 (+0.1) | -7.3 / -5.9 | +2.5 / +2.6 (-0.0) | -44.1 / -44.0 (-0.1) | 0.998 |

Octave bands, mine minus the swap (dB; each spectrum normalised to its own 250 Hz-16 kHz total):

| song | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 16k |
|---|---|---|---|---|---|---|---|---|---|
| race_b | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | -0.1 | -0.9 |
| win_race_b | +2.6 | +1.3 | -1.7 | +0.6 | +0.0 | +0.1 | +0.3 | +0.5 | +0.5 |
| lose_race_b | -0.0 | -0.4 | -0.0 | +0.4 | -0.1 | -0.8 | -1.6 | +2.6 | +0.9 |

### The lose lead's top end (revision 2: leads rounded, a notch down)

The lose lead rendered alone (A, the horn (the pad is on F + D)) against the swap's horn alone, and the whole sting against the swap's `lose`; power in dBFS (mean power of that part of the spectrum, mono sum).

| | power, dBFS (mine / swap) | above 3 kHz, dBFS | above 8 kHz, dBFS |
|---|---|---|---|
| lose lead | -23.0 / -23.0 (+0.0) | -45.6 / -45.6 (+0.0) | -65.8 / -65.8 (+0.0) |
| whole lose sting | -21.1 / -21.1 (+0.1) | -42.2 / -41.5 (-0.7) | -65.2 / -65.2 (-0.0) |
