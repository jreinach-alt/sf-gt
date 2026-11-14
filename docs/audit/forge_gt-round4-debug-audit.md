# SUPERFORGE GT — round 4, the code's DEBUG session: independent audit

Change audited: `24a5bce6..c27a7460` on `claude/fgt-round4-front` (`4e4e82ba`
code and tests, `c27a7460` docs). Auditor did not implement it; no code was
changed. Scratch work lives under `<scratch>/r4debug_audit/` (scripts, logs,
screenshots, plant exports, a base-commit export).

## The spec (the owner's words)

> "Let's make a slight change to how that code works. Disable saving and
> don't save the career. That makes it play like a true debug mode where you
> have to buy the car you want to test out and upgrade it each time."
>
> "Gray out the save option and have it say debug mode. That's all you need
> to do for on screen notice."

The invariant derived from it, independently of the implementation: **after a
DEBUG session, cartridge RAM is byte-identical to what it was before the code,
whatever the player did; a career chosen in the session is the battery copy
(every event, the money to buy), bought into afresh each time; outside a DEBUG
session nothing changes; on screen, HOME's SAVE is greyed and reads DEBUG
MODE, and nothing else is added.**

## Verdict: **SHIP** (with two MEDIUM and three LOW follow-ups, none blocking)

The invariant holds on every path I could find or drive. The battery has
exactly three store instructions in the whole ROM, all three gated, and the
CPU's own write counters on cartridge RAM read **zero** across a long DEBUG
power-on (two seeded careers, ~30 save points, two races won, a new driver,
two erase attempts, DRIVERS↔HOME four times), on NTSC and PAL, and on blank,
zeroed, all-$FF and noisy batteries. Normal saving is byte-for-byte what the
base commit writes at every one of 16 steps of a scripted session. The notice
is exactly what the owner asked for. The findings are a new uninitialised
read (harmless on hardware, but a regression against the kit's power-on rule
that the existing detector cannot see), a test that cannot fail for one of
the claims, and wording.

## 1. Build, suites, gates

ROM rebuilt in the worktree: `md5 0b1dcbc899a8a7c526d3859c61b09a2c` — matches
the claim. Base `24a5bce6` built from a `git archive` export in scratch:
`d3a891f2f6f995e85f557180bcebff33`.

Suites, one module a process, each with its own Mesen home (run while other
emulator jobs shared the machine, hence the wall times):

    tests/test_forge_gt_frontend.py     40 passed in 2189.57s (0:36:29)
    tests/test_forge_gt_tuning.py       22 passed in 2058.91s (0:34:18)
    tests/test_forge_gt_race_rules.py   21 passed in 5209.21s (1:26:49)

The diff touches only `test_forge_gt_frontend.py`; `race_rules` and `tuning`
were run because they cross save points (results, purchases). The other
modules of the claimed 308 (race_view, audio, region, the converters) do not
reach the changed code and were not rerun; a PAL session was driven directly
instead (§5).

Gates, worktree at `c27a7460`, all exit 0:

| gate | result |
|---|---|
| `make width-check` | `width_lint: 0 finding(s) across 288 file(s)` |
| `make tick-check` | `tick_lint: 0 NEW finding(s) across 915 file(s); 352 held by the baseline` |
| `make time-check` | `no_wallclock: 0 NEW finding(s) across 336 file(s)` |
| `make cleanroom` | clean (3 hits exempted by allowlist, as before) |
| `make map-check` | `map_lint: 0 NEW finding(s) across 336 file(s)` |
| `make register` | `register OK: census matches the tree (208 dirs)` |
| `make rail-registered` | OK |

## 2. The invariant: every writer of cartridge RAM

**Where cartridge RAM is.** `build/fgt/engine_state_globals.inc`: one SRAM
claim, `ES_S_FGT_SAVE_RAM` = `$70:0000`, 192 bytes; header `$FFD8 = $01`
(2 KB declared), `$FFD6 = $02` (ROM+RAM+battery). In this LoROM layout
cartridge RAM answers at banks `$70–$7D` and `$F0–$FF`, offsets
`$0000–$7FFF`; the emulator's SaveRam region is 2,048 bytes. ROM data fills
banks up to `$7A` (`$8000–$FFFF` only), so a stray DB of `$70+` with a store
below `$8000` would be the only other way in.

**Static, source.** Over every file the forge_gt build assembles (main.asm,
the scenes, the kit and feature `.asm`/`.inc`, `vendor/rom/*.inc`, the TAD
wrapper and driver):

- the SRAM symbol is stored to in exactly three places, all in
  `engine/features/fgt_save/fgt_save.asm` (`sta f:ES_S_FGT_SAVE_RAM_LONG, x`
  in `fgsv_save`'s copy loop; `+SV_MAGIC, x` and `+SV_SUM, x` in
  `fgsv_erase`); `fgsv_read` only loads;
- no literal SRAM bank (`$70..$7D`, `$F0..$FF`) as an address or a DB value;
- no `sta [dp]` / `sta [dp],y` anywhere in source;
- the one MVN (`fgt_stream.asm` `fgts_mvn_stubs`) has destination bank `$7E`;
- every `plb` sets DB to 0, to a world-chunk ROM bank (3..50, loads only), or
  restores it; TAD's `plb`s select its data bank for loads;
- every DMA A-bus bank write (`fgt_floor`, `oam_sprites`, `fgt_text`,
  `fgt_screen`) is an A→B transfer to the PPU from WRAM/ROM.

**Static, binary.** A byte scan of the built image (`<scratch>/scan_rom.py`)
against a relinked segment map: in the CODE segment the only `STA long` /
`STA long,X` (opcodes `8F`/`9F`) with an SRAM bank and offset < `$8000` are
three, at `$00:8499` (`9F $700000`), `$00:84E2` (`9F $700000`) and `$00:84E6`
(`9F $700002`) — the three source sites. No `MVN`/`MVP` with an SRAM
destination. The 31 `87`/`97` byte hits in CODE are operand bytes (there is
no `sta [` in any source). Disassembled around the sites:

    $8487 af 88 0d 7e   lda $7E0D88      ; US_CODE
    $848B 29 ff 00      and #$00FF
    $848E d0 16         bne $84A6        ; -> rts, past the copy loop
    $8490 20 62 84      jsr fgsv_base ... $8499 9f 00 00 70 (loop) ... $84A6 60 rts

    $84D3 af 88 0d 7e   lda $7E0D88
    $84D7 29 ff 00      and #$00FF
    $84DA d0 0e         bne $84EA        ; -> rts, past both stores
    $84E2 9f 00 00 70   sta $700000,x ;  $84E6 9f 02 00 70  sta $700002,x
    $84EA 60            rts

**Inventory of cartridge-RAM writers (complete):**

| # | site | what | gated in a DEBUG session? |
|---|---|---|---|
| 1 | `fgt_save.asm` `fgsv_save` copy loop (`$00:8499`) | the 64-byte block to its slot | **yes** — `bne @out` on US_CODE before `fgsv_base` |
| 2 | `fgt_save.asm` `fgsv_erase` `SV_MAGIC` (`$00:84E2`) | clears the slot's magic | **yes** — `bne @out` on US_CODE first |
| 3 | `fgt_save.asm` `fgsv_erase` `SV_SUM` (`$00:84E6`) | clears the slot's checksum | **yes** (same gate) |

There is no other writer: no checksum writer outside `fgsv_save` (the sum is
stamped in work RAM, `US_SAV`), no format/initialise of a blank battery (a
slot failing its magic/sum just reads as NEW GAME), no slot header, options
or NEW DRIVER store of its own (each goes through `fgsv_save`), nothing at
power-on or reset. The callers of `fgsv_save` (menu.asm :352 HOME→DRIVERS,
:1083 HOME SAVE, :1207 change of car, :1323 sale, :1466 purchase, :1710 part,
:2167 result, :2530 new driver, :2637 option) and of `fgsv_erase` (:2321) are
all covered by the routine-level gate. US_CODE is written only at power-on
(`main.asm` :562, `= 0`) and by the code landing (`title.asm` :148, `= 1`);
the title is reachable only from power-on/reset (DRIVERS has no way back,
`mp_back` = 255; no scene switches to TITLE), so a session cannot end or begin
mid-power-on.

**Dynamic, write counters.** Mesen's per-address access counters on SaveRam
(`GetMemoryAccessCounts`, armed from the reset vector) count CPU writes, not
just changed bytes. Positive control: the ordinary seeding session wrote 128
addresses in `$000..$0BF` (slots 1 and 3). Then (`<scratch>/session.py
debug`): power on with those two careers, the code, and —

DRIVERS: Y Y on slot 1, Y Y on slot 3 → pick slot 1 (opened: SV_PROG 11,
5,000,000 CR, its one car) → 28 downs/ups on HOME (cursor rows {0..4} only;
row 16 `DEBUG MODE`) → buy car 7, buy car 5 → choose car 7 → fit parts
0, 3, 8, 16, 1 → sell car 5 → SPEED to mph → ROOKIE CUP 1 (1st, results
shown, best place recorded in RAM) → event 2 (1st) → GEARS to manual → SPEED
via right → HOME→DRIVERS → re-pick slot 1 (**fresh**: garage `[(1, 0)]`,
purse 5,000,000, options 0, no best places) → HOME→DRIVERS → NEW DRIVER `DBG`
in slot 2 (opened, 5,000,000) → buy car 3, part 5, SPEED → HOME→DRIVERS (slot
2 still NEW GAME) → pick slot 3 → back to DRIVERS.

After **every one of the 28 checked steps** all 2,048 bytes of SaveRam equal the
pre-code image; the **write counters over the whole power-on are 0 for every
address**. Power cycle (same battery file): SaveRam identical to before the
code, `US_CODE` 0, DRIVERS `1 OWN / 2 NEW GAME / 3 THR`, slot 1 loads into
`US_SAV` byte-for-byte as its battery copy, HOME shows SAVE again; 0 writes
during that boot.

## 3. Without the code: normal saving unchanged

The same scripted ordinary session (`<scratch>/session.py normal`: new driver,
purse poked to 900,000 in work RAM, buy two cars, choose one, two parts, sell
one, SPEED, a race (1st), GEARS twice, HOME SAVE, HOME→DRIVERS, a second new
driver, an erase) run on the base ROM and on HEAD from the same virgin
battery: **the 2,048-byte battery image is identical between base and HEAD
after all 16 steps** (`<scratch>/cmp_normal.py`), and every step that should
write did (7, 7, 4, 5, 6, 2, 6, 2, 2, 64, 4 bytes changed; HOME SAVE and
HOME→DRIVERS rewrite the same bytes). The frontend suite's ordinary save
tests (power cycle, three drivers, erase, options, first-release save) pass.

## 4. The notice

Screenshots of HOME (`<scratch>/shots_head/out/home_normal_new.png`,
`home_debug_new.png`), looked at:

- ordinary: RACE / GARAGE / DEALER / TUNE SHOP / OPTIONS / SAVE, all white.
- DEBUG: the same five, then **DEBUG MODE** in grey in SAVE's place (VRAM
  palette field 2 on all ten cells, the dim set locked events use; white = 0);
  the cursor never lands on it; purse 5,000,000.

Nothing else is added: in the DEBUG session the garage, dealer, tune shop,
options and DRIVERS pages contain neither DEBUG nor SAVE; only HOME has a save
option (every other save point is automatic). The title keeps its existing
gold ALL CARS AND CIRCUITS OPEN line (round 4's, not new). DRIVERS still shows
`A:PLAY  Y:ERASE` though Y is refused — as the record says, and consistent
with "that's all you need to do for on screen notice."

Erase, measured directly (`<scratch>/erase_once.py`): one Y on a career —
ordinary: `SURE? Y: ERASE`, US_MARM 1; DEBUG: no question, US_MARM 0, hint
unchanged.

## 5. Edge cases

- **Code entered after a career is loaded:** not reachable. The title runs
  only after power-on/reset, and reset clears US_CODE and re-enters DRIVERS,
  which reads the slots.
- **Blank / corrupt battery in a DEBUG session** (`session.py blank`): noise,
  all-zero and all-$FF SaveRam. Each: DRIVERS shows three NEW GAMEs; an erase
  tried; a new driver (opened: SV_PROG 11, 5,000,000); car 7, a part, SPEED,
  (noise: a race, 1st); HOME→DRIVERS still three NEW GAMEs; battery identical
  after every step and after a power cycle; **0 CPU writes to SaveRam**,
  including at boot. Nothing formats a blank battery.
- **PAL** (`SF_REGION=pal`, the race read 312 lines a frame): seeded careers,
  the code, erase tried, slot 1 opened, car 7, part, SPEED, ROOKIE CUP 1 (1st),
  HOME→DRIVERS: battery identical at every step and after a power cycle,
  0 writes. NTSC is §2.

## 6. Width / memory discipline, and the two new tests falsified

**Width.** Every new branch target carries its annotation (`fgsv_save` /
`fgsv_erase` `@out` `.a16 .i16`; `home_count`'s `:`; `home_ok @save`'s `:`;
`file_erase @refuse`); `mn_open` is A8 only around the byte loads and both
exits are A16; `home_page` is A16 throughout and falls into `home_detail`,
which is the next label. US_CODE is read 16-bit and masked (`and #255`) at all
five new sites — correct, but see A-1. No new RAM, DP or ROM allocation beyond
the `str_debug` string (with the other menu strings). `width-check` 0
findings.

**Plants** (each a one-line change in a fresh `git archive` export of
`c27a7460` under `<scratch>/plants/`, built there and the named test run alone
with its own Mesen home; the worktree was never edited):

| plant | test | result |
|---|---|---|
| A: `file_ok`'s `jsr mn_open` → `; PLANT` (DRIVERS no longer opens the career) | `test_the_code_starts_a_debug_session_that_never_writes_the_battery` | **RED** `assert 2200 == 5000000` (`:1169`) |
| B: `file_erase`'s DEBUG `beq :+` → `bra :+` (menu no longer refuses an erase) | same | **GREEN** — 1 passed (see A-2) |
| C: `home_count`'s `lda #HOME_SAVE` → `lda #(HOME_SAVE + 1)` | `test_save_reads_debug_mode_greyed_and_out_of_reach_in_a_debug_session` | **RED** `the cursor reached the greyed row` (`>DEBUG MODE`) |
| D: `home_page`'s `beq home_detail` → `bra home_detail` (no notice) | same | **RED** `assert '' == ' DEBUG MODE'` |

The implementer's two plants (`fgsv_save`'s gate → `nop`; `MT_DIM` →
`MT_WHITE`) cover the battery gate and the grey; A, C, D add the opening, the
cursor and the text. After all of it: `git status --short` lists only this
report and its paper-cut file; `git diff --stat` is empty; the worktree ROM is
`0b1dcbc899a8a7c526d3859c61b09a2c`.

## 7. Findings

**A-1 — MEDIUM — a new read of uninitialised work RAM at HOME, invisible to
the suite's detector.** The five new `lda f:US_CODE_LONG` / `and #255` sites
(`fgt_save.asm` :65, :138; `menu.asm` `home_count` :984, `home_page` :1008,
`file_erase` :2299) read US_CODE as a 16-bit word, so they also read the next
byte, `US_EVENT` (`$7E:0D89`), which nothing writes until an event is chosen.
Measured: after `boot_to_home` on HEAD, `get_uninitialized_reads()` = WRAM
`[0xd89]`; on base `[]` (`<scratch>/uninit.py`); Mesen logs
`Uninitialized memory read: $7E0D89` on every HEAD power-on that reaches HOME.
The value is masked off, so no player sees it — but it breaks the kit's
power-on rule that `test_no_uninitialised_memory_is_read_on_this_walk_through_every_page`
exists to keep, and that test still passes because it asks the counters only
at the end of its walk, after `enter_event` has written US_EVENT (write count
> 0 hides the earlier read). **Action:** read US_CODE as a byte (`sep #$20` /
`lda` / `rep #$20`, as `mn_open` already does) or give US_EVENT a power-on
value; and have the uninit test also check at HOME, before an event is
entered (the detector's end-only check is a general gap — paper cut filed).

**A-2 — MEDIUM — the "erase refused" claim has no test that can fail.** Plant
B removes the menu's DEBUG refusal and the new test stays green: it presses Y
twice and then checks for no `SURE?` and an unchanged battery, but with the
refusal gone the first Y asks, the second "erases" through `fgsv_erase`,
whose own gate writes nothing, and the question is gone again. A player
would see `SURE? Y: ERASE` and an erase that silently does not happen. The
behaviour on HEAD is right (measured, §4). **Action:** assert after the
*first* Y (no `SURE?`, `US_MARM` 0), and if wanted the deny effect on the
DSP.

**A-3 — LOW — "8 KB of cartridge RAM" is 2 KB.** The test docstring
(`test_forge_gt_frontend.py` :1130), the impl record's table (:227) and
`design.md` (:568) say all 8 KB; the header declares 2 KB and the emulator's
SaveRam is 2,048 bytes (which the test does read in full — the check itself
is right). **Action:** say "all of cartridge RAM (2 KB)".

**A-4 — LOW — HOME's `@save` DEBUG refusal is unreachable and untested.**
With the list at five rows the cursor cannot reach it; it is belt and braces
behind `home_count` and `fgsv_save`'s gate. **Action:** none needed; the
record already calls it "should it ever be reached".

**A-5 — LOW — `Y:ERASE` still shown in a DEBUG session.** As recorded, and
within the owner's "that's all you need to do". Noted only so the owner can
choose. **Action:** none unless the owner asks.

No HIGH findings. No false behavioural claim found: every claim in the brief
was reproduced (battery untouched incl. power cycle; careers opened in RAM,
SV_PROG 11 and ≥ 5,000,000; re-pick opens afresh; DEBUG MODE grey, cursor
0..4; erase refused; byte 52 spare and a save carrying it loads — exercised
by the suite's new test; normal saving unchanged).
