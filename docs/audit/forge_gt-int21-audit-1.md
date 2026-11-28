# SUPERFORGE GT — int21 (the final integration pass): audit-1

Independent verification (CLAUDE.md "Audit Protocol", step 2) of
`claude/fgt-int21` at **`d48660b5`** (local only), checked out detached.
Scope, as briefed: everything that landed since int18 (`7317338f`) — the
6 MB ExHiROM image, the title-car hood, the units seat and the SPARRA RS's two
frame sets, the rubber band, OPTIONS without level descriptions, the
stopped-player pass, the six revisit layouts with per-layout records, camera
d and its fog, the finish orbit, and int21's own balance and test fixes.

Records read: `docs/fgt/HANDOFF.md` §3 from "exhirom" to "int21" and §4;
`docs/audit/forge_gt-phase2-balance.md` §7 "revisits" and "int21";
`docs/fgt/design.md` §2.1 "The finish orbit"; the commit log
`7317338f..d48660b5` (78 commits) and the test diff over it.

Method. Research only: no game, tool or test file was changed. Every number
below was measured by this audit on the tracked ROM (§1: my rebuild is
byte-identical to the build the owner was handed), at most three emulator /
pytest processes at once, each with its own `SF_MESEN_HOME`, pytest with
`-c /dev/null --rootdir .`. The probes are this audit's own
(`<resume>/int21_audit_tools/probes.py`, not committed). They drive the game
through `play.Career`'s pad aids and `field_sweep.py`'s scripted drivers
(the same drivers the balance record uses), and compute every verdict from
emulator memory or screenshot pixels: VRAM, CGRAM, OAM, work RAM (the cars'
records, the save block), the ROM's own bytes, and `US_LOAD_V` /
`US_FRAMES` for frame time. Where a probe reuses a test helper it is named.

**Verdict: the build, the gates and the header hold; of the owner's nine
invariants six hold, two hold in part (2: the spread; 8: rivals in the
orbit's shot) and one fails (6, on SUNSET BAY). Findings: one HIGH
defect against an owner request (A1-1: the stopped-player queue is back on
SUNSET BAY), three MEDIUM and one LOW–MEDIUM.
Recommend a remediation sprint for A1-1 (and A1-2, A1-5) before the build
is called done; the play-test can go ahead meanwhile.**

- **A1-1 (HIGH, real defect, owner request 6):** on ROOKIE CUP 1 (SUNSET
  BAY), the game's first event, a player's car stopped near MIDDLE is *not*
  gone round: the rivals on WIDE close to four stations behind it and wait
  at speed 0, and the rest queue behind them on the next lap — 4 of 5
  rivals stopped for 120 s at one place, all 5 for 150 s at another, none
  finishing. It is the owner's original report. The stopped test races only
  PINE RIDGE and NEON HARBOR, with the car standing *on* INSIDE or across
  the road, and passes; PINE RIDGE passes here too.
- **A1-2 (MEDIUM, real defect, camera d):** the off-road rescue's stale far
  tiles reproduce independently — 6 of 6 rescues, 2..18 frames, up to 188
  tiles, visible as a torn road at the horizon in a screenshot.
- **A1-3 (MEDIUM, test construction):** `FGT_LAYOUT` restores the GRAND
  FINAL passing tests' floor but not their field. The two reds race the
  revisits' field (designed for the reversed layout) on the first visit's
  floor — a pairing no career ever races — while the reversed layout's
  known stuck pair (rival 3 behind 5, eight give-ups) has no red test.
- **A1-4 (LOW–MEDIUM, test bound):** the stopped test's `PASS_BY` went
  12 → 20 s for every case to admit one measured 14.4 s queue.
- **A1-5 (MEDIUM, real behaviour, owner requests 2 and "rivals pass"):**
  on NORMAL WORLD GP 2 (int21's re-designed field) raced with the stock
  car, the field's designed pass — rival 3, 2.5 % a lap quicker, starting
  behind rival 4 — is never made: 3 sits 0.33 s behind 4 for the whole
  race. With the ceiling car winning it is made in lap 2 (and with the
  player parked, int21's tail run, by the flag). Every tail and passing
  test races the player out of the way.

Six LOW items follow in §9; the per-claim and per-invariant tables are §8.

## 1. Build, gates, header

`make forge_gt forge_gt_silent` at `d48660b5` (45.6 s), with the TAD
compiler of the toolchain the brief names:

| ROM | md5 | expected | tracked copy (`<resume>/builds/`) |
|---|---|---|---|
| `build/forge_gt.sfc` (6,291,456 B) | `3756dc2d637ff334ba20aa2fd6cb2b9c` | `3756dc2d…` ✓ | `superforge_gt_int21_3756dc2d.sfc`: `cmp` identical ✓ |
| `build/forge_gt_silent.sfc` | `f5502911bbaae27d3f94adc6ca3d9ff5` | `f5502911…` ✓ | `superforge_gt_int21_silent_f5502911.sfc`: `cmp` identical ✓ |

Every probe and test below ran on this image (the md5 was re-read after the
gates: unchanged).

Gates (each its own log, `rc=0` on every one):

| gate | result |
|---|---|
| `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` | ROM0 31,244 of 32,704 B, **1,460 B free**; FARCODE **15,983 B free**; silent ROM **48,029 B of code identical**; FGT_PROFILE 1,070 B free; the one unreachable site noted (`fgt_screen.asm:327`, pre-existing) — all as HANDOFF §3 "int21" says ✓ |
| `cleanroom` | clean (3 allow-listed hits) ✓ |
| `width-check` | 0 findings across 295 files ✓ |
| `tick-check` | 0 NEW (352 baselined) ✓ |
| `time-check` | 0 NEW ✓ |
| `map-check` | 0 NEW, 1,821 accessor sites ✓ |
| `register` | census matches the tree (209 dirs) ✓ |

**The ExHiROM header** (read from the file, against HANDOFF §4 "exhirom" 0,
what the owner was told to expect on the FXPak):

| byte | HANDOFF | file `$40FFC0..` | copy at file `$00FFC0` |
|---|---|---|---|
| title | `SUPERFORGE GT` | `SUPERFORGE GT` (21 B, space-padded) | same ✓ |
| `$40FFD5` map mode | `$35` ExHiROM + FastROM | `$35` ✓ | `$35` |
| `$40FFD6` type | `$02` ROM + RAM + battery | `$02` ✓ | `$02` |
| `$40FFD7` ROM size | `$0D` (8 MB round-up) | `$0D` ✓ | `$0D` |
| `$40FFD8` RAM size | `$01` (2 KB) | `$01` ✓ | `$01` |
| checksum / complement | — | `$FE3C` / `$01C3` (sum to `$FFFF`) | same |
| file size | 6,291,456 B | 6,291,456 B ✓ | |

The checksum is the mirrored-image rule (first 4 MB + the last 2 MB twice):
`(Σ[0,4 MB) + 2·Σ[4 MB,6 MB)) & $FFFF = $FE3C`, which is what the header
holds; the plain byte sum is `$B7DC`. Region byte `$01` (North America).
File `$7FC0` is zero (no stray LoROM header to mislead a mapper heuristic).

## 2. Targeted re-runs (verbatim)

Two pytest lanes and one probe lane in this worktree (no tree copies were
needed: nothing here rebuilds the ROM), each with its own Mesen home; the
machine was otherwise idle (load < 1 at the start).

```
tests/test_forge_gt_orbit.py:                                        10 passed in 282.17s (0:04:42)
tests/test_forge_gt_rubberband.py:                                   15 passed in 2211.84s (0:36:51)
tests/test_forge_gt_audio.py:                                        7 passed in 256.02s (0:04:16)
tests/test_forge_gt_tuning.py::test_gearing_raises_the_top_speed_the_hud_shows
  + tests/test_forge_gt_tuning_shop.py::test_the_shop_lists_the_class_then_the_next_class_and_shows_each_parts_picture
  + tests/test_fgt_tools.py::test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road
  + tests/test_fgt_exhirom.py:                                       1 failed, 17 passed in 108.98s (0:01:48)
    (the failure: the lap table, "PINE RIDGE: HALCYON C maxed 56.22 is not 2% slower than
     the quickest stock A [57.52, 55.22]" — int18's accepted red, unchanged)
tests/test_fgt_revisits.py -k "not cannot_be_cut and not target_rows": 22 passed, 36 deselected in 438.39s (0:07:18)
tests/test_forge_gt_stopped.py:                                      8 passed in 1479.41s (0:24:39)
tests/test_forge_gt_lines.py::…genuinely_quicker…[e11-grand-final-on-grand-circuit-revisit-4laps-swap]
  + …only_a_quicker_rival_asks_to_be_let_by…[e11-grand-final-on-grand-circuit-4laps]
  + …a_rival_held_up_by_a_slower_one_gets_by:                        2 failed, 1 passed in 873.22s (0:14:33)
    (the reversed swap case passes; "rival 2 lifted for 715 ticks at 18.0 s"; "rivals touched:
     [[2694, 1, 4], [2698, 1, 4], …] assert 15 == 0" — int21's two reds, to the tick)
tests/test_fgt_revisits.py target rows [9-nceil, 9-nstock, 9-hplaus, 9-hstock, 6-hstock, 10-hstock]:
                                                                     4 passed, 2 xfailed in 1156.96s (0:19:16)
tests/test_forge_gt_round4.py::test_sakuras_lantern_step_cannot_be_cut[sparra+2]:
                                                                     1 failed in 400.08s (0:06:40)
    ("the Lantern Step is no braking zone: held 493 against braked 496" — int19's accepted red, same numbers)
tests/test_forge_gt_round4.py::test_grand_circuits_hairpins_cannot_be_cut[east-hairpin]:
                                                                     1 passed in 1155.99s (0:19:15)
tests/test_forge_gt_round4.py::test_sunset_bays_wide_straights_open_no_line_off_the_tarmac[harbour-gate]:
                                                                     1 failed in 1754.31s (0:29:14)
    ("… 257 >= (253 + 15)" — int19's accepted CUT_MARGIN red, same numbers; no line off is quicker)
tests/test_forge_gt_round4.py::test_the_corners_int14_walled_cannot_be_cut[gc-flat-right]:
                                                                     1 failed in 392.20s (0:06:32)
    ("… 294 >= (286 + 15)" — int14/int19's accepted CUT_MARGIN red, same numbers)
tests/test_forge_gt_round4.py::test_grand_circuits_hairpins_cannot_be_cut[west-hairpin]:
                                                                     1 passed in 1148.10s (0:19:08)
```

Every test int21 says it fixed passes (audio 7/7, the gearing's top speed,
the shop list 4/4, the reversed swap case); every red int21 left is red
the same way, to the number (§6).

## 3. Test changes since int18: fair or weakened

The test diff `7317338f..d48660b5` is 34 files, +4,159 / −322 lines; most of
it is new modules (`test_fgt_exhirom` 12, `test_fgt_revisits` 20 defs / 58
items, `test_forge_gt_orbit` 10, `test_forge_gt_rubberband` 7 defs / 15
items, `test_forge_gt_stopped` 8 items). Every removed `assert` /
parametrization was read against what replaced it.

| change | verdict | why |
|---|---|---|
| **stopped test `PASS_BY` 12 → 20 s** (`5025be2b`, before int21) | **weakened, LOW–MEDIUM (A1-4)** | One measured case (two rivals reaching a *crawling* car together in NEON HARBOR's S, 14.4 s) set the bound for all eight. Re-run here with the test's own construction (`fgt_lines_cases.py pstop`): NEON HARBOR crawl — passes 1.1..2.9 s, then 1.8, 1.9, 6.2, **14.4**, 2.4 s; NEON HARBOR parked on the straight 0.8..2.1 s; PINE RIDGE crawl 1.1..2.7 s; PINE RIDGE across 2.0..4.3 s. A rival stuck 19 s behind a *parked* car would pass the test. Recommend a per-case bound: 8 s parked, 16 s for the crawl-queue case, and the queue case asserted as such (second rival waits for the first's strip). |
| **`FGT_LAYOUT` override in the lines harness** (`ee3b47b9`) | **fair in intent, incomplete (A1-3)** | It patches the event table's track byte in ROM0 and its bank-$00 mirror (asserted: once in each, 4 MB apart) and asserts `US_TRACK` reads the layout back — a clean, honest mechanism. But it restores only the floor. The GRAND FINAL's *field* was re-designed for the reversed layout by the revisits, so the slow-pole fixture, the let-by and held-up swaps and the lift renewal now race a field/floor pairing no career ever races. The two reds (715-tick lift; 15 ticks of rival-rival contact) are on that pairing. Meanwhile the shipping layout's known defect — rival 3 gives up on rival 5 eight times (§4 "int21" 2) — has no red test anywhere: the reversed swap case passes because with the player parked rival 3 is never *directly* behind 5 (`genuine()` needs `fol "3-5"`). |
| event-id renames (`b9cb04bc`, `D.event_id`) | **fair** | ids only; every parametrization keeps its event; `event_id` derives the layout name from `gen_game_data`. |
| audio: circuit-song test keyed by layout (`41d6d71b`) | **fair** | The loaded song in audio-CPU RAM is still the read surface; expected = the layout's circuit's song, `CAT.circuit(t)` over all 12 layouts (previously 6 circuits checked, now 12 layouts — stronger). |
| tuning: top-speed test sets km/h (`1fa624f1`) | **fair** | The row's speed is worked in km/h; the test now asks the HUD for km/h. The mph HUD path is covered elsewhere (race_view's HUD text, region's units probe). |
| tuning_shop: `TYRES`→`TIRES` under mph (`0169fb60`) | **fair** | Expected text follows the career's own `SV_OPT` bit, which the OPTIONS page documents ("MPH ALSO SPELLS IT TIRES" — seen in VRAM here, §4.9). |
| `REVISIT_ROW_EXCEPTIONS` | **fair; one removed** | int21 *removed* `(9, "hstock")` (HARD WORLD GP 1 now 4th, raced again here: §5). The two left — `(6,"hstock")` 3rd, `(10,"hstock")` WINS — are the owner's int11 exceptions, xfail with reasons; both xfailed again here. |
| `RULE_EXCEPTIONS` / `KEPT` (revisits, not int21) | **fair, documented** | `(11,False)` re-worded for the reversed layout, `(8,False)` added (no rival inside PRO TROPHY 3's window), `(7,False)` re-worded, `(11,True)` removed, `KEPT_BY_RACE` lost `(11,False)`. Each carries a "raced:" outcome in its reason; none was added by int21. |
| orbit's with/without equivalence (`test_the_result_is_the_same_with_and_without_the_orbit`) | **fair, narrow** | `US_ORBX` (zeroed at the race's arm, set only by the test) switches the orbit off; the record compares, *frame by frame*, `US_TICKS`, place, `US_DONE`, the clock and every car's X/Y/FX/FY/H/SPD/LAP/PLACE/WP, then RESULTS' text and credits. Strong where it runs — but it runs once: ROOKIE CUP 1, one lap, NTSC. On PAL a heavier hold frame could change *which frames* hold two ticks without changing any tick's result; a per-frame comparison there would be a false red, so a PAL variant should compare per tick. LOW. |
| max_modes: OPTIONS-description asserts removed, `test_options_names_each_level_and_describes_none` added | **fair** | owner request 5; the new test reads all eleven levels' strip from VRAM against `OLD_DESCRIPTIONS`. |
| round4 / pause: `US_NOCATCH` asserts reworked, `test_the_leaders_ease_on_normal_and_hard_but_not_hard_on_the_all_out_circuit` | **fair, note** | Follows the rubber band's design: on the all-out circuit (NEON HARBOR) the band is one level milder — NORMAL gets HARD's row and **HARD gets none**. Documented (`gen_game_data` comment, `1ff8ace6`); the owner's phrase was "HARD milder", so this is a design choice for the owner's eye (§9 L-1). |
| frontend header test → `test_fgt_exhirom` | **fair** | the 4 MB LoROM asserts moved to the ExHiROM header (`h + 0x16`…), checksum rule included. |
| race_view seat / helmet tests rewritten for two frame sets | **fair, stronger** | they read the frame id's set, VRAM against the ROM frame, OAM flips and screenshot pixels of both seats (gloves included). |
| `test_fgt_tools` minimap: `road > 150` → pixel-set equality at 48 × 48 | **stronger** | every source road pixel's HUD dot is checked, and nothing else lit. |
| sky convert: line-95 / haze-by-144 asserts removed | **fair** | camera d's seam is 72; the fog test (`floor[0] >= 6`, non-increasing) replaces them. |

## 4. The owner's invariants, from first principles on the tracked ROM

### 4.1 Rubber band: one lap-1 mistake does not cost the race — ✓

Not the test's events (it races ROOKIE CUP 2 and PRO TROPHY 1): STREET CUP 2
(RED MESA, 3 laps), the build meant to win it raced whole by
`field_sweep.py` (the balance record's own driver), clean and with a lap-1
stop 200 ticks long (the test's is 150), and the mistake's own cost
measured on an empty road (`--solo --stop-laps 1`):

| level | build (driver) | mistake's cost, empty road | clean race | race with the mistake |
|---|---|---|---|---|
| NORMAL | BISON V8 at its ceiling, 9 parts (late3) | 43.85 − 38.57 = **+5.28 s** | 1st, field not home (lap 1 40.58) | **1st**, leader 4.70 s behind (lap 1 45.87) |
| HARD | BISON V8 + 4 parts, the plausible build (late3) | 45.62 − 40.27 = **+5.35 s** | 1st, leader 4.32 s behind | **1st**, leader 3.68 s behind (lap 1 48.08) |

A mistake of ~5.3 s — more than the owner's "about 4 s" — is recovered on
both levels. **MAX has no easing**, read directly: the player sat on ROOKIE
CUP 1's grid for 30 s with the level stepped on OPTIONS' LEVEL row (MAX
opened by the CHAMPION mark), every rival's `CF_TGTE` against `CF_TGT` on
9,000 reads a level: NORMAL eased on 8,391 reads, at most **18.8 %**
(= 48/256, the row's cap); HARD on 8,439, at most **12.5 %** (32/256); MAX
on **0**. "A stock car still can't win NORMAL": the stock BISON V8 (sweep)
on the same NORMAL STREET CUP 2, clean: **2nd**, the leader 1.22 s ahead at
the flag (and WORLD GP 2's re-designed field below, §5: 2nd). ✓

### 4.2 The field starts bunched and spreads lap by lap — **partial (A1-5)**

One field, the re-designed NORMAL WORLD GP 2 (PINE RIDGE's revisit, 5
laps), raced **with the player in it** (the stock AEGIR LM, sweep: 2nd, the
leader 0.20 s ahead — int21's figure to the hundredth); the test and
int21's `tail21.py` both put the player far behind so every rival sits in
the band's last row. Every rival's lap and waypoint every 30 ticks
(`field_sweep.py --trace 30`), each crossing of the line interpolated from
that, neighbour gaps in crossing order:

| crossing | order | 5→4 | 4→3 | 3→1 | 1→2 |
|---|---|---|---|---|---|
| end of lap 1 | 5, 4, 3, 1, 2 | 1.50 | **0.33** | 2.33 | 1.17 |
| end of lap 2 | 5, 4, 3, 1, 2 | 3.17 | **0.33** | 3.83 | 3.17 |
| end of lap 3 | 5, 4, 3, 1, 2 | 4.67 | **0.33** | 5.50 | 5.00 |
| end of lap 4 | 5, 4, 3, 1, 2 | 6.33 | **0.33** | 7.00 | 6.83 |

(The race ends at the player's flag, before the rivals' fifth crossing.)
Three gaps grow ~1.6 s a lap. **Rival 3 sits 0.33 s behind rival 4 for the
whole race**, one or two waypoints back at the same speed on every trace
line, although int21's own field design makes rival 3 2.5 % a lap quicker
than rival 4 and starts it behind 4 — a *designed* pass. With the player
far behind (int21's `tail21.py`) the order at the flag is 5, 3, 4, 1, 2:
the pass is made. The same field raced again here with the ceiling AEGIR
LM winning (the player out of everyone's way after lap 1): rival 3 is
0.17 s behind 4 at the end of lap 1, **by during lap 2**, and the gaps then
read 2.33, 1.00 → 3.67, 3.67, 6.83, 6.83 (every one growing). With the
stock car racing in 2nd it is never made in four laps
(~210 s), which also breaks the passing rule "a rival ≥ 1.5 % quicker gets
by within two of the slower car's laps" (`test_forge_gt_lines`) in an
event as raced. Rivals 3 and 4 are behind the player from lap 1 on, so
the rubber band does not ease either; why the kernel never commits to the
pass was not traced. Owner's eye and a kernel look; a tail and
designed-pass check with the stock car racing would catch it.

### 4.3 Revisits: the change is on the floor the PPU draws — ✓

For three revisits, the world maps diffed cell by cell, then the player's
car put on the path next to a surface-changing cell, the window streamed
for 200 frames, and the Mode 7 map **in VRAM** read at every changed cell
the camera can show; then the car put on the cell and the game's own
`CF_SURF` read (surface codes: 0 road, 2 grass, 3 sand, 4 wall, 7 dirt):

| revisit (layout) vs first visit | cells changed | surface changes (first → revisit) | visible changed cells: VRAM = revisit / = first visit | `CF_SURF` on a changed cell |
|---|---|---|---|---|
| RED MESA (9) vs 3 | 9,657 | road → dirt 85 (the second wash) | **63 / 0** | first visit road 0 → **dirt 7** |
| NEON HARBOR (8) vs 2 | 4,225 | road → wall 426, wall → road 271 (the walled chicane) | **698 / 0** | wall 4 → **road 0** (the chicane's new way through) |
| SUNSET BAY (6) vs 0 | 5,818 | road → grass 307, sand → wall 298, grass → wall 314 … (narrower) | **98 / 0** | road 0 → **grass 2** |

Screenshots (`revisit_vram_l{9,8,6}.png`) show the car in the wash, in the
chicane's kerbed gap and beside the narrowed edge. `test_fgt_revisits`'
non-shortcut set (22 passed) covers widths (SUNSET 40..56 against 60..80),
PINE RIDGE's dirt, the reversed start and chevrons. The "no cut beats the
clean line" rule rests on int21's shortcut run (11 passed, 1:31 h), not
re-run here (the brief excluded it).

### 4.4 The SPARRA RS's driver — ✓

Own probe, both console regions forced (`SF_REGION`), a virgin battery:

| console | new career's unit (`SV_OPT` bit 0, `ES_RGN_PAL`) | mph: helmet pixels (lamp white, `CGRAM[128+12]`) | km/h |
|---|---|---|---|
| NTSC | **mph** (`ES_RGN_PAL` 0) | x 120..125 — **left** of the centre line 128 | x 130..135 — **right** |
| PAL | **km/h** (`ES_RGN_PAL` 1) | x 120..125 — left | x 130..135 — right |

Each read from behind (`ES_FGT_CS` tier 0, angle 0, unflipped, steady 6
frames), the largest lamp-white patch in the top half of the car's OAM box
(64 × 48 at x 96..160): 34 lamp-white pixels in the box, 18 of them the
helmet patch. Frame ids differ by unit (`$00` set L, `$40` set R). The
zoomed pair (`seat_ntsc_pair_zoom.png`) shows the white helmet changing
seats; at 30 px the arms and wheel are a few pixels — their art is
checked pixel by pixel by race_view's seat tests (gloves beside the
helmet), not re-derived here. ✓
(`fgsv_new`: `SV_OPT` is written only on NTSC; on PAL the block's cleared
byte stands — read as 0 here, and the frontend's uninitialised walk passed in
int21's run.)

### 4.5 The stopped player: rivals go round — **✗ on SUNSET BAY (A1-1)**

Own construction, deliberately unlike the test's: the player's car is
**driven** from the green by the pad (`play.Career.drive`'s pursuit
driver) to a waypoint of lap 1, then held at rest there (its position,
heading and speed rewritten every frame; nothing else touched — the game
keeps the car's own waypoint, lap and station: read back WP 63, LAP 1,
station 186 for the first case). Then every 5 s each rival's lap,
waypoint, speed, line and distance to the parked car.

| event (layout), where | the parked car (lines_model, ROOKIE CUP 1 stations) | what the rivals do |
|---|---|---|
| ROOKIE CUP 1 (SUNSET BAY), 30 % round (WP 63) | on the road, **3.4 texels off MIDDLE**, 8.8 off WIDE | rivals 1 and 2 (WIDE, just behind at the stop) **stop 18 and 80 texels behind it at speed 0, `CF_PASS` 0, and do not move again in the 120 s**; rivals 3 and 4 finish lap 1 and **stop on lap 2**, 108 and 122 texels behind; only the leader runs on. 120 s held: 4 of 5 rivals queued. |
| ROOKIE CUP 1, 70 % round (WP 149) | on the road, **4.5 texels off MIDDLE**, 8.7 off WIDE | rivals 1 and 2 (WIDE) stop 75 and 106 texels behind within 20 s; rivals 3, 4 and 5 stop on lap 2 85..126 texels behind. 150 s held: **all five queued, none home** (`stopped5_e0_k149_t*.png`). |
| ROOKIE CUP 2 (PINE RIDGE), 50 % round (WP 127) | — | every rival goes round, no contact, all five home (lap 3) ✓ |

This is the owner's original report ("three rivals stopped behind it and
never finished") on the first event of the game. The rivals that stop are
on WIDE with the parked car ~9 texels to their side, near MIDDLE:
`fgtl_round` looks for a line or lane `FGT_LN_SEP` across from the car on
the rival's own side, up to `FGT_LN_RMAX` off it, and on SUNSET BAY's wide
straight none qualifies, so the rival closes to `FGT_LN_RSTOP` stations
and waits — although the road is 60..80 texels wide there. The test's
eight cases are PINE RIDGE and NEON HARBOR only, and each car stands *on*
INSIDE (lateral 0) or across the road on MIDDLE; no case is SUNSET BAY,
and none stands near MIDDLE in the WIDE cars' way. The test (8 passed
here) and this probe agree where they overlap (PINE RIDGE passes).

*Method note (a trap, recorded as a paper cut).* This audit's first
stopped probes **teleported** the car to the spot at the green. The game
does not re-track the player's waypoint after a teleport (read back: WP
214, station 641 — the grid — for a car standing at station 192), so the
kernel did not know where the car was: rivals drove into it (45..84 ticks
of contact) and on. Those runs are invalid and their numbers are not used.
The test's `Stopped` writes the waypoint and lap itself, which is honest;
it also writes `CF_PLACE = 6` (counted home), `AITOP` = its speed and
`AISPD` = 255, which a real stopped player's car does not carry.

### 4.6 Camera d: further, a smaller sky band, visible fog — ✓ (far clip partial)

- **Sky band:** the floor starts on line 72 in every race screenshot (32 %
  of 224) — HUD + panorama above, Mode 7 below. ✓
- **Fog in the COLDATA tables**, read from the ROM (`ES_R_FGT_SKY_GRAD`,
  6 themes × 3 planes × 224 lines): SUNSET BAY adds (R,G,B) **(15,2,1)** at
  the seam, 10 at line 80, 5 at 100, 2 at 120, 0 from ~150; NEON HARBOR
  (9,2,11) → 0. Non-increasing toward the car on both. Floor lines with an
  add ≥ 2: **62** (SUNSET) and **54** (NEON) of 152 — HANDOFF's 54–68. ✓
- **Fog on the screen** (mean colour of screenshot bands, the same frame):
  SUNSET BAY sky line 71 (231,181,74); floor 72..77 **(211,173,105)**;
  100..109 (144,148,89); 180..199 (105,114,90) — the far floor is pulled
  toward the sky's horizon colour. NEON HARBOR: sky (107,49,140), far floor
  (117,75,158), near (66,70,76). `fog_pair.png`. ✓
- **The far clip (556 texels):** not read from the PPU (its matrix
  registers are write-only and the pose blob's symbol was not resolved by
  this probe). The orbit test's picture check (screenshot floor pixels
  against the world through `geometry.py`'s camera, > 97 % match) passed
  here, which validates the geometry's far lines against the PPU's output;
  the 556 figure itself is the geometry's (`H_CAM · FOCAL / (SEAM − Y_H)`).
  Partial by method, not by evidence of a fault.

### 4.7 The finish orbit — ✓ (rivals: partial, owner's look)

Own probe, STREET CUP 1 (NEON HARBOR) cut to one lap (the test races
ROOKIE CUP 1), every frame from the flag: `US_CAM_H` − the car's `CF_H`.

- 0° at the flag, **one full turn, 360.0°**, back to **0.0°** at the end
  (`rel` every 30 frames: 0, 1.9, 24, 68, 115, 162, 209, 255, 303, 344,
  359.5, 360); the shots `orbit_sheet.png` show behind → side → front →
  other side → behind. ✓ (Measured against the car's heading, which the autopilot
  also turns, so single frames read up to 3.08°; the 30-frame steps of
  ~46–48° in the middle are the design's 1.54° a tick. The orbit module's
  own eased-and-monotonic check of `US_ORB` passed, 10/10.)
- **The cull:** across three orbit runs, no rival within the 112-texel box
  was ever drawn (OAM, by palette, every frame). In the ROOKIE CUP 1 run
  (stock car, 2nd, the field close: some rival inside 112 texels on all 299
  orbit frames) **rivals were drawn on 58 of 299 orbit frames**, every one at
  ≥ 112 texels (`orbit_rivals_sheet.png`: a rival on the road ahead of the
  camera mid-turn). So the orbit keeps rivals out of the *close* shot, not
  out of the shot: owner's look (orbit open item 0 already asks). LOW.

### 4.8 No dropped frame, PAL and NTSC — ✓

My own scans (`frame_scan.py`, the sweep's driver — int21's tables use the
pack driver `--noline --laps 2`; whole races, past the flag):

| event | console | to the flag: worst (lines) | after the flag | dropped |
|---|---|---|---|---|
| WORLD GP 1 (RED MESA revisit) | PAL, every frame after the flag two ticks | **291 of 312** (93.3 %), frame 488 (two ticks) | 257 | **0** |
| WORLD GP 2 (PINE RIDGE revisit) | PAL, two ticks after the flag | **275 of 312** (88.1 %) | 245 | **0** |
| WORLD GP 1 | NTSC | **237 of 262** (90.5 %) | 192 | **0** |
| WORLD GP 2 | NTSC | **228 of 262** (87.0 %) | 175 | **0** |

`US_FRAMES` stepped by one on every frame (an overrun would not be
counted). Against HANDOFF: WORLD GP 1 PAL 290 (pack driver) vs 291 here;
WORLD GP 2 278 vs 275. The FXPak: no hardware here; nothing found that
would differ (the header matches what the owner was told, §1).

### 4.9 OPTIONS — ✓

From VRAM's BG3 map: LEVEL row `>LEVEL   NORMAL`, and with the cursor on
it at NORMAL and at HARD the detail strip's five rows are **blank**, then
`LEFT / RIGHT: CHOOSE`, `A: CHANGE   B: BACK`. (On the SPEED row the strip
explains the unit: "MPH ALSO SPELLS IT TIRES / AND WEIGHS CARS IN LB".) ✓

## 5. Balance spot-checks

Rows from the balance record's §7 "revisits" / "int21" with the narrowest
margins, each raced whole on the tracked ROM by `field_sweep.py --laps`
with the row's build and driver (`test_fgt_revisits.row_build`):

| event | row (target) | build, driver | record | **raced here** |
|---|---|---|---|---|
| WORLD GP 2 NORMAL (re-designed by int21) | stock AEGIR LM (2nd) | sweep | 2, leader +0.18 (revisits) / +0.20 (int21) | **2, leader +0.20** ✓ — the tightest row in the game |
| WORLD GP 2 NORMAL | ceiling AEGIR LM (1st) | sweep | 1 | **1**, next 4.35 s behind ✓ |
| PRO TROPHY 3 NORMAL | quickest 1–2-part car, NOVALUX S + 2 (not 1st) | late | 2, leader +0.60 | **2, leader +0.60** ✓ |
| PRO TROPHY 2 NORMAL | stock MERIDIAN GT (2nd) | sweep | 2, +1.32 | **2, +1.32** ✓ |
| GRAND FINAL NORMAL | stock AEGIR LM (2nd) | sweep | 2, −4.88 / +1.32 | **2, −4.88 / +1.32** ✓ |
| STREET CUP 2 NORMAL (§4.1) | stock BISON V8 (2nd) | sweep | — | **2, leader +1.22** ✓ |
| WORLD GP 1 HARD (int21's new field) | stock NOVALUX S (4th or worse) | sweep | 4 (leader +2.58, car 3 +2.12, car 4 +1.60) | **4th**: leader +2.58, car 3 +2.12, car 4 +1.60 ahead; cars 1 and 2 behind by 0.18 and 0.82 ✓ |
| WORLD GP 1 HARD | plausible NOVALUX S + 4 (1st) | late | 1, by 2.90 | **1st**, by 2.90 ✓ |

The test shard on WORLD GP 1's four rows plus the two accepted HARD
exceptions: `4 passed, 2 xfailed in 1156.96s (0:19:16)` (the xfails:
`[6-hstock]` PRO TROPHY 1 3rd, `[10-hstock]` WORLD GP 2 stock car wins —
the owner's int11 exceptions). Every row raced here reproduced the record
to the hundredth: the races are deterministic on this image. The tightest
margin, WORLD GP 2's 0.20 s, is a scripted-driver margin: a player who
drives the stock AEGIR LM better than `sweep` by 0.04 s a lap wins NORMAL
WORLD GP 2 stock (L-3).

## 6. int21's open items, classified

| item | class | evidence here | remedy |
|---|---|---|---|
| **Two red lines tests** — let-by `[e11-…-4laps]` (rival 2 lifted 715 ticks; bound 480) and held-up (15 ticks of contact, rivals 1 and 4) | **test construction**, with one real kernel corner underneath | Reproduced to the tick (§2). Both race the GRAND FINAL's *revisits* field — designed for the reversed layout — on the first visit's floor (`FGT_LAYOUT 11:5`), paces dealt in reverse: a race no career contains. The let-by red is the same shape as int12/int14's accepted `[11-4]`. The 15-tick contact (two rivals level on WIDE and INSIDE where the lines meet) is a case the kernel's level-car rule does not cover; it can occur wherever two lines meet with two cars level, so it is a real corner, low-impact (a nudge between rivals). | (a) Give these fixtures their whole subject back: the pre-revisits GRAND FINAL field passed explicitly with layout 5 (the field is data; `lines_watch` already patches ROM bytes), so the tests mean what they were written for; (b) add a red-capable reversed test for the stuck pair (rival 3 directly behind 5 — the sweep construction — asserting the give-ups end in a pass within two laps), xfail-strict with the reason until the kernel measures a pass's gain on the passing line (§4 "int21" 2 — the owner's call); (c) file the level-on-meeting-lines contact as a kernel item. |
| **Off-road rescue's stale far tiles** (6–20 frames, up to 211 tiles) | **real defect**, visible (camera d's longer lever) — not one of the owner's nine asks, but on his camera | Independently reproduced, PAL ROOKIE CUP 1, six rescues after 90 frames steered off: stale tiles on 2, 5, 8, 11, 13 and 18 frames after SELECT; worst 59, 58, 77, 141, 3 and **188** tiles (every tile the camera can show, against the world file). `rescue_pair.png`: the road's far edge torn at the horizon 6 frames after a rescue. | int21's (a) re-seed in forced blank is the sure fix (a one/two-frame black blink at a moment the player expects a cut). A cheaper (d) not in HANDOFF: hold the fog at the sky's colour on the far lines while the map catches up (swap the gradient's indirect table to a "full haze" one for ~20 frames: no CPU, no new channel), hiding the stale band exactly where it lives. Do not take (b) (less frame margin, still 14 frames). |
| **Three revisit changes that barely slow a lap** (RED MESA's second wash +0.01..0.03 s, SUNSET BAY narrowed +0.00, PINE RIDGE logging road +0.1) | **acceptable against the owner's literal asks** (narrower, more dirt, a dirt road — each on the floor, §4.3); **open against his intent** ("more challenging") | The changes are on the floor (VRAM, `CF_SURF`). A line driver's lap barely moves because the changes sit off the racing line (SUNSET's straights) or where the line crosses them briefly (RED MESA's 85 dirt cells). | Owner's eyes first. If more bite is wanted: put RED MESA's wash across a braking zone's line (dirt where the car must turn), narrow SUNSET's corners rather than its straights, PINE's Timber Drop arc on dirt (HANDOFF's (a), ~25 tiles to free). |

## 7. Visual check from the tracked ROM

Shots in `<resume>/int21_audit_shots/` (each `<name>.png` the 256 × 224
picture, `<name>_raw.png` the emulator's frame), all viewed:

| shot | what it shows | verdict |
|---|---|---|
| `title.png` | the title: SUPERFORGE GT logo, the red supercar's reworked hood at dusk | ✓ clean, no flecks on the nose |
| `home.png`, `options.png`, `options_NORMAL.png`, `options_HARD.png` | HOME (LEVEL NORMAL in the strip); OPTIONS: SPEED MPH (an NTSC console's new career), GEARS AUTO, LEVEL; no level description | ✓ |
| `seat_{ntsc,pal}_{mph,kmh}.png`, `seat_ntsc_pair_zoom.png` | SPARRA RS from behind on SUNSET BAY's straight, MPH / KM/H HUD; the white helmet left in mph, right in km/h | ✓ |
| `revisit_e{6..11}_f1800.png` (+ `_f3000`) | driven, 25 s in, one revisit per circuit: SUNSET BAY's narrowed edge, SAKURA RING's chevrons into the second bus-stop, NEON HARBOR's waterfront chicane arrows, RED MESA's straight on the wash, PINE RIDGE's logging road, GRAND CIRCUIT reversed with chevrons | ✓ |
| `revisit_vram_l{6,8,9}.png` | the VRAM probe's frames (car placed on a changed cell) | ✓ |
| `fog_e0.png`, `fog_e3.png`, `fog_pair.png` | SUNSET BAY and NEON HARBOR: the far floor washed toward the horizon colour; 72-line sky band | ✓ |
| `orbit_sheet.png` (`orbit_{behind,side,front,side2,end}`) | NEON HARBOR, one orbit: behind → side → front → side → behind; FINISH, place, lap, time kept; speed, rev bar and minimap gone | ✓ |
| `orbit_rivals_sheet.png` | ROOKIE CUP 1 mid-orbit: a rival beyond the 112-texel box on the road ahead of the camera | owner's look (L-4) |
| `stopped5_e0_k149_t{10,30,60}.png`, `stopped5_t{10,30,60}.png` | the parked car on SUNSET BAY, the clock running, nobody coming by (the queue is behind the chase camera; positions in §4.5) | A1-1 |
| `rescue_pair.png` | 6 frames after two off-road rescues (PAL): right panel, the road's far edge torn at the horizon | A1-2 |
| `max_results.png`, `max_ending_card.png`, `max_ending_podium_{0,1,2}.png` | GRAND FINAL won at MAX (level stepped on OPTIONS): CHAMPION card "LEVEL MAX", "MAX 2X UNLOCKED!", the podium with fireworks | ✓ (the win was forced home as the ending tests do — no scripted driver wins a MAX GRAND FINAL; every other shot is from driven laps) |

## 8. The claims and the owner's invariants

### 8.1 int21's own claims (HANDOFF §3 "int21")

| # | claim | verdict | evidence |
|---|---|---|---|
| 1 | HARD WORLD GP 1: plausible build wins, stock car 4th; exception removed | ✓ | §5; the row shard 4 passed; `REVISIT_ROW_EXCEPTIONS` holds no `(9, …)` |
| 2 | GRAND FINAL passing tests on their floor; reversed check | ✓ as described, **partial in effect** | mechanism sound (§3); reds reproduce to the tick; the field is not restored (A1-3) |
| 3 | NORMAL WORLD GP 2 re-designed and strings out | ✓ rows / **partial** spread | stock 2nd +0.20, ceiling 1st by 4.35 (§5); strings out with the ceiling car, but with the stock car racing rival 3 never passes rival 4 (§4.2, A1-5) |
| 4 | event-keyed tests name their layout | ✓ | ids only (§3) |
| 5 | orbit hold streams three slices an axis | ✓ (not re-scanned) | code read: `FGTS_SLOTS 3` buffers, the race keeps `FGTS_PACE 2`, three only with the player's `CF_PLACE` set; the orbit module's floor-every-third-frame check passed on NTSC (10 passed). The forced all-two-tick PAL scans were not repeated (L-5). |
| 6 | rescue stale tiles found, not fixed | ✓ confirmed | §6: 6 of 6 rescues, up to 188 tiles, 18 frames |
| 7 | the frontend flake was the build; `.part` rename; md5 check | ✓ | Makefile links `.part` then `mv` (seen in the build log); `fgt_drive.Session` compares `rom_md5` with the built md5 |
| 8 | the suite's lines; fixes; reds | ✓ | every fixed test passes, every red is red with int21's numbers (§2) |
| — | ROM0 1,460 B, FARCODE 15,983 B, 48,029 B identical; gates exit 0 | ✓ | §1 |

### 8.2 The owner's invariants

| # | invariant | verdict | evidence |
|---|---|---|---|
| 1 | Rubber band: a ~4 s lap-1 mistake does not cost the race on NORMAL and HARD; stock car can't win NORMAL; MAX no easing | ✓ | §4.1: +5.3 s mistakes won on both levels by 4.70 / 3.68 s; stock 2nd; MAX 0 of 9,000 reads eased |
| 2 | Field bunched, spreads lap by lap | **partial** | §4.2: with the ceiling car, every gap grows; with the stock car racing, 3 of 4 grow and the designed 3-over-4 pass is never made (A1-5) |
| 3 | Revisits harder: SUNSET narrower, RED MESA more dirt, NEON/SAKURA walled chicanes, PINE dirt road, GRAND CIRCUIT reversed; no cut beats the clean line | ✓ on the floor; cuts per int21's run | §4.3 (VRAM, `CF_SURF`), §7 shots; the shortcut tests not re-run here |
| 4 | SPARRA driver left in mph, right in km/h; MPH default NTSC, KM/H PAL | ✓ | §4.4 |
| 5 | OPTIONS has no difficulty descriptions | ✓ | §4.9 |
| 6 | Stopped player: rivals go round | **✗** (SUNSET BAY) / ✓ (PINE RIDGE, NEON HARBOR) | §4.5: on ROOKIE CUP 1 the WIDE rivals stop behind a car near MIDDLE and the field queues (A1-1) |
| 7 | Camera sees further, smaller sky band, visible fog | ✓ (far clip by geometry) | §4.6 |
| 8 | Orbit: behind → side → round; rivals out of the shot | ✓ turn; partial rivals | §4.7 (L-4) |
| 9 | No dropped frame PAL/NTSC; identical on FXPak | ✓ on the emulator | §4.8; header §1; no hardware run |

## 9. Deviations and findings

| id | severity | finding | recommendation |
|---|---|---|---|
| **A1-1** | **HIGH** | Stopped player, ROOKIE CUP 1 (SUNSET BAY): with the car driven to a stop 3.4..4.5 texels off MIDDLE (30 % and 70 % round), the WIDE rivals stop 18..106 texels behind it at speed 0, `CF_PASS` 0, and the field queues behind them on the next lap: 4 of 5 rivals stopped for 120 s, all 5 for 150 s, none home. The owner's original bug, on the first event. | Kernel: when no line or lane on the rival's side is `FGT_LN_SEP` across within `FGT_LN_RMAX`, try the other side, then a free offset beyond the lines up to the road's edge (the road is 60..80 wide there); never wait at 0 behind a stopped player's car. Test: park the car (driven there, or with its waypoint, lap and station written) on every circuit at lateral offsets across the road — on each line and between them — and require every rival home; drop the `CF_PLACE = N` write (a stopped player is not home). |
| **A1-2** | **MEDIUM** | Off-road rescue: stale far tiles 2–18 frames, up to 188 tiles, 6/6 rescues; visible at the horizon. | Fix it: forced-blank re-seed (int21's a), or hold the far lines in full fog while the map catches up (new option d, §6). Add a per-frame floor check after a rescue to a test (the camera d probe stopped at the first clean frame, which is why "once in eight" was wrong). |
| **A1-3** | **MEDIUM** | `FGT_LAYOUT` restores the passing tests' floor, not their field; the two reds race a pairing no career races, and the reversed layout's stuck pair has no red test. | Pass the pre-revisits GRAND FINAL field explicitly with layout 5 (restores the subject); add a strict-xfail reversed stuck-pair test; owner decides the kernel change (gain measured on the passing line). |
| **A1-4** | LOW–MEDIUM | Stopped test `PASS_BY` 12 → 20 s for every case to admit one crawl-queue case (14.4 s). | Per-case bounds (≈8 s parked, 16 s the queue), the queue asserted as such. |
| L-1 | LOW | On the all-out circuit HARD has no rubber band at all (NORMAL takes HARD's row). The owner asked "HARD milder". | Owner's call; documented in `gen_game_data`. |
| **A1-5** | **MEDIUM** | NORMAL WORLD GP 2 with the stock car racing (2nd): rival 3 (designed 2.5 % quicker, starting behind 4) never gets by rival 4 in four laps, 0.33 s behind it at every crossing; with the ceiling car it passes in lap 2. The tail and passing tests never race the player mid-field. | Trace rival 3's pass state with the stock car in the race (`CF_PASS`, `ABRT`, `LET`, `HELD` every tick: a give-up loop like the reversed GRAND FINAL's, or a lift for the player's car that resets it); add the designed-pass check (`test_the_grand_finals_designed_passes…`'s reading) with the stock car racing, on the events whose fields design a pass. |
| L-2 | LOW | (folded into A1-5) | — |
| L-3 | LOW | NORMAL WORLD GP 2's stock-car row holds by 0.20 s (sweep): a player 0.04 s a lap better than the script wins it stock. | Owner's play-test decides; the field's leader could be 0.1 s a lap quicker. |
| L-4 | LOW | The orbit culls rivals only within 112 texels; on a close finish rivals beyond the box are in shot on ~20 % of orbit frames (58 of 299) and pop at the box edge. | Owner's look (orbit open item 0); a larger box or a fade if he wants none. |
| L-5 | LOW | The three-slice hold was verified on PAL forced two-tick scans by int21 and on NTSC only by the orbit module's floor check; the NMI drain of 3 + 3 slices in NTSC's shorter VBlank was not profiled. | One `FGT_PROFILE` NTSC scan of the hold's hook exit line. |
| L-6 | LOW | The orbit equivalence test is NTSC, one event, per frame; a PAL variant must compare per tick. | Add a PAL per-tick variant. |
| L-7 | LOW (doc) | `test_forge_gt_lines.py`'s comment names `test_a_genuinely_quicker_rival_gets_by_on_the_reversed_grand_final`, which does not exist (the reversed check is the parametrized swap case plus `test_the_grand_finals_designed_passes_are_made_on_grand_circuit_reversed`). | Fix the comment. |

## 10. Not done here

- The shortcut tests (`cannot_be_cut`, ~1.5 h) and the other row shards
  (excluded by the brief); `make gates` as one target (each gate by name).
- The cause of A1-1 and A1-5 inside the kernel was not traced (which
  `fgtl_round` branch refuses; why rival 3 never commits to its pass);
  the observations and their constructions are above, the probe in
  `<resume>/int21_audit_tools/probes.py` (`stopped5`, `EV` / `FRAC` / `HOLD_S`).
- The forced all-two-tick PAL hold scans of int21 item 5 (L-5); the far
  clip read from the PPU (§4.6).
- The orbit cull with a rival placed in the lens (the orbit module does
  it: passed).
- No real hardware: the FXPak boot is the owner's check (HANDOFF §4
  "exhirom" 0).
