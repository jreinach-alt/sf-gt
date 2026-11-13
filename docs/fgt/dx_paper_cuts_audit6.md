# Paper cuts — forge_gt audit-6 (round 3: audit-5's remediation + three owner requests)

Auditor-side friction, 2026-11-13. Tags: clunky / easy / surprise, and HIGH / MEDIUM / LOW
cost (HIGH ≥ 1 h or actively misleading; MEDIUM 15–60 min; LOW < 15 min). The audit is
`docs/audit/forge_gt-audit-6.md`.

- **The `superforge` MCP server was down for the whole session** — clunky, LOW. It reported
  `CONNECTION_CLOSED` at start-up, so every probe was a script against `tests/fgt_drive.py`
  and `tools/fgt/play.py`. The scripts are the more reproducible route anyway, but an agent
  following AGENTS.md's "reach for the MCP tool first" has nothing to reach for and no hint why.

- **`US_TICKS` counts the countdown** — surprise, LOW. A press schedule written as "race tick
  100, 170, …" landed every early press on the green's first frames (US_TICKS is already ~200
  when US_PHASE becomes 1), so two "presses" one frame apart merged into one and a run meant to
  reach fifth gear stopped in third. Schedules are now relative to the first racing tick. Worth
  one line in `state.toml`'s `ticks` comment.

- **PAL/NTSC identity with presses needs a tick-keyed schedule, not a frame-keyed one** —
  clunky, MEDIUM. A press made on "frame N" lands on a different race tick on each console, so
  the obvious way to add presses to the region identity check produces a legitimate divergence
  that looks exactly like A5-1. The method that works: run PAL first, press at the first frame
  whose starting tick is ≥ the target, record the ticks used, then press NTSC at exactly those
  ticks (both take the edge on tick T+1). Scratch `e6_region.py` has it; the suite's
  `fgt_region_probe.py` holds the pad still and so never exercises a shift or labouring.

- **`field_sweep.py --laps` prints a standing lap under "flying laps only"** — surprise,
  MEDIUM. The first interval runs from the start line a few ticks after the green; it is ~1.8 s
  slower than the next. `EVENT_BIAS` / `PLAYER_BIAS` reproduce to 0.1 % only if that first
  interval is dropped, and nothing in the tree computes them — they are hand-copied numbers.
  Fifteen minutes to work out which reading the implementer used.

- **`field_estimate.py --design` no longer reproduces the shipped fields** — clunky, MEDIUM.
  Two of the five fields the record calls redesigned with the tool (WORLD GP 1, WORLD GP 2) are
  not what `--design` prints today (GRAND FINAL's leader is documented as hand-picked; these
  are not). A field cannot be regenerated from the tool and its committed constants, so the
  record's "designed with field_estimate.py" is history, not a reproducible step.

- **Long emulator runs and a loaded machine** — clunky, MEDIUM. The suite (six emulator
  modules), a four-process sweep, a five-worker race queue and the probes together put the
  load at 15–20 on eight cores; a 6-lap GRAND FINAL then takes ~10 min of wall time. The
  emulated results are deterministic (re-runs matched to the tick), so the only cost is time;
  ordering work by length (longest first) and keeping the falsification for the very end was
  what kept it manageable.

- **A per-frame cost series finds what the fixed probes do not** — surprise, MEDIUM.
  `fgt_region_probe.py` and `rescue_load.py` reproduce the record's numbers exactly, but a
  plain per-frame `US_LOAD_V` series over the first 70 s of a race with the sweep's driver
  found a PAL frame at 297/312 (95.2 %) on RED MESA and, in WORLD GP 1, one frame that overran
  (a dropped frame) — dearer than every figure in the record's round-3 row. Note for whoever
  writes the scan: an overrun frame reads as CHEAP from `US_LOAD_V` (its stamp lands just past
  the next VBlank's start), so the scan must also check that `US_FRAMES` steps by one. The kit has no "scan a whole race for the dearest frame" tool; it is twenty lines
  (`e6_cost.py`) and should exist.

- **The nested worktree runs its tests under ANOTHER branch's `pytest.ini`** — surprise,
  MEDIUM (cost low this time, risk high). `claude/forge-gt` tracks no `pytest.ini`; the worktree
  lives at `.claude/worktrees/showcase-build` inside the main checkout, so pytest climbs to
  `~/SuperForge/pytest.ini` — which belongs to whatever branch the main checkout has
  out (today `claude/motif-library-build-eH4xg`) — and every run reports `rootdir:
  ~/SuperForge`. That ini's `pythonpath = . superforge_mcp/src` puts the OTHER tree on
  `sys.path`. The forge_gt tests insert their own paths first, so nothing here resolved to the
  wrong tree (the results match audit-5's), but a test that imports `toolchain.*` from this
  worktree would silently get the main checkout's code. Either track a `pytest.ini` on the branch
  or pass `--rootdir`/`-c` in the brief's command.
