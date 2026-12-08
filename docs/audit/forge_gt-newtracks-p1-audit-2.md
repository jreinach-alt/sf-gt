# SUPERFORGE GT — five new circuits, phase 1 (the airport slice): audit-2

> **Complete.** Two auditors: the first was stopped part-way at the owner's
> request and handed over (`~/gt_resume/newtracks/audit_p2/STATE.md`);
> a second independent auditor finished it on the same clean build. Rows the
> second auditor re-ran are marked **(re-verified)**; rows taken from the first
> auditor's observations without a re-run are marked **(inherited)**. Neither
> auditor wrote any of the code under audit.

- **What this validates:** the remediation of audit-1's findings
  (`docs/audit/forge_gt-newtracks-p1-audit-1.md`, on `a9dce865`), as it stands
  at `5f7479df` (the tip of `claude/fgt-nt-engine` after phase 2, where the
  remediation was done alongside the phase-2 work). The phase-2 work itself is
  audited in `docs/audit/forge_gt-newtracks-p2-audit-1.md`.
- **Auditor:** an independent agent (not audit-1's, not the implementer),
  2026-12-07. Research only: no code was changed; the two reports and one
  section of `docs/fgt/dx_paper_cuts_newtracks.md` are the audit's only files
  in the tree. Probes are outside the repo
  (`~/gt_resume/newtracks/audit_p2/probes/`, their logs in
  `…/audit_p2/logs/`).
- **ROM:** `build/forge_gt.sfc` rebuilt in a clean worktree at `5f7479df`:
  6,291,456 B, md5 `6cdcd0e544cef914a526ead1568ebd6e`. (This is NOT the md5
  the implementer reported, `f440e6b8…`: the delivered image carries stale
  data for layouts 7 and 10 — the phase-2 report's finding P1. Layout 6 and
  the kernel are the same in both images, so nothing in this report depends on
  the difference.) The phase-1 kernel, where a test had to be shown red, is
  `a9dce865` built in a scratch worktree: md5 `7a416fcf…`, the audited phase-1
  ROM.

## Verdict: PARTIAL — F1 and F2 REMEDIATION VERIFIED; F3 REMEDIATION INCOMPLETE (PAL); no regression introduced

The two kernel remediations hold on both consoles. F3 is incomplete: two of
the three new F1 regression tests are RED under `SF_REGION=pal`. The second
auditor established why (A2-1 below): not a harness artefact but a streamer
defect latent since int29 (`fgt_stream.asm`, unchanged by this sprint) that
the new rimless whole-map check is the first test to see. It can leave one
wrong floor tile inside the window, and the audit drove a car to where it was
on screen — but only after a constructed one-tile step back; it was never seen
to happen on its own. The remediation did not cause it, so this is
INCOMPLETE, not INTRODUCED REGRESSION.

| finding (audit-1) | remediation | verdict |
|---|---|---|
| **F1** phantom cone (MEDIUM) | the list's rule: an entry is dropped only once its cell has LEFT the window, with no poke; a full list evicts only an entry 48 tiles or less from the centre | **REMEDIATION VERIFIED** — the mechanism is gone by construction; the three regression tests are green here and **RED on the phase-1 kernel** (shown below) |
| **F2** the floor after a far rescue (HIGH) | every rescue of the player's car on a strict or water layout fades, reseeds the window under forced blank, and empties the cones' list, queue and staged pokes | **REMEDIATION VERIFIED** — 0 of 16,384 cells wrong on the first lit frame and for 315 frames after, far and near, driving back toward where the car was |
| **F3** test surface (MEDIUM) | driven / rimless tests, finer cuts, a frame-budget test, two renames | **REMEDIATION INCOMPLETE** — verified on NTSC; two of the three F1 regression tests are RED under `SF_REGION=pal` (A2-1: the streamer's corner, a real defect that predates this sprint, not a phantom cone). The VBlank's end line is still unpinned |
| **F4** a later battery restamped downward (LOW) | none (argued: this build's mask is every bit) | **VERIFIED as argued** for this build under every mask; the round trip through the phase-1 image still loses layouts 7..10's records and bests, as audit-1 said — operational (take the phase-1 image off the card) |
| **F6** OFF COURSE takes a non-progressing car inside the cones (LOW) | none (accepted; open for the play pass) | **NOT REMEDIATED, by decision**; its cost grew by the reseed's 3.5 s |
| F5, F7 | (accepted / info at audit-1) | not in scope |

New in this pass:

| id | severity | finding | recommendation |
|---|---|---|---|
| **A2-1** | MEDIUM (test) / LOW (player; a real defect, latent since int29) | Under `SF_REGION=pal`, `test_a_knocked_cone_left_behind_in_every_direction…` and `test_the_map_and_the_list_never_disagree…` are RED at this tip. **Cause (second auditor, §A2-1 below):** on a frame where the streamer can stage only some of its slices (`FGTS_ONE`: a PAL two-tick frame or a late frame, `fgt_stream.asm:151-175`), one axis is left behind, and the other axis's new slice is staged over the CAMERA's span (`:340-344`) instead of the window the map actually holds. That leaves the window's trailing corner holding the tile from 128 cells away. Normally the next frame catches up and the cell leaves the window. **It persists if the window's centre steps back one tile on the lagging axis before that catch-up:** the audit constructed that step and saw the cell stay wrong 300 / 300 frames (and 2,500 / 2,500) with the car stopped, and **on screen (in the camera's visible floor) for 162 frames** once the car turned and drove to it. This was never seen to happen on its own | **fix the streamer**: stage every slice over the window the walk will leave (the final `ST_LAST_TX` / `ST_LAST_TY`, not `ST_CAM_*`); then the PAL tests pass unchanged. Add the cone tests to the PAL runs |
| **A2-2** | LOW | After any rescue on RUNWAY 27 every knocked cone stands again, including ones in view from where the car is put (the reseed empties the list: correct and consistent, but A11's sentence is not true across a rescue). Likewise a full list's eviction puts a cone back 48 tiles or less from the centre — inside the 46-tile view | **accept**; say so in the spec's A11 |
| **A2-3** | LOW | The full list's refusal ("every listed cone is near the window's edge: this one stands", `fgt_cones.asm:536`) leaves a standing, visible cone the car drives through with no knock. Not reachable in two driven attempts built for it (the window's centre runs 17 tiles ahead of the car, so sixteen cones would have to lie 31..46 tiles behind it in a 15-tile band); by reading the picture and the kernel stay consistent (cone standing, unlisted, knockable later) | **accept** |


## F1 — the phantom cone: REMEDIATION VERIFIED

**The finding** (audit-1 §4): a listed cone 56 tiles from the window's centre
was put back by a poke decided before, and written after, the frame's stream
slices; on the trailing edge the poke landed on the map word the entering
column had taken — a cone's tile 128 tiles on, where the world has none.

**The remediation, read** (`engine/features/fgt_floor/fgt_cones.asm`, diff
`a9dce865..5f7479df`):

- `fgtn_poll` (`:620-675`) no longer puts anything back. On the tick after the
  stream window's centre has moved (`US_CNPOLL` / `US_CNPOLLY` against
  `FGTN_WIN_TX` / `_TY`) it looks at all sixteen entries and frees every one
  whose cell is outside the window (64 tiles), **with no poke**: the map word
  already holds the cell the streamer brought in. `fgtn_drop`'s restoring poke
  is now reached from one place only, the full list's eviction.
- `fgtn_knock` (`:505-543`): with no free entry, the oldest entry within
  `FGTN_SAFE` = 48 tiles of the centre on BOTH axes gives way and its own tile
  is poked back; the assert at `:102` holds that poke clear of the edge
  (48 + (8 / 2 + 1) × 3 = 63 < 64). If every entry is farther out than that,
  the new cone is not knocked (`rts` at `:536`).
- This is audit-1's "leave the entry on the list until the cell has left the
  window, then drop it with no poke", taken to its end (no put-back band at
  all). It closes the mechanism by construction: no poke is queued for a cell
  near an edge the streamer can replace before the poke is written.

**Its tests, re-run** (clean build, NTSC): the three new / rewritten tests
pass — `a_knocked_cone_left_behind_in_every_direction…`,
`the_audits_pad_script_leaves_no_phantom_cone`,
`the_map_and_the_list_never_disagree_through_a_careless_drive` (in the
module's `40 passed`, §tails). Under `SF_REGION=pal`: see the PAL tail.

**Would the new tests have caught the bug? Yes — shown.** The implementer did
not confirm this. A detached worktree at `a9dce865` (the phase-1 kernel; its
build is md5 `7a416fcf…`, the audited phase-1 ROM), with this tip's
`tests/test_fgt_newtracks.py`, `tests/fgt_newtracks.py` and the pad script
copied in (two edits to the copy, both forced by the older kernel: `US_FISH`
does not exist there → read as 0; the `FGTN_SCRUB` source assert removed):

```
tests/test_fgt_newtracks_HEAD.py::test_a_knocked_cone_left_behind_in_every_direction_leaves_no_phantom_and_stands_again_a_lap_on FAILED [ 33%]
tests/test_fgt_newtracks_HEAD.py::test_the_audits_pad_script_leaves_no_phantom_cone FAILED [ 66%]
tests/test_fgt_newtracks_HEAD.py::test_the_map_and_the_list_never_disagree_through_a_careless_drive FAILED [100%]
E   AssertionError: frame 1826: 1 map cell(s) are neither the world's tile nor a listed cone's plain slab, first [(179, 94, 8, 1)] (col, row, got, want); list []; hits {7: (203, (283, 404), (2271, 3238)), 119: (1700, (179, 228), (1442, 1823))}
E   AssertionError: frame 208: [(197, 420, 8, 5)] (col, row, got, want); list []
E   AssertionError: frame 1341: 1 map cell(s) in VRAM are neither the world's tile nor a listed cone's plain slab, first [(343, 362, 8, 39)] (window centre (280, 334), list [])
================= 3 failed, 37 deselected in 101.43s (0:01:41) =================
```

All three go red on a phantom — a cone's tile (8) in a cell whose world tile is
something else, with the list empty: the pad script at audit-1's own cell
(197, 420) on frame 208; the driven lap on the north leg (the cell (179, 94), 128 rows up the column
from the cone at (179, 222)); the careless drive at (343, 362), 128 columns
from the cone at (215, 362). So the
driven test is a real regression test, not a lucky one: three independent
routes to red on the old kernel, all green on the new.

**Attacked on this kernel.** (a) The pad script itself: green, but note what
it now is — the knock's scrub changed from a sixteenth to a quarter, so after
frame 112 the car is slower than in audit-1's run and the script no longer
steers onto the edge phase (the test's docstring says so). Its value is on the
OLD kernel, where it is the exact reproduction. (b) PAL: the careless drive
recorded frame by frame (`probes/p2_careless.py`, 2,400 frames, the list
filling to 15): no cone's tile anywhere it should not be, no cell wrong two
frames running (see F3 for the one-frame corner cells). (c) The full list
(`probes/c1_fulllist.py`, class car and fastest car, pad only after a clean
reseed): down the last leg's inside cone wall (column 417: fourteen cones),
through the outside arc at its foot, up the runway and onto the first marker
cones — 21 knocks a run, the list's most 14; every entry left the list on the
frame its cell passed 64 tiles from the window's centre (offsets (0, −65),
(64, ·)), none was put back, none was visible then; **0 cells wrong three
frames running in either run**; no knock refused. The refusal branch was not
reached (A2-3): at the 17-tile lead the window's centre has over the car, the
column's cones had left the window 19 frames before the car reached the first
marker.

## F2 — the floor after a far rescue: REMEDIATION VERIFIED

**The finding**: a 68..71-tile strict-gate rescue on RUNWAY 27 showed wrong
floor for 30..32 frames (65 % of the visible tiles at the worst) and could
leave wrong cells in view for 226 frames; audit-1 added that the reseed must
empty the cones' list, queue and staged pokes.

**The remediation, read**: `engine/features/fgt_floor/fgt_water.asm`.
`fgtw_gate_far` (`:66-87`), called at `fgtr_rescue_now`'s head
(`fgt_race.asm:2812-2815`), refuses the immediate rescue for the player's car
on a layout whose flags say strict or water and starts `US_FISH`; `fgtw_tick`
(`:101-190`) fades 13, 11 .. 1, and at tick 8 masks the NMI, turns HDMA off
and blanks the screen (`sm_dark_on_far`, `scene_mgr.asm:481-496`), runs the
rescue's own code (`fgtr_rescue_l`), puts the camera behind the car, uploads
the 128 × 128 window round the new place (`fgtf_upload_seed_far`), re-arms the
streamer (`fgts_arm_l`) and **calls `fgtn_arm`** (`:154`) — the list's keys to
`$FFFF`, `US_CNLIVE`, `US_CNQN`, `US_CNNN` to 0, `US_SRAW` to road — then
unmasks (`sm_dark_off_far`). That is audit-1's recommendation, item for item.

**Attacked on the emulator** (pad only from the grid; `probes/r1_reseed.py`;
every lit frame from the first: all 16,384 cells of the window against the
world + list, the camera's visible tiles, the tree's own `map_errors`):

| run (NTSC, class car) | the rescue | first lit frame | the 315 lit frames after | cones |
|---|---|---|---|---|
| off the runway by the connector, west along the taxiway; then steered straight BACK at where the car was fetched from | the gate at CAR_LOST 239; 20 tiles west, 61 south | **0 of 16,384 cells wrong**; the car on the centre line at waypoint 11, at rest | 0 frames with a wrong cell, 0 visibly wrong tiles | the two cones knocked on the way out stand in VRAM, the list empty |
| straight on at the Turnpad (a near rescue: 11 tiles) | the fade, then the rescue | 0 wrong | 0 / 0 | two knocked cones stand again, list empty |
| down the marker row, three cones knocked, SELECT with them in view | the fade; 5.5 tiles | 0 wrong; list, queue, staged all 0 | 0 / 0; steered into the nearest cones again: knocked normally | **all three stand again, one of them IN VIEW from the new place** |

GREYWALL DAM: 61 fish-outs round the whole lap, both sides, slow and at
1,100 (4.3 texels a tick), 8 more driven against the lap, and the pause /
SELECT / twice variants (`probes/w1_water.py`): the first lit frame had 0
wrong cells in every one; with the 3-frame rule the 300 frames after had none
(the variant and reverse sets; the lap set's stale count was taken with a
1-frame rule that counts the streamer's own entering edge and is not used).
PAL (`SF_REGION=pal`, every 24th waypoint, 24 fish-outs): 0 wrong cells on
the first lit frame and 0 stale cells after in every case the probe timed
correctly; in three cases the probe's first version missed the black tick (on
PAL ticks 8 and 9 can share a frame, so the brightness shadow never reads
`$80` at a frame's end) and logged a later fish-out's place as the first's —
the probe is fixed (`w1_water.py`). **Re-run by the second auditor with the
fixed probe** (`SF_REGION=pal W1_STEP=24 w1_water.py lap`, `logs/w1_lap_pal.log`):
24 of 24 cases fell in; put back 0 or 1 waypoint BEHIND in every case, never
ahead; on the centre line (0.0 texels off) facing along it (≤ 0.1°), on road
or the start line; **0 of 16,384 cells wrong on the first lit frame in all
24**, 0 stale cells (3-frame rule) in the 300 frames after; first movement
121..131 ticks after the splash; no second fish-out within 150 frames; the lap
counted once across the four fish-outs at the line (re-verified).

One thing the player can see, by design and consistent between picture and
kernel: **cones knocked a moment ago are standing again after any rescue on
RUNWAY 27**, including ones in view. A11's "a knocked cone is gone and stays
gone while you can see where it was" holds between rescues, not across one
(LOW; accept — "the marshals reset the course" under the fade — and say so in
the spec).

## F3 — test surface: REMEDIATION VERIFIED on NTSC, INCOMPLETE on PAL

| audit-1 asked | done | verified |
|---|---|---|
| the stands-again cycle driven, not teleported | `test_a_knocked_cone_left_behind_in_every_direction…`: pad only from the grid, four legs, a lap on | green on this kernel (NTSC), RED on the phase-1 kernel (F1 above) |
| the whole-window invariant rimless, and driven away | `Race.map_errors` (all 128 × 128, against the window the picture holds), used every frame by the three tests | as above |
| finer cuts than gross chords, against the class car | `test_a_line_just_through_the_inside_cones_never_pays` ×2 — and it FOUND a paying line at a sixteenth (hence the quarter) | green; re-measured by the audit's own lines (phase-2 report §5.e) |
| event 6's PAL frame budget pinned | `test_the_start_of_a_new_event_fits_its_frame` ×10 (events 6..10, PAL + NTSC, HARD, the first 40 s) | green; whole races remain tool runs |
| the VBlank's end with pokes | **not pinned** (said by the implementer: needs the profiling build) | open, LOW: measured by tool in phase 1 (line 254); not re-measured with the list's new whole-list sweep on a window step |
| two tests asserting variables under a behaviour's name | renamed (`…generated_song_rows…`, `…surface_code_the_race_holds…`) | ✓ |

**The gap: `SF_REGION=pal`.** On PAL two of the three F1 regression tests are
RED at this tip:

```
SF_REGION=pal tests/test_fgt_newtracks.py -k "knocked_cone or stands_again or left_behind or never_disagree or crossing_a_cone_wall or pad_script"
tests/test_fgt_newtracks.py::test_a_knocked_cone_is_plain_slab_in_the_map_and_gone_from_the_picture PASSED [ 20%]
tests/test_fgt_newtracks.py::test_a_knocked_cone_left_behind_in_every_direction_leaves_no_phantom_and_stands_again_a_lap_on FAILED [ 40%]
tests/test_fgt_newtracks.py::test_the_audits_pad_script_leaves_no_phantom_cone SKIPPED [ 60%]
tests/test_fgt_newtracks.py::test_the_map_and_the_list_never_disagree_through_a_careless_drive FAILED [ 80%]
tests/test_fgt_newtracks.py::test_crossing_a_cone_wall_at_speed_knocks_a_cone_on_the_emulator PASSED [100%]
E   AssertionError: frame 1449: 1 map cell(s) are neither the world's tile nor a listed cone's plain slab, first [(118, 140, 71, 1)] (col, row, got, want); list [(179, 222), (179, 224), (179, 226), (179, 228)]; …
E   AssertionError: frame 787: 1 map cell(s) in VRAM are neither the world's tile nor a listed cone's plain slab, first [(172, 306, 5, 1)] (window centre (237, 371), list [(221, 346), …])
====== 2 failed, 2 passed, 1 skipped, 35 deselected in 102.46s (0:01:42) =======
```

It is **not a phantom cone and not F1**. The audit re-ran the careless drive
on PAL with a record instead of an assert (`probes/p2_careless.py`, the same
seed): in 2,400 frames two cells were ever wrong, each for ONE frame, each
exactly the held window's corner (−64, −64 tiles from its centre), each on the
frame after a PAL two-tick frame in which the window stepped on both axes at
once (e.g. frame 786: two ticks, (235, 371) → (236, 370) with `US_SMAX` 1;
frame 787: (172, 306) reads 5 where the world has 1; gone the frame after,
when its column left the window). Neither was a listed cell, a cone's tile by
rule, or within the camera's 46-tile view; 0 cells were wrong two frames
running. A plain lap on PAL (RUNWAY 27 3,000 frames, SUNSET BAY 2,400 frames,
the sweep's driver, every frame, no hold) showed none at all, and NTSC none.
The streamer (`fgt_stream.asm`) is unchanged since int29, so whatever the
corner does on a diagonal step under the two-tick pace (`FGTS_ONE`) it did
before this sprint; the zero-tolerance rimless check is what now sees it.

(The paragraphs above are the first auditor's (inherited); what follows is
the second auditor's.)

### A2-1 settled: a streamer defect (latent since int29), not a harness artefact

**Mechanism, read** (`engine/features/fgt_stream/fgt_stream.asm`). `fgts_tick` walks the window's
staged-through centre (`ST_LAST_TX/TY`) toward the camera's (`ST_CAM_TX/TY`) one tile at a time, rows
first (`fgts_rows`, `:202-247`) then columns (`fgts_cols`, `:249-294`), at most `US_SMAX` slices an axis.
Each entering ROW is staged over the columns of the CAMERA's window (`fgts_stage_row`, `:340-344`:
`wc = ST_CAM_TX - 64`), each entering COLUMN over the camera's rows. When both axes are caught up in the
frame, CAM = LAST and the two agree. When a slice-limited frame leaves one axis behind — `FGTS_ONE`
(`:151-175`: a PAL two-tick frame or a late frame; at a lag of exactly two tiles one slice an axis) or the
rescue's easing (`US_SMAX` 1) — the other axis's entering slice spans CAM's range on the lagging axis, one
tile PAST the window the map now holds (LAST). The map then holds, at LAST's trailing corner, the cell
128 tiles on: the entering slice wrote the leading cell into the corner's VRAM word.

**Matched to the PAL observations** (`logs/p2_careless_pal.log`, `logs/a1_corner_hop_pal.log`): frame
785 a late frame (lag 1 → nothing staged); frame 786 a two-tick frame, LAST (235,371) → (236,370), CAM
(237,370) — `US_SMAX` 1. Row 306 was staged over columns 173..300, so the word of (172,306) took world
(300,306) = 5 (world (172,306) = 1): exactly the 5-for-1 the test reported. The second case (frame 1052,
(212,276) reading 121) is the column-first mirror image: column 212 staged over rows 277..404, the corner
took world (212,404) = 121. Offline check of both against the converted floor: exact.

**Transient in the observed cases**: the next frame (normal pace) stages the lagging column, LAST
catches CAM, and the corner cell leaves the window — so one frame, 64 tiles from the centre, never in
view. That is why the PAL whole-map tests see it once and the plain laps never.

**It can persist, and it can come into view** (`probes/a1_corner.py`, PAL, the careless drive replayed
to the frame after the event; the only intervention is the car moved back on the lagging axis — the
stand-in for the window's centre stepping back one tile before the catch-up):

| run | intervention | the corner cell (172,306) afterwards |
|---|---|---|
| `hop` | car 12 texels back on x, stopped | wrong (5 for 1) in **300 of 300** frames standing |
| `hop` +40 | car 40 texels back on x and y, stopped | wrong in 60 of 60 frames standing |
| `hop` +40, then reverse with right lock, turn, drive at it (record: `docs/audit/forge_gt-newtracks-p2-audit-1/a2_1_corner_in_view_pal.json`) | (as above) | **in the camera's visible floor while wrong for 162 frames** (the tree's `visible_tiles(camera())`), until the car was 6 tiles from it and RUNWAY 27's lost-car rescue reseeded the window |
| `hop` +12 / +40 with left lock (and +12 right) | – | the window's centre stepped forward on an axis within 7..30 frames: the cell left the window (no harm) |
| `hop` +12, then Y held (with and without lock) for 2,500 frames | the car did not move | wrong in all 2,560 frames, inside the window, never visible (the car never turned to it) |

The natural trigger (the centre stepping back on exactly the lagging axis on the next frame) was NOT
observed in any run (careless drive 2,400 PAL frames; laps; the scans): the cell is wrong at a window
corner 64 tiles out for one frame, then gone. It needs a late or two-tick frame with a two-tile lag on one
axis, a one-tile reversal of that axis on the next frame, and then a car that turns back toward that corner
— the reversal is what a wrong-way spin or a three-point turn makes, and on RUNWAY 27 / GREYWALL DAM a long
stay off the line is reseeded away, but on the other ten circuits nothing clears it until the cell leaves
the window.

Severity: **MEDIUM as a test defect** (two committed regression tests RED on PAL), **LOW for the player**
(one 8-texel tile, a construction needed; latent since int29, not introduced by this sprint).
Recommendation: **fix in the streamer** — stage each slice over the window LAST will hold after this
frame's walk (walk both axes, then stage rows over the final `ST_LAST_TX` range and columns over the final
`ST_LAST_TY` range), which makes VRAM equal the LAST window every frame and turns the PAL tests green with
no change to them; or, if the streamer is not to be touched this sprint, give `map_errors` an explicit
model of the hybrid (the trailing corner cells of a lagging axis excused for the frame) and file the
persistence as a known defect.

## F4 — a battery restamped downward: NO REMEDIATION NEEDED IN THIS BUILD (verified); the hazard stays in the phase-1 image

The implementer changed no code and argues this build's mask is every bit
(`$80 | $1F`), so its stamp cannot clear one. Verified (`probes/b2_masks.py`):

- **This ROM under every mask it could meet.** A battery this ROM wrote, a
  player's record put on layouts 6..10 (NORMAL) and a best on each, restamped
  `$81`, `$83`, `$87`, `$8F`, `$9F`, `$91`, `$95` (and 'L' v1 / 'P'): as
  loaded, exactly the layouts whose bit is set keep record and best, the rest
  take seeds / are cleared, layout 11's best always kept; saved as `$9F` /
  `$9F` every time.
- **The round trip, step by step.** The phase-1 fixture → this ROM: saved as
  `$9F`, layout 6's records kept. A player's records (1006..1010 'AUD') and
  bests written under `$9F` → **the phase-1 ROM** (`7a416fcf`, built in a
  scratch worktree): all load intact, **saved as `$81` / `$81`** with the
  records still in the block → this ROM again: layout 6 kept (1006 'AUD',
  best 2006), **layouts 7..10 reseeded (BLI / FUR / DEM / KEE) and their bests
  cleared**. Audit-1's F4, exactly; nothing this build could do differently
  prevents it — the restamp is the phase-1 image's.

Residual risk LOW and operational: the phase-1 image is on the owner's card
(`H:\snes\superforge_gt_nt1_7a416fcf.sfc`). **Recommendation**: take it off
the card when the phase-2 image is staged (or never copy a phase-2 `.srm`
under its name). No code change asked.

## F6 — OFF COURSE takes a car inside the cones that is not progressing: NOT REMEDIATED (accepted, open for the play pass)

Unchanged by decision (`docs/fgt/HANDOFF.md` §6.2). One thing phase 2 added to
it: that rescue is now the fade + reseed + 120-tick hold, so a driver who
reverses or drives the wrong way inside the corridor for four seconds on
RUNWAY 27 now loses about three and a half seconds more than in phase 1, and
every cone he has knocked stands again. Still LOW; **accept / defer** to the
play pass as the implementer says. Not driven here.

## Test tails (verbatim)

```
tests/test_fgt_newtracks.py  (NTSC, whole, the clean build)
tests/test_fgt_newtracks.py::test_a_knocked_cone_left_behind_in_every_direction_leaves_no_phantom_and_stands_again_a_lap_on PASSED [ 55%]
tests/test_fgt_newtracks.py::test_the_audits_pad_script_leaves_no_phantom_cone PASSED [ 57%]
tests/test_fgt_newtracks.py::test_the_map_and_the_list_never_disagree_through_a_careless_drive PASSED [ 60%]
======================= 40 passed in 1153.45s (0:19:13) ========================

SF_REGION=pal tests/test_fgt_newtracks2.py -k "water or fish_out or rival_pushed or far_rescue or without_strict or …"
tests/test_fgt_newtracks2.py::test_falling_in_the_water_always_costs_seconds_and_never_gains_ground PASSED [  7%]
tests/test_fgt_newtracks2.py::test_the_fish_out_is_a_fade_a_reseeded_floor_and_a_held_car PASSED [ 15%]
tests/test_fgt_newtracks2.py::test_a_rival_pushed_at_the_water_stays_on_its_line PASSED [ 23%]
tests/test_fgt_newtracks2.py::test_a_far_rescue_on_runway_27_fades_and_leaves_no_stale_tile PASSED [ 30%]
```

(The PAL cone tail is in F3 above; the phase-1-kernel tail in F1.)

## What was not verified

- F1 by a steered edge-phase attack on the new kernel (audit-1's closed-loop
  controller): the put-back it raced against no longer exists; the whole-map
  runs stand in for it.
- The full list's refusal on the emulator (A2-3: read only; a list poked full
  was not tried by either auditor).
- A2-1 happening on its own: the persistence and the view were shown only
  after a constructed one-tile step back of the car (the natural trigger needs
  the window's centre to step back on exactly the lagging axis on the next
  frame; not seen in 2,400 careless PAL frames or in any whole-window lap, PAL or
  NTSC). Not tried on a second emulator — it is a reading of the streamer's
  code confirmed byte for byte against the converted floor, not an emulator
  claim.
- F6 by driving; the VBlank's end line with the list's new whole-list sweep.
- `make bare-check`.

## Status of the deliverables

| brief item (A) | status |
|---|---|
| read each remediation diff against the finding's recommendation | **done** (F1, F2, F3, F4, F6) (inherited) |
| re-run the remediation's tests, NTSC | **done** (40 passed, whole module) (inherited) |
| re-run them on PAL | **done** — two RED (inherited); cause established: A2-1, the streamer (second auditor) |
| F1: replay `f1_pads_ntsc.json` | **done** (green here; red on the phase-1 kernel) (inherited) |
| F1: show the driven test RED on the phase-1 kernel | **done** (3 of 3 red) (inherited; the patched test copy is `…/audit_p2/evidence/test_fgt_newtracks_HEAD_for_p1_kernel.py`) |
| F1: PAL | **done**: no phantom in the careless drive's record; the driven four-leg lap on PAL fails on A2-1's corner cell at frame 1449, so "stands again a lap on" is NOT shown on PAL (inherited) |
| F1: the full-list eviction rule | **partial**: two driven runs, no refusal, no eviction (the list's most 14); the eviction is covered only by the tree's careless drive (inherited) |
| F2: far and near rescues on RUNWAY 27, first lit frame + 300 frames, driving back | **done** NTSC (inherited); PAL: the tree's test (green) and the second auditor's reseeds with START pressed in the fade on PAL (first lit frame 0 wrong, 16 cases) |
| F2: fish-outs on GREYWALL DAM, first lit frame + 300 frames | **done** NTSC (inherited); **done** PAL (re-run with the fixed probe: 24 of 24 clean, second auditor) |
| F2: knocked cones in view at a reseed | **done** (they stand again: A2-2) (inherited) |
| F4: the round trip; this ROM under every mask | **done** (inherited) |
| F6 | read only; **not driven** |
| aggregate verdict | **PARTIAL**: F1, F2 REMEDIATION VERIFIED; F3 REMEDIATION INCOMPLETE (PAL red; cause A2-1, a pre-existing streamer defect); F4 verified as argued; F6 not remediated by decision. No regression introduced |
