# SUPERFORGE GT — five new circuits, phase 2 (the other four, the profiles, the water): audit-1

> **Complete.** Two independent auditors on the same clean build. The first
> was stopped part-way at the owner's request and handed over
> (`~/gt_resume/newtracks/audit_p2/STATE.md`); the second
> finished every item. Rows are marked **(re-verified)** where the second
> auditor re-ran them, **(inherited)** where they are the first auditor's
> observations taken as written, and **(new)** where the second auditor did
> them for the first time. Neither auditor wrote any of the code under audit.

- **Under audit:** `5f7479df` (the tip of `claude/fgt-nt-engine` after phase
  2; phase-1 tip `a9dce865`, sprint base `8cf228b8`, int29 `2b5b650f`). Spec:
  `docs/fgt/newtracks_spec.md`.
- **Auditor:** an independent agent, 2026-12-07. Research only: no code was
  changed; this report, the audit-2 report beside it and one section of
  `docs/fgt/dx_paper_cuts_newtracks.md` are the audit's only files in the tree.
  Probes, logs and pictures are outside the repo:
  `~/gt_resume/newtracks/audit_p2/` (`probes/`, `logs/`,
  `probes/out/`, `evidence/`).
- **ROM audited:** a clean build of `5f7479df`: 6,291,456 B, md5
  `6cdcd0e544cef914a526ead1568ebd6e` — **not** the image the implementer
  delivered (`f440e6b8…`): finding P1.

## Verdict: FINDINGS — remediation needed (one HIGH, one MEDIUM, two LOW–MEDIUM, two LOW test defects)

Phase 2 does what the spec asks wherever the audit measured it on the clean
build: the five circuits race on both consoles within the frame bar, the old
circuits race pixel for pixel as at int29, the water always costs and never
gains, ice and cobble behave as specified and tyres are worth more on them, no
cut pays on any new circuit, the battery is right. Six things need fixing
before this is shipped. **P1:** the delivered ROM is not the commit's.
**T1 / A2-1:** a streamer defect the new PAL tests expose. **W1:** START
during a fade pauses on a black screen. **G3:** the self-driving car falls
into the dam after the flag. **T2 / T3:** test defects. The rest are
accepted or deferred to the play / balance pass. Ranked:

| id | severity | finding | recommendation |
|---|---|---|---|
| **P1** | **HIGH** | **The delivered ROM is not what the commit builds.** `f440e6b8` differs from a clean build (`6cdcd0e5`) in 3,037 bytes: ICE MIRROR's and SEVEN ARCHES' advised speeds (348 B of `fgt_paths.bin`), their rival lines (2,650 B of `fgt_lines_cell.bin`), 31 B of record seeds, the checksum. Cause: `Makefile` rules `$(FGT_TRACKS)` / `$(FGT_LINES)` lack `tools/fgt/gen_game_data.py` (and `trackgeom.py`) as prerequisites; the two blobs in the delivered image are byte for byte the ones commit `4d6a99ef` builds, i.e. from BEFORE the grip slopes changed (`2ad8db91`). Every number measured on layouts 7 and 10 was measured on that image | **fix** the two rules; rebuild clean; re-measure events 7 and 10 (solo laps, fields, seeds, frame scans, tyre ratios, cut probes); replace the delivered image. On the clean build `test_fgt_tools.py` has three reds beyond the known one, all on these two events' fields (§2). The scans, tyre ratios and cut probes are re-measured here; fields and seeds are the balance lane's. §1 |
| **T1** | MEDIUM (test) / LOW (player) | Two cone regression tests RED under `SF_REGION=pal`. **Cause established (new):** a streamer defect latent since int29: a slice-limited frame stages the caught-up axis's new edge over the camera's span, not the window's (`fgt_stream.asm:340-344`, `:151-175`), leaving the window's corner holding the tile from 128 cells away. It is gone the next frame unless the centre steps back one tile on the lagging axis first; the audit constructed that step: the cell stayed wrong 300/300 frames standing and was **on screen for 162 frames** once the car turned to it. Never seen to happen on its own. = audit-2 A2-1 | **fix the streamer** (stage over the window the walk leaves); the PAL tests then pass unchanged. audit-2 §A2-1 |
| **W1** | LOW–MEDIUM | **START during a fish-out or a reseeding rescue pauses on a dark or completely black screen.** Re-verified on both consoles and both layouts (32 cases, new): at ticks 8..10 the paused picture's mean is 0..6 of 255 (tick 9: forced blank, 0 / 0), the panel invisible; ticks 5..7 and 12 dim. The game is paused and the menu works blind; the second START resumes cleanly in every case (the car put right, 0 wrong cells, brightness back) | **fix**: refuse START while `US_FISH` is non-zero (or pause at full brightness and restore the fade's level). §5.a |
| **G3** | LOW–MEDIUM (new) | **The self-driving car falls into the dam after the flag.** On a whole NTSC HARD race the player's car driving itself home (`fgtr_ai`) ran into the reservoir 5 s after the flag: under the FINISH banner the screen fades to black, the car is put back, one NMI is lost (the scan's one dropped frame). Deterministic on replay; photographed. The water rule does not look at `US_PHASE` | **fix**: no fish-out after the flag (gate `fgtw_tick` on `US_PHASE` = 1), or keep `fgtr_ai` off water. §8 |
| **T2** | LOW (test) | `test_every_tick_on_cobble_and_ice_follows_the_model` cannot pass on PAL: it compares one frame with one model tick; all five rows (the tarmac control too) fail at tick 3 on the first two-tick frame. The kernel does follow the model on PAL (the audit's own run: 1,651 PAL frames, 0 mismatches, a two-tick frame taken as the model twice) | **fix** the test (step the model by the frame's ticks) or mark it NTSC-only |
| **T3** | LOW (test) | `test_the_same_corner_needs_an_earlier_brake_on_cobble` measures a straight-line stop, no corner (name ≠ assertion); `test_a_rival_pushed_at_the_water…` pushes nothing (a parked car is passed) and verifies the replacement design, not A7's clause | rename, or add the corner / a push. §4 |
| **C1** | LOW (open, corroborates the implementer's item 3) | At the Threshold a line THROUGH the inside cones does not lose: class car, 73 texels inside at the apex, 2 cones knocked: 208 ticks against 209 for the audit's clean line (40 inside, 0 cones). Lines that knock 4..5 cones lose 21..41 ticks; the fastest car's clean line wins by 15+ | for the balance / play pass: one more scrub step, or the reach's 12-texel pad. §5.e |
| **M1** | LOW | `fgth_dot_px`: a car left of / above a zoomed minimap's origin is drawn at the map's LAST pixel, not its first (the `and #FGT_WORLD_MASK` wrap; the comment says "held at the map's last pixel" for any car outside). Only a car far off RUNWAY 27's course can get there. Seen (new): rivals parked off the circuit by the harness are drawn outside the map box, at its top-right corner, on four circuits | accept or clamp at 0 |
| **G2** | LOW (new) | The ICE MIRROR pack, sliding in the Carousel (constructed), reaches 295 of 312 PAL lines, one line under the 296 bar (the scan's own worst is also 295) | note for the balance lane: a denser pack there could tip it; re-scan after field changes. §8 |
| **R1** | LOW (new; not a regression) | The stuck rule's rescue on the layouts that do not reseed shows stale FAR floor for 11..12 frames (36 of ~2,400 visible tiles at worst on ICE MIRROR, 182 on SEVEN ARCHES). The old circuits do the same (SUNSET BAY: 77, 8 frames): int29's eased rescue | defer to the play pass; the new reseed could serve every layout. §10 |
| **G1** | INFO (new) | A fish-out or a reseed is one lag frame under forced blank; `frame_scan` counts it as dropped, and no test pins those frames | accept (by design); teach the scan a `blank` class. §8 |
| **H1** | INFO | In the fish-out's hold the car is lit, on the road, and the throttle is dead for 104 ticks (1.7 s) with nothing on the screen saying why | fresh-eyes pass |
| **S1** | INFO (known) | `test_fgt_sky_convert[8]` is red as the implementer says (`the seam line's fog is too faint: [2, 0, 1]`, 3 < 6): the art lane's | – |

Audit-2's A2-2 (knocked cones stand again in view after a rescue / an
eviction) and A2-3 (the full list's refusal) are phase-2 behaviour too: see
that report.

**For the balance lane, now:** (1) P1 — if its tree's `build/` was not made
from scratch after `2ad8db91`, its ROM has the stale lines and advised speeds
for events 7 (SEVEN ARCHES, layout 10) and 10 (ICE MIRROR, layout 7): delete
`build/assets/fgt/fgt_world.bin` and `fgt_lines_cell.bin` (or `make clean`),
rebuild, expect md5 `6cdcd0e5…` at `5f7479df`. On the stale image SEVEN
ARCHES' advised speeds are 3.4 % too high on average (up to 7.2 %) and ICE
MIRROR's 5.7 % too low (up to 8.4 %): "the bracket's drivers run wide on SEVEN
ARCHES" and the `tidy` driver are very likely that artefact, and
`solo_laps.json`'s rows for layouts 7 and 10 are the stale image's. (2) The
cone's quarter still lets a two-cone line tie the clean one at the Threshold
with the class car (C1). (3) On ICE MIRROR the snow inside every arc costs the
fastest car 11..75 % of the corner's time — no cut there needs a rule. (4, second auditor) The first valid numbers for events 7 and 10 on the
clean build: PAL HARD worst lines 263 / 295 of 312, NTSC 235 / 233 of 262;
tyre worth 1.94× / 3.28× tarmac's; the sweep driver 2nd on both in whole
races on both consoles, 0 % off the road, no rescue. (5) GREYWALL DAM: the
sweep driver holding the advised speed falls into the reservoir at waypoints
108..110 and 148, four times a race on both consoles (§5.g) — look at the
advised speeds there before judging the dam's field. (6) ICE MIRROR's pack
sliding in the Carousel reaches 295 of 312 PAL lines: re-scan after any field
change there (G2).

---

## 1. Rebuild, gates, budgets (A1) — and the ROM that was delivered

`make forge_gt` in a clean worktree at `5f7479df` (no `build/` before it): exit
0, `build/forge_gt.sfc` 6,291,456 B, **md5 `6cdcd0e544cef914a526ead1568ebd6e`
— not the claimed `f440e6b8c072e9db2168c538b2e42c8e`** (finding P1 below).
Every emulator observation in this report is on the clean build `6cdcd0e5`
(its FGT_PROFILE link: `f84e2702…`), on the lockstep `Machine` with its default
power-on seed, unless a line says otherwise.

`make width-check cleanroom map-check register rom0-check time-check
rom-unbacked`: all exit 0. Summary lines, verbatim:

```
width_lint: 0 finding(s) across 299 file(s)
  contracts: 599 declared (597 routine, 2 macro); 2978 cross-file call-site width(s) compared across 456 declared callee(s)
  0 of them carry no contract — the declaration is MANDATORY there
cleanroom: swept 1621 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
cleanroom: clean (name tripwire only — NOT a completeness guarantee)
map_lint: 0 NEW finding(s) across 394 file(s); 1913 accessor call site(s) examined, 0 baselined
register OK: census matches the tree (209 dirs); demand lint reached 18/25 demand rows and found no contradiction
rom0-check: ROM0 31510 of 32704 B used (CODE 31510, RODATA 0); 1194 B free, margin 512
rom0-check: FARCODE 23225 of 32768 B used; 9543 B free
rom0-check: ok (1 unreachable site(s) noted)
rom0-check [FGT_PROFILE]: ROM0 31900 of 32704 B used (CODE 31900, RODATA 0); 804 B free, margin 512
rom0-check [FGT_PROFILE]: FARCODE 23225 of 32768 B used; 9543 B free
rom0-check [FGT_PROFILE]: ok (1 unreachable site(s) noted)
no_wallclock: 0 NEW finding(s) across 394 file(s); 0 grandfathered by the baseline
rom-unbacked OK: backed arm accepted, unbacked arm refused (plain +
        templated claims named, declared backed_by honoured) —
        rom-claim backing gate intact
```

`make bare-check` was not run (the spec asks it of the delivered tip).

| budget | claimed | recomputed here |
|---|---|---|
| ROM0 free, normal / FGT_PROFILE (margin 512) | 1,194 / 804 | 1,194 / 804 |
| FARCODE free | 9,543 | 9,543 |
| ROM free (allocator) | 45,966 | 45,966 (`build/fgt/allocation_report.txt`: 6,179,954 of 6,225,920) |
| race scene work RAM / direct page | 6,745 / 255 of 256 | 6,745 / 255 of 256 |
| rival lines: cell blob / station blob | 32,404 of 32,768 / 42,496 | 32,404 / 42,496 (`build/assets/fgt/fgt_lines_cell.bin`, `fgt_lines_st.bin`) |
| new ROM0 code (spec: ≤ 200 B net) | +15 − 80 + 48 (strings) = −17 | ROM0 used 31,527 (phase 1) → 31,510 |

### P1 (HIGH) — the delivered ROM is not the commit's

The image the implementer measured and delivered (`f440e6b8`, the copy in the
builds folder) differs from a clean build of `5f7479df` in 3,037 bytes, all of
them ICE MIRROR's (layout 7) and SEVEN ARCHES' (layout 10) baked data:

| where (file offset) | blob | bytes differing |
|---|---|---|
| `$584605..`, `$586415..`, `$58658D..` | `fgt_paths.bin`: the advised-speed byte of 165 of layout 7's 172 path records and 182 of layout 10's 215 (and one flag byte) | 348 |
| `$564DB8..`, `$566909..` | `fgt_lines_cell.bin`: the rivals' baked lines of the two layouts | 2,650 |
| `$3E8049..` | the record seeds (rec_seeds follows the lines) | 31 |
| `$FFDC`, `$40FFDC` | the header checksum | 8 |

**Cause, proved.** `2ad8db91` (15:58) changed the cobble's and the ice's grip
slopes in `tools/fgt/gen_game_data.py` `PROFILE`. The converter's advised
speeds and the line bake read that table (`tracks_convert.py:338`,
`lines_bake.py:320` → `trackgeom.ref_scale` → `gen_game_data.ref_a_lat_p`), but
the Makefile's rules for `$(FGT_TRACKS)` and `$(FGT_LINES)` (`Makefile:2081-2103`)
do not list `tools/fgt/gen_game_data.py` (nor, for the tracks, `trackgeom.py`)
as prerequisites — so in the implementer's tree neither blob was rebuilt after
the change. A scratch worktree at `4d6a99ef` (the commit before the slope
change) builds a `fgt_paths.bin` and a `fgt_lines_cell.bin` that are found
WHOLE, byte for byte, inside `f440e6b8`; the clean build's are not in it.

**What the stale image is.** Its kernel has the new grip tables (cobble
`0.0117 + 0.0027 g`, ice `0.0025 + 0.0019 g`); its advised speeds and rival
lines for the two profile layouts are baked for the DRAFT tables (`0.019 +
0.0026 g`, `0.008 + 0.0012 g`) at the reference car's grip (13.6). Against the
clean build: SEVEN ARCHES' advised speeds are 3.4 % too high on average (up to
7.2 %) — the rivals' lines are for a grippier road than the cars have — and
ICE MIRROR's 5.7 % too low (up to 8.4 %).

**What follows.** Every number of the implementer's on layouts 7 and 10 —
`solo_laps.json`'s rows there, both events' fields, the record seeds, the tyre
ratios (1.97 / 2.55), the frame scans of events 7 and 10, the cut probes, the
A9 rows, "the bracket's drivers run wide on SEVEN ARCHES at GRIP 10" and the
`tidy` driver that was added to measure round it — was measured on an image the
tree does not build. The scripted drivers steer by the path's advised speeds
(`field_sweep.pad_for`), so on the stale image they were told to corner faster
than the cobble allows. Layouts 6, 8, 9 and the first circuits are byte-identical
in the two images; numbers measured there stand.

**Recommendation: fix** (a two-line Makefile change: add
`tools/fgt/gen_game_data.py tools/fgt/gearing.py tools/fgt/trackgeom.py` to
both rules; `test_fgt_tools` or the build could also assert the path blob
against `ref_scale`), rebuild clean, re-measure events 7 and 10 (solo laps,
fields, seeds, frame scans), and replace the delivered image. The orchestrator
was told during the audit; a clean image (`superforge_gt_nt2c_6cdcd0e5.sfc`)
was in the builds folder before this report was written.

## 2. The claimed tests, re-run (clean build; one module a process)

```
tests/test_fgt_newtracks.py  (NTSC, whole)
======================= 40 passed in 1153.45s (0:19:13) ========================

tests/test_fgt_newtracks2.py  (NTSC, whole)
======================= 26 passed in 1498.33s (0:24:58) ========================

SF_REGION=pal tests/test_fgt_newtracks2.py -k "water or fish_out or rival_pushed or far_rescue or without_strict or follows_the_model or on_ice or earlier_brake"
tests/test_fgt_newtracks2.py::test_falling_in_the_water_always_costs_seconds_and_never_gains_ground PASSED [  7%]
tests/test_fgt_newtracks2.py::test_the_fish_out_is_a_fade_a_reseeded_floor_and_a_held_car PASSED [ 15%]
tests/test_fgt_newtracks2.py::test_a_rival_pushed_at_the_water_stays_on_its_line PASSED [ 23%]
tests/test_fgt_newtracks2.py::test_a_far_rescue_on_runway_27_fades_and_leaves_no_stale_tile PASSED [ 30%]
tests/test_fgt_newtracks2.py::test_a_rescue_on_a_layout_without_strict_gates_or_water_is_what_it_was[sunset-bay] PASSED [ 38%]
tests/test_fgt_newtracks2.py::test_a_rescue_on_a_layout_without_strict_gates_or_water_is_what_it_was[maple-knot] PASSED [ 46%]
tests/test_fgt_newtracks2.py::test_every_tick_on_cobble_and_ice_follows_the_model[cobble-meridian] FAILED [ 53%]
tests/test_fgt_newtracks2.py::test_every_tick_on_cobble_and_ice_follows_the_model[cobble-pico+tyres] FAILED [ 61%]
tests/test_fgt_newtracks2.py::test_every_tick_on_cobble_and_ice_follows_the_model[ice-aegir] FAILED [ 69%]
tests/test_fgt_newtracks2.py::test_every_tick_on_cobble_and_ice_follows_the_model[ice-meridian+tyres+brakes] FAILED [ 76%]
tests/test_fgt_newtracks2.py::test_every_tick_on_cobble_and_ice_follows_the_model[tarmac-meridian] FAILED [ 84%]
tests/test_fgt_newtracks2.py::test_on_ice_the_car_goes_where_it_was_going_and_comes_round_late PASSED [ 92%]
tests/test_fgt_newtracks2.py::test_the_same_corner_needs_an_earlier_brake_on_cobble PASSED [100%]
E   AssertionError: tick 3: from SPD 9 H 16384 VD 16384 SURF 0 joy 8000 the model gives {'SPD': 14, 'SPF': 199, 'H': 16384, 'VD': 16384}, the ROM {'SPD': 19, 'SPF': 180, 'H': 16384, 'VD': 16384}
============ 5 failed, 8 passed, 13 deselected in 241.16s (0:04:01) ============

SF_REGION=pal tests/test_fgt_newtracks.py -k "knocked_cone or stands_again or left_behind or never_disagree or crossing_a_cone_wall or pad_script"
====== 2 failed, 2 passed, 1 skipped, 35 deselected in 102.46s (0:01:42) =======      (detail: audit-2, F3)

tests/test_fgt_tracks.py
============================= 86 passed in 47.07s ==============================
tests/test_fgt_sky_convert.py
E   AssertionError: the seam line's fog is too faint: [2, 0, 1]
FAILED tests/test_fgt_sky_convert.py::test_blob_sizes_and_fields[8]
========================= 1 failed, 44 passed in 6.35s =========================
tests/test_fgt_records.py -k "migrates or valid_level_block or virgin_battery"
================= 5 passed, 35 deselected in 73.00s (0:01:13) ==================
```

The whole-module NTSC runs include the ten `test_the_start_of_a_new_event_fits_its_frame`
cases (events 6..10, PAL and NTSC, HARD, the first 40 s): all green on the
clean build — no frame dropped, PAL's worst ≤ 296 (the values are printed by
the test and were not captured). NOT re-run: `test_fgt_revisits.py`,
`test_forge_gt_audio.py`, `test_forge_gt_lines.py`.

Run by the second auditor on the clean build (new; logs `logs/pt_tools.log`,
`logs/pt_laptimes.log`):

```
tests/test_fgt_tools.py
FAILED tests/test_fgt_tools.py::test_every_field_is_the_designers_own - Asser...
FAILED tests/test_fgt_tools.py::test_every_field_strings_out_behind_its_leader
FAILED tests/test_fgt_tools.py::test_every_pole_car_keeps_the_owners_rules_on_the_measured_laps
FAILED tests/test_fgt_tools.py::test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road
=================== 4 failed, 19 passed in 643.06s (0:10:43) ===================

tests/test_forge_gt_laptimes.py
======================= 12 passed in 1003.04s (0:16:43) ========================
```

The implementer reported ONE known red here (`the_lap_table…`: PINE RIDGE's
HALCYON C, pre-existing). On the clean build three more are red, and all three
name only **PRO TROPHY 2 (layout 10, SEVEN ARCHES) and WORLD GP 2 (layout 7,
ICE MIRROR)** — the two layouts whose baked data the delivered image had
stale (P1): the catalogue's fields for those two events are not what the field
designer gives from the commit's own data (`every_field_is_the_designers_own`),
two fields do not string out behind their leader, two pole cars fall outside
their windows (PRO TROPHY 2 HARD: pole 59.87 against 57.53..58.01; WORLD GP 2
NORMAL: 41.77 against 44.42..44.62). Very likely P1's consequence seen in the
tree's own tests (the two events' fields were set against the stale image); not
proved by running the tests on the stale image.
For the balance lane (which owns the fields); not a separate finding.
Note that every test module in the implementer's tree ran against the stale
image (P1) and its stale `build/assets`; the numbers above are the first on
the commit's own build.

## 3. Acceptance criteria and decisions

| | verdict | evidence |
|---|---|---|
| **A1** build, size, gates | ✓ size and gates (inherited); **✗ the delivered md5** (P1; the second auditor's tree built `6cdcd0e5` again: re-verified); bare-check not run | §1 |
| **A2** twelve events run and finish, rivals finish, a scripted driver completes | **partial** (new): events 6..10 raced whole on NTSC and PAL, every one finished, every rival raced to the end; the scripted driver is NOT clean on GREYWALL DAM (four fish-outs a race) or MAPLE KNOT (7..8 % on grass). Events 0..5 and 11: raced 300 frames only, identical to int29 | §5.g, §5.f |
| **A3** no frame over budget; streaming holds | **partial** (new). Whole races, HARD, both consoles, events 6..10: PAL worst 289 / 263 / 276 / 269 / 295 of 312, NTSC 238 / 235 / 231 / 234 / 233 of 262, 0 dropped before the flag — **but one NTSC frame dropped after the flag on GREYWALL DAM**, a fish-out on the victory run (G3). Constructed worst cases: 295 (ICE MIRROR slide in the pack: one line of margin, G2), a fish-out / reseed is one lag frame on a black screen (G1). Streaming: a lap at the event's FASTEST car (AEGIR LM, every part) on all five layouts, every frame all 16,384 cells: **0 wrong** (new); RUNWAY 27 on PAL with the class car: 0 (inherited); A2-1's corner (PAL, constructed) | §8, §5, audit-2 |
| **A4** own name / sky / minimap / records at 11 levels / best | ✓ name on EVENTS (test; the pause and results screens name no track — read on all five, new); ✓ sky: tests + the cold-read, every strip looked at (§6); ✓ minimap: the dot on the line at 16 places a lap on all five (new); ✓ records and bests (§9); the results page shows the circuit's own record row (new). Layouts 0..5 and 11 race pixel-identical to int29 (new) | §5.f, §6, §9 |
| **A5** cones | ✓ (tests, NTSC) with audit-2's F1 verified (inherited); PAL: T1 — the cause is the streamer, not the cones (new) | audit-2 |
| **A6** gates | ✓ the implementer's cuts (tests, green); C1 at the Threshold (inherited) | §5.e |
| **A7** water: 3–4 s | ✓ by the implementer's test (NTSC and PAL green); the car first moved 121..132 ticks after the splash in the audit's 69 plain NTSC cases | §5.a |
| **A7** never gains ground | ✓ NTSC (61 + 8 + 8 cases: put back 0 or 1 waypoint behind, never ahead; the lap never counted twice) (inherited); ✓ PAL, the fixed probe re-run: 24 of 24 fell in, 0 or 1 behind, never ahead, first lit frame 0 wrong, the lap counted once (re-verified) | §5.a |
| **A7** no stale tile | ✓ first lit frame 0 of 16,384 in every case; 300 frames after: 0 | §5.a, audit-2 F2 |
| **A7** "a rival pushed in is reseated" | **✗ not built** (deviation: rivals have no water code; the argument is that they cannot get there). The audit's push probe (new, thinned and run: NTSC NORMAL and PAL HARD, 100 s each on the causeway) could not push one: **0 contact frames**; no rival on water, none fetched; the nearest a rival's centre came to water was 15.6 texels. Also no rival ever on water in ten whole races (§5.g) | §5.a, §10 |
| **A8** ROM = model tick for tick | ✓ NTSC (the tree's five rows; the audit's own slides on ice, 1,684 ticks, 0 off) (inherited); ✓ PAL on ice (inherited); ✓ cobble, two whole laps, 3,801 ticks, 0 off (new) | §5.b, §5.c |
| **A8** tyres worth ≥ 2× on ice, ≥ 1.3× on cobble | ✓ (new, the first valid measurement): RACE COMPOUND worth 2.39 % on RUNWAY 27, 4.64 % on SEVEN ARCHES (**1.94×**), 7.83 % on ICE MIRROR (**3.28×**), the audit's own driver | §5.d |
| **A8** the ice car never unrecoverable | ✓ 29 abuses, worst recovery 8.9 s (a deliberate reversal), otherwise ≤ 6.3 s; the nose never led by more than 45.0° | §5.b |
| **A9** | balance out of scope; ✓ "every rival finishes / every event completable by a scripted driver" on NTSC and PAL (new) — with the dam's four fish-outs a race for the scripted driver (not clean) | §5.g |
| **A10** battery | ✓ | §9 |
| **A11** cone gone while in view | ✓ between rescues; not across one (audit-2 A2-2) | – |
| **A11** water always costs seconds | ✓ | §5.a |
| **A11** ice: goes where it was going, comes round late | ✓ (the tree's test + §5.b) | – |
| **A11** cobble: an earlier brake | ✓ (new): the Arch Gate, the same car and corner, cobble against tarmac rows: corner speed 594 against 700, the latest brake 100 texels before the turn-in against 75 | §5.c |
| **D1** cones | ✓ with deviations (a quarter of the speed; the list's rule) | audit-2 |
| **D2** strict gates | ✓ (unchanged since audit-1; the rescue now reseeds) | – |
| **D3** flat ribbon, no crossing (MAPLE KNOT) | ✓ offline (inherited): no reachable cell lets the seek's first hit be 4 or more waypoints on; ✓ on the emulator (new): held against eight medial hedges and driven along them, 10 s each, `CAR_WP` never more than 1 ahead, no jump | §5.e |
| **D4** water | ✓ with deviations (120 ticks; no rival reseat; no shimmer) | §5.a, §10 |
| **D5** profiles | ✓ in the kernel (asserts hold tarmac = the old immediates); the NUMBERS differ from the spec's draft (deviation) | §7, §10 |
| **D6** battery | ✓ | §9 |
| **D7** ROM | ✓ 6,291,456 B; `fgt_stats` claim 16,688 → 18,800 (the two grip tables and pace rows, as D7 says); no new window (read; the allocator's total 45,966 free) | §1 |

## 4. Test surface

`tests/test_fgt_newtracks2.py` (new, 26):

| test | reads | proxy? | cycle | note |
|---|---|---|---|---|
| `falling_in_the_water_always_costs_seconds…` | `US_TICKS` between two waypoints, clean and dunked; `US_FISH`; the car's place at the splash and after black | the rule's own state (ticks are the output) | 5 places, each once, from 70 % of the advised speed, the sweep's driver | **one speed, one heading, forward only**; "never gains ground" is the along-line distance between the splash and the put-back (≤ 2 texels), not the lap position |
| `the_fish_out_is_a_fade_a_reseeded_floor_and_a_held_car` | every frame: `US_SRAW`, `US_FISH`, the INIDISP **shadow**, position, speed, `US_RHOLD`; at the END the whole window in VRAM + the visible floor | **partly** — "the picture goes dark" is the shadow byte the NMI will commit, not a frame; "no cell is stale" is read once, ~130 ticks after black, not on the first lit frame | one fish-out from a standing start | named for what the user sees ("never a wrong tile"); the first lit frames and the composed picture are not read. The audit read them (§5.a): clean |
| `a_rival_pushed_at_the_water_stays_on_its_line` | every rival's position every frame against the floor's code, 40 s | no | the player PARKED on the line (re-`set` every frame), rivals go round | name says "pushed": nothing pushes — a parked car is passed. **Spec-mirror**: A7 asks "a rival pushed in is reseated"; the test verifies the replacement design (never on water) at one place |
| `a_far_rescue_on_runway_27_fades_and_leaves_no_stale_tile` | `CAR_LOST`, `US_FISH`, the shadow, position; at the end the whole window + visible floor + the list | as above (once, at the end) | one rescue; the car `put` at speed 600 off the course | the audit's driven rescues read every lit frame (§A-2 F2) |
| `a_rescue_on_a_layout_without_strict_gates_or_water_is_what_it_was` ×2 | position, speed, `US_FISH`, shadow for 6 frames after SELECT | no | SUNSET BAY, MAPLE KNOT | not the dam's / ice's / cobble's neighbours 7 and 10 (flags are the same class: fine) |
| `every_tick_on_cobble_and_ice_follows_the_model` ×5 | SPD, SPF, H, VD every tick vs `fgt_model.mirror`; `US_PHYS` vs the generator | no (the car's fields are the physics' output) | launch, sweeps, braking, handbrake, a stop, from the grid | the model's `Rows(profile=)` and the ROM's tables come from ONE generator (`gen_game_data.PROFILE`): agreement proves the kernel applies the table, not that the table is the design's. A tick with a wall is skipped; ≥ 300 needed |
| `on_ice_the_car_goes_where_it_was_going…` | H, VD, SPD every tick, ice and tarmac | no | one 12-tick input at one speed | good: the invariant in numbers |
| `the_same_corner_needs_an_earlier_brake_on_cobble` | position each tick to a stop | **name ≠ assertion**: it measures a straight-line stopping distance from 180 km/h (the brakes' eighths), no corner. The audit measured a corner (§5.c) | one stop each | rename, or add the corner |
| `no_corner_of_a_new_circuit_can_be_cut` ×3 | `US_TICKS` between two waypoints, tidy vs two straight-line cuts | the rule's state | every detected corner; class car; the sweep's driver | **gross cuts only** (aimed at a waypoint 1 and 3 past the corner, flat out): "no line over run-off" is wider than two chords; a cut that never arrives (`None`) passes. GREYWALL DAM not included. The audit's lines over the run-off: §5.e |
| `the_start_of_a_new_event_fits_its_frame` ×10 | `frame_scan.py`'s worst line and dropped count, first 40 s, pack driver, HARD | no | PAL + NTSC, events 6..10 | 40 s of a 4-minute race; no knock, fish-out or reseed frame in it (the black tick's lag frame is by design and unpinned) |

`tests/test_fgt_newtracks.py` (40; new or changed in phase 2):

| test | reads | proxy? | cycle | note |
|---|---|---|---|---|
| `layouts_6_to_10_are_five_new_circuits…`, `the_generated_song_rows…` | tool definitions, generated equates | n/a — named as generator tests now (audit-1 F3) | – | the song a layout PLAYS is `test_forge_gt_audio.py`'s (edited; not re-run here) |
| battery ×5 (`an_int29_battery…`, `…before_the_level_tables…`, `a_phase_1_battery…`, owner's ×2, `a_virgin_battery…`) | work RAM's tables and career as loaded, the write counters, ALL of cartridge RAM after a save | RAM tables stand in for the menu's text | boot → load each career → save → compare | good; the phase-1 fixture is a real phase-1-ROM battery |
| `the_events_page_names_every_circuit` | BG3 text map in VRAM, all 12 events | no | – | the one page that names a track (and the MUSIC TEST, which lists the six songs' circuits) |
| `a_layout_shows_its_circuits_sky` ×6 | VRAM CHR + map halves, CGRAM vs the converter's files | no (destination bytes) | – | gradient planes / backdrop / the composed frame not read (audit-1's note stands). The audit's cold-read: §6 |
| `a_new_circuits_minimap_is_its_own_line_and_the_dots_ride_it` ×5 | minimap CHR in VRAM vs the blob; OAM entry 18 at 6 waypoints | partly: the dot's expected pixel is the kernel's formula restated (asserted only as "a constant offset"); the map's CELLS come from the blob, not VRAM | player's dot only | rivals' dots and the cells on the text layer unread; the audit's screenshot check: §5.f |
| `a_knocked_cone_left_behind_in_every_direction…` | every frame, the WHOLE 128×128 map vs world + list; the list; speed | no | pad only from the grid; four axis legs; a lap on, the cone stands and is knocked again | **RED on the phase-1 kernel** (audit-2 F1): a real regression test |
| `the_audits_pad_script_leaves_no_phantom_cone` | the same + cell (197, 420) | no | the audit-1 script | RED on the phase-1 kernel. On this kernel the script is "a fixed pad sequence" (the scrub changed the trajectory): it no longer aims at the edge phase — said in its docstring |
| `the_map_and_the_list_never_disagree_through_a_careless_drive` | every lit frame, whole map vs world + list; listed cells plain; list ≤ 16 | no | driven to the Turnpad; random stick; then SELECT rescues | RED on the phase-1 kernel. Frames inside a fade are skipped (the picture is dark) |
| `a_line_just_through_the_inside_cones_never_pays` ×2 | `US_TICKS` between two waypoints, cones knocked | rule's state | 6 offsets × 4 speed factors, class car | "legal" lines (≤ 50 inside) may knock cones too; the one-cone clip that is quicker than a clean line (open item 3) is not asserted either way |
| `a_cone_stands_again…`, `crossing_a_cone_wall…`, cuts ×7, wide lines ×2, lines blob, surface words, driven lap | as audit-1 §8, with the F3 changes (driven / rimless / renamed) | – | – | unchanged in kind |

Changed elsewhere: `test_fgt_revisits.py` (events 7..10's sixteen target rows, **eight `xfail`** — recorded places with the scripted drivers on the STALE image, P1; not re-run), `test_fgt_tracks.py`, `test_fgt_tools.py`, `test_fgt_records.py`, `test_forge_gt_audio.py`, `test_forge_gt_lines.py` (designed-pass list emptied: nothing asserts a pass on the new events).

Not pinned by any committed test (second auditor's additions: the run home after the flag on GREYWALL DAM — G3; START during the fade — W1; the streamer's window under a slice-limited frame — A2-1, beyond the two cone tests that now trip on it): the fish-out's and the reseed's FIRST lit frame (floor and composed picture); a fish-out at speed / backwards / on a PAL two-tick frame / under pause; the full-list refusal (C2); a cut over run-off other than two chords; the VBlank's end line (measured by tool, needs the profiling build); the whole-race frame budget (tool runs).

## 5. The invariants, attacked on the emulator

Probes: `~/gt_resume/newtracks/audit_p2/probes/` (each
file's docstring is its method; `aud2.py` the shared checks; outputs in
`probes/out/`, console logs in `logs/`). All go through the tree's
`tests/fgt_newtracks.Race` on the lockstep `Machine`.

### a. "Falling in the water always costs seconds and never gains ground"

GREYWALL DAM's sides, from the converted floor (`probes/dam_floor.py`): of the
197 waypoints, the bridge (192..13) and the causeway (134..164) have water on
BOTH sides 28..38 texels off the centre line; everywhere else it is water on
the left (the reservoir) and the parapet on the right, 24..38 texels off.

`probes/w1_water.py`: the car is placed at rest on the centre line and driven
into the water by the pad (or placed at 1,100 = 4.3 texels a tick and steered
in). Every case logs where it went in, where it was put, the first lit frame's
whole window, the 300 frames after, a second fish-out, the LAP field.

| set | cases | result |
|---|---|---|
| the lap, NTSC: every 8th waypoint, both sides where water is reachable, slow and fast | 64 | 61 fell in (3 met the parapet first and slid along it); put back 0 or 1 waypoint BEHIND the place it went in in every valid case, on the centre line (0.0 texels off), facing along it (0.0°), on road or the start line; nothing solid or wet within 60 texels straight ahead; no second fish-out within 150 frames with the throttle held and the stick let go; **0 of 16,384 cells wrong on the first lit frame, 61 of 61**; the LAP field unchanged across every fish-out (a car that crossed the line and then fell in was not counted a second lap when it came by again) |
| against the lap (nose reversed, driven backwards along the course into the water), 6 places | 8 | the same: never ahead (0 / −1 waypoints), facing the course's way, first lit frame clean, 0 stale cells in the 300 frames after (3-frame rule) |
| throttle off throughout | 1 | the same; the car does not move |
| SELECT at tick 3 of the fade / at tick 12 | 2 | ignored; one sequence, 121 ticks to the first movement |
| SELECT in the hold (60 ticks left) | 1 | starts a second whole sequence (fade, rescue to the same waypoint, 120 ticks): the player's own doing |
| straight back in as soon as released | 1 | a second clean fish-out 55 frames after the release |
| **START (pause) at tick 4 / 9 / 12 of the sequence** | 3 | the race pauses and resumes correctly — **but the pause panel is shown at the fade's brightness: 9/15 at tick 4, 5/15 at tick 12, and at tick 9 the screen is forced blank: a paused, completely black picture** (finding W1) |
| the start: the stick hard over at the green, each side | 2 | fished out 52 / 81 frames after the green; put on the centre line 4 texels behind where it went in (right) / 46 behind (left; behind its own grid slot); LAP 0; the lap counts once afterwards |
| the final lap, driven across the line aimed at the water beyond it | 1 | the flag falls at the line (the car 33 texels off centre); the car then drives itself home without falling in. A fish-out AFTER the flag was not produced |
| the field racing, into the water 5.6 s after the green | 1 | no rival's position jumps; the nearest rival was 169 texels off (not "alongside": see the rival probe) |
| every frame photographed, splash to six frames past the fade (NTSC, PAL) | 2 × 30 | NTSC: picture mean 112, 109, 89, 75, 61, 46, 33, 18, **0, 0, 0**, 5, 24, 42, 59, 78, 95, 114, 136: the old place dimming, three black frames, the new place brightening. PAL: 112, 89, 75, 61, 46, 33, **0, 0, 0**, 5, 24, 42, 78, 96, 114, 136 (a two-tick frame skips a step). **No frame shows anything but the place the car was or the place it is put** (strip: scratch `probes/out/w3_shots_ntsc_strip.png`) |

**W1 reproduced (new, `probes/w4_pause.py`, logs `logs/w4_e{9,6}_{ntsc,pal}.log`,
pictures `probes/out/w4_e<e>_k<k>_<region>_paused.png`).** START pressed the
way a player presses it (held 4 frames) when the sequence is at tick k, the
game left paused 64 frames and photographed, START again; on GREYWALL DAM
(a fish-out) and RUNWAY 27 (SELECT's reseeding rescue), NTSC and PAL — 32
cases:

| tick k at START | brightness while paused | picture while paused (mean / max of 255) | the pause panel |
|---|---|---|---|
| 2 | 13 / 15 | 76..124 / 214 | readable |
| 5 | 7 | 39..64 / 115 | dim |
| 7 | 3 | 15..27 / 49 | barely |
| 8 | 1 (PAL: the black tick, the two ticks shared a frame) | 3..6 / 16 (PAL 0 / 0) | **invisible** |
| 9 | forced blank | **0 / 0** | **invisible: a black screen** |
| 10 | 1 | 4..6 / 16 | **invisible** |
| 12 | 5 | 34..47 / 82 | dim |
| 15 | 11 (PAL 13) | 78..124 / 181..214 | readable |

The game IS paused in every case (`US_PAUSE` set for all 64 frames; the
sequence holds at k). The panel's menu still works blind. After the second
START the sequence carries on from k in every case: the fade completes, the
car is put where it would have been (waypoint 150/151 on the dam, 20 on the
runway), **0 of 16,384 cells wrong** on the first lit frame, brightness back
to 15, the game not left paused — **recovery is clean, 32 of 32**. So W1 is
what a player sees, not a hang: for about a fifth of a second of every
fish-out or reseed, a START shows a dark or black paused screen until START
is pressed again. Severity LOW–MEDIUM (looks like a crash to someone who
pauses at that moment; nothing is lost). Recommendation unchanged: refuse
START while `US_FISH` is non-zero, or show the pause at full brightness and
put the fade's level back on resume.

**A rival pushed at the water (new; `probes/w2_rival.py` thinned and run,
logs `logs/w2_rival_{ntsc,hard_pal}.log`).** The field racing; the player on
the causeway (water both sides) crawling and weaving, steering INTO any rival
within 34 texels, 100 s, NTSC NORMAL and PAL HARD: **0 contact frames** in
either run (`EV_CONTACT`) — the rivals pass on another line rather than touch.
No rival on water, no rival fetched (no position jump), the nearest any
rival's centre came to water 15.6 / 15.9 texels. (The player fell in twice on
PAL, its own doing.) So the replacement design (rivals never reach water) held
here, and the spec's "a rival pushed in is reseated" could not even be set up.

What the HUD does in the hold: the race clock and the lap timer run (that is
the cost); the speed reads 0; the car is on the road, lit, and the throttle
does nothing for 104 ticks after the picture is back (1.7 s). Nothing on the
screen says why — a sceptical player will read it as dead controls (for the
fresh-eyes pass, not a defect of the rule).

Cost (the implementer's test, re-run green on the clean build, NTSC and PAL):
3.0..4.0 s at five places. The audit did not re-derive the cost with a second
driver; the sequence's own length (120 ticks from the splash to the throttle)
was 121..132 ticks to the first texel of movement in all 69 NTSC cases.

"The two 12-texel water pockets in front of a wall": on the clean build's
path they are where the parapet side changes to water side (waypoints 13/14,
133/134, 164/165, 191/192 on the right). A car reaching the water there is
fished out like anywhere else (cases lap10R, lap162R: the fast ones met the
wall first and slid along it; the slow ones went in and were put back one
waypoint behind). Fair as observed: the water is where the picture shows it.

**Can the car be on water and not be fished out?** By reading
`fgtr_step` (`fgt_race.asm:2419-2475`): `US_SRAW` is the floor's code at the
car's FINAL texel on every path but the head-on one, where the car is put back
on the texel it had (already judged the tick before). So no — a car sliding
along a parapet beside water is judged on the texel it ends on.

### b. "On ice the car goes where it was going and comes round late; it is never unrecoverable"

`probes/i1_ice.py`, ICE MIRROR, the event's class car (AEGIR LM, model 7).

**Wedge attempts** (29; after each abuse a plain learner — the stick at the
waypoint two on, throttle, brake only when 40 % over the advised speed —
until it has made three more waypoints at 1 texel a tick or more):

| abuse | walls touched in it | the nose's most lead | back to progress after |
|---|---|---|---|
| full lock 5 s at top speed, right / left | 58 / 59 | 45.0° | 24 / 63 frames |
| handbrake + full lock 5 s (with and without throttle) | 31 / 19 | 45.0° | 147 / 144 frames |
| into the bank at 8 places, each side (110 % of the advised speed, full lock 2.5 s) | 0..47 | 45.0° | 23..375 frames (0.4..6.3 s); two of the sixteen were fetched by the stuck rule on the way (waypoints 73 and 94) |
| stopped broadside in the Hook, on the ice and on the snow shoulder, each way | – | – | 134..167 frames |
| stopped facing backwards in the Hook, ice / snow | – | – | 203 / 289 frames |
| the nose reversed at 3 texels a tick on the start straight | – | – | **533 frames (8.9 s)**, 50 wall ticks: the worst found |
| the stick thrown lock to lock every 10 frames for 6 s | 0 | – | 25 / 62 frames |

Nothing was unrecoverable; nothing spun (the lead never passed 45.0°); the
slowest recovery that was not a deliberate reversal was 6.3 s.

**Nose against direction of travel, tick by tick, in slides the tree's test
does not make**: three runs of a sequence with a direction reversal (right 20
ticks, left 40), the handbrake with opposite lock, braking in a slide, a long
slide onto the snow shoulder and back, another handbrake, a stop — against
`tests/fgt_model.mirror(Rows(profile=2))`: NTSC 1,684 ticks checked (481 on
ice, 1,203 on snow), **0 not the model's**; PAL (a two-tick frame = the model
twice) 1,651 frames, 0. (The tree's own model test fails under
`SF_REGION=pal` at tick 3 on all five rows, the tarmac control included: it
compares one FRAME with one model tick. A test limitation, finding T2, not the
kernel's.)

### c. "On cobble the same corner needs an earlier brake" (new)

`probes/k1_cobble.py` (NTSC, the class car, logs `logs/k1_{brake,lap,rivals}.log`):

- **The Arch Gate** (waypoints 13..16, a quarter turn left after the
  colonnade straight; advised byte 67). The same car on the same corner
  geometry, two roads: the floor as built (cobble), and the same floor with
  the car's rows and `US_PHYS` poked to tarmac's (`field_sweep.level_rows(profile=0)`
  and RUNWAY 27's record). For each road the quickest corner speed that makes
  the corner with no wall and no wheel on grass / sand, then the latest brake
  point at that speed:

  | road | corner speed held (8.8 texels / tick) | latest brake, texels before the turn-in | entry speed | brake word |
  |---|---|---|---|---|
  | cobble (as built) | **594** | **100** | 925 | 12 |
  | tarmac rows, same floor | 700 | 75 | 963 | 16 |

  On cobble the corner is taken 15 % slower and the brake must go on **25
  texels (a third) earlier**. A11's sentence holds, measured on a corner (the
  tree's test measures a straight-line stop: T3).
- **The whole lap under the cobble model**: two laps by the sweep's driver
  with a wide moment every 10 s, every tick against `fgt_model.mirror(Rows(profile=1))`:
  3,801 ticks — 3,738 on road (the crossings' paint and the shadowed cobbles
  are ROAD in the floor), 59 on the kerbstones, 4 on the start line —
  **0 not the model's**. The marble apron (PAINT, "pit") was never under the
  car in these laps (it is outside the Fountain's line), so the apron is
  covered only by reading (`fgtr_surface` folds it to road) and by the cut
  probe's lines over it (§e).
- **The rivals are paced by it**: in the field, every rival's grip row pointer
  (`CAR_GRIPROW` 17,072..17,328) lies in the COBBLE grip table
  (`fgt_stats` offsets 16,624..17,647; tarmac's is 0..1,023), and their least
  speeds through the Arch Gate were 319..421 (the pack driver 470), all under
  the class car's cobble limit there (594). The player's pace word on cobble is
  99 against 107 on tarmac (the tables' 199 / 214, halved), the same 7 % the
  rows give.

### d. "Parts matter per surface" (new — the first valid measurement)

`probes/t1_tyres.py` with the audit's own lap driver (`probes/drv.py`: pure
pursuit on the centre line, braking by the car's own BRAKE word to each
advised speed ahead — not the tree's driver), a MERIDIAN GT (model 5), stock
and with RACE COMPOUND, rivals parked, the first flying lap (NTSC; logs
`logs/t1_e{6,7,10}.log`):

| circuit | stock | RACE COMPOUND | worth | × tarmac's | spec |
|---|---|---|---|---|---|
| RUNWAY 27 (tarmac) | 55.13 s | 53.82 s | 2.39 % | 1 | – |
| SEVEN ARCHES (cobble) | 60.35 s | 57.55 s | 4.64 % | **1.94** | ≥ 1.3 ✓ |
| ICE MIRROR (ice) | 54.07 s (6 ticks off the road) | 49.83 s | 7.83 % | **3.28** | ≥ 2 ✓ |

No wall tick and no rescue in any lap. The implementer's 1.97 / 2.55 were the
stale image's; on the clean build, by an independent driver, the cobble ratio
is about the same and the ice ratio is larger. The grip-slope deviation (§10)
is therefore justified by measurement now: accept.

### e. "Shortcuts never pay"

`probes/c2_cuts.py`: a corner driven from the same place to the same waypoint
on lines that differ only in how far inside the centre line they run over the
apex (pure pursuit; the best of the speed factors is each line's time; race
ticks as the game counts the waypoint).

**ICE MIRROR, the snow inside EVERY arc, the event's fastest car** (AEGIR LM,
every part; three speed factors a line):

| arc (waypoints) | legal (34 inside, on the ice) | 54 inside | 72 inside | 80..86 inside (the bank at 88..94) |
|---|---|---|---|---|
| Glacier Bend 18..33 | **305** | 533 | 539 | 539 |
| the Carousel 53..78 | **496** | 812 | 803 | 808 |
| Slalom 79..84 | **153** | 230 | 249 | 282 |
| Slalom 86..91 | **161** | 252 | 277 | 301 |
| Slalom 92..97 | **167** | 246 | 270 | 296 |
| 99..115 | **394** | 459 | 457 | 457 |
| the Hook 123..136 | **390** | 457 | 440 | 431 |
| 151..163 | **300** | 430 | 434 | 442 |

Nothing over the snow comes within 10 % of the line on the ice (the nearest:
the Hook, 431 against 390).

**RUNWAY 27, the Threshold (waypoints 217..225), cone clips** (two speed
factors a line — a thin sweep):

| inside at the apex | class car: ticks, cones | fastest car: ticks, cones |
|---|---|---|
| 40 (clean) | **209**, 0 | **173**, 0 |
| 58 | 230, 4 | 188, 2 |
| 64 | 250, 5 | 233, 7 |
| 70 (ran 73..76 off: through the cone line, inside the reach) | **208**, 2 | 191, 3 |

C1: with the class car the two-cone line ties the clean one (208 / 209). The
implementer's open item says a one-cone clip is 6 ticks quicker; this is the
same thing from another driver.

**SEVEN ARCHES (new; class car, two speed factors a line; `logs/c2_e7_outside.log`).**
From the floor, the inside wall is 24..30 texels from the centre line at every
one of its twelve corners — there is no inside run-off to cut over. The two
run-off areas are OUTSIDE their corners: the Circus's sand (corner 58..80) and
the Fountain's marble apron (PAINT, 30..60 texels outside waypoints 93..104,
road to the physics). Lines run that far OUT at the apex:

| corner | centre line | 20 out | 40 out | 55 out |
|---|---|---|---|---|
| the Circus 58..80 (sand outside) | **437** | 456 | 956 (721 ticks on sand, 12 wall) | never arrived |
| the Fountain 93..105 (the apron outside) | **406** | 438 (7 wall) | 497 (35 wall) | never arrived |

Using the apron or the sand is always slower (a longer way round, and the
apron's far edge is a wall). Nothing to cut on SEVEN ARCHES.

**MAPLE KNOT (new; class car, every corner, the centre line and 30 / 50
texels INSIDE, two speed factors; `logs/c2_e8_class.log`).** Ten corners. The
centre line made every corner (167..363 ticks). Of the twenty inside lines,
seventeen never arrived (the hedge stops the car; the most `CAR_LOST` 25..123)
and three arrived much later than the centre line (corner 8: 368 against 188,
130 wall ticks; corner 9: 499 against 233). The Sickle's grass pockets
(corners 4, 5) cost more than they could save: at 50 inside on corner 5 the
car was lost for 123 ticks. Nothing pays.

**The lost-line seek on MAPLE KNOT (D3) on the emulator** (new,
`probes/s2_seek.py`, `logs/s2_seek_e8.log`). The medial hedges, from the
floor: 22 places where a hedge stands 24..48 texels beside the line with
ANOTHER leg's road 144..250 texels beyond it (10..99 waypoints away along the
lap). At eight of them (waypoints 12, 44 both sides, 48, 58, 64, 70, 72): (a)
the car steered hard into the hedge with the throttle held for 10 s, and (b)
driven 10 s along the hedge's foot (10 texels off it). Every frame, `CAR_WP`
against the waypoint the car truly is at on its own leg: **never more than 1
ahead, no jump, in all sixteen runs**; the stuck rule fetched the car 0..3
times a run and always put it back on its own leg. The neighbouring legs are
too far (≥ 144 texels across the hedge blocks) for the seek's ±96-texel box to
take a car beside a hedge. With the first auditor's offline result (no cell
anywhere lets the seek's first hit be 4 or more on), D3 holds.

Not done: Tower Corner on RUNWAY 27, and RUNWAY 27 with more speed factors.

### f. The minimap, names, skies, records, songs on every screen (new)

`probes/m1_screens.py` (NTSC, each of events 6..10; logs `logs/m1_e<e>.log`,
pictures `probes/out/m1_e<e>_*.png`):

- **Which screens name a track.** The pause panel shows place, lap, time,
  speed and RESUME / RESTART RACE / EXIT TO MENU — no track name (read from
  the text layer on all five). The results page shows RESULTS, the lap times,
  PERSONAL BEST, the level's record row, place, prize — no track name. So the
  screens that name a circuit are the EVENTS page (the tree's test reads all
  twelve names in VRAM: green) and the debug MUSIC TEST (read only). The
  records shown on the results page are the circuit's own row (each of the
  five showed its own NORMAL RECORD row; the lap there was poked by the probe,
  so the values are the probe's, not a race's).
- **The minimap dot rides the line.** The player's car put at 16 waypoints
  round each lap, OAM entry 18 read each time, and the sixteen map boxes
  composited (`probes/out/m1_e<e>_dots16.png`): on all five the dot sits on
  the circuit's drawn line at every place, including the extremes where the
  line touches the box's edge (the dam's headland, SEVEN ARCHES' southern
  loop, ICE MIRROR's eastern turn). The probe's numeric check (dot within 2 px
  of a "line" pixel) passed with 0..1 px on all five, but its line mask also
  takes in sky pixels, so the composites are the evidence, not the number.
- **M1 seen.** With the rivals parked off the circuit by the harness, a
  rival's dot is drawn outside the box at its top-right corner (MAPLE KNOT,
  ICE MIRROR, SEVEN ARCHES composites and the cold-read strips): the wrap to
  the map's last pixel that §7 read. In a race no rival leaves the course (the
  scans below), so a player sees it only if his own car is far outside
  RUNWAY 27's course. LOW, as before.
- **Layouts 0..5 and 11 against int29** (`probes/m1a_grid.py`, the same
  inputs on this build and on int29 built in a scratch worktree, md5
  `86cff7d6…`): events 0, 1, 2, 3, 4, 5 and 11, a race frame at the green and
  300 frames later with the throttle held and the field racing — **0 pixels
  differ in all fourteen frames**, and every car's position, speed and
  waypoint and the race tick are the same. The old circuits race exactly as
  they did. (The records PAGE was not compared on screen; the tables behind
  it are the battery tests' (§9).)

### g. A2 / A9: every rival finishes; every event is completable by a scripted driver (new)

`tools/fgt/field_sweep.py <e> --laps` (the tree's sweep driver in the event's
class car, NORMAL, a whole race from the grid until the scene leaves; NTSC and
PAL; logs `logs/fsw_{ntsc,pal}_e<e>.log`, summarised by `probes/fsw_sum.py`):

| event | NTSC: place, time | PAL: place, time | the driver off the road / rescue events (NTSC, PAL) | every rival's laps (ticks, slowest–quickest over the race) |
|---|---|---|---|---|
| 6 RUNWAY 27 | 2nd, 271.1 s | 2nd, 225.9 s | 0 % / 0, 0 % / 0 | 3,205..3,578 |
| 7 SEVEN ARCHES | 2nd, 247.3 s | 2nd, 206.4 s | 0 % / 0, 0 % / 0 | 3,629..4,181 |
| 8 MAPLE KNOT | 2nd, 227.2 s | 2nd, 187.2 s | **7 % / 1, 8 % / 0** | 3,278..3,728 |
| 9 GREYWALL DAM | 3rd, 269.9 s | 4th, 224.8 s | 0 % / **8, 8** | 2,548..2,896 |
| 10 ICE MIRROR | 2nd, 226.5 s | 2nd, 188.7 s | 0 % / 0, 0 % / 0 | 2,675..3,030 |

(PAL "s" are the tool's frames / 60: the same race ticks.)

- **Every event is completable by the scripted driver on both consoles**: the
  player's car took the flag in every race, 2nd to 4th.
- **Every rival raced to the end**: in all ten races every rival crossed the
  line every lap at a steady pace (no rival's slowest lap more than 9 % over
  its quickest), none was fetched, none ever stuck. Whether a
  rival is "home" depends on the rule that the scene leaves about five
  seconds after the player's flag: two or three rivals a race were still on
  their last lap then (`-` in the tool's flag row), 1.3..25 s behind — as on
  the old events (the same rule; not compared race for race).
- **"Clean" is not met on GREYWALL DAM**: the sweep driver fell in the water
  **four times a race** (the tool's "rescues 8" counts the event on two
  frames; `probes/f2_sweepfish.py` replayed the NTSC race with a census:
  waypoints 108, 110, 110 and 148, 25..28 texels off the line at speed
  664..964, the nearest rival 40..152 texels away — not passing). The driver
  holds the path's advised speed; at waypoints 108..110 that line goes into
  the reservoir. On MAPLE KNOT the same driver was on the grass 7..8 % of the
  race. **For the balance lane** (it owns the fields and the advised speeds):
  the dam's advised speed / line round waypoints 108..110 and 148, and MAPLE
  KNOT's grass. Not a kernel defect; the stock car still finished 3rd / 4th
  through four fish-outs.

## 6. Visual cold-read

`probes/v1_moments.py`: the car PUT at each of the art lane's own named
moments (`art/fgt/tracks/<theme>_moments.py`), the frame captured from the
clean build; `v2_compare.py` sets each against the lane's committed preview
sheet; `v3_diff.py` counts differing pixels. Sheets (scratch, not in the repo):

- the ROM's frames, 6 across like the lanes':
  `…/audit_p2/probes/out/v1_track{6,7,8,9,10}_rom_a.png` and `…_rom_b.png`
- preview (top) against ROM (bottom), 9 moments a strip:
  `…/audit_p2/probes/out/v2_track{6,7,8,9,10}_compare_{0..3}.png`

| circuit | moments | floor pixels differing (worst moment) | sky band (worst) | read |
|---|---|---|---|---|
| RUNWAY 27 | 24 | 5.5 % | 5.9 % | strips 0, 1, 2 looked at (new): as the previews |
| ICE MIRROR | 24 | 11.8 % | 18.6 % | strips 1 (inherited), 0, 2 (new): as the previews |
| MAPLE KNOT | 24 | 14.4 % | 27.2 % | strips 1 (inherited), 0, 2 (new): as the previews (the sky's differences are a pixel or two of pan on fine silhouettes) |
| GREYWALL DAM | 36 | 14.0 % | 10.5 % | strips 0, 3 (inherited), 1, 2 (new): as the previews |
| SEVEN ARCHES | 32 | 19.3 % | 16.9 % | strips 2 (inherited), 0, 1, 3 (new): as the previews |

(A few per cent is the base level: sub-texel pose and edge aliasing.) **No
missing tile, wrong palette, wrong sky or different horizon colour was seen
in the strips looked at**; what the ROM adds to the previews is the HUD and
the car. Caveat: `Race.put` is a teleport and on the layouts that do not
reseed (ICE MIRROR, MAPLE KNOT, SEVEN ARCHES) and on the dam it left the
streamer's residue in view in some captures (per-circuit lists in
`probes/out/v1_track<N>_notes.json`: e.g. ICE MIRROR's Carousel and Slalom
frames show dark blotches on the snow) — the harness's, not the art's and not
a race's. What a REAL rescue shows on those three layouts is now
measured (`probes/i2_rescue.py`, second auditor): SELECT shows no wrong tile;
the stuck rule's longer rescue shows stale far floor for 11..12 frames, as on
the old circuits (R1, §10).

What a sceptical player would say, from the strips: the minimap's box sits over
the sky's landmark at the top right on every circuit (the dam's wall, the
viaduct, the aqueduct); the dam's water is a still blue texture (no shimmer:
§10) and the hazard blocks are coarse; MAPLE KNOT's ground is one busy amber
texture to a dark band at the horizon (the seam fog its own test calls too
faint, S1); on SEVEN ARCHES the roofs flatten to orange stripes beside the
road. Every strip has now been looked at (the second auditor looked at the twelve
the first had not): no difference from the previews beyond the HUD, the car
and the minimap; nothing missing, no wrong palette, no sky or horizon-colour
difference. Further things a sceptic would say: RUNWAY 27's far rows of cones
alias into coloured speckle near the horizon (in the previews too); GREYWALL
DAM's yellow-black water edge is a coarse staircase; the minimap's line runs to
the edge of its box on four circuits so the dot sits on the box's frame at
those places; with the rivals parked by the harness their dots sit outside the
box (M1).

## 7. 65816 review of the new and changed code

Read against every arrival, with `make width-check` clean (0 findings, 599
contracts, 2,978 cross-file call-site widths compared) and `rom0-check` clean
(115 `jsl` entries checked for `rtl`).

- **`fgt_water.asm`** (234 lines, all FARCODE). `fgtw_gate_far`: A16 I16 in
  and out, three exits each annotated; C is the only result; X kept (the
  caller's car). `fgtw_tick`: every branch target carries `.a16 .i16` and every
  arrival is A16 — the one A8 window is `@bright`'s `sep #$20 / sta / rep #$20`
  (I untouched). The flags used across labels are the `cmp #FGTW_BLACK`'s:
  `bcs @dark` then `bne @back` at `@dark` with nothing between (Z still the
  compare's), and `sbc #FGTW_BLACK` at `@back` with the carry that `bcs` just
  proved set. The fade's arithmetic checks out for every tick: 15 − 2n down
  (13..1), forced blank at 8, 2(n − 8) − 1 up (1..15), `US_FISH` back to 0
  after tick 16. Stack: nothing is pushed in `fgtw_tick`; `fgtw_splash` pushes
  nothing; both leave X = 0 as the contract says. Calls out of the bank are
  `jsl` to `rtl` thunks (`fgtr_rescue_l`, `fgtr_camera_l`, `fgts_arm_l`,
  `fgtf_upload_seed_far`, `sm_dark_*_far`, `fgt_sfx_l` in A8 as TAD wants —
  `Tad_QueueSoundEffect` keeps X and Y); `fgtn_arm` is a near `jsr` inside
  FARCODE.
- **`sm_dark_on_far` / `_off_far`** (`scene_mgr.asm:481-518`): `php / sep #$20
  … plp / rtl` — the caller's widths come back with P. On: NMITIMEN 0, HDMAEN
  0 (shadow kept), RDNMI read (the pending edge acknowledged), INIDISP `$80`
  now and in the shadow. Off: NMITIMEN `$81`. This is the masked, blanked,
  HDMA-off window the tree's own lesson asks for round a long VRAM upload.
  **What a frame looks like round it** (photographed, §5.a): the last lit frame
  is the old place at brightness 1; forced blank is written mid-frame; the
  upload outlasts a VBlank (one NMI is lost: a lag frame, in the dark, by
  design — `US_FRAMES` does not step for it, §8); the next NMI the loop arms
  commits brightness 1 with the new floor, camera and streamer already in
  place. If the NMI is re-enabled inside a VBlank the handler runs at once as
  a frame the loop has not armed (the lag path: no scene hook). No frame was
  seen that was not the old place or the new one, NTSC or PAL, including the
  PAL case where ticks 8 and 9 share a frame.
- **The cones' list** (`fgt_cones.asm`): `fgtn_poll`'s sweep is all A16, X the
  only index, nothing pushed; `fgtn_knock`'s eviction pushes `RC_STEPX`,
  `RC_STEPY` and X (three words, A16) round `fgtn_drop` and pulls them in
  reverse on the one path that pushed; the refusal `rts` pushes nothing. The
  road's rumble (`:215-245`): `dec a:US_RUMBLE / bpl / sta` with A still the
  period; one A8 window for the queue byte and the effect's id, both arrivals
  at the `:` label A8, `rep` after it. Runs before the `phx` at `@work`, and
  nothing in it touches X.
- **Profiles** (`fgt_race.asm`): `fgtr_prof` copies 28 bytes by X / Y word
  steps (`PF_REC` asserted 28 = the × 28 it builds by shifts); `fgtr_pf_mul`
  is `pha` … `adc 1, s` … `ply` (one word in, one out; Y is its counter and is
  documented clobbered); its two callers in `fgtr_stats` reload what they need.
  `fgtr_grip` / `fgt_snd` / `fgt_fx` trade an immediate for an absolute read of
  the same width: no width change, and tarmac's words are asserted equal to
  the old immediates (`fgt_prof_tab`'s four `.assert`s).
- **`fgth_dots_far` / `fgth_dot_px`** (`fgt_hud.asm:1148-1231`): `jsl` /
  `rtl`; `fgth_dot_px` is `phy / pha` … two `ply` (the first drops the pushed
  texels): balanced, A16 throughout; the sum (≤ 4095 × 6) fits a word, as the
  assert says. One thing it does not do as its comment says: a car LEFT of or
  ABOVE a zoomed map's origin wraps (`and #FGT_WORLD_MASK`) to a large value
  and is drawn at the map's LAST pixel (right / bottom), not its first.
  Cosmetic, and only for a car far outside the course on RUNWAY 27 (finding M1,
  LOW).
- **NMI**: phase 2 adds no NMI code. The order in the race's VBlank is still
  `fgts_nmi` (the stream's slices), `fgtn_nmi` (two cone pokes), the sky, the
  cars (`main.asm:377-381`); the reseed runs in the main thread with the NMI
  masked, and `fgts_arm` / `fgtn_arm` leave nothing staged for the NMI that
  follows.
- **`fgtr_step` and `US_SRAW`** (`fgt_race.asm:2419-2475`): the water test's
  input is the floor's code at the car's final texel on every path but the
  head-on one (the car put back where it was) — audit-1's note 3 is honoured
  by where `fgtw_tick` sits (first thing in `fgtn_tick_far`, right after the
  player's step) and by `fgtn_arm` clearing `US_SRAW` after the car is moved
  at black, so the cone test that follows in the same tick does not act on the
  old place's code.
- **Literals**: PPU / CPU ports only (`$2100`, `$4200`, `$420C`, `$4210`), all
  in `scene_mgr` whose `feature.toml` owns them (`make toy`'s reg-ownership
  pass is part of the build, clean). State is the allocator's (`US_FISH`,
  `US_PHYS`, `US_MM*`, `US_RUMBLE`, `US_CNPOLLY`: `state.toml`, low RAM).
- **Read-before-write (new)**: the tree's detector (`Session(uninit=True)`,
  every frame from power-on; `probes/u1_uninit.py`, logs `logs/u1_e<e>.log`):
  power-on → title → a new driver → the event → the green → 6 s of the sweep's
  driver → a rescue by SELECT (on RUNWAY 27 and GREYWALL DAM the fade and the
  reseed) → on the dam a fish-out → pause: RESTART RACE → 3 s → pause: EXIT TO
  MENU. Events 6, 7, 8, 9, 10 (2,311..2,954 frames each): **no read of an
  unwritten byte** on any of them.
- **The forced-blank sequence's input (new)**: NMITIMEN is 0 for the upload,
  so auto-joypad does not run on the lost frame; a START held four frames
  across the black tick is still seen (§5.a's pause runs on both consoles); a
  one-frame press on that frame can be lost (the first auditor's PAL run saw
  one). Harmless.

## 8. Frame budget (new)

**Whole races on the clean build** (`tools/fgt/frame_scan.py <e> --hard
--noline`: the pack driver, HARD, from the green past the flag through the run
home; logs `logs/fs_{pal,ntsc}_hard_e<e>.log`). Worst line of work, out of 312
(PAL) / 262 (NTSC); frames not counted (dropped):

| event (layout) | PAL to the flag | PAL after it | NTSC to the flag | NTSC after it | dropped |
|---|---|---|---|---|---|
| 6 RUNWAY 27 (6) | **289** (13,653 frames) | 267 | 238 (16,386) | 191 | 0 / 0 |
| 7 SEVEN ARCHES (10) | **263** (12,406) | 230 | 235 (14,887) | 184 | 0 / 0 |
| 8 MAPLE KNOT (8) | **276** (11,168) | 237 | 231 (13,403) | 177 | 0 / 0 |
| 9 GREYWALL DAM (9) | **269** (12,938) | 245 | 234 (15,532) | 193 | 0 / **1 on NTSC after the flag** (frame 15,842: finding G3 below) |
| 10 ICE MIRROR (7) | **295** (11,600) | 235 | 233 (13,853) | 178 | 0 / 0 |

All under the bar (≤ 296 of 312 PAL) — but one NTSC frame was NOT counted on GREYWALL DAM's run home (G3). These are the
first valid scans of events 7 and 10 (the implementer's 263 / 295 were taken
on the stale image, P1; the clean build gives the same worst lines). Every
PAL worst frame is a two-tick frame in the first 25 s, the pack together.

**Frames the scan's driver does not make** (`probes/g2_frames.py`, PAL, HARD,
the field racing; logs `logs/g2_{ice,fish,reseed}_pal.log`):

| case | worst line | frames not counted |
|---|---|---|
| ICE MIRROR: the pack driver to the Carousel, then full lock + throttle, a long slide in the pack, 6 s (3,146 frames) | **295** of 312 (a two-tick frame) — one line under the bar | 0 |
| GREYWALL DAM: into the water from the field, twice (1,466 frames) | 269; inside the fades at most 245 | **one a fish-out**, always the black tick (`US_FISH` 9, INIDISP `$80`) |
| RUNWAY 27: cones, then SELECT (the reseeding rescue), three times (1,346 frames) | 278 | **one a rescue**, always the black tick |

So a fish-out or a reseed is one lag frame (the forced-blank upload runs over
a VBlank: one NMI lost, `US_FRAMES` not stepped), on the forced-blank
picture: the player sees three black frames on either console, never a
garbage one (§5.a's photographs). `frame_scan` would count that frame as
DROPPED — its pack driver never falls in or reseeds, so its "0 dropped" does
not cover these frames; the tests do not pin them either (finding G1, INFO:
by design; teach the scan to excuse a frame whose brightness shadow is `$80`).
**G3 — a fish-out on the victory run (new).** The one NTSC frame the
GREYWALL DAM scan did not count (frame 15,842, 310 frames after the player's
flag) was traced by replaying the scan's own loop exactly (`probes/g3_home.py`,
`logs/g3_home_e9_ntsc.log`; deterministic — the second replay, photographed,
`logs/g3_shoot_e9_ntsc.log`, dropped the same frame and no other): after the
flag the player's car drives itself home (`fgtr_ai`, `fgt_race.asm:1860`), and
at waypoint 25 at speed 633 it ran over the kerb into the reservoir. The water
rule does not look at the race's phase (`fgtw_tick`, `fgt_water.asm:101-111`:
`US_SRAW` = water → splash), so the victory run under the FINISH banner fades
to black, reseeds and holds the car 120 ticks — the lost NMI at the black tick
is the scan's "dropped" frame. Strip: `docs/audit/forge_gt-newtracks-p2-audit-1/g3_e9_afterflag_strip.png` (copy of `probes/out/g3_e9_afterflag_strip.png`)
(FINISH on screen, the car turning into the water, the fade, black, the car on
the line again). Seen once in the two whole dam races the audit's scans ran
(NTSC; not on PAL). Severity LOW–MEDIUM (the race result stands; a player
sees his car drive into the lake and the screen go black at the moment of
victory). **Recommendation: fix** — no fish-out after the flag (gate
`fgtw_tick` on `US_PHASE` = 1, the kernel's own "only while the race runs"
rule for records), or keep `fgtr_ai` off the water.

The ICE MIRROR slide in the pack reached the scan's own worst, 295: the
margin to the 296 bar is ONE line (G2, LOW: note for the balance lane — a
denser pack there could tip it).

## 9. The battery (D6, A10)

`probes/b1_battery.py` (whole-image diffs of cartridge RAM by block; the
owner's two saves read only, counts only):

| battery | boot 1: each career in RAM = the battery's bytes | after the first SAVE: bytes changed, by block | fresh layouts = this build's seeds at all 11 levels | every other record kept | boot 2 + SAVE |
|---|---|---|---|---|---|
| the int29 fixture (careers 0, 2; block `$01`) | yes, yes | saved career's revisit block 9; record header 3; layouts 6..10: 55, 55, 54, 50, 54; **no career block** | 6, 7, 8, 9, 10: yes | yes | no byte changes |
| the phase-1 fixture (block `$81`) | yes, yes | revisit block 7; header 3; layouts 7..10: 55, 54, 50, 54; layout 6 untouched | 7, 8, 9, 10: yes (6 kept: RUNWAY 27's own) | yes | no byte changes |
| owner's save 1 (`$01`) | yes | revisit block 2; header 3; layouts 6..10 | yes | yes | no byte changes |
| owner's save 2 (no per-level block) | yes | revisit block 2; header 4; every layout 66 (the block is built) | yes | n/a | no byte changes |
| virgin → the first save | – | block `$9F`, tables = the seeds, revisit magic `$9F` | – | – | – |
| a battery this ROM wrote | yes | none | – | yes | no byte changes |

Bests: the saved career's words for layouts 6..10 cleared (the phase-1
fixture's word 0, RUNWAY 27's, kept), word 5 (layout 11) kept; a career not
saved keeps its old block in the battery until it is. This ROM under every
mask, and the round trip through the phase-1 image: audit-2, F4.

## 10. Deviations (the implementer's ten, and silent ones)

| deviation | severity | recommendation |
|---|---|---|
| **The delivered image is a stale build** (silent) | HIGH | fix (P1) |
| Ice slip-return 2.5°/tick (spec 0.5) | LOW | **accept** — under 0.5 a held stick winds the nose without end (the model's rule, read); with 2.5 the lead never passed 45.0° in 29 abuses and the car always recovered |
| Grip slopes (cobble `0.0117 + 0.0027 g`, ice `0.0025 + 0.0019 g`) | LOW | **accept** (new): re-measured on the clean build with an independent driver, RACE COMPOUND is worth 1.94× tarmac's on cobble and 3.28× on ice (§5.d); the cobble corner needs a brake 25 texels earlier (§5.c) |
| Recovery 120 ticks (spec 60) | LOW | **accept** — the acceptance is the 3–4 s cost, which the test holds |
| A cone knock costs a quarter of the speed (spec a sixteenth) | LOW | **accept**; C1 says even that is marginal at the Threshold |
| Cones are never put back in-window (dropped at the edge, no poke); a full list evicts 48 tiles or less from the centre, else refuses | LOW | **accept** (it is audit-1's fix); A2-2 / A2-3 |
| No rival water reseat (D4, A7's last clause) | LOW | **accept, and amend the spec's A7**: by reading, `fgtl_froad` refuses a way round onto water and the bake keeps lines off it; on the emulator (new) a deliberate nuisance on the causeway made no contact at all in 200 s (the rivals pass on another line), no rival came within 15.6 texels of water, and none was on water in ten whole races. Neither the tree nor the audit could make the push the spec's clause imagines |
| No water shimmer | LOW | **accept** (D4: "wanted if it costs no ROM0; otherwise still water") |
| `scene_mgr` gains `sm_dark_on_far` / `_off_far` (a mid-scene forced blank) | LOW | **accept** — behind `SF_SM_DARK`, far code, the feature that owns the registers; reviewed §7 |
| The `tidy` driver (8 % under the advised corner speed) as the measuring stick on SEVEN ARCHES | MEDIUM | **revisit after P1** (for the balance lane): it was introduced because the bracket ran wide on advised speeds that were up to 7.2 % too high. On the clean build the plain sweep driver lapped SEVEN ARCHES with 0 % off the road and no rescue in whole races (§3, A2) |
| `OWN_POLE` (a new circuit's event picks its own pole car) | – | balance lane's; not audited |
| The water rule runs after the flag (silent) | LOW–MEDIUM | fix (G3): the player's car driving itself home after the flag (`fgtr_ai`) went into the reservoir on a whole NTSC HARD race of GREYWALL DAM: a fish-out on the victory run — fade, black, reseed, a lag frame (§8) |
| START is not refused during the fade (silent) | LOW–MEDIUM | fix (W1; reproduced on both consoles and both layouts, recovery clean: §5.a) |
| The rescue on RUNWAY 27 now costs the fade + 120 ticks for every cause (stuck, OFF COURSE, SELECT) and resets the cones (silent consequence of §8's decision) | LOW | accept; say so in the spec |
| Rescues on ICE MIRROR / MAPLE KNOT / SEVEN ARCHES do NOT reseed (spec §8 names only strict or water layouts) | LOW (R1, new) | **accept / defer to the play pass**: measured (`probes/i2_rescue.py`). SELECT at speed (1..4 tiles) shows no wrong tile on any. The stuck rule's rescue (5.6..12.9 tiles) shows wrong FAR floor for 11..12 frames: at worst 36 of ~2,400 visible tiles on ICE MIRROR, 182 on SEVEN ARCHES (frame +3). The old circuits do the same (SUNSET BAY, event 0: an 8.1-tile rescue, 8 frames, 77 tiles at worst): this is int29's eased rescue, not new. On white snow a dark stale tile is plainer; the reseed this sprint built could serve every layout if the play pass minds |

Ambiguities resolved by the implementer that were looked at: which rescues
reseed (strict | water flags — as §8 says); what "never ahead" is measured
against (the rescue's own rule, the last waypoint not ahead of the car — the
spec's words); the hold's length against HARD's own hold (the longer of the
two, `fgt_water.asm:156-159` — sensible).

## 11. What was not verified

- `make bare-check` (the spec asks it of the delivered tip; the delivered tip
  is to be rebuilt anyway, P1).
- A2-1 happening without a constructed step (§ audit-2).
- The full cone list's refusal; F6 by driving; the VBlank's end line with the
  list's whole-list sweep (audit-2).
- The ice invariant with any car but the class car; RUNWAY 27's Tower Corner;
  the Threshold with more speed factors.
- The marble apron under the cobble MODEL tick for tick (no lap put the car on
  it; the cut probe's lines over it are §5.e).
- The records PAGE on screen against int29 (the tables behind it: §9); the
  MUSIC TEST screen (read only).
- A rival pushed into the water by contact on PAL NORMAL (the push probe ran
  NTSC NORMAL and PAL HARD).
- Field balance (A9 beyond "every rival finishes / completable"): the balance
  lane's.
- Anything on a second emulator: nothing here is claimed to be an emulator
  quirk; A2-1 is a reading of the streamer's code confirmed against the
  converted floor byte for byte.

## Status of the deliverables

| brief item (B) | status |
|---|---|
| 1 clean rebuild → md5; the seven gates; budgets | **done** (§1; inherited; md5 re-verified by the second auditor) — P1 |
| 2 `test_fgt_newtracks.py` + `…2.py` whole, NTSC | **done** (40 + 26 passed) (inherited) |
| 2 water / cone / profile tests under PAL | **done** (7 failures: T1, T2) (inherited); T1's cause established (new) |
| 2 cheap edited modules | tracks, sky convert, records subset (inherited); tools, laptimes (new, §2) |
| 3 per-criterion table A1–A8, A10, A11, D1–D7 | **done** (§3) |
| 3 A9's "every rival finishes; completable on NTSC and PAL" | **done** (new, §5.g) |
| 4 test-surface audit | **done** for the two newtracks modules (§4, inherited, with additions); the other edited modules only listed |
| 5 water invariant | **done** NTSC (inherited) and PAL (re-run, new); a fish-out after the flag PRODUCED in a whole race (G3, new); the rival push (new, §5.a) |
| 5 ice invariant | **done** (§5.b, inherited), class car only |
| 5 cobble invariant | **done** (new, §5.c) |
| 5 parts matter per surface | **done** (new, §5.d) |
| 5 shortcuts | ICE MIRROR, RUNWAY 27's Threshold (inherited); SEVEN ARCHES, MAPLE KNOT, the seek on the emulator (new) |
| 5 the minimap; names / skies / records / songs on every screen; layouts 0..5 and 11 against int29 | **done** (new, §5.f); the records page on screen and the MUSIC TEST not compared |
| 6 visual cold-read, a contact sheet a circuit | **done**: every strip looked at (half inherited, half new) |
| 7 65816 review | **done** by reading (inherited); the read-before-write detector on all five (new) |
| 8 frame budget | **done** (new, §8): whole races both consoles, constructed cases |
| 9 battery | **done** (§9; audit-2 F4) (inherited) |
| 10 deviations | **done** (§10) |
| paper cuts | **done** (`docs/fgt/dx_paper_cuts_newtracks.md`, "Phase 2 — audit", both auditors) |
