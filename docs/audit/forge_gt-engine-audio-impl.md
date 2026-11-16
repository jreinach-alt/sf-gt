# SUPERFORGE GT — the continuous engine voice: implementation record

Branch `claude/fgt-engine-audio`, from `claude/fgt-round4-int2` at
`8f79ece8` (ROM `d5bae416…`). Not pushed, not merged. Final ROM `cf322042e2dd63add0fed3d821ce3e89`.

Every number below was measured on the cycle-accurate emulator (Mesen2
lockstep core) from a frozen copy of the build (the ROM, `build/assets/fgt`
as `assets/`, `symbol_map.json`), one emulator process at a time, each with
its own `SF_MESEN_HOME`, or offline on TAD's own S-SMP/S-DSP emulator
(`fgt-render`) running the forked driver. Scratch scripts named here
(`analyze.py`, `budget.py`, `cost.py`, `capture.py`) lived in the session's
scratch directory and are not committed; the committed instruments are
`tests/fgt_engine_probe.py` (whole-race traces and the cost stamps),
`tests/test_forge_gt_engine_audio.py`, `tools/fgt/engine_review.py` and
`tools/fgt/audio_review_sfx.py`.

## 1. What was asked

A hybrid engine sound: each car's engine character baked at build time into
looped samples, the pitch driven continuously at runtime through a small
driver extension; families by character, each car its own idle / redline;
turbo and exhaust as baked timbre plus light runtime modulation on the same
voice; and, binding, the owner's concern: *"I just want to make sure you're
able to do all this without hammering the finite register with too many
commands to where the music playback would suffer."*

## 2. The driver change

`vendor/tad/patches/0001-set-channel-detune.patch` — ported unchanged from
`origin/main` `9c4a8d93` (IO command 22; `TAD_IO_VERSION` 20 → 21).

`vendor/tad/patches/0002-set-sfx-pitch.patch` — new:

| | |
|---|---|
| IO command | 24, `SET_SFX_PITCH`: p0 = VxPITCH bits 0..7, p1 = `rcpppppp` (bits 8..13, `c` sfx channel 8/9, `r` release) |
| behaviour | ignored unless the channel plays an effect; writes the voice shadow, marks it dirty (the register follows at the next sfx tick, ≤ 8 ms), HOLDS the pitch for every later note of the effect (tested in the sound-effect branch of the note path only — the music path is untouched); release = key-off + end the effect |
| status ports | CPUIO2 / CPUIO3 (`$2142` / `$2143`) = the one-channel effect id on sfx channel 8 / 9 (`$ff` none), written after every IO command (before its ack) and after every sfx tick |
| size | 35 SPC700 instructions added (`audio-driver.asm`), one command-table entry, 5 bytes of state (last variable page, grown by 5); driver binary 3,327 B (upstream 3,218, 0001 3,244) — one byte under `tad-audio.s`'s `Tad_AudioDriver_SIZE < $d00` assert |
| version | `TAD_IO_VERSION` 21 → **22**; the export's lderror assert and the Rust crate's two asserts move with it |
| marking (Zlib clause 2) | the patch header; every added driver region says `SUPERFORGE FORK`; `vendor/tad/README.md` (both sha256 columns); `tad-audio.s` / `.inc` regions |
| verified | both patches apply cleanly to a pristine `822164b`; the compiler built from them reproduces the checked-in export byte for byte |

The S-CPU API is opt-in: `tad-audio.s` / `.inc` assemble to upstream's bytes
(version 20) unless `TAD_SUPERFORGE_FORK` is defined, which only GT's two
objects do (`Makefile` `FGT_TAD_DEFS`). With it they add
`Tad_QueueCommandIfIdle` (queue only if this frame's `Tad_Process` will send
it: both queues empty, a song loaded, the last command acknowledged) and
`Tad_GetSfxIds` (the status ports, read twice). `make microzero racer`:
`008b1904…` and `c6021c66…` before and after — unchanged.

No per-channel volume command was added: the exhaust's lift-off is a pitch
dip, and a second command per lift would have doubled the engine's share of
the IO slot for a subtle effect.

## 3. The voices

`tools/fgt/engine_voices.py` holds the data (keyed by car NAME) and the
synthesis; `gen_audio_samples.py` calls it, so `python3
tools/fgt/gen_audio_samples.py assets/fgt_audio/samples` regenerates every
sample, byte for byte (checked: two runs, identical md5s; the 31 other
samples unchanged). Five families × stock / `_t` / `_x` / `_tx` = 20 looped
512-sample loops (four firings of 128 samples: 250 Hz of firing at VxPITCH
`$1000`), 288 B of BRR each, and 20 one-note effects (`play_pitch … no_keyoff
32000`: 256 s, the compiler's limit is 32,735 ticks). The old `engine.wav`
and `tools/fgt/gen_engine_ladder.py` are gone.

| family | cars: idle → redline (firing Hz) → VxPITCH | centroid / energy above 3 kHz at a 200 Hz firing rate, stock (old ladder sample: 2.9 × firing, −20.4 dB) |
|---|---|---|
| four | PICO 13 62 → 240 (1016 → 3932); SPARRA RS 66 → 262 (1081 → 4293) | 2.52 ×, −22.7 dB |
| v8 | BISON V8 42 → 168 (688 → 2753) | 1.21 ×, −28.7 dB |
| flat | HALCYON C 52 → 212 (852 → 3473); GLACIER X4 48 → 200 (786 → 3277); both `factory_turbo` | 1.56 ×, −25.9 dB |
| six | MERIDIAN GT 56 → 236 (918 → 3867); NOVALUX S 60 → 252 (983 → 4129) | 2.07 ×, −31.5 dB |
| proto | AEGIR LM 74 → 300 (1212 → 4915) | 2.03 ×, −26.1 dB |

Rev step k sounds at idle · (redline / idle)^(k/23): 102–108 cents a step.
Measured through the forked driver (`engine_review.py`, the sweeps' held
steps): every stock voice within 9 cents of its curve at steps 0, 11 and 23
(the autocorrelation reads the uneven variants up to ±32 c off; the register
is exact — §8's pitch test reads it). Turbo: a whine at 11.25 × the firing
rate, 0.075 of full scale with a little breath; exhaust: 1.45 × drive, 1.8 ×
grit, the unevenness × 1.6, roll-off × 1.15, +14 volume — 2–6 dB more energy
above 3 kHz. ARAM: the common data grew 26,380 → 32,008 B; the tightest song
(`race_b`) leaves 11,630 B (was 17,258).

Renders for the owner: the session resume folder's `engine_audio/`
(outside the repository; its README lists them): every family stock and
modded, a sweep and a simulated lap (40 renders), the other three cars' laps,
two laps under `race_a`, all WAV + MP3, `metrics_engine.txt`; and two race
captures from the console emulator (§7).

## 4. The game side

* `fgsn_arm` (race enter): the player's model (grid car 0) → a curve
  offset (model × 48) and four effect ids; the garage record's `SVC_PARTS`
  (24 bits) against `FGT_ENG_TURBO_PARTS` / `FGT_ENG_EXHAUST_PARTS` — masks
  `engine_voices.py inc` derives at ROM build time from the KINDS in
  `gen_game_data.PARTS` (today `$000018` and `$000060`) — → the variant; a
  factory-turbo car's "stock" entry is its turbo effect. `US_ENG_MODE` 1.
* `fgsn_tick` → `fgsn_pitch` (racing and on the grid, not paused, before the
  flag): the curve at `US_REV` (`fgt_eng_pitch`, a build-time table); a
  lift-off — the throttle let go (the pad's B on the grid, `CAR_CTL` gas
  racing) at step ≥ 8 — runs the variant's 20-entry pattern, each entry a
  sign and a shift of the pitch (no multiply). At the flag `US_ENG_MODE` 2;
  the unpause sets `US_ENG_KICK` (the pause keys every voice off).
* `main.asm` `fgt_engine_send`, after `fgt_music_tick`, immediately before
  `Tad_Process`: on a frame with no pitch due it reads nothing from the
  driver (it looks every eighth frame to notice a displaced engine); when a
  pitch is due (moved by ≥ sent/256, ≈ 6.8 cents), a restart or a release:
  `Tad_GetSfxIds`, then — if neither channel plays the engine and one is
  FREE, queue the effect (a lower id, an event, wins the queue; with both
  channels busy it waits: starting it then would make the driver cut the
  interruptible event short) — else send through `Tad_QueueCommandIfIdle`.
  A restart sets the sent pitch to 0 so the new note gets its pitch at once.
* The race's exit releases a voice still asked for (a net under the flag's).
* State: fourteen bytes of global WRAM (`state.toml` `eng_*`); the DP claim
  `fgt_sn` reuses the ladder's two words (lift frames left, last throttle).
* Not done here: the race's rivals' engines (none before either).

## 5. The command budget (the owner's concern)

The rule, enforced in code: the driver takes ONE IO transaction a frame (a
command, or a queued effect — the command first; `Tad_Process`). The engine
queues only from `fgt_engine_send`, which runs after everything else in the
frame, and only through `Tad_QueueCommandIfIdle`: nothing else queued
(command or effect), a song loaded, the last command acknowledged — so its
command is sent that very frame or not queued at all, and can never make a
music command or an effect wait. Threshold: the pitch is sent only when it
moved by ≥ sent/256 (≈ 6.8 cents) since the last send. During a fade the
music's level is a command every frame, so the engine gets no update then
(it holds its last pitch; the longest deferral in a race was two frames).

Measured (`tests/fgt_engine_probe.py race`: event 0, ROOKIE CUP 1 on SUNSET
BAY, BISON V8, the pursuit driver, a 90-frame pause in the first lap, to the
flag, the sting, the results and 240 frames into the menu; after EVERY frame
the driver's S-CPU state, the game's music level and engine state), the
shipping ROM ("on") against a control build identical but for the engine's
pitch send (`FGT_ENGINE_NOPITCH`, "off"):

| NTSC, 6,672 frames (111 s; 5,981 racing) | on | off |
|---|---|---|
| IO transactions sent | 1,719 | 186 |
| … music volume (`SET_GLOBAL_MUSIC_VOLUME`) | 38 | 38 |
| … pause / unpause | 1 / 1 | 1 / 1 |
| … play-sound-effect | 142 | 142 |
| … `SET_SFX_PITCH` | 1,534 (1,533 pitches, 15.4 a second of racing, + the release) | 1 (the release) |
| music commands: (frame, command, volume) sequence | identical (43 entries) | |
| music volume queued but not sent in its frame | 6, all while a song loaded / the new driver started — the same 6 frames in both | 6 |
| frames a command was left waiting after `Tad_Process` | 56, all in song loads — the same frames in both | 56 |
| commands that waited behind an engine command | **0** | 0 |
| engine pitches recorded sent but not sent that frame | **0** | — |
| frames the engine wanted a send and deferred | 101, the longest run 2 frames | — |
| the release at the flag | 8 frames after it (the first frame the fade left free) | same |

(The "0" command after each load is TAD resetting its previous-command byte
at the load, not a send; the classifier counts it as one, in both builds.)

| PAL, 5,650 frames (113 s; 5,013 racing) | on | off |
|---|---|---|
| IO transactions sent | 1,585 | 186 |
| … music volume / pause / unpause / play-effect | 40 / 1 / 1 / 140 | 40 / 1 / 1 / 140 |
| … `SET_SFX_PITCH` | 1,400 (14.0 a second of racing, + the release) | 1 |
| music command sequence | identical (45 entries) | |
| volumes not sent in their frame / frames a command waited | 6 / 47, all in song loads, the same frames in both | 6 / 47 |
| commands that waited behind an engine command | **0** | 0 |
| engine pitches recorded sent but not sent | **0** | — |
| frames deferred | 105, the longest run 3 frames | — |
| release | 8 frames after the flag | same |

At most one transaction a frame is the protocol's own limit, so "commands
per frame" is never above one; the measurement that matters is that no
music command ever moved a frame, and none did, on either console.


## 6. The music is unaffected

Same two races, frame for frame, read from the sound chip and audio RAM:
the six music voices' S-DSP registers (pitch, source, volume L/R, ADSR1/2,
GAIN), the driver's song tick counter, every music channel's bytecode
pointer and countdown, and the driver's lag bits.

| | NTSC (6,672 frames) | PAL (5,650 frames) |
|---|---|---|
| song tick counter, on − off | 0 on 6,656 frames, ±1 on 16 (8 each way), never 2 | 0 on 5,644, −1 on 5, +1 on 1 |
| frames on which anything musical differs | 90 (1.3 %) | 56 (1.0 %) |
| … of them on consecutive frames | **none** | **none** |
| driver lag bits (a tick not serviced in time) | never set, either build | never set |
| song ticks a second while racing (on / off) | 88.89 / 88.89 | 88.89 / 88.89 |

**The honest reading: identical at the driver's own resolution, its tick,
not sample for sample.** A differing frame is one the picture sampled while
the S-SMP was part-way through a song tick that one build had started a few
microseconds before the other: the S-SMP is one processor, and a command (the
`SET_SFX_PITCH` handler is about 80 S-SMP cycles by the opcode table, ~100 with the dispatch — an estimate, not a measurement — about 0.1 ms), or an
effect voice whose pitch was made dirty (a few dozen cycles more on that sfx
tick), delays a tick that falls due during it. The same is true of every
effect any game plays. That such frames are always isolated, the tick count
never more than one apart and never drifting, and the tempo equal to 0.01
ticks a second, is the evidence the song is the same song at the same tempo;
the 742 / 1,451 voice-frames whose ENVELOPE LEVEL differed are the same
mechanism seen through the S-DSP's own envelope clock (a key-on a sample
or two later steps its envelope on a different global-counter phase). An
"every register equal every frame" assertion cannot be met by any build that
sends a command at all; the test asserts the invariant above and its
docstring says why (`docs/fgt/dx_paper_cuts_engine_audio.md`).

Offline, through the forked driver, the three race songs under the engine
sweep and events: peaks −4.3 / −3.0 / −3.0 dBFS (`race_a` / `race_e` /
`race_f`), no clipped sample (`assets/fgt_audio/review/metrics_sfx.txt`).

## 7. The cost on the S-CPU, and the frame

**The engine logic, per frame** (the profiling build `FGT_ENGPROF`: the
beam's line and dot latched at each routine's entry and exit, less the
stamp's own measured cost — 400 mc median; a whole race on each console;
master clocks, cycles as mc/8 – mc/6):

| | NTSC median | p90 | p99 / max | PAL median | p99 / max |
|---|---|---|---|---|---|
| `fgsn_pitch` | 496 mc (62–83 cyc) | 756 | 856 / 872 mc | 428 mc (54–71) | 824 / 1,028 mc |
| `fgt_engine_send` | 596 mc (74–99 cyc) | 2,596 | 2,784 / 2,840 mc (355–473 cyc) | 596 mc | 2,684 / 2,836 mc |

`fgt_engine_send` is two-humped: a frame with nothing to send (three in
four) costs 492–596 mc, a frame that reads the driver's report and sends
2,250–2,840. Worst frame, both routines: about 3,700 mc = 1.0 % of an NTSC
frame. **The target was "a few dozen cycles"; it is met only by the
sending-nothing path, and that path is ~75–100 cycles, not a few dozen** —
first measured at 142–190 on EVERY frame before the poll change (§9), then
cut. Reading the ports twice and the queue's three checks are most of the
sending path; a cheaper one would drop the status read on sends that follow
one by a frame — not done.

**Every race frame under 95 %** (`tools/fgt/frame_scan.py EVENT --laps 2
--frozen` on the shipping ROM: the sweep's scripted driver from the grid,
past the flag, until the scene leaves; the frame's work in lines, and every
frame's US_FRAMES step checked):

| | to the flag | after the flag | dropped |
|---|---|---|---|
| STREET CUP 2 (RED MESA), NTSC | 225 / 262 lines (85.9 %) | 195 (74.4 %) | 0 |
| GRAND FINAL (GRAND CIRCUIT), NTSC | 217 / 262 (82.8 %) | 175 (66.8 %) | 0 |
| STREET CUP 2 (RED MESA), PAL | 289 / 312 (92.6 %) | 224 (71.8 %) | 0 |
| GRAND FINAL (GRAND CIRCUIT), PAL | 277 / 312 (88.8 %) | 204 (65.4 %) | 0 |

**Race captures from the console emulator** (the shipping ROM on Mesen2 with
its audio output recorded — `capture.py`: `Machine` with the core's audio
enabled, `WaveRecord` from the grid, 45 s of the pursuit driver):
`race_capture_bison_v8_stock` (ROOKIE CUP 1) and
`race_capture_aegir_lm_turbo_exhaust` (STREET CUP 1, a turbo kit and a sport
exhaust) — WAV (48 kHz, 44.9 s, peak −4.2 dBFS) and MP3 beside the renders.

## 8. Tests, plants, gates

New: `tests/test_forge_gt_engine_audio.py` (21 tests; its whole-race
probe `tests/fgt_engine_probe.py`). What each reads (all output surfaces —
the S-DSP's registers, the S-SMP's RAM, TAD's S-CPU queue — against
expectations worked out in Python from `engine_voices.py`, the catalogue and
the audio project, never from the ROM's own tables):

| test | reads | expected from |
|---|---|---|
| `…follows_the_cars_own_curve_every_frame` ×3 (PICO, BISON, AEGIR) | voice 6/7 VxPITCH + SRCN, 600 frames | `engine_voices.curve` at the rev steps of the last 4 frames; exact once the revs hold 6 frames |
| `…play_their_own_engine_sample` ×8 | voice SRCN, 120 frames | the project's instrument+sample order for the family/variant the part KINDS and factory turbo give |
| `…lift_off…bends_the_same_voice` ×4 | VxPITCH, 22 frames after a grid blip | the curve ± the variant's `LIFT_PATTERNS` shifts; stock: never off-curve |
| `…countdown_and_the_rocket_squeal…` | both effect voices' SRCN/ENVX through the countdown and a rocket start | the `sine` tones with the engine on the other voice; `squeal` ≥ 12 frames; the engine back ≤ 60 frames after |
| `…no_music_command_waits_for_the_engine` ×2 | TAD .bss/zp after every frame, whole races, on vs control | §5 |
| `…the_music_plays_the_same…` ×2 | music voices' DSP regs, ARAM song tick / channel positions / lag bits | §6 |
| `…song_ticks_at_the_same_rate_on_both_consoles` | ARAM song tick over the longest racing stretch | equal rate, NTSC/PAL, on/off, within 0.2 % |

Changed: `tools/fgt/audio_review_sfx.py` (the continuous engine; three race
mixes), `tools/fgt/audio_render` (raw IO command script lines, `--pal`).
The existing `test_forge_gt_audio.py::test_the_engine_note_rises_with_the_revs_the_hud_shows`
passes unchanged against the new voice (102–108 cents a step).

**Fault plants** (`plants.py`: one line changed, the test run, the file
restored and byte-compared; the shipping ROM rebuilt after):

```
P1 curve   fgt_snd.asm fgsn_pitch `adc a:US_ENG_CAR` -> `adc #0` (every car on car 0's curve)
           RED — 2 failed, 1 passed (model 0 is car 0), 18 deselected — restored exactly: True
P2 sample  engine_voices.py write_inc: the turbo variant's id -> the exhaust one
           RED — 1 failed, 7 passed, 13 deselected — restored exactly: True
P3 lift    fgt_snd.asm `lda #FGT_ENG_LIFT` -> `lda #0` (no lift-off pattern)
           RED — 3 failed (the three modded), 1 passed (stock), 17 deselected — restored exactly: True
P4 events  main.asm fgt_engine_send `bne @off` -> `bra @off` (the engine never (re)started)
           RED — 1 failed, 20 deselected — restored exactly: True
P5 budget  main.asm the pitch send `jsr Tad_QueueCommandIfIdle` -> `jsr Tad_QueueCommandOverride`
           first run GREEN (1 passed): in the measured race no music command ever shares a frame
           with a pitch send (the fades are the start's, before the engine plays, and the flag's,
           where it is released), and the test did not check EFFECTS. Test strengthened: the
           frames every effect is sent on must equal the control's, and no effect may still be
           queued after a frame the engine's command took. Re-run: RED — 1 failed, 20 deselected
           — restored exactly: True (and the strengthened test passes unplanted on both consoles)
P6 music   main.asm @send `lda #TadCommand::SET_SFX_PITCH` -> `SET_CHANNEL_DETUNE` (detunes a music channel)
           RED — 1 failed, 20 deselected — restored exactly: True
P7 ticks   the same line -> `SET_SONG_TIMER`
           RED — 1 failed, 20 deselected — restored exactly: True
```

**Every forge_gt suite, one module per process, one at a time** (verbatim
last lines):

```
test_fgt_cars_convert: ============================== 16 passed in 5.03s ==============================
test_fgt_show_convert: ============================= 60 passed in 10.75s ==============================
test_fgt_sky_convert: ============================== 30 passed in 4.88s ==============================
test_fgt_tools: ======================== 15 passed in 128.85s (0:02:08) ========================
test_fgt_tracks: ============================= 44 passed in 23.61s ==============================
test_fgt_ui_convert: ============================== 20 passed in 3.13s ==============================
test_forge_gt_audio: ======================== 7 passed in 179.90s (0:02:59) =========================
test_forge_gt_engine_audio: ======================== 21 passed in 555.08s (0:09:15) ========================
test_forge_gt_frontend: ======================== 41 passed in 932.30s (0:15:32) ========================
test_forge_gt_intro: ======================== 19 passed in 179.19s (0:02:59) ========================
test_forge_gt_lines: ======================= 15 passed in 2428.53s (0:40:28) ========================
test_forge_gt_race_rules: ======================= 22 passed in 1473.83s (0:24:33) ========================
test_forge_gt_race_view: ======================== 26 passed in 577.49s (0:09:37) ========================
test_forge_gt_region: ======================== 11 passed in 702.70s (0:11:42) ========================
test_forge_gt_round4: ======================= 29 passed in 1485.17s (0:24:45) ========================
test_forge_gt_tuning: ======================== 22 passed in 586.44s (0:09:46) ========================
test_forge_gt_engine_audio (after the P5 strengthening, -k no_music_command, both consoles): ================= 2 passed, 19 deselected in 457.78s (0:07:37) =================
```

**Gates** (each its own `make -s`, exit status):

```
make width-check: exit 0 — width_lint: 0 finding(s) across 291 file(s)
make tick-check: exit 0 — tick_lint: 0 NEW finding(s) across 933 file(s); 352 held by the baseline
make time-check: exit 0 — no_wallclock: 0 NEW finding(s) across 351 file(s); 0 grandfathered by the baseline
make cleanroom: exit 0 — cleanroom: swept 1425 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
make map-check: exit 0 — map_lint: 0 NEW finding(s) across 351 file(s); 1649 accessor call site(s) examined, 0 baselined
make register: exit 0 — register OK: census matches the tree (208 dirs); demand lint reached 18/25 demand rows and found no contradiction
make rail-registered: exit 0 — rail-registered OK: 43 rail(s) under game/ present at all 10 sites (.PHONY, gates rail list, gates md5 list, conftest.MAPS, conftest._SUBDIR_MAP, the landing gate's derived expected-image set, freshness-guard reviewed dict, AGENTS.md build-first block, determinism prereqs, test prereqs); sites 4+5+7 demanded of 38/43 (the rails whose test module reads their map at collection time), site 9 of the rails a Machine-driving module names anywhere plus the falsify plant's own, site 10 of every rail (the suite collects every module, so `make test` must pre-build all of them)
```


## 9. Commits, ROM, what was not done

Commits on `claude/fgt-engine-audio` (not pushed):

| commit | what |
|---|---|
| `e8228c10` | the driver fork (0001 ported, 0002 new), the API's opt-in fork regions, the 20 voices, the per-car data and tables, the game side |
| `edd8a5cf` | restart only into a free channel; lift-off on the grid (the pad's B); the tests and the probe; the review renderers; docs |
| `02c7fbec` | a frame with no pitch due reads nothing from the driver (`US_ENG_POLL`) |
| (last) | the budget test strengthened after plant P5; this record; the paper cuts |

ROMs: `build/forge_gt.sfc` `cf322042e2dd63add0fed3d821ce3e89` (was
`d5bae416…`); a copy for the owner as
`superforge_gt_engine_audio_cf322042.sfc` beside the earlier builds in the
resume folder. `make microzero racer`: `008b19045c002c1026f87696e9350472`,
`c6021c66b674d3a88c89db16f4708c26` — unchanged. Frozen variants measured:
the control build (`FGT_ENGINE_NOPITCH`) `3b283ade…`, the profiling build
(`FGT_ENGPROF`) `1a84ed3b…`.

**Not done, or not as asked:**

* The engine logic's S-CPU cost: "a few dozen cycles" is met by neither
  path measured — ~75–100 cycles on a frame with nothing to send, ~280–350
  on a frame that sends (§7). Under 1 % of a frame at worst either way.
* "Identical" music is identical per driver tick, not per sample (§6) — the
  only form of the claim any build that sends a command can satisfy.
* No per-channel volume command (the exhaust's dip is pitch only).
* The owner has heard none of it: the renders and captures are waiting in
  the resume folder. The family timbres were tuned against measurements
  (centroid, energy above 3 kHz), not by ear.
* The tuning branch's catalogue: per-car data is keyed by car NAME and the
  mod masks are derived from part KINDS at build time; a renamed or new car
  fails the ROM build loudly until `engine_voices.CAR_VOICES` has it; a
  factory-turbo class, once the tuning redesign lands, is one flag there.
* The contention render in `review/` has no engine restart (the renderer
  is not the game); the emulator captures and tests are the evidence for
  the restart.

Paper cuts: `docs/fgt/dx_paper_cuts_engine_audio.md`.
