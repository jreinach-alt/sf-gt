# DX paper cuts — round 4, the code's DEBUG session: audit

Rubric: clunky / easy / surprise; HIGH (≥ 1 h or misled), MEDIUM (15–60
min), LOW (< 15 min). Audit report: `docs/audit/forge_gt-round4-debug-audit.md`.

- **surprise / MEDIUM — the uninitialised-read detector only looks at the end
  of a walk.** `Machine.get_uninitialized_reads()` reports addresses with
  `WriteCounter == 0 and ReadCounter > 0` *at the moment it is called*, so a
  byte read before it is written and written later in the same walk is
  invisible. `test_no_uninitialised_memory_is_read_on_this_walk_through_every_page`
  calls it after `enter_event`, which writes US_EVENT, and so passed over a new
  read-before-write of US_EVENT at HOME (finding A-1). Mesen's own
  `[CPU] Uninitialized memory read: $7E0D89` line on stderr was the only
  signal. Either call the detector at several points of a walk, or compare
  `ReadStamp < WriteStamp` from the same counters.
- **easy — the access counters prove "never written", not just "unchanged".**
  `GetMemoryAccessCounts` over SaveRam (the `mesen_runner._AddressCounters`
  struct, as `get_uninitialized_reads` uses) gives a per-address CPU write
  count since reset: zero across a whole session is a stronger statement than
  a before/after diff (a write of the same value would pass a diff). Worth a
  `Machine.writes_in(mem_type)` helper next to `writes()`.
- **clunky / LOW — `play.Career.buy_car` / `buy_part` still do not say when
  they were refused** (round 4's paper cut, met again): a scripted normal
  session ran on the starting purse and three of its "save" steps silently
  bought nothing (0 bytes changed), which only the per-step byte diff showed.
  Funding the career with `poke_career` first fixed it.
- **clunky / LOW — a sandboxed shell refuses compound `mkdir`/`git` command
  lines in a worktree**, and a refused `mkdir` inside one made three
  background suite launches fail on a missing log directory. Plain single
  commands and scripts written with the Write tool work.
- **surprise / LOW — pytest in a worktree takes the main checkout as its
  rootdir.** `pytest.ini` is not tracked, so a run inside
  `.claude/worktrees/<agent>/` reports `rootdir:` the main checkout and node
  ids like `.claude.worktrees.<agent>.tests.…`. The modules still import and
  build from the worktree (`fgt_drive` resolves paths from `__file__`), but
  any config the untracked ini carries is the main checkout's, not the
  tree's under test.
- **easy — plants in a `git archive` export instead of the worktree.** Each
  falsification ran in its own scratch export with its own Mesen home, so
  four plants and three suites ran in parallel and the audited tree was never
  edited (nothing to restore; md5 unchanged by construction).
