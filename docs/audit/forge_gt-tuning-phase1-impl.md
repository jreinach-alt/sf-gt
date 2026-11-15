# SUPERFORGE GT — tuning phase 1: implementation record

Branch `claude/fgt-tuning` (from `claude/fgt-round4-int2` at `8f79ece8`, the
play-test integration: round 4's race side + menus / title / intro). For the
independent audit that follows: what the owner asked, what changed (file:line
at the final commit), the tests and what each reads, what was measured, and
the impact on the events (phase 2's starting point). Friction:
`docs/fgt/dx_paper_cuts_tuning1.md`.

## The owner's words (the spec)

1. *"It sounds like we could theoretically take the first car, keep throwing
   upgrades at it, and it could perform better than the best car. I don't
   think that's what we want. I think we should have a smaller list of
   available tuning options for a particular car, but there should be a cap
   on upgrades you can slap in before you have to go to the next class of
   car. … Some performance overlap between upgraded lower tier cars and the
   base version of the next tier, but you shouldn't be able to max out all
   the bars with the first car. Despite our best wishes, in real life,
   there's no way to turn your Honda Civic into a Ferrari."*
2. *"The next class of car in real life comes with some race parts already,
   like a turbo, ecu, etc., so, for that class, the cheap parts don't apply.
   I also feel like we've made the car class internal to our code but the
   player can feel but not see what that is. Should we consider adding
   visibility into that? When scrolling through the upgrades, maybe show
   sprites for what that component looks like, and add a class indicator to
   the display that shows what class of car it works for? I think we also
   need to add the class display to the dealer window as well, and, I want
   to use a fancier font styling for the class letter, not just our base
   font."*
3. Mid-sprint (the owner, through the coordinator): **drop save backward
   compatibility** — a save-format version, a slot of any other version read
   as empty (no migration, no clamping path for old data); remove the legacy
   paths and their tests (the first release's dash initials, the byte-52
   notes); a test that a previous-version slot reads as NEW GAME and is
   overwritten cleanly; the rule documented: bump the version whenever the
   save format or its meaning changes.

Measured before (the brief): every part fitted every car and stacked, only
15 bounded a level; a PICO 13 (class C, stock total 14) with all twenty
parts made 15/10/15/12/15 (67), at or above a stock AEGIR LM (class S,
11/10/12/11/10, 54) on every stat.

## 1. Parts by class (the tiering)

`tools/fgt/gen_game_data.py` — one source of truth:

- `PARTS` (`:179`): the last field was `needs` (a part that had to be fitted
  first; always −1 since the owner's "any order") and is now the part's
  **tier**. `TIERS` (`:225`) and `CLASSES` (`:224`); `fits`, `fit_mask`,
  `valid_parts`, `list_sum`.

| tier | price | parts | fits |
|---|---|---|---|
| STREET | 900–1,800 | SPORT ECU, SPORT EXHAUST, LIGHT SEATS, SPORT PADS, WIDE WHEELS, SPORT SPRINGS | C |
| SPORT | 2,600–6,400 | RACE MANIFOLD, PORT + POLISH, CLOSE RATIOS, SPORT TYRES, TURBO KIT — the engine and tyre pieces a class-B car leaves the factory with | C |
| CHASSIS (upper sport) | 3,600–5,600 | AERO KIT, CARBON PANELS, BIG DISCS, RACE DAMPERS — chassis work no factory does | C, B |
| RACE | 8,500–14,500 | RACE CAMS, LIGHT FLYWHEEL, RACE COMPOUND, STRIPPED SHELL, INTERCOOLER | B, A, S |

Per class: **C** street + sport + chassis (15 parts); **B** chassis + race (9);
**A** and **S** race (5). The sport tier is split by what a factory fits rather
than by price alone because the owner named the turbo (and ECU) as what the
next class "comes with": a B's list must not offer a turbo. (By price alone,
"upper sport" would have been CARBON PANELS / BIG DISCS / RACE DAMPERS /
TURBO KIT.) Stated rule: every street part is cheaper than every sport or
chassis part, and those cheaper than every race part (tested).

ROM: each part record's byte 6 (was `needs`, $FF) is the classes it fits, a
bit per class; byte 7 (was a pad) its tier index. Each car record's byte 7
(a pad) is its class index; the class letter stays at byte 5.

## 2. Per-car ceilings

`gen_game_data.py` `target_total` (`:255`) and `ceilings` (`:276`), stated
rules:

- **Reach**: a car fully upgraded within its list lands among the next
  class's stock cars — the class's cars ranked slowest first by stock total,
  spread evenly across the next class's stock totals, the k-th of n at
  lo + (hi − lo)(k + 1)/(n + 1), rounded half up. Class S has no class above:
  it takes everything its list gives, up to 15.
- **Character**: the gain from stock to that total is shared where the car is
  already strong — each stat's share of the car's stock total, never more
  than its list adds or than 15, what a stat cannot take shared again among
  the rest; largest remainder, lower stat first on a tie.
- **The ceiling is the level the maxed car reaches** — so the bar's cap mark
  is reachable and nothing past it is.

The generator prints the table on every build (`tuning_table`, `:320`):

| car | class | stock | maxed within its list = ceiling | list |
|---|---|---|---|---|
| PICO 13 | C | 2/1/3/3/5 (14) | 4/2/5/5/9 (25) | 15 |
| SPARRA RS | C | 3/2/4/4/7 (20) | 4/3/5/5/10 (27) | 15 |
| HALCYON C | B | 4/4/5/5/6 (24) | 7/7/8/8/10 (40) | 9 |
| BISON V8 | B | 6/6/4/4/3 (23) | 10/10/7/7/5 (39) | 9 |
| GLACIER X4 | B | 6/4/7/6/6 (29) | 9/6/10/9/8 (42) | 9 |
| MERIDIAN GT | A | 7/7/8/7/8 (37) | 12/12/12/8/10 (54) | 5 |
| NOVALUX S | A | 9/9/9/8/8 (43) | 12/12/11/9/10 (54) | 5 |
| AEGIR LM | S | 11/10/12/11/10 (54) | 15/15/15/12/12 (69) | 5 |

Targets met: maxed C 25 / 27 inside stock B's 23–29 (above the BISON's 23,
below the GLACIER's 29); maxed B 39–42 inside stock A's 37–43; maxed A 54 =
the AEGIR's stock total (the S "band" is one car, so the rule puts both A
cars exactly on it); only the AEGIR nears all 15s (every other ceiling ≤ 12).
Character: BISON V8 10/10 power and top, the class's least nose (5); SPARRA
RS the most nose of class C (10); GLACIER the grip car. **Note for the
audit / phase 2:** a maxed MERIDIAN GT's 12/12 ACC/TOP is above a stock
AEGIR's 11/10 on those two stats (total equal, 54; brakes 8 against 11) —
allowed by the brief's invariants (total and next-class ceilings), but a
straight-line advantage worth knowing about.

## 3. Kernel and save

- **The rule** — `game/forge_gt/scenes/menu.asm:684` `mn_mask_levels`:
  model + 24-bit mask → levels = clamp(stock + every masked part whose
  `fgt_part_tab` byte 6 has the car's class bit, 0, ceiling); `mn_caps`
  (`:764`) loads the ceilings (`fgt_car_ceil`, 8 bytes a car) into `US_MCAP`
  and the class bit into `US_MFIT` (both new menu WRAM, `state.toml`);
  `mn_slot_levels` falls into it with the slot's mask. It is the one place a
  player car's levels are made: garage, HOME / DRIVERS, the shop's preview,
  and the race's orders (`events_ok` → `US_GRID`). The rivals are unchanged
  (stock + their tune step, clamped at 15). Physics tables unchanged.
- **The shop** — `shop_fits` (`:1628`), `shop_mask` (`:1653`), `shop_item`
  (`:1685`: a part the car cannot take in the dim set, even under the
  cursor), `shop_detail` (`:1717`: the preview is the car worked out again
  with the part's bit set — exact, ceilings included; no preview for a part
  it cannot take; NOT FOR CLASS <x>), `shop_ok` (`:1871`: refused with the
  deny sound, nothing paid, nothing saved).
- **The save** — owner's decision (spec 3): `forge_gt.inc:193` the magic word
  is 'F' + `SV_VER` (byte 1) = `FGT_SAVE_VERSION` = 2 (the previous format
  had 'G': "FG"); `fgt_save.asm:15` `FGSV_MAGIC` and the checksum seed carry
  it, and an `.assert` keeps the version off 'G'. A slot of any other version
  fails the magic check → an ordinary empty slot (NEW GAME → NEW DRIVER; the
  first save writes the slot in the current format). Removed: the first
  release's "no initials → ---" path in `file_item`, the byte-52 notes
  (`forge_gt.inc`, design §3) and their test steps, the
  `test_a_career_saved_by_the_first_release_opens_as_driver_one` test.
  No "owned-but-invalid parts" handling was built: with the gate, a mask
  from before the class lists cannot reach the shop, and the shop never
  writes one. (A mask poked with race parts on a C — a test aid, never
  made by the game — counts them for nothing by the rule above; the shop
  lists them greyed and its detail line says FITTED, because the bit is
  set. Nothing reads that state in play.)
  Design §3 "The save format's version" states the rule: bump
  `FGT_SAVE_VERSION` whenever the format or any byte's meaning changes.

## 4. Class on screen

Art: **pixel art drawn in code**, `art/fgt/ui/gen_tuning.py` (committed with
its outputs `art/fgt/ui/src/class_badges.png` / `part_icons.png` + JSON; in
`make_all.sh`), converted by `tools/fgt/ui_convert.py` (two more OBJ sheets,
and `dim_palette` for the "not for this car" copies) into `fgt_badges.bin`
(96 tiles), `fgt_parts.bin` (320 tiles), `fgt_tags_pal.bin` (4 palettes).
The badge palette is `uipal.BADGE` (chrome ramp + two shades per class);
the parts use the 16 x 16 category icons' `uipal.ICON`.

- **The class badge** (32 x 32): a bold italic racing letter drawn for this
  game (13 x 16 face, sheared ¼), coloured as airbrushed chrome (sky white
  → dark horizon → warm ground → light), outlined and drop-shadowed, on a
  slanted chamfered plate with a chrome rim in the class colour (C green, B
  blue, A red, S gold, a darker livery split below a diagonal). 16 x 16
  versions for the "fits" row (white/light letter; a horizon does not read
  at 8 px).
- **The parts' pictures** (32 x 32, one each): ECU box with label and loom,
  a valve over a polished port, a camshaft with lobes and a gold drive gear,
  the turbo's snail with its hot side, an intercooler core, a silencer with
  its tip, a four-into-one manifold, two meshed gears, a drilled flywheel, a
  wheel on a wide tyre, a treaded tyre, a slick with a compound band, a coil
  spring, a coilover with its reservoir, two brake pads, a drilled disc with
  a red caliper, a bucket seat, a carbon-weave bonnet, a roll cage, a rear
  wing on its uprights.
- **Placement** (`engine/features/fgt_show/fgt_show.asm`): OAM 2 the badge at
  (8, 36); OAM 3 the picture at (60, 36); OAM 4..7 the four small badges C B
  A S at (44 + 16k, 70), lit (palette 1) where the part fits, dimmed
  (palette 2) where not. `fgsh_set` takes the badge in X (`menu.asm:815`
  `mn_show` derives it from the model: every page that shows a car shows its
  class — dealer, garage, tune shop, HOME, DRIVERS; none without a car);
  `fgsh_part` (`:172`) the part and its fits / dim flag (`menu.asm` `shop_tag`
  `:1852`; `menu_draw` clears it before every page's detail); `fgsh_tags`
  (`:238`) builds OAM 2..7 and the high table each tick; `fgsh_upload`
  (`:183`) loads the art (13,312 B, two DMAs on the scene's forced-blank
  channel) and palettes once in `fgsh_arm`.
- **The cap mark** (`engine/features/fgt_screen/fgt_screen.asm`): `fgsc_bar`
  takes the ceiling in `SC_CAP` (the DP scratch claim grew 12 → 14 bytes);
  `fgsc_segc` (`:343`) gives the capped segment a "+5" look (its gold tick)
  and later segments "closed" (4); the pair table is 9 x 9 (`:453`). Fourteen
  new panel tiles (`art/fgt/ui/gen_panels.py` `CAPPED`, appended after the
  existing ones: no index moved; 56 of the 64-tile panel budget). The dealer
  shows each car's ceilings too.

**Budgets** (design §2.4, "The menus"): VRAM 30,208 of 32,768 words (the OBJ
claim grew from 128 to 512 tiles; the allocator laid the menu out as it lays
out the title); CGRAM 144..207 new (four OBJ palettes), 208..255 free; OAM
0..7 (the claim's eight, unchanged: the car took two, six were parked); ROM
13,440 B in three new claims (packed by the allocator; `blob_order.py
--write` regenerated the claim sites). The upload runs under forced blank
with the NMI masked (`menu_load`), as every other menu upload.

## 5. Found on the way: a latent read past a ROM table

`fgsh_set` with model `FGSH_NONE` compared the caller's Y (noise at every
"no car" call site) with the paint shown, so it re-armed the palette upload
for model 255, and `fgsh_nmi` read `fgt_car_paints_bin + 255 * 32 + paint *
10`. With this branch's new blobs the paints moved to bank $7D and that read
crossed into work RAM ($7E:2D54, ten bytes): the walk's uninitialised-read
test (`test_no_uninitialised_memory_is_read_on_this_walk_through_every_page`)
went red. Fixed at the source (`fgt_show.asm:138`: "none" reads no paint).
Paper cut filed.

## 6. Tests, and what each reads

New module `tests/test_forge_gt_tuning_shop.py` (8 tests):

| test | reads |
|---|---|
| `test_the_shop_greys_what_the_class_cannot_take_and_shows_each_parts_picture[C,B,A,S]` | one car per class, cursor over all 20 parts: the row's glyphs and palette field on the BG3 map in VRAM (dim ⇔ not fits, from the catalogue's `fits`), the detail line's text and palette; OAM 3 (tile, palette 3/4, size, place) and its 16 tiles in VRAM against the ROM blob; OAM 4..7 (tile, palette 1/2 ⇔ fits); on four parts the screenshot — every opaque pixel of the picture and of each small badge, decoded from VRAM through CGRAM, at its place; the car's badge (below) |
| `test_a_part_the_car_cannot_take_is_never_sold_for_it` | PICO, A on each race part: the career block in WRAM and all of cartridge RAM unchanged; a sport part then bought: credits and mask |
| `test_a_car_full_of_parts_stops_at_its_ceilings_in_the_garage_and_the_race` | PICO with its 15 parts and with all 20 bits: `US_LV` = ceilings; the garage's bars from the panel map (lit to the ceiling, the tick on it, closed past it, no gain); the shop's preview of a part on capped stats gains nothing; `US_GRID` car 0's levels after entering an event = ceilings |
| `test_the_dealer_shows_each_cars_class_badge` | each of 8 cars: OAM 2 (place, size, class tile, palette 1, priority), its tiles in VRAM against the ROM, CGRAM 144..207 against the ROM palettes, the screenshot pixels; the bars' ticks at the car's ceilings and lit to its stock |
| `test_the_garage_shows_the_class_of_the_car_shown` | AEGIR then BISON then an empty slot: the badge follows (S, B, none — OAM 2..7 off the picture) |

Changed: `test_forge_gt_frontend.py` — `levels()` by the new rule;
`bar_segments` / `bar_cap` decode the new tiles; the bars test also checks
each bar's tick and closed segments; parts-in-any-order on a HALCYON C
(the race parts are B's); the kg / lb test with B parts and no preview for
a part a B cannot take; the debug round's parts valid for its cars; the
magic word from `FGT_SAVE_VERSION`; **new**
`test_a_slot_saved_by_the_previous_format_reads_as_new_game_and_is_overwritten`
(a slot as the previous format wrote it — "FG", its checksum good by that
rule — DRIVERS shows NEW GAME and the detail strip START A NEW CAREER; A goes
to NEW DRIVER; the career is new — starting purse, no car; the first save
writes the slot byte for byte the block, believed by the current rule; the
other slot untouched); removed the first-release test and the byte-52 steps;
the turntable readers take OAM 0..1 (`fgt_drive.show_opaque_box` too).
`tests/fgt_model.py` `levels()` restates the rule (tiers, ceilings), so the
tick-for-tick physics test checks the rows the NEW levels select.
`test_forge_gt_tuning.py`: the outcome tests run on what each car can now
be fitted with — engine on a PICO (ACC 2 → 4: 0.92 not 0.85), gearing (+10
km/h, not +20: TOP 1 → 2), brakes (0.90), tyres / suspension on a HALCYON C
(the PICO's tyres and suspension reach the same GRIP ceiling), the sector
(0.95: a fully fitted PICO is ~7 % quicker). `test_fgt_tools.py`: the
catalogue test reads the tier; **new** invariant tests
`test_each_class_takes_the_tiers_its_factory_spec_leaves`,
`test_a_maxed_car_lands_among_the_next_classs_stock_cars_and_no_further`,
`test_ceilings_are_what_the_cars_list_reaches_and_keep_its_character`.

Fault plants: §7. Suites and gates: §8. Impact: §9.

## 7. Fault plants

Each a one-line substitution in a build input (or the test mirror), the
named test run against it, the file restored and its SHA-256 checked equal
to the original (scratch `plants.py`; the ROM rebuilt clean after).

| plant | where | test | result |
|---|---|---|---|
| greyed rows drawn white | `menu.asm shop_item` `MT_DIM` → `MT_WHITE` | shop greys…[C] | RED: "PICO 13: RACE CAMS in palette 0" |
| a part sold anyway | `shop_ok` the fits check's `bcc @deny` → `nop` | never sold | RED: the career block changed |
| no ceiling clamp | `mn_mask_levels` `cmp a:US_MCAP, x` → `cmp #16` | stops at its ceilings | RED: `[10, 5, 11, 11, 14] == [4, 2, 5, 5, 9]` |
| badge in the dimmed palette | `fgsh_tags` `FGSH_PAL_BADGE` → `FGSH_PAL_BDIM` | dealer badge | RED: badge sprite `pal 2` |
| every badge class C | `mn_show` `jsr mn_class` → `lda #0` | garage badge | RED: "shows class 64, not S" |
| the save's magic not written | `fgsv_save` `sta … SV_MAGIC` → `nop` | previous-format slot | RED: the slot not believed after the first save |
| the cap tick at 15 | `fgsc_segc` `cpy z:SC_CAP` → `cpy #15` | stat bars (frontend) | RED: `[15] == [4]` |
| race parts fit C | `TIERS` RACE `"BAS"` → `"CBAS"` | tiers by class | RED |
| reach past the next class | `target_total` `(k + 1)` → `(k + 3)` | maxed lands among… | RED: "SPARRA RS maxed … 31 <= 29" |
| gains by list, not by strength | `ceilings` share `stock[i]` → `room[i]` | character | RED: BISON V8 maxed 10/8/8/6/7 |
| the mirror unclamped | `fgt_model.levels` `min(c, …)` → `min(15, …)` | tick for tick [pico+everything] | RED: tick 1 differs |

Three first plants were GREEN and were not faults the tests should see,
so they were replaced (recorded, not hidden): `(k + 2)` for the reach (it
stays inside the next class's band — the invariant allows it); shares
inverse to stock (the BISON's and SPARRA's extremes happened to survive);
and a mirror that counted every part (on a PICO with every part both rules
clamp to the same ceilings). The replacements above are the ones that
should — and do — go red.

## 8. Suites and gates

SUITES

## 9. Impact on the events (phase 2's starting point)

IMPACT

## 10. Screenshots, and an honest look

Taken from the final ROM (scratch, not committed): the dealer (PICO 13,
BISON V8), the garage (PICO with SPORT SPRINGS + RACE DAMPERS; BISON with
INTERCOOLER + CARBON PANELS), the tune shop with SPORT ECU, RACE CAMS
(greyed: NOT FOR CLASS C), TURBO KIT, WIDE WHEELS, SPORT SPRINGS, BIG DISCS,
AERO KIT highlighted on the PICO — its HND bar capped at 9, the tick on it —
and INTERCOOLER (fitted), LIGHT FLYWHEEL, RACE COMPOUND, RACE DAMPERS (the
preview stopping at the HND ceiling, 5), CARBON PANELS, STRIPPED SHELL on
the BISON.

Judged at 1x and 3x:
- **The badge** reads as a class emblem at a glance — the plate's colour
  carries the class before the letter does; the chrome letter (sky, dark
  horizon, warm ground) is legible at 1x and clearly not the base font. At
  16 px the chrome is dropped for white/light: the small badges' letters
  are legible, and dimmed ones read as "not this one". It is a 32 x 32
  sprite on a busy backdrop: it holds because of the black outline.
- **The pictures**: the turbo, intercooler, exhaust, manifold, gears,
  flywheel, wheel, the two tyres, the coil spring, the coilover, the brake
  disc with its caliper, the seat, the carbon bonnet and the wing read as
  what they are. Weaker: RACE CAMS (a shaft with lobes — reads as "a
  shaft" more than "a camshaft"), PORT + POLISH (a valve over a port: needs
  the name beside it), STRIPPED SHELL (a roll cage: right idea, thin at
  32 px), SPORT PADS (pads, but small). The dimmed palette makes a part
  the car cannot take visibly unavailable without hiding it.
- **The cap**: the gold tick and the hatched closed segments make a bar
  that stops visibly stop; on a PICO the hatch dominates the bars, which is
  the owner's point made plainly.

## 11. Not done / for the audit

NOTDONE
