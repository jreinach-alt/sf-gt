# SUPERFORGE GT — remediation of audit-7 (A7-1, A7-6, A7-2)

The remediation agent's account of what changed for three findings of
`docs/audit/forge_gt-audit-7.md` (an independent audit, in the `showcase-build` worktree and not committed here; I did not write it),
and what was measured before and after. Out of scope by the brief and not
touched: A7-3, A7-4 (except text my changes made wrong), A7-5.

| | |
|---|---|
| tree | `.claude/worktrees/forge-gt-dev`, branch `claude/forge-gt-next`, from `25b32754` (audit-7 audited `6b0a2778`; `25b32754` added only GRAND CIRCUIT's grass-to-road surface patches) |
| commits | `66c49784` (A7-1), `b7a87c35` (A7-6 / A7-2), and the record's commit after them |
| ROMs | before `943f37a4c7f09836cdf0c33e5e813191` (`25b32754`); A7-1 alone `6d7f721b3c1e5df6529e3e5909e68387`; final `78e5c8267e868c52cac3933eb4ea43ac` |
| method | every number below is from my own runs on the emulator (Mesen2 lockstep core), each process with its own `SF_MESEN_HOME`, on FROZEN copies of a build (ROM, assets, symbol map) in scratch so the tree could change underneath; the sweep / bracket / scan scripts named are `tools/fgt/field_sweep.py`, `tools/fgt/frame_scan.py`, and in scratch `brk.py` (audit-7's `pad_var` bracket drivers on the tree's `field_sweep.race`) and `flag.py` (per frame from the flag: cost, ticks, TAD's loader state) |
| scratch | `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/rem7/` (`logs/` holds every run quoted) |

## A7-1 (HIGH) — the frame after the flag that overran on PAL

### What lands on that frame

Read per frame from the flag (`flag.py`, ROOKIE CUP 1 NTSC and STREET CUP 2 PAL
on the before ROM, `logs/flag_n0.log`, `logs/flag_p4.log`): at the flag
`fgsn_tick` queues the sting (`US_SONG_NEXT`); the music tick fades the race
song (`US_MLEV` 15 → 0, two a frame), holds two frames, and at flag + 10 calls
`Tad_LoadSong` (TAD state `$82` → `$7C` waiting for the loader); at flag + 11
`Tad_Process` finds the loader ready and sets up the transfer (`$7F`, 276
bytes left — the `lose` sting; `win` is 126); at flag + 12 `Tad_Process`
sends ALL of it, because the slice was the menu's `FGT_SONG_SLICE` = 512
bytes a frame, and each word waits for the audio CPU's acknowledgement. That
frame cost 226 lines against neighbours of 128–157 (NTSC): ~85 lines, ~0.3
of a line a byte. On a PAL two-tick frame (neighbours ~210) it reached 297
of 312 on ROOKIE CUP 1 (`logs/fl_base_p0f.log`).

### The change (data + two calls; no new per-frame work)

- `game/forge_gt/forge_gt.inc:188` `FGT_STING_SLICE = 1 << 6` (64 bytes a frame).
- `engine/features/fgt_snd/fgt_snd.asm:130-131`: at the flag, after the sting
  is queued, `ldx #FGT_STING_SLICE` / `jsr Tad_SetTransferSize`.
- `game/forge_gt/scenes/race.asm:159-164`: race `exit` restores
  `FGT_SONG_SLICE` (the menu's songs load in fade frames, at the full slice).

The sting now loads over five frames (`$7F`, 212 → 148 → 84 → 20 → 0 bytes
left, `logs/fl_fix_p0f.log`) at ~20 lines each; it starts ~4 frames (≈ 70 ms)
later. Cycle cost: two calls a race (`ldx` + `jsr` + `Tad_SetTransferSize`'s
two clamps and a store, ~40 cycles each); the transfer itself is the same
276 bytes, spread over five frames instead of one. Nothing runs per frame
that did not before. The race is untouched: PAL/NTSC identity is a race-tick
property and the change is audio-side only (`test_a_manual_race_is_tick_for_tick_the_same_on_either_console`
green on the final ROM).

### Before / after

| | before (`943f37a4`) | after |
|---|---|---|
| the load frame, NTSC, ROOKIE CUP 1 / STREET CUP 1 (one-tick, natural) | 226 / 239 of 262 | the five load frames 150–172 (`logs/fl_fix_n3.log`) |
| run home, every frame forced two-tick, PAL, ROOKIE CUP 1 whole race | 297 of 312 | 233 |
| run home forced two-tick PAL, one-lap races (`--laps 1`): ROOKIE CUP 1, 2, 3; STREET CUP 1, 2; PRO TROPHY 1, 2; WORLD GP 1 | 296, 299, **307**, 298, 294, 301, **overrun** (one dropped frame), 297 | ROOKIE CUP 3: 240 (`logs/fs_fin_p2f1.log`) |

Whole races scanned to the scene's end on the shipped fields
(`frame_scan.py`, natural, worst after the flag NTSC / PAL; then PAL with
`--two-ticks-home`), none dropped anywhere:

| event | after the flag NTSC | PAL | PAL, every frame two ticks | before the flag NTSC / PAL |
|---|---|---|---|---|
| ROOKIE CUP 1 | 171 | 227 | 233 | 218 / 274 |
| STREET CUP 1 | 172 | 230 | — (233 on the A7-1-only build, the old field) | 218 / 274 |
| STREET CUP 2 | 166 | 227 | 227 | 224 / 289 |
| STREET CUP 3 | 156 | 214 | — | 218 / 288 |
| WORLD GP 1 | 163 | 231 | 235 | 213 / 275 |
| PRO TROPHY 3 | 174 | 234 | — | 225 / 283 |
| WORLD GP 2 | 174 | 235 | — | 221 / 274 |
| GRAND FINAL | 162 | 222 | — | 219 / 275 |
| ROOKIE CUP 3, cut to one lap (the test's race) | 182 | — | 240 | 222 / 270 |

(ROOKIE CUP 1 and STREET CUP 2 measured on the A7-1-only build `6d7f721b`,
whose fields are the final ones for those events; the rest on the final ROM.)

**The pre-flag worst.** On the A7-1-only build (fields unchanged) WORLD GP 1
reads exactly audit-7's numbers: PAL 295 of 312, NTSC 236 of 262
(`logs/fs_fix1_p9.log`, `fs_fix1_n9.log`), STREET CUP 2 289 / 224 — the change
does not touch a frame before the flag. On the FINAL build WORLD GP 1's field
changed (A7-2, below) and its dearest frame fell to PAL 275, NTSC 213
(`logs/fs_rD_p9.log`, `fs_rD_n9.log`); the dearest pre-flag frame I measured
on the final build is STREET CUP 2's PAL 289 of 312 (NTSC 224); the redesigned fields' pre-flag worst is STREET CUP 3 288, PRO TROPHY 3 283, the others 274–275 PAL.

### Tool and test

- `tools/fgt/frame_scan.py`: scans on past the flag until the scene manager
  begins to leave the race (from then on the race tick no longer runs and
  `US_FRAMES` stops — the fade's frames), reports the windows before and after
  the flag apart (`home_*` keys), `--two-ticks-home` (PAL: `US_PALF` set to 4
  before every frame after the flag, so each is a two-tick frame — the worst
  whatever the phase the player crosses on), `--laps N` (the race cut to N
  laps at the green), `--to-flag` (the old window).
- `tests/fgt_region_probe.py:37-40, 203-217` and
  `tests/test_forge_gt_region.py:141` `test_the_run_home_after_the_flag_fits_too`:
  ROOKIE CUP 3 cut to one lap, from the green through the run home, on each
  console; on PAL every frame after the flag two ticks. Reads, per frame, the
  scene's own frame counter (`US_FRAMES`, must step by one: an overrun frame
  does not) and the frame's cost (`US_LOAD_V`, the scanline the main loop's
  work ended on); asserts >120 frames scanned after the flag, the PAL window
  two ticks on every frame, none dropped and every frame under 95 % before and
  after the flag. Why ROOKIE CUP 3: the plant below is red there by 10.6 lines;
  on STREET CUP 2 or ROOKIE CUP 1 (294, 296) the old timing would have passed
  the 95 % bar.
- **Fault plant:** `FGT_STING_SLICE = 1 << 6` → `1 << 9` in
  `game/forge_gt/forge_gt.inc` (the old one-frame load; the only line
  changed), `touch main.asm`, build (md5 `d3cc9c62…`, moved), then
  `pytest tests/test_forge_gt_region.py -k "run_home or mid_race"`:
  **`test_the_run_home_after_the_flag_fits_too` FAILED** — "pal: after the
  flag a frame took 307 of 312 lines ([[2483, 307, 2], …])"; the mid-race test
  passed (the plant touches nothing before the flag). Restored by copy from a
  snapshot taken before the plant; rebuilt md5 `78e5c826…`, the final ROM's
  (`logs/plant1_region.log`).

## A7-6 (MEDIUM) and A7-2 (MEDIUM) — the fields

### Why the leaders were quick

Round 3's `LEADER_BIAS` (9–11 %) came from race laps; in a race the
catch-up eases a leader 8+ waypoints ahead of the player, so its laps are not
its pace, and the design picked quicker cars to make up a correction that was
the catch-up's. Measured with the player out of the race (below), the four
leaders of the before build lapped 5.6–9.4 % quicker than the stock car.

### The measurement: `field_sweep.py --parked LAPS`

`tools/fgt/field_sweep.py:207-264` (`_far_from`, `parked`): at the green the
player's car is put at rest at the point of the world furthest from the
racing line (1,024–1,458 texels), with `CF_PLACE` set (the player "home": the
catch-up is skipped, `fgt_race.asm` 1110) and `CF_AITOP` 0 (it drives itself
nowhere; it never has the throttle, so it is never rescued); every rival's
crossings are read every fourth frame against `US_TICKS`. Check that it
measures the same thing as a race: of the 42 non-leaders with a flying lap in
the sweep, 40 lap the same parked as in the race to within 0.08 % (the two
others, WORLD GP 2's cars 1 and 4, 0.7–0.8 % slower parked; `logs/sweep_base_*.log`
against `logs/parked_base_*.log`); the leaders differ by 0.7–7 % (eased in races). The parked car never moved (asserted).

`tools/fgt/field_estimate.py`: `--calibrate` takes a car's laps from the LAST
log that has them (race logs first, parked after) and marks which events'
`LEADER_BIAS` is clean; the three dicts (`:113-126`) are its output on the
before build — `LEADER_BIAS` 0.8–5.8 % (was 9.3–11.1 on four events),
`PLAYER_BIAS` changed on events 5 and 11 by GRAND CIRCUIT's surface patch.
The sweep's `--laps` output gains an `ahead` line (each car's lead over the
stock car at its flag).

### What changed (data only, `tools/fgt/gen_game_data.py`)

`--design` with the new corrections was the start (round A); measured
parked, its STREET CUP 1, PRO TROPHY 3 and WORLD GP 2 fields bunched (on NEON
HARBOR and PINE RIDGE the measured spread of a field was about half the
estimate's: cars estimated at +5.6 … +11.0 % measured +7.5 … +8.8 %), so the
shipped fields were set by measurement (rounds B–D):

| event (line) | change |
|---|---|
| STREET CUP 1 (`:256`) | the shipped back four kept; leader BISON t3 BRAKER → BISON t2 TOURER |
| STREET CUP 3 (`:260`) | `--design`'s field (leader MERIDIAN t0 CRUISER) |
| PRO TROPHY 3 (`:266`) | back four kept; leader AEGIR t3 CHARGER → AEGIR t1 STEADY |
| WORLD GP 1 (`:268`) | leader and car 4 kept; old car 2 (GLACIER t3 STEADY) to car 3; car 1 MERIDIAN t0 CRUISER, car 2 GLACIER t2 ACE |
| WORLD GP 2 (`:270`) | leader, car 1 kept; MERIDIAN t2 ACE to car 3, AEGIR t0 STEADY to car 4, car 2 NOVALUX t2 CRUISER (the old car 3, AEGIR t1 CRUISER, out) |
| GRAND FINAL (`:275`) | `--design`'s field, then leader AEGIR t2 ACE → AEGIR t2 BRAKER |

### Before / after — the sweep's stock-car driver (all twelve, final ROM)

`field_sweep.py --laps`, four processes on a frozen copy
(`logs/sweep_fin_[abcd].log`; before: `logs/sweep_base_*.log`, same driver):

| event | place | leader ahead at the flag (s) | before: place / ahead (audit-7, on `6b0a2778`) |
|---|---|---|---|
| ROOKIE CUP 1 | 2 | 1.83 | 2 / 1.8 |
| ROOKIE CUP 2 | 2 | 1.98 | 2 / 2.0 |
| ROOKIE CUP 3 | 2 | 1.78 | 2 / 1.8 |
| STREET CUP 1 | 2 | **2.42** | 2 / **15.1** |
| STREET CUP 2 | 2 | 1.42 | 2 / 1.4 |
| STREET CUP 3 | 2 | **2.42** | 2 / **12.3** |
| PRO TROPHY 1 | 2 | 1.47 | 2 / 1.5 |
| PRO TROPHY 2 | 2 | 1.35 | 2 / 1.4 |
| PRO TROPHY 3 | 2 | **2.18** | 2 / **14.1** |
| WORLD GP 1 | 2 | 4.05 | 2 / 4.0 |
| WORLD GP 2 | 2 | 6.15 | 2 / 6.0 |
| GRAND FINAL | 2 | **2.48** | 2 / **15.0** |

None of the twelve off the road more than 1 % of the race, no rescues. The
four redesigned leaders, parked (their own pace) against the stock car's
sweep lap: STREET CUP 1 −1.5 % (was −9.4), STREET CUP 3 −2.5 (−5.6, after the
grass patch), PRO TROPHY 3 −1.8 (−8.2), GRAND FINAL −2.6 (−6.2).

### The bracket (audit-7's drivers on the tree's sweep, NTSC)

| event | `late` (better) | `noline` (worse) | before: `late` / `noline` (my runs on `943f37a4`) |
|---|---|---|---|
| STREET CUP 1 | **1st by 1.95 s** | 3rd, 6.3 s off the leader (0.15 s off 2nd) | 2nd 9.9 s / (audit-7: 3rd, 21.4 s) |
| STREET CUP 3 | 2nd, 4.5 s (3 % off the road) | 2nd, 2.7 s | 2nd 9.3 s / 2nd 6.5 s |
| PRO TROPHY 3 | **1st by 2.95 s** | 4th, 6.5 s off the leader (0.3 s off 3rd) | 2nd 7.4 s / (audit-7: 4th, 21.4 s) |
| GRAND FINAL | 2nd, 9.0 s (5 % off the road) | 2nd, 2.7 s | 2nd 24.9 s / 2nd 11.6 s |

`late` is not a better driver on GRAND CIRCUIT: there it corners too fast for
the circuit and laps 2–4 % SLOWER than the sweep's driver (before build:
62.2 s against 59.75 in the GRAND FINAL, 74.1 against 72.6 in STREET CUP 3),
so it cannot win where the sweep's driver is second — no field can make both
true. A milder better driver, `late3` (corners at 103 %): STREET CUP 3 2nd
5.6 s (4 % off the road), GRAND FINAL 2nd 5.5 s. And `brake` (the sweep's driver braking as late
as its brakes allow, cornering at 100 %): STREET CUP 3 2nd 4.0 s (2 % off the
road; 73.29 s a lap against the sweep's 72.62), GRAND FINAL 2nd **2.0 s**
(59.27 s a lap against 59.75: 0.8 % quicker, the leader 2.6 %). On GRAND CIRCUIT I
have no scripted driver better than the sweep's; whether a person wins there
needs a person.

### The test

`tests/test_forge_gt_race_rules.py:359`
`test_every_field_is_on_the_grid_in_its_measured_pace_order`: runs
`field_sweep.py --parked 2` for all twelve events in three subprocesses (own
`SF_MESEN_HOME` each); reads every rival's second lap (its first flying one)
— the race ticks between its line crossings, from `CF_LAP` in work RAM — and
asserts, for every event, car 1 slowest, each car quicker than the one behind
it on the grid, car 5 quickest; and that the parked car never moved. The
lanes test's estimate check (`pace[4] == min …`, ROOKIE CUP 1 only) is
removed; its docstring points here. The measured order on the final ROM
(`logs/parked_fin_*.log`, flying laps, cars 1 → 5): all twelve in order;
the tightest neighbours PRO TROPHY 3 cars 2 / 3 (66.16 / 66.03, 0.2 %),
STREET CUP 1 cars 2 / 3 (0.4 %), STREET CUP 3 cars 1 / 2 (0.5 %), WORLD GP 2
cars 3 / 4 (0.7 %) — the first two are the before build's own back fields.
**Fault plant:** STREET CUP 3's row in `gen_game_data.py` put
back to the audited field (`[(2, 0, 0, 4), (2, 0, 5, 7), (4, 0, 2, 8), (2, 0, 7, 3),
(5, 0, 4, 5)]`, one line; md5 `49cad8c8…`): **FAILED** — "the grid is not the
measured pace order …: STREET CUP 3 [84.6, 80.6, 82.27, 80.27, 68.47]" (car 3
slower than car 2, as audit-7 measured). Restored by copy; rebuilt md5
`78e5c826…` (`logs/plant2_rules.log`).

## Suites and gates (final ROM `78e5c826…`)

One module a process (`SF_MESEN_HOME` each), on the final ROM (md5 the same
before and after the run), summary lines verbatim:

```
tests/test_forge_gt_frontend.py    31 passed in 490.80s (0:08:10)
tests/test_forge_gt_race_view.py   26 passed in 1004.51s (0:16:44)
tests/test_forge_gt_tuning.py      22 passed in 996.05s (0:16:36)
tests/test_forge_gt_race_rules.py  21 passed in 2024.89s (0:33:44)
tests/test_forge_gt_audio.py        6 passed in 330.83s (0:05:30)
tests/test_forge_gt_region.py      11 passed in 1191.01s (0:19:51)
tests/test_fgt_tools.py            12 passed in 8.03s
tests/test_fgt_cars_convert.py     16 passed in 22.53s
tests/test_fgt_sky_convert.py      30 passed in 22.00s
tests/test_fgt_ui_convert.py       20 passed in 10.52s
tests/test_fgt_show_convert.py     60 passed in 28.52s
tests/test_fgt_tracks.py           44 passed in 75.34s (0:01:15)
```

299 passed, none skipped or failed (collected counts checked: 31, 26, 22, 21,
6, 11, 12, 16, 30, 20, 60, 44; region and race_rules each one more than
before). `make width-check tick-check time-check cleanroom map-check register
rail-registered`: every one exit 0 (tick-check: 0 new findings, 352 held by
the baseline). `make microzero racer`: `008b19045c002c1026f87696e9350472`,
`c6021c66b674d3a88c89db16f4708c26` — unchanged.

## Not done / open

- **A better driver does not win on GRAND CIRCUIT.** The brief's target "a
  better driver (the audit's bracket) can win the redesigned events" is met on
  STREET CUP 1 and PRO TROPHY 3 only. On GRAND CIRCUIT audit-7's `late` driver
  is slower than the sweep's (it runs wide), so with the sweep's driver second
  no field can let it win; the nearest, `brake`, finishes the GRAND FINAL 2.0 s
  behind the leader. I did not slow those two leaders further: the sweep's
  driver would then risk first place, and the leaders are already the
  slowest the remediation measured (−2.5 %, −2.6 %).
- **The worse driver.** `noline` (never pulls out) is 3rd and 4th on NEON
  HARBOR's two events, 6.3–6.5 s off the leader and 0.15–0.3 s off the place
  above (audit-7: 21.4 s); a podium is within reach there but not assured.
- **Tight pairs.** PRO TROPHY 3 cars 2 / 3 are 0.2 % apart and STREET CUP 1's
  0.4 % (both fields' back four are round 3's, unchanged): in order as
  measured, but any change to the kernel or those cars can swap them, and
  the test will then say so. The 4 % passing rule (A7-5) is not what these
  fields keep; out of scope.
- **The record's other mis-statements (A7-4)** that this remediation did not
  rewrite are still open, as are A7-3 and A7-5.
- Not done: real hardware; listening; play by hand.
