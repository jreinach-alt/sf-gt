# SUPERFORGE GT — five new circuits, phase 1 (the airport slice): audit-1

- **Under audit:** `a9dce865` (the phase-1 tip of `claude/fgt-nt-engine`; the
  sprint's base `8cf228b8`, on int29 `2b5b650f`). Spec:
  `docs/fgt/newtracks_spec.md` — §6 item 1, D1 / D2 / D6 / D7, A1, A2 and A3
  for event 6, A4 for layout 6, A5, A6, A10, A11's cone and gate lines.
- **Auditor:** an independent agent, 2026-12-07. Research only: no code was
  changed; this report, two screenshots and one pad script beside it
  (`docs/audit/forge_gt-newtracks-p1-audit-1/`) and one section of
  `docs/fgt/dx_paper_cuts_newtracks.md` are the audit's only files in the tree.
- **ROM audited:** `build/forge_gt.sfc` rebuilt in a clean worktree at
  `a9dce865`: 6,291,456 B, md5 `7a416fcfc53670f452cbe8bad17c0691` — the md5
  the implementer reported. Every emulator observation below is on that
  image (and, for the VBlank witness, on its FGT_PROFILE link,
  `build/fgt_profile/forge_gt.sfc`, md5 `686a4e30…`), on the lockstep
  `Machine` with its default power-on seed.

## Verdict: FINDINGS

The slice does what it claims: the build, the gates, the 29 tests, the
budgets, the battery and the gate rule all hold as reported, and every
number of the implementer's that was re-measured came out the same. One new
defect was found in the cones, by driving: **a knocked cone that is "put
back" on the frame the streamer replaces its column leaves a cone in the
picture 128 tiles further on, where the floor has none** (F1). The known
far-rescue floor defect was measured and is as bad as the implementer said
(F2: two thirds of the visible floor wrong for half a second). The rest are
test-surface gaps and small rule edges. Nothing found blocks phase 2 from
building on this code; F1 wants a remediation pass and audit-2.

| id | severity | finding | recommendation |
|---|---|---|---|
| F1 | MEDIUM | **Phantom cone.** `fgtn_drop`'s restoring poke is decided against the window as the race tick sees it, and written after the same frame's stream slices: if the cell is on the window's trailing edge and the window steps that frame, the poke lands on the cell 128 tiles away. Reproduced by the pad from the grid (NTSC): a cone tile at (197, 420) for 160+ frames where the world has plain slab; the car's centre driven over it reads road and knocks nothing. | **fix** in remediation (a guard band in `fgtn_drop`, below) + a driven regression test |
| F2 | HIGH (known: the implementer's open item 1; not new) | **The floor after a far strict-gate rescue.** Measured by the pad: a 68..71-tile rescue shows wrong floor for 30..32 frames, 1,548..1,586 of ~2,400 visible tiles (65 %) at the worst; a rescue the car then drives back toward leaves 9 wrong cells, 2 of them in view until 226 frames after it. A near rescue (11 tiles): 11 frames, 52 tiles. | **fix in phase 2** as planned (the forced-blank reseed, for every far rescue); it must not reach delivery as it is on a layout whose rule fetches cars from far away. That reseed **must clear the cones' list, queue and staged pokes** (or re-apply them), or every listed cone comes back standing while the kernel holds it knocked |
| F3 | MEDIUM | **Test surface.** The stands-again cycle is teleported, not driven; the whole-window invariant leaves out the 4-tile rim and never drives away (so F1 is invisible to it); the cut tests probe only gross cuts against a centre-line driver; nothing committed pins event 6's PAL frame budget or the VBlank's end with pokes in it; two tests assert variables for claims about behaviour (table in §8). | **fix** the first two with F1's regression test; the rest **accept / defer** to phase 3's technical pass |
| F4 | LOW | **A battery from a LATER build is restamped downward.** A record block (or a career's revisit block) whose version says more layouts were reseeded than this build wires is rewritten with this build's smaller mask at the next save, so the later build reseeds layouts 7..10 (and clears their bests) a second time. Reproduced with a `$9F` block: saved as `$81`. | **accept** if the phase-1 ROM is never run on a battery phase 2 has touched; otherwise **fix** (keep the block's mask when it is a superset) |
| F5 | LOW | **"A cut through the cones never counts" is not literally true:** the reach is 12 texels beyond the cones by the spec's own number, and lines 8..14 texels outside the inside cones counted every waypoint (CAR_LOST at most 16). They did not pay: 20..27 ticks SLOWER than the legal line at Tower Corner and the Threshold with the fastest car (a cone costs it 2.5..3 ticks there, not "a third of a tick"). | **accept**; state it in the spec's §8 as "never pays" |
| F6 | LOW | **OFF COURSE and the 4-second rescue also take a car that is INSIDE the cones but not progressing** (the wrong way, or reversing, at 1 texel a tick or more): the banner comes up over WRONG WAY after 2 s. By reading (`fgt_hud.asm:890-898`, `fgt_race.asm:2542-2550`); not driven. | **accept**, document |
| F7 | INFO | The summed PAL bound (302 of 312) was not approached: the dearest frame seen with a cone knocked in it was 270 lines (a two-tick frame, the pack on screen); the VBlank's work ends by line 254 with pokes in it, as without. | none |

**For phase 2's engine lane, now** (it is extending this code):

1. **A map-cell poke queued from a race tick is written AFTER that frame's
   stream slices** (`race.asm:205-211` the ticks, `:319` `fgts_tick`;
   `main.asm:373-375` the VBlank: `fgts_nmi`, then `fgtn_nmi`). Any poke whose
   target can be at the window's entering / leaving edge that frame must be
   re-validated against the window as it will be — this is F1, and it will
   bite a water shimmer or any other floor poke the same way.
2. **The forced-blank reseed (the fish-out, and "every far rescue") must
   reset the cones**: `US_CNKEY[]` to `$FFFF`, `US_CNLIVE`, `US_CNQN`,
   `US_CNNN` to 0 (`fgtn_arm`'s tail does exactly this) — the reseed uploads
   every cone standing from ROM. "The list is not cleared at rescue"
   (design.md §3.4) is only right while the window slides.
3. **`US_SRAW` is written by every car's `fgtr_surface`** (a rival off its
   line reaches it through `fgt_lines.asm:2085`), and up to three times in one step of a car
   that touches a wall (`fgt_race.asm:2272/2286/2293`: the x half, the y
   half). It is the player's own code only between the player's `fgtr_step`
   and the next car's. A water test that reads it must sit where
   `fgtn_tick_far` sits (`fgt_race.asm:1543-1545`), and must know that after
   a head-on wall touch it holds `SURF_WALL` for a car that was put back on
   its old texel (GREYWALL DAM has water against a parapet).
4. **The gate's look-ahead is three waypoints at 48 texels** (`FGT_WP_LOOK`),
   so a strict layout forgives a chord that skips two waypoints if it lands
   inside the octagon of the third. RUNWAY 27's radii leave that worth
   nothing; a strict layout with a tighter corner would need it re-probed.
5. **A phase-2 battery must not go back into the phase-1 ROM** (F4), e.g.
   when the owner's card is kept current build by build.

---

## 1. Rebuild and gates (A1)

`make forge_gt` in the clean worktree: exit 0, `build/forge_gt.sfc`
6,291,456 B, md5 `7a416fcfc53670f452cbe8bad17c0691` (= the claim, = the md5
of `~/gt_resume/builds/superforge_gt_nt1_7a416fcf.sfc`).
`make width-check cleanroom map-check register rom0-check time-check
rom-unbacked`: all exit 0. Summary lines, verbatim:

```
width_lint: 0 finding(s) across 298 file(s)
  contracts: 591 declared (589 routine, 2 macro); 2960 cross-file call-site width(s) compared across 448 declared callee(s)
  0 of them carry no contract — the declaration is MANDATORY there
cleanroom: swept 1590 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
cleanroom: clean (name tripwire only — NOT a completeness guarantee)
map_lint: 0 NEW finding(s) across 393 file(s); 1909 accessor call site(s) examined, 0 baselined
register OK: census matches the tree (209 dirs); demand lint reached 18/25 demand rows and found no contradiction
rom0-check: ROM0 31527 of 32704 B used (CODE 31527, RODATA 0); 1177 B free, margin 512
rom0-check: FARCODE 22519 of 32768 B used; 10249 B free
rom0-check: ok (1 unreachable site(s) noted)
rom0-check [FGT_PROFILE]: ROM0 31917 of 32704 B used (CODE 31917, RODATA 0); 787 B free, margin 512
rom0-check [FGT_PROFILE]: FARCODE 22519 of 32768 B used; 10249 B free
rom0-check [FGT_PROFILE]: ok (1 unreachable site(s) noted)
no_wallclock: 0 NEW finding(s) across 393 file(s); 0 grandfathered by the baseline
rom-unbacked OK: backed arm accepted, unbacked arm refused (plain +
        templated claims named, declared backed_by honoured) —
        rom-claim backing gate intact
```

(The one "unreachable site" is `fgt_screen.asm:327`, not this sprint's.)
`make bare-check` was not run: the spec asks it of the delivered tip.

## 2. The claimed tests, re-run

One module a process, each with its own `SF_MESEN_HOME`.

```
tests/test_fgt_newtracks.py  (NTSC, whole)
======================== 29 passed in 704.08s (0:11:44) ========================

SF_REGION=pal tests/test_fgt_newtracks.py -k "knocked_cone or stands_again or never_disagree or crossing_a_cone_wall"
tests/test_fgt_newtracks.py::test_a_knocked_cone_is_plain_slab_in_the_map_and_gone_from_the_picture PASSED [ 25%]
tests/test_fgt_newtracks.py::test_a_cone_stands_again_when_it_is_out_of_sight_and_can_be_knocked_again PASSED [ 50%]
tests/test_fgt_newtracks.py::test_the_map_and_the_list_never_disagree_through_a_careless_drive PASSED [ 75%]
tests/test_fgt_newtracks.py::test_crossing_a_cone_wall_at_speed_knocks_a_cone_on_the_emulator PASSED [100%]
================= 4 passed, 25 deselected in 132.21s (0:02:12) =================

tests/test_fgt_tracks.py
======================== 86 passed in 69.26s (0:01:09) =========================
tests/test_fgt_sky_convert.py
============================== 33 passed in 6.23s ==============================
tests/test_fgt_records.py -k "migrates or valid_level_block or virgin_battery"
================= 5 passed, 35 deselected in 96.14s (0:01:36) ==================
tests/test_fgt_tools.py
/…/tests/test_fgt_tools.py:666: AssertionError: PINE RIDGE: HALCYON C maxed 56.22 is not 2% slower than the quickest stock A [57.52, 55.22]
FAILED tests/test_fgt_tools.py::test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road
=================== 1 failed, 22 passed in 696.28s (0:11:36) ===================
tests/test_fgt_revisits.py -k "every_layout_is_raced or event_table or uploads_its_own_layout or twelve_course_record or int19_career or erasing_a_career"
tests/test_fgt_revisits.py::test_an_event_uploads_its_own_layout[runway-27] PASSED [ 37%]
tests/test_fgt_revisits.py::test_an_int19_career_loads_unchanged_and_layout_6_keeps_its_own_best PASSED [ 87%]
================= 8 passed, 47 deselected in 175.07s (0:02:55) =================
```

(The revisits' `target_rows` cases are whole races and were not run: a first
attempt that included them was stopped by its own 28-minute timeout with no
verdict.)

**"Red on the base, not caused here" — all three confirmed.** A detached
copy of `8cf228b8` (since removed):

```
tests/test_fgt_exhirom.py::test_a_bank_tiled_run_stays_in_one_lane            (8cf228b8)
E   allocate.AllocationError: ROM asset space full: the exhirom_6m map's 192 windows (3 of them the linker's) have no room left for the claims of the globals (6191104 B placed in this pass). …
1 failed in 0.61s
tests/test_forge_gt_rom0.py -k asset_windows_keep_out                          (8cf228b8)
FAILED tests/test_forge_gt_rom0.py::test_the_asset_windows_keep_out_of_the_linkers_and_end_at_the_map
1 failed, 20 deselected in 0.28s
```

Both fail the same way at `a9dce865` (`2 failed, 20 deselected in 0.59s`).
`test_the_lap_table…`: the base commit does not build (`make forge_gt` dies
in the lines bake — layout 6 is wired there before its floor exists), so the
module's fixture errors; the test's body, called directly at `8cf228b8`,
fails with the identical assertion (`PINE RIDGE: HALCYON C maxed 56.22 is
not 2% slower than the quickest stock A [57.52, 55.22]`).

## 3. Acceptance criteria and decisions in scope

| | verdict | evidence |
|---|---|---|
| **A1** build, gates | ✓ (bare-check not run: delivered tip) | §1 |
| **A2** event 6 starts, runs, finishes; rivals finish; a scripted driver completes it | ✓ the player's race, NTSC and PAL; "all five rivals finish" not re-run | PAL HARD whole race to the flag and the run home, the pack driver: 13,653 + 274 frames, none dropped (`frame_scan.py 6 --noline --hard`, §6). NTSC NORMAL, `field_sweep.py 6 --laps`: `event  6 car 5 driver sweep: place 2 in  271.1 s, off the road 0 % of it, rescues 0`, 2.25 s behind the leader — the claim. At the player's flag the five rivals were on steady laps (58.50, 56.47, 55.17, 54.0, 53.5 s), none stuck, none lost. **That all five then run the five laps is the implementer's parked run and its MAX 9X test: not re-run here** |
| **A3** event 6: no frame over budget | ✓ | PAL HARD worst 288 of 312 (92.3 %), 0 dropped — the claim, re-measured. NTSC not re-scanned |
| **A3** event 6: streaming holds, no stale tile in the visible floor | **partial** | holds on an undisturbed lap (the implementer's test, re-run). Fails in two cases: F1 (a phantom cone tile, new) and F2 (after a far rescue, known) |
| **A4** layout 6: own name / sky / minimap / record rows at 11 levels / personal best | ✓, with gaps in what is READ | name: the EVENTS page's text map in VRAM (the one page tested; `fgt_track_names` has one print site in the menu, `menu.asm:2611`). Sky: CHR, both map halves, both palettes byte for byte against circuit 6's files — the gradient planes and the backdrop colour (11 x 672 B, 11 words) are not read by any test. Minimap: its CHR against the blob and against the path; its map cells on the text layer are not read. Records: layout 6 = this build's seed at all eleven levels in the battery (§7). Best: revisit word 0, cleared once, survives a power cycle |
| **A5** cones | ✓ but for F1 | plain in VRAM within two frames, sprite, speed once (NTSC + PAL tests); solid again after streaming out and back (teleported in the test; driven here: 11 of 11 dropped cones handled correctly in one run — put back at 56..63 tiles, or left to the streamer past 64 — and 1 phantom in the run steered onto the edge); no crossing without a knock (`cone_check`: 0 missed; 8 crossings on the ROM; 0 refused knocks in 27 driven knocks) |
| **A6** gates | ✓ | the implementer's 7 cuts (re-run, green) + 12 cut lines of the audit's own at 6 places (§5.b): nothing that left the corridor beat the legal line; OFF COURSE shown; the rescue puts the car on the centre line at a waypoint it had reached, at rest |
| **A10** battery | ✓ | §7: fixture + both owner saves + virgin + a battery this ROM wrote; careers byte-identical; idempotent |
| **A11** "a knocked cone is gone and stays gone while you can see where it was" | ✓ | the list keeps a cell to 56 tiles of the window's centre; the farthest tile the camera shows is 46 from it (`fgt_drive.visible_tiles` at the grid: 0 of 2,186 at 48 or more) |
| **A11** "a cut through the cones never counts" | **partial** | F5: inside the 12-texel pad it counts; it never paid |
| **D1** cones | ✓ with deviations (§9) | `fgt_cones.asm` |
| **D2** strict gates | ✓ with the octagon (§9) | `fgt_race.asm:617-678`, `:2490-2513`, `:2548` |
| **D6** battery | ✓ for layout 6 (7..10 follow `WIRED` in phase 2) | `fgt_save.asm:488-577`, `:930-1010` |
| **D7** ROM | ✓ | `fgt_sky_chr2` is window 189 (the audio export's unfilled claim, dropped from `fgt_tad_rom`); the small sky claims grew (9,216→16,896, 384→704, 4,032→7,392, 12→22); one claim besides the spec's list grew: the HUD sheet 8,192→9,216 (OFF COURSE's cell row). No new window claimed |

## 4. F1 — the phantom cone (MEDIUM, new)

**What the player sees.** A cone standing on the floor where there is none:
driven through, nothing happens (no knock, no tumble, no scrub), and it
stays until that part of the map streams out. It appears 128 tiles (1,024
texels) AHEAD of a cone the car knocked, on the same row or column, a few
seconds later — so on RUNWAY 27, down the runway after a cone knocked at the
last corner, or down the east leg after one at Hangar Row.

**Mechanism** (read, then measured).

- The race tick looks at one list entry (`fgtn_poll`, `fgt_cones.asm:528-565`);
  one found 56 tiles or more from the window's centre is dropped
  (`fgtn_drop`, `:574-609`), and if its cell is still inside the window —
  `ST_LAST` − 64 .. + 63 as the tick reads it — its own tile is queued to be
  poked back.
- The stream tick runs AFTER the race ticks in the same frame
  (`scenes/race.asm:205-211`, then `:319`). If the camera has crossed a tile
  boundary it stages the entering column, which replaces in VRAM the column
  128 tiles behind it: the trailing edge.
- The VBlank drains the streamer's slices and THEN writes the pokes
  (`main.asm:373-375`). A poke for a cell on the trailing edge therefore
  lands on the map word the entering column has just taken: the cell 128
  tiles away gets the cone's tile. Nothing lists it; nothing corrects it.

**Reproduction** (`probes/a2_edge.py`; pad only, from the grid, no poke of
the car; NTSC, ROM md5 above, default seed). The fastest car (model 7, every
part) is steered onto the marker cone at cell (325, 420) beside the runway,
knocks it on frame 112 after the probe's start, returns to the centre line
and drives on west. The throttle alone is feathered (read each frame: the
poll index `US_CNPOLL`, the window centre's x) so that the frame the window's
centre crosses the boundary that makes column 325 the trailing edge is the
frame entry 15 is looked at. Observed, the same on four runs — and on a
fifth that reads NOTHING to choose its pads: the 249-frame pad script the
controller produced is beside this report
(`forge_gt-newtracks-p1-audit-1/f1_pads_ntsc.json`: one list of held buttons
a frame, from the frame after `fgt_newtracks.Race(event=6, model=7,
parts=0xFFFFFF).green()` returns), and replayed alone (`a2_replay.py`) it
leaves map byte 8 at (197, 420) with the list empty. That is the triple:
ROM md5 `7a416fcf…`, the default seed, that script.

```
K = (325, 420) tile 8; the cell 128 west (197, 420): tile 5 surface 0; plain 5
('knocked', 112, 'slot', 15, 'spd', 794)
('dropped', 208, 'window', (261, 412), 'K-L', 64, 'spd', 1134)
('vram', 209, 'byte', 8, 'owner', (197, 420), 'world', 5, 'pend', [], …)      … the same through frame 240 and on
cells wrong >= 3 frames: {(197, 420): {'first': 209, 'frames': 41, 'got': 8, 'want': 5, 'dist': (-63, 8), …}}
```

Then the car is driven along the cone row over both cells
(`a2_edge.py 325 420 over`): on the real marker (199, 420) the floor's code
is 9, it is knocked, its map byte goes 8 → 5; on (197, 420) — three frames
with the car's centre on the cell — the floor's code is 0, nothing is
knocked, the map byte stays 8. The phantom had stood 163 frames when the
probe stopped. Picture (`a2_edge.py 325 420 shot`, the car 69 texels short
of it, one lane to the side): two cones in line on the left where the world
has one —

![two cones where the floor has one](forge_gt-newtracks-p1-audit-1/f1_phantom_cone.png)

**How often.** Only when the car's speed is 4 texels a tick or more along an
axis (below that an entry is dropped before its cell reaches the edge), the
entry's turn (one tick in sixteen) falls with its cell exactly on the edge,
and the window steps in that frame: a few per cent of the cones a fast car
drives straight away from. In fifteen blind runs along the marker row (two
near-identical trajectories, eight to eleven cones dropped a run) the edge
condition was met by one cone of one trajectory — (241, 420), whose twin 128
tiles on, (113, 420), is also a cone of the same tile, so the wrong write
showed nothing; the one run steered onto it on a cone whose twin is plain
slab is the reproduction above. On PAL the mechanism is the
same; one attempt with the NTSC-tuned controller did not land the phase, so
PAL is not established by observation.

**Where it lands** (from the converted floor, `build/assets/fgt/fgt_track6_*`:
each of the 1,082 cones against the cell 128 tiles on in each direction).
Travelling west, 86 cones have a twin that is a different tile within 56
texels of a centre-line waypoint — inside the road — and 39 more on the cone
line; 19 of the 86 are beside the runway (its markers and the last corner's
exit wall), e.g. the cone at (419, 412) on that exit puts its phantom at
(291, 412), **4 texels from the runway's centre line, some 340 texels past
the start line**. Travelling south 59, north 63, east 112.

**Why the tests did not see it.** The whole-window invariant
(`test_the_map_and_the_list_never_disagree…`) compares the window "four
tiles inside its edges" and throws the car about one place, so no entry is
ever dropped at speed; the stands-again test moves the car by `put` and
waits for the window to settle before each look; the driven lap checks the
visible tiles once a second and needs one knock. (§8.)

**Recommendation: fix.** (A suggestion for the remediation lane to judge,
not a design the audit has tested.) The smallest change that closes it: in
`fgtn_drop`, put a cone back only when its cell is at least
`FGTS_SLOTS + 1` tiles inside the window's edge on both axes as the tick
sees it; nearer the edge than that, leave the entry on the list until the
cell has left the window (then drop it with no poke, as now). Lower
`FGTN_KEEP` from 56 to about 50 so the put-back band stays wide (the camera
shows nothing 48 tiles or more from the window's centre: §3, A11). The
robust change: look at the list and stage the pokes after `fgts_tick`, on
the window as the VBlank will leave it. Either way, add the regression test
the defect asks for: a driven run away from a knocked cone with the WHOLE
128 x 128 map compared every frame (a cell reported when wrong three frames
running), and the planted form of it (`make falsify`: the guard removed must
turn it red).

## 5. The invariants, attacked on the emulator

Probes are in `~/gt_resume/newtracks/audit1_p1/probes/`
(outside the repo; `aud.py` holds the shared checks, each probe's docstring
its method; their outputs are in `probes/out/`). All use the tree's
`tests/fgt_newtracks.Race`, read addresses from the build's symbol map, and
— unless said — move the car by the pad only.

### a. "A knocked cone is gone and stays gone while you can see where it was"

| attack | probe | observed |
|---|---|---|
| knock, drive straight away at speed, every frame the whole map against the world | `a1_driveaway.py`, `a1b_sweep.py` (8 runs), `a2_edge.py` | 14 knocks, 11 drops a run; cones put back correctly at 56..63 tiles or dropped unpoked past 64; **F1** on the edge |
| the list overflowing; many knocks in consecutive ticks | `a3_overflow.py` (the marker row, then the Turnpad's dense wall) | 27 knocks in 682 frames; the list's most 14, the queue's most (queued + staged) 2; 0 refused knocks (the car's centre on a standing cone the kernel did not take). The list's 17th entry was not reached by this route; the implementer's careless drive reaches it (asserted, re-run green) |
| SELECT on the frame after a knock (its poke staged) | `a3_overflow.py` | the poke is written, the cell stays plain; 9 cells wrong at the window's far corner for up to 56 frames after the rescue — the streamer's known residue (F2), 61..63 tiles out, not in view |
| pause on the frame after a knock | `a3_overflow.py` | the poke waiting at the pause is written in the first paused frame; the cell is plain through the pause |
| pause → RESTART RACE | `a3_overflow.py` | list empty, queue 0, staged 0; all 16,384 map cells the world's: every cone standing |
| three cones knocked, two pokes staged, pause → EXIT TO MENU, the event entered again | `a3_overflow.py` | the same: list empty, 0 of 16,384 cells wrong. (Entering SUNSET BAY instead — a layout with no cones — also arms the list empty.) |
| a knock on the tick the cell's row or column streams | not constructed | a knock is under the car, 44+ tiles from any entering edge; only a rescue from farther than the window puts the car outside it — tried in `d1_overshoot.py cone` (the rescued car steered straight into the nearest cone): the window had arrived first; no listed cell was ever a cone in VRAM |
| PAL two-tick frames | the four cone tests under `SF_REGION=pal`; `g1_frames.py` | green (the knock test's "plain within two frames" holds on PAL); 20-odd knocks on PAL frames, five of them two-tick frames, in the frame-cost runs: no frame dropped |
| power-on fidelity | `u1_uninit.py` (the tree's `Watch`, from power-on through event 6: a cone knocked, SELECT, RESTART RACE, a cone knocked again, EXIT TO MENU, a race entered again — SUNSET BAY, where the page's cursor was: 3,331 frames) | no read-before-write, CPU log or access counters |

### b. "A cut through the cones never counts"

The implementer's seven cuts aim straight at a waypoint far past the corner
(all re-run, green: 378/736, 416/956, 266/544, 368/657, 350/663, 420/1310,
520/1473 by its record). The audit's are of other kinds.

*Lines that differ only in how far inside the centre line they run at the
apex* (`b1_cuts.py`: pure pursuit on centre line + lat(s); 40 = legal, the
cones are at 60..68; the best of six braking factors each; the fastest car;
race ticks between the same two waypoints as the game counts them):

| corner | A = 40 (legal) | A = 72 (through the cones, inside the reach) | A = 90 | A = 115 |
|---|---|---|---|---|
| Tower Corner (158 → 178) | **225**, 1 cone | 246, 7 cones, apex 68 off | 245, 8 cones | 250, 10 cones |
| the Threshold (211 → 232) | **230**, 0 cones | 257, 8 cones, apex 70 off | 256, 8 cones | 256, 9 cones, 76 off |
| the Turnpad (33 → 56) | 304, 0 cones | 299 (ran 49 off: inside the cones) | 297 (52 off) | 297 (52 off) |

At speed the car cannot hold the tighter lines (it runs wide to 61..78 off
the centre), every waypoint is counted (CAR_LOST at most 16), and each
knocked cone costs the fast car 2.5..3 ticks. Run slowly enough to hold 90
or 115 off the centre round the corner, the car reaches no waypoint for 240
ticks and is fetched back (Tower Corner k 1.0 / 1.2; the Turnpad at speed:
"lost 239 rescued True"). The Turnpad's three "cut" rows are legal lines in
fact (no cone touched): the three agree to 7 ticks, the driver's noise. A
left-hander (Bravo) was tried and the driver could not hold any of the
lines (all four ran 81 off, 203..205 ticks): no information.

*Cuts along a polyline, and untidy legal driving* (`b2_poly.py`, the fastest
car):

| case | ticks | cones | most CAR_LOST | OFF COURSE | rescue |
|---|---|---|---|---|---|
| the cargo box, tidy (82 → 124) | 542 | 7 | 19 | – | – |
| …skipped: from the Slalom's exit round the building's west end to the Apron leg | 890 | 17 | 239 | shown | to waypoint 95, at rest |
| the Slalom, tidy (56 → 82) | 354 | 11 | 38 | – | – |
| …left through the cones, re-entered 150 texels on, driven 100 texels BACK inside the corridor, then on | 641 | 8 | 239 | shown | to waypoint 59, at rest |
| the parallel taxiway: off the runway by the connector, west along the taxiway toward the Turnpad (`d1_overshoot.py taxi-west`) | never rejoined | 2..4 | 239 | – | to waypoint 11 / 12 on the runway, at rest |
| a spin inside the corridor (handbrake and full lock for 50 frames at speed on the Bravo straight) | 278 | 1 | 45 | never | none |
| a whole lap 56 texels LEFT of the centre line at racing pace | 3,246 | 181 | 22 | never | none |
| a whole lap 56 texels RIGHT of it | 3,316 | 294 | 22 | never | none |

So: nothing that left the corridor was quicker; legal driving at the cone
walls (which knocks a cone every 11..18 ticks) and a spin never trip the
gate.

### c. "Rivals are unaffected by cones and gates"

`c1_rivals.py`: PRO TROPHY 1 with its field racing and the player left on
the grid, 3,000 frames: no rival's centre was ever on a cone's cell, a
marked cell or off the slab; every rival's CAR_LOST stayed 0; the knocked
list stayed empty (rivals knock nothing). By reading: a rival never reaches
`fgtn_tick_far` (`fgt_race.asm:1518-1532`: it leaves `fgtr_car` by
`jmp fgtl_car`), reaches waypoints by its baked
stations (`fgt_lines.asm:1469-1473`, the layout's reach through `US_WPPROG`)
and is not counted by `CAR_LOST`. "A rival shoved through a cone line" was
not constructed: a rival's place is its station on a baked line, and the
implementer's blob test holds those lines 9 texels clear of every cone and
marked cell.

### d. The rescue after OFF COURSE, and the stale tiles

`d1_overshoot.py` (pad only, from the grid). After each rescue, every frame:
the tiles the camera can see (`fgt_drive.visible_tiles`) and the whole
window against the world.

| run | the rescue | the car lands | visibly wrong floor | residue |
|---|---|---|---|---|
| straight on at the Turnpad (class car) | stuck against the fence at the runway's end after 89 ticks (the stuck rule, not the gate); 11 tiles | waypoint 40, heading the course's, speed 0 | 11 frames, 52 of ~2,370 tiles at most | none |
| off the runway north by the connector and on over the taxiway, class car | the gate at CAR_LOST 239; 68 tiles south | waypoint 12 on the runway's centre line, facing west, speed 0 | 30 frames; **1,548 of ~2,400 tiles** 4 frames after | none after +60 |
| the same, fastest car | the gate; 71 tiles | waypoint 12, at rest | 32 frames; 1,586 tiles | none after +60 |
| …then steered at once into the nearest cone | the same | the same | 21 frames | 4 cells at +60, none at +120; no listed cell a cone in VRAM |
| by the connector, then EAST along the taxiway, fastest car | the gate; 49 tiles (inside the window) | waypoint 12, at rest | 9 frames; 129 tiles | none |
| by the connector, then WEST along the taxiway (toward where the course goes next), fastest car | the gate; 32 east, 64 south | waypoint 11, at rest | about 30 frames (1,094 tiles on the frame of the rescue) and then **2 tiles in view from about +90 to +226** | 9 cells wrong at +60, 7 at +120, 0 at +300 |

The window catches the camera up 23..42 frames after a far rescue. What the
player sees in between (the taxiway run, a few frames after the rescue): the
floor of the place the car was fetched from —

![the floor a few frames after a 68-tile rescue](forge_gt-newtracks-p1-audit-1/f2_floor_after_far_rescue.png)

Where the car lands: always a waypoint it had reached that is not ahead of
it, on the centre line, facing along the course, at rest
(`fgt_race.asm:2638-2728`); on HARD it is held 60 ticks more. It cannot gain
ground: the rule steps back from any waypoint still ahead of the car
(`:2645-2694`), every rescue seen put the car behind where it had got to
along the course, and a SELECT at speed costs all of the speed.

## 6. Budgets (re-measured)

| | claimed | measured here |
|---|---|---|
| ROM0 free, normal / FGT_PROFILE (margin 512) | 1,177 / 787 | 1,177 / 787 (`rom0-check`) |
| FARCODE free | 10,249 | 10,249 |
| rival lines: cell blob / station blob | 31,937 of 32,768 / 37,732 of 65,536 | 31,937 / 37,732 (`build/assets/fgt/fgt_lines_cell.bin`, `fgt_lines_st.bin`) |
| PAL HARD, event 6, the pack driver, whole race | 288 of 312 to the flag, 266 after, 0 dropped | **288 of 312 (92.3 %)** over 13,653 frames, **266** over the 274 after, **0 dropped** (`SF_REGION=pal frame_scan.py 6 --noline --hard`) |
| a PAL two-tick frame with a knock in both ticks | 302 of 312, summed, never seen | **not seen here either.** Tried to build it (`g1_frames.py`, PAL HARD, the field racing): the marker cone beside the grid knocked on a two-tick launch frame: 220 and 228 lines; the marker row hugged down the runway with the pack: knocks every ~26 frames, the dearest two-tick frame WITH a knock 270, the dearest without 288; across the Turnpad's dense wall (a knock every ~5 frames): 204..226 on two-tick frames. No frame held two knocks. No frame dropped in any run |
| the VBlank's end (not claimed) | – | the FGT_PROFILE build's stamp, event 6, the marker row + the dense wall + SELECT every 150 frames (`v1_vblank.py`): the hook returns by **line 254** at the latest on NTSC (VBlank ends at 261) and on PAL (311); VBlanks that wrote a cone poke: 33 / 58, their latest line 244 / 254; 0 frames ran into the picture |

Not re-measured: the per-tick cone costs (`cone_cost.py`: 160 / 348 / 940 /
3,612..5,824 / 7,728..9,740 master clocks), the NTSC and PAL NORMAL scans
(237 / 262, 270 / 312), the race RAM figure.

## 7. The battery (D6, A10)

`p1_battery.py`: whole-image diffs of cartridge RAM, each changed byte named
by the block it is in (the claims' places from the symbol map). The owner's
two saves were read only; nothing of them is recorded here but counts.

| battery | boot 1: each career in RAM = the battery's bytes | after the first SAVE: bytes changed, by block | layout 6 = this build's seed at 11 levels | every other record kept | boot 2 + SAVE |
|---|---|---|---|---|---|
| the int29 fixture (careers in slots 0, 2) | yes, yes | saved career's revisit block 5; record block header 3; record block layout 6: 55; **no career block** | yes (all 11 differed before) | yes | **no byte changes** |
| owner's save 1 (an int26 `L` v1 block) | yes | revisit block 2; header 3; layout 6: 55; no career block | yes | yes | no byte changes |
| owner's save 2 (no per-level block: magic `FFFF`; an old `R` table) | yes | revisit block 2; header 4; every layout 66 (the block is built from seeds + the old table, as int26..int29 did) ; no career block | yes | n/a (there was no block) | no byte changes |
| virgin → this ROM's first save | – | block version `$81`, tables = the seeds, revisit magic `$81` | yes | – | – |
| a battery this ROM wrote | yes | none | yes | yes | no byte changes |

The fixture's saved career: revisit magic `$50` ('P') → `$81`, word 0
(layout 6) cleared, words 1..5 kept; the career not saved keeps its 'P'
block in the battery (it is migrated when it is next loaded and saved).
Nothing is written before a save (the tree's test holds the write counters;
re-run green). F4 (`p2_downgrade.py`): a block stamped `$9F` with a player's
record and a best on layout 8 loads intact (record 1234, best 2999 kept) and
is saved as `$81` — `fgsv_rec_older` (`fgt_save.asm:488-530`) treats "more
bits than mine" as older-with-nothing-new, and `@stamp` (`:450`) writes this
build's version; the revisit block likewise (`:958-1000`).

## 8. Test surface (`tests/test_fgt_newtracks.py`)

| test | reads | proxy? | cycle | note |
|---|---|---|---|---|
| `layout_6_is_a_new_circuit…` | tool definitions, generated `.inc` | n/a (no ROM) | – | a tools test, named as one |
| `every_layout_plays_one_of_the_six_race_songs` | the generated `FGT_LAYOUT<t>_SONGC` equates | **yes** — not `fgt_track_song`'s bytes in the ROM, not the song loaded | – | "plays" is `test_forge_gt_audio.py`'s to show (edited, not re-run here) |
| `an_int29_battery…`, `…before_the_level_tables…`, `the_owners_batteries…` ×2, `a_virgin_battery…` | work RAM's record tables and career as loaded; the write counters; **all of cartridge RAM after a save** | the RAM tables stand in for "what the menu shows" (the RECORDS page's text is not read); the battery is the output | boot → load → save → boot again (fixture only) → a best set (poked) survives | good |
| `the_events_page_names_runway_27` | BG3 text map in VRAM | no | all 12 events | one page of "every screen" |
| `a_layout_shows_its_circuits_sky` ×3 | VRAM CHR + both map halves, CGRAM, against the converter's files | no (destination bytes) | – | gradient planes, backdrop colour, the composed picture not read |
| `runway_27s_minimap_is_its_own_line` | VRAM CHR against the blob; the path against the picture those tiles make | partly: the cell map comes from the blob, not from VRAM | – | |
| `a_knocked_cone_is_plain_slab…` | VRAM map cell; two screenshots from one standing place; OAM + OBJ tiles in VRAM; the speed against a control run | no | knock; speed before / at / after | the car is placed by `put`; the knock is by the pad. The sound is not read |
| `a_cone_stands_again…` | VRAM map cell; screenshots equal; knock again | no | knock → out of the list → out of the window → back → knock | **every move between the stages is a `put` + settle: the driven path (F1's) is not exercised** |
| `the_map_and_the_list_never_disagree…` | every frame, the window in VRAM against the world, 2,400 frames | no | random stick; list overflow asserted | **the window less a 4-tile rim; the car never leaves the place** — the two things F1 needs. The SELECT part checks only that listed cells are plain |
| `no_line_of_cones_can_be_crossed…` | the converted floor through `cone_check.py` | a Python restatement of the kernel's rule — with a failing arm (side points removed: thousands missed) | – | backed by the next test |
| `crossing_a_cone_wall_at_speed…` | the knocked list, then the VRAM cell | list first (state), VRAM after | 8 headings | `put` + a poked speed |
| `a_cut_is_never_quicker…` ×7 | race ticks, CAR_WP; OFF COURSE's sprites in OAM and their tiles in VRAM against the sheet; the rescue's place | the rule's own state (it is the output) | cut → banner → rescue → the corner driven after all | the baseline is a centre-line driver; only far cuts are tried: the name is wider than the surface (the audit's lines in §5.b fill it in) |
| `a_wide_line_inside_the_cones…` ×2 | CAR_LOST, the banner in OAM every 16th frame, the car's distance from the path | no | a whole lap, both sides | at 0.8 of the advised speed, 40 off the line (the audit's laps at 56 off, at pace: §5.b) |
| `runway_27s_rival_lines_keep_to_the_slab…` | the line blobs against the floor | no emulator: where rivals DRIVE on layout 6 is not observed by a test in this module | – | the whole-race tests on event 6 (`test_forge_gt_max_modes.py`, not re-run) cover it |
| `a_cone_and_the_cells_round_it_are_road_under_the_car` | `CAR_SURF`, `US_SRAW` | **yes** — the claim is physics, sound and dust; the assertion is two variables | four places | the knock test's control run is the behaviour's evidence |
| `a_lap_of_runway_27_streams_its_own_floor` | every second, each visible tile in VRAM against the world; pad only | no | from the grid to the line's second crossing | needs one knock; once a second |

Not pinned by any committed test: event 6's PAL frame budget (a tool run),
the VBlank's end with pokes (a tool that does not visit event 6), the knock's
sound, the far-rescue floor.

## 9. Deviations and ambiguities

| deviation | severity | recommendation |
|---|---|---|
| **The waypoint box is an octagon on a strict layout** (spec: "reach = half width + 12", a square) | LOW | **accept** — it is what D2 means; the square let Hangar Row's chord count. Verified: lines held 90 / 115 off the centre round a corner are fetched back |
| **Two map-cell pokes a VBlank** (the spec's wording suggests one) | LOW | **accept** — the VBlank ends by line 254 with them in it |
| **A 28-B NMI stub in ROM0** | LOW | **accept** — ROM0's net is +157 − 158 B, inside the ≤ 200 B budget; A8 I16, programs its own VMAIN / VMADD; the one hook after it that writes VRAM programs its own (`fgtc_nmi`, `fgt_cars.asm:1124`; `fgtk_nmi` writes none) |
| **`SURF_CNEAR` = 10, a converter mark on road cells touching a cone** (not in §4's interface) | LOW | **accept**; add it to the spec's §4 (it costs the airport 18 tile ids; no other layout has cones) |
| **Entries leave the list 56 tiles from the window's centre and the cone is poked back while still in VRAM** (D1: "dropped when its cell has left the window"; "no streamer change" kept) | MEDIUM | the put-back is what makes **F1**: **fix** as in §4. The radius itself is sound (beyond the 46-tile view) |
| **One entry looked at a tick** | LOW | accept (D1's own words) |
| **The list is not cleared at a rescue** | LOW now, MEDIUM for phase 2 | **accept** for a sliding window; **must change** with the forced-blank reseed (note 2 at the top) |
| **A cone is road to every car whether or not it is listed** (D1: "a listed cell reads as road") | LOW (silent) | accept — nothing reads an unlisted cone as anything else; simpler and equivalent |
| **PRO TROPHY 1 is five laps; NORMAL stock 2nd in 271.1 s (1.1 s over the band); HARD stock 3rd (xfail)** | LOW | **defer** to phase 2's balance pass. (NORMAL re-run here: 2nd in 271.1 s, 2.25 s behind — as claimed. HARD not re-run.) |
| **Phase 1 reseeds / clears layout 6 only** (D6 says 6..10) | – | by design (`WIRED`); phase 2's flip migrates a phase-1 battery again for 7..10 — covered by the version scheme, see F4 for the other direction |
| **The HUD sheet grew 1,024 B** (D7 lists the sky claims only) | LOW (silent) | accept — no window claimed; say so in D7 |

Ambiguities the implementer resolved, and whether the resolution matches the
spec's intent: the shape of the reach (octagon — yes); what "the layout's
plain tile" is (the one tile wholly in `slab_plain*`, enforced by the
converter — yes); what the gate does to the lost-line seek (look-ahead 3,
reach 76: no seek — yes); how an older battery is told from a newer one
(`$80 | mask` in the version byte, the checksum seeded with the block's own
magic — yes, but for F4); which song RUNWAY 27 plays (the spec's proposal);
the cone's sound (`car_contact` under the impact sounds' gap — within
"an existing sound effect").

## 10. 65816 review of the new and changed code

Read against every arrival, with `make width-check` clean (0 findings, 591
contracts).

- **`fgt_cones.asm`** (681 lines). Every label reached by a branch carries
  `.a16 .i16` (the NMI stub `.a8 .i16`) and every arrival agrees: the two A8
  windows in far code are `fgtn_row`'s bank byte (`sep` / `sta` / `rep`,
  `:418-422`) and `fgtn_knock`'s sound call (`:514-519`); `@quiet` is reached
  in A16 from both sides. Stack: `fgtn_knock`'s `pha pha phx … plx pla pla`
  (6 bytes, one width) round `fgtn_drop`; `fgtn_drop`'s `phx … lda 1,s … plx`
  on both exits; `fgtn_push` and `fgtn_stage` `pha` / `pla` once each on
  every path; `fgtn_poll` tail-calls `fgtn_drop` with nothing pushed.
  `fgtn_tick_far` is the only `jsl` entry and ends `rtl`; everything it
  calls is `jsr` inside FARCODE; the one call back to ROM0 is
  `jsl ::fgt_sfx_l` (a `jsr Tad_QueueSoundEffect` / `rtl` thunk,
  `main.asm:580`), in A8 as TAD wants. `rom0-check` decoded it (109 `jsl`
  entries checked for `rtl`).
- **The NMI stub** (`:102-123`): A8 I16; clobbers A, X, Y (the core's);
  writes VMAIN 0, VMADD and one byte to `$2118` a poke, the older first;
  clears the count as a word through Y. It runs only on a frame the loop
  armed (`sm_nmi_hook`), after `fgts_nmi`; the tick stores the count last and
  never restages while it is non-zero (`:637-640`), so a VBlank cannot see a
  half-written pair. It touches no DMA register. (Its ordering after the
  drains is F1's other half.)
- **Word reads of byte tables** (`lda [<RC_PTR], y` / `and #255`, `:343`,
  `:395`; `fgsv_newbit`, `fgt_lparam_tab`): the stray high byte is masked
  before use in every case; the byte past a world chunk's end is ROM or the
  low-RAM mirror at offset `$0000` of the next bank, never a register.
- **`fgtr_lparam`** (`fgt_race.asm:617-678`): one A8 window for the hardware
  multiplier under the scene's enter (NMI masked: the handler cannot use the
  multiplier under it); three `nop`s before the product is read.
  **`fgtr_track`**'s octagon (`:2490-2513`): all A16; `RC_T`, `RC_SGN`,
  `RC_ACC`, `RC_SCL` are written before they are read on every path
  (`fgtn_tick_far` clobbers them, as its contract says, before
  `fgtr_track` runs).
- **`fgt_save.asm`**: all A16 I16; `fgsv_rv_read_far`'s `pha` of the mask is
  popped on both the bad-checksum and the good path; `@clr`'s inner
  `pha` / `pla` is balanced.
- **Literals**: only PPU / CPU ports (`$2115-$2118`, `$4202/3`, `$4216`) and
  assert bounds; every RAM and ROM address is the allocator's. The cones'
  state is low work RAM by assertion (`:83-84`).
- **Uninitialised RAM**: none read (the detector, §5.a). `fgtn_arm` runs
  inside `fgtr_arm_far` under the scene's enter before the NMI is unmasked.

Observation, not a defect: `US_SRAW` is shared by all six cars' surface
reads (note 3 at the top).

## 11. What was not verified

- `make bare-check`; the NTSC and PAL NORMAL frame scans; `cone_cost.py`'s
  per-tick costs; the race-RAM and allocator-total figures in HANDOFF §6.
- The races' places beyond the one NTSC sweep in §3 (HARD's stock 3rd, the
  ceiling runs); `test_forge_gt_max_modes.py`, `test_forge_gt_rubberband.py`,
  `test_forge_gt_audio.py`, `test_forge_gt_lines.py` and the other edited
  whole-race modules were not re-run.
- F1 on PAL by observation; F1's frequency in play (estimated, not counted).
- A rival shoved through a cone line; F6 (the wrong way inside the corridor)
  on the emulator.
- The sky's gradient and backdrop on layout 6 against their files; the
  minimap's cells on the text layer; the knock's sound in the audio CPU.
- A second emulator: nothing here is claimed to be an emulator quirk.
