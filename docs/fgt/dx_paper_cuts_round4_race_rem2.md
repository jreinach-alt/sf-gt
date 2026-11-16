# SUPERFORGE GT — round 4's race side, remediation-2: paper cuts

## Round-4 race remediation-2 (2026-11-15)

- **surprise / HIGH — a predicate that could never be true.** `fgtl_pnear`
  ("is the player's car within 64 texels of this follower?") ended
  `cmp #(NEAR * 2) / bcs @far / rts ; (C set: near)` — but a `cmp` that
  falls through below the bound leaves C CLEAR, so the routine answered
  "far" every time. Since the baked-lines rollout (`995b67a6`) the design's
  "no pass or merge begins with the player within 64 texels" was never in
  force, and nothing noticed: the tests read rival-rival contact, and the
  rivals' contact with the player was printed, not asserted. Found here
  only because a copy of the routine (`fgtl_pbox`) visibly did not stop a
  lift with the player 10 texels away. Lesson: a `cmp`-then-`rts` carry
  answer needs an explicit `sec`/`clc` on every path, and a rule that is
  "never violated" in every measurement deserves one run where it should
  fire. (Fixed; the routine is gone — the player is now a car in the
  strip tests, `fgtl_pstrip`.)
- **clunky / MEDIUM — the raw order at a race's end lies.** The swap
  construction's `final_order` is the last raw sample of the order along
  the lap; by then some rivals have taken their flag and others not, and a
  pair can read "behind" that was "ahead" for minutes (it cost a wrong
  diagnosis of "car 5 stuck at the start"). `fgt_lines_cases.py swap` now
  also returns `held_order` (the last order held two seconds), `behind`
  from held orders, and `green`; the new tests read those.
- **clunky / MEDIUM — Python readers are tied to the car block's size.**
  `play.FIELDS` names the car fields by position, so after adding four
  fields (64 → 68) every helper (`fgt_lines_cases.py`, the auditor's
  scripts) mis-reads an older frozen build. "Before" numbers for the new
  constructions on the pre-remediation ROM could not be taken with the new
  case runner without checking out the old `play.py` beside it; the
  record quotes the auditor's numbers as "before" and uses the fault plants
  for the falsification instead.
- **easy / LOW — `no_literals` reads `#($0F | FL_BACK)` as an address.** The
  allocator's literal check flagged two immediates in parentheses (and
  `#(… + 2 * 4096)`, "inside VRAM claim … $1000") as raw address operands.
  Named equates (`FL_PBMASK`, `FL_PBACK`, `FGT_LN_SF_ONE`) pass; the check
  could learn that `#` is an immediate.
- **easy / LOW — trace every frame by accident.** A scratch tracer's
  `FGT_TRACE` changed meaning mid-session (a flag → a sampling period);
  jobs queued before the change ran with the old meaning. Scratch-only; a
  versioned job file per build avoided a repeat.
- **process / LOW — scope change mid-sprint.** The orchestrator dropped the
  field-balance items (N1, N5, N7) for the coming tuning redesign while
  the NEON HARBOR lap measurements were running; no field data had been
  changed, so nothing needed reverting. The wall-riding drivers' lap scan
  (GLACIER X4 + INTERCOOLER + RACE CAMS, corner shares 1.08–1.20) was kept
  and recorded in `field_sweep.py` for the redesign.
- **surprise / HIGH — "like any other car" fought an older rule.** Treating
  a player level beside a rival as two rivals level on converging lines
  (drop to three quarters of its speed) is what the kernel does between
  rivals — and it turned the knock test red (the owner's "a car knocked off
  course needs to continue to accelerate"): a knocked rival slowed under
  its pace beside the player and stayed off its line. Caught only by the
  full lines module (an hour), after the passing constructions had all
  passed. The fix (hold the rejoin, no speed cap) cost a third full
  verification round. Lesson: when a rule is generalised to a new actor,
  list the existing tests whose scenario contains that actor before
  running only the new constructions.
- **clunky / HIGH — the frame budget moved by three lines and nothing said
  so until the whole-race scan.** The player-relative look (`fgtl_prel`,
  four byte multiplies) on every rival turn took ROOKIE CUP 3's pack start
  on PAL from 290 to 298 of 312 (95.5 %). No quick check exists between
  "builds" and "28 whole-race scans": a 10-second `frame_scan.py --seconds
  8` of the binding start (the pack driver, PAL) was enough to see it and
  to bisect it (variants without each new routine: `fgtl_pway` was 4 lines
  of it). Worth a `make fgt-budget-quick` target.
- **clunky / MEDIUM — a job runner that remembers tags.** The scratch
  scheduler skips any tag it has run before in its life; a plant job
  re-queued under a tag used in an earlier round was silently skipped, and
  its log was the earlier round's (an old ROM's md5 in it gave it away).
  Version every tag per build.
- **clunky / MEDIUM — plant trees go stale.** A `git archive` plant tree
  copies the committed tests; a test fixed after the commit and before the
  plant ran made one plant go red on the wrong assertion. Commit, then
  archive, then plant — or copy the test files in and say so.
- **process / LOW — the machine was shared.** Other agents' suites ran
  alongside (load 7–15 on 8 cores): this sprint's emulator runs took about
  1.3× their usual time. The cap of four held for this sprint's processes.
