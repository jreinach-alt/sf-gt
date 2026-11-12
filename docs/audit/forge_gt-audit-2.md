# forge_gt — audit-2: validation of the remediation of audit-1

Independent validation of [`forge_gt-remediation-1.md`](forge_gt-remediation-1.md)
against the 29 findings of [`forge_gt-audit-1.md`](forge_gt-audit-1.md), plus
the three owner-feedback changes made after audit-1. I did not write the
code, the first audit or the remediation. No code was changed and nothing
was fixed: defects are documented here.

**Aggregate verdict: REGRESSION** — 27 of the 29 findings are closed or
honestly accepted, one is incomplete (7), and the fix for finding 9
introduced a new way to end a career for good (new finding N1, HIGH).
Section 10 has the reasoning; section 9 lists fourteen new findings.

---

## 1. What was audited

| | |
|---|---|
| tree | `~/SuperForge/.claude/worktrees/showcase-build`, branch `claude/forge-gt`, **uncommitted** (11 kit files modified, the whole game untracked) |
| ROM | `build/forge_gt.sfc`, 4,194,304 B, md5 **`c394fe6fecb34fd20350367c7386487b`** — recorded at the start, `make forge_gt` a no-op on it, and the md5 the tree rebuilds to after the falsification plants were restored (section 5) |
| date | 2026-11-12 |
| emulator | Mesen2 lockstep core through `vendor/machine.py` / `tests/fgt_drive.py` (`Session`, `Career`) |
| tree integrity | 658 source files md5'd before anything ran and again at the end (`scratchpad/audit2/manifest_before.md5`, `manifest_final.md5`): identical. `git status --short` and `git diff --stat` identical apart from this report and `docs/fgt/dx_paper_cuts_audit2.md` |

Commands run (all from the worktree, `PATH` as the brief gives it; each
emulator process had its own `SF_MESEN_HOME`):

```
python3 -m pytest tests/<module> -q -p no:cacheprovider        # 12 modules, one at a time per lane, three lanes
make width-check | tick-check | time-check | cleanroom | register | rail-registered
make microzero racer ; md5sum build/microzero.sfc build/racer.sfc
python3 <audit-1 script>            # results_oam, start_uturn, verify_misc ×6, surf6_emu, rank_start, rank_check ×2, floor_pal
python3 scratchpad/audit2/*.py      # my own: tours, witnesses, stress and claims scripts (named where used)
touch game/forge_gt/main.asm; make forge_gt FGT_DEFS="-D FGT_PROFILE"    # the profiling build, then rebuilt plainly
bash scratchpad/audit2/falsify.sh P1 … P7                                 # plants, last
```

Scratch files: `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit2/`
(`a1/` holds the copies of audit-1's scripts as I ran them, `shots/` the pictures).

Not done, and not inferred: real hardware; `make bare-check` (the tree is
dirty by construction); listening to anything; re-rendering any art in
Blender; rebuilding the audio export (section 8c).

---

## 2. Test re-run

Every forge_gt module, run by me on the frozen ROM. Summary lines verbatim.
(Durations are longer than the implementer's: I ran three lanes and my own
emulator sessions beside them.)

| module | pytest summary line |
|---|---|
| `tests/test_forge_gt_frontend.py` | `======================== 22 passed in 173.38s (0:02:53) ========================` |
| `tests/test_forge_gt_race_view.py` | `======================== 24 passed in 617.75s (0:10:17) ========================` |
| `tests/test_forge_gt_tuning.py` | `======================== 16 passed in 520.33s (0:08:40) ========================` |
| `tests/test_forge_gt_race_rules.py` | `======================= 16 passed in 1215.92s (0:20:15) ========================` |
| `tests/test_forge_gt_audio.py` | `========================= 4 passed in 70.46s (0:01:10) =========================` |
| `tests/test_forge_gt_region.py` | `============================== 6 passed in 49.15s ==============================` |
| `tests/test_fgt_tools.py` | `============================== 11 passed in 2.96s ==============================` |
| `tests/test_fgt_cars_convert.py` | `============================= 16 passed in 14.33s ==============================` |
| `tests/test_fgt_sky_convert.py` | `============================= 30 passed in 13.65s ==============================` |
| `tests/test_fgt_ui_convert.py` | `============================== 20 passed in 8.38s ==============================` |
| `tests/test_fgt_show_convert.py` | `============================= 60 passed in 26.69s ==============================` |
| `tests/test_fgt_tracks.py` | `============================= 44 passed in 51.69s ==============================` |

Totals: frontend 22, race_view 24, tuning 16, race_rules 16, audio 4,
region 6, tools + converters 181 (11 + 16 + 30 + 20 + 60 + 44) — the implementer's counts. No failure, no
skip, no "collected 0 items".

Gates (each exit 0):

```
make width-check      width_lint: 0 finding(s) across 287 file(s)
make tick-check       tick_lint: 0 NEW finding(s) across 906 file(s); 352 held by the baseline
make time-check       no_wallclock: 0 NEW finding(s) across 329 file(s); 0 grandfathered by the baseline
make cleanroom        cleanroom: swept 1441 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
                      cleanroom: clean (name tripwire only — NOT a completeness guarantee)
make register         register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction
make rail-registered  rail-registered OK: 43 rail(s) under game/ present at all 10 sites (…)
```

`make cleanroom` was re-run after this report and the paper-cut file were
written: exit 0, `swept 1443 text files … clean`.

Pinned kit ROMs:

```
make microzero racer        (after `touch game/microzero/main.asm game/racer/main.asm`, so both were re-assembled and re-linked from the tree as it stands)
008b19045c002c1026f87696e9350472  build/microzero.sfc
c6021c66b674d3a88c89db16f4708c26  build/racer.sfc
```

---

## 3. Per-finding verdict

Method for the HIGH and MEDIUM findings: audit-1's own script re-run on the
new ROM (copies in `scratchpad/audit2/a1/`, unedited unless said), then the
current code read at the place the fix lives, then the cited test read, and
for five of them (2, 3, 4, 6, 16) the test falsified (section 5). There is no remediation
*diff* to read: the game is untracked (paper cut 1). None of audit-1's
scripts needed editing. Two I did not re-run — `witness.py` and
`sliver_shot.py` (finding 14) — because the OAM layout they index changed on
purpose; `tour_race2.py pack` is my replacement and counts every frame.

| # | sev | remediation says | verdict | evidence |
|---|---|---|---|---|
| 1 | HIGH | fixed | **REMEDIATION VERIFIED** | `a1/results_oam.py`, unedited: sprites on the picture — RESULTS 0, RESULTS + 300 frames 0, EVENTS 0, HOME / GARAGE / DEALER 2 (the turntable's own pair, OAM 0 and 1); audit-1 had 28 on every one. Same in my unpoked whole race (`tour_race2.py results`: RESULTS 0, EVENTS 0). `scenes/race.asm:146-150` `exit` calls `oam_park_all`. `check_race` asserts it (`test_forge_gt_race_rules.py:181-183`) and `:203`, `:211` for the pages after. |
| 2 | HIGH | fixed | **REMEDIATION VERIFIED** | `a1/start_uturn.py`, unedited: on all six circuits every rival is 300 texels up the road in 166–217 frames (audit-1: 464–607 for the front row). Sharper, my `misc2.py start`: in the first three seconds from the green no rival is more than 7° off the grid's heading, none moves backward at all (0 texels), all make 213–346 texels. `fgt_race.asm:419-424` seeds every car with the line's last waypoint. Test falsified (P1). |
| 3 | HIGH | fixed | **REMEDIATION VERIFIED** | `a1/verify_misc.py early_start`, unedited: START at frames 5, 8, … 86 → 0 pixels differ from the frame-90 reference on every one (audit-1: 4,092 pixels for 5…80). `main.asm:51-62` `fgt_nmi` sets D = 0 round `sm_nmi_core` and restores it; width-free by construction (phd / pea / pld / phk / php), balanced, and the kit's core is untouched. The test walks frames 6, 20, 45, 70 pixel-for-pixel. Falsified (P7): without the stub's D = 0 the test is red. |
| 4 | HIGH | fixed | **REMEDIATION VERIFIED** | Pictures of the fade-in on the circuits whose grids do not face north (`shots/sheet_fade_e1.png` 90°, `sheet_fade_e3.png` 270°, also e4, e5): from the first lit frame the road runs up the screen, all six cars and the whole HUD are there, and the last faded frame is the first full frame, dimmer. The four or five frames after the scene change are black (the scene's enter is still running under the blank), not stale. Second race of a session the same (`shots/sheet_results2.png`). `scenes/race.asm:87-91` (the pose), `:105-127` (the priming loop and the text flush). Falsified (P6). |
| 5 | HIGH | fixed (docs) | **REMEDIATION VERIFIED** | `make cleanroom` exit 0, 1,441 files swept (the sweep uses `find`, so the untracked game is in it). |
| 6 | MEDIUM | fixed | **REMEDIATION VERIFIED** | `a1/surf6_emu.py`, unedited: twelve ticks of throttle from rest give 57 on surface 0 and **57** on surface 6 (audit-1: 28), 28 on grass; `CF_SURF` reads 0 on a code-6 tile. `fgt_race.asm:1215-1217` folds codes above WALL to ROAD; `forge_gt.inc:103-106` names them. The Python mirror no longer needs the rule (the fold is upstream of it). Falsified (P5). |
| 7 | MEDIUM | fixed, residual stated | **REMEDIATION INCOMPLETE** | What audit-1 measured is gone: `a1/rank_start.py` — parked last, the badge reads 6 throughout (was 4TH); `a1/rank_check.py` on events 0 and 3 — 0 of 3,784 frames where badge and an independent arc-length order differ by more than the cars within 45 texels explain (was 17 on one circuit). **But in a pack the badge now oscillates.** `badge_flicker.py`, the scripted podium race: `US_PLACE` changes 456 times in 6,259 race frames, 271 of them reversed within 12 frames, 58 by two places in one frame; in the worst second it runs 5-3-3-4-5-5 on a six-tick cycle (the "one car measured a tick" round robin) for 34 changes, and because every change blanks the badge while its patch uploads, **the badge is off the picture on 456 frames (7.3 % of the race)** — about half the frames of that second. `shots/sheet_pack.png` rows 2–3 show 3RD, blank, 5TH, 3RD, blank, 5TH over 0.17 s. The design record's "can lag a pass by about six ticks" does not describe this, and the new test cannot see it: it accepts any place between `lo` and `hi` when rivals are within 40 texels and returns early when the badge is not shown (`test_forge_gt_race_view.py:416-417`). New finding N3. |
| 8 | MEDIUM | fixed | **REMEDIATION VERIFIED** | `a1/verify_misc.py shop_nocar`, unedited: no item in the fitted colour with the RAM as found, and none after writing `FF FF FF` over the bytes the old code read (audit-1: three, then all seven). The uninitialised-read walk now visits TUNE SHOP, GARAGE, DEALER before a car is owned (`test_forge_gt_frontend.py:140-143`) and passes; the design record calls it a path test (§5). |
| 9 | MEDIUM | fixed | **REMEDIATION INTRODUCED REGRESSION** | The finding itself is closed: a full garage says GARAGE FULL, Y sells, the dealer sells into the freed slot (`test_the_garage_fills…` passes; `menu.asm:976-1041`). **But selling can now strand a career for good**, which the old game could not do. Pad only, no pokes (`softlock.py`): new career 12,000 → buy PICO 13 (5,500 left) → SPORT TYRES, SPORT SPRINGS (2,200 left) → GARAGE, Y: sold for 3,900 → **6,100 credits, no car, the cheapest car costs 6,500**. RACE is refused, the dealer says NOT ENOUGH CR, there is nothing else to earn from, and it is on the battery (`battery == career: True`). Y sells at once, with no confirmation, and the parts go with the car unrefunded (N14). Design §3 says "The garage cannot lock a career … Even the only car can be sold: the dealer is still open" — false. `test_selling_the_only_car_leaves_a_career_that_still_works` sells with 5,500 in hand, so it re-buys. New finding N1. |
| 10 | MEDIUM | fixed | **REMEDIATION VERIFIED** | `a1/verify_misc.py pitlane`, unedited: after 568 ticks up GRAND CIRCUIT's pit lane the race has the car at waypoint 16, lap 1, badge 1 (audit-1: frozen at 275, lap 0, badge 6); 15 s later waypoint 40 against a geometric 39. `fgt_race.asm:1247-1257`, `:1333-1342`. I also checked the widened look-ahead does not make cutting pay: over the six circuits the best wall-free straight line between a waypoint and one up to 24 further on saves at most 59 texels of ~1,000, across grass (path and world files, not driven). No banner was added — stated. |
| 11 | MEDIUM | fixed | **REMEDIATION VERIFIED** (the gap) — and one statement about it is **false** | The destination test exists and is right: `test_floor_palette_and_tiles_reach_the_ppu`, six circuits, CGRAM 48..127 and the Mode 7 tile bytes in VRAM against the converter's files (`test_forge_gt_race_view.py:202-217`). That closes the gap audit-1's plant P2b went through. But the remediation report and design §6 both say the composited floor model "takes its palette from the file": it does not — `test_forge_gt_race_view.py:174` is still `cg = s.cgram()` and `:181` indexes it. Harmless to coverage now, wrong as a statement (new finding N6). |
| 12 | MEDIUM | fixed | **REMEDIATION VERIFIED** | `test_the_floor_under_the_players_car_is_the_ground_the_car_stands_on` (`:220-243`): the floor texel the camera model puts at (128, CAR_LINE) against the car's world position, on the grid and at four stops, ±1.5 texels. The origin 18.7 texels off (audit-1's P2c) is twelve times the tolerance. Read, passes; not falsified by me. |
| 13 | MEDIUM | fixed | **REMEDIATION VERIFIED** | `test_each_rival_is_drawn_from_the_angle_it_is_seen_at` (`:246-290`): slot frame (angle, flip) against heading − camera heading − bearing, to one of 64 steps, over 300+ views with both flips required. Read, passes; not falsified by me. |
| 14 | MEDIUM | fixed in part, limit stated | **ACCEPTED-AS-STATED** | Effects are four sprites at OAM 24..27, cars at 28 (symbol map; `fgt_fx/feature.toml`). My witness on EVERY frame of the scripted podium race, no screenshots (`tour_race2.py pack`): 7 of 6,821 frames over 34 slivers, never more than 38, always picture row 168 (rows 168–170 in the disturbed run below) (design: "9 of 6,794 … 38" — same order; the counting conventions differ by a line, paper cut 3). On each of those lines the PPU's rule drops four slivers of OAM 28 — the top-left sprite of the player's own car — and **those four tiles hold 0 opaque pixels on that line**: nothing visible is lost. The rate is a property of that one race, not of the game: the same race with twelve coasting frames in it had 70 such frames (1.03 %), still 0 opaque pixels lost. Design §2.4 and §8 say what is true. See section 6 for the assertion. |
| 15 | MEDIUM | fixed | **REMEDIATION VERIFIED** | EVENTS page reads ROOKIE CUP 1–3, STREET CUP 1–3, PRO TROPHY 1 … (`shots/sheet_rooms_m0.png`); `gen_game_data.py`: `START_CREDITS = 12000`, new career shows 12000. Residue: the old cup name survives in three places in a test file (docstring, an assertion message, a comment — `test_forge_gt_race_rules.py:190, :194, :222`); new finding N12. I cannot confirm audit-1's recollection either; the names were changed regardless. |
| 16 | LOW | fixed | **REMEDIATION VERIFIED** | `a1/verify_misc.py by`, unedited: throttle + brake for 400 ticks from the green — the car never moves and is never rescued (audit-1: moved 22 texels forward every 90 ticks). "Can only lose ground": `misc2.py ground` — SELECT on the grid loses 26 texels on every circuit; 90 rescues at speed over the six circuits (15 a circuit) each LOSE at least 12.7 texels along the line, measured against an arc length of my own and not the race's waypoint. One stated bound: the rescue steps back at most six waypoints (`FGT_RESCUE_BACK`), so a car that has driven further *backward* than that is carried forward to within six waypoints of where the race last saw it (1,141 texels in my run) — forward of where it stands, never forward of its own progress. Falsified (P2). |
| 17 | LOW | fixed | **REMEDIATION VERIFIED** | `misc2.py clock`: poked to 9'59"50 and left to run, the HUD reads 9'59"51 … 9'59"98 and holds; RESULTS prints `TIME 9'59"98`. (Audit-1's script pokes minutes = 10, a state the fixed clock cannot reach, and still prints `:` — paper cut 6.) `fgt_race.asm:1649-1658`. |
| 18 | LOW | fixed, residual accepted | **REMEDIATION VERIFIED** | `test_menu_text_stays_inside_its_panels` walks every item of every page; my text dumps (`shots/menu2_text.log`) and pictures show nothing over a border. Residual as stated: the detail rows touch (`A: USE` / `Y: SELL`, visible in `sheet_rooms_m0.png`). |
| 19 | LOW | fixed | **REMEDIATION VERIFIED** | `a1/verify_misc.py pause`: one colour pair over 40 paused frames (audit-1: two). The assertion is in `test_pause_freezes_cars_and_clock_and_resumes` (`test_forge_gt_race_rules.py:499-504`), not in the test the report names. |
| 20 | LOW | fixed | **REMEDIATION VERIFIED** | B on RESULTS: the page stays (`tour_race2.py results`: "after B: page RESULTS"); `menu.asm:1910` `mp_back` has 255 for RESULTS. A makes the music change — as a hard cut (N5). |
| 21 | LOW | fixed | **REMEDIATION VERIFIED** | `fgt_screen.asm:87-97` sends `fgsc_len[id]`; `main.asm:231-233` builds it from the four `ES_R_FGT_UI_*_CHR_SIZE` claims. (The build-time assert at `fgt_screen.asm:37` still names only two of the four blobs.) |
| 22 | LOW | fixed, with 4 | **REMEDIATION VERIFIED** | `menu.asm:80-82`, `race.asm:124-126`: the whole text surface is flushed under the blank at enter. No stale cell in any fade picture I took. |
| 23 | LOW | fixed (docs) | **REMEDIATION VERIFIED** for what it names | `docs/capability_envelope.md:24-26` counts 41 and names the one 4 MB image. Design §5, §6, §8 were rewritten — and carry new inaccuracies of their own (N1, N2, N5, N6, N7). The audio module's docstring now lists what it tests. |
| 24 | LOW | fixed / accepted | **REMEDIATION VERIFIED** / **ACCEPTED-AS-STATED** | `garage_ok` saves (`menu.asm:949-974`), asserted against the battery (`test_forge_gt_frontend.py:325-327`). One save copy: design §3 and §8 say so. |
| 25 | LOW | measured | **REMEDIATION VERIFIED** | Re-measured on a profiling build (md5 `dd7fd1d9…`; the shipping ROM rebuilt to `c394fe6f…` afterwards), my own driver (`profile_vblank.py`; the report names no script — paper cut 4). The scanline at the NMI hook's exit, NTSC, 2,400 frames each: events 0, 3, 5 with a rescue every 400 → latest **253**; with a rescue every ~40 (50–59 rescues) → 246; throttle held into the barrier (the costliest main-loop frame I found) → 252. PAL, four runs → 254 of a VBlank that runs to 311. NTSC VBlank is 225..261: seven lines clear, plus under a line for the core's HDMA re-arm after the hook. The three frames at each scene start read an unwritten stamp (the enter routine is still running with the NMI masked) and are excluded. The design's "ends by line 254" holds. |
| 26 | LOW | deferred | **ACCEPTED-AS-STATED** | Design §8 says it is not reproduced and names the rescue as the backstop. True as far as I saw: the rescue does free a car held at a barrier (`fgt_race.asm:1360-1389`; test `…pinned_against_a_barrier…`). |
| 27 | LOW | fixed | **REMEDIATION VERIFIED** | `tests/fgt_region_probe.py:50-53` keeps the grid. My own run of the probe: NTSC busiest frame 242 of 262, PAL 295 of 312, 0 dropped on both — the design's numbers exactly. `scenes/race.asm:166-177` and `fgt_race.asm:592-595, :618-621, :1698-1701` are the first-tick saving. |
| 28 | LOW | deferred, in part | **ACCEPTED-AS-STATED** | Design §6 "Not covered" lists what is still absent. Honest. |
| 29 | LOW | accepted | **ACCEPTED-AS-STATED** | Design §8 lists the minimap and the stacking rivals; the HUD is no longer blank in the fade (fixed with 4). The arrow over the moon is not listed; it is polish. |

Tally: 23 verified (11 with a false sentence beside it), 4 accepted-as-stated
(14, 26, 28, 29 — and the second half of 24), 1 incomplete (7), 1 regression
(9).

---

## 4. Independent observation

Driven through `tests/fgt_drive.py` `Session` / `tools/fgt/play.py` `Career`;
every picture below was taken by me from the frozen ROM and looked at.

**Title** (`shots/t_title.png`). Logo, a red car in three-quarter view, PRESS
START. Nothing wrong.

**HOME, GARAGE, DEALER, TUNE SHOP — the turntable** (`shots/sheet_dealer_m0.png`
… `_m7.png`: eight rotation steps a model in the dealer; `sheet_rooms_m0.png` …
`_m7.png`: HOME, GARAGE ×2, TUNE SHOP ×5, EVENTS for each model). The cars
are drawn from just above the floor, side-on when broadside and nose-on or
tail-on at the quarter turns — the same view as the room. They stand on the
turntable's deck in the showroom and on the floor of the lift bay in the
shop, and turn about a fixed point; nothing hops. **Nothing overhangs.**
Measured rather than judged (`tour_menu2.py`, `D.show_opaque_box` on every
frame of a whole 256-frame turn, all eight models, in HOME, GARAGE, DEALER
and TUNE SHOP): the car's opaque pixels stay inside x 40..99, y 119..147 on
every one of the 32 model-and-room turns. The list panel starts at x = 112
and the detail panel at y = 168: 12 px clear on the right, 20 below. The
owner's complaint is gone, for every car, in both rooms.

Two things I would tell the owner. All eight cars have the **same** extent
(x 40..99 exactly): the models share one footprint, so the "smallest car and
the longest" of the test's docstring are the same length on the turntable —
a 78 HP hatchback and the 560 HP prototype are as long as each other. And
the car is small on its deck (design §8 says so: 0.59 of the room's scale).
In the shop the engine draws the car at the showroom's ground point (70,
143), not the artist's shop point (71, 147); the artist's note 4 allows
exactly that and it looks right.

**EVENTS** (`sheet_rooms_m0.png`, last frame). ROOKIE CUP … PRO TROPHY, the
circuit name, laps, best, purse; locked events dim. No turntable (another
backdrop). Fine.

**Race start on a grid that does not face north** (`sheet_fade_e1.png`,
`sheet_fade_e3.png`: fade levels 2, 5, 8 brightened, then the first full
frame). Described under finding 4. Correct.

**Mid-race in a pack** (`shots/sheet_pack.png`). The five rivals overlap one
another and the player's car in a heap two car lengths ahead — accepted
polish (29). The place badge is the thing that looks wrong: consecutive
pictures 0.03 s apart read 3RD, nothing, 5TH, 3RD, nothing, 5TH (finding 7 /
N3). The road, sky, kerbs and HUD are otherwise right; no missing piece of a
car on the over-limit frames (measured: 0 opaque pixels dropped).

**SELECT rescue** (`shots/sheet_rescue.png`). At 198 km/h in the pack: the car
is back on the line at rest 39 texels behind, facing along the road, the
pack driving away; the floor is right on the very next frame (0 stale
visible tiles of ~1,500 from the first frame on). After driving nine seconds
against the lap and pressing SELECT: the car is carried 1,141 texels to
within six waypoints of where the race last had it, and **the floor is a
wrong picture for about a second** — a band of sea and sunset across the
road two frames after, the road assembling from the far side by frame 30,
correct at frame 60. Counted: between 649 and 875 of ~1,500 visible tiles stale on
each of the first 47 frames, falling to none at frame 60. Design §8 states the bound (N / 2
frames: 71 here) and it holds; its words "tiles at the far edge of the view"
undersell what a long rescue looks like (N10).

**RESULTS and after** (`shots/sheet_results2.png`). RESULTS: backdrop, CONTINUE,
YOU FINISHED 1ST, PRIZE 1500, TIME 1'44"31, NEXT EVENT UNLOCKED — no sprite.
B does nothing. EVENTS: no sprite. HOME: the turntable's car only. TUNE
SHOP: the car in the bay only. The second race of the session fades in on
its grid like the first.

Pictures: `scratchpad/audit2/shots/` — `t_title.png`, `t_home_nocar.png`,
`sheet_dealer_m0..7.png`, `sheet_rooms_m0..7.png`, `sheet_fade_e1|e3|e4|e5.png`,
`sheet_pack.png`, `sheet_rescue.png`, `sheet_results2.png`,
`softlock_garage.png`, `softlock_dealer.png`; and `scratchpad/audit2/a1/shots/`
— `fadein_01..12.png`, `results_a.png`, `results_then_*.png`.

---

## 5. Falsification

Each plant is one changed line (`scratchpad/audit2/falsify_plant.py`,
an exact single-match replacement), applied by `falsify.sh`: save the file,
plant, `make forge_gt`, run the one test, copy the saved file back, `cmp`,
rebuild, md5. Done last, one at a time, nothing else running.

| plant | the one line | test | result |
|---|---|---|---|
| **P1** finding 2 | `fgt_race.asm:423` `dec a` → `sbc #5` (every car seeded six waypoints behind the line again) | `test_no_rival_turns_round_at_the_start` | **RED** — `track 0: a rival pointed 180 degrees off the line: [128, 128, 128, 128, 128]` |
| **P2** finding 16 | `fgt_race.asm:1437` `bpl @here` → `bra @here` (the rescue no longer steps back to a waypoint that is not ahead) | `test_select_puts_the_car_back_on_the_line_and_never_gains_ground` | **RED** — `on the grid: the rescue carried the car 70.0 texels FORWARD along the line` |
| **P3** owner feedback 1 | `fgt_show.asm:234` the car's y `… - 1` → `… - 1 + 20` (it hangs over the detail panel again) | `test_the_turntable_turns_through_every_stored_angle_inside_its_frame` | **RED** — `the car's pixels cover x 40..99, y 139..167: over a panel` |
| **P4** owner feedback 2 | `main.asm:429` the fade's volume row → sixteen 255s (the music no longer follows the screen down) | `test_the_music_fades_out_with_the_screen_and_is_never_cut` | **RED** — `the scene changed with the music at 190 of 190` |
| **P5** finding 6 | `fgt_race.asm:1215` `cmp #(SURF_WALL + 1)` → `cmp #255` (codes 5 and 6 no longer folded to road) | `test_the_start_line_and_painted_run_off_drive_as_road` | **RED** — `event 3: surface 5 gave 26 where road gave 52` |
| **P6** finding 4 | `scenes/race.asm:88` `jsr fgtr_camera` → `lda z:FGT_POSE_HAVE` (the pose is not asked for again after the perspective is armed) | `test_the_race_fades_in_on_the_grid_it_will_start_from` | **RED** — `event 0: the faded picture is not the picture it fades in to (0.801)` |
| **P7** finding 3 | `main.asm:53` `pea 0` → `phd` (the NMI stub leaves the interrupted code's direct page in place) | `test_start_pressed_while_the_title_song_loads_gives_the_same_menu` | **RED** — `START at frame 6: 4082 pixels differ from a late START` (audit-1 measured 4,092: the same fault) |

Seven plants, seven reds, each for the reason the test's name gives. After
every plant the file was copied back and `cmp`'d identical, and the rebuilt
ROM returned to `c394fe6fecb34fd20350367c7386487b` (`falsify_all.out`). At the
end: the 658-file md5 manifest is identical to the one taken before anything
ran, `git diff --stat` is identical, `git status --short` differs only by
this report, and `make forge_gt` is a no-op on `c394fe6f…`.

The sixth suggested test, `test_past_34_slivers_a_line_the_ppu_drops_the_lowest_numbered_sprite`,
I did not falsify because no fault in the game can fail it: it writes its
own sprites into the OAM shadow on the menu and photographs what the PPU
does with them. It is a measurement of the hardware model, and a sound one;
it is not a test of the game (section 6, N9).

Not falsified, read only: the tests for findings 1, 8, 10, 12, 13, 17.
Audit-1's plants P2b, P2c and P4 are the natural ones for 11, 12 and 13; I
did not re-run them.

---

## 6. Test-surface check of the new tests

Read against three questions: does it assert on the output it names; against
something the engine did not compute; across the state cycle its name claims.

**Sound** (output read, independent expectation, cycle as named):
`test_start_pressed_while_the_title_song_loads…` (screenshot pixels and the
VRAM text of four early STARTs against a late one), `test_the_tune_shop_without_a_car…`
(VRAM palette fields; scrolls the list), `test_the_garage_fills_says_so_sells…`
(VRAM text, work RAM against the catalogue, battery bytes),
`test_save_reports_on_its_own_line`, `test_menu_text_stays_inside_its_panels`
(every glyph of every page), `test_floor_palette_and_tiles_reach_the_ppu`
(CGRAM and VRAM against files, six circuits),
`test_the_floor_under_the_players_car…`, `test_each_rival_is_drawn_from_the_angle…`,
`test_the_race_fades_in_on_the_grid…` (OAM, VRAM text, VRAM map, and the
dim picture correlated with the full one — events 0 and 3),
`test_the_start_line_and_painted_run_off_drive_as_road` (outcome against the
art bible's rule, not the mirror), `test_holding_the_brake_is_not_being_stuck`,
`test_select_puts_the_car_back…` and `…pinned_against_a_barrier…` (position
against the path file with an independent "is it ahead" projection),
`test_the_race_clock_holds…` (VRAM text for 200 frames),
`test_a_car_that_cuts_the_line…`, `test_no_rival_turns_round_at_the_start`
(state, not picture — but the state is the feature, and the picture has its
own test), the region probe with the grid kept.

**Narrower than the name, indirect, or unable to see what it names:**

| test | file:line | what is wrong |
|---|---|---|
| `test_selling_the_only_car_leaves_a_career_that_still_works` | `test_forge_gt_frontend.py:352-365` | Sells with 5,500 credits in hand, the one case where the career does still work. With under 2,600 in hand it does not (N1). The name is a claim the game does not keep. |
| `test_the_badge_is_the_running_order_measured_along_the_circuit` | `test_forge_gt_race_view.py:381-400, :412-417` | (a) `along()` starts from the engine's own `LAP` and `WP` for each car and only refines within five segments, so it is not the independent order the docstring describes (audit-1's `rank_check.py` is; I ran that too and it agrees). (b) Within 40 texels any place from `lo` to `hi` passes, and a frame with no badge returns early — so a badge cycling 5-3-4-5 and blank half the time in a pack passes (N3). |
| `test_tyres_raise_cornering_grip_and_suspension_quickens_the_nose` | `test_forge_gt_tuning.py:283-290` | The rewritten tolerance is ±20 % of the grip limit. One grip level is 6–7 % (`CAT.a_lat`: 0.0344, **0.0366**, 0.0388, 0.0410 …), so "the path pulled the tyres' own limit" holds for anything from three levels under to three over. Measured (`misc2.py corner`): stock slides at 0.0394, +7.8 % — already a level out. Worse, the last assertion says "suspension changed the tyres' grip" must not happen, against the *stock* limit: the suspension parts DO add two grip levels in the catalogue (`PARTS[12]`, `[13]`: grip +1 each), the car measures 0.0416 (+13.7 % of the stock limit), and it passes. The docstring's "the path is still the tyres'" is not what the game does. What the test still tests: the relative claims (slicks pull ≥ 15 % harder, carry more speed, slide less; suspension leads the nose ≥ 15 % more). The absolute ones are decoration. The tick-for-tick mirror covers exactness elsewhere. (N8) |
| `test_past_34_slivers_a_line_the_ppu_drops_the_lowest_numbered_sprite` | `test_forge_gt_race_rules.py:749-777` | An honest name and an honest observation — of the emulated PPU. It pokes the OAM shadow on the menu; nothing in the game's code can make it fail. It supports the design's reasoning; it does not test that the effects ARE in front of the cars. No test asserts `ES_O_FGT_FX_OAM < ES_O_FGT_CAR_OAM`; if the manifest's `at = 24` moved behind the cars, everything would stay green. (N9) |
| `check_race`, the sliver assertion | `test_forge_gt_race_rules.py:148-156` | See below. |
| `test_the_music_fades_out_with_the_screen_and_is_never_cut` | `test_forge_gt_audio.py:147-201` | Reads the DSP's voice volumes — the right output. Walks title → menu and menu → race only. "Never cut" is asserted as "stopped at or under a third of the level" for menu → race; and the transitions where a song IS cut (the flag; CONTINUE on RESULTS) and where the music dips for no scene change (every page that reloads its backdrop) are not walked (N4, N5). It also only checks the next song "came up" (> 100, > 60), not that it came back to full. |
| `test_the_turntable_turns_through_every_stored_angle_inside_its_frame` | `test_forge_gt_frontend.py:243-275` | Strong where it looks (33 frames against the artist's strips, both mirrors, the opaque box against the panels) — on the GARAGE page only, for models 0 and 6. DEALER and the TUNE SHOP's other backdrop are not walked. A frame whose slot does not match the strip is skipped silently (`:267-268`), so a slot torn on some frames would pass if each angle is intact once. My measurement covers all eight models in all four pages. |
| `test_the_floor_band_of_the_screenshot…` | `test_forge_gt_race_view.py:174, :181` | Unchanged since audit-1 in the one respect the report says changed: colours still come from CGRAM (N6). |
| `test_no_uninitialised_memory_is_read_on_this_walk…` | `test_forge_gt_frontend.py:131-153` | Honest name now ("on this walk"). Still one path: no RESULTS page, no selling, no second race. |

**Is the sliver assertion an honest statement of design §2.4, or a bar
lowered until it passed?** Both, and the record says which. It was "never
over 34"; the fix was partial; it now asserts "over 34 on at most 1 % of the
frames sampled (every fourth), and never over 42". Design §2.4 states exactly
that sentence, and states the measurement behind it (38, on 9 frames). So the
test asserts what the record claims — honest. Three things to know about it:
(1) the measured race sits at about 0.1 % (my every-frame count: 7 of 6,821),
so the bar is ten times the observation, and a race disturbed by twelve
frames reached 1.03 % — the bar would not survive a different scripted race;
(2) "never by more than one car's width" (42) is likewise an allowance, not
a measurement — 38 is the most seen; (3) it bounds a COUNT. What matters to a
player is whether the dropped slivers held pixels, and no test asks. I asked:
0 opaque pixels on every over-limit line in two races. A test that computed
that (the PPU's drop order is already demonstrated by the test beside it)
would turn the allowance into a guarantee.

**Is `rivals_away` now a sound aid?** Yes. It moves each rival half a world
in x and zeroes its speed and its pace (`AISPD`). With pace 0 the rival's
target speed is 0, so `fgtr_ai` never sets `CTL_GAS` (`fgt_race.asm:873-893`:
at speed 0 against target 0 it sets neither pedal); a car not on the throttle
is never counted as stuck (`:1375-1378`), and a car under one texel a tick is
never counted as lost (`:1334-1336`). Nothing can bring them back. They are
half a world from a car that tests drive for at most a few hundred texels.
The tuning module uses it (`test_forge_gt_tuning.py:74`).

---

## 7. Claims check

| claim (design.md) | verdict | how |
|---|---|---|
| §5 busiest frame NTSC, full grid: 242 of 262 (92 %) | **verified for the scenario; not the worst case** | My run of `tests/fgt_region_probe.py`: `worst_lines` 242. But holding the throttle from the lights on SUNSET BAY (no pokes, full grid, `region_ticks.py 0 b`): the car runs wide, is held against a barrier and rescued at tick 795, and **that frame costs 252 of 262 lines (96.2 %)** — over the 95 % the tests assert for their own scenario, 10 lines spare. Repeated with the rescue moved a tick at a time (`pinned_load.py`): 252, 248, 250, 238, 239. No frame was dropped. (N2) |
| §5 busiest frame PAL, two-tick, full grid: 295 of 312 (94.6 %) | **verified for the scenario; not the worst case** | Probe under `SF_REGION=pal`: 295. The same pinned rescue, landing on a two-tick frame: **297 of 312 (95.2 %)** (`pinned_load.py`, stuck counter nudged three ticks — a timing aid, since in the un-nudged run the rescue falls on a one-tick frame and costs 247). A SELECT rescue in the pack on a two-tick frame: 287 (`rescue_load.py`, event 3). No frame dropped. (N2) |
| §5 zero dropped frames, whole race NTSC | **verified** | My witness, every frame of the scripted podium race, no screenshots: 0 dropped in 6,821; busiest 230 lines. |
| §5 PAL: zero dropped, 7 s from the start | **verified**, and further | Probe: 0. Also 0 in 6 × 1,435 PAL frames of held-pad racing (three circuits, two pads) and 3 × 3,600 PAL frames with a rescue every ~40; and on NTSC 0 in 6 × 1,718 and 3 × 3,600. |
| §5 "the race's VBlank work ends by line 254" (profiling build) | **verified** | Finding 25's row in section 3: latest hook-exit scanline 253 on NTSC over 6 × 2,400 frames (rescues every 400, every ~40, and the pinned-car case), 254 on PAL. |
| §2.4 / §5 / §8 slivers: over 34 on 9 of 6,794 frames, 38; "0.13 %" | **verified to the order** | 7 of 6,821, 38, all on picture row 168 (my count is every frame, with the PPU's y + 1 rule; theirs is the test's, which differs by a convention). 0.10 %. It is one race's figure (see section 6). "Effects are dropped first by construction; then the top rows of the nearest car": on these frames no effect sprite was on the line; what was dropped was the top of the player's car, empty. True. |
| §3 / code: "a rescue can only lose ground" | **verified**, with the stated bound | 96 rescues measured against an independent arc length: all lose ground. Beyond six waypoints backward a rescue moves the car forward to its own progress (stated in the code and the constant; §8 does not mention it). |
| §8 stale tiles after a rescue: N tiles → up to N / 2 frames | **verified as a bound; the wording understates** | 39-texel rescue: 0 stale tiles at any frame. 1,141-texel rescue (143 tiles): last stale tile at frame 59, bound 71. But for 47 frames about half the visible floor is wrong — not "tiles at the far edge". The quoted "7 of 1,624 … eleven frames after a 335-texel rescue" I did not reproduce (no 335-texel case constructed): not verified. |
| §4 "tick-for-tick the same on either console" | **verified** | `region_ticks.py` + `region_cmp.py`: three circuits × two held pads, full grid, 1,418 ticks seen on both consoles each. Every car's position (whole and fraction), heading, travel direction, speed, waypoint, lap, surface, stuck and lost counters and the race phase are identical at every common tick: 0 differences in 6 × 1,418 × 6 cars. The one field that differs is `CF_PROG` (the badge's along-the-line measure, refreshed on a different tick) and with it the badge on 59–142 of 1,418 ticks — the "running order", which §4 says the first tick leaves to the second. The finishing order does not use it (`fgt_race.asm:1671-1689`). |
| §5 PAL ÷ NTSC distance in 5 s: identical; lights 3.33 s on both | **verified** | Probe: 630.0859375 texels on both, 620 ticks on both; countdown 3.328 s and 3.340 s. |
| §5 uninitialised reads: none on the paths walked | **verified as stated** | The test passes; it is a path test and says so. |
| §3 "The garage cannot lock a career" | **wrong** | N1. |
| §3 "the music's volume follows the same ramp … so no song is cut" | **wrong as a general statement** | True of title → menu and menu → race. CONTINUE on RESULTS stops the tally tune dead at full level (20 silent frames, then the menu song); the flag stops the race song for the sting (by design). And the ramp is followed where there is no scene change at all (N4, N5). |
| §6 "… a model built from the camera, the world, the tile set, the palette FILE and the haze" | **wrong** | CGRAM (N6). |
| §3 "It can lag a pass by about six ticks" | **understated** | N3. |
| §2.2 "over a whole turn of the smallest car and the longest" | **true of the test; the cars are all one length** | section 4. |
| §8 "About 20 lines spare on NTSC and 17 on PAL in the worst case measured … a scenario worse than a full grid leaving the line has not been constructed" | **superseded** | 10 and 15 lines in the scenario above. The sentence is honest about not having looked; now it has been looked at. |

---

## 8. The three owner-feedback changes

### (a) Showroom turntable set

- **Provenance.** `art/fgt/cars/showroom/README.md`: the same eight Blender
  models as the race set, imported from `art/fgt/cars/` unchanged, rendered
  from the menu backdrop's camera (9.07° depression, derived three ways and
  checked against the rendered backdrop's LED ring). Procedural; nothing
  imported from outside. By reading only.
- **Reproducibility, as far as checkable without Blender.** `python3
  tools/fgt/show_convert.py --src art/fgt/cars/showroom --out build/assets/fgt
  --check` → "9 files in build/assets/fgt match the art (406685 B)", exit 0.
  `tests/test_fgt_show_convert.py`: 60 passed. I did not re-render (the README
  claims two byte-identical full builds; not verified). The README's own
  note stands: the RACE frames' pipeline is still not reproducible for two
  models (`carlib.ellipsoid`), stated in design §8.
- **Packing — is anything cut off a car?** No. `pack_show` drops the top two
  tile rows of the 64 × 48 box and refuses if they hold anything
  (`tools/fgt/pack.py:210-215`). Independently (`show_check.py`): the eight
  strips have 0 opaque pixels in rows 0..15 and 0 outside the 2 px margin;
  and **all 264 frames in the ROM image equal the artist's strips**, rows
  16..47, re-encoded by me from the PNGs — the ROM holds exactly the art.
- **Engine side** (`engine/features/fgt_show/fgt_show.asm`, read in full).
  Frame n at window n >> 5, offset (n & 31) << 10, with build-time asserts
  that the nine windows are consecutive banks and window-aligned alike
  (`main.asm`, the showroom `.repeat`). DAS is re-armed for each of the four
  rows; VMAIN and VMADD are its own; the palette goes a VBlank before the
  first frame. Width annotations are present at every label and the gate is
  clean. The mirror half (angles 33..63) flips OAM and swaps the two
  sprites' x. One screen point serves both rooms (the artist's call 4).
  Nothing wrong found. On the emulator: section 4.
- **What is not right:** nothing functional. The proportion (small car, big
  deck) is the artist's own item 1 and design §8; every car being one length
  is worth a look by the owner.

### (b) Music fade — `main.asm` `fgt_music_tick`

- **Width discipline.** Entry A16/I16 by its contract and at its one call
  site (the main loop).
  `lda z:ES_FADE_CTL` in A16 reads level and direction; `and #15` keeps the
  level. The A8 window for `US_SONG_NEXT` leaves B = 0 from that `and`, then
  `rep`/`and #255`. `lda a:fgt_mvol_tab, x` in A16 reads one byte past the
  32-byte table at x = 31 (the first byte of `MAIN`) and masks it — harmless,
  and DB = 0 reads the bank-0 mirror of the code bank. `tyx`, `phy` / `ply`
  are I16 both sides; carry survives `ply`. Every label carries its
  annotation and matches its arrivals; `make width-check` is clean. No
  finding.
- **What "busy" and "lost" mean here.** `US_MVOL` records that the audio
  API's one-slot queue ACCEPTED a volume, not that the driver received it.
  Two things can drop an accepted command: a song load finishing (the API
  resets its queue — `vendor/tad/tad-audio.s`, `TadPrivate_Process_Loading`)
  and the race's pause, which uses the overriding queue call. The retry
  (`bcc @song`) covers a FULL queue only. I read through every ramp: because
  the level changes every frame of a fade, a dropped step is re-sent as the
  next step; the only step with no successor is the last one (255 after a
  fade-in, 0 after a fade-out), and for that to be dropped a load or a pause
  has to land in the one or two frames after it — while the scene manager
  is still holding the scene's tick. I could not construct it by reading.
- **Tried on the emulator** (`music_stress.py`; DSP voice volumes, `US_MVOL`,
  and the API's own state bytes): 40 page changes mashed at awkward gaps; A
  on EVENTS 2, 6, 10, 14, 18, 22 and 30 frames into that page's fade-in;
  START mashed every 2, 3 and 5 frames from power-on; 100 pause toggles from
  the first frame the race allows; START mashed through the flag, the
  hand-over and RESULTS; all six circuits' menu → race. After every one:
  `US_MVOL` 255, queue empty, driver playing the right song, and the peak
  music level over the next 300–500 frames what an undisturbed run of the
  same song shows (183 against 183 for the first race song, 184 against 184
  for the menu's). **I could not leave the music quiet or silent.** In all
  six menu → race changes the level never rose inside the fade, and the
  load ran in frames 6..10 after A, five frames before the scene changed.
- **What I did find** (new findings N4, N5, LOW): the volume follows
  *brightness*, so every menu page change that reloads its backdrop (HOME ↔
  TUNE SHOP, HOME ↔ EVENTS) takes the music to silence and back over half a
  second, same song, no scene change — measured 184 → 0 → 184 in 31 frames.
  And "no song is ever cut" is not true of CONTINUE on RESULTS. Neither is in
  the design record; neither is walked by the test. Whether the dip is wanted
  is the owner's ear.

### (c) The recomposed front-end songs

- **Ids unchanged: verified.** `assets/fgt_audio/export/tad_audio_enums.inc`
  has the md5 audit-1's manifest recorded for it (`9882cf65…`). Against that
  same manifest: exactly three MML files changed (`title`, `garage`,
  `results`); the other six, `sound-effects.txt`, the project file and all 28
  samples are byte-identical; `mml/alt_v1/` holds the three old files, byte
  for byte. The export is 37,754 B as reported.
- **The export reproduces from the project: NOT VERIFIED.** `tad-compiler`
  is not on this machine (not in `/tmp/tad`, not on `PATH`); building it
  means fetching and compiling third-party code, which this session's
  permission policy refused. I did not work round it. Audit-1 did not
  attempt it. What I could re-derive: the 28 samples —
  `tools/fgt/gen_audio_samples.py` into a scratch directory gives 28 wav
  files byte-identical to the checked-in ones. (Paper cut 5.)
- **Provenance statement: still there, still consistent by reading**
  (`assets/fgt_audio/README.md:8-15`, the per-song notes, the MML headers:
  "original; every sample synthesised"). I cannot check a melody against
  every existing tune by reading.
- **Name tripwire: clean** (section 2).
- **I cannot listen.** Nothing here says what the songs sound like; the
  remediation report says nobody has listened either. The one mechanical
  fact I can add: all three play (peak voice levels 190 title, 184 menu, 198
  results) and the fade test passes with the re-timed `garage`.

---

## 9. New findings

HIGH = wrong behaviour a player would hit, a false claim, or a test that
cannot fail. MEDIUM = real but contained. LOW = polish. Where a false
sentence in the record has no player-facing consequence I have rated the
consequence, and said so.

| # | sev | finding | evidence | action |
|---|---|---|---|---|
| N1 | **HIGH** | **Selling the only car can end a career for good.** Y in the GARAGE sells at once (no confirmation, parts unrefunded) for 60 % of the car's price; if what is left is under 6,500 the player owns nothing, can buy nothing and can earn nothing, and that is saved. Reachable in the first ten minutes: one car and two cheap parts. Introduced by the fix for finding 9. Design §3 claims the opposite; the test named for it sells with money in hand. | `softlock.py` (pad only): 12,000 → PICO 13 → SPORT TYRES → SPORT SPRINGS → sell → 6,100 credits, no car, `NOT ENOUGH CR`, `battery == career`. `menu.asm:976-1041`. `test_forge_gt_frontend.py:352-365`. | fix: refuse the sale of the last car unless what remains buys the cheapest (or always), ask before selling, and test the refusal; correct §3 |
| N2 | MEDIUM | **The documented worst frame is not the worst.** A car held against a barrier and rescued with the grid near costs 252 of 262 lines on NTSC (no pokes: throttle held from the lights on the first circuit) and 297 of 312 on PAL when the rescue falls on a two-tick frame — both over the 95 % the tests assert for their scenario, 10 and 15 lines from a dropped frame. Design §5 and §8 give 242 and 295 as the worst measured. | `region_ticks.py`, `pinned_load.py`, `rescue_load.py`; section 7 | measure the rescue frame in the region test; spread the rescue's work (it is one tick's worth of stream, camera and HUD at once) or accept and state it |
| N3 | MEDIUM | **The place badge flickers in a pack.** With rivals level, the place cycles (e.g. 5-3-4-5) on the six-tick measuring round, and each change blanks the badge for the frames its patch uploads: 456 changes and 456 badge-less frames in one race, 34 changes in the worst second. Finding 7 is closed for clear gaps and open for close ones; the record's "lags a pass by about six ticks" is not this. | `badge_flicker.py`; `shots/sheet_pack.png`; `fgt_race.asm:1704-1754`, `:1323-1326` | fix: hysteresis (hold a place until it has been stable for N ticks), and keep the old badge on screen until the new patch is in; test for changes per second |
| N4 | LOW | **The music dips to silence on every menu page that reloads its backdrop** (HOME ↔ TUNE SHOP, HOME ↔ EVENTS): 184 → 0 → 184 in 31 frames, same song. A side effect of tying volume to brightness; not in the record. | `music_stress.py page` | owner's ear: keep, or follow the fade only when a scene change is in progress |
| N5 | LOW | **"No song is ever cut" is not true.** CONTINUE on RESULTS stops the tally tune at full level, 20 silent frames, then the menu song; the flag cuts the race song for the sting. The test walks neither. | `music_cut.py`; `menu.asm:1808-1819`; design §3; `main.asm:351-358` | say what is true, or fade RESULTS → EVENTS |
| N6 | LOW (a false statement; the gap it describes is closed by another test) | **The composited floor test still takes its colours from CGRAM**; the remediation report (finding 11) and design §6 say it takes them from the palette file. | `test_forge_gt_race_view.py:174, :181` | change the test or the two sentences |
| N7 | LOW | **The remediation report points at the wrong test for finding 19**, and the profiling measurement of finding 25 has no script, events or driver recorded — it cannot be repeated from the tree as described. | `test_forge_gt_race_rules.py:499-504`; paper cut 4 | fix the pointer; commit the measuring script |
| N8 | MEDIUM | **The cornering test's absolute assertions cannot fail for what they name.** ±20 % of the limit spans six grip levels; "suspension did not change the tyres' grip" passes although the suspension parts add two grip levels and the car measures 13.7 % over the stock limit. | `test_forge_gt_tuning.py:283-290`; `misc2.py corner`; `gen_game_data.py` `PARTS[12..13]` | compare each car with ITS OWN level's limit at half a level's tolerance, on the frames the speed is inside one band; fix the docstring |
| N9 | LOW | **Nothing tests that the effects are in front of the cars in OAM.** The PPU test demonstrates the hardware rule on the menu and cannot be failed by the game; the order the design builds on is only a manifest line. | `test_forge_gt_race_rules.py:749-777`; `fgt_fx/feature.toml` | assert the two blocks' order from the symbol map; better, assert no opaque pixel is dropped on an over-limit line |
| N10 | LOW | **After a long rescue about half the floor is wrong for up to a second**; §8's "tiles at the far edge of the view" describes a short one. | `tour_race2.py rescue`; `shots/sheet_rescue.png` | reword; or blank / fade across a rescue longer than the window |
| N11 | LOW | **Every car is the same length on the turntable**, so the test's "smallest and longest" are one case; DEALER and TUNE SHOP are not in the in-frame test. | section 4; `test_forge_gt_frontend.py:243` | owner to look; widen the parametrisation to the pages |
| N12 | LOW | **The retired cup name is still in a test file** (a docstring, an assertion message, a comment). The name tripwire does not know it. | `test_forge_gt_race_rules.py:190, :194, :222` | reword |
| N13 | LOW | **The sliver bar is ten times the measurement and bounds a count, not a consequence.** One scripted race is at 0.1 %; a slightly different one was at 1.03 %. | section 6 | assert on dropped opaque pixels |
| N14 | LOW | **A sale has no confirmation and takes the parts with it** — one press of Y on a tuned car is irreversible and saved. (Separate from N1: this is the mis-press.) | `menu.asm:976-1041` | confirm; or refund parts at the same share |

On the brief's rubric read literally, a false claim is HIGH and so is a test
that cannot fail. N2, N5 and N6 are false or overtaken sentences in the
design record, and N8 and N9 hold assertions that cannot fail for the thing
they name. I have rated those by what they cost a player or a reader of the
test suite (each test still fails for something real, and each false
sentence sits beside a true measurement) and say so here so the owner can
re-rate them. N1 is HIGH on every reading.

Not findings, checked because they looked like they might be: the widened
waypoint search does not make corner-cutting pay on these six circuits; a
START tap in the first three frames after power-on is not seen (the pad is
not latched yet) and nothing follows from it; the finishing order does not
depend on the console.

---

## 10. Aggregate verdict

**REGRESSION.**

- Findings closed cleanly or honestly accepted: 1, 2, 3, 4, 5, 6, 8, 10, 11
  (the gap), 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27,
  28, 29.
- Incomplete: **7** — the badge is right when the player is clear of the
  field and flickers when it is not (N3).
- Regression: **9** — the garage can no longer fill for good, and can now be
  emptied for good (N1, HIGH). That is a defect audit-1 did not flag because
  it did not exist.
- False or overtaken statements in the rewritten design record: §3 (garage,
  music), §5 / §8 (worst frame), §6 (palette file) — N1, N2, N5, N6.

The five HIGH findings of audit-1 are all genuinely closed: four reproduced
gone with audit-1's own scripts and my own pictures, the fifth by the gate
itself, and three of them with the cited test falsified. The owner's turntable complaint is closed for every car in both
rooms. The music fade survived everything I threw at it. What stands between
this tree and "REMEDIATION VERIFIED" is one small rule in the garage (N1),
a badge that needs hysteresis (N3), and a frame-budget row that should be
re-measured where the game is actually busiest (N2).
