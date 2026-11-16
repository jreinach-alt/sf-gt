# SUPERFORGE GT — tuning phase 1: remediation-1

Remediation of `docs/audit/forge_gt-tuning-phase1-audit-1.md` on
`claude/fgt-tuning` (base: the audit-1 commit `e72fb4b3`). For the
independent audit-2 that follows: per finding, what changed (file:line at
the final commit), before / after, the per-car buy-order tables, the lap-time
table, the tests and what each reads, the plants, the suites and gates, and
the per-event impact. Friction: `docs/fgt/dx_paper_cuts_tuning1_rem.md`.
Scratch artefacts are `<scratch>/…` (transient, not committed).

## 0. Decisions taken (the brief's, and one owner clarification mid-sprint)

- **Q1 (class S)**: S has three works parts of its own; the race tier is off
  its list. **Owner clarification (through the coordinator, mid-sprint):**
  "S cars come finished with the race kit" means *only* that their base
  stats embody it — no part is ever programmed as fitted. So a car's factory
  spec is its STOCK LEVELS and nothing else: no fitted part bits, no factory
  part records, nothing in the catalogue, the ROM tables, a new career's
  mask, the shop's FITTED label or the class lists marks a part installed on
  a new car. Stats = stock + the parts the player bought, held at the
  ceilings. (A per-car "factory-fitted" mask was scaffolded early in this
  sprint as a calibration lever; no car ever used it, and it was removed in
  full before any measurement that this record reports — `git log -p`
  between `e72fb4b3` and `a26942a5` shows only the final state. The lever
  that replaced it is the ceiling TRIM, §1.)
- **No race-field or HARD redesign** (phase 2): the rivals are unchanged
  (stock + their tune step, up to 15).

## 1. A1-1 (HIGH) — every part on a list does something

**Before** (`e72fb4b3`): `TIERS = {"STREET": "C", "SPORT": "C", "CHASSIS":
"CB", "RACE": "BAS"}` (gen_game_data.py:225); per-car ceilings from a
stat-total rule (`target_total` :255, `ceilings` :276) far below what a list
added (a PICO's 15 parts would have made 10/5/11/11/14, its ceilings
4/2/5/5/9); AERO KIT (0, −1, 2, 0, 1) and INTERCOOLER (…, −1) took a level
away (:199, :184); the shop showed every part of the catalogue and an
unclamped HP gain.

**After** (`tools/fgt/gen_game_data.py`):

- **Lists by class** (`TIERS` :244): C = STREET + SPORT (11), B = CHASSIS +
  RACE (9), A = RACE (5), S = WORKS (3, new). `class_parts`, `valid_parts`
  (:269: a car's list is its class's — nothing else).
- **Part lines re-set** (`PARTS` :182), **no negative level anywhere**:

| part | tier | price | line before | line after |
|---|---|---|---|---|
| SPORT ECU | STREET | 900 | 1/0/0/0/0 | 1/0/0/0/0 |
| PORT + POLISH | SPORT | 3,400 | 2/0/0/0/0 | 2/0/0/0/0 |
| RACE CAMS | RACE | 8,500 | 1/2/0/0/0 | 1/1/0/0/0 |
| TURBO KIT | SPORT | 6,400 | 2/1/0/0/0 | 1/1/0/0/0 |
| INTERCOOLER | RACE | 14,500 | 2/2/0/0/−1 | 2/1/0/0/0 |
| SPORT EXHAUST | STREET | 900 | 0/1/0/0/0 | 0/1/0/0/1 |
| RACE MANIFOLD | SPORT | 2,600 | 1/1/0/0/0 | 1/1/0/0/0 |
| CLOSE RATIOS | SPORT | 4,000 | 0/2/0/0/0 | 0/1/0/1/0 |
| LIGHT FLYWHEEL | RACE | 9,000 | 2/1/0/0/1 | 0/1/0/0/1 |
| WIDE WHEELS | STREET | 1,500 | 0/0/2/1/0 | 0/0/1/0/1 |
| SPORT TYRES | SPORT | 4,200 | 0/0/2/1/1 | 0/0/1/1/0 |
| RACE COMPOUND | RACE | 9,600 | 0/0/3/1/1 | 0/0/2/1/0 |
| SPORT SPRINGS | STREET | 1,800 | 0/0/1/0/2 | 0/0/0/0/2 |
| RACE DAMPERS | CHASSIS | 5,600 | 0/0/1/0/3 | 0/0/1/0/2 |
| SPORT PADS | STREET | 1,400 | 0/0/0/2/0 | 0/0/0/1/0 |
| BIG DISCS | CHASSIS | 4,800 | 0/0/0/3/0 | 0/0/0/2/0 |
| LIGHT SEATS | STREET | 1,000 | 1/0/0/0/1 | 0/0/0/0/1 |
| CARBON PANELS | CHASSIS | 4,500 | 1/0/0/1/1 | 1/1/0/0/0 |
| STRIPPED SHELL | RACE | 12,000 | 1/0/1/0/1 | 0/0/0/1/1 |
| AERO KIT | CHASSIS | 3,600 | 0/−1/2/0/1 | 0/0/1/0/1 |
| QUALI MAP (new) | WORKS | 18,000 | — | 1/1/0/0/0 |
| VENTURI FLOOR (new) | WORKS | 22,000 | — | 0/0/1/0/1 |
| CARBON BRAKES (new) | WORKS | 26,000 | — | 0/0/0/1/0 |

- **The ceiling rule** (`ceilings` :301, `CEILING_TRIM` :293): ceiling =
  stock + everything the car's list adds − a TRIM (SPARRA RS TOP 1 GRIP 1;
  BISON V8 TOP 2; GLACIER X4 GRIP 2; NOVALUX S TOP 2; every other car none).
  The generator asserts that **no part's line falls inside a trim** — each
  part on a trimmed car's list carries a level of an untrimmed stat or more
  of the trimmed stat than the trim — so every part raises a level from any
  state. Hence the ceilings are reached only with the whole list on.
  `fgt_car_ceil`'s three pad bytes stay 0.
- **The shop** (`game/forge_gt/scenes/menu.asm`): the list is the class's
  (`shop_class` :1587, `shop_part` :1600, `shop_count` :1627, ROM tables
  `fgt_shop_n` / `fgt_shop_rows` emitted at gen_game_data.py:547); the
  preview is the car worked out again with the part's bit (`shop_preview`
  :1743, so it shows the capped result exactly); **the guard** `shop_gain`
  (:1769): a part whose preview raises no level shows NO GAIN, no power or
  weight "after" figure (`shop_detail` :1819 falls back to `md_same`), and
  is refused (`shop_ok` :1974). The catalogue never makes that case (every
  part counts); the test reaches it by patching the ceilings in the
  console's ROM memory. Since no part takes a level away, no capped car can
  be made slower by a purchase (the AERO KIT case is gone, not flagged).
  **HP**: a part's power is shown only with a part that raises a bar; on a
  trimmed car a part whose TOP is cut off still raises its other stat, and
  its horsepower is shown — the readout is the part's, as in phase 1.
- A1-6 (FITTED on a dead part): nothing on a list is dead any more. The
  remaining case is the audit's own — a mask POKED with another class's
  part, which the shop never makes — and it is accepted as before (its
  row is greyed; the detail line says FITTED because the bit is set).

**Buy order → levels**, every car, cheapest first and dearest first (from
`tests/fgt_model.levels`, the kernel rule restated; the console agrees —
§8). Every row raises a level; the ceilings arrive with the last part, in
either order:

**PICO 13** (class C; stock 2/1/3/3/5; ceilings 7/5/5/6/10)

| cheapest first | line | levels after | gain |
|---|---|---|---|
| SPORT ECU (900) | 1/0/0/0/0 | 3/1/3/3/5 | 1/0/0/0/0 |
| SPORT EXHAUST (900) | 0/1/0/0/1 | 3/2/3/3/6 | 0/1/0/0/1 |
| LIGHT SEATS (1,000) | 0/0/0/0/1 | 3/2/3/3/7 | 0/0/0/0/1 |
| SPORT PADS (1,400) | 0/0/0/1/0 | 3/2/3/4/7 | 0/0/0/1/0 |
| WIDE WHEELS (1,500) | 0/0/1/0/1 | 3/2/4/4/8 | 0/0/1/0/1 |
| SPORT SPRINGS (1,800) | 0/0/0/0/2 | 3/2/4/4/10 | 0/0/0/0/2 |
| RACE MANIFOLD (2,600) | 1/1/0/0/0 | 4/3/4/4/10 | 1/1/0/0/0 |
| PORT + POLISH (3,400) | 2/0/0/0/0 | 6/3/4/4/10 | 2/0/0/0/0 |
| CLOSE RATIOS (4,000) | 0/1/0/1/0 | 6/4/4/5/10 | 0/1/0/1/0 |
| SPORT TYRES (4,200) | 0/0/1/1/0 | 6/4/5/6/10 | 0/0/1/1/0 |
| TURBO KIT (6,400) | 1/1/0/0/0 | 7/5/5/6/10 | 1/1/0/0/0 |

| dearest first | line | levels after | gain |
|---|---|---|---|
| TURBO KIT (6,400) | 1/1/0/0/0 | 3/2/3/3/5 | 1/1/0/0/0 |
| SPORT TYRES (4,200) | 0/0/1/1/0 | 3/2/4/4/5 | 0/0/1/1/0 |
| CLOSE RATIOS (4,000) | 0/1/0/1/0 | 3/3/4/5/5 | 0/1/0/1/0 |
| PORT + POLISH (3,400) | 2/0/0/0/0 | 5/3/4/5/5 | 2/0/0/0/0 |
| RACE MANIFOLD (2,600) | 1/1/0/0/0 | 6/4/4/5/5 | 1/1/0/0/0 |
| SPORT SPRINGS (1,800) | 0/0/0/0/2 | 6/4/4/5/7 | 0/0/0/0/2 |
| WIDE WHEELS (1,500) | 0/0/1/0/1 | 6/4/5/5/8 | 0/0/1/0/1 |
| SPORT PADS (1,400) | 0/0/0/1/0 | 6/4/5/6/8 | 0/0/0/1/0 |
| LIGHT SEATS (1,000) | 0/0/0/0/1 | 6/4/5/6/9 | 0/0/0/0/1 |
| SPORT ECU (900) | 1/0/0/0/0 | 7/4/5/6/9 | 1/0/0/0/0 |
| SPORT EXHAUST (900) | 0/1/0/0/1 | 7/5/5/6/10 | 0/1/0/0/1 |

**SPARRA RS** (class C; stock 3/2/4/4/7; ceilings 8/5/5/7/12; trim 0/1/1/0/0)

| cheapest first | line | levels after | gain |
|---|---|---|---|
| SPORT ECU (900) | 1/0/0/0/0 | 4/2/4/4/7 | 1/0/0/0/0 |
| SPORT EXHAUST (900) | 0/1/0/0/1 | 4/3/4/4/8 | 0/1/0/0/1 |
| LIGHT SEATS (1,000) | 0/0/0/0/1 | 4/3/4/4/9 | 0/0/0/0/1 |
| SPORT PADS (1,400) | 0/0/0/1/0 | 4/3/4/5/9 | 0/0/0/1/0 |
| WIDE WHEELS (1,500) | 0/0/1/0/1 | 4/3/5/5/10 | 0/0/1/0/1 |
| SPORT SPRINGS (1,800) | 0/0/0/0/2 | 4/3/5/5/12 | 0/0/0/0/2 |
| RACE MANIFOLD (2,600) | 1/1/0/0/0 | 5/4/5/5/12 | 1/1/0/0/0 |
| PORT + POLISH (3,400) | 2/0/0/0/0 | 7/4/5/5/12 | 2/0/0/0/0 |
| CLOSE RATIOS (4,000) | 0/1/0/1/0 | 7/5/5/6/12 | 0/1/0/1/0 |
| SPORT TYRES (4,200) | 0/0/1/1/0 | 7/5/5/7/12 | 0/0/0/1/0 |
| TURBO KIT (6,400) | 1/1/0/0/0 | 8/5/5/7/12 | 1/0/0/0/0 |

| dearest first | line | levels after | gain |
|---|---|---|---|
| TURBO KIT (6,400) | 1/1/0/0/0 | 4/3/4/4/7 | 1/1/0/0/0 |
| SPORT TYRES (4,200) | 0/0/1/1/0 | 4/3/5/5/7 | 0/0/1/1/0 |
| CLOSE RATIOS (4,000) | 0/1/0/1/0 | 4/4/5/6/7 | 0/1/0/1/0 |
| PORT + POLISH (3,400) | 2/0/0/0/0 | 6/4/5/6/7 | 2/0/0/0/0 |
| RACE MANIFOLD (2,600) | 1/1/0/0/0 | 7/5/5/6/7 | 1/1/0/0/0 |
| SPORT SPRINGS (1,800) | 0/0/0/0/2 | 7/5/5/6/9 | 0/0/0/0/2 |
| WIDE WHEELS (1,500) | 0/0/1/0/1 | 7/5/5/6/10 | 0/0/0/0/1 |
| SPORT PADS (1,400) | 0/0/0/1/0 | 7/5/5/7/10 | 0/0/0/1/0 |
| LIGHT SEATS (1,000) | 0/0/0/0/1 | 7/5/5/7/11 | 0/0/0/0/1 |
| SPORT ECU (900) | 1/0/0/0/0 | 8/5/5/7/11 | 1/0/0/0/0 |
| SPORT EXHAUST (900) | 0/1/0/0/1 | 8/5/5/7/12 | 0/0/0/0/1 |

**HALCYON C** (class B; stock 4/4/5/5/6; ceilings 8/8/9/9/11)

| cheapest first | line | levels after | gain |
|---|---|---|---|
| AERO KIT (3,600) | 0/0/1/0/1 | 4/4/6/5/7 | 0/0/1/0/1 |
| CARBON PANELS (4,500) | 1/1/0/0/0 | 5/5/6/5/7 | 1/1/0/0/0 |
| BIG DISCS (4,800) | 0/0/0/2/0 | 5/5/6/7/7 | 0/0/0/2/0 |
| RACE DAMPERS (5,600) | 0/0/1/0/2 | 5/5/7/7/9 | 0/0/1/0/2 |
| RACE CAMS (8,500) | 1/1/0/0/0 | 6/6/7/7/9 | 1/1/0/0/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 6/7/7/7/10 | 0/1/0/0/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 6/7/9/8/10 | 0/0/2/1/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 6/7/9/9/11 | 0/0/0/1/1 |
| INTERCOOLER (14,500) | 2/1/0/0/0 | 8/8/9/9/11 | 2/1/0/0/0 |

| dearest first | line | levels after | gain |
|---|---|---|---|
| INTERCOOLER (14,500) | 2/1/0/0/0 | 6/5/5/5/6 | 2/1/0/0/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 6/5/5/6/7 | 0/0/0/1/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 6/5/7/7/7 | 0/0/2/1/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 6/6/7/7/8 | 0/1/0/0/1 |
| RACE CAMS (8,500) | 1/1/0/0/0 | 7/7/7/7/8 | 1/1/0/0/0 |
| RACE DAMPERS (5,600) | 0/0/1/0/2 | 7/7/8/7/10 | 0/0/1/0/2 |
| BIG DISCS (4,800) | 0/0/0/2/0 | 7/7/8/9/10 | 0/0/0/2/0 |
| CARBON PANELS (4,500) | 1/1/0/0/0 | 8/8/8/9/10 | 1/1/0/0/0 |
| AERO KIT (3,600) | 0/0/1/0/1 | 8/8/9/9/11 | 0/0/1/0/1 |

**BISON V8** (class B; stock 6/6/4/4/3; ceilings 10/8/8/8/8; trim 0/2/0/0/0)

| cheapest first | line | levels after | gain |
|---|---|---|---|
| AERO KIT (3,600) | 0/0/1/0/1 | 6/6/5/4/4 | 0/0/1/0/1 |
| CARBON PANELS (4,500) | 1/1/0/0/0 | 7/7/5/4/4 | 1/1/0/0/0 |
| BIG DISCS (4,800) | 0/0/0/2/0 | 7/7/5/6/4 | 0/0/0/2/0 |
| RACE DAMPERS (5,600) | 0/0/1/0/2 | 7/7/6/6/6 | 0/0/1/0/2 |
| RACE CAMS (8,500) | 1/1/0/0/0 | 8/8/6/6/6 | 1/1/0/0/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 8/8/6/6/7 | 0/0/0/0/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 8/8/8/7/7 | 0/0/2/1/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 8/8/8/8/8 | 0/0/0/1/1 |
| INTERCOOLER (14,500) | 2/1/0/0/0 | 10/8/8/8/8 | 2/0/0/0/0 |

| dearest first | line | levels after | gain |
|---|---|---|---|
| INTERCOOLER (14,500) | 2/1/0/0/0 | 8/7/4/4/3 | 2/1/0/0/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 8/7/4/5/4 | 0/0/0/1/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 8/7/6/6/4 | 0/0/2/1/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 8/8/6/6/5 | 0/1/0/0/1 |
| RACE CAMS (8,500) | 1/1/0/0/0 | 9/8/6/6/5 | 1/0/0/0/0 |
| RACE DAMPERS (5,600) | 0/0/1/0/2 | 9/8/7/6/7 | 0/0/1/0/2 |
| BIG DISCS (4,800) | 0/0/0/2/0 | 9/8/7/8/7 | 0/0/0/2/0 |
| CARBON PANELS (4,500) | 1/1/0/0/0 | 10/8/7/8/7 | 1/0/0/0/0 |
| AERO KIT (3,600) | 0/0/1/0/1 | 10/8/8/8/8 | 0/0/1/0/1 |

**GLACIER X4** (class B; stock 6/4/7/6/6; ceilings 10/8/9/10/11; trim 0/0/2/0/0)

| cheapest first | line | levels after | gain |
|---|---|---|---|
| AERO KIT (3,600) | 0/0/1/0/1 | 6/4/8/6/7 | 0/0/1/0/1 |
| CARBON PANELS (4,500) | 1/1/0/0/0 | 7/5/8/6/7 | 1/1/0/0/0 |
| BIG DISCS (4,800) | 0/0/0/2/0 | 7/5/8/8/7 | 0/0/0/2/0 |
| RACE DAMPERS (5,600) | 0/0/1/0/2 | 7/5/9/8/9 | 0/0/1/0/2 |
| RACE CAMS (8,500) | 1/1/0/0/0 | 8/6/9/8/9 | 1/1/0/0/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 8/7/9/8/10 | 0/1/0/0/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 8/7/9/9/10 | 0/0/0/1/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 8/7/9/10/11 | 0/0/0/1/1 |
| INTERCOOLER (14,500) | 2/1/0/0/0 | 10/8/9/10/11 | 2/1/0/0/0 |

| dearest first | line | levels after | gain |
|---|---|---|---|
| INTERCOOLER (14,500) | 2/1/0/0/0 | 8/5/7/6/6 | 2/1/0/0/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 8/5/7/7/7 | 0/0/0/1/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 8/5/9/8/7 | 0/0/2/1/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 8/6/9/8/8 | 0/1/0/0/1 |
| RACE CAMS (8,500) | 1/1/0/0/0 | 9/7/9/8/8 | 1/1/0/0/0 |
| RACE DAMPERS (5,600) | 0/0/1/0/2 | 9/7/9/8/10 | 0/0/0/0/2 |
| BIG DISCS (4,800) | 0/0/0/2/0 | 9/7/9/10/10 | 0/0/0/2/0 |
| CARBON PANELS (4,500) | 1/1/0/0/0 | 10/8/9/10/10 | 1/1/0/0/0 |
| AERO KIT (3,600) | 0/0/1/0/1 | 10/8/9/10/11 | 0/0/0/0/1 |

**MERIDIAN GT** (class A; stock 7/7/8/7/8; ceilings 10/10/10/9/10)

| cheapest first | line | levels after | gain |
|---|---|---|---|
| RACE CAMS (8,500) | 1/1/0/0/0 | 8/8/8/7/8 | 1/1/0/0/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 8/9/8/7/9 | 0/1/0/0/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 8/9/10/8/9 | 0/0/2/1/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 8/9/10/9/10 | 0/0/0/1/1 |
| INTERCOOLER (14,500) | 2/1/0/0/0 | 10/10/10/9/10 | 2/1/0/0/0 |

| dearest first | line | levels after | gain |
|---|---|---|---|
| INTERCOOLER (14,500) | 2/1/0/0/0 | 9/8/8/7/8 | 2/1/0/0/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 9/8/8/8/9 | 0/0/0/1/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 9/8/10/9/9 | 0/0/2/1/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 9/9/10/9/10 | 0/1/0/0/1 |
| RACE CAMS (8,500) | 1/1/0/0/0 | 10/10/10/9/10 | 1/1/0/0/0 |

**NOVALUX S** (class A; stock 9/9/9/8/8; ceilings 12/10/11/10/10; trim 0/2/0/0/0)

| cheapest first | line | levels after | gain |
|---|---|---|---|
| RACE CAMS (8,500) | 1/1/0/0/0 | 10/10/9/8/8 | 1/1/0/0/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 10/10/9/8/9 | 0/0/0/0/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 10/10/11/9/9 | 0/0/2/1/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 10/10/11/10/10 | 0/0/0/1/1 |
| INTERCOOLER (14,500) | 2/1/0/0/0 | 12/10/11/10/10 | 2/0/0/0/0 |

| dearest first | line | levels after | gain |
|---|---|---|---|
| INTERCOOLER (14,500) | 2/1/0/0/0 | 11/10/9/8/8 | 2/1/0/0/0 |
| STRIPPED SHELL (12,000) | 0/0/0/1/1 | 11/10/9/9/9 | 0/0/0/1/1 |
| RACE COMPOUND (9,600) | 0/0/2/1/0 | 11/10/11/10/9 | 0/0/2/1/0 |
| LIGHT FLYWHEEL (9,000) | 0/1/0/0/1 | 11/10/11/10/10 | 0/0/0/0/1 |
| RACE CAMS (8,500) | 1/1/0/0/0 | 12/10/11/10/10 | 1/0/0/0/0 |

**AEGIR LM** (class S; stock 11/10/12/11/10; ceilings 12/11/13/12/11)

| cheapest first | line | levels after | gain |
|---|---|---|---|
| QUALI MAP (18,000) | 1/1/0/0/0 | 12/11/12/11/10 | 1/1/0/0/0 |
| VENTURI FLOOR (22,000) | 0/0/1/0/1 | 12/11/13/11/11 | 0/0/1/0/1 |
| CARBON BRAKES (26,000) | 0/0/0/1/0 | 12/11/13/12/11 | 0/0/0/1/0 |

| dearest first | line | levels after | gain |
|---|---|---|---|
| CARBON BRAKES (26,000) | 0/0/0/1/0 | 11/10/12/12/10 | 0/0/0/1/0 |
| VENTURI FLOOR (22,000) | 0/0/1/0/1 | 11/10/13/12/11 | 0/0/1/0/1 |
| QUALI MAP (18,000) | 1/1/0/0/0 | 12/11/13/12/11 | 1/1/0/0/0 |

## 2. A1-2 (HIGH) — overlap by lap time

Method: the auditor's — solo flying laps by `tools/fgt/field_sweep.py`'s own
("sweep") driver with the rivals parked at the green — in a scratch harness
that reuses `field_sweep.pad_for` and `park_rivals` and stops after the
first flying lap (identical to the later ones to ±0.01 s, the audit's
observation). Candidate levels were measured by writing the six rows the
levels select (VMAX, ACCROW, GRIPROW, AISPD, BRAKE, STEERROW) into the
race's car record at the green — verified: a PICO with a HALCYON C's rows
laps SUNSET BAY in the HALCYON's 47.75 s. **The final cars were then
measured as the catalogue makes them, on the final ROM** (SUNSET BAY, all
eight maxed cars and the four stock cars the audit had in another format):
every maxed lap equals its poked lap to the hundredth. Four circuits:
SUNSET BAY (event 6), SAKURA RING (event 2, the oval, fast), PINE RIDGE
(event 1, the long twisty one), RED MESA (event 4, fast).

What the driver measures (gradients at a HALCYON C's 4/4/5/5/6): +1 TOP
−2.8 % (SUNSET) … −4.6 % (RED MESA); +2 GRIP −1.7 % (SUNSET), −2.5 % (PINE),
−0.4 % (SAKURA, RED MESA); +1 ACC −0.25 %; +2 BRK, +2 HND ≈ 0 (PINE noisy:
the driver leaves the road differently). So the overlap is calibrated on
TOP and GRIP; BRK and HND levels are what a player feels in the turns.

**Stated rule** (held by `tests/test_fgt_tools.py
test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road`
against `tools/fgt/tuning_laps.json`, which carries each lap's levels so a
catalogue change turns it red): on every circuit, every car of class C and
B maxed within its list laps quicker than the slowest stock car of the next
class and slower than its quickest, to a tolerance of 0.5 % (none needs it:
all are strictly inside), and slower than every stock car two classes up; a
maxed class-A car is at most 0.5 % quicker than the stock AEGIR LM and
quicker than the stock NOVALUX S; the AEGIR LM maxed (works parts) is the
quickest car on every circuit.

| car | class | stock → maxed levels | SUNSET BAY stock / maxed | SAKURA RING stock / maxed | PINE RIDGE stock / maxed | RED MESA stock / maxed |
|---|---|---|---|---|---|---|
| PICO 13 | C | 2/1/3/3/5 → 7/5/5/6/10 | 54.63 / 46.02 | 49.67 / 39.80 | 71.95 / 63.30 | 53.32 / 42.62 |
| SPARRA RS | C | 3/2/4/4/7 → 8/5/5/7/12 | 51.80 / 45.93 | 46.75 / 39.72 | 68.78 / 63.70 | 50.17 / 42.53 |
| HALCYON C | B | 4/4/5/5/6 → 8/8/9/9/11 | 47.75 / 40.98 | 42.00 / 34.78 | 64.57 / 55.95 | 45.00 / 37.35 |
| BISON V8 | B | 6/6/4/4/3 → 10/8/8/8/8 | 45.53 / 41.15 | 38.32 / 34.72 | 62.35 / 56.27 | 41.33 / 37.42 |
| GLACIER X4 | B | 6/4/7/6/6 → 10/8/9/10/11 | 46.68 / 40.78 | 41.62 / 34.60 | 62.33 / 55.47 | 44.62 / 37.20 |
| MERIDIAN GT | A | 7/7/8/7/8 → 10/10/10/9/10 | 42.45 / 38.82 | 36.37 / 32.15 | 57.85 / 53.45 | 38.95 / 34.92 |
| NOVALUX S | A | 9/9/9/8/8 → 12/10/11/10/10 | 40.18 / 38.25 | 33.47 / 31.95 | 55.23 / 52.47 | 36.27 / 34.55 |
| AEGIR LM | S | 11/10/12/11/10 → 12/11/13/12/11 | 38.03 / 36.82 | 31.95 / 30.75 | 52.12 / 50.68 | 34.45 / 33.28 |

Margins, in % of a lap: for C and B, how much SLOWER the maxed car is than
the next class's quickest stock car, and how much QUICKER than its slowest
(both must be positive; the tightest is GLACIER X4 on PINE RIDGE, 0.4 %);
for A, the maxed car against the stock AEGIR LM (+ = slower):

| car | SUNSET BAY | SAKURA RING | PINE RIDGE | RED MESA |
|---|---|---|---|---|
| PICO 13 maxed vs stock B | +1.1 / 3.6 | +3.9 / 5.2 | +1.6 / 2.0 | +3.1 / 5.3 |
| SPARRA RS maxed vs stock B | +0.9 / 3.8 | +3.7 / 5.4 | +2.2 / 1.3 | +2.9 / 5.5 |
| HALCYON C maxed vs stock A | +2.0 / 3.5 | +3.9 / 4.4 | +1.3 / 3.3 | +3.0 / 4.1 |
| BISON V8 maxed vs stock A | +2.4 / 3.1 | +3.7 / 4.5 | +1.9 / 2.7 | +3.2 / 3.9 |
| GLACIER X4 maxed vs stock A | +1.5 / 3.9 | +3.4 / 4.9 | +0.4 / 4.1 | +2.6 / 4.5 |
| MERIDIAN GT maxed | +2.1 vs stock AEGIR | +0.6 vs stock AEGIR | +2.6 vs stock AEGIR | +1.4 vs stock AEGIR |
| NOVALUX S maxed | +0.6 vs stock AEGIR | +0.0 vs stock AEGIR | +0.7 vs stock AEGIR | +0.3 vs stock AEGIR |

## 3. Q1 — class S's works parts

QUALI MAP (ENGINE, 18,000 CR, +1 ACC +1 TOP, +35 hp), VENTURI FLOOR (AERO,
22,000 CR, +1 GRIP +1 HND), CARBON BRAKES (BRAKES, 26,000 CR, +1 BRK,
−14 kg) — `PARTS` :208–210, tier WORKS, class S only. AEGIR LM stock
11/10/12/11/10 → maxed 12/11/13/12/11 (ceilings ≤ 15; 2.8–3.8 % a lap):
the quickest car in the game on all four circuits. Pictures: new, original,
32 × 32, drawn in the badges' palette (chrome and gold, the class's colour)
in `art/fgt/ui/gen_tuning.py` (`quali_map`, `venturi_floor`,
`carbon_brakes`): a gold engine-map chip with its power curve, the
diffuser between the rear tyres, a dark carbon-ceramic disc with a gold
caliper. They live in the badges' sheet's second band (the parts' sheet is
full at twenty: 512 OBJ tiles = the car 64 + badges 64 + this band 64 +
twenty pictures 320): the four small badges moved to that band's first slot
(C B over A S), the works pictures fill the other three
(`engine/features/fgt_show/fgt_show.asm` :45–55 the layout's asserts,
`@sheet` :298 the two picture sources, `fgsh_mini_t` :385). ROM claim
`fgt_badges` 3,072 → 4,096 B (`engine/features/fgt_ui_rom/feature.toml`);
the OBJ VRAM claim is unchanged (512 tiles).

**A1-7, the list**: a car sees its class's own parts first, then — greyed,
the owner's "see what the next class opens" — the NEXT class's parts it
cannot take, and nothing from the classes below: C 11 + B's 9 greyed = 20
rows; B 9 (class A's list is inside B's, so no teaser); A 5 + S's 3 greyed =
8; S 3. No car: class C's list (`shop_rows` :321).

## 4. A1-3 (MEDIUM) — tests that see a single dead part

`tests/test_forge_gt_tuning_shop.py
test_every_part_bought_alone_raises_every_level_its_line_names` (:311): for
each of the 23 parts, the first car of a class it fits (PICO 13, HALCYON C,
MERIDIAN GT or AEGIR LM — none trimmed), stock, credits poked: the cursor on
the part's row, A. Reads: the career block (its bit set, its price taken),
`US_LV` (the resolved car: garage, preview and race read it) — must equal
stock + the part's whole line — and the five stat bars decoded from the
panel map in VRAM. **The auditor's P6 (PORT + POLISH zeroed in the ROM's
part table, the emitter line only) turns it red** (§9). Also new / changed:
`test_a_car_full_of_parts_stops_at_its_ceilings_in_the_garage_and_the_race`
(:345: ceilings = stock + list; the last part's preview is its whole line —
gain segments per bar = its line); `test_a_part_that_would_add_nothing_is_flagged_and_refused`
(:386); `tests/test_fgt_tools.py test_every_part_on_a_list_counts_whatever_was_fitted_before`
(:400: every car, every part, every subset of the rest of its list — the
gain is the line capped at the ceiling, never nothing, and the full line on
every untrimmed stat).

## 5. A1-4 (MEDIUM) — the HARD test split

`tests/test_forge_gt_round4.py`: `test_hard_is_not_won_with_the_starting_purse`
(:570) is an ordinary test (the purse's PICO 13 + SPORT EXHAUST + CLOSE
RATIOS, the late3 driver: 2nd or 3rd on HARD ROOKIE CUP 1, read from
US_RES_PLACE — it passes on the final ROM); only `test_hard_is_won_with_upgrades` (:590) stays
`xfail(strict=True)`. Plant H1 (§9) shows the live half can fail.

## 6. A1-8 / A1-9 (LOW) — the fits caption and the pictures

- A dim **FITS** caption left of the four small badges (`MN_FITS_ROW/COL`
  menu.asm:40, drawn in `shop_detail`; the shop test reads it off the text
  layer).
- Redrawn (`gen_tuning.py`): RACE CAMS (twin camshafts, four lobes each, gold
  sprockets), PORT + POLISH (a cylinder head's flank: a cast port beside a
  mirror-polished one), STRIPPED SHELL (a car's bare shell from the side,
  the cage through the empty windows, on stands), SPORT PADS (two large
  pads face on, friction blocks with their wear slots), LIGHT FLYWHEEL (a
  thick disc at an angle with its gold ring-gear teeth), RACE DAMPERS (a
  shock absorber alone: blue body, chrome shaft, eyes, red adjuster), AERO
  KIT (a rear wing on the tail of a car seen from behind — the car gives it
  scale). Looked at as a 1x sheet and at 4x (`<scratch>/art/parts_1x.png`,
  `parts_4x.png`) and on the console (the screenshots below): all read at 1x;
  VENTURI FLOOR is the weakest of the new three (a diffuser is an abstract
  shape) but reads as "the back of a car's floor" beside its tyres.

Screenshots (1x and 3x, from the final ROM; `<scratch>/shots/`): the tune
shop for a PICO 13 (TURBO KIT, and RACE CAMS greyed), a HALCYON C (RACE
DAMPERS, INTERCOOLER), a MERIDIAN GT (RACE COMPOUND, QUALI MAP greyed —
the next class's), an AEGIR LM (its three works parts), and the NO GAIN
guard (SPORT EXHAUST with the PICO's TOP and HND ceilings patched to stock:
no gain segments, no power/weight "after", NO GAIN); a 1x and a 4x sheet of
all 23 pictures (`<scratch>/art/parts_1x.png`, `parts_4x.png`). Looked at:
the badges, the fits row with its caption and the pictures read; nothing
overlaps text; the greyed rows read as unavailable.

## 7. Docs (A1-5, A1-10, A1-11)

- The record states lap-time evidence (§2) — design §1.1 carries the lap
  table and the rule; the stat-total table is gone.
- `docs/fgt/HANDOFF.md` §5: the stale byte-52 / SV_OPEN bullet removed.
- `docs/fgt/design.md` §2.4: the tags' art is uploaded on every load of the
  menu's screen (enter and each reload across backdrops), not "once"; the
  VRAM table's OBJ row describes the second band.
- **Save version 3** (`game/forge_gt/forge_gt.inc`:199): the lists were
  re-tiered and the part lines changed, so a mask means another car;
  `tests/test_forge_gt_frontend.py`'s previous-format test now builds a
  version-2 slot.

## 8. Tests, and what each reads

New or changed, and the region each reads (expectations from the catalogue
source, `tools/fgt/gen_game_data.py`, never from the ROM):

| test | reads |
|---|---|
| shop `test_the_shop_lists_the_class_then_the_next_class_and_shows_each_parts_picture[C,B,A,S]` | every row of the class's list: the name and its palette field on the BG3 map in VRAM (dim ⇔ the class cannot take it), the detail line, the FITS caption, OAM 3 (tile, palette — the works parts' from the badges' sheet), its 16 tiles in VRAM against the ROM blob, OAM 4..7 (tile per class, lit/dim), the screenshot's pixels on the first, last and three named rows; the cursor wraps from the last row to row 0 (no other part listed); the car's badge |
| shop `test_a_part_the_car_cannot_take_is_never_sold_for_it` | PICO 13: A on each of B's nine greyed parts — the career block in WRAM and all of cartridge RAM unchanged; TURBO KIT then bought: credits and mask |
| shop `test_every_part_bought_alone_raises_every_level_its_line_names` (new, A1-3) | 23 purchases through the pad: mask bit, credits, `US_LV`, the bars from the panel map |
| shop `test_a_car_full_of_parts_stops_at_its_ceilings_in_the_garage_and_the_race` | `US_LV` = ceilings = stock + list (with the list, and with every bit), the garage's bars (lit, tick, closed), the last part's preview (gain segments = its line), `US_GRID` car 0 in the race |
| shop `test_a_part_that_would_add_nothing_is_flagged_and_refused` (new) | the PICO's TOP and HND ceilings patched to stock in the console's ROM memory (`SnesPrgRom`, the table found by its bytes): SPORT EXHAUST's detail line NO GAIN, no gain segments, no ">" on the power/weight rows, A: career block and cartridge RAM unchanged; SPORT ECU still sold and counted |
| tools `test_no_part_is_dominated_and_no_kind_reads_as_stages` (changed) | per car's list and per kind (was: the whole catalogue) — see §12; and no negative level anywhere |
| tools `test_each_class_takes_the_tiers_its_factory_spec_leaves` (changed) | tiers per class, list sizes 11/9/5/3, prices by tier, every car's list its class's, `fgt_game.inc`'s fit bytes and ceiling records (pad bytes 0) |
| tools `test_every_part_on_a_list_counts_whatever_was_fitted_before` (new, replaces the stat-total ceilings test) | the mirror (`tests/fgt_model.levels`) over every subset of every list |
| tools `test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road` (new, replaces the stat-total overlap test) | `tools/fgt/tuning_laps.json`: levels against the catalogue, the stated band rules on four circuits |
| tools `test_only_the_s_car_nears_fifteen` (new) | ceilings ≤ 12 but the AEGIR's (≤ 15); a PICO with every part below a stock AEGIR's total |
| tuning `test_every_tick_follows_the_rows_the_cars_parts_select[aegir+works]` (was aegir+aero, a part S no longer takes) and the other nine sets | the ROM tick for tick against the mirror with the new lines |
| tuning `test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose` (changed) | RACE DAMPERS now gives the nose, not grip: the ordering assertion follows the catalogue |
| frontend: stat-bars preview, any order, costs its price, unaffordable, mph spelling, kg/lb, previous format (changed) | navigation by the class's rows; the bars preview SPORT EXHAUST (+1 TOP +1 HND, power and weight "after" figures; no LOST segments — no part lowers a level); the previous format is version 2 |
| round4 `test_hard_is_not_won_with_the_starting_purse` (split, live) / `test_hard_is_won_with_upgrades` (xfail strict) | US_RES_PLACE of whole races |


## 9. Fault plants

Each a one-line substitution in a build input (or, H1, a test input), the
named test run against it by its module's own build, the file restored and
its SHA-256 checked equal, stale .pyc cleared (`<scratch>/rem_plants.py`;
afterwards `make forge_gt` gives the final md5 again and `git status` shows
only this record, the paper-cut file and the test edits). Two first plants
were GREEN and were not faults their tests should see, so they were replaced
(recorded, not hidden): **F5** first reversed the class rows in `shop_rows`
itself — the tests derive their navigation from that same function, so they
followed it; the replacement reverses only the ROM's emitted rows. **H1**
first made the purse's car a stock HALCYON C — which does not win HARD
ROOKIE CUP 1 either: the replacement is a stock AEGIR LM, which wins.

| # | plant | file | test(s) | result | first failing line |
|---|---|---|---|---|---|
| P6 | PORT + POLISH zeroed in the ROM's part table (the emitter only) | `tools/fgt/gen_game_data.py` | test_every_part_bought_alone_raises_every_level_its_line_names | **RED** | E   AssertionError: PORT + POLISH |
| R1 | the shop's list holds every other part too (shop_rows) | `tools/fgt/gen_game_data.py` | test_the_shop_lists_the_class_then_the_next_class_and_shows_each_parts_picture[S] | **RED** | E   assert [20, 21, 22, 0, 1, 2, ...] == [20, 21, 22] |
| R2 | the ROM's ceilings one above the list (the emitter only) | `tools/fgt/gen_game_data.py` | test_a_car_full_of_parts_stops_at_its_ceilings_in_the_garage_and_the_race | **RED** | E   AssertionError: garage bar 0: (8, [8], 7, 0), ceiling 7 |
| R3 | shop_ok ignores the gain check | `game/forge_gt/scenes/menu.asm` | test_a_part_that_would_add_nothing_is_flagged_and_refused | **RED** | E   AssertionError: a part that adds nothing was sold |
| R4 | the preview's power/weight kept for a no-gain part | `game/forge_gt/scenes/menu.asm` | test_a_part_that_would_add_nothing_is_flagged_and_refused | **RED** | E   AssertionError: a power or weight gain shown for a part that adds nothing: ['  PRICE      900  ACC           ', '  PWR  78HP > 86  TOP           ' |
| R5 | the FITS caption not drawn | `game/forge_gt/scenes/menu.asm` | test_the_shop_lists_the_class_then_the_next_class_and_shows_each_parts_picture[C] | **RED** | E   AssertionError: assert '    ' == 'FITS' |
| R6 | a works part's picture in the parts' palette | `engine/features/fgt_show/fgt_show.asm` | test_the_shop_lists_the_class_then_the_next_class_and_shows_each_parts_picture[S] | **RED** | E   AssertionError: QUALI MAP: {'i': 3, 'x': 60, 'y': 36, 'tile': 132, 'pal': 3, 'prio': 3, 'hflip': False, 'vflip': False, 'large': True, 'shown': Tr |
| T1 | the ceilings one below the list everywhere | `tools/fgt/gen_game_data.py` | test_every_part_on_a_list_counts_whatever_was_fitted_before | **RED** | E   AssertionError: PICO 13 |
| T2 | TURBO KIT's line changed (the lap table no longer the catalogue's) | `tools/fgt/gen_game_data.py` | test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road | **RED** | E   AssertionError: SUNSET BAY: PICO 13 maxed was measured at [7, 5, 5, 6, 10], is now [7, 6, 5, 6, 10] |
| T3 | the race tier fits class S too | `tools/fgt/gen_game_data.py` | test_each_class_takes_the_tiers_its_factory_spec_leaves | **RED** | E   AssertionError: S |
| T4 | PORT + POLISH no more than the ECU (dominated in its kind) | `tools/fgt/gen_game_data.py` | test_no_part_is_dominated_and_no_kind_reads_as_stages | **RED** | E   AssertionError: PICO 13: PORT + POLISH (3400: (1, 0, 0, 0, 0)) is dominated by SPORT ECU (900: (1, 0, 0, 0, 0)) |
| T5 | a MERIDIAN GT that reaches TOP 13 | `tools/fgt/gen_game_data.py` | test_only_the_s_car_nears_fifteen | **RED** | E   AssertionError: MERIDIAN GT: (10, 13, 10, 9, 10) |
| F1 | the shop's preview is the car as it is (no gain shown) | `game/forge_gt/scenes/menu.asm` | test_stat_bars_show_the_car_and_preview_what_a_part_would_change | **RED** | E   AssertionError: bar 0: ['F', 'F', 'F', 'E', 'E', 'E', 'E', 'E', 'X', 'X', 'X', 'X', 'X', 'X', 'X', 'X'] |
| F2 | the save's magic word is the previous version's | `engine/features/fgt_save/fgt_save.asm` | test_a_slot_saved_by_the_previous_format_reads_as_new_game_and_is_overwritten | **RED** | E   AssertionError: assert (False) |
| F3 | the mph spelling not respelled | `tools/fgt/gen_game_data.py` | test_options_are_kept_with_the_career_and_mph_respells_the_tyres | **RED** | E   AssertionError: assert ['SPORT ECU',... RATIOS', ...] == ['SPORT ECU',... RATIOS', ...] |
| F4 | the preview's weight is the power's | `game/forge_gt/scenes/menu.asm` | test_every_weight_on_the_menus_is_in_the_careers_units | **RED** | E   AssertionError: tune shop, RACE CAMS (+0 kg) on a 1482 kg car, KG |
| F5 | the ROM's shop rows of a class in reverse (the emitter only) | `tools/fgt/gen_game_data.py` | test_parts_are_bought_in_any_order, test_a_part_costs_its_price_sets_its_bit_and_is_marked_fitted, test_an_unaffordable_part_is_refused_and_says_so | **RED** | E   AssertionError: assert (0 == 0 and 'RACE CAMS' in '                                \n                                \n   TUNE SHOP        @    90 |
| F6 | the FITS caption drawn a column right of its cell | `game/forge_gt/scenes/menu.asm` | test_menu_text_stays_inside_its_panels | **RED** | E   AssertionError: page 3 item 0: 'S' at row 9 col 5 is outside every panel: '  FITS                          ' |
| U1 | QUALI MAP zeroed in the ROM's part table | `tools/fgt/gen_game_data.py` | test_every_tick_follows_the_rows_the_cars_parts_select[aegir+works] | **RED** | E   AssertionError: tick 24: from before['SPD']=129 before['H']=49152 before['VD']=49152 before['SURF']=0 joy=8000 the model gives {'SPD': 138, 'SPF': |
| U2 | RACE COMPOUND's grip zeroed in the ROM | `tools/fgt/gen_game_data.py` | test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose | **RED** | E   AssertionError: tyres: the path pulled 0.0411; grip level 7 is 0.0454 |
| U3 | the ROM's ceilings at stock | `tools/fgt/gen_game_data.py` | test_a_tuned_car_covers_the_same_road_in_less_time | **RED** | E   AssertionError: the sector took 1214 ticks stock and 1214 fully tuned |
| U4 | BIG DISCS zeroed in the ROM's part table | `tools/fgt/gen_game_data.py` | test_brake_parts_shorten_the_stop | **RED** | E   AssertionError: stopping from 743: 70 texels stock, 70 with brakes |
| H1 | the purse's car a stock AEGIR LM (a car that wins) | `tests/test_forge_gt_round4.py` | test_hard_is_not_won_with_the_starting_purse | **RED** | E   AssertionError: the starting purse's car finished 1 |

## 10. Suites and gates

One module a process, one emulator process at a time (the machine's other
agents), `SF_MESEN_HOME` per process; every module on the final ROM
`b20e24916379b5620eff1d6a099a77bf`. Summary lines verbatim:

| module | summary line |
|---|---|
| test_forge_gt_tuning_shop.py | `10 passed in 101.39s (0:01:41)` |
| test_fgt_tools.py | `19 passed in 131.54s (0:02:11)` |
| test_fgt_ui_convert.py | `20 passed in 2.85s` |
| test_fgt_cars_convert.py | `16 passed in 4.65s` |
| test_fgt_sky_convert.py | `30 passed in 4.30s` |
| test_fgt_show_convert.py | `60 passed in 9.78s` |
| test_fgt_tracks.py | `44 passed in 22.67s` |
| test_forge_gt_tuning.py | first pass `2 failed, 20 passed in 513.33s` (the brakes and tyres tests' margins, set for phase 1's lines: see below); after the fix `22 passed in 526.53s (0:08:46)` |
| test_forge_gt_frontend.py | first pass `1 failed, 40 passed in 540.00s` (the FITS caption outside the text panels' test: see below); after the fix `41 passed in 447.47s (0:07:27)` |
| test_forge_gt_round4.py | `29 passed, 1 xfailed in 1448.67s (0:24:08)` |
| test_forge_gt_race_rules.py | `22 passed in 1433.77s (0:23:53)` |
| test_forge_gt_race_view.py | `26 passed in 514.05s (0:08:34)` |
| test_forge_gt_intro.py | `19 passed in 149.05s (0:02:29)` |
| test_forge_gt_audio.py | `7 passed in 202.53s (0:03:22)` |
| test_forge_gt_region.py | `11 passed in 610.93s (0:10:10)` |
| test_forge_gt_lines.py | `15 passed in 1827.67s (0:30:27)` |

392 collected: **391 passed, 1 xfailed** (the strict xfail is only
`test_hard_is_won_with_upgrades` now). The three first-pass failures were the
tests' own expectations against the new lines, fixed in the tests (the ROM did
not change): `test_brake_parts_shorten_the_stop` moved to the class-B car
(BIG DISCS, +2 BRK, measured 6 % shorter; margin 0.95 — a PICO's only brake
part is +1); `test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose`
— RACE COMPOUND is +2 GRIP now (was +3), the path's grip rises 10.6 %, margin
1.08 (was 1.12); `test_menu_text_stays_inside_its_panels` — the FITS caption
is a stated cell outside the panels (the badge row it labels is a row of
sprites on the showroom wall). Each was planted once after the fix (U2, U4,
F6: red).

Gates on the final tree: `make width-check tick-check time-check cleanroom
map-check register rail-registered` — each exit 0. `make microzero racer`:
`008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26` —
unchanged.

## 11. Impact on the events (phase 2's input)

Each event's class car (`field_design.CLASS_CAR`) maxed within its list, the
sweep's driver, whole races (`tools/fgt/field_sweep.py E --laps --car M
--parts <its list> [--hard] --frozen <final ROM>`). "Leader" = the pole
car's flag against the player's (+ ahead; "−" not home when the scene left).

| event (circuit) | class car, maxed | NORMAL | HARD |
|---|---|---|---|
| ROOKIE CUP 1 (SUNSET BAY) | PICO 13 7/5/5/6/10 | **1st** in 96.7 s, field not home | 2nd in 98.1 s, leader +1.53 s |
| ROOKIE CUP 2 (PINE RIDGE) | PICO 13 7/5/5/6/10 | **1st** in 131.5 s, field not home | 2nd in 133.1 s, leader +1.67 s |
| ROOKIE CUP 3 (SAKURA RING) | SPARRA RS 8/5/5/7/12 | **1st** in 124.0 s, field not home | **1st** in 125.0 s, leader 0.13 s behind |
| STREET CUP 1 (NEON HARBOR) | HALCYON C 8/8/9/9/11 | 2nd in 194.2 s, leader +6.85 s | 2nd in 193.8 s, leader +8.92 s |
| STREET CUP 2 (RED MESA) | BISON V8 10/8/8/8/8 | **1st** in 115.3 s, field not home | **1st** in 115.7 s, field not home |
| STREET CUP 3 (GRAND CIRCUIT) | GLACIER X4 10/8/9/10/11 | **1st** in 197.8 s, field not home | **1st** in 197.3 s, field not home |
| PRO TROPHY 1 (SUNSET BAY) | MERIDIAN GT 10/10/10/9/10 | **1st** in 158.8 s, field not home | **1st** in 158.3 s, field not home |
| PRO TROPHY 2 (SAKURA RING) | MERIDIAN GT 10/10/10/9/10 | **1st** in 132.4 s, field not home | **1st** in 131.7 s, field not home |
| PRO TROPHY 3 (NEON HARBOR) | NOVALUX S 12/10/11/10/10 | 2nd in 238.2 s, leader +14.93 s | 2nd in 237.9 s, leader +15.60 s |
| WORLD GP 1 (RED MESA) | NOVALUX S 12/10/11/10/10 | **1st** in 175.5 s, field not home | 2nd in 179.1 s, leader +3.02 s |
| WORLD GP 2 (PINE RIDGE) | AEGIR LM 12/11/13/12/11 | **1st** in 256.1 s, field not home | 4th in 261.9 s, leader +8.45 s |
| GRAND FINAL (GRAND CIRCUIT) | AEGIR LM 12/11/13/12/11 | **1st** in 350.1 s, field not home | 2nd in 352.8 s, leader +3.68 s |

Read for phase 2:
- NORMAL is won by the maxed class car in 10 of 12 (all but NEON HARBOR's
  two, 2nd, the leader 6.9 s and 14.9 s ahead) — as before the remediation.
- HARD: the maxed class-C car is 2nd in ROOKIE CUP 1 and 2 (leader +1.5 s,
  +1.7 s; was +9.5 s / +8.4 s under phase 1's ceilings) and **wins ROOKIE
  CUP 3** (SPARRA RS maxed; was 2nd, +9.9 s): the class-C ceilings are
  higher than phase 1's. HARD STREET CUP 2/3 and PRO TROPHY 1/2 still won.
- HARD's top end is now the hard part: the AEGIR LM's works parts give
  12/11/13/12/11 where phase 1's race kit gave 15/15/15/12/12, and HARD's
  rivals are stock + a tune step up to 5 with no ceiling — WORLD GP 1 2nd
  (+3.0 s), **WORLD GP 2 4th** (+8.5 s), GRAND FINAL 2nd (+3.7 s). Phase 2
  should hold the rivals to the same ceilings (or tune the HARD steps
  against the maxed laps in `tuning_laps.json`).
- What a new career brings to NEON HARBOR (round 4's `ALLOUT_REACH`, two
  parts) is weaker than before (race parts' lines are smaller), so those
  tests' premise (the quickest a new career brings) is now an upper bound.

## 12. Not done / for audit-2

- **The calibration driver.** The overlap is measured with the sweep's
  careful scripted driver (a floor for a careful player). Its laps barely
  feel BRK and HND, so the catalogue's BRK/HND levels are what a player
  feels in the turns more than what the lap table shows. Nobody has played
  the new lists by hand.
- **The dominance rule was narrowed** (`test_no_part_is_dominated_and_no_kind_reads_as_stages`):
  from "no part on the catalogue is matched or beaten on every stat by a
  cheaper one" to "… by a cheaper one of its own kind, on the same car's
  list". With every part counting in full and the whole list needed to max
  a car, a cheaper part of another kind with the same line is a price
  ladder (bought first, the dearer one still adds its line); and the
  lap-time budget a list may add (a TOP level is 2–5 % of a lap) leaves too
  few levels for eleven parts to all differ (e.g. PORT + POLISH and the ECU
  are both ACC; RACE MANIFOLD, TURBO KIT and RACE CAMS share +1 ACC +1 TOP).
  Audit-2 should judge whether that is acceptable or wants different
  prices.
- **Trims.** Four cars stop a level or two short of their list on TOP or
  GRIP (§1). On those cars a part whose trimmed stat is already at its
  ceiling adds only its other stat — the preview says so exactly (it is
  the car worked out again) — but its horsepower readout is the part's own,
  as in phase 1.
- **Rivals** are unchanged (no ceilings for them): HARD's top events are
  now harder for a maxed AEGIR than before (§11). Phase 2.
- **ALLOUT_REACH / HARD_UPGRADED** (round 4's "what a new career brings"):
  their part lines changed, so those cars are slower than when the cases
  were chosen; the NEON HARBOR tests still pass and are now upper bounds,
  the HARD-upgraded case still loses (xfail strict). Phase 2 should
  re-derive them from the new lists.
- **Art**: VENTURI FLOOR is the weakest of the three new pictures (a
  diffuser is an abstract shape); the seven redrawn pictures read at 1x on
  the console's screenshots.
- **The no-gain guard** is unreachable with the catalogue; its test patches
  the console's ROM memory (`SnesPrgRom`) — a test aid, never the game.
