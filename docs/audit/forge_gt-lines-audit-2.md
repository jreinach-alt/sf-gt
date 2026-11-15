# SUPERFORGE GT — the baked-lines rollout: audit-2 (validation of remediation-1)

This audit checks remediation-1 (`docs/audit/forge_gt-lines-remediation-1.md`,
`ebfef816..e1f0b066` on `claude/fgt-baked-lines`) against audit-1's findings
(`docs/audit/forge_gt-lines-audit-1.md`, read at `d681a89f`). It is research
only: no code was changed and nothing was remediated. Every number below was
measured by this audit on the emulator (the Mesen2 lockstep core), from a
frozen copy of the build, with each process on its own `SF_MESEN_HOME`. At
most four emulator processes ran at once, through a queue that counts its own
children. An earlier run of this audit was cut off by a reboot. Its scripts
were reused, but every figure cited here was measured again in this run.
I cannot play or hear the game. Where a verdict needs hands on a pad or eyes
on a moving picture, it says so.

Scratch: `<scratch>/lines_audit2b/`, with the scripts in `bin/`, every log
and JSON in `logs/` and the builds in `frozen/`. The plant tree copies were
deleted after use.

**Aggregate verdict: PARTIAL.** The remediation does what it says for A1-0,
A1-1, A1-2, A1-9, A1-10, A1-11, A1-12 and A1-13, and its measurement of A1-4
holds. It introduces no regression in anything audit-1 measured. A1-3 is
**incomplete**: the contact witness is now right and can fail, but A1-1's
fix still ships under green tests. With the level and converging-line rules
both removed, the pass and no-crawl tests pass, while a constructed level
start grinds for 25–38 contact ticks (A2-1). This audit also found two
contact defects of the same kind as A1-1 through other paths. Both are
constructed or reached only in disturbed fields, so they are MEDIUM, not
HIGH:

- **A2-2:** a contact blinds a rival for its 8-tick hold, so a car that runs
  into a slower one keeps driving into it.
- **A2-3:** a give-way level with the car it gave way to grinds and then
  crawls.

## 1. Build, suites, gates

| | |
|---|---|
| Head | `e1f0b066` (detached). `git log d681a89f..HEAD`: `ebfef816` (audit-1), `2c8e0c6e` (kernel), `23229960` and `2dc12cd6` (tests), `e1f0b066` (record) |
| ROM | `make forge_gt` gives **`20afac4b9004a94392d6bafc290681d6`**, the claimed md5. Each of the 13 suite logs records that md5 before and after its run. Each of the 9 plant copies built it before its plant and again after its restore |
| Profiling build | `make forge_gt FGT_DEFS="-D FGT_PROFILE"` in a copy gives `e62863940bb589dda8220fb0d57a72d6`, the remediation's `e6286394…` |

**Suites.** One pytest process per module, each with its own `SF_MESEN_HOME`,
on `20afac4b…`. The last line of each, verbatim:

| module | pytest's last line |
|---|---|
| test_forge_gt_frontend.py | `31 passed in 194.72s (0:03:14)` |
| test_forge_gt_race_view.py | `26 passed in 622.63s (0:10:22)` |
| test_forge_gt_tuning.py | `22 passed in 622.14s (0:10:22)` |
| test_forge_gt_race_rules.py | `22 passed in 1650.19s (0:27:30)` |
| test_forge_gt_audio.py | `7 passed in 196.28s (0:03:16)` |
| test_forge_gt_region.py | `11 passed in 593.02s (0:09:53)` |
| test_forge_gt_lines.py | `10 passed in 866.27s (0:14:26)` |
| test_fgt_tools.py | `13 passed in 110.40s (0:01:50)` |
| test_fgt_cars_convert.py | `16 passed in 5.34s` |
| test_fgt_sky_convert.py | `30 passed in 5.25s` |
| test_fgt_ui_convert.py | `20 passed in 3.48s` |
| test_fgt_show_convert.py | `60 passed in 10.85s` |
| test_fgt_tracks.py | `44 passed in 27.39s` |
| **total** | **312 passed, 0 failed**, as the remediation claims |

(Pytest in an agent worktree takes the parent checkout's `pytest.ini` as its
rootdir. No forge_gt module name collides with anything on that path, so the
results stand. See the paper cuts.)

**Gates** (`make <gate>`; every one exited 0):

| gate | summary |
|---|---|
| width-check | `width_lint: 0 finding(s) across 288 file(s)` |
| tick-check | `tick_lint: 0 NEW finding(s) across 919 file(s); 352 held by the baseline` |
| time-check | `no_wallclock: 0 NEW finding(s) across 341 file(s); 0 grandfathered by the baseline` |
| cleanroom | `cleanroom: clean (name tripwire only — NOT a completeness guarantee)` (1386 text files) |
| map-check | `map_lint: 0 NEW finding(s) across 341 file(s); 1603 accessor call site(s) examined, 0 baselined` |
| register | `register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction` |
| rail-registered | `rail-registered OK: 43 rail(s) under game/ present at all 10 sites …` |
| `make microzero racer` | `008b19045c002c1026f87696e9350472 build/microzero.sfc`, `c6021c66b674d3a88c89db16f4708c26 build/racer.sfc`: the expected pair |

## 2. Per finding

| finding | verdict |
|---|---|
| A1-0 the teleport | **REMEDIATION VERIFIED** |
| A1-1 level cars on converging lines | **REMEDIATION VERIFIED** for the kernel (but see A2-1: no test fails without the fix) |
| A1-2 the yield crawl | **REMEDIATION VERIFIED** |
| A1-3 tests cannot see contact | **REMEDIATION INCOMPLETE**. The witness is fixed and live. A1-1's fix still ships under green tests (A2-1). The `sep_narrow` plant stays green because of redundancy, not blindness |
| A1-4 rivals almost never pass | **REMEDIATION VERIFIED as measured**. Whether passes are needed is an owner decision (§6) |
| A1-9 US_PASSN counts aborts | **REMEDIATION VERIFIED** |
| A1-10 the 183-line claim | **REMEDIATION VERIFIED** (the tool's per-part line is still broken, A2-6) |
| A1-11 WIDTH-RISK markers | **REMEDIATION VERIFIED** |
| A1-12 stale comments | **REMEDIATION VERIFIED** |
| A1-13 the frame ceiling | **REMEDIATION VERIFIED** (PAL 293 of 312 reproduced exactly) |

### A1-0: REMEDIATION VERIFIED

**The bound.** `fgtl_bump` moves CF_LAT only when |D16·16 + LAT| stays under
ROOM after the push. The test is against the centre line, so |LAT| < ROOM +
|D|. `geom.py` reads the ROM's own blobs. The largest |D| of any line or
lane on the six circuits is **49 quarter texels**. INSIDE reaches it on
SUNSET BAY, PINE RIDGE, RED MESA and SAKURA RING; NEON HARBOR reaches 47 and
GRAND CIRCUIT 48. The lanes are ±44. So `FGT_LN_DMAX = 49`, and 112 + 49 =
**161 quarter texels (40.25 texels)**, as claimed.

`fgtl_maneuver` (`fgt_lines.asm:1660–1682`) takes |ML0|, multiplies the full
byte unsigned (161 × 255 = 41,055 < 65,536), shifts `lsr lsr` and only then
puts the sign on. That is correct. The `.assert` (`:1842`) fires: the
`assert_room` plant (`FGT_LN_ROOM = 52 * 256`) fails the build with
`fgt_lines.asm:1842: Error: fgt_lines: a push can leave a follower further
off its line than the maneuver's byte multiply`. Restored, it builds
`20afac4b…`.

**Pushed to the true maximum** (`bin/pushdeep.py`). The player is parked off
the circuit. Rival 1 (WIDE) and rival 5 (INSIDE) are each caught on all six
circuits at the station where their own line is furthest from the centre.
There they are written to |D16·16 + LAT| = ROOM − 1/16 on the far side,
which is the deepest offset any push can leave. The contact hold a push
leaves is written too. Each car is pushed three times this way (at its own
speed, at 1.5 texels a tick, and at 7.0 texels a tick, above any rival's top
speed) and once toward the other side. That is 48 pushes, every tick traced
until the car is back on its line.

| circuit | pushes | deepest off its line (texels) | worst world step beyond speed, rival speeds / 7.0 written | worst offset change per texel run in a tick | longest to back on its line (ticks) |
|---|---|---|---|---|---|
| SUNSET BAY | 8 | 40.19 | 0.40 / 0.60 | 0.224 | 228 |
| PINE RIDGE | 8 | 40.19 | 0.57 / 1.39 | **0.257** | 246 |
| NEON HARBOR | 8 | 39.69 | 0.75 / 2.02 | 0.211 | 207 |
| RED MESA | 8 | 40.19 | 0.31 / 0.41 | 0.213 | 199 |
| SAKURA RING | 8 | 40.19 | 0.27 / 0.33 | 0.240 | 236 |
| GRAND CIRCUIT | 8 | 39.94 | 0.57 / 0.97 | 0.212 | 201 |

(Per push: `logs/pd_table.md`.) 40.19 texels is the bound less a sixteenth.
It was reached on four circuits, with the INSIDE car pushed out on SUNSET
BAY, PINE RIDGE and SAKURA RING and in the other direction on RED MESA.
**There is no jump anywhere.** The old jump was about 61 texels. The worst
step beyond speed at rival speeds is 0.75 texel; the 2.02 texels needs a
written 7 texels a tick, 40 texels out on a bend. Every car was back on its
line within 246 ticks (4.1 s). Over 3 ticks the rejoin crosses the road at
most 0.157 texel per texel run, and over 8 ticks at most 0.133, which is
the FIRM curve. One single tick reaches 0.257 (PINE RIDGE, the INSIDE car at
1.5 texels a tick): 0.629 texel at a run of 2.445. That is above the
committed push test's per-tick limit of 0.25 (A2-4).

**The GRAND FINAL `brake` race** (audit-1's teleport race, `ra_ntsc_brake_11`)
reproduces the same shove. The player leans on the leader (car 5) for 48
contact ticks (race ticks 2808–3050) and walks it to 35.5 texels off its
line, onto the grass. It rejoins with no step over 24 texels in any frame
(0 "rescues" by position), runs 173 ticks on the grass in all, and the
`brake` driver still wins by **3.27 s**. That matches the remediation's
figure to the hundredth.

**Falsified.** The `sign_lost` plant (`ldy a:CAR_ML0, x` / `bpl :+` becomes
`bra :+`, so the sign is never put back) turns the push test red:
`event 5 car 1 side -1: offset -18.19 -> +18.18 in a tick at 2.69 texels a
tick (tick 1896)`.

### A1-1: REMEDIATION VERIFIED for the kernel; no committed test fails without it

**Read.** `fgtl_seek` now calls `fgtl_inway` (`:2190–2273`). It sees a car
in the same strip that is LEVEL (same station; further into it, ties to the
higher grid index) or 1–3 stations ahead. In another strip it sees a car
level or 1–2 ahead whose line is within 15 texels of this car's in under
`FGT_LN_CONV` = 6 cells (`fgtl_window`); on the same line, one of the two
must be off it. Lanes are excluded. `FL_BACK` holds the rear car to
three-quarters of the other's speed (`@fback`: speed − speed/4, read
correct). `FL_CONV` forbids a pass. Exactly one car of a level pair sees
the other, because the SF / index tie-break is antisymmetric.

**Constructed** (`bin/level4.py`). The player is parked. Rival 5 is rescued
through the kernel's own rescue to a waypoint just before a place where
INSIDE and WIDE meet (more than 18 texels apart, then under 9 within 8
stations) and held there at rest. Rival 4 is put level with it on the other
line, and both are released on one frame, from rest and level, on lines
that meet:

| build | GRAND CIRCUIT, 4 placements | PINE RIDGE, 4 placements |
|---|---|---|
| clean `20afac4b` | **0 pair contact ticks in all 4**; boxes never nearer than 15–17 texels (touching is 9); the rear car on FL_BACK up to 100 ticks and FL_CONV up to 188 | **0 in all 4**; nearest 12–15 |
| `a11_off` (the level and converging rules both off) | **0, 0, 25 and 38** pair contact ticks at the same placements, boxes 10 texels apart: audit-1's grind | — |

So the kernel's fix works, and it is what keeps a level pair apart. Audit-1's
own scenario (GRAND FINAL with the pole cut to 3.5) gives 0 contact ticks on
this build, but **it no longer needs the fix to give 0**. The `a11_off`
plant passes the pass and no-crawl tests (`2 passed`; §5). The remediation's
before/after for A1-1 (17 contact ticks → 0 in that race) comes from its
A1-2 / A1-4 changes having removed that traffic, not from the level rule.
See A2-1.

### A1-2: REMEDIATION VERIFIED

**Read.** `@yielding` → `@dropped` (`:2741–2777`). Three stations behind (a
merge: two, or three ahead), it clears `PS_YIELD` and sets `PS_BACK`. `@back`
goes home through `fgtl_clearm` (two either way) and follows whoever is in
its way, because `fgtl_seek` now runs in every pass state. The yield's cap in
`fgtl_tick` applies only while `PS_YIELD` is set.

**Measured** (`race2.py`; crawl here means the no-crawl test's own
definition):

| scenario | longest give-way (ticks) | longest crawl (ticks) | audit-1 (rollout) |
|---|---|---|---|
| STREET CUP 3, pole cut to 3.5 (audit-1's 14.1 s) | 4 | 1 | a yield of 848 ticks |
| GRAND FINAL, pole 3.5 (the test's race) | 24 | 1 | 632 |
| GRAND FINAL, pole 3.0 | 72 | 1 | — |
| 36 whole races of the twelve events (§3) | 24 (PRO TROPHY 1) | 1 | up to 192 ticks, 103 of them at 1.5 texels a tick |

**Falsified.** The `drop_late` plant (`cmp #3` / `bpl @dropped` becomes
`cmp #20`) turns the no-crawl test red: `rival 4 crawled 104 ticks under its
pace and the cars ahead (to tick 1014)`.

A variant of the crawl still exists after a contact during a give-way. It
is not caught because the test's definition excuses it when the car ahead is
slow too (A2-3).

### A1-3: REMEDIATION INCOMPLETE

**The witness is right and can fail.** `lines_watch.kernel_contacts` reads
each rival's CF_HIT against its once-a-tick count-down. Two PAL ticks per
frame are allowed for, and a pair is attributed when both holds re-arm
within R + 3. It sees contacts. Under the `sep6noconv` plant (SEP 6 texels
and the converging rule off) the pass test is red: `rivals touched on 69
ticks: [(861, 3, 4), (3058, 2, 5), (3060, 2, 5), …]`. The start test's
strip-clear check is live too: the `clearm_ahead0` plant (the merge window
looks at nothing ahead) is red, `track 1, the player at rest: a rival left
its lane for a line whose strip was taken … [(214, 1, 2, [(2, 2, 0.8)])]`.

**`sep_narrow` green is real, as the remediation says.** My `sep6` plant
(`FGT_LN_SEP` 14 → 6 texels) passes the pass, no-crawl and start tests
(`3 passed`). Is it a gap a player could see? I tried three ways:

- **Ram starts** (`startprobe.py ram`: the player steers into the nearest
  rival ahead, B held for 10 s, on all six circuits, `sep6` against clean).
  **0 rival-rival contacts on either build.** One rule break under `sep6`
  only, on PINE RIDGE: a merge onto a strip with a rival 2 stations ahead,
  inside 14 texels. That is the start test's own rule. Its pack starts use
  the sweep's driver, which never produces this case. A ram start would.
- **A rival shoved across a slower car's path** (`xjoin.py` / `xjoin2.py`).
  The player is parked and car 5 slowed to 3.0. A quicker rival B whose line
  stays more than 16 texels from car 5's for 40 stations is written 7 texels
  across from car 5, two stations behind it, on the far side from its own
  line, with a push's hold. On GRAND CIRCUIT that gave 3 placements on the
  clean build and 2 on `sep6`. Each build had **one grinding case at the
  same spot** (station 232–233: 71 contact ticks clean, 90 on `sep6`); the
  others had 0. The other circuits tried produced no placement: their lines
  are never that far apart. So narrowing SEP made no difference I could
  construct. The grind is in both builds; it is A2-2, not the SEP.
- **The level construction** (A1-1 above) separates the two builds only
  when the converging rule is also removed.

Verdict on `sep_narrow`: its green comes from redundancy (the converging-line
rule covers what a narrower SEP lets through). A player would see no
difference. What it shows is that the committed scenarios never put a rival
6–13 texels from a strip it merges or passes onto. That is a LOW test gap
(a ram start in the start test would catch the rule break).

**Why INCOMPLETE.** A1-3's point was that A1-1 shipped under a green test.
It still would: with A1-1's seek removed (`a11_off`), the pass and no-crawl
tests pass, while the constructed level start grinds for 25–38 ticks (A2-1).

### A1-4: REMEDIATION VERIFIED as measured; whether a pass is needed is the owner's call

**Is a pass ever needed in a real race?** The measure is ticks spent
following a car further down the grid (slower by design).

| case | runs | ticks held behind a slower car | order changes / US_PASSN | rival-rival contact ticks |
|---|---|---|---|---|
| the designed fields: six events with the sweep and pack drivers, the other six with the sweep driver, both consoles | 36 | **0** | 4 (PRO TROPHY 1, cars 1 and 2) / 0 | 0 |
| the player disturbing the field (the pack driver's barging, inside the 24) | 12 | 0 | 0 / 0 | 0 |
| a rescue: car 5 rescued 40 s in, the sweep driver (GRAND FINAL, STREET CUP 3, ROOKIE CUP 2) | 3 | 0 | 0 / 0 | 0 |
| a rescue: car 4 rescued 10 s in, the player parked (GRAND FINAL, STREET CUP 3) | 2 | 0 | 0 / 0 | 1 (car 3 touching the rescued car as it pulled away) |
| the pole slowed (to 3.5 and 3.0 on GRAND FINAL, 3.5 on STREET CUP 3) | 3 | — | 8, 4 and **0** / 1, 1, 0 | 0 |
| **a reversed-pace grid**: the pace parameters of cars 1↔5 and 2↔4 swapped at the grid, so the slowest car is on pole; the player parked, 2 laps (GRAND FINAL, STREET CUP 3) | 2 | (index metric not valid here) | 5 and 3 / 1, 1 | 0 |
| the same reversed grid with the sweep's driver racing (GRAND FINAL, ROOKIE CUP 2) | 2 | — | 7 and 4 / 1, 1 | **3 and 10** (A2-3) |

So in the fields as designed no pass is ever needed: the grid order is the
pace order and it survives the player, a rescue (the rescued car loses
little), and a pole start. When a car is much slower (a pole cut to 3.0–3.5
on GRAND FINAL) the field gets by cleanly. Every order change had no touch
and no wheel off the road, and every kernel pass got by.

**Two cases do not pass.**

1. STREET CUP 3's field behind a pole cut to 3.5 gets 0 order changes in
   157 s. The remediation explains why: that pole is slower only on the
   straights.
2. The reversed grid. With the paces swapped, everyone's lap 2 is 65.67–65.70 s
   on GRAND CIRCUIT. Car 4's free lap behind the slowed pole was 64.18 s.
   So the quicker cars run in a train behind the slowest car, about 1.5 s a
   lap slower than they could go. The only changes of order are cars 1 and
   2 (both quick) swapping, and car 1 briefly passing car 3. **Cars 4 and 5
   at the front are never passed in two laps.**

`fgtl_reach` refuses a pass the car cannot finish in a window at the pace
difference it has, and the neighbours here are 2–3 % apart. That is by
design (§1.2, `docs/fgt/design.md`), not a defect against the spec as
written. But the owner asked for passes "when needed", and a car 2 % quicker
stuck behind another for laps is arguably that case. It is an owner decision
(§6), as audit-1 and the remediation both left it.

**Separating owner choice from defect.** The pace overlap (fields 1.5–3 %
apart, grids in pace order) is the owner's choice. The defects are where a
pass, once begun, touches (A2-3).

### A1-9: REMEDIATION VERIFIED

`fgtl_homed` (`:1700–1716`) counts `US_PASSN` only for `PS_GOT`. `PS_GOT`
is set when the passer is four stations clear, in `@passing` (`:2717–2721`)
or `@back`. Read: the case where `@home` finds the car already on its own
line drops `PS_GOT` (it is in `LN_U0Y`, not CF_PASS). The passing branch
never reaches that case, because a pass is never onto the car's current
line (`@cand` skips it), and for a let-in give-way not counting is correct.
In every run `US_PASSN` ≤ the order changes (GRAND FINAL, pole 3.5: 1
against 8). **Falsified:** the `got_lost` plant (`lda #PS_GOT` becomes
`lda #0`) turns the pass test red, `no pass made on another line`.

### A1-10: REMEDIATION VERIFIED

This was re-measured on the profiling build `e6286394…` (STREET CUP 3,
sweep, NTSC).

- `prof_probe.py` still shows the race's first frame (race tick 200) with
  "rivals 183, race tick 5". That is the stale pair, as audit-1 said.
- `rival_cost.py` now drops it: `the rivals a tick: mean 32.2 lines, p99 50,
  worst 81 (racing frame 139, race tick 339); race tick + sound … mean 56.0,
  worst 105`.
- Mid-race worst: 85 lines (race tick 2815, rivals 62: all five stepping a
  station).
- PAL, GRAND FINAL with the pack driver: rivals mean 31.3, worst 68 (race
  tick 312); race tick worst 161 (two ticks).

All of this is as the remediation's §4 says. The 183 / 119 is struck in
`forge_gt-lines-impl.md` §6 and replaced in `design.md` §5 / §8 and
`HANDOFF.md` §3.

The same tool's "car 5's tick by part" line still prints impossible numbers
(track mean 247.9 lines, rescue 229.4, against a 56-line race tick). Those
part stamps get no window check (A2-6).

### A1-11, A1-12: REMEDIATION VERIFIED

There are seven `; WIDTH-RISK:` markers in `fgt_lines.asm`: the six multiply
windows (`fgtl_ufrac`, `fgtl_dn`, `fgtl_qmul`, and the new ones on
`fgtl_pace` `:929`, `fgtl_reach` `:2293` and `fgtl_here` `:2357`) and
`fgtl_switch`'s stack word. `WPST` became `WS`. `field_sweep.py` no longer
names `fgtr_line` / `AI_CUT`.

### A1-13: REMEDIATION VERIFIED

`fscan.py`: PINE RIDGE (ROOKIE CUP 2), car 2, B + LEFT held from the green
into the merging field, PAL frame phase poked to 0–4 at the green. The
results are **271, 276, 293, 262 and 276**; B + RIGHT at phase 2 gives 292.
WORLD GP 2 at phase 2 gives 277, and NTSC B + LEFT 223. The worst is **293
of 312 (93.9 %)**, exactly the remediation's figure, 3.4 lines inside 95 %.
The region probe with SELECT rescues (`rg_1_aleft`) reaches the same 293
PAL / 238 NTSC. No frame was dropped.

## 3. Regression

**Frame cost and the races.** There are 24 whole races: six events (ROOKIE
CUP 2 = PINE RIDGE, ROOKIE CUP 3, STREET CUP 1, STREET CUP 3 and GRAND FINAL
= both GRAND CIRCUIT events, WORLD GP 2), each with the sweep's driver and
the pack driver, on both consoles. Every frame was read (`race2.py`). The
other six events (ROOKIE CUP 1, STREET CUP 2, PRO TROPHY 1, 2 and 3, WORLD
GP 1) were then run with the sweep's driver on both consoles, which makes
12 more. Together with the GRAND FINAL `brake` race that is 37 whole races.

| | NTSC (262) | PAL (312) |
|---|---|---|
| whole races, worst before the flag | **240 (91.6 %)**, WORLD GP 2, pack | **289 (92.6 %)**, ROOKIE CUP 3, pack |
| whole races, worst after the flag | 188 | 229 |
| the start into the merging field (B + LEFT/RIGHT, PAL phases 0–4) | 223 | **293 (93.9 %)** |
| the region probe (B + LEFT, SELECT rescues, PINE RIDGE) | 238 | 293 |
| the dearest race tick (profiling build, STREET CUP 3) | 105 (start's merges); mid-race 85 | 161 (two ticks), GRAND FINAL pack |
| dropped frames | 0 | 0 |

No frame is over 95 % and none was dropped. Every number reproduces the
remediation's to the line (240 / 289 / 293 / 105 / 85).

**In the 36 races of the twelve events:**

- 0 rival-rival contact ticks and 0 unattributed contacts;
- 0 ticks held behind a slower car, and 0 rescues;
- 361 rival ticks off the road: 187 are STREET CUP 2 NTSC with the sweep's
  driver, which is A1-6, out of scope, and the same 187 the remediation
  recorded; 0 on a wall;
- US_PASSN 0;
- 4 order changes, all on PRO TROPHY 1 (cars 1 and 2 after the player
  disturbed them, as recorded);
- longest give-way 24 ticks, longest crawl 1.

**Places.** The stock car with the sweep's driver is **2nd on all twelve
events on both consoles** (24 races). Its gaps to the leader match the
remediation's table to the hundredth: for example ROOKIE CUP 1 +0.53 / +0.53,
STREET CUP 2 +0.92 / +1.07, PRO TROPHY 1 +1.33 / +0.40, GRAND FINAL
+0.65 / +0.77. The pack driver wins STREET CUP 3 PAL by 0.12 s, as recorded.

**PAL / NTSC tick identity.** The lines module's own test passes, and the
region module passes 11. Audit-1's method (`e6_region.py`: the whole cars
block compared after every frame, presses on the same ticks) found
**0 differing in 1,251 common ticks** on PINE RIDGE (B + LEFT with SELECT
rescues) and **0 in 1,251** on STREET CUP 3 (B held, seven SELECT rescues; busiest NTSC 209).

**The two race_view tests the remediation changed.**

- `test_rivals_are_drawn_where_the_camera_projects_them_and_at_the_right_size`
  is **justified, with a small weakening.** A car whose slot is waiting for
  its upload (`ES_FGT_CS` HAVE ≠ WANT and the held tier ≠ the projected
  tier) is now checked against the tier its slot HOLDS. That is the design
  in `fgt_cars.asm`'s header: "a car waiting for its upload keeps its old
  frame". HAVE / WANT are at `ES_FGT_CS + 0` and `+12` (`FGT_CAR_STRIDE`
  12), so the test reads the right words. But that branch `continue`s past
  the **position** check too, so a placement bug that appeared only on
  upload-pending frames would not be caught. A cap of ≤ 5 % of placements
  stops it being a loophole. LOW (A2-5).
- `test_wheels_turn_and_brake_lamps_light_in_the_cars_palettes`, 20 → 30 s,
  is **justified, not weakened.** The per-frame lamp assertion is unchanged
  and now runs over more frames. Only the "the check saw something" floor
  (more than 20 braking car-frames) needed the extra time. **Falsified:**
  the `lamp_never` plant (`@over`'s `cmp #40` becomes `cmp #$7FFF`: no rival
  ever brakes) is red, `no rival braked in thirty seconds: the check saw
  nothing`.

## 4. Width and memory discipline (`git diff d681a89f -- '*.asm' '*.inc' '*.toml'`)

One file changed: `engine/features/fgt_race/fgt_lines.asm` (+356 / −80). No
`.inc` or `.toml` changed.

- **Width.** The only new `sep`/`rep` is `fgtl_reach`'s multiplier window.
  It is `sep #$20` / `.a8` with two byte factors, then `xba xba nop`, then
  `rep #$20` / `.a16` before `$4216` is read. Both factors are proven
  bytes: W − 8 < 256 because windows are bytes, and d/4 is clamped to 255
  at `:2592–2601`. Every new label and anonymous label carries `.a16 .i16`
  (all code outside the windows is A16 I16). The new `tay` (g + 4 into the
  loop counter) is in A16/I16. In `fgtl_inway`, the `phy`/`ply` around
  `fgtl_window` (which clobbers Y) are balanced on its one path.
  `fgtl_maneuver` sets N for the sign with `ldy a:CAR_ML0` (16-bit, I16),
  which is correct. `make width-check`: 0 findings.
- **Products.** In `fgtl_qmul`, |q| ≤ 161 and 161 × 255 = 41,055, shifted
  unsigned before the sign. In `fgtl_reach`, the gain is ≤ 247 × 255 and the
  need (g + 4 ≤ 7 additions of v/8) is ≤ 1,792. Both are unsigned 16-bit.
  `fgtl_dn` / `fgtl_place` take |d| < 256 (the comments now say so).
- **Scratch.** `LN_CX0` is set to the gap in `fgtl_pass` before
  `fgtl_here`, which spends LN_T0, and nothing writes it before
  `fgtl_reach`. `fgtl_window` (Y only) and `fgtl_here` (A, LN_T0) leave
  `LN_CX0`, `LN_CY0` and `LN_U1Y` alone. The callers of `fgtl_seek`
  (`:1330`, `:2550`, `:2706`) hold neither `LN_U1X` nor `LN_CX0` across the
  call.
- **Memory.** There is no new work-RAM or direct-page state. The new bit
  values are disjoint from the old ones: `CAR_FOL` FL_BACK 32 and FL_CONV
  64; `CAR_PASS` PS_GOT 16 and PS_BACK 256. Every mask that reads the passed
  car (`and #$0F`, `and #PS_CAR`, `and #(PS_CAR | PS_MERGE)`) excludes them.
  `bit #PS_BACK` is a 16-bit immediate in A16.
- **The `.assert`** holds and fires (§2, A1-0).

## 5. Falsification

Each plant was made in a copy of the worktree with its `build/`. The clean
md5 was checked first (`make forge_gt` is a no-op giving `20afac4b…`). Then
one exact replacement was made, asserted to occur once, and the tree was
touched and rebuilt. The named tests ran in one pytest process with its own
`SF_MESEN_HOME`. Finally the file was copied back from the worktree byte for
byte, rebuilt, and the md5 checked again (`bin/plant.py`, `bin/plants_def.py`,
`logs/plant_*`). The worktree itself was never edited, and every copy was
deleted afterwards.

| plant | the one change (`fgt_lines.asm`) | test(s) | result | planted md5 → restored |
|---|---|---|---|---|
| `sign_lost` | `fgtl_maneuver`: `ldy a:CAR_ML0, x` / `bpl :+` → `bra :+` | furthest push (new) | **red**: `event 5 car 1 side -1: offset -18.19 -> +18.18 in a tick at 2.69 texels a tick (tick 1896)` | `00254637…` → `20afac4b…` |
| `got_lost` | `@passing`: `lda #PS_GOT` → `lda #0` | pass (changed) | **red**: `no pass made on another line` | `e746b319…` → clean |
| `drop_late` | `@yielding`: `cmp #3` / `bpl @dropped` → `cmp #20` | pass + no-crawl (new) | **red** (no-crawl): `rival 4 crawled 104 ticks under its pace and the cars ahead (to tick 1014)` | `d1c0c11e…` → clean |
| `clearm_ahead0` | `fgtl_clearm`: `ldy #(2 + 2 + 1)` → `ldy #(2 + 0 + 1)` | start (changed) | **red**: `track 1, the player at rest: a rival left its lane for a line whose strip was taken … [(214, 1, 2, [(2, 2, 0.8)])]` | `baacfb70…` → clean |
| `sep6noconv` | `FGT_LN_SEP = 14 * 16` → `6 * 16`, `FGT_LN_CONV = 6` → `0` | pass + no-crawl | **red**: `rivals touched on 69 ticks: [(861, 3, 4), (3058, 2, 5), …]` | `da640d73…` → clean |
| `lamp_never` | `fgtl_tick @over`: `cmp #40` → `cmp #$7FFF` | race_view brake-lamp (changed) | **red**: `no rival braked in thirty seconds: the check saw nothing` | `b45cc1c4…` → clean |
| `assert_room` | `FGT_LN_ROOM = 28 * 256` → `52 * 256` | the build | **red**: `fgt_lines.asm:1842: Error: … the maneuver's byte multiply` | (no ROM) → clean |
| `a11_off` | `fgtl_inway`: `bne @lvl` → `bne @no`, and `FGT_LN_CONV = 0` | pass + no-crawl | **green, `2 passed`**: A2-1 | `75f109e3…` → clean |
| `sep6` | `FGT_LN_SEP = 14 * 16` → `6 * 16` | pass + no-crawl + start | green, `3 passed`: the remediation's `sep_narrow` reproduced (§2, A1-3) | `8c72d2a3…` → clean |

All five tests the remediation added or changed are shown able to fail: the
furthest-push, pass, no-crawl, start and brake-lamp tests. The `.assert` is
shown to fire as well. The changed projection test was not planted; A2-5 is
from reading it.

## 6. New findings

| id | severity | finding | evidence | action |
|---|---|---|---|---|
| A2-1 | **MEDIUM** | No committed test fails without A1-1's fix. With the level rule and the converging-line rule both removed, the pass and no-crawl tests stay green. The slowed-pole race no longer produces the traffic that ground (A1-2 / A1-4 removed it), so the remediation's before/after for A1-1 is not evidence for A1-1. A1-3's complaint ("A1-1 ships under a green test") still applies | plant `a11_off` green (`2 passed`); `level4.py` GRAND CIRCUIT, same placements: clean 0 / 0 / 0 / 0, `a11_off` 0 / 0 / 25 / 38 pair contact ticks, boxes 10 texels apart (`logs/lv4_b0_5.json`, `lv4_a11_off_5.json`) | add a lines test that releases two rivals level, from rest, before a meeting of INSIDE and WIDE (the `level4.py` construction: the kernel's own rescue to one waypoint), and reads contact from CF_HIT; check it is red on `a11_off` |
| A2-2 | **MEDIUM** | A contact blinds a rival for its hold. `fgtl_bump` clears CF_FOL on every contact tick, and while CF_HIT > 0 the tick takes `@put`, so `fgtl_seek` does not run. A rival that touches a slower car from behind is therefore free to accelerate back to its pace into that car, touch again and re-arm the hold, and so on: a self-sustaining rear-end grind. Pre-existing (the remediation did not touch `fgtl_bump`'s `stz a:CAR_FOL`), but it is A1-1's class (rivals grinding) by another path. Not seen in any of the 24 designed races, the rescues or the slowed-pole races | constructed, clean build (`xjoin2.py`, GRAND CIRCUIT, station 233): car 1 put 7 texels across and 2 stations behind car 5 (slowed to 3.0) with a push's hold. It begins to follow (CF_FOL 27) too late, touches at tick 26, and then **71 consecutive contact ticks** at equal speeds, car 1 pushing car 5 along (`logs/xj2_b0_11.json`). PINE RIDGE level construction: rivals 3 and 2 in 41 and 16 consecutive contact ticks behind a car held at rest (`lv4_b0_1.json`; the hold there is my construction's). I did not reproduce it from player input | keep the follow through a contact hold for a car ahead in the strip (do not clear CF_FOL when the other car is ahead, or run `fgtl_seek` on the hold's turns); a test that brings a quicker rival onto the back of a slower one at a closing speed of ~2 texels a tick and reads CF_HIT |
| A2-3 | **MEDIUM** | A give-way level with the car it gave way to grinds, then crawls. When a pass is abandoned with the passer level with the passed car on meeting lines (here with the player leaning on the passer), the passed car does not look at it (`fgtl_inway`: a car whose CF_PASS names this car "is the one to give way"). The give-way's speed is "the passed car's speed less a texel a tick", and contacts scrub both cars equally, so it cannot drop back. The pair touch over and over, both fall to ~1.5–1.8 texels a tick, and the give-way then runs at the 1.5 floor (`FGT_LN_CRAWL`) for ~100 more ticks while the other recovers. The no-crawl test's definition does not count this, because the car ahead is slow too | reversed-pace grid with the sweep driver (`race2t.py 1 sweep --swap 1:5,2:4`, ROOKIE CUP 2). After the player leaned on car 1 (CF_HIT re-armed from tick ~1100 to 1184), car 1 abandons its pass of car 2 at tick 1211 (CF_PASS 133). **10 contact ticks between 1213 and 1241**, both at 384–486 against paces of 774–879, then car 1 at 384 until tick ~1338 while car 2 drew 3 stations clear (`logs/tr_sw_s_1.log`, `tr_sw_s_1b.log`). GRAND FINAL, the same grid, with no lean beforehand: car 1, giving way to car 3 (CF_PASS 135) while 1–2 stations AHEAD of it in a slow bend, ran at 384 for 103 of the 136 ticks of that give-way. Car 3 (2.25 texels a tick, following car 4, CF_FOL 9) closed on it without ever following it, and the two touched 3 times at ticks 20342–20354, about 10 texels across (`logs/tr_sw_s_11.log`; the race's "touched" pass). Car 1 gave way six times in that race (1.3–2.3 s each). The designed fields start no passes, so it was not met there | let the passed car see a give-way that is level or ahead (exclude only an active pass, not `PS_YIELD`), or base the give-way's drop-back on that car's pace, not its contact-scrubbed speed; add the reversed-grid race (or a pass aborted with the passer level) to the pass test's scenarios |
| A2-4 | LOW | The furthest-push test's per-tick slope limit (0.25 texel per texel run, +0.01) is beaten by the kernel's correct rejoin at the true maximum push. The rejoin over 3 ticks is 0.157 and over 8 ticks 0.133, so this is a one-tick step of the curve table, not a defect. The test passes only because it pushes at whatever station the car is on 25 s in (GRAND CIRCUIT 35.9 / 33.4 texels), not where the line is furthest out | `pushdeep.py`, PINE RIDGE car 5, 40.19 texels at 1.5 texels a tick: 0.629 texel at a run of 2.445 = 0.257 (`bin/pd_testcrit.py`). All other test criteria held at rival speeds | judge the slope over 3 ticks (≤ 0.16), or put the test's push at each line's largest-\|D\| station so it covers the true bound |
| A2-5 | LOW | The changed projection test skips the position check, not only the size check, for a car waiting for its upload | `test_forge_gt_race_view.py:690–696` (`pending += 1; continue`) | check the position for pending placements too (the projection does not depend on the frame held), or say in the docstring why not |
| A2-6 | LOW | `rival_cost.py`'s "car 5's tick by part" prints impossible means: track 247.9 lines, rescue 229.4, against a 56-line race tick. The part stamps 9–15 get no window check (the A1-10 class, fixed for stamps 7/8 only). Cited only in the spike doc | `logs/rc_ntsc_5.log`, `rc_pal_11n.log` | apply the same window test to stamps 9–15, or drop the line |
| A2-7 | LOW | `design.md` §8 claims "Behind a car much slower (one the player put on the grass, or a test's slowed pole) they pass". The slowed pole holds on GRAND FINAL but not on STREET CUP 3 (0 changes in 157 s, as the remediation's own §2 says). "One the player put on the grass" is not measured anywhere in the record | `sl_5_5_896` (0 order changes); the remediation §2 A1-4 | qualify the sentence |

## 7. Owner decisions (no code until they decide)

1. **Should rivals pass each other in the fields as designed?** No pass is
   ever needed in them: 36 races, 0 ticks held behind a slower car, and
   the order survives the player, rescues and the pack driver. When the
   pace order is reversed, the quicker cars follow 2–3 % slower ones for
   laps (about 1.5 s a lap lost on GRAND CIRCUIT) and the front two are
   never passed. Is that "when needed"? If passes are wanted, they need
   pace overlap designed into the fields, passing lines quicker than the
   lines they leave, or a looser `fgtl_reach` (with A2-3 fixed first).
2. **A1-5, A1-8, A1-14** are still open from audit-1 and unchanged by the
   remediation ("harder to pass", SAKURA RING's lines, a possible GRAND
   FINAL walkover).
3. **Feel.** I cannot judge a rejoin from 40 texels, a drop-back behind a
   level car, or the train behind a slow leader in motion. They need a
   play-test.

## 8. Verdict

**PARTIAL.** Verified: A1-0, A1-1 (kernel), A1-2, A1-4 (as measured),
A1-9, A1-10, A1-11, A1-12 and A1-13. There are 312 tests green, every gate
green, the ROM and the profiling ROM at their claimed md5s, the frame
ceiling at 93.9 % reproduced exactly, PAL / NTSC identical, and seven plants
red. No regression was found in anything audit-1 measured. **Incomplete:**
A1-3, because the A1-1 fix can still be removed under green tests (A2-1,
MEDIUM). **New:** two contact defects of A1-1's class, both MEDIUM because
they were reached only by construction or in disturbed fields (A2-2, A2-3),
and four LOW. Recommended next: a remediation of A2-1 to A2-3 (the tests
first), then an audit-3.
