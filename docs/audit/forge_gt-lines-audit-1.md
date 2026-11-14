# SUPERFORGE GT — the baked-lines rollout: audit-1

Independent audit (audit-1) of the rollout of baked lines to all six
circuits, against the owner's words and the implementer's record
(`docs/audit/forge_gt-lines-impl.md`). Research only: no code was changed,
nothing was remediated. Everything cited below was re-run by this audit on
the emulator (Mesen2 lockstep core) unless it says otherwise. I cannot play
or hear the game: where a verdict needs a person's hands or eyes on a moving
picture, it says so.

Scratch (scripts, logs, JSON, screenshots): `<scratch>/lines_audit1/`.

## 1. What was audited, and how

| | |
|---|---|
| Head | `d681a89f` (`claude/fgt-baked-lines`), checked out detached; the spike began at `75d530d9`, the rollout after `0591f2ce` |
| ROM | `make forge_gt` → `build/forge_gt.sfc` **`6317cea493421956f97f1be45544ea6e`** — the record's md5; the same from a fresh copy of the tree (no `build/`) in scratch, so the build is deterministic. 4,194,304 B |
| Frozen copies | `f0` (the ROM above, `build/assets/fgt` as `assets/`, the generated `.inc`s, `symbol_map.json`); `prof` (the same source, `make forge_gt FGT_DEFS="-D FGT_PROFILE"`, md5 `79b5b61c…`, built in the scratch copy of the tree); the base ROM `78e5c826…` (75d530d9, the round-3/audit-8 game: the old steering AI) from audit-8's frozen copy |
| Emulator runs | every process its own `SF_MESEN_HOME`; the emulator scripts read the frozen copies, never `build/`. Scripts: `races.py` (a whole race read every frame), `knock.py` (the player shoves a rival), `pass_try.py` (the player tries to pass one rival inside / outside), `passwatch.py` + `pw_detail.py` (the pass test's own scenario, read through the kernel's contact hold), `fscan.py` (frame scans with stresses), `prof_probe.py` (the profiling build, frame by frame), `e6_region.py` (PAL / NTSC identity with presses, audit-8's method) |

The machine was shared and heavily loaded (load 20–40 on 8 cores) for most
of the audit; wall times below are long for that reason, not because the
tests are slower than the record says.

## 2. Suites and gates (verbatim)

One pytest process per module, all in parallel, each its own
`SF_MESEN_HOME`; ROM md5 before and after the run `6317cea4…` both times.

| module | result (pytest's last line) |
|---|---|
| test_forge_gt_frontend.py | `31 passed in 497.16s (0:08:17)` |
| test_forge_gt_race_view.py | `26 passed in 1722.92s (0:28:42)` |
| test_forge_gt_tuning.py | `22 passed in 1794.96s (0:29:54)` |
| test_forge_gt_race_rules.py | `22 passed in 5293.08s (1:28:13)` |
| test_forge_gt_audio.py | `7 passed in 432.38s (0:07:12)` |
| test_forge_gt_region.py | `11 passed in 2164.14s (0:36:04)` |
| test_forge_gt_lines.py | `8 passed in 1854.02s (0:30:54)` |
| test_fgt_tools.py | `13 passed in 242.23s (0:04:02)` |
| test_fgt_cars_convert.py | `16 passed in 11.68s` |
| test_fgt_sky_convert.py | `30 passed in 14.11s` |
| test_fgt_ui_convert.py | `20 passed in 7.09s` |
| test_fgt_show_convert.py | `60 passed in 19.65s` |
| test_fgt_tracks.py | `44 passed in 64.04s (0:01:04)` |
| **total** | **310 passed, 0 failed** (the record's 310 reproduced) |

Gates, each `make <gate>` exit status and its summary line:

| gate | exit | summary |
|---|---|---|
| width-check | 0 | `width_lint: 0 finding(s) across 288 file(s)` |
| tick-check | 0 | clean against the baseline |
| time-check | 0 | clean |
| cleanroom | 0 | `cleanroom: swept 1382 text files, 0 zip(s); 3 hit(s) exempted by 2 allowlist entr(y|ies) … clean` |
| map-check | 0 | clean against the baseline |
| register | 0 | `register OK: census matches the tree (207 dirs); demand lint reached 18/25 demand rows and found no contradiction` |
| rail-registered | 0 | clean |
| `make microzero racer` | 0 | `008b19045c002c1026f87696e9350472  build/microzero.sfc`, `c6021c66b674d3a88c89db16f4708c26  build/racer.sfc` — unchanged |

`make gates` (the kit's whole suite) was not run (as in the record).

## 3. The owner's requirements, re-derived and checked

What a player would SEE if each requirement held, written before measuring:

- **Rejoin.** A rival the player shoves keeps going forward, keeps (or
  regains) its speed, and drifts back to its line over a car-length or
  more — its nose never swings more than a few degrees off the road's
  direction, it never jumps sideways, never stops, never steers back into
  the player's car.
- **Passing.** When a rival is quicker than the one ahead of it, it gets by
  — on a straight by moving across, in a bend on another line — without the
  two cars touching and without either leaving the road; a rival never moves
  into the player's car.
- **Slow wide / fast inside.** In a bend the two quickest rivals are visibly
  nearer the inside than the two slowest; the quick ones are harder to
  pass than the slow ones.
- **Off the road.** Rivals stay on the road unless the player puts them
  off; they are never rescued for their own mistakes.

### 3.1 Rejoin — ✗ (natural in every scripted shove; a rival pushed more than 32 texels off its line teleports)

**A teleport in a real race (A1-0).** In the GRAND FINAL with the `brake`
bracket driver — the race the record cites as the bracket's win by 3.23 s,
reproduced here exactly — the player leans on the leader (car 5, INSIDE
line) for 48 contact ticks (race ticks 2808–3050) and walks it to
**−36.5 texels** off its line, onto the grass (`races_tr.py`, trace
`logs/tr_brake_11.log`). When the contact hold ends (tick 3059) and the
rejoin starts, the car **jumps 64 texels across the road** (Y 2414 → 2478,
its offset −36.5 → **+27.6**: onto the grass on the OTHER side), runs there
for 42 ticks, and at tick 3101 **jumps back** 50 texels (offset +31.5 →
−31.9), then rejoins. Its speed is untouched (~700): nothing is rescued —
`races.py` counted the two jumps as "rescues" by position, which is how
this was found.

The mechanism, exactly: `fgtl_bump` limits a push to 28 texels from the
CENTRE line (`FGT_LN_ROOM`), not from the car's own line, and the INSIDE /
WIDE lines sit up to 12 texels off the centre, so the offset from the line
(CF_LAT) can reach ~40 texels. `fgtl_rejoin` keeps `CF_ML0 = LAT >> 6`
(−146 quarter texels here) and clamps only its COPY for the run length to
127. `fgtl_maneuver` then forms `ML0 × curve` with `fgtl_qmul`, a 16-bit
product: 146 × 255 = 37,230 ≥ 32,768, and the sign flips — 37,230 negated
is +28,306, ÷ 4 / 256 = **+27.64 texels**, the offset the trace shows to
the hundredth. When the curve falls under 225 (146 × 224 < 32,768) the
product is right again: the second jump. Any rival pushed more than 32
texels off its line (an INSIDE car pushed out, a WIDE car pushed in) does
this; the knock test's shoves stop at ≤ 23 texels and never reach it.

**Every other shove** (the 42 below) is what the owner asked for:

`knock.py`: the player's car put 14 texels beside a rival (4 behind), angled
5–35° into it, 0–0.5 texel a tick quicker, steering into it until 3, 6, 12
or 20 contacts (or two seconds), then either coasting away or holding its
own place across the road beside the rival. 42 knocks: six circuits; the
WIDE car 1, the WIDE car 2, the MIDDLE car 3, the INSIDE pole car 5; on
straights (the centre turning ≤ 1/256 over 8 stations, ±10 stations) and in
bends (≥ 14/256); both sides. Every tick recorded: the rival's offset, its
heading against its line's, speed, pace, maneuver, contact hold, the floor
under it, and the player's place across the road (`<scratch>/lines_audit1/logs/kn_*.json`,
summary `logs/knock_sum.txt`).

| measure, from the first tick the rival is free (contact hold over) | worst of 42 |
|---|---|
| pushed off its line | 3–23 texels (the push itself, not the rejoin) |
| rival's heading change in a tick beyond its line's own turn | **1.19°** (GRAND CIRCUIT straight, 35° shove) — the S-curve, not a steer |
| rival's heading off its line's | **7.0°** (the FIRM curve's steepest is 7.4°) |
| position step beyond its speed in a tick (a teleport would be texels) | ≤ 2.1 texels, and that on the outside of a bend 20 texels out (a longer arc than the centre line it is paced on) |
| ticks from free to back on its line | 16–200 (0.3–3.3 s) |
| rival on grass, sand or a wall | 0 ticks in all 42 |
| rival's speed falling while under its pace, on the road, not in contact | only where it was FOLLOWING a car ahead (checked in the traces: the speed falls at `FGT_LN_DECEL` to that car's, e.g. PINE RIDGE straight 781 → 559); never from the rejoin itself; every rival not following anyone was back on its line at its speed at release or higher |
| rival steering back INTO a player who holds its place beside it | no case: re-contacts after the release (6 cases, up to 27 ticks) were all the PLAYER's car still sliding into it or nudging its rear (traces: `fwd` < 0, the rival's offset moving away) |

The traces show one thing the record doesn't spell out: while a contact
holds (8 ticks after each touch) the rival is moved across a texel a tick by
the push, so a player leaning on a rival for 3–4 s walks it 20–25 texels off
its line before the rejoin starts (STREET CUP 1, below: onto a wall texel).

Stills (every 2nd tick; `shots/ks_5_straight`, `ks_5_bend`, `ks_4_bend`,
contact sheets `shots/sheet_knock_straight.png`, `sheet_knock_bend.png` and
the GIFs beside them): the shoved car drifts back on a gentle curve, nose
within a few degrees of the road, no jump between frames. **I cannot judge
feel from stills**; nothing in them looks like a snap or a hard turn.

### 3.2 Passing — ✗ (not met: passes are rare, a stuck rival crawls, contact is not prevented, and the tests cannot see contact)

**How often rivals pass in a race** (`races.py`, whole races, every frame;
an order change between two rivals along the lap held two seconds, plus the
kernel's `US_PASSN`):

37 distinct whole races (the twelve events with the sweep driver on both
consoles, `late3` on six, `brake` on two, the pack driver on five; table in
§3.4): **33 with no change of order between two rivals at all**; the other
four (PRO TROPHY 1 sweep on both consoles, STREET CUP 1 and WORLD GP 2 with
the pack driver) have 2, 2, 2 and 4, every one of them cars 1 and 2 — the
two slowest, both on WIDE — swapping places after the player's driving had
disturbed them. `US_PASSN` totals 17 over the 41 runs, most of them
abandoned passes (A1-9).

So in the twelve events as designed, rivals essentially never pass one
another. That is by construction (record §5: each grid is the pace order,
`fgtl_form` keeps it to 48 stations, the slower car "lets in" a quicker one
at the start) — the passing machinery is only exercised when something
makes a rival slower than the one behind it.

**When a pass IS needed** — the pass test's own scenario (`passwatch.py`:
the player parked off the circuit, one rival's top speed cut at the green,
as `test_passes_are_made_on_another_line_without_touching` does):

| scenario | order changes held 2 s | US_PASSN | rival-rival contacts the kernel registered (CF_HIT re-armed to 8) | frame-end box overlaps (what the test reads) |
|---|---|---|---|---|
| GRAND FINAL, pole cut to 3.5 t/tick (the test's exact setup) | 7 | 2 | **34 contact ticks, cars 2 and 5, ticks 7600–7693** | 0 |
| STREET CUP 3 (same circuit), pole cut to 3.5 | **0 in 9,419 frames (157 s)** | 2 | 0 | 0 |
| ROOKIE CUP 1, pole cut to 3.0 | 1 | 3 | 0 | 0 |
| WORLD GP 1, car 4 cut to 3.25 | 3 | 1 | 0 | 0 |

Three defects show:

1. **Two rivals on different lines run into each other where the lines
   converge, and nothing stops it** (A1-1). `pw_detail.py` on the GRAND
   FINAL case, ticks 7541–7660: car 2 on WIDE (`across` +9.8 → +5.2 texels)
   and car 5 on INSIDE (−11.0 → −4.8) are LEVEL (same station) where the two
   lines cross the road between bends; from tick 7601 they touch every 4–5
   ticks for 1.5 s, each push walking the other off its line (LAT ±13 by
   tick 7659), their boxes 10–11 texels apart at each frame's end. Neither
   follows the other: `fgtl_seek` only sees a car 1–3 stations AHEAD
   (`fgtl_gap … beq @snj`, `fgt_lines.asm:2071–2073`), so a car level with
   it on a converging line is invisible to both.
2. **A rival that abandons a pass can crawl for many seconds** (A1-2).
   `pw_detail.py` on STREET CUP 3, ticks 200–9000: car 4 (home INSIDE),
   yielding (PASS 139 = yield to car 5) on the WIDE line from tick 2964 to
   3812 — **14.1 s**, 616 ticks of it at 384 (`FGT_LN_CRAWL`, 1.5 texels a
   tick, against its pace of 5–7) — while car 5 was 5 to 23 stations AHEAD
   of it. The yield's speed is "the passed car's speed less 1, never under
   1.5" for as long as the yield lasts (`fgtl_tick`, `fgt_lines.asm:1095–1128`),
   and the yield only ends in `@home` when its own line's strip is clear
   (`fgtl_clear`, `:2524–2543`); while it is not, `fgtl_pass` returns with the
   yield still set, whatever the gap. The same in a normal race: STREET CUP
   1 with the pack driver (`ra_ntsc_noline_3`), car 2 yielded 3.2 s, 103
   ticks at 384. A rival doing 1.5 texels a tick mid-straight is something a
   player sees (and runs into).
3. **The tests that claim "without touching" cannot see a touch** (A1-3).
   `lines_watch.py` (the pass test) and `test_the_field_leaves_the_grid_…`
   test two rivals' boxes overlapping at the END of a frame. `fgtr_collide`
   has by then pushed any touching pair a texel apart each along the axis
   they are furthest apart on, so a touch resolved in its own tick never
   shows: the GRAND FINAL run above has 34 contact ticks and **0** frame-end
   overlaps. The kernel's own witness is CF_HIT (`fgtl_bump` re-arms it to
   8 on every contact tick). As written, the pass test passes on the run in
   which two rivals grind together for 1.5 s.

Also: an abandoned pass is counted as a pass (A1-9): `@home` keeps
`PS_CAR`, drops `PS_YIELD` and sets `PS_HOME` (`:2546–2551`), and the
maneuver's end then `inc a:US_PASSN` (`:1597–1601`). Races with
`US_PASSN` 1 and no order change (STREET CUP 1, PRO TROPHY 3, WORLD GP 2)
are such aborts; the pass test's `passn >= 2` can be met by aborts.

Rival vs player: a rival never brakes for the player or avoids it (the
player is not "a car in the way": `fgtl_seek` starts at car 1); a
pass/merge waits for the player to be 64 texels away, but a rejoin or a
move back home after a pass does not look. Measured: 1–3 contact episodes a
race in which the rival's own line carried it across into a player level
beside it (`kind = across` in `races.py`: the rival's offset moved ≥ 1
texel toward the player over the 8 ticks before, the cars level) — e.g.
WORLD GP 1 with `late3`, car 4, 11 ticks at 4.9 texels a tick, twice at the
same station (469). Brief, at matched speed, and the rest of the
episodes were the player's doing. LOW (A1-7).

Stills of passes (`shots/ps_11`, `ps_9`: the field behind a slowed car,
the camera on the player behind it; `shots/sheet_pass_bend.png`): passes
happen ahead of the camera and are small; I could not see a cut-across in
them, and I cannot judge them as a player would.

### 3.3 Slow wide / fast inside — partial

**The positions** (`races.py`, every rival every tick from its first lap,
on its line and not in contact, at stations where the centre turns ≥ 10/256
over 8 stations; offset from the kernel's own centre, + toward the bend's
inside), in every one of the whole races run: the pole and car 4 (INSIDE)
+10.3 to +11.5 texels, car 3 (MIDDLE) +2.3 to +4.2, cars 1–2 (WIDE) −8.7 to
−9.6 — 19–21 texels apart on five circuits. **SAKURA RING** (ROOKIE CUP 3,
PRO TROPHY 2) is the exception: +4.7 / +1.3 / −3.6, **8.3 texels** between
the quick pair and the slow pair (the baked lines there: INSIDE −WIDE under
9 texels at 48 % of its bend stations, `spread.py`): less than half a car's
width, which a player will hardly see (A1-8).

**Harder to pass?** (`pass_try.py`: the other four rivals parked half a lap
away; the player's stock car put 36 texels behind one rival 8 stations
before a bend, 1.5 texels a tick quicker, aiming 20 texels to the bend's
inside or outside of it, braking as the sweep driver does; ticks until 20
texels ahead):

| circuit, bend (station, turn /256 over 8 st.) | rival (line) | player goes | ticks to 20 texels ahead | contact ticks | player ticks off road | rival pushed off its line |
|---|---|---|---|---|---|---|
| GRAND CIRCUIT 71 (17) | pole (INSIDE) | inside | **97** | 1 | 1 | 1.0 |
| | | outside | 138 | 3 | 0 | 2.9 |
| | car 1 (WIDE) | inside | **106** | 0 | 0 | 0 |
| | | outside | 290 | 24 | 0 | 18.2 |
| GRAND CIRCUIT 109 (14) | pole (INSIDE) | inside | **105** | 2 | 0 | 1.0 |
| | | outside | 222 | 2 | 1 | 1.9 |
| SUNSET BAY 246 (16) | pole (INSIDE) | inside | 164 | 6 | 0 | 3.2 |
| | | outside | 164 | 0 | 0 | 0 |
| | car 1 (WIDE) | inside | **127** | 0 | 0 | 0 |
| | | outside | not by in 360 | 13 | 0 | 3.1 |
| RED MESA 281 (−20) | pole (INSIDE) | inside | **101** | 0 | **9** | 0 |
| | | outside | 151 | 5 | 0 | 5.0 |

(`logs/pt_*.json`; one scripted approach each, so a few ticks either way
mean little.) The owner's words were "make it harder for the player to
pass". The INSIDE line does take the short way away from the player — a
WIDE-line rival is passed on the inside without a touch, an INSIDE-line
rival on SUNSET BAY costs 37 ticks more and six contact ticks, on RED MESA
a wheel on the grass. But on GRAND CIRCUIT the inside of an INSIDE-line
rival is the QUICKEST way past of all (97 ticks, one touch, the rival moved
a texel): the line leaves a car's width inside it, and a rival never
defends, closes the door or answers a car alongside. Passing a WIDE-line
rival on the outside is what is hard (it runs out wide into the player). And barging works: the pack driver
(which never pulls out and simply drives into whoever is ahead) is on the
podium in every event the record lists and wins STREET CUP 1 (reproduced
here: `ra_ntsc_noline_3`, 1st by 0.85 s). The lines-by-pace PLACEMENT is
met; "harder to pass" is not shown (A1-5).

### 3.4 Grass, walls, rescues — ✓ for the rivals' own driving; partial where the player pushes

Over the 37 distinct whole races (both consoles; sweep, bracket and pack
drivers): **no rival rescue** (`CF_STUCK` never reached the rescue in any
trace inspected; the two position jumps `races.py` flagged in the `brake`
GRAND FINAL are A1-0's teleport, not rescues), and **no rival off the road
by its own driving**. Off the road only where the PLAYER pushed it:
STREET CUP 1, car 3 walked 25 texels by the sweep driver leaning on it,
**5 ticks (NTSC) / 4 ticks (PAL) on a WALL texel** (surface 4; the record
says "on the grass at the road's edge"); GRAND FINAL `late3` car 4, 20
ticks; GRAND FINAL `brake` car 5, 63 ticks (A1-0); WORLD GP 2 pack driver
car 4, 4 ticks. The push is limited to 28 texels from the centre
(`FGT_LN_ROOM`), not to the floor (A1-6). Rival-rival contact (the kernel's
own CF_HIT, in the 28 runs instrumented for it): **0** in every normal race.

The races (place and margins from every car's flag tick; "rival-rival
contact" and "player-rival episodes" are `n/a` for the runs made before
`races.py` read CF_HIT; "yields": a rival's spans in `PS_YIELD` — start,
end tick, seconds, lowest speed, ticks at ≤ 400, PASS — for the runs made
after it recorded them):

| event | console | driver | run | place | leader ahead at its flag (s) | won by (s) | US_PASSN | order changes held 2 s | rival-rival contact ticks (CF_HIT) | player-rival contact episodes | rival ticks off road | on a wall texel | rival rescues | worst frame before / after the flag (lines) | dropped | yields |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ROOKIE CUP 1 | ntsc | late3 | ra | 2 | +0.02 |  | 0 | 0 | 0 | {'player': 3, 'across': 1} | 0 | 0 | 0 | 223 / 165 | 0 | n/a |
| ROOKIE CUP 1 | ntsc | noline | ra | 3 | +0.92 |  | 0 | 0 | 0 | {'player': 24, 'across': 3} | 0 | 0 | 0 | 218 / 181 | 0 | {'2': [[390, 438, 0.8, 470, 0, 167]]} |
| ROOKIE CUP 1 | ntsc | sweep | ra | 2 | +0.53 |  | 0 | 0 | n/a | n/a | 0 | 0 | 0 | 223 / 164 | 0 | n/a |
| ROOKIE CUP 1 | ntsc | sweep | ra2 | 2 | +0.53 |  | 0 | 0 | 0 | {'player': 3, 'across': 1} | 0 | 0 | 0 | 223 / 164 | 0 | {'2': [[390, 438, 0.8, 471, 0, 167]]} |
| ROOKIE CUP 1 | pal | sweep | ra | 2 | +0.53 |  | 0 | 0 | 0 | {'player': 3, 'across': 1} | 0 | 0 | 0 | 259 / 200 | 0 | n/a |
| ROOKIE CUP 2 | ntsc | late3 | ra | 2 | +1.73 |  | 0 | 0 | 0 | {'player': 5} | 0 | 0 | 0 | 214 / 154 | 0 | n/a |
| ROOKIE CUP 2 | ntsc | sweep | ra | 2 | +0.93 |  | 0 | 0 | n/a | n/a | 0 | 0 | 0 | 214 / 159 | 0 | n/a |
| ROOKIE CUP 2 | pal | sweep | ra | 2 | +0.92 |  | 0 | 0 | 0 | {'player': 6, 'across': 1} | 0 | 0 | 0 | 261 / 208 | 0 | n/a |
| ROOKIE CUP 3 | ntsc | sweep | ra | 2 | +0.32 |  | 0 | 0 | n/a | n/a | 0 | 0 | 0 | 222 / 157 | 0 | n/a |
| ROOKIE CUP 3 | pal | sweep | ra | 2 | +0.70 |  | 0 | 0 | 0 | {'player': 7} | 0 | 0 | 0 | 271 / 190 | 0 | n/a |
| STREET CUP 1 | ntsc | late3 | ra | 2 | +0.52 |  | 1 | 0 | 0 | {'player': 14, 'across': 2} | 0 | 0 | 0 | 220 / 177 | 0 | n/a |
| STREET CUP 1 | ntsc | noline | ra | 1 |  | 0.85 | 2 | 2 | 0 | {'player': 26, 'across': 2} | 0 | 0 | 0 | 219 / 164 | 0 | {'2': [[350, 354, 0.1, 587, 0, 167], [690, 882, 3.2, 384, 103, 135]]} |
| STREET CUP 1 | ntsc | sweep | ra | 2 | +0.52 |  | 1 | 0 | n/a | n/a | 5 | 5 | 0 | 220 / 167 | 0 | n/a |
| STREET CUP 1 | ntsc | sweep | ra2 | 2 | +0.52 |  | 1 | 0 | 0 | {'player': 3} | 5 | 5 | 0 | 220 / 167 | 0 | {'2': [[350, 354, 0.1, 589, 0, 167], [690, 754, 1.1, 674, 0, 135]]} |
| STREET CUP 1 | pal | sweep | ra | 2 | +0.50 |  | 1 | 0 | 0 | {'player': 3} | 4 | 4 | 0 | 284 / 204 | 0 | n/a |
| STREET CUP 2 | ntsc | sweep | ra | 2 | +0.95 |  | 0 | 0 | n/a | n/a | 0 | 0 | 0 | 220 / 169 | 0 | n/a |
| STREET CUP 2 | pal | sweep | ra | 2 | +0.95 |  | 0 | 0 | 0 | {'player': 7} | 0 | 0 | 0 | 284 / 200 | 0 | n/a |
| STREET CUP 3 | ntsc | brake | ra | 2 | +1.40 |  | 0 | 0 | 0 | {'player': 6, 'across': 3} | 0 | 0 | 0 | 215 / 149 | 0 | n/a |
| STREET CUP 3 | ntsc | late3 | ra | 2 | +1.55 |  | 0 | 0 | n/a | n/a | 0 | 0 | 0 | 215 / 149 | 0 | n/a |
| STREET CUP 3 | ntsc | noline | ra | 2 | +0.92 |  | 1 | 0 | 0 | {'player': 25, 'across': 1} | 0 | 0 | 0 | 216 / 149 | 0 | {'2': [[350, 354, 0.1, 590, 0, 167], [558, 618, 1.0, 674, 0, 135]]} |
| STREET CUP 3 | ntsc | sweep | ra | 2 | +1.12 |  | 0 | 0 | n/a | n/a | 0 | 0 | 0 | 215 / 153 | 0 | n/a |
| STREET CUP 3 | pal | sweep | ra | 2 | +0.52 |  | 0 | 0 | 0 | {'player': 9, 'across': 1} | 0 | 0 | 0 | 271 / 185 | 0 | n/a |
| PRO TROPHY 1 | ntsc | sweep | ra | 2 | +1.33 |  | 1 | 2 | n/a | n/a | 0 | 0 | 0 | 216 / 154 | 0 | n/a |
| PRO TROPHY 1 | pal | sweep | ra | 2 | +0.40 |  | 1 | 2 | 0 | {'player': 5} | 0 | 0 | 0 | 268 / 203 | 0 | {'1': [[1539, 1611, 1.2, 687, 0, 133]], '2': [[342, 346, 0.1, 623, 0, 167]]} |
| PRO TROPHY 2 | ntsc | sweep | ra | 2 | +0.93 |  | 0 | 0 | n/a | n/a | 0 | 0 | 0 | 227 / 176 | 0 | n/a |
| PRO TROPHY 2 | pal | sweep | ra | 2 | +0.93 |  | 0 | 0 | 0 | {'player': 5} | 0 | 0 | 0 | 273 / 214 | 0 | {'2': [[342, 382, 0.7, 587, 0, 167]]} |
| PRO TROPHY 3 | ntsc | sweep | ra | 2 | +1.15 |  | 1 | 0 | n/a | n/a | 0 | 0 | 0 | 224 / 153 | 0 | n/a |
| PRO TROPHY 3 | pal | sweep | ra | 2 | +1.15 |  | 1 | 0 | 0 | {'player': 3} | 0 | 0 | 0 | 271 / 202 | 0 | {'1': [[1068, 1155, 1.4, 384, 57, 133]], '2': [[338, 358, 0.3, 666, 0, 167]]} |
| WORLD GP 1 | ntsc | late3 | ra | 2 | +0.65 |  | 0 | 0 | 0 | {'player': 14, 'across': 2} | 0 | 0 | 0 | 217 / 167 | 0 | n/a |
| WORLD GP 1 | ntsc | sweep | ra | 2 | +0.82 |  | 0 | 0 | 0 | {'player': 10} | 0 | 0 | 0 | 217 / 164 | 0 | n/a |
| WORLD GP 1 | pal | sweep | ra | 2 | +0.80 |  | 0 | 0 | 0 | {'player': 10} | 0 | 0 | 0 | 270 / 225 | 0 | {} |
| WORLD GP 2 | ntsc | noline | ra | 2 | +0.72 |  | 3 | 4 | 0 | {'player': 20, 'across': 6} | 4 | 0 | 0 | 239 / 170 | 0 | {'2': [[510, 778, 4.5, 527, 0, 135], [2494, 2642, 2.5, 384, 78, 131]]} |
| WORLD GP 2 | ntsc | sweep | ra | 2 | +0.68 |  | 1 | 0 | n/a | n/a | 0 | 0 | 0 | 220 / 169 | 0 | n/a |
| WORLD GP 2 | ntsc | sweep | ra2 | 2 | +0.68 |  | 1 | 0 | 0 | {'player': 5} | 0 | 0 | 0 | 220 / 169 | 0 | {'2': [[510, 574, 1.1, 824, 0, 135]]} |
| WORLD GP 2 | pal | sweep | ra | 2 | +0.73 |  | 1 | 0 | 0 | {'player': 4} | 0 | 0 | 0 | 270 / 205 | 0 | n/a |
| GRAND FINAL | ntsc | brake | ra | 1 |  | 3.23 | 0 | 0 | 0 | {'player': 12, 'across': 2} | 63 | 0 | 2 | 215 / 148 | 0 | {'2': [[346, 362, 0.3, 757, 0, 167]]} |
| GRAND FINAL | ntsc | late3 | ra | 2 | +1.45 |  | 0 | 0 | n/a | n/a | 20 | 0 | 0 | 215 / 157 | 0 | n/a |
| GRAND FINAL | ntsc | noline | ra | 2 | +0.58 |  | 0 | 0 | 0 | {'player': 28, 'across': 2} | 0 | 0 | 0 | 226 / 159 | 0 | {'2': [[346, 362, 0.3, 757, 0, 167]]} |
| GRAND FINAL | ntsc | sweep | ra | 2 | +0.65 |  | 0 | 0 | n/a | n/a | 0 | 0 | 0 | 215 / 156 | 0 | n/a |
| GRAND FINAL | ntsc | sweep | ra2 | 2 | +0.65 |  | 0 | 0 | 0 | {'player': 9} | 0 | 0 | 0 | 215 / 156 | 0 | {'2': [[346, 362, 0.3, 757, 0, 167]]} |
| GRAND FINAL | pal | sweep | ra | 2 | +0.77 |  | 0 | 0 | 0 | {'player': 12, 'across': 1} | 0 | 0 | 0 | 272 / 190 | 0 | n/a |

## 4. Frame cost

Budget: 95 % = 248.9 of 262 lines (NTSC), 296.4 of 312 (PAL). "Work" is
`US_LOAD_V` (the line the frame's work ended on, less 225), read after every
frame with `US_FRAMES`' step (a frame that overran is not counted).

**The dearest frames found, every run** (`frame_table.py` over all logs):

| console | event | run | worst before the flag | worst after | dropped | log |
|---|---|---|---|---|---|---|
| NTSC | WORLD GP 2 | whole race, noline | 239 (91.2 %) | 170 | 0 | `ra_ntsc_noline_10` |
| NTSC | ROOKIE CUP 2 | region probe aleft (model 2, 25 s) | 237 (90.5 %) |  | - | `e6_ntsc_1_aleft` |
| NTSC | ROOKIE CUP 3 | noline, ram | 233 (88.9 %) | 164 | 0 | `fs_ntsc_2_noline_ram` |
| NTSC | WORLD GP 2 | noline, ram | 228 (87.0 %) | 170 | 0 | `fs_ntsc_10_noline_ram` |
| NTSC | PRO TROPHY 2 | whole race, sweep | 227 (86.6 %) | 176 | 0 | `ra_ntsc_sweep_7` |
| NTSC | GRAND FINAL | whole race, noline | 226 (86.3 %) | 159 | 0 | `ra_ntsc_noline_11` |
| NTSC | STREET CUP 1 | region probe apress (model 2, 25 s) | 225 (85.9 %) |  | - | `e6_ntsc_3_apress` |
| NTSC | PRO TROPHY 3 | whole race, sweep | 224 (85.5 %) | 153 | 0 | `ra_ntsc_sweep_8` |
| NTSC | ROOKIE CUP 1 | whole race, sweep | 223 (85.1 %) | 164 | 0 | `ra2_ntsc_sweep_0` |
| NTSC | ROOKIE CUP 1 | whole race, late3 | 223 (85.1 %) | 165 | 0 | `ra_ntsc_late3_0` |
| NTSC | ROOKIE CUP 1 | whole race, sweep | 223 (85.1 %) | 164 | 0 | `ra_ntsc_sweep_0` |
| NTSC | ROOKIE CUP 3 | whole race, sweep | 222 (84.7 %) | 157 | 0 | `ra_ntsc_sweep_2` |
| NTSC | WORLD GP 2 | whole race, sweep | 220 (84.0 %) | 169 | 0 | `ra2_ntsc_sweep_10` |
| NTSC | STREET CUP 1 | whole race, sweep | 220 (84.0 %) | 167 | 0 | `ra2_ntsc_sweep_3` |
| NTSC | STREET CUP 1 | whole race, late3 | 220 (84.0 %) | 177 | 0 | `ra_ntsc_late3_3` |
| NTSC | WORLD GP 2 | whole race, sweep | 220 (84.0 %) | 169 | 0 | `ra_ntsc_sweep_10` |
| NTSC | STREET CUP 1 | whole race, sweep | 220 (84.0 %) | 167 | 0 | `ra_ntsc_sweep_3` |
| NTSC | STREET CUP 2 | whole race, sweep | 220 (84.0 %) | 169 | 0 | `ra_ntsc_sweep_4` |
| NTSC | STREET CUP 2 | late | 220 (84.0 %) | 161 | 0 | `fs_ntsc_4_late` |
| NTSC | STREET CUP 1 | whole race, noline | 219 (83.6 %) | 164 | 0 | `ra_ntsc_noline_3` |
| NTSC | STREET CUP 2 | noline, SELECT at 2.0, 2.5 … 6.0 s (first 25–30 s) | 219 (83.6 %) |  | 0 | `fs_ntsc_4_sel_start` |
| NTSC | ROOKIE CUP 1 | whole race, noline | 218 (83.2 %) | 181 | 0 | `ra_ntsc_noline_0` |
| NTSC | WORLD GP 1 | whole race, brake | 217 (82.8 %) | 169 | 0 | `ra_ntsc_brake_9` |
| NTSC | WORLD GP 1 | whole race, late3 | 217 (82.8 %) | 167 | 0 | `ra_ntsc_late3_9` |
| NTSC | WORLD GP 1 | whole race, sweep | 217 (82.8 %) | 164 | 0 | `ra_ntsc_sweep_9` |
| NTSC | WORLD GP 1 | sweep, SELECT every 6 s | 217 (82.8 %) | 161 | 0 | `fs_ntsc_9_sweep_sel6` |
| NTSC | STREET CUP 3 | whole race, noline | 216 (82.4 %) | 149 | 0 | `ra_ntsc_noline_5` |
| NTSC | PRO TROPHY 1 | whole race, sweep | 216 (82.4 %) | 154 | 0 | `ra_ntsc_sweep_6` |
| NTSC | GRAND FINAL | whole race, sweep | 215 (82.1 %) | 156 | 0 | `ra2_ntsc_sweep_11` |
| NTSC | GRAND FINAL | whole race, brake | 215 (82.1 %) | 148 | 0 | `ra_ntsc_brake_11` |
| NTSC | STREET CUP 3 | whole race, brake | 215 (82.1 %) | 149 | 0 | `ra_ntsc_brake_5` |
| NTSC | GRAND FINAL | whole race, late3 | 215 (82.1 %) | 157 | 0 | `ra_ntsc_late3_11` |
| NTSC | STREET CUP 3 | whole race, late3 | 215 (82.1 %) | 149 | 0 | `ra_ntsc_late3_5` |
| NTSC | GRAND FINAL | whole race, sweep | 215 (82.1 %) | 156 | 0 | `ra_ntsc_sweep_11` |
| NTSC | STREET CUP 3 | whole race, sweep | 215 (82.1 %) | 153 | 0 | `ra_ntsc_sweep_5` |
| NTSC | ROOKIE CUP 2 | whole race, late3 | 214 (81.7 %) | 154 | 0 | `ra_ntsc_late3_1` |
| NTSC | ROOKIE CUP 2 | whole race, sweep | 214 (81.7 %) | 159 | 0 | `ra_ntsc_sweep_1` |
| NTSC | WORLD GP 1 | region probe mpress (model 2, 25 s) | 211 (80.5 %) |  | - | `e6_ntsc_9_mpress` |
| NTSC | STREET CUP 3 | region probe asel (model 2, 25 s) | 209 (79.8 %) |  | - | `e6_ntsc_5_asel` |
| NTSC | ROOKIE CUP 1 | region probe asel (model 2, 25 s) | 205 (78.2 %) |  | - | `e6_ntsc_0_asel` |
| NTSC | STREET CUP 2 | region probe mlab (model 2, 25 s) | 205 (78.2 %) |  | - | `e6_ntsc_4_mlab` |
| PAL | ROOKIE CUP 2 | region probe aleft (model 2, 25 s) | 291 (93.3 %) |  | - | `e6_pal_1_aleft` |
| PAL | ROOKIE CUP 3 | noline | 288 (92.3 %) | 204 | 0 | `fs_pal_2_noline` |
| PAL | WORLD GP 2 | noline, ram, PAL frame phase poked to 4 at the green (first 25–30 s) | 285 (91.3 %) |  | 0 | `fs_pal_10_ram_palf4` |
| PAL | STREET CUP 1 | whole race, sweep | 284 (91.0 %) | 204 | 0 | `ra_pal_sweep_3` |
| PAL | STREET CUP 2 | whole race, sweep | 284 (91.0 %) | 200 | 0 | `ra_pal_sweep_4` |
| PAL | WORLD GP 2 | noline, ram, PAL frame phase poked to 0 at the green (first 25–30 s) | 284 (91.0 %) |  | 0 | `fs_pal_10_ram_palf0` |
| PAL | STREET CUP 2 | sweep, SELECT every 6 s | 284 (91.0 %) | 210 | 0 | `fs_pal_4_sweep_sel6` |
| PAL | ROOKIE CUP 3 | noline, ram, PAL frame phase poked to 0 at the green (first 25–30 s) | 282 (90.4 %) |  | 0 | `fs_pal_2_ram_palf0` |
| PAL | ROOKIE CUP 1 | noline, ram | 278 (89.1 %) | 230 | 0 | `fs_pal_0_noline_ram` |
| PAL | ROOKIE CUP 3 | noline, ram, PAL frame phase poked to 4 at the green (first 25–30 s) | 278 (89.1 %) |  | 0 | `fs_pal_2_ram_palf4` |
| PAL | STREET CUP 1 | region probe apress (model 2, 25 s) | 276 (88.5 %) |  | - | `e6_pal_3_apress` |
| PAL | WORLD GP 2 | noline, ram, PAL frame phase poked to 2 at the green (first 25–30 s) | 275 (88.1 %) |  | 0 | `fs_pal_10_ram_palf2` |
| PAL | PRO TROPHY 2 | whole race, sweep | 273 (87.5 %) | 214 | 0 | `ra_pal_sweep_7` |
| PAL | GRAND FINAL | whole race, sweep | 272 (87.2 %) | 190 | 0 | `ra_pal_sweep_11` |
| PAL | ROOKIE CUP 3 | noline, ram | 272 (87.2 %) | 202 | 0 | `fs_pal_2_noline_ram` |
| PAL | ROOKIE CUP 3 | noline, ram, PAL frame phase poked to 2 at the green (first 25–30 s) | 272 (87.2 %) |  | 0 | `fs_pal_2_ram_palf2` |
| PAL | ROOKIE CUP 3 | whole race, sweep | 271 (86.9 %) | 190 | 0 | `ra_pal_sweep_2` |
| PAL | STREET CUP 3 | whole race, sweep | 271 (86.9 %) | 185 | 0 | `ra_pal_sweep_5` |
| PAL | PRO TROPHY 3 | whole race, sweep | 271 (86.9 %) | 202 | 0 | `ra_pal_sweep_8` |
| PAL | WORLD GP 2 | whole race, sweep | 270 (86.5 %) | 205 | 0 | `ra_pal_sweep_10` |
| PAL | WORLD GP 1 | whole race, sweep | 270 (86.5 %) | 225 | 0 | `ra_pal_sweep_9` |
| PAL | WORLD GP 1 | late | 270 (86.5 %) | 215 | 0 | `fs_pal_9_late` |
| PAL | WORLD GP 1 | region probe mpress (model 2, 25 s) | 270 (86.5 %) |  | - | `e6_pal_9_mpress` |
| PAL | PRO TROPHY 1 | whole race, sweep | 268 (85.9 %) | 203 | 0 | `ra_pal_sweep_6` |
| PAL | WORLD GP 1 | noline, SELECT at 2.0, 2.5 … 6.0 s (first 25–30 s) | 265 (84.9 %) |  | 0 | `fs_pal_9_sel_start` |
| PAL | STREET CUP 2 | region probe mlab (model 2, 25 s) | 265 (84.9 %) |  | - | `e6_pal_4_mlab` |
| PAL | STREET CUP 3 | region probe asel (model 2, 25 s) | 263 (84.3 %) |  | - | `e6_pal_5_asel` |
| PAL | ROOKIE CUP 2 | whole race, sweep | 261 (83.7 %) | 208 | 0 | `ra_pal_sweep_1` |
| PAL | ROOKIE CUP 1 | whole race, sweep | 259 (83.0 %) | 200 | 0 | `ra_pal_sweep_0` |
| PAL | ROOKIE CUP 1 | region probe asel (model 2, 25 s) | 250 (80.1 %) |  | - | `e6_pal_0_asel` |

Summary:

| | NTSC | PAL |
|---|---|---|
| record's worst before the flag | 239 (WORLD GP 2, pack) | 288 (ROOKIE CUP 3, pack) |
| this audit, whole races | **239** (WORLD GP 2, pack — reproduced, frame 38: the start) | **288** (ROOKIE CUP 3, pack, `fs_pal_2_noline` — the record's worst reproduced exactly); 284 with the sweep driver (STREET CUP 1 and 2) |
| this audit, stresses (driving into the pack at the start, PAL frame phase shifted at the green, SELECT in the start's merges and every 6 s) | 237 (PINE RIDGE, B + LEFT into the pack) | **291 of 312 (93.3 %)** — PINE RIDGE (ROOKIE CUP 2), B + LEFT held from the green, the frame 40 ticks after the green (the field on its lanes and merging); the same scenario 20 more times (`fsl_*`: PINE RIDGE and WORLD GP 2's PINE RIDGE, the stock car and car 2, B + LEFT or B + RIGHT, the PAL frame phase poked to 0–4 at the green): 257–291, the dearest 291 and 290 (phase 2) — reproducible, not a one-off. The profiling build's PAL pack run on ROOKIE CUP 3 (`pp_new_pal_2_noline`) has a two-tick start frame at 293 of 312 with its stamps' few extra lines |
| after the flag | 181 (ROOKIE CUP 1, pack) | 230 (ROOKIE CUP 1, ram) |
| dropped frames | 0 | 0 |

**No frame over 95 % was found**; the dearest PAL frame found (291) is
dearer than the record's (288) and leaves 17 lines (5.4 %) — the
start, with the player driving into the pack while the five rivals leave
their lanes. The record's "no frame of a race is over 92.3 %" is not true
of the start (A1-13, LOW: still inside the budget).

**What the 93–111-line race tick is** (`prof_probe.py` on the profiling
build, STREET CUP 3, whole race, sweep driver, NTSC: 13,313 racing frames;
rivals' mean 31.8 lines a tick, race tick + sound mean 55.5 — the record's
31.8 / 55.5 reproduced):

| tick | rivals (lines) | race tick + sound | what was happening |
|---|---|---|---|
| race tick 200 (the FIRST frame of phase 1) | **183** | **5** | nothing: speeds 0. The rivals' stamps (7, 8) are left over from the setup frame — a tick whose whole race-tick window is 5 lines cannot contain a 183-line part of itself. The "183 NTSC / 119 PAL, the rivals' worst single tick" of impl §6, design §5 and §8 is this artefact (A1-10) |
| 283 and 339 (1.4 s and 2.3 s after the green) | 80 | **104** | the start maneuver: all five rivals mid-merge from lane to line (MK set on 3–5 cars), each on its turn running `fgtl_seek` + `fgtl_form` while in the maneuver (`fgt_lines.asm:1288–1296`), with station steps |
| 2815, 9665 (mid-race) | 61 | 84 | all five rivals stepping a station on the same tick (`fgtl_step` × 5: centre from H and checkpoints, pace, waypoint) |
| frame 275 (the frame with the most work, 219 lines) | 49 | 78 | the start, a contact (EV_CONTACT) with four rivals in maneuvers |

So the worst race tick (93–111 against the old AI's 79–82) is the START:
five merges at once. It falls on the frames the record already measures as
the dearest of a race (the start), which is why the frame scans see it; at
PAL with the player driving into the merging field it is the 291-line frame
above. The mid-race worst (all five station steps on one tick) is 84 lines.

The record's other frame numbers, re-run where marked: the setup frame and
the rescue probe were not re-run separately; the SELECT presses in the
start's merges (`fs_*_sel_start`, PAL 265 / NTSC 219) and every 6 s
(`fs_*_sel6`, PAL 284 / NTSC 217) cover the rescue case in whole races.

## 5. The fields

**The sweep** (`races.py`, the event's stock class car, no parts, the sweep
driver; place and the leader's margin from every car's flag tick): NTSC
**2nd on all twelve**, the leader ahead at the stock car's flag by 0.53,
0.93, 0.32, 0.52, 0.95, 1.12, 1.33, 0.93, 1.15, 0.82, 0.68, 0.65 s — the
record's numbers to the hundredth (the build and the driver are
deterministic). PAL (the same driver reads the race 50 times a second, so
the races differ): also **2nd on all twelve**, margins 0.53, 0.92, 0.70,
0.50, 0.95, 0.52, 0.40, 0.93, 1.15, 0.80, 0.73, 0.77 s.

**The bracket** (NTSC; my runs):

| event (circuit) | driver | place, margin (mine) | the record |
|---|---|---|---|
| ROOKIE CUP 1 (SUNSET BAY) | late3 | 2nd, leader +0.02 s | 2nd late3, leader +0.02 s |
| ROOKIE CUP 1 | pack | 3rd, +0.12 / +0.92 s | 3rd, leader +0.92 s |
| ROOKIE CUP 2 (PINE RIDGE) | late3 | 2nd, +1.73 s | (best: brake 2nd, +0.65) |
| STREET CUP 1 (NEON HARBOR) | late3 | 2nd, +0.52 s | (best: late 1st by 3.57) |
| STREET CUP 1 | pack | **1st by 0.85 s** | 1st by 0.85 s |
| STREET CUP 3 (GRAND CIRCUIT) | late3 | 2nd, +1.55 s | 2nd late3, +1.55 s |
| STREET CUP 3 | brake | 2nd, +1.40 s | (no bracket driver wins) |
| STREET CUP 3 | pack | 2nd, +0.92 s | 2nd, +0.92 s |
| WORLD GP 1 (RED MESA) | late3 | 2nd, +0.65 s | (best: late 2nd, +0.48) |
| WORLD GP 2 (PINE RIDGE) | pack | 2nd, +0.72 s | 2nd, +0.72 s |
| GRAND FINAL (GRAND CIRCUIT) | late3 | 2nd, +1.45 s | (best: brake) |
| GRAND FINAL | brake | **1st by 3.23 s** — but by shoving the leader 36 texels onto the grass, where it teleports twice (A1-0) | 1st brake, by 3.23 s |
| GRAND FINAL | pack | 2nd, +0.58 s | 2nd, +0.58 s |

Every number I re-ran equals the record's (the build and the scripts are
deterministic). Both GRAND CIRCUIT events were bracketed: STREET CUP 3 by
three drivers (none wins), GRAND FINAL by three (`brake` wins — see the
last-but-one row: the record's only GRAND CIRCUIT win for a better driver
rests on the leader being punted off and hit by the A1-0 teleport; without
the teleport the leader would have rejoined from the grass on its own side,
and whether `brake` still wins is not known).

**Reproducing the designer.** `python3 tools/fgt/field_design.py --design
--keep-leaders` (16.5 min under load) printed, for each event, the field in
the catalogue (`test_every_field_is_the_designers_own` re-run green in the
suite; e.g. ROOKIE CUP 1 `[(0, 1, 1, 8), (0, 0, 6, 15), (0, 0, 3, 5),
(0, 0, 0, 12), (1, 0, 5, 16)]`) and the parked laps the design table shows
(ROOKIE CUP 1 60.22 / 59.15 / 57.35 / 56.10 / 55.00 against the record's
measured 60.20 / 59.20 / 57.33 / 56.07 / 55.00). The one measured input,
`field_design_laps.json`, records ROM `82f56475…` — an earlier build of the
rollout, not the final `6317cea4…`; re-measured on the final ROM here: the stock car alone with the sweep driver laps ROOKIE CUP 1 in 54.63 s and STREET CUP 3 in 71.93 / 72.53 s (`field_sweep.py E --solo --laps`, `logs/solo_0.log`, `solo_5.log`) — the file's numbers exactly, so the input still holds (the player's physics did not change).

**Walkover / out of reach / brittleness.** The designer's own summary line
says what the races then show: each leader's UNEASED race is SLOWER than
the stock car's clean race with the sweep driver on nine events (by 0.4 s
on ROOKIE CUP 3 up to **2.1 s on STREET CUP 1 and 2.2 s on the GRAND
FINAL**; equal or faster only on PRO TROPHY 2 and 3 and WORLD GP 2). The
stock car is second because getting past four slower cars costs the script
1–3 s; a player who passes more cleanly than the script wins with the stock
car — the pack driver, which never pulls out, does exactly that on STREET
CUP 1 (1st by 0.85 s, reproduced), and the bracket wins STREET CUP 1 and
the GRAND FINAL by 3.2–3.6 s (record). So:

- **Out of reach**: none found. STREET CUP 3, where no scripted driver
  beats the leader, is reached by traffic, not pace: the sweep driver's
  clean laps there are QUICKER than the leader's (72.23 s against 72.78 s:
  designer) — a person cleaner in traffic should win it.
- **Walkover risk**: the GRAND FINAL and STREET CUP 1 — the leader 2.1–2.2 s
  a race slower than the stock car alone. The season's last event is one a
  tidy player in the cheapest car may win comfortably (A1-14, MEDIUM, the
  owner's call after a play-test).
- **Brittleness a player would feel?** Margins of 0.02–1.7 s that move by
  0.6 s between consoles with the same script (STREET CUP 3: NTSC 1.12,
  PAL 0.52) and by 1–3 s with any kernel change (record). Within one build
  a player sees one deterministic field; what they would feel is that every
  event is decided by how cleanly they pass four cars that never pass each
  other — close races, not unfair ones. I cannot judge that without playing.

## 6. ROM

- **4 MB, layout unchanged.** 4,194,304 B; `vendor/rom/lorom_4m.cfg` not
  touched by the branch (`git diff --stat 75d530d9 -- vendor/rom/` empty);
  the header ($7FB0–$7FFF) byte-identical to the base ROM's except the
  checksum pair ($7FDC–$7FDF): title, map mode `$30` (LoROM, FastROM),
  type `$02` (ROM + RAM + battery), ROM size `$0C`, RAM size `$01`.
  The code bank is still linked at $80:8000 (FastROM); battery RAM layout
  (`SV_*`) untouched by the diff.
- **Free space** (my count): the allocator's materialised windows 1–123
  hold 4,030,464 B with 4,020,988 used → 9,476 free; windows 124 and 125
  (linkable, `ROM124`/`ROM125` at $7C/$7D:8000) are entirely `$00` in the
  image and carry no claim → 65,536 B: **75,012 B** — the record's number,
  reproduced. Windows 126–127 (`ROM126`/`127` at $FE/$FF) are also all
  zero. (Windows 91–94 are all-zero too but are claimed — `fgt_cars_t39..t42`
  — by the cars' pack: not free.)
- **The lines**: `fgt_lines_st.bin` 23,450 B + `fgt_lines_cell.bin`
  17,032 B = **40,482 B**, in claims of 24,576 and 17,408; 4,258 stations
  (646 + 772 + 808 + 622 + 570 + 840) — as recorded.
- The path blob (15,360 B) is still read (record §3's list is right: the
  player's tracking, rescues, WRONG WAY, the badge, the arrow, the run
  home).

## 7. Determinism (PAL / NTSC)

`e6_region.py` (audit-8's method: PAL first, presses at the first frame
whose starting race tick reaches each target, the ticks it actually used
replayed on NTSC; the WHOLE cars block — now 62 fields including every
follower field — compared after every frame, keyed by race tick):

| race | presses | common ticks | differing | rival contact ticks / maneuver car-ticks / pass-state car-ticks in it |
|---|---|---|---|---|
| ROOKIE CUP 1, auto, B held, SELECT ×7 (four in the start's merges) | 7 | 1,251 | **0** | 0 / 1,061 / 1,190 |
| GRAND CIRCUIT (STREET CUP 3), same | 7 | 1,251 | **0** | 0 / 989 / 302 |
| PINE RIDGE, auto, B + LEFT held (into the pack), SELECT ×4 | 4 | 1,251 | **0** | 2 / 1,393 / 830 |
| NEON HARBOR, auto, B + RIGHT, R / L, SELECT ×3 | 5 | 1,251 | **0** | 0 / 1,294 / 1,106 |
| RED MESA (WORLD GP 1), MANUAL, R ×4, L ×2, R, L ×3, SELECT | 11 | 1,251 | **0** | 1 / 765 / 0 |
| RED MESA (STREET CUP 2), MANUAL labouring, R ×3, L ×2, SELECT | 6 | 1,251 | **0** | 0 / 811 / 88 |

**✓** Tick-for-tick identical on both consoles, automatic and manual, with
rescues in the start's merges and contact. (Busiest frame in these runs:
PINE RIDGE B + LEFT, PAL **291 of 312** — §4.)

## 8. Width and memory discipline; removed code

- `git diff 75d530d9 -- '*.asm' '*.inc' '*.toml'`: one new file,
  `fgt_lines.asm` (2,551 lines). Every `sep`/`rep` is a balanced A8 window
  around the hardware multiplier (`fgtl_ufrac`, `fgtl_dn`, `fgtl_qmul`,
  `fgtl_pace`, `fgtl_here`), each followed by `rep #$20` / `.a16` before the
  next label; every `tax`/`tay` is in A16; every local label carries
  `.a16 .i16`. `make width-check`: 0 findings over 288 files. Two of the
  five multiply windows (`fgtl_pace` :913, `fgtl_here` :2145) lack the
  `; WIDTH-RISK:` marker their three siblings carry (LOW, A1-11).
- Memory: race state moved out of direct page (`US_LS`, `US_LNB`,
  `US_PASSN` in work RAM, asserted under the 8 KB low mirror); `cars` grew
  to 372 words (62 fields × 6) with the `.assert` on the field count;
  `lgeo` (2,560 B), `lgeoi`, `lineb`, `baked` removed from `state.toml`.
  The allocator's report: race-scene DP 103/256, WRAM 3,090 B.
- Removed code: no reference anywhere in `engine/`, `game/`, `tools/`,
  `tests/` to `fgtr_line`, `fgtr_lmul`, `fgtr_amul`, `fgtr_geo`,
  `US_LINEB`, `US_LGEO`, `US_BAKED`, `CF_LANE/LINE/LWP/LDX/LDY`,
  `FGT_GEO_*`, `AI_LINE_BY_CAR`, `AI_LANE`, `AI_MARGIN`, `AI_TURN`,
  `AI_CUT*`, `fgt_line_tab`, `STWP`, `fgtl_m16`, `field_estimate` — only
  stale COMMENTS: `fgt_lines.asm:1773` names "lines_bake.py's WPST" (now
  WS); `tools/fgt/field_sweep.py:68,99` describe the sweep driver's cut
  correction as "as the rivals do (fgt_race.asm fgtr_line …)" (LOW, A1-12).

## 9. Test surface and falsification

**The new and changed tests, read.** They assert on the right regions (the
ROM's floor bytes, CAR_X/Y against the blobs' arithmetic, the catalogue
against the designer, CF_TGTE against the blob's pace, TAD's own transfer
size). Two do not hold what their names say:

- `test_passes_are_made_on_another_line_without_touching` and
  `test_the_field_leaves_the_grid_on_its_lanes_and_takes_its_lines_in_turn`
  ("no two rivals touching") detect touching as a frame-end box overlap,
  which `fgtr_collide` has always resolved for a glancing contact (A1-3) —
  and in the pass test's own scenario 34 contact ticks happen (§3.2).
- `test_a_rival_shoved_off_its_line_eases_back_and_keeps_its_speed` shoves
  only to ≤ 23 texels; the teleport (A1-0) needs > 32. Its other checks are
  sound (the plant below).

**Plants** (`plant.py`: one exact replacement, `touch`, `make forge_gt`,
the named test(s) alone in one pytest process with its own
`SF_MESEN_HOME`, the file copied back from a backup and touched, rebuilt,
md5 checked). Run after every other job in the tree had finished.

| plant | file: the one change | test(s) | result | restored ROM |
|---|---|---|---|---|
| rejoin snap | `fgt_lines.asm` `fgtl_maneuver`: `cmp #256` → `cmp #128` (the rejoin ends — the car jumps onto its line — half-way through the curve) | `test_a_rival_shoved_off_its_line_eases_back_and_keeps_its_speed` | **red**: `AssertionError: straight: crossed the road at 3.719 texel a texel` | `6317cea4…` = clean |
| merge without the clear check | `fgt_lines.asm` lane branch: `; clear and the player is not near` / `bcs @mclear` → `bra @mclear` (a car crosses from its lane to its line at once whoever is on that strip) | `test_the_field_leaves_the_grid_on_its_lanes_and_takes_its_lines_in_turn` | **green** (`1 passed in 323.45s`) — the start test does not see cars merging into each other | `6317cea4…` = clean |
| FGT_LN_SEP narrowed (the record's gap) | `FGT_LN_SEP = 14 * 16` → `6 * 16` (two cars 6 texels apart across the road no longer "share a strip") | `test_passes_are_made_on_another_line_without_touching`, the start test | **green** (`2 passed in 1043.50s`) — confirmed: nothing tests it | `6317cea4…` = clean |
| INSIDE line narrowed | `lines_bake.py` `("INSIDE", 12.0, 8.0, 1.0)` → `("INSIDE", 5.0, …)` (INSIDE no further in than MIDDLE in bends) | `test_the_quick_cars_hold_the_inside_and_the_slow_ones_go_wide` | **red**: `the quickest cars do not hold the inside: {… 3: ('BRAKER', 4.5), 4: ('HOTSHOT', 7.1), 5: ('ROLLER', 5.6)}` / `assert 5.61 >= 6` | `6317cea4…` = clean |
| a field not the designer's | `gen_game_data.py` ROOKIE CUP 1 car 2: `(0, 0, 6, 15)` → `(0, 0, 6, 14)` | `test_every_field_is_the_designers_own` | **red**: `ROOKIE CUP 1: catalogue […(0, 0, 6, 14)…], designer […(0, 0, 6, 15)…]` | `6317cea4…` = clean |

After the plants: `git status --short` shows only this report and the
paper-cut file; `git diff --stat` empty; `build/forge_gt.sfc`
`6317cea493421956f97f1be45544ea6e`.

Three of five plants go red; the two that stay green are both the
"no touching" surface (A1-3), and the merge plant is a second gap of the
same kind as the record's `FGT_LN_SEP` one.

## 10. Claims check (what `design.md`, `HANDOFF.md` and the record gained or changed)

| claim (where) | verdict | evidence |
|---|---|---|
| ROM md5 `6317cea4…`, 4 MB LoROM, layout unchanged (impl §3, HANDOFF §3) | ✓ | §1, §6 |
| 75,012 B free; the allocator's 9,476 counts only materialised windows (impl §3) | ✓ | §6, own count |
| lines 40,482 B in two blobs; 4,258 stations (impl §3, design §1.2) | ✓ | §6 |
| path blob still needed, readers listed (impl §3) | ✓ | grep of the readers |
| old steering removed (`fgtr_line` … `US_BAKED`) (impl §2, §5) | ✓ (comments left: A1-12) | §8 |
| "every line and lane on the tarmac with every patch counted as grass" (design §1.2) | ✓ (test re-run green; `test_every_line_and_lane_…` reads the floor) | §2 |
| "lines by pace: two quickest INSIDE, middle MIDDLE, two slowest WIDE" (design §1.2) | ✓ placement on every circuit; on SAKURA RING only 8 texels apart (A1-8) | §3.3 |
| "a shoved rival eases back on an S-curve and keeps accelerating" (design §1.2, HANDOFF §3) | ✓ for shoves up to ~32 texels; **✗** beyond: it teleports (A1-0) | §3.1 |
| "passes on another line without touching" (HANDOFF §3; design §6 for the lines test) | **✗** — the test cannot see touching, and in its own scenario two rivals touch 34 times (A1-1, A1-3) | §3.2 |
| "no rival-rival contact, no pass off-road across 12 events" (impl §8 "in every watch") | **unproven**: counted with frame-end overlaps; with the kernel's own contact hold I found 0 rival-rival contacts in the 27+ normal races here, but 34 in the slowed-pole scenario | §3.2 |
| "the start keeps the grid's order" / "rivals seldom pass one another" (design §1.2, §8) | ✓ as described — and in practice rivals pass in almost no race (A1-4) | §3.2 |
| `US_PASSN` "each counted when the passer is back on its line" (design §6 via the pass test) | **✗** aborted passes are counted too (A1-9) | §3.2 |
| stock car 2nd on all 12; leader 0.3–1.3 s ahead (impl §4) | ✓ reproduced to the hundredth on NTSC | §5 |
| bracket wins six; pack driver on the podium in all twelve (impl §4) | ✓ where re-run — but the GRAND FINAL win (`brake`, by 3.23 s) is made by punting the leader off and through the A1-0 teleport | §5 |
| fields reproducible: `field_design.py --design --keep-leaders` (impl §4) | ✓ its output is the catalogue (the test re-run green; the CLI run printed the same twelve fields) | §5 |
| "`field_design_laps.json` … records the ROM it was measured on" (design §1.2) | ✓ it records `82f56475…`, a rollout build before the final one — see §5 for the re-measure | §5 |
| frame cost: worst NTSC 239 / PAL 288 before the flag, 181 / 234 after; setup 106 / 122; rescue 173 / 210; none dropped (impl §6, design §5, §8) | see §4 | §4 |
| "the rivals' worst single tick is dearer: 183 lines NTSC (119 PAL); the race tick's worst 93–111 against 79–82" (impl §6, design §5, §8: "which tick is not recorded") | **✗ for 183/119**: it is a stale stamp, not a tick (A1-10); the 93–111 is real and is located in §4 | §4 |
| PAL / NTSC tick identity (HANDOFF §3) | ✓ with presses, both gearboxes, contact | §7 |
| 310 tests green; 14 tests fault-planted (impl §7) | ✓ 310; plants: §9 | §2, §9 |
| `FGT_LN_SEP` has no test of its own (impl §8) | ✓ confirmed (§9) | §9 |
| "A rival can be pushed onto the grass by the player … five ticks on the grass" (impl §8) | partly: the five ticks are on a WALL texel (surface 4), not grass (A1-6) | §3.4 |
| `68909664`'s message names GRAND FINAL's leader steps wrongly (impl §4) | ✓ acknowledged in the record; not re-checked further | — |
| the spike's "fix the setup frame's wrapped stamp in the witness, not dodge it" (spike §5) | not done (no change to the whole-race tests' witness on this branch) — carried, not this rollout's claim | — |

## 11. Findings

| id | severity | finding | evidence | action |
|---|---|---|---|---|
| A1-0 | **HIGH** | A rival pushed more than 32 texels off its own line TELEPORTS when it rejoins: `fgtl_qmul`'s 16-bit product `ML0 × curve` overflows for \|ML0\| > 128 quarter texels and the offset flips sign — the car jumps ~64 texels to the other side of the road, runs there, and jumps back when the curve falls. Reachable because `FGT_LN_ROOM` bounds the push from the CENTRE (28 texels) while the lines sit up to 12 off it. Seen in a normal race: GRAND FINAL, `brake` driver, the leader — the very race the record cites as a better driver winning on GRAND CIRCUIT | §3.1: `logs/tr_brake_11.log` ticks 3059 / 3101, offsets −36.5 → +27.64 → −31.9, the arithmetic to the hundredth | fix: clamp CF_LAT to ±31.75 texels (127 quarter texels) in `fgtl_bump` (or bound ROOM from the line), and/or make `fgtl_qmul` saturate; add a knock that pushes past 32 texels; re-run the GRAND FINAL bracket |
| A1-1 | **HIGH** | Two rivals level on converging lines drive into each other and grind for seconds: neither is "in the way" of the other (`fgtl_seek` sees only cars 1–3 stations AHEAD), contact pushes both further off their lines, nothing separates them. Wrong behaviour a player can see (two rivals rubbing side by side down a straight), and the opposite of the owner's "pass each other … cleanly" | §3.2: GRAND FINAL pass scenario, cars 2 / 5, 34 contact ticks over 1.5 s, LAT ±13 (`logs/pw_11_5.json`, `logs/pwd_11.log`) | fix: a level car on a converging line within `FGT_LN_SEP` must be seen (follow / drop back / hold the line), and the start / pass tests must read contact from CF_HIT |
| A1-2 | **HIGH** | A rival that abandons a pass (or gives way at the start) stays in its yield until its own line's strip is clear, at the passed car's speed less 1 texel a tick, never under 1.5 — however far ahead that car is. A rival crawls at 1.5 texels a tick for up to 10 s on the open road; the field never gets past a slow car (0 order changes in 157 s, STREET CUP 3) | §3.2: STREET CUP 3 slowed-pole run, car 4 yielding 14.1 s, 616 ticks at 384 (`logs/pwd_5b.json`, `yield_spans.py`); normal race STREET CUP 1 pack driver, car 2 yielding 3.2 s, 103 ticks at 384; WORLD GP 2 pack driver, car 2 2.5 s, 78 ticks at 384 | fix: end a yield once the passed car is ≥ 3 stations ahead whether or not the home strip is clear (follow on the line it is on), and cap the time a yield may last; the knock/pass tests should assert a rival's speed never falls far under its pace for long |
| A1-3 | **HIGH** | The tests that claim "without touching" cannot fail on a touch: `lines_watch.py` (`touch_rr`, `touched`) and the start test test frame-END box overlaps, which `fgtr_collide` has already resolved. In the pass test's own scenario there are 34 contact ticks and 0 overlaps; the merge-without-clear and narrowed-SEP plants stay green | §3.2; plants `merge_noclear`, `sep_narrow` (§9) | fix: count CF_HIT re-armed to 8 (and the player's EV_CONTACT) |
| A1-4 | MEDIUM | Rivals essentially never pass one another in the twelve events as designed: no change of order in 33 of 37 distinct whole races, and in the other four only cars 1 and 2 (both WIDE) swapping places after the player disturbed them. The owner's passing options exist but are only exercised when something makes a rival slower than the one behind it — and then A1-1 / A1-2 bite. The record says "rivals seldom pass" (design §8); it is closer to "never" | §3.2 race table | owner's call: accept (fields designed to avoid the need) or design for some passing (pace overlap on a circuit's sections) once A1-1/2 are fixed |
| A1-5 | MEDIUM | "Faster cars hold the inside and make it harder for the player to pass": the placement is met; "harder to pass" is mixed — an INSIDE-line rival costs more to pass than a WIDE-line one on SUNSET BAY and RED MESA, but on GRAND CIRCUIT its inside is the quickest way past of all (97 ticks, one touch); rivals never defend; the pack driver barges to a podium everywhere and wins STREET CUP 1 | §3.3 `pass_try` table | owner's call (feel); if "harder" is wanted, a rival on INSIDE could hold its line against a car alongside (follow it instead of being pushed) |
| A1-6 | LOW | A rival the player leans on is pushed up to 28 texels from the centre whatever the floor: onto a WALL texel for 4–5 ticks on STREET CUP 1 (the record says grass) | §3.4 | defer, or clamp the push to the floor's room (the bake already knows it) |
| A1-7 | LOW | Rivals ignore the player beside them: their line's own drift carries them into a player level with them (1–3 brief episodes a race), and a rejoin / move home does not check for the player | §3.2 (`kind = across` episodes) | accept / defer |
| A1-8 | LOW | On SAKURA RING (two events) the quick pair runs only ~8 texels inside the slow pair (half a car): "slow cars wide" is hard to see there | §3.3, `spread.py` | owner's call |
| A1-9 | LOW | `US_PASSN` counts aborted passes (the yield's `@home` keeps the pass's car bits and sets `PS_HOME`), so the pass test's `passn >= 2` can be met by two aborts | `fgt_lines.asm:2546–2551`, `:1597–1601`; races with `US_PASSN` 1 and no order change | fix with A1-3 |
| A1-10 | **HIGH** (a false claim; documentation-only fix) | "The rivals' worst single tick is dearer: 183 lines NTSC (119 PAL)" (impl §6, design §5, §8) is a stale profiling stamp on the race's first frame (its race tick is 5 lines). The real worst rivals' tick is ~80 lines, the worst race tick 104, both at the start's merges | §4 | fix the record; `rival_cost.py` should drop stamp pairs outside the frame's own 0..1 window |
| A1-11 | LOW | `fgtl_pace` / `fgtl_here` multiply windows lack the `; WIDTH-RISK:` marker the other three carry | §8 | add the markers |
| A1-12 | LOW | Stale comments: `fgt_lines.asm:1773` (WPST), `field_sweep.py:68,99` (fgtr_line, AI_CUT) | §8 | fix in passing |
| A1-13 | LOW | The record's frame ceiling ("no frame of a race over 92.3 %") is beaten by a start with the player driving into the merging field: PAL 291 of 312 (93.3 %). Still inside 95 % | §4 | record it; keep the start-into-the-pack scan in the frame tests |
| A1-14 | MEDIUM | Balance: on the GRAND FINAL and STREET CUP 1 the leader's clean race is 2.1–2.2 s slower than the stock car's with the sweep script; second place there rests on the script's losses in traffic, and a tidier player may find the season's last event easy | §5 | owner's play-test; re-run the round after A1-1/2 change traffic |
| A1-15 | LOW | `field_design_laps.json` (the designer's one measured input) was measured on an earlier ROM (`82f56475…`) than the final one | §5 (re-measured: unchanged) | accept; record the final ROM in the file when it is next regenerated |

## 12. Verdict

**REMEDIATE** before shipping. The rollout is mostly what the record says
— the build, ROM, suites (310 green), gates, PAL / NTSC identity, the
fields' numbers and the frame budget all reproduce, and in 42 scripted
shoves on six circuits the rejoin is exactly the gentle S-curve the owner
asked for — but four HIGH findings stand:

1. **A1-0** — a rival pushed > 32 texels off its line teleports ~64 texels
   across the road and back (16-bit overflow), in a normal race.
2. **A1-1** — two rivals level on converging lines grind together; nothing
   in the kernel sees a level car.
3. **A1-2** — an abandoned pass / start yield can leave a rival crawling at
   1.5 texels a tick for up to 10 s; a slower car is never passed.
4. **A1-3** — the "without touching" tests (pass, start) cannot see a touch
   (two plants stay green), so A1-1 ships under a green test.
5. **A1-10** — the record's "rivals' worst tick 183 lines" is a stale
   stamp (doc fix; the real worst race tick, 104, is the start's merges).

Remediation list: A1-0, A1-1, A1-2, A1-3, A1-9 (count only completed
passes), A1-10 (record), A1-11, A1-12, A1-13 (record the 291-line start).
For the owner (no code until they decide): A1-4 (rivals hardly ever pass),
A1-5 ("harder to pass"), A1-8 (SAKURA RING's lines), A1-14 (GRAND FINAL /
STREET CUP 1 walkover risk). Accept / defer: A1-6, A1-7, A1-15. After
remediation: re-run the twelve-event round (the fields are brittle, and
the GRAND FINAL bracket win currently runs through A1-0).

**Per requirement:**

| owner's requirement | verdict |
|---|---|
| Rivals follow predefined lines at fixed speeds | ✓ (placed exactly where the bytes say, every circuit; parked laps within 0.07 s of the model — re-run green) |
| Knocked off: keep accelerating, nudge back, no hard unnatural turns | **✗** — ✓ for every shove up to ~32 texels (42 knocks: ≤ 1.2°/tick beyond the line's own turn, ≤ 7° off the line, speed kept), but a rival pushed further teleports (A1-0) |
| Pre-baked passing on turns and straights, used when needed | **✗** — passes exist but are almost never needed or made (A1-4); when needed, level cars grind (A1-1), a yielding car crawls and a slow car holds the field up for minutes (A1-2); the tests cannot see contact (A1-3) |
| Slower cars wide, faster cars inside, harder for the player to pass | **partial** — placement ✓ on five circuits (19–21 texels apart), barely on SAKURA RING (8); "harder to pass" mixed (A1-5) |
| 4 MB if it fits cleanly | ✓ (4 MB, header and layout unchanged, 75,012 B free) |
| No expensive runtime math; every frame under 95 % | ✓ — rivals 31.8 lines a tick on average (old AI 49.6); dearest frame found PAL 291 of 312 (93.3 %), NTSC 239 of 262 (91.2 %); none dropped |

Judgements that need hands on a pad (I cannot play or hear the game): how
a rejoin, a pass and the start look in motion; whether ~1 s leaders and
rivals that never pass each other feel like a race; whether the GRAND
FINAL is too easy for a tidy player.
