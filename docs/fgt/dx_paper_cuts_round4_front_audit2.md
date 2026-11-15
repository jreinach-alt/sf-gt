# Paper cuts — round 4 front end, audit-2 (validation of the merged menus/title branch)

Scale as in `docs/dx_paper_cuts.md`: HIGH (≥ 1 h or actively misled),
MEDIUM (15–60 min), LOW (< 15 min). Audit report:
`docs/audit/forge_gt-round4-front-audit-2.md`. Scratch paths are
`<scratch>/…`.

## Round 4 front end, audit-2 (2026-11-14)

- **surprise / MEDIUM — the uninitialised-read detector still only sees what
  it is asked about at the moment it is asked, and the remediation asked at
  one more moment, not at every one.** A-1's fix added a check right after
  `boot_to_home`; the walk test then does HOME's SAVE (and no test erases a
  career with the detector on) before entering an event, which writes the
  byte. Planting the old 16-bit read back at `fgsv_erase` alone, or at HOME's
  `@save` alone, leaves every test green, while Mesen logs
  `Uninitialized memory read: $7E0D89` on the same planted ROMs the moment a
  scripted session saves from HOME or erases on DRIVERS. Per-site plants
  (one per load site, not one "revert all six") are what showed it; the
  all-sites revert the remediation used goes red through the sites the new
  checks do cover. Worth a line in the falsification checklist: when a fix
  touches N sites, plant each site alone. The structural fix is still the
  "16-bit access to a symbol declared u8" lint the remediation's own paper
  cut proposed.
- **surprise / LOW — an `rsync` copy of the tree carries pytest's
  assertion-rewrite caches, so tracebacks name the ORIGINAL tree.** Plant runs
  in `<scratch>/plants/<name>/` printed
  `…/worktrees/<this worktree>/tests/test_forge_gt_frontend.py:154` in their
  failures; the copy's `__pycache__/*-pytest-*.pyc` keeps the old
  `co_filename`. The module's `__file__` (and so `fgt_drive.ROM`) is the
  copy's — confirmed by printing it, and by the planted ROMs' md5s and their
  differing results — but for a minute it read as "the plant ran the
  unplanted tree". Exclude `__pycache__` from plant copies, or print
  `fgt_drive.ROM` in the plant log.
- **clunky / LOW — the `superforge` MCP server did not connect this session
  (connection closed)**; everything was driven through `vendor/machine.py`
  scripts. No loss beyond the tools' convenience, but every audit re-writes
  the same small capture / skip / compare scripts (power-on, per-frame state
  + screenshot, a fresh power-on per skip point, keyed comparison with an old
  ROM). A committed `tools/fgt/` capture helper for the title would save
  each audit ~30 min.
- **clunky / LOW — heredoc / inline python refused by the isolation
  guard** (as earlier audits recorded): every analysis is a file in scratch.
