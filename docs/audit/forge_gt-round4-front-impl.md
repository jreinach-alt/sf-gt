# SUPERFORGE GT — round 4, front end: implementation record

Branch `claude/fgt-round4-front` (from `claude/forge-gt-next` at `75d530d9`).
For the independent audit that follows: what the owner asked, what changed
(file:line at the final commit), the tests and what each reads, what was
measured. Friction: `docs/fgt/dx_paper_cuts_round4_front.md`.

## The owner's requests (their words are the spec)

1. *"Switching to mph should also change from kg to lb on the weight menu."*
2. *"The title screen should be visually, a little flashier. What can we do
   here to spice that up?"*
3. *"I'd like our own version of the [classic 'secret code'] at the title
   screen. Something we can input that unlocks all cars and tracks."*

## 1. Weights in pounds

- `game/forge_gt/scenes/menu.asm:772` `mn_wt`: kg → the career's units. With
  OPT_MPH: lb = 2 kg + ((kg × 429125 + 2²⁰) >> 21), a shift-and-add over the
  kg's bits on the stack (the hardware multiplier belongs to a scene's ALU
  claim, per `fgt_text.asm`'s note). **The rule:** kg ÷ 0.45359237, rounded
  to the nearest pound, a half up. The constant was searched in Python and
  matches the exact rule (Fraction arithmetic) for every kg 0..4095; the
  first constant tried (144482 / 2¹⁶) missed 18 values below 4096 (e.g.
  887 kg), which is why it is 429125 / 2²¹. Heaviest weight reachable: BISON
  V8 1560 + TURBO KIT 18 + INTERCOOLER 12 + AERO KIT 14 = 1604 kg.
- `menu.asm:839` `md_stats` — the only place a weight is drawn (dealer,
  garage, tune shop, and HOME/DRIVERS through `home_detail`): the label
  `WT     LB` (`main.asm:343`) with mph, the total through `mn_wt` (`:859`),
  and the preview's after-total through `mn_wt` (`:887`). Both figures are
  totals converted on their own, so the preview's after is exactly what the
  garage shows once the part is on. There is no per-part weight figure on
  screen to disagree with them (the difference of two rounded totals can be
  a pound off a part's own converted weight; none is shown).
- OPTIONS' SPEED help gains a third line, `AND WEIGHS CARS IN LB`
  (`main.asm:335`, `menu.asm:2578`).

## 2. The title (`engine/features/fgt_title/`, `tools/fgt/title_fx.py`)

Built: a sweep across the logo, glints on the car, a glowing PRESS START.
Considered and not built, with costs and reasons: `docs/fgt/title_ideas.md`.

- `tools/fgt/title_fx.py` (new): from the CONVERTED title blobs and the art's
  own `art/fgt/ui/logo.py`, writes `fgt_title_fx.bin` (256 OBJ tiles: 48
  sweep sprites of the letters lit within their own ramp, three star frames,
  six glow sprites), `fgt_title_fx_pal.bin` (OBJ palettes 0..2),
  `fgt_title_band.bin` (the OBJ window words of every logo line at every
  band position, 2,756 B) and `fgt_title_fx.inc`. Run by
  `tools/fgt/stage_assets.py` after `ui_convert.py`; Makefile deps added.
- `engine/features/fgt_title/feature.toml` (new): OBJ chr 256 tiles, CGRAM
  128..175, OAM 0..57, a dma_init upload, one indirect HDMA channel on
  WH0..WH3 (mode 4), 32 B of WRAM tables, 22 B DP, reg claim OBSEL /
  WOBJSEL / WOBJLOG / TMW. ROM claims in `engine/features/fgt_ui_rom`.
  Composed by the title scene (`game/forge_gt/game.toml`), `FGT_FEATS`.
- `fgt_title.asm`: `fgti_arm` (:83: tiles, palettes, OBSEL, OBJ window =
  outside window 1 AND outside window 2, tables, channel staged, sprites
  parked), `fgti_tabs` (:141), `fgti_park` (:198), `fgti_disarm` (:231:
  window registers off, sprites parked — the menu writes neither),
  `fgti_nmi` (:252: the glow's 8 colours turned, every 4th frame),
  `fgti_tick` (:300: glow with the prompt, glints, sweep), `fgti_glints`
  (:377), `fgti_sweep` (:466: sprites placed on the sweep's first frame and
  parked on its last; one pointer into the band blob written into the back
  table, the scene manager's channel shadow pointed at it), `fgti_burst`
  (:556). Title wiring: `scenes/title.asm:20, 42, 54, 143`; NMI hook
  `main.asm:261`.
- Two measured facts the first build got wrong, now in the code's comments
  and `design.md` §3: a sprite's OAM y is the picture row of its first line
  (not the row above), and an HDMA table's first count N starts the next
  entry on picture row N.

Measured (US_LOAD_V, the line the main loop finished; 600 title frames;
`(load_v - 225) mod 262` = lines of work after VBlank began): before the
effects (ROM `78e5c826…`) 10–16 lines, the song-load frames 168; with them
13–27 lines, the song-load frames 173. No frame missed. A first version
that built the window table per line in the CPU cost up to ~51 lines on a
sweep frame; the ROM band blob made a sweep frame cost one pointer. The
scene's enter frame (screen dark) runs longer than before (8 KB upload).

Visual check (looked at): stills and GIFs of real emulator frames in the
scratch directory (paths in the final report), and the sweep's pixels
verified exactly against the model by the test.

## 3. The code

- **Sequence** (title only, each press alone): `← ↑ ↓ → ↑ ↓ → ↑ L R` — the
  five gears of an H gate on the d-pad, then the paddles
  (`scenes/title.asm:107` table, `:114` `title_code_tick`). A miss restarts
  the count (from one if the press is the code's first). START / A / B are
  not in it; no other page listens.
- **Feedback**: the final-lap fanfare (`SFX::final_lap`), `ALL CARS AND
  CIRCUITS OPEN` in the gold text set on row 24, a sweep and every glint at
  once (`fgti_burst`).
- **Effect** (`menu.asm:177` `mn_open`, called from `menu_page_enter` at
  `:169`): the next career to reach HOME this power-on — played from DRIVERS
  or begun on NEW DRIVER — gets SV_PROG = 11 (every event), its purse raised
  to 5,000,000 CR if lower (BCD compared as binary; `FGT_OPEN_CREDITS`,
  `forge_gt.inc:133`), SV_OPEN = 1 (save byte 52, `forge_gt.inc:131`), and is
  saved to its slot at once. The code is then spent (`US_CODE`,
  `state.toml:32`, cleared at boot `main.asm:561`). Mechanism chosen over
  "dealer prices 0": no dealer or sale code changes, no free-car resale
  loop, and the purse is visible on every page.

## Tests (`tests/test_forge_gt_frontend.py`, eight new; each fault-planted)

| test | reads | plant (one line unless said) → result |
|---|---|---|
| `test_every_weight_on_the_menus_is_in_the_careers_units` | BG3 text in VRAM (the WT row) on the dealer's 8 cars, the tune shop's 20 parts on a BISON with two parts, the garage after STRIPPED SHELL, in km/h and mph; expectations from `gen_game_data.py`'s catalogue, converted by Fraction | `mn_wt` rounding add `#(1 << 4)` → `#0` → PLANT_UNITS |
| `test_the_title_code_opens_one_career_and_the_battery_keeps_it` | DSP effect voices' envelopes; BG3 row 24 text and palette field; the save block and its cartridge-RAM slot (checksum by the record's rule); EVENTS details for all 12; a car bought; a second career; a power cycle | `sta f:US_CODE_LONG` → `nop` → PLANT_ARM |
| `test_a_wrong_or_partial_code_opens_nothing` | US_CODE, BG3 text, the new career's block — for 9 presses, a wrong press inside, the paddles swapped, two strays | `cmp a:title_code, x` → `cmp z:ES_INP_PRESS` → PLANT_ANY |
| `test_normal_title_and_menu_use_never_open_a_career` | as above after START, 400 seeded random non-START presses, the code's presses on DRIVERS / HOME / OPTIONS; the slot's byte 52 | `lda f:US_CODE_LONG` → `lda #1` (mn_open) → PLANT_ALWAYS |
| `test_the_title_sweep_lights_the_letters_in_a_moving_slanted_band` | screenshot pixels of rows 0..89 against the converted picture; OBJ VRAM vs `fgt_title_fx.bin`; CGRAM 128..159 vs the palette file | run pointer `+ 4` (half a record) → PLANT_BAND |
| `test_glints_pop_on_the_headlights_in_turn` | OAM 6..9 over 256 frames; headlight centroids computed from the converted picture | `FGTI_GLINT_GAP = 32` → `30` → PLANT_GAP |
| `test_press_start_glows_with_the_prompt_and_its_glow_turns` | OAM 0..5 vs the prompt in VRAM every frame; CGRAM 161..168 vs the palette file turned; screenshot pixels round the prompt | `sta z:TI_ROT` → `nop` → PLANT_ROT |
| `test_the_title_effects_fit_the_frame` | US_LOAD_V every frame for 600; the effects' own frame count | (three lines) a 3000-`nop` block after `inc z:TI_T` → PLANT_SLOW |

Every plant was made in the worktree, the named test run in its own
process (which rebuilt the ROM), and the committed file restored with `git
checkout`; `git status` was clean after all eight.

## Results

**Plants** (each test RED with its fault, then restored):

| plant | the failure |
|---|---|
| PLANT_UNITS | `dealer, PICO 13 (810 kg), LB: (1785, 'LB', None) == (1786, 'LB', None)` |
| PLANT_ARM | `opened(...)` False — the career was not opened |
| PLANT_ANY | the sequence with a wrong press inside armed the code |
| PLANT_ALWAYS | `assert (0 == 0 and not True)` — an ordinary career opened |
| PLANT_BAND | `frame 0: the lit pixels are not the letters inside two bands` |
| PLANT_GAP | `[30, 30, 30] == [32, 32, 32]` |
| PLANT_ROT | `the wave took only turns [0]` |
| PLANT_SLOW | `a settled title frame took 56 lines` (`<= 40`) |

**Suites** on the commit with the code and tests (`223489cc`, ROM md5
`d3a891f2f6f995e85f557180bcebff33`; the commits after it change docs only),
one module a process, in a frozen copy of that commit:

    test_forge_gt_frontend.py    39 passed in 597.02s
    test_forge_gt_race_view.py   26 passed in 870.73s
    test_forge_gt_tuning.py      22 passed in 860.37s
    test_forge_gt_race_rules.py  21 passed in 2039.42s
    test_forge_gt_audio.py        6 passed in 327.92s
    test_forge_gt_region.py      11 passed in 999.04s
    test_fgt_tools.py            12 passed in 7.02s
    test_fgt_cars_convert.py     16 passed in 25.36s
    test_fgt_sky_convert.py      30 passed in 24.22s
    test_fgt_ui_convert.py       20 passed in 15.11s
    test_fgt_show_convert.py     60 passed in 42.27s
    test_fgt_tracks.py           44 passed in 91.50s

307 tests: round 3's 299 and the eight new ones (frontend 31 → 39).

**Gates** (worktree at `223489cc`): `make width-check` 0 findings;
`tick-check` 0 new (four stamped `TICK: ok`); `time-check` 0 new;
`cleanroom` clean; `map-check` 0 new; `register` OK (208 dirs; the census
regenerated and a §3.1 serves row written for `fgt_title`); `rail-registered`
OK. Not run: `make gates`, `make microzero racer` (no kit file changed but
the Makefile's FGT lines and `docs/09`).

## Not done / open

- No dealer-price mechanism: the code raises the purse instead (reasons in §3).
- The code opens one career per power-on, the next to reach HOME; a player
  who wants a second opened career enters it again after a power cycle.
- Additive (colour-math) effects were not used: the title's TM is a raw claim
  in `fgt_screen` (paper cut). `title_ideas.md` lists what that would open.
- The final-lap fanfare is reused for the code; a sound of its own would mean
  a new effect in the TAD project and a re-export.
- Feel: nobody has looked at the title on a television. The GIF is
  emulator frames.

## Debug mode (the code's change, after audit-1)

**The owner:** *"Let's make a slight change to how that code works. Disable
saving and don't save the career. That makes it play like a true debug mode
where you have to buy the car you want to test out and upgrade it each
time."* And, for the on-screen notice (a redirect mid-sprint that replaced
the brief's "decide a clear indication"): *"Gray out the save option and have
it say debug mode. That's all you need to do for on screen notice."*

**Behaviour.** The code (unchanged: `← ↑ ↓ → ↑ ↓ → ↑ L R`, the fanfare, the
gold ALL CARS AND CIRCUITS OPEN, the burst) now starts a DEBUG session for
the rest of the power-on (`US_CODE`, cleared only at power-on/reset; no other
way out).

- **The battery is never written.** `engine/features/fgt_save/fgt_save.asm`
  `fgsv_save` (:57; the gate at :65) still stamps the block's magic and sum in
  work RAM but copies nothing to cartridge RAM while `US_CODE` is set;
  `fgsv_erase` (:134; gate :138) writes nothing. Both are the only writers of
  the battery claim, so every save point is covered at once: purchase, sale,
  part, change of car, option, result (`res_apply`), a new driver's initials,
  HOME's SAVE, HOME → DRIVERS.
- **Every career chosen opens, in RAM.** `scenes/menu.asm` `mn_open` (:178)
  is called from DRIVERS' A on a career (`file_ok`, :2276, after the slot is
  read) and from NEW DRIVER's finish (:2531): SV_PROG = 11 and the purse
  raised to 5,000,000 CR if lower. It no longer saves and the code is no
  longer spent; the `menu_page_enter` call (HOME, any arrival) is gone.
  - *An existing career:* its battery copy plus the opening; its own cars,
    parts, options and best places as saved. The battery copy is untouched.
  - *A new career:* a debug career that never reaches the battery; its slot
    stays as it was (NEW GAME on DRIVERS afterwards).
  - HOME → DRIVERS drops the session's career (DRIVERS reads every slot into
    the block); chosen again it opens afresh from the battery copy — cars and
    parts bought anew, as the owner asked.
- **On screen** (the owner's instruction, nothing more): HOME's SAVE row reads
  DEBUG MODE in the dim text set (FGT_TEXT_DIM, the one locked events use),
  `home_page` (:1005) drawing it before HOME's detail; `home_count` (:981)
  returns 5 so the cursor never lands on it (it wraps RACE..OPTIONS); HOME's
  `@save` (:1073) refuses with the deny sound should it ever be reached.
  SAVE is the menus' only explicit save option — every other save point is
  automatic — so it is the only row changed. Y (erase) on DRIVERS is refused
  with the deny sound (`file_erase`, :2292), as on an empty slot; its
  `Y:ERASE` hint is left as it is (no other notice, per the owner).
- **SV_OPEN dropped.** Byte 52 is spare again (`forge_gt.inc`: 52..63
  spare). It was only ever written, never read; a save with it set (round 4's
  first build) loads as any other — the test plants one and loads it.
- Title comment, `state.toml`'s `code` note, `design.md` §3 "The code",
  HANDOFF and `title_ideas.md` (A1-3: the sweep's NTSC/PAL seconds) updated;
  `design.md` also carries audit-1's A1-2 figures (settled title frames up to
  28 lines, the code-press frame 34, song-load frames 171–174).

**Tests** (`tests/test_forge_gt_frontend.py`; two new, two changed):

| test | reads | plant (one line) → result |
|---|---|---|
| `test_the_code_starts_a_debug_session_that_never_writes_the_battery` (new) | ALL 8 KB of cartridge RAM after every step vs a snapshot taken before the code; the save block in work RAM (purse, progress, garage records and part masks, best place, races run, options); BG3 text in VRAM (the gold line and its palette field, the purse, DRIVERS' rows, RESULTS); the DSP's effect voices. Driven: an existing career (saved with byte 52 = 1 and a good checksum) and a new one, each through buying a car, fitting a part, ROOKIE CUP 1 raced to the results (prize banked in RAM), an option changed; an erase tried on DRIVERS; the existing career chosen again (opens afresh: its one car, no results, its options); a power cycle (battery identical, the careers load byte-for-byte as before, `US_CODE` 0, SAVE back) and an ordinary save working again (the slot written, byte 52 kept) | `fgsv_save`'s `bne @out` → `nop` (PLANT_SAVES) → **RED** `existing career: buying a car wrote to the battery` |
| `test_save_reads_debug_mode_greyed_and_out_of_reach_in_a_debug_session` (new) | HOME's row 16 glyphs and every cell's palette field in VRAM; the cursor (`US_MCUR`) over 13 downs; the whole text layer; the battery — in an ordinary session (SAVE white, reachable, `>SAVE` gold, A saves: SAVED on row 26 and the slot holds the block) and a DEBUG one (DEBUG MODE, all ten cells the dim set, the cursor only 0..4 and the row never redrawn, no SAVE and no second DEBUG on screen, the battery unchanged) | `home_page`'s `lda #MT_DIM` → `lda #MT_WHITE` (PLANT_GREY) → **RED** `DEBUG MODE is not greyed: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]` |
| `test_a_wrong_or_partial_code_opens_nothing` (changed) | as before, `opened()` now "every event and ≥ 5,000,000" (no byte 52); plus the career is in its slot as ever | — |
| `test_normal_title_and_menu_use_never_open_a_career` (changed) | as before; the byte-52 check replaced by "the slot holds the career, believed" | — |

The old `test_the_title_code_opens_one_career_and_the_battery_keeps_it`
tested the behaviour the owner withdrew and is replaced by the first row.
Each plant was made in the worktree, the named test run alone in its own
process (rebuilding the ROM), and the file restored with `git checkout`;
`git status` was clean after both, and the rebuilt ROM's md5 matched.

**Visual check:** HOME in a DEBUG session (emulator frame) — DEBUG MODE in
grey under OPTIONS, the cursor on RACE, purse 5,000,000; looked at.

**Suites** on `4e4e82ba` (the code and tests; the commit after it is docs
only), ROM md5 `0b1dcbc899a8a7c526d3859c61b09a2c` (a clean `git archive`
copy built from nothing gives the same), one module a process, six at a time:

    test_forge_gt_frontend.py    40 passed in 694.96s
    test_forge_gt_race_view.py   26 passed in 698.51s
    test_forge_gt_tuning.py      22 passed in 697.11s
    test_forge_gt_race_rules.py  21 passed in 1480.73s
    test_forge_gt_audio.py        6 passed in 198.83s
    test_forge_gt_region.py      11 passed in 835.15s
    test_fgt_tools.py            12 passed in 2.66s
    test_fgt_cars_convert.py     16 passed in 7.13s
    test_fgt_sky_convert.py      30 passed in 7.30s
    test_fgt_ui_convert.py       20 passed in 7.46s
    test_fgt_show_convert.py     60 passed in 14.55s
    test_fgt_tracks.py           44 passed in 42.56s

308 tests (307 − the withdrawn code test + the two new; frontend 39 → 40).

**Gates** (worktree at `4e4e82ba`), all exit 0: `make width-check` 0
findings across 288 files; `tick-check` 0 new (352 held by the baseline);
`time-check` 0 new; `cleanroom` clean; `map-check` 0 new; `register` OK (208
dirs); `rail-registered` OK (43 rails, 10 sites). Not run: `make gates`,
`make microzero racer` (no kit file changed).

**Not done / open:** none of the brief's items. Out of scope and not built:
a way out of a DEBUG session other than power-off/reset. DRIVERS still shows
`Y:ERASE` on a career in a DEBUG session though Y is refused (the owner asked
for no notice beyond the SAVE row).
