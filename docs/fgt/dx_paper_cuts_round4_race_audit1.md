# SUPERFORGE GT — paper cuts: round 4 race side, audit-1

Audit of `claude/fgt-round4-race` at `6d8e544e` (ROM `44bfb025`). Tags as
`docs/dx_paper_cuts.md`: clunky / easy / surprise × HIGH / MEDIUM / LOW.
The report: `docs/audit/forge_gt-round4-race-audit-1.md`.

## Round 4 race audit-1 (2026-11-14)

- **clunky, MEDIUM — the balance tools cannot start a race anywhere but the
  back of the grid, or with a rocket start.** `field_sweep.py` and
  `frame_scan.py` enter every race with SV_LAST 0 and B released through
  the countdown, so every field number and frame scan in the record is a
  back-of-grid, no-rocket race — not what a player who won the last race
  gets now (pole). The audit had to wrap both tools in scratch
  (`<scratch>/mysweep.py`, `<scratch>/myscan.py`: `play.Career.enter_event`
  wrapped to set the place, `Machine.advance` wrapped to press B in the
  window). A `--last N` and `--rocket` on both tools would make the next
  re-sweep (after the rival-AI merge) cover what the player meets.
- **surprise, LOW — the main checkout's untracked `pytest.ini` governs
  worktree runs.** pytest picks `rootdir` = the main checkout (the
  worktree has no `pytest.ini`), so its `pythonpath = .` puts the MAIN
  checkout on `sys.path` for every worktree test run.
  (Its `-v` addopt also cancels a `-q` on the command line.) The fgt tests insert
  their own worktree paths first, so nothing broke here, but a module that
  imports `toolchain.*` from a worktree would silently get main's copy.
- **clunky, LOW — the worktree guard refuses any shell line that mentions
  the repository's metadata directory**, even an `rsync --exclude` of it
  into scratch; scripts written with the Write tool work around it, as the
  brief warned for heredocs.
- **clunky, MEDIUM — the shared machine.** Load average 45–60 on 8 threads
  through the audit (this audit's ~25 emulator processes plus two other
  agents' sweeps and line tests); whole races ran at about a quarter of
  real time and the full suites took hours. Nothing schedules or reports
  the machine's emulator load across agents. The owner asked for a cut
  back mid-audit; three NORMAL identity races and the merged-tree run were
  left NOT VERIFIED.
- **surprise, MEDIUM — a cue tested by its event bit, not its sound.** The
  rocket start's test asserts `EV_BOOST` on the first racing tick; the
  squeal itself waits ~0.6 s for a free effect channel (the start's
  uninterruptible `count_go` and the engine grain hold both), so it plays
  after the boost is over. Reading DSP voices 6/7's sample number (as
  `test_forge_gt_audio.py`'s `voices()` already does) is what showed it —
  the same "assert the output, not a proxy" rule, for sound.
