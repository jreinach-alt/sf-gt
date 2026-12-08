# SUPERFORGE GT — five new circuits, phase 2 (the other four, the profiles, the water): audit-1

> **PARTIAL — handed over.** This audit was stopped by the orchestrator before
> it was complete and passed to a successor. Everything stated below was
> observed as written, on the build named; rows marked *not verified* or
> *in progress* were not finished. "Status of the deliverables" at the end
> lists every item of the brief. State for the successor:
> `~/gt_resume/newtracks/audit_p2/STATE.md`.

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

## Verdict so far: FINDINGS (one HIGH), audit incomplete

| id | severity | finding | recommendation |
|---|---|---|---|
| **P1** | **HIGH** | **The delivered ROM is not what the commit builds.** `f440e6b8` differs from a clean build (`6cdcd0e5`) in 3,037 bytes: ICE MIRROR's and SEVEN ARCHES' advised speeds (348 B of `fgt_paths.bin`), their rival lines (2,650 B of `fgt_lines_cell.bin`), 31 B of record seeds, the checksum. Cause: `Makefile` rules `$(FGT_TRACKS)` / `$(FGT_LINES)` lack `tools/fgt/gen_game_data.py` (and `trackgeom.py`) as prerequisites; the two blobs in the delivered image are byte for byte the ones commit `4d6a99ef` builds, i.e. from BEFORE the grip slopes changed (`2ad8db91`). Every number measured on layouts 7 and 10 was measured on that image | **fix** the two rules; rebuild clean; re-measure events 7 and 10 (solo laps, fields, seeds, frame scans, tyre ratios, cut probes); replace the delivered image. §1 |
| **W1** | LOW–MEDIUM | **START during a fish-out or a reseeding rescue pauses on a dimmed or completely black screen.** The pause panel is shown at whatever brightness the fade has reached: 9/15 at tick 4, 5/15 at tick 12, and at the black tick the picture is forced blank — a paused game with nothing on the screen (mean 0, max 0), until START is pressed again. Same code path on RUNWAY 27's rescues | **fix**: refuse START while `US_FISH` is non-zero (or have the pause set and restore the brightness). §5.a |
| **T1** | MEDIUM (test) | Two of the phase's cone regression tests are RED under `SF_REGION=pal` (a one-frame, one-cell corner of the stream window after a two-tick frame; not a phantom, not in view). = audit-2's A2-1 | **fix** (the streamer's corner, or the check's hold); `docs/audit/forge_gt-newtracks-p1-audit-2.md` F3 |
| **T2** | LOW (test) | `test_every_tick_on_cobble_and_ice_follows_the_model` cannot pass on PAL: it compares one frame with one model tick; all five rows (the tarmac control too) fail at tick 3 on the first two-tick frame. The kernel does follow the model on PAL (the audit's own run: 1,651 PAL frames, 0 mismatches, a two-tick frame taken as the model twice) | **fix** the test (step the model by the frame's ticks) or mark it NTSC-only |
| **T3** | LOW (test) | `test_the_same_corner_needs_an_earlier_brake_on_cobble` measures a straight-line stop, no corner (name ≠ assertion); `test_a_rival_pushed_at_the_water…` pushes nothing (a parked car is passed) and verifies the replacement design, not A7's clause | rename, or add the corner / a push. §4 |
| **C1** | LOW (open, corroborates the implementer's item 3) | At the Threshold a line THROUGH the inside cones does not lose: class car, 73 texels inside at the apex, 2 cones knocked: 208 ticks against 209 for the audit's clean line (40 inside, 0 cones). Lines that knock 4..5 cones lose 21..41 ticks; the fastest car's clean line wins by 15+ | for the balance / play pass: one more scrub step, or the reach's 12-texel pad. §5.e |
| **M1** | LOW | `fgth_dot_px`: a car left of / above a zoomed minimap's origin is drawn at the map's LAST pixel, not its first (the `and #FGT_WORLD_MASK` wrap; the comment says "held at the map's last pixel" for any car outside). Only a car far off RUNWAY 27's course can get there. Read, not driven | accept or clamp at 0 |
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
fastest car 11..75 % of the corner's time — no cut there needs a rule.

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
the test and were not captured). NOT re-run: `test_fgt_tools.py` (the known red
`the_lap_table…`), `test_forge_gt_laptimes.py` (not changed in phase 2),
`test_fgt_revisits.py`, `test_forge_gt_audio.py`, `test_forge_gt_lines.py`.
Note that every test module in the implementer's tree ran against the stale
image (P1) and its stale `build/assets`; the numbers above are the first on
the commit's own build.

## 3. Acceptance criteria and decisions — what has been verified

| | verdict so far | evidence |
|---|---|---|
| **A1** build, size, gates | ✓ size and gates; **✗ the delivered md5** (P1); bare-check not run | §1 |
| **A2** twelve events run and finish, rivals finish, a scripted driver completes | *not verified* (no whole race was run before the hand-over); the 40-s starts of events 6..10 run on both consoles (tests) | – |
| **A3** no frame over budget; streaming holds | *partial*: the starts only (tests, green). Whole-race PAL HARD scans of ICE MIRROR and RUNWAY 27 *not started* — and the implementer's 295 / 263 for events 10 and 7 are the stale image's. Streaming: a driven lap of RUNWAY 27 on PAL (3,000 frames) and NTSC, every frame, all 16,384 cells: 0 wrong (`probes/p1_corner.py`); layouts 7..10 not run | – |
| **A4** own name / sky / minimap / records at 11 levels / best | ✓ name on EVENTS (test); ✓ sky: tests + the cold-read (§6: all five match the art lane's previews); minimap: tests green, the audit's own dot check *not started*; ✓ records and bests (§9). Pause / results screens *not started* (`fgt_track_names` has two print sites: EVENTS and the MUSIC TEST, which lists the six songs' circuits — read only) | – |
| **A5** cones | ✓ (tests, NTSC) with audit-2's F1 verified; PAL: T1 | audit-2 |
| **A6** gates | ✓ the implementer's cuts (tests, green); C1 at the Threshold | §5.e |
| **A7** water: 3–4 s | ✓ by the implementer's test (NTSC and PAL green); the car first moved 121..132 ticks after the splash in the audit's 69 plain NTSC cases | §5.a |
| **A7** never gains ground | ✓ NTSC (61 + 8 + 8 cases: put back 0 or 1 waypoint behind, never ahead; the lap never counted twice); PAL 21 of 24 clean, 3 mis-timed by the probe (re-run pending) | §5.a |
| **A7** no stale tile | ✓ first lit frame 0 of 16,384 in every case; 300 frames after: 0 | §5.a, audit-2 F2 |
| **A7** "a rival pushed in is reseated" | **✗ not built** (deviation: rivals have no water code; the argument is that they cannot get there). The audit's pushing probe (`w2_rival.py`) was stopped unfinished | §10 |
| **A8** ROM = model tick for tick | ✓ NTSC (the tree's five rows; the audit's own slides on ice, 1,684 ticks, 0 off); ✓ PAL on ice by the audit's run; cobble by the audit: *not started* | §5.b |
| **A8** tyres worth ≥ 2× on ice, ≥ 1.3× on cobble | *not verified* (the implementer's 2.55 / 1.97 are the stale image's; `t1_tyres.py` written, not run) | – |
| **A8** the ice car never unrecoverable | ✓ 29 abuses, worst recovery 8.9 s (a deliberate reversal), otherwise ≤ 6.3 s; the nose never led by more than 45.0° | §5.b |
| **A9** | out of scope (balance lane); "every rival finishes / completable" *not verified* | – |
| **A10** battery | ✓ | §9 |
| **A11** cone gone while in view | ✓ between rescues; not across one (audit-2 A2-2) | – |
| **A11** water always costs seconds | ✓ | §5.a |
| **A11** ice: goes where it was going, comes round late | ✓ (the tree's test + §5.b) | – |
| **A11** cobble: an earlier brake | *partial*: only the tree's straight-line stop (71 / 95 / 191 texels claimed; test green, values not captured); the audit's corner measurement (`k1_cobble.py brake`) not run | – |
| **D1** cones | ✓ with deviations (a quarter of the speed; the list's rule) | audit-2 |
| **D2** strict gates | ✓ (unchanged since audit-1; the rescue now reseeds) | – |
| **D3** flat ribbon, no crossing (MAPLE KNOT) | ✓ offline: no drivable cell within 128 texels of a waypoint (joined to it by a wall-free line) lets the lost-line seek's first hit be 4 or more waypoints on — on MAPLE KNOT or SEVEN ARCHES (ICE MIRROR: 4 at most, same road). Emulator run along a medial hedge *not started* | `probes/s1_seek_geom.py` |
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

Not pinned by any committed test: the fish-out's and the reseed's FIRST lit frame (floor and composed picture); a fish-out at speed / backwards / on a PAL two-tick frame / under pause; the full-list refusal (C2); a cut over run-off other than two chords; the VBlank's end line (measured by tool, needs the profiling build); the whole-race frame budget (tool runs).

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

### c. "On cobble the same corner needs an earlier brake" — *not started*

`probes/k1_cobble.py` is written (the Arch Gate's latest braking point on the
floor as built against the same floor with tarmac's rows poked; a lap against
the cobble model by the floor's own code under the car; the rivals' apex
speeds) and was never run. From the converted floor: SEVEN ARCHES has 348
cells of PAINT ("pit": the Fountain's marble apron — ROAD to the physics, 27..60
texels OUTSIDE the Fountain loop's centre line), 1,523 of kerb, 3,472 of sand
(outside the Circus). The profile is the layout's, not a surface's, so by
reading it holds on the crossings' paint and the apron (`fgtr_surface` folds
both to road) and is halved-grip run-off on the kerbstones / sand as on any
circuit — unverified on the emulator.

### d. "Parts matter per surface" — *not started*

`probes/t1_tyres.py` and the audit's own lap driver (`probes/drv.py`) are
written, never run. The implementer's ratios are the stale image's (P1).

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

*Not done*: SEVEN ARCHES (the apron, the Circus sand — the probe for the apron
was running when the audit was stopped; from the floor, the inside wall is 24..30
texels from the centre line at every corner, so there is no inside run-off to
cut over, and the apron and the sand are OUTSIDE their corners); MAPLE KNOT's
hedged pockets (inside wall at 24..30 texels at every corner but the Sickle's
grass); the lost-line seek on the emulator; Tower Corner; RUNWAY 27 with more
speed factors.

### f. The minimap, names, skies, records, songs on every screen — *not started* on the emulator

Written, not run: `probes/m1_screens.py` (pause text, the player's dot against
the minimap's own line from screenshots, a poked last lap to the results),
`probes/m1a_grid.py` (a race frame of events 0..5 and 11 at the green and 300
frames on, to compare this build with int29 pixel for pixel). The tree's tests
for names, skies and minimaps are green (§2).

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
| RUNWAY 27 | 24 | 5.5 % | 5.9 % | numbers only (not looked at) |
| ICE MIRROR | 24 | 11.8 % | 18.6 % | strip 1 looked at: floor and sky as the previews |
| MAPLE KNOT | 24 | 14.4 % | 27.2 % | strip 1 looked at: as the previews (the sky's differences are a pixel or two of pan on fine silhouettes) |
| GREYWALL DAM | 36 | 14.0 % | 10.5 % | strips 0 and 3 looked at: as the previews |
| SEVEN ARCHES | 32 | 19.3 % | 16.9 % | strip 2 looked at: as the previews |

(A few per cent is the base level: sub-texel pose and edge aliasing.) **No
missing tile, wrong palette, wrong sky or different horizon colour was seen
in the strips looked at**; what the ROM adds to the previews is the HUD and
the car. Caveat: `Race.put` is a teleport and on the layouts that do not
reseed (ICE MIRROR, MAPLE KNOT, SEVEN ARCHES) and on the dam it left the
streamer's residue in view in some captures (per-circuit lists in
`probes/out/v1_track<N>_notes.json`: e.g. ICE MIRROR's Carousel and Slalom
frames show dark blotches on the snow) — the harness's, not the art's and not
a race's. What a REAL rescue shows on those three layouts was to be measured
(`probes/i2_rescue.py`, written, not run): on white snow a stale dark tile is
far plainer than on the old circuits.

What a sceptical player would say, from the strips: the minimap's box sits over
the sky's landmark at the top right on every circuit (the dam's wall, the
viaduct, the aqueduct); the dam's water is a still blue texture (no shimmer:
§10) and the hazard blocks are coarse; MAPLE KNOT's ground is one busy amber
texture to a dark band at the horizon (the seam fog its own test calls too
faint, S1); on SEVEN ARCHES the roofs flatten to orange stripes beside the
road. Half of the strips were not looked at.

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
- **Not done**: the read-before-write detector on the new layouts
  (`probes/u1_uninit.py`, written, not run).

## 8. Frame budget — *not started*

Only the tree's 40-second starts (green, §2). Written, not run:
`probes/g2_frames.py` (a slide in the pack on ICE MIRROR, a fish-out's frames,
a reseed's frames, HARD, PAL) and the whole-race scans
(`SF_REGION=pal python3 tools/fgt/frame_scan.py 10 --noline --hard`, and `6`).
One fact from the photographs (§5.a): a fish-out is three black frames on
either console; the implementer says one of them is a lag frame (`US_FRAMES`
not stepped) — not measured here.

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

## 10. Deviations (the implementer's ten, and silent ones) — assessed so far

| deviation | severity | recommendation |
|---|---|---|
| **The delivered image is a stale build** (silent) | HIGH | fix (P1) |
| Ice slip-return 2.5°/tick (spec 0.5) | LOW | **accept** — under 0.5 a held stick winds the nose without end (the model's rule, read); with 2.5 the lead never passed 45.0° in 29 abuses and the car always recovered |
| Grip slopes (cobble `0.0117 + 0.0027 g`, ice `0.0025 + 0.0019 g`) | MEDIUM until re-measured | **defer**: the reason given (tyres worth 1.3× / 2×) was measured on the stale image; re-measure on the clean build before accepting |
| Recovery 120 ticks (spec 60) | LOW | **accept** — the acceptance is the 3–4 s cost, which the test holds |
| A cone knock costs a quarter of the speed (spec a sixteenth) | LOW | **accept**; C1 says even that is marginal at the Threshold |
| Cones are never put back in-window (dropped at the edge, no poke); a full list evicts 48 tiles or less from the centre, else refuses | LOW | **accept** (it is audit-1's fix); A2-2 / A2-3 |
| No rival water reseat (D4, A7's last clause) | MEDIUM until shown | **defer**: the tree's test passes a parked car at one place; the audit's pushing probe was not finished. By reading, `fgtl_froad` refuses a way round onto water and the bake keeps lines off it |
| No water shimmer | LOW | **accept** (D4: "wanted if it costs no ROM0; otherwise still water") |
| `scene_mgr` gains `sm_dark_on_far` / `_off_far` (a mid-scene forced blank) | LOW | **accept** — behind `SF_SM_DARK`, far code, the feature that owns the registers; reviewed §7 |
| The `tidy` driver (8 % under the advised corner speed) as the measuring stick on SEVEN ARCHES | MEDIUM | **revisit after P1**: it was introduced because the bracket ran wide on advised speeds that were up to 7.2 % too high |
| `OWN_POLE` (a new circuit's event picks its own pole car) | – | balance lane's; not audited |
| START is not refused during the fade (silent) | LOW–MEDIUM | fix (W1) |
| The rescue on RUNWAY 27 now costs the fade + 120 ticks for every cause (stuck, OFF COURSE, SELECT) and resets the cones (silent consequence of §8's decision) | LOW | accept; say so in the spec |
| Rescues on ICE MIRROR / MAPLE KNOT / SEVEN ARCHES do NOT reseed (spec §8 names only strict or water layouts) | LOW, to be measured | `i2_rescue.py` not run |

Ambiguities resolved by the implementer that were looked at: which rescues
reseed (strict | water flags — as §8 says); what "never ahead" is measured
against (the rescue's own rule, the last waypoint not ahead of the car — the
spec's words); the hold's length against HARD's own hold (the longer of the
two, `fgt_water.asm:156-159` — sensible).

## 11. What was not verified

Everything marked *not started* / *in progress* above; `make bare-check`;
whole races on either console; anything on a second emulator (nothing here is
claimed to be an emulator quirk).

## Status of the deliverables (at the hand-over)

| brief item (B) | status |
|---|---|
| 1 clean rebuild → md5; the seven gates; budgets | **done** (§1) — md5 mismatch found |
| 2 `test_fgt_newtracks.py` + `…2.py` whole, NTSC | **done** (40 + 26 passed) |
| 2 water / cone / profile tests under PAL | **done** (7 failures: T1, T2) |
| 2 cheap edited modules | tracks, sky convert, records subset **done**; tools, laptimes **not started** |
| 3 per-criterion table A1–A8, A10, A11, D1–D7 | **in progress** (§3: rows marked) |
| 3 A9's "every rival finishes; completable on NTSC and PAL" | **not started** |
| 4 test-surface audit | **done** for the two newtracks modules (§4); the other edited modules only listed |
| 5 water invariant | **done** NTSC (§5.a) but for: a rival alongside (the pushing probe stopped unfinished), a fish-out after the flag (not produced); PAL lap re-run pending |
| 5 ice invariant | **done** (§5.b), class car only |
| 5 cobble invariant | **not started** (probe written) |
| 5 parts matter per surface | **not started** (probe written) |
| 5 shortcuts | ICE MIRROR **done**; RUNWAY 27's Threshold **done** (thin); SEVEN ARCHES, MAPLE KNOT, the seek on the emulator **not started** (the seek offline: done) |
| 5 the minimap; names / skies / records / songs on every screen; layouts 0..5 and 11 against int29 | **not started** (probes written) |
| 6 visual cold-read, a contact sheet a circuit | **done** as captures and strips for all five; **half the strips not looked at** |
| 7 65816 review | **done** by reading (§7); the read-before-write detector **not started** |
| 8 frame budget | **not started** (probes written) |
| 9 battery | **done** (§9; audit-2 F4) |
| 10 deviations | **in progress** (§10) |
| paper cuts | **done** (`docs/fgt/dx_paper_cuts_newtracks.md`, "Phase 2 — audit") |
