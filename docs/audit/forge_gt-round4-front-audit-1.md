# SUPERFORGE GT — round 4, front end: audit-1

Independent audit of `claude/fgt-round4-front` at **`846302e1`** (base
`75d530d9`, `claude/forge-gt-next`), against the owner's three requests and
the implementation record `docs/audit/forge_gt-round4-front-impl.md`. No code
was changed; every plant below was restored with `git checkout`.

I cannot play the game or hear it. Everything below is read off the
emulator (Mesen core, lockstep `Machine`): VRAM text, OAM, CGRAM, cartridge
RAM, work RAM, the audio DSP's registers, screenshots, and the main loop's own
frame-cost stamp. Where a judgement needs eyes on a television or ears on the
fanfare, I say so.

Scratch (probes, stills, GIFs):
`<scratch>/r4front_audit1/`.

## 1. Hash, ROM, commands

- `git checkout --detach 846302e1`; `git log 75d530d9..HEAD` = 4 commits
  (`698166c7` units + code, `ea3e0914` title effects, `223489cc` tests +
  gates, `846302e1` docs).
- `make forge_gt` in the worktree: **`d3a891f2f6f995e85f557180bcebff33`** —
  matches the claim. A clean `git archive 846302e1` copy built from nothing
  gives the same md5.
- Baseline: `git archive 75d530d9` built in scratch: `78e5c8267e868c52cac3933eb4ea43ac`
  — matches the record's "before" ROM.
- PATH: `$HOME/toolchains/src/cc65/bin:<repo>/.venv/bin`;
  every emulator process had its own `SF_MESEN_HOME` under the scratch dir.

## 2. Suites and gates

One module a process (six at a time), on the worktree at `846302e1`, ROM
`d3a891f2…`:

    test_forge_gt_frontend.py    39 passed in 927.63s
    test_forge_gt_race_view.py   26 passed in 1431.24s
    test_forge_gt_tuning.py      22 passed in 1403.30s
    test_forge_gt_race_rules.py  21 passed in 3128.40s
    test_forge_gt_audio.py        6 passed in 462.57s
    test_forge_gt_region.py      11 passed in 1704.50s
    test_fgt_tools.py            12 passed in 4.78s
    test_fgt_cars_convert.py     16 passed in 23.75s
    test_fgt_sky_convert.py      30 passed in 14.32s
    test_fgt_ui_convert.py       20 passed in 8.29s
    test_fgt_show_convert.py     60 passed in 42.42s
    test_fgt_tracks.py           44 passed in 92.57s

**307 passed, 0 failed** (frontend 39 = 31 + the 8 new). Wall times are
longer than the record's because six ran at once beside my probes.

Gates (in a clean `git archive` copy of `846302e1`, so the suites' tree was
not disturbed), all exit 0:

    make width-check     width_lint: 0 finding(s) across 288 file(s)
    make tick-check      tick_lint: 0 NEW finding(s) across 915 file(s); 352 held by the baseline
    make time-check      no_wallclock: 0 NEW finding(s) across 336 file(s)
    make cleanroom       clean (name tripwire only)
    make map-check       map_lint: 0 NEW finding(s) across 336 file(s)
    make register        register OK: census matches the tree (208 dirs)
    make rail-registered rail-registered OK: 43 rail(s) … at all 10 sites

`make microzero racer` (the implementer did not run it):

| ROM | base `75d530d9` | head `846302e1` |
|---|---|---|
| `build/microzero.sfc` | `008b19045c002c1026f87696e9350472` | `008b19045c002c1026f87696e9350472` |
| `build/racer.sfc` | `c6021c66b674d3a88c89db16f4708c26` | `c6021c66b674d3a88c89db16f4708c26` |

Byte-identical: the kit is untouched by this sprint.

## 3. The three requests

### 3.1 Units — ✓

**Invariant from the owner's words.** "Switching to mph should also change
from kg to lb on the weight menu": with the career's SPEED option on MPH,
every weight the player is shown reads in pounds, labelled LB, with a value
that is the kilogram figure converted sensibly; with KM/H, kilograms exactly
as before. "Switching" means the OPTIONS page, not a poke.

**What I checked (screen = BG3 text in VRAM, expectations from
`tools/fgt/gen_game_data.py` with my own integer rule
`(kg·2·10⁸ + 45359237) // 90718474`, i.e. kg ÷ 0.45359237 rounded half up —
not the test's helper, not the ROM's constant):**

- Where weights appear. `grep` over `game/` and `engine/features/fgt_*`: the
  only weight strings are `str_wt` / `str_wt_lb` (`main.asm:342-343`), drawn
  only by `md_stats` (`menu.asm:840-893`). I dumped the text layer of every
  menu page in mph (HOME, GARAGE, DEALER, TUNE SHOP, EVENTS, OPTIONS, SAVE,
  DRIVERS): weight appears only on the detail strip's `WT` row of HOME,
  GARAGE, DEALER, TUNE SHOP and DRIVERS. EVENTS, results, the race HUD and
  OPTIONS show no weight (power stays `HP`, which is right — the request is
  about weight). No figure was missed.
- The switch through the pad: HOME → OPTIONS → A on SPEED flips `SV_OPT`
  bit 0 and the very next HOME draw reads `WT 3358LB` (BISON V8 + TURBO KIT +
  LIGHT SEATS = 1523 kg → 3357.6 → 3358 ✓).
- **1,424 on-screen weights, 0 wrong**, in each unit: the dealer's 8 cars;
  then every car (8) × four part sets (none; every heavy part; every light
  part; all 20) on HOME's detail, the GARAGE, and the TUNE SHOP's 20 rows
  (the current total, and the preview's after-total where the part is not
  fitted and changes weight — `None` exactly where the part weighs 0 or is
  fitted). Plus DRIVERS' detail (AEGIR LM with all 20 parts: `WT  659KG` /
  `WT 1453LB` ✓). Navigation was by page and cursor read back from work RAM
  each step (`probe_units.py`).
- The ROM's formula against the exact rule: `2k + ((k·429125 + 2²⁰) >> 21)`
  equals the rule for every k in 0..4095 (0 mismatches); the first mismatch
  is at 5300 kg. Reachable totals are 505 kg (PICO 13 with every negative
  part) to 1604 kg (BISON V8 with every positive part) — well inside.
- `mn_wt` overflow: the 32-bit sum peaks at 4095·429125 ≈ 1.76·10⁹ < 2³²
  and the multiplier, shifted once per kg bit (≤ 12 shifts), stays < 2³².
- Rounding a player can follow. Totals are converted independently, so a
  +14 kg part (AERO KIT) moves the lb total by 31 on most cars and 30 on some
  (over 600..1609 kg: 873 × +31, 137 × +30; exact 30.86). That is the
  honest consequence of showing converted totals, and the preview's "after"
  is always exactly the figure the garage then shows (the purchase checks
  confirm this) — the better property of the two. No per-part weight is
  displayed, so there is no second figure to disagree with. Sensible.
- OPTIONS help: `THE SPEED ON THE DASH / MPH ALSO SPELLS IT TIRES / AND
  WEIGHS CARS IN LB` — shown under either setting, as the other two lines
  are. Reads well.

### 3.2 Title — ✓ (flashier, tasteful, glitch-free on the emulator; feel on a TV unverified)

**Invariant.** "A little flashier": something visibly moves or sparkles that
did not before, it reads as polish rather than noise, and it must not cost
the title anything a player can see — no flicker, tearing, dropout, stray or
wrongly coloured pixels, no slowdown — on either console, nor leak into the
menus.

**Looked at** (stills and GIFs from real emulator frames, every other frame
for the first 330 frames, NTSC and PAL, plus the code landing and the exit):
`title_ntsc.gif`, `title_pal.gif`, `landed_ntsc.gif`, `sheet_sweep.png`,
`zoom_logo.png` (3× logo during the sweep), `glints.png`,
`sheet_landed.png`, `sheet_exit.png`.

- *Sweep.* A slanted pale stripe (a wide band and a thin one) runs across
  SUPERFORGE, the speed bars and GT, each letter lighting within its own hue
  (blue → ice, orange → cream, red → light orange); the black outlines and
  the sky are untouched. At 3× it is clean: no lit pixel outside a letter,
  no wrong colour where the bands cross the logo. It is subtle — a glint,
  not a flash — which matches "a little".
- *Glints.* A four-point star grows and shrinks on the left headlight, the
  right (Z-shaped) lamp, the rear rim, the rear wing, in turn after each
  sweep. Small and well placed.
- *Glow.* An orange-gold ring round PRESS START with a slow colour wave;
  it blinks with the prompt (OAM empty on the blank frames).
- My verdict: visibly flashier than the base (which is a static picture with
  a blinking prompt), tasteful, period-plausible. Whether the sweep is
  *enough* flash at TV distance, and how the fanfare sounds, I cannot judge.

**Glitch checks (measured, every title frame with a screenshot):**

- Pixels that differ from the converted picture outside the logo rows (0..89),
  the four glint boxes, the prompt/glow box and the code's text row: **0 on
  every title frame after the fade-in**, NTSC and PAL. (The only differences
  were during fade-in/fade-out, which dim the whole picture.)
- Scanline limits from OAM every frame (sweep, glints, glow, and the code's
  burst where the sweep and all glints show together): at most **14 sprites
  and 28 8-px slivers on any line** (limits 32 and 34). No dropout possible.
- OAM y parked at 240 for the 32×32 glint is only ever used with the size
  bit clear (`fgti_glints` sets the bit only on large frames), so no parked
  sprite wraps onto lines 0..15.
- Title → DRIVERS: the fade freezes the effects (a glint stays lit while the
  picture darkens — fine), and the menu shows no stray sprite and no masking
  (OAM shown on DRIVERS: none; garage/dealer turntable sprites are covered by
  the existing frontend tests, all green).

**Frame cost (US_LOAD_V = the line the main loop finished, as lines after
VBlank began; main-loop iterations counted per frame by the emulator's write
counter on US_LOAD_V, so an overrun cannot hide as a "cheap" frame):**

| | base NTSC | head NTSC | base PAL | head PAL |
|---|---|---|---|---|
| settled title frames (200..900) | 10–16 | 13–28 | 10–16 | 13–28 |
| song-load frames | 168 | 172–174 | 167 | 171–173 |
| code press frame / landing | — | 34 / ≤ 20 | — | 34 / ≤ 20 |
| scene-enter frame | 183 | 253 (of 262) | 285 (of 312) | **spills into a 2nd frame** |
| title → menu transition | max 208 | max 216 | max 174 | max 174 |
| frames the main loop did not finish (title, code, menu; excluding power-on and the one scene-switch frame base also has) | 0 | 0 | 0 | 0 |

The menu's own page tick (`US_MTICK`) stepped by one every frame after the
transition on both consoles. There is no way back to the title from the
menus (the title is entered only at power-on), so "and back" is a power
cycle.

### 3.3 The code — ✓ (with an owner decision to note)

**Invariant.** "Our own version of the secret code … at the title screen.
Something we can input that unlocks all cars and tracks": a sequence that is
ours (not the famous one), typed only on the title, that a player will not
type by accident; once typed, the player can race every event (every
circuit) and own any car, and that state is real (saved), not a session
illusion.

- **Originality** (hedged): `← ↑ ↓ → ↑ ↓ → ↑ L R` is not the famous
  `↑ ↑ ↓ ↓ ← → ← → B A` nor its shoulder-button variant `↑ ↑ ↓ ↓ L R L R B
  A`. A web search for the exact sequence found no game using it; that is
  evidence, not proof — I cannot rule out an obscure title. Its "H-gate gear
  pattern then paddles" rationale is the project's own and fits a racing game.
- **Accidental entry.** Only the title listens (`title_code_tick`, called
  only from the title's tick); START/A/B are not in it and leave the title.
  It needs ten exact single-button presses in order; a diagonal (two
  buttons in one frame) is a miss, and any miss restarts. Typed fast (1-frame
  gaps), slow (30-frame gaps) and with a rolling thumb (previous button still
  held as the next goes down) it lands; with a diagonal inside it does not.
  The implementer's 400 random presses also never armed it. Not enterable by
  accident in normal use.
- **Feedback:** the gold `ALL CARS AND CIRCUITS OPEN` on row 24 (VRAM,
  palette field 1), a sweep and all four glints at once (`sheet_landed.png`),
  and an effect voice live on the DSP (the test reads it). I cannot hear the
  fanfare.
- **Effect, from the player's side** (opened career played through the pad):
  - EVENTS: all 12 show `A: RACE`, none `LOCKED`; GRAND FINAL (event 11,
    track 5) actually starts a race (scene 2, `US_EVENT` 11). The 12 events
    use all six circuits, so every track is reachable.
  - Cars: the purse shows `@  5000000` on HOME, GARAGE, DEALER, TUNE SHOP,
    OPTIONS and DRIVERS (8-digit right-aligned field, no clipping; the cap is
    99,999,999 in `mn_earn`, and `mn_pay` only runs after `mn_afford`, so no
    purchase or sale can over- or underflow it). I bought AEGIR LM, NOVALUX S,
    MERIDIAN GT, GLACIER X4 (4,750,000 → 4,586,500, each figure redrawn with
    no stale digit), was refused a fifth with `GARAGE FULL` (the garage holds
    four, as before), sold three, bought PICO 13, SPARRA RS, HALCYON C, sold
    one, bought BISON V8: **all eight models bought** in one opened career.
  - Existing careers: a career with 9,000,000 CR and 3 events open → every
    event open, purse unchanged at 9,000,000; a career with 4,999,999 →
    5,000,000. (By `mn_open`'s code, a career already fully open and over
    5,000,000 would change only SV_OPEN; not driven.)
  - Three slots: only the career that reached HOME is opened; picking the
    second career in the same power-on leaves it ordinary (`US_CODE` 0).
    Entering the code twice before START changes nothing.
  - Persistence: the opened career is in its cartridge-RAM slot at once,
    magic and checksum valid (my own re-computation), and survives a power
    cycle (the test also proves this).
  - Erase: with the code armed, erasing a slot on DRIVERS and starting a new
    career there opens the new career (5,000,000, all events), saved at once.
  - Code entered, then no career reaches HOME (power off on DRIVERS): the
    battery is byte-identical afterwards and `US_CODE` is 0 after power-on;
    a new career then is ordinary. The code is simply lost — which is what a
    player would expect of a typed code.
- **Owner decision to note (not a defect).** Cars were never locked — only
  priced — so "unlock all cars" is delivered as money (5,000,000 CR, ten times
  the whole showroom), which also leaves the career rich for parts and for
  good; and the code opens *one* career, the next to reach HOME, not the
  game. Both are documented in `design.md` §3 and the record, and both are
  reasonable readings, but the owner may have pictured "the dealer lets me
  take any car" or "every career, permanently". Worth one line to the owner.

## 4. Width / memory discipline (`git diff 75d530d9 -- '*.asm' '*.inc' '*.toml'`)

- **Branch-target widths.** Every label in the new code carries `.a8/.a16`
  and `.i16` as the CPU arrives: `mn_open` (`@no` `.a8`, the `:` after the
  credits compare `.a16`), `mn_wt` (`@bit`, `@shift`, `@done` all A16 — the
  routine never leaves A16), `title_code_tick` (`@match`, `@out`, `:`),
  `fgti_*` (every `@`/`:` label annotated; `fgti_nmi` A8 I16 by contract,
  reached by `jmp` from `sm_nmi_hook` in A8 I16 and returning A8). `make
  width-check` 0 findings.
- **`mn_wt` stack balance.** Pushes: `pha` (kg, 2 B) then on the mph path
  `pha` + three `pea` + `pea` = 10 B; the frame is 12 B with kg at 11,s,
  the kg copy at 9,s, multiplier 5..8,s, sum 1..4,s — the offsets used match.
  Exit: `tsc; adc #10; tcs` drops 10 B and `pla` takes the answer from the
  kg slot: net zero; the km/h path is `pha`/`pla`. The return address is
  never touched. All in A16, so every push/pull is 2 B. ✓
- **`mn_open`.** A8 for the page/code bytes and SV_PROG/SV_OPEN, A16 for the
  BCD purse (high word compared, BCD orders as binary), `jmp ::fgsv_save`
  in A16 I16 DB=0 as `fgsv_save`'s CONTRACT requires; save lands in
  `US_SLOT`'s slot.
- **Save byte 52 / checksum.** `SV_OPEN = 52` lies inside the summed range
  (`fgsv_sum` adds words 4..63); `fgsv_new` zeroes all 64 bytes, so new and
  pre-round-4 careers read 0. `SV_OPEN` is write-only (nothing reads it) —
  a record, harmless.
- **DP / WRAM.** `US_CODE` (global u8, WRAM `$0D88`), `US_CODEI` (title
  u16@dp), `ES_FGT_TI` (22 B DP, title scope, asserted to fill its claim),
  `ES_FGT_TI_TABS` (32 B WRAM) — all through `state.toml` / feature claims;
  `make map-check` and `register` clean. `US_CODE` is cleared at boot
  (`main.asm:561`).
- **HDMA / OBJ window leak.** The channel is a scene-band claim (the scene
  manager turns HDMA off on exit); `fgti_disarm` (title `exit`) zeroes
  WOBJSEL/WOBJLOG/TMW and parks the sprites. No other forge_gt scene writes
  the window registers, and the menu and race write their own OBSEL
  (`fgt_show`, `fgt_cars`). Menu after title showed no masking or stray
  sprite. ✓
- **NMI.** `fgti_nmi` writes 16 B of CGRAM only on frames `TI_PALP` is set
  (every 4th), inside VBlank; it is entered with DP = 0 like the other scene
  hooks.
- **Blob reorder.** `main.asm`'s FGT_BLOB order changed (`blob_order.py`):
  `fgt_sin`, `fgt_proj_t/y`, `fgt_ui_event_map` moved banks. They are read
  through their `ES_R_*_BANK` symbols; the race suites (race_view, tuning,
  race_rules, region) are green on this ROM.

## 5. Test-surface check and falsification

The eight new tests read the right surfaces: BG3 text in VRAM for weights
and the code's line; cartridge RAM with a recomputed checksum for the save;
OAM for glints and glow; screenshot pixels against the converted picture for
the sweep; CGRAM against the tool's palette; the DSP's envelope registers for
the fanfare; US_LOAD_V plus the effects' own frame count for cost. Weights
are expected from the catalogue source by the pound's definition (Fraction),
not from the ROM's constant — independent.

Plants — one line each, each followed by
the named test alone in its own process (which rebuilt the ROM), then `git
checkout --` on the file. Different from the implementer's eight:

| plant | file:line (one line) | test | result |
|---|---|---|---|
| P1 the label never says LB: `ldy #.loword(::str_wt_lb)` → `::str_wt` | `menu.asm:853` | `test_every_weight_on_the_menus_is_in_the_careers_units` | **RED** `dealer, PICO 13 (810 kg), LB: (1786, 'KG', None) == (1786, 'LB', None)` |
| P2 the code leaves the last event shut: `#(FGT_N_EVENTS - 1)` → `- 2` | `menu.asm:189` | `test_the_title_code_opens_one_career_and_the_battery_keeps_it` | **RED** `opened(...)` False |
| P3 a miss does not restart the count: `stx z:US_CODEI` deleted | `title.asm:133` | `test_a_wrong_or_partial_code_opens_nothing` | **RED** `['left','up','down','right','up','left', ...]`: US_CODE 1 |
| P4 the code lands after one match: `cmp #TITLE_CODE_LEN` → `cmp #1` (in `@match`) | `title.asm:140` | `test_normal_title_and_menu_use_never_open_a_career` | **RED** US_CODE 1 after the random presses |
| P5 the sweep drawn in the glints' palette: `FGTI_ATTR_SHINE = $30` → `$32` | `fgt_title.asm:34` | `test_the_title_sweep_lights_the_letters_in_a_moving_slanted_band` | **RED** `frame 0: (31,9) is not its ramp colour` |
| P6 glint 0's size bit on the wrong bit (its X9): `1 << 5` → `1 << 4` | `fgt_title.asm:374` | `test_glints_pop_on_the_headlights_in_turn` | **RED** the large/size check fails |
| P7 five glow sprites, not six: `cpy #FGTI_GLOW_N` → `#(FGTI_GLOW_N - 1)` | `fgt_title.asm:346` | `test_press_start_glows_with_the_prompt_and_its_glow_turns` | **RED** `frame 0: prompt True, glow sprites 5` |
| P8 (exploratory) the title's `exit` skips `fgti_disarm` (`jmp fgti_disarm` → `rts`) | `title.asm:42` | my garage probe + 7 frontend menu tests (purchase, turntable ×5, garage fill, panel text) | **green** — and the garage screenshot is byte-identical to the unplanted build (sha `ba45de71…`), DRIVERS shows no sprite. See finding A1-5. |

Each test has also been made RED by the implementer's own plant (record,
"Plants"); with mine, all eight new tests are shown able to fail on a second,
different fault (the frame-cost test I did not re-plant: PLANT_SLOW is a
direct fault of the thing it measures, and my own measurement above agrees
with its bounds).

After the last restore: `git status --short` shows only this report and the
paper-cut file; `git diff --stat` is empty; `make forge_gt` md5 =
`d3a891f2f6f995e85f557180bcebff33` (rebuilt after the last restore).

## 6. Findings

| id | severity | finding | evidence | action |
|---|---|---|---|---|
| A1-1 | LOW | On **PAL** the title's scene-enter frame now runs into a second frame (base: 285 of 312 lines; head: the main loop finishes no iteration on that frame and the stamp reads 45, i.e. it spilled). NTSC's enter frame went 183 → 253 of 262 lines. It is the power-on frame — forced blank, NMI masked — so the fade-in starts one frame (20 ms) later and nothing is seen. The record says the enter frame is "longer (8 KB upload, screen dark)" but not that it overruns on PAL, and `test_the_title_effects_fit_the_frame` starts measuring 8 frames in, so it cannot see this. | `probe_iter.py`: zero-iteration frames at power-on NTSC base/head 4/4, PAL base/head 3/**4** | accept; one line in `design.md` §3 / the record |
| A1-2 | LOW | Small differences from the record's numbers: settled title frames reach **28** lines (record 13–27), the frame a code press lands on **34**, the song-load frames 171–174 (record 173). All far inside the frame; none missed. | `probe_cost.py` NTSC/PAL, 900 title frames + the code | accept; correct the figures when the record is next touched |
| A1-3 | LOW | The title's look is counted in frames, so on PAL (50 fps) the sweep comes every 5.1 s and crosses in 2.1 s, the glow turns 12.5×/s (NTSC: 4.3 s, 1.75 s, 15×/s). The docs quote only the NTSC seconds. Cosmetic and TICK-stamped as such; nobody will notice, but the record/`title_ideas.md` should not state seconds as if region-free. | `fgt_title.asm` `FGTI_CYCLE = 256`, `FGTI_GLOW_TURN = 4`; `title_pal.gif` | accept (or say "NTSC" beside the seconds) |
| A1-4 | LOW (owner decision) | "Unlocks all cars and tracks" is delivered as every event open **plus 5,000,000 CR** (cars were never locked, only priced), for **one** career (the next to reach HOME), permanently saved. I verified the player can race all 12 events / 6 circuits and buy all 8 models. But the owner may have meant "the dealer gives me any car" or "every career, for good"; the money also makes parts free for the rest of that career. Reasonable and documented — the owner should simply be told plainly how it works. | `menu.asm:177-211`; `probe_code.py`, `probe_code2.py` | defer to the owner (one line in the hand-back) |
| A1-5 | LOW | `fgti_disarm` (title exit: OBJ window registers off, sprites parked) is not pinned by any test — and today cannot be, because skipping it changes nothing visible: the menu re-parks OAM itself, and the window's last HDMA line leaves window 1 full-width, so the OBJ mask area is empty. It is a correct defensive step whose absence would only bite if a later scene used the windows or OBJ priority differently. | P8: garage screenshot byte-identical with the plant; 7 menu tests green | defer (note it next to the scene's exit; no test needed now) |
| A1-6 | LOW | `SV_OPEN` (save byte 52) is written and saved but read by nothing — not shown anywhere, not used to gate anything. It is described as a record, so this is by design; noting it so nobody assumes a feature hangs off it. | `grep SV_OPEN` | accept |

No HIGH or MEDIUM findings: no wrong behaviour a player would hit, no false
claim of substance, and every new test can fail.

## 7. Verdict

**SHIP.** All three requests are met as the owner would see them:

- **Units ✓** — 1,424 on-screen weights in both units, every car and part
  set, 0 wrong; the OPTIONS switch through the pad changes them; no weight
  anywhere else was missed.
- **Title ✓** — visibly flashier (moving light on the logo, glints on the
  car, a glowing prompt), tasteful and glitch-free on both consoles in every
  frame I measured or looked at; frame cost stays small with no missed frame
  after the (dark) enter frame. How it reads on a television, and how the
  fanfare sounds, still need a human.
- **Code ✓** — original as far as a hedged search can tell, not enterable by
  accident, opens every event and puts every car in reach, saved at once,
  survives power cycles, touches only the career it opens.

The six findings are LOW; A1-4 is a sentence to the owner, the rest are
documentation touch-ups or accepted as they are. No remediation sprint is
needed.
