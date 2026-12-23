# garage — its leads re-voiced, softer (2026-12-23)

The owner asked, before the game went public, whether any music was too
shrill for a typical listener (`docs/fgt/soft_leads.md`). The garage was
level with the brightest classic SNES reference measured (a classic racing
game's track). The owner: that track plays over engines and effects, but the garage
plays with nothing over it, so it "should lean more towards elevator music
characteristics than brightness above buzzy SFX". The notes are as they
were. What changed:

- `lead_saw_round` (the low saw phrase, the lift's long notes, the harmony)
  plays the title's saxophone, `library/lib_sax.wav`, in place of the swap's
  `saxophone.brr`. They are the same library instrument, but this one has its
  formant kept (13 % of its tone in 2-5 kHz at G5, where the swap's had 47 %).
- `lead_pulse_round` (the hook) and `lead_pulse` (the arpeggio) play a
  clarinet played softly, `library/lib_clarinet.wav`, in place of the
  swap's `clarinet.brr` (12 % at G5, where it had 32 %).
  `library/README.md` says how both were made.
- The volumes put each part back at its old level (the new voices differ:
  the saxophone -2.4 dB, the clarinet +2.0 dB), then the hook and the
  harmony about 1 dB further back: A `@pls V84` -> `V56`, `@saw V54` -> `V60`;
  F `@arp V56` -> `V45`; G `@pls V47` -> `V31`, `@saw V32` -> `V35`.

Measured by `tools/fgt/audio_brightness.py`: the song's 2-5 kHz share 6.3 %
-> 1.8 %, sharpness (median / 90th percentile of 2 s windows) 1.59 / 1.73
-> 1.38 / 1.49 acum. The title is 3.3 % and 1.44 / 1.48. The sharpest 2 s
left (1.78) is the breakdown's four bars of break-beat, bass and guitar
scratch with no lead, 3 dB under the rest of the song. The menu bank's
common data is 1,062 B smaller.
