# Paper cuts — ROM0 relief, remediation-1 (the gate), 2026-11-16

Remediation of audit-1's gate findings (`docs/audit/forge_gt-rom0-relief-audit-1.md`,
commit `078e771e`; `docs/audit/forge_gt-rom0-relief-remediation-1.md`).

- **surprise / MEDIUM — in ld65's debug file an untyped span is not an
  instruction.** `.byte` lists produce one untyped span per element (under a
  typed one), and `.asciiz` text is untyped too, so "a span with no `type=`
  is code" — the natural reading, and audit-1's byte checker's — decodes
  string and table bytes as instructions (one `.word` row in
  `fgt_title_fx.inc` read as `jmp (abs)`). What does work: take the LEAF
  spans (holding no smaller span; a macro body's lines have their own spans
  inside the invocation's) and decide instruction vs data from the leaf's
  line text (a mnemonic or a directive), then read the opcode from the image
  and check the span's size is a legal length for it. Anyone else building
  on the debug file should start from that.
- **surprise / LOW — there is code outside the two code banks.** TAD's
  generated data object puts `LoadAudioData` (a `jsl` target, returns with
  `rtl`) in `AUDIO_DATA0`, window 1. A checker that decodes only CODE /
  FARCODE reports TAD's `jsl LoadAudioData` as a jump into nothing; it has
  to decode every segment written to the image, and that object needs `-g`
  too (as will int3's silent data object, if the silent build is ever given
  its own full check).
- **clunky / MEDIUM — the Makefile is not a prerequisite of the objects.**
  Adding `-g` to the TAD rules changed nothing on a built tree until the two
  objects were deleted by hand; anyone pulling this onto a built tree sees
  `rom0-check` fail with "no line info" until `rm build/fgt_tad_*.o`. The
  failure is loud and says why, but it will surprise someone. (The flag is a
  target-specific `CA65 += -g`, so the recipe lines int3 also edits are
  untouched.)
- **clunky / LOW — the sprint branch was checked out in another worktree**
  (`claude/fgt-rom0-relief`, the implementer's), so `git checkout` of it was
  refused; the work was committed on a local branch at the same base,
  `fgt-rom0-relief-rem1`, to be fast-forwarded onto the sprint branch by
  whoever holds it.
- **clunky / LOW — forge_gt_silent cannot be built on this machine.** It
  needs the patched tad-compiler, which is not installed, and the target is
  only on `claude/fgt-int3`. The gate gained `FGT_ROM0_ALSO=<rom>` (a byte
  comparison of the code banks against the checked build) instead of a check
  it could not run here.
- **clunky / LOW — heredocs and `cd … && git …` compounds are refused** in
  this worktree's shell (the brief warned): every patch went through a
  scratch script or the Edit tool, every git step its own call.
- **easy / LOW — the opcode-level checker is cheap.** Decoding all ~11,000
  instructions, the reachability walk and the return walks take ~0.7 s; the
  profile build adds ~1.6 s. Nothing argued for the source-text shortcut.
