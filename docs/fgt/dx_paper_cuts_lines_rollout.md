# SUPERFORGE GT — paper cuts: the baked-lines rollout (all six circuits)

Branch `claude/fgt-baked-lines`, after the spike (`0591f2ce`). Tags as
`docs/dx_paper_cuts.md`: clunky / easy / surprise × HIGH / MEDIUM / LOW.

## The rollout (2026-11-13)

- **surprise, HIGH — the allocator's "ROM free" is not the cartridge's.**
  `build/fgt/allocation_report.txt`'s `ROM used/capacity` counts only the
  windows the packer has MATERIALISED (it grows the list as claims need
  windows); `vendor/rom/lorom_4m.cfg` links windows 1–125, and on the
  spike's build windows 123–125 were empty and linkable (96 KB) — checked
  byte for byte in the image. The spike reported "4.4 KB of the ROM left"
  from the report's line, and the owner's ROM decision ("option 1, let's
  try to pack this in") was made on that number; the real free space was
  ~100 KB. Fix: the report (or `blob_order.py`) should print the free space
  against the linker's window count, not the materialised one. Until then:
  `python3` over the report's placements plus the cfg's window count (this
  rollout's `holes.py`, scratch).
- **clunky, LOW — `no_literals` reads a small immediate as an address.**
  `and #2047` / `adc #512` in fgtl_lines.asm (fgt_sin byte offsets) were
  refused as "an allocated address (WRAM claim ES_FGT_TXT_BUF)". The tree's
  idiom is an expression (`#((1 << 11) - 1)`, `#(1 << 9)`), as fgtr_unit
  writes it; nothing says so where the refusal is printed.
- **clunky, LOW — `.repeat SYMBOL` inside a scene's `.scope` needs `::`.** A
  generated equate used as a `.repeat` count inside the race scope is
  "Constant expression expected" unless written `::FGT_N_TRACKS` (the
  spike already did this for `FGT_CATCH_NEAR_SHIFT`; easy to miss again).
- **surprise, MEDIUM — a test aid that silently stops doing anything.**
  `tests/fgt_drive.py rivals_away` moved each rival's CF_X half a world and
  zeroed its speed. A follower's position is worked out from its station
  every tick, so the move is undone on the next tick and a rival sits on
  the grid in the player's way; nothing failed to say so. Rewritten to move
  the follower's line point (CF_QX, the way to the next station zeroed) and
  zero its pace (CF_TGT / CF_TGTE). Any tool that pokes a rival's position
  needs the same (`field_sweep.py park_rivals`).
- **surprise, LOW — DP scratch spent by a callee in a setup loop.**
  `fgtl_arm` kept the grid table's base in `RC_T` across `fgtl_station`,
  which spends `RC_T` (the pace's scratch): cars 2–5 read their slots from
  garbage. Caught at once by the first boot (stations of 49980). The race's
  direct page has no spare word; recompute per iteration.
- **surprise, MEDIUM — the test a fixture holds can be the wrong car.** The
  knock test put the player beside rival 3; with the redesigned fields rival
  3 is a quicker car (on the MIDDLE line) the stock car cannot stay beside in
  GRAND CIRCUIT's R 200 bend, and the test read "the player never moved the
  rival" — a fixture, not a kernel, failing. The knock is now on rival 1 (the
  field's slowest, the car a player catches). A test that picks a rival by
  index silently changes subject whenever a field is redesigned.
- **clunky, MEDIUM — the catalogue's rules live only in a test.** "At least
  three different cars or tunes and four different drivers in a field"
  (`test_fgt_tools.py::test_the_catalogue_is_playable`) was not in the field
  designer; five designed fields broke it and a forty-minute verification
  round had to be thrown away. `field_design.py --design` now enforces it.
- **surprise, HIGH — the bracket's "better" drivers are better by fractions
  of a per cent, and traffic eats it.** Clean laps (`field_sweep.py --solo`):
  the best of `late` / `late3` / `brake` is 0.15–3 % quicker than the sweep's
  driver, and on STREET CUP 3 none is quicker at all. In a race from the back
  of the grid the order of the three and the sweep's driver changes with the
  traffic (WORLD GP 2: `brake` 0.7 s ahead of the sweep's driver with one
  field, 0.3 s behind with the next). The leader has to sit in a window of a
  second or less between them; deterministic, so exact, but brittle to any
  change of field or kernel. A bracket driver meaningfully better than the
  sweep's (a real racing line, not a corner share) would make the design
  robust.
- **clunky, LOW — a long foreground wait becomes a background task.** Any
  shell call past 180 s is moved to the background; polling a long queue
  needs a background waiter and its notification, not a foreground loop.
- **surprise, HIGH — three start-maneuver deadlocks, each found only by a
  test on a circuit the earlier fix was not tried on.** (1) SUNSET BAY: a
  quicker car on its lane, level with a slower one on its target strip and
  both held in a train by a third, never got ahead — it now gives way after
  FGT_LN_HOLD stations. (2) PINE RIDGE: three cars each giving way to the
  next while the third followed the first slowed one another to the crawl
  floor — a merge's yield is now under the other car's PACE, not its speed.
  (3) NEON HARBOR: a car finishing its merge (a maneuver: the follow rules
  were not looked at) ran into the back of a slower car on its new strip,
  then began a pass from a station behind it — a car mid-maneuver now
  follows on its turn, and a pass needs two stations' room. Every rule of
  the kind "a car does X until Y" needs the case where Y never comes; the
  six-circuit start test is what found all three.
- **surprise, HIGH — a deadlock fix that quietly reorders the field.** The
  first fix for the start's train deadlock had the QUICKER car give way
  after FGT_LN_HOLD stations. The start test passed (nobody stuck, nobody
  touching), but the next verification round's parked runs showed five
  fields with a quicker rival a lap behind a slower one (lap times equal to
  the hundredth): with a field's pace gaps of 1.5–3 % a rival almost never
  passes another (FGT_LN_PASS_DV is 1/16 texel a tick, ~1.5 % at racing
  speed, and a pass must complete inside a 640-texel window), so whoever
  leaves the start ahead stays ahead. Now the slower car gives way. The test
  that catches it is the grid-order test's PARKED laps, not the start test:
  a rule that resolves a deadlock needs its outcome (who ends up ahead)
  checked, not only that the deadlock is gone.
- **surprise, MEDIUM — restoring a planted file with its old mtime leaves
  the plant in the build.** The fault-plant script copied the backup back
  with `shutil.copy2`, which keeps the backup's (older) modification time,
  so `make` saw the generated blob newer than its restored source and kept
  the PLANTED bake in every later build of the run; the "restored" ROM's md5
  drifted from the clean one plant by plant. Caught by comparing the md5s
  the script prints; the whole plant run was repeated with the restored
  file touched. A plant harness must assert restored-md5 == before-md5.
- **surprise, MEDIUM — keeping the order exposed a pass that never ends.**
  Once the start kept the grid's order, ROOKIE CUP 1's back car (1 % quicker
  on the straights than the car ahead, much slower in the bends) caught it
  while it was following a third car, took that as "quicker" (the pass
  rule compared its PACE with the other car's SPEED) and sat half a lap on
  the INSIDE line beside it — the lines-by-pace test failed on the next
  full suite. Comparing pace with the other car's pace where IT is did the
  same at the next bend (the car ahead brakes first). The rule now compares
  this car's pace with the other car's at the SAME place (`fgtl_here`: this
  car's line and cell, that car's share and top speed, a multiply). Each kernel fix in
  this rollout moved a failure to a test that had not been run against it:
  run the whole race_rules module (45 minutes) after every kernel change,
  not only the test the change was for.
- **surprise, LOW — a test's tolerance written against the old pace
  profile.** The catch-up test allowed a rival 12 units over its eased pace;
  a baked line's pace steps down at a cell's edge and the follower comes
  down at FGT_LN_DECEL (26) a tick, two ticks over. The test now allows the
  kernel's own rate (read from the source), a tick's lag, nothing else.
- **surprise, MEDIUM — two plants went green on the final build.** (1) The
  catch-up test checked only that a rival is never OVER its eased pace, so
  easing it four times harder passed; it now also checks the kernel's target
  (CF_TGTE) is the line's pace eased by its band's own rate, and the plant
  is red. (2) Narrowing the "same strip" width (FGT_LN_SEP, 14 → 2 texels)
  left the passing test green on the final kernel (it was red on an earlier
  one): in GRAND FINAL's slowed-pole scenario no two cars on neighbouring
  lines meet. The pass test's plant is now "no passes at all"
  (FGT_LN_PASS_DV huge: red, "only 0 passes"); nothing pins FGT_LN_SEP by
  itself — a contact-free start test on six circuits covers it in part.
