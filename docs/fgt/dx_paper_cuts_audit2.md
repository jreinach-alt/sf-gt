# forge_gt — paper cuts, audit-2 (2026-11-12)

Friction met while validating the remediation of audit-1
([`../audit/forge_gt-audit-2.md`](../audit/forge_gt-audit-2.md)). Tags:
clunky / easy / surprise, and HIGH (an hour or more, or actively misleading) /
MEDIUM (15–60 min) / LOW (under 15 min).

## 1. Nothing to diff: the whole sprint is untracked — clunky, MEDIUM

The brief asks audit-2 to "read the remediation diff against the finding's
recommendation". There is no diff: every forge_gt file is untracked, so
`git diff` shows eleven kit files and none of the game. What changed between
audit-1 and audit-2 had to be reconstructed from audit-1's scratch manifest
(`scratchpad/audit1/manifest_final.md5`, which only exists because audit-1
kept one for its own restore check) and from reading the current code against
audit-1's quoted line numbers. That was enough to prove "the enums file is
byte-identical" and "only three MML files moved"; it cannot show what moved
inside `fgt_race.asm`.
**Ask:** a local WIP commit (or a tag) of the tree audit-1 saw, before
remediation starts. It costs nothing and gives audit-2 a real diff.

## 2. A screenshot advances the machine one frame — surprise, MEDIUM

`Session.screenshot()` steps a frame with no pad held. Inside
`Career.drive(on_frame=...)` that silently changes the race: my first pack
witness took twelve pictures, reported "12 dropped frames" (the tick counter
moved by two across each picture) and — because the car coasted for those
frames and sat in the pack longer — 70 over-limit sliver frames where the
undisturbed race has 7. Audit-1's `results_oam.py` carries a comment about it;
`tests/fgt_drive.py`'s docstring for `screenshot` does not.
**Ask:** say so in the docstring, or give `screenshot` a `pad1=` so a caller
can keep the driver's pad down.

## 3. Three sliver counters, three conventions — clunky, LOW

`tests/test_forge_gt_race_rules.py::slivers_on_the_busiest_line`, audit-1's
`witness.py` and my own first attempt each count something slightly
different (scanline = OAM y or y + 1; off-screen columns counted or not; a
parked sprite at y = 240 wrapping onto scanline 0 or not). My first version
reported "256 slivers on every frame" because 16-pixel sprites parked at
y = 240 reach scanline 0 (241..256 mod 256), which is not a picture line.
**Ask:** one reader in `fgt_drive.py` (`line_load(s)`: per picture row, the
sprites in OAM order and their on-screen slivers) that the tests and the
tools share, with the PPU's rule written once.

## 4. The profiling row of design §5 has no script behind it — clunky, MEDIUM

"The race's VBlank work ends by line 254 … over 2,400 frames each of three
events, with a rescue every 400" names a build flag and nothing else: which
events, which driver, how the stamp was read. I wrote `profile_vblank.py` to
re-measure it. The build flag itself has the trap the brief warns about
(`FGT_DEFS` alone does not rebuild).
**Ask:** `tools/fgt/witness.py --profile` (or a `make fgt-profile` that builds
to a *different* image name, so the shipping ROM is never overwritten by a
profiling build), and make `FGT_DEFS` a prerequisite of the link (a stamp file).

## 5. The audio export cannot be re-derived on this machine — clunky, MEDIUM

`assets/fgt_audio/README.md` "Regenerating" needs `tad-compiler` built from a
pinned upstream commit. It is not on this machine, and fetching and building
third-party code was refused by this session's permission policy — rightly;
an auditor should not need the network. So "the export reproduces from the
project" is unverified in audit-2 (audit-1 did not attempt it; the samples
do regenerate byte-identical, the export is the part that cannot be checked).
**Ask:** keep the built compiler (or its hash and a cached checkout) beside
`vendor/tad`, and add a `make fgt-audio-check` that re-exports to a scratch
directory and compares.

## 6. Audit-1's poke scripts can test states the fixed game cannot reach — surprise, LOW

`verify_misc.py clock` writes minutes = 10 into the race clock. After the
remediation the clock caps at 9'59", so that state is unreachable; the script
still prints `:'00"86` on RESULTS and reads like finding 17 is open. It is
not (poked to 9'59"50 and left to run, the clock holds and RESULTS prints
9'59"98). Re-running the first audit's scripts "as they are" needs each poke
re-read against what the fix made impossible.

## 7. Whole-race tests are slow beside anything else — easy to walk into, MEDIUM

`tests/test_forge_gt_race_rules.py` took 8:51 alone in audit-1 and well over
twenty minutes here, because I ran my own emulator sessions beside it (up to
ten processes on eight cores, and other sessions were using the box). AGENTS.md
says one worker per core; the brief says "two or three at a time". Both are
right and I ignored both for a while.
**Ask:** the module's `runtime:` line still says "~3 min (two whole races)";
it is 16 tests now and nearer nine minutes on an idle box. Re-measure it.

## 8. Small ones — LOW

- `Career.wait_scene(settle=0)` raises (`advance needs frames >= 1`); a
  caller who wants the first frame of a scene has to pass 1.
- `build/forge_gt.srm` sits beside the ROM and is not the battery the tests
  use (they write cartridge RAM directly); it confused me for a minute.
- The `superforge` MCP server named in the parent repo's instructions did not
  connect in this session (`Connection closed`); nothing here needed it —
  `tests/fgt_drive.py` covers the same ground for this rail.
- A `START` tap in the first three frames after power-on is not seen (the
  pad is not latched yet), so audit-1's `early_start` prints "the menu never
  arrived" for frame 2. Not a defect; it reads like one.
