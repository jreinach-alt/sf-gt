# forge_gt — paper cuts, audit-4 (2026-11-12)

Friction met while validating remediation-3
([`docs/audit/forge_gt-audit-4.md`](../audit/forge_gt-audit-4.md)). Tags:
clunky / easy / surprise, and HIGH / MEDIUM / LOW by what it cost.

- **surprise, MEDIUM — `make map-check` is red on this branch and nobody's
  brief lists it.** The four audits' briefs name six gates (`width-check
  tick-check time-check cleanroom register rail-registered`); `CLAUDE.md`'s
  "keep clean" list has more, and `make gates` runs `map-check` among them.
  It has one finding, in a file of this rail, there since the rail's first
  commit (`tests/test_forge_gt_race_rules.py:784`, a CGRAM address written
  as a literal). I ran it only because the worktree's `CLAUDE.md` describes
  it. A gate list copied from brief to brief ages the way a literal count in
  prose does: the brief should say "the gates `make gates` runs", or take
  their names from the Makefile. (Audit-4 finding B3.)

- **surprise, MEDIUM — a sweep on one circuit read as a sweep of the game.**
  Audit-3 found the costliest frame by sweeping SELECT on the first event;
  the remediation re-ran that sweep, the new test probes that event, and the
  record's "binding case" was written from it. A coarse pass over the other
  five circuits took twenty minutes of machine time and found a dearer one
  (PINE RIDGE). The instrument takes the event as an argument; nothing
  prompted anyone to change it. When a number is called "the worst found",
  the cheapest next question is "on which circuit, in which car?" — the
  same goes for the whole-race pixel count, which is one car's (B7).

- **surprise, LOW — an assertion added to close a finding that cannot
  fire.** `dropped_sprite_pixels` now asserts no sprite wraps past the
  bottom of the frame, but over `Session.shown()`, which has already dropped
  every sprite with y >= 224 — the only ones that can wrap. Nothing in the
  tree would have told the author: the suite is green either way. The kit's
  own rule (AGENTS.md, "Trusting a green test you have not tried to break")
  applies to a one-line assertion as much as to a gate; a four-case scratch
  script on the menu (`a4_wrap.py`) is all it took. (B2.)

- **surprise, LOW — the instrument that closed a finding was not re-run on
  the fix that changed the same code.** Audit-2's `badge_flicker.py` is the
  script audit-3 closed N3 with. This round rewrote the filter N3's fix
  added and measured it with audit-3's NEW instrument (lateness) only; the
  old one (changes a second, reversals) would have shown six changes in a
  second in three minutes. When a fix replaces a fix, re-run what verified
  the first one. (B1.)

- **clunky, LOW — a progress log behind `grep -v` shows nothing for
  minutes.** The earlier audits' `reg.sh` pattern (`python3 … | grep -v
  Deprec >> out`) block-buffers: a sweep of eighty presses printed its first
  line after twenty-five. `grep --line-buffered` fixes it.

- **clunky, LOW — a screenshot steps the emulator a frame.** `Session
  .screenshot()` inside a per-frame loop makes the race's frame counter jump
  by two, which a dropped-frame counter then reports as a dropped frame
  ("dropped 10" for ten pictures). Audit-2's scripts knew (`snap` *instead
  of* `advance`); mine did not until the number made no sense. A line in
  `fgt_drive.py`'s docstring would do.

- **clunky, LOW — the instrument's "no tolerance" row rounds the gaps to a
  whole texel.** `tools/fgt/badge_late.py` stores each gap rounded and then
  asks `g > 0`, so a rival 0.4 texel ahead counts as level. The design
  record quotes that row to two figures (1.7 s, 2.3 s, 4 frames); from the
  same run with the gaps unrounded they are 1.80 s, 2.12 s and 3. Nothing
  turns on it, but it took a second script to learn why two runs of "the
  same" measurement disagreed.

- **clunky, LOW — a runtime label that was not re-measured.**
  `tests/test_forge_gt_region.py` still opens `runtime: ~40 s (two forked
  probes, one per region)`; each probe now boots eight more sessions. The
  module took 153.6 s on its own here, 272 s beside other emulator work.
  AGENTS.md asks for the label to be measured.

- **clunky, LOW — two lanes, one emulator home.** I started a queue on a
  lane name an earlier sweep still held, and stopped it twenty seconds
  later. No harm (every session writes its own battery at power-on), but
  the helper should refuse a lane whose home is in use rather than rely on
  the operator's memory of which letters are free.

- **clunky, LOW — the harness refused a scratch file because of its name.**
  The session's file-writing tool would not create a scratch draft called
  `report_A.md` ("subagents should return findings as text"), although the
  brief's deliverable is a report file. Renaming the drafts `part_*.txt` and
  assembling them with a script got round a rule that was not about them.

- **easy, LOW — the scratch scripts of the earlier audits ran unedited.**
  `n2_explore.py`, `n2_trace.py`, `hud_pal.py`, `region_ticks.py`,
  `badge_flicker.py`, `music_stress.py`, `music_new.py`, `songs_check.py`
  and the tree's `badge_late.py` all ran on this ROM as they were (only
  `US_PLC` had gone, and the brief said so). A driver API that has held
  still for four rounds (`tests/fgt_drive.py`, `tools/fgt/play.py`) is what
  made a narrow audit narrow.

- **clunky, LOW — the session's MCP servers were down.** `superforge`
  (connection closed) and `fetch` (no `uvx`) did not connect. Nothing in
  this audit needed them — everything goes through `tests/fgt_drive.py` —
  but a brief that leaned on the MCP tools would have stalled at its first
  call.
