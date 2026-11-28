# SUPERFORGE GT — int22 (the int21 audit-1 remediation): audit-2

Independent validation (CLAUDE.md "Audit Protocol", step 4) of
`claude/fgt-int22` at **`387a3817`** (local only), checked out detached.
The audit it validates: `docs/audit/forge_gt-int21-audit-1.md` (A1-1 … A1-5
and L-1 … L-7). The remediation's record: HANDOFF §3 / §4 "int22", the
balance record §7 "int22", `docs/fgt/dx_paper_cuts_int4.md` "int22", and the
commits `a234dfaa..387a3817` (11 commits; 20 files, +1,239 / −158).

Method. Research only: no game, tool or test file changed. Every number
below was measured by this audit on the rebuilt ROM (§1: byte-identical to
the build the owner was handed), at most three emulator / pytest processes
at once (two pytest lanes and one serial probe lane, or `race_rules` alone),
each with its own `SF_MESEN_HOME`, pytest with `-c /dev/null --rootdir .`.
The probes are this audit's own (`<resume>/int22_audit_tools/`, not
committed): `a1.py` (audit-1's A1-1 construction, ported to a frozen build;
plus a pad-only stop), `regress.py` (a whole race by `field_sweep.race` with
every frame's kernel contacts, off-road ticks, a per-frame state digest and
the pad log; `REPLAY` feeds one build's pad log to the other), `cmp.py`
(first differing frame of two digests); audit-1's own `probes.py` was also
re-run unchanged but for its tree path. The player's car is never
teleported: it is driven by the pad (`play.Career.drive`) to where it stops.
The int21 ROM for the comparisons was rebuilt here from `d48660b5`
(`git archive`, `make forge_gt`): `3756dc2d…`, the tracked int21 build.

**Aggregate verdict: REGRESSION.** Every audit-1 finding int22 took on is
closed on the evidence — A1-1 (the queue on ROOKIE CUP 1: audit-1's own
probe and eight stops, held and pad-only, 1.0..5.6 texels off MIDDLE at 30 %
and 70 % see every rival go round, where int21 queues), A1-3, A1-4, A1-5,
L-1, L-6, L-7 — the build and gates hold, the target rows reproduce to the
hundredth, and every normal race in which no car is slow is identical to
int21's frame for frame. But the A1-1 kernel change costs frame time where
it acts:

- **N-1 (HIGH, regression):** the new held-by-a-slow-player search adds
  ~45 scanlines on the ticks a rival follows a crawling player's car.
  `test_forge_gt_laptimes[pal]` (not on int22's list) is red — 307 of 312
  lines, int21 288 in the same race — and a scripted lap-1 spin on NTSC
  STREET CUP 2 drops a frame on int22 (none on int21). The spin frames were
  already at the edge on int21 (it drops one in PRO TROPHY 1's spin, which
  int22 does not): invariant 9 fails in a spin on both ROMs; int22 made
  the dearest of those frames dearer.
- **N-2 (MEDIUM):** int22's open item 1 (one rival waiting straight behind
  the stopped car) is reachable by a driven stop, not only by moving the
  car across after it stopped — but only by a dead stop from speed; braked
  to rest by the pad, every rival goes round.
- N-3, N-4 LOW (a rival 7 ticks on RED MESA's run-off going round; the
  older stopped cases' `CF_PLACE` write). A1-2 was deferred by decision.

Recommend one remediation round on N-1 (bound the search's cost; gate on
laptimes and a both-console frame read of the spin races), with N-2's
xfail case added, then an audit-2 of that.

## 1. Build and gates

`make forge_gt forge_gt_silent` at `387a3817` (46.5 s), with the TAD
compiler of the toolchain the brief names:

| ROM | md5 | expected | tracked copy (`<resume>/builds/`) |
|---|---|---|---|
| `build/forge_gt.sfc` (6,291,456 B) | `394a8cd6df7978b181c6026c02309821` | ✓ | `superforge_gt_int22_394a8cd6.sfc`: `cmp` identical ✓ |
| `build/forge_gt_silent.sfc` | `3135d7055dd1a42568f19b51a0be1115` | ✓ | `superforge_gt_int22_silent_3135d705.sfc`: `cmp` identical ✓ |

Every test and probe below ran on this image; the md5 was re-read after the
gates and again after the last lane (unchanged), and nothing in the tree
was rebuilt while a lane ran.

| gate (each by name, its own log) | result |
|---|---|
| `rom0-check FGT_ROM0_ALSO=build/forge_gt_silent.sfc` | rc 0 — ROM0 31,296 of 32,704 B, **1,408 B free**; FARCODE **15,732 B free**; silent ROM **48,332 B of code identical**; the one unreachable site (`fgt_screen.asm:327`, pre-existing) noted. (The FGT_PROFILE link: ROM0 1,018 B free, ok.) As HANDOFF §3 "int22" says ✓ |
| `cleanroom` | rc 0, clean (3 allow-listed hits) ✓ |
| `width-check` | rc 0, 0 findings across 295 files ✓ |
| `tick-check` | rc 0, 0 NEW (352 baselined) ✓ |
| `time-check` | rc 0, 0 NEW ✓ |
| `map-check` | rc 0, 0 NEW, 1,828 accessor sites ✓ |
| `register` | rc 0, census matches the tree (209 dirs) ✓ |

## 2. Re-runs (verbatim)

Two pytest lanes from one runner (each module its own Mesen home) beside
one serial probe lane — three emulator processes at most — then
`race_rules` alone (its fixture runs three emulators itself). The lines
module in int22's three shards (`-k "genuinely or own_field or held_up_by"`,
`-k "designed or give_way or only_a_quicker"`, the rest). Each log ends
with its `rc=` line; summary lines as pytest printed them:

```
tests/test_forge_gt_stopped.py:                               14 passed in 2218.66s (0:36:58)
tests/test_forge_gt_lines.py -k "genuinely or own_field or held_up_by":
                                                              6 passed, 27 deselected in 1662.53s (0:27:42)
tests/test_forge_gt_lines.py -k "designed or give_way or only_a_quicker":
                                                              8 passed, 25 deselected in 1668.13s (0:27:48)
tests/test_forge_gt_lines.py -k "not (those)":                19 passed, 14 deselected in 1606.38s (0:26:46)
tests/test_forge_gt_rubberband.py:                            16 passed in 2246.64s (0:37:26)
tests/test_forge_gt_orbit.py:                                 11 passed in 396.42s (0:06:36)
tests/test_forge_gt_laptimes.py:                              1 failed, 11 passed in 901.02s (0:15:01)
    (FAILED test_the_lap_hook_costs_no_frame_on_either_console[pal]:
     "pal: the dearest frame took 307 of 312 lines" / assert 307 < (0.95 * 312) — N-1, new)
tests/test_forge_gt_race_rules.py (alone):                  22 passed in 1286.06s (0:21:26)
tests/test_forge_gt_round4.py -k "not cannot_be_cut":         1 failed, 36 passed, 12 deselected in 5177.43s (1:26:17)
    (FAILED test_sunset_bays_wide_straights_open_no_line_off_the_tarmac[harbour-gate]:
     "... assert 257 >= (253 + 15)" — int19's accepted CUT_MARGIN red, the same numbers as audit-1's)
tests/test_fgt_revisits.py -k "not cannot_be_cut and not target_rows":
                                                              22 passed, 36 deselected in 445.57s (0:07:25)
tests/test_forge_gt_split.py:                                 12 passed in 915.21s (0:15:15)
tests/test_forge_gt_max_modes.py:                             23 passed in 376.43s (0:06:16)
tests/test_forge_gt_frontend.py:                              46 passed in 434.26s (0:07:14)
```

Every module int22 ran passes as int22 reported (stopped 14, lines 6 + 8 +
19, rubber band 16, orbit 11, revisits 22, split 12); round 4 and max_modes
now in full (int22 ran only their settings / easing / pace subsets) — the
one round-4 red is the accepted one. **`test_forge_gt_laptimes` — which
int22 listed as not run — is red on PAL** (§4, N-1); its seeded-record
test (`test_a_new_cartridge_holds_the_seeded_course_records`, PINE RIDGE
SMO 4065 / PINE RIDGE REVISIT ACE 3128) and `test_the_seeds_follow_the_design_data`
pass.

## 3. A1-1 — the stopped-player queue on ROOKIE CUP 1, re-run

Audit-1's construction (`a1.py`, its `stopped5` ported): a new career,
ROOKIE CUP 1 (SUNSET BAY) NORMAL, the player's car DRIVEN from the green by
`play.Career.drive` to path waypoint 30 % / 70 % of lap 1, then either
**held** (X / Y / heading / speed rewritten every frame — audit-1's) or
**pad**: braked to rest by holding Y, then a neutral pad, nothing in memory
written at all. With `LINE`/`OFF` the driver's last waypoints are moved to
a lateral offset first (the kernel test's own `offset_path`), so the car
stops where a player steering there would. The car's offset from each line
is read from the game's own `CF_D16` against `lines_model`'s line at the
car's station. Every rival read every frame: kernel contacts
(`lines_watch.kernel_contacts`), its longest run at speed 0 before it was
home, the tick it came home. The same stops on int21's ROM are the control
(the two ROMs race identically up to the stop — the same x, y, station on
both — so the stop is the same one).

| stop (ROOKIE CUP 1) | the car (station, off MIDDLE) | **int21** (control) | **int22** |
|---|---|---|---|
| 30 %, held (audit-1's case) | st 186, **1.0** off MIDDLE (−1.0), 8.3 off WIDE | rivals 1, 2 **at rest 59.8 s** (18 and 80 texels behind) at 60 s, none home — audit-1's picture | no rival ever at rest; all went round at 527..635 speed; rival 5 home 101 s, the rest on lap 2 at 120 s (the hold's length) |
| 30 %, pad stop | st 192, **4.6** off MIDDLE (toward WIDE) | — | no rival ever at rest, no contact; every rival by on lap 1 and again on lap 2 (rivals 3, 4 round at 635); 2 home by 120 s, the rest still racing lap 2 |
| 30 %, pad stop, driven 4 to MIDDLE's right | st 192, **2.0** off MIDDLE (5.5 across) | **all five at rest** behind it on lap 2 (80..159 texels), none home at 90 s | all five home (100..126 s), no rest, no contact |
| 30 %, pad stop, driven 4 to MIDDLE's left | st 192, **5.6** off MIDDLE | — | all five home (100..127 s), no rest, no contact |
| 70 %, held (audit-1's case) | st 445, **3.9** off MIDDLE | (audit-1: all five queued 150 s) | **all five home** 77..99 s, no rest, no contact |
| 70 %, pad stop | st 450, **2.0** off MIDDLE | — | all five home 76..97 s, no rest, no contact |
| 70 %, pad stop, driven to MIDDLE's right | st 449, **4.6** off MIDDLE | — | all five home 76..98 s, no rest, no contact |
| 70 %, pad stop, driven to MIDDLE's left | st 450, **4.6** off MIDDLE (4.4 off WIDE) | — | all five home 76..98 s, no rest, no contact |

The audit-1 band (3–5 texels off MIDDLE at 30 % and 70 %) is covered on
both sides of MIDDLE at both places, by the pad alone; the held car of
audit-1's construction lands on the same stations (186 / 445) as audit-1's
(WP 63 / 149) and the same x, y. (Audit-1 gave 3.4 / 4.5 texels off MIDDLE
for those two stops by its own projection of x, y onto `lines_model`; the
game's own `CF_D16` reads 1.0 / 3.9 — which is why the pad cases driven
off MIDDLE were added: the band is covered whichever reading is right.)
In none of these runs did a rival stop behind the car, touch it or touch
another rival, and the player's car never moved (`player_moved_frames` 0).

## 4. Regression hunt: normal racing on int21's ROM and on int22's

The kernel changes act wherever a rival is held by the player's car, so
the question is whether a normal race changed. Each race below was raced
whole on both ROMs by `field_sweep.race` (the balance record's driver, the
stock class car with the `sweep` driver: the player mid-field, among the
rivals), every race frame read on both (`regress.py`): passes (`field_sweep`'s
held-order count `rr` and the kernel's `US_PASSN`), kernel contacts by pair
(rival–rival and rival–player), off-road ticks per car (`CF_SURF` 2..4) and
the finish; then the two per-frame digests (every car's X, Y, speed, line,
`CF_PASS`, lap) compared to the first frame they differ (`cmp.py`); and
int21's pad log replayed on int22 (the same input, frame for frame).

| NORMAL event (layout, laps) | int21 | int22 | digests |
|---|---|---|---|
| ROOKIE CUP 1 (SUNSET BAY, 2) | 2nd (112.8 s); passes rr 1 / passn 1; rival–rival 0; rival–player 50 ticks (rival 4 47, rival 2 3); no rival off | **the same, to the number** | **identical over 7,097 frames** (and int21's pad replayed on int22: identical) |
| STREET CUP 2 (RED MESA, 3) | 2nd (133.9 s); rr 2 / passn 1; rival–rival 0; rival–player 66 (rival 2); no rival off | **the same** | **identical over 8,365 frames** (replay: identical) |
| PRO TROPHY 1 (SUNSET BAY revisit, 4) | 2nd (172.7 s); rr 6 / passn 1; rival–rival 0; rival–player 40; no rival off | **the same** | **identical over 10,691 frames** (replay: identical) |
| STREET CUP 2 **with a player mistake** (the same spin) | 2nd (138.9 s); rr 2 / passn 2; rival–rival 0; rival–player 134 (rival 4 68, rival 2 66); **rival 4 off the road 114 ticks**; NTSC worst frame **236 of 262**, no frame without a tick | 2nd (141.1 s); rr 2 / passn 4; rival–rival 0; rival–player 171 (rival 1 84, rival 2 66, rival 3 21); **no rival off**; worst frame **260 of 262** and **one frame that ran no race tick** (race frame 1,617, tick 1,817 twice) | first difference at race frame **1,617** — the dropped frame, every car a texel behind from there |
| ROOKIE CUP 1 **with a player mistake** (lap 1, braked to rest 150 ticks at half a lap — the rubber band test's spin) | 2nd (118.1 s); rr 1 / passn 4; rival–rival 0; rival–player 65 (rival 4 62, rival 2 3); no rival off; flag −3.88 / −4.15 / +1.98 | 2nd (118.3 s); rr 2 / passn 4; **rival–rival 0**; rival–player 72 (rival 4 59, rival 1 10, rival 2 3); **no rival off**; flag −5.12 / −2.02 / −4.07 / +2.00 | first difference at race frame **1,888** (tick 2,089), car 3 only: see below |

Where they part, ROOKIE CUP 1 with the mistake: the player's car has just
come to rest (speed 0 from tick ~2,070). On int21, rival 3, behind it,
**slows to 0 behind the spun car** (287 → 167 → 0 at ticks 2,081..2,121),
sits, then goes round from rest (`CF_PASS $0C01`, still going round at
tick 2,221). On int22 it goes round **at speed** (`CF_PASS $0401` from tick
2,089; 287 → 363 → 432 → 483 → 527) and is done (`CF_PASS` 0) by 2,221 —
the int22 fix doing what it is for, in a race. The rest follows from rival
3 being elsewhere: one more rival–rival pass in the held order, a different
order at the flag, and rival 1 is now the car the player's scripted driver
catches on lap 2 (10 ticks nose to tail at ticks 3,153..3,273, the player
behind it, rival 1 3..7 texels across and 10..13 ahead): contact the player's driver
makes, the kind rival 4 takes 47..62 ticks of in every run of this race on
both ROMs. No new rival–rival contact and no rival off the road in any race.

**The kernel change does cost frame time, though, in a normal race on
PAL.** `test_forge_gt_laptimes` (int22 did not run it; int21 passed it,
12/12) is red here on PAL: `the dearest frame took 307 of 312 lines` (the
bound is 95 %, 296 lines). Its probe (`tests/fgt_laps_probe.py 4`: STREET
CUP 2, the class car, `play.Career.drive`) re-run here on both ROMs, PAL,
the same race on both (laps 2802 / 2779 / 2601 ticks, race 8182, 2nd, on
each): per-frame cost (US_LOAD_V) equal on 6,920 of 7,109 frames, ±1 on
186, and **+45 / +45 / +46 lines on three frames, 3,380, 3,383 and 3,387**;
the worst frame of the race **288 lines on int21, 307 on int22** (98.4 % of
the PAL frame; no frame dropped). What the cars do on those frames
(`lapscost.py`, every car read there): the player's car is crawling (speed
26 → 98, recovering on lap 2, station 283) and rival 4 is right behind it
following it (`CF_FOL $11`) and braking to 19; on every third or fourth tick
the new held-by-the-slow-player path (`fgtl_rbusy` → `fgtl_pslow` →
`fgtl_round_far`'s search of both sides and three swerves, each with
`fgtl_clearr`'s pass over every car) runs for that rival and costs ~45
lines; frame 3,383 is a two-tick frame already at 262. (On NTSC the
module's other region passed.) **A regression** (§8, N-1): no frame was
dropped, but the margin is five lines and the cost lands exactly where a
real player puts it — crawling after a mistake with a rival behind.

**On NTSC a frame is dropped in a spin — on both ROMs.** The mistake races
re-raced with each frame's cost read after it (`regress.py`, `COST=1`),
and every recorded race's `US_TICKS` checked for a frame that ran no tick
(the main loop overran it):

| NTSC, scripted lap-1 spin (braked to rest at half a lap, 150 ticks) | int21: worst frame / frames with no tick | int22: worst frame / frames with no tick |
|---|---|---|
| STREET CUP 2 (RED MESA) | 236 of 262 / **none** | **260** of 262 (and 249, 246, 243, 242 round it) / **one** (race frame 1,617: rival 4 arriving 14 texels behind the braking car) |
| PRO TROPHY 1 (SUNSET BAY revisit) | 255 of 262 / **one** (race frame 1,425) | 256 of 262 / none |
| ROOKIE CUP 1 (SUNSET BAY) | 227 of 262 / none | 239 of 262 / none |

(Races without a mistake — the three clean races above and the four
target rows — have no tick-less frame on either ROM.) So the frames where a spun car meets the field behind it are already
at the edge on int21 (one dropped on PRO TROPHY 1, unflagged by audit-1,
whose frame scans were clean races), and int22's new search adds up to
~45 lines to them: it moved the drop from PRO TROPHY 1 to STREET CUP 2 and
turned the PAL laptimes check red. The owner's invariant 9 ("no dropped
frame, PAL and NTSC") does not hold in a spin on either ROM; int22 made the
dearest of those frames dearer.

## 5. int22's open items, classified

The stopped car driven there by the kernel test's own construction
(`tests/fgt_lines_cases.py pdrive`, run here off the test: the car driven,
then held at its stop every frame) and by this audit's pad-only stop:

| case | the car | every rival by in (s) | waits | contacts / off-road |
|---|---|---|---|---|
| ROOKIE CUP 1 30 %, driven onto WIDE (`pdrive 0 0.30 WIDE 0`) | st 186, 1.8 off WIDE | 1.1..3.2 (rivals 1, 3, 4, 5) | **rival 2: 600 s, never by, not home** | none |
| ROOKIE CUP 1 30 %, 4 texels outside WIDE's offset (`… WIDE 4`) | 2.2 off WIDE | 1.1..3.0 | **rival 2: 600 s** | none |
| ROOKIE CUP 1 30 %, 8 the other way (`… WIDE −8`) | 8.8 off WIDE, 18 off MIDDLE | 1.1..3.0 | **rival 2: 600 s** | none |
| the same place, this audit's held stop (`a1.py`, WIDE 0) | 1.75 off WIDE, stopped from speed 805 | rivals 1, 3, 4, 5 home | **rival 2 at rest 149.7 s**, 19 texels straight behind (2 across), on WIDE, `CF_FOL $11` | none |
| the same place, **pad-only stop** (braked to rest) | 0.25 off WIDE | every rival (1 and 2 were already going round as it came to rest: `CF_PASS $0401` / `$0C01`) | none; all five home 100..127 s | none |
| ROOKIE CUP 1 70 %, onto WIDE (`pdrive 0 0.70 WIDE 0`) | 0.1 off WIDE | 0.6..3.6 | none; all home | none |
| ROOKIE CUP 2 (PINE RIDGE) 25 % (`pdrive 1 0.25`) | 0.2 off MIDDLE | 1.1..5.7 | none; all home | **rival–player one tick each, rivals 4 and 3** (ticks 5,174 and 5,304) — int22's reading exactly |
| STREET CUP 2 (RED MESA) 40 % (`pdrive 4 0.40`) | on INSIDE (0.0) | 0.8..2.3 | none; all home | rival–player 0; **rival 4 off the road 7 ticks** |

1. **The rival that waits straight behind a stopped car (SUNSET BAY 30 %).**
   int22 reached it only by moving the stopped car 4..12 texels across
   after it stopped. It is reached here **without** that: the car driven
   onto WIDE (1.8..8.8 texels off it, on either side) and stopped there **at
   once** from racing speed leaves rival 2 — tailgating it on WIDE — at rest
   19 texels straight behind for as long as the car stays (600 s in the
   kernel's own `pdrive`). What it needs is an *instant* stop: braked to
   rest by the pad at the same place, the rivals behind are already going
   round as it slows and all five finish. So a player causes it only by
   stopping dead from speed with a rival on his bumper on that straight —
   a crash stop, not a braking one (there is no wall there to stop on;
   a spin from a shove might). How bad: one rival parked behind the
   player's parked car, the rest going by — not the field's queue, and it
   lasts while the player stays parked (that it moves off with him was
   not measured here).
   It is still the owner's "stopped-player queue" with one car in it.
   Remedy: int22's (c) — let a rival at rest behind a stopped player swerve
   with a box's contact allowed at walking pace — is the one that needs no
   new physics; or (b) the reverse-out (owner's call). Add the held-from-
   speed WIDE case to `DRIVEN` as a strict xfail so it stays visible.
2. **PINE RIDGE 25 %: one tick of contact each for two passers.**
   Reproduced to the tick. A player causes it by stopping there (on MIDDLE
   at a quarter of the lap): realistic; the contact is one tick for each of two rivals
   (kernel contact re-arms), a nudge, and both are by in 4.0 / 5.7 s and home. Remedy:
   int22's (d), a texel or two of margin for a car at rest too, when a
   kernel change re-races the stopped set anyway; otherwise accept.
   **And a third, new here: RED MESA 40 % (stopped on INSIDE), rival 4's
   centre on the run-off for 7 ticks** — the stopped test's "no wheel off
   the road" rule would fail it. Minor (a wheel on the run-off for a tenth
   of a second); add the case to `DRIVEN` and look (LOW, N-3).
3. **NORMAL WORLD GP 2's stock-car margin, 0.43 s** (raced here: 2nd, the
   leader 0.43 s ahead; §6). Over five laps that is 0.09 s a lap: a player
   who drives the stock AEGIR LM a tenth a lap better than the `sweep`
   script wins NORMAL WORLD GP 2 stock — realistic for a practised player,
   and the rule "a stock car can't win NORMAL" is the owner's. How bad: a
   balance target held by a scripted driver's margin. Remedy as int22 says
   (the margin is the rubber band's equilibrium, not the leader's pace): a
   milder first band on NORMAL for this event, or relax the leader rule for
   it; or the owner accepts it from the play-test (it is his to feel).

## 6. The two leader-driver changes: target rows raced

Each raced whole on the int22 ROM by `field_sweep.race` (`regress.py`, the
row's build and driver from `test_fgt_revisits.row_build`), NORMAL:

| event (leader's new driver) | build (driver) | record (§7 "int22") | **raced here** | contacts / off-road |
|---|---|---|---|---|
| ROOKIE CUP 2 (SMOOTH) | PICO 13 at its ceiling, 11 parts (sweep), **one mistake** on lap 1 (braked to rest, 150 ticks: race ticks 2386 → 2596) | won by 1.40 | **1st, the leader 1.40 s behind** ✓ | rival–rival 0; rival–player 104 ticks (rival 2 74 of them in the opening seconds, as in the clean race); no rival off the road |
| ROOKIE CUP 2 (SMOOTH) | the same, clean | won by 2.38 | **1st by 2.38** ✓ | rival–rival 0; no rival off |
| WORLD GP 2 (ACE; cars 1..4 re-designed) | stock AEGIR LM (sweep) | 2nd, leader +0.43 | **2nd, the leader 0.43 s ahead** ✓ | rival–rival 0; no rival off |
| WORLD GP 2 (ACE) | AEGIR LM at its ceiling (sweep) | 1st by 4.12 | **1st by 4.12** ✓ | rival–rival 0; no rival off |

The designed pass (A1-5) in the same two WORLD GP 2 races, by each car's
crossing of the line (race ticks): stock car racing — rival 3 / rival 4 at
3582 / 3564 (lap 1: behind), **6748 / 6841** (lap 2: by), 9909 / 10080,
13071 / 13320; ceiling car — 3576 / 3558, **6741 / 6834**, 9903 / 10074,
13065 / 13313. Rival 3 is by at the end of lap 2 in both and draws away
(0.3 s behind after lap 1, 1.55 s ahead after lap 2, 4.15 s after
lap 4); at int21 (another field round it) it never got by (audit-1 §4.2).
The rubber-band test re-raced ROOKIE CUP 2's rows too (§2: 16 passed).

## 7. Audit-1's findings: remediation verdicts

| finding | verdict | evidence |
|---|---|---|
| **A1-1** (HIGH) the stopped-player queue on ROOKIE CUP 1 | **REMEDIATION VERIFIED** — *and* **REMEDIATION INTRODUCED REGRESSION** (frame time, N-1) | §3: audit-1's own probe file (`stopped5`, 30 %, unchanged but for its tree path) on int22: the same stop (x 3443, y 2171, WP 63 / lap 1 / st 186), no touch, every rival on to lap 2 or 3, two home in the 120 s (int21: 4 of 5 at rest for 120 s). The ported construction at both places, held and pad-only, and the pad stops driven 2..5.6 texels off MIDDLE either side: 8 runs, no rival ever at rest, no contact, all five home wherever the hold ran long enough; the int21 control queues at both (two at rest 60 s; all five on lap 2). The stopped test: 14 passed (§2). Normal races where no car is slow are frame-for-frame identical to int21 (§4). The kernel's new held-by-a-slow-player path costs up to ~45 lines on the frames it runs: `test_forge_gt_laptimes[pal]` red (307 of 312, int21 288) and the PAL/NTSC spin frames dearer (§4). The residual corner (one rival straight behind a car stopped dead from speed on WIDE at SUNSET BAY 30 %) is int22's open item 1, reachable by a driven stop (§5 1; N-2). |
| **A1-2** (MEDIUM) off-road rescue's stale far tiles | **not remediated — deferred by decision** (HANDOFF §3 "int22" 6, the owner's choice) | Nothing changed in the rescue or streamer (diff read); not re-measured here. Stays open (HANDOFF §4 "int21" 1). |
| **A1-3** (MEDIUM) `FGT_LAYOUT` restored the floor, not the field | **REMEDIATION VERIFIED** | `lines_watch.FIELD_ON`: (11, 5) = the GRAND FINAL's field at `f8dde98c^` (before the revisits re-designed it: read from git, byte for byte), (9, 3) = WORLD GP 1's NORMAL field at `d48660b5` (unchanged since); `patch_layout` asserts the event record's own rivals at offset 28 before writing and the written bytes after, and `_boot` asserts the grid's models; an override with no entry is refused. The two int21 reds (`only_a_quicker…[e11-…-4laps]`, `a_rival_held_up_by_a_slower_one_gets_by`) pass on the restored fixture (lines shards A and B, §2). Audit-1's (b), a red-capable reversed stuck-pair test, became `test_no_genuinely_quicker_rival_is_stuck_in_the_grand_finals_own_field_raced` (the field a career races there, no xfail): passed. (c) the level-on-meeting-lines contact stays a filed kernel item (HANDOFF §4 "int21"). |
| **A1-4** (LOW–MEDIUM) one 20 s `PASS_BY` for every stopped case | **REMEDIATION VERIFIED** (one LOW note) | `PASS_BY` 12 s, `PASS_BY_QUEUE` 16 s for `(3, "crawl")` only, the reason in a comment; 14 passed. Measured here off the test (`pdrive`, 6 cases): every rival by in 0.6..5.7 s, so 12 s keeps a 2× margin. Not done: audit-1's "the queue asserted as such" and dropping `pstop`'s `CF_PLACE = N` / `AITOP` / `AISPD 255` writes for the older eight cases (the new driven cases write none) — LOW, the driven cases now carry the honest construction. |
| **A1-5** (MEDIUM) WORLD GP 2's designed pass never made with the player racing | **REMEDIATION VERIFIED** | Kernel: a pass whose lift was held for the player's car is marked `PS_PHELD` and its give-up is not recorded as `ABRT_PUSH` (read at `fgt_lines.asm` ~5470). Raced here (§6): rival 3 by rival 4 at the end of lap 2 with the stock car racing (2nd) and with the ceiling car (1st), drawing 4.15 s clear by lap 4. The new `test_the_designed_passes_are_made_with_the_player_racing_in_the_field` (WORLD GP 2 and PRO TROPHY 1, stock and ceiling) passed in shard B, beside the "none tries again and again" let-by test (so `PS_PHELD` did not reopen the N2/N3 re-ask loop). |
| L-1 HARD NEON HARBOR had no rubber band | **VERIFIED** | "HARD ALL-OUT" row in the ROM blob (rubber-band test reads it from ROM: 16 passed); round 4's settings / easing tests and max_modes' level-pace test assert `US_RBTAB` = row 2 on HARD NEON (§2). HARD NEON reach-car wins: the owner's accepted phase-2 exception, not counted. |
| L-3 WORLD GP 2's 0.20 s stock margin | **partly** — now 0.43 s (raced, §6); still a scripted-driver margin | §5 3. |
| L-4 orbit cull box | **not addressed** (owner's look) | unchanged. |
| L-5 NTSC VBlank cost of the three-slice hold | **accepted as reported**, not re-measured (needs the FGT_PROFILE link, which this audit did not build in the tree under test) | HANDOFF: hook exit line 254 of 225..261 worst. |
| L-6 PAL orbit equivalence by tick | **VERIFIED** | `test_the_result_is_the_same_with_and_without_the_orbit_on_pal_tick_by_tick` (orbit module, §2): compares per race tick, asserts two-tick frames occurred and ≥ 90 % ticks in common. |
| L-7 the lines test's comment | **VERIFIED** | `tests/test_forge_gt_lines.py:58` names `…designed_passes_are_made_on_grand_circuit_reversed` and the swap case, both of which exist. |

## 8. New findings

| id | severity | finding | recommendation |
|---|---|---|---|
| **N-1** | **HIGH** (a passing test turned red by the remediation; the owner's invariant 9) | int22's held-by-a-slow-player path (`fgtl_rbusy` → `fgtl_pslow` → `fgtl_round_far`, both sides, three swerves, `fgtl_clearr` over every car) costs **~45 scanlines** on the ticks it runs for a rival following a crawling player's car. `test_forge_gt_laptimes::test_the_lap_hook_costs_no_frame_on_either_console[pal]` red: **307 of 312** lines (int21 288 in the same race, tick for tick). NTSC, a scripted lap-1 spin with the field behind: STREET CUP 2 drops a frame on int22 (none on int21) with 260 / 249 / 246 / 243 / 242-line frames round it. (Pre-existing beside it: int21 drops one in PRO TROPHY 1's spin, int22 not — the spin frames were already at the edge; §4.) Normal races where no car is slow are unchanged to the frame. | Bound the search's cost before anything else changes: run the way-round search for at most one rival a tick (round-robin, as the kernel's "a tick in four" measures already do), or only when the follower's state changes, and cache a failed search for N ticks; then re-run `test_forge_gt_laptimes` and a frame-cost read of the three spin races on both consoles (worst frame and `US_TICKS` steps) as the gate, beside the stopped and lines modules. Add the spin-race frame check to a test (the laptimes module is the only one that caught it, and it races no spin). |
| **N-2** | MEDIUM (owner request: "use the passing patterns") | int22's open item 1 is reachable without moving the car across: the car **driven** onto WIDE at SUNSET BAY 30 % and stopped dead there (held from speed 805, the kernel test's own `pdrive` construction) leaves rival 2 at rest 19 texels straight behind for the race (600 s), 1.8..8.8 texels off WIDE on either side. A pad-braked stop at the same place does not (every rival goes round). | As §5 1: int22's (c) (a box's contact allowed at walking pace for a rival at rest behind a stopped player) or (b) (owner's call); add `pdrive 0 0.30 WIDE 0` (held) as a strict xfail in `DRIVEN` until then. |
| **N-3** | LOW | RED MESA 40 % (`pdrive 4 0.40`, the car stopped on INSIDE): every rival by in ≤ 2.3 s and home, but rival 4's centre on the run-off for 7 ticks — the stopped test's "no wheel off the road" would fail it. | Add the case to `DRIVEN`; if it fails there, the way round's target needs the floor check the lines have (FLOOR_PAD). |
| **N-4** | LOW (test construction) | The eight older stopped cases (`pstop`) still write `CF_PLACE = N`, `AITOP` and `AISPD 255` for the player's car (audit-1 A1-1's test note); the driven cases do not. | Drop the writes in `pstop` or say in its docstring why the parked/crawling construction needs them. |

## 9. Not done here

- The shortcut (`cannot_be_cut`) tests and the revisit target-row shards
  beyond the four rows raced in §6 (excluded by the brief).
- A1-2 not re-measured (deferred, unchanged code); L-5's FGT_PROFILE
  VBlank scan not repeated (it needs a profile link, which this audit did
  not build in the tree under test).
- The cause of N-1 is located to the path and the frames (§4), not
  cycle-counted instruction by instruction; the HARD fields and NEON
  HARBOR's HARD reach wins (owner's accepted exception) not re-raced
  beyond round 4's and the rubber-band module's own cases.
- No real hardware.
