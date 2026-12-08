# race_m: the acid-techno race song, and its two stings

Bank: `race_m` + `win_race_m` + `lose_race_m`, all 44 race effects. A new bank (the ninth) and a
new song id (12), both at the end of their lists: no existing bank, song or id changes.

A new composition, written from the owner's brief: an original SNES race loop at about 138 BPM
in the manner of early-1990s acid techno, for a night street circuit with sharp right-angle
corners and one right-left split that merges back together. Every note is original: no hook,
riff, bass line, drum pattern or progression of any existing piece is used. The hook, the bass
ostinato and the chord-stab rhythm are exported as scale degrees and durations in
`mml/*.melody.json`, for a melody similarity check.

**PREVIEW ONLY: the circuit.** The circuit this song is for is not in the game yet. For the
preview ROM, NEON HARBOR (circuit 2) is pointed at it (`game/forge_gt/main.asm`
`fgt_track_song`), so that it can be heard in a real race with the real effects. NEON HARBOR's
own song, `race_b`, is still in the ROM, unchanged; the row goes back to it when the new
circuit lands.

## The hook's instrument: an electric guitar (the fix for the sharp accent)

The first version played the hook on an acid synth in two samples, one with its filter nearly
shut and one snapped open with a resonance (near 2.9 kHz on the accent). The owner liked the
song and found that bright accent too sharp. **This version plays the hook on another
instrument and changes nothing else**: every note, gate and rest of the hook, the form, the
tempo, the two endings, the drop, the bass, the kick, the stab, the hats, the claps and the
echo are as they were. The two stings' leads moved to the guitar with the hook.

**How the instrument was chosen: by measurement against the game's own sounds.** Every pitched
voice of the library (and the title's derived voices) played the hook's own notes on channel A
through the real driver, from the race bank with all 44 effects in it. Each render was brought
to the acid hook's A-weighted level, so the figures compare colour and shape and not loudness.
The five engine families were rendered at racing speed as the game drives them, and each race
effect on its own. "Notes found" is the share of the hook's written notes that an onset detector
(spectral flux, 350 Hz to 5 kHz, no knowledge of the score) finds in hook + engine: the worst
engine, then the mean of the five. "Engine overlap" is how much of the voice's third-octave
energy distribution it shares with an engine's (0: no band in common; 1: the same), the worst
engine.

| voice | notes found under an engine, worst / mean | energy above 3 kHz | engine overlap | |
|---|---|---|---|---|
| the acid synth (before) | 0.88 / 0.95 | −16.2 dB | 0.21 | its accent: −9.6 dB above 3 kHz |
| **`electric_guitar`** | **0.96 / 0.99** | **−20.0 dB** | 0.27 | chosen |
| `slap_bass` | 1.00 / 1.00 | −17.0 dB | 0.28 | a bass two octaves above its range; its strike stands 7 dB over its note |
| `distortion_guitar` (the title's `lib_gtr`: the same) | 1.00 / 1.00 | −14.1 dB | 0.17 | brighter than the acid hook; a square wave (odd harmonics) that holds its level the way an engine does |
| `rock_organ` (the title's `lib_organ`) | 0.58 / 0.82 (0.75 / 0.91) | −29.4 dB (−27.1) | **0.44** (0.46) | its lowest drawbar lies in the engines' loudest band (160 to 250 Hz) |
| `clarinet` | 0.65 / 0.83 | −7.5 dB | 0.22 | shrill |
| `saxophone` (the title's `lib_sax`) | 0.60 / 0.81 (0.21 / 0.55) | −11.4 dB (−23.3) | 0.27 (0.24) | slow to speak; the title's lead |
| `trumpet`, `brass_section` | 0.29 / 0.46, 0.02 / 0.19 | −11.8, −11.1 dB | 0.27, 0.26 | slow to speak: a sixteenth is over before the note is |
| `french_horn`, `violin` | 0.00 / 0.16, 0.00 / 0.08 | −25.9, −17.0 dB | 0.25, 0.21 | the same |
| `upright_bass`, `synth_bass` | 0.17 / 0.47, 0.10 / 0.48 | −36.4, −27.1 dB | 0.21, 0.20 | too dark to be found under an engine |
| `tubular_bell` | not measured | | | a bell: the owner's taste, and the lap chime is one |

(The slow voices were measured with the envelopes the other songs give them.) Two voices read
better than the acid synth under every engine and are rounder than it: the clean electric guitar
and the slap bass. The guitar was taken: it is the rounder of the two, its strike is the softer,
the hook's register (E4 to E5) is its own, and a slide is something a guitar does.

**What the measurement does not say.** Playing the same notes, no voice differs much from
another in which bands it shares with an engine (0.17 to 0.28, the organ apart). By spectrum
alone the finished guitar hook is as far from the engines as the acid hook was (0.15 to 0.23
against 0.16 to 0.21) and nearer than it to the sounds that live at 1 to 1.3 kHz: the tyre
squeal (0.25 against 0.13), the lap chime (0.25 against 0.12) and the countdown beep (0.26
against 0.13). What sets it apart from them is its shape: an engine and a squeal hold their
level; the hook's notes of 160 ms or longer fall 4 dB between their first 40 ms and 120 ms
on (all but the accent, which rings on and holds, as the acid tone's notes did). The
final-lap cue, a pulse-wave arpeggio from 650 Hz up, shares more with either hook than any
other sound of the game does (0.47 with the guitar, 0.37 with the synth).

**The two samples** (`tools/fgt/guitar_voices.py`, `../../library/README.md`). The song's form
is the hook's colour, so the guitar is one tone in two samples, as the synth was:

- the tone: the library's `electric_guitar` with its picked attack, on the 500 Hz grid, through
  a soft saturation (`tanh`): the string picked hard. The library's guitar has three harmonics
  and a pick; the saturation adds the fourth to the ninth, 13 to 31 dB under the second. There
  is no filter sweep and no resonance;
- `gtr_bright`: that tone. The hook's bright notes are plucks of it (`@go`: an envelope that
  falls to a third in 0.6 s); the accent, the slide and a held note ring on (`@gs`: the same
  sample, 1.5 s to a third, a little down in volume so that it is no louder), so they last
  their beat;
- `gtr_muted`: the same samples through one low-pass pole at the note's third harmonic, played
  with a short envelope (`@gm`): the string damped. For a slide the damped sample rings on
  (`@gc`, 5 dB down so that it is no louder than the notes around it): a slide cannot be
  played short.

The plain library guitar was tried as the damped voice first. Beside the saturated tone it was
not darker (its pick is a larger part of a short note: a note's spectral centroid on the bright
sample was 0.97 of the same note on it). Low-passed until it was, it was not found under an
engine (0.38 to 0.75 of its notes under the worst), and with a gentler filter that was found
(0.92) it needed the highest volume setting there is to be as loud as the synth's hook, with
nothing left for an accent, because its pick is its peak. So both samples are the saturated
tone: the saturation gives a filter something to close on, and squares the pick off enough for
the level.

**The accent, before and after** (channel A alone, the first pass, the real driver; the sixteen
accents of a pass, the high E):

| | acid synth | guitar |
|---|---|---|
| energy in 2 to 5 kHz | −29.0 dBFS | **−36.8 dBFS** (7.8 dB less) |
| share of the note's energy above 3 kHz | −9.6 dB | **−17.5 dB** |
| the loudest 5 ms of its 2 to 5 kHz in the first 50 ms | −27.2 dBFS | −33.9 dBFS |
| peak-to-sustain over the first 50 ms (the loudest 5 ms against the rest of the note), whole band | +0.0 dB | +1.0 dB |
| the same in 2 to 5 kHz alone | +1.6 dB | +3.0 dB |
| level, A-weighted (RMS) | −22.2 (−21.7) dBFS | −22.6 (−22.4) dBFS |
| a bright note against the same note muted: level | +0.0 to +0.2 dB | −0.9 to +1.0 dB |
| ... energy above 2 kHz / above 3 kHz | +8 to +13 dB / +7 to +13 dB | +4 to +6 dB / +6 to +8 dB |

In plain words: the accent has 8 dB less in the band where the ear is sharpest and no
resonance in it; what brightness it has lies along its harmonics. It is a picked note, so its
first 5 ms stand 1 dB over what follows (the synth's stood level: its sharpness was its
spectrum), and that strike is 7 dB quieter in 2 to 5 kHz than the synth's accent was. The
colour change between a damped and a ringing note is about half what the synth's was, and part
of it is now the note's length.

**Against the engine, before and after** (the owner's audition, the same script and the same
five engines at racing speed; the hook's level was set so that it stands as far over each
engine as the synth did):

| | BISON V8 | SPARRA RS | HALCYON C | MERIDIAN GT | AEGIR LM |
|---|---|---|---|---|---|
| hook over engine while a note sounds, A-weighted dB: acid synth | +7.4 | +3.3 | +5.3 | +2.5 | +3.9 |
| ... guitar | +7.5 | +3.5 | +5.5 | +2.7 | +4.1 |
| hook notes found in hook + engine (recall / precision): acid synth | 0.99 / 0.94 | 0.88 / 0.99 | 0.96 / 0.98 | 1.00 / 0.95 | 0.90 / 0.98 |
| ... guitar | 0.99 / 0.95 | 0.95 / 0.98 | 0.95 / 0.96 | 1.00 / 0.95 | 0.95 / 0.99 |
| ... recall when the hook is at level 0 / 1 / 2: acid synth | 0.96 / 1.00 / 1.00 | 0.83 / 0.82 / 0.95 | 1.00 / 0.92 / 0.98 | 1.00 / 1.00 / 1.00 | 0.83 / 0.87 / 0.98 |
| ... guitar | 0.96 / 1.00 / 1.00 | 0.87 / 0.95 / 1.00 | 0.96 / 0.92 / 0.98 | 1.00 / 1.00 / 1.00 | 0.96 / 0.90 / 1.00 |

The hook reads over the engine as well as it did, and better under the two engines that are
busiest from 1 to 2.5 kHz (0.95 of its notes found under each, against 0.88 and 0.90). Band by
band it is less far over those two engines from 2.5 to 4 kHz than the synth was (−2 to +4 dB
against +3 to +11): that band was the bright filter, and it is what was given up.

Two envelopes on the bright sample, and why. With one slow envelope for every bright note the
slide and the accent lasted their beat but the short notes were no longer plucks, and the
detector found fewer of them (0.90 to 1.00 under an engine; in a recorded race 88 % of the
hook's sixteenths carried an onset). With one fast envelope every note was a pluck (0.95 to
1.00) and the slide was 7 dB down by the end of its beat. So the short notes take the fast one
and the accent, the slide and the held notes the slow one.

## The held notes' start (the owner's note on the guitar version)

The owner chose the guitar version and added: "the long held lead synth now definitely starts a
bit harsh." This is what was measured, what was found and what was changed. Only the start of
the high notes that ring on changed; every other note of the song is the same sample, envelope
and level.

**What was measured.** The first 100 ms of every kind of note in a lead role, in the race song
and both stings, each channel alone through the real driver: the level in 2 and 5 ms steps, whole
band and in 2 to 5, 5 to 8 and 8 to 12 kHz, against the same note's level from 100 ms on.

| note | 5 to 12 kHz, the loudest 5 ms of the first 50 | over the note's own sustain | |
|---|---|---|---|
| **the accent** (the high E, held 300 ms, the bright sample ringing on) | **−40.9 dBFS** | **+11.6 dB** | 30 ms of it, then gone within 6 ms |
| **the win's held notes** (its accent, and the last high A, 0.95 s) | **−39.1 dBFS** | **+9.2 dB** | the same shape |
| the slide's first note (E4, the bright sample ringing on) | −62.8 dBFS | +4.1 dB | nothing up there |
| the slide on the damped colour, the lose's long notes | −68.0, −62.6 dBFS | −5.9, +3.2 dB | nothing up there |
| the short bright notes (plucks, 140 ms) | −43.6 dBFS | +16.6 dB | a pluck: the note is over in 140 ms |
| the quiet double on G | the hook's figures, 13.6 dB lower | | |
| the chord stab (the acid tone, 134 ms; not changed since the first version) | −51.4 dBFS | +27.9 dB | short, not a lead, and as the owner first heard it |

In no band does any held note's whole-band level jump at its start (the accent's first 2 ms are
within 1.4 dB of its level 100 ms on), and none starts with a click. What the high ringing notes
have and no other held note has is a burst at the top: on the accent, 5 to 8 kHz at −42 to
−47 dBFS and 8 to 12 kHz at −44 to −48 dBFS for the note's first 28 ms, and then, within three
2 ms steps, −53 and −66 dBFS for the rest of the note. The acid synth's accent had 7 to 20 dB
less at 8 to 12 kHz in those 28 ms, and what it had fell away smoothly.

**Why.** The library's guitar sample is a 47 ms picked attack followed by a loop. The attack
carries upper partials for all of its length (4 to 8 kHz at the stored pitch, 24 to 29 dB under
the sample's peak) and the loop has almost none (31 and 44 dB under): at the loop point the top
of the tone stops. The accent plays the sample 1.32 times faster and the win's last note 1.76
times, so there the attack's top lies at 5 to 14 kHz and lasts 36 and 27 ms. On a short note
that is the pluck. On a note that is held, it is a bright start that switches to a round tone:
"starts a bit harsh". Lower down (the slide starts on E4, 0.66 times the stored pitch) the same
partials lie at 2.5 to 5 kHz and are part of how the note is found under an engine.

**The change.** One more sample of the same tone, `gtr_ring` (`tools/fgt/guitar_voices.py`
`soften`): `gtr_bright` with the top of its attack brought down onto the loop's own level. Above
4.2 kHz at the stored pitch, what the attack has over the loop is cut to 15 % at the note's
first instant and falls to nothing by the loop point; under 3.2 kHz nothing changes; the loop is
the same loop and the level is the same. A bright note that rings on takes it if it is C5 or
higher (`@gh`): the race's accent, and in the win the accent, the slide's E and the last held
A. The slide in the race (from E4) and every short note keep the samples they had. With the
softened sample on the low slide too, the detector lost the slide's first note more often under
the busiest engine (5 of 7 against 3 of 7), so it was kept to the high notes. A slower attack
on the envelope (6 and 10 ms) was tried as well and not used: the note's whole-band start was
level already, so it had nothing to fix.

**Before and after** (channel A alone, the real driver; 2 ms steps from the sample at which each
note begins to sound):

| the accent (the high E), 16 a pass | before | after |
|---|---|---|
| 5 to 8 kHz, the first 28 ms | −42 to −47 dBFS, then a 6 dB step down | −48 to −51 dBFS, easing to −53 |
| 8 to 12 kHz, the first 28 ms | −44 to −48 dBFS, then an 18 dB step down | −57 to −66 dBFS, no step |
| 5 to 12 kHz, the loudest 5 ms of the first 50 | −40.9 dBFS, +11.6 dB over the sustain | −48.4 dBFS, +4.2 dB |
| the first 20 ms' share of energy in 5 to 12 kHz | −20.3 dB | −27.7 dB (the sustain: −30.6; the acid accent's start: −14.3) |
| 2 to 5 kHz, the loudest 5 ms of the first 50 | −33.9 dBFS | −34.0 dBFS |
| whole band, the loudest 2 ms over the sustain | +1.4 dB | +1.3 dB |
| the note from 100 ms on: level, 2 to 5 kHz | −22.1, −36.9 dBFS | −22.1, −36.9 dBFS |

| the win's last held note (the high A) | before | after |
|---|---|---|
| 8 to 12 kHz, its first 22 ms | −44 to −48 dBFS | −54 to −58 dBFS |
| 5 to 12 kHz, the loudest 5 ms of the first 50 (its two held notes) | −39.1 dBFS, +9.2 dB over the sustain | −42.5 dBFS, +5.9 dB |

**Against the engine, after** (the same audition; the level rows are unchanged):

| | BISON V8 | SPARRA RS | HALCYON C | MERIDIAN GT | AEGIR LM |
|---|---|---|---|---|---|
| hook over engine while a note sounds, A-weighted dB | +7.5 | +3.5 | +5.5 | +2.7 | +4.1 |
| hook notes found in hook + engine (recall / precision) | 0.98 / 0.95 | 0.92 / 0.98 | 0.93 / 0.96 | 1.00 / 0.95 | 0.93 / 0.99 |
| ... before this change | 0.99 / 0.95 | 0.95 / 0.98 | 0.95 / 0.96 | 1.00 / 0.95 | 0.95 / 0.99 |
| ... the acid synth | 0.99 / 0.94 | 0.88 / 0.99 | 0.96 / 0.98 | 1.00 / 0.95 | 0.90 / 0.98 |
| recall with the hook at level 0 / 1 / 2 | 0.96 / 0.97 / 1.00 | 0.78 / 0.92 / 1.00 | 0.96 / 0.90 / 0.95 | 1.00 / 1.00 / 1.00 | 0.87 / 0.90 / 1.00 |

The hook stands as far over each engine as it did. The recall figures are 0.00 to 0.03 lower
than before the change and within 0.03 of the acid synth's under every engine (0.95 of the
notes over the five, as the acid synth had). No accent is among the notes lost: the notes that
changed sides are at steps 6, 16, 24 and 26, none of them an accent and none on the new sample;
they are the same sample, envelope and level in both builds. The detector sets its threshold
from the strongest onsets of the whole mix, so a change to the accents moves it for every note:
a figure from it is good to about 0.03.

## The song

137.8 BPM (`#ZenLen 208`, `#Timer 67`: a tick is 8.375 ms, a sixteenth 13 ticks), straight
sixteenths, A minor. One beat of pick-up, then a **32-bar loop of 55.7 s** with the kick and the
hook in its first bar.

**The hook** is one two-bar figure (written for an acid synth, played on an electric guitar), the
same notes all the way round:

    bar 1   A . . C A . G .   (rest)  . . . E'- - . D C
    bar 2   A . . C A . G .   E . G E   and then one of
            v1   the last E clipped: a beat of open space
            v2   a slide, E up to A, through that same beat

- **The rest**: beat three of bar 1 is empty (the kick is alone on it).
- **The accent**: the high E, pushed a sixteenth ahead of beat four and held; always on the
  bright sample, ringing on, half a decibel louder.
- **The slide**: v2's last beat, an upward portamento from E to A that arrives on the next
  downbeat. It is also the song's pick-up.
- **The split and the merge**: v1 and v2 alternate every two bars. One takes the open road, one
  slides through it, and both come home on the same downbeat (the next A). Nothing is
  synchronised to the car.

**One guitar.** `@gm` is the guitar damped; `@go` and `@gs` are the bright sample, plucked and
ringing on; `@gh` is the bright sample with its start softened, for the accent
(`tools/fgt/guitar_voices.py`, `../../library/README.md`; above). Which notes take the bright
tone is the hook's colour, and the form:

| level | notes on the bright sample |
|---|---|
| 0 | the accent only |
| 1 | the accent and the C on the "a" of one |
| 2 | every note but three (the second A, and the D and C after the accent stay damped) |

| section | bars | starts at (first pass) | what happens |
|---|---|---|---|
| pick-up | 1 beat | 0:00.0 | the slide, E up to A, and four soft hats |
| A | 1–4 | 0:00.4 | kick on every beat, the hook (level 0), off-beat hats; the bass from bar 3 |
| A' | 5–8 | 0:07.4 | claps on two and four, a sixteenth after each hat; hook level 1 |
| B | 9–12 | 0:14.4 | the chord stabs (Am7, on the "and" of one and the "a" of two); hook level 1, then 2 |
| C | 13–16 | 0:21.3 | the lift: the bass to F, then G (the stab is Am7 over F, Dm7 over G); hook level 2, open hats, the hook doubled a few cents sharp: the brightest the figure gets |
| C' | 17–20 | 0:28.3 | home on A with everything; a third stab under the accent's tail |
| D | 21–24 | 0:35.3 | damped again: kick, bass, hook level 0; claps and stabs come back in bar 23 |
| E | 25–28 | 0:42.2 | the climb: the bass on D, D, F, G (Dm7, Dm7, Am7 over F, Dm7 over G); hook level 1 |
| F | 29–32 | 0:49.2 | everything, level 2 |
| the drop | bar 32, beats 3–4 | 0:55.3 | kick, bass, hats, claps and stab stop; the guitar figure alone (E . G E and the slide) |
| (loop) | | 0:56.2 | bar 1: the kick lands with the hook's A |

The brightest variation arrives at bar 13 and holds through bar 20, the middle of the loop. The
harmony never leaves A minor: a tonic pedal, a lift to the flat VI and flat VII, a climb from
the iv. The stab is one minor-seventh chord sample moved in parallel (Am7 and Dm7), so the
flat VI and flat VII are heard as Am7 over F and Dm7 over G. The bass's every fourth bar on A
turns through the flat third and the flat second (C, B flat) back to A.

## The voices

| voice | file | BRR bytes | used for |
|---|---|---|---|
| guitar, damped | `../../library/gtr_muted.wav` | 882 | the hook's damped notes and (ringing on) its slides; the lose's lead |
| guitar, bright | `../../library/gtr_bright.wav` | 882 | the hook's bright notes and its slides; the win's lead |
| guitar, bright, a softened start | `../../library/gtr_ring.wav` | 882 | the high notes that ring on: the hook's accent; the win's accent, slide and last note |
| acid synth, muted | `../../library/acid_muted.wav` | 324 | the bass |
| chord stab | `../../library/acid_stab.wav` | 1,440 | a minor-seventh chord of the acid tone, written on its root |
| kick | `../../library/acid_kick.wav` | 1,152 | four on the floor |
| closed hat | `../../library/closed_hat.brr` | 1,530 | hats; its entry also carries the noise generator for the open hat |
| the game's clap | `../../samples/clap.wav` | 0 | claps (resident with the effects) |
| **total** | | **7,092** | with the instrument entries the tool counts 7,156 B |

The three `gtr_*.wav` are derived voices, made from one library sample (`electric_guitar.brr`) by
`tools/fgt/guitar_voices.py`; the three `acid_*.wav` the song still loads are derived voices,
made from two library samples (`synth_bass.brr`, `kick.brr`) by `tools/fgt/acid_voices.py`. Both
scripts work the way `tools/fgt/library_voices.py` makes the title's: decoded, overdriven
(`tanh`), filtered, stored on the 250 Hz grid. Their provenance rows and checksums are in
`../../library/README.md`. `closed_hat.brr` is a byte copy of the library's file. No recorded,
sampled or downloaded audio is used. (`acid_bright.wav`, the first version's accent, is still
in the library and is no longer loaded.)

**Why two samples, and not an envelope or a gain.** An S-DSP voice has an envelope and a gain
and no filter: either changes how loud a note is, never its spectrum. The two guitar samples are
level with each other (a bright note is within a decibel of the same note damped) and differ in
colour by 4 to 8 dB above 2 kHz; the damped voice's envelope then makes it short. The two cost
1,764 B together, what the synth's bright sample alone cost (`gtr_ring`, the bright sample
with its start softened, is another 882 B).

## Channels

| channel | part |
|---|---|
| A | the hook |
| B | bass (dry) |
| C | kick (dry) |
| D | hats (dry) |
| E | claps |
| F | chord stabs |
| G | the hook again, a few cents sharp and quiet (bars 13–20 and 29–32) |
| H | ghost hats between the sixteenths (the same bars) |

Sound effects take H first and then G, and mute the song there; the engine holds one of them for
the whole race. So **nothing structural is on G or H**: the song is complete on A–F. With G and H
muted the loop's level moves by 0.1 dB.

The echo is 112 ms, a sixteenth at this tempo to 3 ms, volume 24, feedback 46, through the race
songs' low-pass filter: the hook's repeats fall on the grid, darker each time, on the hook, the
stabs and the claps. Kick, bass and hats are dry. No sound effect uses noise, so the effects
never mute the open hat.

## The two stings

In the race song's key and tempo, on its voices, complete on A–F. Each starts with a beat's
rest (the game brings a new song's level up over its first quarter of a second).

- **`win_race_m`** (a beat's rest and 3 bars, 5.0 s to its last hit, no loop point): the hook's
  first bar picked hard; a climb, A C D E G, over the bass on F and then G, and the
  hook's slide carried up to the high A; that A held over Am7 while the kick walks to a last hit
  on beat three. A cold stop.
- **`lose_race_m`** (a beat's rest and 3 bars, 5.4 s, no loop point): half-time, the guitar
  damped and, where it slides, ringing on. The hook's first cell, and where the race's hook
  slides up and home, this one slides down, twice, a step lower each time; the bass falls A – G – F and settles through B flat (the
  flat second) on A. Two soft chords, a kick a bar, one clap. The last note fades.

## Level ramp, loop seam and the music test's reading

- **The first bar.** The game raises a new song's level over its first frames. The song starts
  with a beat of pick-up, so the ramp falls on the pick-up and bar 1's kick and hook sound at
  full level on the first pass. Measured on the ROM at a race's start: the pick-up keys on
  at volume 0, the volume climbs over frames 9 to 20 of the song, and bar 1's kick and A sound on
  frame 26 at the full volume.
- **The seam.** In bar 32's last two beats only channel A (and its double on G) sounds, and it
  sounds without a gap longer than 33 ms: E (to tick 126), G (130 to 140), E slurred into the
  slide (143 to 207 of 208). The music test reads ten quiet frames as a new pass; there are none.
- **The stings** hold a bass note (or the lead) under every rest, so neither has ten quiet
  frames inside it.

## `audio_banks.py check` (verbatim)

```
$ python3 tools/fgt/audio_banks.py check songs/race_m songs/race_m:win_race_m songs/race_m:lose_race_m --effects race
song         common      song    echo     free
race_m        23355      1592   14336    21925
win_race_m    23355       520   14336    22997
lose_race_m    23355       224   14336    23293
(free = 65536 - driver 4328 - common - song - echo; the least allowed is 512)
the effects take 16199 B of common data; the bank's songs' own samples (with their instrument entries) take 7156 B
with the bank's largest song data + echo (15928 B) and the 512 B margin there is room for 28569 B of the songs' own samples; +21413 B
tad-compiler check: Project is valid and will fit in audio-RAM
FITS
```

## Measured (the real driver, `fgt-render`, from the bank project the tool builds)

Mono sum, one loop. "Lead over band": channel A alone against channels B–H, A-weighted.

| section | RMS dBFS | peak dBFS | A-weighted dBFS | lead, A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|---|
| A (bars 1–4) | −20.2 | −7.3 | −26.6 | −27.1 | −23.5 | +9.3 |
| A' (5–8) | −19.6 | −6.0 | −26.0 | −27.1 | −22.6 | +5.5 |
| B (9–12) | −19.2 | −5.6 | −25.1 | −26.8 | −22.3 | +3.0 |
| C (13–16) | −18.7 | −4.9 | −23.9 | −26.6 | −21.9 | +1.6 |
| C' (17–20) | −18.5 | −5.2 | −23.7 | −26.6 | −21.9 | +0.9 |
| D (21–24) | −19.3 | −5.7 | −25.7 | −27.1 | −23.5 | +4.6 |
| E (25–28) | −19.3 | −5.5 | −25.1 | −27.1 | −22.6 | +2.2 |
| F (29–32) | −19.0 | −5.2 | −23.9 | −26.6 | −21.9 | +1.6 |
| the loop | −19.2 | −4.9 | −24.9 | −26.9 | −22.5 | +2.9 |

(On the acid synth the loop measured −19.1, −4.5, −25.0, −27.0, −15.9, +2.7: the mix is where it
was, and the lead's share of energy above 3 kHz is 6.6 dB lower.)

The loop peaks at −4.9 dBFS (−4.8 in the ROM's recording, at 48 kHz), no clipped sample. The
second pass measures the same RMS as the first to 0.01 dB (the echo does not build up). Every written hook
and bass note of 9 ticks or longer was pitch-checked against the score in the render (216 hook
notes, the worst 9 cents off; 168 bass notes, the worst 5 cents), and the slide traced: it
leaves E4 110 ms after the E is struck and arrives on A4 with the bar line (the driver's
portamento, as before).

Against the six race songs of int29, measured the same way (80 s of each from its start): its
RMS is 0.8 dB above the hottest of the six (−19.3 against −21.8 to −20.1: the kick's low end) and
its peak is inside theirs (−4.9 against −7.0 to −4.6), inside the −3 to −6 dBFS window; its
A-weighted level is inside the six (−25.1 against −26.5 to −24.1). The lead's share of energy
above 3 kHz is −22.5 dB against −21.6 to −6.3 (rounder than all six), and it sits +3.3 dB over
the band, A-weighted, against −3.3 to +3.7.

| sting | RMS dBFS | peak dBFS | A-weighted dBFS | lead's energy above 3 kHz dB | lead over band, A-weighted dB |
|---|---|---|---|---|---|
| `win_race_m` | −19.0 | −4.3 | −23.6 | −16.9 | +3.5 |
| `lose_race_m` | −22.8 | −6.0 | −28.5 | −31.6 | +4.7 |

(On the acid synth: the win −18.9, −4.0, −23.6, −9.5, +3.4; the lose −22.4, −6.1, −28.6, −34.3,
+4.6. Each sting's lead has its own level, set so that it sits over its band where it sat. The
win's held high A was the brightest note in the bank; it is the guitar's ringing sample now.)

**Against the engine** (the owner's audition: the kick and the hook with the race's engine at
racing speed; five engine families, each sent its pitch commands as the game sends them, measured
over the frames at rev step 11 or more):

| | worst of five engines | best |
|---|---|---|
| the hook's level over the engine's while a note sounds, A-weighted | +2.7 dB | +7.5 dB |
| the kick's level over the engine's in the 100 ms after each hit | +5.0 dB | +7.7 dB |
| the hook's written notes found by an onset detector in hook + engine (F-measure; 0.86 with no engine, where the echo's repeats count against it) | 0.96 | 0.98 |

(The acid synth's row by row: +2.5 and +7.4 dB; 0.93 and 0.98. The table engine by engine is
above, in "The hook's instrument".)

The first draft, on the library's own synth bass and kick, had the hook level with the engine
(−0.5 dB at worst) and nothing of the kick above the engine's band (−7 to −11 dB against it above
300 Hz); the derived voices, the hook's level and the kick's drive come from this measurement. The
guitar's level and its two samples were set by the same measurement.
