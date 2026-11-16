# SUPERFORGE GT — tuning phase 1: audit-1

Independent audit of `claude/fgt-tuning` at `3c5202e0` (base `8f79ece8`,
`claude/fgt-round4-int2`) against the owner's words and the implementation
record `docs/audit/forge_gt-tuning-phase1-impl.md`. Research only: no code
changed. Scratch paths are `<scratch>/…` (transient). The auditor cannot
play the game or hear it; where a judgement needs hands on a pad, it says so.

## 0. Verdict

**REMEDIATE.** The mechanism the owner asked for is built, correct on the
console, and well tested where the tests look: parts are refused by class,
levels stop at per-car ceilings in the garage, the shop's preview and the
race's physics; the class badge is on every page that shows a car, in a
letter that is clearly not the base font; old saves read as NEW GAME. Every
suite is green on the claimed ROM (387 passed, 1 xfailed) and every gate is
clean. But the tuning model it ships does not yet do in *play* what the
owner asked:

- the ceilings sit so far below what a list adds that most of a class-C
  car's list does nothing — a SPARRA RS is at every ceiling with its six
  street parts (7,500 CR), and the whole SPORT tier (the turbo the owner
  named) never adds a level to any car that has them — yet the shop sells
  those parts, shows "+58 HP" for a turbo that changes nothing, and sells an
  AERO KIT that makes a capped car *slower* (A1-1, HIGH);
- the "overlap" is designed on stat *totals*, not on the road: a maxed PICO
  13 laps SUNSET BAY 7.6 % slower than a stock HALCYON C and 12.9 % slower
  than a stock BISON V8 (no overlap with class B at all), while a maxed
  MERIDIAN GT and a maxed NOVALUX S both lap quicker than a stock AEGIR LM
  (A1-2, HIGH);
- the suites cannot see a ROM fault that zeroes a class-C part (A1-3), and
  the strict xfail also swallows the HARD test's half that should still hold
  (A1-4).

Remediation list: §8.

## 1. Rebuild, suites, gates

- `make forge_gt` → `c13158ee625ad3468d97a14fd91f373e` (= the claimed ROM).
- Every forge_gt module one per process, two lanes (cap 2), each lane its
  own `SF_MESEN_HOME`, every module on that ROM (summary lines verbatim):

| module | summary line |
|---|---|
| test_forge_gt_tuning_shop.py | `8 passed in 42.86s` |
| test_forge_gt_lines.py | `15 passed in 2070.99s (0:34:30)` |
| test_forge_gt_region.py | `11 passed in 708.33s (0:11:48)` |
| test_forge_gt_tuning.py | `22 passed in 606.07s (0:10:06)` |
| test_forge_gt_audio.py | `7 passed in 220.22s (0:03:40)` |
| test_fgt_tools.py | `18 passed in 172.82s (0:02:52)` |
| test_fgt_ui_convert.py | `20 passed in 3.56s` |
| test_fgt_cars_convert.py | `16 passed in 5.96s` |
| test_fgt_sky_convert.py | `30 passed in 5.95s` |
| test_fgt_show_convert.py | `60 passed in 12.36s` |
| test_fgt_tracks.py | `44 passed in 29.65s` |
| test_forge_gt_race_rules.py | `22 passed in 1530.50s (0:25:30)` |
| test_forge_gt_round4.py | `28 passed, 1 xfailed in 1501.74s (0:25:01)` |
| test_forge_gt_frontend.py | `41 passed in 602.80s (0:10:02)` |
| test_forge_gt_race_view.py | `26 passed in 570.14s (0:09:30)` |
| test_forge_gt_intro.py | `19 passed in 160.24s (0:02:40)` |

  388 collected: **387 passed, 1 xfailed** — the claim reproduces, and every
  module ran on the final ROM (the record's rows on `3f3537c0` are
  superseded).
- Gates on the tree: `make width-check tick-check time-check cleanroom
  map-check register rail-registered` — each exit 0.
- `make microzero racer`: `008b19045c002c1026f87696e9350472`,
  `c6021c66b674d3a88c89db16f4708c26` — unchanged, as claimed.
- `art/fgt/ui/gen_tuning.py` re-run: the committed `class_badges.png` /
  `part_icons.png` (+ JSON) come back byte-identical; the ROM rebuilt from
  them is `c13158ee…`.

## 2. The owner's asks

### 2.1 "No way to turn your Honda Civic into a Ferrari" — **partial**

User-visible invariant re-derived: *a first car, given everything the game
will sell it, must not perform like the best car; each car stops at a cap
before the next class; and an upgraded car overlaps "some" with the next
class's base cars* — performance meaning what the player sees and feels:
the bars, and the car on the road.

**From the ROM, not the generator.** `<scratch>/romtabs.py` reads
`fgt_car_tab` (stock levels, class letter, class index), `fgt_car_ceil` and
`fgt_part_tab` (stats, fit bits, tier) straight from the ROM image and
applies the stated rule. Every car's maxed levels equal the ROM's ceilings
and the record's table (PICO 13 4/2/5/5/9 … AEGIR LM 15/15/15/12/12); every
fit byte matches the tier table (street / sport `0001`, chassis `0011`, race
`1110`); each class index matches its letter; the ceiling records' pad bytes
are 0. Unclamped, a PICO's 15 parts would give 10/5/11/11/14 and all 20
would give 16/10/15/12/16.

**On the console** (`<scratch>/scripts/maxpico.py`, the pad only — no poked
mask): a PICO 13 bought at the dealer, then A on each of the 20 parts in
list order with 200,000 CR. Each of the 15 class-C parts was charged exactly
its price and set exactly its bit; each of the 5 race parts was refused
(0 CR, mask unchanged); after every purchase `US_LV` equalled the stated
rule and the shop's preview just before equalled the result. Garage `US_LV`
4/2/5/5/9; entering ROOKIE CUP 1, `US_GRID` car 0 = 4/2/5/5/9, and the
race's own car record holds the ceilings' rows: `VMAX` 878 (TOP 2's row;
an unclamped TOP 5 would be 1043; a stock HALCYON's is 988, a stock
AEGIR's 1318), `BRAKE` 15 (unclamped 19). The physics runs on the clamped
levels. **✓**

**On the road** — solo flying laps of SUNSET BAY by the sweep's driver
(`field_sweep.py 6 --solo --laps --frozen`, the rivals parked; flying laps
were identical to ±0.01 s):

| car | class | levels | flying lap | tuning gain |
|---|---|---|---|---|
| PICO 13 stock | C | 2/1/3/3/5 | 54.63 s | |
| PICO 13 maxed | | 4/2/5/5/9 | 51.37 s | −6.0 % |
| SPARRA RS stock | C | 3/2/4/4/7 | 51.77 s | |
| SPARRA RS maxed | | 4/3/5/5/10 | 49.23 s | −4.9 % |
| HALCYON C stock | B | 4/4/5/5/6 | 47.75 s | |
| HALCYON C maxed | | 7/7/8/8/10 | 42.42 s | −11.2 % |
| BISON V8 stock | B | 6/6/4/4/3 | 45.52 s | |
| BISON V8 maxed | | 10/10/7/7/5 | 40.62 s | −10.8 % |
| MERIDIAN GT stock | A | 7/7/8/7/8 | 42.45 s | |
| MERIDIAN GT maxed | | 12/12/12/8/10 | 36.98 s | −12.9 % |
| NOVALUX S maxed | A | 12/12/11/9/10 | 37.33 s | |
| AEGIR LM stock | S | 11/10/12/11/10 | 38.03 s | |

- **The Civic is not a Ferrari:** a maxed PICO is 13.3 s a lap slower than
  a stock AEGIR and can light 3 of TOP's 16 segments. **✓**
- **Maxed C vs stock B — no overlap.** The record's "maxed C 25 / 27 inside
  stock B's 23–29" holds on stat totals only. On the road a maxed PICO is
  3.6 s a lap (7.6 %) slower than a stock HALCYON and 5.9 s (12.9 %) slower
  than a stock BISON (the B with the *lowest* total, 23, and the quickest
  stock B here); a maxed SPARRA is 3.1 % / 8.2 % slower. The reach rule
  ranks by total and the character rule puts a PICO's gain where it is
  already strong (HND 5 → 9), while TOP stays 2–3 against every B's 4–6.
  Tuning a C car is worth 5–6 % a lap; tuning a B or A car 11–13 %. (A maxed
  PICO, 51.37 s, is about a stock SPARRA, 51.77 s: the overlap there is
  within class C.) **✗** (A1-2)
- **Maxed B vs stock A:** maxed HALCYON 42.42 s ≈ stock MERIDIAN 42.45 s —
  the overlap the owner described; a maxed BISON V8 (40.62 s) is 1.8 s
  (4.3 %) quicker than a stock MERIDIAN. **✓ / generous** (by stats a maxed
  HALCYON is ≥ a stock MERIDIAN on all five, and a maxed BISON's 10/10
  ACC/TOP beat even a stock NOVALUX's 9/9).
- **Maxed A vs stock S (the flagged case):** a maxed MERIDIAN GT laps 1.05 s
  (2.8 %) quicker than a stock AEGIR LM; a maxed NOVALUX 0.70 s (1.8 %)
  quicker. Judgement: the owner allows "some performance overlap" between
  an upgraded lower tier and the *base* next tier, so a maxed A car near a
  stock S does not alone contradict him — he asked that the *first* car not
  max the bars, and it cannot. What does contradict "some overlap" is the
  pattern: class C does not reach class B, class B meets or beats the slower
  class A car, class A beats class S. The overlap is a by-product of stat totals, not a
  designed quantity. Not an owner question: his words settle the shape;
  the rule's numbers don't follow them (A1-2).
- **"A smaller list … a cap before the next class":** the cap is there and
  visible (the gold tick, hatched segments). The list is smaller for B (9)
  and A / S (5); for class C it is 15 of 20, and the ceilings make two thirds
  of it dead (A1-1).

### 2.2 "The next class comes with race parts already; the cheap parts don't apply" — **partial**

- Coherent and stated: class B takes neither the street tier nor the SPORT
  tier's engine and tyre pieces (turbo, head work, manifold, close ratios,
  sport tyres — what "a class-B car leaves the factory with"), so a B is
  never sold a turbo or an ECU; it takes the INTERCOOLER (it has a turbo)
  and the chassis work "no factory does" (AERO KIT, CARBON PANELS, BIG
  DISCS, RACE DAMPERS). That answers "why AERO KIT but not TURBO KIT" in the
  owner's own terms, and greyed rows with NOT FOR CLASS B say so on screen.
  **✓**
- A and S share the same five race parts. There is tuning left for S (the
  AEGIR's ceilings are the only 15s), but nothing that is S's own; whether S
  should have parts of its own is a design choice the owner's words do not
  settle (Q1).
- The tiering does not survive the ceilings: on the only class that can buy
  the SPORT tier, it never adds a level once the street parts are on (a
  SPARRA is at every ceiling with street parts alone; a PICO is one HND short,
  which a chassis part, not a sport part, closes most cheaply). The parts the
  owner named as what the next class "comes with" are, for the class that
  lacks them, dead money (A1-1).

### 2.3 Visibility — **✓ (small notes)**

Screenshots from the audited ROM (`<scratch>/shots/`): HOME with and
without a car, the dealer for all 8 cars, the garage for a C, B, A and S car,
the tune shop on a PICO for all 20 parts and on a HALCYON, MERIDIAN and
AEGIR for 4–5 parts each, DRIVERS, EVENTS, the race's first frames after
leaving the shop; contact sheets `sheet_parts_1x.png`, `sheet_parts_2x.png`,
`sheet_dealer_1x.png`, `sheet_pages_1x.png`, `sheet_shops_1x.png`; a SPARRA's
turbo preview `sparra_street_turbo_preview.png`.

- **The badge** (32 x 32): a bold italic chrome letter on a slanted plate in
  the class colour — unmistakably not the base font. At 1x C, A and S read
  without effort, and **B reads as B, not 8** (flat left stem, the blue plate
  helps). On a TV it is about two text rows tall. Correct class on all 8
  dealer cars, the garage (C, B, A, S), HOME and DRIVERS; none on EVENTS or
  with no car. ✓
- **The fits row** (four 16 x 16 C B A S): the lit badges read at 1x; the
  dimmed ones are dark letters on a dark plate — they read as "not these"
  more than as letters, which is their job. The row has no caption and sits
  under the part's picture near the car's own badge in the same style: a
  player will most likely read it right, but nothing but position tells
  "this car's class" from "the classes this part fits" (A1-8, LOW).
- **The part pictures** (1x and 2x): ECU (labelled), TURBO KIT, INTERCOOLER,
  SPORT EXHAUST, RACE MANIFOLD, CLOSE RATIOS, WIDE WHEELS, SPORT TYRES, RACE
  COMPOUND, SPORT SPRINGS, BIG DISCS, LIGHT SEATS, CARBON PANELS read as
  their component. Weak at 1x: RACE CAMS (a shaft), PORT + POLISH (a valve;
  needs the name), STRIPPED SHELL (a thin cage), SPORT PADS (two pads that
  could be anything) — the record's four — and three more: **LIGHT FLYWHEEL**
  (a drilled disc that reads as a wheel hub, next to WIDE WHEELS), **RACE
  DAMPERS** (a yellow block with a blue can; not obviously a damper), **AERO
  KIT** (a wing on uprights that reads as a dumbbell) (A1-9, LOW).
- **Glitches: none seen.** OAM 2..7 identical over 8 consecutive shop frames
  (no flicker); at most 4 sprites share a line on any menu page; leaving the
  shop for HOME parks OAM 3..7 (y 240, small) and keeps the badge; the race's
  first frame has OAM 0..7 parked and from the third on holds only the
  race's own sprites (no badge or picture survives into a race); no sprite
  overlaps text (badge (8,36), picture (60,36), fits row x 44..107 at y 70 —
  left of the list panel, above the turntable).
- The greyed list: an A or S car scrolls a 20-row list of which 15 rows are
  grey. The record's reason ("a player sees what the next class opens") fits
  a C car looking at race parts, not an S car looking at street parts (A1-7,
  LOW).

### 2.4 Saves — **✓**

- The version is the magic word's high byte (`'F' | FGT_SAVE_VERSION << 8`,
  version 2), which seeds the checksum; an `.assert` keeps it off 'G'. The
  test's previous-format slot is built right: magic "FG", the checksum by the
  old rule (`'F'|'G'<<8` + the words, checked against `8f79ece8`'s
  `fgsv_sum`). It reads as NEW GAME and the first save rewrites it in the
  current format (suite green; P4 red).
- Legacy removed: no dash-initials path in `file_item`; no byte-52 handling;
  `test_a_career_saved_by_the_first_release_opens_as_driver_one` and the
  byte-52 steps are gone (grep of `game/`, `engine/features/fgt_*`, the forge_gt tests,
  `tools/fgt/play.py`). **Leftover:** `docs/fgt/HANDOFF.md` §5 still carries
  the old bullet ("bytes 52..63 are spare (52 was round 4's first-build
  SV_OPEN; saves with it set load as any other)") next to the current one —
  stale and duplicated (A1-10, LOW).

## 3. Hardware discipline

- **The art upload** (`fgsh_upload`): two DMAs (3,072 + 10,240 B) on the
  claimed channel 0, DAS written before each (single-shot respected), VMAIN
  set, then the 128 B of palettes by CPU; called from `fgsh_arm` ←
  `menu_load`, which runs on the scene's enter and inside the reload tick's
  `@blank` path after `stz $4200` / `lda $4210`, with INIDISP forced blank
  committed a VBlank earlier, `$4200` restored to `$81` after. ✓ Size
  13,312 B ≈ 106,500 master cycles ≈ 0.30 frame. It runs on **every**
  reload (each page change across backdrops), not "once at the scene's
  enter" as design §2.4 says (A1-11, LOW). **Measured**
  (`<scratch>/scripts/measure8.py` + `reload.py`: the call removed, rebuilt,
  timed against the audited ROM, restored; rebuild back to `c13158ee…`): a
  reload holds the screen 15 frames with or without it; the reload tick
  already misses one VBlank going to the TUNE SHOP either way, and the
  upload adds one missed VBlank going to EVENTS (0 → 1). The screen is in
  forced blank throughout, so nothing shows; the frame count of the
  transition is unchanged. ✓
- **VRAM / CGRAM / OAM**: the allocator's menu scene: VRAM 30,208 / 32,768
  words, no overlap (`fgt_sh_chr` $0000–$2000, the backdrop from $2000);
  CGRAM 144..207 `fgt_sh_tpal` only, 208..255 free; OAM 0..7 `fgt_sh_oam`
  only. `fgt_show` is a menu-scene feature (the title and race scenes do not
  hold its claims) and no menu sprite reaches the race (§2.3). The second
  OBJ name table is contiguous: pictures at tiles ≥ 256 are verified pixel
  for pixel on screen by the shop test and look right in my shots. ✓
- **ROM**: 3,072 + 10,240 + 128 = 13,440 B ✓. Headroom left: 16,996 B of
  the 4 MB image (allocation report) — worth knowing before phase 2 or more
  art.
- **The fixed latent read** (`fgsh_set` with `FGSH_NONE`): fixed at the
  source, correct. **Siblings searched:** every new path that takes a model
  (`mn_class`, `mn_caps`, `mn_show`, `shop_fits`, `shop_detail`) is reached
  only with a validated model (`mn_cur_model` / `mn_slot_levels` range
  checks, the dealer's cursor, `mn_show`'s own `FGSH_NONE` test);
  `fgsh_tags` bounds `SH_BADGE` < 4 and `SH_PART` < 20 before indexing; the
  race masks `CAR_MODEL` with `and #7`; rivals' models come from the event
  tables. No other "no car" path reads past a table. ✓

## 4. Test strength

**The lowered margins.** With per-car ceilings every outcome test on a PICO
is saturated: ENGINE (ECU +1, PORT + POLISH +2, TURBO +2/+1) reaches ACC 4
with any two of its three class-C parts; GEARING reaches TOP 2 with any one
of three; BRAKES reaches BRK 5 with either part; EVERYTHING sits at the
ceilings with a third of the list. The tests still prove that each *group*
of parts matters (with head-room: e.g. the sector is 6 % quicker against a
5 % bar — so "each part class matters" is still proven), but **none can
see one part's effect vanish** — falsified by P6:
PORT + POLISH zeroed in the ROM's part table passes the engine, tick-for-
tick, sector and full-of-parts tests, and then **all 71 tests of
test_forge_gt_tuning, _tuning_shop and _frontend** (`71 passed in
1162.52s`). Before phase 1 the uncapped `pico+engine` tick-for-tick run
would have caught it. The tyres / suspension test moved to a HALCYON C,
where of each set only RACE COMPOUND and RACE DAMPERS fit: one part each.
(A1-3)

**Fault plants** (`<scratch>/scripts/plants.py`: one-line substitution,
`make forge_gt` by the module's own fixture, the named tests, the file
restored and its SHA-256 checked equal, stale `.pyc` cleared; afterwards
`git status --short` shows only this report and the paper-cut file, `git
diff --stat` is empty, and the rebuild is `c13158ee…`):

| # | plant | test(s) | result |
|---|---|---|---|
| P1 | `mn_mask_levels` class check `beq @next` → `nop` | full-of-parts; tick-for-tick [meridian+tyres+brakes] | full-of-parts **GREEN** (a PICO with all 20 bits clamps to the same ceilings); tick-for-tick **RED** (tick 151's heading differs) |
| P2 | `dealer_detail` `jsr mn_caps` → `nop` | dealer badge | **RED**: no ceiling ticks on the PICO's bars |
| P3 | `fgsh_tags` fits row `bcc :+` → `bcs :+` | shop greys [C] | **RED**: "SPORT ECU: class C badge in palette 2" |
| P4 | `FGSV_MAGIC` back to `'F' \| 'G' << 8` | previous-format slot | **RED** — at the test's own precondition (`believed(cur)`, line 971) rather than at "reads as NEW GAME"; it cannot pass the fault |
| P5 | ROM ceilings +1 for the PICO (emitter line only) | full-of-parts | **RED**: `[5, 3, 6, 6, 10] == [4, 2, 5, 5, 9]` |
| P6 | PORT + POLISH stats zeroed in the ROM part table (emitter line only) | engine sprint; tick-for-tick [pico+engine]; sector; full-of-parts — then three whole modules | **GREEN** (`4 passed`), then **GREEN** (`71 passed`) |
| P7 | `fgsc_segc` closed segment `lda #4` → `lda #0` | full-of-parts | **RED**: "garage bar 0: (4, [], 0, 0), ceiling 4" |
| P9 | the xfailed test's *first* assertion made impossible (`place == 99`) | that test | **XFAIL — reported as expected**: the strict xfail swallows a failure of the half that should still hold |

Six of the eight plants go red; P1's green half and P6 are the gaps.

**The xfail.** `xfail(strict=True)` is the right instrument for "this will
pass again after phase 2", but it is applied to a test with two claims, only
the second of which is expected to fail. Any failure satisfies an xfail, so
the first claim (the starting purse's car does not win HARD ROOKIE CUP 1 but
is on the podium) is now unguarded (P9). The record states "the purse's
PICO is 2nd on HARD" as still holding; nothing checks it. It hides nothing
else (the test has no other assertions). (A1-4)

## 5. Impact table (phase 2 input)

Reproduced with `field_sweep.py E --laps --car M --parts … [--hard]
--frozen` on the **final** ROM (the record's ran on `3f3537c0`, which
differs only in the menus' parked sprites):

| event | class car, maxed | setting | record | audit |
|---|---|---|---|---|
| ROOKIE CUP 1 | PICO 13 4/2/5/5/9 | NORMAL | 1st, leader 4.40 s behind | 1st in 107.7 s, flag `- - - - -4.40` |
| ROOKIE CUP 1 | PICO 13 | HARD | 2nd, leader +9.45 s | 2nd in 106.0 s, flag `- - -4.80 -3.58 +9.45` |
| STREET CUP 1 | HALCYON C 7/7/8/8/10 | NORMAL | 2nd, leader +13.27 s | 2nd in 200.7 s, flag `- - - - +13.27` |
| PRO TROPHY 1 | MERIDIAN GT 12/12/12/8/10 | NORMAL | 1st, field not home | 1st in 151.3 s, flag `- - - - -` |
| PRO TROPHY 3 | NOVALUX S 12/12/11/9/10 | HARD | 2nd, leader +11.08 s | 2nd in 233.4 s, flag `- - - - +11.08` |

All five rows reproduce to the hundredth (the simulation is deterministic).
**Trustworthy as measurements** — of one careful, non-defending scripted
driver, with the car maxed by the shop's own rule; the sweep's driver is a
floor for a careful player, as its docstring says. Two cautions for phase 2:
(a) the rows are "the class car maxed", the best case for each event's
class; a player arriving with a part-tuned car — or a maxed PICO in a class-B
event — is not covered; (b) because maxed C cars do not reach class B on
the road (§2.1), the ROOKIE → STREET step is a cliff: a maxed SPARRA is 3.1–
8.2 % a lap slower than STREET CUP's stock class cars. Phase 2 should
redesign the fields against the per-class lap times above, not against stat
totals.

## 6. Width and memory discipline (`git diff 8f79ece8 -- '*.asm' '*.inc' '*.toml'`)

- Width: every new routine is A16 / I16 in and out; the only A8 windows
  (`fgsh_upload`'s register writes and its palette loop) are opened and
  closed with `sep #$20` / `rep #$20` and carry a `WIDTH-RISK` note; every
  local label reached by a branch is on a path of the same width and
  re-annotated (`.a16` / `.i16`); `mn_mask_levels`' A16 read of part bytes
  6..7 masks the tier byte away with `and a:US_MFIT` (< 16); `fgsh_tags`
  writes the OAM high table's first *word* (OAM 0..7) and `fgsh_tick` ORs the
  car's bits in after. `make width-check` clean. ✓
- Memory: DP — `fgt_scr` 12 → 14 bytes (`SC_CAP`, written by `md_stats`
  before the single `fgsc_bar` call), `fgt_sh` 24 → 30 (asserted to fill the
  claim); WRAM — `mcap` / `mfit` scene-scoped in `state.toml`, in the
  low-RAM mirror (asserted); the save block unchanged in layout. All claims
  allocated without overlap (allocation report). ✓
- `shop_fits` and `mn_caps` rewrite `US_MCAP` as a side effect on every list
  row drawn; it is always the current car's ceilings, so harmless, but the
  dependency (the bars' cap mark read from a variable the list drawing also
  writes) is implicit (no finding).

## 7. Findings

| id | sev | finding | evidence | action |
|---|---|---|---|---|
| A1-1 | **HIGH** | Most of a class-C list is dead, and the shop sells it as if it were not. A SPARRA RS is at every ceiling with its six street parts (7,500 CR; four well-chosen parts, 5,100 CR, suffice); a PICO with five well-chosen parts (9,700 CR), after nine bought cheapest-first (17,100 CR), or after ten bought in list order — of its 15-part, 46,600 CR list. Bought in list order, a PICO's SPORT EXHAUST, RACE MANIFOLD, CLOSE RATIOS, SPORT PADS, BIG DISCS, LIGHT SEATS, CARBON PANELS and AERO KIT (22,800 CR) each add nothing. The SPORT tier — the turbo the owner named — never adds a level to a car with its street parts, and fits no other class. The preview still shows PWR "136HP >194" for a TURBO KIT that changes no bar; AERO KIT on a capped SPARRA *lowers* TOP 3 → 2 and is sold. Also on class A: a NOVALUX maxes on three parts; INTERCOOLER and STRIPPED SHELL then add nothing. | `maxpico.log` (per-purchase US_LV), `<scratch>/mincost.py`, `sparra_street_turbo_preview.png`; §2.1, §2.2 | Fix in phase 2's balance (with the owner's "smaller list"): size each class list so its parts sum close to its ceilings (or the ceilings to the list), so the cap is reached near the end of the list, not a third of the way in; never sell a part that adds nothing or only subtracts on this car (grey it as "AT LIMIT", or refuse) and do not show HP gains that cannot become levels. Add a catalogue invariant: every part on a car's list raises some level from any state reachable by cheaper parts — or state the intended number of "dead" parts. |
| A1-2 | **HIGH** | The overlap rule is on stat totals, and on the road it does not hold: maxed C cars do not reach any stock B (PICO −7.6 % / −12.9 %, SPARRA −3.1 % / −8.2 % against HALCYON / BISON); maxed B meets (HALCYON) or beats (BISON, −4.3 %) the stock MERIDIAN; maxed A *beats* stock S (MERIDIAN −2.8 %, NOVALUX −1.8 %). Tuning is worth 5–6 % a lap on a C car and 11–13 % on B and A. The record's "maxed C 25 / 27 inside stock B's 23–29" and "a maxed MERIDIAN … a straight-line advantage worth knowing" are true statements about stats that mislead about performance. | Solo-lap table §2.1 (`<scratch>/solo.log`) | Recalibrate the ceilings against measured lap time (the solo-lap sweep already exists) so each class overlaps the next by a stated, similar margin; or keep the stat rule and weight TOP / ACC. Record the per-class lap table as the phase-2 target. |
| A1-3 | MEDIUM | No test can see a single part's ROM effect vanish for class-C parts: every outcome test on a PICO is saturated by the ceilings, and the tick-for-tick runs on a PICO sit at the caps. P6 (PORT + POLISH zeroed in the ROM) passes all 71 tests of the three tuning-facing modules. | §4, P6 | Add a per-part test on the console: for each part, a car of a class it fits, in a state where that part is below every ceiling it touches, buy it and read `US_LV` against stock + its line (cheap: menu only, no race). |
| A1-4 | MEDIUM | The strict xfail covers both halves of `test_hard_is_not_won_with_the_starting_purse_but_is_with_upgrades`; the half that should still hold (the purse's car is on the podium and does not win HARD ROOKIE CUP 1) is unguarded — any failure, including that one, reads XFAIL. | P9 | Split the test: keep the purse half live; xfail(strict) only the upgraded half. |
| A1-5 | MEDIUM | The record's §2 and §9 present the overlap and the impact as healthy ("targets met", "too easy once a car is maxed") without lap times; the HARD ROOKIE → STREET step is a cliff on the road the stat table hides. | §2.1, §5 | Correct the record (or phase 2's brief) with the lap table. |
| A1-6 | LOW | A part fitted before its class could take it (a poked mask; never made by the game) shows FITTED in the shop while counting for nothing. | record §3; `shop_detail` | Accept (documented, unreachable in play). |
| A1-7 | LOW | An A / S car scrolls 15 grey rows of 20 to find its 5 parts; "see what the next class opens" applies only looking up, not down. | `sheet_shops_1x.png` | Owner-facing polish: list the car's own parts first, or hide the tiers below its class. |
| A1-8 | LOW | The fits row has no caption; "this car's class" (big badge) and "classes this part fits" (row) are told apart only by position. | §2.3 | A 3-letter caption ("FIT") or a frame; cheap. |
| A1-9 | LOW | Seven of twenty pictures are weak at 1x (RACE CAMS, PORT + POLISH, STRIPPED SHELL, SPORT PADS — the record's — plus LIGHT FLYWHEEL (reads as a wheel, next to WIDE WHEELS), RACE DAMPERS, AERO KIT (reads as a dumbbell)). | `sheet_parts_1x.png` | Second art pass on those seven if the owner wants; not blocking. |
| A1-10 | LOW | `docs/fgt/HANDOFF.md` §5 keeps the stale byte-52 / SV_OPEN save bullet beside the current one — the legacy note the owner asked removed. | HANDOFF.md §5 | Delete the stale bullet. |
| A1-11 | LOW | Design §2.4 says the tags' art is uploaded "once at the scene's enter"; it is uploaded on every backdrop reload (harmless: forced blank, NMI masked, no extra visible frame). | `menu_load` ← reload `@blank`; §3 | Correct the doc (or upload only when the art is not already in VRAM). |

**Owner question (only one the words can't settle):**
- **Q1** — Class S takes the same five race parts as class A. Should S have
  parts of its own (or none: a flagship is bought finished), or is the
  shared race tier what you want?

## 8. Verdict

**REMEDIATE** — the implementation is faithful to its own stated rules and
the console agrees with the generator everywhere, but the rules themselves
miss the owner's intent in play. Required before calling phase 1 done (or
explicitly carried into phase 2's brief, since phase 2 rebalances anyway):

1. **A1-1** — dead parts: make the lists and ceilings meet (or refuse /
   flag parts that add nothing on this car), and stop selling a part that
   only subtracts; drop the HP gain shown for a part that cannot raise a
   level (or cap HP alongside).
2. **A1-2** — calibrate the ceilings (or the overlap rule) by lap time, so
   C overlaps B "some" and A does not beat S outright; record the per-class
   lap table as the target.
3. **A1-3** — a per-part console test that a ceiling cannot saturate.
4. **A1-4** — split the HARD test so its live half is checked.
5. **A1-5, A1-10, A1-11** — record / doc corrections.

LOW items A1-6..A1-9 may be accepted or deferred.

Audit artefacts (transient scratch): suites `<scratch>/suites/`, screenshots
and contact sheets `<scratch>/shots/`, plants `<scratch>/plants.log`, solo
laps `<scratch>/solo.log`, impact rows `<scratch>/impact.log`, reload timing
`<scratch>/reload.log`, the console purchase walk `<scratch>/maxpico.log`.
