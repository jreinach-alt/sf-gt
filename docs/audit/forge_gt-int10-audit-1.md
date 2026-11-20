# SUPERFORGE GT — int10 (the integration and the final balance pass): audit-1

Independent audit of `claude/fgt-int10` at `88436a9c` (detached checkout),
against the owner's binding decisions and the implementer's record
(`docs/audit/forge_gt-phase2-balance.md` §7 "int8", "int9", "int10";
`docs/fgt/HANDOFF.md` §3–§4; `docs/fgt/design.md`;
`docs/fgt/dx_paper_cuts_int4.md`). Research only: no game, tool or test file
was changed. Every number below was measured by this audit on the Mesen2
lockstep core, at most four emulator / pytest processes at once, each with
its own `SF_MESEN_HOME`. Scratch probes are named `<scratch>/…` and are not
committed; screenshots are in `<resume>/int10_audit1_shots/`. I cannot play
or hear the game: where a judgement needs a player's hands or ears it says so.

**Verdict: REMEDIATE (one geometry fix, one corner to verify, test fixes).**
The build is the claimed build byte for byte, every gate is clean, every
test the implementer says it fixed is green, every red it left is red with
its recorded numbers, the six balance rows I re-raced reproduce the record
to within 0.05 s, the pause menu and debug session write nothing to any of
the 2,048 battery bytes, and the driven screenshots match the world tile
for tile. What does not hold:

- **Decision 1 is broken at SUNSET BAY's Harbour Gate, by 3 ticks** (A1-2,
  HIGH). My own restored-state probe found a clean line (267) the suite
  never tried and a grass line that beats it (264, 31 ticks on the inside
  grass at the corner's entry). The suite's red reads it as a tie at 275.
  The record already names the fix: wall it at the kerb like Shell Corner.
- **PINE RIDGE's S-bend (9–10), which no test covers, probably breaks it
  too** (A1-13: grass 236 vs the best clean line found 242; not proven).
- Everywhere else the brief named — SAKURA's bus-stop and Lantern Step,
  RED MESA's Narrows on dirt, Shell Corner, both NEON branches — no grass
  or sand line beats clean; the gains are wall slides (accepted).
- NEON's quickest lines use Signal Tower's **painted** run-off, which the
  kernel drives as road and no `CAR_SURF`-based probe can see (A1-6): an
  owner reading, not a defect, and not new.

The rest is test hygiene: the dirt crawl exclusion blinds 21 % of RED
MESA's lap (A1-1); three of the reds are the tests' construction — the
crawl proxy, the pole start's contacts (all 25 are the player's script
rear-ending the leader), the nailed start's premise (A1-3); the engine-note
red is construction and the pitch range the player hears is intact (A1-4).
No remedy touches the rival AI or the wall physics.

## 1. Build and gates

- `make forge_gt forge_gt_silent FGT_TAD_COMPILER=…/tad-compiler` on
  `88436a9c`: **`767747fe64c07add07de1142a1a46c59`** (= the archived
  `superforge_gt_int10_767747fe.sfc`, byte for byte) and silent
  **`ff3be05ff8d72ff7f60ba9c4471ddf8a`**. Both claimed md5s ✓.
- Gates, each exit 0:

| gate | result |
|---|---|
| `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` | ROM0 1,517 B free (margin 512), FARCODE 24,932 B free; `forge_gt_silent.sfc: 39023 B of code identical`; the profiling build ok (1 unreachable site noted, as before) |
| `cleanroom` | clean (1,475 text files) |
| `width-check` | 0 new |
| `tick-check` | ok |
| `time-check` | ok |
| `map-check` | 0 NEW finding(s) across 367 files |

The record's numbers (ROM0 1,517, FARCODE 24,932, 39,023 B identical) ✓.

## 2. Targeted re-runs (summary lines verbatim)

| run | tests | result |
|---|---|---|
| tuning ×4 (fixed) | `test_holding_the_d_pad_is_an_arc…`, `…tyres_raise_cornering_grip…`, `…manual_gears_run_to_the_limiter…`, `…too_high_a_gear_labours…` | PASSED ×4 |
| frontend panels (fixed) | `test_menu_text_stays_inside_its_panels` | PASSED |
| lap table (left red) | `test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road` | FAILED: `PINE RIDGE: HALCYON C maxed 56.22 is not 2% slower than the quickest stock A [57.52, 55.22]` |
| engine note (left red) | `test_the_engine_note_rises_with_the_revs_the_hud_shows` | FAILED: `rev steps heard: [9, 10, … 21]` |
| (the seven above, one process) | | `2 failed, 5 passed in 142.26s (0:02:22)` |
| `test_forge_gt_gearing.py` + `test_forge_gt_dirt.py` (incl. the fixed final-drive and stock-laps tests) | 12 + 5 | `17 passed in 191.66s (0:03:11)` |
| lines (one process) | `[9-5]` WORLD GP 1 crawl (fixed); `…held_up_by_a_slower_one_gets_by` (left red); `only_a_quicker…[1-2]` (the shove separation) | `1 failed, 2 passed in 678.40s (0:11:18)` — the red: `a crawl of {'1': 33, '2': 95, '3': 82, '4': 83, '5': 75} ticks` |
| race_rules rescue (fixed; alone) | `test_a_car_that_cuts_the_line_is_found_again…` | `1 passed in 35.82s` |
| round 4 reds (one process) | Lantern `[sparra+2]`, `[harbour-gate]`, pole `[0-1-False-False]`, nailed `[9]` | `4 failed in 1145.03s (0:19:05)` — each with the record's numbers (§5) |
| `test_forge_gt_split.py` | 12 | `12 passed in 970.78s (0:16:10)` |
| `test_forge_gt_pause_menu.py` | 8 | `8 passed in 653.84s (0:10:53)` |
| debug sessions (`-k "debug_session or greyed"`, frontend + laptimes) | 4 | `4 passed, 49 deselected in 256.39s (0:04:16)` |

Every "fixed" test is green and every "left red" test is red with the
record's message and numbers. (Environment note: the worktree at `88436a9c`
has no `pytest.ini`, so pytest takes the main checkout's — `rootdir` is
the main checkout — whose `pythonpath = .` points at the other
lineage. Harmless here: every GT module puts its own tree's `tests/`,
`vendor/` and `tools/fgt/` first. Paper cut filed.)

## 3. Claims, ✓ / ✗ / partial

| # | claim (record / HANDOFF) | verdict | evidence |
|---|---|---|---|
| C1 | ROM `767747fe…`, silent `ff3be05f…`, deterministic build | ✓ | §1 |
| C2 | Gates clean; ROM0 1,517 B, FARCODE 24,932 B; 39,023 B silent code identical | ✓ | §1 |
| C3 | Merges keep both sides (`lnb` 23 words: split 17..20, dirt 21..22; stats claim 16,640 B) | ✓ (spot) | `test_forge_gt_split` 12 passed, `test_forge_gt_dirt` 5 passed (incl. `test_the_kernels_dirt_cells_are_the_dirt_stations`), gearing 12 passed — each feature's own suite green on the merged ROM |
| C4 | Pause menu: RESUME / RESTART / EXIT, nothing of an abandoned race kept | ✓ | §2 (8 passed); §9 (no byte of 2,048 written); `pause_menu.png` |
| C5 | Debug session never writes the battery, skips the profile pages | ✓ | §2 (4 passed); §9 (full race to the flag, 0 writes) |
| C6 | SAKURA's Lantern Step; no grass line beats clean | ✓ | `test_…lantern_step…[sparra+2]`'s `no_shortcut` part passes (it fails on the braking-zone premise only, §5); §6 |
| C7 | SUNSET BAY wide straights (68), narrowing 160 before bends | ✓ | `test_sunset_bays_long_straights_are_wide…` passed; `sunsetbay_wide_straight*.png` |
| C8 | Shell Corner walled at the kerb, 200 either side; quickest held line a wall slide 201 vs best clean 220 | ✓ | `art/fgt/tracks/track_defs.py:33–40` `pockets=((4, 4, "kerb", 200.0),)`; §6: best clean 218, wall slide 200, best off-tarmac 248 |
| C9 | RED MESA dirt 4,300..6,400, lower grip, darker/greyer (`#6c5044`, berm `#34241c`) | ✓ | dirt suite 5 passed (pull 0.750, turn 0.686, brakes 0.786 vs the mirror); `art/fgt/tracks/scene_themes.py:724–725`; `redmesa_chevrons.png` |
| C10 | Narrows' six chevrons back, on dirt (`chevron_d`) | ✓ | `scene_themes.py:728,859`, `scene_core.py:829–844`; `redmesa_chevrons.png` shows them on dirt; RED MESA floor 241 tiles (≤ 256) |
| C11 | NEON's mirror-image Y split; neither branch quicker | ✓ | split suite 12 passed (incl. `test_neither_branch_is_quicker_for_any_car[0,5,7]`); §6 |
| C12 | Per-car engine/gearbox; gearbox parts reshape gearing and curve; SHORT/STD/LONG final drive (decision 7) | ✓ | gearing suite: `test_a_gearbox_part_reshapes_the_curve_band_by_band[close-ratios, light-flywheel]`, `test_the_rev_needle_drops_at_every_upshift`, `test_the_final_drive_is_chosen_in_the_tune_shop_and_kept`, `test_no_final_drive_is_quickest_on_every_circuit` — all passed; `tune_shop.png` (0-160 2.10 → 1.93 with RACE CAMS; FINAL < STD >) |
| C13 | Scripted driver's pass offset fixed at 15 | ✓ | `tools/fgt/field_sweep.py:24,78–79` |
| C14 | int9wd "broken" shots were a teleport artefact | ✓ | every shot of mine was driven; 0 floor mismatches in 686 periodic checks (§8) |
| C15 | Fixed after the suite (tuning ×4, panels, final drive, WORLD GP 1 crawl, rescue) | ✓ green; two of the fixes **weaken** their test (dirt crawl exclusion; rescue range) | §2, §4 |
| C16 | Left-red list, each with its evidence | ✓ (each reproduced) | §2, §5 |
| C17 | NORMAL: ceiling wins 12/12, stock 2nd 12/12, NEON reach 2nd | ✓ on the 6 rows re-raced | §7 |
| C18 | HARD: plausible wins 12/12, purse not winning the first three, stock off the podium but PRO TROPHY 1 / WORLD GP 2 | ✓ as stated (HARD ROOKIE CUP 2 re-raced) — the two stock-car exceptions are a **partial** against decision 4 | §5, §7 |
| C19 | Fields varied, long tail; leaders kept but three | **partial** | 23/24 fields have five distinct car+tune pairs; NORMAL ROOKIE CUP 1 (KEPT) has PICO 13 t0 ×3; WORLD GP 1's tail measured 15.2 / 4.3 / 5.7 / 6.1 s (§7) |
| C20 | Rival AI and wall physics unchanged by int10 | ✓ walls; ✓ int10's own commits; the merged features' rival code by design | `git diff 01889074 88436a9c -- engine/features/fgt_race/fgt_race.asm` has no added or removed line naming a wall or barrier: the wall physics is int7's. int10's own (non-merge) commits touch no `engine/` file (C23). The merged features add rival-kernel code to `fgt_lines.asm` (+255 lines since int7: the split's branch choice `fgtl_br` / `fgtl_xok`, the dirt's pace `CF_AISPDD`) — the owner's requested features, not a change to how rivals drive elsewhere; the fields (paces) were re-designed, as the brief asks. Not re-audited here line by line |
| C22 | Harbour Gate: "It does not beat the clean line (the owner's rule holds, by zero ticks)" (record §7 int10, left reds) | **✗** | §6: best clean found 267, a grass line 264 (31 grass ticks, waypoints 193–195) |
| C23 | "None [of the reds] was fixed by changing the AI, the wall physics or a car's stats" | ✓ | int10's own non-merge commits touch no `engine/` file: `art/fgt/tracks/*` (Shell Corner's wall, chevrons, colours), `tools/fgt/*` (fields, pass offset, laps), tests and docs (`git log --no-merges --first-parent 3b4aeae6^..88436a9c`) |
| C21 | `design.md` describes the game as shipped | **partial** | `docs/fgt/design.md:919–921` still gives int8's Lantern Step numbers ("never brakes … 46–52 ticks slower"; "wall slide gain 1–3 ticks"); int10 measured 493 vs 496 and a 10-tick gain |

## 4. The test changes int10 made

Every test file int10 touched, diffed against the feature heads (int8
`b771743d`, pause `a0d884a4`, width/dirt `46317353`, split `b62cc6a0`,
gearing `2a35aa4b`) and through the merges' combined diffs (`git show --cc`).
"Fair" = an update to a deliberate design change that still reads the
output it claims; "weakened" = the test now accepts something it used to
catch, or reads less than its name says.

| change | where | judgement |
|---|---|---|
| **Round 4 shortcut probe: surface counting** — `off += 2 <= SURF <= 4`; wall events counted apart | `tests/test_forge_gt_round4.py:634` (merge `9bd838f0`) | **Fair.** int8 (`b771743d`) counted `SURF >= 2`; width/dirt `2..4`; int10 kept `2..4`. The only code the change drops is dirt (7, the circuit): `fgtr_surface` already writes painted run-off (6) and the start line (5) into `CAR_SURF` as road (`engine/features/fgt_race/fgt_race.asm:2177–2185`), so int8's `>= 2` never saw paint either. **Latent blind spot, not a regression:** no probe that reads `CAR_SURF` can see a line over painted run-off. SAKURA, RED MESA and SUNSET BAY have no paint tile (floor count, §6), so their probes are complete; NEON HARBOR has 2,725 and GRAND CIRCUIT 812, and `test_forge_gt_split.py`'s "every run clean" (which reuses `Runs`) cannot see paint. The docstring's "the run-off, a cut" over-claims. **LOW**; fix: read the floor file under the car (`D.Track.surface`) alongside `CAR_SURF`, as §6's probe does. |
| Wall ticks counted apart (int8's own) | same | Fair: the owner's decision 1 (wall slides accepted). `no_shortcut` still fails a grass/sand line that is merely *equal*-or-quicker. |
| **Dirt cells left out of the swap crawl** — `and not tr.dirt(c["ST"] >> 1)` | `tests/fgt_lines_cases.py:553` (`420dabd6`) | **Weakened.** The crawl reading (`SPD + 256 < TGTE` and slower than every car within 8 stations ahead — `all([])` is true with no car ahead) is a proxy that reads a car still pulling up to its target as a crawl. On dirt the pull is 3/4, so every car out of the Narrows reads one. Leaving dirt out removes 2,100 of RED MESA's 9,937 texels (21 %) — including the Narrows' exit, where a held-up car is most likely — from every RED MESA crawl reading. The honest fix is to the proxy, not the floor: count a crawl tick only with a car in the window ahead (`ahead` non-empty), or only while the car is not gaining speed. That same fix explains GRAND FINAL's 95 (§5). **MEDIUM**. |
| **Player-shove separation** — off-road spells must start within `PUSH_LEAD` 120 ticks of a contact with the player's car and end within `OFF_BACK` 300 of the last one | `tests/fgt_lines_cases.py:440,476,533–538`; `tests/test_forge_gt_lines.py:673–674,785–790` (`778bf032`) | **Fair in intent, looser in bound, and not exercised.** It still fails any rival that leaves the road on its own (stronger than the old "≤ 30 ticks" in that respect) but lets a shoved rival stay off for up to 5 s after the last contact (was 30 ticks in all). On int10's ROOKIE CUP 2 field my re-run had **0 off-road ticks and 0 spells** (`off the road (ticks) {'1': 0, … '5': 0}; spells … []`), so the new acceptance path was not used — the case that motivated it is on int8's field. Acceptable; record it. **LOW**. |
| **Rescue position** — accepts the car set down 0..5 waypoints before `lost_wp` | `tests/test_forge_gt_race_rules.py:686` (`88436a9c`) | **Fair.** `fgtr_rescue_now` (`engine/features/fgt_race/fgt_race.asm:2411–2460`) has stepped back up to `FGT_RESCUE_BACK` (6) waypoints while the waypoint is still ahead of the car since the first commit (`556a78b8`); `range(6)` matches the loop's 5 steps. It no longer checks that each skipped waypoint was ahead of the car (it accepts any 0..5) — a small loss; the comment says "one before it" but the code accepts five. **LOW**. |
| GRAND FINAL swap deal `"held"` — of all 120 deals the one holding the most cars up on their own lines | `tests/fgt_lines_cases.py:404–417` (`420dabd6`) | **Fair, stronger.** It restores the scenario the test is named for (held-up cars) after the INSIDE-lap deal stopped producing one. |
| Lines pass count (`PS_GOT`), contact hold on the rival's turn | `tests/test_forge_gt_lines.py:447–457,577–597` (`778bf032`) | Fair: each now reads the kernel's own rule (`fgt_lines.asm` `@gained`, the 1-in-4 seek), and adds an assertion (an uncounted pass ended < 4 stations clear). |
| Tuning unsteered runs moved from SAKURA RING's grid to STREET CUP 1's (`CORNER_EVENT = 3`) | `tests/test_forge_gt_tuning.py:266` | Fair: int8 moved SAKURA's start onto a short straight; the measurement needs straight road. |
| Manual-gears comparison cut at the first off-road tick, `n >= 240` | `tests/test_forge_gt_gearing.py:248` (merge) | **Weakened slightly**: on SAKURA's int8 start the window can shrink from ~420+ ticks to 240, which may stop before the upper gears. The tuning tests' fix (STREET CUP 1's grid) would keep the whole window. **LOW**. |
| Tune shop FINAL row exempted from the panel rule on the tune shop page | `tests/test_forge_gt_frontend.py:515` | Fair: the gearing put the row there on purpose; the screenshot (§8) shows it on the showroom floor under the car, clear of the panels and the car. |
| HARD ROOKIE CUP 3: the purse may finish 4th if the stock car is 4th or worse | `tests/test_forge_gt_round4.py:998–1020` (`704e00f2`) | Fair: the owner's words at int10 are quoted in the comment; decision 4 only forbids the purse *winning*. It adds a stock-car race. |
| Designers' checks: `LEADER_CHANGES`; the "only on SAKURA RING" condition dropped | `tests/test_fgt_tools.py:269–285,375–410` (`863d85f5`) | Fair but looser: a leader may now leave its window on any circuit (was track 4 only), each `RULE_EXCEPTIONS` row carries its reason and raced result. |
| `test_fgt_tracks` racing line: `ROADLIKE` incl. dirt, split-aware | `tests/test_fgt_tracks.py:123–145` (merge) | Fair. |


## 5. The reds, classified

Classes: **TC** = test construction (the game is right, the test reads a
proxy or a premise that no longer holds); **DEFECT** = real, breaks an owner
decision; **ACCEPT** = real, but inside the owner's decisions. No remedy
below touches the rival AI or the wall physics.

| red | re-measured | class | evidence | remedy |
|---|---|---|---|---|
| PINE RIDGE class overlap: HALCYON C at its ceiling 56.22 against the stock NOVALUX S 55.22 (1.8 % < 2 %) | `test_fgt_tools.py:631`; same numbers | **ACCEPT** | A design margin, not an owner decision: the maxed B car is still 1.0 s a lap slower than a stock A car. No NORMAL/HARD target row depends on it (PINE RIDGE's ROOKIE CUP 2 / WORLD GP 2 rows: §7 and the record). | Record it; if the owner wants the 2 % margin kept, take it from the HALCYON C's ceiling parts list, not the physics. Defer. |
| Engine note: rev steps heard 9..21, span 12 < 14 | `test_forge_gt_audio.py:108`; my probe reproduces it | **TC** — the player does **not** hear a worse note | `<scratch>/probe_engine_note.py`, S-DSP pitch registers, same car (MERIDIAN GT) on int10 (`767747fe`) and on the int10-minus-gearing build (`689e90ce`, `<resume>/int10_tools/tree_pre`). The test's own run (event 2, unsteered, 700 frames) spends 279 / 700 frames off the road on int10 and 260 / 700 on the pre-gearing build — it was never a clean measurement. Pitch heard, unsteered: **977..3412 on both** builds (ratio 3.49, p5–p95 1421–3205 on both). Steered flat out on NEON HARBOR's long top straight (event 3, 1500 frames, 0 off-road): int10 **977..3632** (rev 22 reached), pre-gearing 977..3412 (rev 21). Steps heard ≥ 8 frames: int10 14..22, pre 11..21 — with a real gearbox the needle climbs through steps 0–13 in 1–3 frames each in first gear and then saw-tooths in the top band. The note spans the same two-octave ladder and slightly more at the top; it now drops at each upshift (the gearing's intent, owner decision 7). I cannot hear it; the registers say the range is intact. | Measure on STREET CUP 1's straight, steered; assert the pitch span over the run (lowest-to-highest ≥ the ladder's) and monotone pitch by step, with a ≥ 3-frame bin, not "≥ 8 frames per step". |
| GRAND FINAL swap: car 2's longest crawl 95 > 90 | `test_forge_gt_lines.py:629`; `crawl {'1': 33, '2': 95, '3': 82, '4': 83, '5': 75}`, 0 lifted ticks | **TC** | Car 2 is the slowest car (alone 63.68 s); its race laps were **64.88, 63.68, 63.68** — after the start lap it lapped exactly at its own alone pace, so the "crawl" cost it nothing. The crawl proxy (`tests/fgt_lines_cases.py:545–553`) counts any tick more than a texel under its target and under every car within 8 stations ahead — with **no car ahead** `all([])` is true — so a car pulling up to its target out of a slow corner reads as a crawl. That is the same mechanism int10 patched on dirt by excluding the floor (§4). | One fix for both: count a crawl tick only with a car in the window ahead (or only while not gaining speed); then drop the dirt exclusion. |
| SAKURA Lantern Step `[sparra+2]`: never-brake line 493 vs best clean braked 496 | `test_forge_gt_round4.py:830`; `held 493 against braked 496`; `wall-slide gain 10 ticks (braked to 889 from 10 lat 3: 486, 4 wall ticks)` | **ACCEPT** (owner decision 1) | The never-braking line is a wall slide (10 wall ticks, 0 grass); `no_shortcut` passes — no grass/sand line beats clean. My probe (§6) agrees. What fails is int8's own "braking zone" premise, which is not one of the owner's binding decisions. Note `docs/fgt/design.md:919–921` still says "every line that never brakes is 46–52 ticks slower … wall slide gain 1–3 ticks" — int8's numbers, stale. | Accept; restate the braking-zone assertion over lines with no wall tick (a clean flat line must still be CUT_MARGIN slower), and update design.md. If the owner wants the step to *require* braking even for wall-riders, deepen the step (geometry), not the walls' physics. |
| SUNSET BAY Harbour Gate: held line 3 ahead +24 runs wide 84 ticks off and takes 275 = best clean 275 | `test_forge_gt_round4.py:728`; same numbers | **DEFECT against decision 1 (small)** — worse than the red says | The red itself is a run-wide equal to the suite's best clean line. My probe (§6) finds a better clean line (**267**, braked to 0.78 of VMAX from W0+6, aim 3 ahead) and a **grass line that beats it: 264**, aim 4 ahead, braked to 0.86, 31 ticks on the inside grass at waypoints 193–195 (the corner's entry), and three more at 266. So the rule is broken by 3 ticks (0.05 s); the suite's braked search never found the 267 / 264 pair, which is why it reads a tie. | Wall Harbour Gate right behind its kerb as Shell Corner (the record's own next step; 4 floor tiles to spare) — geometry, not wall physics; then re-run the suite's test with §6's braked grid added (k 3–4, 0.78–0.88 of VMAX). |
| ROOKIE CUP 1, player on pole: 25 rival-player contact ticks in 30 s (≤ 10) | `test_forge_gt_round4.py:215`; same | **TC** | `<scratch>/probe_pole.py` replays the test's drive and attributes every tick: **all 25 are rival 5 (the pole leader) 7–12 texels *ahead* of the player** (along the player's heading), speeds equal — the player's scripted driver (field_sweep `sweep`) running into the back of the leader at ticks 126 and 1261–1665 while on the throttle. None is a rival driving into the player. The count is the player's driving, not the rivals' awareness (decision 4 / N4, which the test is for). | Count only contacts where the rival is level or behind the player (`along ≤ 0`), or give the player script a following gap; the AI is not involved. |
| WORLD GP 1 nailed start: rival 4 level (0 texels) with a plain start at 1 s | `test_forge_gt_round4.py:364`; `lead over rival 4 … plain {60: 0.0, 120: 19.0}, rocket {60: 32.0, 120: 71.0}; gain +32 / +52` | **TC / ACCEPT** | Only the *plain* premise fails ("rival 4 stays ahead of a plain start"): on the gearing's rows the class car launches as quickly as rival 4. The two assertions the owner's words map to — a rocket start a car length clear at 1 s (+32 > 2 × radius) and ≥ 40 texels up the road at 2 s (+52) — would pass (the test stops at its first assert; the printed numbers show it). | Drop the plain-start premise for event 9, or measure the rocket against the plain start only. |
| HARD: stock car 3rd on PRO TROPHY 1, wins WORLD GP 2 | the record's rows | **DEFECT against decision 4 as worded ("the stock car stays off the podium")**, known and documented | PRO TROPHY 1 is int7's KEPT field (3rd since int8); WORLD GP 2's stock AEGIR LM is the quickest car in the game and the phase-2 exception (the plausible build is slower than it). Both are carried, not introduced, by int10, and both are recorded in HANDOFF §3. | Owner call: either a HARD WORLD GP 2 field whose leader beats a stock AEGIR LM (it then also beats the plausible build unless that build is the AEGIR LM itself), or accept the exception in writing. PRO TROPHY 1 HARD: redesign the KEPT field (its window is empty on the gearing's laps, `RULE_EXCEPTIONS[(6, True)]`). Defer to the owner; not a regression. |

## 6. Shortcut invariant, independently

**My own probe** (`<scratch>/probe_cut.py`): the round-4 `Runs` plumbing
only for the restored state (work RAM written back before every run, the
car put on W0 at its top speed, rivals parked); the **driving and counting
are mine**. Lines: pure pursuit at waypoint `wp + k`, `lat` texels right,
each flat out **or braked** (from a waypoint before the corner to a
fraction of VMAX, held to the corner's end) — the suite brakes only near
the line (lat 0..8) and never combines braking with a wide offset or an
aim further ahead. Counting per tick: `CAR_SURF` (grass 2, sand 3, wall
tile 4), the race's wall event, **and the floor file under the car**
(`fgt_drive.Track.surface`) — which matters, because the kernel reports
painted run-off as road (`fgt_race.asm:2177–2185`). "Clean" = no
grass/sand/paint tick and no wall event; "wall-only" = wall events, nothing
else; "off" = any grass/sand/paint tick. Cars: the quickest each corner's
events bring, as the suite chose them. Grids: a broad one (k 2,3,4 × lat
−24..24 × flat or braked to 0.70/0.78/0.86), then finer clean-line
searches wherever an off line came close (each named below).

| corner (car) | runs | best clean | best wall-only | best off-road (grass/sand/paint) | verdict |
|---|---|---|---|---|---|
| SAKURA bus-stop (SPARRA RS + 2) | 84 + 32 | **464** (k2, braked to 0.63 from W0+12) | 450 (13 wall ticks) | 657 (6 grass + 148 wall) | ✓ no off line close |
| SAKURA Lantern Step (SPARRA RS + 2) | 324 (the full grid: k 2,3,4,6 × lat −32..32 × flat or braked to 0.62–0.90 from W0+8/+10; 56 pinned and rescued) | **498** (k2 lat 0, braked 0.82 from W0+10) | **484** (3 wall ticks) | 633 (8 grass + 55 wall) | ✓ no grass line within 135 ticks. Never-brake best **493** (k2 lat +16, 10 wall ticks, 0 grass) = the suite's 493 to the tick: a wall slide 5 ticks under my best clean — §5's red, inside decision 1 |
| RED MESA Narrows on dirt (AEGIR LM ceiling, WORLD GP 1) | 84 + 28 (70 of the broad grid's fast lines pinned on the walls and rescued) | **217** (k2 lat −4, braked to 0.65 from W0+7; the record: 216) | 222 (5 wall ticks) | **none**: no run of 112 put a tick on grass or sand — the walls at the kerb leave nowhere to cut | ✓ |
| SUNSET BAY Shell Corner (MERIDIAN GT ceiling) | 84 | **218** (k3, braked 0.86 from W0+6) | **200** (3 wall ticks; the accepted slide) | 248 (1 grass, 11 wall) | ✓ (record: 220 / 201 / 248) |
| **SUNSET BAY Harbour Gate** (MERIDIAN GT ceiling) | 84 + 130 | **267** (k3 lat 0, braked 0.78 from W0+6) — 8 ticks quicker than the suite's best clean (275) | none | **264** (k4 lat 0, braked 0.86: **31 grass ticks at waypoints 193–195, an inside clip at the corner's entry**); also 266 ×3 | **✗ by 3 ticks (0.05 s)**: a grass line beats the best clean line I found. The suite's test reports "best clean 275, quickest off 275" because its braked search never found the 267 line. Small, but the owner's rule is binary. |
| NEON Signal Tower → split, left branch (AEGIR LM ceiling, PRO TROPHY 3) | 84 | none (every run touches a wall) | 387 (paint-free, 12 wall ticks) | **372** (k4 lat 8: **31 ticks over painted run-off at waypoints 113–114**, Signal Tower's exit, + 13 wall ticks) | paint line 15 ticks quicker than the best paint-free line; **no grass/sand** |
| NEON, right branch | 84 | none | 421 | **367** (paint at 113–114 only; nothing on the branch itself) | paint line quicker; the split itself is clean (no paint, no wall on either branch in the quick lines) |
| **PINE RIDGE S-bend, control points 9–10** (AEGIR LM ceiling, WORLD GP 2) — from the static screen | 78 + 160 + 36 | **242** (k1 lat −16, braked 0.44 from W0+2); field_sweep's `sweep` as it drives 257 (clean) | none | **236** (k2 lat −8, braked 0.46: **15 grass ticks at waypoints 156–158**, the S's junction); 236–240 ×5 | **✗ probable, 6 ticks (0.1 s)**: not proven — the clean search narrowed 245 → 242 with refinement, so a finer one may close it. No test covers this corner. |
| GRAND CIRCUIT control point 4 (AEGIR LM ceiling) — from the static screen | 84 + 60 | none found | none | 300 (118 grass) | inconclusive: my pursuit driver could not hold the corner clean at any speed tried (0.40–0.86) |

**The static screen** (`<scratch>/static_screen.py`): for every bend on
every circuit, straight chords from 40–240 texels before it to as far after
it, ±24 texels at either end, sampled every 2 texels on the built floor; a
chord that touches a wall tile is blocked. **Every chord through SAKURA
RING's chicanes, RED MESA's Narrows, SUNSET BAY's Shell Corner and Harbour
Gate and all fourteen NEON HARBOR corners is blocked by a wall**, and every
other RED MESA bend but control point 3 (12.8 texels saved for 289 on
grass). The open chords that save the most against the centre line: PINE
RIDGE 9 (39 texels saved for 109 on grass), GRAND CIRCUIT 12/13 (32 for
408), GRAND CIRCUIT 4 and 2 (27 for ~155), PINE RIDGE 10 (26 for 91),
PINE RIDGE 1 and 7 (23 for ~170), SUNSET BAY 9 (22 for 175); the rest
under 20. A chord saving tens of texels for a hundred or more on grass
(capped at 2.2 texels a tick, `gen_game_data.py:118`) is normally a loss —
which is why only the tightest (PINE RIDGE 9–10, GRAND CIRCUIT 4) were
driven. Harbour Gate's chord is blocked yet a clip at its *entry* (not a
chord across the bend) still gains: the static screen cannot see that
class.

Wall slides (accepted, decision 1): Shell Corner 200 vs 218 (18 ticks),
the bus-stop 450 vs 464 (14), the Lantern Step 484 vs 498 (14; the suite: 486 vs 496).

**Painted run-off (NEON HARBOR, GRAND CIRCUIT).** At NEON every quick line
through Signal Tower uses its painted run-off (the floor reads paint; the
kernel drives it as road, as designed since round 1: NEON is "90-degree
street corners between walls", and `scene_core.py`'s run-off zone is
painted there). Whether paint is "run-off" under decision 1 is the owner's
reading; if it is, NEON's corners all need the same check. Not introduced
by int10 (the split starts 100 texels after Signal Tower; the paint is the
corner's).

## 7. Balance spot-check

Six target rows, one whole race each on the tracked ROM (`767747fe`,
`tools/fgt/field_sweep.py E --laps --driver D --car M --parts …`, NTSC, the
player from the back). Builds and drivers derived independently from the
catalogue (`builds.ceiling / plausible`, `field_design.rules(...)["reach"]`,
the bracket's quickest driver from `solo_laps.json`; `<scratch>/rows.py`).
The narrowest margins in the record were chosen.

| row | why chosen | build, driver | record | measured | ✓ |
|---|---|---|---|---|---|
| NORMAL ROOKIE CUP 2 ceiling (PINE RIDGE) | narrowest ceiling win; **gearing-sensitive** (CLOSE RATIOS fitted) | PICO 13 + 11 parts, sweep | won by 1.6 | **won by 1.58** | ✓ |
| NORMAL PRO TROPHY 1 ceiling (SUNSET BAY, wide straights) | narrowest ceiling win (late); **gearing-sensitive** (LIGHT FLYWHEEL) | MERIDIAN GT + 5, late | won by 1.5 | **won by 1.47** | ✓ |
| NORMAL WORLD GP 1 stock (RED MESA, **dirt**) | narrowest stock-2nd margin on dirt | NOVALUX S stock, sweep | 2nd, leader +1.4 | **2nd, leader +1.37** (laps 37.38–37.25) | ✓ |
| NORMAL PRO TROPHY 3 reach (NEON HARBOR, **split**) | decision 3: no 1–2-part reach car wins at NEON | NOVALUX S + INTERCOOLER, RACE COMPOUND, late | 2nd, leader +1.3 | **2nd, leader +1.33** | ✓ |
| HARD ROOKIE CUP 2 plausible (**HARD career row**) | narrowest HARD win; its leader changed at int10 | SPARRA RS + 7, sweep, `--hard` | won by 1.9 | **won by 1.85** | ✓ |
| NORMAL WORLD GP 2 stock (PINE RIDGE) | the narrowest stock-2nd in the table | AEGIR LM stock, sweep | 2nd, leader +0.8 | **2nd, leader +0.85** | ✓ |

**Long tail, a whole race** (`field_sweep.py 9 --parked 5`, NORMAL WORLD
GP 1, the player parked, every rival to the flag). Flying laps car 1..5:
42.67 41.93 42.00 41.87 41.93 / 41.80 40.60 40.60 40.60 40.67 / 40.73 39.40
39.47 39.47 39.47 / 40.00 38.60 38.53 38.53 38.60 / 35.80 35.80 35.87 35.80
35.80 — finishing order 5 > 4 > 3 > 2 > 1, gaps between neighbours (summed
crossings) **15.2, 4.3, 5.7, 6.1 s**: the leader runs away (decision 5:
"good") and the gaps behind it grow down the order. Matches the record's
"15.2, 4.3, 5.7, 6.1" exactly. Field variety (no identical car+tune pair)
is asserted by `test_every_field_is_the_designers_own` and the pair rule
test for the re-designed fields. Reading all 24 int10 field rows
(`<scratch>` parse of the record's tables): **one field repeats a car+tune
pair — NORMAL ROOKIE CUP 1, PICO 13 t0 three times** (ROLLER / KEEN /
TOURER), int7's field kept since int8 (`tools/fgt/field_design.py:264–271`
`KEPT`, reason recorded: in that class range only three pairs lap > 2.5 s
slower than the stock PICO 13, and the varied field the rules allowed put
the stock car 3rd — decision 3 first). Its tail is also flat (0.7 / 0.7 s).
The other 23 have five distinct pairs. **Partial against decision 5**,
carried from int8, documented, not introduced by int10.

Not re-raced (time budget): the other 33 target rows. On the six above the
record is reproduced to within 0.05 s, which is the frame-level determinism
the harness promises.

## 8. Visual check (tracked ROM, driven, no teleport)

`<scratch>/shots.py`: a real race with `field_sweep`'s `late` driver from
the green, the screen captured where the player's car passes a given
centre-line distance, and **every shot's Mode 7 floor checked tile for tile
against the world file** (`fgt_drive.assert_floor_matches_world`), plus a
check every 15 frames. Saved to `<resume>/int10_audit1_shots/` and viewed.

| shot | where | floor check | what it shows |
|---|---|---|---|
| `redmesa_dirt_far.png` | STREET CUP 2, 1,100 texels before the Narrows | 1,609 tiles OK | the desert road; at this range the dirt ahead is not distinct from the tarmac in the frame (it reads clearly from ~250 texels, next row) — no glitch, no stale floor |
| `redmesa_chevrons.png` | 250 before the Narrows (dist 4320, the dirt's start) | 1,589 OK | yellow chevrons painted on the grey-brown dirt; the tarmac/dirt edge visible ✓ |
| `redmesa_narrows_on_dirt.png` | in the Narrows (surf 7) | 1,485 OK | the chicane on dirt, kerbs, the field in it ✓ |
| `sunsetbay_wide_straight.png`, `…2.png` | PRO TROPHY 1, mid wide straights | 1,603 / 1,591 OK | the 68-wide road, visibly wider than the bends ✓ |
| `sunsetbay_shell_wall.png` | Shell Corner approach | 1,588 OK | kerb and chevrons into the walled corner ✓ |
| `neon_fork.png`, `neon_split_branch.png`, `neon_merge.png` | STREET CUP 1, the Warehouse split (dist 5575 / 6104 / 6680) | 1,627 / 1,545 / 1,549 OK | approach, one branch, the merge; the minimap shows the fork. My fork frame is ~150 texels early (the island's tip is just off-screen; the implementer's `int10_shots/neon_split_fork.png` frames it) |
| `neon_dogleg.png` | the Dog-Leg | 1,503 OK | (an extra) |
| `sakura_lantern_approach / step / out.png` | ROOKIE CUP 3, the Lantern Step | 1,526 / 1,631 / 1,613 OK | the step in, the short straight, the step out, kerbs both sides ✓ |
| `pause_menu.png` | ROOKIE CUP 3, lap 1, paused | 1,516 OK | PAUSE panel: RESUME / RESTART RACE / EXIT TO MENU, cursor on RESUME ✓ |
| `tune_shop.png` | HALCYON C, the tune shop | — | the `0-160 2.10 >1.93` line and `FINAL < STD >` on the showroom floor under the car, clear of the panels and the car ✓ |

Periodic floor checks: RED MESA 90, SUNSET BAY 68, NEON 172 + 151, SAKURA
205 — **0 mismatched**. Nothing teleported.

## 9. Pause menu and debug session: the battery

The suite's checks were re-run green (§2: pause menu 8 passed, debug
sessions 4 passed). They count writes over the first 256 bytes of cartridge
RAM (`tests/test_forge_gt_pause_menu.py:121–123`) or compare bytes
(`test_forge_gt_laptimes.py`, which a same-value write would pass). My spot
check (`<scratch>/probe_battery.py`) counts the emulator's write counter on
**every byte of cartridge RAM (2,048 B)**:

- **A — a normal career** (SAKURA RING, ROOKIE CUP 3): race 500 ticks →
  pause → RESTART RACE → green → 300 ticks → pause → EXIT TO MENU. Bytes
  written: **none**; battery byte-identical; landed on page 4 (EVENTS). ✓
- **B — the debug code** (← ↑ ↓ → ↑ ↓ → ↑ L R; `US_CODE` = 1): buy a car,
  race ROOKIE CUP 1 **to the flag** (2nd), RESULTS (page 5) → EVENTS → HOME,
  then ROOKIE CUP 2: 200 ticks → RESTART → EXIT. Bytes written: **none**;
  battery byte-identical; the profile pages (FILE 6, NAME 7) never seen at
  the frames sampled (the laptimes test samples every frame from the code's
  first press: `len(seen) > 2000`, green). ✓

Decision 6 (debug never writes the battery and skips the profile pages) and
the pause menu's "keeps nothing of an abandoned race" hold.

## 10. Deviations and recommendations

| id | deviation | severity | recommendation |
|---|---|---|---|
| A1-1 | **Dirt cells excluded from the crawl reading** (`tests/fgt_lines_cases.py:553`): 21 % of RED MESA's lap, the Narrows' exit included, can no longer show a crawl. The root is the crawl proxy (no car ahead still counts), which also produces GRAND FINAL's 95 (A1-3). | MEDIUM | **Fix** (tests only): count a crawl tick only with a car in the 8-station window ahead (or while not gaining speed); remove the dirt exclusion; re-run the two swap tests. |
| A1-2 | **Harbour Gate: a grass line beats the best clean line, 264 vs 267** (§6; the suite reads a 275 = 275 tie because its search missed both lines). Breaks decision 1 by 3 ticks. | **HIGH** (binding rule; small gain) | **Fix** (geometry, the record's own next step): wall Harbour Gate at the kerb like Shell Corner; widen the suite's braked grid (k 3–4, 0.78–0.88 of VMAX) so the test can see it; re-run. |
| A1-13 | **PINE RIDGE's S-bend (control points 9–10), not covered by any test: a grass line 236 vs the best clean line found 242** (AEGIR LM at its ceiling, WORLD GP 2; 15 grass ticks at the S's junction). Probable, not proven — the clean search improved 245 → 242 with refinement. Pre-existing (int10 did not touch PINE RIDGE's floor). | **MEDIUM** (HIGH if confirmed) | **Verify then fix**: run the round-4 `no_shortcut` probe there with a fine braked search (k 1–2, lat −24..8, 0.40–0.50 of VMAX from W0+1..3); if it holds, wall or kerb the S's inside. Then screen the other open chords (§6 static list) the same way. |
| A1-3 | Three reds are test construction, not the game: GRAND FINAL crawl 95 (the proxy; car 2 lapped at its own pace), ROOKIE CUP 1 pole contact (all 25 ticks the player's script rear-ending the leader), WORLD GP 1 nailed start (only the plain premise fails; the rocket assertions would pass: +32 / +52). | LOW | **Fix the tests** (§5 remedies); no AI or wall change. |
| A1-4 | Engine-note test red: construction (unsteered on SAKURA, 279/700 frames off the road; ≥ 8-frame bins). Pitch range is intact (977..3412 both builds; 977..3632 steered on int10). | LOW | **Fix the test** (steered straight, pitch-span assertion). The owner may still want to *hear* the saw-tooth; I cannot. |
| A1-5 | Lantern Step `[sparra+2]`: no longer a braking zone for a wall-riding line (493 vs 496; wall-slide gain 10). Within decision 1. `design.md:919–921` still carries int8's "46–52 ticks", "1–3 ticks". | LOW | **Accept** the behaviour; restate the braking-zone assertion over wall-free lines; **fix** design.md's numbers. |
| A1-6 | `CAR_SURF` reports painted run-off and the start line as road (`fgt_race.asm:2177–2185`), so `Runs._drive` and the split test's "every run clean" cannot see a line over paint. On NEON HARBOR the quickest lines through Signal Tower (before the split) cross its painted run-off at waypoints 113–114: 15 ticks (left branch) / 54 ticks (right) quicker than the best paint-free line in my grid (§6); every line with the AEGIR LM at its ceiling touches a wall. | MEDIUM | **Fix** the probes to read the floor file under the car; **owner question**: is NEON HARBOR's painted run-off "run-off" under decision 1, or road (as the design has driven it since round 1)? |
| A1-7 | NORMAL ROOKIE CUP 1 (int7's KEPT field) has PICO 13 t0 three times and a flat tail (0.7 / 0.7 s): partial against decision 5. Carried from int8 with a recorded reason (a varied field drops the stock car to 3rd, decision 3). | LOW | **Defer / owner**: the record already says why; surface it in HANDOFF §4 as an explicit owner trade-off rather than a footnote. |
| A1-8 | HARD stock car 3rd on PRO TROPHY 1 (KEPT field) and winning WORLD GP 2 (phase-2 exception): partial against decision 4 as worded. Not introduced by int10. | LOW | **Defer to the owner** (§5). |
| A1-9 | Rescue-position test accepts 0..5 waypoints back without checking the step-back rule's condition; comment says "one before". | LOW | **Fix** (test): assert each skipped waypoint was ahead of the car along the line, as `fgtr_rescue_now` decides. |
| A1-10 | Player-shove separation (`PUSH_LEAD` / `OFF_BACK`) was not exercised on int10's ROOKIE CUP 2 field (0 off-road ticks): green on its strict path only. | LOW | **Accept**; note in the test that its acceptance path was measured on int8's field. |
| A1-11 | Manual-gears comparison window may shrink to 240 ticks on SAKURA's int8 start. | LOW | **Fix** (test): use `CORNER_EVENT`'s grid as the tuning tests do. |
| A1-12 | PINE RIDGE class overlap 1.8 % < 2 %. | LOW | **Accept / defer** (no target depends on it). |
