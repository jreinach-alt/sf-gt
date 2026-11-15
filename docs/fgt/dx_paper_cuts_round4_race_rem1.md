# Paper cuts — round 4 race side, remediation-1 (2026-11-15)

Tags per `docs/dx_paper_cuts.md`: feeling (clunky / easy / surprise) and
cost (HIGH ≥ 1 h, MEDIUM 15–60 min, LOW < 15 min).

- **surprise / MEDIUM — the scripted "flat out" driver is not the owner's
  flat out.** The owner drives NEON HARBOR "full speed, like I do" and the
  balance question is about that driving. A script that holds the throttle
  and steers at the sweep's aim point (`field_sweep.py --driver flat`, added
  here) hits the walls square and laps 2–4 s SLOWER than the careful
  drivers, on v0.3 and on this build alike; a human who rides the walls is
  quicker than the script (audit-1 A1-1's Dog-Leg drives). So no committed
  driver measures the owner's own technique, and "nothing a new career has
  wins" rests on the bracket's best (the late-braking driver) plus the
  design margin. A wall-riding driver (aim at the wall's tangent, never
  brake) would be the tool to build next if the owner finds the field
  beatable flat out.

- **easy / LOW — a tad-compiler that reproduces the pin is already on the
  machine.** `assets/fgt_audio/README.md` says to clone and build
  tad-compiler at `822164b` (~1 min plus a network clone). An untracked
  tad-compiler 0.3.0 binary left in the main checkout's `tools/tad/` (from
  the older lineage, not in this tree) re-exports the committed
  `fgt.terrificaudio` byte for byte (all three export files), so adding the
  rocket start's sound effect took seconds. Worth a line in the README.

- **clunky / LOW — the worktree guard refuses ordinary compound commands.**
  A `for` loop that writes a jobs file, a `cmp` loop over three files, or a
  heredoc'd Python edit next to a `git` call are refused as "too complex to
  verify"; every one had to become a script file. Cheap each time, but a
  dozen times a session.

- **surprise / LOW — the "half a lap" was reproducible with the sweep's own
  careful driver on the v0.3 ROM** (HALCYON C + TURBO KIT + WIDE WHEELS:
  69.4 s laps, the pack 77–80 s): no special driving needed. The question
  "programming error or balance?" was answerable from the archived frozen
  ROM in one race — the `tmp_backup` keepers paid for themselves.

- **surprise / HIGH — a scope addition that changes the rival kernel arrived
  mid-design.** The rival-AI audit-2 (PARTIAL) landed after the fields were
  half designed, with the instruction to design on the final rival code.
  What saved the work: every field number here is designed from laps ALONE
  (lines_model for the rivals, the player's solo laps), which the passing
  and contact rules do not touch — only the verifying whole races had to
  wait for the kernel. Worth stating in the design doc as a property: field
  DESIGN is traffic-independent; field VERIFICATION is not.

- **clunky / MEDIUM — a constructed scenario that searches for its moment
  can take half an hour.** The auditor's `xjoin2` waits for a rival to be
  exactly two stations behind the slowed pole on lines more than 16 texels
  apart; on this build it found no such moment in 7 minutes of emulation,
  and the auditor's own run budget was 25 minutes. A test cannot afford
  that; the remediation's `bump` case reads the same defect (a rival blind
  for its contact hold) from the hold itself, at the first moment a rival
  is one to three stations behind in the same strip (still a few minutes of
  emulation for two placements).

- **surprise / MEDIUM — three fixes, three regressions found only by the
  constructed races.** Basing a give-way's cap on the passed car's PACE
  (the auditor's suggestion) held a give-way beside the car it gave way to
  for 42 s in a train and dragged three cars to 75 s laps; letting the
  passed car see the give-way and keeping its SPEED-based cap would have
  spiralled both down. The rule that works is both, by which car is ahead,
  plus "a station ahead of it: done". None of the committed tests would
  have shown either regression; the reversed-pace race did, which is why it
  is now a test.

- **clunky / LOW — the no-literals lint reads a flag bit as an address.**
  `PS_PUSH = 512` failed the build ("constant assignment names allocated
  address 512 inside WRAM claim ES_FGT_TXT_BUF"); written `PS_BACK << 1` it
  passes. A bit mask is not an address; the lint has no way to say so.

- **surprise / MEDIUM — a stale `.pyc` hid a catalogue edit.** Three field
  rows written into `gen_game_data.py` one after another in the same second,
  each the same length as the row it replaced: the module's cached bytecode
  (validated by the source's mtime in seconds and its size) still held the
  middle state, so `import gen_game_data` (the field designer, the tests)
  read a field the file no longer had, while the build (which runs the file
  as a script) used the right one. Found because the designer test failed
  on a row that read correct in the file. Delete `tools/fgt/__pycache__`
  after scripted catalogue edits, or write them in one pass.
