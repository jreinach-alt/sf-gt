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
| `test_the_code_starts_a_debug_session_that_never_writes_the_battery` (new) | all of cartridge RAM (2 KB) after every step vs a snapshot taken before the code; the save block in work RAM (purse, progress, garage records and part masks, best place, races run, options); BG3 text in VRAM (the gold line and its palette field, the purse, DRIVERS' rows, RESULTS); the DSP's effect voices. Driven: an existing career (saved with byte 52 = 1 and a good checksum) and a new one, each through buying a car, fitting a part, ROOKIE CUP 1 raced to the results (prize banked in RAM), an option changed; an erase tried on DRIVERS; the existing career chosen again (opens afresh: its one car, no results, its options); a power cycle (battery identical, the careers load byte-for-byte as before, `US_CODE` 0, SAVE back) and an ordinary save working again (the slot written, byte 52 kept) | `fgsv_save`'s `bne @out` → `nop` (PLANT_SAVES) → **RED** `existing career: buying a car wrote to the battery` |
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

## Intro (the owner's power-on sequence)

**The owner** (first ask): *"The agent that worked on the title screen missed
the ask entirely. The art was fine, but, it's static, the game just loads to
that screen and you press start. Lets do this. At boot, fade in the SuperForge
logo from the public repo, then "Presents", then fade both out, then I want an
animation to bring in our title screen."* — then, before any code was written,
the storyboard that replaced it: *"Black screen, roll in the SuperForge logo
like it's a tire from off screen, then fade in a background layer with our
diagonal lines. Then fade that out and animate or transform the logo so it
morphs into the size of the tire's space in the center of our splash screen
while we fade in the rest of the SuperForge GT title screen, then in the last
frames, swap out the logo for the tire/rims."* PRESENTS was dropped; START
skips; the code works on the settled title; only at power-on.

**The invariant re-derived:** the screen never simply appears — every visible
thing arrives by motion or a fade (the emblem rolls, the card fades, the
emblem shrinks and moves while the picture fades), and what it arrives AT is
today's title, unchanged to the pixel, with its effects' clock starting as it
did when the title opened on them.

### What was built (file:line at the final commit)

- `tools/fgt/intro_fx.py` (new): the timeline (`model`, a record a frame,
  289 frames), the emblem's geometry read from the SVG (`svg_emblem`), the
  ring quadrant and disc frames by supersampled coverage (`ring_quadrant`,
  `disc`), OBJ palettes 3..7, the card's 15-colour palette, tiles and map
  (`card`), `fgt_intro.inc`. Run by `stage_assets.py` after `title_fx.py`.
- `art/fgt/ui/intro_card.py` (new, not a build step): the card PNG from the
  SVG (cairosvg 2.7.1, text at 4x, coverage averaged; lines drawn per pixel).
  `art/fgt/ui/src/superforge-logo.svg` (a copy of `origin/main`'s) and
  `art/fgt/ui/src/intro_card.png` committed.
- `engine/features/fgt_title/fgt_intro.asm` (new): `fgin_arm` (:73, OBJ
  palettes 3..7, TMW 0, state), `fgin_park` (:108), `fgin_tick` (:138: a
  record a frame; sizes staged; levels and BG2 via fgt_screen; C set when
  over), `fgin_skip` (:224), `fgin_place` (:239: eight OAM entries and their
  two high bytes, X9 for negative x), `fgin_nmi` (:403: a ring frame in four
  128-B rows, a disc frame in two 64-B rows, DAS re-armed every row).
- `engine/features/fgt_screen/fgt_screen_fade.asm` (new, included by the
  title only): `fgsc_card_arm` (:48, card tiles after the panel tiles, map,
  BG2SC, CGRAM 0..127 black), `fgsc_card_off` (:91), `fgsc_fade_card`
  (:109), `fgsc_fade_image` (:144), `fgsc_scale` (:182, a 17 x 32 table, :31),
  `fgsc_fade_nmi` (:236, one 256-B GP-DMA to CGRAM; BG2SC).
- `engine/features/fgt_title/fgt_title.asm:141` `fgti_restart`: the effects'
  clock (and TMW) as `fgti_arm` left it, called by the arm and by the settle.
- `game/forge_gt/scenes/title.asm`: enter `:21` `:24`; tick `:66` (the intro
  first, `title_settle` `:53` when it is over); exit parks the emblem `:46`.
  `game/forge_gt/main.asm:268-269`: the title's NMI hook.
- Claims: `fgt_title` OBJ chr 256 -> 512 tiles, CGRAM 176..255, OAM 60..67, a
  VBlank channel (640 B), DP 28 B; `fgt_screen` panel chr 64 -> 160 tiles, a
  card tilemap, a 256-B WRAM palette buffer, a VBlank channel on CGDATA
  (256 B), DP 4 B; `fgt_ui_rom` six blobs, 26,304 B (window 123, newly opened).
  `docs/09_feature_register.md` census regenerated, three serves rows.
- `tools/fgt/play.py:137` `pass_intro` (START a few frames in; a no-op once
  the intro is over) and `boot_to_home` through it; the frontend and audio
  modules' title paths skip it first (`tests/test_forge_gt_frontend.py`,
  `tests/test_forge_gt_audio.py`).

### Decisions

- **The emblem rolls, not the card.** The SVG (`art/fgt/ui/src/superforge-logo.svg`,
  a copy of the kit's `.github/superforge-logo.svg` on `origin/main`) is a
  400x140 card; it does not read as a tyre. Its emblem (a ring and four
  discs) does, and the rest of the card is the "background layer" that fades
  in behind it.
- **"Our diagonal lines"** = the SVG's own background lines (the clearest
  match: they are diagonal and they are the logo's background; the GT logo's
  speed bars are horizontal and belong to the title that fades in later).
  Extended to the whole screen, drawn 1 px at 45 degrees every 24 px (the
  SVG's 0.4 px at 44 degrees, 27 px apart, would be lost at SNES resolution
  and would not tile). Stated deviation.
- **Technique: sprites, rotation by moving the discs.** A ring and a disc are
  rotation-invariant, so rotating the emblem is placing four disc sprites on
  a circle: exact angle = distance / radius, any angle, no rotated art. Mode 7
  was rejected (one layer: the picture could not fade in round the emblem on
  its lines); pre-rendered rotations were rejected for ROM.
- **The wheel:** the front wheel at the picture's centre, rim centred on the
  corner (145, 132), 17 x 32 px (measured from the converted picture; the
  test measures it again).
- **The swap:** three frames of the emblem white (OBJ palette 7), then the
  sprites parked over the art's own wheel. No sound added: the storyboard has
  no slam, and an effect of its own would need a TAD re-export.
- **START, A or B** skip (the title's three keys); the press is spent.

### Tests (`tests/test_forge_gt_intro.py`, new, 16; each fault-planted)

| test | reads | plant (one line unless said) -> result |
|---|---|---|
| `test_the_emblem_rolls_in_from_off_screen_turning_by_the_distance_it_travels` | OAM 60..67 every frame of the roll: the centre from the quadrants (positions, flips, size), each disc's angle about it vs (x - rest) / radius, the square, the total turn | `lda f:FGIN_TL + 8, x` -> `+ 8 + FGIN_CARD0 * FGIN_REC` (the discs held at the rest angle: a slide) -> `frame 0: turned 0.00 rad at x -109; rolling without slipping says -12.21` |
| `test_the_emblem_is_the_svgs_ring_and_discs_in_vram_cgram_and_on_screen` | CGRAM 176..255 vs `fgt_intro_pal.bin`; OBJ VRAM (ring quadrant, disc) every roll frame vs the blob; at rest the screenshot's disc pixels in the SVG's colours at the OAM places, and every opaque ring pixel from VRAM drawn in its colour | `cpx #(ES_C_FGT_TI_IPAL_WORDS * 2)` -> `cpx #(ES_C_FGT_TI_IPAL_WORDS)` -> `At index 40 diff: 22149 != 0` |
| `test_the_logos_card_with_its_diagonal_lines_fades_in_behind_it_and_out` | CGRAM 0..127 every frame (palette 1 = the card's at an exact level, every other colour 0; up, a second at 16, down); OAM (the emblem still); card tiles and map in VRAM vs the files; the hold's screenshot vs the card decoded from them outside the emblem; the plain rows' line pixels all on one (x + y) mod 24 phase | `jsr fgsc_fade_card` -> `nop` -> `the card never reached its full colours: levels [0]` |
| `test_the_emblem_shrinks_onto_the_front_wheel_while_the_title_fades_in` | the rim measured from the converted picture; OAM centre every morph frame (closing, ending on it); the ring's opaque extent decoded from VRAM (shrinking, ending at the rim's radii +-1); CGRAM 0..127 = the picture's palette at a level climbing 0 -> 16, with >= 40 frames of motion inside the fade | `cmp z:IN_IL / beq :+` -> `bra :+` -> `the title's levels: [0, 0, ...]` |
| `test_the_emblem_is_swapped_for_the_wheel_and_the_title_is_todays` | OAM palette 7 on all eight (the flash), then parked for 100 frames; the settled screenshot at effect frame 125 vs the converted picture (every pixel); effect frames 200, 260, 330, 400 of the whole intro vs a skipped one | `jsr fgin_park` (the end) -> `nop` -> `the emblem is still in OAM` |
| `test_start_skips_the_intro_from_any_point_to_the_settled_title` (x7: START at 2, 45, 95, 150, 230, 286; A at 120) | the intro frame, OAM parked, CGRAM 0..127 = the blob, 60 frames still on the title, the screenshot at effect frame 125 vs the picture, a second START -> DRIVERS | `and #(JOY_START \| JOY_A \| JOY_B)` -> `and #0` -> `start at 95 did not skip` |
| `test_the_code_works_after_a_skip_and_after_the_whole_intro_but_not_during_it` | US_CODEI after the skip; US_CODE and the gold line (VRAM row 24) after the code on a skipped and on a full intro; the intro frame after the code's presses made during the intro, US_CODE / US_CODEI after it | `and #(JOY_START \| JOY_A \| JOY_B)` -> `... \| JOY_LEFT` -> `the code's presses moved the intro to 289` |
| `test_the_intro_plays_only_at_power_on` | game.toml: the first scene is the title, no edge leads to it; the console powers on into intro frame < 8 | an `[[edge]] menu -> title` (four lines) -> `an edge leads back to the title` |
| `test_every_frame_of_the_intro_fits_the_frame` (x2: ntsc, pal; `tests/fgt_intro_probe.py` in its own process per region) | the region flag; the intro frame +1 every frame to 289, then the effects' frame count +1 every frame for 300; US_LOAD_V | a 14,000-iteration `dey` loop after `jsr fgin_place` (three lines) -> `At index 29 diff: 30 != 31` (a frame missed) |

Every plant was made in a copy of the worktree (the tree copied with its
`build/`, the plant applied, the named test run in its own process, which
rebuilt the ROM there); the worktree itself was never planted, so nothing
had to be restored. A first frame-cost plant (3,000 `nop`s, the previous
round's) broke the build with a branch out of range and was replaced.

Changed tests: `test_title_image_tiles_map_and_palette_reach_the_ppu` now
waits out the WHOLE intro (the palette it compares is the intro's end);
the other title tests, `to_drivers`, the code tests and
`test_the_music_fades_out_with_the_screen_and_is_never_cut` skip it first;
`test_start_pressed_while_the_title_song_loads_gives_the_same_menu` presses
START twice (skip, leave) at each moment.

### Measured

**Settled title vs the pre-intro ROM.** The ROM of `c27a7460` (md5
`0b1dcbc899a8a7c526d3859c61b09a2c`, rebuilt from `git archive`) and this
one, the same script on each: a screenshot at each effect frame 20, 27, ...,
419 (58 frames: the sweep, the glints, the glow's turns, the prompt's blink).
After the whole intro and after a skip at frame 40, all 58 are pixel-identical
to the old ROM's. (Not committed as a test — the old ROM is not in the tree;
the committed tests compare with the converted picture and full vs skip.)

**Frame cost** (US_LOAD_V, every frame; lines of work after VBlank began;
`tests/fgt_intro_probe.py` and the scratch measurement agree):

| | NTSC (of 262) | PAL (of 312) |
|---|---|---|
| black (the song loading) | 170–172 | 169–171 |
| roll | 19–184 | 19–182 |
| card | 19–44 | 19–44 |
| morph | 19–122 | 19–120 |
| flash | 19–20 | 19–20 |
| settled title (600 frames) | 13–28 | 13–28 |
| frames missed | 0 | 0 |

The roll's 184 is its first frame (the song's last load slice and the first
ring upload); a morph frame that rebuilds the 128 picture colours at a new
level costs about 100 lines. VBlank DMA declared: 1,952 B a frame in the
title (OAM 544, text 512, palette 256, emblem 640), of 5,952.

**ROM** 26,304 B of new claims (4,016,412 of 4,030,464 B in the opened
windows; 14,052 free there, windows 124..125 unopened). **VRAM** 30,208 of
32,768 words in the title.

### Visual check (looked at)

Every frame of power-on to the settled title, real emulator frames: a GIF
and contact sheets in the scratch directory (paths in the final report).
The roll reads as a tyre — the discs swing round as it travels and it
slows to a stop; the card is the SVG; the emblem visibly travels and shrinks
onto the rim as the picture comes up behind it, and the flash covers the
swap. Judged honestly: it is the owner's storyboard, with motion in every
beat but the card's one-second hold (by design: the logo is read there).
The flash is three frames of a white ellipse — a beat, not a slam; there is
no sound on it (a new effect would need a TAD re-export).

### Suites

On `385edd11` (the code and tests; ROM md5
`c24dd98f164f8d242bb494bbe6f377ae`, and a clean `git archive` of that commit
built from nothing gives the same), one module a process, six at a time, in a
frozen copy of the tree:

    test_forge_gt_intro.py       16 passed in 294.02s
    test_forge_gt_frontend.py    40 passed in 1827.82s
    test_forge_gt_race_view.py   26 passed in 1751.60s
    test_forge_gt_tuning.py      22 passed in 1731.60s
    test_forge_gt_race_rules.py  21 passed in 3562.95s
    test_forge_gt_audio.py        6 passed in 652.97s
    test_forge_gt_region.py      11 passed in 1987.28s
    test_fgt_tools.py            12 passed in 11.74s
    test_fgt_cars_convert.py     16 passed in 24.77s
    test_fgt_sky_convert.py      30 passed in 33.72s
    test_fgt_ui_convert.py       20 passed in 19.93s
    test_fgt_show_convert.py     60 passed in 63.83s
    test_fgt_tracks.py           44 passed in 129.56s

324 tests: round 4's 308 and the 16 new ones.

**Gates** (worktree at `385edd11`), all exit 0: `make width-check` 0
findings across 290 files; `tick-check` 0 new (352 held by the baseline; the
intro's per-frame routine stamped `TICK: ok`); `time-check` 0 new;
`cleanroom` clean; `map-check` 0 new (1,593 accessor sites); `register` OK
(208 dirs; the census regenerated); `rail-registered` OK (43 rails).

### Not done / open

- No sound on the swap (the storyboard has none; a new effect needs a TAD
  re-export, the existing ones did not fit a wheel landing).
- The diagonal lines are a stated deviation (45 degrees, 24 px, 1 px) from the
  SVG's 44 degrees, 27 px, 0.4 px — chosen for the SNES's resolution and a
  nine-tile pattern.
- PAL plays the intro's frames 1.2x as long (5.8 s), as the title's effects
  already do.
- `make gates` and `make microzero racer` not run (the kit files touched are
  the Makefile's FGT lines and `docs/09`).


## Debug-mode audit follow-ups

Audit: `docs/audit/forge_gt-round4-debug-audit.md` (verdict SHIP; A-1..A-3
fixed here, A-4 and A-5 left as recorded there). File:line at this commit.

- **A-1 (MEDIUM) — US_CODE is read as one byte everywhere.** The five sites
  that read it as a word and masked it (`and #255`) — which also read
  US_EVENT, `$7E:0D89`, before anything wrote it — now read it in A8 and
  return to A16 before the branch (`rep #$20` leaves Z as the byte load set
  it), as `mn_open` (`menu.asm` :183) already did: `fgt_save.asm` :67
  (`fgsv_save`), :143 (`fgsv_erase`); `menu.asm` :986 (`home_count`), :1013
  (`home_page`), :1084 (HOME's `@save`), :2310 (`file_erase`). Every
  branch target after them was already annotated `.a16 .i16`; nothing reads
  A's high byte afterwards (each path loads A anew, or returns with A
  declared clobbered). No other 16-bit read of US_CODE exists (the title
  writes it in A8).
- **A-2 (MEDIUM) — the erase refusal is checked at the first Y.**
  `test_the_code_starts_a_debug_session_that_never_writes_the_battery`
  (`tests/test_forge_gt_frontend.py` :1178–1183) now presses Y once on
  DRIVERS over the career and asserts no `SURE?` on the text layer and
  `US_MARM` 0 (the erase question not armed) before the second Y and the
  battery comparison.
- **A-3 (LOW) — 2 KB, not 8 KB.** The test's docstring (:1146), this record's
  test table (:227) and `design.md` (:591) now say "all of cartridge RAM
  (2 KB)".
- **The detector, asked at HOME.** `get_uninitialized_reads()` reports only
  bytes that are still unwritten when it is asked, so the walk test, asking
  after `enter_event` (which writes US_EVENT), could not see A-1.
  `test_no_uninitialised_memory_is_read_on_this_walk_through_every_page`
  (:142) now also asks right after `boot_to_home`, before any event (no
  code); the new
  `test_no_uninitialised_memory_is_read_on_the_way_to_home_in_a_debug_session`
  (:1272) asks at HOME in a DEBUG session after the code, a refused Y on
  DRIVERS over a career, the career opened (DEBUG MODE on row 16) and six
  downs round HOME's list. Shared helper `uninit_reads` (:179).

**Falsified** (each in a scratch `git archive` export of HEAD with this
commit's test file copied in; the worktree untouched):

| variant | tests | result |
|---|---|---|
| HEAD's assembly (16-bit reads) | the walk test; the new DEBUG uninit test | **RED, both**: `uninitialised reads on the way to HOME: {SnesWorkRam: [3465]}` (:154) and `uninitialised reads in a DEBUG session: {SnesWorkRam: [3465]}` (:1299) — 3465 = `$0D89`, US_EVENT. 2 failed |
| fixed assembly, `file_erase`'s `beq :+` → `bra :+` (the menu's refusal removed) | `test_the_code_starts_a_debug_session_that_never_writes_the_battery` | **RED** `a DEBUG session asked SURE? Y: ERASE` (:1180) — the audit's plant B, green before |
| fixed assembly, as committed | the three tests above | 3 passed (ROM md5 `a37f8e4e5c06962236aa868d4d6c9302`, the worktree's) |

**Suites** (worktree, one module a process, each with its own Mesen home):

    test_forge_gt_frontend.py   41 passed in 3924.59s (1:05:24)
    test_forge_gt_intro.py      16 passed in 451.57s (0:07:31)

Frontend 40 → 41 (the new DEBUG uninit test). ROM md5
`a37f8e4e5c06962236aa868d4d6c9302`. The race-rules and tuning modules cross
the save routines but were not rerun: with US_CODE 0 the byte read takes the
same branch the masked word did, and they never enter the code.

**Gates**, all exit 0: `width-check` 0 findings across 290 files;
`tick-check` 0 new (352 held by the baseline); `time-check` 0 new;
`cleanroom` clean; `map-check` 0 new (1,593 accessor sites); `register` OK
(208 dirs); `rail-registered` OK.
