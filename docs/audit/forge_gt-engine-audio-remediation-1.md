# SUPERFORGE GT — engine audio: remediation-1 (audit-1's findings) and the rivals heard

Branch `claude/fgt-engine-audio`, on top of the audit-1 report (`c3b2b65a`;
the audited code `f81d4c80`, ROM `cf322042…`). Not pushed. Part 1 answers
`docs/audit/forge_gt-engine-audio-audit-1.md` §9 finding by finding; Part 2
is the owner's new feature, the rivals heard near the player. The owner had
approved the engine sound: no timbre, family, pitch range or step resolution
changed (every one of the 20 engine loops is byte-identical; the only change
to their effects is the start, A1-12).

Every number here was measured in this round: on the Mesen2 lockstep core
(one `SF_MESEN_HOME` per process, never more than two emulator or heavy jobs
at once) from frozen copies of each build (the ROM, `assets/`,
`symbol_map.json`), or offline on TAD's own S-SMP/S-DSP emulator
(`fgt-render`, built against a fresh clone of the pin with the three
patches). The scratch instruments named here (`merge_scan.py`,
`cost_an.py`, `topend.py`, `capture.py`, `rival_render.py`, `plants.py`,
`offline.py`, `stats.py`) lived in the session's scratch directory and are
not committed; the committed ones are `tests/fgt_engine_probe.py` (extended:
the driver's note counts, its virtual voices, its effect channels' state)
and `tests/test_forge_gt_engine_audio.py` (46 tests).

Builds: the base `8f79ece8` `d5bae416…`; the audited `f81d4c80`
`cf322042…`; this round's code (`8cb8214a`, `447e0c13`, `fb22b1be`) **`572b48a88105a5608058fcfc2f7ca76f`**.
The frame and cost measurements of §A1-1 were made on `286c8d6f…`, which
differs from it only in the engine's restart back-off (§A1-5: a decrement a
frame) and a branch target in the rivals' single/pack hysteresis (Part 2) —
not on any dearest frame's path. `make microzero
racer`: `008b19045c002c1026f87696e9350472` / `c6021c66b674d3a88c89db16f4708c26`,
unchanged — the fork stays opt-in for GT.

## Part 1 — audit-1's findings

### A1-1 (MEDIUM) — the PAL margin: FIXED, 294

**Change.** A frame that runs two race ticks (PAL, every fifth: `US_SUB &
FGT_SUB_CATCH` after `fgtr_tick`) is the dearest the game has; on it the
sound now does the least it can: `fgsn_tick` works out no engine pitch
(`fgsn_pitch`) and no rivals (`fgsn_rival`) and sets `US_ENG_HOLD`, and
`fgt_engine_send` (and with it `fgt_rival_send`) clears it and sends nothing
— the pitch waits a frame (`engine/features/fgt_snd/fgt_snd.asm` fgsn_tick
@racing; `game/forge_gt/main.asm` fgt_engine_send's head). The surface grain
still runs (a compare). The send threshold is computed once a frame
(`US_ENG_DUE` bit 0), and the driver's report is read at most once a frame
(`fgt_sfx_ids`, shared by the engine and the rivals). The "skip the read on
a back-to-back send" idea was not taken: an event can take the engine's
channel between two frames, and a pitch sent on a stale report would bend
the event.

**Measured** — the merge, `merge_scan.py`: HALCYON C, ROOKIE CUP 2 (PINE
RIDGE), B + LEFT held from the green for 12 s, the race's PAL frame phase set
at its first frame (phase 1 here is audit-1's "phase 0"); lines of work of
312, the worst frame (every one is a two-tick frame):

| phase | base `d5bae416` | audited `cf322042` | this round `286c8d6f` |
|---|---|---|---|
| 0 | 277 | 279 | **277** |
| 1 (audit-1's dearest) | 294 | 296 | **294** (94.2 %) |
| 2 | 263 | 266 | **263** |
| 3 | 277 | 277 | **277** |
| 4 | 274 | 277 | **274** |

No frame dropped. The dearest frame is back to the base's 294, with the
engine AND the rivals on. The one-tick frames of the same runs: the worst
216 (base) → 222 (this round, phase 1), 218 → 224 (phase 0): the sound's
cost now sits on the frames with room.

Whole races (`tools/fgt/frame_scan.py --frozen`, the sweep's scripted
driver, frames from the grid to the scene's exit; worst lines of work, every
frame's `US_FRAMES` step checked):

| race | to the flag | after the flag | dropped |
|---|---|---|---|
| STREET CUP 2 (RED MESA, `--laps 2`), NTSC | 227 / 262 (86.6 %) | 195 (74.4 %) | 0 |
| STREET CUP 2, PAL | 286 / 312 (91.7 %; impl record 289) | 224 (71.8 %) | 0 |
| GRAND FINAL (`--laps 2`), NTSC | 222 / 262 (84.7 %; record 217) | 175 (66.8 %) | 0 |
| GRAND FINAL, PAL | 275 / 312 (88.1 %; record 277) | 204 (65.4 %) | 0 |
| ROOKIE CUP 3, pack driver from the back, rocket start, NTSC | 229 / 262 (87.4 %) | 162 (61.8 %) | 0 |
| ROOKIE CUP 3, same, PAL | 267 / 312 (85.6 %; audit-1 269) | 210 (67.3 %) | 0 |

Every frame under 95 %. On NTSC the rivals' work shows (+2 to +5 lines on
the dearest frames); on PAL the dearest frames are two-tick frames and are
cheaper than before. (Not measured on the rival-AI branch, which is not
merged here: its own dearest frames need this scan again after the merge.)

**Cost per routine** (a measurement variant of `FGT_ENGPROF`, scratch only:
the profiling build no longer fits bank 0 — see the paper cuts — so the
stamps were moved to wrappers around `fgt_engine_send` and `fgsn_rival`; the
stamp's own 400 mc is subtracted, the wrapper's jsr/rts counted in; STREET
CUP 1, AEGIR LM, the pursuit driver, the whole race):

| | NTSC median | p99 / max | PAL median | p99 / max |
|---|---|---|---|---|
| `fgt_engine_send` + `fgt_rival_send` | 2,208 mc | 4,376 / 5,304 mc | 1,264 mc | 4,000 / 4,964 mc |
| `fgsn_rival` (racing frames) | 1,540 mc | 3,700 / 4,140 mc | 1,372 mc | 3,384 / 4,352 mc |
| both, the worst frame | 9,120 mc = 6.7 lines | | 8,364 mc = 6.1 lines | |

(`fgsn_pitch` is unchanged: audit-1's 424–488 mc median, ~860 max.) The
rivals cost more than the engine: the median send frame now reads the
driver's report while a rival is heard. Before `fgsn_rival` was split over
two frames (below), its p99 was 6,260 mc and the worst frame 11,300.

### A1-2 (MEDIUM) — the music test: REWRITTEN, per note

`test_every_music_channel_plays_the_same_notes` (parametrized: two races ×
two consoles) replaces the frame-sampled statistics. For each of the eight
music channels it reads the DRIVER'S OWN NOTE COUNT — the emulator's write
counter of the channel's bytecode pointer in audio RAM, which the driver
writes back exactly once each time the channel's countdown runs out and it
reads its next note or rest (`audio-driver.asm` process_channels
`CountdownZero`), so every note is counted however short — and per note
the bytecode position it leaves and the source and pitch the driver's
virtual voice took at that tick (`CHANNEL_VC_SCRN/PITCH`: the S-DSP's own
registers are written a tick later, which made a first version compare the
previous note on a straddled frame). Asserted: every frame, the shipping
build's count within the control's count one frame before and after (no
note added, dropped or moved by more than a frame); the same number of notes;
where both builds saw a note, the same position, the same instrument, the
pitch within 40 cents (vibrato's phase); each song's tick, counted from that
build's own song start, never more than one apart, and the songs' starts
within a frame; the lag bits never set.

**One tolerance, measured and explained: a song load.** On NTSC the sting
and results loads began a frame apart in the two builds — on `32609a8b` once
the shipping build a frame EARLIER (ROOKIE CUP 1's sting, 6,102 vs 6,103),
once a frame LATER (its results, 6,435 vs 6,434); on `572b48a8`, which
differs from it only in a branch target of the rivals' code, ROOKIE CUP 1's
loads fall on the same frames and STREET CUP 1's a frame later. The S-CPU asks the audio CPU to
switch to its loader and polls for the loader's ready signal once a frame;
whether the signal lands before or after a frame's poll depends on what the
audio CPU was doing in the microseconds before (any command or effect moves
it, in either direction). It happens after the music's fade to nought and
its two silent frames, so the song begins 16.7 ms earlier or later from
silence; every note after it is the same note. The tests allow exactly that:
around a load the frames may differ by one; nothing may be added, dropped or
reordered (the music commands' (command, volume) sequence is identical, the
fade-in's first level may be a step apart because it is the level reached on
the frame the driver takes it). The control build now has neither the
engine's pitch nor the rivals (`FGT_ENGINE_NOPITCH` also compiles
`fgt_rival_send` out), so this is "everything we send, on vs off".

| race (whole: a pause, the flag, the sting, the results, the fade) | frames | notes (8 channels) | labels compared | tick deltas on − off |
|---|---|---|---|---|
| ROOKIE CUP 1, BISON V8, NTSC | 6,672 | 3,938 | 3,938 | 0: 6,637, ±1: 27 (song starts equal; on `32609a8b` they were 12, 6,102, 6,435 / 12, 6,103, 6,434) |
| ROOKIE CUP 1, PAL | 5,650 | 3,993 | 3,993 | 0: 5,640, −1: 2 (starts equal) |
| STREET CUP 1, AEGIR LM turbo + exhaust (audit-1's), NTSC | 16,396 | 9,582 | 9,582 | 0: 16,349, ±1: 38 (15,824, 16,159 / 15,823, 16,158) |
| STREET CUP 1, PAL | 13,905 | 9,755 | 9,755 | 0: 13,873, ±1: 24 (starts equal) |

All four pass (the final module run on `572b48a8`; the table is its
output): every note the same, none more than a frame apart; the song tick at
88.89 a second on both consoles, on and off. Plant: see §Plants.

### A1-3 (MEDIUM) — "darker top end": CORRECTED

Re-measured (`topend.py`: each loop's exact harmonic spectrum, bin k at
k/4 × the firing rate; the method reproduces the impl record's 200 Hz table
for all twenty voices). At a common 200 Hz firing rate every stock voice and
every variant is darker than the old ladder's loop (−20.4 dB above 3 kHz;
the brightest new one the four with an exhaust, −20.7). At each car's own
redline the old ladder's top step (207.65 Hz) holds −18.9 dB; AEGIR LM is
brighter (stock −18.3, turbo −15.9, exhaust −18.3, turbo + exhaust −16.9),
and so is SPARRA RS with an exhaust (−18.5; −18.4 with the turbo too);
PICO 13 with an exhaust is level (−19.0 / −19.1); the V8, flat and six are
5–12 dB darker (−24.4 … −31.1). The old-ladder figures: this method gives
2.87 × and −20.4 dB at 200 Hz — the impl record's figure, which therefore
stands — and −18.9 at its top; audit-1's 2.33 × / −21.3 / −19.8 came from a
method not committed and not reproduced here. `assets/fgt_audio/README.md`
"The engine voice" now says all of this. Wording only.

### A1-4 (MEDIUM) — factory-turbo lift-off: FIXED

`engine_voices.py write_inc` emits `fgt_eng_patv`: per car and part state,
the offset of the lift pattern of the VARIANT THE CAR PLAYS
(`voice_variants`, the same function that picks the sample), and `fgsn_arm`
takes the pattern from it with the same index as the effect
(`fgt_snd.asm` fgsn_arm). HALCYON C and GLACIER X4 flutter stock, and dip
then flutter with an exhaust part. Test: the lift test gains `(2, 0)`,
`(4, 0)` and `(4, EXHAUST)` (the expected pattern from `variant_of`, the
catalogue's factory turbo), read from the S-DSP's VxPITCH. Passes; plant red.

### A1-5 (MEDIUM) — the engine's restart into a free channel: TESTED

`test_the_engine_restarts_only_into_a_free_channel`: on the grid with the
lights held, the engine playing; a lap chime (uninterruptible) into the
other channel; a wall hit, which finds both busy and takes the engine's (the
only interruptible one). Read from the driver's own channel state every
frame (`sfx_oneChannelSfxId`, `sfx_remainingTicks`): neither event may leave
its channel with more than its run-out (32 ticks: the compiler's duration
offset) plus a frame left, the engine must not reappear before one has
ended, and must be back within 12 frames of a channel freeing.

**The plant found a second bug.** Audit-1's plant Q5 (`bra @start` — restart
into two busy channels) first stayed GREEN on this test: the engine never
tried to restart while the two events played, because its retry back-off
(`US_ENG_WAIT`, 8, set at every start) was counted down only on frames that
READ the driver's report — and since `02c7fbec` a frame with nothing due
reads it every eighth frame, so a displaced engine waited up to ~64 frames
before it even looked (the countdown/rocket test's one-second bound hid it).
The back-off now counts frames (`fgt_engine_send`'s head); the restart comes
at the first look after a channel frees (at most 8 frames), and re-planted,
Q5 is red. The rule itself changed in one way: a channel playing the RIVALS' voice counts as
free (it is low priority and the driver gives it way) — never one playing an
event or a surface grain.

### A1-6 (LOW) — accepted, and half closed

The pitch HOLD now has a user: the engine's effect is two slurred notes (the
start's GAIN rise, then the steady note, A1-12), and the hold keeps the
game's pitch across the second; `test_the_engine_restarts_on_a_gain_ramp…`
reads the pitch after the change of note against the curve. The post-tick
status-port writes are still exercised only indirectly (the rivals' and the
engine's restarts after an event read them with no command in between); no
dedicated plant was made for them. Recorded as known.

### A1-7 (LOW) — the staircase: accepted (owner)

The owner approved the sound as it is; nothing changed.

### A1-8 (LOW) — the shift-0 lift byte: FIXED

`engine_voices.lift_bytes` asserts every non-zero entry is a sign of ±1 and a
shift of 1..15; `write_inc` builds the table through it, so a `(-1, 0)` entry
fails the ROM build with the entry named.

### A1-9 (LOW) — patch 0001's marking: FIXED

Patch 0001's driver procedure is bracketed by `SUPERFORGE FORK (patch 0001)`
comments, its `io-commands.inc` entry says so, and the stale "the only
command that writes per-channel state" is reworded. Comments only (the
driver binary is unchanged by it); the patch is no longer byte-identical to
`origin/main`'s, and its header says why. 0002 was regenerated against the
new 0001 (context lines only).

### A1-10 (LOW) — loudness against the revs: accepted

Not changed (the owner approved the sound). Patch 0003's `SET_SFX_VOLUME`
would allow a rev-linked level later.

### A1-11 (LOW) — the send rates: RECORDED

Engine pitch sends while racing, this round's whole races (the record's
"15.4 a second" was the stock car's): ROOKIE CUP 1, BISON V8 stock, 16.0 a
second NTSC (at most 50 in one second, the grid-to-green blips) and 11.5 PAL
(25); STREET CUP 1, AEGIR LM turbo + exhaust, 24.0 NTSC (43) and 19.5 PAL
(35). PAL is lower than before because a two-tick frame sends nothing. The
rivals add 15–27 a second while heard (Part 2). Never more than one
transaction a frame, and only into frames nobody else wanted.

### A1-12 (LOW) — the restart's attack: FIXED

Each engine effect now starts `set_instrument_and_gain <voice> I26` (a
linear GAIN rise, ~12 ms to full) for 4 ticks, then `set_gain F127` and a
slurred second note (no key-on) for the rest of the 256 s — the steady
sound is the same F127 as before (`engine_voices.ATTACK_GAIN/_TICKS`).
`test_the_engine_restarts_on_a_gain_ramp_then_the_fixed_level` reads the
voice's GAIN register after an unpause: the rise ($DA), then $7F, the
pitch the game's across the change. Plant (`ATTACK_GAIN = "F127"`) red.

## Part 2 — the rivals heard

The owner: *"hear the audio of the other cars we're nearby or passing … at a
lower volume on the other sfx channel … more than one car present, lets just
go with a generic 2 engine noise."*

**Near.** A rival whose larger of |dx| and |dy| from the player's car (world
texels) is under **160** (`FGSN_RIV_FAR`, about nine car lengths; two cars
collide inside 18) — ahead, behind, alongside or across a hairpin. One pass
over the five rivals' positions, two subtractions and a compare each, no
multiply (`fgt_snd.asm` fgsn_rival @near).

**One rival near**: its model's family loop, stock — `rival_<family>`, the
same sample as the player's voice of that family (all resident already; the
effect is separate so the driver's report tells it from the player's).
**Two or more**: `rival_pack`, a new synthesised loop
(`engine_voices.synth_pack`): the V8's uneven loop eight times over under an
even four 33 firings to its 32 (53 cents above), 4,096 samples, 2,304 B of
BRR — measured offline, the two beat at 5.3 Hz with a 6 dB envelope at the
redline (a pair of cars a little apart in revs). A change between the two
waits until the new count has held 30 even frames — one second; at once if
the voice is silent — fades the old one to 0, then starts the new one from
silence. (When `fgsn_rival` was split over two frames this wait's "not yet"
path fell into its own reset and a playing voice could never change effect;
`test_two_rivals_near_are_heard_as_the_pack` caught it, `fb22b1be` fixed it.)

**Pitch**: the NEAREST rival's own curve (`fgt_eng_curve`, `fgt_eng_pitch`)
at the rev step its speed gives through the player's automatic box: speed in
64ths of its top speed by six steps of shift and subtract (the ALU is the
race feature's `claims.reg`), then `fgtr_rev_tab`, four steps lower off the
throttle — so a rival shifts gear as it accelerates. **Doppler**: when the
nearest rival's distance has fallen by 3 texels since the last turn it is
closing (+1/64, 27 cents); when it has grown by 3, going away (−27 cents);
passing it drops 54 cents (measured on the chip, 45–60 asserted).

**Volume**: (160 − d) / 2, at most **56** (full at 48 texels and nearer);
the player's engine plays at 110…132, so a rival alongside is ~6 dB under it
(offline: the pack alone peaks −21.9 dBFS, the BISON V8 alone −15.5).
Faded by `SET_SFX_VOLUME`: at most 8 a command, sent when the wanted volume
is 4 or more from the sent one (or 0).

**Events keep priority.** The rivals' effects are the LOW-priority class
(ids 37–42, the last), and patch 0003 makes the driver give a channel
playing a low-priority effect to any new effect when both are busy — so
every event, cue and surface loop takes the rivals' channel and plays out,
and the player's engine is never touched. (Upstream would pick the effect
with fewer remaining ticks — the 256 s engine started at the arm, i.e. the
ENGINE. A yield bit set by a command was the first design and was dropped: a
window between the rivals' start and its first command would have let an
event take the engine.) The rivals' voice starts only into a FREE channel
with the player's engine on the other, always from silence (`set_volume 0`
in the effect), so after an event it fades back in, no click; with nobody
near and the volume at 0 it is released (the song's G/H doublings back).

**The budget**: music first, then the player's engine, then the rivals —
`fgt_rival_send` runs only when the engine queued nothing, and queues only
through `Tad_QueueCommandIfIdle` / `Tad_QueueSoundEffectIfIdle` (new, fork
API: both queues empty, a song playing, the last command acknowledged). Per
frame at most one of: a start (or its restart in place after a pause), a
volume step, a pitch (moved by 1/64 or more — a rev step or the doppler's
turn), a release; volume and pitch both due go in turn. **Update rate**:
`fgsn_rival` works out the wanted values on alternate frames (even: who is
near, the effect, the volume; odd: the nearest car's pitch and doppler —
neither on a PAL two-tick frame), so they move 30 times a second (25 PAL);
the sends follow at most one a frame when the slot is free.

Measured over the four whole races (`stats.py`, the shipping trace):

| race | racing | rivals on a channel | rival transactions while heard | max in a second | starts |
|---|---|---|---|---|---|
| ROOKIE CUP 1, NTSC | 95.8 s | 15.4 % of frames | 15.7 /s | 29 | 22 (23 on `572b48a8`) |
| ROOKIE CUP 1, PAL | 96.5 s | 17.3 % | 14.7 /s | 19 | 28 |
| STREET CUP 1, NTSC | 257.6 s | 9.9 % | 27.4 /s | 25 | 125 |
| STREET CUP 1, PAL | 261.6 s | 4.8 % | 22.4 /s | 18 | 62 |

`test_no_music_command_waits_for_the_engine_or_the_rivals` (four cases,
against the control): every music command sent in its frame and the
(command, volume) sequence identical (43 / 45 entries), each on the same
frame but around a song load (one frame, §A1-2); every other effect sent on
the same frame as in the control (142, 140, 958, 860; around a load within a
frame); no
command ever waiting behind ours and no effect left queued after a frame our
command took; every engine pitch and every rival pitch and volume recorded
as sent was sent in its frame with its value; **the engine's worst deferral
while racing 2, 2, 2 and 3 frames** (bounded at 6). Starts of the rivals are
told from the driver's channel state (a rival effect new on a channel, or
restarted in place).

`test_no_effect_is_cut_short_by_the_engine_or_the_rivals` (four cases): from
the driver's channel state every frame, a channel goes from an event to the
engine or a rival only when the event has run out; the rivals never take the
engine's channel; and with the rivals on the other channel no event ever
took the engine's. All pass.

**Constructed tests (the sound chip):** a rival parked 40 texels away and
swept from standing to top speed — its family's sample (five families) at its
own curve's pitch for its speed, every frame, quieter than the engine; one
walked past the standing player — silent beyond 160, rising and falling with
distance, +1/64 closing, −1/64 going, a 45–60 cent drop; two near — the pack
at the nearer one's pitch, then the single family from silence after the
second leaves; an event (car contact, wall hit, tyre squeal, lap chime,
rocket squeal) — on the RIVALS' channel, the engine's channel never changes,
the event plays out, the rivals back within 12 frames from a lower level.

### The driver (patch 0003)

`vendor/tad/patches/0003-set-sfx-volume.patch`, after 0001 and 0002:
IO command **26 `SET_SFX_VOLUME`** (p0 the volume, p1 `0c000000`), sharing
`SET_SFX_PITCH`'s channel decode (the carry tells the two apart; its
`Volume` tail marks the channel's volume dirty and writes `channelSoA_volume`
in page 1), and the low-priority give-way at the top of
`sfx__both_channels_active` (a channel whose effect is not one-channel
reports $ff and does not give way). No state. **`TAD_IO_VERSION` 23** —
the export's lderror assert and the compiler crate's two asserts move with
it; `tad-audio.s` exports 23 under `TAD_SUPERFORGE_FORK`. Driver **3,366 B**
(0002: 3,327); the code bank `$274..$FA3` holds 3,375: **9 bytes of
headroom** left. `tad-audio.s`'s sanity assert (`< $d00` upstream) is raised
to that real bound in the fork build only. Marked per Zlib clause 2 (the
patch header, every added region `SUPERFORGE FORK (patch 0003)`,
`vendor/tad/README.md`). Verified: the three patches `git apply --check`
and apply cleanly in order to a pristine `822164b`; the compiler built from
that clone reproduces the checked-in export byte for byte
(`tad_audio_data.asm`, `.bin`, `tad_audio_enums.inc`: `cmp` identical).

Audio data: export 51,138 B (was 48,565); common data 34,542 B (+2,534: the
pack and six effects); the tightest song `race_b` leaves 9,096 B of audio
RAM (was 11,630); the second ROM bank of the export 14,347 B free.

## Tests, plants, gates

**Fault plants** (`plants.py`, in a copy of the tree made with `rsync`
without the repository metadata, so the suites ran undisturbed in the real
tree: one line changed, the named tests run, the file — and for the audio and
driver plants the audio project and the export — restored and compared;
driver plants in the scratch TAD clone, the compiler rebuilt and the export
regenerated each way):

| # | test (new or changed) | plant (one line) | result |
|---|---|---|---|
| R1 | lift-off, factory turbo (A1-4) | `engine_voices` `fgt_eng_patv` from the part state, not the voice | **RED** `_t: 2 of 20 frames on the pattern` |
| R2 | the restart's GAIN rise (A1-12) | `ATTACK_GAIN = "F127"` | **RED** `no GAIN ramp at the restart` |
| R3 | the engine restarts only into a free channel (A1-5) | `cmp #FGT_RIV_FIRST` → `bra @start` (audit-1's Q5) | first **GREEN** (the back-off bug, §A1-5); after the fix **RED** `an event left its channel with ticks to run … (8, 1, 5, 47, 14)` |
| R4 | a rival in its own family at its own speed | `fgt_riv_sfx` every model `rival_four` | **RED** `HALCYON C: want engine_flat (src 37), heard {29: 300}` |
| R5 | (the same test) | `fgtr_rev_tab` → `fgtr_gear_tab` in fgsn_rival | **RED** `the rival's pitch is not its own curve at its speed` |
| R6 | fade with distance, doppler | the "going away" turn `ldx #2` → `ldx #1` | **RED** `going 0/89 at -1/64` |
| R7 | (the same test) | the volume law `lsr` → `lda #FGSN_RIV_VMAX` (always loudest) | **RED** `near the edge of hearing the voice was at [28, 28, …] (loudest 28)` (the edge assertion was added for this plant: the first version of the test let a constant volume through. The first planted run, straight after a fresh copy of the tree, failed on the family check instead — a stale build in the scratch copy; re-run, red as quoted) |
| R8 | two near: the pack | `cmp #2` → `cmp #9` (never the pack) | **RED** |
| R9 | an event takes the rivals' channel, they fade back in | the rival effects `set_volume 0` → `56` (they start loud) | **RED** `the rivals came back at [28, 28, 4, …] (steady 28): not a fade in` |
| R10 | (the same test) | driver: the channel-8 give-way `bcc NotLow8` → `bra NotLow8` | **RED** `the engine's channel lost the engine` |
| R11 | the budget, whole race (NTSC, STREET CUP 1) | the rivals' volume sent with `Tad_QueueCommandOverride` | **RED** `41 command(s) waited behind the engine's or rivals'` |
| R12 | every channel's notes, whole race (NTSC, ROOKIE CUP 1) | the rivals' pitch sent as `SET_CHANNEL_DETUNE` | **RED** `the music differs: (0, 6, 'note', 405, (39192, 18, 2447), (39192, 18, 2700)) …` |
| R13 | no event cut short, whole race (NTSC, STREET CUP 1) | R3's plant (also re-run after the back-off fix: still green) | **GREEN**: in a whole race with the pursuit driver the engine is never displaced while both channels hold events, so restarting it into them never happens — the constructed A1-5 test is the one that can |
| R14 | (the same test) | driver: the channel-8 give-way `bcc NotLow8` → `bra NotLow8` (R10's; the first choice, the rivals moved to the normal class, fails the ROM build on main.asm's "the rivals are the last effects" assert) | **RED** `events ended early (frame, channel, id, ticks left, by): [(285, 1, 6, 47, 33), …]` — without the give-way the driver hands an event the engine's channel and the engine's restart then cuts the next event short |

Every plant restored exactly (file, audio project and export compared after
the restore). Two plants found bugs rather than gaps: R3 (the engine's
back-off) and, while writing the constructed tests, the rivals' own back-off
and the single/pack hysteresis (paper cuts).

**Every forge_gt suite, one module per process, at most two at a time, on
`572b48a8`** (pytest's summary line, verbatim):

```
test_fgt_cars_convert: ============================== 16 passed in 4.88s ==============================
test_fgt_show_convert: ============================== 60 passed in 9.89s ==============================
test_fgt_sky_convert: ============================== 30 passed in 4.60s ==============================
test_fgt_ui_convert: ============================== 20 passed in 3.05s ==============================
test_fgt_tracks: ============================= 44 passed in 24.90s ==============================
test_fgt_tools: ======================== 15 passed in 106.48s (0:01:46) ========================
test_forge_gt_engine_audio: ======================= 46 passed in 1757.75s (0:29:17) ========================
test_forge_gt_audio: ======================== 7 passed in 189.85s (0:03:09) =========================
test_forge_gt_intro: ======================== 19 passed in 147.08s (0:02:27) ========================
test_forge_gt_race_view: ======================== 26 passed in 524.41s (0:08:44) ========================
test_forge_gt_tuning: ======================== 22 passed in 522.52s (0:08:42) ========================
test_forge_gt_region: ======================== 11 passed in 662.29s (0:11:02) ========================
test_forge_gt_frontend: =================== 1 failed, 40 passed in 512.59s (0:08:32) ===================
test_forge_gt_frontend (after the fix below): ======================== 41 passed in 525.01s (0:08:45) ========================
test_forge_gt_race_rules: ======================= 22 passed in 1372.42s (0:22:52) ========================
test_forge_gt_round4: ======================= 29 passed in 1370.08s (0:22:50) ========================
test_forge_gt_lines: ======================= 15 passed in 2008.41s (0:33:28) ========================
test_forge_gt_engine_audio -k fades_with_distance (its edge assertion added after the module run): 1 passed, 45 deselected in 14.82s
```

**423 passed, 0 failed** (sixteen modules). The one failure on the way:
`test_forge_gt_frontend.py::test_the_title_effects_fit_the_frame` asserted
the title's frames "settled" from frame 60, assuming the title song is in by
then; the rivals' 2.5 KB of common audio data make the load ~3 frames longer
and two loading frames (172 lines each) fell into the window. The test now
starts the window two frames after the driver reports the song in (it asserts
that is before frame 120) — a stale assumption, not a slower title.

**Gates** (each `make -s`, its exit status and summary):

```
make width-check: exit 0 — width_lint: 0 finding(s) across 291 file(s)
make tick-check: exit 0 — tick_lint: 0 NEW finding(s) across 933 file(s); 352 held by the baseline
make time-check: exit 0 — no_wallclock: 0 NEW finding(s) across 351 file(s); 0 grandfathered by the baseline
make cleanroom: exit 0 — cleanroom: swept 1430 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
make map-check: exit 0 — map_lint: 0 NEW finding(s) across 351 file(s); 1656 accessor call site(s) examined, 0 baselined
make register: exit 0 — register OK: census matches the tree (208 dirs); demand lint reached 18/25 demand rows and found no contradiction
make rail-registered: exit 0 — rail-registered OK: 43 rail(s) under game/ present at all 10 sites
```

`make forge_gt` **`572b48a88105a5608058fcfc2f7ca76f`**; `make microzero racer`
`008b19045c002c1026f87696e9350472` / `c6021c66b674d3a88c89db16f4708c26` —
unchanged.

## What was not done, or not as asked

* **Bank 0 is nearly full**: ~290 B of `ROM0` free after this branch (was
  ~1,495 at `f81d4c80`, ~2,617 at the base). The engine tables (~560 B) could
  move to a `claims.rom` blob read long — not done (the blob list is shared
  with other branches). The `FGT_ENGPROF` profiling build no longer links
  (bank 0); costs were measured on a scratch variant with the stamps moved
  to wrappers. A branch merged on top must check `ROM0`.
* The frame scans are on this branch, not on the rival-AI branch (merged
  later): its dearest frames need the scan again after the merge.
* The rivals' cost (worst ~6.7 lines on an NTSC one-tick frame, both
  routines) is larger than the engine's; every frame measured stays under
  95 %, but NTSC's dearest moved +2 … +5 lines.
* The post-tick status-port writes (A1-6) have no dedicated plant.
* Nobody has listened: the renders and captures below are for the owner. The
  rivals' level (−6 dB under the engine at most), the 160-texel range and the
  pack's beating are tunables (`FGSN_RIV_*`, `engine_voices.PACK_*`).

## Renders for the owner

In the resume folder's `engine_audio/rivals/` (outside the repository; its
README lists them): offline through the forked driver —
`rival_pack_alone_sweep` (the two-engine loop swept over the BISON V8's
range), `rival_pass_single_four` and `rival_pass_pack` (a rival passing the
player's held BISON V8: the fade in, the doppler drop, the fade out),
`rival_pass_single_four_race_a` (the same under the coast circuit's song);
and captured from the console emulator on the final ROM —
`race_capture_rivals_bison_v8_rookie1` (the start in the pack, then the
field passed one by one), its `_effects_only` twin (the music held at
nought), `race_capture_rivals_meridian_gt_street1`. WAV + MP3.

Paper cuts: `docs/fgt/dx_paper_cuts_engine_audio_rem1.md`.
