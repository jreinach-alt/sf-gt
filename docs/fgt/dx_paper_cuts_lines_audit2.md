# Paper cuts — baked-lines audit-2 (validation of remediation-1)

Format and rubric: `docs/dx_paper_cuts.md` (clunky / easy / surprise; HIGH /
MEDIUM / LOW). Scratch paths are given as `<scratch>/lines_audit2b/`.
Audit report: `docs/audit/forge_gt-lines-audit-2.md` (audit-1:
`docs/audit/forge_gt-lines-audit-1.md`; remediation:
`docs/audit/forge_gt-lines-remediation-1.md`).

## Baked-lines audit-2 (2026-11-14/15)

- **surprise / MEDIUM — the first audit-2 run was lost to a machine
  reboot, and its draft was never written to the repo.** It had a long run
  of numbers in scratch body files and an unfilled skeleton (`@@BODY@@`).
  This run had to redo every measurement it cites. Lesson for long audits:
  write the report file in the worktree as results come in (uncommitted is
  fine), not only at the end, and keep the scratch's scripts as files
  (they survived and were reused here).

- **surprise / LOW — pytest in an agent worktree resolves its rootdir to
  the PARENT checkout.** The worktree (under `.claude/worktrees/`) has no
  `pytest.ini`. Pytest walks up and takes the main checkout's (the other
  lineage's), with `addopts = -v` and `pythonpath = . superforge_mcp/src`
  relative to that checkout. No forge_gt module name collides with
  anything at the main checkout's root, so the results are right, but
  every suite log names the main checkout as its rootdir. A `pytest.ini` (or
  `conftest`-level `rootdir`) in this lineage would remove the doubt.

- **easy / LOW — a counted job queue made the 4-process cap painless.** A
  queue script that counts only its own children, re-reads its job file
  each round and skips a tag whose log exists let jobs be added,
  re-ordered and made dependent on plants (frozen builds) mid-run without
  breaking the cap. On an unloaded machine every suite module ran 3-10×
  faster than the remediation's (shared machine) wall times.

- **clunky / MEDIUM — writing a car's state to construct a scenario
  leaves artefacts that look like findings.** A rival placed "two stations
  behind" with a contact hold can already be touching its target (a
  station is short), and a car held at rest by rewriting SPD every frame
  is not what the kernel's rescue does. Both produced contact counts that
  had to be traced through per-tick rows before they could be classed.
  Require a clear box distance before a placement, and prefer the
  kernel's own entry points (its rescue, a slowed AITOP) over held
  fields.
