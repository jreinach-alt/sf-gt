# SUPERFORGE GT — audit-5: the gameplay round (audit-1 of the round)

Independent verification, by observation on the emulator, of the round of
gameplay changes made after the owner's first play-test (`c9785fd9..88834d84`),
against the owner's own words (`docs/audit/forge_gt-gameplay-impl.md` §1).
No code was changed and nothing was remediated. *(Written section by section
as the evidence came in.)*

## 1. What was audited

| | |
|---|---|
| tree | `~/SuperForge/.claude/worktrees/showcase-build`, branch `claude/forge-gt`, HEAD **`88834d841e51badb5e81a70d39527e0cce79fada`**, clean when I began (`git status --short` empty). The game code is that of `5c83c244`; `88834d84` changes documents and the sweep's `--laps` option |
| the round | `git diff c9785fd9 --stat`: 29 files, +2,587 / −236 (the previous round's audited head is `c9785fd9`) |
| ROM | `build/forge_gt.sfc`, 4,194,304 B, md5 **`dcb6ac0faff8127a3f8a29a5461f0f6e`**; `make -n forge_gt` "Nothing to be done" at the start. A `-g` re-assembly of the same sources into scratch, linked with a label file, gives a byte-identical image (`relink.sh`: md5 `dcb6ac0f…`) — that label file is how every table below is decoded **from the ROM image** |
| comparison build | `c9785fd9`, extracted with `git archive` into scratch (no checkout, no worktree) and built there: md5 `b2300c35022ebb7b121bef61baaa3b85` (`build_old.sh`). Used for the old save and the old steering |
| date | 2026-11-12 |
| emulator | Mesen2 lockstep core through `tests/fgt_drive.py` (`Session`) and `tools/fgt/play.py` (`Career`), every run with its own `SF_MESEN_HOME`; experiments read a frozen copy of the ROM, assets and symbol map (`frozen/`, md5 checked) so nothing depended on `build/` staying put |
| not done | real hardware; listening (I cannot hear the game — where the owner's words are about a sound, I read the sound feature's state and the audio CPU's voices); playing by hand (every "driver" here is a script, and the report says which) |

Commands (all from the worktree with the brief's `PATH`):

```
python3 -m pytest tests/<module> -q -p no:cacheprovider        # 12 modules, one per process (six emulator modules side by side)
make width-check | zp-check | tick-check | time-check | cleanroom | map-check | register | rail-registered
make microzero racer ; md5sum build/microzero.sfc build/racer.sfc
python3 tools/fgt/field_estimate.py [--design]
python3 tools/fgt/field_sweep.py <events> --frozen <copy> --laps          # all twelve, four processes
python3 tools/fgt/rescue_load.py ; python3 tests/fgt_region_probe.py      # each under both regions
python3 <scratch>/e*.py, shots.py, falsify.py                             # my own (named where used)
```

Scratch: `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit5b/`
(scripts at the top, `logs/` the outputs quoted below, `shots/` pictures). Some scripts there
began as the stopped first attempt's (`audit5/`); I read each one before running it, changed
what I needed, and **every number below comes from my own run** of it, not from `audit5/logs`.

## 2. Test re-run

One module per process (`python3 -m pytest tests/<module> -q -p no:cacheprovider`), the six
emulator modules side by side, each with its own `SF_MESEN_HOME` (`run_all_tests.sh`,
`logs/<module>_run1.log`). The ROM was `dcb6ac0f…` before and after the run. The summary
lines, verbatim, with the collected count each module printed:

| module | collected | summary line | exit |
|---|---|---|---|
| `test_forge_gt_frontend.py` | 30 | `======================== 30 passed in 348.71s (0:05:48) ========================` | 0 |
| `test_forge_gt_race_view.py` | 26 | `======================== 26 passed in 926.01s (0:15:26) ========================` | 0 |
| `test_forge_gt_tuning.py` | 22 | `======================== 22 passed in 936.13s (0:15:36) ========================` | 0 |
| `test_forge_gt_race_rules.py` | 16 | `======================= 16 passed in 1090.75s (0:18:10) ========================` | 0 |
| `test_forge_gt_audio.py` | 6 | `======================== 6 passed in 210.26s (0:03:30) =========================` | 0 |
| `test_forge_gt_region.py` | 8 | `======================== 8 passed in 580.31s (0:09:40) =========================` | 0 |
| `test_fgt_tools.py` | 11 | `============================== 11 passed in 3.37s ==============================` | 0 |
| `test_fgt_cars_convert.py` | 16 | `============================== 16 passed in 9.81s ==============================` | 0 |
| `test_fgt_sky_convert.py` | 30 | `============================== 30 passed in 8.24s ==============================` | 0 |
| `test_fgt_ui_convert.py` | 20 | `============================== 20 passed in 4.94s ==============================` | 0 |
| `test_fgt_show_convert.py` | 60 | `============================= 60 passed in 17.92s ==============================` | 0 |
| `test_fgt_tracks.py` | 44 | `============================= 44 passed in 47.14s ==============================` | 0 |

289 collected, 289 passed, no failure, no skip. (The six emulator modules ran beside my
own sweeps and the implementer's probes on an eight-core machine, so their durations are
not the modules' own.) The counts match the design record's §6 table (30, 26, 22, 16, 6,
8, 11, and 170 for the five converter modules).

Gates (`gates.sh`, `logs/gates.log`, `logs/gate_*.log`):

| command | result line | exit |
|---|---|---|
| `make width-check` | `width_lint: 0 finding(s) across 287 file(s)` | 0 |
| `make zp-check` | `make: *** No rule to make target 'zp-check'.  Stop.` — the tree has no such gate (the brief said "if the tree has it") | 2 |
| `make tick-check` | `tick_lint: 0 NEW finding(s) across 911 file(s); 352 held by the baseline` | 0 |
| `make time-check` | `no_wallclock: 0 NEW finding(s) across 334 file(s); 0 grandfathered by the baseline` | 0 |
| `make cleanroom` | `cleanroom: clean (name tripwire only — NOT a completeness guarantee)` | 0 |
| `make map-check` | `map_lint: 0 NEW finding(s) across 334 file(s); 1549 accessor call site(s) examined, 0 baselined` | 0 |
| `make register` | `register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction` | 0 |
| `make rail-registered` | notes only, no error (site 6: 61 images) | 0 |
| `make microzero racer` | `Nothing to be done` for both | 0 |
| `md5sum build/microzero.sfc build/racer.sfc` | `008b19045c002c1026f87696e9350472`, `c6021c66b674d3a88c89db16f4708c26` — the brief's two md5s: the kit's other rails are untouched | — |

(Section 8's mention of a green `zp-check` is therefore void: there is no zp gate in this
tree. The new direct-page state is declared through `state.toml` and placed by the
allocator, which is the tree's own mechanism.)

## 3. Per-request verdict

The owner's words (impl report §1) are the spec. For each part I first write down the
invariant a player would see, derived from those words, then what I measured. The verdict
table is 3.0; the evidence follows by request.

### 3.0 Verdict table

| request (owner's words) | part | verdict | evidence |
|---|---|---|---|
| 1 "too punishing … holding down right or left … losing speed and the tires squeal" | 1a held d-pad on the road: no speed lost, no squeal | ✓ | 3.1: three circuits × three classes; 0–7 loss ticks per 90 s, all in a slide closing after grass; squeal queued on the road without the handbrake 0 times outside those (`c9785fd9`: 623–957 loss ticks, 80–135 squeals) |
| | a corner too tight: running wide | ✓ as designed / **cost noted** | understeer to the grass; for a flat-out driver 19–37 % of a run off the road, laps 17–22 % slower than before on two circuits (A5-3) |
| | manual gears and the rescue | ✗ (one case) | a car in third or higher from rest on grass or sand is rescued while driving (A5-2) |
| 1 "rolling off the track edge, the other cars are gone" | 1b the cost of a 2 s / 5 s excursion | ✓ | 3.1: the car ahead within 0–2.6 s at every sample after rejoining; four of six recovered their place |
| 1 rubber-band? rivals upgrade? + the agreed catch-up | 1c one-way, 1/16 at 8, 1/8 at 24 waypoints, no stall | ✓ | 3.1: far rivals at exactly 7/8 of their cap, mid at 15/16; laps +11 %; a short brake at each threshold (A5-4); no rival upgrades (fields fixed in ROM) |
| 2 "bunched up at almost all times" | 2b spread | ✓ | 3.2: `c9785fd9` 97 % of neighbours within 1 s, field inside 1.7 s; now 19–50 %, fields 11–42 s apart at the flag |
| 2 "same base model … variation … models, tuning, how closely they adhere to top speed" | 2a | ✓ | 3.2: ROM decode — all eight models, tunes 0–3, nine drivers, caps 82–113 % of the stock car's top |
| 2 "a well executed racer … top 3 even if we haven't unlocked all the tuning upgrades" | 2c | **partial** | podium on all twelve for the sweep's driver; a slightly better driver *wins* STREET CUP 1, PRO TROPHY 3 and GRAND FINAL by 16–22 s; the fields' estimate is 6–9 % off on two circuits and the record's reason for the wins is wrong (A5-11) |
| 3 "pick out of order" | 3a–3d | ✓ | 160 first purchases on 8 cars; stacking, clamp, the race's rows |
| | 3e prices | **partial** | five parts strictly dominated (A5-7); WEIGHT STAGE 1/2/3 still read as stages (A5-8) |
| 4 "up to 3 save slots … initials … an input screen" | 4a–4n | ✓ | 3.4: byte-for-byte independence, power cycles, erase asked twice against nine buttons and a page change, torn and tampered slots, abandon, alphabet ends, held input, extremes, a real first-release save; polish A5-6, A5-9 |
| 5 "options … km/h to mph" | 5a–5c | ✓ | 3.5: every HUD reading 0–373 km/h / 0–231 mph against the game's rule; the only speed and the only TYRES on screen both change |
| 5 "manual vs automatic … r1/l1 or x/y" | 5d–5j | ✓ on NTSC; **✗ on PAL** | L/R, said on the page; one press one gear (held, together, PAL); limiter, labouring, lights, pause, rescue, finish, HUD gear, engine note; **PAL races diverge from NTSC with a manual box** (A5-1); hold-to-toggle strobes (A5-10) |
| 5 "change the spelling of tyres to tires" | 5c | ✓ | SPORT TYRES ↔ SPORT TIRES; no other TYRE reaches the screen |

### 3.1 Request 1 — steering, running wide, and the catch-up

**1a. "too punishing/sensitive to holding down right or left to steer before you start
losing speed and the tires squeal."** *Derived invariant:* on the road, holding left or
right with the throttle down does not cost speed and does not make the squeal (or the
smoke), at any speed, in any car, on any circuit; the penalty for asking more of the tyres
than they have is something a driver can see coming and avoid.

Instrument (`e2_steer.py`, `an_steer.py`): a scripted driver that holds the throttle and
**holds** LEFT or RIGHT whenever its aim (two waypoints ahead on the line) is more than
1.2° off — no braking ("flat"); the same with braking for the line's advised speeds
("line"); and with the handbrake held through big corrections ("hand", the positive
control for the squeal detector). 90 s per run, rivals parked away. Per tick: speed,
`US_SLIP`, the surface, events, and the sound feature's own surface-grain counter
(`SN_SURF`, reset to 0 on the frame `fgt_snd` queues a surface sound; with `US_SLIP` ≥
`FGSN_SQUEAL_SLIP` the sound it queues is `tyre_squeal` — `fgt_snd.asm:186-196`). The same
script on the `c9785fd9` build for comparison. Three circuits × three cars of different
classes (PICO 13, class C; BISON V8, B, the worst handling; AEGIR LM, S):

| run | circuit | car | ticks of d-pad + throttle on the road | ticks the speed fell (total lost, worst tick, 1/256 texel) | max slip on the road (728 = 4°) | squeal grains queued on the road, no handbrake | squeal grains on the handbrake | off-road ticks | wall ticks | first full lap (ticks) |
|---|---|---|---|---|---|---|---|---|---|---|
| steer_1_0_flat | PINE RIDGE | PICO 13 | 1001 | 1 (5, 5) | 865 | 0 | 0 | 1033 | 4 | 88.0 s |
| steer_1_0_hand | PINE RIDGE | PICO 13 | 286 | 7 (30, 11) | 2769 | 1 | 33 | 142 | 0 | none in 90 s |
| steer_1_3_flat | PINE RIDGE | BISON V8 | 1031 | 3 (14, 5) | 1200 | 0 | 0 | 1560 | 18 | 79.6 s |
| steer_1_3_line | PINE RIDGE | BISON V8 | 681 | 0 (0, 0) | 812 | 0 | 0 | 3 | 0 | 61.5 s |
| steer_1_7_flat | PINE RIDGE | AEGIR LM | 1288 | 5 (27, 6) | 1190 | 0 | 0 | 1719 | 43 | 66.9 s |
| steer_3_0_flat | NEON HARBOR | PICO 13 | 1389 | 0 (0, 0) | 728 | 0 | 0 | 0 | 231 | 88.2 s |
| steer_3_0_hand | NEON HARBOR | PICO 13 | 207 | 30 (190, 14) | 3135 | 1 | 29 | 0 | 12 | none in 90 s |
| steer_3_3_flat | NEON HARBOR | BISON V8 | 1419 | 0 (0, 0) | 728 | 0 | 0 | 0 | 415 | 77.2 s |
| steer_3_3_line | NEON HARBOR | BISON V8 | 693 | 0 (0, 0) | 728 | 0 | 0 | 0 | 35 | 71.6 s |
| steer_3_7_flat | NEON HARBOR | AEGIR LM | 1432 | 0 (0, 0) | 728 | 0 | 0 | 0 | 503 | 63.7 s |
| steer_5_0_flat | GRAND CIRCUIT | PICO 13 | 924 | 0 (0, 0) | 728 | 0 | 0 | 1603 | 25 | none in 90 s |
| steer_5_0_hand | GRAND CIRCUIT | PICO 13 | 228 | 17 (58, 7) | 2205 | 5 | 27 | 371 | 0 | none in 90 s |
| steer_5_3_flat | GRAND CIRCUIT | BISON V8 | 1089 | 7 (26, 5) | 1840 | 2 | 0 | 1894 | 0 | none in 90 s |
| steer_5_3_line | GRAND CIRCUIT | BISON V8 | 653 | 2 (6, 3) | 728 | 0 | 0 | 314 | 0 | 75.5 s |
| steer_5_7_flat | GRAND CIRCUIT | AEGIR LM | 1041 | 5 (14, 5) | 1646 | 1 | 0 | 1975 | 47 | 83.3 s |
| steer_old_1_0_flat (c9785fd9) | PINE RIDGE | PICO 13 | 1072 | 623 (2537, 18) | 2606 | 102 | 0 | 55 | 0 | 73.7 s |
| steer_old_1_3_flat (c9785fd9) | PINE RIDGE | BISON V8 | 1442 | 929 (7748, 19) | 2947 | 130 | 0 | 110 | 0 | 65.4 s |
| steer_old_1_7_flat (c9785fd9) | PINE RIDGE | AEGIR LM | 1391 | 917 (8555, 32) | 4115 | 135 | 0 | 321 | 0 | 56.2 s |
| steer_old_3_0_flat (c9785fd9) | NEON HARBOR | PICO 13 | 1007 | 786 (6971, 17) | 2581 | 80 | 0 | 0 | 0 | none in 90 s |
| steer_old_3_3_flat (c9785fd9) | NEON HARBOR | BISON V8 | 1458 | 957 (8992, 18) | 2949 | 104 | 0 | 0 | 53 | 77.2 s |
| steer_old_3_7_flat (c9785fd9) | NEON HARBOR | AEGIR LM | 1498 | 910 (8169, 17) | 3061 | 122 | 0 | 0 | 197 | 65.0 s |
| steer_old_5_0_flat (c9785fd9) | GRAND CIRCUIT | PICO 13 | 1027 | 662 (4515, 18) | 2581 | 85 | 0 | 63 | 0 | 87.1 s |
| steer_old_5_3_flat (c9785fd9) | GRAND CIRCUIT | BISON V8 | 1223 | 854 (7885, 28) | 3083 | 103 | 0 | 325 | 0 | 77.7 s |
| steer_old_5_7_flat (c9785fd9) | GRAND CIRCUIT | AEGIR LM | 1136 | 755 (7209, 32) | 4369 | 101 | 0 | 843 | 0 | 71.2 s |

Read: on `c9785fd9` a held d-pad on the road lost speed on 623–957 ticks of 90 s
(2,537–8,555 units, up to 32 in one tick) and queued the squeal 80–135 times. On this
build it loses speed on **0–7** ticks of ~1,000–1,400 held, and **every one** of them (flat and line runs) is within
half a second of the car coming back from grass or sand (a slide that began off the
road closing at 1.5° a tick — the record's rule); the squeal is queued on the road without
the handbrake **0** times in the flat and line runs except three, all within 40 ticks of grass
(GRAND CIRCUIT: BISON slip 1,520 and 1,840, AEGIR 1,602); in the handbrake runs 1–5 more,
each within 40 ticks of the handbrake being let go (the slide closing). The handbrake runs
queue it 27–33 times (the detector works). On the road and off the handbrake the slip never exceeded 728 except in those
closing slides. The braking driver ("line", BISON on PINE RIDGE): 0 ticks of loss, 3 ticks
off the road. **1a: ✓ — on every circuit, car and speed band tried, a held d-pad on the
road costs nothing and does not squeal.**

*What a corner too tight costs now.* The same flat-out runs show where the penalty went:
the car understeers wide. Off the road on PINE RIDGE for 19 %, 29 % and 32 % of the run
(PICO, BISON, AEGIR; `c9785fd9`: 1 %, 2 %, 6 %) and on GRAND CIRCUIT for 30 %, 35 % and
37 % (1 %, 6 %, 16 %); on NEON HARBOR, which is walled, the car leans on the barriers
instead (231 / 415 / 503 wall ticks against 0 / 53 / 197). The flat-out driver's first lap
is **19–22 % slower** than on `c9785fd9` on PINE RIDGE (88.0 / 79.6 / 66.9 s against
73.7 / 65.4 / 56.2) and 17 % slower on GRAND CIRCUIT for the AEGIR (83.3 against 71.2 s),
where the PICO and the BISON did not finish a lap in 90 s at all (87.1 and 77.7 s before);
on NEON HARBOR it is the same or quicker (BISON 77.2 both; AEGIR 63.7 against 65.0, and the
PICO, which never finished a lap there before, now does it in 88.2 s). A driver who brakes
is hardly touched (line: 61.5 s and 3 off-road ticks on PINE RIDGE, 71.6 s on NEON HARBOR,
75.5 s and 6 % off the road on GRAND CIRCUIT). Running wide is the genre's usual price and
the record's stated design ("understeer is the whole penalty"); whether it reads as
"normal steering" needs the owner's hands — I cannot judge feel. But it bears directly on
1b: for the driving the owner described (holding the d-pad through corners at speed),
leaving the road is now the *usual* outcome on two circuits of three, and a lap costs more
than the old scrub did. **Finding A5-3 (MEDIUM).**

**1b. "if you find yourself rolling off the track edge, the other cars are gone."**
*Derived invariant:* a brief excursion costs a few places and a few seconds, and the pack
is still close enough to race afterwards.

Instrument: `e5_race.py --off 20,D` — the sweep's driver (`ref`, a copy of
`field_sweep.py`'s, which reproduces the tool's lap times exactly: event 10 51.77 / 50.63 /
… in both), 20 s after the green leaves the road deliberately (aims 30 texels past the
nearest grass edge, throttle held) for D = 2 or 5 s, then rejoins; compared with the same
driver's clean race at the same moment. Gaps are at the same point of the circuit
(`an_exc.py`).

| event (car) | excursion | places | on grass/sand | back on the road | place regained | gap to the car ahead / to the leader, 10 s · 20 s · 30 s after rejoining | clean race, same moments | finished (clean) |
|---|---|---|---|---|---|---|---|---|
| ROOKIE CUP 1 (PICO) | 2 s | 2 → 6 | 2.8 s, 193 → 57 km/h | 3.3 s | after 48.9 s | 0.3/3.5 · 0.4/2.9 · 0.8/2.5 | 1.4 · 1.1 · 1.2 | 2 (2) |
| ROOKIE CUP 1 | 5 s | 2 → 6 | 12.7 s (the line drove it into a barrier beyond the grass: min 0 km/h) | 5.9 s | never | 1.2/4.5 · 0.0/3.9 · 0.2/3.5 | as above | **6** (2) |
| ROOKIE CUP 2 (PICO) | 2 s | 2 → 6 | 7.1 s (min 0) | 3.2 s | never | 0.1/3.6 · 0.8/3.2 · 0.6/2.7 | 1.4 · 1.4 · 1.2 | **4** (2) |
| ROOKIE CUP 2 | 5 s | 2 → 6 | 7.9 s (min 0) | 6.5 s | after 106.8 s | 1.0/5.3 · 0.2/4.7 · 0.5/4.2 | 1.4 · 1.1 · 1.3 | 2 (2) |
| STREET CUP 2 (BISON) | 2 s | 2 → 3 | 2.4 s, 161 → 52 km/h | 3.1 s | after 3.1 s | 1.8 · 1.4 · 1.4 (to the leader, who is the car ahead) | 1.1 · 1.3 · 1.4 | 2 (2) |
| STREET CUP 2 | 5 s | 2 → 6 | 8.6 s (min 0) | 6.6 s | after 86.0 s | 0.7/4.9 · 2.6/7.0 · 1.5/6.9 | as above | 2 (2) |

Read: an excursion costs places at once (to sixth in five of six) but **the car directly
ahead is within 0–2.6 s at every sample afterwards**, and the leader within 2.5–7.0 s
(clean: 1.0–1.4 s). Four of six recovered to their clean finishing place. The pack is in
reach; "the other cars are gone" is no longer what a two- or five-second excursion does.
(The two that did not recover are the scripted driver failing to pass in traffic, the
sweep's known weakness; the gap to the car ahead stayed under 1.2 s.) The grass cap is the
record's 2.2 texels a tick (`FGT_GRASS_CAP` 563): the PICO fell to 57 km/h because the
excursion turned it across the grass, not because of the cap. **1b: ✓ for the scripted
driver; how a person rejoins is not measured.**

**1c. Catch-up (agreed in reply to 1).** *Derived invariant:* a rival far ahead of the
player eases off, gently, so that the race stays alive; nobody is ever faster because the
player is ahead or is doing well; nothing visibly crawls or brakes for no reason.

Code (`fgtr_ai`, `fgt_race.asm` after `@pace`): the gap is (rival's lap − player's lap) ×
the line's waypoints + rival's waypoint − player's; negative → nothing; ≥ 8 → pace × 15/16;
≥ 24 → × 7/8; skipped once the player is home. The pace is only ever *reduced*; there is no
path that raises a rival's pace, and a rival behind the player (`bmi @paced`) is untouched.
**One-way: ✓ by construction** — and on the emulator, no rival's speed exceeded its own
driver cap `CAR_AITOP` by more than a push's worth in any race run (the caps themselves are
the ROM's, checked against ⌊VMAX·share/256⌋ in every race: `AITOP==ROM True`).

Measured (`e5_race.py --park`: the player parked on the grid, so every rival is soon far
ahead; compared with the same event's clean race; `an_catch.py`):

| | ROOKIE CUP 1 (5 rivals) | STREET CUP 2 (5 rivals) |
|---|---|---|
| straight-line speed, "far" (≥ 24 waypoints ahead), median of the steady ticks | exactly ⌊7/8·AITOP⌋ for every rival (e.g. 663 = 7/8 of 758; 744 vs 743) | the same (861, 868, 886, 907, 997 against 861, 866, 883, 908, 996) |
| straight-line speed, "mid" (8–23) | exactly 15/16·AITOP (711, 733, 733, 726, 796) | the same |
| flying laps far ahead vs the clean race | **+11 % to +12 %** slower (leader 60.0 s against 53.8) | +10 % to +12 % (leader 45.0 against 40.9) |
| brake applied on a straight | 6–8 ticks per rival per race, at the moments the rival crosses into "mid" and "far" (the AI brakes when it is 40/256 over its new pace) | 6–20 ticks |

**What a leader 30 waypoints ahead does:** it runs the circuit at 7/8 of its pace —
ROOKIE CUP 1's leader at 174 km/h on the straight instead of 199, a lap 6 s slower. It
does not crawl and it does not stop. The only visible artefact is a short brake (brake
lamps on for about a tenth of a second, `fgt_cars` lights them from `CTL_BRAKE`) when the
gap crosses 8 and 24 waypoints, on a straight, where nothing else would brake (finding
A5-4, LOW). It cannot be exploited to win: the easing ends 8 waypoints (~400 texels) from
the player, so the last of any gap is closed against a full-pace car; a player who drops
back gains 1/8 of the leader's pace and no more.

In the reference races of eight events the catch-up hardly acts: the leader was in the
"near" bucket or behind for the whole of GRAND FINAL and WORLD GP 2 (`ease` buckets in
`race_11_7_ref.json`, `race_10_7_ref.json`: `5:near`, `5:behind` only). It is **not** what
makes the stock car win GRAND FINAL (3.2).

Verdict 1c: **✓** — one-way, the rates and thresholds of the record, no stall; one cosmetic
brake (A5-4). Untested by the suite (A5-5).

### 3.2 Request 2 — bunching, variation, and a podium without every upgrade

*Derived invariant:* the five rivals are visibly different cars driven differently; a race
spreads out instead of running as a train; and a player who drives well in the car the
event is meant for, without a full set of parts, can reach the top three — but (the
record's own intent) does not simply walk away with it.

**2a. Variation — decoded from the ROM image** (`e1_decode.py`, labels from the md5-identical
relink; `logs/e1_decode.log`). The twelve fields hold 60 rival slots: all eight models (PICO 13 to AEGIR LM), tune steps 0–3, and all nine
drivers; per field, 2–4 different models, 3–5 different car/tune pairs, 4–5 different
drivers, five different paints, no twins. Each rival's straight-line cap `CAR_AITOP`
(VMAX × the driver's top share, read off the cars in every race I ran: `AITOP==ROM True`)
ranges from 82 % to 113 % of the stock car's top speed across the fields (84 %–108 % within STREET CUP 1 alone), and its corner pace
multiplier from 166 to 243 /256. ✓ — models, tunes and "how closely they adhere to top
speed" all vary, in the ROM.

**2b. Does a race spread out?** The sweep's driver (`e5_race.py ref`), every car's arrival
at every waypoint; "spread" is last car minus first car at the same point (`an_races.py`):

| event | spread at 10 % / 50 % / end of the race (s) | pairs of consecutive cars within 1 s, over all points |
|---|---|---|
| ROOKIE CUP 1, **`c9785fd9`** (same driver, same car) | 0.8 / 1.1 / **1.7** | **97 %** |
| ROOKIE CUP 1 | 1.4 / 5.8 / 11.1 | 45 % |
| ROOKIE CUP 2 | 1.8 / 10.3 / 18.6 | 27 % |
| STREET CUP 2, **`c9785fd9`** | 0.9 / 5.0 / 10.2 | 70 % |
| STREET CUP 2 | 2.1 / 7.9 / 15.0 | 38 % |
| PRO TROPHY 1 | 2.5 / 7.8 / 13.1 | 48 % |
| PRO TROPHY 2 | 2.0 / 8.0 / 15.3 | 34 % |
| PRO TROPHY 3 | 9.3 / 23.4 / 42.0 | 19 % |
| WORLD GP 1 | 3.0 / 10.8 / 20.6 | 21 % |
| WORLD GP 2 | 3.8 / 16.0 / 31.9 | 50 % |
| GRAND FINAL | 3.8 / 15.4 / 32.0 | 26 % |

The first build's train is reproduced (ROOKIE CUP 1: the whole field inside 1.7 s at the
flag, 97 % of neighbours within a second) and is gone: fields now open to 11–42 s. Close
pairs remain (half the neighbours within a second on some events) — that is racing, not a
train. **2b: ✓.**

**2c. A podium without every upgrade.** The sweep on the frozen ROM (all twelve events,
four processes, `field_sweep.py --frozen … --laps`, `an_sweep.py`, `logs/an_sweep.log`)
reproduces the record's §5 row exactly: **2nd on ten, 1st on STREET CUP 1 (one rescue) and
GRAND FINAL; off the road at most 8 %.** Then the driver judged, and bracketed with drivers
of my own (`e5_race.py`; `ref` reproduces the tool's lap times to the hundredth):

| event (stock car) | worse: `noline` — never leaves the line to pass | the sweep's driver | worse: `wide` — passes 22 texels out | better: `late` — brakes on all of its brakes, corners at its tyres' limit (106 % of the rivals' pace) |
|---|---|---|---|---|
| ROOKIE CUP 1 (PICO 13) | **6th** (whole field within 4.5 s) | 2nd, 1.4 s behind | **5th** (5 % off the road: the record's §8 case reproduced) | 2nd, 0.8 s behind |
| ROOKIE CUP 3 (SPARRA RS) | **6th** | 2nd | — | 2nd, 0.8 s behind |
| STREET CUP 1 (HALCYON C) | 2nd | **1st** | — | **1st by 15.8 s** |
| STREET CUP 3 (GLACIER X4) | 5th | 2nd | — | 2nd, 3.2 s behind |
| PRO TROPHY 3 (NOVALUX S) | 3rd | 2nd (3 rescues) | — | **1st by 15.8 s** |
| GRAND FINAL (AEGIR LM) | 2nd | **1st by 11.2 s** | — | **1st by 22.0 s** |

Judging the sweep's driver: it is a fair stand-in for "careful and competent" — it follows
the racing line, brakes to the line's own advised speeds with a margin (80 % of its brakes),
and passes; it is not "well executed" in the owner's sense, because it never brakes late,
never uses the tyres' last 6 %, never defends and passes clumsily (at 22 texels instead of
18 it ends up on the grass and fifth). A driver that is only a little better (`late`) wins
three of six events in the stock car by 16–22 s — PRO TROPHY 3 among them, which the record
does not list as a win. A driver that cannot pass is last on the first and third events.

So: **the top three is reachable without parts on every event for a competent driver who
passes** (2c ✓ as asked). But the bracket is wide and lopsided: STREET CUP 1, PRO TROPHY 3
and GRAND FINAL are **walkovers** for a driver slightly better than the sweep's, against the
record's "winning takes parts, or the next car"; and the first race needs the player to
overtake on the outside to podium at all (worse drivers 5th–6th; but the field is within
5 s, so a human who is passed and passes back is in it). The first race is friendly: the
podium is open in the cheapest car, and nobody wins it without parts.

*Why the estimate and the race disagree* (lap times from the sweep against
`field_estimate.lap_time` for the same car and driver, `an_sweep.py`): rivals' flying laps
are within 2 % of the estimate on SUNSET BAY, SAKURA RING and RED MESA (medians 1.001,
1.003, 1.003), 2 % *quicker* than estimated on PINE RIDGE (0.981), but **6 % slower** on NEON
HARBOR (median 1.060, up to 1.125) and slow on GRAND CIRCUIT for the bravest drivers
(MERIDIAN/ACE 1.064, AEGIR/BRAKER 1.089, HALCYON/BRAKER 1.045). GRAND FINAL's pole car
(AEGIR t1 BRAKER, designed 2.9 % quicker than the stock car) laps in 65.5 s against an
estimate of 60.2, while the stock car laps in 62.9; STREET CUP 1's (BISON STEADY, designed
2.5 % quicker) laps 78.7 against the stock car's 75.8. **The catch-up is not the cause**:
in the GRAND FINAL reference race the pole car is never 8 or more waypoints ahead of the
player (its `ease` buckets are `near` and `behind` only) — the stock car is simply quicker
than every rival there. The record's §8 explanation ("the catch-up … is the likely reason")
is wrong for GRAND FINAL (finding A5-11). Per-car lap tables for the implementer's rework:
`logs/an_sweep.log` (all twelve events, every car, estimate vs measured).

Verdict 2: 2a ✓, 2b ✓, 2c **partial** — the podium is open, but three events are walkovers
for a better-than-scripted driver, and the design's fields rest on an estimate that is 6–9 %
optimistic on two circuits (A5-11). (The two fields the owner already named are being
rebalanced beside this audit; PRO TROPHY 3 is not on that list and should be.)

### 3.3 Request 3 — "pick out of order"

*Derived invariant:* from a stock car, any part of the twenty can be the first one bought;
buying parts of one kind in any order gives the same car; nothing on the shop's screens
tells the player an order; the money spent buys what the bar preview shows.

| part | check | result |
|---|---|---|
| 3a | every part bought FIRST, on every car: 8 cars × 20 parts = 160 purchases through the menu, each from an empty mask (`e6_parts.py`, `logs/parts.log`) | ✓ 160/160: the mask is exactly that part's bit, the price taken is the ROM's (`fgt_part_tab`, BCD), the levels the page resolves are the car's ROM levels + that part's deltas, clamped 0..15; no detail strip said NEEDS or FITTED before the purchase |
| 3b | the catalogue in the ROM image: every part's `needs` byte | ✓ all twenty are $FF (`logs/e1_decode.log`) |
| 3c | stacking and the clamp, and what the race is handed | ✓ PICO + the three TYRES parts → GRP 3+2+2+3 = 10, BRK 3+1+1+1 = 6; RACE COMPOUND before WIDE WHEELS: same mask and levels as the other order; PICO + every engine/turbo/exhaust/gearbox part ("acceleration and top speed alone") → ACC 13, TOP 9; AEGIR + all twenty → every level clamped at 15 (unclamped 25/17/24/20/20). In each case the car on the grid carries the ROM's VMAX and BRAKE rows for those levels (`CAR_VMAX`, `CAR_BRAKE` read in the race) |
| 3d | words on the shop's pages over all 160 purchases | ✓ no NEEDS anywhere (`grep -c NEEDS logs/parts.log` = 0). **But** three names still read as a sequence: WEIGHT STAGE 1 / 2 / 3 (finding A5-8, LOW). The `NEEDS` string and `shop_needs` remain in the ROM as unreachable code (section 8) |
| 3e | do the prices still make a career? | **partial.** With the chains gone, five parts are now strictly dominated — another part gives at least the same level on every stat for less money (computed from the ROM's own table): SPORT ECU 1,200 (WEIGHT STAGE 1, 1,000, gives the same ACC and +1 HND); PORT + POLISH 3,800 = RACE MANIFOLD 2,600 exactly; RACE CAMS 8,500 = TURBO KIT 6,400 exactly; CLOSE RATIOS 3,200 = SPORT ECU 1,200 exactly; LIGHT FLYWHEEL 7,800 = RACE MANIFOLD 2,600 exactly. (Horsepower and kilograms differ, but the record says they are for the readout only: §1.1.) They still stack, so none is useless, but none is ever the right next buy. On a car near the clamp, parts buy nothing (AEGIR + all twenty: 98,900 credits for levels that stop at 15); the stat-bar preview shows no green, which is the only warning. Finding A5-7, MEDIUM |

Verdict: **PARTIAL** — the request (any order, focus on acceleration and top speed) is met;
the price list was not re-thought for it (A5-7), and one kind still reads as stages (A5-8).

### 3.4 Request 4 — "up to 3 save slots … initials … an input screen"

*Derived invariant:* three careers, each one only ever changed by playing it; a career is
found by the three letters its driver typed; making one cannot damage another, and a
cancelled one leaves nothing behind; losing one (a torn write, an erase) loses only it.

| part | check (`e7_saves.py` → `logs/saves.log`, 36 PASS / 1 FAIL / 10 NOTE; `uninit_mrep.py`; `e7b_oldsave.py`) | result |
|---|---|---|
| 4a | three careers written (AAA, MID, ZZZ); a purchase, an option change and SAVE in the middle one | ✓ slots 1 and 3 byte-identical before and after; slot 2 = the live block; no byte of cartridge RAM outside the 192-byte claim written |
| 4b | a whole race run from slot 2, through the results page | ✓ the prize and progress land in slot 2 (credits 1,300 → 2,800, progress 0 → 1, `US_SLOT` 1); slots 1 and 3 byte-identical |
| 4c | power cycle | ✓ DRIVERS lists `1 AAA`, `2 MID`, `3 ZZZ`; slot 1's car and purse in the detail strip |
| 4d | erase: Y once, then each of UP, DOWN, LEFT, RIGHT, B, X, L, R, SELECT, then Y | ✓ for all nine: the question is taken back and the next Y asks again; nothing erased. Y held a second asks once. Y together with DOWN twice: nothing. Armed, then Y+LEFT: not erased. A page change (armed on slot 1, into slot 3's NEW DRIVER and back): the next Y asks again |
| 4e | erase takes only its slot | ✓ slot 3 erased by two Ys: its magic and sum zeroed, the other two slots untouched |
| 4f | torn / tampered slot 2 (a bit flipped in credits; torn after 20 bytes with another career's tail; magic gone; all $FF) | ✓ in each case slot 2 reads NEW GAME and slot 1 loads byte for byte |
| 4g | a slot with a valid checksum and nonsense inside (99,999,999 credits, initials outside A–Z, every option bit, current car an empty garage slot) | ✓ shown as `---`, opens on HOME with NO CAR, no uninitialised read on that walk |
| 4h | a new driver abandoned with B | ✓ not one byte of cartridge RAM changed |
| 4i | initials: two seconds of LEFT held, then LEFT+RIGHT; RIGHT held across a cursor move | ✓ the letters stay A–Z (`ZAA`→`GAA`; `KIA`); left of A is Z and right of Z is A (the suite's test, re-run green) |
| 4j | the pages at the extremes (full garage of AEGIRs with every part and 99,999,999 credits; a career with no car) | ✓ text inside the panels; HOME of the rich career likewise |
| 4k | START pressed from the title's first frames, every other frame, until HOME | ✓ HOME after 35 frames with slot 1's own 64 bytes, `US_SLOT` 0 (`uninit_mrep.py` (c)). (The FAIL line in `saves.log` is my script's: it hammered START for 150 frames and so went on through RACE and EVENTS into a race — START accepts on every page. Re-done correctly in (c).) |
| 4l | START with RIGHT (or LEFT) held from the title into DRIVERS | the right page, but the core reports an uninitialised read of `US_MREP` (finding A5-6; section 8) |
| 4m | a REAL first-release save: the `c9785fd9` ROM run on an unformatted battery, a car and a part bought, its cartridge RAM dumped (bytes 48..63 of its block are zero) and given to the audited ROM | ✓ DRIVERS lists `1 ---`, the detail shows its SPARRA RS and 1,300 credits; opened, the block is the old 64 bytes exactly; OPTIONS shows KM/H and AUTO; changing an option re-saves it in place (initials stay 00: still `---`) and slots 2, 3 are untouched; it survives a power cycle. The record says so (§6 table: "a save from the first release taken as driver 1"); nothing in the game does, and an old career can never be given initials |
| 4n | is there a way from HOME back to DRIVERS? | no: B, SELECT, X, L, R, Y on HOME do nothing (`mp_back` for HOME is 255). Changing driver takes a reset (finding A5-9, LOW) |

Verdict: **VERIFIED** for what the owner asked (three slots, initials, an input screen);
A5-6 and A5-9 are polish. (The NEW DRIVER controls are being reworked beside this audit;
see the brief: up/down for the letter, left/right for the position.)

### 3.5 Request 5 — options: km/h ↔ mph, manual vs automatic, TYRES → TIRES

*Derived invariant:* with mph chosen, every speed the game shows is in mph and says so,
and the game spells the word TIRES wherever it would have said TYRES; with manual gears
the gear is the player's, one press is one gear, the buttons are said on the page, and
nothing about the box can leave the car stuck; both choices belong to the career.

| part | check | result |
|---|---|---|
| 5a | the HUD number over the whole range: an AEGIR LM with every part (the fastest car the game makes, 373 km/h), a full acceleration run and braking back down, 2,400 frames per unit (`e8_options.py hud`, `logs/opt_hud.log`) | ✓ km/h: 300 distinct readings 0..373, every one equal to ⌊speed·60/256⌋ of the tick it shows, 0 mismatches. mph: 209 readings 0..231, every one equal to ⌊km/h·159/256⌋, 0 mismatches. Against an independent conversion: of the integer km/h, ⌊k·0.621371⌋ differs at 19 of 374 values, always by −1 (66, 103, 132 … km/h); of the true speed, the reading is 0 to 1.6 mph low (two floors in a row). Never high. LOW, not filed: the convention is the game's |
| 5b | the label | ✓ `KM/H` / ` MPH` on HUD row 2 (`logs/opt_slots.log`, `shots/*_hud.png`) |
| 5c | every place a speed unit or TYRE/TIRE can appear: every page's text layer in each unit (HOME, GARAGE ×4, DEALER ×8, TUNE SHOP ×20, EVENTS ×12, OPTIONS, the HUD) — `e8_options.py words` — plus screenshots of the shop, garage, dealer, options, DRIVERS and the HUD (`shots.py`, `shots/`), plus a search of the whole ROM image for `TYRE`, `TIRE`, `KM/H`, `KPH`, `KMH`, `MPH` (`logs/e1_decode.log`) | ✓ the only speeds on screen are the HUD's; the only TYRE on screen is SPORT TYRES in the shop, which reads SPORT TIRES in an mph career. The stat labels are ACC TOP GRP BRK HND (seen in the pictures; no art says TYRES). The ROM holds one more `TYRES`: the category name in `fgt_cat_names`, which no code references (no category is ever drawn). The options page's own hint `MPH ALSO SPELLS IT TIRES` is shown in both units, as it should be |
| 5d | km/h ↔ mph and manual ↔ auto belong to the career (`e8_options.py slots`) | ✓ slot 1 set to MPH + MANUAL; a new career started in slot 2 right after slot 1 was shown has `KM/H, AUTO`, its HUD says KM/H and R does nothing in its race; after a power cycle slot 1 still has both and its HUD says MPH and R changes gear |
| 5e | R / L because Y is the brake — said on the page? | ✓ the OPTIONS detail strip reads `MANUAL: YOU CHANGE GEAR` / `L: DOWN   R: UP` (picture `shots/mph_options_gears.png`). X and Y: Y is the brake and A is now the handbrake; X is free, but a pair was asked for |
| 5f | one press, one gear (`e8b_held.py`, `logs/held.log`; the suite's two tests) | ✓ R held two seconds: 1 → 2; L held two seconds: 2 → 1; R and L in the same frame: no net change. PAL: section 5 |
| 5g | the limiter and labouring (`e8_options.py manual`) | ✓ first gear, throttle held 200 ticks: 15.8/64 of top speed (the gear tops out at 17/64), on the limiter on 47 of the last 60 ticks, the rev step at 22–23 of 23. Into fifth at 220: `US_MPULL` 2 (pull quartered), rev steps 2..4 |
| 5h | the start lights, a pause, a rescue, the finish | ✓ three presses of R during the countdown: still first; two presses while paused: nothing; SELECT at speed in fifth: back on the line at rest, still in fifth (as the record says), 56 / 112 / 219 after 1 / 2 / 4 s on the road, not rescued again. After the flag the box is the car's own: the car ran home in fifth at 768–782 with the shifter still being pressed — not stuck. **On grass or sand it is different**: from rest in third or higher a PICO is rescued 1.48 s after the throttle opens, while moving forward on open ground (finding A5-2; section 5) |
| 5i | the HUD's gear is the gear in use | ✓ a whole manual race (PICO, ROOKIE CUP 1, a line driver changing up on the limiter and down when labouring, 34 presses): the HUD cell was this frame's or one of the two previous frames' gear on all 7,490 frames. Automatic: the suite's HUD test, re-run green |
| 5j | the engine note follows a manual box | ✓ the sound feature's input (`US_REV`, which `fgt_snd` adds to `SFX::engine_00` for each grain): on the limiter 23 (top); one press of R at the limiter → 21, falling to 17, 15 as second takes over; into fifth from low speed 2..4 |

| 5k | no bonus (or penalty) for changing gear yourself | ✓ the same no-passing line driver on ROOKIE CUP 1: manual 7,491 frames, automatic 7,486 (both sixth — that driver cannot pass) |
| 5l | the same race on a PAL console with a manual box | **✗** the race diverges from NTSC's (section 5.1, finding A5-1, HIGH) |

Verdict: **PARTIAL** — 5a–5k are as asked; a manual career on PAL does not run the race
NTSC runs (A5-1); one consequence of manual gears (A5-2) is filed under the rescue; the
hold-to-toggle on OPTIONS strobes (A5-10).

## 4. Falsification

Ten one-line plants (`falsify.py`, `logs/falsify.out`, per-plant logs `logs/falsify_P*.log`),
done after the test re-run, the gates and every probe that reads `build/` had finished;
no test process ran meanwhile. (My race and steering scripts were still running on the
**frozen copy** — they never read `build/` or anything `make` writes — so the plants could
not reach them.) For each: the exact line was checked, replaced, `touch main.asm && make
forge_gt`, the named test run with `-k`, the file copied back from a byte copy, `cmp`-ed,
`git diff` on the file checked empty, rebuilt, and the ROM's md5 checked against the frozen
one before the next plant.

| # | test | plant (file:line, old → new) | re-creates | result | why it failed |
|---|---|---|---|---|---|
| P1 | `test_holding_the_d_pad_is_an_arc…` | fgt_race.asm:1206 `sbc #FGT_SLIP_FREE` → `sbc #(FGT_SLIP_FREE / 2)` | a held d-pad scrubs speed again | **1 failed** | "model 0: holding the d-pad took the car from 154 to 149 km/h" |
| P2 | `test_every_tick_follows_the_rows…` (mirror) | fgt_race.asm:1312 `sec` → `clc` (the handbrake's drag one unit too strong) | the handbrake rate one out | **10 failed** | "tick 324 … the model gives SPD 54, the ROM 53" (every set) |
| P3 | `test_three_drivers_keep_three_careers` | fgt_save.asm:35 `cmp #FGT_SLOTS` → `cmp #0` | every slot reads and writes slot 0 | **1 failed** | DRIVERS listed `JRX` in all three rows |
| P4 | `test_erasing_a_driver_is_asked_twice…` | menu.asm:2171 `beq :+` → `bra :+` | one press of Y erases | **1 failed** | "SURE? Y: ERASE" never shown; the slot was gone |
| P5 | `test_options_are_kept…_respells_the_tyres` | menu.asm:2408 `ldy #.loword(::fgt_part_names_us)` → `…fgt_part_names` | the US table never selected | **1 failed** | the mph shop's names ≠ the TIRES list |
| P6 | `test_the_hud_speaks_the_careers_unit…` | fgt_hud.asm:516 `sbc z:HD_T ; * 159` → `sbc #0 ; * 160` | the mph factor 0.6 % high | **1 failed** | "speed 173 (40 km/h) reads 25, not 24" |
| P7 | `test_manual_gears_run_to_the_limiter…` | fgt_race.asm:1245 `bmi @coast` → `nop` | no limiter | **1 failed**, but not for the reason planted: with the branch gone, `US_MPULL` = $8000 reaches the labour loop as a count of 32,768 halvings, the frame runs long and the test's press is lost ("one press of R was not one gear"). Hence P7b |
| P7b | same | fgt_race.asm:2165 `lda #$8000` → `lda #0` (the limiter never set) | no limiter | **1 failed** | "gear 1: 586 is past the top of the gear (262)" |
| P8 | `test_one_press_of_the_shifter_is_one_gear_on_either_console` | fgt_race.asm:764 `bne @noshift` → `nop` (the catch-up tick's guard) | PAL's second tick takes the press again | **1 failed** | "pal: presses of R a frame apart in phase moved the box [1, 1, 2, 1, 1, 1, 1, 2, 1, 1] gears" |
| P9 | `test_a_car_pinned_against_a_barrier…` | fgt_race.asm:1641 `lda a:CAR_STUCK, x` → `lda #0` (the leak becomes a clear) | the stuck count cleared by a creeping car | **1 failed** | "fifteen seconds of driving at a barrier and no rescue" |

Every test went red on its plant, and (apart from P7, explained) for the reason it exists.
At the end (`falsify.out`): `git status --short` shows only `?? docs/audit/forge_gt-audit-5.md`
and `?? docs/fgt/dx_paper_cuts_audit5.md`; `git diff --stat` is empty; `build/forge_gt.sfc`
is `dcb6ac0faff8127a3f8a29a5461f0f6e`.

What falsification cannot show: the suite has **no** test to plant against for the
catch-up, the excursion cost, the fields' outcome, or PAL identity under manual gears
(finding A5-1 is exactly such a regression, and the suite is green on it).

## 5. Regression check of what the earlier round verified

This round touched the race kernel (grip, pad, speed, AI, rescue count, engine), the HUD,
the menu, the save and the title's hand-off. What I re-ran, and why each could have moved:

### 5.1 PAL / NTSC tick-for-tick identity (§4 of the record) — **broken for manual gears**

Audit-2/3's method (`region_ticks.py` → my `e9_region_ticks.py`, compared by
`e9_region_cmp.py` and `region_cmp2.py`). What I changed in the script: the boot now goes
through DRIVERS (the tree's `play.Career.boot_to_home` does that — nothing to change);
`set_options(manual=True)` for the manual pads; `AITOP`, the gear and `US_MPULL` recorded
too; 1,500 ticks; HALCYON C. As in audit-3, `CF_PROG` (the along-the-line measure, taken on
a different tick on a two-tick frame by design) is counted separately.

| run | common ticks | every car's state except `CF_PROG` | busiest frame NTSC / PAL | dropped |
|---|---|---|---|---|
| ROOKIE CUP 1, B + RIGHT, automatic | 1,251 | **identical** (PROG differs on 4,814 tick × car) | 217/262 · 270/312 | 0 / 0 |
| STREET CUP 1, B + RIGHT, automatic | 1,251 | **identical** | 219/262 · 274/312 | 0 / 0 |
| ROOKIE CUP 1, B, **manual** (first gear, on and off the limiter) | 1,251 | **differs**: player's speed on 908 ticks (by up to 9/256 texel a tick), X, FX, … and every rival behind it | 208 · 266 | 0 / 0 |
| ROOKIE CUP 3, B + RIGHT, **manual** | 1,251 | **differs**: player's speed by up to 136/256, heading, waypoint, lap | 220 · 274 | 0 / 0 |
| ROOKIE CUP 3, B, **manual**, third gear from the green (labouring, then the limiter) | 1,251 | **differs**: speed by up to 60/256 | 205 · 256 | 0 / 0 |

Where it starts (ROOKIE CUP 1, manual): tick 316 is the same on both; PAL shows no tick 317
(a two-tick frame) and at tick 318 NTSC has `US_MPULL` = $8000 (on the limiter, no pull) and
speed 259 while PAL has `US_MPULL` = 0 and 253. The cause is in the code: `US_MPULL` is
computed by `fgtr_engine`, and `fgtr_engine` is the "rev model" that §4 says the first of a
PAL frame's two ticks leaves to the second (`fgt_race.asm:656-659`: `and #FGT_SUB_FIRST /
bne :+ / jsr fgtr_engine`) — but `fgtr_speed` now reads `US_MPULL` on every tick
(`fgt_race.asm:1243-1265`). So on PAL one tick in five pulls with the previous frame's
limiter/labour state. A picture-side routine has become an input to the physics.
**Finding A5-1 (HIGH: the record's §4 claim "the race itself is tick-for-tick the same on
either console" is false for a manual career; the round's PAL test checks only that a press
is one gear).** The divergence is small per tick but compounds into a different race.

### 5.2 Frame cost

The HUD draws one more cell (the gear), the kernel does more per rival (the driver cap,
the catch-up) and per tick (the handbrake, the shifter). Re-measured with the tree's own
probes on the frozen ROM, each under both regions:

| probe | NTSC (of 262) | PAL (of 312) | record §5 (this round's row) |
|---|---|---|---|
| `tests/fgt_region_probe.py` — busiest frame at the start, full grid | **230** (87.8 %) | **280** (89.7 %) | 230 / 280 ✓ |
| same — ten SELECT presses in the pack on two circuits, forty frames after each | **231** | **275** | 231 / 275 ✓ |
| `tools/fgt/rescue_load.py` — a car held on a barrier until rescued, five nudges | **201** (76.7 %) | **242** (77.6 %) | 201 / 242 ✓ |
| my region runs (5.1), 1,500 ticks from the grid, ten runs | 205–220 | 256–274 | — |
| the probe's other outputs | countdown 3.33 s / 3.34 s; distance in 5 s 613.0 on both; heading turned in 2 s 20,451 on both; clock 7.0 s against 6.99 / 7.00 real s; no frame dropped anywhere; the shifter's ten one-frame presses `[1]*10` on both | | ✓ |

Every number in the record's new §5 row reproduces exactly. No frame in any run here
reached 90 %. The record is right that the first round's harder searches (every 4th/6th
frame) were not repeated: neither did I, so "no frame over 95 %" stands on the cases run,
not on a search. VBlank work (profiling image assembled into scratch, `relink_prof.sh`,
md5 `4c4cacc7…`, so the tree's `build/` was never rebuilt with `-D FGT_PROFILE`):
`tools/fgt/vblank_probe.py` (wrapped to load that image, `vblank_prof.py`): 2,400 frames
of each of three events with a SELECT every 400 — the hook returned by line 254 at the
latest on NTSC (VBlank 225..261) and 255 on PAL (225..311); no frame ran into the picture
on either. The record's row ("ends by line 254") holds on NTSC; PAL is a line later.

### 5.3 Rescues: never gain ground; the leaking count against slow driving

The suite's three rescue tests (pinned car, SELECT on the grid and at speed, holding the
brake is not being stuck) re-ran green, and the pinned-car test was falsified with the
leak turned back into a clear (P9). The slowest legitimate driving I could set up, from
rest, throttle held, 6 s (`e9c_slow.py` from the grid's surroundings, `e9e_slow_open.py`
with the car put on open ground with 120 texels of the same surface ahead):

| case (PICO 13, the slowest-accelerating car) | STUCK peak (rescue at 90) | rescued? |
|---|---|---|
| automatic, road, from the grid | 19 | no |
| BISON V8, full lock held from rest, road | 13 | no |
| manual, road, third / fourth / fifth from rest | 70 / 70 / 70 | no (a quarter texel a tick at about 1.2 s) |
| automatic, open grass, from rest | 36 | no |
| automatic, open sand, from rest | 34 | no |
| manual, open grass, second from rest | 70 | no |
| **manual, open grass, third or fifth from rest** | 89 | **yes, at 1.48 s**, moving forward, no wall |
| **manual, open sand, third or fifth from rest** | 89 | **yes, at 1.48 s** |
| after a SELECT rescue in fifth, on the road (`e8_options.py manual`) | — | no: 56 / 112 / 219 at 1 / 2 / 4 s |

The leak itself behaves as the record says (a moving car's count stays low); what rescues
the crawling car is the older rule, a speed under a quarter texel a tick, which manual gears
now make reachable on grass and sand (A5-2). Whether that rescue gains ground: it puts the
car on the line at the last waypoint not ahead of it — the rule audit-3 verified and the
suite still pins — so it is not a short cut, but it is a teleport the player did not ask
for. (In the whole races of this audit the player's car was rescued 4 times in the 12 sweep races
and 3 times in my 30 other whole races — all on NEON HARBOR, the walled circuit, in the
scripted drivers' traffic: STREET CUP 1 once, PRO TROPHY 3 three times, the same race in both
counts. None was a crawling car.)

### 5.4 Uninitialised reads and the music on the new pages

- The suite's walk (now through DRIVERS, NEW DRIVER, OPTIONS) re-ran green; my walks
  (`e9d_pages.py`: LEFT held from the title into DRIVERS; an erase; NEW DRIVER with held
  repeat, abandoned and restarted in slot 2; the dealer; OPTIONS by left/right; a manual MPH
  race through a shift, a SELECT rescue and the handbrake; a slot with nonsense inside):
  the harness's query found nothing — but the core printed an uninitialised read of
  `US_MREP` whenever LEFT or RIGHT was held into the menu (A5-6), which the query cannot see.
- Music (`e9d_music.py`): the sum of the music voices' volumes stayed at 181 through
  DRIVERS → NEW DRIVER → a letter turned → B → NEW DRIVER → START → HOME → OPTIONS → an option
  saved → HOME: not a dip. The suite's audio module (with its new `pick_driver` lines) re-ran
  green.

## 6. Test-surface check

For each test in the implementer's §4 table: does it read the output it names, against
something the engine did not compute, across the state cycle its name claims? (Read in the
test source; the falsification column is section 4.)

| test | output read | independent of the engine? | state cycle | verdict |
|---|---|---|---|---|
| `test_holding_the_d_pad_is_an_arc_at_the_tyres_limit_not_a_slide` | position, heading, travel direction, speed per tick (work RAM); the path's curvature from positions | yes for the arc (the tyres' limit is `CAT.a_lat` of the generator's formula, compared with curvature measured from positions) and the speed (entry vs slowest) | launch → held turn; **release is not exercised** (70 ticks of lock, nothing after) | **partial.** The name's "not a slide" is read on the car. The owner's "the tires squeal" is not read at all: the test asserts the squeal threshold by **grepping the sound feature's source text** (`"FGSN_SQUEAL_SLIP   = FGT_SLIP_HOLD + " in snd`) and the lead ≤ the held angle — the sound feature's state and the audio CPU are never read. One circuit (the oval of event 2) and three cars |
| `test_braking_into_a_corner_is_not_a_slide` | lead, speed | yes (a straight-line brake run as reference) | brake + lock for 30 ticks; no release | ✓ |
| `test_the_handbrake_starts_a_slide_and_letting_it_go_ends_it` | lead, speed | yes (a held-d-pad run as reference) | grip → slide → recovery | ✓ (squeal on the handbrake, again, not read) |
| `test_every_tick_follows_the_rows_the_cars_parts_select` (mirror) | every field of the player's car each tick vs `tests/fgt_model.py` | the model is a second implementation (it reads the generator's constants, not the kernel's) | ten car/part sets, ~390 ticks each, the exercise includes A | ✓ (falsified, section 4) |
| `test_fgt_tools.py` catalogue asserts | the generator's tables (Python) | — | — | ✓ for what it says (`needs == -1`; ≥ 3 cars/tunes, ≥ 4 drivers, distinct paints per field). **Nothing reads lap times, place, or passability** |
| `test_parts_are_bought_in_any_order` | save block mask, credits, page text, `US_LV` | yes (catalogue arithmetic) | three parts on one car (last-first) | ✓; narrow (my 160-purchase walk, 3.3, covers the rest) |
| `test_three_drivers_keep_three_careers` | cartridge RAM (three slots, byte for byte), DRIVERS text in VRAM, the live block | yes (`believed()` re-derives the magic/checksum rule from the record) | new → buy → power cycle → second career → power cycle → read back | ✓ (falsified) |
| `test_erasing_a_driver_is_asked_twice_and_takes_only_that_one` | cartridge RAM, text | yes | ask → DOWN cancels → ask → confirm → power cycle | ✓; "any other press" is tried with DOWN and UP only (I tried nine buttons and a page change: 3.4 4d) (falsified) |
| `test_initials_turn_round_the_alphabet_and_b_abandons_the_new_driver` | the block's initials, text, cartridge RAM | yes | wrap both ways, held repeat, abandon, restart, START | ✓ |
| `test_options_are_kept_with_the_career_and_mph_respells_the_tyres` | options byte (WRAM, SRAM), the shop's twenty names as text | yes (`replace("TYRE","TIRE")` on the generator's names) | on → power cycle → off | ✓ for the shop; the HUD's unit is the next test's (falsified) |
| `test_the_new_pages_text_stays_inside_the_panels` | every glyph cell | yes (panel rectangles) | each page, each cursor row | ✓ |
| `test_the_hud_speaks_the_careers_unit_and_shows_the_gear` | digit sprites (OAM), text row 2 (VRAM) | yes for the number (`kmh*159//256` from the car's speed in Python); the gear cell is compared with `US_GEAR`, i.e. with the engine's own variable | km/h and mph; an acceleration run of a PICO, ~0–180 km/h | ✓ for its range; the range is half the game's (my run, 3.5 5a, covers 0–373). Falsified with a 0.6 % factor error |
| `test_manual_gears_run_to_the_limiter_and_a_press_is_one_gear` | speed, gear per tick | yes (`GEAR_FROM` thresholds) | 1 → 5 → 1, presses two frames long | ✓; a HELD R is not tried (I did: 3.5 5f) (falsified) |
| `test_too_high_a_gear_labours_and_too_low_a_gear_holds_the_car_back` | speed | ratios between runs | rest → sprint; fast → change down | ✓ |
| `test_an_automatic_career_ignores_the_shoulder_buttons` | speed and gear per tick, two runs | run-vs-run | — | ✓ |
| `test_one_press_of_the_shifter_is_one_gear_on_either_console` | gear after a one-frame press at ten frame phases, each region | yes | — | ✓ (falsified) |
| `test_a_car_pinned_against_a_barrier_is_put_back_on_the_racing_line` (repaired) | positions per tick, `US_EV` | yes | drive → pinned square → rescued → away | ✓ (falsified) |
| `test_the_minimap_is_the_circuit_and_each_dot_sits_on_it` (repaired) | OAM dots | yes | skips ten frames after a rescue, asserts it skipped few | ✓ |

**Requests with no test that would fail if they regressed:**

- **1b, "the other cars are gone"** after running wide: nothing measures what an excursion
  costs against the pack. `test_grass_holds_the_car_to_its_cap…` reads the cap from the
  generator (`CAT.GRASS_CAP`), so it follows the number wherever it goes — a return to the
  first build's 1.7 would pass.
- **The catch-up**: no test reads it at all (`grep -n CATCH tests/` finds nothing). It could
  be removed, inverted (rivals behind the player sped up — the thing the owner did not want)
  or made to stall a leader, and the suite would stay green.
- **2, the fields**: nothing reads a lap time, a gap or a finishing place of the stock class
  car. The only whole-race podium test drives a **HALCYON C** (an 18,500 car, two classes up)
  in the first event (`test_a_podium_pays_the_purse…`), so a first race made unwinnable in
  the PICO 13 the player owns at that point would pass; so would a field that is a train
  again, as long as it has three cars and four drivers on paper.
- **1a, the squeal**: as above, a source grep, not the sound.
- **3e** (prices) is a design question no test should pin; noted only.

Finding A5-5 (MEDIUM) collects these.

## 7. Claims check

Every number and statement the design record gained or changed in this round
(`git diff c9785fd9 -- docs/fgt/design.md`), and the implementer's report against the diff.
**V** verified, **NV** not verified (and why), **W** wrong.

| where | claim | how checked | |
|---|---|---|---|
| §1 table | twenty parts in nine kinds, bought in any order | ROM `fgt_part_tab` (all `needs` $FF); 160 first purchases (3.3) | V |
| §1 table | three careers on battery RAM, each under its driver's initials | 3.4 | V |
| §1 table | five rivals a race: a car (model, tune step, paint) and one of nine drivers | ROM `fgt_event_tab` (driver byte per rival), `fgt_driver_tab` (nine records) | V |
| §1 Controls | A handbrake; manual R up / L down; on DRIVERS Y erases, asked twice | code (`fgtr_pad`, `file_erase`); 3.4 4d, 3.5 5f | V |
| §1 On screen | speed in km/h or mph; the gear's number at the rev bar's end | 3.5 5a, 5b, 5i; `shots/mph_hud.png` | V |
| §1 The loop | Title → DRIVERS → HOME (race, garage, dealer, tune shop, options, save) | ROM `fgt_home_names`; `title.asm` hands off to `FGT_PAGE_FILE` | V |
| §1.1 | on the road, on the pedals alone, slip is held to 4° and costs nothing | constants `FGT_SLIP_HOLD = FGT_SLIP_FREE = 728` (4.0°); measured: max slip with the d-pad and throttle on the road 728, except for the few ticks after coming back from grass (a slide closing) — up to 1,200; speed falls on 0–5 ticks of 1,000–1,400 held ticks per 90 s run, all of them those ticks (3.1) | V |
| §1.1 | a bend tighter than the GRIP row allows is taken wide — understeer is the whole penalty | measured (3.1): yes, and on PINE RIDGE a flat-out held d-pad now leaves the road for 19–32 % of the run | V (with the cost noted in 3.1) |
| §1.1 | the first build's held d-pad "cost ten times what the engine could give back" | not measured as a ratio; `c9785fd9` measured: 623–929 ticks of speed loss per 90 s, up to 32/256 texel a tick lost in one tick (3.1) | NV (the direction is confirmed) |
| §1.1 | handbrake: slip to 28°, scrubbing, **squealing and smoking past 4°** | scrub past 4° (`FGT_SLIP_FREE`); squeal and smoke start at `FGSN_SQUEAL_SLIP = FGT_SLIP_HOLD + 180` = 908 units = **5.0°** (`fgt_snd.asm:20`, `fgt_fx.asm:126`). Positive control: on the handbrake the sound feature queues squeal grains (33 in 60 s, PINE RIDGE) | W (by a degree; LOW, not filed) |
| §1.1 | nose 1.5× on the handbrake, drag at half the brakes, slide closes 1.5°/tick | code; `FGT_SLIP_BACK` = 273 = 1.4996°; the mirror test (falsified with the drag one unit out) | V |
| §1.1 | grass / sand caps 2.2 and 1.4 texels a tick = 132 / 84 km/h | `FGT_GRASS_CAP` 563, `FGT_SAND_CAP` 358 (`logs/e1_decode.log`); ×60/256 = 131.9 / 83.9 (the HUD would show 131 / 83) | V |
| §1.1 | "run wide and the pack is still in sight" | 3.1 (excursions): the car ahead within 0–2.6 s after every rejoin | V |
| §1.1 Rescue | the count leaks: a moving tick takes eight off | code `FGT_STUCK_BACK = 8`; the pinned test (falsified with the leak removed) | V |
| §1.1 Rescue / fgt_race comment | "a car that is really driving moves a texel at least every fourth tick and its count stays at nothing" | **W for slow driving.** The count's first rule (a speed under a quarter texel a tick) is untouched by the leak, and manual gears made it reachable: a PICO from rest in third gear or higher on open grass or sand crawls forward and is rescued at 1.48 s (`logs/slow_open_0.log`; finding A5-2). Automatic from rest on open grass: count peaks at 36 | W |
| §1.1 Parts | WIDE WHEELS moves the car two GRIP rows up; parts of one kind add up; a level stops at 15 | ROM deltas; 3.3 3c | V |
| §1.1 Manual | the auto box: second from 17/64, third 29, fourth 41, fifth 53 | ROM `fgtr_gear_tab` decoded: first index of each gear 0, 17, 29, 41, 53 | V |
| §1.1 Manual | limiter above the gear; labouring halves the pull per gear too many, twice at most | code; 3.5 5g (`US_MPULL` 2 in fifth from 220; limiter 47 of 60 ticks) | V |
| §1.1 Manual | "no bonus for changing gear yourself" | the same scripted driver on ROOKIE CUP 1, manual (changing up on the limiter, down when labouring) 7,491 frames vs automatic 7,486 (`logs/opt_manual.log`) | V |
| §1.1 / §4 | a press is one gear on either console | 3.5 5f; region test re-run; falsified (section 4) | V |
| §1.2 Drivers table | nine drivers' corner and top-speed shares | ROM `fgt_driver_tab`: corner 133, 128, 124, 119, 114, 131, 116, 123, 110 /128 = 103.9, 100, 96.9, 93.0, 89.1, 102.3, 90.6, 96.1, 85.9 %; top 255, 253, 248, 243, 236, 241, 255, 238, 228 /256 = 99.6, 98.8, 96.9, 94.9, 92.2, 94.1, 99.6, 93.0, 89.1 %. Every entry is the table's to the rounding shown, except ACE and SPRINTER's "100 %", which the byte cannot hold (255/256 = 99.6 %; the generator clamps `min(255, …)`) | V (rounding) |
| §1.2 The field | designed with `field_estimate.py` from the game's own tables: one rival ~3 % quicker, then +2.6, +4.8, +7.2, +10 %; no twins; quickest on pole, slowest ahead of the player | `field_estimate.py --design` reproduces the ROM's twelve fields exactly (`logs/field_estimate_design.log` vs `gen_game_data.EVENTS` vs the ROM decode); leaders −2.3 … −3.5 %, second cars +2.1 … +3.7 % | V |
| §1.2 The field | nobody but the leader within 2 % a lap or above 97 % of the stock car's top speed | estimate: yes. ROM (AITOP = VMAX·share/256 from the ROM's own tables, `logs/e1_decode.log`): the highest non-leader is 96.9 % (STREET CUP 3) | V (as a design rule; see the next row for what it is worth) |
| §1.2 The field | "A clean drive in the unmodified car is meant to be a podium; winning takes parts, or the next car" | the sweep: 2nd on ten, **1st on two** (3.2). My bracketing drivers: a slightly better driver wins three events by 16–22 s (3.2) | **W** (A5-11) |
| §1.2 Catch-up | ≥ 8 waypoints ahead (about 400 texels) eases by 1/16, ≥ 24 by 1/8; nobody behind is sped up; a leader the player closes on stops easing; rivals buy no parts | code (`fgtr_ai`, equates 8, 24, shifts 4, 3); measured: far rivals at exactly 7/8, mid at 15/16 of their caps (3.1) | V |
| §3 | three 64-byte slots at s × 64, own magic and checksum each; written on purchase, option, result | 3.4 (purchase, option, SAVE, result observed; sale and change of car by the suite's garage test) | V |
| §3 | DRIVERS reads each slot into the live block; A plays, Y erases (asked twice; any other press takes it back) | code; 3.4 | V |
| §3 | NEW DRIVER: left/right turn the letter (held, repeats), A next, START begins; nothing written until then; B leaves the slot empty | 3.4 4h, 4i | V |
| §3 | OPTIONS: HUD km/h × 159/256 and MPH; the shop's names from a table where TYRES are TIRES | 3.5 | V |
| §4 | the second tick of a PAL frame takes no edge input: a rescue, or a gear | region test, falsified (section 4) | V |
| §5 new row | frame costs on this build (start 230/262, 280/312; SELECT presses 231, 275; barrier 201, 242) | `fgt_region_probe.py`, `rescue_load.py`, both consoles: 230 / 280, 231 / 275, 201 / 242 exactly (5.2) | V |
| §5 new row | the sweep: 2nd on ten, 1st on STREET CUP 1 (rescued once, still won) and GRAND FINAL; never off the road more than 8 %; the estimate says 2nd on all twelve | my sweep on the frozen ROM reproduces every place, every off-road share and the rescue counts (3.2); `field_estimate.py` says "about 2" on all twelve | V |
| §5 text | "nobody has looked for why the PAL start got cheaper" | said, not claimed | — |
| §6 table | module counts 30, 26, 22, 16, 6, 8, 11, 170 | section 2 | V |
| §8 | the podium claim rests on a scripted driver; at PASS_OFF 22 it finishes fifth on SUNSET BAY | `race_0_wide`: 5th, 5.1 % off the road (3.2) | V |
| §8 | the stock car wins two events; "the catch-up … is the likely reason" | **W** for GRAND FINAL, not shown for STREET CUP 1 (no reference race there): 3.2 | **W** (A5-11) |
| §8 | no slipstream; manual gears bare; a rescue leaves the gear | code; 3.5 5h | V |

**The implementer's report against the diff.** Everything in `git diff c9785fd9 --stat`
is accounted for by the report's §2 table or its §4 test list, except: `tools/fgt/play.py`
(the harness's DRIVERS-page boot, `pick_driver`, `set_options` — needed by every test),
`tests/fgt_region_probe.py` (the shifter probe the region test reads), the audio tests'
`pick_driver` lines, `README.md` and `docs/09_feature_register.md` (prose), and
`fgtr_engine`'s `bra` → `jmp` (range). One unmentioned *behaviour*: `FGSN_SQUEAL_SLIP` is
also the smoke threshold (`fgt_fx.asm:126`), so the round moved the smoke from 1.6° to
5.0° of slip too — consistent with the record's "tyres smoke in a slide". Nothing changed
that the report hides.

## 8. Width and memory discipline

Read: `git diff c9785fd9 -- '*.asm' '*.inc'` (`--numstat`: fgt_race +364/−47, menu +441/−8,
fgt_save +91/−26, fgt_hud +47/−1, main +26, forge_gt.inc +16/−3, fgt_snd +3/−1, title +1/−2). Every case below was
read against the runtime width at that instruction, not the annotation. Where a case is
a behaviour, the emulator evidence is cited.

| site | class | verdict |
|---|---|---|
| `fgtr_arm` driver record: `phy` … `lda GR_DRV,y / and #255 / asl / pha` … `jsr fgtr_stats` … `ply` … `ply` | stack balance across a call | balanced: two 2-byte pushes (A16, I16), two 2-byte pulls; nothing toggles X width between them. `txa / asl×3 / tay` is car×2×8 = the new 16-byte `GR_REC` (asserted at the file head, `.assert GR_REC = 16`) |
| `fgtr_arm` driver multiply: A8 window, `lda fgt_driver_tab+0,y` / `lda CAR_AISPD,x` (low byte) → `$4202/$4203` | 8-bit read of a 16-bit field | harmless: `CAR_AISPD` is 170..247 (ROM AISPD table, `logs/e1_decode.log`), so the low byte is the value; the product is read in A16 after `xba/xba/nop` (8 cycles, as the kernel's other multiplies), `lsr×7`, clamped to 255, stored as a word. Second multiply re-uses `$4202` (WRMPYA keeps its value: fullsnes) — `(lo·s>>8) + hi·s` is exactly ⌊VMAX·s/256⌋. Checked on the emulator: every rival's `CAR_AITOP` in the race scripts (`race_*.json`, field `aitop`) equals ⌊VMAX[lv]·share/256⌋ from the ROM's own tables (section 3.2) |
| `fgt_driver_tab` / `fgt_event_tab` read with `a:` (DB-relative) | long read with an assumed bank | the kernel and the menu both read the catalogue with absolute addressing, as `fgt_event_tab` already was; the driver values the cars carry on the emulator are the table's (above), so DB is the table's bank on that path |
| `fgtr_pad`: `lda US_SAV+SV_OPT` (A16: bytes 51–52) `and #OPT_MANUAL` | 16-bit read of an 8-bit field | harmless: masked to bit 1 |
| `fgtr_pad`: `inc/dec z:US_GEAR`, `cmp #5` | width of the field | `gear` is `u16@dp` (state.toml); A16 throughout |
| `fgtr_engine` `@lug`: `ldx a:US_MPULL / dex / beq` | `tax`-class | I16 the whole routine; `US_MPULL` is u16 (state.toml) — no dirty-high-byte transfer |
| `fgtr_speed`: `ldy a:US_MPULL / beq / : lsr / dey / bne :-` | loop on a 16-bit count | Y = 1 or 2 (the limiter's $8000 has already branched to `@coast` above it); `cpx #0` restricts both reads to the player |
| `fgtr_grip`: `cpy #SURF_GRASS / bcs @loose` (Y = `CAR_SURF`, loaded at the head and not clobbered) | surface code width | the kernel folds 5/6 into 0 when it writes `CAR_SURF` (forge_gt.inc:108), so the start line and painted run-off are road here |
| `fgtr_grip` anonymous labels: `beq :+ / bcs :++` then `jmp @snap` | branch target width | all targets annotated `.a16 .i16`, and the routine never leaves A16/I16 |
| `fgtr_ai` catch-up: lap difference and `RC_PATHN` add, `bmi @paced`, `cmp #FGT_CATCH_NEAR / bcc`, `.repeat ::FGT_CATCH_*_SHIFT lsr`, `eor #$FFFF / sec / adc` | signed/unsigned mix | correct: negative (behind) leaves before the unsigned compares; `~x + 1 + T` is `T − x`. A rival two or more laps ahead is counted as one lap + its waypoint gap (still "far") |
| `fgsv_base`: `lda f:US_SLOT_LONG / and #255 / cmp #3 / bcc` | 16-bit read of the u8 slot | harmless: masked; out of range reads as slot 0 (the slot byte is noise until DRIVERS writes it) |
| `fgsv_save` / `fgsv_read`: `lda a:US_SAV, y` (A16, DB 0) ↔ `sta f:ES_S_FGT_SAVE_RAM_LONG, x` | long addressing and bank | SRAM side is long-indexed (`$9F`/`$BF`); work-RAM side is absolute with DB 0, legal because the block is asserted below $2000 (`.assert US_SAV + SV_SIZE <= (1 << 13)`, fgt_save.asm). Both loops step 2 to `SV_SIZE` |
| `fgsv_erase`: two `stz`-by-value stores to the slot's magic and sum | partial write | writes 4 bytes of the slot only; the rest of the slot is left (seen: `logs/saves.log` "Y twice on slot 3" — rest unchanged). Reads as empty because the magic fails |
| `options_ok`: `tya / eor a:US_SAV+SV_OPT / sta a:US_SAV+SV_OPT` (A16: bytes 51 **and 52**) | 16-bit RMW of an 8-bit field | harmless: Y's high byte is 0, so byte 52 is EOR'd with 0 and written back unchanged; byte 52 is a spare byte inside the checksum. The save that follows is of the whole block, so nothing goes stale |
| `name_lr`, `file_item`, `name_detail`: `lda US_SAV+SV_NAME, y / and #255` (A16 word reads at 48..51) and `sep #$20 / sta …,y / rep #$20` | 16-bit reads of byte arrays | harmless: masked on every read; the only write is in A8. Y = `US_MCUR` 0..2 (three items) |
| menu tick auto-repeat `US_MREP` (menu DP $57–$58) | new DP state; **read before written** | declared (`mrep = "u16@dp"`, state.toml menu scene) — but nothing initialises it: it is cleared only on a frame with neither LEFT nor RIGHT held, and `menu_page_enter` does not touch it. Power on, hold RIGHT through the title into DRIVERS: the core reports `[CPU] Uninitialized memory read: $000057` and `$000058` on the menu's first tick (`uninit_mrep.py`, `logs/uninit_mrep.log`, case (b); case (a), nothing held, is clean). On DRIVERS the left/right action is `mn_none`, so nothing visible follows; after a race the same bytes hold the race scene's scratch (`ES_FGT_RC` shares DP $4B–$72). **Finding A5-6.** The harness's `get_uninitialized_reads()` returns *empty* for this run, because it reports only bytes never written by the time it is asked — so the suite's uninitialised-read test could not have seen it even on this path |
| new state `US_SLOT` (global u8), `US_MPULL`, `US_HGEAR` (race u16), `CF_AITOP` (28th car field, `cars = u16[168]`), `grid = u16[48]` | undeclared state | all declared in state.toml and sized by the allocator; `.assert CF_AITOP + 1 = FGT_CAR_FIELDS` (the tree has no `zp-check` gate: section 2) |
| `fgtr_arm` `stz a:US_MPULL`; `fgth_arm` `sta a:US_HGEAR` (= `HD_NONE`) | read before write | both written before the race's first tick / the HUD's first draw |
| `US_SAV` on the DRIVERS page before any slot is read | read before write | `menu_draw` for `MP_FILE` reads every slot into `US_SAV` (file_item) before anything reads the block, and START/A re-read the cursor's slot (`file_ok`). START (and START+RIGHT held, LEFT held) from the title's first possible frame: no uninitialised read reported by the query and the right career (section 3.4 4k; `logs/saves.log` §6; `logs/uninit_mrep.log` (c)) — but see the next row's case for a held d-pad |
| `fgtr_engine` `bra @chase` → `jmp @chase` | branch range | width-neutral (the routine grew past a short branch) |

No width, stack, bank or dirty-high-byte defect was found in the new or changed 65816
code. One read-before-write was (`US_MREP`, finding A5-6, LOW: no visible effect found).
Two notes, neither a defect: the shop still carries the `NEEDS` path
(`shop_needs`, `str_needs`) although every `needs` byte in the ROM is $FF — dead code
that can never show; and the US part-name table duplicates nineteen identical strings
(only SPORT TYRES differs), 300-odd bytes of ROM.

## 9. New findings

Numbered as found; severities per the brief (HIGH = wrong behaviour a player would hit, a
false claim, or a test that cannot fail; MEDIUM = real but contained; LOW = polish).

| # | sev. | finding | evidence | action |
|---|---|---|---|---|
| A5-1 | **HIGH** | **With manual gears a race on PAL is not the race on NTSC.** `fgtr_speed` reads `US_MPULL` (limiter / labouring) every tick, but `US_MPULL` is written by `fgtr_engine`, which the first tick of a PAL two-tick frame skips (`fgt_race.asm:656-659`). One tick in five pulls with the previous frame's limiter state. The record's §4 ("the race itself is tick-for-tick the same on either console") is false for a manual career, and the round's PAL test checks only that a press is one gear | 5.1: three manual runs differ from tick 264–414 on (player's speed by up to 136/256 texel a tick, then position, heading, waypoint, lap); the two automatic runs are identical | **fix** (compute the limiter/labour state in `fgtr_speed` or on every tick; add a manual pad to the region identity check) |
| A5-2 | MEDIUM | **The rescue takes a car that is merely slow.** From rest on open grass or sand, in third gear or higher (labouring: a quarter of the pull, then half again for grass), a PICO crawls forward at under a quarter texel a tick and is put back on the line at 1.48 s — no barrier within 120 texels, no wall contact. The leak does not help: the first rule (speed under a quarter texel a tick, on the throttle) counts every tick. Contradicts the kernel comment "a car that is really driving … its count stays at nothing" and the brief's question. Automatic from rest on grass: count peaks at 36 | `e9e_slow_open.py`, `logs/slow_open_0.log` | **fix** (count only ticks that end on the texel they began, or give a labouring box a floor) |
| A5-3 | MEDIUM | **The held d-pad's price moved from scrub to the grass.** Flat out with the d-pad held, the car now leaves the road for 19–37 % of a run on PINE RIDGE and GRAND CIRCUIT (1–16 % on `c9785fd9`) and laps 17–22 % slower than the old build did; a braking driver is untouched. This is the record's design and the genre's convention, but it is exactly the driving the owner described, and it makes his second complaint (running off the edge) the common case | 3.1 steering table | **defer** to the owner's own play-test (I cannot judge feel); if it reads as punishing, a mild lift-off/brake assist or a gentler grass edge is the lever |
| A5-4 | LOW | The catch-up brakes a rival on a straight: crossing 8 or 24 waypoints drops its pace by 1/16 at once, and the AI brakes whenever it is 40/256 over its pace — brake lamps for about a tenth of a second where nothing should brake | 3.1 (6–20 ticks per rival per race when far ahead) | accept, or coast instead of brake when the drop comes from the easing |
| A5-5 | MEDIUM | **Requests with no test that fails if they regress**: the catch-up (no test reads it), the cost of an excursion (the grass test reads the cap from the generator), the fields' outcome (nothing reads a lap time or a stock car's place; the only podium race uses a HALCYON C in the first event), PAL identity with a manual box (A5-1 passed the suite). The squeal is asserted by grepping the sound feature's source, not by its state | section 6 | **fix** (a stock-car-in-its-event podium test on at least the first event; a catch-up test reading the far rival's pace; a manual pad in the region identity test) |
| A5-6 | LOW | `US_MREP` (menu DP $57–$58) is read before it is written when LEFT or RIGHT is held into the menu; and the harness's `get_uninitialized_reads()` cannot report it (it lists only bytes never written by the time it is asked), so every "no uninitialised read" assertion has this blind spot | section 8; `logs/uninit_mrep.log` | fix (`stz US_MREP` in the scene's init); harness: fail on the core's own `[CPU] Uninitialized memory read` lines |
| A5-7 | MEDIUM | **Five parts are strictly dominated** now that order is free: PORT + POLISH = RACE MANIFOLD at +1,200; RACE CAMS = TURBO KIT at +2,100; LIGHT FLYWHEEL = RACE MANIFOLD at three times the price; CLOSE RATIOS = SPORT ECU at +2,000; SPORT ECU < WEIGHT STAGE 1. The prices were the stages' prices | 3.3 3e | fix (re-price or re-spec the five) |
| A5-8 | LOW | WEIGHT STAGE 1 / 2 / 3 still name an order; the `NEEDS` text and `shop_needs` remain as unreachable code | 3.3 3d; section 8 | fix names; remove dead code at leisure |
| A5-9 | LOW | No way back from HOME to DRIVERS (changing driver needs a reset); DRIVERS and NEW DRIVER draw an empty credits panel (`shots/kmh_drivers_*.png`); a first-release career can never be given initials (shown `---` for ever) | 3.4 4m, 4n | defer (the DRIVERS page is being reworked) |
| A5-10 | LOW | Holding LEFT or RIGHT on OPTIONS toggles the option every fourth frame and saves each time (26 flips, 27 battery writes in 2 s); left and right both toggle rather than choose | `opt_hold.py`, `logs/opt_hold.log` | fix (no repeat on OPTIONS; left = one value, right = the other) |
| A5-11 | MEDIUM | **The fields are designed on an estimate that is off where it matters, and the record's explanation of the stock car's wins is wrong.** Rivals lap 6 % slower than estimated on NEON HARBOR (up to 12.5 %) and the brave drivers 5–9 % slower on GRAND CIRCUIT; GRAND FINAL's pole car (designed −2.9 %) is 4 % slower than the stock car, and the catch-up never acts on it (it is never 8 waypoints ahead). A slightly better driver than the sweep's wins STREET CUP 1, PRO TROPHY 3 and GRAND FINAL by 16–22 s in the stock car. §8's "the catch-up … is the likely reason" is false for GRAND FINAL; PRO TROPHY 3 is not listed as at risk | 3.2; `logs/an_sweep.log` | **fix** in the rebalance under way (add PRO TROPHY 3; design against measured lap times per circuit, not the estimate), and correct §8 |

Not filed (recorded): the record says the handbrake slide squeals and smokes "past 4°" —
it is 5.0° (section 7); mph readings are ⌊⌊km/h⌋·159/256⌋, up to 1.6 mph under the true
speed and one under ⌊km/h·0.621371⌋ at 19 of 374 values (3.5 5a); ACE and SPRINTER's
"100 %" top share is 255/256.

## 10. Aggregate verdict

| request | verdict | what remains |
|---|---|---|
| 1 — steering, running wide, catch-up | **PARTIAL** | 1a, 1b, 1c verified; A5-2 (a slow car rescued, manual), A5-3 (the held d-pad now runs wide: owner to judge by hand), A5-4 |
| 2 — bunching, variation, a podium in a stock car | **PARTIAL** | 2a, 2b verified; 2c: podium open, but three walkovers and an estimate off by 6–9 % on two circuits (A5-11) |
| 3 — parts in any order | **PARTIAL** | the order is gone; the price list was not redone (A5-7), one name still a stage (A5-8) |
| 4 — three save slots with initials | **VERIFIED** | polish: A5-6, A5-9 |
| 5 — options (units, gears, TIRES) | **PARTIAL** | everything as asked on NTSC; with manual gears PAL is not tick-for-tick NTSC (A5-1, HIGH); A5-10 |

**Overall: PARTIAL.** The suite is green (289/289), every gate is green, the frame budget
and the save are sound, and nine new tests each went red on their own fault. One HIGH
(A5-1, PAL with manual gears) and five MEDIUM findings (A5-2, A5-3, A5-5, A5-7, A5-11)
remain; A5-3 needs the owner's hands rather than a fix from me.
