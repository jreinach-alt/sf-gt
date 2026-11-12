# forge_gt — audit-4: validation of the remediation of audit-3

A narrow, independent validation of [`forge_gt-remediation-3.md`](forge_gt-remediation-3.md)
against what [`forge_gt-audit-3.md`](forge_gt-audit-3.md) left open — N2 / A2
(the frames after a rescue), A1 (the place badge in a pack), A3, A4, A5 — and
of the two audio changes that went in with it. I wrote none of the three
earlier audits and did none of the remediation. No code was changed and
nothing was fixed: defects are documented here.

**Aggregate verdict: REGRESSION** — one, MEDIUM and contained. A3 and A5 are closed. A1's
staleness is cured and every figure the record gives for it reproduces, but the
new badge filter hops in a clump (finding B1): by audit-2's own unedited
instrument the badge changes six times in one second in the podium race,
where audit-3 measured one. A2 is closed on the circuit audit-3 measured and
narrowly open on another (PINE RIDGE on PAL: 298 of 312 lines; no frame
dropped anywhere). A4 is closed for two of its three assertions. Two of the
new findings are not from this round: a gate of the kit that is red on this
rail (B3) and a test's zero that is one car's (B7). Section 8 has the
reasoning; section 7 lists the new findings.

---

## 1. What was audited

| | |
|---|---|
| tree | `~/SuperForge/.claude/worktrees/showcase-build`, branch `claude/forge-gt`, HEAD **`20d7c71a21b18360948c6c00e1efdf030455d2ba`**, committed and clean (`git status --short` empty when I began) |
| what changed since audit-3 | the one commit after `25044989` (`20d7c71a`): 38 files, +1,278 / −201. Read as a diff (`git diff 25044989..HEAD -- <file>`) |
| ROM | `build/forge_gt.sfc`, 4,194,304 B, md5 **`b33686e2ec55f8627005d5460a947a13`** — recorded at the start, `make forge_gt` a no-op on it ("Nothing to be done"), stamped into the log of every run below, and the md5 the tree rebuilds to after the profiling build and after each falsification plant (sections 3, 4) |
| date | 2026-11-12 |
| emulator | Mesen2 lockstep core through `tests/fgt_drive.py` (`Session`) and `tools/fgt/play.py` (`Career`); every lane of work had its own `SF_MESEN_HOME`. (One slip: a queue of mine was started on a lane another sweep still held, and stopped twenty seconds later. Every session in both scripts writes its own "virgin" battery into cartridge RAM at power-on and neither takes pictures, so nothing was shared; the stopped queue's one header line is kept as `a2_wide_pal.aborted_header`.) |
| tree integrity at the end | after the profiling build and six plants: `git status --short` shows only this report and `docs/fgt/dx_paper_cuts_audit4.md`; `git diff --stat` is empty (every tracked file is byte-identical to HEAD); `build/forge_gt.sfc` is `b33686e2…` and `make forge_gt` is a no-op on it. Each restore was `cmp`'d and the ROM's md5 checked before the next step (`falsify_all.out`, `profile.out`, `exclusive.out`) |

Commands run (all from the worktree, `PATH` as the brief gives it):

```
python3 -m pytest tests/<module> -q -p no:cacheprovider        # 12 modules, one at a time per lane, three lanes
make width-check | tick-check | time-check | cleanroom | register | rail-registered      (and make map-check: finding B3)
make microzero racer ; md5sum build/microzero.sfc build/racer.sfc
python3 <audit-2 / audit-3 script, UNEDITED>   # n2_explore.py (start | six | mash | base), n2_trace.py, hud_pal.py, region_ticks.py +
                                               # region_cmp3.py, badge_flicker.py, music_cut.py, music_stress.py, music_new.py, songs_check.py
python3 tools/fgt/badge_late.py 0 5 ; SF_REGION=pal …           # the tree's copy of audit-3's instrument (it reads US_PLN)
python3 tools/fgt/rescue_load.py ; python3 tests/fgt_region_probe.py      (each under both regions)
python3 scratchpad/audit4/*.py      # my own: badge4 (+ badge_episode, badge_table), arrow4, floor4, raceload4, raceload4b, fade4,
                                    # finish4, whole4, a4_wrap   (named where used)
python3 tools/fgt/gen_audio_samples.py <scratch dir> ; tad-compiler ca65-export … (into a scratch copy) ; tad-compiler check
touch game/forge_gt/main.asm; make forge_gt FGT_DEFS="-D FGT_PROFILE"; n2_trace.py (both regions); rebuilt plainly
bash scratchpad/audit4/falsify4.sh P1 …                        # plants, last
```

Scratch files: `/tmp/claude-1000/-home-user-SuperForge/209f4e6c-da92-421f-bf84-12ae5159976e/scratchpad/audit4/`
(`*.out` are the logs quoted below, `badge_rows_*.json` the per-frame badge
records, `shots/` the pictures). I did not use the edited `badge_late.py` in
the scratchpad: the tree has its own copy (`tools/fgt/badge_late.py`, the
same script reading `US_PLN`), and my `badge4.py` is that script's oracle
with other drivers and exact (unrounded) gaps.

Not done, and not inferred: real hardware; `make bare-check`; `make gates`;
listening to anything; building `tad-compiler` at the README's pin;
`tools/fgt/vblank_probe.py` (the VBlank row of §5 was not among this round's
claims).

---

## 2. Test re-run

Every forge_gt module, run by me on the frozen ROM, one module at a time in
three lanes with my own emulator sessions beside them — hence durations
longer than a clean run's. Summary lines verbatim.

| module | pytest summary line |
|---|---|
| `tests/test_forge_gt_frontend.py` | `======================== 24 passed in 248.74s (0:04:08) ========================` |
| `tests/test_forge_gt_race_view.py` | `======================== 25 passed in 710.97s (0:11:50) ========================` |
| `tests/test_forge_gt_tuning.py` | `======================== 16 passed in 528.70s (0:08:48) ========================` |
| `tests/test_forge_gt_race_rules.py` | `======================== 16 passed in 946.51s (0:15:46) ========================` |
| `tests/test_forge_gt_audio.py` | `======================== 6 passed in 231.77s (0:03:51) =========================` |
| `tests/test_forge_gt_region.py` | `======================== 7 passed in 272.42s (0:04:32) =========================` |
| `tests/test_fgt_tools.py` | `============================== 11 passed in 3.47s ==============================` |
| `tests/test_fgt_cars_convert.py` | `============================= 16 passed in 11.19s ==============================` |
| `tests/test_fgt_sky_convert.py` | `============================= 30 passed in 11.11s ==============================` |
| `tests/test_fgt_ui_convert.py` | `============================== 20 passed in 7.35s ==============================` |
| `tests/test_fgt_show_convert.py` | `============================= 60 passed in 22.47s ==============================` |
| `tests/test_fgt_tracks.py` | `======================== 44 passed in 60.88s (0:01:00) =========================` |

Totals: frontend 24, race_view 25, tuning 16, race_rules 16, audio 6,
region 7, tools + converters 181 (11 + 16 + 30 + 20 + 60 + 44) — the
implementer's counts. Every module exited 0; no failure, no skip, no
"collected 0 items"; the ROM's md5 was the frozen one at the start and at the
end of every module (`tests_progress_{A,B,C}.log`).

Gates (each exit 0):

```
make width-check      width_lint: 0 finding(s) across 287 file(s)
make tick-check       tick_lint: 0 NEW finding(s) across 909 file(s); 352 held by the baseline
make time-check       no_wallclock: 0 NEW finding(s) across 332 file(s); 0 grandfathered by the baseline
make cleanroom        cleanroom: swept 1456 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies), 1 oversized file(s) exempted by 1 size entr(y|ies)
                      cleanroom: clean (name tripwire only — NOT a completeness guarantee)
make register         register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction
make rail-registered  rail-registered OK: 43 rail(s) under game/ present at all 10 sites (…)
```

All six were run again after this report and the paper-cut file were written (the
tripwire reads prose): each exit 0, `cleanroom: swept 1458 text files … clean`.

A seventh gate, which the brief does not list and `make gates` runs, is
**red**: `make map-check` exits 2 on one finding in this rail's own test file
(finding B3). It is not from this round.

Pinned kit ROMs:

```
make microzero racer        (after `touch game/microzero/main.asm game/racer/main.asm`, so both were re-assembled and re-linked from the tree as it stands; exit 0)
008b19045c002c1026f87696e9350472  build/microzero.sfc
c6021c66b674d3a88c89db16f4708c26  build/racer.sfc
```

---

## 3. Per-finding verdict

Method: audit-3's own instrument on the new ROM, unedited, at least over the
cases audit-3 ran; then further than it went; then the diff read against the
finding's recommendation; then the cited test read and falsified (section 4).

| # | sev | remediation says | verdict | in one line |
|---|---|---|---|---|
| **N2 → A2** | MEDIUM | fixed, measured, tested | **REMEDIATION INCOMPLETE** | Closed on the circuit audit-3 measured — every press under 92 %, the record's row exact, and the new test fails without the fix (P1). Not closed everywhere: on PINE RIDGE a SELECT in the pack costs 298 of 312 lines on PAL (95.5 %, over the 95 % the suite asserts) and 247 of 262 on NTSC; no frame dropped in 965 presses (finding B4). |
| **A1** | MEDIUM | fixed | **REMEDIATION INTRODUCED REGRESSION** | The staleness A1 was about is cured and every number the record gives for it reproduces — but the new filter hops: by audit-2's own unedited instrument the badge now changes six times in one second in the scripted podium race (audit-3's ROM: once), reverses within twelve frames five times (0), and with three cars within a car length it cycles through places two and three apart for as long as they stay together (finding B1). |
| **A3** | LOW | fixed | **REMEDIATION VERIFIED** | No one-frame blink in 14,400 frames on two consoles and three circuits; on each of 42 appearances the tiles in the arrow's cell are the patch the turn calls for; the test fails without the fix (P3). |
| **A4** | LOW | fixed (test) | **REMEDIATION INCOMPLETE** | Two of the three assertions fire (vertical flip, over 32 sprites a line). The third — a sprite wrapping past the bottom of the frame — cannot: it is asked of `Session.shown()`, which has already dropped every sprite that could wrap (finding B2). |
| **A5** | LOW | fixed (docs) | **REMEDIATION VERIFIED** | The three sentences are corrected; two small leftovers noted below. |

### N2 → A2: the frames after a rescue

**What audit-3 measured is fixed, on the circuit it measured it on, and the
record's new row is right to the line.** `scenes/race.asm:203-228`: a rescue
arms the two-frame hold as before and an eight-frame ease; while the hold
counts, the streamer is not called; for the next eight calls it is told to
stage one row and one column (`US_SMAX` = 1, read at `fgt_stream.asm:119`
and `:159`), and after that two again. Audit-3's instrument, unedited
(`n2_explore.py start`: the first event, the full grid, the throttle held
from the green, SELECT once, no pokes; the cost of every frame from the
rescue to 45 frames on, from the stamp the tests read):

| the first event (SUNSET BAY) | NTSC | PAL |
|---|---|---|
| audit-3's sweep, every frame | 164 timings, 100–263 after the green: worst **236 of 262 (90.1 %)**, none over 95 % (audit-3: 259, 17 of 158 over) | 114 timings, 120–233: worst **285 of 312 (91.3 %)**, none over (audit-3: 301, 5 of 110 over) |
| audit-3's costliest presses, now | 192 → 231 (was 257–259); 213 → 233 (259); 185 → 226 (252) | 190 → 275 (was 301); 205 → 276 (301) |
| the record's presses exactly (every 4th / every 6th frame from 100 to 420) | 80 presses: worst **240 (91.6 %)**, at 352; none over 95 %; none dropped | 54 presses: worst **287 (92.0 %)**, at 418; none over; none dropped |
| the first second and a half after the green (presses 0–100) | 34 presses: worst 219 | 30 presses: worst 270 |
| every rival rescued on the same frame (`six … both`: each one tick from its ten-second rescue, by a poke, and SELECT) | 10 timings: worst 237 | 10 timings: worst 283 |
| SELECT every 2, 3 and 7 frames for 900 frames (`mash`) | 450 / 300 / 129 rescues: worst 193 / 202 / 202; the floor right during and after | worst 246 / 257 / 257; the same |
| the game's own rescue of a car held against a barrier (`tools/fgt/rescue_load.py`) | 212, 209, 213, 205, 203: **213** | 262, 239, 234, 240, 234: **262** |
| the game's own rescue of a car ten seconds off the line (`floor4.py lost`: driven against the lap, no SELECT) | 185 | 237 |
| the probe the new test runs (eight presses) | 227, 219, 217, 231, 214, 217, 211, 220 | 271, 259, 257, 260, 267, 263, 278, 281 |

No frame was dropped in any of them.

**Further than audit-3 looked, it is not quite closed.** The same press on
the other five circuits (`start EVENT …`, both consoles):

| circuit (event) | NTSC: presses, worst | PAL: presses, worst |
|---|---|---|
| **PINE RIDGE (1)** | 111 presses, 100–297: worst **247 of 262 (94.3 %)**, at 216; 24 over 90 % | 144 presses, 100–420: worst **298 of 312 (95.5 %)**, at 190 and again at 325; 296 at 210 and 375; 295 at 180; **two at or over 95 %**; 35 over 90 % |
| SAKURA RING (2) | 20: 227 (86.6 %) | 20: 278 (89.1 %) |
| NEON HARBOR, the walled one (3) | 52, 60–315: 215 (82.1 %) | 52: 267 (85.6 %) |
| RED MESA (4) | 20: 216 (82.4 %) | 20: 271 (86.9 %) |
| GRAND CIRCUIT (5) | 25: 216 (82.4 %) | 25: 265 (84.9 %) |

965 presses in all, on six circuits and two consoles: **none dropped a
frame**. But on PINE RIDGE a SELECT in the pack is dearer than anything on
the first event: on PAL, pressed 190 or 325 frames after the green, the
frame two after the rescue — a two-tick frame — costs **298 of 312 lines,
95.5 %**: over the 95 % the suite asserts (296.4), by the pad alone, fourteen
lines from a dropped frame. On NTSC the worst is 247 of 262, a line and a
half under the bar and fifteen from a dropped frame. It is the circuit, not
a new mechanism: with no rescue at all the dearest frame of seven seconds of
throttle there is 230 lines on NTSC and 281 on PAL, against 218 and 271 on
the first event (`n2_explore.py base`), and the rescue's extra lands on top.
The profiling build's stamps (`n2_trace.py` on a build with `-D FGT_PROFILE`,
md5 `8c3c1ae7949f5e3c15c895c43572c556`; the shipping ROM rebuilt to the frozen
md5 afterwards) say where the lines go on that frame. NTSC, press 216: 30
before the tick starts, kernel 75, **streamer 26** — half of the 52 the whole
fetch cost, and 26 again on the next frame — **cars 96**, HUD 15, effects 5.
PAL, press 190, a two-tick frame: 30, kernel 134, streamer 27, cars 92, HUD
10, effects 5. On the first event the same frame is 30 + 75 + 26 + 86 + 9 +
5. So the half-pace start does what it says; what PINE RIDGE adds is in the
cars' redraw — 96 lines against 86, with five rivals within 51 texels of the
car where the first event has one at 10 and the next at 55.

That overtakes two sentences of the record (section 6): §5's "the binding
case found is a full grid … on a PAL two-tick frame: 17 lines to spare. On
NTSC it is a frame after a rescue: 22", and §8's "17 lines spare on PAL …
and 22 on NTSC". By my sweeps it is 14 and 15, both after a rescue on PINE
RIDGE. The row of the table says "on the first event" and is true as
written; the record does warn that "a worse one may exist". One did, for the
third audit running.

**The test guards the fix.** `test_the_frames_after_a_rescue_fit_too`
(`tests/fgt_region_probe.py:89-119`) presses SELECT at eight moments on the
first event on each console and asserts the forty frames after each: none
dropped, the busiest under 95 %. It fails without the fix: with `FGT_STREAM_EASE` set to 0 the module is
`1 failed, 6 passed`, on `ntsc: after a rescue a frame took 257 of 262
lines` (section 4, P1) — the control audit-3 asked for. It looks at the first event only: on
PINE RIDGE, press 190, PAL, its own assertion would fail on the shipping
ROM.

**The floor after a rescue.** The half-pace start costs four frames of
catching up and nothing that can be seen after a short rescue. `floor4.py`
(every visible Mode 7 tile in VRAM against the world file, through the
camera, on every frame after the rescue):

| rescue | jump (tiles on the longer axis) | frames with any stale visible tile | first frame from which the floor stays right | the record's bound, N / 2 + 6 |
|---|---|---|---|---|
| SELECT 30, 192 and 400 frames after the green, at speed (NTSC); 190 (PAL) | 4.2, 3.8, 1.9; 4.0 | **0** | 0 | 7–8 |
| SELECT after 60 and 200 frames driven against the lap | 6.0, 13.0 | **0** | 0 | 9, 12 |
| the game's own ten-second rescue on the walled circuit (full lock and throttle from the green; both consoles) | 4.9 | 0 | 0 | 8 |
| SELECT after 400 frames against the lap, NEON HARBOR | 119.8 | 54 | 54 | 66 |
| the game's own "lost" rescue, SUNSET BAY, NTSC | 123.6 | 58 | 58 | 68 |
| SELECT after 520 frames against the lap, SUNSET BAY, PAL | 149.5 | 71 | 71 | 81 |
| the game's own "lost" rescue, PAL | 147.2 | 70 | 70 | 80 |
| the game's own "lost" rescue, NEON HARBOR, NTSC | 141.2 | 66 | 66 | 77 |

Pictures 1, 2, 4, 6, 8, 12 and 24 frames after the SELECT at 192
(`shots/sheet_short_ntsc.png`, looked at): road, kerbs and grass are where
they belong on every one; nothing is seen. After the 133-tile rescue
(`shots/sheet_back_ntsc.png`) the car stands on what the stale map draws as
sand beside the road for about a second, with 841 of 1,476 visible tiles
wrong on each of the first thirty frames — what §8 says. (Where a run of
mine took pictures it also reports "dropped 10": that is the ten
screenshots, each of which steps the emulator a frame. The same runs without
pictures report 0.) `test_the_mode7_map_is_the_world_through_a_forward_reverse_idle_cycle`
passes; `drive_leg` waits N / 2 + 8.

One thing the hold and the ease do together that nobody had tried (finding
B5): each rescue re-arms both, so SELECT pressed again while the floor is
catching up puts the catching-up off. After the 133-tile rescue, SELECT
every 2 frames (NTSC) or 3 (PAL) for five seconds: 150 and 100 more rescues
are taken and the floor does not move — 841 of 1,476 tiles wrong on every
one of the 300 frames, and right 62 frames after the last press. Every 12
frames: right at frame 114 instead of 62. Every 30: at 74. (Audit-3's
`mash` could not see this: its car was already on the line, with nothing to
catch up.)

**Verdict.** By the yardstick audit-3 used — a frame over the 95 % the tests
assert, by the pad alone; the record's worst case beaten by an ordinary
press; a test that notices the fix — two of the three are met and the first
is met everywhere but one circuit on one console: two presses of 965, a line
and a half over, fourteen lines of margin where audit-3 found three, no
frame dropped. INCOMPLETE, narrowly; what is left is either a sentence
(state PINE RIDGE's figures in §5 / §8) and a second circuit in the probe,
or the next thing to spread.

### A1: the place badge

**What A1 found is fixed, and the record's figures for it are right.** The
rule is the one the record gives (`fgt_race.asm:1755-1790`): a count that
differs from the place shown adds its distance to a tally, a count that
agrees takes one off, and at twelve the badge takes the count. The tree's
`tools/fgt/badge_late.py` (audit-3's instrument, no tolerance, 4,800 frames
of driving in and out of the pack on the first event in the MERIDIAN GT)
gives, on my run, exactly what remediation-3 and design §3 quote:

| | NTSC | PAL | audit-3's ROM (NTSC / PAL) |
|---|---|---|---|
| longest stretch the badge differs from the true place | 104 frames, **1.73 s** | 114 frames, **2.28 s** | 4.3 s / 5.3 s |
| frames two places out | **4** | **0** | 151 / 227 |
| outside what cars within 16 texels (a car length) allow | 0 frames | 0 frames | up to 1.5 s |
| changes of the badge; most in one second | 12; 3 | 9; 2 | — |
| frames with no badge on the picture | 0 | 0 | 0 |
| "lateness", median of the passes the tool finds | 13 frames, 0.22 s | 1 frame, 0.02 s | 0.5 s |

(The tool rounds each gap to a whole texel before it asks "is this rival
ahead", so its no-tolerance row has half a texel of tolerance in it. With the
gaps unrounded, from the same run: 108 frames (1.80 s) and 3 frames two out
on NTSC, 106 frames (2.12 s) and 0 on PAL. Nothing turns on the difference.)

**Other circuits and cars, both consoles** (`badge4.py`: audit-3's oracle —
each car's nearest point of the line followed from the grid, the true place
one more than the rivals strictly further round — with the gaps unrounded;
"inout" is the tool's driver, ten seconds of the scripted driver and ten at
55 % of it; "level" holds the player level with the rival nearest it,
"level2" with the midpoint of the two rivals nearest each other, and "weave"
swaps it ahead of and behind one rival every twenty frames — all three by
throttle and brake alone, no pokes. Events: 0 SUNSET BAY, 1 PINE RIDGE,
2 SAKURA RING, 3 NEON HARBOR, 4 RED MESA. Cars: 3 BISON V8, 4 GLACIER X4,
5 MERIDIAN GT, 6 NOVALUX S):

| console | event | car | driver | frames | changes | most in a second | reversals within 12 frames | changes of 2+ places at once | longest stretch wrong | frames 2+ places out | frames outside what cars within 16 texels allow | passes: frames late |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NTSC | 0 | 5 | inout | 4800 | 12 | 3 | 2 | 6 | 108 (1.80 s) | 3 | 0 | 17, 220, there first, 13, 8 |
| NTSC | 0 | 5 | level | 3000 | 1 | 1 | 0 | 0 | 97 (1.61 s) | 0 | 0 | 17, there first, never, never, never, there first, there first, there first, there first, there first |
| NTSC | 0 | 5 | level2 | 3000 | 54 | 7 | 14 | 37 | 141 (2.35 s) | 117 | 0 | 17, 99, 77, 121 |
| NTSC | 0 | 5 | weave | 3000 | 3 | 2 | 0 | 2 | 17 (0.28 s) | 13 | 0 | 17 |
| NTSC | 1 | 6 | inout | 4800 | 8 | 3 | 1 | 2 | 88 (1.46 s) | 0 | 0 | 16, 88, there first, 5 |
| NTSC | 3 | 5 | inout | 4800 | 2 | 1 | 0 | 0 | 19 (0.32 s) | 0 | 8 | 19, 16 |
| NTSC | 3 | 5 | level | 3000 | 2 | 1 | 0 | 0 | 19 (0.32 s) | 0 | 7 | 19, 13, there first |
| NTSC | 4 | 3 | inout | 4800 | 0 | 0 | 0 | 0 | 0 (0.00 s) | 0 | 0 | — |
| PAL | 0 | 5 | inout | 4800 | 9 | 2 | 0 | 2 | 106 (2.12 s) | 0 | 0 | 16, there first, 106, 1, never, there first, 83, 19, there first, never, there first |
| PAL | 0 | 5 | level | 3000 | 36 | 4 | 7 | 23 | 58 (1.16 s) | 159 | 0 | 16, there first, there first, there first, there first, there first, 30, there first, there first, there first |
| PAL | 0 | 5 | level2 | 3000 | 22 | 4 | 4 | 11 | 72 (1.44 s) | 58 | 6 | 16, 64, there first, 0, there first, 15, 2, 5 |
| PAL | 0 | 5 | weave | 3000 | 1 | 1 | 0 | 0 | 16 (0.32 s) | 0 | 0 | 16 |
| PAL | 1 | 6 | inout | 4800 | 10 | 5 | 3 | 8 | 171 (3.42 s) | 0 | 1 | 15, never, there first, 10 |
| PAL | 2 | 4 | inout | 4800 | 16 | 4 | 0 | 9 | 108 (2.16 s) | 22 | 5 | 75, 34, 14, 13 |
| PAL | 3 | 5 | inout | 4800 | 2 | 1 | 0 | 0 | 22 (0.44 s) | 0 | 11 | 22, 18 |

(The last column is every change of the true place that then held for 45
frames, and how many frames later the badge had shown it for five frames
running; "there first" means it was already showing it.) Passes the badge
simply followed show after 5 to 19 frames on NTSC (0.08–0.32 s) and 10 to 22
on PAL (0.20–0.44 s). No badge was ever off the picture (0 of 59,400
frames). The filter does not starve: the longest the tally sat at half way
or more without the badge moving was 54 frames.

**Where it goes wrong: a clump.** One car's place along its stretch is
measured each tick, so a rival within about a car length of the player is
counted ahead on some ticks of the six-tick round and behind on others. With
ONE such rival the count flickers between two neighbouring places, each
differing count adds one and each agreeing count takes one off, and the
badge holds: that is the record's "an even flicker never", and it is so (the
"level" row on NTSC: the player held level with one rival for 46 seconds by
throttle and brake alone, one change). With TWO such rivals the count
flickers between places two apart — and a count two out adds TWO where an
agreeing one takes off one, so an even flicker now gains three a round, the
tally fills in about four rounds, the badge jumps two places, and from there
the same arithmetic walks it back. The weighting that makes the badge quick
when it is far out makes it unstable exactly where the count is least sure.

- *The record's own run has it.* NTSC, frames 1,442–1,671 of the tool's
  run: the player is truly 4TH for 108 frames and then 3RD; the badge reads
  5-3-5-3-5-3-2-4-3 — six of the run's twelve changes move it two places at
  once, two of them (3 → 5 at frame 1,560, 3 → 2 at 1,640) AWAY from the
  true place, it reverses within twelve frames twice, it never shows 4TH,
  and it shows 2ND for 22 frames in a run in which the player was never
  second. On PAL two stretches of 1.5 and 1.7 s in 4TH are never shown.
- *Audit-2's instrument, unedited* (`badge_flicker.py`: the scripted podium
  race, the first event in the HALCYON C — the race the whole-race test
  drives): `US_PLACE` changes **25** times in 6,259 race frames; **most in
  one second 6** — the badge reads 5, 3, 5, 3, 5, 2 from frame 1,315, with
  four rivals within 40 texels; **reversals within twelve frames 5**;
  changes of two or more places in one frame 14. On audit-3's ROM the same
  script gave 4 changes, 1 in a second, 0 reversals, 1 two-place change (on
  audit-2's: 456, 34, 271). On PAL: 20 changes, 5 in a second, 7 reversals.
  N3's fix was verified by audit-3 on this instrument; on it, this round
  has given some of that back.
- *Held there on purpose, by the pad alone* ("level2": after four seconds
  of the scripted driver the player is kept level with the midpoint of the
  two rivals nearest each other — throttle if behind, brake if ahead; no
  pokes). NTSC: **54 changes in 50 seconds, 7 in one second, 23 in five**;
  14 reversals within twelve frames; 37 changes of two places or more, four
  of them of THREE (5 → 2, 2 → 5); two places from the truth on 117 frames.
  In the busiest second (frames 891–951) the gaps to the four cars round
  the player move by under two texels — one rival 9–11 texels behind, two
  1–3 ahead, one 12–14 ahead: truly 4TH on every frame — and the badge reads
  5, 2, 5, 4, 3, 5, 4, 3. For the last twenty of those frames the gaps do
  not move by a fifth of a texel and the badge still walks 5 → 4 → 3: it is
  a cycle of the tally, not of the cars. PAL "level" (one rival level, a
  second 8–12 texels behind): 36 changes, 4 in one second, 15 in five
  seconds, two places out on 159 frames.
- *What bounds it.* In the clump the badge is never outside what cars
  within a car length allow (0 frames in the runs above on NTSC, at most 6
  on PAL; the 7 to 11 frames in the NEON HARBOR rows are the other thing —
  a car going by cleanly, 0.3 to 0.4 s before the badge follows): it is
  hopping among places that are each nearly true. And the staleness
  assertions hold with room: nothing was two places out for more than 25
  frames running.

So the two sentences audit-3 asked for are now true ones, and one sentence
of §3 is not: "a contested one later, an even flicker never" holds for a
flicker of one place and is the opposite of what happens for a flicker of
two. The test's readability bar — "never changing more than four times in
any second" — is met in the test's two races (events 0 and 2, the MERIDIAN
GT) and exceeded in the podium test's own (6) and by the pad (7). I have
called this a regression rather than an incomplete fix because it is
behaviour audit-3's ROM did not have, on the instrument audit-3 used to
close N3.

**Starve, oscillate, show a place not held** (the brief's three questions):
it does not starve; it oscillates, as above; and it shows places the player
does not hold — in the "inout" runs 4 of 12 changes (NTSC) and 3 of 9 (PAL)
were to a place the player had not truly held at any moment of the 90
frames before, in "level2" 34 of 54 — always a place that cars within a car
length would allow.

**The finishing place, the prize and the sting come from the finishing
order, not the badge** (`finish4.py`; the finish forced by writing laps, as
audit-3's `songs_check.py`): with the badge reading 4TH (NTSC) or 3RD with
its tally at 8 (PAL), the player sent over the line first, second, third,
fourth and — on the walled circuit — sixth: `US_PLACE` is the finishing
place on the first frame after the line, the badge's tiles two frames later,
the sting is `win` for 1–3 and `lose` for 4–6, RESULTS reads `YOU FINISHED
1ST` … with the table's prize, and the credits paid are the table's (1,500 /
900 / 600 / 400 on the first event; 300 for 6th on STREET CUP 1), on both
consoles. `fgt_race.asm:1721-1722`, `:1792-1795`: once the car has a
finishing place the tally is not consulted.

### A3: the corner arrow

`fgt_hud.asm:820-829`: an arrow whose wanted patch is not the one in its
cell is hidden only if it is already off; one that is up keeps its old tiles
until `fgth_stage` has staged the new patch (which lands in the VBlank that
also takes the frame's OAM).

- `hud_pal.py` (audit-3's, unedited): one-frame blinks of any HUD sprite
  **0** on NTSC and **0** on PAL in 1,500 frames each (audit-3: 9 and 12, all
  the arrow); on all 300 PAL two-tick frames the HUD's block is still
  byte-for-byte the frame before's.
- `arrow4.py`, the scripted driver for 3,600 frames on PINE RIDGE (both
  consoles), SUNSET BAY (NTSC) and NEON HARBOR (PAL): the arrow went off and
  came back 10, 11, 11 and 6 times; the shortest gap is 14 frames; no
  one-frame gap.
- **Does it ever come ON with a stale direction?** For each of the 42
  appearances I compared the tiles in the arrow's cell in VRAM (matched
  against the six arrow patches of the sheet) on the first frame OAM 17 is
  on the picture with what the line calls for, by my own reading of the
  path file (heading four waypoints on against ten on; 8 / 18 / 32): **42 of
  42 are the patch called for** in that frame or one of the three before it,
  and none points the other way. And while it is up: no frame on which the
  cell holds tiles the turn had not called for in the last four frames. The
  cost of the fix is on the other side: an arrow is called for and not yet
  up for at most 2 frames (NTSC) or 3 (PAL).
- The test (`test_the_corner_arrow_stays_up_through_a_change_of_grade`) reads
  OAM, drives a lap and a half, and fails on any gap under six frames;
  falsified (P3). It does not look at the tiles — the direction check above
  is mine, and is not in the suite.

### A4: `dropped_sprite_pixels`

Read, and tried (`a4_wrap.py`: the method of the game's own PPU test —
sprites written into the OAM shadow on the menu, the picture read back, then
the function called):

| case | what the PPU drew | `dropped_sprite_pixels` |
|---|---|---|
| a 16 × 16 sprite with the vertical-flip bit | — | raises: `sprite 8 is flipped vertically: this model does not mirror its rows` |
| 33 sprites on one line | — | raises: `over 32 sprites on a scanline` |
| a 32 × 32 sprite at y = 232 (its last rows wrap to the top of the frame) | **256 white pixels in the top lines of the picture** | **returns (0, 0): no assertion** |

`fgt_drive.py:217-225`: the loop is over `s.shown()`, which is the sprites
with y < 224, and for those `y + 1 + n <= 256` is true whatever the size
(223 + 1 + 32 = 256). The sprite that wraps is one with y >= 224 — not in
the list. So the wrap is neither modelled nor refused: the state A4 warned
of, for one of its three cases. It does not bite today: over eight whole
races on two consoles (`whole4.py`, every OAM entry on every frame, 68,698
frames) no sprite wraps onto the picture, none is flipped vertically, and no
line has over 32. `Session.oam()` decodes `vflip` as the report says.

### A5: three sentences

(a) §8 now says "The map test waits the bound after a rescue (`drive_leg`);
the rescue test waits a fixed forty frames for its short jump" — so:
`test_forge_gt_race_view.py:101` waits `jump // 16 + 8` frames (the bound and
two more), `test_forge_gt_race_rules.py:737` forty. (`drive_leg`'s docstring
still says "it is owed N / 2 frames".) (b) Remediation-2's N2 row carries the
correction. (c) The README's "built at the pin" was not re-worded; the
remediation report says what is and is not known, and I re-did audit-3's
check: `tad-compiler` built from the neighbouring commit `b314570` exports
`tad_audio_data.asm`, `.bin` (42,827 B) and `tad_audio_enums.inc` byte for
byte as checked in, and `check` says the project is valid and fits.

---

## 4. Falsification

Each plant is one changed line (`scratchpad/audit4/plant4.py`, an exact
single-match replacement), applied by `falsify4.sh`: check the ROM is the
frozen one, save the file, plant, `make forge_gt` (the ROM's md5 must move),
run the test, copy the saved file back, `cmp`, rebuild, check the md5 is the
frozen one again. Done last, one at a time, with nothing else running
(`falsify_all.out`).

| plant | the one line | test | result |
|---|---|---|---|
| **P1** A2 (the control audit-3 asked for) | `forge_gt.inc:155` `FGT_STREAM_EASE = 8` → `0` (the streamer comes back whole two frames after a rescue, as audit-3 found it) | `tests/test_forge_gt_region.py` (7 tests) | **RED** — `1 failed, 6 passed in 153.60s`: `test_the_frames_after_a_rescue_fit_too` — `ntsc: after a rescue a frame took 257 of 262 lines (by press: {'120': 246, '150': 245, '176': 243, '192': 257, '200': 214, '216': 243, '240': 238, '280': 247})`. And audit-3's presses on that ROM are audit-3's figures again: NTSC 192 → 257, 185 → 252; PAL 190 → 301. The fix is what the test guards. |
| **P2** A1 (the starving property back) | `fgt_race.asm:1770` `dec a` → `lda #0` (a count that agrees with the badge throws the whole tally away, so only an unbroken run of differing counts moves it — the property of the twelve-in-a-row filter, in the tally's form) | `test_the_badge_is_the_running_order_measured_along_the_circuit`, both events | **RED on one of the two, by one frame** — event 2: `the badge was two places from the true one for 46 frames running` / `assert 46 <= 45`; event 0 **passed**. The tool on that ROM shows the defect is really back — the pass at frame 1,442 is shown after 416 frames (6.9 s) where the shipping ROM takes 220 — and its longest stretch wrong is unchanged at 104 frames, so the 180-frame assertion has nothing to see. A second form — the tally frozen, `forge_gt.inc:151` `FGT_PLACE_HOLD = 12` → `60` (P2b) — is **RED on both**: event 0 on the older assertion (`frame 1904: the badge shows 2; along the circuit the player is between 1 and 1`), event 2 on `the badge was two places from the true one for 73 frames running`. |
| **P3** A3 | `fgt_hud.asm:828` `rts` → `bra @hide` (an arrow that is up and waiting for new tiles is hidden again) | `test_the_corner_arrow_stays_up_through_a_change_of_grade` | **RED** — `the arrow blinked: off for [1, 1, 1, 1, 1] frames` |
| **P4** the hold (the constant) | `forge_gt.inc:164` `FGT_MUSIC_HOLD = 2` → `0` | `test_every_circuits_song_fades_right_down_before_another_loads` | **RED** — `circuit 3: stopped at 30 of 168 ([168, 145, 122, 122, 98, 76, 54, 30])`: RED MESA's song at 18 % of its level. The four circuits the test visits before it (0, 1, 4, 2) passed: with the nought merely accepted by the driver their songs are already under a tenth; the two frames are for the songs on a 14–16 ms tick. |
| **P4b** the hold (the whole of it) | `main.asm:410` `bne @send` → `bne :+` (the load starts the moment nought is ASKED for, as before this round) | the same | **RED**, at the first circuit — `circuit 0: stopped at 34 of 176 ([176, 151, 126, 104, 81, 63, 34])`: 19 %, the README's figure for `race_a` before the hold. |

Five plants (six with P2's second form); every one of the four tests the brief names went
red for the reason its name gives. Three of them fail plainly. **The badge's
staleness assertions are the thin one**: with a filter that takes seven
seconds to show a pass they fail on one race of two, by a single frame, and
only on the "two places out" arm. They do catch the filter they were
calibrated against (the docstring's 4.3 s and 151 frames are audit-3's
measurements of it); they are not far from missing its neighbours. A
lateness assertion for a clean pass — which remediation-3 lists under "Not
done" — is what would have seen P2 at once (27 and 28 frames where the
shipping ROM takes 13 and 8).

After every plant the file was copied back and `cmp`'d identical and the
rebuilt ROM returned to `b33686e2ec55f8627005d5460a947a13`; the profiling
build (section 3) went through the same touch / build / rebuild.

---

## 5. Regression check

This round touched the race scene's tick, the streamer's slot limit, the
running-order filter, the HUD arrow, the music tick and four songs. Re-run,
with the earlier audits' scripts unedited unless said:

| what could be disturbed | re-run | result |
|---|---|---|
| PAL / NTSC tick-for-tick identity of every car's state | audit-2's `region_ticks.py` on events 2, 0, 3 × pads B and B + RIGHT, each region; compared by audit-3's `region_cmp3.py` | **Holds.** 6 × 1,418 common ticks: every car's position (whole and fraction), heading, travel direction, speed, waypoint, lap, surface, stuck and lost counters and finishing place, and the race phase: **0 differences**. `CF_PROG` differs on ~1,225 ticks of each run (as before). The badge differs on 24, 35 and 27 ticks of the three straight runs, by up to 3 places, and on none of the others (audit-3: 13 and 11 ticks, up to 4): the tally counts once a frame. Nothing the race decides reads it. No frame dropped in the twelve runs. |
| no dropped frame in a whole race, on each console | `whole4.py` (the tests' scripted driver to the flag, every frame): 8 races — the first event in the HALCYON C (both consoles), the MERIDIAN GT (both) and the AEGIR LM (NTSC); NEON HARBOR (PAL), GRAND CIRCUIT (NTSC), PINE RIDGE at 80 % pace (PAL) | **Holds.** 0 dropped frames in 68,698 frames. Busiest frame 227–242 of 262 on NTSC; on PAL 295 of 312 (94.6 %) in the MERIDIAN GT on the first event — as dear as the record's binding case — and 280–286 in the others. (Both whole-race tests pass: NTSC.) |
| the N3 badge readability audit-3 verified | audit-2's `badge_flicker.py`, unedited, both consoles | **Regressed**: 25 changes, 6 in one second, 5 reversals within twelve frames (audit-3's ROM: 4, 1, 0). Section 3, A1; finding B1. |
| the HUD on a PAL two-tick frame; blinks | audit-3's `hud_pal.py`, both consoles | **Holds.** All 300 two-tick frames: the HUD's OAM block is the frame before's. One-frame blinks: 0 and 0 (audit-3: 9 and 12). |
| the music never left quiet or silent | audit-2's `music_stress.py` — all seven parts on NTSC (40 mashed page changes, A on EVENTS 2..30 frames into its fade-in, START mashed every 2, 3 and 5 frames from power-on, 100 pause toggles, START mashed through the flag and RESULTS, the six circuits' menu → race), and `page pause events` on PAL | **Holds.** After every one of the 32 end states: `US_MVOL` 255, nothing waiting, the driver playing (0x82) the right song, at that song's own peak level — 181 title and menu; 176 / 186 / 206 / 168 / 169 / 167 for `race_a` / `e` / `b` / `c` / `f` / `d` (with the new lead `race_a`..`race_d` peak 3 to 9 lower than audit-3 read them: 183 / 209 / 174 / 176). |
| …through a song WAITING (now two frames longer) | audit-3's `music_new.py` (NTSC, all three parts: 47 end states) and its short form (PAL: 23) | **Holds.** 70 of 70: exactly the song the screen should have in the audio CPU's memory, `US_MVOL` 255, level 15, nothing waiting, peak over 150. |
| the hold delays the race song's load: is it in before the race's first tick, and does a slice land in the race? | `raceload4.py`, frame by frame from the A that picks the event, six circuits × two consoles | **In time, every time.** A at frame 0; the level is nought at frame 7; the hold is frames 8 and 9; the load starts at frame 10 with the DSP level at 0 of 156–181; the driver is playing again by frame 13–14; the race scene arrives at frame 16 and its first tick is at frame 36. No frame of the race scene with the driver loading; no non-unit step of the race's frame counter in its first 260 frames. |
| …and stacked: CONTINUE on RESULTS, then A on EVENTS 1–23 frames later (the menu's song waiting or loading when the race's is asked for) | `raceload4b.py`, 9 gaps NTSC, 5 PAL | **In time.** With gaps of 11–17 frames the race's song is still waiting or loading when the race scene arrives — for 5 to 7 frames, all before the scene's first tick (its frame counter still 0). No dropped frame; the right song, at full level, at the end of all fourteen. |
| which song plays where, including the three no test reads | audit-3's `songs_check.py`; `finish4.py` | **Holds.** `race_a` → `win` (1st, id 7) → `results` (id 9) → `garage` after CONTINUE; 4th → `lose` (id 8); RED MESA 3rd: `race_c` → `win`; SAKURA RING 6th: `race_f` → `lose`. No sprite left on RESULTS or EVENTS; HOME has the turntable's two. The driver's song id on the six circuits: 3, 10, 11, 4, 5, 6 for events 0–5 (tracks 0, 1, 4, 2, 3, 5) — the table. |
| the fade at the flag, on every circuit | `fade4.py` (the new test's method, printed; and the real flag), both consoles; audit-2's `music_cut.py` | **Holds, and better than the README says.** On all six circuits, poked or at the flag, on both consoles the old song is at **0 % of its level** when the driver stops it, ten frames after the ask, in 7–10 steps (e.g. `race_a` 176, 151, 126, 104, 81, 55, 34, 9, 3, 0). The README still describes the build before the hold (finding B6). CONTINUE on RESULTS: 164, 138, 113, 86, 36, 11, 0, 0, 0, then the load. |
| the audio project's ids | `git diff 294c526e HEAD -- assets/fgt_audio/export/tad_audio_enums.inc` | **Unchanged**: no diff. This round (`git diff 25044989..HEAD`) touches neither the project file, the enums, the effects file nor any sample: four songs' MML, the export's data, the README and the review renders. `mml/alt_v1/race_{a,b,c,d}.mml` are byte-identical to those four songs as they stood at `25044989`. `race_a`: `#Tempo 74` became `#ZenLen 144` / `#Timer 90` — a quarter note of 36 ticks of 11.25 ms where it was 24 of 16.875 ms: 405 ms either way. |
| the 32 samples; the export | `tools/fgt/gen_audio_samples.py <scratch>`; `tad-compiler ca65-export` into a scratch copy | **Byte-identical**: 32 of 32 wav files; the export's three files (the `.bin` 42,827 B); `check`: "Project is valid and will fit in audio-RAM". (The compiler is audit-3's: built from `b314570`, not the README's pin.) |
| the name tripwire | `make cleanroom`, before and after writing this | **Clean.** |
| rescues never gain ground; the garage; the showroom | the suite (`test_select_puts_the_car_back…`, `test_a_car_pinned…`, the frontend module) | pass; not re-walked by hand — nothing of theirs changed. |

**I cannot listen.** Nothing here says what the re-voiced songs or the fade
sound like. Mechanically: the four older race songs load and sound on their
circuits with their leads on `lead_saw_round` / `brass_round`, and every
fade reaches silence before the load.

**`fgt_music_tick`'s new branch, read** (`main.asm:398-425`): entered in A8
(the routine's one `sep #$20` is above it); the two new anonymous labels are
each annotated `.a8 .i16` and reached only in A8; `US_MWAIT` is a byte,
re-armed to `FGT_MUSIC_HOLD` on every frame the level is above nought and
counted down only once the driver has TAKEN the nought (`US_MVOL` = 0), so
a refused command cannot shorten the hold; the load path now leaves by
`@out` and the next frame's tick sends the volume. `US_MWAIT` is zeroed at
boot (`:512`). `make width-check` is clean. The scene tick's new lines
(`race.asm:207-228`) are all A16 / I16, and `ldx` / `stx a:US_SMAX` do not
cross a width. No finding.

---

## 6. Claims check

The numbers and statements of `docs/fgt/design.md` that changed this round.

| claim | verdict | how |
|---|---|---|
| §3 badge: "a count that differs … adds its distance from it …, a count that agrees takes one off, and at twelve the badge takes the count" | **verified** | `fgt_race.asm:1766-1790`, and the tally (`US_PLN`) read every frame of fifteen runs: it never exceeds 11. |
| §3 "A steady new order shows in a fifth of a second" | **verified for the filter; on screen it is more** | twelve counts are 0.20 s on NTSC and 0.24 s on PAL (the order is counted once a frame). With the count's own lag and the upload, passes the badge simply followed took 5–19 frames on NTSC (0.08–0.32 s) and 10–22 on PAL (0.20–0.44 s) (section 3). |
| §3 "a contested one later, an even flicker never" | **wrong for half the cases** | true of a flicker between neighbouring places; a flicker between counts TWO apart moves the badge about every 24 counts, indefinitely (B1). |
| §3 "the badge stays on screen while its new tiles upload" | **verified** | frames with no badge: 0 of 59,400 in my runs, 0 in both consoles' `badge_flicker.py`. |
| §3 "measured … over 4,800 frames … on each console (`tools/fgt/badge_late.py`)": differs from the true place "for 1.7 s (NTSC) and 2.3 s (PAL) at the longest"; "two places out on 4 frames and 0" | **verified** — the tool's output, to the figure | 104 frames = 1.73 s; 114 = 2.28 s; 4; 0. (Unrounded: 1.80 s, 2.12 s, 3, 0.) They are that run's: on PINE RIDGE in the NOVALUX S the longest is 88 frames (1.46 s) on NTSC and **171 (3.42 s)** on PAL; on SAKURA RING in the GLACIER X4 (PAL) 108 (2.16 s), with 22 frames two out. |
| §3 "a clean pass shows in a quarter of a second (median)" | **verified on NTSC; not what the PAL run says** | the tool's median "lateness": NTSC 13 frames, 0.22 s. PAL: 1 frame, 0.02 s — the median of eleven values of which five are "the badge was there already" and two are "never shown". Passes followed cleanly on PAL: 0.20–0.44 s. |
| §3 "differs from the true place only while cars are level within a car length" | **verified for the run quoted; not general** | the tool's 16-texel row: 0 frames on both consoles. On NEON HARBOR a car going by is up to 35 texels clear before the badge follows (8 frames beyond a car length on NTSC, 11 on PAL). |
| §3 "(A first version … 4.3 and 5.3 s stale, two places out — audit-3 A1.)" | **verified** | audit-3's figures. |
| §3 "The corner arrow stays up through a change of grade the same way" | **verified** | section 3, A3. |
| §3 "No song is cut": "the level then falls in eight frames, is held at nought for two more, and then the load starts" | **verified** | `raceload4.py`: nought on the eighth frame, two frames of hold, the load on the eleventh, on all six circuits and both consoles. |
| §3 "without it a song with a long tick was stopped at a third or a half of its level" | **verified in kind; the figures not reproduced** | with the hold's constant at 0 (P4) RED MESA's song is stopped at 18 % of its level (30 of 168), the four circuits the test visits before it under a tenth; with the load at the moment nought is asked for, as before this round (P4b), the first circuit's at 19 % (34 of 176). "A third or a half" is the composer's measurement on the songs' earlier timings; I did not rebuild those. |
| §5 start: NTSC 232 of 262 (88.5 %), PAL 295 of 312 (94.6 %) | **verified** | my runs of `tests/fgt_region_probe.py`: `worst_lines` 232 and 295, 0 dropped, 620 ticks and 630.0859375 texels on both. |
| §5 rescue row: "every 4th (NTSC, 80 presses) and 6th (PAL, 54) frame from 100 to 420 … worst 240 of 262 (91.6 %) and 287 of 312 (92.0 %), none over 95 %, none dropped" | **verified**, press for press | section 3, A2. |
| §5 "A car held against a barrier until the game rescues it: 213 and 262" | **verified** | `tools/fgt/rescue_load.py`, both regions. |
| §5 "The binding case found is a full grid … on a PAL two-tick frame: 17 lines to spare. On NTSC it is a frame after a rescue: 22" | **overtaken** | PINE RIDGE: 298 of 312 on PAL (14 to spare), 247 of 262 on NTSC (15), both two frames after a SELECT in the pack. |
| §5 "The race kernel is about 79 lines a tick with six cars" (not changed this round) | **a little high by my stamps** | profiling build, kernel + sound: 66–75 lines on an ordinary one-tick frame, 80–82 on a rescue's own frame, 126–134 on a PAL two-tick frame. |
| §5 "the frame it came back on — 259 and 301 …; it now comes back at half pace, one row and one column a frame for eight frames" | **verified** | audit-3's figures; the code; the profiling build: streamer 26–27 lines on each of the two frames after the hold where the whole fetch was 52. |
| §5 "These are searched cases, not a proof" | **so it proved** | see the row above the last but one. |
| §6 test counts: race_view 25, audio 6, region 7 | **verified** | section 2. |
| §8 "17 lines spare on PAL (the start, on a two-tick frame) and 22 on NTSC (a frame after a rescue) in the worst cases found" | **overtaken** | 14 and 15, as above. |
| §8 "the test that guards it sits a line and a half under its own bar" | **verified** | 295 against 296.4. |
| §8 "No frame has been seen dropped in any run on this build" | **consistent with mine** | 0 in 965 presses of SELECT, 8 whole races, 12 region runs, and everything else here, on the shipping ROM. |
| §8 floor: "two frames late and … half that pace for eight more"; "up to N / 2 + 6 frames"; "for a short rescue … nothing is seen"; "about half the visible floor is wrong for most of a second" | **verified** | section 3, A2: every long rescue came right 9–12 frames inside the bound; jumps of up to 13 tiles left no stale tile on any frame; 841 of 1,476 visible tiles for thirty frames after a 133-tile one. |
| §8 "(audit-2 measured 47 frames for a 143-tile jump, before the half-pace start added four)" | **verified as a citation** | audit-2 §3: about half the floor on each of the first 47 frames. |
| §8 "The map test waits the bound after a rescue (`drive_leg`); the rescue test waits a fixed forty frames" | **verified** | `jump // 16 + 8` (the bound and two); `advance(40)`. |
| §8 "The place badge trails the true order while cars are level within a car length, for up to about two seconds; a clean pass shows in a quarter of a second" | **incomplete** | up to 3.4 s (PINE RIDGE, PAL); and it does not only trail — in a clump it hops (B1). |
| remediation-3, A1: "It cannot starve: an order that is right more often than not always gets there" | **verified, and it is the other half of B1** | an order that is right only a third of the time gets there too, if it is two places off. |
| remediation-3, A2: "NTSC 80 presses, worst 240 …; PAL 54 presses, worst 287 …; none dropped. The pinned-car case: 213 and 262" | **verified** | as §5. |
| remediation-3, "Went in at the same time" 2: "`race_b` at 46 % at the flag, three others at 32 %" | **not re-measured** | the same: 18 % and 19 % are what I saw, on today's songs with the hold out; the 46 % was `race_b` before it was re-timed. |

---

## 7. New findings

HIGH = wrong behaviour a player would hit, a false claim, or a test that
cannot fail. MEDIUM = real but contained. LOW = polish. As the two audits
before this one did, where a sentence of the record or a line of a test is
wrong without a player-facing consequence I have rated the consequence and
say so.

| # | sev | finding | evidence | action |
|---|---|---|---|---|
| **B1** | MEDIUM | **In a clump the badge hops between places two and three apart, several times a second — this round's filter gives back part of what N3's fix bought.** A count two places from the badge adds two to the tally where an agreeing count takes off one, so when the count flickers between places two apart (two rivals within a car length of the player: the six-tick round of the one-car-a-tick measure does that by itself) each wins in turn, about every 24 counts, for as long as the cars stay together. Introduced this round. | Section 3, A1. Audit-2's `badge_flicker.py`, unedited, the scripted podium race: 25 changes, **6 in one second** (5, 3, 5, 3, 5, 2), 5 reversals within twelve frames, 14 changes of two or more places — audit-3's ROM: 4, 1, 0, 1. PAL: 20, 5, 7, 15. The record's own instrument run: 5-3-5-3-5-3-2-4-3 while the player is 4TH and then 3RD; 2ND shown for 22 frames and never held. By the pad alone, held between two rivals (`badge4.py … level2`, NTSC): 54 changes in 50 s, **7 in one second**, 23 in five, four changes of three places; in the busiest second the gaps do not move two texels and the true place is 4TH throughout. Never outside what cars within a car length allow (0 frames NTSC; at most 11 PAL). The test's bar ("never … more than four times in any second") is met in its own two races and nowhere asks about a reversal. `fgt_race.asm:1775-1785`; design §3 "an even flicker never", §8. | Let every differing count add ONE (the tally then cannot be walked by an even flicker of any width; a badge three places out takes 0.2 s to move instead of 0.07), or show the count seen most often over the last N. Run the badge test's readability assertions on the podium race too (event 0, the HALCYON C) and add "no reversal within twelve frames". Correct §3 and §8. |
| **B2** | LOW | **One of A4's three new assertions cannot fire.** `dropped_sprite_pixels` asserts no sprite wraps past the bottom of the frame, over `Session.shown()` — sprites with y < 224, for which the assertion is true whatever they are. A sprite that does wrap (y ≥ 224, large) is not in the list: neither modelled nor refused. (On the brief's rubric an assertion that cannot fail is HIGH; rated here by what it costs, as A4 was: nothing wraps in the game today.) | `a4_wrap.py` (section 3, A4): a 32 × 32 sprite at y = 232 is drawn by the PPU across the top lines of the picture (256 pixels) and the function returns `(0, 0)`. `tests/fgt_drive.py:217-225`. No sprite wraps onto the picture in 8 whole races (68,698 frames, every OAM entry). | Ask it of `s.oam()`: no entry with `y + 1 + n > 256` and a column on the picture. |
| **B3** | MEDIUM | **`make map-check` is red on this branch, and has been since the rail's first commit.** One finding, in this rail's test file: a CGRAM address written as a literal. `make gates` runs `map-check`, so neither `make gates` nor the landing gate can be green on this tip. No brief or audit of this rail lists the gate — which is how four audits each reported "six gates, exit 0" past it. Not from this round. | `make map-check`: `tests/test_forge_gt_race_rules.py:784: [map-literal-address] write_bytes is addressed with the literal $0102` … `map_lint: 1 NEW finding(s) across 332 file(s); 1546 accessor call site(s) examined, 0 baselined`, exit 2. `git log -S'(128 + 1) * 2'`: `556a78b8`. `Makefile:3197` (`run map-check` inside `gates`). The literal is CGRAM index 129 — OBJ palette 0, colour 1: a hardware position, not an allocation. | The lint's own override with its reason (`# MAP: ok — …`), or derive the address. Name the gates in the next brief from the Makefile, not from the last brief. |
| **B4** | LOW | **What is left of A2: on PINE RIDGE the frame two after a SELECT in the pack is over the suite's 95 % on PAL, and the record's binding case is overtaken a third time.** (A2's remainder, listed so that it has an action. No frame is dropped.) | Section 3, A2: PAL 298 of 312 (95.5 %) at presses 190 and 325, 296 at 210 and 375, 295 at 180; NTSC 247 of 262 (94.3 %) at 216. Profiling build: cars 96 / 92 lines there against 86 on the first event; streamer 26–27 (half pace). §5 "17 lines to spare … 22", §8 "17 … and 22": 14 and 15. `tests/fgt_region_probe.py:100` enters event 0 only. | State PINE RIDGE's figures in §5 / §8; give the probe a press there on each console (PAL 190 would fail today — so either the bar or the cars' redraw moves first). |
| **B5** | LOW | **SELECT pressed again after a long rescue holds the stale floor where it is.** Each rescue re-arms the two-frame hold and the eight-frame ease, and a rescue of a car already on the line still counts as one. Pressed every two or three frames the streamer never runs. Present since the hold (audit-2's N2 fix); the ease makes each press dearer. A player who is put back, sees the wrong floor and presses again is the case. | `floor4.py backmash` (section 3, A2): after a 133-tile rescue, SELECT every 2 frames for 300 frames — 150 rescues taken, 841 of 1,476 visible tiles wrong on every frame, right 62 frames after the last press; PAL every 3 frames: 376 of 1,463 throughout. Every 12 frames: right at frame 114 (62 without); every 30: at 74. `scenes/race.asm:203-209`. | Arm the hold and the ease only when the rescue moved the car (or only when neither is already counting). |
| **B6** | LOW | **The audio README describes the fade as it was before the hold.** It says a song is stopped at 19 % (`race_a`, `race_b`, `race_e`) or 32 % (`race_c`, `race_d`, `race_f`) of its level at the flag, and that "under a frame keeps the fade stepwise; about 11 ms or less gets the whole ramp". On the shipping ROM every one of the six is at 0 %. (The figures fit the code before the hold: P4b stops `race_a` at 19 %.) | `assets/fgt_audio/README.md:138-152`; `fade4.py`, both consoles, poked and at the real flag: last level before the driver stops the song 0 of 167–206 on all six. | Re-measure the paragraph on the shipping ROM (it is one run of the new test's method). |
| **B7** | LOW | **"No opaque pixel dropped" is true of the two cars the whole-race tests drive, not of the game.** Not from this round; found while counting the absences A4 asserts. The same function, the same scripted driver, the same event, another car: the MERIDIAN GT is over 34 slivers on 200 of 6,137 frames (3.3 %; 40 at most) and loses 1,390 opaque pixels by the test's own count on NTSC, 17,266 on PAL (202 of 5,161 frames); the AEGIR LM: 252 frames, 3 pixels. The tests' HALCYON C: 7 frames (0.10 %), 38 at most, 0 pixels (PAL: 12 frames, 0) — the record's figures. (The function counts a partly covered sprite as wholly dropped, so these are upper bounds — audit-3, section 6.) | `whole4.py EVENT PACE MODEL` (section 5). Design §5 "over 34 on about one frame in a thousand of the scripted podium race (38 at most); opaque pixels in the dropped slivers: 0" and §8 "38 slivers on a line on 0.13 % of the frames of the scripted podium race" are true as scoped; §8's "Effects are dropped first by construction; then the top rows of the nearest car" is where the rest goes. | Say in §8 that the figures are one car's, with the MERIDIAN GT's beside them; or look at which sprites lose the pixels before deciding it matters. |
| **B8** | LOW | **Small things that are not quite what is there.** (a) `tests/test_forge_gt_region.py` opens `runtime: ~40 s (two forked probes, one per region)`; each probe now boots eight more sessions and the module took 153.6 s (2:34) with nothing else running. (b) `drive_leg`'s docstring says the map is owed N / 2 frames; the code gives N / 2 + 8. (c) `tools/fgt/badge_late.py` rounds each gap to a whole texel before its "no tolerance" row; the figures the record quotes from it are half a texel generous (1.73 s for 1.80, 2.28 for 2.12, 4 frames for 3). (d) Design §3's "a quarter of a second (median)" is the NTSC run's; the PAL run's median is 0.02 s and means nothing (section 6). (e) Design §5's "about 79 lines a tick": 66–75 by the profiling build's stamps on an ordinary frame. | sections 3, 6 | Re-measure (a); reword the rest. |

Not findings, checked because they looked like they might be: the hold
before a load never leaves a song's load to land in the race (it is in two
frames before the scene changes and twenty-two before the first tick; even
stacked behind the menu's song it is in before the first tick); a refused
volume command cannot shorten the hold; the badge's tally cannot pay the
wrong purse or play the wrong sting (the finishing order is used the moment
there is one); the arrow never comes on with tiles the turn did not call
for; the badge differing between the consoles for a few ticks changes
nothing the race decides; the "dropped 10" in two of my own logs is ten
screenshots.

---

## 8. Aggregate verdict

**REGRESSION** — one, MEDIUM, contained (B1) — with two findings not yet
closed.

- **Closed** (REMEDIATION VERIFIED): **A3** — the arrow no longer blinks and
  never comes on stale; **A5** — the sentences.
- **A1: the staleness is fixed; the fix brought a regression.** Everything
  the record now says about how long the badge can be wrong reproduces to
  the figure, and the test that asserts it fails without the fix. But the
  filter that cured the starving hops: by the instrument audit-3 closed N3
  with, the badge in the podium race now changes six times in a second where
  it changed once, and with three cars within a car length it cycles through
  places two and three apart with nothing moving. It is always a place a car
  length would allow, and it is one line to change (B1).
- **Remains: A2, narrowly.** On the circuit audit-3 measured, every press is
  under 92 %, the record's row is exact, and the test fails without the fix.
  On PINE RIDGE two presses of 144 on PAL put the frame two after the rescue
  at 95.5 %, over the bar the suite asserts, fourteen lines from a dropped
  frame; the record's "binding case" is not the binding case (B4). No frame
  was dropped in 965 presses, eight whole races and everything else here.
- **Remains: A4, by one assertion.** Vertical flip and the 32-sprite limit
  are refused; the wrap is not (B2).
- **New:** B1 (MEDIUM, the regression); B3 (MEDIUM, not from this round: a
  gate of the kit is red on this rail and nobody's brief lists it); B2, B4,
  B5, B6, B7, B8 (LOW).
- **Nothing else that was verified earlier has regressed** in what I
  re-ran: the two consoles are tick-for-tick identical in everything the
  race decides; no frame is dropped in a whole race on either; the music
  could not be left quiet, silent or on the wrong song, through the longer
  wait as well; every screen and circuit plays its own song and the three
  no test reads play where they should; the flag's and CONTINUE's fades now
  reach silence; ids, samples and the export are as they were or reproduce
  byte for byte; the name tripwire is clean.
- **The two audio changes are sound as far as they can be checked without
  ears**: the four older songs are the same notes at the same tempo on the
  new lead, the originals are kept byte for byte, and the hold does what it
  is for — the old song is at nought on every circuit before the driver
  stops it — without delaying any load into the race.

What stands between this tree and REMEDIATION VERIFIED is small: the
badge's weighting (B1) and a test that looks at the race in which it shows;
PINE RIDGE in the record and in the probe (B4); the wrap assertion asked of
all of OAM (B2). B3 is one comment line and should go in with them.
