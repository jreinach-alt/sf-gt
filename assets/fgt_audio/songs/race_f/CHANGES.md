# race_f (Petal Storm) — recomposed to fit its bank

Bank: `race_f` + `win_race_f` + `lose_race_f`, all 44 race effects.

## What changed in the race song, and why

- open hat -> noise; toms -> the game's own tom (below). The shaker, the rim (wood block) and the tubular
  bell figure all stay.
- **The bank also carries the three electric-piano chord samples** for the stings (3,318 B); race_f's only
  chord voice is the quartal stab, which cannot play the stings' sevenths.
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

`mml/win_race_f.mml` and `mml/lose_race_f.mml` are the swap's `win` and `lose`: the same notes, rhythm, length,
tempo, echo and FIR, channel for channel. Only the `@` voices (and, where a voice is louder or softer than
the one it replaces, the channel volume) change, so that every part plays on a sample already in this bank.
They cost song data only (see the check: about 280 B for win, 130-180 B for lose), except where a bank
loads the swap's French horn for the lose lead (race_b, race_c, race_f; 974 B).

- **win_race_f**: the brass harmony goes to the **saxophone** (`V89`), the slap bass to the **synth bass**
  (`V81`); the fill uses the game's tom.
- **lose_race_f**: the horn line is the **swap's own French horn** (`lead_soft`, 974 B, the swap's settings and level, `V120`), loaded in this bank for it. Revision 2: the first version used the saxophone softly in unison with the game's sine; the owner wants the leads rounded and a notch down, and the horn fits here with the 512 B margin. The string pad is race_f's **saxophone**, soft (`V25`), in unison with the **game's sine** on D (`V60`; revision 2, the saxophone alone left the pad 12 dB brighter than the swap's above 8 kHz); the bell part is race_f's own **tubular bell**, which is the swap's bell, unchanged; the bass to the **synth bass** (`V110`).

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check recomposed/race_f recomposed/race_f:win_race_f recomposed/race_f:lose_race_f
bank project: recomposed/.banks/race_f  (effects: race)
song         common      song    echo     free
race_f        43566      1520   10240     5882
win_race_f    43566       276   12288     5078
lose_race_f    43566       150   16384     1108
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 27367 B
with the bank's largest song data + echo (16534 B) and the 512 B margin there is room for 27963 B of the songs' own samples; +596 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

## Measured against the swap

Rendered with `fgt-render` (the real driver) from the bank project the tool built (all 44 effects resident), for the swap reference's own length; the swap side is rendered from `the swap's project <song>/` the same way (its RMS and peak equal `out/levels.json` for the swap's render of <song>.mp3 to 0.05 dB). Mono sum. "Lead over band": the lead channel(s) alone against everything else (race: A + G; win: A; lose: A, the horn (the pad is on F + D)).

| song | against | RMS dBFS (mine / swap) | peak dBFS | lead over band dB (mine / swap) | energy above 8 kHz dB (mine / swap) | band-spectrum correlation |
|---|---|---|---|---|---|---|
| race_f | the swap's render of race_f.mp3 | -20.1 / -20.1 (-0.0) | -5.1 / -5.1 | -6.1 / -6.1 (+0.0) | -20.7 / -20.7 (-0.0) | 1.000 |
| win_race_f | the swap's render of win.mp3 | -19.4 / -19.4 (-0.1) | -3.0 / -4.0 | +0.6 / +0.5 (+0.1) | -24.4 / -24.8 (+0.4) | 0.988 |
| lose_race_f | the swap's render of lose.mp3 | -21.1 / -21.1 (+0.0) | -7.3 / -5.9 | +2.6 / +2.6 (+0.0) | -43.9 / -44.0 (+0.1) | 1.000 |

Octave bands, mine minus the swap (dB; each spectrum normalised to its own 250 Hz-16 kHz total):

| song | 63 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 16k |
|---|---|---|---|---|---|---|---|---|---|
| race_f | +0.0 | +0.0 | -0.0 | +0.0 | +0.0 | +0.0 | -0.0 | -0.0 | -0.1 |
| win_race_f | +2.6 | +1.6 | -1.9 | +0.6 | +0.0 | +0.1 | +0.3 | +0.6 | +0.6 |
| lose_race_f | +0.0 | -0.4 | +0.0 | +0.4 | -0.2 | -0.5 | -1.4 | -0.6 | +0.2 |

### The lose lead's top end (revision 2: leads rounded, a notch down)

The lose lead rendered alone (A, the horn (the pad is on F + D)) against the swap's horn alone, and the whole sting against the swap's `lose`; power in dBFS (mean power of that part of the spectrum, mono sum).

| | power, dBFS (mine / swap) | above 3 kHz, dBFS | above 8 kHz, dBFS |
|---|---|---|---|
| lose lead | -23.0 / -23.0 (+0.0) | -45.6 / -45.6 (+0.0) | -65.8 / -65.8 (+0.0) |
| whole lose sting | -21.1 / -21.1 (+0.0) | -42.4 / -41.5 (-0.9) | -65.0 / -65.2 (+0.2) |
