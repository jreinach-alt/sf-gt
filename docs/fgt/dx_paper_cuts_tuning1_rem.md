# SUPERFORGE GT — tuning phase 1 remediation: paper cuts

Tags as `docs/dx_paper_cuts.md`: the feeling (clunky / easy / surprise) and
the cost (HIGH ≥ 1 h or misled; MEDIUM 15–60 min; LOW < 15 min).

## Tuning phase 1 remediation-1 (2026-11-15)

- **easy / HIGH (a saving) — a lap is a function of the five levels alone, so
  the race's car record can be poked.** The driving model reads nothing of a
  car but the rows its levels select (`fgtr_stats`: VMAX, ACCROW, GRIPROW,
  AISPD, BRAKE, STEERROW). Writing those six words for car 0 at the green
  gives any level vector without a catalogue change or a rebuild — checked
  first (a PICO with a HALCYON C's rows lapped SUNSET BAY in exactly the
  HALCYON's 47.75 s) and at the end (the catalogue-made maxed cars on the
  final ROM lap to the hundredth what the poked levels did). It turned the
  calibration into "measure candidate levels, then write the catalogue that
  makes them" instead of a rebuild per guess. Worth a flag on
  `field_sweep.py` (`--levels a/t/g/b/h`) the next time balance is tuned.
- **surprise / HIGH — BRK and HND are next to invisible in the sweep
  driver's lap.** +2 BRK or +2 HND moved a HALCYON-level car's SUNSET BAY lap
  by 0.00–0.03 s (PINE RIDGE: noise either way, the driver goes off the road
  differently); TOP is 2–5 % a level, GRIP 0.4–1.3 %, ACC ~0.25 %. Any lap
  "overlap" built on stat totals (phase 1's) is mostly measuring TOP. The
  remediation calibrates on TOP and GRIP and says so; a player who brakes
  late will feel BRK, this driver does not.
- **clunky / MEDIUM — one emulator at a time makes the calibration slow.**
  Each solo lap measurement is ~1.5–2.5 min (a standing lap and a flying
  one; PINE RIDGE's are 70 s laps); four circuits × eight cars is an hour per
  candidate. Cutting the race at the first flying lap (identical to the
  later ones to ±0.01 s) halved it. The suites, the impact table and the
  plants then queue behind it: most of this sprint's wall clock was the
  single emulator lane.
- **surprise / MEDIUM — the owner's factory-spec clarification arrived after
  a per-car "factory-fitted parts" mechanism was scaffolded.** The brief's
  "S cars come finished from the factory with the race kit fitted" read
  naturally as parts marked fitted; the owner meant only the stock levels.
  The scaffolding (a factory mask in the ceiling records, a WRAM word, a
  FACTORY FITTED shop line, a test) was removed before any car used it; the
  per-car lever became a ceiling TRIM that never falls inside a part's line.
  Lesson for briefs: say "expressed only by base stats" when that is meant.
- **surprise / LOW — a scratch DP word is clobbered by a helper three calls
  down.** `shop_tag` kept the "dimmed" flag in `US_MT1` across
  `shop_rec_y`, which now goes through the class lookup →
  `mn_cur_model` → `mn_slot_x`, which uses `US_MT1` as its own scratch. The
  greyed part's picture came out lit; the shop test caught it on the first
  greyed row. The flag lives on the stack now. `US_MT0..2` are "scratch for
  the routine you are in", not across a `jsr`.
- **clunky / LOW — `blob_order.py --write` before the build writes the old
  allocation.** Growing a ROM claim (`fgt_badges` 3,072 → 4,096 B) needs the
  allocator to run first: `make forge_gt` (fails on the drifted address),
  then `blob_order.py --write`, then `make forge_gt` again.
- **clunky / LOW — editing a queued shell script in place does not change
  the running copy.** `sed -i` replaces the file; a `bash` already waiting in
  a loop inside the old one keeps reading the old inode. Kill it by PID and
  start the new one.
- **easy / LOW — the console's ROM can be patched in memory for a test.**
  `Machine.write_bytes(MemoryType.SnesPrgRom, …)` works on the lockstep
  core; the shop's NO GAIN guard (unreachable with the catalogue's
  ceilings) is tested by holding two of the PICO's ceilings at stock in the
  ROM table found by its bytes.
- **clunky / LOW — the `superforge` MCP server was not connected** this
  session (as in phase 1); the emulator was driven through
  `vendor/machine.py`.
