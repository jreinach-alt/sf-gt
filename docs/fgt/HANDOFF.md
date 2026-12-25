# SUPERFORGE GT — handoff (updated 2026-12-07, int29 = v0.13.0: NEON HARBOR's dark synth-pop race song)

> **Working notes, kept as history.** These were written for whoever worked on the
> game next, while it was in private branches: the branch names, paths and "nothing
> is pushed" below describe that time. For what the game is now, read the README and
> [`design.md`](design.md).

For whoever picks this up next: the state, what is verified and what is not,
and the open items in the order I would take them. Round 2 (the gameplay
round) closed with this file; round 3 (the owner's second requests: the
initials screen, rivals' lanes and lines, rebalancing; and the remediation
of audit-5) updated it; the baked-lines rollout (the rivals follow lines
baked by the build, every circuit) updated §§1–4; the lap-times sprint
(branch `claude/fgt-laptimes`, from int3) added the lap board, personal
bests and course records (§2 "Lap times", §3, §4, §5).

## 1. Where everything is

| | |
|---|---|
| Branch with the game | `claude/fgt-baked-lines` (the baked-lines spike and its rollout, from `claude/forge-gt-next` at `75d530d9`; not merged). `claude/forge-gt` (worktree `.claude/worktrees/showcase-build`) and `claude/forge-gt-next` (worktree `.claude/worktrees/forge-gt-dev`) hold round 3 and audit-8 — develop in a worktree of your own, keep one frozen for long test runs and audits |
| Nothing is pushed | no remote branch, no PR. Pushing was never asked for |
| The ROM | `make forge_gt` → `build/forge_gt.sfc`, 6 MB ExHiROM since `claude/fgt-exhirom` (4 MB LoROM before; design.md §3.1). `build/` is git-ignored; the build is deterministic. Round 3's final game: see the last commit message for its md5 |
| Toolchain for every shell | `export PATH=$HOME/toolchains/src/cc65/bin:~/SuperForge/.venv/bin:$PATH`; give each emulator process its own `SF_MESEN_HOME` |
| The record | `docs/fgt/design.md` (what the game is and every measured number), `docs/audit/forge_gt-audit-{1..8}.md` + `-remediation-*.md`, `docs/audit/forge_gt-gameplay-impl.md` (round 2), `docs/fgt/baked_lines_spike.md` (the spike), `docs/audit/forge_gt-lines-impl.md` (the rollout: what changed, every measurement with its command, what each test reads), `docs/fgt/dx_paper_cuts_*.md` |
| Not mine, do not commit | the main checkout (`~/SuperForge`, branch `claude/motif-library-build-eH4xg`) has two modified `reports/audio_agent/copilot/spike_multivoice/*.v2.json` files and untracked audio spike files: the owner's own work |

## 2. What the game is now

**Tested on real hardware** (2026-11-22). The owner has played the game on
their own 1992 US (NTSC) Super NES and reports that it "performs great". It is
the first report from a real console. Everything in §3 was measured on the
emulator.

The first round (through `c9785fd9`): eight Blender-modelled cars, six Mode 7
circuits, twelve events, twenty parts, eleven original songs, a career on
battery RAM; four independent audits, all findings fixed or recorded.

The gameplay round (three commits after it), from the owner's play-test:

- **Steering**: a held d-pad is an arc at the tyres' limit and scrubs nothing;
  a slide is asked for with the handbrake (A). Softer grass and sand.
- **Rivals**: a rival is a car and one of nine drivers (corner share, top-speed
  share); each event's field is designed against the class's stock car
  (then `tools/fgt/field_estimate.py --design`; since the baked-lines rollout
  `tools/fgt/field_design.py`, the estimator deleted) and checked on the emulator
  (`tools/fgt/field_sweep.py`). One-way catch-up: a rival well ahead eases;
  nobody is sped up.
- **Parts** in any order — since tuning phase 1 only the parts the car's class
  takes, each stat up to the car's ceiling, with the class shown as a badge
  (design §1.1, §3; `docs/audit/forge_gt-tuning-phase1-impl.md`). Since its
  remediation every part on a list raises a level whatever was fitted
  before, the ceilings need the whole list, class S has three works parts
  of its own, and the classes overlap by measured lap time
  (`tools/fgt/tuning_laps.json`; `docs/audit/forge_gt-tuning-phase1-remediation-1.md`).
  A car's factory spec is its stock levels only — no part is ever marked
  fitted on a new car.
- **Three careers** on the battery under three initials (DRIVERS and NEW
  DRIVER pages; erase asked twice). Since tuning phase 1 the save block
  carries its format's version: a slot of any other version is empty
  (design §3; no migration).
- **OPTIONS**, saved per career: km/h ↔ mph (HUD digits, label, and TYRES →
  TIRES in the tune shop); automatic ↔ manual gears on R / L. The gear is on
  the HUD in both modes.
- **Rescue**: the stuck count leaks instead of clearing (a car held square to
  a flat wall was never rescued).

The baked-lines rollout (this branch): the rivals no longer steer. On every
circuit they FOLLOW one of three lines baked by the build (INSIDE for the
two quickest, MIDDLE for the middle car, WIDE for the two slowest), each with
its own speed profile; they leave the grid on their column's lane and take
their line one at a time, in the grid's order (the pace order); a shoved rival eases back on an S-curve and keeps
accelerating; a quicker rival passes on whichever other line stays apart
long enough. The twelve fields were redesigned against them
(`tools/fgt/field_design.py`). design §1.2 says how; the impl record says
what was measured.
Round 4, front end (branch `claude/fgt-round4-front`, record
`docs/audit/forge_gt-round4-front-impl.md`): weights in lb with mph; the
title's sweep, glints and glowing prompt (`engine/features/fgt_title`, ideas
not built in `docs/fgt/title_ideas.md`); the title's code `← ↑ ↓ → ↑ ↓ → ↑ L R`
starts a DEBUG session for the power-on: each career chosen opens with every
event and 5,000,000 CR in RAM only, and nothing is written to the battery;
HOME's SAVE reads DEBUG MODE, greyed (design.md §3). Then the owner's
power-on intro: the SuperForge emblem rolls in like a tyre, the logo's card
with its diagonal lines fades in and out behind it, the emblem shrinks onto
the car's front wheel as the title fades in, and is swapped for the wheel;
START skips (design.md §3 "The power-on intro", `tests/test_forge_gt_intro.py`;
every test that passes the title now skips it first: `play.Career.pass_intro`).
Its audit is owed.

Lap times (branch `claude/fgt-laptimes`, from `claude/fgt-int3` at `938c733a`;
not merged): the owner's "track each lap time, then display them at the end
of the race … If you set a new record, either your personal record or a
'world record' it should display that." Each lap's split is stored as the
player crosses the line (a far call on that tick only); RESULTS shows a
board across the screen — every lap, the quickest in gold, the total, the
career's PERSONAL BEST on the circuit and the COURSE RECORD with its
holder's initials — and NEW PERSONAL BEST / NEW COURSE RECORD banners. A
best lap per circuit per career (`SV_PB`, the block now 72 bytes, format
4); the course records one checksummed block for the cartridge, seeded from
the rivals' designed laps by `tools/fgt/rec_seeds.py` at build time. A DEBUG
session shows and compares but saves nothing. design.md §3 "Lap times and
records"; the tests `tests/test_forge_gt_laptimes.py`.

The difficulty ladder (branch `claude/fgt-max-modes`, merged in int16):
NORMAL, HARD, then MAX, MAX 2X .. MAX 9X — eleven levels kept with the
career (`SV_LEVEL`, chosen on OPTIONS). Every MAX level is HARD plus: only a
win opens the next event; prizes x (1 - p) and prices x (1 + p), rounded up
to the next 100 CR (p = n x 10 % on MAX nX); the rivals x (1 + p). design.md
§1.2 "Difficulty"; `tests/test_forge_gt_max_modes.py`.

The ending (branch `claude/fgt-ending`, from `claude/fgt-int13-audit2` at
`578075d3`; merged in int16): the owner's "winning the race should be the
requirement" and "fireworks, that increase in quantity at each Max level".
A GRAND FINAL won in first place: RESULTS saves the win with the career's
CHAMPION mark (`SV_CHAMP`, byte 71: the highest level won at + 1), and its
CONTINUE plays the ending once — a title card, the car on a podium under
sprite fireworks (F(L) = 2 + L at once, 12 at MAX 9X, a per-band cap that
keeps every line inside 32 sprites / 34 slivers), a short credits roll, then
HOME. The mark shows on HOME and DRIVERS. `engine/features/fgt_end`, all far
code; design.md §3 "The ending"; `tests/test_forge_gt_ending.py`.
`fgen_level`, the one read of the level, reads the ladder's `US_LEVEL`
(int16): a GRAND FINAL won on MAX nX pays that level's prize and plays the
ending with MAX nX's card, mark and fireworks.

Controls: B throttle, Y brake, A handbrake, d-pad, START pause, SELECT rescue,
R / L gears (manual). Menus: A / START accept, B back, Y sell / erase.

## 3. What is verified, on which bytes

**int29 (v0.13.0): NEON HARBOR's dark synth-pop race song**
(`claude/fgt-int29`, the preview `a7cdc1c9` on int27 `410fa00f` plus this note; ROM
`86cff7d62b807dbcc8a528c82e1746b8`, the preview's: this commit changes docs only).
The owner chose it over an earlier take of the same brief (built locally as int28, never
published): it is the song for the city street circuit.
- `race_b` is new: F♯ natural minor, 135.1 BPM, straight sixteenths, a 4-bar intro and a 41-bar
  loop of 72.8 s, in the manner of 1990s-era dark synth-pop; its `win` and `lose` stings are new
  too. Every voice is a library file byte for byte. Details: `assets/fgt_audio/songs/race_b/CHANGES.md`.
- Clean room: written from a genre-level style guide only. A similarity check of its 34 phrases
  against the survey's readable vocal openings and instrumental riffs flagged nothing.
- Checked on the preview ROM: one NEON HARBOR race, NTSC, lockstep, identical to int27 frame for
  frame (the race scene is reached 6 frames sooner: the bank is smaller);
  `test_fgt_audio_banks.py` 6 passed; `test_forge_gt_audio.py` circuit song and fade tests
  4 passed; `test_forge_gt_musictest.py` 5 passed; cleanroom and width-check clean.
  Not run: PAL, the long suites.

**int27: PINE RIDGE's guitar-pop race song**
(`claude/fgt-int27`, the preview `f4f6d2ab` on int26 `753016a4` plus this note, local only; ROM
`7d6a4dff4171ef3ceec9475bc023f553`, the preview's, because this commit changes docs only).
The owner chose the preview: "that came out really well. Fold it in."
- `race_e` is new: D major, 156 BPM, straight eighths, a 4-bar intro and a 52-bar loop of 79.9 s,
  in the manner of 1960s British guitar pop. Its `win` and `lose` stings are new too. Every voice
  is a library file used byte for byte. Details are in `assets/fgt_audio/songs/race_e/CHANGES.md`.
- Clean room: the composer wrote from a genre-level style guide only. A melody similarity check
  of its 21 phrases against the survey's readable vocal openings flagged nothing.
- Checked on the preview ROM: one PINE RIDGE race, NTSC, lockstep, identical to int26 frame for
  frame (the green comes 3 frames sooner because the bank is smaller);
  `test_fgt_audio_banks.py` 6 passed; the per-circuit song and fade tests 2 passed; the music
  test's sting loop 1 passed; cleanroom and width-check clean. Not run: PAL, and the long suites.

**int26: a course-record table for each difficulty level**
(`claude/fgt-records`, from int25 `44b4957d`, local only; ROM
`1dd7094bdd40daa5e4e8d864499098ec`, silent `d3598ba56e10732d81c8f939edd84fab`,
`<resume>/builds/superforge_gt_int26_1dd7094b.sfc` / `..._silent_d3598ba5.sfc`;
notes, the per-level table and screenshots `<resume>/records/int26_NOTES.md`).
The owner's report: 2nd at SUNSET BAY (ROOKIE CUP 1, NORMAL), right behind the
leader, and NEW COURSE RECORD came up.

1. **Eleven tables, one a level** (NORMAL, HARD, MAX .. MAX 9X), twelve
   layouts each: one 796-byte battery block of its own (`LR_*`, claim
   `fgt_lrec_ram` at $154, magic 'L' + `FGT_LREC_VERSION`, its own
   checksum). `FGT_SAVE_VERSION` is unchanged, so careers load as they were.
   Every battery claim is now pinned with `at`: the allocator packs the
   largest claim first and would have moved the careers. 1,136 of 2,048
   bytes used.
2. **The seeds are each level's leading car, minus 3 ticks, no margin**
   (`tools/fgt/rec_seeds.py`, at build time, with the ROM's per-level
   scaling). The rivals measured never lap more than 3 ticks under the
   model.
3. **RESULTS holds the race's best lap against the race's level**
   (`US_LEVEL`) and labels it: "NORMAL RECORD", "HARD RECORD", "MAX 9X
   RECORD". An equal lap is not a record; rivals never set one.
4. **Migration at power-on** from the int20..int25 single table: shipped
   seeds are left; each player record goes to its career's level (NORMAL if
   no career or several at different levels hold the initials) only if
   quicker than that level's seed. Nothing is written at power-on; the next
   save writes the block. The careers are never touched.
5. **Tests:** `tests/test_fgt_records.py` (34 pad-driven races: every level
   on three layouts, the owner's case, a real HARD record; the migration
   batteries). Test lines and gates are in `<resume>/records/int26_NOTES.md`.

**int24: SAKURA RING's race_f and the recomposed title** (`claude/fgt-int24`,
from the library swap's audit-2 `c3d3ba41`, local only; ROM
`8bf6069dd95bc8851b462f2671663fb9`, silent `0a82ec1acb5429058c1fa68bf07eddc5`,
`<resume>/builds/superforge_gt_int24_8bf6069d.sfc` / `..._silent_0a82ec1a.sfc`;
notes and recordings `<resume>/int24/`). Audio only; the game code is
unchanged but for one constant.

1. **race_f** is SAKURA RING's J-pop song with its own win and lose
   (`8a445891`, unchanged). Its bank's bytes are identical to the preview
   ROM's (`superforge_gt_sakurajpop_1646a783`).
2. **The title is the recomposed title the owner chose** (title_new,
   `228b06e4`; `4b5db70e`), in its own `title` bank: six voices derived from
   the library (`assets/fgt_audio/library/README.md`) and six of the game's
   samples, with the eight-beat intro restored as option A did it
   (`a09affc4`) so the hook keeps its frame.
3. **The boot load is a size rule.** The title's first note is on frame 95
   (91 PAL) only while `ceil(common / FGT_BOOT_SLICE) + ceil(song /
   FGT_BOOT_SLICE)` is 72. The new bank is 19 KB, so `FGT_BOOT_SLICE` is
   304 and the bank carries 51 silent BRR blocks (`"boot_pad"` in
   `banks.json`): 64 + 8 frames. Re-tune both if the title changes size
   (`audio_banks.py report` prints the line).
4. **Measured:**
   - First note and hook: 95 / 262 on NTSC, 91 / 230 on PAL. The shipping
     ROM reads 95 / 262 and 91 / 231.
   - Lockstep race identity against `c3d3ba41`: SAKURA RING NTSC and
     PINE RIDGE PAL, 0 differing cells.
   - The stings play at the flag with no bank reload (win and lose).
   - The ROM recordings match their references in every octave band to
     8 kHz within 0.5 dB.

   Test lines and gates are in `<resume>/int24/NOTES.md`.

**int23: the int22 audit-2 remediation** (`claude/fgt-int23`, from
`claude/fgt-int22-audit2` `3ae0a8ed`, local only; ROM `2b3a59a039d8754f51e5ebf84b5bfb17`, silent `3d6a3edfb1d812c36322b5df2ffa15ea`,
`<resume>/builds/superforge_gt_int23_2b3a59a0.sfc` / `..._silent_3d6a3edf.sfc`;
tools and logs `<resume>/int23_tools/`). The audit: `docs/audit/forge_gt-int22-audit-2.md` (N-1 … N-4).
One commit an item:

1. **N-1, the way round's cost** (`1a3091e4`). Measured with a profile link of
   a tree copy that stamps the beam at fgtl_round / fgtl_rbusy's thunks
   (`int23_tools/rprof_patch.py`, `-D FGT_RPROF`; per-routine accumulators
   `rprof_seg.py`) on the balance record's race with its scripted lap-1 spin
   (`spin.py`, field_sweep.race `--mistake 150`): int22's search cost 33..130
   lines (a failing one 89..92 on NTSC STREET CUP 2, every turn of the rival
   waiting; a successful one 57..83, most of it the floor reads — fgtl_froad
   ~3.5 lines a call, up to nine a search — and the switch onto the new line,
   ~18), and two rivals could search in one tick. The fix, in two parts:
   - **result-identical speed-ups**: each line's offset at the player's car
     read once a search (fgtl_rln0) and at this car once (fgtl_rdat); the
     cars in the way gathered once (fgtl_rclr0: fgtl_clearr is four
     compares); the strip tested before the floor; the second look only the
     side the first did not try (int22 re-tried both); the ways kept in
     order nearest their line first as they are found (@add, key |E| * 8 +
     line) and tried in that order until one is taken (@pick) — the floor
     read only for those; fgtl_dn copied far for fgtl_froad (fgtl_dnf).
     With the cap compiled out, the three spin races are **tick for tick
     identical to int22's** (STREET CUP 2 8,795 ticks, PRO TROPHY 1 11,010,
     ROOKIE CUP 1 7,428; `cmpt.py`); a search now costs 36..69 lines
     (successful 37..55, failing 54..59);
   - **the cap, by the race tick** (the same on either console): one search
     in any two ticks (US_RLAST, FGT_LN_RGATE 2 — so at most one in a PAL
     frame), and none for FGT_LN_RCOOL (16) ticks after a car's own search
     found nothing (US_RNEXT); the car follows the player's car meanwhile,
     as it did. New race words (state.toml): rlast, rnext, rclr, rlq, rld,
     rcc, rce, rcn. ROM0 1,386 B free (int22 1,408), FARCODE 15,365.
   The test that was missing: `tests/test_forge_gt_spin_frames.py` (the
   spin race on STREET CUP 2, PRO TROPHY 1 and ROOKIE CUP 1, NTSC and PAL;
   every frame's US_LOAD_V and US_FRAMES, and a rival seen going round the
   spun car). The frame table is below.
2. **N-2, the rival at rest behind a car stopped dead** (`014e2534`). int22's
   option (c), a different swerve for a car at rest: from FGT_LN_RSNAP (18
   texels) behind, nearer than the 16-texel swerve may begin, a rival AT
   REST (under FGT_LN_RREST, a quarter texel a tick) takes an 8-texel swerve
   (PS_RSNAP = PS_RSHORT | PS_RTINY: the run 64 >> 3; fgtl_maneuver runs MK
   3), on its own side or crossing behind the car on the second look; the
   boxes clear from 17 texels on every heading for any start up to 13
   texels across either way (the stopped module's geometry test, extended).
   Raced (`n3probe.py`, the kernel test's own pdrive on SUNSET BAY 30 %
   driven onto WIDE and stopped dead from speed: WP 63, station 186, 1.8
   texels off WIDE — the audit's stop): rival 2 by in 3.7 s and every rival
   home, no contact, no wheel off the road (int22 and the N-1 build alone:
   rival 2 at rest for the race). The case is in DRIVEN
   (`sunset-30pc-on-wide-stopped-dead-from-speed`), not an xfail.
3. **N-3, RED MESA 40 %'s seven run-off ticks: not the way round** (no
   change). Every off-road frame logged (`n3probe.py 4 0.40`): rival 4 with
   CF_PASS 0 and CF_MK 8 (a FIRM rejoin), 12.7 → 9.4 texels inside INSIDE,
   3..7 stations AHEAD of the car just stopped there, at speed — a rejoin
   after a push by the driven car stopping dead on its bumper, not a pass
   round it (its encounters with the stopped car, laps 2 and 3, are clean).
   The bake's margin for the round offset is not involved; the push's
   FGT_LN_ROOM (28 texels from the centre) lets a pushed car onto the
   run-off, as in a race. Not added to DRIVEN (it would be red on a push the
   way round does not make); reported (§4 "int23" 2).
4. **N-4, the older stopped cases driven there** (`85653b4b`). pstop drives
   the car by the pad (pdrive's construction: the pursuit driver on a path
   moved onto the case's line — or the centre, `across` — for its last
   waypoints) to the waypoint at the case's station on lap 1, then holds it
   at rest (`across`: its heading a quarter turned), or (`crawl`) drives it on
   by the pad at a tenth of the quickest rival's pace (crawl_pad). No
   CF_PLACE / AITOP / AISPD write for the player's car; it stops in the
   field, rivals close behind. round_watch takes the player's pad.

- **The spin-race frame table** (NTSC 262 lines, PAL 312; 95 % = 249 / 296;
  int22 from the audit, or this probe on a profile link of int22; int23 the
  committed test on the final ROM):

  | spin race | console | int22: worst frame / dropped | int23: worst frame (race frame) / worst round the spun car / dropped |
  |---|---|---|---|
  | STREET CUP 2 | NTSC | 260 / **one** (the audit's; this probe on a profile link: 250, the drop at race frame 1,618) | **237** (1,718) / 237 / none |
  | STREET CUP 2 | PAL | 291 at frame 33, the grid (profile link; the spin's search frames up to 284) | **289** (33, the grid) / 263 / none |
  | PRO TROPHY 1 | NTSC | 256 / none (int21 255 / one) | **230** (38, the start) / 214 / none |
  | PRO TROPHY 1 | PAL | **300** at frame 1,188, a search (profile link) | **275** (133) / 260 / none |
  | ROOKIE CUP 1 | NTSC | 239 / none | **226** (52) / 223 / none |
  | ROOKIE CUP 1 | PAL | **298** at frame 1,603, a search on a two-tick frame (profile link) | **285** (1,603) / 285 / none |

  A search's own cost (the profile link's thunk stamps, NTSC): int22 33..130
  lines, int23 36..69. The laptimes race (`test_forge_gt_laptimes`, PAL red
  at int22 with 307): **NTSC worst 235 of 262, PAL 290 of 312** (bound 296).
  The stopped module's longest pass a case (s): PINE RIDGE straight 3.5,
  apex 3.1, across 5.0, crawl 4.0; NEON HARBOR split 1.0, apex 1.8, across
  1.8, crawl 14.0 (bound 16); driven: SUNSET BAY 30 % 4.0, 70 % 4.6,
  between MIDDLE and INSIDE 4.0, outside every line 3.5, SAKURA RING 5.3,
  WIDE stopped dead 3.7 — every rival home, no contact, no wheel off.

- **Clean racing unchanged** (the audit's regress.py on int22's ROM and the
  final one, field_sweep.race with the stock class car, `cmp.py`):

  | NORMAL event (clean, stock class car) | int22 | int23 | digests |
  |---|---|---|---|
  | ROOKIE CUP 1 | 2nd, 112.8 s; rival–rival 0, rival–player 50; none off | the same | identical over 7,097 frames |
  | STREET CUP 2 | 2nd, 133.9 s; rival–rival 0, rival–player 66; none off | the same | identical over 8,365 frames |
  | PRO TROPHY 1 | 2nd, 172.7 s; rival–rival 0, rival–player 40; none off | the same | identical over 10,691 frames |

- **Tests** (ROM `2b3a59a039d8754f51e5ebf84b5bfb17`, a frozen tree copy, three lanes,
  each module its own Mesen home; race_rules alone after). Verbatim:

  ```
  tests/test_forge_gt_spin_frames.py (new):             6 passed in 1139.65s (0:18:59)
  tests/test_forge_gt_stopped.py:                      15 passed in 3252.55s (0:54:12)
  tests/test_forge_gt_laptimes.py:                     12 passed in 1147.57s (0:19:07)
  tests/test_forge_gt_lines.py -k "genuinely or own_field or held_up_by": 6 passed, 27 deselected in 1973.37s (0:32:53)
  tests/test_forge_gt_lines.py -k "designed or give_way or only_a_quicker": 8 passed, 25 deselected in 2075.93s (0:34:35)
  tests/test_forge_gt_lines.py -k "not (those)":        19 passed, 14 deselected in 2035.02s (0:33:55)
  tests/test_forge_gt_rubberband.py:                    16 passed in 2848.97s (0:47:28)
  tests/test_forge_gt_orbit.py:                         11 passed in 525.36s (0:08:45)
  tests/test_forge_gt_split.py:                         12 passed in 1160.61s (0:19:20)
  tests/test_forge_gt_race_rules.py (alone):            22 passed in 1423.98s (0:23:43)
  ```
- **ROM:** ROM0 1,386 B free (int22 1,408), FARCODE 15,365 B free (int22 15,732); `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` 48,721 B of code identical (the FGT_PROFILE link: ROM0 996 B free, ok).
- **Gates** on the final ROM: rom0-check (with the silent ROM), cleanroom,
  width-check, tick-check, time-check, map-check, register — each exit 0 (width 0 findings across 295 files; tick 0 NEW; time 0 NEW; map 0 NEW, 1,831 accessor sites; cleanroom clean; register census matches, 209 dirs).

**int22: the int21 audit-1 remediation** (`claude/fgt-int22`, from
`claude/fgt-int21-audit1` `a234dfaa`, local only; ROM `394a8cd6df7978b181c6026c02309821`, silent `3135d7055dd1a42568f19b51a0be1115`,
`<resume>/builds/superforge_gt_int22_394a8cd6.sfc` / `..._silent_3135d705.sfc`;
tools and logs `<resume>/int22_tools/`). The audit: `docs/audit/forge_gt-int21-audit-1.md`.
One commit an item (item 1 has six: each later one a shape a sweep or a test run found):

1. **A1-1, the stopped-player queue on ROOKIE CUP 1** (`c4933885`,
   `3357b570`, `5f238868`, `4a79c374`, `e7ac1bfe`). Traced with the car
   DRIVEN to a stop by the pad (the audit's construction; `int22_tools/
   stop.py` reads every rival's CF_FOL / CF_PASS / CF_PGAP / CF_LAT / CF_MK
   twice a second). Root causes, each a deadlock only in company:
   - a rival that stopped nearer than FGT_LN_RNEAR behind the car (it
     stopped in front of it from speed: 18 texels behind, 8 across) had no
     swerve and waited for the race — now a 16-texel swerve (PS_RTINY,
     CF_MK 4) from FGT_LN_RTINY (19.5 texels) less half its across,
     FGT_LN_RTINYS (21) straight behind;
   - the rival behind it, its way round in the first one's strip, waited
     for it — the way round's strip test (fgtl_clearr) does not count a car
     a station or more behind and under FGT_LN_RSLOW (the queue), nor one
     ahead going round the player's car too (it leads the way);
   - a rival busy with a change of line (home after a pass) or a pass on a
     rival followed the stopped car at 0, and a move runs on the car's
     travel — fgtl_rbusy: held by the slow player's car it goes round it;
     and a car already going round that finds the car in the strip it goes
     to (it moved across) chooses again, on a lane too (fgtl_pslow says
     "not slow" on a lane: the start's rule);
   - a way round to the right rounded its offset toward zero into CF_PGAP's
     quarter texels and sat 2/16 inside the stopped car's strip — rounded
     away;
   - no way on its own side: the other side, crossing behind it, from
     FGT_LN_RCROSS on the 64-texel swerve, FGT_LN_RNEAR on the 32,
     FGT_LN_RCROSST on the 16;
   - three rivals round it in a line on one lane held each other off their
     own lines for up to 36 s (home needed the line's strip clear three
     behind to five ahead) — a car by the player's car now goes home by the
     merge's window (two either way).
   Every tier's distance is checked against the cars' boxes on every
   heading of the road in Python (the stopped module's last test). One
   build of the series froze the race (an anonymous label inserted between
   `bne :+` and its target: `5f238868`; paper cuts). ROM0 52 B (1,408 free,
   int21 1,460), FARCODE 251 B (15,732 free).
   The stopped module's driven cases (`fgt_lines_cases.py pdrive`: the car
   driven there, its waypoint and station the game's; `offset_path` drives
   its last waypoints off its line) on SUNSET BAY at 30 % and 70 % round,
   30 % between MIDDLE and INSIDE, 60 % outside every line, and SAKURA
   RING 40 % between INSIDE and MIDDLE: the results are the test lines
   below. Off the test, on the final ROM (`fgt_lines_cases.py pdrive`,
   driven there): PINE RIDGE 25 % and 50 % (10.9 texels across), NEON
   HARBOR 40 % (15 across) and 70 %, RED MESA 60 %, GRAND CIRCUIT 35 %:
   every rival by in 0.7..5.7 s and home, no wheel off the road; one tick
   of contact each for two rivals passing the car on PINE RIDGE 25 % (§4
   "int22" 1). The lateral sweep (the car MOVED 3..12 texels across at its
   station after it stopped: `stop.py ACROSS`, ROOKIE CUP 1): of the six
   placements re-run on the final ROM, both at 70 % round with the car
   moved toward MIDDLE or WIDE see every rival home; at 30 % round (three
   placements) one rival, 18 texels straight behind it on WIDE, its own
   side's road too narrow for the way round and too near to cross, waits;
   at 70 % one rival already swerving round it that the car was moved into
   waits (§4 "int22" 1).
   A1-4: the stopped test's bound is per case — 12 s at rest, 16 s the NEON
   HARBOR crawl (two rivals reach it together in the S and take turns:
   14.4 s measured at int19), the reason in a comment.
   The balance it moved (`3b8454f6`): the rubber band's recovery race on
   NORMAL ROOKIE CUP 2 (the ceiling PICO 13, one lap-1 mistake) lost by
   0.35 s on the new kernel (won by 1.22 at int21; it flipped with each
   kernel build — how the script got by a rival that had gone round it);
   the leader the same SPARRA RS t2 with SMOOTH: the mistake race won by
   1.40, clean by 2.38, the stock car 2nd by 2.00 (the record §7 "int22" 4).
2. **A1-5, a designed pass with the player in the race** (`3c5bbc61`).
   Traced on NORMAL WORLD GP 2 with the stock car (every car's CF_PASS /
   CF_LET / CF_ABRT every half second; `int22_tools/ptrace.py`): rival 3
   asked to pass rival 4 in lap 1 (PS_PUSH); 4's lift was held because the
   player's car was just behind it (fgtl_pfront, N8), the pass gained
   nothing and was given up, and the give-up was recorded as a lift for
   nothing (CF_ABRT | ABRT_PUSH), which forbids asking again on any window
   no longer — and is forgotten only when the two are out of touch, which a
   designed pair never is. Not the rubber band (both behind the player),
   not the windows. Fixed in the kernel: a pass whose lift was held for the
   player's car is marked (PS_PHELD) and its give-up recorded unasked; it
   asks again. Raced: rival 3 asks again in lap 2 and is by. The stock-car
   row: WORLD GP 2's leader the same car and tune with ACE (cars 1..4 the
   designer's round it): the stock car 2nd, the leader **+0.43 s** (was
   +0.20); the ceiling car 1st by 4.12 (was 4.35). The margin is the rubber
   band's equilibrium (a leader ahead of the player eases by its gap), not
   the leader's pace: ACE, the quickest driver the leader rule allows, buys
   0.23 s. PINE RIDGE REVISIT's seeded record follows the field (ACE
   0'52"13). `field_sweep.py --laps` prints each car's crossings (`cross`).
3. **A1-3, the lines-test fixture** (`4fd1eeef`). `lines_watch.FIELD_ON`:
   an override puts the event's field on that layout too (the GRAND FINAL's
   int14 field on GRAND CIRCUIT's first visit; WORLD GP 1's NORMAL field,
   unchanged, on RED MESA's first visit), written into the event's record
   and the grid's models asserted. On their restored fixture int21's two
   lines reds PASS: the let-by `[e11-…-4laps]` (int21: rival 2 lifted 715
   ticks) and the held-up swap (int21: 15 ticks of contact) — both were the
   revisits' field on the first visit's floor. New, red or green: the GRAND
   FINAL's own field raced on its own layout with the sweep's driver —
   green: no genuinely quicker rival stuck (rival 1 behind 2 36 s and 3
   behind 4 15 s, each under two of the slower car's laps; the swap's stuck
   pair, 3 behind 5, is not a pair of this field).
4. **NEON HARBOR on HARD** (`ae0f8eca`): a third rubber-band row, "HARD
   ALL-OUT" (HARD's halved, 6.25 % at the cap), for HARD on the all-out
   circuit (was none). Raced on HARD: STREET CUP 1 the plausible build 1st
   by 5.18 s, the stock car 4th; PRO TROPHY 3 the plausible build 1st, the
   stock car 4th. The quickest one/two-part reach cars WIN both on HARD —
   with this row and with none (the int21 ROM, the same race to the tick on
   STREET CUP 1; PRO TROPHY 3 by 4.17 / 4.18 s): a HARD-field matter the
   band cannot reach (§4 "int22" 2).
5. **The orbit** (`beb36b29`): the PAL with/without equivalence, by race
   tick (`tests/fgt_orbit_probe.py`); the NTSC VBlank cost of the
   three-slice hold, profiled (the FGT_PROFILE build, US_PROF[6] — the race
   hook's exit line — on every frame of four races cut to one lap and on
   through the orbit: ROOKIE CUP 1, STREET CUP 1, WORLD GP 1, GRAND FINAL):
   the worst exit **line 254 of the 225..261 VBlank, in the race and in the
   hold alike**, none past it (`int22_tools/orbit_vblank.py`; the
   FGT_PROFILE link of this branch at `084b8a46` — nothing int22 changed
   after it runs in VBlank). L-7: the lines
   test's comment names the tests that exist.
6. **Not in scope:** the off-road rescue's stale far tiles (A1-2), the
   owner's choice — unchanged.

- **Tests** (ROM `394a8cd6df7978b181c6026c02309821`, three lanes, each its own Mesen home; race_rules
  alone after). Verbatim:

  ```
  tests/test_forge_gt_stopped.py:                      14 passed in 2227.86s (0:37:07)
  tests/test_forge_gt_lines.py -k "genuinely or own_field or held_up_by": 6 passed in 1673.08s (0:27:53)
  tests/test_forge_gt_lines.py -k "designed or give_way or only_a_quicker": 8 passed in 1699.14s (0:28:19)
  tests/test_forge_gt_lines.py -k "not (those)":        19 passed in 1647.67s (0:27:27)
  tests/test_forge_gt_rubberband.py:                    16 passed in 2252.52s (0:37:32)
  tests/test_forge_gt_orbit.py:                         11 passed in 412.02s (0:06:52)
  tests/test_fgt_revisits.py -k "not cannot_be_cut and not target_rows": 22 passed in 480.49s (0:08:00)
  tests/test_fgt_revisits.py target rows [10-nceil]:    1 passed in 250.54s (0:04:10)
  tests/test_fgt_revisits.py target rows [10-nstock]:   1 passed in 254.63s (0:04:14)
  tests/test_fgt_revisits.py target rows [8-reach]:     1 passed in 243.19s (0:04:03)
  tests/test_fgt_revisits.py target rows [7-nstock]:    1 passed in 174.08s (0:02:54)
  tests/test_fgt_revisits.py target rows [11-nstock]:   1 passed in 358.89s (0:05:58)
  tests/test_fgt_tools.py:                              1 failed, 22 passed in 576.82s (0:09:36)
  tests/test_forge_gt_split.py:                         12 passed in 928.45s (0:15:28)
  tests/test_forge_gt_round4.py -k "each_setting or leaders_ease": 9 passed in 102.86s (0:01:42)
  tests/test_forge_gt_max_modes.py -k rivals_pace_is_the_levels: 3 passed in 9.93s (0:00:09)
  tests/test_forge_gt_race_rules.py (alone):            22 passed in 1266.05s (0:21:06)
  ```
- **ROM:** ROM0 1,408 B free (int21 1,460), FARCODE 15,732 B free (int21 15,983); `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` 48,332 B of code identical. The lines' first shard, orbit, the five target rows, split, round 4 and max_modes ran on `f1ade574` (this kernel, before ROOKIE CUP 2's leader; none of them races event 1's field); the rest on the final ROM.
- **Gates** on the final ROM: rom0-check (with the silent ROM), cleanroom,
  width-check, tick-check, time-check, map-check, register — each exit 0 (width 0 findings across 295 files; tick 0 NEW; time 0 NEW; map 0 NEW, 1,828 accessor sites; cleanroom clean; register census matches, 209 dirs).

**int21: the final integration pass** (`claude/fgt-int21`, from the orbit
`fdd2030e`, local only; ROM `3756dc2d637ff334ba20aa2fd6cb2b9c`, silent `f5502911bbaae27d3f94adc6ca3d9ff5`,
`<resume>/builds/superforge_gt_int21_3756dc2d.sfc` / `..._silent_f5502911.sfc`;
tools and logs `<resume>/int21_tools/`). Not merged: `claude/fgt-title-theme`
(the owner reviews it apart). One commit an item:

1. **HARD WORLD GP 1's stock car off the podium** (`42440159`). The pole
   car moved quicker inside the plausible build's margin (START_COST (9,
   True) 5.4 → 2.5, the designer's field): the plausible NOVALUX S wins by
   2.90 s, the stock car (sweep) is 4th (was 2nd). Three pole cars raced;
   only this one keeps both rows (balance record §7 "int21" 1). Its
   REVISIT_ROW_EXCEPTIONS entry is gone; RED MESA REVISIT's seeded record
   follows the field (FUR 0'36"01).
2. **The GRAND FINAL's passing tests on their floor** (`ee3b47b9`).
   `lines_watch.LAYOUT` / `FGT_LAYOUT="11:5"` patches the event table's track
   byte (ROM0 and its bank-$00 mirror) before the menu reads it: the
   slow-pole fixture, the held-up swap, the let-by asks and the lift renewal
   race the GRAND FINAL's field on GRAND CIRCUIT's first visit again. The
   reversed layout, investigated: with the swap's deal rival 3 (MIDDLE)
   gives up on rival 5 (INSIDE) eight times — caught in the reversed lap's
   braking zones (West Hairpin entry, the Esses, Turn One's and the
   Clubhouse's approaches), its only pass is WIDE round the outside, 3.7 % a
   lap slower, given up for no gain. The same paces get by on the first
   visit's floor; the lines, windows and stations of the reversed path are
   consistent; the GRAND FINAL's own field makes both its designed passes
   there (parked, six laps). New: `test_the_grand_finals_designed_passes_are_made_on_grand_circuit_reversed`,
   and the genuinely-quicker test's reversed swap case (it passes: parked,
   the stuck rival 3 sits behind rival 4, which sits behind 5 — no pair
   genuinely quicker and directly behind; first committed as a strict xfail,
   which XPASSed in the suite, `7842f6d7`). Kernel unchanged. On their
   restored floor the slow-pole fixture and the lift renewal pass; the
   let-by and held-up swaps are red (§4 "int21" 4).
3. **The four fields that did not string out** (`b3b4b796`): NORMAL WORLD
   GP 2 re-designed (the designer's own varied field; raced: the ceiling
   car 1st, the stock car 2nd by 0.20; raced far behind, every neighbour gap
   grows lap 1 → flag: 2.0, 1.0, 2.6, 1.9 → 4.4, 6.8, 8.9, 12.9 s). HARD
   PRO TROPHY 1 kept (the designer's own let the stock car WIN), NORMAL
   ROOKIE CUP 1 kept (no varied field meets the rules), HARD GRAND FINAL
   already strings out on its reversed layout (2.0, 2.1, 1.9, 3.1 → 8.6,
   12.1, 10.6, 18.6 s).
4. **Event-keyed tests name their layout** (`b9cb04bc`):
   `fgt_drive.event_id` ids — round 4's start, nailed-start, settings,
   NEON-reach and HARD tests, max_modes' rivals' pace, the rubber band's rows
   and tail, the split, the lines tests. Each round-4 / max_modes / rubber
   band case means the event as raced (its field designed on that layout):
   kept, named. The lines tests that meant a first-visit floor: item 2;
   `[9-5]` now races both RED MESA floors.
5. **The orbit's streaming under the forced two-tick stress** (`6809c87e`).
   The brief's lever, the window's centre pulled toward the car during the
   orbit, was built and measured and does not work: the centre has to stay
   ~150..160 texels ahead of the pivot for the view's far corners to stay
   inside the window at every pose (at 136: PRO TROPHY 1 61 stale tiles
   against the orbit's 47; with the full pace 23, one at the window's edge
   with no lag). Diagnosed: the centre ran two tiles a frame on an axis
   (the run home plus the swing), the race's whole pace. Fixed by capacity:
   the staging buffers hold three slices an axis (FGTS_SLOTS 3; WRAM +260
   B), the race keeps two (FGTS_PACE) and FGTS_ONE, the hold asks for three
   every frame. `frame_scan.py E --noline --floor 3 --two-ticks-home --laps
   2` (PAL), STREET CUP 2 / PRO TROPHY 1 / PRO TROPHY 2: 56 checks each,
   **0 stale tiles** (orbit: 7 / 47 / 2); the dearest frame after the flag
   250 / 261 / 249 of 312 (orbit 256 / 253 / 249), none dropped.
6. **The off-road rescue's stale far tiles: found, not fixed** (no
   commit; §4). The camera d figure ("17 tiles for 5 frames once in
   eight") was the scratch checker's: it stopped at the first clean frame,
   and the frame right after SELECT is always clean. Read on every frame,
   every off-road rescue on ROOKIE CUP 1 PAL shows stale far tiles for
   6..20 frames (5..211 tiles; one rescue in eight none): the window's centre
   jumps 61..120 texels (8..22 tiles) — the car's jump and the camera
   heading's swing at 160 texels of lever — and the map waits two frames,
   then eases at a slice an axis for eight (none on a two-tick frame),
   with ~3 tiles of window to spare round the view. Without the ease (the
   late-frame rule instead) the worst is 14 frames, but the rescue's dearest
   frame rises to 256 of 262 NTSC (252) and 303 of 312 PAL (302): not taken.
7. **The frontend flake was the build** (`f52c91e4`, `133904ca`): a test
   process loading `build/forge_gt.sfc` while another process in the same
   tree rebuilt it saw ld65's raw image (no bank-$00 ROM0 mirror yet: the
   reset ran into bank $27). Reproduced exactly ("START did not skip the
   intro" from the raw image). The image is now linked as `.part` and
   renamed into place (forge_gt and the silent ROM; rom0_check reads the
   renamed image), and `fgt_drive.build()` records the md5 so a Session on
   a changed image fails naming both.
8. **The full suite**, once, as the final integration pass:
   four lanes, each its own tree copy and Mesen home, at most four
   pytest processes; race_rules alone after; the ROM `3756dc2d` throughout.
   Verbatim, the first run:

   ```
   tests/test_fgt_revisits.py -k "not cannot_be_cut and not target_rows": 22 passed, 36 deselected in 687.90s (0:11:27)
   tests/test_fgt_revisits.py -k cannot_be_cut:          11 passed, 47 deselected in 5499.82s (1:31:39)
   tests/test_fgt_revisits.py (all 25 target rows):      23 passed, 33 deselected, 2 xfailed in 8455.17s (2:20:55)
   tests/test_forge_gt_stopped.py:                       8 passed in 2986.64s (0:49:46)
   tests/test_forge_gt_laptimes.py:                      12 passed in 1417.56s (0:23:37)
   tests/test_fgt_tools.py:                              1 failed, 22 passed in 1208.54s (0:20:08)
   tests/test_forge_gt_region.py:                        13 passed in 1024.26s (0:17:04)
   tests/test_forge_gt_split.py:                         12 passed in 1558.35s (0:25:58)
   tests/test_forge_gt_frontend.py:                      46 passed in 728.18s (0:12:08)
   tests/test_forge_gt_ending.py:                        14 passed in 775.20s (0:12:55)
   tests/test_forge_gt_engine_audio.py:                  49 passed in 2746.96s (0:45:46)
   tests/test_forge_gt_audio.py:                         1 failed, 6 passed in 365.14s (0:06:05)
   tests/test_forge_gt_gearing.py:                       12 passed in 191.76s (0:03:11)
   tests/test_forge_gt_round4.py -k "lantern or bus_stop or narrows or dog_leg or wide_straights": 2 failed, 5 passed, 42 deselected in 7209.76s (2:00:09)
   tests/test_forge_gt_round4.py -k "hairpins or int14_walled": the two hairpins passed, then stopped (stopped to spread the six walled probes, ~40 min each under the load, over three lanes as they freed)
   tests/test_forge_gt_round4.py int14_walled[chicane-clubhouse, esses]: 2 passed in 1709.16s (0:28:29)
   tests/test_forge_gt_round4.py int14_walled[flat-right, infield-to-clubhouse]: 1 failed, 1 passed in 1203.96s (0:20:03)
   tests/test_forge_gt_round4.py int14_walled[lake, paddock]: 2 passed in 1170.06s (0:19:30)
   tests/test_forge_gt_round4.py -k "not cannot_be_cut and not dog_leg and not wide_straights": 34 passed, 15 deselected in 2702.67s (0:45:02)
   tests/test_forge_gt_race_view.py:                     30 passed in 1011.32s (0:16:51)
   tests/test_forge_gt_pause_menu.py:                    10 passed in 1021.67s (0:17:01)
   tests/test_forge_gt_orbit.py:                         10 passed in 476.76s (0:07:56)
   tests/test_forge_gt_tuning.py:                        1 failed, 21 passed in 657.68s (0:10:57)
   tests/test_forge_gt_tuning_shop.py:                   1 failed, 15 passed in 264.80s (0:04:24)
   tests/test_forge_gt_max_modes.py:                     23 passed in 469.30s (0:07:49)
   tests/test_forge_gt_intro.py:                         19 passed in 194.00s (0:03:14)
   tests/test_forge_gt_lines.py -k "genuinely or only_a_quicker or designed_passes or held_up_by or give_way": 3 failed, 6 passed, 19 deselected in 2763.36s (0:46:03)
   tests/test_forge_gt_lines.py -k "not (those)":        19 passed, 9 deselected in 3239.48s (0:53:59)
   tests/test_forge_gt_rubberband.py:                    15 passed in 3572.14s (0:59:32)
   dirt, rom0, exhirom, tracks, sky/cars/show/ui convert: 257 passed in 324.70s (0:05:24)
   tests/test_fgt_capture_silent.py:                     4 passed in 12.31s
   tests/test_forge_gt_race_rules.py (alone):            22 passed in 1425.49s (0:23:45)
   ```

   Fixed and re-run (only those):

   ```
   test_forge_gt_audio.py:                               7 passed in 366.76s (0:06:06)
   test_forge_gt_tuning.py::test_gearing_raises_the_top_speed_the_hud_shows: 1 passed in 122.24s (0:02:02)
   test_forge_gt_tuning_shop.py::test_the_shop_lists_the_class_then_the_next_class_and_shows_each_parts_picture: 4 passed in 21.77s
   test_forge_gt_lines.py::test_a_genuinely_quicker_rival_gets_by_within_two_laps[e11-grand-final-on-grand-circuit-revisit-4laps-swap]: 1 passed in 368.20s (0:06:08)
   test_forge_gt_round4.py::test_grand_circuits_hairpins_cannot_be_cut[east-hairpin]: 1 passed in 1160.04s (0:19:20)
   test_forge_gt_round4.py::test_grand_circuits_hairpins_cannot_be_cut[west-hairpin]: 1 passed in 1158.14s (0:19:18)
   ```

   The fixes: the audio module's circuit-song test was keyed by the track
   byte, a LAYOUT since the revisits (12 correct songs read as 6 expected:
   `41d6d71b`); the tuning test read the HUD in mph (a new career's NTSC unit
   since the units seat) against a km/h row (`1fa624f1`); the shop test
   expected SPORT TYRES where mph spells TIRES (`0169fb60`); the reversed
   swap case XPASSed its strict xfail (`7842f6d7`, item 2). Left red, each
   accepted or recorded: `test_fgt_tools` PINE RIDGE's lap table (int18's);
   round 4 `lantern_step[sparra+2]` (493 against braked 496),
   `wide_straights[harbour-gate]` and `int14_walled[gc-flat-right]`
   (CUT_MARGIN, int19's); the two xfailed rows are the accepted HARD stock-car
   revisit rows (PRO TROPHY 1 3rd, WORLD GP 2 1st); and two lines tests now
   on the GRAND FINAL's first-visit floor (§4 "int21" 4):
   `test_only_a_quicker_rival_asks_to_be_let_by…[e11…-4laps]` (rival 2 lifted
   715 ticks for rival 1 — int12/int14's let-by red, `[11-4]`, now on the
   revisits' field) and `test_a_rival_held_up_by_a_slower_one_gets_by` (15
   ticks of contact between rivals 1 and 4, level side by side on WIDE and
   INSIDE where the lines meet, ~station 512 at 42 s). (The revisit rows'
   second shard was stopped: in a tree copy whose path holds a date,
   `-k "6-"` matched every row, so the first shard raced all 25.)
- **ROM:** ROM0 1,460 B free (orbit 1,468), FARCODE 15,983 B free;
  `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` 48,029 B of code
  identical.
- **Gates** on the final ROM: rom0-check (with the silent ROM), cleanroom,
  width-check, tick-check, time-check, map-check, register — each exit 0.


**orbit: the post-race finish orbit** (`claude/fgt-orbit`, from camera d
`03ed6f79`; ROM `fd3e2ef8abf005fff85a505b24b0912a`, silent `9a4d5cfff841ff7f0f9399a185d1c603`,
`<resume>/builds/superforge_gt_orbit_fd3e2ef8.sfc` / `..._silent_9a4d5cff.sfc`;
the prototype: `<resume>/camera_proto/camera_options.md` Part 3). design.md
§2.1 "The finish orbit" says what it is.

- **The turn:** after the player's flag the camera holds the chase view for
  12 ticks, turns once round the car (half-cosine ease over 72 ticks at each
  end, 1.54° a tick at the peak) and is on its chase heading again from tick
  318 of the 330-tick hold, so RESULTS takes over from behind the car as
  before. The race camera's height and distance, the 512 poses and the 64 car
  angles serve it unchanged (`fgtr_orbit_far`, `fgt_orbit.inc` from
  `geometry.orbit_offsets`). START skips the hold from its 12th tick (a
  START that resumes a pause on the finishing tick must not also skip it:
  pause_menu's finishing-tick test caught that). The player's car keeps its
  autopilot home.
- **Rivals:** not drawn inside a 112-texel box round the player's car
  (none drawn is nearer the camera than the player's car); only the
  picture changes. **Results:** the same one-lap ROOKIE CUP 1 with the orbit
  and with `US_ORBX` (camera d's hold) gives the same cars, places, clock
  and finishing ticks on every frame and the same RESULTS page (2ND, 1'00"35;
  finishing ticks car 5 3627, player 3821, 4 3845, 3 3855, 1 3970, 2 4022 on
  both: `test_the_result_is_the_same_with_and_without_the_orbit`).
- **HUD:** badge, LAP, the final time and FINISH stay; speed, rev bar, arrow,
  the dots, the gear, the unit and the minimap go (one text row a frame).
- **Gated on the player's CF_PLACE,** not the phase: phase 4 is also a pause
  menu's RESTART / EXIT leaving (first build's bug, caught by the new test).
- **ROM:** ROM0 1,468 B free (camera d 1,510); FARCODE 15,983 B free (16,921).
- **Frame time and the floor** (`frame_scan.py E --noline --floor 3`, PAL also
  `--two-ticks-home`; `--laps 2` — the closer field at an early flag is the
  dearer run home — except where marked; natural PAL `--laps 1`). The
  "after the flag" column is the whole hold, the orbit in it:

  | event | PAL to the flag | PAL after the flag, every frame two ticks | NTSC to the flag | NTSC after the flag | dropped | floor, NTSC: checks (bad) | floor, natural PAL: checks (bad) | floor, PAL all two-tick: checks (bad tiles) |
  |---|---|---|---|---|---|---|---|---|
  | 0 ROOKIE CUP 1 | 267 | **233** | 225 | **175** | 0 | 110 (0) | — | 55 (0: 0) |
  | 1 ROOKIE CUP 2 | 261 | **241** | 224 | **183** | 0 | 110 (0) | — | 55 (0: 0) |
  | 2 ROOKIE CUP 3 | 274 | **242** | 236 | **173** | 0 | 110 (0) | — | 56 (0: 0) |
  | 3 STREET CUP 1 | 265 | **255** | 239 | **174** | 0 | 110 (0) | 92 (0) | 56 (0: 0) |
  | 4 STREET CUP 2 | 286 | **256** | 234 | **183** | 0 | 110 (0) | 92 (0) | 56 (7: 7) |
  | 5 STREET CUP 3 | 270 | **238** | 242 | **176** | 0 | 110 (0) | — | 56 (0: 0) |
  | 6 PRO TROPHY 1 | 265 | **253** | 233 | **186** | 0 | 110 (0) | 92 (0) | 56 (3: 47) |
  | 7 PRO TROPHY 2 | 274 | **249** | 235 | **192** | 0 | 110 (0) | 92 (0) | 56 (2: 2) |
  | 8 PRO TROPHY 3 | 280 | **240** | 236 | **177** | 0 | 110 (0) | — | 56 (0: 0) |
  | 9 WORLD GP 1 | 290 | **269** | 236 | **190** | 0 | 110 (0) | — | 56 (0: 0) |
  | 10 WORLD GP 2 (full race) | 278 | **245** | 232 | **166** | 0 | 110 (0) | — | 56 (0: 0) |
  | 11 GRAND FINAL (full race) | 265 | **240** | 233 | **171** | 0 | 110 (0) | 92 (0) | 56 (0: 0) |

  (lines of work, of 312 PAL / 262 NTSC; the frame that ends past the
  next VBlank would be dropped — 0 on every run. Builds: b5b0691e (the final
  ROM but for the START check's 12-tick wait, a press-only path), and for
  WORLD GP 1 / 2, PRO TROPHY 3 and GRAND FINAL partly the build before it,
  whose code after the flag is the same: the gate there was the phase, not
  CF_PLACE. Natural PAL on the five events that matter most — the three the
  forced mode found, NEON's split (STREET CUP 1) and the reversed GRAND
  FINAL. The logs: `<resume>/orbit_shots/scans/`.)

  Camera d after the flag (full races, HANDOFF below): PAL two-tick 220..260,
  NTSC 156..184. **The floor:** NTSC and natural PAL (a two-tick frame in
  five) — 0 checks with a tile that is not the world's on every event. With
  EVERY frame of the hold forced to two ticks the window falls behind on some
  circuits (the PAL two-tick column): one stale tile near the window's corner
  on a few checks (up to a 47-tile edge on PRO TROPHY 1). A full streaming pace in the hold was tried (6f32fc1a)
  and did not fix it (PRO TROPHY 1 still stale) and was reverted
  (a5204380): the forced mode exceeds two rows and two columns a frame with
  the car's run home plus the centre's swing. Open item 1.
- **Gates** on the final ROM: `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`
  (48,021 B of code identical), `cleanroom`, `width-check`, `tick-check`,
  `time-check`, `map-check`, `register` — each exit 0.
- **Tests** (verbatim):

  ```
  (b5b0691e, the final ROM but for the START check's 12-tick wait; three
  processes, other sessions' emulators also running — load 7..11)
  tests/test_forge_gt_orbit.py:                          10 passed in 628.04s (0:10:28)
  tests/test_forge_gt_race_rules.py:                     22 passed in 3226.83s (0:53:46)
  tests/test_forge_gt_race_view.py:                      30 passed in 1049.40s (0:17:29)
  tests/test_forge_gt_laptimes.py:                       12 passed in 1512.30s (0:25:12)
  tests/test_forge_gt_pause_menu.py:                     1 failed, 9 passed in 944.16s (0:15:44)
  (the failure: the finishing-tick test — a START that resumes a pause on
  the line also skipped the hold; fixed in 3c3a772a)
  (the final ROM fd3e2ef8; split, ending and revisits built b5b0691e at
  their start and loaded fd3e2ef8 from the rebuild on)
  tests/test_forge_gt_split.py:                          12 passed in 1327.62s (0:22:07)
  tests/test_forge_gt_ending.py:                         14 passed in 663.70s (0:11:03)
  tests/test_fgt_revisits.py -k 'not cannot_be_cut and not target_rows': 22 passed, 36 deselected in 688.81s (0:11:28)
  tests/test_forge_gt_orbit.py:                          10 passed in 420.84s (0:07:00)
  tests/test_forge_gt_pause_menu.py:                     10 passed in 773.29s (0:12:53)
  ```
- **Pictures:** `<resume>/orbit_shots/` — the contact sheet and an
  effects-only clip of one orbit (ROOKIE CUP 1, 8.65 s, the flag at frame
  150) from the silent ROM `32f239fd` (b5b0691e's: the same picture), no music;
  `orbit_worldgp1_pal_1lap_sheet.png` is WORLD GP 1 on PAL, one lap.


**camera d: the owner's camera, distance fog** (`claude/fgt-camera-d`, from
int20 `c674141e`; ROM `015caf27968b23849e0cf6ad0511c267`, silent `84d6455ac9ddc19544ea75a53091230f`,
`<resume>/builds/superforge_gt_camd_015caf27.sfc` / `..._silent_84d6455a.sfc`;
the study and its prototype: `<resume>/camera_proto/camera_options.md`,
`claude/fgt-camera-proto`). design.md §2 and §2.1 say what the camera is.

- **The camera** (`tools/fgt/geometry.py`): seam 72 (the sky band 32 % of
  the screen), horizon 57, focal 224 (a 59.5° lens), 37.2 texels up, the
  car on line 202, far clip **556 texels** (int20 390). Floor lines showing
  ground beyond 150 texels: 41 (24). The car frames are int20's: each tier
  0.3..1.1° steeper than rendered (`RENDER_H_CAM` / `RENDER_FOCAL` keep the
  art's camera for a re-render).
- **Pose rows shared in pairs** (the 152-line floor in 128-row, 512-B poses,
  the blob 256 KB as before): at most 0.23 of a line and 0.54 px at the
  screen's edge off the pinhole (`test_fgt_tools::test_the_pair_shared_floor_rows_stay_within_a_quarter_line_of_the_pinhole`).
  One index table for both matrix channels, 24 pointers rewritten in VBlank
  on a pose change.
- **The streamed window 160 texels ahead** of the pivot (`fgtr_camera`
  writes it, `fgt_stream`, its arm and the seed upload read it).
- **Sky / HUD:** the six panoramas recomposed at 512 × 72 (scenery against
  the horizon as before; clouds and moons in the near layer's sky — the old
  far layer would be under the HUD), the gradients' stops redrawn, the
  minimap 6 × 6 cells on rows 3..8 (48 px, a texel × 3 >> 8), the pause
  panel where it was with its sprites IN FRONT of the cars in OAM (28..51,
  the cars 52..87: its last two rows are over the far floor). The start
  lights hang from line 34 (was 31), under the rev bar's last line: on the
  grid the gantries, the rev bar and the map's dots on one line were 36
  slivers (race_rules' whole-race check: 64 opaque pixels of a gantry lost
  a frame through the countdown); now at most 26. The banners and the
  arrow keep their lines (all inside the sky band).
- **Fog:** gradient data on the three COLDATA channels (no CPU, no channel),
  ramping from 15 % of the far clip to k × what takes the theme's ground to
  the sky's horizon colour (design.md §2.1; per-theme table in the fog
  commit `f13d0013`). 54–68 of 152 floor lines carry an add ≥ 2 (int20's
  haze: 26–32 of 128). **A deviation from the brief, for the owner:** the
  brief says "K × each theme's horizon colour"; that overshoots the sky
  (SUNSET BAY's grass went lime-yellow, (31, 31, 9) against the sky's (31,
  22, 9)), so C is the horizon sky colour less the ground. One json key
  (`"colour"`) restores the prototype's look per theme.
- **ROM:** +640 B (the projection tables 800 → 960 entries); assets
  289,864 B free (int20 290,504); the sky's claims unchanged (the map keeps
  its 12-row slot, three rows empty). ROM0 1,510 B free (int20 1,827;
  FGT_PROFILE 1,120), FARCODE 16,921 B free (17,001).
- **Frame time** (profiled: `FGT_PROFILE` stamps on every frame of WORLD
  GP 1 and 2, int20 against d on the same frames). Camera d adds no new
  kind of work: its dear frames were two-tick frames that the streamer's
  tile crossings landed on (+9..+28 lines; WORLD GP 1 PAL reached **307 of
  312** at the pack's start before this), a car-frame upload in VBlank more
  often (cars 17 % larger, drawn to 556 texels), and the window centre's
  two multiplies (+1.5 lines a frame). Won back: the centre by two shifts
  (`fgtr_ahead`); on a PAL two-tick frame, and on any frame whose race tick
  ends with the beam past picture line 75 (`FGT_STREAM_LATE`: on NTSC the
  launch frame met a row and a column, 257 of 262 on STREET CUP 2), the
  streamer gets FGTS_ONE: nothing while under two tiles behind, a slice an
  axis at two, the full pace past two (a first version took one slice in
  all whatever the lag, which bounds nothing over a run of late frames).
  **PAL did not need option c.**

  The frame table (`frame_scan.py E --noline`, PAL also `--two-ticks-home`;
  the pack driver on every event, the stock class car; int20 `b61e2ffd`
  against camera d `bd6d021a`; the final ROM `015caf27` differs from it only
  in SUNSET BAY's panorama, and scans WORLD GP 1 PAL and STREET CUP 3 NTSC
  the same, 289 / 243 and 241 / 156):

  | event (layout) | PAL to the flag int20 / d | PAL after the flag (two ticks) int20 / d | NTSC to the flag int20 / d | NTSC after the flag int20 / d | dropped |
  |---|---|---|---|---|---|
  | 0 ROOKIE CUP 1 | 275 / **267** (-8) | 214 / **224** (+10) | 227 / **225** (-2) | 160 / **175** (+15) | 0 |
  | 1 ROOKIE CUP 2 | 276 / **260** (-16) | 227 / **229** (+2) | 223 / **224** (+1) | 166 / **168** (+2) | 0 |
  | 2 ROOKIE CUP 3 | 278 / **273** (-5) | 228 / **233** (+5) | 236 / **235** (-1) | 172 / **174** (+2) | 0 |
  | 3 STREET CUP 1 | 266 / **265** (-1) | 218 / **220** (+2) | 243 / **239** (-4) | 162 / **163** (+1) | 0 |
  | 4 STREET CUP 2 | 282 / **286** (+4) | 219 / **253** (+34) | 234 / **234** (+0) | 180 / **179** (-1) | 0 |
  | 5 STREET CUP 3 | 281 / **269** (-12) | 211 / **223** (+12) | 223 / **241** (+18) | 161 / **156** (-5) | 0 |
  | 6 PRO TROPHY 1 | 279 / **265** (-14) | 251 / **245** (-6) | 239 / **233** (-6) | 167 / **177** (+10) | 0 |
  | 7 PRO TROPHY 2 | 280 / **273** (-7) | 226 / **249** (+23) | 238 / **235** (-3) | 167 / **168** (+1) | 0 |
  | 8 PRO TROPHY 3 | 290 / **279** (-11) | 227 / **245** (+18) | 229 / **236** (+7) | 176 / **175** (-1) | 0 |
  | 9 WORLD GP 1 | 290 / **289** (-1) | 241 / **243** (+2) | 244 / **236** (-8) | 177 / **184** (+7) | 0 |
  | 10 WORLD GP 2 | 295 / **277** (-18) | 241 / **260** (+19) | 238 / **232** (-6) | 173 / **174** (+1) | 0 |
  | 11 GRAND FINAL | 278 / **265** (-13) | 234 / **237** (+3) | 228 / **232** (+4) | 166 / **174** (+8) | 0 |

  None dropped on either console on any event. PAL's worst is now 289
  (WORLD GP 1; int20's 295, WORLD GP 2); NTSC's 241 (STREET CUP 3; int20's
  244, WORLD GP 1). After the flag, with every PAL frame two ticks, the
  streamer catches up at the full pace once two tiles behind: up to 260
  (WORLD GP 2; int20 241). Before the frame-time work camera d measured 307 of 312
  on WORLD GP 1 PAL and 257 of 262 on STREET CUP 2 NTSC.
- **Streaming under d** (scratch `rescue_check.py`: the scripted driver, PAL
  for the two-tick frames, every 4th frame every world tile the camera can
  show against the VRAM map — `assert_floor_matches_world`'s check —
  plus SELECT every 500 frames and the map checked every frame after it
  until clean): all twelve events on PAL before the late-frame rule (654
  checks each); with it WORLD GP 1, WORLD GP 2, GRAND FINAL and STREET CUP 2
  on PAL and WORLD GP 1, STREET CUP 2 and GRAND FINAL on NTSC, and on the
  final streaming code WORLD GP 1 and GRAND FINAL on both consoles (545
  checks each): **0 frames with a stale or wrapped tile**, 0 rescue frames
  stale (127 rescues, the car back on the line). NEON HARBOR's split
  (STREET CUP 1, PRO TROPHY 3) and the reversed GRAND FINAL among them. A harsher rescue — steered off the road for 90
  frames, then SELECT, eight times on ROOKIE CUP 1 — left 17 far tiles
  stale for 5 frames once (the window's centre jumped 115 texels with the
  heading; int20, the same pads: 0). The map waits FGT_STREAM_HOLD frames
  after a rescue on either camera; recorded, not changed.
- **Balance:** none. The camera never touches the race: the same scripted pads on int20 and on
  camera d (`7fda8505`'s ROM and the final one; `race_record.py`, the pack driver, every frame of the race and
  the run home: the race tick and each car's X, Y, sub-texel, heading,
  speed, lap and place) give the same record frame for frame on ROOKIE CUP
  1 NTSC (7,471 frames; the player's flag on tick 7,143, places
  2-5-0-4-3-1 alike) and WORLD GP 1 PAL (9,975 frames; flag on tick
  11,642). The one field that differs is the player's own CF_HOME, a
  follower's field the player never writes or reads, holding a constant
  left from before the race (53572 / 531).
- **Gates** on the final ROM: `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`
  (47,041 B of code identical), `cleanroom`, `width-check`, `tick-check`,
  `time-check`, `map-check`, `register` — each exit 0.
- **Tests** (at most three processes). Verbatim:

  ```
  (bd6d021a: the final ROM but for SUNSET BAY's sun; three processes, other
  sessions' emulators also running — load 7..9)
  tests/test_forge_gt_race_rules.py:                     22 passed in 1903.12s (0:31:43)
  tests/test_forge_gt_race_view.py:                      30 passed in 903.95s (0:15:03)
  tests/test_fgt_revisits.py -k 'not cannot_be_cut and not target_rows': 22 passed, 36 deselected in 807.22s (0:13:27)
  tests/test_forge_gt_pause_menu.py:                     10 passed in 1129.66s (0:18:49)
  tests/test_forge_gt_split.py:                          10 passed, 2 errors in 1098.83s (0:18:18)
  tests/test_forge_gt_stopped.py:                        8 passed in 2474.86s (0:41:14)
  tests/test_forge_gt_laptimes.py:                       12 passed in 1568.78s (0:26:08)
  tests/test_forge_gt_frontend.py:                       5 failed, 41 passed in 774.31s (0:12:54)
  tests/test_forge_gt_ending.py:                         14 passed in 819.16s (0:13:39)
  tests/test_forge_gt_intro.py:                          19 passed in 248.99s (0:04:08)
  tests/test_fgt_tools.py:                               1 failed, 22 passed in 1487.20s (0:24:47)
  tests/test_fgt_tracks.py:                              86 passed in 94.34s (0:01:34)
  tests/test_fgt_exhirom.py:                             12 passed in 7.94s
  tests/test_forge_gt_rom0.py:                           21 passed in 102.72s (0:01:42)
  tests/test_fgt_sky_convert.py:                         30 passed in 8.28s

  (015caf27, the final ROM)
  tests/test_forge_gt_race_view.py:                      30 passed in 933.33s (0:15:33)
  tests/test_forge_gt_split.py:                          12 passed in 1786.76s (0:29:46)
  tests/test_forge_gt_frontend.py:                       46 passed in 783.77s (0:13:03)
  (int20's tree, c674141e)
  tests/test_fgt_tools.py -k lap_table:                  1 failed, 21 deselected in 3.37s
  ```
  The reds: `test_fgt_tools::test_the_lap_table_is_the_catalogues_and_the_classes_overlap_on_the_road`
  is red on int20's tree too (PINE RIDGE: the HALCYON C maxed 56.22 s is not
  2 % slower than the quickest stock A, 55.22 s — `tuning_laps.json` and
  the catalogue, which this branch does not touch; int20 did not run the
  module). The frontend's five and the split's two errors were "scene 1
  never arrived" / "START did not skip the intro" under load — int20's
  open item 3, the same tests — and all passed on the final ROM with the
  machine quieter. Earlier rounds on this branch found and fixed three real
  ones: the cars' OAM block (race_view), the start lights' slivers
  (race_rules' two whole races) and two revisit tests that bake int20's
  view (a check 9 frames after a rescue; differing tiles counted out to 556
  texels).
- **Screenshot sheets** (int20 against d, the same race and frame: the grid,
  a straight and a corner on every circuit and two revisit layouts — PINE
  RIDGE's logging road, the reversed GRAND FINAL):
  `<resume>/camd_shots/camd_e00.png` .. `camd_e05.png` (the six circuits'
  first events), `camd_e10.png` (WORLD GP 2) and `camd_e11.png` (GRAND
  FINAL), from the final ROM. The HUD's clock can read a hundredth or two
  apart on the two ROMs on the same frame (a text patch waiting its upload);
  the race tick counts are equal (checked: tick 1,100 at racing frame 900
  on both).

**int20: the revisits and the SPARRA RS's two frame sets on one 6 MB image**
(`claude/fgt-int20`, from `claude/fgt-revisits` `181a350d` with
`claude/fgt-driver-arms` `f0b7076e` merged, both from int19 `b855e31d`;
ROM `b61e2ffd2ac1fcb702488cb2fb65ec20…`, silent `3d59ed538767fde22025ae695aba1d8e…`,
`<resume>/builds/superforge_gt_int20_b61e2ffd.sfc` /
`..._silent_3d59ed53.sfc`). Not merged: `claude/fgt-title-theme` (the
owner reviews it apart). Nothing generated was taken from either side.
- **The collision: the car frames' claim.** The arms branch grew `fgt_cars`
  44 → 45 windows, `fgt_show` 9 → 10 and `fgt_car_dir` to 8,316 B — 66,460 B
  against int19. The revisits had cut `fgt_cars` 44 → 40 (the eight rows'
  1,298,432 B) to put four revisit worlds in FastROM, so against the
  revisits the merge costs 197,532 B: five car windows, a showroom window and
  924 B of directory. Resolved by taking the arms branch's claim sizes and
  `pack.py`'s nine-row `CAR_CHUNKS = 45`, then regenerating: `make
  build/fgt/engine_state_globals.inc`, `blob_order.py --write` (the 51
  claim sites between BLOBS-BEGIN and BLOBS-END; neither side's block was
  kept) and `make register`.
- **Where the claims landed** (the allocator's choice, unchanged by hand):
  - FastROM holds three revisit runs of eight beside the first visits' 48
    and the cars' 45, not four (U0 has 13 windows after the 48, L0 19 after
    the cars). PINE RIDGE's (layout 7, WORLD GP 2: the dearest PAL frame)
    is in L0 180..187, SAKURA RING's (10) in U0 112..119, GRAND CIRCUIT's
    (11) in L0 172..179. **RED MESA's (9, WORLD GP 1) moved to a slow lane**,
    L1 40..47: the revisits measured its WORLD GP 1 at 289 lines slow
    against 290 fast, the least sensitive of the four, and the allocator's
    order put it last. Its `fast = true` is dropped from
    `fgt_tracks/feature.toml` (it changed nothing: the same allocation
    either way), so the file says what is fast.
  - The car frames: L0 127..171 (banks `$C0-$EC`, `$0000`), the lane and
    first window int19's 44 had; set R is the last rows.
  - The slow lanes are full (8 B free). The scalar claims that no longer fit
    there went to U0 window 120 (`$B9:8000`, fast): `fgt_proj_k` (read per
    car a tick by `fgt_cars`), `fgt_font` and nine palettes, 4,416 B.
- **Room.** 5,902,648 B of claims in the 6,193,152 B of data windows:
  **290,504 B free** (the revisits: 488,036; int19: 2,039,336 by the arms
  branch's count). Eight empty windows: U0 121..124 and 126 (fast), L0
  188..190 (fast); the rest is window 120's tail (28,352 B). ROM0
  30,877 of 32,704 B used, **1,827 B free** (FGT_PROFILE 1,437); FARCODE
  15,767 of 32,768 used, **17,001 B free**.
- **Conflicts and their resolutions.** `fgt_cars_rom/feature.toml` (the
  arms branch's 45 windows), `tools/fgt/pack.py` (the arms branch's rows,
  `CAR_CHUNKS = 45`), `main.asm`'s blob block (regenerated), design.md
  §3.1's room paragraph (both, and int20's figures), the paper cuts' end
  (both sections, in merge order). `fgt_drive.py`, design.md's other hunks
  and everything else merged cleanly.
- **Fixed in the merge** (red only after it, or red on the revisits and
  found by a test the revisits did not run):
  - `test_forge_gt_rom0::test_the_asset_windows_keep_out_of_the_linkers_and_end_at_the_map`
    (merge-caused): it asserted a further 256 KB claim lands in the extra
    2 MB; the cars' growth filled the extra 2 MB, so the 256 KB lands in
    FastROM's last windows. It now asserts the game's own claims reach the
    extra 2 MB and that 256 KB more still fits outside the linker's windows.
  - **An uninitialised read of `$7E:0DB6`** (already red on the revisits,
    `89aa62a0`: `test_forge_gt_frontend`'s two uninitialised-read walks; the
    revisits did not run that module). `SV_CHAMP` is the career block's last
    byte (71 of 72), and three A16 reads of it (`fgt_level_top_far` twice,
    `fgen_mark_far`) read one byte past `US_SAV`. Harmless on int19, where
    what follows `US_SAV` is written first; the revisits' allocation put
    `US_PROF` (written only by the profiling build) there. Each now reads
    the word ending at `SV_CHAMP` and keeps its high byte (`xba`), +3 B of
    FARCODE; menu-side only.
- **The SPARRA RS's frame sets from the merged claim:** race_view's seat
  tests (the frame id's set the units and the flip call for, VRAM that
  set's ROM frame, screenshot pixels of both seats, every SPARRA on the
  road) and the frontend's turntable tests pass on the merged ROM; the
  claim is in the lane and windows it had, and the revisit worlds' FastROM
  runs did not move it.
- **Frame cost, WORLD GP 2, PAL, the pack driver** (`SF_REGION=pal
  frame_scan.py 10 --two-ticks-home --noline`, the stock class car, the same
  scripted driver on each ROM):

  | ROM | WORLD GP 2's layout | to the flag | after the flag (every frame two ticks) |
  |---|---|---|---|
  | int20 `b61e2ffd` | 7, the revisit (logging road; FastROM, L0) | **295 of 312** (94.6 %), frame 1763 (two ticks); next 281 | 241 |
  | int19 `c311c244` | 1, PINE RIDGE's first visit (U0) | **295 of 312** (94.6 %), frame 1763 (two ticks); next 281 | 255 |
  | revisits `89aa62a0` (re-run here) | 7 | 296 of 312 (94.9 %), frame 1763; next 281 | 242 |

  None dropped on any. The dearest frame is the same frame of the same race
  on all three (13,403 frames to the flag on the revisit layout, 13,374 on
  the first visit's), so the revisit layout does not raise WORLD GP 2's
  worst frame. int20 is a line under the revisits on the same frames (not
  attributed: the merge moved `fgt_proj_k` into FastROM, added the frame-set
  choice to `fgtc_tick` and took the palette swap out of VBlank). The
  pre-fix merge ROM (`326a8ab2`) scanned the same, 295 / 241.
- **Gates** on `b61e2ffd`: `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`
  (46,644 B of code identical), `cleanroom`, `width-check`, `tick-check`,
  `time-check`, `map-check`, `register` — each exit 0.
- **Tests** on ROM `b61e2ffd` (at most three processes). Verbatim:

  ```
  (pre-fix merge ROM 326a8ab2)
  tests/test_fgt_exhirom.py tests/test_forge_gt_rom0.py: 1 failed, 32 passed in 51.18s
  tests/test_forge_gt_frontend.py:                       2 failed, 44 passed in 501.85s (0:08:21)
  tests/test_fgt_revisits.py -k 'target_rows and 10-':   3 passed, 54 deselected, 1 xfailed in 1135.17s (0:18:55)

  (final ROM b61e2ffd)
  tests/test_fgt_exhirom.py tests/test_forge_gt_rom0.py: 33 passed in 63.27s (0:01:03)
  tests/test_fgt_cars_convert.py tests/test_fgt_show_convert.py: 81 passed in 21.63s
  tests/test_fgt_tracks.py:                              86 passed in 59.35s
  tests/test_forge_gt_race_view.py:                      30 passed in 640.58s (0:10:40)
  tests/test_forge_gt_frontend.py (first run):           2 failed, 44 passed in 530.44s (0:08:50)
  tests/test_forge_gt_frontend.py (the module again):    46 passed in 517.49s (0:08:37)
  tests/test_forge_gt_ending.py:                         14 passed in 520.90s (0:08:40)
  tests/test_fgt_revisits.py -k 'not cannot_be_cut and not target_rows': 22 passed, 36 deselected in 498.04s (0:08:18)
  tests/test_fgt_revisits.py -k 'target_rows and 10-':   3 passed, 54 deselected, 1 xfailed in 1040.10s (0:17:20)
  tests/test_forge_gt_laptimes.py:                       12 passed in 1025.74s (0:17:05)
  ```
  The pre-fix reds are the two fixed above (the room test; the
  uninitialised read, which the revisits' ROM shows the same:
  `test_forge_gt_frontend -k uninitialised` there, 2 failed). The final
  ROM's first frontend run failed `test_start_pressed_while_the_title_song_loads_gives_the_same_menu`
  and `test_the_tune_shop_without_a_car_shows_nothing_fitted` with "scene 1
  never arrived" (the second's capture: the CPU reading wild banks) beside
  two other emulator processes; both passed alone, passed after the
  uninitialised walk in one process, and the whole module passed on the
  re-run, so they are recorded as flaky, not as the merge's (open item
  below). The row shard is WORLD GP 2's four rows (the xfail is
  `REVISIT_ROW_EXCEPTIONS` (10, "hstock"), accepted). Not run: the long
  shortcut tests and the other row shards (not in this sprint), `test_fgt_tools`,
  `test_forge_gt_lines` (its GRAND FINAL reds are open for the owner) and
  round 4.

**revisits: each circuit's second event on a harder layout of it**
(`claude/fgt-revisits`, from int19 `b855e31d`; ROM `89aa62a0044bb87a718dde69be0d79c7…`, silent
`e5241958441fbfc9b55f3a3089bfd7d6…`, `<resume>/builds/superforge_gt_revisits_89aa62a0.sfc` /
`..._silent_e5241958.sfc`). The owner: "When we revisit that track later,
let's narrow the lanes. I also want you to make some changes to the track
layout when we revisit these to add variety and make driving them more
challenging." Each revisit is its own full world in the 6 MB image
(design.md §3.2); tools and results in `<resume>/revisits_tools/`.
- **What was built**, one commit a milestone:
  1. *Per-event layouts.* Twelve track layouts (`track_defs.TRACKS`, 6..11
     the revisits); the event table's track byte is the layout. The floor,
     stream, surface reads, path, lines, grid and minimap follow it; the sky,
     song and name the circuit. Revisit worlds are claims of their own
     (`fgt_world6..11`), `fgtf_select` reads each layout's first bank and
     window address; the stream's MVN stub is in work RAM; per-layout tables
     are far data (ROM0 999 → 1,886 B free). SUNSET BAY's revisit (PRO
     TROPHY 1): every straight back to 48 texels.
  2. *Two dirt runs* in the rival kernel and the bake (`LB_DF2/LB_DT2`); the
     converter refuses unpainted dirt. RED MESA's revisit (WORLD GP 1): a
     second wash through the Sun Bowl. PINE RIDGE's revisit (WORLD GP 2): a
     logging road on the two straights either side of Timber Drop, in a new
     alpine dirt paint. The station blob became one 64 KB bank (two pinned
     claims).
  3. *NEON HARBOR's waterfront bus-stop* (PRO TROPHY 3) and *SAKURA RING's
     back-straight bus-stop* (PRO TROPHY 2), both walled behind the kerb.
  4. *GRAND CIRCUIT reversed* for the GRAND FINAL: the start line and grid
     replaced, the chevrons pointing the new way, every complex walled.
  5. *Records:* a course record and a personal best a layout; revisit bests
     in a battery block of their own (`fgt_rvpb_ram`); the records re-seeded;
     `no_literals` reads an SRAM literal at the map's battery address.
  6. *Balance:* 83 solo laps on the revisit floors; the revisit fields
     re-designed; the target rows raced; four revisit worlds in FastROM (the
     dearest frames' layouts).
- **Deviations from the brief, and why.**
  - PINE RIDGE's logging road is the two straights either side of Timber
    Drop (8769..9217, 9654..10287), not the research's whole stretch through
    the return loop and Timber Drop (8300..10400): that needs 316 floor tiles
    of the 256 (every kerbed arc's edge on dirt is ~30 new tiles; unkerbed
    3 fewer, no snowfield 6 fewer). The straights take 246. It costs the
    player 0.1 s a lap: options in §4.
  - SAKURA RING's second stop sits at x 2244 (31 × 24 texels past the
    first stop), not the research's 2240, so its cuts repeat the first's
    tiles: 252 instead of 259.
  - The shortcut tests assert the owner's binding rule (no line off the
    tarmac beats the best clean one; wall slides accepted) and PRINT int6's
    CUT_MARGIN, which the reversed Flat Right does not hold (a line run wide
    on the exit, past the wall's end, ties the best clean line, 301 = 301 —
    int14's accepted gc-flat-right shape).
  - Records were built in milestone 1..4's commits as a circuit's (an
    interim), then per layout in milestone 5.
- **Room.** ROM0 30,818 of 32,704 B used, 1,886 B free (FGT_PROFILE 1,496;
  int19: 999 / 609): the MVN stubs went to work RAM and the per-layout tables
  to far data. FARCODE 15,939 B used, 16,829 free. Assets: 214 claims,
  5,705,116 B of the 6,193,152 B of data windows; **488,036 B free** (14
  empty windows: L1 55..62, U0 120..124 and 126). The revisits took
  1,617,728 B: six worlds 1,572,864, six tilesets 98,304, the lines 56,320
  (the station blob a 64 KB bank), paths, surfaces, palettes and minimaps
  21,312; the car frames' claim gave back 131,072 (44 → 40 windows, the
  1,298,432 B it holds).
- **Frame cost** (`frame_scan.py`, PAL, `--two-ticks-home`, whole races
  through the run home; `--noline` is the pack driver): PRO TROPHY 1 285;
  PRO TROPHY 2 (pack) 280; PRO TROPHY 3 293 (and 293 with its world in
  either lane: one two-tick frame of the pack's work); WORLD GP 1 289 (its
  world in a slow lane then); WORLD GP 2 (pack) **296 of 312** (94.9 %, one
  frame at 29 s; the next 281); GRAND FINAL (pack) 279; after the flag 227 ..
  242. None dropped. The four fast runs went to PINE RIDGE's, RED MESA's,
  SAKURA RING's and GRAND CIRCUIT's worlds; SUNSET BAY's and NEON HARBOR's
  are slow. On the final ROM (`89aa62a0`), the pack driver again: PRO TROPHY 3 290, WORLD GP 1 290, WORLD GP 2 296 (the same frame).
- **The probes** (`<resume>/revisits_tools/probe_rv.py`, int14's p14.py:
  every run from one restored state; a seed grid, then a coordinate descent
  of the clean and the off-road classes until a pass improves neither;
  braked seeds where the corner is slow) — best clean / best wall-only /
  quickest off the tarmac, race ticks:

  | complex | car | clean | wall | off | converged |
  |---|---|---|---|---|---|
  | NEON HARBOR's waterfront bus-stop | NOVALUX S at its ceiling | 367 | 368 | — | yes (123 runs) |
  | SAKURA RING's second bus-stop | MERIDIAN GT at its ceiling | — (brake driver 504) | 551 | 620 | yes (260 runs) |
  | GC reversed: Turn One | AEGIR LM at its ceiling | 251 | 252 | 439 | yes (150 runs) |
  | GC reversed: Paddock Bend | AEGIR LM at its ceiling | 229 | 229 | — | yes (267 runs) |
  | GC reversed: Back Stretch + Lake | AEGIR LM at its ceiling | 328 | 325 | — | yes (280 runs) |
  | GC reversed: Clubhouse, chicane, Infield | AEGIR LM at its ceiling | 454 | 452 | — | yes (150 runs) |
  | GC reversed: West Hairpin | AEGIR LM at its ceiling | 270 | 271 | — | yes (213 runs) |
  | GC reversed: Stadium | AEGIR LM at its ceiling | 224 | 219 | — | yes (150 runs) |
  | GC reversed: East Hairpin | AEGIR LM at its ceiling | 271 | 269 | — | yes (230 runs) |
  | GC reversed: Flat Right (timed 14 past) | AEGIR LM at its ceiling | 301 | 306 | 301 | no (420 runs) |
  | GC reversed: the Esses | AEGIR LM at its ceiling | 480 | 463 | — | yes (150 runs) |

  No line off the tarmac beats the clean one anywhere (the reversed Flat
  Right's quickest line off ties it, 301, after 420 runs not converged). SAKURA RING's second
  stop: no probe line got through without touching a wall (the aim-ahead
  family cuts a 126-deep step), so its clean reference is the `brake`
  driver (504); the quickest line off is 620.
- **Records:** twelve seeds (`rec_seeds.py --show`): SUNSET BAY CLU
  0'50"16, PINE RIDGE BRA 1'07"36, NEON HARBOR BLI 1'05"13, RED MESA CLU
  0'40"95, SAKURA RING VET 0'48"51, GRAND CIRCUIT VET 1'08"45 (now each
  from its first-visit event alone); revisits MAN 0'39"83, STA 0'52"50, DEM
  1'02"78, VET 0'36"21, DEM 0'41"78, STO 1'01"56.
- **Gates** on `dfccfcbb`: `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`
  (46,757 B of code identical), `cleanroom`, `width-check`, `tick-check`,
  `time-check`, `map-check`, `register` — each exit 0.
- **Tests.** On ROM `89aa62a0` (frozen tree copies; at most three
  processes; race_rules alone). Verbatim:

  ```
  tests/test_fgt_revisits.py (not the shortcuts, not the rows): 22 passed, 36 deselected in 552.25s (0:09:12)
  tests/test_fgt_revisits.py -k cannot_be_cut (9 complexes):     1 failed, 9 passed, 48 deselected in 4390.71s (1:13:10)
  tests/test_fgt_revisits.py -k "sk_rv_stop2 or gr_flat14":      2 passed, 56 deselected in 1127.35s (0:18:47)
  tests/test_fgt_revisits.py target rows, three more batches:        5 passed, 43 deselected in 1893.62s (0:31:33)
                                                                 1 failed, 7 passed, 40 deselected in 1530.01s (0:25:30)
                                                                 2 failed, 6 passed, 40 deselected in 1996.36s (0:33:16)
  tests/test_fgt_tracks.py:            86 passed in 76.55s (0:01:16)
  tests/test_fgt_tools.py:             1 failed, 21 passed in 723.69s (0:12:03)
  tests/test_fgt_exhirom.py:           12 passed in 3.95s
  tests/test_forge_gt_rom0.py:         21 passed in 72.50s (0:01:12)
  tests/test_forge_gt_dirt.py:         5 passed in 58.46s
  tests/test_forge_gt_laptimes.py:     12 passed in 1043.34s (0:17:23)
  tests/test_forge_gt_lines.py:        3 failed, 22 passed in 3526.13s (0:58:46)
  tests/test_forge_gt_split.py:        12 passed in 957.94s (0:15:57)
  tests/test_forge_gt_rubberband.py:   15 passed in 2576.48s (0:42:56)
  tests/test_forge_gt_round4.py -k cannot_be_cut, three shards and a re-run:
    (bus-stop, Lantern Step x2, Narrows)    1 failed, 3 passed, 45 deselected in 2286.91s (0:38:06)
    (int14 walled: flat-right, infield, lake, paddock) 1 failed, 3 passed, 45 deselected in 2127.38s (0:35:27)
    (hairpins, chicane-clubhouse, esses)    2 failed, 2 passed, 45 deselected in 3650.20s (1:00:50)
    (hairpins, re-run after the fix)        2 passed, 47 deselected in 2567.65s (0:42:47)
  tests/test_forge_gt_race_rules.py (alone): 22 passed in 1542.77s (0:25:42)
  ```

  Round 4's two remaining reds are int19's accepted ones:
  `lantern_step[sparra+2]` ("held 493 against braked 496") and
  `int14_walled[gc-flat-right]` (294 against 286 + 15, int19's numbers);
  the hairpins' first failures were a NameError of this
  sprint's (paper cuts), fixed and re-run. The revisits' shortcut failure
  was SAKURA RING's second stop before the `brake` driver was added (no clean run); its re-run is the second line. The
  rows' three failures are the three HARD stock-car rows now in
  `REVISIT_ROW_EXCEPTIONS` (xfail with the reason; added after the races,
  not re-raced). `test_fgt_tools`' one is int18's accepted red (PINE RIDGE's
  lap table). `test_forge_gt_lines`' three: §4 item 7. A first batch
  (PRO TROPHY 3's four rows and the GRAND FINAL's ceiling row, the last
  re-raced in the next batch after its pole car changed) was stopped
  before its summary line; its printed rows are in the record's table.
- **Screenshots** in `<resume>/revisits_shots/`: `topdown_<c>_*_before_after.png`
  and `topdown_<c>_*_crop_*.png` (each circuit, first visit against revisit,
  the changed cells outlined); driven: `sunset_revisit_narrow_test.png`,
  `pine_revisit_logging_road_{0,1}.png`, `mesa_revisit_sun_bowl_wash_{0,1}.png`,
  `neon_revisit_bus_stop_cp1_{a,b}.png`, `sakura_revisit_second_bus_stop_cp11_{a,b}.png`, `grand_final_reversed_start_grid.png`,
  `grand_final_reversed_start_away.png`, `grand_final_reversed_{east_hairpin,esses,chicane}_walled.png`,
  `pro_trophy_1_results_revisit_best.png`.

**int19: the title hood, the units seat and the stopped player on the 6 MB
image** (`claude/fgt-int19`, from `claude/fgt-exhirom` `7edb4da8`: merges
of `claude/fgt-title-hood` `46fb1561`, `claude/fgt-units-seat` `b91a66ef`
and `claude/fgt-stopped-player` `5025be2b`, which holds
`claude/fgt-rubberband` `0e1f21b5`; ROM `c311c244…`, silent `9e3ca461…`,
`<resume>/builds/superforge_gt_int19_c311c244.sfc` /
`..._silent_9e3ca461.sfc`). The three branches were built on int18's 4 MB
LoROM; nothing generated was taken from either side of a merge.
- **Conflicts and their resolutions.**
  - `game/forge_gt/main.asm`, the claim sites between BLOBS-BEGIN and
    BLOBS-END: the rubber band's two rows grow `fgt_stats` from 16,640 to
    16,672 B, so the slow lanes re-pack. The block was regenerated on the
    ExHiROM map (`make build/fgt/engine_state_globals.inc`, then
    `blob_order.py --write`). It is the stopped-player branch's order
    (`intro_pal`, `intro_card_pal`, `sky_bd` after `sky_pal`; `bear` after
    `car_paints`) with the ExHiROM window argument.
  - `docs/fgt/design.md`'s test table: the frontend row carries the title
    hood's clause and the units seat's (46 tests). Race view is the units
    seat's row (30).
  - This file's §3 and the paper cuts' end: both sides kept, in merge order.
  - Everything else merged cleanly: `fgt_cars.asm` (the seat hooks beside
    exhirom's FARCODE comment), `fgt_show` (its DP claim 30 → 32 B,
    re-placed by the allocator), `fgt_save.asm`, `fgt_lines.asm`,
    `fgt_race.asm`, `menu.asm`, `state.toml` and `gen_game_data.py`. The
    game data, lines, records and allocator outputs are rebuilt by
    `make forge_gt` (`build/` is not committed).
  - `make register-write` (in its own commit): `fgt_hud`'s census row was
    stale since int18's pause panel (cgram ×2, oam ×2).
- **Interactions checked.**
  - The rubber band reads `fgt_stats` with `lda f:fgt_stats_bin + …, x`.
    It is at `$40:0000` (window 32, a slow lane), and its 16,672 B stay
    inside one bank.
  - `test_forge_gt_rubberband` reads the blob at the claim's own file
    offset (`symbol_map.json` `start`), not by LoROM arithmetic.
  - The seat code (`fgtc_seat_*_far`, `fgsh_seat_far`) is FARCODE, so ROM0
    is the stopped-player branch's.
  - A new NTSC career now starts at mph. Every module of the three
    branches passes with that default, including the rubber band's and
    the stopped player's whole races.
- **Room.**
  - ROM0: 31,705 of 32,704 B used, 999 B free (FGT_PROFILE 609 B free;
    margin 512). Nothing had to move to FARCODE.
  - FARCODE: 14,023 of 32,768 B used, 18,745 B free.
  - Assets: 166 claims, 4,087,388 B, so 2,105,764 B of the 6,193,152 B of
    data windows are free (32 B fewer than exhirom: the rubber band's
    rows).
- **Gates:**
  - `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` (45,728 B of code
    identical; the one unreachable site noted, as before);
  - `cleanroom`;
  - `width-check` (0 findings);
  - `tick-check` (0 NEW);
  - `time-check` (0 NEW);
  - `map-check` (0 NEW);
  - `register` (OK after the regeneration).
- **Tests.** Every new or changed module of the merged branches, on ROM
  `c311c244…`. They ran in three lanes, one in this tree and two in tree
  copies (rom0's plants rebuild the game). race_rules ran alone afterwards.
  Every module passed, so none of the accepted reds came back. The
  accepted reds are `let_by[11-4]`, PINE RIDGE's lap table, round4's
  `lantern_step[sparra+2]`, Harbour Gate and gc-flat-right; `let_by` is
  in `test_forge_gt_lines` and passed, and the rest are in modules not in
  this pass. Verbatim:

```
tests/test_fgt_exhirom.py:           12 passed in 4.22s
tests/test_forge_gt_rubberband.py:   15 passed in 3392.49s (0:56:32)
tests/test_forge_gt_stopped.py:      8 passed in 2496.72s (0:41:36)
tests/test_forge_gt_region.py:       13 passed in 1017.42s (0:16:57)
tests/test_forge_gt_frontend.py:     46 passed in 811.31s (0:13:31)
tests/test_forge_gt_race_view.py:    30 passed in 1129.33s (0:18:49)
tests/test_forge_gt_max_modes.py:    23 passed in 455.01s (0:07:35)
tests/test_forge_gt_intro.py:        19 passed in 214.80s (0:03:34)
tests/test_fgt_ui_convert.py:        22 passed in 9.32s
tests/test_fgt_cars_convert.py:      20 passed in 12.17s
tests/test_fgt_show_convert.py:      60 passed in 20.00s
tests/test_forge_gt_lines.py:        25 passed in 4066.13s (1:07:46)
tests/test_forge_gt_split.py:        12 passed in 1172.58s (0:19:32)
tests/test_forge_gt_race_rules.py:   22 passed in 1782.42s (0:29:42)
tests/test_forge_gt_laptimes.py:     12 passed in 1401.09s (0:23:21)
tests/test_forge_gt_ending.py:       14 passed in 635.89s (0:10:35)
tests/test_forge_gt_rom0.py:         21 passed in 67.66s (0:01:07)
```

  design.md's test table counts for ending (13), max_modes (21) and
  rubberband (12) were already stale on the branches. They are now the
  collected counts (14, 23 and 15).
- **Screenshots** in `<resume>/int19_shots/`:
  - `title.png`: the settled title, with the reworked hood;
  - `options_HARD.png`: a new career's OPTIONS at HARD. SPEED reads MPH
    (an NTSC console), and there is no level text under the rows (the trim);
  - `race_{mph,kmh}_{astern,right,left}.png`: a SPARRA RS race in each
    unit, from the race-view seat test run with `FGT_SHOTS`;
  - `pstop_1_across_*.png`: rivals going round the player's car parked
    across the road (`fgt_lines_cases.py pstop 1 across`; `_1`, `_2`, `_3`
    and `_7` show a rival beside it). `pstop_1_apex_across_sheet.png` is a
    contact sheet of these and the `apex` shots. The run had no contact
    and no wheel off the road.
  - `pstop_1_straight_*.png`: the straight case. Its shots fire while a
    rival is alongside, which on a straight is outside the chase camera's
    view, so they show the parked car alone.

**exhirom: the 6 MB image** (`claude/fgt-exhirom`, from int18 `7317338f`;
ROM `a6835789…`, silent `6bd8f9c8…`,
`<resume>/builds/superforge_gt_exlorom_a6835789.sfc` /
`..._silent_6bd8f9c8.sfc`; the brief named the copies "exlorom"). The brief
asked for ExLoROM. Mesen2 does not map ExLoROM (it maps it as LoROM, so the
extra 2 MB is unreachable), so the image is ExHiROM, which Mesen2 and the
FXPak map the same way. design.md §3.1 has the map, why, and the room
(2,105,796 B free).

- **The lockstep** (`tools/fgt/ab_trace.py`, now with the audio CPU's RAM,
  the DSP registers and a third power-on that plays the ending). int18's ROM
  was recorded and the same pads and pokes were replayed on this one:
  13,856 frames.
  - **Picture:** VRAM, CGRAM and OAM are equal on every frame but one (one
    VRAM byte, a forced-blank upload frame in the ending).
  - **Battery:** equal after the career.
  - **Work RAM:** equal but in the cells that hold ROM addresses, in the
    load meter `US_LOAD_V`, and in the audio handshake state, stack and
    `US_MVOL` for about 450 frames around the third power-on's forced race
    end, which then agree again.
  - **Audio CPU:** RAM and DSP drift once a race is under way, in power-ons
    1 and 3, not in 2. The cause is that the worlds are in fast ROM: 48
    windows, too long for a slow lane.
- **What the lockstep caught on the way.** The first two layouts each
  started the race a tick early.
  - **First layout:** a HiROM audio export in a fast bank. TAD's loader
    moved more bytes a frame.
  - **Second layout:** claims in fast banks. The title's and menu's frames
    ended earlier, and the race's first tick waits on the engine voice's
    handshake with the audio CPU.
  - **The fix:** windows 1..31 keep their LoROM addresses (`$01-$1F:8000`,
    slow), the audio export stays LoROM in windows 1 and 2, and the slow
    lanes are packed first.
- **Tests and gates.** `tests/test_fgt_exhirom.py` (12): the map against the
  ExHiROM rule, the generated config, every bank on the emulator, ExLoROM's
  missing 2 MB, every ROM claim on the bus, bank `$00` = ROM0, the battery
  at `$A0:6000`, the new region's first, middle and last bytes by CPU and
  by DMA, the lane rule, and the 6 MB and 5 MB checksums. Other rails' ROMs
  are byte-identical (toy, microzero, racer checked). The gates pass:
  rom0-check (with the silent ROM), cleanroom, width, tick, time, map.
- **The GT suite** (`tests/test_forge_gt_*.py`, `tests/test_fgt_*.py`, ROM
  `a6835789…`). It ran in two tree copies, at most two processes, with
  race_rules alone. The machine was shared and heavily loaded, so round4
  took about five hours.
  - **Every test passes but six, and all six fail the same way on int18's
    tree:**
    - `test_forge_gt_lines` `let_by[11-4]` (int14's accepted item);
    - `test_fgt_tools` `the_lap_table…` (PINE RIDGE, HALCYON C maxed
      56.22 against the A band's 55.22);
    - `test_forge_gt_round4` `lantern_step[sparra+2]`,
      `sunset_bays…[harbour-gate]` (257 vs 253 + 15) and
      `int14_walled…[gc-flat-right]` (294 vs 286 + 15, identical numbers on
      int18).
  - **Three failures were caused by the move, all in test code, and are
    fixed:**
    - `fgt_drive.car_frame_rom` took a car chunk at `T0 + i × 32 KB` in the
      file. That is wrong for an ExHiROM lane, whose windows are 64 KB apart
      in the image; it now reads chunk `i`'s own offset. Three race_view
      tests: re-run, 27 passed.
    - The tuning-shop test looked for a ROM0 table "once in the ROM"; ROM0
      is now in the file twice.
    - The rom0 test's new 1.5 MB claim was a DMA source.
  - **Verbatim summary lines:**
    - lanes 1 and 2: `5 failed, 436 passed in 10831.46s (3:00:31)`;
      race_view re-run `27 passed in 556.24s (0:09:16)`; rom0 `1 failed, 20
      passed in 48.92s`, then the fixed test `1 passed, 20 deselected in
      1.54s`.
    - engine_audio, ending and laptimes: all passed in the timed-out first
      lane (131 of its 144 tests reported).
    - round4's rest in chunks: `2 passed`, `2 passed`, `1 failed, 1 passed`
      (gc-flat-right), `2 passed`, `2 passed`, `2 passed`, `2 passed`,
      `2 passed`.
    - race_rules: `22 passed in 1977.29s (0:32:57)`.

**units seat: the SPARRA RS's driver follows the units; a new career's unit
follows the console** (`claude/fgt-units-seat`, from `claude/fgt-int18`
`7317338f`; ROM `c653ddf4…`, silent `c66e9799…`,
`<resume>/builds/superforge_gt_unitsseat_c653ddf4.sfc` /
`..._silent_c66e9799.sfc`). The owner: "move the driver in the Sparra
convertible to the left when MPH is enabled, and to the right when KMH is
enabled ... make MPH the default ... or, if you're able to read the region
hardware at startup, change the default appropriately."

- **The default unit.** `fgsv_new` reads `ES_RGN_PAL`, the kit's region
  feature ($213F bit 4, read once at boot):
  - an NTSC console starts a new career at mph. A Japanese console is NTSC
    too and cannot be told from a US one, so it starts at mph as well;
  - a PAL console starts it at km/h;
  - a saved career keeps its unit, and a DEBUG session's fresh career
    follows the same rule;
  - the title shows no unit.

  Tested on the emulator's NTSC and PAL settings (`fgt_units_probe.py`,
  forked per region by `test_forge_gt_region.py`): the options byte in
  work RAM and in the battery, the race HUD's label in VRAM, the DEBUG
  career, and a career saved with the other unit across a power cycle.
- **The seat.** The roadster's frames now hold a figure in BOTH seats.
  Each helmet has its own palette entry: 6 for the car's left seat, 8 for
  its right. The model's dark glass and glint gave those entries up. The
  engine paints the driver's helmet lamp white and the other trim grey (a
  headrest). The white entry is the left one exactly when mph XOR the frame
  the sprites show is H-flipped.
  - The race does this in `fgtc_nmi`'s per-car palette state (bit 3), for
    the player and every rival SPARRA at every grade.
  - The turntable does it in `fgsh_seat_far`, through `SH_SEAT`. That covers
    HOME, DEALER, GARAGE, the tune shop and the ending's podium.
  - The title's car is a closed supercar in the picture, so it is not
    affected.
  - It adds no OAM entry, tile, scan-line slot or byte of art ROM. Asset
    space is unchanged at 8,644 B free.

  The other routes and why they lost (a second frame set, an OAM overlay)
  are in design.md §2.2 "The SPARRA RS's driver". The figure lost its arms,
  gloves and wheel, which would show in the empty seat. Its suit stays in
  the car's paint, and its visor and collar are trim grey now.
- **Cost.**
  - ROM0 1,422 B free (1,450 before; the profiling build 1,032).
  - FARCODE 18,990 B free (19,209 before).
  - Menu DP +2 B.
  - In VBlank, against int18 on the same input (three SPARRAs on ROOKIE
    CUP 2, mph and km/h, 2,400 frames with rescues): the hook's exit is
    1.5 lines later on average and 3 at most. The worst exit is line 256
    of the 225..261 VBlank, against 253 before. The main loop's worst end
    is 241 of 262 lines, against 240.
  - The main-thread tick is unchanged.
- **Tests that assumed km/h** now set it first, because a new career on
  the emulator (NTSC) starts at mph. They are in `test_forge_gt_frontend`
  (the dealer detail, the stat-bar preview, both OPTIONS tests),
  `test_forge_gt_race_view` (the HUD text) and `test_forge_gt_gearing` (the
  0-160 line).
- **Gates.** `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` passed
  (45,060 B of code identical in the silent ROM; the one unreachable site
  noted, as before). `cleanroom`, `width-check` (0 findings; it caught a
  `tay` in A8 in the first turntable version), `tick-check`, `time-check`
  and `map-check` (0 NEW) also passed.

Summary lines, verbatim:

```
tests/test_forge_gt_region.py:    13 passed in 1077.98s (0:17:57)
tests/test_forge_gt_frontend.py:  45 passed in 794.42s (0:13:14)
tests/test_forge_gt_race_view.py: 30 passed in 1092.90s (0:18:12)
tests/test_forge_gt_ending.py:    14 passed in 647.20s (0:10:47)
tests/test_forge_gt_laptimes.py:  12 passed in 1336.49s (0:22:16)
tests/test_forge_gt_gearing.py:   12 passed in 246.31s (0:04:06)
tests/test_fgt_cars_convert.py + tests/test_fgt_show_convert.py: 80 passed in 19.54s
```

(The machine was shared with other agents' emulators, hence the times.)

Screenshots in `<resume>/units_seat_shots/` (the seat tests with
`FGT_SHOTS` set):
- `race_{mph,kmh}_{astern,right,left}.png`: tier 0 from behind, turning
  right, and turning left (a mirrored frame);
- `dealer_{mph,kmh}_a0 / _a8 / _a8_flipped.png`: the DEALER turntable.

**int18: the three nits in one build** (`claude/fgt-int18`, from
`claude/fgt-int17-audit2` `19b726c9`: `claude/fgt-nit-arrow` `c301b23a`
(fast-forward), then merges of `claude/fgt-nit-pause` `7e5ff0a9` and
`claude/fgt-nit-driver` `f74515db`; ROM `9c5942d6…`, silent `f965841c…`,
`<resume>/builds/superforge_gt_int18_9c5942d6.sfc` /
`..._silent_f965841c.sfc`). No code conflicts: the only conflict was the
paper-cut file's end (each branch added a "nits" section). Both sides are kept:
one `## nits` heading holds the arrow, pause-panel and driver entries.
design.md, art_bible.md and this file merged cleanly.
Interactions checked:
- **Glyph 126 in the race.** The race's BG3 text CHR is the whole font
  (`fgt_text` uploads ASCII 32..127, and the pause test reads it as
  byte-identical to `ES_R_FGT_FONT`). So the race holds the arrow too, but
  nothing prints it. The pause labels are `RESUME` / `RESTART RACE` /
  `EXIT TO MENU` and the cursor is `>`. No string, character immediate or
  tile number 126 / 94 occurs in `game/forge_gt/`, `engine/features/fgt_*/`
  or the generated `fgt_game_strings.inc` / `fgt_records.inc`; every '~' left is in
  a comment or is the ca65 `~` operator. `MT_ARROW` is the only user.
- **The pause panel's OAM 64..87 and OBJ palette 7 (CGRAM 240..255).** In
  the race the other claims are HUD 0..23 / palette 6 (224..239), effects
  24..27 and cars 28..63 / palettes 0..5 (128..223). The overlapping claims
  are in other scenes only: the ending's 8..119 and 208..255, the title's
  and the showroom's. The driver adds no sprite and no colour. It is drawn
  in the car's own roles (lamp white 12, glass, body / bodydk, tyre) in
  fixed-size frames, so the car's OAM, tiles and palette slots are as before.
  The panel ends at line 87, above every car line. The pause screenshot
  with a SPARRA RS shows the panel, the gold cursor on RESTART RACE and the
  driver's helmet in the player's car.
Gates: `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` (ROM0 1,450 B
free, 1,060 on the profiling build; FARCODE 19,209 B free; 44,813 B of code
identical in the silent ROM; the one unreachable site noted, which was there
before), `cleanroom`, `width-check` (0 findings), `tick-check`,
`time-check`, `map-check` (0 NEW). Summary lines, verbatim:

```
tests/test_forge_gt_tuning_shop.py: 16 passed in 189.44s (0:03:09)
tests/test_forge_gt_frontend.py:    42 passed in 398.70s (0:06:38)
tests/test_forge_gt_gearing.py:     12 passed in 151.83s (0:02:31)
tests/test_forge_gt_pause_menu.py:  10 passed in 628.99s (0:10:28)
tests/test_forge_gt_race_view.py:   27 passed in 499.51s (0:08:19)
tests/test_forge_gt_laptimes.py:    12 passed in 919.23s (0:15:19)
tests/test_fgt_cars_convert.py:     19 passed in 5.14s
tests/test_fgt_show_convert.py:     60 passed in 10.12s
tests/test_fgt_ui_convert.py:       20 passed in 2.96s
tests/test_forge_gt_ending.py:      14 passed in 445.29s (0:07:25)
tests/test_forge_gt_max_modes.py:   23 passed in 383.28s (0:06:23)
```

Screenshots in `<resume>/int18_shots/`:
- `shop_0_160_*`: the SPARRA RS, CLOSE RATIOS, `0-160 3.03→2.73`, with
  cell 17 blank before BRK.
- `pause_restart_race_*`: in a race with the SPARRA RS.
- `driver_race_{astern,right,left}*`: tier 0 at angle 0 and at angle 1,
  plain and mirrored.
- `driver_dealer_{behind,quarter,side}*`: the DEALER turntable at angles
  0, 8 and 16.

**nit: a driver in the SPARRA RS** (`claude/fgt-nit-driver`, from
`claude/fgt-int17-audit2` `19b726c9`; ROM `d26c9f19…`, silent `9344ec63…`).
The roadster's cockpit is the only open one, so the owner's driver is seen
there: an original figure (`car_models.driver`) in a stock-car racing
firesuit look — white full-face helmet, dark visor, paint-coloured crest,
a suit in the car's paint with darker panels and two plain white chest
patches, black collar and gloves on a black wheel. It sits on the centre
line in a new single centre seat (an off-centre driver would change seats
wherever a frame is mirrored); the two roll hoops moved outboard and are
trim grey now, so they do not merge with the helmet. Only existing palette
roles are used (art bible section 2, "The driver"). Model 1 alone was
re-rendered (race tiers, still, showroom turntable). The other seven
models' strips are byte-identical (pinned in
`tests/fixtures/fgt/car_art_pins_pre_driver.json`). Against int17b's ROM
only the car claim's windows 55..60, the showroom's 96..97 and the header
checksum differ. Size change: 0 B, because frames are fixed-size 4bpp.
`render_car.py` now canonicalises ellipsoids (`det_mesh.install()`), so a
re-render is reproducible: 25 raw frames from two runs were pixel-identical. Tests:
`test_only_the_sparra_rs_strips_changed`,
`test_the_sparra_rs_driver_wears_a_white_helmet` (cars convert), and
`test_the_sparra_rs_driver_s_helmet_is_on_the_screen_from_behind_and_turning`
(race view, screenshot pixels against the art's helmet, astern and both
turning sides). Screenshots: `<resume>/nit_shots/driver_*.png`.

**int17: int16 audit-1's findings, and each MAX level a fresh climb**
(`claude/fgt-int17`, from `claude/fgt-int16-audit1` `c604f633`; one commit
an item; final ROM `fee3d4ed…`, silent ROM `5aa5caa2…`; audit
`docs/audit/forge_gt-int16-audit-1.md`).
- **A1-2, the CHAMPION mark** (`fgt_end.asm` fgen_mark_far): one line,
  "CHAMP MAX 3X", on row 4 at the right, under the credits box and
  right-aligned to its last digit (columns 18..29 at the longest), above
  the list panel and out of its column, in the text set's green, on HOME
  and DRIVERS (it was two rows under the list, in the cursor's gold: a
  seventh item). (int17b: int17 first put it under the title tab, where
  the tab's edge, the backdrop ring and the class badge crowded it;
  `test_the_champion_mark_sits_on_clear_backdrop_on_home_and_drivers`
  checks every pixel of its cells in screenshots, and a plant at the old
  place fails it.) The row is the one stated exception to "text inside the panels"
  besides the tune shop's two (`test_menu_text_stays_inside_its_panels`,
  with the career given the longest mark). Screenshots before / after:
  `<resume>/int17_shots/home_mark_*.png`, `drivers_mark_*.png` (`_before`
  int16, `_int17` under the tab, `_int17b` the final).
- **A1-3, OPTIONS' level text** (`menu.asm` opt_lv_detail_far): MAX nX
  says "HARD, AND RIVALS UP TO +N0%" from MAX 5X (`LV_HELD_N`, the first
  level with a rival held at an engine limit) and "+N0%" below, where it is
  every rival's figure; HARD's reads "QUICKER RIVALS, NO EASING, / SLOWER
  RESCUES AND RUN-OFF / TOP TWO OPEN THE NEXT" (int17b: "DEAR RESCUES" read
  unclear; HARD holds a rescued car a second) (the caps as figures in
  the career's unit do not fit three rows of 28).
  `test_options_describes_each_level_without_overstating` reads all eleven
  from VRAM and works the first held level out from every HARD field.
- **A1-4, the tests' read surface**: the DEBUG "writes nothing" tests also
  read every cartridge-RAM byte's write counter (`fgt_drive`
  `battery_writes` / `assert_no_battery_writes`; the instrument checked by a
  new career's save); `test_a_grand_final_won_at_max_9x_through_options_
  plays_the_whole_ending` (MAX 9X on OPTIONS, the hook never written: its
  prize, the mark 11, no unlock line, unskipped with tick / budget /
  fireworks every frame — 1,380 frames, the dearest 230 of 262 lines,
  fireworks mean 72.3 / most 84 against NORMAL's 12.5 / 18); the MAX 9X
  whole race needs all five rivals home under their own power (CF_PLACE
  read every frame: home on frames 5,642..6,108, the player 6th on 9,186).
- **A1-5, the stock-lap check** re-scoped: `solo_laps.json` keeps each
  key's floor hash ("floors": `solo_laps.floor_hash`, the map, flags and
  path blobs), stamped from the frozen builds the record names
  (`solo_laps.py floor`; `measure` stamps new keys); the test compares a
  circuit only on the same floor and prints why it skips the rest: PINE
  RIDGE, RED MESA, SAKURA RING compared (green); GRAND CIRCUIT, NEON
  HARBOR, SUNSET BAY skipped as moved.
- **A1-1, each MAX level a fresh climb** (the owner's decision, option B,
  built the simpler way): NORMAL and HARD keep the shared `SV_PROG`; a MAX
  level already won has every event; the top open MAX level has its own
  run, `SV_MRUN` (byte 67, spare until then, summed: the newest event in
  the low nibble, the run's level in the high one; another level's run, or
  an older career's 0, reads as ROOKIE CUP 1). A win in the run's newest
  event opens the next there; the top level's GRAND FINAL won opens the
  next level and RESULTS starts its run at ROOKIE CUP 1 (HARD's win starts
  MAX's); MAX 9X's run stays. EVENTS and RESULTS read `fgt_prog_far`; the
  load clamp normalises the byte in work RAM; DEBUG opens every event at
  every level, writing nothing. OPTIONS: NEW CLIMB: A WIN OPENS NEXT.
  design.md §1.2 "Difficulty". Tests in max modes (the rule on the run;
  the climb across a power cycle, HARD untouched; an int16 career loading
  at ROOKIE CUP 1 with 0 battery writes; DEBUG) and the ending (HARD's win
  starts MAX's climb; MAX's win opens MAX 2X at ROOKIE CUP 1, MAX keeping
  every event).
**int17b** (the coordinator's two fixes, one commit each: the mark under
the credits box, HARD's SLOWER RESCUES): final ROM `5c70c125…`, silent
`b7216826…` (`<resume>/builds/superforge_gt_int17b_5c70c125.sfc` /
`..._silent_b7216826.sfc`); the six gates exit 0 (ROM0 1,465 B free, 1,075
on the profiling build; FARCODE 20,017 B free; width 0 findings; tick, time,
map 0 NEW); verbatim:

```
tests/test_forge_gt_max_modes.py: 23 passed in 391.37s (0:06:31)
tests/test_forge_gt_ending.py:    14 passed in 452.51s (0:07:32)
tests/test_forge_gt_frontend.py:  42 passed in 399.04s (0:06:39)
```

int17 itself — gates on its tree: `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`
(ROM0 1,465 B free, 1,075 on the profiling build; FARCODE 20,029 B free; 1
unreachable site noted, pre-existing), `cleanroom`, `width-check` (0
findings), `tick-check`, `time-check`, `map-check` (0 NEW). Builds
`<resume>/builds/superforge_gt_int17_fee3d4ed.sfc` / `..._silent_5aa5caa2.sfc`.
Summary lines, verbatim:

```
tests/test_forge_gt_max_modes.py: 23 passed in 395.68s (0:06:35)
tests/test_forge_gt_ending.py:    14 passed in 456.22s (0:07:36)
tests/test_forge_gt_frontend.py:  41 passed in 399.17s (0:06:39)
tests/test_forge_gt_gearing.py:   12 passed in 153.29s (0:02:33)
```

**int16: int14, the difficulty ladder and the ending, merged and connected**
(`claude/fgt-int16`: `claude/fgt-int14` (`dc1179f9`), then
`claude/fgt-max-modes` (`24b3c3db`), then `claude/fgt-ending` (`521eec48`),
all three from `578075d3`; final ROM `cf521a19…`, silent ROM `889cca40…`). The
merges: two conflicts, both "keep both" — the paper cuts (sections in
order: int14, max modes, ending) and `forge_gt.inc`'s save block
(`SV_CHAMP` 71 beside `SV_LEVEL` 52; spare 67..70). menu.asm, state.toml,
design.md, HANDOFF, the feature register and the generated data merged
clean. The save bytes: 52 `SV_LEVEL`, 66 `SV_FINAL`, 71 `SV_CHAMP`, each
garage record's byte 5 `SVC_LEVEL` — no two alike, every one inside
`fgsv_sum` (SV_CREDITS 4 to SV_SIZE 72). The ending's `firework` (effect 37)
moved the rivals' effects to 38..43: the race code names them (`SFX::`,
`FGT_RIV_PACK = N_SOUND_EFFECTS - 1` asserted), max modes uses none, and
the one hard-coded user, `test_forge_gt_pause_menu.py`'s `range(37, 43)`,
now reads the ids from the export. Connected: `fgen_level` reads the
ladder's `US_LEVEL` (set at the race's arm and again by `res_apply` before
`fgen_win_far`), so the card, the mark (level + 1) and the fireworks are
the level the GRAND FINAL was raced at; the `US_ENDLV` hook stays.
`test_a_grand_final_won_at_max_3x_through_the_ladder_pays_and_plays_the_ending`
(OPTIONS, hook off): MAX 3X's prize paid (500,000 → 542,000 CR), card MAX
3X, SV_CHAMP 5, HOME's mark; then MAX 2X won, the mark kept, MAX 3X's
fireworks 36.5 / 46 against MAX 2X's 30.7 / 37 (mean / most in OAM).
**The unlock** (the owner's change, added in int16): NORMAL and HARD always
open; MAX nX opens with the GRAND FINAL won on the level below — per
career, read from the CHAMPION mark (top open level = max(1, SV_CHAMP),
held at MAX 9X; `fgt_level_top_far`), so no new save byte. OPTIONS steps
through open levels only; the level read is held to the top; a career
loaded above it is held down in work RAM (`fgt_level_clamp_far`, from
`fgsv_read`); a DEBUG session has all eleven open. The ending's card says
"MAX UNLOCKED!" .. "MAX 9X UNLOCKED!" (gold, row 20) when the win opened a
level (`EN_UNL`). Tests in `tests/test_forge_gt_ending.py` (four new, the
ladder test updated); max modes' `set_level` opens the level it sets.
Screenshot `<resume>/int16_shots/ending_card_max_unlocked.png`.
Gates on the final tree: `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc`
(ROM0 1,458 B free, 1,068 on the profiling build; FARCODE 20,270 B free;
43,744 B of code identical), `cleanroom`, `width-check` (0 findings), `tick-check`,
`time-check`, `map-check` (0 NEW). Screenshots `<resume>/int16_shots/`:
OPTIONS at MAX 3X, the card at MAX 3X through the ladder, HOME with the
CHAMPION mark.

The one full suite pass (every `tests/test_forge_gt_*.py` and
`tests/test_fgt_*.py`; at most four processes of mine, race_rules with one
other, rom0 / capture-silent / engine-audio in a copy of the tree, a Mesen
home each). It ran on the merged and connected ROM; the owner's unlock
change arrived during it, so the modules it touches (and every quick
ROM-driven one) were run again on the final ROM — below. The first rom0
run (3 red) is not counted: a plant left in the copy's title.asm by a run
stopped at the restart (paper cuts). Summary lines, verbatim:

```
(on the merged ROM ee19ac92…, before the unlock)
test_forge_gt_split: 12 passed in 1050.64s (0:17:30)
test_forge_gt_lines: 1 failed, 24 passed in 3154.03s (0:52:34)
test_forge_gt_ending: 8 passed in 326.22s (0:05:26)
test_forge_gt_pause_menu: 8 passed in 699.28s (0:11:39)
test_forge_gt_max_modes: 20 passed in 363.98s (0:06:03)
test_forge_gt_dirt: 5 passed in 44.06s
test_forge_gt_gearing: 1 failed, 11 passed in 147.93s (0:02:27)
test_forge_gt_intro: 19 passed in 144.93s (0:02:24)
test_forge_gt_rom0: 21 passed in 45.95s
test_fgt_capture_silent: 4 passed in 8.43s
test_forge_gt_engine_audio: 1 failed, 48 passed in 1821.38s (0:30:21)
test_forge_gt_frontend: 41 passed in 409.05s (0:06:49)
test_forge_gt_race_view: 26 passed in 503.88s (0:08:23)
test_forge_gt_region: 11 passed in 600.58s (0:10:00)
test_forge_gt_tuning: 22 passed in 506.50s (0:08:26)
test_forge_gt_tuning_shop: 14 passed in 166.45s (0:02:46)
test_forge_gt_audio: 7 passed in 187.11s (0:03:07)
test_fgt_tools: 1 failed, 20 passed in 357.43s (0:05:57)
test_fgt_cars_convert: 16 passed in 4.52s
test_fgt_show_convert: 60 passed in 9.73s
test_fgt_sky_convert: 30 passed in 4.45s
test_fgt_tracks: 44 passed in 24.02s
test_fgt_ui_convert: 20 passed in 2.83s
test_forge_gt_race_rules: 22 passed in 1306.84s (0:21:46)
test_forge_gt_laptimes: 12 passed in 956.95s (0:15:56)
test_forge_gt_round4: 3 failed, 45 passed in 12229.20s (3:23:49)
```

Fixed and re-run (only the failures):

```
engine_audio::test_every_music_channel_plays_the_same_notes (torn tick mended):
                                         4 passed in 1451.60s (0:24:11)
(after the unlock, on the final ROM cf521a19…)
test_forge_gt_ending:                    12 passed in 341.65s (0:05:41)
test_forge_gt_max_modes:                 20 passed in 333.64s (0:05:33)
test_forge_gt_frontend:                  41 passed in 377.78s (0:06:17)
test_forge_gt_rom0:                      21 passed in 31.80s
test_fgt_capture_silent:                 4 passed in 7.09s
test_forge_gt_laptimes:                  12 passed in 902.85s (0:15:02)
test_forge_gt_intro:                     19 passed in 137.72s (0:02:17)
test_forge_gt_tuning_shop:               14 passed in 149.15s (0:02:29)
test_forge_gt_dirt:                      5 passed in 41.15s
test_forge_gt_pause_menu:                8 passed in 607.90s (0:10:07)
test_forge_gt_race_view:                 26 passed in 479.45s (0:07:59)
test_forge_gt_tuning:                    22 passed in 482.42s (0:08:02)
test_forge_gt_audio:                     7 passed in 180.85s (0:03:00)
```

Left red, accepted (not fixed, the brief's list): `let_by[11-4]` (int14's
NORMAL GRAND FINAL field), the PINE RIDGE class overlap (1.8 %),
and round 4's three cut-margin reds — `lantern_step[sparra+2]`
(493 / 496, int10's numbers, accepted since int10),
`sunset_bays_wide_straights[harbour-gate]` (257 / 253) and
`int14_walled[gc-flat-right]` (294 / 286): int6's 15-tick CUT_MARGIN, no
off-tarmac line beats the clean one. Left red, not accepted and not fixed:
`test_each_stock_car_laps_as_it_did_before_int9` — red since int12 (the
same six GRAND CIRCUIT cells on int12's and int13's laps file): its
"before" laps are a pre-int9-gearing ROM's on int10's floor, and int12's
and int14's GRAND CIRCUIT floors moved the stock laps 2-5 %. The remedy is
int10's: re-measure the before-laps on a build of the current floor without
the gearing — a build that no longer exists (the gearing is under every
change since int9). (int17: re-scoped instead — compared on the same floor
only, by each key's floor hash; green on the three unmoved circuits.)

**int14: the corner sweep; GRAND CIRCUIT walled; NORMAL GRAND FINAL's field**
(`claude/fgt-int14`, from the int13 audit-2's branch `578075d3`; ROM and
silent ROM md5s in the last commit message). The record:
`docs/audit/forge_gt-phase2-balance.md` §7 "int14". What changed in the
game: GRAND CIRCUIT walled right behind the kerb at five more complexes
(both sides: the Esses 2-4, the Infield right to the Clubhouse 11-14, the
Lake and Back Stretch 15-16; inside: Paddock Bend 0, Flat Right 5) — every
one a grass line quicker than the best clean line in a converged probe
entered on the straight before at the advised speed; 252 floor tiles, the
lines byte-identical, no engine byte. The walls moved GRAND CIRCUIT's solo
laps (all 54 re-measured). NORMAL GRAND FINAL: cars 1..4 the one field of
six the let-by test passed, the pole car NOVALUX S t2 STORM (60.80) —
rule 1 first: the window's 60.00 pole car held the ceiling car 2nd on the
walled floor — KEPT, RULE_EXCEPTIONS (the reach car wins as the ceiling
car does). Course-record seed STO 3685. Tests: the engine-note test hears
the whole ladder (launches), the rescue test checks the step-back rule,
the shove note; round 4's walled-corner test.

**int13: HARD GRAND FINAL and STREET CUP 3, the fields**
(`claude/fgt-int13`, from int12 `bc0a14b4`; ROM and silent ROM md5s in the
last commit message). The record: `docs/audit/forge_gt-phase2-balance.md`
§7 "int13". What changed in the game: three fields, nothing else (no lap,
line, rival-AI, wall or car-stat byte). HARD GRAND FINAL is KEPT by hand:
the pole car the int7 leader's NOVALUX S t2 with STORM (60.80, over its
window — `RULE_EXCEPTIONS`), cars 3 and 4 0.2–0.7 % behind it, cars 1 and 2
the designer's; the best car at its ceiling now wins with `late` (5.20 s),
`late3` and `sweep` (both with the field not home), the stock car (`sweep`)
4th. The designer's varied tail field cannot: raced, `late3` sat behind its
60.00 pole car and was 2nd. NORMAL STREET CUP 3 is the designer's (stock
2nd, ceiling wins); HARD STREET CUP 3 keeps int11's field because the
designer's lost (the plausible BISON V8 2nd by 0.42) — `KEPT_BY_RACE`, which
keeps the tail rules. Course-record seeds unmoved.

**int12: GRAND CIRCUIT's patches and hairpins; the split's mirror test**
(`claude/fgt-int12`, from int11 `25f19d8b`; ROM and silent ROM md5s in the
last commit message). The record: `docs/audit/forge_gt-phase2-balance.md`
§7 "int12". What changed in the game: GRAND CIRCUIT's surface patches are
gone (383 grass cells beside the hairpins' exits that drove as road; no
rival line, lane or race tick used them, the player's lines did) — grass
drives as grass; the East Hairpin is walled right behind its kerb on its
inside (its inside grass cut paid by 2 ticks), the West Hairpin on both
sides (its cut was wide onto the exit's outside grass, also by 2); 212
floor tiles; the lines byte-identical. GRAND CIRCUIT's 54 solo laps
re-measured (the scripted `sweep`/`brake` drivers lost 1–3 s a lap to the
grass they used to drive as road); the GRAND FINAL's NORMAL field
re-designed and its HARD (KEPT) leader given a slower driver (DEMON for
MANIAC, int10's LEADER_CHANGES way), the course-record seed following;
STREET CUP 3's fields kept (its targets hold). Tools: the patch-tile rule
reads the converter's `PATCH_FIRST` (`TILES_USED` counts the patches, so
the old rule marked none); `fgt_drive.Track.drawn`; round 4's hairpin
tests; the split's mirror pairs compared where neither run rides a wall.

**int11: the int10 audit-1 remediation** (`claude/fgt-int11`, from the
audit's branch `0a240dad`; ROM and silent ROM md5s in the last commit
message). The record: `docs/audit/forge_gt-phase2-balance.md` §7 "int11"
(every probe's numbers, the paint survey, what stays red). What changed in
the game: SUNSET BAY's Harbour Gate walled right behind its kerb on its
inside, 180 texels either side (the floor's 256 tiles: both sides would be
277) — the inside grass cut is a wall contact now, best clean 253 against
the quickest grass line 255; NEON HARBOR's pavement (the one-cell painted
strip between the road's edge and the walls, surface 6, which the kernel
drove as road and which paid 8–15 ticks a corner) is WALL — given grass's
surface it still paid; as wall every line there is clean or a wall slide.
No tile, pixel or rival line moved for it; wall physics and the rival AI
untouched. PINE RIDGE's S (9–10) converged clean 230 against grass 231: no
change. Tests: `Runs._drive` reads the floor under the car (paint); the
Harbour Gate search widened; the crawl reading needs a car ahead (dirt
counted again); the pole start counts only contacts a rival makes; the
nailed start's plain premise is "not already clear"; the engine note runs
steered on the tarmac; manual gears launch from STREET CUP 1's grid over
the whole 420 ticks; code 6's drive test uses GRAND CIRCUIT's pit apron.

**int10: the integration and the final balance pass** (`claude/fgt-int10`,
from int9 split `b62cc6a0`; int8 pause, int9 width/dirt and int9 gearing
merged; ROM `767747fe…`, silent `ff3be05f…`; ROM0 1,517 B free, FARCODE
24,932 B free). The record: `docs/audit/forge_gt-phase2-balance.md` §7
"int10" (every conflict and how it was kept both ways; step 2's five
fixes; every field, its laps and gaps; every target row). What changed in
the game: SUNSET BAY's Shell Corner walled right behind its kerb, 200
texels either side (int9's inside grass cut is gone; the quickest held
line is a wall slide, 201 against a best clean 220); RED MESA's Narrows has
its chevrons on the dirt again (`chevron_d`, surface dirt) and the dirt is
darker and greyer; the beach umbrellas' shade stays in its tile (the floor
252 tiles); `lnb` is 23 words (the split and the dirt); the stats claim
16,640 B. The balance: all 300 solo laps re-measured on the merged build
(`solo_laps.json`, `tuning_laps.json`), every field re-designed by int8's
rules (`field_design.py --design --write`), every target row raced: NORMAL
ceiling wins 12/12, stock 2nd 12/12, NEON's reach cars 2nd; HARD's plausible
build wins 12/12, the purse 2nd/3rd/3rd in the first three, the stock car
off the podium but on PRO TROPHY 1 (3rd, int7's KEPT field) and WORLD GP 2
(won: the phase-2 exception). Leaders: int7's, but HARD ROOKIE CUP 1 / 2 (a
slower driver in the same car: the career rule) and HARD STREET CUP 1 (the
window's pick). int9wd's "broken" in-game shots were a teleport artefact
(the floor streams round the camera); every view was re-shot by driving
(`<resume>/int10_shots/`). Scripted drivers: a fixed 15-texel pass offset.
Tests: see §7 "int10" for the suite and what is red.

**int9: NEON HARBOR's Warehouse split** (`claude/fgt-int9-neon-split`, from
int8 `b771743d`; ROM md5s in the last commit message). The owner's "Y splits
and merges ... Definitely 1 in the neon harbor tracks". The top straight
forks round a walled warehouse block into two mirror-image branches (80
texels either side of the centre line, R 600 kinks, stations 358–420,
waypoints 120–139) and joins again before the Dog-Leg. What changed and how
each system copes: `docs/fgt/design.md` §1.2 "NEON HARBOR's Warehouse
split"; the measurements: `docs/audit/forge_gt-phase2-balance.md` §7
"int9". The waypoints stay down the island and carry the branches' offset
(the path record's flags byte); the race's reach box widens across the road
only; rescue and the drive home use the car's branch; rivals INSIDE (cars
4, 5) take the right branch, MIDDLE / WIDE the left (`fgtl_br`), no change
of line across the island (`fgtl_xok`). Branch probe from one state: PICO
13 586 / 587 ticks, MERIDIAN GT 448 / 449, AEGIR LM 396 / 398. Every NEON
target row raced as int8 had it; 0 rival-rival contacts; frame scans PAL
281 / 276 of 312. Fields and solo laps NOT re-measured or re-designed (a
balance pass follows). Scripted drivers steer through `play.aim` (the
branch the car is on). Tests: `tests/test_forge_gt_split.py`.

**int8: SAKURA RING's Lantern Step; varied fields with a long tail**
(`claude/fgt-int8-sakura2-fields`, from int7 `01889074`; ROM and silent
ROM md5s in the last commit message). The record:
`docs/audit/forge_gt-phase2-balance.md` §7 "int8" (and §2's note on the
owner's wall decision). **SAKURA RING** has a second chicane on the front
straight opposite the bus-stop (control points 1..4, stations 517–562):
a step into the infield, 320 texels of straight, a step back out (the
bus-stop's depth, sides and R 60 corners), chevrons on its approach and its
short straight; the start line moves to the straight after it (lap 9,294
texels, 194 waypoints, 580 stations). Both chicanes are walled right
behind the kerb on both sides, 120 texels either side (the bus-stop's wall
moved from 6 texels out). The owner on walls: "No change needed to hitting
the wall behavior." — the shortcut rule is now: no cut over grass, sand or
run-off beats the best clean line; a wall slide is accepted and reported
(`Runs._drive` counts wall ticks apart; `no_shortcut`, `wall_slide_gain`).
Lantern Step: a braking zone (the best line that never brakes 46–52 ticks
slower), wall-slide gain 1–3 ticks; the bus-stop's 25 ticks (0.42 s). Lines
re-baked from the build's floor, every line 8.3+ texels from off-tarmac and
9.1+ from a wall through the new chicane; 40 SAKURA solo laps re-measured
(+3.4–4.3 s a lap). **The fields**: the owner's "are they all the same
car?" — partly yes (ROOKIE CUP 1 and 2 were stock PICO 13s and SPARRA RSs
differing by driver: phase 2's PASSABLE rule allowed nothing else), and
every field piled cars 4 and 1 within 0.1–0.6 s a lap. `field_design.py`
now keeps each leader and searches the four behind it together: five
different (model, tune) pairs, three tunes and three models, in pace order
2.0 % a lap and 1.0 s over the race apart at least, the gaps growing; the
grid in pace order where designed passes did not happen (SAKURA RING,
ROOKIE CUP 2, STREET CUP 1). Kept as int7 (`KEPT`, targets first): NORMAL
ROOKIE CUP 1 and WORLD GP 2, HARD PRO TROPHY 1 and GRAND FINAL. One leader
changed (HARD PRO TROPHY 2: AEGIR LM tune 0, HOTSHOT → VETERAN; its old lap
left the window on the new floor). Whole races (one each): NORMAL ceiling
wins 12/12, stock car 2nd 12/12, no NEON reach win; HARD plausible wins
12/12, purse 2nd/2nd/4th. Parked tails 2.9–12.8 s between neighbours on
the ten re-designed NORMAL fields. Course-record seed SAKURA RING DEM
0'38"21. ROM `b3742193…`, silent `be85758c…`; ROM0 2,365 B free. **Still red:**
round 4's `test_hard_is_not_won_with_the_starting_purse[2]` — HARD ROOKIE
CUP 3's purse is 4th (it does not win; it should make the podium): on the
new SAKURA RING it cannot pass a rival with its own top speed, and a field
slow enough on the straights for it puts the stock car on the podium too —
the owner's call (the record, §7 "int8"). Targeted tests: fgt_tools 21
passed; race_rules 22 passed (PRO TROPHY 2's grid-order red gone); round4
shortcut + event-2/7 cases 6 passed, 1 failed (the purse); laptimes 11
passed, 1 failed then fixed in the test (6 passed on re-run); lines tarmac 2
passed. Gates clean.

**int9: SUNSET BAY's wide straights, RED MESA's dirt**
(`claude/fgt-int9-width-dirt`, from int7 `01889074`; ROM `88b685ba…`,
silent `e938e718…`; ROM0 2,182 B free, FARCODE 26,181 B free). The record:
`docs/audit/forge_gt-phase2-balance.md` §7 "int9". SUNSET BAY's five long
straights are 68 wide, 48 again 160 texels before each bend (`track_defs`
`widths`); RED MESA's dry wash (the Narrows' braking zone, the chicane, the
straight after it, the Dry Wash bend) is dirt, surface 7: the circuit, not
run-off — its own grip table (GRIPD), 3/4 pull, 13/16 brakes, a 10° held
drift; the rivals' lines baked with it and paced on dirt by their tyres'
own scale (CF_AISPDD, the dirt cells in `lnb`). Floors 236 / 236 tiles.
Solo laps re-measured (SUNSET BAY unchanged within 0.16 s; RED MESA
+0.55..+1.88 s); three GRIP levels on RED MESA now 0.57–1.47 s a lap (int7
0.25–0.53). Fields NOT re-designed: `test_every_field_is_the_designers_own`
(STREET CUP 2, WORLD GP 1) and the HARD pole windows of PRO TROPHY 1 and
WORLD GP 1 (by 0.01–0.02 s) are red until the field pass. Races: stock 2nd
on all four; ceiling wins ROOKIE CUP 1, STREET CUP 2, WORLD GP 1 (late);
PRO TROPHY 1's ceiling row is 2nd +0.28 — the scripted driver's pass offset
grows with the road's width, not the game (§7). **Open:** Shell Corner's
inside grass cut (211 against a best clean 217, the same on int7; a strict
xfail) needs the owner's call; `field_sweep.pad_for`'s pass offset on a
narrowing road.

**int6: the int5 audit-1's remediation** (`claude/fgt-int6`, from
`c959fde9`; ROM `b11fbadb…`, silent `42bfb0f5…`; ROM0 2,462 B free, ROM asset space 15,972 B below FARCODE, unchanged). The record:
`docs/audit/forge_gt-phase2-balance.md` §7 "int6". **D1 closed:** RED
MESA's Narrows chicane is walled right behind its kerb on both sides from
200 texels before it to 200 after (`track_defs.py` pockets, strip
"kerb"); the audit's 175-tick cut (AEGIR LM at its ceiling) is pinned on
the wall, the best clean line is 199, nothing off the tarmac beats it
(AEGIR LM, NOVALUX S and BISON V8 at their ceilings); the lines re-bake
byte-identical; RED MESA's 36 rule-bearing solo laps identical, so
STREET CUP 2 and WORLD GP 1 keep their fields. New test
`test_red_mesas_narrows_cannot_be_cut`. **D9 closed:** the shortcut
probe runs every line from one state (work RAM written back before each
run) and counts a wall hit (EV_WALL) as off the tarmac. **D3 NOT
closed:** from one state SAKURA RING's best clean line through the
bus-stop is 457 ticks and a braked line over the strip onto the wall 440
(0.28 s); moving the wall to the kerb was tried and made a held
wall-slide quicker (438 vs 452) — reverted, SAKURA's floor is int5's;
it needs the owner's call on what a wall costs. The record's "on the
tarmac" wording is corrected; `test_sakuras_bus_stop_cannot_be_cut_or_
run_wide` asserts the owner's whole rule and is RED. **D2 partly:**
`field_design.py`'s flat-out pair rule (PAIR_TOP 1.02 where both cars
are flat out on 80 % of the stations) and its check; HARD ROOKIE CUP 3
re-designed with it (passes 2 a race, every target kept); NORMAL PRO
TROPHY 2 re-designed and raced but the MERIDIAN GT at its ceiling came
2nd (0.10 s, stuck beside a pole car 0.5 % slower at top speed), so
int5's field is kept and the race_rules grid-order red stays. Fields
that break the rule, kept: NORMAL and HARD STREET CUP 2, NORMAL PRO
TROPHY 2 (`test_fgt_tools.py PAIR_RULE_PENDING`). **D4–D7** (the lines
constructions): the grind [5] placements widened (passes, [1] too); the contact hold asks CF_FOL only while the car ahead is inside fgtl_seek's window (passes); the let-by [11-4] reads "quicker" on the asker's line as the kernel does — the ask is genuine, but one lift of 543 ticks still trips the 8 s bound (red, real); the swap crawl of 93 ticks has no let-by lift in it (red, real, limit 90 kept). Targeted tests only (by instruction): fgt_tools 20 passed; laptimes 12 passed; race_rules 1 failed, 21 passed (PRO TROPHY 2 grid order, the same laps as int5); round4 — the RED MESA test passed, the SAKURA bus-stop test RED (D3), PRO TROPHY 2 HARD mid-grid start, the purse on ROOKIE CUP 3, RED MESA's mid-grid start and nailed start 5 passed; lines — on the tarmac, grind [5] and [1], contact hold passed, swap crawl and let-by [11-4] red (real). Gates clean (rom0 on both ROMs, cleanroom, width, tick, time, map).

**int5: SAKURA RING's lines** (`claude/fgt-int4-sakura-lines`, from int4
`5602f974`; ROM `5824a5b0…`, silent `1580cdcb…`; ROM0 2,462 B free). The
lines baker took the floor's tile count from the committed
`tracks_report.json`, stale for SAKURA RING since phase 2's single-circuit
re-renders (198 of 211 tiles): the start boxes read as grass, the lines
jinked off them and the bake put a phantom slow corner on the start line,
so every SAKURA rival braked to ~20 % of its speed there every lap. The
baker now reads the build's own `fgt_track<t>_meta.inc`; the report is
refreshed (only SAKURA's entry was stale). The bus-stop lines are
identical between the two bakes, road only at ±6 texels, braking to 2.0
texels a tick; the rivals' 1.5–4.5 s a lap is 85–90 % the start/finish
straight. ROOKIE CUP 3 and PRO TROPHY 2 (NORMAL and HARD) re-designed by
`field_design.py`, rules unchanged, raced once each: every rule target
kept; PRO TROPHY 2's rule exception gone; HARD ROOKIE CUP 3 has no
rival-on-rival pass (rival AI unchanged). Record:
`docs/audit/forge_gt-phase2-balance.md` §7 "int5". Course-record seed
SAKURA RING DEM 0'33"80. Targeted tests only (by instruction): fgt_tools
19 passed; laptimes 12 passed; round4 PRO TROPHY 2 HARD mid-grid start, the
purse on ROOKIE CUP 3, the bus-stop test: 3 passed; lines 21 passed, 4
failed. **Still red:** (1) race_rules
`test_every_field_is_on_the_grid_in_its_measured_pace_order` on PRO TROPHY 2
— car 3 held behind car 4 for its first flying lap (the record §7 "int5":
on the true SAKURA RING the pairs meant to pass share their top speed);
(2) the let-by `[11-4]` — real rival behaviour: rival 3 asked rival 4 to let
it by at 0.4 % quicker on their own lines (63.93 MIDDLE, 64.20 INSIDE) but
1.6 % on the asker's line (63.93 against 64.97), which is the kernel's own
test (fgtl_meas); one of its three lifts ran 543 ticks (the test allows
480); (3) the reversed-pace swap `test_a_rival_held_up_by_a_slower_one_gets_by`
— every pass the test asks for made, no contact, but one crawl of 93 ticks
(limit 90) by the slowest car; (4) the contact hold — rival 4 shows no
CF_FOL through the hold on STREET CUP 3 (undiagnosed: kernel or
construction); (5) the meeting-lines grind `[5]` — 2 of 4 placements made
(the construction's setup timed out on two; the two made had 0 contacts).
The swap construction (`tests/fgt_lines_cases.py swap`) now builds the
reversed grid explicitly (phase 2's fields are not in pace order); the
give-up retry passes on the re-designed ROOKIE CUP 3.

**The int4 integration** (`claude/fgt-int4`: phase 2 + lap times +
rom0-relief's remediation; ROM `cedb77ef…`, the capture-only silent ROM
`3f79adaa…`; ROM0 2,462 B free (margin 512), FARCODE 26,256 B free, ROM
asset space 15,972 B below FARCODE). Conflicts: `forge_gt.inc`'s save-version
note (version 4, phase 2's wording of 3 beneath it) and this file. The
course-record seeds follow phase 2's rivals (`rec_seeds.py --show`, a build
step): SUNSET BAY MAN 0'39"90, PINE RIDGE STA 0'52"33, NEON HARBOR DEM
0'58"90, RED MESA VET 0'35"41, SAKURA RING MAN 0'33"71, GRAND CIRCUIT MAN
0'59"33 — each 1 % over the quickest designed rival lap and 1.2–3.7 s
over the quickest measured player lap (`solo_laps.json`). Gates clean
(width, tick, time, cleanroom, map, register, rail-registered, rom0 on both
ROMs). One full pass of the forge_gt modules, one a process, four at a
time (rom0's plants and engine-audio's control builds each in a copy of
the tree): 484 passed, 14 failed; 7 fixed in the tests and re-run green, 7 still red. Fixed: the
engine-audio A/B comparisons (per load segment, aligned by each build's
loader ready; the notes' label read once the bytecode pointer has settled
— a torn two-page read), the grid test (phase 2's designed pace order, not
the grid's), two literal copies of SPORT EXHAUST's old promise, the rom0
asset-window test's stale "~30 KB left", and the lines test's floor (it
read the stale `tracks_report.json`). **Still red, all from phase 2 (the
same failures on the phase-2-only ROM `ddb6510f…`), not changed here
because they need a re-bake, a field re-design or the rival AI:**
SAKURA RING's lines jink at stations 6, 8 and 560 (0.156–0.219 texel a
texel; `test_every_line_and_lane_is_on_the_tarmac_with_a_margin`) — they
were baked with the start line and grid boxes counted as grass
(`tracks_report.json` stale at 198 tiles of 211: `dx_paper_cuts_int4.md`),
and baked on the true floor every SAKURA rival is 3.6–4.6 s a lap quicker
(lines_model), so the fix is a re-bake AND a re-design of ROOKIE CUP 3 and
PRO TROPHY 2; the lines module's audit-2 constructions on the GRAND
FINAL's field / GRAND CIRCUIT (meeting-lines placements [5], the contact
hold, the reversed-pace swap, the let-by [11-4]: a 0.4 %-quicker rival
asked, the give-up retry), built for pace-ordered fields; and round 4's
PRO TROPHY 2 HARD mid-grid start (one rival-rival contact tick, 22 s in).

**Phase 2, balance** (`claude/fgt-phase2`, from int3 `938c733a`; ROM
`ddb6510f…`; the record `docs/audit/forge_gt-phase2-balance.md`, paper cuts
`docs/fgt/dx_paper_cuts_phase2.md`). The rival-AI remediation-4 was
cancelled: the rivals are int3's. SAKURA RING's bus-stop is 126 texels deep
with 56° sides, walled at its kerbs on both sides (the owner's decision):
every line that holds the throttle through it — cut, wall-scrape, wide —
is at least 32 ticks slower than the best braked run. Rivals are held
to their cars' ceilings. The catalogue's parts each raise a stat their kind
promises from any state (A2-2), the TURBO KIT has its own line (A2-7), and
the class overlap holds on the best of the bracket with 2 % (A2-1;
`tools/fgt/tuning_laps.json`, three circuits). All 24 fields are
`tools/fgt/field_design.py --design [--hard] --write`'s, from the rivals'
exact laps and the player's measured solo laps (`tools/fgt/solo_laps.json`)
of the builds `tools/fgt/builds.py` makes, with each race's start cost. In
whole races (one each): NORMAL — the class car at its ceiling wins all
twelve, the stock car with the careful driver is 2nd on all twelve, rivals
pass each other 1–3 times a race, no reach car wins on NEON HARBOR, two-part
cars win narrowly where they win (by 1.1–2.5 s) except where the two parts
are the ceiling car less a level (WORLD GP 2, GRAND FINAL) or the next car
of the class (PRO TROPHY 1: 5.1 s); HARD — the earnings model's build wins
all twelve, the purse is 2nd/2nd/3rd on the first three, the GRAND FINAL
won by the AEGIR LM at its ceiling. `test_hard_is_won_with_upgrades` is a
real assertion. Frame scans (SAKURA RING only, per the owner): NTSC 234/262,
PAL 285/312, none dropped. Not run, by instruction: the full suites (one
integration pass is owed), the rest of the before table, late10.

**Lap times** (`claude/fgt-laptimes`, ROM `bf3b1aa2…`; ROM0 2,467 B free,
FARCODE 6,512 B): `tests/test_forge_gt_laptimes.py` 12 passed (each run on
its own, one emulator at a time), eight fault plants red and restored
byte-exact; frontend's save-related selection (`-k "save or battery or
career or drivers or format or option or erase or debug or garage or
only_car"`, 20 tests) and `test_forge_gt_rom0.py` green; gates clean (width,
tick, time, cleanroom, map, register, rail-registered, rom0). Whole-race
scans: the int3 worsts unchanged (WORLD GP 1 PAL 280, GRAND FINAL pack NTSC
228), RED MESA 225 / 266, no frame dropped (design.md §5 "Lap times").
**Not run on this branch:** the rest of frontend, race_rules (its whole-race
`check_race` reads the battery at the new size), round4, race_view, region,
lines, tuning, tuning_shop, audio, engine_audio, cars/sky/ui/show/tracks,
intro, fgt_tools — the orchestrator holds one full suite pass for the final
integration.

**The int3 integration** (`claude/fgt-int3`: rom0-relief + race2 + tuning +
engine-audio + capture-silent; ROM `38809967…`, the capture-only silent ROM
`b1e94cc0…`; ROM0 2,509 B free). Gates clean (width, tick, time, cleanroom,
map, register, rail-registered, rom0). The modules one a process: all green
but two known items — tuning's strict xfail `test_hard_is_won_with_upgrades`
now XPASSes (race2 + tuning together: the five-part SPARRA RS wins HARD
ROOKIE CUP 1 by 0.92 s; phase 2's field redesign owns it), and four
engine-audio A/B music comparisons, red on a song-load handshake that
straddles a frame differently on the merged code (the shipping build the
earlier one; no command ever waited behind the engine's: paper cuts
`dx_paper_cuts_int3.md`). Frame scans (19 runs, both consoles, none
dropped): worst NTSC 228 / 262 (GRAND FINAL, pack), PAL 280 / 312 (WORLD GP
1, sweep); PINE RIDGE's merge stress worst 271 / 312. The boot now writes
`US_ENG_WAIT` (it was read from the first frame before any race armed it).

On the baked-lines rollout's build after audit-1's remediation (branch
`claude/fgt-baked-lines`; the last commit message has the md5 and the
counts; the records: `docs/audit/forge_gt-lines-impl.md`, audit-1
`docs/audit/forge_gt-lines-audit-1.md`, the remediation
`docs/audit/forge_gt-lines-remediation-1.md`):

- Every rival on every circuit FOLLOWS a baked line (design §1.2): placed
  every tick exactly where the ROM's bytes say (`test_rivals_drive_exactly_
  where_their_lines_are`, six circuits); every line and lane on the floor's
  tarmac with every surface patch counted as grass (`test_every_line_and_
  lane_is_on_the_tarmac_with_a_margin`); off the grid on its lane and onto
  its line one car at a time without touching (`test_the_field_leaves_the_
  grid_…`, contact read from the kernel's own contact hold, CF_HIT); a
  shoved rival eases back on an S-curve and keeps its speed, and one put as
  far off its line as a push can leave it (40 texels) rejoins without a
  jump; a rival level with another where their lines meet drops behind it;
  passes on another line with no contact, `US_PASSN` counting only passes
  that got by; a held-up rival never crawls; PAL / NTSC tick-for-tick
  identical. In 48 whole races (twelve events, two drivers, both consoles):
  0 rival-rival contact ticks, no rescue; rivals off the road only where the
  player pushed them.
- The fields: the stock car with the sweep's driver 2nd on all twelve, the leader 0.3–1.3 s ahead; a better scripted driver wins six (incl. the GRAND FINAL on GRAND CIRCUIT); the pack driver on the podium in all twelve; every grid in its parked pace order (0.6 s a lap apart or more, within 0.07 s of `lines_model`), no rival eased; the fields reproducible (`field_design.py --design --keep-leaders`, held by `test_every_field_is_the_designers_own`).
- Frame cost (remediated build): 48 whole races scanned frame by frame (twelve events × two drivers × NTSC/PAL, through the run home): worst NTSC 240 of 262 (91.6 %), PAL 289 of 312 (92.6 %), none dropped; the start with the player driving into the merging field (B + LEFT from the green, PINE RIDGE, PAL) 293 of 312 (93.9 %) — the dearest frame found; the rollout's setup frame 106 / 122 and rescue probe 173 / 210. The rivals 30–32 lines a tick on average (the old AI 50); the dearest race tick 105 lines NTSC at the start's merges, 85 mid-race (the "183" the rollout recorded was a stale profiling stamp, audit-1 A1-10).
- The suites, one module a process: 312 passed, 0 failed — frontend 31, race_view 26, tuning 22, race_rules 22, audio 7, region 11, lines 10, fgt_tools 13, cars 16, sky 30, ui 20, show 60, tracks 44; every new or changed test fault-planted (impl record §7, remediation record §2 — two remediation plants stay green, explained there).
- Gates: `make width-check tick-check time-check cleanroom map-check register
  rail-registered` clean; `make microzero racer` md5s unchanged
  (`008b1904…`, `c6021c66…`).
- ROM: 4 MB LoROM kept (the owner's approval to go to the next size was not needed: the lines fit with no repacking); 75,012 B free in linkable windows; the lines are 40,482 B in two claims.

**Not verified:**

- **`make gates`** (the kit's whole suite) on any commit after `c9785fd9`.
- **Feel.** Nobody has judged by hand: the rivals on their lines, the start
  maneuver, passes, a shove and its rejoin, whether the leaders' margins
  (seconds or less: §4 of the impl record) read well.

## 4. Open items, in order

**int23's open items**:
0. **The owner's play-test of the int23 ROM** (`<resume>/builds/superforge_gt_int23_2b3a59a0.sfc`):
   spin or stop on STREET CUP 2 / PRO TROPHY 1 with the field behind (no
   hitch, on either console); stop dead in front of a rival on SUNSET BAY's
   WIDE (it pulls out round you from rest — a sharp, short swerve). Then an
   independent audit-2 of this branch (the Audit Protocol).
1. **PAL's dearest frames are not the way round's.** The PAL spin races'
   dearest frames are mostly the start's two-tick frames (STREET CUP 2 frame
   33: 291 of 312 on int22, 289 on int23; the laptimes race 290; the 95 %
   line 296) — not a rival meeting the player (ROOKIE CUP 1's 285, the one
   search frame among them). A PAL frame running two ticks has ~20 lines of
   headroom there; anything new that runs at the green on both ticks wants a
   PAL frame read.
2. **A pushed rival on the run-off (N-3):** a rival pushed by the player's
   car (the push's FGT_LN_ROOM, 28 texels from the centre) can be on the
   run-off while it rejoins — RED MESA 40 %: 7 ticks, rival 4, after the
   pad-driven car stopped dead on its bumper. Race physics, not the way
   round; the owner's call if a push should keep a car on the road.
3. The off-road rescue's stale far tiles (int21 audit-1 A1-2): the owner's
   choice — unchanged. int22's open items 2..3 (HARD NEON HARBOR's reach
   cars, WORLD GP 2's stock margin) stand.
4. **Not done:** the full suite (the brief's list only); `make gates` as one
   target (each gate by name).

**int22's open items**:
0. **The owner's play-test of the int22 ROM** (`<resume>/builds/superforge_gt_int22_394a8cd6.sfc`):
   stop the car on ROOKIE CUP 1 (anywhere, any line) and watch the field go
   round; NORMAL WORLD GP 2's new leader (ACE) and its pass 3-over-4 with
   the stock car racing; HARD NEON HARBOR's new rubber band. Then an
   independent audit-2 of this branch (the Audit Protocol).
1. **A stopped car with a rival 18 texels straight behind it** whose own
   side of the road is too narrow for the way round (SUNSET BAY's straight
   at 30 % round, the car moved 4..12 texels toward WIDE's side after it
   stopped): the rival is too near to cross behind it (the boxes would
   meet on any swerve that does not back up) and waits; the rest of the
   field goes round both. It needs a car that cannot reverse to be in the
   one place no swerve clears; the lateral sweep's only other failure was a
   car moved INTO a rival already swerving round it. And on PINE RIDGE 25 %
   (driven there, off the test) two rivals passing it touched it for one
   tick each: the way round is FGT_LN_SEP from the car at ITS station, and
   the line curves between there and the passer (FGT_LN_RMARG's 4 texels
   are added only for a rolling car). Options: (a) accept; (b) a reverse-out
   for a rival at rest behind a stopped player (new physics: the owner's
   call); (c) let such a rival swerve with a box's contact allowed at
   walking pace; (d) a texel or two of margin for a car at rest too (every
   stopped case to re-race).
2. **HARD NEON HARBOR: the quickest one/two-part reach cars win** STREET CUP
   1 (the GLACIER X4 + 2, late: the leader 11 s behind after two laps) and
   PRO TROPHY 3 (the NOVALUX S + 2, by 4.2 s), with the new row and with none
   — the HARD fields there are slower than the reach builds (not the rubber
   band). The owner's NEON rule is NORMAL's ("no car a new career has with
   one or two parts may win there", met on NORMAL); whether it holds on HARD
   too is the owner's call (a HARD field re-design if so).
3. **NORMAL WORLD GP 2's stock-car margin** is 0.43 s (ACE, the quickest
   driver the leader rule allows): the rubber band eases a leader ahead of
   the player, so a sturdier margin needs a milder band's first rows on
   NORMAL (the balance targets stand) or the rule that keeps a leader's car
   and tune relaxed.
4. **Left red, accepted:** `test_fgt_tools`' PINE RIDGE lap table (int18's, unchanged). The two lines reds int21 left (`only_a_quicker…[e11-…-4laps]`, `a_rival_held_up_by_a_slower_one_gets_by`) PASS on their restored fixture (the GRAND FINAL's int14 field on the first visit's floor); the GRAND FINAL's own field leaves no genuinely quicker rival stuck.
5. **Not done:** `make gates` as one target (each gate by name, §3
   "int22"); the full suite (the brief's list only) — in particular
   `test_forge_gt_laptimes` (PINE RIDGE's and PINE RIDGE REVISIT's seeded
   course records follow the two leaders' new drivers: SMO 4065 ticks, ACE
   3128), round 4 beyond its settings and easing tests, frontend, ending.

**int21's open items**:
0. **The owner's play-test of the int21 ROM** (`<resume>/builds/superforge_gt_int21_3756dc2d.sfc`):
   HARD WORLD GP 1's new field (the stock car 4th), NORMAL WORLD GP 2's
   varied field, the orbit's streaming. `claude/fgt-title-theme` is still
   apart. Then an independent audit of the branch.
1. **The off-road rescue leaves stale far tiles for 6..20 frames** (§3
   "int21" 6: every off-road rescue measured, not one in eight; up to 211
   tiles at the horizon, under the fog's strongest band). The map's
   catch-up is held to the rescue frames' budget (the hold and the ease are
   audit-2 N2's and audit-3 A2's: those are the game's dearest frames), so
   the streamer cannot fill a jump of 8..22 tiles quickly. Options: (a)
   re-seed the window in forced blank on a rescue (`fgtf_upload_seed`, ~150
   lines: a one- or two-frame black blink — the owner's look); (b) drop the
   ease for the late-frame rule (measured: 14 frames at worst instead of 20;
   the dearest rescue frame 256 of 262 NTSC (252) and 303 of 312 PAL (302),
   none dropped but with less margin than the audits asked); (c) accept.
2. **The reversed GRAND FINAL's stuck pair** (only the swap's deal makes
   it): a MIDDLE car that catches an INSIDE car in a braking zone can pass
   only on WIDE round the outside and gives up for no gain, again and
   again; the real field's designed passes happen. A kernel that measured a
   pass's gain on the passing line (not the asker's) would follow to the
   straight instead — a rival-AI change, the owner's call.
3. **NORMAL ROOKIE CUP 1 and HARD PRO TROPHY 1 still do not string out**
   (int7's KEPT fields; the record §7 "int21" 3 says why each).
4. **Two passing tests red on their restored floor** (the GRAND FINAL's
   field on GRAND CIRCUIT's first visit — the revisits' field, designed for
   the reversed layout): the let-by test `[e11-…-4laps]` (rival 2 lifted
   715 ticks for rival 1; the 8 s bound — int12/int14's `[11-4]` red with
   their fields), and `test_a_rival_held_up_by_a_slower_one_gets_by` (rivals
   1 and 4 touch for 15 ticks running level on WIDE and INSIDE where the two
   lines meet, ~station 512, 42 s in: a contact the kernel's level-car case
   does not cover). Kernel unchanged (the brief: no rival-AI change but a
   real bug's); both constructions deal the field's paces in reverse.
5. **Not done:** `make gates` as one target was not run (each gate was, by
   name, §3 "int21").

**orbit's open items**:
0. **The owner's look** at the orbit (`<resume>/builds/superforge_gt_orbit_fd3e2ef8.sfc`,
   `<resume>/orbit_shots/`): its speed (one turn in ~5 s, `geometry.ORBIT_*`),
   the cull box (112 texels: a rival pops out at ~170 texels from the camera),
   and the trimmed HUD (the minimap goes too).
1. **The forced all-two-tick hold streams behind** on some circuits (a stale
   corner tile on a few checks; NTSC and natural PAL clean). If it should
   hold in that stress too, the cheapest lever is a slower window centre in
   the hold (STREAM_AHEAD eased toward the pivot as the orbit starts, the far
   clip falling under the fog) — not the streamer's pace.
2. **Not run here:** the suites beyond the brief's list (frontend, stopped, region, tools, round 4, lines, the long shortcut tests).


**camera d's open items**:
0. **The owner's play-test of camera d** (`<resume>/builds/superforge_gt_camd_015caf27.sfc`),
   with the sheets in `<resume>/camd_shots/`. Things only eyes can settle:
   the fog's strength per circuit (one json number a theme), its colour
   (below), and the clouds and moons now in the near layer.
1. **The fog's colour is not the brief's** "K × each theme's horizon
   colour": that overshot the sky on every bright theme (SUNSET BAY's far
   grass lime-yellow against a gold sky), so the add is what takes the
   ground to the sky's horizon colour. `grad<t>.json` `"fog": {"colour"}`
   puts any theme back to the prototype's look; NEON HARBOR already has its
   own colour.
2. **The sky lost its far parallax layer.** Under a 72-line band the old
   far layer (lines 24..47) sits under the HUD, so the clouds and moons
   are painted into the near layer behind the scenery and turn with it.
   A two-speed sky again would need the clouds in a strip above the
   tallest scenery (about 6 lines on most themes) or the HUD made opaque.
3. **A rescue off the road can show far tiles stale for a few frames**
   (17 tiles at the horizon for 5 frames once in eight off-road rescues on
   ROOKIE CUP 1; int20 0 with the same pads): the window's centre jumps
   with the heading the rescue sets. The map's FGT_STREAM_HOLD wait is the
   same on both cameras. Under the fog's strongest band; not changed.
4. **The orbit (next sprint) moves the window centre around a 160-texel
   circle** as the camera turns; at the prototype's 1.1° a tick that is
   ~3.4 texels a tick — inside the streamer's pace, not yet measured on
   this build.
5. **Not run here:** `test_forge_gt_region` (its start-frame probe asserts
   under 95 %, 249 of 262; the launch frame in the scans was 234 and 236 on
   STREET CUP 2 and WORLD GP 1 NTSC, so it should hold), round 4,
   `test_forge_gt_lines`, the long shortcut tests and the row shards.

**int20's open items**:
0. **The owner's play-test of the merged ROM** (`<resume>/builds/superforge_gt_int20_b61e2ffd.sfc`):
   the revisits' items below and the SPARRA RS's two frame sets together.
   `claude/fgt-title-theme` is not in it (the owner reviews it apart).
1. **FastROM has room for three revisit worlds, not four.** RED MESA's
   (WORLD GP 1) is in a slow lane again (289 PAL lines slow against 290
   fast, the revisits' scans). Eight windows are empty, all in FastROM (U0
   121..124 and 126, L0 188..190): a fourth fast run of eight would need a
   claim moved out of a fast lane (the cars' 45 could only go to a slow lane
   if the slow lanes had 45 free; they have 8 B).
2. **The slow lanes are full.** The next scalar claim that grows lands in
   FastROM (as `fgt_proj_k`, the font and nine palettes did), changing read
   timing where it is read per frame; design.md §3.1 says why that matters.
3. **Two frontend tests failed once beside two other emulator processes**
   ("scene 1 never arrived": the START-during-the-title-song test and the
   tune shop without a car, the CPU reading wild banks in the second's
   capture) and passed alone, in order after the uninitialised walk, and in
   the whole module re-run. Not reproduced; worth a watch in the next
   integration's runs.

**revisits' open items**:
0. **The owner's play-test of the six revisits** (`<resume>/builds/superforge_gt_revisits_89aa62a0.sfc`):
   the narrowed SUNSET BAY, the two dirt layouts, the two new bus-stops, the
   reversed GRAND FINAL. Then an independent audit of the branch.
1. **PINE RIDGE's logging road is mild** (+0.1 s a lap for the player): the
   straights either side of Timber Drop only. Options: (a) put Timber Drop's
   arc on dirt too and free ~25 floor tiles elsewhere (no snowfield saves 6,
   unkerbed dirt 3; the cabins and the rarest scenery tiles are the rest);
   (b) narrow the Ladder esses instead (needs a per-range width in
   `trackgeom`); (c) accept.
2. **RED MESA's second wash and SUNSET BAY's narrowing barely slow a
   scripted lap** (+0.00 .. 0.03 s): their challenge is off the line. The
   owner's eyes decide whether that is "more challenging".
3. **HARD's stock car on the podium on three revisits:** PRO TROPHY 1 3rd
   and WORLD GP 2 1st are the owner's int11 exceptions; WORLD GP 1 2nd is
   new: HARD's pole window and int8's tail rules (SPACE, TAIL_GAP) leave
   room for only two rivals under the stock car's sweep lap, and raced, car
   3 at -1.6 % a lap still finished 0.55 s behind it. Options: (a) a
   quicker pole car (the plausible build won by 3.98 s, so the window could
   move ~0.4 s a lap quicker); (b) relax TAIL_GAP for this event; (c)
   accept. `REVISIT_ROW_EXCEPTIONS` records it (xfail with the reason).
4. **WORLD GP 2 with the pack driver: 296 of 312 PAL lines** on one
   two-tick frame (none dropped; its world is in FastROM). Not compared with
   int19's WORLD GP 2 (same circuit, other layout) on the same driver.
   (int20: compared — int19 295, int20 295, on the same frame of the race,
   before the logging road; §3 "int20".)
5. **The reversed Flat Right's CUT_MARGIN**: a line run wide off the exit
   past the wall's end ties the best clean line, 301 (the binding rule
   holds: no line off is quicker; int14's accepted gc-flat-right shape).
   Walling its exit further would close it (tiles: 219 of 256 used). Its probe stopped at its cap,
   not converged (420 runs: best clean 301, quickest off 301).
6. **SAKURA RING's second stop has no clean probe line**: every line of the
   probe's aim-ahead family touches a wall there; the `brake` driver is the
   clean reference (504 in the probe, against the quickest line off, 620),
   and the shortcut test races it too (`sweep_runs(drivers=...)`).
7. **The rival kernel's passing tests now race the reversed GRAND CIRCUIT**
   (they name event 11, the GRAND FINAL, which moved to layout 11), and
   three fail there (`test_forge_gt_lines`: 3 failed, 22 passed):
   `let_by[11-4]` (int14's accepted red, now 3 giving up on 5 eight times
   while 5 let it by three times), `a_rival_held_up_by_a_slower_one_gets_by`
   (in the swap grid rival 3, 64.78 s alone, ends behind rival 5, 66.23 s)
   and `passes_are_made_on_another_line_without_touching` (the slow-pole
   race: passer 4 went home uncounted and was 6.39 stations clear of 5 when
   its pass ended — likely because the kernel decides "by" when it starts
   home and the test reads the lead when it is home, with 5 crawling at 3.5
   texels a tick; not traced).
   The kernel is unchanged (the brief: no rival AI changes). The walls do
   not squeeze the lines: the three lines' spread, station by station, is
   the same on both layouts (840 stations; the same median; 736 against 737
   stations at the widest spread band). Not attributed beyond that (the
   reversed corners' gains, where on the lap the passes come). Options:
   (a) give these tests their subject back — the GRAND FINAL's field on the first visit's GRAND
   CIRCUIT (a track override in `lines_watch`/`fgt_lines_cases`) — and add
   a revisit check of its own; (b) find where on the reversed lap rival 3
   gives up on 5 (`lines_watch`'s abort list) before changing any data; (c)
   the owner watches the GRAND FINAL's pack and decides.
8. **Tests keyed by an event number whose layout moved.** Fixed in this
   sprint where they are in its run list: `test_forge_gt_split` (PRO TROPHY
   3 now reads its own floor, layout 8), the round-4 shortcut tests (the
   Narrows, GRAND CIRCUIT's hairpins and int14's walled corners, the
   MERIDIAN GT's Lantern Step) put the car on the first-visit event of the
   floor they were measured on (STREET CUP 2 / 3, ROOKIE CUP 3), and
   `test_fgt_tools`' rule exceptions. Not run here and worth a look in the
   audit: round 4's grid/HARD tests parametrized on events 8, 9 and 11,
   `test_forge_gt_max_modes` (event 8), `test_forge_gt_lines`'
   `[9-5]` (passed).

**exhirom's open items**:
0. **The owner should confirm the 6 MB image boots on their FXPak Pro.**
   - **Firmware:** take the current one (1.11.x). ExHiROM (mapper 2) is in
     every firmware the changelog covers; no release names it as new.
   - **File:** 6,291,456 B.
   - **Header at `$40FFC0`, with a copy at `$FFC0`:** title
     `SUPERFORGE GT`; `$40FFD5` = `$35` (ExHiROM, FastROM); `$40FFD6` =
     `$02` (ROM + RAM + battery); `$40FFD7` = `$0D` (8 MB, the declared
     round-up of 6 MB); `$40FFD8` = `$01` (2 KB of battery RAM).
   - **Battery RAM:** at `$A0:6000`. The `.srm` keeps its layout, so int18
     saves load.
   - **What to check:** the title and the intro appear; a race runs; a
     career saved, the console power-cycled, the career is still there.
   - **If it does not boot:** report what the FXPak shows. Its log names the
     mapper it chose.
1. **The worlds are in fast ROM** (design.md §3.1 "Speed"). If the
   variants sprint wants exact audio-phase equality in races, the worlds
   would have to become per-circuit claims that fit slow lanes. That
   changes `fgt_stream`, `fgt_floor` and `fgtr_surface`.

**int17's open items**:
0. The stock-lap check compares three circuits of six; re-measuring the
   "before" laps on the current floors needs a build without the gearing
   (none exists), so GRAND CIRCUIT, NEON HARBOR and SUNSET BAY stay skipped
   unless the owner wants all six.
1. The MAX climb is new play: nobody has judged by hand how a fresh climb
   per level feels on the money (prizes x (1 - p) from ROOKIE CUP 1 again).

**int16's open items**:
0. (int17: done — re-scoped on the floor hash.) `test_each_stock_car_laps_as_it_did_before_int9`.
1. The unlock rule reads the CHAMPION mark, so a career that won the final
   at MAX 9X has every level; a career whose mark was raised by the US_ENDLV
   test hook (tests only) opens levels it never raced. Nothing in the game
   writes the hook.
2. int14's items below stand (the cuts, `let_by[11-4]`, the NORMAL GRAND
   FINAL reach car, the PINE RIDGE overlap) — accepted, not hunted.

**int14's open items** (`docs/audit/forge_gt-phase2-balance.md` §7 "int14"):
0. **SUNSET BAY's beach esses (control points 5-6) are cut**: converged,
   flat out over v6's inside grass 294 (40 off ticks) against the best
   clean line 309 (the MERIDIAN GT at its ceiling, PRO TROPHY 1). Not
   walled (time): SUNSET BAY's floor is at its 256 tiles — an inside
   pocket at 6 may cost none (GRAND CIRCUIT's did not); then re-measure
   SUNSET BAY's laps and re-race ROOKIE CUP 1 and PRO TROPHY 1's rows.
1. **The rest of the sweep**: SUNSET BAY's other corners (the Lighthouse
   hook, 220 runs and not converged, has a grass line 3 ticks ahead of the
   best clean one so far: 316 against 319), PINE RIDGE's (but the S-bend), RED MESA's (but the
   Narrows) and SAKURA RING's two arcs are not probed: `complexes.py` has
   every window, `queue.txt` the order.
2. **`let_by[11-4]` red with the shipped GRAND FINAL field**: no let-by
   over 4.7 s and no pass given up twice running, but car 3 (64.77 alone)
   is behind car 5 (65.92) at the flag. The field that passed it (pole car
   DEMON, 60.00) held the ceiling car 2nd on the walled floor; rule 1
   first. The swap's outcome is not in lines_model (six fields raced:
   the record).
3. **NORMAL GRAND FINAL's reach car wins by as much as the ceiling car**
   (the field not home): the two lap within 0.04 s of each other on the
   walled floor, so no pole car separates them (RULE_EXCEPTIONS).
4. The Flat Right's CUT_MARGIN (int6's stricter rule; the owner's holds):
   a line 26 ticks wide on the exit's outside grass is 8 ticks over the
   best clean line, not 15 (`test_the_corners_int14_walled_cannot_be_cut[gc-flat-right]`
   red, as Harbour Gate's).
5. int13's items 0 (HARD GRAND FINAL's stock car with `late`) — now 4th
   on the walled floor, 2.08 s off 3rd — and 3 (the 0.55 s margin) are
   closed; its item 1 (HARD GRAND FINAL's bunched tail) stands.

**int13's open items** (`docs/audit/forge_gt-phase2-balance.md` §7 "int13"):
0. **HARD GRAND FINAL's stock car with `late` is 2nd** (2.65 s behind the
   pole car; with `sweep`, the target row, 4th). The pole car at 60.80 is
   over the window (the stock car's `late` lap 60.83 less LEAD_MIN) so that
   `sweep` and `late3` get by it; a field that also kept the stock car's
   `late` off the podium needs three cars quicker than its race pace yet
   passable by `sweep` — int7's field was that and `late` was 3rd in it.
   The owner's call: accept, or decide which driver "the stock car" means
   on HARD.
1. **HARD GRAND FINAL breaks TAIL_GAP** (cars 3 and 4 0.2–0.7 % behind the
   pole car): the tail and the targets cannot all hold there (the record's
   arithmetic); KEPT says why.
2. int12's items 1 and 2 (STREET CUP 3's fields, HARD GRAND FINAL with
   `late`) are done; int12's item 4 (`let_by[11-4]`, the NORMAL GRAND FINAL
   field, untouched here) reads the same, rival 4 527 ticks at 181.9 s:
   the swap case races NORMAL's field, which int13 did not change.
3. Seen in int12's rows, not in int13's scope: NORMAL GRAND FINAL's ceiling
   car wins by 0.55 s with `late` (CEIL_WIN asks 1.5).

**int12's open items** (`docs/audit/forge_gt-phase2-balance.md` §7 "int12"):
0. **The owner's look at GRAND CIRCUIT's hairpins**: the East walled
   behind its inside kerb, the West behind both kerbs (its outside sand
   run-off is stands behind the wall now): `<resume>/int12_shots/`.
   The surface patches are gone (rollout item 4 below: decided — no rival
   needed them; grass drives as grass).
1. **STREET CUP 3's fields are int11's, the designer's are not** (the
   brief re-designs only where a target breaks; STREET CUP 3's all hold:
   NORMAL stock 2nd, ceiling wins, HARD plausible wins, stock 4th), so
   `test_every_field_is_the_designers_own` names STREET CUP 3 NORMAL and
   HARD. Either re-design them (`field_design.py --design --only 5 --write`
   and `--hard`) and re-race the four rows, or accept.
2. **HARD GRAND FINAL's plausible build wins with `sweep`, not with
   `late`** (its quickest solo driver now: 58.88 against 59.88): `late`
   loses 2–3 s a lap passing three cars at 59.7–60.1. Round 4's
   `test_hard_is_won_with_upgrades[11]` races the solo-quickest driver.
   A slower car 3 or 4 in the KEPT field, or the varied tail field with
   the stock car's "off the podium" re-checked, would settle it; the
   record has the numbers.
3. **The East Hairpin's CUT_MARGIN** (int6's stricter rule; the owner's
   binding rule holds): the converged probe's quickest grass line, wide on
   the exit's outside for 15 ticks, is 254 against the best clean 244 —
   10 over, not 15. Not in the test's grid (it would read red, as Harbour
   Gate does; int11 item 3 asks the owner the same question).
4. **`test_only_a_quicker_rival_asks_to_be_let_by_…[11-4]`** reads red on
   the re-designed GRAND FINAL NORMAL field: rival 4 lifted 527 ticks at
   181.9 s (the test allows 480). Rival AI untouched; the field changed.
   Not re-derived.
5. int11's items 0 (the mirror test), 1 and 2 are done.

**int11's open items** (`docs/audit/forge_gt-phase2-balance.md` §7 "int11"):
0. **NEON HARBOR's walls at the road's edge (the pavement made wall) — the
   owner's look.** It closes every pavement cut. The Dog-Leg stays a
   braking zone (flat out 626 against a clean braked 563; the test's braked
   grid is finer, its old best had run over the pavement). Left red: the
   split's single mirror runs that ride the walls differ by 4–17 ticks
   between the branches (each branch's BEST still matches the other's
   within 3: neither is a shortcut) — compare mirror pairs only where both
   are wall-free, or accept. NEON solo laps moved ≤ 0.08 s; both NEON
   target rows re-raced and hold.
1. **GRAND CIRCUIT's East Hairpin (6–7): a grass cut beats the best clean
   line found, 240 against 244** (AEGIR LM ceiling, 25 ticks on the inside
   grass; found by int11's survey, not in its scope). The West Hairpin ties
   (224 = 224). Wall the East Hairpin's inside behind its kerb as Harbour
   Gate (46 tiles spare), add a test, re-measure GRAND CIRCUIT's laps.
2. **GRAND CIRCUIT's surface patches (383 cells, tile ids 203–209) are
   invisible**: drawn as grass, driven as road, and `lines_bake.floor_map`'s
   `mp >= TILES_USED` (210) marks none of them as grass. Decide (item 4
   below) and, if kept, make the probes and the bake count them.
3. Harbour Gate's CUT_MARGIN red: no grass line beats the clean one (253 /
   255), but a line wide on the exit's outside grass (31 ticks) is 4 ticks
   over it, not 15. Holding int6's margin needs both sides walled the whole
   way (277 tiles: free tiles elsewhere on SUNSET BAY first) — or the owner
   accepts the binding rule alone.
4. Every corner of every circuit wants the converged probe
   (`<resume>/int11_tools/probe2.py`), not only the suspected ones.
5. Carried, accepted by the owner: the PINE RIDGE class overlap (1.8 %), the
   HARD stock-car exceptions (PRO TROPHY 1, WORLD GP 2), ROOKIE CUP 1's int7
   field, the Lantern Step's wall slides (its "braking zone" assertion red).
6. The engine-note test: steered on the tarmac the steps heard (≥ 8 frames)
   span 15..22 — narrower than the 12..21 the build without the gearing
   gives on the same run (and both under the 14 asked): reported, not
   loosened. The pitch range heard is wider (977..3632 against 977..3412).
   The owner's ears decide.

(Round 4's race side, remediated: `docs/audit/forge_gt-round4-race-remediation-1.md`,
`…-remediation-2.md` and `…-remediation-3.md` — the rivals' passing when
genuinely held up, no retry loops, only genuinely quicker cars asking to be
let by, the player's car seen by the rivals, no let-by just in front of it,
and (remediation-3) the player's car tracked on the lap and passed by the
let-by's rule, never run into; the dearest PAL frame 295 → 282 — an
independent audit of remediation-3 first. The field balance (NEON HARBOR's leaders
against the wall-riding drivers now in `field_sweep.py`'s bracket, HARD's
last events, NORMAL STREET CUP 3's pack driver) is DEFERRED to the owner's
tuning-model redesign (per-car stat ceilings, per-class part lists), which
redesigns every field. Then the owner's play-test of the rocket start's
size and squeal and of rivals letting each other by. The items below are
the rollout's.)

0. **An independent audit of the baked-lines rollout** (this branch): the
   record is `docs/audit/forge_gt-lines-impl.md`; what to check is its §8.
1. **The owner's play-test** of the rivals (lines, start, passes, rejoins,
   the fields' margins).
2. **The fields' margins**: the leader's lead (0.3–1.3 s, aimed at 1.5–3) against "a better driver can win" (six of twelve now) is the owner's trade (impl record §4); deterministic but brittle — re-run the twelve-event round after any kernel or field change.
3. **A5-3 (deferred):** a held d-pad flat out runs wide instead of scrubbing.
4. **The surface patch** — DONE at int12: removed (no rival line, lane or race tick
   used it; the player's lines did). Was (`art/fgt/tracks/surface_patches.py`, GRAND CIRCUIT):
   no rival needs it any more (every line is checked with it counted as
   grass); it still makes those grass cells drive as road for the player —
   keep or drop is a feel decision for the owner.
5. **`make gates`** on the head commit.
6. Smaller, recorded (design §8): no slipstream; manual gears bare; initials
   A–Z; one copy of
   each career; the showroom car small; the sprite sliver limit in packs; the
   badge trails by up to two seconds when cars are level.
7. Owner's open choices: PyYAML; the smoother title/menu song alternates.
8. Lap times (`claude/fgt-laptimes`): an independent audit; the full suite
   on the integration; the owner's look at the RESULTS board and the seeded
   records (HARD's leaders' pace: far quicker than a stock car laps). No way
   to reset the course records (design.md §8): build one only if asked. After
   phase 2 re-balances the fields the seeds change by themselves at the next
   build; an existing battery keeps the records it has (they are only seeded
   into a block that fails its check).

## 5. How to work on it without losing an afternoon

- A whole race on the emulator takes about as long as it does to play. Run
  suites one module a process in parallel, and sweeps `--frozen DIR` (a copy
  of `build/forge_gt.sfc`, `build/assets/fgt` as `assets/`, and
  `build/fgt/symbol_map.json`) so the tree can change underneath.
- Every test module runs `make forge_gt` when it starts: do not edit a build
  input while any test process in that tree still has modules to start.
  (int21) Run parallel modules in separate tree copies (and a Mesen home
  each, `SF_MESEN_HOME`): a module that rebuilds the tree's ROM (a variant
  build such as `test_forge_gt_engine_audio`'s FGT_ENGINE_NOPITCH freeze,
  or any rebuild after an edit) swaps the image under every other process
  in that tree. The image is renamed into place (never half-written), and a
  `fgt_drive.Session` on an image other than the one its module built fails
  at once naming both md5s — that, not "scene 1 never arrived", is what a
  shared tree now looks like.
- `make forge_gt FGT_DEFS=…` needs `touch game/forge_gt/main.asm` first.
- `pytest a.py b.py` with a mistyped name collects 0 items and exits 0.
- Never `pkill -f` / `pgrep -f` — or `ps | grep "[x]name" | xargs kill` — in a
  command line that contains the name anywhere else: it kills its own shell
  (three times this session, the last one while writing this).
- Race state has no spare direct page: new race variables go in work RAM
  (`state.toml`, no `@dp`) and are read with `a:`. The car block is
  `FGT_CAR_FIELDS` (68 since round 4's race remediation-2) fields of six
  words; `tools/fgt/play.py FIELDS` names them by position, so a Python
  reader only reads a ROM built with the same list.
- The save block's layout is `forge_gt.inc` `SV_*` (72 bytes since format
  4); byte 53 is the last race's place (`SV_LAST`, round 4: the next grid's
  slot), 54..65 the best lap on each circuit (`SV_PB`); (int16) 52 the
  difficulty level (`SV_LEVEL`), 66 the final drives (`SV_FINAL`), 71 the
  CHAMPION mark (`SV_CHAMP`); (int17) 67 the MAX run (`SV_MRUN`); bytes
  68..70 are still spare, and each garage
  record's byte 5 is the level the car was bought at (`SVC_LEVEL`). The
  checksum covers bytes 4..71. The course records are
  `CR_*`, a block of their own (int26: `LR_*`, a table a level; every
  battery claim pinned with `at`, design.md §3 "Lap times and records").
  Test code reads `SV_SIZE` from `forge_gt.inc`, never `64`.
- A balance sweep is only as good as its driver: one that cannot overtake
  finishes last in a field it is 8 % quicker than; one that passes on the
  wrong side of the road, or cuts bends, takes to the grass. When the AI's
  driving changes, change the sweep driver's to match. Print the pack
  (`--trace 60`) before believing a finishing place, and use `--laps` (every
  car's flying laps) to design against, not places.
- The code bank ROM0 (`$80`) is nearly full by design: `make rom0-check`
  fails under 512 B free. Cold code (a scene's setup, a page of the menu that
  runs in its own loop) goes to the far bank FARCODE (`$FE`) by its segment
  directive, entered with `jsl` and calling back through `jsr x / rtl`
  thunks, DB kept 0 — design.md §3 "Two code banks"; the gate holds the
  rules. A `jsr` written into far code links silently and lands in the
  wrong bank: run `make rom0-check` after touching any of it. The gate
  decodes the image's opcodes (macros and the TAD objects too, which is why
  those objects are assembled with `-g`); its blind spots are in design.md.
- Original game only: `make cleanroom` is a name tripwire over committed text;
  no retail names in the tree.
- Commit messages end with the attribution line(s) the session's system
  reminder gives (round 3: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`).

## 6. New tracks, phase 1 — the airport slice (branch `claude/fgt-nt-engine`, from `claude/fgt-newtracks` at `8cf228b8`)

The sprint's spec is `docs/fgt/newtracks_spec.md`; this is the engine and
tools lane of its phase 1, with the airport art lane's checkpoints merged
(`claude/fgt-nt-airport-art`, C0..C3). Layout 6 is **RUNWAY 27**, a circuit of
its own; layouts 7..10 are still the revisits. Nothing is pushed.

**What changed, by file.**

- **Eleven circuits.** `FGT_N_CIRCUITS` 11 (a sky and a name each) apart from
  `FGT_N_FIRST` 6 (the battery's best-lap words). `fgt_lparam_tab` (main.asm,
  far data, 8 B a layout: circuit, reach, flags, physics, plain tile) from
  `tracks_convert.py layout_params` → `pack.py`; read by `fgtk_arm_far` (the
  sky) and `fgtr_lparam` (the race's arm). A third sky CHR window
  (`fgt_sky_chr2`, themes 8..11): the audio export's region `e` (window 189)
  was claimed and never filled — its claim and its `regions()` row are gone.
  `fgt_track_song` is built from `FGT_LAYOUT<t>_SONGC` (RUNWAY 27 plays NEON
  HARBOR's). The MUSIC TEST's pieces are the six SONGS, unchanged.
- **Reach and strict gates** (design.md §3.3): `US_WPREACH` / `US_WPOCT` /
  `US_SEEKN` / `US_SEEKR` / `US_LOSTMAX` / `US_LOSTWARN` in low RAM replace
  the waypoint rule's immediates; OFF COURSE is HUD patch 17 (the sheet's
  ninth cell row); a strict layout's box is an octagon.
- **Cones** (design.md §3.4): `engine/features/fgt_floor/fgt_cones.asm`,
  `SURF_CONE` 9 / `SURF_CNEAR` 10, `tools/fgt/cone_check.py`,
  `tools/fgt/cone_cost.py` + `make forge_gt_coneprof`.
- **The battery** (`fgt_save.asm`): the per-level record block's version is
  `$80 | FGT_NEW_MASK` (the layouts 6..10 that are new circuits, from
  `track_defs.WIRED`); an older block ('L' version 1, or `$80 |` a smaller
  mask) is migrated at power-on — those layouts' records take this build's
  seeds at all eleven levels, everything else is kept; the old one-table
  block gives a new circuit's layout nothing. A career's revisit-bests
  block's magic low byte is `$80 | mask` ('P' before): read under an older
  one, the new circuits' bests are cleared, word 5 (layout 11) never. No
  career block changes. **Phase 2 only flips `WIRED`**: the mask grows and a
  phase-1 battery is migrated again for 7..10 alone.
- **PRO TROPHY 1** is five laps on RUNWAY 27; both fields are the designer's
  own from 20 solo laps measured there.

**Budgets, measured on the delivered ROM** (see the commit message for its md5).

| | int29 | now |
|---|---|---|
| ROM0 free (normal / FGT_PROFILE; margin 512) | 1,176 / 786 | 1,177 / 787 (157 B of new code; the 158 B of two unused name tables given back) |
| FARCODE free | 11,688 | 10,249 |
| ROM free: the allocator's total / the largest one claim that still fits | 60,472 / 27.6 KB | 48,078 / 15.3 KB (12,394 gone: the skies' small claims for eleven themes 11,370, the HUD sheet's ninth row 1,024; the third sky window is the audio export's unused one, net nothing) |
| Rival lines: cell blob / station blob | 29,113 / 34,249 | 31,937 of 32,768 / 37,732 of 65,536 |
| Race scene's work RAM (allocator) | 6,537 | 6,705 (168 B: reach and gates 16, cones 152); direct page 255 of 256, as before |

- **The cell blob in phase 2:** four bytes a station. Layouts 0..5 take
  17,072, RUNWAY 27 2,824 (706 stations), layout 11 2,940; the four phase-2
  laps (10,412 / 10,449 / 9,425 / 8,225 texels: 652 + 654 + 590 + 516
  stations) take 9,648: **32,484 of 32,768, 284 B to spare** — about 1,100
  texels of lap between the four. The bake fails loudly past it.
- **The cones' tick** (`cone_cost.py`, master clocks; a line is 1,364):
  a layout with no cones 160 (0.12 line: the call and one test); RUNWAY 27
  with nothing listed, queued or near 348 (0.26 line, about 54 cycles); with
  the list in use 940 (0.69 line: one entry looked at, the queue staged); on
  or beside a cone 3,612 at the median and 5,824 at the most (2.6 / 4.3
  lines: the two side cells read); a knock 7,728 / 9,740 (5.7 / 7.1 lines).
  Medians of 3,000 driven ticks; the "few dozen cycles" holds for the common
  tick only — a car running along a cone wall pays the last two every tick
  (a PAL two-tick frame: one of the two ticks reads the side points when the
  car is under 3.25 texels a tick).
- **Frames** (`frame_scan.py 6`, the whole race and the run home):
  the pack driver (`--noline`), 0 dropped in each. NTSC, NORMAL: worst 237
  of 262 lines (90.5 %) to the flag, 177 after it. PAL (`SF_REGION=pal`),
  NORMAL: 270 of 312 (86.5 %), 245 after. PAL, HARD: 288 of 312 (92.3 %),
  266 after. The dearest frames are the start's, the pack together on the
  runway (PAL's all two-tick frames). The pack driver keeps to the centre
  line and knocks few cones: a knock is 5.7 to 7.1 lines more in its tick
  (above), so a PAL two-tick frame with a knock in each tick is bounded by
  288 + 14.3 = 302.3 of 312 — a sum of two measurements, not a frame that
  was seen. The MAX 9X whole race (`test_forge_gt_max_modes.py`
  `a_whole_race_at_max_9x…`, NTSC, the pure-pursuit driver, which does knock
  cones): worst 244 of 262 (93.1 %), none dropped, all five rivals home.
- **Races** (`field_sweep.py 6`): NORMAL, the stock MERIDIAN GT (sweep): 2nd in
  271.1 s, 2.25 s behind the leader; at its ceiling (late): 1st in 238.8 s,
  by 3.68 s. HARD: the plausible build (late) 1st in 252.8 s; the stock car
  (sweep) 3rd (the rule wants it off the podium: rival 4 sat behind rival 1
  all race — phase 2's balance pass). Parked (`--parked 5`), all five rivals
  run the five laps at their designed laps, NTSC and PAL (below).

**Tests.** `tests/test_fgt_newtracks.py` (29 tests, 11 to 16 min, one emulator):
what each reads is in its docstring. Its four cone tests (the knock, the
stands-again cycle, the careless drive's map-against-list invariant, the
eight crossings) also pass with `SF_REGION=pal` (two ticks in every fifth
frame: the VBlank's two pokes are not re-staged until written). Changed to tell the new truth about
layout 6: `test_fgt_revisits.py` (SUNSET BAY's revisit's four tests gone;
the layouts' and battery tests rewritten), `test_fgt_tracks.py`,
`test_fgt_tools.py`, `test_fgt_records.py`, `test_forge_gt_laptimes.py`,
`test_forge_gt_audio.py`, `test_forge_gt_engine_audio.py`,
`test_forge_gt_musictest.py`, `test_fgt_sky_convert.py`,
`test_forge_gt_lines.py`, `test_forge_gt_max_modes.py`. The shared floor
check (`fgt_drive.assert_floor_matches_world`) counts a cell on the cones'
list as the layout's plain tile (`fgt_drive.knocked_cones`): without it any
whole race on RUNWAY 27 whose driver touches a cone fails that check.
Tests that go with the old revisits in phase 2
are marked `old revisit`.

**Open, in the order I would take them.**

1. **The streamer's stale tiles after a far rescue** (§4's known defect,
   measured worse here: `docs/fgt/dx_paper_cuts_newtracks.md`). RUNWAY 27
   has no walls, so a strict-gate rescue can fetch a car from far away and
   leave wrong tiles in the window until they scroll out. Phase 2's
   forced-blank reseed (the fish-out) should serve every far rescue.
2. **Cone-clipping inside the reach** (design.md §3.3 "a known gap"): needs
   the play pass, or a line-optimising scripted driver.
3. **RUNWAY 27's balance was designed against centre-line drivers.** A human
   uses the corridor: expect quicker laps than `solo_laps.json` holds.
4. **Red on the base and still red** (none caused here): `test_fgt_tools`
   `the_lap_table…` (§4's known one); `test_fgt_exhirom`
   `a_bank_tiled_run_stays_in_one_lane` and `test_forge_gt_rom0`
   `the_asset_windows_keep_out_of_the_linkers…` — both add 256 KB to the
   game's claims and expect it to fit; on `8cf228b8` the largest claim that
   fits is 27.6 KB (the allocator asked directly, the base tree unpacked
   beside this one), so both were red before this branch. They want
   rewriting against a small fixture game, not this one's full map.
5. **`test_forge_gt_lines.py`'s three shards, `test_forge_gt_round4.py`, the
   rubber-band, stopped, split and race-rules modules were not run** on this
   branch (hours; phase 3's technical pass).

### 6.2 New tracks, phase 2 — the other four circuits, the profiles, the water (same branch)

The game is **eleven circuits and one reverse** now: layouts 6..10 are RUNWAY
27, ICE MIRROR, MAPLE KNOT, GREYWALL DAM and SEVEN ARCHES (events PRO TROPHY
1, WORLD GP 2, PRO TROPHY 3, WORLD GP 1, PRO TROPHY 2); layout 11 is still
GRAND CIRCUIT reversed, the one revisit left. Art from the four phase-2 art
lanes is merged (`claude/fgt-newtracks` 23667d4b); audit-1 of phase 1
(`docs/audit/forge_gt-newtracks-p1-audit-1.md`) is merged and its findings
closed here (below).

**What changed, by file.**

- **Wiring 7..10** needed no kernel code: names, skies, songs, minimaps, the
  battery's mask (`$80 | $1F`) and the record seeds all follow
  `track_defs.WIRED`. A battery written by the phase-1 ROM keeps layout 6's
  records and bests (they are RUNWAY 27's) and gives up 7..10's
  (`tests/fixtures/fgt/battery_nt1.srm`, made with that ROM before the merge).
- **Road physics profiles** (design.md §3.5): `fgt_prof_tab` / `fgtr_prof` /
  `fgtr_pf_mul` in `fgt_race.asm` (far), `US_PHYS` (14 words, `forge_gt.inc`
  `PF_*`), `gen_game_data.py` `PROFILE`, two grip tables and pace rows in
  `fgt_stats` (18,785 B). `fgtr_grip`, `fgt_snd` and `fgt_fx` read the road's
  angles and thresholds from RAM words where they had immediates (no ROM0).
  The tools carry the profile: `trackgeom.ref_scale` (the converter's path
  speeds and the bake), `field_design.Tables.car(track=)`, `rec_seeds`,
  `lines_model.decel`, `field_sweep.level_rows(profile=)` (it had poked
  tarmac's rows on every layout), `tests/fgt_model.py Rows(profile=)`.
- **Water and the rescue that reseeds** (design.md §3.6):
  `engine/features/fgt_floor/fgt_water.asm`; a gate at `fgtr_rescue_now`'s
  head; `scene_mgr`'s `sm_dark_on_far` / `sm_dark_off_far` (far code behind
  `SF_SM_DARK`: scene_mgr owns the brightness and the NMI's enable).
- **The minimap** is the layout's own scale (`tracks_convert.mini_params`;
  the record's `LP_MMUL` / `LP_MOX` / `LP_MOY`); `fgth_dots` is far code now
  (ROM0 −80 B).
- **Cones** (audit-1 F1): an entry leaves the list only once its cell has
  left the stream window, with no poke; a full list gives way only an entry
  within 48 tiles of the window's centre. A knock takes a QUARTER of the
  car's speed (`FGTN_SCRUB`; it was a sixteenth).
- **Events 7..10**: 68 solo laps measured on the four floors; NORMAL and
  HARD fields the designer's (a new circuit's event picks its own pole car:
  the revisits' `LEADERS` rows are kept only where they fit); WORLD GP 1 is
  six laps; the revisits' designer rows (start and reach costs, flat tracks,
  no-pass) are gone; `ALL_OUT_TRACKS` is NEON HARBOR alone.

**Budgets, measured on the delivered ROM.**

| | phase 1 | now |
|---|---|---|
| ROM0 free (normal / FGT_PROFILE; margin 512) | 1,177 / 787 | **1,194 / 804** (+48 B the four circuits' names took in the strings; +15 the rescue's gate and two thunks; −80 the minimap's dots moved to far code) |
| FARCODE free | 10,249 | **9,543** |
| ROM free: total / largest one claim | 48,078 / 15.3 KB | 45,966 / 13.1 KB (`fgt_stats` +2,112: the two grip tables and pace rows) |
| Race scene's work RAM | 6,705 | 6,745; direct page 255 of 256 |
| Rival lines: cell blob / station blob | 31,937 / 37,732 | **32,404 of 32,768 (364 B free)** / 42,496 of 65,536 |

- **Tyres** (A8; a MERIDIAN GT stock and with RACE COMPOUND, flying laps):
  RUNWAY 27 (tarmac) 55.57 → 54.12 with the `tidy` driver (2.61 %), 53.45 →
  52.00 with sweep (2.71 %); SEVEN ARCHES 61.75 → 58.58 tidy (5.13 %: **1.97
  times** tarmac's); ICE MIRROR 55.48 → 51.65 sweep (6.90 %: **2.55 times**).
  With the spec's draft slopes cobble was 1.06 and ice 1.29: the slopes are
  0.0117 + 0.0027 g and 0.0025 + 0.0019 g now (the ice as it was at GRIP 8,
  the cobble 70 % of tarmac there). On SEVEN ARCHES the bracket's drivers run
  wide at GRIP 10 (the Circus's sand, the wall at waypoint 103) and lap
  SLOWER than at GRIP 8 — the `tidy` driver (8 % under the advised corner
  speed) is the measuring stick there, and the bracket's laps on that floor
  are the drivers' limit, not the car's.
- **The fish-out**: 3.22 to 3.75 s against a clean pass at five places
  (`test_falling_in_the_water_always_costs_seconds…`); the recovery is 120
  ticks (the spec's 60 measured 2.05 to 2.8 s). The black tick is one frame
  longer than a frame (the floor's 128 × 128 window uploaded under forced
  blank, the NMI masked): one lag frame, in the dark.
- **Frames** (`frame_scan.py --noline`, whole races): the pack driver, events
  6..10, 20 whole races, **none dropped a frame**. Worst line, to the flag:

  | event | NTSC NORMAL | NTSC HARD | PAL NORMAL | PAL HARD |
  |---|---|---|---|---|
  | 6 RUNWAY 27 | 239 of 262 | 238 | 271 of 312 | 289 |
  | 7 SEVEN ARCHES | 233 | 235 | 260 | 263 |
  | 8 MAPLE KNOT | 236 | 231 | 271 | 276 |
  | 9 GREYWALL DAM | 234 | 234 | 278 | 269 |
  | 10 ICE MIRROR | 233 | 240 | 289 | **295** |

  ICE MIRROR on PAL HARD is one line under the bar (296). The pack driver
  knocks few cones and never falls in the water: a cone's knock is 5.7 to
  7.1 lines in its tick (phase 1's measure; the list's whole look on a tick
  the window moved is not measured apart), and a fish-out's black tick is a
  lag frame by design.
- **Races**: NORMAL, the stock class car with the reference driver (sweep):
  SEVEN ARCHES **4th** (254.5 s; four wall rescues while passing; 2.80 s
  behind the winner), MAPLE KNOT 2nd (227.2 s, +1.05; 7 % of the race off
  the road), GREYWALL DAM 3rd (269.9 s, +1.48, **eight fish-outs**), ICE
  MIRROR 2nd (238.4 s, +1.43, clean). The class car at its ceiling (late):
  SEVEN ARCHES 1st by 4.18 s, MAPLE KNOT 2nd (+0.43; 12 % off the road),
  GREYWALL DAM 2nd (+1.18, ten fish-outs), ICE MIRROR 1st by 3.98 s. On the
  dam and between the arches the scripted driver's PASSING move (a fixed
  step sideways) puts it in the water or the wall: those four results are
  the driver's, and the rubber band's catching it up afterwards — the
  balance pass needs a driver that passes on those floors. Parked
  (`--parked 5`), all five rivals of events 7..10 run five laps on PAL and
  on NTSC. Race lengths: 4, 4, 6 and 5 laps (3.8 to 4.5 min for the stock
  car).
- **Cuts** (`test_no_corner_of_a_new_circuit_can_be_cut`, 17 corners; the
  run-off lines: the sand crescent outside the Circus 336 ticks against 306 on
  the road, no line over the Fountain's marble apron arrived at all; MAPLE
  KNOT's kerb pockets 344 and 524 against 252; ICE MIRROR's snow inside four
  arcs 271 and 378 against 178 and 211 — nothing over run-off pays). GREYWALL DAM: 245 of the lap's 394 sides are
  water and 149 parapet; at two places (waypoints 66 and 169) a pocket of
  water 12 texels deep stands in front of a wall where the two meet — a car
  there is fished out.

**Audit-1 of phase 1, closed.** F1 (the phantom cone): the list's new rule
above; `test_a_knocked_cone_left_behind_in_every_direction…` (driven, the
whole 128 × 128 map against world + list every frame, no rim, the longest
west / east / north / south legs at 4 texels a tick and more, the cone
standing again a lap on) and `test_the_audits_pad_script_leaves_no_phantom_cone`.
F2 (the far rescue's wrong floor): the reseed; `test_a_far_rescue_on_runway_27…`
and the careless drive's rescue phase (the whole map on every lit frame).
F3: the stands-again cycle and the whole-window invariant are driven and
rimless; `test_a_line_just_through_the_inside_cones_never_pays` (it found
that a line through five cones DID pay with the class car at a sixteenth a
cone — hence the quarter); `test_the_start_of_a_new_event_fits_its_frame`
(events 6..10, PAL and NTSC); the song test and the surface test are named
for what they read. F4: this build's mask is every bit there is (`$1F`), so
its stamp cannot clear one; the phase-1 ROM on the owner's card restamps a
later battery with `$81` (a battery taken back to it loses nothing but is
re-reseeded for 7..10 when it comes forward again). F6 is not changed: OFF
COURSE and the 4-s rescue still take a car that is inside the cones and
not progressing (reversing, wrong way) — WRONG WAY shows first when the car
faces back; open, for the play pass.

**Tests.** `tests/test_fgt_newtracks.py` (40: A4 for all five circuits,
the battery from int29 and from the phase-1 ROM, the cones' whole-map
invariants, the cuts) and `tests/test_fgt_newtracks2.py` (26: the fish-out's
sequence and cost, the rescue that reseeds, a rescue unchanged elsewhere,
the model tick for tick on cobble and ice, ice and cobble in numbers, no
corner cut on three circuits, the start's frame budget for events 6..10 on
both consoles). Changed to tell the new truth: `test_fgt_revisits.py` (the
old revisits' floor tests gone; events 7..10's sixteen rows, eight recorded
as not holding with the scripted drivers), `test_fgt_tracks.py`,
`test_fgt_tools.py`, `test_fgt_records.py`, `test_forge_gt_audio.py`,
`test_forge_gt_lines.py` (its designed-pass list is empty until the balance
pass). Not re-measured in phase 2: the cones' tick with the list's new
whole look (`cone_cost.py`), the VBlank's end line.

**Not built.** The water's shimmer (two palette entries cycled from the
NMI): the water is still. The VBlank's end line is measured
(`vblank_probe.py`), not pinned by a committed test (it needs the profiling
build).

**Open, in the order I would take them.**

1. **The scripted drivers on the new floors.** MAPLE KNOT: the bracket runs
   2 to 15 % of a lap on the grass; SEVEN ARCHES: above. The fields are
   designed against those laps: a human will lap quicker on both. The
   balance pass should re-measure with a driver that holds the road.
2. **The cell blob has 364 B.** Any longer lap breaks the bake.
3. **The cone's cost is a quarter now**: a legal line that clips ONE cone at
   the Threshold is still 6 ticks quicker than the best that touches none.
4. **F6**, above.
5. The phase-1 reds on the base are still red (`test_fgt_tools`
   `the_lap_table…`, the two allocator tests).
6. `test_fgt_sky_convert[8]` is red: MAPLE KNOT's sky has 3 units of fog on
   the seam line and the test asks 6 (`art/fgt/sky/grad8.json`: the art
   lane's).

### 6.3 New tracks, phase 3a — balance, loose ends and the phase-2 audit's remediation (same branch)

**Kernel deltas** (all far code unless said; each its own commit):

- **Cones** (`fgt_cones.asm`): a knock takes **3/16** of the car's speed
  (`FGTN_SCRUB` 3 + `FGTN_SCRUB2` 4; phase 2 had a quarter). RUNWAY 27's
  corners are two rows of cones deep (`art/fgt/tracks/airport_cones.py`,
  1,251 cones, `cone_check.py` 2,173 links 0 missed).
- **Water shimmer** (`fgt_water.asm` `fgtw_arm` / `fgtw_tick`; the CGRAM write
  is the tail of the race NMI stub in `fgt_cones.asm`, 26 B ROM0): the
  materials named `water_hi1` / `water_hi2` swap every 16 race ticks on water
  layouts.
- **F6** (`fgt_race.asm` `fgtr_incor_far`, 6 B ROM0): on a strict layout OFF
  COURSE time counts only while the car is out of reach of the waypoint it
  last reached, the two before and the next.
- **Sounds**: the fish-out plays `splash`, a cone `cone_bonk` (two race-only
  effects from samples the banks hold; 46 effects).
- **W1** (`fgt_pause.asm`): START is not taken while a fish-out's or a
  reseeding rescue's fade runs (`US_FISH` non-zero; FARCODE +5 B).
- **G3** (`fgt_water.asm`): no fish-out starts after the player's flag
  (`US_PHASE` >= 2; FARCODE +7 B). The converter gives water-side corners a
  margin (`tracks_convert.py` `WATER_MARGIN` 0.85 of the reference grip where
  water lies within the road's half width + 24 texels and the line is under
  the cap): 122 of GREYWALL DAM's 197 advised speeds 4-8 % lower; no other
  layout changes.
- **The streamer** (`fgt_stream.asm`, audit p2 T1 / A2-1, a defect latent
  since int29): each entering row is staged over the WINDOW's columns
  (`ST_LAST_TX`) and each entering column over the window's rows
  (`ST_LAST_TY`), not the camera's. Two operands; same size; no new work.

**The cone rule, measured honestly.** The probe's lines were not independent
before this phase: a cone knocked by one line stayed down for the next lines
at that corner (the list keeps it while its cell is in the window), so later
"clean" lines ran through holes. `test_no_line_through_the_cones_beats_the_best_line_that_touches_none`
is now one case per (car, corner), 16 in all, and every line starts after a
reseeding rescue (SELECT on this strict layout), asserting no cone down and
no map error. Measured on the 1,251-cone floor: no line through THREE or more
cones beats the best clean line at any corner, for the class car or the
fastest car (at 3/16). A GRAZE of one apex cone (two at 79..91) still pays
2-7 ticks at five pairs — class car 79..91, 90..102, 110..123, Tower Corner,
fastest car 215..228 — and at 1/4 three of the five still pay (the knock costs
1-2 ticks a sixteenth there): the scrub is not the lever, the floor is. 1/8
pays wherever 3/16 does. The five are strict xfails (`GRAZE_PAYS`, numbers in
place). OPEN: make a graze meet two cones, or stand the apex cones where the
best clean line runs.

**The streamer fix, proved.** (a) Reproduced first:
`test_the_stream_window_holds_every_cell_of_itself_while_it_catches_up[sunset-bay]`
(far rescues on an old circuit: the ease stages one slice an axis) FAILED on
the pre-fix kernel on NTSC (78 wrong cells at frame 2 of the ease) and PAL (87)
and passes on the fixed kernel. (b) Two operands. (c) `streamproof.py` (scratch):
the fastest car on all twelve layouts, NTSC and PAL — a flying lap, two
reversals with lock, two constructed one-tile step-backs, three far rescues,
and on the dam a fish-out — the whole 128x128 map every frame with no excuse:
24 runs, 119,760 frames, **0 wrong cells**. `ab_trace.py record_race` (new)
on the six old circuits and layout 11, the fixed build recorded and the
pre-fix build (the same tree with the two operands reverted) replayed: CGRAM
and OAM identical on every frame; the audio CPU's RAM identical but on RED
MESA from frame 5,581 and two frames of the GRAND FINAL (a rival voice's
key-on a frame later: `US_RIV_ON/WAIT/DUE`, TAD's BSS — the timing shift on
the defect frames moved the handshake; no car or race field ever differs);
VRAM different only on
2 frames (SUNSET BAY), 1 (PINE RIDGE), 24 (SAKURA RING), 8 (NEON HARBOR), 84 (GRAND CIRCUIT), 1,213 (RED MESA) and 1,590 (the GRAND FINAL) — the last two 40,000-frame traces, `ab_trace`'s pure pursuit never reaching their flag — and on every one of those frames the PRE-fix build's map is
wrong round its window and the fixed build's is right (`abwho.py`: e.g.
SAKURA RING's (ROOKIE CUP 3) three runs of 8 frames, 7-15 wrong cells each in the old build,
0 in the new — the defect happening on its own, on NTSC). Work RAM differs
only in the streamer's staging buffers and two kernel locals and, on those
frames, `US_LOAD_V` (±2 lines); the DSP's live read-outs (ENVX/OUTX of
voices 6-7) differ from the first such frame on (the engine note's phase,
shifted by those two lines).

**The suited reference drivers** (`tools/fgt/field_sweep.py`). On the five
new floors every scripted driver passes only where there is room — the pass's
own offset and half a car of road beside the line for five waypoints, on a
straight or a gentle bend (`PASS_TURN` 24 of 256) — and otherwise sits behind
the slower car at its speed (`NEW_FLOORS`, `room_beside`). New names: `careful`
(sweep's pace), `careful_late` / `careful3` (late's / late3's), `careful92`
(8 % under the advised corner speed), `corridor` (careful on an out-in-out
line up to 32 texels, inside the reach). A flying lap now prints walls,
rescues and fish-outs, so "clean" is measured. On the clean build: RUNWAY 27
— the whole bracket and the corridor clean; SEVEN ARCHES — only sweep clean at
GRIP 10-11 (late, late3, brake hit the walls); MAPLE KNOT — the whole bracket
off the road 7-15 % with hedge hits, `careful92` clean (off 0-2 %) and quicker
(53.07 against sweep's 54.88); GREYWALL DAM — late fishes out, sweep / late3
/ brake clean; ICE MIRROR — late puts a wheel on the snow, the rest clean.
`solo_laps.CIRCUIT_DRIVERS` holds each floor's clean set; `CAREFUL` the
podium rule's driver (MAPLE KNOT: careful92). The `tidy` driver is retired as
a measuring stick: the clean build's sweep laps SEVEN ARCHES clean at GRIP 10
(57.57 against 60.47 at GRIP 8). The corridor line is worth 0.32 s a lap on
RUNWAY 27 (53.13 against sweep's 53.45) and nothing on ICE MIRROR (44.72 /
44.73).

**Audit (phase 2) remediation** (`docs/audit/forge_gt-newtracks-p2-audit-1.md`,
`…-p1-audit-2.md`, merged):

- **P1** (stale build): `FGT_PY` prerequisites (`501d0596`); `tools/fgt/publish.py`
  publishes only a clean `git archive` build whose md5 equals the tree's.
  Layouts 7 and 10 re-measured from nothing (solo laps, tyre ratios, fields,
  frame scans; cut probes in `test_no_corner_of_a_new_circuit_can_be_cut`).
- **T1 / A2-1** (streamer): fixed in the kernel (above); proof above; the two
  PAL cone tests pass unchanged (no excuse in `map_errors`).
- **W1**: START refused in the fade; `test_start_in_the_fade_never_pauses_on_a_dark_picture`
  (NTSC and PAL: the pause panel's OAM block every frame, screenshots).
- **G3**: no fish-out after the flag + the water margin;
  `test_the_run_home_after_the_flag_stays_on_the_road` (events 6..10: the
  floor's code under the car, US_FRAMES, the fade, every frame after the flag).
- **T2**: the model test compares a PAL two-tick frame with the model twice
  (passes on PAL: 5 rows).
- **T3**: `test_the_same_corner_needs_an_earlier_brake_on_cobble` measures the
  Arch Gate (two roads on one geometry); the water rival test SHOVES a rival
  (`test_a_rival_shoved_toward_the_water_eases_back_to_its_line`); spec A7
  amended with what it pins.
- **G1**: `frame_scan.py` and `newtracks_budget.py` list the fade's black tick
  as a designed blank (`g1probe.py`: a dam fish-out in a scan → dropped [],
  designed blanks [952]).
- **test_fgt_tools**: the fields of events 7 and 10 are re-designed from the
  commit's own data; `test_fgt_tools.py` on the final fields: 22 passed, 1 failed — only the documented base red (`the_lap_table…`, PINE RIDGE's HALCYON C).
- Accepted (no work): M1, R1; G2 is item 4 (below); C1 is item 1 (above).

**What changed after the clean rebuild** (phase 2's claims, measured on the
stale image, against the clean build — the class car's solo flying laps,
same method):

| claim (phase 2, stale) | clean build | change |
|---|---|---|
| ICE MIRROR stock AEGIR LM, sweep 47.10 / late 44.92 / late3 45.82 / brake 46.82 | 44.73 / 44.25 (off the road 4 %) / 43.80 / 44.50 | sweep −2.37 s (−5.0 %): the advised speeds were 5.7 % too low |
| SEVEN ARCHES stock MERIDIAN GT, sweep 59.00 / late 60.73 / late3 61.60 / brake 58.48 | 60.47 / 58.28 / 59.02 / 59.85 | sweep +1.47 s (+2.5 %): the advised speeds were 3.4 % too high; late was the SLOWEST on the stale image (running wide) and is the quickest now |
| "the bracket laps SEVEN ARCHES slower at GRIP 10 than at GRIP 8" (so the `tidy` driver) | sweep 60.47 → 57.57 at GRIP 10, clean; late slower (walls) | false for sweep: `tidy` retired as the measuring stick |
| tyre worth (A8): cobble 1.97× (tidy), ice 2.55× (sweep), tarmac 2.61-2.71 % | cobble 4.80 % = 1.77× (sweep; tidy 4.78 % = 1.76×), ice 6.87 % = 2.53× (sweep), tarmac RUNWAY 27 2.71 % | both still over A8's 1.3× / 2×; no slope retune |
| PAL HARD ICE MIRROR worst frame 295 | 296 (shipping build, whole race, the pack driver) | +1 line (item 4) |
| fields, pole windows, record seeds of events 7 and 10 | re-designed (below) | — |
| RUNWAY 27 stock, sweep 53.18 / late 51.52 | 53.45 / 51.73 | +0.27 s: the two-row apex floor (phase 3a's own change) |

**Balance (items 7-11).** Fields re-designed by `field_design.py` against
the suited drivers' clean laps on the clean build; GREYWALL DAM and SEVEN
ARCHES gridded in pace order (`NO_PASS` += 9, 10); SEVEN ARCHES' nearest rival
6 s over the race slower than the stock car (`STOCK_GAIN_AT[7]`, as RED
MESA's). Whole races on ROM `89a6c329` (`field_sweep.py --laps`; NTSC / PAL;
place, gap of the winner to the player when the player is not first):

| event | NORMAL stock (careful) | NORMAL ceiling | HARD plausible | HARD stock |
|---|---|---|---|---|
| 6 RUNWAY 27 | 2nd / 2nd (+2.13) | 1st / 1st (by 5.10 / 4.43) | 1st / 1st | 3rd / 3rd (+1.57) — exception |
| 7 SEVEN ARCHES | 3rd / 3rd (+3.07 / +3.03) | 1st / 1st (by 3.15 / 3.02) | 1st / 1st | 4th / 4th |
| 8 MAPLE KNOT (careful92) | 2nd / 2nd (+1.12 / +1.10) | 1st / 1st (by 4.32 / 3.98) | 1st / 1st | 3rd / 3rd (+1.75) — exception |
| 9 GREYWALL DAM | 3rd / 3rd (+1.90 / +1.92) | 1st / 1st (by 4.77; re-raced after the sit fix: 5.47 / 5.35) | 1st / 1st | 5th / 5th (NTSC: one fish-out while passing) |
| 10 ICE MIRROR | 2nd / 2nd (+0.93 / +0.97) | 1st / 1st (by 4.70 / 4.63) | 1st / 1st | 1st / 1st — exception (the int11 one) |

Every race clean (no wall rescue, no fish-out, off the road 0-1 %) but HARD
DAM's stock race on NTSC (one fish-out while passing). (The first PAL run of
DAM's NORMAL ceiling race never finished: the careful driver "sat behind" a
car alongside it, which waited for it in turn — the driver now sits only
behind a car more than 8 texels ahead and never below 96; both consoles were
re-raced.) Every rival crossed the
line on every lap it ran at a steady pace in every race (the `laps` rows);
the scene leaves 5 s after the player's flag, so trailing rivals are not
"home" by then. Exceptions, with the reason: HARD stock on RUNWAY 27 and
MAPLE KNOT is 3rd, not off the podium (HARD's stock car among four quicker
rivals still finishes ahead of one that is held up behind a slower car — the
accepted HARD stock-car exception since int11); HARD stock on ICE MIRROR
wins (its class car is the top car and HARD's plausible build is a slower
model: the window conflicts, `test_fgt_tools` `RULE_EXCEPTIONS (10, True)`).

**Mistakes** (NORMAL, the stock class car, careful driver, NTSC): GREYWALL
DAM clean 3rd (+1.90); one fish-out at waypoint 98 (lap 1) 3rd (+1.92); two
(laps 1 and 2) 3rd (+1.95) — the podium survives both; ICE MIRROR clean 2nd
(+0.93); one snowbank hit (waypoint 86, lap 1: that lap 0.5 s slower) 2nd (+0.95) — the podium survives it.

**Parts per surface** (the class car's flying lap, the floor's suited driver;
s quicker than stock):

| event (class car, driver, stock lap) | RACE CAMS (power) | INTERCOOLER (power) | LIGHT FLYWHEEL (gearbox) | RACE COMPOUND (tyres) | STRIPPED SHELL (weight) |
|---|---|---|---|---|---|
| RUNWAY 27 (MERIDIAN GT, sweep, 53.45) | +1.08 | +1.32 | +0.97 | +1.45 | +0.05 |
| SEVEN ARCHES (MERIDIAN GT, sweep, 60.47) | +0.97 | +1.32 | +0.92 | **+2.90** | −0.01 |
| MAPLE KNOT (NOVALUX S, careful92, 53.07) | +0.54 | +0.82 | +0.47 | **+1.74** | +0.04 |
| GREYWALL DAM (NOVALUX S, sweep, 43.68) | +0.70 | +0.90 | +0.63 | +1.10 | +0.08 |

ICE MIRROR's class car (AEGIR LM, sweep, 44.73) buys only the top parts:
QUALI MAP +0.23, VENTURI FLOOR (grip and handling) **+1.18**, CARBON BRAKES
+0.00. (The class cars here buy no brakes part but CARBON BRAKES; the
"weight" part STRIPPED SHELL is brakes + handling and is worth nothing on any
of these floors.) Tyres are worth the most on cobble (2.0× tarmac in
seconds) and the grip part the most on ice; on tarmac power and tyres are
close.

**Item 4 — PAL HARD on ICE MIRROR.** Profile (`profscan.py`, scratch; the
FGT_PROFILE build's stamps): the worst frame of a whole PAL HARD race (frame
348, lap 1, waypoint 4, four rivals within 300 texels ahead) is a two-tick
frame: race ticks + sound 196 lines, cars + HUD stage 73, scroll + HUD 8,
camera + stream 1 (FGTS_ONE defers it), spray 2. In its second tick one rival
(car 4) took 50 lines (typically 4-10), 44 of them between `@run` and `@put` in
`fgtl_tick` — the maneuver section (seek / pass / form / rejoin) — and car 5
20. The spike is sporadic and moves with the frame phase (an instrumented
build's extra stamps shift which frames are two-tick ones and it did not
recur there; the per-rival maneuver section never exceeded 19 lines in that
run). No cheap, safe saving: the only candidates change rival behaviour on
catch-up ticks (PAL would no longer race as NTSC does) or defer car uploads.
The shipping build measured 296 of 312 (at the bar) on the phase-3a fields
before the redesign; on the final fields **289 of 312** (the target ≤ 290 met by the re-designed field, not by a code change). The VBlank's work ends
by line 255-256 on NTSC (VBlank 225..261) on every frame of every profiled
race (`newtracks_budget.py --kind prof`).

**Budgets** (final ROM `1751cf0d`): ROM0 31,553 of 32,704 B — 1,151 free
(761 in the profiling build; margin 512); FARCODE 23,493 of 32,768 — 9,275
free; ROM 6,291,456 B; rival lines 42,496 + 32,404 = 74,900 B (the cell blob
32,404 of 32,768, unchanged); no new WRAM state but the shimmer's four words
(`shima`, `shimx`, `shimd[2]`, `shimt`).

**Frame budget, recorded** (`tools/fgt/newtracks_budget.py`, `docs/fgt/newtracks_budget.json`,
`--check`: 30 whole races, every threshold held; the pack driver, the B3 fields):

| event | PAL NORMAL | PAL HARD | NTSC NORMAL | NTSC HARD | VBlank end (NTSC, profiling) |
|---|---|---|---|---|---|
| 6 RUNWAY 27 | 282 | 280 | 238 | 236 | 255 / 255 |
| 7 SEVEN ARCHES | 258 | 257 | 227 | 235 | 255 / 255 |
| 8 MAPLE KNOT | 279 | 281 | 243 | 237 | 255 / 255 |
| 9 GREYWALL DAM | 276 | 272 | 234 | 234 | 255 / 256 |
| 10 ICE MIRROR | 272 | 289 | 238 | 233 | 255 / 255 |

0 dropped frames in all 20 shipping-build races (frame_scan's designed blanks
counted apart: none in these). PAL HARD SUNSET BAY 269, RED MESA 280. The
40-s starts (`test_the_start_of_a_new_event_fits_its_frame`): PAL 257..289,
NTSC 233..237, 0 dropped. (These scans ran on `89a6c329`; the final ROM
`1751cf0d` adds only the victory run's 7/8 pace after the flag.)

**Open, ranked.** (1) The cone graze at five (car, corner) pairs: the floor,
not the scrub (above). (2) PAL HARD ICE MIRROR's dearest frame stays within a
few lines of the bar; a rival's maneuver section can cost 40+ lines in one
tick — worth profiling by routine if a denser field is ever wanted there.
(3) `test_forge_gt_engine_audio.py::test_a_rival_fades_with_distance_and_drops_as_it_passes`
is RED — and red on the tree before this phase's kernel changes too
(`95017cef`): pre-existing, not investigated. (4) HARD stock-car exceptions on
RUNWAY 27, MAPLE KNOT (3rd) and ICE MIRROR (wins). (5) MAPLE KNOT's careful
driver still puts a wheel on the grass 1 % of a lap.

### 6.4 Playtest 1 — the seam haze (branch `claude/fgt-nt-horizon`, from `e2f8d679`)

The owner, after a session on the console: "the horizon edge, between mode 7
track surface and the sky behind it ... a flat single background color here
when this should be a using color math to create a fog towards white
instead that combines/blends colors from both layers."

**What the band was.** Read off a race screenshot row by row: picture lines
65..71 on GREYWALL DAM were ONE colour end to end (std 0) — not the floor
and not the backdrop but the sky panorama's own far-ground strip, 2..9
lines of one paint colour (`themes.ground_strip`, the floor's far-edge
colour) under the scenery, outside colour math (CGADSUB was a static $21:
BG1 + backdrop). The panorama is fully opaque from line ~57 down, so the
gradient's COLDATA on those lines reached no pixel. Diagnosis and the three
designs weighed: `<resume>/newtracks/horizon/DIAGNOSIS.md`.

**The hardware limit, for the owner:** above line 72 the screen is Mode 1
with the sky picture and below it Mode 7 with the track, and the SNES cannot
show both on one scanline, so the two can never be mixed pixel for pixel —
colour math fogs both sides with the same haze so they meet in it.

**What changed** (design.md §2.1 "The seam haze"): CGADSUB per line on the
red plane's channel (mode 1, CGADSUB + red; still 8 channels) puts BG2 in
the math on the haze lines; the strip is clear and shows the haze itself, a
ramp from the scenery's fogged foot to the floor's average seam colour; the
scenery's feet fog line by line (each line's add measured from its own
mean); the floor's fog ramps to the same haze, harder at the seam (k up to
0.85) and steeper (gamma 1.2: lines 120+ take at most 2 units). Each
theme's `ground` is now measured (its floor's mean within 450 texels of the
racing line) — four of the first six still held checkpoint-1 colours.

| theme | haze | T (5-bit) | scenery lines | lift | strip shows | ground | fog k | floor add, line 72 |
|---|---|---|---|---|---|---|---|---|
| 0 SUNSET BAY | white 0.4 | 31,25,18 | 60..68 | 1.3 | 69..71: 30,29,19 → 29,26,18 | 12,19,15 | 0.85 | 16,5,3 |
| 1 PINE RIDGE | white 0.5 | 26,29,31 | 59..67 | 1.8 | 68..71: 29,30,30 → 25,28,29 | 9,16,10 | 0.85 | 14,11,18 |
| 2 NEON HARBOR | colour 12,9,21 (cool) | 12,9,21 | 60..68 | 1.2 | 69..71: 13,10,23 → 12,9,20 | 6,7,9 | 0.85 | 5,2,10 |
| 3 RED MESA | white 0.5 | 28,30,31 | 54..62 | 1.4 | 63..71 → 27,26,26 | 23,14,8 | 0.75 | 4,12,18 |
| 4 SAKURA RING | white 0.4 | 31,25,25 | 54..62 | 1.3 | 63..71: 29,27,26 → 29,24,23 | 15,21,12 | 0.85 | 14,3,11 |
| 5 GRAND CIRCUIT (+ layout 11) | white 0.4 | 31,27,22 | 54..62 | 1.3 | 63..71: 28,27,23 → 25,25,19 | 10,20,10 | 0.7 | 15,5,8 |
| 6 RUNWAY 27 | white 0.5 | 27,30,31 | 54..62 | 1.8 | 63..71: 28,29,29 → 24,27,26 | 18,20,14 | 0.7 | 6,7,12 |
| 7 ICE MIRROR | colour 29,22,28 (afterglow) | 29,22,28 | 54..62 | 1.2 | 63..71: 30,22,29 → 26,22,27 | 20,21,25 | 0.6 | 5,1,2 |
| 8 MAPLE KNOT | white 0.35 | 30,17,15 | 54..62 | 1.3 | 63..71: 31,22,18 → 29,18,14 | 22,16,7 | 0.85 | 7,1,7 |
| 9 GREYWALL DAM | white 0.5 | 27,28,29 | 54..62 | 1.8 | 63..71: 30,31,31 → 25,27,27 | 8,12,15 | 0.85 | 16,14,12 |
| 10 SEVEN ARCHES | white 0.4 | 31,28,21 | 57..62 | 1.3 | 63..71: 29,28,23 → 30,26,20 | 21,17,11 | 0.85 | 9,9,9 |

**Verified** (tree build = the published clean build, see below):
`tests/test_fgt_sky_convert.py` 69/69 (the per-line math, the strip's and
the scenery's ramps, the far-field bound, five refusals);
`tests/test_fgt_horizon.py` 12/12 (one stopped race frame per layout: the
sky band's lower lines pixel for pixel against the panorama plus each line's
math — BG2 fogged on the haze lines and NOT above them, 99 %+ of unmasked
pixels, 500+ fogged scenery pixels none showing the raw colour; no three
lines one colour from the haze down to line 100; the strip's haze steps ≤ 4
a line, the foot within 6 of it, the floor's first line within 8 of the
strip's last; ten far floor lines each with ≥ 3 colours). The negative
control: the same no-band measurement on the play-test ROM's captures
(`<resume>/newtracks/horizon/scripts/stats.py`, 24 frames, 12 layouts)
finds three flat lines running on every one of them.

**Frame budget** (HARD, whole races through the run home, the pack driver;
ROM `d93f4b41` = the published one but for the gradient blob's bytes —
the CPU and HDMA work are identical; `docs/fgt/newtracks_budget.json` holds
6..10, `--check` ok on all 30 records):

| event | PAL HARD (before) | NTSC HARD (before) |
|---|---|---|
| 0 ROOKIE CUP 1 (SUNSET BAY) | 270 (269) | 230 |
| 1 ROOKIE CUP 2 (PINE RIDGE) | 269 | 233 |
| 2 ROOKIE CUP 3 (SAKURA RING) | 277 | 237 |
| 3 STREET CUP 1 (NEON HARBOR) | 269 | 238 |
| 4 STREET CUP 2 (RED MESA) | 281 (280) | 237 |
| 5 STREET CUP 3 (GRAND CIRCUIT) | 279 | 238 |
| 6 PRO TROPHY 1 (RUNWAY 27) | 281 (280) | 237 (236) |
| 7 PRO TROPHY 2 (SEVEN ARCHES) | 258 (257) | 237 (235) |
| 8 PRO TROPHY 3 (MAPLE KNOT) | 282 (281) | 238 (237) |
| 9 WORLD GP 1 (GREYWALL DAM) | 273 (272) | 236 (234) |
| 10 WORLD GP 2 (ICE MIRROR) | **291** (289) | 235 (233) |
| 11 GRAND FINAL (GRAND CIRCUIT reversed) | 271 | 232 |

None dropped on either console (frame counts per race identical to the
recorded ones: the races are the same). After the flag PAL 238–260, NTSC
176–211. VBlank work ends by line 255 (profiling `53b98ca1`, ICE MIRROR and
MAPLE KNOT NTSC: unchanged). ROM0 1,151 B free (761 profiling) unchanged;
FARCODE 9,275 → 9,101 B free (the arm's table loop); the gradient blob
7,392 → 9,856 B.

**Also checked:** the menus after a race — a forced finish on GREYWALL DAM:
the RESULTS page and HOME after CONTINUE are pixel-identical to the
play-test ROM's; the finish orbit's frames differ only on lines 55..147 (the
haze and the fog), the haze turning with the panorama.
`test_forge_gt_race_view.py` floor-band (3), sky tiles, floor palette (6);
`test_fgt_newtracks.py` sky (6) and the rest of its `-k` selection; three
cone tests that read "superseded Machine" inside that selection pass alone.

**Not run here:** the ending (`test_forge_gt_ending.py`, ~15 min — the
ending writes its own colour math, and the menus it follows are unchanged),
the orbit module (its floor model was moved to the new blob layout),
pause menu, round 4, lines, the long shortcut tests, `make bare-check`.

**Open:** (1) the owner's eye, on composite: the haze strength per circuit
is one json number a theme (`white` / `colour`, `lift`); ICE MIRROR's
afterglow pink (29, 22, 28) and RED MESA's near-white heat haze are the two
most visible changes. (2) The floor's far edge averages whatever lies 556
texels ahead: on a heading where that is all water or all field the strip
meets it within 8 units, not exactly. (3) GRAND CIRCUIT's grandstand stands
in the strip: its foot takes the strip's add and reads as lit by the haze.

Contact sheets (clean + composite, two frames a circuit, before | after):
`<resume>/newtracks/horizon/sheets/` (`all_circuits.png` and one per event).

**nt3h2 — what stands in the haze stays solid** (`3a45abdb`; ROM
`dfe95ac4`, published from `17726d5a`). The orchestrator's look at nt3h:
GRAND CIRCUIT's grandstand foot (lines 63..66, inside the strip) took the
strip's backdrop-sized add — a white stripe across the stand. BG2 is now out
of the math on the strip's lines (the strip's clear pixels still take the
haze; anything standing there keeps its colours). Per theme: GRAND CIRCUIT
(layouts 5, 11) fogs no scenery (`top` 63, on the strip); RUNWAY 27 and
GREYWALL DAM gamma 3 with lift 1.4 / 1.3 (RUNWAY fog k 0.6) so the hangar
doors and the dam wall keep their faces and only the feet fog; PINE RIDGE's
pines stand on line 68 instead of poking trunks into the strip (219/224
tiles). Checked at four moments on every layout
(`<resume>/newtracks/horizon/fleet_h2c/`); sheets
`<resume>/newtracks/horizon/sheets_nt3h2/`. `test_fgt_horizon.py` 12/12
(now also: 99 % of the pixels standing in the strip show their own colour),
`test_fgt_sky_convert.py` 69/69, gates clean. No table-structure change:
budgets not re-run.

### 6.4 Playtest 1 — the run home, the splash, a rival in the water (branch `claude/fgt-nt-play1`, from `e2f8d679`)

The owner's first play of the five circuits (verbatim in the branch's brief):
the car hit walls after the flag on SEVEN ARCHES and MAPLE KNOT, nothing on
screen showed the car going into the dam's water, and a rival pushed off
the edge "just keeps driving along as if the surface is there".

- **The run home follows a baked line** (`fgt_lines.asm` `fgtl_home_far`,
  far code; `fgtr_ai` deleted from ROM0). The old self-drive aimed at the
  centre line two waypoints ahead with the car's own steering and grip: on a
  24-texel street through R80-R110 hairpins it cut in and ran wide into the
  walls (17 wall-contact frames on SEVEN ARCHES and 42 on MAPLE KNOT in the
  ~5 s run, NTSC; GREYWALL DAM one frame on the water). Now, once home and
  out of any fish-out, car 0 is seated on the line it is nearest (its
  station, fraction and offset are the follower fields `fgtl_ptrack` kept),
  eased onto it by the rivals' S-curve, at 7/8 of the line's pace for the
  car (a lap of honour), held behind a slower car in its way as a rival is
  (`fgtl_hseek`), and keeps CF_D16 where it is across the road for the
  rivals. All twelve layouts, NTSC and PAL: 0 wall contacts, never off the
  road, never wider than the road, never stopped (nearest the edge 10.6
  texels). On the old circuits it changes nothing a player sees except a
  steadier line (no wall contacts there before either).
- **The splash** (`fgt_water.asm` `fgtw_spray` / `fgtw_dry`; art
  `art/fgt/ui/gen_fx.py` `SPRAY` → `src/splash.png`, packed by
  `tools/fgt/pack.py` as ROBJ SPLASH into the sixteen blank OBJ tiles beside
  digits 8/9; `fgt_fx.asm` FX_SPLASH, a fifth type whose base word carries
  OBJ palette 7 — the race's panel palette, unchanged, which has the white,
  pale blue and blues). All four effect sprites (OAM 24..27) flank the car
  from the splash; a 12-tick lit pre-roll (FGTW_PRE) shows the spray rise
  before the fade (black at tick 20, back by 28); the recovery is 120 ticks
  from the splash as before, so the fish-out costs what it cost. A rescue's
  reseeding fade starts past the pre-roll, with no spray.
- **A rival knocked into the water goes in** (`fgtl_rsplash_far`,
  `fgtl_rfish_far`; a compare in `fgtl_place`'s floor-read path, a branch
  at `fgtl_tick`'s head, a far cull in `fgt_cars.asm`). Its splash where it
  is on screen, then it is out of the race (not drawn; its station
  `FGTL_GONE` so no car follows, passes or measures against it; 24 texels
  further into the water, out of reach) until FGTW_TICKS from the splash,
  then back on its own line at its last waypoint's station, at rest. Spec
  A7 amended. The old premise ("a push moves it a bounded way and it eases
  back") held for the gentle shove its test made; a rival leaned on at
  waypoint 19 (its line 13 texels from the centre, the water 11-13 beyond)
  was over the water for 72 frames of the shove and 33 after it on ROM
  d2faee8b. Cost against the un-shoved race: 4.9 s (NTSC) — the player's
  own 120-tick recovery and launch, plus the shove's contacts.
- Other "as if the surface were there" cases a rival can be knocked into:
  see the final report of this branch (walls, ICE MIRROR's snow); not
  changed.
- **Follow-up (same branch).** (a) A rival shoved into a wall is never
  inside it (`fgtl_rwall_far`: off its line with WALL under its centre, its
  offset comes back a texel toward the line and it is placed again; its
  maneuver is dropped so the curve cannot carry it back in; ROM0 +10 B, a
  compare a tick for a rival off its line). The dam's parapet (waypoint 38)
  and SEVEN ARCHES' street wall (196): before, 100 / 41 frames with the
  rival's centre on the wall; now 0, at most 2.1 texels sideways a frame.
  MAPLE KNOT's hedges: the lines keep 13 texels or more from them and the
  scripted lean never pushed a rival there (11.3 texels at waypoint 90). (b)
  The rival's time out is FGTL_RHIDE = 150 ticks, tuned to spec A7's 3-4 s
  on the player's measure (3.45 NTSC / 3.40 PAL). Its loss at the flag is
  ~5 s because it rejoins behind slower rivals — not a function of the
  hidden time (see spec A7).
