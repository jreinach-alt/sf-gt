# SUPERFORGE GT — the continuous engine voice: audit-1

Independent audit of `claude/fgt-engine-audio` at `f81d4c80` (base `8f79ece8`,
`claude/fgt-round4-int2`) against the owner's words and the implementation
record `docs/audit/forge_gt-engine-audio-impl.md`. No code was changed. Every
number here was measured by this audit: on the Mesen2 lockstep core (one
`SF_MESEN_HOME` per process, never more than two emulator/heavy processes at
once), offline on TAD's own S-SMP/S-DSP emulator (`fgt-render`, built here
against a fresh clone of the pin with both patches), or from the checked-in
data. Scratch tools are `<scratch>/…` and are not committed; frozen copies of
four builds (shipping, the no-pitch control, the profiling build, and the
base) were made once at the start (HANDOFF §5).

**I cannot hear the game.** Every judgement about sound below is a
measurement; §10 says what the owner should listen for.

**Verdict: REMEDIATE (small).** The driver change is correct and minimal,
the budget design is sound and holds on every race measured, the five
families are measurably distinct and the console plays what the renders
claim. The remediation list (§9) is: the dearest PAL frame now sits 0.4 of a
line under the 95 % gate (A1-1); the music-identity test is red on a second
race with nothing wrong with the music (A1-2); two claims are only half
true — "darker top end" (A1-3) and the factory-turbo cars' "turbo" (A1-4) —
and the engine-restart policy has no test that can fail (A1-5; the
driver's pitch hold and post-tick status writes likewise, A1-6, LOW).

## 1. Build, suites, gates

- `make forge_gt` at `f81d4c80`: **`cf322042e2dd63add0fed3d821ce3e89`** — the
  claimed ROM. `make microzero racer`: `008b19045c002c1026f87696e9350472` /
  `c6021c66b674d3a88c89db16f4708c26`, and the same two md5s built at the
  base `8f79ece8` (whose GT ROM is `d5bae41656d2086b6cd7e1e1ef713732`, as
  claimed): the fork leaves the other games byte-identical.
- The frozen variants: control (`FGT_ENGINE_NOPITCH`)
  `3b283adeb6d5dcbb87715451fa6532cf`, profiling (`FGT_ENGPROF`)
  `1a84ed3b53d94f439d6f4be1fa802953` — both as claimed.
- Every forge_gt module, one pytest process each, one at a time (pytest's
  summary line, verbatim):

| module | result |
|---|---|
| test_fgt_cars_convert | 16 passed in 5.43s |
| test_fgt_show_convert | 60 passed in 11.62s |
| test_fgt_sky_convert | 30 passed in 5.83s |
| test_fgt_ui_convert | 20 passed in 3.80s |
| test_fgt_tracks | 44 passed in 31.92s |
| test_fgt_tools | 15 passed in 166.59s (0:02:46) |
| test_forge_gt_engine_audio | 21 passed in 590.40s (0:09:50) |
| test_forge_gt_audio | 7 passed in 210.56s (0:03:30) |
| test_forge_gt_intro | 19 passed in 148.34s (0:02:28) |
| test_forge_gt_race_view | 26 passed in 506.80s (0:08:26) |
| test_forge_gt_tuning | 22 passed in 475.48s (0:07:55) |
| test_forge_gt_region | 11 passed in 556.30s (0:09:16) |
| test_forge_gt_frontend | 41 passed in 479.44s (0:07:59) |
| test_forge_gt_race_rules | 22 passed in 1308.27s (0:21:48) |
| test_forge_gt_round4 | 29 passed in 1245.54s (0:20:45) |
| test_forge_gt_lines | 15 passed in 1932.57s (0:32:12) |

**398 passed, 0 failed**, as claimed. The engine module's whole-race tests
printed the record's own §5/§6 numbers exactly (deterministic).

- Gates, each its own `make -s`, exit status and summary line:

```
make width-check: exit 0 — width_lint: 0 finding(s) across 291 file(s)
make tick-check: exit 0 — tick_lint: 0 NEW finding(s) across 933 file(s); 352 held by the baseline
make time-check: exit 0 — no_wallclock: 0 NEW finding(s) across 351 file(s); 0 grandfathered by the baseline
make cleanroom: exit 0 — cleanroom: swept 1425 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
make map-check: exit 0 — map_lint: 0 NEW finding(s) across 351 file(s); 1649 accessor call site(s) examined, 0 baselined
make register: exit 0 — register OK: census matches the tree (208 dirs); demand lint reached 18/25 demand rows and found no contradiction
make rail-registered: exit 0 — rail-registered OK: 43 rail(s) under game/ present at all 10 sites (…)
```

## 2. The driver (both patches, read line by line)

**Provenance, done here.** A fresh `git clone` of upstream, `checkout
822164b` (`v0.3.0-48-g822164b`), `git apply --check` then `git apply` of
0001 and 0002: both clean (git apply takes no fuzz). `cargo build -p
tad-compiler` from that tree, then `tad-compiler ca65-export` on
`assets/fgt_audio/fgt.terrificaudio`: `tad_audio_data.asm`, `.bin` and
`tad_audio_enums.inc` are **byte-identical** to the checked-in export
(`cmp`). Patch 0001 is byte-identical to `origin/main` `9c4a8d93`'s.
Instruction count of 0002's driver additions: 22 (the command) + 4 (status
writes) + 1 (`tclr1`) + 8 (the note path) = **35**, as claimed; 5 bytes of
state, as claimed.

**`cmd__set_sfx_pitch`.** Parameter decoding is right: `bbc zpTmp, 6` picks
channel 8 / 9 (X = 8 + c), `and #$3f` keeps pitch bits 8..13, bit 7 is the
release. `channelSoA_virtualChannels_pitch_l/h` are in page 0 (no
`setp` needed — unlike 0001's detune, which is page 1 and bracketed);
`sfxPitchHold_*` / `sfxPitchHeld` are in the last variable page and reached
absolute (`!abs+X`, `tset1 !abs`), correct at P = 0. The active check
(`ChannelVoiceBit + X` & `activeSoundEffects`) means the command can only
ever touch channel 8 or 9 while it plays an effect: **no path reaches a
music channel's pitch** (X is 8 or 9 by construction; the note-path hold is
inside the `cmp X, #FIRST_SFX_CHANNEL / bcc MusicChannel` sound-effect
branch, and A — the voice bit — is pushed and popped around it). The
release path is upstream's `cmd__stop_sound_effects` for one channel
(`instructionPtr_h = 0`, `bc__disable_channel`, which keys off, clears the
channel's `activeSoundEffects` bit and sets its one-channel id to `$ff`).

**State reset.** `sfxPitchHeld` is not cleared at driver start; it is
cleared per channel by every effect start (`sfx__play_sfx_on_channel`,
`tclr1`, which leaves A intact for the `eor` after it) and only read for a
channel that is playing an effect, so a stale bit can never apply — the
record's reasoning holds. A song load restarts the driver, whose start-up
sets both one-channel ids to `$ff`.

**The status ports.** CPUIO2/3 are written after the command handler and
before the acknowledgement (so an S-CPU that has seen the ack reads that
command's result), and after every sfx tick. Upstream's S-CPU code reads
`$2142/$2143` only in the loader states (the "LD" ready word, the spinlock
ack), after it has asked for the loader; an id can alias the ready word only
with an effect id ≥ `$4C` on channel 8 — the game asserts fewer than 68
effects (`main.asm`), so this cannot happen. Two edges I checked and judge
harmless: (a) until the first sfx tick after a load the ports hold the
loader's `'L'` and its spinlock-complete byte, while `Tad_GetSfxIds` already
reports "current"; neither value can equal an engine id or `$ff`, so the
game reads "both busy" and waits a poll. (b) The double read in
`Tad_GetSfxIds` cannot stop a torn read across the two ports (the S-SMP
writes them ~5 µs apart, the S-CPU's two reads are ~1 µs); a torn read is
(new channel 8, previous channel 9), and because an effect can only START in
a command (whose result precedes the ack the call requires), the stale half
can only show a channel as still busy or still the engine — never as free
when it is not. Both are delays, never a wrong start.

**Size headroom.** 3,327 B is one byte under `tad-audio.s`'s
`Tad_AudioDriver_SIZE < $d00` sanity assert; the real bound is the SPC700
code bank, `CODE_ADDR ($274) .. CODE_END_ADDR ($10E8 − 325 = $FA3)` = 3,375
B, enforced by the driver's own `.codebank`, so there are **48 bytes** of
ARAM. Only driver source grows it (an upstream upgrade or another fork
patch), never the audio project; both bounds fail the build loudly. Not a
risk, a maintenance note (the record's paper cut already says so).

**Licence marking.** Every region 0002 adds says `SUPERFORGE FORK`; both
patch headers state the alteration (Zlib clause 2); `vendor/tad/README.md`
keeps both sha256 columns; `tad-audio.s/.inc` regions are marked and
`.ifdef`-gated. Patch 0001's driver procedure and its `io-commands.inc`
entry carry no in-source marker (only the version line and the Rust asserts
say "SuperForge fork") and its comment "This is the only command that writes
per-channel state" is no longer true after 0002 (A1-9, LOW).

**The S-CPU side.** `Tad_QueueCommandIfIdle` checks exactly the conditions
under which `Tad_Process` sends a queued command in the same call (state ≥
PAUSED, previous command acknowledged, command queue empty) plus an empty
effect queue — so its command is sent that frame or not queued; its
`pha`/`pla` are balanced on both exits. `Tad_GetSfxIds` reads with DB in the
register banks (the main loop's DB = 0). The game calls it from
`fgt_engine_send`, immediately before `jsl Tad_Process`, with nothing queued
in between.

## 3. The owner's command-budget concern

Reproduced on the suite's own race (BISON V8, ROOKIE CUP 1 — the suite
printed the impl's numbers exactly: NTSC 1,719 / 186 transactions, 1,533
pitches, 43 music commands identical; PAL 1,585 / 186, 1,399, 45) and on a
second, heavier race of my own choosing: **AEGIR LM with a turbo kit and a
sport exhaust, STREET CUP 1, the pursuit driver** (every lift plays a
pattern), a 90-frame pause in the first lap, to the flag, the sting, the
results and 240 frames into the menu's fade, on both consoles, shipping vs
control, read after every frame (`tests/fgt_engine_probe.py race`, my own
analysis `<scratch>/probe_an.py`):

| STREET CUP 1, AEGIR LM t+x | NTSC on | NTSC off | PAL on | PAL off |
|---|---|---|---|---|
| frames (racing) | 16,396 (257.6 s) | 16,396 | 13,905 (261.6 s) | 13,905 |
| IO transactions | 7,184 | 1,002 | 6,774 | 906 |
| … `SET_GLOBAL_MUSIC_VOLUME` / pause / unpause / play-effect | 38 / 4* / 1 / 958 | 38 / 4* / 1 / 958 | 40 / 4* / 1 / 860 | same |
| … `SET_SFX_PITCH` | 6,183 (24.0 /s racing; max 47 in any second) | 1 | 5,869 (22.4 /s; max 42) | 1 |
| music command sequence (frame, command, volume) | identical (43) | | identical (45) | |
| frames every effect was sent on | identical (958) | | identical (860) | |
| frames a command waited after `Tad_Process` | 54, all `MUSIC_VOL` in song loads — the same frames | 54 | 44, same frames | 44 |
| frames an effect was left queued | 13 — the same frames | 13 | 14, same | 14 |
| **anything waiting on a frame the engine took** | **0** | — | **0** | — |
| music volume not sent in its frame | 6 (loads), 0 after an engine send | 6 | 6, 0 | 6 |
| longest engine deferral while racing | 3 frames (the unpause) | — | 2 | — |
| driver lag bits | never | never | never | never |

(*the "PAUSE" count includes TAD's reset of its previous-command byte at each
song load, as the record notes.) The rule the record states is enforced by
construction and holds on both races: the engine never delays or drops a
music command or an effect. One correction to the record's framing: "15.4
updates a second" is the stock car's figure; a modded car driven with
throttle lifts sends 22–24 a second, up to 47 in one second. That is still at
most one transaction a frame, and still only into frames nothing else wanted.

**"Identical per tick, not per sample".** Judged, and true, with numbers:

- Every music channel's bytecode pointer sequence is **identical** on vs off
  in both races and regions (no missed or doubled note), and no bytecode step
  lands more than **one frame** apart. Song ticks a second over the longest
  racing stretch: 93.020 / 93.020 (NTSC on / off), 93.024 / 93.024 (PAL) for
  STREET CUP 1's song; the suite's 88.89 for ROOKIE CUP 1's. Tick deltas
  on − off ∈ {−1, 0, +1} only.
- Offline, sample by sample (`fgt-render`, `race_a` and `race_e`, 60 s, the
  engine effect alone vs the same plus a same-pitch `SET_SFX_PITCH` every
  frame, so the only difference is the driver's CPU time): aligned per 50 ms
  window, 976 / 1,199 windows of `race_a` are bit-exact at lag 0 and the rest
  are best aligned at **1–4 samples (31–125 µs)**; `race_e` at ≤ 2. A note
  onset moved by ≤ 125 µs is two orders of magnitude below what an ear can
  place (~1–2 ms) and changes no note: inaudible. The driver's time on its own,
  isolated: the same song with no effect at all, against the same plus a
  `SET_SFX_PITCH` every frame that the driver ignores (no effect is
  playing): 1,183 of 1,199 windows at lag 0, the rest at 1–2 samples. With
  the engine playing and the commands sent to the OTHER channel (ignored):
  every window at lag 0, 92.6 % of samples bit-exact, and the rest are small
  envelope-phase residuals, not shifts.
- The frame-sampled "differing frames" figure is NOT an invariant: on my race
  NTSC differed on **1,288 of 16,396 frames (7.9 %)** and PAL on 174 (1.25 %)
  with **one adjacent pair** (frames 2775–2776: a channel countdown 0 vs 1,
  then the tick 4947 vs 4946 — the same sub-tick straddle). Both are the
  benign mechanism; both break the shipped test's assertions (A1-2).

## 4. "Different cars sound different" + "slight modulation"

**The data.** Offline from the 20 loops (`<scratch>/samples_an.py`):
centroid and energy above 3 kHz at a 200 Hz firing rate reproduce the
record's table exactly (four 2.52×/−22.7 dB, v8 1.21×/−28.7, flat 1.56×/−25.9,
six 2.07×/−31.5, proto 2.03×/−26.1). Spectral-envelope distance (rms dB over
15 bands): family to family 2.8–9.5 dB (mean 7.1), a stock voice to its own
variants 0.5–5.5 dB (mean 3.1, the turbo 0.5–2.2, the exhaust 3.5–5.5); every
one of the 20 voices' nearest neighbour is in its own family (20/20). The
families are measurably distinct; the variants are the same engine. The two
closest families are the **four and the prototype (2.8 dB)** — PICO 13 /
SPARRA RS and AEGIR LM differ mostly by pitch range (62–262 vs 74–300 Hz) and
a little burble (−18.7 vs −21.9 dB below the firing rate). The loops are
periodic by construction: the step across each loop seam is an ordinary step
of the waveform (no seam discontinuity).

**The console plays it.** Six captures of the console emulator's own audio
(`<scratch>/capture.py`: the core's `WaveRecord`, the music channels' key-ons
masked so the engine is heard alone; a blip and a lift on the grid, the
countdown, 30 s of the pursuit driver): PICO 13, BISON V8, HALCYON C,
MERIDIAN GT, AEGIR LM stock and PICO 13 turbo + exhaust. In each, the only
engine sample heard is the expected one; the firing rate measured from the
waveform matches the S-DSP's VxPITCH to a median of −3 … +2 cents for the
even voices (+7 … +16 for the uneven, where the autocorrelation is less
exact); the captured centroid is within 1–4 % of the loop's at the same
firing rate and the energy above 3 kHz within 1–5 dB (the S-DSP's
interpolation darkens it, as it should). On the grid, PICO 13 t+x's lift
bends the register exactly by the pattern (−55, −55, −27, 0, +26 … ±13
cents) and the stock cars' never leave the curve.

**Modulation depth.** Lift patterns: turbo ±27 cents at 15 Hz (NTSC), dying
to ±14; exhaust −54 cents then an irregular −27/−14 crackle; 20 frames (0.33 s
NTSC, 0.40 s PAL). "Slight" as asked. But see A1-4 (the factory-turbo cars).

**Darker top end.** True at a common 200 Hz firing rate for every stock
voice, and the old ladder's loop measures 2.33× / −21.3 dB there by the same
method — not the record's "2.9×, −20.4 dB". At each car's own redline the
picture changes: the old ladder at its top (207.65 Hz) has −19.8 dB above
3 kHz; AEGIR LM stock −18.3 and t+x −16.9 dB, SPARRA RS t+x −18.4, PICO 13
t+x −19.1 — **brighter** than the sound it replaced; the V8, flat and six are
5–11 dB darker (A1-3).

**Pitch is a staircase.** The pitch the game sends is the car's curve at the
rev step (24 steps, 102–108 cents apart) plus the lift pattern; nothing else.
The 1/256 threshold therefore never filters anything but repeats. Frame to
frame, the engine register moves by ±95–115 cents on 4,978 of its 6,016
changes on my NTSC race (4,770 of 5,834 PAL), by more on 681 (two or three
steps at once, a lift on a rev change), and by under a step only on 357 (the
lift patterns' own bends); with
throttle modulation the rev step changes 24–25 times a second (median
dwell one frame) and alternates k, k+1, k on 3 % of frames. The voice is
continuous; its pitch is as stepped as the old ladder's (A1-7).

**Clicks.** Six captures, high-passed above 5 kHz in 3 ms windows against
each capture's own steady level: windows at an engine pitch change have the
same distribution as the rest (median −0.9 … +0.4 dB, p99 equal within 0.6
dB) — **no zipper noise and no loop click**. The loudest non-event bursts are
the engine's own key-ons (its start, and its restart after the rocket squeal:
+24 … +35 dB above the steady HF, the note's instant `F127` attack).

## 5. Channels

From every frame of both STREET CUP 1 races, on and off: the engine sounds
on **15,481 of 15,484** racing frames (NTSC) and 13,080 of 13,082 (PAL), on
one effect voice; its only gap is 2–3 frames at the unpause (the restart).
The engine **never** took a voice an event was still sounding on (0 in four
traces). In the captures the rocket squeal takes the engine's voice while the
green's tone holds the other, the countdown beeps sound on the other voice
with the engine running, contacts / wall hits / the surface rumble play on
the free voice, and the engine is back one frame after the squeal ends. Two
consequences of a permanent engine that the record does not spell out:
overlapping events now share ONE voice (with both channels busy the driver
replaces the interruptible event that ends first, never the 256-s engine),
and the song's channel G/H is muted for the whole race (README "Channels G
and H" designs for this). Neither is a regression in behaviour the owner
asked about; listen for overlapping impacts cutting each other.

## 6. Frame cost

The engine logic, from the profiling build's stamps (less the stamp's own
400 mc), ROOKIE CUP 3 with the pack driver from the back and a rocket start,
the whole race:

| | PAL median | p99 / max | NTSC median | p99 / max |
|---|---|---|---|---|
| `fgsn_pitch` | 424 mc (53–71 cyc) | 748 / 864 mc | 488 mc (61–81) | 760 / 860 |
| `fgt_engine_send` | 588 mc (74–98 cyc) | 2,640 / 2,792 mc (349–465 cyc) | 596 mc | 2,696 / 2,844 |
| both, worst frame | 3,544 mc = 2.6 lines | | 3,696 mc = 2.7 lines | |

— the record's figures, reproduced. On the dearest frames, shipping vs base
(the same races, frame-aligned, `US_LOAD_V` after `Tad_Process`):

| PAL | base worst | shipping worst | shipping − base per frame |
|---|---|---|---|
| ROOKIE CUP 3, pack driver, back, rocket | 267 / 312 | 269 (86.2 %) | mean +0.9, max +3 lines |
| PINE RIDGE, HALCYON C, B + LEFT from the green (the merge), frame phase 0 | 294 / 312 | **296 (94.9 %)** | mean +1.45, max +3 |
| … phases 1, 2, 3, 4 | 263, 277, 274, 272 | 266, 277, 277, 275 | +1.4 / max +3 each |

No frame dropped in any run. The engine adds 1–3 lines to every frame,
including the dearest, which moves the game's dearest known frame to
**296.0 of 312 — 0.4 of a line under the 95 % (296.4) gate** (A1-1). The
"few dozen cycles" target is not met and the record says so honestly; the
cost is safe today (16 lines from an overrun) but has consumed the PAL
margin. Cheap reductions, in order of size: skip the engine's send (and its
driver read) on PAL two-tick frames, which is where the dearest frames are
— the pitch waits one frame; on a send that follows a look within the last
few frames, skip `Tad_GetSfxIds` (the record's own suggestion); compute the
send threshold once (it is computed twice on a sending frame).

## 7. Width and memory discipline

`git diff 8f79ece8 -- '*.asm' '*.inc' '*.toml' 'vendor/tad/*'`, read in full:
every multi-path label carries `.a8/.a16 .i16`; the A8/I16 `tay` in the
release path is marked `WIDTH-RISK` and only Y's low byte is used; the
`pha`/`cmp 1,s`/`pla` threshold blocks are balanced (the carry survives
`pla`); `tax` in A16 carries the whole parameter word and the API stores only
its low byte; `fgsn_pitch` is entered and left A8 with one balanced A16
island; `US_REV` is `u16@dp`, so its 16-bit reads are sound. New state is 14
bytes of work RAM (`state.toml`, no DP), and the DP claim `fgt_sn` reuses the
ladder's two words. One latent trap: a lift-pattern entry with a sign but
shift 0 (`$80`) would run `lsr / dex / bne` 65,536 times (~7 frames hung);
`engine_voices.py` writes such a byte for `(-1, 0)` without objecting (A1-8,
LOW). Licence marking: §2.

## 8. Fault plants

In a scratch copy of the tree (`rsync` without the repository metadata, so
the suite ran undisturbed in the real tree); one line each; the named tests
run; the file restored and compared by sha256, and the ROM / the export
compared after the restore. Driver plants were made in the scratch TAD clone,
the compiler rebuilt, the export regenerated into the copy, and all of it
restored and compared.

| # | plant (one line) | tests run | result |
|---|---|---|---|
| Q1 | `fgsn_arm`: at `@exhaust`, one `iny` deleted (an exhaust part counts as a turbo) | `-k own_engine_sample` | **RED**: `PICO 13 parts 0x20: want engine_four_x (src 31), heard {30: 120}` |
| Q2 | `fgsn_pitch`: `cpy #$0080` → `cpy #$0100` (a lift pattern never subtracts) | `-k lift_off` | **RED**: `_t: 13 of 20 frames on the pattern` |
| Q3 | `fgsn_pitch`: the `asl` after the second `lda z:US_REV` deleted (the curve indexed by rev + car, not 2·rev + car) | `-k follows_the_cars_own_curve` | **RED**: `pitches off the car's curve … (0, [1], 13571)` |
| Q4 | `Tad_QueueCommandIfIdle`: the `bne Busy` after the effect-queue test → `nop` (an engine command may go ahead of a queued effect) | `-k no_music_command` (both consoles, four whole-race probes) | **RED**: `on ntsc: 495 command(s) waited behind the engine's` |
| Q5 | `fgt_engine_send`: the `bra @quit` after the two "is a channel free" tests → `bra @start` (restart the engine into two busy channels — the fix the record's paper cut names) | the whole module | **GREEN**, 21 passed (A1-5) |
| Q6 | driver, note path: `and A, sfxPitchHeld` → `and A, #0` (the hold never applies) | the whole module | **GREEN**, 21 passed (A1-6) |
| Q7 | driver: the post-sfx-tick status-port writes deleted (only commands refresh them) | `-k countdown_and_the_rocket` | **GREEN** (A1-6) |

Every plant restored exactly (the planted file, the export and the ROM
compared by sha256). I checked separately that Q6 and Q7 really reach the
ROM: the exported driver changes size (48,564 and 48,559 B against 48,565),
and the restored source rebuilds the shipping export byte for byte. Four of
seven are red: the curve, sample, lift and budget tests can fail. Q4 is a
different plant from the record's P5 and is caught by the effect-queue
check that P5 forced the implementer to add. The three green plants are
gaps in coverage, not broken tests: no test covers them (A1-5, A1-6).

## 9. Findings

No HIGH finding: nothing a player would hear go wrong, no false claim about
the budget, and every test whose plant I tried that it claims to cover went
red.

| id | sev | finding | evidence | action |
|---|---|---|---|---|
| A1-1 | MEDIUM | The engine adds 1–3 lines to every frame, the dearest included, and so moves the game's dearest known frame (PAL, PINE RIDGE, B + LEFT into the merging field, frame phase 0) from 294 to **296 of 312 (94.9 %)**: 0.4 of a line under the 95 % gate. The record's frame table never measured that start. No frame dropped. | §6; `<scratch>/cost_scan.py` merge runs, shipping vs base, frame-aligned | **Fix (cheap)**: skip the engine's send and its driver read on PAL two-tick frames (the pitch waits one frame), and/or skip `Tad_GetSfxIds` on a send that follows a recent look. Re-measure the merge on all five phases; add it to the record's frame table. |
| A1-2 | MEDIUM | `test_the_music_plays_the_same_with_the_engine_bending` asserts frame-sampled statistics (differing frames < 5 %, never two in a row) that are not invariants: on a second race (AEGIR LM with turbo and exhaust, STREET CUP 1) NTSC differs on 7.9 % of frames and PAL has one adjacent pair. Both fail the test, though the music is note for note the same (bytecode sequences identical, every step within one frame, tick Δ ∈ {−1, 0, 1}, no lag; offline shifts ≤ 125 µs). The record's "~1 %, isolated" is one race's figure. | §3 | **Fix the test**: assert per-channel bytecode-sequence equality, a step shift of at most one frame, \|tick Δ\| ≤ 1 and no lag bits; drop the rate and adjacency limits. Correct the record's §6 wording. |
| A1-3 | MEDIUM | "Darker top end" is half true. At a common 200 Hz firing rate every stock voice is darker; at the cars' own redlines AEGIR LM (−18.3 dB stock, −16.9 t+x above 3 kHz), SPARRA RS t+x (−18.4) and PICO 13 t+x (−19.1) are **brighter** than the old ladder's top note (−19.8). The record's old-ladder figure (2.9×, −20.4 dB) is not reproduced by the same method (2.33×, −21.3). | §4; `<scratch>/samples_an.py`; the impl's own `metrics_engine.txt` (AEGIR turbo −16.5 dB at the redline) | **Correct the claim**; owner to listen (§10 item 1). If it is too bright, scale the roll-off (`fc`) with the car's redline, or lower it for the four and the prototype. |
| A1-4 | MEDIUM | Factory-turbo cars (HALCYON C, GLACIER X4) play the turbo SAMPLE stock but the STOCK lift pattern (none): the pattern is indexed by the fitted parts (`fgsn_arm`'s Y), the sample by `fgt_eng_sfx` (which applies `factory_turbo`). With an exhaust part they get the `_x` pattern (dip, no flutter) on the `_tx` voice. The owner's "turbo = timbre + slight modulation" is half delivered for those two cars. Untested: the lift test has no factory-turbo case. | `fgsn_arm` (`tya` → `US_ENG_PAT`); capture `halcyon_stock`: the grid lift stays on the curve (0 cents for all 23 frames) while PICO 13 t+x bends −55 … ±13 | **Fix**: let the pattern follow the voice (a per-car pattern-offset table from `engine_voices.py`, or OR the factory-turbo bit into Y); add `(2, 0, "_t")` to the lift test. |
| A1-5 | MEDIUM | "The engine restarts only into a free channel" — the fix for the event-cutting bug the record's paper cut describes — has no test that can fail: plant Q5 (restart into two busy channels) leaves all 21 tests green. On the shipping build no event was ever cut by the engine in four whole-race traces, so the behaviour is right today; nothing guards it. | §8 Q5; §5 | **Add a test**: an interruptible event on one channel, an uninterruptible cue on the other, the engine displaced: assert the event's voice keeps its SRCN until its natural end. |
| A1-6 | LOW | Two driver paths no test reaches: the pitch HOLD in the note path (plant Q6 green: GT's engine effects are one note, so a "later note" never happens — the hold is unused by GT) and the post-sfx-tick status-port writes (plant Q7 green: any command refreshes the ports, and race events supply commands often). | §8 | Either drop the hold from 0002 (about a dozen instructions and three bytes of state back) or test it with a two-note effect in the renderer; add a case where the engine is displaced and no command follows. |
| A1-7 | LOW | The voice is continuous but its pitch is a staircase. Only the 24 curve points (102–108 cents apart) and their lift bends are ever sent, so the 1/256 threshold never filters anything except repeats; 83 % of the engine register's frame-to-frame moves are a whole step, with throttle modulation the rev step changes 24 times a second. As stepped as the old ladder. | §4 | Owner decision (§10 item 3). A per-frame slew toward the target in `fgsn_pitch` would make it glide, at up to one command a frame, which `Tad_QueueCommandIfIdle` already makes safe. |
| A1-8 | LOW | Latent hang: a lift entry with a sign and shift 0 (`$80`) makes `fgsn_pitch` run `lsr/dex/bne` 65,536 times (~7 frames). `engine_voices.py write_inc` emits such a byte for `(-1, 0)` without objecting. | `fgt_snd.asm` `fgsn_pitch`; `engine_voices.py` | Assert `1 <= sh <= 15` for every non-zero entry in `write_inc`. |
| A1-9 | LOW | Patch 0001's driver procedure and `io-commands.inc` entry carry no in-source `SUPERFORGE FORK` marker (0002's regions all do), and its comment "This is the only command that writes per-channel state" is stale after 0002. Zlib clause 2 is met by the patch headers and README; this is consistency. | §2 | Mark the 0001 regions (it would no longer be byte-identical to `origin/main`'s, so note why); fix the comment. |
| A1-10 | LOW | The engine no longer gets louder with the revs: the old ladder went from volume 96 to 132 (+2.8 dB) from idle to the top; each new voice is one level (exhaust +14). Not mentioned in the record. | old / new `sound-effects.txt` | Owner to listen (§10 item 8); a rev-dependent level would need a volume command (the record chose not to add one) or a baked loudness ramp in the curve's samples. |
| A1-11 | LOW | The record's "15.4 sends a second" is the stock car's. A modded car driven with lifts sends 22–24 a second, up to 47 in one second. The budget is unaffected (still ≤ 1 transaction a frame, only into idle frames). | §3 | Amend the record. |
| A1-12 | LOW | The engine's (re)start is an instant `F127` key-on: a +24 … +35 dB high-frequency burst over the steady level at the green (after the rocket squeal) and at every unpause. | §4 "Clicks" | Owner to listen (§10 item 6); a short GAIN ramp on the engine instruments would soften it. |

**Verdict: REMEDIATE** — A1-1, A1-2, A1-3 (the claim), A1-4, A1-5 before it
ships; the LOW items can be filed as paper cuts or folded in.

## 10. What the owner should listen for

The renders and captures to use are the implementer's in the session resume
folder's `engine_audio/` (its README lists them); mine were measurements
only and are deleted.

1. **AEGIR LM at the redline, and with the turbo and exhaust** (its sweeps
   and laps). By measurement it is now the brightest engine in the game and
   brighter above 3 kHz than the old ladder's top note (A1-3). Is it
   "driving, not shrill"?
2. **PICO 13 against AEGIR LM.** The two closest families by spectrum: do
   they sound like two engines, or one engine at two pitch ranges?
3. **The steps.** Accelerate slowly in a high gear (a lap render's long
   straights, or the game): every rev step is a jump of about a semitone.
   Does it read as an engine winding up, or as a scale (A1-7)?
4. **HALCYON C / GLACIER X4 stock.** A turbo whine, but no flutter when you
   lift off (A1-4) — and with an exhaust part, the dip without the flutter.
5. **The turbo kit on the other cars.** Spectrally it is the smallest change
   (0.5–2 dB): is the whine audible at all over the engine, and is the
   lift-off flutter (±27 cents, 15 Hz) heard as a turbo?
6. **The engine's restart**: at the green after the rocket squeal and after
   an unpause the note starts again with an instant attack — a small tick
   (A1-12).
7. **Two impacts close together** (a wall and a car): with the engine on one
   voice, events share the other, and one cuts the other short.
8. **Loudness against the revs.** The old ladder got 2.8 dB louder from idle
   to the top; the new engine is one level all the way (A1-10).
9. **The music.** Nothing to hear: its notes move by at most 125 µs.

## 11. Cross-references

The implementation record `docs/audit/forge_gt-engine-audio-impl.md`; paper
cuts `docs/fgt/dx_paper_cuts_engine_audio.md` and this audit's
`docs/fgt/dx_paper_cuts_engine_audio_audit1.md`.
