# SUPERFORGE GT — ROM0 relief, remediation-1

Remediation (CLAUDE.md "Audit Protocol", step 3) of the ROM0 relief sprint's
checking gate, after audit-1 (`docs/audit/forge_gt-rom0-relief-audit-1.md`,
commit `078e771e`). Base: `claude/fgt-rom0-relief` at `9d8358f7`. Audit-1
found the shipped code correct and `make rom0-check` blind to three defect
classes it was built for; this fixes the gate. **No game code changed** (one
comment, A1-9); the ROM is byte-identical: md5
**`9268e6a6b40f35a4380bb5b1973bb178`** before and after, and after every
planted rebuild was restored.

## What changed

| commit | what |
|---|---|
| `1891d215` | allocator: an optional `rom_windows` ceiling in game.toml; forge_gt sets 126 (A1-6) |
| `d56511ad` | `tools/fgt/rom0_check.py` rewritten to decode the image's opcodes; the TAD objects assembled with `-g`; `make rom0-check` also checks the `FGT_PROFILE` build; `FGT_ROM0_ALSO`; the tests (A1-1..A1-5, A1-7) |
| `567c02d2` | `tools/fgt/ab_trace.py`, the A/B tracer (A1-8); `fgt_sky.asm` comment (A1-9) |
| (this commit) | the TAD objects' `-g` as a target-specific `CA65 += -g`, so the recipe lines int3 also edits are left alone, and `$(FGT_TAD_DEFS)` on the profile build's `ca65` line (empty here); design.md §3 and the HANDOFF on what the gate sees and what it misses; this report; the paper cuts |

### How the gate reads the build now

The old checker took each symbol's referencing lines from the debug file and
classified the reference by the first word of that line's source text. A
macro's references are credited to the invocation line (`SM_SWITCH ...`, not
an instruction), an object without `-g` has no lines at all, and returns
were not looked at.

The new one decodes the instructions themselves:

1. **Every source line's byte spans** come from the debug file. A span that
   holds no smaller span is a leaf; a macro body's lines carry their own
   spans inside the invocation's, so an expansion's instructions are leaves.
2. **Instruction or data** is the leaf's line text: a 65816 mnemonic, or a
   directive (`.byte`, `.word`, `.asciiz`, ...). Not the span's type field —
   ld65 leaves `.byte` elements and `.asciiz` text untyped, so "untyped =
   instruction" decodes data as code (audit-1's byte checker hit one such
   `.word` row in `fgt_title_fx.inc`).
3. **The opcode byte** at each instruction leaf, read from the image through
   the segment's output offset, says what the instruction is; its span size
   must be a legal length for it (else the gate fails).
4. **Every ROM segment is decoded**, not only CODE / FARCODE: the TAD data
   object's `LoadAudioData` is code in `AUDIO_DATA0` (window 1), `jsl`'d from
   TAD in CODE.
5. **Coverage**: every byte of CODE, RODATA and FARCODE must be spanned by a
   line. Uncovered bytes fail the gate.

On the shipped build: 9,048 near, 1,997 far and 26 other instructions; one
DEAD site (the title copy of `fgsc_bar`, the same one audit-1 judged
unreachable), no finding.

## Per finding

| id | change | plant (real source unless noted) | old gate | new gate |
|---|---|---|---|---|
| **A1-1** HIGH | `jsr`/`jmp` classified by opcode at every instruction, wherever it came from; a reference recorded on a line is matched to the instructions inside that line's spans, so a macro's expansion is seen; findings name the invocation and the macro body | PA: `SM_SWITCH "TITLE", "MENU"` in `tick_far` (thunk emptied) | green | **RED** — `title.asm:128 (in a macro, engine/features/scene_mgr/scene_mgr.asm:86): ` `` `jsr` to ::sm_request crosses the bank line ($FE8C7F -> $80813D) `` |
| | | synthetic: `CALL_NEAR` macro (`jsr near_sub`) in FARCODE | — | **RED** (`macro-jsr`) |
| **A1-2** MEDIUM | `fgt_tad_wrapper.o` and `fgt_tad_data.o` assembled with `-g` (image byte-identical); imports resolved to their export (`exp=`); the byte rule needs no symbol anyway | P6: `jsr ::Tad_QueueSoundEffect` in `tick_far` | green | **RED** — `` `jsr` $E091 leaves FARCODE ($FE8C73 -> $FEE091; meant ::Tad_QueueSoundEffect?) `` and `` `jsr` to ::Tad_QueueSoundEffect crosses the bank line `` |
| | | synthetic: `jsr other_sub`, an import from a second object, with and without `-g` | — | **RED** both ways (without `-g` also the coverage failure) |
| **A1-3** MEDIUM | from every `jsr` / `jsl` target in reachable code, a walk (branches both ways, `jmp`/`jml` followed, calls stepped over) to the returns: `rts` under a `jsl` entry or `rtl` under a `jsr` entry fails | P5: `rts` at the end of `fgtx_arm_far` | green | **RED** — `fgt_fx.asm:94: ` `` `rts` ends a routine entered by `jsl` ($FE94D8 race::fgtx_arm_far, from fgt_fx.asm:52) `` |
| | | P8: `jsl ::fgtt_puts` (an `rts` routine, no thunk) in `tick_far` | green | **RED** — `fgt_text.asm:174: ` `` `rts` ends a routine entered by `jsl` ($80832B ::fgtt_puts, from title.asm:99) `` |
| | | synthetic: `rts` in a jsl body; `jsl` to an rts routine | — | **RED** (`rts-in-jsl`, `jsl-to-rts`) |
| **A1-4** LOW | data lines naming a far label: a 24-bit value is fine, a 16-bit one is a pointer (rule as before), and a byte table with neither the 16-bit value nor the bank byte is a split `.lobytes` / `.hibytes` table: fails. Cheap, so caught rather than documented | P4: `.lobytes tick_far - 1` / `.hibytes tick_far - 1` in CODE | green | **RED** — `title.asm:218/219: a split byte table (.lobytes / .hibytes) of a far label's address, title::tick_far` |
| **A1-5** LOW | DEAD is real reachability: from labels data tables name (the vectors, the scene tables), labels named by reachable lines or by lines with no instruction (equates, `.assert`), through every branch — unnamed labels included — jump, call and fall-through; then by routine (any reached instruction makes the routine live, and it is walked whole, so code behind `.byte`-encoded MVN in scene_mgr and fgt_stream's MVN stubs at a computed offset are live) | synthetic: an unreferenced routine after an `rts`, entered by `bcc :+` | (DEAD) | **RED** (`unnamed-reach`); the truly unreached one stays DEAD |
| **A1-6** LOW | game.toml `rom_windows = 126`; the allocator refuses a claim at or past the ceiling: `ROM asset space full: game.toml rom_windows = 126 gives ROM claims windows 1..125 (4096000 B); the claims total ... B, and '<claim>' (<feature>, N B, window 126) would land at window 126 or past it ...` | the real game with one more 32 KB global claim | ld65 link error | **refused** by the allocator; a 16 KB one still fits (the ~30 KB in window 125) |
| **A1-7** LOW | a code byte with no line info fails (names the segment, the count, the first address); the `FGT_PROFILE` build is linked into `build/fgt_profile/` and checked too | the real debug file with its `line` records stripped | green | **RED** — `CODE: 24857 of 24857 B have no line info ...`, same for FARCODE |
| | | synthetic: the second object assembled without `-g` | — | **RED** — `CODE: 1 of ... B have no line info` |
| unchecked builds | profile: checked (above); 390 B dearer, 7,457 B free here. `forge_gt_silent`: not on this branch (it lands with `claude/fgt-int3`) and needs the patched tad-compiler, which this machine does not have, so it was not built here. `FGT_ROM0_ALSO=<rom>` makes the gate compare another link's CODE / RODATA / FARCODE bytes with the checked build's (unit-tested both ways); on int3, `make forge_gt_silent rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`. A full check of it instead would need `--dbgfile` on its link and `-g` on `fgt_silent_tad_data.o` (its `LoadAudioData` is code) | — | — | — |
| **A1-8** LOW | `tools/fgt/ab_trace.py` (freeze / record / replay / compare / explain): audit-1's harness, committed. Smoke: a 700-frame replay of audit-1's recorded script on this build equals audit-1's trace of the same ROM on every frame (VRAM, CGRAM, OAM, work RAM: 0 differences); `compare` on audit-1's two full traces reproduces its §6.2 numbers (7 VRAM frames, 63 cells in boot 1). The modules run: below | — | — | — |
| **A1-9** doc | `fgt_sky.asm:102` "a jsr away" → "a jsl away" | — | — | — |
| P1, P2, P9 | (caught before; still caught) | P1 `jsr ::fgtt_puts` in `fgth_arm_far`; P2 `cmp a:title_code, x`; P9 `.addr .loword(tick_far)` | red | **RED** |
| P3 | ld65 refuses it first | `.word tick_far` in CODE | — | link fails: `Range error` |

(P7 of audit-1, the macro with the thunk's copy left in place, does not
assemble — a ca65 `.defined` quirk — so it is not a plant.)

The plants are committed: `tests/test_forge_gt_rom0.py::test_each_audit_plant_turns_the_gate_red`
(nine, real source: each one rebuilt, `make rom0-check` red with a finding
naming the expected file and rule, the file restored and compared byte for
byte; the module fixture rebuilds and asserts the ROM's md5 is back) and the
synthetic program (`test_the_gate_fires_on_every_planted_defect`, eleven
tags, plus the DEAD, bare-override, no-`-g` and stripped-debug-file cases).

### What the gate still does not see (in its docstring and design.md §3)

- a jump through a table read at run time from RAM, or the entries of a
  `jmp (abs,x)` / `jsr (abs,x)` table as entries of a kind (they are checked
  as pointers);
- an instruction encoded with `.byte` (data to the checker; the walk stops at
  it, the routine stays live);
- a DB-relative operand in `$80` code that names a far label through an
  equate (in FARCODE it is caught: every DB-relative operand ≥ `$8000` must
  land on a table in ROM0).

## Gate outputs

`make rom0-check` on the shipped tree:

```
rom0-check: ROM0 24857 of 32704 B used (CODE 24857, RODATA 0); 7847 B free, margin 512
rom0-check: FARCODE 5390 of 32768 B used; 27378 B free
rom0-check: decoded 9048 near / 1997 far / 26 other instructions from the image, 10930 reachable; 28 jsl entries checked for rtl
  DEAD engine/features/fgt_screen/fgt_screen.asm:317: DB-relative `lda` of far label title::fgsc_stat_tab: DB is 0, so this reads window 0 at $8223; use `f:` or keep the label in CODE  (unreachable: reported, not failed)
rom0-check: ok (1 unreachable site(s) noted)
rom0-check [FGT_PROFILE]: ROM0 25247 of 32704 B used (CODE 25247, RODATA 0); 7457 B free, margin 512
rom0-check [FGT_PROFILE]: FARCODE 5390 of 32768 B used; 27378 B free
rom0-check [FGT_PROFILE]: decoded 9210 near / 1997 far / 26 other instructions from the image, 11092 reachable; 28 jsl entries checked for rtl
  DEAD engine/features/fgt_screen/fgt_screen.asm:317: DB-relative `lda` of far label title::fgsc_stat_tab: DB is 0, so this reads window 0 at $8223; use `f:` or keep the label in CODE  (unreachable: reported, not failed)
rom0-check [FGT_PROFILE]: ok (1 unreachable site(s) noted)
```

Gates, each `make <gate>` on the final tree, one at a time, exit status:

| gate | exit | gate | exit |
|---|---|---|---|
| `cleanroom` | 0 | `rail-registered` | 0 |
| `time-check` | 0 | `forge_gt` | 0 (md5 `9268e6a6…`) |
| `map-check` | 0 | `rom-unbacked` | 0 |
| `register` | 0 | `rom0-check` | 0 (above) |
| `toy` | 0 | `width-check` | 0 |
| `toy-bad` | 0 (refused, as designed) | | |

Not run: `make gates` whole (it ends in `make test`, the suite) and
`make measure`. Nothing in this change touches another rail's build.

## Tests

One process at a time, `python -m pytest tests/<m> -q -p no:cacheprovider`.
The final run is on the final tree (with the TAD objects deleted and rebuilt
first, so the Makefile's target-specific `-g` was the one in use):

```
tests/test_forge_gt_rom0.py .....................                        [ 31%]
tests/test_allocator.py .............................................    [100%]

============================= 66 passed in 42.16s ==============================
```

ROM md5 before that run and after it (the plants restored, the ROM rebuilt):
`9268e6a6b40f35a4380bb5b1973bb178` both times.

The ten `test_forge_gt_*` modules are the record A1-8 asked for. Most of them
were run earlier, against commit `567c02d2`. That was the same ROM md5,
before only the Makefile's `-g` was rewritten as a target-specific flag and
the docs were added. Summary lines, verbatim:

| module | summary |
|---|---|
| `test_forge_gt_rom0.py` | `============================= 21 passed in 32.63s ==============================` |
| `test_allocator.py` | `============================== 45 passed in 0.54s ==============================` |
| `test_forge_gt_intro.py` | `======================== 19 passed in 146.20s (0:02:26) ========================` |
| `test_forge_gt_frontend.py` | `======================== 41 passed in 491.64s (0:08:11) ========================` |
| `test_forge_gt_audio.py` | `======================== 7 passed in 184.76s (0:03:04) =========================` |
| `test_forge_gt_lines.py` | `======================= 15 passed in 1778.96s (0:29:38) ========================` |
| `test_forge_gt_race_rules.py` | `======================= 22 passed in 1458.96s (0:24:18) ========================` |
| `test_forge_gt_race_view.py` | `======================== 26 passed in 542.66s (0:09:02) ========================` |
| `test_forge_gt_region.py` | `======================== 11 passed in 619.69s (0:10:19) ========================` |
| `test_forge_gt_round4.py` | **not finished**: stopped by PID partway through, on the owner's instruction to run only targeted tests |
| `test_forge_gt_tuning.py` | **not run** (same instruction) |

These behaviour modules cannot see this change: the game code and the ROM
bytes did not change. They are recorded so the sprint's "the modules pass"
claim has a list behind it. The implementer's own list of "the 10 modules"
is not in any commit, so it cannot be recovered. The two that were not
finished or not run here are the ones to run if the integration branch
wants all ten at once.

## Merge notes for `claude/fgt-int3`

- `Makefile`: the TAD objects get `-g` from a target-specific
  `CA65 += -g`, so int3's edit of the `fgt_tad_wrapper.o` recipe
  (`$(FGT_TAD_DEFS)`) does not conflict. The profile rule already carries
  `$(FGT_TAD_DEFS)`, as the shipping `ca65` line does on int3.
- A tree with TAD objects built before this change fails the gate with "no
  line info" until they are rebuilt (`rm build/fgt_tad_*.o`): the Makefile is
  not a prerequisite of the objects.
- design.md / HANDOFF: the edited paragraphs are textually the same on int3.
