# DX paper cuts — SUPERFORGE GT, audit-1 (2026-11-12)

Written by the audit-1 agent. The report is
[`docs/audit/forge_gt-audit-1.md`](../audit/forge_gt-audit-1.md).
Tags: clunky / easy / surprise (the feeling) and HIGH / MEDIUM / LOW (the cost).

## Harness

### No way to read the beam at a program counter from `Machine` — clunky, MEDIUM

The one budget this audit could not measure is where the NMI hook ends. The
lockstep `Machine` reads memory at the park point and counts accesses per
address; it has no breakpoint or "scanline when PC = x" primitive, and the
rail's own profiling stamps are main-thread only. So "does VBlank work ever
run into line 0" stayed an estimate (report finding 25). A `Machine` call that
returns the V counter the first time a given address is executed in a frame
would have settled it in a minute, for this rail and every other.

### The access counters are a good independent witness — easy, LOW

`Machine.writes()` on the scene manager's arm byte gives a dropped-frame
witness that owes nothing to the game's own counters: exactly two writes a
frame when the loop is on time. Worth lifting into a shared helper; every rail
with a "zero dropped frames" claim currently proves it with its own variable.

### `Machine.screenshot()` advances a frame — surprise, LOW

A per-frame witness that also takes pictures sees a double count on every
picture frame. Ten minutes to recognise; the docstring could say it in its
first line.

### A parked sprite's Y and my own off-by-one — surprise, LOW

Sprites are parked at Y = 240. A line counter that uses "OAM y + 1" without
excluding 224..255 wraps one row to line 0 and reports 128 sprites on a line.
`tests/fgt_drive.py` has `shown()`; a `sprites_on_line()` beside it would stop
the next person writing this.

## Environment

### The injected project instructions are not this tree's — surprise, MEDIUM

The session's injected `CLAUDE.md` is the main checkout's (a different, older
document: other rules, other paths, other key-file map). The worktree's own
`CLAUDE.md` and `AGENTS.md` are the ones that apply, and both reviewers I
briefed had to be told so. Anyone dispatching into this worktree should say
which file is authoritative in the brief.

### pytest's rootdir is the main checkout — surprise, LOW

The worktree has no `pytest.ini`, so pytest walks up and reports
`rootdir: ~/SuperForge, configfile: pytest.ini`. The tests resolve
their own paths from `__file__`, so the right ROM was tested, but the
configuration that governed the run is not in the audited tree.

### The emulator MCP server was down — clunky, LOW

`superforge` did not connect, for me and for both reviewers. Everything went
through `tests/fgt_drive.py` instead, which was sufficient; the reviewers,
told to stay off the emulator while the suite ran, reported from reading only.

### One ROM path, several readers — clunky, LOW

The suite, my tours, the implementer's sweep and the falsification plants all
read or write `build/forge_gt.sfc`. Sequencing them by hand cost time; a
plant harness that builds into its own output path would let falsification
run beside read-only work.

## Gates

### The name tripwire sweeps untracked files, and a note about it tripped it — surprise, MEDIUM

`make cleanroom` was red on arrival: the lead's paper-cut entry *about* the
gate quotes the word the gate refuses. A report on a red wordlist gate cannot
quote the hit either. The gate could print the file and line without the
matched text, and the "how to mention a refused word" convention belongs in
its own failure message.

### `no_literals` refused a falsification plant — easy, LOW

A planted operand `+ 24 * 256` was read as a raw address and stopped the
build. Correct behaviour, clearly reported; the plant was rephrased.

## Review

### Surface codes live in the art bible only — clunky, LOW

`forge_gt.inc` names surfaces 0..4; the art bible defines 5 and 6. The kernel
compares against "grass or above". Finding 6 hides in that gap; one enum
with all seven names would have made the comparison read wrong on sight.

### The racing-line record layout is not written down — clunky, LOW

`fgt_paths.bin`'s eight-byte record is known to `tools/fgt/play.py`'s
`struct` string and to the kernel's `+0/+2/+4/+5` reads, and stated nowhere.

### Re-rendering a car writes into the art tree — surprise, LOW

Blender's bundled Python ignored `PYTHONDONTWRITEBYTECODE` and left
`art/fgt/cars/__pycache__/` behind when I re-rendered one tier into scratch
(git-ignored; I removed it). `render_car.py --out` keeps the frames out of
the tree; the import side effect does not.
