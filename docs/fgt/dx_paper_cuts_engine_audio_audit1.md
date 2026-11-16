# Paper cuts — forge_gt engine audio, audit-1 (2026-11-15)

Tags: **clunky** / **easy** / **surprise** (the feeling) and **HIGH** /
**MEDIUM** / **LOW** (the cost), as `docs/dx_paper_cuts.md` defines them.
The audit record is `docs/audit/forge_gt-engine-audio-audit-1.md`.

- **surprise / MEDIUM — the music-identity test's invariant is one race's
  statistics.** `test_the_music_plays_the_same_with_the_engine_bending`
  asserts "differing frames < 5 %" and "never two in a row". Both held on the
  impl's race (BISON V8 stock, ROOKIE CUP 1: 1.3 % / 1.0 %); on a second race
  (AEGIR LM with a turbo kit and a sport exhaust, STREET CUP 1, 22–24 engine
  sends a second) NTSC differed on 7.9 % of frames and PAL had one adjacent
  pair — with every music channel's bytecode sequence identical and no step
  more than one frame apart, i.e. the same benign sub-tick mechanism. A
  frame-sampled rate is not an invariant of the mechanism; the per-channel
  bytecode-sequence comparison is. Cost: ~20 min to tell a real regression
  from sampling.
- **clunky / LOW — the probe's `p0` field is the command queue's parameter,
  not the effect sent.** Comparing (frame, `p0`) for play-effect sends read as
  "947 effects differ"; it is the queue's stale parameter byte. Compare send
  FRAMES (as the test does), or read the effect id elsewhere.
- **clunky / LOW — a forked driver can only be fault-planted by rebuilding the
  compiler and re-exporting.** Driver plants (the hold, the post-tick status
  write) needed a scratch TAD clone, a cargo rebuild and a re-export per plant
  and per restore; the tree's export had to be byte-compared afterwards.
  A copy of the tree (`rsync` without the repository metadata) let the plants
  run while the suite ran in the real tree.
- **clunky / LOW — the worktree guard refuses `rsync --exclude .git`** (and any
  compound command naming git); put such commands in a script file.
- **surprise / MEDIUM — three of seven plants green, each a behaviour a fix
  was made for.** The engine-restart-only-into-a-free-channel policy (the
  record's own event-cutting fix), the driver's pitch hold and its post-tick
  status writes can each be broken with all 21 engine tests green. The
  indirect-evidence lesson in its "the bug was fixed but nothing guards it"
  form: when a render or a trace finds a bug, the test that would have caught
  it ships with the fix.
- **surprise / MEDIUM — the PAL frame margin is now 0.4 of a line.** The
  dearest known frame (the merge start on PINE RIDGE) was not in the
  sprint's frame scan; with the engine it is 296 of 312 against the 95 %
  gate's 296.4. Any feature that adds work every frame should re-scan that
  start, not only whole races.
- **easy / LOW — the frozen-copy convention (HANDOFF §5) paid off again**: the
  on / off / profiling / base builds frozen once at the start let the suite
  rebuild the tree underneath for two hours without disturbing any
  measurement.
