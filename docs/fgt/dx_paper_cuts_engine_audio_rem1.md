# Paper cuts — forge_gt engine audio, remediation-1 + the rivals (2026-11-15)

Tags: **clunky** / **easy** / **surprise** (the feeling) and **HIGH** /
**MEDIUM** / **LOW** (the cost), as `docs/dx_paper_cuts.md` defines them.
The record is `docs/audit/forge_gt-engine-audio-remediation-1.md`.

- **surprise / MEDIUM — upstream TAD's both-channels-busy rule would have
  given an event the ENGINE's channel.** With two interruptible effects
  playing, the driver replaces the one with fewer remaining ticks; GT's
  engine is a 256-second note started at the race arm, so any rival voice
  started later would always outlive it and an event would take the
  engine's channel. A yield BIT set by a command (the first design) leaves a
  window between the rival's start and its first command in which an event
  still lands on the engine. What fits the 48 bytes of driver room and has no
  window: "a channel playing a LOW-PRIORITY effect gives way to any new
  effect" (patch 0003), the rivals' effects in the low class. Found by
  reading `sfx__both_channels_active`, not by a test; ~45 min of design.
- **surprise / MEDIUM — an effect's ticks-left count runs 32 past its end.**
  `sfx_remainingTicks` starts at the effect's duration PLUS tad-compiler's
  `SFX_HEADER_DURATION_OFFSET` (32, so the count cannot underflow). The first
  "no event is cut short" test flagged every natural end. The tests now say
  "run out = 32 left, give or take a frame" (`SFX_TAIL`).
- **clunky / LOW — the ALU belongs to the race feature.** `claims.reg` is
  exclusive per scene, so `fgt_snd` cannot use `$4204/$4206` for the rival's
  speed-to-rev map; it does six steps of shift-and-subtract instead (~120
  cycles, one car a frame). The refusal message names the owner and the fix.
- **clunky / LOW — `no_literals` reads `#($100 - FGT_RIV_VMOVE)` as a raw
  address.** An immediate built from `$100` is flagged; `#<(-FGT_RIV_VMOVE)`
  passes.
- **clunky / LOW — width-lint conflates same-named cheap-local labels across
  routines.** A `@done` in `fgt_riv_due` was reported as reached in A8 from
  another routine's `bne @done` 900 lines up. Renamed (`@pend`).
- **clunky / LOW — tick-lint reads "frame" in a state comment as a frame
  unit.** `eng_hold` ("this frame ran two race ticks") needed a
  `TICK: ok` line though it is a flag.
- **surprise / LOW — the probe's driver addresses shift with the driver's
  last variable page.** `DRV_COUNT_H` / `DRV_IPTR_L` are hard-coded; the
  first 0003 design added a byte of state and moved them by one, which would
  have made every music-position read silently wrong. The final 0003 adds no
  state; the addresses were checked against the build's `symbols.rs`. (A
  symbol export of these from the compiler build would remove the trap.)
- **easy / LOW — the emulator's ARAM write counters are a note counter.**
  `Machine.writes(SpcRam, channelSoA_instructionPtr_l + c)` counts the
  driver's write-back of each channel's bytecode pointer: once per note or
  rest, however short. That made the A1-2 test a per-NOTE comparison instead
  of a frame-sampled one, with no driver change.
- **surprise / MEDIUM — bank 0 is nearly full.** This branch's game code and
  the engine tables (fgt_engine.inc, included in CODE) leave ~321 B free in
  `ROM0` (CODE + RODATA; was ~1,495 at f81d4c80, ~2,617 at the base). The
  `FGT_ENGPROF` profiling build no longer links (99 B over); the cost was
  measured on a variant with four of its stamps removed (scratch only). The
  tables (~560 B) could move to a `claims.rom` blob read long — not done
  here (the blob list in main.asm is shared with other branches). Any branch
  merged on top should check `ROM0`.
- **surprise / MEDIUM — the ENGINE's retry wait counted looks too (since
  `02c7fbec`).** Found by audit-1's plant Q5 staying green on the new A1-5
  test: a displaced engine waited up to ~64 frames (8 looks × every eighth
  frame) before it tried to come back; the one-second bound in the
  countdown/rocket test was loose enough to hide it. Same fix as the
  rivals' below. Lesson: when a poll interval is introduced, every counter
  decremented on the polled path changes units.
- **clunky / LOW — the rival's retry wait first counted LOOKS, not frames.**
  With the driver's report read only every fourth frame or so, an 8-step
  wait was ~30 frames: the rivals came back long after an event ended. The
  constructed test caught it (`back[0] - last <= 12`); the wait now runs
  every frame and a vanished voice's volume is marked unsent.
- **surprise / LOW — two methods disagree on the old ladder's top end.** The
  exact loop-spectrum method reproduces the impl record's figure for all
  twenty new voices and gives the old ladder 2.87 × / −20.4 dB at 200 Hz;
  audit-1 reported 2.33 × / −21.3 by "the same method". There is no committed
  instrument for "energy above 3 kHz"; each round writes its own.
- **surprise / MEDIUM — a song load can begin a frame apart in two builds,
  either way.** The S-CPU polls for the audio CPU's loader once a frame; when
  the ready signal lands depends on the audio CPU's last microseconds of
  work, which any command or effect moves. Two whole-race traces showed the
  sting a frame EARLIER and the results a frame LATER with the rivals on
  than in the control — then, after a one-instruction change elsewhere, the
  same race showed none. A frame-for-frame "identical music commands"
  assertion is therefore luck at a load; the tests now allow one frame
  around a load and nothing else, and compare each song's tick from its own
  start. Cost: ~40 min (it looked like a delay caused by the new commands
  until both directions turned up).
- **surprise / LOW — the single/pack hysteresis broke silently when the
  routine was split over two frames.** The "not yet" branch was retargeted
  to the end of the even half, past which the counter's reset sat. Only the
  constructed two-rivals test (pack, then one rival) could see it.
- **clunky / LOW — a plant that moves effect ids fails the build, not the
  test.** Putting the rivals in the normal class (to plant the cut-short
  test) moved them off the end of the effect list and tripped main.asm's
  "the rivals are the last effects" assert. Good for the ROM, useless as a
  plant; the driver give-way plant served instead. And an audio plant must
  restore the audio project too (write_audio edits it), not only the file
  planted.
- **clunky / LOW — whole-race tests take ~4 minutes a trace and the module
  needs eight.** Debugging the budget/notes tests went through saved traces
  and an offline harness that calls the test functions on them (scratch
  `offline.py`); the probe's JSON is the useful artefact. A committed
  `--save DIR` on the probe would make that the normal route.
- **surprise / LOW — a bigger audio project broke a frame-cost test in
  another module.** `test_forge_gt_frontend.py::test_the_title_effects_fit_the_frame`
  assumed the title's song is in by frame 60; the rivals' 2.5 KB of common
  audio data made the load ~3 frames longer and two loading frames (172
  lines each) fell inside its "settled" window. The test now starts the
  window two frames after the driver reports the song in. Any audio growth
  hits this; it now says where the song came in.
