# Paper cuts — int3, the third combined play-test build, 2026-11-16

Branch `claude/fgt-int3` (from rom0-relief `9d8358f7`): race2, tuning,
engine-audio and capture-silent merged, the normal and the capture-only ROM
built and tested.

- **surprise / MEDIUM — the uninitialised-read detector cannot see a
  read-modify-write of a byte the power-on left non-zero.** The detector
  counts a byte as read-before-written only while NOTHING has written it.
  `fgt_engine_send` counts `US_ENG_WAIT` down every frame from boot (`lda`,
  `beq`, `dec`, `sta`): under the harness's seeded power-on the byte came up
  non-zero, so the very frame that read it also wrote it back, and the
  counter dropped it — the frontend's whole-walk power-on test was green
  over a real uninitialised read. The core's own log line (`[CPU]
  Uninitialized memory read: $000DB6`, printed by the emulator to stdout)
  was the only witness. The test that now holds it zeroes the byte at power
  on (a debugger write is not counted as the CPU's), so the count-down
  writes nothing and the read stays flagged. A detector variant that keeps
  "first access was a read" (the core logs exactly that) would close the
  class; until then, a power-on test of a counter-style byte has to plant
  0 first.
- **clunky / LOW — the same scratch directory holds every agent's files of
  the session.** It already had `msg*.txt`, `frozen/`, `tad/`, `suites/` from
  other branches' agents; this sprint kept everything under `int3/` to
  stay out of their way (the rom0-relief cut's advice, followed).
- **clunky / LOW — a sourced env file is refused in an isolated worktree.**
  `. env.sh; make ...` ran once and was refused the next time ("runs a
  string through ."); every command now spells its `export PATH=...` out.
- **easy / LOW — the Makefile conflict was the only code conflict.** The
  rom0-relief cut's advice (the `-g` on its own `FGT_INC +=` line) held: the
  four merges conflicted only on design.md's test table and on two Makefile
  blocks both appended after the `forge_gt` target.
- **clunky / LOW — the capture-only build's README numbers went stale on the
  merge** (its branch measured the audio data before engine-audio's last
  samples). Sizes in prose next to a generated number drift; the build
  prints them, so the README now says where they were measured.
- **surprise / MEDIUM — the engine-audio A/B music tests follow the audio
  CPU's phase, and any merge moves it.** Four whole-race comparisons
  (shipping against the no-engine control build) went red on the merged
  ROM (green in the branch's own remediation-2 record): the loader's ready handshake for a
  song landed a frame apart where the branch measured them equal (NTSC
  ROOKIE CUP 1: the race song ready on frame 8 in the shipping build, 9 in
  the control; the fade-in then sends one more level step, 44 commands
  against 43, and the race song, a frame further on when the sting's load
  stops it on the same request frame, has played one more note). The
  ROM's own property held in every case — no command ever waited behind the
  engine's or the rivals' (`by_us == 0`), and the shipping build was the
  EARLIER one — but the tolerance ("a frame apart around a load") does not
  reach the knock-on effects of a load that straddles. Remediation-2 already
  saw a straddle come and go with an unrelated change. Re-measured and
  recorded, not loosened here: the owner of that test should decide whether
  the comparison keys on the song's own clock rather than on frames.
- **surprise / LOW — a strict xfail turned XPASS on the merge, not on either
  branch.** `test_hard_is_won_with_upgrades` (tuning's, xfail until phase 2)
  passes on race2 + tuning together: the five-part SPARRA RS wins HARD
  ROOKIE CUP 1 by 0.92 s. A strict xfail calibrated on one branch is a
  merge-order trap; the field redesign of phase 2 owns it.
- **clunky / LOW — screenshots taken inside `play.Career.drive`'s loop count
  as dropped frames.** A screenshot advances the parked machine a frame, so
  the drive's 60 fps witness reads a skipped `US_FRAMES` step for each one
  (the smoke run's "4 dropped" were its four in-race screenshots; the frame
  scans, which take none, dropped none). The witness could skip a frame it
  knows a screenshot took.
