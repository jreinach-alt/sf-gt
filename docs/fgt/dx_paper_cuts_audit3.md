# forge_gt — paper cuts, audit-3 (2026-11-12)

Friction met while validating the second remediation round
([`../audit/forge_gt-audit-3.md`](../audit/forge_gt-audit-3.md)). Tags:
clunky / easy / surprise, and HIGH (an hour or more, or actively misleading) /
MEDIUM (15–60 min) / LOW (under 15 min).

## 1. The work was committed this time — easy, MEDIUM (as a saving)

Audit-2's first paper cut asked for a commit of the tree the previous audit
read. It was there (`c377b71d`), so `git diff c377b71d HEAD -- <file>` gave
every remediation step as a diff, and "the enums file gained two songs and
nothing else" was one command and not a manifest comparison. Keep doing it:
commit what an audit reads before the remediation that follows it starts.

## 2. No way to keep a machine state: every point of a sweep boots the console — clunky, MEDIUM

The frame-budget questions in this audit are sweeps ("SELECT pressed N frames
after the green, for N = 0..60, on both consoles"). `vendor/machine.py` has no
save / load of a machine state, so each point pays the boot, the menu, the
scene change and the 200-frame countdown — about 700 emulated frames to
measure 45. My sweeps were therefore coarse (a step of seven frames first, a
step of one only where the coarse pass pointed), and that is exactly how a
worst frame gets missed: the record's "busiest frame anywhere found" was beaten
by the first sweep that looked beside it.
**Ask:** `Machine.snapshot()` / `restore()` over the core's save-state call, or
at least a `Session.fork()` for the lockstep core.

## 3. `tad-compiler` IS on this machine, twice, and nothing says so — surprise, LOW

Audit-2 reported the export "not verified: `tad-compiler` is not on this
machine" after looking in `/tmp/tad` and on `PATH` (where the audio README's
instructions put it). There are two builds: `~/src/terrific-audio-driver/target/release/tad-compiler`
and `<main checkout>/tools/tad/tad-compiler` (the same binary, version 0.3.0,
built from a commit that is NOT the README's pin — the pin is not even an
object in that clone). With it the export reproduces byte for byte in a few
seconds. Found only because a `find` over `$HOME` happened to be part of my
search.
**Ask:** one line in `assets/fgt_audio/README.md` ("a build may already be at
`tools/tad/` of the main checkout"), or a `make fgt-audio-check` that finds a
compiler, exports to a temporary directory and `cmp`s the three files.

## 4. The emulator's source is not where the kit rules say it is — surprise, LOW

`CLAUDE.md` sends a reader to `/tmp/Mesen2/Core/SNES/SnesPpu.cpp` for register
and sprite semantics. On this machine `/tmp/Mesen2` holds only the built core
(`InteropDLL/`). The question "what does the PPU do with a sprite the 34-sliver
budget only partly covers" therefore had to be answered by an experiment on the
menu (`scratchpad/audit3/ppu_partial.py`) — which is the better evidence
anyway, but it cost a script where a grep was expected.

## 5. A pipe through `grep -v` hides twenty minutes of progress — clunky, LOW (my own harness)

The emulator prints a deprecation line on start, so every batch script here
and in audit-2 pipes the tool through `grep -v Deprec >> log`. `grep` block-
buffers into a file: a 4,000-press fuzz run and a 60-point sweep showed an
empty log until they exited, and `flush=True` in the Python does not help.
**Ask (for whoever writes the next audit's scripts):** `grep --line-buffered`,
or silence the warning at its source with `PYTHONWARNINGS`.

## 6. One frame-cost stamp, asserted in two places — clunky, MEDIUM

`US_LOAD_V` is a good witness, and three different drivers read it (the region
probe, `Career.drive`, `tools/fgt/rescue_load.py`) with the same four lines of
arithmetic copied into each — and into six of the auditors' scripts. None of
them is a helper, and only two scenarios are asserted. A
`fgt_drive.frame_cost(s)` plus a `worst_frame` context manager would make "what
did that cost" a one-liner in any test, which is what it takes for somebody to
add the assertion when they add the scenario (finding A2 of the audit).

## 7. The kit's MCP server did not connect — LOW

The session's project instructions come from the MAIN checkout, and they steer
an agent to the `superforge_*` MCP tools first. That server was configured and
failed to connect for the whole session (`CONNECTION_CLOSED`). This worktree's
own `AGENTS.md` / `CLAUDE.md` never mention it, so nothing was blocked:
everything here went through `tests/fgt_drive.py` and plain `make`. The cut is
the two sets of rules — an agent started in this worktree is handed the main
checkout's CLAUDE.md (a different toolchain, a different AGENTS.md) and has to
notice that the brief's "read the worktree's own" means a second, different
file of the same name.

## 8. The name tripwire and an audit's vocabulary — easy, LOW

As in audit-1 and audit-2: a report cannot quote the retired cup name, the
console maker, or a handful of ordinary verbs. Known, cheap once known (run
`make cleanroom` after every edit of the report, not at the end).
