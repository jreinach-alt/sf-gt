# `assets/fgt_audio` — SUPERFORGE GT music and sound effects

One Terrific Audio Driver (TAD) project, `fgt.terrificaudio`: 28 synthesised
samples, nine songs, 40 sound effects, and the checked-in `ca65-export` the
ROM embeds. Built and checked with `tad-compiler` at the vendored pin
(`822164b`, see `vendor/tad/README.md`).

## Provenance — everything is synthesised here

**No sampled, recorded, downloaded or ripped audio is used.** Every wav under
`samples/` is computed by [`tools/fgt/gen_audio_samples.py`](../../tools/fgt/gen_audio_samples.py)
(numpy + standard library, fixed seeds, byte-for-byte reproducible). Every
song in `mml/` and every effect in `sound-effects.txt` was written for this
game; no melody, bass line, progression-with-melody, drum signature or sample
is taken from any existing game or recording.

The generated `export/tad_audio_data.asm` carries tad-compiler's Unlicense
header; the loader and driver binaries inside `export/tad_audio_data.bin` are
Terrific Audio Driver code (Zlib, © Marcus Rowe).

## Regenerating

```bash
# 1. samples (deterministic)
python3 tools/fgt/gen_audio_samples.py assets/fgt_audio/samples

# 2. the engine ladder section of sound-effects.txt (deterministic)
python3 tools/fgt/gen_engine_ladder.py assets/fgt_audio/sound-effects.txt

# 3. tad-compiler at the pin (once, ~1 min)
git clone https://github.com/undisbeliever/terrific-audio-driver.git /tmp/tad
git -C /tmp/tad checkout 822164b
cargo build --release --manifest-path /tmp/tad/Cargo.toml -p tad-compiler

# 4. the export, from assets/fgt_audio/
/tmp/tad/target/release/tad-compiler ca65-export --lorom \
    --segment AUDIO_DATA0 \
    -a export/tad_audio_data.asm \
    -b export/tad_audio_data.bin \
    -i export/tad_audio_enums.inc \
    fgt.terrificaudio
```

Commit the three export files together. `tad-compiler check fgt.terrificaudio`
re-runs the audio-RAM check for every song without writing anything.

The review renders and measurements (not needed by the build):

```bash
bin=$(tools/fgt/audio_render/build.sh /tmp/tad /tmp/fgt_render)
python3 tools/fgt/audio_review.py     "$bin"     # songs  -> review/*.wav, metrics.txt
python3 tools/fgt/audio_review_sfx.py "$bin"     # effects -> review/sfx_*.wav, metrics_sfx.txt
```

`fgt-render` runs the real SPC700 driver binary on TAD's own S-SMP/S-DSP
emulator crate and models the CPU-side queue (one effect per frame, lowest id
wins), so the wavs are what the console would play.

## Numbers

| | |
|---|---|
| `export/tad_audio_data.bin` | **37,754 B** |
| common audio data (every sample + every effect) | 24,080 B, loaded at ARAM `$10E8` |
| … of which BRR samples | 22,932 B (28 samples) |
| … of which sound effects | 653 B (40 effects) |
| pitch table | 123 of 256 entries |

**The export needs two ROM banks.** The generated `.asm` puts the
`LoadAudioData` routine (51 B) and the first `$7FCD` bytes of the `.bin` in
segment `AUDIO_DATA0`, filling that bank exactly, and the remaining `$13AD`
(5,037) bytes in segment **`AUDIO_DATA1`**. It link-asserts that both
segments start at `$8000` and that `AUDIO_DATA1` is in the bank **immediately
after** `AUDIO_DATA0` (`LoadAudioData` computes the bank by adding to
`AUDIO_DATA_BANK`). So the linker config must map two adjacent LoROM banks,
and the `tad_rom` claim becomes two adjacent whole windows (65,536 B). The
second bank has 27,731 B free for growth.

Audio RAM is 65,536 B; the driver and its variables end at `$10E8` (4,328).
Per song (`tad-compiler` checks each; all fit):

| song | song data | echo buffer | ARAM end | free |
|---|---|---|---|---|
| `title` | 1,760 | 10,240 (80 ms) | 40,408 | 25,128 |
| `garage` | 2,420 | 14,336 (112 ms) | 45,164 | 20,372 |
| `race_a` | 1,512 | 10,240 (80 ms) | 40,160 | 25,376 |
| `race_b` | 1,186 | 16,384 (128 ms) | 45,978 | **19,558** |
| `race_c` | 1,366 | 10,240 (80 ms) | 40,014 | 25,522 |
| `race_d` | 1,022 | 10,240 (80 ms) | 39,670 | 25,866 |
| `win` | 276 | 12,288 (96 ms) | 40,972 | 24,564 |
| `lose` | 126 | 16,384 (128 ms) | 44,918 | 20,618 |
| `results` | 646 | 12,288 (96 ms) | 41,342 | 24,194 |

The tightest song (`race_b`) leaves 19.1 KiB.

## Integration notes

- **Stereo.** `tad-audio.s` boots in `TadAudioMode::MONO`, where every pan in
  the MML is ignored. The mixes are checked in both modes; the stereo image
  needs the game to select `STEREO` (it does, before the first song loads:
  `game/forge_gt/main.asm`).
- **Channels G and H belong to the sound effects.** The driver plays at most
  two effects, on the DSP voices of song channels H (first choice) and G, and
  mutes the song channel while it does. In a race the engine note holds H
  permanently and every rev change and event touches G. Every race song is
  therefore a complete six-voice arrangement on A–F (lead, bass, two drum
  channels, harmony, counter-part); G and H carry only doublings, a harmony
  line under the lead and extra percussion. The front-end songs follow the
  same rule (the menu effects take the same two voices), and `results` uses
  only A–F. Measured loss with G and H removed: 0.0 to 0.5 dB of RMS
  (`review/metrics.txt`).
- **Levels.** Race songs peak between −3 and −6 dBFS on their own so the
  engine (peak about −15 dBFS) and an event (peak about −12 dBFS) fit on top;
  a 25 s race mix with all three measured −4 dBFS peak and no clipped sample
  (`review/metrics_sfx.txt`). The front-end songs sit in the same window
  (`title` −3.6, `garage` −3.4, `results` −4.1 dBFS peak; −3.6 / −3.6 / −4.4
  in mono mode). `SET_GLOBAL_MUSIC_VOLUME` /
  `SET_GLOBAL_SFX_VOLUME` remain available to rebalance at run time.
- **Tick length and fades.** The driver applies `SET_GLOBAL_MUSIC_VOLUME` to
  the voices when it next processes the song, i.e. once per song tick, and
  the game fades the music with the screen, one volume step a video frame —
  in half the time when the next song is waiting to load (menu → race),
  after which the old song is stopped. A song whose tick is longer than a
  frame therefore lags the fade: the first
  draft of the new `garage` had a 19 ms tick and was stopped at 41 % of its
  level instead of 27 %, which fails `tests/test_forge_gt_audio.py`. `garage`
  and `results` are written with `#ZenLen 192` (9.5 and 8.6 ms ticks) for
  that reason; `title` (14.5 ms) only ever takes the sixteen-frame fade.
  Any song that can be playing when a scene changes should keep its tick
  under 16 ms.
- **Stings.** `win` and `lose` have no loop point: they play once and the
  driver goes quiet. Load `results` afterwards.
- No effect uses the S-DSP noise generator or enables echo, so an effect
  never changes how a song sounds beyond taking a channel.

## Songs

All original. Tempo is in quarter-note beats per minute.

| song | tempo, key | length | what it is |
|---|---|---|---|
| `title` | 172, C minor → C major | 2-bar intro + 44.5 s loop | rock-fusion statement |
| `garage` | 132, G minor | 4-bar intro + 73.0 s loop | front-end dance-rock loop |
| `race_a` | 148, A major | 4-bar intro + 51.8 s loop | coast / alpine |
| `race_b` | 116, E dorian | 4-bar intro + 66.0 s loop | night city |
| `race_c` | 160, E minor | 4-bar intro + 48.0 s loop | desert / high speed |
| `race_d` | 168, D minor → F major | 4-bar intro + 45.7 s loop | finale |
| `win` | 150, A major | 5.6 s, no loop | victory sting |
| `lose` | 108, D minor → C major | 4 s, no loop | consolation sting |
| `results` | 145, C mixolydian | 19.9 s loop | rock tally loop |

**`title`** — The statement of the game, in the race songs' language and
faster than any of them. Two bars of a sixteenth-note riff in unison (pick
bass, root-and-fifth guitar, the saw lead two octaves up), then the hook at
2.8 s: three rising eighths to a held note, the same again a third higher,
and a falling answer, over Cm – E♭ – B♭ – F with a galloping bass, 3+3+2
guitar accents and a muted-guitar sixteenth engine. The hook comes twice;
the second time its last phrase climbs instead of falling and a harmony line
joins. The lift is eight broad bars on brass over A♭ – B♭ – Gm – Cm with
open hats on every off-beat, arriving the second time on C **major**. Then
the riff alone for two bars, the riff with the lead, and the hook's first
three notes climbing A♭ – B♭ – G into a snare roll and the top of the loop.

**`garage`** — The tune the player hears most, so it is a notch under the
title (132 against 172, a kick on every beat instead of a gallop) but it
does not sit back: a synth bass bouncing root – octave, a back-beat snare,
an arpeggio in sixteenths and a muted-guitar chug. The hook is one dotted
3+3+2 figure on a pulse lead, four bars over Gm – E♭ – B♭ – F, and then it
gets out of the way for four. A2 repeats it with a harmony line, off-beat
power-chord stabs, open hats and a second half that climbs; B is a
breakdown (a syncopated bass riff, a break-beat, a guitar scratch — no lead
for four bars, then a low saw phrase over the dorian C major chord); C is
the lift, long saw notes over E♭ – F – Gm and a snare build on D; A3 is the
hook with the full band and the arpeggio an octave up. The harmony is triads
and fifths throughout: none of the four-note chord samples is used.

**`race_a`** — Bright and driving: slap bass in octaves, a 3+3+2 chord stab,
a muted-guitar chug, and a saw lead whose phrases start with a rest and rise
to a dotted long note. Second time through, a harmony line a third or sixth
under the lead; then eight broader bars on brass over a string pad; then a
call-and-answer build on a repeated-note figure.

**`race_b`** — Electro-funk: a synth-bass riff with sixteenth rests and octave
jumps on a i–IV dorian vamp, claps on two and four, sixteenth hats, off-beat
chord stabs and a "scratch" guitar. The pulse lead is syncopated and leaves
gaps; the middle eight holds long saw notes over C – D – Em and a suspended
dominant.

**`race_c`** — Rock-fusion: an overdriven root-and-fifth guitar (one voice —
the sample holds both notes) chugging eighths, pick bass, organ, a minor-key
saw theme. A half-time middle opens out over C – D – Em; then a
sixteenth-note break that climbs a dominant arpeggio back to the top.

**`race_d`** — The finale: an urgent minor theme (two repeated notes and a
leap) over an eighth-note string ostinato and 3+3+2 chord hits, then the same
tempo turns to the relative major for a broad brass anthem, twice.

**`win`** — Three rising calls (tonic, subdominant, dominant), leading tone to
tonic, a ringing last chord and a crash.

**`lose`** — A falling line over a minor ninth and a dominant ninth that
settles on a major ninth: disappointed, not defeated.

**`results`** — A twelve-bar rock loop in C mixolydian at 145: an eight-bar
tune on the saw lead over C – C – B♭ – F with the title's guitar accents and
muted-guitar sixteenths, then a four-bar tag, three rising triads over
A♭ – B♭ – C (the cadence the title's anthem arrives on) and a drum fill, so
the loop keeps turning. Only six channels are used — the credit tick plays
constantly on this screen.

### What the project's earlier audio research changed

That research measured how period soundtracks for this hardware are actually
built. It was used for technique only; no note of any analysed piece is used.

- **Envelope is a property of the instrument, set at key-on.** Leads here are
  instant attack and flat sustain (`adsr 15 7 7 0`) and are shaped by note
  length; basses decay slowly through the sustain; drums play at fixed gain
  with the decay baked into the sample.
- **Echo: short, quiet, fed back a little.** The measured racing reference
  was an 80 ms delay, echo volume about a quarter of full scale, feedback
  about 30. Every looping song uses exactly that region (80–128 ms, volume
  26–28, feedback 32–40); only the two stings go slightly wetter. An earlier
  listening test found a 240 ms delay at high volume read as a repeated note
  rather than space — nothing here is longer than 128 ms or louder than 36.
- **Vibrato is small, fast and delayed.** About 18 cents on the saw leads
  and 16 cents on the brass and the `garage` lead, starting 70–135 ms into
  the note. The rate is a whole number of driver ticks, so it follows the
  tempo: 7.2–8.6 Hz on the saw leads, 4.9–5.8 Hz on the brass and on the
  `race_b` pulse, 6.6 Hz in `garage` (measured on one held note of each
  front-end lead: 8.3, 6.7 and 7.4 Hz for `title`, `garage`, `results`).
- **Balance.** Lead roughly level with the rhythm section and about four
  times (12 dB) above the harmony; lead slightly off-centre, bass and kick
  centred, harmony parts spread. `review/metrics.txt` has the per-channel
  levels that were tuned against this (measured: harmony 9 to 16 dB under the
  lead, except in the songs built on the root-and-fifth guitar — `race_c`,
  `title`, `results` — where it is deliberately closer, 5 to 7 dB).
- **Leads rest.** The research flagged a constant arpeggiated lead as the
  thing that made an earlier racing tune sound mechanical, and gave a target
  of the lead sounding 40–75 % of the time with a rest after most phrases.
  The arpeggios here are in the accompaniment; the leads are phrases with
  pickups, dotted rhythms and long notes. By note length the front-end leads
  play 75 % (`title`), 72 % (`garage`) and 74 % (`results`) of their loops;
  `metrics.txt` counts echo and release tails as sounding, so its figure
  reads about ten points higher.
- **The loop seam keeps moving** — every loop ends with a fill or a pickup,
  never a held final chord.
- **Counter-lines move when the lead holds** (the arpeggio and the guitar
  chug under the held notes of the `garage` hook, the muted-guitar sixteenths
  in `title`, the harmony lines in the race songs).
- **Bass must not be bright.** A bass with its energy in the kilohertz range
  had sounded like "static"; the basses here have spectral centroids of
  about 0.4 kHz (finger), 0.7–0.8 kHz (synth) and 1.0–1.1 kHz (slap, with
  its octave pops).
- **Sample craft.** Periods of 128 / 64 / 32 samples so every loop is a whole
  number of BRR blocks and every instrument shares one tuning family; an
  evolving attack followed by a short frozen loop; peaks held under three
  quarters of full scale for the Gaussian interpolator; detune needs a long
  multi-cycle loop (the string pad is 64 and 65 cycles in 2,048 samples).
- **Eight voices, two of them borrowed.** Hence the one-voice chord samples
  and the one-voice root-and-fifth guitar.

### The first front end (`mml/alt_v1/`)

The title, menu and results songs above are the SECOND set. The first —
a 112 bpm brass statement in G, a 96 bpm fusion groove in D on ninth-chord
voicings with vibes, and a vibes tally loop in F — was replaced after the
owner played the game: cosy, and liked, but not the hard-charging front end
a racing game wants. Those three MML files are kept in `mml/alt_v1/`. They
are not in the project file and not in the export; to hear or restore one,
copy it over its namesake in `mml/` and re-export.

## Sound effects

Export order (the id is the index; **lower id wins** when the game queues two
in one frame) and class:

| id | name | class | flags | length | use |
|---|---|---|---|---|---|
| 0 | `count_go` | high | one, uninterruptible | 0.49 s | start signal |
| 1 | `final_lap` | high | one, uninterruptible | 0.70 s | final-lap fanfare |
| 2 | `lap_chime` | high | one, uninterruptible | 0.40 s | lap completed |
| 3 | `count_beep` | high | one, uninterruptible | 0.11 s | countdown 3-2-1 |
| 4 | `wall_hit` | normal | one, interruptible | 0.23 s | barrier impact |
| 5 | `car_contact` | normal | one, interruptible | 0.12 s | car-to-car knock |
| 6 | `gear_shift` | normal | one, interruptible | 0.05 s | gear change clunk |
| 7 | `purchase` | normal | one, interruptible | 0.42 s | shop: bought |
| 8 | `menu_select` | normal | one, interruptible | 0.16 s | confirm |
| 9 | `menu_back` | normal | one, interruptible | 0.15 s | cancel |
| 10 | `menu_deny` | normal | one, interruptible | 0.16 s | not allowed |
| 11 | `menu_move` | normal | one, interruptible | 0.04 s | cursor |
| 12 | `credit_tick` | normal | one, interruptible | 0.02 s | prize-money count |
| 13–36 | `engine_00` … `engine_23` | normal | one, interruptible | 0.11 s grain | the engine ladder |
| 37 | `tyre_squeal` | low | one, interruptible | 0.20 s grain | sliding |
| 38 | `kerb_rumble` | low | one, interruptible | 0.19 s grain | on a kerb |
| 39 | `offroad_rumble` | low | one, interruptible | 0.20 s grain | grass / sand |

Why this order:

- **Rare cues first.** A cue that happens once must not lose the frame's
  single queue slot to something that will be queued again anyway. The four
  race cues are also *high priority* and *uninterruptible*: the driver always
  finds them a channel and nothing cuts them short.
- **Events next**, interruptible, so a newer event can take over the event
  channel.
- **The engine after every event**: it is re-queued ten times a second, so
  losing a slot costs one frame (see the protocol).
- **Surface loops last and in the low-priority class**: the driver drops a
  low-priority effect when both channels are busy, so a squeal waits politely
  while the engine and an event are sounding instead of displacing either.

`wall_hit` and `car_contact` are worth queuing with
`Tad_QueuePannedSoundEffect` (pan 0–128) for the side of the impact.

### The engine ladder and how to retrigger it

`engine_00` (idle) to `engine_23` (redline) are 24 steps **one equal-tempered
semitone apart**: firing rate 55 Hz × 2^(k/12), i.e. 55.0 to 207.7 Hz, just
under two octaves. The game has no pitch control over the driver, and the
driver cannot move a playing effect to another effect's pitch, so each step
is a separate effect that plays one **14-tick (112 ms) grain** of the engine
sample at a fixed level, with no key-off inside it.

**Protocol — do exactly this:**

1. Once per frame work out the rev step `k` (0–23).
2. **Every 6th frame** (99.8 ms), mark the engine as due.
3. When the engine is due, queue `SFX::engine_00 + k` **after** any event has
   been queued for this frame, and only if the queue is still empty
   (`Tad_sfxQueue_sfx == $FF`). If the queue was taken, leave the engine due
   and try again next frame.
4. Do **not** queue the engine more often than that, and do not queue on
   "step changed": a different step is a different effect, so it starts on
   the *other* channel while the old grain is still sounding.

What happens in the driver (read from `cmd__play_sound_effect` at the pin and
confirmed by measurement):

- Same step as last time: the grain is still sounding (it has about a tick
  left), the ids match, and the driver restarts it **in place**. Every start
  sends a key-off first, so the join is a 7 ms fall to about 20 % and a
  restart of the sample — measured as a ±1 dB wobble in 25 ms RMS, no gap.
- Different step: the new grain starts on the other effect channel and the
  old one finishes its last tick or two: a short overlap, measured as a
  bump of up to +5 dB for one 25 ms window and never a hole (0 windows below
  −45 dBFS in a 9.4 s sweep up and down the ladder).
- Both channels busy (engine + an event): the new grain replaces whichever
  effect has fewer ticks left, which is the old engine grain. In the measured
  contention test (engine held, a squeal running, five events) the engine's
  own band never dropped out and every event was audible.

Be clear about what this is: a **granular** drone, re-struck ten times a
second. Each grain restarts the sample, so the tone has a 10 Hz texture on
top of the firing rate. The engine sample was designed for that — four
unequal firing pulses per loop, so it is already rough, and the loop starts
on a pulse edge so a restart lands on a transient the sound already has —
but it is not a seamless sustained note, and the driver cannot produce one
from the sound-effect side.

Surface loops (`tyre_squeal`, `kerb_rumble`, `offroad_rumble`) use the same
rule on their own cadence: **every 10 frames while the condition holds**,
queued after the engine, only if the queue is empty, otherwise next frame.
Play one surface loop at a time.

A summary for the frame loop:

```
events      -> Tad_QueueSoundEffect / Tad_QueuePannedSoundEffect, any frame
engine      -> if (frame % 6 == 0) engine_due = 1
               if (engine_due && queue empty) { queue engine_00 + k; engine_due = 0 }
surface     -> if (on_surface && frames_since >= 10) surface_due = 1
               if (surface_due && queue empty) { queue it; surface_due = 0 }
Tad_Process -> once, last
```

## What was verified, and how

Compiled: `tad-compiler check` and `ca65-export` at the pin, all nine songs
within audio RAM. The export as regenerated for the front-end rewrite
(`title`, `garage`, `results`) has song and effect enums byte-identical to
the previous export's. It was linked into the GT ROM (`make forge_gt`: the
generated link asserts hold) and `tests/test_forge_gt_audio.py` passed
against that ROM — music sounding on the title, in the menu and in the
race; both scene-change fades — in a private copy of the tree, not in the
repository tree itself. (That test does not check which song plays on
which screen.)

Rendered and measured (`review/metrics.txt`, `review/metrics_sfx.txt`), not
listened to:

- every song in stereo and in mono mode: peak, clipped-sample count (zero
  everywhere), RMS, quietest and loudest second, longest silence;
- every channel solo: RMS, peak, spectral centroid, share of time sounding —
  the balance was tuned against these;
- the six-channel mix without G and H;
- every looping song for one extra pass: correlation of the 50 ms RMS
  envelope of pass 2 against pass 1 (0.9994–1.0000) and the level difference
  (within 0.01 dB — the echo does not build up, and no channel comes round
  the loop on a different instrument or volume than it started with);
- all eight channels of every song are the same length in ticks, so nothing
  drifts across the loop;
- every effect alone (length, peak, RMS); every engine step held (firing rate
  from the waveform period: within 30 cents of intended, steps are 100 cents
  apart; level continuity); the ladder swept up and down; engine + squeal +
  events contending for two channels; a race song with the engine and events
  on top.

The numbers say the songs are in tune, in time, balanced to the stated
targets, loop without a level step and do not clip. They do not say the
music is good. That needs ears: `review/` has a 16 kHz mono wav of every song
(one pass and the seam), the effects, an engine sweep and a race mix.
