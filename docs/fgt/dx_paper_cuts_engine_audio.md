# Paper cuts — forge_gt engine audio (the continuous engine voice, 2026-11-15)

Tags: **clunky** / **easy** / **surprise** (the feeling) and **HIGH** /
**MEDIUM** / **LOW** (the cost), as `docs/dx_paper_cuts.md` defines them.

- **surprise / MEDIUM — the prior-art fork could not be ported as it was.**
  `origin/main` `9c4a8d93` bumped `TAD_IO_VERSION` in `vendor/tad/tad-audio.s`
  for every rail and re-exported every rail's audio. On this branch the other
  rails' exports (`assets/audio/`) are pinned to the upstream driver and must
  stay byte-identical, and they link-assert version 20 against the same
  `tad-audio.s`. Fix: the fork is opt-in per object (`.ifdef
  TAD_SUPERFORGE_FORK`, defined only for GT's two objects); without it the
  file assembles to upstream's bytes (microzero / racer md5 unchanged). Any
  later change to `vendor/tad` must keep that property.
- **surprise / MEDIUM — the driver had one byte of room.** `tad-audio.s`
  link-asserts `Tad_AudioDriver_SIZE < $d00`; upstream is 3,218 B, 0001 made
  it 3,244, and the first draft of 0002 (3,336 B) failed it. The patch was
  trimmed (no start-up code: a stale held bit is harmless because every
  effect start clears its channel's) to 3,327 B. The next driver change must
  revisit that assert (the real bound is the SPC700 code bank, ~3,375 B).
  The first page of driver variables was also full ("var bank overflows"),
  so the five new bytes went to the last variable page, which had to grow.
- **easy / LOW — a sound effect is at most 32,735 ticks** (`tad-compiler`
  "sound effect too long"), so a "forever" engine note is 256 s and the game
  restarts it when it ends. Not in TAD's docs that were read; the compiler
  says so clearly.
- **surprise / MEDIUM — "identical music" is identical per driver tick, not
  per sample.** Comparing the S-DSP's music voices frame by frame with and
  without the engine's commands, about 1 % of frames differ — always isolated,
  the song tick never more than one apart. Cause: the frame is sampled while
  the S-SMP is part-way through a song tick it started microseconds earlier in
  one build (a command, or an effect voice register made dirty, costs the one
  S-SMP tens of cycles; a tick due then waits). The same happens for every
  effect a game plays. The test asserts the honest invariant (no drift,
  isolated frames) and says why; an "every register equal every frame" test
  is not satisfiable by any build that sends a command.
- **surprise / LOW — a waiting music volume after a song load is the loader,
  not the engine.** After a load completes the new driver acknowledges
  nothing until its start-up (echo clear) is done, so the music tick's first
  volume waits a few frames — in both builds. It read as "music delayed" until
  the control build showed the same frames.
- **surprise / MEDIUM — restarting the engine into a busy pair of channels
  cuts events short.** With both effect channels busy the driver puts a new
  normal-priority effect in place of the interruptible one, so an engine
  restarted while an uninterruptible cue holds the other channel would cut
  the event that had taken the engine's channel. Found from a render (the
  contention review's engine band "dropped out"). The game now restarts the
  engine only into a free channel (the status ports say which are free).
- **surprise / LOW — on the grid the throttle is the pad, not the car.**
  `fgtr_engine` revs a standing engine from `ES_INP_CUR & JOY_B`; `CAR_CTL`'s
  gas bit is not set before the green, so the first lift-off detector (on
  `CAR_CTL`) never saw a lift on the grid. Caught by the lift test.
- **clunky / LOW — branch reach.** Adding profiling stamps (≈30 B each) or a
  two-byte control-build `bra` pushed existing short branches out of range
  (main.asm's routine, and the main loop's `bra @loop`); stamps had to move
  to the routines' entry/exit points and the control switch became a 1-byte
  `clc` in place of the call.
- **clunky / LOW — the worktree guard refuses compound git commands**
  (`git -C <scratch clone> ... && ...`, a `cd` before git): every git step on
  the scratch TAD clone had to be its own command.
- **surprise / MEDIUM — the first budget test missed its own plant.** Planting
  `Tad_QueueCommandOverride` for the engine's `Tad_QueueCommandIfIdle` left
  the whole-race budget test green: in a measured race no music command ever
  shares a frame with a pitch send (the start's fade comes before the engine
  plays, the flag's after it is released), and the test watched only the
  MUSIC commands, while the plant's real damage is to EFFECTS (an engine
  command sent ahead of a queued effect delays it a frame). Strengthened: the
  effects' send frames must equal the control build's, and no effect may be
  left queued behind an engine command; re-planted, red. The indirect-
  evidence rule's lesson again: assert every surface the claim covers ("the
  engine never takes the slot from anything"), not the one the owner named.
- **clunky / LOW — the machine was shared.** With six other emulator
  processes running, whole-race suites ran 2–3× their documented runtimes
  (`test_forge_gt_lines` 40 min against "about twenty"); the cap of one
  process made the session's critical path ~4 h of serial emulation.
