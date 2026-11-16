## SUPERFORGE GT capture-only silent-music build — `make forge_gt_silent` (2026-11-15)

Tags: clunky / easy / surprise, and HIGH / MEDIUM / LOW by cost.

### tad-compiler resolves a project's `..` paths against the project path AS GIVEN — surprise, LOW

A project file outside `assets/fgt_audio/` has to name the committed samples
and MML by relative path (`../../assets/fgt_audio/samples/kick.wav`). TAD
joins a source path LOGICALLY onto the project file's parent
(`relative_path::to_logical_path`, `crates/compiler/src/path.rs`), and the
parent of `fgt.terrificaudio` run from its own directory is the empty path —
so every `..` is popped off nothing and the compiler reports
`cannot read ../../assets/...: No such file or directory` for a file that is
plainly there. Passing the project as an ABSOLUTE path fixes it
(`tools/fgt/silent_music.py` does). ~10 min: the error message prints the
path that would have worked from the project's directory, which reads like
a typo.

### No built copy of the PATCHED tad-compiler survives anywhere — clunky, LOW

The GT export is checked in, so nothing in the normal build needs the
compiler, and no persistent location holds one: the README builds it in
`/tmp/tad`, gone after a reboot; the two `tad-compiler` binaries elsewhere on
the machine are an older unpatched upstream (they fail the new build's
reproduce-the-committed-export check, as they should). Every sprint that
re-exports pays a clone + ~40 s cargo build (and a local shallow clone of
upstream cannot serve as `git clone --reference`). `forge_gt_silent` takes
the compiler as `FGT_TAD_COMPILER` and refuses one that does not reproduce
`assets/fgt_audio/export/` byte for byte, so a stale binary fails loudly,
not deep in ld65.

### The lockstep Machine has no audio capture — easy, LOW

The brief asked for a WAV of the same scripted run on both ROMs; `vendor/
machine.py` (the deterministic driver every GT test uses) has no recording
hook, and the legacy runner that does is not lockstep. Measured instead from
the S-DSP every frame: each voice's SRCN / ENVX / OUTX. That turned out to be
the stronger evidence (the race's effect voices G / H gave the same 2,025
non-zero frames and the same sum |OUTX| = 59,816 on both ROMs, so the
effects are identical sample for sample at the frame tap), but a per-voice
WAV from the Machine would make "send the owner a listen" a one-liner.
