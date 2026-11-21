# SUPERFORGE GT — int16 (difficulty ladder, the unlock, the ending, the merge): audit-1

Independent verification (CLAUDE.md "Audit Protocol", step 2) of
`claude/fgt-int16` at `5b9f004d`, checked out detached. Scope, as briefed:
the difficulty ladder (`claude/fgt-max-modes`), the owner's later unlock
change, the ending (`claude/fgt-ending`), and the int16 integration (the save
byte map, the effect-id shift, the engine-audio torn-read mend). Out of
scope: track shortcuts, rival fields, gearing balance, and the reds already
accepted (`let_by[11-4]`, the PINE RIDGE overlap, Harbour Gate / GC
flat-right CUT_MARGIN, `lantern_step[sparra+2]`).

Records read: `docs/fgt/design.md` §1.2 "Difficulty" and §3 "The ending" /
"The career"; `docs/fgt/HANDOFF.md` §3 "int16" and §4; the "max modes",
"ending" and "int16" sections of `docs/fgt/dx_paper_cuts_int4.md`; the diff
`929a344c^1..5b9f004d`.

Method. Research only: no game, tool or test file was changed. Every number
below was measured by this audit on the Mesen2 lockstep core, at most four
emulator / pytest processes at once, each with its own `SF_MESEN_HOME`, with
`-c /dev/null --rootdir .` (this worktree's config, not the main
checkout's). The probes are this audit's own (`<scratch>/probes/`, not
committed). They reuse only the pad-driving aids (`play.Career`:
`boot_to_home`, `poke_career`, `enter_event`, `buy_car`; `fgt_drive.Session`
readers). Every expected value comes from an oracle written here, not from
`gen_game_data.level_cost` / `level_prize`:
`ceil(v · (100 ± 10n) / 10000) · 100`. Every assertion reads an output region:

- the save block in work RAM and in cartridge RAM;
- the BG3 map in VRAM;
- OAM as the PPU holds it;
- Mesen's per-address write counters over all 2,048 bytes of cartridge RAM.

A level is reached the game's way: only the CHAMPION mark is poked (the
thing that opens a level), then the LEVEL row is stepped with the pad, with
`US_ENDLV`, the test hook, left at 0. Places come from the race's own
ranking: N rivals are put over the line first, then the player, rather than
writing `US_DONE`. The implementers' tools (`max_tools/`, `ending_tools/`,
`int16_tools/`) were not used.

**The tracked ROM.** No `.sfc` is tracked in git on this lineage. The
"tracked" binary is the deliverable in `<resume>/builds/`. My rebuild at
`5b9f004d` is byte-identical to it (§1), so every probe ran on exactly that
image.

**Verdict: PASS on every briefed claim; two findings for the owner, no
defect in the shipped behaviour.** Everything in §3 holds on the ROM. The
two findings:

- **A1-1 (MEDIUM, owner decision):** the int16 unlock rule makes MAX's
  "only a win opens the next event" unreachable in play.
- **A1-2 (LOW–MEDIUM, UX):** HOME's CHAMPION mark reads as a seventh menu
  item in the cursor's gold.

Four LOW items follow in §7.

## 1. Build and gates

`make forge_gt forge_gt_silent FGT_TAD_COMPILER=<tad-sf>/tad-compiler` at `5b9f004d` (27.6 s):

| ROM | md5 | expected | |
|---|---|---|---|
| `build/forge_gt.sfc` | `cf521a19a0289905bcb76bb9ee3eba5f` | `cf521a19…` (`<resume>/builds/superforge_gt_int16_cf521a19.sfc`) | ✓ identical |
| `build/forge_gt_silent.sfc` | `889cca40fe75560eb72333b69984e84b` | `889cca40…` | ✓ identical |

All six gates exit 0; the tree is clean after them and both md5s are unchanged:

- **`rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`:** ok, with 1
  unreachable site noted (`fgt_screen.asm:327`, DEAD, pre-existing). The
  profiling build has 1,068 B of ROM0 free and 20,270 B of FARCODE free, as
  HANDOFF records.
- **`cleanroom`:** clean.
- **`width-check`:** 563 contracts and 2,888 cross-file call sites compared.
- **`tick-check`**, **`time-check`** and **`map-check`:** 0 NEW findings each.

## 2. Re-runs (summary lines verbatim)

Three processes plus my probes, never more than four. The ROM-driven modules
ran in this tree. Engine-audio ran in a copy of the tree, because it
rebuilds `build/forge_gt.sfc` with `FGT_DEFS`. It ran only the test changed
in int16, `-k plays_the_same_notes`, which is all four cases.

```
tests/test_forge_gt_max_modes.py:   20 passed in 342.76s (0:05:42)
tests/test_forge_gt_ending.py:      12 passed in 361.49s (0:06:01)
tests/test_forge_gt_frontend.py:    41 passed in 387.85s (0:06:27)
tests/test_forge_gt_pause_menu.py:  8 passed in 642.27s (0:10:42)
tests/test_forge_gt_engine_audio.py -k plays_the_same_notes:  4 passed, 45 deselected in 1423.93s (0:23:43)
```

The torn-read mend fired once, on the case int16 recorded and on the same
frame:

```
pal street: 14267 frames; 10021 notes on eight channels, 10021 labels compared; tick deltas {0: 14232, -1: 15, 1: 12} (torn reads mended: [('off', 5071)]); …
```

The tear is deterministic on the lockstep core. The other three cases
mended nothing (`[]`). Every case's tick deltas stayed in {-1, 0, 1}. See §5
for the logic review.

Not re-run (out of scope, or data-only): `test_forge_gt_gearing.py -k
laps_as_it_did` was run once for deliverable 6 and is red as recorded
(0.27 s, no emulator; §6).

## 3. Each claim, verified on the ROM

| # | Claim | | Evidence (this audit's probe → what was read) |
|---|---|---|---|
| 1 | NORMAL: 3rd opens the next event | ✓ | ROOKIE CUP 1, 3rd: `SV_PROG` 0→1 in WRAM and battery; RESULTS says NEXT EVENT UNLOCKED |
| 2 | HARD: 3rd does not open, 2nd does | ✓ | 3rd: `SV_PROG` stays 0, no line. 2nd: 0→1, line shown. Battery equals WRAM both times. `US_LEVEL` 1 at RESULTS |
| 3 | MAX: 2nd does not open, 1st does | ✓ | MAX and MAX 9X: 2nd leaves `SV_PROG` 0; 1st makes it 1 (WRAM and battery). `US_LEVEL` 2 / 10 |
| 4 | Prizes × (1 − p), rounded up to 100 | ✓ | 9 races, credits delta equals the RESULTS PRIZE line equals the oracle; table 4 below |
| 5 | Prices × (1 + p), rounded up to 100 | ✓ | DEALER PRICE line (VRAM) and credits paid; TUNE SHOP PRICE line and credits paid; table 5 below |
| 6 | Resale = 60 % of what was paid, kept across a level change | ✓ | SPARRA RS bought at MAX / MAX 4X / MAX 9X (`SVC_LEVEL` byte 5 = 2 / 5 / 10 in the record), level stepped to NORMAL by pad: GARAGE `Y: SELL` 6,480 / 8,280 / 11,220. Sold at NORMAL after a MAX 9X purchase: `SURE? Y: 11220`, credits +11,220. HALCYON C with `SVC_LEVEL` 0 shows 11,100 (60 % of the catalogue 18,500) at every level |
| 7 | design.md §1.2 table (GRAND FINAL 1st–6th, AEGIR LM and resale, SPORT ECU, all 11 levels) | ✓ | My oracle reproduces every cell |
| 8 | The rivals × (1 + p), clamped at engine limits; a whole race at MAX 9X completes | ✓ | PRO TROPHY 3 (NEON HARBOR, 4 laps), level reached through OPTIONS. All five rivals `VMAX` = 2,047 (the clamp); top `SPD` 2,039 ≤ 2,047. Every rival home (places 1–5; player 6th, pure-pursuit). **68 / 68** floor-vs-world checks (every 300 frames). **0 dropped frames**; worst main loop 226 of 262 lines; 20,822 frames to RESULTS |
| 9 | A new career offers NORMAL and HARD only | ✓ | LEVEL row (VRAM): right-walk `[NORMAL, HARD]`; the A cycle `[NORMAL, HARD]` (A from HARD wraps to NORMAL) |
| 10 | A HARD GRAND FINAL win shows "MAX UNLOCKED!" and opens MAX, persisting across a power cycle | ✓ | Card row 20 `MAX UNLOCKED!`; `SV_CHAMP` 2 in WRAM and battery (checksum valid); OPTIONS then `[NORMAL, HARD, MAX]` both ways. After a power cycle (battery kept): `SV_CHAMP` 2, the same three offered, HOME `LEVEL HARD` |
| 11 | A re-win shows no line | ✓ | HARD won again after the power cycle: row 20 empty; `SV_CHAMP` stays 2 |
| 12 | The next level up | ✓ | MAX won: row 20 `MAX 2X UNLOCKED!`, `SV_CHAMP` 3, prize 54,000 (credits 680,000 → 734,000); offered `[…, MAX, MAX 2X]` |
| 13 | The CHAMPION mark is never lowered | ✓ | NORMAL won after MAX: row 20 empty, card `LEVEL NORMAL`, `SV_CHAMP` stays 3 (WRAM and battery); HOME shows `CHAMPION / MAX` |
| 14 | The load clamp | ✓ | Hand-made checksummed batteries. `SV_LEVEL` 7 with mark 3 loads as WRAM 3 / `US_LEVEL` 3 / HOME `LEVEL MAX 2X`, battery still 7 until the next change. Level = top (3/3) is kept. Garbage 200 with mark 0 loads as HARD (1). MAX 9X with mark 11 is kept at 10 and offers all eleven |
| 15 | DEBUG offers every level and writes nothing | ✓ | The title code (`US_CODE` 1): offered all eleven, NORMAL…MAX 9X, both ways. Then a level change, AEGIR LM bought, GRAND FINAL won at MAX 9X (`SV_CHAMP` 11 in WRAM; card row 20 empty, as designed), the ending skipped, SAVE pressed. **Write counters: 0 of 2,048 cartridge-RAM bytes written** between the code and the end; the battery is byte-identical. Instrument check: a normal session's level change shows 472 writes |
| 16 | No ending on 2nd place or on a non-final win | ✓ | GRAND FINAL 2nd (HARD): CONTINUE goes to EVENTS (page 4), `MP_END` on no frame, `SV_CHAMP` 0. WORLD GP 2 won: EVENTS, no `MP_END` |
| 17 | Skipping with START mid-sequence leaves the career consistent | ✓ | START at podium tick 150; at card + podium + roll (60 each); on the card at 200. Each time HOME follows, battery equals WRAM, the checksum is valid, `SV_CHAMP` and credits are as RESULTS saved them. **0 cartridge-RAM writes during the ending** and the battery is unchanged across it (all four endings) |
| 18 | Fireworks scale with the level (capped); no OAM overflow or dropped frames at MAX 9X | ✓ | Through the ladder (hook 0), every podium frame (480): MAX 2X mean 27.7 / most 39 sprites; MAX 9X mean 62.3 / most 86. Most on a picture line 19 sprites / 19 slivers (≤ 32 / 34). The ending's tick steps once a frame across all four sections. Worst 227 of 262 lines. (My one "drop" was frame 0 of the page, before its first tick, at both levels: a sampling start, not a drop.) |
| 19 | The ending returns to HOME | ✓ | Every ending above ends on HOME (page 0) |
| 20 | An old-format (int13) career loads correctly | ✓ | §4 |
| 21 | Save layout: bytes 52, 66, 71, garage byte 5 | ✓ | §4 |
| 22 | Effect-id shift (`firework` 37, rivals 38..43) | ✓ | §5 |
| 23 | Engine-audio torn-read mend | ✓ | §5 |

**4. Prizes**, read three ways that agree: the credits delta, the RESULTS PRIZE line and the oracle (the catalogue value is in brackets):

| level | event | place | paid | | level | event | place | paid |
|---|---|---|---|---|---|---|---|---|
| MAX | ROOKIE CUP 1 | 1 | **1,400** (1,500 × 0.9 = 1,350) | | MAX | WORLD GP 2 | 6 | **1,100** (1,200 × 0.9 = 1,080) |
| MAX | ROOKIE CUP 1 | 2 | **900** (900 × 0.9 = 810) | | MAX 4X | WORLD GP 2 | 5 | **1,700** (2,700 × 0.6 = 1,620) |
| MAX 4X | ROOKIE CUP 1 | 4 | **300** (400 × 0.6 = 240) | | MAX 9X | WORLD GP 2 | 4 | 500 (5,000) |
| MAX 9X | ROOKIE CUP 1 | 1 / 2 / 5 | **200 / 100 / 100** (150 / 90 / 25) | | MAX 4X | WORLD GP 2 purse (EVENTS, VRAM) | 1–3 | 15,600 / 9,000 / 5,400 |

**5. Prices**, read from the DEALER / TUNE SHOP PRICE line in VRAM and from the credits actually paid:

| level | PICO 13 | SPARRA RS (paid) | SPORT ECU (paid) |
|---|---|---|---|
| MAX | **7,200** (7,150) | **10,800** (10,780) | **1,000** (990) |
| MAX 4X | 9,100 | **13,800** (13,720) | **1,300** (1,260) |
| MAX 9X | **12,400** (12,350) | **18,700** (18,620) | **1,800** (1,710) |

Bold marks a round-up.

## 4. The save layout, and an old career

**Static.** From `forge_gt.inc`, `fgt_save.asm`, `fgt_level.asm`, `fgt_end.asm` and `menu.asm`:

| bytes | field | | bytes | field |
|---|---|---|---|---|
| 0–1 | magic, `SV_VER` 4 | | 48–50 | name |
| 2–3 | sum | | 51 | `SV_OPT` |
| 4–7 | credits | | **52** | **`SV_LEVEL`** |
| 8 | car | | 53 | `SV_LAST` |
| 9 | prog | | 54–65 | `SV_PB` |
| 10–11 | day | | **66** | **`SV_FINAL`** |
| 12–35 | 4 garage records × 6 (**`SVC_LEVEL`** = byte 5 of each: 17, 23, 29, 35) | | 67–70 | spare |
| 36–47 | best × 12 | | **71** | **`SV_CHAMP`** |

There are no overlaps. The four fields named in the brief each have one
writer:

- `SV_LEVEL`: `options_set` stores it as a word with `SV_OPT`, asserted
  `SV_LEVEL = SV_OPT + 1`; `fgt_level_clamp_far` writes it in WRAM only.
- `SV_CHAMP`: `fgen_win_far`, raise only.
- `SVC_LEVEL`: the purchase, `menu.asm` near 1769.
- `SV_FINAL`: as int9.

`fgsv_sum` sums the words at offsets 4, 6 … 70, so bytes 4–71 are all in the
checksum. On the ROM: after every write I exercised (a level change, a win's
mark, a purchase, a sale), the battery block's checksum is valid and the
block equals WRAM. Cars move through the garage only by whole records (the
`SVC_REC` = 6 loops and asserts), so byte 5 travels with its record. A sold
record keeps a stale byte 5, but it sits under `SVC_MODEL` ≥ 8 (empty) and
the next purchase overwrites it. No effect.

**Old format.** The int13 ROM (`<resume>/builds/superforge_gt_int13_f2b6b08a.sfc`),
driven through its own pad, made a new career, bought a PICO 13 and set
LEVEL HARD on its OPTIONS. Its block has magic `F\x04`, credits 5,500,
`SV_OPT` 4, a valid checksum, and bytes 52 and 66–71 all 0, with garage byte
5 = 0. Loaded by the int16 ROM:

- It is HOME at `LEVEL HARD`, `US_LEVEL` 1, `SV_LEVEL` 0, `SV_CHAMP` 0.
- OPTIONS offers `[NORMAL, HARD]`.
- DEALER shows the catalogue price 6,500.
- The battery is byte-identical after the load, with 0 cartridge-RAM writes
  from power-on to HOME.
- A HARD race placed 2nd paid 900 (catalogue) and opened the next event
  (top-two rule); the block was then saved valid, with `SV_LEVEL` still 0.

The old car's resale cannot be shown: a one-car garage prints YOUR ONLY CAR.
`SVC_LEVEL` 0's resale is shown instead by the HALCYON C in §3 row 6.

## 5. The int16 integration

**Effect ids.** The export has `N_SOUND_EFFECTS = 44`, `firework = 37` and
`rival_four` .. `rival_pack` = 38..43. The race and sound code use
`SFX::rival_four` and `SFX::rival_pack` by name (`main.asm` 577–580, with
`.assert FGT_RIV_PACK = N_SOUND_EFFECTS - 1`; `fgt_snd.asm`). No hard-coded
id range is left in `tests/` or `tools/fgt/`.
`test_forge_gt_pause_menu.py` reads the ids from the export and asserts the
engine and menu ids unchanged; it is green (8 passed).

**Torn read (`song_tick`).** A read is mended (+256) only when:

- its low byte is $00, and
- the frame before has the same high byte, with a low byte of at least $F0.

That is exactly the window between the S-SMP's two byte writes of an
increment. A genuine $xx00 follows a frame with a different high byte, so it
is never mended. The comparison runs inside one song segment (k ≥ 1), so a
song's restart to 0 is never read as a wrap. If the tick ever advanced 16 or
more a frame, a torn read would go unmended and the test would fail red,
never falsely green. The cap (`len(torn) <= 4`) keeps a systematic tear from
hiding. Sound. On this run it mended exactly the recorded frame (off build,
frame 5071, PAL STREET) and nothing else.

## 6. `test_each_stock_car_laps_as_it_did_before_int9` (deliverable 6)

What it is: a **data-only** check (0.27 s, no emulator). It reads
`tools/fgt/solo_laps.json` and compares two sets of laps for each stock car
on each circuit:

- the "before" laps: levels alone, measured on int10's floor
  (`roms_before_gearing` = `689e90ce…` for all six);
- the "after" laps: `levels@model.slot`, measured on the ROM in `roms[circuit]`.

Red on this run, exactly the six GRAND CIRCUIT cells recorded (+1.92 % to
+5.26 %).

Why: the "after" laps were re-measured on later floors, but the "before"
laps were not. `git log` on the track sources since the baseline:

- **GRAND CIRCUIT** changed in int12 (`78da6cc4`, `8978e16e`) and int14
  (`76d940f4`); its "after" laps are int14's ROM (`e3e6c357`).
- **NEON HARBOR** changed in int11 (`c1b5d4cf`), and so did **SUNSET BAY**
  (Harbour Gate, `b3d99034`). Both were re-measured on int11's ROM
  (`7e34af7f`) and happen to stay inside FIT_CELL.
- **PINE RIDGE**, **RED MESA** and **SAKURA RING** are unchanged: both sides
  are on int10's floors.

So three of the six circuits compare across floors, and only one of them goes red.

**Recommendation: re-scope, don't retire.**

- Keep the comparison on the circuits whose floor is the same on both sides:
  PINE RIDGE, RED MESA and SAKURA RING today.
- Decide "the same floor" from data: store each measured key's
  **floor hash** (the circuit's map / attribute blobs, not the ROM md5, which
  necessarily differs with and without the gearing) beside it in
  `solo_laps.json`.
- For a circuit whose floors differ, skip it with the reason printed ("floor
  moved since the before-gearing baseline: re-measure `levels` on the current
  floor"), rather than silently crossing floors. Today it goes red on GC and
  silently passes on SUNSET BAY and NEON HARBOR.
- Relax `len(cells) == 6` to "at least 3 circuits". Keep FIT_MEAN over the
  circuits compared.

Why not retire:

- the test still guards something real. If someone refits `gearing.py` and
  re-measures the "after" laps on an unchanged floor, it catches a stock car
  that no longer laps as before;
- field design reads those laps.

Why not re-base the GRAND CIRCUIT "before" laps (HANDOFF §4 int16 item 0,
first option):

- it needs a build of the current floor without the gearing (the pre-int9
  curve), which this lineage no longer builds;
- it buys one circuit.

Do it only if the owner wants all six covered.

## 7. Deviations and recommendations

**A1-1 — MEDIUM (owner decision; spec interaction, not a code defect).**
After int16, MAX's "only a win opens the next event" can never take effect
in play. The chain:

1. A MAX level opens only with the GRAND FINAL won on the level below
   (`fgt_level_top_far`). To open MAX itself, the GRAND FINAL must be won on
   HARD.
2. To race the GRAND FINAL, `SV_PROG` must already be 11.
3. Event progress is per career, not per level. `SV_PROG` is only ever
   raised (`menu.asm` 3336–3345; DEBUG sets it to 11). So every career that
   reaches any MAX level has all twelve events open on it.

Two consequences:

- The owner's first MAX rule ("You must finish 1st to unlock the next race")
  and the OPTIONS line ONLY A WIN OPENS THE NEXT describe a rule no player can
  meet.
- The tests exercise the rule only by poking `SV_PROG` 0 with the mark
  raised (`test_the_next_event_opens_by_the_levels_rule`, and my row 3), a
  state the game cannot reach.

HARD's top-two rule has the same shape, but it was already accepted in round
4 and can still bite a NORMAL career that switches to HARD early.

Options:

- **(a)** Accept. Each MAX level is then "the whole calendar at the level's
  money and rivals", and the LEVEL text's third MAX line should be reworded
  (for example "WIN THE FINAL: NEXT LEVEL").
- **(b)** Give each level its own progress, so each level climbs from ROOKIE
  CUP 1. With 4 spare bytes it does not fit the block without a nibble pack
  or a format bump.
- **(c)** Reset progress to the first event the first time a newly opened
  level is chosen. Simple, but it loses the lower levels' progress.

I lean (a) with the reworded line. The owner's two asks read as "climb each
level", which only (b) delivers at real cost, so put it to the owner in one
line with (a) as the default.

**A1-2 — LOW–MEDIUM (UX).** HOME's CHAMPION mark reads as a menu item.

- "CHAMPION" is drawn on row 18 of the menu column, two rows under SAVE: the
  list's own two-row rhythm. It is in the same gold as the selected item
  (`>RACE`), with the level name in white on row 19.
- In `<resume>/int16_shots/home_mark_max3x.png`, and in this audit's own
  capture at MAX, it looks like a seventh, highlighted entry. "MAX" under it
  can also be misread as the current level, which the strip shows as
  `LEVEL NORMAL` a few rows below.
- **The cursor cannot land on it**: down from SAVE wraps to RACE, and up from
  RACE wraps to SAVE. Measured as cursor rows `[8,10,12,14,16,6,8,10]` and
  `[8,6,16,14,12,10,8,6]`.

Recommendation, in order of cost:

1. Draw "CHAMPION" in a hue other than the cursor's gold, on one line with
   the level ("CHAMPION  MAX 3X"), set off by a blank row or a rule.
2. Or move the mark out of the list box, to the detail strip or beside the
   HOME heading.

DRIVERS shows the same mark under its list: check it with the same eye.

**A1-3 — LOW (UX text).** The OPTIONS level descriptions are accurate per
level, read from VRAM for all eleven:

- NORMAL: "THE GAME AS IT WAS MADE / A PODIUM OPENS THE NEXT".
- HARD: "QUICKER RIVALS, / NO EASING, DEAR RESCUES / TOP TWO OPEN THE NEXT".
- MAX nX: "HARD, AND RIVALS +N0% / PRIZES -N0%  PRICES +N0% / ONLY A WIN
  OPENS THE NEXT", with N = 1..9 correct on each.

Two imprecisions:

- From MAX 5X up, "RIVALS +N0%" overstates. Top speeds are held at 2,047,
  and corner paces at 255 (design §1.2: 40 of the 60 HARD-field rivals are
  held on MAX 9X; on PRO TROPHY 3 all five measured at 2,047).
- HARD's lines omit the run-off caps.

Accept, or write "RIVALS UP TO +N0%". See also A1-1's third line.

**A1-4 — LOW (test surface).** Four gaps in the tests' read surface; none
hides a defect:

- `test_a_debug_session_*` compare the battery bytes before and after. A
  write of an unchanged value would pass. I counted writes and found 0, so
  nothing is hidden. Switching the assertion to `Machine.writes` over the
  2,048 bytes is a one-line strengthening.
- The ending's MAX 9X fireworks and frame-budget tests set the level through
  the `US_ENDLV` hook. The int16 ladder test covers MAX 3X / 2X only. My
  ladder-path MAX 9X run reproduces the hook's behaviour (§3 row 18), so it
  is a coverage note only.
- `test_a_whole_race_at_max_9x_finishes_clean` checks "every rival home or
  the race ends normally". Here every rival was home, but the assertion
  would let one go missing.
- The unlock-rule tests' MAX rows run on poked `SV_PROG` 0 (A1-1).

**A1-5 — LOW.** `test_each_stock_car_laps_as_it_did_before_int9`: re-scope
as §6.

**Noted, no action.**

- HANDOFF §4 int16 item 1 (the `US_ENDLV` hook can raise the mark): tests
  only. On every power-on here the hook read 0 at HOME, and no game code
  writes it but power-on's zeroing (`main.asm` 1357). Otherwise it is only
  read, in `fgen_level`.
- The "tracked ROM" is the build in `<resume>/builds/`, since no binary is
  committed on this lineage. The rebuild matches it.

## 8. Aggregate

**PASS on every claim in scope** (§3, 23 rows ✓).

- The build is the claimed build and the gates are clean.
- The five briefed suites are green.
- The ladder's money, the unlock rule, the clamp, DEBUG, the ending, its mark
  and its skips all hold on the ROM by this audit's own reads.
- The save layout is collision-free and checksummed. A real int13 career
  loads as HARD.

Findings for the orchestrator:

- **A1-1 (MEDIUM): owner decision.** A real interaction between the owner's
  two requests. The code does what each says.
- **A1-2 (LOW–MEDIUM): a cheap UX fix.**
- **A1-3 to A1-5 (LOW):** accept, or fold into the next pass.

No remediation is needed for correctness. If the owner takes A1-1 (a), the
LEVEL line's rewording and A1-2 are one small menu change.
