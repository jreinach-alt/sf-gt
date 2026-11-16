# Paper cuts — forge_gt engine audio, remediation-2 (2026-11-16)

Tags: **clunky** / **easy** / **surprise** (the feeling) and **HIGH** /
**MEDIUM** / **LOW** (the cost), as `docs/dx_paper_cuts.md` defines them.
The record is `docs/audit/forge_gt-engine-audio-remediation-2.md`; the audit
it answers is `docs/audit/forge_gt-engine-audio-audit-2.md` (on its own
branch), and the earlier rounds are `forge_gt-engine-audio-audit-1.md` and
`forge_gt-engine-audio-remediation-1.md`.

- **clunky / LOW — the sprint branch was checked out in another worktree.**
  `git checkout claude/fgt-engine-audio` refused (another agent's worktree
  holds it, at the sprint head), so the work was done on this worktree's own
  branch reset to the sprint head, and the sprint branch was NOT moved at
  the end: forcing a ref that another worktree has checked out would leave
  that tree's files stale under its new HEAD, and a live agent there would
  commit a silent revert. The orchestrator fast-forwards it once that
  worktree is gone. A brief that says "check out branch X" should say what
  to do when X is held elsewhere (`git worktree list` first), or finished
  agents' worktrees should be pruned before the next is dispatched.
- **clunky / LOW — a driver plant needs a patched TAD clone and nothing in
  the tree says where one is.** Remediation-1 and audit-2 each built their
  own clone in scratch; this round found theirs by searching the disk and
  copied one (`cp -a`, the cargo target kept: no rebuild of the
  dependencies). The proof the copy was right is cheap and worth keeping:
  its unplanted export is byte-identical to the checked-in one. A
  `tools/fgt/tad_clone.sh <dir>` (clone the pin, apply the three patches,
  build, compare the export) would make driver plants a one-liner.
- **surprise / LOW — the worktree's pytest picks up the main checkout's
  `pytest.ini`.** The branch does not track a `pytest.ini`, so pytest walks
  up from the worktree (it lives under the main checkout's `.claude/`) and
  takes the main checkout's as its rootdir and `pythonpath`. Harmless here
  (the GT modules put their own `tests/` and `tools/fgt` first on
  `sys.path`), but a module that imports by the rootdir's path would test
  the main checkout's code, not the worktree's.
