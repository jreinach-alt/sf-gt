# SUPERFORGE GT — int17 (int16 audit-1's findings; each MAX level a fresh climb): audit-2

This is the independent validation of the remediation (CLAUDE.md "Audit
Protocol", step 4). It covers `claude/fgt-int17` at `178383bb`, the int17
commits plus int17b, checked out detached. The yardstick is int16 audit-1
(`docs/audit/forge_gt-int16-audit-1.md`, findings A1-1 … A1-5) and the
owner's decision on A1-1 (option B), quoted here:

> "Option B is what I'm looking for ... Why wouldn't we just keep track of
> what max level we've unlocked?"

That means:

- Each MAX level is a fresh climb from ROOKIE CUP 1, where only a win opens
  the next event.
- NORMAL and HARD share the old progress (`SV_PROG`).
- A MAX level already won keeps every event open.
- The run lives in one byte, `SV_MRUN` (byte 67): the low nibble is the
  newest event open, the high nibble is the level.

The remediation's own record is `docs/fgt/HANDOFF.md` §3 "int17" and
"int17b".

**Out of scope:** shortcuts, fields, gearing balance, and anything already
accepted.

**Method.** This audit is research only: no game, tool or test file was
changed.

- Every number below was measured by this audit on the Mesen2 lockstep core.
  At most four emulator / pytest processes ran at once, each with its own
  `SF_MESEN_HOME`, under this worktree's config (`-c /dev/null --rootdir .`).
- The probes are this audit's own (`<scratch>/probes/climb.py`, not
  committed). They reuse only the pad-driving aids (`play.Career`:
  `boot_to_home`, `poke_career`, `enter_event`, `home_pick`, `pass_intro`)
  and the `fgt_drive.Session` readers (VRAM text and palette field,
  cartridge RAM, `Machine.writes`).
- None of the remediation's test aids were used: not `set_level`,
  `finish_as`, `events_open` or `open_to`.
- Places come from the race's own ranking. N rivals' lap counts are put past
  the race's, one a frame, and then the player's. `US_DONE` is never
  written.
- Levels are stepped on OPTIONS with the pad.

**The tracked ROM.** No `.sfc` is tracked in git on this lineage, so the
deliverable in `<resume>/builds/` is the tracked binary. My rebuild at
`178383bb` is byte-identical to it (§1), so every probe ran on exactly that
image.

**Verdict: REMEDIATION VERIFIED.** All five findings are closed, with no
regression. Three LOW notes need no action (§5).

## 1. Build and gates

`make forge_gt forge_gt_silent FGT_TAD_COMPILER=<tad-sf>/tad-compiler` at
`178383bb` took 26.2 s:

| ROM | md5 | expected | |
|---|---|---|---|
| `build/forge_gt.sfc` | `5c70c125f0580bd751d62f2cba43a5f1` | `<resume>/builds/superforge_gt_int17b_5c70c125.sfc` | ✓ identical |
| `build/forge_gt_silent.sfc` | `b72168267f3a54423f2404a8f3841169` | `…_int17b_silent_b7216826.sfc` | ✓ identical |

All six gates exit 0. The tree is clean afterwards, and both md5s are
unchanged:

- **`rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`:**
  - ROM0 has 1,465 B free (1,075 B on the profiling build).
  - FARCODE has 20,017 B free.
  - It is ok, with 1 unreachable site noted (`fgt_screen.asm:327`, DEAD,
    pre-existing).
  - This matches HANDOFF int17b.
- **`cleanroom`:** clean.
- **`width-check`:** 0 findings across 295 files. 566 contracts were
  declared, and 2,900 cross-file call-site widths were compared.
- **`tick-check`:** 0 NEW.
- **`time-check`:** 0 NEW.
- **`map-check`:** 0 NEW, from 1,758 accessor sites.

## 2. Re-runs (summary lines verbatim)

The four modules ran in parallel, four processes in all:

```
tests/test_forge_gt_max_modes.py: 23 passed in 401.55s (0:06:41)
tests/test_forge_gt_ending.py: 14 passed in 464.95s (0:07:44)
tests/test_forge_gt_frontend.py: 42 passed in 408.05s (0:06:48)
tests/test_forge_gt_gearing.py: 12 passed in 154.06s (0:02:34)
```

The counts match HANDOFF int17b: 23 / 14 / 42, plus int17's gearing 12.

## 3. Per finding

### A1-1 (MEDIUM, owner decision B): each MAX level a fresh climb — **REMEDIATION VERIFIED**

**Code review.** The diff is `fgt_level.asm`, `menu.asm` and `forge_gt.inc`.

- **Byte 67.**
  - `SV_MRUN = 67` was spare in int16 and lies inside the checksum (bytes
    4..71).
  - `.assert FGT_N_EVENTS <= 16 && FGT_LV_N <= 16` guards the nibble pack.
  - It has three writers: `fgt_prog_set_far` (RESULTS, on a MAX level),
    `fgt_run_norm_far` (load and RESULTS) and nothing else. The grep of
    `SV_PROG` / `SV_MRUN` over `game/` and `engine/` finds no other site.
  - DEBUG's `mn_open` still writes `SV_PROG` only, in work RAM.
- **`fgt_prog_far`** decides how far the career has climbed at its level:
  - DEBUG has every event open.
  - NORMAL and HARD read `SV_PROG`.
  - On MAX level L, the code compares `SV_CHAMP` with L. If the mark is above
    L, L has been won and every event is open. If the mark equals L, the code
    reads the run. If the run's high nibble is not L, the result is 0
    (ROOKIE CUP 1 alone). Otherwise it is the low nibble, held to 11.
  - The mark below L cannot happen: `fgt_level_far` holds the level to
    `fgt_level_top_far` = max(HARD, mark), capped at MAX 9X. That path also
    falls to "read the run", which is safe.
  - The stack is balanced on every path (A16 `pha` / `pla`). `X` and `Y` are
    untouched, which matters to the three menu callers that hold `X`.
- **Callers.** EVENTS' item dimming, the detail strip's LOCKED / A: RACE,
  EVENTS' A, and RESULTS' "opens the next" all read `fgt_prog_far`. There is
  one rule and four readers.
- **RESULTS.** `fgt_prog_set_far` is reached only when the race was the
  newest event and below the GRAND FINAL. On a won level that never happens,
  since its progress reads 11.
  - `fgen_win_far` raises the mark.
  - `fgt_run_norm_far` then rewrites the run to the new top level at
    ROOKIE CUP 1.
  - `fgsv_save` writes the block.
- **Load.** `fgt_level_clamp_far` calls `fgt_run_norm_far`, which writes work
  RAM only.

**On the tracked ROM** (probe `climb`, two power cycles). Each step lists
what was read:

| # | Step | | Read |
|---|---|---|---|
| 1 | HARD career, calendar open (`SV_PROG` 11, mark 0), level set to HARD on OPTIONS; GRAND FINAL won (1st by ranking) | ✓ | RESULTS: mark 2, `SV_MRUN` **$20**, `SV_PROG` 11, battery = WRAM; the ending played (skipped with START) and returned to HOME |
| 2 | OPTIONS → MAX; EVENTS | ✓ | Detail strip (VRAM row 26), cursor on each event: **A: RACE for ROOKIE CUP 1 only**, LOCKED × 11. List palette (VRAM): ROOKIE CUP 1 not dim, the other 11 dim, consistent at every cursor position |
| 3 | A on ROOKIE CUP 2 (locked) | ✓ | Page stays EVENTS, scene menu; **0 cartridge-RAM writes**; 0 WRAM writes to `SV_PROG` / `SV_MRUN` |
| 4 | MAX, ROOKIE CUP 1, **2nd** | ✓ | No NEXT EVENT UNLOCKED line; `SV_MRUN` $20, `SV_PROG` 11; battery = WRAM |
| 5 | MAX, ROOKIE CUP 1, **1st** | ✓ | NEXT EVENT UNLOCKED; `SV_MRUN` **$21**; `SV_PROG` 11; battery = WRAM |
| 6 | MAX, ROOKIE CUP 1, 1st again (not the newest event) | ✓ | No line; `SV_MRUN` stays $21 |
| 7 | EVENTS on MAX | ✓ | Open `[RC1, RC2]`, the rest LOCKED and dim |
| 8 | **Power cycle** (battery kept) | ✓ | `SV_MRUN` $21 in WRAM and battery; `US_LEVEL` MAX; EVENTS `[RC1, RC2]` |
| 9 | The run's GRAND FINAL open (`SV_MRUN` $2B in WRAM: the state 11 wins produce), GRAND FINAL won at MAX | ✓ | RESULTS: mark **3**, `SV_MRUN` **$30**, `SV_PROG` 11, battery = WRAM; the ending played |
| 10 | EVENTS on MAX (now won) | ✓ | All 12 open |
| 11 | OPTIONS → MAX 2X; EVENTS; A on STREET CUP 1 | ✓ | ROOKIE CUP 1 only; A refused, 0 battery writes |
| 12 | MAX 2X, ROOKIE CUP 1, 1st | ✓ | Line shown; `SV_MRUN` **$31** |
| 13 | **Mid-climb level switch:** MAX 2X → HARD (all 12 open; STREET CUP 2 raced, 2nd) → MAX (all 12) → MAX 2X | ✓ | On HARD: `SV_MRUN` $31 kept, `SV_PROG` 11. Back on MAX 2X: `SV_MRUN` $31, EVENTS `[RC1, RC2]` |
| 14 | Power cycle again | ✓ | `SV_MRUN` $31, level MAX 2X, mark 3, `SV_PROG` 11, EVENTS `[RC1, RC2]` |
| 15 | **HARD's `SV_PROG` untouched throughout** | ✓ | The memory system's write counter of `US_SAV + SV_PROG` in work RAM: **0 writes** from the first race to the last of power-on 1 (5 races, 2 endings), and 0 from the load to the end of power-on 2 (3 races, an ending, five level changes). The value is 11 at every read |

Step 9 is the one poke in the climb. It hand-sets the run's newest event to
the GRAND FINAL rather than winning 11 events. That is a state the game
reaches: steps 5 and 12 show a win stepping the nibble by one.

**A run byte that names another level** (probe `foreign`). Each career was
made in work RAM and saved by the game's own HOME SAVE, so the checksum is
the game's. Then came a power cycle with the write counters armed after
power-on:

| Battery `SV_MRUN` | Career (mark / level) | WRAM after load | EVENTS at the level | Battery writes on load |
|---|---|---|---|---|
| $25 (MAX's run) | 3 / MAX 2X | $30 | **ROOKIE CUP 1 only** | 0, bytes unchanged |
| $45 (MAX 3X's run, above the top) | 3 / MAX 2X | $30 | **ROOKIE CUP 1 only** | 0 |
| $35 (its own) | 3 / MAX 2X | $35 | 6 open | 0 |
| $3E (its own, nibble 14) | 3 / MAX 2X | $3B | 12 open (held to the GRAND FINAL) | 0 |
| $25 | 1 / HARD (no MAX open) | $00 | 12 (HARD's `SV_PROG`) | 0 |

**An int16-format career** (probe `int16`). It was not poked in the int17
ROM:

1. The int16 source (`c604f633`) was exported and built. Its md5 was
   `cf521a19a0289905bcb76bb9ee3eba5f`, the int16 deliverable.
2. The int16 ROM's own HOME SAVE saved a career with mark 2, level MAX and
   `SV_PROG` 11. Byte 67 was 0 and the checksum was valid.
3. Those 2,048 battery bytes were loaded by the int17 ROM:
   - **0 cartridge-RAM bytes were written** from power-on to HOME, and the
     battery is byte-identical.
   - In work RAM `SV_MRUN` is $20, while the battery's is still $00.
   - `US_LEVEL` is MAX.
   - EVENTS on MAX shows **ROOKIE CUP 1 only**.
   - On OPTIONS → HARD, all 12 are open.

The instrument works: a HOME SAVE in the same probe set registers 72 written
bytes.

**DEBUG** (probe `debug`).

- The setup: a real career (mark 3, run $32) was saved first, followed by a
  power cycle, the title code (`US_CODE` 1), a car bought, and the level
  stepped through MAX, MAX 2X, MAX 5X, MAX 9X, HARD and NORMAL on OPTIONS.
- EVENTS shows **all 12 open at every one** of those levels.
- STREET CUP 3 won at MAX 2X reaches RESULTS with no unlock line. SAVE was
  then pressed.
- **0 cartridge-RAM bytes were written** from the code to the end, and the
  battery is byte-identical.

**The four surfaces agree** at every step above:

- the list's dimming;
- the detail strip's LOCKED / A: RACE;
- A, refused on every locked event tried and accepted on every open one
  raced;
- RESULTS' NEXT EVENT UNLOCKED, shown exactly when the run's nibble stepped.

### A1-2 (LOW–MEDIUM, UX): the CHAMPION mark reads as a menu row — **REMEDIATION VERIFIED**

`fgen_mark_far` draws one line, "CHAMP <level>":

- It sits on row 4, right-aligned to column 29, under the credits box and
  above the list panel's top border (`.assert FGEN_MARK_ROW < ML_ROW0 - 1`).
- It is in the text set's green, palette field 3 on every glyph read from
  VRAM. It is not the cursor's gold (1).
- The list's rows hold no mark. On HOME the list shows its six items and
  nothing under SAVE: VRAM rows 0..7 read for three marks, and the
  screenshots.

Screenshots from the tracked ROM:

- `home_mark_max9x.png` (CHAMP MAX 9X, the longest) and
  `home_mark_champ_max2x.png`: the mark sits on clear backdrop between the
  credits box and the panel border. It reads as a status, and nothing in the
  list's column or rhythm suggests a seventh item.
- `drivers_mark_champ_max2x.png`: on DRIVERS (no credits box) it sits alone
  at the top right over the panel. It is readable and clear of the tab and
  badge.

The int17b screenshot test (`test_the_champion_mark_sits_on_clear_backdrop_on_home_and_drivers`)
is green in §2. It checks every pixel of the 12 × 8 cells against the page
with and without the mark.

### A1-3 (LOW, text): OPTIONS overstates the rivals — **REMEDIATION VERIFIED**

All eleven levels' detail rows, read from VRAM on OPTIONS (probe `optext`):

- **NORMAL:** "THE GAME AS IT WAS MADE / A PODIUM OPENS THE NEXT".
- **HARD:** "QUICKER RIVALS, NO EASING, / SLOWER RESCUES AND RUN-OFF / TOP TWO
  OPEN THE NEXT". The run-off caps are now named.
- **MAX … MAX 4X:** "HARD, AND RIVALS +N0%".
- **MAX 5X … MAX 9X:** "HARD, AND RIVALS **UP TO** +N0%". The longest line is
  27 characters, inside the 28-column strip.
- **MAX nX's** second row is "PRIZES -N0%  PRICES +N0%", with N correct on
  all nine.
- **MAX nX's** third row is now "NEW CLIMB: A WIN OPENS NEXT" (A1-1).

`LV_HELD_N = 5` is held to the data by
`test_options_describes_each_level_without_overstating`, which works out the
first held level from every HARD field and is green. Screenshot:
`options_hard.png`.

### A1-4 (LOW, test surface) — **REMEDIATION VERIFIED**

Audit-1 named four gaps. Each is closed in the code read and green in §2:

1. **DEBUG "writes nothing".** `fgt_drive.battery_writes` /
   `assert_no_battery_writes` read `Machine.writes` over all 2,048 bytes. They
   are used in max modes' and the ending's DEBUG tests, which show the
   instrument seeing a new career's save. My probes found the same instrument
   live (72 bytes for one save).
2. **MAX 9X ending.** The new test
   `test_a_grand_final_won_at_max_9x_through_options_plays_the_whole_ending`
   reaches MAX 9X on OPTIONS with the hook never written.
3. **The MAX 9X whole race** now reads `CF_PLACE` on every frame and requires
   all five rivals home before RESULTS. Missing rivals can no longer pass
   through "or the race ends normally".
4. **Unlock tests on poked `SV_PROG` 0.** They are now tests of the run:
   `test_a_max_climb_opens_on_wins_survives_a_power_cycle_and_leaves_hard_alone`
   starts from `SV_PROG` 11, a state the game reaches.

Its HARD-untouched check is value-based (`events_open() == every`). My write
counter in §3 row 15 covers the stronger form.

### A1-5 (LOW): the stock-lap check across floors — **REMEDIATION VERIFIED**

How the test works now:

- `solo_laps.json` carries a `floors` map with a hash for every key. No key
  lacks one.
- `test_each_stock_car_laps_as_it_did_before_int9` compares a circuit only
  where the "before" and "after" keys share a floor. It prints the reason for
  each skip and asserts `≥ 3` circuits per car.

Re-run with `-s`: 1 passed in 0.27 s, printing the three skips:

```
skipped GRAND CIRCUIT: floor moved since the before-gearing baseline (95e845a96e9b -> 678221c5a501): re-measure `levels` on the current floor
skipped NEON HARBOR: floor moved since the before-gearing baseline (da7b9703888e -> 95f8179f1565): re-measure `levels` on the current floor
skipped SUNSET BAY: floor moved since the before-gearing baseline (03774d668cc9 -> 98ca2ab58df3): re-measure `levels` on the current floor
```

I recomputed the hashes independently with my own sha1 over the map, flags
and path blobs. I did not use `solo_laps.floor_hash`.

- **"Before" hashes.** They come from the frozen int10 build whose ROM md5 is
  the record's `roms_before_gearing` (`689e90ce…`, `<resume>/int10_tools/frz_pre`).
  All six equal the recorded "before" hashes.
- **"After" hashes.** They come from this rebuild's `build/assets/fgt`. All
  six equal the recorded "after" hashes.
- **The verdict.** PINE RIDGE, RED MESA and SAKURA RING are unchanged since
  int10, so they are compared. The other three moved, which matches audit-1's
  git-log reasoning.

This is the re-scope audit-1 recommended. Retiring was not chosen, and
re-basing was not possible.

## 4. Visual check (tracked ROM)

The screenshots are in `<resume>/int17_audit2_shots/`, and each one was
viewed:

| File | What it shows |
|---|---|
| `home_mark_max9x.png`, `home_mark_champ_max2x.png`, `home_mark_champ_hard.png` | HOME. The green "CHAMP …" under the credits box, right-aligned, on clear backdrop; the list is six items |
| `drivers_mark_champ_max2x.png` | DRIVERS, slot 1's career. The mark at the top right, clear of the tab and badge |
| `options_hard.png` | OPTIONS on HARD. The three level rows, SLOWER RESCUES AND RUN-OFF |
| `options_max4x.png`, `options_max5x.png` | OPTIONS. "+40%" and then "UP TO +50%" |
| `events_max_midclimb.png` | EVENTS on MAX after one win. ROOKIE CUP 1 and 2 white, the rest dim; LEVEL MAX; A: RACE on RC2 |
| `events_max2x_midclimb_locked.png` | EVENTS on MAX 2X, cursor on ROOKIE CUP 3. Dim, detail LOCKED, LEVEL MAX 2X |

## 5. Notes (LOW, no action required)

- **N1 — the run nibble above 11 opens every event.** A checksummed battery
  with a run byte naming the top level and a nibble of 12..15 loads as
  "GRAND FINAL reached" ($3E → $3B, all 12 open), not as ROOKIE CUP 1. The
  contract states this ("its progress held to the events"). The game never
  writes such a nibble: the set path stops at 11. Only a checksum-valid
  corruption reaches it. Accept.
- **N2 — a DEBUG RESULTS rewrites the session's run in work RAM.**
  `fgt_run_norm_far` does not test `US_CODE`. In DEBUG the top level reads
  MAX 9X, so RESULTS sets the DBG career's `SV_MRUN` to $A0 in work RAM. It
  has no effect: every event reads open in DEBUG before the run is
  consulted, and nothing of a DEBUG session reaches the battery (0 writes,
  §3). Accept.
- **N3 — "NEW CLIMB: A WIN OPENS NEXT" is shown on a MAX level already
  won.** OPTIONS' text is per level, not per career. On MAX once MAX 2X is
  open, every event is open, yet the line still says "NEW CLIMB". This is a
  wording nuance in the same class as audit-1's A1-3. Accept, or fold into a
  later text pass.

HANDOFF int17's open item 1 is a design question for the owner and not a
finding: nobody has yet judged by hand how a fresh climb per level feels on
the money.

## 6. Aggregate

**REMEDIATION VERIFIED.**

- **A1-1 VERIFIED.** The owner's option B holds on the ROM:
  - each MAX level climbs from ROOKIE CUP 1, opened by wins only;
  - a won level keeps every event;
  - HARD's progress is never written;
  - the run survives power cycles and level switches;
  - a foreign run byte or an int16 career reads ROOKIE CUP 1 with 0 battery
    writes;
  - DEBUG opens everything and writes nothing.
- **A1-2 VERIFIED.** The mark is a green status line off the list.
- **A1-3 VERIFIED.** The text is accurate on all eleven levels.
- **A1-4 VERIFIED.** All four test-surface gaps are closed.
- **A1-5 VERIFIED.** The check is re-scoped on independently confirmed floor
  hashes.

The build is the deliverable, byte for byte. The six gates are clean. All 91
tests in the four modules are green. No regression was found.
